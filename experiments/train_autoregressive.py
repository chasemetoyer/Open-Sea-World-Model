import copy
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import torch
import torch.nn.functional as F
import matplotlib.pyplot as plt

from torch.utils.data import DataLoader

from autoregressive_world_model import (
    AutoregressiveWorldModel
)

from randomized_environment import (
    WORLD_SIZE,
    create_position_hypotheses
)

from train_generative import create_dataset
from bayesian_predictor import bayesian_predict_world
from audit_generative_structure import (
    PROJECT_ROOT,
    calculate_structure_metrics,
    DATASET_SEED,
    NUM_EXAMPLES
)


EPOCHS = 30
BATCH_SIZE = 128
HIDDEN_DIM = 144
TRAINING_EXAMPLES = 10000

@torch.no_grad()
def test_model(model, observations, worlds):

    model.eval()

    original = model(
        observations, worlds
    )

    assert original.shape == (
        len(worlds), WORLD_SIZE ** 2
    )

    # Change the target cell and all future cells
    for cell in [0, 20, 40, 80]:

        changed = worlds.flatten(1).clone()

        changed[:, cell:] = (
            1 - changed[:, cell:]
        )

        changed = changed.reshape_as(worlds)

        modified = model(
            observations, changed
        )

        # Earlier and current predictions
        # must remain unchanged
        torch.testing.assert_close(
            original[:, :cell + 1],
            modified[:, :cell + 1]
        )

        if not model.autoregressive:

            torch.testing.assert_close(
                original,
                modified
            )

    imagined = model.imagine(
        observations[:2],
        num_samples=4
    )

    assert imagined.shape == (2, 4, 9, 9)

    assert (
        (imagined == 0)
        | (imagined == 1)
    ).all()

    print("Causal masking tests passed.")

    print("Binary generation tests passed.")

def run_epoch(model, loader, optimizer=None):

    training = optimizer is not None

    model.train(training)

    total_loss = 0.0

    total_examples = 0

    for observations, worlds in loader:

        if training:

            optimizer.zero_grad()

        with torch.set_grad_enabled(training):

            logits = model(
                observations, worlds
            )

            targets = worlds.flatten(1)

            loss = (
                F.binary_cross_entropy_with_logits(
                    logits,
                    targets,
                    reduction="none"
                )
                .sum(dim=1)
                .mean()
            )

            if training:

                loss.backward()

                torch.nn.utils.clip_grad_norm_(
                    model.parameters(), 5.0
                )

                optimizer.step()

        total_loss += loss.item() * len(worlds)

        total_examples += len(worlds)

    return total_loss / total_examples
def train_model(name, autoregressive, templates):

    torch.manual_seed(42)

    model = AutoregressiveWorldModel(
        hidden_dim=HIDDEN_DIM,
        autoregressive=autoregressive
    )

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=0.001
    )

    validation_dataset = create_dataset(
        templates,
        num_samples=2000,
        seed=9500
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False
    )

    observations, worlds = next(
        iter(validation_loader)
    )

    test_model(model, observations, worlds)

    print(f"\nTRAINING: {name}")

    print(
        "Trainable parameters:",
        sum(p.numel() for p in model.parameters())
    )

    history = {
        "train": [],
        "validation": []
    }

    best_loss = float("inf")

    best_state = None

    best_epoch = None

    for epoch in range(EPOCHS):

        training_dataset = create_dataset(
            templates,
            num_samples=TRAINING_EXAMPLES,
            seed=50000 + epoch
        )

        generator = torch.Generator().manual_seed(
            60000 + epoch
        )

        training_loader = DataLoader(
            training_dataset,
            batch_size=BATCH_SIZE,
            shuffle=True,
            generator=generator
        )

        train_loss = run_epoch(
            model,
            training_loader,
            optimizer
        )

        val_loss = run_epoch(
            model,
            validation_loader
        )

        history["train"].append(train_loss)

        history["validation"].append(val_loss)

        if val_loss < best_loss:

            best_loss = val_loss

            best_state = copy.deepcopy(
                model.state_dict()
            )

            best_epoch = epoch + 1

        print(
            f"Epoch {epoch + 1:02d}/{EPOCHS} | "
            f"Train NLL: {train_loss:.4f} | "
            f"Val NLL: {val_loss:.4f}"
        )

    model.load_state_dict(best_state)

    model.eval()

    test_model(model, observations, worlds)

    checkpoint_path = (
        PROJECT_ROOT
        / "checkpoints"
        / f"{name}_world_model.pt"
    )

    torch.save({
        "model_state_dict": model.state_dict(),
        "hidden_dim": HIDDEN_DIM,
        "autoregressive": autoregressive,
        "best_epoch": best_epoch,
        "validation_loss": best_loss
    }, checkpoint_path)

    print("Best epoch:", best_epoch)

    print("Checkpoint saved:", checkpoint_path)

    return model, history

@torch.no_grad()
def calculate_world_log_probabilities(
    model,
    observations,
    templates
):

    batch_size = len(observations)

    num_templates = len(templates)

    # Repeat sensory context for every candidate world
    expanded_observations = (
        observations.repeat_interleave(
            num_templates,
            dim=0
        )
    )

    # Evaluate every valid world
    expanded_worlds = templates.repeat(
        batch_size, 1, 1
    )

    logits = model(
        expanded_observations,
        expanded_worlds
    )

    targets = expanded_worlds.flatten(1)

    log_probabilities = (
        -F.binary_cross_entropy_with_logits(
            logits.double(),
            targets.double(),
            reduction="none"
        )
        .sum(dim=1)
    )

    return log_probabilities.reshape(
        batch_size,
        num_templates
    )

@torch.no_grad()
def evaluate_model(model, templates, dataset):

    model.eval()

    loader = DataLoader(
        dataset,
        batch_size=32,
        shuffle=False
    )

    records = []

    for observations, worlds in loader:

        matches = (
            worlds.flatten(1)[:, None, :]
            == templates.flatten(1)[None, :, :]
        ).all(dim=2)

        assert (matches.sum(dim=1) == 1).all()

        labels = matches.long().argmax(dim=1)

        _, posterior = bayesian_predict_world(
            observations,
            templates
        )

        conditioned = calculate_world_log_probabilities(
            model,
            observations,
            templates
        )

        unconditioned = (
            calculate_world_log_probabilities(
                model,
                torch.zeros_like(observations),
                templates
            )
        )

        with_metrics = calculate_structure_metrics(
            conditioned,
            labels,
            posterior
        )

        without_metrics = calculate_structure_metrics(
            unconditioned,
            labels,
            posterior
        )

        counts = observations[:, 0].sum(
            dim=(1, 2)
        )

        zero = counts == 0

        if zero.any():

            torch.testing.assert_close(
                conditioned[zero],
                unconditioned[zero]
            )

        for i in range(len(worlds)):

            record = {
                "episode": len(records),
                "observations": int(counts[i].item())
            }

            for name in with_metrics:

                record[f"with_{name}"] = (
                    with_metrics[name][i].item()
                )

                record[f"without_{name}"] = (
                    without_metrics[name][i].item()
                )

            records.append(record)

    summary = {}

    groups = {
        "All": lambda n: True,
        "0": lambda n: n == 0,
        "1-3": lambda n: 1 <= n <= 3,
        "4-7": lambda n: 4 <= n <= 7,
        "8-12": lambda n: 8 <= n <= 12
    }

    for group, selector in groups.items():

        selected = [
            record for record in records
            if selector(record["observations"])
        ]

        metrics = {
            key: sum(
                record[key] for record in selected
            ) / len(selected)

            for key in selected[0]
            if key not in ["episode", "observations"]
        }

        metrics["samples"] = len(selected)

        metrics["joint_evidence_benefit"] = (
            metrics["without_joint_nll"]
            - metrics["with_joint_nll"]
        )

        metrics["structural_evidence_benefit"] = (
            metrics["without_structural_penalty"]
            - metrics["with_structural_penalty"]
        )

        metrics["conditional_evidence_benefit"] = (
            metrics["without_conditional_nll"]
            - metrics["with_conditional_nll"]
        )

        summary[group] = metrics

    return summary, records

def load_cvae_reference():

    path = (
        PROJECT_ROOT
        / "results"
        / "generative"
        / "structure_audit.json"
    )

    with open(path) as file:

        audit = json.load(file)

    assert (
        audit["config"]["dataset_seed"]
        == DATASET_SEED
    )

    assert (
        audit["config"]["evaluation_examples"]
        == NUM_EXAMPLES
    )

    reference = {}

    for group, budgets in audit["summary"].items():

        result = budgets["4096"]

        metrics = {}

        for condition in ["with", "without"]:

            for key, value in result[condition].items():

                metrics[f"{condition}_{key}"] = value

        for key in [
            "joint_evidence_benefit",
            "structural_evidence_benefit",
            "conditional_evidence_benefit"
        ]:

            metrics[key] = result[key]

        reference[group] = metrics

    return reference

def visualize_comparison(
    results,
    histories,
    output_dir
):

    fig, axes = plt.subplots(
        2, 2,
        figsize=(14, 10),
        constrained_layout=True
    )

    # Training comparison
    for name, history in histories.items():

        axes[0, 0].plot(
            range(1, EPOCHS + 1),
            history["validation"],
            label=name
        )

    axes[0, 0].set_title("Validation World NLL")

    axes[0, 0].set_xlabel("Epoch")

    axes[0, 0].set_ylabel("NLL (nats)")

    axes[0, 0].legend()

    groups = ["0", "1-3", "4-7", "8-12"]

    # Structural coherence
    for name, summary in results.items():

        axes[0, 1].plot(
            groups,
            [
                summary[g]["with_valid_mass"]
                for g in groups
            ],
            marker="o",
            label=name
        )

    axes[0, 1].set_title("Valid World Probability")

    axes[0, 1].set_ylim(0, 1.05)

    axes[0, 1].legend()

    # Complete-world NLL decomposition
    names = list(results.keys())

    structural = [
        results[n]["All"]["with_structural_penalty"]
        for n in names
    ]

    conditional = [
        results[n]["All"]["with_conditional_nll"]
        for n in names
    ]

    axes[1, 0].bar(
        names,
        structural,
        label="Structural penalty"
    )

    axes[1, 0].bar(
        names,
        conditional,
        bottom=structural,
        label="Conditional inference"
    )

    bayesian = results["CVAE"]["All"][
        "with_bayesian_nll"
    ]

    axes[1, 0].axhline(
        bayesian,
        linestyle="--",
        color="black",
        label="Exact Bayesian"
    )

    axes[1, 0].set_title("World NLL Decomposition")

    axes[1, 0].set_ylabel("NLL (nats)")

    axes[1, 0].legend()

    # Agreement with exact inference
    for name, summary in results.items():

        axes[1, 1].plot(
            groups,
            [
                summary[g]["with_conditional_tv"]
                for g in groups
            ],
            marker="o",
            label=name
        )

    axes[1, 1].set_title(
        "Conditional Total Variation Distance"
    )

    axes[1, 1].set_ylim(0, 1.05)

    axes[1, 1].legend()

    for ax in axes.flatten():

        ax.grid(alpha=0.3)

    fig.suptitle(
        "Open-Sea-World-Model: Generative Architecture Comparison"
    )

    fig.savefig(
        output_dir / "autoregressive_comparison.png",
        dpi=200,
        bbox_inches="tight"
    )

@torch.no_grad()
def visualize_generation(models, dataset, output_dir):

    for observations, world in dataset:

        if 3 <= observations[0].sum().item() <= 6:

            break

    evidence = torch.full_like(
        world,
        float("nan")
    )

    mask = observations[0].bool()

    evidence[mask] = observations[1][mask]

    observations = observations.unsqueeze(0)

    fig, axes = plt.subplots(
        3, 8,
        figsize=(18, 7),
        constrained_layout=True
    )

    cmap = plt.get_cmap("Blues").copy()

    cmap.set_bad("lightgray")

    for ax in axes[0]:

        ax.axis("off")

    axes[0, 3].imshow(
        world.numpy(),
        cmap=cmap,
        vmin=0,
        vmax=1
    )

    axes[0, 3].set_title("Ground Truth")

    axes[0, 4].imshow(
        evidence.numpy(),
        cmap=cmap,
        vmin=0,
        vmax=1
    )

    axes[0, 4].set_title("Observed Evidence")

    for row, (name, model) in enumerate(
        models.items(),
        start=1
    ):

        torch.manual_seed(7200)

        samples = model.imagine(
            observations,
            num_samples=8
        )[0]

        for i, sample in enumerate(samples):

            ax = axes[row, i]

            ax.imshow(
                sample.numpy(),
                cmap=cmap,
                vmin=0,
                vmax=1
            )

            ax.set_title(
                f"{name} {i + 1}",
                fontsize=9
            )

            ax.axis("off")

    fig.suptitle(
        "Open-Sea-World-Model: Sampled Visual Hypotheses"
    )

    fig.savefig(
        output_dir / "autoregressive_imagination.png",
        dpi=200,
        bbox_inches="tight"
    )

def main():

    hypotheses = create_position_hypotheses()

    templates = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    dataset = create_dataset(
        templates,
        num_samples=NUM_EXAMPLES,
        seed=DATASET_SEED
    )

    results = {
        "CVAE": load_cvae_reference()
    }

    histories = {}

    models = {}

    all_records = {}

    configurations = [
        ("Factorized", "factorized", False),
        ("Autoregressive", "autoregressive", True)
    ]

    for name, filename, enabled in configurations:

        model, history = train_model(
            filename,
            enabled,
            templates
        )

        summary, records = evaluate_model(
            model,
            templates,
            dataset
        )

        models[name] = model

        histories[name] = history

        results[name] = summary

        all_records[name] = records

    print("\nGENERATIVE ARCHITECTURE COMPARISON")

    print("----------------------------------")

    for group in ["All", "0", "1-3", "4-7", "8-12"]:

        print(f"\nOBSERVATIONS: {group}")

        for name, summary in results.items():

            print(f"\n{name.upper()}")

            metrics = summary[group]

            for key in [
                "with_valid_mass",
                "with_joint_nll",
                "with_structural_penalty",
                "with_conditional_nll",
                "with_conditional_tv",
                "with_bayesian_nll",
                "joint_evidence_benefit",
                "structural_evidence_benefit",
                "conditional_evidence_benefit"
            ]:

                print(
                    f"{key}: {metrics[key]:.6f}"
                )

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
        output_dir / "autoregressive_comparison.json",
        "w"
    ) as file:

        json.dump({
            "config": {
                "epochs": EPOCHS,
                "hidden_dim": HIDDEN_DIM,
                "training_examples_per_epoch": TRAINING_EXAMPLES,
                "evaluation_examples": NUM_EXAMPLES,
                "evaluation_seed": DATASET_SEED,
                "training_seed": 42
            },
            "summary": results,
            "histories": histories,
            "records": all_records
        }, file, indent=4)

    visualize_comparison(
        results,
        histories,
        output_dir
    )

    visualize_generation(
        models,
        dataset,
        output_dir
    )

    print("\nResults saved to:", output_dir)

    plt.show()


if __name__ == "__main__":
    main()