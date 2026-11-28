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
from agent import select_action


def main():
    '''
    Runs the active experiment.
    '''
    
    environment = TRIANGLE

    memory = create_memory(7, 7)

    hypotheses = create_hypotheses()

    rng = random.Random(42)

    error_rate = 0.05

    beliefs = {
        "square": 0.95,
        "triangle": 0.05
    }

    observation_budget = 4

    print("Initial beliefs:", beliefs)

    for step in range(observation_budget):

        print(f"\nObservation step: {step + 1}")

        # Step 1: Autonomously select an action
        action, expected_gain = select_action(
            hypotheses,
            beliefs,
            memory,
            error_rate
        )

        if action is None:
            print("No available actions.")
            break

        row, column = action

        print(f"Selected action: ({row}, {column})")
        print(f"Expected gain: {expected_gain:.4f} bits")

        # Step 2: Predict sensory evidence
        predictions = predict_observations(
            hypotheses, row, column
        )

        entropy_before = calculate_entropy(beliefs)

        # Step 3: Observe actual reality
        observation = get_noisy_observation(
            environment,
            row,
            column,
            error_rate,
            rng
        )

        # Ground truth for evaluation only
        true_value = get_observation(
            environment, row, column
        )

        # Step 4: Store evidence
        memory = update_memory(
            memory, row, column, observation
        )

        # Step 5: Revise beliefs
        beliefs = update_beliefs(
            beliefs,
            predictions,
            observation,
            error_rate
        )

        entropy_after = calculate_entropy(beliefs)

        realized_gain = entropy_before - entropy_after

        print("Predictions:", predictions)
        print("Ground truth:", true_value)
        print("Perceived observation:", observation)
        print("Sensor error:", observation != true_value)

        for hypothesis in beliefs:
            print(f"{hypothesis}: {beliefs[hypothesis]:.4%}")

        print(f"Current entropy: {entropy_after:.4f} bits")
        print(f"Realized gain: {realized_gain:.4f} bits")

    print("\nFinal agent memory:")

    for memory_row in memory:
        print(memory_row)


if __name__ == "__main__":
    main()