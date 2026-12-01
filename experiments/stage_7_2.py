"""Stage 7.2: learned underwater optical perception (train, evaluate, report, verify).

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_2.py --write-protocol
  .venv/bin/python experiments/stage_7_2.py --output results/stage_7_2/<new folder> [--resume]
  .venv/bin/python experiments/stage_7_2.py --smoke --output results/stage_7_2/<new smoke folder>
  .venv/bin/python experiments/stage_7_2.py --verify results/stage_7_2/<folder>

A full run trains two networks (frame-only, temporal) with three seeds each,
evaluates every predictor once on the Stage 7.2 test scenes, and writes raw
per-frame metrics, summaries, paired bootstrap contrasts, figures and a report.
"""
import argparse
import copy
from dataclasses import asdict
import hashlib
import importlib.metadata
import itertools
import json
from pathlib import Path
import platform
import sys
import time
import warnings

import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.underwater_benchmark import (
    CARDINAL_VELOCITIES, DIAGONAL_VELOCITIES, EXPLORATORY_SHAPES, FAMILIAR_SHAPES, FROZEN_SHAPE_SEED,
    OBJECT_SIZE, RESERVED_SIZES, RESOLUTION, STEPS, TEST_OCCLUSION_FRACTIONS, TEST_SEEDS, TRAIN_SEED,
    VALIDATION_SEED, array_sha256, familiar_dataset, frozen_polygon_family, paired_test_scene,
    standard_templates,
)
from src.underwater_environment import CONDITIONS
from src.underwater_metrics import (
    CALIBRATION_BINS, DEEP_MARGIN, REGION_METRICS, THRESHOLD, calibration_counts, deep_unseen_region,
    expected_calibration_error, familiar_completion, paired_bootstrap, region_scores, thresholded_iou,
    two_sample_bootstrap,
)
from src.underwater_models import PerceptionNet, parameter_count
from src.underwater_reference import SimulatorReference

PROTOCOL_FILE = ROOT / "research" / "stage_7_2" / "protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_7_2"
PROTECTED_MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_2.json"
SOURCES = ("src/underwater_environment.py", "src/underwater_benchmark.py", "src/underwater_models.py",
           "src/underwater_reference.py", "src/underwater_metrics.py", "experiments/stage_7_2.py",
           "tests/test_stage_7_2.py")
TEST_SHAPES = FAMILIAR_SHAPES + EXPLORATORY_SHAPES
FAMILIES = {"familiar": FAMILIAR_SHAPES, "held_out": EXPLORATORY_SHAPES}
CONDITION_NAMES = tuple(CONDITIONS)
NET_KINDS = ("frame_only", "temporal")
BASELINES = ("all_empty", "coordinate_prior", "optical_intensity")
REFERENCES = ("reference_frame_familiar", "reference_temporal_familiar",
              "reference_frame_expanded", "reference_temporal_expanded")
REGIONS = ("unseen", "deep", "visible")  # deep = unseen pixels no leaked light can reach
METRICS = ([f"{region}_{m}" for region in REGIONS for m in REGION_METRICS]
           + ["full_iou", "completion_agreement_iou", "truth_iou_on_diagnostic_frames",
              "completion_vs_truth_iou", "unseen_object_pixels", "deep_object_pixels", "visible_object_pixels"])
# Prespecified contrasts. Positive differences in error metrics mean "first is worse".
CONTRASTS = [
    {"id": "H1_brier", "type": "predictor", "first": "temporal", "second": "frame_only", "family": "familiar", "metric": "unseen_brier"},
    {"id": "H1_balanced", "type": "predictor", "first": "temporal", "second": "frame_only", "family": "familiar", "metric": "unseen_balanced_brier"},
    {"id": "H2_temporal_vs_empty", "type": "predictor", "first": "temporal", "second": "all_empty", "family": "familiar", "metric": "unseen_balanced_brier"},
    {"id": "H2_frame_vs_empty", "type": "predictor", "first": "frame_only", "second": "all_empty", "family": "familiar", "metric": "unseen_balanced_brier"},
    {"id": "H2_temporal_vs_prior", "type": "predictor", "first": "temporal", "second": "coordinate_prior", "family": "familiar", "metric": "unseen_balanced_brier"},
    {"id": "H2_frame_vs_prior", "type": "predictor", "first": "frame_only", "second": "coordinate_prior", "family": "familiar", "metric": "unseen_balanced_brier"},
    {"id": "H3_turbidity", "type": "condition", "first": "high", "second": "clean", "predictor": "temporal", "family": "familiar", "metric": "unseen_balanced_brier"},
    {"id": "H3_occlusion", "type": "occlusion", "first": .40, "second": .10, "predictor": "temporal", "family": "familiar", "metric": "unseen_balanced_brier"},
    {"id": "H4_family_temporal", "type": "family", "first": "held_out", "second": "familiar", "predictor": "temporal", "metric": "unseen_balanced_brier"},
    {"id": "H4_family_frame", "type": "family", "first": "held_out", "second": "familiar", "predictor": "frame_only", "metric": "unseen_balanced_brier"},
    {"id": "H4_completion_temporal", "type": "metric", "first": "completion_agreement_iou", "second": "truth_iou_on_diagnostic_frames", "predictor": "temporal", "family": "held_out"},
    {"id": "H1_deep_balanced", "type": "predictor", "first": "temporal", "second": "frame_only", "family": "familiar", "metric": "deep_balanced_brier"},
    {"id": "H2_temporal_vs_prior_deep", "type": "predictor", "first": "temporal", "second": "coordinate_prior", "family": "familiar", "metric": "deep_balanced_brier"},
    {"id": "H4_family_temporal_deep", "type": "family", "first": "held_out", "second": "familiar", "predictor": "temporal", "metric": "deep_balanced_brier"},
    {"id": "H5_reference_gap", "type": "predictor", "first": "temporal", "second": "reference_temporal_familiar", "family": "familiar", "metric": "unseen_brier"},
    {"id": "H5_reference_gap_balanced", "type": "predictor", "first": "temporal", "second": "reference_temporal_familiar", "family": "familiar", "metric": "unseen_balanced_brier"},
    {"id": "visible_temporal_vs_intensity", "type": "predictor", "first": "temporal", "second": "optical_intensity", "family": "familiar", "metric": "visible_brier"},
    {"id": "visible_frame_vs_intensity", "type": "predictor", "first": "frame_only", "second": "optical_intensity", "family": "familiar", "metric": "visible_brier"},
]


# ----------------------------------------------------------------------------- utilities

def log(message, path=None):
    line = f"[{time.strftime('%H:%M:%S')}] {message}"
    print(line, flush=True)
    if path is not None:
        with open(path, "a") as stream:
            stream.write(line + "\n")


def sha(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def clean_json(value):
    """Convert numpy values to JSON types; NaN/inf become null (undefined), never 0."""
    if isinstance(value, dict):
        return {str(k): clean_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean_json(v) for v in value]
    if isinstance(value, np.ndarray):
        return clean_json(value.tolist())
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, np.integer):
        return int(value)
    return value


def write_json(path, value):
    Path(path).write_text(json.dumps(clean_json(value), indent=1, allow_nan=False) + "\n")


def check_protected():
    manifest = json.loads(PROTECTED_MANIFEST.read_text())
    changed = [name for name, digest in manifest.items()
               if not (ROOT / name).is_file() or sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"Protected files changed: {changed}")
    return {"verified_files": len(manifest), "changed_files": changed}


def nanmean(values, axis=None):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmean(values, axis=axis)


def pick_device():
    return torch.device("mps") if torch.backends.mps.is_available() else torch.device("cpu")


# ----------------------------------------------------------------------------- protocol

def protocol_settings(smoke=False):
    settings = {
        "stage": "7.2", "version": 1, "smoke": smoke,
        "train_seed": TRAIN_SEED, "validation_seed": VALIDATION_SEED, "test_seed": TEST_SEEDS["7.2"],
        "stage_7_test_seeds": TEST_SEEDS,
        "train_episodes": 4096, "validation_episodes": 512, "test_scenes": 240,
        "familiar_shapes": FAMILIAR_SHAPES, "test_shapes": TEST_SHAPES,
        "object_size": OBJECT_SIZE, "resolution": RESOLUTION, "steps": STEPS,
        "familiar_velocities": CARDINAL_VELOCITIES,
        "training_distribution": {
            "color": "each channel U[0.30, 0.95]", "depth": "U[2, 6)", "position": "uniform",
            "occlusion_fraction": "U[0.05, 0.45]", "turbidity": "U[0, 1.5]", "scattering_scale": "U[0.8, 1.6]",
            "attenuation_scale": "U[0.75, 1.25] x Stage 7.1 RGB coefficients", "noise_sd": "U[0, 0.05]",
            "shapes": "square/triangle alternating by index"},
        "test_design": "paired scenes: one nuisance draw rendered with all four shapes and the three exact Stage 7.1 conditions",
        "test_occlusion_fractions": TEST_OCCLUSION_FRACTIONS,
        "test_conditions": {name: asdict(config) for name, config in CONDITIONS.items()},
        "reserved_for_stage_7_6": {
            "velocities": DIAGONAL_VELOCITIES, "sizes": RESERVED_SIZES, "frozen_shape_seed": FROZEN_SHAPE_SEED,
            "frozen_polygon_sha256": {name: array_sha256(mask) for name, mask in frozen_polygon_family().items()}},
        "network": {"architecture": "PerceptionNet: encoder 64->8 px, ConvGRU memory at 8x8, decoder with skips",
                    "width": 32, "inputs": "RGB (invalid pixels 0) + validity mask",
                    "frame_only": "memory reset before every frame (same parameters)"},
        "training": {"seeds": [72011, 72012, 72013], "epochs": 15, "batch_size": 16, "learning_rate": 2e-3,
                     "schedule": "cosine decay to 0 over all steps", "weight_decay": 1e-4, "gradient_clip": 1.0,
                     "loss": "mean per-pixel binary cross-entropy on every frame, no class weights",
                     "selection": "epoch with lowest validation unseen-region Brier (pixel-weighted)"},
        "optical_intensity": {"contrast": "max over channels |pixel - per-frame median of valid pixels|",
                              "fit": "2-parameter logistic regression on visible pixels of the first 512 training episodes (every 7th pixel)",
                              "occluded_fill": "coordinate prior"},
        "coordinate_prior": "per-pixel mean occupancy over all training frames",
        "reference": {"privileged": True,
                      "knows": ["renderer", "blur sigma", "noise SD (floor 0.01)", "background radiance",
                                "shape catalog", "12 cardinal velocities", "color/depth generating distribution"],
                      "infers": "shape, start position, velocity (uniform prior, exact enumeration)",
                      "radiance": "integrated out with a per-channel Gaussian prior",
                      "approximation": "clipping to [0,1] ignored",
                      "catalogs": {"familiar": ["square", "triangle"], "expanded": list(TEST_SHAPES)}},
        "regions": {"unseen": "pixels where the validity mask is false",
                    "deep": f"unseen pixels more than {DEEP_MARGIN} columns from every valid column (beyond the high-turbidity blur kernel, so no leaked light)",
                    "visible": "pixels where the validity mask is true"},
        "threshold": THRESHOLD, "calibration_bins": CALIBRATION_BINS, "metrics": METRICS,
        "aggregation": "frames -> sequence mean -> family mean per scene -> seeds averaged per scene; scenes are the bootstrap unit",
        "bootstrap": {"replicates": 2000, "seed": 720900},
        "contrasts": CONTRASTS,
        "visualization": {"scenes": [0, 1], "shapes": ["square", "crescent"], "condition": "high",
                          "frames": [0, 3, 6, 9, 11], "model_seed": 72011},
    }
    if smoke:
        settings.update(train_episodes=64, validation_episodes=16, test_scenes=6)
        settings["training"] = dict(settings["training"], seeds=[72011], epochs=1)
        settings["bootstrap"] = {"replicates": 50, "seed": 720900}
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    write_json(PROTOCOL_FILE, protocol_settings())
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


# ----------------------------------------------------------------------------- baselines

def frame_contrast(frames, masks):
    """Largest absolute per-channel deviation from the frame's median valid color. [..., H, W]."""
    out = np.zeros(frames.shape[:-1], dtype=np.float32)
    for index in np.ndindex(frames.shape[:-3]):
        frame, mask = frames[index], masks[index]
        if mask.any():
            out[index] = np.abs(frame - np.median(frame[mask], axis=0)).max(-1) * mask
    return out


def fit_logistic(x, y, iterations=40):
    """Two-parameter logistic regression p = sigmoid(w*x + c), fitted by Newton's method."""
    design = np.stack([x, np.ones_like(x)], 1).astype(np.float64)
    weights = np.zeros(2)
    for _ in range(iterations):
        p = 1 / (1 + np.exp(-design @ weights))
        gradient = design.T @ (p - y)
        hessian = (design * (p * (1 - p))[:, None]).T @ design + 1e-9 * np.eye(2)
        weights -= np.linalg.solve(hessian, gradient)
    return weights


def fit_intensity_baseline(train):
    frames, masks, occupancy = (train[k][:512] for k in ("frames", "masks", "occupancy"))
    contrast = frame_contrast(frames, masks)
    keep = masks.copy()
    keep.reshape(-1)[np.arange(keep.size) % 7 != 0] = False  # every 7th pixel, visible only
    return fit_logistic(contrast[keep], occupancy[keep].astype(float))


def intensity_prediction(frames, masks, weights, coordinate_prior):
    contrast = frame_contrast(frames, masks)
    p = 1 / (1 + np.exp(-(weights[0] * contrast + weights[1])))
    return np.where(masks, p, coordinate_prior).astype(np.float32)


# ----------------------------------------------------------------------------- learned networks

def batch_tensors(data, index, device):
    frames = torch.from_numpy(data["frames"][index]).to(device)
    masks = torch.from_numpy(data["masks"][index]).to(device)
    target = torch.from_numpy(data["occupancy"][index]).to(device).float()
    return frames, masks, target


def predict(model, frames, masks, device, batch=32):
    """Occupancy probabilities [N,T,H,W] for numpy frames [N,T,H,W,3] and masks [N,T,H,W]."""
    model.eval()
    out = []
    with torch.no_grad():
        for start in range(0, len(frames), batch):
            f = torch.from_numpy(np.ascontiguousarray(frames[start:start + batch])).to(device)
            m = torch.from_numpy(np.ascontiguousarray(masks[start:start + batch])).to(device)
            out.append(torch.sigmoid(model(f, m)[:, :, 0]).cpu().numpy())
    return np.concatenate(out)


def validation_scores(model, data, device, batch=32):
    model.eval()
    unseen_error, unseen_count, bce_total, bce_count = 0., 0., 0., 0.
    with torch.no_grad():
        for start in range(0, len(data["frames"]), batch):
            frames, masks, target = batch_tensors(data, slice(start, start + batch), device)
            logits = model(frames, masks)[:, :, 0]
            prob = torch.sigmoid(logits)
            unseen = ~masks
            unseen_error += float(((prob - target) ** 2)[unseen].sum())
            unseen_count += float(unseen.sum())
            bce_total += float(F.binary_cross_entropy_with_logits(logits, target, reduction="sum"))
            bce_count += target.numel()
    return {"unseen_brier": unseen_error / unseen_count, "bce": bce_total / bce_count}


def train_network(kind, seed, train, validation, settings, device, log_path):
    config = settings["training"]
    torch.manual_seed(seed)
    model = PerceptionNet(temporal=(kind == "temporal")).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config["learning_rate"], weight_decay=config["weight_decay"])
    count = len(train["frames"])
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
            frames, masks, target = batch_tensors(train, index, device)
            loss = F.binary_cross_entropy_with_logits(model(frames, masks)[:, :, 0], target)
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), config["gradient_clip"])
            optimizer.step()
            schedule.step()
            losses.append(loss.item())
        scores = validation_scores(model, validation, device)
        history.append({"epoch": epoch + 1, "train_bce": float(np.mean(losses)), **scores,
                        "seconds": time.time() - started})
        log(f"{kind} seed {seed} epoch {epoch + 1}: train {np.mean(losses):.5f} "
            f"val unseen Brier {scores['unseen_brier']:.6f} val BCE {scores['bce']:.5f}", log_path)
        if best is None or scores["unseen_brier"] < best["unseen_brier"]:
            best = {"epoch": epoch + 1, "unseen_brier": scores["unseen_brier"],
                    "state": copy.deepcopy({k: v.cpu() for k, v in model.state_dict().items()})}
    model.load_state_dict(best["state"])
    return model, history, best


def load_or_train(kind, seed, train, validation, settings, device, output, resume, log_path):
    path = output / "checkpoints" / f"{kind}_seed{seed}.pt"
    if resume and path.exists():
        saved = torch.load(path, map_location="cpu", weights_only=False)
        model = PerceptionNet(temporal=(kind == "temporal"))
        model.load_state_dict(saved["state_dict"])
        log(f"loaded {path.name} (selected epoch {saved['selected_epoch']})", log_path)
        return model.to(device), saved
    model, history, best = train_network(kind, seed, train, validation, settings, device, log_path)
    saved = {"state_dict": best["state"], "kind": kind, "seed": seed, "selected_epoch": best["epoch"],
             "selected_validation_unseen_brier": best["unseen_brier"], "history": history,
             "parameters": parameter_count(model)}
    path.parent.mkdir(exist_ok=True)
    torch.save(saved, path)
    return model, saved


# ----------------------------------------------------------------------------- evaluation

def predictor_names(settings):
    seeds = settings["training"]["seeds"]
    return list(BASELINES) + [f"{kind}_s{seed}" for kind in NET_KINDS for seed in seeds] + list(REFERENCES)


def sequence_metrics(prob, truth, visible, completion, diagnostic):
    """All metrics for one sequence: array [T, len(METRICS)]."""
    unseen = ~visible
    deep = deep_unseen_region(visible)
    rows = {}
    for prefix, region in (("unseen", unseen), ("deep", deep), ("visible", visible)):
        for name, values in region_scores(prob, truth, region).items():
            rows[f"{prefix}_{name}"] = values
    predicted = prob >= THRESHOLD
    rows["full_iou"] = thresholded_iou(predicted, truth, np.ones_like(truth))
    rows["completion_agreement_iou"] = np.where(diagnostic, thresholded_iou(predicted, completion, unseen), np.nan)
    rows["truth_iou_on_diagnostic_frames"] = np.where(diagnostic, thresholded_iou(predicted, truth, unseen), np.nan)
    rows["completion_vs_truth_iou"] = np.where(diagnostic, thresholded_iou(truth, completion, unseen), np.nan)
    rows["unseen_object_pixels"] = (truth & unseen).sum((1, 2))
    rows["deep_object_pixels"] = (truth & deep).sum((1, 2))
    rows["visible_object_pixels"] = (truth & visible).sum((1, 2))
    return np.stack([np.asarray(rows[m], dtype=np.float32) for m in METRICS], 1)


def scene_predictions(frames, masks, conditions, nets, coordinate_prior, intensity_weights, references, device):
    """Every predictor's occupancy probabilities for the stacked sequences of one scene."""
    count = len(frames)
    out = {"all_empty": np.zeros(masks.shape, dtype=np.float32),
           "coordinate_prior": np.broadcast_to(coordinate_prior.astype(np.float32), masks.shape),
           "optical_intensity": intensity_prediction(frames, masks, intensity_weights, coordinate_prior)}
    for name, model in nets.items():
        out[name] = predict(model, frames, masks, device)
    for name in REFERENCES:
        out[name] = np.zeros(masks.shape, dtype=np.float32)
    for k in range(count):
        result = references[conditions[k]].run(frames[k], masks[k], {"familiar": 2, "expanded": 4})
        for catalog in ("familiar", "expanded"):
            out[f"reference_frame_{catalog}"][k] = result[catalog]["frame"]
            out[f"reference_temporal_{catalog}"][k] = result[catalog]["temporal"]
    return out


def evaluate_test(settings, nets, coordinate_prior, intensity_weights, device, output, log_path):
    names = predictor_names(settings)
    scenes = settings["test_scenes"]
    templates = standard_templates(TEST_SHAPES)
    familiar_templates = np.stack([templates[name] for name in FAMILIAR_SHAPES])
    log("building privileged simulator references (blurred placements for 4 templates x 3 conditions)", log_path)
    references = {c: SimulatorReference(templates, config) for c, config in CONDITIONS.items()}
    metrics = np.full((scenes, len(TEST_SHAPES), len(CONDITION_NAMES), len(names), STEPS, len(METRICS)),
                      np.nan, dtype=np.float32)
    calibration = np.zeros((len(TEST_SHAPES), len(CONDITION_NAMES), len(names), CALIBRATION_BINS, 3))
    calibration_deep = np.zeros_like(calibration)
    occlusion = np.zeros(scenes)
    speed = np.zeros(scenes)
    examples = {}
    data_digest = hashlib.sha256()
    pairs = list(itertools.product(range(len(TEST_SHAPES)), range(len(CONDITION_NAMES))))
    vis = settings["visualization"]
    started = time.time()
    for scene in range(scenes):
        draw, episodes = paired_test_scene(settings["test_seed"], scene, templates)
        occlusion[scene] = draw.occlusion_fraction
        speed[scene] = max(abs(draw.velocity[0]), abs(draw.velocity[1]))
        frames = np.stack([episodes[TEST_SHAPES[s]][1][CONDITION_NAMES[c]].frames for s, c in pairs])
        masks = np.stack([episodes[TEST_SHAPES[s]][1][CONDITION_NAMES[c]].masks for s, c in pairs])
        truths = np.stack([episodes[TEST_SHAPES[s]][0].occupancy for s, c in pairs])
        for array in (frames, masks, truths):
            data_digest.update(np.ascontiguousarray(array).tobytes())
        conditions = [CONDITION_NAMES[c] for s, c in pairs]
        predictions = scene_predictions(frames, masks, conditions, nets, coordinate_prior, intensity_weights,
                                        references, device)
        for k, (s, c) in enumerate(pairs):
            truth, visible = truths[k], masks[k]
            deep = deep_unseen_region(visible)
            completion = familiar_completion(truth, visible, familiar_templates)
            diagnostic = (truth & visible).any((1, 2)) & (truth & ~visible).any((1, 2))
            for p, name in enumerate(names):
                prob = predictions[name][k]
                metrics[scene, s, c, p] = sequence_metrics(prob, truth, visible, completion, diagnostic)
                calibration[s, c, p] += calibration_counts(prob, truth, ~visible)
                calibration_deep[s, c, p] += calibration_counts(prob, truth, deep)
        if scene in vis["scenes"]:
            for s, c in pairs:
                if TEST_SHAPES[s] in vis["shapes"] and CONDITION_NAMES[c] == vis["condition"]:
                    k = pairs.index((s, c))
                    key = f"scene{scene}_{TEST_SHAPES[s]}"
                    examples[f"{key}_clean"] = episodes[TEST_SHAPES[s]][0].clean_rgb
                    examples[f"{key}_frames"] = frames[k]
                    examples[f"{key}_masks"] = masks[k]
                    examples[f"{key}_truth"] = truths[k]
                    for kind in NET_KINDS:
                        examples[f"{key}_{kind}"] = predictions[f"{kind}_s{vis['model_seed']}"][k]
        if scene % 10 == 0 or scene == scenes - 1:
            log(f"evaluated scene {scene + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    np.savez_compressed(output / "raw_metrics.npz", metrics=metrics, calibration=calibration,
                        calibration_deep=calibration_deep,
                        occlusion_fraction=occlusion, speed=speed, predictors=np.array(names),
                        metric_names=np.array(METRICS), shapes=np.array(TEST_SHAPES),
                        conditions=np.array(CONDITION_NAMES))
    np.savez_compressed(output / "examples.npz", **examples)
    return data_digest.hexdigest()


# ----------------------------------------------------------------------------- statistics

def analysis_tables(raw, settings):
    """Scene-level values [scene, family, condition, predictor, metric] with seeds averaged."""
    names = list(raw["predictors"])
    per_sequence = nanmean(raw["metrics"], axis=4)  # mean over frames: [scene, shape, cond, pred, metric]
    shapes = list(raw["shapes"])
    family_values = np.stack([nanmean(per_sequence[:, [shapes.index(s) for s in members]], axis=1)
                              for members in FAMILIES.values()], 1)
    per_frame = np.stack([nanmean(raw["metrics"][:, [shapes.index(s) for s in members]], axis=1)
                          for members in FAMILIES.values()], 1)  # [scene, family, cond, pred, frame, metric]
    columns, frame_columns, labels = [], [], []
    seeds = settings["training"]["seeds"]
    for label in list(BASELINES) + list(NET_KINDS) + list(REFERENCES):
        members = [names.index(f"{label}_s{seed}") for seed in seeds] if label in NET_KINDS else [names.index(label)]
        columns.append(nanmean(family_values[:, :, :, members], axis=3))
        frame_columns.append(nanmean(per_frame[:, :, :, members], axis=3))
        labels.append(label)
    return np.stack(columns, 3), np.stack(frame_columns, 3), labels, family_values, names


def summary_mean(values):
    finite = np.isfinite(values)
    return {"mean": float(values[finite].mean()) if finite.any() else None, "scenes": int(finite.sum())}


def summarize(raw, settings):
    scene_values, frame_values, labels, seed_values, names = analysis_tables(raw, settings)
    pooled = nanmean(scene_values, axis=2)  # mean over conditions
    families = list(FAMILIES)
    summary = {"by_condition": {}, "by_occlusion": {}, "by_frame": {}, "per_seed": {}, "calibration": {}, "contrasts": []}
    for f, family in enumerate(families):
        summary["by_condition"][family] = {}
        for c, condition in enumerate(list(CONDITION_NAMES) + ["all"]):
            values = pooled[:, f] if condition == "all" else scene_values[:, f, c]
            summary["by_condition"][family][condition] = {
                label: {metric: summary_mean(values[:, p, m]) for m, metric in enumerate(METRICS)}
                for p, label in enumerate(labels)}
        summary["by_occlusion"][family] = {}
        for fraction in TEST_OCCLUSION_FRACTIONS:
            chosen = np.isclose(raw["occlusion_fraction"], fraction)
            summary["by_occlusion"][family][str(fraction)] = {
                label: {metric: summary_mean(pooled[chosen, f, p, m]) for m, metric in enumerate(METRICS)}
                for p, label in enumerate(labels)}
        summary["by_frame"][family] = {}
        for c, condition in enumerate(list(CONDITION_NAMES) + ["all"]):
            values = nanmean(frame_values[:, f], axis=1) if condition == "all" else frame_values[:, f, c]
            summary["by_frame"][family][condition] = {
                label: {metric: [summary_mean(values[:, p, t, m])["mean"] for t in range(STEPS)]
                        for m, metric in enumerate(METRICS) if not metric.endswith("pixels")}
                for p, label in enumerate(labels)}
        summary["per_seed"][family] = {}
        for kind in NET_KINDS:
            seed_means = {}
            for seed in settings["training"]["seeds"]:
                p = names.index(f"{kind}_s{seed}")
                seed_means[str(seed)] = {metric: summary_mean(nanmean(seed_values[:, f, :, p, m], axis=1))["mean"]
                                         for m, metric in enumerate(METRICS)}
            spread = {metric: float(np.std([seed_means[s][metric] for s in seed_means], ddof=1))
                      if len(seed_means) > 1 and all(seed_means[s][metric] is not None for s in seed_means) else None
                      for metric in METRICS}
            summary["per_seed"][family][kind] = {"seeds": seed_means, "sample_sd": spread}
    summary["calibration"] = calibration_summary(raw, settings)
    summary["contrasts"] = [contrast_result(spec, scene_values, pooled, labels, raw, settings) for spec in CONTRASTS]
    return clean_json(summary)


def calibration_summary(raw, settings):
    """ECE and reliability bins on unseen and deep-unseen pixels (learned seeds: mean ECE, pooled bins)."""
    names = list(raw["predictors"])
    shapes = list(raw["shapes"])
    seeds = settings["training"]["seeds"]
    out = {}
    for region, key in (("unseen", "calibration"), ("deep", "calibration_deep")):
        out[region] = {}
        for family, members in FAMILIES.items():
            out[region][family] = {}
            family_counts = raw[key][[shapes.index(s) for s in members]].sum(0)
            for c, condition in enumerate(list(CONDITION_NAMES) + ["all"]):
                counts = family_counts.sum(0) if condition == "all" else family_counts[c]
                out[region][family][condition] = {}
                for label in list(BASELINES) + list(NET_KINDS) + list(REFERENCES):
                    rows = ([names.index(f"{label}_s{seed}") for seed in seeds] if label in NET_KINDS
                            else [names.index(label)])
                    pooled = counts[rows].sum(0)
                    pixels = np.where(pooled[:, 0] > 0, pooled[:, 0], np.nan)
                    out[region][family][condition][label] = {
                        "ece": float(np.mean([expected_calibration_error(counts[p]) for p in rows])),
                        "bin_mean_prediction": pooled[:, 1] / pixels,
                        "bin_frequency": pooled[:, 2] / pixels,
                        "bin_pixels": pooled[:, 0]}
    return out


def contrast_result(spec, scene_values, pooled, labels, raw, settings):
    boot = settings["bootstrap"]
    families = list(FAMILIES)
    result = dict(spec)
    if spec["type"] == "occlusion":
        f, p, m = families.index(spec["family"]), labels.index(spec["predictor"]), METRICS.index(spec["metric"])
        first = pooled[np.isclose(raw["occlusion_fraction"], spec["first"]), f, p, m]
        second = pooled[np.isclose(raw["occlusion_fraction"], spec["second"]), f, p, m]
        result["all"] = two_sample_bootstrap(first, second, boot["replicates"], boot["seed"])
        return result
    if spec["type"] == "condition":
        f, p, m = families.index(spec["family"]), labels.index(spec["predictor"]), METRICS.index(spec["metric"])
        a, b = CONDITION_NAMES.index(spec["first"]), CONDITION_NAMES.index(spec["second"])
        result["all"] = paired_bootstrap(scene_values[:, f, a, p, m] - scene_values[:, f, b, p, m],
                                         boot["replicates"], boot["seed"])
        return result
    for c, condition in enumerate(list(CONDITION_NAMES) + ["all"]):
        values = pooled if condition == "all" else scene_values[:, :, c]
        if spec["type"] == "predictor":
            f, m = families.index(spec["family"]), METRICS.index(spec["metric"])
            d = values[:, f, labels.index(spec["first"]), m] - values[:, f, labels.index(spec["second"]), m]
        elif spec["type"] == "family":
            p, m = labels.index(spec["predictor"]), METRICS.index(spec["metric"])
            d = values[:, families.index(spec["first"]), p, m] - values[:, families.index(spec["second"]), p, m]
        else:  # two metrics of one predictor
            f, p = families.index(spec["family"]), labels.index(spec["predictor"])
            d = values[:, f, p, METRICS.index(spec["first"])] - values[:, f, p, METRICS.index(spec["second"])]
        result[condition] = paired_bootstrap(d, boot["replicates"], boot["seed"])
    return result


# ----------------------------------------------------------------------------- figures and report

def make_figures(output, summary, settings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    labels = list(BASELINES) + list(NET_KINDS) + ["reference_temporal_familiar", "reference_temporal_expanded"]
    colors = ["#bbbbbb", "#999999", "#d4a64a", "#4c9ed9", "#1d4f91", "#7bb662", "#2f7d32"]
    # 1. Region scores by optical condition.
    metrics = ("unseen_brier", "unseen_balanced_brier", "deep_balanced_brier", "unseen_recall")
    fig, axes = plt.subplots(2, len(metrics), figsize=(19, 8), sharex=True)
    for row, family in enumerate(FAMILIES):
        for col, metric in enumerate(metrics):
            ax = axes[row, col]
            for i, label in enumerate(labels):
                values = [summary["by_condition"][family][c][label][metric]["mean"] for c in CONDITION_NAMES]
                values = [np.nan if v is None else v for v in values]
                ax.bar(np.arange(3) + (i - 3) * .12, values, .12, color=colors[i], label=label)
            ax.set_xticks(range(3), CONDITION_NAMES)
            ax.set_title(f"{family}: {metric}")
    handles, names = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, names, loc="lower center", ncol=len(labels), fontsize=9)
    fig.suptitle("Stage 7.2 test: occluded region (deep = beyond any blur leakage), mean over paired scenes")
    fig.tight_layout(rect=(0, .05, 1, .96))
    fig.savefig(output / "unseen_by_condition.png", dpi=140)
    plt.close(fig)
    # 2. Performance as observations arrive.
    for metric, filename in (("unseen_balanced_brier", "observations_curve.png"),
                             ("deep_balanced_brier", "observations_curve_deep.png")):
        fig, axes = plt.subplots(2, 3, figsize=(15, 8), sharex=True)
        for row, family in enumerate(FAMILIES):
            for col, condition in enumerate(CONDITION_NAMES):
                ax = axes[row, col]
                for i, label in enumerate(labels):
                    curve = summary["by_frame"][family][condition][label][metric]
                    ax.plot(range(1, STEPS + 1), [np.nan if v is None else v for v in curve], color=colors[i], label=label)
                ax.set_title(f"{family}, {condition}")
                ax.set_xlabel("frames observed")
                ax.set_ylabel(metric.replace("_", " "))
        handles, names = axes[0, 0].get_legend_handles_labels()
        fig.legend(handles, names, loc="lower center", ncol=len(labels), fontsize=9)
        fig.tight_layout(rect=(0, .05, 1, 1))
        fig.savefig(output / filename, dpi=140)
        plt.close(fig)
    # 3. Occluder width.
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, family in zip(axes, FAMILIES):
        for i, label in enumerate(labels):
            values = [summary["by_occlusion"][family][str(w)][label]["unseen_balanced_brier"]["mean"]
                      for w in TEST_OCCLUSION_FRACTIONS]
            ax.plot(TEST_OCCLUSION_FRACTIONS, [np.nan if v is None else v for v in values], "o-", color=colors[i], label=label)
        ax.set_title(f"{family} (pooled over conditions)")
        ax.set_xlabel("occluder width fraction")
    axes[0].set_ylabel("unseen balanced Brier")
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(output / "occlusion_curve.png", dpi=140)
    plt.close(fig)
    # 4. Reliability on unseen and deep-unseen pixels.
    fig, axes = plt.subplots(2, 2, figsize=(11, 10))
    for row, region in enumerate(("unseen", "deep")):
        for ax, family in zip(axes[row], FAMILIES):
            for i, label in enumerate(labels[1:], start=1):
                entry = summary["calibration"][region][family]["all"][label]
                x = [np.nan if v is None else v for v in entry["bin_mean_prediction"]]
                y = [np.nan if v is None else v for v in entry["bin_frequency"]]
                ax.plot(x, y, "o-", color=colors[i], ms=3, label=f"{label} (ECE {fmt(entry['ece'])})")
            ax.plot([0, 1], [0, 1], "k--", lw=.8)
            ax.set_title(f"{family}: {region}-pixel reliability (conditions pooled)")
            ax.set_xlabel("predicted occupancy")
            ax.set_ylabel("observed frequency")
            ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(output / "reliability.png", dpi=140)
    plt.close(fig)
    make_examples(output, settings)


def make_examples(output, settings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    vis = settings["visualization"]
    data = np.load(output / "examples.npz")
    for scene in vis["scenes"]:
        for shape in vis["shapes"]:
            key = f"scene{scene}_{shape}"
            rows = [("clean truth (evaluator only)", lambda t: data[f"{key}_clean"][t]),
                    ("degraded evidence", lambda t: data[f"{key}_frames"][t]),
                    ("validity mask", lambda t: data[f"{key}_masks"][t])]
            for kind in NET_KINDS:
                p = data[f"{key}_{kind}"]
                rows += [(f"{kind}: p(occupied)", lambda t, p=p: p[t]),
                         (f"{kind}: uncertainty sqrt(p(1-p))", lambda t, p=p: np.sqrt(p[t] * (1 - p[t]))),
                         (f"{kind}: error p - truth", lambda t, p=p: p[t] - data[f"{key}_truth"][t])]
            fig, axes = plt.subplots(len(rows), len(vis["frames"]), figsize=(2.2 * len(vis["frames"]), 2.1 * len(rows)))
            for r, (title, getter) in enumerate(rows):
                for c, t in enumerate(vis["frames"]):
                    image = getter(t)
                    ax = axes[r, c]
                    if image.ndim == 3:
                        ax.imshow(np.clip(image, 0, 1))
                    elif "error" in title:
                        ax.imshow(image, cmap="coolwarm", vmin=-1, vmax=1)
                    else:
                        ax.imshow(image, cmap="gray" if "mask" in title else "viridis", vmin=0, vmax=1 if "uncert" not in title else .5)
                    ax.set_xticks([])
                    ax.set_yticks([])
                    if r == 0:
                        ax.set_title(f"frame {t}", fontsize=9)
                    if c == 0:
                        ax.set_ylabel(title, fontsize=7)
            fig.suptitle(f"Test scene {scene}, {shape}, {vis['condition']} turbidity, model seed {vis['model_seed']} (fixed selection)", fontsize=10)
            fig.tight_layout(rect=(0, 0, 1, .975))
            fig.savefig(output / f"example_{key}.png", dpi=110)
            plt.close(fig)


def fmt(value, digits=4):
    return "n/a" if value is None else f"{value:.{digits}f}"


def interval(entry, digits=4):
    if entry is None or entry.get("mean") is None:
        return "undefined"
    return f"{entry['mean']:+.{digits}f} [{entry['low']:+.{digits}f}, {entry['high']:+.{digits}f}]"


def write_report(output, summary, settings, info):
    labels = list(BASELINES) + list(NET_KINDS) + list(REFERENCES)
    lines = ["# Stage 7.2 executed report — underwater optical perception", "",
             "Numbers are generated from `raw_metrics.npz` by the runner. Interpretation is in",
             "`research/stage_7_2/README.md`. Unseen = pixels inside the missing-data strip.", "",
             f"Test: {settings['test_scenes']} paired scenes × 4 shapes × 3 conditions, seed {settings['test_seed']}. "
             f"Learned seeds averaged per scene ({', '.join(map(str, settings['training']['seeds']))}). "
             "Reference rows are privileged (they know the renderer and the catalog).", ""]
    columns = ("unseen_brier", "unseen_balanced_brier", "unseen_iou", "unseen_recall", "unseen_precision",
               "deep_balanced_brier", "deep_recall", "visible_brier", "visible_iou")
    for family in FAMILIES:
        lines += [f"## {family} shapes", "",
                  "| predictor | condition | unseen Brier | unseen bal. Brier | unseen IoU | unseen recall | unseen precision "
                  "| deep bal. Brier | deep recall | visible Brier | visible IoU |",
                  "|---|---|" + "---:|" * len(columns)]
        for condition in list(CONDITION_NAMES) + ["all"]:
            for label in labels:
                row = summary["by_condition"][family][condition][label]
                lines.append(f"| {label} | {condition} | " + " | ".join(fmt(row[m]["mean"]) for m in columns) + " |")
        lines.append("")
    lines += ["## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)", "",
              "| id | contrast | clean | low | high | all |", "|---|---|---|---|---|---|"]
    for entry in summary["contrasts"]:
        if entry["type"] == "predictor":
            name = f"{entry['first']} − {entry['second']} ({entry['family']}, {entry['metric']})"
        elif entry["type"] == "family":
            name = f"{entry['predictor']}: {entry['first']} − {entry['second']} ({entry['metric']})"
        elif entry["type"] == "metric":
            name = f"{entry['predictor']}: {entry['first']} − {entry['second']} ({entry['family']})"
        else:
            name = f"{entry['predictor']}: {entry['first']} − {entry['second']} ({entry['family']}, {entry['metric']})"
        cells = [interval(entry.get(c)) if c in entry else "" for c in list(CONDITION_NAMES) + ["all"]]
        lines.append(f"| {entry['id']} | {name} | " + " | ".join(cells) + " |")
    lines += ["", "## Calibration (ECE, 15 bins, conditions pooled)", "",
              "| predictor | unseen familiar | unseen held_out | deep familiar | deep held_out |", "|---|---:|---:|---:|---:|"]
    for label in labels:
        lines.append(f"| {label} | " + " | ".join(fmt(summary["calibration"][region][family]["all"][label]["ece"])
                                                  for region in ("unseen", "deep") for family in FAMILIES) + " |")
    lines += ["", "## Learned models: per-seed means (familiar, conditions pooled)", "",
              "| model | seed | unseen Brier | unseen balanced Brier | selected epoch |", "|---|---|---:|---:|---:|"]
    for kind in NET_KINDS:
        for seed, values in summary["per_seed"]["familiar"][kind]["seeds"].items():
            lines.append(f"| {kind} | {seed} | {fmt(values['unseen_brier'])} | {fmt(values['unseen_balanced_brier'])} | "
                         f"{info['selected_epochs'][f'{kind}_s{seed}']} |")
    lines += ["", f"Parameters per network: {info['parameters']}. Device: {info['device']}. "
              f"Optical-intensity logistic weights: {info['intensity_weights']}.",
              f"Protected files verified unchanged: {info['protected']['verified_files']}.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run and verify

def run(output, smoke, resume):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_2") from None
    if output.exists() and not resume:
        raise FileExistsError("output exists; use a new folder (or --resume for an interrupted run)")
    settings = protocol_settings(smoke)
    if not smoke:
        if not PROTOCOL_FILE.exists():
            raise FileNotFoundError("write and freeze the protocol first (--write-protocol)")
        if json.loads(PROTOCOL_FILE.read_text()) != settings:
            raise AssertionError("settings differ from the frozen protocol")
    output.mkdir(parents=True, exist_ok=resume)
    log_path = output / "execution.log"
    check_protected()
    device = pick_device()
    write_json(output / "protocol_used.json", settings)
    write_json(output / "environment.json", {
        "python": platform.python_version(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": None if smoke else sha(PROTOCOL_FILE),
        "source_sha256": {name: sha(ROOT / name) for name in SOURCES}})
    log(f"Stage 7.2 run -> {output} (smoke={smoke}, device={device})", log_path)
    train = familiar_dataset(settings["train_seed"], settings["train_episodes"])
    validation = familiar_dataset(settings["validation_seed"], settings["validation_episodes"])
    dataset_hashes = {name: array_sha256(data["frames"], data["masks"], data["occupancy"])
                      for name, data in (("train", train), ("validation", validation))}
    log(f"generated {len(train['frames'])} training and {len(validation['frames'])} validation episodes", log_path)
    coordinate_prior = train["occupancy"].mean((0, 1))
    intensity_weights = fit_intensity_baseline(train)
    np.savez_compressed(output / "baselines.npz", coordinate_prior=coordinate_prior, intensity_weights=intensity_weights)
    nets, histories = {}, {}
    info = {"selected_epochs": {}, "device": str(device), "intensity_weights": intensity_weights.tolist()}
    for kind in NET_KINDS:
        for seed in settings["training"]["seeds"]:
            model, saved = load_or_train(kind, seed, train, validation, settings, device, output, resume, log_path)
            nets[f"{kind}_s{seed}"] = model
            histories[f"{kind}_s{seed}"] = saved["history"]
            info["selected_epochs"][f"{kind}_s{seed}"] = saved["selected_epoch"]
            info["parameters"] = saved["parameters"]
    write_json(output / "training_history.json", histories)
    del train, validation
    log("evaluating the test scenes once", log_path)
    test_hash = evaluate_test(settings, nets, coordinate_prior, intensity_weights, device, output, log_path)
    write_json(output / "dataset_sha256.json", {**dataset_hashes, "test": test_hash})
    raw = dict(np.load(output / "raw_metrics.npz"))
    summary = summarize(raw, settings)
    write_json(output / "summary.json", summary)
    make_figures(output, summary, settings)
    info["protected"] = check_protected()
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", info)
    write_json(output / "artifact_sha256.json", {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*"))
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log")})
    log("done", log_path)


def verify(output, replay_scenes=2):
    """Read-only checks: hashes, data regeneration, summary reconstruction, checkpoint replay."""
    output = output.resolve()
    settings = json.loads((output / "protocol_used.json").read_text())
    manifest = json.loads((output / "artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(output / name) != digest:
            raise AssertionError(f"artifact changed: {name}")
    environment = json.loads((output / "environment.json").read_text())
    changed = [name for name, digest in environment["source_sha256"].items() if sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"source changed since the run: {changed}")
    if not settings["smoke"] and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("frozen protocol differs from the protocol used")
    raw = dict(np.load(output / "raw_metrics.npz"))
    if summarize(raw, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    hashes = json.loads((output / "dataset_sha256.json").read_text())
    for name, seed, count in (("train", settings["train_seed"], settings["train_episodes"]),
                              ("validation", settings["validation_seed"], settings["validation_episodes"])):
        data = familiar_dataset(seed, count)
        if array_sha256(data["frames"], data["masks"], data["occupancy"]) != hashes[name]:
            raise AssertionError(f"{name} data do not regenerate exactly")
    # Replay learned predictions for the first scenes from the saved checkpoints.
    device = pick_device()
    baselines = np.load(output / "baselines.npz")
    names = list(raw["predictors"])
    templates = standard_templates(TEST_SHAPES)
    pairs = list(itertools.product(range(len(TEST_SHAPES)), range(len(CONDITION_NAMES))))
    familiar_templates = np.stack([templates[n] for n in FAMILIAR_SHAPES])
    largest = 0.
    for name in names:
        if not name.startswith(NET_KINDS):
            continue
        kind, seed = name.rsplit("_s", 1)
        saved = torch.load(output / "checkpoints" / f"{kind}_seed{seed}.pt", map_location="cpu", weights_only=False)
        model = PerceptionNet(temporal=(kind == "temporal"))
        model.load_state_dict(saved["state_dict"])
        model.to(device)
        for scene in range(min(replay_scenes, settings["test_scenes"])):
            draw, episodes = paired_test_scene(settings["test_seed"], scene, templates)
            frames = np.stack([episodes[TEST_SHAPES[s]][1][CONDITION_NAMES[c]].frames for s, c in pairs])
            masks = np.stack([episodes[TEST_SHAPES[s]][1][CONDITION_NAMES[c]].masks for s, c in pairs])
            truths = np.stack([episodes[TEST_SHAPES[s]][0].occupancy for s, c in pairs])
            probs = predict(model, frames, masks, device)
            for k, (s, c) in enumerate(pairs):
                completion = familiar_completion(truths[k], masks[k], familiar_templates)
                diagnostic = (truths[k] & masks[k]).any((1, 2)) & (truths[k] & ~masks[k]).any((1, 2))
                values = sequence_metrics(probs[k], truths[k], masks[k], completion, diagnostic)
                saved_values = raw["metrics"][scene, s, c, names.index(name)]
                brier = [METRICS.index("unseen_brier"), METRICS.index("visible_brier")]
                largest = max(largest, float(np.nanmax(np.abs(values[:, brier] - saved_values[:, brier]))))
    if largest > 1e-4:
        raise AssertionError(f"checkpoint replay differs: max Brier difference {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True, "data_regenerated": True,
              "replay_max_brier_difference": largest, "protected": check_protected()}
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
        verify(args.verify)
    else:
        run(args.output, args.smoke, args.resume)


if __name__ == "__main__":
    main()
