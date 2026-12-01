"""Stage 8.3, part 2: acoustic object memory and temporal prediction (single test evaluation, statistics, report, verify).

Usage, from the repository root:
  .venv/bin/python experiments/stage_8_3.py --write-protocol
  .venv/bin/python experiments/stage_8_3.py --snapshot-protected
  .venv/bin/python experiments/stage_8_3.py --output results/stage_8_3/<run>            (the single test run)
  .venv/bin/python experiments/stage_8_3.py --pilot --output results/stage_8_3/<pilot>   (power pilot, smoke seed)
  .venv/bin/python experiments/stage_8_3.py --smoke --training results/stage_8_3/<smoke training run>
                                            --output results/stage_8_3/<smoke run>
  .venv/bin/python experiments/stage_8_3.py --finish results/stage_8_3/<run>
  .venv/bin/python experiments/stage_8_3.py --verify results/stage_8_3/<run>

Questions: does accumulating acoustic evidence over pings in object coordinates (the Stage 7.7A memory, unchanged)
reconstruct what a single ping misses, can motion be estimated from sonar alone, and can future occupancy be predicted?

Scenes: Stage 8.1 `multimodal_scene` (seven Stage 7.6 families x 2 shapes x 12 pings), south pose, acoustic conditions
standard (primary) and degraded. Reconstruction is scored per Stage 7.7A pixel category, built on the TRUE acoustic
evidence (evaluator-only): 1 evidence now, 2 hidden now but evidenced earlier (memory), 3 first evidenced later, 4 never
evidenced; plus every non-evidence pixel. Each predictor uses its own evidence: the shape-agnostic reader
(src/underwater_sonar_memory.py) for the memory with estimated or true motion; the true evidence for the PRIVILEGED
perfect memory. Forecasts of occupancy 1-4 pings ahead are scored over the whole tile.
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
from experiments.stage_8_2 import CATALOGS, ORACLE, REFERENCE_MODEL, VELOCITY_SETS, fmt, interval, predict_sonar
from experiments.stage_8_2_train import batch_tensors, load_network
from experiments.stage_8_3_train import (
    BOOTSTRAP_SEED_8_3, DILATION, FALLBACK, MANIFEST, MIN_COUNT, SMOKE_SEEDS_8_3, TEST_SEED_8_3,
    TRAINING_PROTOCOL_FILE, check_protected, load_forecaster, reader_from, snapshot_protected,
)
from src.underwater_benchmark import STEPS, frozen_polygon_family
from src.underwater_environment import shape_mask
from src.underwater_forecast import HORIZONS, future_targets
from src.underwater_memory import category_sums, estimate_offsets, memory_predictions, pixel_categories
from src.underwater_metrics import paired_bootstrap
from src.underwater_multimodal import SONAR_POSES, multimodal_scene
from src.underwater_reference import softmax
from src.underwater_retest_v2 import DISCOVERY_FAMILIES, discovery_families
from src.underwater_sonar import ACOUSTIC_CONDITIONS, SonarConfig, environment_description
from src.underwater_sonar_perception import LIT, OBSERVED, coverage_map
from src.underwater_sonar_reference import PlacementCatalog, outcome_log_table, placement_occupancy, render_test_sequence

PROTOCOL_FILE = ROOT / "research" / "stage_8_3" / "protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_8_3"
TRAINING_RUN = "results/stage_8_3/20261130_acoustic_memory_v1"
PILOT_RUN = "results/stage_8_3/pilot_20261130"          # the power pilot whose pilot.json sets TEST_SCENES
STAGE_8_2_CHECKPOINTS = "results/stage_8_2/20261130_sonar_perception_v1/training/checkpoints"
TEST_SCENES = 48            # the power pilot's recommendation (results/stage_8_3/pilot_20261130/pilot.json)
PILOT_SCENES = 24
SMOKE_SCENES = 2
REPLAY_SCENES = 3
WORKERS = 8
CONFIG = SonarConfig()
POSE = SONAR_POSES["south"]
CONDITIONS = ("standard", "degraded")
PRIMARY = "standard"
ANALYSIS_CODE = ("src/underwater_sonar_memory.py", "experiments/stage_8_3_train.py", "experiments/stage_8_3.py")
FAMILIES = DISCOVERY_FAMILIES
FAMILY_GROUPS = {"familiar": ("familiar",), "shape_unfamiliar": ("polygons", "geometry", "combined"),
                 "size_or_motion": ("scale_10", "scale_20", "motion"), "unfamiliar_pooled": DISCOVERY_FAMILIES[1:]}
NETWORKS = 3
RECON_LABELS = ("network", "mem_est", "mem_true", "mem_perfect", "hybrid_est", "hybrid_true", "hybrid_perfect",
                "reference_temporal", "family_oracle")
FORECAST_LABELS = ("persistence", "extrapolation", "forecaster", "reference_forecast", "oracle_forecast")
PRIVILEGED = ("mem_true", "mem_perfect", "hybrid_true", "hybrid_perfect", "reference_temporal", "family_oracle",
              "reference_forecast", "oracle_forecast")
SEEDED = ("network", "hybrid_est", "hybrid_true", "hybrid_perfect", "persistence", "extrapolation", "forecaster")
MEMORIES = ("est", "true", "perfect")
COVERAGE_QUANTITIES = ("before_remembered", "before_pixels")
ROWS = ("now", "before", "later", "never", "unobserved")       # Stage 7.7A category_sums rows on the acoustic evidence
REGIONS = ROWS + ("box_hidden",)                                # box_hidden = before + later + never
COLUMNS = ("n_object", "n_free", "sse_object", "sse_free", "object_hits")
FORECAST_QUANTITIES = ("n", "n_object", "sse", "sse_object", "log_loss", "clipped", "tp", "fp", "fn")
MOTION_QUANTITIES = ("anchored", "exact_offsets", "exact_steps", "offset_error")
CLIP = 1e-6
EXAMPLE_SCENES = (0,)
EXAMPLE_FAMILIES = ("familiar", "geometry", "combined")
EXAMPLE_FRAMES = (0, 6, 11)
EXAMPLE_ORIGIN = 5
PILOT_RULE = {"candidates": [48, 96, 144, 192, 240], "contrasts": ["M1_memory_vs_network", "M2_hybrid_vs_network",
                                                                   "F1_forecaster_vs_persistence"],
              "precision": "1.96 x SD / sqrt(N) <= max(0.25 x |mean|, 0.002), with the pilot's per-scene paired "
                           "differences", "time_cap_minutes": 120,
              "choice": "the smallest candidate meeting the precision rule for all three contrasts whose projected "
                        "evaluation time is within the cap; otherwise the largest candidate within the cap"}


def _c(cid, kind, role, **spec):
    return {"id": cid, "type": kind, "role": role, **spec}


CONTRASTS = [
    _c("M1_memory_vs_network", "recon", "primary", first="hybrid_est", second="network", region="before",
       group="shape_unfamiliar", condition=PRIMARY, metric="brier"),
    _c("M2_hybrid_vs_network", "recon", "primary", first="hybrid_est", second="network", region="box_hidden",
       group="shape_unfamiliar", condition=PRIMARY, metric="brier"),
    _c("F1_forecaster_vs_persistence", "forecast", "primary", first="forecaster", second="persistence",
       group="familiar", condition=PRIMARY, metric="brier"),
    _c("F2_forecaster_vs_reference", "forecast", "primary", first="forecaster", second="reference_forecast",
       group="familiar", condition=PRIMARY, metric="brier"),
    _c("S1_memory_vs_network_familiar", "recon", "secondary", first="hybrid_est", second="network", region="before",
       group="familiar", condition=PRIMARY, metric="brier"),
    _c("S2_hybrid_vs_network_familiar", "recon", "secondary", first="hybrid_est", second="network",
       region="box_hidden", group="familiar", condition=PRIMARY, metric="brier"),
    _c("S3_motion_cost", "recon", "secondary", first="hybrid_est", second="hybrid_true", region="before",
       group="shape_unfamiliar", condition=PRIMARY, metric="brier"),
    _c("S4_perception_cost", "recon", "secondary", first="hybrid_true", second="hybrid_perfect", region="before",
       group="shape_unfamiliar", condition=PRIMARY, metric="brier"),
    _c("S5_hybrid_ceiling", "recon", "secondary", first="hybrid_perfect", second="network", region="box_hidden",
       group="shape_unfamiliar", condition=PRIMARY, metric="brier"),
    _c("S6_memory_vs_network_degraded", "recon", "secondary", first="hybrid_est", second="network", region="before",
       group="shape_unfamiliar", condition="degraded", metric="brier"),
    _c("S7_hybrid_vs_network_degraded", "recon", "secondary", first="hybrid_est", second="network",
       region="box_hidden", group="shape_unfamiliar", condition="degraded", metric="brier"),
    _c("D1_before_share_motion_vs_familiar", "share", "secondary", first="motion", second="familiar"),
    _c("D2_before_share_combined_vs_geometry", "share", "secondary", first="combined", second="geometry"),
    _c("D3_hybrid_gain_motion_vs_familiar", "gain", "secondary", first="motion", second="familiar",
       region="box_hidden", condition=PRIMARY, metric="balanced_brier"),
    _c("D4_hybrid_gain_combined_vs_geometry", "gain", "secondary", first="combined", second="geometry",
       region="box_hidden", condition=PRIMARY, metric="balanced_brier"),
    _c("S8_extrapolation_vs_persistence", "forecast", "secondary", first="extrapolation", second="persistence",
       group="familiar", condition=PRIMARY, metric="brier"),
    _c("S9_forecaster_vs_persistence_unfamiliar", "forecast", "secondary", first="forecaster", second="persistence",
       group="shape_unfamiliar", condition=PRIMARY, metric="brier"),
    _c("S10_forecaster_vs_oracle_unfamiliar", "forecast", "secondary", first="forecaster", second="oracle_forecast",
       group="shape_unfamiliar", condition=PRIMARY, metric="brier"),
    _c("S11_forecaster_vs_persistence_degraded", "forecast", "secondary", first="forecaster", second="persistence",
       group="familiar", condition="degraded", metric="brier"),
    _c("S12_forecaster_vs_extrapolation", "forecast", "secondary", first="forecaster", second="extrapolation",
       group="familiar", condition=PRIMARY, metric="brier"),
]
VERDICT_RULES = {
    "M1": {"contrast": "M1_memory_vs_network", "direction": "below",
           "question": "On pixels hidden now but evidenced in an earlier ping (category 2), does adding the acoustic "
                       "memory (shape-agnostic reader, estimated motion) to the Stage 8.2 temporal network help on "
                       "shape-unfamiliar objects (hybrid - network)? Category 2 is mostly free floor near the object, "
                       "wholly lit at one ping and not wholly lit later (mostly partly lit, at the shadow edges); where "
                       "the memory has no data the hybrid equals the network."},
    "M2": {"contrast": "M2_hybrid_vs_network", "direction": "below",
           "question": "Does the hybrid (memory on remembered hidden pixels, network elsewhere) beat the network on all "
                       "hidden pixels near shape-unfamiliar objects (categories 2-4 inside the dilated box)?"},
    "F1": {"contrast": "F1_forecaster_vs_persistence", "direction": "below",
           "question": "Does a temporal sonar forecaster beat persistence of the network's reconstruction, 1-4 pings "
                       "ahead, on familiar shapes (whole tile)?"},
    "F2": {"contrast": "F2_forecaster_vs_reference", "descriptive": True,
           "question": "How far is the forecaster from the PRIVILEGED perfect-geometry trajectory reference rolled "
                       "forward (familiar shapes)?", "flag": "95% interval entirely below 0: the reference is not a bound"},
}


# ----------------------------------------------------------------------------- names and protocol

def recon_names():
    out = []
    for label in RECON_LABELS:
        out += [f"{label}_{i + 1}" for i in range(NETWORKS)] if label in SEEDED else [label]
    return out


def forecast_names():
    out = []
    for label in FORECAST_LABELS:
        out += [f"{label}_{i + 1}" for i in range(NETWORKS)] if label in SEEDED else [label]
    return out


def members(names, label):
    return [names.index(n) for n in names if n == label or (label in SEEDED and n.rsplit("_", 1)[0] == label)]


def stage_8_2_networks():
    """The frozen Stage 8.2 temporal networks, named network_1..3 by checkpoint order: {name: (path, sha256)}."""
    paths = sorted((ROOT / STAGE_8_2_CHECKPOINTS).glob("temporal_seed*.pt"))
    if len(paths) != NETWORKS:
        raise AssertionError("expected three Stage 8.2 temporal networks")
    return {f"network_{i + 1}": (str(p.relative_to(ROOT)), sha(p)) for i, p in enumerate(paths)}


def training_artifacts(training_run, complete=True):
    """SHA-256 of the checkpoints, the fit and the protocol used, and of the artifact manifest that training writes last.

    complete: the manifest must exist (a finished training run); smoke runs are exempt only when it is missing.
    """
    folder = ROOT / training_run / "training"
    if complete and not (folder / "training_artifact_sha256.json").is_file():
        raise FileNotFoundError(f"{training_run}: training did not finish (no training_artifact_sha256.json)")
    names = sorted(str(p.relative_to(ROOT)) for p in folder.rglob("*")
                   if p.is_file() and (p.suffix == ".pt" or p.name in ("memory_fit.json", "training_protocol_used.json",
                                                                       "training_artifact_sha256.json")))
    return {name: sha(ROOT / name) for name in names}


def forecaster_paths(training_run, training):
    """Exactly the forecasters of the training protocol used, in seed order."""
    folder = ROOT / training_run / "training" / "checkpoints"
    paths = [folder / f"forecaster_seed{seed}.pt" for seed in training["forecaster"]["seeds"]]
    missing = [p.name for p in paths if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"missing forecaster checkpoints: {missing}")
    return paths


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
    if mode != "smoke" and len(forecaster_paths(training_run, training)) != NETWORKS:
        raise AssertionError("the frozen training protocol must train exactly three forecasters")
    pilot = None
    if mode == "test":
        record = json.loads((ROOT / PILOT_RUN / "pilot.json").read_text())
        if record["recommended_test_scenes"] != TEST_SCENES:
            raise AssertionError("TEST_SCENES differs from the power pilot's recommendation")
        pilot = {"run": PILOT_RUN, "pilot_json_sha256": sha(ROOT / PILOT_RUN / "pilot.json"),
                 "recommended_test_scenes": record["recommended_test_scenes"]}
    settings = {
        "stage": "8.3", "version": 1, "mode": mode, "smoke": mode == "smoke",
        "question": "Does acoustic memory in object coordinates reconstruct what one ping misses; can motion be estimated "
                    "from sonar alone; can future occupancy be predicted?",
        "acoustic_environment": environment_description(CONFIG),
        "test_seed": {"test": TEST_SEED_8_3, "pilot": SMOKE_SEEDS_8_3["pilot"], "smoke": SMOKE_SEEDS_8_3["smoke_test"]}[mode],
        "test_scenes": {"test": TEST_SCENES, "pilot": PILOT_SCENES, "smoke": SMOKE_SCENES}[mode],
        "scenes": "Stage 8.1 multimodal_scene(seed, index, frozen polygons, no optical conditions): the seven Stage 7.6 "
                  "families x 2 shapes x 12 pings, paired by one nuisance draw per scene",
        "families": {name: {"shapes": ("the scene's pair of the eight frozen Stage 7.6 polygons, cycled by scene index"
                                       if name == "polygons" else list(shapes)), "size": size, "motion": motion}
                     for name, (shapes, size, motion) in discovery_families(0, frozen_polygon_family()).items()},
        "family_groups": {k: list(v) for k, v in FAMILY_GROUPS.items()},
        "pose": {"name": "south", **asdict(POSE)}, "conditions": list(CONDITIONS), "primary_condition": PRIMARY,
        "acoustic_conditions": {name: asdict(ACOUSTIC_CONDITIONS[name]) for name in CONDITIONS},
        "training_run": training_run, "training_artifacts_sha256": training_artifacts(training_run, mode != "smoke"),
        "power_pilot": pilot,
        "stage_8_2_networks": {name: {"path": path, "sha256": digest} for name, (path, digest) in stage_8_2_networks().items()},
        "predictors": {
            "network": "the frozen Stage 8.2 temporal sonar networks (3; averaged per scene)",
            "mem_est": "Stage 7.7A memory fed by the shape-agnostic evidence reader, motion estimated causally by the "
                       "Stage 7.7A estimate_offsets; hidden pixels it never saw get the fallback",
            "mem_true": "PRIVILEGED motion: the same memory and reader with the true positions as offsets",
            "mem_perfect": "PRIVILEGED evidence and motion: the true acoustic evidence (object 1 on observed pixels, 0 "
                           "on lit floor) and the true positions",
            "hybrid_est": "mem_est on the hidden pixels it remembers, the network everywhere else (one per network)",
            "hybrid_true": "PRIVILEGED motion: mem_true on the hidden pixels it remembers, the network elsewhere",
            "hybrid_perfect": "PRIVILEGED: mem_perfect on the hidden pixels it remembers, the network elsewhere",
            "pure_memories": "mem_est, mem_true and mem_perfect answer hidden pixels they never saw with the fallback "
                             "0.5; they are tabled for reference, and every memory contrast uses the hybrids, which "
                             "fall back to the network instead",
            "reference_temporal": "PRIVILEGED Stage 8.2 perfect-geometry familiar-catalog reference (pings 0..t)",
            "family_oracle": "PRIVILEGED Stage 8.2 perfect-geometry family oracle (pings 0..t)",
            "persistence": "forecast: the network's reconstruction at t, held for t+1..t+4",
            "extrapolation": "forecast: the network's reconstruction at t shifted by h times the memory's last estimated "
                             "step (constant velocity; no wall reflection; zero beyond the tile)",
            "forecaster": "forecast: the Stage 8.3 temporal sonar forecasters (3; PerceptionNet with 4 outputs)",
            "reference_forecast": "PRIVILEGED forecast: the familiar-catalog path posterior at t rolled forward",
            "oracle_forecast": "PRIVILEGED forecast: the family oracle's path posterior at t rolled forward"},
        "privileged": list(PRIVILEGED),
        "reference_observation_model": REFERENCE_MODEL,
        "categories": {"definition": "src/underwater_memory.py pixel_categories(true positions, size, true acoustic "
                                     "evidence = observed or wholly lit pixels, dilation 2), evaluator-only",
                       "rows": list(ROWS), "box_hidden": "before + later + never (hidden pixels inside the dilated box)"},
        "memory": {"fallback": FALLBACK, "min_count": MIN_COUNT, "dilation": DILATION,
                   "alpha": "selected in training (memory_fit.json)"},
        "forecast": {"horizons": HORIZONS, "origins": "every frame t with t + h inside the sequence",
                     "region": "the whole tile", "log_loss_clip": CLIP,
                     "metrics": "Brier (primary), balanced Brier, log loss with probabilities clipped to [1e-6, 1 - 1e-6] "
                                "and the clipping rate reported, IoU at 0.5"},
        "aggregation": "per scene, family, condition and predictor: sums over the family's two shapes and all frames, then "
                       "ratios; networks averaged per scene; groups = mean of their families per scene; scenes are the "
                       "bootstrap unit. Cross-family comparisons (D3, D4) use balanced Brier; D1, D2 compare the share of "
                       "category-2 pixels among the box's hidden pixels",
        "bootstrap": {"replicates": 2000, "seed": BOOTSTRAP_SEED_8_3, "interval": "95% percentile, scene-paired"},
        "contrasts": CONTRASTS, "verdict_rules": VERDICT_RULES, "pilot_rule": PILOT_RULE,
        "evaluation_device": "mps (networks; required for pilot and test runs and their verifies); numpy CPU for "
                             "everything else",
        "replay": {"scenes": REPLAY_SCENES, "relative_tolerance": 1e-6},
        "visualization": {"scenes": list(EXAMPLE_SCENES), "families": list(EXAMPLE_FAMILIES),
                          "frames": list(EXAMPLE_FRAMES), "forecast_origin": EXAMPLE_ORIGIN},
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
        "training_protocol_sha256": None if mode == "smoke" else sha(TRAINING_PROTOCOL_FILE),
    }
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    write_json(PROTOCOL_FILE, protocol_settings("test"))
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


# ----------------------------------------------------------------------------- models, catalogs, rollouts

def predict_forecast(model, features, coverage, device, batch=32):
    """Future occupancy probabilities [N, T, H, 64, 64] float32 (inputs built exactly as in training)."""
    model.eval()
    dummy = np.zeros(features.shape[:4], dtype=bool)
    out = []
    with torch.no_grad():
        for start in range(0, len(features), batch):
            frames, masks, _ = batch_tensors({"features": features, "occupancy": dummy}, slice(start, start + batch),
                                             coverage, device)
            out.append(torch.sigmoid(model(frames, masks)).cpu().numpy())
    return np.concatenate(out)


def build_catalogs(pool):
    polygons = frozen_polygon_family()
    catalogs = {}
    for name, (shapes, size) in CATALOGS.items():
        templates = ({n: polygons[n] for n in sorted(polygons)} if shapes is None
                     else {n: shape_mask(n, size) for n in shapes})
        catalogs[name] = PlacementCatalog(templates, POSE, CONFIG, VELOCITY_SETS, mapper=pool.map)
    return catalogs


def trajectory_forecasts(catalog, observed, table, motion, templates=None, horizons=HORIZONS):
    """PRIVILEGED perfect-geometry path posterior: occupancy at t [T, 64, 64] (the Stage 8.2 temporal posterior) and
    rolled forward to t+1..t+H [T, H, 64, 64] (zeros where t + h is past the last frame)."""
    paths = catalog.paths[motion]
    chosen = np.arange(len(catalog.templates)) if templates is None else np.asarray(templates)
    shapes = catalog.templates[chosen]
    steps, positions = len(observed), catalog.free * catalog.free
    recon = np.zeros((steps, 64, 64))
    future = np.zeros((steps, horizons, 64, 64))
    path_ll = np.zeros((len(chosen), len(paths)))
    for t in range(steps):
        path_ll += catalog.log_likelihood(observed[t], table)[chosen][:, paths[:, t]]
        wp = softmax(path_ll)
        for h in range(horizons + 1):
            if t + h >= steps:
                break
            mass = np.stack([np.bincount(paths[:, t + h], wp[j], positions) for j in range(len(chosen))])
            occupancy = placement_occupancy(mass.reshape(len(chosen), catalog.free, catalog.free), shapes)
            if h == 0:
                recon[t] = occupancy
            else:
                future[t, h - 1] = occupancy
    return recon, future


def shift(image, dr, dc):
    """Integer translation with zero fill: out[r + dr, c + dc] = image[r, c]."""
    out = np.zeros_like(image)
    h, w = image.shape
    rs, rd = (slice(0, h - dr), slice(dr, h)) if dr >= 0 else (slice(-dr, h), slice(0, h + dr))
    cs, cd = (slice(0, w - dc), slice(dc, w)) if dc >= 0 else (slice(-dc, w), slice(0, w + dc))
    if abs(dr) < h and abs(dc) < w:
        out[rd, cd] = image[rs, cs]
    return out


def extrapolations(reconstruction, offsets, anchored, horizons=HORIZONS):
    """[T, H, 64, 64]: the reconstruction at t shifted by h times the last estimated step (0 without two anchored frames)."""
    steps = len(reconstruction)
    out = np.zeros((steps, horizons) + reconstruction.shape[1:], dtype=np.float64)
    for t in range(steps):
        step = offsets[t] - offsets[t - 1] if (t > 0 and anchored[t] and anchored[t - 1]) else np.zeros(2, dtype=int)
        for h in range(1, horizons + 1):
            out[t, h - 1] = shift(reconstruction[t], int(step[0]) * h, int(step[1]) * h)
    return out


# ----------------------------------------------------------------------------- one test scene

def forecast_sums(forecasts, truth):
    """[P, T, H, 64, 64] forecasts and the true occupancy [T, 64, 64] -> sums [P, H, Q] over available origins."""
    futures, available = future_targets(np.asarray(truth, dtype=bool)[None])
    futures = futures[0]
    out = np.zeros((len(forecasts), HORIZONS, len(FORECAST_QUANTITIES)))
    for h in range(HORIZONS):
        use = available[:, h]
        if not use.any():
            continue
        y = futures[use, h]
        p = np.asarray(forecasts[:, use, h], dtype=np.float64)
        err = (p - y[None]) ** 2
        clipped = np.clip(p, CLIP, 1 - CLIP)
        log_loss = -np.where(y[None], np.log(clipped), np.log(1 - clipped))
        predicted = p >= .5
        out[:, h] = np.stack([np.full(len(p), y.size), np.full(len(p), y.sum()), err.sum((1, 2, 3)),
                              (err * y[None]).sum((1, 2, 3)), log_loss.sum((1, 2, 3)),
                              ((p < CLIP) | (p > 1 - CLIP)).sum((1, 2, 3)), (predicted & y[None]).sum((1, 2, 3)),
                              (predicted & ~y[None]).sum((1, 2, 3)), (~predicted & y[None]).sum((1, 2, 3))], -1)
    return out


def motion_diagnostics(offsets, anchored, positions):
    first = np.nonzero(anchored)[0]
    if len(first) == 0:
        return [0., np.nan, np.nan, np.nan]
    truth = positions[first] - positions[first[0]]
    estimate = offsets[first] - offsets[first[0]]
    steps_ok = (np.diff(offsets[first], axis=0) == np.diff(positions[first], axis=0)).all(1)
    return [float(anchored.mean()), float((estimate == truth).all(1).mean()),
            float(steps_ok.mean()) if len(steps_ok) else np.nan, float(np.abs(estimate - truth).sum(1).mean())]


def scene_evaluation(settings, scene, context, keep_examples=False):
    nets, forecasters, reader, alpha, catalogs, table, pool, device, polygons, coverage = (
        context[k] for k in ("nets", "forecasters", "reader", "alpha", "catalogs", "table", "pool", "device",
                             "polygons", "coverage"))
    rnames, fnames = recon_names(), forecast_names()
    families = multimodal_scene(settings["test_seed"], scene, polygons, {}, CONFIG)
    sizes = {name: size for name, (_, size, _) in discovery_families(scene, polygons).items()}
    sequences = [(f, s, name, latent) for f in FAMILIES for s, (name, latent, _) in enumerate(families[f])]
    rendered = pool.map(render_test_sequence, [(latent, {"south": POSE}, {"south": list(CONDITIONS)}, CONFIG)
                                               for *_, latent in sequences])
    digest = hashlib.sha256()
    for (*_, latent), r in zip(sequences, rendered):
        digest.update(r["sha256"].encode())
        digest.update(np.ascontiguousarray(latent.occupancy).tobytes())
        digest.update(np.ascontiguousarray(latent.masks).tobytes())
    features = np.stack([[r["features"][("south", c)] for c in CONDITIONS] for r in rendered])   # [S, C, T, H, W, 3]
    count = len(sequences)
    flat = features.reshape(-1, *features.shape[2:])
    net_out = {name: predict_sonar(model, flat, coverage, device).reshape(count, len(CONDITIONS), *flat.shape[1:4])
               for name, model in nets.items()}
    fc_out = {name: predict_forecast(model, flat, coverage, device).reshape(count, len(CONDITIONS), STEPS, HORIZONS,
                                                                            *flat.shape[2:4])
              for name, model in forecasters.items()}
    recon = np.zeros((len(FAMILIES), 2, len(CONDITIONS), len(rnames), len(ROWS), len(COLUMNS)))
    forecast = np.zeros((len(FAMILIES), 2, len(CONDITIONS), len(fnames), HORIZONS, len(FORECAST_QUANTITIES)))
    motion = np.full((len(FAMILIES), 2, len(CONDITIONS), len(MOTION_QUANTITIES)), np.nan)
    coverage_sums = np.zeros((len(FAMILIES), 2, len(CONDITIONS), len(MEMORIES), len(COVERAGE_QUANTITIES)))
    comp = np.zeros((len(FAMILIES), 2, STEPS, 5, 2))
    examples = {}
    always = np.ones(STEPS, dtype=bool)
    for k, (family, s, shape, latent) in enumerate(sequences):
        f = FAMILIES.index(family)
        truth = np.asarray(latent.occupancy, dtype=bool)
        positions = np.array([[state.row, state.col] for state in latent.states])
        codes, outcomes = rendered[k]["regions"]["south"], rendered[k]["outcomes"]["south"]
        true_evidence = (codes == OBSERVED) | (codes == LIT)
        categories = pixel_categories(positions, sizes[family], true_evidence, DILATION)
        for c4 in range(5):
            comp[f, s, :, c4] = np.stack([((categories == c4) & truth).sum((1, 2)),
                                          ((categories == c4) & ~truth).sum((1, 2))], -1)
        mem_perfect, remembered_perfect = memory_predictions(np.where(true_evidence, truth, False).astype(np.float64),
                                                             true_evidence, positions, always, FALLBACK, alpha, MIN_COUNT)
        ref_recon, ref_future = trajectory_forecasts(catalogs["familiar_15"], outcomes, table, "cardinal")
        catalog_name, motion_set = ORACLE[family]
        chosen = [catalogs[catalog_name].names.index(n) for n, _, _ in families[family]]
        oracle_recon, oracle_future = trajectory_forecasts(catalogs[catalog_name], outcomes, table, motion_set, chosen)
        for c, condition in enumerate(CONDITIONS):
            p, evidence = reader.read(features[k, c], coverage, POSE)
            offsets, anchored = estimate_offsets(p, evidence)
            motion[f, s, c] = motion_diagnostics(offsets, anchored, positions)
            mem_est, remembered = memory_predictions(p, evidence, offsets, anchored, FALLBACK, alpha, MIN_COUNT)
            mem_true, remembered_true = memory_predictions(p, evidence, positions, always, FALLBACK, alpha, MIN_COUNT)
            before = categories == 2
            for q, kept in enumerate((remembered, remembered_true, remembered_perfect)):
                coverage_sums[f, s, c, q] = [(kept & before).sum(), before.sum()]
            networks = [net_out[f"network_{i + 1}"][k, c].astype(np.float64) for i in range(NETWORKS)]
            preds = {"mem_est": mem_est, "mem_true": mem_true, "mem_perfect": mem_perfect,
                     "reference_temporal": ref_recon, "family_oracle": oracle_recon}
            for i, net in enumerate(networks):
                preds[f"network_{i + 1}"] = net
                preds[f"hybrid_est_{i + 1}"] = np.where(remembered, mem_est, net)
                preds[f"hybrid_true_{i + 1}"] = np.where(remembered_true, mem_true, net)
                preds[f"hybrid_perfect_{i + 1}"] = np.where(remembered_perfect, mem_perfect, net)
            for g, name in enumerate(rnames):
                recon[f, s, c, g] = category_sums(preds[name], truth, categories, true_evidence)
            fc = {"reference_forecast": ref_future, "oracle_forecast": oracle_future}
            for i, net in enumerate(networks):
                fc[f"persistence_{i + 1}"] = np.repeat(net[:, None], HORIZONS, axis=1)
                fc[f"extrapolation_{i + 1}"] = extrapolations(net, offsets, anchored)
                fc[f"forecaster_{i + 1}"] = fc_out[f"forecaster_{i + 1}"][k, c]
            forecast[f, s, c] = forecast_sums(np.stack([fc[name] for name in fnames]), truth)
            if keep_examples and family in EXAMPLE_FAMILIES and condition == PRIMARY:
                key = f"scene{scene}_{family}_{shape}"
                t = list(EXAMPLE_FRAMES)
                examples.update({f"{key}_max": features[k, c][t][..., 1], f"{key}_truth": truth[t],
                                 f"{key}_categories": categories[t], f"{key}_network": preds["network_1"][t],
                                 f"{key}_mem_est": mem_est[t], f"{key}_hybrid_est": preds["hybrid_est_1"][t],
                                 f"{key}_mem_perfect": mem_perfect[t], f"{key}_family_oracle": oracle_recon[t]})
                o = EXAMPLE_ORIGIN
                examples.update({f"{key}_future_truth": truth[o + 1:o + 1 + HORIZONS],
                                 **{f"{key}_future_{label}": fc[f"{label}_1" if label in SEEDED else label][o]
                                    for label in FORECAST_LABELS}})
    return ({"recon": recon, "forecast": forecast, "motion": motion, "coverage": coverage_sums, "composition": comp},
            digest.hexdigest(), examples)


def evaluation_context(settings, pool, device):
    folder = ROOT / settings["training_run"] / "training"
    fit = json.loads((folder / "memory_fit.json").read_text())
    nets = {name: load_network(ROOT / record["path"], device)[0] for name, record in settings["stage_8_2_networks"].items()}
    training = json.loads((folder / "training_protocol_used.json").read_text())
    paths = forecaster_paths(settings["training_run"], training)
    forecasters = {f"forecaster_{i + 1}": load_forecaster(p, device)[0] for i, p in enumerate(paths)}
    if len(nets) != NETWORKS or len(forecasters) not in ((1, NETWORKS) if settings["smoke"] else (NETWORKS,)):
        raise AssertionError("unexpected number of networks or forecasters")
    while len(forecasters) < NETWORKS:           # smoke runs train one forecaster; reuse it so the layout is fixed
        forecasters[f"forecaster_{len(forecasters) + 1}"] = forecasters["forecaster_1"]
    return {"nets": nets, "forecasters": forecasters, "reader": reader_from(fit), "alpha": fit["alpha"],
            "catalogs": build_catalogs(pool), "table": outcome_log_table(CONFIG, **REFERENCE_MODEL), "pool": pool,
            "device": device, "polygons": frozen_polygon_family(), "coverage": coverage_map(POSE, CONFIG)}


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
    raw.update(recon_predictors=np.array(recon_names()), forecast_predictors=np.array(forecast_names()),
               families=np.array(FAMILIES), conditions=np.array(CONDITIONS), rows=np.array(ROWS),
               columns=np.array(COLUMNS), forecast_quantities=np.array(FORECAST_QUANTITIES),
               motion_quantities=np.array(MOTION_QUANTITIES))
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


def summary_mean(values):
    values = np.asarray(values, dtype=float)
    finite = np.isfinite(values)
    return {"mean": float(values[finite].mean()) if finite.any() else None, "scenes": int(finite.sum())}


def region_block(recon, region):
    """recon [..., rows, columns] -> [..., columns] for a row name or box_hidden."""
    if region == "box_hidden":
        return recon[..., 1:4, :].sum(-2)
    return recon[..., ROWS.index(region), :]


def recon_metric(block, metric):
    n_obj, n_free, sse_obj, sse_free, hits = (block[..., i] for i in range(len(COLUMNS)))
    if metric == "brier":
        return ratio(sse_obj + sse_free, n_obj + n_free)
    if metric == "balanced_brier":
        return .5 * (ratio(sse_obj, n_obj) + ratio(sse_free, n_free))
    if metric == "recall":
        return ratio(hits, n_obj)
    raise ValueError(metric)


def forecast_metric(sums, metric):
    n, n_obj, sse, sse_obj, log_loss, clipped, tp, fp, fn = (sums[..., i] for i in range(len(FORECAST_QUANTITIES)))
    if metric == "brier":
        return ratio(sse, n)
    if metric == "balanced_brier":
        return .5 * (ratio(sse_obj, n_obj) + ratio(sse - sse_obj, n - n_obj))
    if metric == "log_loss":
        return ratio(log_loss, n)
    if metric == "clipping_rate":
        return ratio(clipped, n)
    if metric == "iou":
        return ratio(tp, tp + fp + fn)
    raise ValueError(metric)


def recon_values(raw, label, group, condition, region, metric):
    names = list(raw["recon_predictors"])
    idx = members(names, label)
    c = CONDITIONS.index(condition)
    per_family = []
    for family in FAMILY_GROUPS.get(group, (group,)):
        f = FAMILIES.index(family)
        block = region_block(raw["recon"][:, f, :, c][:, :, idx], region).sum(1)     # [N, members, columns]
        per_family.append(nanmean(recon_metric(block, metric), axis=1))
    return nanmean(np.stack(per_family), axis=0)


def forecast_values(raw, label, group, condition, metric, horizon=None):
    names = list(raw["forecast_predictors"])
    idx = members(names, label)
    c = CONDITIONS.index(condition)
    per_family = []
    for family in FAMILY_GROUPS.get(group, (group,)):
        f = FAMILIES.index(family)
        s = raw["forecast"][:, f, :, c][:, :, idx].sum(1)                          # [N, members, H, Q]
        s = s.sum(2) if horizon is None else s[:, :, horizon]
        per_family.append(nanmean(forecast_metric(s, metric), axis=1))
    return nanmean(np.stack(per_family), axis=0)


def before_share(raw, family):
    """Per scene: category-2 pixels as a share of the hidden pixels inside the dilated box (object and free)."""
    comp = raw["composition"][:, FAMILIES.index(family)].sum((1, 2, 4))              # [N, 5 categories]
    return ratio(comp[:, 2], comp[:, 2:5].sum(1))


def contrast_differences(raw, spec):
    kind = spec["type"]
    if kind == "recon":
        a = recon_values(raw, spec["first"], spec["group"], spec["condition"], spec["region"], spec["metric"])
        b = recon_values(raw, spec["second"], spec["group"], spec["condition"], spec["region"], spec["metric"])
    elif kind == "forecast":
        a = forecast_values(raw, spec["first"], spec["group"], spec["condition"], spec["metric"])
        b = forecast_values(raw, spec["second"], spec["group"], spec["condition"], spec["metric"])
    elif kind == "share":
        a, b = before_share(raw, spec["first"]), before_share(raw, spec["second"])
    elif kind == "gain":
        def gain(family):
            return (recon_values(raw, "hybrid_est", family, spec["condition"], spec["region"], spec["metric"])
                    - recon_values(raw, "network", family, spec["condition"], spec["region"], spec["metric"]))
        a, b = gain(spec["first"]), gain(spec["second"])
    else:
        raise ValueError(kind)
    return a - b, a, b


def contrast_result(raw, settings, spec):
    difference, a, b = contrast_differences(raw, spec)
    boot = settings["bootstrap"]
    return {**spec, **paired_bootstrap(difference, boot["replicates"], boot["seed"]),
            "first_mean": summary_mean(a)["mean"], "second_mean": summary_mean(b)["mean"]}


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
        else:
            out[key] = "supported" if high < 0 else "contradicted" if low > 0 else "inconclusive"
    return out


def summarize(raw, settings):
    groups = list(FAMILIES) + [g for g in FAMILY_GROUPS if g not in FAMILIES]
    recon_tables = {group: {condition: {label: {region: {metric: summary_mean(recon_values(raw, label, group, condition,
                                                                                            region, metric))["mean"]
                                                         for metric in ("brier", "balanced_brier", "recall")}
                                                for region in REGIONS} for label in RECON_LABELS}
                            for condition in CONDITIONS} for group in groups}
    forecast_tables = {group: {condition: {label: {str(h + 1) if h is not None else "all": {
        metric: summary_mean(forecast_values(raw, label, group, condition, metric, h))["mean"]
        for metric in ("brier", "balanced_brier", "log_loss", "clipping_rate", "iou")}
        for h in [None, *range(HORIZONS)]} for label in FORECAST_LABELS} for condition in CONDITIONS} for group in groups}
    comp = raw["composition"]                                                        # [N, F, 2, T, 5, 2]
    composition = {}
    for f, family in enumerate(FAMILIES):
        c = comp[:, f]
        objects = c[..., 1:, 0].sum((0, 1, 2))                                       # categories 1-4 object pixels
        per_frame = c[..., 0].sum((0, 1))                                            # [T, 5]
        total = per_frame[:, 1:].sum(1)
        composition[family] = {
            "object_share_by_category": dict(zip(("now", "before", "later", "never"), (objects / objects.sum()).tolist())),
            "free_share_by_category": dict(zip(("now", "before", "later", "never"),
                                               (c[..., 1:, 1].sum((0, 1, 2)) / c[..., 1:, 1].sum()).tolist())),
            "object_observed_this_ping_by_frame": (per_frame[:, 1] / total).tolist(),
            "object_observed_so_far_by_frame": ((per_frame[:, 1] + per_frame[:, 2]) / total).tolist(),
            "before_share_of_box_hidden": summary_mean(before_share(raw, family))["mean"]}
    motion = {family: {condition: dict(zip(MOTION_QUANTITIES, [summary_mean(raw["motion"][:, f, :, c, q].ravel())["mean"]
                                                               for q in range(len(MOTION_QUANTITIES))]))
                       for c, condition in enumerate(CONDITIONS)} for f, family in enumerate(FAMILIES)}
    coverage = {family: {condition: {memory: (lambda s: float(s[0] / s[1]) if s[1] else None)(
        raw["coverage"][:, f, :, c, q].sum((0, 1))) for q, memory in enumerate(MEMORIES)}
        for c, condition in enumerate(CONDITIONS)} for f, family in enumerate(FAMILIES)}
    contrasts = [contrast_result(raw, settings, spec) for spec in CONTRASTS]
    summary = {"reconstruction": recon_tables, "forecast": forecast_tables, "composition": composition, "motion": motion,
               "memory_coverage_of_category_2": coverage, "contrasts": contrasts, "verdicts": verdicts(contrasts),
               "scenes": int(raw["recon"].shape[0])}
    return clean_json(summary)


def pilot_recommendation(raw, settings, seconds_per_scene):
    candidates, recommendation, details = PILOT_RULE["candidates"], None, {}
    for cid in PILOT_RULE["contrasts"]:
        d, _, _ = contrast_differences(raw, next(c for c in CONTRASTS if c["id"] == cid))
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

    keys = sorted({k[:-len("_truth")] for k in examples if k.endswith("_truth") and "_future" not in k})
    if keys:
        columns = [("max", "input (max channel)"), ("categories", "categories (true evidence)"), ("truth", "truth"),
                   ("network", "network"), ("mem_est", "memory (est. motion)"), ("hybrid_est", "hybrid"),
                   ("mem_perfect", "memory (PRIV.)"), ("family_oracle", "family oracle (PRIV.)")]
        frame = len(EXAMPLE_FRAMES) - 1
        category_map = ListedColormap(["#222222", "#9ecae1", "#fd8d3c", "#74c476", "#08306b"])
        fig, axes = plt.subplots(len(keys), len(columns), figsize=(1.9 * len(columns), 2.0 * len(keys)), squeeze=False)
        for i, key in enumerate(keys):
            for j, (name, title) in enumerate(columns):
                ax = axes[i, j]
                image = examples[f"{key}_{name}"][frame]
                if name == "categories":
                    ax.imshow(image, cmap=category_map, vmin=-.5, vmax=4.5, interpolation="nearest")
                else:
                    ax.imshow(image, cmap="gray" if name == "max" else "viridis", vmin=0, vmax=1, interpolation="nearest")
                ax.contour(examples[f"{key}_truth"][frame], levels=[.5], colors="w", linewidths=.5)
                ax.set_xticks([])
                ax.set_yticks([])
                if i == 0:
                    ax.set_title(title, fontsize=7)
            axes[i, 0].set_ylabel(key.replace("_", " "), fontsize=6)
        fig.suptitle(f"Stage 8.3 memory examples (frame {EXAMPLE_FRAMES[-1]}, standard). Categories: dark outside box, "
                     "light blue evidence now, orange seen before, green seen later, navy never", fontsize=8)
        fig.tight_layout()
        fig.savefig(output / "examples_memory.png", dpi=130)
        plt.close(fig)
        fig, axes = plt.subplots(len(keys), 1 + len(FORECAST_LABELS), figsize=(2.0 * (1 + len(FORECAST_LABELS)),
                                                                              2.0 * len(keys)), squeeze=False)
        for i, key in enumerate(keys):
            panels = [("truth t+4", examples[f"{key}_future_truth"][-1])] + [
                (label + (" (PRIV.)" if label in PRIVILEGED else ""), examples[f"{key}_future_{label}"][-1])
                for label in FORECAST_LABELS]
            for j, (title, image) in enumerate(panels):
                axes[i, j].imshow(image, cmap="viridis", vmin=0, vmax=1, interpolation="nearest")
                axes[i, j].contour(examples[f"{key}_future_truth"][-1], levels=[.5], colors="w", linewidths=.5)
                axes[i, j].set_xticks([])
                axes[i, j].set_yticks([])
                if i == 0:
                    axes[i, j].set_title(title, fontsize=7)
            axes[i, 0].set_ylabel(key.replace("_", " "), fontsize=6)
        fig.suptitle(f"Stage 8.3 forecasts made at frame {EXAMPLE_ORIGIN} for frame {EXAMPLE_ORIGIN + HORIZONS}", fontsize=8)
        fig.tight_layout()
        fig.savefig(output / "examples_forecast.png", dpi=130)
        plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
    for family, row in summary["composition"].items():
        axes[0].plot(range(STEPS), row["object_observed_this_ping_by_frame"], marker="o", ms=3, label=family)
        axes[1].plot(range(STEPS), row["object_observed_so_far_by_frame"], marker="o", ms=3, label=family)
    axes[0].set_title("object pixels with a first hit in this ping", fontsize=9)
    axes[1].set_title("object pixels with a first hit in this or an earlier ping", fontsize=9)
    for ax in axes:
        ax.set_xlabel("frame (ping)")
    axes[0].set_ylabel("share of object pixels")
    axes[1].legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(output / "observed_share.png", dpi=130)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
    for ax, group in zip(axes, ("familiar", "shape_unfamiliar")):
        for label in FORECAST_LABELS:
            values = [summary["forecast"][group][PRIMARY][label][str(h)]["brier"] for h in range(1, HORIZONS + 1)]
            ax.plot(range(1, HORIZONS + 1), [np.nan if v is None else v for v in values], marker="o",
                    label=label + (" (PRIV.)" if label in PRIVILEGED else ""))
        ax.set_title(group, fontsize=9)
        ax.set_xlabel("horizon (pings ahead)")
    axes[0].set_ylabel("future Brier (whole tile)")
    axes[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(output / "horizons.png", dpi=130)
    plt.close(fig)


def write_report(output, summary, settings, info):
    lines = [f"# Stage 8.3 report ({settings['mode']})", "",
             f"Scenes: {summary['scenes']} (seed {settings['test_seed']}); south pose. PRIVILEGED rows are labelled. Plain "
             "Brier unless stated; D3 and D4 use balanced Brier. No correction for multiplicity is applied to the "
             f"{len(CONTRASTS)} contrasts. Categories are built on the true acoustic evidence (evaluator-only).", "",
             "## Verdicts", ""]
    for key, value in summary["verdicts"].items():
        lines.append(f"- **{key}** ({VERDICT_RULES[key]['question']}): {value}")
    lines += ["", "## Contrasts (first - second, scene-paired 95% interval)", "", "| id | role | result | first | second |",
              "|---|---|---|---|---|"]
    for c in summary["contrasts"]:
        lines.append(f"| {c['id']} | {c['role']} | {interval(c)} | {fmt(c['first_mean'])} | {fmt(c['second_mean'])} |")
    for condition in CONDITIONS:
        lines += ["", f"## Reconstruction Brier by category ({condition})", "",
                  "| group | label | " + " | ".join(REGIONS) + " |", "|---|---|" + "---|" * len(REGIONS)]
        for group in list(FAMILIES) + ["shape_unfamiliar", "size_or_motion"]:
            for label in RECON_LABELS:
                row = summary["reconstruction"][group][condition][label]
                lines.append(f"| {group} | {label}{' (PRIV.)' if label in PRIVILEGED else ''} | "
                             + " | ".join(fmt(row[r]["brier"]) for r in REGIONS) + " |")
    lines += ["", f"## Forecast Brier by horizon ({PRIMARY})", "",
              "| group | label | t+1 | t+2 | t+3 | t+4 | all | log loss | clipping rate |", "|---|---|---|---|---|---|---|---|---|"]
    for group in list(FAMILIES) + ["shape_unfamiliar", "size_or_motion"]:
        for label in FORECAST_LABELS:
            row = summary["forecast"][group][PRIMARY][label]
            lines.append(f"| {group} | {label}{' (PRIV.)' if label in PRIVILEGED else ''} | "
                         + " | ".join(fmt(row[str(h)]["brier"]) for h in range(1, HORIZONS + 1))
                         + f" | {fmt(row['all']['brier'])} | {fmt(row['all']['log_loss'], 3)} | "
                         + f"{fmt(row['all']['clipping_rate'], 3)} |")
    lines += ["", "## Where the object pixels are (share by category; all frames)", "",
              "| family | now | before | later | never | before share of box hidden | observed this ping (last frame) | "
              "observed so far (last frame) |", "|---|---|---|---|---|---|---|---|"]
    for family, row in summary["composition"].items():
        s = row["object_share_by_category"]
        lines.append(f"| {family} | " + " | ".join(fmt(s[k], 3) for k in ("now", "before", "later", "never"))
                     + f" | {fmt(row['before_share_of_box_hidden'], 3)} | {fmt(row['object_observed_this_ping_by_frame'][-1], 3)}"
                     + f" | {fmt(row['object_observed_so_far_by_frame'][-1], 3)} |")
    lines += ["", "## Share of category-2 pixels each memory has data for (the rest fall back to the network)", "",
              "| family | condition | " + " | ".join(MEMORIES) + " |", "|---|---|" + "---|" * len(MEMORIES)]
    for family, rows in summary["memory_coverage_of_category_2"].items():
        for condition, row in rows.items():
            lines.append(f"| {family} | {condition} | " + " | ".join(fmt(row[m], 3) for m in MEMORIES) + " |")
    lines += ["", "## Motion estimated from sonar (shape-agnostic reader)", "",
              "| family | condition | anchored | exact offsets | exact steps | mean offset error (px) |", "|---|---|---|---|---|---|"]
    for family, rows in summary["motion"].items():
        for condition, row in rows.items():
            lines.append(f"| {family} | {condition} | " + " | ".join(fmt(row[q], 3) for q in MOTION_QUANTITIES) + " |")
    lines += ["", f"Device: {info['device']}. Protected files: {info['protected']}.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run, finish, verify

def run(output, mode, training_run=None):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_8_3") from None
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
    if mode != "smoke" and device.type != "mps":
        raise RuntimeError(f"pilot and test runs evaluate on mps, not {device.type}")
    write_json(output / "environment.json", {
        "python": platform.python_version(), "machine": platform.machine(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": sha(PROTOCOL_FILE) if mode == "test" else None})
    log(f"Stage 8.3 evaluation -> {output} (mode={mode}, device={device})", log_path)
    with get_context("spawn").Pool(WORKERS) as pool:
        started = time.time()
        context = evaluation_context(settings, pool, device)
        log(f"models, reader and perfect-geometry catalogs ready ({time.time() - started:.0f} s)", log_path)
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


def scene_digest(settings, scene, context):
    families = multimodal_scene(settings["test_seed"], scene, context["polygons"], {}, CONFIG)
    sequences = [latent for f in FAMILIES for _, latent, _ in families[f]]
    rendered = context["pool"].map(render_test_sequence, [(latent, {"south": POSE}, {"south": list(CONDITIONS)}, CONFIG)
                                                          for latent in sequences])
    digest = hashlib.sha256()
    for latent, r in zip(sequences, rendered):
        digest.update(r["sha256"].encode())
        digest.update(np.ascontiguousarray(latent.occupancy).tobytes())
        digest.update(np.ascontiguousarray(latent.masks).tobytes())
    return digest.hexdigest()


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
    saved = json.loads((output / "dataset_sha256.json").read_text())["per_scene"]
    counts = {len(saved), *(len(raw[k]) for k in ("recon", "forecast", "motion", "coverage", "composition"))}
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
    if not settings["smoke"] and device.type != "mps":
        raise RuntimeError(f"pilot and test runs are replayed on mps, not {device.type}")
    largest = 0.
    with get_context("spawn").Pool(WORKERS) as pool:
        context = evaluation_context(settings, pool, device)
        for scene in range(settings["test_scenes"]):
            if scene < replay:
                arrays, digest, _ = scene_evaluation(settings, scene, context)
                for key in ("recon", "forecast"):
                    old, new = raw[key][scene], arrays[key]
                    largest = max(largest, float(np.max(np.abs(new - old) / np.maximum(1., np.abs(old)))))
                for key in ("motion", "coverage", "composition"):
                    if not np.allclose(arrays[key], raw[key][scene], rtol=1e-12, atol=0, equal_nan=True):
                        raise AssertionError(f"replay changes {key} in scene {scene}")
            else:
                digest = scene_digest(settings, scene, context)
            if digest != saved[scene]:
                raise AssertionError(f"test data of scene {scene} do not regenerate exactly")
    if largest > settings["replay"]["relative_tolerance"]:
        raise AssertionError(f"replay differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True,
              "test_data_regenerated_scenes": settings["test_scenes"], "replay_scenes": replay,
              "replay_max_relative_difference": largest, "verdicts": json.loads((output / "summary.json").read_text())["verdicts"],
              "protected": check_protected() if MANIFEST.exists() else None}
    print(json.dumps(result, indent=1))
    return result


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
