"""Stage 7.7A: how much of unfamiliar-object reconstruction does object-centric memory alone solve?

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_7a.py --write-protocol
  .venv/bin/python experiments/stage_7_7a.py --snapshot-protected
  .venv/bin/python experiments/stage_7_7a.py --output results/stage_7_7a/<run>
  .venv/bin/python experiments/stage_7_7a.py --smoke --output results/stage_7_7a/<smoke run>
  .venv/bin/python experiments/stage_7_7a.py --verify results/stage_7_7a/<run>
  .venv/bin/python experiments/stage_7_7a.py --finish results/stage_7_7a/<run>   (only if the write-up crashed
      after the metrics were saved; it re-reads saved metrics and never re-evaluates)

Every scene holds the seven Stage 7.6 families (familiar, frozen polygons, scale 10, scale 20,
geometry, diagonal motion, combined), rendered by the corrected Stage 7.1-v2 renderer in the
three 7.1 conditions.

Compared:
- an object-centric memory with a shape-agnostic intensity perception and causally estimated
  motion, which knows only that the object is rigid and translates
- the same memory with the true motion (oracle-motion control)
- the same memory with the true visible occupancy and true motion (perfect-memory control)
- a hybrid that answers remembered hidden pixels from memory and everything else from the
  learned network
- the Stage 7.1-v2 retrained 7.2 networks
- the privileged family oracle

Every pixel near the object falls into one of four evaluator-only categories: visible now
(perception); hidden now but seen before (memory); first seen later (predictive imagination);
never seen (structural completion). The runner writes sufficient statistics, prespecified
contrasts, ratio estimands and the verdicts obtained by applying the frozen rules mechanically.
"""
import argparse
from dataclasses import asdict
import hashlib
import importlib.metadata
import itertools
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import (
    clean_json, fit_intensity_baseline, fmt, frame_contrast, interval, log, nanmean, pick_device, predict, sha, write_json,
)
from experiments.stage_7_4_7_6_v2 import ReferenceCache, scene_runtime_checks
from src.underwater_benchmark import (
    TEST_OCCLUSION_FRACTIONS, TRAIN_SEED, VALIDATION_SEED, array_sha256, frozen_polygon_family,
)
from src.underwater_benchmark_v2 import familiar_dataset_v2
from src.underwater_discovery import family_template
from src.underwater_environment import CONDITIONS
from src.underwater_environment_v2 import environment_description
from src.underwater_memory import (
    DETECT, MAX_SHIFT, MIN_ANCHOR_PIXELS, TIE_BREAK, category_sums, estimate_offsets, memory_predictions, pixel_categories,
)
from src.underwater_metrics import paired_bootstrap
from src.underwater_models import PerceptionNet
from src.underwater_retest_v2 import DISCOVERY_FAMILIES, SHIFTED_FAMILIES, discovery_families, shifted_scene_both_renderers

PROTOCOL_FILE = ROOT / "research" / "stage_7_7a" / "protocol.json"
PILOT_FILE = ROOT / "research" / "stage_7_7a" / "power_pilot.json"
MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_7a.json"
RESULTS_DIR = ROOT / "results" / "stage_7_7a"
NETWORK_RUN = "results/stage_7_1_v2/20261129_turbidity_v1"   # Stage 7.1-v2 retrained Stage 7.2 networks
NETWORK_SEEDS = (72011, 72012, 72013)
# Seeds of this study; none occurs in any earlier file (tests/test_stage_7_7a.py scans for them).
TEST_SEED_7_7A = 777300
BOOTSTRAP_SEED_7_7A = 777900
SMOKE_SEEDS_7_7A = {"test": 799791, "pilot": 799792, "unit_tests": 799793, "design_checks": 799794}
# The number of test scenes is read from the power-pilot record (research/stage_7_7a/power_pilot.json), so the
# analysis code does not change after the pilot (its SHA-256 at pilot time must equal the frozen code's).
SMOKE_SCENES = 2
CONDITION_NAMES = tuple(CONDITIONS)
ALPHA_GRID = (0.01, 0.03, 0.1, 0.3, 1.0)
CALIBRATION = {"train_episodes": 512, "validation_episodes": 256}
SMOKE_CALIBRATION = {"train_episodes": 64, "validation_episodes": 16}
FALLBACK = .5      # pure-memory answer for hidden pixels it never observed (reported only where memory answers)
MIN_COUNT = 1.     # observations needed before a hidden location is answered from memory
DILATION = 2
SOURCES = ("src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
           "src/underwater_benchmark_v2.py", "src/underwater_models.py", "src/underwater_reference.py",
           "src/underwater_reference_v2.py", "src/underwater_metrics.py", "src/underwater_generative.py",
           "src/underwater_forecast.py", "src/underwater_discovery.py", "src/underwater_retest_v2.py",
           "src/underwater_memory.py", "experiments/stage_7_2.py", "experiments/stage_7_4_7_6_v2.py",
           "experiments/stage_7_7a.py", "experiments/stage_7_7a_pilot.py", "tests/test_stage_7_7a.py")
ANALYSIS_CODE = ("src/underwater_memory.py", "experiments/stage_7_7a.py", "experiments/stage_7_7a_pilot.py")

SEEDED = ("v2_temporal", "v2_frame_only", "hybrid")
UNSEEDED = ("mem_est", "mem_oracle_motion", "mem_perfect", "family_oracle")
LABELS = SEEDED + UNSEEDED
REGIONS = ("perception", "memory", "predictive", "never_seen", "strip")   # categories 1-4 and the whole hidden strip
METRICS = ("balanced_brier", "brier", "object_recall", "object_brier")
TABLE_FAMILIES = DISCOVERY_FAMILIES + ("unfamiliar_pooled",)
# Memory-only predictors answer never-observed hidden pixels with a constant, so their numbers in the
# predictive and never-seen categories and in the whole strip are not interpretable; they are not reported.
MEMORY_ONLY = ("mem_est", "mem_oracle_motion", "mem_perfect")
NOT_REPORTED = {(label, region) for label in MEMORY_ONLY for region in ("predictive", "never_seen", "strip")}


def instances(labels=LABELS, seeds=NETWORK_SEEDS):
    out = []
    for label in labels:
        out += [f"{label}_s{seed}" for seed in seeds] if label in SEEDED else [label]
    return out


# ----------------------------------------------------------------------------- prespecified contrasts and rules

def _c(cid, first, second, region, role, family="unfamiliar_pooled", metric="balanced_brier", condition="all"):
    return {"id": cid, "first": first, "second": second, "region": region, "family": family, "metric": metric,
            "condition": condition, "role": role}


CONTRASTS = [
    _c("P1_memory_vs_network", "mem_est", "v2_temporal", "memory", "primary (mechanism): negative = memory better"),
    _c("P2_alignment_cost", "mem_est", "mem_oracle_motion", "memory", "primary: positive = estimated motion costs accuracy"),
    _c("P1_plain", "mem_est", "v2_temporal", "memory", "co-reported (proper score)", metric="brier"),
    _c("P2_plain", "mem_est", "mem_oracle_motion", "memory", "co-reported (proper score)", metric="brier"),
    *[_c(f"P1_{family}", "mem_est", "v2_temporal", "memory", "secondary (per family)", family=family)
      for family in DISCOVERY_FAMILIES],
    _c("P1_clean", "mem_est", "v2_temporal", "memory", "secondary (clean water)", condition="clean"),
    _c("P1_high", "mem_est", "v2_temporal", "memory", "secondary (high turbidity)", condition="high"),
    _c("P2_high", "mem_est", "mem_oracle_motion", "memory", "secondary (high turbidity)", condition="high"),
    _c("S1_perception_memory_vs_perfect", "mem_est", "mem_perfect", "memory", "secondary: cost of perception + alignment"),
    _c("S2_hybrid_strip", "hybrid", "v2_temporal", "strip", "secondary: whole hidden strip (Stage 7.6 region)"),
    _c("S2_hybrid_strip_plain", "hybrid", "v2_temporal", "strip", "co-reported (proper score)", metric="brier"),
    _c("S2_hybrid_strip_familiar", "hybrid", "v2_temporal", "strip", "secondary: does memory hurt where the prior is right?",
       family="familiar"),
    *[_c(f"S2_hybrid_strip_{family}", "hybrid", "v2_temporal", "strip", "secondary (per family)", family=family)
      for family in SHIFTED_FAMILIES],
    _c("S3_visible_perception", "mem_est", "v2_temporal", "perception",
       "secondary (mechanism): shape-agnostic intensity perception vs the network on visible pixels"),
]
# Ratio estimands: sums over the six unfamiliar families, shapes, conditions and scenes of squared errors in the
# evaluation region (seeded predictors averaged over seeds), ratio of sums, scenes resampled jointly.
RATIOS = {
    "share_memory": {"numerator": ("excess", "memory"), "denominator": ("excess", "hidden"),
                     "meaning": "share of the network's hidden-region excess squared error over the family oracle that lies in "
                                "the memory category (2)"},
    "share_predictive": {"numerator": ("excess", "predictive"), "denominator": ("excess", "hidden"),
                         "meaning": "share in the predictive-imagination category (3)"},
    "share_never_seen": {"numerator": ("excess", "never_seen"), "denominator": ("excess", "hidden"),
                         "meaning": "share in the never-seen category (4)"},
    "removed_memory_mem_est": {"numerator": ("gain", "memory", "mem_est"), "denominator": ("excess", "memory"),
                               "meaning": "fraction of the network's memory-category excess removed by mem_est"},
    "removed_memory_mem_oracle_motion": {"numerator": ("gain", "memory", "mem_oracle_motion"),
                                         "denominator": ("excess", "memory"),
                                         "meaning": "same for mem_oracle_motion"},
    "removed_memory_mem_perfect": {"numerator": ("gain", "memory", "mem_perfect"), "denominator": ("excess", "memory"),
                                   "meaning": "same for mem_perfect"},
    "removed_hidden_hybrid": {"numerator": ("gain", "hidden", "hybrid"), "denominator": ("excess", "hidden"),
                              "meaning": "HEADLINE: fraction of the network's whole hidden-region excess (categories 2-4) "
                                         "over the family oracle removed by the hybrid (memory where it has evidence)"},
}
DECISION_RULES = {
    "interval": "scene-paired percentile bootstrap 95% interval (2,000 resamples); 'above 0' means lower end > 0, "
                "'below 0' means upper end < 0",
    "R1_memory_beats_network_on_seen_parts": {
        "uses": "P1_memory_vs_network", "supported": "below 0", "contradicted": "above 0", "null": "includes 0",
        "meaning": "on hidden pixels of unfamiliar objects whose object-relative point was visible in an earlier frame, "
                   "the non-privileged memory is more accurate than the learned temporal network"},
    "R2_alignment_costs_accuracy": {
        "uses": "P2_alignment_cost", "supported": "above 0", "contradicted": "below 0", "null": "includes 0"},
    "R3_how_much_memory_solves": {
        "uses": "removed_hidden_hybrid",
        "most": "interval lower end >= 0.5", "less_than_half": "interval upper end < 0.5", "unresolved": "otherwise",
        "not_estimable": "the bootstrap interval of the denominator (the network's hidden-region excess over the oracle) "
                         "includes 0"},
    "remaining_target": "descriptive: share_predictive + share_never_seen (with intervals) is the part of the network's "
                        "excess that memory cannot address by construction: the target for Stages 7.7B-D",
    "ratio_definition": "ratio of sums over scenes (not a mean of per-scene ratios); numerator and denominator are "
                        "resampled jointly by scene; excess = network minus oracle squared error, gain = network minus "
                        "predictor squared error, both summed over the evaluation region of the named category, the six "
                        "unfamiliar families, both shapes and the three conditions",
    "restart_policy": "an evaluation may be restarted after a crash only if no metrics file (raw_metrics.npz, summary.json) "
                      "was written; every attempt is logged in execution.log and any restart is disclosed",
}


# ----------------------------------------------------------------------------- protocol

def checkpoint_paths():
    return {f"{label}_s{seed}": ROOT / NETWORK_RUN / "training" / "checkpoints" / f"{kind}_seed{seed}.pt"
            for label, kind in (("v2_temporal", "temporal"), ("v2_frame_only", "frame_only")) for seed in NETWORK_SEEDS}


def protocol_settings(smoke=False, pilot=False):
    pilot_record = json.loads(PILOT_FILE.read_text()) if PILOT_FILE.exists() else None
    if not smoke and not pilot:
        if pilot_record is None:
            raise AssertionError("run the power pilot first (experiments/stage_7_7a_pilot.py)")
        changed = [name for name, digest in pilot_record["sha256_at_pilot"].items() if sha(ROOT / name) != digest]
        if changed:
            raise AssertionError(f"analysis code changed after the power pilot: {changed}")
    seed = SMOKE_SEEDS_7_7A["test"] if smoke else SMOKE_SEEDS_7_7A["pilot"] if pilot else TEST_SEED_7_7A
    scenes = SMOKE_SCENES if smoke else None if pilot else int(pilot_record["chosen_test_scenes"])
    settings = {
        "stage": "7.7A", "part": "object-centric memory for unfamiliar objects", "version": 1, "smoke": smoke, "pilot": pilot,
        "question": "How much of hidden-region reconstruction of unfamiliar objects is solved by object-centric memory alone "
                    "(aligning a rigid object across frames and remembering what was seen), with no shape prior? How much "
                    "of memory's error is alignment? What remains for constructive imagination?",
        "authorization": "research/stage_7_7/PROPOSAL.md, decision of 2026-11-29: Stage 7.7A only",
        "environment": environment_description(),
        "renderer": "Stage 7.1-v2 render_sensor_v2 only (the corrected simulator)",
        "test_seed": seed, "test_scenes": scenes,
        "seeds": {"test": TEST_SEED_7_7A, "bootstrap": BOOTSTRAP_SEED_7_7A, "smoke_pilot_unit_design": SMOKE_SEEDS_7_7A,
                  "check": "occur in no earlier file (tests/test_stage_7_7a.py)"},
        "design": "Stage 7.6 shifted-family scenes (src/underwater_retest_v2.py shifted_scene_both_renderers, v2 packets "
                  "used): one nuisance draw per scene rendered for the seven families (familiar, frozen polygons cycled "
                  "by scene index, scale 10, scale 20, geometry, diagonal motion, combined); occluder width "
                  "0.10/0.25/0.40 by scene index modulo 3; three conditions; runtime no-leak checks on every scene",
        "families": list(DISCOVERY_FAMILIES), "conditions": {name: asdict(config) for name, config in CONDITIONS.items()},
        "perception": {
            "model": "Stage 7.2 optical-intensity logistic p = sigmoid(w*contrast + c), contrast = max over channels "
                     "|pixel - median valid colour| (experiments/stage_7_2.py frame_contrast); shape-agnostic",
            "fit": "two parameters refit on v2 renders of the first shared familiar training episodes (seed 720100), every "
                   "7th visible pixel (experiments/stage_7_2.py fit_intensity_baseline, unchanged)",
            "why_refit": "the frozen 7.2 weights were fit on leaky 7.1 images; a design check on a dedicated smoke seed found "
                         "the refit nearly identical (contrast threshold 0.179 vs 0.181), perfect visible segmentation in "
                         "clean and low water and recall 0.88-0.91 at high turbidity with no excess false positives next "
                         "to the strip (0.16% vs 0.20% elsewhere)"},
        "memory": {
            "assumption": "one rigid object that translates; no shape, size, motion family or speed is assumed",
            "evidence": "every visible pixel adds p to 'object' and 1 - p to 'not object' at its object-relative location",
            "motion_estimate": f"causal, on thresholded perception (object if p >= {DETECT}): anchored at the first frame "
                               f"with >= {MIN_ANCHOR_PIXELS} detected object pixel; each later displacement maximizes "
                               f"agreement with the detected observations of earlier frames over |d| <= {MAX_SHIFT} per "
                               f"axis (background over background scores exactly 0); ties prefer the previous displacement "
                               f"(penalty {TIE_BREAK} per pixel of change)",
            "evidence_counts": "observations are counted exactly (integer counts), so float rounding of p cannot drop a "
                               "location; soft evidence (sum of p) is used only in the predictions",
            "prediction": "visible pixels: current perception; hidden pixels observed >= min_count times: (object evidence + "
                          "alpha) / (count + 2 alpha); otherwise the fallback",
            "min_count": MIN_COUNT, "pure_memory_fallback": FALLBACK,
            "alpha": {"grid": ALPHA_GRID, "selection": "lowest plain Brier on remembered hidden pixels of the first v2 "
                                                       "familiar validation episodes (seed 720200), memory with estimated "
                                                       "motion; selected before any test scene and re-derived by --verify"},
            "calibration_data": SMOKE_CALIBRATION if smoke else CALIBRATION},
        "predictors": {
            "mem_est": "memory, intensity perception, estimated motion (non-privileged; primary)",
            "mem_oracle_motion": "memory, intensity perception, true positions (control: separates alignment from the rest)",
            "mem_perfect": "memory, true visible occupancy, true positions (PRIVILEGED: pure observability)",
            "hybrid": "mem_est on hidden pixels it remembers, the v2 temporal network everywhere else (one per network seed)",
            "v2_temporal, v2_frame_only": f"Stage 7.1-v2 retrained Stage 7.2 networks from {NETWORK_RUN}/training",
            "family_oracle": "PRIVILEGED v2 trajectory reference that knows the family's two templates, size and motion "
                             "(Stage 7.6 family oracle; src/underwater_retest_v2.py)"},
        "network_checkpoint_sha256": {str(path.relative_to(ROOT)): sha(path) for path in checkpoint_paths().values()},
        "categories": {"perception": "1: visible now", "memory": "2: hidden now; object-relative point visible earlier",
                       "predictive": "3: hidden now and before; visible later", "never_seen": "4: never visible",
                       "region": f"pixels in the object's box dilated by {DILATION} px (evaluator-only, true positions)",
                       "strip": "every hidden pixel of the image (the Stage 7.6 unseen region)"},
        "metrics": {"balanced_brier": "0.5 (mean squared error on object pixels + mean on background pixels)",
                    "brier": "mean squared error over all pixels (proper)", "object_recall": "object pixels with p >= 0.5",
                    "object_brier": "mean squared error on object pixels",
                    "pooling": "squared errors and counts summed over the 12 frames of a sequence, then the metric; "
                               "shapes averaged per scene; network seeds averaged; conditions averaged ('all'); "
                               "unfamiliar_pooled = mean over the six unfamiliar families"},
        "not_reported": sorted(f"{label}:{region}" for label, region in NOT_REPORTED),
        "contrasts": CONTRASTS, "ratios": RATIOS, "decision_rules": DECISION_RULES,
        "bootstrap": {"replicates": 50 if smoke else 2000, "seed": BOOTSTRAP_SEED_7_7A},
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
        "power_pilot": None if (smoke or pilot or pilot_record is None) else {
            "file": "research/stage_7_7a/power_pilot.json", "sha256": sha(PILOT_FILE), "rule": pilot_record["rule"],
            "chosen_test_scenes": pilot_record["chosen_test_scenes"]},
        "visualization": {"scene": 0, "family": "geometry", "shape_index": 0, "conditions": ["clean", "high"],
                          "frames": [0, 3, 6, 9, 11], "network_seed": NETWORK_SEEDS[0], "note": "the frozen polygons are never drawn"},
        "known_caveats": [
            "one simplified 2-D unitless toy; the memory's rigidity assumption is exactly true in this simulator",
            "the validity mask is supplied; the categories use the true positions (evaluator-only)",
            "the family oracle is privileged (it is given the true templates), so it bounds what the evidence allows only "
            "for an observer with that knowledge",
            "three network seeds; intervals are conditional on those networks",
            "no multiplicity correction; the primary contrasts are P1 and P2 and the headline estimand is removed_hidden_hybrid"],
    }
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    if not PILOT_FILE.exists():
        raise FileNotFoundError("run the power pilot first (experiments/stage_7_7a_pilot.py)")
    write_json(PROTOCOL_FILE, protocol_settings())
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


def protected_files():
    """Every earlier file (including all of Stage 7.1-v2 and 7.4/7.6-v2), hashed right before the single evaluation."""
    skip = ("research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/final_verification.log",
            "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json",
            "research/stage_7/STAGE_7_REPORT.md", "experiments/stage_7_manifest.py",
            "research/stage_7/protected_sha256_before_stage_7_7a.json", "research/stage_7_7/",   # living roadmap
            "research/stage_7_7a/", "results/stage_7_7a/", "experiments/stage_7_7a", "tests/test_stage_7_7a.py",
            "src/underwater_memory.py")
    files = {}
    for folder in ("checkpoints", "data", "experiments", "research", "results", "src", "tests"):
        for path in sorted((ROOT / folder).rglob("*")):
            name = str(path.relative_to(ROOT))
            if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store" and not name.startswith(skip):
                files[name] = sha(path)
    for name in ("readme.md", ".gitignore"):
        files[name] = sha(ROOT / name)
    return files


def snapshot_protected():
    if MANIFEST.exists():
        raise FileExistsError(f"{MANIFEST} is frozen; it is never overwritten")
    write_json(MANIFEST, protected_files())
    print(f"wrote {MANIFEST.name} ({len(json.loads(MANIFEST.read_text()))} files)")


def check_protected():
    manifest = json.loads(MANIFEST.read_text())
    changed = [name for name, digest in manifest.items() if not (ROOT / name).is_file() or sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"Protected files changed: {changed}")
    return {"verified_files": len(manifest), "changed_files": changed}


# ----------------------------------------------------------------------------- calibration (training/validation data only)

def intensity_probability(frames, masks, weights):
    """Shape-agnostic visible-object probability; 0 on invalid pixels."""
    contrast = frame_contrast(frames, masks).astype(np.float64)
    weights = np.asarray(weights, dtype=np.float64)
    p = 1 / (1 + np.exp(-(weights[0] * contrast + weights[1])))
    return np.where(masks, p, 0.)


def calibrate(settings):
    """Refit the perception on v2 training data and select alpha on v2 validation data. No test data."""
    sizes = settings["memory"]["calibration_data"]
    train = familiar_dataset_v2(TRAIN_SEED, sizes["train_episodes"])
    weights = fit_intensity_baseline(train)
    del train
    validation = familiar_dataset_v2(VALIDATION_SEED, sizes["validation_episodes"])
    p = intensity_probability(validation["frames"], validation["masks"], weights)
    sums = np.zeros((len(ALPHA_GRID), 2))
    for i in range(len(p)):
        offsets, anchored = estimate_offsets(p[i], validation["masks"][i])
        for a, alpha in enumerate(ALPHA_GRID):
            prediction, remembered = memory_predictions(p[i], validation["masks"][i], offsets, anchored, FALLBACK, alpha, MIN_COUNT)
            sums[a] += [((prediction - validation["occupancy"][i]) ** 2)[remembered].sum(), remembered.sum()]
    brier = sums[:, 0] / np.maximum(sums[:, 1], 1)
    return {"intensity_weights": [float(w) for w in weights], "alpha": float(ALPHA_GRID[int(np.argmin(brier))]),
            "alpha_grid": list(ALPHA_GRID), "validation_brier_on_remembered_pixels": [float(b) for b in brier],
            "remembered_pixels": int(sums[0, 1]),
            "validation_data_sha256": array_sha256(validation["frames"], validation["masks"], validation["occupancy"])}


# ----------------------------------------------------------------------------- evaluation of one scene

def load_networks(device):
    models = {}
    for name, path in checkpoint_paths().items():
        model = PerceptionNet(temporal="temporal" in name)
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=False)["state_dict"])
        models[name] = model.to(device).eval()
    return models


def scene_arrays(settings, scene, polygons):
    """One test scene (v2 packets). keys [(family, shape, condition)], frames, masks, truths, positions, sizes, names."""
    families = discovery_families(scene, polygons)
    _, rendered = shifted_scene_both_renderers(settings["test_seed"], scene, families, polygons)
    scene_runtime_checks([(latent, packets) for family in DISCOVERY_FAMILIES for _, latent, packets in rendered[family]])
    keys = list(itertools.product(range(len(DISCOVERY_FAMILIES)), range(2), range(len(CONDITION_NAMES))))
    entries = [rendered[DISCOVERY_FAMILIES[f]][s] for f, s, c in keys]
    frames = np.stack([entry[2]["v2"][CONDITION_NAMES[c]].frames for entry, (f, s, c) in zip(entries, keys)])
    masks = np.stack([entry[2]["v2"][CONDITION_NAMES[c]].masks for entry, (f, s, c) in zip(entries, keys)])
    truths = np.stack([entry[1].occupancy for entry in entries])
    positions = np.stack([[[state.row, state.col] for state in entry[1].states] for entry in entries])
    sizes = np.array([families[DISCOVERY_FAMILIES[f]][1] for f, s, c in keys])
    names = np.array([[rendered[family][s][0] for s in range(2)] for family in DISCOVERY_FAMILIES])
    return keys, families, frames, masks, truths, positions, sizes, names


def scene_evaluation(settings, scene, models, references, polygons, calibration, device, keep=None):
    """Sufficient statistics [F, S, C, instance, region, 5] and motion diagnostics [F, S, C, 2] of one scene."""
    keys, families, frames, masks, truths, positions, sizes, names = scene_arrays(settings, scene, polygons)
    n, steps = len(keys), frames.shape[1]
    names_all = instances()
    predictions = {name: np.zeros(truths.shape, dtype=np.float32) for name in names_all}
    for name in instances(("v2_temporal", "v2_frame_only")):
        predictions[name] = predict(models[name], frames, masks, device)
    weights, alpha = calibration["intensity_weights"], calibration["alpha"]
    perception = intensity_probability(frames, masks, weights)
    always = np.ones(steps, dtype=bool)
    motion = np.full((n, 3), np.nan)
    for k in range(n):
        offsets, anchored = estimate_offsets(perception[k], masks[k])
        first = np.nonzero(anchored)[0]
        if len(first):
            truth_offsets = positions[k][first] - positions[k][first[0]]
            steps_ok = (np.diff(offsets[first], axis=0) == np.diff(positions[k][first], axis=0)).all(1)
            motion[k] = [anchored.mean(), (offsets[first] == truth_offsets).all(1).mean(),
                         steps_ok.mean() if len(steps_ok) else np.nan]
        else:
            motion[k] = [0., np.nan, np.nan]
        estimate, remembered = memory_predictions(perception[k], masks[k], offsets, anchored, FALLBACK, alpha, MIN_COUNT)
        predictions["mem_est"][k] = estimate
        predictions["mem_oracle_motion"][k] = memory_predictions(perception[k], masks[k], positions[k], always, FALLBACK,
                                                                 alpha, MIN_COUNT)[0]
        visible_truth = np.where(masks[k], truths[k], False).astype(float)
        predictions["mem_perfect"][k] = memory_predictions(visible_truth, masks[k], positions[k], always, FALLBACK,
                                                           alpha, MIN_COUNT)[0]
        for seed in NETWORK_SEEDS:
            predictions[f"hybrid_s{seed}"][k] = np.where(remembered, estimate, predictions[f"v2_temporal_s{seed}"][k])
        f, s, c = keys[k]
        shapes, size, motion_family = families[DISCOVERY_FAMILIES[f]]
        templates = [family_template(name, size, polygons) for name in shapes]
        oracle = references.get(shapes, templates, motion_family, CONDITION_NAMES[c], "v2")
        trajectory = oracle.trajectory_weights(frames[k], masks[k], (len(shapes),))[len(shapes)]
        predictions["family_oracle"][k] = np.stack([oracle.future_marginal(trajectory[t], t) for t in range(steps)])
    sums = np.zeros((len(DISCOVERY_FAMILIES), 2, len(CONDITION_NAMES), len(names_all), len(REGIONS), 5))
    diagnostics = np.full((len(DISCOVERY_FAMILIES), 2, len(CONDITION_NAMES), 3), np.nan)
    categories = {}
    for k, (f, s, c) in enumerate(keys):
        if (f, s) not in categories:  # masks and positions do not depend on the condition
            categories[(f, s)] = pixel_categories(positions[k], int(sizes[k]), masks[k], DILATION)
        for g, name in enumerate(names_all):
            sums[f, s, c, g] = category_sums(predictions[name][k].astype(float), truths[k], categories[(f, s)], masks[k])
        diagnostics[f, s, c] = motion[k]
    if keep is not None:
        keep.update(keys=keys, frames=frames, masks=masks, truths=truths, predictions=predictions, categories=categories)
    return sums, diagnostics, names, array_sha256(frames, masks, truths)


def evaluate_test(settings, models, calibration, device, log_path, scenes=None):
    """All test scenes: (raw arrays, example arrays, data digest). Nothing is written here."""
    scenes = settings["test_scenes"] if scenes is None else scenes
    polygons, references = frozen_polygon_family(), ReferenceCache()
    names_all = instances()
    sums = np.zeros((scenes, len(DISCOVERY_FAMILIES), 2, len(CONDITION_NAMES), len(names_all), len(REGIONS), 5))
    diagnostics = np.zeros((scenes, len(DISCOVERY_FAMILIES), 2, len(CONDITION_NAMES), 3))
    shape_names = np.empty((scenes, len(DISCOVERY_FAMILIES), 2), dtype=object)
    vis = settings["visualization"]
    digest, started, examples = hashlib.sha256(), time.time(), {}
    for scene in range(scenes):
        keep = {} if scene == vis["scene"] else None
        sums[scene], diagnostics[scene], shape_names[scene], data_hash = scene_evaluation(
            settings, scene, models, references, polygons, calibration, device, keep)
        digest.update(data_hash.encode())
        if keep is not None:
            examples = example_arrays(keep, settings)
        if log_path is not None and (scene % 12 == 0 or scene == scenes - 1):
            log(f"evaluated scene {scene + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    raw = dict(sums=sums, diagnostics=diagnostics, shape_names=shape_names.astype(str), predictors=np.array(names_all),
               families=np.array(DISCOVERY_FAMILIES), conditions=np.array(CONDITION_NAMES), regions=np.array(REGIONS),
               occlusion_fraction=np.array([TEST_OCCLUSION_FRACTIONS[i % 3] for i in range(scenes)]))
    return raw, examples, digest.hexdigest()


def example_arrays(keep, settings):
    vis = settings["visualization"]
    f, s = DISCOVERY_FAMILIES.index(vis["family"]), vis["shape_index"]
    out = {}
    for condition in vis["conditions"]:
        k = keep["keys"].index((f, s, CONDITION_NAMES.index(condition)))
        out[f"frames_{condition}"] = keep["frames"][k]
        for label in ("v2_temporal", "hybrid"):
            out[f"{label}_{condition}"] = keep["predictions"][f"{label}_s{vis['network_seed']}"][k]
        for label in ("mem_est", "family_oracle"):
            out[f"{label}_{condition}"] = keep["predictions"][label][k]
    k = keep["keys"].index((f, s, 0))
    out["truth"], out["masks"], out["categories"] = keep["truths"][k], keep["masks"][k], keep["categories"][(f, s)]
    return out


def regenerate_test_digest(settings):
    polygons, digest = frozen_polygon_family(), hashlib.sha256()
    for scene in range(settings["test_scenes"]):
        _, _, frames, masks, truths, _, _, _ = scene_arrays(settings, scene, polygons)
        digest.update(array_sha256(frames, masks, truths).encode())
    return digest.hexdigest()


# ----------------------------------------------------------------------------- statistics

def sequence_metrics(sums):
    """[..., 5 stats] -> [..., 4 metrics] (balanced Brier, Brier, object recall, object Brier); NaN where undefined."""
    n_obj, n_bg, sse_obj, sse_bg, hits = np.moveaxis(sums, -1, 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        obj = np.where(n_obj > 0, sse_obj / n_obj, np.nan)
        bg = np.where(n_bg > 0, sse_bg / n_bg, np.nan)
        balanced = np.where((n_obj > 0) & (n_bg > 0), .5 * (obj + bg), np.nan)
        plain = np.where(n_obj + n_bg > 0, (sse_obj + sse_bg) / (n_obj + n_bg), np.nan)
        recall = np.where(n_obj > 0, hits / n_obj, np.nan)
    return np.stack([balanced, plain, recall, obj], -1)


def seed_average(values, names, axis):
    columns = []
    for label in LABELS:
        members = [i for i, name in enumerate(names) if name == label or name.rsplit("_s", 1)[0] == label]
        columns.append(nanmean(np.take(values, members, axis=axis), axis=axis))
    return np.stack(columns, axis)


def metric_table(raw):
    """[scene, family (+ unfamiliar_pooled), condition (+ all), label, region, metric]."""
    metrics = sequence_metrics(raw["sums"].astype(float))           # [scene, F, S, C, inst, region, metric]
    per_scene = nanmean(metrics, axis=2)                              # shapes averaged
    per_scene = seed_average(per_scene, list(raw["predictors"]), 3)   # [scene, F, C, label, region, metric]
    per_scene = np.concatenate([per_scene, nanmean(per_scene, axis=2)[:, :, None]], 2)  # condition 'all'
    unfamiliar = [DISCOVERY_FAMILIES.index(f) for f in SHIFTED_FAMILIES]
    return np.concatenate([per_scene, nanmean(per_scene[:, unfamiliar], axis=1)[:, None]], 1)


def squared_error_sums(raw):
    """Per scene, unfamiliar families, shapes and conditions summed: squared error per label and region [scene, label, region]."""
    sse = raw["sums"][..., 2] + raw["sums"][..., 3]                    # [scene, F, S, C, inst, region]
    unfamiliar = [DISCOVERY_FAMILIES.index(f) for f in SHIFTED_FAMILIES]
    sse = sse[:, unfamiliar].sum((1, 2, 3))                           # [scene, inst, region]
    return seed_average(sse[:, :, None], list(raw["predictors"]), 1)[:, :, 0]


def ratio_terms(sse, spec):
    """Per-scene numerator and denominator of a ratio estimand."""
    region_index = {"memory": [1], "predictive": [2], "never_seen": [3], "hidden": [1, 2, 3]}

    def term(kind, region, label=None):
        net, oracle = sse[:, LABELS.index("v2_temporal")], sse[:, LABELS.index("family_oracle")]
        cols = region_index[region]
        if kind == "excess":
            return (net[:, cols] - oracle[:, cols]).sum(1)
        return (net[:, cols] - sse[:, LABELS.index(label)][:, cols]).sum(1)

    return term(*spec["numerator"]), term(*spec["denominator"])


def ratio_estimate(numerator, denominator, replicates, seed):
    rng = np.random.default_rng(seed)
    picks = rng.integers(len(numerator), size=(replicates, len(numerator)))
    num, den = numerator[picks].sum(1), denominator[picks].sum(1)
    den_interval = [float(np.quantile(den, .025)), float(np.quantile(den, .975))]
    estimable = not (den_interval[0] <= 0 <= den_interval[1])
    ratios = num / den
    return {"estimate": float(numerator.sum() / denominator.sum()) if denominator.sum() != 0 else None,
            "low": float(np.quantile(ratios, .025)) if estimable else None,
            "high": float(np.quantile(ratios, .975)) if estimable else None,
            "denominator_interval": den_interval, "estimable": bool(estimable), "scenes": int(len(numerator))}


def contrast_differences(spec, table):
    f = TABLE_FAMILIES.index(spec["family"])
    c = (list(CONDITION_NAMES) + ["all"]).index(spec["condition"])
    r, m = REGIONS.index(spec["region"]), METRICS.index(spec["metric"])
    return table[:, f, c, LABELS.index(spec["first"]), r, m] - table[:, f, c, LABELS.index(spec["second"]), r, m]


def verdicts(contrasts, ratios):
    by_id = {entry["id"]: entry for entry in contrasts}

    def above(cid):
        return by_id[cid]["low"] is not None and by_id[cid]["low"] > 0

    def below(cid):
        return by_id[cid]["high"] is not None and by_id[cid]["high"] < 0

    r1 = "supported" if below("P1_memory_vs_network") else "contradicted" if above("P1_memory_vs_network") else "null"
    r2 = "supported" if above("P2_alignment_cost") else "contradicted" if below("P2_alignment_cost") else "null"
    head = ratios["removed_hidden_hybrid"]
    if not head["estimable"]:
        r3 = "not_estimable"
    elif head["low"] >= .5:
        r3 = "most"
    elif head["high"] < .5:
        r3 = "less_than_half"
    else:
        r3 = "unresolved"
    return {"R1_memory_beats_network_on_seen_parts": r1, "R2_alignment_costs_accuracy": r2, "R3_how_much_memory_solves": r3}


def summarize(raw, settings):
    table = metric_table(raw)
    boot = settings["bootstrap"]
    summary = {"means": {}, "contrasts": [], "ratios": {}, "motion": {}, "category_pixels": {}}
    for f, family in enumerate(TABLE_FAMILIES):
        summary["means"][family] = {}
        for c, condition in enumerate(list(CONDITION_NAMES) + ["all"]):
            entry = {}
            for p, label in enumerate(LABELS):
                entry[label] = {}
                for r, region in enumerate(REGIONS):
                    if (label, region) in NOT_REPORTED:
                        continue
                    values = table[:, f, c, p, r]
                    entry[label][region] = {metric: (float(nanmean(values[:, m])) if np.isfinite(values[:, m]).any() else None)
                                            for m, metric in enumerate(METRICS)}
            summary["means"][family][condition] = entry
    for spec in CONTRASTS:
        summary["contrasts"].append({**spec, **paired_bootstrap(contrast_differences(spec, table), boot["replicates"], boot["seed"])})
    sse = squared_error_sums(raw)
    for name, spec in RATIOS.items():
        summary["ratios"][name] = {**ratio_estimate(*ratio_terms(sse, spec), boot["replicates"], boot["seed"]),
                                   "meaning": spec["meaning"]}
    diagnostics = raw["diagnostics"].astype(float)                     # [scene, F, S, C, 3]
    for f, family in enumerate(DISCOVERY_FAMILIES):
        summary["motion"][family] = {condition: {"anchored_fraction": float(nanmean(diagnostics[:, f, :, c, 0])),
                                                 "exact_offset_fraction": float(nanmean(diagnostics[:, f, :, c, 1])),
                                                 "exact_step_fraction": float(nanmean(diagnostics[:, f, :, c, 2]))}
                                     for c, condition in enumerate(CONDITION_NAMES)}
    counts = raw["sums"][:, :, :, 0, 0, :4, 0]                          # object pixels per category (condition-independent)
    for f, family in enumerate(DISCOVERY_FAMILIES):
        totals = counts[:, f].sum((0, 1))
        hidden = totals[1:].sum()
        summary["category_pixels"][family] = {region: float(totals[i] / hidden) if i and hidden else None
                                              for i, region in enumerate(REGIONS[:4])}
    summary["verdicts"] = verdicts(summary["contrasts"], summary["ratios"])
    return clean_json(summary)


# ----------------------------------------------------------------------------- figures and report

def make_figures(output, summary, settings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    families = list(TABLE_FAMILIES)
    fig, axes = plt.subplots(1, 3, figsize=(18, 5), sharey=True)
    for ax, region in zip(axes, ("memory", "predictive", "never_seen")):
        labels = [l for l in ("v2_temporal", "mem_est", "mem_oracle_motion", "mem_perfect", "hybrid", "family_oracle")
                  if (l, region) not in NOT_REPORTED]
        for i, label in enumerate(labels):
            heights = [summary["means"][fam]["all"][label][region]["balanced_brier"] for fam in families]
            ax.bar(np.arange(len(families)) + (i - len(labels) / 2) * .13, [np.nan if v is None else v for v in heights], .13,
                   label=label)
        ax.set_xticks(range(len(families)), families, rotation=45, fontsize=7)
        ax.set_title(f"{region} category: balanced Brier (lower is better)", fontsize=9)
    axes[0].legend(fontsize=7)
    fig.suptitle("Stage 7.7A: hidden-pixel error by category (conditions pooled; oracle and mem_perfect are privileged)", fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, .94))
    fig.savefig(output / "categories.png", dpi=120)
    plt.close(fig)
    data = np.load(output / "examples.npz")
    if not data.files:
        return
    vis = settings["visualization"]
    rows = [("truth (evaluator)", lambda c, t: data["truth"][t]), ("categories (0-4)", lambda c, t: data["categories"][t] / 4),
            ("evidence", lambda c, t: data[f"frames_{c}"][t]), ("v2 temporal net", lambda c, t: data[f"v2_temporal_{c}"][t]),
            ("memory (est. motion)", lambda c, t: data[f"mem_est_{c}"][t]), ("hybrid", lambda c, t: data[f"hybrid_{c}"][t]),
            ("family oracle", lambda c, t: data[f"family_oracle_{c}"][t])]
    for condition in vis["conditions"]:
        fig, axes = plt.subplots(len(rows), len(vis["frames"]), figsize=(2.2 * len(vis["frames"]), 2.0 * len(rows)))
        for r, (title, getter) in enumerate(rows):
            for c, t in enumerate(vis["frames"]):
                image, ax = getter(condition, t), axes[r, c]
                ax.imshow(np.clip(image, 0, 1) if image.ndim == 3 else image, cmap=None if image.ndim == 3 else "viridis",
                          vmin=0, vmax=1)
                ax.set_xticks([])
                ax.set_yticks([])
                if r == 0:
                    ax.set_title(f"frame {t}", fontsize=9)
                if c == 0:
                    ax.set_ylabel(title, fontsize=7)
        fig.suptitle(f"Stage 7.7A scene {vis['scene']}, {vis['family']} family, {condition} water (fixed selection)", fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, .975))
        fig.savefig(output / f"example_{condition}.png", dpi=110)
        plt.close(fig)


def write_report(output, summary, settings, info):
    lines = ["# Stage 7.7A executed report — object-centric memory for unfamiliar objects", "",
             "Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7a/README.md`. "
             f"{settings['test_scenes']} scenes × 7 families × 2 shapes × 3 conditions, v2 renderer, seed {settings['test_seed']}. "
             "Network and hybrid rows average three seeds; mem_perfect and family_oracle are privileged.", "",
             "## Verdicts (frozen decision rules, applied mechanically)", ""]
    lines += [f"- **{key}**: {value}" for key, value in summary["verdicts"].items()]
    lines += ["", "## Ratio estimands (unfamiliar families pooled; ratio of sums; joint scene bootstrap)", "",
              "| estimand | estimate | 95% interval | denominator interval | meaning |", "|---|---:|---|---|---|"]
    for name, e in summary["ratios"].items():
        ci = f"[{e['low']:.3f}, {e['high']:.3f}]" if e["estimable"] else "not estimable"
        lines.append(f"| {name} | {fmt(e['estimate'], 3)} | {ci} | [{e['denominator_interval'][0]:.1f}, "
                     f"{e['denominator_interval'][1]:.1f}] | {e['meaning']} |")
    lines += ["", "## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)", "",
              "| id | role | first − second | family | region | metric | condition | result | scenes |",
              "|---|---|---|---|---|---|---|---|---:|"]
    for e in summary["contrasts"]:
        lines.append(f"| {e['id']} | {e['role']} | {e['first']} − {e['second']} | {e['family']} | {e['region']} | {e['metric']} | "
                     f"{e['condition']} | {interval(e)} | {e['scenes']} |")
    for family in TABLE_FAMILIES:
        lines += ["", f"## {family}: balanced Brier / object recall by category (conditions pooled)", "",
                  "| predictor | perception | memory | predictive | never seen | strip |", "|---|---|---|---|---|---|"]
        for label in LABELS:
            row = summary["means"][family]["all"][label]
            cells = [f"{fmt(row[r]['balanced_brier'])} / {fmt(row[r]['object_recall'], 3)}" if r in row else "—" for r in REGIONS]
            lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines += ["", "## Hidden object pixels by category (share of hidden object pixels)", "",
              "| family | memory | predictive | never seen |", "|---|---:|---:|---:|"]
    for family, shares in summary["category_pixels"].items():
        lines.append(f"| {family} | {fmt(shares['memory'], 3)} | {fmt(shares['predictive'], 3)} | {fmt(shares['never_seen'], 3)} |")
    lines += ["", "## Motion estimation (mem_est): exact offset since the anchor / exact frame-to-frame step", "",
              "| family | clean | low | high |", "|---|---:|---:|---:|"]
    for family, entry in summary["motion"].items():
        lines.append(f"| {family} | " + " | ".join(f"{fmt(entry[c]['exact_offset_fraction'], 3)} / "
                                                    f"{fmt(entry[c]['exact_step_fraction'], 3)}" for c in CONDITION_NAMES) + " |")
    protected = info["protected"]
    status = (f"PROTECTED FILES CHANGED: {protected['error']}" if "error" in protected
              else f"Protected files verified unchanged: {protected['verified_files']}.")
    lines += ["", f"Calibration: {info['calibration']}.", f"Device: {info['device']}. {status}", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run, finish, verify

def run(output, smoke):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_7a") from None
    if any((output / name).exists() for name in ("raw_metrics.npz", "summary.json")):
        raise FileExistsError("this run folder was already evaluated; the test set is evaluated once")
    if (output / "protocol_used.json").exists():
        log("RESTART: an earlier evaluation attempt ended before writing any metrics file", output / "execution.log")
    settings = protocol_settings(smoke)
    if not smoke:
        if not PROTOCOL_FILE.exists() or json.loads(PROTOCOL_FILE.read_text()) != settings:
            raise AssertionError("settings differ from the frozen protocol (or it is missing)")
        if not MANIFEST.exists():
            raise FileNotFoundError("take the protected-file snapshot first (--snapshot-protected)")
        for other in RESULTS_DIR.glob("*/protocol_used.json"):  # the test set is evaluated once, in one folder
            if other.parent != output and not json.loads(other.read_text())["smoke"]:
                raise FileExistsError(f"the test set was already evaluated (or attempted) in {other.parent.name}")
    if MANIFEST.exists():
        check_protected()
    output.mkdir(parents=True, exist_ok=True)
    log_path = output / "execution.log"
    device = pick_device()
    write_json(output / "protocol_used.json", settings)
    write_json(output / "environment.json", {
        "python": platform.python_version(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": None if smoke else sha(PROTOCOL_FILE),
        "source_sha256": {name: sha(ROOT / name) for name in SOURCES},
        "checkpoint_sha256": {str(path.relative_to(ROOT)): sha(path) for path in checkpoint_paths().values()}})
    log(f"Stage 7.7A evaluation -> {output} (smoke={smoke}, device={device})", log_path)
    calibration = calibrate(settings)
    write_json(output / "calibration.json", calibration)
    log(f"calibration (training/validation data only): {calibration['intensity_weights']}, alpha {calibration['alpha']}", log_path)
    models = load_networks(device)
    log("evaluating the test scenes once", log_path)
    raw, examples, digest = evaluate_test(settings, models, calibration, device, log_path)
    np.savez_compressed(output / "raw_metrics.npz", **raw)   # metrics files written only after the whole evaluation
    np.savez_compressed(output / "examples.npz", **examples)
    write_json(output / "dataset_sha256.json", {"test": digest})
    finish(output)


def finish(output):
    output = output.resolve()
    for name in ("protocol_used.json", "environment.json", "calibration.json", "raw_metrics.npz", "examples.npz",
                 "dataset_sha256.json"):
        if not (output / name).exists():
            raise FileNotFoundError(f"{name} is missing: the evaluation did not complete")
    if (output / "artifact_sha256.json").exists():
        raise FileExistsError("this run is already finished")
    settings = json.loads((output / "protocol_used.json").read_text())
    summary = summarize(dict(np.load(output / "raw_metrics.npz")), settings)
    write_json(output / "summary.json", summary)
    make_figures(output, summary, settings)
    try:
        protected = check_protected() if MANIFEST.exists() else {"verified_files": 0, "changed_files": []}
    except AssertionError as error:
        protected = {"verified_files": 0, "error": str(error)}
    info = {"device": json.loads((output / "environment.json").read_text())["device"], "protected": protected,
            "calibration": json.loads((output / "calibration.json").read_text()), "verdicts": summary["verdicts"]}
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", info)
    write_json(output / "artifact_sha256.json", {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*"))
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log")})
    log(f"done: {summary['verdicts']}", output / "execution.log")


def verify(output, replay_scenes=2):
    output = output.resolve()
    settings = json.loads((output / "protocol_used.json").read_text())
    if not settings["smoke"] and not MANIFEST.exists():
        raise FileNotFoundError("the protected-file snapshot of this study is missing")
    manifest = json.loads((output / "artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(output / name) != digest:
            raise AssertionError(f"artifact changed: {name}")
    if "error" in json.loads((output / "run_info.json").read_text())["protected"]:
        raise AssertionError("protected files changed during the run (see run_info.json)")
    environment = json.loads((output / "environment.json").read_text())
    for name, digest in {**environment["source_sha256"], **environment["checkpoint_sha256"]}.items():
        if sha(ROOT / name) != digest:
            raise AssertionError(f"source or checkpoint changed: {name}")
    if settings != protocol_settings(settings["smoke"]):
        raise AssertionError("settings no longer reproduce from the code")
    if not settings["smoke"] and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("frozen protocol differs from the protocol used")
    calibration = calibrate(settings)
    if calibration != json.loads((output / "calibration.json").read_text()):
        raise AssertionError("calibration does not re-derive from the training/validation data")
    raw = dict(np.load(output / "raw_metrics.npz"))
    if summarize(raw, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    if regenerate_test_digest(settings) != json.loads((output / "dataset_sha256.json").read_text())["test"]:
        raise AssertionError("test data do not regenerate exactly")
    device = pick_device()
    models = load_networks(device)
    polygons, references, largest = frozen_polygon_family(), ReferenceCache(), 0.
    for scene in range(min(replay_scenes, settings["test_scenes"])):
        sums, diagnostics, _, _ = scene_evaluation(settings, scene, models, references, polygons, calibration, device)
        old = raw["sums"][scene]
        largest = max(largest, float(np.max(np.abs(sums - old) / np.maximum(1, np.abs(old)))))
        if not np.array_equal(np.isnan(diagnostics), np.isnan(raw["diagnostics"][scene])):
            raise AssertionError("replay changes which motion diagnostics are defined")
    if largest > 1e-4:
        raise AssertionError(f"replay differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True, "test_data_regenerated": True,
              "runtime_checks_rerun_on_all_test_scenes": True, "calibration_rederived": True,
              "replay_scenes": replay_scenes, "replay_max_relative_difference": largest,
              "verdicts": json.loads((output / "summary.json").read_text())["verdicts"],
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
        run(args.output, args.smoke)


if __name__ == "__main__":
    main()
