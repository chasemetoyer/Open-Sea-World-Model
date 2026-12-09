"""Stage 10: the evaluation driver shared by the development pilot and the confirmatory run (runs on Modal).

  * conditions and their probes (CONDITIONS, PLAN): the integrated engine and its ablations and baselines;
  * mismatched and random partners for the cross-modal controls (amendment 4): the mismatched partner of a probe is
    the window, from the pool, nearest on recorded nuisance covariates (sensor configuration exactly; range setting,
    sonar background, first-return range, depth, vehicle pitch, camera tilt, brightness, contrast and turn rate), at least
    PARTNER_EXCLUSION_S away when it comes from the same dive; the random partner is any eligible window, drawn with
    PARTNER_SEED_10;
  * per-clip score tables (kept on the Volume) and their summaries: pooled, per dive and per motion stratum;
  * contrasts with a dive-stratified clip bootstrap.
"""
import json
from pathlib import Path
import time

import numpy as np

from src import realsea_data as D
from src import realsea_world as W
import experiments.stage_10 as s10
import experiments.stage_10_eval as ev
import experiments.stage_10_fit as fit

S, R, B = W.S, W.R, W.B
RUNS = Path("/data/runs")
PARTNER_GRID_S = 0.5
PARTNER_WINDOW_S = ev.PROBE_HORIZON_S + ev.FIRST_AFTER_SLACK_S
NAN_MISMATCH_SD = 2.0              # covariate distance when one window has a value and the other has none
MIN_DIVE_CLIPS = 5                 # a per-dive interval is reported only for a dive with at least this many clips

PROBES_CROSS = ["forecast", "deliver_sonar", "deliver_camera"]
PLAN = {
    "full": PROBES_CROSS + ["mismatched_sonar", "mismatched_camera", "random_sonar", "random_camera", "fresh"],
    "sonar_only": ["forecast", "deliver_sonar", "mismatched_sonar"],
    "camera_only": ["forecast", "deliver_camera", "mismatched_camera"],
    "no_memory": list(PROBES_CROSS),
    "no_regeneration": list(PROBES_CROSS),
    "late_fusion": PROBES_CROSS + ["mismatched_sonar", "mismatched_camera"],
    "grid": PROBES_CROSS + ["mismatched_sonar", "mismatched_camera"],
    "persistence": list(PROBES_CROSS),
    "base": ["forecast"],
}
SHIFT_PLAN = {"full": list(PROBES_CROSS)}        # the offset-shift curve: the integrated engine only


def factories(em, flips, params, names):
    make = {"full": lambda: W.Engine(em, params),
            "sonar_only": lambda: W.Engine(em, params, sensors=("sonar",)),
            "camera_only": lambda: W.Engine(em, params, sensors=("camera",)),
            "no_memory": lambda: W.Engine(em, params, memory="none"),
            "no_regeneration": lambda: W.Engine(em, params, regenerate=False),
            "late_fusion": lambda: W.LateFusion(em, params),
            "grid": lambda: W.Engine(em, params, structure=False),
            "persistence": lambda: W.Persistence(em, flips),
            "base": lambda: W.BaseRate(em)}
    return {name: make[name] for name in names}


# ----------------------------------------------------------------------------- partners

def _window_means(t_obs, values, starts, length):
    """Mean of values (NaN-aware) over observations with t in [start, start + length), for each start."""
    order = np.argsort(t_obs, kind="stable")
    t_obs, values = t_obs[order], values[order]
    good = np.isfinite(values)
    csum = np.r_[0.0, np.cumsum(np.where(good, values, 0.0))]
    ccnt = np.r_[0, np.cumsum(good)]
    lo = np.searchsorted(t_obs, starts, side="left")
    hi = np.searchsorted(t_obs, starts + length, side="left")
    count = ccnt[hi] - ccnt[lo]
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(count > 0, (csum[hi] - csum[lo]) / np.maximum(count, 1), np.nan)


def first_return_log_range(dive):
    """Per ping: the median over sectors of the log range of the first strong return beyond the first bin (NaN when
    fewer than 4 sectors have one): a recorded proxy of the seabed or nearest-structure range."""
    ev_ = dive.sonar_events & dive.sonar_observed
    has = ev_[:, :, 1:].any(2)
    first = ev_[:, :, 1:].argmax(2) + 1
    logr = np.where(has, W.LOG_CENTRES[first], np.nan)
    out = np.nanmedian(np.where(has.sum(1, keepdims=True) >= 4, logr, np.nan), axis=1) if len(logr) else logr
    return out


def window_covariates(dive, starts):
    """Nuisance covariates of the windows [start, start + PARTNER_WINDOW_S): exact keys (sonar mode, gain group) and a
    continuous vector."""
    p, f = dive.pings, dive.frames
    keep = dive.keep_ping
    tp = p["t"][keep]
    length = PARTNER_WINDOW_S
    mode = np.round(_window_means(tp, p["mode"][keep].astype(float), starts, length))
    gain_group = np.round(_window_means(tp, np.searchsorted((80., 95.), p["gain"][keep], side="right").astype(float),
                                        starts, length))
    with np.errstate(invalid="ignore", divide="ignore"):
        cont = np.stack([
            _window_means(tp, np.log(np.maximum(p["range_setting_m"][keep].astype(float), .1)), starts, length),
            _window_means(tp, p["p10"][keep].astype(float), starts, length),
            _window_means(tp, p["p50"][keep].astype(float), starts, length),
            _window_means(tp, first_return_log_range(dive)[keep], starts, length),
            _window_means(dive.frame_t, f["depth_m"].astype(float), starts, length),
            _window_means(tp, p["pitch_deg"][keep].astype(float), starts, length),
            _window_means(dive.frame_t, f["tilt_deg"].astype(float), starts, length),
            _window_means(dive.frame_t, f["lum_mean"].astype(float), starts, length),
            _window_means(dive.frame_t, f["lum_std"].astype(float), starts, length),
            np.array([np.mean([abs(dive.heading_at(x + 1.0) - dive.heading_at(x)) for x in np.arange(s, s + 1.51, .5)])
                      for s in starts]),
        ], 1)
    return np.stack([mode, gain_group], 1), cont


COVARIATE_NAMES = ["log_range_setting", "sonar_p10", "sonar_p50", "first_return_log_range", "depth", "vehicle_pitch",
                   "camera_tilt", "camera_brightness", "camera_contrast", "turn_deg_s"]


def covariate_distance(cont, target, sd):
    """Standardized distance of candidate windows to a target window: a value missing on one side counts as
    NAN_MISMATCH_SD, a value missing on both sides as 0 (DECISIONS.md D13 section 3)."""
    diff = (cont - target) / sd
    both_nan = np.isnan(cont) & np.isnan(target)
    diff = np.where(both_nan, 0.0, np.where(np.isnan(diff), NAN_MISMATCH_SD, diff))
    return np.sqrt((diff ** 2).sum(1))


def candidate_starts(dive):
    """Partner window starts on a PARTNER_GRID_S grid, wholly inside a run."""
    out = []
    for t0, t1 in ev.runs(dive.pings, dive.frames):
        out += list(np.arange(t0, t1 - PARTNER_WINDOW_S + 1e-9, PARTNER_GRID_S))
    return np.array(out, float)


def probe_times(dive):
    out = []
    for t0, t1 in ev.runs(dive.pings, dive.frames):
        if t1 - t0 < ev.BURN_IN_S + ev.CLIP_S:
            continue
        for a, b in ev.clip_windows(t0, t1):
            out += [a + k * ev.PROBE_EVERY_S for k in range(int(round(ev.CLIP_S / ev.PROBE_EVERY_S)))]
    return np.array(out, float)


def select_partners(targets, pool, seed=None):
    """targets, pool: lists of ev.Dive. Returns {target name: {(which, round(tp, 2)): (pool index, offset)}} and a
    summary of the matches."""
    seed = s10.PARTNER_SEED_10 if seed is None else seed
    cands = []
    for k, dive in enumerate(pool):
        starts = candidate_starts(dive)
        exact, cont = window_covariates(dive, starts)
        cands.append((k, starts, exact, cont))
    all_cont = np.concatenate([c[3] for c in cands], 0)
    sd = np.nanstd(all_cont, 0)
    sd = np.where(sd > 0, sd, 1.0)
    rng = np.random.default_rng(seed)
    out, distances, same_dive, exact_ok = {}, [], 0, 0
    for target in targets:
        tps = probe_times(target)
        t_exact, t_cont = window_covariates(target, tps)
        mapping = {}
        for i, tp in enumerate(tps):
            best, best_d, eligible = None, np.inf, []
            for k, starts, exact, cont in cands:
                ok = np.ones(len(starts), bool)
                if pool[k].name == target.name:
                    ok &= np.abs(starts - tp) >= ev.PARTNER_EXCLUSION_S
                idx = np.flatnonzero(ok)
                eligible += [(k, j) for j in idx]
                match = idx[(exact[idx] == t_exact[i]).all(1)]
                if not len(match):
                    continue
                dist = covariate_distance(cont[match], t_cont[i], sd)
                j = int(np.argmin(dist))
                if dist[j] < best_d:
                    best, best_d = (k, float(starts[match[j]])), float(dist[j])
            if best is None:            # no window with the same configuration: nearest on the continuous part only
                for kk, starts, exact, cont in cands:
                    ok = np.ones(len(starts), bool)
                    if pool[kk].name == target.name:
                        ok &= np.abs(starts - tp) >= ev.PARTNER_EXCLUSION_S
                    idx = np.flatnonzero(ok)
                    if not len(idx):
                        continue
                    dist = covariate_distance(cont[idx], t_cont[i], sd)
                    jj = int(np.argmin(dist))
                    if dist[jj] < best_d:
                        best, best_d = (kk, float(starts[idx[jj]])), float(dist[jj])
            else:
                exact_ok += 1
            if best is not None:
                mapping[("mismatched", round(float(tp), 2))] = (best[0], float(tp - best[1]))
                distances.append(best_d)
                same_dive += pool[best[0]].name == target.name
            if eligible:
                k, j = eligible[int(rng.integers(len(eligible)))]
                starts = cands[k][1]
                mapping[("random", round(float(tp), 2))] = (k, float(tp - starts[j]))
        out[target.name] = mapping
    summary = {"probes": int(len(distances)), "exact_configuration_share": exact_ok / max(len(distances), 1),
               "same_dive_share": same_dive / max(len(distances), 1),
               "distance_sd_units_quartiles": np.quantile(distances, [.25, .5, .75]).round(3).tolist()
               if distances else None, "covariates": COVARIATE_NAMES, "exclusion_s": ev.PARTNER_EXCLUSION_S}
    return out, summary


# ----------------------------------------------------------------------------- evaluation of one part

def load_part(dive, part, mode="development", protocol_sha256=None, camera_shift_s=0.0):
    pings, frames, fish = ev.load(dive, mode, protocol_sha256)
    if dive == ev.D1_DIVE and part != "all":
        lag = float(np.median(frames["sync_lag_s"]))
        pings = fit._subset(pings, ev.d1_part(dive, pings["t"] + lag) == part)
        frames = fit._subset(frames, ev.d1_part(dive, frames["t_camera"]) == part)
    dv = ev.Dive(dive, mode, protocol_sha256, camera_shift_s=camera_shift_s, arrays=(pings, frames, fish))
    dv.part = part
    return dv


def run_part(target, pool, partners, em_model, params, names, plan, runs=None):
    """Every condition over the runs of one part (all, or the given run indices); returns per-clip tables."""
    em = W.Emissions(em_model)
    facs = factories(em, em_model["persistence"], params, names)
    mapping = {key: (pool[k], offset) for key, (k, offset) in partners.items()} if partners else None
    tables, calibration, motion, lineage, created, clip_runs = [], {}, {}, {}, {}, {}
    all_runs = [r for r in ev.runs(target.pings, target.frames) if r[1] - r[0] >= ev.BURN_IN_S + ev.CLIP_S]
    chosen = all_runs if runs is None else [all_runs[i] for i in runs]
    start = time.time()
    dropouts = {"count": 0, "seconds": 0.0}
    for t0, t1 in chosen:
        res = ev.run_window(target, t0, t1, facs, {k: v for k, v in plan.items() if k in names}, mapping)
        tables += [[[target.name, target.part] + list(k), v] for k, v in res["table"]]
        clip_runs.update({f"{target.name}|{c[0]}": f"{t0:.2f}" for c in res["clips"]})
        n_drop, s_drop = ev.camera_dropouts(target.frames, t0, t1)     # recorded alignment (runs are unshifted)
        dropouts["count"] += n_drop
        dropouts["seconds"] += s_drop
        for key, hist in res["calibration"]:
            calibration[tuple(key)] = calibration.get(tuple(key), 0) + np.array(hist)
        motion.update({f"{target.name}|{k}": v for k, v in res["motion"].items()})
        for name, value in res["lineage"].items():
            if value:
                agg = lineage.setdefault(name, {})
                for op, n in value.items():
                    agg[op] = agg.get(op, 0) + n
        for name, value in res["created"].items():
            if value:
                agg = created.setdefault(name, {})
                for op, n in value.items():
                    agg[op] = agg.get(op, 0) + n
    return {"dive": target.name, "part": target.part, "camera_shift_s": target.camera_shift, "tables": tables,
            "calibration": [[list(k), v.tolist()] for k, v in calibration.items()], "motion": motion,
            "clip_runs": clip_runs, "camera_dropouts": dropouts,
            "lineage": lineage, "created": created, "runs": len(chosen), "seconds": time.time() - start,
            "recorded_seconds": float(sum(t1 - t0 for t0, t1 in chosen))}


# ----------------------------------------------------------------------------- summaries and contrasts

def shifted(name, shift):
    """Condition label of a run whose camera stream was shifted by `shift` seconds (the offset-shift curve)."""
    return name if not shift else f"{name}@{shift:+g}"


def clip_sums(results):
    """{(dive, clip): {(condition, measure, sensor, horizon): [ll, n]}} from run_part results; horizon None is kept as
    'None', and an 'all' horizon sums h0-h2. Shifted runs carry their shift in the condition label."""
    out = {}
    for res in results:
        for key, (ll, n, _) in res["tables"]:
            dive, part, clip, name, measure, sensor, horizon = key
            name = shifted(name, res.get("camera_shift_s", 0.0))
            if sensor.startswith("coverage"):
                continue
            cell = out.setdefault((dive, clip), {})
            for h in ([str(horizon), "all"] if horizon in ("h0", "h1", "h2") else [str(horizon)]):
                entry = cell.setdefault((name, measure, sensor, h), [0.0, 0])
                entry[0] += ll
                entry[1] += n
    return out


def summarize(results):
    sums = clip_sums(results)
    motion = {}
    for res in results:              # strata from the unshifted runs (the compass is never shifted)
        if not res.get("camera_shift_s"):
            motion.update(res["motion"])
    table = {}
    for (dive, clip), cell in sums.items():
        meta = motion.get(f"{dive}|{clip}")
        for scope in ("pooled", dive, "stratum_" + (meta["stratum"] if meta else "unknown")):
            for key, (ll, n) in cell.items():
                entry = table.setdefault(scope + "|" + "|".join(key), [0.0, 0])
                entry[0] += ll
                entry[1] += n
    coverage = {}
    for res in results:
        for key, (value, n, _) in res["tables"]:
            dive, part, clip, name, measure, sensor, horizon = key
            name = shifted(name, res.get("camera_shift_s", 0.0))
            if sensor.startswith("coverage"):
                entry = coverage.setdefault(f"{name}|{measure}|{sensor}|{horizon}", [0.0, 0])
                entry[0] += value
                entry[1] += n
    calibration = {}
    for res in results:
        for (name, measure, sensor), hist in res["calibration"]:
            key = f"{shifted(name, res.get('camera_shift_s', 0.0))}|{measure}|{sensor}"
            calibration[key] = calibration.get(key, 0) + np.array(hist, float)
    return {"bits_per_cell": {k: round(v[0] / v[1], 5) for k, v in sorted(table.items()) if v[1]},
            "cells": {k: v[1] for k, v in sorted(table.items())},
            "ece": {k: round(ece(h), 5) for k, h in sorted(calibration.items()) if h[:, 0].sum()},
            "coverage": {k: round(v[0] / v[1], 4) for k, v in sorted(coverage.items()) if v[1]},
            "clips": len(sums), "strata": {s: sum(1 for m in motion.values() if m and m["stratum"] == s)
                                           for s in ("low", "high")}}


def ece(hist):
    """Expected calibration error from a (bins x [cells, sum p, sum events]) histogram."""
    hist = np.asarray(hist, float)
    return float(np.abs(hist[:, 1] - hist[:, 2]).sum() / max(hist[:, 0].sum(), 1.0))


def paired_share(sums, a, b, rng, replicates=2000, dives=None):
    """Share of clips where a's bits per cell exceed b's (ties count one half), with a dive-stratified clip bootstrap:
    a within-clip detection rate, null 0.5."""
    by_dive = {}
    for k, cell in sorted(sums.items()):
        if a in cell and b in cell and cell[a][1] and cell[b][1] and (dives is None or k[0] in dives):
            x, y = cell[a][0] / cell[a][1], cell[b][0] / cell[b][1]
            by_dive.setdefault(k[0], []).append(1.0 if x > y else 0.5 if x == y else 0.0)
    if not by_dive:
        return {"estimate": None, "low": None, "high": None, "clips": 0}
    groups = [np.array(by_dive[d]) for d in sorted(by_dive)]
    stat = lambda gs: float(np.concatenate(gs).mean())
    draws = np.array([stat([g[rng.integers(0, len(g), len(g))] for g in groups]) for _ in range(replicates)])
    lo, hi = np.quantile(draws, [.025, .975])
    return {"estimate": stat(groups), "low": float(lo), "high": float(hi), "clips": int(sum(len(g) for g in groups)),
            "per_dive": {d: float(np.mean(by_dive[d])) for d in sorted(by_dive)}}


def contrast(sums, a, b, rng, replicates=2000, dives=None, keep=None, block_of=None, per_dive=True):
    """Bits per cell of a minus b (each a (condition, measure, sensor, horizon) key) over the clips having both;
    95% percentile interval from a clip bootstrap stratified by dive. Pooled and per dive.
      keep:     only these (dive, clip) keys (a motion stratum);
      block_of: {(dive, clip): block} -- resample blocks (each clip's run) instead of clips, within dives: the
                run-level sensitivity analysis for adjacent clips that share engine state;
      per_dive: also give each dive's estimate, with a within-dive interval when the dive has at least MIN_DIVE_CLIPS
                clips (fewer give no meaningful interval)."""
    clips = [(k, cell[a], cell[b]) for k, cell in sorted(sums.items()) if a in cell and b in cell
             and cell[a][1] and cell[b][1] and (dives is None or k[0] in dives) and (keep is None or k in keep)]
    if not clips:
        return {"estimate": None, "low": None, "high": None, "clips": 0}
    by_dive, n_clips = {}, {}
    for k, x, y in clips:
        n_clips[k[0]] = n_clips.get(k[0], 0) + 1
    if block_of is None:
        for k, x, y in clips:
            by_dive.setdefault(k[0], []).append((x, y))
    else:
        blocks = {}
        for k, x, y in clips:
            e = blocks.setdefault((k[0], block_of.get(k, k[1])), [[0.0, 0], [0.0, 0]])
            e[0][0] += x[0]
            e[0][1] += x[1]
            e[1][0] += y[0]
            e[1][1] += y[1]
        for (d, _), (x, y) in sorted(blocks.items()):
            by_dive.setdefault(d, []).append((x, y))

    def stat(groups):
        la = sum(x[0] for g in groups for x, _ in g)
        na = sum(x[1] for g in groups for x, _ in g)
        lb = sum(y[0] for g in groups for _, y in g)
        nb = sum(y[1] for g in groups for _, y in g)
        return la / na - lb / nb if na and nb else np.nan

    def boot(groups):
        draws = []
        for _ in range(replicates):
            draws.append(stat([[g[i] for i in rng.integers(0, len(g), len(g))] for g in groups]))
        draws = np.array(draws)
        defined = np.isfinite(draws)
        lo, hi = np.quantile(draws[defined], [.025, .975]) if defined.any() else (np.nan, np.nan)
        return float(lo), float(hi), float(defined.mean())

    groups = [by_dive[d] for d in sorted(by_dive)]
    lo, hi, defined = boot(groups)
    out = {"estimate": float(stat(groups)), "low": lo, "high": hi, "clips": len(clips),
           "resampled_units": int(sum(len(g) for g in groups)), "bootstrap_replicates_defined": defined}
    if per_dive:
        out["per_dive"] = {}
        for d in sorted(by_dive):
            entry = {"estimate": float(stat([by_dive[d]])), "low": None, "high": None, "clips": n_clips[d]}
            if n_clips[d] >= MIN_DIVE_CLIPS:
                entry["low"], entry["high"], _ = boot([by_dive[d]])
            out["per_dive"][d] = entry
    return out


CONTRASTS = {
    # name: (a, b)  -- each (condition, measure, sensor, horizon)
    "P1_sonar_to_camera_matched_vs_mismatched": (("full", "deliver_sonar", "camera", "all"),
                                                 ("full", "deliver_sonar_mismatched", "camera", "all")),
    "P1r_sonar_to_camera_matched_vs_random": (("full", "deliver_sonar", "camera", "all"),
                                              ("full", "deliver_sonar_random", "camera", "all")),
    "P2_camera_to_sonar_matched_vs_mismatched": (("full", "deliver_camera", "sonar", "all"),
                                                 ("full", "deliver_camera_mismatched", "sonar", "all")),
    "P2r_camera_to_sonar_matched_vs_random": (("full", "deliver_camera", "sonar", "all"),
                                              ("full", "deliver_camera_random", "sonar", "all")),
    "P3_sonar_retention_full_vs_no_memory_2s": (("full", "deliver_camera_first_after_2", "sonar", "None"),
                                                ("no_memory", "deliver_camera_first_after_2", "sonar", "None")),
    "P3_camera_retention_full_vs_no_memory_2s": (("full", "deliver_sonar_first_after_2", "camera", "None"),
                                                 ("no_memory", "deliver_sonar_first_after_2", "camera", "None")),
    "P4_revision_vs_fresh_sonar": (("full", "forecast", "sonar", "all"), ("full_fresh", "forecast", "sonar", "all")),
    "P4_revision_vs_fresh_camera": (("full", "forecast", "camera", "all"),
                                    ("full_fresh", "forecast", "camera", "all")),
    # secondary and diagnostic
    "guard_full_vs_grid_sonar_h2": (("full", "forecast", "sonar", "h2"), ("grid", "forecast", "sonar", "h2")),
    "guard_full_vs_grid_camera_h2": (("full", "forecast", "camera", "h2"), ("grid", "forecast", "camera", "h2")),
    "full_vs_persistence_sonar_h2": (("full", "forecast", "sonar", "h2"),
                                     ("persistence", "forecast", "sonar", "h2")),
    "full_vs_persistence_camera_h2": (("full", "forecast", "camera", "h2"),
                                      ("persistence", "forecast", "camera", "h2")),
    "grid_matched_vs_mismatched_camera": (("grid", "deliver_sonar", "camera", "all"),
                                          ("grid", "deliver_sonar_mismatched", "camera", "all")),
    "full_vs_late_fusion_deliver_sonar_camera": (("full", "deliver_sonar", "camera", "all"),
                                                 ("late_fusion", "deliver_sonar", "camera", "all")),
    "full_vs_late_fusion_deliver_camera_sonar": (("full", "deliver_camera", "sonar", "all"),
                                                 ("late_fusion", "deliver_camera", "sonar", "all")),
    "full_vs_sonar_only_deliver_sonar_camera": (("full", "deliver_sonar", "camera", "all"),
                                                ("sonar_only", "deliver_sonar", "camera", "all")),
    "full_vs_camera_only_deliver_camera_sonar": (("full", "deliver_camera", "sonar", "all"),
                                                 ("camera_only", "deliver_camera", "sonar", "all")),
    "full_vs_no_regeneration_forecast_sonar": (("full", "forecast", "sonar", "all"),
                                               ("no_regeneration", "forecast", "sonar", "all")),
    "sonar_retention_full_vs_grid_2s": (("full", "deliver_camera_first_after_2", "sonar", "None"),
                                        ("grid", "deliver_camera_first_after_2", "sonar", "None")),
    "sonar_retention_full_vs_persistence_2s": (("full", "deliver_camera_first_after_2", "sonar", "None"),
                                               ("persistence", "deliver_camera_first_after_2", "sonar", "None")),
    # stream-swap detection: the belief's surprise at the stream it is given, true minus swapped (first 0.5 s)
    "swap_detection_camera_stream": (("full", "deliver_camera_delivered", "camera", "h0"),
                                     ("full", "deliver_camera_mismatched_delivered", "camera", "h0")),
    "swap_detection_sonar_stream": (("full", "deliver_sonar_delivered", "sonar", "h0"),
                                    ("full", "deliver_sonar_mismatched_delivered", "sonar", "h0")),
}
SHARES = {"swap_detection_camera_stream_share": CONTRASTS["swap_detection_camera_stream"],
          "swap_detection_sonar_stream_share": CONTRASTS["swap_detection_sonar_stream"]}


def contrasts(results, seed, replicates=2000, names=None, table=None):
    sums = clip_sums(results)
    rng = np.random.default_rng(seed)
    out = {}
    for name, (a, b) in (CONTRASTS if table is None else table).items():
        if names is None or name in names:
            out[name] = contrast(sums, a, b, rng, replicates)
    return out


# ----------------------------------------------------------------------------- the development pilot (DECISIONS.md D9, D12)

PILOT_TARGETS = [("2024-07-09_16-27-15", "all"), (ev.D1_DIVE, "heldout")]
PILOT_SHIFTS_S = (-0.5, 1.0)          # two points of the offset-shift curve, to cost it before the freeze
PILOT_CHUNK_S = 100.0


STRUCTURE_PRIOR_KEYS = ("q_out_scale", "q_out_scale_camera", "q_in", "q_in_camera")


def engine_params(prior):
    """The engine's parameters: the fitted link (D12) and the structure prior chosen by the D12 sweep."""
    link = json.loads((fit.MODELS / "link_v1.json").read_text())["link"]
    assert set(prior) == set(STRUCTURE_PRIOR_KEYS), prior
    return {"link": link, **{k: float(prior[k]) for k in STRUCTURE_PRIOR_KEYS}}


def pilot_job(dive, part, chunk, n_chunks, shift, tag, prior):
    """One chunk of one development part (every condition, or the integrated engine alone when shifted); the per-clip
    tables go to the Volume, and only timing comes back."""
    import experiments.stage_10_tune as tune
    start = time.time()
    em_model = json.loads((fit.MODELS / "emissions_v2.json").read_text())
    params = engine_params(prior)
    pool = [load_part(d, p) for d, p in PILOT_TARGETS]
    if shift:
        target = load_part(dive, part, camera_shift_s=shift)
        partners, names, plan = None, list(SHIFT_PLAN), SHIFT_PLAN
    else:
        target = next(x for x in pool if (x.name, x.part) == (dive, part))
        mapping, partner_summary = select_partners(pool, pool)
        partners, names, plan = mapping[dive], list(PLAN), PLAN
    runs = [r for r in ev.runs(target.pings, target.frames) if r[1] - r[0] >= ev.BURN_IN_S + ev.CLIP_S]
    chosen = tune.run_chunks(runs, n_chunks)[chunk] if runs else []
    res = run_part(target, pool, partners, em_model, params, names, plan, runs=chosen)
    res["params"] = params
    folder = RUNS / "pilot" / tag
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{dive}_{part}_{shift:+g}_{chunk}.json"
    (folder / name).write_text(json.dumps(res))
    out = {"file": name, "dive": dive, "part": part, "shift": shift, "chunk": chunk, "runs": res["runs"],
           "recorded_seconds": res["recorded_seconds"], "seconds": time.time() - start}
    if not shift:
        out["partners"] = partner_summary
    return out


PILOT_CONTRAST_SHIFTS = {f"shift_{shift:+g}_{sensor}": (("full", f"deliver_{other}", sensor, "all"),
                                                        (shifted("full", shift), f"deliver_{other}", sensor, "all"))
                         for shift in PILOT_SHIFTS_S for sensor, other in (("sonar", "camera"), ("camera", "sonar"))}


def pilot_summary(tag):
    folder = RUNS / "pilot" / tag
    results = [json.loads(path.read_text()) for path in sorted(folder.glob("*.json")) if path.name != "summary.json"]
    both = contrasts(results, s10.PILOT_SEED_10, table={**CONTRASTS, **PILOT_CONTRAST_SHIFTS})
    out = {"tag": tag, "files": len(results), "summary": summarize(results),
           "contrasts": {k: v for k, v in both.items() if k in CONTRASTS},
           "shift_contrasts": {k: v for k, v in both.items() if k in PILOT_CONTRAST_SHIFTS}}
    sums, rng = clip_sums(results), np.random.default_rng(s10.PILOT_SEED_10)
    out["shares"] = {k: paired_share(sums, a, b, rng) for k, (a, b) in SHARES.items()}
    motion, blocks, dropouts = {}, {}, {}
    for res in results:                   # from the unshifted runs, as in the confirmatory summary
        if res.get("camera_shift_s"):
            continue
        for key, meta in res["motion"].items():
            dive, clip = key.split("|")
            motion[(dive, clip)] = meta["stratum"] if meta else "unknown"
        for key, t0 in res.get("clip_runs", {}).items():
            dive, clip = key.split("|")
            blocks[(dive, clip)] = t0
        if "camera_dropouts" in res:
            agg = dropouts.setdefault(res["dive"], {"count": 0, "seconds": 0.0})
            agg["count"] += res["camera_dropouts"]["count"]
            agg["seconds"] += res["camera_dropouts"]["seconds"]
    candidates = [k for k in CONTRASTS if k.startswith(("P2_", "P3_", "P4_"))]
    out["motion_strata"] = {f"{k}|{s}": contrast(sums, *CONTRASTS[k], rng, keep={c for c, v in motion.items() if v == s})
                            for k in candidates for s in ("low", "high")}
    out["run_bootstrap"] = {k: contrast(sums, *CONTRASTS[k], rng, block_of=blocks, per_dive=False)
                            for k in candidates} if blocks else {}
    out["camera_dropouts"] = dropouts
    lineage, created, seconds, recorded = {}, {}, {}, {}
    for res in results:
        key = shifted("all", res.get("camera_shift_s", 0.0))
        seconds[key] = seconds.get(key, 0.0) + res["seconds"]
        recorded[key] = recorded.get(key, 0.0) + res["recorded_seconds"]
        for name, ops in res["lineage"].items():
            agg = lineage.setdefault(shifted(name, res.get("camera_shift_s", 0.0)), {})
            for op, n in ops.items():
                agg[op] = agg.get(op, 0) + n
        for name, ops in res["created"].items():
            agg = created.setdefault(shifted(name, res.get("camera_shift_s", 0.0)), {})
            for op, n in ops.items():
                agg[op] = agg.get(op, 0) + n
    out["lineage"], out["created"] = lineage, created
    out["compute"] = {k: {"seconds": seconds[k], "recorded_seconds": recorded[k],
                          "per_recorded_second": seconds[k] / max(recorded[k], 1)} for k in seconds}
    (folder / "summary.json").write_text(json.dumps(out))
    return out
