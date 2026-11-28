import copy
from pathlib import Path
import torch
import torch.nn as nn
import torch.nn.functional as F
import matplotlib.pyplot as plt
from torch.utils.data import DataLoader
from dataset import WorldModelDataset
from hypothesis_model import HypothesisModel
from randomized_environment import (
    WORLD_SIZE,
    create_position_hypotheses
)
from bayesian_predictor import (
    bayesian_predict_world
)
from train_fresh import create_epoch_loader

def get_world_labels(ground_truth, worlds):

    # Compare actual worlds against all hypotheses
    matches = (
        ground_truth.unsqueeze(1)
        == worlds.unsqueeze(0)
    )

    # A hypothesis must match every cell
    matches = matches.flatten(
        start_dim=2
    ).all(dim=2)

    # Verify exactly one matching world
    assert (matches.sum(dim=1) == 1).all()

    # Convert matching hypotheses into class indices
    labels = matches.long().argmax(dim=1)
    return labels

def run_hypothesis_epoch(
    model,
    loader,
    worlds,
    criterion,
    optimizer=None
):

    training = optimizer is not None

    model.train(training)

    total_loss = 0.0
    total_correct = 0
    total_samples = 0

    for batch in loader:

        observations = batch["observations"]

        ground_truth = batch["ground_truth_world"]

        labels = get_world_labels(
            ground_truth, worlds
        )

        if training:
            optimizer.zero_grad()

        with torch.set_grad_enabled(training):

            # Predict 50 hypothesis logits
            logits = model(observations)

            # Measure categorical prediction loss
            loss = criterion(logits, labels)

            if training:

                loss.backward()

                optimizer.step()

        predictions = logits.detach().argmax(
            dim=1
        )

        batch_size = labels.size(0)

        total_loss += loss.item() * batch_size

        total_correct += (
            predictions == labels
        ).sum().item()

        total_samples += batch_size

    return {
        "loss": total_loss / total_samples,
        "accuracy": total_correct / total_samples
    }

def evaluate_hypotheses(
    model, loader, worlds, hypothesis_names
):

    model.eval()

    results = {
        "Neural": [],
        "Bayesian": []
    }

    all_labels = []
    all_actions = []
    all_targets = []

    with torch.no_grad():

        for batch in loader:

            observations = batch["observations"]

            labels = get_world_labels(
                batch["ground_truth_world"], worlds
            )

            neural_beliefs = model.predict_beliefs(
                observations
            )

            _, bayesian_beliefs = (
                bayesian_predict_world(
                    observations, worlds
                )
            )

            results["Neural"].append(
                neural_beliefs
            )

            results["Bayesian"].append(
                bayesian_beliefs
            )

            all_labels.append(labels)
            all_actions.append(batch["action"])
            all_targets.append(batch["target"])

    labels = torch.cat(all_labels)
    actions = torch.cat(all_actions)
    targets = torch.cat(all_targets)

    worlds_flat = worlds.reshape(
        len(worlds), -1
    )

    # Identify hypotheses belonging to squares
    square_mask = torch.tensor([
        name[0] == "square"
        for name in hypothesis_names
    ])

    true_is_square = square_mask[labels]

    for name in results:

        beliefs = torch.cat(results[name])

        results[name] = beliefs

        true_probability = beliefs.gather(
            1, labels.unsqueeze(1)
        ).squeeze(1)

        joint_nll = -torch.log(
            true_probability.clamp_min(1e-12)
        ).mean().item()

        exact_accuracy = (
            beliefs.argmax(dim=1) == labels
        ).float().mean().item()

        # Marginalize across positions
        square_probability = beliefs[
            :, square_mask
        ].sum(dim=1)

        shape_accuracy = (
            (square_probability >= 0.5)
            == true_is_square
        ).float().mean().item()

        # Reconstruct occupancy predictions
        occupancy = beliefs @ worlds_flat

        occupancy = occupancy.reshape(
            -1, WORLD_SIZE, WORLD_SIZE
        )

        probabilities = (
            occupancy * actions[:, 0]
        ).sum(dim=(1, 2))

        occupancy_bce = F.binary_cross_entropy(
            probabilities.clamp(1e-7, 1 - 1e-7),
            targets
        ).item()

        occupancy_accuracy = (
            (probabilities >= 0.5).float()
            == targets
        ).float().mean().item()

        brier = (
            (probabilities - targets) ** 2
        ).mean().item()

        print(f"\n{name} predictor")

        print(f"Joint NLL: {joint_nll:.4f}")

        print(
            f"Exact world accuracy: "
            f"{exact_accuracy:.2%}"
        )

        print(
            f"Shape accuracy: "
            f"{shape_accuracy:.2%}"
        )

        print(
            f"Occupancy BCE: "
            f"{occupancy_bce:.4f}"
        )

        print(
            f"Occupancy accuracy: "
            f"{occupancy_accuracy:.2%}"
        )

        print(f"Occupancy Brier: {brier:.4f}")

    # Compare entire belief distributions
    neural = results["Neural"].clamp_min(1e-12)

    bayesian = results["Bayesian"]

    kl = F.kl_div(
        neural.log(),
        bayesian,
        reduction="batchmean"
    )

    print(
        f"\nKL(Bayesian || Neural): "
        f"{kl.item():.4f} nats"
    )

    return results

def main():

    torch.manual_seed(42)

    batch_size = 64
    num_epochs = 20
    learning_rate = 0.001

    generator = torch.Generator().manual_seed(42)

    # Construct the structured hypothesis space
    hypotheses = create_position_hypotheses()

    hypothesis_names = list(hypotheses.keys())

    worlds = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    validation_dataset = WorldModelDataset(
        num_samples=2000,
        seed=43
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size=batch_size,
        shuffle=False
    )

    model = HypothesisModel(
        num_hypotheses=len(hypotheses),
        latent_dim=64
    )

    criterion = nn.CrossEntropyLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=learning_rate
    )

    # Verify model dimensions and normalization
    batch = next(iter(validation_loader))

    with torch.no_grad():

        beliefs = model.predict_beliefs(
            batch["observations"]
        )

        occupancy = model.predict_occupancy(
            batch["observations"], worlds
        )

        assert beliefs.shape == (64, 50)

        assert occupancy.shape == (64, 9, 9)

        torch.testing.assert_close(
            beliefs.sum(dim=1),
            torch.ones(64)
        )

    print("Hypothesis model tests passed.")

    parameter_count = sum(
        p.numel()
        for p in model.parameters()
        if p.requires_grad
    )

    print("Trainable parameters:", parameter_count)

    assert parameter_count == 36530

    train_losses = []
    validation_losses = []

    best_loss = float("inf")
    best_state = None
    best_epoch = None

    print("\nSTRUCTURED HYPOTHESIS TRAINING")
    print("------------------------------")

    for epoch in range(num_epochs):

        train_loader = create_epoch_loader(
            epoch,
            batch_size,
            generator
        )

        train_metrics = run_hypothesis_epoch(
            model,
            train_loader,
            worlds,
            criterion,
            optimizer
        )

        validation_metrics = run_hypothesis_epoch(
            model,
            validation_loader,
            worlds,
            criterion
        )

        train_losses.append(
            train_metrics["loss"]
        )

        validation_losses.append(
            validation_metrics["loss"]
        )

        if validation_metrics["loss"] < best_loss:

            best_loss = validation_metrics["loss"]

            best_state = copy.deepcopy(
                model.state_dict()
            )

            best_epoch = epoch + 1

        print(
            f"Epoch {epoch + 1:02d}/{num_epochs} | "
            f"Train NLL: {train_metrics['loss']:.4f} | "
            f"Val NLL: {validation_metrics['loss']:.4f} | "
            f"Exact world acc: "
            f"{validation_metrics['accuracy']:.2%}"
        )

    model.load_state_dict(best_state)

    project_root = Path(
        __file__
    ).resolve().parent.parent

    checkpoint_dir = project_root / "checkpoints"

    checkpoint_dir.mkdir(exist_ok=True)

    checkpoint_path = (
        checkpoint_dir / "hypothesis_model.pt"
    )

    torch.save({
        "model_state_dict": model.state_dict(),
        "num_hypotheses": len(hypotheses),
        "latent_dim": 64,
        "hypothesis_names": hypothesis_names,
        "best_epoch": best_epoch,
        "validation_loss": best_loss
    }, checkpoint_path)

    print("\nFINAL VALIDATION RESULTS")
    print("-------------------------")

    evaluate_hypotheses(
        model,
        validation_loader,
        worlds,
        hypothesis_names
    )

    print(f"\nBest epoch: {best_epoch}")

    print(f"Checkpoint saved: {checkpoint_path}")

    visualize_learning(
        train_losses,
        validation_losses
    )

    # Select an example containing substantial evidence
    for sample in validation_dataset:

        if sample["observations"][0].sum().item() >= 8:
            break

    visualize_hypotheses(
        model,
        worlds,
        hypothesis_names,
        sample
    )

    plt.show()

def visualize_learning(
    train_losses, validation_losses
):

    epochs = range(
        1, len(train_losses) + 1
    )

    plt.figure(figsize=(10, 6))

    plt.plot(
        epochs,
        train_losses,
        label="Training NLL",
        marker="o"
    )

    plt.plot(
        epochs,
        validation_losses,
        label="Validation NLL",
        marker="o"
    )

    # Uniform probability over 50 worlds
    plt.axhline(
        y=3.912023,
        linestyle="--",
        label="Uniform prior NLL"
    )

    plt.xlabel("Epoch")

    plt.ylabel("Negative Log-Likelihood")

    plt.title("Structured Hypothesis Learning")

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

def visualize_hypotheses(
    model,
    worlds,
    hypothesis_names,
    sample
):

    observations = sample["observations"]

    ground_truth = sample["ground_truth_world"]

    model.eval()

    with torch.no_grad():

        neural_beliefs = model.predict_beliefs(
            observations.unsqueeze(0)
        )[0]

        neural_map = model.predict_occupancy(
            observations.unsqueeze(0),
            worlds
        )[0]

        bayesian_map, bayesian_beliefs = (
            bayesian_predict_world(
                observations.unsqueeze(0),
                worlds
            )
        )

        bayesian_map = bayesian_map[0]

        bayesian_beliefs = bayesian_beliefs[0]

    # Identify three most probable hypotheses
    top_probabilities, top_indices = torch.topk(
        neural_beliefs,
        k=3
    )

    fig, axes = plt.subplots(
        3, 3,
        figsize=(15, 13),
        constrained_layout=True
    )

    axes[0, 0].imshow(
        ground_truth,
        cmap="Blues",
        vmin=0,
        vmax=1
    )

    axes[0, 0].set_title("Ground Truth")

    # Display observed values
    evidence = torch.full(
        (WORLD_SIZE, WORLD_SIZE),
        float("nan")
    )

    mask = observations[0].bool()

    evidence[mask] = observations[1][mask]

    cmap = plt.get_cmap("Blues").copy()
    cmap.set_bad("lightgray")

    axes[0, 1].imshow(
        evidence,
        cmap=cmap,
        vmin=0,
        vmax=1
    )

    axes[0, 1].set_title("Observed Evidence")

    axes[0, 2].imshow(
        neural_map,
        cmap="Blues",
        vmin=0,
        vmax=1
    )

    axes[0, 2].set_title("Neural Occupancy")

    # Visualize top three alternative worlds
    for rank in range(3):

        index = top_indices[rank].item()

        probability = top_probabilities[rank].item()

        shape, top, left = hypothesis_names[index]

        axes[1, rank].imshow(
            worlds[index],
            cmap="Blues",
            vmin=0,
            vmax=1
        )

        axes[1, rank].set_title(
            f"Hypothesis {rank + 1}\n"
            f"{shape} ({top}, {left}) | "
            f"{probability:.1%}"
        )

    axes[2, 0].imshow(
        bayesian_map,
        cmap="Blues",
        vmin=0,
        vmax=1
    )

    axes[2, 0].set_title(
        "Exact Bayesian Occupancy"
    )

    # Compare complete belief distributions
    indices = torch.arange(len(worlds))

    axes[2, 1].bar(
        indices.numpy(),
        neural_beliefs.numpy(),
        alpha=0.6,
        label="Neural"
    )

    axes[2, 1].bar(
        indices.numpy(),
        bayesian_beliefs.numpy(),
        alpha=0.5,
        label="Bayesian"
    )

    axes[2, 1].set_title(
        "Hypothesis Probabilities"
    )

    axes[2, 1].set_xlabel("World Index")
    axes[2, 1].set_ylabel("Probability")
    axes[2, 1].legend()

    difference = torch.abs(
        neural_map - bayesian_map
    )

    image = axes[2, 2].imshow(
        difference,
        cmap="Reds",
        vmin=0,
        vmax=1
    )

    axes[2, 2].set_title(
        "Neural vs. Bayesian Difference"
    )

    fig.colorbar(image, ax=axes[2, 2])

    fig.suptitle(
        "Open-Sea-World-Model: Structured Hypotheses"
    )

if __name__ == "__main__":
    main()