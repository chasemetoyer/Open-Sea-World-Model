import json
import sys
from pathlib import Path
import torch
import matplotlib.pyplot as plt
import regenerative_imagination as r

from ood_inference import (
    build_template_catalogs,
    bayesian_occupancy
)

from ood_environment import FAMILIES


SEED = 17500

METHODS = [
    "Fresh",
    "Persistent",
    "Resample only",
    "Regenerative"
]

REFERENCES = [
    "Closed Bayesian",
    "Expanded Bayesian"
]

ALL_METHODS = METHODS + REFERENCES

def occupancy_metrics(
    occupancy,
    truth,
    holdout
):

    occupancy = occupancy.flatten(1).double()
    truth = truth.flatten(1).double()

    error = (occupancy - truth).pow(2)

    occupied = holdout & (truth == 1)
    empty = holdout & (truth == 0)

    return {
        "brier": (
            (error * holdout).sum(dim=1)
            / holdout.sum(dim=1)
        ),

        "occupied_error": (
            error * occupied
        ).sum(dim=1),

        "occupied_count": occupied.sum(dim=1),

        "empty_error": (
            error * empty
        ).sum(dim=1),

        "empty_count": empty.sum(dim=1)
    }

def evaluate_population(
    particles,
    log_weights,
    truth,
    holdout
):

    weights = log_weights.exp()

    particles = particles.reshape(
        len(truth), r.NUM_PARTICLES, -1
    ).double()

    truth_flat = truth.flatten(1).double()

    occupancy = (
        particles * weights.unsqueeze(-1)
    ).sum(dim=1)

    metrics = occupancy_metrics(
        occupancy,
        truth,
        holdout
    )

    matches = (
        particles == truth_flat.unsqueeze(1)
    )

    exact_matches = matches.all(dim=-1)

    metrics["true_world_mass"] = (
        weights * exact_matches
    ).sum(dim=1)

    metrics["coverage"] = (
        exact_matches.any(dim=1).double()
    )

    hamming_distance = (
        ~matches
    ).double().mean(dim=-1)

    metrics["nearest_world_error"] = (
        hamming_distance.min(dim=1).values
    )

    metrics["ess"] = (
        r.effective_sample_size(weights)
    )

    return metrics

@torch.no_grad()
def run_family(
    model,
    trajectory,
    worlds,
    holdout,
    familiar,
    expanded
):

    torch.manual_seed(SEED)

    results = {}

    for start in range(
        0, len(worlds), r.BATCH_SIZE
    ):

        end = min(
            start + r.BATCH_SIZE,
            len(worlds)
        )

        history = trajectory[start:end]
        truth = worlds[start:end]
        reserved = holdout[start:end]

        size = len(history)

        initial_particles, _ = r.draw_proposals(
            model,
            history[:, 0],
            r.NUM_PARTICLES
        )

        uniform_weights = torch.full(
            (size, r.NUM_PARTICLES),
            1.0 / r.NUM_PARTICLES,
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

            if step > 0:

                proposals, proposal_log_q = (
                    r.draw_proposals(
                        model,
                        observations,
                        r.NUM_PARTICLES
                    )
                )

                # Fresh imagination

                populations["Fresh"] = proposals.clone()

                # Persistent belief updates

                for name in [
                    "Persistent",
                    "Resample only",
                    "Regenerative"
                ]:

                    log_weights[name] = r.update_weights(
                        log_weights[name],
                        populations[name],
                        history[:, step - 1],
                        observations
                    )

                # Resampling

                for name in [
                    "Resample only",
                    "Regenerative"
                ]:

                    (
                        populations[name],
                        log_weights[name],
                        _
                    ) = r.resample_particles(
                        populations[name],
                        log_weights[name]
                    )

                # Evidence-corrected regeneration

                (
                    populations["Regenerative"],
                    acceptance
                ) = r.regenerate_particles(
                    model,
                    populations["Regenerative"],
                    observations,
                    proposals,
                    proposal_log_q
                )

            # Evaluate neural particle methods

            for name in METHODS:

                weights = log_weights[name].exp()

                torch.testing.assert_close(
                    weights.sum(dim=1),
                    torch.ones(
                        size,
                        dtype=torch.float64
                    )
                )

                metrics = evaluate_population(
                    populations[name],
                    log_weights[name],
                    truth,
                    reserved
                )

                for metric, value in metrics.items():

                    key = f"{name}/{metric}"

                    batch_results.setdefault(
                        key, []
                    ).append(value)

            # Evaluate Bayesian references

            for name, templates in [
                ("Closed Bayesian", familiar),
                ("Expanded Bayesian", expanded)
            ]:

                occupancy = bayesian_occupancy(
                    observations,
                    templates
                )

                metrics = occupancy_metrics(
                    occupancy,
                    truth,
                    reserved
                )

                for metric, value in metrics.items():

                    key = f"{name}/{metric}"

                    batch_results.setdefault(
                        key, []
                    ).append(value)

            batch_results.setdefault(
                "Regenerative/acceptance", []
            ).append(acceptance)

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

def balanced_brier(results, method):

    occupied_error = results[
        f"{method}/occupied_error"
    ].sum(dim=0)

    occupied_count = results[
        f"{method}/occupied_count"
    ].sum(dim=0)

    empty_error = results[
        f"{method}/empty_error"
    ].sum(dim=0)

    empty_count = results[
        f"{method}/empty_count"
    ].sum(dim=0)

    assert (occupied_count > 0).all()
    assert (empty_count > 0).all()

    occupied_brier = (
        occupied_error / occupied_count
    )

    empty_brier = (
        empty_error / empty_count
    )

    return (
        occupied_brier + empty_brier
    ) / 2

def summarize_results(all_results):

    summary = {}

    for family, results in all_results.items():

        print(f"\nFINAL RESULTS: {family}")
        print("=" * 45)

        summary[family] = {
            "methods": {},
            "comparisons": {}
        }

        for method in ALL_METHODS:

            brier = results[f"{method}/brier"]

            stats = {
                "initial_brier": (
                    brier[:, 0].mean().item()
                ),

                "final_brier": r.bootstrap_mean(
                    brier[:, -1]
                ),

                "balanced_brier": (
                    balanced_brier(
                        results, method
                    )[-1].item()
                ),

                "evidence_benefit": r.bootstrap_mean(
                    brier[:, 0] - brier[:, -1]
                )
            }

            if method in METHODS:

                for metric in [
                    "true_world_mass",
                    "coverage",
                    "nearest_world_error",
                    "ess"
                ]:

                    values = results[
                        f"{method}/{metric}"
                    ]

                    stats[metric] = r.bootstrap_mean(
                        values[:, -1]
                    )

            if method == "Regenerative":

                stats["acceptance"] = r.bootstrap_mean(
                    results[
                        "Regenerative/acceptance"
                    ][:, -1]
                )

            summary[family]["methods"][method] = stats

            print(f"\n{method}")

            for metric, value in stats.items():

                print(f"{metric}: {value}")

        print("\nPAIRED COMPARISONS")

        for method in [
            "Fresh",
            "Persistent",
            "Resample only"
        ]:

            comparison = {}

            for metric in [
                "brier",
                "true_world_mass",
                "coverage",
                "nearest_world_error"
            ]:

                control = results[
                    f"{method}/{metric}"
                ][:, -1]

                regenerative = results[
                    f"Regenerative/{metric}"
                ][:, -1]

                if metric in [
                    "brier",
                    "nearest_world_error"
                ]:

                    difference = control - regenerative

                else:

                    difference = regenerative - control

                comparison[metric] = (
                    r.bootstrap_mean(difference)
                )

            summary[family]["comparisons"][
                method
            ] = comparison

            print(f"\nRegenerative vs {method}")

            for metric, value in comparison.items():

                print(f"{metric}: {value}")

    return summary

def visualize_results(
    all_results,
    output_dir
):

    fig, axes = plt.subplots(
        3, 3,
        figsize=(19, 14),
        constrained_layout=True
    )

    for column, family in enumerate(FAMILIES):

        results = all_results[family]

        # Overall Brier score

        ax = axes[0, column]

        for method in ALL_METHODS:

            values = results[
                f"{method}/brier"
            ].mean(dim=0)

            ax.plot(
                values.numpy(),
                marker="o",
                markersize=3,
                label=method
            )

        ax.set_title(f"{family} | Occupancy error")
        ax.set_ylabel("Brier score")
        ax.legend(fontsize=8)

        # Balanced Brier score

        ax = axes[1, column]

        for method in ALL_METHODS:

            values = balanced_brier(
                results, method
            )

            ax.plot(
                values.numpy(),
                marker="o",
                markersize=3,
                label=method
            )

        ax.set_title(f"{family} | Balanced error")
        ax.set_ylabel("Balanced Brier")

        # Exact-world coverage

        ax = axes[2, column]

        for method in METHODS:

            values = results[
                f"{method}/coverage"
            ].mean(dim=0)

            ax.plot(
                values.numpy(),
                marker="o",
                markersize=3,
                label=method
            )

        ax.set_title(f"{family} | True-world coverage")
        ax.set_ylabel("Fraction of episodes")
        ax.set_ylim(0, 1.05)
        ax.legend(fontsize=8)

    for ax in axes.flatten():

        ax.set_xlabel("Observation step")
        ax.grid(alpha=0.3)

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Regenerative OOD Generalization"
    )

    fig.savefig(
        output_dir / "ood_regenerative.png",
        dpi=200
    )

def visualize_diagnostics(
    all_results,
    output_dir
):

    fig, axes = plt.subplots(
        3, 3,
        figsize=(18, 12),
        constrained_layout=True
    )

    for column, family in enumerate(FAMILIES):

        results = all_results[family]

        for row, metric, title in [
            (0, "true_world_mass", "True-world probability"),
            (1, "nearest_world_error", "Nearest world error")
        ]:

            ax = axes[row, column]

            for method in METHODS:

                values = results[
                    f"{method}/{metric}"
                ].mean(dim=0)

                ax.plot(
                    values.numpy(),
                    marker="o",
                    markersize=3,
                    label=method
                )

            ax.set_title(f"{family} | {title}")
            ax.legend(fontsize=8)

        ax = axes[2, column]

        acceptance = results[
            "Regenerative/acceptance"
        ].mean(dim=0)

        ax.plot(
            range(1, len(acceptance)),
            acceptance[1:].numpy(),
            marker="o"
        )

        ax.set_title(f"{family} | Proposal acceptance")
        ax.set_ylim(0, 1.05)

    for ax in axes.flatten():

        ax.set_xlabel("Observation step")
        ax.grid(alpha=0.3)

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Structural Flexibility Diagnostics"
    )

    fig.savefig(
        output_dir / "ood_regenerative_diagnostics.png",
        dpi=200
    )

def test_population_metrics():

    truth = torch.zeros(
        1,
        r.WORLD_SIZE,
        r.WORLD_SIZE
    )

    particles = torch.zeros(
        1,
        r.NUM_PARTICLES,
        r.WORLD_SIZE ** 2
    )

    log_weights = torch.full(
        (1, r.NUM_PARTICLES),
        1.0 / r.NUM_PARTICLES,
        dtype=torch.float64
    ).log()

    holdout = torch.ones(
        1,
        r.WORLD_SIZE ** 2,
        dtype=torch.bool
    )

    metrics = evaluate_population(
        particles,
        log_weights,
        truth,
        holdout
    )

    assert metrics["brier"].item() == 0.0

    torch.testing.assert_close(
        metrics["true_world_mass"],
        torch.ones(1, dtype=torch.float64)
    )

    assert metrics["coverage"].item() == 1.0

    assert (
        metrics["nearest_world_error"].item()
        == 0.0
    )

    # Make every imagined world incorrect

    particles[:, :, 0] = 1

    metrics = evaluate_population(
        particles,
        log_weights,
        truth,
        holdout
    )

    assert metrics["coverage"].item() == 0.0

    assert metrics["true_world_mass"].item() == 0.0

    torch.testing.assert_close(
        metrics["nearest_world_error"],
        torch.tensor(
            [1.0 / (r.WORLD_SIZE ** 2)],
            dtype=torch.float64
        )
    )

    print("OOD population metric tests passed.")

def main():

    benchmark = torch.load(
        r.PROJECT_ROOT / "data" / "ood_benchmark.pt",
        map_location="cpu",
        weights_only=True
    )

    assert benchmark["config"]["sensor_error"] == 0.05

    familiar, expanded = build_template_catalogs()

    models = r.load_models()

    model = models["Autoregressive"]

    model.eval()

    r.test_regeneration(model)

    test_population_metrics()

    all_results = {}

    print("\nREGENERATIVE OOD EXPERIMENT")
    print("---------------------------")

    print("Families:", len(FAMILIES))
    print("Particles:", r.NUM_PARTICLES)
    print("ESS threshold:", r.ESS_THRESHOLD)

    for family in FAMILIES:

        print(f"\nENVIRONMENT: {family}")
        print("=" * 45)

        worlds = benchmark["environments"][family]

        trajectory = benchmark["trajectories"][family]

        holdout = benchmark["holdout"]

        all_results[family] = run_family(
            model,
            trajectory,
            worlds,
            holdout,
            familiar,
            expanded
        )

    summary = summarize_results(all_results)

    output_dir = (
        r.PROJECT_ROOT
        / "results"
        / "generative"
        / "ood"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_dir / "ood_regenerative.json",
        "w"
    ) as file:

        json.dump({
            "config": {
                "seed": SEED,
                "particles": r.NUM_PARTICLES,
                "ess_threshold": r.ESS_THRESHOLD,
                "families": FAMILIES,
                "benchmark": benchmark["config"]
            },

            "summary": summary,

            "results": {
                family: {
                    metric: values.tolist()
                    for metric, values in results.items()
                }
                for family, results in all_results.items()
            }

        }, file, indent=4)

    visualize_results(
        all_results,
        output_dir
    )

    visualize_diagnostics(
        all_results,
        output_dir
    )

    print("\nResults saved to:", output_dir)

    plt.show()


if __name__ == "__main__":
    main()