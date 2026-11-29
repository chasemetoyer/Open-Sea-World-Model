import math
import torch


def directional_log_prior(grid):

    grid = grid.double()

    occupied_neighbors = torch.zeros_like(grid)
    neighbor_count = torch.zeros_like(grid)

    # Evidence from the cell above
    occupied_neighbors[..., 1:, :] += grid[..., :-1, :]
    neighbor_count[..., 1:, :] += 1

    # Evidence from the cell to the left
    occupied_neighbors[..., :, 1:] += grid[..., :, :-1]
    neighbor_count[..., :, 1:] += 1

    # Probability of each cell being occupied
    probabilities = (
        0.25 + 4.0 * occupied_neighbors
    ) / (
        1.0 + 4.0 * neighbor_count
    )

    log_probabilities = torch.where(
        grid.bool(),
        torch.log(probabilities),
        torch.log1p(-probabilities)
    )

    return log_probabilities.sum(dim=(-2, -1))

def structural_log_prior(worlds, grid_size=9):

    grid = worlds.reshape(
        *worlds.shape[:-1],
        grid_size,
        grid_size
    )

    orientations = [
        grid,
        grid.flip((-1,)),
        grid.flip((-2,)),
        grid.flip((-2, -1))
    ]

    log_probabilities = torch.stack(
        [
            directional_log_prior(orientation)
            for orientation in orientations
        ],
        dim=-1
    )

    return (
        torch.logsumexp(
            log_probabilities,
            dim=-1
        )
        - math.log(len(orientations))
    )

def mixture_log_prior(
    neural_log_prior,
    spatial_log_prior,
    weight
):

    if not 0.0 <= weight <= 1.0:
        raise ValueError(
            "Mixture weight must be between 0 and 1."
        )

    if weight == 0.0:
        return neural_log_prior

    if weight == 1.0:
        return spatial_log_prior

    return torch.logaddexp(
        neural_log_prior + math.log1p(-weight),
        spatial_log_prior + math.log(weight)
    )

def test_structural_prior():

    from itertools import product

    # Enumerate every possible 2x2 binary world
    worlds = torch.tensor(
        list(product([0, 1], repeat=4)),
        dtype=torch.float64
    )

    log_probabilities = structural_log_prior(
        worlds,
        grid_size=2
    )

    total = log_probabilities.exp().sum()

    torch.testing.assert_close(
        total,
        torch.tensor(1.0, dtype=torch.float64)
    )

    print("Normalization test passed.")

    # Test reflection invariance
    flipped = worlds.reshape(
        -1, 2, 2
    ).flip(-1).flatten(1)

    torch.testing.assert_close(
        structural_log_prior(worlds, 2),
        structural_log_prior(flipped, 2)
    )

    print("Reflection invariance test passed.")

    # Test mixture boundaries
    neural = torch.tensor(
        [-2.0, -180.0],
        dtype=torch.float64
    )

    spatial = torch.tensor(
        [-10.0, -40.0],
        dtype=torch.float64
    )

    torch.testing.assert_close(
        mixture_log_prior(neural, spatial, 0.0),
        neural
    )

    torch.testing.assert_close(
        mixture_log_prior(neural, spatial, 1.0),
        spatial
    )

    print("Mixture boundary tests passed.")

    mixed = mixture_log_prior(
        neural, spatial, 0.1
    )

    assert torch.isfinite(mixed).all()
    assert mixed[1] > neural[1]

    print("Numerical stability test passed.")

    print("\nNeural log probabilities:", neural)
    print("Spatial log probabilities:", spatial)
    print("Mixed log probabilities:", mixed)


if __name__ == "__main__":
    test_structural_prior()