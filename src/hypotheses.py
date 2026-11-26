"""Hypothesis generation and predicted observations for PVIR.

System C uses explicit class-level (and optionally pose-sampled) hypotheses.
Systems D/E will later replace template rendering with learned generators while
keeping the same ``Hypothesis`` / ``HypothesisSet`` interfaces.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Sequence

import numpy as np

from src.environment import CLASS_NAMES, ObjectState, ShapeClass, ShapeEnvironment


@dataclass
class Hypothesis:
    """One candidate explanation of what is being observed."""

    hypothesis_id: int
    class_id: int
    class_name: str
    state: ObjectState
    predicted_image: np.ndarray  # clean template ô
    prior: float = 1.0
    meta: dict = field(default_factory=dict)

    @property
    def label(self) -> int:
        return self.class_id


@dataclass
class HypothesisSet:
    """Competing hypotheses H_t = {h_1, ..., h_K}."""

    hypotheses: list[Hypothesis]

    def __len__(self) -> int:
        return len(self.hypotheses)

    def __iter__(self):
        return iter(self.hypotheses)

    def __getitem__(self, idx: int) -> Hypothesis:
        return self.hypotheses[idx]

    @property
    def class_ids(self) -> list[int]:
        return [h.class_id for h in self.hypotheses]

    def priors(self) -> np.ndarray:
        p = np.array([h.prior for h in self.hypotheses], dtype=np.float64)
        s = p.sum()
        if s <= 0:
            return np.ones(len(p), dtype=np.float64) / max(len(p), 1)
        return p / s

    def predicted_stack(self) -> np.ndarray:
        return np.stack([h.predicted_image for h in self.hypotheses], axis=0)

    @classmethod
    def from_classes(
        cls,
        class_names: Sequence[str] = CLASS_NAMES,
        env: Optional[ShapeEnvironment] = None,
        height: int = 64,
        width: int = 64,
        center: bool = True,
        size: float = 16.0,
        prior: Optional[Sequence[float]] = None,
    ) -> "HypothesisSet":
        """One canonical template per class (System C / E baseline proposals)."""
        if env is None:
            env = ShapeEnvironment(height=height, width=width, seed=0)
        priors = (
            list(prior)
            if prior is not None
            else [1.0 / len(class_names)] * len(class_names)
        )
        hyps: list[Hypothesis] = []
        for i, name in enumerate(class_names):
            shape = ShapeClass(i)
            cx = env.width / 2.0 if center else float(env.width / 2.0)
            cy = env.height / 2.0 if center else float(env.height / 2.0)
            state = ObjectState(
                shape=shape,
                cx=cx,
                cy=cy,
                size=size,
                rotation=0.0,
                intensity=1.0,
            )
            pred = env.render_clean(state)
            hyps.append(
                Hypothesis(
                    hypothesis_id=i,
                    class_id=i,
                    class_name=name,
                    state=state,
                    predicted_image=pred,
                    prior=float(priors[i]),
                )
            )
        return cls(hypotheses=hyps)

    @classmethod
    def sample_pose_hypotheses(
        cls,
        env: ShapeEnvironment,
        k_per_class: int = 3,
        class_names: Sequence[str] = CLASS_NAMES,
        seed: Optional[int] = None,
        prior_scale: float = 1.0,
    ) -> "HypothesisSet":
        """Multiple pose/size candidates per class (multi-hypothesis imagination prior)."""
        rng = np.random.default_rng(seed)
        hyps: list[Hypothesis] = []
        hid = 0
        n = len(class_names) * k_per_class
        prior = prior_scale / n
        for class_id, name in enumerate(class_names):
            for _ in range(k_per_class):
                state = ObjectState(
                    shape=ShapeClass(class_id),
                    cx=float(rng.uniform(12.0, env.width - 12.0)),
                    cy=float(rng.uniform(12.0, env.height - 12.0)),
                    size=float(rng.uniform(10.0, 22.0)),
                    rotation=float(rng.uniform(0.0, 2.0 * np.pi)),
                    intensity=float(rng.uniform(0.75, 1.0)),
                )
                hyps.append(
                    Hypothesis(
                        hypothesis_id=hid,
                        class_id=class_id,
                        class_name=name,
                        state=state,
                        predicted_image=env.render_clean(state),
                        prior=prior,
                        meta={"pose_sample": True},
                    )
                )
                hid += 1
        return cls(hypotheses=hyps)

    def single_best_by_prior(self) -> "HypothesisSet":
        """Collapse to System D: keep only the highest-prior hypothesis."""
        best = max(self.hypotheses, key=lambda h: h.prior)
        return HypothesisSet(
            hypotheses=[
                Hypothesis(
                    hypothesis_id=0,
                    class_id=best.class_id,
                    class_name=best.class_name,
                    state=best.state,
                    predicted_image=best.predicted_image,
                    prior=1.0,
                    meta=dict(best.meta),
                )
            ]
        )

    def regenerate_low_likelihood(
        self,
        env: ShapeEnvironment,
        likelihoods: np.ndarray,
        threshold: float,
        seed: Optional[int] = None,
    ) -> "HypothesisSet":
        """Replace hypotheses with likelihood below ``threshold`` (H4 revision)."""
        rng = np.random.default_rng(seed)
        new_hyps: list[Hypothesis] = []
        for h, lik in zip(self.hypotheses, likelihoods):
            if lik >= threshold:
                new_hyps.append(h)
                continue
            state = ObjectState(
                shape=ShapeClass(int(rng.integers(0, len(CLASS_NAMES)))),
                cx=float(rng.uniform(12.0, env.width - 12.0)),
                cy=float(rng.uniform(12.0, env.height - 12.0)),
                size=float(rng.uniform(10.0, 22.0)),
                rotation=float(rng.uniform(0.0, 2.0 * np.pi)),
                intensity=float(rng.uniform(0.75, 1.0)),
            )
            new_hyps.append(
                Hypothesis(
                    hypothesis_id=h.hypothesis_id,
                    class_id=int(state.shape),
                    class_name=CLASS_NAMES[int(state.shape)],
                    state=state,
                    predicted_image=env.render_clean(state),
                    prior=h.prior,
                    meta={"regenerated": True},
                )
            )
        return HypothesisSet(hypotheses=new_hyps)


def predict_observation(hypothesis: Hypothesis) -> np.ndarray:
    """g_θ(h_i) for the template baseline — returns stored predicted image."""
    return hypothesis.predicted_image
