import copy
import math
from pathlib import Path

import torch
import torch.nn.functional as F
import matplotlib.pyplot as plt

from recurrent_belief_model import RecurrentBeliefModel

from randomized_environment import (
    WORLD_SIZE,
    create_position_hypotheses
)

from belief_revision import (
    load_model,
    create_priors,
    generate_episodes,
    neural_revision,
    true_shape_probability,
    calculate_recovery,
    bayesian_revision
)

from bayesian_predictor import bayesian_predict_world

def generate_training_episodes(
    worlds,
    square_mask,
    num_episodes,
    observation_budget=12,
    error_rate=0.05,
    seed=42
):

    generator = torch.Generator().manual_seed(seed)

    num_cells = WORLD_SIZE ** 2

    # Randomly select a preferred shape
    preferred_square = torch.randint(
        0, 2,
        (num_episodes,),
        generator=generator
    ).bool()

    # Randomly select prior confidence
    confidence_levels = torch.tensor(
        [0.50, 0.75, 0.95]
    )

    confidence_indices = torch.randint(
        0, 3,
        (num_episodes,),
        generator=generator
    )

    confidence = confidence_levels[
        confidence_indices
    ]

    preferred_mask = (
        square_mask.unsqueeze(0)
        == preferred_square.unsqueeze(1)
    )

    # Construct calibrated initial priors
    priors = torch.where(
        preferred_mask,
        confidence.unsqueeze(1) / 25,
        (1 - confidence.unsqueeze(1)) / 25
    )

    # Sample reality FROM the prior
    labels = torch.multinomial(
        priors,
        num_samples=1,
        generator=generator
    ).squeeze(1)

    actual_worlds = worlds[labels].reshape(
        num_episodes, num_cells
    )

    # Random observation sequence
    locations = torch.rand(
        num_episodes,
        num_cells,
        generator=generator
    ).argsort(dim=1)[:, :observation_budget]

    clean_readings = actual_worlds.gather(
        1, locations
    )

    sensor_errors = torch.rand(
        num_episodes,
        observation_budget,
        generator=generator
    ) < error_rate

    noisy_readings = torch.where(
        sensor_errors,
        1.0 - clean_readings,
        clean_readings
    )

    return (
        priors,
        labels,
        locations,
        noisy_readings
    )

def run_recurrent_epoch(
    model,
    episodes,
    batch_size=128,
    optimizer=None
):

    training = optimizer is not None

    model.train(training)

    priors, labels, locations, readings = episodes

    num_episodes = len(labels)

    num_steps = locations.shape[1]

    total_loss = 0.0

    total_final_loss = 0.0

    for start in range(
        0, num_episodes, batch_size
    ):

        end = start + batch_size

        batch_priors = priors[start:end]

        batch_labels = labels[start:end]

        batch_locations = locations[start:end]

        batch_readings = readings[start:end]

        if training:
            optimizer.zero_grad()

        with torch.set_grad_enabled(training):

            # Initialize internal belief state
            log_beliefs = batch_priors.log()

            step_losses = []

            for step in range(num_steps):

                # Carry beliefs forward through time
                log_beliefs = model(
                    log_beliefs,
                    batch_locations[:, step],
                    batch_readings[:, step]
                )

                # Supervise the belief at each step
                step_loss = F.nll_loss(
                    log_beliefs,
                    batch_labels
                )

                step_losses.append(step_loss)

            loss = torch.stack(
                step_losses
            ).mean()

            if training:

                loss.backward()

                torch.nn.utils.clip_grad_norm_(
                    model.parameters(), 1.0
                )

                optimizer.step()

        size = len(batch_labels)

        total_loss += loss.item() * size

        total_final_loss += (
            step_losses[-1].item() * size
        )

    return {
        "loss": total_loss / num_episodes,
        "final_nll": (
            total_final_loss / num_episodes
        )
    }


def exact_transition(
    log_beliefs,
    actions,
    readings,
    worlds,
    error_rate=0.05
):

    worlds_flat = worlds.flatten(1)

    expected_readings = (
        worlds_flat[:, actions].T
    )

    matches = (
        expected_readings
        == readings.unsqueeze(1)
    ).float()

    log_likelihood = (
        matches * math.log(1 - error_rate)
        + (1 - matches) * math.log(error_rate)
    )

    return F.log_softmax(
        log_beliefs + log_likelihood,
        dim=1
    )

def evaluate_revision(
    recurrent_model,
    frozen_model,
    worlds,
    square_mask
):

    num_episodes = 1000
    observation_budget = 12

    # Same experimental seed as Stage 4.8A
    labels, locations, readings = generate_episodes(
        worlds,
        num_episodes=num_episodes,
        observation_budget=observation_budget,
        seed=20261128
    )

    priors = create_priors(
        labels, square_mask
    )

    # Add a moderately incorrect prior
    true_is_square = square_mask[labels]

    same_shape = (
        square_mask.unsqueeze(0)
        == true_is_square.unsqueeze(1)
    )

    priors["Incorrect 75%"] = torch.where(
        same_shape,
        0.25 / 25,
        0.75 / 25
    )

    histories = {}

    recurrent_model.eval()
    frozen_model.eval()

    indices = torch.arange(num_episodes)

    with torch.no_grad():

        for condition, prior in priors.items():

            observations = torch.zeros(
                num_episodes,
                2,
                WORLD_SIZE,
                WORLD_SIZE
            )

            empty_logits = frozen_model(
                observations
            )

            neural_log = prior.log()

            bayesian_log = prior.log()

            initial_confidence = (
                true_shape_probability(
                    prior,
                    labels,
                    square_mask
                )
            )

            trajectories = {
                "Frozen": [initial_confidence],
                "Recurrent": [initial_confidence],
                "Bayesian": [initial_confidence]
            }

            for step in range(observation_budget):

                actions = locations[:, step]

                sensor_values = readings[:, step]

                rows = actions // WORLD_SIZE
                columns = actions % WORLD_SIZE

                # Update accumulated sensory history
                observations[
                    indices, 0, rows, columns
                ] = 1.0

                observations[
                    indices, 1, rows, columns
                ] = sensor_values

                # Frozen inference
                frozen_beliefs = neural_revision(
                    frozen_model,
                    observations,
                    prior,
                    empty_logits
                )

                # Learned recurrent inference
                neural_log = recurrent_model(
                    neural_log,
                    actions,
                    sensor_values
                )

                # Exact recurrent Bayesian inference
                bayesian_log = exact_transition(
                    bayesian_log,
                    actions,
                    sensor_values,
                    worlds
                )

                distributions = {
                    "Frozen": frozen_beliefs,
                    "Recurrent": neural_log.exp(),
                    "Bayesian": bayesian_log.exp()
                }

                for name, beliefs in distributions.items():

                    torch.testing.assert_close(
                        beliefs.sum(dim=1),
                        torch.ones(num_episodes)
                    )

                    confidence = (
                        true_shape_probability(
                            beliefs,
                            labels,
                            square_mask
                        )
                    )

                    trajectories[name].append(
                        confidence
                    )

            # Verify exact transition implementation
            _, uniform_posterior = (
                bayesian_predict_world(
                    observations, worlds
                )
            )

            reference = bayesian_revision(
                uniform_posterior,
                prior
            )

            torch.testing.assert_close(
                bayesian_log.exp(),
                reference,
                atol=1e-5,
                rtol=1e-4
            )

            histories[condition] = {
                name: torch.stack(values, dim=1)
                for name, values in trajectories.items()
            }

            print(f"\n{condition.upper()} PRIOR")
            print("------------------------")

            for name, history in histories[condition].items():

                metrics = calculate_recovery(
                    history
                )

                print(f"\n{name}")

                print(
                    f"Final correct confidence: "
                    f"{metrics['mean_final_confidence']:.2%}"
                )

                print(
                    f"Final shape accuracy: "
                    f"{metrics['final_correct']:.2%}"
                )

                if condition.startswith("Incorrect"):

                    print(
                        f"Recovery rate: "
                        f"{metrics['recovery_rate']:.2%}"
                    )

                    print(
                        f"Restricted recovery latency: "
                        f"{metrics['restricted_latency']:.4f}"
                    )

            # Compare complete final belief distributions
            print("\nFINAL JOINT BELIEF METRICS")

            for name, beliefs in distributions.items():

                joint_nll = F.nll_loss(
                    beliefs.clamp_min(1e-12).log(),
                    labels
                ).item()

                kl = F.kl_div(
                    beliefs.clamp_min(1e-12).log(),
                    bayesian_log.exp(),
                    reduction="batchmean"
                ).item()

                print(
                    f"{name}: "
                    f"Joint NLL = {joint_nll:.4f} | "
                    f"KL from Bayesian = {kl:.4f}"
                )

    return histories

def visualize_results(
    train_losses,
    validation_losses,
    histories
):

    # Training curves
    plt.figure(figsize=(9, 5))

    epochs = range(
        1, len(train_losses) + 1
    )

    plt.plot(
        epochs,
        train_losses,
        marker="o",
        label="Training NLL"
    )

    plt.plot(
        epochs,
        validation_losses,
        marker="o",
        label="Validation NLL"
    )

    plt.title("Recurrent Belief Learning")

    plt.xlabel("Epoch")
    plt.ylabel("Sequence-Averaged NLL")

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    # Mean belief trajectories
    fig, axes = plt.subplots(
        2, 2,
        figsize=(13, 9),
        constrained_layout=True
    )

    conditions = [
        "Incorrect",
        "Incorrect 75%",
        "Neutral",
        "Correct"
    ]

    for ax, condition in zip(
        axes.flatten(), conditions
    ):

        for name, history in histories[condition].items():

            ax.plot(
                range(history.shape[1]),
                history.mean(dim=0).numpy(),
                marker="o",
                label=name
            )

        ax.axhline(
            0.5,
            linestyle="--",
            color="gray"
        )

        ax.set_title(f"{condition} Initial Prior")

        ax.set_xlabel("Observation Step")

        ax.set_ylabel(
            "Mean Correct Shape Probability"
        )

        ax.set_ylim(0, 1.05)

        ax.legend()
        ax.grid(alpha=0.3)

    fig.suptitle(
        "Frozen vs. Recurrent vs. Bayesian Inference"
    )

    # Recovery comparison
    fig, axes = plt.subplots(
        1, 2,
        figsize=(13, 5),
        constrained_layout=True
    )

    for ax, condition in zip(
        axes,
        ["Incorrect", "Incorrect 75%"]
    ):

        for name, history in histories[condition].items():

            recovered = (
                history > 0.5 + 1e-6
            ).float()

            cumulative = torch.cummax(
                recovered,
                dim=1
            ).values.mean(dim=0)

            ax.plot(
                range(history.shape[1]),
                cumulative.numpy(),
                marker="o",
                label=name
            )

        ax.set_title(f"Recovery: {condition} Prior")

        ax.set_xlabel("Observation Step")
        ax.set_ylabel("Fraction Recovered")

        ax.set_ylim(0, 1.05)

        ax.legend()
        ax.grid(alpha=0.3)

    plt.show()

def main():

    torch.manual_seed(42)

    # Keep hypothesis ordering identical
    frozen_model, hypothesis_names = load_model()

    hypotheses = create_position_hypotheses()

    worlds = torch.tensor(
        [
            hypotheses[name]
            for name in hypothesis_names
        ],
        dtype=torch.float32
    )

    square_mask = torch.tensor([
        name[0] == "square"
        for name in hypothesis_names
    ])

    model = RecurrentBeliefModel(
        num_hypotheses=len(worlds)
    )

    # Verify the initial residual identity
    initial = torch.full(
        (4, len(worlds)),
        1.0 / len(worlds)
    ).log()

    with torch.no_grad():

        output = model(
            initial,
            torch.tensor([0, 1, 2, 3]),
            torch.tensor([0., 1., 0., 1.])
        )

    torch.testing.assert_close(
        output,
        initial
    )

    print("Recurrent model identity test passed.")

    parameter_count = sum(
        p.numel()
        for p in model.parameters()
        if p.requires_grad
    )

    print("Trainable parameters:", parameter_count)

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=0.001
    )

    validation_episodes = (
        generate_training_episodes(
            worlds,
            square_mask,
            num_episodes=2000,
            seed=9000
        )
    )

    train_losses = []

    validation_losses = []

    best_loss = float("inf")

    best_state = None

    best_epoch = None

    num_epochs = 15

    print("\nRECURRENT BELIEF TRAINING")
    print("--------------------------")

    for epoch in range(num_epochs):

        training_episodes = (
            generate_training_episodes(
                worlds,
                square_mask,
                num_episodes=10000,
                seed=1000 + epoch
            )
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

        train_losses.append(
            train_metrics["loss"]
        )

        validation_losses.append(
            val_metrics["loss"]
        )

        if val_metrics["loss"] < best_loss:

            best_loss = val_metrics["loss"]

            best_state = copy.deepcopy(
                model.state_dict()
            )

            best_epoch = epoch + 1

        print(
            f"Epoch {epoch + 1:02d}/{num_epochs} | "
            f"Train NLL: {train_metrics['loss']:.4f} | "
            f"Val NLL: {val_metrics['loss']:.4f} | "
            f"Final NLL: {val_metrics['final_nll']:.4f}"
        )

    model.load_state_dict(best_state)

    project_root = (
        Path(__file__).resolve().parent.parent
    )

    checkpoint_dir = project_root / "checkpoints"

    checkpoint_dir.mkdir(exist_ok=True)

    checkpoint_path = (
        checkpoint_dir / "recurrent_belief_model.pt"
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

    print("\nBELIEF REVISION EVALUATION")
    print("---------------------------")

    histories = evaluate_revision(
        model,
        frozen_model,
        worlds,
        square_mask
    )

    visualize_results(
        train_losses,
        validation_losses,
        histories
    )


if __name__ == "__main__":
    main()