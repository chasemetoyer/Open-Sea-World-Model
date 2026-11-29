import torch
import matplotlib.pyplot as plt
import sys
from pathlib import Path    
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))
sys.path.insert(0, str(_ROOT / "experiments"))

from regenerative_imagination import PROJECT_ROOT, WORLD_SIZE, create_position_hypotheses

SEED = 15500
NUM_EPISODES = 128
OBSERVATION_BUDGET = 12
RESERVED_CELLS = 16
SENSOR_ERROR = 0.05

NUM_CELLS = WORLD_SIZE ** 2

FAMILIES = [
    "Familiar",
    "Scaled",
    "Novel"
]

def create_shape(shape):

    grid = torch.zeros(5, 5)

    if shape == "small_square":

        grid[1:4, 1:4] = 1

    elif shape == "small_triangle":

        grid[1, 2] = 1
        grid[2:4, 1:4] = 1

    elif shape == "ring":

        grid[0, :] = 1
        grid[4, :] = 1
        grid[:, 0] = 1
        grid[:, 4] = 1

    elif shape == "l_shape":

        grid[:, 0:2] = 1
        grid[3:5, :] = 1

    else:

        raise ValueError(f"Unknown shape: {shape}")

    return grid

def place_shape(shape, row, column):

    world = torch.zeros(
        WORLD_SIZE,
        WORLD_SIZE
    )

    height, width = shape.shape

    world[
        row:row + height,
        column:column + width
    ] = shape

    return world

def generate_environments():

    generator = torch.Generator()
    generator.manual_seed(SEED)

    hypotheses = create_position_hypotheses()

    environments = {
        family: []
        for family in FAMILIES
    }

    metadata = []

    for episode in range(NUM_EPISODES):

        row = torch.randint(
            0, 5, (1,), generator=generator
        ).item()

        column = torch.randint(
            0, 5, (1,), generator=generator
        ).item()

        if episode % 2 == 0:

            familiar_name = "square"
            scaled_name = "small_square"
            novel_name = "ring"

        else:

            familiar_name = "triangle"
            scaled_name = "small_triangle"
            novel_name = "l_shape"

        familiar = torch.as_tensor(
            hypotheses[
                (familiar_name, row, column)
            ],
            dtype=torch.float32
        )

        scaled = place_shape(
            create_shape(scaled_name),
            row,
            column
        )

        novel = place_shape(
            create_shape(novel_name),
            row,
            column
        )

        environments["Familiar"].append(familiar)
        environments["Scaled"].append(scaled)
        environments["Novel"].append(novel)

        metadata.append({
            "row": row,
            "column": column,
            "familiar": familiar_name,
            "scaled": scaled_name,
            "novel": novel_name
        })

    environments = {
        family: torch.stack(worlds)
        for family, worlds in environments.items()
    }

    return environments, metadata

def generate_observations(environments):

    generator = torch.Generator()
    generator.manual_seed(SEED + 1)

    actions = []
    holdout = []

    for _ in range(NUM_EPISODES):

        permutation = torch.randperm(
            NUM_CELLS,
            generator=generator
        )

        reserved = permutation[:RESERVED_CELLS]

        selected = permutation[
            RESERVED_CELLS:
            RESERVED_CELLS + OBSERVATION_BUDGET
        ]

        mask = torch.zeros(
            NUM_CELLS,
            dtype=torch.bool
        )

        mask[reserved] = True

        holdout.append(mask)
        actions.append(selected)

    actions = torch.stack(actions)
    holdout = torch.stack(holdout)

    noise = torch.rand(
        NUM_EPISODES,
        NUM_CELLS,
        generator=generator
    ) < SENSOR_ERROR

    trajectories = {}

    rows = torch.arange(NUM_EPISODES)

    for family, worlds in environments.items():

        truth = worlds.flatten(1)

        readings = torch.where(
            noise,
            1 - truth,
            truth
        )

        observations = torch.zeros(
            NUM_EPISODES,
            2,
            WORLD_SIZE,
            WORLD_SIZE
        )

        history = [observations.clone()]

        for step in range(OBSERVATION_BUDGET):

            action = actions[:, step]

            r = action // WORLD_SIZE
            c = action % WORLD_SIZE

            observations[rows, 0, r, c] = 1

            observations[rows, 1, r, c] = (
                readings[rows, action]
            )

            history.append(observations.clone())

        trajectories[family] = torch.stack(
            history,
            dim=1
        )

    return trajectories, actions, holdout, noise

def test_environments(
    environments,
    trajectories,
    actions,
    holdout,
    noise
):

    hypotheses = create_position_hypotheses()

    templates = torch.stack([
        torch.as_tensor(
            world,
            dtype=torch.float32
        )
        for world in hypotheses.values()
    ])

    templates = templates.flatten(1)

    for family, worlds in environments.items():

        assert worlds.shape == (
            NUM_EPISODES,
            WORLD_SIZE,
            WORLD_SIZE
        )

        assert ((worlds == 0) | (worlds == 1)).all()

        matches = (
            worlds.flatten(1).unsqueeze(1)
            == templates.unsqueeze(0)
        ).all(dim=-1)

        known = matches.any(dim=1)

        if family == "Familiar":

            assert known.all()

        else:

            assert not known.any()

        trajectory = trajectories[family]

        assert trajectory.shape == (
            NUM_EPISODES,
            OBSERVATION_BUDGET + 1,
            2,
            WORLD_SIZE,
            WORLD_SIZE
        )

        mask = trajectory[:, :, 0].flatten(2).bool()
        values = trajectory[:, :, 1].flatten(2)

        expected_counts = torch.arange(
            OBSERVATION_BUDGET + 1
        ).expand(NUM_EPISODES, -1)

        assert torch.equal(
            mask.sum(dim=-1),
            expected_counts
        )

        assert not (
            mask[:, -1] & holdout
        ).any()

        assert torch.equal(
            mask[:, 1:] | mask[:, :-1],
            mask[:, 1:]
        )

        assert not (values[~mask] != 0).any()

        truth = worlds.flatten(1)

        readings = torch.where(
            noise,
            1 - truth,
            truth
        )

        expected = (
            readings.unsqueeze(1) * mask
        )

        torch.testing.assert_close(
            values,
            expected
        )

        print(
            f"{family}: "
            f"{known.sum().item()}/{NUM_EPISODES} "
            "worlds in training catalog"
        )

    assert not holdout.gather(
        1, actions
    ).any()

    print("All environment tests passed.")

def visualize_environments(
    environments,
    trajectories,
    output_dir
):

    fig, axes = plt.subplots(
        3, 4,
        figsize=(14, 11),
        constrained_layout=True
    )

    for row, family in enumerate(FAMILIES):

        for example in range(2):

            world = environments[family][example]

            ax = axes[row, example * 2]

            ax.imshow(
                world,
                cmap="Blues",
                vmin=0,
                vmax=1
            )

            ax.set_title(
                f"{family} | Ground Truth"
            )

            observation = trajectories[
                family
            ][example, -1]

            mask = observation[0].bool()
            values = observation[1]

            visible = torch.where(
                mask,
                values,
                torch.full_like(values, 0.5)
            )

            ax = axes[row, example * 2 + 1]

            ax.imshow(
                visible,
                cmap="Blues",
                vmin=0,
                vmax=1
            )

            ax.set_title(
                f"{family} | Observations"
            )

            for r in range(WORLD_SIZE):

                for c in range(WORLD_SIZE):

                    if mask[r, c]:

                        ax.text(
                            c, r,
                            str(int(values[r, c].item())),
                            ha="center",
                            va="center",
                            color="white"
                            if values[r, c] == 1
                            else "black"
                        )

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Unfamiliar World Environments"
    )

    fig.savefig(
        output_dir / "ood_environments.png",
        dpi=200
    )

    plt.show()

def main():

    environments, metadata = (
        generate_environments()
    )

    trajectories, actions, holdout, noise = (
        generate_observations(environments)
    )

    test_environments(
        environments,
        trajectories,
        actions,
        holdout,
        noise
    )

    output_dir = (
        PROJECT_ROOT
        / "results"
        / "generative"
        / "ood"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    data_dir = PROJECT_ROOT / "data"

    data_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    torch.save({
        "environments": environments,
        "trajectories": trajectories,
        "metadata": metadata,
        "actions": actions,
        "holdout": holdout,
        "noise": noise,
        "config": {
            "seed": SEED,
            "episodes": NUM_EPISODES,
            "observation_budget": OBSERVATION_BUDGET,
            "reserved_cells": RESERVED_CELLS,
            "sensor_error": SENSOR_ERROR
        }
    }, data_dir / "ood_benchmark.pt")

    print("\nOOD BENCHMARK")
    print("-------------")

    print("Environment families:", len(FAMILIES))
    print("Episodes per family:", NUM_EPISODES)
    print("Total episodes:", NUM_EPISODES * len(FAMILIES))
    print("Observation budget:", OBSERVATION_BUDGET)
    print("Reserved cells:", RESERVED_CELLS)

    print("\nDataset saved.")

    visualize_environments(
        environments,
        trajectories,
        output_dir
    )


if __name__ == "__main__":
    main()