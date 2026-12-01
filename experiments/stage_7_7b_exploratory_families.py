"""POST HOC exploratory analysis of Stage 7.7B (not prespecified; decided after the verdicts were seen).

Usage, from the repository root (only after the frozen run exists):
  .venv/bin/python experiments/stage_7_7b_exploratory_families.py

Question: in the prespecified size-or-motion group, the per-scene contrasts (every scene weighs equally) and the
ratio estimands (squared errors summed over scenes, so scenes with more hidden pixels weigh more) disagree in
sign for the completion region. Which families drive the ratios? Same definitions as the frozen runner (ratio
of sums over the family's shapes, conditions and scenes; joint scene bootstrap, 2,000 resamples), computed for
each family separately, next to the per-scene mean completion-region plain Brier of the same predictors.

Reads only saved files; never touches test data or models.
Output: results/stage_7_7b/20261129_completion_v1_exploratory_families/.
"""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import write_json
from experiments.stage_7_7b import (
    BOOTSTRAP_SEED_7_7B, DISCOVERY_FAMILIES, ratio_estimate, ratio_terms, squared_error_sums,
)

RUN = ROOT / "results" / "stage_7_7b" / "20261129_completion_v1"
OUTPUT = ROOT / "results" / "stage_7_7b" / "20261129_completion_v1_exploratory_families"
LABELS = ("near", "smooth", "convex")


def main():
    if not (RUN / "summary.json").exists():
        raise FileNotFoundError("run the frozen Stage 7.7B evaluation first")
    if OUTPUT.exists():
        raise FileExistsError(f"{OUTPUT} exists; exploratory outputs are never overwritten")
    raw = dict(np.load(RUN / "raw_metrics.npz"))
    means = json.loads((RUN / "summary.json").read_text())["means"]
    results = {}
    for family in DISCOVERY_FAMILIES:
        sse = squared_error_sums(raw, (family,))
        entry = {}
        for region in ("completion", "strip"):
            for label in LABELS:
                spec = {"numerator": ("gain", region, label), "denominator": ("excess", region)}
                entry[f"removed_{region}_{label}"] = ratio_estimate(*ratio_terms(sse, spec), 2000, BOOTSTRAP_SEED_7_7B)
        entry["mean_completion_brier"] = {label: means[family]["all"][label]["completion"]["brier"]
                                          for label in ("v2_temporal", "hybrid", *LABELS, "family_oracle")}
        results[family] = entry
    OUTPUT.mkdir()
    write_json(OUTPUT / "exploratory.json", {"label": "POST HOC exploratory analysis (not prespecified): ratio estimands "
                                                      "per family", "results": results})
    names = [f"removed_{region}_{label}" for region in ("completion", "strip") for label in LABELS]
    lines = ["# Stage 7.7B exploratory (post hoc): ratio estimands per family", "",
             "Same definitions as the frozen runner (conditions pooled), computed per family from `raw_metrics.npz`. "
             "Ratios sum squared errors over scenes (pixel-weighted); the last column is the per-scene mean plain Brier "
             "in the completion region (scene-weighted). Not prespecified.", "",
             "| family | " + " | ".join(names) + " | mean completion Brier: network / smooth / convex / oracle |",
             "|---|" + "---|" * (len(names) + 1)]
    for family, entry in results.items():
        cells = [f"{entry[n]['estimate']:.3f} [{entry[n]['low']:.3f}, {entry[n]['high']:.3f}]" if entry[n]["estimable"]
                 else "not estimable" for n in names]
        brier = entry["mean_completion_brier"]
        cells.append(" / ".join(f"{brier[l]:.3f}" for l in ("v2_temporal", "smooth", "convex", "family_oracle")))
        lines.append(f"| {family} | " + " | ".join(cells) + " |")
    (OUTPUT / "EXPLORATORY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
