"""Stage 7.4 tests: future targets, supplied rollouts, rigid-motion consistency, no future leakage."""
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.underwater_benchmark import CARDINAL_VELOCITIES, FAMILIAR_SHAPES, TEST_SEEDS, build_episode, draw_scene
from src.underwater_environment import shape_mask
from src.underwater_forecast import best_shift_iou, future_targets, roll_states, trajectory_set_metrics
from src.underwater_generative import hypothesis_index, place_templates, split_hypothesis
from src.underwater_models import PerceptionNet

TEMPLATES = np.stack([shape_mask(name, 15) for name in FAMILIAR_SHAPES])


class Stage74Tests(unittest.TestCase):
    def test_future_targets_shift_and_mark_the_end(self):
        sequence = np.arange(2 * 12).reshape(2, 12)
        futures, available = future_targets(sequence)
        self.assertEqual(futures[1, 3, 1], sequence[1, 5])  # frame 3, horizon 2 -> frame 5
        self.assertTrue(available[7].all())
        self.assertFalse(available[11].any())
        self.assertEqual(available[9].tolist(), [True, True, False, False])

    def test_supplied_rollout_matches_the_simulator(self):
        draw = draw_scene(TEST_SEEDS["7.4"], 7)
        latent = build_episode(draw, TEMPLATES[0], "square", "x", 7)
        first = latent.states[2]
        start = hypothesis_index(0, CARDINAL_VELOCITIES.index((first.velocity_row, first.velocity_col)), first.row, first.col)
        rolled = roll_states(np.array([start]), 4)[0]
        for h in range(4):
            template, velocity, row, col = split_hypothesis(rolled[h])
            state = latent.states[3 + h]
            self.assertEqual((row, col, CARDINAL_VELOCITIES[velocity]), (state.row, state.col, (state.velocity_row, state.velocity_col)))

    def test_rigid_consistency_and_shift_iou(self):
        a = torch.zeros(1, 64, 64, dtype=torch.bool)
        a[0, 10:25, 10:25] = True
        b = torch.roll(a, shifts=(2, -3), dims=(1, 2))
        self.assertAlmostEqual(float(best_shift_iou(a, b)[0]), 1.)
        c = torch.zeros_like(a)
        c[0, 40:45, 40:60] = True
        self.assertLess(float(best_shift_iou(a, c)[0]), .9)
        truth = torch.from_numpy(np.stack([place_templates(TEMPLATES, [0] * 4, [10, 12, 14, 16], [20] * 4)]))
        moving = truth[:, None].expand(-1, 2, -1, -1, -1).clone()
        broken = moving.clone()
        broken[0, 1, 2] = False  # one sample loses its object at horizon 3
        good = trajectory_set_metrics(moving, truth, np.ones(4, dtype=bool))
        bad = trajectory_set_metrics(broken, truth, np.ones(4, dtype=bool))
        self.assertEqual(float(good["consistent_rate"][0]), 1.)
        self.assertEqual(float(bad["consistent_rate"][0]), .5)
        self.assertEqual(float(good["coverage_all_iou90"][0]), 1.)
        self.assertAlmostEqual(float(good["nearest_error"][0]), 0.)

    def test_forecaster_cannot_see_future_frames(self):
        torch.manual_seed(0)
        model = PerceptionNet(temporal=True, outputs=16).eval()
        frames, masks = torch.rand(1, 6, 64, 64, 3), torch.rand(1, 6, 64, 64) > .2
        changed = frames.clone()
        changed[:, 4:] = torch.rand_like(changed[:, 4:])
        with torch.no_grad():
            torch.testing.assert_close(model(changed, masks)[:, :4], model(frames, masks)[:, :4])


if __name__ == "__main__":
    unittest.main(verbosity=2)
