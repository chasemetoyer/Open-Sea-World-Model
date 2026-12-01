"""Stage 7.1-v2, part 2: does turbidity hurt hidden-region reconstruction once leakage is removed?

Usage, from the repository root. Part 1 (experiments/stage_7_1_v2_train.py) first
trains the v2 networks into <run>/training.
  .venv/bin/python experiments/stage_7_1_v2.py --write-protocol
  .venv/bin/python experiments/stage_7_1_v2.py --snapshot-protected
  .venv/bin/python experiments/stage_7_1_v2.py --output results/stage_7_1_v2/<run>
  .venv/bin/python experiments/stage_7_1_v2.py --smoke --output results/stage_7_1_v2/<smoke run>
  .venv/bin/python experiments/stage_7_1_v2.py --verify results/stage_7_1_v2/<run>
  .venv/bin/python experiments/stage_7_1_v2.py --finish results/stage_7_1_v2/<run>   (only if the write-up
      crashed after the metrics were saved; it re-reads saved metrics and never re-evaluates)

Every paired test scene (fresh seed) is rendered by the frozen Stage 7.1 renderer
and by the v2 renderer, in the three exact Stage 7.1 conditions. The frozen
Stage 7.2 networks, the v2-retrained networks and the privileged reference matched
to each renderer are evaluated once. The runner writes raw per-frame metrics,
prespecified scene-paired bootstrap contrasts and verdicts obtained by applying
the frozen decision rules mechanically.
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
from experiments.stage_7_1_v2_train import TRAINING_PROTOCOL_FILE, datasets, training_settings, verify_training
from experiments.stage_7_2 import clean_json, fmt, interval, log, nanmean, pick_device, predict, sha, write_json
from src.underwater_benchmark import FAMILIAR_SHAPES, STEPS, TEST_OCCLUSION_FRACTIONS, array_sha256, standard_templates
from src.underwater_benchmark_v2 import BOOTSTRAP_SEED_V2, SMOKE_SEEDS_V2, TEST_SEED_V2, paired_scene_both_renderers
from src.underwater_environment import CONDITIONS
from src.underwater_environment_v2 import environment_description, render_sensor_v2, visible_part_only
from src.underwater_metrics import (
    DEEP_MARGIN, REGION_METRICS, THRESHOLD, deep_unseen_region, paired_bootstrap, region_scores, thresholded_iou,
)
from src.underwater_models import PerceptionNet
from src.underwater_reference import SimulatorReference
from src.underwater_reference_v2 import SimulatorReferenceV2

PROTOCOL_FILE = ROOT / "research" / "stage_7_1_v2" / "protocol.json"
PILOT_FILE = ROOT / "research" / "stage_7_1_v2" / "power_pilot.json"
MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_1_v2.json"
RESULTS_DIR = ROOT / "results" / "stage_7_1_v2"
FROZEN_RUN = "results/stage_7_2/20261128_perception_v1"
STAGE_7_2_BASELINES = ROOT / FROZEN_RUN / "baselines.npz"
SOURCES = ("src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
           "src/underwater_benchmark_v2.py", "src/underwater_models.py", "src/underwater_reference.py",
           "src/underwater_reference_v2.py", "src/underwater_metrics.py", "experiments/stage_7_2.py",
           "experiments/stage_7_1_v2_train.py", "experiments/stage_7_1_v2.py", "tests/test_stage_7_1_v2.py")
TEST_SCENES = 720  # set by the power-pilot rule on a smoke seed (research/stage_7_1_v2/power_pilot.json)
TEST_SHAPES = FAMILIAR_SHAPES
RENDERER_NAMES = ("7.1", "v2")
CONDITION_NAMES = tuple(CONDITIONS)
NET_GROUPS = ("frozen_frame_only", "frozen_temporal", "v2_frame_only", "v2_temporal")
BASELINES = ("all_empty", "coordinate_prior")
REFERENCES = ("reference_frame", "reference_temporal")
LABELS = BASELINES + NET_GROUPS + REFERENCES
REGIONS = ("unseen", "deep", "visible")
METRICS = ([f"{region}_{m}" for region in REGIONS for m in REGION_METRICS]
           + ["full_iou", "unseen_object_pixels", "deep_object_pixels", "visible_object_pixels"])
TABLES = ("all_frames", "fully_hidden")

# Prespecified contrasts (first - second; error metrics, so positive = first is worse).
#   condition:   one renderer, one predictor, two conditions
#   interaction: (first - second under v2) - (first - second under 7.1), same predictor
#   world:       (first - second, v2 predictor on v2 images) - (first - second, 7.1 predictor on 7.1 images)
# "table": all_frames (every frame) or fully_hidden (frames whose object is entirely under the strip).
def _c(cid, kind, label, metric, role, first="high", second="clean", renderer=None, table="all_frames", other=None):
    spec = {"id": cid, "type": kind, "label": label, "metric": metric, "first": first, "second": second,
            "table": table, "role": role}
    if renderer:
        spec["renderer"] = renderer
    if other:
        spec["label_7_1"] = other
    return spec


UB, DB, UP = "unseen_balanced_brier", "deep_balanced_brier", "unseen_brier"
CONTRASTS = [
    # Q1: does turbidity hurt hidden-region reconstruction in the v2 simulator?
    _c("T1_unseen", "condition", "v2_temporal", UB, "primary", renderer="v2"),
    _c("T1_deep", "condition", "v2_temporal", DB, "primary", renderer="v2"),
    _c("T1_unseen_plain", "condition", "v2_temporal", UP, "co-reported (proper score)", renderer="v2"),
    _c("T1_frame_unseen", "condition", "v2_frame_only", UB, "secondary", renderer="v2"),
    _c("T1_frame_deep", "condition", "v2_frame_only", DB, "secondary", renderer="v2"),
    _c("T1_high_minus_low_unseen", "condition", "v2_temporal", UB, "secondary (noise SD held at 0.025)", first="high", second="low", renderer="v2"),
    _c("T1_high_minus_low_deep", "condition", "v2_temporal", DB, "secondary (noise SD held at 0.025)", first="high", second="low", renderer="v2"),
    _c("T1_visible", "condition", "v2_temporal", "visible_balanced_brier", "descriptive (mechanism: visible evidence)", renderer="v2"),
    _c("T2_reference_unseen_plain", "condition", "reference_temporal", UP, "ideal-observer check (proper score)", renderer="v2"),
    _c("T2_reference_frame_unseen_plain", "condition", "reference_frame", UP, "ideal-observer check (proper score)", renderer="v2"),
    _c("T2_reference_unseen", "condition", "reference_temporal", UB, "descriptive", renderer="v2"),
    _c("T2_reference_deep", "condition", "reference_temporal", DB, "descriptive", renderer="v2"),
    _c("T3_frozen_unseen", "condition", "frozen_temporal", UB, "secondary (confounded: trained on 7.1 images)", renderer="v2"),
    _c("T3_frozen_deep", "condition", "frozen_temporal", DB, "secondary (confounded: trained on 7.1 images)", renderer="v2"),
    _c("T3_frozen_unseen_plain", "condition", "frozen_temporal", UP, "secondary (confounded: trained on 7.1 images)", renderer="v2"),
    _c("T3_frozen_frame_unseen", "condition", "frozen_frame_only", UB, "secondary (confounded: trained on 7.1 images)", renderer="v2"),
    _c("T3_frozen_frame_deep", "condition", "frozen_frame_only", DB, "secondary (confounded: trained on 7.1 images)", renderer="v2"),
    # Q2: was the Stage 7.2 reversal a leakage artifact? Same fresh scenes, both renderers.
    _c("A1_replication_frozen_unseen", "condition", "frozen_temporal", UB, "artifact rule", renderer="7.1"),
    _c("A1_replication_frozen_deep", "condition", "frozen_temporal", DB, "secondary", renderer="7.1"),
    _c("A1_interaction_frozen_unseen", "interaction", "frozen_temporal", UB, "secondary (confounded by the occluder halo)"),
    _c("A1_interaction_frozen_deep", "interaction", "frozen_temporal", DB, "secondary (confounded by the occluder halo)"),
    _c("A1_interaction_reference_unseen", "interaction", "reference_temporal", UB, "artifact rule"),
    _c("A1_interaction_reference_deep", "interaction", "reference_temporal", DB, "secondary"),
    _c("A1_interaction_reference_unseen_plain", "interaction", "reference_temporal", UP, "co-reported (proper score)"),
    _c("A1_world_unseen", "world", "v2_temporal", UB, "secondary (each network in its own world)", other="frozen_temporal"),
    _c("A1_world_deep", "world", "v2_temporal", DB, "secondary (each network in its own world)", other="frozen_temporal"),
    _c("A2_replication_frozen_frame", "condition", "frozen_frame_only", UB, "secondary", renderer="7.1", table="fully_hidden"),
    _c("A2_replication_reference_frame", "condition", "reference_frame", UB, "secondary", renderer="7.1", table="fully_hidden"),
    _c("A2_v2_frozen_frame", "condition", "frozen_frame_only", UB, "secondary (hedging only: no object information)", renderer="v2", table="fully_hidden"),
    _c("A2_v2_v2_frame", "condition", "v2_frame_only", UB, "secondary (hedging only: no object information)", renderer="v2", table="fully_hidden"),
    _c("A2_v2_reference_frame", "condition", "reference_frame", UB, "secondary (hedging only: no object information)", renderer="v2", table="fully_hidden"),
    _c("A2_interaction_frozen_frame", "interaction", "frozen_frame_only", UB, "secondary (confounded by the occluder halo)", table="fully_hidden"),
    _c("A2_interaction_reference_frame", "interaction", "reference_frame", UB, "artifact rule", table="fully_hidden"),
    _c("A2_interaction_frozen_frame_plain", "interaction", "frozen_frame_only", UP, "co-reported (proper score)", table="fully_hidden"),
    _c("A2_interaction_reference_frame_plain", "interaction", "reference_frame", UP, "co-reported (proper score)", table="fully_hidden"),
]
DECISION_RULES = {
    "interval": "scene-paired percentile bootstrap 95% interval; 'above 0' means its lower end > 0, 'below 0' means its upper end < 0",
    "Q1_turbidity_hurts_in_v2": {
        "uses": ["T1_unseen", "T1_deep"],
        "supported": "both intervals above 0",
        "partially_supported": "exactly one interval above 0 and neither below 0",
        "mixed": "one interval above 0 and the other below 0",
        "contradicted": "at least one interval below 0 and none above 0",
        "null": "both intervals include 0",
        "meaning_of_null": "no detectable effect of turbidity on hidden-region reconstruction at this sample size; effects outside "
                           "the intervals are excluded. If neither interval lies below 0, the Stage 7.2 reversal does not recur, "
                           "but 'turbidity hurts' is not shown",
        "meaning_of_contradicted": "high turbidity still helps without leakage, so some mechanism other than leaked light exists",
    },
    "T2_ideal_observer": {
        "uses": ["T2_reference_unseen_plain"],
        "turbidity_costs_information": "interval above 0",
        "no_detectable_cost": "interval includes 0 (consistent with no leakage)",
        "better_when_turbid": "interval below 0: a leakage signature or a reference/renderer bug; to be investigated",
        "note": "exact Bayes cannot do better at high than at clean turbidity in expected plain Brier, because in v2 the high "
                "observation is a garbling of the clean one (occluder known, object depth independent of geometry, independent "
                "noise). The reference is approximate (noise floor 0.01, clipping ignored) and balanced Brier is not a proper "
                "score, so balanced-Brier contrasts of the reference are descriptive",
        "pilot_expectation": "on the 45 pilot scenes (smoke seed) the v2 reference's high - clean difference was 0.0000 with SD "
                             "below 0.00005: v2 images depend only on the visible occupancy, which an ideal observer still "
                             "recovers at these turbidities, so its hidden-region posterior is essentially unchanged. A value "
                             "near 0 is therefore expected; the decisive no-leak check is that the interval is not below 0. "
                             "(These outcome labels were reworded after the pilot from passes/inconclusive/fails; the "
                             "intervals they map to are unchanged.)",
    },
    "Q2_reversal_was_leakage": {
        "uses": ["A1_replication_frozen_unseen", "A1_interaction_reference_unseen", "A2_interaction_reference_frame",
                 "T1_unseen"],
        "supported": "A1_replication_frozen_unseen below 0 (the reversal replicates under 7.1 on fresh scenes), both "
                     "reference interactions above 0 (for an observer matched to each renderer, removing the leak makes high "
                     "turbidity worse relative to clean), and T1_unseen not below 0 (the matched learned system no longer "
                     "prefers turbid water)",
        "not_supported": "either reference interaction below 0, or neither above 0",
        "partially_supported": "otherwise (including T1_unseen below 0 while the reference interactions are above 0)",
        "meaning_of_not_supported": "the renderer change does not remove the turbidity advantage; leakage was not the explanation",
        "why_references": "the reference knows each renderer exactly (including the v2 occluder halo), so its interaction "
                          "isolates the leak; the frozen networks' interactions also contain their mismatch to the halo, "
                          "which appears only in turbid water, so they are secondary",
        "revision": "after the pilot and before freezing, this rule was tightened: it originally also required the two "
                    "frozen-network interactions and did not require T1_unseen; the change makes 'supported' harder to reach",
    },
    "restart_policy": "an evaluation may be restarted after a crash only if no metrics file (raw_metrics.npz, summary.json) "
                      "was written; every attempt is appended to execution.log and any restart is disclosed in the README",
    "frozen_networks": "T3 contrasts are reported with a stated confound: the frozen networks learned from 7.1 images, which "
                       "are bit-identical to v2 in clean water and differ (leaked light, no occluder halo) only when turbid, so "
                       "their train/test mismatch is largest at high turbidity. A positive T3 is therefore not by itself evidence "
                       "that turbidity hurts; a negative T3 would mean the reversal survives without leakage",
    "fully_hidden_frames": "in v2 a fully hidden frame is bit-identical to an empty-scene frame, so a frame-only predictor has no "
                           "object information there; any v2 high - clean difference on such frames is a change in hedging "
                           "(balanced Brier rewards p near 0.5). A2 is judged by the 7.1 -> v2 interaction, plain Brier co-reported",
}


# ----------------------------------------------------------------------------- protocol

def frozen_checkpoint_paths(seeds):
    return {f"frozen_{kind}_s{seed}": ROOT / FROZEN_RUN / "checkpoints" / f"{kind}_seed{seed}.pt"
            for kind in ("frame_only", "temporal") for seed in seeds}


def v2_checkpoint_paths(output, seeds):
    return {f"v2_{kind}_s{seed}": output / "training" / "checkpoints" / f"{kind}_seed{seed}.pt"
            for kind in ("frame_only", "temporal") for seed in seeds}


def protocol_settings(smoke=False):
    training = training_settings(smoke)
    seeds = training["training"]["seeds"]
    pilot = json.loads(PILOT_FILE.read_text()) if PILOT_FILE.exists() else None
    if pilot is not None and pilot["chosen_test_scenes"] != TEST_SCENES:
        raise AssertionError("TEST_SCENES must be the scene count chosen by the power pilot")
    settings = {
        "stage": "7.1-v2", "part": "evaluation: turbidity re-test in the physically ordered simulator", "version": 1,
        "smoke": smoke,
        "question": "Once light from a hidden object can no longer leak into visible pixels, does turbidity hurt "
                    "hidden-region reconstruction? And was the Stage 7.2 reversal (high turbidity better) a leakage artifact?",
        "environment": environment_description(),
        "training_protocol": {"path": "research/stage_7_1_v2/training_protocol.json",
                              "sha256": None if smoke else sha(TRAINING_PROTOCOL_FILE), "settings": training},
        "test_seed": SMOKE_SEEDS_V2["test"] if smoke else TEST_SEED_V2,
        "test_scenes": 3 if smoke else TEST_SCENES,
        "test_shapes": list(TEST_SHAPES),
        "test_design": "Stage 7.2 paired-scene design (src/underwater_benchmark.py draw_scene/build_episode): one nuisance "
                       "draw per scene rendered with square and triangle, in the three exact Stage 7.1 conditions, by both "
                       "renderers from the same latent episode; occluder width 0.10/0.25/0.40 by scene index modulo 3",
        "test_occlusion_fractions": TEST_OCCLUSION_FRACTIONS,
        "test_conditions": {name: asdict(config) for name, config in CONDITIONS.items()},
        "renderers": {"7.1": "frozen src/underwater_environment.py render_sensor (optics, then validity mask)",
                      "v2": "src/underwater_environment_v2.py render_sensor_v2 (occluder, then optics)"},
        "seeds": {"test": TEST_SEED_V2, "bootstrap": BOOTSTRAP_SEED_V2, "smoke_and_pilot": SMOKE_SEEDS_V2,
                  "training_scenes": [training["train_seed"], training["validation_seed"]], "networks": seeds,
                  "check": "test, bootstrap, smoke and pilot seeds occur in no earlier file (tests/test_stage_7_1_v2.py)"},
        "predictors": {
            "all_empty": "p = 0 everywhere",
            "coordinate_prior": "per-pixel mean occupancy over all v2 training frames (equal to Stage 7.2's; occupancy does "
                                "not depend on the renderer)",
            "frozen_frame_only, frozen_temporal": f"Stage 7.2 checkpoints from {FROZEN_RUN} (trained on 7.1 images), unchanged",
            "v2_frame_only, v2_temporal": "same architecture, recipe and seeds, trained on v2 images (part 1)",
            "reference_frame, reference_temporal": "PRIVILEGED exact-enumeration reference matched to the renderer of the "
                                                   "images: Stage 7.2 SimulatorReference for 7.1, SimulatorReferenceV2 for v2; "
                                                   "familiar catalog, 12 cardinal velocities, radiance integrated out, noise "
                                                   "floor 0.01, clipping ignored"},
        "frozen_checkpoint_sha256": {name: sha(path) for name, path in frozen_checkpoint_paths(seeds).items()},
        "regions": {"unseen": "pixels under the strip (validity mask false)",
                    "deep": f"unseen pixels more than {DEEP_MARGIN} columns from every valid column (Stage 7.2 definition)",
                    "visible": "pixels where the validity mask is true"},
        "metrics": METRICS, "threshold": THRESHOLD,
        "fully_hidden_frames": "frames with no visible object pixel and at least one object pixel under the strip "
                               "(the Stage 7.2 E1 selection)",
        "aggregation": "frames -> sequence mean over defined frames -> mean over square and triangle per scene -> network "
                       "seeds averaged per scene; scenes are the bootstrap unit",
        "bootstrap": {"replicates": 50 if smoke else 2000, "seed": BOOTSTRAP_SEED_V2},
        "contrasts": CONTRASTS,
        "decision_rules": DECISION_RULES,
        "runtime_checks": [
            "every test scene and shape: v2 clean packet bit-identical to the 7.1 clean packet",
            "every test scene, shape and condition: v2 frames bit-identical to the v2 frames of the same episode with all "
            "hidden object pixels removed (no leakage)",
            "coordinate prior bit-identical to the Stage 7.2 coordinate prior (non-smoke runs)",
            "v2 training data regenerate to the hashes recorded by part 1; part-1 code unchanged",
            "protected earlier files unchanged before and after the evaluation",
        ],
        "power_pilot": None if pilot is None else {
            "file": "research/stage_7_1_v2/power_pilot.json", "sha256": sha(PILOT_FILE),
            "seed": pilot["seed"], "scenes": pilot["scenes"], "rule": pilot["rule"], "chosen_test_scenes": pilot["chosen_test_scenes"]},
        "visualization": {"scenes": [0, 1], "shape": "square", "condition": "high", "frames": [0, 3, 6, 9, 11],
                          "model_seed": seeds[0]},
        "known_caveats": [
            "one simplified 2-D unitless optical toy; v2 neglects scattering of hidden light behind the occluder",
            "the occluder halo (dark blurred silhouette at turbidity > 0) is new relative to 7.1",
            "the validity mask is supplied",
            "two familiar shapes; the learned shape prior is close to two templates",
            "three network seeds; intervals are scene-bootstrap intervals conditional on those networks",
            "deep and fully hidden scores exist only on some scenes (wide strips)",
            "no multiplicity correction; primary contrasts are T1_unseen and T1_deep",
        ],
    }
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    if not PILOT_FILE.exists():
        raise FileNotFoundError("run the power pilot first (experiments/stage_7_1_v2_pilot.py)")
    write_json(PROTOCOL_FILE, protocol_settings())
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


def protected_files():
    """Every earlier file, hashed right before the single test evaluation.

    Excluded: living Stage-7 files (updating them must not break any --verify) and
    this study's own files.
    """
    skip = ("research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/final_verification.log",
            "research/stage_7/hypothesis_status.json",
            "research/stage_7/completion_manifest.json", "research/stage_7/STAGE_7_REPORT.md",
            "experiments/stage_7_manifest.py", "research/stage_7/protected_sha256_before_stage_7_1_v2.json",
            "research/stage_7_1_v2/", "results/stage_7_1_v2/", "experiments/stage_7_1_v2", "tests/test_stage_7_1_v2.py",
            "src/underwater_environment_v2.py", "src/underwater_benchmark_v2.py", "src/underwater_reference_v2.py")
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


# ----------------------------------------------------------------------------- evaluation

def predictor_names(seeds):
    return list(BASELINES) + [f"{group}_s{seed}" for group in NET_GROUPS for seed in seeds] + list(REFERENCES)


def load_networks(output, seeds, device):
    nets = {}
    for name, path in {**frozen_checkpoint_paths(seeds), **v2_checkpoint_paths(output, seeds)}.items():
        model = PerceptionNet(temporal="temporal" in name)
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=False)["state_dict"])
        nets[name] = model.to(device).eval()
    return nets


def build_references():
    templates = standard_templates(TEST_SHAPES)
    references = {}
    for condition, config in CONDITIONS.items():
        references[("7.1", condition)] = SimulatorReference(templates, config)
        references[("v2", condition)] = SimulatorReferenceV2(templates, config)
    return references


def sequence_metrics(prob, truth, visible, regions):
    """All METRICS for one sequence: [T, len(METRICS)]. `regions` = (unseen, deep, visible) masks."""
    rows = {}
    for prefix, region in zip(REGIONS, regions):
        for name, values in region_scores(prob, truth, region).items():
            rows[f"{prefix}_{name}"] = values
    rows["full_iou"] = thresholded_iou(prob >= THRESHOLD, truth, np.ones_like(truth))
    for prefix, region in zip(REGIONS, regions):
        rows[f"{prefix}_object_pixels"] = (truth & region).sum((1, 2))
    return np.stack([np.asarray(rows[m], dtype=np.float32) for m in METRICS], 1)


def scene_runtime_checks(episodes):
    """No leakage and exact clean-water equivalence, on the actual test data."""
    for name, (latent, packets) in episodes.items():
        for field in ("frames", "masks", "times"):
            if not np.array_equal(getattr(packets["v2"]["clean"], field), getattr(packets["7.1"]["clean"], field)):
                raise AssertionError(f"{name}: v2 clean {field} differ from 7.1")
        trimmed = visible_part_only(latent)
        for condition, config in CONDITIONS.items():
            if not np.array_equal(render_sensor_v2(trimmed, config).frames, packets["v2"][condition].frames):
                raise AssertionError(f"{name}, {condition}: v2 frames depend on hidden object pixels")


def scene_arrays(settings, index):
    """Render one test scene. Returns draw, episodes, keys [(shape, renderer, condition)], frames, masks, truths."""
    templates = standard_templates(TEST_SHAPES)
    draw, episodes = paired_scene_both_renderers(settings["test_seed"], index, templates)
    scene_runtime_checks(episodes)
    keys = list(itertools.product(range(len(TEST_SHAPES)), range(len(RENDERER_NAMES)), range(len(CONDITION_NAMES))))
    packets = [episodes[TEST_SHAPES[s]][1][RENDERER_NAMES[r]][CONDITION_NAMES[c]] for s, r, c in keys]
    frames = np.stack([p.frames for p in packets])
    masks = np.stack([p.masks for p in packets])
    truths = np.stack([episodes[TEST_SHAPES[s]][0].occupancy for s, r, c in keys])
    return draw, episodes, keys, frames, masks, truths


def scene_predictions(names, keys, frames, masks, nets, references, coordinate_prior, device):
    out = {"all_empty": np.zeros(masks.shape, dtype=np.float32),
           "coordinate_prior": np.broadcast_to(coordinate_prior.astype(np.float32), masks.shape)}
    for name in names:
        if name in nets:
            out[name] = predict(nets[name], frames, masks, device)
    out["reference_frame"] = np.zeros(masks.shape, dtype=np.float32)
    out["reference_temporal"] = np.zeros(masks.shape, dtype=np.float32)
    for k, (s, r, c) in enumerate(keys):
        result = references[(RENDERER_NAMES[r], CONDITION_NAMES[c])].run(frames[k], masks[k], {"familiar": 2})["familiar"]
        out["reference_frame"][k] = result["frame"]
        out["reference_temporal"][k] = result["temporal"]
    return out


def evaluate_scene(settings, index, names, nets, references, coordinate_prior, device):
    """Metrics [shape, renderer, condition, predictor, frame, metric] for one scene, plus what is needed downstream."""
    draw, episodes, keys, frames, masks, truths = scene_arrays(settings, index)
    predictions = scene_predictions(names, keys, frames, masks, nets, references, coordinate_prior, device)
    visible = masks[0]  # the strip does not depend on shape, renderer or condition
    if not all(np.array_equal(m, visible) for m in masks):
        raise AssertionError("validity masks differ within a scene")
    regions = (~visible, deep_unseen_region(visible), visible)
    metrics = np.full((len(TEST_SHAPES), len(RENDERER_NAMES), len(CONDITION_NAMES), len(names), STEPS, len(METRICS)),
                      np.nan, dtype=np.float32)
    for k, (s, r, c) in enumerate(keys):
        for p, name in enumerate(names):
            metrics[s, r, c, p] = sequence_metrics(predictions[name][k], truths[k], visible, regions)
    return metrics, draw, episodes, keys, frames, masks, truths, predictions


def evaluate_test(settings, nets, references, coordinate_prior, device, output, log_path):
    names = predictor_names(settings["training_protocol"]["settings"]["training"]["seeds"])
    scenes = settings["test_scenes"]
    metrics = np.full((scenes, len(TEST_SHAPES), len(RENDERER_NAMES), len(CONDITION_NAMES), len(names), STEPS,
                       len(METRICS)), np.nan, dtype=np.float32)
    occlusion, speed = np.zeros(scenes), np.zeros(scenes)
    digest, examples = hashlib.sha256(), {}
    vis = settings["visualization"]
    started = time.time()
    for scene in range(scenes):
        values, draw, episodes, keys, frames, masks, truths, predictions = evaluate_scene(
            settings, scene, names, nets, references, coordinate_prior, device)
        metrics[scene] = values
        occlusion[scene] = draw.occlusion_fraction
        speed[scene] = max(abs(draw.velocity[0]), abs(draw.velocity[1]))
        for array in (frames, masks, truths):
            digest.update(np.ascontiguousarray(array).tobytes())
        if scene in vis["scenes"]:
            s, c = TEST_SHAPES.index(vis["shape"]), CONDITION_NAMES.index(vis["condition"])
            key = f"scene{scene}"
            examples[f"{key}_clean_rgb"] = episodes[vis["shape"]][0].clean_rgb
            examples[f"{key}_truth"] = episodes[vis["shape"]][0].occupancy
            examples[f"{key}_masks"] = masks[keys.index((s, 0, c))]
            for r, renderer in enumerate(RENDERER_NAMES):
                k = keys.index((s, r, c))
                examples[f"{key}_frames_{renderer}"] = frames[k]
                for label in ("frozen_temporal", "v2_temporal"):
                    examples[f"{key}_{label}_{renderer}"] = predictions[f"{label}_s{vis['model_seed']}"][k]
                examples[f"{key}_reference_temporal_{renderer}"] = predictions["reference_temporal"][k]
        if scene % 20 == 0 or scene == scenes - 1:
            log(f"evaluated scene {scene + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    np.savez_compressed(output / "raw_metrics.npz", metrics=metrics, occlusion_fraction=occlusion, speed=speed,
                        predictors=np.array(names), metric_names=np.array(METRICS), shapes=np.array(TEST_SHAPES),
                        renderers=np.array(RENDERER_NAMES), conditions=np.array(CONDITION_NAMES))
    np.savez_compressed(output / "examples.npz", **examples)
    return digest.hexdigest()


def regenerate_test_digest(settings):
    """Re-render every test scene (re-running the runtime checks) and rebuild the data digest."""
    digest = hashlib.sha256()
    for scene in range(settings["test_scenes"]):
        _, _, _, frames, masks, truths = scene_arrays(settings, scene)
        for array in (frames, masks, truths):
            digest.update(np.ascontiguousarray(array).tobytes())
    return digest.hexdigest()


# ----------------------------------------------------------------------------- statistics

def scene_tables(raw, settings):
    """{table: [scene, renderer, condition, label, metric]} with frames -> sequence -> shapes -> seeds averaged."""
    names = list(raw["predictors"])
    metrics = raw["metrics"]
    counts = metrics[:, :, :, :, 0]  # pixel counts do not depend on the predictor: [scene, shape, renderer, condition, frame, metric]
    hidden = ((counts[..., METRICS.index("visible_object_pixels")] == 0)
              & (counts[..., METRICS.index("unseen_object_pixels")] > 0))
    seeds = settings["training_protocol"]["settings"]["training"]["seeds"]
    out = {}
    for table in TABLES:
        values = metrics if table == "all_frames" else np.where(hidden[:, :, :, :, None, :, None], metrics, np.nan)
        per_sequence = nanmean(values, axis=5)
        per_scene = nanmean(per_sequence, axis=1)  # [scene, renderer, condition, predictor, metric]
        columns = []
        for label in LABELS:
            members = [names.index(f"{label}_s{seed}") for seed in seeds] if label in NET_GROUPS else [names.index(label)]
            columns.append(nanmean(per_scene[:, :, :, members], axis=3))
        out[table] = np.stack(columns, 3)
    return out


def summary_mean(values):
    finite = np.isfinite(values)
    return {"mean": float(values[finite].mean()) if finite.any() else None, "scenes": int(finite.sum())}


def contrast_differences(spec, tables):
    values = tables[spec["table"]]
    m = METRICS.index(spec["metric"])
    a, b = CONDITION_NAMES.index(spec["first"]), CONDITION_NAMES.index(spec["second"])
    v2, old = RENDERER_NAMES.index("v2"), RENDERER_NAMES.index("7.1")

    def change(renderer, label):
        p = LABELS.index(label)
        return values[:, renderer, a, p, m] - values[:, renderer, b, p, m]

    if spec["type"] == "condition":
        return change(RENDERER_NAMES.index(spec["renderer"]), spec["label"])
    if spec["type"] == "interaction":
        return change(v2, spec["label"]) - change(old, spec["label"])
    return change(v2, spec["label"]) - change(old, spec["label_7_1"])  # world


def verdicts(contrasts):
    by_id = {entry["id"]: entry for entry in contrasts}

    def above(cid):
        return by_id[cid]["low"] is not None and by_id[cid]["low"] > 0

    def below(cid):
        return by_id[cid]["high"] is not None and by_id[cid]["high"] < 0

    up = [above("T1_unseen"), above("T1_deep")]
    down = [below("T1_unseen"), below("T1_deep")]
    if all(up):
        q1 = "supported"
    elif any(up) and any(down):
        q1 = "mixed"
    elif any(up):
        q1 = "partially_supported"
    elif any(down):
        q1 = "contradicted"
    else:
        q1 = "null"
    t2 = ("turbidity_costs_information" if above("T2_reference_unseen_plain")
          else "better_when_turbid" if below("T2_reference_unseen_plain") else "no_detectable_cost")
    interactions = ["A1_interaction_reference_unseen", "A2_interaction_reference_frame"]
    if any(below(cid) for cid in interactions) or not any(above(cid) for cid in interactions):
        q2 = "not_supported"
    elif below("A1_replication_frozen_unseen") and all(above(cid) for cid in interactions) and not below("T1_unseen"):
        q2 = "supported"
    else:
        q2 = "partially_supported"
    return {"Q1_turbidity_hurts_in_v2": q1, "T2_ideal_observer": t2, "Q2_reversal_was_leakage": q2}


def summarize(raw, settings):
    tables = scene_tables(raw, settings)
    names = list(raw["predictors"])
    seeds = settings["training_protocol"]["settings"]["training"]["seeds"]
    boot = settings["bootstrap"]
    summary = {"by_condition": {}, "by_occlusion": {}, "per_seed": {}, "contrasts": []}
    for table in TABLES:
        summary["by_condition"][table] = {
            renderer: {condition: {label: {metric: summary_mean(tables[table][:, r, c, p, m])
                                           for m, metric in enumerate(METRICS) if not metric.endswith("pixels")}
                                   for p, label in enumerate(LABELS)}
                       for c, condition in enumerate(CONDITION_NAMES)}
            for r, renderer in enumerate(RENDERER_NAMES)}
    key_metrics = (UB, DB, UP)
    for fraction in TEST_OCCLUSION_FRACTIONS:
        chosen = np.isclose(raw["occlusion_fraction"], fraction)
        summary["by_occlusion"][str(fraction)] = {
            renderer: {condition: {label: {metric: summary_mean(tables["all_frames"][chosen, r, c, p, METRICS.index(metric)])
                                           for metric in key_metrics}
                                   for p, label in enumerate(LABELS)}
                       for c, condition in enumerate(CONDITION_NAMES)}
            for r, renderer in enumerate(RENDERER_NAMES)}
    # Per-seed high - clean (familiar, all frames): does any single network seed carry the result?
    per_sequence = nanmean(raw["metrics"], axis=5)
    per_scene = nanmean(per_sequence, axis=1)  # [scene, renderer, condition, predictor, metric]
    a, b = CONDITION_NAMES.index("high"), CONDITION_NAMES.index("clean")
    for group in NET_GROUPS:
        summary["per_seed"][group] = {}
        for seed in seeds:
            p = names.index(f"{group}_s{seed}")
            summary["per_seed"][group][str(seed)] = {
                renderer: {metric: {"clean": summary_mean(per_scene[:, r, b, p, METRICS.index(metric)])["mean"],
                                    "high": summary_mean(per_scene[:, r, a, p, METRICS.index(metric)])["mean"],
                                    "high_minus_clean": summary_mean(per_scene[:, r, a, p, METRICS.index(metric)]
                                                                     - per_scene[:, r, b, p, METRICS.index(metric)])["mean"]}
                           for metric in key_metrics}
                for r, renderer in enumerate(RENDERER_NAMES)}
    for spec in CONTRASTS:
        summary["contrasts"].append({**spec, **paired_bootstrap(contrast_differences(spec, tables), boot["replicates"], boot["seed"])})
    summary["verdicts"] = verdicts(summary["contrasts"])
    summary["fully_hidden_scenes"] = int(np.isfinite(tables["fully_hidden"][:, 0, 0, LABELS.index("all_empty"),
                                                                             METRICS.index(UB)]).sum())
    return clean_json(summary)


# ----------------------------------------------------------------------------- figures and report

def make_figures(output, summary, settings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    labels = ("frozen_frame_only", "frozen_temporal", "v2_frame_only", "v2_temporal", "reference_frame", "reference_temporal")
    colors = ("#9ecae1", "#3182bd", "#fdae6b", "#e6550d", "#a1d99b", "#31a354")
    fig, axes = plt.subplots(2, 3, figsize=(16, 8), sharey="col")
    for row, renderer in enumerate(RENDERER_NAMES):
        for col, metric in enumerate((UB, DB, UP)):
            ax = axes[row, col]
            for i, label in enumerate(labels):
                values = [summary["by_condition"]["all_frames"][renderer][c][label][metric]["mean"] for c in CONDITION_NAMES]
                ax.plot(range(3), [np.nan if v is None else v for v in values], "o-", color=colors[i], label=label)
            ax.set_xticks(range(3), CONDITION_NAMES)
            ax.set_title(f"{renderer} renderer: {metric.replace('_', ' ')}")
    axes[0, 0].legend(fontsize=8)
    fig.suptitle("Stage 7.1-v2 test (familiar shapes): hidden-region error by turbidity, same scenes under both renderers")
    fig.tight_layout(rect=(0, 0, 1, .96))
    fig.savefig(output / "turbidity_by_renderer.png", dpi=130)
    plt.close(fig)
    tables = scene_tables(dict(np.load(output / "raw_metrics.npz")), settings)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    for ax, metric in zip(axes, (UB, DB)):
        rows = [(f"{label}", renderer) for label in labels for renderer in RENDERER_NAMES]
        for y, (label, renderer) in enumerate(rows):
            # Descriptive figure: every predictor x renderer, including combinations that are not prespecified contrasts.
            spec = {"type": "condition", "label": label, "renderer": renderer, "metric": metric, "first": "high",
                    "second": "clean", "table": "all_frames"}
            entry = paired_bootstrap(contrast_differences(spec, tables), settings["bootstrap"]["replicates"],
                                     settings["bootstrap"]["seed"])
            if entry["mean"] is None:
                continue
            color = colors[labels.index(label)]
            ax.errorbar(entry["mean"], y, xerr=[[entry["mean"] - entry["low"]], [entry["high"] - entry["mean"]]],
                        fmt="o" if renderer == "v2" else "s", color=color, mfc=color if renderer == "v2" else "white")
        ax.axvline(0, color="k", lw=.8)
        ax.set_yticks(range(len(rows)), [f"{label} ({renderer})" for label, renderer in rows], fontsize=8)
        ax.set_xlabel(f"high - clean, {metric.replace('_', ' ')} (positive = turbidity hurts)")
    fig.suptitle("High minus clean turbidity, scene-paired 95% intervals (filled: v2 renderer; open: 7.1 renderer)")
    fig.tight_layout(rect=(0, 0, 1, .95))
    fig.savefig(output / "high_minus_clean.png", dpi=130)
    plt.close(fig)
    make_examples(output, settings)


def make_examples(output, settings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    vis = settings["visualization"]
    data = np.load(output / "examples.npz")
    for scene in vis["scenes"]:
        key = f"scene{scene}"
        rows = [("clean truth (evaluator only)", lambda t: data[f"{key}_clean_rgb"][t]),
                ("7.1 evidence, high", lambda t: data[f"{key}_frames_7.1"][t]),
                ("v2 evidence, high", lambda t: data[f"{key}_frames_v2"][t]),
                ("|7.1 - v2| x5 (leak + halo)", lambda t: np.clip(5 * np.abs(data[f"{key}_frames_7.1"][t] - data[f"{key}_frames_v2"][t]), 0, 1)),
                ("validity mask", lambda t: data[f"{key}_masks"][t]),
                ("frozen temporal p, 7.1", lambda t: data[f"{key}_frozen_temporal_7.1"][t]),
                ("frozen temporal p, v2", lambda t: data[f"{key}_frozen_temporal_v2"][t]),
                ("v2 temporal p, v2", lambda t: data[f"{key}_v2_temporal_v2"][t]),
                ("reference temporal p, v2", lambda t: data[f"{key}_reference_temporal_v2"][t])]
        fig, axes = plt.subplots(len(rows), len(vis["frames"]), figsize=(2.2 * len(vis["frames"]), 2.0 * len(rows)))
        for r, (title, getter) in enumerate(rows):
            for c, t in enumerate(vis["frames"]):
                image, ax = getter(t), axes[r, c]
                if image.ndim == 3:
                    ax.imshow(np.clip(image, 0, 1))
                else:
                    ax.imshow(image, cmap="gray" if "mask" in title else "viridis", vmin=0, vmax=1)
                ax.set_xticks([])
                ax.set_yticks([])
                if r == 0:
                    ax.set_title(f"frame {t}", fontsize=9)
                if c == 0:
                    ax.set_ylabel(title, fontsize=7)
        fig.suptitle(f"Test scene {scene}, {vis['shape']}, {vis['condition']} turbidity, seed {vis['model_seed']} (fixed selection)", fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, .975))
        fig.savefig(output / f"example_{key}.png", dpi=110)
        plt.close(fig)


def write_report(output, summary, settings, info):
    lines = ["# Stage 7.1-v2 executed report — turbidity re-test with a physically ordered occluder", "",
             "Generated from `raw_metrics.npz` by the runner. Interpretation: `research/stage_7_1_v2/README.md`.",
             f"Test: {settings['test_scenes']} paired scenes × 2 familiar shapes × 3 conditions × 2 renderers, seed "
             f"{settings['test_seed']}. Network rows average seeds {settings['training_protocol']['settings']['training']['seeds']}. "
             "Reference rows are privileged and matched to the renderer.", "",
             "## Verdicts (frozen decision rules, applied mechanically)", ""]
    for key, value in summary["verdicts"].items():
        lines.append(f"- **{key}**: {value}")
    lines += ["", "## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)", "",
              "| id | role | type | predictor | renderer | metric | table | first − second | result | scenes |",
              "|---|---|---|---|---|---|---|---|---|---:|"]
    for e in summary["contrasts"]:
        predictor = e["label"] if e["type"] != "world" else f"{e['label']} (v2) vs {e['label_7_1']} (7.1)"
        lines.append(f"| {e['id']} | {e['role']} | {e['type']} | {predictor} | {e.get('renderer', 'both')} | {e['metric']} | "
                     f"{e['table']} | {e['first']} − {e['second']} | {interval(e)} | {e['scenes']} |")
    columns = (UP, UB, "unseen_recall", DB, "deep_recall", "visible_balanced_brier")
    for table in TABLES:
        lines += ["", f"## Means by renderer and condition ({table.replace('_', ' ')})", "",
                  "| renderer | condition | predictor | " + " | ".join(columns) + " |", "|---|---|---|" + "---:|" * len(columns)]
        for renderer in RENDERER_NAMES:
            for condition in CONDITION_NAMES:
                for label in LABELS:
                    row = summary["by_condition"][table][renderer][condition][label]
                    lines.append(f"| {renderer} | {condition} | {label} | " + " | ".join(fmt(row[m]["mean"]) for m in columns) + " |")
    lines += ["", "## Per network seed: high − clean, unseen balanced Brier (all frames)", "",
              "| network | seed | 7.1 renderer | v2 renderer |", "|---|---|---:|---:|"]
    for group, seeds in summary["per_seed"].items():
        for seed, entry in seeds.items():
            lines.append(f"| {group} | {seed} | {fmt(entry['7.1'][UB]['high_minus_clean'])} | {fmt(entry['v2'][UB]['high_minus_clean'])} |")
    protected = info["protected"]
    status = (f"PROTECTED FILES CHANGED: {protected['error']}" if "error" in protected
              else f"Protected files verified unchanged: {protected['verified_files']}.")
    lines += ["", f"Scenes with at least one fully hidden frame: {summary['fully_hidden_scenes']}.",
              f"Device: {info['device']}. {status}", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run and verify

def check_training(output, settings):
    training_dir = output / "training"
    used = json.loads((training_dir / "training_protocol_used.json").read_text())
    if used != settings["training_protocol"]["settings"]:
        raise AssertionError("the networks in this run folder were not trained under this training protocol")
    for path in v2_checkpoint_paths(output, used["training"]["seeds"]).values():
        if not path.exists():
            raise FileNotFoundError(f"missing v2 checkpoint {path}")


def run(output, smoke):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_1_v2") from None
    if (output / "raw_metrics.npz").exists() or (output / "summary.json").exists():
        raise FileExistsError("this run folder was already evaluated; the test set is evaluated once")
    if (output / "protocol_used.json").exists():  # restart policy: allowed only before any metrics file exists
        log("RESTART: an earlier evaluation attempt ended before writing any metrics file", output / "execution.log")
    settings = protocol_settings(smoke)
    if not smoke:
        if not PROTOCOL_FILE.exists() or json.loads(PROTOCOL_FILE.read_text()) != settings:
            raise AssertionError("settings differ from the frozen protocol (or it is missing)")
        if not MANIFEST.exists():
            raise FileNotFoundError("take the protected-file snapshot first (--snapshot-protected)")
    if MANIFEST.exists():
        check_protected()
    check_training(output, settings)
    training_check = verify_training(output)  # unchanged training code, exact data regeneration, selection replay
    write_json(output / "training_check.json", training_check)
    log_path = output / "execution.log"
    device = pick_device()
    seeds = settings["training_protocol"]["settings"]["training"]["seeds"]
    write_json(output / "protocol_used.json", settings)
    write_json(output / "environment.json", {
        "python": platform.python_version(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": None if smoke else sha(PROTOCOL_FILE),
        "source_sha256": {name: sha(ROOT / name) for name in SOURCES},
        "checkpoint_sha256": {str(path.relative_to(ROOT)): sha(path) for path in
                              {**frozen_checkpoint_paths(seeds), **v2_checkpoint_paths(output, seeds)}.values()}})
    log(f"Stage 7.1-v2 evaluation -> {output} (smoke={smoke}, device={device})", log_path)
    train_data, _, hashes = datasets(settings["training_protocol"]["settings"])
    if hashes != json.loads((output / "training" / "dataset_sha256.json").read_text()):
        raise AssertionError("v2 training data differ from those used in part 1")
    coordinate_prior = train_data["occupancy"].mean((0, 1))
    del train_data
    if not smoke and not np.array_equal(coordinate_prior, np.load(STAGE_7_2_BASELINES)["coordinate_prior"]):
        raise AssertionError("coordinate prior differs from Stage 7.2's")
    np.savez_compressed(output / "baselines.npz", coordinate_prior=coordinate_prior)
    nets = load_networks(output, seeds, device)
    log("building privileged references (7.1 and v2, three conditions)", log_path)
    references = build_references()
    log("evaluating the test scenes once", log_path)
    test_digest = evaluate_test(settings, nets, references, coordinate_prior, device, output, log_path)
    write_json(output / "dataset_sha256.json", {**hashes, "test": test_digest})
    finish(output)


def finish(output):
    """Write-up from the saved test metrics: summary, verdicts, figures, report, artifact manifest.

    `run` calls this right after the single evaluation. It can also be run on its own
    (--finish) if the write-up crashed after the metrics were saved: it reads only saved
    files and never touches test data or models.
    """
    output = output.resolve()
    for name in ("protocol_used.json", "environment.json", "training_check.json", "raw_metrics.npz", "examples.npz",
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
    except AssertionError as error:  # recorded rather than raised, so the write-up completes; --verify then fails
        protected = {"verified_files": 0, "error": str(error)}
    info = {"device": json.loads((output / "environment.json").read_text())["device"], "protected": protected,
            "training_check": json.loads((output / "training_check.json").read_text()), "verdicts": summary["verdicts"]}
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", info)
    write_json(output / "artifact_sha256.json", {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*"))
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log", "training.log")})
    log(f"done: {summary['verdicts']}", output / "execution.log")


def verify(output, replay_scenes=2):
    """Read-only: hashes, protocol, training, full test-data regeneration, summary rebuild, replay."""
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
    training_check = verify_training(output)
    raw = dict(np.load(output / "raw_metrics.npz"))
    if summarize(raw, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    hashes = json.loads((output / "dataset_sha256.json").read_text())
    if regenerate_test_digest(settings) != hashes["test"]:
        raise AssertionError("test data do not regenerate exactly")
    device = pick_device()
    seeds = settings["training_protocol"]["settings"]["training"]["seeds"]
    names = list(raw["predictors"])
    nets = load_networks(output, seeds, device)
    references = build_references()
    coordinate_prior = np.load(output / "baselines.npz")["coordinate_prior"]
    largest = 0.
    for scene in range(min(replay_scenes, settings["test_scenes"])):
        values = evaluate_scene(settings, scene, names, nets, references, coordinate_prior, device)[0]
        saved = raw["metrics"][scene]
        if not np.array_equal(np.isnan(values), np.isnan(saved)):
            raise AssertionError("replay changes which metrics are defined")
        largest = max(largest, float(np.nanmax(np.abs(values - saved))))
    if largest > 1e-4:
        raise AssertionError(f"replay differs: max metric difference {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True, "test_data_regenerated": True,
              "runtime_checks_rerun_on_all_test_scenes": True, "replay_scenes": replay_scenes,
              "replay_max_metric_difference": largest, "training": training_check,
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
    mode.add_argument("--finish", type=Path, help="complete the write-up of an evaluated run (no re-evaluation)")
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
