"""Stage 9 kit, evaluation side (built in Stage 9.1): exact single-sensor metamers, late-fusion rules, calibration.

Holds no seed literal: the Stage 9.1 seeds are in experiments/stage_9_1.py. The training-side module is
src/underwater_fusion.py.

**Exact single-sensor metamers.** These are EVALUATOR-SIDE constructions that use latent geometry only.

For a base episode A (template on a fixed canvas, `build_episode`), the edited episode B is built with the same scene
draw and the same canvas. A and B therefore share the trajectory (the reflection uses the canvas size), every nuisance
draw and the noise streams. The three rules are fixed in advance:

| rule | edit | identical for | differs for |
|---|---|---|---|
| camera | erase the template pixels hidden by the strip in every frame (`always_hidden`) | the camera: render_sensor_v2 paints the strip over before blur and noise | the sonar, which sees under the strip |
| sonar | add the canvas pixels within EDIT_REACH of the object that every ray crosses only after its first hit, in every ping (`always_shadowed`, built on experiments/stage_8_1.py shadow_fill), and that the camera sees in some frame | the sonar: its images depend on the scene only through first-hit ranges, checked exactly with first_hits in every ping | the camera |
| double | add the pixels within EDIT_REACH that are both always shadowed and always hidden | both sensors | — |

A pair needs at least MIN_EDIT changed template pixels and an edited shape of at least MIN_AREA pixels. Candidates are
rejected, never repaired.

**Late-fusion rules** on two probability maps:
- product: the naive product of experts (logits added), which counts a shared prior twice
- prior_corrected_product: the product with one copy of a shared prior divided out
- pooled: three-parameter logistic pooling of the logits, fitted on non-test data
- gated: per pixel, the camera where it sees now, else the sonar where it has evidence now, else a fallback
- oracle_select: PRIVILEGED, the per-pixel better of the two (a bound, never an input)
"""
import numpy as np

from src.underwater_benchmark import build_episode
from src.underwater_sonar import fan_geometry, first_hits

MIN_EDIT = 6        # changed template pixels a metamer needs
MIN_AREA = 25       # the grammar's minimum shape area (src/underwater_grammar.py MIN_AREA)
EDIT_REACH = 3      # the additions of the sonar and double rules lie within this Chebyshev distance of the object
METAMER_KINDS = ("camera", "sonar", "double")
EPS = 1e-6          # probabilities are clipped to [EPS, 1 - EPS] before taking logits
ECE_BINS = 10


# ----------------------------------------------------------------------------- metamers (evaluator-side)

def template_window(array, state, size):
    """The [size, size] window of a [64, 64] array at the object's top-left position in one frame."""
    return array[state.row:state.row + size, state.col:state.col + size]


def always_hidden(latent, size):
    """Template pixels [size, size] under the strip (validity False) in every frame of the episode."""
    out = np.ones((size, size), dtype=bool)
    for t, state in enumerate(latent.states):
        out &= ~template_window(np.asarray(latent.masks[t], dtype=bool), state, size)
    return out


def always_shadowed(latent, size, pose, config):
    """Template pixels [size, size] outside the object that every ray crosses only after its first hit, in every ping.

    Built on experiments/stage_8_1.py shadow_fill, which is independent of the slab method. `metamer_pair` re-checks every
    addition exactly with first_hits.
    """
    from experiments.stage_8_1 import shadow_fill
    out = np.ones((size, size), dtype=bool)
    for t, state in enumerate(latent.states):
        occupancy = np.asarray(latent.occupancy[t], dtype=bool)
        behind = shadow_fill(occupancy, pose, config) & ~occupancy
        out &= template_window(behind, state, size)
    return out


def dilate(mask, reach):
    """Binary dilation by a (2 reach + 1)² square, without wrap-around."""
    mask = np.asarray(mask, dtype=bool)
    padded = np.pad(mask, reach)
    out = np.zeros_like(mask)
    for dr in range(2 * reach + 1):
        for dc in range(2 * reach + 1):
            out |= padded[dr:dr + mask.shape[0], dc:dc + mask.shape[1]]
    return out


def metamer_edit(kind, template, hidden, shadowed):
    """(edited template, edit mask) of one rule. hidden and shadowed are template-coordinate masks [size, size]."""
    template = np.asarray(template, dtype=bool)
    if kind == "camera":
        edit = template & hidden
        return template & ~edit, edit
    near = dilate(template, EDIT_REACH) & ~template
    if kind == "sonar":
        edit = near & shadowed & ~hidden
    elif kind == "double":
        edit = near & shadowed & hidden
    else:
        raise ValueError(f"unknown metamer kind {kind}")
    return template | edit, edit


def same_first_hits(a, b, pose, config):
    """True when the exact first-hit ranges of every ray agree, bit for bit, in every ping (slab method)."""
    directions = fan_geometry(config, pose).directions
    for t in range(len(a.occupancy)):
        if not np.array_equal(first_hits(np.asarray(a.occupancy[t], dtype=bool), pose, directions)[0],
                              first_hits(np.asarray(b.occupancy[t], dtype=bool), pose, directions)[0]):
            return False
    return True


def metamer_pair(kind, draw, template, index, pose, config, label="metamer"):
    """(latent A, latent B, edit mask [size, size]) of one rule on one scene draw, or (None, reason).

    The sonar and double rules are accepted only if B's exact first hits equal A's in every ping. Latent labels carry no
    seed.
    """
    template = np.asarray(template, dtype=bool)
    size = template.shape[0]
    a = build_episode(draw, template, f"{label}_a_{index}", label, index)
    hidden = always_hidden(a, size)
    shadowed = np.zeros_like(hidden) if kind == "camera" else always_shadowed(a, size, pose, config)
    edited, edit = metamer_edit(kind, template, hidden, shadowed)
    if edit.sum() < MIN_EDIT:
        return None, "edit too small"
    if edited.sum() < MIN_AREA:
        return None, "edited shape too small"
    b = build_episode(draw, edited, f"{label}_b_{index}", label, index)
    if [(s.row, s.col) for s in a.states] != [(s.row, s.col) for s in b.states]:
        raise AssertionError("a metamer pair must share its trajectory")
    if kind != "camera" and not same_first_hits(a, b, pose, config):
        return None, "first hits differ"
    return (a, b, edit), None


def difference_pixels(a, b):
    """[T, 64, 64] bool: where the two members' occupancies differ (EVALUATOR-ONLY)."""
    return np.asarray(a.occupancy, dtype=bool) ^ np.asarray(b.occupancy, dtype=bool)


# ----------------------------------------------------------------------------- late-fusion rules

def logit(p):
    p = np.clip(np.asarray(p, dtype=np.float64), EPS, 1 - EPS)
    return np.log(p) - np.log1p(-p)


def sigmoid(x):
    x = np.asarray(x, dtype=np.float64)
    out = np.empty_like(x)
    positive = x >= 0
    out[positive] = 1 / (1 + np.exp(-x[positive]))
    e = np.exp(x[~positive])
    out[~positive] = e / (1 + e)
    return out


def product_rule(p_optical, p_acoustic):
    """The naive product of experts: logits added. Where both carry the same prior, it counts that prior twice."""
    return sigmoid(logit(p_optical) + logit(p_acoustic))


def prior_corrected_product(p_optical, p_acoustic, prior):
    """The product with one copy of a shared prior (a probability) divided out: logit p_o + logit p_a − logit prior."""
    return sigmoid(logit(p_optical) + logit(p_acoustic) - logit(prior))


def pooled(p_optical, p_acoustic, weights):
    """Logistic pooling: sigmoid(w_o logit p_o + w_a logit p_a + c), with weights (w_o, w_a, c) fitted on non-test
    data."""
    w = np.asarray(weights, dtype=np.float64)
    return sigmoid(w[0] * logit(p_optical) + w[1] * logit(p_acoustic) + w[2])


def gated(p_optical, p_acoustic, camera_now, sonar_now, fallback):
    """Per pixel: the camera's answer where it sees now, else the sonar's where it has evidence now, else fallback."""
    return np.where(camera_now, p_optical, np.where(sonar_now, p_acoustic, fallback))


def oracle_select(p_optical, p_acoustic, truth):
    """PRIVILEGED bound: per pixel, the answer with the lower squared error (ties go to the camera)."""
    t = np.asarray(truth, dtype=np.float64)
    po, pa = np.asarray(p_optical, dtype=np.float64), np.asarray(p_acoustic, dtype=np.float64)
    return np.where((po - t) ** 2 <= (pa - t) ** 2, po, pa)


def fit_pooling(p_optical, p_acoustic, truth, iterations=40, tolerance=1e-8):
    """The weights (w_o, w_a, c) of `pooled`, by Newton's method on the logistic log-likelihood.

    The arrays are flat over the fitting pixels. Raises AssertionError unless the gradient norm per pixel falls below
    tolerance.
    """
    design = np.stack([logit(p_optical).ravel(), logit(p_acoustic).ravel(),
                       np.ones(np.asarray(p_optical).size)], 1)
    y = np.asarray(truth, dtype=np.float64).ravel()
    weights = np.zeros(3)
    for _ in range(iterations):
        p = sigmoid(design @ weights)
        gradient = design.T @ (p - y)
        hessian = (design * (p * (1 - p))[:, None]).T @ design + 1e-9 * np.eye(3)
        weights = weights - np.linalg.solve(hessian, gradient)
    p = sigmoid(design @ weights)
    if np.linalg.norm(design.T @ (p - y)) / len(y) > tolerance:
        raise AssertionError("the pooling fit did not converge")
    return weights


# ----------------------------------------------------------------------------- calibration

def calibration_sums(p, truth, mask, bins=ECE_BINS):
    """Per probability bin [bins, 3]: (sum p, sum truth, count) over the masked pixels. Bins are equal width on [0, 1],
    and the last one is closed."""
    p = np.asarray(p, dtype=np.float64)[mask]
    y = np.asarray(truth, dtype=np.float64)[mask]
    index = np.minimum((p * bins).astype(np.int64), bins - 1)
    return np.stack([np.bincount(index, weights=p, minlength=bins), np.bincount(index, weights=y, minlength=bins),
                     np.bincount(index, minlength=bins).astype(np.float64)], 1)


def expected_calibration_error(sums):
    """ECE from summed calibration_sums [bins, 3]: Σ_b (n_b / N) |mean p_b − mean y_b|; NaN without pixels."""
    sums = np.asarray(sums, dtype=np.float64)
    n = sums[:, 2]
    if n.sum() == 0:
        return float("nan")
    used = n > 0
    return float(np.sum(np.abs(sums[used, 0] - sums[used, 1])) / n.sum())
