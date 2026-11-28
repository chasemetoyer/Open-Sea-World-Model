from hypotheses import predict_observations
from information import calculate_information_gain


def select_action(hypotheses, beliefs, memory, error_rate=0.05):
    '''
    Selects the most informative action based on the current beliefs and memory.
    '''
    
    best_action = None
    best_gain = -1.0

    for row in range(len(memory)):

        for column in range(len(memory[row])):

            # Skip previously observed locations
            if memory[row][column] != -1:
                continue

            # Predict possible observations
            predictions = predict_observations(
                hypotheses, row, column
            )

            # Evaluate expected information gain
            gain = calculate_information_gain(
                beliefs, predictions, error_rate
            )

            # Keep the most informative action
            if gain > best_gain + 1e-12:

                best_gain = gain

                best_action = (row, column)

    return best_action, best_gain

def select_random_action(memory, rng):
    '''
    Selects a random action from the available actions.
    '''
    available_actions = []

    for row in range(len(memory)):
        for column in range(len(memory[row])):
            if memory[row][column] == -1:
                available_actions.append((row, column))

    if len(available_actions) == 0:
        return None

    return rng.choice(available_actions)