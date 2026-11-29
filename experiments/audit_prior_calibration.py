import json
import math
import sys
from pathlib import Path
from audit_adaptive_priors import record_step
_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(_ROOT / "src"))
sys.path.insert(0, str(_ROOT / "experiments"))

import torch
import torch.nn.functional as F
import matplotlib.pyplot as plt

from audit_ood_prior import (
    r,
    FAMILIES,
    WORLD_SIZE,
    SENSOR_ERROR,
    score_worlds,
    sensory_log_likelihood,
    find_true_world_indices,
    build_template_catalogs,
    test_probability_audit
)

from structural_prior import structural_log_prior


# ============================================================
# CONFIGURATION
# ============================================================

SEED = 18600

STEPS = [0, 4, 8, 12]

EFFECTIVE_WEIGHTS = [
    0.0,
    0.01,
    0.05,
    0.10,
    0.25,
    0.50,
    0.75,
    0.90,
    0.95,
    0.99,
    1.0
]

NUM_CELLS = WORLD_SIZE ** 2

BOOTSTRAP_SAMPLES = 2000

METHODS = [
    "Neural + Structural",
    "Neural + Uniform"
]

METRICS = [
    "true_probability",
    "joint_nll",
    "exact_accuracy",
    "occupancy_brier",
    "balanced_brier"
]

OUTPUT_DIR = (
    _ROOT
    / "results"
    / "generative"
    / "ood"
    / "prior_calibration"
)


# ============================================================
# PROBABILITY UTILITIES
# ============================================================

def normalize_log_probs(log_probs):

    return log_probs - torch.logsumexp(
        log_probs,
        dim=-1,
        keepdim=True
    )


def catalog_log_mass(log_probs):

    return torch.logsumexp(
        log_probs,
        dim=-1
    )


def full_uniform_log_prior(catalog):

    return torch.full(
        (len(catalog),),
        -NUM_CELLS * math.log(2.0),
        dtype=torch.float64
    )


def catalog_uniform_log_prior(catalog):

    return torch.full(
        (len(catalog),),
        -math.log(len(catalog)),
        dtype=torch.float64
    )


# ============================================================
# EFFECTIVE MIXTURE CALIBRATION
# ============================================================

def calibrated_log_weights(
    effective_weight,
    neural_log_mass,
    alternative_log_mass
):

    if effective_weight == 0.0:

        return (
            torch.tensor(
                0.0,
                dtype=torch.float64
            ),
            torch.tensor(
                -float("inf"),
                dtype=torch.float64
            )
        )

    if effective_weight == 1.0:

        return (
            torch.tensor(
                -float("inf"),
                dtype=torch.float64
            ),
            torch.tensor(
                0.0,
                dtype=torch.float64
            )
        )

    effective_log_odds = (
        math.log(effective_weight)
        - math.log1p(-effective_weight)
    )

    nominal_log_odds = (
        effective_log_odds
        + neural_log_mass
        - alternative_log_mass
    )

    log_alternative_weight = F.logsigmoid(
        nominal_log_odds
    )

    log_neural_weight = F.logsigmoid(
        -nominal_log_odds
    )

    return (
        log_neural_weight,
        log_alternative_weight
    )


def effective_mixture_weight(
    log_neural_weight,
    log_alternative_weight,
    neural_log_mass,
    alternative_log_mass
):

    neural_component = (
        log_neural_weight
        + neural_log_mass
    )

    alternative_component = (
        log_alternative_weight
        + alternative_log_mass
    )

    normalization = torch.logaddexp(
        neural_component,
        alternative_component
    )

    return (
        alternative_component
        - normalization
    ).exp()


def calibrated_full_mixture(
    neural_log_prior,
    alternative_log_prior,
    effective_weight
):

    neural_log_mass = catalog_log_mass(
        neural_log_prior
    )

    alternative_log_mass = catalog_log_mass(
        alternative_log_prior
    )

    log_neural_weight, log_alternative_weight = (
        calibrated_log_weights(
            effective_weight,
            neural_log_mass,
            alternative_log_mass
        )
    )

    mixed_log_prior = torch.logaddexp(
        neural_log_prior + log_neural_weight,
        alternative_log_prior + log_alternative_weight
    )

    return (
        mixed_log_prior,
        log_neural_weight,
        log_alternative_weight
    )


def catalog_normalized_mixture(
    neural_log_prior,
    alternative_log_prior,
    effective_weight
):

    neural = normalize_log_probs(
        neural_log_prior
    )

    alternative = normalize_log_probs(
        alternative_log_prior
    )

    if effective_weight == 0.0:
        return neural

    if effective_weight == 1.0:
        return alternative

    return torch.logaddexp(
        neural + math.log1p(-effective_weight),
        alternative + math.log(effective_weight)
    )


# ============================================================
# BAYESIAN POSTERIOR
# ============================================================

def posterior_log_probs(
    log_prior,
    log_likelihood
):

    posterior_logits = (
        log_prior + log_likelihood
    )

    return torch.log_softmax(
        posterior_logits,
        dim=-1
    )


# ============================================================
# STRUCTURAL PRIOR NORMALIZATION TEST
# ============================================================

def test_structural_normalization():

    grid_size = 2

    cells = grid_size ** 2

    integers = torch.arange(
        2 ** cells,
        dtype=torch.long
    )

    shifts = torch.arange(
        cells,
        dtype=torch.long
    )

    worlds = (
        (
            integers.unsqueeze(1)
            >> shifts.unsqueeze(0)
        )
        & 1
    ).double()

    log_probs = structural_log_prior(
        worlds,
        grid_size=grid_size
    ).reshape(-1)

    assert len(log_probs) == 16

    torch.testing.assert_close(
        log_probs.exp().sum(),
        torch.tensor(
            1.0,
            dtype=torch.float64
        ),
        atol=1e-8,
        rtol=1e-8
    )

    print(
        "Exhaustive 2x2 structural "
        "normalization test passed."
    )


# ============================================================
# MATHEMATICAL CONTROL TESTS
# ============================================================

def test_calibration(
    neural_log_prior,
    structural_log_probs,
    uniform_log_probs
):

    neural_log_mass = catalog_log_mass(
        neural_log_prior
    )

    for alternative in [
        structural_log_probs,
        uniform_log_probs
    ]:

        alternative_log_mass = catalog_log_mass(
            alternative
        )

        for weight in EFFECTIVE_WEIGHTS:

            mixed, log_n, log_a = (
                calibrated_full_mixture(
                    neural_log_prior,
                    alternative,
                    weight
                )
            )

            effective = effective_mixture_weight(
                log_n,
                log_a,
                neural_log_mass,
                alternative_log_mass
            )

            torch.testing.assert_close(
                effective,
                torch.tensor(
                    weight,
                    dtype=torch.float64
                ),
                atol=1e-10,
                rtol=1e-10
            )

            normalized_full = (
                normalize_log_probs(mixed)
            )

            normalized_catalog = (
                catalog_normalized_mixture(
                    neural_log_prior,
                    alternative,
                    weight
                )
            )

            torch.testing.assert_close(
                normalized_full,
                normalized_catalog,
                atol=1e-9,
                rtol=1e-9
            )

            torch.testing.assert_close(
                normalized_full.exp().sum(),
                torch.tensor(
                    1.0,
                    dtype=torch.float64
                ),
                atol=1e-10,
                rtol=1e-10
            )

            # Sensory evidence must preserve equivalence.

            generator = torch.Generator()
            generator.manual_seed(SEED)

            fake_likelihood = -torch.rand(
                8,
                len(neural_log_prior),
                generator=generator,
                dtype=torch.float64
            ) * 20.0

            full_posterior = posterior_log_probs(
                mixed,
                fake_likelihood
            )

            catalog_posterior = posterior_log_probs(
                normalized_catalog,
                fake_likelihood
            )

            torch.testing.assert_close(
                full_posterior,
                catalog_posterior,
                atol=1e-9,
                rtol=1e-9
            )

            torch.testing.assert_close(
                full_posterior.exp().sum(dim=-1),
                torch.ones(
                    8,
                    dtype=torch.float64
                ),
                atol=1e-10,
                rtol=1e-10
            )

    print("Effective mixture calibration tests passed.")

    print("Catalog normalization equivalence tests passed.")

    print("Posterior normalization tests passed.")

    print("Mixture boundary tests passed.")


# ============================================================
# EVALUATION METRICS
# ============================================================

def evaluate_posterior(
    log_posterior,
    truth,
    observations,
    catalog
):

    posterior = log_posterior.exp()

    truth_flat = truth.flatten(1).double()

    catalog_flat = catalog.flatten(1).double()

    true_indices = find_true_world_indices(
        truth,
        catalog
    )

    rows = torch.arange(
        len(truth),
        device=posterior.device
    )

    true_probability = posterior[
        rows,
        true_indices
    ]

    joint_nll = -log_posterior[
        rows,
        true_indices
    ]

    predicted_indices = posterior.argmax(
        dim=-1
    )

    exact_accuracy = (
        predicted_indices == true_indices
    ).double()

    occupancy = posterior @ catalog_flat

    observed_mask = observations[
        :, 0
    ].flatten(1).bool()

    unseen_mask = ~observed_mask

    squared_error = (
        occupancy - truth_flat
    ).square()

    unseen_count = unseen_mask.sum(
        dim=-1
    )

    assert (unseen_count > 0).all()

    occupancy_brier = (
        (
            squared_error * unseen_mask
        ).sum(dim=-1)
        / unseen_count
    )

    positive_mask = (
        unseen_mask
        & (truth_flat == 1)
    )

    negative_mask = (
        unseen_mask
        & (truth_flat == 0)
    )

    positive_count = positive_mask.sum(
        dim=-1
    )

    negative_count = negative_mask.sum(
        dim=-1
    )

    positive_error = (
        (
            squared_error * positive_mask
        ).sum(dim=-1)
        / positive_count.clamp(min=1)
    )

    negative_error = (
        (
            squared_error * negative_mask
        ).sum(dim=-1)
        / negative_count.clamp(min=1)
    )

    positive_present = (
        positive_count > 0
    ).double()

    negative_present = (
        negative_count > 0
    ).double()

    balanced_brier = (
        positive_error * positive_present
        + negative_error * negative_present
    ) / (
        positive_present
        + negative_present
    ).clamp(min=1)

    return {
        "true_probability": true_probability.cpu(),

        "joint_nll": joint_nll.cpu(),

        "exact_accuracy": exact_accuracy.cpu(),

        "occupancy_brier": occupancy_brier.cpu(),

        "balanced_brier": balanced_brier.cpu()
    }


# ============================================================
# BOOTSTRAP CONFIDENCE INTERVALS
# ============================================================

def bootstrap_summary(values):

    values = values.double().cpu()

    generator = torch.Generator()

    generator.manual_seed(SEED)

    sample_indices = torch.randint(
        low=0,
        high=len(values),
        size=(
            BOOTSTRAP_SAMPLES,
            len(values)
        ),
        generator=generator
    )

    bootstrap_means = values[
        sample_indices
    ].mean(dim=1)

    return {
        "mean": values.mean().item(),

        "lower": torch.quantile(
            bootstrap_means,
            0.025
        ).item(),

        "upper": torch.quantile(
            bootstrap_means,
            0.975
        ).item()
    }


def summarize_metrics(metrics):

    return {
        name: bootstrap_summary(values)
        for name, values in metrics.items()
    }


# ============================================================
# PREPARE ALL PRIOR CONDITIONS
# ============================================================

def build_prior_conditions(
    neural_log_prior,
    structural_log_probs,
    uniform_log_probs
):

    conditions = {}

    calibration = {}

    alternatives = {
        "Neural + Structural": structural_log_probs,
        "Neural + Uniform": uniform_log_probs
    }

    neural_log_mass = catalog_log_mass(
        neural_log_prior
    )

    for method, alternative in alternatives.items():

        conditions[method] = {}

        calibration[method] = {}

        alternative_log_mass = catalog_log_mass(
            alternative
        )

        for weight in EFFECTIVE_WEIGHTS:

            mixed, log_n, log_a = (
                calibrated_full_mixture(
                    neural_log_prior,
                    alternative,
                    weight
                )
            )

            actual_weight = effective_mixture_weight(
                log_n,
                log_a,
                neural_log_mass,
                alternative_log_mass
            )

            conditions[method][weight] = (
                normalize_log_probs(mixed)
            )

            calibration[method][weight] = {
                "requested_effective_weight": weight,

                "actual_effective_weight": (
                    actual_weight.item()
                ),

                "nominal_neural_weight": (
                    log_n.exp().item()
                ),

                "nominal_alternative_weight": (
                    log_a.exp().item()
                ),

                "log10_nominal_neural_weight": (
                    log_n.item() / math.log(10)
                    if torch.isfinite(log_n)
                    else None
                ),

                "log10_nominal_alternative_weight": (
                    log_a.item() / math.log(10)
                    if torch.isfinite(log_a)
                    else None
                ),

                "mixed_catalog_mass": (
                    catalog_log_mass(mixed)
                    .exp()
                    .item()
                )
            }

    return conditions, calibration


# ============================================================
# RUN EXPERIMENT
# ============================================================

@torch.no_grad()
def run_experiment(
    benchmark,
    catalog,
    conditions,
    neural_log_prior,
    structural_log_probs
):

    results = {}

    for family in FAMILIES:

        print(f"\nENVIRONMENT: {family}")

        print("=" * 55)

        truth = benchmark[
            "environments"
        ][family].cpu()

        trajectories = benchmark[
            "trajectories"
        ][family].cpu()

        results[family] = {}

        print("Episodes:", len(truth))

        for step in STEPS:

            observations = trajectories[
                :, step
            ]

            likelihood = sensory_log_likelihood(
                observations,
                catalog
            )

            true_indices = find_true_world_indices(
                truth,
                catalog
            )

            # Same unseen-cell mask used for Brier
            # scoring in evaluate_posterior().
            evaluation_mask = (
                ~observations[:, 0].bool()
            )

            record_step(
                family=family,
                step=step,
                catalog=catalog,
                neural_log_prior=neural_log_prior,
                structural_log_prior=structural_log_probs,
                log_likelihood=likelihood,
                true_indices=true_indices,
                evaluation_mask=evaluation_mask,
            )

            results[family][step] = {}

            for method in METHODS:

                results[family][step][method] = {}

                for weight in EFFECTIVE_WEIGHTS:

                    prior = conditions[
                        method
                    ][weight]

                    posterior = posterior_log_probs(
                        prior,
                        likelihood
                    )

                    metrics = evaluate_posterior(
                        posterior,
                        truth,
                        observations,
                        catalog
                    )

                    results[
                        family
                    ][step][method][weight] = metrics

            print(
                f"Completed observation step {step}"
            )

    return results


# ============================================================
# SUMMARIZE RESULTS
# ============================================================

def summarize_results(results):

    summary = {}

    for family in FAMILIES:

        summary[family] = {}

        for step in STEPS:

            summary[family][step] = {}

            for method in METHODS:

                summary[
                    family
                ][step][method] = {}

                for weight in EFFECTIVE_WEIGHTS:

                    metrics = results[
                        family
                    ][step][method][weight]

                    summary[
                        family
                    ][step][method][weight] = (
                        summarize_metrics(metrics)
                    )

    return summary


# ============================================================
# PAIRED STRUCTURAL VS UNIFORM COMPARISON
# ============================================================

def paired_comparisons(results):

    comparisons = {}

    for family in FAMILIES:

        comparisons[family] = {}

        for step in STEPS:

            comparisons[family][step] = {}

            for weight in EFFECTIVE_WEIGHTS:

                structural = results[
                    family
                ][step][
                    "Neural + Structural"
                ][weight]

                uniform = results[
                    family
                ][step][
                    "Neural + Uniform"
                ][weight]

                comparisons[
                    family
                ][step][weight] = {}

                for metric in METRICS:

                    if metric in [
                        "true_probability",
                        "exact_accuracy"
                    ]:

                        improvement = (
                            structural[metric]
                            - uniform[metric]
                        )

                    else:

                        improvement = (
                            uniform[metric]
                            - structural[metric]
                        )

                    comparisons[
                        family
                    ][step][weight][metric] = (
                        bootstrap_summary(improvement)
                    )

    return comparisons


# ============================================================
# TERMINAL OUTPUT
# ============================================================

def print_calibration(calibration):

    print("\nEFFECTIVE MIXTURE CALIBRATION")

    print("=" * 60)

    for method in METHODS:

        print(f"\n{method}")

        print("-" * 55)

        for weight in EFFECTIVE_WEIGHTS:

            values = calibration[
                method
            ][weight]

            print(
                f"Effective = {weight:>5.2f} | "
                f"Nominal alternative = "
                f"{values['nominal_alternative_weight']:.12f} | "
                f"Nominal neural = "
                f"{values['nominal_neural_weight']:.6e}"
            )


def print_final_results(
    summary,
    comparisons
):

    final_step = STEPS[-1]

    for family in FAMILIES:

        print(f"\nFINAL RESULTS: {family}")

        print("=" * 70)

        for method in METHODS:

            print(f"\n{method}")

            print("-" * 70)

            print(
                f"{'Weight':>7} "
                f"{'True Prob':>12} "
                f"{'Accuracy':>10} "
                f"{'NLL':>10} "
                f"{'Brier':>10} "
                f"{'Balanced':>10}"
            )

            for weight in EFFECTIVE_WEIGHTS:

                values = summary[
                    family
                ][final_step][method][weight]

                print(
                    f"{weight:7.2f} "
                    f"{values['true_probability']['mean']:12.4%} "
                    f"{values['exact_accuracy']['mean']:10.2%} "
                    f"{values['joint_nll']['mean']:10.4f} "
                    f"{values['occupancy_brier']['mean']:10.4f} "
                    f"{values['balanced_brier']['mean']:10.4f}"
                )

        print(
            "\nPAIRED STRUCTURAL BENEFIT "
            "OVER UNIFORM"
        )

        print("-" * 70)

        for weight in EFFECTIVE_WEIGHTS:

            print(f"\nEffective weight: {weight}")

            values = comparisons[
                family
            ][final_step][weight]

            for metric in [
                "joint_nll",
                "occupancy_brier",
                "balanced_brier"
            ]:

                value = values[metric]

                print(
                    f"{metric}: "
                    f"{value['mean']:+.6f} "
                    f"[{value['lower']:+.6f}, "
                    f"{value['upper']:+.6f}]"
                )


# ============================================================
# VISUALIZATION 1
# MATCHED EFFECTIVE WEIGHT COMPARISON
# ============================================================

def visualize_calibration(summary):

    fig, axes = plt.subplots(
        4,
        3,
        figsize=(17, 15),
        constrained_layout=True
    )

    final_step = STEPS[-1]

    plot_metrics = [
        (
            "true_probability",
            "True-world probability"
        ),
        (
            "exact_accuracy",
            "Exact-world accuracy"
        ),
        (
            "joint_nll",
            "Joint NLL"
        ),
        (
            "balanced_brier",
            "Balanced Brier"
        )
    ]

    colors = {
        "Neural + Structural": "tab:blue",
        "Neural + Uniform": "tab:orange"
    }

    for column, family in enumerate(FAMILIES):

        for row, (metric, title) in enumerate(
            plot_metrics
        ):

            ax = axes[row, column]

            for method in METHODS:

                means = []

                lower = []

                upper = []

                for weight in EFFECTIVE_WEIGHTS:

                    values = summary[
                        family
                    ][final_step][method][weight][metric]

                    means.append(values["mean"])

                    lower.append(values["lower"])

                    upper.append(values["upper"])

                ax.plot(
                    EFFECTIVE_WEIGHTS,
                    means,
                    marker="o",
                    color=colors[method],
                    label=method
                )

                ax.fill_between(
                    EFFECTIVE_WEIGHTS,
                    lower,
                    upper,
                    color=colors[method],
                    alpha=0.12
                )

            ax.set_title(
                f"{family} | {title}"
            )

            ax.set_xlabel(
                "Effective alternative prior weight"
            )

            ax.grid(alpha=0.25)

            if metric in [
                "true_probability",
                "exact_accuracy"
            ]:

                ax.set_ylim(0, 1.0)

    handles, labels = axes[0, 0].get_legend_handles_labels()

    fig.legend(
        handles,
        labels,
        loc="outside upper center",
        ncol=2
    )

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Effective Prior Calibration",
        fontsize=17
    )

    fig.savefig(
        OUTPUT_DIR / "effective_prior_calibration.png",
        dpi=200,
        bbox_inches="tight"
    )


# ============================================================
# VISUALIZATION 2
# STRUCTURAL KNOWLEDGE BENEFIT
# ============================================================

def visualize_structural_benefit(comparisons):

    fig, axes = plt.subplots(
        3,
        3,
        figsize=(16, 12),
        constrained_layout=True
    )

    final_step = STEPS[-1]

    plot_metrics = [
        (
            "joint_nll",
            "Joint NLL improvement"
        ),
        (
            "occupancy_brier",
            "Occupancy Brier improvement"
        ),
        (
            "balanced_brier",
            "Balanced Brier improvement"
        )
    ]

    for column, family in enumerate(FAMILIES):

        for row, (metric, title) in enumerate(
            plot_metrics
        ):

            ax = axes[row, column]

            means = []

            lower = []

            upper = []

            for weight in EFFECTIVE_WEIGHTS:

                values = comparisons[
                    family
                ][final_step][weight][metric]

                means.append(values["mean"])

                lower.append(values["lower"])

                upper.append(values["upper"])

            ax.axhline(
                0.0,
                color="black",
                linestyle="--",
                linewidth=1
            )

            ax.plot(
                EFFECTIVE_WEIGHTS,
                means,
                marker="o",
                color="tab:green"
            )

            ax.fill_between(
                EFFECTIVE_WEIGHTS,
                lower,
                upper,
                color="tab:green",
                alpha=0.20
            )

            ax.set_title(
                f"{family} | {title}"
            )

            ax.set_xlabel(
                "Effective alternative prior weight"
            )

            ax.grid(alpha=0.25)

    fig.suptitle(
        "Does Structural Knowledge Outperform "
        "Uniform Exploration?\n"
        "Positive = Structural Better | "
        "Negative = Uniform Better",
        fontsize=16
    )

    fig.savefig(
        OUTPUT_DIR / "structural_benefit.png",
        dpi=200,
        bbox_inches="tight"
    )


# ============================================================
# VISUALIZATION 3
# BELIEF EVOLUTION
# ============================================================

def visualize_belief_evolution(summary):

    selected_weights = [
        0.0,
        0.25,
        0.50,
        0.75,
        1.0
    ]

    fig, axes = plt.subplots(
        2,
        3,
        figsize=(17, 9),
        constrained_layout=True
    )

    for row, method in enumerate(METHODS):

        for column, family in enumerate(FAMILIES):

            ax = axes[row, column]

            for weight in selected_weights:

                values = [
                    summary[
                        family
                    ][step][method][weight][
                        "true_probability"
                    ]["mean"]

                    for step in STEPS
                ]

                ax.plot(
                    STEPS,
                    values,
                    marker="o",
                    label=f"Effective = {weight}"
                )

            ax.set_title(
                f"{family} | {method}"
            )

            ax.set_xlabel(
                "Observation step"
            )

            ax.set_ylabel(
                "True-world probability"
            )

            ax.set_xticks(STEPS)

            ax.set_ylim(0, 1.0)

            ax.grid(alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()

    fig.legend(
        handles,
        labels,
        loc="outside upper center",
        ncol=5
    )

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Calibrated Belief Evolution",
        fontsize=16
    )

    fig.savefig(
        OUTPUT_DIR / "calibrated_belief_evolution.png",
        dpi=200,
        bbox_inches="tight"
    )


# ============================================================
# VISUALIZATION 4
# FAMILIARITY VS NOVELTY TRADE-OFF
# ============================================================

def visualize_tradeoff(summary):

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(15, 6),
        constrained_layout=True
    )

    final_step = STEPS[-1]

    family_names = {
        str(family).lower(): family
        for family in FAMILIES
    }

    familiar_key = family_names["familiar"]

    scaled_key = family_names["scaled"]

    novel_key = family_names["novel"]

    for method in METHODS:

        familiar = []

        scaled = []

        novel = []

        for weight in EFFECTIVE_WEIGHTS:

            familiar.append(
                summary[
                    familiar_key
                ][final_step][method][weight][
                    "exact_accuracy"
                ]["mean"]
            )

            scaled.append(
                summary[
                    scaled_key
                ][final_step][method][weight][
                    "exact_accuracy"
                ]["mean"]
            )

            novel.append(
                summary[
                    novel_key
                ][final_step][method][weight][
                    "exact_accuracy"
                ]["mean"]
            )

        axes[0].plot(
            familiar,
            scaled,
            marker="o",
            label=method
        )

        axes[1].plot(
            familiar,
            novel,
            marker="o",
            label=method
        )

        for i, weight in enumerate(
            EFFECTIVE_WEIGHTS
        ):

            if weight in [
                0.0,
                0.5,
                0.9,
                1.0
            ]:

                axes[0].annotate(
                    str(weight),
                    (
                        familiar[i],
                        scaled[i]
                    ),
                    fontsize=8,
                    xytext=(4, 5),
                    textcoords="offset points"
                )

                axes[1].annotate(
                    str(weight),
                    (
                        familiar[i],
                        novel[i]
                    ),
                    fontsize=8,
                    xytext=(4, 5),
                    textcoords="offset points"
                )

    axes[0].set_title(
        "Familiarity vs. Scale Generalization"
    )

    axes[0].set_ylabel(
        "Scaled exact-world accuracy"
    )

    axes[1].set_title(
        "Familiarity vs. Novel Generalization"
    )

    axes[1].set_ylabel(
        "Novel exact-world accuracy"
    )

    for ax in axes:

        ax.set_xlabel(
            "Familiar exact-world accuracy"
        )

        ax.set_xlim(0, 1)

        ax.set_ylim(0, 1)

        ax.grid(alpha=0.25)

        ax.legend()

    fig.suptitle(
        "Learned Knowledge vs. "
        "Structural Flexibility",
        fontsize=16
    )

    fig.savefig(
        OUTPUT_DIR / "familiarity_novelty_tradeoff.png",
        dpi=200,
        bbox_inches="tight"
    )


# ============================================================
# VISUALIZATION 5
# EFFECTIVE VS NOMINAL MIXTURE
# ============================================================

def visualize_nominal_weights(calibration):

    fig, ax = plt.subplots(
        figsize=(10, 6),
        constrained_layout=True
    )

    interior_weights = [
        weight
        for weight in EFFECTIVE_WEIGHTS
        if 0.0 < weight < 1.0
    ]

    for method in METHODS:

        values = [
            calibration[
                method
            ][weight][
                "log10_nominal_neural_weight"
            ]

            for weight in interior_weights
        ]

        ax.plot(
            interior_weights,
            values,
            marker="o",
            label=method
        )

    ax.set_title(
        "Nominal Neural Weight Required "
        "for Matched Effective Mixtures"
    )

    ax.set_xlabel(
        "Effective alternative prior weight"
    )

    ax.set_ylabel(
        "Log10 nominal neural weight"
    )

    ax.grid(alpha=0.25)

    ax.legend()

    fig.savefig(
        OUTPUT_DIR / "nominal_effective_weights.png",
        dpi=200,
        bbox_inches="tight"
    )


# ============================================================
# SAVE RESULTS
# ============================================================

def save_results(
    summary,
    comparisons,
    calibration,
    results,
    prior_masses
):

    output = {
        "config": {
            "seed": SEED,

            "steps": STEPS,

            "effective_weights": EFFECTIVE_WEIGHTS,

            "bootstrap_samples": BOOTSTRAP_SAMPLES,

            "sensor_error": SENSOR_ERROR,

            "world_size": WORLD_SIZE,

            "evaluation": "restricted_catalog",

            "occupancy_evaluation": "all_unobserved_cells",

            "prior_masses": prior_masses
        },

        "calibration": calibration,

        "summary": summary,

        "paired_comparisons": comparisons
    }

    with open(
        OUTPUT_DIR / "prior_calibration.json",
        "w"
    ) as file:

        json.dump(
            output,
            file,
            indent=4,
            allow_nan=False
        )

    torch.save(
        results,
        OUTPUT_DIR / "prior_calibration_raw.pt"
    )


# ============================================================
# MAIN
# ============================================================

@torch.no_grad()
def main():

    torch.manual_seed(SEED)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print(
        "\nSTAGE 5.6D.3C: "
        "EFFECTIVE PRIOR CALIBRATION"
    )

    print("=" * 65)

    benchmark = torch.load(
        _ROOT / "data" / "ood_benchmark.pt",
        map_location="cpu",
        weights_only=True
    )

    assert math.isclose(
        float(
            benchmark["config"]["sensor_error"]
        ),
        SENSOR_ERROR,
        abs_tol=1e-8
    )

    familiar, catalog = (
        build_template_catalogs()
    )

    familiar = familiar.cpu()

    catalog = catalog.cpu()

    assert len(familiar) == 50

    assert len(catalog) == 150

    assert len(
        torch.unique(
            catalog.flatten(1),
            dim=0
        )
    ) == len(catalog)

    models = r.load_models()

    model = models[
        "Autoregressive"
    ].cpu().eval()

    for parameter in model.parameters():

        parameter.requires_grad_(False)

    test_probability_audit(
        model,
        catalog
    )

    test_structural_normalization()

    empty_observation = torch.zeros(
        1,
        2,
        WORLD_SIZE,
        WORLD_SIZE
    )

    neural_log_prior = score_worlds(
        model,
        empty_observation,
        catalog
    ).reshape(-1).double()

    structural_log_probs = (
        structural_log_prior(
            catalog.flatten(1)
        ).reshape(-1).double()
    )

    uniform_log_probs = (
        full_uniform_log_prior(catalog)
    )

    assert len(neural_log_prior) == len(catalog)

    assert len(structural_log_probs) == len(catalog)

    for prior in [
        neural_log_prior,
        structural_log_probs,
        uniform_log_probs
    ]:

        assert torch.isfinite(prior).all()

        assert (prior <= 1e-6).all()

        assert prior.exp().sum() <= 1.000001

    prior_masses = {
        "neural": neural_log_prior.exp().sum().item(),

        "structural": structural_log_probs.exp().sum().item(),

        "uniform": uniform_log_probs.exp().sum().item()
    }

    print("\nPRIOR PROBABILITY MASS")

    print("-" * 55)

    print(
        "Neural catalog mass:",
        f"{prior_masses['neural']:.10e}"
    )

    print(
        "Structural catalog mass:",
        f"{prior_masses['structural']:.10e}"
    )

    print(
        "Uniform catalog mass:",
        f"{prior_masses['uniform']:.10e}"
    )

    print(
        "Neural / Structural mass ratio:",
        prior_masses["neural"]
        / prior_masses["structural"]
    )

    test_calibration(
        neural_log_prior,
        structural_log_probs,
        uniform_log_probs
    )

    conditions, calibration = (
        build_prior_conditions(
            neural_log_prior,
            structural_log_probs,
            uniform_log_probs
        )
    )

    # Confirm that the uniform endpoint reproduces
    # the catalog-uniform Bayesian control.

    torch.testing.assert_close(
        conditions["Neural + Uniform"][1.0],
        catalog_uniform_log_prior(catalog),
        atol=1e-10,
        rtol=1e-10
    )

    # Both experiments must begin with the
    # identical frozen neural prior.

    torch.testing.assert_close(
        conditions["Neural + Structural"][0.0],
        conditions["Neural + Uniform"][0.0]
    )

    print("Baseline equivalence tests passed.")

    print_calibration(calibration)

    print("\nEXPERIMENT CONFIGURATION")

    print("-" * 55)

    print("Catalog size:", len(catalog))

    print("Environment families:", FAMILIES)

    print("Observation steps:", STEPS)

    print("Effective weights:", EFFECTIVE_WEIGHTS)

    print("Bootstrap samples:", BOOTSTRAP_SAMPLES)

    results = run_experiment(
        benchmark,
        catalog,
        conditions,
        neural_log_prior,
        structural_log_probs
    )

    summary = summarize_results(
        results
    )

    comparisons = paired_comparisons(
        results
    )

    print_final_results(
        summary,
        comparisons
    )

    save_results(
        summary,
        comparisons,
        calibration,
        results,
        prior_masses
    )

    visualize_calibration(summary)

    visualize_structural_benefit(comparisons)

    visualize_belief_evolution(summary)

    visualize_tradeoff(summary)

    visualize_nominal_weights(calibration)

    print("\nSTAGE 5.6D.3C COMPLETED")

    print("Results saved to:", OUTPUT_DIR)

    plt.show()


if __name__ == "__main__":

    main()