import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))
sys.path.insert(0, str(_ROOT / "experiments"))

import torch
import matplotlib.pyplot as plt
from generative_active_perception import (
    PROJECT_ROOT,
    load_models,
    WORLD_SIZE
)
from generative_belief_revision import (
    load_trajectories
)
from generative_end_to_end import bootstrap_mean
from randomized_environment import (
    create_position_hypotheses
)

from bayesian_predictor import bayesian_predict_world


NUM_PARTICLES = 128
BATCH_SIZE = 16
SENSOR_ERROR = 0.05
SEED = 12500
NUM_CELLS = WORLD_SIZE ** 2
POLICY = "Autoregressive"

def sensor_log_likelihood(particles, mask, values):

    matches = (particles == values.unsqueeze(1))

    likelihood = torch.where(
        matches,
        1 - SENSOR_ERROR,
        SENSOR_ERROR
    ).double()

    log_likelihood = likelihood.log()

    return (
        log_likelihood
        * mask.unsqueeze(1)
    ).sum(dim=-1)

def update_weights(
    log_weights,
    particles,
    previous,
    current
):

    previous_mask = (
        previous[:, 0].flatten(1).bool()
    )

    current_mask = (
        current[:, 0].flatten(1).bool()
    )

    new_mask = current_mask & ~previous_mask

    assert (new_mask.sum(dim=1) == 1).all()

    values = current[:, 1].flatten(1)

    evidence = sensor_log_likelihood(
        particles,
        new_mask,
        values
    )

    log_weights = log_weights + evidence

    log_weights = (
        log_weights
        - torch.logsumexp(
            log_weights,
            dim=1,
            keepdim=True
        )
    )

    return log_weights

def effective_sample_size(weights):
    return 1.0 / weights.pow(2).sum(dim=1)

def evaluate_particles(
    particles,
    weights,
    worlds,
    holdout
):

    occupancy = (
        particles.double()
        * weights.unsqueeze(-1)
    ).sum(dim=1)

    truth = worlds.flatten(1).double()

    squared_error = (
        occupancy - truth
    ).pow(2)

    brier = (
        (squared_error * holdout).sum(dim=1)
        / holdout.sum(dim=1)
    )

    exact_matches = (
        particles == truth.unsqueeze(1)
    ).all(dim=-1)

    true_world_mass = (
        weights * exact_matches
    ).sum(dim=1)

    coverage = exact_matches.any(dim=1).double()

    return {
        "brier": brier,
        "true_world_mass": true_world_mass,
        "coverage": coverage
    }

def test_persistent_inference():

    particles = torch.tensor([
        [[0.0], [1.0]]
    ])

    mask = torch.tensor([[True]])

    values = torch.tensor([[1.0]])

    weights = torch.tensor(
        [[0.5, 0.5]],
        dtype=torch.float64
    )

    evidence = sensor_log_likelihood(
        particles,
        mask,
        values
    )

    posterior = torch.softmax(
        weights.log() + evidence,
        dim=1
    )

    expected = torch.tensor(
        [[0.05, 0.95]],
        dtype=torch.float64
    )

    torch.testing.assert_close(
        posterior,
        expected
    )

    ess = effective_sample_size(weights)

    assert ess.item() == 2.0

    print("Persistent inference tests passed.")

@torch.no_grad()
def run_experiment(
    model,
    trajectory,
    worlds,
    holdout,
    templates
):

    torch.manual_seed(SEED)

    results = {}

    for start in range(
        0, len(worlds), BATCH_SIZE
    ):

        end = min(
            start + BATCH_SIZE,
            len(worlds)
        )

        history = trajectory[start:end]

        truth = worlds[start:end]

        reserved = holdout[start:end]

        size = len(history)

        # Generate the initial persistent hypotheses

        particles = model.imagine(
            history[:, 0],
            num_samples=NUM_PARTICLES
        ).flatten(2)

        weights = torch.full(
            (size, NUM_PARTICLES),
            1.0 / NUM_PARTICLES,
            dtype=torch.float64
        )

        log_weights = weights.log()

        batch_results = {}

        for step in range(history.shape[1]):

            observations = history[:, step]

            if step > 0:

                log_weights = update_weights(
                    log_weights,
                    particles,
                    history[:, step - 1],
                    observations
                )

            persistent_weights = (
                log_weights.exp()
            )

            # Independent fresh imagination

            if step == 0:

                fresh_particles = particles

            else:

                fresh_particles = model.imagine(
                    observations,
                    num_samples=NUM_PARTICLES
                ).flatten(2)

            # Evaluate persistent imagination

            persistent = evaluate_particles(
                particles,
                persistent_weights,
                truth,
                reserved
            )

            persistent["ess"] = (
                effective_sample_size(
                    persistent_weights
                )
            )

            # Evaluate fresh imagination

            fresh = evaluate_particles(
                fresh_particles,
                weights,
                truth,
                reserved
            )

            # Exact Bayesian reference

            occupancy, _ = bayesian_predict_world(
                observations,
                templates
            )

            error = (
                occupancy.flatten(1)
                - truth.flatten(1)
            ).pow(2)

            bayesian_brier = (
                (error * reserved).sum(dim=1)
                / reserved.sum(dim=1)
            )

            metrics = {
                "persistent_brier": persistent["brier"],
                "persistent_mass": persistent["true_world_mass"],
                "persistent_coverage": persistent["coverage"],
                "persistent_ess": persistent["ess"],
                "fresh_brier": fresh["brier"],
                "fresh_mass": fresh["true_world_mass"],
                "fresh_coverage": fresh["coverage"],
                "bayesian_brier": bayesian_brier
            }

            for name, value in metrics.items():

                batch_results.setdefault(
                    name, []
                ).append(value)

        for name, values in batch_results.items():

            results.setdefault(
                name, []
            ).append(
                torch.stack(values, dim=1)
            )

        print(
            f"Completed {end}/{len(worlds)} episodes"
        )

    return {
        name: torch.cat(values, dim=0)
        for name, values in results.items()
    }

def visualize_results(results, output_dir):

    fig, axes = plt.subplots(
        2, 2,
        figsize=(13, 9),
        constrained_layout=True
    )

    groups = [
        (
            axes[0, 0],
            "Unseen Occupancy Brier",
            [
                ("fresh_brier", "Fresh"),
                ("persistent_brier", "Persistent"),
                ("bayesian_brier", "Bayesian")
            ]
        ),
        (
            axes[0, 1],
            "Exact True World Probability",
            [
                ("fresh_mass", "Fresh"),
                ("persistent_mass", "Persistent")
            ]
        ),
        (
            axes[1, 0],
            "True World Coverage",
            [
                ("fresh_coverage", "Fresh"),
                ("persistent_coverage", "Persistent")
            ]
        ),
        (
            axes[1, 1],
            "Effective Sample Size",
            [
                ("persistent_ess", "Persistent")
            ]
        )
    ]

    for ax, title, metrics in groups:

        for key, label in metrics:

            mean = results[key].mean(dim=0)

            ax.plot(
                range(len(mean)),
                mean.numpy(),
                marker="o",
                label=label
            )

        ax.set_title(title)

        ax.set_xlabel("Observation step")

        ax.legend()

        ax.grid(alpha=0.3)

    axes[1, 1].axhline(
        NUM_PARTICLES / 2,
        linestyle="--",
        color="gray",
        label="50% ESS threshold"
    )

    axes[1, 1].legend()

    fig.suptitle(
        "Open-Sea-World-Model: Persistent Imagination"
    )

    fig.savefig(
        output_dir / "persistent_imagination.png",
        dpi=200
    )

    plt.show()

def main():

    test_persistent_inference()

    models = load_models()

    model = models["Autoregressive"]

    hypotheses = create_position_hypotheses()

    templates = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    labels, worlds, trajectories = (
        load_trajectories()
    )

    torch.testing.assert_close(
        templates[labels],
        worlds
    )

    path = (
        PROJECT_ROOT
        / "results"
        / "generative"
        / "active_imagination.json"
    )

    with open(path) as file:

        experiment = json.load(file)

    holdout = torch.tensor(
        experiment["evaluation_episodes"]["holdout"],
        dtype=torch.bool
    )

    trajectory = trajectories[POLICY]

    print("\nPERSISTENT IMAGINATION EXPERIMENT")
    print("--------------------------------")

    print("Episodes:", len(worlds))

    print("Particles:", NUM_PARTICLES)

    print("Sensing policy:", POLICY)

    results = run_experiment(
        model,
        trajectory,
        worlds,
        holdout,
        templates
    )

    summary = {}

    print("\nFINAL RESULTS")
    print("-------------")

    for name, values in results.items():

        initial = values[:, 0].mean().item()

        final = bootstrap_mean(
            values[:, -1]
        )

        summary[name] = {
            "initial": initial,
            "final": final
        }

        print(
            f"{name}: "
            f"{initial:.6f} -> "
            f"{final['mean']:.6f} "
            f"[{final['lower']:.6f}, "
            f"{final['upper']:.6f}]"
        )

    improvement = (
        results["fresh_brier"][:, -1]
        - results["persistent_brier"][:, -1]
    )

    comparison = bootstrap_mean(improvement)

    print("\nPERSISTENT VS FRESH")

    print("Brier improvement:", comparison)

    output_dir = (
        PROJECT_ROOT
        / "results"
        / "generative"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_dir / "persistent_imagination.json",
        "w"
    ) as file:

        json.dump({
            "config": {
                "particles": NUM_PARTICLES,
                "episodes": len(worlds),
                "sensor_error": SENSOR_ERROR,
                "seed": SEED,
                "policy": POLICY
            },
            "summary": summary,
            "paired_comparison": comparison,
            "results": {
                key: value.tolist()
                for key, value in results.items()
            }
        }, file, indent=4)

    print("\nResults saved to:", output_dir)

    visualize_results(
        results,
        output_dir
    )


if __name__ == "__main__":
    main()