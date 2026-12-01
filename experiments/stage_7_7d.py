"""Stage 7.7D: can the system verify its imagination against later evidence and use that to choose whom to trust?

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_7d.py --write-protocol
  .venv/bin/python experiments/stage_7_7d.py --snapshot-protected
  .venv/bin/python experiments/stage_7_7d.py --output results/stage_7_7d/<run>
  .venv/bin/python experiments/stage_7_7d.py --smoke --output results/stage_7_7d/<smoke run>
  .venv/bin/python experiments/stage_7_7d.py --verify results/stage_7_7d/<run>
  .venv/bin/python experiments/stage_7_7d.py --finish results/stage_7_7d/<run>

Scenes, sources and calibrations are exactly Stage 7.7C's (its scene_evaluation is called unchanged, with this study's
test seed and held-out shapes). The four imagination sources are the Stage 7.7C predictors hybrid (familiar
network), hybrid_broad (broad network), smooth and library. src/underwater_verification.py checks each source's
predictions for never-observed cells against the system's own observation when those cells are first observed, and
weights the sources by exp(-eta * cumulative loss) (the mixture). Controls: the uniform average of the sources,
follow-the-leader, and a PRIVILEGED per-family best source chosen in-sample. eta is chosen on validation episodes
that were not used to fit any Stage 7.7A-C calibration. Primary metric: plain Brier on the whole hidden strip.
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
from experiments.stage_7_7a import FALLBACK, MIN_COUNT, NETWORK_SEEDS, intensity_probability, ratio_estimate
from experiments.stage_7_7b import how_much, sequence_metrics, three_way
from experiments.stage_7_7c import (
    CALIBRATION as SOURCE_CALIBRATION, FAMILIES, MEMORY_CALIBRATION, SMOKE_PRIOR_CALIBRATION, calibrate as calibrate_sources,
    checkpoint_paths, compositions_shapes, libraries, load_networks, regenerate_test_digest as regenerate_7_7c_digest,
    scene_evaluation as scene_evaluation_7_7c,
)
from experiments.stage_7_7c_train import NETWORK_SEEDS_7_7C, validation_shapes
from experiments.stage_7_7a import SMOKE_CALIBRATION as SMOKE_MEMORY_CALIBRATION
from src.underwater_benchmark import TEST_OCCLUSION_FRACTIONS, VALIDATION_SEED, array_sha256, frozen_polygon_family
from src.underwater_benchmark_v2 import familiar_dataset_v2
from src.underwater_completion import isotonic_probability, region_masks, region_sums
from src.underwater_compositional import compositional_features
from src.underwater_environment import CONDITIONS
from src.underwater_environment_v2 import environment_description
from src.underwater_grammar import grammar_dataset_v2
from src.underwater_memory import estimate_offsets, memory_predictions
from src.underwater_metrics import paired_bootstrap
from src.underwater_retest_v2 import SHIFTED_FAMILIES
from src.underwater_verification import ETA_GRID, combine, leader_weights, trust_weights, verification_losses

PROTOCOL_FILE = ROOT / "research" / "stage_7_7d" / "protocol.json"
PILOT_FILE = ROOT / "research" / "stage_7_7d" / "power_pilot.json"
MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_7d.json"
RESULTS_DIR = ROOT / "results" / "stage_7_7d"
SOURCE_RUN = ROOT / "results" / "stage_7_7c" / "20261130_compositional_v1"   # its calibration must reproduce exactly
# Seeds of this study; none occurs in any earlier file (tests/test_stage_7_7d.py scans for them).
TEST_SEED_7_7D = 775300
BOOTSTRAP_SEED_7_7D = 775900
TEST_SHAPES_SEED_7_7D = 775400
SMOKE_SEEDS_7_7D = {"test": 799821, "pilot": 799822, "unit_tests": 799823, "design_checks": 799824,
                    "test_shapes": 799825, "pilot_shapes": 799826}
SMOKE_SCENES = 2
ETA_EPISODES = {"first_index": 256, "episodes": 256}        # validation indices 256-511 of both validation sets
SMOKE_ETA_EPISODES = {"first_index": 256, "episodes": 8}
CONDITION_NAMES = tuple(CONDITIONS)
SOURCE_LABELS = ("hybrid", "hybrid_broad", "smooth", "library")
PAIRS = tuple(zip(NETWORK_SEEDS, NETWORK_SEEDS_7_7C))     # mixture instance i: familiar seed i with broad seed i
SOURCES = ("src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
           "src/underwater_benchmark_v2.py", "src/underwater_models.py", "src/underwater_reference.py",
           "src/underwater_reference_v2.py", "src/underwater_metrics.py", "src/underwater_generative.py",
           "src/underwater_forecast.py", "src/underwater_discovery.py", "src/underwater_retest_v2.py",
           "src/underwater_memory.py", "src/underwater_completion.py", "src/underwater_grammar.py",
           "src/underwater_compositional.py", "src/underwater_verification.py", "experiments/stage_7_2.py",
           "experiments/stage_7_4_7_6_v2.py", "experiments/stage_7_7a.py", "experiments/stage_7_7b.py",
           "experiments/stage_7_7c_train.py", "experiments/stage_7_7c.py", "experiments/stage_7_7d.py",
           "experiments/stage_7_7d_pilot.py", "tests/test_stage_7_7d.py")
ANALYSIS_CODE = ("src/underwater_verification.py", "experiments/stage_7_7d.py", "experiments/stage_7_7d_pilot.py",
                 "experiments/stage_7_7c.py", "experiments/stage_7_7c_train.py", "src/underwater_compositional.py",
                 "src/underwater_grammar.py", "src/underwater_completion.py", "src/underwater_memory.py",
                 "experiments/stage_7_7a.py", "experiments/stage_7_7b.py")

SEEDED = ("v2_temporal",) + SOURCE_LABELS + ("uniform", "ftl", "mixture")
LABELS = SEEDED + ("family_oracle", "best_source_by_family")
DERIVED = ("best_source_by_family",)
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
DIAGNOSTICS = ("verified_cells", "verified_object_cells", "verified_frame_fraction", "self_verification_loss",
               *(f"final_weight_{label}" for label in SOURCE_LABELS))


def instances(labels=SEEDED + ("family_oracle",)):
    out = []
    for label in labels:
        if label in ("v2_temporal", "hybrid"):
            out += [f"{label}_s{seed}" for seed in NETWORK_SEEDS]
        elif label in ("hybrid_broad", "smooth", "library"):
            out += [f"{label}_s{seed}" for seed in NETWORK_SEEDS_7_7C]
        elif label in ("uniform", "ftl", "mixture"):
            out += [f"{label}_s{i}" for i in range(len(PAIRS))]
        else:
            out.append(label)
    return out


# ----------------------------------------------------------------------------- prespecified contrasts and rules

def _c(cid, first, second, region, role, family="all_families", metric="brier", condition="all"):
    return {"id": cid, "first": first, "second": second, "region": region, "family": family, "metric": metric,
            "condition": condition, "role": role}


CONTRASTS = [
    _c("P1_mixture_vs_library", "mixture", "library", "strip",
       "primary (practical): negative = verified trust beats the best single source of Stage 7.7C"),
    _c("P2_mixture_vs_uniform", "mixture", "uniform", "strip",
       "primary (the test of verification): negative = trust from verification beats plain averaging"),
    *[_c(f"P3_mixture_vs_{label}", "mixture", label, "strip", "stricter rule: the mixture beats every single source")
      for label in ("hybrid", "hybrid_broad", "smooth")],
    *[_c(f"{cid}_{region}", first, second, region, "mechanism: where verification has information")
      for cid, first, second in (("P1", "mixture", "library"), ("P2", "mixture", "uniform"))
      for region in ("strip_verified", "strip_unverified", "completion", "completion_verified")],
    *[_c(f"{cid}_{group}", first, second, "strip", "secondary (family group)", family=group)
      for group in ("unfamiliar_pooled", "shape_unfamiliar", "size_or_motion", "held_out_compositions")
      for cid, first, second in (("P1", "mixture", "library"), ("P2", "mixture", "uniform"))],
    *[_c(f"F_{label}_familiar", "mixture", label, "strip", "secondary: cost of arbitration on familiar shapes",
         family="familiar") for label in ("hybrid", "library", "uniform")],
    _c("S1_mixture_vs_leader", "mixture", "ftl", "strip", "secondary: exponential weights vs follow-the-leader"),
    _c("S2_mixture_vs_best_by_family", "mixture", "best_source_by_family", "strip",
       "secondary: gap to the PRIVILEGED per-family best source (chosen in-sample)"),
    *[_c(f"{cid}_{condition}", first, second, "strip", f"secondary ({condition} water; verification uses perception)",
         condition=condition)
      for condition in ("clean", "high") for cid, first, second in (("P1", "mixture", "library"), ("P2", "mixture", "uniform"))],
]


def _r(numerator, denominator, meaning, families="all_families"):
    return {"numerator": numerator, "denominator": denominator, "families": families, "meaning": meaning}


RATIOS = {
    **{f"removed_strip_{label}": _r(("gain", "strip", label), ("excess", "strip"),
                                    ("CO-HEADLINE: " if label == "mixture" else "")
                                    + f"fraction of the familiar network's whole-strip excess over the oracle removed by {label}, "
                                      "all eight families")
       for label in SOURCE_LABELS + ("uniform", "ftl", "mixture", "best_source_by_family")},
    **{f"removed_strip_{label}_unfamiliar": _r(("gain", "strip", label), ("excess", "strip"), "same, six unfamiliar families",
                                               families="unfamiliar_pooled")
       for label in ("library", "uniform", "mixture")},
    "arbitration_closure": _r(("added", "strip", "mixture", "uniform"), ("added", "strip", "best_source_by_family", "uniform"),
                              "DECISION: share of the gap between plain averaging and the PRIVILEGED per-family best source "
                              "that verified trust closes (all eight families)"),
}
DECISION_RULES = {
    "interval": "scene-paired percentile bootstrap 95% interval (2,000 resamples); 'above 0' means lower end > 0, "
                "'below 0' means upper end < 0; three-way rules return 'undefined' when no scene defines the contrast",
    "R1_mixture_beats_library": {"uses": "P1_mixture_vs_library", "supported": "below 0", "contradicted": "above 0",
                                 "null": "includes 0"},
    "R2_verification_beats_averaging": {"uses": "P2_mixture_vs_uniform", "supported": "below 0", "contradicted": "above 0",
                                        "null": "includes 0"},
    "R3_mixture_beats_every_source": {"uses": "P1 and P3_mixture_vs_{hybrid, hybrid_broad, smooth}",
                                      "supported": "all four below 0", "not_supported": "otherwise"},
    "R4_separate_arbitration_study": {
        "uses": "arbitration_closure and its denominator (uniform minus best_source_by_family, strip squared error)",
        "not_needed": "the denominator interval lies above 0 (per-family selection beats averaging) and the closure "
                      "interval's lower end is >= 0.5",
        "not_needed_averaging_beats_selection": "the denominator interval lies below 0: plain averaging beats even the "
                                                "privileged per-family choice of source, so choosing sources has no headroom",
        "needed": "otherwise, including a denominator interval that contains 0 (the novelty-gated arbitration study is "
                  "then run)"},
    "R5_how_much": {"uses": "removed_strip_mixture", "most": "interval lower end >= 0.5",
                    "less_than_half": "interval upper end < 0.5", "unresolved": "otherwise",
                    "not_estimable": "the denominator interval includes 0"},
    "ratio_definition": "ratio of sums over scenes; numerator and denominator resampled jointly by scene; excess = familiar "
                        "network minus oracle; gain = familiar network minus predictor; added = base minus predictor",
    "best_source_by_family": "PRIVILEGED and in-sample: for each family, the source with the lowest strip squared error "
                             "summed over the test scenes, shapes and conditions (the quantity the ratio estimands use)",
    "restart_policy": "an evaluation may be restarted after a crash only if no metrics file (raw_metrics.npz, summary.json) "
                      "was written; every attempt is logged in execution.log and any restart is disclosed",
}


# ----------------------------------------------------------------------------- protocol

def protocol_settings(smoke=False, pilot=False):
    pilot_record = json.loads(PILOT_FILE.read_text()) if PILOT_FILE.exists() else None
    if not smoke and not pilot:
        if pilot_record is None:
            raise AssertionError("run the power pilot first (experiments/stage_7_7d_pilot.py)")
        changed = [name for name, digest in pilot_record["sha256_at_pilot"].items() if sha(ROOT / name) != digest]
        if changed:
            raise AssertionError(f"analysis code changed after the power pilot: {changed}")
    seed = SMOKE_SEEDS_7_7D["test"] if smoke else SMOKE_SEEDS_7_7D["pilot"] if pilot else TEST_SEED_7_7D
    scenes = SMOKE_SCENES if smoke else None if pilot else int(pilot_record["chosen_test_scenes"])
    settings = {
        "stage": "7.7D", "part": "hypothesis verification against later-revealed evidence", "version": 1, "smoke": smoke,
        "pilot": pilot,
        "question": "Can the system test each imagination source's predictions against evidence that arrives later, and use "
                    "that record on the object in front of it to decide whom to trust for the parts still unseen? Does "
                    "verified trust beat plain averaging, beat every single source, and close the gap to a privileged "
                    "per-family choice of source?",
        "authorization": "the user, 2026-11-29: 'Proceed with 7.7C, then 7.7D, and then do the arbitration study if you "
                         "still see it as a needed fit'",
        "environment": environment_description(),
        "test_seed": seed, "test_scenes": scenes,
        "compositions_shapes_seed": (SMOKE_SEEDS_7_7D["test_shapes"] if smoke else SMOKE_SEEDS_7_7D["pilot_shapes"] if pilot
                                     else TEST_SHAPES_SEED_7_7D),
        "seeds": {"test": TEST_SEED_7_7D, "bootstrap": BOOTSTRAP_SEED_7_7D, "compositions_shapes": TEST_SHAPES_SEED_7_7D,
                  "smoke_pilot_unit_design": SMOKE_SEEDS_7_7D, "check": "occur in no earlier file (tests/test_stage_7_7d.py)"},
        "scenes_and_sources": "Stage 7.7C exactly: experiments/stage_7_7c.py scene_evaluation is called unchanged (same "
                              "families, renderer, conditions, memory, answer mask, networks, library, calibrations), "
                              "with this study's test seed and held-out compositions shapes",
        "source_calibration": {"settings": {"smoke": smoke, "memory": {"calibration_data": SMOKE_MEMORY_CALIBRATION if smoke
                                                                       else MEMORY_CALIBRATION},
                                            "calibration": {"episodes": SMOKE_PRIOR_CALIBRATION if smoke else SOURCE_CALIBRATION}},
                               "reproduction_check": f"outside smoke runs it must equal {SOURCE_RUN.relative_to(ROOT)}/calibration.json"},
        "sources": {"hybrid": "Stage 7.7C hybrid (memory + familiar network)", "hybrid_broad": "memory + broad network",
                    "smooth": "Stage 7.7C smooth", "library": "Stage 7.7C library (Bayesian inference, grammar library)"},
        "verification": {"module": "src/underwater_verification.py",
                         "rule": "in object coordinates (Stage 7.7A memory canvas), each source's most recent prediction for "
                                 "every never-observed cell is stored; when a cell is first observed, each source pays the "
                                 "squared error against the system's perception value of it; weights exp(-eta * cumulative "
                                 "loss), known before predicting the frame; mixture = weighted sum of the sources",
                         "phases": "a frame is 'verified' once the system has verified at least one cell it observed as "
                                   "object (perception >= 0.5); results are split by phase",
                         "pairs": "mixture, uniform and ftl instance i combine familiar seed i with broad seed i"},
        "eta": {"grid": ETA_GRID,
                "selection": "lowest plain Brier of the mixture on every hidden pixel of validation episodes "
                             "first_index..first_index+episodes-1 of BOTH the Stage 7.2 familiar validation set and the Stage "
                             "7.7C grammar validation set (estimated evidence); these indices fitted none of the Stage 7.7A-C "
                             "calibrations (those used 0-255) but did serve network checkpoint selection",
                "episodes": SMOKE_ETA_EPISODES if smoke else ETA_EPISODES},
        "controls": {"uniform": "plain average of the four sources", "ftl": "follow-the-leader: equal weight on the sources "
                                                                            "with the smallest cumulative loss",
                     "best_source_by_family": DECISION_RULES["best_source_by_family"],
                     "family_oracle": "PRIVILEGED family oracle (Stage 7.7C)"},
        "regions": {name: [STORED_REGIONS[i] for i in parts] for name, parts in REGIONS.items()},
        "metrics": {"brier": "PRIMARY: plain Brier (proper)", "pooling": "as Stage 7.7C; all_families = mean of the eight families"},
        "contrasts": CONTRASTS, "ratios": RATIOS, "decision_rules": DECISION_RULES,
        "bootstrap": {"replicates": 50 if smoke else 2000, "seed": BOOTSTRAP_SEED_7_7D},
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
        "power_pilot": None if (smoke or pilot or pilot_record is None) else {
            "file": "research/stage_7_7d/power_pilot.json", "sha256": sha(PILOT_FILE), "rule": pilot_record["rule"],
            "chosen_test_scenes": pilot_record["chosen_test_scenes"]},
        "known_caveats": [
            "one simplified 2-D toy; the sources and their calibrations are Stage 7.7C's",
            "verification needs reveals: a design check on validation episodes found that only about a quarter of the "
            "category 3+4 object pixel-frames occur after the system has verified any object cell",
            "verification compares predictions with perception, not truth; at high turbidity perception misses blurred "
            "object pixels, which penalizes sources that correctly predict object there",
            "the per-family best source is privileged and chosen in-sample on the test data",
            "the validity mask is supplied; categories use the true positions (evaluator-only)",
            "no multiplicity correction; primaries P1 and P2 and the decision ratio arbitration_closure"],
    }
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    if not PILOT_FILE.exists():
        raise FileNotFoundError("run the power pilot first (experiments/stage_7_7d_pilot.py)")
    write_json(PROTOCOL_FILE, protocol_settings())
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


def protected_files():
    """Every earlier file (including all of Stages 7.7A-C), hashed right before the single evaluation."""
    skip = ("research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/final_verification.log",
            "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json",
            "research/stage_7/STAGE_7_REPORT.md", "experiments/stage_7_manifest.py",
            "research/stage_7/protected_sha256_before_stage_7_7d.json", "research/stage_7_7/",
            "research/stage_7_7d/", "results/stage_7_7d/", "experiments/stage_7_7d", "tests/test_stage_7_7d.py",
            "src/underwater_verification.py")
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


# ----------------------------------------------------------------------------- sources on validation episodes

def sequence_sources(p, masks, offsets, anchored, familiar_nets, broad_nets, calibration, libs):
    """Stage 7.7C's estimated-evidence sources for one sequence, per pair: [pairs, 4, T, H, W] (float64).

    Composition identical to experiments/stage_7_7c.py scene_evaluation (tested on smoke scenes)."""
    alpha, priors = calibration["memory"]["alpha"], calibration["priors"]
    memory, remembered = memory_predictions(p, masks, offsets, anchored, FALLBACK, alpha, MIN_COUNT)
    features = compositional_features(p, masks, offsets, anchored, alpha,
                                      {"library": (libs["library"], (priors["library"]["tau"],))})
    smooth = isotonic_probability(features["smooth"], priors["smooth"])
    library = isotonic_probability(features["library"][0], priors["library"])
    out = []
    for familiar, broad in zip(familiar_nets, broad_nets):
        hybrid = np.where(remembered, memory, familiar)
        base = np.where(remembered, memory, broad)
        out.append(np.stack([hybrid, base, np.where(features["unknown"], smooth, base),
                             np.where(features["unknown"], library, base)]))
    return np.stack(out)


def eta_data(settings):
    spec = settings["eta"]["episodes"]
    first, count = spec["first_index"], spec["episodes"]
    familiar = familiar_dataset_v2(VALIDATION_SEED, first + count)
    grammar = grammar_dataset_v2(VALIDATION_SEED, validation_shapes()[0][:first + count])
    return {name: {key: data[key][first:first + count] for key in ("frames", "masks", "occupancy")}
            for name, data in (("familiar", familiar), ("grammar", grammar))}


def select_eta(settings, calibration, libs, models, device):
    """eta by plain Brier of the mixture on every hidden pixel of the eta-selection episodes. No test data."""
    weights = calibration["memory"]["intensity_weights"]
    sums = {"mixture": np.zeros(len(ETA_GRID)), "uniform": 0., "ftl": 0.}
    pixels, record = 0, {}
    for name, data in eta_data(settings).items():
        familiar_nets = [predict(models[f"v2_temporal_s{seed}"], data["frames"], data["masks"], device) for seed in NETWORK_SEEDS]
        broad_nets = [predict(models[f"v2_broad_s{seed}"], data["frames"], data["masks"], device) for seed in NETWORK_SEEDS_7_7C]
        p = intensity_probability(data["frames"], data["masks"], weights)
        for i in range(len(p)):
            masks, truth = data["masks"][i], data["occupancy"][i]
            hidden = ~masks
            offsets, anchored = estimate_offsets(p[i], masks)
            sources = sequence_sources(p[i], masks, offsets, anchored, [n[i] for n in familiar_nets],
                                       [n[i] for n in broad_nets], calibration, libs)
            for pair in sources:
                losses, _ = verification_losses(p[i], masks, offsets, anchored, pair)
                for k, eta in enumerate(ETA_GRID):
                    sums["mixture"][k] += ((combine(pair, trust_weights(losses, eta)) - truth) ** 2)[hidden].sum()
                sums["uniform"] += ((pair.mean(0) - truth) ** 2)[hidden].sum()
                sums["ftl"] += ((combine(pair, leader_weights(losses)) - truth) ** 2)[hidden].sum()
                pixels += hidden.sum()
        record[f"{name}_data_sha256"] = array_sha256(data["frames"], data["masks"], data["occupancy"])
    brier = sums["mixture"] / pixels
    best = int(np.argmin(brier))
    return {"eta": float(ETA_GRID[best]), "eta_grid": list(ETA_GRID), "brier_by_eta": [float(b) for b in brier],
            "uniform_brier": float(sums["uniform"] / pixels), "ftl_brier": float(sums["ftl"] / pixels),
            "interior": bool(0 < best < len(ETA_GRID) - 1), "hidden_pixels": int(pixels), **record}


def calibrate(settings, libs, models, device):
    sources = calibrate_sources(settings["source_calibration"]["settings"], libs)
    if not settings["smoke"] and sources != json.loads((SOURCE_RUN / "calibration.json").read_text()):
        raise AssertionError("the Stage 7.7C calibration does not reproduce")
    return {"sources": sources, "eta": select_eta(settings, sources, libs, models, device)}


# ----------------------------------------------------------------------------- evaluation of one scene

def scene_evaluation(settings, scene, models, references, polygons, held_out, libs, calibration, device):
    """Sufficient statistics [F, S, C, instance, 8 stored regions, 6] and diagnostics [F, S, C, d] of one scene."""
    keep = {}
    scene_evaluation_7_7c(settings, scene, models, references, polygons, held_out, libs, calibration["sources"], device, keep)
    keys, frames, masks, truths, predictions = keep["keys"], keep["frames"], keep["masks"], keep["truths"], keep["predictions"]
    perception = intensity_probability(frames, masks, calibration["sources"]["memory"]["intensity_weights"])
    eta = calibration["eta"]["eta"]
    names_all = instances()
    sums = np.zeros((len(FAMILIES), 2, len(CONDITION_NAMES), len(names_all), len(STORED_REGIONS), 6))
    diagnostics = np.full((len(FAMILIES), 2, len(CONDITION_NAMES), len(DIAGNOSTICS)), np.nan)
    for k, (f, s, c) in enumerate(keys):
        offsets, anchored = estimate_offsets(perception[k], masks[k])
        combined, final_weights, self_losses = {}, [], []
        for i, (familiar, broad) in enumerate(PAIRS):
            pair = np.stack([predictions[f"hybrid_s{familiar}"][k], predictions[f"hybrid_broad_s{broad}"][k],
                             predictions[f"smooth_s{broad}"][k], predictions[f"library_s{broad}"][k]]).astype(np.float64)
            losses, counts = verification_losses(perception[k], masks[k], offsets, anchored, pair)
            weights = trust_weights(losses, eta)
            combined[f"mixture_s{i}"] = combine(pair, weights)
            combined[f"uniform_s{i}"] = pair.mean(0)
            combined[f"ftl_s{i}"] = combine(pair, leader_weights(losses))
            final_weights.append(weights[-1])
            own, own_counts = verification_losses(perception[k], masks[k], offsets, anchored, combined[f"mixture_s{i}"][None])
            self_losses.append(own[-1, 0] / own_counts[-1, 0] if own_counts[-1, 0] else np.nan)
        verified = counts[:, 1] >= 1                                       # the system's own phase signal
        base = region_masks(keep["categories"][(f, s)], masks[k])
        regions = np.concatenate([base & ~verified[None, :, None, None], base & verified[None, :, None, None]])
        for g, name in enumerate(names_all):
            prediction = combined[name] if name in combined else predictions[name][k].astype(float)
            sums[f, s, c, g] = region_sums(prediction, truths[k], regions)
        diagnostics[f, s, c] = [counts[-1, 0], counts[-1, 1], verified.mean(), nanmean(np.array(self_losses)),
                                *np.mean(final_weights, axis=0)]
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
    """Strip-and-region squared error per scene and family, seeds averaged: [scene, F, label (non-derived), region]."""
    sse = raw["sums"][..., 2] + raw["sums"][..., 3]                       # [scene, F, S, C, inst, stored]
    sse = sse.sum((2, 3))                                                 # [scene, F, inst, stored]
    sse = np.stack([sse[..., list(parts)].sum(-1) for parts in REGIONS.values()], -1)   # [scene, F, inst, region]
    return seed_average(sse[:, :, :, None], list(raw["predictors"]), 2)[:, :, :, 0]


def best_sources(raw):
    """PRIVILEGED, in-sample: per family, the source with the lowest strip squared error summed over scenes."""
    totals = family_squared_errors(raw)[:, :, [LABELS.index(l) for l in SOURCE_LABELS], REGION_LIST.index("strip")].sum(0)
    return [SOURCE_LABELS[int(np.argmin(row))] for row in totals]


def metric_table(raw, choice=None):
    """[scene, family (+ groups), condition (+ all), label (incl. best_source_by_family), region, metric]."""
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
    sse = family_squared_errors(raw)                                       # [scene, F, label, region]
    derived = np.stack([sse[:, f, LABELS.index(label)] for f, label in enumerate(choice)], 1)[:, :, None]
    sse = np.concatenate([sse, derived], 2)
    return sse[:, [FAMILIES.index(f) for f in families]].sum(1)            # [scene, label, region]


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
    every = [by_id["P1_mixture_vs_library"]] + [by_id[f"P3_mixture_vs_{label}"] for label in ("hybrid", "hybrid_broad", "smooth")]
    closure = ratios["arbitration_closure"]
    low, high = closure["denominator_interval"]
    if low > 0:
        arbitration = "not_needed" if closure["low"] is not None and closure["low"] >= .5 else "needed"
    elif high < 0:
        arbitration = "not_needed_averaging_beats_selection"
    else:
        arbitration = "needed"
    return {"R1_mixture_beats_library": three_way(by_id["P1_mixture_vs_library"]),
            "R2_verification_beats_averaging": three_way(by_id["P2_mixture_vs_uniform"]),
            "R3_mixture_beats_every_source": "supported" if all(three_way(e) == "supported" for e in every) else "not_supported",
            "R4_separate_arbitration_study": arbitration,
            "R5_how_much": how_much(ratios["removed_strip_mixture"])}


def summarize(raw, settings):
    table, choice = metric_table(raw)
    boot = settings["bootstrap"]
    summary = {"best_source_by_family": dict(zip(FAMILIES, choice)), "means": {}, "contrasts": [], "ratios": {},
               "diagnostics": {}}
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
    bottom = np.zeros(len(FAMILIES))
    for label in SOURCE_LABELS:
        values = np.array([summary["diagnostics"][family]["clean"][f"final_weight_{label}"] for family in FAMILIES])
        axes[0].bar(range(len(FAMILIES)), values, bottom=bottom, label=label)
        bottom += values
    axes[0].set_xticks(range(len(FAMILIES)), FAMILIES, rotation=45, fontsize=7)
    axes[0].set_title("trust at the last frame (clean water; mean over sequences and pairs)", fontsize=9)
    axes[0].legend(fontsize=7)
    families = list(TABLE_FAMILIES)
    for i, label in enumerate(("hybrid", "hybrid_broad", "smooth", "library", "uniform", "mixture", "best_source_by_family")):
        heights = [summary["means"][fam]["all"][label]["strip"]["brier"] for fam in families]
        axes[1].bar(np.arange(len(families)) + (i - 3.5) * .11, [np.nan if v is None else v for v in heights], .11, label=label)
    axes[1].set_xticks(range(len(families)), families, rotation=45, fontsize=7)
    axes[1].set_title("strip plain Brier (lower is better; best_source_by_family is privileged)", fontsize=9)
    axes[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(output / "verification.png", dpi=120)
    plt.close(fig)


def write_report(output, summary, settings, info):
    lines = ["# Stage 7.7D executed report — hypothesis verification against later-revealed evidence", "",
             "Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7d/README.md`. "
             f"{settings['test_scenes']} scenes × 8 families × 2 shapes × 3 conditions, seed {settings['test_seed']}. "
             f"eta = {info['calibration']['eta']['eta']}. Primary metric: plain Brier; primary region: the whole hidden strip; "
             "primary pool: all eight families.", "", "## Verdicts (frozen decision rules, applied mechanically)", ""]
    lines += [f"- **{key}**: {value}" for key, value in summary["verdicts"].items()]
    lines += ["", f"Best source by family (PRIVILEGED, in-sample): {summary['best_source_by_family']}", "",
              "## Ratio estimands", "", "| estimand | families | estimate | 95% interval | meaning |", "|---|---|---:|---|---|"]
    for name, e in summary["ratios"].items():
        ci = f"[{e['low']:.3f}, {e['high']:.3f}]" if e["estimable"] else "not estimable"
        lines.append(f"| {name} | {e['families']} | {fmt(e['estimate'], 3)} | {ci} | {e['meaning']} |")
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
    eta = info["calibration"]["eta"]
    lines += ["", "## eta selection (validation episodes only)", "",
              f"grid {eta['eta_grid']}; Brier {[round(b, 6) for b in eta['brier_by_eta']]}; selected {eta['eta']} "
              f"(interior: {eta['interior']}); uniform {eta['uniform_brier']:.6f}; follow-the-leader {eta['ftl_brier']:.6f}"]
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
        raise ValueError("output must be a folder under results/stage_7_7d") from None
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
    log(f"Stage 7.7D evaluation -> {output} (smoke={smoke}, device={device})", log_path)
    libs, models = libraries(), load_networks(device)
    calibration = calibrate(settings, libs, models, device)
    write_json(output / "calibration.json", calibration)
    log(f"eta {calibration['eta']['eta']} (interior {calibration['eta']['interior']}); validation Brier by eta "
        f"{[round(b, 6) for b in calibration['eta']['brier_by_eta']]}", log_path)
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
    calibration = calibrate(settings, libs, models, device)
    saved = json.loads((output / "calibration.json").read_text())
    if calibration["sources"] != saved["sources"]:          # no network output enters it: exact
        raise AssertionError("the Stage 7.7C calibration does not re-derive")
    fresh, old_eta = calibration["eta"], saved["eta"]
    numbers = ("brier_by_eta", "uniform_brier", "ftl_brier")
    if ({k: v for k, v in fresh.items() if k not in numbers} != {k: v for k, v in old_eta.items() if k not in numbers}
            or not all(np.allclose(fresh[k], old_eta[k], rtol=1e-6, atol=0) for k in numbers)):
        raise AssertionError("eta selection does not re-derive (same eta, data and Brier values within 1e-6)")
    calibration = saved                                      # replay with the recorded calibration
    raw = dict(np.load(output / "raw_metrics.npz"))
    if summarize(raw, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    if regenerate_7_7c_digest(settings) != json.loads((output / "dataset_sha256.json").read_text())["test"]:
        raise AssertionError("test data do not regenerate exactly")
    polygons, references, largest = frozen_polygon_family(), ReferenceCache(), 0.
    held_out = compositions_shapes(settings)
    for scene in range(min(replay_scenes, settings["test_scenes"])):
        sums, diagnostics, _ = scene_evaluation(settings, scene, models, references, polygons, held_out, libs, calibration, device)
        old = raw["sums"][scene]
        if not np.array_equal(sums[..., :2], old[..., :2]):
            raise AssertionError("replay changes the region pixel counts")
        largest = max(largest, float(np.max(np.abs(sums - old) / np.maximum(1, np.abs(old)))))
        if not np.allclose(diagnostics, raw["diagnostics"][scene], rtol=1e-6, atol=1e-9, equal_nan=True):
            raise AssertionError("replay changes the diagnostics")
    if largest > 1e-6:
        raise AssertionError(f"replay differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True, "test_data_regenerated": True,
              "runtime_no_leak_checks_rerun_on_all_test_scenes": True, "calibration_and_eta_rederived": True,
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
