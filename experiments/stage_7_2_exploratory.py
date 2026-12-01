"""EXPLORATORY follow-up analyses of the executed Stage 7.2 run (not prespecified).

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_2_exploratory.py

Reads the frozen raw metrics of results/stage_7_2/20261128_perception_v1 and
writes results/stage_7_2/20261128_perception_v1_exploratory/. Nothing is
trained or re-evaluated; these questions were asked after seeing the results:

E1  Leakage check: on frames where the object is completely hidden, is the
    high-turbidity advantage present for memoryless predictors (frame-only
    network, frame-only reference)? With no memory, any advantage there can
    only come from light leaking out of the strip.
E2  Visible-pixel forcing: on held-out shapes in clean water, visible IoU of
    each network minus the shape-agnostic optical-intensity baseline.
E3  Narrow strip (width 0.10): temporal minus frame-only, familiar shapes.
"""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import clean_json, interval, nanmean, write_json
from src.underwater_metrics import paired_bootstrap

RUN = ROOT / "results" / "stage_7_2" / "20261128_perception_v1"
OUTPUT = ROOT / "results" / "stage_7_2" / "20261128_perception_v1_exploratory_v2"  # v1 had an E2 indexing bug
REPLICATES, SEED = 2000, 720901


def main():
    if OUTPUT.exists():
        raise FileExistsError(f"{OUTPUT} exists; exploratory outputs are never overwritten")
    raw = np.load(RUN / "raw_metrics.npz")
    metrics = raw["metrics"].astype(float)  # [scene, shape, condition, predictor, frame, metric]
    names, metric_names = list(raw["predictors"]), list(raw["metric_names"])
    shapes, conditions = list(raw["shapes"]), list(raw["conditions"])
    familiar, held_out = [shapes.index("square"), shapes.index("triangle")], [shapes.index("crescent"), shapes.index("chevron")]
    m = metric_names.index
    clean, high = conditions.index("clean"), conditions.index("high")

    def predictor(label):
        """Seed-averaged values [scene, shape, condition, frame, metric]."""
        return nanmean(metrics[:, :, :, [i for i, n in enumerate(names) if n == label or n.startswith(label + "_s")]], axis=3)

    results = {}
    # E1: completely hidden frames (no visible object pixel, some hidden object pixel).
    hidden = (metrics[:, :, :, 0, :, m("visible_object_pixels")] == 0) & (metrics[:, :, :, 0, :, m("unseen_object_pixels")] > 0)
    for label in ("frame_only", "reference_frame_familiar", "temporal", "reference_temporal_familiar"):
        values = np.where(hidden, predictor(label)[..., m("unseen_balanced_brier")], np.nan)
        per_scene = nanmean(nanmean(values[:, familiar], axis=1), axis=-1)  # [scene, condition]
        results[f"E1_{label}_high_minus_clean_fully_hidden"] = {
            "clean_mean": float(np.nanmean(per_scene[:, clean])), "high_mean": float(np.nanmean(per_scene[:, high])),
            **paired_bootstrap(per_scene[:, high] - per_scene[:, clean], REPLICATES, SEED)}
    # E2: visible-pixel forcing on held-out shapes, clean water.
    # Index step by step: mixing a list with integers would move the shape axis to the front.
    baseline = nanmean(nanmean(predictor("optical_intensity")[:, held_out][:, :, clean, :, m("visible_iou")], axis=1), axis=-1)
    for label in ("frame_only", "temporal"):
        network = nanmean(nanmean(predictor(label)[:, held_out][:, :, clean, :, m("visible_iou")], axis=1), axis=-1)
        results[f"E2_{label}_minus_intensity_visible_iou_heldout_clean"] = {
            "network_mean": float(np.nanmean(network)), "intensity_mean": float(np.nanmean(baseline)),
            **paired_bootstrap(network - baseline, REPLICATES, SEED)}
    # E3: narrow strips only.
    narrow = np.isclose(raw["occlusion_fraction"], .10)
    difference = []
    for label in ("temporal", "frame_only"):
        values = nanmean(nanmean(predictor(label)[:, familiar][..., m("unseen_balanced_brier")], axis=-1), axis=(1, 2))
        difference.append(values[narrow])
    results["E3_temporal_minus_frame_only_width_0.10_familiar"] = paired_bootstrap(difference[0] - difference[1], REPLICATES, SEED)
    OUTPUT.mkdir()
    write_json(OUTPUT / "exploratory.json", {"label": "EXPLORATORY, post hoc; not prespecified", "results": results})
    lines = ["# Stage 7.2 exploratory follow-ups (post hoc, not prespecified)", "",
             "Scene-paired bootstrap, 2,000 resamples. Positive = first is larger.", "",
             "| analysis | means | difference [95% interval] | scenes |", "|---|---|---|---:|"]
    for key, value in clean_json(results).items():
        means = ", ".join(f"{k} {v:.4f}" for k, v in value.items() if k.endswith("_mean"))
        lines.append(f"| {key} | {means} | {interval(value)} | {value['scenes']} |")
    (OUTPUT / "EXPLORATORY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
