"""Stage 7.7C: does a compositional shape prior, used by explicit Bayesian inference, complete unfamiliar objects?

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_7c.py --write-protocol
  .venv/bin/python experiments/stage_7_7c.py --snapshot-protected
  .venv/bin/python experiments/stage_7_7c.py --output results/stage_7_7c/<run>
  .venv/bin/python experiments/stage_7_7c.py --smoke --output results/stage_7_7c/<smoke run>
  .venv/bin/python experiments/stage_7_7c.py --verify results/stage_7_7c/<run>
  .venv/bin/python experiments/stage_7_7c.py --finish results/stage_7_7c/<run>   (only if the write-up crashed
      after the metrics were saved; it re-reads saved metrics and never re-evaluates)

Each scene renders the seven Stage 7.6 families plus a new family, `compositions`: two held-out grammar shapes
(2-3 parts, never identical to a library or validation shape), with the corrected v2 renderer in three conditions.
Every predictor except the networks and the oracle starts from the Stage 7.7A object memory. On hidden pixels
never observed so far, in frames whose memory window holds a noise-filtered object cell (the shared answer mask),
the predictors answer with:
- the broad network (hybrid_broad: memory + a network trained on the library's shapes)
- smooth: Stage 7.7B harmonic interpolation
- library: Bayesian inference over (shape, position) with the 4,096-shape grammar library
- library_familiar: the same inference with only the familiar square and triangle
Everywhere else each of them equals hybrid_broad. The familiar network (v2_temporal, hybrid) and the privileged family
oracle are reported for reference; *_perfect controls use the true visible occupancy and true motion. Calibration
(temperature and isotonic maps) uses held-out grammar validation episodes only.

Primary metric: plain Brier (proper); primary region: the whole hidden strip.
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
from experiments.stage_7_4_7_6_v2 import ReferenceCache, scene_runtime_checks
from experiments.stage_7_7a import (
    CALIBRATION as MEMORY_CALIBRATION, DILATION, FALLBACK, MIN_COUNT, NETWORK_RUN, NETWORK_SEEDS, SMOKE_CALIBRATION,
    calibrate as calibrate_memory, intensity_probability, ratio_estimate,
)
from experiments.stage_7_7b import REGIONS, REGION_LIST, how_much, region_table, sequence_metrics, three_way
from experiments.stage_7_7c_train import (
    LIBRARY_SIZE, NETWORK_SEEDS_7_7C, TRAINING_PROTOCOL_FILE, broad_library, validation_shapes,
)
from src.underwater_benchmark import (
    STEPS, TEST_OCCLUSION_FRACTIONS, VALIDATION_SEED, array_sha256, frozen_polygon_family,
)
from src.underwater_completion import fit_isotonic, isotonic_probability, region_masks, region_sums, REGION_NAMES
from src.underwater_compositional import EPS, TAU_GRID, ShapeLibrary, best_iou, compositional_features
from src.underwater_discovery import family_template
from src.underwater_environment import CONDITIONS, shape_mask
from src.underwater_environment_v2 import environment_description
from src.underwater_grammar import CANVAS, familiar_canvas_shapes, grammar_dataset_v2, grammar_shapes
from src.underwater_memory import estimate_offsets, memory_predictions, pixel_categories
from src.underwater_metrics import paired_bootstrap
from src.underwater_models import PerceptionNet
from src.underwater_retest_v2 import DISCOVERY_FAMILIES, SHIFTED_FAMILIES, discovery_families, shifted_scene_both_renderers

PROTOCOL_FILE = ROOT / "research" / "stage_7_7c" / "protocol.json"
PILOT_FILE = ROOT / "research" / "stage_7_7c" / "power_pilot.json"
MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_7c.json"
RESULTS_DIR = ROOT / "results" / "stage_7_7c"
MEMORY_RUN = ROOT / "results" / "stage_7_7a" / "20261129_memory_v1"   # its perception and alpha must reproduce exactly
TRAINING_RUN = "results/stage_7_7c/20261129_broad_v1"                  # the broad networks (frozen training protocol)
# Seeds of this study; none occurs in any earlier file (tests/test_stage_7_7c.py scans for them).
TEST_SEED_7_7C = 779300
BOOTSTRAP_SEED_7_7C = 779900
TEST_SHAPES_SEED_7_7C = 779400
SMOKE_SEEDS_7_7C = {"test": 799811, "pilot": 799812, "unit_tests": 799813, "design_checks": 799814,
                    "test_shapes": 799816, "pilot_shapes": 799817}   # shapes get their own seeds (own random streams)
SMOKE_SCENES = 2
CALIBRATION = {"validation_episodes": 256}
SMOKE_PRIOR_CALIBRATION = {"validation_episodes": 16}
CONDITION_NAMES = tuple(CONDITIONS)
FAMILIES = DISCOVERY_FAMILIES + ("compositions",)
SOURCES = ("src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
           "src/underwater_benchmark_v2.py", "src/underwater_models.py", "src/underwater_reference.py",
           "src/underwater_reference_v2.py", "src/underwater_metrics.py", "src/underwater_generative.py",
           "src/underwater_forecast.py", "src/underwater_discovery.py", "src/underwater_retest_v2.py",
           "src/underwater_memory.py", "src/underwater_completion.py", "src/underwater_grammar.py",
           "src/underwater_compositional.py", "experiments/stage_7_2.py", "experiments/stage_7_4_7_6_v2.py",
           "experiments/stage_7_7a.py", "experiments/stage_7_7b.py", "experiments/stage_7_7c_train.py",
           "experiments/stage_7_7c.py", "experiments/stage_7_7c_pilot.py", "tests/test_stage_7_7c.py")
ANALYSIS_CODE = ("src/underwater_compositional.py", "src/underwater_grammar.py", "experiments/stage_7_7c.py",
                 "experiments/stage_7_7c_pilot.py", "experiments/stage_7_7c_train.py", "src/underwater_completion.py",
                 "src/underwater_memory.py", "experiments/stage_7_7a.py", "experiments/stage_7_7b.py")

FAMILIAR_LABELS = ("v2_temporal", "hybrid")
BROAD_LABELS = ("v2_broad", "hybrid_broad", "smooth", "library", "library_familiar", "hybrid_broad_perfect",
                "smooth_perfect", "library_perfect")
SEEDED = FAMILIAR_LABELS + BROAD_LABELS
LABELS = SEEDED + ("family_oracle",)
PRIOR_NAMES = ("smooth", "library", "library_familiar", "smooth_perfect", "library_perfect")
METRICS = ("brier", "balanced_brier", "object_recall", "false_positive_rate", "object_brier", "background_brier")
GROUPS = {"unfamiliar_pooled": SHIFTED_FAMILIES, "shape_unfamiliar": ("polygons", "geometry", "combined"),
          "size_or_motion": ("scale_10", "scale_20", "motion"), "held_out_compositions": ("compositions",)}
TABLE_FAMILIES = FAMILIES + tuple(GROUPS)
DIAGNOSTICS = ("answered_by_prior_est", "answered_by_prior_perfect", "answer_frames_est", "answer_frames_perfect",
               "relaxed_library_frames_est", "relaxed_library_frames_perfect", "exact_offset_est")   # fractions of frames
VIS_FAMILIES = ("compositions", "geometry", "combined", "scale_20", "scale_10", "motion", "familiar")  # never polygons


def seeds_of(label):
    return NETWORK_SEEDS if label in FAMILIAR_LABELS else NETWORK_SEEDS_7_7C


def instances(labels=LABELS):
    out = []
    for label in labels:
        out += [f"{label}_s{seed}" for seed in seeds_of(label)] if label in SEEDED else [label]
    return out


# ----------------------------------------------------------------------------- prespecified contrasts and rules

def _c(cid, first, second, region, role, family="unfamiliar_pooled", metric="brier", condition="all"):
    return {"id": cid, "first": first, "second": second, "region": region, "family": family, "metric": metric,
            "condition": condition, "role": role}


_PRIMARY = (("P1", "library", "hybrid_broad"), ("P2", "library", "smooth"))
CONTRASTS = [
    _c("P1_library_vs_broad_network", "library", "hybrid_broad", "strip",
       "primary: negative = explicit compositional inference beats a network trained on the same shapes, where memory is silent"),
    _c("P2_library_vs_smoothness", "library", "smooth", "strip",
       "primary: negative = the compositional prior beats generic smoothness (the Stage 7.7B harmonic field, answering on "
       "this study's answer mask and calibrated on grammar validation)"),
    _c("P1c_held_out_compositions", "library", "hybrid_broad", "strip", "primary (held-out combinations of the parts)",
       family="held_out_compositions"),
    _c("P2c_held_out_compositions", "library", "smooth", "strip", "primary (held-out combinations of the parts)",
       family="held_out_compositions"),
    *[_c(f"{cid}_{region}", first, second, region, "mechanism")
      for cid, first, second in _PRIMARY for region in ("completion", "predictive", "never_seen", "far")],
    *[_c(f"{cid}c_completion", first, second, "completion", "mechanism (held-out compositions)",
         family="held_out_compositions") for cid, first, second in _PRIMARY],
    _c("S1_broad_vs_familiar_network", "hybrid_broad", "hybrid", "strip", "secondary: does broad experience help the network?"),
    _c("S1c_broad_vs_familiar_network", "hybrid_broad", "hybrid", "strip", "secondary", family="held_out_compositions"),
    _c("S1_familiar", "hybrid_broad", "hybrid", "strip", "secondary: cost of breadth on familiar shapes", family="familiar"),
    _c("S2_library_breadth", "library", "library_familiar", "strip", "secondary: breadth within the same inference"),
    _c("S2c_library_breadth", "library", "library_familiar", "strip", "secondary", family="held_out_compositions"),
    *[_c(f"{cid}_{group}", first, second, "strip", "secondary (family group)", family=group)
      for group in ("shape_unfamiliar", "size_or_motion") for cid, first, second in _PRIMARY],
    *[_c(f"{cid}_{family}", first, second, "strip", "secondary (per family)", family=family)
      for cid, first, second in _PRIMARY for family in DISCOVERY_FAMILIES],
    *[_c(f"{cid}_{condition}", first, second, "strip", f"secondary ({condition} water)", condition=condition)
      for condition in ("clean", "high") for cid, first, second in _PRIMARY],
    _c("C1_library_perfect_vs_broad_network", "library_perfect", "hybrid_broad_perfect", "strip", "ceiling (privileged evidence)"),
    _c("C2_library_perfect_vs_smoothness", "library_perfect", "smooth_perfect", "strip", "ceiling (privileged evidence)"),
    _c("C1_completion", "library_perfect", "hybrid_broad_perfect", "completion", "ceiling, mechanism"),
    _c("C1c_completion", "library_perfect", "hybrid_broad_perfect", "completion", "ceiling, mechanism",
       family="held_out_compositions"),
    _c("E1_library_evidence_cost", "library", "library_perfect", "completion",
       "cost of estimated evidence (perception + alignment); positive = estimated evidence costs accuracy"),
]


def _r(numerator, denominator, meaning, families="unfamiliar_pooled"):
    return {"numerator": numerator, "denominator": denominator, "families": families, "meaning": meaning}


# Ratio estimands: squared errors summed over the group's families, shapes, conditions and scenes (seeded predictors
# averaged over seeds); excess = familiar network (v2_temporal) minus oracle, as in Stage 7.7B.
RATIOS = {
    **{f"removed_strip_{label}": _r(("gain", "strip", label), ("excess", "strip"),
                                    ("CO-HEADLINE: " if label == "library" else "")
                                    + f"fraction of the familiar network's whole-strip excess over the oracle removed by {label}")
       for label in ("hybrid", "hybrid_broad", "smooth", "library", "library_familiar", "library_perfect")},
    **{f"removed_strip_{label}_compositions": _r(("gain", "strip", label), ("excess", "strip"),
                                                 f"same, held-out compositions family", families="held_out_compositions")
       for label in ("hybrid", "hybrid_broad", "smooth", "library", "library_perfect")},
    "added_strip_library": _r(("added", "strip", "library", "hybrid_broad"), ("excess", "strip"),
                              "what the library adds beyond memory + the broad network (equals removed_strip_library - "
                              "removed_strip_hybrid_broad)"),
    "added_strip_library_compositions": _r(("added", "strip", "library", "hybrid_broad"), ("excess", "strip"),
                                           "same, held-out compositions", families="held_out_compositions"),
    **{f"removed_completion_{label}": _r(("gain", "completion", label), ("excess", "completion"),
                                         f"mechanism: category 3+4 excess removed by {label} (box region)")
       for label in ("hybrid_broad", "smooth", "library", "library_perfect")},
    **{f"removed_completion_{label}_compositions": _r(("gain", "completion", label), ("excess", "completion"),
                                                      "mechanism, held-out compositions", families="held_out_compositions")
       for label in ("hybrid_broad", "smooth", "library", "library_perfect")},
    **{f"removed_strip_library_{group}": _r(("gain", "strip", "library"), ("excess", "strip"),
                                            f"library, {group} families", families=group)
       for group in ("shape_unfamiliar", "size_or_motion")},
}
DECISION_RULES = {
    "interval": "scene-paired percentile bootstrap 95% interval (2,000 resamples); 'above 0' means lower end > 0, "
                "'below 0' means upper end < 0; every three-way rule returns 'undefined' when no scene defines the contrast",
    "R1_library_beats_broad_network": {"uses": "P1_library_vs_broad_network", "supported": "below 0",
                                       "contradicted": "above 0", "null": "includes 0"},
    "R2_library_beats_smoothness": {"uses": "P2_library_vs_smoothness", "supported": "below 0",
                                    "contradicted": "above 0", "null": "includes 0"},
    "R3a_held_out_compositions_vs_broad_network": {"uses": "P1c_held_out_compositions", "supported": "below 0",
                                                   "contradicted": "above 0", "null": "includes 0"},
    "R3b_held_out_compositions_vs_smoothness": {"uses": "P2c_held_out_compositions", "supported": "below 0",
                                                "contradicted": "above 0", "null": "includes 0"},
    "R4_how_much_memory_and_library_solve": {
        "uses": "removed_strip_library", "most": "interval lower end >= 0.5", "less_than_half": "interval upper end < 0.5",
        "unresolved": "otherwise",
        "not_estimable": "the bootstrap interval of the denominator (the familiar network's strip excess over the oracle) "
                         "includes 0"},
    "descriptive": "every other ratio, the ceilings and the expressibility covariate carry no verdict",
    "ratio_definition": "ratio of sums over scenes; numerator and denominator resampled jointly by scene; excess = familiar "
                        "network minus oracle squared error; gain = familiar network minus predictor; added = base minus "
                        "predictor",
    "restart_policy": "an evaluation may be restarted after a crash only if no metrics file (raw_metrics.npz, summary.json) "
                      "was written; every attempt is logged in execution.log and any restart is disclosed",
}


# ----------------------------------------------------------------------------- protocol

def checkpoint_paths():
    familiar = {f"v2_temporal_s{seed}": ROOT / NETWORK_RUN / "training" / "checkpoints" / f"temporal_seed{seed}.pt"
                for seed in NETWORK_SEEDS}
    broad = {f"v2_broad_s{seed}": ROOT / TRAINING_RUN / "training" / "checkpoints" / f"temporal_seed{seed}.pt"
             for seed in NETWORK_SEEDS_7_7C}
    return {**familiar, **broad}


def protocol_settings(smoke=False, pilot=False):
    pilot_record = json.loads(PILOT_FILE.read_text()) if PILOT_FILE.exists() else None
    if not smoke and not pilot:
        if pilot_record is None:
            raise AssertionError("run the power pilot first (experiments/stage_7_7c_pilot.py)")
        changed = [name for name, digest in pilot_record["sha256_at_pilot"].items() if sha(ROOT / name) != digest]
        if changed:
            raise AssertionError(f"analysis code changed after the power pilot: {changed}")
    seed = SMOKE_SEEDS_7_7C["test"] if smoke else SMOKE_SEEDS_7_7C["pilot"] if pilot else TEST_SEED_7_7C
    scenes = SMOKE_SCENES if smoke else None if pilot else int(pilot_record["chosen_test_scenes"])
    settings = {
        "stage": "7.7C", "part": "compositional imagination for unfamiliar objects", "version": 1, "smoke": smoke,
        "pilot": pilot,
        "question": "Does a broad compositional shape prior (objects as unions of generic parts), used by explicit Bayesian "
                    "inference over shape and position, reconstruct the unseen extent of unfamiliar objects better than a "
                    "network trained on the same shapes and better than generic smoothness? Does it generalize to held-out "
                    "combinations of the parts? How much of the hidden-region problem do memory and the library solve?",
        "authorization": "the user, 2026-11-29: 'Proceed with 7.7C, then 7.7D, and then do the arbitration study if you "
                         "still see it as a needed fit' (research/stage_7_7/PROPOSAL.md)",
        "environment": environment_description(),
        "renderer": "Stage 7.1-v2 render_sensor_v2 only (the corrected simulator)",
        "test_seed": seed, "test_scenes": scenes,
        "compositions_shapes_seed": (SMOKE_SEEDS_7_7C["test_shapes"] if smoke else SMOKE_SEEDS_7_7C["pilot_shapes"] if pilot
                                     else TEST_SHAPES_SEED_7_7C),
        "seeds": {"test": TEST_SEED_7_7C, "bootstrap": BOOTSTRAP_SEED_7_7C, "compositions_shapes": TEST_SHAPES_SEED_7_7C,
                  "smoke_pilot_unit_design": SMOKE_SEEDS_7_7C, "experience": "experiments/stage_7_7c_train.py",
                  "check": "occur in no earlier file (tests/test_stage_7_7c.py)"},
        "design": "the Stage 7.6 shifted-family scene (src/underwater_retest_v2.py shifted_scene_both_renderers, frozen) with an "
                  "eighth family added to its families dictionary: 'compositions' = two held-out grammar shapes per scene "
                  "(2-3 parts; never byte-identical to a library or validation shape), 20 px canvas, cardinal motion, the "
                  "scene's nuisance draw; their template names carry the prefix 'polygon_' only so that the frozen "
                  "template lookup (src/underwater_discovery.py family_template) returns them; the other seven families are "
                  "rendered exactly as in Stages 7.7A-B; occluder width 0.10/0.25/0.40 by scene index modulo 3; three "
                  "conditions; runtime no-leak checks on every scene",
        "families": list(FAMILIES), "family_groups": {k: list(v) for k, v in GROUPS.items()},
        "conditions": {name: asdict(config) for name, config in CONDITIONS.items()},
        "experience": {"training_protocol": str(TRAINING_PROTOCOL_FILE.relative_to(ROOT)),
                       "training_protocol_sha256": sha(TRAINING_PROTOCOL_FILE), "library_size": LIBRARY_SIZE,
                       "broad_networks": f"{TRAINING_RUN}/training (Stage 7.2 temporal PerceptionNet and recipe, trained on "
                                         "the Stage 7.2 familiar training draws with library shape i in episode i)"},
        "memory": {"source": "Stage 7.7A, unchanged (src/underwater_memory.py; experiments/stage_7_7a.py calibrate)",
                   "reproduction_check": f"outside smoke runs the calibration must equal {MEMORY_RUN.relative_to(ROOT)}/calibration.json",
                   "calibration_data": SMOKE_CALIBRATION if smoke else MEMORY_CALIBRATION},
        "answer_mask": "hidden pixels whose object-relative cell has never been observed (memory count 0), in frames whose "
                       "memory window holds a noise-filtered object cell (Stage 7.7B object_cells); every completion "
                       "predictor answers exactly these pixels and equals hybrid_broad elsewhere",
        "library_inference": {
            "module": "src/underwater_compositional.py",
            "likelihood": f"evidence weight logit(clip(m, {EPS}, 1 - {EPS})) on known cells, 0 on unknown; score of shape s "
                          "at canvas position p = sum of the weights it covers (exact log-likelihood up to a constant)",
            "prior": "uniform over library shapes; for each shape uniform over the positions keeping it inside the image",
            "placements": "canvases covering the bounding box of the noise-filtered object cells (modelling assumption: "
                          "the object covers every filtered object cell); every canvas position when none covers it "
                          "('relaxed', counted)",
            "temperature": {"grid": TAU_GRID, "selection": "lowest plain Brier on answered pixels of the grammar validation "
                                                         "episodes, separately per library and evidence type"},
            "libraries": {"library": f"the {LIBRARY_SIZE} grammar shapes of the training protocol",
                          "library_familiar": "the familiar square and triangle (15 px), centred on the 20 px canvas"}},
        "calibration": {"method": "isotonic regression (Stage 7.7B fit_isotonic) of each predictor's raw value (harmonic h; "
                                  "library predictive at the selected temperature) on every answered pixel",
                        "data": "held-out grammar validation episodes (Stage 7.2 VALIDATION_SEED draws with the training "
                                "protocol's validation shapes); estimated evidence for smooth/library/library_familiar, perfect "
                                "evidence for the *_perfect controls; no test data",
                        "episodes": SMOKE_PRIOR_CALIBRATION if smoke else CALIBRATION},
        "predictors": {
            "v2_temporal, hybrid": f"familiar networks ({NETWORK_RUN}) and the Stage 7.7A hybrid; reference only",
            "v2_broad": "broad networks trained on the library's shapes",
            "hybrid_broad": "memory on remembered hidden pixels, the broad network elsewhere",
            "smooth, library, library_familiar": "hybrid_broad, except on the answer mask",
            "hybrid_broad_perfect, smooth_perfect, library_perfect": "PRIVILEGED: the same with the Stage 7.7A perfect memory",
            "family_oracle": "PRIVILEGED v2 trajectory reference that knows the family's two templates, size and motion"},
        "network_checkpoint_sha256": {str(path.relative_to(ROOT)): sha(path) for path in checkpoint_paths().values()},
        "regions": {"completion": "categories 3 + 4", "far": "hidden pixels outside the dilated box",
                    "strip": "every hidden pixel (PRIMARY)", "categories": f"Stage 7.7A pixel_categories, dilation {DILATION}"},
        "metrics": {"brier": "PRIMARY: plain Brier (proper)", "others": list(METRICS[1:]),
                    "pooling": "sequence sums; shapes averaged per scene; network seeds averaged; conditions averaged ('all'); a "
                               "family group = mean of its families"},
        "expressibility": "descriptive covariate computed in the run, after the grammar and library were frozen: for every "
                          "test template, the best IoU with any library shape over all translations; never used to change "
                          "anything",
        "contrasts": CONTRASTS, "ratios": RATIOS, "decision_rules": DECISION_RULES,
        "bootstrap": {"replicates": 50 if smoke else 2000, "seed": BOOTSTRAP_SEED_7_7C},
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
        "power_pilot": None if (smoke or pilot or pilot_record is None) else {
            "file": "research/stage_7_7c/power_pilot.json", "sha256": sha(PILOT_FILE), "rule": pilot_record["rule"],
            "chosen_test_scenes": pilot_record["chosen_test_scenes"]},
        "visualization": {"candidate_families": list(VIS_FAMILIES), "min_object_pixel_frames": 100,
                          "rule": "the first scene in which some candidate (family, shape) has at least min_object_pixel_frames "
                                  "category 3+4 object pixel-frames; in it the candidate with the most (ties: candidate order, "
                                  "shape 0 first); else scene 0's best; geometry only",
                          "conditions": ["clean", "high"], "frames": [0, 3, 6, 9, 11],
                          "network_seed": NETWORK_SEEDS_7_7C[0]},
        "known_caveats": [
            "one simplified 2-D toy; rigidity and pure translation are exactly true in this simulator",
            "the grammar was designed knowing the test families: squares, triangles and (approximately) chevrons are "
            "expressible, crescents and the frozen star polygons only roughly; the expressibility covariate reports this",
            "the library is a finite Monte Carlo sample of the grammar; held-out compositions are matched only approximately",
            "the grammar is given, not learned from raw experience; learning primitives is not tested",
            "the validity mask is supplied; categories use the true positions (evaluator-only)",
            "the family oracle and the *_perfect controls are privileged",
            "three network seeds per network kind; intervals are conditional on those networks",
            "predictions are stored as float32; execution.log is not hashed",
            "no multiplicity correction; primaries P1, P2, P1c, P2c and the co-headline removed_strip_library"],
    }
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    if not PILOT_FILE.exists():
        raise FileNotFoundError("run the power pilot first (experiments/stage_7_7c_pilot.py)")
    write_json(PROTOCOL_FILE, protocol_settings())
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


def protected_files():
    """Every earlier file (including all of Stages 7.1-v2, 7.4/7.6-v2, 7.7A and 7.7B), hashed right before the evaluation."""
    skip = ("research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/final_verification.log",
            "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json",
            "research/stage_7/STAGE_7_REPORT.md", "experiments/stage_7_manifest.py",
            "research/stage_7/protected_sha256_before_stage_7_7c.json", "research/stage_7_7/",   # living roadmap
            "research/stage_7_7c/", "results/stage_7_7c/", "experiments/stage_7_7c", "tests/test_stage_7_7c.py",
            "src/underwater_compositional.py", "src/underwater_grammar.py")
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


# ----------------------------------------------------------------------------- experience and calibration (no test data)

def libraries():
    familiar = familiar_canvas_shapes([shape_mask("square", 15), shape_mask("triangle", 15)])
    return {"library": ShapeLibrary(broad_library()[0]), "library_familiar": ShapeLibrary(familiar)}


def held_out_exclusions():
    library = broad_library()[0]
    return {s.tobytes() for s in library} | {s.tobytes() for s in validation_shapes(library)[0]}


def calibrate(settings, libs=None):
    """Stage 7.7A memory (reproduced), then temperatures and isotonic maps on grammar validation episodes."""
    memory_sizes = settings["memory"]["calibration_data"]
    base = calibrate_memory({"memory": {"calibration_data": memory_sizes}})
    if not settings["smoke"] and base != json.loads((MEMORY_RUN / "calibration.json").read_text()):
        raise AssertionError("the Stage 7.7A perception and alpha do not reproduce")
    libs = libraries() if libs is None else libs
    count = settings["calibration"]["episodes"]["validation_episodes"]
    data = grammar_dataset_v2(VALIDATION_SEED, validation_shapes()[0][:count])
    p = intensity_probability(data["frames"], data["masks"], base["intensity_weights"])
    alpha, always = base["alpha"], np.ones(STEPS, dtype=bool)
    grids = {"": {name: (library, TAU_GRID) for name, library in libs.items()},
             "_perfect": {"library": (libs["library"], TAU_GRID)}}
    raw = {name: ([], []) for name in PRIOR_NAMES}
    for i in range(len(p)):
        masks, truth = data["masks"][i], data["occupancy"][i]
        offsets, anchored = estimate_offsets(p[i], masks)
        visible_truth = np.where(masks, truth, False).astype(float)
        for suffix, q, frame_offsets, frame_anchored in (("", p[i], offsets, anchored),
                                                         ("_perfect", visible_truth, data["positions"][i], always)):
            features = compositional_features(q, masks, frame_offsets, frame_anchored, alpha, grids[suffix])
            unknown = features["unknown"]
            raw[f"smooth{suffix}"][0].append(features["smooth"][unknown])
            raw[f"smooth{suffix}"][1].append(truth[unknown])
            for name in grids[suffix]:
                raw[f"{name}{suffix}"][0].append(features[name][:, unknown])      # [taus, pixels]
                raw[f"{name}{suffix}"][1].append(truth[unknown])
    priors = {}
    for name, (xs, ys) in raw.items():
        y = np.concatenate(ys).astype(float)
        entry = {"unknown_pixels": int(len(y)), "object_rate": float(y.mean()),
                 "validation_brier_of_constant_base_rate": float(y.mean() * (1 - y.mean()))}
        if name.startswith("smooth"):
            x = np.concatenate(xs)
        else:
            values = np.concatenate(xs, axis=1)
            briers = ((values - y[None]) ** 2).mean(1)
            k = int(np.argmin(briers))
            entry.update(tau=float(TAU_GRID[k]), tau_grid=list(TAU_GRID), raw_brier_by_tau=[float(b) for b in briers])
            x = values[k]
        fit = fit_isotonic(x, y)
        fitted = isotonic_probability(x, fit)
        priors[name] = {**entry, **fit, "bins": len(fit["values"]), "validation_brier": float(((fitted - y) ** 2).mean())}
    return {"memory": base, "priors": priors, "validation_data_sha256": array_sha256(data["frames"], data["masks"],
                                                                                         data["occupancy"])}


# ----------------------------------------------------------------------------- evaluation of one scene

def load_networks(device):
    models = {}
    for name, path in checkpoint_paths().items():
        model = PerceptionNet(temporal=True)
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=False)["state_dict"])
        models[name] = model.to(device).eval()
    return models


def compositions_shapes(settings):
    """Held-out compositions: two per scene, 2-3 parts, never identical to a library or validation shape."""
    return grammar_shapes(settings["compositions_shapes_seed"], 2 * settings["test_scenes"], min_parts=2,
                          exclude=held_out_exclusions())[0]


def scene_arrays(settings, scene, polygons, held_out):
    """One test scene: the seven Stage 7.6 families and the held-out compositions, v2 packets."""
    families = discovery_families(scene, polygons)
    names = (f"polygon_comp_{2 * scene:04d}", f"polygon_comp_{2 * scene + 1:04d}")   # prefix routes the frozen lookup
    families["compositions"] = (names, CANVAS, "cardinal")
    templates = {**polygons, names[0]: held_out[2 * scene], names[1]: held_out[2 * scene + 1]}
    _, rendered = shifted_scene_both_renderers(settings["test_seed"], scene, families, templates)
    scene_runtime_checks([(latent, packets) for family in FAMILIES for _, latent, packets in rendered[family]])
    keys = list(itertools.product(range(len(FAMILIES)), range(2), range(len(CONDITION_NAMES))))
    entries = [rendered[FAMILIES[f]][s] for f, s, c in keys]
    frames = np.stack([entry[2]["v2"][CONDITION_NAMES[c]].frames for entry, (f, s, c) in zip(entries, keys)])
    masks = np.stack([entry[2]["v2"][CONDITION_NAMES[c]].masks for entry, (f, s, c) in zip(entries, keys)])
    truths = np.stack([entry[1].occupancy for entry in entries])
    positions = np.stack([[[state.row, state.col] for state in entry[1].states] for entry in entries])
    sizes = np.array([families[FAMILIES[f]][1] for f, s, c in keys])
    shape_names = np.array([[rendered[family][s][0] for s in range(2)] for family in FAMILIES])
    return keys, families, templates, frames, masks, truths, positions, sizes, shape_names


def scene_evaluation(settings, scene, models, references, polygons, held_out, libs, calibration, device, keep=None):
    """Sufficient statistics [F, S, C, instance, stored region, 6] and diagnostics [F, S, C, d] of one scene."""
    keys, families, templates, frames, masks, truths, positions, sizes, shape_names = scene_arrays(
        settings, scene, polygons, held_out)
    n, steps = len(keys), frames.shape[1]
    names_all = instances()
    predictions = {name: np.zeros(truths.shape, dtype=np.float32) for name in names_all}
    for name in instances(("v2_temporal",)):
        predictions[name] = predict(models[name], frames, masks, device)
    for seed in NETWORK_SEEDS_7_7C:
        predictions[f"v2_broad_s{seed}"] = predict(models[f"v2_broad_s{seed}"], frames, masks, device)
    weights, alpha = calibration["memory"]["intensity_weights"], calibration["memory"]["alpha"]
    priors = calibration["priors"]
    perception = intensity_probability(frames, masks, weights)
    always = np.ones(steps, dtype=bool)
    unknown = {"est": np.zeros(truths.shape, dtype=bool), "perfect": np.zeros(truths.shape, dtype=bool)}
    diagnostics = np.full((n, len(DIAGNOSTICS)), np.nan)
    scene_references = ReferenceCache()        # held-out shapes are new in every scene: not kept across scenes
    for k in range(n):
        offsets, anchored = estimate_offsets(perception[k], masks[k])
        visible_truth = np.where(masks[k], truths[k], False).astype(float)
        record = {}
        for variant, q, frame_offsets, frame_anchored in (("est", perception[k], offsets, anchored),
                                                          ("perfect", visible_truth, positions[k], always)):
            suffix = "" if variant == "est" else "_perfect"
            memory, remembered = memory_predictions(q, masks[k], frame_offsets, frame_anchored, FALLBACK, alpha, MIN_COUNT)
            grid = {"library": (libs["library"], (priors[f"library{suffix}"]["tau"],))}
            if variant == "est":
                grid["library_familiar"] = (libs["library_familiar"], (priors["library_familiar"]["tau"],))
            features = compositional_features(q, masks[k], frame_offsets, frame_anchored, alpha, grid)
            expected = ~masks[k] & ~remembered & features["answer"][:, None, None]
            if not np.array_equal(features["unknown"], expected):
                raise AssertionError("the priors must answer exactly the hidden pixels the memory cannot answer")
            values = {f"smooth{suffix}": isotonic_probability(features["smooth"], priors[f"smooth{suffix}"]),
                      f"library{suffix}": isotonic_probability(features["library"][0], priors[f"library{suffix}"])}
            if variant == "est":
                values["library_familiar"] = isotonic_probability(features["library_familiar"][0], priors["library_familiar"])
            for seed in NETWORK_SEEDS_7_7C:
                base = np.where(remembered, memory, predictions[f"v2_broad_s{seed}"][k])
                predictions[f"hybrid_broad{suffix}_s{seed}"][k] = base
                for name, value in values.items():
                    predictions[f"{name}_s{seed}"][k] = np.where(features["unknown"], value, base)
            if variant == "est":
                for seed in NETWORK_SEEDS:
                    predictions[f"hybrid_s{seed}"][k] = np.where(remembered, memory, predictions[f"v2_temporal_s{seed}"][k])
            unknown[variant][k] = features["unknown"]
            record[variant] = (features["answer"].mean(), features["relaxed_library"].mean())
        first = np.nonzero(anchored)[0]
        exact = (offsets[first] == positions[k][first] - positions[k][first[0]]).all(1).mean() if len(first) else np.nan
        diagnostics[k, 2:] = [record["est"][0], record["perfect"][0], record["est"][1], record["perfect"][1], exact]
        f, s, c = keys[k]
        shapes, size, motion_family = families[FAMILIES[f]]
        cache = scene_references if FAMILIES[f] == "compositions" else references
        oracle = cache.get(shapes, [family_template(name, size, templates) for name in shapes], motion_family,
                           CONDITION_NAMES[c], "v2")
        trajectory = oracle.trajectory_weights(frames[k], masks[k], (len(shapes),))[len(shapes)]
        predictions["family_oracle"][k] = np.stack([oracle.future_marginal(trajectory[t], t) for t in range(steps)])
    sums = np.zeros((len(FAMILIES), 2, len(CONDITION_NAMES), len(names_all), len(REGION_NAMES), 6))
    diag = np.full((len(FAMILIES), 2, len(CONDITION_NAMES), len(DIAGNOSTICS)), np.nan)
    categories, regions = {}, {}
    for k, (f, s, c) in enumerate(keys):
        if (f, s) not in categories:
            categories[(f, s)] = pixel_categories(positions[k], int(sizes[k]), masks[k], DILATION)
            regions[(f, s)] = region_masks(categories[(f, s)], masks[k])
        for g, name in enumerate(names_all):
            sums[f, s, c, g] = region_sums(predictions[name][k].astype(float), truths[k], regions[(f, s)])
        completion = regions[(f, s)][1] | regions[(f, s)][2]
        if completion.any():
            diagnostics[k, :2] = [unknown["est"][k][completion].mean(), unknown["perfect"][k][completion].mean()]
        diag[f, s, c] = diagnostics[k]
    if keep is not None:
        keep.update(keys=keys, frames=frames, masks=masks, truths=truths, predictions=predictions, categories=categories)
    return sums, diag, shape_names, array_sha256(frames, masks, truths)


def evaluate_test(settings, models, calibration, device, log_path, scenes=None):
    """All test scenes: (raw arrays, example arrays, data digest). Nothing is written here."""
    scenes = settings["test_scenes"] if scenes is None else scenes
    polygons, references, libs = frozen_polygon_family(), ReferenceCache(), libraries()
    held_out = compositions_shapes({**settings, "test_scenes": scenes})
    names_all = instances()
    sums = np.zeros((scenes, len(FAMILIES), 2, len(CONDITION_NAMES), len(names_all), len(REGION_NAMES), 6))
    diagnostics = np.zeros((scenes, len(FAMILIES), 2, len(CONDITION_NAMES), len(DIAGNOSTICS)))
    shape_names = np.empty((scenes, len(FAMILIES), 2), dtype=object)
    vis = settings["visualization"]
    digest, started, examples, found = hashlib.sha256(), time.time(), {}, False
    for scene in range(scenes):
        keep = None if found else {}
        sums[scene], diagnostics[scene], shape_names[scene], data_hash = scene_evaluation(
            settings, scene, models, references, polygons, held_out, libs, calibration, device, keep)
        digest.update(data_hash.encode())
        if keep is not None:   # geometry-only rule of the protocol; scene 0 is the fallback
            candidate = {**example_arrays(keep, settings), "scene": np.array(scene)}
            if not examples:
                examples = candidate
            if int(candidate["choice"][2]) >= vis["min_object_pixel_frames"]:
                examples, found = candidate, True
        if log_path is not None and (scene % 12 == 0 or scene == scenes - 1):
            log(f"evaluated scene {scene + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    raw = dict(sums=sums, diagnostics=diagnostics, shape_names=shape_names.astype(str), predictors=np.array(names_all),
               families=np.array(FAMILIES), conditions=np.array(CONDITION_NAMES), regions=np.array(REGION_NAMES),
               diagnostic_names=np.array(DIAGNOSTICS),
               occlusion_fraction=np.array([TEST_OCCLUSION_FRACTIONS[i % 3] for i in range(scenes)]))
    return raw, examples, digest.hexdigest()


def example_arrays(keep, settings):
    vis = settings["visualization"]
    best, choice = -1, None
    for family in vis["candidate_families"]:
        f = FAMILIES.index(family)
        for s in range(2):
            k = keep["keys"].index((f, s, 0))
            categories = keep["categories"][(f, s)]
            score = int((((categories == 3) | (categories == 4)) & keep["truths"][k]).sum())
            if score > best:
                best, choice = score, (f, s)
    f, s = choice
    out = {"choice": np.array([f, s, best])}
    for condition in vis["conditions"]:
        k = keep["keys"].index((f, s, CONDITION_NAMES.index(condition)))
        out[f"frames_{condition}"] = keep["frames"][k]
        out[f"v2_temporal_{condition}"] = keep["predictions"][f"v2_temporal_s{NETWORK_SEEDS[0]}"][k]
        for label in ("hybrid_broad", "smooth", "library"):
            out[f"{label}_{condition}"] = keep["predictions"][f"{label}_s{vis['network_seed']}"][k]
        out[f"family_oracle_{condition}"] = keep["predictions"]["family_oracle"][k]
    k = keep["keys"].index((f, s, 0))
    out["truth"], out["masks"], out["categories"] = keep["truths"][k], keep["masks"][k], keep["categories"][(f, s)]
    return out


def regenerate_test_digest(settings):
    polygons, digest = frozen_polygon_family(), hashlib.sha256()
    held_out = compositions_shapes(settings)
    for scene in range(settings["test_scenes"]):
        arrays = scene_arrays(settings, scene, polygons, held_out)
        digest.update(array_sha256(arrays[3], arrays[4], arrays[5]).encode())
    return digest.hexdigest()


def expressibility(settings, libs=None):
    """DESCRIPTIVE: best IoU of each test template with any library shape (computed after everything was frozen)."""
    libs = libraries() if libs is None else libs
    library = libs["library"]
    polygons = frozen_polygon_family()

    def canvas(template):
        out = np.zeros((CANVAS, CANVAS), dtype=bool)
        top = (CANVAS - template.shape[0]) // 2
        out[top:top + template.shape[0], top:top + template.shape[0]] = template
        return out

    templates = {}
    for family in DISCOVERY_FAMILIES:
        names, size, _ = discovery_families(0, polygons)[family]
        if family == "polygons":
            names = sorted(polygons)
        templates[family] = {name: best_iou(library, canvas(family_template(name, size, polygons))) for name in names}
    held_out = compositions_shapes(settings)
    values = np.array([best_iou(library, shape) for shape in held_out])
    templates["compositions"] = {"median": float(np.median(values)), "q10": float(np.quantile(values, .1)),
                                 "q90": float(np.quantile(values, .9)), "min": float(values.min()), "shapes": len(values)}
    return templates


# ----------------------------------------------------------------------------- statistics

def seed_average(values, names, axis):
    columns = []
    for label in LABELS:
        members = [i for i, name in enumerate(names) if name == label or name.rsplit("_s", 1)[0] == label]
        columns.append(nanmean(np.take(values, members, axis=axis), axis=axis))
    return np.stack(columns, axis)


def metric_table(raw):
    """[scene, family (+ groups), condition (+ all), label, region, metric]."""
    metrics = sequence_metrics(region_table(raw["sums"].astype(float)))
    per_scene = nanmean(metrics, axis=2)
    per_scene = seed_average(per_scene, list(raw["predictors"]), 3)
    per_scene = np.concatenate([per_scene, nanmean(per_scene, axis=2)[:, :, None]], 2)
    groups = [nanmean(per_scene[:, [FAMILIES.index(f) for f in members]], axis=1)[:, None] for members in GROUPS.values()]
    return np.concatenate([per_scene, *groups], 1)


def squared_error_sums(raw, families):
    sse = raw["sums"][..., 2] + raw["sums"][..., 3]
    sse = sse[:, [FAMILIES.index(f) for f in families]].sum((1, 2, 3))
    sse = np.stack([sse[..., list(parts)].sum(-1) for parts in REGIONS.values()], -1)
    return seed_average(sse[:, :, None], list(raw["predictors"]), 1)[:, :, 0]


def ratio_terms(sse, spec):
    def term(kind, region, label=None, base=None):
        r = REGION_LIST.index(region)
        if kind == "added":
            return sse[:, LABELS.index(base), r] - sse[:, LABELS.index(label), r]
        net = sse[:, LABELS.index("v2_temporal"), r]
        return net - sse[:, LABELS.index("family_oracle" if kind == "excess" else label), r]

    return term(*spec["numerator"]), term(*spec["denominator"])


def contrast_differences(spec, table):
    f = TABLE_FAMILIES.index(spec["family"])
    c = (list(CONDITION_NAMES) + ["all"]).index(spec["condition"])
    r, m = REGION_LIST.index(spec["region"]), METRICS.index(spec["metric"])
    return table[:, f, c, LABELS.index(spec["first"]), r, m] - table[:, f, c, LABELS.index(spec["second"]), r, m]


def verdicts(contrasts, ratios):
    by_id = {entry["id"]: entry for entry in contrasts}
    return {"R1_library_beats_broad_network": three_way(by_id["P1_library_vs_broad_network"]),
            "R2_library_beats_smoothness": three_way(by_id["P2_library_vs_smoothness"]),
            "R3a_held_out_compositions_vs_broad_network": three_way(by_id["P1c_held_out_compositions"]),
            "R3b_held_out_compositions_vs_smoothness": three_way(by_id["P2c_held_out_compositions"]),
            "R4_how_much_memory_and_library_solve": how_much(ratios["removed_strip_library"])}


def summarize(raw, settings):
    table = metric_table(raw)
    boot = settings["bootstrap"]
    summary = {"means": {}, "contrasts": [], "ratios": {}, "diagnostics": {}, "category_pixels": {}}
    for f, family in enumerate(TABLE_FAMILIES):
        summary["means"][family] = {}
        for c, condition in enumerate(list(CONDITION_NAMES) + ["all"]):
            summary["means"][family][condition] = {
                label: {region: {metric: (float(nanmean(table[:, f, c, p, r, m])) if np.isfinite(table[:, f, c, p, r, m]).any()
                                          else None) for m, metric in enumerate(METRICS)}
                        for r, region in enumerate(REGION_LIST)}
                for p, label in enumerate(LABELS)}
    for spec in CONTRASTS:
        summary["contrasts"].append({**spec, **paired_bootstrap(contrast_differences(spec, table), boot["replicates"],
                                                                boot["seed"])})
    sse = {group: squared_error_sums(raw, members) for group, members in GROUPS.items()}
    for name, spec in RATIOS.items():
        summary["ratios"][name] = {**ratio_estimate(*ratio_terms(sse[spec["families"]], spec), boot["replicates"], boot["seed"]),
                                   "meaning": spec["meaning"], "families": spec["families"]}
    diagnostics = raw["diagnostics"].astype(float)
    for f, family in enumerate(FAMILIES):
        summary["diagnostics"][family] = {condition: {name: float(nanmean(diagnostics[:, f, :, c, d]))
                                                      for d, name in enumerate(DIAGNOSTICS)}
                                          for c, condition in enumerate(CONDITION_NAMES)}
    counts = raw["sums"][:, :, :, 0, 0, :3, 0]
    for f, family in enumerate(FAMILIES):
        totals = counts[:, f].sum((0, 1))
        summary["category_pixels"][family] = {region: float(totals[i] / totals.sum()) if totals.sum() else None
                                              for i, region in enumerate(REGION_NAMES[:3])}
    summary["verdicts"] = verdicts(summary["contrasts"], summary["ratios"])
    return clean_json(summary)


# ----------------------------------------------------------------------------- figures and report

FIGURE_LABELS = ("v2_temporal", "hybrid_broad", "smooth", "library", "library_familiar", "library_perfect", "family_oracle")


def make_figures(output, summary, settings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    families = list(TABLE_FAMILIES)
    fig, axes = plt.subplots(1, 3, figsize=(20, 5))
    for ax, region in zip(axes, ("completion", "far", "strip")):
        for i, label in enumerate(FIGURE_LABELS):
            heights = [summary["means"][fam]["all"][label][region]["brier"] for fam in families]
            ax.bar(np.arange(len(families)) + (i - len(FIGURE_LABELS) / 2) * .11, [np.nan if v is None else v for v in heights],
                   .11, label=label)
        ax.set_xticks(range(len(families)), families, rotation=45, fontsize=7)
        ax.set_title(f"{region}: plain Brier (lower is better)", fontsize=9)
    axes[0].legend(fontsize=7)
    fig.suptitle("Stage 7.7C: hidden-pixel error by region (conditions pooled; *_perfect and the oracle are privileged)",
                 fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, .94))
    fig.savefig(output / "regions.png", dpi=120)
    plt.close(fig)
    data = np.load(output / "examples.npz")
    if not data.files:
        return
    vis = settings["visualization"]
    f, s, _ = data["choice"]
    rows = [("truth (evaluator)", lambda c, t: data["truth"][t]), ("categories (0-4)", lambda c, t: data["categories"][t] / 4),
            ("evidence", lambda c, t: data[f"frames_{c}"][t])]
    rows += [(label, (lambda name: lambda c, t: data[f"{name}_{c}"][t])(label))
             for label in ("v2_temporal", "hybrid_broad", "smooth", "library", "family_oracle")]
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
        fig.suptitle(f"Stage 7.7C scene {int(data['scene'])}, {FAMILIES[f]} shape {s}, {condition} water "
                     "(chosen by the frozen geometry-only rule)", fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, .975))
        fig.savefig(output / f"example_{condition}.png", dpi=110)
        plt.close(fig)


def write_report(output, summary, settings, info):
    lines = ["# Stage 7.7C executed report — compositional imagination for unfamiliar objects", "",
             "Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7c/README.md`. "
             f"{settings['test_scenes']} scenes × 8 families × 2 shapes × 3 conditions, v2 renderer, seed {settings['test_seed']}. "
             "Seeded rows average three network seeds; *_perfect and family_oracle are privileged. Primary metric: plain "
             "Brier; primary region: the whole hidden strip.", "",
             "## Verdicts (frozen decision rules, applied mechanically)", ""]
    lines += [f"- **{key}**: {value}" for key, value in summary["verdicts"].items()]
    lines += ["", "## Ratio estimands (ratio of sums; joint scene bootstrap)", "",
              "| estimand | families | estimate | 95% interval | meaning |", "|---|---|---:|---|---|"]
    for name, e in summary["ratios"].items():
        ci = f"[{e['low']:.3f}, {e['high']:.3f}]" if e["estimable"] else "not estimable"
        lines.append(f"| {name} | {e['families']} | {fmt(e['estimate'], 3)} | {ci} | {e['meaning']} |")
    lines += ["", "## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)", "",
              "| id | role | first − second | family | region | metric | condition | result | scenes |",
              "|---|---|---|---|---|---|---|---|---:|"]
    for e in summary["contrasts"]:
        lines.append(f"| {e['id']} | {e['role']} | {e['first']} − {e['second']} | {e['family']} | {e['region']} | {e['metric']} | "
                     f"{e['condition']} | {interval(e, 5)} | {e['scenes']} |")
    for family in TABLE_FAMILIES:
        lines += ["", f"## {family}: plain Brier / object recall / false-positive rate by region (conditions pooled)", "",
                  "| predictor | " + " | ".join(REGION_LIST) + " |", "|---|" + "---|" * len(REGION_LIST)]
        for label in LABELS:
            row = summary["means"][family]["all"][label]
            cells = [f"{fmt(row[r]['brier'])} / {fmt(row[r]['object_recall'], 3)} / {fmt(row[r]['false_positive_rate'], 3)}"
                     for r in REGION_LIST]
            lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines += ["", "## Diagnostics (means over scenes and shapes)", "",
              "| family | condition | " + " | ".join(DIAGNOSTICS) + " |", "|---|---|" + "---:|" * len(DIAGNOSTICS)]
    for family, entry in summary["diagnostics"].items():
        for condition in CONDITION_NAMES:
            lines.append(f"| {family} | {condition} | " + " | ".join(fmt(entry[condition][d], 3) for d in DIAGNOSTICS) + " |")
    lines += ["", "## Expressibility (descriptive; best IoU of each test template with any library shape)", "",
              "```", json.dumps(info["expressibility"], indent=1), "```"]
    priors = info["calibration"]["priors"]
    lines += ["", "## Calibration (held-out grammar validation episodes only)", "",
              "| predictor | temperature | isotonic bins | validation Brier | base-rate Brier | answered pixels |",
              "|---|---:|---:|---:|---:|---:|"]
    for name, entry in priors.items():
        lines.append(f"| {name} | {entry.get('tau', '—')} | {entry['bins']} | {entry['validation_brier']:.4f} | "
                     f"{entry['validation_brier_of_constant_base_rate']:.4f} | {entry['unknown_pixels']} |")
    protected = info["protected"]
    status = (f"PROTECTED FILES CHANGED: {protected['error']}" if "error" in protected
              else f"Protected files verified unchanged: {protected['verified_files']}.")
    lines += ["", f"Device: {info['device']}. {status}", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run, finish, verify

def run(output, smoke):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_7c") from None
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
        for other in RESULTS_DIR.glob("*/protocol_used.json"):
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
    log(f"Stage 7.7C evaluation -> {output} (smoke={smoke}, device={device})", log_path)
    libs = libraries()
    calibration = calibrate(settings, libs)
    write_json(output / "calibration.json", calibration)
    log("calibration (validation data only): " + ", ".join(
        f"{name} tau {entry.get('tau', '-')} Brier {entry['validation_brier']:.4f}" for name, entry in calibration["priors"].items()),
        log_path)
    write_json(output / "expressibility.json", expressibility(settings, libs))
    models = load_networks(device)
    log("evaluating the test scenes once", log_path)
    raw, examples, digest = evaluate_test(settings, models, calibration, device, log_path)
    np.savez_compressed(output / "raw_metrics.npz", **raw)
    np.savez_compressed(output / "examples.npz", **examples)
    write_json(output / "dataset_sha256.json", {"test": digest})
    finish(output)


def finish(output):
    output = output.resolve()
    for name in ("protocol_used.json", "environment.json", "calibration.json", "expressibility.json", "raw_metrics.npz",
                 "examples.npz", "dataset_sha256.json"):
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
            "calibration": json.loads((output / "calibration.json").read_text()),
            "expressibility": json.loads((output / "expressibility.json").read_text()), "verdicts": summary["verdicts"]}
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", {key: value for key, value in info.items() if key != "calibration"})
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
    libs = libraries()
    calibration = calibrate(settings, libs)
    if calibration != json.loads((output / "calibration.json").read_text()):
        raise AssertionError("calibration does not re-derive from the validation data")
    if expressibility(settings, libs) != json.loads((output / "expressibility.json").read_text()):
        raise AssertionError("expressibility does not re-derive")
    raw = dict(np.load(output / "raw_metrics.npz"))
    if summarize(raw, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    if regenerate_test_digest(settings) != json.loads((output / "dataset_sha256.json").read_text())["test"]:
        raise AssertionError("test data do not regenerate exactly")
    device = pick_device()
    models = load_networks(device)
    polygons, references, largest = frozen_polygon_family(), ReferenceCache(), 0.
    held_out = compositions_shapes(settings)
    for scene in range(min(replay_scenes, settings["test_scenes"])):
        sums, diagnostics, shape_names, _ = scene_evaluation(settings, scene, models, references, polygons, held_out, libs,
                                                             calibration, device)
        old = raw["sums"][scene]
        if not np.array_equal(sums[..., :2], old[..., :2]):
            raise AssertionError("replay changes the region pixel counts")
        largest = max(largest, float(np.max(np.abs(sums - old) / np.maximum(1, np.abs(old)))))
        if not np.allclose(diagnostics, raw["diagnostics"][scene], rtol=0, atol=1e-9, equal_nan=True):
            raise AssertionError("replay changes the diagnostics")
        if not np.array_equal(shape_names.astype(str), raw["shape_names"][scene]):
            raise AssertionError("replay changes the shapes")
    if largest > 1e-6:
        raise AssertionError(f"replay differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True, "test_data_regenerated": True,
              "runtime_no_leak_checks_rerun_on_all_test_scenes": True, "calibration_rederived": True,
              "expressibility_rederived": True, "replay_scenes": replay_scenes,
              "completion_consistency_checked_on_replayed_scenes": True, "replay_max_relative_difference": largest,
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
