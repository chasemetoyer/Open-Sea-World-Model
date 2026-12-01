"""POST HOC exploratory analysis of Stage 7.7E (not prespecified; decided after the verdicts were seen).

Usage, from the repository root (only after the frozen run exists):
  .venv/bin/python experiments/stage_7_7e_exploratory_split_bound.py

Questions:
1. Independent check of the decision ratio. `closure_arbiter` and `removed_strip_arbiter` are recomputed from the
   raw squared-error sums with numpy only (none of the runner's functions), and compared with summary.json.
2. How much of the arbitration gap could a PERFECT familiar/unfamiliar split close on the test scenes? The perfect
   split gives the familiar and motion families (familiar shapes) all trust in `hybrid`, and the six other families
   all trust on the broad side, split by epsilon, without verification:
   - epsilon = 0 (`library` alone on the broad side): exact, from the sources' own squared errors;
   - epsilon = 1/6 and 1/3 (the selected value): squared error is convex, so the split's squared error is at most
     the same weighted average of the three broad sources' squared errors (per pixel, per network pair). That gives
     a LOWER BOUND on the closure the split would reach, not its value.
   Same pooling as the frozen ratio: squared errors summed over shapes, conditions, the eight stored strip regions,
   families and scenes, averaged over network instances; the per-family best source is re-derived the same way.
3. Per family: where the gap, the arbiter's remaining distance to the per-family best source, and A1 sit.

Reads only saved files; generates nothing, trains nothing, touches no model. No intervals: descriptive only.
Output: results/stage_7_7e/20261130_arbitration_v1_exploratory_split_bound/ (summary.json, REPORT.md).
"""
import json
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "results/stage_7_7e/20261130_arbitration_v1"
OUT = ROOT / "results/stage_7_7e/20261130_arbitration_v1_exploratory_split_bound"
SOURCES = ("hybrid", "hybrid_broad", "smooth", "library")
LABELS = ("v2_temporal",) + SOURCES + ("uniform", "mixture", "fixed_prior", "novelty_gate", "novelty_verified",
                                       "arbiter", "family_oracle")
FAMILIAR_SHAPED = ("familiar", "motion")            # the perfect split sends these to `hybrid`
EPSILONS = {"0": 0., "1/6": 1 / 6, "1/3": 1 / 3}


def label_of(name):
    match = re.fullmatch(r"(.+)_s(\d+)", name)
    return match.group(1) if match else name


def strip_squared_errors(raw):
    """[scene, family, label]: strip squared error summed over shapes, conditions and stored regions, then averaged
    over the label's network instances."""
    sums = raw["sums"]                                   # [scene, F, S, C, instance, 8 stored regions, 6 stats]
    sse = (sums[..., 2] + sums[..., 3]).sum(axis=(2, 3, 5))          # [scene, F, instance]
    names = [label_of(str(n)) for n in raw["predictors"]]
    columns = []
    for label in LABELS:
        members = [i for i, n in enumerate(names) if n == label]
        assert members, label
        columns.append(sse[:, :, members].mean(axis=2))
    return np.stack(columns, axis=2)


def main():
    raw = np.load(RUN / "raw_metrics.npz", allow_pickle=False)
    frozen = json.loads((RUN / "summary.json").read_text())
    families = [str(f) for f in raw["families"]]
    sse = strip_squared_errors(raw)
    col = {label: sse[:, :, i] for i, label in enumerate(LABELS)}             # each [scene, F]

    # Per-family best source (PRIVILEGED, in-sample), re-derived by summed strip squared error.
    totals = np.stack([col[s].sum(0) for s in SOURCES], 1)                  # [F, source]
    best_names = [SOURCES[int(np.argmin(row))] for row in totals]
    assert best_names == [frozen["best_source_by_family"][f] for f in families], (best_names, frozen["best_source_by_family"])
    best = np.stack([col[best_names[f]][:, f] for f in range(len(families))], 1)

    def closure(candidate):
        return float((col["uniform"] - candidate).sum() / (col["uniform"] - best).sum())

    def removed(candidate):
        return float((col["v2_temporal"] - candidate).sum() / (col["v2_temporal"] - col["family_oracle"]).sum())

    check = {}
    for label in ("mixture", "fixed_prior", "novelty_gate", "novelty_verified", "arbiter"):
        check[f"closure_{label}"] = {"recomputed": closure(col[label]), "frozen": frozen["ratios"][f"closure_{label}"]["estimate"]}
    for label in ("library", "uniform", "mixture", "arbiter"):
        check[f"removed_strip_{label}"] = {"recomputed": removed(col[label]),
                                           "frozen": frozen["ratios"][f"removed_strip_{label}"]["estimate"]}
    for entry in check.values():
        entry["match"] = bool(abs(entry["recomputed"] - entry["frozen"]) <= 1e-9 * max(1., abs(entry["frozen"])))
    assert all(e["match"] for e in check.values()), check

    # Perfect familiar/unfamiliar split.
    familiar_shaped = np.array([f in FAMILIAR_SHAPED for f in families])
    gap = (col["uniform"] - best).sum(0)
    split = {}
    for name, eps in EPSILONS.items():
        broad = eps * col["hybrid_broad"] + eps * col["smooth"] + (1 - 2 * eps) * col["library"]   # exact if eps = 0
        bound = np.where(familiar_shaped[None, :], col["hybrid"], broad)
        within = (col["uniform"] - bound).sum(0)
        split[name] = {"closure": closure(bound), "kind": "exact" if eps == 0 else "lower bound (convexity)",
                       "per_family_closure": {f: (float(within[i] / gap[i]) if gap[i] != 0 else None)
                                              for i, f in enumerate(families)}}

    # Per-family breakdown (shares of pooled sums; scene-pooled, no intervals).
    residual = (col["arbiter"] - best).sum(0)
    a1 = (col["arbiter"] - col["fixed_prior"]).sum(0)
    reduction = (col["uniform"] - col["arbiter"]).sum(0)
    per_family = {}
    for f, family in enumerate(families):
        per_family[family] = {
            "best_source": best_names[f],
            "share_of_gap": float(gap[f] / gap.sum()),
            "share_of_arbiter_residual": float(residual[f] / residual.sum()),
            "share_of_arbiter_minus_fixed_prior": float(a1[f] / a1.sum()),
            "arbiter_closure_within_family": float(reduction[f] / gap[f]) if gap[f] != 0 else None,
            "gap_squared_error": float(gap[f]), "arbiter_residual_squared_error": float(residual[f]),
        }

    means = frozen["means"]["all_families"]["all"]
    brier = {label: means[label]["strip"]["brier"] for label in ("uniform", "arbiter", "best_source_by_family")}
    scene_equal = (brier["uniform"] - brier["arbiter"]) / (brier["uniform"] - brier["best_source_by_family"])

    result = {"note": "POST HOC, exploratory, descriptive; not a prespecified estimand; no intervals",
              "independent_recomputation": check,
              "perfect_split_closure": split,
              "design_check_5_reference": {"0": 0.71, "1/6": 0.84, "1/3": 0.85,
                                           "basis": "6 design-check scenes, actual predictions (not bounds)"},
              "per_family": per_family,
              "closure_arbiter_scene_equal_brier_means": scene_equal}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(result, indent=1) + "\n")

    lines = ["# Stage 7.7E post hoc analysis: what could a perfect familiar/unfamiliar split close?", "",
             "POST HOC and exploratory (decided after the verdicts were seen). Descriptive, no intervals. Source: "
             "`experiments/stage_7_7e_exploratory_split_bound.py`, reading `20261130_arbitration_v1/raw_metrics.npz`.", "",
             "## 1. Independent recomputation of the frozen ratios (numpy only)", "",
             "| ratio | recomputed | frozen | match |", "|---|---:|---:|---|"]
    lines += [f"| {k} | {v['recomputed']:.6f} | {v['frozen']:.6f} | {v['match']} |" for k, v in check.items()]
    lines += ["", "## 2. Closure a perfect familiar/unfamiliar split would reach (no verification)", "",
              "Familiar and motion families: all trust in `hybrid`; the other six: all trust on the broad side, split "
              "by epsilon. Same pooling as `closure_arbiter` (0.373).", "",
              "| epsilon | closure | kind | design check 5 (6 scenes) |", "|---|---:|---|---:|"]
    lines += [f"| {k} | {v['closure']:.3f} | {v['kind']} | {result['design_check_5_reference'][k]:.2f} |" for k, v in split.items()]
    def fmt(value):
        return "—" if value is None else f"{value:.2f}"

    lines += ["", "## 3. Per family (shares of pooled strip squared error)", "",
              "Closures within a family divide by that family's own gap (`uniform` − best source); they are unstable "
              "where that gap is small (scale 20, compositions).", "",
              "| family | best source | share of the gap | share of the arbiter's residual | share of A1 | "
              "arbiter's closure in the family | perfect split, epsilon 1/3 (lower bound) | perfect split, epsilon 0 (exact) |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for family, e in per_family.items():
        lines.append(f"| {family} | {e['best_source']} | {e['share_of_gap']:.2f} | {e['share_of_arbiter_residual']:.2f} | "
                     f"{e['share_of_arbiter_minus_fixed_prior']:.2f} | {fmt(e['arbiter_closure_within_family'])} | "
                     f"{fmt(split['1/3']['per_family_closure'][family])} | {fmt(split['0']['per_family_closure'][family])} |")
    lines += ["", f"For comparison, the same closure computed from the scene-equal mean Brier values of the frozen "
                  f"report (a different pooling, not the frozen estimand): {scene_equal:.3f}.", ""]
    (OUT / "REPORT.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
