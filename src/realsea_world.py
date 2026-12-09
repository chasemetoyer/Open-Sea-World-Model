"""RealSea world model (Stage 10.2-10.3): a generative probabilistic belief over structured scene hypotheses, with an
explicit evidence ledger, predictive imagination in each sensor's measurement space and evidence-driven revision.

The generative model (DECISIONS.md, D8), for each scene hypothesis:
    structure  ->  per-cell latent occupancy  ->  measurement events
  * structure: at most one extended surface (seabed or wall), compact objects, and sectors flagged unknown;
  * occupancy: a latent class per sonar cell (sector x log-range bin) and per camera cell (sector x elevation band):
    empty, weak or strong (DECISIONS.md D11). The structure sets the probability q that a cell is non-empty (q_in on
    structure; elsewhere q_out_scale times the column's fitted non-empty prior, D12; the fitted non-empty prior itself
    in unknown sectors); the non-empty mass is split between
    weak and strong in the fitted proportions, so unknown sectors take exactly the fitted class priors;
  * events: the fitted emissions (sonar: A2, by range bin and configuration; camera: C2, by band): each class has its
    own event rate.
It can be sampled end to end. Its predictions are measurement events, not generated images.

Representation (sensor-relative, DECISIONS.md D4): the sonar's frame at the current time, rotation-compensated with
the compass, not translation-compensated; bearing is the one calibrated shared coordinate.
  * Surface: altitude h of the sonar above a plane, a lateral log-range slope, a bearing span, a range extent (bins of
    returns from the onset) and delta, the deviation of its texture's top camera band from the fitted cross-modal link:
    band = a0 + a1 g(h, camera tilt, pitch) + delta, delta ~ N(0, sigma). Its sonar onset follows from h, the sonar's
    tilt sensor and the vertical aperture; its band follows from h, the camera's tilt at prediction time and delta. The
    sonar pins h, the camera pins the band, and the link ties them.
  * Compact objects: bearing, log range, an elevation-band interval (uncalibrated) and a velocity.
  * Unknown sectors: unexplained structure; both sensors' occupancy there is the fitted base rate (an explicit unknown
    state that absorbs evidence no structure explains).
  Measured vs inferred (amendment 6): the sonar measures (bearing, range), the camera (bearing, band). The band of a
  sonar-only object, the range of a camera-only object, the surface's altitude and band outside a sensor's view, and
  every retained cell are inferred; snapshots flag them.

The evidence ledger holds decayed (time half-life 0.5 s, D11), rotation-aligned event counts per cell, each ping and
each frame once. Every hypothesis is scored on the same ledger by the marginal likelihood over its cells' latent
classes, tempered by each sensor's fitted autocorrelation time, so old and new hypotheses are comparable; predictions
use the per-cell class posterior.

Revision per observation: reweight (all weights recomputed from the ledger) -> modify (refit matched structure of the
leading hypotheses) -> replace (children that add structure for unexplained evidence or drop structure the evidence
contradicts) -> from scratch (hypotheses built from the current evidence alone) -> prune, reserving structurally diverse
alternatives. The maximum-a-posteriori hypothesis's lineage is counted by the operation that made it lead.

Conditions are switches: sensors (single-sensor beliefs), memory ("full", or "none": the ledger holds only the current
observation and hypotheses are rebuilt), regenerate (False: no replace or from-scratch after initialization) and
structure (False: the structure-free occupancy grid, one hypothesis with the fitted class priors everywhere).
Everything is deterministic given its inputs (no random numbers), so runs replay bit for bit.
"""
import bisect
import copy

import numpy as np

from src import realsea_data as D

S, R, B = D.N_SECTORS, D.N_RANGES, D.N_BANDS
THETA = (D.SECTOR_EDGES[:-1] + D.SECTOR_EDGES[1:]) / 2
SECTOR_WIDTH = float(D.SECTOR_EDGES[1] - D.SECTOR_EDGES[0])
LOG_EDGES = np.log(D.RANGE_EDGES)
LOG_CENTRES = (LOG_EDGES[:-1] + LOG_EDGES[1:]) / 2
ROWS = D.IMAGE_SIZE[1]
BAND_PX = ROWS / B
FY_ASSUMED = D.LENS["cx"] / np.tan(np.radians(D.LENS["hfov_deg"] / 2))   # square pixels assumed (uncalibrated)
CY_ASSUMED = 489.0                                                      # the card's sensor centre in the crop
SONAR_BELOW_CAMERA_M = D.SONAR_IN_CAMERA_M[2]
TINY = 1e-6
FINE = 5                                  # rotation bookkeeping on 0.5-degree sub-sectors (no cumulative blur)
FINE_WIDTH = SECTOR_WIDTH / FINE

DEFAULTS = {
    "halflife_s": 0.5,           # ledger decay (time), D8; 0.5 s from the fitting-data diagnostic, D11
    "K": 32, "per_signature": 2, "prune_nats": 25.0, "max_children": 24,
    "tau_sonar": None, "tau_camera": None,        # evidence tempering; None: the fitted model's autocorrelation times
    # structure -> P(non-empty): q_in on structure; off structure, q_out_scale x the fitted non-empty prior of the
    # column (D12; 1.0 makes off-structure cells look like unknown ones)
    "q_in": 0.85, "q_out_scale": 0.5, "q_in_camera": 0.85, "q_out_scale_camera": 0.5, "spread": 0.5,
    "rho_object": 0.05, "rho_unknown": 0.1, "rho_surface": 0.5,
    "link": {"a0": 0.0, "a1": 1.0, "sigma": 1.0, "visibility_m": 4.0},
    "evidence_level": 0.4, "min_counts": 0.5,
    "max_speed_deg_s": 30.0, "max_speed_logr_s": 1.0, "unresolved_ratio": 2.0,
    "max_objects": 4,
}


# ----------------------------------------------------------------------------- emissions

class Emissions:
    """The fitted per-cell emissions, as (rates, priors) arrays of K classes x columns, class 0 empty: sonar A2 (by
    configuration group and range bin) and camera C2 (by band); A1/C1 models load in the same form (K = 2)."""

    def __init__(self, model):
        self.model = model
        self._cache = {}

    def sonar(self, mode, gain):
        from src import realsea_sonar as SON
        key = SON.group_key(mode, gain)
        if key not in self._cache:
            self._cache[key] = SON.emission(self.model["sonar"], mode, gain)
        return self._cache[key]

    def camera(self):
        if "camera" not in self._cache:
            from src import realsea_camera as CAM
            self._cache["camera"] = CAM.emission(self.model["camera"])
        return self._cache["camera"]

    def tempering(self, sensor):
        """The fitted integrated autocorrelation time (at least 1: tempering never sharpens the evidence)."""
        return max(float(self.model.get("tempering", {}).get(sensor, 1.0)), 1.0)


def nonempty(priors):
    """The fitted prior probability that a cell is not empty (classes above 0), per column."""
    return 1.0 - priors[0]


# ----------------------------------------------------------------------------- geometry (uncalibrated vertical)

_EDGE0 = float(D.SECTOR_EDGES[0])
_LOG_EDGES_LIST = [float(x) for x in LOG_EDGES]


def sector_of(theta):
    if np.ndim(theta) == 0:                      # scalar fast path (same result as the array path)
        index = int(np.floor((float(theta) - _EDGE0) / SECTOR_WIDTH))
        return index if 0 <= index < S else -1
    index = np.floor((np.asarray(theta, float) - D.SECTOR_EDGES[0]) / SECTOR_WIDTH).astype(int)
    return np.where((index >= 0) & (index < S), index, -1)


def range_bin(logr):
    if np.ndim(logr) == 0:                       # scalar fast path (same result as the array path)
        return min(max(bisect.bisect_right(_LOG_EDGES_LIST, float(logr)) - 1, 0), R - 1)
    return np.clip(np.searchsorted(LOG_EDGES, logr, side="right") - 1, 0, R - 1)


def half_aperture(mode):
    return D.VERTICAL_APERTURE_DEG.get(int(mode), 20.0) / 2


def sonar_elevation(pitch_deg):
    """World elevation of the sonar's axis (up positive): its tilt sensor reads negative when pointing up."""
    return 0.0 if pitch_deg is None or not np.isfinite(pitch_deg) else -float(pitch_deg)


def camera_elevation(tilt_deg, pitch_deg):
    """World elevation of the camera's axis, assuming the sonar mount is level (its angle was not logged), so the
    sonar's tilt sensor reads the vehicle's pitch. Uncalibrated; the fitted link absorbs a constant offset."""
    return float(tilt_deg) + sonar_elevation(pitch_deg)


def elevation_to_band(elevation_rel_deg):
    """Band coordinate (0 = top) of a ray at an elevation relative to the camera axis (up positive)."""
    row = CY_ASSUMED - FY_ASSUMED * np.tan(np.radians(np.clip(elevation_rel_deg, -80, 80)))
    return row / BAND_PX


def beam_band(r, tilt_deg, pitch_deg, mode):
    """Band interval (top, bottom) the sonar beam covers at range r, with the 0.37 m camera-sonar parallax."""
    e_s, e_c = sonar_elevation(pitch_deg), camera_elevation(tilt_deg, pitch_deg)
    a = half_aperture(mode)
    out = []
    for e in (e_s + a, e_s - a):
        z_up = r * np.sin(np.radians(e)) - SONAR_BELOW_CAMERA_M
        x = r * np.cos(np.radians(e)) + D.SONAR_IN_CAMERA_M[0]
        out.append(elevation_to_band(np.degrees(np.arctan2(z_up, x)) - e_c))
    return float(min(out)), float(max(out))


def lowest_depression(pitch_deg, mode):
    """Depression (degrees below horizontal) of the sonar's lowest beam ray."""
    return -(sonar_elevation(pitch_deg) - half_aperture(mode))


def surface_onset_log(h, slope, pitch_deg, mode):
    """Log onset range per sector for a plane at sonar altitude h (lowest beam ray), plus a lateral log slope."""
    lowest = lowest_depression(pitch_deg, mode)
    if lowest <= 1.0 or h <= 0:
        return np.full(S, np.nan)
    return np.log(h / np.sin(np.radians(lowest))) + slope * THETA


def geometric_band(h, tilt_deg, pitch_deg, visibility_m):
    """Geometric top camera band of a plane's texture: rays steeper than asin(H / V) reach the plane within the
    visibility range V (H: camera altitude = sonar altitude + 0.37 m). B (none visible) if the plane is beyond V."""
    height = h + SONAR_BELOW_CAMERA_M
    if height >= visibility_m:
        return float(B)
    depression = np.degrees(np.arcsin(height / visibility_m))
    return float(np.clip(elevation_to_band(-depression - camera_elevation(tilt_deg, pitch_deg)), 0, B))


def link_band(h, cfg, link):
    """The fitted cross-modal link's expected top band for a surface at altitude h (and the geometric band)."""
    g = geometric_band(h, cfg["tilt"], cfg["pitch"], link["visibility_m"])
    return float(np.clip(link["a0"] + link["a1"] * g, 0, B)), g


def surface_band(surf, cfg, link):
    """Top camera band of a surface's texture under the camera configuration cfg: the link's band plus the surface's
    deviation delta (B: not visible)."""
    mean, g = link_band(surf[0], cfg, link)
    if g >= B:
        return float(B)
    return float(np.clip(mean + surf[5], 0, B))


def altitudes_for_band(c, cfg, link, grid=np.geomspace(0.3, 8.0, 24)):
    """Altitudes whose linked band lies within one link sigma of c (inverse of the link; a set, not a point)."""
    bands = np.array([link_band(h, cfg, link)[0] for h in grid])
    near = np.abs(bands - c) <= max(link["sigma"], .5)
    if not near.any():
        near = np.abs(bands - c) == np.abs(bands - c).min()
    chosen = grid[near]
    if len(chosen) > 3:
        chosen = chosen[np.linspace(0, len(chosen) - 1, 3).round().astype(int)]
    return [float(h) for h in chosen]


# ----------------------------------------------------------------------------- the evidence ledger

def sonar_surface(ev, cfg):
    """The sonar's measurement of an extended surface from an event map (S x R; one ping, or the ledger's evidence):
    each sector's first strong-return bin beyond the first, a straight-line fit of log onset range over bearing, and the
    altitude h of a plane whose lowest beam ray meets the median onset. Returns [h, slope, theta_lo, theta_hi, extent,
    0] or None (fewer than 4 sectors with returns, or a beam that does not look down)."""
    first = np.full(S, -1)
    has = ev[:, 1:].any(1)
    first[has] = ev[has, 1:].argmax(1) + 1
    span = np.flatnonzero(first > 0)
    lowest = lowest_depression(cfg["pitch"], cfg["mode"])
    if len(span) < 4 or lowest <= 1.0:
        return None
    logr = LOG_CENTRES[first[span]]
    slope = 0.0
    if np.ptp(THETA[span]) > 5:
        slope = float(np.clip(np.polyfit(THETA[span], logr, 1)[0], -.02, .02))
    onset = float(np.median(logr - slope * THETA[span]))
    h = float(np.exp(onset) * np.sin(np.radians(lowest)))
    runs = [int(np.argmin(np.r_[ev[s, first[s]:], False])) for s in span]
    extent = float(np.clip(np.median(runs), 1, R))
    return [h, slope, float(THETA[span.min()] - SECTOR_WIDTH / 2), float(THETA[span.max()] + SECTOR_WIDTH / 2),
            extent, 0.0]


def camera_surface_top(ev):
    """The camera's measurement of an extended surface's texture from an event map (S x B): the median top band over
    sectors with at least two events in the lower half. Returns (band, sectors) or None (fewer than 4 sectors)."""
    span = np.flatnonzero(ev[:, B // 2:].sum(1) >= 2)
    if len(span) < 4:
        return None
    return float(np.median([int(np.flatnonzero(ev[s])[0]) for s in span])), span


class Ledger:
    """Decayed, rotation-aligned event counts per cell; each ping and each frame enters once.

    Rotation is applied as whole 0.5-degree sub-sector shifts with a residual accumulator: shifting the counts by small
    fractions of a sector at every event with interpolation would diffuse them across sectors (about 1.5 sectors of
    blur over 2 s at 3 deg/s). On sub-sectors every observation is blurred at most once, by its own shift, and
    alignment errors stay under 0.5 degrees (the compass reads whole degrees)."""

    def __init__(self, halflife_s):
        self.halflife = halflife_s
        self.f = {"s1": np.zeros((S * FINE, R)), "s0": np.zeros((S * FINE, R)),
                  "c1": np.zeros((S * FINE, B)), "c0": np.zeros((S * FINE, B))}
        self.acc = 0.0
        self.t = None
        self._coarse = None
        self.version = 0                      # changes whenever the counts change (likelihood caches key on it)

    def advance(self, t, rotation_deg):
        """Decay to time t and rotate; returns the whole sub-sector shift applied (for structures kept on sub-sectors)."""
        if self.t is None:
            self.t = t
            return 0
        dt = max(t - self.t, 0.0)
        self.t = t
        decay = 0.5 ** (dt / self.halflife) if self.halflife else 0.0
        self.acc -= float(rotation_deg)
        k = int(np.round(self.acc / FINE_WIDTH))
        self.acc -= k * FINE_WIDTH
        for key in self.f:
            self.f[key] = shift_rows(self.f[key] * decay, k)
        self._coarse = None
        self.version += 1
        return k

    def _view(self):
        if self._coarse is None:
            self._coarse = {key: v.reshape(S, FINE, -1).mean(1) for key, v in self.f.items()}
        return self._coarse

    @property
    def s1(self):
        return self._view()["s1"]

    @property
    def s0(self):
        return self._view()["s0"]

    @property
    def c1(self):
        return self._view()["c1"]

    @property
    def c0(self):
        return self._view()["c0"]

    def add_sonar(self, events, observed, weight=1.0):
        self.f["s1"] += weight * np.repeat(events & observed, FINE, axis=0)
        self.f["s0"] += weight * np.repeat(~events & observed, FINE, axis=0)
        self._coarse = None
        self.version += 1

    def add_camera(self, events, weight=1.0):
        self.f["c1"] += weight * np.repeat(events, FINE, axis=0)
        self.f["c0"] += weight * np.repeat(~events, FINE, axis=0)
        self._coarse = None
        self.version += 1

    def clear(self):
        for key in self.f:
            self.f[key][:] = 0.0
        self._coarse = None
        self.version += 1

    def has(self, sensor):
        n1, n0 = (self.s1, self.s0) if sensor == "sonar" else (self.c1, self.c0)
        return bool(n1.any() or n0.any())


def class_priors(q, priors):
    """Per-cell class priors (K x S x C) from the probability q (S x C) that a cell is non-empty: 1 - q for the empty
    class, and q split among the other classes in the fitted proportions (priors: K x C)."""
    split = priors[1:] / np.maximum(nonempty(priors), TINY)[None, :]
    return np.concatenate([(1.0 - q)[None], q[None] * split[:, None, :]], 0)


def class_loglik(rates, n1, n0):
    """Log-likelihood (K x S x C) of each cell's decayed counts under each class's rate (fractional counts)."""
    return n1[None] * np.log(rates)[:, None, :] + n0[None] * np.log1p(-rates)[:, None, :]


def _log_joint(q, loglik, priors):
    return np.log(np.maximum(class_priors(q, priors), 1e-300)) + loglik


def log_marginal(q, loglik, priors):
    """Per-cell log sum_k prior_k L_k."""
    lp = _log_joint(q, loglik, priors)
    top = lp.max(0)
    return top + np.log(np.exp(lp - top).sum(0))


def class_posterior(q, loglik, priors):
    """Per-cell posterior over classes (K x S x C)."""
    lp = _log_joint(q, loglik, priors)
    post = np.exp(lp - lp.max(0, keepdims=True))
    return post / post.sum(0, keepdims=True)


def event_probability(post, rates):
    """Per-cell event probability: sum_k P(class k) rate_k."""
    return np.einsum("ksc,kc->sc", post, rates)


# ----------------------------------------------------------------------------- hypotheses

class Hyp:
    """surf: [h, slope, theta_lo, theta_hi, extent, delta] or None; objs: rows [theta, logr, b_lo, b_hi, v_theta, v_logr,
    t_matched]; unk: per-sector unknown flags."""
    __slots__ = ("surf", "objs", "oid", "unk_fine", "logw", "hid", "parent", "op", "born", "led_since")

    def __init__(self, surf=None, objs=None, oid=None, unk=None, hid=-1, parent=-1, op="from_scratch", born=0.0):
        self.surf = None if surf is None else np.array(surf, float)
        self.objs = np.zeros((0, 7)) if objs is None else np.array(objs, float).reshape(-1, 7)
        self.oid = list(oid) if oid is not None else []
        self.unk = np.zeros(S, bool) if unk is None else np.array(unk, bool)
        self.logw, self.hid, self.parent, self.op, self.born = 0.0, hid, parent, op, born
        self.led_since = None

    @property
    def unk(self):
        """Per-sector unknown flags (kept on sub-sectors so they rotate with the ledger)."""
        return self.unk_fine.reshape(S, FINE).mean(1) > .5

    @unk.setter
    def unk(self, flags):
        self.unk_fine = np.repeat(np.asarray(flags, bool), FINE)

    def signature(self):
        return (self.surf is not None, min(len(self.objs), 3), bool(self.unk.any()))

    def key(self):
        """Structural identity, for de-duplication: log altitude to 0.1, span edges to 5 degrees, extent to a bin,
        band deviation to half a band; objects to a sector, 0.1 in log range and whole bands."""
        surf = None
        if self.surf is not None:
            h, _, lo, hi, extent, delta = self.surf
            surf = (round(np.log(max(h, TINY)) / .1), round(lo / 5), round(hi / 5), round(extent), round(delta / .5))
        objs = tuple(sorted((round(o[0] / SECTOR_WIDTH), round(o[1] / .1), round(o[2]), round(o[3])) for o in self.objs))
        return (surf, objs, tuple(np.flatnonzero(self.unk)))


# ----------------------------------------------------------------------------- the engine

class Engine:
    def __init__(self, emissions, params=None, sensors=("sonar", "camera"), memory="full", regenerate=True,
                 structure=True):
        self.em = emissions
        self.p = {**DEFAULTS, **(params or {})}
        self.p["link"] = {**DEFAULTS["link"], **(params or {}).get("link", {})}
        for sensor in ("sonar", "camera"):
            if self.p[f"tau_{sensor}"] is None:
                self.p[f"tau_{sensor}"] = emissions.tempering(sensor)
        self._lik = {}
        self.sensors = tuple(sensors)
        self.memory, self.regenerate, self.structure = memory, regenerate, structure
        self.ledger = Ledger(self.p["halflife_s"])
        self.hyps = []
        self.t = None
        self.heading = None
        self.next_id = 0
        self.next_oid = 0
        self.cfg = {"mode": 1, "gain": 100.0, "pitch": 0.0, "tilt": 0.0, "last_bin": R - 1}
        self.lineage = {"reweight": 0, "modify": 0, "replace": 0, "from_scratch": 0}
        self.created = {"modify": 0, "replace": 0, "from_scratch": 0}
        self.pruned = 0
        self.map_hid = None
        self.observations = {"sonar": 0, "camera": 0}
        if not structure:
            self.hyps = [self._new(None, "from_scratch")]

    def copy(self):
        return copy_sharing_emissions(self)

    # ------------------------------------------------------------------ dynamics
    def advance(self, t, heading_deg):
        """Move the belief to time t; heading_deg is the compass heading (unwrapped, degrees) at t."""
        rotation = 0.0 if self.heading is None else float(heading_deg - self.heading)
        self.heading = heading_deg
        dt = 0.0 if self.t is None else max(t - self.t, 0.0)
        self.t = t
        k = self.ledger.advance(t, rotation)
        if k:
            for h in self.hyps:
                if h.unk_fine.any():
                    h.unk_fine = shift_rows(h.unk_fine, k)
        if dt == 0 and rotation == 0:
            return
        shift = -rotation
        for h in self.hyps:
            if h.surf is not None:
                h.surf[2] += shift
                h.surf[3] += shift
            if len(h.objs):
                h.objs[:, 0] += shift + h.objs[:, 4] * dt
                h.objs[:, 1] += h.objs[:, 5] * dt
                keep = (h.objs[:, 0] > D.SECTOR_EDGES[0] - 5) & (h.objs[:, 0] < D.SECTOR_EDGES[-1] + 5) & \
                       (h.objs[:, 1] > LOG_EDGES[0] - .3) & (h.objs[:, 1] < LOG_EDGES[-1])
                h.objs = h.objs[keep]
                h.oid = [o for o, k in zip(h.oid, keep) if k]

    # ------------------------------------------------------------------ structure -> occupancy priors
    def sonar_prior(self, h, cfg):
        """P(cell non-empty) under hypothesis h (S x R)."""
        p = self.p
        pi = nonempty(self.em.sonar(cfg["mode"], cfg["gain"])[1])
        if not self.structure:
            return np.broadcast_to(pi[None, :], (S, R)).copy()
        q_out = np.clip(p["q_out_scale"] * pi, TINY, p["q_in"])
        q = np.broadcast_to(q_out[None, :], (S, R)).copy()
        if h.surf is not None:
            onset = surface_onset_log(h.surf[0], h.surf[1], cfg["pitch"], cfg["mode"])
            finite = np.isfinite(onset)
            span = (THETA >= h.surf[2]) & (THETA <= h.surf[3]) & finite
            span &= np.where(finite, onset, np.inf) < LOG_EDGES[-1]
            if span.any():
                r0 = range_bin(np.where(span, onset, LOG_EDGES[0]))
                cols = np.arange(R)[None, :]
                extent = max(int(round(h.surf[4])), 1)
                q[span[:, None] & (cols >= r0[:, None]) & (cols < r0[:, None] + extent)] = p["q_in"]
        for theta, logr, b_lo, b_hi, *_ in h.objs:
            s = int(sector_of(theta))
            if s < 0:
                continue
            top, bottom = beam_band(float(np.exp(logr)), cfg["tilt"], cfg["pitch"], cfg["mode"])
            if b_hi < top or b_lo > bottom:          # outside the vertical aperture: the sonar cannot see it
                continue
            k = int(range_bin(logr))
            q[s, k] = max(q[s, k], p["q_in"])
            for dk in (-1, 1):
                if 0 <= k + dk < R:
                    q[s, k + dk] = max(q[s, k + dk], q_out[k + dk] + p["spread"] * (p["q_in"] - q_out[k + dk]))
        if h.unk_fine.any():
            q[h.unk] = pi[None, :]
        return q

    def camera_prior(self, h, cfg):
        """P(cell non-empty) under hypothesis h (S x B)."""
        p = self.p
        pi = nonempty(self.em.camera()[1])
        if not self.structure:
            return np.broadcast_to(pi[None, :], (S, B)).copy()
        q_out = np.clip(p["q_out_scale_camera"] * pi, TINY, p["q_in_camera"])
        q = np.broadcast_to(q_out[None, :], (S, B)).copy()
        visibility = p["link"]["visibility_m"]
        if h.surf is not None:
            band = surface_band(h.surf, cfg, p["link"])
            if band < B:
                span = (THETA >= h.surf[2]) & (THETA <= h.surf[3])
                frac = np.clip(np.arange(1, B + 1) - band, 0, 1)        # share of each band below the boundary
                q[span] = np.maximum(q[span], q_out[None, :] + frac[None, :] * (p["q_in_camera"] - q_out[None, :]))
        for theta, logr, b_lo, b_hi, *_ in h.objs:
            s = int(sector_of(theta))
            if s < 0 or np.exp(logr) > visibility:
                continue
            lo, hi = int(np.clip(np.floor(b_lo), 0, B - 1)), int(np.clip(np.ceil(b_hi), 1, B))
            q[s, lo:hi] = np.maximum(q[s, lo:hi], p["q_in_camera"])
        if h.unk_fine.any():
            q[h.unk] = pi[None, :]
        return q

    # ------------------------------------------------------------------ scoring and prediction
    def _emission(self, sensor, cfg):
        return self.em.sonar(cfg["mode"], cfg["gain"]) if sensor == "sonar" else self.em.camera()

    def _prior(self, sensor, h, cfg):
        return self.sonar_prior(h, cfg) if sensor == "sonar" else self.camera_prior(h, cfg)

    def _loglik(self, sensor, cfg):
        """Class log-likelihoods of the ledger's counts (K x S x C), shared by every hypothesis; cached on the ledger's
        version and the emission in use."""
        rates, _ = self._emission(sensor, cfg)
        key = (self.ledger.version, id(rates))
        cached = self._lik.get(sensor)
        if cached is None or cached[0] != key:
            led = self.ledger
            n1, n0 = (led.s1, led.s0) if sensor == "sonar" else (led.c1, led.c0)
            cached = (key, class_loglik(rates, n1, n0))
            self._lik[sensor] = cached
        return cached[1]

    def complexity(self, h, cfg):
        p = self.p
        if not self.structure:
            return 0.0
        out = len(h.objs) * np.log(p["rho_object"]) + float(h.unk.sum()) * np.log(p["rho_unknown"])
        if h.surf is None:
            out += np.log(1 - p["rho_surface"])
        else:
            out += np.log(p["rho_surface"])
            sigma = p["link"]["sigma"]
            out += -0.5 * (h.surf[5] / sigma) ** 2 - np.log(sigma)
        return float(out)

    def score(self, h, cfg=None):
        cfg = cfg or self.cfg
        out = self.complexity(h, cfg)
        for sensor in ("sonar", "camera"):
            if sensor in self.sensors and self.ledger.has(sensor):
                _, priors = self._emission(sensor, cfg)
                ll = log_marginal(self._prior(sensor, h, cfg), self._loglik(sensor, cfg), priors)
                out += float(np.sum(ll)) / self.p[f"tau_{sensor}"]
        return out

    def weights(self):
        if not self.hyps:
            return np.zeros(0)
        logw = np.array([h.logw for h in self.hyps])
        w = np.exp(logw - logw.max())
        return w / w.sum()

    def hypothesis_maps(self, sensor, cfg=None):
        """Per-hypothesis predictive event maps (H x S x C) and class posteriors (H x K x S x C) for `sensor` (the
        belief's imagination). A sensor this belief does not observe gets the hypothesis's prior alone."""
        cfg = {**self.cfg, **(cfg or {})}
        rates, priors = self._emission(sensor, cfg)
        observed = sensor in self.sensors
        loglik = self._loglik(sensor, cfg) if observed else None
        probs, posts = [], []
        for h in self.hyps:
            q = self._prior(sensor, h, cfg)
            post = class_posterior(q, loglik, priors) if observed else class_priors(q, priors)
            posts.append(post)
            probs.append(event_probability(post, rates))
        return np.array(probs), np.array(posts)

    def predict(self, sensor, cfg=None):
        """The predictive per-cell event probabilities for `sensor` (a mixture over hypotheses)."""
        if not self.hyps:
            return None
        probs, _ = self.hypothesis_maps(sensor, cfg)
        return np.tensordot(self.weights(), probs, axes=1)

    def sample(self, sensor, rng, cfg=None):
        """One sampled event map from the generative model: hypothesis -> latent classes -> events (for display)."""
        w = self.weights()
        k = int(rng.choice(len(w), p=w))
        _, posts = self.hypothesis_maps(sensor, cfg)
        post = posts[k]
        cls = np.minimum((rng.random(post.shape[1:])[None] > np.cumsum(post, 0)).sum(0), len(post) - 1)
        rates, _ = self._emission(sensor, {**self.cfg, **(cfg or {})})
        rate = rates[cls, np.arange(post.shape[2])[None, :]]
        return rng.random(rate.shape) < rate

    # ------------------------------------------------------------------ observations
    def observe_sonar(self, events, observed, cfg):
        if "sonar" not in self.sensors:
            return
        self.cfg.update({k: cfg[k] for k in ("mode", "gain", "pitch", "last_bin") if k in cfg})
        if self.memory == "none":
            self.ledger.clear()
            if self.structure:
                self.hyps = []
        self.ledger.add_sonar(events, observed)
        self.observations["sonar"] += 1
        self._revise()

    def observe_camera(self, events, cfg):
        if "camera" not in self.sensors:
            return
        self.cfg.update({k: cfg[k] for k in ("tilt", "pitch") if k in cfg})
        if self.memory == "none":
            self.ledger.clear()
            if self.structure:
                self.hyps = []
        self.ledger.add_camera(events)
        self.observations["camera"] += 1
        self._revise()

    # ------------------------------------------------------------------ proposals (regeneration sources)
    def _evidence(self, sensor):
        led = self.ledger
        n1, n0 = (led.s1, led.s0) if sensor == "sonar" else (led.c1, led.c0)
        n = n1 + n0
        rate = np.where(n >= self.p["min_counts"], n1 / np.maximum(n, TINY), 0.0)
        return rate > self.p["evidence_level"], n >= self.p["min_counts"]

    def proposals(self):
        """Structures suggested by the current ledger: surfaces, objects (with alternatives) and unknown sectors."""
        cfg, p = self.cfg, self.p
        out = {"surface": [], "objects": [], "unknown": []}
        surface_cells = np.zeros((S, R), bool)
        if "sonar" in self.sensors and self.ledger.has("sonar"):
            ev, seen = self._evidence("sonar")
            surf = sonar_surface(ev, cfg)
            if surf is not None:
                out["surface"].append(("sonar", surf))
                probe = Hyp(surf=surf)
                surface_cells = self.sonar_prior(probe, cfg) >= p["q_in"]
            residual = components(ev & ~surface_cells)
            compact = [c for c in residual if is_compact(c)]
            for cells in compact[:p["max_objects"]]:
                theta, logr = float(THETA[cells[:, 0]].mean()), float(LOG_CENTRES[cells[:, 1]].mean())
                top, bottom = beam_band(float(np.exp(logr)), cfg["tilt"], cfg["pitch"], cfg["mode"])
                mid = (top + bottom) / 2
                out["objects"].append({"sensor": "sonar", "theta": theta, "logr": logr,
                                       "alternatives": [(logr, top, mid), (logr, mid, bottom), (logr, top, bottom)]})
            for cells in residual:
                if not is_compact(cells) and len(cells) >= 6:
                    out["unknown"] += sorted(set(cells[:, 0].tolist()))
        if "camera" in self.sensors and self.ledger.has("camera"):
            ev, _ = self._evidence("camera")
            top = camera_surface_top(ev)
            if top is not None:
                c, span = top
                for h in altitudes_for_band(c, cfg, p["link"]):
                    delta = c - link_band(h, cfg, p["link"])[0]
                    out["surface"].append(("camera", [h, 0.0, THETA[span.min()] - SECTOR_WIDTH / 2,
                                                      THETA[span.max()] + SECTOR_WIDTH / 2, 6.0, delta]))
                ev = ev.copy()
                ev[span, B // 2:] = False
            visibility = p["link"]["visibility_m"]
            ranges = [float(np.log(r)) for r in (0.6 * visibility, 0.35 * visibility, 0.9 * visibility)]
            for cells in [c for c in components(ev) if is_compact(c)][:p["max_objects"]]:
                theta = float(THETA[cells[:, 0]].mean())
                b_lo, b_hi = float(cells[:, 1].min()), float(cells[:, 1].max() + 1)
                out["objects"].append({"sensor": "camera", "theta": theta, "logr": None,
                                       "alternatives": [(r, b_lo, b_hi) for r in ranges]})
        out["unknown"] = sorted(set(out["unknown"]))
        return out

    # ------------------------------------------------------------------ revision
    def _new(self, ref, op, **changes):
        h = Hyp(surf=None if ref is None or ref.surf is None else ref.surf.copy(),
                objs=None if ref is None else ref.objs.copy(), oid=None if ref is None else list(ref.oid),
                unk=None if ref is None else ref.unk.copy(), hid=self.next_id,
                parent=-1 if ref is None else ref.hid, op=op, born=self.t or 0.0)
        if ref is not None and "unk" not in changes:
            h.unk_fine = ref.unk_fine.copy()
        for key, value in changes.items():
            setattr(h, key, value)
        self.next_id += 1
        return h

    def _object_row(self, logr, b_lo, b_hi, theta):
        return [theta, logr, b_lo, b_hi, 0.0, 0.0, self.t or 0.0]

    def _explained(self, ref, proposal):
        for theta, logr, *_ in ref.objs:
            if abs(theta - proposal["theta"]) <= SECTOR_WIDTH * 1.5 and \
                    (proposal["logr"] is None or abs(logr - proposal["logr"]) < .3):
                return True
        return False

    def _children(self, proposals):
        """modify and replace children of the leading hypotheses."""
        out = []
        for ref in self.hyps[:2]:
            moved = self._modified(ref, proposals)
            if moved is not None:
                out.append(moved)
            if not self.regenerate:
                continue
            for proposal in proposals["objects"][:3]:
                if self._explained(ref, proposal):
                    continue
                for logr, b_lo, b_hi in proposal["alternatives"]:
                    child = self._new(ref, "replace")
                    child.objs = np.vstack([child.objs, self._object_row(logr, b_lo, b_hi, proposal["theta"])])
                    child.oid = child.oid + [self.next_oid]
                    self.next_oid += 1
                    out.append(child)
            for _, surf in proposals["surface"][:3]:
                if ref.surf is None or abs(np.log(ref.surf[0] / max(surf[0], TINY))) > .3:
                    out.append(self._new(ref, "replace", surf=np.array(surf, float)))
            if len(ref.objs):                               # drop the structure the evidence contradicts most
                weakest = self._weakest_object(ref)
                if weakest is not None:
                    child = self._new(ref, "replace")
                    child.objs = np.delete(child.objs, weakest, 0)
                    child.oid = [o for i, o in enumerate(child.oid) if i != weakest]
                    out.append(child)
            if ref.surf is not None:
                out.append(self._new(ref, "replace", surf=None))
            if proposals["unknown"]:
                unk = ref.unk.copy()
                unk[proposals["unknown"]] = True
                out.append(self._new(ref, "replace", unk=unk))
        return out

    def _weakest_object(self, ref):
        if "sonar" not in self.sensors:
            return None
        ev, seen = self._evidence("sonar")
        support = []
        for theta, logr, *_ in ref.objs:
            s, k = int(sector_of(theta)), int(range_bin(logr))
            support.append(1.0 if s < 0 or not seen[s, k] else float(ev[s, max(k - 1, 0):k + 2].any()))
        support = np.array(support)
        return int(np.argmin(support)) if (support == 0).any() else None

    def _modified(self, ref, proposals):
        if not len(ref.objs) and ref.surf is None:
            return None
        h = self._new(ref, "modify")
        changed = False
        for i, (theta, logr) in enumerate(h.objs[:, :2]):
            best, best_d = None, 2.5
            for proposal in proposals["objects"]:
                d = abs(proposal["theta"] - theta) / SECTOR_WIDTH
                if proposal["logr"] is not None:
                    d += abs(proposal["logr"] - logr) / .15
                if d < best_d:
                    best, best_d = proposal, d
            if best is None:
                continue
            dt = max((self.t or 0.0) - h.objs[i, 6], 0.1)      # since this object was last matched
            new_theta = best["theta"]
            h.objs[i, 4] = np.clip(.5 * h.objs[i, 4] + .5 * (new_theta - theta) / dt, -self.p["max_speed_deg_s"],
                                   self.p["max_speed_deg_s"])
            if best["logr"] is not None:
                h.objs[i, 5] = np.clip(.5 * h.objs[i, 5] + .5 * (best["logr"] - logr) / dt,
                                       -self.p["max_speed_logr_s"], self.p["max_speed_logr_s"])
                h.objs[i, 1] = best["logr"]
            else:
                h.objs[i, 2], h.objs[i, 3] = best["alternatives"][0][1:]
            h.objs[i, 0] = new_theta
            h.objs[i, 6] = self.t or 0.0
            changed = True
        for sensor, surf in proposals["surface"][:1]:
            if h.surf is None:
                break
            if sensor == "sonar":
                h.surf[:5] = np.array(surf[:5])
            else:                       # keep this hypothesis's altitude; refit the band deviation
                band_obs = surf[5] + link_band(surf[0], self.cfg, self.p["link"])[0]
                h.surf[5] = band_obs - link_band(h.surf[0], self.cfg, self.p["link"])[0]
            changed = True
        return h if changed else None

    def _from_scratch(self, proposals):
        out = []
        surfaces = [None] + [np.array(s, float) for _, s in proposals["surface"][:3]]
        objects = proposals["objects"][:self.p["max_objects"]]
        for surf in surfaces:
            surface_cells = None if surf is None else self.sonar_prior(Hyp(surf=surf), self.cfg) >= self.p["q_in"]
            for alt in range(3):
                rows, ids = [], []
                for proposal in objects:
                    if surface_cells is not None and proposal["sensor"] == "sonar":
                        s, k = int(sector_of(proposal["theta"])), int(range_bin(proposal["logr"]))
                        if s >= 0 and surface_cells[s, k]:
                            continue
                    logr, b_lo, b_hi = proposal["alternatives"][min(alt, len(proposal["alternatives"]) - 1)]
                    rows.append(self._object_row(logr, b_lo, b_hi, proposal["theta"]))
                    ids.append(self.next_oid)
                    self.next_oid += 1
                out.append(self._new(None, "from_scratch", surf=None if surf is None else surf.copy(),
                                     objs=np.array(rows).reshape(-1, 7), oid=ids))
                if not rows:
                    break
        if proposals["unknown"]:
            unk = np.zeros(S, bool)
            unk[proposals["unknown"]] = True
            out.append(self._new(None, "from_scratch", unk=unk))
        out.append(self._new(None, "from_scratch"))           # the empty scene stays a live alternative
        return out

    def _revise(self):
        if not self.structure:
            self._track_map()
            return
        self.hyps.sort(key=lambda h: -h.logw)
        proposals = self.proposals()
        new = self._children(proposals) if self.hyps else []
        if self.regenerate or not self.hyps:
            new += self._from_scratch(proposals)
        for h in new[:self.p["max_children"] + 16]:
            self.hyps.append(h)
            self.created[h.op] += 1
        for h in self.hyps:                                    # reweight: every hypothesis on the same ledger
            h.logw = self.score(h)
        best = {}
        for h in self.hyps:                                    # one hypothesis per structure: the best-scoring
            key = h.key()
            if key not in best or h.logw > best[key].logw:
                best[key] = h
        self.pruned += len(self.hyps) - len(best)
        self.hyps = list(best.values())
        self._prune()
        self._track_map()

    def _prune(self):
        p = self.p
        self.hyps.sort(key=lambda h: -h.logw)
        top = self.hyps[0].logw
        kept, counts = [], {}
        for h in self.hyps:                      # reserve the best few of each structural signature (diversity)
            sig = h.signature()
            if counts.get(sig, 0) < p["per_signature"] and h.logw > top - 2 * p["prune_nats"]:
                kept.append(h)
                counts[sig] = counts.get(sig, 0) + 1
        ids = {h.hid for h in kept}
        for h in self.hyps:
            if len(kept) >= p["K"]:
                break
            if h.hid not in ids and h.logw > top - p["prune_nats"]:
                kept.append(h)
                ids.add(h.hid)
        self.pruned += len(self.hyps) - len(kept)
        self.hyps = sorted(kept, key=lambda h: -h.logw)

    def _track_map(self):
        best = self.hyps[0]
        if self.map_hid is not None and best.hid != self.map_hid:
            kind = "reweight" if best.born < (self.t or 0.0) else best.op
            self.lineage[kind] += 1
        if best.hid != self.map_hid:
            best.led_since = self.t
        self.map_hid = best.hid

    # ------------------------------------------------------------------ summaries
    def unresolved(self):
        w = np.sort(self.weights())[::-1]
        return bool(len(w) > 1 and w[0] / max(w[1], 1e-12) < self.p["unresolved_ratio"])

    def coverage(self, sensor, events, observed, cfg=None, min_weight=0.01):
        """Share of withheld event cells inside the support (posterior P(non-empty) > 0.5) of the MAP hypothesis, and
        of any hypothesis with weight > min_weight (amendment 5)."""
        hits = events & observed
        if not hits.any() or not self.hyps:
            return None
        _, posts = self.hypothesis_maps(sensor, cfg)
        support = (1.0 - posts[:, 0]) > .5
        w = self.weights()
        return {"cells": int(hits.sum()), "map": float(support[0][hits].mean()),
                "any": float(support[w > min_weight].any(0)[hits].mean()), "live": int((w > min_weight).sum())}

    def snapshot(self, top=5):
        w = self.weights()
        out = []
        for h, weight in list(zip(self.hyps, w))[:top]:
            surface = None
            if h.surf is not None:
                surface = {"altitude_m": float(h.surf[0]),
                           "altitude_provenance": "measured by sonar" if "sonar" in self.sensors else "inferred",
                           "bearing_span_deg": [float(h.surf[2]), float(h.surf[3])],
                           "top_band": surface_band(h.surf, self.cfg, self.p["link"]),
                           "band_deviation_from_link": float(h.surf[5]),
                           "band_provenance": "measured by camera" if "camera" in self.sensors else "inferred"}
            out.append({"hid": h.hid, "parent": h.parent, "op": h.op, "born": h.born, "weight": float(weight),
                        "surface": surface,
                        "objects": [{"id": int(i), "bearing_deg": float(o[0]), "range_m": float(np.exp(o[1])),
                                     "bands_uncalibrated": [float(o[2]), float(o[3])],
                                     "velocity_deg_s": float(o[4])} for i, o in zip(h.oid, h.objs)],
                        "unknown_sectors": np.flatnonzero(h.unk).tolist()})
        return {"t": self.t, "hypotheses": out, "count": len(self.hyps), "unresolved": self.unresolved(),
                "lineage": dict(self.lineage), "created": dict(self.created), "pruned": self.pruned}


# ----------------------------------------------------------------------------- baseline: rotated persistence

class Persistence:
    """Rotated persistence: each sensor's last observation, rotated by the compass since it was made (whole
    0.5-degree sub-sector shifts), with fitted flip rates: P(event) = eps0 + (1 - eps0 - eps1) * rotated. Cells without
    a previous observation (rotated in from outside the view, or beyond the previous ping's range) get the sensor's
    fitted base rate. No memory beyond the last observation, no structure, no cross-modal path."""

    def __init__(self, emissions, flips, sensors=("sonar", "camera")):
        self.em = emissions
        self.flips = flips
        self.sensors = tuple(sensors)
        self.last = {"sonar": None, "camera": None}
        self.known = {"sonar": None, "camera": None}
        self.acc = {"sonar": 0.0, "camera": 0.0}
        self.heading = None
        self.t = None
        self.cfg = {"mode": 1, "gain": 100.0, "pitch": 0.0, "tilt": 0.0, "last_bin": R - 1}

    def copy(self):
        return copy_sharing_emissions(self)

    def advance(self, t, heading_deg):
        rotation = 0.0 if self.heading is None else float(heading_deg - self.heading)
        self.heading, self.t = heading_deg, t
        for sensor in ("sonar", "camera"):
            self.acc[sensor] -= rotation

    def _base(self, sensor, cfg):
        return base_map(self.em, sensor, cfg)

    def predict(self, sensor, cfg=None):
        cfg = {**self.cfg, **(cfg or {})}
        base = self._base(sensor, cfg)
        if self.last[sensor] is None or sensor not in self.sensors:
            return np.array(base)
        k = int(np.round(self.acc[sensor] / FINE_WIDTH))
        m = shift_rows(self.last[sensor], k).reshape(S, FINE, -1).mean(1)
        known = shift_rows(self.known[sensor], k).reshape(S, FINE, -1).mean(1)
        eps0 = np.array(self.flips[sensor]["eps0"])[None, :]
        eps1 = np.array(self.flips[sensor]["eps1"])[None, :]
        return np.clip(known * eps0 + (1 - eps0 - eps1) * m + (1 - known) * base, 1e-4, 1 - 1e-4)

    def observe_sonar(self, events, observed, cfg):
        if "sonar" not in self.sensors:
            return
        self.cfg.update({k: cfg[k] for k in ("mode", "gain", "pitch", "last_bin") if k in cfg})
        self.last["sonar"] = np.repeat((events & observed).astype(float), FINE, axis=0)
        self.known["sonar"] = np.repeat(observed.astype(float), FINE, axis=0)
        self.acc["sonar"] = 0.0

    def observe_camera(self, events, cfg):
        if "camera" not in self.sensors:
            return
        self.cfg.update({k: cfg[k] for k in ("tilt", "pitch") if k in cfg})
        self.last["camera"] = np.repeat(events.astype(float), FINE, axis=0)
        self.known["camera"] = np.ones((S * FINE, B))
        self.acc["camera"] = 0.0


# ----------------------------------------------------------------------------- baseline: the base rate

def base_map(emissions, sensor, cfg):
    """The fitted marginal event rate per cell (the classes' rates weighted by their priors)."""
    rates, priors = emissions.sonar(cfg["mode"], cfg["gain"]) if sensor == "sonar" else emissions.camera()
    return np.broadcast_to((rates * priors).sum(0), (S, R if sensor == "sonar" else B))


class BaseRate:
    """The fitted base rate of each cell, whatever was observed (no memory, no structure)."""

    def __init__(self, emissions):
        self.em = emissions
        self.cfg = {"mode": 1, "gain": 100.0, "pitch": 0.0, "tilt": 0.0, "last_bin": R - 1}

    def copy(self):
        return copy_sharing_emissions(self)

    def advance(self, t, heading_deg):
        pass

    def predict(self, sensor, cfg=None):
        return np.array(base_map(self.em, sensor, {**self.cfg, **(cfg or {})}))

    def observe_sonar(self, events, observed, cfg):
        self.cfg.update({k: cfg[k] for k in ("mode", "gain") if k in cfg})

    def observe_camera(self, events, cfg):
        pass


# ----------------------------------------------------------------------------- baseline: late fusion

class LateFusion:
    """Simple late fusion: a sonar-only and a camera-only belief, each updated by its own sensor alone, fused at the
    output as independent evidence about each cell: logit p = logit p_sonar_belief + logit p_camera_belief - logit
    base. There is no shared state, so neither sensor revises the other's belief."""

    def __init__(self, emissions, params=None):
        self.em = emissions
        self.parts = {"sonar": Engine(emissions, params, sensors=("sonar",)),
                      "camera": Engine(emissions, params, sensors=("camera",))}
        self.cfg = {"mode": 1, "gain": 100.0, "pitch": 0.0, "tilt": 0.0, "last_bin": R - 1}

    def copy(self):
        em, self.em = self.em, None
        parts, self.parts = self.parts, None
        try:
            out = copy.deepcopy(self)
        finally:
            self.em, self.parts = em, parts
        out.em = em
        out.parts = {k: v.copy() for k, v in parts.items()}
        return out

    def advance(self, t, heading_deg):
        for part in self.parts.values():
            part.advance(t, heading_deg)

    def predict(self, sensor, cfg=None):
        cfg = {**self.cfg, **(cfg or {})}
        logit = lambda x: np.log(x) - np.log1p(-x)
        a = np.clip(self.parts["sonar"].predict(sensor, cfg), 1e-6, 1 - 1e-6)
        b = np.clip(self.parts["camera"].predict(sensor, cfg), 1e-6, 1 - 1e-6)
        base = np.clip(np.array(base_map(self.em, sensor, cfg)), 1e-6, 1 - 1e-6)
        return 1.0 / (1.0 + np.exp(-(logit(a) + logit(b) - logit(base))))

    def observe_sonar(self, events, observed, cfg):
        self.cfg.update({k: cfg[k] for k in ("mode", "gain", "pitch", "last_bin") if k in cfg})
        self.parts["sonar"].observe_sonar(events, observed, cfg)

    def observe_camera(self, events, cfg):
        self.cfg.update({k: cfg[k] for k in ("tilt", "pitch") if k in cfg})
        self.parts["camera"].observe_camera(events, cfg)


# ----------------------------------------------------------------------------- helpers

def copy_sharing_emissions(obj):
    """A deep copy of a belief that shares its (read-only) fitted emissions instead of copying them."""
    em, obj.em = obj.em, None
    try:
        out = copy.deepcopy(obj)
    finally:
        obj.em = em
    out.em = em
    return out


def shift_rows(array, k):
    """Shift an array along axis 0 by k whole rows; rows shifted in from outside are zero (False)."""
    if k == 0:
        return array
    out = np.zeros_like(array)
    if abs(k) >= len(array):
        return out
    if k > 0:
        out[k:] = array[:-k]
    else:
        out[:k] = array[-k:]
    return out


def shift_sectors(array, shift_deg):
    """Shift an array along its sector axis (axis 0) by shift_deg degrees with linear interpolation; cells shifted in
    from outside the field of view are empty (zero)."""
    k = shift_deg / SECTOR_WIDTH
    base = np.arange(S) - k
    lo = np.floor(base).astype(int)
    frac = base - lo
    out = np.zeros(array.shape, float)
    for weight, idx in ((1 - frac, lo), (frac, lo + 1)):
        ok = (idx >= 0) & (idx < S)
        out[ok] += weight[ok].reshape(-1, *([1] * (array.ndim - 1))) * array[idx[ok]]
    return out


def shift_sectors_max(array, shift_deg):
    k = int(np.round(shift_deg / SECTOR_WIDTH))
    out = np.full_like(array, -np.inf)
    if k == 0:
        return array.copy()
    if abs(k) >= S:
        return out
    if k > 0:
        out[k:] = array[:S - k]
    else:
        out[:k] = array[-k:]
    return out


def is_compact(cells, max_cells=8, max_sectors=3):
    """A compact-object candidate: few cells spanning few sectors (larger residuals are extended or unexplained)."""
    return len(cells) <= max_cells and np.ptp(cells[:, 0]) + 1 <= max_sectors


def components(mask):
    """Connected components (8-connectivity) of a 2-D boolean mask, largest first, as arrays of (row, col)."""
    seen = np.zeros_like(mask, bool)
    out = []
    rows, cols = mask.shape
    for start in zip(*np.nonzero(mask)):
        if seen[start]:
            continue
        stack, cells = [start], []
        seen[start] = True
        while stack:
            r, c = stack.pop()
            cells.append((r, c))
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    rr, cc = r + dr, c + dc
                    if 0 <= rr < rows and 0 <= cc < cols and mask[rr, cc] and not seen[rr, cc]:
                        seen[rr, cc] = True
                        stack.append((rr, cc))
        out.append(np.array(cells))
    return sorted(out, key=len, reverse=True)
