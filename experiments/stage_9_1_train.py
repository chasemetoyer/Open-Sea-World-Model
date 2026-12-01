"""Stage 9.1, part 1: train FusionNet, the early fusion of camera and sonar, on the Stage 7.7C/8.4 broad grammar
experience. Also the protected-file snapshot of Stage 9.1.

Usage, from the repository root:
  .venv/bin/python experiments/stage_9_1_train.py --snapshot-protected
  .venv/bin/python experiments/stage_9_1_train.py --write-protocol
  .venv/bin/python experiments/stage_9_1_train.py --output results/stage_9_1/<run> [--resume]
  .venv/bin/python experiments/stage_9_1_train.py --smoke --output results/stage_9_1/<smoke run>
  .venv/bin/python experiments/stage_9_1_train.py --verify results/stage_9_1/<run>

**Data.** Every episode is seen by both sensors.
- **Sonar:** exactly the Stage 8.4 broad sonar experience. That is src/underwater_sonar_imagination.py
  render_grammar_episode, unchanged, on the draws of TRAIN_SEED_8_2 with library shape i. The validation set is the
  draws of VALIDATION_SEED_8_2 with validation shape i. The sonar arrays must hash to Stage 8.4's stored digests.
- **Camera:** the same latent episodes rendered by render_sensor_v2 with the Stage 7.2 training optics
  (training_optics(seed, i)), as Stage 7.7C rendered its experience. Only the draws differ from 7.7C, which used the
  Stage 7.2 seeds.

**Training.**
- **Network:** FusionNet (src/underwater_fusion.py), the PerceptionNet design with an 8-channel first layer.
- **Recipe:** the Stage 7.2 recipe (blocks copied from its frozen protocol).
- **Missing-sensor encoding:** one pattern drawn per episode and epoch (training_presence), from
  SeedSequence([DROPOUT_SEED_9_1, network seed, epoch]).
- **Selection:** the epoch with the lowest mean of three validation box Briers (both sensors, camera only, sonar only).
  The box is the Stage 7.7A dilated object box of the true positions.

This script generates no test data.
"""
import argparse
import copy
from dataclasses import asdict
import importlib.metadata
import json
from multiprocessing import get_context
from pathlib import Path
import platform
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import log, pick_device, sha, write_json
from experiments.stage_7_7a import DILATION
from experiments.stage_7_7c_train import LIBRARY_SIZE, VALIDATION_SHAPES
from experiments.stage_8_2_train import RECIPE_KEYS, STAGE_7_2_PROTOCOL_SHA256, dataset_hashes, frozen_stage_7_2_protocol
from experiments.stage_8_4_train import experience, stage_7_7c_record
from src.underwater_benchmark import STEPS, array_sha256, training_optics
from src.underwater_environment_v2 import environment_description as optical_description, render_sensor_v2
from src.underwater_fusion import (
    CHANNELS, RANDOM_DROPOUT, REVEAL_COUNTS, TRAINING_PATTERNS, FusionNet, pack_tensors, presence, training_presence,
)
from src.underwater_grammar import CANVAS
from src.underwater_memory import pixel_categories
from src.underwater_models import parameter_count
from src.underwater_sonar import DEFAULT_POSE, SonarConfig, environment_description as acoustic_description
from src.underwater_sonar_imagination import grammar_episode, render_grammar_episode
from src.underwater_sonar_perception import TRAIN_SEED_8_2, VALIDATION_SEED_8_2, coverage_map

# ----------------------------------------------------------------------------- seeds of Stage 9.1 training (fresh; scanned)

FUSION_SEEDS_9_1 = (910611, 910612, 910613)
DROPOUT_SEED_9_1 = 910650
SMOKE_TRAINING_SEEDS_9_1 = {"smoke_train": 919911, "smoke_validation": 919912}

TRAINING_PROTOCOL_FILE = ROOT / "research" / "stage_9_1" / "training_protocol.json"
MANIFEST = ROOT / "research" / "stage_9" / "protected_sha256_before_stage_9_1.json"
RESULTS_DIR = ROOT / "results" / "stage_9_1"
STAGE_8_4_TRAINING = "results/stage_8_4/20261130_imagination_v1/training"
STAGE_7_7C_TRAINING_PROTOCOL = "research/stage_7_7c/training_protocol.json"
OWN_FILES = ("research/stage_9/", "research/stage_9_1/", "results/stage_9_1/", "experiments/stage_9_1",
             "tests/test_stage_9_1.py", "src/underwater_fusion.py", "src/underwater_fusion_kit.py")
TRAIN_SOURCES = ("src/underwater_sonar.py", "src/underwater_sonar_perception.py", "src/underwater_sonar_imagination.py",
                 "src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
                 "src/underwater_models.py", "src/underwater_grammar.py", "src/underwater_memory.py",
                 "experiments/stage_7_2.py", "experiments/stage_8_2_train.py", "experiments/stage_8_4_train.py")
TRAINING_CODE = ("src/underwater_fusion.py", "experiments/stage_9_1_train.py")   # pinned by the training protocol
WORKERS = 8
POSE = DEFAULT_POSE
CONFIG = SonarConfig()
SELECTION_ENCODINGS = ("both", "camera_only", "sonar_only")


# ----------------------------------------------------------------------------- protected earlier files

def protected_files():
    """Every earlier file: all of Stages 7 and 8, documents and results included (Stage 8's living documents are
    frozen from now on)."""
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

def training_settings(smoke=False):
    stage_7_2 = frozen_stage_7_2_protocol()
    record = stage_7_7c_record()
    settings = {
        "stage": "9.1", "version": 1, "smoke": smoke,
        "part": "training: FusionNet (early fusion of camera and sonar) on the broad grammar experience; training and "
                "validation episodes only",
        "optical_environment": optical_description(), "acoustic_environment": acoustic_description(CONFIG),
        "pose": {"name": "south", **asdict(POSE)},
        "experience": {
            "library": "experiments/stage_7_7c_train.py broad_library (Stage 7.7C, imported by function name)",
            "library_size": LIBRARY_SIZE, "library_sha256": record["library_sha256"],
            "validation_shapes": "experiments/stage_7_7c_train.py validation_shapes", "validation_size": VALIDATION_SHAPES,
            "validation_shapes_sha256": record["validation_shapes_sha256"],
            "check": "experiments/stage_8_4_train.py experience: both arrays must hash to Stage 7.7C's record"},
        "data": {
            "sonar": "src/underwater_sonar_imagination.py render_grammar_episode (unchanged): Stage 8.4's broad sonar "
                     "experience, south pose, all 12 pings, the episode's Stage 8.2 acoustic condition",
            "camera": "render_sensor_v2 of the same latent (grammar_episode) with training_optics(seed, i), the Stage 7.2 "
                      "training optics; strip as drawn by draw_scene",
            "train": "draws of TRAIN_SEED_8_2, shape i = library[i]",
            "validation": "draws of VALIDATION_SEED_8_2, shape i = validation_shapes[i]",
            "train_episodes": LIBRARY_SIZE, "validation_episodes": VALIDATION_SHAPES,
            "check": f"the sonar arrays must hash to {STAGE_8_4_TRAINING}/dataset_sha256.json train and validation"},
        "network": {"architecture": "src/underwater_fusion.py FusionNet: the Stage 7.2 PerceptionNet design (imported "
                                    "unchanged) with an 8-channel first layer",
                    "width": stage_7_2["network"]["width"], "channels": CHANNELS,
                    "inputs": "camera RGB (zero under the strip) and validity mask; sonar mean, max and min "
                              "(sonar_features) and the coverage map; public only"},
        "missing_sensor_encoding": {
            "rule": "a missing camera frame: zero RGB and an all-false validity mask; a missing ping: zero features and "
                    "zero coverage; identical in training and test (src/underwater_fusion.py pack_inputs, "
                    "pack_tensors)",
            "patterns": [list(p) for p in TRAINING_PATTERNS], "reveal_counts": list(REVEAL_COUNTS),
            "random_dropout": RANDOM_DROPOUT, "seed": DROPOUT_SEED_9_1,
            "draw": "one pattern per episode and epoch, from SeedSequence([seed, network seed, epoch]), in the order of "
                    "the batch's sorted episode indices"},
        "training": {**{key: stage_7_2["training"][key] for key in RECIPE_KEYS}, "seeds": list(FUSION_SEEDS_9_1),
                     "function": "experiments/stage_9_1_train.py train_fusion (the Stage 7.2 train_network recipe with "
                                 "FusionNet and the missing-sensor encoding)",
                     "selection": "epoch with the lowest mean of three validation box Briers (both sensors, camera only, "
                                  "sonar only; pixel-weighted within each, then averaged); box = Stage 7.7A "
                                  f"pixel_categories != 0 at dilation {DILATION} on the true positions",
                     "device": "mps"},
        "recipe_copied_from": {"path": "research/stage_7_2/protocol.json", "sha256": STAGE_7_2_PROTOCOL_SHA256,
                               "keys": list(RECIPE_KEYS)},
        "constants": {"prior_box": "mean occupancy over the box pixels of the training episodes (the shared prior of "
                                   "Stage 9.1's prior-corrected product rule)"},
        "frozen_inputs_sha256": {
            f"{STAGE_8_4_TRAINING}/dataset_sha256.json": sha(ROOT / STAGE_8_4_TRAINING / "dataset_sha256.json"),
            STAGE_7_7C_TRAINING_PROTOCOL: sha(ROOT / STAGE_7_7C_TRAINING_PROTOCOL)},
        "checkpoints": "<run>/training/checkpoints/fusion_seed{seed}.pt",
        "test_data": "none generated by this script",
        "code_sha256": {name: sha(ROOT / name) for name in TRAINING_CODE},
    }
    if smoke:  # fresh smoke draws; the first library and validation shapes; one network, one epoch
        settings["data"].update(train="draws of SMOKE_TRAINING_SEEDS_9_1 smoke_train, shape i = library[i]",
                                validation="draws of SMOKE_TRAINING_SEEDS_9_1 smoke_validation, shape i = "
                                           "validation_shapes[i]",
                                train_episodes=64, validation_episodes=16, check=None,
                                seeds=[SMOKE_TRAINING_SEEDS_9_1["smoke_train"],
                                       SMOKE_TRAINING_SEEDS_9_1["smoke_validation"]])
        settings["training"] = dict(settings["training"], seeds=[FUSION_SEEDS_9_1[0]], epochs=1)
    return json.loads(json.dumps(settings))


def write_protocol():
    if TRAINING_PROTOCOL_FILE.exists():
        raise FileExistsError(f"{TRAINING_PROTOCOL_FILE} is frozen; it is never overwritten")
    TRAINING_PROTOCOL_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(TRAINING_PROTOCOL_FILE, training_settings())
    print(f"wrote {TRAINING_PROTOCOL_FILE}  sha256={sha(TRAINING_PROTOCOL_FILE)}")


# ----------------------------------------------------------------------------- data

def joint_episode_task(task):
    """Picklable worker: task = (seed, index, shape). Returns the camera frames and masks, then the sonar features,
    occupancy, regions, condition and positions. The sonar part is render_grammar_episode's own result."""
    seed, index, shape = task
    features, occupancy, regions, condition, positions = render_grammar_episode(seed, index, shape)
    latent = grammar_episode(seed, index, shape)
    if not np.array_equal(np.asarray(latent.occupancy, dtype=bool), occupancy):
        raise AssertionError("the camera and the sonar must see the same latent episode")
    packet = render_sensor_v2(latent, training_optics(seed, index))
    return packet.frames, packet.masks, features, occupancy, regions, asdict(condition), positions


def joint_dataset(seed, shapes, workers=WORKERS):
    """Episodes 0..len(shapes)-1 of the draws of `seed` (episode i shows shapes[i]), seen by both sensors."""
    count = len(shapes)
    data = {"frames": np.zeros((count, STEPS, 64, 64, 3), dtype=np.float32),
            "masks": np.zeros((count, STEPS, 64, 64), dtype=bool),
            "features": np.zeros((count, STEPS, 64, 64, 3), dtype=np.float32),
            "occupancy": np.zeros((count, STEPS, 64, 64), dtype=bool),
            "regions": np.zeros((count, STEPS, 64, 64), dtype=np.int8),
            "positions": np.zeros((count, STEPS, 2), dtype=np.int64), "conditions": []}
    with get_context("spawn").Pool(workers) as pool:
        tasks = [(seed, i, shapes[i]) for i in range(count)]
        for i, (fr, ma, fe, oc, re, co, po) in enumerate(pool.imap(joint_episode_task, tasks, chunksize=16)):
            data["frames"][i], data["masks"][i], data["features"][i] = fr, ma, fe
            data["occupancy"][i], data["regions"][i], data["positions"][i] = oc, re, po
            data["conditions"].append(co)
    return data


def sonar_hashes(data):
    """Stage 8.4's grammar_hashes of the sonar part: features, occupancy, regions, conditions, positions."""
    return {**dataset_hashes(data), "positions": array_sha256(data["positions"])}


def camera_hashes(data):
    return {"frames_masks": array_sha256(data["frames"], data["masks"])}


def datasets(settings):
    library, validation_set = experience()
    if settings["smoke"]:
        seeds = settings["data"]["seeds"]
        train_shapes = library[:settings["data"]["train_episodes"]]
        validation_shapes_ = validation_set[:settings["data"]["validation_episodes"]]
    else:
        seeds = (TRAIN_SEED_8_2, VALIDATION_SEED_8_2)
        train_shapes, validation_shapes_ = library, validation_set
    train = joint_dataset(seeds[0], train_shapes)
    validation = joint_dataset(seeds[1], validation_shapes_)
    hashes = {"train": {"sonar": sonar_hashes(train), "camera": camera_hashes(train)},
              "validation": {"sonar": sonar_hashes(validation), "camera": camera_hashes(validation)}}
    if not settings["smoke"]:
        stored = json.loads((ROOT / STAGE_8_4_TRAINING / "dataset_sha256.json").read_text())
        for part in ("train", "validation"):
            if hashes[part]["sonar"] != stored[part]:
                raise AssertionError(f"the sonar {part} episodes differ from Stage 8.4's stored digests")
    return train, validation, hashes


def box_masks(data):
    """[N, T, 64, 64] bool: the Stage 7.7A dilated object box of the true positions (pixel_categories != 0)."""
    return np.stack([pixel_categories(p, CANVAS, m, DILATION) != 0 for p, m in zip(data["positions"], data["masks"])])


def prior_box(data, boxes):
    """Mean occupancy over the box pixels of the given episodes."""
    return float(data["occupancy"][boxes].mean())


# ----------------------------------------------------------------------------- training

def batch_inputs(data, index, camera, sonar, coverage, device):
    """Packed FusionNet inputs and targets of the episodes `index`, with presence [B, T] bool arrays."""
    frames = torch.from_numpy(np.ascontiguousarray(data["frames"][index])).to(device)
    masks = torch.from_numpy(np.ascontiguousarray(data["masks"][index])).to(device)
    features = torch.from_numpy(np.ascontiguousarray(data["features"][index])).to(device)
    target = torch.from_numpy(np.ascontiguousarray(data["occupancy"][index])).to(device).float()
    packed, validity = pack_tensors(frames, masks, features, coverage, torch.from_numpy(camera).to(device),
                                    torch.from_numpy(sonar).to(device))
    return packed, validity, target


def validation_scores(model, data, boxes, coverage, device, batch=32):
    """Box Brier (pixel-weighted) of each selection encoding, and their mean."""
    model.eval()
    scores = {}
    with torch.no_grad():
        for name in SELECTION_ENCODINGS:
            camera_one, sonar_one = presence(name)
            error, count = 0., 0.
            for start in range(0, len(data["frames"]), batch):
                index = np.arange(start, min(start + batch, len(data["frames"])))
                camera = np.broadcast_to(camera_one, (len(index), STEPS)).copy()
                sonar = np.broadcast_to(sonar_one, (len(index), STEPS)).copy()
                packed, validity, target = batch_inputs(data, index, camera, sonar, coverage, device)
                prob = torch.sigmoid(model(packed, validity)[:, :, 0])
                box = torch.from_numpy(boxes[index]).to(device)
                error += float(((prob - target) ** 2)[box].sum())
                count += float(box.sum())
            scores[name] = error / count
    scores["mean"] = float(np.mean([scores[name] for name in SELECTION_ENCODINGS]))
    return scores


def train_fusion(seed, train, validation, boxes, settings, coverage, device, log_path):
    """The Stage 7.2 train_network recipe with FusionNet and the missing-sensor encoding: (model, history, best)."""
    config = settings["training"]
    torch.manual_seed(seed)
    model = FusionNet(width=settings["network"]["width"]).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config["learning_rate"], weight_decay=config["weight_decay"])
    count = len(train["frames"])
    steps_per_epoch = count // config["batch_size"]
    total_steps = steps_per_epoch * config["epochs"]
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: .5 * (1 + np.cos(np.pi * step / total_steps)))
    order_rng = np.random.default_rng(seed)
    coverage = torch.from_numpy(coverage).to(device)
    history, best = [], None
    for epoch in range(config["epochs"]):
        model.train()
        started, losses = time.time(), []
        order = order_rng.permutation(count)
        pattern_rng = np.random.default_rng(np.random.SeedSequence(
            [settings["missing_sensor_encoding"]["seed"], seed, epoch]))
        patterns = {}
        for step in range(steps_per_epoch):
            index = np.sort(order[step * config["batch_size"]:(step + 1) * config["batch_size"]])
            drawn = [training_presence(pattern_rng) for _ in index]
            camera = np.stack([d[0] for d in drawn])
            sonar = np.stack([d[1] for d in drawn])
            for d in drawn:
                patterns[d[2]] = patterns.get(d[2], 0) + 1
            packed, validity, target = batch_inputs(train, index, camera, sonar, coverage, device)
            loss = F.binary_cross_entropy_with_logits(model(packed, validity)[:, :, 0], target)
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), config["gradient_clip"])
            optimizer.step()
            schedule.step()
            losses.append(loss.item())
        scores = validation_scores(model, validation, boxes, coverage, device)
        total = sum(patterns.values())
        history.append({"epoch": epoch + 1, "train_bce": float(np.mean(losses)), **{f"val_{k}": v for k, v in scores.items()},
                        "pattern_shares": {k: v / total for k, v in sorted(patterns.items())},
                        "seconds": time.time() - started})
        log(f"fusion seed {seed} epoch {epoch + 1}: train {np.mean(losses):.5f} val box Brier both "
            f"{scores['both']:.5f} camera {scores['camera_only']:.5f} sonar {scores['sonar_only']:.5f} "
            f"mean {scores['mean']:.5f}", log_path)
        if best is None or scores["mean"] < best["scores"]["mean"]:
            best = {"epoch": epoch + 1, "scores": scores,
                    "state": copy.deepcopy({k: v.cpu() for k, v in model.state_dict().items()})}
    model.load_state_dict(best["state"])
    return model, history, best


def checkpoint_paths(training_dir, settings):
    return {f"fusion_s{seed}": training_dir / "checkpoints" / f"fusion_seed{seed}.pt"
            for seed in settings["training"]["seeds"]}


def check_or_write(path, value, resume):
    """Write a JSON record; on resume it must equal the record of the interrupted run."""
    if resume and path.exists() and json.loads(path.read_text()) != json.loads(json.dumps(value)):
        raise AssertionError(f"{path.name} differs from the interrupted run")
    write_json(path, value)


def train(output, smoke, resume):
    output = output.resolve()
    try:
        if output.relative_to(RESULTS_DIR) == Path("."):
            raise ValueError
    except ValueError:
        raise ValueError("output must be a folder under results/stage_9_1") from None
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
    log(f"Stage 9.1 training -> {training_dir} (smoke={smoke}, device={device})", log_path)
    started = time.time()
    train_data, validation_data, hashes = datasets(settings)
    check_or_write(training_dir / "dataset_sha256.json", hashes, resume)
    train_boxes, validation_boxes = box_masks(train_data), box_masks(validation_data)
    check_or_write(training_dir / "constants.json", {"prior_box": prior_box(train_data, train_boxes)}, resume)
    log(f"generated {len(train_data['frames'])} training and {len(validation_data['frames'])} validation episodes, seen "
        f"by both sensors ({time.time() - started:.0f} s)", log_path)
    del train_boxes
    coverage = coverage_map(POSE, CONFIG)
    histories = {}
    for name, path in checkpoint_paths(training_dir, settings).items():
        seed = int(name.rsplit("_s", 1)[1])
        if resume and path.exists():
            saved = torch.load(path, map_location="cpu", weights_only=False)
            log(f"kept {path.name} from the interrupted run (selected epoch {saved['selected_epoch']})", log_path)
        else:
            model, history, best = train_fusion(seed, train_data, validation_data, validation_boxes, settings, coverage,
                                                device, log_path)
            saved = {"state_dict": best["state"], "kind": "fusion", "seed": seed,
                     "experience": "Stage 7.7C grammar library, seen by the camera and the sonar",
                     "selected_epoch": best["epoch"], "selected_validation": best["scores"], "history": history,
                     "parameters": parameter_count(model)}
            path.parent.mkdir(exist_ok=True)
            torch.save(saved, path)
        histories[name] = {"selected_epoch": saved["selected_epoch"], "selected_validation": saved["selected_validation"],
                           "history": saved["history"]}
    write_json(training_dir / "training_history.json", histories)
    write_json(training_dir / "training_artifact_sha256.json",
               {str(p.relative_to(training_dir)): sha(p) for p in sorted(training_dir.rglob("*"))
                if p.is_file() and p.name not in ("training_artifact_sha256.json", "training.log", ".DS_Store")})
    log(f"training done ({time.time() - started:.0f} s)", log_path)


def verify_training(output, device=None):
    """Hashes, unchanged training code, exact data regeneration (the sonar part equal to Stage 8.4's), the prior
    constant, and a replay of the validation selection."""
    training_dir = output.resolve() / "training"
    settings = json.loads((training_dir / "training_protocol_used.json").read_text())
    manifest = json.loads((training_dir / "training_artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(training_dir / name) != digest:
            raise AssertionError(f"training artifact changed: {name}")
    environment = json.loads((training_dir / "training_environment.json").read_text())
    changed = [name for name, digest in environment["source_sha256"].items() if sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"training sources changed since training: {changed}")
    if not settings["smoke"] and json.loads(TRAINING_PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("the frozen training protocol differs from the one used")
    if settings != training_settings(settings["smoke"]):
        raise AssertionError("training settings no longer reproduce from the code")
    train_data, validation_data, hashes = datasets(settings)
    if hashes != json.loads((training_dir / "dataset_sha256.json").read_text()):
        raise AssertionError("training or validation data do not regenerate exactly")
    constant = prior_box(train_data, box_masks(train_data))
    if constant != json.loads((training_dir / "constants.json").read_text())["prior_box"]:
        raise AssertionError("the prior constant does not reproduce")
    del train_data
    boxes = box_masks(validation_data)
    device = device or pick_device()
    coverage = torch.from_numpy(coverage_map(POSE, CONFIG)).to(device)
    largest = 0.
    for name, path in checkpoint_paths(training_dir, settings).items():
        if str(path.relative_to(training_dir)) not in manifest:
            raise AssertionError(f"missing checkpoint {path.name}")
        saved = torch.load(path, map_location="cpu", weights_only=False)
        model = FusionNet(width=settings["network"]["width"])
        model.load_state_dict(saved["state_dict"])
        scores = validation_scores(model.to(device), validation_data, boxes, coverage, device)
        largest = max(largest, max(abs(scores[k] - saved["selected_validation"][k]) for k in scores))
    if largest > 1e-5:
        raise AssertionError(f"the validation selection does not replay: difference {largest}")
    result = {"training_artifacts_verified": len(manifest), "data_regenerated": True,
              "sonar_experience_identical_to_stage_8_4": not settings["smoke"], "training_code_unchanged": True,
              "prior_constant_reproduced": True, "validation_replay_max_difference": largest,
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
