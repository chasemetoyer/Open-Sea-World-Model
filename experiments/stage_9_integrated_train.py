"""Integrated Stages 9.3-9.8, part 1 (Mac side): protected files, the trunk's training protocol, Modal staging and
collection, the 9.8 arm selection and the training verify.

The design is in research/stage_9/ROADMAP.md, "Integrated Stages 9.3-9.8". This file holds the campaign's training-side
seeds. Every earlier file is protected by a SHA-256 snapshot taken before any campaign training.

Usage, from the repository root:
  .venv/bin/python experiments/stage_9_integrated_train.py --snapshot-protected | --check-protected
  .venv/bin/python experiments/stage_9_integrated_train.py --write-protocol
  .venv/bin/python experiments/stage_9_integrated_train.py --smoke --output results/stage_9_integrated/<smoke run>
  .venv/bin/python experiments/stage_9_integrated_train.py --stage-inputs <folder> --phase sweep|final [--sweep <run>]
  .venv/bin/python experiments/stage_9_integrated_train.py --collect results/stage_9_integrated/<run> --modal <folder>
  .venv/bin/python experiments/stage_9_integrated_train.py --select results/stage_9_integrated/<sweep run>
  .venv/bin/python experiments/stage_9_integrated_train.py --verify results/stage_9_integrated/<run>
The Modal steps between --stage-inputs and --collect are in experiments/stage_9_integrated_modal.py.

**Compute.** Training runs on Modal GPUs (approved by the user on 2026-12-07, "Approve, train on Modal"), under the
campaign cap of $3.00 (ROADMAP). Each call records its wall time and an estimated cost (COST_PER_HOUR: the GPU, CPU and
memory requested). The final phase trains at most three seeds of the chosen arm, as many as fit under the cap after the
sweep's recorded cost (at least one; the shortfall is disclosed). Everything else runs on the Mac.

**Data.** Exactly 9.1's and 9.2's training and validation episodes (experiments/stage_9_1_train.py datasets). On Modal
the training call reads the arrays Stage 9.2 already placed on its volume (open-sea-stage-9-2, /arrays/full_v1) and
re-hashes them against Stage 9.1's stored digests before training. Nothing is written to that volume.

**Training.** src/underwater_world_trunk.py train_trunk: 9.2's recipe, presence patterns and loss, plus the hypothesis
heads. Selection within a run: the epoch with the lowest validation objective (averaged over both, camera only and
sonar only). **The 9.8 arms** (ARMS) train one seed each (SELECTION_SEED_9_INT); the arm with the lowest arm_score (mean
over box Brier, acoustic retention and head coverage, each relative to the original arm) is chosen, ties to the
original; its final seeds are TRUNK_SEEDS_9_INT.

This script generates no test data.
"""
import argparse
import importlib.metadata
import json
from pathlib import Path
import platform
import shutil
import sys
import time

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import experiments.stage_9_1_train as training_9_1
from experiments.stage_7_2 import clean_json, log, pick_device, sha, write_json
from experiments.stage_7_7a import DILATION
from experiments.stage_8_2_train import RECIPE_KEYS, STAGE_7_2_PROTOCOL_SHA256, frozen_stage_7_2_protocol
from experiments.stage_8_4_train import experience
from experiments.stage_9_2_train import ARRAY_KEYS, LOSS_SCALES, STAGE_9_1_TRAINING, digests_of, scales_of
from src.underwater_benchmark import array_sha256
from src.underwater_grammar import CANVAS
from src.underwater_shared_latent import (
    FIRST_COUNTS, LOSS_TERMS, RANDOM_DROPOUT, SELECTION_ENCODINGS, TRAINING_PATTERNS, box_masks, state_digest,
)
from src.underwater_sonar import DEFAULT_POSE, SonarConfig
from src.underwater_sonar_perception import coverage_map
from src.underwater_world_trunk import (
    HEAD_EPSILON, HEADS, RETENTION_ENCODING, WorldTrunk, arm_score, checkpoint_record, initial_trunk, train_trunk,
    validation_scores,
)

# ----------------------------------------------------------------------------- seeds of the campaign (fresh; scanned)

TRUNK_SEEDS_9_INT = (930611, 930612, 930613)    # the chosen trunk arm's three training seeds
SELECTION_SEED_9_INT = 930601                   # the one seed of every arm in the 9.8 selection sweep
DROPOUT_SEED_9_INT = 930650                     # presence draws during training
FAULT_SEED_9_INT = 930660                       # injected faults of the reliability training episodes
CALIBRATION_METAMER_SEED_9_INT = 930700         # draws of the validation metamers (validation shapes)
CALIBRATION_FAULT_SEED_9_INT = 930710           # injected faults of the validation episodes
SMOKE_SEEDS_9_INT = {"smoke_train": 939911, "smoke_validation": 939912, "unit_tests": 939915,
                     "unit_test_shapes": 939916, "smoke_metamers": 939917, "smoke_faults": 939918}

MANIFEST = ROOT / "research" / "stage_9" / "protected_sha256_before_stage_9_integrated.json"
RESULTS_DIR = ROOT / "results" / "stage_9_integrated"
OWN_FILES = ("research/stage_9/ROADMAP.md", "research/stage_9/PROGRESS.md",
             "research/stage_9/protected_sha256_before_stage_9_integrated", "research/stage_9_integrated/",
             "results/stage_9_integrated/", "experiments/stage_9_integrated", "tests/test_stage_9_integrated.py",
             "src/underwater_world_")


TRAINING_PROTOCOL_FILE = ROOT / "research" / "stage_9_integrated" / "training_protocol.json"
MODAL_SCRIPT = "experiments/stage_9_integrated_modal.py"
TRAINING_CODE = ("src/underwater_world_trunk.py", "experiments/stage_9_integrated_train.py", MODAL_SCRIPT)
MODAL_SOURCES = ("src/underwater_benchmark.py", "src/underwater_environment.py", "src/underwater_environment_v2.py",
                 "src/underwater_fusion.py", "src/underwater_grammar.py", "src/underwater_memory.py",
                 "src/underwater_models.py", "src/underwater_shared_latent.py", "src/underwater_world_trunk.py")
TRAIN_SOURCES = ("src/underwater_shared_latent.py", "src/underwater_models.py", "src/underwater_fusion.py",
                 "src/underwater_sonar.py", "src/underwater_sonar_perception.py", "src/underwater_sonar_imagination.py",
                 "src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
                 "src/underwater_grammar.py", "src/underwater_memory.py", "experiments/stage_7_2.py",
                 "experiments/stage_8_4_train.py", "experiments/stage_9_1_train.py", "experiments/stage_9_2_train.py")
POSE = DEFAULT_POSE
CONFIG = SonarConfig()
SHORT_EPOCHS = 15                # 9.2's schedule (the Stage 7.2 recipe)
ARMS = {
    "original": {"width": 32, "state": 8, "heads": HEADS, "epochs": SHORT_EPOCHS},
    "wide": {"width": 64, "state": 8, "heads": HEADS, "epochs": SHORT_EPOCHS},
    "hires": {"width": 32, "state": 16, "heads": HEADS, "epochs": SHORT_EPOCHS},
    "long": {"width": 32, "state": 8, "heads": HEADS, "epochs": 3 * SHORT_EPOCHS},
}
REFERENCE_ARM = "original"
SMOKE_EPISODES = (64, 16)
SMOKE_EPOCHS = 2
VALIDATION_TOLERANCE = 1e-4      # --verify: largest |MPS re-score - recorded score|
EXPERIENCE = "Stage 9.1's training episodes: the Stage 7.7C grammar library seen by the camera and the sonar"
COMPUTE = {"platform": "Modal", "gpu": "L4", "gpu_name": "NVIDIA L4", "cpu": 2, "memory_gib": 16, "python": "3.12",
           "numpy": "2.5.5", "torch": "2.15.0"}
BACKENDS = {"tf32_matmul": True, "tf32_cudnn": True, "cudnn_deterministic": False, "cudnn_benchmark": True}
# Estimated Modal price of one training call per hour: the L4 GPU ($0.80), 2 CPU cores (2 x $0.047) and 16 GiB of memory
# (16 x $0.008), from Modal's published rates. The campaign's training cap is BUDGET_USD.
COST_PER_HOUR = .80 + 2 * .047 + 16 * .008
BUDGET_USD = 3.00
DATA_VOLUME = {"volume": "open-sea-stage-9-2", "folder": "/arrays/full_v1", "written_by": "Stage 9.2 (read only here)"}


# ----------------------------------------------------------------------------- protected earlier files

def protected_files():
    """Every earlier file: all of Stages 7 to 9.2, documents and results included, except this campaign's own files
    and the two living Stage 9 documents."""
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


# ----------------------------------------------------------------------------- settings

def training_settings(smoke=False, scales=None):
    """The trunk's training protocol (frozen by --write-protocol before any arm trains)."""
    stage_7_2 = frozen_stage_7_2_protocol()
    settings = {
        "stage": "9.3-9.8 integrated", "version": 1, "smoke": smoke,
        "part": "training: the learned trunk (WorldTrunk: SharedLatentNet generalized, with K multiple-choice "
                "hypothesis heads) on Stage 9.1's training episodes; the 9.8 arms; training and validation episodes only",
        "experience": EXPERIENCE,
        "data": {"function": "experiments/stage_9_1_train.py datasets (imported unchanged), with its frozen settings",
                 "train_episodes": SMOKE_EPISODES[0] if smoke else 4096,
                 "validation_episodes": SMOKE_EPISODES[1] if smoke else 512,
                 "check": None if smoke else f"every array hashes to {STAGE_9_1_TRAINING}/dataset_sha256.json",
                 "arrays": list(ARRAY_KEYS), "modal_source": DATA_VOLUME},
        "network": {"architecture": "src/underwater_world_trunk.py WorldTrunk: SharedLatentNet's design (two "
                                    "PerceptionNet-design encoders, the mean over present sensors, one ConvGRU shared "
                                    "state, an occupancy decoder with fused skips, a skip-free sensor decoder) with "
                                    "a width and a state resolution, plus K hypothesis heads and head scores",
                    "heads": HEADS, "head_epsilon": HEAD_EPSILON,
                    "inputs": "FusionNet's packed public inputs (src/underwater_fusion.py pack_tensors, unchanged); "
                              "presence read from the inputs (all-false mask, zero coverage)"},
        "arms": ARMS, "reference_arm": REFERENCE_ARM,
        "presence": {"patterns": [list(p) for p in TRAINING_PATTERNS], "first_counts": list(FIRST_COUNTS),
                     "random_dropout": RANDOM_DROPOUT, "seed": DROPOUT_SEED_9_INT,
                     "draw": "one pattern per episode and epoch (training_presence), from SeedSequence([seed, network "
                             "seed, epoch]), in the order of the batch's sorted episode indices"},
        "loss": {"terms": list(LOSS_TERMS) + ["heads", "head_scores"], "scales": scales if smoke else LOSS_SCALES,
                 "rule": "9.2's shared loss (each term divided by its scale, equal weights) plus heads (relaxed "
                         "winner-take-all BCE per frame, winner weight 1 - head_epsilon, others head_epsilon / (K - 1), "
                         "divided by the occupancy scale) plus head scores (cross-entropy against the winner, divided "
                         "by log K); all weights fixed in advance",
                 "scales_from": "Stage 9.2's pinned LOSS_SCALES (the same training arrays)"},
        "training": {**{key: stage_7_2["training"][key] for key in RECIPE_KEYS if key not in ("loss", "epochs")},
                     "epochs": "per arm (arms)",
                     "selection_seed": SELECTION_SEED_9_INT, "final_seeds": list(TRUNK_SEEDS_9_INT),
                     "function": "src/underwater_world_trunk.py train_trunk",
                     "initial_weights": "torch.manual_seed(seed), then the model is built on the CPU; saved in the "
                                        "checkpoint"},
        "selection": {"epoch": "the epoch with the lowest validation objective, averaged over both, camera only and "
                               "sonar only; non-finite never wins, ties to the earliest epoch",
                      "encodings": list(SELECTION_ENCODINGS), "retention_encoding": RETENTION_ENCODING,
                      "arm": "the arm with the lowest arm_score at its selected epoch: the mean over (box Brier with "
                             "both sensors, acoustic retention = last-frame box Brier under sonar_first3, head coverage "
                             "= per frame the lowest box Brier over the heads, averaged over the selection encodings), "
                             "each divided by the reference arm's; ties go to the reference arm",
                      "box": f"Stage 7.7A pixel_categories != 0 at dilation {DILATION} on the true positions",
                      "dilation": DILATION, "canvas": CANVAS},
        "compute": {**COMPUTE, "approved": "by the user on 2026-12-07 (\"Approve, train on Modal\")",
                    "backends": BACKENDS, "cost_per_hour_usd": COST_PER_HOUR, "budget_usd": BUDGET_USD,
                    "budget_rule": "the final phase trains up to three seeds of the chosen arm, as many as fit under "
                                   "the budget after the sweep's recorded cost (at least one); variants are dropped, "
                                   "never added",
                    "reproducibility": "training is not claimed to be bit-reproducible (TF32 and cuDNN autotuning "
                                       "are on for speed); the verify re-scores the selected weights on the Mac and "
                                       "regenerates the initial weights, it does not retrain",
                    "code": "the staged inputs pin the SHA-256 of every src/*.py file and of the Modal script; every "
                            "Modal call refuses on any difference"},
        "recipe_copied_from": {"path": "research/stage_7_2/protocol.json", "sha256": STAGE_7_2_PROTOCOL_SHA256,
                               "keys": [key for key in RECIPE_KEYS if key not in ("loss", "epochs")]},
        "frozen_inputs_sha256": {f"{STAGE_9_1_TRAINING}/dataset_sha256.json":
                                 sha(ROOT / STAGE_9_1_TRAINING / "dataset_sha256.json")},
        "checkpoints": "<run>/training/checkpoints/trunk_{arm}_seed{seed}.pt",
        "test_data": "none generated by this script",
        "code_sha256": {name: sha(ROOT / name) for name in TRAINING_CODE if (ROOT / name).exists()},
    }
    if smoke:
        settings["data"].update(seeds=[SMOKE_SEEDS_9_INT["smoke_train"], SMOKE_SEEDS_9_INT["smoke_validation"]])
        settings["arms"] = {name: dict(arm, epochs=SMOKE_EPOCHS) for name, arm in ARMS.items()}
    return json.loads(json.dumps(settings))


def write_protocol():
    if TRAINING_PROTOCOL_FILE.exists():
        raise FileExistsError(f"{TRAINING_PROTOCOL_FILE} is frozen; it is never overwritten")
    TRAINING_PROTOCOL_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(TRAINING_PROTOCOL_FILE, training_settings())
    print(f"wrote {TRAINING_PROTOCOL_FILE}  sha256={sha(TRAINING_PROTOCOL_FILE)}")


def frozen_settings():
    if not TRAINING_PROTOCOL_FILE.exists():
        raise FileNotFoundError("freeze the training protocol first (--write-protocol)")
    settings = json.loads(TRAINING_PROTOCOL_FILE.read_text())
    if settings != training_settings():
        raise AssertionError("settings differ from the frozen training protocol")
    return settings


def datasets(smoke):
    """(train, validation, digests): 9.1's datasets; smoke runs take fresh smoke draws of the first shapes."""
    if smoke:
        settings = {"smoke": True, "data": {"seeds": [SMOKE_SEEDS_9_INT["smoke_train"],
                                                      SMOKE_SEEDS_9_INT["smoke_validation"]],
                                            "train_episodes": SMOKE_EPISODES[0],
                                            "validation_episodes": SMOKE_EPISODES[1]}}
        return training_9_1.datasets(settings)
    train, validation, digests = training_9_1.datasets(training_9_1.training_settings(False))
    if digests != json.loads((ROOT / STAGE_9_1_TRAINING / "dataset_sha256.json").read_text()):
        raise AssertionError("the training episodes differ from Stage 9.1's stored digests")
    return train, validation, digests


def code_pins():
    """SHA-256 of the files a Modal training call runs: the src modules it imports (MODAL_SOURCES, its import closure,
    unit-tested) and the Modal script."""
    return {**{name: sha(ROOT / name) for name in MODAL_SOURCES}, MODAL_SCRIPT: sha(ROOT / MODAL_SCRIPT)}


def jobs_of(settings, phase, chosen=None, seeds=None):
    """[(arm, seed)] of a phase: the sweep trains every arm with the selection seed; the final phase trains the chosen
    arm with the given final seeds."""
    if phase == "sweep":
        return [(arm, settings["training"]["selection_seed"]) for arm in settings["arms"]]
    if chosen not in settings["arms"]:
        raise ValueError(f"unknown arm {chosen}")
    return [(chosen, int(seed)) for seed in seeds]


# ----------------------------------------------------------------------------- Modal inputs

def stage_inputs(folder, phase, sweep_run=None):
    """inputs.json for Modal (settings, jobs, expected digests, initial-weight digests, code pins). Upload with:
    modal volume put open-sea-stage-9-integrated <folder> /inputs/<name>."""
    folder = Path(folder)
    if folder.exists():
        raise FileExistsError(f"{folder} exists; stage into a new folder")
    settings = frozen_settings()
    check_protected()
    if phase == "sweep":
        jobs = jobs_of(settings, "sweep")
        budget = None
    else:
        selection = json.loads((ROOT / sweep_run / "training" / "arm_selection.json").read_text())
        spent = selection["recorded_cost_usd"]
        per_seed = selection["estimated_cost_per_seed_usd"][selection["chosen"]]
        fits = int(np.floor((BUDGET_USD - spent) / per_seed))
        count = min(len(TRUNK_SEEDS_9_INT), fits)
        if count < 1:
            raise RuntimeError(f"no final seed fits the budget (spent {spent:.2f}, one seed {per_seed:.2f})")
        jobs = jobs_of(settings, "final", selection["chosen"], TRUNK_SEEDS_9_INT[:count])
        budget = {"spent_usd": spent, "per_seed_usd": per_seed, "seeds_that_fit": fits, "seeds": count,
                  "projected_total_usd": spent + count * per_seed}
    inputs = {"settings": settings, "phase": phase, "jobs": [list(j) for j in jobs], "budget": budget,
              "expected": json.loads((ROOT / STAGE_9_1_TRAINING / "dataset_sha256.json").read_text()),
              "coverage_sha256": array_sha256(coverage_map(POSE, CONFIG)),
              "initial_sha256": {f"{arm}_{seed}": state_digest(initial_trunk(seed, settings["arms"][arm]).state_dict())
                                 for arm, seed in jobs},
              "code_sha256": code_pins()}
    folder.mkdir(parents=True)
    (folder / "inputs.json").write_text(json.dumps(inputs, indent=1) + "\n")
    np.save(folder / "coverage.npy", coverage_map(POSE, CONFIG))
    print(f"staged {folder} ({phase}: {jobs}); upload with: modal volume put open-sea-stage-9-integrated {folder} "
          f"/inputs/<name>")


# ----------------------------------------------------------------------------- local smoke training

def check_output(output):
    output = output.resolve()
    try:
        if output.relative_to(RESULTS_DIR) == Path("."):
            raise ValueError
    except ValueError:
        raise ValueError("output must be a folder under results/stage_9_integrated") from None
    training_dir = output / "training"
    if training_dir.exists():
        raise FileExistsError("training folder exists; use a new run folder")
    return training_dir


def training_environment(device=None, remote=None):
    here = {"python": platform.python_version(), "platform": platform.platform(),
            "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch")},
            **({"device": str(device)} if device is not None else {})}
    trained = here if remote is None else {f"{r['arm']}_{r['seed']}": {**r["environment"], "backends": r["backends"]}
                                           for r in remote}
    return {"trained_on": "this machine" if remote is None else f"Modal ({COMPUTE['gpu_name']})", "training": trained,
            "collected_on": None if remote is None else here,
            "frozen_training_protocol_sha256": sha(TRAINING_PROTOCOL_FILE) if TRAINING_PROTOCOL_FILE.exists() else None,
            "source_sha256": {name: sha(ROOT / name) for name in TRAIN_SOURCES}}


def finish(training_dir, histories):
    write_json(training_dir / "training_history.json", histories)
    write_json(training_dir / "training_artifact_sha256.json",
               {str(p.relative_to(training_dir)): sha(p) for p in sorted(training_dir.rglob("*"))
                if p.is_file() and p.name not in ("training_artifact_sha256.json", "training.log", ".DS_Store")})


def train_local(output, arms=("original",)):
    """Smoke training on the Mac (smoke data, SMOKE_EPOCHS). The frozen protocol trains on Modal."""
    training_dir = check_output(output)
    device = pick_device()
    training_dir.mkdir(parents=True)
    log_path = training_dir / "training.log"
    started = time.time()
    train, validation, digests = datasets(True)
    settings = training_settings(True, scales_of(train))
    write_json(training_dir / "training_protocol_used.json", settings)
    write_json(training_dir / "training_environment.json", training_environment(device))
    write_json(training_dir / "dataset_sha256.json", digests)
    boxes = box_masks(validation["positions"], validation["masks"], CANVAS, DILATION)
    histories = {}
    for arm in arms:
        seed = settings["training"]["selection_seed"]
        model, history, best, initial = train_trunk(seed, train, validation, boxes, settings, settings["arms"][arm],
                                                    coverage_map(POSE, CONFIG), device,
                                                    log=lambda message: log(message, log_path))
        path = training_dir / "checkpoints" / f"trunk_{arm}_seed{seed}.pt"
        path.parent.mkdir(exist_ok=True)
        torch.save(checkpoint_record(seed, arm, settings["arms"][arm], best, history, initial, model, EXPERIENCE), path)
        histories[f"{arm}_s{seed}"] = {"selected_epoch": best["epoch"], "selected_validation": best["scores"],
                                       "history": history}
    finish(training_dir, histories)
    log(f"smoke training done ({time.time() - started:.0f} s)", log_path)


# ----------------------------------------------------------------------------- collection, selection, verify

def selection_problems(saved, epochs):
    history, problems = saved["history"], []
    values = [float(e["validation"]["objective_mean"]) if np.isfinite(e["validation"]["objective_mean"]) else np.inf
              for e in history]
    if [entry["epoch"] for entry in history] != list(range(1, epochs + 1)):
        problems.append("its history is not one entry per epoch")
    elif int(np.argmin(values)) + 1 != saved["selected_epoch"]:
        problems.append("its selected epoch is not the first epoch with the lowest validation objective")
    elif clean_json(history[saved["selected_epoch"] - 1]["validation"]) != clean_json(saved["selected_validation"]):
        problems.append("its selected validation scores are not those of its selected epoch")
    return problems


def check_remote_job(arm, seed, run_folder, inputs, pins):
    stem = f"trunk_{arm}_seed{seed}"
    report = json.loads((run_folder / f"{stem}.json").read_text())
    staged_initial = inputs["initial_sha256"][f"{arm}_{seed}"]
    problems = []
    if report["seed"] != seed or report["arm"] != arm or report["code_sha256"] != pins:
        problems.append("its call ran other code or another job than staged")
    if not report["data_identical"] or report["data_digests"] != inputs["expected"]:
        problems.append("it did not train on arrays with the expected digests")
    if report["initial_sha256"] != staged_initial:
        problems.append("it did not start from the staged initial weights")
    if report["backends"] != BACKENDS or report["environment"].get("gpu") != COMPUTE["gpu_name"]:
        problems.append("it did not train with the protocol's backends and GPU")
    if report["attempts"] != len((run_folder / f"{stem}.attempts").read_text().splitlines()):
        problems.append("its report and its attempts file disagree")
    path = run_folder / f"{stem}.pt"
    if sha(path) != report["checkpoint_sha256"]:
        problems.append("its checkpoint is not the file its report hashed")
    saved = torch.load(path, map_location="cpu", weights_only=False)
    if state_digest(saved["initial_state_dict"]) != staged_initial or saved["arm"] != arm:
        problems.append("its checkpoint's initial weights or arm are not the staged ones")
    if state_digest(saved["state_dict"]) != report["selected_sha256"]:
        problems.append("its checkpoint's weights are not the ones its report hashed")
    problems += selection_problems(saved, inputs["settings"]["arms"][arm]["epochs"])
    if problems:
        raise AssertionError(f"{arm} seed {seed}: " + "; ".join(problems))
    return report


def collect(output, modal_folder):
    """Assemble the training record of one phase from the Modal workspace <modal> (inputs/inputs.json and run/, the
    downloaded /runs/<run>/ folder). Every check runs before anything is written."""
    modal_folder = Path(modal_folder)
    training_dir = check_output(output)
    inputs = json.loads((modal_folder / "inputs" / "inputs.json").read_text())
    settings, pins = inputs["settings"], inputs["code_sha256"]
    if settings != frozen_settings():
        raise AssertionError("the staged settings differ from the frozen training protocol")
    check_protected()
    local = {name: sha(ROOT / name) if (ROOT / name).is_file() else None for name in pins}
    if local != pins:
        raise AssertionError(f"the local code differs from the staged code: "
                             f"{sorted(n for n in pins if local[n] != pins[n])}")
    folders = {path.parent for path in (modal_folder / "run").rglob("trunk_*.pt")}
    if len(folders) != 1:
        raise FileNotFoundError(f"expected one downloaded run folder under {modal_folder / 'run'}")
    run_folder = folders.pop()
    jobs = [tuple(j) for j in inputs["jobs"]]
    remote = [check_remote_job(arm, int(seed), run_folder, inputs, pins) for arm, seed in jobs]
    training_dir.mkdir(parents=True)
    write_json(training_dir / "training_protocol_used.json", settings)
    write_json(training_dir / "staged_inputs.json", {k: inputs[k] for k in ("phase", "jobs", "budget")})
    write_json(training_dir / "dataset_sha256.json", inputs["expected"])
    write_json(training_dir / "training_environment.json", training_environment(remote=remote))
    (training_dir / "modal").mkdir()
    write_json(training_dir / "modal" / "code_sha256.json", pins)
    lines, histories, costs = [], {}, {}
    for (arm, seed), report in zip(jobs, remote):
        stem = f"trunk_{arm}_seed{seed}"
        path = training_dir / "checkpoints" / f"{stem}.pt"
        path.parent.mkdir(exist_ok=True)
        shutil.copyfile(run_folder / f"{stem}.pt", path)
        for suffix in (".json", ".attempts"):
            shutil.copyfile(run_folder / f"{stem}{suffix}", training_dir / "modal" / f"{stem}{suffix}")
        lines.append((run_folder / f"{stem}.log").read_text())
        saved = torch.load(path, map_location="cpu", weights_only=False)
        histories[f"{arm}_s{seed}"] = {"selected_epoch": saved["selected_epoch"],
                                       "selected_validation": saved["selected_validation"],
                                       "history": saved["history"], "attempts": report["attempts"],
                                       "parameters": saved["parameters"]}
        costs[f"{arm}_s{seed}"] = {"seconds": report["seconds"], "billed_seconds": report["billed_seconds"],
                                   "estimated_cost_usd": report["billed_seconds"] / 3600 * COST_PER_HOUR}
    costs["total_estimated_cost_usd"] = sum(c["estimated_cost_usd"] for k, c in costs.items())
    write_json(training_dir / "compute_cost.json", costs)
    (training_dir / "training.log").write_text("".join(lines))
    finish(training_dir, histories)
    print(f"collected {training_dir}; estimated cost ${costs['total_estimated_cost_usd']:.2f}")


def select_arm(run):
    """The 9.8 arm selection from a collected sweep: arm_score per arm (validation only), the chosen arm, and the
    recorded cost with the estimated cost of one more seed of each arm. Written to <run>/training/arm_selection.json."""
    training_dir = (ROOT / run).resolve() / "training"
    histories = json.loads((training_dir / "training_history.json").read_text())
    costs = json.loads((training_dir / "compute_cost.json").read_text())
    settings = frozen_settings()
    seed = settings["training"]["selection_seed"]
    measures = {arm: histories[f"{arm}_s{seed}"]["selected_validation"]["arm_measures"] for arm in settings["arms"]}
    reference = measures[settings["reference_arm"]]
    scores = {arm: arm_score(m, reference) for arm, m in measures.items()}
    best = min(scores.values())
    chosen = settings["reference_arm"] if scores[settings["reference_arm"]] == best else \
        min((a for a in scores if scores[a] == best), key=list(settings["arms"]).index)
    out = {"rule": settings["selection"]["arm"], "measures": measures, "arm_score": scores, "chosen": chosen,
           "parameters": {arm: histories[f"{arm}_s{seed}"]["parameters"] for arm in settings["arms"]},
           "recorded_cost_usd": costs["total_estimated_cost_usd"],
           "estimated_cost_per_seed_usd": {arm: costs[f"{arm}_s{seed}"]["estimated_cost_usd"]
                                           for arm in settings["arms"]}}
    path = training_dir / "arm_selection.json"
    if path.exists():
        raise FileExistsError(f"{path} exists; the selection is made once")
    write_json(path, out)
    print(json.dumps(out, indent=1))
    return out


def verify_training(output, device=None):
    """Hashes, unchanged training code, exact data regeneration, the initial weights, the selection replayed from each
    checkpoint's history, and a re-score of the selected weights on the Mac within VALIDATION_TOLERANCE."""
    training_dir = Path(output).resolve() / "training"
    settings = json.loads((training_dir / "training_protocol_used.json").read_text())
    manifest = json.loads((training_dir / "training_artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(training_dir / name) != digest:
            raise AssertionError(f"training artifact changed: {name}")
    environment = json.loads((training_dir / "training_environment.json").read_text())
    changed = [name for name, digest in environment["source_sha256"].items() if sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"training sources changed since training: {changed}")
    if not settings["smoke"] and settings != frozen_settings():
        raise AssertionError("the frozen training protocol differs from the one used")
    train, validation, digests = datasets(settings["smoke"])
    del train
    if digests != json.loads((training_dir / "dataset_sha256.json").read_text()):
        raise AssertionError("training or validation data do not regenerate exactly")
    histories = json.loads((training_dir / "training_history.json").read_text())
    boxes = box_masks(validation["positions"], validation["masks"], CANVAS, DILATION)
    device = device or pick_device()
    coverage = torch.from_numpy(coverage_map(POSE, CONFIG)).to(device)
    differences = []
    for path in sorted((training_dir / "checkpoints").glob("trunk_*.pt")):
        saved = torch.load(path, map_location="cpu", weights_only=False)
        arm, seed = saved["arm"], saved["seed"]
        problems = selection_problems(saved, settings["arms"][arm]["epochs"])
        entry = histories[f"{arm}_s{seed}"]
        if entry["history"] != clean_json(saved["history"]):
            problems.append("training_history.json disagrees with the checkpoint")
        regenerated = initial_trunk(seed, settings["arms"][arm]).state_dict()
        if state_digest(regenerated) != state_digest(saved["initial_state_dict"]):
            problems.append("the initial weights do not regenerate on the CPU")
        if problems:
            raise AssertionError(f"{arm} seed {seed}: " + "; ".join(problems))
        model = WorldTrunk(**saved["network"])
        model.load_state_dict(saved["state_dict"])
        scores = validation_scores(model.to(device), validation, boxes, coverage, settings["loss"]["scales"], device)
        recorded = saved["selected_validation"]
        for encoding in list(SELECTION_ENCODINGS) + [RETENTION_ENCODING]:
            for key, value in recorded[encoding].items():
                differences.append(abs(scores[encoding][key] - value))
        differences.append(abs(scores["objective_mean"] - recorded["objective_mean"]))
    largest = max(differences)
    if not largest <= VALIDATION_TOLERANCE:
        raise AssertionError(f"the validation scores do not replay: difference {largest}")
    result = {"training_artifacts_verified": len(manifest), "data_regenerated": True, "initial_weights_regenerated": True,
              "selection_replayed": True, "validation_replay_max_difference": largest,
              "validation_tolerance": VALIDATION_TOLERANCE, "replay_device": str(device),
              "protected": check_protected()}
    print(json.dumps(result, indent=1))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--snapshot-protected", action="store_true")
    mode.add_argument("--check-protected", action="store_true")
    mode.add_argument("--write-protocol", action="store_true")
    mode.add_argument("--output", type=Path)
    mode.add_argument("--stage-inputs", type=Path)
    mode.add_argument("--collect", type=Path)
    mode.add_argument("--select", type=str)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--phase", choices=("sweep", "final"))
    parser.add_argument("--sweep", type=str, help="the collected sweep run (for --phase final)")
    parser.add_argument("--modal", type=Path, help="the Modal workspace folder (for --collect)")
    parser.add_argument("--arms", nargs="*", default=["original"], help="arms of a local smoke run")
    args = parser.parse_args()
    if args.snapshot_protected:
        snapshot_protected()
    elif args.check_protected:
        print(check_protected())
    elif args.write_protocol:
        write_protocol()
    elif args.stage_inputs:
        stage_inputs(args.stage_inputs, args.phase, args.sweep)
    elif args.collect:
        collect(args.collect, args.modal)
    elif args.select:
        select_arm(args.select)
    elif args.verify:
        verify_training(args.verify)
    else:
        if not args.smoke:
            raise RuntimeError("the frozen protocol trains on Modal; local training is for smoke runs only")
        train_local(args.output, tuple(args.arms))


if __name__ == "__main__":
    main()
