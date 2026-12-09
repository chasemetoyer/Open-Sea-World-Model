"""RealSea camera observation model (Stage 10.2): model C1, the camera counterpart of the sonar's A1.

There is no ground truth for which camera cells hold visible structure, so C1, like A1, is identified from the camera's
own persistence: over short windows of consecutive frames with little rotation (compass), a cell either holds
structure, and reports a texture event with probability p_d, or it does not, and reports one with probability p_fa.
Each elevation band gets a two-component binomial mixture fitted by EM, giving p_d, p_fa and the occupancy prior pi per
band: the per-cell camera emission of the world model.

Also here: the rotated-persistence baseline's flip rates for either sensor, fitted on the same data.

C2 (DECISIONS.md D11), which the world model uses, is the camera counterpart of the sonar's A2: K = 3 latent classes
per cell (empty, weak, strong) with per-band rates and priors, fitted by EM on the same windows. C1 is the K = 2 case and
is kept in the same form, so its numbers replay.

The frozen DINOv2 head (plan, realsea_camera) is not part of this first prototype's evidence path; see the report.
"""
import numpy as np

from src import realsea_data as D
from src import realsea_sonar as SON

WINDOW = 6                  # frames per window (about 0.64 s)
MAX_ROTATION_DEG = 1.0      # compass range within a window
MAX_GAP_S = 0.25
MIN_WINDOWS = 200


def window_counts(events, t, heading, window=WINDOW, max_rotation=MAX_ROTATION_DEG, max_gap=MAX_GAP_S):
    """Event counts (S x B) over non-overlapping windows of consecutive frames with little rotation and no gap."""
    out = []
    for start in range(0, len(t) - window + 1, window):
        sl = slice(start, start + window)
        if np.max(np.diff(t[sl])) > max_gap or np.ptp(heading[sl]) > max_rotation:
            continue
        out.append(events[sl].sum(0))
    return out


def fit_c1(sequences, window=WINDOW):
    """sequences: list of (events F x S x B bool, t (F,), heading (F,) unwrapped degrees)."""
    store = [[] for _ in range(D.N_BANDS)]
    for events, t, heading in sequences:
        for counts in window_counts(events, t, heading, window):
            for b in range(D.N_BANDS):
                store[b].extend(counts[:, b].tolist())
    out = {"window": window, "p_fa": [], "p_d": [], "pi": [], "windows": []}
    pooled = [c for band in store for c in band]
    fallback = SON.fit_binomial_mixture(pooled, window)
    for b in range(D.N_BANDS):
        fit = SON.fit_binomial_mixture(store[b], window) if len(store[b]) >= MIN_WINDOWS else fallback
        out["p_fa"].append(fit[0])
        out["p_d"].append(fit[1])
        out["pi"].append(fit[2])
        out["windows"].append(len(store[b]))
    return out


def fit_flip_rates(previous, current, known):
    """Rotated-persistence flip rates per column (range bin or band): eps0 = P(event | no event before), eps1 =
    P(no event | event before). previous: shifted previous maps in [0, 1]; current: events; known: cells with a
    previous observation. Arrays N x S x C."""
    before = previous >= .5
    eps0, eps1 = [], []
    for col in range(current.shape[-1]):
        k = known[..., col]
        b, c = before[..., col][k], current[..., col][k]
        eps0.append(float((c & ~b).sum() / max((~b).sum(), 1)))
        eps1.append(float((~c & b).sum() / max(b.sum(), 1)))
    return {"eps0": np.clip(eps0, 1e-4, .5).tolist(), "eps1": np.clip(eps1, 1e-4, .5).tolist()}


def window_starts(t, heading, window=WINDOW, max_rotation=MAX_ROTATION_DEG, max_gap=MAX_GAP_S):
    """ok[i]: frames i .. i+window-1 have no gap over max_gap and a compass range within max_rotation."""
    return SON.window_starts(t, heading, (), window, max_rotation, max_gap)


def fit_c2(sequences, k=SON.K_CLASSES, window=WINDOW):
    """sequences: list of (events F x S x B bool, t (F,), heading (F,) unwrapped degrees). Per band: K class rates and
    priors."""
    seq = [(events, np.ones_like(events, bool), window_starts(t, heading, window), np.array(["camera"] * len(t)))
           for events, t, heading in sequences]
    entry = SON.collect(seq, window).get("camera") or SON.empty_entry(D.N_BANDS, window)
    return {"format": "classes", "K": k, "window": window, **SON._jsonable(SON.fit_classes(entry, window, k))}


def emission(model):
    """(rates, priors), each K x bands; a C1 model in the same form (rates (p_fa, p_d), priors (1 - pi, pi))."""
    return SON.class_arrays(model, model)
