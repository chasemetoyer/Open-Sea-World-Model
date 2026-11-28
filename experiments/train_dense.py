import copy
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F
import matplotlib.pyplot as plt

from torch.utils.data import DataLoader

from dataset import WorldModelDataset
from model import WorldModel

from randomized_environment import WORLD_SIZE

from train import (
    run_epoch,
    create_prior_map,
    evaluate_prior_baseline
)

from train_fresh import (
    create_epoch_loader,
    evaluate_evidence)

from bayesian_predictor import (
    create_world_tensor,
    bayesian_predict_world)

def predict_all_logits(model, observations):

    batch_size = observations.shape[0]

    num_actions = WORLD_SIZE ** 2

    # Encode each observation history once
    latent = model.encode(observations)

    # Generate every possible sensing action
    actions = torch.eye(
        num_actions,
        device=observations.device,
        dtype=observations.dtype
    )

    # Expand latent representations
    latent = latent.unsqueeze(1).expand(
        -1, num_actions, -1
    )

    # Expand actions across the batch
    actions = actions.unsqueeze(0).expand(
        batch_size, -1, -1
    )

    # Combine each latent state with every action
    combined = torch.cat(
        [latent, actions],
        dim=-1
    )

    # Predict all occupancy logits
    logits = model.predictor(combined)

    return logits.squeeze(-1).reshape(
        batch_size,
        WORLD_SIZE,
        WORLD_SIZE
    )

def calculate_dense_loss(
    logits, worlds, observations
):

    # Identify unobserved cells
    observed_mask = observations[:, 0]

    unknown_mask = 1.0 - observed_mask

    # Calculate individual cell losses
    cell_losses = F.binary_cross_entropy_with_logits(
        logits,
        worlds,
        reduction="none"
    )

    # Exclude observed locations
    masked_losses = cell_losses * unknown_mask

    # Calculate loss separately for each world
    loss_per_world = (
        masked_losses.sum(dim=(1, 2))
        / unknown_mask.sum(dim=(1, 2))
    )

    # Average across the batch
    return loss_per_world.mean()

def run_dense_epoch(model, loader, optimizer):

    model.train()

    total_loss = 0.0
    total_samples = 0

    for batch in loader:

        observations = batch["observations"]

        worlds = batch["ground_truth_world"]

        optimizer.zero_grad()

        # Predict every location
        logits = predict_all_logits(
            model, observations
        )

        # Calculate loss on unobserved cells
        loss = calculate_dense_loss(
            logits,
            worlds,
            observations
        )

        # Backpropagation
        loss.backward()

        # Update parameters
        optimizer.step()

        batch_size = observations.shape[0]

        total_loss += loss.item() * batch_size

        total_samples += batch_size

    return total_loss / total_samples

def test_dense_predictions(model, loader):

    batch = next(iter(loader))

    observations = batch["observations"]
    actions = batch["action"]

    model.eval()

    with torch.no_grad():

        sparse_logits = model(
            observations, actions
        )

        dense_logits = predict_all_logits(
            model, observations
        )

        selected_logits = (
            dense_logits * actions[:, 0]
        ).sum(dim=(1, 2))

    torch.testing.assert_close(
        sparse_logits,
        selected_logits,
        atol=1e-6,
        rtol=1e-5
    )

    print("Dense prediction equivalence test passed.")

    print("Dense output shape:", dense_logits.shape)

def main():

    torch.manual_seed(42)

    batch_size = 64
    num_epochs = 20
    learning_rate = 0.001

    generator = torch.Generator().manual_seed(42)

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

    test_dense_predictions(
        model, validation_loader
    )

    train_losses = []
    validation_losses = []

    best_loss = float("inf")
    best_state = None
    best_epoch = None

    print("\nDENSE OCCUPANCY TRAINING")
    print("------------------------")

    for epoch in range(num_epochs):

        train_loader = create_epoch_loader(
            epoch,
            batch_size,
            generator
        )

        train_loss = run_dense_epoch(
            model,
            train_loader,
            optimizer
        )

        # Keep validation identical to earlier runs
        validation_metrics = run_epoch(
            model,
            validation_loader,
            criterion
        )

        validation_loss = validation_metrics["loss"]

        train_losses.append(train_loss)

        validation_losses.append(
            validation_loss
        )

        if validation_loss < best_loss:

            best_loss = validation_loss

            best_state = copy.deepcopy(
                model.state_dict()
            )

            best_epoch = epoch + 1

        print(
            f"Epoch {epoch + 1:02d}/{num_epochs} | "
            f"Dense train loss: {train_loss:.4f} | "
            f"Val loss: {validation_loss:.4f} | "
            f"Val acc: "
            f"{validation_metrics['accuracy']:.2%}"
        )

    model.load_state_dict(best_state)

    project_root = Path(__file__).resolve().parent.parent

    checkpoint_dir = project_root / "checkpoints"

    checkpoint_dir.mkdir(exist_ok=True)

    checkpoint_path = (
        checkpoint_dir / "world_model_dense.pt"
    )

    torch.save({
        "model_state_dict": model.state_dict(),
        "latent_dim": 64,
        "best_epoch": best_epoch,
        "validation_loss": best_loss,
        "training_strategy": "fresh_dense"
    }, checkpoint_path)

    # Load previous fresh-data model
    checkpoint = torch.load(
        checkpoint_dir / "world_model_fresh.pt",
        map_location="cpu",
        weights_only=True
    )

    fresh_model = WorldModel(latent_dim=64)

    fresh_model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    results = {
        "Coordinate prior": evaluate_prior_baseline(
            validation_loader,
            create_prior_map()
        ),

        "Fresh sparse with evidence": evaluate_evidence(
            fresh_model,
            validation_loader
        ),

        "Fresh sparse without evidence": evaluate_evidence(
            fresh_model,
            validation_loader,
            remove_evidence=True
        ),

        "Fresh dense with evidence": evaluate_evidence(
            model,
            validation_loader
        ),

        "Fresh dense without evidence": evaluate_evidence(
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

    sparse_benefit = (
        results["Fresh sparse without evidence"]["loss"]
        - results["Fresh sparse with evidence"]["loss"]
    )

    dense_benefit = (
        results["Fresh dense without evidence"]["loss"]
        - results["Fresh dense with evidence"]["loss"]
    )

    print("\nEVIDENCE BENEFIT")
    print("----------------")

    print(f"Sparse model: {sparse_benefit:+.4f}")
    print(f"Dense model: {dense_benefit:+.4f}")

    print(f"\nBest epoch: {best_epoch}")
    print(f"Checkpoint saved: {checkpoint_path}")

    visualize_learning(
        train_losses,
        validation_losses
    )

    # Choose the first validation sample
    # containing at least eight observations.
    for sample in validation_dataset:

        if sample["observations"][0].sum().item() >= 8:
            break

    visualize_dense_predictions(
        fresh_model,
        model,
        sample
    )

    plt.show()

def visualize_learning(
    train_losses, validation_losses
):

    # Actual results from our previous experiment
    sparse_validation = [
        0.5348, 0.4864, 0.4709, 0.4725,
        0.4695, 0.4681, 0.4687, 0.4698,
        0.4684, 0.4692, 0.4683, 0.4683,
        0.4664, 0.4696, 0.4645, 0.4627,
        0.4591, 0.4528, 0.4452, 0.4410
    ]

    epochs = range(
        1, len(validation_losses) + 1
    )

    plt.figure(figsize=(10, 6))

    plt.plot(
        range(1, 21),
        sparse_validation,
        label="Fresh sparse validation",
        marker="o"
    )

    plt.plot(
        epochs,
        validation_losses,
        label="Fresh dense validation",
        marker="o"
    )

    plt.plot(
        epochs,
        train_losses,
        label="Dense training loss",
        linestyle="--"
    )

    plt.axhline(
        0.4670,
        linestyle=":",
        label="Coordinate prior"
    )

    plt.xlabel("Epoch")
    plt.ylabel("Binary Cross-Entropy")

    plt.title("Sparse vs. Dense Occupancy Training")

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

def visualize_dense_predictions(
    sparse_model, dense_model, sample
):

    observations = sample["observations"]

    world = sample["ground_truth_world"]

    mask = observations[0].bool()

    sparse_model.eval()
    dense_model.eval()

    with torch.no_grad():

        sparse_map = torch.sigmoid(
            predict_all_logits(
                sparse_model,
                observations.unsqueeze(0)
            )
        )[0]

        dense_map = torch.sigmoid(
            predict_all_logits(
                dense_model,
                observations.unsqueeze(0)
            )
        )[0]

        worlds = create_world_tensor()

        bayesian_map, posterior = (
            bayesian_predict_world(
                observations.unsqueeze(0),
                worlds
            )
        )

        bayesian_map = bayesian_map[0]

    sparse_map = sparse_map.masked_fill(
        mask, float("nan")
    )

    dense_map = dense_map.masked_fill(
        mask, float("nan")
    )

    bayesian_map = bayesian_map.masked_fill(
        mask, float("nan")
    )

    difference = torch.abs(
        dense_map - bayesian_map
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

        (observations[0], "Observed Evidence", cmap),

        (bayesian_map, "Exact Bayesian", cmap),

        (sparse_map, "Fresh Sparse Model", cmap),

        (dense_map, "Fresh Dense Model", cmap),

        (
            difference,
            "Dense vs. Bayesian Difference",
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

    # Display the actual observed values
    for row in range(WORLD_SIZE):

        for column in range(WORLD_SIZE):

            if mask[row, column]:

                reading = observations[
                    1, row, column
                ].item()

                axes[0, 1].text(
                    column,
                    row,
                    f"{reading:.0f}",
                    ha="center",
                    va="center",
                    color="white"
                )

    fig.suptitle(
        "Open-Sea-World-Model: Dense Supervision"
    )
if __name__ == "__main__":
    main()