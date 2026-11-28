import random

from environment import (
    TRIANGLE,
    get_observation,
    get_noisy_observation
)
from memory import create_memory, update_memory
from hypotheses import (
    create_hypotheses,
    predict_observations
)
from inference import update_beliefs
from information import calculate_entropy


def main():
    environment = TRIANGLE

    memory = create_memory(7, 7)

    hypotheses = create_hypotheses()

    rng = random.Random(42)

    error_rate = 0.05

    beliefs = {
        "square": 0.95,
        "triangle": 0.05
    }

    observation_locations = [
        (1, 1),
        (1, 2),
        (1, 4),
        (1, 5)
    ]

    print("Initial beliefs:", beliefs)

    initial_entropy = calculate_entropy(beliefs)

    print(f"Initial entropy: {initial_entropy:.4f} bits")

    for step in range(len(observation_locations)):

        row, column = observation_locations[step]

        print(f"\nObservation step: {step + 1}")
        print(f"Location: ({row}, {column})")

        # Calculate uncertainty before observing
        entropy_before = calculate_entropy(beliefs)

        # Predict observations
        predictions = predict_observations(
            hypotheses, row, column
        )

        # Ground truth for evaluation only
        true_value = get_observation(
            environment, row, column
        )

        # Observe reality through a noisy sensor
        observation = get_noisy_observation(
            environment,
            row,
            column,
            error_rate,
            rng
        )

        # Store observation
        memory = update_memory(
            memory, row, column, observation
        )

        # Update beliefs
        beliefs = update_beliefs(
            beliefs,
            predictions,
            observation,
            error_rate
        )

        # Calculate uncertainty after observing
        entropy_after = calculate_entropy(beliefs)

        # Calculate realized entropy reduction
        entropy_reduction = entropy_before - entropy_after

        print("Predictions:", predictions)
        print("Ground truth:", true_value)
        print("Perceived observation:", observation)
        print("Sensor error:", true_value != observation)

        for hypothesis in beliefs:
            print(f"{hypothesis}: {beliefs[hypothesis]:.4%}")

        print(f"Entropy before: {entropy_before:.4f} bits")
        print(f"Entropy after: {entropy_after:.4f} bits")
        print(f"Entropy reduction: {entropy_reduction:.4f} bits")

    print("\nFinal agent memory:")

    for memory_row in memory:
        print(memory_row)


if __name__ == "__main__":
    main()