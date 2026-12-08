"""Fit the lit_near variant's sonar tables exactly as calibrate() step 1 does (training episodes 0..255 of Stage 8.2's
training draws, each pose), with the variant's code, and write a variant calibration folder: calibration_v1's
calibration.json (temperatures, floor, prior, reliability) with the variant's sonar_tables.npz. Run from the variant root:
  cd <variant> && PYTHONPATH=src:. <python> <this file> <output folder, relative to the variant root>"""
from multiprocessing import get_context
from pathlib import Path
import json
import shutil
import sys
import time

import numpy as np

VARIANT = Path.cwd().resolve()
sys.path.insert(0, str(VARIANT))
import experiments.stage_9_integrated as runner
from experiments.stage_7_2 import sha, write_json
from src.underwater_world_sensors import LIKELIHOOD_CODES, SonarEngine, fit_sonar_table


def main():
    assert runner.ROOT == VARIANT, (runner.ROOT, VARIANT)
    out = VARIANT / sys.argv[1]
    if out.exists():
        raise FileExistsError(out)
    source = VARIANT / runner.CALIBRATION_RUN
    record = json.loads((source / "calibration.json").read_text())
    counts = runner.CALIBRATION_COUNTS["full"]
    library, _ = runner.experience()
    began = time.time()
    tables = {}
    with get_context("spawn").Pool(runner.WORKERS) as pool:
        for name in runner.POSE_ORDER:
            tasks = [(runner.TRAIN_SEED_8_2, i, library[i], name) for i in range(counts["table_episodes"])]
            results = pool.map(runner.table_task, tasks, chunksize=4)
            engine = SonarEngine(runner.SONAR_POSES[name], runner.CONFIG)
            table, _ = fit_sonar_table(np.stack([b for b, _ in results]), np.stack([r for _, r in results]),
                                       engine.band)
            assert table.log_p.shape[1] == len(LIKELIHOOD_CODES), table.log_p.shape
            tables[name] = table.log_p
    out.mkdir(parents=True)
    np.savez_compressed(out / "sonar_tables.npz", **tables)
    shutil.copyfile(source / "calibration.json", out / "calibration.json")
    write_json(out / "variant.json", {
        "what": "PRIVILEGED-development variant calibration for the lit_near criterion "
                "(research/stage_9_integrated/dev_diagnostics/sonar_lit_near_criterion.md): calibration.json is a copy "
                "of 20261208_calibration_v1's (its temperatures, floor, prior and reliability model, unchanged); "
                "sonar_tables.npz is refitted with the lit_near likelihood codes on the same training episodes.",
        "calibration_copied_from": runner.CALIBRATION_RUN,
        "calibration_json_sha256": sha(source / "calibration.json"),
        "table_episodes": counts["table_episodes"], "likelihood_codes": list(LIKELIHOOD_CODES),
        "variant_code_sha256": {n: sha(VARIANT / n) for n in runner.ANALYSIS_CODE[:4]},
        "sonar_tables_sha256": sha(out / "sonar_tables.npz"), "seconds": time.time() - began})
    print(f"wrote {out.relative_to(VARIANT)} in {time.time() - began:.0f} s; trunk {record['trunk_checkpoint']}")


if __name__ == "__main__":
    main()
