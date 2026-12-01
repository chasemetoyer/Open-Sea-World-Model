"""Stage 7.7B power pilot on the dedicated pilot seed (never test data).

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_7b_pilot.py

Runs the full evaluation code on PILOT_SCENES scenes of seed SMOKE_SEEDS_7_7B["pilot"]. It estimates the
scene-level SD of the four primary contrasts (P1-P4, strip, plain Brier) and the bootstrap half-widths of the
two co-headline ratios, then applies RULE, fixed in this file before the pilot ran, to choose the number of
test scenes.

Every contrast, metric, ratio and decision rule was written into experiments/stage_7_7b.py before this pilot
ran; its SHA-256 at pilot time is recorded. The pilot records SDs, defined fractions, half-widths and timing,
never means or ratio estimates. Writes research/stage_7_7b/power_pilot.json (never overwritten). Not evidence.
"""
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import pick_device, sha, write_json
from experiments.stage_7_7b import (
    ANALYSIS_CODE, BOOTSTRAP_SEED_7_7B, CONTRASTS, GROUPS, PILOT_FILE, RATIOS, SMOKE_SEEDS_7_7B, calibrate,
    contrast_differences, evaluate_test, load_networks, metric_table, protocol_settings, ratio_estimate, ratio_terms,
    squared_error_sums,
)

PILOT_SCENES = 36
TARGETS = {"P1_smooth_vs_network": .0015, "P2_convex_vs_network": .0015, "P3_smooth_vs_near": .0015,
           "P4_convex_vs_near": .0015, "removed_strip_smooth": .05, "removed_strip_convex": .05}
BOUNDS = (96, 288)
RULE = ("N = the smallest multiple of 12 (3 occluder widths x 4 polygon pairs) such that the projected 95% half-width is "
        "<= 0.0015 plain Brier for each primary contrast P1-P4 on the strip (1.96 * SD / sqrt(N * f), SD the scene-level "
        "SD on the pilot scenes, f the fraction of scenes where the contrast is defined) and <= 0.05 for the co-headline "
        "ratios removed_strip_smooth and removed_strip_convex (pilot bootstrap half-width * sqrt(36 / N)); a ratio that "
        "is not estimable, or a contrast defined in fewer than two pilot scenes, forces the upper bound; bounded to "
        "[96, 288]")


def main():
    if PILOT_FILE.exists():
        raise FileExistsError(f"{PILOT_FILE} exists; the pilot is never re-run over it")
    settings = protocol_settings(pilot=True)
    if settings["test_seed"] != SMOKE_SEEDS_7_7B["pilot"]:
        raise AssertionError("the pilot must use the dedicated pilot seed")
    device = pick_device()
    started = time.time()
    calibration = calibrate(settings)
    calibration_seconds = time.time() - started
    models = load_networks(device)
    started = time.time()
    raw, _, _ = evaluate_test(settings, models, calibration, device, None, scenes=PILOT_SCENES)
    seconds = (time.time() - started) / PILOT_SCENES
    table = metric_table(raw)
    stats = {}
    for cid in ("P1_smooth_vs_network", "P2_convex_vs_network", "P3_smooth_vs_near", "P4_convex_vs_near"):
        d = contrast_differences(next(e for e in CONTRASTS if e["id"] == cid), table)
        d = d[np.isfinite(d)]
        stats[cid] = {"sd": float(d.std(ddof=1)) if len(d) >= 2 else None, "defined_fraction": len(d) / PILOT_SCENES}
    sse = squared_error_sums(raw, GROUPS["unfamiliar_pooled"])
    halves, estimable = {}, {}
    for name in ("removed_strip_smooth", "removed_strip_convex"):
        head = ratio_estimate(*ratio_terms(sse, RATIOS[name]), 2000, BOOTSTRAP_SEED_7_7B)
        estimable[name] = head["estimable"]
        halves[name] = (head["high"] - head["low"]) / 2 if head["estimable"] else None
    needed = BOUNDS[0]
    for cid, entry in stats.items():
        if entry["sd"] is None:   # fewer than two defined pilot scenes: take the upper bound
            needed = BOUNDS[1]
            continue
        n = (1.96 * entry["sd"] / TARGETS[cid]) ** 2 / max(entry["defined_fraction"], 1e-9)
        needed = max(needed, int(np.ceil(n / 12) * 12))
    for name, half in halves.items():
        if half is None:
            needed = BOUNDS[1]
        else:
            needed = max(needed, int(np.ceil(PILOT_SCENES * (half / TARGETS[name]) ** 2 / 12) * 12))
    chosen = int(min(max(needed, BOUNDS[0]), BOUNDS[1]))
    projected = {cid: None if e["sd"] is None else 1.96 * e["sd"] / np.sqrt(chosen * e["defined_fraction"])
                 for cid, e in stats.items()}
    projected.update({name: None if half is None else half * np.sqrt(PILOT_SCENES / chosen) for name, half in halves.items()})
    write_json(PILOT_FILE, {
        "label": "POWER PILOT on the dedicated pilot seed; not test data and not evidence",
        "seed": settings["test_seed"], "scenes": PILOT_SCENES, "rule": RULE, "targets": TARGETS, "bounds": BOUNDS,
        "scene_level_sd_and_defined_fraction": stats, "ratio_bootstrap_half_width_at_pilot": halves,
        "ratio_estimable_at_pilot": estimable, "chosen_test_scenes": chosen,
        "projected_95_half_width_at_chosen_n": projected, "seconds_per_scene": seconds,
        "calibration_seconds": calibration_seconds, "estimated_evaluation_minutes": chosen * seconds / 60,
        "sha256_at_pilot": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
        "note": "means and ratio estimates are deliberately not recorded"})
    print(json.dumps({"chosen_test_scenes": chosen, "projected": projected, "seconds_per_scene": seconds}, indent=1))


if __name__ == "__main__":
    main()
