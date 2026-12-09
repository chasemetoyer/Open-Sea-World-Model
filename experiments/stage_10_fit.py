"""Stage 10: fit the per-cell emissions and the baselines' parameters on the training dives plus the fitting part of
the fish-development dive (DECISIONS.md, D1), and check their calibration on held-out development data (the validation
dive and the D1 held-out part). Runs on Modal; the fitted model stays on the Volume (only its digest and summaries are
returned).

Fitted here (version v2, DECISIONS.md D11; v1 is A1/C1, kept so the D10 numbers replay):
  * sonar A2 (src/realsea_sonar.py): per configuration group and range bin, the rates and priors of K = 3 classes;
  * camera C2 (src/realsea_camera.py): per band, the same;
  * rotated-persistence flip rates per range bin and band;
  * the evidence tempering of each sensor: the integrated autocorrelation time of a cell's event series (consecutive
    pings and frames are not independent; hypothesis weights divide the ledger's log-likelihood by it).
Checks (misspecification is reported, never hidden): PIT histograms of window counts under the fitted mixtures, and
log scores at one step and at the probe horizons, with calibration, of the base rate, rotated persistence and the
structure-free occupancy grid, by motion stratum; for v2 the A1/C1 grid is scored alongside, on the same clips.
"""
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from src import realsea_camera as CAM
from src import realsea_data as D
from src import realsea_sonar as SON
from src import realsea_world as W
import experiments.stage_10 as s10
import experiments.stage_10_eval as ev

MODELS = Path("/data/models")
CHECK_PARTS = (("2024-07-09_16-27-15", "all"), (ev.D1_DIVE, "heldout"))


def _subset(arrays, mask):
    n = len(mask)
    return {k: (v[mask] if isinstance(v, np.ndarray) and v.ndim and len(v) == n else v) for k, v in arrays.items()}


def part_arrays(dive, part):
    """(pings, frames) of a dive restricted to a D1 part ('all' for other dives), by camera time."""
    pings, frames, fish = ev.load(dive)
    if dive != ev.D1_DIVE or part == "all":
        return pings, frames
    lag = float(np.median(frames["sync_lag_s"]))
    return (_subset(pings, ev.d1_part(dive, pings["t"] + lag) == part),
            _subset(frames, ev.d1_part(dive, frames["t_camera"]) == part))


def _events(pings):
    out_e, out_o = [], []
    for i in range(len(pings["t"])):
        e, o = D.sonar_events(pings["cells"][i], pings["last_bin"][i], pings["p10"][i], pings["gain"][i])
        out_e.append(e)
        out_o.append(o)
    return np.array(out_e), np.array(out_o)


def _heading(frames, t):
    ht, hh = ev.heading_series(frames)
    return np.interp(t, ht, hh)


def flips_and_autocorrelation(series, t, heading, observed=None, step=3, max_gap=0.25, lags=10, window=40):
    """Rotated-persistence flip rates over consecutive observations, and the integrated autocorrelation time of the
    event series of cells that look occupied (mean rate 0.2-0.8) in low-rotation windows."""
    prev, cur, known = [], [], []
    for i in range(1, len(t), step):
        if t[i] - t[i - 1] > max_gap:
            continue
        k = int(np.round(-(heading[i] - heading[i - 1]) / W.FINE_WIDTH))
        shifted = W.shift_rows(np.repeat(series[i - 1].astype(float), W.FINE, 0), k).reshape(W.S, W.FINE, -1).mean(1)
        seen = np.ones(series[i].shape) if observed is None else observed[i - 1].astype(float)
        seen = W.shift_rows(np.repeat(seen, W.FINE, 0), k).reshape(W.S, W.FINE, -1).mean(1) > .99
        if observed is not None:
            seen &= observed[i]
        prev.append(shifted)
        cur.append(series[i])
        known.append(seen)
    flips = CAM.fit_flip_rates(np.array(prev), np.array(cur), np.array(known))
    rho, count = np.zeros(lags), 0
    for start in range(0, len(t) - window, window):
        sl = slice(start, start + window)
        if np.max(np.diff(t[sl])) > max_gap or np.ptp(heading[sl]) > 2.0:
            continue
        x = series[sl].astype(float).reshape(window, -1)
        if observed is not None:
            x = np.where(observed[sl].reshape(window, -1).all(0)[None, :], x, np.nan)
        mean = np.nanmean(x, 0)
        cells = np.flatnonzero((mean > .2) & (mean < .8))
        if not len(cells):
            continue
        y = x[:, cells] - mean[cells]
        var = (y ** 2).mean(0)
        for lag in range(1, lags + 1):
            rho[lag - 1] += np.mean((y[lag:] * y[:-lag]).mean(0) / var)
        count += 1
    rho = rho / max(count, 1)
    cut = int(np.argmax(rho < .05)) if (rho < .05).any() else lags
    tau = float(1 + 2 * rho[:cut].sum())
    return flips, {"tau": tau, "rho": rho.round(4).tolist(), "windows": count}


def fit(fit_dives=None, version="v2"):
    start = time.time()
    fit_dives = fit_dives or [(d, "all") for d in D.TRAINING] + [(ev.D1_DIVE, "fit")]
    ping_sets, frame_sets, sonar_sequences, camera_sequences = [], [], [], []
    for dive, part in fit_dives:
        pings, frames = part_arrays(dive, part)
        ping_sets.append(pings)
        frame_sets.append(frames)
        e, o = _events(pings)
        heading_p = _heading(frames, pings["t"])
        groups = np.array([SON.group_key(m, g) for m, g in zip(pings["mode"], pings["gain"])])
        sonar_sequences.append((e, o, SON.window_starts(pings["t"], heading_p, (groups, pings["last_bin"])), groups,
                                heading_p))
        events_c = D.camera_events(frames["weber"].astype(float))
        heading_f = _heading(frames, frames["t_sonar_clock"])
        camera_sequences.append((events_c, frames["t_sonar_clock"], heading_f))
    if version == "v1":
        sonar_model, camera_model = SON.fit_a1(ping_sets), CAM.fit_c1(camera_sequences)
    else:
        sonar_model = SON.fit_a2([x[:4] for x in sonar_sequences])
        camera_model = CAM.fit_c2(camera_sequences)
    # flips and autocorrelation, per fitting dive (pooled below)
    s_ac, c_ac, flips_s_all, flips_c_all = [], [], [], []
    for pings, (e, o, _, _, heading_p) in zip(ping_sets, sonar_sequences):
        f_s, a_s = flips_and_autocorrelation(e, pings["t"], heading_p, o)
        flips_s_all.append((f_s, len(pings["t"])))
        s_ac.append(a_s)
    for events_c, t_c, h_c in camera_sequences:
        f_c, a_c = flips_and_autocorrelation(events_c, t_c, h_c)
        flips_c_all.append((f_c, len(t_c)))
        c_ac.append(a_c)

    def pooled_flips(items):
        total = sum(n for _, n in items)
        return {k: (np.sum([np.array(f[k]) * n for f, n in items], 0) / total).tolist() for k in ("eps0", "eps1")}

    def pooled_tau(items):
        windows = sum(a["windows"] for a in items)
        return float(sum(a["tau"] * a["windows"] for a in items) / max(windows, 1))

    model = {"sonar": sonar_model, "camera": camera_model,
             "persistence": {"sonar": pooled_flips(flips_s_all), "camera": pooled_flips(flips_c_all)},
             "tempering": {"sonar": pooled_tau(s_ac), "camera": pooled_tau(c_ac),
                           "by_dive": [{"dive": d, "part": p, "sonar": a, "camera": b}
                                       for (d, p), a, b in zip(fit_dives, s_ac, c_ac)]},
             "fit_dives": [list(x) for x in fit_dives], "version": version}
    MODELS.mkdir(parents=True, exist_ok=True)
    text = json.dumps(model, sort_keys=True)
    digest = hashlib.sha256(text.encode()).hexdigest()
    (MODELS / f"emissions_{version}.json").write_text(text)
    summarize = _group_summary if version == "v1" else _class_summary
    summary = {"version": version, "sha256": digest, "seconds_fit": time.time() - start,
               "fit_dives": model["fit_dives"],
               "sonar_groups": {k: summarize(v) for k, v in sonar_model["groups"].items()},
               "sonar_pooled": summarize(sonar_model["pooled"]),
               "camera": summarize(camera_model) if version != "v1" else
                         {k: np.round(camera_model[k], 4).tolist() for k in ("p_fa", "p_d", "pi")} |
                         {"windows": camera_model["windows"]},
               "persistence": {s: {k: np.round(v, 4).tolist() for k, v in f.items()}
                               for s, f in model["persistence"].items()},
               "tempering": {k: model["tempering"][k] for k in ("sonar", "camera")},
               "tempering_by_dive": [{"dive": x["dive"], "part": x["part"], "sonar_tau": round(x["sonar"]["tau"], 2),
                                      "camera_tau": round(x["camera"]["tau"], 2), "sonar_windows": x["sonar"]["windows"],
                                      "camera_windows": x["camera"]["windows"]} for x in model["tempering"]["by_dive"]]}
    reference = None
    if version != "v1" and (MODELS / "emissions_v1.json").exists():
        reference = json.loads((MODELS / "emissions_v1.json").read_text())
        summary["reference_v1_sha256"] = hashlib.sha256((MODELS / "emissions_v1.json").read_bytes()).hexdigest()
    check_fn = check_v1 if version == "v1" else check
    summary["checks"] = [check_fn(model, dive, part, reference) for dive, part in CHECK_PARTS]
    if reference is not None:          # the D10 check, replayed with the generalized (K-class) code on the stored v1
        summary["v1_replay"] = [check_v1(reference, dive, part) for dive, part in CHECK_PARTS]
    summary["seconds"] = time.time() - start
    return summary


def _group_summary(group):
    w = np.array(group["windows"])
    sel = w > 0
    return {"windows_total": int(w.sum()), "fallback_bins": int(np.sum(group["fallback"])),
            "p_fa_by_range": np.round(group["p_fa"], 4).tolist(), "p_d_by_range": np.round(group["p_d"], 4).tolist(),
            "pi_by_range": np.round(group["pi"], 4).tolist(), "ranges_with_windows": int(sel.sum())}


def _class_summary(group):
    w = np.array(group["windows"])
    return {"windows_total": int(w.sum()), "columns_with_windows": int((w > 0).sum()),
            "fallback_columns": int(np.sum(group.get("fallback", []))),
            "merged_columns": int(np.sum(group.get("merged", []))),
            "rates": np.round(group["rates"], 4).tolist(), "priors": np.round(group["priors"], 4).tolist(),
            "lam_diagnostic": np.round(group["lam"], 3).tolist()}


def _pit(model, pings, frames, rng, legacy=False):
    """Randomized PIT of sonar and camera window counts under a fitted mixture (K classes; A1/C1 as K = 2). legacy:
    the D10 window rule (no last-bin condition, last window dropped), so v1 replays."""
    em = W.Emissions(model)
    e, o = _events(pings)
    heading_p = _heading(frames, pings["t"])
    groups = np.array([SON.group_key(m, g) for m, g in zip(pings["mode"], pings["gain"])])
    ok = SON.window_starts(pings["t"], heading_p, (groups,) if legacy else (groups, pings["last_bin"]))
    pit_s = []
    for start in range(0, len(pings["t"]) - SON.WINDOW + (0 if legacy else 1), SON.WINDOW):
        if not ok[start]:
            continue
        sl = slice(start, start + SON.WINDOW)
        counts, seen = e[sl].sum(0), o[sl].all(0)
        rates, priors = em.sonar(pings["mode"][start], pings["gain"][start])
        for r in range(D.N_RANGES):
            col = counts[seen[:, r], r]
            if len(col):
                pit_s.extend(SON.mixture_pit(col, SON.WINDOW, rates[:, r], priors[:, r], rng).tolist())
    events_c = D.camera_events(frames["weber"].astype(float))
    heading_f = _heading(frames, frames["t_sonar_clock"])
    rates_c, priors_c = em.camera()
    pit_c = []
    for counts in CAM.window_counts(events_c, frames["t_sonar_clock"], heading_f):
        for b in range(D.N_BANDS):
            pit_c.extend(SON.mixture_pit(counts[:, b], CAM.WINDOW, rates_c[:, b], priors_c[:, b], rng).tolist())
    return {"pit_sonar": np.histogram(pit_s, bins=10, range=(0, 1))[0].tolist(),
            "pit_camera": np.histogram(pit_c, bins=10, range=(0, 1))[0].tolist()}


def check(model, dive, part, reference=None):
    """Held-out check of a K-class model on one development part: PIT of window counts (and of the reference A1/C1
    model's), and log scores at one step and at the probe horizons (forecasts of 0.5, 1 and 2 s from a copy that sees
    nothing) of the base rate, rotated persistence and the structure-free grid, with the reference A1/C1 grid (its
    2-s half-life) on the same clips; pooled and by motion stratum."""
    pings, frames = part_arrays(dive, part)
    rng = np.random.default_rng(s10.PIT_SEED_10)   # PIT randomization only (a display statistic)
    out = {"dive": dive, "part": part, "pings": int(len(pings["t"])), "frames": int(len(frames["t_camera"]))}
    out.update(_pit(model, pings, frames, rng))
    if reference is not None:
        ref = _pit(reference, pings, frames, rng)
        out["pit_sonar_v1"], out["pit_camera_v1"] = ref["pit_sonar"], ref["pit_camera"]
    em = W.Emissions(model)
    flips = model["persistence"]
    factories = {"base": lambda: W.BaseRate(em), "persistence": lambda: W.Persistence(em, flips),
                 "grid": lambda: W.Engine(em, structure=False)}
    if reference is not None:
        em1 = W.Emissions(reference)
        factories["base_v1"] = lambda: W.BaseRate(em1)
        factories["grid_v1"] = lambda: W.Engine(em1, params={"halflife_s": 2.0}, structure=False)
    plan = {name: ["forecast"] for name in factories}
    dv = ev.Dive(dive, arrays=(pings, frames, {}))
    sums, calibration, motion = {}, {}, {}
    for t0, t1 in ev.runs(pings, frames):
        if t1 - t0 < ev.BURN_IN_S + ev.CLIP_S:
            continue
        res = ev.run_window(dv, t0, t1, factories, plan)
        motion.update({f"{t0:.1f}|{k}": v for k, v in res["motion"].items()})
        for key, (ll, n, _) in res["table"]:
            clip, name, measure, sensor, horizon = key
            if measure.startswith("coverage") or sensor.startswith("coverage"):
                continue
            meta = res["motion"].get(clip)
            for stratum in ("all", meta["stratum"] if meta else "unknown"):
                entry = sums.setdefault(f"{stratum}|{name}|{measure}|{sensor}|{horizon}", [0.0, 0])
                entry[0] += ll
                entry[1] += n
        for key, hist in res["calibration"]:
            calibration[tuple(key)] = calibration.get(tuple(key), 0) + np.array(hist)
    out["bits_per_cell"] = {k: round(v[0] / v[1], 4) for k, v in sorted(sums.items()) if v[1]}
    out["cells"] = {k: v[1] for k, v in sorted(sums.items())}
    out["calibration"] = {"|".join(map(str, k)): _ece(v) for k, v in calibration.items()}
    strata = [m["stratum"] for m in motion.values() if m]
    out["clips"] = {"total": len(motion), "low": strata.count("low"), "high": strata.count("high")}
    return out


def check_v1(model, dive, part, reference=None, halflife_s=2.0):
    """The A1/C1 check as run for DECISIONS.md D10 (one-step scores over runs after the burn-in): kept so v1 replays."""
    pings, frames = part_arrays(dive, part)
    em = W.Emissions(model)
    rng = np.random.default_rng(s10.PIT_SEED_10)
    out = {"dive": dive, "part": part, "pings": int(len(pings["t"])), "frames": int(len(frames["t_camera"]))}
    out.update(_pit(model, pings, frames, rng, legacy=True))
    dv = ev.Dive(dive, arrays=(pings, frames, {}))
    flips = model["persistence"]
    factories = {"base": lambda: W.BaseRate(em), "persistence": lambda: W.Persistence(em, flips),
                 "grid": lambda: W.Engine(em, params={"halflife_s": halflife_s}, structure=False)}
    scores = ev.Scores()
    for t0, t1 in ev.runs(pings, frames):
        if t1 - t0 < ev.BURN_IN_S + 1:
            continue
        models = {k: f() for k, f in factories.items()}
        for t, kind, index in dv.stream(t0, t1):
            heading = dv.heading_at(t)
            scored = t >= t0 + ev.BURN_IN_S
            if kind == "sonar":
                ee, oo, cfg = dv.sonar_obs(index)
            else:
                (ee, cfg), oo = dv.camera_obs(index), None
                oo = np.ones_like(ee, bool)
            for name, m in models.items():
                m.advance(t, heading)
                if scored:
                    scores.add(("all", name, "next", kind, None), m.predict(kind, cfg), ee, oo)
                if kind == "sonar":
                    m.observe_sonar(ee, oo, cfg)
                else:
                    m.observe_camera(ee, cfg)
    out["one_step"] = {f"{k[1]}|{k[3]}": {"bits_per_cell": v[0] / max(v[1], 1), "cells": v[1], "events": v[2]}
                       for k, v in scores.table.items()}
    out["calibration"] = {f"{k[0]}|{k[2]}": _ece(v) for k, v in scores.calibration.items()}
    return out


def _ece(hist):
    hist = np.asarray(hist)
    n = hist[:, 0].sum()
    sel = hist[:, 0] > 0
    gaps = np.abs(hist[sel, 1] / hist[sel, 0] - hist[sel, 2] / hist[sel, 0])
    return {"ece": float(np.sum(hist[sel, 0] * gaps) / max(n, 1)),
            "bins": [[int(c), round(float(p / c), 4), round(float(e / c), 4)] for c, p, e in hist[sel]]}
