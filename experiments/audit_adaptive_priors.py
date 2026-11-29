
import json
from pathlib import Path

import numpy as np
import torch
import matplotlib.pyplot as plt


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

RESULTS_DIR = (
    ROOT
    / "results"
    / "generative"
    / "ood"
    / "adaptive_priors"
)

INPUT_DIR = RESULTS_DIR / "inputs"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)
INPUT_DIR.mkdir(parents=True, exist_ok=True)

FAMILIES = ["Familiar", "Scaled", "Novel"]

STEPS = [0, 4, 8, 12]

EXPERTS = [
    "Neural",
    "Structural",
    "Uniform",
]

BOOTSTRAP_SAMPLES = 2000
BOOTSTRAP_SEED = 2026

DTYPE = torch.float64

MODEL_WEIGHTS = torch.tensor(
    [1 / 3, 1 / 3, 1 / 3],
    dtype=DTYPE,
)


# ============================================================
# DATA EXPORT INTERFACE
# ============================================================

def record_step(
    family,
    step,
    catalog,
    neural_log_prior,
    structural_log_prior,
    log_likelihood,
    true_indices,
    evaluation_mask,
):
    """
    Export one observation step from the existing
    prior calibration experiment.

    Expected shapes:

        catalog:              [K, 9, 9]
        neural_log_prior:     [K]
        structural_log_prior: [K]
        log_likelihood:       [N, K]
        true_indices:         [N]
        evaluation_mask:      [N, 9, 9]

    K = number of candidate worlds.
    N = number of evaluation episodes.

    evaluation_mask must be True for cells
    included in the Brier score.
    """

    payload = {
        "family": str(family),
        "step": int(step),

        "catalog": torch.as_tensor(
            catalog
        ).detach().cpu(),

        "neural_log_prior": torch.as_tensor(
            neural_log_prior,
            dtype=DTYPE,
        ).detach().cpu(),

        "structural_log_prior": torch.as_tensor(
            structural_log_prior,
            dtype=DTYPE,
        ).detach().cpu(),

        "log_likelihood": torch.as_tensor(
            log_likelihood,
            dtype=DTYPE,
        ).detach().cpu(),

        "true_indices": torch.as_tensor(
            true_indices,
            dtype=torch.long,
        ).detach().cpu(),

        "evaluation_mask": torch.as_tensor(
            evaluation_mask,
            dtype=torch.bool,
        ).detach().cpu(),
    }

    path = INPUT_DIR / (
        f"{family.lower()}_step_{step}.pt"
    )

    torch.save(payload, path)

    print(f"Exported arbitration inputs: {path}")


# ============================================================
# NUMERICAL UTILITIES
# ============================================================

def normalize_log_probs(log_probs, dim=-1):

    normalizer = torch.logsumexp(
        log_probs,
        dim=dim,
        keepdim=True,
    )

    if not torch.isfinite(normalizer).all():
        raise ValueError(
            "Cannot normalize a distribution "
            "with zero or invalid total mass."
        )

    return log_probs - normalizer


def log_weights(weights):

    weights = torch.as_tensor(
        weights,
        dtype=DTYPE,
    )

    if torch.any(weights < 0):
        raise ValueError("Negative mixture weight.")

    if weights.sum() <= 0:
        raise ValueError("Mixture has no mass.")

    weights = weights / weights.sum()

    result = torch.full_like(
        weights,
        -torch.inf,
    )

    positive = weights > 0

    result[positive] = torch.log(
        weights[positive]
    )

    return result


def assert_normalized(log_probs):

    totals = log_probs.exp().sum(dim=-1)

    assert torch.allclose(
        totals,
        torch.ones_like(totals),
        atol=1e-10,
        rtol=1e-10,
    )


def build_priors(
    neural_log_prior,
    structural_log_prior,
):

    neural = normalize_log_probs(
        neural_log_prior.reshape(-1)
    )

    structural = normalize_log_probs(
        structural_log_prior.reshape(-1)
    )

    uniform = normalize_log_probs(
        torch.zeros_like(neural)
    )

    priors = torch.stack(
        [neural, structural, uniform],
        dim=0,
    )

    assert_normalized(priors)

    return priors


# ============================================================
# ADAPTIVE BAYESIAN MODEL AVERAGING
# ============================================================

def adaptive_posterior(
    priors,
    likelihood,
    initial_weights=MODEL_WEIGHTS,
):

    """
    priors:     [3, K]
    likelihood: [N, K]

    Returns:

        world_posterior:    [N, K]
        responsibilities:   [N, 3]
        expert_posteriors:  [N, 3, K]
        model_log_evidence: [N, 3]
    """

    joint = (
        priors.unsqueeze(0)
        + likelihood.unsqueeze(1)
    )

    model_log_evidence = torch.logsumexp(
        joint,
        dim=-1,
    )

    if not torch.isfinite(
        model_log_evidence
    ).all():
        raise ValueError(
            "At least one expert assigns zero "
            "probability to all observed evidence."
        )

    expert_posteriors = (
        joint
        - model_log_evidence.unsqueeze(-1)
    )

    responsibility_logits = (
        model_log_evidence
        + log_weights(initial_weights).unsqueeze(0)
    )

    log_responsibilities = normalize_log_probs(
        responsibility_logits
    )

    world_posterior = torch.logsumexp(
        expert_posteriors
        + log_responsibilities.unsqueeze(-1),
        dim=1,
    )

    assert_normalized(world_posterior)
    assert_normalized(log_responsibilities)
    assert_normalized(expert_posteriors)

    return {
        "world_posterior": world_posterior,
        "responsibilities": (
            log_responsibilities.exp()
        ),
        "expert_posteriors": expert_posteriors,
        "model_log_evidence": model_log_evidence,
    }


# ============================================================
# STATIC PRIOR MIXTURE
# ============================================================

def static_mixture_posterior(
    priors,
    likelihood,
    weights,
):

    mixture_prior = torch.logsumexp(
        priors
        + log_weights(weights).unsqueeze(-1),
        dim=0,
    )

    return normalize_log_probs(
        mixture_prior.unsqueeze(0)
        + likelihood
    )


# ============================================================
# FIXED POSTERIOR POOLING CONTROL
# ============================================================

def fixed_posterior_pool(
    expert_posteriors,
    weights,
):

    pooled = torch.logsumexp(
        expert_posteriors
        + log_weights(weights).reshape(1, -1, 1),
        dim=1,
    )

    assert_normalized(pooled)

    return pooled


# ============================================================
# MATHEMATICAL TESTS
# ============================================================

def run_tests():

    priors = torch.log(
        torch.tensor(
            [
                [0.80, 0.15, 0.05],
                [0.10, 0.80, 0.10],
                [1 / 3, 1 / 3, 1 / 3],
            ],
            dtype=DTYPE,
        )
    )

    no_evidence = torch.zeros(
        2, 3,
        dtype=DTYPE,
    )

    result = adaptive_posterior(
        priors,
        no_evidence,
    )

    expected = MODEL_WEIGHTS.expand(2, -1)

    assert torch.allclose(
        result["responsibilities"],
        expected,
        atol=1e-10,
    )

    print("No-evidence responsibility test passed.")

    evidence = torch.log(
        torch.tensor(
            [
                [0.01, 0.95, 0.04],
                [0.90, 0.05, 0.05],
            ],
            dtype=DTYPE,
        )
    )

    result = adaptive_posterior(
        priors,
        evidence,
    )

    responsibilities = result[
        "responsibilities"
    ]

    assert responsibilities[0, 1] > (
        responsibilities[0, 0]
    )

    assert responsibilities[1, 0] > (
        responsibilities[1, 1]
    )

    print("Evidence responsiveness test passed.")

    static = static_mixture_posterior(
        priors,
        evidence,
        MODEL_WEIGHTS,
    )

    assert torch.allclose(
        result["world_posterior"],
        static,
        atol=1e-10,
        rtol=1e-10,
    )

    print("Bayesian mixture equivalence test passed.")

    for i in range(3):

        weights = torch.zeros(
            3,
            dtype=DTYPE,
        )

        weights[i] = 1.0

        boundary = adaptive_posterior(
            priors,
            evidence,
            weights,
        )

        expected_posterior = normalize_log_probs(
            priors[i].unsqueeze(0)
            + evidence
        )

        assert torch.allclose(
            boundary["world_posterior"],
            expected_posterior,
            atol=1e-10,
        )

    print("Single-expert boundary tests passed.")

    # Sequential updating must agree with
    # conditioning once on cumulative evidence.

    first_evidence = evidence * 0.4
    second_evidence = evidence * 0.6

    first = adaptive_posterior(
        priors,
        first_evidence,
    )

    sequential = normalize_log_probs(
        first["world_posterior"]
        + second_evidence
    )

    direct = adaptive_posterior(
        priors,
        first_evidence + second_evidence,
    )["world_posterior"]

    assert torch.allclose(
        sequential,
        direct,
        atol=1e-10,
    )

    print("Sequential evidence test passed.")


# ============================================================
# LOAD PREVIOUS EXPERIMENT INPUTS
# ============================================================

def load_step(family, step):

    path = INPUT_DIR / (
        f"{family.lower()}_step_{step}.pt"
    )

    if not path.exists():
        raise FileNotFoundError(
            f"\nMissing input: {path}\n"
            "Run the export hook from "
            "audit_prior_calibration.py first."
        )

    data = torch.load(
        path,
        map_location="cpu",
        weights_only=True,
    )

    catalog = data["catalog"].to(DTYPE)

    catalog = catalog.reshape(
        catalog.shape[0],
        -1,
    )

    likelihood = data[
        "log_likelihood"
    ].to(DTYPE)

    true_indices = data[
        "true_indices"
    ].reshape(-1).long()

    n, k = likelihood.shape

    mask = data[
        "evaluation_mask"
    ].bool().reshape(n, -1)

    priors = build_priors(
        data["neural_log_prior"].to(DTYPE),
        data["structural_log_prior"].to(DTYPE),
    )

    assert catalog.shape[0] == k
    assert priors.shape == (3, k)
    assert true_indices.shape[0] == n
    assert mask.shape == (n, catalog.shape[1])

    assert torch.all(
        (catalog == 0) | (catalog == 1)
    )

    assert torch.all(true_indices >= 0)
    assert torch.all(true_indices < k)
    assert torch.all(mask.sum(dim=-1) > 0)

    return {
        "catalog": catalog,
        "likelihood": likelihood,
        "true_indices": true_indices,
        "mask": mask,
        "priors": priors,
    }


# ============================================================
# PER-EPISODE EVALUATION
# ============================================================

def evaluate(
    log_posterior,
    catalog,
    true_indices,
    mask,
):

    posterior = log_posterior.exp()

    n = posterior.shape[0]

    rows = torch.arange(n)

    truth = catalog[true_indices]

    predicted_occupancy = posterior @ catalog

    squared_error = (
        predicted_occupancy - truth
    ).square()

    mask_float = mask.to(DTYPE)

    occupancy_brier = (
        squared_error * mask_float
    ).sum(dim=-1) / mask_float.sum(dim=-1)

    positive_mask = mask & (truth == 1)
    negative_mask = mask & (truth == 0)

    positive_count = positive_mask.sum(dim=-1)
    negative_count = negative_mask.sum(dim=-1)

    positive_error = (
        squared_error * positive_mask
    ).sum(dim=-1) / positive_count.clamp_min(1)

    negative_error = (
        squared_error * negative_mask
    ).sum(dim=-1) / negative_count.clamp_min(1)

    class_count = (
        (positive_count > 0).to(DTYPE)
        + (negative_count > 0).to(DTYPE)
    )

    balanced_brier = (
        positive_error
        + negative_error
    ) / class_count.clamp_min(1)

    exact_accuracy = (
        posterior.argmax(dim=-1)
        == true_indices
    ).to(DTYPE)

    return {
        "true_world_probability": (
            posterior[rows, true_indices]
        ),

        "exact_world_accuracy": exact_accuracy,

        "joint_nll": (
            -log_posterior[rows, true_indices]
        ),

        "occupancy_brier": occupancy_brier,

        "balanced_brier": balanced_brier,
    }


# ============================================================
# BOOTSTRAP CONFIDENCE INTERVALS
# ============================================================

def bootstrap_interval(values):

    values = (
        values.detach()
        .cpu()
        .numpy()
        .astype(np.float64)
    )

    if not np.isfinite(values).all():
        raise ValueError(
            "Non-finite values in bootstrap input."
        )

    rng = np.random.default_rng(
        BOOTSTRAP_SEED
    )

    n = len(values)

    indices = rng.integers(
        0,
        n,
        size=(BOOTSTRAP_SAMPLES, n),
    )

    bootstrap_means = (
        values[indices].mean(axis=1)
    )

    lower, upper = np.quantile(
        bootstrap_means,
        [0.025, 0.975],
    )

    return {
        "mean": float(values.mean()),
        "lower": float(lower),
        "upper": float(upper),
    }


def summarize_metrics(metrics):

    return {
        name: bootstrap_interval(values)
        for name, values in metrics.items()
    }


# ============================================================
# COMPETING INFERENCE METHODS
# ============================================================

def compare_methods(data):

    priors = data["priors"]
    likelihood = data["likelihood"]

    adaptive = adaptive_posterior(
        priors,
        likelihood,
    )

    expert_posteriors = adaptive[
        "expert_posteriors"
    ]

    methods = {
        "Neural": expert_posteriors[:, 0],
        "Structural": expert_posteriors[:, 1],
        "Uniform": expert_posteriors[:, 2],

        "Neural + Structural 50/50":
            static_mixture_posterior(
                priors,
                likelihood,
                [0.5, 0.5, 0.0],
            ),

        "Neural + Uniform 50/50":
            static_mixture_posterior(
                priors,
                likelihood,
                [0.5, 0.0, 0.5],
            ),

        "Structural + Uniform 50/50":
            static_mixture_posterior(
                priors,
                likelihood,
                [0.0, 0.5, 0.5],
            ),

        "Fixed posterior pool":
            fixed_posterior_pool(
                expert_posteriors,
                MODEL_WEIGHTS,
            ),

        "Adaptive":
            adaptive["world_posterior"],
    }

    # This is an equivalence control,
    # not an independent competing architecture.

    static_equal = static_mixture_posterior(
        priors,
        likelihood,
        MODEL_WEIGHTS,
    )

    assert torch.allclose(
        methods["Adaptive"],
        static_equal,
        atol=1e-9,
        rtol=1e-9,
    )

    raw_metrics = {}

    for name, posterior in methods.items():

        raw_metrics[name] = evaluate(
            posterior,
            data["catalog"],
            data["true_indices"],
            data["mask"],
        )

    return (
        raw_metrics,
        adaptive["responsibilities"],
    )


# ============================================================
# PAIRED COMPARISONS
# ============================================================

def paired_comparisons(raw_metrics):

    adaptive = raw_metrics["Adaptive"]

    comparisons = {}

    higher_is_better = {
        "true_world_probability",
        "exact_world_accuracy",
    }

    for name, baseline in raw_metrics.items():

        if name == "Adaptive":
            continue

        comparisons[name] = {}

        for metric_name in adaptive:

            if metric_name in higher_is_better:

                difference = (
                    adaptive[metric_name]
                    - baseline[metric_name]
                )

            else:

                difference = (
                    baseline[metric_name]
                    - adaptive[metric_name]
                )

            comparisons[name][metric_name] = (
                bootstrap_interval(difference)
            )

    return comparisons


# ============================================================
# PRINT RESULTS
# ============================================================

def print_final_results(
    family,
    result,
):

    print("\n" + "=" * 90)
    print(f"FINAL RESULTS: {family}")
    print("=" * 90)

    print(
        f"{'Method':<32}"
        f"{'True Prob':>12}"
        f"{'Accuracy':>12}"
        f"{'NLL':>10}"
        f"{'Brier':>10}"
        f"{'Balanced':>12}"
    )

    for name, metrics in result[
        "metrics"
    ].items():

        probability = metrics[
            "true_world_probability"
        ]["mean"] * 100

        accuracy = metrics[
            "exact_world_accuracy"
        ]["mean"] * 100

        nll = metrics[
            "joint_nll"
        ]["mean"]

        brier = metrics[
            "occupancy_brier"
        ]["mean"]

        balanced = metrics[
            "balanced_brier"
        ]["mean"]

        print(
            f"{name:<32}"
            f"{probability:>11.2f}%"
            f"{accuracy:>11.2f}%"
            f"{nll:>10.4f}"
            f"{brier:>10.4f}"
            f"{balanced:>12.4f}"
        )

    print("\nFINAL EXPERT RESPONSIBILITIES")

    for name, stats in result[
        "responsibilities"
    ].items():

        print(
            f"{name}: "
            f"{stats['mean'] * 100:.2f}% "
            f"[{stats['lower'] * 100:.2f}%, "
            f"{stats['upper'] * 100:.2f}%]"
        )

    print("\nPAIRED ADAPTIVE BENEFITS")

    print("Positive = Adaptive performs better.")

    for name, metrics in result[
        "comparisons"
    ].items():

        print(f"\nAdaptive vs {name}")

        for metric in [
            "joint_nll",
            "occupancy_brier",
            "balanced_brier",
        ]:

            stats = metrics[metric]

            print(
                f"{metric}: "
                f"{stats['mean']:+.6f} "
                f"[{stats['lower']:+.6f}, "
                f"{stats['upper']:+.6f}]"
            )


# ============================================================
# VISUALIZATION
# ============================================================

def plot_responsibilities(results):

    fig, axes = plt.subplots(
        1, 3,
        figsize=(17, 5),
        sharey=True,
    )

    for ax, family in zip(
        axes,
        FAMILIES,
    ):

        for expert in EXPERTS:

            stats = [
                results[family][str(step)][
                    "responsibilities"
                ][expert]
                for step in STEPS
            ]

            means = [s["mean"] for s in stats]
            lower = [s["lower"] for s in stats]
            upper = [s["upper"] for s in stats]

            line, = ax.plot(
                STEPS,
                means,
                marker="o",
                label=expert,
            )

            ax.fill_between(
                STEPS,
                lower,
                upper,
                color=line.get_color(),
                alpha=0.12,
            )

        ax.axhline(
            1 / 3,
            color="gray",
            linestyle="--",
            alpha=0.5,
        )

        ax.set_title(family)
        ax.set_xlabel("Observation step")
        ax.set_ylabel("Expert responsibility")
        ax.set_ylim(0, 1)
        ax.grid(alpha=0.2)
        ax.legend()

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Adaptive Prior Responsibilities"
    )

    fig.tight_layout()

    fig.savefig(
        RESULTS_DIR / "adaptive_responsibilities.png",
        dpi=180,
        bbox_inches="tight",
    )


def plot_performance(results):

    metrics = [
        (
            "true_world_probability",
            "True-world probability",
        ),
        (
            "joint_nll",
            "Joint NLL",
        ),
        (
            "occupancy_brier",
            "Occupancy Brier",
        ),
        (
            "balanced_brier",
            "Balanced Brier",
        ),
    ]

    methods = [
        "Neural",
        "Structural",
        "Uniform",
        "Neural + Structural 50/50",
        "Neural + Uniform 50/50",
        "Fixed posterior pool",
        "Adaptive",
    ]

    fig, axes = plt.subplots(
        4, 3,
        figsize=(19, 17),
    )

    for row, (metric, label) in enumerate(
        metrics
    ):

        for col, family in enumerate(
            FAMILIES
        ):

            ax = axes[row, col]

            for method in methods:

                values = [
                    results[family][str(step)][
                        "metrics"
                    ][method][metric]["mean"]
                    for step in STEPS
                ]

                ax.plot(
                    STEPS,
                    values,
                    marker="o",
                    label=method,
                    linewidth=(
                        2.8
                        if method == "Adaptive"
                        else 1.4
                    ),
                )

            ax.set_title(
                f"{family} | {label}"
            )

            ax.set_xlabel("Observation step")
            ax.set_ylabel(label)
            ax.grid(alpha=0.2)

            if metric == "joint_nll":
                ax.set_yscale(
                    "symlog",
                    linthresh=1.0,
                )

    handles, labels = axes[0, 0].get_legend_handles_labels()

    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.97),
        ncol=4,
    )

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Adaptive Prior Arbitration",
        fontsize=18,
    )

    fig.tight_layout(
        rect=[0, 0, 1, 0.93]
    )

    fig.savefig(
        RESULTS_DIR / "adaptive_performance.png",
        dpi=180,
        bbox_inches="tight",
    )


def plot_final_responsibilities(results):

    final_step = str(STEPS[-1])

    x = np.arange(len(FAMILIES))

    width = 0.24

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    for i, expert in enumerate(EXPERTS):

        values = [
            results[family][final_step][
                "responsibilities"
            ][expert]["mean"]
            for family in FAMILIES
        ]

        ax.bar(
            x + (i - 1) * width,
            values,
            width=width,
            label=expert,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(FAMILIES)
    ax.set_ylim(0, 1)

    ax.set_ylabel("Posterior expert responsibility")

    ax.set_title(
        "Which Prior Does the Model Trust?"
    )

    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    fig.tight_layout()

    fig.savefig(
        RESULTS_DIR / "final_prior_selection.png",
        dpi=180,
        bbox_inches="tight",
    )


# ============================================================
# MAIN EXPERIMENT
# ============================================================

def main():

    run_tests()

    print("\nSTAGE 5.6D.4")
    print("ADAPTIVE PRIOR ARBITRATION")
    print("-" * 55)

    print(f"Experts: {EXPERTS}")
    print(f"Observation steps: {STEPS}")
    print(f"Initial expert weights: {MODEL_WEIGHTS}")
    print(f"Bootstrap samples: {BOOTSTRAP_SAMPLES}")

    results = {}
    raw_results = {}

    reference_catalog = None
    reference_priors = None

    for family in FAMILIES:

        print(f"\nENVIRONMENT: {family}")
        print("=" * 55)

        results[family] = {}
        raw_results[family] = {}

        reference_indices = None

        for step in STEPS:

            data = load_step(
                family,
                step,
            )

            if reference_catalog is None:

                reference_catalog = data[
                    "catalog"
                ].clone()

                reference_priors = data[
                    "priors"
                ].clone()

            else:

                assert torch.equal(
                    reference_catalog,
                    data["catalog"],
                )

                assert torch.allclose(
                    reference_priors,
                    data["priors"],
                    atol=1e-10,
                    rtol=1e-10,
                )

            if reference_indices is None:

                reference_indices = data[
                    "true_indices"
                ].clone()

            else:

                assert torch.equal(
                    reference_indices,
                    data["true_indices"],
                )

            raw_metrics, responsibilities = (
                compare_methods(data)
            )

            if step == 0:

                expected = MODEL_WEIGHTS.expand(
                    responsibilities.shape[0],
                    -1,
                )

                assert torch.allclose(
                    responsibilities,
                    expected,
                    atol=1e-8,
                )

            metrics = {
                name: summarize_metrics(values)
                for name, values in raw_metrics.items()
            }

            expert_stats = {
                expert: bootstrap_interval(
                    responsibilities[:, i]
                )
                for i, expert in enumerate(EXPERTS)
            }

            results[family][str(step)] = {
                "metrics": metrics,

                "responsibilities": expert_stats,

                "comparisons": paired_comparisons(
                    raw_metrics
                ),

                "episodes": int(
                    responsibilities.shape[0]
                ),
            }

            raw_results[family][str(step)] = {
                "metrics": raw_metrics,

                "responsibilities": responsibilities,
            }

            print(
                f"Completed step {step} | "
                f"Episodes: "
                f"{responsibilities.shape[0]}"
            )

        print_final_results(
            family,
            results[family][str(STEPS[-1])],
        )

    output = {
        "stage": "5.6D.4",

        "catalog_size": int(
            reference_catalog.shape[0]
        ),

        "initial_expert_weights": (
            MODEL_WEIGHTS.tolist()
        ),

        "bootstrap_samples": BOOTSTRAP_SAMPLES,

        "observation_steps": STEPS,

        "results": results,
    }

    with open(
        RESULTS_DIR / "adaptive_prior_results.json",
        "w",
    ) as file:

        json.dump(
            output,
            file,
            indent=2,
        )

    torch.save(
        raw_results,
        RESULTS_DIR / "adaptive_prior_raw.pt",
    )

    plot_responsibilities(results)
    plot_performance(results)
    plot_final_responsibilities(results)

    print("\n" + "=" * 55)
    print("STAGE 5.6D.4 COMPLETED")
    print("=" * 55)
    print(f"Results saved to: {RESULTS_DIR}")

    plt.show()


if __name__ == "__main__":

    main()
