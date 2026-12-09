"""Stage 10: the evaluation harness on the per-dive cell cache (runs on Modal; never on the Mac).

Data handling fixed here (amendments 1 and 2):
  * one common clock, the sonar's: a frame's time is its camera time minus the dive's released sync offset
    (`sync.csv` via `sync_lag_s`; never tuned here). Checked on every frame: ping_t - t_sonar_clock = sonar_dt_s.
  * each ping enters once, keyed on its real ping ID; byte-identical consecutive ping images are merged (dropped as
    events, counted). Frames that share a ping (sonar_repeat) do not add sonar evidence: sonar evidence comes only
    from pings.npz.
  * ego-rotation comes from the overlay compass for every condition, read on the camera clock: the true heading at
    sonar time s is the overlay heading at s + COMPASS_LAG_S (display delay). The compass stays on this
    sonar-registered timeline when the offset-shift curve shifts the camera stream (DECISIONS.md D13 addendum).
  * vehicle pitch is platform telemetry from the sonar's tilt sensor: at any time it is the reading of the latest ping
    at or before that time (causal; no interpolation toward a later ping). Every probe copy holds it at its value at
    the probe time, in every arm, for delivered observations and for the predictions it is scored on, so a delivered
    stream (true or partner) carries no attitude information from the masked sensor (pre-freeze review, finding 1).
  * runs, not the released camera segments, are the unit the engine runs over: the released segments break at camera
    gaps over 0.5 s, which leaves most of the fish-development dive in pieces of a few seconds. The sonar keeps pinging
    through those gaps, so a run continues through camera gaps of up to RUN_CAMERA_GAP_S (natural camera dropouts,
    reported separately; the compass is interpolated across them) and breaks at longer camera gaps or at ping gaps
    over RUN_PING_GAP_S. Scoring clips are cut from runs.
"""
import json
from pathlib import Path

import numpy as np

from src import realsea_data as D

CACHE = Path("/data/cache")
COMPASS_LAG_S = 0.1          # decided on development dives (registration against compass lags 0-0.6 s)
SYNC_TOLERANCE_S = 2e-3     # the released times are rounded to the millisecond (camera time, lag), so 1-2 ms gaps
BURN_IN_S = 2.0
RUN_CAMERA_GAP_S = 5.0
RUN_PING_GAP_S = 1.0
CLIP_S = 5.0          # D6
GUARD_S = 1.0         # D6

# The pre-freeze split of the fish-development dive (DECISIONS.md, D1): the released sync table has two lag rows for
# this dive, meeting at the video-file boundary. The part before is fitting data; the part after is held-out
# development data; GUARD_D1_S on each side of the boundary belongs to neither.
D1_DIVE = "2024-07-09_17-04-02"
D1_BOUNDARY_CAMERA_UTC = 1720538568.3   # 2024-07-09T15:22:48.3 UTC, camera clock
GUARD_D1_S = 30.0


def load(dive, mode="development", protocol_sha256=None):
    D.check_access([dive], mode, protocol_sha256)
    folder = CACHE / dive
    pings = dict(np.load(folder / "pings.npz", allow_pickle=False))
    frames = dict(np.load(folder / "frames.npz", allow_pickle=False))
    fish = json.loads((folder / "fish.json").read_text())
    return pings, frames, fish


def sync_check(frames, pings):
    """The released pairing convention, on every frame: ping_t - (t_camera - lag) = sonar_dt_s, and the paired ping ID
    exists among the raw pings with that timestamp."""
    gap = frames["ping_t"] - frames["t_sonar_clock"] - frames["sonar_dt_s"]
    index = {int(p): t for p, t in zip(pings["ping_id"], pings["t"])}
    raw_t = np.array([index.get(int(p), np.nan) for p in frames["ping_id"]])
    return {"frames": int(len(gap)), "max_abs_convention_gap_s": float(np.nanmax(np.abs(gap))),
            "convention_holds": bool(np.nanmax(np.abs(gap)) < SYNC_TOLERANCE_S),
            "max_abs_raw_time_gap_s": float(np.nanmax(np.abs(raw_t - frames["ping_t"]))),
            "paired_ping_missing": int(np.isnan(raw_t).sum())}


def heading_series(frames):
    """(times on the sonar clock, unwrapped true heading in degrees) from the overlay compass."""
    t = frames["t_sonar_clock"] - COMPASS_LAG_S
    h = np.degrees(np.unwrap(np.radians(frames["heading_deg"].astype(float))))
    order = np.argsort(t, kind="stable")
    return t[order], h[order]


def segments(frames):
    """Released camera segments: [(segment id, first frame index, last frame index, t0, t1)] on the sonar clock."""
    out = []
    for seg in np.unique(frames["segment"]):
        idx = np.flatnonzero(frames["segment"] == seg)
        out.append((int(seg), int(idx[0]), int(idx[-1]), float(frames["t_sonar_clock"][idx[0]]),
                    float(frames["t_sonar_clock"][idx[-1]])))
    return sorted(out, key=lambda s: s[3])


def runs(pings, frames, camera_gap_s=RUN_CAMERA_GAP_S, ping_gap_s=RUN_PING_GAP_S):
    """Maximal intervals (t0, t1) on the sonar clock with frame gaps <= camera_gap_s and ping gaps <= ping_gap_s."""
    tf = np.sort(frames["t_sonar_clock"])
    tp = pings["t"]
    breaks = np.flatnonzero(np.diff(tf) > camera_gap_s)
    out = []
    for s, e in zip(np.r_[0, breaks + 1], np.r_[breaks, len(tf) - 1]):
        inside = np.flatnonzero((tp >= tf[s]) & (tp <= tf[e]))
        if len(inside) < 2:
            continue
        pb = np.flatnonzero(np.diff(tp[inside]) > ping_gap_s)
        for i, j in zip(np.r_[0, pb + 1], np.r_[pb, len(inside) - 1]):
            if j > i:
                out.append((float(tp[inside[i]]), float(tp[inside[j]])))
    return out


def camera_dropouts(frames, t0, t1, threshold_s=0.5):
    """Natural camera dropouts inside a run: frame gaps over threshold_s (count, total seconds)."""
    tf = np.sort(frames["t_sonar_clock"][(frames["t_sonar_clock"] >= t0) & (frames["t_sonar_clock"] <= t1)])
    gaps = np.diff(tf)
    gaps = gaps[gaps > threshold_s]
    return int(len(gaps)), float(gaps.sum())


def clip_windows(t0, t1, clip_s=CLIP_S, guard_s=GUARD_S, burn_in_s=BURN_IN_S):
    """Scoring clips inside a segment: after the burn-in, consecutive windows of clip_s separated by guard_s."""
    out, start = [], t0 + burn_in_s
    while start + clip_s <= t1 + 1e-9:
        out.append((start, start + clip_s))
        start += clip_s + guard_s
    return out


def d1_part(dive, t_camera):
    """'fit', 'heldout' or 'guard' for frames of the D1 dive (by camera time); 'all' for any other dive."""
    if dive != D1_DIVE:
        return np.full(len(t_camera), "all")
    out = np.where(t_camera < D1_BOUNDARY_CAMERA_UTC, "fit", "heldout").astype(object)
    out[np.abs(t_camera - D1_BOUNDARY_CAMERA_UTC) < GUARD_D1_S] = "guard"
    return out


def check(dive):
    """Sync convention, duplicates, segments and clip counts; for the D1 dive, the same by part."""
    pings, frames, fish = load(dive)
    out = {"dive": dive, "sync": sync_check(frames, pings),
           "duplicate_ping_images": int(pings["duplicate_of_previous"].sum()),
           "pings": int(len(pings["t"])), "frames": int(len(frames["t_camera"]))}
    segs = segments(frames)
    durations = np.array([g[4] - g[3] for g in segs])
    out["released_segments"] = {"count": len(segs),
                                "duration_s_q": np.quantile(durations, [0, .25, .5, .75, 1]).round(2).tolist(),
                                "total_s": float(durations.sum())}
    run_list = runs(pings, frames)
    part_of_time = lambda t: d1_part(dive, np.atleast_1d(t + frames["sync_lag_s"].mean()))   # sonar -> camera clock
    part = d1_part(dive, frames["t_camera"])
    out["parts"] = {}
    for name in sorted(set(part.tolist())):
        sel = part == name
        clips, seconds, drops, drop_s = {"5s": 0, "10s": 0}, 0.0, 0, 0.0
        for t0, t1 in run_list:
            # restrict the run to this part (the D1 guard cuts runs at its edges)
            grid = np.arange(t0, t1, .1)
            inside = part_of_time(grid) == name if dive == D1_DIVE else np.ones(len(grid), bool)
            if not inside.any():
                continue
            edges = np.flatnonzero(np.diff(np.r_[0, inside.astype(int), 0]))
            for a, b in zip(edges[::2], edges[1::2] - 1):
                ta, tb = grid[a], grid[b]
                seconds += tb - ta
                for clip_s in (5.0, 10.0):
                    clips[f"{clip_s:.0f}s"] += len(clip_windows(ta, tb, clip_s))
                n, d = camera_dropouts(frames, ta, tb)
                drops, drop_s = drops + n, drop_s + d
        fish_frames = int(sum(1 for f in frames["frame_id"][sel] if str(f) in fish))
        boxes = int(sum(len(fish[str(f)]) for f in frames["frame_id"][sel] if str(f) in fish))
        tracks = {b.get("track_id") for f in frames["frame_id"][sel] if str(f) in fish for b in fish[str(f)]}
        out["parts"][name] = {"frames": int(sel.sum()), "run_seconds": round(seconds, 1), "clips": clips,
                              "camera_dropouts": drops, "camera_dropout_s": round(drop_s, 1),
                              "seabed_in_camera": int(frames["seabed_in_camera"][sel].sum()),
                              "seabed_in_sonar": int(frames["seabed_in_sonar"][sel].sum()),
                              "fish_frames": fish_frames, "fish_boxes": boxes, "fish_tracks": len(tracks),
                              "camera_event_rate": float(np.mean(D.camera_events(frames["weber"][sel].astype(float)))),
                              "t_camera_utc": [float(frames["t_camera"][sel].min()), float(frames["t_camera"][sel].max())]}
    out["runs"] = {"count": len(run_list), "total_s": round(float(sum(b - a for a, b in run_list)), 1)}
    return out


# ============================================================================= the harness

N_CAL_BINS = 10
PROBE_EVERY_S = 1.0
PROBE_HORIZON_S = 2.0
HORIZON_BINS = (0.5, 1.0, 2.0)          # forecast / mask horizons (s): (0, .5], (.5, 1], (1, 2]
MASK_LENGTHS = (0.5, 1.0, 2.0)          # retention: the masked sensor's first observation after each length
PARTNER_EXCLUSION_S = 30.0
FIRST_AFTER_SLACK_S = 0.5               # the probe window extends this far past the horizon for first-after scores


class Dive:
    """A dive's cache with the derived event maps and helpers on the common clock."""

    def __init__(self, dive, mode="development", protocol_sha256=None, camera_shift_s=0.0, arrays=None):
        self.name = dive
        self.pings, self.frames, self.fish = arrays if arrays is not None else load(dive, mode, protocol_sha256)
        p, f = self.pings, self.frames
        self.camera_shift = float(camera_shift_s)
        ev, ob = [], []
        for i in range(len(p["t"])):
            e, o = D.sonar_events(p["cells"][i], p["last_bin"][i], p["p10"][i], p["gain"][i])
            ev.append(e)
            ob.append(o)
        self.sonar_events, self.sonar_observed = np.array(ev), np.array(ob)
        self.camera_events = D.camera_events(f["weber"].astype(float))
        self.frame_t = f["t_sonar_clock"] + self.camera_shift
        ht, hh = heading_series(f)            # the compass stays on its sonar-registered timeline (D3, D13 addendum)
        self.heading_t, self.heading_v = ht, hh
        pitch = p["pitch_deg"].astype(float)
        good = np.isfinite(pitch)
        self.pitch_t, self.pitch_v = p["t"][good], pitch[good]
        self.keep_ping = ~p["duplicate_of_previous"].astype(bool)
        lum = f["lum_mean"].astype(float)
        self.turn_rate = np.abs(np.gradient(np.interp(f["t_sonar_clock"], ht, hh), f["t_sonar_clock"]))
        self.covariates = {"lum": lum, "lum_std": f["lum_std"].astype(float), "depth": f["depth_m"].astype(float),
                           "tilt": f["tilt_deg"].astype(float), "turn": self.turn_rate}

    def heading_at(self, t):
        return float(np.interp(t, self.heading_t, self.heading_v))

    def pitch_at(self, t):
        """The vehicle pitch at time t: the latest finite tilt-sensor reading at or before t (the first reading before
        the first ping)."""
        if not len(self.pitch_t):
            return 0.0
        i = int(np.searchsorted(self.pitch_t, t, side="right")) - 1
        return float(self.pitch_v[max(i, 0)])

    def sonar_obs(self, i):
        p = self.pings
        cfg = {"mode": int(p["mode"][i]), "gain": float(p["gain"][i]), "last_bin": int(p["last_bin"][i]),
               "pitch": float(p["pitch_deg"][i]) if np.isfinite(p["pitch_deg"][i]) else self.pitch_at(p["t"][i])}
        return self.sonar_events[i], self.sonar_observed[i], cfg

    def camera_obs(self, j):
        cfg = {"tilt": float(self.frames["tilt_deg"][j]), "pitch": self.pitch_at(self.frame_t[j])}
        return self.camera_events[j], cfg

    def stream(self, t0, t1):
        """Events (t, kind, index) in [t0, t1], time-ordered; duplicate ping images are dropped."""
        pi = np.flatnonzero((self.pings["t"] >= t0) & (self.pings["t"] <= t1) & self.keep_ping)
        fi = np.flatnonzero((self.frame_t >= t0) & (self.frame_t <= t1))
        events = [(float(self.pings["t"][i]), 0, int(i)) for i in pi] + \
                 [(float(self.frame_t[j]), 1, int(j)) for j in fi]
        events.sort()
        return [(t, "sonar" if k == 0 else "camera", i) for t, k, i in events]

    def ping_covariates(self, t):
        p = self.pings
        i = int(np.clip(np.searchsorted(p["t"], t), 0, len(p["t"]) - 1))
        return {"mode": int(p["mode"][i]), "gain_group": int(np.searchsorted((80., 95.), p["gain"][i], side="right")),
                "range": float(p["range_setting_m"][i]), "p10": float(p["p10"][i]), "p50": float(p["p50"][i])}

    def frame_covariates(self, t):
        j = int(np.clip(np.searchsorted(self.frame_t, t), 0, len(self.frame_t) - 1))
        return {k: float(v[j]) for k, v in self.covariates.items()}


class Scores:
    """Per-clip accumulators: (clip, condition, measure, sensor, horizon) -> [sum log2 score, cells, observations]
    plus a calibration histogram per (condition, measure, sensor)."""

    def __init__(self):
        self.table = {}
        self.calibration = {}

    def add(self, key, prob, events, mask):
        if prob is None:
            return
        p = np.clip(prob[mask], 1e-6, 1 - 1e-6)
        e = events[mask]
        if not len(p):
            return
        entry = self.table.setdefault(key, [0.0, 0, 0])
        entry[0] += float(np.sum(np.where(e, np.log2(p), np.log2(1 - p))))
        entry[1] += int(len(p))
        entry[2] += 1
        cal = self.calibration.setdefault(key[1:4], np.zeros((N_CAL_BINS, 3)))
        idx = np.clip((p * N_CAL_BINS).astype(int), 0, N_CAL_BINS - 1)
        np.add.at(cal, (idx, 0), 1)
        np.add.at(cal, (idx, 1), p)
        np.add.at(cal, (idx, 2), e.astype(float))

    def extra(self, key, value):
        entry = self.table.setdefault(key, [0.0, 0, 0])
        entry[0] += float(value)
        entry[1] += 1
        entry[2] += 1

    def to_json(self):
        return {"table": [[list(k), v] for k, v in self.table.items()],
                "calibration": [[list(k), v.tolist()] for k, v in self.calibration.items()]}


def horizon_bin(dt):
    for i, edge in enumerate(HORIZON_BINS):
        if dt <= edge + 1e-9:
            return f"h{i}"
    return None


def _deliver(model, src, kind, index, t, heading, pitch=None):
    """Deliver one observation; `pitch`, when given, replaces the observation's vehicle pitch (probe copies hold it)."""
    model.advance(t, heading)
    if kind == "sonar":
        e, o, cfg = src.sonar_obs(index)
        model.observe_sonar(e, o, cfg if pitch is None else {**cfg, "pitch": pitch})
    else:
        e, cfg = src.camera_obs(index)
        model.observe_camera(e, cfg if pitch is None else {**cfg, "pitch": pitch})


def _score_event(scores, keys, model, dive, kind, index, pitch=None):
    """Score the model's prediction of one withheld or incoming event under each key prefix (clip, condition, measure,
    horizon); returns the event, its observed mask, its configuration and the prediction. `pitch`, when given,
    replaces the vehicle pitch recorded with the event (probe copies hold it at the probe time); the event's other
    recorded settings (sonar mode, gain and range; camera tilt) are used as recorded, identically in every arm."""
    if kind == "sonar":
        e, o, cfg = dive.sonar_obs(index)
    else:
        (e, cfg), o = dive.camera_obs(index), None
    if pitch is not None:
        cfg = {**cfg, "pitch": pitch}
    prob = model.predict(kind, cfg)
    mask = o if o is not None else np.ones_like(e, bool)
    for clip, name, measure, horizon in keys:
        scores.add((clip, name, measure, kind, horizon), prob, e, mask)
    return e, mask, cfg, prob


def fork_probe(scores, clip, name, model, dive, future, t_probe, deliver=(), partner=None, coverage=False):
    """Withheld-future probe (amendment 4): a copy of the belief at t_probe receives only the `deliver` sensors' events
    (from a partner segment instead of the true stream when `partner` = (dive, time offset, label) is given) and
    predicts every withheld event of the other sensor(s) up to PROBE_HORIZON_S ahead. The copy never sees what it is
    scored on; the true belief is untouched. Each delivered event of the first horizon bin is also scored just before
    it is delivered (measure `<tag>_delivered`): the belief's surprise at the stream it is given, true or swapped.
    The copy's vehicle pitch is held at its value at t_probe (the latest ping at or before it) for every delivered
    and every scored event, so neither a masked sensor's later attitude readings nor a partner's reach the copy."""
    fork = model.copy()
    held = dive.pitch_at(t_probe)
    tag = "forecast" if not deliver else "deliver_" + "_".join(deliver)
    if partner is not None:
        tag += "_" + partner[2]
    items = [(t, dive, kind, index) for t, kind, index in future
             if t > t_probe and not (partner is not None and kind in deliver)]
    if partner is not None:
        pdive, offset, _ = partner
        items += [(t + offset, pdive, kind, index)
                  for t, kind, index in pdive.stream(t_probe - offset,
                                                     t_probe - offset + PROBE_HORIZON_S + FIRST_AFTER_SLACK_S)
                  if kind in deliver and t + offset > t_probe]
    items.sort(key=lambda x: (x[0], x[2]))
    done_first = set()
    for t, src, kind, index in items:
        if kind in deliver:
            if t - t_probe <= HORIZON_BINS[0] + 1e-9:     # surprise at the delivered stream (stream-swap detection)
                fork.advance(t, dive.heading_at(t))
                _score_event(scores, [(clip, name, f"{tag}_delivered", "h0")], fork, src, kind, index, pitch=held)
            _deliver(fork, src, kind, index, t, dive.heading_at(t), pitch=held)
            continue
        hb = horizon_bin(t - t_probe)
        fork.advance(t, dive.heading_at(t))
        keys = [(clip, name, tag, hb)] if hb is not None else []
        if deliver:
            for length in MASK_LENGTHS:
                if t - t_probe > length and (kind, length) not in done_first:
                    done_first.add((kind, length))
                    keys.append((clip, name, f"{tag}_first_after_{length:g}", None))
        if not keys:
            continue
        e, mask, cfg, _ = _score_event(scores, keys, fork, dive, kind, index, pitch=held)
        if hb is not None and coverage and kind == "sonar" and hasattr(fork, "coverage"):
            cov = fork.coverage("sonar", e, mask, cfg)
            if cov is not None:
                scores.extra((clip, name, tag, "coverage_map", hb), cov["map"])
                scores.extra((clip, name, tag, "coverage_any", hb), cov["any"])


def run_window(dive, t0, t1, factories, plan, partners=None):
    """Run every condition over one run [t0, t1] of a dive: score each condition's one-step prediction of every event
    inside a clip (before it is observed), and at every PROBE_EVERY_S inside clips launch the probes of `plan`
    (condition -> probe kinds: forecast, deliver_sonar, deliver_camera, mismatched_sonar, mismatched_camera,
    random_sonar, random_camera, fresh)."""
    scores = Scores()
    models = {name: make() for name, make in factories.items()}
    clips = clip_windows(t0, t1)
    stream = dive.stream(t0, t1)
    probe_times = [a + k * PROBE_EVERY_S for a, b in clips for k in range(int(round(CLIP_S / PROBE_EVERY_S)))]
    next_probe = 0
    last = {"sonar": None, "camera": None}
    for n, (t, kind, index) in enumerate(stream):
        while next_probe < len(probe_times) and probe_times[next_probe] <= t:
            tp = probe_times[next_probe]
            clip = _clip_of(clips, tp)
            future = [x for x in stream[n:] if x[0] <= tp + PROBE_HORIZON_S + FIRST_AFTER_SLACK_S]
            for name, kinds in plan.items():
                for probe in kinds:
                    if probe == "forecast":
                        fork_probe(scores, clip, name, models[name], dive, future, tp, coverage=True)
                    elif probe in ("deliver_sonar", "deliver_camera"):
                        fork_probe(scores, clip, name, models[name], dive, future, tp, deliver=(probe.split("_")[1],))
                    elif probe.split("_")[0] in ("mismatched", "random"):
                        which, sensor = probe.split("_")
                        partner = (partners or {}).get((which, round(tp, 2)))
                        if partner is not None:
                            fork_probe(scores, clip, name, models[name], dive, future, tp, deliver=(sensor,),
                                       partner=(partner[0], partner[1], which))
                    elif probe == "fresh":            # fresh inference from the latest ping and frame only
                        fresh = factories[name]()
                        for tl, kl, il in sorted(x for x in last.values() if x is not None):
                            _deliver(fresh, dive, kl, il, tl, dive.heading_at(tl))
                        fork_probe(scores, clip, name + "_fresh", fresh, dive, future, tp)
            next_probe += 1
        heading = dive.heading_at(t)
        clip = _clip_of(clips, t)
        for name, model in models.items():
            model.advance(t, heading)
            if clip is not None:
                _score_event(scores, [(clip, name, "next", None)], model, dive, kind, index)
            if kind == "sonar":
                e, o, cfg = dive.sonar_obs(index)
                model.observe_sonar(e, o, cfg)
            else:
                e, cfg = dive.camera_obs(index)
                model.observe_camera(e, cfg)
        last[kind] = (t, kind, index)
    out = scores.to_json()
    out["clips"] = [[f"{a:.2f}", a, b] for a, b in clips]
    out["motion"] = {f"{a:.2f}": clip_motion(dive, a, b) for a, b in clips}
    out["lineage"] = {name: getattr(m, "lineage", None) for name, m in models.items()}
    out["created"] = {name: getattr(m, "created", None) for name, m in models.items()}
    return out


MOTION_TURN_DEG_S = 5.0      # D4 thresholds (unchanged by the D11 refinement of the statistics)
MOTION_DEPTH_M_S = 0.1


def clip_motion(dive, a, b):
    """Motion stratum of a clip (DECISIONS.md D4, statistics refined in D11): the mean absolute 1-s compass change
    (deg/s) and the absolute slope of a straight-line fit of depth over the clip (m/s); 'high' if either exceeds its
    threshold."""
    sel = (dive.frame_t >= a) & (dive.frame_t < b)
    if sel.sum() < 3 or b - a < 1.0:
        return None
    starts = np.arange(a, b - 1.0 + 1e-9, 0.5)
    turn = float(np.mean([abs(dive.heading_at(x + 1.0) - dive.heading_at(x)) for x in starts]))
    depth = dive.frames["depth_m"][sel].astype(float)
    good = np.isfinite(depth)
    rate = float(abs(np.polyfit(dive.frame_t[sel][good], depth[good], 1)[0])) if good.sum() >= 3 else float("nan")
    high = turn > MOTION_TURN_DEG_S or (np.isfinite(rate) and rate > MOTION_DEPTH_M_S)
    return {"turn_deg_s": round(turn, 3), "depth_m_s": round(rate, 4), "stratum": "high" if high else "low"}


def _clip_of(clips, t):
    for a, b in clips:
        if a <= t < b:
            return f"{a:.2f}"
    return None
