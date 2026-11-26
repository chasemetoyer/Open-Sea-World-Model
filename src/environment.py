"""Synthetic shape environment for Predictive Visual Internal Reasoning (PVIR).

Generates circles, triangles, squares, and ellipses with controlled occlusion,
noise, blur, and short motion sequences. Occlusion is measured as the fraction
of *object* pixels covered, not image-area coverage.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Optional, Sequence, Tuple

import numpy as np


class ShapeClass(IntEnum):
    CIRCLE = 0
    TRIANGLE = 1
    SQUARE = 2
    ELLIPSE = 3


CLASS_NAMES: Tuple[str, ...] = ("circle", "triangle", "square", "ellipse")


@dataclass
class ObjectState:
    """Ground-truth latent state of a single synthetic object."""

    shape: ShapeClass
    cx: float
    cy: float
    size: float
    rotation: float  # radians
    vx: float = 0.0
    vy: float = 0.0
    intensity: float = 1.0

    def step(self) -> "ObjectState":
        return ObjectState(
            shape=self.shape,
            cx=self.cx + self.vx,
            cy=self.cy + self.vy,
            size=self.size,
            rotation=self.rotation,
            vx=self.vx,
            vy=self.vy,
            intensity=self.intensity,
        )


@dataclass
class FrameBundle:
    """One rendered frame with full supervision for experiments."""

    image: np.ndarray  # (H, W) float32 in [0, 1]
    object_mask: np.ndarray  # (H, W) bool — true object pixels before occlusion
    visibility_mask: np.ndarray  # (H, W) bool — object pixels still visible
    occluder_mask: np.ndarray  # (H, W) bool
    label: int
    state: ObjectState
    occlusion_fraction: float  # fraction of object pixels occluded
    noise_level: float


class ShapeEnvironment:
    """Programmatic generator for Experiment 01 synthetic data."""

    def __init__(
        self,
        height: int = 64,
        width: int = 64,
        seed: Optional[int] = None,
        bg_level: float = 0.1,
    ) -> None:
        self.height = height
        self.width = width
        self.bg_level = bg_level
        self.rng = np.random.default_rng(seed)
        self.class_names = CLASS_NAMES

    # ------------------------------------------------------------------ sampling

    def sample_state(
        self,
        shape: Optional[ShapeClass] = None,
        with_motion: bool = False,
    ) -> ObjectState:
        if shape is None:
            shape = ShapeClass(int(self.rng.integers(0, len(ShapeClass))))
        margin = 12.0
        size = float(self.rng.uniform(10.0, 22.0))
        cx = float(self.rng.uniform(margin, self.width - margin))
        cy = float(self.rng.uniform(margin, self.height - margin))
        rotation = float(self.rng.uniform(0.0, 2.0 * np.pi))
        vx = float(self.rng.uniform(-1.5, 1.5)) if with_motion else 0.0
        vy = float(self.rng.uniform(-1.5, 1.5)) if with_motion else 0.0
        intensity = float(self.rng.uniform(0.75, 1.0))
        return ObjectState(shape, cx, cy, size, rotation, vx, vy, intensity)

    def sample_frame(
        self,
        state: Optional[ObjectState] = None,
        occlusion: float = 0.0,
        noise: float = 0.0,
        blur_sigma: float = 0.0,
        missing: bool = False,
    ) -> FrameBundle:
        """Render one observation. ``occlusion`` is target fraction of object pixels hidden."""
        if state is None:
            state = self.sample_state()
        if missing:
            blank = np.full((self.height, self.width), self.bg_level, dtype=np.float32)
            empty = np.zeros((self.height, self.width), dtype=bool)
            return FrameBundle(
                image=blank,
                object_mask=empty,
                visibility_mask=empty,
                occluder_mask=empty,
                label=int(state.shape),
                state=state,
                occlusion_fraction=1.0,
                noise_level=noise,
            )

        object_mask = self._rasterize(state)
        occluder_mask = self._make_occluder(object_mask, target_fraction=occlusion)
        visible_object = object_mask & ~occluder_mask
        obj_count = max(int(object_mask.sum()), 1)
        actual_occ = float((object_mask & occluder_mask).sum() / obj_count)

        image = np.full((self.height, self.width), self.bg_level, dtype=np.float32)
        image[visible_object] = state.intensity
        # Mild background texture so models cannot rely on perfect flat fields
        image = image + self.rng.normal(0.0, 0.02, size=image.shape).astype(np.float32)
        if blur_sigma > 0:
            image = self._gaussian_blur(image, blur_sigma)
        if noise > 0:
            image = image + self.rng.normal(0.0, noise, size=image.shape).astype(np.float32)
        image = np.clip(image, 0.0, 1.0).astype(np.float32)

        visibility_mask = visible_object
        return FrameBundle(
            image=image,
            object_mask=object_mask,
            visibility_mask=visibility_mask,
            occluder_mask=occluder_mask,
            label=int(state.shape),
            state=state,
            occlusion_fraction=actual_occ,
            noise_level=noise,
        )

    def sample_sequence(
        self,
        n_frames: int = 4,
        occlusion: float = 0.5,
        noise: float = 0.2,
        blur_sigma: float = 0.0,
        shape: Optional[ShapeClass] = None,
        occlusion_schedule: Optional[Sequence[float]] = None,
        drop_prob: float = 0.0,
    ) -> list[FrameBundle]:
        """Short temporal sequence with shared identity and optional motion."""
        state = self.sample_state(shape=shape, with_motion=True)
        frames: list[FrameBundle] = []
        for t in range(n_frames):
            occ = (
                float(occlusion_schedule[t])
                if occlusion_schedule is not None
                else occlusion
            )
            missing = bool(self.rng.random() < drop_prob)
            frames.append(
                self.sample_frame(
                    state=state,
                    occlusion=occ,
                    noise=noise,
                    blur_sigma=blur_sigma,
                    missing=missing,
                )
            )
            state = state.step()
            # Keep object roughly in frame
            state.cx = float(np.clip(state.cx, 8.0, self.width - 8.0))
            state.cy = float(np.clip(state.cy, 8.0, self.height - 8.0))
        return frames

    def generate_dataset(
        self,
        n: int = 20000,
        occlusion_levels: Sequence[float] = (0.0, 0.25, 0.5, 0.75),
        noise_levels: Sequence[float] = (0.0, 0.1, 0.2),
        sequence_length: int = 1,
        seed: Optional[int] = None,
    ) -> list[list[FrameBundle]]:
        """Generate ~n items (images or sequences) with a grid of corruptions."""
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        items: list[list[FrameBundle]] = []
        per_cell = max(1, n // (len(occlusion_levels) * len(noise_levels)))
        for occ in occlusion_levels:
            for noise in noise_levels:
                for _ in range(per_cell):
                    if sequence_length <= 1:
                        items.append(
                            [self.sample_frame(occlusion=float(occ), noise=float(noise))]
                        )
                    else:
                        items.append(
                            self.sample_sequence(
                                n_frames=sequence_length,
                                occlusion=float(occ),
                                noise=float(noise),
                            )
                        )
                if len(items) >= n:
                    return items[:n]
        return items[:n]

    # ---------------------------------------------------------------- rasterize

    def _rasterize(self, state: ObjectState) -> np.ndarray:
        ys, xs = np.mgrid[0 : self.height, 0 : self.width]
        xs = xs.astype(np.float64)
        ys = ys.astype(np.float64)
        dx = xs - state.cx
        dy = ys - state.cy
        c, s = np.cos(-state.rotation), np.sin(-state.rotation)
        xr = c * dx - s * dy
        yr = s * dx + c * dy

        if state.shape == ShapeClass.CIRCLE:
            mask = (xr * xr + yr * yr) <= (state.size * state.size)
        elif state.shape == ShapeClass.ELLIPSE:
            a, b = state.size, state.size * 0.55
            mask = (xr * xr) / (a * a) + (yr * yr) / (b * b) <= 1.0
        elif state.shape == ShapeClass.SQUARE:
            half = state.size * 0.75
            mask = (np.abs(xr) <= half) & (np.abs(yr) <= half)
        elif state.shape == ShapeClass.TRIANGLE:
            # Equilateral-ish triangle in local coords
            half = state.size
            mask = (yr >= -half * 0.5) & (yr <= half) & (
                np.abs(xr) <= (half - (yr + half * 0.5) * 0.5)
            )
        else:
            raise ValueError(f"Unknown shape: {state.shape}")
        return mask.astype(bool)

    def render_clean(self, state: ObjectState) -> np.ndarray:
        """Render a clean template image for a hypothesized state (no occlusion/noise)."""
        mask = self._rasterize(state)
        image = np.full((self.height, self.width), self.bg_level, dtype=np.float32)
        image[mask] = state.intensity
        return image

    def _make_occluder(self, object_mask: np.ndarray, target_fraction: float) -> np.ndarray:
        """Build an occluder that covers approximately ``target_fraction`` of object pixels."""
        occluder = np.zeros_like(object_mask, dtype=bool)
        target_fraction = float(np.clip(target_fraction, 0.0, 1.0))
        if target_fraction <= 0.0 or not object_mask.any():
            return occluder

        ys, xs = np.where(object_mask)
        cy = float(ys.mean())
        cx = float(xs.mean())
        # Random bar / blob centered near the object
        angle = float(self.rng.uniform(0, 2 * np.pi))
        thickness = float(self.rng.uniform(6.0, 14.0))
        length = float(self.rng.uniform(18.0, max(19.0, self.width * 0.8)))

        yy, xx = np.mgrid[0 : self.height, 0 : self.width]
        dx, dy = xx - cx, yy - cy
        c, s = np.cos(angle), np.sin(angle)
        local_x = c * dx + s * dy
        local_y = -s * dx + c * dy
        candidate = (np.abs(local_y) <= thickness / 2.0) & (np.abs(local_x) <= length / 2.0)

        # Grow/shrink via random disk if bar under/over-shoots badly
        obj_idx = np.flatnonzero(object_mask.ravel())
        covered = int((object_mask & candidate).sum())
        desired = int(round(target_fraction * object_mask.sum()))
        if covered < desired:
            # Add random object pixels until near target
            uncovered = obj_idx[~(candidate.ravel()[obj_idx])]
            need = min(len(uncovered), desired - covered)
            if need > 0:
                pick = self.rng.choice(uncovered, size=need, replace=False)
                add = np.zeros_like(object_mask)
                add.ravel()[pick] = True
                # Dilate slightly into background so occluder is contiguous-ish
                candidate = candidate | add | self._dilate(add, 1)
        elif covered > desired * 1.25 and desired > 0:
            covered_idx = np.flatnonzero((object_mask & candidate).ravel())
            keep = min(len(covered_idx), desired)
            drop = self.rng.choice(covered_idx, size=len(covered_idx) - keep, replace=False)
            candidate = candidate.copy()
            candidate.ravel()[drop] = False

        return candidate

    @staticmethod
    def _dilate(mask: np.ndarray, radius: int) -> np.ndarray:
        if radius <= 0:
            return mask
        out = mask.copy()
        h, w = mask.shape
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if dx == 0 and dy == 0:
                    continue
                shifted = np.zeros_like(mask)
                y0, y1 = max(0, dy), min(h, h + dy)
                x0, x1 = max(0, dx), min(w, w + dx)
                sy0, sy1 = max(0, -dy), min(h, h - dy)
                sx0, sx1 = max(0, -dx), min(w, w - dx)
                shifted[y0:y1, x0:x1] = mask[sy0:sy1, sx0:sx1]
                out |= shifted
        return out

    @staticmethod
    def _gaussian_blur(image: np.ndarray, sigma: float) -> np.ndarray:
        """Separable Gaussian blur without SciPy dependency."""
        radius = max(1, int(3 * sigma))
        x = np.arange(-radius, radius + 1, dtype=np.float64)
        kernel = np.exp(-(x * x) / (2 * sigma * sigma))
        kernel /= kernel.sum()
        pad = radius
        padded = np.pad(image, ((0, 0), (pad, pad)), mode="edge")
        tmp = np.apply_along_axis(
            lambda m: np.convolve(m, kernel, mode="valid"), axis=1, arr=padded
        )
        padded = np.pad(tmp, ((pad, pad), (0, 0)), mode="edge")
        out = np.apply_along_axis(
            lambda m: np.convolve(m, kernel, mode="valid"), axis=0, arr=padded
        )
        return out.astype(np.float32)
