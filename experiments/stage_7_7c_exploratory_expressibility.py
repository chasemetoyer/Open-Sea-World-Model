"""POST HOC exploratory analysis of Stage 7.7C (not prespecified; decided after the verdicts were seen).

Usage, from the repository root (only after the frozen run exists):
  .venv/bin/python experiments/stage_7_7c_exploratory_expressibility.py

Question: does explicit inference with the library win where the library can express the shape? The frozen run
reports the expressibility covariate (best IoU of a test template with any library shape) only descriptively. Here:
1. per family: the prespecified strip contrasts library - hybrid_broad (P1) and library - smooth (P2) next to the
   family's mean expressibility;
2. held-out compositions: per scene, the mean expressibility of the scene's two shapes against the scene's strip
   difference library - hybrid_broad (Spearman correlation; and the mean difference in the lower and upper halves
   of expressibility, with scene-bootstrap intervals).
The held-out shapes are regenerated from the frozen protocol's seed (geometry only; nothing is rendered).

Reads only saved files and regenerates only the frozen held-out templates; never touches models.
Output: results/stage_7_7c/20261130_compositional_v1_exploratory_expressibility/.
"""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import write_json
from experiments.stage_7_7c import (
    BOOTSTRAP_SEED_7_7C, FAMILIES, TABLE_FAMILIES, compositions_shapes, contrast_differences, libraries, metric_table,
)
from src.underwater_compositional import best_iou
from src.underwater_metrics import paired_bootstrap

RUN = ROOT / "results" / "stage_7_7c" / "20261130_compositional_v1"
OUTPUT = ROOT / "results" / "stage_7_7c" / "20261130_compositional_v1_exploratory_expressibility"


def spearman(x, y):
    rank = lambda v: np.argsort(np.argsort(v)).astype(float)
    return float(np.corrcoef(rank(x), rank(y))[0, 1])


def main():
    if not (RUN / "summary.json").exists():
        raise FileNotFoundError("run the frozen Stage 7.7C evaluation first")
    if OUTPUT.exists():
        raise FileExistsError(f"{OUTPUT} exists; exploratory outputs are never overwritten")
    settings = json.loads((RUN / "protocol_used.json").read_text())
    summary = json.loads((RUN / "summary.json").read_text())
    express = json.loads((RUN / "expressibility.json").read_text())
    contrasts = {(e["id"]): e for e in summary["contrasts"]}
    per_family = {}
    for family in FAMILIES[:-1]:
        values = list(express[family].values())
        per_family[family] = {"mean_expressibility": float(np.mean(values)),
                              "library_minus_broad_network": contrasts[f"P1_{family}"],
                              "library_minus_smooth": contrasts[f"P2_{family}"]}
    raw = dict(np.load(RUN / "raw_metrics.npz"))
    table = metric_table(raw)
    spec = {"first": "library", "second": "hybrid_broad", "region": "strip", "family": "held_out_compositions",
            "metric": "brier", "condition": "all"}
    difference = contrast_differences(spec, table)                      # per scene
    library = libraries()["library"]
    shapes = compositions_shapes(settings)
    iou = np.array([best_iou(library, shape) for shape in shapes]).reshape(-1, 2).mean(1)
    lower = iou <= np.median(iou)
    compositions = {"scenes": int(len(iou)), "spearman_expressibility_vs_difference": spearman(iou, difference),
                    "median_expressibility": float(np.median(iou)),
                    "lower_half": paired_bootstrap(difference[lower], 2000, BOOTSTRAP_SEED_7_7C),
                    "upper_half": paired_bootstrap(difference[~lower], 2000, BOOTSTRAP_SEED_7_7C)}
    OUTPUT.mkdir()
    write_json(OUTPUT / "exploratory.json", {"label": "POST HOC exploratory analysis (not prespecified): library advantage "
                                                      "against expressibility", "per_family": per_family,
                                             "compositions": compositions})
    fmt = lambda e: f"{e['mean']:+.5f} [{e['low']:+.5f}, {e['high']:+.5f}]"
    lines = ["# Stage 7.7C exploratory (post hoc): does the library win where it can express the shape?", "",
             "Not prespecified. Strip plain Brier differences (negative = library better).", "",
             "| family | mean expressibility (best IoU) | library − broad network | library − smooth |", "|---|---:|---|---|"]
    for family, entry in sorted(per_family.items(), key=lambda kv: -kv[1]["mean_expressibility"]):
        lines.append(f"| {family} | {entry['mean_expressibility']:.3f} | {fmt(entry['library_minus_broad_network'])} | "
                     f"{fmt(entry['library_minus_smooth'])} |")
    lines += ["", "## Held-out compositions, per scene", "",
              f"- Spearman correlation of the scene's mean expressibility with library − broad network: "
              f"{compositions['spearman_expressibility_vs_difference']:+.3f} ({compositions['scenes']} scenes)",
              f"- scenes at or below the median expressibility ({compositions['median_expressibility']:.3f}): "
              f"{fmt(compositions['lower_half'])}",
              f"- scenes above it: {fmt(compositions['upper_half'])}"]
    (OUTPUT / "EXPLORATORY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
