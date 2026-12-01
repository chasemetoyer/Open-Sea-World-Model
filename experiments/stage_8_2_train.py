"""Stage 8.2, part 1: train the sonar-only perception networks and fit the non-learned baselines (training data only).

Usage, from the repository root:
  .venv/bin/python experiments/stage_8_2_train.py --write-protocol
  .venv/bin/python experiments/stage_8_2_train.py --output results/stage_8_2/<run> [--resume]
  .venv/bin/python experiments/stage_8_2_train.py --smoke --output results/stage_8_2/<smoke run>
  .venv/bin/python experiments/stage_8_2_train.py --verify results/stage_8_2/<run>

Networks: the Stage 7.2 PerceptionNet (src/underwater_models.py, imported unchanged: 3 data channels + 1 mask channel)
in its frame-only and temporal versions, three seeds each, trained with the Stage 7.2 recipe (copied key by key from
the frozen Stage 7.2 protocol and checked against it). The data channels are the mean, maximum and minimum of the
scan-converted sonar display (src/underwater_sonar_perception.py `sonar_features`), the mask channel is the coverage
map. Only the checkpoint-selection region changes: the acoustic shadow instead of the optical unseen strip.

Data: familiar episodes from fresh Stage 8.2 seeds, rendered by the frozen Stage 8.1 sonar at the south pose, each with
its own random acoustic condition (`training_condition`). Non-learned baselines fitted here, on training episodes only:
the coordinate prior, beam carving (threshold and class constants) and the PRIVILEGED evidence-only region constants.
This script never generates test data. Outputs go to <run>/training/.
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
from src.underwater_benchmark import STEPS, array_sha256
from src.underwater_models import PerceptionNet, parameter_count
from src.underwater_sonar import DEFAULT_POSE, SonarConfig, environment_description
from src.underwater_sonar_perception import (
    CARVING_CLASSES, CLEAN_PROBABILITY, CONDITION_STREAM, NEAR_BAND, NETWORK_SEEDS_8_2, REGION_NAMES, SHADOW,
    SMOKE_SEEDS_8_2, SUB, TRAIN_SEED_8_2, TRAINING_RANGES, VALIDATION_SEED_8_2, coverage_map, fit_carving,
    fit_region_constants, training_episode_task,
)

TRAINING_PROTOCOL_FILE = ROOT / "research" / "stage_8_2" / "training_protocol.json"
MANIFEST = ROOT / "research" / "stage_8" / "protected_sha256_before_stage_8_2.json"
RESULTS_DIR = ROOT / "results" / "stage_8_2"
# Stage 8.2's own files: everything else in the repository is an earlier file, hashed in MANIFEST before training.
OWN_FILES = ("research/stage_8/PROGRESS.md", "research/stage_8/ROADMAP.md",
             "research/stage_8/protected_sha256_before_stage_8_2.json", "research/stage_8_2/", "results/stage_8_2/",
             "experiments/stage_8_2", "tests/test_stage_8_2.py", "src/underwater_sonar_perception.py",
             "src/underwater_sonar_reference.py")
STAGE_7_2_PROTOCOL = ROOT / "research" / "stage_7_2" / "protocol.json"
STAGE_7_2_PROTOCOL_SHA256 = "76d74ceda2823683b534a5ef082769b56020c75659253661c08f6d5b56297247"
RECIPE_KEYS = ("epochs", "batch_size", "learning_rate", "schedule", "weight_decay", "gradient_clip", "loss")
NET_KINDS = ("frame_only", "temporal")
CARVING_THRESHOLDS = tuple(round(.30 + .05 * k, 2) for k in range(13))     # 0.30, 0.35, ..., 0.90
BASELINE_FIT_EPISODES = 512
WORKERS = 8
TRAIN_SOURCES = ("src/underwater_sonar.py", "src/underwater_multimodal.py", "src/underwater_sonar_perception.py",
                 "src/underwater_environment.py", "src/underwater_benchmark.py", "src/underwater_models.py",
                 "experiments/stage_7_2.py", "experiments/stage_8_2_train.py")


def frozen_stage_7_2_protocol():
    if sha(STAGE_7_2_PROTOCOL) != STAGE_7_2_PROTOCOL_SHA256:
        raise AssertionError("the frozen Stage 7.2 protocol changed")
    return json.loads(STAGE_7_2_PROTOCOL.read_text())


def training_settings(smoke=False):
    stage_7_2 = frozen_stage_7_2_protocol()
    settings = {
        "stage": "8.2", "version": 1, "smoke": smoke,
        "part": "training: sonar-only perception networks and non-learned baselines (training data only)",
        "acoustic_environment": environment_description(),
        "pose": {"name": "south", **asdict(DEFAULT_POSE)},
        "train_seed": TRAIN_SEED_8_2, "validation_seed": VALIDATION_SEED_8_2,
        "train_episodes": 4096, "validation_episodes": 512,
        "episodes": {
            "shapes": "square/triangle alternating by index, size 15 (src/underwater_sonar_perception.py familiar_episode)",
            "scene_draw": "Stage 7.2 draw_scene(seed, index): uniform start position, cardinal velocity (speeds 1-3), "
                          "depth U[2, 6); the optical strip is drawn but never ensonified",
            "premise_check": "check_tall_objects on every latent (object height 8 - depth > sonar altitude)",
            "sonar": "Stage 8.1 render_sonar at the south pose with the episode's acoustic condition (all 12 pings)"},
        "training_conditions": {
            "stream": f"SeedSequence([seed, index, {CONDITION_STREAM}])", "clean_probability": CLEAN_PROBABILITY,
            "speckled": {"snr_db": TRAINING_RANGES["snr_db"],
                         "false_returns_per_ping": TRAINING_RANGES["false_returns_per_ping"],
                         "extra_attenuation_db_per_m": TRAINING_RANGES["extra_attenuation_db_per_m"],
                         "distribution": "each uniform, independent"},
            "note": "the test conditions clean, standard (10 dB, 1, 0) and degraded (0 dB, 3, 0.5) lie inside this "
                    "support, so condition contrasts carry no train/test mismatch"},
        "inputs": {
            "data_channels": "mean, maximum, minimum of the bilinearly scan-converted display over the "
                             f"{SUB} x {SUB} sub-points of each pixel inside the window (0 if none)",
            "mask_channel": "coverage map: fraction of the pixel's sub-points inside the fan and window (config-only; "
                            "1 everywhere at the south and west poses)",
            "never_inputs": "AcousticTruth, regions, the optical frames, occupancy"},
        "network": {"architecture": stage_7_2["network"]["architecture"]
                                    + " (src/underwater_models.py PerceptionNet, imported unchanged)",
                    "width": stage_7_2["network"]["width"],
                    "inputs": "3 sonar data channels + coverage mask (the 3 RGB + validity-mask slots of Stage 7.2)",
                    "frame_only": stage_7_2["network"]["frame_only"]},
        "network_kinds": list(NET_KINDS),
        "training": {**{key: stage_7_2["training"][key] for key in RECIPE_KEYS},
                     "seeds": list(NETWORK_SEEDS_8_2),
                     "selection": "epoch with lowest validation shadow-region Brier (pixel-weighted; regions from the "
                                  "evaluator-only AcousticTruth of the validation episodes)",
                     "device": "mps"},
        "recipe_copied_from": {"path": "research/stage_7_2/protocol.json", "sha256": STAGE_7_2_PROTOCOL_SHA256,
                               "keys": list(RECIPE_KEYS)},
        "baselines": {
            "coordinate_prior": "per-pixel mean occupancy over all training frames",
            "carving": {"rule": "beam carving on the maximum channel (src/underwater_sonar_perception.py "
                                "carving_classes): detection = max >= threshold; along the line of sight from the sonar "
                                "(sampled every 1 cm): no earlier detection -> lit (first, if the pixel itself is "
                                "detected); centre within near_band_m beyond the nearest earlier detection -> near; "
                                "otherwise behind (unknown); no coverage -> uncovered",
                        "classes": list(CARVING_CLASSES), "near_band_m": NEAR_BAND,
                        "fit_episodes": f"the first {BASELINE_FIT_EPISODES} training episodes, all frames",
                        "thresholds": list(CARVING_THRESHOLDS),
                        "selection": "threshold with the lowest shadow-region Brier (the networks' selection "
                                     "criterion), ties to the lowest; class values = class means over all pixels "
                                     "(an empty class takes the unknown class's value)"},
            "carving_perfect": {"privileged": True,
                                "rule": "the training object rate of each true acoustic region "
                                        f"{list(REGION_NAMES)} (outside takes shadow's)",
                                "fit_episodes": f"the first {BASELINE_FIT_EPISODES} training episodes"}},
        "checkpoints": "<run>/training/checkpoints/{kind}_seed{seed}.pt",
        "test_data": "none generated by this script",
    }
    if smoke:  # dedicated smoke seeds, never real data
        settings.update(train_seed=SMOKE_SEEDS_8_2["train"], validation_seed=SMOKE_SEEDS_8_2["validation"],
                        train_episodes=64, validation_episodes=16)
        settings["training"] = dict(settings["training"], seeds=[NETWORK_SEEDS_8_2[0]], epochs=1)
    return json.loads(json.dumps(settings))


def write_protocol():
    if TRAINING_PROTOCOL_FILE.exists():
        raise FileExistsError(f"{TRAINING_PROTOCOL_FILE} is frozen; it is never overwritten")
    TRAINING_PROTOCOL_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(TRAINING_PROTOCOL_FILE, training_settings())
    print(f"wrote {TRAINING_PROTOCOL_FILE}  sha256={sha(TRAINING_PROTOCOL_FILE)}")


# ----------------------------------------------------------------------------- data

def sonar_dataset(seed, count, workers=WORKERS):
    """Familiar sonar episodes 0..count-1 of `seed`, rendered in a process pool (the result does not depend on it)."""
    features = np.zeros((count, STEPS, 64, 64, 3), dtype=np.float32)
    occupancy = np.zeros((count, STEPS, 64, 64), dtype=bool)
    regions = np.zeros((count, STEPS, 64, 64), dtype=np.int8)
    conditions = []
    with get_context("spawn").Pool(workers) as pool:
        for i, (f, o, r, c) in enumerate(pool.imap(training_episode_task, [(seed, i) for i in range(count)],
                                                   chunksize=16)):
            features[i], occupancy[i], regions[i] = f, o, r
            conditions.append(asdict(c))
    return {"features": features, "occupancy": occupancy, "regions": regions, "conditions": conditions}


def dataset_hashes(data):
    return {"arrays": array_sha256(data["features"], data["occupancy"], data["regions"]),
            "conditions": array_sha256(np.frombuffer(json.dumps(data["conditions"]).encode(), dtype=np.uint8))}


def datasets(settings):
    train = sonar_dataset(settings["train_seed"], settings["train_episodes"])
    validation = sonar_dataset(settings["validation_seed"], settings["validation_episodes"])
    return train, validation, {"train": dataset_hashes(train), "validation": dataset_hashes(validation)}


def condition_summary(data):
    clean = [c for c in data["conditions"] if not c["speckle"]]
    speckled = [c for c in data["conditions"] if c["speckle"]]
    out = {"episodes": len(data["conditions"]), "clean": len(clean)}
    for key in ("snr_db", "false_returns_per_ping", "extra_attenuation_db_per_m"):
        values = np.array([c[key] for c in speckled], dtype=float)
        out[key] = {"min": float(values.min()), "max": float(values.max()), "mean": float(values.mean())} if len(values) else None
    return out


# ----------------------------------------------------------------------------- networks (Stage 7.2 recipe)

def batch_tensors(data, index, coverage, device):
    frames = torch.from_numpy(np.ascontiguousarray(data["features"][index])).to(device)
    target = torch.from_numpy(np.ascontiguousarray(data["occupancy"][index])).to(device).float()
    masks = torch.from_numpy(coverage).to(device).expand(frames.shape[0], STEPS, *coverage.shape)
    return frames, masks, target


def validation_scores(model, data, coverage, device, batch=32):
    """Pixel-weighted shadow-region Brier and mean BCE on validation episodes."""
    model.eval()
    shadow_error, shadow_count, bce_total, bce_count = 0., 0., 0., 0.
    with torch.no_grad():
        for start in range(0, len(data["features"]), batch):
            index = slice(start, start + batch)
            frames, masks, target = batch_tensors(data, index, coverage, device)
            logits = model(frames, masks)[:, :, 0]
            prob = torch.sigmoid(logits)
            shadow = torch.from_numpy(np.ascontiguousarray(data["regions"][index] == SHADOW)).to(device)
            shadow_error += float(((prob - target) ** 2)[shadow].sum())
            shadow_count += float(shadow.sum())
            bce_total += float(F.binary_cross_entropy_with_logits(logits, target, reduction="sum"))
            bce_count += target.numel()
    return {"shadow_brier": shadow_error / shadow_count, "bce": bce_total / bce_count}


def train_network(kind, seed, train, validation, coverage, settings, device, log_path):
    """The Stage 7.2 `train_network` loop (experiments/stage_7_2.py) with sonar inputs and shadow-region selection."""
    config = settings["training"]
    torch.manual_seed(seed)
    model = PerceptionNet(temporal=(kind == "temporal")).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config["learning_rate"], weight_decay=config["weight_decay"])
    count = len(train["features"])
    steps_per_epoch = count // config["batch_size"]
    total_steps = steps_per_epoch * config["epochs"]
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: .5 * (1 + np.cos(np.pi * step / total_steps)))
    order_rng = np.random.default_rng(seed)
    history, best = [], None
    for epoch in range(config["epochs"]):
        model.train()
        started, losses = time.time(), []
        order = order_rng.permutation(count)
        for step in range(steps_per_epoch):
            index = np.sort(order[step * config["batch_size"]:(step + 1) * config["batch_size"]])
            frames, masks, target = batch_tensors(train, index, coverage, device)
            loss = F.binary_cross_entropy_with_logits(model(frames, masks)[:, :, 0], target)
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), config["gradient_clip"])
            optimizer.step()
            schedule.step()
            losses.append(loss.item())
        scores = validation_scores(model, validation, coverage, device)
        history.append({"epoch": epoch + 1, "train_bce": float(np.mean(losses)), **scores,
                        "seconds": time.time() - started})
        log(f"{kind} seed {seed} epoch {epoch + 1}: train {np.mean(losses):.5f} "
            f"val shadow Brier {scores['shadow_brier']:.6f} val BCE {scores['bce']:.5f}", log_path)
        if best is None or scores["shadow_brier"] < best["shadow_brier"]:
            best = {"epoch": epoch + 1, "shadow_brier": scores["shadow_brier"],
                    "state": copy.deepcopy({k: v.cpu() for k, v in model.state_dict().items()})}
    model.load_state_dict(best["state"])
    return model, history, best


def load_network(path, device):
    saved = torch.load(path, map_location="cpu", weights_only=False)
    model = PerceptionNet(temporal=(saved["kind"] == "temporal"))
    model.load_state_dict(saved["state_dict"])
    return model.to(device).eval(), saved


# ----------------------------------------------------------------------------- non-learned baselines

def fit_baselines(train, coverage, settings):
    """Coordinate prior, beam carving and the PRIVILEGED region constants, from training episodes only."""
    n = min(BASELINE_FIT_EPISODES, len(train["features"]))
    carving, table = fit_carving(train["features"][:n], train["occupancy"][:n], train["regions"][:n], coverage,
                                 DEFAULT_POSE, settings["baselines"]["carving"]["thresholds"])
    region_values, region_shares = fit_region_constants(train["regions"][:n], train["occupancy"][:n])
    prior = train["occupancy"].mean((0, 1))
    record = {"carving": {"threshold": carving.threshold, "values": dict(zip(CARVING_CLASSES, carving.values)),
                          "fit_table": table, "fit_episodes": n},
              "carving_perfect": {"values": dict(zip(REGION_NAMES, region_values)),
                                  "pixel_shares": dict(zip(REGION_NAMES, region_shares)), "fit_episodes": n},
              "coordinate_prior": {"mean": float(prior.mean()), "min": float(prior.min()), "max": float(prior.max()),
                                   "file": "coordinate_prior.npy"}}
    return record, prior


# ----------------------------------------------------------------------------- protected earlier files

def protected_files():
    """Every earlier file (all of Stage 7 and Stage 8.1, documents and results included)."""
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


# ----------------------------------------------------------------------------- run and verify

def checkpoint_paths(training_dir, settings):
    return {f"{kind}_s{seed}": training_dir / "checkpoints" / f"{kind}_seed{seed}.pt"
            for kind in NET_KINDS for seed in settings["training"]["seeds"]}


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
        raise ValueError("output must be a folder under results/stage_8_2") from None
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
            raise FileNotFoundError("take the protected-file snapshot first (experiments/stage_8_2.py --snapshot-protected)")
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
    log(f"Stage 8.2 training -> {training_dir} (smoke={smoke}, device={device})", log_path)
    started = time.time()
    train_data, validation_data, hashes = datasets(settings)
    check_or_write(training_dir / "dataset_sha256.json", hashes, resume)
    check_or_write(training_dir / "dataset_conditions.json",
                   {"train": condition_summary(train_data), "validation": condition_summary(validation_data)}, resume)
    log(f"generated {settings['train_episodes']} training and {settings['validation_episodes']} validation sonar "
        f"episodes ({time.time() - started:.0f} s)", log_path)
    coverage = coverage_map(DEFAULT_POSE)
    baselines, prior = fit_baselines(train_data, coverage, settings)
    np.save(training_dir / "coordinate_prior.npy", prior)
    check_or_write(training_dir / "baselines.json", baselines, resume)
    log(f"baselines: carving threshold {baselines['carving']['threshold']} values "
        f"{baselines['carving']['values']}; region constants {baselines['carving_perfect']['values']}", log_path)
    histories = {}
    for name, path in checkpoint_paths(training_dir, settings).items():
        kind, seed = name.rsplit("_s", 1)
        if resume and path.exists():
            saved = torch.load(path, map_location="cpu", weights_only=False)
            log(f"kept {path.name} from the interrupted run (selected epoch {saved['selected_epoch']})", log_path)
        else:
            model, history, best = train_network(kind, int(seed), train_data, validation_data, coverage, settings,
                                                 device, log_path)
            saved = {"state_dict": best["state"], "kind": kind, "seed": int(seed), "sensor": "sonar 8.1, south pose",
                     "selected_epoch": best["epoch"], "selected_validation_shadow_brier": best["shadow_brier"],
                     "history": history, "parameters": parameter_count(model)}
            path.parent.mkdir(exist_ok=True)
            torch.save(saved, path)
        histories[name] = {"selected_epoch": saved["selected_epoch"], "history": saved["history"],
                           "selected_validation_shadow_brier": saved["selected_validation_shadow_brier"]}
    write_json(training_dir / "training_history.json", histories)
    write_json(training_dir / "training_artifact_sha256.json",
               {str(p.relative_to(training_dir)): sha(p) for p in sorted(training_dir.rglob("*"))
                if p.is_file() and p.name not in ("training_artifact_sha256.json", "training.log")})
    log(f"training done ({time.time() - started:.0f} s)", log_path)


def verify_training(output, device=None):
    """Hashes, unchanged training code, exact data regeneration, exact baseline refit, validation selection replay."""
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
    train_data, validation_data, hashes = datasets(settings)
    if hashes != json.loads((training_dir / "dataset_sha256.json").read_text()):
        raise AssertionError("sonar training/validation data do not regenerate exactly")
    coverage = coverage_map(DEFAULT_POSE)
    baselines, prior = fit_baselines(train_data, coverage, settings)
    if (json.loads(json.dumps(baselines)) != json.loads((training_dir / "baselines.json").read_text())
            or not np.array_equal(prior, np.load(training_dir / "coordinate_prior.npy"))):
        raise AssertionError("the non-learned baselines do not refit exactly")
    del train_data
    device = device or pick_device()
    histories = json.loads((training_dir / "training_history.json").read_text())
    largest = 0.
    for name, path in checkpoint_paths(training_dir, settings).items():
        if str(path.relative_to(training_dir)) not in manifest:
            raise AssertionError(f"missing checkpoint {path.name}")
        model, saved = load_network(path, device)
        scores = [h["shadow_brier"] for h in saved["history"]]
        if (len(scores) != settings["training"]["epochs"] or saved["selected_epoch"] != int(np.argmin(scores)) + 1
                or saved["selected_validation_shadow_brier"] != min(scores)):
            raise AssertionError(f"{path.name}: the saved epoch is not the first epoch with the lowest validation "
                                 "shadow Brier")
        if json.loads(json.dumps({"selected_epoch": saved["selected_epoch"], "history": saved["history"],
                                  "selected_validation_shadow_brier": saved["selected_validation_shadow_brier"]})) \
                != histories[name]:
            raise AssertionError(f"training_history.json disagrees with {path.name}")
        score = validation_scores(model, validation_data, coverage, device)["shadow_brier"]
        largest = max(largest, abs(score - saved["selected_validation_shadow_brier"]))
    if largest > 1e-5:
        raise AssertionError(f"validation selection does not replay: difference {largest}")
    result = {"training_artifacts_verified": len(manifest), "data_regenerated": True, "baselines_refit_exactly": True,
              "training_code_unchanged": True, "selection_rechecked": True, "validation_replay_max_difference": largest,
              "protected": check_protected() if MANIFEST.exists() else None}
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
