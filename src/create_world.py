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