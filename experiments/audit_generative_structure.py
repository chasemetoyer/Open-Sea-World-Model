import json
import math
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import torch
import matplotlib.pyplot as plt
from torch.utils.data import DataLoader

from audit_imagination import (
    PROJECT_ROOT,
    load_model,
    generate_logits,
    calculate_world_distribution
)

from randomized_environment import (
    create_position_hypotheses
)
from train_generative import create_dataset
from bayesian_predictor import bayesian_predict_world


SAMPLE_BUDGETS = [256, 1024, 4096]
NUM_EXAMPLES = 512
CHUNK_SIZE = 256
BATCH_SIZE = 16
DATASET_SEED = 9850
LATENT_SEED = 9851

@torch.no_grad()
def estimate_distributions(
    model,
    observations,
    templates,
    noise
):

    cumulative_log_sum = None

    estimates = {}

    max_samples = noise.shape[1]

    for start in range(
        0, max_samples, CHUNK_SIZE
    ):

        end = min(
            start + CHUNK_SIZE,
            max_samples
        )

        chunk_noise = noise[:, start:end]

        logits = generate_logits(
            model,
            observations,
            chunk_noise
        )

        _, _, log_mixture = (
            calculate_world_distribution(
                logits,
                templates
            )
        )

        # Convert chunk average into chunk sum
        chunk_log_sum = (
            log_mixture
            + math.log(end - start)
        )

        if cumulative_log_sum is None:

            cumulative_log_sum = chunk_log_sum

        else:

            cumulative_log_sum = torch.logaddexp(
                cumulative_log_sum,
                chunk_log_sum
            )

        if end in SAMPLE_BUDGETS:

            estimates[end] = (
                cumulative_log_sum
                - math.log(end)
            ).clone()

    return estimates

def calculate_structure_metrics(
    log_probabilities,
    labels,
    bayesian_posterior
):

    bayesian_posterior = (
        bayesian_posterior.double()
    )

    # Log probability of generating any valid world
    log_valid_mass = torch.logsumexp(
        log_probabilities,
        dim=1
    )

    valid_mass = log_valid_mass.exp()

    assert (valid_mass <= 1.0 + 1e-8).all()

    # Normalize only for diagnostic purposes
    conditional_log = (
        log_probabilities
        - log_valid_mass.unsqueeze(1)
    )

    conditional_probs = (
        conditional_log.exp()
    )

    torch.testing.assert_close(
        conditional_probs.sum(dim=1),
        torch.ones_like(valid_mass)
    )

    # Original complete-world loss
    joint_nll = -log_probabilities.gather(
        1, labels.unsqueeze(1)
    ).squeeze(1)

    # Loss caused by assigning mass to invalid worlds
    structural_penalty = -log_valid_mass

    # Loss remaining after removing invalid-world mass
    conditional_nll = -conditional_log.gather(
        1, labels.unsqueeze(1)
    ).squeeze(1)

    # Verify the exact decomposition
    torch.testing.assert_close(
        joint_nll,
        structural_penalty + conditional_nll
    )

    # Distance from Bayesian among valid worlds only
    conditional_tv = 0.5 * (
        conditional_probs
        - bayesian_posterior
    ).abs().sum(dim=1)

    # Exact Bayesian reference loss
    bayesian_nll = -bayesian_posterior.gather(
        1, labels.unsqueeze(1)
    ).squeeze(1).clamp_min(1e-30).log()

    return {
        "valid_mass": valid_mass,

        "joint_nll": joint_nll,

        "structural_penalty": structural_penalty,

        "conditional_nll": conditional_nll,

        "conditional_tv": conditional_tv,

        "bayesian_nll": bayesian_nll
    }
@torch.no_grad()
def run_audit(model, templates):

    dataset = create_dataset(
        templates,
        num_samples=NUM_EXAMPLES,
        seed=DATASET_SEED
    )

    loader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=False
    )

    generator = torch.Generator().manual_seed(
        LATENT_SEED
    )

    records = []

    for batch_index, (observations, worlds) in enumerate(
        loader
    ):

        batch_size = len(worlds)

        noise = torch.randn(
            batch_size,
            max(SAMPLE_BUDGETS),
            model.latent_dim,
            generator=generator
        )

        # Identify the true world indices
        matches = (
            worlds.flatten(1)[:, None, :]
            == templates.flatten(1)[None, :, :]
        ).all(dim=2)

        assert (matches.sum(dim=1) == 1).all()

        labels = matches.long().argmax(dim=1)

        # Exact evidence-conditioned posterior
        _, posterior = bayesian_predict_world(
            observations,
            templates
        )

        counts = observations[:, 0].sum(
            dim=(1, 2)
        )

        conditions = {
            "with": observations,
            "without": torch.zeros_like(observations)
        }

        for condition, inputs in conditions.items():

            estimates = estimate_distributions(
                model,
                inputs,
                templates,
                noise
            )

            for budget, log_probs in estimates.items():

                metrics = calculate_structure_metrics(
                    log_probs,
                    labels,
                    posterior
                )

                for i in range(batch_size):

                    record = {
                        "episode": (
                            batch_index * BATCH_SIZE + i
                        ),
                        "condition": condition,
                        "budget": budget,
                        "observations": int(
                            counts[i].item()
                        )
                    }

                    for name, values in metrics.items():

                        record[name] = (
                            values[i].item()
                        )

                    records.append(record)

        print(
            f"Completed batch "
            f"{batch_index + 1}/{len(loader)}"
        )

    return records
def summarize_records(records):

    groups = {
        "All": lambda n: True,

        "0": lambda n: n == 0,

        "1-3": lambda n: 1 <= n <= 3,

        "4-7": lambda n: 4 <= n <= 7,

        "8-12": lambda n: 8 <= n <= 12
    }

    metric_names = [
        "valid_mass",
        "joint_nll",
        "structural_penalty",
        "conditional_nll",
        "conditional_tv",
        "bayesian_nll"
    ]

    summary = {}

    for group_name, selector in groups.items():

        summary[group_name] = {}

        for budget in SAMPLE_BUDGETS:

            budget_summary = {}

            for condition in ["with", "without"]:

                selected = [
                    record
                    for record in records
                    if record["budget"] == budget
                    and record["condition"] == condition
                    and selector(record["observations"])
                ]

                assert len(selected) > 0

                metrics = {
                    name: sum(
                        record[name]
                        for record in selected
                    ) / len(selected)

                    for name in metric_names
                }

                metrics["samples"] = len(selected)

                budget_summary[condition] = metrics

            conditioned = budget_summary["with"]

            unconditioned = budget_summary["without"]

            budget_summary["joint_evidence_benefit"] = (
                unconditioned["joint_nll"]
                - conditioned["joint_nll"]
            )

            budget_summary["structural_evidence_benefit"] = (
                unconditioned["structural_penalty"]
                - conditioned["structural_penalty"]
            )

            budget_summary["conditional_evidence_benefit"] = (
                unconditioned["conditional_nll"]
                - conditioned["conditional_nll"]
            )

            summary[group_name][budget] = (
                budget_summary
            )

            print(f"\nOBSERVATIONS: {group_name}")
            print(f"LATENT SAMPLES: {budget}")
            print("-" * 40)

            for condition in ["with", "without"]:

                print(f"\n{condition.upper()} EVIDENCE")

                for name, value in (
                    budget_summary[condition].items()
                ):

                    print(f"{name}: {value:.6f}")

            for name in [
                "joint_evidence_benefit",
                "structural_evidence_benefit",
                "conditional_evidence_benefit"
            ]:

                print(
                    f"{name}: "
                    f"{budget_summary[name]:+.6f}"
                )

    return summary

def visualize_results(summary, output_dir):

    fig, axes = plt.subplots(
        2, 2,
        figsize=(14, 10),
        constrained_layout=True
    )

    budgets = SAMPLE_BUDGETS

    groups = ["0", "1-3", "4-7", "8-12"]

    # Panel 1: Sampling convergence
    for condition in ["with", "without"]:

        axes[0, 0].plot(
            budgets,
            [
                summary["All"][k][condition]["joint_nll"]
                for k in budgets
            ],
            marker="o",
            label=f"{condition.title()} evidence"
        )

    axes[0, 0].set_xscale("log", base=2)

    axes[0, 0].set_xticks(
        budgets,
        labels=[str(k) for k in budgets]
    )

    axes[0, 0].set_title("Monte Carlo NLL Convergence")

    axes[0, 0].set_xlabel("Latent samples")

    axes[0, 0].set_ylabel("Joint NLL")

    axes[0, 0].legend()

    # Panel 2: Structural validity convergence
    for condition in ["with", "without"]:

        axes[0, 1].plot(
            budgets,
            [
                summary["All"][k][condition]["valid_mass"]
                for k in budgets
            ],
            marker="o",
            label=f"{condition.title()} evidence"
        )

    axes[0, 1].set_xscale("log", base=2)

    axes[0, 1].set_xticks(
        budgets,
        labels=[str(k) for k in budgets]
    )

    axes[0, 1].set_ylim(0, 1.05)

    axes[0, 1].set_title("Valid World Probability")

    axes[0, 1].set_xlabel("Latent samples")

    axes[0, 1].legend()

    # Panel 3: NLL decomposition
    budget = max(budgets)

    structural = [
        summary[g][budget]["with"]["structural_penalty"]
        for g in groups
    ]

    conditional = [
        summary[g][budget]["with"]["conditional_nll"]
        for g in groups
    ]

    bayesian = [
        summary[g][budget]["with"]["bayesian_nll"]
        for g in groups
    ]

    axes[1, 0].bar(
        groups,
        structural,
        label="Structural penalty"
    )

    axes[1, 0].bar(
        groups,
        conditional,
        bottom=structural,
        label="Conditional inference loss"
    )

    axes[1, 0].plot(
        groups,
        bayesian,
        marker="o",
        color="black",
        linestyle="--",
        label="Exact Bayesian NLL"
    )

    axes[1, 0].set_title("Complete World Error Decomposition")

    axes[1, 0].set_xlabel("Observed cells")

    axes[1, 0].set_ylabel("NLL")

    axes[1, 0].legend()

    # Panel 4: Evidence benefit decomposition
    for metric, label in [
        ("joint_evidence_benefit", "Total"),
        ("structural_evidence_benefit", "Structural"),
        ("conditional_evidence_benefit", "Conditional")
    ]:

        axes[1, 1].plot(
            groups,
            [
                summary[g][budget][metric]
                for g in groups
            ],
            marker="o",
            label=label
        )

    axes[1, 1].axhline(
        0,
        linestyle="--",
        color="gray"
    )

    axes[1, 1].set_title("Where Does Evidence Help?")

    axes[1, 1].set_xlabel("Observed cells")

    axes[1, 1].set_ylabel("Evidence benefit")

    axes[1, 1].legend()

    for ax in axes.flatten():

        ax.grid(alpha=0.3)

    fig.suptitle(
        "Open-Sea-World-Model: Structural Imagination Audit"
    )

    fig.savefig(
        output_dir / "structure_audit.png",
        dpi=200,
        bbox_inches="tight"
    )

    plt.show()

def main():

    model = load_model()

    hypotheses = create_position_hypotheses()

    templates = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    print("\nGENERATIVE STRUCTURE AUDIT")
    print("---------------------------")

    print("Evaluation examples:", NUM_EXAMPLES)

    print("Sample budgets:", SAMPLE_BUDGETS)

    print("Latent dimensions:", model.latent_dim)

    print("Valid worlds:", len(templates))

    records = run_audit(
        model,
        templates
    )

    summary = summarize_records(records)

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
        output_dir / "structure_audit.json",
        "w"
    ) as file:

        json.dump(
            {
                "config": {
                    "evaluation_examples": NUM_EXAMPLES,
                    "sample_budgets": SAMPLE_BUDGETS,
                    "chunk_size": CHUNK_SIZE,
                    "batch_size": BATCH_SIZE,
                    "dataset_seed": DATASET_SEED,
                    "latent_seed": LATENT_SEED
                },

                "summary": summary,

                "records": records
            },
            file,
            indent=4
        )

    print("\nResults saved to:", output_dir)

    visualize_results(
        summary,
        output_dir
    )


if __name__ == "__main__":
    main()