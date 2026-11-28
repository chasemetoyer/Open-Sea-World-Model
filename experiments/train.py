import copy
from pathlib import Path
import torch
import torch.nn as nn
import torch.optim as optim
import matplotlib.pyplot as plt
from torch.utils.data import DataLoader
from dataset import WorldModelDataset
from model import WorldModel
from randomized_environment import WORLD_SIZE, create_position_hypotheses

def run_epoch(model, loader, criterion, optimizer=None):
    '''
    Runs a single epoch of training or evaluation.
    Args:
        model (WorldModel): The model to train or evaluate.
        loader (DataLoader): The data loader to use for training or evaluation.
        criterion (nn.Module): The loss function to use for training or evaluation.
        optimizer (optim.Optimizer, optional): The optimizer to use for training.
    '''

    training = optimizer is not None
    model.train(training)
    total_loss = 0.0
    total_correct = 0
    total_brier = 0.0
    total_samples = 0

    for batch in loader:
        # Unpack batch
        observations = batch["observations"]
        actions = batch["action"]
        targets = batch["target"]
        if training:
            optimizer.zero_grad()
        with torch.set_grad_enabled(training):
            # Forward propagation
            logits = model(observations, actions)

            # Calculate prediction loss
            loss = criterion(logits, targets)

            if training:
                # Backpropagation
                loss.backward()
                optimizer.step() # Update model parameters

        with torch.no_grad():
            probabilities = torch.sigmoid(logits)
            predictions = (
                probabilities >= 0.5
            ).float()

            # Update metrics
            batch_size = targets.size(0)
            total_loss += loss.item() * batch_size
            total_correct += (
                predictions == targets
            ).sum().item()

            total_brier += (
                (probabilities - targets) ** 2
            ).sum().item()
            total_samples += batch_size

    # Return metrics
    return {
        "loss": total_loss / total_samples,
        "accuracy": total_correct / total_samples,
        "brier": total_brier / total_samples
    }

def create_prior_map():
    '''
    Creates a prior map from the position hypotheses.
    '''

    hypotheses = create_position_hypotheses()

    worlds = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    return worlds.mean(dim=0)


def evaluate_prior_baseline(loader, prior_map):

    total_loss = 0.0
    total_correct = 0
    total_brier = 0.0
    total_samples = 0

    for batch in loader:

        actions = batch["action"]
        targets = batch["target"]

        # Predict using coordinate alone
        probabilities = (
            actions[:, 0] * prior_map
        ).sum(dim=(1, 2))

        loss = nn.functional.binary_cross_entropy(
            probabilities,
            targets,
            reduction="sum"
        )

        predictions = (
            probabilities >= 0.5
        ).float()

        total_loss += loss.item()

        total_correct += (
            predictions == targets
        ).sum().item()

        total_brier += (
            (probabilities - targets) ** 2
        ).sum().item()

        total_samples += targets.size(0)

    return {
        "loss": total_loss / total_samples,
        "accuracy": total_correct / total_samples,
        "brier": total_brier / total_samples
    }
def main():

    torch.manual_seed(42)

    batch_size = 64
    num_epochs = 20
    learning_rate = 0.001

    # Create independent datasets
    train_dataset = WorldModelDataset(
        num_samples=10000,
        seed=42
    )

    validation_dataset = WorldModelDataset(
        num_samples=2000,
        seed=43
    )

    test_dataset = WorldModelDataset(
        num_samples=2000,
        seed=44
    )

    # Create data loaders
    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        generator=torch.Generator().manual_seed(42)
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size=batch_size,
        shuffle=False
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=batch_size,
        shuffle=False
    )

    # Initialize the neural network
    model = WorldModel(latent_dim=64)

    # Preserve the original untrained model
    untrained_model = copy.deepcopy(model)

    # Define the training objective
    criterion = nn.BCEWithLogitsLoss()

    # Initialize the optimizer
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
    best_model_state = None
    best_epoch = None

    print("TRAINING OPEN-SEA-WORLD-MODEL")
    print("-----------------------------")

    for epoch in range(num_epochs):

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

        # Preserve the best validation checkpoint
        if validation_metrics["loss"] < best_validation_loss:

            best_validation_loss = (
                validation_metrics["loss"]
            )

            best_model_state = copy.deepcopy(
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
    model.load_state_dict(best_model_state)

    # Create checkpoint directory
    project_root = Path(__file__).resolve().parent.parent

    checkpoint_directory = (
        project_root / "checkpoints"
    )

    checkpoint_directory.mkdir(exist_ok=True)

    checkpoint_path = (
        checkpoint_directory / "world_model.pt"
    )

    torch.save({
        "model_state_dict": model.state_dict(),
        "latent_dim": 64,
        "best_epoch": best_epoch,
        "validation_loss": best_validation_loss
    }, checkpoint_path)

    # Final held-out evaluation
    untrained_metrics = run_epoch(
        untrained_model,
        test_loader,
        criterion
    )

    trained_metrics = run_epoch(
        model,
        test_loader,
        criterion
    )

    prior_map = create_prior_map()

    baseline_metrics = evaluate_prior_baseline(
        test_loader,
        prior_map
    )

    print("\nFINAL TEST RESULTS")
    print("------------------")

    results = {
        "Untrained model": untrained_metrics,
        "Coordinate prior": baseline_metrics,
        "Trained model": trained_metrics
    }

    for name, metrics in results.items():

        print(f"\n{name}")

        print(f"Loss: {metrics['loss']:.4f}")

        print(f"Accuracy: {metrics['accuracy']:.2%}")

        print(f"Brier score: {metrics['brier']:.4f}")

    print(f"\nBest epoch: {best_epoch}")

    print(f"Checkpoint saved: {checkpoint_path}")

    visualize_training(history)

    visualize_predictions(
        untrained_model,
        model,
        test_dataset[0],
        prior_map
    )

    plt.show()

def visualize_training(history):

    epochs = range(
        1, len(history["train_loss"]) + 1
    )

    # Loss curves
    plt.figure(figsize=(9, 5))

    plt.plot(
        epochs,
        history["train_loss"],
        label="Training loss",
        marker="o"
    )

    plt.plot(
        epochs,
        history["validation_loss"],
        label="Validation loss",
        marker="o"
    )

    plt.title("World Model Learning Curve")

    plt.xlabel("Epoch")
    plt.ylabel("Binary Cross-Entropy Loss")

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    # Accuracy curves
    plt.figure(figsize=(9, 5))

    plt.plot(
        epochs,
        history["train_accuracy"],
        label="Training accuracy",
        marker="o"
    )

    plt.plot(
        epochs,
        history["validation_accuracy"],
        label="Validation accuracy",
        marker="o"
    )

    plt.axhline(
        y=56 / 81 + 3 / 81,
        linestyle="--",
        color="gray",
        label="Always-empty expected accuracy"
    )

    plt.title("World Model Accuracy")

    plt.xlabel("Epoch")
    plt.ylabel("Accuracy")

    plt.ylim(0, 1.05)

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

def predict_world(model, observations):

    num_actions = WORLD_SIZE ** 2

    actions = torch.eye(num_actions).reshape(
        num_actions,
        1,
        WORLD_SIZE,
        WORLD_SIZE
    )

    repeated_observations = (
        observations.unsqueeze(0).repeat(
            num_actions, 1, 1, 1
        )
    )

    model.eval()

    with torch.no_grad():

        probabilities = model.predict_probability(
            repeated_observations,
            actions
        )

    return probabilities.reshape(
        WORLD_SIZE, WORLD_SIZE
    )
def visualize_predictions(
    untrained_model,
    trained_model,
    sample,
    prior_map
):

    observations = sample["observations"]

    world = sample["ground_truth_world"]

    observed_mask = observations[0].bool()

    # Generate predictions before and after learning
    before = predict_world(
        untrained_model,
        observations
    )

    after = predict_world(
        trained_model,
        observations
    )

    # Hide previously observed locations
    before = before.masked_fill(
        observed_mask, float("nan")
    )

    after = after.masked_fill(
        observed_mask, float("nan")
    )

    prior = prior_map.masked_fill(
        observed_mask, float("nan")
    )

    error = torch.abs(after - world)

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

        (observations[0], "Observed Mask", cmap),

        (prior, "Coordinate-Only Prior", cmap),

        (before, "Before Training", cmap),

        (after, "After Training", cmap),

        (error, "Trained Prediction Error", error_cmap)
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

    # Show the actual sensory readings
    for row in range(WORLD_SIZE):

        for column in range(WORLD_SIZE):

            if observed_mask[row, column]:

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
        "Open-Sea-World-Model: Before vs. After Training"
    )

if __name__ == "__main__":
    main()