def calculate_likelihood(prediction,observation, error_rate=0.05):
    '''
    Calculates the likelihood of the observation given the prediction and error rate.
    '''
    if prediction == observation:
        return 1 - error_rate
    else:
        return error_rate

def update_beliefs(beliefs, predictions, observation, error_rate=0.05):
    '''
    Updates the beliefs based on the predictions and observations.
    '''
    updated_beliefs = {}
    total_probability = 0

    # Step 1: Calculate unormalized probabilities
    for hypothesis in beliefs:

        prior = beliefs[hypothesis]
        prediction = predictions[hypothesis]
        likelihood = calculate_likelihood(
            prediction, observation, error_rate
        )
        probability = prior * likelihood
        updated_beliefs[hypothesis] = probability
        total_probability += probability
    # Step 2: Normalize the Probabilities
    for hypothesis in updated_beliefs:
        updated_beliefs[hypothesis] = (
            updated_beliefs[hypothesis] / total_probability
        )

    return updated_beliefs
