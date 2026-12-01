"""Stage 8.2, part 2: sonar-only perception and reconstruction (single test evaluation, statistics, report, verify).

Usage, from the repository root:
  .venv/bin/python experiments/stage_8_2.py --write-protocol
  .venv/bin/python experiments/stage_8_2.py --snapshot-protected
  .venv/bin/python experiments/stage_8_2.py --output results/stage_8_2/<run>           (the single test run)
  .venv/bin/python experiments/stage_8_2.py --pilot --output results/stage_8_2/<pilot>  (power pilot, smoke seed)
  .venv/bin/python experiments/stage_8_2.py --smoke --training results/stage_8_2/<smoke training run>
                                            --output results/stage_8_2/<smoke run>
  .venv/bin/python experiments/stage_8_2.py --finish results/stage_8_2/<run>
  .venv/bin/python experiments/stage_8_2.py --verify results/stage_8_2/<run>

Question: from sonar pings alone, how well is an object's footprint reconstructed on the camera grid, where does the
acoustic evidence suffice, and where does a learned model fall back on familiar-shape priors?

Every test scene holds the seven Stage 7.6 families x 2 shapes x 12 pings (Stage 8.1 `multimodal_scene`; only the
latent episodes are used, no optical image is rendered). Each latent is observed by the frozen Stage 8.1 sonar at the
south pose in the clean, standard and degraded conditions, and at the west pose in the standard condition. Predictors
(PRIVILEGED ones are labelled): the coordinate prior, beam carving, the frame-only and temporal sonar networks
(3 seeds each), and PRIVILEGED: evidence-only region constants, the perfect-geometry familiar-catalog reference
(frame-only and temporal) and the perfect-geometry family oracle. Scores are sums per acoustic region (observed,
lit, mixed, shadow, the camera's strip, the whole tile); per-scene values are ratios of sums.
"""
import argparse
from dataclasses import asdict
import hashlib
import importlib.metadata
import json
from multiprocessing import get_context
from pathlib import Path
import platform
import sys
import time
import warnings

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import clean_json, log, pick_device, sha, write_json
from experiments.stage_8_2_train import (
    MANIFEST, NET_KINDS, OWN_FILES, TRAINING_PROTOCOL_FILE, batch_tensors, check_protected, load_network,
    snapshot_protected,
)
from src.underwater_benchmark import CARDINAL_VELOCITIES, DIAGONAL_VELOCITIES, FAMILIAR_SHAPES, STEPS, frozen_polygon_family
from src.underwater_environment import shape_mask
from src.underwater_discovery import familiar_likeness
from src.underwater_metrics import paired_bootstrap
from src.underwater_multimodal import SONAR_POSES, multimodal_scene
from src.underwater_retest_v2 import DISCOVERY_FAMILIES, discovery_families
from src.underwater_sonar import ACOUSTIC_CONDITIONS, SonarConfig, environment_description
from src.underwater_sonar_perception import (
    BOOTSTRAP_SEED_8_2, CARVING_CLASSES, LIT, MIXED, NEAR_BAND, OBSERVED, OUTSIDE, REGION_NAMES, SHADOW,
    SMOKE_SEEDS_8_2, SUB, TEST_SEED_8_2, Carving, coverage_map,
)
from src.underwater_sonar_reference import (
    PlacementCatalog, outcome_log_table, perfect_geometry_posteriors, render_test_sequence, surface_completion,
)

PROTOCOL_FILE = ROOT / "research" / "stage_8_2" / "protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_8_2"
TRAINING_RUN = "results/stage_8_2/20261130_sonar_perception_v1"     # the frozen training run (part 1)
TEST_SCENES = 48            # from the second power pilot's rule (results/stage_8_2/pilot_20261130_b/pilot.json)
PILOT_SCENES = 24
SMOKE_SCENES = 2
REPLAY_SCENES = 3
WORKERS = 8
CONFIG = SonarConfig()
ANALYSIS_CODE = ("src/underwater_sonar_perception.py", "src/underwater_sonar_reference.py",
                 "experiments/stage_8_2_train.py", "experiments/stage_8_2.py")

POSES = {"south": SONAR_POSES["south"], "west": SONAR_POSES["west"]}
POSE_CONDITIONS = (("south", "clean"), ("south", "standard"), ("south", "degraded"), ("west", "standard"))
PC_NAMES = tuple(f"{p}_{c}" for p, c in POSE_CONDITIONS)
PRIMARY_PC = "south_standard"
POSE_CONDITION_MAP = {"south": ["clean", "standard", "degraded"], "west": ["standard"]}
POSE_NAMES = tuple(POSES)
FAMILIES = DISCOVERY_FAMILIES
FAMILY_GROUPS = {"familiar": ("familiar",), "shape_unfamiliar": ("polygons", "geometry", "combined"),
                 "size_or_motion": ("scale_10", "scale_20", "motion"), "unfamiliar_pooled": DISCOVERY_FAMILIES[1:]}
LABELS = ("coordinate_prior", "carving", "frame_only", "temporal", "carving_perfect", "reference_frame",
          "reference_temporal", "family_oracle")
PRIVILEGED = ("carving_perfect", "reference_frame", "reference_temporal", "family_oracle")
REGIONS = ("observed", "lit", "mixed", "shadow", "strip", "tile")
QUANTITIES = ("n", "n_object", "sse", "sse_object", "tp", "fp", "fn")
FORCING_QUANTITIES = ("diagnostic_frames", "inter_completion", "union_completion", "inter_truth", "union_truth",
                      "likeness_prediction", "likeness_truth")
METRIC_NAMES = ("brier", "balanced_brier", "iou", "recall", "precision", "area_ratio")
REFERENCE_MODEL = {"sigma_bins": 1., "epsilon": .01}
CATALOGS = {"familiar_15": (FAMILIAR_SHAPES, 15), "familiar_10": (FAMILIAR_SHAPES, 10), "familiar_20": (FAMILIAR_SHAPES, 20),
            "geometry_15": (("crescent", "chevron"), 15), "polygons_15": (None, 15)}
VELOCITY_SETS = {"cardinal": CARDINAL_VELOCITIES, "diagonal": DIAGONAL_VELOCITIES}
ORACLE = {"familiar": ("familiar_15", "cardinal"), "polygons": ("polygons_15", "cardinal"),
          "scale_10": ("familiar_10", "cardinal"), "scale_20": ("familiar_20", "cardinal"),
          "geometry": ("geometry_15", "cardinal"), "motion": ("familiar_15", "diagonal"),
          "combined": ("geometry_15", "diagonal")}
EXAMPLE_SCENES = (0, 1)
EXAMPLE_FAMILIES = ("familiar", "geometry")
EXAMPLE_FRAMES = (0, 6, 11)
EXAMPLE_LABELS = ("carving", "frame_only", "temporal", "carving_perfect", "reference_temporal", "family_oracle")
PILOT_RULE = {"candidates": [48, 96, 144, 192, 240], "contrasts": ["P1_frame_only_vs_carving", "P2_temporal_vs_reference",
                                                                   "P3_forcing_temporal"],
              "precision": "1.96 x SD / sqrt(N) <= max(0.25 x |mean|, 0.002), with the pilot's per-scene paired "
                           "differences", "time_cap_minutes": 120,
              "choice": "the smallest candidate meeting the precision rule for all three contrasts whose projected "
                        "evaluation time is within the cap; otherwise the largest candidate within the cap"}


def _c(cid, kind, role, **spec):
    return {"id": cid, "type": kind, "role": role, **spec}


CONTRASTS = [
    _c("P1_frame_only_vs_carving", "predictor", "primary", first="frame_only", second="carving", group="familiar",
       pc=PRIMARY_PC, region="shadow", metric="brier"),
    _c("P2_temporal_vs_reference", "predictor", "primary", first="temporal", second="reference_temporal",
       group="familiar", pc=PRIMARY_PC, region="shadow", metric="brier"),
    _c("P3_forcing_temporal", "forcing", "primary", label="temporal", group="shape_unfamiliar", pc=PRIMARY_PC),
    _c("S1_temporal_vs_frame_only", "predictor", "secondary", first="temporal", second="frame_only", group="familiar",
       pc=PRIMARY_PC, region="shadow", metric="brier"),
    _c("S2_temporal_vs_carving", "predictor", "secondary", first="temporal", second="carving", group="familiar",
       pc=PRIMARY_PC, region="shadow", metric="brier"),
    _c("S3_frame_only_vs_reference_frame", "predictor", "secondary", first="frame_only", second="reference_frame",
       group="familiar", pc=PRIMARY_PC, region="shadow", metric="brier"),
    _c("S4_gap_shape_unfamiliar", "group", "secondary", label="temporal", first="shape_unfamiliar", second="familiar",
       pc=PRIMARY_PC, region="shadow", metric="balanced_brier"),
    _c("S5_gap_size_or_motion", "group", "secondary", label="temporal", first="size_or_motion", second="familiar",
       pc=PRIMARY_PC, region="shadow", metric="balanced_brier"),
    _c("S6_temporal_vs_carving_unfamiliar", "predictor", "secondary", first="temporal", second="carving",
       group="shape_unfamiliar", pc=PRIMARY_PC, region="shadow", metric="brier"),
    _c("S7_forcing_frame_only", "forcing", "secondary", label="frame_only", group="shape_unfamiliar", pc=PRIMARY_PC),
    _c("S8_temporal_vs_oracle_unfamiliar", "predictor", "secondary", first="temporal", second="family_oracle",
       group="shape_unfamiliar", pc=PRIMARY_PC, region="shadow", metric="brier"),
    _c("S9_degraded_vs_standard", "pc", "secondary", label="temporal", first="south_degraded", second=PRIMARY_PC,
       group="familiar", region="shadow", metric="brier"),
    _c("S10_clean_vs_standard", "pc", "secondary", label="temporal", first="south_clean", second=PRIMARY_PC,
       group="familiar", region="shadow", metric="brier"),
    _c("S11_west_vs_south", "pc", "secondary", label="temporal", first="west_standard", second=PRIMARY_PC,
       group="familiar", region="shadow", metric="balanced_brier"),
    _c("S12_reference_west_vs_south", "pc", "secondary", label="reference_temporal", first="west_standard",
       second=PRIMARY_PC, group="familiar", region="shadow", metric="balanced_brier"),
    _c("S13_temporal_vs_carving_observed", "predictor", "secondary", first="temporal", second="carving",
       group="familiar", pc=PRIMARY_PC, region="observed", metric="brier"),
    _c("S14_temporal_vs_carving_tile", "predictor", "secondary", first="temporal", second="carving", group="familiar",
       pc=PRIMARY_PC, region="tile", metric="brier"),
    _c("S15_familiar_likeness_temporal", "likeness", "secondary", label="temporal", group="shape_unfamiliar",
       pc=PRIMARY_PC),
]
VERDICT_RULES = {
    "P1": {"contrast": "P1_frame_only_vs_carving",
           "question": "Does a learned single-ping network infer hidden structure beyond evidence-only carving "
                       "(familiar shapes, shadow region, plain Brier)?",
           "supported": "95% interval entirely below 0", "contradicted": "95% interval entirely above 0",
           "otherwise": "inconclusive"},
    "P2": {"contrast": "P2_temporal_vs_reference", "descriptive": True,
           "question": "How far is the temporal network from the PRIVILEGED perfect-geometry evidence limit (familiar "
                       "shapes, shadow region)? Also reported: the share of the carving-to-reference gap it closes.",
           "flag": "95% interval entirely below 0: the reference is not a bound here"},
    "P3": {"contrast": "P3_forcing_temporal",
           "question": "On shape-unfamiliar objects, does the temporal network complete the shadow region as a "
                       "familiar shape (IoU with the familiar completion minus IoU with the truth, diagnostic frames)?",
           "supported": "95% interval entirely above 0", "contradicted": "95% interval entirely below 0",
           "otherwise": "inconclusive"},
}


# ----------------------------------------------------------------------------- protocol and protected files

def network_names(seeds):
    return [f"{kind}_s{seed}" for kind in NET_KINDS for seed in seeds]


def predictor_names(seeds):
    return ["coordinate_prior", "carving", *network_names(seeds), *PRIVILEGED]


def label_members(seeds):
    out = {label: [label] for label in LABELS}
    for kind in NET_KINDS:
        out[kind] = [f"{kind}_s{seed}" for seed in seeds]
    return out


def training_artifacts(training_run):
    folder = ROOT / training_run / "training"
    names = sorted(str(p.relative_to(ROOT)) for p in folder.rglob("*")
                   if p.is_file() and (p.suffix == ".pt" or p.name in ("baselines.json", "coordinate_prior.npy",
                                                                       "training_protocol_used.json")))
    return {name: sha(ROOT / name) for name in names}


def protocol_settings(mode="test", training_run=None):
    if mode not in ("test", "pilot", "smoke"):
        raise ValueError("mode must be test, pilot or smoke")
    if mode == "smoke":
        if training_run is None:
            raise ValueError("a smoke evaluation needs a smoke training run")
    else:
        training_run = TRAINING_RUN
    if mode == "test" and TEST_SCENES is None:
        raise ValueError("TEST_SCENES is set from the power pilot before the protocol is frozen")
    training = json.loads((ROOT / training_run / "training" / "training_protocol_used.json").read_text())
    if mode != "smoke" and training != json.loads(TRAINING_PROTOCOL_FILE.read_text()):
        raise AssertionError("the training run does not use the frozen training protocol")
    seeds = training["training"]["seeds"]
    settings = {
        "stage": "8.2", "version": 1, "mode": mode, "smoke": mode == "smoke",
        "question": "From sonar pings alone, how well is the footprint reconstructed on the camera grid; where does "
                    "the acoustic evidence suffice, and where does a learned model fall back on familiar priors?",
        "acoustic_environment": environment_description(CONFIG),
        "test_seed": {"test": TEST_SEED_8_2, "pilot": SMOKE_SEEDS_8_2["pilot"], "smoke": SMOKE_SEEDS_8_2["test"]}[mode],
        "test_scenes": {"test": TEST_SCENES, "pilot": PILOT_SCENES, "smoke": SMOKE_SCENES}[mode],
        "scenes": "Stage 8.1 multimodal_scene(seed, index, frozen polygons, no optical conditions): the seven Stage 7.6 "
                  "families x 2 shapes x 12 frames, paired by one nuisance draw per scene; the strip width cycles "
                  "0.10/0.25/0.40 by scene index (it only defines the camera-strip region here)",
        "families": {name: {"shapes": ("the scene's pair of the eight frozen Stage 7.6 polygons, cycled by scene index"
                                       if name == "polygons" else list(shapes)), "size": size, "motion": motion}
                     for name, (shapes, size, motion) in discovery_families(0, frozen_polygon_family()).items()},
        "family_groups": {k: list(v) for k, v in FAMILY_GROUPS.items()},
        "poses": {name: asdict(pose) for name, pose in POSES.items()},
        "pose_conditions": list(PC_NAMES), "primary_pose_condition": PRIMARY_PC,
        "acoustic_conditions": {name: asdict(c) for name, c in ACOUSTIC_CONDITIONS.items()},
        "training_run": training_run,
        "training_artifacts_sha256": training_artifacts(training_run),
        "network_seeds": seeds,
        "predictors": {
            "coordinate_prior": "per-pixel mean training occupancy (no sonar input)",
            "carving": f"non-learned beam carving on the maximum channel (classes {list(CARVING_CLASSES)}, near band "
                       f"{NEAR_BAND} m), threshold and constants fitted on training episodes",
            "frame_only": "PerceptionNet with memory reset every frame (3 seeds, averaged per scene)",
            "temporal": "PerceptionNet with ConvGRU memory over pings 0..t (3 seeds, averaged per scene)",
            "carving_perfect": "PRIVILEGED: training object rate of each true acoustic region (evidence only, flat prior)",
            "reference_frame": "PRIVILEGED perfect-geometry reference: Bayes over the familiar catalog (square, "
                               "triangle, size 15) and positions given ping t's first-hit outcomes, exact prior "
                               "marginal of the position at t under cardinal motion",
            "reference_temporal": "PRIVILEGED perfect-geometry reference: Bayes over familiar-catalog paths (template, "
                                  "start, 12 cardinal velocities) given pings 0..t, uniform prior",
            "family_oracle": "PRIVILEGED perfect-geometry oracle: as reference_temporal but told the family's two "
                             "templates, size and motion set"},
        "privileged": list(PRIVILEGED),
        "reference_observation_model": {**REFERENCE_MODEL,
                                        "outcome": "per fine ray: first-hit range bin inside the window, NONE, or "
                                                   "NEAR (blocked before min range)",
                                        "likelihood": "independent rays; P(observed | hypothesised) from "
                                                      "outcome_log_table (fixed, not fitted)",
                                        "diagnostic": "posterior mass on hypotheses whose outcomes differ from the "
                                                      "observed ones on some ray (familiar reference on the familiar "
                                                      "family; family oracle on every family)"},
        "inputs": {"features": f"mean/max/min over {SUB} x {SUB} sub-points of the scan-converted display",
                   "mask": "coverage map", "same_as_training": True},
        "regions": {"observed": "object pixels carrying an imaged first hit", "lit": "wholly ensonified",
                    "mixed": "partly ensonified, no first hit", "shadow": "wholly behind the first hits (primary)",
                    "strip": "the camera's strip (latent validity mask false) inside the window",
                    "tile": "every pixel inside the window", "source": "evaluator-only AcousticTruth"},
        "quantities": list(QUANTITIES), "metrics": list(METRIC_NAMES), "threshold": .5,
        "metric_conventions": {"iou": "tp / (tp + fp + fn) with prediction >= 0.5; undefined only when that sum is 0 "
                                      "(unlike Stage 7.2, a region with no object pixels but false positives scores 0)",
                               "balanced_brier": "mean of the object-pixel and free-pixel Brier; used for the "
                                                 "cross-population contrasts (S4, S5, S11, S12), whose shadow base "
                                                 "rates differ",
                               "area_ratio": "(tp + fp) / (tp + fn): predicted object area (>= 0.5) over true object "
                                             "area in the region; descriptive, added after the first power pilot"},
        "aggregation": "per scene, family and predictor: sums over the family's two shapes and 12 frames, then ratios "
                       "(Brier = sum of squared errors / pixels); network seeds averaged per scene; groups = mean of "
                       "their families per scene; scenes are the bootstrap unit",
        "forcing": {"completion": "src/underwater_sonar_reference.py surface_completion: the familiar template "
                                  "placement (square, triangle; size 15) covering the most observed object pixels, "
                                  "ties to the fewest lit pixels, then to the first maximum (the square)",
                    "completion_history": "replaces Stage 7.2 familiar_completion (equal weights), which degenerated "
                                          "on the first power pilot (see PROTOCOL.md)",
                    "diagnostic_frames": "frames with at least one observed object pixel and one object pixel in "
                                         "shadow", "statistic": "per scene IoU(prediction >= 0.5, completion) - "
                                                                "IoU(prediction >= 0.5, truth) inside the shadow region, "
                                                                "ratios of sums over diagnostic frames",
                    "familiar_likeness": "secondary, descriptive (S15): per diagnostic frame, src/underwater_discovery.py "
                                         "familiar_likeness (best IoU with any placement of a size-15 square or "
                                         "triangle) of the whole thresholded prediction minus that of the true mask; "
                                         "per scene the mean over diagnostic frames"},
        "bootstrap": {"replicates": 2000, "seed": BOOTSTRAP_SEED_8_2, "interval": "95% percentile, scene-paired"},
        "contrasts": CONTRASTS, "verdict_rules": VERDICT_RULES, "pilot_rule": PILOT_RULE,
        "evaluation_device": "mps (networks); numpy CPU for everything else",
        "replay": {"scenes": REPLAY_SCENES, "relative_tolerance": 1e-6},
        "visualization": {"scenes": list(EXAMPLE_SCENES), "families": list(EXAMPLE_FAMILIES),
                          "frames": list(EXAMPLE_FRAMES), "labels": list(EXAMPLE_LABELS), "seed": seeds[0]},
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
        "training_protocol_sha256": None if mode == "smoke" else sha(TRAINING_PROTOCOL_FILE),
    }
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    write_json(PROTOCOL_FILE, protocol_settings("test"))
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


# ----------------------------------------------------------------------------- models and references

def predict_sonar(model, features, coverage, device, batch=32):
    """Occupancy probabilities [N, T, 64, 64] float32 for features [N, T, 64, 64, 3], inputs built exactly as in
    training (experiments/stage_8_2_train.py batch_tensors)."""
    model.eval()
    dummy = np.zeros(features.shape[:4], dtype=bool)
    out = []
    with torch.no_grad():
        for start in range(0, len(features), batch):
            frames, masks, _ = batch_tensors({"features": features, "occupancy": dummy}, slice(start, start + batch),
                                             coverage, device)
            out.append(torch.sigmoid(model(frames, masks)[:, :, 0]).cpu().numpy())
    return np.concatenate(out)


def load_models(settings, device):
    folder = ROOT / settings["training_run"] / "training"
    nets = {name: load_network(folder / "checkpoints" / f"{name.rsplit('_s', 1)[0]}_seed{name.rsplit('_s', 1)[1]}.pt",
                               device)[0] for name in network_names(settings["network_seeds"])}
    baselines = json.loads((folder / "baselines.json").read_text())
    carving = Carving(baselines["carving"]["threshold"], tuple(baselines["carving"]["values"][c] for c in CARVING_CLASSES))
    regions = np.array([baselines["carving_perfect"]["values"][r] for r in REGION_NAMES], dtype=np.float32)
    prior = np.load(folder / "coordinate_prior.npy").astype(np.float32)
    return nets, carving, regions, prior


def build_catalogs(pool):
    polygons = frozen_polygon_family()
    catalogs = {}
    for pose_name, pose in POSES.items():
        catalogs[pose_name] = {}
        for name, (shapes, size) in CATALOGS.items():
            templates = ({n: polygons[n] for n in sorted(polygons)} if shapes is None
                         else {n: shape_mask(n, size) for n in shapes})
            catalogs[pose_name][name] = PlacementCatalog(templates, pose, CONFIG, VELOCITY_SETS, mapper=pool.map)
    return catalogs


# ----------------------------------------------------------------------------- one test scene

def region_masks(codes, latent):
    strip = ~np.asarray(latent.masks, dtype=bool)
    inside = codes != OUTSIDE
    return np.stack([codes == OBSERVED, codes == LIT, codes == MIXED, codes == SHADOW, strip & inside, inside])


def sequence_sums(probabilities, truth, masks, completion, codes, templates):
    """Region sums [P, R, Q], per-frame shadow sums [P, T, 2] and forcing sums [P, F] for one sequence."""
    p = np.asarray(probabilities, dtype=np.float64)                          # [P, T, H, W]
    y = np.asarray(truth, dtype=bool)
    err = (p - y[None]) ** 2
    predicted = p >= .5
    sums = np.zeros((len(p), len(REGIONS), len(QUANTITIES)))
    for r, m in enumerate(masks):
        mo = m & y
        sums[:, r, 0] = m.sum()
        sums[:, r, 1] = mo.sum()
        sums[:, r, 2] = (err * m).sum((1, 2, 3))
        sums[:, r, 3] = (err * mo).sum((1, 2, 3))
        sums[:, r, 4] = (predicted & mo).sum((1, 2, 3))
        sums[:, r, 5] = (predicted & (m & ~y)).sum((1, 2, 3))
        sums[:, r, 6] = (~predicted & mo).sum((1, 2, 3))
    shadow = masks[REGIONS.index("shadow")]
    frames = np.stack([(err * shadow).sum((2, 3)), np.broadcast_to(shadow.sum((1, 2)), err.shape[:2])], -1)
    diagnostic = (codes == OBSERVED).any((1, 2)) & (y & shadow).any((1, 2))
    d = shadow & diagnostic[:, None, None]
    likeness_prediction, likeness_truth = np.zeros(len(p)), 0.
    if diagnostic.any():
        likeness_truth = float(familiar_likeness(torch.from_numpy(y[diagnostic]), templates).double().sum())
        for k in range(len(p)):
            likeness_prediction[k] = float(familiar_likeness(torch.from_numpy(predicted[k][diagnostic]), templates)
                                           .double().sum())
    forcing = np.stack([np.full(len(p), diagnostic.sum()),
                        (predicted & completion & d).sum((1, 2, 3)), ((predicted | completion) & d).sum((1, 2, 3)),
                        (predicted & y & d).sum((1, 2, 3)), ((predicted | y) & d).sum((1, 2, 3)),
                        likeness_prediction, np.full(len(p), likeness_truth)], -1)
    return sums, frames, forcing


def composition(codes, latent):
    """Per frame and region code: [pixels, object pixels, strip pixels, strip object pixels], [T, 5, 4]."""
    y = np.asarray(latent.occupancy, dtype=bool)
    strip = ~np.asarray(latent.masks, dtype=bool)
    out = np.zeros((len(codes), len(REGION_NAMES), 4))
    for r in range(len(REGION_NAMES)):
        m = codes == r
        out[:, r] = np.stack([m.sum((1, 2)), (m & y).sum((1, 2)), (m & strip).sum((1, 2)),
                              (m & y & strip).sum((1, 2))], -1)
    return out


def scene_evaluation(settings, scene, context, keep_examples=False):
    """Everything for one test scene. Returns (arrays, digest hex, examples)."""
    nets, carving, region_values, prior, catalogs, table, pool, device, polygons, coverage = (
        context[k] for k in ("nets", "carving", "region_values", "prior", "catalogs", "table", "pool", "device",
                             "polygons", "coverage"))
    names = predictor_names(settings["network_seeds"])
    families = multimodal_scene(settings["test_seed"], scene, polygons, {}, CONFIG)
    sequences = [(f, s, name, latent) for f in FAMILIES for s, (name, latent, _) in enumerate(families[f])]
    rendered = pool.map(render_test_sequence, [(latent, POSES, POSE_CONDITION_MAP, CONFIG) for *_, latent in sequences])
    digest = hashlib.sha256()
    for (_, _, _, latent), r in zip(sequences, rendered):
        digest.update(r["sha256"].encode())
        digest.update(np.ascontiguousarray(latent.occupancy).tobytes())
        digest.update(np.ascontiguousarray(latent.masks).tobytes())
    features = np.stack([[r["features"][pc] for pc in POSE_CONDITIONS] for r in rendered])    # [S, PC, T, H, W, 3]
    count = len(sequences)
    net_predictions = {}
    for pose_name in POSE_NAMES:
        columns = [c for c, (p, _) in enumerate(POSE_CONDITIONS) if p == pose_name]
        block = features[:, columns].reshape(-1, *features.shape[2:])
        for name, model in nets.items():
            out = predict_sonar(model, block, coverage[pose_name], device).reshape(count, len(columns), *block.shape[1:4])
            net_predictions.setdefault(name, np.zeros(features.shape[:5], dtype=np.float32))[:, columns] = out
    familiar_templates = np.stack([shape_mask(n, 15) for n in FAMILIAR_SHAPES])
    sums = np.zeros((len(FAMILIES), 2, len(PC_NAMES), len(names), len(REGIONS), len(QUANTITIES)))
    frames = np.zeros((len(FAMILIES), 2, len(PC_NAMES), len(names), STEPS, 2))
    forcing = np.zeros((len(FAMILIES), 2, len(PC_NAMES), len(names), len(FORCING_QUANTITIES)))
    comp = np.zeros((len(FAMILIES), 2, len(POSE_NAMES), STEPS, len(REGION_NAMES), 4))
    off_mass = np.full((len(FAMILIES), 2, len(POSE_NAMES), 3), np.nan)   # reference frame, reference temporal, oracle
    examples = {}
    for k, (family, s, shape, latent) in enumerate(sequences):
        f = FAMILIES.index(family)
        truth = np.asarray(latent.occupancy, dtype=bool)
        catalog_name, motion = ORACLE[family]
        oracle_names = [n for n, _, _ in families[family]]          # the family's two templates
        for q, pose_name in enumerate(POSE_NAMES):
            codes = rendered[k]["regions"][pose_name]
            outcomes = rendered[k]["outcomes"][pose_name]
            masks = region_masks(codes, latent)
            comp[f, s, q] = composition(codes, latent)
            completion = surface_completion(codes == OBSERVED, codes == LIT, familiar_templates)
            familiar = catalogs[pose_name]["familiar_15"]
            ref_frame, ref_temporal, off_f, off_t = perfect_geometry_posteriors(
                familiar, outcomes, table, "cardinal", off_mass=(family == "familiar"))
            oracle_catalog = catalogs[pose_name][catalog_name]
            chosen = [oracle_catalog.names.index(n) for n in oracle_names]
            _, oracle, _, off_o = perfect_geometry_posteriors(oracle_catalog, outcomes, table, motion, templates=chosen,
                                                              frame_only=False, off_mass=True)
            if family == "familiar":
                off_mass[f, s, q, 0], off_mass[f, s, q, 1] = off_f.max(), off_t.max()
            off_mass[f, s, q, 2] = off_o.max()
            privileged = {"carving_perfect": region_values[codes], "reference_frame": ref_frame,
                          "reference_temporal": ref_temporal, "family_oracle": oracle}
            for c, (pc_pose, condition) in enumerate(POSE_CONDITIONS):
                if pc_pose != pose_name:
                    continue
                feats = features[k, c]
                probabilities = {"coordinate_prior": np.broadcast_to(prior, truth.shape),
                                 "carving": carving.predict(feats, coverage[pose_name], POSES[pose_name]),
                                 **{name: net_predictions[name][k, c] for name in nets}, **privileged}
                stack = np.stack([probabilities[name] for name in names])
                sums[f, s, c], frames[f, s, c], forcing[f, s, c] = sequence_sums(stack, truth, masks, completion, codes,
                                                                                 familiar_templates)
                if (keep_examples and family in EXAMPLE_FAMILIES and PC_NAMES[c] == PRIMARY_PC):
                    key = f"scene{scene}_{family}_{shape}"
                    t = list(EXAMPLE_FRAMES)
                    examples[f"{key}_features"] = feats[t]
                    examples[f"{key}_truth"] = truth[t]
                    examples[f"{key}_regions"] = codes[t]
                    examples[f"{key}_completion"] = completion[t]
                    examples[f"{key}_strip"] = ~np.asarray(latent.masks, dtype=bool)[t]
                    seed = settings["visualization"]["seed"]
                    for label in EXAMPLE_LABELS:
                        member = f"{label}_s{seed}" if label in NET_KINDS else label
                        examples[f"{key}_{label}"] = np.asarray(probabilities[member], dtype=np.float32)[t]
    return {"sums": sums, "frames": frames, "forcing": forcing, "composition": comp, "off_mass": off_mass}, \
        digest.hexdigest(), examples


def evaluation_context(settings, pool, device):
    nets, carving, region_values, prior = load_models(settings, device)
    return {"nets": nets, "carving": carving, "region_values": region_values, "prior": prior,
            "catalogs": build_catalogs(pool), "table": outcome_log_table(CONFIG, **REFERENCE_MODEL), "pool": pool,
            "device": device, "polygons": frozen_polygon_family(),
            "coverage": {name: coverage_map(pose, CONFIG) for name, pose in POSES.items()}}


def evaluate(settings, context, log_path=None, scenes=None, keep_examples=True):
    count = settings["test_scenes"] if scenes is None else scenes
    parts, digests, examples = [], [], {}
    started = time.time()
    for scene in range(count):
        arrays, digest, ex = scene_evaluation(settings, scene, context, keep_examples and scene in EXAMPLE_SCENES)
        parts.append(arrays)
        digests.append(digest)
        examples.update(ex)
        if scene % 4 == 0 or scene == count - 1:
            log(f"evaluated scene {scene + 1}/{count} ({time.time() - started:.0f} s)", log_path)
    raw = {key: np.stack([p[key] for p in parts]) for key in parts[0]}
    raw.update(predictors=np.array(predictor_names(settings["network_seeds"])), families=np.array(FAMILIES),
               pose_conditions=np.array(PC_NAMES), regions=np.array(REGIONS), quantities=np.array(QUANTITIES),
               forcing_quantities=np.array(FORCING_QUANTITIES), region_codes=np.array(REGION_NAMES))
    return raw, digests, examples, time.time() - started


# ----------------------------------------------------------------------------- statistics

def nanmean(values, axis=None):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmean(values, axis=axis)


def ratio(numerator, denominator):
    numerator, denominator = np.asarray(numerator, dtype=float), np.asarray(denominator, dtype=float)
    out = np.full(np.broadcast(numerator, denominator).shape, np.nan)
    np.divide(numerator, denominator, out=out, where=denominator > 0)
    return out


def metric_values(sums, metric):
    """sums [..., Q] -> metric [...] (NaN where undefined)."""
    n, n_obj, sse, sse_obj, tp, fp, fn = (sums[..., i] for i in range(len(QUANTITIES)))
    if metric == "brier":
        return ratio(sse, n)
    if metric == "balanced_brier":
        return .5 * (ratio(sse_obj, n_obj) + ratio(sse - sse_obj, n - n_obj))
    if metric == "iou":
        return ratio(tp, tp + fp + fn)
    if metric == "recall":
        return ratio(tp, tp + fn)
    if metric == "precision":
        return ratio(tp, tp + fp)
    if metric == "area_ratio":
        return ratio(tp + fp, tp + fn)
    raise ValueError(metric)


def scene_values(raw, settings, label, group, pc, region, metric):
    """Per-scene values [N] of one label (seeds averaged), family group, pose-condition, region and metric."""
    names = list(raw["predictors"])
    members = [names.index(m) for m in label_members(settings["network_seeds"])[label]]
    c, r = PC_NAMES.index(pc), REGIONS.index(region)
    per_family = []
    for family in FAMILY_GROUPS.get(group, (group,)):
        f = FAMILIES.index(family)
        s = raw["sums"][:, f, :, c][:, :, members, r].sum(1)        # [N, members, Q]: the family's two shapes
        per_family.append(nanmean(metric_values(s, metric), axis=1))
    return nanmean(np.stack(per_family), axis=0)


def forcing_values(raw, settings, label, group, pc):
    names = list(raw["predictors"])
    members = [names.index(m) for m in label_members(settings["network_seeds"])[label]]
    c = PC_NAMES.index(pc)
    per_family = []
    for family in FAMILY_GROUPS.get(group, (group,)):
        f = FAMILIES.index(family)
        s = raw["forcing"][:, f, :, c][:, :, members].sum(1)         # [N, members, F]
        value = ratio(s[..., 1], s[..., 2]) - ratio(s[..., 3], s[..., 4])
        per_family.append(nanmean(value, axis=1))
    return nanmean(np.stack(per_family), axis=0)


def likeness_values(raw, settings, label, group, pc):
    """Per scene: mean familiar likeness of the thresholded prediction minus that of the truth, diagnostic frames."""
    names = list(raw["predictors"])
    members = [names.index(m) for m in label_members(settings["network_seeds"])[label]]
    c = PC_NAMES.index(pc)
    per_family = []
    for family in FAMILY_GROUPS.get(group, (group,)):
        f = FAMILIES.index(family)
        s = raw["forcing"][:, f, :, c][:, :, members].sum(1)         # [N, members, F]
        value = ratio(s[..., 5], s[..., 0]) - ratio(s[..., 6], s[..., 0])
        per_family.append(nanmean(value, axis=1))
    return nanmean(np.stack(per_family), axis=0)


def forcing_parts(raw, settings, label, group, pc):
    names = list(raw["predictors"])
    members = [names.index(m) for m in label_members(settings["network_seeds"])[label]]
    c = PC_NAMES.index(pc)
    out = {"completion_iou": [], "truth_iou": [], "diagnostic_frames": 0}
    for family in FAMILY_GROUPS.get(group, (group,)):
        f = FAMILIES.index(family)
        s = raw["forcing"][:, f, :, c][:, :, members].sum(1)
        out["completion_iou"].append(nanmean(ratio(s[..., 1], s[..., 2]), axis=1))
        out["truth_iou"].append(nanmean(ratio(s[..., 3], s[..., 4]), axis=1))
        out["diagnostic_frames"] += int(raw["forcing"][:, f, :, c, members[0], 0].sum())
    return {"completion_iou": summary_mean(nanmean(np.stack(out["completion_iou"]), axis=0)),
            "truth_iou": summary_mean(nanmean(np.stack(out["truth_iou"]), axis=0)),
            "diagnostic_frames": out["diagnostic_frames"]}


def summary_mean(values):
    values = np.asarray(values, dtype=float)
    finite = np.isfinite(values)
    return {"mean": float(values[finite].mean()) if finite.any() else None, "scenes": int(finite.sum())}


def contrast_differences(raw, settings, spec):
    if spec["type"] == "predictor":
        a = scene_values(raw, settings, spec["first"], spec["group"], spec["pc"], spec["region"], spec["metric"])
        b = scene_values(raw, settings, spec["second"], spec["group"], spec["pc"], spec["region"], spec["metric"])
    elif spec["type"] == "group":
        a = scene_values(raw, settings, spec["label"], spec["first"], spec["pc"], spec["region"], spec["metric"])
        b = scene_values(raw, settings, spec["label"], spec["second"], spec["pc"], spec["region"], spec["metric"])
    elif spec["type"] == "pc":
        a = scene_values(raw, settings, spec["label"], spec["group"], spec["first"], spec["region"], spec["metric"])
        b = scene_values(raw, settings, spec["label"], spec["group"], spec["second"], spec["region"], spec["metric"])
    elif spec["type"] == "forcing":
        return forcing_values(raw, settings, spec["label"], spec["group"], spec["pc"]), None, None
    elif spec["type"] == "likeness":
        return likeness_values(raw, settings, spec["label"], spec["group"], spec["pc"]), None, None
    else:
        raise ValueError(spec["type"])
    return a - b, a, b


def contrast_result(raw, settings, spec):
    difference, a, b = contrast_differences(raw, settings, spec)
    boot = settings["bootstrap"]
    result = {**spec, **paired_bootstrap(difference, boot["replicates"], boot["seed"])}
    if a is not None:
        result["first_mean"], result["second_mean"] = summary_mean(a)["mean"], summary_mean(b)["mean"]
    elif spec["type"] == "forcing":
        result.update(forcing_parts(raw, settings, spec["label"], spec["group"], spec["pc"]))
    else:
        result.update(likeness_parts(raw, settings, spec["label"], spec["group"], spec["pc"]))
    return result


def likeness_parts(raw, settings, label, group, pc):
    names = list(raw["predictors"])
    members = [names.index(m) for m in label_members(settings["network_seeds"])[label]]
    c = PC_NAMES.index(pc)
    prediction, truth = [], []
    for family in FAMILY_GROUPS.get(group, (group,)):
        f = FAMILIES.index(family)
        s = raw["forcing"][:, f, :, c][:, :, members].sum(1)
        prediction.append(nanmean(ratio(s[..., 5], s[..., 0]), axis=1))
        truth.append(nanmean(ratio(s[..., 6], s[..., 0]), axis=1))
    return {"likeness_prediction": summary_mean(nanmean(np.stack(prediction), axis=0)),
            "likeness_truth": summary_mean(nanmean(np.stack(truth), axis=0))}


def closure(raw, settings, group="familiar", pc=PRIMARY_PC, region="shadow"):
    """Share of the carving-to-reference gap closed by the temporal network: ratio of scene means, bootstrapped."""
    carve = scene_values(raw, settings, "carving", group, pc, region, "brier")
    net = scene_values(raw, settings, "temporal", group, pc, region, "brier")
    ref = scene_values(raw, settings, "reference_temporal", group, pc, region, "brier")
    ok = np.isfinite(carve) & np.isfinite(net) & np.isfinite(ref)
    carve, net, ref = carve[ok], net[ok], ref[ok]
    if not ok.any() or carve.mean() - ref.mean() <= 0:
        return {"share": None, "low": None, "high": None, "scenes": int(ok.sum())}
    boot = settings["bootstrap"]
    rng = np.random.default_rng(boot["seed"])
    index = rng.integers(len(carve), size=(boot["replicates"], len(carve)))
    shares = (carve[index].mean(1) - net[index].mean(1)) / (carve[index].mean(1) - ref[index].mean(1))
    return {"share": float((carve.mean() - net.mean()) / (carve.mean() - ref.mean())),
            "low": float(np.quantile(shares, .025)), "high": float(np.quantile(shares, .975)), "scenes": int(ok.sum())}


def verdicts(contrasts):
    by_id = {c["id"]: c for c in contrasts}
    out = {}
    for key, rule in VERDICT_RULES.items():
        c = by_id[rule["contrast"]]
        low, high = c["low"], c["high"]
        if low is None:
            out[key] = "undefined"
        elif rule.get("descriptive"):
            out[key] = "flag: the reference is not a bound here" if high < 0 else "descriptive (gap reported)"
        elif key == "P1":
            out[key] = "supported" if high < 0 else "contradicted" if low > 0 else "inconclusive"
        else:
            out[key] = "supported" if low > 0 else "contradicted" if high < 0 else "inconclusive"
    return out


def summarize(raw, settings):
    groups = list(FAMILIES) + [g for g in FAMILY_GROUPS if g not in FAMILIES]
    tables = {}
    for group in groups:
        tables[group] = {}
        for pc in PC_NAMES:
            tables[group][pc] = {label: {region: {metric: summary_mean(scene_values(raw, settings, label, group, pc,
                                                                                    region, metric))["mean"]
                                                  for metric in METRIC_NAMES} for region in REGIONS}
                                 for label in LABELS}
    by_frame = {}
    names = list(raw["predictors"])
    members = label_members(settings["network_seeds"])
    for group in ("familiar", "shape_unfamiliar"):
        by_frame[group] = {}
        for label in ("carving", "frame_only", "temporal", "reference_frame", "reference_temporal", "family_oracle"):
            idx = [names.index(m) for m in members[label]]
            c = PC_NAMES.index(PRIMARY_PC)
            per_family = []
            for family in FAMILY_GROUPS[group]:
                f = FAMILIES.index(family)
                s = raw["frames"][:, f, :, c][:, :, idx].sum(1)           # [N, members, T, 2]
                per_family.append(nanmean(ratio(s[..., 0], s[..., 1]), axis=1))
            values = nanmean(np.stack(per_family), axis=0)               # [N, T]
            by_frame[group][label] = [summary_mean(values[:, t])["mean"] for t in range(STEPS)]
    per_seed = {}
    for kind in NET_KINDS:
        per_seed[kind] = {}
        for name in members[kind]:
            p = names.index(name)
            s = raw["sums"][:, FAMILIES.index("familiar"), :, PC_NAMES.index(PRIMARY_PC), p, REGIONS.index("shadow")].sum(1)
            per_seed[kind][name] = summary_mean(metric_values(s, "brier"))["mean"]
    contrasts = [contrast_result(raw, settings, spec) for spec in CONTRASTS]
    comp = raw["composition"]                                            # [N, F, 2, poses, T, 5, 4]
    composition_summary = {}
    for q, pose in enumerate(POSE_NAMES):
        composition_summary[pose] = {}
        for f, family in enumerate(FAMILIES):
            c = comp[:, f, :, q].sum((0, 1, 2))                            # [5, 4]
            composition_summary[pose][family] = {
                "object_share": dict(zip(REGION_NAMES, (c[:, 1] / c[:, 1].sum()).tolist())),
                "pixel_share": dict(zip(REGION_NAMES, (c[:, 0] / c[:, 0].sum()).tolist())),
                "strip_object_share": dict(zip(REGION_NAMES, (c[:, 3] / max(c[:, 3].sum(), 1)).tolist())),
                "shadow_object_rate": float(c[SHADOW, 1] / c[SHADOW, 0]) if c[SHADOW, 0] else None}
    off = raw["off_mass"]
    diagnostics = {"reference_off_match_mass_max": {"frame": float(np.nanmax(off[..., 0])),
                                                    "temporal": float(np.nanmax(off[..., 1]))},
                   "oracle_off_match_mass_max": {family: float(np.nanmax(off[:, f, :, :, 2]))
                                                 for f, family in enumerate(FAMILIES)}}
    summary = {"tables": tables, "by_frame": by_frame, "per_seed_familiar_shadow_brier": per_seed,
               "contrasts": contrasts, "closure_P2": closure(raw, settings), "composition": composition_summary,
               "diagnostics": diagnostics, "verdicts": verdicts(contrasts), "scenes": int(raw["sums"].shape[0])}
    return clean_json(summary)


def pilot_recommendation(raw, settings, seconds_per_scene):
    candidates, recommendation, details = PILOT_RULE["candidates"], None, {}
    for cid in PILOT_RULE["contrasts"]:
        spec = next(c for c in CONTRASTS if c["id"] == cid)
        d, _, _ = contrast_differences(raw, settings, spec)
        d = d[np.isfinite(d)]
        details[cid] = {"mean": float(d.mean()), "sd": float(d.std(ddof=1)), "scenes": int(len(d))}
    within_cap = [n for n in candidates if n * seconds_per_scene / 60 <= PILOT_RULE["time_cap_minutes"]]
    for n in within_cap:
        if all(1.96 * v["sd"] / np.sqrt(n) <= max(.25 * abs(v["mean"]), .002) for v in details.values()):
            recommendation = n
            break
    if recommendation is None and within_cap:
        recommendation = within_cap[-1]
    return {"rule": PILOT_RULE, "contrasts": details, "seconds_per_scene": seconds_per_scene,
            "projected_minutes": {str(n): n * seconds_per_scene / 60 for n in candidates},
            "recommended_test_scenes": recommendation}


# ----------------------------------------------------------------------------- figures and report

def make_figures(output, examples, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap

    keys = sorted({k.rsplit("_", 1)[0] for k in examples if k.endswith("_truth")})
    if keys:
        columns = ["max channel", "acoustic regions", "truth", *EXAMPLE_LABELS]
        frame = EXAMPLE_FRAMES.index(6) if 6 in EXAMPLE_FRAMES else 0
        fig, axes = plt.subplots(len(keys), len(columns), figsize=(1.9 * len(columns), 2.0 * len(keys)), squeeze=False)
        region_map = ListedColormap(["#444444", "#d62728", "#9ecae1", "#fdd0a2", "#08306b"])
        for i, key in enumerate(keys):
            panels = [examples[f"{key}_features"][frame, ..., 1], examples[f"{key}_regions"][frame],
                      examples[f"{key}_truth"][frame]] + [examples[f"{key}_{label}"][frame] for label in EXAMPLE_LABELS]
            for j, (ax, image) in enumerate(zip(axes[i], panels)):
                if j == 1:
                    ax.imshow(image, cmap=region_map, vmin=-.5, vmax=4.5, interpolation="nearest")
                else:
                    ax.imshow(image, cmap="gray" if j == 0 else "viridis", vmin=0, vmax=1, interpolation="nearest")
                ax.contour(examples[f"{key}_truth"][frame], levels=[.5], colors="w", linewidths=.5)
                ax.set_xticks([])
                ax.set_yticks([])
                if i == 0:
                    ax.set_title(columns[j] + (" (PRIV.)" if columns[j] in PRIVILEGED else ""), fontsize=7)
            axes[i, 0].set_ylabel(key.replace("_", " "), fontsize=6)
        fig.suptitle("Stage 8.2 examples (south pose, standard condition, frame 6). Regions: grey outside, red observed, "
                     "light blue lit, orange mixed, dark blue shadow; white = true outline", fontsize=8)
        fig.tight_layout()
        fig.savefig(output / "examples.png", dpi=130)
        plt.close(fig)
    labels = [l for l in LABELS]
    fig, ax = plt.subplots(figsize=(11, 3.8))
    width = .8 / len(labels)
    for i, label in enumerate(labels):
        values = [summary["tables"][f][PRIMARY_PC][label]["shadow"]["brier"] or np.nan for f in FAMILIES]
        ax.bar(np.arange(len(FAMILIES)) + i * width, values, width, label=label + (" (PRIV.)" if label in PRIVILEGED else ""))
    ax.set_xticks(np.arange(len(FAMILIES)) + .4 - width / 2, FAMILIES)
    ax.set_ylabel("shadow-region Brier")
    ax.set_title("Stage 8.2: shadow-region plain Brier by family (south pose, standard condition)", fontsize=9)
    ax.legend(fontsize=6, ncol=4)
    fig.tight_layout()
    fig.savefig(output / "families.png", dpi=130)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
    for ax, group in zip(axes, ("familiar", "shape_unfamiliar")):
        for label, values in summary["by_frame"][group].items():
            ax.plot(range(STEPS), [np.nan if v is None else v for v in values], marker="o", ms=3,
                    label=label + (" (PRIV.)" if label in PRIVILEGED else ""))
        ax.set_title(group, fontsize=9)
        ax.set_xlabel("frame (ping)")
    axes[0].set_ylabel("shadow-region Brier")
    axes[1].legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(output / "frames.png", dpi=130)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 3.4))
    shown = ("carving", "frame_only", "temporal", "reference_temporal")
    for i, label in enumerate(shown):
        values = [summary["tables"]["familiar"][pc][label]["shadow"]["brier"] or np.nan for pc in PC_NAMES]
        ax.bar(np.arange(len(PC_NAMES)) + i * .2, values, .2, label=label + (" (PRIV.)" if label in PRIVILEGED else ""))
    ax.set_xticks(np.arange(len(PC_NAMES)) + .3, PC_NAMES)
    ax.set_ylabel("shadow-region Brier (familiar)")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(output / "conditions_poses.png", dpi=130)
    plt.close(fig)


def fmt(value, digits=4):
    return "n/a" if value is None else f"{value:.{digits}f}"


def interval(c, digits=4):
    if c.get("mean") is None:
        return "undefined"
    return f"{c['mean']:+.{digits}f} [{c['low']:+.{digits}f}, {c['high']:+.{digits}f}]"


def write_report(output, summary, settings, info):
    lines = [f"# Stage 8.2 report ({settings['mode']})", "",
             f"Scenes: {summary['scenes']} (seed {settings['test_seed']}). PRIVILEGED rows know the true first-hit "
             "geometry or the true regions and are labelled. Plain Brier unless stated; the cross-population contrasts "
             "S4, S5, S11 and S12 use balanced Brier. No correction for multiplicity is applied to the 18 contrasts. "
             "P3's completion was fixed after the first power pilot exposed a degenerate completion (PROTOCOL.md); the "
             "test run is its first independent evaluation.",
             "", "The familiar-catalog reference (`reference_frame`, `reference_temporal`) is misspecified on every "
             "family but `familiar`: its rows there are descriptive only (its posterior can settle on poorly fitting "
             "placements). The family oracle is well specified on every family.", "",
             "## Verdicts", ""]
    for key, value in summary["verdicts"].items():
        lines.append(f"- **{key}** ({VERDICT_RULES[key]['question']}): {value}")
    c2 = summary["closure_P2"]
    lines += ["", f"P2 share of the carving-to-reference gap closed by the temporal network: "
                  f"{fmt(c2['share'], 3)} [{fmt(c2['low'], 3)}, {fmt(c2['high'], 3)}]", "",
              "## Contrasts (first - second, scene-paired 95% interval)", "", "| id | role | result | first | second |",
              "|---|---|---|---|---|"]
    for c in summary["contrasts"]:
        if "first_mean" in c:
            first, second = fmt(c["first_mean"]), fmt(c["second_mean"])
        elif c["type"] == "forcing":
            first = f"IoU completion {fmt(c['completion_iou']['mean'], 3)}"
            second = f"IoU truth {fmt(c['truth_iou']['mean'], 3)}"
        else:
            first = f"likeness prediction {fmt(c['likeness_prediction']['mean'], 3)}"
            second = f"likeness truth {fmt(c['likeness_truth']['mean'], 3)}"
        lines.append(f"| {c['id']} | {c['role']} | {interval(c)} | {first} | {second} |")
    for pc in (PRIMARY_PC,):
        lines += ["", f"## Brier by family and region ({pc})", "",
                  "| family | label | observed | lit | mixed | shadow | strip | tile |", "|---|---|---|---|---|---|---|---|"]
        for family in list(FAMILIES) + ["shape_unfamiliar", "size_or_motion"]:
            for label in LABELS:
                row = summary["tables"][family][pc][label]
                lines.append(f"| {family} | {label}{' (PRIV.)' if label in PRIVILEGED else ''} | "
                             + " | ".join(fmt(row[r]["brier"]) for r in REGIONS) + " |")
    lines += ["", f"## Shadow-region area ratio (predicted >= 0.5 / true object pixels; descriptive) ({PRIMARY_PC})", "",
              "| family | " + " | ".join(LABELS) + " |", "|---|" + "---|" * len(LABELS)]
    for family in list(FAMILIES) + ["shape_unfamiliar", "size_or_motion"]:
        lines.append(f"| {family} | " + " | ".join(fmt(summary["tables"][family][PRIMARY_PC][label]["shadow"]["area_ratio"], 2)
                                                   for label in LABELS) + " |")
    lines += ["", "## Shadow-region Brier by pose and condition (familiar)", "",
              "| label | " + " | ".join(PC_NAMES) + " |", "|---|" + "---|" * len(PC_NAMES)]
    for label in LABELS:
        lines.append(f"| {label} | " + " | ".join(fmt(summary["tables"]["familiar"][pc][label]["shadow"]["brier"])
                                                  for pc in PC_NAMES) + " |")
    lines += ["", "## Where the object pixels are (share of object pixels per acoustic region, all frames)", "",
              "| pose | family | observed | lit | mixed | shadow | shadow object rate |", "|---|---|---|---|---|---|---|"]
    for pose, families in summary["composition"].items():
        for family, row in families.items():
            share = row["object_share"]
            lines.append(f"| {pose} | {family} | " + " | ".join(fmt(share[r], 3) for r in ("observed", "lit", "mixed", "shadow"))
                         + f" | {fmt(row['shadow_object_rate'], 3)} |")
    d = summary["diagnostics"]
    lines += ["", "## Reference diagnostics", "",
              f"- Familiar reference, familiar family: max posterior mass off exact-outcome hypotheses: frame "
              f"{d['reference_off_match_mass_max']['frame']:.2e}, temporal {d['reference_off_match_mass_max']['temporal']:.2e}",
              "- Family oracle, max off-match mass by family: " + ", ".join(f"{k} {v:.2e}" for k, v in d["oracle_off_match_mass_max"].items()),
              "", f"Per-seed familiar shadow Brier: {json.dumps(summary['per_seed_familiar_shadow_brier'])}", "",
              f"Device: {info['device']}. Protected files: {info['protected']}.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run, finish, verify

def run(output, mode, training_run=None):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_8_2") from None
    if any((output / name).exists() for name in ("raw_metrics.npz", "summary.json")):
        raise FileExistsError("this run folder was already evaluated")
    settings = protocol_settings(mode, training_run)
    if mode == "test":
        if not PROTOCOL_FILE.exists() or json.loads(PROTOCOL_FILE.read_text()) != settings:
            raise AssertionError("settings differ from the frozen protocol (or it is missing)")
        if not MANIFEST.exists():
            raise FileNotFoundError("take the protected-file snapshot first (--snapshot-protected)")
        for other in RESULTS_DIR.glob("*/protocol_used.json"):
            if other.parent != output and json.loads(other.read_text())["mode"] == "test":
                raise FileExistsError(f"the test set was already run (or attempted) in {other.parent.name}")
    if MANIFEST.exists():
        check_protected()
    output.mkdir(parents=True, exist_ok=True)
    log_path = output / "execution.log"
    if (output / "protocol_used.json").exists():
        log("RESTART: an earlier attempt ended before writing raw metrics", log_path)
    write_json(output / "protocol_used.json", settings)
    device = pick_device()
    write_json(output / "environment.json", {
        "python": platform.python_version(), "machine": platform.machine(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": sha(PROTOCOL_FILE) if mode == "test" else None})
    log(f"Stage 8.2 evaluation -> {output} (mode={mode}, device={device})", log_path)
    with get_context("spawn").Pool(WORKERS) as pool:
        started = time.time()
        context = evaluation_context(settings, pool, device)
        log(f"models and perfect-geometry catalogs ready ({time.time() - started:.0f} s)", log_path)
        raw, digests, examples, seconds = evaluate(settings, context, log_path)
    np.savez_compressed(output / "raw_metrics.npz", **raw)
    np.savez_compressed(output / "examples.npz", **examples)
    write_json(output / "dataset_sha256.json", {"per_scene": digests,
                                                "all": hashlib.sha256("".join(digests).encode()).hexdigest()})
    write_json(output / "timing.json", {"evaluation_seconds": seconds, "seconds_per_scene": seconds / len(digests)})
    log(f"evaluation finished in {seconds:.0f} s", log_path)
    finish(output)


def finish(output):
    output = output.resolve()
    for name in ("protocol_used.json", "environment.json", "raw_metrics.npz", "examples.npz", "dataset_sha256.json"):
        if not (output / name).exists():
            raise FileNotFoundError(f"{name} is missing: the evaluation did not complete")
    if (output / "artifact_sha256.json").exists():
        raise FileExistsError("this run is already finished")
    settings = json.loads((output / "protocol_used.json").read_text())
    raw = dict(np.load(output / "raw_metrics.npz", allow_pickle=False))
    summary = summarize(raw, settings)
    write_json(output / "summary.json", summary)
    if settings["mode"] == "pilot":
        timing = json.loads((output / "timing.json").read_text())
        write_json(output / "pilot.json", pilot_recommendation(raw, settings, timing["seconds_per_scene"]))
    make_figures(output, dict(np.load(output / "examples.npz")), summary)
    try:
        protected = check_protected() if MANIFEST.exists() else {"verified_files": 0, "changed_files": []}
    except AssertionError as error:
        protected = {"verified_files": 0, "error": str(error)}
    info = {"device": json.loads((output / "environment.json").read_text())["device"], "protected": protected,
            "verdicts": summary["verdicts"]}
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", info)
    write_json(output / "artifact_sha256.json", {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*"))
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log")})
    log(f"done: {summary['verdicts']}", output / "execution.log")


def verify(output, replay_scenes=None):
    output = output.resolve()
    settings = json.loads((output / "protocol_used.json").read_text())
    if settings["mode"] == "test" and not MANIFEST.exists():
        raise FileNotFoundError("the protected-file snapshot of this study is missing")
    manifest = json.loads((output / "artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(output / name) != digest:
            raise AssertionError(f"artifact changed: {name}")
    if "error" in json.loads((output / "run_info.json").read_text())["protected"]:
        raise AssertionError("protected files changed during the run (see run_info.json)")
    if settings != protocol_settings(settings["mode"], settings["training_run"]):
        raise AssertionError("settings no longer reproduce from the code (analysis code or training artifacts changed)")
    if settings["mode"] == "test" and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("frozen protocol differs from the protocol used")
    raw = dict(np.load(output / "raw_metrics.npz", allow_pickle=False))
    saved_digests = json.loads((output / "dataset_sha256.json").read_text())["per_scene"]
    counts = {len(saved_digests), *(len(raw[k]) for k in ("sums", "frames", "forcing", "composition", "off_mass"))}
    if counts != {settings["test_scenes"]}:
        raise AssertionError(f"scene counts disagree: {sorted(counts)} vs {settings['test_scenes']} in the protocol")
    if summarize(raw, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    if settings["mode"] == "pilot":
        timing = json.loads((output / "timing.json").read_text())
        if (json.loads(json.dumps(clean_json(pilot_recommendation(raw, settings, timing["seconds_per_scene"]))))
                != json.loads((output / "pilot.json").read_text())):
            raise AssertionError("pilot.json does not reconstruct from raw metrics")
    replay = min(settings["replay"]["scenes"] if replay_scenes is None else replay_scenes, settings["test_scenes"])
    device = pick_device()
    largest = 0.
    with get_context("spawn").Pool(WORKERS) as pool:
        context = evaluation_context(settings, pool, device)
        for scene in range(settings["test_scenes"]):
            if scene < replay:
                arrays, digest, _ = scene_evaluation(settings, scene, context)
                for key in ("sums", "frames", "forcing"):
                    old, new = raw[key][scene], arrays[key]
                    largest = max(largest, float(np.max(np.abs(new - old) / np.maximum(1., np.abs(old)))))
                for key in ("composition", "off_mass"):
                    if not np.allclose(arrays[key], raw[key][scene], rtol=1e-9, atol=1e-12, equal_nan=True):
                        raise AssertionError(f"replay changes {key} in scene {scene}")
            else:
                digest = scene_digest(settings, scene, context)
            if digest != saved_digests[scene]:
                raise AssertionError(f"test data of scene {scene} do not regenerate exactly")
    if largest > settings["replay"]["relative_tolerance"]:
        raise AssertionError(f"replay differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True,
              "test_data_regenerated_scenes": settings["test_scenes"], "replay_scenes": replay,
              "replay_max_relative_difference": largest, "verdicts": json.loads((output / "summary.json").read_text())["verdicts"],
              "protected": check_protected() if MANIFEST.exists() else None}
    print(json.dumps(result, indent=1))
    return result


def scene_digest(settings, scene, context):
    """The data digest of one scene (rendering only, no predictors)."""
    families = multimodal_scene(settings["test_seed"], scene, context["polygons"], {}, CONFIG)
    sequences = [latent for f in FAMILIES for _, latent, _ in families[f]]
    rendered = context["pool"].map(render_test_sequence, [(latent, POSES, POSE_CONDITION_MAP, CONFIG) for latent in sequences])
    digest = hashlib.sha256()
    for latent, r in zip(sequences, rendered):
        digest.update(r["sha256"].encode())
        digest.update(np.ascontiguousarray(latent.occupancy).tobytes())
        digest.update(np.ascontiguousarray(latent.masks).tobytes())
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write-protocol", action="store_true")
    mode.add_argument("--snapshot-protected", action="store_true")
    mode.add_argument("--output", type=Path)
    mode.add_argument("--finish", type=Path)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--training", type=str, default=None, help="smoke only: the smoke training run folder")
    args = parser.parse_args()
    if args.write_protocol:
        write_protocol()
    elif args.snapshot_protected:
        snapshot_protected()
    elif args.finish:
        finish(args.finish)
    elif args.verify:
        verify(args.verify)
    else:
        if args.smoke and args.pilot:
            raise ValueError("choose --smoke or --pilot")
        run(args.output, "smoke" if args.smoke else "pilot" if args.pilot else "test", args.training)


if __name__ == "__main__":
    main()
