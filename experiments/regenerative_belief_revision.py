import json
import torch
import matplotlib.pyplot as plt
import regenerative_imagination as r
from pathlib import Path
import sys
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))
sys.path.insert(0, str(_ROOT / "experiments"))


SEED = 14500
CALIBRATION_SAMPLES = 2048
PRIORS = {
    "Incorrect 95%": 0.05,
    "Incorrect 75%": 0.25,
    "Neutral": 0.50,
    "Correct 95%": 0.95
}
METHODS = [
    "Persistent",
    "Resample only",
    "Regenerative"
]
ALL_METHODS = METHODS + ["Bayesian"]

def classify_shapes(particles, templates, triangle_mask):

    flat = templates.flatten(1).float()

    particles = particles.float()

    distances = (
        particles.sum(dim=-1, keepdim=True)
        + flat.sum(dim=-1)
        - 2 * particles @ flat.T
    )

    square_distance = distances[
        ..., ~triangle_mask
    ].min(dim=-1).values

    triangle_distance = distances[
        ..., triangle_mask
    ].min(dim=-1).values

    return triangle_distance < square_distance

@torch.no_grad()
def calibrate_prior(model, templates, triangle_mask):

    torch.manual_seed(SEED)

    empty = torch.zeros(
        1, 2, r.WORLD_SIZE, r.WORLD_SIZE
    )

    triangle_count = 0

    for _ in range(CALIBRATION_SAMPLES // 256):

        particles, _ = r.draw_proposals(
            model,
            empty,
            256
        )

        shapes = classify_shapes(
            particles,
            templates,
            triangle_mask
        )

        triangle_count += shapes.sum().item()

    probability = triangle_count / CALIBRATION_SAMPLES

    assert 0.01 < probability < 0.99

    print("Learned prior calibration")
    print(f"Triangle: {probability:.4%}")
    print(f"Square: {1 - probability:.4%}")

    return probability

def prior_log_factor(
    shapes,
    desired_triangle,
    learned_triangle
):

    triangle_factor = (
        desired_triangle / learned_triangle
    ).log()

    square_factor = (
        (1 - desired_triangle)
        / (1 - learned_triangle)
    ).log()

    return torch.where(
        shapes,
        triangle_factor.unsqueeze(1),
        square_factor.unsqueeze(1)
    )

@torch.no_grad()
def biased_regeneration(
    model,
    particles,
    observations,
    proposals,
    proposal_log_q,
    proposal_log_prior,
    proposal_log_likelihood,
    templates,
    triangle_mask,
    desired_triangle,
    learned_triangle
):

    empty = torch.zeros_like(observations)

    mask = observations[:, 0].flatten(1).bool()
    values = observations[:, 1].flatten(1)

    old_shapes = classify_shapes(
        particles, templates, triangle_mask
    )

    new_shapes = classify_shapes(
        proposals, templates, triangle_mask
    )

    old_bias = prior_log_factor(
        old_shapes,
        desired_triangle,
        learned_triangle
    )

    new_bias = prior_log_factor(
        new_shapes,
        desired_triangle,
        learned_triangle
    )

    old_target = (
        r.log_world_probability(model, empty, particles)
        + r.sensor_log_likelihood(particles, mask, values)
        + old_bias
    )

    new_target = (
        proposal_log_prior
        + proposal_log_likelihood
        + new_bias
    )

    old_log_q = r.log_world_probability(
        model, observations, particles
    )

    log_acceptance = (
        new_target
        - old_target
        + old_log_q
        - proposal_log_q
    ).clamp(max=0)

    accepted = (
        torch.rand_like(log_acceptance)
        < log_acceptance.exp()
    )

    updated = torch.where(
        accepted.unsqueeze(-1),
        proposals,
        particles
    )

    return updated

def evaluate_beliefs(
    particles,
    log_weights,
    truth,
    holdout,
    true_shape,
    templates,
    triangle_mask
):

    weights = log_weights.exp()

    shapes = classify_shapes(
        particles,
        templates,
        triangle_mask
    )

    correct = (
        shapes == true_shape.unsqueeze(1)
    )

    confidence = (
        weights * correct
    ).sum(dim=1)

    metrics = r.evaluate_particles(
        particles,
        weights,
        truth,
        holdout
    )

    metrics["confidence"] = confidence

    return metrics

def test_prior(templates, triangle_mask):

    shapes = classify_shapes(
        templates.flatten(1),
        templates,
        triangle_mask
    )

    assert torch.equal(shapes, triangle_mask)

    shapes = torch.tensor([
        [False, True]
    ])

    desired = torch.tensor(
        [0.05],
        dtype=torch.float64
    )

    learned = 0.40

    original = torch.tensor(
        [[0.60, 0.40]],
        dtype=torch.float64
    )

    bias = prior_log_factor(
        shapes,
        desired,
        learned
    )

    corrected = torch.softmax(
        original.log() + bias,
        dim=1
    )

    expected = torch.tensor(
        [[0.95, 0.05]],
        dtype=torch.float64
    )

    torch.testing.assert_close(
        corrected, expected
    )

    print("Semantic classification tests passed.")
    print("Controlled prior tests passed.")

@torch.no_grad()
def run_experiment(
    model,
    trajectory,
    worlds,
    labels,
    holdout,
    templates,
    triangle_mask,
    learned_triangle
):

    torch.manual_seed(SEED + 1)

    results = {}

    for start in range(0, len(worlds), r.BATCH_SIZE):

        end = min(start + r.BATCH_SIZE, len(worlds))

        history = trajectory[start:end]
        truth = worlds[start:end]
        reserved = holdout[start:end]

        true_shape = triangle_mask[labels[start:end]]

        size = len(history)

        initial_particles, _ = r.draw_proposals(
            model,
            history[:, 0],
            r.NUM_PARTICLES
        )

        initial_shapes = classify_shapes(
            initial_particles,
            templates,
            triangle_mask
        )

        populations = {}
        log_weights = {}
        desired_priors = {}

        batch_records = {}

        # Initialize every experimental condition

        for condition, initial in PRIORS.items():

            correct_probability = torch.full(
                (size,),
                initial,
                dtype=torch.float64
            )

            desired_triangle = torch.where(
                true_shape,
                correct_probability,
                1 - correct_probability
            )

            desired_priors[condition] = desired_triangle

            bias = prior_log_factor(
                initial_shapes,
                desired_triangle,
                learned_triangle
            )

            initial_weights = torch.log_softmax(
                bias,
                dim=1
            )

            for method in METHODS:

                key = (condition, method)

                populations[key] = initial_particles.clone()
                log_weights[key] = initial_weights.clone()

        # Process each observation

        for step in range(history.shape[1]):

            observations = history[:, step]

            if step > 0:

                # Generate proposals shared across conditions

                proposals, proposal_log_q = (
                    r.draw_proposals(
                        model,
                        observations,
                        r.NUM_PARTICLES
                    )
                )

                proposal_log_prior = (
                    r.log_world_probability(
                        model,
                        torch.zeros_like(observations),
                        proposals
                    )
                )

                mask = observations[:, 0].flatten(1).bool()
                values = observations[:, 1].flatten(1)

                proposal_log_likelihood = (
                    r.sensor_log_likelihood(
                        proposals,
                        mask,
                        values
                    )
                )

            _, bayesian_posterior = (
                r.bayesian_predict_world(
                    observations,
                    templates
                )
            )

            for condition, initial in PRIORS.items():

                desired_triangle = desired_priors[condition]

                for method in METHODS:

                    key = (condition, method)

                    if step > 0:

                        log_weights[key] = r.update_weights(
                            log_weights[key],
                            populations[key],
                            history[:, step - 1],
                            observations
                        )

                        if method != "Persistent":

                            (
                                populations[key],
                                log_weights[key],
                                _
                            ) = r.resample_particles(
                                populations[key],
                                log_weights[key]
                            )

                        if method == "Regenerative":

                            populations[key] = (
                                biased_regeneration(
                                    model,
                                    populations[key],
                                    observations,
                                    proposals,
                                    proposal_log_q,
                                    proposal_log_prior,
                                    proposal_log_likelihood,
                                    templates,
                                    triangle_mask,
                                    desired_triangle,
                                    learned_triangle
                                )
                            )

                    metrics = evaluate_beliefs(
                        populations[key],
                        log_weights[key],
                        truth,
                        reserved,
                        true_shape,
                        templates,
                        triangle_mask
                    )

                    for metric, value in metrics.items():

                        name = f"{condition}/{method}/{metric}"

                        batch_records.setdefault(
                            name, []
                        ).append(value)

                # Exact Bayesian reference with the imposed prior

                factor = torch.where(
                    triangle_mask.unsqueeze(0),
                    desired_triangle.unsqueeze(1),
                    1 - desired_triangle.unsqueeze(1)
                )

                posterior = (
                    bayesian_posterior.double() * factor
                )

                posterior = posterior / posterior.sum(
                    dim=1,
                    keepdim=True
                )

                correct = (
                    triangle_mask.unsqueeze(0)
                    == true_shape.unsqueeze(1)
                )

                confidence = (
                    posterior * correct
                ).sum(dim=1)

                occupancy = (
                    posterior @ templates.flatten(1).double()
                )

                brier = (
                    (
                        occupancy - truth.flatten(1)
                    ).pow(2) * reserved
                ).sum(dim=1) / reserved.sum(dim=1)

                rows = torch.arange(size)

                true_mass = posterior[
                    rows, labels[start:end]
                ]

                metrics = {
                    "confidence": confidence,
                    "brier": brier,
                    "true_world_mass": true_mass
                }

                for metric, value in metrics.items():

                    name = f"{condition}/Bayesian/{metric}"

                    batch_records.setdefault(
                        name, []
                    ).append(value)

        for key, values in batch_records.items():

            results.setdefault(key, []).append(
                torch.stack(values, dim=1)
            )

        print(f"Completed {end}/{len(worlds)} episodes")

    return {
        key: torch.cat(values, dim=0)
        for key, values in results.items()
    }

def visualize_results(results, output_dir):

    fig, axes = plt.subplots(
        2, 2,
        figsize=(14, 10),
        constrained_layout=True
    )

    for ax, condition in zip(
        axes.flatten(), PRIORS
    ):

        for method in ALL_METHODS:

            confidence = results[
                f"{condition}/{method}/confidence"
            ]

            mean = confidence.mean(dim=0)

            ax.plot(
                range(len(mean)),
                mean.numpy(),
                marker="o",
                markersize=3,
                label=method
            )

        ax.axhline(
            0.5,
            color="gray",
            linestyle="--"
        )

        ax.set_title(condition)
        ax.set_xlabel("Observation step")
        ax.set_ylabel("Correct shape probability")
        ax.set_ylim(0, 1.05)
        ax.grid(alpha=0.3)
        ax.legend()

    fig.suptitle(
        "Open-Sea-World-Model: Regenerative Belief Revision"
    )

    fig.savefig(
        output_dir / "regenerative_belief_revision.png",
        dpi=200
    )

    plt.show()

    fig, axes = plt.subplots(
        1, 2,
        figsize=(14, 6),
        constrained_layout=True
    )

    for ax, condition in zip(
        axes,
        ["Incorrect 95%", "Incorrect 75%"]
    ):

        initial = results[
            f"{condition}/Regenerative/confidence"
        ][:, 0]

        eligible = initial < 0.5

        for method in ALL_METHODS:

            confidence = results[
                f"{condition}/{method}/confidence"
            ][eligible]

            recovered = confidence > (0.5 + 1e-8)

            cumulative = (
                recovered.cumsum(dim=1) > 0
            )

            rate = cumulative.double().mean(dim=0)

            ax.plot(
                range(len(rate)),
                rate.numpy(),
                marker="o",
                label=method
            )

        ax.set_title(condition)
        ax.set_xlabel("Observation step")
        ax.set_ylabel("Fraction recovered")
        ax.set_ylim(0, 1.05)
        ax.grid(alpha=0.3)
        ax.legend()

    fig.suptitle(
        "Recovery From Incorrect Generative Beliefs"
    )

    fig.savefig(
        output_dir / "regenerative_belief_recovery.png",
        dpi=200
    )

    plt.show()

def main():

    models = r.load_models()

    model = models["Autoregressive"]

    hypotheses = r.create_position_hypotheses()

    templates = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    triangle_mask = torch.tensor([
        key[0] == "triangle"
        for key in hypotheses
    ], dtype=torch.bool)

    test_prior(templates, triangle_mask)

    learned_triangle = calibrate_prior(
        model,
        templates,
        triangle_mask
    )

    labels, worlds, trajectories = (
        r.load_trajectories()
    )

    torch.testing.assert_close(
        templates[labels],
        worlds
    )

    path = (
        r.PROJECT_ROOT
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

    print("\nREGENERATIVE BELIEF REVISION")
    print("----------------------------")
    print("Episodes:", len(worlds))
    print("Particles:", r.NUM_PARTICLES)

    results = run_experiment(
        model,
        trajectories[r.POLICY],
        worlds,
        labels,
        holdout,
        templates,
        triangle_mask,
        learned_triangle
    )

    summary = {}
    comparisons = {}

    for condition in PRIORS:

        print(f"\nPRIOR: {condition}")
        print("-" * 40)

        summary[condition] = {}
        comparisons[condition] = {}

        eligible = results[
            f"{condition}/Regenerative/confidence"
        ][:, 0] < 0.5

        recovery_records = {}

        for method in ALL_METHODS:

            prefix = f"{condition}/{method}"

            confidence = results[f"{prefix}/confidence"]

            final = confidence[:, -1]

            accuracy = torch.where(
                torch.isclose(final, torch.full_like(final, 0.5)),
                0.5,
                (final > 0.5).double()
            )

            stats = {
                "initial_confidence": (
                    confidence[:, 0].mean().item()
                ),
                "final_confidence": r.bootstrap_mean(final),
                "final_accuracy": r.bootstrap_mean(accuracy),
                "final_brier": r.bootstrap_mean(
                    results[f"{prefix}/brier"][:, -1]
                ),
                "true_world_mass": r.bootstrap_mean(
                    results[f"{prefix}/true_world_mass"][:, -1]
                )
            }

            if PRIORS[condition] < 0.5:

                recovered = (
                    confidence[eligible] > (0.5 + 1e-8)
                )

                ever = recovered.any(dim=1).double()

                recovery_records[method] = ever

                steps = torch.arange(
                    confidence.shape[1]
                ).expand_as(recovered)

                latency = torch.where(
                    recovered,
                    steps,
                    confidence.shape[1]
                ).min(dim=1).values.double()

                stats["eligible_episodes"] = (
                    eligible.sum().item()
                )

                stats["recovery_rate"] = (
                    r.bootstrap_mean(ever)
                )

                stats["restricted_latency"] = (
                    r.bootstrap_mean(latency)
                )

            summary[condition][method] = stats

            print(f"\n{method}")

            for key, value in stats.items():

                print(f"{key}: {value}")

        print("\nPAIRED REGENERATION COMPARISONS")

        for method in ["Persistent", "Resample only"]:

            improvement = (
                results[f"{condition}/{method}/brier"][:, -1]
                - results[f"{condition}/Regenerative/brier"][:, -1]
            )

            comparison = {
                "brier_improvement": (
                    r.bootstrap_mean(improvement)
                )
            }

            if PRIORS[condition] < 0.5:

                recovery_gain = (
                    recovery_records["Regenerative"]
                    - recovery_records[method]
                )

                comparison["recovery_improvement"] = (
                    r.bootstrap_mean(recovery_gain)
                )

            comparisons[condition][method] = comparison

            print(method, comparison)

    output_dir = (
        r.PROJECT_ROOT
        / "results"
        / "generative"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_dir / "regenerative_belief_revision.json",
        "w"
    ) as file:

        json.dump({
            "config": {
                "seed": SEED,
                "particles": r.NUM_PARTICLES,
                "calibration_samples": CALIBRATION_SAMPLES,
                "learned_triangle_prior": learned_triangle,
                "target_priors": PRIORS,
                "policy": r.POLICY,
                "episodes": len(worlds)
            },
            "summary": summary,
            "paired_comparisons": comparisons,
            "results": {
                key: values.tolist()
                for key, values in results.items()
            }
        }, file, indent=4)

    print("\nResults saved to:", output_dir)

    visualize_results(results, output_dir)


if __name__ == "__main__":
    main()