import math

from inference import calculate_likelihood, update_beliefs


def calculate_entropy(beliefs):
    '''
    Calculates the entropy of the beliefs.
    '''
    entropy = 0.0

    for hypothesis in beliefs:

        probability = beliefs[hypothesis]

        if probability > 0:
            entropy -= probability * math.log2(probability)

    return entropy


def calculate_observation_probability(
    beliefs, predictions, observation, error_rate=0.05
):
    '''
    Calculates the probability of the observation given the beliefs and predictions.
    '''
    total_probability = 0.0

    for hypothesis in beliefs:

        prior = beliefs[hypothesis]

        prediction = predictions[hypothesis]

        likelihood = calculate_likelihood(
            prediction, observation, error_rate
        )

        total_probability += prior * likelihood

    return total_probability


def calculate_information_gain(
    beliefs, predictions, error_rate=0.05
):
    '''
    Calculates the information gain of the predictions given the beliefs and observations.
    '''
    current_entropy = calculate_entropy(beliefs)

    expected_entropy = 0.0

    possible_observations = [0, 1]

    for observation in possible_observations:

        observation_probability = (
            calculate_observation_probability(
                beliefs,
                predictions,
                observation,
                error_rate
            )
        )

        if observation_probability > 0:

            hypothetical_beliefs = update_beliefs(
                beliefs,
                predictions,
                observation,
                error_rate
            )

            hypothetical_entropy = calculate_entropy(
                hypothetical_beliefs
            )

            expected_entropy += (
                observation_probability
                * hypothetical_entropy
            )

    information_gain = current_entropy - expected_entropy

    if abs(information_gain) < 1e-12:
        return 0.0

    return information_gain