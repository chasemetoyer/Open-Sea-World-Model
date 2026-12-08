"""Integrated Stages 9.3-9.8: known sensor models for explicit world hypotheses (prior-free likelihoods).

Holds no seed literal. The campaign's seeds are in experiments/stage_9_integrated_train.py and
experiments/stage_9_integrated.py.

**Sonar** (`SonarEngine`, `SonarTable`):
- Exact first hits of every fine ray for any batch of occupancies. The per-pose crossing tables use the slab arithmetic
  of src/underwater_sonar.py `first_hits` element for element, and ties go to the lowest flat pixel index, as there.
- Acoustic region codes per pixel (outside, observed, lit, mixed, shadow), computed from the first hits exactly as
  src/underwater_sonar.py `render_sonar` builds its truth and src/underwater_sonar_perception.py `acoustic_regions`
  codes it. For the true occupancy the codes equal `acoustic_regions(truth)` bit for bit (unit-tested).
- The observation is the public max channel of the sonar features (the channel the frozen Stage 8.3 reader thresholds),
  binned (`INTENSITY_EDGES`). The likelihood is a table P(bin | region, range band), fitted on training episodes only,
  one table per pose. Pixels are treated as independent given the regions; the sonar temperature (fitted on validation)
  absorbs the remaining spatial correlation.
- Why not the reader's classes: the reader labels each pixel by the nearest detection along its line of sight, so a
  single false detection turns the rest of the ray "behind". Per-pixel class likelihoods counted that one event dozens
  of times, and on development smoke pairs wrong shapes beat the truth by up to 2000 nats. The raw intensity also
  carries the shadow (no floor return), which the detection threshold discards.
- A hypothesis enters only through its first hits. Two occupancies with the same first hits in every ping get the same
  codes, so exact sonar metamers get bit-identical likelihoods.

**Camera** (`CameraModel`): the 7.1-v2 image formation is linear in three radiances once the occupancy and the blur
are fixed:

    I = blur(o' a + g' b + s c) + noise,    o' = occupancy on valid pixels, s = strip = not valid, g' = 1 - o' - s

with a, b, c the object, background and occluder radiances (RGB; the object's colour and depth are constant). The strip
comes from the public validity mask and is composited before the blur, as in the renderer, so occupancy under the strip
never reaches the prediction: exact camera metamers get bit-identical likelihoods. Per hypothesis the radiances are
profiled by least squares, the blur sigma over a grid derived from the training-optics range only, and the noise
variance with a floor (fitted on validation). Both likelihoods read public inputs and the hypothesis only.
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import torch

from src.underwater_sonar import PIXEL_SIZE, RESOLUTION, SonarConfig, _sub_points, fan_geometry, world_to_polar
from src.underwater_sonar_perception import LIT, MIXED, OBSERVED, OUTSIDE, REGION_NAMES, SHADOW

PIXELS = RESOLUTION * RESOLUTION
SUB_PER_PIXEL = 16
RANGE_BANDS = 6                  # equal sixths of the range window, by pixel-centre range
# Blur sigma grid: the training optics draw scattering U[0.8, 1.6] x turbidity U[0, 1.5], so sigma lies in [0, 2.4].
SIGMA_GRID = tuple(float(s) for s in np.round(np.linspace(0., 2.4, 9), 6))


# ----------------------------------------------------------------------------- sonar geometry

def _slab(origin, direction, low, high):
    """The slab arithmetic of src/underwater_sonar.py first_hits, unchanged."""
    d = direction[:, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        t_low, t_high = (low[None] - origin) / d, (high[None] - origin) / d
    near, far = np.minimum(t_low, t_high), np.maximum(t_low, t_high)
    parallel = d == 0
    inside = (low[None] <= origin) & (origin < high[None])
    near = np.where(parallel, np.where(inside, -np.inf, np.inf), near)
    far = np.where(parallel, np.where(inside, np.inf, -np.inf), far)
    return near, far


class SonarEngine:
    """Exact acoustic geometry of arbitrary occupancies at one pose (config and pose only; never a scene)."""

    def __init__(self, pose, config=SonarConfig()):
        geometry = fan_geometry(config, pose)
        self.pose, self.config = pose, config
        directions = geometry.directions
        self.rays = len(directions)
        rows, cols = np.divmod(np.arange(PIXELS), RESOLUTION)
        x0, x1 = cols * PIXEL_SIZE, (cols + 1) * PIXEL_SIZE
        y0, y1 = rows * PIXEL_SIZE, (rows + 1) * PIXEL_SIZE
        near_x, far_x = _slab(pose.x, directions[:, 0], x0, x1)
        near_y, far_y = _slab(pose.y, directions[:, 1], y0, y1)
        enter, leave = np.maximum(near_x, near_y), np.minimum(far_x, far_y)
        if ((enter < 0) & (leave > 0)).any():
            raise ValueError("the sonar lies inside the tile")
        crossed = (enter < leave) & (leave > 0)                       # [rays, pixels]
        length = int(crossed.sum(1).max())
        self.order = np.full((self.rays, length), PIXELS, dtype=np.int64)   # PIXELS = an always-empty pad pixel
        self.dist = np.full((self.rays, length), np.inf)
        for j in range(self.rays):
            idx = np.nonzero(crossed[j])[0]
            d = enter[j, idx]
            o = np.lexsort((idx, d))                                  # by entry distance, ties by flat index
            self.order[j, :len(idx)], self.dist[j, :len(idx)] = idx[o], d[o]
        self.crossing = np.ascontiguousarray(crossed.T)              # [pixels, rays]
        sub_rng, sub_ray, sub_in_fan = _sub_points(geometry, pose)
        window = sub_in_fan & (sub_rng >= config.min_range) & (sub_rng < config.max_range)
        self.window_fraction = window.reshape(RESOLUTION, 4, RESOLUTION, 4).mean((1, 3))
        side = RESOLUTION * 4
        sub_rows, sub_cols = np.divmod(np.arange(side * side), side)
        sub_pixel = (sub_rows // 4) * RESOLUTION + sub_cols // 4
        keep = window.ravel()
        ray, rng, pixel = sub_ray.ravel()[keep], sub_rng.ravel()[keep], sub_pixel[keep]
        by_ray = np.argsort(ray, kind="stable")
        self.sub_ray, self.sub_rng, self.sub_pixel = ray[by_ray], rng[by_ray], pixel[by_ray]
        self.ray_start = np.searchsorted(self.sub_ray, np.arange(self.rays + 1))
        self.window_count = np.bincount(self.sub_pixel, minlength=PIXELS)
        self.outside = (self.window_fraction < 1).ravel()
        x = (np.arange(RESOLUTION) + .5) * PIXEL_SIZE
        cx, cy = np.meshgrid(x, x)
        centre_range, _ = world_to_polar(cx, cy, pose)
        width = (config.max_range - config.min_range) / RANGE_BANDS
        self.band = np.clip(np.floor((centre_range - config.min_range) / width), 0, RANGE_BANDS - 1).astype(np.int64)

    def first_hits(self, occupancy, rays=None):
        """(range [N, R] float64, +inf where none; hit pixel [N, R] flat index, -1 where none) for the rays `rays`."""
        occupancy = np.asarray(occupancy, dtype=bool)
        n = len(occupancy)
        flat = np.concatenate([occupancy.reshape(n, PIXELS), np.zeros((n, 1), dtype=bool)], 1)
        order = self.order if rays is None else self.order[rays]
        dist = self.dist if rays is None else self.dist[rays]
        gathered = flat[:, order]                                     # [N, R, L]
        found = gathered.any(-1)
        first = gathered.argmax(-1)
        lanes = np.arange(len(order))[None]
        rng = np.where(found, dist[lanes, first], np.inf)
        pixel = np.where(found, order[lanes, first], -1)
        return rng, pixel

    def regions(self, occupancy, chunk=256):
        """[N, 64, 64] int8 region codes into REGION_NAMES of a batch of occupancies [N, 64, 64]."""
        occupancy = np.asarray(occupancy, dtype=bool)
        out = np.empty((len(occupancy), RESOLUTION, RESOLUTION), dtype=np.int8)
        for start in range(0, len(occupancy), chunk):
            out[start:start + chunk] = self._regions(occupancy[start:start + chunk])
        return out

    def _regions(self, occupancy):
        n = len(occupancy)
        flat = occupancy.reshape(n, PIXELS)
        lit_count = np.broadcast_to(self.window_count, (n, PIXELS)).copy()
        observed = np.zeros((n, PIXELS), dtype=bool)
        union = flat.any(0)
        rays = np.nonzero(self.crossing[union].any(0))[0] if union.any() else np.zeros(0, dtype=np.int64)
        if len(rays):
            rng, pixel = self.first_hits(occupancy, rays)
            starts, stops = self.ray_start[rays], self.ray_start[rays + 1]
            counts = stops - starts
            lane = np.repeat(np.arange(len(rays)), counts)
            sub = np.repeat(starts - np.concatenate([[0], np.cumsum(counts)[:-1]]), counts) + np.arange(counts.sum())
            shadow = self.sub_rng[sub][None] >= rng[:, lane]           # window sub-points not lit
            flat_index = (np.arange(n)[:, None] * PIXELS + self.sub_pixel[sub][None])[shadow]
            lit_count -= np.bincount(flat_index, minlength=n * PIXELS).reshape(n, PIXELS)
            imaged = np.isfinite(rng) & (rng >= self.config.min_range) & (rng < self.config.max_range)
            hit_n, hit_lane = np.nonzero(imaged)
            observed[hit_n, pixel[hit_n, hit_lane]] = True
        codes = np.full((n, PIXELS), SHADOW, dtype=np.int8)
        codes[lit_count > 0] = MIXED
        codes[lit_count >= SUB_PER_PIXEL] = LIT
        codes[observed] = OBSERVED
        codes[:, self.outside] = OUTSIDE
        return codes.reshape(n, RESOLUTION, RESOLUTION)


@lru_cache(maxsize=8)
def sonar_engine(pose, config=SonarConfig()):
    return SonarEngine(pose, config)


# ----------------------------------------------------------------------------- the sonar likelihood

# Max-channel intensity bins: bin 0 is an exact zero (no return at all), then equal-width bins of 0.05 up to 0.95 and one
# open bin above. Fixed by design, not fitted.
INTENSITY_EDGES = (1e-6,) + tuple(float(x) for x in np.round(np.arange(.05, .951, .05), 6))
INTENSITY_BINS = len(INTENSITY_EDGES) + 1


def intensity_bins(features):
    """[T, 64, 64] int8 bin of each pixel's max channel (public sonar features [T, 64, 64, 3])."""
    return np.digitize(np.asarray(features)[..., 1], INTENSITY_EDGES, right=True).astype(np.int8)


@dataclass(frozen=True)
class SonarTable:
    """log P(max-channel intensity bin | region, range band) at one pose: log_p [bands, regions, bins]."""
    log_p: np.ndarray

    def fit_z(self, band, codes, bins):
        """Goodness of fit of one ping under one hypothesis: (log-likelihood of the observed bins - its expectation) /
        its standard deviation, pixels independent given the regions. band, codes and bins are [64, 64]."""
        log_p = self.log_p[band.ravel(), np.asarray(codes, dtype=np.int64).ravel()]           # [pixels, bins]
        p = np.exp(log_p)
        ll = log_p[np.arange(PIXELS), np.asarray(bins, dtype=np.int64).ravel()].sum()
        mean = (p * log_p).sum(1)
        variance = (p * log_p ** 2).sum(1) - mean ** 2
        return float((ll - mean.sum()) / np.sqrt(max(variance.sum(), 1e-12)))

    def bhattacharyya(self):
        """[bands, regions, regions] Bhattacharyya distance between the bin distributions of two regions in a band."""
        root = np.exp(.5 * self.log_p)
        return -np.log(np.clip(np.einsum("brk,bqk->brq", root, root), 1e-300, 1.))

    def ping_matrix(self, band, bins):
        """[T, pixels, regions] log P(the observed bin | region) of every pixel of every ping."""
        t = len(bins)
        b = np.broadcast_to(band.reshape(1, PIXELS, 1), (t, PIXELS, 1))
        c = np.asarray(bins, dtype=np.int64).reshape(t, PIXELS, 1)
        r = np.arange(len(REGION_NAMES)).reshape(1, 1, -1)
        return self.log_p[b, r, c]


def fit_sonar_table(bins, regions, band, smoothing=1.):
    """Counts of (band, region, bin) over the given (training) pings [..., 64, 64], Laplace-smoothed. Returns (table,
    raw counts)."""
    shape = (RANGE_BANDS, len(REGION_NAMES), INTENSITY_BINS)
    b = np.broadcast_to(band.reshape((1,) * (np.ndim(regions) - 2) + (RESOLUTION, RESOLUTION)), np.shape(regions))
    flat = np.ravel_multi_index((b.ravel(), np.asarray(regions, dtype=np.int64).ravel(),
                                 np.asarray(bins, dtype=np.int64).ravel()), shape)
    counts = np.bincount(flat, minlength=int(np.prod(shape))).reshape(shape).astype(np.float64)
    smoothed = counts + smoothing
    return SonarTable(np.log(smoothed / smoothed.sum(-1, keepdims=True))), counts


def sonar_loglik(codes, matrix):
    """[N] summed log P(observed bin | region) of hypotheses' codes [N, 64, 64] against one ping's matrix."""
    codes = np.asarray(codes, dtype=np.int64).reshape(len(codes), PIXELS)
    return matrix[np.arange(PIXELS)[None], codes].sum(1)


# ----------------------------------------------------------------------------- the camera likelihood

def blur_operator(sigma, n=RESOLUTION):
    """[n, n] float64 matrix of the renderer's 1-D blur (src/underwater_environment.py `_blur`): the finite normalized
    Gaussian kernel with edge padding folded in, so blur(image) = M @ image @ M.T exactly up to rounding."""
    if sigma <= 0:
        return np.eye(n)
    radius = int(np.ceil(3 * sigma))
    x = np.arange(-radius, radius + 1)
    kernel = np.exp(-.5 * (x / sigma) ** 2)
    kernel /= kernel.sum()
    out = np.zeros((n, n))
    for i in range(n):
        np.add.at(out[i], np.clip(i + x, 0, n - 1), kernel)
    return out


class CameraModel:
    """Sufficient statistics and profiled log-likelihoods of hypotheses under the linear camera model."""

    def __init__(self, sigmas=SIGMA_GRID):
        self.sigmas = tuple(sigmas)
        self.ops = torch.from_numpy(np.stack([blur_operator(s) for s in self.sigmas]))      # [S, 64, 64] float64
        self.ops_t = self.ops.transpose(1, 2).contiguous()

    def blur(self, images):
        """[M, 64, 64] tensor -> [M, S, 64, 64] float64: every grid sigma, edge padding (as the renderer's _blur)."""
        x = images.double()[:, None]
        return torch.matmul(torch.matmul(self.ops[None], x), self.ops_t[None])

    def frame_statics(self, frame, mask):
        """Hypothesis-independent sums of one frame: dict of [S] / [S, 3] float64 arrays."""
        mask = np.asarray(mask, dtype=bool)
        v = torch.from_numpy(mask.astype(np.float64))
        y = torch.from_numpy(np.asarray(frame, dtype=np.float64)).permute(2, 0, 1)      # [3, 64, 64]
        xs = self.blur(torch.from_numpy((~mask).astype(np.float64))[None])[0]          # [S, 64, 64]
        xs_v = xs * v
        yv = y * v
        return {"n": float(mask.sum()), "ss": (xs_v * xs).sum((1, 2)).numpy(), "s": xs_v.sum((1, 2)).numpy(),
                "sy": torch.einsum("shw,chw->sc", xs_v, yv).numpy(), "y": yv.sum((1, 2)).numpy(),
                "yy": float((yv * yv).sum())}

    def frame_stats(self, occupancy, mask, frame, chunk=128):
        """[N, S, 6] hypothesis sums of one frame: sum over valid pixels of xo^2, xo, xo*xs, xo*y (RGB).

        Only occupancy on valid pixels enters (o' = occupancy AND mask), so hypotheses that differ only under the strip
        get identical sums. Each row is computed independently of the others in its batch.
        """
        occupancy = np.asarray(occupancy, dtype=bool)
        mask = np.asarray(mask, dtype=bool)
        out = np.zeros((len(occupancy), len(self.sigmas), 6))
        if not mask.any() or not len(occupancy):
            return out
        v = torch.from_numpy(mask.astype(np.float64))
        y = torch.from_numpy(np.asarray(frame, dtype=np.float64)).permute(2, 0, 1) * v
        xs = self.blur(torch.from_numpy((~mask).astype(np.float64))[None])[0] * v
        for start in range(0, len(occupancy), chunk):
            o = torch.from_numpy((occupancy[start:start + chunk] & mask).astype(np.float64))
            xo = self.blur(o)                                                          # [n, S, 64, 64]
            xov = xo * v
            stats = torch.stack([(xov * xo).sum((2, 3)), xov.sum((2, 3)), (xov * xs[None]).sum((2, 3))], -1)
            oy = torch.einsum("nshw,chw->nsc", xov, y)
            out[start:start + chunk] = torch.cat([stats, oy], -1).numpy()
        return out


def camera_design(stats, statics):
    """(gram [N, S, 3, 3], h [N, S, 3 regressors, 3 channels]) of the least-squares radiance fit from summed stats and
    statics. Regressors: xo (object), xg = 1 - xo - xs (background), xs (strip)."""
    n = statics["n"]
    s_oo, s_o, s_os = stats[..., 0], stats[..., 1], stats[..., 2]
    s_oy = stats[..., 3:]                                                  # [N, S, 3]
    ss, s, sy, y = statics["ss"][None], statics["s"][None], statics["sy"][None], statics["y"][None, None]
    g_og = s_o - s_oo - s_os
    g_sg = s - s_os - ss
    g_gg = n - 2 * s_o - 2 * s + s_oo + 2 * s_os + ss
    gram = np.stack([np.stack([s_oo, g_og, s_os], -1), np.stack([g_og, g_gg, g_sg], -1),
                     np.stack([s_os, g_sg, np.broadcast_to(ss, s_oo.shape)], -1)], -2)      # [N, S, 3, 3]
    h = np.stack([s_oy, y - s_oy - sy, np.broadcast_to(sy, s_oy.shape)], -2)              # [N, S, 3, 3]
    return gram, h


def camera_fit(stats, statics, floor):
    """(log-likelihood [N, S], radiances [N, S, 3, 3], residual mean square [N, S]) of every sigma."""
    n = statics["n"]
    gram, h = camera_design(stats, statics)
    ridge = 1e-9 * max(n, 1.) * np.eye(3)
    beta = np.linalg.solve(gram + ridge, h)
    rss = statics["yy"] - (h * beta).sum((-2, -1))
    count = 3 * n
    variance = np.maximum(rss / count, floor ** 2)
    return -.5 * count * np.log(variance), beta, variance


def camera_loglik(stats, statics, floor):
    """Profiled log-likelihood [N] and the chosen sigma index [N] from cumulative sums.

    stats [N, S, 6] (hypothesis sums) and statics (the frame_statics dict summed over the same frames). Per channel the
    radiances are least squares; the noise variance is RSS / n with a floor; the blur sigma maximizes the concentrated
    likelihood.
    """
    if statics["n"] <= 0:
        return np.zeros(len(stats)), np.zeros(len(stats), dtype=np.int64)
    ll, _, _ = camera_fit(stats, statics, floor)
    best = ll.argmax(1)
    return ll[np.arange(len(ll)), best], best


def camera_frame_log_ratio(rest_stats, rest_statics, frame_stats, frame_statics, floor):
    """Cross-consistency of one frame under one hypothesis: log(frame residual mean square / the hypothesis's residual
    mean square on its other frames), both at the radiances and sigma fitted on the other frames. stats are [S, 6]."""
    if rest_statics is None or rest_statics["n"] <= 0 or frame_statics["n"] <= 0:
        return 0.
    ll, beta, variance = camera_fit(rest_stats[None], rest_statics, floor)
    s = int(ll[0].argmax())
    gram, h = camera_design(frame_stats[None], frame_statics)
    b = beta[0, s]
    rss = frame_statics["yy"] - 2 * (h[0, s] * b).sum() + np.einsum("rc,rq,qc->", b, gram[0, s], b)
    frame_ms = max(rss / (3 * frame_statics["n"]), floor ** 2)
    return float(np.log(frame_ms / variance[0, s]))


def add_statics(a, b):
    """Sum of two frame_statics dicts (None is the empty sum)."""
    if a is None:
        return {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in b.items()}
    return {k: a[k] + b[k] for k in a}
