"""Privileged simulator-informed reference for the Stage 7.1-v2 renderer (PRIVILEGED).

Same hypothesis space (shape template x start position x velocity), uniform
prior, noise floor (0.01), radiance prior and closed-form radiance integral as the
Stage 7.2 reference (`src/underwater_reference.py`, frozen). This class subclasses
it and replaces only the per-frame sufficient statistics, because the v2
observation model differs.

v2 observation model before noise and clipping (b background, a object, o occluder
radiance, each a constant colour; the edge-padded blur maps constants to constants):

    frame = b + (a - b) * blur(T AND V) + (o - b) * blur(NOT V)

T is the hypothesised occupancy and V the frame's validity mask. The reference
knows b, o, the blur, the noise SD and V, and integrates a out. V sits inside the
blur, so the placement images depend on each frame's mask. With blur(X) = M X M^T
(M the 1-D edge-padded Gaussian matrix of Stage 7.1 `_blur`) and V constant down
each column (true for the 7.1 strip; asserted):

    r      = (frame - b - (o - b) * blur(NOT V)) on valid pixels
    s1[p]  = sum_valid r * blur(T_p AND V) = correlate(template, V * (M^T (V * r) M))
    s2[p]  = sum_valid blur(T_p AND V)^2   = < t^T Gr(r0) t , Gc(c0; V) >_F

with Gr(r0) = M[:, r0:r0+s]^T M[:, r0:r0+s] and Gc(c0; V) = C^T C,
C = diag(v) M[:, c0:c0+s] diag(v[c0:c0+s]). Exact up to float rounding (unit-tested
against brute-force blurs). Clipping to [0, 1] is ignored, as in Stage 7.2.
"""
import numpy as np
import torch
import torch.nn.functional as F

from src.underwater_benchmark import CARDINAL_VELOCITIES, RESOLUTION, STEPS
from src.underwater_environment_v2 import OCCLUDER, occluder_radiance
from src.underwater_reference import SimulatorReference, radiance_prior, trajectory_table


def blur_matrix(sigma, size=RESOLUTION):
    """M such that M @ x is the Stage 7.1 1-D blur of x (edge padding); identity if sigma <= 0."""
    if sigma <= 0:
        return np.eye(size)
    radius = int(np.ceil(3*sigma))
    offsets = np.arange(-radius, radius+1)
    kernel = np.exp(-.5*(offsets/sigma)**2)
    kernel /= kernel.sum()
    matrix = np.zeros((size, size))
    for i in range(size):
        for offset, weight in zip(offsets, kernel):
            matrix[i, min(max(i + offset, 0), size - 1)] += weight
    return matrix


class SimulatorReferenceV2(SimulatorReference):
    """Exact posterior over catalog hypotheses for one optical condition of the v2 renderer."""

    def __init__(self, templates, optics, occluder=OCCLUDER, velocities=CARDINAL_VELOCITIES, steps=STEPS,
                 noise_floor=.01):
        self.names = list(templates)
        self.templates = np.stack([templates[name] for name in self.names]).astype(np.float64)
        self.size = self.templates.shape[-1]
        self.free = RESOLUTION - self.size + 1
        self.matrix = blur_matrix(optics.scattering_sigma * optics.turbidity)
        self.noise_sd = max(optics.noise_std, noise_floor)
        self.background, self.prior_mean, self.prior_sd = radiance_prior(optics)
        self.occluder = occluder_radiance(optics, occluder)
        self.paths = trajectory_table(self.size, tuple(velocities), steps)
        self.velocities = tuple(velocities)
        # Window k of M covers the template rows (or columns) placed at offset k: [free, H, s].
        self.windows = np.stack([self.matrix[:, k:k + self.size] for k in range(self.free)])
        row_gram = np.einsum("kia,kib->kab", self.windows, self.windows)
        # t^T Gr(r0) t for every template and row offset: [templates, free, s, s].
        self.row_factor = np.einsum("jac,kab,jbd->jkcd", self.templates, row_gram, self.templates)
        self.window_validity = np.arange(self.free)[:, None] + np.arange(self.size)[None]  # column index per window

    def residual(self, frame, mask):
        """r = (frame - b - (o - b) * blur(NOT V)) * V, shape [H, W, 3]."""
        valid = mask.astype(np.float64)
        occluded_blur = self.matrix @ (1. - valid) @ self.matrix.T
        return (frame.astype(np.float64) - self.background
                - (self.occluder - self.background) * occluded_blur[..., None]) * valid[..., None]

    def frame_statistics(self, frame, mask):
        """s1 [templates, positions, 3] and s2 [templates, positions] for one frame (v2 model)."""
        columns = mask[0]
        if not (mask == columns[None, :]).all():
            raise ValueError("the v2 reference assumes a validity mask that is constant down each column")
        valid = mask.astype(np.float64)
        residual = self.residual(frame, mask)
        g = np.stack([self.matrix.T @ residual[..., c] @ self.matrix for c in range(3)]) * valid[None]
        s1 = F.conv2d(torch.from_numpy(g[:, None]), torch.from_numpy(self.templates[:, None])).numpy()
        s1 = s1.transpose(1, 2, 3, 0).reshape(len(self.templates), -1, 3)
        v = columns.astype(np.float64)
        windows = v[None, :, None] * self.windows * v[self.window_validity][:, None, :]
        column_gram = np.einsum("kia,kib->kab", windows, windows)
        s2 = np.einsum("jrab,cab->jrc", self.row_factor, column_gram).reshape(len(self.templates), -1)
        return s1, s2
