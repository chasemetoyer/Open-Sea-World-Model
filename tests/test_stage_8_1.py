"""Stage 8.1 acoustic environment: one test group per validation requirement (unit-test seed only)."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import experiments.stage_8_1 as runner
from experiments import stage_7_7a, stage_7_7b, stage_7_7c, stage_7_7d, stage_7_7e
from experiments import stage_7_7c_train as training
from src.underwater_benchmark import (
    FROZEN_SHAPE_SEED, TEST_SEEDS, TRAIN_SEED, VALIDATION_SEED, build_episode, draw_scene, frozen_polygon_family,
)
from src.underwater_benchmark_v2 import BOOTSTRAP_SEED_V2, SMOKE_SEEDS_V2, TEST_SEED_V2
from src.underwater_discovery import auroc
from src.underwater_environment import CONDITIONS, SPLIT_SEEDS, shape_mask
from src.underwater_environment_v2 import render_sensor_v2
from src.underwater_multimodal import (
    SMOKE_SEEDS_8_1, SONAR_POSES, VALIDATION_SEED_8_1, check_tall_objects, multimodal_scene,
)
from src.underwater_retest_v2 import BOOTSTRAP_SEEDS_RETEST, SAMPLING_SEED_RETEST, SMOKE_SEEDS_RETEST, TEST_SEEDS_RETEST
from src.underwater_sonar import (
    ACOUSTIC_CONDITIONS, DEFAULT_POSE, PIXEL_SIZE, TILE, AcousticCondition, SonarConfig, SonarPose, acoustic_streams,
    aperture_pattern, fan_geometry, first_hits, half_power_point, pixel_centres, polar_to_world, render_sonar,
    surface_incidence, wall_energy, world_to_pixel, world_to_polar,
)

UNIT_SEED = SMOKE_SEEDS_8_1["unit_tests"]
CONFIG = SonarConfig()
OWN_FILES = runner.OWN_FILES
EARLIER_SEEDS = (set(TEST_SEEDS.values()) | set(SPLIT_SEEDS.values()) | {TRAIN_SEED, VALIDATION_SEED, FROZEN_SHAPE_SEED}
                 | {TEST_SEED_V2, BOOTSTRAP_SEED_V2, *SMOKE_SEEDS_V2.values()}
                 | {*TEST_SEEDS_RETEST.values(), *BOOTSTRAP_SEEDS_RETEST.values(), SAMPLING_SEED_RETEST,
                    *SMOKE_SEEDS_RETEST.values()}
                 | {stage_7_7a.TEST_SEED_7_7A, stage_7_7a.BOOTSTRAP_SEED_7_7A, *stage_7_7a.SMOKE_SEEDS_7_7A.values()}
                 | set(stage_7_7a.NETWORK_SEEDS)
                 | {stage_7_7b.TEST_SEED_7_7B, stage_7_7b.BOOTSTRAP_SEED_7_7B, *stage_7_7b.SMOKE_SEEDS_7_7B.values()}
                 | {stage_7_7c.TEST_SEED_7_7C, stage_7_7c.BOOTSTRAP_SEED_7_7C, stage_7_7c.TEST_SHAPES_SEED_7_7C,
                    *stage_7_7c.SMOKE_SEEDS_7_7C.values(), training.LIBRARY_SEED_7_7C, training.VALIDATION_SHAPES_SEED_7_7C,
                    *training.NETWORK_SEEDS_7_7C, training.SMOKE_TRAINING_SEED_7_7C}
                 | {stage_7_7d.TEST_SEED_7_7D, stage_7_7d.BOOTSTRAP_SEED_7_7D, stage_7_7d.TEST_SHAPES_SEED_7_7D,
                    *stage_7_7d.SMOKE_SEEDS_7_7D.values()}
                 | {stage_7_7e.TEST_SEED_7_7E, stage_7_7e.BOOTSTRAP_SEED_7_7E, stage_7_7e.TEST_SHAPES_SEED_7_7E,
                    *stage_7_7e.SMOKE_SEEDS_7_7E.values()})
SPECKLE_ONLY = AcousticCondition(speckle=True, snr_db=None, false_returns_per_ping=0., extra_attenuation_db_per_m=0.)


def episode_with(occupancy, index=0, seed=UNIT_SEED):
    """A real latent episode of the unit-test seed with its occupancy replaced by hand-built geometry."""
    base = build_episode(draw_scene(seed, index), shape_mask("square", 15), "square", "unit", index)
    occupancy = np.asarray(occupancy, dtype=bool)
    return replace(base, occupancy=occupancy[None] if occupancy.ndim == 2 else occupancy)


def block(row, col, height, width=None):
    mask = np.zeros((64, 64), dtype=bool)
    mask[row:row + height, col:col + (height if width is None else width)] = True
    return mask


def unit_scene():
    return multimodal_scene(UNIT_SEED, 0, frozen_polygon_family())


def to_linear(display, pose, config=CONFIG):
    """Invert the display mapping for unclipped cells (NaN where clipped)."""
    geometry = fan_geometry(config, pose)
    level = display.astype(np.float64) * config.dynamic_range_db - config.dynamic_range_db + config.headroom_db
    linear = geometry.reference * 10 ** (level / 10) / geometry.gain[:, None]
    return np.where((display > 0) & (display < 1), linear, np.nan)


def random_poses(rng, count):
    poses = []
    for _ in range(count):
        angle = rng.uniform(0, 2 * np.pi)
        radius = rng.uniform(5.5, 7.)
        x, y = TILE / 2 + radius * np.cos(angle), TILE / 2 + radius * np.sin(angle)
        heading = np.degrees(np.arctan2(TILE / 2 - y, TILE / 2 - x)) + rng.uniform(-15, 15)
        poses.append(SonarPose(float(x), float(y), float(heading)))
    return poses


class RangeBearingTests(unittest.TestCase):
    def test_transforms_round_trip(self):
        rng = np.random.default_rng(UNIT_SEED)
        x, y = rng.uniform(-5, 12, 500), rng.uniform(-5, 12, 500)
        for pose in [*SONAR_POSES.values(), *random_poses(rng, 3)]:
            r, b = world_to_polar(x, y, pose)
            x2, y2 = polar_to_world(r, b, pose)
            np.testing.assert_allclose(x2, x, atol=1e-9)
            np.testing.assert_allclose(y2, y, atol=1e-9)
        cx, cy = pixel_centres()
        row, col = world_to_pixel(cx, cy)
        np.testing.assert_allclose(row, np.mgrid[:64, :64][0] + .5, atol=1e-12)
        np.testing.assert_allclose(col, np.mgrid[:64, :64][1] + .5, atol=1e-12)

    def test_starboard_is_a_positive_bearing(self):
        pose = SonarPose(3.2, 8.8, -90.)                    # facing up the image (north); starboard is east (+x)
        self.assertGreater(world_to_polar(4.2, 5.0, pose)[1], 0)
        self.assertLess(world_to_polar(2.2, 5.0, pose)[1], 0)
        self.assertAlmostEqual(float(world_to_polar(3.2, 5.0, pose)[1]), 0., places=12)

    def test_single_pixel_targets_peak_at_their_range_and_bearing(self):
        rng = np.random.default_rng(UNIT_SEED)
        for pose in [*SONAR_POSES.values(), *random_poses(rng, 1)]:
            geometry = fan_geometry(CONFIG, pose)
            checked = 0
            for _ in range(40):
                row, col = (int(v) for v in rng.integers(0, 64, 2))
                cx, cy = (col + .5) * PIXEL_SIZE, (row + .5) * PIXEL_SIZE
                r, b = world_to_polar(cx, cy, pose)
                if not (CONFIG.min_range + .2 < r < CONFIG.max_range - .2 and abs(b) < np.radians(55)):
                    continue
                _, truth = render_sonar(episode_with(block(row, col, 1)), pose, CONFIG, {"clean": ACOUSTIC_CONDITIONS["clean"]})
                image = truth.object_intensity[0]
                i, k = np.unravel_index(np.argmax(image), image.shape)
                px, py = polar_to_world(geometry.bin_ranges[i], geometry.beam_bearings[k], pose)
                # distance from the peak cell's centre to the pixel square
                dx = max(col * PIXEL_SIZE - px, 0, px - (col + 1) * PIXEL_SIZE)
                dy = max(row * PIXEL_SIZE - py, 0, py - (row + 1) * PIXEL_SIZE)
                tolerance = .05 + geometry.bin_ranges[i] * np.radians(CONFIG.aperture_deg / CONFIG.beams)
                self.assertLessEqual(np.hypot(dx, dy), tolerance)
                checked += 1
            self.assertGreater(checked, 10)

    def test_first_hits_match_an_independent_grid_traversal(self):
        rng = np.random.default_rng(UNIT_SEED)
        polygons = frozen_polygon_family()
        shapes = [shape_mask("square", 15), shape_mask("triangle", 20), shape_mask("crescent", 15),
                  shape_mask("chevron", 15), polygons["polygon_3"]]
        for pose in [*SONAR_POSES.values(), *random_poses(rng, 4)]:
            directions = fan_geometry(CONFIG, pose).directions
            for template in shapes:
                mask = np.zeros((64, 64), dtype=bool)
                r0, c0 = (int(v) for v in rng.integers(0, 64 - len(template), 2))
                mask[r0:r0 + len(template), c0:c0 + len(template)] = template
                slab, _ = first_hits(mask, pose, directions)
                traversal, _ = runner.traversal_hits(mask, pose)
                np.testing.assert_array_equal(np.isfinite(slab), np.isfinite(traversal))
                finite = np.isfinite(slab)
                self.assertLessEqual(np.max(np.abs(slab[finite] - traversal[finite]), initial=0.), 1e-9)

    def test_rotating_scene_and_pose_by_90_degrees_gives_the_same_image(self):
        mask = np.zeros((64, 64), dtype=bool)
        mask[20:35, 18:33] = shape_mask("triangle", 15)
        pose = SONAR_POSES["south"]
        rotated_pose = SonarPose(pose.y, TILE - pose.x, pose.heading_deg - 90.)
        a, ta = render_sonar(episode_with(mask), pose)
        b, tb = render_sonar(episode_with(np.rot90(mask)), rotated_pose)
        np.testing.assert_allclose(tb.clean_intensity, ta.clean_intensity, rtol=1e-9, atol=1e-30)
        for name in ACOUSTIC_CONDITIONS:
            np.testing.assert_allclose(b[name].images, a[name].images, atol=1e-6)


class ShadowTests(unittest.TestCase):
    def frame_checks(self, mask, pose):
        latent = episode_with(mask)
        packets, truth = render_sonar(latent, pose)
        return runner.frame_checks(0, latent, truth, packets, pose, CONFIG, fan_geometry(CONFIG, pose)), truth

    def test_clean_cells_behind_hits_are_exactly_zero_and_cells_in_front_are_positive(self):
        for pose in SONAR_POSES.values():
            for template in (shape_mask("square", 20), shape_mask("crescent", 15)):
                mask = np.zeros((64, 64), dtype=bool)
                mask[25:25 + len(template), 22:22 + len(template)] = template
                checks, _ = self.frame_checks(mask, pose)
                self.assertGreater(checks["s_behind_cells"], 0)
                self.assertTrue(checks["s_zero_ok"])
                self.assertTrue(checks["s_positive_ok"])

    def test_shadow_edges_are_the_extreme_corner_bearings(self):
        rng = np.random.default_rng(UNIT_SEED)
        for pose in SONAR_POSES.values():
            for template in (shape_mask("square", 15), shape_mask("chevron", 15), shape_mask("triangle", 10)):
                mask = np.zeros((64, 64), dtype=bool)
                r0, c0 = (int(v) for v in rng.integers(5, 40, 2))
                mask[r0:r0 + len(template), c0:c0 + len(template)] = template
                checks, _ = self.frame_checks(mask, pose)
                self.assertTrue(checks["in_fan"])
                self.assertTrue(checks["s_edges_ok"])

    def test_visibility_is_contiguous_and_ends_at_the_first_hit(self):
        """The renderer's own categories: along every beam, once in shadow, never seafloor again farther out; shadow
        only on beams whose rays hit, and never before the nearest hit of the beam."""
        for pose in SONAR_POSES.values():
            mask = np.zeros((64, 64), dtype=bool)
            mask[20:35, 18:33] = shape_mask("crescent", 15)
            _, truth = render_sonar(episode_with(mask), pose)
            categories, rng = truth.categories[0], truth.first_hit_range[0]
            geometry = fan_geometry(CONFIG, pose)
            shadow_seen = np.maximum.accumulate(categories == 2, axis=0)
            self.assertFalse((shadow_seen & (categories == 0)).any())
            beam_rng = rng.reshape(CONFIG.beams, CONFIG.rays_per_beam)
            for b in np.nonzero((categories == 2).any(0))[0]:
                self.assertTrue(np.isfinite(beam_rng[b]).all())
                first_shadow = geometry.bin_ranges[np.argmax(categories[:, b] == 2)]
                self.assertGreaterEqual(first_shadow + CONFIG.fine_range_step, beam_rng[b].min())
            self.assertGreater((categories == 2).sum(), 0)

    def test_shadows_point_away_from_the_sonar_and_move_with_object_and_pose(self):
        mask = block(26, 26, 12)
        centroids = {}
        for name, pose in SONAR_POSES.items():
            if name == "northeast":
                continue
            _, truth = render_sonar(episode_with(np.stack([mask, np.roll(mask, 6, 1)])), pose)
            cx, cy = pixel_centres()
            for t in range(2):
                shadow = truth.shadow_fraction[t] > .5
                shadow &= ~np.stack([mask, np.roll(mask, 6, 1)])[t]
                sx, sy = cx[shadow].mean(), cy[shadow].mean()
                ox, oy = cx[np.stack([mask, np.roll(mask, 6, 1)])[t]].mean(), cy[np.stack([mask, np.roll(mask, 6, 1)])[t]].mean()
                # the shadow lies farther from the sonar than the object, along the line of sight
                to_object = np.array([ox - pose.x, oy - pose.y])
                self.assertGreater(np.dot([sx - ox, sy - oy], to_object), 0)
                centroids[(name, t)] = (sx, sy)
        self.assertGreater(centroids[("south", 1)][0], centroids[("south", 0)][0])    # object moved east: so does its shadow
        self.assertLess(centroids[("south", 0)][1], 26 * PIXEL_SIZE)                   # south sonar: shadow to the north
        self.assertGreater(centroids[("west", 0)][0], 38 * PIXEL_SIZE)                 # west sonar: shadow to the east


class LeakageTests(unittest.TestCase):
    def assert_same_packets(self, a, b):
        for name in a:
            self.assertEqual(hashlib.sha256(a[name].images.tobytes()).hexdigest(),
                             hashlib.sha256(b[name].images.tobytes()).hexdigest(), name)

    def test_hollowed_and_shadow_filled_objects_give_identical_packets(self):
        scene = unit_scene()
        for family in ("familiar", "geometry", "scale_20", "polygons"):
            latent = scene[family][0][1]
            for pose in SONAR_POSES.values():
                base, truth = render_sonar(latent, pose)
                hollowed = np.stack([runner.hollow(latent.occupancy[t], pose, CONFIG, truth.hit_pixel[t]) for t in range(12)])
                filled = np.stack([runner.shadow_fill(latent.occupancy[t], pose) for t in range(12)])
                self.assertLess(hollowed.sum(), latent.occupancy.sum())
                self.assertGreater(filled.sum(), latent.occupancy.sum())
                self.assert_same_packets(base, render_sonar(replace(latent, occupancy=hollowed), pose, with_truth=False)[0])
                self.assert_same_packets(base, render_sonar(replace(latent, occupancy=filled), pose, with_truth=False)[0])

    def test_a_second_object_in_the_shadow_is_invisible(self):
        pose = SONAR_POSES["south"]
        front = block(36, 24, 15)
        hidden = block(12, 27, 6)                           # directly behind the first object, well inside its shadow
        self.assertTrue(runner.shadow_fill(front, pose)[hidden].all())
        a = render_sonar(episode_with(front), pose, with_truth=False)[0]
        b = render_sonar(episode_with(front | hidden), pose, with_truth=False)[0]
        self.assert_same_packets(a, b)

    def test_an_object_outside_the_fan_equals_an_empty_scene(self):
        pose = SonarPose(3.2, 8.8, 90.)                     # facing away from the tile
        empty = render_sonar(episode_with(np.zeros((64, 64), dtype=bool)), pose, with_truth=False)[0]
        other = render_sonar(episode_with(block(20, 20, 15)), pose, with_truth=False)[0]
        self.assert_same_packets(empty, other)

    def test_fields_the_sonar_must_not_read_do_not_change_packets(self):
        latent = unit_scene()["combined"][1][1]
        for pose in SONAR_POSES.values():
            self.assert_same_packets(render_sonar(latent, pose, with_truth=False)[0],
                                     render_sonar(runner.perturbed_fields(latent), pose, with_truth=False)[0])

    def test_positive_controls_the_invariance_tests_can_detect_a_leak(self):
        pose = SONAR_POSES["south"]
        mask = np.zeros((64, 64), dtype=bool)
        mask[22:37, 24:39] = shape_mask("crescent", 15)
        geometry = fan_geometry(CONFIG, pose)
        rng, pixel = first_hits(mask, pose, geometry.directions)
        hit = np.isfinite(rng)
        points = np.array([pose.x, pose.y]) + np.where(hit, rng, 0.)[:, None] * geometry.directions
        hollowed = runner.hollow(mask, pose, CONFIG, pixel)

        def smoothed_mask_incidence(occupancy):
            kernel = np.exp(-.5 * (np.arange(-3, 4) / 1.5) ** 2)
            smooth = occupancy.astype(float)
            for axis in (0, 1):
                smooth = np.apply_along_axis(lambda v: np.convolve(v, kernel / kernel.sum(), "same"), axis, smooth)
            gy, gx = np.gradient(smooth)
            row, col = world_to_pixel(points[hit, 0], points[hit, 1])
            r, c = np.clip(row.astype(int), 0, 63), np.clip(col.astype(int), 0, 63)
            normal = -np.stack([gx[r, c], gy[r, c]], 1)
            normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-12
            return np.arccos(np.clip(np.abs((normal * geometry.directions[hit]).sum(1)), 0, 1))

        # the leaky variant changes when hidden geometry changes; the visible-surface fit does not
        self.assertGreater(np.abs(smoothed_mask_incidence(mask) - smoothed_mask_incidence(hollowed)).max(), 1e-3)
        rng_h, _ = first_hits(hollowed, pose, geometry.directions)
        hit_h = np.isfinite(rng_h)
        points_h = np.array([pose.x, pose.y]) + np.where(hit_h, rng_h, 0.)[:, None] * geometry.directions
        np.testing.assert_array_equal(surface_incidence(points_h, hit_h, geometry.directions, CONFIG),
                                      surface_incidence(points, hit, geometry.directions, CONFIG))
        # and removing one observed surface pixel changes the packets
        observed = pixel[hit][len(pixel[hit]) // 2]
        toggled = mask.copy()
        toggled[observed[0], observed[1]] = False
        a = render_sonar(episode_with(mask), pose, with_truth=False)[0]
        b = render_sonar(episode_with(toggled), pose, with_truth=False)[0]
        self.assertFalse(np.array_equal(a["clean"].images, b["clean"].images))

    def test_random_draws_do_not_depend_on_the_shape(self):
        scene = unit_scene()
        square, triangle = scene["familiar"][0][1], scene["familiar"][1][1]
        for a, b in zip(acoustic_streams(square), acoustic_streams(triangle)):
            np.testing.assert_array_equal(a.random(16), b.random(16))
        empty = np.zeros_like(square.occupancy)
        self.assert_same_packets(render_sonar(replace(square, occupancy=empty), with_truth=False)[0],
                                 render_sonar(replace(triangle, occupancy=empty), with_truth=False)[0])


class DegradationTests(unittest.TestCase):
    def test_raw_echoes_follow_spreading_and_absorption(self):
        geometry = fan_geometry(CONFIG, DEFAULT_POSE)
        r = np.array([2.5, 4., 7.5, 9.5])
        energy = wall_energy(r, np.zeros(4), 1., CONFIG, geometry)
        alpha0 = CONFIG.absorption_db_per_m
        expected_ratio = (r / r[0]) ** -3 * 10 ** (-2 * alpha0 * (r - r[0]) / 10)
        np.testing.assert_allclose(energy / energy[0], expected_ratio, rtol=1e-12)
        k = np.searchsorted(geometry.fine_ranges, r)
        rf = geometry.fine_ranges[k]
        grazing = CONFIG.altitude ** 2 / (CONFIG.altitude ** 2 + rf ** 2)
        floor_ratio = geometry.floor_energy[k] / geometry.floor_energy[k[0]]
        np.testing.assert_allclose(floor_ratio, grazing / grazing[0] * (rf / rf[0]) ** -3
                                   * 10 ** (-2 * alpha0 * (rf - rf[0]) / 10), rtol=1e-12)

    def test_condition_differences_are_exact(self):
        pose = SONAR_POSES["south"]
        latent = episode_with(block(30, 20, 20))
        conditions = {"clean": ACOUSTIC_CONDITIONS["clean"],
                      "attenuated": AcousticCondition(False, None, 0., .5),
                      "standard": ACOUSTIC_CONDITIONS["standard"],
                      "noisier": AcousticCondition(True, 0., 1., 0.)}
        packets, truth = render_sonar(latent, pose, CONFIG, conditions)
        geometry = fan_geometry(CONFIG, pose)
        clean, att = packets["clean"].images[0].astype(float), packets["attenuated"].images[0].astype(float)
        ok = (clean > 0) & (clean < 1) & (att > 0) & (att < 1)
        expected = -2 * .5 * geometry.bin_ranges[:, None] / CONFIG.dynamic_range_db * np.ones_like(clean)
        np.testing.assert_allclose((att - clean)[ok], expected[ok], atol=2e-6)
        checks = runner.frame_checks(0, latent, truth, packets, pose, CONFIG, geometry)
        self.assertGreater(checks["s_behind_cells"], 0)
        behind = truth.clean_intensity[0] == 0             # shadow cells: receiver noise only
        a, b = packets["standard"].images[0].astype(float), packets["noisier"].images[0].astype(float)
        ok = behind & (a > 0) & (a < 1) & (b > 0) & (b < 1)
        self.assertGreater(ok.sum(), 50)
        np.testing.assert_allclose((b - a)[ok], 10. / CONFIG.dynamic_range_db, atol=2e-6)

    def test_beam_width_is_set_and_cross_range_footprint_grows_with_range(self):
        for shading in ("hann", "uniform"):
            f = half_power_point(shading)
            self.assertAlmostEqual(float(aperture_pattern(f, shading) ** 2), .5, places=9)
            # the implemented taps: the power pattern over fine-ray offsets has its -3 dB points at +-beamwidth / 2
            geometry = fan_geometry(replace(CONFIG, shading=shading), DEFAULT_POSE)
            c = (CONFIG.rays_per_beam - 1) / 2
            angle = np.degrees((c - geometry.beam_offsets) * geometry.ray_step)
            order = np.argsort(angle)
            angle, power = angle[order], geometry.beam_weights[order] ** 2
            main = np.abs(angle) <= 1.
            above = angle[main][power[main] >= .5]
            step = np.degrees(geometry.ray_step)
            self.assertLessEqual(abs((above.max() - above.min()) - CONFIG.beamwidth_deg), 2 * step)
        widths = []
        pose = SONAR_POSES["south"]
        geometry = fan_geometry(CONFIG, pose)
        for row in (60, 30, 2):                             # near, middle and far single-pixel targets
            _, truth = render_sonar(episode_with(block(row, 32, 1)), pose, CONFIG, {"clean": ACOUSTIC_CONDITIONS["clean"]})
            image = truth.object_intensity[0]
            i, k = np.unravel_index(np.argmax(image), image.shape)
            near = np.abs(geometry.beam_bearings - geometry.beam_bearings[k]) <= np.radians(4)
            weight = image[i, near] / image[i, near].sum()
            centre = (weight * geometry.beam_bearings[near]).sum()
            angular_rms = np.sqrt((weight * (geometry.beam_bearings[near] - centre) ** 2).sum())
            widths.append(angular_rms * geometry.bin_ranges[i])  # cross-range RMS footprint (m)
        self.assertTrue(widths[0] < widths[1] < widths[2], widths)

    def test_separability_falls_with_degradation_and_shadow_contrast_falls_with_range(self):
        scene = unit_scene()
        geometry = fan_geometry(CONFIG, DEFAULT_POSE)
        near = np.broadcast_to((geometry.bin_ranges < runner.NEAR_FAR_RANGE)[None, :, None], (12, CONFIG.range_bins, CONFIG.beams))
        cells = {name: {key: [] for key in ("floor", "object", "shadow_near", "shadow_far", "floor_near", "floor_far")}
                 for name in ACOUSTIC_CONDITIONS}
        for family in ("familiar", "scale_20", "motion", "geometry"):
            for _, latent, _ in scene[family]:
                packets, truth = render_sonar(latent, DEFAULT_POSE)
                c = truth.categories
                pure = [runner.pure_cells(truth.first_hit_range[t], geometry, CONFIG) for t in range(12)]
                behind, lit = np.stack([p[0] for p in pure]), np.stack([p[1] for p in pure])
                for name in ACOUSTIC_CONDITIONS:
                    image = packets[name].images
                    cells[name]["floor"].append(image[c == 0])
                    cells[name]["object"].append(image[c == 1])
                    cells[name]["shadow_near"].append(image[behind & near])
                    cells[name]["shadow_far"].append(image[behind & ~near])
                    cells[name]["floor_near"].append(image[lit & near])
                    cells[name]["floor_far"].append(image[lit & ~near])
        v = {name: {key: np.concatenate(parts) for key, parts in d.items()} for name, d in cells.items()}
        by_condition = {name: auroc(v[name]["floor"], v[name]["object"]) for name in v}
        self.assertGreaterEqual(by_condition["clean"], by_condition["standard"])
        self.assertGreater(by_condition["standard"], by_condition["degraded"])
        for name in ("standard", "degraded"):
            near_contrast = auroc(v[name]["shadow_near"], v[name]["floor_near"])
            far_contrast = auroc(v[name]["shadow_far"], v[name]["floor_far"])
            self.assertGreater(near_contrast, far_contrast, name)


class AlignmentTests(unittest.TestCase):
    def test_hits_lie_on_the_pixel_edge_facing_the_sonar(self):
        rng = np.random.default_rng(UNIT_SEED)
        for pose in [*SONAR_POSES.values(), *random_poses(rng, 2)]:
            mask = np.zeros((64, 64), dtype=bool)
            mask[18:33, 22:37] = shape_mask("chevron", 15)
            geometry = fan_geometry(CONFIG, pose)
            r, _ = first_hits(mask, pose, geometry.directions)
            hit = np.isfinite(r)
            for delta, expected in ((1e-6, True), (-1e-6, False)):
                x, y = polar_to_world(r[hit] + delta, geometry.ray_bearings[hit], pose)
                row, col = world_to_pixel(x, y)
                self.assertTrue((mask[row.astype(int), col.astype(int)] == expected).all())

    def test_scan_converted_returns_land_on_the_object(self):
        scene = unit_scene()
        for family in runner.FAMILIES:
            latent = scene[family][0][1]
            for name, pose in SONAR_POSES.items():
                packets, truth = render_sonar(latent, pose)
                geometry = fan_geometry(CONFIG, pose)
                for t in (0, 6, 11):
                    checks = runner.frame_checks(t, latent, truth, packets, pose, CONFIG, geometry)
                    if checks["in_fan"]:
                        self.assertLessEqual(checks["a_centroid_error"], .05, (family, name, t))
                        self.assertTrue(checks["a_bright_ok"], (family, name, t))

    def test_default_fans_cover_the_whole_camera_tile(self):
        for name in ("south", "west"):
            _, truth = render_sonar(episode_with(np.zeros((64, 64), dtype=bool)), SONAR_POSES[name])
            self.assertTrue((truth.window_fraction == 1).all(), name)


class DeterminismTests(unittest.TestCase):
    def test_repeat_and_reverse_order_renders_are_identical(self):
        scene = unit_scene()
        a, b = scene["familiar"][0][1], scene["geometry"][1][1]
        first = [render_sonar(a, with_truth=False)[0], render_sonar(b, with_truth=False)[0]]
        second = [render_sonar(b, with_truth=False)[0], render_sonar(a, with_truth=False)[0]][::-1]
        for x, y in zip(first, second):
            self.assertEqual(runner.packet_digest(x), runner.packet_digest(y))

    def test_pinned_digest(self):
        latent = unit_scene()["familiar"][0][1]
        digest = runner.packet_digest(render_sonar(latent, SONAR_POSES["south"], with_truth=False)[0])
        self.assertEqual(digest, PINNED_DIGEST)


class IndependenceTests(unittest.TestCase):
    def test_optical_and_acoustic_conditions_are_independent(self):
        latent = unit_scene()["polygons"][0][1]
        sonar = {}
        for optical in ("clean", "high"):
            frames = render_sensor_v2(latent, CONDITIONS[optical]).frames
            for acoustic in ("clean", "degraded"):
                packets = render_sonar(latent, conditions={acoustic: ACOUSTIC_CONDITIONS[acoustic]}, with_truth=False)[0]
                sonar[(optical, acoustic)] = packets[acoustic].images
                np.testing.assert_array_equal(render_sensor_v2(latent, CONDITIONS[optical]).frames, frames)
        for acoustic in ("clean", "degraded"):
            np.testing.assert_array_equal(sonar[("clean", acoustic)], sonar[("high", acoustic)])
        self.assertFalse(np.array_equal(sonar[("clean", "clean")], sonar[("clean", "degraded")]))


class LatentTests(unittest.TestCase):
    def test_one_latent_feeds_both_modalities_and_is_not_changed(self):
        name, latent, optical = unit_scene()["scale_10"][0]
        before = runner.latent_digest(latent)
        first = render_sensor_v2(latent, CONDITIONS["low"]).frames
        _, truth = render_sonar(latent)
        np.testing.assert_array_equal(render_sensor_v2(latent, CONDITIONS["low"]).frames, first)
        np.testing.assert_array_equal(optical["low"].frames, first)
        self.assertEqual(runner.latent_digest(latent), before)
        self.assertTrue((truth.observed_object <= latent.occupancy).all())
        self.assertTrue(truth.observed_object.any())

    def test_the_tall_object_premise_is_checked(self):
        latent = unit_scene()["familiar"][0][1]
        check_tall_objects(latent)
        short = replace(latent, states=tuple(replace(s, depth=7.8) for s in latent.states))
        with self.assertRaises(AssertionError):
            check_tall_objects(short)


class PhysicsTests(unittest.TestCase):
    def test_incidence_from_the_visible_surface(self):
        geometry = fan_geometry(CONFIG, DEFAULT_POSE)
        direction = np.array([0., -1.])                     # a ray straight up the image
        for angle in (0., 30., 60.):
            t = np.linspace(-.05, .05, 41)
            tangent = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])
            points = np.array([3.2, 4.]) + t[:, None] * tangent
            alpha = surface_incidence(points, np.ones(len(t), dtype=bool), np.tile(direction, (len(t), 1)), CONFIG)
            np.testing.assert_allclose(np.degrees(alpha), angle, atol=1e-6)
        self.assertGreater(float(wall_energy(5., 0., 1., CONFIG, geometry)), float(wall_energy(5., np.radians(45), 1., CONFIG, geometry)))

    def test_clean_is_the_mean_of_speckled_renders_and_seafloor_speckle_is_exponential(self):
        pose = SONAR_POSES["south"]
        mask = block(30, 26, 12)
        speckled_sum, clean_sum = 0., 0.
        ratios = []
        for index in range(200):                            # independent scenes: new phases and target strength
            latent = episode_with(mask, index=index)
            packets, truth = render_sonar(latent, pose, CONFIG, {"clean": ACOUSTIC_CONDITIONS["clean"], "speckle": SPECKLE_ONLY})
            linear = to_linear(packets["speckle"].images[0], pose) * fan_geometry(CONFIG, pose).gain[:, None]
            clean = truth.clean_intensity[0]
            # pure seafloor (no object energy in the support), far from both display clips
            pure_floor = runner.pure_cells(truth.first_hit_range[0], fan_geometry(CONFIG, pose), CONFIG)[1]
            region = pure_floor & (packets["clean"].images[0] > .25) & (packets["clean"].images[0] < .75)
            speckled_sum += np.nan_to_num(linear)[region].sum()
            clean_sum += clean[region].sum()
            if index < 20:
                floor = region & np.isfinite(linear)
                ratios.append(linear[floor] / clean[floor])
        self.assertAlmostEqual(speckled_sum / clean_sum, 1., delta=.02)
        ratios = np.concatenate(ratios)
        self.assertAlmostEqual(float(ratios.mean()), 1., delta=.03)
        self.assertAlmostEqual(float(ratios.std()), 1., delta=.05)
        self.assertAlmostEqual(float((ratios > 2).mean()), np.exp(-2), delta=.015)

    def test_sidelobe_ghosts_appear_at_the_range_of_a_strong_return(self):
        pose = SONAR_POSES["south"]
        levels = {}
        for shading in ("uniform", "hann"):
            config = replace(CONFIG, shading=shading)
            _, truth = render_sonar(episode_with(block(4, 31, 1)), pose, config, {"clean": ACOUSTIC_CONDITIONS["clean"]})
            image = truth.object_intensity[0]
            i, k = np.unravel_index(np.argmax(image), image.shape)
            row = image[i] / image[i, k]
            spacing = config.aperture_deg / config.beams
            away = np.abs(np.arange(config.beams) - k) * spacing > 1.6 * config.beamwidth_deg
            levels[shading] = 10 * np.log10(row[away].max())
        self.assertTrue(-18 < levels["uniform"] < -9, levels)
        self.assertLess(levels["hann"], -24, levels)


class ProtocolTests(unittest.TestCase):
    def test_settings_are_deterministic_and_equal_their_json_form(self):
        settings = runner.protocol_settings()
        self.assertEqual(settings, json.loads(json.dumps(settings)))
        self.assertEqual(settings, runner.protocol_settings())
        self.assertEqual(runner.protocol_settings(smoke=True), json.loads(json.dumps(runner.protocol_settings(smoke=True))))


class SeedTests(unittest.TestCase):
    def test_new_seeds_were_never_used_before(self):
        seeds = [VALIDATION_SEED_8_1, *SMOKE_SEEDS_8_1.values()]
        self.assertEqual(len(seeds), len(set(seeds)))
        self.assertTrue(set(seeds).isdisjoint(EARLIER_SEEDS))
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

    def test_no_stage_7_seed_literal_in_stage_8_files(self):
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in sorted(EARLIER_SEEDS)) + r")\b")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                if (path.is_file() and path.suffix in (".py", ".json", ".md", ".txt", ".log")
                        and "__pycache__" not in path.parts and name.startswith(OWN_FILES)):
                    if pattern.search(path.read_text(errors="ignore")):
                        hits.append(name)
        self.assertEqual(hits, [])


PINNED_DIGEST = "9681a9b53465a2eb95510a32172657a7621fd2291df5815a7793efeed06e0191"   # this machine; set on 2026-11-30


if __name__ == "__main__":
    unittest.main(verbosity=2)
