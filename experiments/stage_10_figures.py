"""Stage 10 figures, drawn from numerical summaries only: no SOVIS data, no model files, no images.

Run locally with the project's virtual environment:
    PYTHONPATH=src:. .venv/bin/python experiments/stage_10_figures.py --out <folder> [figure names]
Every figure reads JSON already in the repository (research/stage_10/dev, results/stage_10). Colours are fixed for the
whole report: sonar blue, camera orange; development dives take categorical slots 3-7 in dive order, and every line
is labelled directly (four of those colours sit under 3:1 contrast on white, so labels carry identity, not colour).
"""
import argparse
import json
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator, NullLocator  # noqa: E402
from matplotlib.transforms import blended_transform_factory  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "research" / "stage_10" / "dev"
RESULTS = ROOT / "results" / "stage_10"

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SONAR, CAMERA = "#257de0", "#f47230"
SENSOR_COLOUR = {"sonar": SONAR, "camera": CAMERA}
DIVE_ORDER = ["2024-07-09_15-51-01", "2024-07-09_16-27-15", "2024-07-09_17-01-17", "2024-07-09_17-04-02",
              "2024-07-09_17-34-05"]
DIVE_COLOURS = dict(zip(DIVE_ORDER, ["#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"]))


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8.5, "axes.titlesize": 9.5, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.labelsize": 8.5, "axes.edgecolor": INK2, "axes.labelcolor": INK,
        "axes.linewidth": 0.6, "xtick.color": INK2, "ytick.color": INK2, "xtick.labelsize": 8, "ytick.labelsize": 8,
        "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "lines.linewidth": 2,
        "lines.markersize": 4.5, "legend.frameon": False, "legend.fontsize": 8, "savefig.dpi": 150,
        "figure.facecolor": "white", "savefig.facecolor": "white"})


def short(dive):
    return dive.split("_", 1)[1]


def _load(path):
    return json.loads(Path(path).read_text())


def _save(fig, out, name, note):
    width = int(fig.get_figwidth() * 20)
    fig.text(0.01, 0.005, textwrap.fill(note, width), fontsize=6.8, color=INK2, ha="left", va="bottom")
    path = out / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


# ----------------------------------------------------------------------------- development figures (10.1-10.2)
def emission_pit(out):
    """PIT histograms of 6-observation window counts, first fitted model against the chosen one (D10, D11)."""
    v1 = {(c["dive"], c["part"]): c for c in _load(DEV / "fit_v1.json")["checks"]}
    v2 = {(c["dive"], c["part"]): c for c in _load(DEV / "fit_v2.json")["checks"]}
    panels = [("sonar", ("2024-07-09_16-27-15", "all"), "validation dive 16-27-15"),
              ("sonar", ("2024-07-09_17-04-02", "heldout"), "held-out part of 17-04-02"),
              ("camera", ("2024-07-09_16-27-15", "all"), "validation dive 16-27-15"),
              ("camera", ("2024-07-09_17-04-02", "heldout"), "held-out part of 17-04-02")]
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 4.6), sharex=True)
    for ax, (sensor, key, where) in zip(axes.flat, panels):
        colour = SENSOR_COLOUR[sensor]
        first, chosen = v1[key][f"pit_{sensor}"], v2[key][f"pit_{sensor}"]
        first = [x / sum(first) for x in first]
        chosen = [x / sum(chosen) for x in chosen]
        xs = range(10)
        ax.bar([x - 0.21 for x in xs], first, width=0.38, facecolor="white", edgecolor=colour, linewidth=1.1,
               hatch="////", label="first model (A1, C1): rejected, D10")
        ax.bar([x + 0.21 for x in xs], chosen, width=0.38, color=colour, label="chosen model (A2, C2), D11")
        ax.axhline(0.1, color=INK, linewidth=0.8, linestyle=(0, (4, 3)), label="uniform: a calibrated model")
        ax.text(0.02, 0.97, f"top bin {first[9]:.3f} → {chosen[9]:.3f}", transform=ax.transAxes, fontsize=7.2,
                color=INK, va="top")
        ax.set_title(f"{sensor}, {where}", fontsize=8.8)
        ax.set_ylim(0, max(max(first), max(chosen)) * 1.25)
        ax.set_xticks(list(xs), [f"{i / 10:.1f}" for i in xs])
    for ax in axes[1]:
        ax.set_xlabel("PIT bin (lower edge)")
    for ax in axes[:, 0]:
        ax.set_ylabel("share of windows")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0), fontsize=7.4)
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    return _save(fig, out, "emission_pit",
                 "PIT of each cell's event count over 6-observation windows, under the model's predictive distribution "
                 "(fit_v1.json, fit_v2.json). A calibrated model gives a flat histogram.")


def compass_lag(out):
    """Residual between sonar bearing registration and the compass rotation, by compass lag (D3)."""
    rows = [r for r in _load(DEV / "diagnostics_step1.json") if r.get("rotation")]
    fig, ax = plt.subplots(figsize=(5.6, 3.3))
    pooled_num, pooled_den = {}, {}
    for r in sorted(rows, key=lambda r: DIVE_ORDER.index(r["dive"])):
        lags = sorted(r["rotation"]["by_compass_lag"], key=float)
        vals = [r["rotation"]["by_compass_lag"][k]["median_abs_residual_deg"] for k in lags]
        n = r["rotation"]["by_compass_lag"][lags[0]]["windows"]
        xs = [float(k) for k in lags]
        for x, v in zip(xs, vals):
            pooled_num[x] = pooled_num.get(x, 0.0) + n * v
            pooled_den[x] = pooled_den.get(x, 0) + n
        ax.plot(xs, vals, color=DIVE_COLOURS[r["dive"]], marker="o")
        ax.text(xs[-1] + 0.015, vals[-1], f"{short(r['dive'])} ({n} windows)", va="center", fontsize=7.4)
    xs = sorted(pooled_num)
    pooled = [pooled_num[x] / pooled_den[x] for x in xs]
    ax.plot(xs, pooled, color=INK, linewidth=1.4, linestyle=(0, (4, 2)), marker="s", markersize=3.5)
    ax.text(xs[-1] + 0.015, pooled[-1], "pooled (window-weighted)", va="center", fontsize=7.4)
    ax.axvline(0.1, color=INK2, linewidth=0.8, linestyle=":")
    ax.text(0.105, ax.get_ylim()[1], "lag used (0.1 s)", fontsize=7.2, color=INK2, va="top")
    ax.set_xlim(-0.03, 0.95)
    ax.set_xlabel("compass lag (s): heading at sonar time s is read at s + lag")
    ax.set_ylabel("median rotation residual (°)")
    ax.set_title("Ego-rotation: compass against sonar registration")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    return _save(fig, out, "compass_lag",
                 "Residual: |sonar bearing registration − compass rotation| over 1-s windows, development dives only "
                 "(diagnostics_step1.json). The best lag differs by dive (0.0-0.6 s); pooled, 0.1 s is lowest.")


def ego_translation(out):
    """Ego-translation measured by Cartesian registration of sonar pings (D4)."""
    runs = []
    for name, label in (("diagnostics_step1.json", "first run"), ("diagnostics_seabed.json", "second run")):
        for r in _load(DEV / name):
            if r.get("translation"):
                runs.append((r["dive"], label, r["translation"]))
    repeated = {d for d, _, _ in runs if sum(1 for e, _, _ in runs if e == d) > 1}
    fig, ax = plt.subplots(figsize=(5.8, 3.4))
    flat = []
    for dive, label, tr in sorted(runs, key=lambda x: (DIVE_ORDER.index(x[0]), x[1])):
        keys = sorted(tr, key=int)
        xs = [tr[k]["seconds_apart_median"] for k in keys]
        ys = [tr[k]["translation_m_q"][1] for k in keys]
        dashed = dive in repeated and label == "first run"
        ax.plot(xs, ys, color=DIVE_COLOURS[dive], marker="o", linestyle=(0, (2, 2)) if dashed else "-",
                linewidth=1.4 if dashed else 2)
        text = short(dive) + (f" ({label})" if dive in repeated else "")
        if max(ys) == 0:
            flat.append(text)
        elif dashed:
            ax.text(1.12, 0.12, text, va="center", fontsize=7.4)
        else:
            ax.text(xs[-1] * 1.08, ys[-1], text, va="center", fontsize=7.4)
    if flat:
        ax.text(4.0 * 1.08, -0.012, "0 at every interval:\n" + "\n".join(flat), va="top", fontsize=7.0, color=INK)
    ax.axhline(0.53, color=INK2, linewidth=0.8, linestyle=":")
    ax.text(0.06, 0.55, "one log-range bin at 5 m (0.53 m)", fontsize=7.2, color=INK2, va="bottom")
    ax.axvspan(0.05, 2.0, color="#f2f2f2", zorder=0)
    ax.text(0.07, 0.86, "scoring horizons (≤ 2 s)", fontsize=7.2, color=INK2)
    ax.set_xscale("log")
    ax.set_xlim(0.05, 14)
    ax.set_ylim(-0.2, 0.95)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8])
    ax.set_xticks([0.067, 0.2, 1, 2, 4], ["1 ping", "0.2 s", "1 s", "2 s", "4 s"])
    ax.set_xlabel("time between the registered pings")
    ax.set_ylabel("median translation (m)")
    ax.set_title("Ego-translation measured by sonar registration (not corrected)")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    return _save(fig, out, "ego_translation",
                 "60 ping pairs per interval, 5-cm Cartesian grid with a rotation search (diagnostics_step1.json, "
                 "diagnostics_seabed.json). 15-51-01 was measured twice; D4 cites the second run.")


def _sweep_rows(sweep):
    grid = sweep["by_setting"]["-1"]
    rows = []
    for k, entry in sweep["by_setting"].items():
        if int(k) < 0:
            continue
        gain = entry["objective_bits"] / entry["objective_cells"] - grid["objective_bits"] / grid["objective_cells"]
        rows.append((int(k), sweep["settings"][int(k)], gain, entry["objective_bits"]))
    return rows


def structure_sweep(out):
    """D12 step 4, re-run in D14: the structure prior's summed objective on fitting clips, each setting against the
    structure-free grid, with the pre-registered choice marked (argmax of the summed objective over the six settings).
    The protocol uses the re-run on the fixed code; the first run, on the code before the pitch fix, is drawn as hollow
    markers."""
    rows = _sweep_rows(_load(DEV / "sweep_d12_v2.json"))
    before = {k: gain for k, _, gain, _ in _sweep_rows(_load(DEV / "sweep_d12.json"))}
    best = max(rows, key=lambda r: r[3])[0]
    fig, ax = plt.subplots(figsize=(5.8, 3.1))
    for i, (k, setting, gain, _) in enumerate(rows):
        colour = SONAR if k == best else "#9dc8f7"
        ax.barh(i, gain, height=0.62, color=colour)
        ax.plot(before[k], i, marker="o", markersize=4.5, markerfacecolor="white", markeredgecolor=INK2,
                markeredgewidth=1.0, linestyle="none", zorder=3)
        edge = max(gain, before[k]) if gain >= 0 else min(gain, before[k])
        # offset in points, so that the label clears the hollow marker at any axis scale
        ax.annotate(f"{gain:+.4f}".replace("-", "−"), (edge, i), xytext=(6 if gain >= 0 else -6, 0),
                    textcoords="offset points", va="center", ha="left" if gain >= 0 else "right", fontsize=7.4)
    ax.set_yticks(range(len(rows)), [f"q_out_scale {s['q_out_scale']:g}, q_in {s['q_in']:g}" +
                                     ("  (chosen)" if k == best else "") for k, s, _, _ in rows])
    ax.axvline(0, color=INK, linewidth=0.8)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("objective minus the structure-free grid (bits per cell)")
    ax.plot([], [], marker="s", color=SONAR, linestyle="none", label="re-run, fixed code (used)")
    ax.plot([], [], marker="o", markerfacecolor="white", markeredgecolor=INK2, linestyle="none",
            label="first run, before the fix")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2, fontsize=7, frameon=False, borderaxespad=0.3)
    fig.suptitle("Structure prior on fitting data (D12 step 4, re-run in D14)", x=0.01, ha="left", fontsize=9.5,
                 fontweight="bold")
    values = [r[2] for r in rows] + list(before.values())
    lo, hi = min(0.0, min(values)), max(0.0, max(values))
    pad = (hi - lo) * 0.25 or 0.001
    ax.set_xlim(lo - pad, hi + pad)
    fig.tight_layout(rect=(0, 0.09, 1, 0.95))
    return _save(fig, out, "structure_sweep",
                 "Objective: the full engine's log score over the 1-2 s forecasts of both sensors and the first-after "
                 "scores of both deliver probes, on 393 fitting clips (sweep_d12_v2.json; hollow: sweep_d12.json). "
                 "The largest summed objective is chosen.")


def _place_labels(ax, items, gap=0.075, dx=0.06):
    """Direct labels at line ends, nudged apart vertically so that none overlaps (gap: share of the y-range)."""
    lo, hi = ax.get_ylim()
    step = (hi - lo) * gap
    placed = []
    for x, y, text in sorted(items, key=lambda t: t[1]):
        if placed and y - placed[-1][1] < step:
            y = placed[-1][1] + step
        placed.append((x, y, text))
    for x, y, text in placed:
        ax.text(x + dx, y, text, fontsize=7, va="center", color=INK)


# ----------------------------------------------------------------------------- confirmatory figures (10.3)
TAG = "confirm_v1"
FLOOR = 0.002
PRIMARY_SENSOR = {"P2": "sonar", "P3-sonar": "sonar", "P3-camera": "camera", "P4-sonar": "sonar",
                  "P4-camera": "camera"}
PRIMARY_TITLE = {"P2": "P2  camera → sonar (matched − mismatched)", "P3-sonar": "P3-sonar  retention (memory − none)",
                 "P3-camera": "P3-camera  retention (memory − none)",
                 "P4-sonar": "P4-sonar  revision − fresh inference", "P4-camera": "P4-camera  revision − fresh inference"}


SCOPE_LABEL = {"measured": "measured-sync dives", "assumed": "assumed-sync dives", "all": "all test dives"}


def _summary():
    return _load(RESULTS / f"{TAG}_summary.json")


def _note_space(fig, note):
    """The share of the figure's height that the wrapped caption needs (it is drawn by _save at the bottom)."""
    lines = len(textwrap.wrap(note, int(fig.get_figwidth() * 20)))
    return (lines * 6.8 * 1.4 / 72 + 0.12) / fig.get_figheight()


def _undefined(ax, y, text="undefined (no clips)"):
    """A row with no estimate: labelled at the panel's left edge, clear of the zero line."""
    ax.text(0.01, y, text, transform=blended_transform_factory(ax.transAxes, ax.transData), va="center",
            ha="left", fontsize=7, color=INK2, zorder=5, bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.0})


def _count(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def _interval(ax, y, entry, colour, size, label=None, weight="normal", line=None):
    """An estimate and its interval; a hollow marker alone when the entry has no interval (too few clips)."""
    if entry is None or entry.get("estimate") is None:
        _undefined(ax, y)
        return
    if entry.get("low") is None:
        ax.plot([entry["estimate"]], [y], "o", color=colour, markersize=size, markerfacecolor="white",
                markeredgewidth=1.4)
        return
    ax.plot([entry["low"], entry["high"]], [y, y], color=colour, linewidth=line or (2 if size > 5 else 1.4),
            solid_capstyle="round")
    ax.plot([entry["estimate"]], [y], "o", color=colour, markersize=size, markeredgecolor="white",
            markeredgewidth=1.2)


def _limits(entries):
    """An x-range holding every estimate and interval end, 0 and the effect floor on both sides."""
    values = [0.0, -FLOOR, FLOOR]
    for e in entries:
        if e and e.get("estimate") is not None:
            values += [v for v in (e["estimate"], e.get("low"), e.get("high")) if v is not None]
    lo, hi = min(values), max(values)
    pad = (hi - lo) * 0.08
    return lo - pad, hi + pad


ROW_STYLE = {"head": (INK, "bold", 7.4, 7.0), "blocks": (INK2, "normal", 7.0, 4.5), "row": (INK2, "normal", 7.2, 4.5)}


def _panels(groups, title, note, name, out):
    """Small multiples: one panel per primary, each on its own x-range (which always holds 0 and the effect floor),
    because the primaries differ by two orders of magnitude and one shared axis would hide the smallest."""
    ratios = [len(rows) + 0.7 for _, rows in groups]
    height = 0.3 * sum(ratios) + 0.45 * len(groups) + 0.6
    fig, axes = plt.subplots(len(groups), 1, figsize=(7.2, height), gridspec_kw={"height_ratios": ratios})
    axes = list(axes) if len(groups) > 1 else [axes]
    for ax, (primary, rows) in zip(axes, groups):
        colour = SENSOR_COLOUR[PRIMARY_SENSOR[primary]]
        for y, (kind, _, entry) in enumerate(rows):
            _interval(ax, y, entry, colour, ROW_STYLE[kind][3] if kind != "head" else 7,
                      line=1.0 if kind == "blocks" else None)
        ax.axvspan(-FLOOR, FLOOR, color="#efefef", zorder=0)
        ax.axvline(0, color=INK, linewidth=0.8)
        ax.set_xlim(*_limits([r[2] for r in rows]))
        ax.set_ylim(len(rows) - 0.5, -0.6)
        ax.set_yticks(range(len(rows)), [r[1] for r in rows])
        for tick, (kind, _, _) in zip(ax.get_yticklabels(), rows):
            ink, weight, size, _ = ROW_STYLE[kind]
            tick.set_color(ink)
            tick.set_fontweight(weight)
            tick.set_fontsize(size)
        ax.grid(axis="y", visible=False)
        ax.xaxis.set_major_locator(MaxNLocator(5))
        ax.ticklabel_format(axis="x", style="plain", useOffset=False)
        ax.tick_params(axis="x", labelsize=7)
    axes[-1].set_xlabel("difference in log score (bits per cell); positive favours the first condition\n"
                        "each panel has its own scale; grey band: the effect floor (±0.002)")
    fig.suptitle(title, x=0.01, ha="left", fontsize=9.5, fontweight="bold")
    fig.tight_layout(rect=(0, _note_space(fig, note), 1, 0.975), h_pad=0.9)
    return _save(fig, out, name, note)


def primaries_forest(out):
    """The five primaries: pooled estimate and 95% interval over the primary's dives, the run-level sensitivity
    interval, then each dive's own estimate."""
    summary = _summary()
    groups = []
    for name, entry in summary["primaries"].items():
        rows = [("head", f"{PRIMARY_TITLE[name]}\npooled, {SCOPE_LABEL[entry['dives_scope']]} "
                         f"({_count(entry['clips'], 'clip')})",
                 entry)]
        blocks = summary.get("primaries_run_bootstrap", {}).get(name)
        if blocks is not None:
            rows.append(("blocks", f"the same, resampling whole runs ({_count(blocks.get('resampled_units'), 'run')})", blocks))
        for dive, d in sorted(entry.get("per_dive", {}).items()):
            rows.append(("row", f"{short(dive)} ({_count(d['clips'], 'clip')})", d))
        groups.append((name, rows))
    return _panels(groups, "Confirmatory primaries, pooled and per test dive",
                   "95% bootstrap intervals. Pooled intervals resample clips within dives; the thin line under each "
                   "resamples whole runs (a sensitivity analysis: adjacent clips share the engine's state). Per-dive "
                   "intervals are within-dive and are not evidence of generalization across sites; a hollow marker is "
                   "a dive with too few clips (under 5) for an interval. "
                   f"Source: results/stage_10/{TAG}_summary.json.", "primaries", out)


def primary_strata(out):
    """Each primary in its pre-registered sync strata and in the two motion strata."""
    summary = _summary()
    groups = []
    for name, entry in summary["primaries"].items():
        scope = SCOPE_LABEL[entry["dives_scope"]]
        rows = [("head", f"{PRIMARY_TITLE[name]}\npooled, {scope} ({_count(entry['clips'], 'clip')})", entry)]
        for key, value in summary.get("primary_strata", {}).items():
            primary, stratum = key.split("|")
            if primary == name:
                rows.append(("row", f"{SCOPE_LABEL[stratum]} ({_count(value['clips'], 'clip')})", value))
        for stratum in ("low", "high"):
            value = summary.get("primary_motion_strata", {}).get(f"{name}|{stratum}")
            if value is not None:
                rows.append(("row", f"{stratum} motion, {scope} ({_count(value['clips'], 'clip')})", value))
        groups.append((name, rows))
    return _panels(groups, "Primaries by synchronization and motion stratum",
                   "Pre-registered secondary strata (not primaries), with 95% clip-bootstrap intervals. Motion strata "
                   "from the compass turn rate and the depth slope (D4, D11). "
                   f"Source: results/stage_10/{TAG}_summary.json.", "primary_strata", out)


def offset_curve(out):
    """The offset-shift curve: each score with the camera stream shifted, minus the unshifted score."""
    curve = _summary()["shift_curve"]
    series = [("forecast", "sonar", "sonar forecast", "-"), ("deliver_camera", "sonar", "camera → sonar", "--"),
              ("forecast", "camera", "camera forecast", "-"), ("deliver_sonar", "camera", "sonar → camera (expl.)", "--")]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.5), sharey=True)
    handles = []
    for ax, scope, title in zip(axes, ("measured", "assumed"), ("measured-sync dives", "assumed-sync dives")):
        for probe, sensor, label, dash in series:
            pts = []
            for key, entry in curve.items():
                shift, p, sen, sc = key.split("|")
                if p == probe and sen == sensor and sc == scope and entry.get("estimate") is not None:
                    pts.append((float(shift), entry["estimate"], entry["low"], entry["high"]))
            pts.append((0.0, 0.0, 0.0, 0.0))
            pts.sort()
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            colour = SENSOR_COLOUR[sensor]
            ax.fill_between(xs, [q[2] for q in pts], [q[3] for q in pts], color=colour, alpha=0.08, linewidth=0)
            line, = ax.plot(xs, ys, color=colour, linestyle=dash, marker="o", markersize=4, label=label)
            if scope == "measured":
                handles.append(line)
        ax.axhline(0, color=INK, linewidth=0.8)
        ax.axhspan(-FLOOR, FLOOR, color="#efefef", zorder=0)
        ax.set_title(title, fontsize=8.8)
        ax.set_xlim(-1.15, 1.15)
        ax.set_xticks([-1, -0.5, 0, 0.5, 1])
        ax.set_xlabel("camera stream shift (s)")
    axes[0].set_ylabel("shifted − unshifted (bits per cell)")
    fig.suptitle("Synchronization: scores against the camera stream's alignment", x=0.01, ha="left",
                 fontsize=9.5, fontweight="bold")
    note = ("Integrated engine. Only the camera stream is shifted; the sonar and the compass stay on the sonar "
            "clock (D13 addendum). 0 s is the released offset. Solid: forecasts; dashed: the other sensor "
            "delivered. Bands: 95% clip-bootstrap intervals; grey: the effect floor. Sonar→camera is exploratory (P1 "
            "unavailable). Runs are cut on the unshifted clock, so a shift also drops up to |shift| s of camera frames "
            f"at one end of each run (D15). Source: results/stage_10/{TAG}_summary.json.")
    bottom = _note_space(fig, note)
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=7.6,
               bbox_to_anchor=(0.5, bottom))
    fig.tight_layout(rect=(0, bottom + 0.07, 1, 0.97))
    return _save(fig, out, "offset_curve", note)


SECONDARY_ROWS = [
    ("guard_full_vs_grid_sonar_h2", "full − structure-free grid, sonar forecast at 1–2 s", "sonar"),
    ("guard_full_vs_grid_camera_h2", "full − structure-free grid, camera forecast at 1–2 s", "camera"),
    ("full_vs_persistence_sonar_h2", "full − rotated persistence, sonar forecast at 1–2 s", "sonar"),
    ("full_vs_persistence_camera_h2", "full − rotated persistence, camera forecast at 1–2 s", "camera"),
    ("P2r_camera_to_sonar_matched_vs_random", "camera → sonar, matched − random partner", "sonar"),
    ("full_vs_late_fusion_deliver_camera_sonar", "full − late fusion, camera delivered, sonar", "sonar"),
    ("full_vs_camera_only_deliver_camera_sonar", "full − camera-only belief, camera delivered, sonar", "sonar"),
    ("full_vs_no_regeneration_forecast_sonar", "full − no regeneration, sonar forecast", "sonar"),
    ("sonar_retention_full_vs_grid_2s", "sonar retention: full − grid, first ping after 2 s", "sonar"),
    ("sonar_retention_full_vs_persistence_2s", "sonar retention: full − persistence, after 2 s", "sonar"),
    ("P1_sonar_to_camera_matched_vs_mismatched", "sonar → camera, matched − mismatched (exploratory)", "camera"),
    ("full_vs_late_fusion_deliver_sonar_camera", "full − late fusion, sonar delivered, camera (expl.)", "camera"),
    ("grid_matched_vs_mismatched_camera", "control: grid, sonar → camera matched − mismatched", "camera"),
]


def _symlog_ticks(lo, hi):
    marks = [0.0] + [sign * v for v in (0.01, 0.1, 1.0) for sign in (1, -1)]
    return sorted(m for m in marks if lo <= m <= hi)


def secondaries(out, scope="measured"):
    """Secondary contrasts against the baselines and ablations (pooled over the scope's dives), on a symmetric-log
    axis: linear within the effect floor, logarithmic beyond it, so effects near the floor and large ones both show."""
    sec = _summary()["secondaries"]
    rows = [(label, colour, sec.get(f"{name}|{scope}")) for name, label, colour in SECONDARY_ROWS]
    rows = [r for r in rows if r[2] is not None]
    note = ("Secondary and diagnostic contrasts (not primaries), pooled, with 95% clip-bootstrap intervals. Symmetric "
            "log axis: linear within the effect floor (grey, ±0.002 bits per cell), logarithmic beyond it. Blue: the "
            f"sonar is scored; orange: the camera. Source: results/stage_10/{TAG}_summary.json.")
    fig, ax = plt.subplots(figsize=(7.2, 0.3 * len(rows) + 1.4))
    for i, (label, sensor, entry) in enumerate(rows):
        _interval(ax, i, entry, SENSOR_COLOUR[sensor], 5.5)
    ax.set_xscale("symlog", linthresh=FLOOR, linscale=0.6)
    lo, hi = _limits([r[2] for r in rows])
    lo, hi = min(lo, -FLOOR * 1.6), max(hi, FLOOR * 1.6)
    ax.set_xlim(lo * (1.3 if lo < -0.01 else 1.0), hi * (1.3 if hi > 0.01 else 1.0))
    ax.set_xticks(_symlog_ticks(*ax.get_xlim()))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace("-", "−")))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.axvspan(-FLOOR, FLOOR, color="#efefef", zorder=0)
    ax.axvline(0, color=INK, linewidth=0.8)
    ax.set_yticks(range(len(rows)), [f"{r[0]} ({_count(r[2]['clips'], 'clip')})" for r in rows], fontsize=7.3)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("difference in log score (bits per cell), symmetric log scale")
    fig.suptitle(f"Baselines and ablations ({'measured-sync dives' if scope == 'measured' else 'all test dives'})",
                 x=0.01, ha="left", fontsize=9.5, fontweight="bold")
    fig.tight_layout(rect=(0, _note_space(fig, note), 1, 0.96))
    return _save(fig, out, f"secondaries_{scope}", note)


FIGURES = {"emission_pit": emission_pit, "compass_lag": compass_lag, "ego_translation": ego_translation,
           "structure_sweep": structure_sweep, "primaries": primaries_forest, "primary_strata": primary_strata,
           "offset_curve": offset_curve,
           "secondaries_measured": lambda out: secondaries(out, "measured"),
           "secondaries_all": lambda out: secondaries(out, "all")}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, help="folder for the PNGs")
    parser.add_argument("names", nargs="*", help=f"figures to draw (default all): {', '.join(FIGURES)}")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    style()
    for name in args.names or FIGURES:
        path = FIGURES[name](out)
        print(f"{path}  {path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
