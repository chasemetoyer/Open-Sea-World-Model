"""Stage 7.4/7.6-v2, part 1: retrain the Stage 7.4 forecasters and trajectory CVAE on v2-rendered data.

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_4_7_6_v2_train.py --write-protocol
  .venv/bin/python experiments/stage_7_4_7_6_v2_train.py --output results/stage_7_4_7_6_v2/<run> [--resume]
  .venv/bin/python experiments/stage_7_4_7_6_v2_train.py --smoke --output results/stage_7_4_7_6_v2/<smoke run>
  .venv/bin/python experiments/stage_7_4_7_6_v2_train.py --verify results/stage_7_4_7_6_v2/<run>

Why retrain: the frozen Stage 7.4 models learned from Stage 7.1 images, in which a
hidden object's light leaks into visible pixels, increasingly so at high turbidity.
On Stage 7.1-v2 images (occluder composited before the optics) they meet a
train/test mismatch that is zero in clean water (v2 is bit-identical to 7.1 there)
and grows with turbidity, which biases their high-minus-clean contrast. Stage 7.1-v2
showed this bias is large for the Stage 7.2 perception networks (about 30-fold).

Everything except the renderer is Stage 7.4's: the same scene draws (training seed
720100, validation seed 720200), optics distribution, architectures, losses, recipe,
model seeds and checkpoint-selection rules. The blocks are copied from the frozen
Stage 7.4 protocol and the training function `train_model` is imported unchanged
from experiments/stage_7_4.py. This script never generates test data. The Stage 7.2
perception networks are not retrained here: Stage 7.1-v2 already retrained them on
v2 images, and part 2 reuses those checkpoints read-only.
Checkpoints go to <run>/training/checkpoints/.
"""
import argparse
import importlib.metadata
import json
from pathlib import Path
import platform
import sys

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import log, pick_device, sha, write_json
from experiments.stage_7_4 import build_model, forecaster_terms, future_batch, train_model, trajectory_cvae_terms
from src.underwater_benchmark import array_sha256
from src.underwater_benchmark_v2 import familiar_dataset_v2
from src.underwater_environment_v2 import environment_description
from src.underwater_models import parameter_count

TRAINING_PROTOCOL_FILE = ROOT / "research" / "stage_7_4_7_6_v2" / "training_protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_7_4_7_6_v2"
STAGE_7_4_PROTOCOL = ROOT / "research" / "stage_7_4" / "protocol.json"
STAGE_7_4_PROTOCOL_SHA256 = "d54d8a13d58bfbe912ed04dbb4d0a423c58291f7460aac4fd0065f7572fdcbb1"
COPIED_BLOCKS = ("train_seed", "validation_seed", "train_episodes", "validation_episodes", "frame_only_forecaster",
                 "temporal_forecaster", "forecaster_outputs", "forecaster_loss", "forecaster_selection",
                 "trajectory_cvae", "training")
MODEL_KINDS = ("frame_only_forecaster", "temporal_forecaster", "trajectory_cvae")
# Dedicated smoke seeds of this study (never real data; see src/underwater_retest_v2.py for the full list).
SMOKE_TRAIN_SEED, SMOKE_VALIDATION_SEED = 799783, 799784
# Validation-selection replay tolerances used by --verify. The forecasters' selection score is
# deterministic; the trajectory CVAE's validation ELBO draws posterior noise (torch.manual_seed(0)),
# so it is replayed with a looser, stated tolerance.
REPLAY_TOLERANCE = {"frame_only_forecaster": 1e-5, "temporal_forecaster": 1e-5, "trajectory_cvae": 1e-4}
TRAIN_SOURCES = ("src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
                 "src/underwater_benchmark_v2.py", "src/underwater_models.py", "src/underwater_generative.py",
                 "src/underwater_forecast.py", "experiments/stage_7_2.py", "experiments/stage_7_3.py",
                 "experiments/stage_7_4.py", "experiments/stage_7_4_7_6_v2_train.py")


def frozen_stage_7_4_protocol():
    if sha(STAGE_7_4_PROTOCOL) != STAGE_7_4_PROTOCOL_SHA256:
        raise AssertionError("the frozen Stage 7.4 protocol changed")
    return json.loads(STAGE_7_4_PROTOCOL.read_text())


def training_settings(smoke=False):
    stage_7_4 = frozen_stage_7_4_protocol()
    settings = {
        "stage": "7.4/7.6-v2", "part": "training: Stage 7.4 forecasters and trajectory CVAE retrained on v2-rendered data",
        "version": 1, "smoke": smoke,
        "environment": environment_description(),
        "data": "Stage 7.2 familiar training/validation scene draws and random optics (src/underwater_benchmark.py: "
                "draw_scene, build_episode, training_optics), rendered with render_sensor_v2 "
                "(src/underwater_benchmark_v2.py: familiar_dataset_v2); occupancy and masks identical to Stage 7.4's",
        "copied_from_stage_7_4_protocol": {"path": "research/stage_7_4/protocol.json", "sha256": STAGE_7_4_PROTOCOL_SHA256,
                                           "blocks": list(COPIED_BLOCKS)},
        **{key: stage_7_4[key] for key in COPIED_BLOCKS},
        "model_kinds": list(MODEL_KINDS),
        "training_function": "experiments/stage_7_4.py: train_model (imported unchanged; AdamW + cosine loop of "
                             "experiments/stage_7_3.py train_loop)",
        "checkpoints": "<run>/training/checkpoints/{kind}_seed{seed}.pt",
        "not_retrained": {"stage_7_2_perception": "reused from Stage 7.1-v2 (already retrained on v2 images)",
                          "stage_7_3_generators": "not part of this re-test (see the evaluation protocol)"},
        "test_data": "none generated by this script",
    }
    if smoke:  # dedicated smoke seeds, never real data
        settings.update(train_seed=SMOKE_TRAIN_SEED, validation_seed=SMOKE_VALIDATION_SEED,
                        train_episodes=64, validation_episodes=16)
        settings["training"] = dict(settings["training"], epochs=1)
        for kind in MODEL_KINDS:
            settings[kind] = dict(settings[kind], seeds=settings[kind]["seeds"][:1])
    return json.loads(json.dumps(settings))


def write_protocol():
    if TRAINING_PROTOCOL_FILE.exists():
        raise FileExistsError(f"{TRAINING_PROTOCOL_FILE} is frozen; it is never overwritten")
    TRAINING_PROTOCOL_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(TRAINING_PROTOCOL_FILE, training_settings())
    print(f"wrote {TRAINING_PROTOCOL_FILE}  sha256={sha(TRAINING_PROTOCOL_FILE)}")


def checkpoint_paths(training_dir, settings):
    return {f"{kind}_s{seed}": training_dir / "checkpoints" / f"{kind}_seed{seed}.pt"
            for kind in MODEL_KINDS for seed in settings[kind]["seeds"]}


def datasets(settings):
    train = familiar_dataset_v2(settings["train_seed"], settings["train_episodes"])
    validation = familiar_dataset_v2(settings["validation_seed"], settings["validation_episodes"])
    hashes = {name: array_sha256(data["frames"], data["masks"], data["occupancy"])
              for name, data in (("train", train), ("validation", validation))}
    return train, validation, hashes


def check_or_write(path, value, resume):
    """Write a JSON record; on resume it must equal the record of the interrupted run."""
    if resume and path.exists() and json.loads(path.read_text()) != json.loads(json.dumps(value)):
        raise AssertionError(f"{path.name} differs from the interrupted run")
    write_json(path, value)


def load_checkpoint(path, settings, device):
    saved = torch.load(path, map_location="cpu", weights_only=False)
    model = build_model(saved["kind"], settings)
    model.load_state_dict(saved["state_dict"])
    return model.to(device).eval(), saved


def selection_score(model, kind, validation, device):
    """The validation selection score exactly as train_model's validate_fn computes it (experiments/stage_7_4.py)."""
    model.eval()
    count = len(validation["frames"])
    with torch.no_grad():
        if kind == "trajectory_cvae":
            torch.manual_seed(0)
            total = 0.
            for start in range(0, count, 32):
                index = np.arange(start, min(start + 32, count))
                total += float(trajectory_cvae_terms(model, future_batch(validation, index, device), 1.)) * len(index)
            return total / count
        totals = np.zeros(2)
        for start in range(0, count, 32):
            index = np.arange(start, min(start + 32, count))
            _, brier, rgb = forecaster_terms(model, future_batch(validation, index, device))
            totals += np.array([float(brier), float(rgb)]) * len(index)
        return float(totals[0] / count)


def train(output, smoke, resume):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_4_7_6_v2") from None
    training_dir = output / "training"
    if training_dir.exists() and not resume:
        raise FileExistsError("training folder exists; use a new run folder (or --resume)")
    settings = training_settings(smoke)
    if not smoke:
        if not TRAINING_PROTOCOL_FILE.exists():
            raise FileNotFoundError("freeze the training protocol first (--write-protocol)")
        if json.loads(TRAINING_PROTOCOL_FILE.read_text()) != settings:
            raise AssertionError("settings differ from the frozen training protocol")
    training_dir.mkdir(parents=True, exist_ok=resume)
    log_path = training_dir / "training.log"
    device = pick_device()
    check_or_write(training_dir / "training_protocol_used.json", settings, resume)
    check_or_write(training_dir / "training_environment.json", {
        "python": platform.python_version(),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_training_protocol_sha256": None if smoke else sha(TRAINING_PROTOCOL_FILE),
        "source_sha256": {name: sha(ROOT / name) for name in TRAIN_SOURCES}}, resume)
    log(f"Stage 7.4/7.6-v2 training -> {training_dir} (smoke={smoke}, device={device})", log_path)
    train_data, validation_data, hashes = datasets(settings)
    check_or_write(training_dir / "dataset_sha256.json", hashes, resume)
    log(f"generated {settings['train_episodes']} training and {settings['validation_episodes']} validation v2 episodes", log_path)
    data = {"train": train_data, "validation": validation_data}
    histories = {}
    for name, path in checkpoint_paths(training_dir, settings).items():
        kind, seed = name.rsplit("_s", 1)
        if resume and path.exists():
            saved = torch.load(path, map_location="cpu", weights_only=False)
            log(f"kept {path.name} from the interrupted run (selected epoch {saved['selected_epoch']})", log_path)
        else:
            model, history, best = train_model(kind, int(seed), data, settings, device, log_path)
            saved = {"state_dict": best["state"], "kind": kind, "seed": int(seed), "renderer": "v2",
                     "selected_epoch": best["epoch"], "selected_validation_score": best["selection"],
                     "history": history, "parameters": parameter_count(model)}
            path.parent.mkdir(exist_ok=True)
            torch.save(saved, path)
        histories[name] = {"selected_epoch": saved["selected_epoch"], "history": saved["history"],
                           "selected_validation_score": saved["selected_validation_score"]}
    write_json(training_dir / "training_history.json", histories)
    write_json(training_dir / "training_artifact_sha256.json",
               {str(p.relative_to(training_dir)): sha(p) for p in sorted(training_dir.rglob("*"))
                if p.is_file() and p.name not in ("training_artifact_sha256.json", "training.log")})
    log("training done", log_path)


def verify_training(output, device=None):
    """Hashes, unchanged training code, exact data regeneration, validation-selection replay."""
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
    _, validation_data, hashes = datasets(settings)
    if hashes != json.loads((training_dir / "dataset_sha256.json").read_text()):
        raise AssertionError("v2 training/validation data do not regenerate exactly")
    device = device or pick_device()
    differences = {}
    for name, path in checkpoint_paths(training_dir, settings).items():
        if str(path.relative_to(training_dir)) not in manifest:
            raise AssertionError(f"missing checkpoint {path.name}")
        model, saved = load_checkpoint(path, settings, device)
        score = selection_score(model, saved["kind"], validation_data, device)
        differences[name] = abs(score - saved["selected_validation_score"])
        if differences[name] > REPLAY_TOLERANCE[saved["kind"]]:
            raise AssertionError(f"validation selection of {name} does not replay: difference {differences[name]}")
    result = {"training_artifacts_verified": len(manifest), "data_regenerated": True, "training_code_unchanged": True,
              "validation_replay_difference": differences, "replay_tolerance": REPLAY_TOLERANCE}
    print(json.dumps(result, indent=1))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write-protocol", action="store_true")
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.write_protocol:
        write_protocol()
    elif args.verify:
        verify_training(args.verify)
    else:
        train(args.output, args.smoke, args.resume)


if __name__ == "__main__":
    main()
