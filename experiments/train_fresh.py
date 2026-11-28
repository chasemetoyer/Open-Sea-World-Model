import copy
from pathlib import Path

import torch
import torch.nn as nn
import matplotlib.pyplot as plt

from torch.utils.data import DataLoader

from dataset import WorldModelDataset
from model import WorldModel

from train import (
    run_epoch,
    create_prior_map,
    evaluate_prior_baseline
)

from compare_predictors import calculate_metrics

def create_epoch_loader(epoch, batch_size, generator):

    if epoch == 0:
        seed = 42
    else:
        seed = 1000 + epoch

    dataset = WorldModelDataset(
        num_samples=10000,
        max_observations=12,
        error_rate=0.05,
        seed=seed
    )

    loader = DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=True,
        generator=generator
    )

    return loader

def evaluate_evidence(model, loader, remove_evidence=False):

    model.eval()

    all_predictions = []
    all_targets = []

    with torch.no_grad():

        for batch in loader:

            observations = batch["observations"]
            actions = batch["action"]
            targets = batch["target"]

            if remove_evidence:

                observations = torch.zeros_like(
                    observations
                )

            probabilities = model.predict_probability(
                observations,
                actions
            )

            all_predictions.append(probabilities)
            all_targets.append(targets)

    predictions = torch.cat(all_predictions)
    targets = torch.cat(all_targets)

    return calculate_metrics(predictions, targets)

def main():

    torch.manual_seed(42)

    batch_size = 64
    num_epochs = 20
    learning_rate = 0.001

    generator = torch.Generator().manual_seed(42)

    # Keep validation data fixed
    validation_dataset = WorldModelDataset(
        num_samples=2000,
        seed=43
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size=batch_size,
        shuffle=False
    )

    model = WorldModel(latent_dim=64)

    criterion = nn.BCEWithLogitsLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=learning_rate
    )

    history = {
        "train_loss": [],
        "validation_loss": [],
        "train_accuracy": [],
        "validation_accuracy": []
    }

    best_validation_loss = float("inf")
    best_state = None
    best_epoch = None

    print("FRESH PROCEDURAL TRAINING")
    print("-------------------------")

    for epoch in range(num_epochs):

        # Generate a new dataset every epoch
        train_loader = create_epoch_loader(
            epoch,
            batch_size,
            generator
        )

        train_metrics = run_epoch(
            model,
            train_loader,
            criterion,
            optimizer
        )

        validation_metrics = run_epoch(
            model,
            validation_loader,
            criterion
        )

        history["train_loss"].append(
            train_metrics["loss"]
        )

        history["validation_loss"].append(
            validation_metrics["loss"]
        )

        history["train_accuracy"].append(
            train_metrics["accuracy"]
        )

        history["validation_accuracy"].append(
            validation_metrics["accuracy"]
        )

        if validation_metrics["loss"] < best_validation_loss:

            best_validation_loss = (
                validation_metrics["loss"]
            )

            best_state = copy.deepcopy(
                model.state_dict()
            )

            best_epoch = epoch + 1

        print(
            f"Epoch {epoch + 1:02d}/{num_epochs} | "
            f"Train loss: {train_metrics['loss']:.4f} | "
            f"Val loss: {validation_metrics['loss']:.4f} | "
            f"Train acc: {train_metrics['accuracy']:.2%} | "
            f"Val acc: {validation_metrics['accuracy']:.2%}"
        )

    # Restore the best model
    model.load_state_dict(best_state)

    project_root = Path(__file__).resolve().parent.parent

    checkpoint_dir = project_root / "checkpoints"

    checkpoint_dir.mkdir(exist_ok=True)

    # Save separately from the original model
    checkpoint_path = checkpoint_dir / "world_model_fresh.pt"

    torch.save({
        "model_state_dict": model.state_dict(),
        "latent_dim": 64,
        "best_epoch": best_epoch,
        "validation_loss": best_validation_loss,
        "training_strategy": "fresh_procedural"
    }, checkpoint_path)

    # Load the original model for comparison
    original_checkpoint = torch.load(
        checkpoint_dir / "world_model.pt",
        map_location="cpu",
        weights_only=True
    )

    original_model = WorldModel(latent_dim=64)

    original_model.load_state_dict(
        original_checkpoint["model_state_dict"]
    )

    # Evaluate both models on identical validation data
    results = {
        "Coordinate prior": evaluate_prior_baseline(
            validation_loader,
            create_prior_map()
        ),

        "Original with evidence": evaluate_evidence(
            original_model,
            validation_loader
        ),

        "Original without evidence": evaluate_evidence(
            original_model,
            validation_loader,
            remove_evidence=True
        ),

        "Fresh with evidence": evaluate_evidence(
            model,
            validation_loader
        ),

        "Fresh without evidence": evaluate_evidence(
            model,
            validation_loader,
            remove_evidence=True
        )
    }

    print("\nVALIDATION COMPARISON")
    print("---------------------")

    for name, metrics in results.items():

        print(f"\n{name}")
        print(f"Loss: {metrics['loss']:.4f}")
        print(f"Accuracy: {metrics['accuracy']:.2%}")
        print(f"Brier score: {metrics['brier']:.4f}")

    original_benefit = (
        results["Original without evidence"]["loss"]
        - results["Original with evidence"]["loss"]
    )

    fresh_benefit = (
        results["Fresh without evidence"]["loss"]
        - results["Fresh with evidence"]["loss"]
    )

    print("\nEVIDENCE BENEFIT")
    print("----------------")

    print(f"Original model: {original_benefit:+.4f}")
    print(f"Fresh model: {fresh_benefit:+.4f}")

    print(f"\nBest epoch: {best_epoch}")
    print(f"Checkpoint saved: {checkpoint_path}")

    visualize_results(history, results)

def visualize_results(history, results):

    # Original validation measurements
    original_validation_loss = [
        0.5348, 0.4813, 0.4794, 0.4846,
        0.5177, 0.5712, 0.6310, 0.7204,
        0.8414, 0.9384, 1.0999, 1.2793,
        1.3597, 1.4049, 1.6173, 1.6926,
        1.6745, 1.9375, 1.8424, 1.8465
    ]

    epochs = range(
        1, len(history["validation_loss"]) + 1
    )

    plt.figure(figsize=(10, 6))

    plt.plot(
        range(1, 21),
        original_validation_loss,
        label="Original validation loss",
        marker="o"
    )

    plt.plot(
        epochs,
        history["validation_loss"],
        label="Fresh validation loss",
        marker="o"
    )

    plt.plot(
        epochs,
        history["train_loss"],
        linestyle="--",
        label="Fresh training loss"
    )

    plt.axhline(
        y=results["Coordinate prior"]["loss"],
        linestyle=":",
        label="Coordinate prior"
    )

    plt.xlabel("Epoch")
    plt.ylabel("Binary Cross-Entropy Loss")

    plt.title("Fixed vs. Fresh Procedural Training")

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    # Compare evidence benefit
    original_benefit = (
        results["Original without evidence"]["loss"]
        - results["Original with evidence"]["loss"]
    )

    fresh_benefit = (
        results["Fresh without evidence"]["loss"]
        - results["Fresh with evidence"]["loss"]
    )

    plt.figure(figsize=(8, 5))

    plt.bar(
        ["Original Model", "Fresh Model"],
        [original_benefit, fresh_benefit]
    )

    plt.axhline(0, linestyle="--", color="gray")

    plt.ylabel("Evidence Benefit")

    plt.title("Does Sensory Evidence Improve Predictions?")

    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    plt.show()

if __name__ == "__main__":
    main()