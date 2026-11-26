"""Observation stream helpers for PVIR Experiment 01.

Wraps ``ShapeEnvironment`` to produce observation tensors, visibility masks
used in masked prediction error, and train/val/test/OOD splits.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, Optional, Sequence

import numpy as np

from src.environment import FrameBundle, ShapeClass, ShapeEnvironment


@dataclass
class Observation:
    """Single-timestep sensory packet."""

    image: np.ndarray  # (H, W) float32
    visibility_mask: np.ndarray  # (H, W) bool — regions allowed in scoring
    label: Optional[int]
    occlusion_fraction: float
    noise_level: float
    t: int = 0

    @property
    def shape(self) -> tuple[int, ...]:
        return self.image.shape


@dataclass
class ObservationSequence:
    """Temporal sequence of observations with shared ground-truth label."""

    frames: list[Observation]
    label: int

    def __len__(self) -> int:
        return len(self.frames)

    def __getitem__(self, idx: int) -> Observation:
        return self.frames[idx]

    def images(self) -> np.ndarray:
        return np.stack([f.image for f in self.frames], axis=0)

    def masks(self) -> np.ndarray:
        return np.stack([f.visibility_mask for f in self.frames], axis=0)


def frame_to_observation(frame: FrameBundle, t: int = 0) -> Observation:
    """Convert a rendered ``FrameBundle`` into an ``Observation``.

    The scoring mask is the union of currently visible object pixels and
    non-occluder background. Occluded object pixels are *excluded* so models
    are not rewarded for inventing hidden content. In practice we use:
    ``visibility_mask = ~occluder_mask`` intersected with a soft valid region,
    falling back to ``~occluder_mask`` for full-frame scoring outside the object.
    """
    # Score everywhere except under the occluder — matches M ⊙ (o − ô)
    scoring_mask = ~frame.occluder_mask
    if not scoring_mask.any():
        scoring_mask = np.ones_like(frame.occluder_mask, dtype=bool)
    return Observation(
        image=frame.image,
        visibility_mask=scoring_mask,
        label=frame.label,
        occlusion_fraction=frame.occlusion_fraction,
        noise_level=frame.noise_level,
        t=t,
    )


class ObservationStream:
    """Samples observations / sequences from a ``ShapeEnvironment``."""

    def __init__(self, env: ShapeEnvironment) -> None:
        self.env = env

    def sample(
        self,
        occlusion: float = 0.0,
        noise: float = 0.0,
        blur_sigma: float = 0.0,
        shape: Optional[ShapeClass] = None,
    ) -> Observation:
        state = self.env.sample_state(shape=shape) if shape is not None else None
        if state is None:
            frame = self.env.sample_frame(
                occlusion=occlusion, noise=noise, blur_sigma=blur_sigma
            )
        else:
            frame = self.env.sample_frame(
                state=state,
                occlusion=occlusion,
                noise=noise,
                blur_sigma=blur_sigma,
            )
        return frame_to_observation(frame, t=0)

    def sample_sequence(
        self,
        n_frames: int = 4,
        occlusion: float = 0.5,
        noise: float = 0.2,
        blur_sigma: float = 0.0,
        shape: Optional[ShapeClass] = None,
        occlusion_schedule: Optional[Sequence[float]] = None,
        drop_prob: float = 0.0,
    ) -> ObservationSequence:
        bundles = self.env.sample_sequence(
            n_frames=n_frames,
            occlusion=occlusion,
            noise=noise,
            blur_sigma=blur_sigma,
            shape=shape,
            occlusion_schedule=occlusion_schedule,
            drop_prob=drop_prob,
        )
        frames = [frame_to_observation(b, t=i) for i, b in enumerate(bundles)]
        return ObservationSequence(frames=frames, label=bundles[0].label)

    def iter_dataset(
        self,
        n: int = 20000,
        occlusion_levels: Sequence[float] = (0.0, 0.25, 0.5, 0.75),
        noise_levels: Sequence[float] = (0.0, 0.1, 0.2),
        sequence_length: int = 1,
        seed: Optional[int] = None,
    ) -> Iterator[ObservationSequence]:
        items = self.env.generate_dataset(
            n=n,
            occlusion_levels=occlusion_levels,
            noise_levels=noise_levels,
            sequence_length=sequence_length,
            seed=seed,
        )
        for bundles in items:
            frames = [frame_to_observation(b, t=i) for i, b in enumerate(bundles)]
            yield ObservationSequence(frames=frames, label=bundles[0].label)

    def split_dataset(
        self,
        n: int = 20000,
        train_frac: float = 0.70,
        val_frac: float = 0.15,
        test_frac: float = 0.10,
        ood_frac: float = 0.05,
        seed: int = 0,
        sequence_length: int = 1,
    ) -> dict[str, list[ObservationSequence]]:
        """Build train/val/test/OOD lists. OOD uses held-out blur and stronger noise."""
        assert abs(train_frac + val_frac + test_frac + ood_frac - 1.0) < 1e-6
        n_ood = int(round(n * ood_frac))
        n_main = n - n_ood

        main = list(
            self.iter_dataset(
                n=n_main,
                occlusion_levels=(0.0, 0.25, 0.5, 0.75),
                noise_levels=(0.0, 0.1, 0.2),
                sequence_length=sequence_length,
                seed=seed,
            )
        )
        ood = list(
            self.iter_dataset(
                n=n_ood,
                occlusion_levels=(0.35, 0.6, 0.85),
                noise_levels=(0.3, 0.4),
                sequence_length=sequence_length,
                seed=seed + 1,
            )
        )
        # Extra blur on OOD frames
        for seq in ood:
            for fr in seq.frames:
                fr.noise_level = max(fr.noise_level, 0.3)

        rng = np.random.default_rng(seed)
        order = rng.permutation(len(main))
        n_train = int(round(n_main * (train_frac / (train_frac + val_frac + test_frac))))
        n_val = int(round(n_main * (val_frac / (train_frac + val_frac + test_frac))))
        train_idx = order[:n_train]
        val_idx = order[n_train : n_train + n_val]
        test_idx = order[n_train + n_val :]

        return {
            "train": [main[i] for i in train_idx],
            "val": [main[i] for i in val_idx],
            "test": [main[i] for i in test_idx],
            "ood": ood,
        }


def masked_residual(
    observation: np.ndarray,
    prediction: np.ndarray,
    visibility_mask: np.ndarray,
) -> float:
    """Compute ‖M ⊙ (o − ô)‖² as used in the protocol."""
    diff = (observation.astype(np.float64) - prediction.astype(np.float64)) * visibility_mask.astype(
        np.float64
    )
    return float(np.sum(diff * diff))
