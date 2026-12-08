"""Stage 9 (integrated): post-hoc descriptions of the confirmatory test run. Not part of the frozen analysis.

Written after the test outcome was seen, so nothing here is confirmatory, and no verdict or frozen contrast changes. It
reads only a run's saved files (`settings_used.json`, `metamers.json`, `raw.npz`) and writes only OUTPUT. It adds two
descriptions the frozen summary gives without an interval or not at all:

- **R4 per kind:** the within-pair share of R4's design, over the camera pairs alone and over the sonar pairs alone,
  with the primary's own pair bootstrap (`pair_picks`, the frozen bootstrap seed and replicate count) drawn over each
  kind's pairs. The frozen summary gives the per-kind shares without intervals.
- **R5's region:** the share of test sequences whose last frame has box pixels the camera does not see
  (`camera_unseen_now`), and those pixels' share of every last-frame box pixel, from the saved per-bin counts. The
  reading rule written before the test (research/stage_9/PROGRESS.md, 04:58 EST) asks for the first with R5.

    PYTHONPATH=src:. .venv/bin/python experiments/stage_9_integrated_post_hoc.py \\
        results/stage_9_integrated/20261208_integrated_test_v2
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

from experiments.stage_7_2 import clean_json, sha, write_json  # noqa: E402
from experiments.stage_9_2 import regions_with_classes  # noqa: E402
from experiments.stage_9_integrated import detection  # noqa: E402

OUTPUT = ROOT / "research" / "stage_9_integrated" / "post_hoc_test_v2.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run")
    args = parser.parse_args()
    run = (ROOT / args.run).resolve()
    settings = json.loads((run / "settings_used.json").read_text())
    metamers = json.loads((run / "metamers.json").read_text())[0]
    out = {"note": "post hoc, written after the test outcome was seen; descriptive only, no verdict",
           "run": str(run.relative_to(ROOT)),
           "inputs_sha256": {name: sha(run / name) for name in ("settings_used.json", "metamers.json", "raw.npz")},
           "R4_by_kind": {}}
    for kind in ("camera", "sonar"):
        entry = detection({kind: metamers.get(kind, [])}, settings)
        out["R4_by_kind"][kind] = {k: entry[k] for k in ("estimate", "low", "high", "null", "pairs")}
    counts = np.load(run / "raw.npz")["counts_last"]          # [scenes, sequences, bins], the last frame
    regions = regions_with_classes()
    box = counts[..., np.asarray(regions["box"])].sum(-1)
    unseen = counts[..., np.asarray(regions["camera_unseen_now"])].sum(-1)
    out["R5_region"] = {"share_of_sequences_with_camera_unseen_now_pixels": float((unseen > 0).mean()),
                        "share_of_last_frame_box_pixels": float(unseen.sum() / box.sum()),
                        "sequences": int(unseen.size)}
    write_json(OUTPUT, clean_json(out))
    print(json.dumps(clean_json(out), indent=1))


if __name__ == "__main__":
    main()
