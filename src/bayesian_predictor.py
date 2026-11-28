import math
import torch

from randomized_environment import (
    WORLD_SIZE,
    create_position_hypotheses
)


def create_world_tensor():

    hypotheses = create_position_hypotheses()

    worlds = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    return worlds


def bayesian_predict_world(
    observations,
    worlds,
    error_rate=0.05
):

    batch_size = observations.shape[0]

    # Separate observed locations and readings
    mask = observations[:, 0].reshape(
        batch_size, -1
    )

    values = observations[:, 1].reshape(
        batch_size, -1
    )

    # Flatten all hypothetical worlds
    worlds_flat = worlds.reshape(
        len(worlds), -1
    )

    # Compare every observation with every world
    mismatches = torch.abs(
        values.unsqueeze(1)
        - worlds_flat.unsqueeze(0)
    )

    # Ignore unobserved locations
    mismatches = mismatches * mask.unsqueeze(1)

    mismatch_count = mismatches.sum(dim=2)

    observation_count = mask.sum(
        dim=1, keepdim=True
    )

    match_count = (
        observation_count - mismatch_count
    )

    # Calculate log likelihood
    log_likelihood = (
        match_count * math.log(1 - error_rate)
        + mismatch_count * math.log(error_rate)
    )

    # Uniform prior over all possible worlds
    posterior = torch.softmax(
        log_likelihood, dim=1
    )

    # Weighted combination of hypothetical worlds
    occupancy = posterior @ worlds_flat

    occupancy = occupancy.reshape(
        batch_size,
        WORLD_SIZE,
        WORLD_SIZE
    )

    return occupancy, posterior