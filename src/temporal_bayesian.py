
import numpy as np
import sys
from pathlib import Path
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))  
from dynamic_environment import DynamicEnvironment


class TemporalBayesian:

    def __init__(self, environment=None):

        self.env = (
            environment
            if environment is not None
            else DynamicEnvironment()
        )

        self.states = self.env.enumerate_states()

        self.num_states = len(self.states)

        self.state_to_index = {
            state: i
            for i, state in enumerate(self.states)
        }

        self.worlds = np.stack([
            self.env.render(state)
            for state in self.states
        ]).astype(np.float64)

        self.transition_indices = np.array([
            self.state_to_index[
                self.env.transition(state)
            ]
            for state in self.states
        ])

        self.shape_names = tuple(sorted({
            state.shape for state in self.states
        }))

        self.positions = tuple(sorted({
            (state.row, state.col)
            for state in self.states
        }))

        self.velocities = tuple(sorted({
            (
                state.velocity_row,
                state.velocity_col,
            )
            for state in self.states
        }))

        self.shape_groups = np.array([
            self.shape_names.index(state.shape)
            for state in self.states
        ])

        self.position_groups = np.array([
            self.positions.index(
                (state.row, state.col)
            )
            for state in self.states
        ])

        self.velocity_groups = np.array([
            self.velocities.index(
                (
                    state.velocity_row,
                    state.velocity_col,
                )
            )
            for state in self.states
        ])

        self.reset()

    def normalize(self, probabilities):

        probabilities = np.asarray(
            probabilities,
            dtype=np.float64,
        )

        if probabilities.shape != (
            self.num_states,
        ):
            raise ValueError(
                "Invalid belief dimensions."
            )

        if not np.all(
            np.isfinite(probabilities)
        ):
            raise ValueError(
                "Nonfinite probability."
            )

        if np.any(probabilities < 0):
            raise ValueError(
                "Negative probability."
            )

        total = probabilities.sum()

        if total <= 0:
            raise ValueError(
                "Probability mass is zero."
            )

        return probabilities / total

    def reset(self, prior=None):

        if prior is None:

            self.belief = np.full(
                self.num_states,
                1.0 / self.num_states,
                dtype=np.float64,
            )

        else:

            self.belief = self.normalize(
                prior
            ).copy()

        self.time = -1

        return self.belief.copy()

    def predict_distribution(
        self,
        distribution,
        steps=1,
    ):

        if (
            not isinstance(
                steps, (int, np.integer)
            )
            or steps < 0
        ):
            raise ValueError(
                "Steps must be a nonnegative integer."
            )

        predicted = self.normalize(
            distribution
        )

        for _ in range(steps):

            predicted = np.bincount(
                self.transition_indices,
                weights=predicted,
                minlength=self.num_states,
            )

        return self.normalize(predicted)

    def log_likelihood(
        self,
        observation,
        mask=None,
    ):

        observation = np.asarray(observation)

        expected_shape = (
            self.env.grid_size,
            self.env.grid_size,
        )

        if observation.shape != expected_shape:
            raise ValueError(
                "Invalid observation dimensions."
            )

        if mask is None:
            mask = observation != -1

        else:
            mask = np.asarray(
                mask, dtype=bool
            )

        if mask.shape != expected_shape:
            raise ValueError(
                "Invalid mask dimensions."
            )

        observed_values = observation[mask]

        if not np.all(
            (observed_values == 0)
            | (observed_values == 1)
        ):
            raise ValueError(
                "Observed values must be binary."
            )

        num_observed = int(mask.sum())

        if num_observed == 0:

            return np.zeros(
                self.num_states,
                dtype=np.float64,
            )

        predicted_values = self.worlds[:, mask]

        mismatches = np.sum(
            predicted_values != observed_values,
            axis=1,
        )

        matches = (
            num_observed - mismatches
        )

        error = self.env.sensor_error

        if error == 0:

            return np.where(
                mismatches == 0,
                0.0,
                -np.inf,
            )

        return (
            matches * np.log1p(-error)
            + mismatches * np.log(error)
        )

    def condition(
        self,
        prior,
        observation,
        mask=None,
    ):

        prior = self.normalize(prior)

        log_prior = np.full(
            self.num_states,
            -np.inf,
            dtype=np.float64,
        )

        positive = prior > 0

        log_prior[positive] = np.log(
            prior[positive]
        )

        log_posterior = (
            log_prior
            + self.log_likelihood(
                observation,
                mask,
            )
        )

        maximum = np.max(log_posterior)

        if not np.isfinite(maximum):

            raise ValueError(
                "Evidence is impossible under the prior."
            )

        posterior = np.exp(
            log_posterior - maximum
        )

        return self.normalize(posterior)

    def update(
        self,
        observation,
        mask=None,
    ):

        if self.time == -1:

            prior = self.belief

        else:

            prior = self.predict_distribution(
                self.belief,
                steps=1,
            )

        self.belief = self.condition(
            prior,
            observation,
            mask,
        )

        self.time += 1

        return self.belief.copy()

    def occupancy_probability(
        self,
        distribution=None,
    ):

        if distribution is None:
            distribution = self.belief

        distribution = self.normalize(
            distribution
        )

        return np.einsum(
            "n,nij->ij",
            distribution,
            self.worlds,
        )

    def forecast(self, horizon=1):

        future_belief = (
            self.predict_distribution(
                self.belief,
                steps=horizon,
            )
        )

        future_world = (
            self.occupancy_probability(
                future_belief
            )
        )

        return future_belief, future_world

    def marginal_probabilities(
        self,
        distribution=None,
    ):

        if distribution is None:
            distribution = self.belief

        distribution = self.normalize(
            distribution
        )

        shape_probs = np.bincount(
            self.shape_groups,
            weights=distribution,
            minlength=len(self.shape_names),
        )

        position_probs = np.bincount(
            self.position_groups,
            weights=distribution,
            minlength=len(self.positions),
        )

        velocity_probs = np.bincount(
            self.velocity_groups,
            weights=distribution,
            minlength=len(self.velocities),
        )

        return {
            "shape": dict(zip(
                self.shape_names,
                shape_probs,
            )),
            "position": dict(zip(
                self.positions,
                position_probs,
            )),
            "velocity": dict(zip(
                self.velocities,
                velocity_probs,
            )),
        }

    def entropy(self, distribution=None):

        if distribution is None:
            distribution = self.belief

        distribution = self.normalize(
            distribution
        )

        positive = distribution > 0

        probabilities = distribution[
            positive
        ]

        return float(
            -np.sum(
                probabilities
                * np.log(probabilities)
            )
        )

    def most_likely_state(
        self,
        distribution=None,
    ):

        if distribution is None:
            distribution = self.belief

        distribution = self.normalize(
            distribution
        )

        index = int(
            np.argmax(distribution)
        )

        return (
            self.states[index],
            float(distribution[index]),
        )

    def sample_future_trajectories(
        self,
        horizon=5,
        num_samples=8,
        seed=42,
    ):

        if horizon < 1 or num_samples < 1:
            raise ValueError(
                "Invalid sampling configuration."
            )

        rng = np.random.default_rng(seed)

        indices = rng.choice(
            self.num_states,
            size=num_samples,
            replace=True,
            p=self.belief,
        )

        trajectories = []

        for _ in range(horizon):

            indices = self.transition_indices[
                indices
            ]

            trajectories.append(
                self.worlds[indices]
            )

        return np.stack(
            trajectories,
            axis=1,
        )
