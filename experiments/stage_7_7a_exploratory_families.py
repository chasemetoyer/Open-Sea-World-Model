"""POST HOC exploratory analysis 2 of Stage 7.7A (not prespecified; decided after the verdicts were seen).

Usage, from the repository root (only after the frozen run exists):
  .venv/bin/python experiments/stage_7_7a_exploratory_families.py

Question (raised in the final review): is the headline ratio, a ratio of summed squared error over the six
unfamiliar families, driven by one family with large objects and large network error (scale 20)? Same
definitions as the frozen runner (ratio of sums over shapes, conditions and scenes; joint scene bootstrap,
2,000 resamples), computed separately for each family and for two family groups:
- shape-unfamiliar: polygons, geometry, combined
- size or motion only: scale 10, scale 20, motion

Reads only saved files; never touches test data or models.
Output: results/stage_7_7a/20261129_memory_v1_exploratory_families/.
"""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import write_json
from experiments.stage_7_7a import BOOTSTRAP_SEED_7_7A, DISCOVERY_FAMILIES, RATIOS, ratio_estimate, ratio_terms, seed_average

RUN = ROOT / "results" / "stage_7_7a" / "20261129_memory_v1"
OUTPUT = ROOT / "results" / "stage_7_7a" / "20261129_memory_v1_exploratory_families"
GROUPS = {"polygons": ["polygons"], "geometry": ["geometry"], "combined": ["combined"], "scale_10": ["scale_10"],
          "scale_20": ["scale_20"], "motion": ["motion"], "familiar (not unfamiliar; for reference)": ["familiar"],
          "shape-unfamiliar (polygons, geometry, combined)": ["polygons", "geometry", "combined"],
          "size or motion only (scale_10, scale_20, motion)": ["scale_10", "scale_20", "motion"],
          "all six unfamiliar (= the frozen headline)": ["polygons", "scale_10", "scale_20", "geometry", "motion", "combined"]}
ESTIMANDS = ("share_memory", "share_predictive", "share_never_seen", "removed_memory_mem_est", "removed_hidden_hybrid")


def main():
    if not (RUN / "summary.json").exists():
        raise FileNotFoundError("run the frozen Stage 7.7A evaluation first")
    if OUTPUT.exists():
        raise FileExistsError(f"{OUTPUT} exists; exploratory outputs are never overwritten")
    raw = dict(np.load(RUN / "raw_metrics.npz"))
    sse_all = raw["sums"][..., 2] + raw["sums"][..., 3]           # [scene, family, shape, condition, instance, region]
    results = {}
    for group, members in GROUPS.items():
        index = [DISCOVERY_FAMILIES.index(f) for f in members]
        sse = sse_all[:, index].sum((1, 2, 3))                     # [scene, instance, region]
        sse = seed_average(sse[:, :, None], list(raw["predictors"]), 1)[:, :, 0]
        results[group] = {name: ratio_estimate(*ratio_terms(sse, RATIOS[name]), 2000, BOOTSTRAP_SEED_7_7A) for name in ESTIMANDS}
    OUTPUT.mkdir()
    write_json(OUTPUT / "exploratory.json", {"label": "POST HOC exploratory analysis 2 (not prespecified): ratio estimands "
                                                      "per family and family group", "results": results})
    lines = ["# Stage 7.7A exploratory 2 (post hoc): ratio estimands per family", "",
             "Same definitions as the frozen runner (conditions pooled), computed per family or family group from "
             "`raw_metrics.npz`. Not prespecified.", "",
             "| family or group | " + " | ".join(ESTIMANDS) + " |", "|---|" + "---|" * len(ESTIMANDS)]
    for group, entry in results.items():
        cells = [f"{e['estimate']:.3f} [{e['low']:.3f}, {e['high']:.3f}]" if e["estimable"] else "not estimable"
                 for e in (entry[name] for name in ESTIMANDS)]
        lines.append(f"| {group} | " + " | ".join(cells) + " |")
    (OUTPUT / "EXPLORATORY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
