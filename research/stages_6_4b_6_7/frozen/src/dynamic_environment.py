import sys
from pathlib import Path
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))
from dataclasses import dataclass

import numpy as np


GRID_SIZE = 9
OBJECT_SIZE = 5

SHAPES = {
    "square": np.ones((5, 5), dtype=np.int8),

    "triangle": np.array(
        [
            [0, 0, 1, 0, 0],
            [0, 1, 1, 1, 0],
            [1, 1, 1, 1, 1],
            [1, 1, 1, 1, 1],
            [1, 1, 1, 1, 1],
        ],
        dtype=np.int8,
    ),
}

VELOCITIES = (
    (-1, 0),
    (1, 0),
    (0, -1),
    (0, 1),
)


@dataclass(frozen=True)
class WorldState:
    shape: str
    row: int
    col: int
    velocity_row: int
    velocity_col: int


@dataclass
class DynamicEpisode:
    states: tuple
    worlds: np.ndarray
    observations: np.ndarray
    masks: np.ndarray


class DynamicEnvironment:

    def __init__(
        self,
        sequence_length=12,
        observations_per_step=6,
        sensor_error=0.05,
        seed=42,
    ):
        if sequence_length < 1:
            raise ValueError("Sequence length must be positive.")

        if not 0 <= observations_per_step <= GRID_SIZE ** 2:
            raise ValueError("Invalid observation budget.")

        if not 0 <= sensor_error < 0.5:
            raise ValueError("Invalid sensor error probability.")

        self.grid_size = GRID_SIZE
        self.object_size = OBJECT_SIZE
        self.max_position = GRID_SIZE - OBJECT_SIZE

        self.sequence_length = sequence_length
        self.observations_per_step = observations_per_step
        self.sensor_error = sensor_error

        self.rng = np.random.default_rng(seed)

    def validate_state(self, state):
        if state.shape not in SHAPES:
            raise ValueError("Unknown shape.")

        if not 0 <= state.row <= self.max_position:
            raise ValueError("Invalid row.")

        if not 0 <= state.col <= self.max_position:
            raise ValueError("Invalid column.")

        velocity = (
            state.velocity_row,
            state.velocity_col,
        )

        if velocity not in VELOCITIES:
            raise ValueError("Invalid velocity.")

    def enumerate_states(self):
        states = []

        for shape in SHAPES:
            for row in range(self.max_position + 1):
                for col in range(self.max_position + 1):
                    for vr, vc in VELOCITIES:
                        states.append(
                            WorldState(
                                shape=shape,
                                row=row,
                                col=col,
                                velocity_row=vr,
                                velocity_col=vc,
                            )
                        )

        return tuple(states)

    def sample_state(self):
        shape = str(self.rng.choice(list(SHAPES)))

        row = int(
            self.rng.integers(0, self.max_position + 1)
        )

        col = int(
            self.rng.integers(0, self.max_position + 1)
        )

        velocity_index = int(
            self.rng.integers(len(VELOCITIES))
        )

        vr, vc = VELOCITIES[velocity_index]

        return WorldState(
            shape=shape,
            row=row,
            col=col,
            velocity_row=vr,
            velocity_col=vc,
        )

    def render(self, state):
        self.validate_state(state)

        world = np.zeros(
            (self.grid_size, self.grid_size),
            dtype=np.int8,
        )

        shape = SHAPES[state.shape]

        row_end = state.row + self.object_size
        col_end = state.col + self.object_size

        world[
            state.row:row_end,
            state.col:col_end,
        ] = shape

        return world

    def transition(self, state):
        self.validate_state(state)

        vr = state.velocity_row
        vc = state.velocity_col

        next_row = state.row + vr
        next_col = state.col + vc

        if next_row < 0 or next_row > self.max_position:
            vr = -vr
            next_row = state.row + vr

        if next_col < 0 or next_col > self.max_position:
            vc = -vc
            next_col = state.col + vc

        return WorldState(
            shape=state.shape,
            row=next_row,
            col=next_col,
            velocity_row=vr,
            velocity_col=vc,
        )

    def observe(self, world):
        expected_shape = (
            self.grid_size,
            self.grid_size,
        )

        if world.shape != expected_shape:
            raise ValueError("Invalid world shape.")

        if not np.all((world == 0) | (world == 1)):
            raise ValueError("World must be binary.")

        observations = np.full(
            expected_shape,
            -1,
            dtype=np.int8,
        )

        mask = np.zeros(
            expected_shape,
            dtype=bool,
        )

        positions = self.rng.choice(
            self.grid_size ** 2,
            size=self.observations_per_step,
            replace=False,
        )

        for position in positions:

            row, col = divmod(
                int(position),
                self.grid_size,
            )

            reading = int(world[row, col])

            # Simulate a noisy binary sensor.
            if self.rng.random() < self.sensor_error:
                reading = 1 - reading

            observations[row, col] = reading
            mask[row, col] = True

        return observations, mask

    def generate_episode(self, initial_state=None):
        if initial_state is None:
            state = self.sample_state()
        else:
            state = initial_state

        self.validate_state(state)

        states = []
        worlds = []
        observations = []
        masks = []

        for step in range(self.sequence_length):

            world = self.render(state)

            observation, mask = self.observe(world)

            states.append(state)
            worlds.append(world)
            observations.append(observation)
            masks.append(mask)

            if step < self.sequence_length - 1:
                state = self.transition(state)

        return DynamicEpisode(
            states=tuple(states),
            worlds=np.stack(worlds),
            observations=np.stack(observations),
            masks=np.stack(masks),
        )
