"""Stage 7.5 belief revision over catalog trajectory hypotheses.

A hypothesis is h = (template, start position, velocity). Its whole trajectory
follows from the supplied Stage 7.1 transition, so believing h means imagining
one complete moving object. There are 2 x 2,500 x 12 = 60,000 familiar
hypotheses, few enough to compute the exact posterior for comparison.

Evidence enters as per-frame score maps over (template, position) placements:
the log-likelihood of a trajectory is the sum of the scores of the placements
it passes through. Particle methods approximate the exact posterior with N
imagined hypotheses and differ only in how they create and keep them.
"""
from functools import lru_cache

import numpy as np
import torch
import torch.nn.functional as F

from src.underwater_benchmark import CARDINAL_VELOCITIES, RESOLUTION, STEPS
from src.underwater_environment import ObjectState, SceneConfig, transition
from src.underwater_reference import softmax, trajectory_table

METHODS = ("fresh", "persistent", "resample", "regenerative")


@lru_cache(maxsize=4)
def velocity_table(size, velocities=CARDINAL_VELOCITIES, steps=STEPS, resolution=RESOLUTION):
    """Velocity index of every (velocity, start) trajectory at every frame (same order as trajectory_table)."""
    free = resolution - size + 1
    scene = SceneConfig(resolution=resolution, object_size=size, steps=steps)
    table = np.zeros((len(velocities) * free * free, steps), dtype=np.int32)
    row = 0
    for vr, vc in velocities:
        for start in range(free * free):
            state = ObjectState("any", start // free, start % free, vr, vc, 3.)
            for t in range(steps):
                table[row, t] = velocities.index((state.velocity_row, state.velocity_col))
                state = transition(state, scene)
            row += 1
    return table


class TrajectoryCatalog:
    """All familiar trajectory hypotheses. Index h = template * rows + row."""

    def __init__(self, templates, velocities=CARDINAL_VELOCITIES, steps=STEPS):
        self.templates = np.asarray(templates, dtype=bool)
        self.count = len(self.templates)
        size = self.templates.shape[-1]
        self.free = RESOLUTION - size + 1
        self.positions = trajectory_table(size, tuple(velocities), steps)
        self.velocity = velocity_table(size, tuple(velocities), steps)
        self.rows = len(self.positions)
        self.size = self.count * self.rows
        self.velocities = len(velocities)
        # Current catalog state (template, velocity, position) of every hypothesis at every frame,
        # in the order used by the Stage 7.3 structured model.
        template = np.repeat(np.arange(self.count), self.rows)[:, None]
        rows = np.tile(np.arange(self.rows), self.count)
        self.state = (template * self.velocities + self.velocity[rows]) * self.free ** 2 + self.positions[rows]
        self.state_count = [np.bincount(self.state[:, t], minlength=self.count * self.velocities * self.free ** 2)
                            for t in range(steps)]
        self.by_state = [np.argsort(self.state[:, t], kind="stable") for t in range(steps)]
        self.state_start = [np.concatenate([[0], np.cumsum(c)]) for c in self.state_count]

    def template_of(self, h):
        return np.asarray(h) // self.rows

    def placement(self, h, t):
        """(template, flat position) of hypotheses h at frame t."""
        h = np.asarray(h)
        return h // self.rows, self.positions[h % self.rows, t]

    def trajectory_scores(self, evidence, t):
        """Score of every hypothesis at frame t: evidence [J, positions] -> [size]."""
        return evidence[:, self.positions[:, t]].reshape(-1)

    def frame_scores(self, evidence):
        """Scores of every hypothesis for every frame: list of [size] arrays (computed once, reused)."""
        return [self.trajectory_scores(evidence[t], t) for t in range(len(evidence))]

    def placement_mass(self, h, weights, t):
        """Weight summed onto each (template, position) placement at frame t: [J * positions]."""
        j, position = self.placement(h, t)
        return np.bincount(j * self.free ** 2 + position, weights, self.count * self.free ** 2)

    def occupancy_from_mass(self, mass):
        kernel = torch.from_numpy(self.templates[:, None].astype(np.float64))
        mass = torch.from_numpy(mass.reshape(1, self.count, self.free, self.free))
        return F.conv_transpose2d(mass, kernel)[0, 0].numpy()

    def occupancy(self, h, weights, t):
        """Weighted occupancy map of hypotheses h at frame t."""
        return self.occupancy_from_mass(self.placement_mass(h, weights, t))


def learned_evidence(prob, visible, base_rate, templates, beta):
    """Tempered evidence maps from a frame-only occupancy model, [T, J, positions].

    Treats the model's per-pixel output q as p(occupied | this frame) and turns it
    into a likelihood ratio against its training base rate: log L(mask) =
    beta * sum over visible pixels in the mask of [logit q - logit base]. Hidden
    pixels contribute nothing, so imagination is never rewarded by invented
    evidence. beta < 1 compensates for treating neighbouring pixels as independent.
    """
    q = np.clip(prob, 1e-6, 1 - 1e-6)
    base = np.clip(base_rate, 1e-6, 1 - 1e-6)
    field = np.where(visible, np.log(q / (1 - q)) - np.log(base / (1 - base)), 0.)
    scores = F.conv2d(torch.from_numpy(field[:, None]), torch.from_numpy(templates[:, None].astype(np.float64)))
    return beta * scores.flatten(2).numpy()


def exact_posterior(scores, log_prior):
    """Exact log posterior over all hypotheses after each frame (scores from catalog.frame_scores)."""
    total = log_prior.copy()
    out = []
    for frame_scores in scores:
        total = total + frame_scores
        top = total.max()
        out.append(total - top - np.log(np.exp(total - top).sum()))
    return out


class Proposal:
    """Amortized proposal over trajectories from a current-state distribution.

    q(h) = (1 - uniform) * q_state(state of h at t) / (number of hypotheses in that
    state) + uniform / size. The uniform part gives every hypothesis non-zero
    probability. States no hypothesis can be in at frame t are dropped first.
    """

    def __init__(self, catalog, state_probabilities, t, uniform=.1):
        self.catalog, self.t, self.uniform = catalog, t, uniform
        counts = catalog.state_count[t]
        q = np.where(counts > 0, state_probabilities, 0.)
        self.state_q = q / q.sum()
        self.cumulative = np.cumsum(self.state_q)  # for fast sampling by inverse CDF

    def log_prob(self, h):
        state = self.catalog.state[h, self.t]
        learned = self.state_q[state] / np.maximum(self.catalog.state_count[self.t][state], 1)
        return np.log((1 - self.uniform) * learned + self.uniform / self.catalog.size)

    def sample(self, count, rng):
        catalog = self.catalog
        from_states = rng.random(count) >= self.uniform
        out = rng.integers(catalog.size, size=count)
        draws = rng.random(int(from_states.sum())) * self.cumulative[-1]
        states = np.minimum(np.searchsorted(self.cumulative, draws, side="right"), len(self.state_q) - 1)
        offsets = (rng.random(len(states)) * catalog.state_count[self.t][states]).astype(int)
        out[from_states] = catalog.by_state[self.t][catalog.state_start[self.t][states] + offsets]
        return out


def effective_sample_size(log_weights):
    w = np.exp(log_weights - log_weights.max())
    w /= w.sum()
    return 1. / np.sum(w ** 2)


def run_particles(method, catalog, scores, log_prior, proposals, particles, rng):
    """Run one particle method over all frames. Returns one record per frame.

    fresh:        new hypotheses from the proposal every frame, importance-weighted
                  against prior x likelihood of all frames so far (no memory).
    persistent:   hypotheses imagined from the prior at frame 0, then only reweighted.
    resample:     persistent + multinomial resampling when ESS < N/2 (no new ideas).
    regenerative: resample + an independent Metropolis-Hastings move per particle
                  each frame, proposing from the amortized proposal (new ideas).
    Budget (the Stage 6.5 convention): every method is *allowed* N proposals and
    2N full-history target evaluations per frame. fresh uses N proposals and N
    evaluations; regenerative uses N proposals and 2N evaluations; persistent and
    resample draw and discard their proposals and use N incremental updates. The
    allowance is matched, actual use is not. Each call should get its own `rng`.
    """
    cumulative = log_prior.copy()  # log prior + log likelihood of the frames so far, every hypothesis
    records = []
    for t, frame_scores in enumerate(scores):
        cumulative = cumulative + frame_scores
        proposed = proposals[t].sample(particles, rng)
        accepted = np.zeros(particles, dtype=bool)
        if method == "fresh":
            h = proposed
            log_w = cumulative[h] - proposals[t].log_prob(h)
        elif t == 0:
            # Imagination starts from the agent's (possibly wrong) prior belief.
            prior = np.exp(log_prior - log_prior.max())
            h = rng.choice(catalog.size, size=particles, p=prior / prior.sum())
            log_w = frame_scores[h]
        else:
            log_w = log_w + frame_scores[h]
        if method in ("resample", "regenerative") and effective_sample_size(log_w) < particles / 2:
            # Resample whenever the weights degenerate, including at the first frame.
            w = np.exp(log_w - log_w.max())
            h = h[rng.choice(particles, size=particles, p=w / w.sum())]
            log_w = np.zeros(particles)
        if method == "regenerative":
            # The move leaves the target invariant, so it is valid for weighted particles too.
            log_ratio = (cumulative[proposed] - cumulative[h]
                         + proposals[t].log_prob(h) - proposals[t].log_prob(proposed))
            accepted = np.log(rng.random(particles)) < log_ratio
            h = np.where(accepted, proposed, h)
        weights = np.exp(log_w - log_w.max())
        weights /= weights.sum()
        records.append({"particles": h.copy(), "weights": weights, "ess": float(1. / np.sum(weights ** 2)),
                        "proposed": proposed, "accepted": accepted})
    return records
