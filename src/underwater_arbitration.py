"""Stage 7.7E: arbitration between imagination sources from the first frame (novelty) and later evidence (verification).

Novelty is Bayesian model comparison on the Stage 7.7A memory window: the log evidence of the broad 4,096-shape
library minus the log evidence of the familiar shape space (square and triangle), with the Stage 7.7C likelihood,
prior form (uniform over shapes and over in-image positions) and placements (canvases covering the noise-filtered
object cells; every position when none yields a valid hypothesis), at a common temperature. Positive novelty means
the familiar shapes explain what has been seen worse than the broad library does, after the Occam penalty of the
larger space. Frames without filtered object cells carry no novelty information (value 0).

The arbiter's prior trust over the four Stage 7.7C sources (hybrid, hybrid_broad, smooth, library) is
  g = sigmoid(a - b * novelty) on hybrid (the familiar network),
  (1 - g) * epsilon on hybrid_broad and on smooth, (1 - g) * (1 - 2 epsilon) on library,
and Stage 7.7D's verification multiplies it: w_k proportional to prior_k * exp(-eta * L_k).
"""
import numpy as np

from src.underwater_completion import object_cells
from src.underwater_compositional import CANVAS, RESOLUTION, evidence_weights, placement_grid
from src.underwater_memory import ObjectMemory

SOURCE_ORDER = ("hybrid", "hybrid_broad", "smooth", "library")


def _scores(library, weights, grid):
    """Scores [N, P] and validity [N, P] of every (shape, canvas position) of the grid (Stage 7.7C model)."""
    row_start, rows, col_start, cols, _ = grid
    pad = CANVAS - 1
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(weights, pad), (CANVAS, CANVAS))
    windows = windows[row_start + pad:row_start + pad + rows, col_start + pad:col_start + pad + cols]
    scores = library.flat @ windows.reshape(rows * cols, CANVAS * CANVAS).T
    pr = (row_start + np.arange(rows))[:, None]
    pc = (col_start + np.arange(cols))[None, :]
    valid = ((pr[None] + library.r0[:, None, None] >= 0) & (pr[None] + library.r1[:, None, None] <= RESOLUTION - 1)
             & (pc[None] + library.c0[:, None, None] >= 0) & (pc[None] + library.c1[:, None, None] <= RESOLUTION - 1))
    return scores, valid.reshape(len(library), rows * cols)


def log_evidence(library, weights, cells, tau):
    """log sum over hypotheses of exp(score / tau + log prior), with the prior normalized over the library's shapes.

    Uses the same placements as Stage 7.7C library_predictive (relaxed when no covering canvas is valid).
    """
    grid = placement_grid(cells)
    scores, valid = _scores(library, weights, grid)
    if not valid.any() and not grid[4]:
        scores, valid = _scores(library, weights, placement_grid(np.ones_like(cells)))
    if not valid.any():
        return -np.inf
    logits = np.where(valid, scores / tau + library.log_prior[:, None], -np.inf)
    top = logits.max()
    return float(top + np.log(np.exp(logits - top).sum()) - np.log(len(library)))


def novelty_features(p, masks, offsets, anchored, alpha, broad, familiar, tau):
    """Causal per-frame novelty [T] (0 where the memory window holds no filtered object cell) and evidence flags [T]."""
    steps, _, width = p.shape
    memory = ObjectMemory(width)
    novelty, evidence = np.zeros(steps), np.zeros(steps, dtype=bool)
    for t in range(steps):
        if not anchored[t]:
            continue
        memory.update(p[t], masks[t], offsets[t])
        obj, count = memory.evidence(offsets[t])
        known = count >= 1
        values = np.where(known, (obj + alpha) / (count + 2 * alpha), 0.)
        cells = object_cells(values, known)
        if not cells.any():
            continue
        weights = evidence_weights(values, known)
        novelty[t] = log_evidence(broad, weights, cells, tau) - log_evidence(familiar, weights, cells, tau)
        evidence[t] = True
    return novelty, evidence


def log_prior_trust(novelty, a, b, epsilon):
    """Log prior trust [T, 4] over SOURCE_ORDER from novelty [T].

    log g = -log(1 + exp(-z)) and log(1 - g) = -log(1 + exp(z)) with z = a - b * novelty, so neither share saturates
    (in linear space 1 - g rounds to exactly 0 once z >= 37). epsilon = 0 gives log prior -inf on hybrid_broad and
    smooth."""
    z = a - b * np.asarray(novelty, dtype=np.float64)
    log_g, log_rest = -np.logaddexp(0., -z), -np.logaddexp(0., z)
    with np.errstate(divide="ignore"):
        log_share, log_library = np.log(epsilon), np.log(1 - 2 * epsilon)
    return np.stack([log_g, log_rest + log_share, log_rest + log_share, log_rest + log_library], -1)


def prior_trust(novelty, a, b, epsilon):
    """Prior trust [T, 4] over SOURCE_ORDER from novelty [T]: the novelty gate's weights."""
    return np.exp(log_prior_trust(novelty, a, b, epsilon))


def arbiter_weights(log_prior, losses, eta):
    """Posterior trust [T, 4]: exp(log prior - eta * cumulative verification loss), normalized.

    Entirely in log space: a source with zero prior (log prior -inf) keeps weight 0, a prior too small for linear
    space keeps its exact relative weight, and the weights stay defined when the best-verified source has zero prior
    (exp of large loss differences would otherwise underflow to 0 / 0)."""
    logits = np.asarray(log_prior, dtype=np.float64) - eta * np.asarray(losses, dtype=np.float64)
    weights = np.exp(logits - logits.max(1, keepdims=True))
    return weights / weights.sum(1, keepdims=True)
