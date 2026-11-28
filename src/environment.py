import random

# Define the environments.
SQUARE = [
    [0, 0, 0, 0, 0, 0, 0],
    [0, 1, 1, 1, 1, 1, 0],
    [0, 1, 1, 1, 1, 1, 0],
    [0, 1, 1, 1, 1, 1, 0],
    [0, 1, 1, 1, 1, 1, 0],
    [0, 1, 1, 1, 1, 1, 0],
    [0, 0, 0, 0, 0, 0, 0]
]

TRIANGLE = [
    [0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 1, 0, 0, 0],
    [0, 0, 1, 1, 1, 0, 0],
    [0, 1, 1, 1, 1, 1, 0],
    [0, 1, 1, 1, 1, 1, 0],
    [0, 1, 1, 1, 1, 1, 0],
    [0, 0, 0, 0, 0, 0, 0]
]


def get_observation(environment, row , column): 
    '''
    Returns the observation of the environment at the given row and column.
    '''
    return environment[row][column]

def get_noisy_observation(environment, row, column, error_rate=0.05, rng=None):
    '''
    Returns the noisy observation of the environment at the given row and column.
    '''
    if not 0 <= error_rate <= 1:
        raise ValueError("Error rate must be between 0 and 1")

    if rng is None:
        rng = random

    observation = get_observation(environment, row, column)

    if rng.random() < error_rate:
        observation = 1 - observation
    
    return observation