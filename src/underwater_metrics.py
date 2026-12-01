"""Occupancy metrics for Stage 7.2+.

All functions take per-frame arrays [T,H,W] and return one value per frame.
Undefined scores (for example IoU when a region has no object pixels) are NaN,
which is written as null in JSON. They are never replaced by zero.
"""
import numpy as np
import torch
import torch.nn.functional as F

THRESHOLD = .5
EPSILON = 1e-6
CALIBRATION_BINS = 15
REGION_METRICS = ("brier", "balanced_brier", "log_loss", "iou", "dice", "precision", "recall")
# Blur kernel radius of the strongest test condition: ceil(3 * 1.2 * 1.2) = 5 pixels.
# Hidden pixels farther than this from every valid column send no light to any
# valid pixel, so whatever a model predicts there is pure imagination.
DEEP_MARGIN = 5


def deep_unseen_region(masks, margin=DEEP_MARGIN):
    """Unseen pixels more than `margin` columns away from every valid column, per frame.

    The Stage 7.1 occluder hides whole columns, so distance is measured along rows.
    """
    columns = np.arange(masks.shape[2])
    valid_columns = masks.all(1)
    deep = np.zeros_like(masks)
    for t in range(len(masks)):
        valid = columns[valid_columns[t]]
        if len(valid) == 0:
            far = np.ones(len(columns), dtype=bool)
        else:
            far = np.abs(columns[:, None] - valid[None]).min(1) > margin
        deep[t] = ~masks[t] & far[None, :]
    return deep


def divide(numerator, denominator):
    """Elementwise division that gives NaN (undefined) instead of dividing by zero."""
    numerator = np.asarray(numerator, dtype=float)
    denominator = np.asarray(denominator, dtype=float)
    out = np.full(np.broadcast(numerator, denominator).shape, np.nan)
    np.divide(numerator, denominator, out=out, where=denominator > 0)
    return out


def region_scores(prob, truth, region):
    """Scores inside `region` for every frame. Returns {metric: [T]}."""
    axes = (1, 2)
    object_px = truth & region
    background_px = ~truth & region
    squared_error = (prob - truth) ** 2
    p = np.clip(prob, EPSILON, 1 - EPSILON)
    log_loss = -np.where(truth, np.log(p), np.log(1 - p))
    predicted = (prob >= THRESHOLD) & region
    overlap = (predicted & truth).sum(axes)
    n_object = object_px.sum(axes)
    n_predicted = predicted.sum(axes)
    has_object = n_object > 0
    scores = {
        "brier": divide((squared_error * region).sum(axes), region.sum(axes)),
        "balanced_brier": .5 * (divide((squared_error * object_px).sum(axes), n_object)
                                + divide((squared_error * background_px).sum(axes), background_px.sum(axes))),
        "log_loss": divide((log_loss * region).sum(axes), region.sum(axes)),
        "iou": np.where(has_object, divide(overlap, (predicted | object_px).sum(axes)), np.nan),
        "dice": np.where(has_object, divide(2 * overlap, n_predicted + n_object), np.nan),
        "precision": np.where(has_object, divide(overlap, n_predicted), np.nan),
        "recall": divide(overlap, n_object),
    }
    return scores


def calibration_counts(prob, truth, region, bins=CALIBRATION_BINS):
    """Per probability bin: [pixel count, sum of predicted p, number of object pixels]."""
    p = prob[region]
    y = truth[region]
    index = np.minimum((p * bins).astype(int), bins - 1)
    return np.stack([np.bincount(index, minlength=bins), np.bincount(index, p, bins),
                     np.bincount(index, y, bins)], 1).astype(float)


def expected_calibration_error(counts):
    """ECE = sum over bins of |sum p - sum y| / total pixels (equal-width bins)."""
    total = counts[:, 0].sum()
    return float(np.abs(counts[:, 1] - counts[:, 2]).sum() / total) if total else float("nan")


def familiar_completion(truth, visible, templates):
    """Best familiar-template placement agreeing with the true visible occupancy, per frame.

    Evaluator-only diagnostic. Agreement on visible pixels is maximized by
    correlating the template with +1 (visible object) / -1 (visible background).
    Ties go to the first maximum, so the result is deterministic.
    """
    steps, height, width = truth.shape
    size = templates.shape[-1]
    field = np.where(visible, np.where(truth, 1., -1.), 0.)
    scores = F.conv2d(torch.from_numpy(field[:, None]), torch.from_numpy(templates[:, None].astype(float)))
    free = height - size + 1
    best = scores.reshape(steps, -1).argmax(1).numpy()
    completion = np.zeros_like(truth)
    for t, index in enumerate(best):
        j, position = divmod(int(index), free * free)
        r, c = divmod(position, free)
        completion[t, r:r + size, c:c + size] = templates[j]
    return completion


def thresholded_iou(a, b, region):
    """IoU of two boolean maps inside a region, per frame (NaN if both are empty there)."""
    a, b = a & region, b & region
    return divide((a & b).sum((1, 2)), (a | b).sum((1, 2)))


def paired_bootstrap(differences, replicates, seed):
    """Mean and 95% percentile interval of per-scene paired differences (NaNs dropped)."""
    d = np.asarray(differences, dtype=float)
    d = d[np.isfinite(d)]
    if len(d) == 0:
        return {"mean": None, "low": None, "high": None, "scenes": 0}
    rng = np.random.default_rng(seed)
    means = d[rng.integers(len(d), size=(replicates, len(d)))].mean(1)
    return {"mean": float(d.mean()), "low": float(np.quantile(means, .025)),
            "high": float(np.quantile(means, .975)), "scenes": int(len(d))}


def two_sample_bootstrap(first, second, replicates, seed):
    """Mean difference (first - second) of two independent groups of scenes, with 95% interval."""
    a = np.asarray(first, dtype=float)
    b = np.asarray(second, dtype=float)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if len(a) == 0 or len(b) == 0:
        return {"mean": None, "low": None, "high": None, "scenes": [int(len(a)), int(len(b))]}
    rng = np.random.default_rng(seed)
    means = (a[rng.integers(len(a), size=(replicates, len(a)))].mean(1)
             - b[rng.integers(len(b), size=(replicates, len(b)))].mean(1))
    return {"mean": float(a.mean() - b.mean()), "low": float(np.quantile(means, .025)),
            "high": float(np.quantile(means, .975)), "scenes": [int(len(a)), int(len(b))]}
