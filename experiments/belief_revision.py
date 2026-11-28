from pathlib import Path

import torch
import matplotlib.pyplot as plt

from hypothesis_model import HypothesisModel

from randomized_environment import (
    WORLD_SIZE,
    create_position_hypotheses
)
from bayesian_predictor import bayesian_predict_world

def load_model():

    project_root = Path(
        __file__
    ).resolve().parent.parent

    checkpoint_path = (
        project_root
        / "checkpoints"
        / "hypothesis_model.pt"
    )

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True
    )

    model = HypothesisModel(
        num_hypotheses=checkpoint["num_hypotheses"],
        latent_dim=checkpoint["latent_dim"]
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.eval()

    return model, checkpoint["hypothesis_names"]

def create_priors(labels, square_mask):

    true_is_square = square_mask[labels]

    same_shape = (
        square_mask.unsqueeze(0)
        == true_is_square.unsqueeze(1)
    )

    num_episodes = len(labels)
    num_hypotheses = len(square_mask)

    neutral_prior = torch.full(
        (num_episodes, num_hypotheses),
        1.0 / num_hypotheses
    )

    incorrect_prior = torch.where(
        same_shape,
        0.05 / 25,
        0.95 / 25
    )

    correct_prior = torch.where(
        same_shape,
        0.95 / 25,
        0.05 / 25
    )

    return {
        "Incorrect": incorrect_prior,
        "Neutral": neutral_prior,
        "Correct": correct_prior
    }

def neural_revision(
    model,
    observations,
    prior,
    empty_logits
):

    current_logits = model(observations)

    evidence_logits = (
        current_logits - empty_logits
    )

    revised_logits = (
        torch.log(prior) + evidence_logits
    )

    beliefs = torch.softmax(
        revised_logits,
        dim=1
    )

    return beliefs

def bayesian_revision(
    uniform_posterior,
    prior
):

    weighted_posterior = (
        uniform_posterior * prior
    )

    beliefs = (
        weighted_posterior
        / weighted_posterior.sum(
            dim=1,
            keepdim=True
        )
    )

    return beliefs

def true_shape_probability(
    beliefs,
    labels,
    square_mask
):

    true_is_square = square_mask[labels]

    matching_shape = (
        square_mask.unsqueeze(0)
        == true_is_square.unsqueeze(1)
    )

    probabilities = (
        beliefs * matching_shape
    ).sum(dim=1)

    return probabilities    

def generate_episodes(
    worlds,
    num_episodes=1000,
    observation_budget=12,
    error_rate=0.05,
    seed=20261128
):

    generator = torch.Generator().manual_seed(
        seed
    )

    num_cells = WORLD_SIZE ** 2

    # Randomly select actual worlds
    labels = torch.randint(
        len(worlds),
        (num_episodes,),
        generator=generator
    )

    actual_worlds = worlds[labels].reshape(
        num_episodes,
        num_cells
    )

    # Random observation order
    random_scores = torch.rand(
        num_episodes,
        num_cells,
        generator=generator
    )

    locations = random_scores.argsort(
        dim=1
    )[:, :observation_budget]

    # Obtain clean observations
    clean_readings = actual_worlds.gather(
        1, locations
    )

    # Generate sensor corruption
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

    return labels, locations, noisy_readings

def run_experiment(model, worlds, square_mask):

    num_episodes = 1000
    observation_budget = 12

    labels, locations, readings = generate_episodes(
        worlds,
        num_episodes=num_episodes,
        observation_budget=observation_budget
    )

    priors = create_priors(
        labels, square_mask
    )

    # Initialize empty sensory memory
    observations = torch.zeros(
        num_episodes,
        2,
        WORLD_SIZE,
        WORLD_SIZE
    )

    histories = {
        condition: {
            "Neural": [],
            "Bayesian": []
        }
        for condition in priors
    }

    episode_indices = torch.arange(
        num_episodes
    )

    with torch.no_grad():

        empty_logits = model(observations)

        for step in range(observation_budget + 1):

            # Add a new sensory observation
            if step > 0:

                cell = locations[:, step - 1]

                rows = cell // WORLD_SIZE
                columns = cell % WORLD_SIZE

                observations[
                    episode_indices,
                    0,
                    rows,
                    columns
                ] = 1.0

                observations[
                    episode_indices,
                    1,
                    rows,
                    columns
                ] = readings[:, step - 1]

            # Exact inference under uniform prior
            _, uniform_posterior = (
                bayesian_predict_world(
                    observations,
                    worlds
                )
            )

            # Evaluate all initial belief conditions
            for condition, prior in priors.items():

                neural = neural_revision(
                    model,
                    observations,
                    prior,
                    empty_logits
                )

                bayesian = bayesian_revision(
                    uniform_posterior,
                    prior
                )

                # Verify normalized distributions
                torch.testing.assert_close(
                    neural.sum(dim=1),
                    torch.ones(num_episodes)
                )

                torch.testing.assert_close(
                    bayesian.sum(dim=1),
                    torch.ones(num_episodes)
                )

                # Verify initial belief manipulation
                if step == 0:

                    torch.testing.assert_close(
                        neural, prior
                    )

                    torch.testing.assert_close(
                        bayesian, prior
                    )

                neural_confidence = (
                    true_shape_probability(
                        neural,
                        labels,
                        square_mask
                    )
                )

                bayesian_confidence = (
                    true_shape_probability(
                        bayesian,
                        labels,
                        square_mask
                    )
                )

                histories[condition]["Neural"].append(
                    neural_confidence
                )

                histories[condition]["Bayesian"].append(
                    bayesian_confidence
                )

    # Convert histories into tensors
    for condition in histories:

        for system in histories[condition]:

            histories[condition][system] = (
                torch.stack(
                    histories[condition][system],
                    dim=1
                )
            )

    return histories

def calculate_recovery(history):

    threshold = 0.5 + 1e-6

    recovered = history > threshold

    num_steps = history.shape[1]

    # Identify when recovery first occurs
    steps = torch.arange(
        num_steps
    ).unsqueeze(0).expand_as(history)

    recovery_times = torch.where(
        recovered,
        steps,
        num_steps
    )

    first_recovery = recovery_times.min(
        dim=1
    ).values

    ever_recovered = recovered.any(
        dim=1
    )

    final_correct = recovered[:, -1]

    return {
        "recovery_rate": (
            ever_recovered.float().mean().item()
        ),

        "final_correct": (
            final_correct.float().mean().item()
        ),

        "mean_final_confidence": (
            history[:, -1].mean().item()
        ),

        "restricted_latency": (
            first_recovery.float().mean().item()
        )
    }

def visualize_results(histories):

    fig, axes = plt.subplots(
        1, 3,
        figsize=(16, 5),
        constrained_layout=True
    )

    for ax, condition in zip(
        axes,
        ["Incorrect", "Neutral", "Correct"]
    ):

        for system in ["Neural", "Bayesian"]:

            history = histories[condition][system]

            mean_confidence = history.mean(
                dim=0
            )

            ax.plot(
                range(history.shape[1]),
                mean_confidence.numpy(),
                marker="o",
                label=system
            )

        ax.axhline(
            0.5,
            linestyle="--",
            color="gray"
        )

        ax.set_title(
            f"{condition} Initial Prior"
        )

        ax.set_xlabel("Observation Step")

        ax.set_ylabel(
            "Mean Correct Shape Probability"
        )

        ax.set_ylim(0, 1.05)

        ax.legend()
        ax.grid(alpha=0.3)

    fig.suptitle(
        "Open-Sea-World-Model: Belief Revision"
    )

    # Recovery curves for incorrect priors
    plt.figure(figsize=(9, 5))

    for system in ["Neural", "Bayesian"]:

        history = histories["Incorrect"][system]

        recovered = (
            history > 0.5 + 1e-6
        ).float()

        cumulative_recovery = torch.cummax(
            recovered,
            dim=1
        ).values

        recovery_rate = (
            cumulative_recovery.mean(dim=0)
        )

        plt.plot(
            range(history.shape[1]),
            recovery_rate.numpy(),
            marker="o",
            label=system
        )

    plt.title(
        "Recovery From Incorrect Initial Beliefs"
    )

    plt.xlabel("Observation Step")
    plt.ylabel("Fraction of Episodes Recovered")

    plt.ylim(0, 1.05)

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    # Inspect one paired episode
    plt.figure(figsize=(9, 5))

    for system in ["Neural", "Bayesian"]:

        history = histories["Incorrect"][system][0]

        plt.plot(
            range(len(history)),
            history.numpy(),
            marker="o",
            label=system
        )

    plt.axhline(
        0.5,
        linestyle="--",
        color="gray"
    )

    plt.title("Individual Belief Trajectory")

    plt.xlabel("Observation Step")
    plt.ylabel("Correct Shape Probability")
    plt.ylim(0, 1.05)

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.show()

def main():

    model, hypothesis_names = load_model()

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

    print("NEURAL BELIEF REVISION EXPERIMENT")
    print("--------------------------------")

    histories = run_experiment(
        model,
        worlds,
        square_mask
    )

    print("Probability normalization tests passed.")
    print("Initial prior tests passed.")

    for condition in histories:

        print(f"\n{condition.upper()} PRIOR")
        print("--------------------")

        for system, history in histories[condition].items():

            metrics = calculate_recovery(
                history
            )

            print(f"\n{system}")

            print(
                f"Initial correct confidence: "
                f"{history[:, 0].mean().item():.2%}"
            )

            print(
                f"Final correct confidence: "
                f"{metrics['mean_final_confidence']:.2%}"
            )

            print(
                f"Final shape accuracy: "
                f"{metrics['final_correct']:.2%}"
            )

            if condition == "Incorrect":

                print(
                    f"Recovery rate: "
                    f"{metrics['recovery_rate']:.2%}"
                )

                print(
                    f"Restricted recovery latency: "
                    f"{metrics['restricted_latency']:.4f}"
                )

    neural_metrics = calculate_recovery(
        histories["Incorrect"]["Neural"]
    )

    bayesian_metrics = calculate_recovery(
        histories["Incorrect"]["Bayesian"]
    )

    excess_latency = (
        neural_metrics["restricted_latency"]
        - bayesian_metrics["restricted_latency"]
    )

    print("\nNEURAL-BAYESIAN RECOVERY GAP")
    print("-----------------------------")

    print(
        f"Excess neural recovery latency: "
        f"{excess_latency:+.4f} steps"
    )

    visualize_results(histories)


if __name__ == "__main__":
    main()