"""Stage 10 development diagnostic (DECISIONS.md D10 -> D11): which defect of A1/C1 dominates, on the fitting data only
(training dives + the D1 fitting part)? Runs on Modal.

Variants of the structure-free occupancy grid, each scored at one step and at the probe horizons (forecasts of 0.5, 1
and 2 s from a copy that sees nothing), by motion stratum (DECISIONS.md D4):
  * K rate classes per cell (K = 2: A1/C1; K = 3: empty, weak, strong), fitted by EM on window counts;
  * half-life H of the decayed counts in {0.25, 0.5, 1, 2} s;
  * last-state conditioning: P(event | class k, last event x, k steps ago) = s_k + (x - s_k) lambda_k^steps, with the
    per-class autocorrelation lambda_k fitted from transition counts weighted by the class responsibilities; it relaxes
    toward the stationary rate with elapsed time (required for the forks).
Baselines: the base rate and rotated persistence.
"""
import copy
from math import comb
import time

import numpy as np

from src import realsea_camera as CAM
from src import realsea_data as D
from src import realsea_sonar as SON
from src import realsea_world as W
import experiments.stage_10_eval as ev
import experiments.stage_10_fit as fit

S, R, B, F = W.S, W.R, W.B, W.FINE
HALFLIVES = (0.25, 0.5, 1.0, 2.0)
DT = {"sonar": 1 / 14.7, "camera": 1 / 9.4}


# ----------------------------------------------------------------------------- fitting K-class mixtures + transitions

def em_mixture(hist, n, k, iterations=300):
    """EM for a K-component binomial mixture on a count histogram (0..n). Returns rates (sorted), priors."""
    c = np.arange(n + 1)
    binom = np.array([comb(n, j) for j in c], float)
    total = hist.sum()
    if total == 0:
        return None, None
    rates = np.quantile(np.repeat(c, hist.astype(int)) / n, np.linspace(.1, .9, k)) * .9 + .05
    rates = np.clip(np.sort(rates + np.linspace(0, .01, k)), .005, .995)
    priors = np.full(k, 1 / k)
    for _ in range(iterations):
        like = priors[:, None] * binom[None, :] * rates[:, None] ** c[None, :] * (1 - rates[:, None]) ** (n - c[None, :])
        resp = like / (like.sum(0, keepdims=True) + 1e-300)
        weights = (resp * hist[None, :]).sum(1)
        new_rates = np.clip((resp * hist[None, :] * c[None, :]).sum(1) / np.maximum(weights * n, 1e-9), 1e-3, 1 - 1e-3)
        new_priors = np.clip(weights / total, 1e-5, 1)
        if np.max(np.abs(new_rates - rates)) < 1e-7:
            rates, priors = new_rates, new_priors / new_priors.sum()
            break
        rates, priors = new_rates, new_priors / new_priors.sum()
    order = np.argsort(rates)
    return rates[order], priors[order]


def responsibilities(rates, priors, n):
    c = np.arange(n + 1)
    like = priors[:, None] * rates[:, None] ** c[None, :] * (1 - rates[:, None]) ** (n - c[None, :])
    return like / like.sum(0, keepdims=True)


def collect(sequences, window):
    """sequences: list of (events N x S x C bool, observed N x S x C bool, ok-to-start N bool, group key array N).
    Returns per (group, column): count histogram (window+1) and transition sums by count (window+1 x 4: 00,01,10,11)."""
    store = {}
    for events, observed, ok, groups in sequences:
        for start in range(0, len(events) - window + 1, window):
            if not ok[start]:
                continue
            sl = slice(start, start + window)
            e, o = events[sl], observed[sl].all(0)
            counts = e.sum(0)
            trans = np.stack([((e[:-1] == a) & (e[1:] == b)).sum(0) for a in (0, 1) for b in (0, 1)], -1)
            g = groups[start]
            entry = store.setdefault(g, {"hist": np.zeros((e.shape[-1], window + 1)),
                                         "trans": np.zeros((e.shape[-1], window + 1, 4))})
            for col in range(e.shape[-1]):
                sel = o[:, col]
                if sel.any():
                    np.add.at(entry["hist"][col], counts[sel, col], 1)
                    np.add.at(entry["trans"][col], counts[sel, col], trans[sel, col])
    return store


def fit_variant(entry, window, k, min_windows=200, fallback=None):
    """Per column: rates (k), priors (k), lambda (k) from a collected entry."""
    cols = entry["hist"].shape[0]
    out = {"rates": np.zeros((k, cols)), "priors": np.zeros((k, cols)), "lam": np.zeros((k, cols))}
    for col in range(cols):
        hist = entry["hist"][col]
        if hist.sum() < min_windows and fallback is not None:
            for key in out:
                out[key][:, col] = fallback[key][:, col]
            continue
        rates, priors = em_mixture(hist, window, k)
        if rates is None:
            rates, priors = np.linspace(.05, .6, k), np.full(k, 1 / k)
        resp = responsibilities(rates, priors, window)            # k x (window+1)
        t = entry["trans"][col]                                   # (window+1) x 4
        lam = []
        for j in range(k):
            w = resp[j][:, None] * t
            a1 = w[:, 3].sum() / max(w[:, 2].sum() + w[:, 3].sum(), 1e-9)      # P(1 | 1)
            a0 = w[:, 1].sum() / max(w[:, 0].sum() + w[:, 1].sum(), 1e-9)      # P(1 | 0)
            lam.append(np.clip(a1 - a0, 0, .995))
        out["rates"][:, col], out["priors"][:, col], out["lam"][:, col] = rates, priors, lam
    return out


# ----------------------------------------------------------------------------- the variant predictor

class Variant:
    """Structure-free occupancy over decayed counts with K rate classes, optionally conditioned on the cell's last
    event (relaxed with elapsed time). Same interface as the engine (advance / predict / observe_* / copy)."""

    def __init__(self, sonar, camera, halflife, last_state):
        self.models = {"sonar": sonar, "camera": camera}
        self.halflife, self.last_state = halflife, last_state
        cols = {"sonar": R, "camera": B}
        self.n1 = {s: np.zeros((S * F, c)) for s, c in cols.items()}
        self.n0 = {s: np.zeros((S * F, c)) for s, c in cols.items()}
        self.x = {s: np.zeros((S * F, c)) for s, c in cols.items()}
        self.tl = {s: np.full((S * F, c), -np.inf) for s, c in cols.items()}
        self.acc, self.t, self.heading = 0.0, None, None
        self.cfg = {"mode": 1, "gain": 100.0}

    def copy(self):
        return copy.deepcopy(self)

    def advance(self, t, heading):
        rotation = 0.0 if self.heading is None else float(heading - self.heading)
        self.heading = heading
        dt = 0.0 if self.t is None else max(t - self.t, 0.0)
        self.t = t
        decay = 0.5 ** (dt / self.halflife)
        self.acc -= rotation
        k = int(np.round(self.acc / W.FINE_WIDTH))
        self.acc -= k * W.FINE_WIDTH
        for s in ("sonar", "camera"):
            self.n1[s] = W.shift_rows(self.n1[s] * decay, k)
            self.n0[s] = W.shift_rows(self.n0[s] * decay, k)
            if k:
                self.x[s] = W.shift_rows(self.x[s], k)
                tl = W.shift_rows(np.where(np.isfinite(self.tl[s]), self.tl[s] + 1e6, 0.0), k)
                self.tl[s] = np.where(tl > 0, tl - 1e6, -np.inf)

    def _params(self, sensor, cfg):
        m = self.models[sensor]
        if sensor == "sonar":
            return m["groups"].get(SON.group_key(cfg["mode"], cfg["gain"]), m["pooled"])
        return m

    def predict(self, sensor, cfg=None):
        cfg = {**self.cfg, **(cfg or {})}
        p = self._params(sensor, cfg)
        rates, priors, lam = p["rates"][:, None, :], p["priors"][:, None, :], p["lam"][:, None, :]
        n1 = self.n1[sensor].reshape(S, F, -1).mean(1)[None]
        n0 = self.n0[sensor].reshape(S, F, -1).mean(1)[None]
        loglik = np.log(priors) + n1 * np.log(rates) + n0 * np.log1p(-rates)
        post = np.exp(loglik - loglik.max(0, keepdims=True))
        post /= post.sum(0, keepdims=True)
        emit = np.broadcast_to(rates, post.shape)
        if self.last_state:
            tl = self.tl[sensor].reshape(S, F, -1).max(1)
            known = np.isfinite(tl)
            steps = np.where(known, (self.t - np.where(known, tl, 0)) / DT[sensor], 0.0)
            x = self.x[sensor].reshape(S, F, -1).mean(1)
            emit = np.where(known[None], rates + (x[None] - rates) * lam ** np.maximum(steps[None], 1.0), rates)
        return np.clip((post * emit).sum(0), 1e-5, 1 - 1e-5)

    def _observe(self, sensor, events, observed):
        e, o = np.repeat(events & observed, F, 0), np.repeat(observed, F, 0)
        self.n1[sensor] += e
        self.n0[sensor] += o & ~e
        self.x[sensor] = np.where(o, e.astype(float), self.x[sensor])
        self.tl[sensor] = np.where(o, self.t, self.tl[sensor])

    def observe_sonar(self, events, observed, cfg):
        self.cfg.update({k: cfg[k] for k in ("mode", "gain") if k in cfg})
        self._observe("sonar", events, observed)

    def observe_camera(self, events, cfg):
        self._observe("camera", events, np.ones_like(events, bool))


# ----------------------------------------------------------------------------- the diagnostic

def build_models(fit_dives):
    sonar_seq, camera_seq = [], []
    for dive, part in fit_dives:
        pings, frames = fit.part_arrays(dive, part)
        e, o = fit._events(pings)
        heading_p = fit._heading(frames, pings["t"])
        groups = np.array([SON.group_key(m, g) for m, g in zip(pings["mode"], pings["gain"])])
        ok = np.zeros(len(e), bool)
        for i in range(len(e) - SON.WINDOW + 1):
            sl = slice(i, i + SON.WINDOW)
            ok[i] = (np.max(np.diff(pings["t"][sl])) <= .25 and np.ptp(heading_p[sl]) <= SON.MAX_ROTATION_DEG
                     and len(set(groups[sl])) == 1 and len(set(pings["last_bin"][sl])) == 1)
        sonar_seq.append((e, o, ok, groups))
        ec = D.camera_events(frames["weber"].astype(float))
        tc = frames["t_sonar_clock"]
        hc = fit._heading(frames, tc)
        okc = np.zeros(len(ec), bool)
        for i in range(len(ec) - CAM.WINDOW + 1):
            sl = slice(i, i + CAM.WINDOW)
            okc[i] = np.max(np.diff(tc[sl])) <= .25 and np.ptp(hc[sl]) <= CAM.MAX_ROTATION_DEG
        camera_seq.append((ec, np.ones_like(ec, bool), okc, np.array(["camera"] * len(ec))))
    s_store = collect(sonar_seq, SON.WINDOW)
    c_store = collect(camera_seq, CAM.WINDOW)
    models = {}
    for k in (2, 3):
        pooled_entry = {"hist": sum(v["hist"] for v in s_store.values()), "trans": sum(v["trans"] for v in s_store.values())}
        pooled = fit_variant(pooled_entry, SON.WINDOW, k)
        sonar = {"pooled": pooled, "groups": {g: fit_variant(v, SON.WINDOW, k, fallback=pooled) for g, v in s_store.items()}}
        camera = fit_variant(c_store["camera"], CAM.WINDOW, k)
        models[k] = (sonar, camera)
    return models


def summarize_model(models):
    out = {}
    for k, (sonar, camera) in models.items():
        out[f"K{k}"] = {"sonar_pooled": {key: np.round(v, 4).tolist() for key, v in sonar["pooled"].items()},
                        "camera": {key: np.round(v, 4).tolist() for key, v in camera.items()}}
    return out


def clip_motion(dive_obj, a, b):
    f = dive_obj.frames
    sel = (dive_obj.frame_t >= a) & (dive_obj.frame_t < b)
    if sel.sum() < 3:
        return None
    t = dive_obj.frame_t[sel]
    turn = np.abs(np.gradient(np.array([dive_obj.heading_at(x) for x in t]), t))
    depth = np.abs(np.gradient(f["depth_m"][sel].astype(float), t))
    return {"turn_deg_s": float(np.median(turn)), "depth_m_s": float(np.median(depth)),
            "stratum": "high" if (np.median(turn) > 5 or np.median(depth) > .1) else "low"}


def diagnose(dive, part, variants_path="/data/models/variants_dev.json", emissions_path="/data/models/emissions_v1.json"):
    """Score every variant on one fitting dive (part). The variants are fitted once (build_models) and read from the
    Volume, with the A1/C1 model whose persistence flips and base rates the baselines use."""
    import json
    from pathlib import Path
    start = time.time()
    models = from_payload(json.loads(Path(variants_path).read_text()))
    em_model = json.loads(Path(emissions_path).read_text())
    em = W.Emissions(em_model)
    flips = em_model["persistence"]
    pings, frames = fit.part_arrays(dive, part)
    dv = ev.Dive(dive, arrays=(pings, frames, {}))
    factories = {"persistence": lambda: W.Persistence(em, flips)}
    for k, (sonar, camera) in models.items():
        for h in HALFLIVES:
            for last in (False, True):
                name = f"K{k}_H{h:g}" + ("_last" if last else "")
                factories[name] = (lambda s=sonar, c=camera, hh=h, ll=last: Variant(s, c, hh, ll))
    plan = {name: ["forecast"] for name in factories}
    tables, clips_meta = [], {}
    for t0, t1 in ev.runs(pings, frames):
        if t1 - t0 < ev.BURN_IN_S + ev.CLIP_S:
            continue
        out = ev.run_window(dv, t0, t1, factories, plan)
        tables += out["table"]
        for clip, a, b in out["clips"]:
            clips_meta[clip] = clip_motion(dv, a, b)
    agg = {}
    for (clip, name, measure, sensor, horizon), (ll, n, k) in tables:
        meta = clips_meta.get(clip)
        stratum = meta["stratum"] if meta else "unknown"
        for st in (stratum, "all"):
            entry = agg.setdefault(f"{st}|{name}|{measure}|{sensor}|{horizon}", [0.0, 0])
            entry[0] += ll
            entry[1] += n
    return {"dive": dive, "part": part, "clips": len(clips_meta),
            "strata": {s: sum(1 for m in clips_meta.values() if m and m["stratum"] == s) for s in ("low", "high")},
            "sums": agg, "seconds": time.time() - start}


def to_payload(models):
    def conv(d):
        return {k: (conv(v) if isinstance(v, dict) else np.asarray(v).tolist()) for k, v in d.items()}
    return {str(k): [conv(s), conv(c)] for k, (s, c) in models.items()}


def from_payload(payload):
    def conv(d):
        return {k: (conv(v) if isinstance(v, dict) else np.asarray(v, float)) for k, v in d.items()}
    return {int(k): (conv(s), conv(c)) for k, (s, c) in payload.items()}
