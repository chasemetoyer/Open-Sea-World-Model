"""Stage 7.1-v2 tests: physical occluder ordering, equivalence to 7.1, no leakage, v2 reference maths.

Scenes come from explicit draws, the Stage 7.1 QA splits, the shared training
seed, or the dedicated unit-test seed SMOKE_SEEDS_V2["unit_tests"]. No test
renders the v2 test seed or any earlier stage's test seed.
"""
import dataclasses
import re
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.underwater_benchmark import (
    BACKGROUND_RGB, FAMILIAR_SHAPES, FROZEN_SHAPE_SEED, TEST_SEEDS, TRAIN_SEED, VALIDATION_SEED, SceneDraw,
    build_episode, draw_scene, familiar_dataset, standard_templates, training_optics,
)
from src.underwater_benchmark_v2 import (
    BOOTSTRAP_SEED_V2, RENDERERS, SMOKE_SEEDS_V2, TEST_SEED_V2, familiar_dataset_v2, paired_scene_both_renderers,
)
from src.underwater_environment import (
    CONDITIONS, SPLIT_SEEDS, OpticalConfig, _blur, generate_latent, render_sensor, shape_mask, transmission,
)
from src.underwater_environment_v2 import (
    OCCLUDER, OccluderConfig, composite_scene, occluder_radiance, render_sensor_v2, visible_part_only,
)
from src.underwater_reference import SimulatorReference
from src.underwater_reference_v2 import SimulatorReferenceV2, blur_matrix

ROOT = Path(__file__).resolve().parents[1]
UNIT_SEED = SMOKE_SEEDS_V2["unit_tests"]
# Not scanned for earlier use of the new seeds: this study's own files and the living Stage-7
# documents, which may legitimately describe this study later.
OWN_FILES = ("research/stage_7_1_v2/", "results/stage_7_1_v2/", "src/underwater_environment_v2.py",
             "src/underwater_benchmark_v2.py", "src/underwater_reference_v2.py", "experiments/stage_7_1_v2",
             "tests/test_stage_7_1_v2.py", "research/stage_7/protected_sha256_before_stage_7_1_v2.json",
             "research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md",
             "research/stage_7/STAGE_7_REPORT.md", "research/stage_7/hypothesis_status.json",
             "research/stage_7/completion_manifest.json")


def optics_to_check():
    """The three exact Stage 7.1 conditions plus two random training-distribution optics."""
    return [*CONDITIONS.values(), training_optics(UNIT_SEED, 0), training_optics(UNIT_SEED, 1)]


def radius(config):
    sigma = config.scattering_sigma * config.turbidity
    return int(np.ceil(3 * sigma)) if sigma > 0 else 0


def hidden_draw(col, start=25, width=26):
    """A square that moves with the strip (velocity (0, 1)), so it stays hidden in every frame."""
    return SceneDraw(20.5 / 50, (col + .5) / 50, (0, 1), 3., (.9, .9, .9), start, width / 64, (UNIT_SEED, 0, 2))


def partly_hidden_latents(count=6):
    """Unit-seed scenes (40% strip) in which the object is partly hidden in at least one frame."""
    found = []
    for index in range(200):
        draw = draw_scene(UNIT_SEED, index, occlusion_fraction=.40)
        latent = build_episode(draw, shape_mask(FAMILIAR_SHAPES[index % 2], 15), "x", "unit", index)
        partial = ((latent.occupancy & latent.masks).any((1, 2)) & (latent.occupancy & ~latent.masks).any((1, 2))).any()
        if partial:
            found.append(latent)
        if len(found) == count:
            return found
    raise AssertionError("not enough partly hidden scenes")


class EnvironmentV2Tests(unittest.TestCase):
    def test_occluder_is_a_valid_foreground_body(self):
        self.assertLess(OCCLUDER.depth, 2.)  # objects have depth U[2, 6)
        np.testing.assert_array_equal(np.asarray(OCCLUDER.albedo_rgb, dtype=np.float32), BACKGROUND_RGB)
        for bad in ({"depth": 2.}, {"depth": -1.}, {"depth": np.nan}, {"albedo_rgb": (1.2, 0, 0)}, {"albedo_rgb": (0, 0)}):
            with self.assertRaises(ValueError):
                OccluderConfig(**bad)

    def test_composite_only_replaces_strip_pixels(self):
        latent = partly_hidden_latents(1)[0]
        rgb, depth = composite_scene(latent)
        np.testing.assert_array_equal(rgb[latent.masks], latent.clean_rgb[latent.masks])
        np.testing.assert_array_equal(depth[latent.masks], latent.depth[latent.masks])
        self.assertTrue((rgb[~latent.masks] == np.asarray(OCCLUDER.albedo_rgb, dtype=np.float32)).all())
        self.assertTrue((depth[~latent.masks] == OCCLUDER.depth).all())

    def test_clean_condition_is_bit_identical_to_stage_7_1(self):
        latents = [generate_latent(split, index) for split, index in
                   (("train", 0), ("validation", 3), ("familiar_test", 1), ("heldout_test", 2))]
        for index, fraction in enumerate((.05, .25, .45, .40)):
            draw = draw_scene(UNIT_SEED, index, occlusion_fraction=fraction)
            latents.append(build_episode(draw, shape_mask("triangle", 15), "triangle", "unit", index))
        latents += partly_hidden_latents(2)
        for latent in latents:
            old = render_sensor(latent, CONDITIONS["clean"])
            new = render_sensor_v2(latent, CONDITIONS["clean"])
            np.testing.assert_array_equal(new.frames, old.frames)
            np.testing.assert_array_equal(new.masks, old.masks)
            np.testing.assert_array_equal(new.times, old.times)
            self.assertTrue((~latent.masks).any())  # the strip is present: equal despite the occluder

    def test_zero_width_occluder_is_bit_identical_to_stage_7_1_in_every_condition(self):
        for index in range(3):
            draw = draw_scene(UNIT_SEED, index, occlusion_fraction=0.)
            latent = build_episode(draw, shape_mask(FAMILIAR_SHAPES[index % 2], 15), "x", "unit", index)
            self.assertTrue(latent.masks.all())
            for config in optics_to_check():
                np.testing.assert_array_equal(render_sensor_v2(latent, config).frames, render_sensor(latent, config).frames)

    def test_object_behind_occluder_leaves_every_pixel_identical_to_an_empty_scene(self):
        """Required check: a fully hidden object changes nothing, at clean, low and high turbidity."""
        for col in (30, 26):  # deep inside the strip; one column from its left edge
            draw = hidden_draw(col)
            hidden = build_episode(draw, shape_mask("square", 15), "square", "unit", 0)
            empty = build_episode(draw, np.zeros((15, 15), dtype=bool), "none", "unit", 0)
            self.assertTrue(hidden.occupancy.any((1, 2)).all())                 # the object exists in every frame
            self.assertFalse((hidden.occupancy & hidden.masks).any())          # and is never visible
            for config in optics_to_check():
                with_object = render_sensor_v2(hidden, config).frames
                np.testing.assert_array_equal(with_object, render_sensor_v2(empty, config).frames)
            if col == 26:  # sensitivity: the frozen 7.1 renderer leaks this object's light into visible pixels
                leak = render_sensor(hidden, CONDITIONS["high"]).frames != render_sensor(empty, CONDITIONS["high"]).frames
                self.assertTrue(leak[np.broadcast_to(hidden.masks[..., None], leak.shape)].any())

    def test_frames_depend_only_on_the_visible_part_of_the_object(self):
        leaked = False
        for latent in partly_hidden_latents():
            trimmed = visible_part_only(latent)
            np.testing.assert_array_equal(trimmed.occupancy, latent.occupancy & latent.masks)
            for config in optics_to_check():
                np.testing.assert_array_equal(render_sensor_v2(latent, config).frames,
                                              render_sensor_v2(trimmed, config).frames)
            leaked |= not np.array_equal(render_sensor(latent, CONDITIONS["high"]).frames,
                                         render_sensor(trimmed, CONDITIONS["high"]).frames)
        self.assertTrue(leaked)  # in Stage 7.1 the hidden part does reach the visible pixels

    def test_pixels_beyond_the_blur_radius_of_the_strip_match_stage_7_1(self):
        columns = np.arange(64)
        for latent in partly_hidden_latents(3):
            for config in optics_to_check()[1:]:
                old, new = render_sensor(latent, config).frames, render_sensor_v2(latent, config).frames
                reach = radius(config)
                for t in range(len(old)):
                    strip = columns[~latent.masks[t].all(0)]
                    far = np.abs(columns[:, None] - strip[None]).min(1) > reach
                    np.testing.assert_array_equal(new[t][:, far], old[t][:, far])
                    near = ~far & latent.masks[t].all(0)
                    if config.turbidity > 0 and near.any():
                        self.assertFalse(np.array_equal(new[t][:, near], old[t][:, near]))  # occluder halo

    def test_noise_free_v2_frame_is_linear_in_the_object_radiance(self):
        """Identity used by the v2 reference: b + (a-b) blur(T and V) + (o-b) blur(not V), clipped."""
        for latent in partly_hidden_latents(2):
            depth = latent.states[0].depth
            color = latent.clean_rgb[latent.occupancy][0].astype(float)
            for config in optics_to_check():
                quiet = dataclasses.replace(config, noise_std=0.)
                frames = render_sensor_v2(latent, quiet).frames
                water = np.asarray(quiet.water_rgb)
                object_t, background_t = transmission(np.array(depth), quiet), transmission(np.array(8.), quiet)
                a = color * object_t + water * (1 - object_t)
                b = BACKGROUND_RGB * background_t + water * (1 - background_t)
                o = occluder_radiance(quiet)
                sigma = quiet.scattering_sigma * quiet.turbidity
                for t in (0, 6, 11):
                    seen = _blur((latent.occupancy[t] & latent.masks[t])[..., None].astype(float), sigma)
                    covered = _blur((~latent.masks[t])[..., None].astype(float), sigma)
                    expected = np.clip(b + (a - b) * seen + (o - b) * covered, 0, 1)
                    valid = latent.masks[t]
                    np.testing.assert_allclose(frames[t][valid], expected[valid], atol=2e-6)

    def test_paired_scene_renders_one_latent_with_both_renderers(self):
        templates = standard_templates(FAMILIAR_SHAPES)
        draw, episodes = paired_scene_both_renderers(UNIT_SEED, 2, templates)
        self.assertAlmostEqual(draw.occlusion_fraction, .40)
        square = episodes["square"][0]
        for name, (latent, packets) in episodes.items():
            self.assertEqual(set(packets), set(RENDERERS))
            np.testing.assert_array_equal(latent.masks, square.masks)
            np.testing.assert_array_equal(packets["7.1"]["clean"].frames, packets["v2"]["clean"].frames)
            for condition in CONDITIONS:
                np.testing.assert_array_equal(packets["7.1"][condition].masks, packets["v2"][condition].masks)
                np.testing.assert_array_equal(packets["v2"][condition].frames, render_sensor_v2(latent, CONDITIONS[condition]).frames)

    def test_v2_training_data_use_the_stage_7_2_scenes(self):
        old, new = familiar_dataset(TRAIN_SEED, 4), familiar_dataset_v2(TRAIN_SEED, 4)
        np.testing.assert_array_equal(new["occupancy"], old["occupancy"])
        np.testing.assert_array_equal(new["masks"], old["masks"])
        self.assertTrue(((new["frames"] >= 0) & (new["frames"] <= 1)).all())
        self.assertTrue((new["frames"][~new["masks"]] == 0).all())
        self.assertFalse(np.array_equal(new["frames"], old["frames"]))  # training optics are always turbid

    def test_new_seeds_were_never_used_before(self):
        seeds = [TEST_SEED_V2, BOOTSTRAP_SEED_V2, *SMOKE_SEEDS_V2.values()]
        self.assertEqual(len(seeds), len(set(seeds)))
        earlier = set(TEST_SEEDS.values()) | set(SPLIT_SEEDS.values()) | {TRAIN_SEED, VALIDATION_SEED, FROZEN_SHAPE_SEED}
        self.assertTrue(set(seeds).isdisjoint(earlier))
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in seeds) + r")\b")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                if (path.is_file() and path.suffix in (".py", ".json", ".md", ".txt", ".log")
                        and "__pycache__" not in path.parts and not name.startswith(OWN_FILES)):
                    if pattern.search(path.read_text(errors="ignore")):
                        hits.append(name)
        self.assertEqual(hits, [])


class ReferenceV2Tests(unittest.TestCase):
    def test_blur_matrix_reproduces_the_stage_7_1_blur(self):
        image = np.random.default_rng(UNIT_SEED).random((64, 64))
        for sigma in (0., .42, 1.2, 1.44, 1.9):
            matrix = blur_matrix(sigma)
            np.testing.assert_allclose(matrix @ image @ matrix.T, _blur(image[..., None], sigma)[..., 0], atol=1e-12)

    def test_sufficient_statistics_match_brute_force(self):
        rng = np.random.default_rng(UNIT_SEED)
        templates = standard_templates(FAMILIAR_SHAPES)
        frame = rng.uniform(0, 1, (64, 64, 3)).astype(np.float32)
        mask = np.ones((64, 64), dtype=bool)
        mask[:, [60, 61, 62, 63, *range(0, 12)]] = False  # a strip that wraps around the image border
        positions = [(0, 0), (0, 49), (49, 0), (49, 49), (20, 5), (31, 40), (7, 46), (25, 12)]
        for name in ("clean", "low", "high"):
            config = CONDITIONS[name]
            sigma = config.scattering_sigma * config.turbidity
            reference = SimulatorReferenceV2(templates, config)
            s1, s2 = reference.frame_statistics(frame, mask)
            covered = _blur((~mask)[..., None].astype(float), sigma)
            residual = (frame - reference.background - (reference.occluder - reference.background) * covered) * mask[..., None]
            np.testing.assert_allclose(reference.residual(frame, mask), residual, atol=1e-12)
            for j, template in enumerate(reference.templates):
                for r, c in positions:
                    placement = np.zeros((64, 64))
                    placement[r:r + 15, c:c + 15] = template
                    phi = _blur((placement * mask)[..., None], sigma)[..., 0]
                    index = r * reference.free + c
                    np.testing.assert_allclose(s1[j, index], (residual * (phi * mask)[..., None]).sum((0, 1)), rtol=1e-9, atol=1e-9)
                    np.testing.assert_allclose(s2[j, index], (phi ** 2 * mask).sum(), rtol=1e-9, atol=1e-9)

    def test_reference_equals_the_stage_7_2_reference_in_clean_water(self):
        templates = standard_templates(FAMILIAR_SHAPES)
        latent = partly_hidden_latents(1)[0]
        packet = render_sensor_v2(latent, CONDITIONS["clean"])
        old = SimulatorReference(templates, CONDITIONS["clean"]).run(packet.frames, packet.masks, {"familiar": 2})
        new = SimulatorReferenceV2(templates, CONDITIONS["clean"]).run(packet.frames, packet.masks, {"familiar": 2})
        for key in ("frame", "temporal", "shape_posterior"):
            np.testing.assert_allclose(new["familiar"][key], old["familiar"][key], atol=1e-4)

    def test_reference_recovers_a_visible_object_at_high_turbidity(self):
        templates = standard_templates(FAMILIAR_SHAPES)
        draw = draw_scene(UNIT_SEED, 1, occlusion_fraction=.25)
        latent = build_episode(draw, templates["triangle"], "triangle", "unit", 1)
        packet = render_sensor_v2(latent, CONDITIONS["high"])
        out = SimulatorReferenceV2(templates, CONDITIONS["high"]).run(packet.frames, packet.masks, {"familiar": 2})
        self.assertGreater(out["familiar"]["shape_posterior"][-1][1], .99)
        predicted, truth = out["familiar"]["temporal"][-1] >= .5, latent.occupancy[-1]
        self.assertGreater((predicted & truth).sum() / (predicted | truth).sum(), .9)

    def test_reference_rejects_masks_that_are_not_column_strips(self):
        reference = SimulatorReferenceV2(standard_templates(FAMILIAR_SHAPES), CONDITIONS["low"])
        mask = np.ones((64, 64), dtype=bool)
        mask[3, 3] = False
        with self.assertRaises(ValueError):
            reference.frame_statistics(np.zeros((64, 64, 3), dtype=np.float32), mask)


if __name__ == "__main__":
    unittest.main(verbosity=2)
