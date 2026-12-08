"""Integrated Stages 9.3-9.8: adaptive sensory arbitration (9.3), fault injection and the reliability model.

Holds no seed literal and makes no random draws of its own: fault draws take a numpy Generator from the caller (the
campaign's fault seeds are in experiments/stage_9_integrated_train.py and experiments/stage_9_integrated.py).

**Faults** (`inject_faults`, EVALUATOR-SIDE: they build a test or training scenario and may read the latent episode).
Each acts on one frame or ping of the public observations:
- camera_frozen: the frame and its validity mask repeat the previous frame's (a stuck camera)
- sonar_dropout: the display image is all zero while the ping still reports coverage (a silent dropout)
- sonar_burst: the ping is re-rendered with a burst of false returns (false_returns_per_ping = the fault's rate; the
  frozen renderer is called unchanged and the ping is spliced in)
- sonar_gain: the display level shifts by the fault's gain in dB (display = level / dynamic range, clipped to [0, 1])

**Features** (public only; `camera_features`, `sonar_features_of_ping`). Per arriving frame or ping:
- self-consistency: the mean absolute change from the previous present frame or ping (log); for the sonar also the
  echo energy (log mean of the max channel on covered pixels) and the share of covered pixels above the reader's
  detection threshold
- cross-consistency: a goodness-of-fit z of the observation under the belief's current best hypothesis (computed by
  the belief engine; 0 when the belief holds no hypothesis yet). Sonar: (log-likelihood of the ping's intensity bins -
  its expectation) / its standard deviation, pixels independent given the regions. Camera: the log ratio of the frame's
  residual mean square to the hypothesis's residual mean square on its other frames.

**The reliability model** (`ReliabilityModel`): one logistic regression per sensor on those features, fitted by
iteratively reweighted least squares on training episodes with injected faults. Reliability = 1 - P(fault). The belief
engine weights the observation's likelihood terms by it (a power likelihood). **Trivial references** (exact frame
equality, near-zero echo energy) are reported beside the learned detector.
"""
from dataclasses import dataclass, replace

import numpy as np

from src.underwater_sonar import ACOUSTIC_CONDITIONS, render_sonar

FAULT_TYPES = ("camera_frozen", "sonar_dropout", "sonar_burst", "sonar_gain")
CAMERA_FAULTS = ("camera_frozen",)
SONAR_FAULTS = ("sonar_dropout", "sonar_burst", "sonar_gain")
DETECTION_THRESHOLD = .55              # the frozen Stage 8.3 reader's threshold (results/stage_8_3 memory_fit.json)
CAMERA_FEATURES = ("log_change", "fit_log_ratio")
SONAR_FEATURES = ("log_energy", "bright_share", "log_change", "fit_z")
NEAR_ZERO_ENERGY = .01                 # the trivial sonar reference: mean max channel below this is a dropout


# ----------------------------------------------------------------------------- fault injection (evaluator-side)

@dataclass(frozen=True)
class FaultRanges:
    """Parameter ranges of the faults: gain magnitude in dB (sign drawn separately) and burst rate."""
    gain_db: tuple
    burst_rate: tuple


TRAINING_FAULTS = FaultRanges(gain_db=(6., 12.), burst_rate=(20., 40.))
TEST_FAULTS = FaultRanges(gain_db=(3., 20.), burst_rate=(10., 64.))     # wider than training, both ways


def draw_faults(rng, steps, kinds, count, ranges):
    """[(kind, frame, parameter)] of `count` faults on distinct frames >= 1, kinds drawn uniformly from `kinds`."""
    frames = np.sort(rng.choice(np.arange(1, steps), size=count, replace=False))
    out = []
    for t in frames:
        kind = kinds[int(rng.integers(len(kinds)))]
        if kind == "sonar_gain":
            parameter = float(rng.choice((-1., 1.)) * rng.uniform(*ranges.gain_db))
        elif kind == "sonar_burst":
            parameter = float(rng.uniform(*ranges.burst_rate))
        else:
            parameter = 0.
        out.append((kind, int(t), parameter))
    return out


def in_training_range(kind, parameter):
    """Whether a fault's parameter lies inside the training ranges (frozen and dropout faults have none)."""
    if kind == "sonar_gain":
        return TRAINING_FAULTS.gain_db[0] <= abs(parameter) <= TRAINING_FAULTS.gain_db[1]
    if kind == "sonar_burst":
        return TRAINING_FAULTS.burst_rate[0] <= parameter <= TRAINING_FAULTS.burst_rate[1]
    return True


def inject_faults(frames, masks, images, faults, latent=None, pose=None, config=None, condition=None):
    """Copies of (frames, masks, sonar display images) with the faults applied. Bursts re-render the ping with the
    frozen renderer (latent, pose, config and the scene's acoustic condition are needed for them)."""
    frames, masks, images = np.array(frames, copy=True), np.array(masks, copy=True), np.array(images, copy=True)
    for kind, t, parameter in faults:
        if kind == "camera_frozen":
            frames[t], masks[t] = frames[t - 1], masks[t - 1]
        elif kind == "sonar_dropout":
            images[t] = 0.
        elif kind == "sonar_gain":
            images[t] = np.clip(images[t] + parameter / config.dynamic_range_db, 0., 1.).astype(images.dtype)
        elif kind == "sonar_burst":
            burst = replace(condition if condition.speckle else ACOUSTIC_CONDITIONS["standard"],
                            false_returns_per_ping=float(parameter))
            packets, _ = render_sonar(latent, pose, config, {"burst": burst}, with_truth=False)
            images[t] = packets["burst"].images[t]
        else:
            raise ValueError(f"unknown fault {kind}")
    return frames, masks, images


# ----------------------------------------------------------------------------- public features

def camera_change(frames, masks, t, previous):
    """Mean absolute RGB change of frame t from frame `previous` on pixels valid in both (None if there is none)."""
    if previous is None:
        return None
    common = np.asarray(masks[t], dtype=bool) & np.asarray(masks[previous], dtype=bool)
    if not common.any():
        return None
    return float(np.abs(np.asarray(frames[t], dtype=np.float64) - frames[previous])[common].mean())


def camera_features(frames, masks, t, previous, fit_log_ratio):
    change = camera_change(frames, masks, t, previous)
    return np.array([np.log(1e-6 + (change if change is not None else 1e-2)), fit_log_ratio])


def sonar_features_of_ping(features, coverage, t, previous, fit_z):
    """Features of ping t from public sonar features [T, 64, 64, 3] and the coverage map."""
    covered = np.asarray(coverage) > 0
    high = np.asarray(features[t][..., 1], dtype=np.float64)[covered]
    change = 1e-2 if previous is None else float(
        np.abs(high - np.asarray(features[previous][..., 1], dtype=np.float64)[covered]).mean())
    return np.array([np.log(1e-3 + high.mean()), float((high >= DETECTION_THRESHOLD).mean()), np.log(1e-4 + change),
                     fit_z])


def trivial_camera_score(frames, masks, t, previous):
    """1 when frame t equals the previous present frame exactly on every pixel valid in either (a frozen frame)."""
    if previous is None:
        return 0.
    return float(np.array_equal(masks[t], masks[previous]) and np.array_equal(frames[t], frames[previous]))


def trivial_sonar_score(features, coverage, t):
    """1 when the ping's echo energy (mean max channel on covered pixels) is below NEAR_ZERO_ENERGY."""
    covered = np.asarray(coverage) > 0
    return float(np.asarray(features[t][..., 1], dtype=np.float64)[covered].mean() < NEAR_ZERO_ENERGY)


# ----------------------------------------------------------------------------- the reliability model

def fit_logistic(x, y, ridge=1e-3, iterations=100):
    """Weights [1 + D] of a logistic regression (intercept first) by IRLS with a small ridge on the slopes."""
    x = np.column_stack([np.ones(len(x)), np.asarray(x, dtype=np.float64)])
    y = np.asarray(y, dtype=np.float64)
    w = np.zeros(x.shape[1])
    penalty = ridge * np.eye(x.shape[1])
    penalty[0, 0] = 0.
    for _ in range(iterations):
        p = 1. / (1. + np.exp(-np.clip(x @ w, -30, 30)))
        gradient = x.T @ (y - p) - penalty @ w
        hessian = (x * (p * (1 - p))[:, None]).T @ x + penalty
        step = np.linalg.solve(hessian + 1e-9 * np.eye(len(w)), gradient)
        w = w + step
        if np.abs(step).max() < 1e-10:
            break
    return w


@dataclass(frozen=True)
class ReliabilityModel:
    """Logistic fault models per sensor: weights over [intercept, features], and feature standardization."""
    camera: tuple
    sonar: tuple
    camera_scale: tuple          # (mean, std) per feature
    sonar_scale: tuple

    @staticmethod
    def fit(camera_x, camera_y, sonar_x, sonar_y):
        def scale(x):
            x = np.asarray(x, dtype=np.float64)
            return x.mean(0), np.maximum(x.std(0), 1e-6)
        cm, cs = scale(camera_x)
        sm, ss = scale(sonar_x)
        wc = fit_logistic((np.asarray(camera_x) - cm) / cs, camera_y)
        ws = fit_logistic((np.asarray(sonar_x) - sm) / ss, sonar_y)
        as_tuple = lambda a: tuple(float(v) for v in a)
        return ReliabilityModel(as_tuple(wc), as_tuple(ws), (as_tuple(cm), as_tuple(cs)), (as_tuple(sm), as_tuple(ss)))

    def fault_probability(self, sensor, features):
        weights = np.asarray(self.camera if sensor == "camera" else self.sonar)
        mean, std = (np.asarray(v) for v in (self.camera_scale if sensor == "camera" else self.sonar_scale))
        z = (np.asarray(features, dtype=np.float64) - mean) / std
        return float(1. / (1. + np.exp(-np.clip(weights[0] + z @ weights[1:], -30, 30))))

    def to_json(self):
        return {"camera": list(self.camera), "sonar": list(self.sonar),
                "camera_scale": [list(v) for v in self.camera_scale], "sonar_scale": [list(v) for v in self.sonar_scale],
                "camera_features": list(CAMERA_FEATURES), "sonar_features": list(SONAR_FEATURES)}

    @staticmethod
    def from_json(data):
        return ReliabilityModel(tuple(data["camera"]), tuple(data["sonar"]),
                                tuple(tuple(v) for v in data["camera_scale"]),
                                tuple(tuple(v) for v in data["sonar_scale"]))


def auroc(scores, labels):
    """Area under the ROC curve (ties count one half); None without both classes."""
    scores, labels = np.asarray(scores, dtype=np.float64), np.asarray(labels, dtype=bool)
    pos, neg = scores[labels], scores[~labels]
    if not len(pos) or not len(neg):
        return None
    order = np.argsort(np.concatenate([pos, neg]), kind="stable")
    ranks = np.empty(len(order))
    values = np.concatenate([pos, neg])[order]
    i = 0
    while i < len(values):                     # average ranks over ties
        j = i
        while j + 1 < len(values) and values[j + 1] == values[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))
