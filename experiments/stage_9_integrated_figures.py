"""Integrated Stages 9.3-9.8: figures from a finished run's summary (reads summary.json only; writes PNGs elsewhere, so
the verified run folder is never touched).

Usage, from the repository root:
  .venv/bin/python experiments/stage_9_integrated_figures.py --run results/stage_9_integrated/<run> \
      --output research/stage_9_integrated/figures

Every number drawn is in summary.json with its interval; the README's tables are the table view of these figures.
"""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
# The validated categorical order (light surface): blue, orange, aqua, yellow, magenta, green.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
TEXT, MUTED, GRID, FLOOR_BAND = "#191919", "#666666", "#e6e6e6", "#efefef"
PRIMARY_ROWS = [("R1_camera_wrong", "R1 camera wrong"), ("R2_sonar_wrong", "R2 sonar wrong"),
                ("R3_doubly_ambiguous", "R3 doubly ambiguous"), ("R5_acoustic_retention", "R5 acoustic retention"),
                ("R6_recovery_cost", "R6 recovery cost")]
POLICY_LABELS = {"eig": "EIG", "south": "south", "round_robin": "round robin", "random": "random",
                 "oracle_PRIVILEGED": "oracle (PRIVILEGED)"}


def style(ax, title=None, xlabel=None, ylabel=None):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelcolor=TEXT, labelsize=8)
    ax.grid(True, color=GRID, linewidth=.6)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, color=TEXT, fontsize=9, loc="left")
    if xlabel:
        ax.set_xlabel(xlabel, color=TEXT, fontsize=8)
    if ylabel:
        ax.set_ylabel(ylabel, color=TEXT, fontsize=8)


def defined(entry):
    return entry is not None and entry.get("estimate") is not None


def interval_rows(ax, rows, null=0., floor=None, color=SERIES[0], offset=0., first=True):
    """Dot-and-interval rows (label, entry): the estimate and its 95% interval; the null line; the effect-floor band.
    A second series on the same rows passes first=False and an offset (in rows); it adds no band, line or ticks."""
    if first:
        if floor is not None:
            ax.axvspan(null - floor, null + floor, color=FLOOR_BAND, zorder=0)
        ax.axvline(null, color=MUTED, linewidth=.8, zorder=1)
    for k, (label, entry) in enumerate(rows):
        y = k + offset
        if not defined(entry):
            ax.text(.01, y, "undefined", color=MUTED, fontsize=7, va="center", ha="left",
                    transform=ax.get_yaxis_transform())
            continue
        if entry.get("low") is not None:
            ax.plot([entry["low"], entry["high"]], [y, y], color=color, linewidth=2, solid_capstyle="round", zorder=2)
        ax.plot(entry["estimate"], y, "o", color=color, markersize=6, markeredgecolor="white", markeredgewidth=1.5,
                zorder=3)
    if first:
        ax.set_yticks(range(len(rows)))
        ax.set_yticklabels([label for label, _ in rows])
        ax.invert_yaxis()


RESTRICTED_OFFSET = .3   # rows; the restricted estimate sits just below its primary


def primaries(summary, out):
    """Every primary over every pair or scene, and R1-R4 over the pairs whose every commit holds a hypothesis
    (Amendment 1: R1-R4 are read with these restricted estimates)."""
    p, floors = summary["primaries"], summary.get("effect_floors") or {}
    restricted = summary["secondary"].get("metamers_with_non_empty_commits")
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.5, 3.6), gridspec_kw={"width_ratios": [2.2, 1]})
    interval_rows(left, [(label, p.get(cid)) for cid, label in PRIMARY_ROWS], 0., floors.get("R6_recovery_cost", .002))
    style(left, "Brier contrasts (per pixel; negative = lower error)",
          f"estimate and 95% bootstrap interval (grey band: the effect floor, ±{floors.get('R6_recovery_cost', .002)})")
    interval_rows(right, [("R4 detection", p.get("R4_detection"))], .5, floors.get("R4_detection", .05))
    style(right, "R4: share of pairs flagged (null 0.5)",
          f"share (grey band: the effect floor, ±{floors.get('R4_detection', .05)})")
    handles = [Line2D([], [], color=SERIES[0], marker="o", linewidth=2, label="every pair or scene (the primary)")]
    if restricted is not None:
        metamer_rows = [(label, restricted.get(cid)) for cid, label in PRIMARY_ROWS if cid in restricted]
        interval_rows(left, metamer_rows, color=SERIES[1], offset=RESTRICTED_OFFSET, first=False)
        interval_rows(right, [("R4 detection", restricted.get("R4_detection"))], color=SERIES[1],
                      offset=RESTRICTED_OFFSET, first=False)
        share = restricted["share_of_pairs"]
        handles.append(Line2D([], [], color=SERIES[1], marker="o", linewidth=2,
                              label="pairs whose every commit holds a hypothesis (share kept: camera "
                                    f"{share['camera']:.0%}, sonar {share['sonar']:.0%}, double {share['double']:.0%})"))
    for ax in (left, right):
        ax.set_ylim(len(ax.get_yticks()) - .5 + RESTRICTED_OFFSET, -.5)
    fig.legend(handles=handles, loc="lower center", ncol=len(handles), frameon=False, fontsize=7, labelcolor=TEXT)
    fig.tight_layout(rect=(0, .07, 1, 1))
    fig.savefig(out / "figure_primaries.png", dpi=150)
    plt.close(fig)


RECONSTRUCTION = [("engine", "engine (both)"), ("engine_camera_only", "engine, camera only"),
                  ("engine_sonar_only", "engine, sonar only"), ("trunk", "trunk alone"),
                  ("shared", "SharedLatentNet (9.2)"), ("fusion", "FusionNet (9.1)"),
                  ("late_pooled", "late fusion (9.1)"), ("optical_arbiter", "optical arbiter (7.7E)"),
                  ("acoustic_arbiter", "acoustic arbiter (8.4)")]


def reconstruction(summary, out):
    s = summary["secondary"]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6), sharey=True)
    for ax, key, title in ((axes[0], "reconstruction_box", "box Brier, every frame"),
                           (axes[1], "reconstruction_last_box", "box Brier, last frame")):
        interval_rows(ax, [(label, s[key].get(cell)) for cell, label in RECONSTRUCTION], 0.)
        ax.axvline(0., color="none")
        style(ax, title, "Brier (lower is better)")
    fig.tight_layout()
    fig.savefig(out / "figure_reconstruction.png", dpi=150)
    plt.close(fig)


def against_engine(summary, out):
    s = summary["secondary"]
    rows = [(cell.replace("engine_", ""), s["ablations"][cell]) for cell in s["ablations"]]
    rows += [(cell.replace("engine_", ""), s["robustness"][cell]) for cell in s["robustness"]]
    fig, ax = plt.subplots(figsize=(6.5, 4.))
    interval_rows(ax, rows, 0.)
    style(ax, "Ablations and robustness cells − the engine (box Brier, every frame)",
          "difference (positive = worse than the engine)")
    fig.tight_layout()
    fig.savefig(out / "figure_ablations_robustness.png", dpi=150)
    plt.close(fig)


def active(summary, out):
    blocks = summary["secondary"]["active"]
    fig, axes = plt.subplots(1, len(blocks), figsize=(9.5, 3.4), sharey=True)
    titles = {"camera_all": "camera every frame (as designed)", "camera_first3": "camera frames 0–2 only (sonar-led)"}
    for ax, (protocol, block) in zip(axes, blocks.items()):
        for k, policy in enumerate(POLICY_LABELS):
            curve = block[policy]["online_curve"]
            dashed = policy == "oracle_PRIVILEGED"
            ax.plot(range(len(curve)), curve, color=SERIES[k], linewidth=2, linestyle="--" if dashed else "-",
                    label=POLICY_LABELS[policy])
        style(ax, titles.get(protocol, protocol), "frame", "box Brier after the ping")
    axes[0].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "figure_active.png", dpi=150)
    plt.close(fig)


def forecast(summary, out):
    f = summary["secondary"]["forecast"]
    horizons = sorted(f, key=lambda h: int(h.split("_")[1]))
    xs = [int(h.split("_")[1]) for h in horizons]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.))
    panels = ((axes[0], [("occupancy_box_brier", "belief"), ("occupancy_frozen_box_brier", "positions frozen")],
               "occupancy forecast (box Brier)"),
              (axes[1], [("camera_mse", "belief"), ("camera_persistence_mse", "last frame (persistence)")],
               "camera forecast (MSE, one pixel set)"))
    for ax, series, title in panels:
        for k, (key, label) in enumerate(series):
            ys = [f[h][key]["estimate"] if defined(f[h][key]) else float("nan") for h in horizons]
            lows = [f[h][key]["low"] if defined(f[h][key]) and f[h][key]["low"] is not None else float("nan")
                    for h in horizons]
            highs = [f[h][key]["high"] if defined(f[h][key]) and f[h][key]["high"] is not None else float("nan")
                     for h in horizons]
            ax.fill_between(xs, lows, highs, color=SERIES[k], alpha=.15, linewidth=0)
            ax.plot(xs, ys, "o-", color=SERIES[k], linewidth=2, markersize=6, label=label)
        ax.set_xticks(xs)
        style(ax, title, "frames ahead of frame 8")
        ax.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "figure_forecast.png", dpi=150)
    plt.close(fig)


def lineage(summary, out):
    trace = summary["secondary"]["revision_tests"].get("lineage_trace")
    if not trace:
        return
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.2), sharey=True)
    for ax, rule, title in ((axes[0], "", "fresh proposals inherit the best term (declared)"),
                            (axes[1], "_worst", "fresh proposals inherit the worst term")):
        for k, name in enumerate(("wrong", "right")):
            cell = f"engine_injected_{name}{rule}"
            frames = sorted(trace[cell], key=lambda key: int(key.split("_")[1]))
            xs = [int(key.split("_")[1]) for key in frames]
            ax.plot(xs, [trace[cell][key]["mass_lineage"] for key in frames], color=SERIES[k], linewidth=2,
                    label=f"injected {name}: held + edits")
            ax.plot(xs, [trace[cell][key]["mass_held"] for key in frames], color=SERIES[k], linewidth=2,
                    linestyle=":", label=f"injected {name}: held only")
        style(ax, title, "frame", "posterior mass on the injected lineage")
        ax.set_ylim(-.02, 1.02)
    axes[0].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "figure_lineage.png", dpi=150)
    plt.close(fig)


RETENTION_LABELS = {"engine": "engine", "shared": "SharedLatentNet (9.2)", "trunk": "trunk alone"}


def retention(summary, out):
    r = summary["secondary"]["retention"]
    systems = list(r)
    labels = {s: RETENTION_LABELS.get(s, s.replace("arm_", "9.8 arm: ")) for s in systems}
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.4), sharey=True)
    for ax, key, title in ((axes[0], "acoustic", "acoustic retention, camera_unseen_now:\n"
                                                 "(camera + sonar frames 0–2) − camera only"),
                           (axes[1], "optical", "optical retention, box:\n"
                                                "(sonar + camera frames 0–2) − sonar only")):
        interval_rows(ax, [(labels[system], r[system][key]) for system in systems], 0.)
        style(ax, title, "last-frame Brier difference (negative = retained)")
    fig.tight_layout()
    fig.savefig(out / "figure_retention.png", dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    run = (ROOT / args.run).resolve()
    summary = json.loads((run / "summary.json").read_text())
    settings = json.loads((run / "settings_used.json").read_text())
    summary["effect_floors"] = settings.get("effect_floors")
    out = (ROOT / args.output).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for make in (primaries, reconstruction, against_engine, active, forecast, lineage, retention):
        make(summary, out)
    print(f"figures from {run} -> {out}")


if __name__ == "__main__":
    main()
