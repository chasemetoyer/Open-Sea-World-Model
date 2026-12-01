"""Stage 8.5 feasibility probe (smoke seeds only; run before the design was settled).

Usage, from the repository root:
  .venv/bin/python experiments/stage_8_5_feasibility.py --output results/stage_8_5/feasibility_<date> [--scenes 4]

On SMOKE_SEEDS_8_5 'feasibility' scenes (the eight families of Stages 7.7C and 8.4), with every system frozen:
- optical: Stage 7.7C's scene evaluation (called unchanged) and Stage 7.7E's arbiter combination
  (src/underwater_modality_comparison.py optical_combinations), three optical conditions
- acoustic: Stage 8.4's composition (acoustic_condition_predictions), three acoustic conditions
it measures what the Stage 8.5 definitions depend on:
1. that the optical and acoustic scene code produce the same latent occupancy
2. the pixel share of every evidence cell (camera-visible x acoustically evidenced) by pixel class, with the
   acoustic-only and neither cells split by the camera's temporal category (Stage 7.7A pixel categories on the
   validity mask: seen before, not seen so far, outside the dilated box)
3. the cost of one scene, optical and acoustic parts
4. rough per-cell Brier of the network, memory + broad network and arbiter of each modality, at the matched pair
   (optical low, acoustic standard) and pooled over the nine condition pairs
It writes shares, Brier values and seconds only (no pixel counts).
"""
import argparse
import json
from multiprocessing import get_context
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import clean_json, pick_device, write_json
from experiments.stage_7_4_7_6_v2 import ReferenceCache
from experiments.stage_7_7a import DILATION, FALLBACK, MIN_COUNT, NETWORK_SEEDS, intensity_probability
from experiments.stage_7_7c import compositions_shapes as optical_compositions, libraries as optical_libraries
from experiments.stage_7_7c import load_networks as load_optical_networks, scene_evaluation as optical_scene_evaluation
from experiments.stage_7_7c_train import NETWORK_SEEDS_7_7C
from experiments.stage_7_7d import PAIRS
from experiments.stage_8_2 import ORACLE, REFERENCE_MODEL, VELOCITY_SETS, predict_sonar
from experiments.stage_8_2_train import load_network
from experiments.stage_8_3 import build_catalogs
from experiments.stage_8_4 import TRAINING_RUN as STAGE_8_4_RUN, broad_paths, oracle_posterior
from experiments.stage_8_4_train import libraries as acoustic_libraries, reader_and_alpha, stage_8_2_networks
from experiments.stage_8_5 import RANGE_EDGES_M, SMOKE_SEEDS_8_5
from src.underwater_benchmark import STEPS, frozen_polygon_family
from src.underwater_environment import CONDITIONS as OPTICAL_CONDITIONS
from src.underwater_memory import pixel_categories
from src.underwater_multimodal import SONAR_POSES
from src.underwater_sonar import SonarConfig
from src.underwater_sonar_imagination import FAMILIES, acoustic_scene
from src.underwater_sonar_perception import LIT, OBSERVED, coverage_map
from src.underwater_sonar_reference import PlacementCatalog, outcome_log_table, render_test_sequence
from src.underwater_modality_comparison import (
    CELLS, acoustic_condition_predictions, acoustic_perfect, evidence_cells, optical_combinations, range_bands,
)

CONFIG = SonarConfig()
POSE = SONAR_POSES["south"]
OPTICAL = tuple(OPTICAL_CONDITIONS)
ACOUSTIC = ("clean", "standard", "degraded")
MATCHED = ("low", "standard")
SYSTEMS = ("network", "hybrid_broad", "arbiter", "family_oracle")
CLASSES = ("object", "free")
SPLITS = ("remembered", "unseen", "outside_box")          # the camera's temporal category: 2 / 3-4 / 0
STAGE_7_7C_RUN = ROOT / "results" / "stage_7_7c" / "20261130_compositional_v1"
STAGE_7_7E_RUN = ROOT / "results" / "stage_7_7e" / "20261130_arbitration_v1"


def optical_system(keep, combos, label, k, i):
    if label == "network":
        return keep["predictions"][f"v2_temporal_s{NETWORK_SEEDS[i]}"][k].astype(np.float64)
    if label == "hybrid_broad":
        return keep["predictions"][f"hybrid_broad_s{NETWORK_SEEDS_7_7C[i]}"][k].astype(np.float64)
    if label == "arbiter":
        return combos["arbiter"][k, i]
    return keep["predictions"]["family_oracle"][k].astype(np.float64)


def probe(output, scenes):
    started = time.time()
    device = pick_device()
    optical_calibration = json.loads((STAGE_7_7C_RUN / "calibration.json").read_text())
    arbiter_calibration = json.loads((STAGE_7_7E_RUN / "calibration.json").read_text())
    if arbiter_calibration["sources"] != optical_calibration:
        raise AssertionError("the Stage 7.7E sources calibration differs from Stage 7.7C's")
    optical_models, olibs, references = load_optical_networks(device), optical_libraries(), ReferenceCache()
    acoustic_calibration = json.loads((ROOT / STAGE_8_4_RUN / "training" / "calibration.json").read_text())
    training = json.loads((ROOT / STAGE_8_4_RUN / "training" / "training_protocol_used.json").read_text())
    familiar = [load_network(ROOT / path, device)[0] for path, _ in stage_8_2_networks().values()]
    broad = [load_network(p, device)[0] for p in broad_paths(STAGE_8_4_RUN, training)]
    reader, alpha = reader_and_alpha()
    alibs = acoustic_libraries(olibs["library"].masks)
    settings = {"test_seed": SMOKE_SEEDS_8_5["feasibility"], "compositions_shapes_seed": SMOKE_SEEDS_8_5["feasibility_shapes"],
                "test_scenes": scenes}
    held_out = optical_compositions(settings)
    polygons, coverage = frozen_polygon_family(), coverage_map(POSE, CONFIG)
    table = outcome_log_table(CONFIG, **REFERENCE_MODEL)
    bands = range_bands(POSE, RANGE_EDGES_M)
    counts = np.zeros((len(FAMILIES), len(CELLS), len(CLASSES), len(SPLITS) + 1))
    # sums[scene, modality system, condition, cell, class] -> (sse, n); range [.., band, class]
    cell_sums = {m: np.zeros((scenes, len(FAMILIES), len(SYSTEMS), 3, len(CELLS), len(CLASSES), 2)) for m in ("optical", "acoustic")}
    timing, identical = [], True
    with get_context("spawn").Pool(8) as pool:
        catalogs = build_catalogs(pool)
        for scene in range(scenes):
            t0 = time.time()
            keep = {}
            optical_scene_evaluation(settings, scene, optical_models, references, polygons, held_out, olibs,
                                     optical_calibration, device, keep)
            perception = intensity_probability(keep["frames"], keep["masks"],
                                               optical_calibration["memory"]["intensity_weights"])
            combos, _, _, _ = optical_combinations(keep, perception, arbiter_calibration, olibs, PAIRS)
            t_optical = time.time() - t0
            t0 = time.time()
            families, templates, latents = acoustic_scene(settings["test_seed"], scene, polygons, held_out, CONFIG)
            sequences = [(f, s, latent) for f in FAMILIES for s, (_, latent) in enumerate(latents[f])]
            rendered = pool.map(render_test_sequence, [(latent, {"south": POSE}, {"south": list(ACOUSTIC)}, CONFIG)
                                                       for *_, latent in sequences])
            features = np.stack([[r["features"][("south", c)] for c in ACOUSTIC] for r in rendered])
            flat = features.reshape(-1, *features.shape[2:])
            shape_out = (len(sequences), len(ACOUSTIC), STEPS, 64, 64)
            fam_out = [predict_sonar(m, flat, coverage, device).reshape(shape_out) for m in familiar]
            broad_out = [predict_sonar(m, flat, coverage, device).reshape(shape_out) for m in broad]
            composition_catalog = PlacementCatalog({n: templates[n] for n in families["compositions"][0]}, POSE, CONFIG,
                                                   VELOCITY_SETS, mapper=pool.map)
            keys = keep["keys"]
            for n, (family, s, latent) in enumerate(sequences):
                f = FAMILIES.index(family)
                truth = np.asarray(latent.occupancy, dtype=bool)
                optical_keys = [keys.index((f, s, c)) for c in range(len(OPTICAL))]
                if not np.array_equal(keep["truths"][optical_keys[0]], truth):
                    identical = False
                codes, outcomes = rendered[n]["regions"]["south"], rendered[n]["outcomes"]["south"]
                cells = evidence_cells(keep["masks"][optical_keys[0]], codes)
                category = keep["categories"][(f, s)]
                split = np.select([category == 2, (category == 3) | (category == 4), category == 0], [0, 1, 2], 3)
                for c_index in range(len(CELLS)):
                    for cls, member in enumerate((truth, ~truth)):
                        sel = (cells == c_index) & member
                        counts[f, c_index, cls, :len(SPLITS)] += [(sel & (split == j)).sum() for j in range(len(SPLITS))]
                        counts[f, c_index, cls, len(SPLITS)] += sel.sum()
                # acoustic predictions
                if family == "compositions":
                    oracle = oracle_posterior(composition_catalog, outcomes, table, families[family][2])
                else:
                    catalog_name, motion = ORACLE[family]
                    catalog = catalogs[catalog_name]
                    oracle = oracle_posterior(catalog, outcomes, table, motion,
                                              [catalog.names.index(name) for name, _ in latents[family]])
                positions = np.array([[st.row, st.col] for st in latent.states])
                true_evidence = (codes == OBSERVED) | (codes == LIT)
                perfect = acoustic_perfect(np.where(true_evidence, truth, False).astype(np.float64), true_evidence,
                                           positions, alpha, alibs, acoustic_calibration["priors"], FALLBACK, MIN_COUNT)
                for a, condition in enumerate(ACOUSTIC):
                    preds, _ = acoustic_condition_predictions(
                        features[n, a], [o[n, a] for o in fam_out], [o[n, a] for o in broad_out], reader, alpha, alibs,
                        acoustic_calibration, coverage, POSE, perfect, oracle, FALLBACK, MIN_COUNT)
                    for g, label in enumerate(SYSTEMS):
                        names = [label] if label == "family_oracle" else [f"{label}_{i + 1}" for i in range(3)]
                        for name in names:
                            err = (preds[name] - truth) ** 2
                            for c_index in range(len(CELLS)):
                                for cls, member in enumerate((truth, ~truth)):
                                    sel = (cells == c_index) & member
                                    cell_sums["acoustic"][scene, f, g, a, c_index, cls] += [err[sel].sum() / len(names),
                                                                                           sel.sum() / len(names)]
                for o in range(len(OPTICAL)):
                    k = optical_keys[o]
                    for g, label in enumerate(SYSTEMS):
                        pairs = [0] if label == "family_oracle" else range(3)
                        for i in pairs:
                            err = (optical_system(keep, combos, label, k, i) - truth) ** 2
                            for c_index in range(len(CELLS)):
                                for cls, member in enumerate((truth, ~truth)):
                                    sel = (cells == c_index) & member
                                    cell_sums["optical"][scene, f, g, o, c_index, cls] += [err[sel].sum() / len(pairs),
                                                                                          sel.sum() / len(pairs)]
            timing.append({"optical": t_optical, "acoustic": time.time() - t0})
            print(f"scene {scene + 1}/{scenes}: optical {t_optical:.1f} s, acoustic {timing[-1]['acoustic']:.1f} s",
                  flush=True)
            del keep, combos, perception, features, fam_out, broad_out
    totals = counts.sum(0)                                                     # [cells, classes, splits + 1]
    shares = {}
    for c_index, cell in enumerate(CELLS):
        for cls, name in enumerate(CLASSES):
            entry = {"share_of_class": float(totals[c_index, cls, -1] / totals[:, cls, -1].sum())}
            if cell in ("acoustic_only", "neither"):
                entry["camera_split"] = {SPLITS[j]: float(totals[c_index, cls, j] / max(totals[c_index, cls, -1], 1))
                                         for j in range(len(SPLITS))}
            shares[f"{cell}_{name}"] = entry
    per_family_acoustic_only_object = {family: float(counts[f, 2, 0, -1] / counts[f, :, 0, -1].sum())
                                       for f, family in enumerate(FAMILIES)}

    def brier(modality, scene_axis=False):
        s = cell_sums[modality]                                                 # [N, F, G, 3, cells, classes, 2]
        pooled_families = s.sum(1)                                              # [N, G, 3, cells, classes, 2]
        return pooled_families

    o_sums, a_sums = brier("optical"), brier("acoustic")
    effects = {}
    for g, label in enumerate(SYSTEMS):
        for c_index, cell in enumerate(CELLS):
            for cls, name in enumerate(CLASSES):
                o_m = o_sums[:, g, OPTICAL.index(MATCHED[0]), c_index, cls]
                a_m = a_sums[:, g, ACOUSTIC.index(MATCHED[1]), c_index, cls]
                o_all, a_all = o_sums[:, g, :, c_index, cls].sum(1), a_sums[:, g, :, c_index, cls].sum(1)
                with np.errstate(invalid="ignore", divide="ignore"):
                    d_matched = a_m[:, 0] / a_m[:, 1] - o_m[:, 0] / o_m[:, 1]
                    d_pooled = a_all[:, 0] / a_all[:, 1] - o_all[:, 0] / o_all[:, 1]
                effects[f"{label}_{cell}_{name}"] = {
                    "optical_matched": float(o_m[:, 0].sum() / o_m[:, 1].sum()),
                    "acoustic_matched": float(a_m[:, 0].sum() / a_m[:, 1].sum()),
                    "acoustic_minus_optical_matched": {"mean": float(np.nanmean(d_matched)), "sd": float(np.nanstd(d_matched, ddof=1))},
                    "acoustic_minus_optical_pooled": {"mean": float(np.nanmean(d_pooled)), "sd": float(np.nanstd(d_pooled, ddof=1))},
                    "optical_by_condition": [float(x) for x in o_sums[:, g, :, c_index, cls, 0].sum(0) / o_sums[:, g, :, c_index, cls, 1].sum(0)],
                    "acoustic_by_condition": [float(x) for x in a_sums[:, g, :, c_index, cls, 0].sum(0) / a_sums[:, g, :, c_index, cls, 1].sum(0)]}
    result = {"smoke_seeds": {k: SMOKE_SEEDS_8_5[k] for k in ("feasibility", "feasibility_shapes")}, "scenes": scenes,
              "latents_identical": identical, "range_edges_m": list(RANGE_EDGES_M),
              "range_band_pixel_shares": [float((bands == b).mean()) for b in range(len(RANGE_EDGES_M) - 1)],
              "seconds_per_scene": {"optical": float(np.mean([t["optical"] for t in timing])),
                                    "acoustic": float(np.mean([t["acoustic"] for t in timing]))},
              "cell_shares": shares, "acoustic_only_share_of_object_pixels_by_family": per_family_acoustic_only_object,
              "effects": effects, "matched_pair": list(MATCHED), "total_seconds": time.time() - started}
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "feasibility.json", clean_json(result))
    print(json.dumps({k: result[k] for k in ("latents_identical", "seconds_per_scene", "cell_shares")}, indent=1))


TEMPORAL = ("now", "before", "not_yet")         # Stage 7.7A categories 1 / 2 / 3-4 inside the dilated box


def temporal(categories):
    """Stage 7.7A categories -> 0 now, 1 before, 2 not yet (3 or 4), 3 outside the dilated box."""
    return np.select([categories == 1, categories == 2, (categories == 3) | (categories == 4)], [0, 1, 2], 3)


def geometry_probe(output, scenes):
    """Shares of the camera x sonar temporal cross-tab inside the dilated box, per-scene pixel counts of the candidate
    primary cells, and range-band shares of the both-now object pixels. Geometry only: no predictor is run."""
    polygons = frozen_polygon_family()
    settings = {"test_seed": SMOKE_SEEDS_8_5["feasibility"], "compositions_shapes_seed": SMOKE_SEEDS_8_5["feasibility_shapes"],
                "test_scenes": scenes}
    held_out = optical_compositions(settings)
    bands = range_bands(POSE, RANGE_EDGES_M)
    cross = np.zeros((3, 3, len(CLASSES)))                                    # camera x sonar x class, inside the box
    outside = np.zeros(len(CLASSES))
    band_counts = np.zeros(len(RANGE_EDGES_M) - 1)
    candidates = {"new_information": (2, 0), "sensing_vs_camera_memory": (1, 0), "prior_only": (2, 2)}
    per_scene = {name: [] for name in list(candidates) + ["optical_only"]}
    with get_context("spawn").Pool(8) as pool:
        for scene in range(scenes):
            families, _, latents = acoustic_scene(settings["test_seed"], scene, polygons, held_out, CONFIG)
            sequences = [(f, latent) for f in FAMILIES for _, latent in latents[f]]
            rendered = pool.map(render_test_sequence, [(latent, {"south": POSE}, {"south": ["clean"]}, CONFIG)
                                                       for _, latent in sequences])
            scene_counts = {name: 0 for name in per_scene}
            for (family, latent), r in zip(sequences, rendered):
                truth = np.asarray(latent.occupancy, dtype=bool)
                positions = np.array([[st.row, st.col] for st in latent.states])
                size = families[family][1]
                codes = r["regions"]["south"]
                camera = temporal(pixel_categories(positions, size, np.asarray(latent.masks, dtype=bool), DILATION))
                sonar = temporal(pixel_categories(positions, size, (codes == OBSERVED) | (codes == LIT), DILATION))
                for cls, member in enumerate((truth, ~truth)):
                    for i in range(3):
                        for j in range(3):
                            cross[i, j, cls] += ((camera == i) & (sonar == j) & member).sum()
                    outside[cls] += ((camera == 3) & member).sum()
                for name, (i, j) in candidates.items():
                    scene_counts[name] += int(((camera == i) & (sonar == j)).sum())
                scene_counts["optical_only"] += int(((camera == 0) & (sonar != 0)).sum())
                both_object = (camera == 0) & (sonar == 0) & truth
                band_counts += [int((both_object & (bands == b)[None]).sum()) for b in range(len(band_counts))]
            for name in per_scene:
                per_scene[name].append(scene_counts[name])
            print(f"geometry scene {scene + 1}/{scenes}", flush=True)
    total = cross.sum((0, 1)) + outside
    shares = {f"camera_{TEMPORAL[i]}__sonar_{TEMPORAL[j]}_{CLASSES[c]}": float(cross[i, j, c] / total[c])
              for i in range(3) for j in range(3) for c in range(len(CLASSES))}
    shares.update({f"outside_box_{CLASSES[c]}": float(outside[c] / total[c]) for c in range(len(CLASSES))})
    distributions = {}
    for name, values in per_scene.items():
        v = np.array(values)
        q = {f"q{int(p * 100)}": float(np.quantile(v, p)) for p in (0, .1, .5, .9, 1)}
        if max(q.values()) >= 10000:                     # large counts are reported as zero-share flags only
            q = {"all_scenes_nonempty": bool((v > 0).all())}
        distributions[name] = {**q, "empty_scene_share": float((v == 0).mean())}
    result = {"scenes": scenes, "box_dilation": DILATION, "cross_tab_shares_of_class": shares,
              "per_scene_box_pixels_of_candidate_cells": distributions,
              "both_now_object_pixels_by_range_band": [float(x / band_counts.sum()) for x in band_counts]}
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "geometry.json", clean_json(result))
    print(json.dumps(result, indent=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scenes", type=int, default=4)
    parser.add_argument("--geometry", action="store_true", help="geometry-only cross-tab of the evidence categories")
    args = parser.parse_args()
    output = args.output.resolve()
    output.relative_to(ROOT / "results" / "stage_8_5")
    if args.geometry:
        geometry_probe(output, args.scenes)
    else:
        probe(output, args.scenes)


if __name__ == "__main__":
    main()
