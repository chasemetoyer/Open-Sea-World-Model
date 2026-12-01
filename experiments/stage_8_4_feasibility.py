"""Stage 8.4 feasibility probe (smoke seeds only; run before the design was settled).

Usage, from the repository root:
  .venv/bin/python experiments/stage_8_4_feasibility.py --output results/stage_8_4/feasibility_<date>

On SMOKE_SEEDS_8_4 'feasibility' scenes (6 scenes, the eight families of src/underwater_sonar_imagination.py
acoustic_scene, standard and degraded), with the frozen Stage 8.2 familiar network (first checkpoint), the frozen Stage
8.3 evidence reader and alpha, and the Stage 7.7C library, it measures where the Stage 7.7C-E code makes assumptions that
acoustic evidence might break:
1. the placement grid: share of answer frames whose filtered object cells do not fit one 20 px canvas (relaxed), share
   with an object-cell component off the object, inference time per frame
2. how the true acoustic shadow splits into evidence, remembered, answer-mask and other pixels
3. the Stage 7.7C identity (answer mask == non-evidence, non-remembered pixels of answer frames)
4. rough shadow Brier of the familiar-network hybrid, smooth, library, library_familiar, library with perfect evidence
   (PRIVILEGED) and the family oracle (PRIVILEGED), with priors calibrated on 32 smoke grammar episodes with the Stage
   7.7C temperature grid; the broad network did not exist yet, so the base outside the answer mask is the familiar
   hybrid here
5. cost per scene
6. how often the convex hull of the object cells is degenerate (2 or fewer vertices)
7. novelty (broad minus familiar log evidence) per family
It writes shares, medians and Brier values only (no pixel counts). Its results shaped three pre-freeze decisions,
disclosed in research/stage_8_4/PROTOCOL.md.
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
from experiments.stage_7_7a import DILATION, FALLBACK, MIN_COUNT
from experiments.stage_8_2 import ORACLE, REFERENCE_MODEL, VELOCITY_SETS, predict_sonar
from experiments.stage_8_2_train import load_network
from experiments.stage_8_3 import build_catalogs
from experiments.stage_8_4_train import SMOKE_SEEDS_8_4, experience, libraries, reader_and_alpha, stage_8_2_networks
from src.underwater_arbitration import log_evidence
from src.underwater_benchmark import STEPS, frozen_polygon_family
from src.underwater_completion import _neighbourhood, convex_hull, fit_isotonic, isotonic_probability, object_cells
from src.underwater_compositional import TAU_GRID, evidence_weights, library_predictive
from src.underwater_grammar import grammar_shapes
from src.underwater_memory import ObjectMemory, estimate_offsets, pixel_categories
from src.underwater_multimodal import SONAR_POSES
from src.underwater_sonar import SonarConfig
from src.underwater_sonar_imagination import (
    FAMILIES, acoustic_scene, grammar_episode_task, imagination_features,
)
from src.underwater_sonar_perception import LIT, OBSERVED, SHADOW, coverage_map
from src.underwater_sonar_reference import (
    PlacementCatalog, outcome_log_table, perfect_geometry_posteriors, render_test_sequence,
)

SCENES, CALIBRATION_EPISODES = 6, 32
CONDITIONS = ("standard", "degraded")
CONFIG = SonarConfig()
POSE = SONAR_POSES["south"]
UNFAMILIAR = FAMILIES[1:7]
LABELS = ("network", "hybrid", "smooth", "library", "library_familiar", "library_perfect", "family_oracle")
PRIORS = ("smooth", "library", "library_familiar", "smooth_perfect", "library_perfect")


def calibrate(pool, reader, alpha, coverage, libs):
    """Smoke calibration with the Stage 7.7C temperature grid (the grid this probe tested)."""
    shapes = grammar_shapes(SMOKE_SEEDS_8_4["feasibility_calibration_shapes"], CALIBRATION_EPISODES,
                            exclude={s.tobytes() for s in libs["library"].masks})[0]
    tasks = [(SMOKE_SEEDS_8_4["feasibility_calibration"], i, shapes[i]) for i in range(CALIBRATION_EPISODES)]
    always = np.ones(STEPS, dtype=bool)
    raw = {name: ([], []) for name in PRIORS}
    for features, truth, codes, _, positions in pool.map(grammar_episode_task, tasks):
        p, evidence = reader.read(features, coverage, POSE)
        offsets, anchored = estimate_offsets(p, evidence)
        true_evidence = (codes == OBSERVED) | (codes == LIT)
        q = np.where(true_evidence, truth, False).astype(np.float64)
        for suffix, pp, ev, off, anc, names in (("", p, evidence, offsets, anchored, ("library", "library_familiar")),
                                                ("_perfect", q, true_evidence, positions, always, ("library",))):
            _, _, f = imagination_features(pp, ev, off, anc, alpha, {n: (libs[n], TAU_GRID) for n in names}, FALLBACK,
                                           MIN_COUNT)
            u = f["unknown"]
            raw[f"smooth{suffix}"][0].append(f["smooth"][u])
            raw[f"smooth{suffix}"][1].append(truth[u])
            for n in names:
                raw[f"{n}{suffix}"][0].append(f[n][:, u])
                raw[f"{n}{suffix}"][1].append(truth[u])
    priors, record = {}, {}
    for name, (xs, ys) in raw.items():
        y = np.concatenate(ys).astype(float)
        entry = {"object_rate": float(y.mean())}
        if name.startswith("smooth"):
            x = np.concatenate(xs)
        else:
            values = np.concatenate(xs, axis=1)
            briers = ((values - y[None]) ** 2).mean(1)
            k = int(np.argmin(briers))
            entry.update(tau=float(TAU_GRID[k]), tau_grid=list(TAU_GRID), raw_brier_by_tau=[float(b) for b in briers],
                         tau_at_grid_edge=bool(k in (0, len(TAU_GRID) - 1)))
            x = values[k]
        fit = fit_isotonic(x, y)
        entry["calibrated_brier"] = float(((isotonic_probability(x, fit) - y) ** 2).mean())
        priors[name], record[name] = {**entry, **fit}, entry
    return priors, record


def components(cells):
    """8-connected component labels 1..n (0 elsewhere)."""
    big = cells.size
    labels = np.where(cells, np.arange(big).reshape(cells.shape), big)
    while True:
        new = np.where(cells, _neighbourhood(labels, np.minimum, big), big)
        if np.array_equal(new, labels):
            break
        labels = new
    out = np.zeros(cells.shape, dtype=int)
    if cells.any():
        _, inverse = np.unique(labels[cells], return_inverse=True)
        out[cells] = inverse.reshape(-1) + 1
    return out


def frame_diagnostics(p, evidence, offsets, anchored, alpha, libs, tau, truth):
    """Per answer frame (the Stage 7.7C memory loop): relaxed, timing, off-object components, hull, novelty, bbox."""
    dilated = truth.copy()
    padded = np.pad(truth, ((0, 0), (1, 1), (1, 1)))
    dilated |= padded[:, 2:, 1:-1] | padded[:, :-2, 1:-1] | padded[:, 1:-1, 2:] | padded[:, 1:-1, :-2]
    memory, out = ObjectMemory(64), []
    for t in range(STEPS):
        if not anchored[t]:
            continue
        memory.update(p[t], evidence[t], offsets[t])
        obj, count = memory.evidence(offsets[t])
        known = count >= 1
        values = np.where(known, (obj + alpha) / (count + 2 * alpha), 0.)
        cells = object_cells(values, known)
        if not cells.any():
            continue
        weights = evidence_weights(values, known)
        started = time.perf_counter()
        _, relaxed = library_predictive(libs["library"], weights, cells, (tau,))
        seconds = time.perf_counter() - started
        labels = components(cells)
        off = sum(not ((labels == k) & dilated[t]).any() for k in range(1, labels.max() + 1))
        rows, cols = np.nonzero(cells)
        out.append({"relaxed": bool(relaxed), "seconds": seconds, "off_object": off > 0,
                    "hull_degenerate": len(convex_hull(np.argwhere(cells))) <= 2,
                    "novelty": float(log_evidence(libs["library"], weights, cells, tau)
                                     - log_evidence(libs["library_familiar"], weights, cells, tau)),
                    "bbox_height": int(rows.max() - rows.min() + 1), "bbox_width": int(cols.max() - cols.min() + 1)})
    return out


def probe(output):
    started = time.time()
    device = pick_device()
    reader, alpha = reader_and_alpha()
    coverage = coverage_map(POSE, CONFIG)
    library, validation = experience()
    libs = libraries(library)
    exclusions = {s.tobytes() for s in library} | {s.tobytes() for s in validation}
    held_out = grammar_shapes(SMOKE_SEEDS_8_4["feasibility_shapes"], 2 * SCENES, min_parts=2, exclude=exclusions)[0]
    polygons = frozen_polygon_family()
    network = load_network(ROOT / stage_8_2_networks()["familiar_1"][0], device)[0]
    table = outcome_log_table(CONFIG, **REFERENCE_MODEL)
    sums = {c: {f: {region: {label: np.zeros(2) for label in LABELS} for region in ("shadow", "completion")}
                for f in FAMILIES} for c in CONDITIONS}
    per_scene = {c: {f: {label: [] for label in LABELS} for f in FAMILIES} for c in CONDITIONS}
    split = {c: {f: np.zeros(4) for f in FAMILIES} for c in CONDITIONS}
    frames = {c: {f: [] for f in FAMILIES} for c in CONDITIONS}
    identity, timing = True, []
    always = np.ones(STEPS, dtype=bool)
    with get_context("spawn").Pool(8) as pool:
        catalogs = build_catalogs(pool)
        priors, calibration = calibrate(pool, reader, alpha, coverage, libs)
        tau, tau_familiar, tau_perfect = (priors[n]["tau"] for n in ("library", "library_familiar", "library_perfect"))
        for scene in range(SCENES):
            scene_started = time.time()
            families, templates, latents = acoustic_scene(SMOKE_SEEDS_8_4["feasibility"], scene, polygons, held_out, CONFIG)
            sequences = [(f, latent) for f in FAMILIES for _, latent in latents[f]]
            rendered = pool.map(render_test_sequence, [(latent, {"south": POSE}, {"south": list(CONDITIONS)}, CONFIG)
                                                       for _, latent in sequences])
            names = families["compositions"][0]
            composition_catalog = PlacementCatalog({n: templates[n] for n in names}, POSE, CONFIG, VELOCITY_SETS,
                                                   mapper=pool.map)
            features = np.stack([[r["features"][("south", c)] for c in CONDITIONS] for r in rendered])
            flat = features.reshape(-1, *features.shape[2:])
            net = predict_sonar(network, flat, coverage, device).reshape(len(sequences), len(CONDITIONS), STEPS, 64, 64)
            scene_sums = {c: {f: {label: np.zeros(2) for label in LABELS} for f in FAMILIES} for c in CONDITIONS}
            for k, (family, latent) in enumerate(sequences):
                truth = np.asarray(latent.occupancy, dtype=bool)
                positions = np.array([[s.row, s.col] for s in latent.states])
                codes, outcomes = rendered[k]["regions"]["south"], rendered[k]["outcomes"]["south"]
                true_evidence = (codes == OBSERVED) | (codes == LIT)
                categories = pixel_categories(positions, families[family][1], true_evidence, DILATION)
                shadow = codes == SHADOW
                regions = {"shadow": shadow, "completion": (categories == 3) | (categories == 4)}
                if family == "compositions":
                    oracle = perfect_geometry_posteriors(composition_catalog, outcomes, table, "cardinal",
                                                         frame_only=False, off_mass=False)[1]
                else:
                    catalog_name, motion = ORACLE[family]
                    catalog = catalogs[catalog_name]
                    chosen = [catalog.names.index(n) for n, _ in latents[family]]
                    oracle = perfect_geometry_posteriors(catalog, outcomes, table, motion, chosen, frame_only=False,
                                                         off_mass=False)[1]
                q = np.where(true_evidence, truth, False).astype(np.float64)
                memory_p, remembered_p, fp = imagination_features(q, true_evidence, positions, always, alpha,
                                                                  {"library": (libs["library"], (tau_perfect,))},
                                                                  FALLBACK, MIN_COUNT)
                for c, condition in enumerate(CONDITIONS):
                    p, evidence = reader.read(features[k, c], coverage, POSE)
                    offsets, anchored = estimate_offsets(p, evidence)
                    try:
                        memory, remembered, f = imagination_features(
                            p, evidence, offsets, anchored, alpha, {"library": (libs["library"], (tau,)),
                                                                    "library_familiar": (libs["library_familiar"],
                                                                                         (tau_familiar,))},
                            FALLBACK, MIN_COUNT)
                    except AssertionError:
                        identity = False
                        raise
                    unknown = f["unknown"]
                    network_c = net[k, c].astype(np.float64)
                    hybrid = np.where(remembered, memory, network_c)
                    preds = {"network": network_c, "hybrid": hybrid,
                             "smooth": np.where(unknown, isotonic_probability(f["smooth"], priors["smooth"]), hybrid),
                             "library": np.where(unknown, isotonic_probability(f["library"][0], priors["library"]), hybrid),
                             "library_familiar": np.where(unknown, isotonic_probability(f["library_familiar"][0],
                                                                                        priors["library_familiar"]),
                                                          hybrid),
                             "library_perfect": np.where(fp["unknown"], isotonic_probability(
                                 fp["library"][0], priors["library_perfect"]), np.where(remembered_p, memory_p, network_c)),
                             "family_oracle": oracle}
                    for label, prediction in preds.items():
                        error = (prediction - truth) ** 2
                        for region, mask in regions.items():
                            sums[condition][family][region][label] += [error[mask].sum(), mask.sum()]
                        scene_sums[condition][family][label] += [error[shadow].sum(), shadow.sum()]
                    split[condition][family] += [(shadow & evidence).sum(), (shadow & remembered).sum(),
                                                 (shadow & unknown).sum(), (shadow & ~evidence & ~remembered & ~unknown).sum()]
                    frames[condition][family] += frame_diagnostics(p, evidence, offsets, anchored, alpha, libs, tau, truth)
            for condition in CONDITIONS:
                for family in FAMILIES:
                    for label in LABELS:
                        e, n = scene_sums[condition][family][label]
                        per_scene[condition][family][label].append(e / n)
            timing.append(time.time() - scene_started)
            print(f"scene {scene + 1}/{SCENES} ({timing[-1]:.1f} s)", flush=True)
    result = {"smoke_seeds": {k: SMOKE_SEEDS_8_4[k] for k in ("feasibility", "feasibility_shapes", "feasibility_calibration",
                                                              "feasibility_calibration_shapes")},
              "scenes": SCENES, "calibration_episodes": CALIBRATION_EPISODES, "calibration": calibration,
              "identity_held_in_every_sequence": identity, "seconds_per_scene": float(np.mean(timing)),
              "total_seconds": time.time() - started, "conditions": {}}
    for condition in CONDITIONS:
        block = {"shadow_brier": {}, "completion_brier": {}, "families": {}, "per_scene_differences": {}}
        groups = {**{f: (f,) for f in FAMILIES}, "unfamiliar_pooled": UNFAMILIAR,
                  "shape_unfamiliar": ("polygons", "geometry", "combined"), "size_or_motion": ("scale_10", "scale_20",
                                                                                            "motion")}
        for group, fams in groups.items():
            for region, key in (("shadow", "shadow_brier"), ("completion", "completion_brier")):
                block[key][group] = {}
                for label in LABELS:
                    total = sum(sums[condition][f][region][label] for f in fams)
                    block[key][group][label] = float(total[0] / total[1])
        for a, b in (("library", "hybrid"), ("smooth", "hybrid"), ("library", "smooth"), ("library_perfect", "library"),
                     ("family_oracle", "library"), ("library", "library_familiar")):
            d = np.mean([np.array(per_scene[condition][f][a]) - np.array(per_scene[condition][f][b]) for f in UNFAMILIAR],
                        axis=0)
            block["per_scene_differences"][f"{a} - {b} (unfamiliar_pooled, family mean per scene)"] = {
                "mean": float(d.mean()), "sd": float(d.std(ddof=1))}
        for family in FAMILIES:
            fr = frames[condition][family]
            novelty = np.array([x["novelty"] for x in fr])
            relaxed = [x["seconds"] for x in fr if x["relaxed"]]
            restricted = [x["seconds"] for x in fr if not x["relaxed"]]
            block["families"][family] = {
                "shadow_split_shares": dict(zip(("evidence", "remembered", "answer_mask", "other"),
                                                (split[condition][family] / split[condition][family].sum()).tolist())),
                "answer_frames_share": len(fr) / (SCENES * 2 * STEPS),
                "relaxed_share": float(np.mean([x["relaxed"] for x in fr])),
                "off_object_component_share": float(np.mean([x["off_object"] for x in fr])),
                "hull_degenerate_share": float(np.mean([x["hull_degenerate"] for x in fr])),
                "bbox_median": [float(np.median([x["bbox_height"] for x in fr])),
                                float(np.median([x["bbox_width"] for x in fr]))],
                "novelty": {"median": float(np.median(novelty)), "q10": float(np.quantile(novelty, .1)),
                            "q90": float(np.quantile(novelty, .9))},
                "seconds_per_frame": {"relaxed": float(np.mean(relaxed)) if relaxed else None,
                                      "restricted": float(np.mean(restricted)) if restricted else None}}
        result["conditions"][condition] = block
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "feasibility.json", clean_json(result))
    print(json.dumps({c: {"shadow_brier": result["conditions"][c]["shadow_brier"]} for c in CONDITIONS}, indent=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.relative_to(ROOT / "results" / "stage_8_4")
    probe(output)


if __name__ == "__main__":
    main()
