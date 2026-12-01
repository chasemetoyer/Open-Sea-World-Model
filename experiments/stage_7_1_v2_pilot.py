"""Stage 7.1-v2 power pilot on a dedicated smoke seed (never test data).

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_1_v2_pilot.py

Evaluates the frozen Stage 7.2 networks and the matched privileged references on
PILOT_SCENES paired scenes of seed SMOKE_SEEDS_V2["pilot"]. It estimates the
scene-level SD of the paired high-minus-clean differences, then applies RULE
(fixed in this file before the pilot ran) to choose the number of test scenes.
The v2-retrained networks are still training when the pilot runs, so the frozen
temporal network is their proxy. Every contrast, metric and decision rule of the
evaluation was written into experiments/stage_7_1_v2.py before this pilot ran;
the pilot sets only the scene count. Writes research/stage_7_1_v2/power_pilot.json
(never overwritten). Not evidence about the research question.
"""
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_1_v2 import (
    BASELINES, CONDITION_NAMES, METRICS, PILOT_FILE, REFERENCES, RENDERER_NAMES, STAGE_7_2_BASELINES,
    build_references, evaluate_scene, frozen_checkpoint_paths,
)
from experiments.stage_7_2 import nanmean, pick_device, sha, write_json
from src.underwater_benchmark_v2 import SMOKE_SEEDS_V2
from src.underwater_models import PerceptionNet

import torch

PILOT_SCENES = 45
SEEDS = (72011, 72012, 72013)
TARGET_HALF_WIDTH = .0025
BOUNDS = (240, 720)
RULE = ("N = smallest multiple of 3 with 1.96 * SD / sqrt(N * f) <= 0.0025, where SD is the scene-level SD of the "
        "high - clean difference in unseen balanced Brier (v2 renderer) and f the fraction of scenes where it is defined; "
        "the larger N of the frozen temporal network (proxy for the v2 temporal network) and the temporal reference; "
        "bounded to [240, 720]")


def required_scenes(sd, fraction):
    n = (1.96 * sd / TARGET_HALF_WIDTH) ** 2 / fraction
    return int(min(max(np.ceil(n / 3) * 3, BOUNDS[0]), BOUNDS[1]))


def main():
    if PILOT_FILE.exists():
        raise FileExistsError(f"{PILOT_FILE} exists; the pilot is never re-run over it")
    device = pick_device()
    settings = {"test_seed": SMOKE_SEEDS_V2["pilot"]}
    names = list(BASELINES) + [f"frozen_{kind}_s{seed}" for kind in ("frame_only", "temporal") for seed in SEEDS] + list(REFERENCES)
    nets = {}
    for name, path in frozen_checkpoint_paths(SEEDS).items():
        model = PerceptionNet(temporal="temporal" in name)
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=False)["state_dict"])
        nets[name] = model.to(device).eval()
    coordinate_prior = np.load(STAGE_7_2_BASELINES)["coordinate_prior"]
    references = build_references()
    per_scene, started = [], time.time()
    for scene in range(PILOT_SCENES):
        values = evaluate_scene(settings, scene, names, nets, references, coordinate_prior, device)[0]
        per_scene.append(nanmean(nanmean(values, axis=4), axis=0))  # frames, then shapes: [renderer, condition, predictor, metric]
    seconds = (time.time() - started) / PILOT_SCENES
    table = np.stack(per_scene)  # [scene, renderer, condition, predictor, metric]
    labels = {"frozen_temporal": [names.index(f"frozen_temporal_s{s}") for s in SEEDS],
              "frozen_frame_only": [names.index(f"frozen_frame_only_s{s}") for s in SEEDS],
              "reference_temporal": [names.index("reference_temporal")], "reference_frame": [names.index("reference_frame")]}
    stats = {}
    high, clean = CONDITION_NAMES.index("high"), CONDITION_NAMES.index("clean")
    for label, members in labels.items():
        values = nanmean(table[:, :, :, members], axis=3)
        stats[label] = {}
        for r, renderer in enumerate(RENDERER_NAMES):
            stats[label][renderer] = {}
            for metric in ("unseen_balanced_brier", "deep_balanced_brier", "unseen_brier"):
                d = values[:, r, high, METRICS.index(metric)] - values[:, r, clean, METRICS.index(metric)]
                d = d[np.isfinite(d)]
                stats[label][renderer][metric] = {"mean": float(d.mean()), "sd": float(d.std(ddof=1)),
                                                  "defined_fraction": len(d) / PILOT_SCENES}
    needed = {label: required_scenes(stats[label]["v2"]["unseen_balanced_brier"]["sd"],
                                     stats[label]["v2"]["unseen_balanced_brier"]["defined_fraction"])
              for label in ("frozen_temporal", "reference_temporal")}
    chosen = max(needed.values())
    projected = {label: {renderer: {metric: 1.96 * entry["sd"] / np.sqrt(chosen * entry["defined_fraction"])
                                    for metric, entry in by_metric.items()}
                         for renderer, by_metric in by_renderer.items()}
                 for label, by_renderer in stats.items()}
    write_json(PILOT_FILE, {
        "label": "POWER PILOT on a dedicated smoke seed; not test data and not evidence",
        "seed": SMOKE_SEEDS_V2["pilot"], "scenes": PILOT_SCENES, "network_seeds": SEEDS,
        "rule": RULE, "scenes_needed": needed, "chosen_test_scenes": chosen,
        "projected_95_half_width_at_chosen_n": projected, "high_minus_clean": stats,
        "seconds_per_scene_with_6_networks": seconds,
        "runner_sha256_at_pilot": sha(ROOT / "experiments" / "stage_7_1_v2.py"),
        "note": "the v2-retrained networks did not exist yet; the frozen temporal network is their proxy"})
    print(json.dumps({"chosen_test_scenes": chosen, "scenes_needed": needed, "seconds_per_scene": seconds}, indent=1))


if __name__ == "__main__":
    main()
