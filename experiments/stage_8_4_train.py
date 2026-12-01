"""Stage 8.4, part 1: train the broad sonar networks and calibrate the imagination sources (training and validation data).

Usage, from the repository root:
  .venv/bin/python experiments/stage_8_4_train.py --write-protocol
  .venv/bin/python experiments/stage_8_4_train.py --snapshot-protected
  .venv/bin/python experiments/stage_8_4_train.py --output results/stage_8_4/<run> [--resume]
  .venv/bin/python experiments/stage_8_4_train.py --smoke --output results/stage_8_4/<smoke run>
  .venv/bin/python experiments/stage_8_4_train.py --verify results/stage_8_4/<run>

Experience, the same for the library model and the broad network (as in Stage 7.7C): the Stage 7.7C grammar library
(experiments/stage_7_7c_train.py `broad_library`, 4,096 shapes) and its held-out validation shapes (`validation_shapes`,
512), imported by function name and checked against the SHA-256 that Stage 7.7C recorded. They are shown to the sonar in
the Stage 8.2 training and validation scene draws (src/underwater_sonar_perception.py TRAIN_SEED_8_2 and
VALIDATION_SEED_8_2, imported by name, never written here as numbers), each episode with its Stage 8.2 acoustic condition
(src/underwater_sonar_imagination.py `grammar_episode_task`).

Trained here: three broad sonar networks, the Stage 8.2 temporal PerceptionNet with the Stage 8.2 recipe
(experiments/stage_8_2_train.py `train_network`, unchanged), selected on validation shadow Brier.

Calibrated here, on validation episodes only (never test data), with the frozen Stage 8.3 evidence reader and alpha:
- the priors (Stage 7.7C rule): library temperatures (raw Brier) and isotonic maps for smooth, library and
  library_familiar, and for the PRIVILEGED perfect-evidence smooth and library, on grammar validation episodes 0-255
- the verification rate eta (Stage 7.7D rule and grid), then the arbiter and fixed-prior gates (Stage 7.7E rule and
  grids), on the selection episodes: grammar validation episodes 256-447 and Stage 8.2 familiar validation episodes
  256-319, so one quarter familiar, the share of familiar shapes at the familiar size in the test pool (2 of 8 families)
All Stage 8.4 seeds are defined here, so that no src module holds them. This script never generates test data.
"""
import argparse
from dataclasses import asdict
import importlib.metadata
import itertools
import json
from multiprocessing import get_context
from pathlib import Path
import platform
import sys
import time

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import log, pick_device, sha, write_json
from experiments.stage_7_7a import FALLBACK, MIN_COUNT
from experiments.stage_7_7c_train import LIBRARY_SIZE, VALIDATION_SHAPES, broad_library, validation_shapes
from experiments.stage_7_7e import A_GRID, B_GRID, EPSILON_GRID, FIXED_A_GRID, VERIFICATION_OPTIONS
from experiments.stage_8_2 import predict_sonar
from experiments.stage_8_2_train import (
    RECIPE_KEYS, STAGE_7_2_PROTOCOL_SHA256, dataset_hashes, frozen_stage_7_2_protocol, load_network, sonar_dataset,
    train_network, validation_scores,
)
from experiments.stage_8_3_train import reader_from
from src.underwater_arbitration import arbiter_weights, log_prior_trust, novelty_features
from src.underwater_benchmark import STEPS, array_sha256
from src.underwater_completion import fit_isotonic, isotonic_probability
from src.underwater_compositional import EPS, ShapeLibrary
from src.underwater_environment import shape_mask
from src.underwater_grammar import CANVAS, familiar_canvas_shapes
from src.underwater_memory import estimate_offsets
from src.underwater_models import parameter_count
from src.underwater_sonar import DEFAULT_POSE, environment_description
from src.underwater_sonar_imagination import (
    GRAMMAR_LABEL, SOURCE_ORDER, calibrated, grammar_episode_task, imagination_features, source_stack,
)
from src.underwater_sonar_perception import LIT, OBSERVED, SHADOW, TRAIN_SEED_8_2, VALIDATION_SEED_8_2, coverage_map
from src.underwater_verification import ETA_GRID, trust_weights, verification_losses

# ----------------------------------------------------------------------------- seeds of Stage 8.4 (fresh; scanned)

TEST_SEED_8_4 = 840300
TEST_SHAPES_SEED_8_4 = 840400
BOOTSTRAP_SEED_8_4 = 840900
BROAD_SEEDS_8_4 = (840611, 840612, 840613)
SMOKE_SEEDS_8_4 = {"feasibility": 849901, "feasibility_shapes": 849902, "feasibility_calibration": 849903,
                   "feasibility_calibration_shapes": 849904, "smoke_test": 849905, "smoke_test_shapes": 849906,
                   "pilot": 849907, "pilot_shapes": 849908, "unit_tests": 849909, "smoke_train": 849910,
                   "smoke_validation": 849911}

TRAINING_PROTOCOL_FILE = ROOT / "research" / "stage_8_4" / "training_protocol.json"
MANIFEST = ROOT / "research" / "stage_8" / "protected_sha256_before_stage_8_4.json"
RESULTS_DIR = ROOT / "results" / "stage_8_4"
STAGE_7_7C_TRAINING_PROTOCOL = ROOT / "research" / "stage_7_7c" / "training_protocol.json"
STAGE_8_2_TRAINING = "results/stage_8_2/20261130_sonar_perception_v1/training"
STAGE_8_3_TRAINING = "results/stage_8_3/20261130_acoustic_memory_v1/training"
OWN_FILES = ("research/stage_8/PROGRESS.md", "research/stage_8/ROADMAP.md",
             "research/stage_8/protected_sha256_before_stage_8_4.json", "research/stage_8_4/", "results/stage_8_4/",
             "experiments/stage_8_4", "tests/test_stage_8_4.py", "src/underwater_sonar_imagination.py")
TRAIN_SOURCES = ("src/underwater_sonar.py", "src/underwater_multimodal.py", "src/underwater_sonar_perception.py",
                 "src/underwater_sonar_memory.py", "src/underwater_sonar_imagination.py", "src/underwater_memory.py",
                 "src/underwater_completion.py", "src/underwater_compositional.py", "src/underwater_grammar.py",
                 "src/underwater_verification.py", "src/underwater_arbitration.py", "src/underwater_environment.py",
                 "src/underwater_benchmark.py", "src/underwater_models.py", "experiments/stage_7_2.py",
                 "experiments/stage_7_7a.py", "experiments/stage_7_7c_train.py", "experiments/stage_7_7e.py",
                 "experiments/stage_8_2.py", "experiments/stage_8_2_train.py", "experiments/stage_8_3_train.py",
                 "experiments/stage_8_4_train.py")
TRAINING_CODE = ("src/underwater_sonar_imagination.py", "experiments/stage_8_4_train.py")   # pinned by the training protocol
WORKERS = 8
TAU_GRID_8_4 = (.25, .5, 1., 2., 4., 8., 16., 32., 64., 128., 256., 512.)   # Stage 7.7C grid, extended at both ends
PRIOR_NAMES = ("smooth", "library", "library_familiar", "smooth_perfect", "library_perfect")
EPISODES = {"priors": [0, 256], "selection_grammar": [256, 448], "selection_familiar": [256, 320]}
SMOKE_EPISODES = {"priors": [0, 8], "selection_grammar": [8, 14], "selection_familiar": [8, 10]}


def stage_8_2_networks():
    """The frozen Stage 8.2 temporal (familiar) networks, named familiar_1..3 by checkpoint order: {name: (path, sha)}."""
    paths = sorted((ROOT / STAGE_8_2_TRAINING / "checkpoints").glob("temporal_seed*.pt"))
    if len(paths) != 3:
        raise AssertionError("expected three Stage 8.2 temporal networks")
    return {f"familiar_{i + 1}": (str(p.relative_to(ROOT)), sha(p)) for i, p in enumerate(paths)}


def stage_7_7c_record():
    record = json.loads(STAGE_7_7C_TRAINING_PROTOCOL.read_text())
    return {"library_sha256": record["library"]["sha256"], "validation_shapes_sha256": record["validation_shapes"]["sha256"]}


def experience():
    """The Stage 7.7C library [4096, 20, 20] and validation shapes [512, 20, 20], checked against Stage 7.7C's record."""
    library = broad_library()[0]
    validation = validation_shapes(library)[0]
    record = stage_7_7c_record()
    if array_sha256(library) != record["library_sha256"] or array_sha256(validation) != record["validation_shapes_sha256"]:
        raise AssertionError("the Stage 7.7C library or validation shapes do not reproduce")
    return library, validation


def libraries(library):
    familiar = familiar_canvas_shapes([shape_mask("square", 15), shape_mask("triangle", 15)])
    return {"library": ShapeLibrary(library), "library_familiar": ShapeLibrary(familiar)}


def training_settings(smoke=False):
    stage_7_2 = frozen_stage_7_2_protocol()
    record = stage_7_7c_record()
    settings = {
        "stage": "8.4", "version": 1, "smoke": smoke,
        "part": "training: broad sonar networks and calibration of the imagination sources (training and validation "
                "episodes only)",
        "acoustic_environment": environment_description(),
        "pose": {"name": "south", **asdict(DEFAULT_POSE)},
        "experience": {
            "library": "experiments/stage_7_7c_train.py broad_library (Stage 7.7C, imported by function name)",
            "library_size": LIBRARY_SIZE, "library_sha256": record["library_sha256"],
            "validation_shapes": "experiments/stage_7_7c_train.py validation_shapes (never byte-identical to a library "
                                 "shape)", "validation_size": VALIDATION_SHAPES,
            "validation_shapes_sha256": record["validation_shapes_sha256"],
            "check": "both arrays must hash to the values in research/stage_7_7c/training_protocol.json",
            "canvas": CANVAS},
        "data": {"episodes": "src/underwater_sonar_imagination.py grammar_episode_task: build_episode(draw_scene(seed, i), "
                             "shape i) with the Stage 8.2 acoustic condition training_condition(seed, i), south pose, all "
                             f"12 pings; latent label {GRAMMAR_LABEL!r}",
                 "train": "draws of src/underwater_sonar_perception.py TRAIN_SEED_8_2, shape i = library[i]",
                 "validation": "draws of VALIDATION_SEED_8_2, shape i = validation_shapes[i]",
                 "train_episodes": LIBRARY_SIZE, "validation_episodes": VALIDATION_SHAPES,
                 "difference_from_stage_8_2": "only the shape and, through the 20 px canvas, the start position; every "
                                              "acoustic draw and condition is the Stage 8.2 episode's"},
        "familiar_validation": {"source": "the Stage 8.2 validation episodes (experiments/stage_8_2_train.py sonar_dataset "
                                          "with VALIDATION_SEED_8_2, 512 episodes), regenerated",
                                "check": f"must hash to {STAGE_8_2_TRAINING}/dataset_sha256.json 'validation'"},
        "network": {"architecture": stage_7_2["network"]["architecture"]
                                    + " (src/underwater_models.py PerceptionNet(temporal=True), imported unchanged)",
                    "width": stage_7_2["network"]["width"],
                    "inputs": "as Stage 8.2: 3 sonar data channels + coverage mask"},
        "training": {**{key: stage_7_2["training"][key] for key in RECIPE_KEYS}, "seeds": list(BROAD_SEEDS_8_4),
                     "function": "experiments/stage_8_2_train.py train_network('temporal', ...), unchanged",
                     "selection": "epoch with lowest validation shadow-region Brier (pixel-weighted; true acoustic regions "
                                  "of the grammar validation episodes)", "device": "mps"},
        "recipe_copied_from": {"path": "research/stage_7_2/protocol.json", "sha256": STAGE_7_2_PROTOCOL_SHA256,
                               "keys": list(RECIPE_KEYS)},
        "frozen_inputs_sha256": {
            **{path: digest for path, digest in stage_8_2_networks().values()},
            f"{STAGE_8_2_TRAINING}/dataset_sha256.json": sha(ROOT / STAGE_8_2_TRAINING / "dataset_sha256.json"),
            f"{STAGE_8_3_TRAINING}/memory_fit.json": sha(ROOT / STAGE_8_3_TRAINING / "memory_fit.json"),
            "research/stage_7_7c/training_protocol.json": sha(STAGE_7_7C_TRAINING_PROTOCOL)},
        "evidence": {"reader": f"the frozen Stage 8.3 evidence reader and memory alpha ({STAGE_8_3_TRAINING}/memory_fit.json)",
                     "memory": "Stage 7.7A memory_predictions (fallback, min_count as Stage 7.7A), estimated motion "
                               "(estimate_offsets on the reader's output)",
                     "perfect": "PRIVILEGED: the true acoustic evidence (observed object pixels = 1, wholly lit pixels = "
                                "0; Stage 8.2 regions) with the true positions"},
        "calibration": {
            "episodes": SMOKE_EPISODES if smoke else EPISODES,
            "priors": {"names": list(PRIOR_NAMES), "episodes": "grammar validation episodes priors[0]..priors[1]-1",
                       "rule": "Stage 7.7C calibrate: per library, the temperature with the lowest raw Brier on the "
                               "answer-mask pixels, then an isotonic map (src/underwater_completion.py fit_isotonic) of "
                               "that temperature's predictive; smooth: an isotonic map of the harmonic field",
                       "tau_grid": list(TAU_GRID_8_4),
                       "tau_grid_note": "the Stage 7.7C grid extended at both ends (0.25, 0.5 and 256, 512): on the "
                                        "feasibility smoke seed the library chose the lower edge and library_familiar "
                                        "the upper edge of the Stage 7.7C grid; an edge flag is recorded",
                       "likelihood_floor": EPS},
            "eta": {"rule": "Stage 7.7D select_eta: lowest plain Brier of the verified mixture (uniform prior) over "
                            "ETA_GRID, here on the true acoustic shadow pixels of the selection episodes",
                    "grid": list(ETA_GRID)},
            "gate": {"rule": "Stage 7.7E select_gate: arbiter (a, b, epsilon, verification on/off) and fixed prior (a, "
                             "epsilon, verification on/off), each by lowest plain Brier on the true acoustic shadow pixels "
                             "of the selection episodes, verification at the selected eta; novelty at the library's "
                             "temperature", "a_grid": list(A_GRID), "b_grid": list(B_GRID),
                     "epsilon_grid": list(EPSILON_GRID), "fixed_prior_a_grid": list(FIXED_A_GRID),
                     "verification_options": list(VERIFICATION_OPTIONS)},
            "selection_episodes": "grammar validation episodes selection_grammar[0]..[1]-1 and Stage 8.2 familiar "
                                  "validation episodes selection_familiar[0]..[1]-1",
            "selection_mix": "one quarter familiar: the test pool's share of familiar shapes at the familiar size (familiar "
                             "and motion, 2 of 8 families); chosen before any fit (Stage 7.7E fitted on a half familiar mix "
                             "and disclosed the mismatch)",
            "selection_caveat": "validation holds no 20 px familiar-shaped episodes and no out-of-grammar shapes",
            "pairs": "source pair i: familiar network i (Stage 8.2 temporal, checkpoint order) with broad network i "
                     "(seed order)"},
        "checkpoints": "<run>/training/checkpoints/broad_seed{seed}.pt",
        "test_data": "none generated by this script",
        "code_sha256": {name: sha(ROOT / name) for name in TRAINING_CODE},
    }
    if smoke:  # fresh smoke draws (8.4 smoke seeds); the first library and validation shapes
        settings["data"].update(train="draws of SMOKE_SEEDS_8_4 smoke_train, shape i = library[i]",
                                validation="draws of SMOKE_SEEDS_8_4 smoke_validation, shape i = validation_shapes[i]",
                                train_episodes=64, validation_episodes=16,
                                seeds=[SMOKE_SEEDS_8_4["smoke_train"], SMOKE_SEEDS_8_4["smoke_validation"]])
        settings["familiar_validation"] = {"source": "familiar episodes of the smoke validation draws (sonar_dataset "
                                                     "with SMOKE_SEEDS_8_4 smoke_validation, 16 episodes)", "check": None}
        settings["training"] = dict(settings["training"], seeds=[BROAD_SEEDS_8_4[0]], epochs=1)
    return json.loads(json.dumps(settings))


def write_protocol():
    if TRAINING_PROTOCOL_FILE.exists():
        raise FileExistsError(f"{TRAINING_PROTOCOL_FILE} is frozen; it is never overwritten")
    TRAINING_PROTOCOL_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(TRAINING_PROTOCOL_FILE, training_settings())
    print(f"wrote {TRAINING_PROTOCOL_FILE}  sha256={sha(TRAINING_PROTOCOL_FILE)}")


# ----------------------------------------------------------------------------- protected earlier files

def protected_files():
    """Every earlier file (all of Stage 7, 8.1, 8.2 and 8.3, documents and results included)."""
    files = {}
    for folder in ("checkpoints", "data", "experiments", "research", "results", "src", "tests"):
        for path in sorted((ROOT / folder).rglob("*")):
            name = str(path.relative_to(ROOT))
            if (path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store"
                    and not name.startswith(OWN_FILES)):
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


# ----------------------------------------------------------------------------- data

def grammar_dataset(seed, shapes, workers=WORKERS):
    """Grammar sonar episodes 0..len(shapes)-1 of the draws of `seed` (episode i shows shapes[i])."""
    count = len(shapes)
    data = {"features": np.zeros((count, STEPS, 64, 64, 3), dtype=np.float32),
            "occupancy": np.zeros((count, STEPS, 64, 64), dtype=bool),
            "regions": np.zeros((count, STEPS, 64, 64), dtype=np.int8),
            "positions": np.zeros((count, STEPS, 2), dtype=np.int64), "conditions": []}
    with get_context("spawn").Pool(workers) as pool:
        tasks = [(seed, i, shapes[i]) for i in range(count)]
        for i, (f, o, r, c, p) in enumerate(pool.imap(grammar_episode_task, tasks, chunksize=16)):
            data["features"][i], data["occupancy"][i], data["regions"][i], data["positions"][i] = f, o, r, p
            data["conditions"].append(asdict(c))
    return data


def grammar_hashes(data):
    return {**dataset_hashes(data), "positions": array_sha256(data["positions"])}


def datasets(settings):
    library, validation_shapes_ = experience()
    if settings["smoke"]:
        seeds = settings["data"]["seeds"]
        train_shapes, validation_set = library[:settings["data"]["train_episodes"]], \
            validation_shapes_[:settings["data"]["validation_episodes"]]
    else:
        seeds = (TRAIN_SEED_8_2, VALIDATION_SEED_8_2)
        train_shapes, validation_set = library, validation_shapes_
    train = grammar_dataset(seeds[0], train_shapes)
    validation = grammar_dataset(seeds[1], validation_set)
    familiar = sonar_dataset(seeds[1], 16 if settings["smoke"] else 512)
    hashes = {"train": grammar_hashes(train), "validation": grammar_hashes(validation),
              "familiar_validation": dataset_hashes(familiar)}
    if not settings["smoke"]:
        stored = json.loads((ROOT / STAGE_8_2_TRAINING / "dataset_sha256.json").read_text())["validation"]
        if hashes["familiar_validation"] != stored:
            raise AssertionError("the regenerated Stage 8.2 validation episodes differ from the stored digests")
    return train, validation, familiar, hashes, library


def take(data, span):
    return {key: (value[span[0]:span[1]] if not isinstance(value, list) else value[span[0]:span[1]])
            for key, value in data.items()}


# ----------------------------------------------------------------------------- calibration (validation only)

def reader_and_alpha():
    fit = json.loads((ROOT / STAGE_8_3_TRAINING / "memory_fit.json").read_text())
    return reader_from(fit), fit["alpha"]


def calibrate_priors(validation, libs, reader, alpha, coverage, span):
    """Stage 7.7C calibrate on grammar validation episodes span[0]..span[1]-1 (estimated and PRIVILEGED perfect)."""
    raw = {name: ([], []) for name in PRIOR_NAMES}
    always = np.ones(STEPS, dtype=bool)
    for i in range(*span):
        truth, codes = validation["occupancy"][i], validation["regions"][i]
        p, evidence = reader.read(validation["features"][i], coverage, DEFAULT_POSE)
        offsets, anchored = estimate_offsets(p, evidence)
        true_evidence = (codes == OBSERVED) | (codes == LIT)
        q = np.where(true_evidence, truth, False).astype(np.float64)
        for suffix, pp, ev, off, anc, names in (("", p, evidence, offsets, anchored, ("library", "library_familiar")),
                                                ("_perfect", q, true_evidence, validation["positions"][i], always,
                                                 ("library",))):
            _, _, features = imagination_features(pp, ev, off, anc, alpha, {n: (libs[n], TAU_GRID_8_4) for n in names},
                                                  FALLBACK, MIN_COUNT)
            unknown = features["unknown"]
            raw[f"smooth{suffix}"][0].append(features["smooth"][unknown])
            raw[f"smooth{suffix}"][1].append(truth[unknown])
            for name in names:
                raw[f"{name}{suffix}"][0].append(features[name][:, unknown])
                raw[f"{name}{suffix}"][1].append(truth[unknown])
    priors = {}
    for name, (xs, ys) in raw.items():
        y = np.concatenate(ys).astype(float)
        entry = {"object_rate": float(y.mean()), "validation_brier_of_constant_base_rate": float(y.mean() * (1 - y.mean()))}
        if name.startswith("smooth"):
            x = np.concatenate(xs)
        else:
            values = np.concatenate(xs, axis=1)
            briers = ((values - y[None]) ** 2).mean(1)
            k = int(np.argmin(briers))
            entry.update(tau=float(TAU_GRID_8_4[k]), tau_grid=list(TAU_GRID_8_4), raw_brier_by_tau=[float(b) for b in briers],
                         tau_at_grid_edge=bool(k in (0, len(TAU_GRID_8_4) - 1)))
            x = values[k]
        fit = fit_isotonic(x, y)
        fitted = isotonic_probability(x, fit)
        priors[name] = {**entry, **fit, "bins": len(fit["values"]), "validation_brier": float(((fitted - y) ** 2).mean())}
    return priors


def network_predictions(paths, features, coverage, device):
    out = []
    for path in paths:
        model = load_network(path, device)[0]
        out.append(predict_sonar(model, features, coverage, device).astype(np.float64))
    return out


def selection_inputs(data, familiar_nets, broad_nets, priors, libs, reader, alpha, coverage):
    """Per selection episode: (sources on the true shadow pixels [pairs, 4, pixels], their frame index [pixels],
    verification losses [pairs, T, 4], novelty [T], truth on those pixels [pixels])."""
    tau = priors["library"]["tau"]
    out = []
    for i in range(len(data["features"])):
        p, evidence = reader.read(data["features"][i], coverage, DEFAULT_POSE)
        offsets, anchored = estimate_offsets(p, evidence)
        memory, remembered, features = imagination_features(p, evidence, offsets, anchored, alpha,
                                                            {"library": (libs["library"], (tau,))}, FALLBACK, MIN_COUNT)
        smooth, library = calibrated(features, "smooth", priors), calibrated(features, "library", priors)
        shadow = data["regions"][i] == SHADOW
        sources, losses = [], []
        for f, b in zip(familiar_nets, broad_nets):
            pair = source_stack(memory, remembered, features["unknown"], f[i], b[i], smooth, library)
            losses.append(verification_losses(p, evidence, offsets, anchored, pair)[0])
            sources.append(pair[:, shadow])
        novelty, _ = novelty_features(p, evidence, offsets, anchored, alpha, libs["library"], libs["library_familiar"], tau)
        out.append((np.stack(sources), np.nonzero(shadow)[0], np.stack(losses), novelty, data["occupancy"][i][shadow]))
    return out


def select_eta(inputs):
    """Stage 7.7D rule on the shadow pixels: eta of the verified mixture (uniform prior) with the lowest plain Brier."""
    sums, uniform, pixels = np.zeros(len(ETA_GRID)), 0., 0
    for sources, frame_of, losses, _, target in inputs:
        for pair, loss in zip(sources, losses):
            for k, eta in enumerate(ETA_GRID):
                sums[k] += (((trust_weights(loss, eta)[frame_of].T * pair).sum(0) - target) ** 2).sum()
            uniform += ((pair.mean(0) - target) ** 2).sum()
            pixels += len(target)
    brier = sums / pixels
    best = int(np.argmin(brier))
    return {"eta": float(ETA_GRID[best]), "eta_grid": list(ETA_GRID), "brier_by_eta": [float(b) for b in brier],
            "uniform_brier": float(uniform / pixels), "interior": bool(0 < best < len(ETA_GRID) - 1)}


def _selection(grid, sums, pixels, names, grids):
    """As Stage 7.7E _selection (experiments/stage_7_7e.py)."""
    brier = sums / pixels
    best = int(np.argmin(brier))
    chosen = {name: bool(x) if name == "verification" else float(x) for name, x in zip(names, grid[best])}
    edges = {name: chosen[name] in (values[0], values[-1]) for name, values in zip(names, grids) if name != "verification"}
    column = names.index("verification")
    by_verification = {"on" if option else "off": float(min(b for b, point in zip(brier, grid) if point[column] == option))
                       for option in VERIFICATION_OPTIONS}
    return {**chosen, "brier": float(brier[best]), "brier_grid": [float(x) for x in brier], "selected_at_grid_edge": edges,
            "best_brier_by_verification": by_verification}


def select_gate(inputs, eta):
    """Stage 7.7E rule on the shadow pixels: arbiter (a, b, epsilon, verification) and fixed prior (a, epsilon, verification)."""
    priors = list(itertools.product(A_GRID, B_GRID, EPSILON_GRID))
    fixed_priors = list(itertools.product(FIXED_A_GRID, EPSILON_GRID))
    etas = [eta if verified else 0. for verified in VERIFICATION_OPTIONS]                 # eta 0: the prior alone
    sums, fixed_sums, pixels = np.zeros((len(priors), len(etas))), np.zeros((len(fixed_priors), len(etas))), 0
    for sources, frame_of, losses, novelty, target in inputs:
        for pair, loss in zip(sources, losses):                                           # pair [4, pixels]

            def squared_errors(log_prior):
                return [(((arbiter_weights(log_prior, loss, e)[frame_of].T * pair).sum(0) - target) ** 2).sum()
                        for e in etas]

            for g, (a, b, epsilon) in enumerate(priors):
                sums[g] += squared_errors(log_prior_trust(novelty, a, b, epsilon))
            for g, (a, epsilon) in enumerate(fixed_priors):
                fixed_sums[g] += squared_errors(log_prior_trust(np.zeros_like(novelty), a, 0., epsilon))
            pixels += len(target)
    grid = list(itertools.product(A_GRID, B_GRID, EPSILON_GRID, VERIFICATION_OPTIONS))
    fixed_grid = list(itertools.product(FIXED_A_GRID, EPSILON_GRID, VERIFICATION_OPTIONS))
    return {**_selection(grid, sums.ravel(), pixels, ("a", "b", "epsilon", "verification"),
                         (A_GRID, B_GRID, EPSILON_GRID, VERIFICATION_OPTIONS)),
            "grid_order": "itertools.product(A_GRID, B_GRID, EPSILON_GRID, VERIFICATION_OPTIONS)",
            "fixed_prior": {**_selection(fixed_grid, fixed_sums.ravel(), pixels, ("a", "epsilon", "verification"),
                                         (FIXED_A_GRID, EPSILON_GRID, VERIFICATION_OPTIONS)),
                            "grid_order": "itertools.product(FIXED_A_GRID, EPSILON_GRID, VERIFICATION_OPTIONS)"}}


def calibrate(settings, validation, familiar, libs, broad_paths, device, log_path=None):
    """Priors, eta and gates from validation episodes only. Returns the calibration record."""
    reader, alpha = reader_and_alpha()
    coverage = coverage_map(DEFAULT_POSE)
    spans = settings["calibration"]["episodes"]
    started = time.time()
    priors = calibrate_priors(validation, libs, reader, alpha, coverage, spans["priors"])
    log(f"priors calibrated ({time.time() - started:.0f} s): library tau {priors['library']['tau']}, library_familiar "
        f"tau {priors['library_familiar']['tau']}, library_perfect tau {priors['library_perfect']['tau']}", log_path)
    familiar_paths = [ROOT / path for path, _ in stage_8_2_networks().values()]
    broad = [broad_paths[min(i, len(broad_paths) - 1)] for i in range(len(familiar_paths))]   # smoke: one broad network
    selection = {"grammar": take(validation, spans["selection_grammar"]),
                 "familiar": take(familiar, spans["selection_familiar"])}
    inputs = []
    for name, data in selection.items():
        familiar_nets = network_predictions(familiar_paths, data["features"], coverage, device)
        broad_nets = network_predictions(broad, data["features"], coverage, device)
        inputs += selection_inputs(data, familiar_nets, broad_nets, priors, libs, reader, alpha, coverage)
    eta = select_eta(inputs)
    gate = select_gate(inputs, eta["eta"])
    log(f"eta {eta['eta']} (interior {eta['interior']}); gate a {gate['a']} b {gate['b']} epsilon {gate['epsilon']:.4f} "
        f"verification {gate['verification']}; fixed prior a {gate['fixed_prior']['a']:.4f} epsilon "
        f"{gate['fixed_prior']['epsilon']:.4f} verification {gate['fixed_prior']['verification']} "
        f"({time.time() - started:.0f} s)", log_path)
    return {"alpha": alpha, "priors": priors, "novelty_tau": priors["library"]["tau"], "eta": eta, "gate": gate,
            "selection_episodes": {name: len(data["features"]) for name, data in selection.items()},
            "source_order": list(SOURCE_ORDER)}


# ----------------------------------------------------------------------------- training

def checkpoint_paths(training_dir, settings):
    return {f"broad_s{seed}": training_dir / "checkpoints" / f"broad_seed{seed}.pt" for seed in settings["training"]["seeds"]}


def check_or_write(path, value, resume):
    value = json.loads(json.dumps(value))
    if resume and path.exists():
        if json.loads(path.read_text()) != value:
            raise AssertionError(f"{path.name} differs from the interrupted run")
        return
    write_json(path, value)


def train(output, smoke, resume):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_8_4") from None
    training_dir = output / "training"
    if training_dir.exists() and not resume:
        raise FileExistsError("training folder exists; use a new run folder (or --resume)")
    settings = training_settings(smoke)
    device = pick_device()
    if not smoke:
        if not TRAINING_PROTOCOL_FILE.exists():
            raise FileNotFoundError("freeze the training protocol first (--write-protocol)")
        if json.loads(TRAINING_PROTOCOL_FILE.read_text()) != settings:
            raise AssertionError("settings differ from the frozen training protocol")
        if not MANIFEST.exists():
            raise FileNotFoundError("take the protected-file snapshot first (--snapshot-protected)")
        if device.type != settings["training"]["device"]:
            raise RuntimeError(f"the frozen protocol trains on {settings['training']['device']}, not {device.type}")
    if MANIFEST.exists():
        check_protected()
    training_dir.mkdir(parents=True, exist_ok=resume)
    log_path = training_dir / "training.log"
    check_or_write(training_dir / "training_protocol_used.json", settings, resume)
    check_or_write(training_dir / "training_environment.json", {
        "python": platform.python_version(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_training_protocol_sha256": None if smoke else sha(TRAINING_PROTOCOL_FILE),
        "source_sha256": {name: sha(ROOT / name) for name in TRAIN_SOURCES}}, resume)
    log(f"Stage 8.4 training -> {training_dir} (smoke={smoke}, device={device})", log_path)
    started = time.time()
    train_data, validation_data, familiar_data, hashes, library = datasets(settings)
    check_or_write(training_dir / "dataset_sha256.json", hashes, resume)
    log(f"generated {len(train_data['features'])} training and {len(validation_data['features'])} validation grammar "
        f"episodes; regenerated {len(familiar_data['features'])} familiar validation episodes "
        f"({time.time() - started:.0f} s)", log_path)
    coverage = coverage_map(DEFAULT_POSE)
    histories, paths = {}, []
    for name, path in checkpoint_paths(training_dir, settings).items():
        seed = int(name.rsplit("_s", 1)[1])
        if resume and path.exists():
            saved = torch.load(path, map_location="cpu", weights_only=False)
            log(f"kept {path.name} from the interrupted run (selected epoch {saved['selected_epoch']})", log_path)
        else:
            model, history, best = train_network("temporal", seed, train_data, validation_data, coverage, settings,
                                                 device, log_path)
            saved = {"state_dict": best["state"], "kind": "temporal", "experience": "Stage 7.7C grammar library",
                     "seed": seed, "sensor": "sonar 8.1, south pose", "selected_epoch": best["epoch"],
                     "selected_validation_shadow_brier": best["shadow_brier"], "history": history,
                     "parameters": parameter_count(model)}
            path.parent.mkdir(exist_ok=True)
            torch.save(saved, path)
        histories[name] = {"selected_epoch": saved["selected_epoch"], "history": saved["history"],
                           "selected_validation_shadow_brier": saved["selected_validation_shadow_brier"]}
        paths.append(path)
    write_json(training_dir / "training_history.json", histories)
    del train_data
    calibration = calibrate(settings, validation_data, familiar_data, libraries(library), paths, device, log_path)
    check_or_write(training_dir / "calibration.json", calibration, resume)
    write_json(training_dir / "training_artifact_sha256.json",
               {str(p.relative_to(training_dir)): sha(p) for p in sorted(training_dir.rglob("*"))
                if p.is_file() and p.name not in ("training_artifact_sha256.json", "training.log", ".DS_Store")})
    log(f"training done ({time.time() - started:.0f} s)", log_path)


def _max_difference(fresh, saved, path="", out=None):
    """Largest absolute difference between two JSON trees of equal structure (raises on structural differences)."""
    out = [0.] if out is None else out
    if isinstance(saved, dict):
        if set(fresh) != set(saved):
            raise AssertionError(f"calibration keys differ at {path}")
        for key in saved:
            _max_difference(fresh[key], saved[key], f"{path}/{key}", out)
    elif isinstance(saved, list):
        if len(fresh) != len(saved):
            raise AssertionError(f"calibration lengths differ at {path}")
        for i, (a, b) in enumerate(zip(fresh, saved)):
            _max_difference(a, b, f"{path}/{i}", out)
    elif isinstance(saved, bool) or saved is None or isinstance(saved, str):
        if fresh != saved:
            raise AssertionError(f"calibration differs at {path}: {fresh} != {saved}")
    else:
        out[0] = max(out[0], abs(float(fresh) - float(saved)))
    return out[0]


def verify_training(output, device=None):
    """Hashes, unchanged code, exact data regeneration, selection replay, calibration refit."""
    training_dir = output.resolve() / "training"
    settings = json.loads((training_dir / "training_protocol_used.json").read_text())
    manifest = json.loads((training_dir / "training_artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(training_dir / name) != digest:
            raise AssertionError(f"training artifact changed: {name}")
    environment = json.loads((training_dir / "training_environment.json").read_text())
    changed = [name for name, digest in environment["source_sha256"].items() if sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"training code changed since training: {changed}")
    if not settings["smoke"] and json.loads(TRAINING_PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("frozen training protocol differs from the one used")
    if settings != training_settings(settings["smoke"]):
        raise AssertionError("training settings no longer reproduce from the code")
    train_data, validation_data, familiar_data, hashes, library = datasets(settings)
    if hashes != json.loads((training_dir / "dataset_sha256.json").read_text()):
        raise AssertionError("training/validation data do not regenerate exactly")
    del train_data
    device = device or pick_device()
    coverage = coverage_map(DEFAULT_POSE)
    histories = json.loads((training_dir / "training_history.json").read_text())
    largest, paths = 0., []
    for name, path in checkpoint_paths(training_dir, settings).items():
        if str(path.relative_to(training_dir)) not in manifest:
            raise AssertionError(f"missing checkpoint {path.name}")
        model, saved = load_network(path, device)
        scores = [h["shadow_brier"] for h in saved["history"]]
        if (len(scores) != settings["training"]["epochs"] or saved["selected_epoch"] != int(np.argmin(scores)) + 1
                or saved["selected_validation_shadow_brier"] != min(scores)):
            raise AssertionError(f"{path.name}: the saved epoch is not the first with the lowest validation shadow Brier")
        if json.loads(json.dumps({"selected_epoch": saved["selected_epoch"], "history": saved["history"],
                                  "selected_validation_shadow_brier": saved["selected_validation_shadow_brier"]})) \
                != histories[name]:
            raise AssertionError(f"training_history.json disagrees with {path.name}")
        score = validation_scores(model, validation_data, coverage, device)["shadow_brier"]
        largest = max(largest, abs(score - saved["selected_validation_shadow_brier"]))
        paths.append(path)
    if largest > 1e-5:
        raise AssertionError(f"validation selection does not replay: difference {largest}")
    fresh = json.loads(json.dumps(calibrate(settings, validation_data, familiar_data, libraries(library), paths, device)))
    saved_calibration = json.loads((training_dir / "calibration.json").read_text())
    calibration_difference = _max_difference(fresh, saved_calibration)
    if calibration_difference > 1e-9:
        raise AssertionError(f"the calibration does not refit: largest difference {calibration_difference}")
    result = {"training_artifacts_verified": len(manifest), "data_regenerated": True,
              "familiar_validation_identical_to_stage_8_2": not settings["smoke"],
              "experience_identical_to_stage_7_7c": True, "training_code_unchanged": True, "selection_rechecked": True,
              "validation_replay_max_difference": largest, "calibration_refit_max_difference": calibration_difference,
              "protected": check_protected() if MANIFEST.exists() else None}
    print(json.dumps(result, indent=1))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write-protocol", action="store_true")
    mode.add_argument("--snapshot-protected", action="store_true")
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.write_protocol:
        write_protocol()
    elif args.snapshot_protected:
        snapshot_protected()
    elif args.verify:
        verify_training(args.verify)
    else:
        train(args.output, args.smoke, args.resume)


if __name__ == "__main__":
    main()
