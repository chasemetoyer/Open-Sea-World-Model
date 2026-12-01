"""Stage 7.4/7.6-v2, part 2: do the Stage 7.4 and 7.6 turbidity conclusions survive the v2 occluder?

Usage, from the repository root. Part 1 (experiments/stage_7_4_7_6_v2_train.py) first
trains the v2 Stage 7.4 models into <run>/training.
  .venv/bin/python experiments/stage_7_4_7_6_v2.py --write-protocol
  .venv/bin/python experiments/stage_7_4_7_6_v2.py --snapshot-protected
  .venv/bin/python experiments/stage_7_4_7_6_v2.py --output results/stage_7_4_7_6_v2/<run>
  .venv/bin/python experiments/stage_7_4_7_6_v2.py --smoke --output results/stage_7_4_7_6_v2/<smoke run>
  .venv/bin/python experiments/stage_7_4_7_6_v2.py --verify results/stage_7_4_7_6_v2/<run>
  .venv/bin/python experiments/stage_7_4_7_6_v2.py --finish results/stage_7_4_7_6_v2/<run>   (only if the
      write-up crashed after the metrics were saved; it re-reads saved metrics and never re-evaluates)

Two parts, one run, fresh seeds. Every scene is rendered from one latent episode by the
frozen Stage 7.1 renderer and by the Stage 7.1-v2 renderer, in the three exact 7.1
conditions.
- Forecasting (re-tests Stage 7.4 H4, "turbidity again did not degrade predictions"):
  the Stage 7.4 design on familiar shapes. Frozen Stage 7.4 models, the same models
  retrained on v2 images (part 1) and the privileged trajectory reference matched to
  each renderer.
- Discovery (re-tests Stage 7.6, "turbidity again slightly helps"): the Stage 7.6
  families (familiar, frozen polygons, size, geometry, motion, combined). Frozen Stage
  7.2 perception networks, the Stage 7.1-v2 retrained ones, frozen and v2 Stage 7.4
  temporal forecasters and the privileged family oracle matched to each renderer.
The runner writes raw metrics, prespecified scene-paired bootstrap contrasts and the
verdicts obtained by applying the frozen decision rules mechanically.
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
from experiments.stage_7_2 import clean_json, fmt, interval, log, nanmean, pick_device, predict, sha, write_json
from experiments.stage_7_4 import bernoulli_log_lik, build_model, marginal_scores
from experiments.stage_7_4_7_6_v2_train import (
    MODEL_KINDS, TRAINING_PROTOCOL_FILE, datasets, training_settings, verify_training,
)
from src.underwater_benchmark import (
    CARDINAL_VELOCITIES, DIAGONAL_VELOCITIES, FAMILIAR_SHAPES, STEPS, TEST_OCCLUSION_FRACTIONS, array_sha256,
    frozen_polygon_family, standard_templates,
)
from src.underwater_benchmark_v2 import paired_scene_both_renderers
from src.underwater_discovery import EXPLORATORY_FAMILIES, family_template
from src.underwater_environment import CONDITIONS
from src.underwater_environment_v2 import environment_description, render_sensor_v2, visible_part_only
from src.underwater_forecast import HORIZONS, PREFIXES, trajectory_set_metrics
from src.underwater_generative import place_templates
from src.underwater_metrics import DEEP_MARGIN, THRESHOLD, deep_unseen_region, paired_bootstrap, region_scores
from src.underwater_models import PerceptionNet
from src.underwater_retest_v2 import (
    BOOTSTRAP_SEEDS_RETEST, DISCOVERY_FAMILIES, SAMPLING_SEED_RETEST, SHIFTED_FAMILIES, SMOKE_SEEDS_RETEST,
    TEST_SEEDS_RETEST, choice_from_uniforms, discovery_families, reference_for, sample_cvae_with_noise,
    shifted_scene_both_renderers,
)

PROTOCOL_FILE = ROOT / "research" / "stage_7_4_7_6_v2" / "protocol.json"
PILOT_FILE = ROOT / "research" / "stage_7_4_7_6_v2" / "power_pilot.json"
MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_4_7_6_v2.json"
RESULTS_DIR = ROOT / "results" / "stage_7_4_7_6_v2"
RUNS = {"7.2": "results/stage_7_2/20261128_perception_v1", "7.4": "results/stage_7_4/20261128_prediction_v1",
        "7.1-v2": "results/stage_7_1_v2/20261129_turbidity_v1"}
STAGE_7_1_V2_TRAINING_PROTOCOL = ("research/stage_7_1_v2/training_protocol.json",
                                  "69ecf52848e27b74a3f4255b71f295b8e8b2df6e9fd0d9d7525e1df00503f3dc")
PERCEPTION_SEEDS = (72011, 72012, 72013)  # Stage 7.2 seeds, also used by the Stage 7.1-v2 retraining
SOURCES = ("src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
           "src/underwater_benchmark_v2.py", "src/underwater_models.py", "src/underwater_reference.py",
           "src/underwater_reference_v2.py", "src/underwater_metrics.py", "src/underwater_generative.py",
           "src/underwater_forecast.py", "src/underwater_discovery.py", "src/underwater_retest_v2.py",
           "experiments/stage_7_2.py", "experiments/stage_7_3.py", "experiments/stage_7_4.py",
           "experiments/stage_7_4_7_6_v2_train.py", "experiments/stage_7_4_7_6_v2.py", "experiments/stage_7_4_7_6_v2_pilot.py",
           "tests/test_stage_7_4_7_6_v2.py")
# Pinned by protocol.json: any edit to these after the freeze makes the runner refuse to run.
ANALYSIS_CODE = ("src/underwater_retest_v2.py", "experiments/stage_7_4_7_6_v2_train.py", "experiments/stage_7_4_7_6_v2.py",
                 "experiments/stage_7_4_7_6_v2_pilot.py")
# Set by the power-pilot rule on dedicated smoke seeds (research/stage_7_4_7_6_v2/power_pilot.json).
TEST_SCENES = {"forecasting": 150, "discovery": 264}
SMOKE_SCENES = {"forecasting": 2, "discovery": 1}
RENDERER_NAMES = ("7.1", "v2")
CONDITION_NAMES = tuple(CONDITIONS)
SAMPLES = 32                       # Stage 7.4 samples_per_forecast
DISCOVERY_PREFIXES = (4, 8)        # Stage 7.6 FORECAST_PREFIXES
# Original point estimates being re-tested (high - clean; descriptive comparators only).
ORIGINAL_ESTIMATES = {
    "F1_forecaster_brier": {"value": -0.000660308258455997, "source": "Stage 7.4 H4_forecaster_turbidity (summary.json)"},
    "F1_cvae_energy": {"value": -0.0014584875906196722, "source": "Stage 7.4 H4_cvae_turbidity (summary.json)"},
    "D1_polygons_unseen": {"value": -0.01718204505639022,
                           "source": "Stage 7.6 confirmatory raw values: frozen 7.2 temporal network, polygons, mean over "
                                     "scenes of shape-averaged high - clean temporal_unseen_balanced_brier (63 scenes)"},
    "D1_polygons_deep": {"value": -0.0314815345923776,
                         "source": "as above, temporal_deep_balanced_brier (36 scenes)"},
}

# ----------------------------------------------------------------------------- predictor and metric names

FORECASTER_GROUPS = ("frozen_frame_only_forecaster", "frozen_temporal_forecaster", "v2_frame_only_forecaster",
                     "v2_temporal_forecaster")
CVAE_GROUPS = ("frozen_trajectory_cvae", "v2_trajectory_cvae")
F_MARGINAL_LABELS = FORECASTER_GROUPS + CVAE_GROUPS + ("reference",)
F_JOINT_LABELS = CVAE_GROUPS + ("reference",)
F_NLL_LABELS = FORECASTER_GROUPS
F_MARGINAL_METRICS = ("future_brier", "future_balanced_brier", "future_iou")
F_JOINT_METRICS = ("energy_score", "nearest_error", "best_mean_iou", "coverage_all_iou90", "consistent_rate", "valid_rate")
F_TABLE_METRICS = F_MARGINAL_METRICS + F_JOINT_METRICS + ("future_nll",)
PERCEPTION_GROUPS = ("frozen_frame_only", "frozen_temporal", "v2_frame_only", "v2_temporal")
D_FORECAST_GROUPS = ("frozen_temporal_forecaster", "v2_temporal_forecaster")
D_RECON_LABELS = PERCEPTION_GROUPS + ("family_oracle",)
D_FORECAST_LABELS = D_FORECAST_GROUPS + ("family_oracle",)
D_RECON_METRICS = ("unseen_brier", "unseen_balanced_brier", "unseen_iou", "unseen_recall", "deep_brier",
                   "deep_balanced_brier", "visible_balanced_brier")
D_TABLE_METRICS = D_RECON_METRICS + tuple(f"forecast_{m}" for m in F_MARGINAL_METRICS)
D_TABLE_LABELS = D_RECON_LABELS + D_FORECAST_GROUPS
D_TABLE_FAMILIES = DISCOVERY_FAMILIES + ("shifted_pooled",)
LOWER_IS_BETTER = {m: not (m.endswith("iou") or m.endswith("recall") or m.startswith("coverage")
                           or m in ("consistent_rate", "valid_rate", "best_mean_iou"))
                   for m in F_TABLE_METRICS + D_TABLE_METRICS}


def model_seeds(training):
    """Seeds of every learned predictor group, from the training settings (Stage 7.4 seeds)."""
    seeds = {f"{origin}_{kind}": training[kind]["seeds"] for origin in ("frozen", "v2") for kind in MODEL_KINDS}
    smoke = training["smoke"]
    seeds.update({f"{origin}_{kind}": list(PERCEPTION_SEEDS[:1] if smoke else PERCEPTION_SEEDS)
                  for origin in ("frozen", "v2") for kind in ("frame_only", "temporal")})
    return seeds


# ----------------------------------------------------------------------------- prespecified contrasts

def _c(cid, part, kind, label, metric, role, first="high", second="clean", renderer=None, family=None, other=None):
    """first - second; error metrics, so positive = first (high turbidity) is worse unless the metric is higher-is-better.

    kind: condition (one renderer); interaction ((first - second) v2 - (first - second) 7.1, same predictor);
    world ((first - second) of `label` on v2 images - (first - second) of `other` on 7.1 images).
    """
    spec = {"id": cid, "part": part, "type": kind, "label": label, "metric": metric, "first": first, "second": second,
            "role": role, "lower_is_better": LOWER_IS_BETTER[metric]}
    if renderer:
        spec["renderer"] = renderer
    if family:
        spec["family"] = family
    if other:
        spec["label_7_1"] = other
    return spec


FB, FE, FN = "future_brier", "energy_score", "future_nll"
UB, DB, UP = "unseen_balanced_brier", "deep_balanced_brier", "unseen_brier"
CONTRASTS = [
    # ---- Forecasting (Stage 7.4 H4 re-test): familiar shapes, prefixes and horizons pooled
    _c("F1_forecaster_brier", "forecasting", "condition", "v2_temporal_forecaster", FB, "primary", renderer="v2"),
    _c("F1_cvae_energy", "forecasting", "condition", "v2_trajectory_cvae", FE, "primary", renderer="v2"),
    _c("F1_forecaster_nll", "forecasting", "condition", "v2_temporal_forecaster", FN, "co-reported (strictly proper score)", renderer="v2"),
    _c("F1_forecaster_balanced", "forecasting", "condition", "v2_temporal_forecaster", "future_balanced_brier", "secondary", renderer="v2"),
    _c("F1_forecaster_iou", "forecasting", "condition", "v2_temporal_forecaster", "future_iou", "secondary (higher is better)", renderer="v2"),
    _c("F1_cvae_coverage", "forecasting", "condition", "v2_trajectory_cvae", "coverage_all_iou90", "secondary (higher is better)", renderer="v2"),
    _c("F1_cvae_brier", "forecasting", "condition", "v2_trajectory_cvae", FB, "secondary (marginal = mean decoder probability over the K samples, as Stage 7.4)", renderer="v2"),
    _c("F1_frame_brier", "forecasting", "condition", "v2_frame_only_forecaster", FB, "secondary", renderer="v2"),
    _c("F1_forecaster_high_minus_low", "forecasting", "condition", "v2_temporal_forecaster", FB, "secondary (noise SD held at 0.025)", first="high", second="low", renderer="v2"),
    _c("F1_cvae_high_minus_low", "forecasting", "condition", "v2_trajectory_cvae", FE, "secondary (noise SD held at 0.025)", first="high", second="low", renderer="v2"),
    _c("F2_reference_brier", "forecasting", "condition", "reference", FB, "ideal-observer check (proper score)", renderer="v2"),
    _c("F2_reference_energy", "forecasting", "condition", "reference", FE, "descriptive", renderer="v2"),
    _c("F3_frozen_forecaster_brier", "forecasting", "condition", "frozen_temporal_forecaster", FB, "secondary (confounded: trained on 7.1 images)", renderer="v2"),
    _c("F3_frozen_cvae_energy", "forecasting", "condition", "frozen_trajectory_cvae", FE, "secondary (confounded: trained on 7.1 images)", renderer="v2"),
    _c("FA_replication_forecaster_brier", "forecasting", "condition", "frozen_temporal_forecaster", FB, "artifact rule", renderer="7.1"),
    _c("FA_replication_cvae_energy", "forecasting", "condition", "frozen_trajectory_cvae", FE, "secondary", renderer="7.1"),
    _c("FA_interaction_reference_brier", "forecasting", "interaction", "reference", FB, "artifact rule"),
    _c("FA_interaction_reference_energy", "forecasting", "interaction", "reference", FE, "secondary"),
    _c("FA_interaction_frozen_forecaster_brier", "forecasting", "interaction", "frozen_temporal_forecaster", FB, "secondary (confounded by the occluder halo)"),
    _c("FA_world_forecaster_brier", "forecasting", "world", "v2_temporal_forecaster", FB, "secondary (each model in its own world)", other="frozen_temporal_forecaster"),
    _c("FA_world_cvae_energy", "forecasting", "world", "v2_trajectory_cvae", FE, "secondary (each model in its own world)", other="frozen_trajectory_cvae"),
    # ---- Discovery (Stage 7.6 re-test): hidden-region reconstruction of unfamiliar objects
    _c("D1_polygons_unseen", "discovery", "condition", "v2_temporal", UB, "primary", renderer="v2", family="polygons"),
    _c("D1_polygons_deep", "discovery", "condition", "v2_temporal", DB, "primary", renderer="v2", family="polygons"),
    _c("D1_polygons_unseen_plain", "discovery", "condition", "v2_temporal", UP, "co-reported (proper score)", renderer="v2", family="polygons"),
    *[_c(f"D1_{family}_unseen", "discovery", "condition", "v2_temporal", UB, "secondary", renderer="v2", family=family)
      for family in ("familiar",) + SHIFTED_FAMILIES[1:]],
    _c("D1_shifted_pooled_unseen", "discovery", "condition", "v2_temporal", UB, "secondary (mean over the six unfamiliar families)", renderer="v2", family="shifted_pooled"),
    _c("D1_frame_polygons_unseen", "discovery", "condition", "v2_frame_only", UB, "secondary", renderer="v2", family="polygons"),
    _c("D1_forecaster_polygons", "discovery", "condition", "v2_temporal_forecaster", "forecast_future_balanced_brier", "secondary (Stage 7.6 forecasting metric)", renderer="v2", family="polygons"),
    _c("D1_forecaster_motion", "discovery", "condition", "v2_temporal_forecaster", "forecast_future_balanced_brier", "secondary (unfamiliar motion)", renderer="v2", family="motion"),
    _c("D1_forecaster_polygons_plain", "discovery", "condition", "v2_temporal_forecaster", "forecast_future_brier", "co-reported (proper score)", renderer="v2", family="polygons"),
    _c("D1_polygons_visible", "discovery", "condition", "v2_temporal", "visible_balanced_brier", "descriptive (mechanism: visible evidence)", renderer="v2", family="polygons"),
    _c("D2_oracle_polygons_unseen_plain", "discovery", "condition", "family_oracle", UP, "ideal-observer check (proper score)", renderer="v2", family="polygons"),
    _c("D2_oracle_polygons_unseen", "discovery", "condition", "family_oracle", UB, "descriptive", renderer="v2", family="polygons"),
    _c("D3_frozen_polygons_unseen", "discovery", "condition", "frozen_temporal", UB, "secondary (confounded: trained on 7.1 images)", renderer="v2", family="polygons"),
    _c("DA_replication_frozen_polygons_unseen", "discovery", "condition", "frozen_temporal", UB, "artifact rule", renderer="7.1", family="polygons"),
    _c("DA_replication_frozen_shifted_pooled", "discovery", "condition", "frozen_temporal", UB, "secondary", renderer="7.1", family="shifted_pooled"),
    _c("DA_interaction_oracle_polygons_unseen", "discovery", "interaction", "family_oracle", UB, "artifact rule", family="polygons"),
    _c("DA_interaction_oracle_polygons_unseen_plain", "discovery", "interaction", "family_oracle", UP, "co-reported (proper score)", family="polygons"),
    _c("DA_interaction_frozen_polygons_unseen", "discovery", "interaction", "frozen_temporal", UB, "secondary (confounded by the occluder halo)", family="polygons"),
    _c("DA_world_polygons_unseen", "discovery", "world", "v2_temporal", UB, "secondary (each network in its own world)", family="polygons", other="frozen_temporal"),
]
DECISION_RULES = {
    "interval": "scene-paired percentile bootstrap 95% interval; 'above 0' means its lower end > 0, 'below 0' means its "
                "upper end < 0. Every primary and artifact-rule metric is an error (lower is better), so above 0 = high "
                "turbidity is worse; for the secondary IoU and coverage contrasts (lower_is_better false) positive = better",
    "R_F1_turbidity_degrades_forecasts_in_v2": {
        "uses": ["F1_forecaster_brier", "F1_cvae_energy"],
        "supported": "both intervals above 0", "partially_supported": "exactly one interval above 0 and neither below 0",
        "mixed": "one interval above 0 and the other below 0",
        "contradicted": "at least one interval below 0 and none above 0", "null": "both intervals include 0",
    },
    "R_FA_stage_7_4_result_was_leakage": {
        "uses": ["FA_replication_forecaster_brier", "FA_interaction_reference_brier", "F1_forecaster_brier"],
        "supported": "FA_replication_forecaster_brier below 0 (the 7.4 improvement replicates under 7.1 on fresh scenes), "
                     "FA_interaction_reference_brier above 0 (for the observer matched to each renderer, removing the leak "
                     "makes high turbidity worse relative to clean) and F1_forecaster_brier not below 0",
        "not_supported": "FA_interaction_reference_brier not above 0",
        "partially_supported": "otherwise",
    },
    "stage_7_4_claim": {
        "claim": "Stage 7.4 README: 'Turbidity again does not degrade forecasts (-0.0007 Brier, high vs clean)'; H4 unsupported",
        "mapping_from_R_F1": {"supported": "overturned (turbidity degrades forecasts once leakage is removed)",
                              "partially_supported": "partially overturned",
                              "null": "upheld only as 'no detectable degradation at this sample size'",
                              "contradicted": "upheld (turbidity still improves forecasts without leakage)",
                              "mixed": "mixed"},
    },
    "R_D1_turbidity_hurts_unfamiliar_reconstruction_in_v2": {
        "uses": ["D1_polygons_unseen", "D1_polygons_deep"],
        "supported": "both intervals above 0", "partially_supported": "exactly one interval above 0 and neither below 0",
        "mixed": "one interval above 0 and the other below 0",
        "contradicted": "at least one interval below 0 and none above 0", "null": "both intervals include 0",
    },
    "R_DA_stage_7_6_benefit_was_leakage": {
        "uses": ["DA_replication_frozen_polygons_unseen", "DA_interaction_oracle_polygons_unseen", "D1_polygons_unseen"],
        "supported": "DA_replication_frozen_polygons_unseen below 0 (the 7.6 benefit replicates under 7.1 on fresh scenes), "
                     "DA_interaction_oracle_polygons_unseen above 0 and D1_polygons_unseen not below 0",
        "not_supported": "DA_interaction_oracle_polygons_unseen not above 0",
        "partially_supported": "otherwise",
    },
    "stage_7_6_claim": {
        "claim": "Stage 7.6 README limitations: 'Turbidity again slightly helps (leakage)'",
        "mapping_from_R_D1": {"contradicted": "upheld (turbidity still helps unfamiliar-object reconstruction without leakage)",
                              "null": "not upheld (no detectable benefit, or cost, without leakage)",
                              "supported": "reversed (turbidity hurts once leakage is removed)",
                              "partially_supported": "partially reversed", "mixed": "mixed"},
    },
    "ideal_observer_checks": {
        "uses": ["F2_reference_brier", "D2_oracle_polygons_unseen_plain"],
        "turbidity_costs_information": "interval above 0", "no_detectable_cost": "interval includes 0",
        "better_when_turbid": "interval below 0: a leakage signature or a reference/renderer bug; to be investigated",
        "note": "in v2 the high-turbidity observation is a garbling of the clean one, so exact Bayes cannot do better in "
                "expected plain Brier; the references are approximate (noise floor 0.01, clipping ignored)",
    },
    "excludes_original_estimate": "descriptive, for each primary contrast: whether the v2 interval excludes the original "
                                  "Stage 7.4 / 7.6 point estimate (ORIGINAL_ESTIMATES), so a null verdict can be read as "
                                  "'the original improvement is gone' (excluded) or 'not resolved' (not excluded)",
    "frozen_models": "F3/D3 contrasts carry a stated confound: the frozen models learned from 7.1 images, bit-identical to v2 "
                     "in clean water and different (leaked light, no occluder halo) only when turbid. A positive F3/D3 is "
                     "therefore not evidence that turbidity hurts; a negative one would mean the improvement survives",
    "restart_policy": "an evaluation may be restarted after a crash only if no metrics file (raw_forecasting.npz, "
                      "raw_discovery.npz, summary.json) was written; every attempt is appended to execution.log and any "
                      "restart is disclosed in the README",
}


# ----------------------------------------------------------------------------- protocol

def checkpoint_paths(output, training):
    """Every learned predictor instance -> checkpoint path."""
    seeds = model_seeds(training)
    paths = {}
    for kind in MODEL_KINDS:
        for seed in seeds[f"frozen_{kind}"]:
            paths[f"frozen_{kind}_s{seed}"] = ROOT / RUNS["7.4"] / "checkpoints" / f"{kind}_seed{seed}.pt"
            paths[f"v2_{kind}_s{seed}"] = output / "training" / "checkpoints" / f"{kind}_seed{seed}.pt"
    for kind in ("frame_only", "temporal"):
        for seed in seeds[f"frozen_{kind}"]:
            paths[f"frozen_{kind}_s{seed}"] = ROOT / RUNS["7.2"] / "checkpoints" / f"{kind}_seed{seed}.pt"
            paths[f"v2_{kind}_s{seed}"] = ROOT / RUNS["7.1-v2"] / "training" / "checkpoints" / f"{kind}_seed{seed}.pt"
    return paths


def protocol_settings(smoke=False, pilot=False):
    """The full evaluation settings. `pilot` gives the power-pilot variant (smoke seeds, full models)."""
    training = training_settings(smoke)
    pilot_record = json.loads(PILOT_FILE.read_text()) if PILOT_FILE.exists() else None
    if not smoke and not pilot:
        if pilot_record is None or None in TEST_SCENES.values():
            raise AssertionError("run the power pilot and set TEST_SCENES first")
        if pilot_record["chosen_test_scenes"] != TEST_SCENES:
            raise AssertionError("TEST_SCENES must be the scene counts chosen by the power pilot")
    if smoke:
        seeds = {"forecasting": SMOKE_SEEDS_RETEST["test_forecasting"], "discovery": SMOKE_SEEDS_RETEST["test_discovery"]}
        scenes = dict(SMOKE_SCENES)
    elif pilot:
        seeds = {"forecasting": SMOKE_SEEDS_RETEST["pilot_forecasting"], "discovery": SMOKE_SEEDS_RETEST["pilot_discovery"]}
        scenes = {"forecasting": None, "discovery": None}
    else:
        seeds, scenes = dict(TEST_SEEDS_RETEST), dict(TEST_SCENES)
    sampling_seed = SMOKE_SEEDS_RETEST["sampling"] if (smoke or pilot) else SAMPLING_SEED_RETEST
    # Checkpoints that exist before this study's training: frozen 7.2/7.4 models and the Stage 7.1-v2 perception networks.
    reused_paths = {name: path for name, path in checkpoint_paths(RESULTS_DIR / "<run>", training).items()
                    if not (name.startswith("v2_") and ("forecaster" in name or "cvae" in name))}
    settings = {
        "stage": "7.4/7.6-v2", "part": "evaluation: turbidity re-test of Stage 7.4 forecasting and Stage 7.6 discovery "
                                      "under the Stage 7.1-v2 renderer", "version": 1, "smoke": smoke, "pilot": pilot,
        "questions": {
            "forecasting": "Once hidden-object light can no longer leak into visible pixels, does turbidity degrade "
                           "forecasts of future occupancy (Stage 7.4 H4)? Was the Stage 7.4 'no degradation' a leakage artifact?",
            "discovery": "Once leakage is removed, does turbidity still help hidden-region reconstruction of unfamiliar "
                         "objects (Stage 7.6)? Was the Stage 7.6 benefit a leakage artifact?"},
        "environment": environment_description(),
        "training_protocol": {"path": "research/stage_7_4_7_6_v2/training_protocol.json",
                              "sha256": None if smoke else sha(TRAINING_PROTOCOL_FILE), "settings": training},
        "reused_runs": {
            "stage_7_2_perception (frozen)": RUNS["7.2"],
            "stage_7_4_models (frozen)": RUNS["7.4"],
            "stage_7_1_v2_perception (v2-retrained Stage 7.2 networks)": {
                "run": RUNS["7.1-v2"], "training_protocol": STAGE_7_1_V2_TRAINING_PROTOCOL[0],
                "training_protocol_sha256": STAGE_7_1_V2_TRAINING_PROTOCOL[1]}},
        "reused_checkpoint_sha256": {str(path.relative_to(ROOT)): sha(path) for path in reused_paths.values()},
        "test_seeds": seeds, "test_scenes": scenes, "sampling_seed": sampling_seed,
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
        "seeds": {"test": TEST_SEEDS_RETEST, "bootstrap": BOOTSTRAP_SEEDS_RETEST, "sampling": SAMPLING_SEED_RETEST,
                  "smoke_and_pilot": SMOKE_SEEDS_RETEST, "models": model_seeds(training),
                  "check": "test, bootstrap, sampling, smoke and pilot seeds occur in no earlier file (tests/test_stage_7_4_7_6_v2.py)",
                  "smoke_and_pilot_runs": "use only the smoke seeds (scenes, training data and sampling noise)"},
        "renderers": {"7.1": "frozen src/underwater_environment.py render_sensor (optics, then validity mask)",
                      "v2": "src/underwater_environment_v2.py render_sensor_v2 (occluder, then optics)"},
        "conditions": {name: asdict(config) for name, config in CONDITIONS.items()},
        "forecasting": {
            "design": "Stage 7.4 paired-scene design (src/underwater_benchmark_v2.py paired_scene_both_renderers): one nuisance "
                      "draw per scene rendered with square and triangle, cardinal motion, occluder width 0.10/0.25/0.40 by "
                      "scene index modulo 3, three conditions, both renderers from one latent episode",
            "shapes": list(FAMILIAR_SHAPES), "occlusion_fractions": TEST_OCCLUSION_FRACTIONS,
            "prefixes": PREFIXES, "horizons": HORIZONS, "samples_per_forecast": SAMPLES,
            "predictors": {
                "frozen_*": f"Stage 7.4 checkpoints from {RUNS['7.4']} (trained on 7.1 images), unchanged",
                "v2_*": "the same models, recipe and seeds trained on v2 images (part 1)",
                "reference": "PRIVILEGED exact trajectory posterior (familiar catalog: square/triangle size 15, 12 cardinal "
                             "velocities, radiance integrated out, noise floor 0.01) matched to the renderer: Stage 7.4 "
                             "TrajectoryReference for 7.1 images, TrajectoryReferenceV2 for v2 images; rolled forward by the "
                             "supplied 7.1 transition"},
            "marginal_metrics": F_MARGINAL_METRICS, "joint_metrics": F_JOINT_METRICS,
            "future_nll": "negative log-likelihood (nats) of the true future masks (4 horizons) under independent Bernoulli "
                          "pixels, exact from the forecaster logits (Stage 7.4 bernoulli_log_lik)",
            "common_random_numbers": "one CVAE prior-noise draw per (scene, shape, sample k, frame) and one uniform per (scene, "
                                     "shape, prefix, sample k) for the reference's inverse-CDF posterior samples, shared by the "
                                     "two renderers and three conditions, and by every CVAE (all seeds, frozen and v2); changes "
                                     "only the variance of paired contrasts. Generators: torch seed from SeedSequence([sampling "
                                     "seed, 0, scene]), numpy default_rng([sampling seed, 1, scene]); the sampling seed is "
                                     "the smoke sampling seed in smoke and pilot runs",
            "aggregation": "prefixes and horizons averaged per sequence -> mean over square and triangle per scene -> model "
                           "seeds averaged per scene; scenes are the bootstrap unit (as Stage 7.4)",
        },
        "discovery": {
            "design": "Stage 7.6 shifted-family design (src/underwater_retest_v2.py shifted_scene_both_renderers = Stage 7.6 "
                      "shifted_scene with both renderers): one nuisance draw per scene rendered for every family; polygons = "
                      "the Stage 7.6 confirmatory pair (2i, 2i+1) mod 8 of the frozen polygons; occluder width by scene index "
                      "modulo 3; three conditions; both renderers",
            "families": {name: list(EXPLORATORY_FAMILIES[name][0]) + [EXPLORATORY_FAMILIES[name][1], EXPLORATORY_FAMILIES[name][2]]
                         for name in DISCOVERY_FAMILIES if name != "polygons"} | {
                "polygons": ["frozen polygon pair cycled by scene index", 15, "cardinal"]},
            "frozen_polygon_sha256": {name: array_sha256(mask) for name, mask in frozen_polygon_family().items()},
            "forecast_prefixes": DISCOVERY_PREFIXES, "horizons": HORIZONS,
            "predictors": {
                "frozen_frame_only, frozen_temporal": f"Stage 7.2 checkpoints from {RUNS['7.2']} (the models of Stage 7.6)",
                "v2_frame_only, v2_temporal": f"Stage 7.1-v2 retrained checkpoints from {RUNS['7.1-v2']}/training",
                "frozen_temporal_forecaster": f"Stage 7.4 checkpoints from {RUNS['7.4']} (the forecaster of Stage 7.6)",
                "v2_temporal_forecaster": "part 1 of this study",
                "family_oracle": "PRIVILEGED trajectory reference that knows the true family's two templates, size and motion "
                                 "(Stage 7.6 family oracle), matched to the renderer"},
            "regions": {"unseen": "pixels under the strip (validity mask false)",
                        "deep": f"unseen pixels more than {DEEP_MARGIN} columns from every valid column (Stage 7.2 definition)",
                        "visible": "pixels where the validity mask is true"},
            "reconstruction_metrics": D_RECON_METRICS, "threshold": THRESHOLD,
            "forecast_metrics": "full-image future Brier, balanced Brier and IoU of the forecast made after 4 and 8 frames for "
                                "the next 4 frames (Stage 7.6)",
            "aggregation": "frames (or prefixes x horizons) -> sequence mean over defined values -> mean over the family's two "
                           "shapes per scene -> model seeds averaged per scene; 'shifted_pooled' = mean over the six unfamiliar "
                           "families per scene; scenes are the bootstrap unit",
        },
        "not_re_tested": {
            "stage_7_3_generators": "Stage 7.6 CVAE discovery/forcing rates and the structured catalog use Stage 7.3 models, "
                                    "which would need their own v2 retraining; the core of the 7.6 claim is hidden-region "
                                    "reconstruction (the C1 metric), which is re-tested here",
            "novelty_scores": "misfit/entropy/diversity AUROCs are detection measures, not part of the 'turbidity helps' claim",
            "stage_7_4_other_hypotheses": "H1-H3 and H5 are not turbidity claims",
        },
        "bootstrap": {"replicates": 50 if smoke else 2000, "seeds": BOOTSTRAP_SEEDS_RETEST},
        "original_estimates": ORIGINAL_ESTIMATES,
        "contrasts": CONTRASTS,
        "decision_rules": DECISION_RULES,
        "runtime_checks": [
            "every test scene, shape and family: v2 clean packet bit-identical to the 7.1 clean packet",
            "every test scene, shape, family and condition: v2 frames bit-identical to the v2 frames of the same episode with "
            "all hidden object pixels removed (no leakage)",
            "validity masks identical across shapes, families, renderers and conditions within a scene",
            "v2 training data regenerate to the hashes recorded by part 1; part-1 code unchanged; validation selection replays",
            "protected earlier files unchanged before and after the evaluation",
        ],
        "power_pilot": None if (smoke or pilot or pilot_record is None) else {
            "file": "research/stage_7_4_7_6_v2/power_pilot.json", "sha256": sha(PILOT_FILE), "seeds": pilot_record["seeds"],
            "scenes": pilot_record["scenes"], "rule": pilot_record["rule"],
            "chosen_test_scenes": pilot_record["chosen_test_scenes"]},
        "visualization": {"part": "discovery", "scene": 0, "family": "geometry", "shape_index": 0, "condition": "high",
                          "frames": [0, 3, 6, 9, 11], "model_seed": PERCEPTION_SEEDS[0],
                          "note": "the frozen polygons are never drawn"},
        "known_caveats": [
            "one simplified 2-D unitless optical toy; v2 neglects scattering of hidden light behind the occluder",
            "the occluder halo (dark blurred silhouette at turbidity > 0) is new relative to 7.1",
            "the validity mask is supplied",
            "three model seeds; intervals are scene-bootstrap intervals conditional on those models",
            "balanced Brier, IoU and recall in the unseen/deep regions exist only where the object passes under the strip "
            "(deep: wide strips only); plain unseen Brier is defined on every scene, so plain-Brier contrasts also include "
            "scenes whose object never enters the strip",
            "no multiplicity correction; the primary contrasts are F1_forecaster_brier, F1_cvae_energy, D1_polygons_unseen "
            "and D1_polygons_deep",
        ],
    }
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    if not PILOT_FILE.exists():
        raise FileNotFoundError("run the power pilot first (experiments/stage_7_4_7_6_v2_pilot.py)")
    write_json(PROTOCOL_FILE, protocol_settings())
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


def protected_files():
    """Every earlier file, hashed right before the single test evaluation.

    Excluded: living Stage-7 files (updating them must not break any --verify) and this study's own files.
    Every Stage 7.1-v2 file is included: it is finished earlier work, and its checkpoints are reused here.
    """
    skip = ("research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/final_verification.log",
            "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json",
            "research/stage_7/STAGE_7_REPORT.md", "experiments/stage_7_manifest.py",
            "research/stage_7/protected_sha256_before_stage_7_4_7_6_v2.json",
            "research/stage_7_4_7_6_v2/", "results/stage_7_4_7_6_v2/", "experiments/stage_7_4_7_6_v2",
            "tests/test_stage_7_4_7_6_v2.py", "src/underwater_retest_v2.py")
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


# ----------------------------------------------------------------------------- models and references

def load_models(output, training, device):
    models = {}
    for name, path in checkpoint_paths(output, training).items():
        if "forecaster" in name or "cvae" in name:
            kind = name.split("_", 1)[1].rsplit("_s", 1)[0]
            model = build_model(kind, training)
        else:
            model = PerceptionNet(temporal="temporal" in name)
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=False)["state_dict"])
        models[name] = model.to(device).eval()
    return models


def instances(settings, groups):
    seeds = settings["seeds"]["models"]
    out = []
    for group in groups:
        out += [group] if group in ("reference", "family_oracle") else [f"{group}_s{seed}" for seed in seeds[group]]
    return out


class ReferenceCache:
    """Privileged references built on demand: one per (templates, size, motion, condition, renderer)."""

    def __init__(self):
        self.cache = {}

    def get(self, names, templates, motion, condition, renderer):
        key = (tuple(names), int(templates[0].shape[0]), motion, condition, renderer)
        if key not in self.cache:
            velocities = CARDINAL_VELOCITIES if motion == "cardinal" else DIAGONAL_VELOCITIES
            self.cache[key] = reference_for(renderer, dict(zip(names, templates)), CONDITIONS[condition], velocities)
        return self.cache[key]


def scene_runtime_checks(episodes):
    """No leakage and exact clean-water equivalence on the actual test data. episodes: [(latent, {renderer: {condition: packet}})]."""
    visible = episodes[0][0].masks
    for latent, packets in episodes:
        if not np.array_equal(latent.masks, visible):
            raise AssertionError("validity masks differ within a scene")
        for field in ("frames", "masks", "times"):
            if not np.array_equal(getattr(packets["v2"]["clean"], field), getattr(packets["7.1"]["clean"], field)):
                raise AssertionError(f"v2 clean {field} differ from 7.1")
        trimmed = visible_part_only(latent)
        for condition, config in CONDITIONS.items():
            for renderer in RENDERER_NAMES:
                if not np.array_equal(packets[renderer][condition].masks, visible):
                    raise AssertionError("packet masks differ from the latent validity mask")
            if not np.array_equal(render_sensor_v2(trimmed, config).frames, packets["v2"][condition].frames):
                raise AssertionError(f"{condition}: v2 frames depend on hidden object pixels")


def sampling_streams(settings, scene):
    seed = settings["sampling_seed"]
    torch_seed = int(np.random.SeedSequence([seed, 0, scene]).generate_state(1)[0])
    return torch.Generator().manual_seed(torch_seed), np.random.default_rng([seed, 1, scene])


# ----------------------------------------------------------------------------- forecasting part: one scene

def forecasting_arrays(settings, scene):
    """Render one forecasting scene. Returns keys [(shape, renderer, condition)], frames, masks, truths, states."""
    templates = standard_templates(FAMILIAR_SHAPES)
    _, episodes = paired_scene_both_renderers(settings["test_seeds"]["forecasting"], scene, templates)
    scene_runtime_checks([episodes[name] for name in FAMILIAR_SHAPES])
    keys = list(itertools.product(range(len(FAMILIAR_SHAPES)), range(len(RENDERER_NAMES)), range(len(CONDITION_NAMES))))
    packets = [episodes[FAMILIAR_SHAPES[s]][1][RENDERER_NAMES[r]][CONDITION_NAMES[c]] for s, r, c in keys]
    frames = np.stack([p.frames for p in packets])
    masks = np.stack([p.masks for p in packets])
    truths = np.stack([episodes[FAMILIAR_SHAPES[s]][0].occupancy for s, r, c in keys])
    return keys, frames, masks, truths


def forecasting_scene(settings, scene, models, references, device):
    """Metrics of one scene: marginal [S,R,C,inst,P,H,3], joint [S,R,C,inst,P,6], nll [S,R,C,inst,P], data digest."""
    keys, frames, masks, truths = forecasting_arrays(settings, scene)
    n, steps = len(keys), frames.shape[1]
    count = settings["forecasting"]["samples_per_forecast"]
    times = np.array([k - 1 for k in PREFIXES])  # a forecast is made after observing frames 0..t
    future_index = times[:, None] + np.arange(1, HORIZONS + 1)[None]
    f_t, m_t = torch.from_numpy(frames).to(device), torch.from_numpy(masks).to(device)
    truth_future = torch.from_numpy(truths[:, future_index]).to(device)  # [n, P, H, 64, 64]
    generator, rng = sampling_streams(settings, scene)
    shape_of = np.array([s for s, r, c in keys])
    marginals, samples, nll = {}, {}, {}
    with torch.no_grad():
        for group in FORECASTER_GROUPS:
            for name in instances(settings, (group,)):
                out = models[name](f_t, m_t)[:, times]  # [n, P, 16, H, W]
                marginals[name] = torch.sigmoid(out[:, :, :HORIZONS])
                nll[name] = -bernoulli_log_lik(out[:, :, :HORIZONS], truth_future)
        latent = models[instances(settings, ("v2_trajectory_cvae",))[0]].latent
        base = torch.randn((count, len(FAMILIAR_SHAPES), steps, latent), generator=generator)  # common random numbers
        noise = base[:, shape_of].flatten(1, 2)  # [K, n*T, latent]
        rows = (np.arange(n)[:, None] * steps + times[None]).ravel()  # (sequence, prefix) rows, sequence-major
        for group in CVAE_GROUPS:
            for name in instances(settings, (group,)):
                probs = sample_cvae_with_noise(models[name], f_t, m_t, noise, rows)  # [K, n*P, 5, H, W]
                probs = probs.transpose(0, 1).unflatten(0, (n, len(times)))[:, :, :, 1:]  # [n, P, K, H, 64, 64]
                samples[name] = probs >= .5
                marginals[name] = probs.float().mean(2)
    uniforms = rng.random((len(FAMILIAR_SHAPES), len(times), count))
    ref_marginal = np.zeros((n, len(times), HORIZONS) + truths.shape[-2:], dtype=np.float32)
    ref_samples = np.zeros((n, len(times), count, HORIZONS) + truths.shape[-2:], dtype=bool)
    for k, (s, r, c) in enumerate(keys):
        reference = references[(RENDERER_NAMES[r], CONDITION_NAMES[c])]
        weights = reference.trajectory_weights(frames[k], masks[k], (2,))[2]  # [T, 2, paths]
        templates = reference.templates[:2].astype(bool)
        for p, t in enumerate(times):
            for h in range(HORIZONS):
                ref_marginal[k, p, h] = reference.future_marginal(weights[t], t + h + 1)
            chosen = choice_from_uniforms(weights[t], uniforms[s, p])
            j, path = np.divmod(chosen, reference.paths.shape[0])
            for h in range(HORIZONS):
                position = reference.paths[path, t + h + 1]
                ref_samples[k, p, :, h] = place_templates(templates, j, position // reference.free, position % reference.free)
    marginals["reference"] = torch.from_numpy(ref_marginal).to(device)
    samples["reference"] = torch.from_numpy(ref_samples).to(device)
    shape3 = (len(FAMILIAR_SHAPES), len(RENDERER_NAMES), len(CONDITION_NAMES))
    marginal_names, joint_names, nll_names = (instances(settings, F_MARGINAL_LABELS), instances(settings, F_JOINT_LABELS),
                                              instances(settings, F_NLL_LABELS))
    marginal_out = np.full(shape3 + (len(marginal_names), len(times), HORIZONS, len(F_MARGINAL_METRICS)), np.nan, np.float32)
    joint_out = np.full(shape3 + (len(joint_names), len(times), len(F_JOINT_METRICS)), np.nan, np.float32)
    nll_out = np.full(shape3 + (len(nll_names), len(times)), np.nan, np.float32)
    for g, name in enumerate(marginal_names):
        values = marginal_scores(marginals[name].float(), truth_future).cpu().numpy()
        for k, (s, r, c) in enumerate(keys):
            marginal_out[s, r, c, g] = values[k]
    available = np.ones(HORIZONS, dtype=bool)
    for g, name in enumerate(joint_names):
        result = trajectory_set_metrics(samples[name].flatten(0, 1), truth_future.flatten(0, 1), available)
        table = torch.stack([result[m].float() for m in F_JOINT_METRICS], -1).view(n, len(times), -1).cpu().numpy()
        for k, (s, r, c) in enumerate(keys):
            joint_out[s, r, c, g] = table[k]
    for g, name in enumerate(nll_names):
        values = nll[name].float().cpu().numpy()
        for k, (s, r, c) in enumerate(keys):
            nll_out[s, r, c, g] = values[k]
    return marginal_out, joint_out, nll_out, array_sha256(frames, masks, truths)


# ----------------------------------------------------------------------------- discovery part: one scene

def discovery_arrays(settings, scene, polygons):
    """Render one discovery scene. Returns keys [(family, shape, renderer, condition)], specs, names, frames, masks, truths."""
    families = discovery_families(scene, polygons)
    _, rendered = shifted_scene_both_renderers(settings["test_seeds"]["discovery"], scene, families, polygons)
    scene_runtime_checks([(latent, packets) for family in DISCOVERY_FAMILIES for _, latent, packets in rendered[family]])
    keys = list(itertools.product(range(len(DISCOVERY_FAMILIES)), range(2), range(len(RENDERER_NAMES)), range(len(CONDITION_NAMES))))
    entries = [rendered[DISCOVERY_FAMILIES[f]][s] for f, s, r, c in keys]
    frames = np.stack([entry[2][RENDERER_NAMES[r]][CONDITION_NAMES[c]].frames for entry, (f, s, r, c) in zip(entries, keys)])
    masks = np.stack([entry[2][RENDERER_NAMES[r]][CONDITION_NAMES[c]].masks for entry, (f, s, r, c) in zip(entries, keys)])
    truths = np.stack([entry[1].occupancy for entry in entries])
    names = np.array([[rendered[family][s][0] for s in range(2)] for family in DISCOVERY_FAMILIES])
    return keys, families, names, frames, masks, truths


def forecaster_probabilities(model, frames, masks, times, device, batch=32):
    """Future occupancy probabilities [N, P, H, 64, 64] at the given forecast times."""
    out = []
    with torch.no_grad():
        for start in range(0, len(frames), batch):
            f = torch.from_numpy(np.ascontiguousarray(frames[start:start + batch])).to(device)
            m = torch.from_numpy(np.ascontiguousarray(masks[start:start + batch])).to(device)
            out.append(torch.sigmoid(model(f, m)[:, times, :HORIZONS]).cpu())
    return torch.cat(out)


def discovery_scene(settings, scene, models, references, polygons, device, keep=None):
    """Metrics of one scene: recon [F,S,R,C,inst,metric], forecast [F,S,R,C,inst,P,H,3], shape names, digest.

    `keep` (optional dict) receives the arrays needed for the fixed example figure.
    """
    keys, families, names, frames, masks, truths = discovery_arrays(settings, scene, polygons)
    visible = masks[0]
    regions = (~visible, deep_unseen_region(visible), visible)
    times = np.array([k - 1 for k in DISCOVERY_PREFIXES])
    future_index = times[:, None] + np.arange(1, HORIZONS + 1)[None]
    recon_names, forecast_names = instances(settings, D_RECON_LABELS), instances(settings, D_FORECAST_LABELS)
    predictions = {name: predict(models[name], frames, masks, device) for name in recon_names if name != "family_oracle"}
    forecasts = {name: forecaster_probabilities(models[name], frames, masks, times, device)
                 for name in forecast_names if name != "family_oracle"}
    oracle_recon = np.zeros(truths.shape, dtype=np.float32)
    oracle_forecast = np.zeros((len(keys), len(times), HORIZONS) + truths.shape[-2:], dtype=np.float32)
    for k, (f, s, r, c) in enumerate(keys):
        shapes, size, motion = families[DISCOVERY_FAMILIES[f]]
        templates = [family_template(name, size, polygons) for name in shapes]
        oracle = references.get(shapes, templates, motion, CONDITION_NAMES[c], RENDERER_NAMES[r])
        weights = oracle.trajectory_weights(frames[k], masks[k], (len(shapes),))[len(shapes)]
        oracle_recon[k] = np.stack([oracle.future_marginal(weights[t], t) for t in range(STEPS)])
        for p, t in enumerate(times):
            for h in range(HORIZONS):
                oracle_forecast[k, p, h] = oracle.future_marginal(weights[t], t + h + 1)
    predictions["family_oracle"] = oracle_recon
    forecasts["family_oracle"] = torch.from_numpy(oracle_forecast)
    shape4 = (len(DISCOVERY_FAMILIES), 2, len(RENDERER_NAMES), len(CONDITION_NAMES))
    recon = np.full(shape4 + (len(recon_names), len(D_RECON_METRICS)), np.nan, np.float32)
    for g, name in enumerate(recon_names):
        for k, (f, s, r, c) in enumerate(keys):
            scores = {}
            for prefix, region in zip(("unseen", "deep", "visible"), regions):
                for metric, values in region_scores(predictions[name][k], truths[k], region).items():
                    scores[f"{prefix}_{metric}"] = values
            recon[f, s, r, c, g] = [nanmean(scores[m]) for m in D_RECON_METRICS]
    truth_future = torch.from_numpy(truths[:, future_index])
    forecast = np.full(shape4 + (len(forecast_names), len(times), HORIZONS, len(F_MARGINAL_METRICS)), np.nan, np.float32)
    for g, name in enumerate(forecast_names):
        values = marginal_scores(forecasts[name].float(), truth_future).numpy()
        for k, (f, s, r, c) in enumerate(keys):
            forecast[f, s, r, c, g] = values[k]
    if keep is not None:
        keep.update(keys=keys, frames=frames, masks=masks, truths=truths,
                    predictions={name: predictions[name] for name in predictions})
    return recon, forecast, names, array_sha256(frames, masks, truths)


# ----------------------------------------------------------------------------- evaluation of the test set

def evaluate_forecasting(settings, models, device, log_path):
    """All forecasting test scenes: (raw arrays, data digest). Nothing is written here."""
    scenes = settings["test_scenes"]["forecasting"]
    references = {(renderer, condition): reference_for(renderer, standard_templates(FAMILIAR_SHAPES), CONDITIONS[condition])
                  for renderer in RENDERER_NAMES for condition in CONDITION_NAMES}
    shape3 = (len(FAMILIAR_SHAPES), len(RENDERER_NAMES), len(CONDITION_NAMES))
    m_names, j_names, n_names = (instances(settings, F_MARGINAL_LABELS), instances(settings, F_JOINT_LABELS),
                                 instances(settings, F_NLL_LABELS))
    marginal = np.full((scenes,) + shape3 + (len(m_names), len(PREFIXES), HORIZONS, len(F_MARGINAL_METRICS)), np.nan, np.float32)
    joint = np.full((scenes,) + shape3 + (len(j_names), len(PREFIXES), len(F_JOINT_METRICS)), np.nan, np.float32)
    nll = np.full((scenes,) + shape3 + (len(n_names), len(PREFIXES)), np.nan, np.float32)
    digest, started = hashlib.sha256(), time.time()
    for scene in range(scenes):
        marginal[scene], joint[scene], nll[scene], data_hash = forecasting_scene(settings, scene, models, references, device)
        digest.update(data_hash.encode())
        if scene % 25 == 0 or scene == scenes - 1:
            log(f"forecasting: evaluated scene {scene + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    occlusion = np.array([TEST_OCCLUSION_FRACTIONS[i % len(TEST_OCCLUSION_FRACTIONS)] for i in range(scenes)])
    raw = dict(marginal=marginal, joint=joint, nll=nll, occlusion_fraction=occlusion,
               marginal_predictors=np.array(m_names), joint_predictors=np.array(j_names),
               nll_predictors=np.array(n_names), shapes=np.array(FAMILIAR_SHAPES),
               renderers=np.array(RENDERER_NAMES), conditions=np.array(CONDITION_NAMES))
    return raw, digest.hexdigest()


def evaluate_discovery(settings, models, device, log_path):
    """All discovery test scenes: (raw arrays, example arrays, data digest). Nothing is written here."""
    scenes = settings["test_scenes"]["discovery"]
    polygons = frozen_polygon_family()
    references = ReferenceCache()
    r_names, f_names = instances(settings, D_RECON_LABELS), instances(settings, D_FORECAST_LABELS)
    shape4 = (len(DISCOVERY_FAMILIES), 2, len(RENDERER_NAMES), len(CONDITION_NAMES))
    recon = np.full((scenes,) + shape4 + (len(r_names), len(D_RECON_METRICS)), np.nan, np.float32)
    forecast = np.full((scenes,) + shape4 + (len(f_names), len(DISCOVERY_PREFIXES), HORIZONS, len(F_MARGINAL_METRICS)),
                       np.nan, np.float32)
    shape_names = np.empty((scenes, len(DISCOVERY_FAMILIES), 2), dtype=object)
    vis = settings["visualization"]
    digest, started, examples = hashlib.sha256(), time.time(), {}
    for scene in range(scenes):
        keep = {} if scene == vis["scene"] else None
        recon[scene], forecast[scene], shape_names[scene], data_hash = discovery_scene(
            settings, scene, models, references, polygons, device, keep)
        digest.update(data_hash.encode())
        if keep is not None:
            examples = example_arrays(keep, settings)
        if scene % 10 == 0 or scene == scenes - 1:
            log(f"discovery: evaluated scene {scene + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    occlusion = np.array([TEST_OCCLUSION_FRACTIONS[i % len(TEST_OCCLUSION_FRACTIONS)] for i in range(scenes)])
    raw = dict(recon=recon, forecast=forecast, occlusion_fraction=occlusion, shape_names=shape_names.astype(str),
               recon_predictors=np.array(r_names), forecast_predictors=np.array(f_names),
               families=np.array(DISCOVERY_FAMILIES), renderers=np.array(RENDERER_NAMES),
               conditions=np.array(CONDITION_NAMES))
    return raw, examples, digest.hexdigest()


def example_arrays(keep, settings):
    """Fixed example (protocol 'visualization'): one non-polygon family, high turbidity, both renderers."""
    vis = settings["visualization"]
    f, s, c = DISCOVERY_FAMILIES.index(vis["family"]), vis["shape_index"], CONDITION_NAMES.index(vis["condition"])
    seed = vis["model_seed"] if vis["model_seed"] in settings["seeds"]["models"]["v2_temporal"] else settings["seeds"]["models"]["v2_temporal"][0]
    out = {}
    for r, renderer in enumerate(RENDERER_NAMES):
        k = keep["keys"].index((f, s, r, c))
        out[f"frames_{renderer}"] = keep["frames"][k]
        for label in ("frozen_temporal", "v2_temporal"):
            out[f"{label}_{renderer}"] = keep["predictions"][f"{label}_s{seed}"][k]
        out[f"family_oracle_{renderer}"] = keep["predictions"]["family_oracle"][k]
    out["masks"] = keep["masks"][keep["keys"].index((f, s, 0, c))]
    out["truth"] = keep["truths"][keep["keys"].index((f, s, 0, c))]
    return out


def regenerate_test_digests(settings):
    """Re-render every test scene of both parts (re-running the runtime checks) and rebuild the data digests."""
    digests = {}
    digest = hashlib.sha256()
    for scene in range(settings["test_scenes"]["forecasting"]):
        _, frames, masks, truths = forecasting_arrays(settings, scene)
        digest.update(array_sha256(frames, masks, truths).encode())
    digests["test_forecasting"] = digest.hexdigest()
    polygons, digest = frozen_polygon_family(), hashlib.sha256()
    for scene in range(settings["test_scenes"]["discovery"]):
        _, _, _, frames, masks, truths = discovery_arrays(settings, scene, polygons)
        digest.update(array_sha256(frames, masks, truths).encode())
    digests["test_discovery"] = digest.hexdigest()
    return digests


# ----------------------------------------------------------------------------- statistics

def seed_average(values, names, labels, axis):
    """Average model-seed instances into their groups along `axis`."""
    columns = []
    for label in labels:
        members = [i for i, name in enumerate(names) if name == label or name.rsplit("_s", 1)[0] == label]
        columns.append(nanmean(np.take(values, members, axis=axis), axis=axis))
    return np.stack(columns, axis)


def forecasting_table(raw):
    """[scene, renderer, condition, label, F_TABLE_METRICS]: per sequence (prefixes, horizons) -> shapes -> seeds."""
    marginal = nanmean(nanmean(raw["marginal"].astype(float), axis=6), axis=5)  # [scene, S, R, C, inst, metric]
    joint = nanmean(raw["joint"].astype(float), axis=5)
    nll = nanmean(raw["nll"].astype(float), axis=5)[..., None]
    marginal = seed_average(nanmean(marginal, axis=1), list(raw["marginal_predictors"]), F_MARGINAL_LABELS, 3)
    joint = seed_average(nanmean(joint, axis=1), list(raw["joint_predictors"]), F_JOINT_LABELS, 3)
    nll = seed_average(nanmean(nll, axis=1), list(raw["nll_predictors"]), F_NLL_LABELS, 3)
    scenes = marginal.shape[0]
    table = np.full((scenes, len(RENDERER_NAMES), len(CONDITION_NAMES), len(F_MARGINAL_LABELS), len(F_TABLE_METRICS)), np.nan)
    table[..., :len(F_MARGINAL_METRICS)] = marginal
    for j, label in enumerate(F_JOINT_LABELS):
        table[:, :, :, F_MARGINAL_LABELS.index(label), len(F_MARGINAL_METRICS):-1] = joint[:, :, :, j]
    for j, label in enumerate(F_NLL_LABELS):
        table[:, :, :, F_MARGINAL_LABELS.index(label), -1] = nll[:, :, :, j, 0]
    return table


def discovery_table(raw):
    """[scene, family (+ shifted_pooled), renderer, condition, label, D_TABLE_METRICS]: shapes -> seeds averaged."""
    recon = seed_average(nanmean(raw["recon"].astype(float), axis=2), list(raw["recon_predictors"]), D_RECON_LABELS, 4)
    forecast = nanmean(nanmean(raw["forecast"].astype(float), axis=7), axis=6)  # prefixes and horizons
    forecast = seed_average(nanmean(forecast, axis=2), list(raw["forecast_predictors"]), D_FORECAST_LABELS, 4)
    scenes = recon.shape[0]
    table = np.full((scenes, len(DISCOVERY_FAMILIES), len(RENDERER_NAMES), len(CONDITION_NAMES), len(D_RECON_LABELS)
                     + len(D_FORECAST_GROUPS), len(D_TABLE_METRICS)), np.nan)
    labels = D_TABLE_LABELS
    for j, label in enumerate(D_RECON_LABELS):
        table[:, :, :, :, labels.index(label), :len(D_RECON_METRICS)] = recon[:, :, :, :, j]
    for j, label in enumerate(D_FORECAST_LABELS):
        table[:, :, :, :, labels.index(label), len(D_RECON_METRICS):] = forecast[:, :, :, :, j]
    pooled = nanmean(table[:, [DISCOVERY_FAMILIES.index(f) for f in SHIFTED_FAMILIES]], axis=1)[:, None]
    return np.concatenate([table, pooled], 1)


def contrast_differences(spec, tables):
    """Per-scene paired differences for one prespecified contrast."""
    if spec["part"] == "forecasting":
        values, labels, metrics = tables["forecasting"], F_MARGINAL_LABELS, F_TABLE_METRICS
    else:
        values = tables["discovery"][:, D_TABLE_FAMILIES.index(spec["family"])]
        labels, metrics = D_TABLE_LABELS, D_TABLE_METRICS
    m = metrics.index(spec["metric"])
    a, b = CONDITION_NAMES.index(spec["first"]), CONDITION_NAMES.index(spec["second"])
    v2, old = RENDERER_NAMES.index("v2"), RENDERER_NAMES.index("7.1")

    def change(renderer, label):
        p = labels.index(label)
        return values[:, renderer, a, p, m] - values[:, renderer, b, p, m]

    if spec["type"] == "condition":
        return change(RENDERER_NAMES.index(spec["renderer"]), spec["label"])
    if spec["type"] == "interaction":
        return change(v2, spec["label"]) - change(old, spec["label"])
    return change(v2, spec["label"]) - change(old, spec["label_7_1"])  # world


def five_way(up, down):
    if all(up):
        return "supported"
    if any(up) and any(down):
        return "mixed"
    if any(up):
        return "partially_supported"
    if any(down):
        return "contradicted"
    return "null"


def verdicts(contrasts):
    by_id = {entry["id"]: entry for entry in contrasts}

    def above(cid):
        return by_id[cid]["low"] is not None and by_id[cid]["low"] > 0

    def below(cid):
        return by_id[cid]["high"] is not None and by_id[cid]["high"] < 0

    def artifact(replication, interaction, primary):
        if not above(interaction):
            return "not_supported"
        if below(replication) and not below(primary):
            return "supported"
        return "partially_supported"

    def ideal(cid):
        return "turbidity_costs_information" if above(cid) else "better_when_turbid" if below(cid) else "no_detectable_cost"

    forecasting = five_way([above("F1_forecaster_brier"), above("F1_cvae_energy")],
                           [below("F1_forecaster_brier"), below("F1_cvae_energy")])
    discovery = five_way([above("D1_polygons_unseen"), above("D1_polygons_deep")],
                         [below("D1_polygons_unseen"), below("D1_polygons_deep")])
    excludes = {}
    for cid, original in ORIGINAL_ESTIMATES.items():
        entry = by_id[cid]
        excludes[cid] = None if entry["low"] is None else bool(original["value"] < entry["low"] or original["value"] > entry["high"])
    return {
        "R_F1_turbidity_degrades_forecasts_in_v2": forecasting,
        "R_FA_stage_7_4_result_was_leakage": artifact("FA_replication_forecaster_brier", "FA_interaction_reference_brier",
                                                      "F1_forecaster_brier"),
        "stage_7_4_claim": DECISION_RULES["stage_7_4_claim"]["mapping_from_R_F1"][forecasting],
        "R_D1_turbidity_hurts_unfamiliar_reconstruction_in_v2": discovery,
        "R_DA_stage_7_6_benefit_was_leakage": artifact("DA_replication_frozen_polygons_unseen",
                                                       "DA_interaction_oracle_polygons_unseen", "D1_polygons_unseen"),
        "stage_7_6_claim": DECISION_RULES["stage_7_6_claim"]["mapping_from_R_D1"][discovery],
        "ideal_observer_forecasting": ideal("F2_reference_brier"),
        "ideal_observer_discovery": ideal("D2_oracle_polygons_unseen_plain"),
        "v2_interval_excludes_original_estimate": excludes,
    }


def summary_mean(values):
    finite = np.isfinite(values)
    return {"mean": float(values[finite].mean()) if finite.any() else None, "scenes": int(finite.sum())}


def summarize(raws, settings):
    tables = {"forecasting": forecasting_table(raws["forecasting"]), "discovery": discovery_table(raws["discovery"])}
    boot = settings["bootstrap"]
    summary = {"forecasting": {}, "discovery": {}, "per_seed": {}, "by_occlusion": {}, "contrasts": []}
    for r, renderer in enumerate(RENDERER_NAMES):
        summary["forecasting"][renderer] = {
            condition: {label: {metric: summary_mean(tables["forecasting"][:, r, c, p, m])
                                for m, metric in enumerate(F_TABLE_METRICS)}
                        for p, label in enumerate(F_MARGINAL_LABELS)}
            for c, condition in enumerate(CONDITION_NAMES)}
        summary["discovery"][renderer] = {
            family: {condition: {label: {metric: summary_mean(tables["discovery"][:, f, r, c, p, m])
                                         for m, metric in enumerate(D_TABLE_METRICS)}
                                 for p, label in enumerate(D_TABLE_LABELS)}
                     for c, condition in enumerate(CONDITION_NAMES)}
            for f, family in enumerate(D_TABLE_FAMILIES)}
    # Per model seed, high - clean of the primary metrics: does any single seed carry the result?
    high, clean = CONDITION_NAMES.index("high"), CONDITION_NAMES.index("clean")
    f_raw, d_raw = raws["forecasting"], raws["discovery"]
    marginal = nanmean(nanmean(nanmean(f_raw["marginal"].astype(float), axis=6), axis=5), axis=1)  # [scene, R, C, inst, metric]
    joint = nanmean(nanmean(f_raw["joint"].astype(float), axis=5), axis=1)
    recon = nanmean(d_raw["recon"].astype(float), axis=2)  # [scene, F, R, C, inst, metric]
    polygons = DISCOVERY_FAMILIES.index("polygons")
    for table, names, metric_index, label in (
            (marginal, list(f_raw["marginal_predictors"]), F_MARGINAL_METRICS.index(FB), "future_brier"),
            (joint, list(f_raw["joint_predictors"]), F_JOINT_METRICS.index(FE), "energy_score"),
            (recon[:, polygons], list(d_raw["recon_predictors"]), D_RECON_METRICS.index(UB), "polygons_unseen_balanced_brier"),
            (recon[:, polygons], list(d_raw["recon_predictors"]), D_RECON_METRICS.index(DB), "polygons_deep_balanced_brier")):
        summary["per_seed"][label] = {
            name: {renderer: summary_mean(table[:, r, high, i, metric_index] - table[:, r, clean, i, metric_index])["mean"]
                   for r, renderer in enumerate(RENDERER_NAMES)}
            for i, name in enumerate(names) if "_s" in name}
    for fraction in TEST_OCCLUSION_FRACTIONS:
        chosen_f = np.isclose(f_raw["occlusion_fraction"], fraction)
        chosen_d = np.isclose(d_raw["occlusion_fraction"], fraction)
        summary["by_occlusion"][str(fraction)] = {}
        for cid in ("F1_forecaster_brier", "F1_cvae_energy", "D1_polygons_unseen", "D1_polygons_deep"):
            spec = next(e for e in CONTRASTS if e["id"] == cid)
            chosen = chosen_f if spec["part"] == "forecasting" else chosen_d
            summary["by_occlusion"][str(fraction)][cid] = summary_mean(contrast_differences(spec, tables)[chosen])
    for spec in CONTRASTS:
        seed = boot["seeds"][spec["part"]]
        summary["contrasts"].append({**spec, **paired_bootstrap(contrast_differences(spec, tables), boot["replicates"], seed)})
    summary["verdicts"] = verdicts(summary["contrasts"])
    return clean_json(summary)


# ----------------------------------------------------------------------------- figures and report

def make_figures(output, summary, settings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"frozen": "#3182bd", "v2": "#e6550d", "reference": "#31a354", "family_oracle": "#31a354"}

    def color(label):
        return colors["reference"] if label in ("reference", "family_oracle") else colors[label.split("_")[0]]

    fig, axes = plt.subplots(2, 3, figsize=(16, 8))
    for row, renderer in enumerate(RENDERER_NAMES):
        for col, (metric, labels) in enumerate(((FB, ("frozen_temporal_forecaster", "v2_temporal_forecaster", "reference")),
                                                (FE, ("frozen_trajectory_cvae", "v2_trajectory_cvae", "reference")),
                                                (FN, ("frozen_temporal_forecaster", "v2_temporal_forecaster")))):
            ax = axes[row, col]
            for label in labels:
                values = [summary["forecasting"][renderer][c][label][metric]["mean"] for c in CONDITION_NAMES]
                ax.plot(range(3), [np.nan if v is None else v for v in values], "o-" if "v2" in label else "s--",
                        color=color(label), label=label)
            ax.set_xticks(range(3), CONDITION_NAMES)
            ax.set_title(f"forecasting, {renderer} images: {metric.replace('_', ' ')}", fontsize=9)
            ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(output / "forecasting_by_turbidity.png", dpi=120)
    plt.close(fig)
    fig, axes = plt.subplots(2, len(DISCOVERY_FAMILIES), figsize=(3.2 * len(DISCOVERY_FAMILIES), 7), sharey="col")
    for row, renderer in enumerate(RENDERER_NAMES):
        for col, family in enumerate(DISCOVERY_FAMILIES):
            ax = axes[row, col]
            for label in ("frozen_temporal", "v2_temporal", "family_oracle"):
                values = [summary["discovery"][renderer][family][c][label][UB]["mean"] for c in CONDITION_NAMES]
                ax.plot(range(3), [np.nan if v is None else v for v in values], "o-" if "v2" in label else "s--",
                        color=color(label), label=label)
            ax.set_xticks(range(3), CONDITION_NAMES, fontsize=7)
            ax.set_title(f"{family}, {renderer}", fontsize=8)
    axes[0, 0].legend(fontsize=6)
    fig.suptitle("Discovery: unseen balanced Brier by turbidity, same scenes under both renderers (oracle privileged)", fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, .96))
    fig.savefig(output / "discovery_by_turbidity.png", dpi=120)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, .28 * len(summary["contrasts"]) + 1.5))
    for y, entry in enumerate(summary["contrasts"]):
        if entry["mean"] is None:
            continue
        scale = max(abs(entry["low"]), abs(entry["high"]), 1e-12)
        ax.errorbar(entry["mean"] / scale, y, xerr=[[(entry["mean"] - entry["low"]) / scale], [(entry["high"] - entry["mean"]) / scale]],
                    fmt="o", color="#e6550d" if entry["role"] == "primary" else "#636363")
    ax.axvline(0, color="k", lw=.8)
    ax.set_yticks(range(len(summary["contrasts"])), [e["id"] for e in summary["contrasts"]], fontsize=7)
    ax.invert_yaxis()
    ax.set_xlabel("high - clean (or interaction), each interval scaled by its largest |end| (sign and exclusion of 0 only)")
    fig.tight_layout()
    fig.savefig(output / "contrasts_sign.png", dpi=120)
    plt.close(fig)
    make_example(output, settings)


def make_example(output, settings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    vis = settings["visualization"]
    data = np.load(output / "examples.npz")
    if not data.files:
        return
    rows = [("7.1 evidence, high", lambda t: data["frames_7.1"][t]), ("v2 evidence, high", lambda t: data["frames_v2"][t]),
            ("|7.1 - v2| x5 (leak + halo)", lambda t: np.clip(5 * np.abs(data["frames_7.1"][t] - data["frames_v2"][t]), 0, 1)),
            ("truth (evaluator only)", lambda t: data["truth"][t]), ("validity mask", lambda t: data["masks"][t]),
            ("frozen temporal p, 7.1", lambda t: data["frozen_temporal_7.1"][t]),
            ("frozen temporal p, v2", lambda t: data["frozen_temporal_v2"][t]),
            ("v2 temporal p, v2", lambda t: data["v2_temporal_v2"][t]),
            ("family oracle p, v2", lambda t: data["family_oracle_v2"][t])]
    fig, axes = plt.subplots(len(rows), len(vis["frames"]), figsize=(2.2 * len(vis["frames"]), 2.0 * len(rows)))
    for r, (title, getter) in enumerate(rows):
        for c, t in enumerate(vis["frames"]):
            image, ax = getter(t), axes[r, c]
            ax.imshow(np.clip(image, 0, 1) if image.ndim == 3 else image, cmap=None if image.ndim == 3 else "viridis",
                      vmin=0, vmax=1)
            ax.set_xticks([])
            ax.set_yticks([])
            if r == 0:
                ax.set_title(f"frame {t}", fontsize=9)
            if c == 0:
                ax.set_ylabel(title, fontsize=7)
    fig.suptitle(f"Discovery scene {vis['scene']}, {vis['family']} family, first shape, {vis['condition']} turbidity "
                 "(fixed selection)", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, .975))
    fig.savefig(output / "example_discovery_scene.png", dpi=110)
    plt.close(fig)


def write_report(output, summary, settings, info):
    lines = ["# Stage 7.4/7.6-v2 executed report — turbidity re-test of forecasting and discovery", "",
             "Generated from `raw_forecasting.npz` and `raw_discovery.npz` by the runner. Interpretation: "
             "`research/stage_7_4_7_6_v2/README.md`.",
             f"Forecasting: {settings['test_scenes']['forecasting']} paired scenes × 2 familiar shapes × 3 conditions × 2 "
             f"renderers, seed {settings['test_seeds']['forecasting']}. Discovery: {settings['test_scenes']['discovery']} "
             f"scenes × 7 families × 2 shapes × 3 conditions × 2 renderers, seed {settings['test_seeds']['discovery']}. "
             f"Learned rows average {len(settings['seeds']['models']['v2_temporal'])} model seed(s) per group. Reference "
             "and family-oracle rows are privileged and matched to the renderer.", "",
             "## Verdicts (frozen decision rules, applied mechanically)", ""]
    for key, value in summary["verdicts"].items():
        lines.append(f"- **{key}**: {value}")
    lines += ["", "## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)", "",
              "Positive = high turbidity worse for error metrics (lower is better); for IoU and coverage (higher is better) "
              "positive = high turbidity better.", "",
              "| id | role | type | predictor | family | renderer | metric | lower is better | first − second | result | scenes |",
              "|---|---|---|---|---|---|---|---|---|---|---:|"]
    for e in summary["contrasts"]:
        predictor = e["label"] if e["type"] != "world" else f"{e['label']} (v2) vs {e['label_7_1']} (7.1)"
        lines.append(f"| {e['id']} | {e['role']} | {e['type']} | {predictor} | {e.get('family', 'familiar')} | "
                     f"{e.get('renderer', 'both')} | {e['metric']} | {'yes' if e['lower_is_better'] else 'no'} | "
                     f"{e['first']} − {e['second']} | {interval(e, 5)} | {e['scenes']} |")
    lines += ["", "## Forecasting: means by renderer and condition (familiar shapes)", "",
              "| renderer | condition | predictor | " + " | ".join(F_TABLE_METRICS) + " |", "|---|---|---|" + "---:|" * len(F_TABLE_METRICS)]
    for renderer in RENDERER_NAMES:
        for condition in CONDITION_NAMES:
            for label in F_MARGINAL_LABELS:
                row = summary["forecasting"][renderer][condition][label]
                lines.append(f"| {renderer} | {condition} | {label} | " + " | ".join(
                    fmt(row[m]["mean"], 2 if m == FN else 5) for m in F_TABLE_METRICS) + " |")
    columns = (UP, UB, DB, "unseen_recall", "visible_balanced_brier", "forecast_future_balanced_brier")
    lines += ["", "## Discovery: means by family, renderer and condition", "",
              "| family | renderer | condition | predictor | " + " | ".join(columns) + " |", "|---|---|---|---|" + "---:|" * len(columns)]
    for family in D_TABLE_FAMILIES:
        for renderer in RENDERER_NAMES:
            for condition in CONDITION_NAMES:
                for label in D_TABLE_LABELS:
                    row = summary["discovery"][renderer][family][condition][label]
                    lines.append(f"| {family} | {renderer} | {condition} | {label} | " + " | ".join(fmt(row[m]["mean"]) for m in columns) + " |")
    lines += ["", "## Per model seed: high − clean (mean over scenes)", "", "| metric | instance | 7.1 images | v2 images |", "|---|---|---:|---:|"]
    for label, entries in summary["per_seed"].items():
        for name, values in entries.items():
            lines.append(f"| {label} | {name} | {fmt(values['7.1'], 5)} | {fmt(values['v2'], 5)} |")
    lines += ["", "## Primary contrasts by occluder width (mean high − clean, scenes)", "", "| width | contrast | mean | scenes |", "|---|---|---:|---:|"]
    for fraction, entries in summary["by_occlusion"].items():
        for cid, entry in entries.items():
            lines.append(f"| {fraction} | {cid} | {fmt(entry['mean'], 5)} | {entry['scenes']} |")
    protected = info["protected"]
    status = (f"PROTECTED FILES CHANGED: {protected['error']}" if "error" in protected
              else f"Protected files verified unchanged: {protected['verified_files']}.")
    lines += ["", f"Device: {info['device']}. {status}", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run, finish and verify

def check_training(output, settings):
    used = json.loads((output / "training" / "training_protocol_used.json").read_text())
    if used != settings["training_protocol"]["settings"]:
        raise AssertionError("the models in this run folder were not trained under this training protocol")
    for name, path in checkpoint_paths(output, used).items():
        if not path.exists():
            raise FileNotFoundError(f"missing checkpoint {path}")


def run(output, smoke):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_4_7_6_v2") from None
    if any((output / name).exists() for name in ("raw_forecasting.npz", "raw_discovery.npz", "summary.json")):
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
    training = settings["training_protocol"]["settings"]
    write_json(output / "protocol_used.json", settings)
    write_json(output / "environment.json", {
        "python": platform.python_version(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": None if smoke else sha(PROTOCOL_FILE),
        "source_sha256": {name: sha(ROOT / name) for name in SOURCES},
        "checkpoint_sha256": {str(path.relative_to(ROOT)): sha(path) for path in checkpoint_paths(output, training).values()}})
    log(f"Stage 7.4/7.6-v2 evaluation -> {output} (smoke={smoke}, device={device})", log_path)
    models = load_models(output, training, device)
    log("forecasting part: evaluating the test scenes once", log_path)
    forecasting, forecasting_digest = evaluate_forecasting(settings, models, device, log_path)
    log("discovery part: evaluating the test scenes once", log_path)
    discovery, examples, discovery_digest = evaluate_discovery(settings, models, device, log_path)
    # Metrics files are written only now, so a crash anywhere above leaves no metrics file (restart policy).
    np.savez_compressed(output / "raw_forecasting.npz", **forecasting)
    np.savez_compressed(output / "raw_discovery.npz", **discovery)
    np.savez_compressed(output / "examples.npz", **examples)
    write_json(output / "dataset_sha256.json", {"test_forecasting": forecasting_digest, "test_discovery": discovery_digest})
    finish(output)


def load_raws(output):
    return {"forecasting": dict(np.load(output / "raw_forecasting.npz")),
            "discovery": dict(np.load(output / "raw_discovery.npz"))}


def finish(output):
    """Write-up from the saved test metrics: summary, verdicts, figures, report, artifact manifest.

    `run` calls this right after the single evaluation. It can also be run on its own (--finish) if the
    write-up crashed after the metrics were saved: it reads only saved files and never touches test data or models.
    """
    output = output.resolve()
    for name in ("protocol_used.json", "environment.json", "training_check.json", "raw_forecasting.npz", "raw_discovery.npz",
                 "examples.npz", "dataset_sha256.json"):
        if not (output / name).exists():
            raise FileNotFoundError(f"{name} is missing: the evaluation did not complete")
    if (output / "artifact_sha256.json").exists():
        raise FileExistsError("this run is already finished")
    settings = json.loads((output / "protocol_used.json").read_text())
    summary = summarize(load_raws(output), settings)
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
    """Read-only: hashes, protocol, training, full test-data regeneration, summary rebuild, replay of both parts."""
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
    raws = load_raws(output)
    if summarize(raws, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    hashes = json.loads((output / "dataset_sha256.json").read_text())
    if regenerate_test_digests(settings) != hashes:
        raise AssertionError("test data do not regenerate exactly")
    device = pick_device()
    models = load_models(output, settings["training_protocol"]["settings"], device)
    largest = {"forecasting": 0., "discovery": 0.}
    references = {(renderer, condition): reference_for(renderer, standard_templates(FAMILIAR_SHAPES), CONDITIONS[condition])
                  for renderer in RENDERER_NAMES for condition in CONDITION_NAMES}
    for scene in range(min(replay_scenes, settings["test_scenes"]["forecasting"])):
        replay = forecasting_scene(settings, scene, models, references, device)
        for new, old in zip(replay[:3], (raws["forecasting"]["marginal"][scene], raws["forecasting"]["joint"][scene],
                                         raws["forecasting"]["nll"][scene])):
            if not np.array_equal(np.isnan(new), np.isnan(old)):
                raise AssertionError("forecasting replay changes which metrics are defined")
            largest["forecasting"] = max(largest["forecasting"], float(np.nanmax(np.abs(new - old) / np.maximum(1, np.abs(old)))))
    polygons, cache = frozen_polygon_family(), ReferenceCache()
    for scene in range(min(replay_scenes, settings["test_scenes"]["discovery"])):
        replay = discovery_scene(settings, scene, models, cache, polygons, device)
        for new, old in zip(replay[:2], (raws["discovery"]["recon"][scene], raws["discovery"]["forecast"][scene])):
            if not np.array_equal(np.isnan(new), np.isnan(old)):
                raise AssertionError("discovery replay changes which metrics are defined")
            largest["discovery"] = max(largest["discovery"], float(np.nanmax(np.abs(new - old))))
    if max(largest.values()) > 1e-4:
        raise AssertionError(f"replay differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True, "test_data_regenerated": True,
              "runtime_checks_rerun_on_all_test_scenes": True, "replay_scenes_per_part": replay_scenes,
              "replay_max_difference": largest, "replay_note": "forecasting NLL compared relative to max(1, |value|)",
              "training": training_check, "verdicts": json.loads((output / "summary.json").read_text())["verdicts"],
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
