"""POST HOC exploratory analysis of Stage 7.7A (not prespecified; decided after the verdicts were seen).

Usage, from the repository root (only after the frozen run exists):
  .venv/bin/python experiments/stage_7_7a_exploratory.py

Question: how do the prespecified ratio estimands (shares of the network's hidden-region excess over the
family oracle, and the fractions removed by memory) differ between clean, low and high water? Same
definitions as the frozen runner (ratio of sums over the six unfamiliar families, shapes and scenes; joint
scene bootstrap, 2,000 resamples), computed separately for each condition from the saved raw metrics.
Reads only saved files; never touches test data or models.
Output: results/stage_7_7a/20261129_memory_v1_exploratory/.
"""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import write_json
from experiments.stage_7_7a import (
    BOOTSTRAP_SEED_7_7A, CONDITION_NAMES, DISCOVERY_FAMILIES, RATIOS, SHIFTED_FAMILIES, ratio_estimate, ratio_terms,
    seed_average,
)

RUN = ROOT / "results" / "stage_7_7a" / "20261129_memory_v1"
OUTPUT = ROOT / "results" / "stage_7_7a" / "20261129_memory_v1_exploratory"


def main():
    if not (RUN / "summary.json").exists():
        raise FileNotFoundError("run the frozen Stage 7.7A evaluation first")
    if OUTPUT.exists():
        raise FileExistsError(f"{OUTPUT} exists; exploratory outputs are never overwritten")
    raw = dict(np.load(RUN / "raw_metrics.npz"))
    sse_all = raw["sums"][..., 2] + raw["sums"][..., 3]           # [scene, family, shape, condition, instance, region]
    unfamiliar = [DISCOVERY_FAMILIES.index(f) for f in SHIFTED_FAMILIES]
    results = {}
    for c, condition in enumerate(CONDITION_NAMES):
        sse = sse_all[:, unfamiliar][:, :, :, c].sum((1, 2))       # [scene, instance, region]
        sse = seed_average(sse[:, :, None], list(raw["predictors"]), 1)[:, :, 0]
        results[condition] = {name: ratio_estimate(*ratio_terms(sse, spec), 2000, BOOTSTRAP_SEED_7_7A) for name, spec in RATIOS.items()}
    OUTPUT.mkdir()
    write_json(OUTPUT / "exploratory.json", {"label": "POST HOC exploratory analysis (not prespecified): ratio estimands by "
                                                      "water condition", "results": results})
    lines = ["# Stage 7.7A exploratory (post hoc): ratio estimands by water condition", "",
             "Same definitions as the frozen runner, computed separately per condition from `raw_metrics.npz`. Not prespecified.", "",
             "| estimand | clean | low | high |", "|---|---|---|---|"]
    for name in RATIOS:
        cells = []
        for condition in CONDITION_NAMES:
            e = results[condition][name]
            cells.append(f"{e['estimate']:.3f} [{e['low']:.3f}, {e['high']:.3f}]" if e["estimable"] else "not estimable")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    (OUTPUT / "EXPLORATORY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
