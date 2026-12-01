"""Stage 7.7E power pilot on the dedicated pilot seed (never test data).

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_7e_pilot.py

Runs the full evaluation code on PILOT_SCENES scenes of seed SMOKE_SEEDS_7_7E["pilot"] (held-out shapes from
SMOKE_SEEDS_7_7E["pilot_shapes"]). It estimates the scene-level SD of the three primary contrasts and the bootstrap
half-widths of the co-headline ratio and the decision ratio, then applies RULE, fixed in this file before the pilot
ran, to choose the number of test scenes. Records SDs, defined fractions, half-widths, timing and the gate selected on
validation data, never means or ratio estimates. Writes research/stage_7_7e/power_pilot.json (never overwritten).
Not evidence.
"""
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import pick_device, sha, write_json
from experiments.stage_7_7c import libraries, load_networks
from experiments.stage_7_7e import (
    ANALYSIS_CODE, BOOTSTRAP_SEED_7_7E, CONTRASTS, GROUPS, PILOT_FILE, RATIOS, SMOKE_SEEDS_7_7E, calibrate,
    contrast_differences, evaluate_test, metric_table, protocol_settings, ratio_estimate, ratio_terms, squared_error_sums,
)

PILOT_SCENES = 36
TARGETS = {"A1_arbiter_vs_fixed_prior": .0003, "A2_arbiter_vs_verification": .0003, "A3_arbiter_vs_library": .0003,
           "removed_strip_arbiter": .05, "closure_arbiter": .1}
BOUNDS = (96, 288)
RULE = ("N = the smallest multiple of 12 such that the projected 95% half-width is <= 0.0003 plain Brier for A1, A2 and "
        "A3 (all eight families, strip; 1.96 * SD / sqrt(N * f)), <= 0.05 for removed_strip_arbiter and <= 0.10 for "
        "closure_arbiter (pilot bootstrap half-width * sqrt(36 / N)); a ratio that is not estimable at the pilot, or a "
        "contrast defined in fewer than two pilot scenes, forces the upper bound; bounded to [96, 288]")


def main():
    if PILOT_FILE.exists():
        raise FileExistsError(f"{PILOT_FILE} exists; the pilot is never re-run over it")
    pinned = {name: sha(ROOT / name) for name in ANALYSIS_CODE}           # hashed before anything runs
    settings = protocol_settings(pilot=True)
    if settings["test_seed"] != SMOKE_SEEDS_7_7E["pilot"]:
        raise AssertionError("the pilot must use the dedicated pilot seed")
    device = pick_device()
    libs, models = libraries(), load_networks(device)
    started = time.time()
    calibration = calibrate(settings, libs, models, device)
    calibration_seconds = time.time() - started
    started = time.time()
    raw, _ = evaluate_test(settings, models, calibration, device, None, scenes=PILOT_SCENES)
    seconds = (time.time() - started) / PILOT_SCENES
    table, choice = metric_table(raw)
    stats = {}
    for cid in ("A1_arbiter_vs_fixed_prior", "A2_arbiter_vs_verification", "A3_arbiter_vs_library"):
        d = contrast_differences(next(e for e in CONTRASTS if e["id"] == cid), table)
        d = d[np.isfinite(d)]
        stats[cid] = {"sd": float(d.std(ddof=1)) if len(d) >= 2 else None, "defined_fraction": len(d) / PILOT_SCENES}
    sse = squared_error_sums(raw, GROUPS["all_families"], choice)
    halves = {}
    for name in ("removed_strip_arbiter", "closure_arbiter"):
        e = ratio_estimate(*ratio_terms(sse, RATIOS[name]), 2000, BOOTSTRAP_SEED_7_7E)
        halves[name] = (e["high"] - e["low"]) / 2 if e["estimable"] else None
    needed = BOUNDS[0]
    for cid, entry in stats.items():
        if entry["sd"] is None:
            needed = BOUNDS[1]
            continue
        n = (1.96 * entry["sd"] / TARGETS[cid]) ** 2 / max(entry["defined_fraction"], 1e-9)
        needed = max(needed, int(np.ceil(n / 12) * 12))
    for name, half in halves.items():
        needed = BOUNDS[1] if half is None else max(needed, int(np.ceil(PILOT_SCENES * (half / TARGETS[name]) ** 2 / 12) * 12))
    chosen = int(min(max(needed, BOUNDS[0]), BOUNDS[1]))
    projected = {cid: None if e["sd"] is None else 1.96 * e["sd"] / np.sqrt(chosen * e["defined_fraction"])
                 for cid, e in stats.items()}
    projected.update({name: None if half is None else half * np.sqrt(PILOT_SCENES / chosen) for name, half in halves.items()})
    gate = calibration["gate"]
    changed = [name for name, digest in pinned.items() if sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"analysis code changed while the pilot ran: {changed}; nothing was written")
    write_json(PILOT_FILE, {
        "label": "POWER PILOT on the dedicated pilot seed; not test data and not evidence",
        "seed": settings["test_seed"], "scenes": PILOT_SCENES, "rule": RULE, "targets": TARGETS, "bounds": BOUNDS,
        "scene_level_sd_and_defined_fraction": stats, "ratio_bootstrap_half_width_at_pilot": halves,
        "chosen_test_scenes": chosen, "projected_95_half_width_at_chosen_n": projected, "seconds_per_scene": seconds,
        "calibration_seconds": calibration_seconds, "estimated_evaluation_minutes": chosen * seconds / 60,
        "gate_selected_on_validation": {key: gate[key] for key in ("a", "b", "epsilon", "verification", "brier",
                                                                   "best_brier_by_verification", "selected_at_grid_edge")},
        "fixed_prior_selected_on_validation": {key: gate["fixed_prior"][key]
                                               for key in ("a", "epsilon", "verification", "brier",
                                                           "best_brier_by_verification", "selected_at_grid_edge")},
        "sha256_at_pilot": pinned,
        "note": "means and ratio estimates are deliberately not recorded"})
    print(json.dumps({"chosen_test_scenes": chosen, "projected": projected, "seconds_per_scene": seconds}, indent=1))


if __name__ == "__main__":
    main()
