"""Masked prediction error and Bayesian-style belief updates for PVIR.

Implements:
    E_i = ‖M ⊙ (o − ô_i)‖²
    p_{t+1}(h_i) ∝ p_t(h_i) exp(−β E_i)

and helpers for running the observe → predict → compare → update cycle.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Sequence, Union

import numpy as np

from src.hypotheses import HypothesisSet
from src.observations import Observation, ObservationSequence, masked_residual


ArrayLike = Union[np.ndarray, Sequence[float]]


@dataclass
class BeliefState:
    """Posterior over hypotheses at one timestep."""

    probabilities: np.ndarray  # (K,)
    errors: np.ndarray  # (K,) masked reconstruction errors
    hypothesis_ids: list[int]
    class_ids: list[int]
    class_names: list[str]
    t: int = 0
    unknown: bool = False
    meta: dict = field(default_factory=dict)

    def as_dict(self) -> dict[str, float]:
        """Map class name → aggregated posterior mass (sum over pose hypotheses)."""
        out: dict[str, float] = {}
        for name, p in zip(self.class_names, self.probabilities):
            out[name] = out.get(name, 0.0) + float(p)
        return out

    def map_class(self) -> tuple[str, float]:
        agg = self.as_dict()
        name = max(agg, key=agg.get)
        return name, float(agg[name])

    def entropy(self) -> float:
        p = self.probabilities
        p = p[p > 0]
        return float(-(p * np.log(p)).sum())


class BeliefUpdater:
    """Explicit probabilistic updater (System C; also used inside D/E loops)."""

    def __init__(
        self,
        beta: float = 1.0,
        unknown_error_threshold: Optional[float] = None,
        eps: float = 1e-12,
    ) -> None:
        self.beta = float(beta)
        self.unknown_error_threshold = unknown_error_threshold
        self.eps = eps

    def masked_errors(
        self,
        observation: Observation,
        hypotheses: HypothesisSet,
    ) -> np.ndarray:
        errors = np.zeros(len(hypotheses), dtype=np.float64)
        for i, h in enumerate(hypotheses):
            errors[i] = masked_residual(
                observation.image, h.predicted_image, observation.visibility_mask
            )
        return errors

    def update(
        self,
        prior: ArrayLike,
        errors: ArrayLike,
        hypothesis_set: HypothesisSet,
        t: int = 0,
    ) -> BeliefState:
        prior_arr = np.asarray(prior, dtype=np.float64)
        err = np.asarray(errors, dtype=np.float64)
        log_post = np.log(np.clip(prior_arr, self.eps, None)) - self.beta * err
        log_post -= log_post.max()
        post = np.exp(log_post)
        post /= post.sum()

        unknown = False
        if self.unknown_error_threshold is not None:
            if float(err.min()) > self.unknown_error_threshold:
                unknown = True

        return BeliefState(
            probabilities=post,
            errors=err,
            hypothesis_ids=[h.hypothesis_id for h in hypothesis_set],
            class_ids=[h.class_id for h in hypothesis_set],
            class_names=[h.class_name for h in hypothesis_set],
            t=t,
            unknown=unknown,
        )

    def step(
        self,
        observation: Observation,
        hypotheses: HypothesisSet,
        prior: Optional[ArrayLike] = None,
    ) -> BeliefState:
        if prior is None:
            prior = hypotheses.priors()
        errors = self.masked_errors(observation, hypotheses)
        return self.update(prior, errors, hypotheses, t=observation.t)

    def run(
        self,
        observations: Union[Observation, ObservationSequence, Sequence[Observation]],
        hypotheses: HypothesisSet,
        initial_prior: Optional[ArrayLike] = None,
    ) -> BeliefState:
        """Run sequential belief updates; return the final posterior."""
        if isinstance(observations, Observation):
            frames = [observations]
        elif isinstance(observations, ObservationSequence):
            frames = list(observations.frames)
        else:
            frames = list(observations)

        prior = (
            np.asarray(initial_prior, dtype=np.float64)
            if initial_prior is not None
            else hypotheses.priors()
        )
        belief: Optional[BeliefState] = None
        for fr in frames:
            belief = self.step(fr, hypotheses, prior=prior)
            prior = belief.probabilities
        assert belief is not None
        return belief

    def run_history(
        self,
        observations: Union[ObservationSequence, Sequence[Observation]],
        hypotheses: HypothesisSet,
        initial_prior: Optional[ArrayLike] = None,
    ) -> list[BeliefState]:
        """Full trajectory of beliefs (for revision / recovery curves)."""
        if isinstance(observations, ObservationSequence):
            frames = list(observations.frames)
        else:
            frames = list(observations)
        prior = (
            np.asarray(initial_prior, dtype=np.float64)
            if initial_prior is not None
            else hypotheses.priors()
        )
        history: list[BeliefState] = []
        for fr in frames:
            belief = self.step(fr, hypotheses, prior=prior)
            history.append(belief)
            prior = belief.probabilities
        return history


def forced_wrong_prior(
    hypotheses: HypothesisSet,
    true_class: int,
    wrong_mass: float = 0.9,
) -> np.ndarray:
    """Construct a prior that concentrates mass on an incorrect class (H4 test)."""
    k = len(hypotheses)
    prior = np.zeros(k, dtype=np.float64)
    wrong_idx = [i for i, h in enumerate(hypotheses) if h.class_id != true_class]
    right_idx = [i for i, h in enumerate(hypotheses) if h.class_id == true_class]
    if not wrong_idx:
        return hypotheses.priors()
    prior[wrong_idx] = wrong_mass / len(wrong_idx)
    if right_idx:
        prior[right_idx] = (1.0 - wrong_mass) / len(right_idx)
    else:
        prior[wrong_idx] = 1.0 / len(wrong_idx)
    return prior


def classification_from_beliefs(belief: BeliefState) -> int:
    """MAP class id after aggregating pose hypotheses that share a class."""
    agg: dict[int, float] = {}
    for cid, p in zip(belief.class_ids, belief.probabilities):
        agg[cid] = agg.get(cid, 0.0) + float(p)
    return max(agg, key=agg.get)
