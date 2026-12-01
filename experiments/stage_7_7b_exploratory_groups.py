"""POST HOC exploratory analysis 2 of Stage 7.7B (not prespecified; decided after the verdicts were seen).

Usage, from the repository root (only after the frozen run exists):
  .venv/bin/python experiments/stage_7_7b_exploratory_groups.py

Questions raised in the final review of the write-up:
1. For each prespecified family group, how much of the network's whole-strip excess over the family oracle does
   memory alone (the 7.7A hybrid) remove, and how much does each prior add beyond it? (The frozen run reports these
   only for the six unfamiliar families pooled.)
2. Where do the structure differences come from? Share of the summed squared-error difference (near minus smooth,
   near minus convex) on the whole strip that lies in the far region (hidden background outside the dilated box).
Same definitions as the frozen runner (ratio of sums over the group's families, shapes, conditions and scenes;
joint scene bootstrap, 2,000 resamples).

Reads only saved files; never touches test data or models.
Output: results/stage_7_7b/20261129_completion_v1_exploratory_groups/.
"""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import write_json
from experiments.stage_7_7b import (
    BOOTSTRAP_SEED_7_7B, GROUPS, LABELS, REGION_LIST, ratio_estimate, ratio_terms, squared_error_sums,
)

RUN = ROOT / "results" / "stage_7_7b" / "20261129_completion_v1"
OUTPUT = ROOT / "results" / "stage_7_7b" / "20261129_completion_v1_exploratory_groups"


def interval_text(entry):
    return f"{entry['estimate']:.3f} [{entry['low']:.3f}, {entry['high']:.3f}]" if entry["estimable"] else "not estimable"


def main():
    if not (RUN / "summary.json").exists():
        raise FileNotFoundError("run the frozen Stage 7.7B evaluation first")
    if OUTPUT.exists():
        raise FileExistsError(f"{OUTPUT} exists; exploratory outputs are never overwritten")
    raw = dict(np.load(RUN / "raw_metrics.npz"))
    results = {"strip_ratios": {}, "far_share_of_structure_difference": {}}
    for group, members in GROUPS.items():
        sse = squared_error_sums(raw, members)
        entry = {}
        for label in ("hybrid", "near", "smooth", "convex"):
            spec = {"numerator": ("gain", "strip", label), "denominator": ("excess", "strip")}
            entry[f"removed_strip_{label}"] = ratio_estimate(*ratio_terms(sse, spec), 2000, BOOTSTRAP_SEED_7_7B)
        for label in ("near", "smooth", "convex"):
            spec = {"numerator": ("added", "strip", label), "denominator": ("excess", "strip")}
            entry[f"added_strip_{label}"] = ratio_estimate(*ratio_terms(sse, spec), 2000, BOOTSTRAP_SEED_7_7B)
        results["strip_ratios"][group] = entry
        far, strip = REGION_LIST.index("far"), REGION_LIST.index("strip")
        shares = {}
        for label in ("smooth", "convex"):
            difference = sse[:, LABELS.index("near")] - sse[:, LABELS.index(label)]   # [scene, region]
            shares[f"near_minus_{label}"] = ratio_estimate(difference[:, far], difference[:, strip], 2000, BOOTSTRAP_SEED_7_7B)
        results["far_share_of_structure_difference"][group] = shares
    OUTPUT.mkdir()
    write_json(OUTPUT / "exploratory.json", {"label": "POST HOC exploratory analysis 2 (not prespecified): strip ratios per "
                                                      "family group and the far region's share of the structure differences",
                                             "results": results})
    names = ["removed_strip_hybrid", "removed_strip_near", "removed_strip_smooth", "removed_strip_convex",
             "added_strip_near", "added_strip_smooth", "added_strip_convex"]
    lines = ["# Stage 7.7B exploratory 2 (post hoc): strip ratios per family group", "",
             "Same definitions as the frozen runner, computed per prespecified family group from `raw_metrics.npz`. "
             "Not prespecified.", "",
             "| group | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for group, entry in results["strip_ratios"].items():
        lines.append(f"| {group} | " + " | ".join(interval_text(entry[n]) for n in names) + " |")
    lines += ["", "## Far region's share of the summed squared-error difference on the strip", "",
              "Numerator: the difference (near minus prior) summed over the far region (hidden background outside the "
              "dilated box); denominator: the same difference summed over the whole strip.", "",
              "| group | near − smooth | near − convex |", "|---|---|---|"]
    for group, shares in results["far_share_of_structure_difference"].items():
        lines.append(f"| {group} | {interval_text(shares['near_minus_smooth'])} | {interval_text(shares['near_minus_convex'])} |")
    (OUTPUT / "EXPLORATORY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
