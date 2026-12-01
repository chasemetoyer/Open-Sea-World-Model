"""Stage 7.4/7.6-v2 power pilot on dedicated smoke seeds (never test data).

Usage, from the repository root, after part 1 has finished training:
  .venv/bin/python experiments/stage_7_4_7_6_v2_pilot.py --run results/stage_7_4_7_6_v2/<run>

Evaluates the real predictors (the part-1 v2 models, the Stage 7.1-v2 networks, the frozen
models and the matched references) on PILOT_SCENES scenes of each part, rendered from the
dedicated pilot seeds SMOKE_SEEDS_RETEST["pilot_forecasting"] / ["pilot_discovery"]. For the
four primary contrasts it estimates the scene-level SD of the paired high - clean differences
and the fraction of scenes on which each is defined, then applies RULE (fixed in this file
before the pilot ran) to choose the number of test scenes of each part.

Every contrast, metric and decision rule was written into experiments/stage_7_4_7_6_v2.py
before this pilot ran (its sha256 at pilot time is recorded); the pilot sets only the two scene
counts. It records SDs, defined fractions, required scene counts and timing, never the mean
differences, so the direction of the effects is not seen before the protocol is frozen. Writes
research/stage_7_4_7_6_v2/power_pilot.json (never overwritten). Not evidence.
"""
import argparse
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import pick_device, sha, write_json
from experiments.stage_7_4_7_6_v2 import (
    CONDITION_NAMES, CONTRASTS, PILOT_FILE, RENDERER_NAMES, RESULTS_DIR, ReferenceCache, check_training,
    contrast_differences, discovery_scene, discovery_table, forecasting_scene, forecasting_table, instances,
    load_models, protocol_settings, reference_for, D_FORECAST_LABELS, D_RECON_LABELS, F_JOINT_LABELS,
    F_MARGINAL_LABELS, F_NLL_LABELS,
)
from src.underwater_benchmark import FAMILIAR_SHAPES, frozen_polygon_family, standard_templates
from src.underwater_environment import CONDITIONS
from src.underwater_retest_v2 import SMOKE_SEEDS_RETEST

PILOT_SCENES = {"forecasting": 45, "discovery": 36}
TARGET_HALF_WIDTH = {"F1_forecaster_brier": .00025, "F1_cvae_energy": .0008,
                     "D1_polygons_unseen": .0025, "D1_polygons_deep": .004}
BOUNDS = {"forecasting": (150, 450), "discovery": (96, 288)}
MULTIPLE = {"forecasting": 3, "discovery": 12}
RULE = ("for each part, N = the smallest multiple of 3 (forecasting) or 12 (discovery: 3 occluder widths x 4 polygon "
        "pairs) such that 1.96 * SD / sqrt(N * f) <= target for both of the part's primary contrasts, where SD is the "
        "scene-level SD of the paired high - clean difference on the pilot scenes and f the fraction of scenes where it "
        "is defined; targets: F1_forecaster_brier 0.00025, F1_cvae_energy 0.0008, D1_polygons_unseen 0.0025, "
        "D1_polygons_deep 0.004; bounded to [150, 450] (forecasting) and [96, 288] (discovery). The upper bounds keep "
        "the single evaluation near 3 hours at the smoke-run timing (about 12-15 s per scene and part)")
PRIMARY = {"forecasting": ("F1_forecaster_brier", "F1_cvae_energy"), "discovery": ("D1_polygons_unseen", "D1_polygons_deep")}


def required_scenes(part, stats):
    low, high = BOUNDS[part]
    step = MULTIPLE[part]
    needed = low
    for cid in PRIMARY[part]:
        entry = stats[cid]
        n = (1.96 * entry["sd"] / TARGET_HALF_WIDTH[cid]) ** 2 / entry["defined_fraction"]
        needed = max(needed, int(np.ceil(n / step) * step))
    return int(min(max(needed, low), high))


def pilot_raws(settings, models, device):
    raws, seconds = {}, {}
    references = {(r, c): reference_for(r, standard_templates(FAMILIAR_SHAPES), CONDITIONS[c])
                  for r in RENDERER_NAMES for c in CONDITION_NAMES}
    started = time.time()
    parts = [forecasting_scene(settings, scene, models, references, device) for scene in range(PILOT_SCENES["forecasting"])]
    seconds["forecasting"] = (time.time() - started) / PILOT_SCENES["forecasting"]
    raws["forecasting"] = {"marginal": np.stack([p[0] for p in parts]), "joint": np.stack([p[1] for p in parts]),
                           "nll": np.stack([p[2] for p in parts]),
                           "marginal_predictors": np.array(instances(settings, F_MARGINAL_LABELS)),
                           "joint_predictors": np.array(instances(settings, F_JOINT_LABELS)),
                           "nll_predictors": np.array(instances(settings, F_NLL_LABELS))}
    polygons, cache = frozen_polygon_family(), ReferenceCache()
    started = time.time()
    parts = [discovery_scene(settings, scene, models, cache, polygons, device) for scene in range(PILOT_SCENES["discovery"])]
    seconds["discovery"] = (time.time() - started) / PILOT_SCENES["discovery"]
    raws["discovery"] = {"recon": np.stack([p[0] for p in parts]), "forecast": np.stack([p[1] for p in parts]),
                         "recon_predictors": np.array(instances(settings, D_RECON_LABELS)),
                         "forecast_predictors": np.array(instances(settings, D_FORECAST_LABELS))}
    return raws, seconds


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", type=Path, required=True, help="run folder whose part-1 training has finished")
    args = parser.parse_args()
    if PILOT_FILE.exists():
        raise FileExistsError(f"{PILOT_FILE} exists; the pilot is never re-run over it")
    run = args.run.resolve()
    run.relative_to(RESULTS_DIR)
    settings = protocol_settings(pilot=True)
    if settings["test_seeds"] != {"forecasting": SMOKE_SEEDS_RETEST["pilot_forecasting"],
                                  "discovery": SMOKE_SEEDS_RETEST["pilot_discovery"]}:
        raise AssertionError("the pilot must use the dedicated pilot seeds")
    settings["test_scenes"] = dict(PILOT_SCENES)
    check_training(run, settings)
    device = pick_device()
    models = load_models(run, settings["training_protocol"]["settings"], device)
    raws, seconds = pilot_raws(settings, models, device)
    tables = {"forecasting": forecasting_table(raws["forecasting"]), "discovery": discovery_table(raws["discovery"])}
    stats = {}
    for part, ids in PRIMARY.items():
        for cid in ids:
            d = contrast_differences(next(e for e in CONTRASTS if e["id"] == cid), tables)
            d = d[np.isfinite(d)]
            stats[cid] = {"sd": float(d.std(ddof=1)), "defined_fraction": len(d) / PILOT_SCENES[part]}
    chosen = {part: required_scenes(part, stats) for part in PRIMARY}
    projected = {cid: 1.96 * entry["sd"] / np.sqrt(chosen[next(p for p, ids in PRIMARY.items() if cid in ids)]
                                                    * entry["defined_fraction"])
                 for cid, entry in stats.items()}
    write_json(PILOT_FILE, {
        "label": "POWER PILOT on dedicated smoke seeds; not test data and not evidence",
        "seeds": settings["test_seeds"], "scenes": PILOT_SCENES, "run": str(run.relative_to(ROOT)),
        "rule": RULE, "targets": TARGET_HALF_WIDTH, "bounds": BOUNDS,
        "scene_level_sd_and_defined_fraction": stats, "chosen_test_scenes": chosen,
        "projected_95_half_width_at_chosen_n": projected, "seconds_per_scene": seconds,
        "estimated_evaluation_hours": sum(chosen[p] * seconds[p] for p in chosen) / 3600,
        "sha256_at_pilot": {name: sha(ROOT / name) for name in ("experiments/stage_7_4_7_6_v2.py", "src/underwater_retest_v2.py",
                                                                 "experiments/stage_7_4_7_6_v2_pilot.py")},
        "note": "mean differences are deliberately not recorded"})
    print(json.dumps({"chosen_test_scenes": chosen, "seconds_per_scene": seconds, "projected_half_width": projected}, indent=1))


if __name__ == "__main__":
    main()
