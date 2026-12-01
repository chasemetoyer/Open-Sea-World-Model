"""Stage 7.3: generative underwater imagination (train, evaluate, report, verify).

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_3.py --write-protocol
  .venv/bin/python experiments/stage_7_3.py --output results/stage_7_3/<folder> --train-only   (no test data)
  .venv/bin/python experiments/stage_7_3.py --snapshot-protected                             (after 7.2 closes)
  .venv/bin/python experiments/stage_7_3.py --output results/stage_7_3/<folder> --resume     (test evaluation)
  .venv/bin/python experiments/stage_7_3.py --smoke --output results/stage_7_3/<new smoke folder>
  .venv/bin/python experiments/stage_7_3.py --verify results/stage_7_3/<folder>

Every generator draws K complete object masks per frame from the evidence seen
so far. The run trains the CVAE and the structured catalog model (3 seeds
each), reuses the Stage 7.2 temporal checkpoints read-only for the factorized
and single-reconstruction baselines, evaluates once on the Stage 7.3 test
scenes and writes raw per-frame metrics, summaries, contrasts and figures.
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

import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import (
    CONDITION_NAMES, FAMILIES, TEST_SHAPES, batch_tensors, clean_json, fmt, interval, log, nanmean,
    pick_device, sha, write_json,
)
from src.underwater_benchmark import (
    CARDINAL_VELOCITIES, FAMILIAR_SHAPES, OBJECT_SIZE, RESOLUTION, STEPS, TEST_OCCLUSION_FRACTIONS,
    TEST_SEEDS, TRAIN_SEED, VALIDATION_SEED, array_sha256, familiar_dataset, paired_test_scene,
    standard_templates,
)
from src.underwater_environment import CONDITIONS
from src.underwater_generative import (
    FREE, ImaginationCVAE, SamplingReference, catalog_logits, familiar_state_labels, sample_set_metrics,
    shuffle_across_samples, split_hypothesis, structurally_valid, structured_net,
)
from src.underwater_metrics import CALIBRATION_BINS, calibration_counts, deep_unseen_region, expected_calibration_error, paired_bootstrap
from src.underwater_models import PerceptionNet, parameter_count

PROTOCOL_FILE = ROOT / "research" / "stage_7_3" / "protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_7_3"
MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_3.json"
STAGE_7_2_RUN = ROOT / "results" / "stage_7_2" / "20261128_perception_v1"
SOURCES = ("src/underwater_environment.py", "src/underwater_benchmark.py", "src/underwater_models.py",
           "src/underwater_reference.py", "src/underwater_metrics.py", "src/underwater_generative.py",
           "experiments/stage_7_2.py", "experiments/stage_7_3.py", "tests/test_stage_7_3.py")
PIXELS = RESOLUTION * RESOLUTION
SET_METRICS = ("marginal_brier", "marginal_balanced_brier", "energy_score", "nearest_error", "best_iou",
               "coverage_iou90", "exact_coverage", "diversity")
METRICS = ([f"unseen_{m}" for m in SET_METRICS] + [f"deep_{m}" for m in SET_METRICS]
           + ["visible_diversity", "valid_rate", "analytic_unseen_brier", "log_prob_true",
              "unseen_object_pixels", "deep_object_pixels"])
GENERATORS = ("single_reconstruction", "factorized", "cvae", "cvae_shuffled", "structured",
              "structured_shuffled", "reference_familiar", "reference_expanded")
# Which trained model each generator comes from (references have none).
SOURCE_MODEL = {"single_reconstruction": "temporal", "factorized": "temporal", "cvae": "cvae",
                "cvae_shuffled": "cvae", "structured": "structured", "structured_shuffled": "structured"}
# Prespecified contrasts (first - second), analysed on frames with object pixels in the region.
CONTRASTS = [
    {"id": "H1_coverage", "type": "generator", "first": "cvae", "second": "factorized", "family": "familiar", "metric": "unseen_coverage_iou90"},
    {"id": "H1_energy", "type": "generator", "first": "cvae", "second": "factorized", "family": "familiar", "metric": "unseen_energy_score"},
    {"id": "H1_valid", "type": "generator", "first": "cvae", "second": "factorized", "family": "familiar", "metric": "valid_rate"},
    {"id": "H1_nearest", "type": "generator", "first": "cvae", "second": "factorized", "family": "familiar", "metric": "unseen_nearest_error"},
    {"id": "H2_marginal_identity", "type": "generator", "first": "cvae_shuffled", "second": "cvae", "family": "familiar", "metric": "unseen_marginal_brier"},
    {"id": "H2_coverage", "type": "generator", "first": "cvae_shuffled", "second": "cvae", "family": "familiar", "metric": "unseen_coverage_iou90"},
    {"id": "H2_energy", "type": "generator", "first": "cvae_shuffled", "second": "cvae", "family": "familiar", "metric": "unseen_energy_score"},
    {"id": "H2_valid", "type": "generator", "first": "cvae_shuffled", "second": "cvae", "family": "familiar", "metric": "valid_rate"},
    {"id": "H2_structured_coverage", "type": "generator", "first": "structured_shuffled", "second": "structured", "family": "familiar", "metric": "unseen_coverage_iou90"},
    {"id": "H3_energy_vs_single", "type": "generator", "first": "cvae", "second": "single_reconstruction", "family": "familiar", "metric": "unseen_energy_score"},
    {"id": "H3_deep_energy_vs_single", "type": "generator", "first": "cvae", "second": "single_reconstruction", "family": "familiar", "metric": "deep_energy_score"},
    {"id": "H3_diversity_where", "type": "metric", "first": "unseen_diversity", "second": "visible_diversity", "generator": "cvae", "family": "familiar"},
    {"id": "H4_structured_vs_cvae_coverage", "type": "generator", "first": "structured", "second": "cvae", "family": "familiar", "metric": "unseen_coverage_iou90"},
    {"id": "H4_structured_vs_cvae_energy", "type": "generator", "first": "structured", "second": "cvae", "family": "familiar", "metric": "unseen_energy_score"},
    {"id": "H4_heldout_structured_vs_cvae", "type": "generator", "first": "structured", "second": "cvae", "family": "held_out", "metric": "unseen_best_iou"},
    {"id": "H4_family_cvae", "type": "family", "first": "held_out", "second": "familiar", "generator": "cvae", "metric": "unseen_best_iou"},
    {"id": "H5_reference_gap_energy", "type": "generator", "first": "cvae", "second": "reference_familiar", "family": "familiar", "metric": "unseen_energy_score"},
    {"id": "H5_reference_gap_coverage", "type": "generator", "first": "cvae", "second": "reference_familiar", "family": "familiar", "metric": "unseen_coverage_iou90"},
]


# ----------------------------------------------------------------------------- protocol and protection

def protected_files():
    """Every research file that must not change during Stage 7.3 (all earlier work)."""
    skip = ("research/stage_7/PROGRESS.md", "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json", "research/stage_7/STAGE_7_REPORT.md", "experiments/stage_7_manifest.py", "research/stage_7_3/", "results/stage_7_3/",
            "experiments/stage_7_3.py", "tests/test_stage_7_3.py", "src/underwater_generative.py",
            # later stages: drafts and in-progress runs are not part of the earlier record
            "research/stage_7_4/", "results/stage_7_4/", "experiments/stage_7_4.py", "tests/test_stage_7_4.py",
            "src/underwater_forecast.py", "research/stage_7_5/", "results/stage_7_5/", "experiments/stage_7_5.py",
            "tests/test_stage_7_5.py", "src/underwater_belief.py", "research/stage_7_6/", "results/stage_7_6/",
            "experiments/stage_7_6.py", "tests/test_stage_7_6.py", "src/underwater_discovery.py")
    files = {}
    for folder in ("checkpoints", "data", "experiments", "research", "results", "src", "tests"):
        for path in sorted((ROOT / folder).rglob("*")):
            name = str(path.relative_to(ROOT))
            if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store" \
                    and not name.startswith(skip):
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


def stage_7_2_checkpoints(seeds):
    return {seed: STAGE_7_2_RUN / "checkpoints" / f"temporal_seed{seed}.pt" for seed in seeds}


def protocol_settings(smoke=False):
    settings = {
        "stage": "7.3", "version": 1, "smoke": smoke,
        "train_seed": TRAIN_SEED, "validation_seed": VALIDATION_SEED,
        # 730300 (TEST_SEEDS["7.3"]) was burned: an early smoke run evaluated its first 3 scenes.
        "test_seed": 730310, "burned_test_seeds": {"730300": "first 3 scenes evaluated by an early smoke run (frozen 7.2 models seen)"},
        "train_episodes": 4096, "validation_episodes": 512, "test_scenes": 180,
        "test_shapes": TEST_SHAPES, "test_conditions": {n: asdict(c) for n, c in CONDITIONS.items()},
        "test_occlusion_fractions": TEST_OCCLUSION_FRACTIONS, "samples_per_frame": 32,
        "stage_7_2_temporal": {"run": str(STAGE_7_2_RUN.relative_to(ROOT)), "seeds": [72011, 72012, 72013],
                               "use": "frozen; marginals for factorized and single-reconstruction generators"},
        "cvae": {"seeds": [73011, 73012, 73013], "latent": 16, "width": 32,
                 "architecture": "PerceptionNet encoder + causal ConvGRU memory; Gaussian prior p(z|frames<=t); "
                                 "posterior q(z|frames<=t, true mask) for training only; z broadcast at 8x8",
                 "loss": "per-pixel negative ELBO: (sum over pixels of BCE + beta*KL) / 4096; beta rises linearly 0->1 over the first 2 epochs",
                 "sample": "decoder probability >= 0.5 for one prior draw of z (Probabilistic U-Net convention)",
                 "selection": "lowest validation per-pixel negative ELBO with beta = 1"},
        "structured": {"seeds": [73021, 73022, 73023],
                       "architecture": "temporal PerceptionNet with 24 output maps; logit of top-left (r,c) read at pixel (r+7,c+7)",
                       "catalog": "2 familiar templates (the training support) x 12 cardinal velocities x 50 x 50 positions",
                       "renderer": "supplied template placement (not learned)",
                       "loss": "cross-entropy of the true (template, velocity, position) at every frame",
                       "selection": "lowest validation cross-entropy"},
        "training": {"epochs": 15, "batch_size": 16, "learning_rate": 2e-3, "schedule": "cosine decay to 0",
                     "weight_decay": 1e-4, "gradient_clip": 1.0},
        "generators": {
            "single_reconstruction": "Stage 7.2 temporal p >= 0.5, repeated K times (zero diversity)",
            "factorized": "every pixel independently Bernoulli(p) from the Stage 7.2 temporal marginal",
            "cvae": "K prior draws of z, thresholded decoder", "cvae_shuffled": "CVAE samples, each pixel permuted across samples",
            "structured": "K draws from the learned catalog distribution, rendered", "structured_shuffled": "structured samples, permuted per pixel",
            "reference_familiar": "PRIVILEGED exact posterior over the familiar catalog, sampled",
            "reference_expanded": "PRIVILEGED exact posterior including crescent/chevron templates, sampled"},
        "validity": "one non-empty 4-connected component whose bounding box fits in 15 x 15 (simulator constraints)",
        "metrics": METRICS,
        "analysis_frames": "unseen_* and other metrics: frames with object pixels in the strip; deep_*: frames with object pixels in the deep region",
        "log_prob_true": "log probability of the exact true mask: factorized exact; structured/reference exact (0 outside support); CVAE IWAE lower bound (K=32) under its Bernoulli decoder",
        "bootstrap": {"replicates": 2000, "seed": 730900}, "contrasts": CONTRASTS,
        "visualization": {"scenes": [0, 1], "shapes": ["square", "crescent"], "condition": "high",
                          "frame_rule": "frame with the most hidden object pixels (earliest on ties)", "samples_shown": 8},
    }
    if smoke:
        settings.update(train_episodes=64, validation_episodes=16, test_scenes=3, samples_per_frame=8, test_seed=799730)  # smoke never touches test data
        settings["training"] = dict(settings["training"], epochs=1)
        for key in ("cvae", "structured"):
            settings[key] = dict(settings[key], seeds=settings[key]["seeds"][:1])
        settings["stage_7_2_temporal"] = dict(settings["stage_7_2_temporal"], seeds=[72011])
        settings["bootstrap"] = {"replicates": 50, "seed": 730900}
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    write_json(PROTOCOL_FILE, protocol_settings())
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


def snapshot_protected():
    """Hash all earlier work. Taken after Stage 7.2 closes and before any 7.3 test evaluation."""
    if MANIFEST.exists():
        raise FileExistsError(f"{MANIFEST} is frozen; it is never overwritten")
    write_json(MANIFEST, protected_files())
    print(f"wrote {MANIFEST.name} ({len(json.loads(MANIFEST.read_text()))} files)")


# ----------------------------------------------------------------------------- training

def train_loop(model, loss_fn, validate_fn, count, seed, settings, device, log_path, name):
    """Shared AdamW + cosine loop; keeps the epoch with the lowest validation `selection` score."""
    config = settings["training"]
    optimizer = torch.optim.AdamW(model.parameters(), lr=config["learning_rate"], weight_decay=config["weight_decay"])
    steps_per_epoch = count // config["batch_size"]
    total = steps_per_epoch * config["epochs"]
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: .5 * (1 + np.cos(np.pi * step / total)))
    order_rng = np.random.default_rng(seed)
    history, best, step = [], None, 0
    for epoch in range(config["epochs"]):
        model.train()
        started, losses = time.time(), []
        order = order_rng.permutation(count)
        for i in range(steps_per_epoch):
            index = np.sort(order[i * config["batch_size"]:(i + 1) * config["batch_size"]])
            loss = loss_fn(model, index, (epoch + i / steps_per_epoch))
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), config["gradient_clip"])
            optimizer.step()
            schedule.step()
            losses.append(loss.item())
            step += 1
        scores = validate_fn(model)
        history.append({"epoch": epoch + 1, "train_loss": float(np.mean(losses)), **scores, "seconds": time.time() - started})
        log(f"{name} epoch {epoch + 1}: train {np.mean(losses):.5f} " + " ".join(f"{k} {v:.5f}" for k, v in scores.items()), log_path)
        if best is None or scores["selection"] < best["selection"]:
            best = {"epoch": epoch + 1, "selection": scores["selection"],
                    "state": copy.deepcopy({k: v.cpu() for k, v in model.state_dict().items()})}
    model.load_state_dict(best["state"])
    return history, best


def cvae_terms(model, frames, masks, target, beta):
    logits, kl = model(frames, masks, target[:, :, None])
    reconstruction = F.binary_cross_entropy_with_logits(logits[:, :, 0], target, reduction="none").sum((2, 3)).flatten()
    return (reconstruction + beta * kl).mean() / PIXELS, reconstruction.mean() / PIXELS, kl.mean()


def train_cvae(seed, train, validation, settings, device, log_path):
    torch.manual_seed(seed)
    model = ImaginationCVAE(latent=settings["cvae"]["latent"]).to(device)
    warmup = 2.

    def loss_fn(model, index, epoch_progress):
        frames, masks, target = batch_tensors(train, index, device)
        return cvae_terms(model, frames, masks, target, min(1., epoch_progress / warmup))[0]

    def validate_fn(model):
        model.eval()
        totals = np.zeros(3)
        with torch.no_grad():
            torch.manual_seed(0)
            for start in range(0, len(validation["frames"]), 32):
                frames, masks, target = batch_tensors(validation, slice(start, start + 32), device)
                totals += [float(x) * len(frames) for x in cvae_terms(model, frames, masks, target, 1.)]
        elbo, reconstruction, kl = totals / len(validation["frames"])
        return {"selection": elbo, "val_reconstruction": reconstruction, "val_kl_nats": kl}

    history, best = train_loop(model, loss_fn, validate_fn, len(train["frames"]), seed, settings, device, log_path, f"cvae seed {seed}")
    return model, history, best


def train_structured(seed, train, validation, labels, settings, device, log_path):
    torch.manual_seed(seed)
    model = structured_net().to(device)

    def loss_fn(model, index, epoch_progress):
        frames, masks, _ = batch_tensors(train, index, device)
        logits = catalog_logits(model(frames, masks)).flatten(0, 1)
        return F.cross_entropy(logits, torch.from_numpy(labels["train"][index]).to(device).flatten())

    def validate_fn(model):
        model.eval()
        total = 0.
        with torch.no_grad():
            for start in range(0, len(validation["frames"]), 32):
                frames, masks, _ = batch_tensors(validation, slice(start, start + 32), device)
                logits = catalog_logits(model(frames, masks)).flatten(0, 1)
                target = torch.from_numpy(labels["validation"][start:start + 32]).to(device).flatten()
                total += float(F.cross_entropy(logits, target, reduction="sum"))
        return {"selection": total / labels["validation"].size}

    history, best = train_loop(model, loss_fn, validate_fn, len(train["frames"]), seed, settings, device, log_path, f"structured seed {seed}")
    return model, history, best


def load_or_train(kind, seed, data, settings, device, output, resume, log_path):
    path = output / "checkpoints" / f"{kind}_seed{seed}.pt"
    model = ImaginationCVAE(latent=settings["cvae"]["latent"]) if kind == "cvae" else structured_net()
    if resume and path.exists():
        saved = torch.load(path, map_location="cpu", weights_only=False)
        model.load_state_dict(saved["state_dict"])
        log(f"loaded {path.name} (selected epoch {saved['selected_epoch']})", log_path)
        return model.to(device), saved
    if kind == "cvae":
        model, history, best = train_cvae(seed, data["train"], data["validation"], settings, device, log_path)
    else:
        model, history, best = train_structured(seed, data["train"], data["validation"], data["labels"], settings, device, log_path)
    saved = {"state_dict": best["state"], "kind": kind, "seed": seed, "selected_epoch": best["epoch"],
             "selected_validation_score": best["selection"], "history": history, "parameters": parameter_count(model)}
    path.parent.mkdir(exist_ok=True)
    torch.save(saved, path)
    return model, saved


def load_stage_7_2_temporal(seed, device):
    saved = torch.load(stage_7_2_checkpoints([seed])[seed], map_location="cpu", weights_only=False)
    model = PerceptionNet(temporal=True)
    model.load_state_dict(saved["state_dict"])
    return model.to(device).eval()


# ----------------------------------------------------------------------------- evaluation

def generator_of(instance):
    """'cvae_shuffled_s73011' -> 'cvae_shuffled'; 'reference_familiar' -> 'reference_familiar'."""
    base, _, seed = instance.rpartition("_s")
    return base if seed.isdigit() else instance


def gallery_instances(settings):
    """Instances shown in the sample gallery: first seed of each learned generator, plus references."""
    first = {"temporal": settings["stage_7_2_temporal"]["seeds"][0], "cvae": settings["cvae"]["seeds"][0],
             "structured": settings["structured"]["seeds"][0]}
    return [f"{g}_s{first[SOURCE_MODEL[g]]}" if g in SOURCE_MODEL else g for g in GENERATORS]


def generator_instances(settings):
    names = []
    for generator in GENERATORS:
        source = SOURCE_MODEL.get(generator)
        if source is None:
            names.append(generator)
            continue
        seeds = settings["stage_7_2_temporal"]["seeds"] if source == "temporal" else settings[source]["seeds"]
        names += [f"{generator}_s{seed}" for seed in seeds]
    return names


def render_catalog(indices, templates):
    """Masks [N,H,W] for catalog indices [N] (familiar templates placed at their positions)."""
    device = templates.device
    template, _, row, col = (torch.from_numpy(a).to(device) for a in split_hypothesis(indices.cpu().numpy()))
    onehot = torch.zeros((len(indices), templates.shape[0], FREE, FREE), device=device)
    onehot[torch.arange(len(indices), device=device), template, row, col] = 1.
    return F.conv_transpose2d(onehot, templates[:, None]).squeeze(1) > .5


def catalog_marginal(probabilities, templates):
    """Pixel occupancy [N,H,W] from catalog probabilities [N, 24*50*50] (velocity summed out)."""
    mass = probabilities.view(len(probabilities), templates.shape[0], len(CARDINAL_VELOCITIES), FREE, FREE).sum(2)
    return F.conv_transpose2d(mass, templates[:, None]).squeeze(1)


def scene_evaluation(scene, settings, models, references, device):
    """Metrics [shape, condition, instance, frame, metric] and calibration counts for one test scene."""
    count = settings["samples_per_frame"]
    templates_np = standard_templates(TEST_SHAPES)
    familiar_t = torch.from_numpy(np.stack([templates_np[n] for n in FAMILIAR_SHAPES]).astype(np.float32)).to(device)
    pairs = list(itertools.product(range(len(TEST_SHAPES)), range(len(CONDITION_NAMES))))
    draw, episodes = paired_test_scene(settings["test_seed"], scene, templates_np)
    frames = np.stack([episodes[TEST_SHAPES[s]][1][CONDITION_NAMES[c]].frames for s, c in pairs])
    masks = np.stack([episodes[TEST_SHAPES[s]][1][CONDITION_NAMES[c]].masks for s, c in pairs])
    truths = np.stack([episodes[TEST_SHAPES[s]][0].occupancy for s, c in pairs])
    deep = np.stack([deep_unseen_region(m) for m in masks])
    # True familiar catalog position of each frame (None for held-out shapes).
    true_position = np.array([[(s, st.row * FREE + st.col) for st in episodes[TEST_SHAPES[s]][0].states] for s, c in pairs])
    n = len(pairs) * STEPS
    f_t = torch.from_numpy(frames).to(device)
    m_t = torch.from_numpy(masks).to(device)
    truth_t = torch.from_numpy(truths).to(device).flatten(0, 1)
    generator = torch.Generator().manual_seed(731000 + scene)
    rng = np.random.default_rng([731000, scene])
    samples, marginals, log_probs = {}, {}, {}
    with torch.no_grad():
        for seed in settings["stage_7_2_temporal"]["seeds"]:
            p = torch.sigmoid(models[f"temporal_s{seed}"](f_t, m_t)[:, :, 0]).flatten(0, 1)
            samples[f"single_reconstruction_s{seed}"] = (p >= .5)[:, None].expand(-1, count, -1, -1)
            noise = torch.rand((n, count) + p.shape[1:], generator=generator).to(device)
            samples[f"factorized_s{seed}"] = noise < p[:, None]
            marginals[f"single_reconstruction_s{seed}"] = (p >= .5).float()  # a point mass on one mask
            marginals[f"factorized_s{seed}"] = p
            clipped = p.clamp(1e-6, 1 - 1e-6)
            log_probs[f"factorized_s{seed}"] = torch.where(truth_t, clipped.log(), (1 - clipped).log()).sum((1, 2))
        for seed in settings["cvae"]["seeds"]:
            model = models[f"cvae_s{seed}"]
            probs = model.sample(f_t, m_t, count, generator)[:, :, :, 0].flatten(0, 1)
            samples[f"cvae_s{seed}"] = probs >= .5
            samples[f"cvae_shuffled_s{seed}"] = shuffle_across_samples(samples[f"cvae_s{seed}"], generator)
            marginals[f"cvae_s{seed}"] = marginals[f"cvae_shuffled_s{seed}"] = probs.mean(1)
            log_probs[f"cvae_s{seed}"] = model.importance_log_likelihood(
                f_t, m_t, torch.from_numpy(truths).to(device).float()[:, :, None], count, generator).flatten()
        for seed in settings["structured"]["seeds"]:
            probabilities = torch.softmax(catalog_logits(models[f"structured_s{seed}"](f_t, m_t)).flatten(0, 1), 1)
            chosen = torch.multinomial(probabilities.cpu(), count, replacement=True, generator=generator)
            samples[f"structured_s{seed}"] = render_catalog(chosen.flatten().to(device), familiar_t).view(n, count, RESOLUTION, RESOLUTION)
            samples[f"structured_shuffled_s{seed}"] = shuffle_across_samples(samples[f"structured_s{seed}"], generator)
            marginals[f"structured_s{seed}"] = marginals[f"structured_shuffled_s{seed}"] = catalog_marginal(probabilities, familiar_t)
            mass = probabilities.view(n, len(FAMILIAR_SHAPES), len(CARDINAL_VELOCITIES), FREE * FREE).sum(2).cpu().double().numpy()
            with np.errstate(divide="ignore"):  # log(0) = -inf marks zero support
                values = [np.log(mass[i, j, position]) if j < len(FAMILIAR_SHAPES) else -np.inf
                          for i, (j, position) in enumerate(true_position.reshape(-1, 2))]
            log_probs[f"structured_s{seed}"] = torch.tensor(values, dtype=torch.float32, device=device)
    for label, size in (("reference_familiar", 2), ("reference_expanded", 4)):
        samples[label] = torch.zeros((n, count, RESOLUTION, RESOLUTION), dtype=torch.bool, device=device)
        marginals[label] = torch.zeros((n, RESOLUTION, RESOLUTION), device=device)
        log_probs[label] = torch.zeros(n, device=device)
    for k, (s, c) in enumerate(pairs):
        reference = references[CONDITION_NAMES[c]]
        masses = reference.posterior_masses(frames[k], masks[k], (2, 4))
        for label, size in (("reference_familiar", 2), ("reference_expanded", 4)):
            rows = slice(k * STEPS, (k + 1) * STEPS)
            samples[label][rows] = torch.from_numpy(reference.samples_from_masses(masses[size], count, rng)).to(device)
            marginals[label][rows] = torch.from_numpy(np.stack([reference.occupancy(masses[size][t]) for t in range(STEPS)])).float().to(device)
            with np.errstate(divide="ignore"):  # log(0) = -inf marks zero support
                values = [np.log(masses[size][t, j, position]) if j < size else -np.inf
                          for t, (j, position) in enumerate(true_position[k])]
            log_probs[label][rows] = torch.tensor(values, dtype=torch.float32, device=device)
    unseen_t = ~m_t.flatten(0, 1)
    deep_t = torch.from_numpy(deep).to(device).flatten(0, 1)
    visible_t = m_t.flatten(0, 1)
    names = generator_instances(settings)
    out = np.full((len(TEST_SHAPES), len(CONDITION_NAMES), len(names), STEPS, len(METRICS)), np.nan, dtype=np.float32)
    calibration = np.zeros((len(TEST_SHAPES), len(CONDITION_NAMES), len(names), CALIBRATION_BINS, 3))
    for g, name in enumerate(names):
        rows = {}
        for prefix, region in (("unseen", unseen_t), ("deep", deep_t)):
            for metric, values in sample_set_metrics(samples[name], truth_t, region).items():
                rows[f"{prefix}_{metric}"] = values
        rows["visible_diversity"] = sample_set_metrics(samples[name], truth_t, visible_t)["diversity"]
        rows["valid_rate"] = structurally_valid(samples[name].flatten(0, 1)).view(n, count).float().mean(1)
        squared = (marginals[name] - truth_t.float()) ** 2
        rows["analytic_unseen_brier"] = (squared * unseen_t).sum((1, 2)) / unseen_t.sum((1, 2)).clamp(min=1)
        rows["log_prob_true"] = log_probs.get(name, torch.full((n,), float("nan"), device=device))
        rows["unseen_object_pixels"] = (truth_t & unseen_t).sum((1, 2)).float()
        rows["deep_object_pixels"] = (truth_t & deep_t).sum((1, 2)).float()
        table = torch.stack([rows[m].float() for m in METRICS], 1).cpu().numpy().reshape(len(pairs), STEPS, len(METRICS))
        frequency = samples[name].float().mean(1).cpu().numpy().reshape(len(pairs), STEPS, RESOLUTION, RESOLUTION)
        for k, (s, c) in enumerate(pairs):
            out[s, c, g] = table[k]
            calibration[s, c, g] = calibration_counts(frequency[k], truths[k], ~masks[k])
    gallery = {"frames": frames, "masks": masks, "truths": truths,
               "clean": np.stack([episodes[TEST_SHAPES[s]][0].clean_rgb for s, c in pairs]),
               "samples": {name: samples[name].cpu().numpy().reshape(len(pairs), STEPS, count, RESOLUTION, RESOLUTION)
                           for name in gallery_instances(settings)}}
    return out, calibration, draw, gallery, array_sha256(frames, masks, truths)


def build_references():
    templates = standard_templates(TEST_SHAPES)
    return {c: SamplingReference(templates, config) for c, config in CONDITIONS.items()}


def evaluate_test(settings, models, device, output, log_path):
    names = generator_instances(settings)
    scenes = settings["test_scenes"]
    log("building privileged references", log_path)
    references = build_references()
    metrics = np.full((scenes, len(TEST_SHAPES), len(CONDITION_NAMES), len(names), STEPS, len(METRICS)), np.nan, dtype=np.float32)
    calibration = np.zeros((len(TEST_SHAPES), len(CONDITION_NAMES), len(names), CALIBRATION_BINS, 3))
    occlusion = np.zeros(scenes)
    digest = hashlib.sha256()
    vis = settings["visualization"]
    examples = {}
    started = time.time()
    pairs = list(itertools.product(range(len(TEST_SHAPES)), range(len(CONDITION_NAMES))))
    for scene in range(scenes):
        values, counts, draw, gallery, data_hash = scene_evaluation(scene, settings, models, references, device)
        metrics[scene] = values
        calibration += counts
        occlusion[scene] = draw.occlusion_fraction
        digest.update(data_hash.encode())
        if scene in vis["scenes"]:
            for k, (s, c) in enumerate(pairs):
                if TEST_SHAPES[s] in vis["shapes"] and CONDITION_NAMES[c] == vis["condition"]:
                    hidden = (gallery["truths"][k] & ~gallery["masks"][k]).sum((1, 2))
                    t = int(np.argmax(hidden))
                    key = f"scene{scene}_{TEST_SHAPES[s]}"
                    examples[f"{key}_frame"] = np.array(t)
                    for field in ("frames", "masks", "truths", "clean"):
                        examples[f"{key}_{field}"] = gallery[field][k, t]
                    for name, array in gallery["samples"].items():
                        examples[f"{key}_{name}"] = array[k, t, :vis["samples_shown"]]
        if scene % 10 == 0 or scene == scenes - 1:
            log(f"evaluated scene {scene + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    np.savez_compressed(output / "raw_metrics.npz", metrics=metrics, calibration=calibration, occlusion_fraction=occlusion,
                        generators=np.array(names), metric_names=np.array(METRICS), shapes=np.array(TEST_SHAPES),
                        conditions=np.array(CONDITION_NAMES))
    examples["gallery_names"] = np.array(gallery_instances(settings))
    np.savez_compressed(output / "examples.npz", **examples)
    return digest.hexdigest()


# ----------------------------------------------------------------------------- statistics

def analysis_values(raw, settings):
    """Scene-level values [scene, family, condition, generator, metric] (seeds averaged).

    Each metric is averaged over its analysis frames: frames with object pixels in
    the strip (deep_* metrics: in the deep region). log_prob_true is split into a
    zero-support rate and a mean over finite values.
    """
    values = raw["metrics"].astype(np.float64)
    unseen_frames = values[..., METRICS.index("unseen_object_pixels")] > 0
    deep_frames = values[..., METRICS.index("deep_object_pixels")] > 0
    log_prob = values[..., METRICS.index("log_prob_true")]
    columns = {}
    for m, metric in enumerate(METRICS):
        if metric == "log_prob_true":
            continue
        chosen = deep_frames if metric.startswith("deep_") else unseen_frames
        columns[metric] = np.where(chosen, values[..., m], np.nan)
    columns["zero_support_rate"] = np.where(unseen_frames & ~np.isnan(log_prob), np.isneginf(log_prob).astype(float), np.nan)
    columns["log_prob_true_finite"] = np.where(unseen_frames & np.isfinite(log_prob), log_prob, np.nan)
    for metric in ("unseen_energy_score", "unseen_marginal_brier", "valid_rate"):
        columns[f"{metric}_all_frames"] = values[..., METRICS.index(metric)]
    labels = list(columns)
    stacked = np.stack([columns[label] for label in labels], -1)  # [scene, shape, cond, instance, frame, metric]
    per_sequence = nanmean(stacked, axis=4)
    shapes = list(raw["shapes"])
    family = np.stack([nanmean(per_sequence[:, [shapes.index(s) for s in members]], axis=1) for members in FAMILIES.values()], 1)
    names = list(raw["generators"])
    generator_columns = []
    for generator in GENERATORS:
        members = [i for i, name in enumerate(names) if generator_of(name) == generator]
        generator_columns.append(nanmean(family[:, :, :, members], axis=3))
    return np.stack(generator_columns, 3), labels, family, names


def summarize(raw, settings):
    values, labels, seed_values, names = analysis_values(raw, settings)
    pooled = nanmean(values, axis=2)
    summary = {"metric_labels": labels, "by_condition": {}, "by_occlusion": {}, "per_seed": {}, "calibration": {}, "contrasts": []}
    for f, family in enumerate(FAMILIES):
        summary["by_condition"][family] = {}
        for c, condition in enumerate(list(CONDITION_NAMES) + ["all"]):
            table = pooled[:, f] if condition == "all" else values[:, f, c]
            summary["by_condition"][family][condition] = {
                generator: {label: summary_entry(table[:, g, m]) for m, label in enumerate(labels)}
                for g, generator in enumerate(GENERATORS)}
        summary["by_occlusion"][family] = {}
        for fraction in TEST_OCCLUSION_FRACTIONS:
            chosen = np.isclose(raw["occlusion_fraction"], fraction)
            summary["by_occlusion"][family][str(fraction)] = {
                generator: {label: summary_entry(pooled[chosen, f, g, m]) for m, label in enumerate(labels)}
                for g, generator in enumerate(GENERATORS)}
        summary["per_seed"][family] = {}
        for g, name in enumerate(names):
            if generator_of(name) != name:  # learned generators: one entry per training seed
                summary["per_seed"][family][name] = {label: summary_entry(nanmean(seed_values[:, f, :, g, m], axis=1))["mean"]
                                                     for m, label in enumerate(labels)}
        shapes = list(raw["shapes"])
        counts = raw["calibration"][[shapes.index(s) for s in FAMILIES[family]]].sum((0, 1))
        summary["calibration"][family] = {
            generator: float(np.mean([expected_calibration_error(counts[i]) for i, name in enumerate(names)
                                      if generator_of(name) == generator]))
            for generator in GENERATORS}
    for spec in CONTRASTS:
        summary["contrasts"].append(contrast_result(spec, values, pooled, labels, settings))
    return clean_json(summary)


def summary_entry(column):
    finite = np.isfinite(column)
    return {"mean": float(column[finite].mean()) if finite.any() else None, "scenes": int(finite.sum())}


def contrast_result(spec, values, pooled, labels, settings):
    boot = settings["bootstrap"]
    families = list(FAMILIES)
    result = dict(spec)
    for c, condition in enumerate(list(CONDITION_NAMES) + ["all"]):
        table = pooled if condition == "all" else values[:, :, c]
        if spec["type"] == "generator":
            f, m = families.index(spec["family"]), labels.index(spec["metric"])
            d = table[:, f, GENERATORS.index(spec["first"]), m] - table[:, f, GENERATORS.index(spec["second"]), m]
        elif spec["type"] == "family":
            g, m = GENERATORS.index(spec["generator"]), labels.index(spec["metric"])
            d = table[:, families.index(spec["first"]), g, m] - table[:, families.index(spec["second"]), g, m]
        else:
            f, g = families.index(spec["family"]), GENERATORS.index(spec["generator"])
            d = table[:, f, g, labels.index(spec["first"])] - table[:, f, g, labels.index(spec["second"])]
        result[condition] = paired_bootstrap(d, boot["replicates"], boot["seed"])
    return result


# ----------------------------------------------------------------------------- figures and report

def make_figures(output, summary, settings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = dict(zip(GENERATORS, ["#999999", "#d4a64a", "#1d4f91", "#8fb3e0", "#b5452f", "#e3a99c", "#2f7d32", "#7bb662"]))
    panels = ("unseen_marginal_brier", "unseen_energy_score", "unseen_coverage_iou90", "unseen_nearest_error",
              "unseen_diversity", "valid_rate", "deep_energy_score", "deep_coverage_iou90")
    fig, axes = plt.subplots(2, len(panels), figsize=(4 * len(panels), 8))
    for row, family in enumerate(FAMILIES):
        for col, metric in enumerate(panels):
            ax = axes[row, col]
            for i, generator in enumerate(GENERATORS):
                heights = [summary["by_condition"][family][c][generator][metric]["mean"] for c in CONDITION_NAMES]
                ax.bar(np.arange(3) + (i - 3.5) * .1, [np.nan if v is None else v for v in heights], .1,
                       color=colors[generator], label=generator)
            ax.set_xticks(range(3), CONDITION_NAMES)
            ax.set_title(f"{family}: {metric}", fontsize=9)
    handles, names = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, names, loc="lower center", ncol=len(GENERATORS), fontsize=9)
    fig.suptitle("Stage 7.3 test: K-sample hypothesis sets on frames with hidden object pixels (references are privileged)")
    fig.tight_layout(rect=(0, .05, 1, .96))
    fig.savefig(output / "generator_comparison.png", dpi=120)
    plt.close(fig)
    make_gallery(output, settings)


def make_gallery(output, settings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    vis = settings["visualization"]
    data = np.load(output / "examples.npz")
    shown = vis["samples_shown"]
    for scene in vis["scenes"]:
        for shape in vis["shapes"]:
            key = f"scene{scene}_{shape}"
            names = [str(name) for name in data["gallery_names"]]
            fig, axes = plt.subplots(len(names) + 1, shown + 1, figsize=(1.6 * (shown + 1), 1.7 * (len(names) + 1)))
            for ax in axes.ravel():
                ax.set_xticks([])
                ax.set_yticks([])
            axes[0, 0].imshow(np.clip(data[f"{key}_clean"], 0, 1))
            axes[0, 0].set_title("clean truth*", fontsize=7)
            axes[0, 1].imshow(np.clip(data[f"{key}_frames"], 0, 1))
            axes[0, 1].set_title("evidence", fontsize=7)
            axes[0, 2].imshow(data[f"{key}_masks"], cmap="gray", vmin=0, vmax=1)
            axes[0, 2].set_title("validity", fontsize=7)
            axes[0, 3].imshow(data[f"{key}_truths"], cmap="gray", vmin=0, vmax=1)
            axes[0, 3].set_title("true occupancy*", fontsize=7)
            for row, name in enumerate(names, start=1):
                stack = data[f"{key}_{name}"]
                for k in range(shown):
                    axes[row, k].imshow(stack[k], cmap="gray", vmin=0, vmax=1)
                axes[row, shown].imshow(stack.mean(0), cmap="viridis", vmin=0, vmax=1)
                axes[row, 0].set_ylabel(name, fontsize=6)
            axes[1, shown].set_title(f"mean of {shown}", fontsize=7)
            fig.suptitle(f"Scene {scene}, {shape}, {vis['condition']} turbidity, frame {int(data[f'{key}_frame'])} "
                         "(rule fixed in advance). *evaluator only", fontsize=9)
            fig.tight_layout(rect=(0, 0, 1, .97))
            fig.savefig(output / f"samples_{key}.png", dpi=110)
            plt.close(fig)


def write_report(output, summary, settings, info):
    columns = ("unseen_marginal_brier", "unseen_energy_score", "unseen_coverage_iou90", "unseen_best_iou",
               "unseen_nearest_error", "unseen_diversity", "visible_diversity", "valid_rate",
               "deep_energy_score", "deep_coverage_iou90")
    lines = ["# Stage 7.3 executed report — generative underwater imagination", "",
             "Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_3/README.md`. Each generator draws "
             f"K = {settings['samples_per_frame']} masks per frame. Means are over frames with hidden object pixels "
             "(deep_*: object pixels in the deep region), then scenes. Reference rows are privileged.", ""]
    for family in FAMILIES:
        lines += [f"## {family} shapes", "", "| generator | condition | " + " | ".join(columns) + " |",
                  "|---|---|" + "---:|" * len(columns)]
        for condition in list(CONDITION_NAMES) + ["all"]:
            for generator in GENERATORS:
                row = summary["by_condition"][family][condition][generator]
                lines.append(f"| {generator} | {condition} | " + " | ".join(fmt(row[m]["mean"]) for m in columns) + " |")
        lines.append("")
    lines += ["## Probability of the exact true mask (conditions pooled)", "",
              "| generator | family | zero-support rate | mean finite log p (nats) | note |", "|---|---|---:|---:|---|"]
    for family in FAMILIES:
        for generator in ("factorized", "cvae", "structured", "reference_familiar", "reference_expanded"):
            row = summary["by_condition"][family]["all"][generator]
            note = "IWAE lower bound, Bernoulli decoder" if generator == "cvae" else "exact"
            lines.append(f"| {generator} | {family} | {fmt(row['zero_support_rate']['mean'])} | "
                         f"{fmt(row['log_prob_true_finite']['mean'], 2)} | {note} |")
    lines += ["", "## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)", "",
              "| id | contrast | clean | low | high | all |", "|---|---|---|---|---|---|"]
    for entry in summary["contrasts"]:
        what = entry.get("metric") or f"{entry['first']} − {entry['second']}"
        if entry["type"] == "generator":
            name = f"{entry['first']} − {entry['second']} ({entry['family']}, {entry['metric']})"
        elif entry["type"] == "family":
            name = f"{entry['generator']}: {entry['first']} − {entry['second']} ({what})"
        else:
            name = f"{entry['generator']}: {entry['first']} − {entry['second']} ({entry['family']})"
        lines.append(f"| {entry['id']} | {name} | " + " | ".join(interval(entry[c]) for c in list(CONDITION_NAMES) + ["all"]) + " |")
    lines += ["", "## Unseen-pixel calibration of sample frequencies (ECE, conditions pooled)", "",
              "| generator | familiar | held_out |", "|---|---:|---:|"]
    for generator in GENERATORS:
        lines.append(f"| {generator} | {fmt(summary['calibration']['familiar'][generator])} | {fmt(summary['calibration']['held_out'][generator])} |")
    lines += ["", "## Training", "", "| model | seed | selected epoch | validation score at selection |", "|---|---|---:|---:|"]
    for name, entry in info["training"].items():
        lines.append(f"| {entry['kind']} | {entry['seed']} | {entry['selected_epoch']} | {entry['score']:.6f} |")
    lines += ["", f"Parameters: {info['parameters']}. Device: {info['device']}. "
              f"Protected files verified unchanged: {info['protected']['verified_files']}.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run and verify

def prepare_data(settings):
    data = {"train": familiar_dataset(settings["train_seed"], settings["train_episodes"]),
            "validation": familiar_dataset(settings["validation_seed"], settings["validation_episodes"])}
    data["labels"] = {"train": familiar_state_labels(settings["train_seed"], settings["train_episodes"]),
                      "validation": familiar_state_labels(settings["validation_seed"], settings["validation_episodes"])}
    return data


def load_all_models(settings, output, device, resume, data, log_path, train_only=False):
    models, info = {}, {"training": {}, "parameters": {}}
    if not train_only:  # Stage 7.2 checkpoints are only needed for test evaluation
        for seed in settings["stage_7_2_temporal"]["seeds"]:
            models[f"temporal_s{seed}"] = load_stage_7_2_temporal(seed, device)
    for kind in ("cvae", "structured"):
        for seed in settings[kind]["seeds"]:
            model, saved = load_or_train(kind, seed, data, settings, device, output, resume, log_path)
            models[f"{kind}_s{seed}"] = model.eval()
            info["training"][f"{kind}_s{seed}"] = {"kind": kind, "seed": seed, "selected_epoch": saved["selected_epoch"],
                                                   "score": saved["selected_validation_score"]}
            info["parameters"][kind] = saved["parameters"]
    return models, info


def run(output, smoke, resume, train_only=False):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_3") from None
    if output.exists() and not resume:
        raise FileExistsError("output exists; use a new folder (or --resume)")
    settings = protocol_settings(smoke)
    if not smoke and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("settings differ from the frozen protocol")
    protected = check_protected() if MANIFEST.exists() else None
    if not smoke and not train_only and protected is None:
        raise FileNotFoundError("take the protected-file snapshot before test evaluation (--snapshot-protected)")
    output.mkdir(parents=True, exist_ok=resume or train_only)
    log_path = output / "execution.log"
    device = pick_device()
    environment = {
        "python": platform.python_version(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": None if smoke else sha(PROTOCOL_FILE),
        "source_sha256": {name: sha(ROOT / name) for name in SOURCES}}
    if train_only:
        # Training uses only training/validation data, so it may start before Stage 7.2 closes.
        write_json(output / "environment_training.json", environment)
    else:
        write_json(output / "protocol_used.json", settings)
        checkpoints = stage_7_2_checkpoints(settings["stage_7_2_temporal"]["seeds"])
        environment["stage_7_2_checkpoint_sha256"] = {str(p.relative_to(ROOT)): sha(p) for p in checkpoints.values()}
        write_json(output / "environment.json", environment)
    log(f"Stage 7.3 run -> {output} (smoke={smoke}, train_only={train_only}, device={device})", log_path)
    data = prepare_data(settings)
    hashes = {name: array_sha256(data[name]["frames"], data[name]["masks"], data[name]["occupancy"], data["labels"][name])
              for name in ("train", "validation")}
    log("generated familiar training/validation data and catalog labels", log_path)
    models, info = load_all_models(settings, output, device, resume, data, log_path, train_only)
    if train_only:
        log("training finished; test evaluation runs later with --resume", log_path)
        return
    write_json(output / "training_history.json", {name: torch.load(output / "checkpoints" / f"{e['kind']}_seed{e['seed']}.pt",
               map_location="cpu", weights_only=False)["history"] for name, e in info["training"].items()})
    del data
    info["device"] = str(device)
    log("evaluating the test scenes once", log_path)
    hashes["test"] = evaluate_test(settings, models, device, output, log_path)
    write_json(output / "dataset_sha256.json", hashes)
    summary = summarize(dict(np.load(output / "raw_metrics.npz")), settings)
    write_json(output / "summary.json", summary)
    make_figures(output, summary, settings)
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
    for name, digest in {**environment["source_sha256"], **environment["stage_7_2_checkpoint_sha256"]}.items():
        if sha(ROOT / name) != digest:
            raise AssertionError(f"source or Stage 7.2 checkpoint changed: {name}")
    if not settings["smoke"] and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("frozen protocol differs from the protocol used")
    raw = dict(np.load(output / "raw_metrics.npz"))
    if summarize(raw, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    hashes = json.loads((output / "dataset_sha256.json").read_text())
    data = prepare_data(settings)
    for name in ("train", "validation"):
        if array_sha256(data[name]["frames"], data[name]["masks"], data[name]["occupancy"], data["labels"][name]) != hashes[name]:
            raise AssertionError(f"{name} data do not regenerate exactly")
    del data
    device = pick_device()
    models = {f"temporal_s{seed}": load_stage_7_2_temporal(seed, device) for seed in settings["stage_7_2_temporal"]["seeds"]}
    for kind in ("cvae", "structured"):
        for seed in settings[kind]["seeds"]:
            saved = torch.load(output / "checkpoints" / f"{kind}_seed{seed}.pt", map_location="cpu", weights_only=False)
            model = ImaginationCVAE(latent=settings["cvae"]["latent"]) if kind == "cvae" else structured_net()
            model.load_state_dict(saved["state_dict"])
            models[f"{kind}_s{seed}"] = model.to(device).eval()
    replay = scene_evaluation(0, settings, models, build_references(), device)[0]
    saved = raw["metrics"][0]
    both = np.isfinite(replay) & np.isfinite(saved)
    if not np.array_equal(np.isfinite(replay), np.isfinite(saved)) or np.abs(replay[both] - saved[both]).max() > 1e-4:
        raise AssertionError("replay of test scene 0 differs from the saved raw metrics")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True, "data_regenerated": True,
              "scene_0_replay_max_difference": float(np.abs(replay[both] - saved[both]).max()),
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
    parser.add_argument("--train-only", action="store_true", help="train and save checkpoints; no test data touched")
    args = parser.parse_args()
    if args.write_protocol:
        write_protocol()
    elif args.snapshot_protected:
        snapshot_protected()
    elif args.verify:
        verify(args.verify)
    else:
        run(args.output, args.smoke, args.resume, args.train_only)


if __name__ == "__main__":
    main()
