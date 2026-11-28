import random
import math

from environment import get_noisy_observation
from memory import create_memory, update_memory
from hypotheses import predict_observations
from inference import update_beliefs
from information import calculate_entropy
from agent import select_action
from randomized_environment import (WORLD_SIZE, create_world, create_position_hypotheses, create_position_beliefs, calculate_shape_beliefs)

def calculate_occupancy_map(hypotheses, beliefs):
    '''
    Calculates the occupancy map for the given hypotheses and beliefs.
    '''
    occupancy = []

    for row in range(WORLD_SIZE):
        row_probabilities = []

        for column in range(WORLD_SIZE):
            probability = 0.0
            for hypothesis in hypotheses:
                representation = hypotheses[hypothesis]
                predicted_value = representation[row][column]
                weight = beliefs[hypothesis]
                probability += weight * predicted_value
            row_probabilities.append(probability)
        occupancy.append(row_probabilities)

    return occupancy

def get_most_likely_hypothesis(beliefs):
    '''
    Gets the most likely hypothesis and its confidence from the given beliefs.
    '''
    best_hypothesis = max(beliefs, key=beliefs.get) #we instruct python to compare the probability associated with each dictionary key rather than comparing the keys themselves
    confidence = beliefs[best_hypothesis]
    return best_hypothesis, confidence


def main():
    """
    Main function to run the spatial experiment. This function creates the environment, hypotheses, beliefs, and runs the experiment. It then visualizes the results.
    """
    # Ground truth for this controlled experiment
    true_hypothesis = ("triangle", 2, 3)
    environment = create_world(*true_hypothesis)
    hypotheses = create_position_hypotheses()

    memory = create_memory(WORLD_SIZE, WORLD_SIZE)

    beliefs = create_position_beliefs(hypotheses, preferred_shape="square", confidence=0.95) #this creates a dictionary of beliefs for each hypothesis, with the key being the hypothesis and the value being the belief probability

    sensor_rng = random.Random(42)

    error_rate = 0.05

    observation_budget = 12

    occupancy_history = [
        calculate_occupancy_map(
            hypotheses, beliefs
        )
    ]

    shape_history = [
        calculate_shape_beliefs(beliefs)
    ]

    true_confidence_history = [
        beliefs[true_hypothesis]
    ]

    entropy_history = [
        calculate_entropy(beliefs)
    ]

    action_history = []

    print("Ground truth:", true_hypothesis)
    print("Number of hypotheses:", len(hypotheses))
    print("Initial shape beliefs:", shape_history[0])
    print(f"Initial entropy: {entropy_history[0]:.4f} bits")

    for step in range(observation_budget):

        # Select the most informative action
        action, expected_gain = select_action(
            hypotheses,
            beliefs,
            memory,
            error_rate
        )

        if action is None:
            break

        row, column = action

        action_history.append(action)

        # Predict what each hypothesis implies
        predictions = predict_observations(
            hypotheses, row, column
        )

        # Obtain sensory evidence
        observation = get_noisy_observation(
            environment,
            row,
            column,
            error_rate,
            sensor_rng
        )

        # Store perceived reality
        memory = update_memory(
            memory,
            row,
            column,
            observation
        )

        # Revise all 50 hypotheses
        beliefs = update_beliefs(
            beliefs,
            predictions,
            observation,
            error_rate
        )

        # Calculate shape-level probabilities
        shape_beliefs = calculate_shape_beliefs(
            beliefs
        )

        # Find the most probable complete world
        best_hypothesis, confidence = (
            get_most_likely_hypothesis(beliefs)
        )

        # Construct the inferred occupancy map
        occupancy = calculate_occupancy_map(
            hypotheses, beliefs
        )

        # Record experimental measurements
        occupancy_history.append(occupancy)

        shape_history.append(shape_beliefs)

        true_confidence_history.append(
            beliefs[true_hypothesis]
        )

        entropy_history.append(
            calculate_entropy(beliefs)
        )

        # Verify probability normalization
        assert math.isclose(
            sum(beliefs.values()), 1.0
        )

        print(f"\nObservation step: {step + 1}")

        print("Selected action:", action)

        print(
            f"Expected gain: "
            f"{expected_gain:.4f} bits"
        )

        print("Observation:", observation)

        print(
            f"Square belief: "
            f"{shape_beliefs['square']:.2%}"
        )

        print(
            f"Triangle belief: "
            f"{shape_beliefs['triangle']:.2%}"
        )

        print("Most likely world:", best_hypothesis)

        print(f"MAP confidence: {confidence:.2%}")

        print(
            f"True world confidence: "
            f"{beliefs[true_hypothesis]:.2%}"
        )

        print(
            f"Joint entropy: "
            f"{entropy_history[-1]:.4f} bits"
        )

    print("\nFINAL RESULTS")
    print("-------------")

    print("Actual world:", true_hypothesis)

    best_hypothesis, confidence = (
        get_most_likely_hypothesis(beliefs)
    )

    print("Inferred world:", best_hypothesis)

    print(f"Inferred world confidence: {confidence:.2%}")

    print(
        f"Correct shape confidence: "
        f"{shape_history[-1]['triangle']:.2%}"
    )

    print(
        f"Correct world confidence: "
        f"{beliefs[true_hypothesis]:.2%}"
    )

    print("Exact world correct:",
          best_hypothesis == true_hypothesis)

    print("Total observations:", len(action_history))

    assert len(action_history) == len(set(action_history))

    print("\nFinal occupancy probability map:")

    for row in occupancy_history[-1]:

        print(" ".join(
            f"{probability:.2f}"
            for probability in row
        ))

    visualize_results(
        environment,
        occupancy_history,
        shape_history,
        true_confidence_history,
        entropy_history,
        action_history
    )

def visualize_results(environment, occupancy_history, shape_history, true_confidence_history, entropy_history, action_history):
    import matplotlib.pyplot as plt

    # Occupancy map visualization
    fig, axes = plt.subplots(
        2, 3, figsize=(15,9),
        constrained_layout=True
    )

    axes = axes.flatten()

    #Ground truth visualization
    axes[0].imshow(environment, cmap="Blues", vmin=0, vmax=1)

    axes[0].set_title("Ground Truth")

    # Visualize belief evolution
    final_step = len(occupancy_history) - 1

    snapshot_steps = [
        0,
        final_step // 3,
        2 * final_step // 3,
        final_step
    ]

    for i in range(len(snapshot_steps)):
        step = snapshot_steps[i]
        ax = axes[i + 1]
        image = ax.imshow(occupancy_history[step], cmap="Blues", vmin=0, vmax=1)
        ax.set_title(f"Occupancy After {step} Observations")

    # Overlay previously selected actions
    for row, column in action_history[:step]:

        ax.scatter(
            column,
            row,
            facecolors="none",
            edgecolors="red",
            s=100
        )
    
    # Plot semantic and spatial confidence
    steps = range(len(shape_history))

    square_history = [
        beliefs["square"]
        for beliefs in shape_history]
    triangle_history = [
        beliefs["triangle"]
        for beliefs in shape_history]

    axes[5].plot(
        steps,
        square_history,
        label="Square"
    )
    axes[5].plot(
        steps,
        triangle_history,
        label="Triangle"
    )

    axes[5].plot(
        steps,
        true_confidence_history,
        linestyle="--",
        label="Exact true world"
    )

    axes[5].set_title("Belief Evolution")

    axes[5].set_xlabel("Observation Step")

    axes[5].set_ylabel("Probability")

    axes[5].set_ylim(0, 1.05)

    axes[5].legend()

    axes[5].grid(alpha=0.3)

    fig.colorbar(
        image,
        ax=list(axes[:5]),
        label="Occupancy Probability"
    )

    fig.suptitle(
        "Open-Sea-World-Model: Spatial Active Perception"
    )

    # Separate uncertainty visualization
    plt.figure(figsize=(9, 5))

    plt.plot(
        range(len(entropy_history)),
        entropy_history,
        marker="o"
    )

    plt.title("Joint Hypothesis Entropy")

    plt.xlabel("Observation Step")

    plt.ylabel("Entropy (bits)")

    plt.grid(alpha=0.3)

    plt.tight_layout()

    plt.show()

if __name__ == "__main__":
    main()