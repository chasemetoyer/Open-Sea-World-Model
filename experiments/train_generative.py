import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import torch
import torch.nn.functional as F
import matplotlib.pyplot as plt
from torch.utils.data import (
    DataLoader,
    TensorDataset
)
from generative_world_model import GenerativeWorldModel
from randomized_environment import (
    WORLD_SIZE,
    create_position_hypotheses
)
from belief_revision import generate_episodes
from bayesian_predictor import bayesian_predict_world

def create_dataset(worlds, num_samples, seed):
    '''
    Create a dataset of training examples.
    '''
    labels, locations, readings = generate_episodes(
        worlds,
        num_episodes=num_samples,
        observation_budget=12,
        seed=seed
    )

    generator = torch.Generator().manual_seed(seed + 1)

    # Vary how much the agent has observed
    counts = torch.randint(
        0, 13,
        (num_samples,),
        generator=generator
    )
    masks = torch.zeros(num_samples, WORLD_SIZE ** 2)
    values = torch.zeros_like(masks)
    indices = torch.arange(num_samples)

    for step in range(12):

        selected = counts > step
        rows = indices[selected]
        cells = locations[selected, step]
        masks[rows, cells] = 1.0
        values[rows, cells] = readings[
            selected, step
        ]

    observations = torch.stack([masks, values],dim=1).reshape(
        num_samples,
        2,
        WORLD_SIZE,
        WORLD_SIZE
    )
    ground_truth = worlds[labels]
    return TensorDataset(observations, ground_truth)

def calculate_loss(output, worlds, beta=1.0):
    '''
    Calculate the loss for the Generative World Model.
    '''
    logits = output["logits"]

    # Reconstruction loss for complete worlds
    reconstruction = (
        F.binary_cross_entropy_with_logits(
            logits,
            worlds,
            reduction="none"
        )
        .flatten(1)
        .sum(dim=1)
        .mean()
    )

    prior_mean = output["prior_mean"]
    prior_logvar = output["prior_logvar"]
    posterior_mean = output["posterior_mean"]
    posterior_logvar = output["posterior_logvar"]

    prior_var = prior_logvar.exp()

    posterior_var = posterior_logvar.exp()

    # KL(q(z | O, W) || p(z | O))
    kl = 0.5 * (
        prior_logvar
        - posterior_logvar
        + (
            posterior_var
            + (posterior_mean - prior_mean).pow(2)
        ) / prior_var
        - 1
    ).sum(dim=1).mean()
    loss = reconstruction + beta * kl
    return loss, reconstruction, kl

def run_epoch(model, loader, beta, optimizer=None):
    '''
    Run an epoch of training or evaluation.
    '''
    training = optimizer is not None

    model.train(training)
    totals = torch.zeros(3)
    num_samples = 0

    for observations, worlds in loader:

        if training:
            optimizer.zero_grad()

        with torch.set_grad_enabled(training):

            output = model(
                observations, worlds
            )

            loss, reconstruction, kl = calculate_loss(
                output, worlds, beta
            )

            if training:

                loss.backward()

                torch.nn.utils.clip_grad_norm_(
                    model.parameters(), 5.0
                )

                optimizer.step()

        size = len(worlds)

        totals += torch.tensor([
            loss.item(),
            reconstruction.item(),
            kl.item()
        ]) * size

        num_samples += size

    return (totals / num_samples).tolist()

@torch.no_grad()
def evaluate_imagination(model, loader, templates):
    '''
    Evaluate the imagination of the Generative World Model.
    '''
    model.eval()

    totals = {
        "neural_bce": 0.0,
        "bayesian_bce": 0.0,
        "neural_brier": 0.0,
        "bayesian_brier": 0.0,
        "latent_variance": 0.0,
        "template_agreement": 0.0
    }

    num_samples = 0

    def masked_mean(values, mask):

        return (
            (values * mask).flatten(1).sum(dim=1)
            / mask.flatten(1).sum(dim=1)
        )

    for observations, worlds in loader:

        # Generate 64 hypotheses without ground truth
        samples = model.imagine(
            observations, num_samples=64
        )

        neural_map = samples.mean(dim=1)

        bayesian_map, _ = bayesian_predict_world(
            observations,
            templates
        )

        unknown = 1.0 - observations[:, 0]

        # Marginal probability prediction metrics
        for name, prediction in [
            ("neural", neural_map),
            ("bayesian", bayesian_map)
        ]:

            bce = F.binary_cross_entropy(
                prediction.clamp(1e-7, 1 - 1e-7),
                worlds,
                reduction="none"
            )

            brier = (prediction - worlds).pow(2)

            totals[f"{name}_bce"] += (
                masked_mean(bce, unknown).sum().item()
            )

            totals[f"{name}_brier"] += (
                masked_mean(brier, unknown).sum().item()
            )

        # Does varying z change the generated world?
        variance = samples.var(
            dim=1, unbiased=False
        )

        totals["latent_variance"] += (
            masked_mean(variance, unknown).sum().item()
        )

        # Check coherence against known world templates
        hard_maps = samples >= 0.5

        flat_maps = hard_maps.flatten(2).flatten(0, 1)

        template_flat = templates.flatten(1).bool()

        matches = (
            flat_maps[:, None, :]
            == template_flat[None, :, :]
        ).all(dim=-1).any(dim=-1)

        totals["template_agreement"] += (
            matches.float()
            .reshape(len(worlds), 64)
            .mean(dim=1)
            .sum()
            .item()
        )

        num_samples += len(worlds)

    results = {
        name: value / num_samples
        for name, value in totals.items()
    }

    return results

@torch.no_grad()
def visualize_imagination(model, dataset, templates):

    model.eval()

    # Select the first moderately ambiguous example
    for observations, world in dataset:

        count = observations[0].sum().item()

        if 3 <= count <= 6:
            break

    evidence = torch.full(
        (WORLD_SIZE, WORLD_SIZE),
        float("nan")
    )

    mask = observations[0].bool()

    evidence[mask] = observations[1][mask]

    observations = observations.unsqueeze(0)

    samples = model.imagine(
        observations, num_samples=64
    )[0]

    neural_map = samples.mean(dim=0)

    bayesian_map, _ = bayesian_predict_world(
        observations, templates
    )

    bayesian_map = bayesian_map[0]

    cmap = plt.get_cmap("Blues").copy()

    cmap.set_bad("lightgray")

    fig, axes = plt.subplots(
        3, 4,
        figsize=(15, 11),
        constrained_layout=True
    )

    panels = [
        (world, "Ground Truth"),

        (evidence, "Observed Evidence"),

        (bayesian_map, "Exact Bayesian"),

        (neural_map, "Generative Mean")
    ]

    for index in range(8):

        panels.append((
            samples[index],
            f"Generated Hypothesis {index + 1}"
        ))

    for ax, (matrix, title) in zip(
        axes.flatten(), panels
    ):

        ax.imshow(
            matrix.numpy(),
            cmap=cmap,
            vmin=0,
            vmax=1
        )

        ax.set_title(title)

        ax.set_xticks([])
        ax.set_yticks([])

    fig.suptitle(
        "Open-Sea-World-Model: Generative Imagination"
    )

def main():

    torch.manual_seed(42)

    hypotheses = create_position_hypotheses()

    templates = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    model = GenerativeWorldModel(
        latent_dim=8
    )

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=0.001
    )

    validation_dataset = create_dataset(
        templates, 2000, seed=9500
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size=128,
        shuffle=False
    )

    # Verify model dimensions
    observations, worlds = next(
        iter(validation_loader)
    )

    with torch.no_grad():

        output = model(observations, worlds)

        imagined = model.imagine(
            observations, num_samples=8
        )

        assert output["logits"].shape == (
            128, 9, 9
        )

        assert imagined.shape == (
            128, 8, 9, 9
        )

        assert torch.isfinite(imagined).all()

        assert (
            (imagined >= 0)
            & (imagined <= 1)
        ).all()

    print("Generative model tests passed.")

    print("Generated world shape:", imagined.shape)

    print(
        "Trainable parameters:",
        sum(p.numel() for p in model.parameters())
    )

    training_losses = []

    validation_losses = []

    kl_history = []

    reconstruction_history = []

    best_loss = float("inf")

    best_state = None

    best_epoch = None

    print("\nGENERATIVE WORLD MODEL TRAINING")

    print("--------------------------------")

    for epoch in range(30):

        beta = min(
            1.0, (epoch + 1) / 10
        )

        training_dataset = create_dataset(
            templates,
            10000,
            seed=50000 + epoch
        )

        training_loader = DataLoader(
            training_dataset,
            batch_size=128,
            shuffle=True
        )

        train_loss, train_recon, train_kl = run_epoch(
            model,
            training_loader,
            beta,
            optimizer
        )

        # Always evaluate with beta = 1
        torch.manual_seed(999)

        val_loss, val_recon, val_kl = run_epoch(
            model,
            validation_loader,
            beta=1.0
        )

        training_losses.append(train_loss)

        validation_losses.append(val_loss)

        kl_history.append(val_kl)

        reconstruction_history.append(val_recon)

        # Select checkpoints after KL warm-up
        if beta == 1.0 and val_loss < best_loss:

            best_loss = val_loss

            best_state = copy.deepcopy(
                model.state_dict()
            )

            best_epoch = epoch + 1

        print(
            f"Epoch {epoch + 1:02d}/30 | "
            f"Beta: {beta:.2f} | "
            f"Train: {train_loss:.4f} | "
            f"Val: {val_loss:.4f} | "
            f"Reconstruction: {val_recon:.4f} | "
            f"KL: {val_kl:.4f}"
        )

        torch.manual_seed(60000 + epoch)

    model.load_state_dict(best_state)

    project_root = Path(
        __file__
    ).resolve().parent.parent

    checkpoint_dir = project_root / "checkpoints"

    checkpoint_dir.mkdir(exist_ok=True)

    checkpoint_path = (
        checkpoint_dir / "generative_world_model.pt"
    )

    torch.save({
        "model_state_dict": model.state_dict(),
        "latent_dim": 8,
        "best_epoch": best_epoch,
        "validation_loss": best_loss
    }, checkpoint_path)

    print(f"\nBest epoch: {best_epoch}")

    print(f"Checkpoint saved: {checkpoint_path}")

    # Separate evaluation episodes
    test_dataset = create_dataset(
        templates, 2000, seed=9600
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=128,
        shuffle=False
    )

    torch.manual_seed(9700)

    results = evaluate_imagination(
        model, test_loader, templates
    )

    print("\nGENERATIVE INFERENCE RESULTS")

    print("----------------------------")

    for name, value in results.items():

        print(f"{name}: {value:.6f}")

    # Training visualization
    fig, axes = plt.subplots(
        1, 3,
        figsize=(15, 5),
        constrained_layout=True
    )

    epochs = range(1, 31)

    axes[0].plot(
        epochs,
        training_losses,
        label="Training (scheduled beta)"
    )

    axes[0].plot(
        epochs,
        validation_losses,
        label="Validation (beta=1)"
    )

    axes[0].set_title("CVAE Objective")

    axes[0].legend()

    axes[1].plot(
        epochs,
        reconstruction_history
    )

    axes[1].set_title("Validation Reconstruction")

    axes[2].plot(
        epochs,
        kl_history
    )

    axes[2].set_title("Validation Latent KL")

    for ax in axes:

        ax.set_xlabel("Epoch")

        ax.grid(alpha=0.3)

    visualize_imagination(
        model,
        test_dataset,
        templates
    )

    plt.show()


if __name__ == "__main__":
    main()