"""Stage 7.7D: prequential verification of imagination sources against evidence revealed later.

Each source is a predictor of every pixel (the Stage 7.7C predictors). In object coordinates (the Stage 7.7A memory
canvas, updated exactly as in memory_predictions), the system keeps each source's most recent prediction for every
cell it has not observed yet. When a cell is observed for the first time, each source pays the squared error between
that stored prediction and the system's own observation of the cell (its perception value; there is no evaluator
knowledge). L_k(t) is a source's cumulative loss over the cells first observed in frames 0..t. Before predicting frame
t the trust weights are w_k(t) proportional to exp(-eta L_k(t)), and the mixture is sum_k w_k(t) P_k(t) (Dawid's
prequential principle; exponential weights). Frames before the object frame is anchored carry no verification.
"""
import numpy as np

from src.underwater_memory import CANVAS as MEMORY_CANVAS, ORIGIN, ObjectMemory

ETA_GRID = (.03, .1, .3, 1., 3., 10., 30., 100.)


def _window(array, offset, size):
    r, c = int(offset[0]), int(offset[1])
    return array[..., ORIGIN - r:ORIGIN - r + size, ORIGIN - c:ORIGIN - c + size]


def verification_losses(p, masks, offsets, anchored, sources):
    """Cumulative verification losses [T, K] and verification counts [T, 2] of one sequence.

    p [T, H, W]: the system's observation (perception value) of visible pixels; masks; offsets [T, 2]; anchored [T];
    sources [K, T, H, W]. Row t of the losses includes the cells first observed at frame t, so it is what the system
    knows before predicting frame t. Counts: cells verified so far, and of them those observed as object (p >= .5).
    """
    sources = np.asarray(sources, dtype=np.float64)
    count, steps, _, width = sources.shape
    memory = ObjectMemory(width)
    last = np.full((count, MEMORY_CANVAS, MEMORY_CANVAS), np.nan)
    loss = np.zeros(count)
    verified = verified_object = 0
    losses, counts = np.zeros((steps, count)), np.zeros((steps, 2))
    for t in range(steps):
        if anchored[t]:
            unseen_before = _window(memory.count, offsets[t], width) == 0
            memory.update(p[t], masks[t], offsets[t])
            unseen_now = _window(memory.count, offsets[t], width) == 0
            stored = _window(last, offsets[t], width)                           # view [K, H, W]
            checked = unseen_before & ~unseen_now & np.isfinite(stored[0])
            if checked.any():
                loss += ((stored[:, checked] - p[t][checked]) ** 2).sum(1)
                verified += int(checked.sum())
                verified_object += int((checked & (p[t] >= .5)).sum())
            stored[:, unseen_now] = sources[:, t][:, unseen_now]               # predictions for cells still unseen
        losses[t], counts[t] = loss, (verified, verified_object)
    return losses, counts


def trust_weights(losses, eta):
    """Exponential weights [T, K] from cumulative losses [T, K]."""
    logits = -eta * np.asarray(losses, dtype=np.float64)
    weights = np.exp(logits - logits.max(1, keepdims=True))
    return weights / weights.sum(1, keepdims=True)


def leader_weights(losses):
    """Follow the leader: equal weight on the sources with the smallest cumulative loss (all of them at the start)."""
    losses = np.asarray(losses, dtype=np.float64)
    best = (losses == losses.min(1, keepdims=True)).astype(np.float64)
    return best / best.sum(1, keepdims=True)


def combine(sources, weights):
    """Per-frame weighted combination of sources [K, T, H, W] with weights [T, K]."""
    return np.einsum("tk,kthw->thw", weights, np.asarray(sources, dtype=np.float64))
