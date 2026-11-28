from environment import SQUARE, TRIANGLE


def create_hypotheses():
    '''
    Creates a dictionary of hypotheses for the given environment.
    '''
    hypotheses = {
        "square": SQUARE,
        "triangle": TRIANGLE,
    }
    return hypotheses

def create_beliefs(hypotheses):
    '''
    Creates a dictionary of beliefs for the given hypotheses.
    '''
    beliefs = {}

    probability = 1 / len(hypotheses) # Initialize the probability of each hypothesis to 1 / the number of hypotheses.
    for hypothesis in hypotheses:
        beliefs[hypothesis] = probability # Set the probability of each hypothesis to the probability.
    return beliefs

def predict_observations(hypotheses, row, column):
    '''
    Predicts the observation at the given row and column for the given hypotheses.
    '''
    # if my hypothesis is correct, what should i see at this location?
    predictions = {}

    for hypothesis in hypotheses:
        representation = hypotheses[hypothesis] #retrieve the imagined representation
        prediction = representation[row][column] #predict what should be observed at this location
        predictions[hypothesis] = prediction #store the prediction for this hypothesis
    return predictions #return the predictions for all hypotheses
