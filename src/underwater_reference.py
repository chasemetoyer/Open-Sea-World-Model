"""Simulator-informed Bayesian reference (PRIVILEGED; not a learned system).

A hypothesis is (shape template, start position, velocity). The prior is
uniform. The reference knows the Stage 7.1 renderer, the blur sigma, the noise
SD, the background radiance, a shape catalog and the motion family. It does
NOT know the object's color or depth: the object radiance is integrated out.

Why that integral is exact: before noise and clipping, each frame equals
b + (a - b) * blur(occupancy), where b is the background radiance and a the
object radiance (both constant colors; the edge-padded blur keeps constants
constant). The frame is linear in a, so a Gaussian prior on a gives a closed
form. Clipping to [0, 1] is ignored, which is an approximation for dark
channels. Exact enumeration is cheap: 2,500 positions x 12 velocities per shape.
"""
from functools import lru_cache

import numpy as np
import torch
import torch.nn.functional as F

from src.underwater_benchmark import BACKGROUND_RGB, CARDINAL_VELOCITIES, RESOLUTION, STEPS
from src.underwater_environment import ObjectState, OpticalConfig, SceneConfig, _blur, transition

DEPTH_RANGE = (2., 6.)
COLOR_RANGE = (.30, .95)
BACKGROUND_DEPTH = 8.


@lru_cache(maxsize=8)
def trajectory_table(size, velocities=CARDINAL_VELOCITIES, steps=STEPS, resolution=RESOLUTION):
    """Flat position index (row * free + col) of every (velocity, start) at every frame.

    Uses Stage 7.1 `transition`, so wall reflection is exactly the simulator's.
    Rows are ordered velocity-major: row = velocity_index * free**2 + start.
    """
    free = resolution - size + 1
    scene = SceneConfig(resolution=resolution, object_size=size, steps=steps)
    table = np.zeros((len(velocities) * free * free, steps), dtype=np.int32)
    row = 0
    for vr, vc in velocities:
        for start in range(free * free):
            state = ObjectState("any", start // free, start % free, vr, vc, 3.)
            for t in range(steps):
                table[row, t] = state.row * free + state.col
                state = transition(state, scene)
            row += 1
    return table


def blurred_placements(template, sigma, resolution=RESOLUTION):
    """blur(mask) for the template at every top-left position: [positions, H*W] float32."""
    size = template.shape[0]
    free = resolution - size + 1
    rows = np.zeros((free * free, resolution * resolution), dtype=np.float32)
    for position in range(free * free):
        r, c = divmod(position, free)
        mask = np.zeros((resolution, resolution, 1))
        mask[r:r + size, c:c + size, 0] = template
        rows[position] = _blur(mask, sigma)[..., 0].ravel()
    return rows


def radiance_prior(optics, samples=200_000, seed=720800):
    """Background radiance b, and mean/SD of (object radiance - b) per channel.

    Monte Carlo over the generating distribution of color and depth: this is
    privileged knowledge of the simulator, allowed for the reference only.
    """
    rng = np.random.default_rng(seed)
    color = rng.uniform(*COLOR_RANGE, size=(samples, 3))
    depth = rng.uniform(*DEPTH_RANGE, size=(samples, 1))
    attenuation, water = np.asarray(optics.attenuation_rgb), np.asarray(optics.water_rgb)
    transmission = np.exp(-depth * optics.turbidity * attenuation)
    radiance = color * transmission + water * (1 - transmission)
    background_t = np.exp(-BACKGROUND_DEPTH * optics.turbidity * attenuation)
    background = BACKGROUND_RGB.astype(float) * background_t + water * (1 - background_t)
    return background, radiance.mean(0) - background, radiance.std(0)


class SimulatorReference:
    """Exact posterior over catalog hypotheses for one optical condition."""

    def __init__(self, templates, optics, velocities=CARDINAL_VELOCITIES, steps=STEPS, noise_floor=.01):
        self.names = list(templates)
        self.templates = np.stack([templates[name] for name in self.names]).astype(np.float64)
        self.size = self.templates.shape[-1]
        self.free = RESOLUTION - self.size + 1
        sigma = optics.scattering_sigma * optics.turbidity
        self.blurred = np.stack([blurred_placements(t, sigma) for t in self.templates])
        self.blurred_squared = self.blurred ** 2
        self.noise_sd = max(optics.noise_std, noise_floor)
        self.background, self.prior_mean, self.prior_sd = radiance_prior(optics)
        self.paths = trajectory_table(self.size, tuple(velocities), steps)
        self.velocities = tuple(velocities)

    def frame_statistics(self, frame, mask):
        """Sufficient statistics of one frame for every (template, position).

        s1[j, p, c] = sum over valid pixels of (I - b)_c * blur(mask_jp)
        s2[j, p]    = sum over valid pixels of blur(mask_jp)^2
        """
        residual = (frame.astype(np.float64) - self.background) * mask[..., None]
        s1 = self.blurred @ residual.reshape(-1, 3).astype(np.float32)
        s2 = self.blurred_squared @ mask.reshape(-1).astype(np.float32)
        return s1.astype(np.float64), s2.astype(np.float64)

    def log_evidence(self, s1, s2):
        """log p(evidence | hypothesis) up to a shared constant, radiance integrated out."""
        precision = s2[..., None] / self.noise_sd ** 2 + 1 / self.prior_sd ** 2
        linear = s1 / self.noise_sd ** 2 + self.prior_mean / self.prior_sd ** 2
        return (.5 * linear ** 2 / precision - .5 * np.log(self.prior_sd ** 2 * precision)).sum(-1)

    def occupancy(self, position_mass):
        """Turn probability mass over (template, top-left position) into a pixel occupancy map."""
        count = position_mass.shape[0]
        mass = torch.from_numpy(position_mass.reshape(1, count, self.free, self.free))
        kernel = torch.from_numpy(self.templates[:count, None])
        return F.conv_transpose2d(mass, kernel)[0, 0].numpy()

    def run(self, frames, masks, catalogs):
        """Frame-only and temporal posterior occupancy for each frame and catalog.

        `catalogs` maps a label to the number of leading templates it may use
        (e.g. {"familiar": 2, "expanded": 4}). Returns {label: {"frame": [T,H,W],
        "temporal": [T,H,W], "shape_posterior": [T,count]}}. Frame t only uses
        frames 0..t.
        """
        steps = len(frames)
        largest = max(catalogs.values())
        paths_count = self.paths.shape[0]
        total_s1 = np.zeros((largest, paths_count, 3))
        total_s2 = np.zeros((largest, paths_count))
        out = {label: {"frame": np.zeros((steps, RESOLUTION, RESOLUTION)),
                       "temporal": np.zeros((steps, RESOLUTION, RESOLUTION)),
                       "shape_posterior": np.zeros((steps, count))} for label, count in catalogs.items()}
        for t in range(steps):
            s1, s2 = self.frame_statistics(frames[t], masks[t])
            frame_log = self.log_evidence(s1[:largest], s2[:largest])
            positions = self.paths[:, t]
            total_s1 += s1[:largest, positions]
            total_s2 += s2[:largest, positions]
            path_log = self.log_evidence(total_s1, total_s2)
            for label, count in catalogs.items():
                frame_weights = softmax(frame_log[:count])
                out[label]["frame"][t] = self.occupancy(frame_weights)
                path_weights = softmax(path_log[:count])
                mass = np.stack([np.bincount(positions, path_weights[j], self.free ** 2) for j in range(count)])
                out[label]["temporal"][t] = self.occupancy(mass)
                out[label]["shape_posterior"][t] = path_weights.sum(1)
        return out


def softmax(log_weights):
    """Normalize log-weights over all entries of the array."""
    weights = np.exp(log_weights - log_weights.max())
    return weights / weights.sum()
