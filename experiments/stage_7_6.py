"""Stage 7.6: unfamiliar underwater object discovery (evaluate, report, verify).

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_6.py --write-protocol
  .venv/bin/python experiments/stage_7_6.py --output results/stage_7_6/<new folder>
  .venv/bin/python experiments/stage_7_6.py --smoke --output results/stage_7_6/<new smoke folder>
  .venv/bin/python experiments/stage_7_6.py --verify results/stage_7_6/<folder>

No model is trained or selected here. Frozen Stage 7.2-7.4 checkpoints are
evaluated on paired shifted families (size, geometry, motion, combined) and on
the frozen confirmatory polygons, against privileged family-aware oracles.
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import clean_json, fmt, interval, log, nanmean, pick_device, sha, write_json
from experiments.stage_7_3 import catalog_marginal
from src.underwater_belief import TrajectoryCatalog, exact_posterior, learned_evidence
from src.underwater_benchmark import (
    CARDINAL_VELOCITIES, DIAGONAL_VELOCITIES, FAMILIAR_SHAPES, STEPS, TEST_SEEDS, array_sha256, frozen_polygon_family,
)
from src.underwater_discovery import (
    EXPLORATORY_FAMILIES, auroc, confirmatory_families, evidence_misfit, family_template, familiar_likeness, shifted_scene,
)
from src.underwater_environment import CONDITIONS, shape_mask
from src.underwater_forecast import HORIZONS, TrajectoryReference, roll_states, trajectory_set_metrics
from src.underwater_generative import (
    FREE, ImaginationCVAE, catalog_logits, place_templates, sample_set_metrics, structured_net, structurally_valid,
)
from src.underwater_metrics import deep_unseen_region, familiar_completion, paired_bootstrap, region_scores, thresholded_iou
from src.underwater_models import PerceptionNet

PROTOCOL_FILE = ROOT / "research" / "stage_7_6" / "protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_7_6"
MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_6.json"
SOURCES = ("src/underwater_environment.py", "src/underwater_benchmark.py", "src/underwater_models.py",
           "src/underwater_reference.py", "src/underwater_metrics.py", "src/underwater_generative.py",
           "src/underwater_forecast.py", "src/underwater_belief.py", "src/underwater_discovery.py",
           "experiments/stage_7_2.py", "experiments/stage_7_3.py", "experiments/stage_7_6.py", "tests/test_stage_7_6.py")
CONDITION_NAMES = tuple(CONDITIONS)
FORECAST_PREFIXES = (4, 8)
SEQUENCE_METRICS = (
    "temporal_unseen_balanced_brier", "temporal_deep_balanced_brier", "temporal_unseen_iou", "temporal_unseen_recall",
    "temporal_completion_agreement", "temporal_truth_agreement", "frame_unseen_balanced_brier",
    "cvae_best_unseen_iou", "cvae_coverage90", "cvae_familiar_like_rate", "cvae_truth_match_rate", "cvae_valid_rate",
    "cvae_unseen_diversity", "structured_unseen_balanced_brier", "reference_familiar_unseen_balanced_brier",
    "family_oracle_unseen_balanced_brier", "forecaster_future_balanced_brier", "trajectory_cvae_coverage",
    "structured_rollout_future_balanced_brier", "family_oracle_future_balanced_brier",
    "static_misfit", "trajectory_misfit", "temporal_unseen_entropy")
NOVELTY_SCORES = ("static_misfit", "trajectory_misfit", "cvae_unseen_diversity", "temporal_unseen_entropy")


def protected_files():
    # Only earlier, finished work is protected. Excluded: living Stage-7 files and this stage's own files.
    skip = ("research/stage_7/PROGRESS.md", "research/stage_7/hypothesis_status.json",
            "research/stage_7/completion_manifest.json", "research/stage_7/STAGE_7_REPORT.md",
            "experiments/stage_7_manifest.py", "research/stage_7_6/", "results/stage_7_6/",
            "experiments/stage_7_6.py", "tests/test_stage_7_6.py", "src/underwater_discovery.py")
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


def protocol_settings(smoke=False, runs=None):
    runs = runs or {"7.2": "results/stage_7_2/20261128_perception_v1", "7.3": "results/stage_7_3/20261128_imagination_v1",
                    "7.4": "results/stage_7_4/20261128_prediction_v1"}
    seeds = {"temporal": [72011, 72012, 72013], "frame_only": [72011, 72012, 72013], "cvae": [73011, 73012, 73013],
             "structured": [73021, 73022, 73023], "temporal_forecaster": [74021, 74022, 74023], "trajectory_cvae": [74031, 74032, 74033]}
    settings = {
        "stage": "7.6", "version": 1, "smoke": smoke, "runs": runs, "seeds": seeds,
        "exploratory_seed": TEST_SEEDS["7.6"], "confirmatory_seed": TEST_SEEDS["7.6_confirmatory"],
        "exploratory_scenes": 96, "confirmatory_scenes": 96,
        "exploratory_families": {k: [list(v[0]), v[1], v[2]] for k, v in EXPLORATORY_FAMILIES.items()},
        "confirmatory_families": "familiar pair + frozen polygons (2*i, 2*i+1) mod 8 per scene i; size 15; cardinal",
        "frozen_polygon_sha256": {name: array_sha256(mask) for name, mask in frozen_polygon_family().items()},
        "conditions": {n: asdict(c) for n, c in CONDITIONS.items()}, "cvae_samples": 16,
        "forecast_prefixes": FORECAST_PREFIXES, "horizons": HORIZONS,
        "familiar_like": "a mask whose best IoU with any placed square/triangle (size 15) is >= 0.9",
        "truth_match": "a CVAE sample with full-image IoU >= 0.9 against the true occupancy",
        "novelty_scores": {"static_misfit": "per frame, best single square/triangle placement under the frame-only evidence vs the thresholded visible perception (non-privileged)",
                           "trajectory_misfit": "same, but with the best whole familiar trajectory (Stage 7.5 catalog, cardinal motion) under the learned likelihood",
                           "cvae_unseen_diversity": "mean pairwise Hamming distance of CVAE samples in the strip (first seed)",
                           "temporal_unseen_entropy": "mean Bernoulli entropy of the temporal model in the strip (first seed)"},
        "references": {"familiar": "PRIVILEGED simulator reference with square/triangle size 15, cardinal motion (misspecified on shifts)",
                       "family_oracle": "PRIVILEGED simulator reference that knows the true family's templates, size and motion"},
        "metrics": SEQUENCE_METRICS, "bootstrap": {"replicates": 2000, "seed": 760900},
        "confirmatory_hypotheses": {
            "C1": "temporal unseen balanced Brier worse on polygons than familiar (paired difference interval > 0)",
            "C2": "on polygons, CVAE familiar-like rate exceeds truth-match rate (paired difference interval > 0)",
            "C3": "trajectory-misfit AUROC (polygons vs familiar) > 0.5 with bootstrap interval excluding 0.5"},
    }
    if smoke:
        settings.update(exploratory_scenes=1, confirmatory_scenes=1, cvae_samples=4, exploratory_seed=799760,
                        confirmatory_seed=799761)  # smoke never touches test data
        settings["seeds"] = {k: v[:1] for k, v in seeds.items()}
        settings["bootstrap"] = {"replicates": 50, "seed": 760900}
    return json.loads(json.dumps(settings))


def write_protocol(runs):
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    write_json(PROTOCOL_FILE, protocol_settings(runs=runs))
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


def snapshot_protected():
    """Hash all earlier work right before this stage's test evaluation."""
    if MANIFEST.exists():
        raise FileExistsError(f"{MANIFEST} is frozen; it is never overwritten")
    write_json(MANIFEST, protected_files())
    print(f"wrote {MANIFEST.name} ({len(json.loads(MANIFEST.read_text()))} files)")


# ----------------------------------------------------------------------------- models and references

def checkpoint_path(settings, kind, seed):
    run, prefix = {"temporal": ("7.2", "temporal"), "frame_only": ("7.2", "frame_only"), "cvae": ("7.3", "cvae"),
                   "structured": ("7.3", "structured"), "temporal_forecaster": ("7.4", "temporal_forecaster"),
                   "trajectory_cvae": ("7.4", "trajectory_cvae")}[kind]
    return ROOT / settings["runs"][run] / "checkpoints" / f"{prefix}_seed{seed}.pt"


def load_models(settings, device):
    builders = {"temporal": lambda: PerceptionNet(temporal=True), "frame_only": lambda: PerceptionNet(temporal=False),
                "cvae": lambda: ImaginationCVAE(latent=16), "structured": structured_net,
                "temporal_forecaster": lambda: PerceptionNet(temporal=True, outputs=HORIZONS * 4),
                "trajectory_cvae": lambda: ImaginationCVAE(latent=16, outputs=HORIZONS + 1)}
    models = {}
    for kind, seeds in settings["seeds"].items():
        for seed in seeds:
            model = builders[kind]()
            model.load_state_dict(torch.load(checkpoint_path(settings, kind, seed), map_location="cpu", weights_only=False)["state_dict"])
            models[f"{kind}_s{seed}"] = model.to(device).eval()
    return models


class ReferenceCache:
    """Privileged references built on demand, one per (templates, size, motion, condition)."""

    def __init__(self):
        self.cache = {}

    def get(self, names, size, motion, condition, polygons):
        key = (tuple(names), size, motion, condition)
        if key not in self.cache:
            templates = {name: family_template(name, size, polygons) for name in names}
            velocities = CARDINAL_VELOCITIES if motion == "cardinal" else DIAGONAL_VELOCITIES
            self.cache[key] = TrajectoryReference(templates, CONDITIONS[condition], velocities=velocities)
        return self.cache[key]


# ----------------------------------------------------------------------------- evaluation of one scene

def balanced_brier(prob, truth, region):
    return region_scores(prob, truth, region)["balanced_brier"]


def sequence_values(settings, models, references, catalog, polygons, family_spec, name, latent, packet, condition, generator, device):
    """All SEQUENCE_METRICS for one sequence (learned seeds averaged)."""
    shapes, size, motion = family_spec
    frames, masks, truth = packet.frames, packet.masks, latent.occupancy
    unseen, deep = ~masks, deep_unseen_region(masks)
    familiar_templates = np.stack([shape_mask(n, 15) for n in FAMILIAR_SHAPES])
    completion = familiar_completion(truth, masks, familiar_templates)
    diagnostic = (truth & masks).any((1, 2)) & (truth & ~masks).any((1, 2))
    f_t = torch.from_numpy(frames[None]).to(device)
    m_t = torch.from_numpy(masks[None]).to(device)
    truth_t = torch.from_numpy(truth).to(device)
    values = {m: [] for m in SEQUENCE_METRICS}
    with torch.no_grad():
        for seed in settings["seeds"]["temporal"]:
            p = torch.sigmoid(models[f"temporal_s{seed}"](f_t, m_t)[0, :, 0]).cpu().numpy()
            scores = region_scores(p, truth, unseen)
            values["temporal_unseen_balanced_brier"].append(nanmean(scores["balanced_brier"]))
            values["temporal_deep_balanced_brier"].append(nanmean(balanced_brier(p, truth, deep)))
            values["temporal_unseen_iou"].append(nanmean(scores["iou"]))
            values["temporal_unseen_recall"].append(nanmean(scores["recall"]))
            predicted = p >= .5
            values["temporal_completion_agreement"].append(nanmean(np.where(diagnostic, thresholded_iou(predicted, completion, unseen), np.nan)))
            values["temporal_truth_agreement"].append(nanmean(np.where(diagnostic, thresholded_iou(predicted, truth, unseen), np.nan)))
            if seed == settings["seeds"]["temporal"][0]:
                q = np.clip(p, 1e-6, 1 - 1e-6)
                entropy = -(q * np.log(q) + (1 - q) * np.log(1 - q))
                values["temporal_unseen_entropy"].append(float((entropy * unseen).sum() / unseen.sum()))
        for seed in settings["seeds"]["frame_only"]:
            p = torch.sigmoid(models[f"frame_only_s{seed}"](f_t, m_t)[0, :, 0]).cpu().numpy()
            values["frame_unseen_balanced_brier"].append(nanmean(balanced_brier(p, truth, unseen)))
            if seed == settings["seeds"]["frame_only"][0]:
                frame_prob = p
        count = settings["cvae_samples"]
        for seed in settings["seeds"]["cvae"]:
            draws = (models[f"cvae_s{seed}"].sample(f_t, m_t, count, generator)[0, :, :, 0] >= .5)  # [T, K, H, W]
            result = sample_set_metrics(draws, truth_t, torch.from_numpy(unseen).to(device))
            values["cvae_best_unseen_iou"].append(nanmean(result["best_iou"].cpu().numpy()))
            values["cvae_coverage90"].append(nanmean(result["coverage_iou90"].cpu().numpy()))
            flat = draws.flatten(0, 1)
            likeness = familiar_likeness(flat, familiar_templates)
            overlap = (flat & truth_t[:, None].expand_as(draws).flatten(0, 1)).flatten(1).sum(1).float()
            union = (flat | truth_t[:, None].expand_as(draws).flatten(0, 1)).flatten(1).sum(1).float()
            values["cvae_familiar_like_rate"].append(float((likeness >= .9).float().mean()))
            values["cvae_truth_match_rate"].append(float((overlap / union.clamp(min=1) >= .9).float().mean()))
            values["cvae_valid_rate"].append(float(structurally_valid(flat).float().mean()))
            if seed == settings["seeds"]["cvae"][0]:
                values["cvae_unseen_diversity"].append(nanmean(result["diversity"].cpu().numpy()))
        familiar_t = torch.from_numpy(familiar_templates.astype(np.float32)).to(device)
        for seed in settings["seeds"]["structured"]:
            probabilities = torch.softmax(catalog_logits(models[f"structured_s{seed}"](f_t, m_t))[0], -1)
            marginal = catalog_marginal(probabilities, familiar_t).cpu().numpy()
            values["structured_unseen_balanced_brier"].append(nanmean(balanced_brier(marginal, truth, unseen)))
    familiar_reference = references.get(FAMILIAR_SHAPES, 15, "cardinal", condition, polygons)
    oracle = references.get(shapes, size, motion, condition, polygons)
    familiar_weights = familiar_reference.trajectory_weights(frames, masks, (2,))[2]
    oracle_weights = oracle.trajectory_weights(frames, masks, (len(shapes),))[len(shapes)]
    familiar_marginal = np.stack([familiar_reference.future_marginal(familiar_weights[t], t) for t in range(STEPS)])
    oracle_marginal = np.stack([oracle.future_marginal(oracle_weights[t], t) for t in range(STEPS)])
    values["reference_familiar_unseen_balanced_brier"].append(nanmean(balanced_brier(familiar_marginal, truth, unseen)))
    values["family_oracle_unseen_balanced_brier"].append(nanmean(balanced_brier(oracle_marginal, truth, unseen)))
    forecast_values(settings, models, f_t, m_t, truth, latent, oracle, oracle_weights, familiar_t, values, generator, device)
    novelty_values(frame_prob, masks, catalog, familiar_templates, values)
    return {m: nanmean(np.asarray(v, dtype=float)) if v else np.nan for m, v in values.items()}


def forecast_values(settings, models, f_t, m_t, truth, latent, oracle, oracle_weights, familiar_t, values, generator, device):
    times = [k - 1 for k in FORECAST_PREFIXES]
    future = np.stack([truth[t + 1:t + 1 + HORIZONS] for t in times])  # [prefix, horizon, H, W]
    everywhere = np.ones(future.shape[1:], dtype=bool)
    with torch.no_grad():
        for seed in settings["seeds"]["temporal_forecaster"]:
            out = torch.sigmoid(models[f"temporal_forecaster_s{seed}"](f_t, m_t)[0, :, :HORIZONS]).cpu().numpy()
            values["forecaster_future_balanced_brier"].append(
                np.mean([nanmean(balanced_brier(out[t], future[i], everywhere)) for i, t in enumerate(times)]))
        for seed in settings["seeds"]["trajectory_cvae"]:
            draws = models[f"trajectory_cvae_s{seed}"].sample(f_t, m_t, settings["cvae_samples"], generator)[0, times, :, 1:] >= .5
            result = trajectory_set_metrics(draws, torch.from_numpy(future).to(device), np.ones(HORIZONS, dtype=bool))
            values["trajectory_cvae_coverage"].append(float(result["coverage_all_iou90"].mean()))
        rolled = roll_states(np.arange(len(FAMILIAR_SHAPES) * len(CARDINAL_VELOCITIES) * FREE * FREE), HORIZONS)
        for seed in settings["seeds"]["structured"]:
            probabilities = torch.softmax(catalog_logits(models[f"structured_s{seed}"](f_t, m_t))[0].cpu().double(), -1).numpy()
            errors = []
            for i, t in enumerate(times):
                pushed = np.stack([np.bincount(rolled[:, h], probabilities[t], probabilities.shape[1]) for h in range(HORIZONS)])
                marginal = catalog_marginal(torch.from_numpy(pushed).float().to(device), familiar_t).cpu().numpy()
                errors.append(nanmean(balanced_brier(marginal, future[i], everywhere)))
            values["structured_rollout_future_balanced_brier"].append(np.mean(errors))
    errors = []
    for i, t in enumerate(times):
        marginal = np.stack([oracle.future_marginal(oracle_weights[t], t + h + 1) for h in range(HORIZONS)])
        errors.append(nanmean(balanced_brier(marginal, future[i], everywhere)))
    values["family_oracle_future_balanced_brier"].append(np.mean(errors))


def novelty_values(frame_prob, masks, catalog, familiar_templates, values):
    """Evidence-versus-prior conflict: how badly the best familiar explanation fits the visible perception."""
    evidence = learned_evidence(frame_prob, masks, np.full((64, 64), .05), familiar_templates, 1.)
    best_static = evidence.reshape(STEPS, -1).argmax(1)  # best single placement in each frame
    j, position = np.divmod(best_static, catalog.free ** 2)
    static_masks = place_templates(familiar_templates, j, position // catalog.free, position % catalog.free)
    values["static_misfit"].append(nanmean(evidence_misfit(frame_prob, masks, static_masks)))
    log_post = exact_posterior(catalog.frame_scores(evidence), np.full(catalog.size, -np.log(catalog.size)))[-1]
    best = np.array([int(np.argmax(log_post))])
    trajectory_masks = np.stack([catalog.occupancy(best, np.ones(1), t) > .5 for t in range(STEPS)])
    values["trajectory_misfit"].append(nanmean(evidence_misfit(frame_prob, masks, trajectory_masks)))


def evaluate_split(settings, models, device, output, log_path, split):
    polygons = frozen_polygon_family()
    catalog = TrajectoryCatalog(np.stack([shape_mask(n, 15) for n in FAMILIAR_SHAPES]))
    references = ReferenceCache()
    scenes = settings[f"{split}_scenes"]
    seed = settings[f"{split}_seed"]
    family_names = list(EXPLORATORY_FAMILIES) if split == "exploratory" else ["familiar", "polygons"]
    values = np.full((scenes, len(family_names), 2, len(CONDITION_NAMES), len(SEQUENCE_METRICS)), np.nan)
    shape_names = np.empty((scenes, len(family_names), 2), dtype=object)
    digest = hashlib.sha256()
    started = time.time()
    for scene in range(scenes):
        families = EXPLORATORY_FAMILIES if split == "exploratory" else confirmatory_families(scene, polygons)
        _, rendered = shifted_scene(seed, scene, families, polygons)
        generator = torch.Generator().manual_seed(761000 + scene + (0 if split == "exploratory" else 100000))
        for f, family in enumerate(family_names):
            for s, (name, latent, packets) in enumerate(rendered[family]):
                shape_names[scene, f, s] = name
                for c, condition in enumerate(CONDITION_NAMES):
                    digest.update(array_sha256(packets[condition].frames, packets[condition].masks, latent.occupancy).encode())
                    result = sequence_values(settings, models, references, catalog, polygons, families[family], name,
                                             latent, packets[condition], condition, generator, device)
                    values[scene, f, s, c] = [result[m] for m in SEQUENCE_METRICS]
        if scene % 5 == 0 or scene == scenes - 1:
            log(f"{split}: evaluated scene {scene + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    np.savez_compressed(output / f"raw_{split}.npz", values=values, families=np.array(family_names),
                        metrics=np.array(SEQUENCE_METRICS), conditions=np.array(CONDITION_NAMES),
                        shape_names=shape_names.astype(str))
    return digest.hexdigest()


# ----------------------------------------------------------------------------- statistics, figures, report

def summarize_split(raw, settings):
    values = raw["values"].astype(float)  # [scene, family, shape, condition, metric]
    families = list(raw["families"])
    per_scene = nanmean(values, axis=2)    # the two shapes of a family averaged within scene
    pooled = nanmean(per_scene, axis=2)    # conditions averaged
    boot = settings["bootstrap"]
    out = {"means": {}, "differences_vs_familiar": {}, "novelty_auroc": {}, "risk_coverage": {}}
    for f, family in enumerate(families):
        out["means"][family] = {}
        for c, condition in enumerate(list(CONDITION_NAMES) + ["all"]):
            table = pooled[:, f] if condition == "all" else per_scene[:, f, c]
            out["means"][family][condition] = {m: mean_or_none(table[:, k]) for k, m in enumerate(SEQUENCE_METRICS)}
        if family != "familiar":
            out["differences_vs_familiar"][family] = {
                m: paired_bootstrap(pooled[:, f, k] - pooled[:, families.index("familiar"), k], boot["replicates"], boot["seed"])
                for k, m in enumerate(SEQUENCE_METRICS)}
            out["novelty_auroc"][family] = {}
            for score in NOVELTY_SCORES:
                k = SEQUENCE_METRICS.index(score)
                negatives = values[:, families.index("familiar"), :, :, k].ravel()
                positives = values[:, f, :, :, k].ravel()
                out["novelty_auroc"][family][score] = {"auroc": auroc(negatives, positives),
                                                       "interval": scene_bootstrap_auroc(values, families.index("familiar"), f, k, boot)}
            out["risk_coverage"][family] = risk_coverage(values, families.index("familiar"), f)
    out["forcing"] = {family: {"familiar_like": out["means"][family]["all"]["cvae_familiar_like_rate"],
                               "truth_match": out["means"][family]["all"]["cvae_truth_match_rate"],
                               "difference": paired_bootstrap(pooled[:, f, SEQUENCE_METRICS.index("cvae_familiar_like_rate")]
                                                              - pooled[:, f, SEQUENCE_METRICS.index("cvae_truth_match_rate")],
                                                              boot["replicates"], boot["seed"])}
                      for f, family in enumerate(families)}
    return out


def scene_bootstrap_auroc(values, negative, positive, k, boot):
    rng = np.random.default_rng(boot["seed"])
    scenes = len(values)
    estimates = []
    for _ in range(boot["replicates"]):  # the protocol's 2,000 resamples
        pick = rng.integers(scenes, size=scenes)
        estimates.append(auroc(values[pick, negative, :, :, k].ravel(), values[pick, positive, :, :, k].ravel()))
    estimates = np.asarray(estimates)
    estimates = estimates[np.isfinite(estimates)]
    if len(estimates) == 0:
        return None
    return [float(np.quantile(estimates, .025)), float(np.quantile(estimates, .975))]


def risk_coverage(values, negative, positive):
    """Mean temporal unseen balanced Brier of the kept sequences when abstaining on the most novel ones."""
    score = SEQUENCE_METRICS.index("trajectory_misfit")
    risk = SEQUENCE_METRICS.index("temporal_unseen_balanced_brier")
    pool = np.concatenate([values[:, negative].reshape(-1, len(SEQUENCE_METRICS)), values[:, positive].reshape(-1, len(SEQUENCE_METRICS))])
    pool = pool[np.isfinite(pool[:, score]) & np.isfinite(pool[:, risk])]
    if len(pool) == 0:
        return None  # no sequence has both a defined novelty score and a defined risk
    order = np.argsort(pool[:, score])  # least novel first
    curve = []
    for keep in (1., .9, .75, .5, .25):
        kept = pool[order[:max(1, int(round(keep * len(pool))))]]
        curve.append({"coverage": keep, "mean_risk": float(kept[:, risk].mean())})
    return curve


def mean_or_none(values):
    values = np.asarray(values, dtype=float)
    finite = np.isfinite(values)
    return float(values[finite].mean()) if finite.any() else None


def confirmatory_tests(summary):
    c = summary["confirmatory"]
    return {"C1": c["differences_vs_familiar"]["polygons"]["temporal_unseen_balanced_brier"],
            "C2": c["forcing"]["polygons"]["difference"],
            "C3": c["novelty_auroc"]["polygons"]["trajectory_misfit"]}


def make_figures(output, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    means = summary["exploratory"]["means"]
    families = list(means)
    panels = ("temporal_unseen_balanced_brier", "family_oracle_unseen_balanced_brier", "cvae_best_unseen_iou",
              "cvae_familiar_like_rate", "cvae_truth_match_rate", "forecaster_future_balanced_brier", "trajectory_misfit")
    fig, axes = plt.subplots(1, len(panels), figsize=(3.4 * len(panels), 3.6))
    for ax, metric in zip(axes, panels):
        heights = [means[f]["all"][metric] for f in families]
        ax.bar(range(len(families)), [np.nan if v is None else v for v in heights], color="#2c6e9b")
        ax.set_xticks(range(len(families)), families, rotation=60, fontsize=7)
        ax.set_title(metric.replace("_", " "), fontsize=8)
    fig.suptitle("Stage 7.6 exploratory families (conditions pooled; oracle rows are privileged)", fontsize=9)
    fig.tight_layout()
    fig.savefig(output / "families.png", dpi=130)
    plt.close(fig)


def write_report(output, summary, settings, info):
    lines = ["# Stage 7.6 executed report — unfamiliar underwater object discovery", "",
             "Generated from `raw_exploratory.npz` / `raw_confirmatory.npz`. Interpretation: `research/stage_7_6/README.md`.",
             "Means over scenes (two shapes per family averaged, learned seeds averaged), conditions pooled unless stated.", ""]
    for split in ("exploratory", "confirmatory"):
        means = summary[split]["means"]
        lines += [f"## {split}: means", "", "| metric | " + " | ".join(means) + " |", "|---|" + "---:|" * len(means)]
        for metric in SEQUENCE_METRICS:
            lines.append(f"| {metric} | " + " | ".join(fmt(means[f]["all"][metric]) for f in means) + " |")
        lines += ["", f"## {split}: paired difference vs familiar (key metrics)", "", "| family | temporal unseen bal. Brier | oracle unseen bal. Brier | CVAE best unseen IoU | forecaster future bal. Brier |", "|---|---|---|---|---|"]
        for family, diffs in summary[split]["differences_vs_familiar"].items():
            lines.append(f"| {family} | " + " | ".join(interval(diffs[m]) for m in ("temporal_unseen_balanced_brier", "family_oracle_unseen_balanced_brier",
                                                                                 "cvae_best_unseen_iou", "forecaster_future_balanced_brier")) + " |")
        lines += ["", f"## {split}: novelty AUROC (family vs familiar; scene-bootstrap interval)", "", "| family | " + " | ".join(NOVELTY_SCORES) + " |",
                  "|---|" + "---|" * len(NOVELTY_SCORES)]
        for family, scores in summary[split]["novelty_auroc"].items():
            lines.append(f"| {family} | " + " | ".join(f"{fmt(scores[s]['auroc'], 3)} {scores[s]['interval']}" for s in NOVELTY_SCORES) + " |")
        lines += ["", f"## {split}: forcing (CVAE samples familiar-like vs truth-matching)", "", "| family | familiar-like | truth-match | difference |", "|---|---:|---:|---|"]
        for family, entry in summary[split]["forcing"].items():
            lines.append(f"| {family} | {fmt(entry['familiar_like'])} | {fmt(entry['truth_match'])} | {interval(entry['difference'])} |")
        lines.append("")
    lines += ["## Confirmatory tests (frozen polygons)", ""]
    for key, entry in summary["confirmatory_tests"].items():
        if "auroc" in entry:
            lines.append(f"- {key}: AUROC {fmt(entry['auroc'], 3)}, interval {entry['interval']} — {settings['confirmatory_hypotheses'][key]}")
        else:
            lines.append(f"- {key}: {interval(entry)} — {settings['confirmatory_hypotheses'][key]}")
    lines += ["", f"Device: {info['device']}. Protected files verified: {info['protected']['verified_files']}.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


def run(output, smoke, runs):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_6") from None
    if output.exists():
        raise FileExistsError("output exists; use a new folder")
    settings = protocol_settings(smoke, runs)
    if not smoke and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("settings differ from the frozen protocol")
    protected = check_protected() if MANIFEST.exists() else None
    if not smoke and protected is None:
        raise FileNotFoundError("take the protected-file snapshot first (--snapshot-protected)")
    output.mkdir(parents=True)
    log_path = output / "execution.log"
    device = pick_device()
    write_json(output / "protocol_used.json", settings)
    checkpoints = {str(checkpoint_path(settings, kind, seed).relative_to(ROOT)): sha(checkpoint_path(settings, kind, seed))
                   for kind, seeds in settings["seeds"].items() for seed in seeds}
    write_json(output / "environment.json", {
        "python": platform.python_version(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": None if smoke else sha(PROTOCOL_FILE),
        "source_sha256": {name: sha(ROOT / name) for name in SOURCES}, "checkpoint_sha256": checkpoints})
    log(f"Stage 7.6 run -> {output} (smoke={smoke}, device={device})", log_path)
    models = load_models(settings, device)
    hashes = {split: evaluate_split(settings, models, device, output, log_path, split) for split in ("exploratory", "confirmatory")}
    write_json(output / "dataset_sha256.json", hashes)
    summary = build_summary(output, settings)
    write_json(output / "summary.json", summary)
    make_figures(output, summary)
    info = {"device": str(device), "protected": check_protected() if protected is not None else {"verified_files": 0}}
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", info)
    write_json(output / "artifact_sha256.json", {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*"))
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log")})
    log("done", log_path)


def build_summary(output, settings):
    summary = {split: summarize_split(dict(np.load(output / f"raw_{split}.npz", allow_pickle=False)), settings)
               for split in ("exploratory", "confirmatory")}
    summary["confirmatory_tests"] = confirmatory_tests(summary)
    return clean_json(summary)


def verify(output):
    output = output.resolve()
    settings = json.loads((output / "protocol_used.json").read_text())
    manifest = json.loads((output / "artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(output / name) != digest:
            raise AssertionError(f"artifact changed: {name}")
    environment = json.loads((output / "environment.json").read_text())
    for name, digest in {**environment["source_sha256"], **environment["checkpoint_sha256"]}.items():
        if sha(ROOT / name) != digest:
            raise AssertionError(f"source or checkpoint changed: {name}")
    if not settings["smoke"] and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("frozen protocol differs from the protocol used")
    if build_summary(output, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True,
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
    parser.add_argument("--run-7-2", default="results/stage_7_2/20261128_perception_v1")
    parser.add_argument("--run-7-3", default="results/stage_7_3/20261128_imagination_v1")
    parser.add_argument("--run-7-4", default="results/stage_7_4/20261128_prediction_v1")
    args = parser.parse_args()
    runs = {"7.2": args.run_7_2, "7.3": args.run_7_3, "7.4": args.run_7_4}
    if args.write_protocol:
        write_protocol(runs)
    elif args.snapshot_protected:
        snapshot_protected()
    elif args.verify:
        verify(args.verify)
    else:
        run(args.output, args.smoke, runs)


if __name__ == "__main__":
    main()
