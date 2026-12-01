"""Stage 7.2 tests: simulator fidelity, leakage boundaries, reference maths, metrics, causality."""
import dataclasses
import json
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.underwater_benchmark import (
    BACKGROUND_RGB, CARDINAL_VELOCITIES, DIAGONAL_VELOCITIES, EXPLORATORY_SHAPES, FAMILIAR_SHAPES,
    FROZEN_SHAPE_SEED, TEST_SEEDS, TRAIN_SEED, VALIDATION_SEED, SceneDraw, array_sha256, build_episode,
    draw_scene, familiar_dataset, frozen_polygon_family, is_connected, paired_test_scene,
    standard_templates, training_optics,
)
from src.underwater_environment import (
    CONDITIONS, SPLIT_SEEDS, _blur, generate_latent, render_sensor, shape_mask, transmission,
)
from src.underwater_metrics import deep_unseen_region, familiar_completion, paired_bootstrap, region_scores
from src.underwater_models import PerceptionNet, parameter_count
from src.underwater_reference import SimulatorReference, trajectory_table

ROOT = Path(__file__).resolve().parents[1]


def stage_7_1_parameters(latent):
    """Recover the explicit scene parameters of a Stage 7.1 episode."""
    first = latent.states[0]
    color = latent.clean_rgb[0][latent.occupancy[0]][0]
    invalid = set(np.nonzero(~latent.masks[0][0])[0].tolist())
    start = [c for c in invalid if (c - 1) % 64 not in invalid][0]
    free = 64 - 15 + 1
    return SceneDraw((first.row + .5) / free, (first.col + .5) / free, (first.velocity_row, first.velocity_col),
                     first.depth, tuple(float(c) for c in color), int(start), .18, latent.noise_seed)


class Stage72Tests(unittest.TestCase):
    def test_build_episode_reproduces_stage_7_1_bit_for_bit(self):
        for split, index in (("train", 0), ("train", 5), ("validation", 1), ("heldout_test", 3)):
            old = generate_latent(split, index)
            new = build_episode(stage_7_1_parameters(old), shape_mask(old.states[0].shape, 15),
                                old.states[0].shape, old.split, old.episode_index)
            self.assertEqual(new.states, old.states)
            self.assertEqual(new.scene, old.scene)
            for field in ("clean_rgb", "occupancy", "depth", "masks"):
                np.testing.assert_array_equal(getattr(new, field), getattr(old, field))
            for config in CONDITIONS.values():
                np.testing.assert_array_equal(render_sensor(new, config).frames, render_sensor(old, config).frames)

    def test_nuisance_draws_are_shared_by_all_shapes(self):
        templates = standard_templates(FAMILIAR_SHAPES + EXPLORATORY_SHAPES)
        draw, episodes = paired_test_scene(TEST_SEEDS["7.2"], 4, templates)
        square = episodes["square"][0]
        for name, (latent, packets) in episodes.items():
            self.assertEqual(latent.noise_seed, square.noise_seed)
            np.testing.assert_array_equal(latent.masks, square.masks)
            self.assertEqual([(s.row, s.col, s.velocity_row, s.velocity_col, s.depth) for s in latent.states],
                             [(s.row, s.col, s.velocity_row, s.velocity_col, s.depth) for s in square.states])
            # Away from both objects, clean pixels are identical: only the shape differs.
            away = ~(latent.occupancy | square.occupancy)
            np.testing.assert_array_equal(packets["clean"].frames[away], episodes["square"][1]["clean"].frames[away])
        widths = [paired_test_scene(TEST_SEEDS["7.2"], i, {"square": templates["square"]})[0].occlusion_fraction
                  for i in range(6)]
        self.assertEqual(widths, [.10, .25, .40, .10, .25, .40])

    def test_seeds_are_new_and_distinct(self):
        earlier = set(SPLIT_SEEDS.values()) | {641100, 641200, 641300, 661300, 671300, 641900, 64101, 64102, 64103}
        new = [TRAIN_SEED, VALIDATION_SEED, FROZEN_SHAPE_SEED, *TEST_SEEDS.values()]
        self.assertEqual(len(new), len(set(new)))
        self.assertTrue(set(new).isdisjoint(earlier))

    def test_familiar_data_contain_only_familiar_shapes(self):
        data = familiar_dataset(TRAIN_SEED, 10)
        familiar = [shape_mask(name, 15) for name in FAMILIAR_SHAPES]
        for occupancy in data["occupancy"]:
            rows, cols = np.nonzero(occupancy[0])
            crop = occupancy[0][rows.min():rows.min() + 15, cols.min():cols.min() + 15]
            self.assertTrue(any(np.array_equal(crop, f) for f in familiar))
        self.assertTrue(((data["frames"] >= 0) & (data["frames"] <= 1)).all())
        self.assertTrue((data["frames"][~data["masks"]] == 0).all())
        self.assertGreater(len({training_optics(TRAIN_SEED, i).turbidity for i in range(10)}), 1)
        self.assertEqual(array_sha256(*familiar_dataset(TRAIN_SEED, 10).values()), array_sha256(*data.values()))

    def test_reserved_shift_axes_stay_out_of_the_familiar_distribution(self):
        self.assertTrue(set(DIAGONAL_VELOCITIES).isdisjoint(CARDINAL_VELOCITIES))
        for index in range(200):
            draw = draw_scene(TRAIN_SEED, index)
            self.assertIn(draw.velocity, CARDINAL_VELOCITIES)
            self.assertTrue(.05 <= draw.occlusion_fraction <= .45)
        family = frozen_polygon_family()
        again = frozen_polygon_family()
        self.assertEqual(len(family), 8)
        for name, mask in family.items():
            np.testing.assert_array_equal(mask, again[name])
            self.assertTrue(is_connected(mask))
        protocol = ROOT / "research" / "stage_7_2" / "protocol.json"
        if protocol.exists():
            frozen = json.loads(protocol.read_text())["reserved_for_stage_7_6"]["frozen_polygon_sha256"]
            self.assertEqual(frozen, {name: array_sha256(mask) for name, mask in family.items()})

    def test_rendering_is_linear_in_object_radiance(self):
        """The identity the reference relies on: frame = b + (a - b) * blur(occupancy) before noise."""
        draw = draw_scene(TEST_SEEDS["7.2"], 0, occlusion_fraction=0.)
        latent = build_episode(draw, shape_mask("triangle", 15), "triangle", "test", 0)
        for config in CONDITIONS.values():
            frames = render_sensor(latent, dataclasses.replace(config, noise_std=0.)).frames
            water = np.asarray(config.water_rgb)
            object_t = transmission(np.array(draw.depth), config)
            background_t = transmission(np.array(8.), config)
            a = np.array(draw.color, dtype=np.float32) * object_t + water * (1 - object_t)
            b = BACKGROUND_RGB * background_t + water * (1 - background_t)
            sigma = config.scattering_sigma * config.turbidity
            for t in (0, 5):
                blurred = _blur(latent.occupancy[t][..., None].astype(float), sigma)
                np.testing.assert_allclose(frames[t], np.clip(b + (a - b) * blurred, 0, 1), atol=2e-6)

    def test_closed_form_radiance_integral_matches_numerical_integration(self):
        rng = np.random.default_rng(0)
        reference = object.__new__(SimulatorReference)
        reference.noise_sd = .05
        reference.prior_mean = np.array([.3, .2, .1])
        reference.prior_sd = np.array([.2, .15, .1])
        placements = rng.random((2, 40))
        residual = rng.normal(size=(40, 3)) * .05 + placements[0][:, None] * np.array([.35, .15, .12])
        closed = reference.log_evidence(placements @ residual, (placements ** 2).sum(1))
        grid = np.linspace(-2, 2, 40001)
        numeric = []
        for h in range(2):
            total = 0.
            for c in range(3):
                log_prior = -.5 * ((grid - reference.prior_mean[c]) / reference.prior_sd[c]) ** 2 - np.log(reference.prior_sd[c])
                log_lik = -.5 * ((residual[:, c][None] - grid[:, None] * placements[h][None]) ** 2).sum(1) / .05 ** 2
                joint = log_prior + log_lik
                total += joint.max() + np.log(np.exp(joint - joint.max()).sum())
            numeric.append(total)
        self.assertAlmostEqual(closed[0] - closed[1], numeric[0] - numeric[1], places=4)

    def test_reference_trajectories_follow_the_simulator(self):
        table = trajectory_table(15)
        free = 50
        for index in (3, 17):
            draw = draw_scene(TEST_SEEDS["7.2"], index)
            latent = build_episode(draw, shape_mask("square", 15), "square", "test", index)
            first = latent.states[0]
            row = CARDINAL_VELOCITIES.index(draw.velocity) * free * free + first.row * free + first.col
            self.assertEqual(table[row].tolist(), [s.row * free + s.col for s in latent.states])

    def test_reference_recovers_truth_in_a_clean_unoccluded_scene(self):
        templates = standard_templates(FAMILIAR_SHAPES)
        draw = draw_scene(TEST_SEEDS["7.2"], 1, occlusion_fraction=0.)
        latent = build_episode(draw, templates["square"], "square", "test", 1)
        packet = render_sensor(latent, CONDITIONS["clean"])
        out = SimulatorReference(templates, CONDITIONS["clean"]).run(packet.frames[:3], packet.masks[:3], {"familiar": 2})
        np.testing.assert_allclose(out["familiar"]["temporal"][2], latent.occupancy[2], atol=1e-6)
        np.testing.assert_allclose(out["familiar"]["frame"][0], latent.occupancy[0], atol=1e-6)
        self.assertGreater(out["familiar"]["shape_posterior"][2][0], .999)

    def test_metrics_are_undefined_not_zero(self):
        truth = np.zeros((2, 4, 4), dtype=bool)
        truth[0, 0, 0] = True
        everywhere = np.ones_like(truth)
        scores = region_scores(np.zeros(truth.shape), truth, everywhere)
        self.assertAlmostEqual(scores["balanced_brier"][0], .5)
        self.assertAlmostEqual(scores["brier"][0], 1 / 16)
        self.assertEqual(scores["recall"][0], 0.)
        self.assertTrue(np.isnan(scores["precision"][0]))
        for name in ("balanced_brier", "iou", "dice", "precision", "recall"):
            self.assertTrue(np.isnan(scores[name][1]), name)
        perfect = region_scores(truth.astype(float), truth, everywhere)
        self.assertEqual(perfect["iou"][0], 1.)
        self.assertEqual(perfect["brier"][1], 0.)
        self.assertIsNone(paired_bootstrap([np.nan], 10, 0)["mean"])

    def test_deep_region_receives_no_leaked_light(self):
        masks = np.ones((1, 4, 64), dtype=bool)
        masks[0, :, 10:26] = False
        self.assertEqual(np.nonzero(deep_unseen_region(masks)[0, 0])[0].tolist(), list(range(15, 21)))
        # An object hidden entirely in the deep region leaves every visible pixel unchanged,
        # even at high turbidity (blur kernel radius 5).
        draw = SceneDraw(20.5 / 50, 30.5 / 50, (0, 1), 3., (.9, .9, .9), 25, 26 / 64, (1, 2, 3))
        hidden = build_episode(draw, shape_mask("square", 15), "square", "test", 0)
        empty = build_episode(draw, np.zeros((15, 15), dtype=bool), "none", "test", 0)
        deep = deep_unseen_region(hidden.masks)
        self.assertTrue((hidden.occupancy[0] <= deep[0]).all())
        with_object = render_sensor(hidden, CONDITIONS["high"]).frames[0]
        without = render_sensor(empty, CONDITIONS["high"]).frames[0]
        np.testing.assert_array_equal(with_object[hidden.masks[0]], without[hidden.masks[0]])
        # One column further out, the object would leak light (sanity check of the margin).
        moved = build_episode(dataclasses.replace(draw, col_fraction=29.5 / 50), shape_mask("square", 15), "square", "test", 0)
        self.assertFalse(np.array_equal(render_sensor(moved, CONDITIONS["high"]).frames[0][moved.masks[0]],
                                        without[moved.masks[0]]))

    def test_familiar_completion_of_a_visible_square_is_the_square(self):
        latent = build_episode(draw_scene(TEST_SEEDS["7.2"], 2), shape_mask("square", 15), "square", "test", 2)
        templates = np.stack([shape_mask(name, 15) for name in FAMILIAR_SHAPES])
        completion = familiar_completion(latent.occupancy, np.ones_like(latent.masks), templates)
        np.testing.assert_array_equal(completion, latent.occupancy)

    def test_network_causality_and_matched_capacity(self):
        torch.manual_seed(0)
        frames = torch.rand(2, 5, 64, 64, 3)
        masks = torch.rand(2, 5, 64, 64) > .2
        self.assertEqual(parameter_count(PerceptionNet(temporal=True)), parameter_count(PerceptionNet(temporal=False)))
        for temporal in (True, False):
            torch.manual_seed(1)
            net = PerceptionNet(temporal=temporal).eval()
            with torch.no_grad():
                base = net(frames, masks)
                future = frames.clone()
                future[:, 3:] = torch.rand_like(future[:, 3:])
                torch.testing.assert_close(net(future, masks)[:, :3], base[:, :3])  # no peeking ahead
                past = frames.clone()
                past[:, :2] = torch.rand_like(past[:, :2])
                changed = (net(past, masks)[:, 2:] - base[:, 2:]).abs().max().item()
            if temporal:
                self.assertGreater(changed, 0.)  # the temporal model does use earlier frames
            else:
                self.assertEqual(changed, 0.)  # the frame-only model never does


if __name__ == "__main__":
    unittest.main(verbosity=2)
