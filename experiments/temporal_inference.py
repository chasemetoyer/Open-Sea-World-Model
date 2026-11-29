
import json
import sys
from pathlib import Path
import sys
from pathlib import Path
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

import numpy as np


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from src.dynamic_environment import (
    DynamicEnvironment,
    WorldState,
)

from src.temporal_bayesian import (
    TemporalBayesian,
)


EPISODES = 512
SEQUENCE_LENGTH = 12
OBSERVATIONS_PER_STEP = 6
SENSOR_ERROR = 0.05

HORIZONS = (1, 3, 5)

SEED = 2026

RESULTS_DIR = (
    ROOT
    / "results"
    / "dynamic_world_model"
    / "temporal_inference"
)

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

METHODS = (
    "Prior only",
    "Frame only",
    "Temporal Bayesian",
)

FORECAST_METHODS = (
    "Prior only",
    "Frame only",
    "Temporal Bayesian",
    "Persistence",
)

METRICS = (
    "state_probability",
    "state_nll",
    "state_accuracy",
    "shape_accuracy",
    "position_accuracy",
    "velocity_accuracy",
    "entropy",
    "occupancy_brier",
)


def run_tests():

    env = DynamicEnvironment(seed=42)

    model = TemporalBayesian(env)

    uniform = model.belief.copy()

    assert model.num_states == 200

    np.testing.assert_allclose(
        uniform.sum(), 1.0
    )

    empty_observation = np.full(
        (9, 9),
        -1,
        dtype=np.int8,
    )

    empty_mask = np.zeros(
        (9, 9),
        dtype=bool,
    )

    posterior = model.update(
        empty_observation,
        empty_mask,
    )

    np.testing.assert_allclose(
        posterior, uniform
    )

    expected = model.predict_distribution(
        uniform,
        steps=1,
    )

    posterior = model.update(
        empty_observation,
        empty_mask,
    )

    np.testing.assert_allclose(
        posterior, expected
    )

    print(
        "No-evidence prediction tests passed."
    )

    # Verify that two distinct states may
    # transition into the same next state.

    state_a = WorldState(
        "square", 2, 0, 0, -1
    )

    state_b = WorldState(
        "square", 2, 0, 0, 1
    )

    target = WorldState(
        "square", 2, 1, 0, 1
    )

    distribution = np.zeros(
        model.num_states
    )

    distribution[
        model.state_to_index[state_a]
    ] = 0.4

    distribution[
        model.state_to_index[state_b]
    ] = 0.6

    predicted = model.predict_distribution(
        distribution
    )

    target_index = (
        model.state_to_index[target]
    )

    np.testing.assert_allclose(
        predicted[target_index],
        1.0,
    )

    assert np.count_nonzero(
        predicted
    ) == 1

    print(
        "Transition mass conservation tests passed."
    )

    # Verify the exact binary sensor likelihood.

    observation = np.full(
        (9, 9),
        -1,
        dtype=np.int8,
    )

    observation[4, 4] = 1

    likelihood = np.exp(
        model.log_likelihood(
            observation
        )
    )

    expected = np.where(
        model.worlds[:, 4, 4] == 1,
        0.95,
        0.05,
    )

    np.testing.assert_allclose(
        likelihood,
        expected,
    )

    print("Sensor likelihood tests passed.")

    # With a perfect full-frame sensor,
    # occupancy must be exactly reconstructed.

    perfect_env = DynamicEnvironment(
        observations_per_step=81,
        sensor_error=0.0,
        seed=42,
    )

    perfect_model = TemporalBayesian(
        perfect_env
    )

    episode = (
        perfect_env.generate_episode()
    )

    for t in range(len(episode.states)):

        perfect_model.update(
            episode.observations[t],
            episode.masks[t],
        )

        np.testing.assert_allclose(
            perfect_model.occupancy_probability(),
            episode.worlds[t],
            atol=1e-12,
        )

    print(
        "Perfect-observation tests passed."
    )

    # Independently enumerate all possible
    # initial trajectories and compare them
    # with recursive Bayesian filtering.

    model.reset()

    episode = env.generate_episode()

    path_indices = np.arange(
        model.num_states
    )

    path_weights = np.full(
        model.num_states,
        1.0 / model.num_states,
    )

    for t in range(len(episode.states)):

        if t > 0:

            path_indices = (
                model.transition_indices[
                    path_indices
                ]
            )

        mask = episode.masks[t]

        readings = episode.observations[
            t, mask
        ]

        candidate_readings = model.worlds[
            path_indices
        ][:, mask]

        mismatch_count = np.sum(
            candidate_readings != readings,
            axis=1,
        )

        match_count = (
            mask.sum() - mismatch_count
        )

        path_weights *= (
            (1.0 - env.sensor_error)
            ** match_count
            * env.sensor_error
            ** mismatch_count
        )

        path_weights /= path_weights.sum()

        brute_force = np.bincount(
            path_indices,
            weights=path_weights,
            minlength=model.num_states,
        )

        recursive = model.update(
            episode.observations[t],
            episode.masks[t],
        )

        np.testing.assert_allclose(
            recursive,
            brute_force,
            atol=1e-12,
        )

        np.testing.assert_allclose(
            recursive.sum(), 1.0
        )

    print(
        "Exact trajectory enumeration tests passed."
    )

    # Forecasts must not change current beliefs.

    current = model.belief.copy()

    current_time = model.time

    future_belief, future_world = (
        model.forecast(5)
    )

    np.testing.assert_allclose(
        future_belief.sum(),
        1.0,
    )

    np.testing.assert_allclose(
        model.belief,
        current,
    )

    assert model.time == current_time

    assert future_world.shape == (9, 9)

    assert np.all(
        future_world >= -1e-12
    )

    assert np.all(
        future_world <= 1.0 + 1e-12
    )

    np.testing.assert_allclose(
        model.forecast(3)[0],
        model.predict_distribution(
            model.forecast(1)[0],
            steps=2,
        ),
    )

    print("Forecast consistency tests passed.")

    # Verify that sampled trajectories follow
    # the same deterministic transition rules.

    model.reset()

    state = WorldState(
        "triangle", 2, 4, 0, 1
    )

    certain = np.zeros(model.num_states)

    certain[
        model.state_to_index[state]
    ] = 1.0

    model.reset(certain)

    sampled = model.sample_future_trajectories(
        horizon=5,
        num_samples=8,
    )

    assert sampled.shape == (8, 5, 9, 9)

    for h in range(5):

        state = env.transition(state)

        expected_world = env.render(state)

        np.testing.assert_array_equal(
            sampled[:, h],
            np.repeat(
                expected_world[None],
                8,
                axis=0,
            ),
        )

    print("Trajectory sampling tests passed.")

    print("\nAll temporal inference tests passed.")


def brier_score(
    prediction,
    truth,
    mask=None,
):

    squared_error = (
        prediction - truth
    ) ** 2

    if mask is not None:
        squared_error = squared_error[mask]

    return float(
        squared_error.mean()
    )


def calculate_metrics(
    model,
    distribution,
    true_state,
    true_world,
    observation_mask,
):

    true_index = model.state_to_index[
        true_state
    ]

    true_probability = float(
        distribution[true_index]
    )

    predicted_state, _ = (
        model.most_likely_state(
            distribution
        )
    )

    marginals = (
        model.marginal_probabilities(
            distribution
        )
    )

    shape_prediction = max(
        marginals["shape"],
        key=marginals["shape"].get,
    )

    position_prediction = max(
        marginals["position"],
        key=marginals["position"].get,
    )

    velocity_prediction = max(
        marginals["velocity"],
        key=marginals["velocity"].get,
    )

    occupancy = (
        model.occupancy_probability(
            distribution
        )
    )

    return {
        "state_probability": true_probability,

        "state_nll": float(
            -np.log(
                max(true_probability, 1e-300)
            )
        ),

        "state_accuracy": float(
            predicted_state == true_state
        ),

        "shape_accuracy": float(
            shape_prediction == true_state.shape
        ),

        "position_accuracy": float(
            position_prediction
            == (
                true_state.row,
                true_state.col,
            )
        ),

        "velocity_accuracy": float(
            velocity_prediction
            == (
                true_state.velocity_row,
                true_state.velocity_col,
            )
        ),

        "entropy": model.entropy(
            distribution
        ),

        "occupancy_brier": brier_score(
            occupancy,
            true_world,
            mask=~observation_mask,
        ),
    }


def evaluate():

    env = DynamicEnvironment(
        sequence_length=SEQUENCE_LENGTH,
        observations_per_step=(
            OBSERVATIONS_PER_STEP
        ),
        sensor_error=SENSOR_ERROR,
        seed=SEED,
    )

    model = TemporalBayesian(env)

    results = {
        method: {
            metric: np.zeros(
                (EPISODES, SEQUENCE_LENGTH)
            )
            for metric in METRICS
        }
        for method in METHODS
    }

    forecasts = {
        method: {
            horizon: np.zeros(
                (
                    EPISODES,
                    SEQUENCE_LENGTH - horizon,
                )
            )
            for horizon in HORIZONS
        }
        for method in FORECAST_METHODS
    }

    print("\nSTAGE 6.2")
    print("EXACT BAYESIAN TEMPORAL INFERENCE")
    print("-" * 48)

    print(f"Episodes: {EPISODES}")
    print(f"States: {model.num_states}")
    print(f"Sequence length: {SEQUENCE_LENGTH}")

    print(
        "Observations per frame:",
        OBSERVATIONS_PER_STEP,
    )

    print(f"Sensor error: {SENSOR_ERROR:.2%}")
    print(f"Forecast horizons: {HORIZONS}")

    for episode_index in range(EPISODES):

        episode = env.generate_episode()

        unconditional_prior = model.reset()

        for t in range(SEQUENCE_LENGTH):

            observation = (
                episode.observations[t]
            )

            mask = episode.masks[t]

            # Both baselines use the correct
            # time-dependent unconditional prior.

            if t > 0:

                unconditional_prior = (
                    model.predict_distribution(
                        unconditional_prior
                    )
                )

            frame_only = model.condition(
                unconditional_prior,
                observation,
                mask,
            )

            temporal = model.update(
                observation,
                mask,
            )

            distributions = {
                "Prior only": unconditional_prior,
                "Frame only": frame_only,
                "Temporal Bayesian": temporal,
            }

            # Ground truth is used for scoring,
            # never for belief updates.

            for method, distribution in (
                distributions.items()
            ):

                metrics = calculate_metrics(
                    model,
                    distribution,
                    episode.states[t],
                    episode.worlds[t],
                    mask,
                )

                for metric, value in (
                    metrics.items()
                ):

                    results[method][metric][
                        episode_index, t
                    ] = value

            # Persistence uses the temporal
            # posterior but assumes no motion.

            persistence = (
                model.occupancy_probability(
                    temporal
                )
            )

            for horizon in HORIZONS:

                target_t = t + horizon

                if target_t >= SEQUENCE_LENGTH:
                    continue

                future_truth = (
                    episode.worlds[target_t]
                )

                for method, distribution in (
                    distributions.items()
                ):

                    future_distribution = (
                        model.predict_distribution(
                            distribution,
                            steps=horizon,
                        )
                    )

                    future_prediction = (
                        model.occupancy_probability(
                            future_distribution
                        )
                    )

                    forecasts[method][horizon][
                        episode_index, t
                    ] = brier_score(
                        future_prediction,
                        future_truth,
                    )

                forecasts["Persistence"][horizon][
                    episode_index, t
                ] = brier_score(
                    persistence,
                    future_truth,
                )

        if (episode_index + 1) % 64 == 0:

            print(
                f"Completed "
                f"{episode_index + 1}"
                f"/{EPISODES} episodes"
            )

    return results, forecasts


def bootstrap_interval(
    values,
    samples=2000,
    seed=42,
):

    values = np.asarray(
        values,
        dtype=np.float64,
    )

    rng = np.random.default_rng(seed)

    indices = rng.integers(
        0,
        len(values),
        size=(samples, len(values)),
    )

    estimates = values[indices].mean(
        axis=1
    )

    lower, upper = np.quantile(
        estimates,
        [0.025, 0.975],
    )

    return (
        float(values.mean()),
        float(lower),
        float(upper),
    )


def summarize(results, forecasts):

    summary = {
        "configuration": {
            "episodes": EPISODES,
            "sequence_length": SEQUENCE_LENGTH,
            "observations_per_step": (
                OBSERVATIONS_PER_STEP
            ),
            "sensor_error": SENSOR_ERROR,
            "seed": SEED,
            "horizons": list(HORIZONS),
        },
        "filtering": {},
        "forecasting": {},
        "paired_comparisons": {},
    }

    print("\nFINAL FILTERING RESULTS")
    print("=" * 72)

    for method in METHODS:

        print(f"\n{method.upper()}")
        print("-" * 60)

        summary["filtering"][method] = {}

        for metric in METRICS:

            values = results[method][metric]

            initial = values[:, 0].mean()

            final, lower, upper = (
                bootstrap_interval(
                    values[:, -1]
                )
            )

            print(
                f"{metric:22s}: "
                f"{initial:.6f} -> "
                f"{final:.6f} "
                f"[{lower:.6f}, "
                f"{upper:.6f}]"
            )

            summary["filtering"][method][
                metric
            ] = {
                "initial": float(initial),
                "final": final,
                "lower": lower,
                "upper": upper,
            }

    print("\nFUTURE OCCUPANCY PREDICTION")
    print("=" * 72)

    print("Lower Brier score is better.")

    for horizon in HORIZONS:

        print(f"\nHORIZON: {horizon}")
        print("-" * 60)

        summary["forecasting"][
            str(horizon)
        ] = {}

        for method in FORECAST_METHODS:

            episode_means = forecasts[
                method
            ][horizon].mean(axis=1)

            mean, lower, upper = (
                bootstrap_interval(
                    episode_means
                )
            )

            print(
                f"{method:22s}: "
                f"{mean:.6f} "
                f"[{lower:.6f}, "
                f"{upper:.6f}]"
            )

            summary["forecasting"][
                str(horizon)
            ][method] = {
                "mean": mean,
                "lower": lower,
                "upper": upper,
            }

    print("\nPAIRED TEMPORAL BENEFITS")
    print("=" * 72)

    print(
        "Positive = Temporal Bayesian better."
    )

    temporal = results[
        "Temporal Bayesian"
    ]

    frame_only = results["Frame only"]

    for metric in (
        "state_nll",
        "occupancy_brier",
        "shape_accuracy",
        "position_accuracy",
        "velocity_accuracy",
    ):

        if metric in (
            "state_nll",
            "occupancy_brier",
        ):

            difference = (
                frame_only[metric][:, -1]
                - temporal[metric][:, -1]
            )

        else:

            difference = (
                temporal[metric][:, -1]
                - frame_only[metric][:, -1]
            )

        mean, lower, upper = (
            bootstrap_interval(difference)
        )

        print(
            f"{metric:22s}: "
            f"{mean:+.6f} "
            f"[{lower:+.6f}, "
            f"{upper:+.6f}]"
        )

        summary["paired_comparisons"][
            metric
        ] = {
            "mean": mean,
            "lower": lower,
            "upper": upper,
        }

    print("\nPAIRED FORECAST BENEFITS")

    for horizon in HORIZONS:

        temporal_scores = forecasts[
            "Temporal Bayesian"
        ][horizon]

        for baseline in (
            "Frame only",
            "Persistence",
        ):

            baseline_scores = forecasts[
                baseline
            ][horizon]

            differences = (
                baseline_scores
                - temporal_scores
            ).mean(axis=1)

            mean, lower, upper = (
                bootstrap_interval(
                    differences
                )
            )

            print(
                f"H={horizon} | "
                f"vs {baseline:12s}: "
                f"{mean:+.6f} "
                f"[{lower:+.6f}, "
                f"{upper:+.6f}]"
            )

            key = (
                f"forecast_h{horizon}"
                f"_vs_{baseline}"
            )

            summary["paired_comparisons"][
                key
            ] = {
                "mean": mean,
                "lower": lower,
                "upper": upper,
            }

    output = (
        RESULTS_DIR
        / "temporal_inference_results.json"
    )

    with open(output, "w") as file:

        json.dump(
            summary,
            file,
            indent=4,
        )

    raw = {}

    for method in METHODS:

        for metric in METRICS:

            raw[
                f"filter/{method}/{metric}"
            ] = results[method][metric]

    for method in FORECAST_METHODS:

        for horizon in HORIZONS:

            raw[
                f"forecast/{method}/{horizon}"
            ] = forecasts[method][horizon]

    np.savez_compressed(
        RESULTS_DIR
        / "temporal_inference_raw.npz",
        **raw,
    )


def plot_filtering(results):

    fig, axes = plt.subplots(
        2,
        4,
        figsize=(19, 9),
    )

    titles = {
        "state_probability": (
            "True State Probability"
        ),
        "state_nll": "State NLL",
        "state_accuracy": "Exact State Accuracy",
        "shape_accuracy": "Shape Accuracy",
        "position_accuracy": "Position Accuracy",
        "velocity_accuracy": "Velocity Accuracy",
        "entropy": "State Entropy",
        "occupancy_brier": (
            "Unseen Occupancy Brier"
        ),
    }

    steps = np.arange(SEQUENCE_LENGTH)

    for ax, metric in zip(
        axes.flat,
        METRICS,
    ):

        for method in METHODS:

            values = results[method][metric]

            mean = values.mean(axis=0)

            ax.plot(
                steps,
                mean,
                marker="o",
                markersize=4,
                label=method,
            )

        ax.set_title(titles[metric])

        ax.set_xlabel("Observation step")

        ax.grid(alpha=0.25)

        if (
            "accuracy" in metric
            or metric == "state_probability"
        ):
            ax.set_ylim(0.0, 1.02)

    handles, labels = (
        axes.flat[0].get_legend_handles_labels()
    )

    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.945),
        ncol=3,
    )

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Bayesian Temporal Inference",
        fontsize=19,
    )

    fig.tight_layout(
        rect=(0, 0, 1, 0.89)
    )

    fig.savefig(
        RESULTS_DIR
        / "temporal_filtering.png",
        dpi=180,
        bbox_inches="tight",
    )


def plot_forecasts(forecasts):

    fig, axes = plt.subplots(
        1,
        len(HORIZONS),
        figsize=(17, 5),
    )

    for ax, horizon in zip(
        axes,
        HORIZONS,
    ):

        steps = np.arange(
            SEQUENCE_LENGTH - horizon
        )

        for method in FORECAST_METHODS:

            values = forecasts[
                method
            ][horizon]

            ax.plot(
                steps,
                values.mean(axis=0),
                marker="o",
                markersize=4,
                label=method,
            )

        ax.set_title(
            f"Forecast Horizon: {horizon}"
        )

        ax.set_xlabel(
            "Last observed frame"
        )

        ax.set_ylabel(
            "Future occupancy Brier"
        )

        ax.grid(alpha=0.25)

    handles, labels = (
        axes[0].get_legend_handles_labels()
    )

    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.93),
        ncol=4,
    )

    fig.suptitle(
        "Open-Sea-World-Model: Future Prediction",
        fontsize=18,
    )

    fig.tight_layout(
        rect=(0, 0, 1, 0.85)
    )

    fig.savefig(
        RESULTS_DIR
        / "temporal_forecasting.png",
        dpi=180,
        bbox_inches="tight",
    )


def visualize_example():

    env = DynamicEnvironment(
        sequence_length=SEQUENCE_LENGTH,
        observations_per_step=(
            OBSERVATIONS_PER_STEP
        ),
        sensor_error=SENSOR_ERROR,
        seed=42,
    )

    model = TemporalBayesian(env)

    initial = WorldState(
        "triangle", 2, 0, 0, 1
    )

    episode = env.generate_episode(
        initial_state=initial
    )

    world_cmap = ListedColormap(
        ["#f4f8fb", "#08306b"]
    )

    observation_cmap = ListedColormap(
        ["#cccccc", "#f4f8fb", "#08306b"]
    )

    fig, axes = plt.subplots(
        4,
        6,
        figsize=(17, 11),
    )

    # Only the first six observations
    # are supplied to the filter.

    for t in range(6):

        posterior = model.update(
            episode.observations[t],
            episode.masks[t],
        )

        current_world = (
            model.occupancy_probability(
                posterior
            )
        )

        _, future_world = model.forecast(3)

        axes[0, t].imshow(
            episode.worlds[t],
            cmap=world_cmap,
            vmin=0,
            vmax=1,
        )

        axes[0, t].set_title(
            f"t={t} | Truth"
        )

        axes[1, t].imshow(
            episode.observations[t],
            cmap=observation_cmap,
            vmin=-1,
            vmax=1,
        )

        axes[1, t].set_title(
            f"t={t} | Evidence"
        )

        axes[2, t].imshow(
            current_world,
            cmap="Blues",
            vmin=0,
            vmax=1,
        )

        axes[2, t].set_title(
            f"t={t} | Belief"
        )

        axes[3, t].imshow(
            future_world,
            cmap="Blues",
            vmin=0,
            vmax=1,
        )

        error = brier_score(
            future_world,
            episode.worlds[t + 3],
        )

        axes[3, t].set_title(
            f"t={t + 3} | Forecast\n"
            f"Brier: {error:.3f}"
        )

        for row in range(4):

            axes[row, t].set_xticks([])
            axes[row, t].set_yticks([])

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Observing and Predicting Motion",
        fontsize=19,
    )

    fig.tight_layout(
        rect=(0, 0, 1, 0.95)
    )

    fig.savefig(
        RESULTS_DIR
        / "temporal_prediction_example.png",
        dpi=180,
        bbox_inches="tight",
    )

    # Sample complete future trajectories.
    # The filter has only seen frames 0-5.

    horizon = 5
    num_samples = 6

    trajectories = (
        model.sample_future_trajectories(
            horizon=horizon,
            num_samples=num_samples,
            seed=SEED,
        )
    )

    fig, axes = plt.subplots(
        num_samples + 2,
        horizon,
        figsize=(12, 15),
    )

    for h in range(horizon):

        _, predicted_world = (
            model.forecast(h + 1)
        )

        axes[0, h].imshow(
            episode.worlds[6 + h],
            cmap=world_cmap,
            vmin=0,
            vmax=1,
        )

        axes[0, h].set_title(
            f"Truth | t={6 + h}"
        )

        axes[1, h].imshow(
            predicted_world,
            cmap="Blues",
            vmin=0,
            vmax=1,
        )

        axes[1, h].set_title(
            "Predictive mean"
        )

        for sample in range(num_samples):

            axes[sample + 2, h].imshow(
                trajectories[sample, h],
                cmap=world_cmap,
                vmin=0,
                vmax=1,
            )

            if h == 0:

                axes[sample + 2, h].set_ylabel(
                    f"Hypothesis {sample + 1}"
                )

    for ax in axes.flat:

        ax.set_xticks([])
        ax.set_yticks([])

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Possible Future Trajectories",
        fontsize=19,
    )

    fig.tight_layout(
        rect=(0, 0, 1, 0.96)
    )

    fig.savefig(
        RESULTS_DIR
        / "sampled_future_trajectories.png",
        dpi=180,
        bbox_inches="tight",
    )


def main():

    run_tests()

    results, forecasts = evaluate()

    summarize(
        results,
        forecasts,
    )

    plot_filtering(results)

    plot_forecasts(forecasts)

    visualize_example()

    print("\n" + "=" * 60)

    print("STAGE 6.2 COMPLETED")

    print("=" * 60)

    print(
        f"\nResults saved to: {RESULTS_DIR}"
    )

    plt.show()


if __name__ == "__main__":
    main()
