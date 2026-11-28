import json
import math
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import torch
import torch.nn.functional as F
import matplotlib.pyplot as plt

from torch.utils.data import DataLoader
from generative_world_model import GenerativeWorldModel
from randomized_environment import (
    WORLD_SIZE,
    create_position_hypotheses
)

from train_generative import create_dataset
from bayesian_predictor import bayesian_predict_world


PROJECT_ROOT = Path(__file__).resolve().parent.parent

def load_model():
    '''
    Load the Generative World Model checkpoint.
    '''
    checkpoint = torch.load(
        PROJECT_ROOT
        / "checkpoints"
        / "generative_world_model.pt",
        map_location="cpu",
        weights_only=True
    )

    model = GenerativeWorldModel(latent_dim=checkpoint["latent_dim"])
    model.load_state_dict(checkpoint["model_state_dict"])

    model.eval()
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    print("Loaded checkpoint from epoch:", checkpoint["best_epoch"])
    return model

def generate_logits(model, observations, noise):
    '''
    Generate logits for a given set of observations and noise.
    '''
    context = model.context_encoder(observations)
    mean, log_variance = model.encode_prior(context)

    std = torch.exp(0.5 * log_variance)
    latent = (mean.unsqueeze(1) + std.unsqueeze(1) * noise)
    context = context.unsqueeze(1).expand(-1, noise.shape[1], -1)
    return model.decode(context, latent)

def calculate_world_distribution(logits, templates):
    '''
    Calculate the world distribution from the logits.
    '''

    # Shape: (batch, samples, 81)
    logits = logits.flatten(2).double()

    # Shape: (50, 81)
    templates = templates.flatten(1).double()

    # Log probability that a cell is occupied
    log_one = F.logsigmoid(logits)

    # Log probability that a cell is empty
    log_zero = F.logsigmoid(-logits)

    # Probability of every valid world
    # under every sampled latent hypothesis
    log_world_probabilities = (
        log_one @ templates.T
        + log_zero @ (1.0 - templates).T
    )

    num_samples = logits.shape[1]

    # Average probabilities across latent samples
    log_mixture = (
        torch.logsumexp(
            log_world_probabilities,
            dim=1
        )
        - math.log(num_samples)
    )

    world_probabilities = log_mixture.exp()
    valid_mass = world_probabilities.sum(dim=1)
    assert (valid_mass <= 1.0 + 1e-8).all()
    valid_mass = valid_mass.clamp(0, 1)
    invalid_mass = 1.0 - valid_mass

    return (
        world_probabilities,
        invalid_mass,
        log_mixture
    )

def calculate_metrics(
    logits,
    observations,
    worlds,
    templates,
    bayesian_posterior
):
    '''
    Calculate the metrics for the Generative World Model.
    '''
    probabilities, invalid_mass, log_mixture = (
        calculate_world_distribution(
            logits, templates
        )
    )

    valid_mass = 1.0 - invalid_mass

    # Compare complete probability distributions
    tv = 0.5 * (
        (
            probabilities
            - bayesian_posterior
        ).abs().sum(dim=1)
        + invalid_mass
    )

    # Identify the actual world
    matches = (
        worlds.flatten(1)[:, None, :]
        == templates.flatten(1)[None, :, :]
    ).all(dim=2)

    assert (matches.sum(dim=1) == 1).all()

    labels = matches.long().argmax(dim=1)

    # Joint negative log-likelihood
    joint_nll = -log_mixture.gather(
        1, labels.unsqueeze(1)
    ).squeeze(1)

    # Marginal occupancy prediction
    generated_mean = logits.sigmoid().mean(dim=1)

    unknown = 1.0 - observations[:, 0]

    bce = F.binary_cross_entropy(
        generated_mean.clamp(1e-7, 1 - 1e-7),
        worlds,
        reduction="none"
    )

    occupancy_bce = ((bce * unknown).flatten(1).sum(dim=1) / unknown.flatten(1).sum(dim=1))

    return {
        "valid_mass": valid_mass,
        "invalid_mass": invalid_mass,
        "tv": tv,
        "joint_nll": joint_nll,
        "occupancy_bce": occupancy_bce
    }

def test_distribution(templates):
    '''
    Test the world distribution.
    '''
    # Construct an almost deterministic valid world
    logits = torch.where(
        templates[0] == 1,
        30.0,
        -30.0
    ).unsqueeze(0).unsqueeze(0)

    probabilities, invalid, _ = (
        calculate_world_distribution(
            logits, templates
        )
    )

    assert probabilities[0, 0] > 0.9999
    assert invalid[0] < 0.0001
    torch.testing.assert_close(probabilities.sum(dim=1) + invalid, torch.ones_like(invalid))


    # Every cell has 50% occupancy probability
    uniform_logits = torch.zeros_like(logits)

    probabilities, invalid, _ = (
        calculate_world_distribution(
            uniform_logits,
            templates
        )
    )

    expected = (len(templates) * 0.5 ** (WORLD_SIZE ** 2))
    torch.testing.assert_close(
        probabilities.sum(),
        torch.tensor(expected, dtype=torch.float64),
        atol=0,
        rtol=1e-8
    )

    print("World distribution tests passed.")

@torch.no_grad()
def run_audit(model, templates):
    '''
    Run the audit on the Generative World Model.
    '''
    dataset = create_dataset(
        templates,
        num_samples=2000,
        seed=9750
    )

    loader = DataLoader(
        dataset,
        batch_size=32,
        shuffle=False
    )

    generator = torch.Generator().manual_seed(
        9751
    )

    records = []

    for observations, worlds in loader:

        noise = torch.randn(
            len(worlds),
            256,
            model.latent_dim,
            generator=generator
        )

        # Generate with actual evidence
        with_evidence = generate_logits(
            model,
            observations,
            noise
        )

        # Generate without any evidence
        empty = torch.zeros_like(
            observations
        )

        without_evidence = generate_logits(
            model,
            empty,
            noise
        )

        # Exact Bayesian reference
        _, posterior = bayesian_predict_world(
            observations,
            templates
        )

        # Both neural predictions are evaluated
        # against the same evidence-conditioned reference
        conditioned = calculate_metrics(
            with_evidence,
            observations,
            worlds,
            templates,
            posterior
        )

        unconditioned = calculate_metrics(
            without_evidence,
            observations,
            worlds,
            templates,
            posterior
        )

        counts = observations[:, 0].sum(
            dim=(1, 2)
        )

        # Bayesian occupancy benchmark
        bayesian_map, _ = bayesian_predict_world(
            observations,
            templates
        )

        unknown = 1.0 - observations[:, 0]

        bayesian_bce = F.binary_cross_entropy(
            bayesian_map.clamp(1e-7, 1 - 1e-7),
            worlds,
            reduction="none"
        )

        bayesian_bce = (
            (bayesian_bce * unknown).flatten(1).sum(1)
            / unknown.flatten(1).sum(1)
        )

        # Zero-observation negative control
        zero = counts == 0

        if zero.any():

            torch.testing.assert_close(
                with_evidence[zero],
                without_evidence[zero]
            )

        for i in range(len(worlds)):

            record = {
                "observations": int(counts[i].item()),
                "bayesian_bce": bayesian_bce[i].item()
            }

            for name in conditioned:

                record[f"with_{name}"] = (
                    conditioned[name][i].item()
                )

                record[f"without_{name}"] = (
                    unconditioned[name][i].item()
                )

            records.append(record)

    return records

def summarize_records(records):
    '''
    Summarize the records.
    '''
    groups = {
        "All": records,

        "0": [
            r for r in records
            if r["observations"] == 0
        ],

        "1-3": [
            r for r in records
            if 1 <= r["observations"] <= 3
        ],

        "4-7": [
            r for r in records
            if 4 <= r["observations"] <= 7
        ],

        "8-12": [
            r for r in records
            if 8 <= r["observations"] <= 12
        ]
    }

    summary = {}

    for name, group in groups.items():

        if not group:
            continue

        metrics = {}

        for key in group[0]:

            if key == "observations":
                continue

            metrics[key] = (
                sum(r[key] for r in group)
                / len(group)
            )

        metrics["samples"] = len(group)

        metrics["evidence_benefit"] = (
            metrics["without_occupancy_bce"]
            - metrics["with_occupancy_bce"]
        )

        metrics["joint_evidence_benefit"] = (
            metrics["without_joint_nll"]
            - metrics["with_joint_nll"]
        )

        summary[name] = metrics

        print(f"\nOBSERVATIONS: {name}")
        print("-" * 35)

        for key, value in metrics.items():

            print(f"{key}: {value:.6f}")

    return summary

def visualize_results(summary, output_dir):

    groups = ["0", "1-3", "4-7", "8-12"]

    fig, axes = plt.subplots(
        2, 2,
        figsize=(13, 9),
        constrained_layout=True
    )

    def plot_metric(ax, metric, title):

        ax.plot(
            groups,
            [
                summary[g][f"with_{metric}"]
                for g in groups
            ],
            marker="o",
            label="With evidence"
        )

        ax.plot(
            groups,
            [
                summary[g][f"without_{metric}"]
                for g in groups
            ],
            marker="o",
            linestyle="--",
            label="Without evidence"
        )

        ax.set_title(title)
        ax.set_xlabel("Observed cells")
        ax.legend()
        ax.grid(alpha=0.3)

    plot_metric(
        axes[0, 0],
        "valid_mass",
        "Valid World Probability Mass"
    )

    axes[0, 0].set_ylim(0, 1.05)

    plot_metric(
        axes[0, 1],
        "tv",
        "Distance from Exact Bayesian"
    )

    axes[0, 1].set_ylim(0, 1.05)

    plot_metric(
        axes[1, 0],
        "occupancy_bce",
        "Occupancy Prediction Loss"
    )

    axes[1, 0].plot(
        groups,
        [summary[g]["bayesian_bce"] for g in groups],
        marker="o",
        label="Exact Bayesian"
    )

    axes[1, 0].legend()

    plot_metric(
        axes[1, 1],
        "joint_nll",
        "Complete World Prediction Loss"
    )

    fig.suptitle(
        "Open-Sea-World-Model: Imagination Audit"
    )

    fig.savefig(
        output_dir / "imagination_audit.png",
        dpi=200,
        bbox_inches="tight"
    )

    plt.show()

def main():

    torch.manual_seed(42)

    model = load_model()

    hypotheses = create_position_hypotheses()

    templates = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    test_distribution(templates)

    print("\nGENERATIVE IMAGINATION AUDIT")
    print("----------------------------")

    print("Evaluation environments: 2000")
    print("Latent samples per environment: 256")
    print("Valid world templates:", len(templates))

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
        output_dir / "imagination_audit.json",
        "w"
    ) as file:

        json.dump(
            {
                "config": {
                    "checkpoint": "generative_world_model.pt",
                    "dataset_seed": 9750,
                    "latent_seed": 9751,
                    "latent_samples": 256,
                    "evaluation_examples": 2000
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