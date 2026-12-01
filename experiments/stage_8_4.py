"""Stage 8.4, part 2: acoustic generative imagination and unfamiliar-object generalization (single test evaluation,
statistics, report, verify).

Usage, from the repository root:
  .venv/bin/python experiments/stage_8_4.py --write-protocol
  .venv/bin/python experiments/stage_8_4.py --output results/stage_8_4/<run>            (the single test run)
  .venv/bin/python experiments/stage_8_4.py --pilot --output results/stage_8_4/<pilot>   (power pilot, smoke seed)
  .venv/bin/python experiments/stage_8_4.py --smoke --training results/stage_8_4/<smoke training run>
                                            --output results/stage_8_4/<smoke run>
  .venv/bin/python experiments/stage_8_4.py --finish results/stage_8_4/<run>
  .venv/bin/python experiments/stage_8_4.py --verify results/stage_8_4/<run>

Question: can the Stage 7.7 imagination machinery, run on acoustic evidence, complete the parts of objects that the
sonar never observes? The machinery: generic smoothness (Stage 7.7B), Bayesian inference over the Stage 7.7C grammar
library, a broad sonar network trained on the same shapes, Stage 7.7D verification and Stage 7.7E novelty arbitration.
And how much of what it gets right comes from the evidence, and how much from prior knowledge?

Scenes: src/underwater_sonar_imagination.py acoustic_scene: the seven Stage 7.6 families plus held-out compositions (two
Stage 7.7C grammar shapes per scene from this study's shapes seed, 2-3 parts, never identical to a library or validation
shape) x 2 shapes x 12 pings, south pose, acoustic conditions standard (primary) and degraded. Every predictor reads the
Stage 8.3 shape-agnostic evidence reader's output (or, PRIVILEGED, the true acoustic evidence). Scoring is per true
acoustic region (evaluator-only): the acoustic shadow (primary), categories 3 + 4 inside the dilated box (mechanism), the
shadow outside the box, and the optical strip (descriptive, for Stage 8.5).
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import clean_json, log, pick_device, sha, write_json
from experiments.stage_7_7a import DILATION, FALLBACK, MIN_COUNT, ratio_estimate
from experiments.stage_8_2 import ORACLE, REFERENCE_MODEL, VELOCITY_SETS, predict_sonar
from experiments.stage_8_2_train import load_network
from experiments.stage_8_3 import build_catalogs
from experiments.stage_8_4_train import (
    BOOTSTRAP_SEED_8_4, MANIFEST, SMOKE_SEEDS_8_4, STAGE_7_7C_TRAINING_PROTOCOL, STAGE_8_2_TRAINING, STAGE_8_3_TRAINING,
    TEST_SEED_8_4, TEST_SHAPES_SEED_8_4, TRAINING_PROTOCOL_FILE, check_protected, checkpoint_paths, experience, libraries,
    reader_and_alpha, snapshot_protected, stage_8_2_networks,
)
from src.underwater_arbitration import arbiter_weights, log_prior_trust, novelty_features
from src.underwater_benchmark import STEPS, frozen_polygon_family
from src.underwater_completion import region_sums
from src.underwater_environment import shape_mask
from src.underwater_grammar import grammar_shapes
from src.underwater_memory import estimate_offsets, pixel_categories
from src.underwater_metrics import paired_bootstrap
from src.underwater_multimodal import SONAR_POSES
from src.underwater_retest_v2 import SHIFTED_FAMILIES, discovery_families
from src.underwater_sonar import ACOUSTIC_CONDITIONS, SonarConfig, environment_description
from src.underwater_sonar_imagination import (
    FAMILIES, SOURCE_ORDER, acoustic_scene, calibrated, imagination_features, source_stack,
)
from src.underwater_sonar_perception import LIT, OBSERVED, SHADOW, coverage_map
from src.underwater_sonar_reference import (
    PlacementCatalog, outcome_log_table, perfect_geometry_posteriors, render_test_sequence, surface_completion,
)
from src.underwater_verification import combine, trust_weights, verification_losses

PROTOCOL_FILE = ROOT / "research" / "stage_8_4" / "protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_8_4"
TRAINING_RUN = "results/stage_8_4/20261130_imagination_v1"
PILOT_RUN = "results/stage_8_4/pilot_20261130"          # the power pilot whose pilot.json sets TEST_SCENES
TEST_SCENES = 192           # the power pilot's recommendation (results/stage_8_4/pilot_20261130/pilot.json)
PILOT_SCENES = 24
SMOKE_SCENES = 2
REPLAY_SCENES = 3
WORKERS = 8
CONFIG = SonarConfig()
POSE = SONAR_POSES["south"]
CONDITIONS = ("standard", "degraded")
PRIMARY = "standard"
PAIRS = 3
ANALYSIS_CODE = ("src/underwater_sonar_imagination.py", "experiments/stage_8_4_train.py", "experiments/stage_8_4.py")
FAMILY_GROUPS = {"familiar": ("familiar",), "shape_unfamiliar": ("polygons", "geometry", "combined"),
                 "size_or_motion": ("scale_10", "scale_20", "motion"), "unfamiliar_pooled": SHIFTED_FAMILIES,
                 "all_families": FAMILIES}
SEEDED = ("network", "broad_network", "hybrid", "hybrid_broad", "smooth", "library", "library_familiar",
          "hybrid_broad_perfect", "smooth_perfect", "library_perfect",
          "uniform", "mixture", "fixed_prior", "novelty_gate", "novelty_verified", "arbiter")
LABELS = SEEDED + ("family_oracle",)
DERIVED = ("best_source_by_family",)
PRIVILEGED = ("hybrid_broad_perfect", "smooth_perfect", "library_perfect", "family_oracle", "best_source_by_family")
SOURCE_LABELS = SOURCE_ORDER
REGIONS = ("shadow", "completion", "far_shadow", "strip")
QUANTITIES = ("n_object", "n_free", "sse_object", "sse_free", "hits_object", "hits_free")
FORCING_QUANTITIES = ("diagnostic_frames", "pred_and_completion", "pred_or_completion", "pred_and_truth", "pred_or_truth")
DIAGNOSTICS = ("answer_frames", "relaxed_frames", "mean_novelty", "familiar_gate", "verified_frames", "final_hybrid",
               "final_hybrid_broad", "final_smooth", "final_library", "exact_offsets", "shadow_evidence",
               "shadow_remembered", "shadow_answer", "shadow_other")
FORCING_TEMPLATES = ("square", "triangle")    # Stage 8.2 surface_completion templates, size 15
EXAMPLE_SCENES = (0,)
EXAMPLE_FAMILIES = ("familiar", "geometry", "scale_20", "compositions")
EXAMPLE_FRAMES = (11,)
EXAMPLE_LABELS = ("network", "hybrid_broad", "smooth", "library", "arbiter", "family_oracle")
GAP_LABELS = ("hybrid", "hybrid_broad", "smooth", "library", "arbiter")
RATIO_LABELS = ("hybrid_broad", "smooth", "library", "library_familiar", "arbiter", "library_perfect")
RATIO_GROUPS = ("shape_unfamiliar", "compositions", "size_or_motion", "all_families")
PILOT_RULE = {"candidates": [48, 96, 144, 192, 240],
              "contrasts": ["I1_broad_vs_familiar_network", "I2_library_vs_broad_network", "I3_library_vs_smoothness",
                            "I4_compositions_library_vs_broad_network", "I5_arbiter_vs_fixed_prior"],
              "precision": "1.96 x SD / sqrt(N) <= max(0.25 x |mean|, 0.002), with the pilot's per-scene paired "
                           "differences", "time_cap_minutes": 120,
              "choice": "the smallest candidate meeting the precision rule for all five primary contrasts whose projected "
                        "evaluation time is within the cap; otherwise the largest candidate within the cap; if no "
                        "candidate is within the cap, the smallest candidate (flagged)"}


def _c(cid, first, second, role, group="shape_unfamiliar", region="shadow", condition=PRIMARY, kind="recon"):
    return {"id": cid, "type": kind, "role": role, "first": first, "second": second, "group": group, "region": region,
            "condition": condition, "metric": "brier"}


CONTRASTS = [
    _c("I1_broad_vs_familiar_network", "hybrid_broad", "hybrid",
       "primary: negative = broad shape experience (memory + the network trained on the Stage 7.7C grammar library) "
       "beats memory + the familiar Stage 8.2 network on shape-unfamiliar objects"),
    _c("I2_library_vs_broad_network", "library", "hybrid_broad",
       "primary: negative = explicit Bayesian inference over the library beats the network trained on the same shapes"),
    _c("I3_library_vs_smoothness", "library", "smooth",
       "primary: negative = broad shape knowledge (the library) beats generic smoothness"),
    _c("I4_compositions_library_vs_broad_network", "library", "hybrid_broad",
       "primary: the same as I2 on held-out combinations of the parts", group="compositions"),
    _c("I5_arbiter_vs_fixed_prior", "arbiter", "fixed_prior",
       "primary: negative = the validation-selected novelty rule beats the validation-selected rule without novelty "
       "(each chooses its parameters and whether to verify)", group="all_families"),
    _c("S1_broad_vs_familiar_network_size_or_motion", "hybrid_broad", "hybrid", "secondary", group="size_or_motion"),
    _c("S2_library_vs_broad_network_size_or_motion", "library", "hybrid_broad", "secondary", group="size_or_motion"),
    _c("S3_library_vs_smoothness_size_or_motion", "library", "smooth", "secondary", group="size_or_motion"),
    _c("S4_broad_vs_familiar_network_unfamiliar_pooled", "hybrid_broad", "hybrid", "secondary (the Stage 7.7C pool)",
       group="unfamiliar_pooled"),
    _c("S5_library_vs_broad_network_unfamiliar_pooled", "library", "hybrid_broad", "secondary (the Stage 7.7C pool)",
       group="unfamiliar_pooled"),
    _c("S6_library_vs_smoothness_unfamiliar_pooled", "library", "smooth", "secondary (the Stage 7.7C pool)",
       group="unfamiliar_pooled"),
    _c("S7_compositions_library_vs_smoothness", "library", "smooth", "secondary", group="compositions"),
    _c("S8_compositions_broad_vs_familiar_network", "hybrid_broad", "hybrid", "secondary", group="compositions"),
    _c("S9_familiar_broad_vs_familiar_network", "hybrid_broad", "hybrid",
       "secondary: positive = breadth costs accuracy on familiar shapes", group="familiar"),
    _c("S10_familiar_library_vs_familiar_network", "library", "hybrid", "secondary", group="familiar"),
    _c("S11_arbiter_vs_library", "arbiter", "library", "secondary", group="all_families"),
    _c("S12_arbiter_vs_smoothness", "arbiter", "smooth", "secondary", group="all_families"),
    _c("S13_arbiter_vs_mixture", "arbiter", "mixture", "secondary: novelty against verification alone",
       group="all_families"),
    _c("S14_verification_vs_uniform", "mixture", "uniform",
       "secondary: Stage 7.7D verification against plain averaging (expected null: little is revealed later)",
       group="all_families"),
    _c("S15_verification_on_novelty", "novelty_verified", "novelty_gate", "secondary", group="all_families"),
    _c("S16_library_breadth", "library", "library_familiar",
       "secondary: the same inference with the 4,096 grammar shapes against the familiar square and triangle"),
    _c("S17_evidence_and_motion_cost", "library", "library_perfect",
       "secondary, PRIVILEGED reference: positive = what estimated evidence and motion cost the library"),
    _c("S18_exact_prior_beyond_broad_experience", "library_perfect", "family_oracle",
       "secondary, PRIVILEGED references: positive = what the exact family prior adds beyond broad experience, both with "
       "perfect evidence (the oracle also uses perfect geometry)"),
    _c("S19_broad_vs_familiar_network_degraded", "hybrid_broad", "hybrid", "secondary", condition="degraded"),
    _c("S20_library_vs_broad_network_degraded", "library", "hybrid_broad", "secondary", condition="degraded"),
    _c("S21_arbiter_vs_fixed_prior_degraded", "arbiter", "fixed_prior", "secondary", group="all_families",
       condition="degraded"),
    _c("S22_broad_vs_familiar_network_completion", "hybrid_broad", "hybrid", "secondary (mechanism region)",
       region="completion"),
    _c("S23_library_vs_broad_network_completion", "library", "hybrid_broad", "secondary (mechanism region)",
       region="completion"),
    _c("S24_library_vs_smoothness_completion", "library", "smooth", "secondary (mechanism region)", region="completion"),
    _c("S25_forcing_familiar_vs_broad", "hybrid", "hybrid_broad",
       "secondary: Stage 8.2 forcing statistic (IoU with the familiar surface completion minus IoU with the truth, "
       "shadow, diagnostic frames); positive = the familiar network is pulled further toward a familiar shape",
       kind="forcing"),
]

VERDICT_RULES = {
    "R1": {"contrast": "I1_broad_vs_familiar_network",
           "question": "Does broad shape experience beat the familiar network in the acoustic shadow of shape-unfamiliar "
                       "objects (hybrid_broad - hybrid)?"},
    "R2": {"contrast": "I2_library_vs_broad_network",
           "question": "Does Bayesian inference over the library beat the network trained on the same shapes "
                       "(library - hybrid_broad), shape-unfamiliar objects?"},
    "R3": {"contrast": "I3_library_vs_smoothness",
           "question": "Does the library beat generic smoothness (library - smooth), shape-unfamiliar objects?"},
    "R4": {"contrast": "I4_compositions_library_vs_broad_network",
           "question": "On held-out combinations of the parts, does the library beat the broad network?"},
    "R5": {"contrast": "I5_arbiter_vs_fixed_prior",
           "question": "Does the novelty-gated arbiter beat the best rule without novelty, all eight families?"},
}
WORDING_RULE = ("A claim that a predictor generalizes better to unfamiliar shapes rests on the shape_unfamiliar group and "
                "the compositions family; the size_or_motion group (familiar shapes at another size or with diagonal "
                "motion) and the unfamiliar_pooled group are reported beside them and never stand alone for it.")
CO_HEADLINES = ("removed_shadow_library_shape_unfamiliar", "removed_shadow_hybrid_broad_shape_unfamiliar",
                "arbitration_gap_closed_all_families")


# ----------------------------------------------------------------------------- names and protocol

def instance_names():
    return [f"{label}_{i + 1}" for label in SEEDED for i in range(PAIRS)] + ["family_oracle"]


def members(names, label):
    return [i for i, name in enumerate(names) if name == label or name.rsplit("_", 1)[0] == label]


def training_artifacts(training_run, complete=True):
    """SHA-256 of the checkpoints, calibration, protocol used, dataset digests and the training artifact manifest."""
    folder = ROOT / training_run / "training"
    if complete and not (folder / "training_artifact_sha256.json").is_file():
        raise FileNotFoundError(f"{training_run}: training did not finish (no training_artifact_sha256.json)")
    names = sorted(str(p.relative_to(ROOT)) for p in folder.rglob("*")
                   if p.is_file() and (p.suffix == ".pt" or p.name in ("calibration.json", "training_protocol_used.json",
                                                                       "dataset_sha256.json",
                                                                       "training_artifact_sha256.json")))
    return {name: sha(ROOT / name) for name in names}


def broad_paths(training_run, training):
    """Exactly the broad networks of the training protocol used, in seed order."""
    paths = list(checkpoint_paths(ROOT / training_run / "training", training).values())
    missing = [p.name for p in paths if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"missing broad network checkpoints: {missing}")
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
    if mode != "smoke" and len(broad_paths(training_run, training)) != PAIRS:
        raise AssertionError("the frozen training protocol must train exactly three broad networks")
    pilot = None
    if mode == "test":
        folder = ROOT / PILOT_RUN
        record = json.loads((folder / "pilot.json").read_text())
        if record["recommended_test_scenes"] != TEST_SCENES:
            raise AssertionError("TEST_SCENES differs from the power pilot's recommendation")
        used = json.loads((folder / "protocol_used.json").read_text())
        if used["mode"] != "pilot" or not (folder / "artifact_sha256.json").is_file():
            raise AssertionError("the power pilot is not a finished pilot run")
        if used["training_artifacts_sha256"] != training_artifacts(training_run):
            raise AssertionError("the power pilot used other training artifacts")
        pilot = {"run": PILOT_RUN, "pilot_json_sha256": sha(folder / "pilot.json"),
                 "artifact_manifest_sha256": sha(folder / "artifact_sha256.json"),
                 "recommended_test_scenes": record["recommended_test_scenes"]}
    if mode != "smoke" and not MANIFEST.exists():
        raise FileNotFoundError("the protected-file snapshot of this study is missing")
    seeds = {"test": (TEST_SEED_8_4, TEST_SHAPES_SEED_8_4),
             "pilot": (SMOKE_SEEDS_8_4["pilot"], SMOKE_SEEDS_8_4["pilot_shapes"]),
             "smoke": (SMOKE_SEEDS_8_4["smoke_test"], SMOKE_SEEDS_8_4["smoke_test_shapes"])}[mode]
    settings = {
        "stage": "8.4", "version": 1, "mode": mode, "smoke": mode == "smoke",
        "question": "Can the Stage 7.7 imagination machinery, run on acoustic evidence, complete the parts of objects the "
                    "sonar never observes, and how much of that is evidence and how much prior knowledge?",
        "acoustic_environment": environment_description(CONFIG),
        "test_seed": seeds[0], "compositions_shapes_seed": seeds[1],
        "test_scenes": {"test": TEST_SCENES, "pilot": PILOT_SCENES, "smoke": SMOKE_SCENES}[mode],
        "scenes": "src/underwater_sonar_imagination.py acoustic_scene(seed, index, frozen polygons, held-out shapes): the "
                  "Stage 8.1 scene (seven Stage 7.6 families, one nuisance draw per scene) plus 'compositions', the "
                  "scene's two held-out shapes on the 20 px canvas with cardinal motion; 2 shapes x 12 pings per family",
        "compositions": "src/underwater_grammar.py grammar_shapes(compositions_shapes_seed, 2 x scenes, min_parts=2), "
                        "excluding every Stage 7.7C library and validation shape; scene i shows shapes 2i and 2i + 1",
        "families": {name: {"shapes": ("the scene's pair of the eight frozen Stage 7.6 polygons, cycled by scene index"
                                       if name == "polygons" else list(shapes)), "size": size, "motion": motion}
                     for name, (shapes, size, motion) in discovery_families(0, frozen_polygon_family()).items()},
        "family_groups": {k: list(v) for k, v in FAMILY_GROUPS.items()},
        "wording_rule": WORDING_RULE,
        "pose": {"name": "south", **asdict(POSE)}, "conditions": list(CONDITIONS), "primary_condition": PRIMARY,
        "acoustic_conditions": {name: asdict(ACOUSTIC_CONDITIONS[name]) for name in CONDITIONS},
        "training_run": training_run, "training_artifacts_sha256": training_artifacts(training_run, mode != "smoke"),
        "power_pilot": pilot,
        "stage_8_2_networks": {name: {"path": path, "sha256": digest} for name, (path, digest) in stage_8_2_networks().items()},
        "frozen_inputs_sha256": {
            f"{STAGE_8_3_TRAINING}/memory_fit.json": sha(ROOT / STAGE_8_3_TRAINING / "memory_fit.json"),
            f"{STAGE_8_2_TRAINING}/dataset_sha256.json": sha(ROOT / STAGE_8_2_TRAINING / "dataset_sha256.json"),
            "research/stage_7_7c/training_protocol.json": sha(STAGE_7_7C_TRAINING_PROTOCOL)},
        "protected_manifest_sha256": None if mode == "smoke" else sha(MANIFEST),
        "predictors": {
            "evidence": "the frozen Stage 8.3 shape-agnostic evidence reader and memory alpha; motion estimated causally "
                        "by Stage 7.7A estimate_offsets; Stage 7.7A memory on remembered non-evidence pixels",
            "answer_mask": "non-evidence pixels never evidenced so far, in frames whose memory window holds a "
                           "noise-filtered object cell (Stage 7.7C compositional_features); asserted equal to the "
                           "non-evidence, non-remembered pixels of those frames",
            "network": "the frozen Stage 8.2 temporal (familiar) networks alone (3)",
            "broad_network": "the Stage 8.4 broad networks alone (3)",
            "hybrid": "memory + familiar network (the Stage 8.3 hybrid)",
            "hybrid_broad": "memory + broad network: the base of every broad source outside the answer mask",
            "smooth": "Stage 7.7B harmonic field on the answer mask, isotonic-calibrated; hybrid_broad elsewhere",
            "library": "Stage 7.7C library posterior predictive on the answer mask (validation temperature, isotonic); "
                       "hybrid_broad elsewhere",
            "library_familiar": "the same inference with the familiar square and triangle (size 15) only",
            "hybrid_broad_perfect": "PRIVILEGED: memory of the true acoustic evidence with true motion + broad network",
            "smooth_perfect": "PRIVILEGED: smooth on the true acoustic evidence with true motion",
            "library_perfect": "PRIVILEGED: library on the true acoustic evidence with true motion",
            "uniform": "plain average of the four sources (hybrid, hybrid_broad, smooth, library)",
            "mixture": "Stage 7.7D verified average (uniform prior, eta from calibration)",
            "fixed_prior": "Stage 7.7E control: the validation-selected rule without novelty",
            "novelty_gate": "Stage 7.7E: the validation-selected novelty prior alone",
            "novelty_verified": "Stage 7.7E: the same prior with verification",
            "arbiter": "Stage 7.7E: novelty_gate or novelty_verified, whichever validation selected",
            "family_oracle": "PRIVILEGED Stage 8.2 perfect-geometry family oracle (temporal posterior over the family's "
                             "true templates and motion set; the compositions' catalog is built per scene)",
            "best_source_by_family": "PRIVILEGED, in-sample: per family and condition, the source with the lowest shadow "
                                     "squared error summed over scenes (for the arbitration gap only)",
            "pairs": "instance i pairs familiar network i with broad network i; instances are averaged per scene"},
        "privileged": list(PRIVILEGED),
        "reference_observation_model": REFERENCE_MODEL,
        "regions": {"shadow": "PRIMARY: pixels wholly in the true acoustic shadow (Stage 8.2 acoustic_regions)",
                    "completion": "mechanism: categories 3 + 4 (first evidenced later, never evidenced) of Stage 7.7A "
                                  "pixel_categories on the true acoustic evidence (observed or wholly lit), dilation "
                                  f"{DILATION}, true positions",
                    "far_shadow": "shadow pixels outside the dilated box",
                    "strip": "descriptive: pixels hidden from the camera by the Stage 7.1 strip (for Stage 8.5)"},
        "metrics": {"brier": "PRIMARY: plain Brier (proper)",
                    "forcing": "Stage 8.2: IoU(prediction >= 0.5, familiar surface completion) - IoU(prediction >= 0.5, "
                               "truth) inside the shadow on diagnostic frames (an observed object pixel and an object "
                               "pixel in shadow), ratios of sums per scene and family",
                    "removed_share": "ratio of sums: (SSE hybrid - SSE predictor) / (SSE hybrid - SSE family oracle) in "
                                     "the shadow, pooled over the group's families and the scenes; on families where the "
                                     "oracle is about exact it reduces to the error removed relative to the hybrid; the "
                                     "Stage 7.7C value (0.70, strip region, an oracle with real error) is context only",
                    "arbitration_gap": "(SSE uniform - SSE arbiter) / (SSE uniform - SSE best_source_by_family), all "
                                       "families, shadow",
                    "generalization_gap": "descriptive, per predictor: per scene (Brier - oracle Brier) on "
                                          "shape_unfamiliar minus the same on familiar, shadow, standard"},
        "aggregation": "per scene, family, condition and predictor instance: sums over the family's two shapes and 12 "
                       "frames, then ratios; instances averaged per scene; groups = mean of their families per scene; "
                       "scenes are the bootstrap unit",
        "bootstrap": {"replicates": 2000, "seed": BOOTSTRAP_SEED_8_4, "interval": "95% percentile, scene-paired"},
        "contrasts": CONTRASTS, "verdict_rules": VERDICT_RULES,
        "verdict_rule": "supported if the 95% interval lies below 0, contradicted if above 0, otherwise inconclusive",
        "co_headlines": list(CO_HEADLINES), "pilot_rule": PILOT_RULE,
        "evaluation_device": "mps (networks; required for pilot and test runs and their verifies); numpy CPU otherwise",
        "replay": {"scenes": REPLAY_SCENES, "relative_tolerance": 1e-6},
        "visualization": {"scenes": list(EXAMPLE_SCENES), "families": list(EXAMPLE_FAMILIES),
                          "frames": list(EXAMPLE_FRAMES), "labels": list(EXAMPLE_LABELS)},
        "known_caveats": [
            "scale_20: the beam spreads the 20 px front to a 22-23 px bounding box, wider than the 20 px canvas, so every "
            "scale_20 frame searches every placement (Stage 7.7C relaxation); on the feasibility smoke seed its novelty "
            "was about 0 (familiar -3.4, other unfamiliar families +15 to +100). Predicted before the run: the gate leans "
            "toward the familiar network on scale_20. Cause, by the evidence model: a familiar shape that is too small "
            "only misses near cells (about 1.3 each), one that is too large covers lit cells (about 2.9 each)",
            "the gates are fitted on a quarter-familiar mix of grammar and familiar validation shapes; validation holds "
            "no 20 px familiar-shaped episodes and no out-of-grammar shapes",
            "verification is expected to add little: a translating object shows a fixed sonar the same face (Stage 8.3), "
            "so few hidden cells are revealed later",
            "the family oracle is about exact on shape_unfamiliar and compositions (feasibility probe), so removed shares "
            "there are error reductions relative to the hybrid",
            "a 2D physical sonar approximation, not calibrated; tall opaque objects; pixelated geometry",
            "categories and regions use the true acoustic evidence (evaluator-only); no multiplicity correction"],
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
        "training_protocol_sha256": None if mode == "smoke" else sha(TRAINING_PROTOCOL_FILE),
    }
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    write_json(PROTOCOL_FILE, protocol_settings("test"))
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


# ----------------------------------------------------------------------------- evaluation

def held_out_exclusions(library, validation):
    return {s.tobytes() for s in library} | {s.tobytes() for s in validation}


def compositions_shapes(settings, library, validation):
    """Held-out compositions: two per scene, 2-3 parts, never identical to a library or validation shape."""
    return grammar_shapes(settings["compositions_shapes_seed"], 2 * settings["test_scenes"], min_parts=2,
                          exclude=held_out_exclusions(library, validation))[0]


def evaluation_context(settings, pool, device):
    folder = ROOT / settings["training_run"] / "training"
    calibration = json.loads((folder / "calibration.json").read_text())
    training = json.loads((folder / "training_protocol_used.json").read_text())
    reader, alpha = reader_and_alpha()
    if alpha != calibration["alpha"]:
        raise AssertionError("the memory alpha differs from the calibration's")
    familiar = [load_network(ROOT / path, device)[0] for path, _ in stage_8_2_networks().values()]
    paths = broad_paths(settings["training_run"], training)
    if len(paths) not in ((1, PAIRS) if settings["smoke"] else (PAIRS,)):
        raise AssertionError("unexpected number of broad networks")
    broad = [load_network(p, device)[0] for p in paths]
    while len(broad) < PAIRS:                 # smoke runs train one broad network; reuse it so the layout is fixed
        broad.append(broad[0])
    library, validation = experience()
    return {"familiar": familiar, "broad": broad, "reader": reader, "alpha": alpha, "calibration": calibration,
            "libs": libraries(library), "held_out": compositions_shapes(settings, library, validation),
            "catalogs": build_catalogs(pool), "table": outcome_log_table(CONFIG, **REFERENCE_MODEL), "pool": pool,
            "device": device, "polygons": frozen_polygon_family(), "coverage": coverage_map(POSE, CONFIG),
            "forcing_templates": np.stack([shape_mask(name, 15) for name in FORCING_TEMPLATES])}


def oracle_posterior(catalog, outcomes, table, motion, chosen=None):
    """PRIVILEGED Stage 8.2 temporal perfect-geometry posterior occupancy [T, 64, 64]."""
    return perfect_geometry_posteriors(catalog, outcomes, table, motion, chosen, frame_only=False, off_mass=False)[1]


def exact_offsets(offsets, anchored, positions):
    """Share of anchored frames whose estimated offset equals the true displacement since the anchor frame."""
    first = np.nonzero(anchored)[0]
    if not len(first):
        return np.nan
    return float((offsets[first] == positions[first] - positions[first[0]]).all(1).mean())


def scene_evaluation(settings, scene, context, keep_examples=False):
    libs, calibration, pool, device, coverage = (context[k] for k in ("libs", "calibration", "pool", "device", "coverage"))
    priors, gate, eta = calibration["priors"], calibration["gate"], calibration["eta"]["eta"]
    fixed = gate["fixed_prior"]
    names = instance_names()
    families, templates, latents = acoustic_scene(settings["test_seed"], scene, context["polygons"], context["held_out"],
                                                  CONFIG)
    sequences = [(f, s, shape, latent) for f in FAMILIES for s, (shape, latent) in enumerate(latents[f])]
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
    shape_out = (count, len(CONDITIONS), STEPS, 64, 64)
    familiar_out = [predict_sonar(m, flat, coverage, device).reshape(shape_out) for m in context["familiar"]]
    broad_out = [predict_sonar(m, flat, coverage, device).reshape(shape_out) for m in context["broad"]]
    composition_catalog = PlacementCatalog({n: templates[n] for n in families["compositions"][0]}, POSE, CONFIG,
                                           VELOCITY_SETS, mapper=pool.map)
    library_grid = {"library": (libs["library"], (priors["library"]["tau"],)),
                    "library_familiar": (libs["library_familiar"], (priors["library_familiar"]["tau"],))}
    perfect_grid = {"library": (libs["library"], (priors["library_perfect"]["tau"],))}
    recon = np.zeros((len(FAMILIES), 2, len(CONDITIONS), len(names), len(REGIONS), len(QUANTITIES)))
    forcing = np.zeros((len(FAMILIES), 2, len(CONDITIONS), len(names), len(FORCING_QUANTITIES)))
    diagnostics = np.full((len(FAMILIES), 2, len(CONDITIONS), len(DIAGNOSTICS)), np.nan)
    examples = {}
    always = np.ones(STEPS, dtype=bool)
    for k, (family, s, shape, latent) in enumerate(sequences):
        f = FAMILIES.index(family)
        truth = np.asarray(latent.occupancy, dtype=bool)
        positions = np.array([[state.row, state.col] for state in latent.states])
        codes, outcomes = rendered[k]["regions"]["south"], rendered[k]["outcomes"]["south"]
        true_evidence = (codes == OBSERVED) | (codes == LIT)
        categories = pixel_categories(positions, families[family][1], true_evidence, DILATION)
        shadow = codes == SHADOW
        regions = np.stack([shadow, (categories == 3) | (categories == 4), shadow & (categories == 0),
                            ~np.asarray(latent.masks, dtype=bool)])
        completion = surface_completion(codes == OBSERVED, codes == LIT, context["forcing_templates"])
        diagnostic = (codes == OBSERVED).any((1, 2)) & (truth & shadow).any((1, 2))
        d = shadow & diagnostic[:, None, None]
        if family == "compositions":
            oracle = oracle_posterior(composition_catalog, outcomes, context["table"], families[family][2])
        else:
            catalog_name, motion = ORACLE[family]
            catalog = context["catalogs"][catalog_name]
            oracle = oracle_posterior(catalog, outcomes, context["table"], motion,
                                      [catalog.names.index(n) for n, _ in latents[family]])
        q = np.where(true_evidence, truth, False).astype(np.float64)
        memory_p, remembered_p, features_p = imagination_features(q, true_evidence, positions, always, context["alpha"],
                                                                  perfect_grid, FALLBACK, MIN_COUNT)
        smooth_p = calibrated(features_p, "smooth", priors, "smooth_perfect")
        library_p = calibrated(features_p, "library", priors, "library_perfect")
        for c, condition in enumerate(CONDITIONS):
            p, evidence = context["reader"].read(features[k, c], coverage, POSE)
            offsets, anchored = estimate_offsets(p, evidence)
            memory, remembered, feats = imagination_features(p, evidence, offsets, anchored, context["alpha"],
                                                             library_grid, FALLBACK, MIN_COUNT)
            unknown = feats["unknown"]
            smooth = calibrated(feats, "smooth", priors)
            library = calibrated(feats, "library", priors)
            library_familiar = calibrated(feats, "library_familiar", priors)
            novelty, novelty_frames = novelty_features(p, evidence, offsets, anchored, context["alpha"], libs["library"],
                                                       libs["library_familiar"], calibration["novelty_tau"])
            log_prior = log_prior_trust(novelty, gate["a"], gate["b"], gate["epsilon"])
            prior = np.exp(log_prior)
            log_fixed = log_prior_trust(np.zeros_like(novelty), fixed["a"], 0., fixed["epsilon"])
            preds, finals = {"family_oracle": oracle}, []
            for i in range(PAIRS):
                familiar_i = familiar_out[i][k, c].astype(np.float64)
                broad_i = broad_out[i][k, c].astype(np.float64)
                sources = source_stack(memory, remembered, unknown, familiar_i, broad_i, smooth, library)
                losses, counts = verification_losses(p, evidence, offsets, anchored, sources)
                verified_weights = arbiter_weights(log_prior, losses, eta)
                weights = verified_weights if gate["verification"] else prior
                base_p = np.where(remembered_p, memory_p, broad_i)
                j = i + 1
                preds.update({
                    f"network_{j}": familiar_i, f"broad_network_{j}": broad_i, f"hybrid_{j}": sources[0],
                    f"hybrid_broad_{j}": sources[1], f"smooth_{j}": sources[2], f"library_{j}": sources[3],
                    f"library_familiar_{j}": np.where(unknown, library_familiar, sources[1]),
                    f"hybrid_broad_perfect_{j}": base_p,
                    f"smooth_perfect_{j}": np.where(features_p["unknown"], smooth_p, base_p),
                    f"library_perfect_{j}": np.where(features_p["unknown"], library_p, base_p),
                    f"uniform_{j}": sources.mean(0), f"mixture_{j}": combine(sources, trust_weights(losses, eta)),
                    f"fixed_prior_{j}": combine(sources, arbiter_weights(log_fixed, losses,
                                                                         eta if fixed["verification"] else 0.)),
                    f"novelty_gate_{j}": combine(sources, prior), f"novelty_verified_{j}": combine(sources, verified_weights),
                    f"arbiter_{j}": combine(sources, weights)})
                finals.append(weights[-1])
            for g, name in enumerate(names):
                prediction = preds[name]
                recon[f, s, c, g] = region_sums(prediction, truth, regions)
                predicted = prediction >= .5
                forcing[f, s, c, g] = [diagnostic.sum(), (predicted & completion & d).sum(),
                                       ((predicted | completion) & d).sum(), (predicted & truth & d).sum(),
                                       ((predicted | truth) & d).sum()]
            answer = feats["answer"]
            split = np.array([(shadow & evidence).sum(), (shadow & remembered).sum(), (shadow & unknown).sum(),
                              (shadow & ~evidence & ~remembered & ~unknown).sum()], dtype=float)
            diagnostics[f, s, c] = [
                answer.mean(), feats["relaxed_library"][answer].mean() if answer.any() else np.nan,
                novelty[novelty_frames].mean() if novelty_frames.any() else np.nan, prior[:, 0].mean(),
                (counts[:, 1] >= 1).mean(), *np.mean(finals, axis=0), exact_offsets(offsets, anchored, positions),
                *(split / split.sum() if split.sum() else np.full(4, np.nan))]
            if keep_examples and family in EXAMPLE_FAMILIES and condition == PRIMARY:
                key = f"scene{scene}_{family}_{shape}"
                t = list(EXAMPLE_FRAMES)
                examples.update({f"{key}_max": features[k, c][t][..., 1], f"{key}_truth": truth[t],
                                 f"{key}_codes": codes[t], f"{key}_novelty": novelty, f"{key}_gate": prior[:, 0]})
                for label in EXAMPLE_LABELS:
                    examples[f"{key}_{label}"] = preds[label if label == "family_oracle" else f"{label}_1"][t]
    return ({"recon": recon, "forcing": forcing, "diagnostics": diagnostics}, digest.hexdigest(), examples)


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
    raw.update(predictors=np.array(instance_names()), families=np.array(FAMILIES), conditions=np.array(CONDITIONS),
               regions=np.array(REGIONS), quantities=np.array(QUANTITIES),
               forcing_quantities=np.array(FORCING_QUANTITIES), diagnostic_names=np.array(DIAGNOSTICS))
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


def recon_metric(block, metric):
    n_obj, n_free, sse_obj, sse_free, hits_obj, hits_free = (block[..., i] for i in range(len(QUANTITIES)))
    if metric == "brier":
        return ratio(sse_obj + sse_free, n_obj + n_free)
    if metric == "balanced_brier":
        return .5 * (ratio(sse_obj, n_obj) + ratio(sse_free, n_free))
    if metric == "recall":
        return ratio(hits_obj, n_obj)
    if metric == "false_positive_rate":
        return ratio(hits_free, n_free)
    raise ValueError(metric)


def sse_sums(raw):
    """Squared-error sums [N, F, C, labels, R], instances averaged (labels = LABELS)."""
    names = list(raw["predictors"])
    sse = (raw["recon"][..., 2] + raw["recon"][..., 3]).sum(2)                       # [N, F, C, P, R]
    return np.stack([nanmean(sse[:, :, :, members(names, label)], axis=3) for label in LABELS], 3)


def best_sources(raw):
    """PRIVILEGED, in-sample: per family and condition, the source with the lowest shadow SSE summed over scenes."""
    totals = sse_sums(raw)[..., REGIONS.index("shadow")].sum(0)                     # [F, C, labels]
    columns = [LABELS.index(label) for label in SOURCE_LABELS]
    return {family: {condition: SOURCE_LABELS[int(np.argmin(totals[f, c, columns]))]
                     for c, condition in enumerate(CONDITIONS)} for f, family in enumerate(FAMILIES)}


def family_label(label, family, condition, choice):
    return choice[family][condition] if label == "best_source_by_family" else label


def recon_values(raw, label, group, condition, region, metric, choice):
    names = list(raw["predictors"])
    c, r = CONDITIONS.index(condition), REGIONS.index(region)
    per_family = []
    for family in FAMILY_GROUPS.get(group, (group,)):
        f = FAMILIES.index(family)
        idx = members(names, family_label(label, family, condition, choice))
        block = raw["recon"][:, f, :, c][:, :, idx, r].sum(1)                         # [N, members, Q]
        per_family.append(nanmean(recon_metric(block, metric), axis=1))
    return nanmean(np.stack(per_family), axis=0)


def forcing_values(raw, label, group, condition):
    names = list(raw["predictors"])
    idx, c = members(names, label), CONDITIONS.index(condition)
    per_family = []
    for family in FAMILY_GROUPS.get(group, (group,)):
        s = raw["forcing"][:, FAMILIES.index(family), :, c][:, :, idx].sum(1)         # [N, members, F]
        per_family.append(nanmean(ratio(s[..., 1], s[..., 2]) - ratio(s[..., 3], s[..., 4]), axis=1))
    return nanmean(np.stack(per_family), axis=0)


def contrast_differences(raw, spec, choice):
    if spec["type"] == "recon":
        a = recon_values(raw, spec["first"], spec["group"], spec["condition"], spec["region"], spec["metric"], choice)
        b = recon_values(raw, spec["second"], spec["group"], spec["condition"], spec["region"], spec["metric"], choice)
    elif spec["type"] == "forcing":
        a = forcing_values(raw, spec["first"], spec["group"], spec["condition"])
        b = forcing_values(raw, spec["second"], spec["group"], spec["condition"])
    else:
        raise ValueError(spec["type"])
    return a - b, a, b


def contrast_result(raw, settings, spec, choice):
    difference, a, b = contrast_differences(raw, spec, choice)
    boot = settings["bootstrap"]
    return {**spec, **paired_bootstrap(difference, boot["replicates"], boot["seed"]),
            "first_mean": summary_mean(a)["mean"], "second_mean": summary_mean(b)["mean"]}


def verdicts(contrasts):
    by_id = {c["id"]: c for c in contrasts}
    out = {}
    for key, rule in VERDICT_RULES.items():
        c = by_id[rule["contrast"]]
        low, high = c["low"], c["high"]
        out[key] = ("undefined" if low is None else "supported" if high < 0 else "contradicted" if low > 0
                    else "inconclusive")
    return out


def ratio_results(raw, settings, choice):
    """Removed shares and the arbitration gap (ratios of sums over the group's families and the scenes)."""
    sse = sse_sums(raw)[..., REGIONS.index("shadow")]                                # [N, F, C, labels]
    c = CONDITIONS.index(PRIMARY)
    boot = settings["bootstrap"]

    def pooled(label, group):
        fams = FAMILY_GROUPS.get(group, (group,))
        return np.stack([sse[:, FAMILIES.index(f), c, LABELS.index(family_label(label, f, PRIMARY, choice))]
                         for f in fams], 1).sum(1)

    def estimate(numerator, denominator):
        """Stage 7.7A ratio_estimate, with its denominator interval made relative to the observed denominator: the
        summary holds no raw squared-error sum (such a number could match a seed literal)."""
        result = ratio_estimate(numerator, denominator, boot["replicates"], boot["seed"])
        total = float(denominator.sum())
        low, high = result.pop("denominator_interval")
        result["denominator_interval_relative"] = [low / total, high / total] if total else None
        return result

    out = {}
    for group in RATIO_GROUPS:
        hybrid, oracle = pooled("hybrid", group), pooled("family_oracle", group)
        for label in RATIO_LABELS:
            out[f"removed_shadow_{label}_{group}"] = {
                **estimate(hybrid - pooled(label, group), hybrid - oracle),
                "meaning": f"share of the hybrid's shadow excess over the family oracle removed by {label}, {group}"}
    uniform = pooled("uniform", "all_families")
    out["arbitration_gap_closed_all_families"] = {
        **estimate(uniform - pooled("arbiter", "all_families"), uniform - pooled("best_source_by_family", "all_families")),
        "meaning": "share of the gap between plain averaging and the PRIVILEGED per-family best source that the arbiter "
                   "closes, all eight families"}
    return out


def gap_results(raw, settings, choice):
    """Descriptive generalization gap per predictor: (Brier - oracle) shape_unfamiliar minus the same on familiar."""
    boot, out = settings["bootstrap"], {}
    for label in GAP_LABELS:
        def excess(group):
            return (recon_values(raw, label, group, PRIMARY, "shadow", "brier", choice)
                    - recon_values(raw, "family_oracle", group, PRIMARY, "shadow", "brier", choice))
        out[label] = paired_bootstrap(excess("shape_unfamiliar") - excess("familiar"), boot["replicates"], boot["seed"])
    return out


def summarize(raw, settings):
    choice = best_sources(raw)
    groups = list(FAMILIES) + [g for g in FAMILY_GROUPS if g not in FAMILIES]
    labels = LABELS + DERIVED
    tables = {group: {condition: {label: {region: {metric: summary_mean(recon_values(raw, label, group, condition, region,
                                                                                    metric, choice))["mean"]
                                                   for metric in ("brier", "balanced_brier", "recall",
                                                                  "false_positive_rate")}
                                          for region in REGIONS} for label in labels}
                          for condition in CONDITIONS} for group in groups}
    forcing = {group: {condition: {label: summary_mean(forcing_values(raw, label, group, condition))["mean"]
                                   for label in LABELS} for condition in CONDITIONS} for group in groups}
    diag = raw["diagnostics"]                                                         # [N, F, 2, C, D]
    diagnostics = {family: {condition: {name: summary_mean(diag[:, f, :, c, d].ravel())["mean"]
                                        for d, name in enumerate(DIAGNOSTICS)}
                            for c, condition in enumerate(CONDITIONS)} for f, family in enumerate(FAMILIES)}
    contrasts = [contrast_result(raw, settings, spec, choice) for spec in CONTRASTS]
    summary = {"brier": tables, "forcing": forcing, "diagnostics": diagnostics, "contrasts": contrasts,
               "ratios": ratio_results(raw, settings, choice), "generalization_gap": gap_results(raw, settings, choice),
               "best_source_by_family": choice, "verdicts": verdicts(contrasts), "scenes": int(raw["recon"].shape[0])}
    return clean_json(summary)


def pilot_recommendation(raw, settings, seconds_per_scene):
    candidates, recommendation, details = PILOT_RULE["candidates"], None, {}
    choice = best_sources(raw)
    for cid in PILOT_RULE["contrasts"]:
        d, _, _ = contrast_differences(raw, next(c for c in CONTRASTS if c["id"] == cid), choice)
        d = d[np.isfinite(d)]
        details[cid] = {"mean": float(d.mean()), "sd": float(d.std(ddof=1)), "scenes": int(len(d))}
    within_cap = [n for n in candidates if n * seconds_per_scene / 60 <= PILOT_RULE["time_cap_minutes"]]
    for n in within_cap:
        if all(1.96 * v["sd"] / np.sqrt(n) <= max(.25 * abs(v["mean"]), .002) for v in details.values()):
            recommendation = n
            break
    if recommendation is None:
        recommendation = within_cap[-1] if within_cap else candidates[0]
    return {"rule": PILOT_RULE, "contrasts": details, "seconds_per_scene": seconds_per_scene,
            "projected_minutes": {str(n): n * seconds_per_scene / 60 for n in candidates},
            "time_cap_exceeded_by_every_candidate": not within_cap, "recommended_test_scenes": recommendation}


# ----------------------------------------------------------------------------- figures and report

FIGURE_LABELS = ("hybrid", "hybrid_broad", "smooth", "library", "arbiter", "family_oracle")


def make_figures(output, examples, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    keys = sorted({k.rsplit("_max", 1)[0] for k in examples if k.endswith("_max")},
                  key=lambda k: (EXAMPLE_FAMILIES.index(next(f for f in EXAMPLE_FAMILIES if f"_{f}_" in f"{k}_")), k))
    if keys:
        rows = [(key, i) for key in keys for i in range(len(EXAMPLE_FRAMES))]
        columns = ("input (max channel)", "truth") + tuple(
            f"{label} (PRIV.)" if label == "family_oracle" else label for label in EXAMPLE_LABELS)
        fig, axes = plt.subplots(len(rows), len(columns), figsize=(2.1 * len(columns), 2.2 * len(rows)), squeeze=False)
        for r, (key, i) in enumerate(rows):
            images = [examples[f"{key}_max"][i], examples[f"{key}_truth"][i]] + [examples[f"{key}_{label}"][i]
                                                                               for label in EXAMPLE_LABELS]
            for col, image in enumerate(images):
                ax = axes[r, col]
                ax.imshow(image, cmap="gray" if col == 0 else "viridis", vmin=0, vmax=1, interpolation="nearest")
                if col > 0:
                    ax.contour(examples[f"{key}_codes"][i] == SHADOW, levels=[.5], colors="white", linewidths=.6)
                ax.set_xticks([])
                ax.set_yticks([])
                if r == 0:
                    ax.set_title(columns[col], fontsize=8)
            frame = EXAMPLE_FRAMES[i]
            axes[r, 0].set_ylabel(f"{key.split('_', 1)[1]}\nframe {frame}, novelty "
                                  f"{examples[f'{key}_novelty'][frame]:+.1f}\nfamiliar trust "
                                  f"{examples[f'{key}_gate'][frame]:.2f}", fontsize=7)
        fig.suptitle("Stage 8.4 imagination examples, test scene 0 (standard condition; white line: true acoustic shadow)",
                     fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, .96))
        fig.savefig(output / "examples.png", dpi=110)
        plt.close(fig)
    brier = summary["brier"]
    fig, axes = plt.subplots(1, 2, figsize=(16, 4.5))
    for ax, condition in zip(axes, CONDITIONS):
        for i, label in enumerate(FIGURE_LABELS):
            values = [brier[f][condition][label]["shadow"]["brier"] for f in FAMILIES]
            ax.bar(np.arange(len(FAMILIES)) + (i - len(FIGURE_LABELS) / 2 + .5) * .13,
                   [np.nan if v is None else v for v in values], width=.13,
                   label=f"{label} (PRIV.)" if label == "family_oracle" else label)
        ax.set_xticks(np.arange(len(FAMILIES)))
        ax.set_xticklabels(FAMILIES, rotation=20, fontsize=8)
        ax.set_ylabel("shadow Brier")
        ax.set_title(f"acoustic shadow, {condition}")
        ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(output / "shadow_brier.png", dpi=110)
    plt.close(fig)
    diag = summary["diagnostics"]
    fig, axes = plt.subplots(1, 2, figsize=(14, 4))
    for ax, name, title in zip(axes, ("mean_novelty", "familiar_gate"),
                               ("mean novelty (log Bayes factor, broad - familiar)", "prior trust in the familiar network")):
        for c, condition in enumerate(CONDITIONS):
            values = [diag[f][condition][name] for f in FAMILIES]
            ax.bar(np.arange(len(FAMILIES)) + (c - .5) * .35, [np.nan if v is None else v for v in values], width=.35,
                   label=condition)
        ax.set_xticks(np.arange(len(FAMILIES)))
        ax.set_xticklabels(FAMILIES, rotation=20, fontsize=8)
        ax.set_title(title, fontsize=9)
        ax.axhline(0, color="black", linewidth=.5)
        ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(output / "novelty.png", dpi=110)
    plt.close(fig)
    ratios = summary["ratios"]
    fig, ax = plt.subplots(figsize=(11, 4))
    for g, group in enumerate(RATIO_GROUPS):
        for i, label in enumerate(RATIO_LABELS):
            entry = ratios[f"removed_shadow_{label}_{group}"]
            x = g + (i - len(RATIO_LABELS) / 2 + .5) * .13
            value = np.nan if entry["estimate"] is None else entry["estimate"]
            ax.bar(x, value, width=.13, color=f"C{i}", label=label if g == 0 else None)
            if entry["low"] is not None:
                ax.plot([x, x], [entry["low"], entry["high"]], color="black", linewidth=.8)
    ax.set_xticks(np.arange(len(RATIO_GROUPS)))
    ax.set_xticklabels(RATIO_GROUPS)
    ax.axhline(0, color="black", linewidth=.5)
    ax.set_ylabel("share of the hybrid's shadow excess removed")
    ax.set_title("removed share (standard; library_perfect is PRIVILEGED)", fontsize=9)
    ax.legend(fontsize=7, ncol=3)
    fig.tight_layout()
    fig.savefig(output / "removed_share.png", dpi=110)
    plt.close(fig)


def fmt(value, digits=4):
    return "n/a" if value is None else f"{value:+.{digits}f}" if digits else str(value)


def interval(entry, digits=4):
    if entry.get("low") is None:
        return "n/a"
    return f"{entry['mean']:+.{digits}f} [{entry['low']:+.{digits}f}, {entry['high']:+.{digits}f}]"


def tag(label):
    """A table label, marked when the predictor or ratio is PRIVILEGED."""
    privileged = label in PRIVILEGED or any(f"_{p}_" in f"_{label}_" for p in PRIVILEGED) or label.startswith(
        "arbitration_gap")
    return f"{label} (PRIV.)" if privileged else label


def write_report(output, summary, settings, info):
    lines = [f"# Stage 8.4 report ({settings['mode']})", "",
             f"Scenes: {summary['scenes']}; device {info['device']}; protected files verified: "
             f"{info['protected'].get('verified_files')}.", "", "## Verdicts", ""]
    for key, rule in VERDICT_RULES.items():
        c = next(x for x in summary["contrasts"] if x["id"] == rule["contrast"])
        lines.append(f"- **{key}** ({rule['contrast']}): **{summary['verdicts'][key]}**, {interval(c)}. {rule['question']}")
    lines += ["", f"Wording rule (frozen): {WORDING_RULE}", "",
              "No correction for multiplicity is applied across the 5 primary and 25 secondary contrasts. "
              "(PRIV.) marks privileged predictors, and ratios that compare a privileged predictor or the privileged "
              "per-family best source; every removed share is normalized by the PRIVILEGED family oracle.", "",
              "## Contrasts (first - second; scene-paired 95% intervals)",
              "", "| id | role | first | second | group | region | condition | first mean | second mean | difference |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for c in summary["contrasts"]:
        lines.append(f"| {c['id']} | {c['role'].split(':')[0]} | {tag(c['first'])} | {tag(c['second'])} | {c['group']} | "
                     f"{c['region']} | {c['condition']} | {fmt(c['first_mean'])} | {fmt(c['second_mean'])} | "
                     f"{interval(c)} |")
    lines += ["", "## Ratios of sums (standard, shadow)", "", "| ratio | estimate | 95% interval | estimable |",
              "|---|---|---|---|"]
    for name, r in summary["ratios"].items():
        span = "n/a" if r["low"] is None else f"[{r['low']:.3f}, {r['high']:.3f}]"
        lines.append(f"| {tag(name)} | {'n/a' if r['estimate'] is None else format(r['estimate'], '.3f')} | {span} | "
                     f"{r['estimable']} |")
    lines += ["", "## Shadow Brier by family (standard)", "",
              "| family | " + " | ".join(tag(label) for label in LABELS + DERIVED) + " |",
              "|---|" + "---|" * len(LABELS + DERIVED)]
    for group in list(FAMILIES) + [g for g in FAMILY_GROUPS if g not in FAMILIES]:
        row = [summary["brier"][group][PRIMARY][label]["shadow"]["brier"] for label in LABELS + DERIVED]
        lines.append(f"| {group} | " + " | ".join("n/a" if v is None else f"{v:.4f}" for v in row) + " |")
    lines += ["", "## Generalization gap (descriptive): (Brier - oracle) shape_unfamiliar minus familiar", ""]
    for label, g in summary["generalization_gap"].items():
        lines.append(f"- {label}: {interval(g)}")
    lines += ["", "## Forcing statistic (shadow, diagnostic frames, standard)", "",
              "| group | " + " | ".join(tag(label) for label in FIGURE_LABELS) + " |", "|---|" + "---|" * len(FIGURE_LABELS)]
    for group in ("familiar", "shape_unfamiliar", "size_or_motion", "compositions"):
        row = [summary["forcing"][group][PRIMARY][label] for label in FIGURE_LABELS]
        lines.append(f"| {group} | " + " | ".join("n/a" if v is None else f"{v:+.3f}" for v in row) + " |")
    lines += ["", "## Diagnostics (means over sequences)", "", "| family | condition | " + " | ".join(DIAGNOSTICS) + " |",
              "|---|---|" + "---|" * len(DIAGNOSTICS)]
    for family in FAMILIES:
        for condition in CONDITIONS:
            row = summary["diagnostics"][family][condition]
            lines.append(f"| {family} | {condition} | " + " | ".join("n/a" if row[n] is None else f"{row[n]:.3f}"
                                                                     for n in DIAGNOSTICS) + " |")
    lines += ["", f"PRIVILEGED per-family best source (in-sample): {json.dumps(summary['best_source_by_family'])}", "",
              "Figures: examples.png, shadow_brier.png, novelty.png, removed_share.png.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run, finish, verify

def run(output, mode, training_run=None):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_8_4") from None
    if any((output / name).exists() for name in ("raw_metrics.npz", "summary.json")):
        raise FileExistsError("this run folder was already evaluated")
    settings = protocol_settings(mode, training_run)
    if mode == "test":
        if not PROTOCOL_FILE.exists() or json.loads(PROTOCOL_FILE.read_text()) != settings:
            raise AssertionError("settings differ from the frozen protocol (or it is missing)")
        if not MANIFEST.exists():
            raise FileNotFoundError("take the protected-file snapshot first (experiments/stage_8_4_train.py "
                                    "--snapshot-protected)")
        for other in RESULTS_DIR.rglob("protocol_used.json"):
            if other.parent != output and json.loads(other.read_text())["mode"] == "test":
                raise FileExistsError(f"the test set was already run (or attempted) in {other.parent.name}")
    if MANIFEST.exists():
        check_protected()
    output.mkdir(parents=True, exist_ok=True)
    log_path = output / "execution.log"
    attempt = 1
    if (output / "protocol_used.json").exists():
        log("RESTART: an earlier attempt ended before writing raw metrics", log_path)
        if (output / "environment.json").exists():
            attempt = json.loads((output / "environment.json").read_text()).get("attempt", 1) + 1
    write_json(output / "protocol_used.json", settings)
    device = pick_device()
    if mode != "smoke" and device.type != "mps":
        raise RuntimeError(f"pilot and test runs evaluate on mps, not {device.type}")
    write_json(output / "environment.json", {
        "python": platform.python_version(), "machine": platform.machine(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": sha(PROTOCOL_FILE) if mode == "test" else None,
        "attempt": attempt, "attempt_note": "attempts after the first restarted a run that wrote no raw metrics"})
    log(f"Stage 8.4 evaluation -> {output} (mode={mode}, device={device}, attempt {attempt})", log_path)
    with get_context("spawn").Pool(WORKERS) as pool:
        started = time.time()
        context = evaluation_context(settings, pool, device)
        log(f"models, libraries, held-out shapes and perfect-geometry catalogs ready ({time.time() - started:.0f} s)",
            log_path)
        raw, digests, examples, seconds = evaluate(settings, context, log_path)
    np.savez_compressed(output / "examples.npz", **examples)
    write_json(output / "dataset_sha256.json", {"per_scene": digests,
                                                "all": hashlib.sha256("".join(digests).encode()).hexdigest()})
    write_json(output / "timing.json", {"evaluation_seconds": seconds, "seconds_per_scene": seconds / len(digests)})
    np.savez_compressed(output / "raw_metrics.npz", **raw)        # last: its presence marks a completed evaluation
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
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log",
                                                                                   ".DS_Store")})
    log(f"done: {summary['verdicts']}", output / "execution.log")


def scene_digest(settings, scene, context):
    _, _, latents = acoustic_scene(settings["test_seed"], scene, context["polygons"], context["held_out"], CONFIG)
    sequences = [latent for f in FAMILIES for _, latent in latents[f]]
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
    counts = {len(saved), *(len(raw[k]) for k in ("recon", "forcing", "diagnostics"))}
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
                for key in ("recon", "forcing"):
                    old, new = raw[key][scene], arrays[key]
                    largest = max(largest, float(np.max(np.abs(new - old) / np.maximum(1., np.abs(old)))))
                if not np.allclose(arrays["diagnostics"], raw["diagnostics"][scene], rtol=1e-9, atol=1e-12,
                                   equal_nan=True):
                    raise AssertionError(f"replay changes the diagnostics of scene {scene}")
            else:
                digest = scene_digest(settings, scene, context)
            if digest != saved[scene]:
                raise AssertionError(f"test data of scene {scene} do not regenerate exactly")
    if largest > settings["replay"]["relative_tolerance"]:
        raise AssertionError(f"replay differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True,
              "test_data_regenerated_scenes": settings["test_scenes"], "replay_scenes": replay,
              "replay_max_relative_difference": largest,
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
