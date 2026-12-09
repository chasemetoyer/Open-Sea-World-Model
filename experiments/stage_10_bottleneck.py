"""Stage 10 after the report (DECISIONS.md D16, post hoc): where the cross-modal information goes.

Development data only (the pilots' two parts as targets; the training dives to fit B2's predictors). The sealed test
dives are never read. Nothing here changes the engine, a fitted model or a frozen file.

  B1  coupling inside the engine, both directions: at each probe, copies of the belief receive one sensor while the
      other is withheld: nothing, the true stream, the mismatched partner's stream (as P2), all-events and no-events
      streams at the true stream's times and settings (the largest change any input can make), and the true stream
      with that sensor's evidence tempering set to 1 in the copy only. Every withheld observation of the other sensor
      in (0, 2] s is scored, as P2 does (D16 correction), with the first-after scores as a secondary measure.
  B2  information in the data: flexible predictors (deterministic gradient-boosted trees), see b2_* below.
  B3  the D12 link statistics on development frame-ping pairs, with and without the seabed tags.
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
import experiments.stage_10_run as run
import experiments.stage_10_tune as tune

OUT = run.RUNS / "bottleneck"
TARGETS = list(run.PILOT_TARGETS)                 # [(validation dive, "all"), (D1 dive, "heldout")]
DIRECTIONS = {"camera_to_sonar": ("camera", "sonar"), "sonar_to_camera": ("sonar", "camera")}   # (delivered, scored)
VARIANTS = ("none", "true", "mismatched", "all_events", "no_events", "true_tau1")
CHUNK_S = 100.0
ROUND = 6                                        # decimals kept in the results written to the repository


def cpu_flags():
    """The host's relevant instruction-set flags (recorded with every result, D15 §7)."""
    try:
        text = Path("/proc/cpuinfo").read_text()
    except OSError:
        return None
    for line in text.splitlines():
        if line.startswith("flags"):
            have = set(line.split(":", 1)[1].split())
            return sorted(have & {"avx", "avx2", "fma", "avx512f", "avx512bw", "avx512vl", "avx512_vnni"})
    return None


def log2_score(prob, events, mask):
    """Sum of log2 scores over the masked cells and their count (ev.Scores.add's rule)."""
    p = np.clip(prob[mask], 1e-6, 1 - 1e-6)
    e = events[mask]
    return float(np.sum(np.where(e, np.log2(p), np.log2(1 - p)))), int(len(p))


# ----------------------------------------------------------------------------- B1: coupling inside the engine

def window_items(dive, future, tp, deliver, partner=None):
    """The probe window's events in time order, built as ev.fork_probe builds them: the withheld sensor's true events
    and the delivered sensor's events (true, or the partner's when partner = (dive, offset) is given)."""
    items = [(t, dive, kind, index) for t, kind, index in future
             if t > tp and not (partner is not None and kind == deliver)]
    if partner is not None:
        pdive, offset = partner
        items += [(t + offset, pdive, kind, index)
                  for t, kind, index in pdive.stream(tp - offset,
                                                     tp - offset + ev.PROBE_HORIZON_S + ev.FIRST_AFTER_SLACK_S)
                  if kind == deliver and t + offset > tp]
    items.sort(key=lambda x: (x[0], x[2]))
    return items


def scored_targets(items, tp, scored):
    """{(t, index): (horizon bin or None, [first-after lengths])} for the withheld sensor's events, as ev.fork_probe
    keys them."""
    out, done = {}, set()
    for t, _, kind, index in items:
        if kind != scored:
            continue
        hb = ev.horizon_bin(t - tp)
        lengths = []
        for length in ev.MASK_LENGTHS:
            if t - tp > length and length not in done:
                done.add(length)
                lengths.append(length)
        if hb is not None or lengths:
            out[(t, index)] = (hb, lengths)
    return out


def replay(model, dive, tp, items, deliver, scored, variant, held, targets):
    """Replay one probe window into a copy of the belief under `variant`; returns {(t, index): (prob, map key)} at the
    scored events. The copy's vehicle pitch is held at its probe-time value (as in ev.fork_probe)."""
    fork = model.copy()
    if variant == "true_tau1":
        fork.p[f"tau_{deliver}"] = 1.0
    out = {}
    for t, src, kind, index in items:
        fork.advance(t, dive.heading_at(t))
        if kind == deliver:
            if variant == "none":
                continue
            if kind == "sonar":
                e, o, cfg = src.sonar_obs(index)
                e = o.copy() if variant == "all_events" else np.zeros_like(e) if variant == "no_events" else e
                fork.observe_sonar(e, o, {**cfg, "pitch": held})
            else:
                e, cfg = src.camera_obs(index)
                e = np.ones_like(e) if variant == "all_events" else np.zeros_like(e) if variant == "no_events" else e
                fork.observe_camera(e, {**cfg, "pitch": held})
            continue
        if (t, index) not in targets:
            continue
        if kind == "sonar":
            _, _, cfg = dive.sonar_obs(index)
        else:
            _, cfg = dive.camera_obs(index)
        prob = fork.predict(kind, {**cfg, "pitch": held})
        out[(t, index)] = (prob, fork.hyps[0].key() if fork.hyps else None)
    return out


def _add(table, key, value, n):
    entry = table.setdefault(key, [0.0, 0])
    entry[0] += value
    entry[1] += n


def probe(table, clip, model, dive, future, tp, partner):
    """B1 at one probe: every variant in both directions."""
    held = dive.pitch_at(tp)
    for direction, (deliver, scored) in DIRECTIONS.items():
        true_items = window_items(dive, future, tp, deliver)
        targets = scored_targets(true_items, tp, scored)
        if not targets:
            continue
        preds = {}
        for variant in VARIANTS:
            if variant == "mismatched":
                if partner is None:
                    continue
                items = window_items(dive, future, tp, deliver, partner)
            else:
                items = true_items
            preds[variant] = replay(model, dive, tp, items, deliver, scored, variant, held, targets)
        for (t, index), (hb, lengths) in targets.items():
            if scored == "sonar":
                e, mask, _ = dive.sonar_obs(index)
            else:
                e, _ = dive.camera_obs(index)
                mask = np.ones_like(e, bool)
            base = preds["none"].get((t, index))
            for variant, got in preds.items():
                if (t, index) not in got:
                    continue
                prob, key = got[(t, index)]
                ll, n = log2_score(prob, e, mask)
                if hb is not None:
                    _add(table, (clip, direction, variant, "score", hb), ll, n)
                for length in lengths:
                    _add(table, (clip, direction, variant, f"first_after_{length:g}", "None"), ll, n)
                if variant != "none" and base is not None and hb is not None:
                    _add(table, (clip, direction, variant, "abs_dp", hb),
                         float(np.abs(prob - base[0])[mask].sum()), n)
                    _add(table, (clip, direction, variant, "map_differs", hb), float(key != base[1]), 1)


def coupling_part(target, pool, partners, em_model, params, runs):
    """B1 over the given runs of one development part (the full engine only, as in ev.run_window)."""
    em = W.Emissions(em_model)
    make = run.factories(em, em_model["persistence"], params, ["full"])["full"]
    mapping = {key: (pool[k], offset) for key, (k, offset) in partners.items()} if partners else {}
    table, n_probes = {}, 0
    for t0, t1 in runs:
        model = make()
        clips = ev.clip_windows(t0, t1)
        stream = target.stream(t0, t1)
        probe_times = [a + k * ev.PROBE_EVERY_S for a, b in clips for k in range(int(round(ev.CLIP_S / ev.PROBE_EVERY_S)))]
        nxt = 0
        for n, (t, kind, index) in enumerate(stream):
            while nxt < len(probe_times) and probe_times[nxt] <= t:
                tp = probe_times[nxt]
                future = [x for x in stream[n:] if x[0] <= tp + ev.PROBE_HORIZON_S + ev.FIRST_AFTER_SLACK_S]
                probe(table, ev._clip_of(clips, tp), model, target, future, tp, mapping.get(("mismatched", round(tp, 2))))
                n_probes += 1
                nxt += 1
            model.advance(t, target.heading_at(t))
            if kind == "sonar":
                e, o, cfg = target.sonar_obs(index)
                model.observe_sonar(e, o, cfg)
            else:
                e, cfg = target.camera_obs(index)
                model.observe_camera(e, cfg)
    return table, n_probes


def coupling_job(dive, part, chunk, n_chunks, tag, prior):
    """One chunk of one development part; the per-clip table goes to the Volume, a small report comes back."""
    start = time.time()
    em_model = json.loads((fit.MODELS / "emissions_v2.json").read_text())
    params = run.engine_params(prior)
    pool = [run.load_part(d, p) for d, p in TARGETS]
    target = next(x for x in pool if (x.name, x.part) == (dive, part))
    mapping, _ = run.select_partners(pool, pool)
    runs = [r for r in ev.runs(target.pings, target.frames) if r[1] - r[0] >= ev.BURN_IN_S + ev.CLIP_S]
    chosen = [runs[i] for i in tune.run_chunks(runs, n_chunks)[chunk]] if runs else []
    table, n_probes = coupling_part(target, pool, mapping[dive], em_model, params, chosen)
    out = {"dive": dive, "part": part, "chunk": chunk, "n_chunks": n_chunks, "runs": len(chosen), "probes": n_probes,
           "recorded_seconds": float(sum(b - a for a, b in chosen)), "cpu_flags": cpu_flags(), "params": params,
           "table": [[[dive, part] + list(k), v] for k, v in table.items()]}
    folder = OUT / tag / "b1"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{dive}_{part}_{chunk}.json"
    (folder / name).write_text(json.dumps(out))
    return {"file": name, "dive": dive, "part": part, "chunk": chunk, "runs": len(chosen), "probes": n_probes,
            "recorded_seconds": out["recorded_seconds"], "cpu_flags": out["cpu_flags"], "seconds": time.time() - start}


def n_chunks_of(dive, part):
    """Chunks of about CHUNK_S recorded seconds for a part (the pilots' granularity)."""
    target = run.load_part(dive, part)
    runs = [r for r in ev.runs(target.pings, target.frames) if r[1] - r[0] >= ev.BURN_IN_S + ev.CLIP_S]
    total = sum(b - a for a, b in runs)
    return max(1, min(len(runs), int(np.ceil(total / CHUNK_S))))


# ----------------------------------------------------------------------------- B1 summary

def b1_sums(results):
    """{(dive, clip): {(direction, variant, measure, horizon): [sum, n]}}, with an 'all' horizon summing h0-h2."""
    sums = {}
    for res in results:
        for key, (value, n) in res["table"]:
            dive, part, clip, direction, variant, measure, horizon = key
            cell = sums.setdefault((dive, clip), {})
            for h in ([horizon, "all"] if horizon in ("h0", "h1", "h2") else [horizon]):
                entry = cell.setdefault((direction, variant, measure, h), [0.0, 0])
                entry[0] += value
                entry[1] += n
    for cell in sums.values():                            # zero references, so contrast() returns a plain mean
        for key in list(cell):
            if key[2] in ("abs_dp", "map_differs"):
                cell[("zero",) + key[1:]] = [0.0, cell[key][1]]
    return sums


def _rounded(x):
    if isinstance(x, float):
        return round(x, ROUND)
    if isinstance(x, dict):
        return {k: _rounded(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_rounded(v) for v in x]
    return x


def b1_summary(results):
    sums = b1_sums(results)
    dives = sorted({d for d, _ in sums})

    def con(a, b):
        return run.contrast(sums, a, b, np.random.default_rng(s10.BOOTSTRAP_SEED_10), dives=dives)

    out = {"clips": len(sums), "dives": dives, "probes": int(sum(r["probes"] for r in results)),
           "cpu_flags": sorted({",".join(r["cpu_flags"] or []) for r in results}), "contrasts": {}, "levels": {}}
    for direction in DIRECTIONS:
        for variant in VARIANTS:
            out["levels"][f"{direction}|{variant}|score"] = con((direction, variant, "score", "all"),
                                                                (direction, "none", "score", "all")) \
                if variant != "none" else None
        c = out["contrasts"]
        c[f"{direction}|true_minus_mismatched"] = con((direction, "true", "score", "all"),
                                                      (direction, "mismatched", "score", "all"))
        c[f"{direction}|true_minus_none"] = con((direction, "true", "score", "all"), (direction, "none", "score", "all"))
        c[f"{direction}|all_events_minus_no_events"] = con((direction, "all_events", "score", "all"),
                                                           (direction, "no_events", "score", "all"))
        c[f"{direction}|tau1_true_minus_mismatched"] = con((direction, "true_tau1", "score", "all"),
                                                           (direction, "mismatched", "score", "all"))
        c[f"{direction}|tau1_true_minus_true"] = con((direction, "true_tau1", "score", "all"),
                                                     (direction, "true", "score", "all"))
        for length in ev.MASK_LENGTHS:
            c[f"{direction}|first_after_{length:g}|true_minus_mismatched"] = con(
                (direction, "true", f"first_after_{length:g}", "None"),
                (direction, "mismatched", f"first_after_{length:g}", "None"))
        for variant in VARIANTS[1:]:
            c[f"{direction}|{variant}|mean_abs_dp"] = con((direction, variant, "abs_dp", "all"),
                                                          ("zero", variant, "abs_dp", "all"))
            c[f"{direction}|{variant}|map_differs_share"] = con((direction, variant, "map_differs", "all"),
                                                                ("zero", variant, "map_differs", "all"))
        extremes = [out["contrasts"][f"{direction}|all_events_minus_no_events"]]
        for variant in ("all_events", "no_events"):
            extremes.append(con((direction, variant, "score", "all"), (direction, "none", "score", "all")))
        out["contrasts"][f"{direction}|extreme_range"] = {
            "all_events_minus_none": extremes[1], "no_events_minus_none": extremes[2],
            "largest_abs_change_bits_per_cell": max(abs(x["estimate"]) for x in extremes if x["estimate"] is not None)}
    return _rounded(out)


# ----------------------------------------------------------------------------- B3: the link on development data

def link_rows_dev(dive, part, tagged):
    """tune.link_rows's pairs (the sonar's surface altitude, the camera's top band), with or without the seabed tags."""
    if tagged:
        return tune.link_rows(dive, part)
    pings, frames = fit.part_arrays(dive, part)
    dv = ev.Dive(dive, arrays=(pings, frames, {}))
    kept = np.flatnonzero(dv.keep_ping)
    tp = pings["t"][kept]
    used, rows, no_surface = set(), [], 0
    for j in range(len(dv.frame_t)):
        k = int(np.clip(np.searchsorted(tp, dv.frame_t[j]), 1, len(tp) - 1))
        k = k if abs(tp[k] - dv.frame_t[j]) < abs(tp[k - 1] - dv.frame_t[j]) else k - 1
        if abs(tp[k] - dv.frame_t[j]) > tune.PAIR_TOLERANCE_S or kept[k] in used:
            continue
        used.add(kept[k])
        e, o, cfg = dv.sonar_obs(kept[k])
        surf = W.sonar_surface(e & o, cfg)
        if surf is None:
            no_surface += 1
            continue
        ec, ccfg = dv.camera_obs(j)
        top = W.camera_surface_top(ec)
        rows.append([surf[0], ccfg["tilt"], ccfg["pitch"], float(W.B) if top is None else top[0]])
    return {"dive": dive, "part": part, "tagged_frames": None, "rows": rows, "no_sonar_surface": no_surface}


def frozen_link_check(rows, link):
    """The frozen link (D12) on these rows: its residual and the correlation at its own visibility; and how much of
    the variance of log altitude the camera's top band explains (visible rows)."""
    rows = np.array(rows, float).reshape(-1, 4)
    if len(rows) < 20:
        return None
    g = np.array([W.geometric_band(h, tilt, pitch, link["visibility_m"]) for h, tilt, pitch, _ in rows])
    vis = g < W.B
    c = rows[:, 3]
    pred = np.where(vis, np.clip(link["a0"] + link["a1"] * g, 0, W.B), float(W.B))
    out = {"rows": int(len(rows)), "visible_rows": int(vis.sum()),
           "rmse_bands": float(np.sqrt(np.mean((pred - c) ** 2))),
           "camera_band_none_share": float(np.mean(c >= W.B))}
    if vis.sum() >= 10 and np.ptp(g[vis]) > 0 and np.ptp(c[vis]) > 0:
        out["corr_visible"] = float(np.corrcoef(g[vis], c[vis])[0, 1])
        shows = vis & (c < W.B)
        if shows.sum() >= 10 and np.ptp(c[shows]) > 0:
            r = float(np.corrcoef(c[shows], np.log(rows[shows, 0]))[0, 1])
            out["log_altitude_variance_explained_by_band"] = r * r
            out["rows_with_band_and_surface"] = int(shows.sum())
    return out


def link_job(tag):
    """B3 on both development parts (tagged and untagged pairs)."""
    start = time.time()
    link = json.loads((fit.MODELS / "link_v1.json").read_text())["link"]
    out = {"frozen_link": link, "parts": {}, "cpu_flags": cpu_flags()}
    for dive, part in TARGETS:
        for tagged in (True, False):
            rows = link_rows_dev(dive, part, tagged)
            entry = {"refit": tune.fit_link(rows["rows"]), "frozen": frozen_link_check(rows["rows"], link),
                     "no_sonar_surface": rows["no_sonar_surface"], "tagged_frames": rows.get("tagged_frames")}
            entry["refit"].pop("observed_band_counts", None)
            out["parts"][f"{dive}|{part}|{'tagged' if tagged else 'untagged'}"] = entry
    folder = OUT / tag
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "b3_link.json").write_text(json.dumps(out))
    out["seconds"] = time.time() - start
    return _rounded(out)


# ----------------------------------------------------------------------------- B2: information in the data

B2_TRAIN = [("2024-07-09_15-22-33", "all"), ("2024-07-09_15-37-26", "all"), ("2024-07-09_15-51-01", "all"),
            ("2024-07-09_17-01-17", "all"), ("2024-07-09_17-34-05", "all"), (ev.D1_DIVE, "fit")]   # measured sync
B2_ROBUST = [("2024-07-09_15-09-42", "all"), ("2024-07-10_13-33-22", "all"), ("2024-07-10_10-52-25", "all")]  # assumed
HISTORY_S = 2.0
HALF_LIFE_S = W.DEFAULTS["halflife_s"]
RANGE_STRATA_M = (0.5, 1.5, 3.0, 6.0, 15.0)
VISIBILITY_M = 3.0                                  # the link's fitted visibility (D12): the overlap strata
RANGE_CENTRES_M = np.exp(W.LOG_CENTRES)
STRATUM_OF_BIN = np.searchsorted(RANGE_STRATA_M[1:-1], RANGE_CENTRES_M, side="right")    # 0..3
MIRROR = np.array([int(W.sector_of(-th)) for th in W.THETA])                            # -1 outside the grid
LGB_PARAMS = {"objective": "binary", "learning_rate": 0.1, "num_leaves": 63, "min_data_in_leaf": 1000,
              "lambda_l2": 1.0, "feature_fraction": 1.0, "bagging_fraction": 1.0, "bagging_freq": 0, "max_bin": 255,
              "deterministic": True, "force_col_wise": True, "num_threads": 4, "verbose": -1}
LGB_ROUNDS = 200
TRAIN_PROBE_STEP, TRAIN_TARGET_STEP = 2, 3          # D16 correction: every second probe, every third observation
PREDICT_THREADS = 2

# model name -> (feature blocks); "S" own history, "X1"/"X2" the other sensor (e1 events / e2 continuous)
SONAR_MODELS = {"S": ("S",), "SX_e1": ("S", "X1"), "SX_e2": ("S", "X2"), "X_e1": ("C", "X1"), "X_e2": ("C", "X2"),
                "SX_e2_mirror": ("S", "X2m"), "SX_e2_pooled": ("S", "X2p")}
CAMERA_MODELS = {"S": ("S",), "SX": ("S", "X"), "X": ("C", "X")}


def _rot(arr, shift_deg):
    return W.shift_sectors(np.asarray(arr, float), shift_deg)


def _neigh(m):
    """3 x 3 neighbourhood sums (zero padding) of a 2-D map."""
    p = np.pad(m, 1)
    return sum(p[1 + di:1 + di + m.shape[0], 1 + dj:1 + dj + m.shape[1]] for di in (-1, 0, 1) for dj in (-1, 0, 1))


def history(dv, tp, sensor):
    """The target sensor's own history up to the probe, aligned to the probe's heading: a decayed event rate per cell
    (the engine's half-life), its evidence weight, the last observation's events, their 3 x 3 sums, and the last
    observation's continuous values (sonar intensity over its p10; camera Weber contrast) and background."""
    h_tp = dv.heading_at(tp)
    if sensor == "sonar":
        t = dv.pings["t"]
        idx = np.flatnonzero((t >= tp - HISTORY_S) & (t <= tp) & dv.keep_ping)
        shape = (W.S, W.R)
    else:
        t = dv.frame_t
        idx = np.flatnonzero((t >= tp - HISTORY_S) & (t <= tp))
        shape = (W.S, W.B)
    num, den = np.zeros(shape), np.zeros(shape)
    last = None
    for i in idx:
        w = 0.5 ** ((tp - t[i]) / HALF_LIFE_S)
        rot = -(h_tp - dv.heading_at(t[i]))
        if sensor == "sonar":
            e, o = dv.sonar_events[i] & dv.sonar_observed[i], dv.sonar_observed[i]
        else:
            e, o = dv.camera_events[i], np.ones(shape, bool)
        num += w * _rot(e, rot)
        den += w * _rot(o, rot)
        last = (i, rot, e)
    out = {"rate": np.where(den > 0, num / np.maximum(den, 1e-9), np.nan), "den": den}
    if last is None:
        nan = np.full(shape, np.nan)
        out.update({"last": nan, "neigh": nan, "cont": nan, "bg": (np.nan, np.nan)})
        return out
    i, rot, e = last
    out["last"] = _rot(e, rot)
    out["neigh"] = _neigh(out["last"])
    if sensor == "sonar":
        p10 = float(dv.pings["p10"][i])
        out["cont"] = _rot(dv.pings["cells"][i] / max(p10, 1e-6), rot)
        out["bg"] = (p10, float(dv.pings["p50"][i]))
    else:
        out["cont"] = _rot(dv.frames["weber"][i].astype(float), rot)
        out["bg"] = (float(dv.frames["lum_mean"][i]), float(dv.frames["lum_std"][i]))
    return out


def camera_window(dv, src, offset, tp, t_target):
    """The camera stream delivered during the withholding, (tp, t_target] on the target's clock: frames of `src`
    (the target itself, or a partner with its time offset), each rotated by the target's heading change to
    t_target. Returns per-sector maps (S x B) of the mean event rate and mean Weber contrast, the mean frame
    luminance and spread, the last tilt and the frame count."""
    ft = src.frame_t + offset
    idx = np.flatnonzero((ft > tp) & (ft <= t_target))
    if not len(idx):
        return None
    h_t = dv.heading_at(t_target)
    ev_sum, wb_sum = np.zeros((W.S, W.B)), np.zeros((W.S, W.B))
    for j in idx:
        rot = -(h_t - dv.heading_at(ft[j]))
        ev_sum += _rot(src.camera_events[j], rot)
        wb_sum += _rot(src.frames["weber"][j].astype(float), rot)
    n = len(idx)
    return {"e1": ev_sum / n, "e2": wb_sum / n, "lum": float(np.mean(src.frames["lum_mean"][idx])),
            "lum_std": float(np.mean(src.frames["lum_std"][idx])), "tilt": float(src.frames["tilt_deg"][idx[-1]]),
            "n": n}


def sonar_window(dv, src, offset, tp, t_target):
    """The sonar stream delivered during the withholding (the sonar->camera direction): per sector, mean event counts
    and mean intensity over p10 in four range strata, the mean first-return log range, the latest surface altitude,
    the ping count and mean gain."""
    pt = src.pings["t"] + offset
    idx = np.flatnonzero((pt > tp) & (pt <= t_target) & src.keep_ping)
    if not len(idx):
        return None
    h_t = dv.heading_at(t_target)
    counts, inten = np.zeros((W.S, 4)), np.zeros((W.S, 4))
    first, first_n = np.zeros(W.S), np.zeros(W.S)
    altitude = np.nan
    for i in idx:
        rot = -(h_t - dv.heading_at(pt[i]))
        e, o, cfg = src.sonar_obs(i)
        eo = _rot(e & o, rot)
        cells = _rot(src.pings["cells"][i] / max(float(src.pings["p10"][i]), 1e-6), rot)
        for k in range(4):
            sel = STRATUM_OF_BIN == k
            counts[:, k] += eo[:, sel].sum(1)
            inten[:, k] += cells[:, sel].mean(1)
        has = eo[:, 1:].max(1) > .5
        fb = np.argmax(eo[:, 1:] > .5, 1) + 1
        first[has] += W.LOG_CENTRES[fb[has]]
        first_n[has] += 1
        surf = W.sonar_surface(e & o, cfg)
        if surf is not None:
            altitude = float(surf[0])
    n = len(idx)
    return {"counts": counts / n, "inten": inten / n,
            "first": np.where(first_n > 0, first / np.maximum(first_n, 1), np.nan), "altitude": altitude, "n": n,
            "gain": float(np.mean(src.pings["gain"][idx]))}


def _sector_block(m, s):
    """Columns from a per-sector map (S x C) at sectors s, s - 1 and s + 1 (NaN outside the grid)."""
    out = []
    for ds in (0, -1, 1):
        ss = s + ds
        ok = (ss >= 0) & (ss < W.S)
        block = np.full((len(s), m.shape[1]), np.nan)
        block[ok] = m[ss[ok]]
        out.append(block)
    return np.concatenate(out, 1)


def sonar_rows(dv, hist, tp, i, held_pitch):
    """S block rows for one withheld sonar ping: its observed cells, labels, cells' sectors and range strata."""
    e, o, cfg = dv.sonar_obs(i)
    t = float(dv.pings["t"][i])
    rot = -(dv.heading_at(t) - dv.heading_at(tp))
    s_idx, k_idx = np.nonzero(o)
    cols = [_rot(hist[name], rot)[s_idx, k_idx] for name in ("rate", "den", "last", "neigh", "cont")]
    n = len(s_idx)
    background = [np.full(n, hist["bg"][0]), np.full(n, hist["bg"][1])]        # the last ping before the probe
    const = [k_idx.astype(float), W.THETA[s_idx], np.full(n, cfg["mode"]), np.full(n, cfg["gain"]),
             np.full(n, cfg["last_bin"]), np.full(n, held_pitch), np.full(n, t - tp),
             np.full(n, abs(dv.heading_at(t) - dv.heading_at(tp)))]
    S = np.stack(cols + background + const, 1).astype(np.float32)
    C = np.stack(const, 1).astype(np.float32)        # recorded settings and position only (the X-only models)
    return S, C, e[s_idx, k_idx].astype(np.float32), s_idx, k_idx, t


def camera_x_blocks(win, s_idx):
    """X blocks for sonar targets from a camera window: X1 (e1 events), X2 (e2 Weber + luminance), X2m (mirrored
    sectors), X2p (bands pooled)."""
    n = len(s_idx)
    if win is None:
        nan = lambda c: np.full((n, c), np.nan, np.float32)
        return {"X1": nan(3 * W.B + 2), "X2": nan(3 * W.B + 4), "X2m": nan(3 * W.B + 4), "X2p": nan(3 + 4)}
    extra = np.array([win["n"], win["tilt"]], float)
    lum = np.array([win["lum"], win["lum_std"]], float)
    x1 = np.concatenate([_sector_block(win["e1"], s_idx), np.tile(extra, (n, 1))], 1)
    x2 = np.concatenate([_sector_block(win["e2"], s_idx), np.tile(np.r_[lum, extra], (n, 1))], 1)
    m_idx = MIRROR[s_idx]
    mirrored = np.where((m_idx >= 0)[:, None], 0, np.nan)
    x2m = np.concatenate([_sector_block(win["e2"], np.where(m_idx >= 0, m_idx, 0)) + mirrored,
                          np.tile(np.r_[lum, extra], (n, 1))], 1)
    pooled = win["e2"].mean(1, keepdims=True)
    x2p = np.concatenate([_sector_block(pooled, s_idx), np.tile(np.r_[lum, extra], (n, 1))], 1)
    return {k: v.astype(np.float32) for k, v in (("X1", x1), ("X2", x2), ("X2m", x2m), ("X2p", x2p))}


def camera_rows(dv, hist, tp, j, held_pitch):
    """S block rows for one withheld camera frame (every cell is observed)."""
    e, cfg = dv.camera_obs(j)
    t = float(dv.frame_t[j])
    rot = -(dv.heading_at(t) - dv.heading_at(tp))
    s_idx, b_idx = np.nonzero(np.ones((W.S, W.B), bool))
    cols = [_rot(hist[name], rot)[s_idx, b_idx] for name in ("rate", "den", "last", "neigh", "cont")]
    n = len(s_idx)
    background = [np.full(n, hist["bg"][0]), np.full(n, hist["bg"][1])]        # the last frame before the probe
    const = [b_idx.astype(float), W.THETA[s_idx], np.full(n, cfg["tilt"]), np.full(n, held_pitch),
             np.full(n, t - tp), np.full(n, abs(dv.heading_at(t) - dv.heading_at(tp)))]
    S = np.stack(cols + background + const, 1).astype(np.float32)
    C = np.stack(const, 1).astype(np.float32)
    return S, C, e[s_idx, b_idx].astype(np.float32), s_idx, b_idx, t


def sonar_x_block(win, s_idx):
    n = len(s_idx)
    if win is None:
        return np.full((n, 3 * 8 + 4), np.nan, np.float32)
    per_sector = np.concatenate([win["counts"], win["inten"]], 1)             # S x 8
    x = np.concatenate([_sector_block(per_sector, s_idx), win["first"][s_idx, None],
                        np.tile([win["altitude"], win["n"], win["gain"]], (n, 1))], 1)
    return x.astype(np.float32)


def probe_rows(dv, tp, direction, partner=None, train=False):
    """All rows of one probe: per withheld target observation in (tp, tp + 2], the S and C blocks, labels and the X
    blocks from the true stream (and from the partner's when given). Training keeps every third observation."""
    deliver, scored = DIRECTIONS[direction]
    held = dv.pitch_at(tp)
    hist = history(dv, tp, scored)
    if scored == "sonar":
        t = dv.pings["t"]
        idx = np.flatnonzero((t > tp) & (t <= tp + ev.PROBE_HORIZON_S) & dv.keep_ping)
    else:
        t = dv.frame_t
        idx = np.flatnonzero((t > tp) & (t <= tp + ev.PROBE_HORIZON_S))
    if train:
        idx = idx[::TRAIN_TARGET_STEP]
    out = []
    for i in idx:
        if scored == "sonar":
            S, C, y, s_idx, k_idx, tt = sonar_rows(dv, hist, tp, i, held)
            row = {"S": S, "C": C, "y": y, "stratum": np.where(RANGE_CENTRES_M[k_idx] <= VISIBILITY_M, 0, 1),
                   "true": camera_x_blocks(camera_window(dv, dv, 0.0, tp, tt), s_idx)}
            if partner is not None:
                row["mismatched"] = camera_x_blocks(camera_window(dv, partner[0], partner[1], tp, tt), s_idx)
        else:
            S, C, y, s_idx, b_idx, tt = camera_rows(dv, hist, tp, i, held)
            row = {"S": S, "C": C, "y": y, "stratum": np.zeros(len(y), int),
                   "true": {"X": sonar_x_block(sonar_window(dv, dv, 0.0, tp, tt), s_idx)}}
            if partner is not None:
                row["mismatched"] = {"X": sonar_x_block(sonar_window(dv, partner[0], partner[1], tp, tt), s_idx)}
        out.append(row)
    return out


def design(row, blocks, arm="true"):
    """The feature matrix of one model (its blocks) for one target observation's rows and one arm."""
    parts = []
    for b in blocks:
        parts.append(row[b] if b in ("S", "C") else row[arm][b])
    return np.concatenate(parts, 1)


def models_for(direction):
    return SONAR_MODELS if direction == "camera_to_sonar" else CAMERA_MODELS


def training_blocks(parts, direction, shift=0.0, names=None):
    """Training rows from the given (dive, part)s: every second probe, every third withheld observation, true streams
    only. Returns the label vector and each feature block once ({block: matrix}); models slice their blocks from these
    (one copy of the rows in memory, not one per model)."""
    names = names or list(models_for(direction))
    needed = sorted({b for m in names for b in models_for(direction)[m]})
    xs, ys = {b: [] for b in needed}, []
    for dive, part in parts:
        dv = run.load_part(dive, part, camera_shift_s=shift)
        for tp in run.probe_times(dv)[::TRAIN_PROBE_STEP]:
            for row in probe_rows(dv, float(tp), direction, train=True):
                ys.append(row["y"])
                for b in needed:
                    xs[b].append(row[b] if b in ("S", "C") else row["true"][b])
        del dv
    y = np.concatenate(ys) if ys else np.zeros(0, np.float32)
    blocks = {}
    for b in needed:
        blocks[b] = np.concatenate(xs[b]) if xs[b] else np.zeros((0, 1), np.float32)
        xs[b] = None
    return y, blocks


def train_models(y, blocks, direction, names, folder):
    """Deterministic LightGBM boosters, saved as text; returns their training rows, event rate and feature count."""
    import lightgbm as lgb
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for name in names:
        X = np.concatenate([blocks[b] for b in models_for(direction)[name]], 1)
        booster = lgb.train(LGB_PARAMS, lgb.Dataset(X, label=y, free_raw_data=True), num_boost_round=LGB_ROUNDS)
        booster.save_model(str(folder / f"{name}.txt"))
        out[name] = {"rows": int(len(y)), "event_rate": float(np.mean(y)) if len(y) else None,
                     "features": int(X.shape[1])}
        del X, booster
    return out


def setting_name(direction, shift, robust=False):
    return f"{direction}_{shift:+g}" + ("_robust" if robust else "")


def b2_train_job(direction, shift, tag, robust=False, names=None):
    """Train one setting's models on the training dives (plus the assumed-sync dives in the robustness row)."""
    import lightgbm as lgb
    start = time.time()
    parts = B2_TRAIN + (B2_ROBUST if robust else [])
    names = names or list(models_for(direction))
    y, blocks = training_blocks(parts, direction, shift, names)
    setting = setting_name(direction, shift, robust)
    info = train_models(y, blocks, direction, names, OUT / tag / "b2" / "models" / setting)
    return {"setting": setting, "direction": direction, "shift": shift, "robust": robust, "models": info,
            "lightgbm": lgb.__version__, "cpu_flags": cpu_flags(), "seconds": time.time() - start}


def b2_eval_job(direction, shift, tag, dive, part, robust=False):
    """Score one development part with a setting's models, true and mismatched streams, every withheld observation
    in (0, 2] s; per-clip sums of log2 scores by model, arm and range stratum go to the Volume."""
    import lightgbm as lgb
    start = time.time()
    setting = setting_name(direction, shift, robust)
    folder = OUT / tag / "b2" / "models" / setting
    boosters = {p.stem: lgb.Booster(model_file=str(p)) for p in sorted(folder.glob("*.txt"))}
    blocks = models_for(direction)
    pool = [run.load_part(d, p) for d, p in TARGETS]
    mapping, _ = run.select_partners(pool, pool)
    target = run.load_part(dive, part, camera_shift_s=shift) if shift else \
        next(x for x in pool if (x.name, x.part) == (dive, part))
    partners = mapping[dive]
    table, probes = {}, 0
    for t0, t1 in [r for r in ev.runs(target.pings, target.frames) if r[1] - r[0] >= ev.BURN_IN_S + ev.CLIP_S]:
        clips = ev.clip_windows(t0, t1)
        for a, b in clips:
            for k in range(int(round(ev.CLIP_S / ev.PROBE_EVERY_S))):
                tp = a + k * ev.PROBE_EVERY_S
                part_key = partners.get(("mismatched", round(tp, 2)))
                partner = (pool[part_key[0]], part_key[1]) if part_key else None
                rows = probe_rows(target, tp, direction, partner)
                if not rows:
                    continue
                probes += 1
                clip = f"{a:.2f}"
                y = np.concatenate([r["y"] for r in rows])
                stratum = np.concatenate([r["stratum"] for r in rows])
                for name, booster in boosters.items():
                    arms = ["true"] + (["mismatched"] if partner is not None and blocks[name] != ("S",) else [])
                    for arm in arms:
                        X = np.concatenate([design(r, blocks[name], arm) for r in rows])
                        p = np.clip(booster.predict(X, num_threads=PREDICT_THREADS), 1e-6, 1 - 1e-6)
                        ll = np.where(y > .5, np.log2(p), np.log2(1 - p))
                        for st, sel in (("all", slice(None)), ("near", stratum == 0), ("far", stratum == 1)):
                            vals = ll[sel]
                            if len(vals):
                                _add(table, (clip, name, arm, st), float(vals.sum()), int(len(vals)))
    out = {"setting": setting, "dive": dive, "part": part, "probes": probes, "cpu_flags": cpu_flags(),
           "lightgbm": lgb.__version__, "table": [[[dive, part] + list(k), v] for k, v in table.items()]}
    folder = OUT / tag / "b2" / "eval"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{setting}_{dive}_{part}.json"
    (folder / name).write_text(json.dumps(out))
    return {"file": name, "setting": setting, "dive": dive, "part": part, "probes": probes,
            "cpu_flags": out["cpu_flags"], "seconds": time.time() - start}


def b2_sums(results):
    sums = {}
    for res in results:
        setting = res["setting"]
        for key, (value, n) in res["table"]:
            dive, part, clip, model, arm, stratum = key
            entry = sums.setdefault((dive, clip), {}).setdefault((setting, model, arm, stratum), [0.0, 0])
            entry[0] += value
            entry[1] += n
    return sums


SYNC_SHIFTS_S = (-1.0, -0.5, -0.25, 0.25, 0.5, 1.0)       # the protocol's offset-shift points other than 0


def b2_summary(results):
    """Contrasts in bits per cell (clip bootstrap stratified by dive): for every model with the other sensor's stream,
    true minus mismatched, and (models with the own history) the nested gain over the own-history model S of the
    unshifted setting; the camera->sonar sync curve over the protocol's shifts; S's level for reference."""
    sums = b2_sums(results)
    dives = sorted({d for d, _ in sums})
    settings = sorted({r["setting"] for r in results})

    def con(a, b):
        return run.contrast(sums, a, b, np.random.default_rng(s10.BOOTSTRAP_SEED_10), dives=dives)

    out = {"clips": len(sums), "dives": dives, "settings": settings,
           "probes": {s_: int(sum(r["probes"] for r in results if r["setting"] == s_)) for s_ in settings},
           "cpu_flags": sorted({",".join(r["cpu_flags"] or []) for r in results}),
           "lightgbm": sorted({r.get("lightgbm") for r in results}), "contrasts": {}, "levels": {}, "sync_curve": {}}
    for setting in settings:
        direction = "camera_to_sonar" if setting.startswith("camera_to_sonar") else "sonar_to_camera"
        reference = setting if setting.endswith("_robust") else setting_name(direction, 0.0)
        names = sorted({k[1] for cell in sums.values() for k in cell if k[0] == setting})
        strata = ("all", "near", "far") if direction == "camera_to_sonar" else ("all",)
        for st in strata:
            if "S" in names:
                out["levels"][f"{setting}|S|{st}"] = _level(sums, (setting, "S", "true", st))
            for name in names:
                if name == "S":
                    continue
                c = out["contrasts"]
                c[f"{setting}|{name}|true_minus_mismatched|{st}"] = con((setting, name, "true", st),
                                                                        (setting, name, "mismatched", st))
                if name.startswith("S"):
                    c[f"{setting}|{name}|nested_gain|{st}"] = con((setting, name, "true", st),
                                                                  (reference, "S", "true", st))
    for name in ("SX_e1", "SX_e2"):
        curve = []
        for shift in sorted(SYNC_SHIFTS_S + (0.0,)):
            key = f"{setting_name('camera_to_sonar', shift)}|{name}|true_minus_mismatched|all"
            gain = f"{setting_name('camera_to_sonar', shift)}|{name}|nested_gain|all"
            if key in out["contrasts"]:
                curve.append({"shift_s": shift, "true_minus_mismatched": out["contrasts"][key],
                              "nested_gain": out["contrasts"].get(gain)})
        out["sync_curve"][name] = curve
    return _rounded(out)


def _level(sums, key):
    total = [0.0, 0]
    for cell in sums.values():
        if key in cell:
            total[0] += cell[key][0]
            total[1] += cell[key][1]
    return total[0] / total[1] if total[1] else None


# ----------------------------------------------------------------------------- consistency checks (post hoc)

def checks(b1_results, b2_results, pool, mapping):
    """Two checks on the diagnostic itself, after B2: (1) B1 and B2 score the same withheld cells (each clip's cell
    count for the true stream, both directions, unshifted); (2) where each development part's mismatched partners
    come from (the same dive or the other one)."""
    b1, b2 = b1_sums(b1_results), b2_sums(b2_results)
    counts = {}
    for direction in DIRECTIONS:
        setting = setting_name(direction, 0.0)
        per_dive = {}
        for key in sorted(set(b1) | set(b2)):
            n1 = b1.get(key, {}).get((direction, "true", "score", "all"), [0.0, 0])[1]
            n2 = b2.get(key, {}).get((setting, "S", "true", "all"), [0.0, 0])[1]
            d = per_dive.setdefault(key[0], {"clips": 0, "b1_cells": 0, "b2_cells": 0, "clips_differing": 0})
            d["clips"] += 1
            d["b1_cells"] += int(n1)
            d["b2_cells"] += int(n2)
            d["clips_differing"] += int(n1 != n2)
        counts[direction] = per_dive
    origin = {}
    for name, m in mapping.items():
        mism = [pool[k].name for (which, _), (k, _) in m.items() if which == "mismatched"]
        origin[name] = {"mismatched_partners": len(mism),
                        "same_dive_share": round(float(np.mean([x == name for x in mism])), 4) if mism else None}
    return {"cell_counts": counts, "partner_origin": origin}


LEVEL_MODELS = {"camera_to_sonar": ("S", "SX_e1", "SX_e2"), "sonar_to_camera": ("S", "SX")}


def levels(b1_results, b2_results):
    """Post hoc, added after B1 and B2 were read (D16 addendum): absolute scores on the same withheld cells, both
    directions, unshifted. The engine's baseline copy (nothing from the other sensor during the withholding) and its
    true-stream copy, next to B2's own-history model S and its S+X models given the true stream. Two differences: the
    engine's baseline minus S (the single-sensor gap), and the engine's true copy minus S+X with the engine's own
    camera encoder (e1; for the camera target, SX). Bits per cell; clip bootstrap stratified by dive."""
    b1, b2 = b1_sums(b1_results), b2_sums(b2_results)
    out = {}
    for direction in DIRECTIONS:
        setting = setting_name(direction, 0.0)
        merged = {}
        for key in sorted(set(b1) & set(b2)):
            cell = {}
            for variant in ("none", "true"):
                v = b1[key].get((direction, variant, "score", "all"))
                if v and v[1]:
                    cell[("engine", variant)] = v
            for model in LEVEL_MODELS[direction]:
                v = b2[key].get((setting, model, "true", "all"))
                if v and v[1]:
                    cell[("probe", model)] = v
            if cell:
                cell[("zero",)] = [0.0, max(x[1] for x in cell.values())]     # a zero reference: plain levels
                merged[key] = cell
        dives = sorted({d for d, _ in merged})

        def con(a, b):
            return run.contrast(merged, a, b, np.random.default_rng(s10.BOOTSTRAP_SEED_10), dives=dives)
        lead = LEVEL_MODELS[direction][1]
        res = {"levels": {f"engine_{v}": con(("engine", v), ("zero",)) for v in ("none", "true")}}
        res["levels"].update({f"probe_{m}": con(("probe", m), ("zero",)) for m in LEVEL_MODELS[direction]})
        res["engine_none_minus_probe_S"] = con(("engine", "none"), ("probe", "S"))
        res[f"engine_true_minus_probe_{lead}"] = con(("engine", "true"), ("probe", lead))
        out[direction] = res
    return _rounded(out)
