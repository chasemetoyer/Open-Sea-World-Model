"""Stage 7.7C, part 1: train the "broad" perception networks on grammar shapes (the same experience as the library).

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_7c_train.py --write-protocol
  .venv/bin/python experiments/stage_7_7c_train.py --output results/stage_7_7c/<run> [--resume]
  .venv/bin/python experiments/stage_7_7c_train.py --smoke --output results/stage_7_7c/<smoke run>
  .venv/bin/python experiments/stage_7_7c_train.py --verify results/stage_7_7c/<run>

Stage 7.7C compares explicit Bayesian inference over a library of composed shapes with a network trained on the
same experience. The library is LIBRARY_SIZE grammar shapes (src/underwater_grammar.py, seed
LIBRARY_SEED_7_7C). The broad network is the Stage 7.2 temporal PerceptionNet with the Stage 7.2 recipe (blocks
copied from the frozen Stage 7.2 protocol; training function imported unchanged), trained on v2 episodes whose
nuisance draws are exactly the Stage 7.2 familiar training draws (TRAIN_SEED) with episode i showing library shape
i, so the broad and familiar training sets differ only in their shapes. Validation (checkpoint selection) uses the
Stage 7.2 validation draws (VALIDATION_SEED) with held-out grammar shapes (seed VALIDATION_SHAPES_SEED_7_7C, never
identical to a library shape). This script never generates test data.
"""
import argparse
import importlib.metadata
import json
from pathlib import Path
import platform
import sys

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import log, pick_device, sha, train_network, validation_scores, write_json
from src.underwater_benchmark import TRAIN_SEED, VALIDATION_SEED, array_sha256
from src.underwater_grammar import (
    ANGLES, CANVAS, MAJOR, MAX_PARTS, MIN_AREA, MINOR_MIN, PART_KINDS, grammar_dataset_v2, grammar_shapes,
)
from src.underwater_environment_v2 import environment_description
from src.underwater_models import PerceptionNet, parameter_count

TRAINING_PROTOCOL_FILE = ROOT / "research" / "stage_7_7c" / "training_protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_7_7c"
STAGE_7_2_PROTOCOL = ROOT / "research" / "stage_7_2" / "protocol.json"
STAGE_7_2_PROTOCOL_SHA256 = "76d74ceda2823683b534a5ef082769b56020c75659253661c08f6d5b56297247"
COPIED_BLOCKS = ("network", "training", "resolution", "steps", "train_episodes", "validation_episodes")
# Seeds of this study's experience; none occurs in any earlier file (tests/test_stage_7_7c.py scans for them).
LIBRARY_SEED_7_7C = 779100
VALIDATION_SHAPES_SEED_7_7C = 779200
NETWORK_SEEDS_7_7C = (779611, 779612, 779613)
SMOKE_TRAINING_SEED_7_7C = 799815
LIBRARY_SIZE = 4096
VALIDATION_SHAPES = 512
TRAIN_SOURCES = ("src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
                 "src/underwater_benchmark_v2.py", "src/underwater_models.py", "src/underwater_grammar.py",
                 "experiments/stage_7_2.py", "experiments/stage_7_7c_train.py")


def broad_library():
    """The library: LIBRARY_SIZE grammar shapes [N, CANVAS, CANVAS] and their part counts."""
    return grammar_shapes(LIBRARY_SEED_7_7C, LIBRARY_SIZE)


def validation_shapes(library=None):
    """Held-out grammar shapes for validation, never byte-identical to a library shape."""
    library = broad_library()[0] if library is None else library
    return grammar_shapes(VALIDATION_SHAPES_SEED_7_7C, VALIDATION_SHAPES, exclude={s.tobytes() for s in library})


def frozen_stage_7_2_protocol():
    if sha(STAGE_7_2_PROTOCOL) != STAGE_7_2_PROTOCOL_SHA256:
        raise AssertionError("the frozen Stage 7.2 protocol changed")
    return json.loads(STAGE_7_2_PROTOCOL.read_text())


def training_settings(smoke=False):
    stage_7_2 = frozen_stage_7_2_protocol()
    library, parts = broad_library()
    held_out, held_out_parts = validation_shapes(library)
    settings = {
        "stage": "7.7C", "part": "training: broad perception networks on grammar shapes", "version": 1, "smoke": smoke,
        "environment": environment_description(),
        "train_seed": TRAIN_SEED, "validation_seed": VALIDATION_SEED,
        "grammar": {"module": "src/underwater_grammar.py", "canvas": CANVAS, "part_kinds": list(PART_KINDS),
                    "major_extent": list(MAJOR), "minor_extent": f"U[{MINOR_MIN}, major]", "angles_deg": list(ANGLES),
                    "parts": f"uniform 1-{MAX_PARTS}", "min_area": MIN_AREA,
                    "attachment": "each later part centred on a random boundary pixel of the union so far",
                    "rejection": "tight bounding box larger than the canvas, or area below min_area"},
        "library": {"seed": LIBRARY_SEED_7_7C, "size": LIBRARY_SIZE, "sha256": array_sha256(library),
                    "part_counts": [int((parts == k).sum()) for k in (1, 2, 3)]},
        "validation_shapes": {"seed": VALIDATION_SHAPES_SEED_7_7C, "size": VALIDATION_SHAPES,
                              "sha256": array_sha256(held_out), "never_identical_to_a_library_shape": True,
                              "part_counts": [int((held_out_parts == k).sum()) for k in (1, 2, 3)]},
        "data": "v2 episodes (src/underwater_grammar.py grammar_dataset_v2): the Stage 7.2 familiar scene draws and "
                "random optics (draw_scene(seed, i), training_optics(seed, i)) with template = shape i; training: "
                "TRAIN_SEED draws with library shape i; validation: VALIDATION_SEED draws with held-out shape i",
        "copied_from_stage_7_2_protocol": {"path": "research/stage_7_2/protocol.json", "sha256": STAGE_7_2_PROTOCOL_SHA256,
                                           "blocks": list(COPIED_BLOCKS)},
        **{key: stage_7_2[key] for key in COPIED_BLOCKS},
        "network_kinds": ["temporal"],
        "training_function": "experiments/stage_7_2.py: train_network (imported unchanged)",
        "checkpoints": "<run>/training/checkpoints/temporal_seed{seed}.pt",
        "test_data": "none generated by this script",
    }
    settings["training"] = dict(settings["training"], seeds=list(NETWORK_SEEDS_7_7C))
    if smoke:  # fewer episodes, one epoch, a dedicated network seed
        settings.update(train_episodes=64, validation_episodes=16)
        settings["training"] = dict(settings["training"], seeds=[SMOKE_TRAINING_SEED_7_7C], epochs=1)
    return json.loads(json.dumps(settings))


def write_protocol():
    if TRAINING_PROTOCOL_FILE.exists():
        raise FileExistsError(f"{TRAINING_PROTOCOL_FILE} is frozen; it is never overwritten")
    TRAINING_PROTOCOL_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(TRAINING_PROTOCOL_FILE, training_settings())
    print(f"wrote {TRAINING_PROTOCOL_FILE}  sha256={sha(TRAINING_PROTOCOL_FILE)}")


def checkpoint_paths(training_dir, settings):
    return {f"temporal_s{seed}": training_dir / "checkpoints" / f"temporal_seed{seed}.pt"
            for seed in settings["training"]["seeds"]}


def datasets(settings):
    library = broad_library()[0]
    held_out = validation_shapes(library)[0]
    train = grammar_dataset_v2(settings["train_seed"], library[:settings["train_episodes"]])
    validation = grammar_dataset_v2(settings["validation_seed"], held_out[:settings["validation_episodes"]])
    hashes = {name: array_sha256(data["frames"], data["masks"], data["occupancy"])
              for name, data in (("train", train), ("validation", validation))}
    return train, validation, hashes


def check_or_write(path, value, resume):
    """Write a JSON record; on resume it must equal the record of the interrupted run."""
    if resume and path.exists() and json.loads(path.read_text()) != json.loads(json.dumps(value)):
        raise AssertionError(f"{path.name} differs from the interrupted run")
    write_json(path, value)


def train(output, smoke, resume):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_7c") from None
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
    log(f"Stage 7.7C training -> {training_dir} (smoke={smoke}, device={device})", log_path)
    train_data, validation_data, hashes = datasets(settings)
    check_or_write(training_dir / "dataset_sha256.json", hashes, resume)
    log(f"generated {settings['train_episodes']} training and {settings['validation_episodes']} validation v2 episodes", log_path)
    histories = {}
    for name, path in checkpoint_paths(training_dir, settings).items():
        seed = int(name.rsplit("_s", 1)[1])
        if resume and path.exists():
            saved = torch.load(path, map_location="cpu", weights_only=False)
            log(f"kept {path.name} from the interrupted run (selected epoch {saved['selected_epoch']})", log_path)
        else:
            model, history, best = train_network("temporal", seed, train_data, validation_data, settings, device, log_path)
            saved = {"state_dict": best["state"], "kind": "temporal", "seed": seed, "renderer": "v2", "data": "grammar",
                     "selected_epoch": best["epoch"], "selected_validation_unseen_brier": best["unseen_brier"],
                     "history": history, "parameters": parameter_count(model)}
            path.parent.mkdir(exist_ok=True)
            torch.save(saved, path)
        histories[name] = {"selected_epoch": saved["selected_epoch"], "history": saved["history"],
                           "selected_validation_unseen_brier": saved["selected_validation_unseen_brier"]}
    write_json(training_dir / "training_history.json", histories)
    write_json(training_dir / "training_artifact_sha256.json",
               {str(p.relative_to(training_dir)): sha(p) for p in sorted(training_dir.rglob("*"))
                if p.is_file() and p.name not in ("training_artifact_sha256.json", "training.log")})
    log("training done", log_path)


def verify_training(output, device=None):
    """Hashes, unchanged training code, exact data regeneration, validation selection replay."""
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
        raise AssertionError("training/validation data do not regenerate exactly")
    device = device or pick_device()
    largest = 0.
    for name, path in checkpoint_paths(training_dir, settings).items():
        if str(path.relative_to(training_dir)) not in manifest:
            raise AssertionError(f"missing checkpoint {path.name}")
        saved = torch.load(path, map_location="cpu", weights_only=False)
        model = PerceptionNet(temporal=True)
        model.load_state_dict(saved["state_dict"])
        score = validation_scores(model.to(device), validation_data, device)["unseen_brier"]
        largest = max(largest, abs(score - saved["selected_validation_unseen_brier"]))
    if largest > 1e-5:
        raise AssertionError(f"validation selection does not replay: difference {largest}")
    result = {"training_artifacts_verified": len(manifest), "data_regenerated": True,
              "training_code_unchanged": True, "validation_replay_max_difference": largest}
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
