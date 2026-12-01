"""Stage 8.2 test-time code: PRIVILEGED perfect-geometry references and the test-sequence renderer.

Kept apart from src/underwater_sonar_perception.py (the inputs, regions and baselines that training also uses), so
that a change here cannot alter the training data, the fitted baselines or the training verify.

- `first_hit_outcomes`, `outcome_log_table`, `PlacementCatalog`, `perfect_geometry_posteriors` (PRIVILEGED): Bayes over
  (template, position[, velocity]) given each fine ray's first-hit outcome, with a fixed soft observation model. It is
  NOT the posterior of the sonar image: an exact image likelihood is intractable here (intensity-only observations of
  a speckle field that is correlated across neighbouring cells and static across pings). Every sonar image is a noisy
  function of the first-hit profile and of nuisances that do not depend on the shape or position, so a posterior
  given the exact profile bounds what any sonar-only predictor can achieve when its prior matches the scenes. The
  soft model equals that exact-profile posterior up to the posterior mass on hypotheses whose first-hit outcomes
  differ from the observed ones on some ray (the total-variation distance to it), which the runner reports.
- `render_test_sequence`: a picklable worker that renders one test latent episode at several poses and conditions and
  returns the model inputs, the evaluator-only regions and first-hit outcomes, and a digest of all of them.
"""
import hashlib

import numpy as np
import torch
import torch.nn.functional as F

from src.underwater_benchmark import RESOLUTION, STEPS
from src.underwater_reference import softmax, trajectory_table
from src.underwater_sonar import ACOUSTIC_CONDITIONS, SonarConfig, fan_geometry, first_hits, render_sonar
from src.underwater_sonar_perception import acoustic_regions, sonar_features

# ----------------------------------------------------------------------------- privileged perfect-geometry references

NONE_OFFSET, NEAR_OFFSET = 0, 1   # outcome codes after the range bins: no imaged hit, blocked before min_range


def first_hit_outcomes(ranges, config=SonarConfig()):
    """Canonical observable of each ray's first hit: its range bin inside the window; NONE (= range_bins) if it hits
    nothing or hits at or beyond max_range (the image is then the same); NEAR (= range_bins + 1) if it hits before
    min_range (the whole beam is then shadowed). int16."""
    ranges = np.asarray(ranges, dtype=np.float64)
    width = (config.max_range - config.min_range) / config.range_bins
    out = np.full(ranges.shape, config.range_bins + NONE_OFFSET, dtype=np.int16)
    finite = np.isfinite(ranges)
    inside = finite & (ranges >= config.min_range) & (ranges < config.max_range)
    with np.errstate(invalid="ignore"):
        bins = np.floor((ranges - config.min_range) / width)
    out[inside] = np.minimum(bins[inside], config.range_bins - 1).astype(np.int16)
    out[finite & (ranges < config.min_range)] = config.range_bins + NEAR_OFFSET
    return out


def outcome_log_table(config=SonarConfig(), sigma_bins=1., epsilon=.01):
    """log P(observed outcome | hypothesised outcome), [outcomes, outcomes] (rows observed, columns hypothesised).

    A hypothesised range bin h is observed at bin b with probability (1 - eps) K_h(b) + eps / n, with K_h a Gaussian
    of SD sigma_bins over the range bins, normalized; NONE and NEAR are observed as themselves with probability
    (1 - eps) + eps / n. Every column sums to 1. Fixed before any data (not fitted).
    """
    bins = config.range_bins
    n = bins + 2
    table = np.zeros((n, n))
    b = np.arange(bins)
    for h in range(bins):
        kernel = np.exp(-.5 * ((b - h) / sigma_bins) ** 2)
        table[:bins, h] = (1 - epsilon) * kernel / kernel.sum()
    table[bins + NONE_OFFSET, bins + NONE_OFFSET] = 1 - epsilon
    table[bins + NEAR_OFFSET, bins + NEAR_OFFSET] = 1 - epsilon
    return np.log(table + epsilon / n)


def placement_occupancy(mass, templates):
    """Pixel occupancy from probability mass over (template, top-left position): mass [J, free, free] -> [64, 64]."""
    kernel = torch.from_numpy(np.asarray(templates, dtype=np.float64)[:, None])
    return F.conv_transpose2d(torch.from_numpy(np.ascontiguousarray(mass, dtype=np.float64)[None]), kernel)[0, 0].numpy()


def template_outcomes(task):
    """Picklable worker: task = (template [s, s] bool, pose, config). For every top-left position p (row-major) the
    rays whose first-hit outcome is not NONE: returns (position, ray, outcome) int64 arrays."""
    template, pose, config = task
    size = template.shape[0]
    free = RESOLUTION - size + 1
    none = config.range_bins + NONE_OFFSET
    directions = fan_geometry(config, pose).directions
    position, ray, outcome = [], [], []
    for p in range(free * free):
        r, c = divmod(p, free)
        occupancy = np.zeros((RESOLUTION, RESOLUTION), dtype=bool)
        occupancy[r:r + size, c:c + size] = template
        o = first_hit_outcomes(first_hits(occupancy, pose, directions)[0], config)
        hit = np.nonzero(o != none)[0]
        position.append(np.full(len(hit), p, dtype=np.int64))
        ray.append(hit.astype(np.int64))
        outcome.append(o[hit].astype(np.int64))
    return np.concatenate(position), np.concatenate(ray), np.concatenate(outcome)


class PlacementCatalog:
    """PRIVILEGED. First-hit outcomes of every (template, top-left position) at one sonar pose, stored sparsely.

    templates: {name: [s, s] bool}, all the same size s. Velocity sets give path tables (Stage 7.2
    `trajectory_table`, i.e. the simulator's own wall reflection). `mapper` may be a process pool's map; the result
    does not depend on it.
    """

    def __init__(self, templates, pose, config=SonarConfig(), velocity_sets=None, mapper=map):
        self.names = list(templates)
        self.templates = np.stack([np.asarray(templates[n], dtype=bool) for n in self.names])
        self.size = self.templates.shape[-1]
        self.free = RESOLUTION - self.size + 1
        self.pose, self.config = pose, config
        self.none = config.range_bins + NONE_OFFSET
        positions = self.free * self.free
        parts = list(mapper(template_outcomes, [(t, pose, config) for t in self.templates]))
        self.owner = np.concatenate([j * positions + p for j, (p, _, _) in enumerate(parts)])
        self.ray = np.concatenate([r for _, r, _ in parts])
        self.outcome = np.concatenate([o for _, _, o in parts])
        self.paths = {name: trajectory_table(self.size, tuple(v), STEPS) for name, v in (velocity_sets or {}).items()}

    @property
    def count(self):
        return len(self.templates) * self.free * self.free

    def log_likelihood(self, observed, table):
        """Sum over rays of log P(observed outcome | placement outcome): [J, free*free]."""
        observed = np.asarray(observed, dtype=np.int64)
        base = table[observed, self.none].sum()
        delta = table[observed[self.ray], self.outcome] - table[observed[self.ray], self.none]
        return (base + np.bincount(self.owner, weights=delta, minlength=self.count)).reshape(len(self.templates), -1)

    def mismatches(self, observed):
        """Number of rays whose placement outcome differs from the observed outcome: [J, free*free] int."""
        observed = np.asarray(observed, dtype=np.int64)
        base = int((observed != self.none).sum())
        delta = (observed[self.ray] != self.outcome).astype(np.int64) - (observed[self.ray] != self.none)
        counts = np.bincount(self.owner, weights=delta, minlength=self.count)   # integer-valued floats: exact
        return (base + np.rint(counts).astype(np.int64)).reshape(len(self.templates), -1)


def perfect_geometry_posteriors(catalog, observed, table, motion, templates=None, frame_only=True, off_mass=True):
    """PRIVILEGED posterior occupancies of one sequence given its observed first-hit outcomes [T, rays].

    templates: indices into the catalog (default all), uniform prior over them. Frame-only: the posterior over
    (template, position) at frame t alone, with the exact prior marginal of the position at t (the share of paths
    of `motion` that are there at t). Temporal: the posterior over paths (template, start, velocity) given frames
    0..t, uniform prior. Returns frame [T,64,64] (None unless frame_only), temporal [T,64,64], and for each the
    posterior mass on hypotheses whose outcomes differ from the observed ones on at least one ray ([T] each; None
    unless off_mass).
    """
    paths = catalog.paths[motion]
    chosen = np.arange(len(catalog.templates)) if templates is None else np.asarray(templates)
    shapes = catalog.templates[chosen]
    steps = len(observed)
    positions = catalog.free * catalog.free
    frame = np.zeros((steps, RESOLUTION, RESOLUTION)) if frame_only else None
    temporal = np.zeros((steps, RESOLUTION, RESOLUTION))
    off_frame = np.zeros(steps) if (off_mass and frame_only) else None
    off_temporal = np.zeros(steps) if off_mass else None
    path_ll = np.zeros((len(chosen), len(paths)))
    path_miss = np.zeros((len(chosen), len(paths)), dtype=np.int64)
    for t in range(steps):
        ll = catalog.log_likelihood(observed[t], table)[chosen]                     # [J, P]
        miss = catalog.mismatches(observed[t])[chosen] if off_mass else None
        if frame_only:
            counts = np.bincount(paths[:, t], minlength=positions).astype(np.float64)
            with np.errstate(divide="ignore"):
                log_prior = np.log(counts / counts.sum())
            w = softmax(ll + log_prior[None])
            frame[t] = placement_occupancy(w.reshape(len(chosen), catalog.free, catalog.free), shapes)
            if off_mass:
                off_frame[t] = w[miss > 0].sum()
        path_ll += ll[:, paths[:, t]]
        wp = softmax(path_ll)
        mass = np.stack([np.bincount(paths[:, t], wp[j], positions) for j in range(len(chosen))])
        temporal[t] = placement_occupancy(mass.reshape(len(chosen), catalog.free, catalog.free), shapes)
        if off_mass:
            path_miss += miss[:, paths[:, t]]
            off_temporal[t] = wp[path_miss > 0].sum()
    return frame, temporal, off_frame, off_temporal


def render_test_sequence(task):
    """Picklable worker: one test latent episode rendered at several poses and acoustic conditions.

    task = (latent, {pose name: SonarPose}, {pose name: [condition names]}, config). Returns features
    {(pose, condition): [T,64,64,3]}, regions {pose: [T,64,64] int8}, first-hit outcomes {pose: [T, rays] int16}
    and the SHA-256 of every sonar image, region map and outcome array, in a fixed order.
    """
    latent, poses, pose_conditions, config = task
    digest = hashlib.sha256()
    features, regions, outcomes = {}, {}, {}
    for pose_name, names in pose_conditions.items():
        packets, truth = render_sonar(latent, poses[pose_name], config, {c: ACOUSTIC_CONDITIONS[c] for c in names})
        for c in names:
            images = np.ascontiguousarray(packets[c].images)
            digest.update(images.tobytes())
            features[(pose_name, c)] = sonar_features(images, poses[pose_name], config)
        regions[pose_name] = acoustic_regions(truth)
        outcomes[pose_name] = first_hit_outcomes(truth.first_hit_range, config)
        digest.update(regions[pose_name].tobytes())
        digest.update(outcomes[pose_name].tobytes())
    return {"features": features, "regions": regions, "outcomes": outcomes, "sha256": digest.hexdigest()}


def surface_completion(observed, lit, templates):
    """EVALUATOR-ONLY familiar completion anchored on the acoustic evidence, per frame: [T, 64, 64] bool.

    The familiar template placement that covers the most observed object pixels; ties go to the fewest wholly lit
    pixels covered, then to the first maximum in (template, row, column) order (so a square and a triangle with the
    same front and the same lit count resolve to the first template, the square). observed and lit are [T, 64, 64]
    bool, templates [J, s, s] bool.

    Why not Stage 7.2 `familiar_completion` (+1 observed, -1 lit, equal weights): with sonar evidence the observed
    outline is thin and surrounded by lit floor, so for an unfamiliar shape every placement that covers the outline
    also covers more lit pixels, and the maximum is an arbitrary placement entirely in shadow (found on the first
    power pilot, smoke seed). Forcing means a familiar template behind the observed surface, so the surface comes first.
    """
    observed, lit = np.asarray(observed, dtype=bool), np.asarray(lit, dtype=bool)
    templates = np.asarray(templates, dtype=bool)
    steps, size = len(observed), templates.shape[-1]
    free = RESOLUTION - size + 1
    weight = float(RESOLUTION * RESOLUTION)        # one more observed pixel outweighs any number of lit pixels
    field = weight * observed.astype(np.float64) - lit.astype(np.float64)      # integer-valued: sums are exact
    scores = F.conv2d(torch.from_numpy(field[:, None]), torch.from_numpy(templates[:, None].astype(np.float64)))
    best = scores.reshape(steps, -1).argmax(1).numpy()
    completion = np.zeros((steps, RESOLUTION, RESOLUTION), dtype=bool)
    for t, index in enumerate(best):
        j, position = divmod(int(index), free * free)
        r, c = divmod(position, free)
        completion[t, r:r + size, c:c + size] = templates[j]
    return completion
