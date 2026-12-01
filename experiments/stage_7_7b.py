"""Stage 7.7B: do generic structural priors complete the not-yet-seen parts of unfamiliar objects?

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_7b.py --write-protocol
  .venv/bin/python experiments/stage_7_7b.py --snapshot-protected
  .venv/bin/python experiments/stage_7_7b.py --output results/stage_7_7b/<run>
  .venv/bin/python experiments/stage_7_7b.py --smoke --output results/stage_7_7b/<smoke run>
  .venv/bin/python experiments/stage_7_7b.py --verify results/stage_7_7b/<run>
  .venv/bin/python experiments/stage_7_7b.py --finish results/stage_7_7b/<run>   (only if the write-up crashed
      after the metrics were saved; it re-reads saved metrics and never re-evaluates)

Same scene design as Stage 7.7A (the seven Stage 7.6 families, corrected v2 renderer, three conditions), on
fresh seeds. Every predictor except the network and the oracle starts from the Stage 7.7A object memory:
hidden pixels whose object-relative point was observed earlier are answered by memory, as in the 7.7A hybrid.
Hidden pixels not observed so far are answered by:
- the learned v2 temporal network (hybrid, the 7.7A predictor)
- near: proximity to the seen object cells
- smooth: harmonic (minimum-energy) interpolation of the memory into the unseen cells
- convex: closure, the signed distance to the convex hull of the seen object cells
Each prior's feature is mapped to a probability by the same isotonic (monotone) calibration, fitted on familiar
validation data only.
The *_perfect controls run the same priors on privileged perfect evidence (true visible occupancy, true
motion). In frames where the memory holds no object evidence, each completion predictor equals its hybrid
(memory on the hidden pixels it remembers, the network elsewhere).

Primary metric: plain Brier (proper). Primary region: the whole hidden strip, defined by the validity mask only.
The runner writes sufficient statistics, prespecified contrasts, ratio estimands and the verdicts obtained by
applying the frozen rules mechanically.
"""
import argparse
from dataclasses import asdict
import hashlib
import importlib.metadata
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
from experiments.stage_7_4_7_6_v2 import ReferenceCache
from experiments.stage_7_7a import (
    ALPHA_GRID, CALIBRATION, DILATION, FALLBACK, MIN_COUNT, NETWORK_RUN, NETWORK_SEEDS, SMOKE_CALIBRATION,
    calibrate as calibrate_memory, intensity_probability, ratio_estimate, scene_arrays,
)
from src.underwater_benchmark import (
    FAMILIAR_SHAPES, OBJECT_SIZE, STEPS, TEST_OCCLUSION_FRACTIONS, VALIDATION_SEED, array_sha256, build_episode,
    draw_scene, frozen_polygon_family,
)
from src.underwater_benchmark_v2 import familiar_dataset_v2
from src.underwater_completion import (
    CALIBRATION_BINS, EVIDENCE, HULL_CLIP, MIN_COMPONENT, NEAR_CLIP, PRIORS, REGION_NAMES, completion_features, fit_isotonic,
    isotonic_probability, prior_input,
    prior_probability, region_masks, region_sums,
)
from src.underwater_discovery import family_template
from src.underwater_environment import CONDITIONS, shape_mask
from src.underwater_environment_v2 import environment_description
from src.underwater_memory import estimate_offsets, memory_predictions, pixel_categories
from src.underwater_metrics import paired_bootstrap
from src.underwater_models import PerceptionNet
from src.underwater_retest_v2 import DISCOVERY_FAMILIES, SHIFTED_FAMILIES

PROTOCOL_FILE = ROOT / "research" / "stage_7_7b" / "protocol.json"
PILOT_FILE = ROOT / "research" / "stage_7_7b" / "power_pilot.json"
MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_7b.json"
RESULTS_DIR = ROOT / "results" / "stage_7_7b"
MEMORY_RUN = ROOT / "results" / "stage_7_7a" / "20261129_memory_v1"   # its perception and alpha must reproduce exactly
# Seeds of this study; none occurs in any earlier file (tests/test_stage_7_7b.py scans for them).
TEST_SEED_7_7B = 778300
BOOTSTRAP_SEED_7_7B = 778900
SMOKE_SEEDS_7_7B = {"test": 799801, "pilot": 799802, "unit_tests": 799803, "design_checks": 799804}
# The number of test scenes is read from the power-pilot record (research/stage_7_7b/power_pilot.json), so the
# analysis code does not change after the pilot (its SHA-256 at pilot time must equal the frozen code's).
SMOKE_SCENES = 2
CONDITION_NAMES = tuple(CONDITIONS)
SOURCES = ("src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
           "src/underwater_benchmark_v2.py", "src/underwater_models.py", "src/underwater_reference.py",
           "src/underwater_reference_v2.py", "src/underwater_metrics.py", "src/underwater_generative.py",
           "src/underwater_forecast.py", "src/underwater_discovery.py", "src/underwater_retest_v2.py",
           "src/underwater_memory.py", "src/underwater_completion.py", "experiments/stage_7_2.py",
           "experiments/stage_7_4_7_6_v2.py", "experiments/stage_7_7a.py", "experiments/stage_7_7b.py",
           "experiments/stage_7_7b_pilot.py", "tests/test_stage_7_7b.py")
ANALYSIS_CODE = ("src/underwater_completion.py", "experiments/stage_7_7b.py", "experiments/stage_7_7b_pilot.py",
                 "src/underwater_memory.py", "experiments/stage_7_7a.py")   # the last two: frozen 7.7A code it imports

SEEDED = ("v2_temporal", "hybrid", "near", "smooth", "convex", "hybrid_perfect", "near_perfect", "smooth_perfect",
          "convex_perfect")
UNSEEDED = ("family_oracle",)
LABELS = SEEDED + UNSEEDED
# Stored regions are REGION_NAMES (categories 2, 3, 4 and 'far'); the analysis regions are sums of them.
REGIONS = {"memory": (0,), "predictive": (1,), "never_seen": (2,), "completion": (1, 2), "hidden": (0, 1, 2),
           "far": (3,), "strip": (0, 1, 2, 3)}
REGION_LIST = tuple(REGIONS)
METRICS = ("brier", "balanced_brier", "object_recall", "false_positive_rate", "object_brier", "background_brier")
GROUPS = {"unfamiliar_pooled": SHIFTED_FAMILIES, "shape_unfamiliar": ("polygons", "geometry", "combined"),
          "size_or_motion": ("scale_10", "scale_20", "motion")}
TABLE_FAMILIES = DISCOVERY_FAMILIES + tuple(GROUPS)
DIAGNOSTICS = ("answered_by_prior_est", "answered_by_prior_perfect", "evidence_frames_est", "evidence_frames_perfect",
               "exact_offset_est")
VIS_FAMILIES = ("geometry", "combined", "scale_20", "scale_10", "motion", "familiar")   # never the frozen polygons


def instances(labels=LABELS, seeds=NETWORK_SEEDS):
    out = []
    for label in labels:
        out += [f"{label}_s{seed}" for seed in seeds] if label in SEEDED else [label]
    return out


# ----------------------------------------------------------------------------- prespecified contrasts and rules

def _c(cid, first, second, region, role, family="unfamiliar_pooled", metric="brier", condition="all"):
    return {"id": cid, "first": first, "second": second, "region": region, "family": family, "metric": metric,
            "condition": condition, "role": role}


_PRACTICAL = (("P1", "smooth", "hybrid"), ("P2", "convex", "hybrid"))
_STRUCTURE = (("P3", "smooth", "near"), ("P4", "convex", "near"))
CONTRASTS = [
    _c("P1_smooth_vs_network", "smooth", "hybrid", "strip",
       "primary (practical): negative = the smoothness prior beats the learned network where memory is silent"),
    _c("P2_convex_vs_network", "convex", "hybrid", "strip",
       "primary (practical): negative = the closure prior beats the learned network where memory is silent"),
    _c("P3_smooth_vs_near", "smooth", "near", "strip", "primary (structure): negative = smoothness adds to proximity"),
    _c("P4_convex_vs_near", "convex", "near", "strip", "primary (structure): negative = closure adds to proximity"),
    _c("P3_completion", "smooth", "near", "completion", "structure, mechanism (categories 3+4)"),
    _c("P4_completion", "convex", "near", "completion", "structure, mechanism (categories 3+4)"),
    _c("P3_far", "smooth", "near", "far", "structure, mechanism (hidden background away from the object)"),
    _c("P4_far", "convex", "near", "far", "structure, mechanism (hidden background away from the object)"),
    *[_c(f"{cid}_{region}", first, second, region, "mechanism")
      for cid, first, second in _PRACTICAL for region in ("completion", "predictive", "never_seen", "far")],
    *[_c(f"{cid}_completion_balanced", first, second, "completion",
         "co-reported (balanced Brier; improper, for comparability with Stage 7.7A)", metric="balanced_brier")
      for cid, first, second in _PRACTICAL],
    _c("N1_near_vs_network", "near", "hybrid", "strip", "reference: proximity alone vs the learned network"),
    _c("N1_completion", "near", "hybrid", "completion", "reference, mechanism"),
    _c("S1_smooth_vs_convex", "smooth", "convex", "strip", "secondary"),
    _c("S1_completion", "smooth", "convex", "completion", "secondary, mechanism"),
    *[_c(f"{cid}_{group}", first, second, "strip", "secondary (family group)", family=group)
      for group in ("shape_unfamiliar", "size_or_motion") for cid, first, second in _PRACTICAL + _STRUCTURE],
    *[_c(f"{cid}_{family}", first, second, "strip", "secondary (per family)", family=family)
      for cid, first, second in _PRACTICAL for family in DISCOVERY_FAMILIES],
    *[_c(f"{cid}_{condition}", first, second, "strip", f"secondary ({condition} water)", condition=condition)
      for condition in ("clean", "high") for cid, first, second in _PRACTICAL],
    _c("C1_smooth_perfect_vs_network", "smooth_perfect", "hybrid_perfect", "strip", "ceiling (privileged evidence)"),
    _c("C2_convex_perfect_vs_network", "convex_perfect", "hybrid_perfect", "strip", "ceiling (privileged evidence)"),
    _c("C3_smooth_perfect_vs_near_perfect", "smooth_perfect", "near_perfect", "strip", "ceiling, structure"),
    _c("C4_convex_perfect_vs_near_perfect", "convex_perfect", "near_perfect", "strip", "ceiling, structure"),
    _c("C1_completion", "smooth_perfect", "hybrid_perfect", "completion", "ceiling, mechanism"),
    _c("C2_completion", "convex_perfect", "hybrid_perfect", "completion", "ceiling, mechanism"),
    _c("E1_smooth_evidence_cost", "smooth", "smooth_perfect", "completion",
       "cost of estimated evidence (perception + alignment); positive = estimated evidence costs accuracy"),
    _c("E2_convex_evidence_cost", "convex", "convex_perfect", "completion", "cost of estimated evidence"),
]


def _r(numerator, denominator, meaning, families="unfamiliar_pooled"):
    return {"numerator": numerator, "denominator": denominator, "families": families, "meaning": meaning}


# Ratio estimands: squared errors summed over the families of the group, shapes, conditions and scenes (seeded
# predictors averaged over seeds); ratio of sums; numerator and denominator resampled jointly by scene.
RATIOS = {
    "share_memory": _r(("excess", "memory"), ("excess", "hidden"), "replication of 7.7A: share of the network's "
                       "box hidden-region excess over the family oracle in the memory category (2)"),
    "share_predictive": _r(("excess", "predictive"), ("excess", "hidden"), "replication: share in category 3"),
    "share_never_seen": _r(("excess", "never_seen"), ("excess", "hidden"), "replication: share in category 4"),
    "removed_hidden_hybrid": _r(("gain", "hidden", "hybrid"), ("excess", "hidden"),
                                "replication of the 7.7A headline (box categories 2-4, memory + network)"),
    **{f"removed_strip_{label}": _r(("gain", "strip", label), ("excess", "strip"),
                                    ("CO-HEADLINE: " if label in ("smooth", "convex") else "")
                                    + f"fraction of the network's whole-strip excess over the oracle removed by {label} "
                                      "(proper region: defined by the validity mask only)")
       for label in ("hybrid", "near", "smooth", "convex")},
    **{f"added_strip_{label}": _r(("added", "strip", label), ("excess", "strip"),
                                  f"what {label} adds beyond memory: (hybrid - {label}) squared error over the network's "
                                  "strip excess (equals removed_strip_" + label + " - removed_strip_hybrid); report next to R5")
       for label in ("near", "smooth", "convex")},
    **{f"removed_completion_{label}": _r(("gain", "completion", label), ("excess", "completion"),
                                         f"mechanism: fraction of the network's category 3+4 excess removed by {label} "
                                         "(box region, selected with the true position)")
       for label in ("near", "smooth", "convex", "near_perfect", "smooth_perfect", "convex_perfect")},
    **{f"removed_hidden_{label}": _r(("gain", "hidden", label), ("excess", "hidden"),
                                     f"box categories 2-4 removed by {label} (comparable with the 7.7A headline)")
       for label in ("smooth", "convex")},
    **{f"removed_{region}_{label}_{group}": _r(("gain", region, label), ("excess", region),
                                               f"{region} ratio for {label}, {group} families", families=group)
       for region in ("strip", "completion") for label in ("smooth", "convex")
       for group in ("shape_unfamiliar", "size_or_motion")},
}
DECISION_RULES = {
    "interval": "scene-paired percentile bootstrap 95% interval (2,000 resamples); 'above 0' means lower end > 0, "
                "'below 0' means upper end < 0; every three-way rule returns 'undefined' when no scene defines the contrast",
    "R1_smooth_beats_network": {"uses": "P1_smooth_vs_network", "supported": "below 0", "contradicted": "above 0",
                                "null": "includes 0"},
    "R2_convex_beats_network": {"uses": "P2_convex_vs_network", "supported": "below 0", "contradicted": "above 0",
                                "null": "includes 0"},
    "R3_smoothness_beyond_proximity": {"uses": "P3_smooth_vs_near (strip)", "supported": "below 0",
                                       "contradicted": "above 0", "null": "includes 0"},
    "R3m_smoothness_beyond_proximity_completion": {"uses": "P3_completion (categories 3+4, mechanism)",
                                                   "supported": "below 0", "contradicted": "above 0", "null": "includes 0"},
    "R4_closure_beyond_proximity": {"uses": "P4_convex_vs_near (strip)", "supported": "below 0",
                                    "contradicted": "above 0", "null": "includes 0"},
    "R4m_closure_beyond_proximity_completion": {"uses": "P4_completion (categories 3+4, mechanism)",
                                                "supported": "below 0", "contradicted": "above 0", "null": "includes 0"},
    **{f"R5_how_much_memory_and_{prior}_solve": {
        "uses": f"removed_strip_{prior}",
        "most": "interval lower end >= 0.5", "less_than_half": "interval upper end < 0.5", "unresolved": "otherwise",
        "not_estimable": "the bootstrap interval of the denominator (the network's strip excess over the oracle) includes 0"}
       for prior in ("smooth", "convex")},
    "descriptive": "removed_completion_* (mechanism; box region selected with the true position, which can favour hedging) "
                   "and the *_perfect ceilings carry no verdict",
    "ratio_definition": "ratio of sums over scenes (not a mean of per-scene ratios); numerator and denominator resampled "
                        "jointly by scene; excess = network minus oracle squared error, gain = network minus predictor "
                        "squared error, both summed over the named region, the group's families, both shapes and the "
                        "three conditions",
    "restart_policy": "an evaluation may be restarted after a crash only if no metrics file (raw_metrics.npz, summary.json) "
                      "was written; every attempt is logged in execution.log and any restart is disclosed",
}


# ----------------------------------------------------------------------------- protocol

def checkpoint_paths():
    return {f"v2_temporal_s{seed}": ROOT / NETWORK_RUN / "training" / "checkpoints" / f"temporal_seed{seed}.pt"
            for seed in NETWORK_SEEDS}


def protocol_settings(smoke=False, pilot=False):
    pilot_record = json.loads(PILOT_FILE.read_text()) if PILOT_FILE.exists() else None
    if not smoke and not pilot:
        if pilot_record is None:
            raise AssertionError("run the power pilot first (experiments/stage_7_7b_pilot.py)")
        changed = [name for name, digest in pilot_record["sha256_at_pilot"].items() if sha(ROOT / name) != digest]
        if changed:
            raise AssertionError(f"analysis code changed after the power pilot: {changed}")
    seed = SMOKE_SEEDS_7_7B["test"] if smoke else SMOKE_SEEDS_7_7B["pilot"] if pilot else TEST_SEED_7_7B
    scenes = SMOKE_SCENES if smoke else None if pilot else int(pilot_record["chosen_test_scenes"])
    settings = {
        "stage": "7.7B", "part": "generic structural completion of unfamiliar objects", "version": 1, "smoke": smoke,
        "pilot": pilot,
        "question": "Do generic, shape-agnostic structural priors (smoothness; closure/convexity), applied to object-centric "
                    "memory, reconstruct the not-yet-seen parts of unfamiliar objects better than the learned network? "
                    "Do they add anything beyond proximity to the seen part? How much of the hidden-region problem do "
                    "memory and a generic prior solve together, and how much would the priors solve with perfect evidence?",
        "authorization": "the user, 2026-11-29: 'You are authorized to proceed with 7.7B' (research/stage_7_7/PROPOSAL.md)",
        "environment": environment_description(),
        "renderer": "Stage 7.1-v2 render_sensor_v2 only (the corrected simulator)",
        "test_seed": seed, "test_scenes": scenes,
        "seeds": {"test": TEST_SEED_7_7B, "bootstrap": BOOTSTRAP_SEED_7_7B, "smoke_pilot_unit_design": SMOKE_SEEDS_7_7B,
                  "check": "occur in no earlier file (tests/test_stage_7_7b.py)"},
        "design": "the Stage 7.7A scene design (experiments/stage_7_7a.py scene_arrays, imported unchanged): one nuisance "
                  "draw per scene rendered for the seven Stage 7.6 families (familiar, frozen polygons cycled by scene "
                  "index, scale 10, scale 20, geometry, diagonal motion, combined); occluder width 0.10/0.25/0.40 by scene "
                  "index modulo 3; three conditions; runtime no-leak checks on every scene",
        "families": list(DISCOVERY_FAMILIES), "family_groups": {k: list(v) for k, v in GROUPS.items()},
        "family_shapes": "familiar, scale_10, scale_20, motion: square and triangle (about convex); geometry and combined: "
                         "crescent and chevron (non-convex); polygons: frozen random star-shaped polygons (generally "
                         "non-convex). The closure prior is right for the first group and wrong for the second by "
                         "construction; the frozen polygon generator is not part of any prior",
        "conditions": {name: asdict(config) for name, config in CONDITIONS.items()},
        "memory": {
            "source": "Stage 7.7A, unchanged: src/underwater_memory.py (ObjectMemory, estimate_offsets, memory_predictions) "
                      "and experiments/stage_7_7a.py calibrate (intensity perception refit on v2 familiar training "
                      "episodes, alpha chosen on v2 familiar validation episodes)",
            "reproduction_check": f"outside smoke runs the calibration must equal {MEMORY_RUN.relative_to(ROOT)}/calibration.json",
            "alpha_grid": ALPHA_GRID, "fallback": FALLBACK, "min_count": MIN_COUNT},
        "unknown_pixels": "hidden pixels whose object-relative cell has never been observed (memory count 0), in evidence "
                          f"frames (the memory window holds a known cell with soft value >= {EVIDENCE}); these are the only "
                          "pixels on which the completion predictors differ from the hybrid",
        "priors": {
            "near": f"Chebyshev distance d to the nearest known object cell (not capped inside the image; {NEAR_CLIP} = no "
                    "object cell); calibrated on -d",
            "smooth": "harmonic interpolation h of the soft memory values of all known cells into the unknown cells (5-point "
                      "Laplacian, zero flux across the image border), solved exactly by block-tridiagonal elimination; "
                      "calibrated on h",
            "convex": "Euclidean signed distance d (positive inside) to the convex hull of the known object cells: inside, the "
                      "distance to the boundary; outside, minus the distance to the nearest edge or vertex; fewer than 3 hull "
                      f"vertices: minus the distance to the point or segment; no cells: -{HULL_CLIP} (not capped inside the "
                      "image); calibrated on d",
            "object_cells": f"known cells with soft value >= {EVIDENCE}, without 8-connected components of fewer than "
                            f"{MIN_COMPONENT} cells (sensor-noise detections); used by near and convex",
            "calibration": f"the same for every prior: isotonic regression (pool-adjacent-violators, weighted by pixel counts) "
                           f"of the object rate on at most {CALIBRATION_BINS} quantile bins of the oriented feature, fitted on "
                           "every unknown pixel of every evidence frame of the v2 familiar validation episodes (the Stage 7.7A "
                           "alpha-selection episodes): estimated evidence for near/smooth/convex, perfect evidence for the "
                           "*_perfect controls; no test data. Chosen over a two-parameter logistic on capped features after a "
                           "validation-only design check (the caps lumped unlike pixels and gave near and convex a probability "
                           "floor far from the object that smooth did not have)",
            "calibration_data": SMOKE_CALIBRATION if smoke else CALIBRATION},
        "predictors": {
            "v2_temporal": f"Stage 7.1-v2 retrained Stage 7.2 temporal networks from {NETWORK_RUN}/training (three seeds)",
            "hybrid": "Stage 7.7A hybrid: memory (estimated motion) on remembered hidden pixels, the network elsewhere",
            "near, smooth, convex": "the hybrid, except that unknown pixels are answered by the calibrated prior",
            "hybrid_perfect, near_perfect, smooth_perfect, convex_perfect": "PRIVILEGED: the same with the 7.7A perfect "
                                                                           "memory (true visible occupancy, true positions)",
            "family_oracle": "PRIVILEGED v2 trajectory reference that knows the family's two templates, size and motion",
            "seeds": "every predictor but the oracle uses the network on visible pixels and on hidden pixels that neither "
                     "its memory nor (in evidence frames) its prior answers, so each is evaluated once per network seed "
                     "and averaged; outside evidence frames each completion predictor equals its hybrid"},
        "network_checkpoint_sha256": {str(path.relative_to(ROOT)): sha(path) for path in checkpoint_paths().values()},
        "regions": {"memory": "category 2", "predictive": "category 3", "never_seen": "category 4",
                    "completion": "categories 3 + 4", "hidden": "categories 2 + 3 + 4 (the 7.7A hidden region)",
                    "far": "hidden pixels outside the object's box dilated by 2 px (background only)",
                    "strip": "every hidden pixel (PRIMARY: defined by the validity mask only)",
                    "categories": f"Stage 7.7A pixel_categories (evaluator-only, true positions, dilation {DILATION})"},
        "metrics": {"brier": "PRIMARY: mean squared error over all pixels of the region (proper)",
                    "balanced_brier": "0.5 (object mean + background mean); improper, rewards hedging; co-reported only",
                    "object_recall": "object pixels with p >= 0.5", "false_positive_rate": "background pixels with p >= 0.5",
                    "object_brier": "mean squared error on object pixels",
                    "background_brier": "mean squared error on background pixels",
                    "pooling": "statistics summed over the 12 frames of a sequence, then the metric; shapes averaged per "
                               "scene; network seeds averaged; conditions averaged ('all'); a family group = mean of its "
                               "families"},
        "contrasts": CONTRASTS, "ratios": RATIOS, "decision_rules": DECISION_RULES,
        "bootstrap": {"replicates": 50 if smoke else 2000, "seed": BOOTSTRAP_SEED_7_7B},
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
        "power_pilot": None if (smoke or pilot or pilot_record is None) else {
            "file": "research/stage_7_7b/power_pilot.json", "sha256": sha(PILOT_FILE), "rule": pilot_record["rule"],
            "chosen_test_scenes": pilot_record["chosen_test_scenes"]},
        "visualization": {"candidate_families": list(VIS_FAMILIES), "min_object_pixel_frames": 100,
                          "rule": "the first scene (in order) in which some candidate (family, shape) has at least "
                                  "min_object_pixel_frames category 3+4 object pixel-frames; in it, the candidate with the "
                                  "most (ties: candidate order, shape 0 first); if no scene qualifies, scene 0's best. "
                                  "Geometry only (true positions, masks, occupancy), applied before any prediction is looked at",
                          "conditions": ["clean", "high"], "frames": [0, 3, 6, 9, 11], "network_seed": NETWORK_SEEDS[0]},
        "known_caveats": [
            "one simplified 2-D unitless toy; rigidity and pure translation are exactly true in this simulator",
            "calibration uses familiar shapes only (squares and triangles, where closure is exactly true), so the closure "
            "prior's confidence is tuned where it is right; its losses on non-convex families are partly overconfidence",
            "the priors answer only in evidence frames; elsewhere each completion predictor equals its hybrid, so P1-P4 "
            "isolate the priors exactly where they answer",
            "predictions are stored as float32 (as in Stage 7.7A); this can move a probability within 6e-8 of 0.5 across "
            "the 0.5 threshold of recall and false-positive counts, and does not affect any Brier score",
            "execution.log is not hashed (it records restarts and is appended after hashing), as in Stage 7.7A",
            "the validity mask is supplied; the categories use the true positions (evaluator-only); the box regions favour "
            "predictors that put object mass near the seen object, which is why the primary region is the whole strip",
            "the family oracle and the *_perfect controls are privileged",
            "three network seeds; intervals are conditional on those networks",
            "no multiplicity correction; the primaries are P1-P4 and the co-headlines removed_strip_smooth/convex"],
    }
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    if not PILOT_FILE.exists():
        raise FileNotFoundError("run the power pilot first (experiments/stage_7_7b_pilot.py)")
    write_json(PROTOCOL_FILE, protocol_settings())
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


def protected_files():
    """Every earlier file (including all of Stage 7.1-v2, 7.4/7.6-v2 and 7.7A), hashed right before the single evaluation."""
    skip = ("research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/final_verification.log",
            "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json",
            "research/stage_7/STAGE_7_REPORT.md", "experiments/stage_7_manifest.py",
            "research/stage_7/protected_sha256_before_stage_7_7b.json", "research/stage_7_7/",   # living roadmap
            "research/stage_7_7b/", "results/stage_7_7b/", "experiments/stage_7_7b", "tests/test_stage_7_7b.py",
            "src/underwater_completion.py")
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

def familiar_positions(seed, count, occupancy):
    """True top-left positions of familiar episodes, rebuilt exactly as familiar_dataset_v2 builds them."""
    out = np.zeros((count, STEPS, 2), dtype=int)
    for index in range(count):
        name = FAMILIAR_SHAPES[index % 2]
        latent = build_episode(draw_scene(seed, index), shape_mask(name, OBJECT_SIZE), name, f"familiar_{seed}", index)
        if not np.array_equal(latent.occupancy, occupancy[index]):
            raise AssertionError("a rebuilt familiar episode differs from the validation data")
        out[index] = [[state.row, state.col] for state in latent.states]
    return out


def calibrate(settings):
    """Stage 7.7A perception and alpha (reproduced exactly), then the prior logistics. No test data."""
    sizes = settings["priors"]["calibration_data"]
    base = calibrate_memory({"memory": {"calibration_data": sizes}})
    if not settings["smoke"] and base != json.loads((MEMORY_RUN / "calibration.json").read_text()):
        raise AssertionError("the Stage 7.7A perception and alpha do not reproduce")
    validation = familiar_dataset_v2(VALIDATION_SEED, sizes["validation_episodes"])
    positions = familiar_positions(VALIDATION_SEED, sizes["validation_episodes"], validation["occupancy"])
    p = intensity_probability(validation["frames"], validation["masks"], base["intensity_weights"])
    alpha, always = base["alpha"], np.ones(p.shape[1], dtype=bool)
    pools = {prior + suffix: ([], []) for suffix in ("", "_perfect") for prior in PRIORS}
    for i in range(len(p)):
        masks, truth = validation["masks"][i], validation["occupancy"][i]
        offsets, anchored = estimate_offsets(p[i], masks)
        visible_truth = np.where(masks, truth, False).astype(float)
        for suffix, features in (("", completion_features(p[i], masks, offsets, anchored, alpha)),
                                 ("_perfect", completion_features(visible_truth, masks, positions[i], always, alpha))):
            unknown = features["unknown"]
            for prior in PRIORS:
                pools[prior + suffix][0].append(prior_input(prior, features[prior][unknown]))
                pools[prior + suffix][1].append(truth[unknown])
    priors = {}
    for name, (xs, ys) in pools.items():
        x, y = np.concatenate(xs), np.concatenate(ys).astype(float)
        fit = fit_isotonic(x, y)
        fitted = isotonic_probability(x, fit)
        priors[name] = {**fit, "bins": len(fit["values"]), "validation_brier": float(((fitted - y) ** 2).mean()),
                        "validation_brier_of_constant_base_rate": float(y.mean() * (1 - y.mean())),
                        "unknown_pixels": int(len(y)), "object_rate": float(y.mean())}
    return {"memory": base, "priors": priors, "validation_positions_sha256": array_sha256(positions)}


# ----------------------------------------------------------------------------- evaluation of one scene

def load_networks(device):
    models = {}
    for name, path in checkpoint_paths().items():
        model = PerceptionNet(temporal=True)
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=False)["state_dict"])
        models[name] = model.to(device).eval()
    return models


def scene_evaluation(settings, scene, models, references, polygons, calibration, device, keep=None):
    """Sufficient statistics [F, S, C, instance, stored region, 6] and diagnostics [F, S, C, 5] of one scene."""
    keys, families, frames, masks, truths, positions, sizes, names = scene_arrays(settings, scene, polygons)
    n, steps = len(keys), frames.shape[1]
    names_all = instances()
    predictions = {name: np.zeros(truths.shape, dtype=np.float32) for name in names_all}
    for name in instances(("v2_temporal",)):
        predictions[name] = predict(models[name], frames, masks, device)
    weights, alpha = calibration["memory"]["intensity_weights"], calibration["memory"]["alpha"]
    perception = intensity_probability(frames, masks, weights)
    always = np.ones(steps, dtype=bool)
    unknown = {"est": np.zeros(truths.shape, dtype=bool), "perfect": np.zeros(truths.shape, dtype=bool)}
    diagnostics = np.full((n, len(DIAGNOSTICS)), np.nan)
    for k in range(n):
        offsets, anchored = estimate_offsets(perception[k], masks[k])
        visible_truth = np.where(masks[k], truths[k], False).astype(float)
        evidence = {}
        for variant, q, frame_offsets, frame_anchored in (("est", perception[k], offsets, anchored),
                                                          ("perfect", visible_truth, positions[k], always)):
            memory, remembered = memory_predictions(q, masks[k], frame_offsets, frame_anchored, FALLBACK, alpha, MIN_COUNT)
            features = completion_features(q, masks[k], frame_offsets, frame_anchored, alpha)
            expected = ~masks[k] & ~remembered & features["evidence"][:, None, None]
            if not np.array_equal(features["unknown"], expected):
                raise AssertionError("the priors must answer exactly the hidden pixels the memory cannot answer")
            suffix = "" if variant == "est" else "_perfect"
            values = {prior: prior_probability(prior, features[prior], calibration["priors"][prior + suffix])
                      for prior in PRIORS}
            for seed in NETWORK_SEEDS:
                base = np.where(remembered, memory, predictions[f"v2_temporal_s{seed}"][k])
                predictions[f"hybrid{suffix}_s{seed}"][k] = base
                for prior in PRIORS:
                    predictions[f"{prior}{suffix}_s{seed}"][k] = np.where(features["unknown"], values[prior], base)
            unknown[variant][k] = features["unknown"]
            evidence[variant] = features["evidence"].mean()
        first = np.nonzero(anchored)[0]
        exact = (offsets[first] == positions[k][first] - positions[k][first[0]]).all(1).mean() if len(first) else np.nan
        diagnostics[k, 2:] = [evidence["est"], evidence["perfect"], exact]
        f, s, c = keys[k]
        shapes, size, motion_family = families[DISCOVERY_FAMILIES[f]]
        templates = [family_template(name, size, polygons) for name in shapes]
        oracle = references.get(shapes, templates, motion_family, CONDITION_NAMES[c], "v2")
        trajectory = oracle.trajectory_weights(frames[k], masks[k], (len(shapes),))[len(shapes)]
        predictions["family_oracle"][k] = np.stack([oracle.future_marginal(trajectory[t], t) for t in range(steps)])
    sums = np.zeros((len(DISCOVERY_FAMILIES), 2, len(CONDITION_NAMES), len(names_all), len(REGION_NAMES), 6))
    diag = np.full((len(DISCOVERY_FAMILIES), 2, len(CONDITION_NAMES), len(DIAGNOSTICS)), np.nan)
    categories, regions = {}, {}
    for k, (f, s, c) in enumerate(keys):
        if (f, s) not in categories:  # masks and positions do not depend on the condition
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
    return sums, diag, names, array_sha256(frames, masks, truths)


def evaluate_test(settings, models, calibration, device, log_path, scenes=None):
    """All test scenes: (raw arrays, example arrays, data digest). Nothing is written here."""
    scenes = settings["test_scenes"] if scenes is None else scenes
    polygons, references = frozen_polygon_family(), ReferenceCache()
    names_all = instances()
    sums = np.zeros((scenes, len(DISCOVERY_FAMILIES), 2, len(CONDITION_NAMES), len(names_all), len(REGION_NAMES), 6))
    diagnostics = np.zeros((scenes, len(DISCOVERY_FAMILIES), 2, len(CONDITION_NAMES), len(DIAGNOSTICS)))
    shape_names = np.empty((scenes, len(DISCOVERY_FAMILIES), 2), dtype=object)
    vis = settings["visualization"]
    digest, started, examples, found = hashlib.sha256(), time.time(), {}, False
    for scene in range(scenes):
        keep = None if found else {}
        sums[scene], diagnostics[scene], shape_names[scene], data_hash = scene_evaluation(
            settings, scene, models, references, polygons, calibration, device, keep)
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
               families=np.array(DISCOVERY_FAMILIES), conditions=np.array(CONDITION_NAMES), regions=np.array(REGION_NAMES),
               diagnostic_names=np.array(DIAGNOSTICS),
               occlusion_fraction=np.array([TEST_OCCLUSION_FRACTIONS[i % 3] for i in range(scenes)]))
    return raw, examples, digest.hexdigest()


def example_arrays(keep, settings):
    """Arrays of the fixed visualization (chosen by the geometry-only rule of the protocol)."""
    vis = settings["visualization"]
    best, choice = -1, None
    for family in vis["candidate_families"]:
        f = DISCOVERY_FAMILIES.index(family)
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
        for label in ("v2_temporal", "hybrid", "near", "smooth", "convex"):
            out[f"{label}_{condition}"] = keep["predictions"][f"{label}_s{vis['network_seed']}"][k]
        out[f"family_oracle_{condition}"] = keep["predictions"]["family_oracle"][k]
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

def region_table(sums):
    """Stored regions [..., 4, 6 stats] -> analysis regions [..., 7, 6 stats] (statistics are additive)."""
    return np.stack([sums[..., list(parts), :].sum(-2) for parts in REGIONS.values()], -2)


def sequence_metrics(sums):
    """[..., 6 stats] -> [..., 6 metrics] in METRICS order; NaN where undefined."""
    n_obj, n_bg, sse_obj, sse_bg, hits, false_positives = np.moveaxis(sums, -1, 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        obj = np.where(n_obj > 0, sse_obj / n_obj, np.nan)
        bg = np.where(n_bg > 0, sse_bg / n_bg, np.nan)
        plain = np.where(n_obj + n_bg > 0, (sse_obj + sse_bg) / (n_obj + n_bg), np.nan)
        balanced = np.where((n_obj > 0) & (n_bg > 0), .5 * (obj + bg), np.nan)
        recall = np.where(n_obj > 0, hits / n_obj, np.nan)
        false_positive_rate = np.where(n_bg > 0, false_positives / n_bg, np.nan)
    return np.stack([plain, balanced, recall, false_positive_rate, obj, bg], -1)


def seed_average(values, names, axis):
    columns = []
    for label in LABELS:
        members = [i for i, name in enumerate(names) if name == label or name.rsplit("_s", 1)[0] == label]
        columns.append(nanmean(np.take(values, members, axis=axis), axis=axis))
    return np.stack(columns, axis)


def metric_table(raw):
    """[scene, family (+ groups), condition (+ all), label, region, metric]."""
    metrics = sequence_metrics(region_table(raw["sums"].astype(float)))   # [scene, F, S, C, inst, region, metric]
    per_scene = nanmean(metrics, axis=2)                                    # shapes averaged
    per_scene = seed_average(per_scene, list(raw["predictors"]), 3)         # [scene, F, C, label, region, metric]
    per_scene = np.concatenate([per_scene, nanmean(per_scene, axis=2)[:, :, None]], 2)   # condition 'all'
    groups = [nanmean(per_scene[:, [DISCOVERY_FAMILIES.index(f) for f in members]], axis=1)[:, None]
              for members in GROUPS.values()]
    return np.concatenate([per_scene, *groups], 1)


def squared_error_sums(raw, families):
    """Per scene, summed over the given families, shapes and conditions: squared error [scene, label, region]."""
    sse = raw["sums"][..., 2] + raw["sums"][..., 3]                          # [scene, F, S, C, inst, stored region]
    sse = sse[:, [DISCOVERY_FAMILIES.index(f) for f in families]].sum((1, 2, 3))   # [scene, inst, stored region]
    sse = np.stack([sse[..., list(parts)].sum(-1) for parts in REGIONS.values()], -1)
    return seed_average(sse[:, :, None], list(raw["predictors"]), 1)[:, :, 0]


def ratio_terms(sse, spec):
    """Per-scene numerator and denominator of a ratio estimand."""
    def term(kind, region, label=None):
        r = REGION_LIST.index(region)
        if kind == "added":          # what a completion predictor adds beyond the 7.7A hybrid
            return sse[:, LABELS.index("hybrid"), r] - sse[:, LABELS.index(label), r]
        net = sse[:, LABELS.index("v2_temporal"), r]
        other = sse[:, LABELS.index("family_oracle" if kind == "excess" else label), r]
        return net - other

    return term(*spec["numerator"]), term(*spec["denominator"])


def contrast_differences(spec, table):
    f = TABLE_FAMILIES.index(spec["family"])
    c = (list(CONDITION_NAMES) + ["all"]).index(spec["condition"])
    r, m = REGION_LIST.index(spec["region"]), METRICS.index(spec["metric"])
    return table[:, f, c, LABELS.index(spec["first"]), r, m] - table[:, f, c, LABELS.index(spec["second"]), r, m]


def three_way(entry):
    if entry["mean"] is None:
        return "undefined"
    if entry["high"] is not None and entry["high"] < 0:
        return "supported"
    if entry["low"] is not None and entry["low"] > 0:
        return "contradicted"
    return "null"


def how_much(ratio):
    if not ratio["estimable"]:
        return "not_estimable"
    if ratio["low"] >= .5:
        return "most"
    if ratio["high"] < .5:
        return "less_than_half"
    return "unresolved"


def verdicts(contrasts, ratios):
    by_id = {entry["id"]: entry for entry in contrasts}
    return {"R1_smooth_beats_network": three_way(by_id["P1_smooth_vs_network"]),
            "R2_convex_beats_network": three_way(by_id["P2_convex_vs_network"]),
            "R3_smoothness_beyond_proximity": three_way(by_id["P3_smooth_vs_near"]),
            "R3m_smoothness_beyond_proximity_completion": three_way(by_id["P3_completion"]),
            "R4_closure_beyond_proximity": three_way(by_id["P4_convex_vs_near"]),
            "R4m_closure_beyond_proximity_completion": three_way(by_id["P4_completion"]),
            "R5_how_much_memory_and_smooth_solve": how_much(ratios["removed_strip_smooth"]),
            "R5_how_much_memory_and_convex_solve": how_much(ratios["removed_strip_convex"])}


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
    diagnostics = raw["diagnostics"].astype(float)                       # [scene, F, S, C, diagnostic]
    for f, family in enumerate(DISCOVERY_FAMILIES):
        summary["diagnostics"][family] = {condition: {name: float(nanmean(diagnostics[:, f, :, c, d]))
                                                      for d, name in enumerate(DIAGNOSTICS)}
                                          for c, condition in enumerate(CONDITION_NAMES)}
    counts = raw["sums"][:, :, :, 0, 0, :3, 0]                            # object pixels per category (condition-independent)
    for f, family in enumerate(DISCOVERY_FAMILIES):
        totals = counts[:, f].sum((0, 1))
        hidden = totals.sum()
        summary["category_pixels"][family] = {region: float(totals[i] / hidden) if hidden else None
                                              for i, region in enumerate(REGION_NAMES[:3])}
    summary["verdicts"] = verdicts(summary["contrasts"], summary["ratios"])
    return clean_json(summary)


# ----------------------------------------------------------------------------- figures and report

FIGURE_LABELS = ("v2_temporal", "hybrid", "near", "smooth", "convex", "smooth_perfect", "convex_perfect", "family_oracle")


def make_figures(output, summary, settings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    families = list(TABLE_FAMILIES)
    fig, axes = plt.subplots(1, 3, figsize=(19, 5), sharey=False)
    for ax, region in zip(axes, ("completion", "far", "strip")):
        for i, label in enumerate(FIGURE_LABELS):
            heights = [summary["means"][fam]["all"][label][region]["brier"] for fam in families]
            ax.bar(np.arange(len(families)) + (i - len(FIGURE_LABELS) / 2) * .1, [np.nan if v is None else v for v in heights],
                   .1, label=label)
        ax.set_xticks(range(len(families)), families, rotation=45, fontsize=7)
        ax.set_title(f"{region}: plain Brier (lower is better)", fontsize=9)
    axes[0].legend(fontsize=7)
    fig.suptitle("Stage 7.7B: hidden-pixel error by region (conditions pooled; *_perfect and the oracle are privileged)",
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
             for label in ("v2_temporal", "hybrid", "near", "smooth", "convex", "family_oracle")]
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
        fig.suptitle(f"Stage 7.7B scene {int(data['scene'])}, {DISCOVERY_FAMILIES[f]} shape {s}, {condition} water "
                     "(chosen by the frozen geometry-only rule)", fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, .975))
        fig.savefig(output / f"example_{condition}.png", dpi=110)
        plt.close(fig)


def write_report(output, summary, settings, info):
    lines = ["# Stage 7.7B executed report — generic structural completion of unfamiliar objects", "",
             "Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7b/README.md`. "
             f"{settings['test_scenes']} scenes × 7 families × 2 shapes × 3 conditions, v2 renderer, seed {settings['test_seed']}. "
             "Every row except the oracle averages three network seeds; *_perfect and family_oracle are privileged. "
             "Primary metric: plain Brier; primary region: the whole hidden strip.", "",
             "## Verdicts (frozen decision rules, applied mechanically)", ""]
    lines += [f"- **{key}**: {value}" for key, value in summary["verdicts"].items()]
    lines += ["", "## Ratio estimands (ratio of sums; joint scene bootstrap)", "",
              "| estimand | families | estimate | 95% interval | denominator interval | meaning |", "|---|---|---:|---|---|---|"]
    for name, e in summary["ratios"].items():
        ci = f"[{e['low']:.3f}, {e['high']:.3f}]" if e["estimable"] else "not estimable"
        lines.append(f"| {name} | {e['families']} | {fmt(e['estimate'], 3)} | {ci} | [{e['denominator_interval'][0]:.1f}, "
                     f"{e['denominator_interval'][1]:.1f}] | {e['meaning']} |")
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
    lines += ["", "## Hidden object pixels by category (share of hidden object pixels)", "",
              "| family | memory | predictive | never seen |", "|---|---:|---:|---:|"]
    for family, shares in summary["category_pixels"].items():
        lines.append(f"| {family} | {fmt(shares['memory'], 3)} | {fmt(shares['predictive'], 3)} | {fmt(shares['never_seen'], 3)} |")
    lines += ["", "## Diagnostics (means over scenes and shapes)", "",
              "| family | condition | " + " | ".join(DIAGNOSTICS) + " |", "|---|---|" + "---:|" * len(DIAGNOSTICS)]
    for family, entry in summary["diagnostics"].items():
        for condition in CONDITION_NAMES:
            lines.append(f"| {family} | {condition} | " + " | ".join(fmt(entry[condition][d], 3) for d in DIAGNOSTICS) + " |")
    protected = info["protected"]
    status = (f"PROTECTED FILES CHANGED: {protected['error']}" if "error" in protected
              else f"Protected files verified unchanged: {protected['verified_files']}.")
    priors = info["calibration"]["priors"]
    lines += ["", "## Calibration (familiar validation data only)", "",
              "| prior | isotonic bins | validation Brier | base-rate Brier | unknown pixels | object rate |",
              "|---|---:|---:|---:|---:|---:|"]
    for name, entry in priors.items():
        lines.append(f"| {name} | {entry['bins']} | {entry['validation_brier']:.4f} | "
                     f"{entry['validation_brier_of_constant_base_rate']:.4f} | {entry['unknown_pixels']} | "
                     f"{entry['object_rate']:.4f} |")
    memory = info["calibration"]["memory"]
    lines += ["", f"Memory calibration (Stage 7.7A, reproduced): intensity weights {memory['intensity_weights']}, "
                  f"alpha {memory['alpha']}.", f"Device: {info['device']}. {status}", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run, finish, verify

def run(output, smoke):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_7b") from None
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
    log(f"Stage 7.7B evaluation -> {output} (smoke={smoke}, device={device})", log_path)
    calibration = calibrate(settings)
    write_json(output / "calibration.json", calibration)
    log("calibration (training/validation data only): " + ", ".join(
        f"{name} Brier {entry['validation_brier']:.4f} ({entry['bins']} bins)" for name, entry in calibration["priors"].items()),
        log_path)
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
        sums, diagnostics, shape_names, _ = scene_evaluation(settings, scene, models, references, polygons, calibration,
                                                             device)
        old = raw["sums"][scene]
        if not np.array_equal(sums[..., :2], old[..., :2]):       # pixel counts depend on the data alone: exact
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
              "replay_scenes": replay_scenes, "completion_consistency_checked_on_replayed_scenes": True,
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
