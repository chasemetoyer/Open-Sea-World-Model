"""Stage 10 development on fitting data only (DECISIONS.md D12): the camera-event validity gate, the cross-modal link
fit, motion-stratum sanity values, an engine profile and the structure-prior sweep. Runs on Modal.

Fitting data: the training dives and the D1 fitting part. The validation dive and the D1 held-out part are never read
here except for the motion covariates (no outcome is computed on them).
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
FIT_PARTS = [(d, "all") for d in D.TRAINING] + [(ev.D1_DIVE, "fit")]
DEV_PARTS = [("2024-07-09_16-27-15", "all"), (ev.D1_DIVE, "heldout")]
ASSUMED_SYNC_FIT = ("2024-07-09_15-09-42", "2024-07-10_13-33-22", "2024-07-10_10-52-25")
VISIBILITIES = (2.0, 3.0, 4.0, 6.0, 8.0, 12.0)
GATE_RESAMPLES = 2000
SEABED_BLOCK_S = 10.0
PAIR_TOLERANCE_S = 0.1


# ----------------------------------------------------------------------------- 1. the camera-event validity gate

def _cluster_bootstrap(values_by_cluster, statistic, rng, resamples=GATE_RESAMPLES):
    keys = sorted(values_by_cluster)
    point = statistic([values_by_cluster[k] for k in keys])
    draws = []
    for _ in range(resamples):
        pick = rng.integers(0, len(keys), len(keys))
        draws.append(statistic([values_by_cluster[keys[i]] for i in pick]))
    lo, hi = np.nanquantile(draws, [.025, .975])
    return {"difference": float(point), "ci95": [float(lo), float(hi)], "clusters": len(keys),
            "passes": bool(point > 0 and lo > 0)}


def box_cells(box):
    """Camera cells (sector, band) a fish box covers: its pixel columns through the released lens model, its rows."""
    x0, x1 = float(box["x"]), float(box["x"] + box["w"])
    theta = D.camera_x_to_bearing(np.linspace(x0, x1, 16))
    sectors = sorted({int(s) for s in W.sector_of(theta) if s >= 0})
    rows = D.IMAGE_SIZE[1]
    b0 = int(np.clip(np.floor(float(box["y"]) * B / rows), 0, B - 1))
    b1 = int(np.clip(np.floor((float(box["y"] + box["h"]) - 1e-6) * B / rows), 0, B - 1))
    return sectors, list(range(b0, b1 + 1))


def gate(dive=ev.D1_DIVE, part="fit"):
    pings, frames = fit.part_arrays(dive, part)
    fish = ev.load(dive)[2]
    events = D.camera_events(frames["weber"].astype(float))
    rng = np.random.default_rng(s10.PILOT_SEED_10)
    # seabed: lower-band event rate per frame, tagged vs untagged, clustered by 10-s blocks
    lower = events[:, :, B // 2:].mean((1, 2))
    tag = frames["seabed_in_camera"].astype(bool)
    t = frames["t_sonar_clock"]
    block = np.floor((t - t.min()) / SEABED_BLOCK_S).astype(int)
    by_block = {int(k): (lower[block == k], tag[block == k]) for k in np.unique(block)}

    def seabed_stat(items):
        v = np.concatenate([a for a, _ in items])
        g = np.concatenate([b for _, b in items])
        if not g.any() or g.all():
            return np.nan
        return float(v[g].mean() - v[~g].mean())

    seabed = _cluster_bootstrap(by_block, seabed_stat, rng)
    seabed.update({"tagged_frames": int(tag.sum()), "untagged_frames": int((~tag).sum()),
                   "rate_tagged": float(lower[tag].mean()) if tag.any() else None,
                   "rate_untagged": float(lower[~tag].mean()) if (~tag).any() else None})
    # fish: box cells vs the same bands in uncovered sectors of the same frame, clustered by track
    index = {str(f): j for j, f in enumerate(frames["frame_id"])}
    by_track, boxes, skipped = {}, 0, 0
    for frame_id, items in fish.items():
        j = index.get(str(frame_id))
        if j is None:
            continue
        covered = np.zeros((S, B), bool)
        cells = []
        for box in items:
            sectors, bands = box_cells(box)
            if not sectors:
                skipped += 1
                continue
            cells.append((box, sectors, bands))
            covered[np.ix_(sectors, bands)] = True
        for box, sectors, bands in cells:
            inside = events[j][np.ix_(sectors, bands)].mean()
            control_mask = np.zeros((S, B), bool)
            control_mask[:, bands] = True
            control_mask &= ~covered
            if not control_mask.any():
                continue
            control = events[j][control_mask].mean()
            by_track.setdefault(str(box.get("track_id")), []).append(float(inside - control))
            boxes += 1
    fish_out = _cluster_bootstrap({k: np.array(v) for k, v in by_track.items()},
                                  lambda items: float(np.mean(np.concatenate(items))), rng) if by_track else \
        {"difference": None, "passes": False, "clusters": 0}
    fish_out.update({"boxes": boxes, "boxes_outside_sectors": skipped})
    return {"dive": dive, "part": part, "seabed": seabed, "fish": fish_out,
            "passes": bool(seabed["passes"] and fish_out["passes"])}


# ----------------------------------------------------------------------------- 2. the cross-modal link

def link_rows(dive, part):
    """Frame-ping pairs where both automated tags mark seabed: the sonar's surface altitude (engine rule) and the
    camera's top texture band (engine rule; B when the camera shows none). Each kept ping is used once."""
    pings, frames = fit.part_arrays(dive, part)
    dv = ev.Dive(dive, arrays=(pings, frames, {}))
    both = frames["seabed_in_camera"].astype(bool) & frames["seabed_in_sonar"].astype(bool)
    kept = np.flatnonzero(dv.keep_ping)
    tp = pings["t"][kept]
    used, rows, no_surface = set(), [], 0
    for j in np.flatnonzero(both):
        k = int(np.clip(np.searchsorted(tp, dv.frame_t[j]), 1, len(tp) - 1))
        k = k if abs(tp[k] - dv.frame_t[j]) < abs(tp[k - 1] - dv.frame_t[j]) else k - 1
        if abs(tp[k] - dv.frame_t[j]) > PAIR_TOLERANCE_S or kept[k] in used:
            continue
        used.add(kept[k])
        e, o, cfg = dv.sonar_obs(kept[k])
        surf = W.sonar_surface(e & o, cfg)
        if surf is None:
            no_surface += 1
            continue
        ec, ccfg = dv.camera_obs(j)
        top = W.camera_surface_top(ec)
        rows.append([surf[0], ccfg["tilt"], ccfg["pitch"], float(B) if top is None else top[0]])
    return {"dive": dive, "part": part, "tagged_frames": int(both.sum()), "rows": rows, "no_sonar_surface": no_surface}


def fit_link(rows, visibilities=VISIBILITIES):
    rows = np.array(rows, float).reshape(-1, 4)
    out = {"rows": int(len(rows)), "by_visibility": []}
    if len(rows) < 20:
        out["fitted"] = None
        return out
    c = rows[:, 3]
    best = None
    for v in visibilities:
        g = np.array([W.geometric_band(h, tilt, pitch, v) for h, tilt, pitch, _ in rows])
        vis = g < B
        if vis.sum() < 10:
            out["by_visibility"].append({"visibility_m": v, "visible_rows": int(vis.sum())})
            continue
        a1, a0 = np.polyfit(g[vis], c[vis], 1)
        pred = np.where(vis, np.clip(a0 + a1 * g, 0, B), float(B))
        sse = float(((pred - c) ** 2).sum())
        r = float(np.corrcoef(g[vis], c[vis])[0, 1]) if np.ptp(g[vis]) > 0 and np.ptp(c[vis]) > 0 else float("nan")
        entry = {"visibility_m": v, "visible_rows": int(vis.sum()), "a0": float(a0), "a1": float(a1), "sse": sse,
                 "rmse_visible": float(np.sqrt(np.mean((pred - c)[vis] ** 2))), "corr_visible": r}
        out["by_visibility"].append(entry)
        if best is None or sse < best["sse"]:
            best = entry
    if best is not None:
        out["fitted"] = {"a0": best["a0"], "a1": best["a1"], "sigma": max(best["rmse_visible"], .25),
                         "visibility_m": best["visibility_m"]}
        out["observed_band_counts"] = np.bincount(np.round(c).astype(int), minlength=B + 1).tolist()
    else:
        out["fitted"] = None
    return out


# ----------------------------------------------------------------------------- 3. checks before the sweep

def motion_values(dive, part):
    pings, frames = fit.part_arrays(dive, part)
    dv = ev.Dive(dive, arrays=(pings, frames, {}))
    out = []
    for t0, t1 in ev.runs(pings, frames):
        if t1 - t0 < ev.BURN_IN_S + ev.CLIP_S:
            continue
        for a, b in ev.clip_windows(t0, t1):
            m = ev.clip_motion(dv, a, b)
            if m is not None:
                out.append([m["turn_deg_s"], m["depth_m_s"], m["stratum"]])
    return {"dive": dive, "part": part, "clips": out}


def factories_for(em, flips, params, names):
    make = {"full": lambda: W.Engine(em, params),
            "sonar_only": lambda: W.Engine(em, params, sensors=("sonar",)),
            "camera_only": lambda: W.Engine(em, params, sensors=("camera",)),
            "no_memory": lambda: W.Engine(em, params, memory="none"),
            "no_regeneration": lambda: W.Engine(em, params, regenerate=False),
            "grid": lambda: W.Engine(em, params, structure=False),
            "persistence": lambda: W.Persistence(em, flips),
            "base": lambda: W.BaseRate(em)}
    return {name: make[name] for name in names}


def profile(dive, part, params, seconds=60.0, names=("full", "sonar_only", "camera_only", "grid", "persistence"),
            probes=("forecast", "deliver_sonar", "deliver_camera")):
    """Seconds of compute per recorded second, per condition (each run alone), on the part's longest run."""
    pings, frames = fit.part_arrays(dive, part)
    dv = ev.Dive(dive, arrays=(pings, frames, {}))
    em_model = json.loads((fit.MODELS / "emissions_v2.json").read_text())
    em = W.Emissions(em_model)
    run = max(ev.runs(pings, frames), key=lambda r: r[1] - r[0])
    t0, t1 = run[0], min(run[1], run[0] + ev.BURN_IN_S + seconds)
    out = {"dive": dive, "part": part, "window_s": t1 - t0, "conditions": {}}
    for name in names:
        factories = factories_for(em, em_model["persistence"], params, [name])
        start = time.time()
        res = ev.run_window(dv, t0, t1, factories, {name: list(probes)})
        elapsed = time.time() - start
        sums = {}
        for key, (ll, n, _) in res["table"]:
            _, cond, measure, sensor, horizon = key
            if sensor.startswith("coverage"):
                continue
            entry = sums.setdefault(f"{measure}|{sensor}|{horizon}", [0.0, 0])
            entry[0] += ll
            entry[1] += n
        out["conditions"][name] = {"seconds": elapsed, "per_recorded_second": elapsed / (t1 - t0),
                                   "lineage": res["lineage"].get(name), "created": res["created"].get(name),
                                   "bits_per_cell": {k: round(v[0] / v[1], 4) for k, v in sums.items() if v[1]}}
    return out


def run_tune():
    start = time.time()
    out = {"gate": gate()}
    rows = [link_rows(d, p) for d, p in FIT_PARTS]
    measured = [r for r in rows if r["dive"] not in ASSUMED_SYNC_FIT]
    out["link_rows"] = [{k: (len(v) if k == "rows" else v) for k, v in r.items()} for r in rows]
    out["link"] = fit_link([x for r in measured for x in r["rows"]])
    out["link_with_assumed_sync"] = fit_link([x for r in rows for x in r["rows"]])
    out["link_by_dive"] = {r["dive"]: fit_link(r["rows"]) for r in measured if len(r["rows"]) >= 20}
    out["motion"] = [motion_values(d, p) for d, p in FIT_PARTS + DEV_PARTS]
    link = out["link"]["fitted"]
    params = {"link": link} if link else {}
    (fit.MODELS / "link_v1.json").write_text(json.dumps({"link": link, "fit": out["link"]}, sort_keys=True))
    out["profile"] = profile(ev.D1_DIVE, "fit", params)
    out["seconds"] = time.time() - start
    return out


# ----------------------------------------------------------------------------- 4. the structure-prior sweep

SWEEP_SETTINGS = [{"q_out_scale": a, "q_in": b} for a in (0.1, 0.5, 1.0) for b in (0.7, 0.9)]
SWEEP_PARTS = [(d, p) for d, p in FIT_PARTS if d not in ASSUMED_SYNC_FIT]       # measured-sync fitting data
CHUNK_S = 250.0
SWEEP_PROBES = ["forecast", "deliver_sonar", "deliver_camera"]


def run_chunks(runs, n_chunks):
    """Deterministic greedy split of a part's scored runs into n_chunks lists of run indices (longest first)."""
    order = sorted(range(len(runs)), key=lambda i: -(runs[i][1] - runs[i][0]))
    loads, out = [0.0] * n_chunks, [[] for _ in range(n_chunks)]
    for i in order:
        k = int(np.argmin(loads))
        out[k].append(i)
        loads[k] += runs[i][1] - runs[i][0]
    return [sorted(c) for c in out]


def sweep_params(setting, link):
    return {"link": link, "q_out_scale": setting["q_out_scale"], "q_out_scale_camera": setting["q_out_scale"],
            "q_in": setting["q_in"], "q_in_camera": setting["q_in"]}


def sweep_job(dive, part, chunk, n_chunks, setting_index):
    """One chunk of one fitting part under one setting (setting_index -1: the structure-free grid). Returns the
    summed log scores by (measure, sensor, horizon) and by motion stratum; nothing per clip leaves the container."""
    import experiments.stage_10_run as run
    start = time.time()
    em_model = json.loads((fit.MODELS / "emissions_v2.json").read_text())
    link = json.loads((fit.MODELS / "link_v1.json").read_text())["link"]
    target = run.load_part(dive, part)
    runs = [r for r in ev.runs(target.pings, target.frames) if r[1] - r[0] >= ev.BURN_IN_S + ev.CLIP_S]
    chosen = run_chunks(runs, n_chunks)[chunk] if runs else []
    name = "grid" if setting_index < 0 else "full"
    params = sweep_params(SWEEP_SETTINGS[max(setting_index, 0)], link)
    res = run.run_part(target, [target], None, em_model, params, [name], {name: SWEEP_PROBES}, runs=chosen)
    sums = {}
    for key, (ll, n, _) in res["tables"]:
        _, _, clip, cond, measure, sensor, horizon = key
        if sensor.startswith("coverage"):
            continue
        meta = res["motion"].get(f"{dive}|{clip}")
        for scope in ("all", meta["stratum"] if meta else "unknown"):
            entry = sums.setdefault(f"{scope}|{measure}|{sensor}|{horizon}", [0.0, 0])
            entry[0] += ll
            entry[1] += n
    coverage = {}
    for key, (value, n, _) in res["tables"]:
        _, _, clip, cond, measure, sensor, horizon = key
        if sensor.startswith("coverage"):
            entry = coverage.setdefault(f"{measure}|{sensor}|{horizon}", [0.0, 0])
            entry[0] += value
            entry[1] += n
    return {"dive": dive, "part": part, "chunk": chunk, "setting": setting_index, "sums": sums, "coverage": coverage,
            "lineage": res["lineage"], "created": res["created"], "recorded_seconds": res["recorded_seconds"],
            "clips": len({k[0][2] for k in res["tables"]}), "seconds": time.time() - start}


SWEEP_OBJECTIVE = [("forecast", "sonar", "h1"), ("forecast", "sonar", "h2"), ("forecast", "camera", "h1"),
                   ("forecast", "camera", "h2"), ("deliver_sonar_first_after_0.5", "camera", "None"),
                   ("deliver_sonar_first_after_1", "camera", "None"), ("deliver_sonar_first_after_2", "camera", "None"),
                   ("deliver_camera_first_after_0.5", "sonar", "None"),
                   ("deliver_camera_first_after_1", "sonar", "None"), ("deliver_camera_first_after_2", "sonar", "None")]
