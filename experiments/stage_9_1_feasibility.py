"""Stage 9.1 feasibility probes, on dedicated smoke seeds only, before the test protocol is frozen.

Usage, from the repository root:
  .venv/bin/python experiments/stage_9_1_feasibility.py --metamers --output results/stage_9_1/<probe>
  .venv/bin/python experiments/stage_9_1_feasibility.py --timing --output results/stage_9_1/<probe>

--metamers measures the metamer search's yield per kind (pairs accepted against draws tried, with rejection reasons).
It also checks K1 and K2 on METAMER_PAIRS["test"] pairs per kind. No network is needed. This sets nothing; it only
shows whether the pre-registered rules can deliver the test run's pair counts.

--timing times the full evaluation of one scene (scene 0 of the feasibility seeds) with the trained FusionNet. The power
pilot uses the time per scene to apply its time cap.
"""
import argparse
import json
from multiprocessing import get_context
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import pick_device, write_json
from experiments.stage_8_4_train import experience
from experiments.stage_9_1 import (
    ACOUSTIC, METAMER_PAIRS, NOMINAL, OPTICAL, RESULTS_DIR, SMOKE_SEEDS_9_1, WORKERS, evaluation_context, metamer_set,
    metamer_task, packets_equal, protocol_settings, scene_evaluation, sensor_identical,
)
from src.underwater_fusion_kit import METAMER_KINDS


def probe_metamers(output):
    settings = {"metamer_seed": SMOKE_SEEDS_9_1["feasibility_metamers"],
                "metamer_shapes_seed": SMOKE_SEEDS_9_1["feasibility_metamer_shapes"],
                "metamer_pairs": METAMER_PAIRS["test"]}
    started = time.time()
    with get_context("spawn").Pool(WORKERS) as pool:
        context = {"pool": pool, "experience": experience()}
        pairs, stats = metamer_set(settings, context)
        search_seconds = time.time() - started
        result = {"settings": settings, "search_seconds": search_seconds, "kinds": {}}
        for kind in METAMER_KINDS:
            members = pool.map(metamer_task, [(a, b) for _, a, b, _ in pairs[kind]])
            k1, k2 = [], []
            for (render_a, render_b) in members:
                camera_same = sensor_identical(render_a, render_b, "camera", OPTICAL)
                sonar_same = sensor_identical(render_a, render_b, "sonar", ACOUSTIC)
                k1.append({"camera": camera_same, "sonar": sonar_same, "double": camera_same and sonar_same}[kind])
                if kind == "camera":
                    k2.append(not packets_equal(render_a["sonar"][NOMINAL[1]], render_b["sonar"][NOMINAL[1]]))
                elif kind == "sonar":
                    k2.append(not packets_equal(render_a["camera"][NOMINAL[0]], render_b["camera"][NOMINAL[0]]))
            result["kinds"][kind] = {**stats[kind], "accept_rate": stats[kind]["accepted"] / stats[kind]["tried"],
                                     "K1_identical_share": float(np.mean(k1)) if k1 else None,
                                     "K2_other_sensor_differs_share": float(np.mean(k2)) if k2 else None,
                                     "edit_pixels": [int(e.sum()) for *_, e in pairs[kind]],
                                     "families_of_base": ["familiar" if i % 2 == 0 else "grammar"
                                                          for i, *_ in pairs[kind]]}
    result["seconds"] = time.time() - started
    write_json(output / "metamers.json", result)
    print(json.dumps({k: {x: v[x] for x in ("accepted", "tried", "accept_rate", "K1_identical_share",
                                             "K2_other_sensor_differs_share", "rejections")}
                      for k, v in result["kinds"].items()}, indent=1))
    print(f"search {search_seconds:.0f} s, total {result['seconds']:.0f} s")


def probe_timing(output):
    settings = protocol_settings("smoke")
    settings.update(test_seed=SMOKE_SEEDS_9_1["feasibility"], compositions_shapes_seed=SMOKE_SEEDS_9_1["feasibility_shapes"],
                    test_scenes=2)
    device = pick_device()
    with get_context("spawn").Pool(WORKERS) as pool:
        started = time.time()
        context = evaluation_context(settings, pool, device)
        ready = time.time() - started
        started = time.time()
        arrays, _, _, _ = scene_evaluation(settings, 0, context)
        seconds = time.time() - started
    result = {"context_seconds": ready, "scene_seconds": seconds, "device": str(device),
              "shapes": {k: list(v.shape) for k, v in arrays.items()}}
    write_json(output / "timing.json", result)
    print(json.dumps(result, indent=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    probe = parser.add_mutually_exclusive_group(required=True)
    probe.add_argument("--metamers", action="store_true")
    probe.add_argument("--timing", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.relative_to(RESULTS_DIR)
    output.mkdir(parents=True, exist_ok=True)
    probe_metamers(output) if args.metamers else probe_timing(output)


if __name__ == "__main__":
    main()
