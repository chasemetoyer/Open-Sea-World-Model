
import json

import torch
import matplotlib.pyplot as plt

from audit_ood_prior import (
    r,
    FAMILIES,
    STEPS,
    BATCH_SIZE,
    WORLD_SIZE,
    SENSOR_ERROR,
    score_worlds,
    sensory_log_likelihood,
    find_true_world_indices,
    build_template_catalogs,
    test_probability_audit,
)

from structural_prior import (
    structural_log_prior,
    mixture_log_prior,
)


SEED = 18500

MIXTURE_WEIGHTS = [
    0.0,
    0.1,
    0.5,
    0.9,
    0.99,
    0.999,
    1.0,
]

METRICS = [
    "true_probability",
    "joint_nll",
    "exact_accuracy",
    "occupancy_brier",
    "balanced_brier",
]


# ==========================================
# 1. STRUCTURAL POSTERIOR
# ==========================================

def structural_log_posterior(
    neural_prior,
    spatial_prior,
    log_likelihood,
    weight,
):
    mixed_prior = mixture_log_prior(
        neural_prior,
        spatial_prior,
        weight,
    )

    return torch.log_softmax(
        mixed_prior + log_likelihood,
        dim=-1,
    )


# ==========================================
# 2. MATHEMATICAL TESTS
# ==========================================

def test_structural_inference(
    neural_prior,
    spatial_prior,
):
    assert neural_prior.shape == spatial_prior.shape

    assert torch.isfinite(neural_prior).all()
    assert torch.isfinite(spatial_prior).all()

    for prior in [neural_prior, spatial_prior]:
        assert prior.logsumexp(dim=-1).item() <= 1e-5

    likelihood = torch.zeros_like(neural_prior)

    for weight in MIXTURE_WEIGHTS:

        log_posterior = structural_log_posterior(
            neural_prior,
            spatial_prior,
            likelihood,
            weight,
        )

        posterior = log_posterior.exp()

        torch.testing.assert_close(
            posterior.sum(),
            torch.ones(
                (),
                dtype=posterior.dtype,
            ),
        )

    # Lambda = 0 must recover the neural prior
    neural_only = structural_log_posterior(
        neural_prior,
        spatial_prior,
        likelihood,
        0.0,
    )

    torch.testing.assert_close(
        neural_only,
        torch.log_softmax(neural_prior, dim=-1),
    )

    # Lambda = 1 must recover the structural prior
    structural_only = structural_log_posterior(
        neural_prior,
        spatial_prior,
        likelihood,
        1.0,
    )

    torch.testing.assert_close(
        structural_only,
        torch.log_softmax(spatial_prior, dim=-1),
    )

    print("Posterior normalization tests passed.")
    print("Mixture boundary tests passed.")
    print("Prior probability tests passed.")


# ==========================================
# 3. INFERENCE METRICS
# ==========================================

def evaluate_posterior(
    log_posterior,
    observations,
    truth,
    catalog,
):
    posterior = log_posterior.exp()

    true_indices = find_true_world_indices(
        truth,
        catalog,
    )

    rows = torch.arange(len(truth))

    # Probability of the actual world
    true_probability = posterior[
        rows,
        true_indices,
    ]

    # Complete-world negative log-likelihood
    joint_nll = -log_posterior[
        rows,
        true_indices,
    ]

    # Most probable world
    predicted_indices = posterior.argmax(dim=-1)

    exact_accuracy = (
        predicted_indices == true_indices
    ).double()

    # Expected occupancy over all hypotheses
    candidate_worlds = catalog.flatten(1).double()

    occupancy = posterior @ candidate_worlds

    actual = truth.flatten(1).double()

    # Only evaluate cells the agent has not sensed
    observed = observations[:, 0].flatten(1).bool()

    unseen = ~observed

    squared_error = (
        occupancy - actual
    ).square()

    occupancy_brier = (
        (squared_error * unseen).sum(dim=1)
        / unseen.sum(dim=1).clamp_min(1)
    )

    # Separate occupied and empty cells
    positive_mask = unseen & (actual == 1)
    negative_mask = unseen & (actual == 0)

    positive_count = positive_mask.sum(dim=1)
    negative_count = negative_mask.sum(dim=1)

    positive_error = (
        (squared_error * positive_mask).sum(dim=1)
        / positive_count.clamp_min(1)
    )

    negative_error = (
        (squared_error * negative_mask).sum(dim=1)
        / negative_count.clamp_min(1)
    )

    available_classes = (
        (positive_count > 0).double()
        + (negative_count > 0).double()
    )

    balanced_brier = (
        positive_error + negative_error
    ) / available_classes.clamp_min(1)

    return {
        "true_probability": true_probability,
        "joint_nll": joint_nll,
        "exact_accuracy": exact_accuracy,
        "occupancy_brier": occupancy_brier,
        "balanced_brier": balanced_brier,
    }


# ==========================================
# 4. EXPERIMENTAL LOOP
# ==========================================

@torch.no_grad()
def run_audit(
    benchmark,
    catalog,
    neural_prior,
    spatial_prior,
):
    results = {}

    for family in FAMILIES:

        print(f"\nENVIRONMENT: {family}")
        print("=" * 45)

        truth = benchmark["environments"][family]

        trajectory = benchmark["trajectories"][family]

        results[family] = {}

        for step in STEPS:

            collected = {}

            for start in range(
                0,
                len(truth),
                BATCH_SIZE,
            ):
                end = start + BATCH_SIZE

                observations = trajectory[
                    start:end, step
                ]

                actual_worlds = truth[start:end]

                log_likelihood = sensory_log_likelihood(
                    observations,
                    catalog,
                )

                posteriors = {}

                # Uniform-prior Bayesian control
                posteriors["Uniform"] = (
                    torch.log_softmax(
                        log_likelihood,
                        dim=-1,
                    )
                )

                # Neural-structural mixture conditions
                for weight in MIXTURE_WEIGHTS:

                    name = f"Lambda={weight}"

                    posteriors[name] = (
                        structural_log_posterior(
                            neural_prior,
                            spatial_prior,
                            log_likelihood,
                            weight,
                        )
                    )

                for name, log_posterior in posteriors.items():

                    metrics = evaluate_posterior(
                        log_posterior,
                        observations,
                        actual_worlds,
                        catalog,
                    )

                    collected.setdefault(name, {})

                    for metric, values in metrics.items():

                        collected[name].setdefault(
                            metric, []
                        ).append(values.cpu())

            results[family][step] = {
                name: {
                    metric: torch.cat(values)
                    for metric, values in records.items()
                }
                for name, records in collected.items()
            }

            print(f"Completed observation step {step}")

    return results


# ==========================================
# 5. SUMMARIZE RESULTS
# ==========================================

def summarize_results(results):

    summary = {}

    for family in FAMILIES:

        summary[family] = {}

        for step in STEPS:

            summary[family][step] = {}

            for name, metrics in results[family][step].items():

                summary[family][step][name] = {
                    metric: values.mean().item()
                    for metric, values in metrics.items()
                }

    return summary


def print_final_results(summary):

    final_step = STEPS[-1]

    for family in FAMILIES:

        print(f"\nFINAL RESULTS: {family}")
        print("=" * 50)

        for name, metrics in summary[family][final_step].items():

            print(f"\n{name}")

            print(
                "True-world probability: "
                f"{metrics['true_probability']:.6%}"
            )

            print(
                "Joint NLL: "
                f"{metrics['joint_nll']:.6f}"
            )

            print(
                "Exact-world accuracy: "
                f"{metrics['exact_accuracy']:.2%}"
            )

            print(
                "Occupancy Brier: "
                f"{metrics['occupancy_brier']:.6f}"
            )

            print(
                "Balanced Brier: "
                f"{metrics['balanced_brier']:.6f}"
            )


# ==========================================
# 6. VISUALIZATIONS
# ==========================================

def visualize_trajectories(
    summary,
    output_dir,
):

    metrics = [
        ("true_probability", "True-world probability"),
        ("joint_nll", "Joint NLL"),
        ("occupancy_brier", "Unseen occupancy Brier"),
    ]

    fig, axes = plt.subplots(
        len(metrics),
        len(FAMILIES),
        figsize=(18, 13),
        constrained_layout=True,
    )

    for row, (metric, ylabel) in enumerate(metrics):

        for col, family in enumerate(FAMILIES):

            ax = axes[row, col]

            for weight in MIXTURE_WEIGHTS:

                name = f"Lambda={weight}"

                values = [
                    summary[family][step][name][metric]
                    for step in STEPS
                ]

                ax.plot(
                    STEPS,
                    values,
                    marker="o",
                    label=name,
                )

            uniform = [
                summary[family][step]["Uniform"][metric]
                for step in STEPS
            ]

            ax.plot(
                STEPS,
                uniform,
                color="black",
                linestyle="--",
                marker="s",
                label="Uniform",
            )

            ax.set_title(f"{family} | {ylabel}")
            ax.set_xlabel("Observation step")
            ax.set_ylabel(ylabel)
            ax.set_xticks(STEPS)
            ax.grid(alpha=0.3)

    axes[0, 0].legend(fontsize=8)

    fig.suptitle(
        "Open-Sea-World-Model: Structural Inference",
        fontsize=18,
    )

    fig.savefig(
        output_dir / "structural_inference.png",
        dpi=200,
    )


def visualize_tradeoff(
    summary,
    output_dir,
):

    final_step = STEPS[-1]

    metrics = [
        ("true_probability", "True-world probability"),
        ("exact_accuracy", "Exact-world accuracy"),
        ("joint_nll", "Joint NLL"),
        ("balanced_brier", "Balanced Brier"),
    ]

    fig, axes = plt.subplots(
        2,
        2,
        figsize=(15, 10),
        constrained_layout=True,
    )

    positions = list(range(len(MIXTURE_WEIGHTS)))

    for ax, (metric, label) in zip(
        axes.flatten(),
        metrics,
    ):

        for family in FAMILIES:

            values = [
                summary[family][final_step][
                    f"Lambda={weight}"
                ][metric]
                for weight in MIXTURE_WEIGHTS
            ]

            ax.plot(
                positions,
                values,
                marker="o",
                label=family,
            )

        ax.set_title(label)

        ax.set_xlabel("Structural mixture weight")

        ax.set_xticks(
            positions,
            [str(w) for w in MIXTURE_WEIGHTS],
        )

        ax.set_ylabel(label)
        ax.legend()
        ax.grid(alpha=0.3)

    fig.suptitle(
        "Familiarity vs. Structural Flexibility",
        fontsize=18,
    )

    fig.savefig(
        output_dir / "structural_tradeoff.png",
        dpi=200,
    )


def visualize_prior_mass(
    neural_prior,
    spatial_prior,
    output_dir,
):

    neural_mass = neural_prior.exp()

    structural_mass = spatial_prior.exp()

    names = [
        "Neural prior",
        "Structural prior",
    ]

    masses = [
        neural_mass,
        structural_mass,
    ]

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(13, 5),
        constrained_layout=True,
    )

    for ax, name, mass in zip(
        axes,
        names,
        masses,
    ):

        familiar = mass[:50].sum().item()

        unfamiliar = mass[50:].sum().item()

        outside = max(
            0.0,
            1.0 - familiar - unfamiliar,
        )

        ax.bar(
            ["Familiar", "Unfamiliar", "Outside catalog"],
            [familiar, unfamiliar, outside],
        )

        ax.set_title(name)
        ax.set_ylabel("Probability mass")
        ax.set_ylim(0, 1.05)
        ax.tick_params(axis="x", rotation=15)
        ax.grid(axis="y", alpha=0.3)

    fig.suptitle(
        "Prior Probability Concentration"
    )

    fig.savefig(
        output_dir / "prior_concentration.png",
        dpi=200,
    )


# ==========================================
# 7. MAIN
# ==========================================

def main():

    torch.manual_seed(SEED)

    benchmark = torch.load(
        r.PROJECT_ROOT / "data" / "ood_benchmark.pt",
        map_location="cpu",
        weights_only=True,
    )

    assert (
        benchmark["config"]["sensor_error"]
        == SENSOR_ERROR
    )

    familiar, catalog = build_template_catalogs()

    assert len(familiar) == 50
    assert len(catalog) == 150

    # Verify catalog ordering before mass diagnostics
    assert torch.equal(
        catalog[:50].flatten(1),
        familiar.flatten(1),
    )

    models = r.load_models()

    model = models["Autoregressive"]

    model.eval()

    test_probability_audit(model, catalog)

    empty_observation = torch.zeros(
        1, 2, WORLD_SIZE, WORLD_SIZE
    )

    # Learned prior over complete worlds
    neural_prior = score_worlds(
        model,
        empty_observation,
        catalog,
    ).squeeze(0).cpu().double()

    # Structural prior over complete worlds
    spatial_prior = structural_log_prior(
        catalog.flatten(1),
        grid_size=WORLD_SIZE,
    ).cpu().double()

    assert neural_prior.shape == (len(catalog),)
    assert spatial_prior.shape == (len(catalog),)

    test_structural_inference(
        neural_prior,
        spatial_prior,
    )

    print("\nSTRUCTURAL INFERENCE AUDIT")
    print("-" * 35)

    print("Catalog size:", len(catalog))
    print("Evaluation steps:", STEPS)
    print("Mixture weights:", MIXTURE_WEIGHTS)

    print(
        "Neural catalog mass:",
        neural_prior.exp().sum().item(),
    )

    print(
        "Structural catalog mass:",
        spatial_prior.exp().sum().item(),
    )

    results = run_audit(
        benchmark,
        catalog,
        neural_prior,
        spatial_prior,
    )

    summary = summarize_results(results)

    print_final_results(summary)

    output_dir = (
        r.PROJECT_ROOT
        / "results"
        / "generative"
        / "ood"
        / "structural_inference"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    raw_results = {
        family: {
            step: {
                name: {
                    metric: values.tolist()
                    for metric, values in records.items()
                }
                for name, records in conditions.items()
            }
            for step, conditions in steps.items()
        }
        for family, steps in results.items()
    }

    with open(
        output_dir / "structural_inference.json",
        "w",
    ) as file:

        json.dump(
            {
                "config": {
                    "seed": SEED,
                    "steps": STEPS,
                    "mixture_weights": MIXTURE_WEIGHTS,
                    "sensor_error": SENSOR_ERROR,
                    "catalog_size": len(catalog),
                },
                "summary": summary,
                "raw_results": raw_results,
            },
            file,
            indent=4,
            allow_nan=False,
        )

    visualize_trajectories(
        summary,
        output_dir,
    )

    visualize_tradeoff(
        summary,
        output_dir,
    )

    visualize_prior_mass(
        neural_prior,
        spatial_prior,
        output_dir,
    )

    print("\nResults saved to:", output_dir)

    plt.show()


if __name__ == "__main__":
    main()
