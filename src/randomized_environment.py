from environment import SQUARE, TRIANGLE


WORLD_SIZE = 9
OBJECT_SIZE = 5


SHAPES = {
    "square": [
        row[1:6] for row in SQUARE[1:6]
    ],

    "triangle": [
        row[1:6] for row in TRIANGLE[1:6]
    ]
}


def create_world(shape, top, left):
    '''
    Creates a world with a given shape and position.
    '''
    if shape not in SHAPES:
        raise ValueError("Unknown shape")

    max_position = WORLD_SIZE - OBJECT_SIZE

    if not 0 <= top <= max_position:
        raise ValueError("Invalid vertical position")

    if not 0 <= left <= max_position:
        raise ValueError("Invalid horizontal position")

    world = []

    for row in range(WORLD_SIZE):

        new_row = []

        for column in range(WORLD_SIZE):
            new_row.append(0)

        world.append(new_row)

    object_matrix = SHAPES[shape]

    for row in range(OBJECT_SIZE):

        for column in range(OBJECT_SIZE):

            world[top + row][left + column] = (
                object_matrix[row][column]
            )

    return world

def create_position_hypotheses():
    '''
    Creates position hypotheses for the environment.
    '''
    hypotheses = {}

    max_position = WORLD_SIZE - OBJECT_SIZE

    for shape in SHAPES:

        for top in range(max_position + 1):

            for left in range(max_position + 1):

                hypothesis = (shape, top, left)

                hypotheses[hypothesis] = create_world(
                    shape, top, left
                )

    return hypotheses

def create_position_beliefs(hypotheses, preferred_shape, confidence=0.95):
    '''
    Creates position beliefs for the environment.
    '''

    if preferred_shape not in SHAPES:
        raise ValueError("Unknown preferred shape")

    if not 0 <= confidence <= 1:
        raise ValueError("Invalid confidence")

    beliefs = {}

    shape_counts = {
        "square": 0,
        "triangle": 0
    }

    for hypothesis in hypotheses:

        shape, top, left = hypothesis

        shape_counts[shape] += 1

    for hypothesis in hypotheses:
        shape, top, left = hypothesis
        if shape == preferred_shape:
            shape_probability = confidence
        else:
            shape_probability = 1 - confidence
        beliefs[hypothesis] = (shape_probability / shape_counts[shape]) # type: ignore

    return beliefs
def sample_world(rng):
    '''
    Samples a world from the environment.
    '''
    shape = rng.choice(["square", "triangle"])

    max_position = WORLD_SIZE - OBJECT_SIZE

    top = rng.randint(0, max_position)
    left = rng.randint(0, max_position)

    world = create_world(shape, top, left)

    ground_truth = (shape, top, left)

    return world, ground_truth
    
def calculate_shape_beliefs(beliefs):
    '''
    Calculates the shape beliefs for the environment.
    '''
    shape_beliefs = {
        "square": 0.0,
        "triangle": 0.0
    }

    for hypothesis in beliefs:

        shape, top, left = hypothesis

        shape_beliefs[shape] += beliefs[hypothesis]

    return shape_beliefs