
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from src.dynamic_environment import (
    DynamicEnvironment,
    WorldState,
)


RESULTS_DIR = (
    ROOT / "results" / "dynamic_world_model"
)

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


def print_episode(episode):

    print("\nDYNAMIC WORLD TRAJECTORY")
    print("-" * 72)

    print(
        f"{'Step':<8}"
        f"{'Shape':<12}"
        f"{'Position':<16}"
        f"{'Velocity':<16}"
        f"{'Observed'}"
    )

    for t, state in enumerate(episode.states):

        position = str(
            (state.row, state.col)
        )

        velocity = str(
            (
                state.velocity_row,
                state.velocity_col,
            )
        )

        observed = int(episode.masks[t].sum())

        print(
            f"{t:<8}"
            f"{state.shape:<12}"
            f"{position:<16}"
            f"{velocity:<16}"
            f"{observed}"
        )


def visualize_episode(episode):

    world_cmap = ListedColormap(
        ["#f4f8fb", "#08306b"]
    )

    observation_cmap = ListedColormap(
        ["#cccccc", "#f4f8fb", "#08306b"]
    )

    fig, axes = plt.subplots(
        4,
        6,
        figsize=(17, 11),
    )

    for t in range(len(episode.states)):

        block = t // 6
        col = t % 6

        truth_ax = axes[block * 2, col]
        observation_ax = axes[block * 2 + 1, col]

        state = episode.states[t]

        truth_ax.imshow(
            episode.worlds[t],
            cmap=world_cmap,
            vmin=0,
            vmax=1,
            interpolation="nearest",
        )

        truth_ax.set_title(
            f"t={t} | Ground truth\n"
            f"Position: ({state.row}, {state.col})"
        )

        observation_ax.imshow(
            episode.observations[t],
            cmap=observation_cmap,
            vmin=-1,
            vmax=1,
            interpolation="nearest",
        )

        observation_ax.set_title(
            f"t={t} | Sensory evidence"
        )

        observed_positions = np.argwhere(
            episode.masks[t]
        )

        for row, cell_col in observed_positions:

            reading = episode.observations[
                t, row, cell_col
            ]

            observation_ax.text(
                cell_col,
                row,
                str(reading),
                ha="center",
                va="center",
                color="white" if reading == 1 else "black",
                fontsize=9,
            )

        for ax in (truth_ax, observation_ax):

            ax.set_xticks([])
            ax.set_yticks([])

    fig.suptitle(
        "Open-Sea-World-Model: Dynamic Environment",
        fontsize=19,
    )

    fig.tight_layout(
        rect=(0, 0, 1, 0.95)
    )

    output_path = (
        RESULTS_DIR / "dynamic_environment.png"
    )

    fig.savefig(
        output_path,
        dpi=180,
        bbox_inches="tight",
    )

    print(f"\nVisualization saved to: {output_path}")

    plt.show()


def main():

    env = DynamicEnvironment(
        sequence_length=12,
        observations_per_step=6,
        sensor_error=0.05,
        seed=42,
    )

    initial_state = WorldState(
        shape="triangle",
        row=2,
        col=0,
        velocity_row=0,
        velocity_col=1,
    )

    episode = env.generate_episode(
        initial_state=initial_state
    )

    print("STAGE 6.1")
    print("DYNAMIC WORLD ENVIRONMENT")
    print("-" * 45)

    print(f"Grid size: {env.grid_size} x {env.grid_size}")
    print(f"Possible states: {len(env.enumerate_states())}")
    print(f"Sequence length: {env.sequence_length}")
    print(f"Observations per step: {env.observations_per_step}")
    print(f"Sensor error: {env.sensor_error:.2%}")

    print(f"\nWorld tensor: {episode.worlds.shape}")
    print(f"Observation tensor: {episode.observations.shape}")
    print(f"Mask tensor: {episode.masks.shape}")

    print_episode(episode)

    visualize_episode(episode)

    print("\nSTAGE 6.1 DEMONSTRATION COMPLETED")


if __name__ == "__main__":
    main()
