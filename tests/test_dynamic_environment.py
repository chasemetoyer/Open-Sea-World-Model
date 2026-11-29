import sys
from pathlib import Path
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))
import unittest

import numpy as np

from dynamic_environment import DynamicEnvironment, WorldState, SHAPES


class TestDynamicEnvironment(unittest.TestCase):

    def setUp(self):
        self.env = DynamicEnvironment(seed=42)

    def test_state_space(self):
        states = self.env.enumerate_states()

        self.assertEqual(len(states), 200)
        self.assertEqual(len(set(states)), 200)

    def test_rendering(self):
        for shape, template in SHAPES.items():

            state = WorldState(
                shape, 1, 2, 0, 1
            )

            world = self.env.render(state)

            self.assertEqual(world.shape, (9, 9))
            self.assertEqual(
                world.sum(),
                template.sum(),
            )

            np.testing.assert_array_equal(
                world[1:6, 2:7],
                template,
            )

    def test_normal_movement(self):
        state = WorldState(
            "square", 1, 1, 0, 1
        )

        next_state = self.env.transition(state)

        expected = WorldState(
            "square", 1, 2, 0, 1
        )

        self.assertEqual(next_state, expected)

    def test_boundary_reflection(self):
        cases = [
            (
                WorldState("square", 1, 4, 0, 1),
                WorldState("square", 1, 3, 0, -1),
            ),
            (
                WorldState("square", 1, 0, 0, -1),
                WorldState("square", 1, 1, 0, 1),
            ),
            (
                WorldState("square", 0, 1, -1, 0),
                WorldState("square", 1, 1, 1, 0),
            ),
            (
                WorldState("square", 4, 1, 1, 0),
                WorldState("square", 3, 1, -1, 0),
            ),
        ]

        for state, expected in cases:
            self.assertEqual(
                self.env.transition(state),
                expected,
            )

    def test_all_transitions_valid(self):
        states = set(self.env.enumerate_states())

        for initial_state in states:
            state = initial_state

            for _ in range(100):

                state = self.env.transition(state)

                self.assertIn(state, states)

                self.assertEqual(
                    state.shape,
                    initial_state.shape,
                )

    def test_observation_budget(self):
        state = self.env.sample_state()
        world = self.env.render(state)

        observation, mask = self.env.observe(world)

        self.assertEqual(mask.sum(), 6)

        self.assertTrue(
            np.all(observation[~mask] == -1)
        )

        self.assertTrue(
            np.all(
                (observation[mask] == 0)
                | (observation[mask] == 1)
            )
        )

    def test_noise_free_sensor(self):
        env = DynamicEnvironment(
            observations_per_step=81,
            sensor_error=0.0,
            seed=42,
        )

        world = env.render(env.sample_state())

        observation, mask = env.observe(world)

        self.assertTrue(mask.all())

        np.testing.assert_array_equal(
            observation,
            world,
        )

    def test_sensor_noise(self):
        env = DynamicEnvironment(
            observations_per_step=81,
            sensor_error=0.05,
            seed=42,
        )

        world = env.render(env.sample_state())

        errors = 0
        readings = 0

        for _ in range(500):

            observation, mask = env.observe(world)

            errors += np.sum(
                observation[mask] != world[mask]
            )

            readings += mask.sum()

        error_rate = errors / readings

        self.assertTrue(
            0.04 <= error_rate <= 0.06
        )

    def test_sequence_dimensions(self):
        episode = self.env.generate_episode()

        self.assertEqual(
            episode.worlds.shape,
            (12, 9, 9),
        )

        self.assertEqual(
            episode.observations.shape,
            (12, 9, 9),
        )

        self.assertEqual(
            episode.masks.shape,
            (12, 9, 9),
        )

        self.assertEqual(len(episode.states), 12)

    def test_sequence_consistency(self):
        episode = self.env.generate_episode()

        for t, state in enumerate(episode.states):

            np.testing.assert_array_equal(
                episode.worlds[t],
                self.env.render(state),
            )

            self.assertEqual(
                episode.masks[t].sum(),
                6,
            )

            if t < len(episode.states) - 1:

                self.assertEqual(
                    self.env.transition(state),
                    episode.states[t + 1],
                )

    def test_reproducibility(self):
        env_a = DynamicEnvironment(seed=100)
        env_b = DynamicEnvironment(seed=100)

        a = env_a.generate_episode()
        b = env_b.generate_episode()

        self.assertEqual(a.states, b.states)

        np.testing.assert_array_equal(
            a.worlds, b.worlds
        )

        np.testing.assert_array_equal(
            a.observations, b.observations
        )

        np.testing.assert_array_equal(
            a.masks, b.masks
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
