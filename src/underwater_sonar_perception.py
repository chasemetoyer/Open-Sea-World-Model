"""Stage 8.2: sonar-only perception and reconstruction (seeds, training conditions, inputs, regions, baselines).

Everything here reads the frozen Stage 8.1 sonar (src/underwater_sonar.py) and the frozen Stage 7 scene code, and
changes neither. It holds what training uses; the test-time PRIVILEGED references and the test-sequence renderer are in
src/underwater_sonar_reference.py. Seeds of this study are below; none occurs in any earlier file
(tests/test_stage_8_2.py scans).

What a sonar-only model sees (NOT privileged):
- `sonar_features`: each polar display image scan-converted onto the 64 x 64 camera grid at 4 x 4 sub-points per
  pixel (bilinear, Stage 8.1 `scan_convert`), summarized per pixel by the mean, maximum and minimum over the
  sub-points inside the fan and range window. A 10 cm pixel holds about 2 range bins x 2 beams, and an object
  return is one or two 5 cm bins deep, so a single sample at the pixel centre can miss it; the maximum keeps it.
  The coverage map (fraction of sub-points inside the window) is config-only.
- Beam carving (`carving_classes`, `Carving`, `fit_carving`): a non-learned inverse sensor model on the maximum
  channel. A pixel is a detection if its maximum reaches a threshold. Along the line of sight from the sonar, pixels
  before the first detection are lit; the first detection is "first"; pixels within NEAR_BAND behind the nearest
  earlier detection are "near" (a return straddles the pixel boundary at the object's face, so the surface pixel
  is usually just behind the first detection); everything else behind is unknown. Each class gets a constant
  probability. The threshold and the constants are fitted on training episodes only.

Evaluator-only (PRIVILEGED; never an input):
- `acoustic_regions`: a partition of every camera pixel per ping from the Stage 8.1 AcousticTruth:
  outside (not wholly inside the window), observed (object pixel carrying an imaged first hit), lit (wholly
  ensonified), mixed (partly lit), shadow (wholly behind the first hits).
- `fit_region_constants`: the training object rate of each true region (the evidence-only predictor).
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from src.underwater_benchmark import FAMILIAR_SHAPES, OBJECT_SIZE, RESOLUTION, build_episode, draw_scene
from src.underwater_environment import shape_mask
from src.underwater_multimodal import check_tall_objects
from src.underwater_sonar import (
    ACOUSTIC_CONDITIONS, DEFAULT_POSE, PIXEL_SIZE, AcousticCondition, SonarConfig, render_sonar, scan_convert,
)

# ----------------------------------------------------------------------------- seeds (fresh; see the module docstring)

TRAIN_SEED_8_2 = 820100
VALIDATION_SEED_8_2 = 820200
TEST_SEED_8_2 = 820300
BOOTSTRAP_SEED_8_2 = 820900
NETWORK_SEEDS_8_2 = (820611, 820612, 820613)
SMOKE_SEEDS_8_2 = {"train": 829901, "validation": 829902, "test": 829903, "pilot": 829904, "unit_tests": 829905}

# ----------------------------------------------------------------------------- training acoustic conditions

CONDITION_STREAM = 8          # [seed, index, 8]: the training episode's acoustic condition (never ends in 0)
CLEAN_PROBABILITY = .125      # share of training episodes rendered in the noise-free clean condition
TRAINING_RANGES = {"snr_db": (-5., 15.), "false_returns_per_ping": (0., 4.), "extra_attenuation_db_per_m": (0., .75)}


def training_condition(seed, index):
    """The acoustic condition of one training or validation episode (one condition for all of its pings).

    Clean with probability CLEAN_PROBABILITY, else speckled with SNR, false-return rate and extra attenuation uniform
    in TRAINING_RANGES. The test conditions (clean, standard, degraded) lie inside this support. Four uniforms are
    always drawn, so the draw never depends on the branch.
    """
    u = np.random.default_rng(np.random.SeedSequence([seed, index, CONDITION_STREAM])).random(4)
    if u[0] < CLEAN_PROBABILITY:
        return ACOUSTIC_CONDITIONS["clean"]
    (s0, s1), (f0, f1), (a0, a1) = (TRAINING_RANGES[k] for k in ("snr_db", "false_returns_per_ping",
                                                                  "extra_attenuation_db_per_m"))
    return AcousticCondition(speckle=True, snr_db=float(s0 + u[1] * (s1 - s0)),
                             false_returns_per_ping=float(f0 + u[2] * (f1 - f0)),
                             extra_attenuation_db_per_m=float(a0 + u[3] * (a1 - a0)))


# ----------------------------------------------------------------------------- inputs (what the model sees)

SUB = 4  # sub-points per pixel side for scan conversion


@lru_cache(maxsize=1)
def _sub_points():
    offsets = (np.arange(RESOLUTION * SUB) + .5) / SUB * PIXEL_SIZE
    return np.meshgrid(offsets, offsets)          # x varies along columns, y along rows


def _per_pixel(values):
    """[64*SUB, 64*SUB] -> [64, 64, SUB*SUB]: the sub-point values of each pixel."""
    return values.reshape(RESOLUTION, SUB, RESOLUTION, SUB).transpose(0, 2, 1, 3).reshape(RESOLUTION, RESOLUTION, -1)


def coverage_map(pose, config=SonarConfig()):
    """Config-only: fraction of each pixel's sub-points inside the fan and the range window. [64, 64] float32."""
    x, y = _sub_points()
    _, inside = scan_convert(np.zeros((config.range_bins, config.beams)), pose, config, x, y)
    return _per_pixel(inside).mean(-1).astype(np.float32)


def sonar_features(images, pose, config=SonarConfig()):
    """Model input from public sonar display images [T, range_bins, beams]: [T, 64, 64, 3] float32.

    Channels: mean, maximum and minimum of the bilinearly scan-converted display over the pixel's sub-points that lie
    inside the window; 0 for a pixel with none. Reads nothing but the images and the config.
    """
    x, y = _sub_points()
    images = np.asarray(images)
    out = np.zeros((len(images), RESOLUTION, RESOLUTION, 3), dtype=np.float32)
    for t, image in enumerate(images):
        values, inside = scan_convert(image, pose, config, x, y)
        v, ok = _per_pixel(values), _per_pixel(inside)
        count = ok.sum(-1)
        some = count > 0
        mean = np.where(ok, v, 0.).sum(-1) / np.maximum(count, 1)
        high = np.where(ok, v, -np.inf).max(-1)
        low = np.where(ok, v, np.inf).min(-1)
        out[t, ..., 0] = np.where(some, mean, 0.)
        out[t, ..., 1] = np.where(some, high, 0.)
        out[t, ..., 2] = np.where(some, low, 0.)
    return out


# ----------------------------------------------------------------------------- evidence regions (evaluator-only)

REGION_NAMES = ("outside", "observed", "lit", "mixed", "shadow")
OUTSIDE, OBSERVED, LIT, MIXED, SHADOW = range(5)


def acoustic_regions(truth):
    """EVALUATOR-ONLY partition of every pixel per ping: [T, 64, 64] int8 codes into REGION_NAMES.

    outside: not wholly inside the window. observed: an object pixel carrying an imaged first hit. Otherwise, by the
    ensonified fraction of the pixel's 4 x 4 sub-points: lit (all), mixed (some), shadow (none). Fractions are exact
    multiples of 1/16, so the comparisons are exact.
    """
    lit = np.asarray(truth.lit_fraction)
    codes = np.full(lit.shape, SHADOW, dtype=np.int8)
    codes[lit > 0] = MIXED
    codes[lit >= 1] = LIT
    codes[np.asarray(truth.observed_object)] = OBSERVED
    codes[:, np.asarray(truth.window_fraction) < 1] = OUTSIDE
    return codes


# ----------------------------------------------------------------------------- training and validation episodes

def familiar_episode(seed, index):
    """Latent episode `index` of a familiar training/validation set: square/triangle alternating, cardinal motion."""
    name = FAMILIAR_SHAPES[index % 2]
    latent = build_episode(draw_scene(seed, index), shape_mask(name, OBJECT_SIZE), name, f"sonar_familiar_{seed}", index)
    check_tall_objects(latent)
    return latent


def render_training_episode(seed, index, pose=DEFAULT_POSE, config=SonarConfig()):
    """(features [T,64,64,3] float32, occupancy [T,64,64] bool, regions [T,64,64] int8, condition) of one episode."""
    latent = familiar_episode(seed, index)
    condition = training_condition(seed, index)
    packets, truth = render_sonar(latent, pose, config, {"train": condition})
    return (sonar_features(packets["train"].images, pose, config), np.asarray(latent.occupancy, dtype=bool),
            acoustic_regions(truth), condition)


def training_episode_task(task):
    """Picklable worker for a process pool: task = (seed, index). Same result as render_training_episode."""
    return render_training_episode(*task)


# ----------------------------------------------------------------------------- non-learned beam carving

@lru_cache(maxsize=4)
def line_of_sight(pose, step=.01):
    """Static per pose: for each pixel p (flat index), the in-tile pixels the segment from the sonar to p's centre
    crosses before reaching p, sampled every `step` m. Returns (owner, predecessor) flat-index arrays sorted by owner
    then predecessor, and the distance of every pixel centre from the sonar [4096]."""
    centres = (np.arange(RESOLUTION) + .5) * PIXEL_SIZE
    cx, cy = np.meshgrid(centres, centres)
    dx, dy = cx.ravel() - pose.x, cy.ravel() - pose.y
    distance = np.hypot(dx, dy)
    s = np.arange(int(np.ceil(distance.max() / step))) * step
    px = pose.x + s[None, :] * (dx / distance)[:, None]
    py = pose.y + s[None, :] * (dy / distance)[:, None]
    col, row = np.floor(px / PIXEL_SIZE).astype(np.int64), np.floor(py / PIXEL_SIZE).astype(np.int64)
    owner = np.broadcast_to(np.arange(RESOLUTION * RESOLUTION)[:, None], px.shape)
    keep = ((s[None, :] < distance[:, None]) & (col >= 0) & (col < RESOLUTION) & (row >= 0) & (row < RESOLUTION))
    flat = row * RESOLUTION + col
    keep &= flat != owner
    pairs = np.unique(owner[keep] * RESOLUTION * RESOLUTION + flat[keep])
    return pairs // (RESOLUTION * RESOLUTION), pairs % (RESOLUTION * RESOLUTION), distance


CARVING_CLASSES = ("lit", "first", "near", "behind", "uncovered")
NEAR_BAND = .15   # m behind the first detection: the surface pixel (a return straddles the pixel boundary at the face)


def carving_classes(max_channel, coverage, threshold, pose, near_band=NEAR_BAND):
    """[T, 64, 64] int8 class per pixel from the maximum channel (see CARVING_CLASSES).

    detected = max >= threshold. Along each pixel's line of sight: no detected predecessor -> lit (or first, if the
    pixel itself is detected); otherwise near if its centre lies at most near_band beyond the nearest detected
    predecessor's centre, else behind. Pixels without coverage are uncovered.
    """
    owner, predecessor, distance = line_of_sight(pose)
    pixels = RESOLUTION * RESOLUTION
    groups = np.bincount(owner, minlength=pixels)
    has = groups > 0
    starts = (np.cumsum(groups) - groups)[has]
    steps = len(max_channel)
    detected = (np.asarray(max_channel) >= threshold) & (coverage > 0)[None]
    flat = detected.reshape(steps, -1)
    classes = np.zeros(flat.shape, dtype=np.int8)
    for t in range(steps):
        nearest = np.full(pixels, np.inf)
        nearest[has] = np.minimum.reduceat(np.where(flat[t, predecessor], distance[predecessor], np.inf), starts)
        blocked = np.isfinite(nearest)
        classes[t] = np.where(~blocked, np.where(flat[t], 1, 0), np.where(distance - nearest <= near_band, 2, 3))
    classes[:, (coverage <= 0).ravel()] = 4
    return classes.reshape(max_channel.shape)


@dataclass(frozen=True)
class Carving:
    threshold: float
    values: tuple   # probability per CARVING_CLASSES entry

    def predict(self, features, coverage, pose):
        classes = carving_classes(features[..., 1], coverage, self.threshold, pose)
        return np.asarray(self.values, dtype=np.float32)[classes]


def class_constants(classes, occupancy, count):
    """Brier-optimal constant per class (the class mean of the occupancy) and the resulting sum of squared errors."""
    n = np.bincount(classes.ravel(), minlength=count).astype(np.float64)
    ones = np.bincount(classes.ravel(), weights=occupancy.ravel().astype(np.float64), minlength=count)
    q = np.divide(ones, n, out=np.zeros(count), where=n > 0)
    return q, n, float((n * q * (1 - q)).sum())


def fit_carving(features, occupancy, regions, coverage, pose, thresholds):
    """Choose the detection threshold with the lowest shadow-region Brier on the given (training) episodes.

    The criterion is the networks' checkpoint-selection criterion (pixels in the true SHADOW region). The class
    values are the class means over all pixels (Brier-optimal per class on the whole tile); an empty class takes the
    value of the unknown class ("behind"). Thresholds are tried in ascending order and ties go to the lowest.
    features [N, T, 64, 64, 3], occupancy and regions [N, T, 64, 64].
    """
    best, table = None, []
    behind = CARVING_CLASSES.index("behind")
    shadow = np.asarray(regions) == SHADOW
    truth = np.asarray(occupancy, dtype=np.float64)
    for threshold in sorted(float(t) for t in thresholds):
        classes = np.stack([carving_classes(f[..., 1], coverage, threshold, pose) for f in features])
        q, n, sse = class_constants(classes, occupancy, len(CARVING_CLASSES))
        q = np.where(n > 0, q, q[behind])
        shadow_brier = float(((q[classes] - truth) ** 2)[shadow].sum() / shadow.sum())
        table.append({"threshold": threshold, "shadow_brier": shadow_brier, "tile_brier": sse / n.sum(),
                      "values": q.tolist(), "class_shares": (n / n.sum()).tolist()})
        if best is None or shadow_brier < best[0]:
            best = (shadow_brier, Carving(threshold, tuple(float(v) for v in q)))
    return best[1], table


def fit_region_constants(regions, occupancy):
    """PRIVILEGED evidence-only predictor: the training object rate of each true region (outside takes shadow's).

    Returns (values, pixel shares) per REGION_NAMES entry.
    """
    q, n, _ = class_constants(regions, occupancy, len(REGION_NAMES))
    q[OUTSIDE] = q[SHADOW]
    return tuple(float(v) for v in q), (n / n.sum()).tolist()
