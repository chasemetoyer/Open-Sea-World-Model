import copy
from pathlib import Path

import torch
import matplotlib.pyplot as plt

from independent_belief_model import IndependentBeliefModel

from recurrent_belief_model import RecurrentBeliefModel

from randomized_environment import create_position_hypotheses

from train_recurrent import (
    generate_training_episodes,
    run_recurrent_epoch,
    evaluate_revision
)

from belief_revision import load_model

from belief_intervention import (
    create_sensory_inputs,
    run_condition,
    print_results,
    extract_evidence,
    create_intervention_priors
)

def test_belief_independence(model, square_mask):

    actions, readings = create_sensory_inputs()

    for confidence in [0.75, 0.95]:

        square_prior, triangle_prior = (
            create_intervention_priors(
                square_mask,
                confidence,
                len(actions)
            )
        )

        square_delta = extract_evidence(
            model,
            square_prior,
            actions,
            readings
        )

        triangle_delta = extract_evidence(
            model,
            triangle_prior,
            actions,
            readings
        )

        torch.testing.assert_close(
            square_delta,
            triangle_delta,
            atol=1e-5,
            rtol=1e-5
        )

    print("Belief independence tests passed.")

def main():

    torch.manual_seed(42)

    # Preserve the previous initialization procedure
    frozen_model, hypothesis_names = load_model()

    hypotheses = create_position_hypotheses()

    worlds = torch.tensor(
        [hypotheses[name] for name in hypothesis_names],
        dtype=torch.float32
    )

    square_mask = torch.tensor([
        name[0] == "square"
        for name in hypothesis_names
    ])

    model = IndependentBeliefModel(
        num_hypotheses=len(worlds)
    )

    test_belief_independence(
        model, square_mask
    )

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=0.001
    )

    validation_episodes = generate_training_episodes(
        worlds,
        square_mask,
        num_episodes=2000,
        seed=9000
    )

    train_losses = []
    validation_losses = []

    best_loss = float("inf")
    best_state = None
    best_epoch = None

    print("\nBELIEF-INDEPENDENT TRAINING")
    print("---------------------------")

    for epoch in range(15):

        training_episodes = generate_training_episodes(
            worlds,
            square_mask,
            num_episodes=10000,
            seed=1000 + epoch
        )

        train_metrics = run_recurrent_epoch(
            model,
            training_episodes,
            optimizer=optimizer
        )

        val_metrics = run_recurrent_epoch(
            model,
            validation_episodes
        )

        train_losses.append(train_metrics["loss"])

        validation_losses.append(val_metrics["loss"])

        if val_metrics["loss"] < best_loss:

            best_loss = val_metrics["loss"]

            best_state = copy.deepcopy(
                model.state_dict()
            )

            best_epoch = epoch + 1

        print(
            f"Epoch {epoch + 1:02d}/15 | "
            f"Train NLL: {train_metrics['loss']:.4f} | "
            f"Val NLL: {val_metrics['loss']:.4f} | "
            f"Final NLL: {val_metrics['final_nll']:.4f}"
        )

    model.load_state_dict(best_state)

    model.eval()

    test_belief_independence(
        model, square_mask
    )

    project_root = Path(__file__).resolve().parent.parent

    checkpoint_dir = project_root / "checkpoints"

    checkpoint_dir.mkdir(exist_ok=True)

    checkpoint_path = (
        checkpoint_dir / "independent_belief_model.pt"
    )

    torch.save({
        "model_state_dict": model.state_dict(),
        "num_hypotheses": len(worlds),
        "hypothesis_names": hypothesis_names,
        "best_epoch": best_epoch,
        "validation_loss": best_loss
    }, checkpoint_path)

    print(f"\nBest epoch: {best_epoch}")

    print(f"Checkpoint saved: {checkpoint_path}")

    print("\nINDEPENDENT MODEL REVISION EVALUATION")

    histories = evaluate_revision(
        model,
        frozen_model,
        worlds,
        square_mask
    )

    print("\nINDEPENDENT MODEL CAUSAL AUDIT")

    actions, readings = create_sensory_inputs()

    for confidence in [0.75, 0.95]:

        results = run_condition(
            model,
            worlds,
            hypothesis_names,
            square_mask,
            actions,
            readings,
            confidence
        )

        print_results(results, confidence)

    compare_spatial_semantic(
        model,
        checkpoint_dir,
        worlds,
        hypothesis_names,
        square_mask
    )

    visualize_learning(
        train_losses,
        validation_losses
    )

    plt.show()
def measure_pair_strength(
    model,
    worlds,
    hypothesis_names,
    square_mask
):

    actions, readings = create_sensory_inputs()

    square_prior, triangle_prior = (
        create_intervention_priors(
            square_mask,
            confidence=0.95,
            num_inputs=len(actions)
        )
    )

    # Average evidence across both prior orientations
    square_delta = extract_evidence(
        model, square_prior, actions, readings
    )

    triangle_delta = extract_evidence(
        model, triangle_prior, actions, readings
    )

    delta = (square_delta + triangle_delta) / 2

    # Generate every unique hypothesis pair
    i, j = torch.triu_indices(
        len(worlds),
        len(worlds),
        offset=1
    )

    same_shape = square_mask[i] == square_mask[j]

    same_position = torch.tensor([
        hypothesis_names[a][1:] == hypothesis_names[b][1:]
        for a, b in zip(i.tolist(), j.tolist())
    ])

    worlds_flat = worlds.flatten(1)

    predicted_i = worlds_flat[i][:, actions].T

    predicted_j = worlds_flat[j][:, actions].T

    disagreement = predicted_i != predicted_j

    # Determine which hypothesis the reading supports
    supports_i = predicted_i == readings.unsqueeze(1)

    contrast = delta[:, i] - delta[:, j]

    strength = torch.where(
        supports_i,
        contrast,
        -contrast
    )

    categories = {
        "Semantic only": ~same_shape & same_position,

        "Spatial only": same_shape & ~same_position,

        "Combined": ~same_shape & ~same_position
    }

    results = {}

    for name, category in categories.items():

        selected = disagreement & category.unsqueeze(0)

        values = strength[selected]

        results[name] = values.mean().item()

        print(
            f"{name}: "
            f"{results[name]:.4f} nats | "
            f"Comparisons: {len(values)}"
        )

    return results

def compare_spatial_semantic(
    independent_model,
    checkpoint_dir,
    worlds,
    hypothesis_names,
    square_mask
):

    checkpoint = torch.load(
        checkpoint_dir / "recurrent_belief_model.pt",
        map_location="cpu",
        weights_only=True
    )

    assert checkpoint["hypothesis_names"] == hypothesis_names

    recurrent_model = RecurrentBeliefModel(
        num_hypotheses=len(worlds)
    )

    recurrent_model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    recurrent_model.eval()
    independent_model.eval()

    print("\nSPATIAL VS. SEMANTIC EVIDENCE")
    print("----------------------------")

    print("\nOriginal recurrent model")

    recurrent_results = measure_pair_strength(
        recurrent_model,
        worlds,
        hypothesis_names,
        square_mask
    )

    print("\nBelief-independent model")

    independent_results = measure_pair_strength(
        independent_model,
        worlds,
        hypothesis_names,
        square_mask
    )

    categories = list(recurrent_results.keys())

    x = torch.arange(len(categories)).numpy()

    plt.figure(figsize=(10, 6))

    plt.bar(
        x - 0.18,
        list(recurrent_results.values()),
        width=0.36,
        label="Belief-dependent"
    )

    plt.bar(
        x + 0.18,
        list(independent_results.values()),
        width=0.36,
        label="Belief-independent"
    )

    plt.axhline(
        2.944438979,
        linestyle="--",
        color="gray",
        label="Exact Bayesian"
    )

    plt.xticks(x, categories)

    plt.ylabel("Mean evidence strength (nats)")

    plt.title("Spatial vs. Semantic Evidence Processing")

    plt.legend()
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

def visualize_learning(
    train_losses,
    validation_losses
):

    original_validation = [
        3.7000, 3.6991, 3.6639,
        3.4639, 3.1816, 3.0545,
        3.0150, 2.9749, 2.9218,
        2.8928, 2.8522, 2.8207,
        2.7827, 2.7507, 2.7272
    ]

    epochs = range(
        1, len(train_losses) + 1
    )

    plt.figure(figsize=(10, 6))

    plt.plot(
        epochs,
        original_validation,
        marker="o",
        label="Belief-dependent validation"
    )

    plt.plot(
        epochs,
        validation_losses,
        marker="o",
        label="Belief-independent validation"
    )

    plt.plot(
        epochs,
        train_losses,
        linestyle="--",
        label="Belief-independent training"
    )

    plt.xlabel("Epoch")
    plt.ylabel("Sequence-averaged NLL")

    plt.title(
        "Belief-Dependent vs. Independent Learning"
    )

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

if __name__ == "__main__":
    main()