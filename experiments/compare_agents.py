import random

from environment import (SQUARE, TRIANGLE,get_noisy_observation)

from memory import create_memory, update_memory

from hypotheses import (create_hypotheses, predict_observations)

from inference import update_beliefs
from information import calculate_entropy

from agent import (select_action, select_random_action)

def run_episode(strategy, true_hypothesis, seed, observation_budget=4, error_rate=0.05):
    '''
    Runs an episode of the experiment.
    '''
    if strategy not in ("active", "random"):
        raise ValueError("Unknown strategy")

    if true_hypothesis == "triangle":
        environment = TRIANGLE
        beliefs = {
            "square": 0.95,
            "triangle": 0.05
        }

    elif true_hypothesis == "square":

        environment = SQUARE
        beliefs = {
            "square": 0.05,
            "triangle": 0.95
        }

    else:
        raise ValueError("Unknown hypothesis")

    memory = create_memory(7, 7)

    hypotheses = create_hypotheses()

    sensor_rng = random.Random(seed)
    action_rng = random.Random(seed + 100000)

    confidence_history = [beliefs[true_hypothesis]] # type: ignore

    entropy_history = [calculate_entropy(beliefs)] # type: ignore

    informative_observations = 0
    recovery_latency = None

    for step in range(observation_budget):

        # Select an action using the assigned strategy
        if strategy == "active":
            action, gain = select_action(hypotheses, beliefs, memory, error_rate)
        else:
            action = select_random_action(memory, action_rng)
        if action is None:
            break

        row, column = action

        # Predict observations
        predictions = predict_observations(hypotheses, row, column)

        # Check whether the hypotheses disagree
        if predictions["square"] != predictions["triangle"]:
            informative_observations += 1

        # Observe reality
        observation = get_noisy_observation(environment,row, column, error_rate, sensor_rng)

        # Update memory
        memory = update_memory(memory, row, column, observation
        )

        # Revise beliefs
        beliefs = update_beliefs(beliefs, predictions, observation, error_rate)

        # Record experimental measurements
        confidence = beliefs[true_hypothesis]

        confidence_history.append(confidence)

        entropy_history.append(calculate_entropy(beliefs)) # type: ignore

        # Measure first recovery from the false prior
        if recovery_latency is None:
            if confidence > 0.5 + 1e-12:
                recovery_latency = step + 1

    final_confidence = beliefs[true_hypothesis]
    correct = final_confidence > 0.5 + 1e-12

    return {
        "strategy": strategy,
        "true_hypothesis": true_hypothesis,
        "final_confidence": final_confidence,
        "correct": correct,
        "recovery_latency": recovery_latency,
        "informative_observations": informative_observations,
        "confidence_history": confidence_history,
        "entropy_history": entropy_history
    }

def summarize_results(results):
    '''
    Summarizes the results of the experiment.
    '''

    total_episodes = len(results) # type: ignore
    correct_count = 0
    recovered_count = 0

    total_confidence = 0.0
    total_informative = 0
    total_latency = 0

    for result in results:
        if result["correct"]:
            correct_count += 1

        total_confidence += result["final_confidence"]

        total_informative += result["informative_observations"] # type: ignore

        latency = result["recovery_latency"]

        if latency is not None:
            recovered_count += 1
            total_latency += latency

    accuracy = correct_count / total_episodes
    recovery_rate = recovered_count / total_episodes

    average_confidence = (total_confidence / total_episodes) # type: ignore

    average_informative = (
        total_informative / total_episodes
    )

    average_latency = None

    if recovered_count > 0:

        average_latency = (
            total_latency / recovered_count
        )

    print(f"Episodes: {total_episodes}")
    print(f"Final accuracy: {accuracy:.2%}")
    print(f"Recovery rate: {recovery_rate:.2%}")

    print(
        f"Mean correct confidence: "
        f"{average_confidence:.2%}"
    )

    print(
        f"Mean informative observations: "
        f"{average_informative:.4f}"
    )

    if average_latency is not None:
        print(
            f"Mean recovery latency (recovered only): "
            f"{average_latency:.4f} steps"
        )

    else:
        print("No episodes recovered.")

    print(
        f"Unrecovered episodes: "
        f"{total_episodes - recovered_count}"
    )

def main():

    num_episodes = 1000

    active_results = []
    random_results = []

    for seed in range(num_episodes):

        # Balance the ground-truth objects
        if seed % 2 == 0:
            true_hypothesis = "triangle"
        else:
            true_hypothesis = "square"

        active_result = run_episode(
            "active",
            true_hypothesis,
            seed
        )

        random_result = run_episode(
            "random",
            true_hypothesis,
            seed
        )

        active_results.append(active_result)

        random_results.append(random_result)

    print("\nACTIVE PERCEPTION AGENT")
    print("-----------------------")

    summarize_results(active_results)

    print("\nRANDOM PERCEPTION AGENT")
    print("-----------------------")

    summarize_results(random_results)


if __name__ == "__main__":
    main()