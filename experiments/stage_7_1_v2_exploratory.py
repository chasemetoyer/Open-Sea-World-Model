"""EXPLORATORY follow-up of the executed Stage 7.1-v2 run (asked after seeing the results).

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_1_v2_exploratory.py

Question E1: the privileged v2 reference loses a little at high turbidity (T2), but
only in a few scenes, while the v2-trained temporal network loses a little in most
scenes. Is the reference's cost concentrated in scenes whose object has low
contrast against the background in turbid water? Is the network's cost?

Reads the frozen raw metrics of results/stage_7_1_v2/20261129_turbidity_v1 and the
test scenes' nuisance parameters (draw_scene: object colour and depth; nothing is
rendered and no model is run). Writes
results/stage_7_1_v2/20261129_turbidity_v1_exploratory/ and never overwrites it.
"""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_1_v2 import CONDITION_NAMES, LABELS, METRICS, RENDERER_NAMES, scene_tables
from experiments.stage_7_2 import write_json
from src.underwater_benchmark import BACKGROUND_RGB, CARDINAL_VELOCITIES, TEST_OCCLUSION_FRACTIONS, draw_scene
from src.underwater_environment import CONDITIONS, transmission

RUN = ROOT / "results" / "stage_7_1_v2" / "20261129_turbidity_v1"
OUTPUT = ROOT / "results" / "stage_7_1_v2" / "20261129_turbidity_v1_exploratory"


def ranks(values):
    order = np.argsort(values, kind="stable")
    out = np.empty(len(values))
    out[order] = np.arange(len(values))
    return out


def spearman(a, b):
    return float(np.corrcoef(ranks(a), ranks(b))[0, 1])


def main():
    if OUTPUT.exists():
        raise FileExistsError(f"{OUTPUT} exists; exploratory outputs are never overwritten")
    settings = json.loads((RUN / "protocol_used.json").read_text())
    tables = scene_tables(dict(np.load(RUN / "raw_metrics.npz")), settings)["all_frames"]
    high = CONDITIONS["high"]
    water = np.asarray(high.water_rgb)
    background_t = transmission(np.array(8.), high)
    background = BACKGROUND_RGB * background_t + water * (1 - background_t)
    contrast = np.zeros(settings["test_scenes"])
    for scene in range(settings["test_scenes"]):
        fraction = TEST_OCCLUSION_FRACTIONS[scene % len(TEST_OCCLUSION_FRACTIONS)]
        draw = draw_scene(settings["test_seed"], scene, CARDINAL_VELOCITIES, fraction)
        object_t = transmission(np.array(draw.depth), high)
        radiance = np.asarray(draw.color) * object_t + water * (1 - object_t)
        contrast[scene] = np.abs(radiance - background).max()  # largest channel contrast at high turbidity
    v2, a, b = RENDERER_NAMES.index("v2"), CONDITION_NAMES.index("high"), CONDITION_NAMES.index("clean")
    low_contrast = contrast <= np.quantile(contrast, .10)
    results = {"contrast_quantiles_all_scenes": {q: float(np.quantile(contrast, q)) for q in (.0, .1, .5, .9, 1.)}}
    for label in ("reference_temporal", "reference_frame", "v2_temporal", "v2_frame_only"):
        for metric in ("unseen_brier", "unseen_balanced_brier"):
            p, m = LABELS.index(label), METRICS.index(metric)
            cost = tables[:, v2, a, p, m] - tables[:, v2, b, p, m]
            defined = np.isfinite(cost)
            costly = defined & (cost > 1e-6)
            results[f"{label}_{metric}"] = {
                "scenes": int(defined.sum()), "scenes_with_cost_above_1e-6": int(costly.sum()),
                "median_contrast_costly_scenes": float(np.median(contrast[costly])) if costly.any() else None,
                "median_contrast_other_scenes": float(np.median(contrast[defined & ~costly])),
                "share_of_total_cost_in_lowest_contrast_decile": float(cost[defined & low_contrast].sum() / cost[defined].sum()),
                "mean_cost_lowest_contrast_decile": float(cost[defined & low_contrast].mean()),
                "mean_cost_other_scenes": float(cost[defined & ~low_contrast].mean()),
                "spearman_cost_vs_contrast": spearman(cost[defined], contrast[defined])}
    OUTPUT.mkdir()
    write_json(OUTPUT / "exploratory.json", {"label": "EXPLORATORY, post hoc; not prespecified", "results": results})
    lines = ["# Stage 7.1-v2 exploratory follow-up (post hoc, not prespecified)", "",
             "E1: is the high - clean cost (v2 renderer) concentrated in low-contrast scenes? Contrast = largest channel "
             "difference between object and background radiance at high turbidity (from the scene's colour and depth).", "",
             f"Contrast over all test scenes: min {results['contrast_quantiles_all_scenes'][.0]:.3f}, "
             f"10% {results['contrast_quantiles_all_scenes'][.1]:.3f}, median {results['contrast_quantiles_all_scenes'][.5]:.3f}, "
             f"max {results['contrast_quantiles_all_scenes'][1.]:.3f}.", "",
             "| predictor, metric | scenes with cost > 1e-6 | median contrast (costly / other) | share of total cost in lowest-contrast 10% | mean cost (lowest 10% / rest) | Spearman(cost, contrast) |",
             "|---|---:|---|---:|---|---:|"]
    for key, value in results.items():
        if key.startswith("contrast"):
            continue
        costly = "n/a" if value["median_contrast_costly_scenes"] is None else f"{value['median_contrast_costly_scenes']:.3f}"
        lines.append(f"| {key} | {value['scenes_with_cost_above_1e-6']} / {value['scenes']} | {costly} / "
                     f"{value['median_contrast_other_scenes']:.3f} | {value['share_of_total_cost_in_lowest_contrast_decile']:.2f} | "
                     f"{value['mean_cost_lowest_contrast_decile']:+.5f} / {value['mean_cost_other_scenes']:+.5f} | "
                     f"{value['spearman_cost_vs_contrast']:+.2f} |")
    (OUTPUT / "EXPLORATORY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
