"""Stage 7.7E: arbitration between imagination sources, from the first frame (novelty) and from later evidence.

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_7e.py --write-protocol
  .venv/bin/python experiments/stage_7_7e.py --snapshot-protected
  .venv/bin/python experiments/stage_7_7e.py --output results/stage_7_7e/<run>
  .venv/bin/python experiments/stage_7_7e.py --smoke --output results/stage_7_7e/<smoke run>
  .venv/bin/python experiments/stage_7_7e.py --verify results/stage_7_7e/<run>
  .venv/bin/python experiments/stage_7_7e.py --finish results/stage_7_7e/<run>

Stage 7.7D found that verification against revealed evidence arrives too late: it closed 4% of the gap between
averaging the four Stage 7.7C sources and a privileged per-family choice. Its frozen rule (R4) called for this
study. Scenes, sources and calibrations are exactly Stage 7.7C's (its scene_evaluation is called unchanged, with
this study's seeds), and verification is exactly Stage 7.7D's (eta = 3, frozen there). New here: a novelty signal
available as soon as the object is seen (src/underwater_arbitration.py: log evidence of the broad library minus
that of the familiar shapes, on the memory evidence) sets the prior trust over the sources; verification then
updates it (the arbiter). The gate's three parameters are chosen on validation episodes only. Controls: the same
arbiter with a fitted fixed prior and no novelty (fixed_prior; the direct test of novelty), the novelty gate without
verification, Stage 7.7D's verified mixture, the plain average, the four sources and the PRIVILEGED per-family best
source. Primary metric: plain Brier on the whole hidden strip, all eight families.
"""
import argparse
import hashlib
import importlib.metadata
import itertools
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import clean_json, fmt, interval, log, nanmean, pick_device, predict, sha, write_json
from experiments.stage_7_4_7_6_v2 import ReferenceCache
from experiments.stage_7_7a import NETWORK_SEEDS, SMOKE_CALIBRATION as SMOKE_MEMORY_CALIBRATION, intensity_probability, ratio_estimate
from experiments.stage_7_7b import how_much, sequence_metrics, three_way
from experiments.stage_7_7c import (
    CALIBRATION as SOURCE_CALIBRATION, FAMILIES, MEMORY_CALIBRATION, SMOKE_PRIOR_CALIBRATION, calibrate as calibrate_sources,
    checkpoint_paths, compositions_shapes, libraries, load_networks, regenerate_test_digest as regenerate_7_7c_digest,
    scene_evaluation as scene_evaluation_7_7c,
)
from experiments.stage_7_7c_train import NETWORK_SEEDS_7_7C
from experiments.stage_7_7d import ETA_EPISODES, PAIRS, SMOKE_ETA_EPISODES, SOURCE_LABELS, eta_data, sequence_sources
from src.underwater_arbitration import arbiter_weights, log_prior_trust, novelty_features, prior_trust
from src.underwater_benchmark import TEST_OCCLUSION_FRACTIONS, array_sha256, frozen_polygon_family
from src.underwater_completion import region_masks, region_sums
from src.underwater_discovery import auroc
from src.underwater_environment import CONDITIONS
from src.underwater_environment_v2 import environment_description
from src.underwater_memory import estimate_offsets
from src.underwater_metrics import paired_bootstrap
from src.underwater_retest_v2 import SHIFTED_FAMILIES
from src.underwater_verification import combine, trust_weights, verification_losses

PROTOCOL_FILE = ROOT / "research" / "stage_7_7e" / "protocol.json"
PILOT_FILE = ROOT / "research" / "stage_7_7e" / "power_pilot.json"
MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_7e.json"
RESULTS_DIR = ROOT / "results" / "stage_7_7e"
SOURCE_RUN = ROOT / "results" / "stage_7_7c" / "20261130_compositional_v1"      # its calibration must reproduce exactly
VERIFICATION_RUN = ROOT / "results" / "stage_7_7d" / "20261130_verification_v1"  # its eta is reused
# Seeds of this study; none occurs in any earlier file (tests/test_stage_7_7e.py scans for them).
TEST_SEED_7_7E = 773300
BOOTSTRAP_SEED_7_7E = 773900
TEST_SHAPES_SEED_7_7E = 773400
SMOKE_SEEDS_7_7E = {"test": 799831, "pilot": 799832, "unit_tests": 799833, "design_checks": 799834,
                    "test_shapes": 799835, "pilot_shapes": 799836}
SMOKE_SCENES = 2
ETA = 3.                                  # Stage 7.7D's frozen selection (checked against its calibration.json)
A_GRID = (-3., -2., -1., 0., 1., 2., 3.)
B_GRID = (.03, .1, .3, 1., 3.)
EPSILON_GRID = (0., 1 / 6, 1 / 3)
# The fixed prior (b = 0, no novelty) also searches a = logit(1/4): with epsilon = 1/3 that is the uniform prior, so the
# fixed-prior family contains Stage 7.7D's mixture.
FIXED_A_GRID = tuple(sorted(A_GRID + (float(-np.log(3.)),)))
# Verification is an on/off choice made on validation, for the arbiter and for the fixed prior alike: off = the prior
# alone; on = Stage 7.7D's verification with its frozen eta. (Design check 3b: with the gate selected with verification
# on, the prior alone scored better on validation, so the choice is left to validation; no eta grid is opened.)
VERIFICATION_OPTIONS = (False, True)
CONDITION_NAMES = tuple(CONDITIONS)
SOURCES = ("src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
           "src/underwater_benchmark_v2.py", "src/underwater_models.py", "src/underwater_reference.py",
           "src/underwater_reference_v2.py", "src/underwater_metrics.py", "src/underwater_generative.py",
           "src/underwater_forecast.py", "src/underwater_discovery.py", "src/underwater_retest_v2.py",
           "src/underwater_memory.py", "src/underwater_completion.py", "src/underwater_grammar.py",
           "src/underwater_compositional.py", "src/underwater_verification.py", "src/underwater_arbitration.py",
           "experiments/stage_7_2.py", "experiments/stage_7_3.py", "experiments/stage_7_4.py",
           "experiments/stage_7_4_7_6_v2.py", "experiments/stage_7_4_7_6_v2_train.py", "experiments/stage_7_7a.py",
           "experiments/stage_7_7b.py", "experiments/stage_7_7c_train.py", "experiments/stage_7_7c.py",
           "experiments/stage_7_7d.py", "experiments/stage_7_7e.py", "experiments/stage_7_7e_pilot.py",
           "tests/test_stage_7_7e.py")
ANALYSIS_CODE = tuple(name for name in SOURCES if not name.startswith("tests/"))   # every module the run imports

COMBINED = ("uniform", "mixture", "fixed_prior", "novelty_gate", "novelty_verified", "arbiter")
SEEDED = ("v2_temporal",) + SOURCE_LABELS + COMBINED
LABELS = SEEDED + ("family_oracle", "best_source_by_family")
STORED_REGIONS = tuple(f"{region}_{phase}" for phase in ("unverified", "verified")
                       for region in ("memory", "predictive", "never_seen", "far"))
REGIONS = {"memory": (0, 4), "predictive": (1, 5), "never_seen": (2, 6), "completion": (1, 2, 5, 6), "far": (3, 7),
           "strip": tuple(range(8)), "strip_unverified": (0, 1, 2, 3), "strip_verified": (4, 5, 6, 7),
           "completion_unverified": (1, 2), "completion_verified": (5, 6)}
REGION_LIST = tuple(REGIONS)
METRICS = ("brier", "balanced_brier", "object_recall", "false_positive_rate", "object_brier", "background_brier")
GROUPS = {"all_families": FAMILIES, "unfamiliar_pooled": SHIFTED_FAMILIES,
          "shape_unfamiliar": ("polygons", "geometry", "combined"), "size_or_motion": ("scale_10", "scale_20", "motion"),
          "held_out_compositions": ("compositions",)}
TABLE_FAMILIES = FAMILIES + tuple(GROUPS)
DIAGNOSTICS = ("mean_novelty", "mean_gate_familiar", "evidence_frame_fraction", "verified_frame_fraction",
               *(f"final_arbiter_weight_{label}" for label in SOURCE_LABELS))


def instances(labels=SEEDED + ("family_oracle",)):
    out = []
    for label in labels:
        if label in ("v2_temporal", "hybrid"):
            out += [f"{label}_s{seed}" for seed in NETWORK_SEEDS]
        elif label in ("hybrid_broad", "smooth", "library"):
            out += [f"{label}_s{seed}" for seed in NETWORK_SEEDS_7_7C]
        elif label in COMBINED:
            out += [f"{label}_s{i}" for i in range(len(PAIRS))]
        else:
            out.append(label)
    return out


# ----------------------------------------------------------------------------- prespecified contrasts and rules

def _c(cid, first, second, region, role, family="all_families", metric="brier", condition="all"):
    return {"id": cid, "first": first, "second": second, "region": region, "family": family, "metric": metric,
            "condition": condition, "role": role}


_PRIMARY = (("A1", "arbiter", "fixed_prior"), ("A2", "arbiter", "mixture"), ("A3", "arbiter", "library"))
CONTRASTS = [
    _c("A1_arbiter_vs_fixed_prior", "arbiter", "fixed_prior", "strip",
       "primary (MECHANISM HEADLINE): negative = the validation-selected novelty rule beats the validation-selected rule "
       "without novelty (fixed prior; each chooses its parameters and whether to verify)"),
    _c("A2_arbiter_vs_verification", "arbiter", "mixture", "strip",
       "primary: negative = the novelty-gated arbiter improves on Stage 7.7D's verification alone (uniform prior)"),
    _c("A3_arbiter_vs_library", "arbiter", "library", "strip",
       "primary (practical): negative = the arbiter beats the best single source"),
    _c("A4_arbiter_vs_uniform", "arbiter", "uniform", "strip", "secondary: against plain averaging"),
    _c("A5_verification_on_novelty_prior", "novelty_verified", "novelty_gate", "strip",
       "secondary: does Stage 7.7D's verification add on top of the same novelty prior? (validation counterpart +0.00029: "
       "it hurt; where the gate saturates it cannot move trust between the familiar network and the broad side, but with "
       "epsilon > 0 it still reallocates among the broad sources)"),
    _c("A6_novelty_gate_vs_uniform", "novelty_gate", "uniform", "strip", "secondary: novelty alone against averaging"),
    _c("A7_fixed_prior_vs_verification", "fixed_prior", "mixture", "strip",
       "secondary: what the validation-selected rule without novelty adds to Stage 7.7D's verification"),
    *[_c(f"A5_verification_on_novelty_prior_{group}", "novelty_verified", "novelty_gate", "strip",
         "secondary: verification on top of the novelty prior, by family group (does it correct gate errors under shift?)",
         family=group)
      for group in ("familiar", "unfamiliar_pooled", "shape_unfamiliar", "size_or_motion", "held_out_compositions")],
    _c("A5_verification_on_novelty_prior_high", "novelty_verified", "novelty_gate", "strip",
       "secondary: verification on top of the novelty prior in high water, where blur makes familiar shapes look novel",
       condition="high"),
    *[_c(f"{cid}_{region}", first, second, region, "mechanism")
      for cid, first, second in _PRIMARY for region in ("strip_unverified", "strip_verified", "completion")],
    *[_c(f"{cid}_{group}", first, second, "strip", "secondary (family group)", family=group)
      for group in ("unfamiliar_pooled", "shape_unfamiliar", "size_or_motion", "held_out_compositions")
      for cid, first, second in _PRIMARY],
    *[_c(f"F_arbiter_vs_{label}_familiar", "arbiter", label, "strip", "secondary: familiar shapes", family="familiar")
      for label in ("hybrid", "library", "mixture")],
    _c("F_arbiter_vs_hybrid_familiar_high", "arbiter", "hybrid", "strip",
       "secondary: familiar shapes in high water, where blur can make them look novel", family="familiar", condition="high"),
    _c("S_arbiter_vs_best_by_family", "arbiter", "best_source_by_family", "strip",
       "secondary: gap to the PRIVILEGED per-family best source (chosen in-sample)"),
    *[_c(f"{cid}_{condition}", first, second, "strip", f"secondary ({condition} water)", condition=condition)
      for condition in ("clean", "high") for cid, first, second in _PRIMARY],
]


def _r(numerator, denominator, meaning, families="all_families"):
    return {"numerator": numerator, "denominator": denominator, "families": families, "meaning": meaning}


RATIOS = {
    **{f"removed_strip_{label}": _r(("gain", "strip", label), ("excess", "strip"),
                                    ("CO-HEADLINE: " if label == "arbiter" else "")
                                    + f"fraction of the familiar network's whole-strip excess over the oracle removed by {label}")
       for label in SOURCE_LABELS + COMBINED + ("best_source_by_family",)},
    **{f"closure_{label}": _r(("added", "strip", label, "uniform"), ("added", "strip", "best_source_by_family", "uniform"),
                              ("DECISION: " if label == "arbiter" else "")
                              + f"share of the gap between plain averaging and the PRIVILEGED per-family best source closed "
                                f"by {label}")
       for label in ("mixture", "fixed_prior", "novelty_gate", "novelty_verified", "arbiter")},
}
DECISION_RULES = {
    "interval": "scene-paired percentile bootstrap 95% interval (2,000 resamples); 'above 0' means lower end > 0, "
                "'below 0' means upper end < 0; three-way rules return 'undefined' when no scene defines the contrast",
    "R1_novelty_rule_beats_no_novelty_rule": {"uses": "A1_arbiter_vs_fixed_prior", "supported": "below 0",
                                         "contradicted": "above 0", "null": "includes 0"},
    "R2_arbiter_beats_verification_alone": {"uses": "A2_arbiter_vs_verification", "supported": "below 0",
                                            "contradicted": "above 0", "null": "includes 0"},
    "R3_arbiter_beats_best_single_source": {"uses": "A3_arbiter_vs_library", "supported": "below 0",
                                            "contradicted": "above 0", "null": "includes 0"},
    "R4_arbitration_gap": {
        "uses": "closure_arbiter and its denominator (uniform minus best_source_by_family)",
        "most_closed": "denominator interval above 0 and closure lower end >= 0.5",
        "less_than_half_closed": "denominator interval above 0 and closure upper end < 0.5",
        "unresolved": "denominator interval above 0 otherwise",
        "averaging_beats_selection": "denominator interval below 0", "not_estimable": "denominator interval contains 0"},
    "R5_how_much": {"uses": "removed_strip_arbiter", "negative_excess": "the denominator (excess) interval lies below 0",
                    "most": "interval lower end >= 0.5",
                    "less_than_half": "interval upper end < 0.5", "unresolved": "otherwise",
                    "not_estimable": "the denominator interval includes 0"},
    "ratio_definition": "ratio of sums over scenes; numerator and denominator resampled jointly by scene; excess = familiar "
                        "network minus oracle; gain = familiar network minus predictor; added = base minus predictor",
    "best_source_by_family": "PRIVILEGED and in-sample: for each family, the source with the lowest strip squared error "
                             "summed over the test scenes, shapes and conditions",
    "restart_policy": "an evaluation may be restarted after a crash only if no metrics file (raw_metrics.npz, summary.json) "
                      "was written; every attempt is logged in execution.log and any restart is disclosed",
}


# ----------------------------------------------------------------------------- protocol

def protocol_settings(smoke=False, pilot=False):
    pilot_record = json.loads(PILOT_FILE.read_text()) if PILOT_FILE.exists() else None
    if not smoke and not pilot:
        if pilot_record is None:
            raise AssertionError("run the power pilot first (experiments/stage_7_7e_pilot.py)")
        changed = [name for name, digest in pilot_record["sha256_at_pilot"].items() if sha(ROOT / name) != digest]
        if changed:
            raise AssertionError(f"analysis code changed after the power pilot: {changed}")
    seed = SMOKE_SEEDS_7_7E["test"] if smoke else SMOKE_SEEDS_7_7E["pilot"] if pilot else TEST_SEED_7_7E
    scenes = SMOKE_SCENES if smoke else None if pilot else int(pilot_record["chosen_test_scenes"])
    settings = {
        "stage": "7.7E", "part": "arbitration between imagination sources", "version": 1, "smoke": smoke, "pilot": pilot,
        "question": "Can a novelty signal available as soon as the object is seen (does it look like a familiar shape?), "
                    "combined with Stage 7.7D's verification, decide whom to trust and close most of the gap between "
                    "averaging the sources and a privileged per-family choice of source?",
        "authorization": "the user, 2026-11-29 ('...then do the arbitration study if you still see it as a needed fit'); "
                         "Stage 7.7D's frozen rule R4 returned 'needed'",
        "environment": environment_description(),
        "test_seed": seed, "test_scenes": scenes,
        "compositions_shapes_seed": (SMOKE_SEEDS_7_7E["test_shapes"] if smoke else SMOKE_SEEDS_7_7E["pilot_shapes"] if pilot
                                     else TEST_SHAPES_SEED_7_7E),
        "seeds": {"test": TEST_SEED_7_7E, "bootstrap": BOOTSTRAP_SEED_7_7E, "compositions_shapes": TEST_SHAPES_SEED_7_7E,
                  "smoke_pilot_unit_design": SMOKE_SEEDS_7_7E, "check": "occur in no earlier file (tests/test_stage_7_7e.py)"},
        "scenes_and_sources": "Stage 7.7C exactly (experiments/stage_7_7c.py scene_evaluation, unchanged) with this study's "
                              "seeds; verification exactly Stage 7.7D's (src/underwater_verification.py, eta frozen there)",
        "source_calibration": {"settings": {"smoke": smoke, "memory": {"calibration_data": SMOKE_MEMORY_CALIBRATION if smoke
                                                                       else MEMORY_CALIBRATION},
                                            "calibration": {"episodes": SMOKE_PRIOR_CALIBRATION if smoke else SOURCE_CALIBRATION}},
                               "reproduction_check": f"outside smoke runs it must equal {SOURCE_RUN.relative_to(ROOT)}/calibration.json"},
        "verification": {"eta": ETA, "reproduction_check": f"outside smoke runs it must equal the eta of "
                                                           f"{VERIFICATION_RUN.relative_to(ROOT)}/calibration.json"},
        "novelty": {"module": "src/underwater_arbitration.py",
                    "definition": "on the Stage 7.7A memory window of every frame with noise-filtered object cells: log "
                                  "evidence of the broad library minus log evidence of the familiar shape space (Stage 7.7C "
                                  "library_familiar: square and triangle), with the Stage 7.7C likelihood, prior form and "
                                  "placements, at the broad library's calibrated temperature; 0 in other frames",
                    "temperature": "Stage 7.7C calibration priors['library']['tau']"},
        "arbiter": {"prior_trust": "g = sigmoid(a - b * novelty) on hybrid; (1 - g) * epsilon on hybrid_broad and on smooth; "
                                   "(1 - g) * (1 - 2 epsilon) on library",
                    "posterior_trust": "prior times exp(-eta * cumulative verification loss), normalized (Stage 7.7D losses); "
                                       "computed in log space from log g = -log(1 + exp(-z)) and log(1 - g) = "
                                       "-log(1 + exp(z)), so no prior share rounds to 0",
                    "verification": "on (Stage 7.7D's verification, eta = 3) or off (the prior alone), chosen on validation "
                                    "together with the prior's parameters; the arbiter is the validation-selected rule",
                    "novelty_gate": "the arbiter's prior alone (verification off)",
                    "novelty_verified": "the arbiter's prior with Stage 7.7D's verification (eta = 3); the arbiter equals "
                                        "novelty_gate or novelty_verified, whichever validation selected",
                    "fixed_prior": "CONTROL for novelty: the same rule with b = 0 (no novelty), so g = sigmoid(a) in every "
                                   "frame; its own (a, epsilon, verification on/off) chosen the same way from fixed_prior_a x "
                                   "epsilon x verification, a family that contains both Stage 7.7D predictors: the uniform "
                                   "average (a = -log 3, epsilon = 1/3, off) and the mixture (the same prior, on)",
                    "grid": {"a": A_GRID, "b": B_GRID, "epsilon": EPSILON_GRID, "fixed_prior_a": FIXED_A_GRID,
                             "verification": VERIFICATION_OPTIONS},
                    "selection": "for the arbiter and, separately, for the fixed prior: lowest plain Brier on every hidden pixel "
                                 "of validation episodes first_index..first_index+episodes-1 of both the Stage 7.2 familiar and "
                                 "the Stage 7.7C grammar validation sets (the episodes Stage 7.7D used to choose eta; they also "
                                 "served network checkpoint selection); no test data",
                    "episodes": SMOKE_ETA_EPISODES if smoke else ETA_EPISODES,
                    "design_motivation": "Stage 7.7D's saved outputs (no tuning): a perfect familiar/broad split with only the "
                                         "library on the broad side would close 0.755 of the gap (0.44 with the four-source "
                                         "average, which includes the familiar network); superseded by design check 5 on the "
                                         "design-check seed: a perfect split closes 0.71 / 0.84 / 0.85 of the gap for epsilon "
                                         "0 / 1/6 / 1/3 without verification and 0.71 / 0.74 / 0.73 with it; design check "
                                         "3b (validation): at the gate selected with verification on (Brier 0.011779), the "
                                         "prior alone scored 0.011488, hence verification on/off became a validation choice"},
        "regions": {name: [STORED_REGIONS[i] for i in parts] for name, parts in REGIONS.items()},
        "metrics": {"brier": "PRIMARY: plain Brier (proper)", "pooling": "as Stage 7.7D; all_families = mean of the eight families"},
        "family_groups": GROUPS,
        "descriptive": "novelty AUROC (familiar sequences as negatives) for each other family, and the mean familiar gate "
                       "weight per family",
        "contrasts": CONTRASTS, "ratios": RATIOS, "decision_rules": DECISION_RULES,
        "bootstrap": {"replicates": 50 if smoke else 2000, "seed": BOOTSTRAP_SEED_7_7E},
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
        "power_pilot": None if (smoke or pilot or pilot_record is None) else {
            "file": "research/stage_7_7e/power_pilot.json", "sha256": sha(PILOT_FILE), "rule": pilot_record["rule"],
            "chosen_test_scenes": pilot_record["chosen_test_scenes"]},
        "known_caveats": [
            "one simplified 2-D toy; the sources, their calibrations and eta are Stages 7.7C-D's",
            "the gate is fitted on a 50/50 mix of familiar and grammar validation shapes; the test mix is 1/8 familiar (2/8 "
            "familiar-shaped with the motion family), and validation contains no out-of-grammar shapes, on which both "
            "libraries fit poorly and novelty may shrink",
            "in frames without filtered object cells novelty is 0, so the prior is sigmoid(a) on the familiar network; there "
            "every broad source equals hybrid_broad, so the gate is then a familiar-versus-broad-network split",
            "novelty is computed on perceived evidence: blur at high turbidity can make familiar shapes look novel (seen "
            "on the design-check seed), so novelty partly measures image quality, not only shape",
            "with novelty of tens of nats the gate saturates for clearly unfamiliar shapes; there verification cannot "
            "bring the familiar network back (nor the broad side in, for clearly familiar shapes), but with epsilon > 0 "
            "it still reallocates among the broad sources, so A5 (novelty_verified - novelty_gate) measures mainly that "
            "reallocation (design check 5: with a perfect split it lowers the attainable closure)",
            "verification on/off was made a validation choice after design check 3b (validation only) and before the "
            "freeze: with the gate selected with verification on, the prior alone scored better on validation",
            "novelty separates familiar from unfamiliar shapes only; which broad source suits an unfamiliar object is left "
            "to epsilon and to verification, so how much of the arbitration gap can close depends on the selected epsilon",
            "the per-family best source is privileged and chosen in-sample on the test data",
            "the validity mask is supplied; categories use the true positions (evaluator-only)",
            "no multiplicity correction; primaries A1-A3 and the decision ratio closure_arbiter"],
    }
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    if not PILOT_FILE.exists():
        raise FileNotFoundError("run the power pilot first (experiments/stage_7_7e_pilot.py)")
    write_json(PROTOCOL_FILE, protocol_settings())
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


def protected_files():
    """Every earlier file (including all of Stages 7.7A-D), hashed right before the single evaluation."""
    skip = ("research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/final_verification.log",
            "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json",
            "research/stage_7/STAGE_7_REPORT.md", "experiments/stage_7_manifest.py",
            "research/stage_7/protected_sha256_before_stage_7_7e.json", "research/stage_7_7/",
            "research/stage_7_7e/", "results/stage_7_7e/", "experiments/stage_7_7e", "tests/test_stage_7_7e.py",
            "src/underwater_arbitration.py")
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


# ----------------------------------------------------------------------------- calibration (validation data only)

def _selection(grid, sums, pixels, names, grids):
    brier = sums / pixels
    best = int(np.argmin(brier))
    chosen = {name: bool(x) if name == "verification" else float(x) for name, x in zip(names, grid[best])}
    edges = {name: chosen[name] in (values[0], values[-1]) for name, values in zip(names, grids) if name != "verification"}
    column = names.index("verification")
    by_verification = {"on" if option else "off": float(min(b for b, point in zip(brier, grid) if point[column] == option))
                       for option in VERIFICATION_OPTIONS}
    return {**chosen, "brier": float(brier[best]), "brier_grid": [float(x) for x in brier], "selected_at_grid_edge": edges,
            "best_brier_by_verification": by_verification}


def select_gate(settings, calibration, libs, models, device):
    """Arbiter (a, b, epsilon, verification) and fixed-prior (a, epsilon, verification), each by plain Brier on every
    hidden pixel of the gate-selection episodes."""
    weights, alpha = calibration["memory"]["intensity_weights"], calibration["memory"]["alpha"]
    tau = calibration["priors"]["library"]["tau"]
    priors = list(itertools.product(A_GRID, B_GRID, EPSILON_GRID))
    fixed_priors = list(itertools.product(FIXED_A_GRID, EPSILON_GRID))
    etas = [ETA if verified else 0. for verified in VERIFICATION_OPTIONS]             # eta 0: the prior alone
    sums, fixed_sums = np.zeros((len(priors), len(etas))), np.zeros((len(fixed_priors), len(etas)))
    pixels, record = 0, {}
    for name, data in eta_data({"eta": settings["arbiter"]}).items():
        familiar_nets = [predict(models[f"v2_temporal_s{seed}"], data["frames"], data["masks"], device) for seed in NETWORK_SEEDS]
        broad_nets = [predict(models[f"v2_broad_s{seed}"], data["frames"], data["masks"], device) for seed in NETWORK_SEEDS_7_7C]
        p = intensity_probability(data["frames"], data["masks"], weights)
        for i in range(len(p)):
            masks, truth = data["masks"][i], data["occupancy"][i]
            hidden = ~masks
            offsets, anchored = estimate_offsets(p[i], masks)
            novelty, _ = novelty_features(p[i], masks, offsets, anchored, alpha, libs["library"], libs["library_familiar"], tau)
            sources = sequence_sources(p[i], masks, offsets, anchored, [n[i] for n in familiar_nets],
                                       [n[i] for n in broad_nets], calibration, libs)
            for pair in sources:
                losses, _ = verification_losses(p[i], masks, offsets, anchored, pair)
                hidden_sources = pair[:, hidden]                                   # [4, pixels]
                frame_of, target = np.nonzero(hidden)[0], truth[hidden]

                def squared_errors(log_prior):
                    out = []
                    for eta in etas:
                        w = arbiter_weights(log_prior, losses, eta)                # [T, 4]
                        out.append((((w[frame_of].T * hidden_sources).sum(0) - target) ** 2).sum())
                    return out

                for g, (a, b, epsilon) in enumerate(priors):
                    sums[g] += squared_errors(log_prior_trust(novelty, a, b, epsilon))
                for g, (a, epsilon) in enumerate(fixed_priors):
                    fixed_sums[g] += squared_errors(log_prior_trust(np.zeros_like(novelty), a, 0., epsilon))
                pixels += hidden.sum()
        record[f"{name}_data_sha256"] = array_sha256(data["frames"], data["masks"], data["occupancy"])
    grid = list(itertools.product(A_GRID, B_GRID, EPSILON_GRID, VERIFICATION_OPTIONS))
    fixed_grid = list(itertools.product(FIXED_A_GRID, EPSILON_GRID, VERIFICATION_OPTIONS))
    return {**_selection(grid, sums.ravel(), pixels, ("a", "b", "epsilon", "verification"),
                         (A_GRID, B_GRID, EPSILON_GRID, VERIFICATION_OPTIONS)),
            "grid_order": "itertools.product(A_GRID, B_GRID, EPSILON_GRID, VERIFICATION_OPTIONS)",
            "fixed_prior": {**_selection(fixed_grid, fixed_sums.ravel(), pixels, ("a", "epsilon", "verification"),
                                         (FIXED_A_GRID, EPSILON_GRID, VERIFICATION_OPTIONS)),
                            "grid_order": "itertools.product(FIXED_A_GRID, EPSILON_GRID, VERIFICATION_OPTIONS)"},
            "hidden_pixels": int(pixels), **record}


def calibrate(settings, libs, models, device):
    sources = calibrate_sources(settings["source_calibration"]["settings"], libs)
    if not settings["smoke"]:
        if sources != json.loads((SOURCE_RUN / "calibration.json").read_text()):
            raise AssertionError("the Stage 7.7C calibration does not reproduce")
        if json.loads((VERIFICATION_RUN / "calibration.json").read_text())["eta"]["eta"] != ETA:
            raise AssertionError("eta differs from Stage 7.7D's frozen selection")
    return {"sources": sources, "eta": ETA, "novelty_tau": sources["priors"]["library"]["tau"],
            "gate": select_gate(settings, sources, libs, models, device)}


# ----------------------------------------------------------------------------- evaluation of one scene

def scene_evaluation(settings, scene, models, references, polygons, held_out, libs, calibration, device):
    """Sufficient statistics [F, S, C, instance, 8 stored regions, 6] and diagnostics [F, S, C, d] of one scene."""
    keep = {}
    scene_evaluation_7_7c(settings, scene, models, references, polygons, held_out, libs, calibration["sources"], device, keep)
    keys, frames, masks, truths, predictions = keep["keys"], keep["frames"], keep["masks"], keep["truths"], keep["predictions"]
    sources_calibration = calibration["sources"]
    perception = intensity_probability(frames, masks, sources_calibration["memory"]["intensity_weights"])
    alpha, tau, gate = sources_calibration["memory"]["alpha"], calibration["novelty_tau"], calibration["gate"]
    names_all = instances()
    sums = np.zeros((len(FAMILIES), 2, len(CONDITION_NAMES), len(names_all), len(STORED_REGIONS), 6))
    diagnostics = np.full((len(FAMILIES), 2, len(CONDITION_NAMES), len(DIAGNOSTICS)), np.nan)
    for k, (f, s, c) in enumerate(keys):
        offsets, anchored = estimate_offsets(perception[k], masks[k])
        novelty, evidence = novelty_features(perception[k], masks[k], offsets, anchored, alpha, libs["library"],
                                             libs["library_familiar"], tau)
        log_prior = log_prior_trust(novelty, gate["a"], gate["b"], gate["epsilon"])
        prior = np.exp(log_prior)                                          # the novelty gate's weights
        log_fixed = log_prior_trust(np.zeros_like(novelty), gate["fixed_prior"]["a"], 0., gate["fixed_prior"]["epsilon"])
        combined, final = {}, []
        for i, (familiar, broad) in enumerate(PAIRS):
            pair = np.stack([predictions[f"hybrid_s{familiar}"][k], predictions[f"hybrid_broad_s{broad}"][k],
                             predictions[f"smooth_s{broad}"][k], predictions[f"library_s{broad}"][k]]).astype(np.float64)
            losses, counts = verification_losses(perception[k], masks[k], offsets, anchored, pair)
            verified_weights = arbiter_weights(log_prior, losses, calibration["eta"])
            weights = verified_weights if gate["verification"] else prior    # the validation-selected rule
            fixed_eta = calibration["eta"] if gate["fixed_prior"]["verification"] else 0.
            combined[f"uniform_s{i}"] = pair.mean(0)
            combined[f"mixture_s{i}"] = combine(pair, trust_weights(losses, calibration["eta"]))
            combined[f"fixed_prior_s{i}"] = combine(pair, arbiter_weights(log_fixed, losses, fixed_eta))
            combined[f"novelty_gate_s{i}"] = combine(pair, prior)
            combined[f"novelty_verified_s{i}"] = combine(pair, verified_weights)
            combined[f"arbiter_s{i}"] = combine(pair, weights)
            final.append(weights[-1])
        verified = counts[:, 1] >= 1
        base = region_masks(keep["categories"][(f, s)], masks[k])
        regions = np.concatenate([base & ~verified[None, :, None, None], base & verified[None, :, None, None]])
        for g, name in enumerate(names_all):
            prediction = combined[name] if name in combined else predictions[name][k].astype(float)
            sums[f, s, c, g] = region_sums(prediction, truths[k], regions)
        diagnostics[f, s, c] = [novelty[evidence].mean() if evidence.any() else np.nan, prior[:, 0].mean(), evidence.mean(),
                                verified.mean(), *np.mean(final, axis=0)]
    return sums, diagnostics, array_sha256(frames, masks, truths)


def evaluate_test(settings, models, calibration, device, log_path, scenes=None):
    scenes = settings["test_scenes"] if scenes is None else scenes
    polygons, references, libs = frozen_polygon_family(), ReferenceCache(), libraries()
    held_out = compositions_shapes({**settings, "test_scenes": scenes})
    names_all = instances()
    sums = np.zeros((scenes, len(FAMILIES), 2, len(CONDITION_NAMES), len(names_all), len(STORED_REGIONS), 6))
    diagnostics = np.zeros((scenes, len(FAMILIES), 2, len(CONDITION_NAMES), len(DIAGNOSTICS)))
    digest, started = hashlib.sha256(), time.time()
    for scene in range(scenes):
        sums[scene], diagnostics[scene], data_hash = scene_evaluation(settings, scene, models, references, polygons, held_out,
                                                                     libs, calibration, device)
        digest.update(data_hash.encode())
        if log_path is not None and (scene % 12 == 0 or scene == scenes - 1):
            log(f"evaluated scene {scene + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    raw = dict(sums=sums, diagnostics=diagnostics, predictors=np.array(names_all), families=np.array(FAMILIES),
               conditions=np.array(CONDITION_NAMES), regions=np.array(STORED_REGIONS), diagnostic_names=np.array(DIAGNOSTICS),
               occlusion_fraction=np.array([TEST_OCCLUSION_FRACTIONS[i % 3] for i in range(scenes)]))
    return raw, digest.hexdigest()


# ----------------------------------------------------------------------------- statistics

def region_table(sums):
    return np.stack([sums[..., list(parts), :].sum(-2) for parts in REGIONS.values()], -2)


def seed_average(values, names, axis, labels=SEEDED + ("family_oracle",)):
    columns = []
    for label in labels:
        members = [i for i, name in enumerate(names) if name == label or name.rsplit("_s", 1)[0] == label]
        columns.append(nanmean(np.take(values, members, axis=axis), axis=axis))
    return np.stack(columns, axis)


def family_squared_errors(raw):
    sse = raw["sums"][..., 2] + raw["sums"][..., 3]
    sse = sse.sum((2, 3))
    sse = np.stack([sse[..., list(parts)].sum(-1) for parts in REGIONS.values()], -1)
    return seed_average(sse[:, :, :, None], list(raw["predictors"]), 2)[:, :, :, 0]


def best_sources(raw):
    """PRIVILEGED, in-sample: per family, the source with the lowest strip squared error summed over scenes."""
    totals = family_squared_errors(raw)[:, :, [LABELS.index(l) for l in SOURCE_LABELS], REGION_LIST.index("strip")].sum(0)
    return [SOURCE_LABELS[int(np.argmin(row))] for row in totals]


def metric_table(raw, choice=None):
    metrics = sequence_metrics(region_table(raw["sums"].astype(float)))
    per_scene = nanmean(metrics, axis=2)
    per_scene = seed_average(per_scene, list(raw["predictors"]), 3)
    per_scene = np.concatenate([per_scene, nanmean(per_scene, axis=2)[:, :, None]], 2)
    choice = best_sources(raw) if choice is None else choice
    derived = np.stack([per_scene[:, f, :, LABELS.index(label)] for f, label in enumerate(choice)], 1)[:, :, :, None]
    per_scene = np.concatenate([per_scene, derived], 3)
    groups = [nanmean(per_scene[:, [FAMILIES.index(f) for f in members]], axis=1)[:, None] for members in GROUPS.values()]
    return np.concatenate([per_scene, *groups], 1), choice


def squared_error_sums(raw, families, choice):
    sse = family_squared_errors(raw)
    derived = np.stack([sse[:, f, LABELS.index(label)] for f, label in enumerate(choice)], 1)[:, :, None]
    sse = np.concatenate([sse, derived], 2)
    return sse[:, [FAMILIES.index(f) for f in families]].sum(1)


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


def gap_verdict(closure):
    low, high = closure["denominator_interval"]
    if low > 0:
        if closure["low"] is not None and closure["low"] >= .5:
            return "most_closed"
        if closure["high"] is not None and closure["high"] < .5:
            return "less_than_half_closed"
        return "unresolved"
    return "averaging_beats_selection" if high < 0 else "not_estimable"


def excess_verdict(ratio):
    """Stage 7.7B's how-much rule, with a negative excess (the familiar network beating the oracle) kept apart."""
    return "negative_excess" if ratio["denominator_interval"][1] < 0 else how_much(ratio)


def verdicts(contrasts, ratios):
    by_id = {entry["id"]: entry for entry in contrasts}
    return {"R1_novelty_rule_beats_no_novelty_rule": three_way(by_id["A1_arbiter_vs_fixed_prior"]),
            "R2_arbiter_beats_verification_alone": three_way(by_id["A2_arbiter_vs_verification"]),
            "R3_arbiter_beats_best_single_source": three_way(by_id["A3_arbiter_vs_library"]),
            "R4_arbitration_gap": gap_verdict(ratios["closure_arbiter"]),
            "R5_how_much": excess_verdict(ratios["removed_strip_arbiter"])}


def novelty_auroc(raw):
    """DESCRIPTIVE: AUROC of the per-sequence mean novelty, familiar sequences as negatives, for each other family."""
    values = raw["diagnostics"][..., DIAGNOSTICS.index("mean_novelty")].astype(float)     # [scene, F, S, C]
    negatives = values[:, FAMILIES.index("familiar")].ravel()
    negatives = negatives[np.isfinite(negatives)]
    out = {}
    for f, family in enumerate(FAMILIES):
        if family == "familiar":
            continue
        positives = values[:, f].ravel()
        positives = positives[np.isfinite(positives)]
        out[family] = float(auroc(negatives, positives)) if len(negatives) and len(positives) else None
    return out


def summarize(raw, settings):
    table, choice = metric_table(raw)
    boot = settings["bootstrap"]
    summary = {"best_source_by_family": dict(zip(FAMILIES, choice)), "means": {}, "contrasts": [], "ratios": {},
               "diagnostics": {}, "novelty_auroc": novelty_auroc(raw)}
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
    sse = {group: squared_error_sums(raw, members, choice) for group, members in GROUPS.items()}
    for name, spec in RATIOS.items():
        summary["ratios"][name] = {**ratio_estimate(*ratio_terms(sse[spec["families"]], spec), boot["replicates"], boot["seed"]),
                                   "meaning": spec["meaning"], "families": spec["families"]}
    diagnostics = raw["diagnostics"].astype(float)
    for f, family in enumerate(FAMILIES):
        summary["diagnostics"][family] = {condition: {name: float(nanmean(diagnostics[:, f, :, c, d]))
                                                      for d, name in enumerate(DIAGNOSTICS)}
                                          for c, condition in enumerate(CONDITION_NAMES)}
    summary["verdicts"] = verdicts(summary["contrasts"], summary["ratios"])
    return clean_json(summary)


# ----------------------------------------------------------------------------- figure and report

def make_figures(output, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.5))
    gate = [summary["diagnostics"][family]["clean"]["mean_gate_familiar"] for family in FAMILIES]
    axes[0].bar(range(len(FAMILIES)), gate, color="tab:blue")
    axes[0].set_xticks(range(len(FAMILIES)), FAMILIES, rotation=45, fontsize=7)
    axes[0].set_title("mean prior trust in the familiar network (clean water)", fontsize=9)
    families = list(TABLE_FAMILIES)
    labels = ("hybrid", "library", "uniform", "mixture", "fixed_prior", "novelty_gate", "novelty_verified", "arbiter",
              "best_source_by_family")
    for i, label in enumerate(labels):
        heights = [summary["means"][fam]["all"][label]["strip"]["brier"] for fam in families]
        axes[1].bar(np.arange(len(families)) + (i - 4) * .09, [np.nan if v is None else v for v in heights], .09, label=label)
    axes[1].set_xticks(range(len(families)), families, rotation=45, fontsize=7)
    axes[1].set_title("strip plain Brier (lower is better; best_source_by_family is privileged)", fontsize=9)
    axes[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(output / "arbitration.png", dpi=120)
    plt.close(fig)


def write_report(output, summary, settings, info):
    gate = info["calibration"]["gate"]
    lines = ["# Stage 7.7E executed report — arbitration between imagination sources", "",
             "Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7e/README.md`. "
             f"{settings['test_scenes']} scenes × 8 families × 2 shapes × 3 conditions, seed {settings['test_seed']}. "
             f"Arbiter (selected on validation): a = {gate['a']}, b = {gate['b']}, epsilon = {gate['epsilon']:.4f}, "
             f"verification {'on' if gate['verification'] else 'off'}; fixed prior: a = {gate['fixed_prior']['a']:.4f}, "
             f"epsilon = {gate['fixed_prior']['epsilon']:.4f}, verification "
             f"{'on' if gate['fixed_prior']['verification'] else 'off'}; eta when on = {info['calibration']['eta']}. "
             "Primary metric: plain Brier; region: the whole hidden strip; pool: all eight families.", "",
             "## Verdicts (frozen decision rules, applied mechanically)", ""]
    lines += [f"- **{key}**: {value}" for key, value in summary["verdicts"].items()]
    lines += ["", f"Best source by family (PRIVILEGED, in-sample): {summary['best_source_by_family']}", "",
              f"Novelty AUROC against familiar (descriptive): {summary['novelty_auroc']}", "",
              "## Ratio estimands", "", "| estimand | families | estimate | 95% interval | denominator interval | meaning |",
              "|---|---|---:|---|---|---|"]
    for name, e in summary["ratios"].items():
        ci = f"[{e['low']:.3f}, {e['high']:.3f}]" if e["estimable"] else "not estimable"
        lines.append(f"| {name} | {e['families']} | {fmt(e['estimate'], 3)} | {ci} | [{e['denominator_interval'][0]:.4g}, "
                     f"{e['denominator_interval'][1]:.4g}] | {e['meaning']} |")
    lines += ["", "## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)", "",
              "| id | role | first − second | family | region | condition | result | scenes |", "|---|---|---|---|---|---|---|---:|"]
    for e in summary["contrasts"]:
        lines.append(f"| {e['id']} | {e['role']} | {e['first']} − {e['second']} | {e['family']} | {e['region']} | "
                     f"{e['condition']} | {interval(e, 5)} | {e['scenes']} |")
    for family in TABLE_FAMILIES:
        lines += ["", f"## {family}: plain Brier by region (conditions pooled)", "",
                  "| predictor | " + " | ".join(REGION_LIST) + " |", "|---|" + "---|" * len(REGION_LIST)]
        for label in LABELS:
            row = summary["means"][family]["all"][label]
            lines.append(f"| {label} | " + " | ".join(fmt(row[r]["brier"]) for r in REGION_LIST) + " |")
    lines += ["", "## Diagnostics (means over scenes and shapes)", "",
              "| family | condition | " + " | ".join(DIAGNOSTICS) + " |", "|---|---|" + "---:|" * len(DIAGNOSTICS)]
    for family, entry in summary["diagnostics"].items():
        for condition in CONDITION_NAMES:
            lines.append(f"| {family} | {condition} | " + " | ".join(fmt(entry[condition][d], 3) for d in DIAGNOSTICS) + " |")
    fixed = gate["fixed_prior"]
    lines += ["", "## Gate selection (validation episodes only)", "",
              f"- arbiter: a = {gate['a']}, b = {gate['b']}, epsilon = {gate['epsilon']:.4f}, verification "
              f"{'on' if gate['verification'] else 'off'} (validation Brier {gate['brier']:.6f}; best with verification "
              f"off / on: {gate['best_brier_by_verification']}); at a grid edge: {gate['selected_at_grid_edge']}",
              f"- fixed prior (b = 0): a = {fixed['a']:.4f}, epsilon = {fixed['epsilon']:.4f}, verification "
              f"{'on' if fixed['verification'] else 'off'} (validation Brier {fixed['brier']:.6f}; best with verification "
              f"off / on: {fixed['best_brier_by_verification']}); at a grid edge: {fixed['selected_at_grid_edge']}"]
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
        raise ValueError("output must be a folder under results/stage_7_7e") from None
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
    log(f"Stage 7.7E evaluation -> {output} (smoke={smoke}, device={device})", log_path)
    libs, models = libraries(), load_networks(device)
    calibration = calibrate(settings, libs, models, device)
    write_json(output / "calibration.json", calibration)
    gate = calibration["gate"]
    log(f"gate a {gate['a']} b {gate['b']} epsilon {gate['epsilon']:.4f} verification {gate['verification']} (validation "
        f"Brier {gate['brier']:.6f}; edges {gate['selected_at_grid_edge']}); fixed prior a {gate['fixed_prior']['a']:.4f} "
        f"epsilon {gate['fixed_prior']['epsilon']:.4f} verification {gate['fixed_prior']['verification']} (validation "
        f"Brier {gate['fixed_prior']['brier']:.6f})", log_path)
    log("evaluating the test scenes once", log_path)
    raw, digest = evaluate_test(settings, models, calibration, device, log_path)
    np.savez_compressed(output / "raw_metrics.npz", **raw)
    write_json(output / "dataset_sha256.json", {"test": digest})
    finish(output)


def finish(output):
    output = output.resolve()
    for name in ("protocol_used.json", "environment.json", "calibration.json", "raw_metrics.npz", "dataset_sha256.json"):
        if not (output / name).exists():
            raise FileNotFoundError(f"{name} is missing: the evaluation did not complete")
    if (output / "artifact_sha256.json").exists():
        raise FileExistsError("this run is already finished")
    settings = json.loads((output / "protocol_used.json").read_text())
    summary = summarize(dict(np.load(output / "raw_metrics.npz")), settings)
    write_json(output / "summary.json", summary)
    make_figures(output, summary)
    try:
        protected = check_protected() if MANIFEST.exists() else {"verified_files": 0, "changed_files": []}
    except AssertionError as error:
        protected = {"verified_files": 0, "error": str(error)}
    info = {"device": json.loads((output / "environment.json").read_text())["device"], "protected": protected,
            "calibration": json.loads((output / "calibration.json").read_text()), "verdicts": summary["verdicts"]}
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", {key: value for key, value in info.items() if key != "calibration"})
    write_json(output / "artifact_sha256.json", {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*"))
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log")})
    log(f"done: {summary['verdicts']}", output / "execution.log")


def selections_match(fresh, saved):
    """Same selected parameters and flags, data hashes and pixel counts exactly; network-dependent Brier values within
    1e-6 (for the arbiter and for the nested fixed prior). Dict-valued numbers are compared key by key."""
    numeric, nested = ("brier", "brier_grid", "best_brier_by_verification"), "fixed_prior"

    def exact(d):
        out = {k: v for k, v in d.items() if k not in numeric and k != nested}
        out.update({f"{k} keys": sorted(d[k]) for k in numeric if isinstance(d.get(k), dict)})
        return out

    def numbers(d):
        return [np.ravel([d[k][key] for key in sorted(d[k])]) if isinstance(d[k], dict) else np.ravel(d[k]) for k in numeric]

    def close(x, y):
        return all(a.shape == b.shape and np.allclose(a, b, rtol=1e-6, atol=0) for a, b in zip(numbers(x), numbers(y)))

    return all(exact(x) == exact(y) and close(x, y) for x, y in ((fresh, saved), (fresh[nested], saved[nested])))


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
    device = pick_device()
    libs, models = libraries(), load_networks(device)
    fresh = calibrate(settings, libs, models, device)
    saved = json.loads((output / "calibration.json").read_text())
    if fresh["sources"] != saved["sources"] or fresh["eta"] != saved["eta"] or fresh["novelty_tau"] != saved["novelty_tau"]:
        raise AssertionError("the Stage 7.7C calibration, eta or the novelty temperature does not re-derive")
    if not selections_match(fresh["gate"], saved["gate"]):
        raise AssertionError("the gate selection does not re-derive (same parameters and data; Brier within 1e-6)")
    raw = dict(np.load(output / "raw_metrics.npz"))
    if summarize(raw, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    if regenerate_7_7c_digest(settings) != json.loads((output / "dataset_sha256.json").read_text())["test"]:
        raise AssertionError("test data do not regenerate exactly")
    polygons, references, largest = frozen_polygon_family(), ReferenceCache(), 0.
    held_out = compositions_shapes(settings)
    for scene in range(min(replay_scenes, settings["test_scenes"])):
        sums, diagnostics, _ = scene_evaluation(settings, scene, models, references, polygons, held_out, libs, saved, device)
        old = raw["sums"][scene]
        if not np.array_equal(sums[..., :2], old[..., :2]):
            raise AssertionError("replay changes the region pixel counts")
        largest = max(largest, float(np.max(np.abs(sums - old) / np.maximum(1, np.abs(old)))))
        if not np.allclose(diagnostics, raw["diagnostics"][scene], rtol=1e-6, atol=1e-9, equal_nan=True):
            raise AssertionError("replay changes the diagnostics")
    if largest > 1e-6:
        raise AssertionError(f"replay differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True, "test_data_regenerated": True,
              "runtime_no_leak_checks_rerun_on_all_test_scenes": True, "calibration_and_gate_rederived": True,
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
