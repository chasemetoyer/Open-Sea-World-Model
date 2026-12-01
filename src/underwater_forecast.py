"""Stage 7.4 predictive imagination: future targets, catalog rollouts and trajectory metrics.

A forecast made at frame t may only use frames 0..t. Targets are the latent
occupancy (and, for sensory forecasts, the RGB sensor frame) at t+1..t+H.
"""
from functools import lru_cache

import numpy as np
import torch
import torch.nn.functional as F

from src.underwater_benchmark import CARDINAL_VELOCITIES, OBJECT_SIZE, RESOLUTION, STEPS
from src.underwater_environment import ObjectState, SceneConfig, transition
from src.underwater_generative import SamplingReference, structurally_valid
from src.underwater_reference import softmax

HORIZONS = 4
PREFIXES = (2, 4, 6, 8)  # number of observed frames; forecasts target frames prefix .. prefix + 3


def future_targets(sequence, horizons=HORIZONS):
    """Shift a per-frame array [N,T,...] into futures [N,T,H,...] plus availability [T,H].

    futures[:, t, h-1] is the value at frame t+h; frames past the end are zero
    and marked unavailable (they are never scored and never trained on).
    """
    steps = sequence.shape[1]
    futures = np.zeros(sequence.shape[:2] + (horizons,) + sequence.shape[2:], dtype=sequence.dtype)
    available = np.zeros((steps, horizons), dtype=bool)
    for h in range(1, horizons + 1):
        futures[:, :steps - h, h - 1] = sequence[:, h:]
        available[:steps - h, h - 1] = True
    return futures, available


@lru_cache(maxsize=4)
def next_state_table(size=OBJECT_SIZE, velocities=CARDINAL_VELOCITIES, templates=2, resolution=RESOLUTION):
    """Catalog state index one frame later, using the supplied Stage 7.1 transition (hard-coded physics)."""
    free = resolution - size + 1
    scene = SceneConfig(resolution=resolution, object_size=size, steps=2)
    table = np.zeros(templates * len(velocities) * free * free, dtype=np.int64)
    for j in range(templates):
        for v, (vr, vc) in enumerate(velocities):
            for position in range(free * free):
                state = transition(ObjectState("any", position // free, position % free, vr, vc, 3.), scene)
                new_v = velocities.index((state.velocity_row, state.velocity_col))
                table[(j * len(velocities) + v) * free * free + position] = \
                    (j * len(velocities) + new_v) * free * free + state.row * free + state.col
    return table


def roll_states(states, steps, size=OBJECT_SIZE, velocities=CARDINAL_VELOCITIES, templates=2):
    """Catalog states after 1..steps frames: [N] -> [N, steps]."""
    table = next_state_table(size, velocities, templates)
    out = np.zeros((len(states), steps), dtype=np.int64)
    current = np.asarray(states)
    for h in range(steps):
        current = table[current]
        out[:, h] = current
    return out


class TrajectoryReference(SamplingReference):
    """PRIVILEGED reference that keeps the full trajectory posterior, so it can be rolled forward."""

    def trajectory_weights(self, frames, masks, catalog_sizes):
        """{size: [T, size, trajectories]} posterior weights after frames 0..t (sums to 1 per t)."""
        largest = max(catalog_sizes)
        total_s1 = np.zeros((largest, self.paths.shape[0], 3))
        total_s2 = np.zeros((largest, self.paths.shape[0]))
        out = {size: np.zeros((len(frames), size, self.paths.shape[0])) for size in catalog_sizes}
        for t in range(len(frames)):
            s1, s2 = self.frame_statistics(frames[t], masks[t])
            total_s1 += s1[:largest, self.paths[:, t]]
            total_s2 += s2[:largest, self.paths[:, t]]
            log_weights = self.log_evidence(total_s1, total_s2)
            for size in catalog_sizes:
                out[size][t] = softmax(log_weights[:size])
        return out

    def future_marginal(self, weights, t):
        """Occupancy at frame t of a trajectory posterior [size, trajectories]."""
        mass = np.stack([np.bincount(self.paths[:, t], weights[j], self.free ** 2) for j in range(len(weights))])
        return self.occupancy(mass)


def best_shift_iou(a, b, max_shift=4):
    """IoU between masks a and b after the best integer translation of a (|shift| <= max_shift). [N]"""
    n, height, width = a.shape
    padded = F.pad(a.float(), (max_shift,) * 4)
    b_float = b.float()
    best = torch.zeros(n, device=a.device)
    size_a, size_b = a.flatten(1).sum(1).float(), b.flatten(1).sum(1).float()
    for dr in range(2 * max_shift + 1):
        for dc in range(2 * max_shift + 1):
            shifted = padded[:, dr:dr + height, dc:dc + width]
            overlap = (shifted * b_float).flatten(1).sum(1)
            kept = shifted.flatten(1).sum(1)  # pixels of a that stay inside the image
            iou = overlap / (kept + size_b - overlap).clamp(min=1)
            best = torch.maximum(best, torch.where(kept == size_a, iou, torch.zeros_like(iou)))
    return best


def trajectory_set_metrics(samples, truth, available):
    """Joint scores of K imagined future trajectories against the true future.

    samples [N,K,H,P,P] bool, truth [N,H,P,P] bool, available [H] bool (which
    horizons exist). Returns a dict of [N] tensors (per-horizon ones are [N,H]).
    """
    n, count, horizons = samples.shape[:3]
    use = torch.as_tensor(available, device=samples.device)
    s = samples[:, :, use].flatten(3).float()            # [N,K,H',P]
    y = truth[:, use].flatten(2).float()                 # [N,H',P]
    pixels = s.shape[2] * s.shape[3]
    flat_s, flat_y = s.flatten(2), y.flatten(1)
    to_truth = flat_s.sum(2) + flat_y.sum(1, keepdim=True) - 2 * torch.einsum("nkp,np->nk", flat_s, flat_y)
    pairwise = flat_s.sum(2)[:, :, None] + flat_s.sum(2)[:, None, :] - 2 * torch.bmm(flat_s, flat_s.transpose(1, 2))
    off = ~torch.eye(count, dtype=torch.bool, device=s.device)
    energy = ((to_truth / pixels).sqrt().mean(1)
              - .5 * ((pairwise / pixels).clamp(min=0).sqrt() * off).sum((1, 2)) / (count * (count - 1)))
    overlap = torch.einsum("nkhp,nhp->nkh", s, y)
    union = s.sum(3) + y.sum(2)[:, None] - overlap
    iou = overlap / union.clamp(min=1)                   # [N,K,H']
    frequency = s.mean(1)                                # [N,H',P]
    squared = (frequency - y) ** 2
    n_object = y.sum(2)
    balanced = .5 * ((squared * y).sum(2) / n_object.clamp(min=1) + (squared * (1 - y)).sum(2) / (y.shape[2] - n_object))
    valid = structurally_valid(samples[:, :, use].flatten(0, 2)).view(n, count, -1)
    rigid = torch.ones(n, count, dtype=torch.bool, device=s.device)
    kept = samples[:, :, use]
    for h in range(kept.shape[2] - 1):
        rigid &= (best_shift_iou(kept[:, :, h].flatten(0, 1), kept[:, :, h + 1].flatten(0, 1)) >= .9).view(n, count)
    return {
        "energy_score": energy,
        "nearest_error": to_truth.amin(1) / pixels,
        "best_mean_iou": iou.mean(2).amax(1),
        "coverage_all_iou90": (iou >= .9).all(2).any(1).float(),
        "consistent_rate": (valid.all(2) & rigid).float().mean(1),
        "valid_rate": valid.float().mean((1, 2)),
        "horizon_brier": squared.mean(2),
        "horizon_balanced_brier": balanced,
    }
