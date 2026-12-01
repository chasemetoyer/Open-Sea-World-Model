"""Stage 7.4: predictive underwater imagination (train, evaluate, report, verify).

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_4.py --write-protocol
  .venv/bin/python experiments/stage_7_4.py --output results/stage_7_4/<folder> --train-only   (no test data)
  .venv/bin/python experiments/stage_7_4.py --snapshot-protected                             (after 7.3 closes)
  .venv/bin/python experiments/stage_7_4.py --output results/stage_7_4/<folder> --resume     (test evaluation)
  .venv/bin/python experiments/stage_7_4.py --smoke --output results/stage_7_4/<new smoke folder>
  .venv/bin/python experiments/stage_7_4.py --verify results/stage_7_4/<folder>

From observation prefixes of 2, 4, 6 and 8 frames, every predictor forecasts the
next 4 frames without seeing them. Learned forecasters and the trajectory CVAE
are trained here (3 seeds each); Stage 7.2/7.3 checkpoints are reused read-only.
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
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import (
    CONDITION_NAMES, FAMILIES, TEST_SHAPES, clean_json, fmt, interval, log, nanmean, pick_device, sha, write_json,
)
from experiments.stage_7_3 import catalog_marginal, generator_of, load_stage_7_2_temporal, render_catalog, train_loop
from src.underwater_benchmark import (
    CARDINAL_VELOCITIES, FAMILIAR_SHAPES, RESOLUTION, STEPS, TEST_OCCLUSION_FRACTIONS, TEST_SEEDS, TRAIN_SEED,
    VALIDATION_SEED, array_sha256, familiar_dataset, paired_test_scene, standard_templates,
)
from src.underwater_environment import CONDITIONS
from src.underwater_forecast import (
    HORIZONS, PREFIXES, TrajectoryReference, future_targets, roll_states, trajectory_set_metrics,
)
from src.underwater_generative import FREE, ImaginationCVAE, catalog_logits, place_templates, structured_net
from src.underwater_metrics import paired_bootstrap
from src.underwater_models import PerceptionNet, parameter_count

PROTOCOL_FILE = ROOT / "research" / "stage_7_4" / "protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_7_4"
MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_4.json"
SOURCES = ("src/underwater_environment.py", "src/underwater_benchmark.py", "src/underwater_models.py",
           "src/underwater_reference.py", "src/underwater_metrics.py", "src/underwater_generative.py",
           "src/underwater_forecast.py", "experiments/stage_7_2.py", "experiments/stage_7_3.py",
           "experiments/stage_7_4.py", "tests/test_stage_7_4.py")
PIXELS = RESOLUTION * RESOLUTION
STATES = len(FAMILIAR_SHAPES) * len(CARDINAL_VELOCITIES) * FREE * FREE
MARGINAL_METRICS = ("future_brier", "future_balanced_brier", "future_iou")
JOINT_METRICS = ("energy_score", "nearest_error", "best_mean_iou", "coverage_all_iou90", "consistent_rate",
                 "valid_rate", "log_lik_true_future")
SENSORY_METRICS = ("rgb_mse_valid", "rgb_mse_object")
MARGINAL_PREDICTORS = ("persistence", "frame_only_forecaster", "temporal_forecaster", "trajectory_cvae",
                       "structured_rollout", "reference_familiar", "reference_expanded")
GENERATORS = ("static_imagination", "frame_only_independent", "temporal_independent", "trajectory_cvae",
              "trajectory_cvae_time_shuffled", "structured_rollout", "reference_familiar", "reference_expanded")
SENSORY_PREDICTORS = ("background_rgb", "persistence_rgb", "frame_only_forecaster", "temporal_forecaster")
# Which trained model each learned predictor/generator comes from.
SOURCE = {"persistence": "stage_7_2_temporal", "static_imagination": "stage_7_3_cvae",
          "structured_rollout": "stage_7_3_structured", "frame_only_forecaster": "frame_only_forecaster",
          "frame_only_independent": "frame_only_forecaster", "temporal_forecaster": "temporal_forecaster",
          "temporal_independent": "temporal_forecaster", "trajectory_cvae": "trajectory_cvae",
          "trajectory_cvae_time_shuffled": "trajectory_cvae"}
CONTRASTS = [
    {"id": "H1_temporal_vs_frame", "kind": "marginal", "first": "temporal_forecaster", "second": "frame_only_forecaster", "family": "familiar", "metric": "future_brier"},
    {"id": "H1_temporal_vs_persistence", "kind": "marginal", "first": "temporal_forecaster", "second": "persistence", "family": "familiar", "metric": "future_brier"},
    {"id": "H1_balanced", "kind": "marginal", "first": "temporal_forecaster", "second": "frame_only_forecaster", "family": "familiar", "metric": "future_balanced_brier"},
    {"id": "H2_joint_vs_independent_coverage", "kind": "joint", "first": "trajectory_cvae", "second": "temporal_independent", "family": "familiar", "metric": "coverage_all_iou90"},
    {"id": "H2_joint_vs_independent_energy", "kind": "joint", "first": "trajectory_cvae", "second": "temporal_independent", "family": "familiar", "metric": "energy_score"},
    {"id": "H2_joint_vs_independent_consistency", "kind": "joint", "first": "trajectory_cvae", "second": "temporal_independent", "family": "familiar", "metric": "consistent_rate"},
    {"id": "H2_time_shuffle_consistency", "kind": "joint", "first": "trajectory_cvae_time_shuffled", "second": "trajectory_cvae", "family": "familiar", "metric": "consistent_rate"},
    {"id": "H2_time_shuffle_coverage", "kind": "joint", "first": "trajectory_cvae_time_shuffled", "second": "trajectory_cvae", "family": "familiar", "metric": "coverage_all_iou90"},
    {"id": "H2_static_vs_trajectory", "kind": "joint", "first": "static_imagination", "second": "trajectory_cvae", "family": "familiar", "metric": "energy_score"},
    {"id": "H3_learned_vs_supplied_dynamics_energy", "kind": "joint", "first": "trajectory_cvae", "second": "structured_rollout", "family": "familiar", "metric": "energy_score"},
    {"id": "H3_learned_vs_supplied_dynamics_coverage", "kind": "joint", "first": "trajectory_cvae", "second": "structured_rollout", "family": "familiar", "metric": "coverage_all_iou90"},
    {"id": "H3_structured_vs_reference", "kind": "joint", "first": "structured_rollout", "second": "reference_familiar", "family": "familiar", "metric": "energy_score"},
    {"id": "H4_cvae_turbidity", "kind": "joint_condition", "first": "high", "second": "clean", "predictor": "trajectory_cvae", "family": "familiar", "metric": "energy_score"},
    {"id": "H4_forecaster_turbidity", "kind": "marginal_condition", "first": "high", "second": "clean", "predictor": "temporal_forecaster", "family": "familiar", "metric": "future_brier"},
    {"id": "H5_sensory_object", "kind": "sensory", "first": "temporal_forecaster", "second": "persistence_rgb", "family": "familiar", "metric": "rgb_mse_object"},
    {"id": "H5_sensory_valid", "kind": "sensory", "first": "temporal_forecaster", "second": "persistence_rgb", "family": "familiar", "metric": "rgb_mse_valid"},
    {"id": "H5_sensory_vs_background", "kind": "sensory", "first": "temporal_forecaster", "second": "background_rgb", "family": "familiar", "metric": "rgb_mse_object"},
]


# ----------------------------------------------------------------------------- protocol and protection

def protected_files():
    """Every research file that must not change during Stage 7.4 (all earlier work)."""
    skip = ("research/stage_7/PROGRESS.md", "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json", "research/stage_7/STAGE_7_REPORT.md", "experiments/stage_7_manifest.py", "research/stage_7_4/", "results/stage_7_4/", "experiments/stage_7_4.py",
            "tests/test_stage_7_4.py", "src/underwater_forecast.py",
            # later-stage drafts, not part of the protected record yet
            "research/stage_7_5/", "research/stage_7_6/", "experiments/stage_7_5.py", "experiments/stage_7_6.py",
            "tests/test_stage_7_5.py", "tests/test_stage_7_6.py", "src/underwater_belief.py", "src/underwater_discovery.py",
            "results/stage_7_5/", "results/stage_7_6/")
    files = {}
    for folder in ("checkpoints", "data", "experiments", "research", "results", "src", "tests"):
        for path in sorted((ROOT / folder).rglob("*")):
            name = str(path.relative_to(ROOT))
            if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store" and not name.startswith(skip):
                files[name] = sha(path)
    for name in ("readme.md", ".gitignore"):
        files[name] = sha(ROOT / name)
    return files


def check_protected():
    manifest = json.loads(MANIFEST.read_text())
    changed = [name for name, digest in manifest.items() if not (ROOT / name).is_file() or sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"Protected files changed: {changed}")
    return {"verified_files": len(manifest), "changed_files": changed}


def protocol_settings(smoke=False, stage_7_3_run="results/stage_7_3/20261128_imagination_v1"):
    settings = {
        "stage": "7.4", "version": 1, "smoke": smoke,
        "train_seed": TRAIN_SEED, "validation_seed": VALIDATION_SEED, "test_seed": TEST_SEEDS["7.4"],
        "train_episodes": 4096, "validation_episodes": 512, "test_scenes": 150,
        "test_shapes": TEST_SHAPES, "test_conditions": {n: asdict(c) for n, c in CONDITIONS.items()},
        "test_occlusion_fractions": TEST_OCCLUSION_FRACTIONS, "prefixes": PREFIXES, "horizons": HORIZONS,
        "samples_per_forecast": 32,
        "reused": {"stage_7_2_temporal": {"run": "results/stage_7_2/20261128_perception_v1", "seeds": [72011, 72012, 72013]},
                   "stage_7_3_cvae": {"run": stage_7_3_run, "seeds": [73011, 73012, 73013]},
                   "stage_7_3_structured": {"run": stage_7_3_run, "seeds": [73021, 73022, 73023]}},
        "frame_only_forecaster": {"seeds": [74011, 74012, 74013], "network": "PerceptionNet(temporal=False, outputs=16)"},
        "temporal_forecaster": {"seeds": [74021, 74022, 74023], "network": "PerceptionNet(temporal=True, outputs=16)"},
        "forecaster_outputs": "channels 0-3: occupancy logits for t+1..t+4; 4-15: RGB (sigmoid) for t+1..t+4",
        "forecaster_loss": "mean BCE on available future occupancy + mean squared error of RGB on future pixels that will be valid",
        "forecaster_selection": "lowest validation future-occupancy Brier",
        "trajectory_cvae": {"seeds": [74031, 74032, 74033], "latent": 16, "outputs": "current + 4 future masks from one z",
                            "loss": "per-pixel negative ELBO over available frames; beta 0->1 over 2 epochs",
                            "selection": "lowest validation per-pixel negative ELBO (beta = 1)"},
        "training": {"epochs": 10, "batch_size": 16, "learning_rate": 2e-3, "schedule": "cosine decay to 0",
                     "weight_decay": 1e-4, "gradient_clip": 1.0},
        "dynamics": {"learned": ["frame_only_forecaster", "temporal_forecaster", "trajectory_cvae"],
                     "supplied (hard-coded Stage 7.1 transition)": ["structured_rollout", "reference_familiar", "reference_expanded"],
                     "none": ["persistence", "static_imagination"]},
        "metrics": {"marginal": MARGINAL_METRICS, "joint": JOINT_METRICS, "sensory": SENSORY_METRICS},
        "consistency": "all future masks structurally valid and each consecutive pair a translate (IoU >= 0.9 after the best shift of at most 4 px)",
        "log_lik_true_future": "exact for catalog rollouts and independent Bernoulli forecasts; IWAE lower bound (32 samples) for the trajectory CVAE",
        "bootstrap": {"replicates": 2000, "seed": 740900}, "contrasts": CONTRASTS,
        "examples": "familiar sequences, high turbidity, prefix 4, scenes 0-29, first trajectory-CVAE seed: lowest, median and highest nearest-trajectory error",
    }
    if smoke:
        settings.update(train_episodes=64, validation_episodes=16, test_scenes=2, samples_per_forecast=8, test_seed=799740)  # smoke never touches test data
        settings["training"] = dict(settings["training"], epochs=1)
        for key in ("frame_only_forecaster", "temporal_forecaster", "trajectory_cvae"):
            settings[key] = dict(settings[key], seeds=settings[key]["seeds"][:1])
        for key in settings["reused"]:
            settings["reused"][key] = dict(settings["reused"][key], seeds=settings["reused"][key]["seeds"][:1])
        settings["bootstrap"] = {"replicates": 50, "seed": 740900}
    return json.loads(json.dumps(settings))


def write_protocol(stage_7_3_run):
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    write_json(PROTOCOL_FILE, protocol_settings(stage_7_3_run=stage_7_3_run))
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


def snapshot_protected():
    """Hash all earlier work. Taken after Stage 7.3 closes and before any 7.4 test evaluation."""
    if MANIFEST.exists():
        raise FileExistsError(f"{MANIFEST} is frozen; it is never overwritten")
    write_json(MANIFEST, protected_files())
    print(f"wrote {MANIFEST.name} ({len(json.loads(MANIFEST.read_text()))} files)")


# ----------------------------------------------------------------------------- training

def future_batch(data, index, device):
    """Frames, masks and the 4-step futures of occupancy, RGB and validity for a batch."""
    occupancy = data["occupancy"][index]
    future_occupancy, available = future_targets(occupancy)
    future_rgb, _ = future_targets(data["frames"][index])
    future_valid, _ = future_targets(data["masks"][index])
    to = lambda a: torch.from_numpy(np.ascontiguousarray(a)).to(device)
    return (to(data["frames"][index]), to(data["masks"][index]), to(occupancy).float(), to(future_occupancy).float(),
            to(future_rgb), to(future_valid), to(available))


def forecaster_terms(model, batch):
    frames, masks, _, future_occupancy, future_rgb, future_valid, available = batch
    out = model(frames, masks)
    use = available[None, :, :, None, None].float()
    bce = F.binary_cross_entropy_with_logits(out[:, :, :HORIZONS], future_occupancy, reduction="none")
    occupancy_loss = (bce * use).sum() / (use.sum() * len(frames) * PIXELS)
    brier = ((torch.sigmoid(out[:, :, :HORIZONS]) - future_occupancy) ** 2 * use).sum() / (use.sum() * len(frames) * PIXELS)
    rgb = torch.sigmoid(out[:, :, HORIZONS:]).unflatten(2, (HORIZONS, 3)).permute(0, 1, 2, 4, 5, 3)
    valid = (future_valid & available[None, :, :, None, None]).float()
    rgb_loss = (((rgb - future_rgb) ** 2).mean(-1) * valid).sum() / valid.sum().clamp(min=1)
    return occupancy_loss + rgb_loss, brier, rgb_loss


def trajectory_cvae_terms(model, batch, beta):
    frames, masks, occupancy, future_occupancy, _, _, available = batch
    target = torch.cat([occupancy[:, :, None], future_occupancy], 2)  # current + 4 future masks
    use = torch.cat([torch.ones_like(available[:, :1]), available], 1).float()  # [T, 5]
    logits, kl = model(frames, masks, target)
    bce = F.binary_cross_entropy_with_logits(logits, target, reduction="none").sum((3, 4))  # [B,T,5]
    reconstruction = (bce * use[None]).sum(2).flatten()
    return (reconstruction + beta * kl).mean() / PIXELS


def train_model(kind, seed, data, settings, device, log_path):
    torch.manual_seed(seed)
    train, validation = data["train"], data["validation"]
    if kind == "trajectory_cvae":
        model = ImaginationCVAE(latent=settings["trajectory_cvae"]["latent"], outputs=HORIZONS + 1).to(device)
        loss_fn = lambda m, index, progress: trajectory_cvae_terms(m, future_batch(train, index, device), min(1., progress / 2.))

        def validate_fn(m):
            m.eval()
            torch.manual_seed(0)
            total = 0.
            with torch.no_grad():
                for start in range(0, len(validation["frames"]), 32):
                    index = np.arange(start, min(start + 32, len(validation["frames"])))
                    total += float(trajectory_cvae_terms(m, future_batch(validation, index, device), 1.)) * len(index)
            return {"selection": total / len(validation["frames"])}
    else:
        model = PerceptionNet(temporal=(kind == "temporal_forecaster"), outputs=HORIZONS * 4).to(device)
        loss_fn = lambda m, index, progress: forecaster_terms(m, future_batch(train, index, device))[0]

        def validate_fn(m):
            m.eval()
            totals = np.zeros(2)
            with torch.no_grad():
                for start in range(0, len(validation["frames"]), 32):
                    index = np.arange(start, min(start + 32, len(validation["frames"])))
                    _, brier, rgb = forecaster_terms(m, future_batch(validation, index, device))
                    totals += np.array([float(brier), float(rgb)]) * len(index)
            brier, rgb = totals / len(validation["frames"])
            return {"selection": brier, "val_rgb_mse": rgb}
    history, best = train_loop(model, loss_fn, validate_fn, len(train["frames"]), seed, settings, device, log_path, f"{kind} seed {seed}")
    return model, history, best


def build_model(kind, settings):
    if kind == "trajectory_cvae":
        return ImaginationCVAE(latent=settings["trajectory_cvae"]["latent"], outputs=HORIZONS + 1)
    if kind == "stage_7_3_cvae":
        return ImaginationCVAE(latent=16)
    if kind == "stage_7_3_structured":
        return structured_net()
    return PerceptionNet(temporal=(kind == "temporal_forecaster"), outputs=HORIZONS * 4)


def load_models(settings, output, device, resume, data, log_path, train_only=False):
    models, info = {}, {"training": {}, "parameters": {}}
    for seed in ([] if train_only else settings["reused"]["stage_7_2_temporal"]["seeds"]):
        models[f"stage_7_2_temporal_s{seed}"] = load_stage_7_2_temporal(seed, device)
    for kind in ([] if train_only else ("stage_7_3_cvae", "stage_7_3_structured")):
        for seed in settings["reused"][kind]["seeds"]:
            name = "cvae" if kind == "stage_7_3_cvae" else "structured"
            saved = torch.load(ROOT / settings["reused"][kind]["run"] / "checkpoints" / f"{name}_seed{seed}.pt",
                               map_location="cpu", weights_only=False)
            model = build_model(kind, settings)
            model.load_state_dict(saved["state_dict"])
            models[f"{kind}_s{seed}"] = model.to(device).eval()
    for kind in ("frame_only_forecaster", "temporal_forecaster", "trajectory_cvae"):
        for seed in settings[kind]["seeds"]:
            path = output / "checkpoints" / f"{kind}_seed{seed}.pt"
            if resume and path.exists():
                saved = torch.load(path, map_location="cpu", weights_only=False)
                model = build_model(kind, settings)
                model.load_state_dict(saved["state_dict"])
                model.to(device)
                log(f"loaded {path.name}", log_path)
            else:
                model, history, best = train_model(kind, seed, data, settings, device, log_path)
                saved = {"state_dict": best["state"], "kind": kind, "seed": seed, "selected_epoch": best["epoch"],
                         "selected_validation_score": best["selection"], "history": history,
                         "parameters": parameter_count(model)}
                path.parent.mkdir(exist_ok=True)
                torch.save(saved, path)
            models[f"{kind}_s{seed}"] = model.eval()
            info["training"][f"{kind}_s{seed}"] = {"kind": kind, "seed": seed, "selected_epoch": saved["selected_epoch"],
                                                   "score": saved["selected_validation_score"], "history": saved["history"]}
            info["parameters"][kind] = saved["parameters"]
    return models, info


# ----------------------------------------------------------------------------- evaluation

def instances(settings, names):
    out = []
    for name in names:
        source = SOURCE.get(name)
        if source is None:
            out.append(name)
        else:
            seeds = settings["reused"][source]["seeds"] if source.startswith("stage_7") else settings[source]["seeds"]
            out += [f"{name}_s{seed}" for seed in seeds]
    return out


def marginal_scores(prob, truth):
    """Full-image future Brier, balanced Brier and IoU (p >= 0.5): [..., 3] for prob/truth [..., H, W]."""
    y = truth.float()
    squared = (prob - y) ** 2
    n_object = y.sum((-2, -1))
    balanced = .5 * ((squared * y).sum((-2, -1)) / n_object.clamp(min=1)
                     + (squared * (1 - y)).sum((-2, -1)) / (PIXELS - n_object))
    predicted = prob >= .5
    iou = (predicted & truth).sum((-2, -1)).float() / (predicted | truth).sum((-2, -1)).clamp(min=1).float()
    return torch.stack([squared.mean((-2, -1)), balanced, iou], -1)


def bernoulli_log_lik(logits, truth):
    """Exact log p(true future masks) under independent Bernoulli pixels, from logits (no clamping)."""
    return -F.binary_cross_entropy_with_logits(logits, truth.float(), reduction="none").sum((-3, -2, -1))


def scene_evaluation(scene, settings, models, references, rolled, device):
    count = settings["samples_per_forecast"]
    templates_np = standard_templates(TEST_SHAPES)
    familiar_t = torch.from_numpy(np.stack([templates_np[n] for n in FAMILIAR_SHAPES]).astype(np.float32)).to(device)
    pairs = list(itertools.product(range(len(TEST_SHAPES)), range(len(CONDITION_NAMES))))
    draw, episodes = paired_test_scene(settings["test_seed"], scene, templates_np)
    frames = np.stack([episodes[TEST_SHAPES[s]][1][CONDITION_NAMES[c]].frames for s, c in pairs])
    masks = np.stack([episodes[TEST_SHAPES[s]][1][CONDITION_NAMES[c]].masks for s, c in pairs])
    truths = np.stack([episodes[TEST_SHAPES[s]][0].occupancy for s, c in pairs])
    states = [episodes[TEST_SHAPES[s]][0].states for s, c in pairs]
    times = np.array([k - 1 for k in PREFIXES])  # forecast is made after observing frames 0..t
    future_index = times[:, None] + np.arange(1, HORIZONS + 1)[None]  # [prefix, horizon]
    n = len(pairs)
    f_t, m_t = torch.from_numpy(frames).to(device), torch.from_numpy(masks).to(device)
    truth_future = torch.from_numpy(truths[:, future_index]).to(device)  # [n, prefix, horizon, H, W]
    generator = torch.Generator().manual_seed(741000 + scene)
    rng = np.random.default_rng([741000, scene])
    marginals, samples, log_liks, rgb = {}, {}, {}, {}
    with torch.no_grad():
        for seed in settings["reused"]["stage_7_2_temporal"]["seeds"]:
            p = torch.sigmoid(models[f"stage_7_2_temporal_s{seed}"](f_t, m_t)[:, :, 0])[:, times]  # [n, prefix, H, W]
            marginals[f"persistence_s{seed}"] = p[:, :, None].expand(-1, -1, HORIZONS, -1, -1)
        for seed in settings["reused"]["stage_7_3_cvae"]["seeds"]:
            draws = models[f"stage_7_3_cvae_s{seed}"].sample(f_t, m_t, count, generator)[:, times, :, 0] >= .5  # [n,P,K,H,W]
            samples[f"static_imagination_s{seed}"] = draws[:, :, :, None].expand(-1, -1, -1, HORIZONS, -1, -1)
        for kind, independent in (("frame_only_forecaster", "frame_only_independent"), ("temporal_forecaster", "temporal_independent")):
            for seed in settings[kind]["seeds"]:
                out = models[f"{kind}_s{seed}"](f_t, m_t)[:, times]  # [n, prefix, 16, H, W]
                p = torch.sigmoid(out[:, :, :HORIZONS])
                marginals[f"{kind}_s{seed}"] = p
                noise = torch.rand((n, len(times), count) + p.shape[2:], generator=generator).to(device)
                samples[f"{independent}_s{seed}"] = noise < p[:, :, None]
                log_liks[f"{independent}_s{seed}"] = bernoulli_log_lik(out[:, :, :HORIZONS], truth_future)
                rgb[f"{kind}_s{seed}"] = torch.sigmoid(out[:, :, HORIZONS:]).unflatten(2, (HORIZONS, 3)).permute(0, 1, 2, 4, 5, 3)
        for seed in settings["trajectory_cvae"]["seeds"]:
            model = models[f"trajectory_cvae_s{seed}"]
            probs = model.sample(f_t, m_t, count, generator)[:, times, :, 1:]  # [n, prefix, K, horizon, H, W]
            draws = probs >= .5
            samples[f"trajectory_cvae_s{seed}"] = draws
            order = torch.rand((n, len(times), count, HORIZONS), generator=generator).argsort(2).to(device)
            samples[f"trajectory_cvae_time_shuffled_s{seed}"] = torch.gather(
                draws, 2, order[..., None, None].expand(-1, -1, -1, -1, RESOLUTION, RESOLUTION))
            marginals[f"trajectory_cvae_s{seed}"] = probs.float().mean(2)
            log_liks[f"trajectory_cvae_s{seed}"] = future_importance_log_lik(model, f_t, m_t, truths, times, count, generator, device)
        for seed in settings["reused"]["stage_7_3_structured"]["seeds"]:
            probabilities = torch.softmax(catalog_logits(models[f"stage_7_3_structured_s{seed}"](f_t, m_t))[:, times], -1)
            name = f"structured_rollout_s{seed}"
            chosen = torch.multinomial(probabilities.flatten(0, 1).cpu(), count, replacement=True, generator=generator).numpy()
            future_states = rolled[chosen]  # [n*P, K, horizon]
            samples[name] = render_catalog(torch.from_numpy(future_states.reshape(-1)), familiar_t).view(
                n, len(times), count, HORIZONS, RESOLUTION, RESOLUTION)
            flat = probabilities.flatten(0, 1).cpu().double().numpy()  # [n*P, states] (MPS has no float64)
            pushed = np.stack([np.stack([np.bincount(rolled[:, h], row, STATES) for h in range(HORIZONS)]) for row in flat])
            marginals[name] = catalog_marginal(torch.from_numpy(pushed).float().to(device).flatten(0, 1), familiar_t).view(
                n, len(times), HORIZONS, RESOLUTION, RESOLUTION)
            log_liks[name] = torch.tensor([[structured_future_log_lik(flat[i * len(times) + p], rolled, states[i], times[p], TEST_SHAPES[pairs[i][0]])
                                            for p in range(len(times))] for i in range(n)], dtype=torch.float32, device=device)
    for label, size in (("reference_familiar", 2), ("reference_expanded", 4)):
        marginals[label] = torch.zeros((n, len(times), HORIZONS, RESOLUTION, RESOLUTION), device=device)
        samples[label] = torch.zeros((n, len(times), count, HORIZONS, RESOLUTION, RESOLUTION), dtype=torch.bool, device=device)
        log_liks[label] = torch.zeros((n, len(times)), device=device)
    for i, (s, c) in enumerate(pairs):
        reference = references[CONDITION_NAMES[c]]
        weights = reference.trajectory_weights(frames[i], masks[i], (2, 4))
        for label, size in (("reference_familiar", 2), ("reference_expanded", 4)):
            for p, t in enumerate(times):
                w = weights[size][t]
                for h in range(HORIZONS):
                    marginals[label][i, p, h] = torch.from_numpy(reference.future_marginal(w, t + h + 1)).float()
                flat = w.ravel() / w.sum()
                chosen = rng.choice(flat.size, size=count, p=flat)
                j, path = np.divmod(chosen, reference.paths.shape[0])
                for h in range(HORIZONS):
                    position = reference.paths[path, t + h + 1]
                    samples[label][i, p, :, h] = torch.from_numpy(place_templates(reference.templates[:size].astype(bool), j,
                                                                                position // reference.free, position % reference.free))
                log_liks[label][i, p] = reference_future_log_lik(reference, w, states[i], t, s, size)
    # Sensory baselines: the last observed frame, and the background colour alone.
    medians = np.stack([[np.median(frames[i, t][masks[i, t]], 0) if masks[i, t].any() else np.zeros(3)
                         for t in times] for i in range(n)])  # [n, prefix, 3]
    last = np.where(masks[:, times, ..., None], frames[:, times], medians[:, :, None, None])
    rgb["persistence_rgb"] = torch.from_numpy(last).to(device)[:, :, None].expand(-1, -1, HORIZONS, -1, -1, -1)
    rgb["background_rgb"] = torch.from_numpy(np.broadcast_to(medians[:, :, None, None, None], last.shape[:2] + (HORIZONS,) + last.shape[2:]).copy()).float().to(device)
    future_frames = torch.from_numpy(frames[:, future_index]).to(device)
    future_valid = torch.from_numpy(masks[:, future_index]).to(device)
    object_region = future_valid & (truth_future | torch.from_numpy(truths[:, times])[:, :, None].to(device))
    # Score everything.
    marginal_out = np.full((len(TEST_SHAPES), len(CONDITION_NAMES), len(instances(settings, MARGINAL_PREDICTORS)),
                            len(PREFIXES), HORIZONS, len(MARGINAL_METRICS)), np.nan, dtype=np.float32)
    for g, name in enumerate(instances(settings, MARGINAL_PREDICTORS)):
        values = marginal_scores(marginals[name].float(), truth_future).cpu().numpy()
        for i, (s, c) in enumerate(pairs):
            marginal_out[s, c, g] = values[i]
    joint_out = np.full((len(TEST_SHAPES), len(CONDITION_NAMES), len(instances(settings, GENERATORS)),
                         len(PREFIXES), len(JOINT_METRICS)), np.nan, dtype=np.float32)
    available = np.ones(HORIZONS, dtype=bool)
    for g, name in enumerate(instances(settings, GENERATORS)):
        result = trajectory_set_metrics(samples[name].flatten(0, 1), truth_future.flatten(0, 1), available)
        table = torch.stack([result[m].float() for m in JOINT_METRICS[:-1]], -1).view(n, len(times), -1).cpu().numpy()
        lik = log_liks.get(name)
        for i, (s, c) in enumerate(pairs):
            joint_out[s, c, g, :, :-1] = table[i]
            joint_out[s, c, g, :, -1] = np.nan if lik is None else lik[i].float().cpu().numpy()
    sensory_out = np.full((len(TEST_SHAPES), len(CONDITION_NAMES), len(instances(settings, SENSORY_PREDICTORS)),
                           len(PREFIXES), HORIZONS, len(SENSORY_METRICS)), np.nan, dtype=np.float32)
    for g, name in enumerate(instances(settings, SENSORY_PREDICTORS)):
        error = ((rgb[name].float() - future_frames) ** 2).mean(-1)
        valid_mse = (error * future_valid).sum((-2, -1)) / future_valid.sum((-2, -1)).clamp(min=1)
        object_mse = torch.where(object_region.sum((-2, -1)) > 0,
                                 (error * object_region).sum((-2, -1)) / object_region.sum((-2, -1)).clamp(min=1),
                                 torch.full_like(valid_mse, float("nan")))
        values = torch.stack([valid_mse, object_mse], -1).cpu().numpy()
        for i, (s, c) in enumerate(pairs):
            sensory_out[s, c, g] = values[i]
    gallery = None
    if scene < 30:
        first = settings["trajectory_cvae"]["seeds"][0]
        gallery = {"frames": frames, "masks": masks, "truths": truths,
                   "samples": samples[f"trajectory_cvae_s{first}"][:, 1, :8].cpu().numpy()}  # prefix 4
    return marginal_out, joint_out, sensory_out, gallery, array_sha256(frames, masks, truths)


def future_importance_log_lik(model, f_t, m_t, truths, times, count, generator, device):
    """IWAE bound on log p(true future masks | prefix) for the trajectory CVAE, [n, prefix]."""
    future, available = future_targets(truths)
    target = torch.from_numpy(np.concatenate([truths[:, :, None], future], 2)).to(device).float()
    h, skips = model.observe(f_t, m_t)
    prior_mean, prior_log_sd = model.prior(h)
    post_mean, post_log_sd = model.posterior(h, target.flatten(0, 1))
    terms = []
    for _ in range(count):
        noise = torch.randn(post_mean.shape, generator=generator).to(device)
        z = post_mean + post_log_sd.exp() * noise
        logits = model.decode(h, skips, z)[:, 1:]  # future outputs only
        log_lik = -F.binary_cross_entropy_with_logits(logits, target.flatten(0, 1)[:, 1:], reduction="none").sum((1, 2, 3))
        log_prior = (-.5 * ((z - prior_mean) / prior_log_sd.exp()) ** 2 - prior_log_sd).sum(1)
        log_post = (-.5 * noise ** 2 - post_log_sd).sum(1)
        terms.append(log_lik + log_prior - log_post)
    bound = (torch.logsumexp(torch.stack(terms, 1), 1) - np.log(count)).view(len(truths), -1)
    return bound[:, times]


def structured_future_log_lik(probabilities, rolled, states, t, shape):
    """Exact log p(true future masks) under the structured rollout (template and positions must match)."""
    if shape not in FAMILIAR_SHAPES:
        return -np.inf
    j = FAMILIAR_SHAPES.index(shape)
    template = rolled // (len(CARDINAL_VELOCITIES) * FREE * FREE)
    position = rolled % (FREE * FREE)
    match = template[:, 0] == j
    for h in range(HORIZONS):
        state = states[t + h + 1]
        match &= position[:, h] == state.row * FREE + state.col
    with np.errstate(divide="ignore"):
        return float(np.log(probabilities[match].sum()))


def reference_future_log_lik(reference, weights, states, t, shape_index, size):
    """Exact log posterior probability of the true future (template and positions) for the reference."""
    if shape_index >= size:
        return -np.inf
    match = np.ones(reference.paths.shape[0], dtype=bool)
    for h in range(HORIZONS):
        state = states[t + h + 1]
        match &= reference.paths[:, t + h + 1] == state.row * reference.free + state.col
    with np.errstate(divide="ignore"):
        return float(np.log(weights[shape_index][match].sum()))


def build_references():
    templates = standard_templates(TEST_SHAPES)
    return {c: TrajectoryReference(templates, config) for c, config in CONDITIONS.items()}


def evaluate_test(settings, models, device, output, log_path):
    scenes = settings["test_scenes"]
    references = build_references()
    rolled = roll_states(np.arange(STATES), HORIZONS)
    shapes = (len(TEST_SHAPES), len(CONDITION_NAMES))
    marginal = np.full((scenes,) + shapes + (len(instances(settings, MARGINAL_PREDICTORS)), len(PREFIXES), HORIZONS, len(MARGINAL_METRICS)), np.nan, np.float32)
    joint = np.full((scenes,) + shapes + (len(instances(settings, GENERATORS)), len(PREFIXES), len(JOINT_METRICS)), np.nan, np.float32)
    sensory = np.full((scenes,) + shapes + (len(instances(settings, SENSORY_PREDICTORS)), len(PREFIXES), HORIZONS, len(SENSORY_METRICS)), np.nan, np.float32)
    occlusion = np.zeros(scenes)
    digest = hashlib.sha256()
    galleries = {}
    started = time.time()
    for scene in range(scenes):
        marginal[scene], joint[scene], sensory[scene], gallery, data_hash = scene_evaluation(
            scene, settings, models, references, rolled, device)
        occlusion[scene] = TEST_OCCLUSION_FRACTIONS[scene % len(TEST_OCCLUSION_FRACTIONS)]
        digest.update(data_hash.encode())
        if gallery is not None:
            galleries[scene] = gallery
        if scene % 10 == 0 or scene == scenes - 1:
            log(f"evaluated scene {scene + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    np.savez_compressed(output / "raw_metrics.npz", marginal=marginal, joint=joint, sensory=sensory, occlusion_fraction=occlusion,
                        marginal_predictors=np.array(instances(settings, MARGINAL_PREDICTORS)),
                        generators=np.array(instances(settings, GENERATORS)),
                        sensory_predictors=np.array(instances(settings, SENSORY_PREDICTORS)),
                        shapes=np.array(TEST_SHAPES), conditions=np.array(CONDITION_NAMES))
    save_examples(output, galleries, joint, settings)
    return digest.hexdigest()


def save_examples(output, galleries, joint, settings):
    """Lowest / median / highest nearest-trajectory error (rule fixed in the protocol)."""
    names = instances(settings, GENERATORS)
    g = names.index(f"trajectory_cvae_s{settings['trajectory_cvae']['seeds'][0]}")
    pairs = list(itertools.product(range(len(TEST_SHAPES)), range(len(CONDITION_NAMES))))
    high = CONDITION_NAMES.index("high")
    candidates = [(float(joint[scene, s, high, g, 1, JOINT_METRICS.index("nearest_error")]), scene, s)
                  for scene in galleries for s in range(len(FAMILIAR_SHAPES))]
    candidates.sort()
    chosen = {"lowest": candidates[0], "median": candidates[len(candidates) // 2], "highest": candidates[-1]}
    examples = {}
    for label, (error, scene, s) in chosen.items():
        k = pairs.index((s, high))
        gallery = galleries[scene]
        examples[f"{label}_frames"] = gallery["frames"][k]
        examples[f"{label}_masks"] = gallery["masks"][k]
        examples[f"{label}_truths"] = gallery["truths"][k]
        examples[f"{label}_samples"] = gallery["samples"][k]
        examples[f"{label}_info"] = np.array([scene, s, error])
    np.savez_compressed(output / "examples.npz", **examples)


# ----------------------------------------------------------------------------- statistics, figures, report

def family_mean(array, shapes):
    return np.stack([nanmean(array[:, [shapes.index(s) for s in members]], axis=1) for members in FAMILIES.values()], 1)


def seed_average(array, names, labels, axis):
    return np.stack([nanmean(np.take(array, [i for i, nm in enumerate(names) if generator_of(nm) == label], axis=axis), axis=axis)
                     for label in labels], axis)


def summarize(raw, settings):
    shapes = list(raw["shapes"])
    # Split the true-future log-likelihood into a zero-support indicator and a finite value
    # per forecast FIRST, so one -inf cannot hide the other shapes and seeds when averaging.
    joint = raw["joint"].astype(float)
    lik = joint[..., -1]
    zero = np.where(np.isnan(lik), np.nan, np.isneginf(lik).astype(float))
    finite = np.where(np.isfinite(lik), lik, np.nan)
    joint = np.concatenate([joint[..., :-1], zero[..., None], finite[..., None]], -1)
    data = {
        "marginal": seed_average(family_mean(raw["marginal"].astype(float), shapes), list(raw["marginal_predictors"]), MARGINAL_PREDICTORS, 3),
        "joint": seed_average(family_mean(joint, shapes), list(raw["generators"]), GENERATORS, 3),
        "sensory": seed_average(family_mean(raw["sensory"].astype(float), shapes), list(raw["sensory_predictors"]), SENSORY_PREDICTORS, 3),
    }
    joint_labels = list(JOINT_METRICS[:-1]) + ["zero_support_rate", "log_lik_true_future_finite"]
    summary = {"joint_labels": joint_labels, "marginal": {}, "joint": {}, "sensory": {}, "contrasts": []}
    for f, family in enumerate(FAMILIES):
        for kind, labels, metrics in (("marginal", MARGINAL_PREDICTORS, MARGINAL_METRICS),
                                      ("joint", GENERATORS, joint_labels),
                                      ("sensory", SENSORY_PREDICTORS, SENSORY_METRICS)):
            summary[kind][family] = {}
            for c, condition in enumerate(list(CONDITION_NAMES) + ["all"]):
                table = nanmean(data[kind][:, f], axis=1) if condition == "all" else data[kind][:, f, c]
                entry = {}
                for g, label in enumerate(labels):
                    values = table[:, g]  # [scene, prefix, (horizon), metric]
                    entry[label] = {}
                    for m, metric in enumerate(metrics):
                        by_prefix = values[..., m] if kind == "joint" else nanmean(values[..., m], axis=2)
                        entry[label][metric] = {"mean": mean_or_none(nanmean(by_prefix, axis=1)),
                                                "by_prefix": [mean_or_none(by_prefix[:, p]) for p in range(len(PREFIXES))]}
                        if kind != "joint":
                            entry[label][metric]["by_horizon"] = [mean_or_none(nanmean(values[:, :, h, m], axis=1)) for h in range(HORIZONS)]
                summary[kind][family][condition] = entry
    for spec in CONTRASTS:
        summary["contrasts"].append(contrast_result(spec, data, joint_labels, settings))
    return clean_json(summary)


def mean_or_none(values):
    values = np.asarray(values, dtype=float)
    finite = np.isfinite(values)
    return float(values[finite].mean()) if finite.any() else None


def scene_values(data, kind, family, label, metric, joint_labels, condition=None):
    """Per-scene values (prefixes, horizons and conditions averaged unless a condition is given)."""
    labels = {"marginal": MARGINAL_PREDICTORS, "joint": GENERATORS, "sensory": SENSORY_PREDICTORS}[kind]
    metrics = {"marginal": MARGINAL_METRICS, "joint": joint_labels, "sensory": SENSORY_METRICS}[kind]
    values = data[kind][:, list(FAMILIES).index(family)]
    values = values[:, :, labels.index(label), ..., metrics.index(metric)]
    if condition is not None:
        values = values[:, CONDITION_NAMES.index(condition)]
    else:
        values = nanmean(values, axis=1)
    return nanmean(values.reshape(len(values), -1), axis=1)


def contrast_result(spec, data, joint_labels, settings):
    boot = settings["bootstrap"]
    result = dict(spec)
    if spec["kind"].endswith("_condition"):
        kind = spec["kind"].replace("_condition", "")
        d = (scene_values(data, kind, spec["family"], spec["predictor"], spec["metric"], joint_labels, spec["first"])
             - scene_values(data, kind, spec["family"], spec["predictor"], spec["metric"], joint_labels, spec["second"]))
        result["all"] = paired_bootstrap(d, boot["replicates"], boot["seed"])
        return result
    for condition in list(CONDITION_NAMES) + ["all"]:
        c = None if condition == "all" else condition
        d = (scene_values(data, spec["kind"], spec["family"], spec["first"], spec["metric"], joint_labels, c)
             - scene_values(data, spec["kind"], spec["family"], spec["second"], spec["metric"], joint_labels, c))
        result[condition] = paired_bootstrap(d, boot["replicates"], boot["seed"])
    return result


def make_figures(output, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(16, 8))
    for row, family in enumerate(FAMILIES):
        for col, condition in enumerate(CONDITION_NAMES):
            ax = axes[row, col]
            for label in MARGINAL_PREDICTORS:
                curve = summary["marginal"][family][condition][label]["future_brier"]["by_horizon"]
                ax.plot(range(1, HORIZONS + 1), [np.nan if v is None else v for v in curve], "o-", label=label)
            ax.set_title(f"{family}, {condition}")
            ax.set_xlabel("forecast horizon (frames)")
            ax.set_ylabel("future occupancy Brier")
    handles, names = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, names, loc="lower center", ncol=len(MARGINAL_PREDICTORS), fontsize=8)
    fig.tight_layout(rect=(0, .06, 1, 1))
    fig.savefig(output / "horizon_curves.png", dpi=130)
    plt.close(fig)
    metrics = ("energy_score", "nearest_error", "coverage_all_iou90", "consistent_rate", "valid_rate")
    fig, axes = plt.subplots(2, len(metrics), figsize=(4 * len(metrics), 8))
    for row, family in enumerate(FAMILIES):
        for col, metric in enumerate(metrics):
            ax = axes[row, col]
            for i, label in enumerate(GENERATORS):
                heights = [summary["joint"][family][c][label][metric]["mean"] for c in CONDITION_NAMES]
                ax.bar(np.arange(3) + (i - 3.5) * .1, [np.nan if v is None else v for v in heights], .1, label=label)
            ax.set_xticks(range(3), CONDITION_NAMES)
            ax.set_title(f"{family}: {metric}", fontsize=9)
    handles, names = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, names, loc="lower center", ncol=4, fontsize=8)
    fig.tight_layout(rect=(0, .08, 1, 1))
    fig.savefig(output / "trajectory_comparison.png", dpi=120)
    plt.close(fig)
    data = np.load(output / "examples.npz")
    fig, axes = plt.subplots(3 * 5, HORIZONS + 2, figsize=(1.6 * (HORIZONS + 2), 1.5 * 15))
    for ax in axes.ravel():
        ax.set_xticks([])
        ax.set_yticks([])
    for block, label in enumerate(("lowest", "median", "highest")):
        scene, s, error = data[f"{label}_info"]
        top = block * 5
        axes[top, 0].imshow(np.clip(data[f"{label}_frames"][3], 0, 1))
        axes[top, 0].set_title(f"{label}: scene {int(scene)}\nlast seen frame 3", fontsize=6)
        axes[top, 1].imshow(data[f"{label}_masks"][3], cmap="gray")
        for h in range(HORIZONS):
            axes[top, h + 2].imshow(data[f"{label}_truths"][4 + h], cmap="gray")
            axes[top, h + 2].set_title(f"true t+{h + 1}", fontsize=6)
        for k in range(4):
            for h in range(HORIZONS):
                axes[top + 1 + k, h + 2].imshow(data[f"{label}_samples"][k, h], cmap="gray")
            axes[top + 1 + k, 0].set_ylabel(f"sample {k}", fontsize=6)
    fig.suptitle("Trajectory CVAE (first seed), familiar, high turbidity, prefix 4: lowest / median / highest nearest error (fixed rule)", fontsize=8)
    fig.tight_layout(rect=(0, 0, 1, .98))
    fig.savefig(output / "example_trajectories.png", dpi=110)
    plt.close(fig)


def write_report(output, summary, settings, info):
    lines = ["# Stage 7.4 executed report — predictive underwater imagination", "",
             "Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_4/README.md`. Forecasts use frames "
             "0..t only (prefixes 2, 4, 6, 8; horizons 1-4). Means average horizons and prefixes, then scenes. "
             "Reference rows are privileged; structured/reference dynamics are the supplied simulator transition.", ""]
    for family in FAMILIES:
        lines += [f"## {family}: marginal future occupancy", "", "| predictor | condition | Brier | balanced Brier | IoU | Brier h=1 | Brier h=4 |",
                  "|---|---|---:|---:|---:|---:|---:|"]
        for condition in list(CONDITION_NAMES) + ["all"]:
            for label in MARGINAL_PREDICTORS:
                row = summary["marginal"][family][condition][label]
                lines.append(f"| {label} | {condition} | {fmt(row['future_brier']['mean'])} | {fmt(row['future_balanced_brier']['mean'])} | "
                             f"{fmt(row['future_iou']['mean'])} | {fmt(row['future_brier']['by_horizon'][0])} | {fmt(row['future_brier']['by_horizon'][-1])} |")
        lines += ["", f"## {family}: imagined trajectories (K = {settings['samples_per_forecast']})", "",
                  "| generator | condition | energy | nearest error | best mean IoU | coverage | consistent | valid | zero support | log lik (finite) |",
                  "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for condition in list(CONDITION_NAMES) + ["all"]:
            for label in GENERATORS:
                row = summary["joint"][family][condition][label]
                lines.append(f"| {label} | {condition} | " + " | ".join(fmt(row[m]["mean"], 2 if m.startswith("log") else 4)
                                                                     for m in summary["joint_labels"]) + " |")
        lines += ["", f"## {family}: sensory forecasts (RGB MSE)", "", "| predictor | condition | future-valid pixels | object region |", "|---|---|---:|---:|"]
        for condition in list(CONDITION_NAMES) + ["all"]:
            for label in SENSORY_PREDICTORS:
                row = summary["sensory"][family][condition][label]
                lines.append(f"| {label} | {condition} | {fmt(row['rgb_mse_valid']['mean'], 5)} | {fmt(row['rgb_mse_object']['mean'], 5)} |")
        lines.append("")
    lines += ["## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)", "", "| id | clean | low | high | all |", "|---|---|---|---|---|"]
    for entry in summary["contrasts"]:
        lines.append(f"| {entry['id']} | " + " | ".join(interval(entry.get(c)) if c in entry else "" for c in list(CONDITION_NAMES) + ["all"]) + " |")
    lines += ["", "## Training", "", "| model | seed | selected epoch | validation score |", "|---|---|---:|---:|"]
    for name, entry in info["training"].items():
        lines.append(f"| {entry['kind']} | {entry['seed']} | {entry['selected_epoch']} | {entry['score']:.6f} |")
    lines += ["", f"Parameters: {info['parameters']}. Device: {info['device']}. Protected files verified: {info['protected']['verified_files']}.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run and verify

def run(output, smoke, resume, stage_7_3_run, train_only=False):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_4") from None
    if output.exists() and not resume:
        raise FileExistsError("output exists; use a new folder (or --resume)")
    settings = protocol_settings(smoke, stage_7_3_run)
    if not smoke and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("settings differ from the frozen protocol")
    protected = check_protected() if MANIFEST.exists() else None
    if not smoke and not train_only and protected is None:
        raise FileNotFoundError("take the protected-file snapshot before test evaluation (--snapshot-protected)")
    output.mkdir(parents=True, exist_ok=resume or train_only)
    log_path = output / "execution.log"
    device = pick_device()
    if train_only:
        # Training uses only training/validation data, so it may start before Stage 7.3 closes.
        write_json(output / "environment_training.json", {"source_sha256": {name: sha(ROOT / name) for name in SOURCES},
                                                          "frozen_protocol_sha256": None if smoke else sha(PROTOCOL_FILE)})
        log(f"Stage 7.4 training only -> {output}", log_path)
        data = {"train": familiar_dataset(settings["train_seed"], settings["train_episodes"]),
                "validation": familiar_dataset(settings["validation_seed"], settings["validation_episodes"])}
        load_models(settings, output, device, resume, data, log_path, train_only=True)
        log("training finished; test evaluation runs later with --resume", log_path)
        return
    write_json(output / "protocol_used.json", settings)
    reused = {}
    for key, entry in settings["reused"].items():
        prefix = "temporal" if key == "stage_7_2_temporal" else ("cvae" if key == "stage_7_3_cvae" else "structured")
        for seed in entry["seeds"]:
            path = ROOT / entry["run"] / "checkpoints" / f"{prefix}_seed{seed}.pt"
            reused[str(path.relative_to(ROOT))] = sha(path)
    write_json(output / "environment.json", {
        "python": platform.python_version(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": None if smoke else sha(PROTOCOL_FILE),
        "source_sha256": {name: sha(ROOT / name) for name in SOURCES}, "reused_checkpoint_sha256": reused})
    log(f"Stage 7.4 run -> {output} (smoke={smoke}, device={device})", log_path)
    data = {"train": familiar_dataset(settings["train_seed"], settings["train_episodes"]),
            "validation": familiar_dataset(settings["validation_seed"], settings["validation_episodes"])}
    hashes = {name: array_sha256(*data[name].values()) for name in data}
    models, info = load_models(settings, output, device, resume, data, log_path)
    write_json(output / "training_history.json", {name: entry.pop("history") for name, entry in info["training"].items()})
    del data
    info["device"] = str(device)
    log("evaluating the test scenes once", log_path)
    hashes["test"] = evaluate_test(settings, models, device, output, log_path)
    write_json(output / "dataset_sha256.json", hashes)
    summary = summarize(dict(np.load(output / "raw_metrics.npz")), settings)
    write_json(output / "summary.json", summary)
    make_figures(output, summary)
    info["protected"] = check_protected() if protected is not None else {"verified_files": 0}
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", info)
    write_json(output / "artifact_sha256.json", {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*"))
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log")})
    log("done", log_path)


def verify(output):
    """Read-only: hashes, data regeneration, summary reconstruction, replay of test scene 0."""
    output = output.resolve()
    settings = json.loads((output / "protocol_used.json").read_text())
    manifest = json.loads((output / "artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(output / name) != digest:
            raise AssertionError(f"artifact changed: {name}")
    environment = json.loads((output / "environment.json").read_text())
    for name, digest in {**environment["source_sha256"], **environment["reused_checkpoint_sha256"]}.items():
        if sha(ROOT / name) != digest:
            raise AssertionError(f"source or reused checkpoint changed: {name}")
    if not settings["smoke"] and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("frozen protocol differs from the protocol used")
    raw = dict(np.load(output / "raw_metrics.npz"))
    if summarize(raw, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    hashes = json.loads((output / "dataset_sha256.json").read_text())
    for name, seed, count in (("train", settings["train_seed"], settings["train_episodes"]),
                              ("validation", settings["validation_seed"], settings["validation_episodes"])):
        if array_sha256(*familiar_dataset(seed, count).values()) != hashes[name]:
            raise AssertionError(f"{name} data do not regenerate exactly")
    device = pick_device()
    models, _ = load_models(settings, output, device, True, None, None)
    replay = scene_evaluation(0, settings, models, build_references(), roll_states(np.arange(STATES), HORIZONS), device)
    largest = 0.
    for new, old in zip(replay[:3], (raw["marginal"][0], raw["joint"][0], raw["sensory"][0])):
        both = np.isfinite(new) & np.isfinite(old)
        if not np.array_equal(np.isfinite(new), np.isfinite(old)):
            raise AssertionError("replay of scene 0 changes which metrics are defined")
        largest = max(largest, float(np.abs(new[both] - old[both]).max()))
    if largest > 1e-4:
        raise AssertionError(f"replay of test scene 0 differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True, "data_regenerated": True,
              "scene_0_replay_max_difference": largest, "protected": check_protected() if MANIFEST.exists() else None}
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
    parser.add_argument("--stage-7-3-run", default="results/stage_7_3/20261128_imagination_v1")
    parser.add_argument("--train-only", action="store_true", help="train and save checkpoints; no test data touched")
    args = parser.parse_args()
    if args.write_protocol:
        write_protocol(args.stage_7_3_run)
    elif args.snapshot_protected:
        snapshot_protected()
    elif args.verify:
        verify(args.verify)
    else:
        run(args.output, args.smoke, args.resume, args.stage_7_3_run, args.train_only)


if __name__ == "__main__":
    main()
