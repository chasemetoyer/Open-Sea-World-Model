import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))
sys.path.insert(0, str(_ROOT / "experiments"))

import torch
import torch.nn.functional as F
import matplotlib.pyplot as plt

from persistent_imagination import (
    PROJECT_ROOT,
    WORLD_SIZE,
    load_models,
    load_trajectories,
    create_position_hypotheses,
    bayesian_predict_world,
    sensor_log_likelihood,
    update_weights,
    effective_sample_size,
    evaluate_particles,
    bootstrap_mean
)


NUM_PARTICLES = 128
BATCH_SIZE = 16
ESS_THRESHOLD = 0.5
SEED = 13500

NUM_CELLS = WORLD_SIZE ** 2

POLICY = "Autoregressive"

METHODS = [
    "Fresh",
    "Persistent",
    "Resample only",
    "Regenerative"
]


@torch.no_grad()
def log_world_probability(
    model,
    observations,
    particles
):

    batch_size, num_particles, _ = particles.shape

    context = observations.repeat_interleave(
        num_particles,
        dim=0
    )

    worlds = particles.reshape(
        -1, WORLD_SIZE, WORLD_SIZE
    ).float()

    logits = model(
        context,
        worlds
    ).reshape(
        batch_size,
        num_particles,
        NUM_CELLS
    ).double()

    targets = particles.double()

    log_probabilities = (
        targets * F.logsigmoid(logits)
        + (1 - targets) * F.logsigmoid(-logits)
    )

    return log_probabilities.sum(dim=-1)

@torch.no_grad()
def draw_proposals(
    model,
    observations,
    num_particles
):

    batch_size = len(observations)

    context = observations.repeat_interleave(
        num_particles,
        dim=0
    )

    particles = torch.zeros(
        batch_size * num_particles,
        NUM_CELLS
    )

    log_probability = torch.zeros(
        len(particles),
        dtype=torch.float64
    )

    for cell in range(NUM_CELLS):

        logits = model(
            context,
            particles.reshape(
                -1, WORLD_SIZE, WORLD_SIZE
            )
        ).reshape(
            -1, NUM_CELLS
        )[:, cell].double()

        probability = logits.sigmoid()

        sample = torch.bernoulli(
            probability
        )

        particles[:, cell] = sample.float()

        log_probability += (
            sample * F.logsigmoid(logits)
            + (1 - sample) * F.logsigmoid(-logits)
        )

    return (
        particles.reshape(
            batch_size,
            num_particles,
            NUM_CELLS
        ),
        log_probability.reshape(
            batch_size,
            num_particles
        )
    )

def resample_particles(
    particles,
    log_weights
):

    weights = log_weights.exp()

    ess = effective_sample_size(weights)

    should_resample = (
        ess < NUM_PARTICLES * ESS_THRESHOLD
    )

    indices = torch.multinomial(
        weights,
        num_samples=NUM_PARTICLES,
        replacement=True
    )

    sampled = particles.gather(
        1,
        indices.unsqueeze(-1).expand(
            -1, -1, NUM_CELLS
        )
    )

    particles = torch.where(
        should_resample[:, None, None],
        sampled,
        particles
    )

    uniform = torch.full_like(
        log_weights,
        1.0 / NUM_PARTICLES
    ).log()

    log_weights = torch.where(
        should_resample[:, None],
        uniform,
        log_weights
    )

    return (
        particles,
        log_weights,
        should_resample
    )

@torch.no_grad()
def regenerate_particles(
    model,
    particles,
    observations,
    proposals,
    proposal_log_q
):

    empty = torch.zeros_like(observations)

    mask = observations[:, 0].flatten(1).bool()

    values = observations[:, 1].flatten(1)

    # Probability under the learned world prior

    old_log_prior = log_world_probability(
        model,
        empty,
        particles
    )

    new_log_prior = log_world_probability(
        model,
        empty,
        proposals
    )

    # Probability of all observed sensory evidence

    old_log_likelihood = sensor_log_likelihood(
        particles,
        mask,
        values
    )

    new_log_likelihood = sensor_log_likelihood(
        proposals,
        mask,
        values
    )

    # Unnormalized target distributions

    old_log_target = (
        old_log_prior + old_log_likelihood
    )

    new_log_target = (
        new_log_prior + new_log_likelihood
    )

    # Proposal probability of existing worlds

    old_log_q = log_world_probability(
        model,
        observations,
        particles
    )

    # Metropolis-Hastings correction

    log_acceptance = (
        new_log_target
        - old_log_target
        + old_log_q
        - proposal_log_q
    )

    log_acceptance = log_acceptance.clamp(
        max=0
    )

    acceptance_probability = (
        log_acceptance.exp()
    )

    accepted = (
        torch.rand_like(acceptance_probability)
        < acceptance_probability
    )

    updated_particles = torch.where(
        accepted.unsqueeze(-1),
        proposals,
        particles
    )

    return (
        updated_particles,
        accepted.double().mean(dim=1)
    )


def unique_world_count(particles):

    return torch.tensor([
        torch.unique(
            population,
            dim=0
        ).shape[0]

        for population in particles

    ], dtype=torch.float64)

@torch.no_grad()
def test_regeneration(model):

    observations = torch.zeros(
        2, 2, WORLD_SIZE, WORLD_SIZE
    )

    particles, sampled_log_q = draw_proposals(
        model,
        observations,
        num_particles=4
    )

    calculated_log_q = log_world_probability(
        model,
        observations,
        particles
    )

    torch.testing.assert_close(
        sampled_log_q,
        calculated_log_q,
        atol=1e-4,
        rtol=1e-5
    )

    # Verify detailed balance in a two-state system

    target = torch.tensor(
        [0.2, 0.8],
        dtype=torch.float64
    )

    proposal = torch.tensor(
        [0.7, 0.3],
        dtype=torch.float64
    )

    alpha_01 = min(
        1.0,
        (
            target[1] * proposal[0]
            / (target[0] * proposal[1])
        ).item()
    )

    alpha_10 = min(
        1.0,
        (
            target[0] * proposal[1]
            / (target[1] * proposal[0])
        ).item()
    )

    forward = (
        target[0] * proposal[1] * alpha_01
    )

    reverse = (
        target[1] * proposal[0] * alpha_10
    )

    torch.testing.assert_close(
        forward,
        reverse
    )

    print("Proposal probability tests passed.")
    print("Detailed balance tests passed.")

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

        initial_particles, _ = draw_proposals(
            model,
            history[:, 0],
            NUM_PARTICLES
        )

        uniform_weights = torch.full(
            (size, NUM_PARTICLES),
            1.0 / NUM_PARTICLES,
            dtype=torch.float64
        ).log()

        populations = {
            name: initial_particles.clone()
            for name in METHODS
        }

        log_weights = {
            name: uniform_weights.clone()
            for name in METHODS
        }

        batch_results = {}

        for step in range(history.shape[1]):

            observations = history[:, step]

            acceptance = torch.zeros(
                size,
                dtype=torch.float64
            )

            regenerated_resampling = (
                torch.zeros(
                    size,
                    dtype=torch.float64
                )
            )

            if step > 0:

                # Fresh proposals shared by both agents

                proposals, proposal_log_q = (
                    draw_proposals(
                        model,
                        observations,
                        NUM_PARTICLES
                    )
                )

                populations["Fresh"] = proposals

                # Update the persistent agents

                for name in [
                    "Persistent",
                    "Resample only",
                    "Regenerative"
                ]:

                    log_weights[name] = update_weights(
                        log_weights[name],
                        populations[name],
                        history[:, step - 1],
                        observations
                    )

                # Resample when weights degenerate

                for name in [
                    "Resample only",
                    "Regenerative"
                ]:

                    (
                        populations[name],
                        log_weights[name],
                        resampled
                    ) = resample_particles(
                        populations[name],
                        log_weights[name]
                    )

                    if name == "Regenerative":

                        regenerated_resampling = (
                            resampled.double()
                        )

                # Introduce new imagined explanations

                (
                    populations["Regenerative"],
                    acceptance
                ) = regenerate_particles(
                    model,
                    populations["Regenerative"],
                    observations,
                    proposals,
                    proposal_log_q
                )

            # Evaluate all imagination mechanisms

            for name in METHODS:

                weights = log_weights[name].exp()

                torch.testing.assert_close(
                    weights.sum(dim=1),
                    torch.ones(
                        size,
                        dtype=torch.float64
                    )
                )

                metrics = evaluate_particles(
                    populations[name],
                    weights,
                    truth,
                    reserved
                )

                metrics["ess"] = (
                    effective_sample_size(weights)
                )

                metrics["unique_worlds"] = (
                    unique_world_count(
                        populations[name]
                    )
                )

                for metric, value in metrics.items():

                    key = f"{name}/{metric}"

                    batch_results.setdefault(
                        key, []
                    ).append(value)

            batch_results.setdefault(
                "Regenerative/acceptance", []
            ).append(acceptance)

            batch_results.setdefault(
                "Regenerative/resampled", []
            ).append(regenerated_resampling)

            # Exact Bayesian reference

            occupancy, _ = bayesian_predict_world(
                observations,
                templates
            )

            error = (
                occupancy.flatten(1)
                - truth.flatten(1)
            ).pow(2)

            brier = (
                (error * reserved).sum(dim=1)
                / reserved.sum(dim=1)
            )

            batch_results.setdefault(
                "Bayesian/brier", []
            ).append(brier)

        for key, values in batch_results.items():

            results.setdefault(
                key, []
            ).append(
                torch.stack(values, dim=1)
            )

        print(
            f"Completed {end}/{len(worlds)} episodes"
        )

    return {
        key: torch.cat(values, dim=0)
        for key, values in results.items()
    }

def visualize_results(results, output_dir):

    fig, axes = plt.subplots(
        2, 3,
        figsize=(18, 10),
        constrained_layout=True
    )

    metrics = [
        ("brier", "Unseen Occupancy Brier"),
        ("true_world_mass", "True World Probability"),
        ("coverage", "True World Coverage"),
        ("ess", "Effective Sample Size"),
        ("unique_worlds", "Unique Imagined Worlds")
    ]

    for ax, (metric, title) in zip(
        axes.flatten(),
        metrics
    ):

        for name in METHODS:

            values = results[
                f"{name}/{metric}"
            ].mean(dim=0)

            ax.plot(
                range(len(values)),
                values.numpy(),
                marker="o",
                markersize=4,
                label=name
            )

        if metric == "brier":

            bayesian = results[
                "Bayesian/brier"
            ].mean(dim=0)

            ax.plot(
                range(len(bayesian)),
                bayesian.numpy(),
                marker="o",
                label="Bayesian"
            )

        ax.set_title(title)
        ax.set_xlabel("Observation step")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)

    ax = axes[1, 2]

    acceptance = results[
        "Regenerative/acceptance"
    ].mean(dim=0)

    resampling = results[
        "Regenerative/resampled"
    ].mean(dim=0)

    ax.plot(
        range(1, len(acceptance)),
        acceptance[1:].numpy(),
        marker="o",
        label="Proposal acceptance"
    )

    ax.plot(
        range(1, len(resampling)),
        resampling[1:].numpy(),
        marker="o",
        label="Fraction resampled"
    )

    ax.set_title("Regeneration Diagnostics")
    ax.set_xlabel("Observation step")
    ax.set_ylim(0, 1.05)
    ax.grid(alpha=0.3)
    ax.legend()

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Regenerative Imagination"
    )

    fig.savefig(
        output_dir / "regenerative_imagination.png",
        dpi=200
    )

    plt.show()


def main():

    models = load_models()

    model = models["Autoregressive"]

    test_regeneration(model)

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

    print("\nREGENERATIVE IMAGINATION")
    print("--------------------------")

    print("Episodes:", len(worlds))
    print("Particles:", NUM_PARTICLES)
    print("ESS threshold:", ESS_THRESHOLD)

    results = run_experiment(
        model,
        trajectories[POLICY],
        worlds,
        holdout,
        templates
    )

    summary = {}

    print("\nFINAL RESULTS")
    print("----------------")

    for key, values in results.items():

        final = bootstrap_mean(
            values[:, -1]
        )

        summary[key] = {
            "initial": values[:, 0].mean().item(),
            "final": final
        }

        print(
            f"{key}: "
            f"{summary[key]['initial']:.6f} -> "
            f"{final['mean']:.6f} "
            f"[{final['lower']:.6f}, "
            f"{final['upper']:.6f}]"
        )

    comparisons = {}

    print("\nPAIRED REGENERATION COMPARISONS")
    print("--------------------------------")

    for name in [
        "Fresh",
        "Persistent",
        "Resample only"
    ]:

        brier_improvement = (
            results[f"{name}/brier"][:, -1]
            - results["Regenerative/brier"][:, -1]
        )

        mass_improvement = (
            results[
                "Regenerative/true_world_mass"
            ][:, -1]
            - results[
                f"{name}/true_world_mass"
            ][:, -1]
        )

        coverage_improvement = (
            results[
                "Regenerative/coverage"
            ][:, -1]
            - results[
                f"{name}/coverage"
            ][:, -1]
        )

        comparisons[name] = {
            "brier_improvement": bootstrap_mean(
                brier_improvement
            ),
            "mass_improvement": bootstrap_mean(
                mass_improvement
            ),
            "coverage_improvement": bootstrap_mean(
                coverage_improvement
            )
        }

        print(f"\nRegenerative vs {name}")

        for key, value in comparisons[name].items():

            print(
                f"{key}: "
                f"{value['mean']:+.6f} "
                f"[{value['lower']:+.6f}, "
                f"{value['upper']:+.6f}]"
            )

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
        output_dir / "regenerative_imagination.json",
        "w"
    ) as file:

        json.dump({
            "config": {
                "particles": NUM_PARTICLES,
                "episodes": len(worlds),
                "ess_threshold": ESS_THRESHOLD,
                "seed": SEED,
                "policy": POLICY
            },
            "summary": summary,
            "paired_comparisons": comparisons,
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