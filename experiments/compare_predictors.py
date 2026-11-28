from pathlib import Path

import torch
import torch.nn.functional as F
import matplotlib.pyplot as plt

from torch.utils.data import DataLoader

from dataset import WorldModelDataset
from model import WorldModel
from train import predict_world

from bayesian_predictor import (
    create_world_tensor,
    bayesian_predict_world
)

def calculate_metrics(probabilities, targets):

    probabilities = probabilities.clamp(
        1e-7, 1 - 1e-7
    )

    loss = F.binary_cross_entropy(
        probabilities, targets
    ).item()

    predictions = (
        probabilities >= 0.5
    ).float()

    accuracy = (
        predictions == targets
    ).float().mean().item()

    brier = (
        (probabilities - targets) ** 2
    ).mean().item()

    return {
        "loss": loss,
        "accuracy": accuracy,
        "brier": brier
    }
def main():

    project_root = Path(
        __file__
    ).resolve().parent.parent

    checkpoint_path = (
        project_root
        / "checkpoints"
        / "world_model.pt"
    )

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True
    )

    model = WorldModel(
        latent_dim=checkpoint["latent_dim"]
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.eval()

    print(
        "Loaded checkpoint from epoch:",
        checkpoint["best_epoch"]
    )

    # Reuse the previous test samples
    dataset = WorldModelDataset(
        num_samples=2000,
        seed=44
    )

    loader = DataLoader(
        dataset,
        batch_size=64,
        shuffle=False
    )

    worlds = create_world_tensor()

    prior_map = worlds.mean(dim=0)

    results = {
        "Coordinate prior": [],
        "Neural without evidence": [],
        "Neural with evidence": [],
        "Exact Bayesian": []
    }

    all_targets = []
    all_counts = []

    with torch.no_grad():

        for batch in loader:

            observations = batch["observations"]
            actions = batch["action"]
            targets = batch["target"]

            # A: Coordinate-only prior
            prior_predictions = (
                actions[:, 0] * prior_map
            ).sum(dim=(1, 2))

            # B: Remove all sensory evidence
            empty_observations = torch.zeros_like(
                observations
            )

            no_evidence_predictions = (
                model.predict_probability(
                    empty_observations,
                    actions
                )
            )

            # C: Normal neural predictions
            neural_predictions = (
                model.predict_probability(
                    observations,
                    actions
                )
            )

            # D: Exact Bayesian predictions
            bayesian_map, posterior = (
                bayesian_predict_world(
                    observations,
                    worlds
                )
            )

            bayesian_predictions = (
                bayesian_map * actions[:, 0]
            ).sum(dim=(1, 2))

            # Record every prediction
            results["Coordinate prior"].append(
                prior_predictions
            )

            results["Neural without evidence"].append(
                no_evidence_predictions
            )

            results["Neural with evidence"].append(
                neural_predictions
            )

            results["Exact Bayesian"].append(
                bayesian_predictions
            )

            all_targets.append(targets)

            observation_counts = observations[
                :, 0
            ].sum(dim=(1, 2))

            all_counts.append(observation_counts)

    targets = torch.cat(all_targets)

    counts = torch.cat(all_counts)

    print("\nPREDICTOR COMPARISON")
    print("--------------------")

    for name in results:

        results[name] = torch.cat(
            results[name]
        )

        metrics = calculate_metrics(
            results[name], targets
        )

        print(f"\n{name}")
        print(f"Loss: {metrics['loss']:.4f}")
        print(f"Accuracy: {metrics['accuracy']:.2%}")
        print(f"Brier score: {metrics['brier']:.4f}")

    print("\nPERFORMANCE BY OBSERVATION COUNT")
    print("--------------------------------")

    for lower, upper in [(0, 3), (4, 7), (8, 12)]:

        selected = (
            (counts >= lower)
            & (counts <= upper)
        )

        print(f"\nObservations: {lower}-{upper}")
        print("Samples:", selected.sum().item())

        for name, predictions in results.items():

            metrics = calculate_metrics(
                predictions[selected],
                targets[selected]
            )

            print(
                f"{name}: "
                f"Loss = {metrics['loss']:.4f} | "
                f"Accuracy = {metrics['accuracy']:.2%}"
            )

    visualize_comparison(
        model,
        worlds,
        dataset[0]
    )

def visualize_comparison(model, worlds, sample):

    observations = sample["observations"]

    world = sample["ground_truth_world"]

    mask = observations[0].bool()

    prior_map = worlds.mean(dim=0)

    neural_map = predict_world(
        model, observations
    )

    no_evidence_map = predict_world(
        model,
        torch.zeros_like(observations)
    )

    with torch.no_grad():

        bayesian_map, posterior = (
            bayesian_predict_world(
                observations.unsqueeze(0),
                worlds
            )
        )

    bayesian_map = bayesian_map[0]

    # Compare only previously unseen cells
    prior_map = prior_map.masked_fill(
        mask, float("nan")
    )

    neural_map = neural_map.masked_fill(
        mask, float("nan")
    )

    no_evidence_map = no_evidence_map.masked_fill(
        mask, float("nan")
    )

    bayesian_map = bayesian_map.masked_fill(
        mask, float("nan")
    )

    difference = torch.abs(
        neural_map - bayesian_map
    )

    cmap = plt.get_cmap("Blues").copy()
    cmap.set_bad("lightgray")

    error_cmap = plt.get_cmap("Reds").copy()
    error_cmap.set_bad("lightgray")

    fig, axes = plt.subplots(
        2, 3,
        figsize=(15, 9),
        constrained_layout=True
    )

    panels = [
        (world, "Ground Truth", cmap),

        (prior_map, "Coordinate Prior", cmap),

        (
            bayesian_map,
            "Exact Bayesian Prediction",
            cmap
        ),

        (
            no_evidence_map,
            "Neural Without Evidence",
            cmap
        ),

        (
            neural_map,
            "Neural With Evidence",
            cmap
        ),

        (
            difference,
            "Neural vs. Bayesian Difference",
            error_cmap
        )
    ]

    for ax, (matrix, title, color_map) in zip(
        axes.flatten(), panels
    ):

        image = ax.imshow(
            matrix,
            cmap=color_map,
            vmin=0,
            vmax=1
        )

        ax.set_title(title)

        fig.colorbar(image, ax=ax)

    fig.suptitle(
        "Open-Sea-World-Model: Predictor Comparison"
    )

    plt.show()

if __name__ == "__main__":
    main()