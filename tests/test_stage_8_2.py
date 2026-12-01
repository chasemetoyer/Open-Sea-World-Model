"""Stage 8.2 sonar-only perception: inputs, regions, carving, privileged references, metrics, protocol, seeds.

Unit-test seed only (SMOKE_SEEDS_8_2["unit_tests"]); no test scene of the study is generated here.
"""
from dataclasses import replace
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import experiments.stage_8_2 as runner
import experiments.stage_8_2_train as training
from src.underwater_benchmark import CARDINAL_VELOCITIES, FAMILIAR_SHAPES, STEPS, build_episode, draw_scene
from src.underwater_environment import shape_mask
from src.underwater_models import PerceptionNet
from src.underwater_multimodal import SMOKE_SEEDS_8_1, SONAR_POSES, VALIDATION_SEED_8_1
from src.underwater_sonar import ACOUSTIC_CONDITIONS, DEFAULT_POSE, SonarConfig, fan_geometry, first_hits, render_sonar
from src.underwater_sonar_perception import (
    BOOTSTRAP_SEED_8_2, CARVING_CLASSES, CLEAN_PROBABILITY, CONDITION_STREAM, LIT, MIXED, NEAR_BAND,
    NETWORK_SEEDS_8_2, OBSERVED, OUTSIDE, REGION_NAMES, SHADOW, SMOKE_SEEDS_8_2, TEST_SEED_8_2, TRAIN_SEED_8_2,
    TRAINING_RANGES, VALIDATION_SEED_8_2, acoustic_regions, carving_classes, class_constants, coverage_map,
    familiar_episode, fit_carving, line_of_sight, sonar_features, training_condition,
)
from src.underwater_discovery import familiar_likeness
from src.underwater_metrics import familiar_completion
from src.underwater_sonar_reference import (
    PlacementCatalog, first_hit_outcomes, outcome_log_table, perfect_geometry_posteriors, placement_occupancy,
    surface_completion,
)
from tests.test_stage_8_1 import EARLIER_SEEDS as STAGE_7_SEEDS

UNIT_SEED = SMOKE_SEEDS_8_2["unit_tests"]
CONFIG = SonarConfig()


def protocol_seeds():
    """Every integer >= 1000 stored under a key containing "seed" in an earlier frozen protocol or pilot record."""
    found = set()

    def walk(value, seedy):
        if isinstance(value, dict):
            for key, item in value.items():
                walk(item, seedy or "seed" in str(key).lower())
        elif isinstance(value, list):
            for item in value:
                walk(item, seedy)
        elif seedy and isinstance(value, int) and not isinstance(value, bool) and value >= 1000:
            found.add(value)

    paths = sorted((ROOT / "research").glob("stage_7*/*.json")) + sorted((ROOT / "research").glob("stage_8_1/*.json"))
    for path in paths:
        if not path.name.startswith("protected_sha256"):
            walk(json.loads(path.read_text()), False)
    return found


def code_seeds():
    """Integer literals >= 10000 (round multiples of 10000 excluded: sample counts and offsets) on lines mentioning a
    seed in the Stage 7 and Stage 8.1 code and tests."""
    found = set()
    files = (sorted((ROOT / "src").glob("underwater_*.py")) + sorted((ROOT / "experiments").glob("stage_7*.py"))
             + sorted((ROOT / "experiments").glob("stage_8_1*.py")) + sorted((ROOT / "tests").glob("test_stage_7*.py"))
             + [ROOT / "tests" / "test_stage_8_1.py"])
    for path in files:
        if str(path.relative_to(ROOT)).startswith(runner.OWN_FILES):
            continue
        for line in path.read_text().splitlines():
            if re.search("seed", line, re.I):
                found |= {int(m) for m in re.findall(r"(?<![\w.])(\d{5,7})(?![\w.])", line)}
    return {s for s in found if s % 10000}


EARLIER_SEEDS = (set(STAGE_7_SEEDS) | {VALIDATION_SEED_8_1, *SMOKE_SEEDS_8_1.values()} | protocol_seeds()
                 | code_seeds())
NEW_SEEDS = [TRAIN_SEED_8_2, VALIDATION_SEED_8_2, TEST_SEED_8_2, BOOTSTRAP_SEED_8_2, *NETWORK_SEEDS_8_2,
             *SMOKE_SEEDS_8_2.values()]


def block(row, col, height, width=None):
    mask = np.zeros((64, 64), dtype=bool)
    mask[row:row + height, col:col + (height if width is None else width)] = True
    return mask


def episode_with(occupancy, index=0):
    base = familiar_episode(UNIT_SEED, index)
    occupancy = np.asarray(occupancy, dtype=bool)
    return replace(base, occupancy=occupancy[None] if occupancy.ndim == 2 else occupancy)


class TrainingConditionTests(unittest.TestCase):
    def test_deterministic_and_inside_the_support(self):
        clean = 0
        for index in range(400):
            a, b = training_condition(UNIT_SEED, index), training_condition(UNIT_SEED, index)
            self.assertEqual(a, b)
            if not a.speckle:
                clean += 1
                self.assertEqual(a, ACOUSTIC_CONDITIONS["clean"])
                continue
            for key, (low, high) in TRAINING_RANGES.items():
                self.assertTrue(low <= getattr(a, key) <= high)
        self.assertTrue(.06 < clean / 400 < .2)      # CLEAN_PROBABILITY = 1/8 (binomial SD about 0.017)
        self.assertEqual(CLEAN_PROBABILITY, .125)

    def test_test_conditions_lie_inside_the_training_support(self):
        for name in ("standard", "degraded"):
            c = ACOUSTIC_CONDITIONS[name]
            for key, (low, high) in TRAINING_RANGES.items():
                self.assertTrue(low <= getattr(c, key) <= high, (name, key))

    def test_condition_stream_is_new_and_safe(self):
        self.assertNotIn(CONDITION_STREAM, range(8))      # 0-4 Stage 7 scene streams, 5-7 the Stage 8.1 sonar
        self.assertNotEqual(CONDITION_STREAM % 10, 0)


class FeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.latent = familiar_episode(UNIT_SEED, 0)
        cls.packets, cls.truth = render_sonar(cls.latent, DEFAULT_POSE, CONFIG)

    def test_shape_dtype_and_range(self):
        f = sonar_features(self.packets["standard"].images, DEFAULT_POSE)
        self.assertEqual(f.shape, (STEPS, 64, 64, 3))
        self.assertEqual(f.dtype, np.float32)
        self.assertTrue(((f >= 0) & (f <= 1)).all())
        self.assertTrue((f[..., 2] <= f[..., 0] + 1e-6).all() and (f[..., 0] <= f[..., 1] + 1e-6).all())

    def test_features_are_a_function_of_the_images_only(self):
        images = self.packets["standard"].images.copy()
        a = sonar_features(images, DEFAULT_POSE)
        b = sonar_features(images.copy(), DEFAULT_POSE)
        np.testing.assert_array_equal(a, b)
        images[0, 50, 100] = 1.
        c = sonar_features(images, DEFAULT_POSE)
        self.assertFalse(np.array_equal(a, c))
        np.testing.assert_array_equal(a[1:], c[1:])

    def test_every_observed_object_pixel_is_bright_in_the_maximum_channel(self):
        f = sonar_features(self.packets["clean"].images, DEFAULT_POSE)
        observed = self.truth.observed_object
        self.assertGreater(observed.sum(), 0)
        self.assertGreater(f[..., 1][observed].min(), .4)
        lit = acoustic_regions(self.truth) == LIT
        self.assertLess(np.median(f[..., 1][lit]), .4)

    def test_coverage(self):
        for name in ("south", "west"):
            np.testing.assert_array_equal(coverage_map(SONAR_POSES[name]), 1.)
        partial = coverage_map(SONAR_POSES["northeast"])
        self.assertTrue((partial == 0).any() and (partial == 1).any())
        packets, _ = render_sonar(self.latent, SONAR_POSES["northeast"], CONFIG, {"standard": ACOUSTIC_CONDITIONS["standard"]},
                                  with_truth=False)
        f = sonar_features(packets["standard"].images, SONAR_POSES["northeast"])
        np.testing.assert_array_equal(f[:, partial == 0], 0.)


class RegionTests(unittest.TestCase):
    def test_partition_and_consistency_with_the_truth(self):
        latent = familiar_episode(UNIT_SEED, 1)
        for pose in (SONAR_POSES["south"], SONAR_POSES["northeast"]):
            _, truth = render_sonar(latent, pose, CONFIG, {"clean": ACOUSTIC_CONDITIONS["clean"]})
            codes = acoustic_regions(truth)
            self.assertTrue(set(np.unique(codes)) <= set(range(len(REGION_NAMES))))
            inside = codes != OUTSIDE
            np.testing.assert_array_equal(codes == OBSERVED, truth.observed_object & inside)
            self.assertFalse(((codes == OBSERVED) & ~latent.occupancy).any())
            self.assertFalse(((codes == LIT) & latent.occupancy).any())        # a wholly lit pixel is never object
            np.testing.assert_array_equal(codes == LIT, (truth.lit_fraction == 1) & ~truth.observed_object & inside)
            np.testing.assert_array_equal(codes == SHADOW, (truth.lit_fraction == 0) & ~truth.observed_object & inside)
            np.testing.assert_array_equal(codes == MIXED, (truth.lit_fraction > 0) & (truth.lit_fraction < 1)
                                          & ~truth.observed_object & inside)

    def test_most_object_pixels_are_in_shadow(self):
        latent = familiar_episode(UNIT_SEED, 2)
        _, truth = render_sonar(latent, DEFAULT_POSE, CONFIG, {"clean": ACOUSTIC_CONDITIONS["clean"]})
        codes = acoustic_regions(truth)
        share = (codes[latent.occupancy] == SHADOW).mean()
        self.assertGreater(share, .7)


class CarvingTests(unittest.TestCase):
    def test_line_of_sight(self):
        owner, predecessor, distance = line_of_sight(DEFAULT_POSE)
        self.assertFalse((owner == predecessor).any())
        self.assertTrue((np.diff(owner) >= 0).all())
        # the sonar is south of the tile at column 32: pixel (10, 32) is seen through (40, 32), never the reverse
        far, near = 10 * 64 + 32, 40 * 64 + 32
        self.assertIn(near, set(predecessor[owner == far]))
        self.assertNotIn(far, set(predecessor[owner == near]))
        self.assertTrue((distance[predecessor] < distance[owner] + .1).all())

    def test_classes_along_a_beam(self):
        coverage = coverage_map(DEFAULT_POSE)
        high = np.zeros((1, 64, 64), dtype=np.float32)
        high[0, 40, 32] = .9
        classes = carving_classes(high, coverage, .5, DEFAULT_POSE)[0]
        self.assertEqual(CARVING_CLASSES[classes[40, 32]], "first")
        self.assertEqual(CARVING_CLASSES[classes[50, 32]], "lit")
        self.assertEqual(CARVING_CLASSES[classes[39, 32]], "near")
        self.assertEqual(CARVING_CLASSES[classes[30, 32]], "behind")
        self.assertEqual(CARVING_CLASSES[classes[40, 5]], "lit")

    def test_fit_uses_class_means_and_breaks_ties_low(self):
        rng = np.random.default_rng(UNIT_SEED)
        classes = rng.integers(0, 3, size=(2, 5, 6))
        occupancy = rng.random((2, 5, 6)) < .3
        q, n, sse = class_constants(classes, occupancy, 5)
        for c in range(3):
            self.assertAlmostEqual(q[c], occupancy[classes == c].mean())
        self.assertAlmostEqual(sse, sum(((occupancy[classes == c] - q[c]) ** 2).sum() for c in range(3)))
        features = np.zeros((1, 2, 64, 64, 3), dtype=np.float32)       # nothing is ever detected: all thresholds tie
        regions = np.full((1, 2, 64, 64), SHADOW, dtype=np.int8)
        carving, table = fit_carving(features, np.zeros((1, 2, 64, 64), bool), regions, coverage_map(DEFAULT_POSE),
                                     DEFAULT_POSE, (.5, .4, .6))
        self.assertEqual(carving.threshold, .4)                          # ties go to the lowest threshold
        self.assertEqual([row["threshold"] for row in table], [.4, .5, .6])

    def test_fit_criterion_is_the_shadow_region(self):
        rng = np.random.default_rng(UNIT_SEED)
        features = rng.random((2, 3, 64, 64, 3)).astype(np.float32)
        occupancy = rng.random((2, 3, 64, 64)) < .2
        regions = rng.integers(1, 5, size=(2, 3, 64, 64)).astype(np.int8)
        coverage = coverage_map(DEFAULT_POSE)
        carving, table = fit_carving(features, occupancy, regions, coverage, DEFAULT_POSE, (.5, .9))
        for row in table:
            classes = np.stack([carving_classes(f[..., 1], coverage, row["threshold"], DEFAULT_POSE) for f in features])
            q = np.asarray(row["values"])
            shadow = regions == SHADOW
            self.assertAlmostEqual(row["shadow_brier"], ((q[classes] - occupancy) ** 2)[shadow].mean(), places=12)
        self.assertEqual(carving.threshold, min(table, key=lambda r: (r["shadow_brier"], r["threshold"]))["threshold"])


class OutcomeTests(unittest.TestCase):
    def test_outcome_codes(self):
        bins = CONFIG.range_bins
        width = (CONFIG.max_range - CONFIG.min_range) / bins
        r = np.array([np.inf, CONFIG.min_range, CONFIG.min_range + 1.5 * width, CONFIG.max_range - 1e-9,
                      CONFIG.max_range, 1.])
        np.testing.assert_array_equal(first_hit_outcomes(r), [bins, 0, 1, bins - 1, bins, bins + 1])

    def test_log_table_columns_are_distributions(self):
        table = outcome_log_table()
        np.testing.assert_allclose(np.exp(table).sum(0), 1., rtol=1e-12)
        self.assertEqual(table.shape, (CONFIG.range_bins + 2,) * 2)
        for h in (0, 40, CONFIG.range_bins - 1, CONFIG.range_bins, CONFIG.range_bins + 1):
            self.assertEqual(int(np.argmax(table[:, h])), h)


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.templates = {n: shape_mask(n, 20) for n in FAMILIAR_SHAPES}
        cls.catalog = PlacementCatalog(cls.templates, DEFAULT_POSE, CONFIG, {"cardinal": CARDINAL_VELOCITIES})
        draw = draw_scene(UNIT_SEED, 7)
        cls.latent = build_episode(draw, cls.templates["triangle"], "triangle", "unit", 7)
        _, cls.truth = render_sonar(cls.latent, DEFAULT_POSE, CONFIG, {"clean": ACOUSTIC_CONDITIONS["clean"]})
        cls.observed = first_hit_outcomes(cls.truth.first_hit_range)
        cls.table = outcome_log_table()

    def dense_outcomes(self, j, p):
        r, c = divmod(p, self.catalog.free)
        occupancy = np.zeros((64, 64), dtype=bool)
        occupancy[r:r + 20, c:c + 20] = self.catalog.templates[j]
        return first_hit_outcomes(first_hits(occupancy, DEFAULT_POSE, fan_geometry(CONFIG, DEFAULT_POSE).directions)[0])

    def test_true_hypothesis_matches_exactly_and_maximizes_the_likelihood(self):
        j = self.catalog.names.index("triangle")
        for t in range(STEPS):
            state = self.latent.states[t]
            p = state.row * self.catalog.free + state.col
            self.assertEqual(self.catalog.mismatches(self.observed[t])[j, p], 0)
            ll = self.catalog.log_likelihood(self.observed[t], self.table)
            self.assertEqual(ll[j, p], ll.max())

    def test_sparse_likelihood_equals_dense(self):
        rng = np.random.default_rng(UNIT_SEED)
        ll = self.catalog.log_likelihood(self.observed[3], self.table)
        miss = self.catalog.mismatches(self.observed[3])
        for _ in range(12):
            j, p = int(rng.integers(2)), int(rng.integers(self.catalog.free ** 2))
            o = self.dense_outcomes(j, p)
            self.assertAlmostEqual(ll[j, p], self.table[self.observed[3], o].sum(), places=9)
            self.assertEqual(miss[j, p], int((o != self.observed[3]).sum()))

    def test_posteriors_equal_brute_force(self):
        frame, temporal, off_f, off_t = perfect_geometry_posteriors(self.catalog, self.observed, self.table, "cardinal")
        paths = self.catalog.paths["cardinal"]
        lls = np.stack([self.catalog.log_likelihood(self.observed[s], self.table) for s in range(STEPS)])
        t = 4
        for name, result in (("frame", frame), ("temporal", temporal)):
            occupancy = np.zeros((64, 64))
            if name == "frame":
                counts = np.bincount(paths[:, t], minlength=self.catalog.free ** 2)
                logw = lls[t] + np.log(np.maximum(counts, 1e-300))[None]
                logw[:, counts == 0] = -np.inf
                w = np.exp(logw - logw.max())
                w /= w.sum()
                for j in range(2):
                    for p in np.nonzero(w[j] > 1e-15)[0]:
                        r, c = divmod(int(p), self.catalog.free)
                        occupancy[r:r + 20, c:c + 20] += w[j, p] * self.catalog.templates[j]
            else:
                logw = np.stack([sum(lls[s, j, paths[:, s]] for s in range(t + 1)) for j in range(2)])
                w = np.exp(logw - logw.max())
                w /= w.sum()
                for j in range(2):
                    for k in np.nonzero(w[j] > 1e-15)[0]:
                        r, c = divmod(int(paths[k, t]), self.catalog.free)
                        occupancy[r:r + 20, c:c + 20] += w[j, k] * self.catalog.templates[j]
            np.testing.assert_allclose(result[t], occupancy, atol=1e-12)
        self.assertTrue(((temporal >= -1e-12) & (temporal <= 1 + 1e-12)).all())
        self.assertLess(off_t.max(), 1e-3)
        self.assertLess(((temporal - self.latent.occupancy) ** 2).mean(), .01)

    def test_template_subset_and_frame_flag(self):
        _, temporal, off_f, off_t = perfect_geometry_posteriors(self.catalog, self.observed, self.table, "cardinal",
                                                                templates=[1], frame_only=False)
        self.assertIsNone(off_f)
        np.testing.assert_allclose(temporal.sum((1, 2)), self.catalog.templates[1].sum(), rtol=1e-9)

    def test_placement_occupancy(self):
        mass = np.zeros((2, self.catalog.free, self.catalog.free))
        mass[1, 3, 5] = .25
        mass[0, 10, 0] = .75
        expected = np.zeros((64, 64))
        expected[3:23, 5:25] += .25 * self.catalog.templates[1]
        expected[10:30, 0:20] += .75 * self.catalog.templates[0]
        np.testing.assert_allclose(placement_occupancy(mass, self.catalog.templates), expected, atol=1e-12)


class NetworkTests(unittest.TestCase):
    def test_architecture_and_recipe_are_stage_7_2s(self):
        self.assertIs(training.PerceptionNet, PerceptionNet)
        frozen = training.frozen_stage_7_2_protocol()
        settings = training.training_settings()
        for key in training.RECIPE_KEYS:
            self.assertEqual(settings["training"][key], frozen["training"][key])
        self.assertEqual(settings["network"]["width"], frozen["network"]["width"])
        counts = {sum(p.numel() for p in PerceptionNet(temporal=t).parameters()) for t in (False, True)}
        self.assertEqual(len(counts), 1)

    def test_temporal_predictions_are_causal(self):
        torch.manual_seed(0)
        model = PerceptionNet(temporal=True).eval()
        rng = np.random.default_rng(UNIT_SEED)
        features = rng.random((2, STEPS, 64, 64, 3)).astype(np.float32)
        coverage = coverage_map(DEFAULT_POSE)
        a = runner.predict_sonar(model, features, coverage, torch.device("cpu"))
        changed = features.copy()
        changed[:, 6:] = rng.random(changed[:, 6:].shape)
        b = runner.predict_sonar(model, changed, coverage, torch.device("cpu"))
        np.testing.assert_allclose(a[:, :6], b[:, :6], atol=1e-6)
        self.assertFalse(np.allclose(a[:, 6:], b[:, 6:]))

    def test_training_settings_round_trip(self):
        for smoke in (False, True):
            settings = training.training_settings(smoke)
            self.assertEqual(json.loads(json.dumps(settings)), settings)
            self.assertEqual(settings["baselines"]["carving"]["near_band_m"], NEAR_BAND)

    def test_training_code_holds_no_test_time_code(self):
        # a change to the test-time references or renderer must not alter the training verify's source hashes
        self.assertNotIn("src/underwater_sonar_reference.py", training.TRAIN_SOURCES)
        self.assertFalse(hasattr(training, "predict_sonar"))
        import src.underwater_sonar_perception as perception
        self.assertFalse(hasattr(perception, "PlacementCatalog") or hasattr(perception, "render_test_sequence"))


class MetricTests(unittest.TestCase):
    def test_sequence_sums_against_loops(self):
        rng = np.random.default_rng(UNIT_SEED)
        steps, preds = 3, 2
        p = rng.random((preds, steps, 64, 64))
        y = rng.random((steps, 64, 64)) < .3
        codes = rng.integers(0, 5, size=(steps, 64, 64)).astype(np.int8)
        latent = replace(familiar_episode(UNIT_SEED, 0), occupancy=y, masks=rng.random((steps, 64, 64)) < .7)
        masks = runner.region_masks(codes, latent)
        completion = rng.random((steps, 64, 64)) < .3
        templates = np.stack([shape_mask(n, 15) for n in FAMILIAR_SHAPES])
        sums, frames, forcing = runner.sequence_sums(p, y, masks, completion, codes, templates)
        for k in range(preds):
            for r in range(len(runner.REGIONS)):
                m = masks[r]
                e = (p[k] - y) ** 2
                pred = p[k] >= .5
                expected = [m.sum(), (m & y).sum(), e[m].sum(), e[m & y].sum(), (pred & y & m).sum(),
                            (pred & ~y & m).sum(), (~pred & y & m).sum()]
                np.testing.assert_allclose(sums[k, r], expected, rtol=1e-12)
            shadow = codes == SHADOW
            np.testing.assert_allclose(frames[k, :, 0], [((p[k, t] - y[t]) ** 2)[shadow[t]].sum() for t in range(steps)])
            diagnostic = (codes == OBSERVED).any((1, 2)) & (y & shadow).any((1, 2))
            d = shadow & diagnostic[:, None, None]
            pred = p[k] >= .5
            like_p = sum(float(familiar_likeness(torch.from_numpy(pred[t][None]), templates)[0])
                         for t in range(steps) if diagnostic[t])
            like_y = sum(float(familiar_likeness(torch.from_numpy(y[t][None]), templates)[0])
                         for t in range(steps) if diagnostic[t])
            np.testing.assert_allclose(forcing[k], [diagnostic.sum(), (pred & completion & d).sum(),
                                                    ((pred | completion) & d).sum(), (pred & y & d).sum(),
                                                    ((pred | y) & d).sum(), like_p, like_y], rtol=1e-6)
        self.assertTrue((masks[runner.REGIONS.index("strip")] <= masks[runner.REGIONS.index("tile")]).all())

    def test_metric_values(self):
        sums = np.array([10., 4., 2., 1.5, 3., 1., 1.])
        self.assertAlmostEqual(float(runner.metric_values(sums, "brier")), .2)
        self.assertAlmostEqual(float(runner.metric_values(sums, "balanced_brier")), .5 * (1.5 / 4 + .5 / 6))
        self.assertAlmostEqual(float(runner.metric_values(sums, "iou")), 3 / 5)
        self.assertAlmostEqual(float(runner.metric_values(sums, "area_ratio")), 4 / 4)
        self.assertTrue(np.isnan(runner.metric_values(np.zeros(7), "brier")))

    def test_verdict_rules(self):
        def contrasts(p1, p2, p3):
            return [{"id": "P1_frame_only_vs_carving", "low": p1[0], "high": p1[1]},
                    {"id": "P2_temporal_vs_reference", "low": p2[0], "high": p2[1]},
                    {"id": "P3_forcing_temporal", "low": p3[0], "high": p3[1]}]
        self.assertEqual(runner.verdicts(contrasts((-2, -1), (1, 2), (1, 2))),
                         {"P1": "supported", "P2": "descriptive (gap reported)", "P3": "supported"})
        self.assertEqual(runner.verdicts(contrasts((1, 2), (-2, -1), (-2, -1))),
                         {"P1": "contradicted", "P2": "flag: the reference is not a bound here", "P3": "contradicted"})
        self.assertEqual(runner.verdicts(contrasts((-1, 1), (-1, 1), (-1, 1)))["P1"], "inconclusive")

    def test_contrasts_refer_to_known_names(self):
        self.assertEqual(len(runner.CONTRASTS), 18)
        for c in runner.CONTRASTS:
            for key in ("first", "second", "label"):
                if key in c and c["type"] != "pc" and not (c["type"] == "group" and key != "label"):
                    self.assertIn(c[key], runner.LABELS, c["id"])
            if c["type"] == "pc":
                self.assertIn(c["first"], runner.PC_NAMES)
                self.assertIn(c["second"], runner.PC_NAMES)
            if c["type"] == "group":
                self.assertIn(c["first"], runner.FAMILY_GROUPS)
            self.assertIn(c.get("group", "familiar"), runner.FAMILY_GROUPS)
            if "region" in c:
                self.assertIn(c["region"], runner.REGIONS)
        self.assertEqual(json.loads(json.dumps(runner.CONTRASTS)), runner.CONTRASTS)
        self.assertEqual(json.loads(json.dumps(runner.VERDICT_RULES)), runner.VERDICT_RULES)


class CompletionTests(unittest.TestCase):
    templates = np.stack([shape_mask(n, 15) for n in FAMILIAR_SHAPES])

    def test_a_familiar_square_gets_its_true_placement(self):
        latent = build_episode(draw_scene(UNIT_SEED, 3), shape_mask("square", 15), "square", "unit", 3)
        _, truth = render_sonar(latent, DEFAULT_POSE, CONFIG, {"clean": ACOUSTIC_CONDITIONS["clean"]})
        codes = acoustic_regions(truth)
        completion = surface_completion(codes == OBSERVED, codes == LIT, self.templates)
        np.testing.assert_array_equal(completion, latent.occupancy)

    def test_a_thin_arc_is_covered_where_equal_weights_give_up(self):
        observed = np.zeros((1, 64, 64), dtype=bool)
        observed[0, 40, 20:26] = True                      # a 6-pixel outline ...
        lit = np.ones((1, 64, 64), dtype=bool)
        lit[0, :41, 20:26] = False                         # ... with a narrow shadow behind it and lit floor around
        lit[0, :10, :] = False                             # a wide shadowed band far away
        lit &= ~observed
        truth = observed.copy()
        old = familiar_completion(truth, observed | lit, self.templates)
        self.assertFalse((old & observed).any())          # Stage 7.2's completion leaves the outline uncovered
        new = surface_completion(observed, lit, self.templates)
        self.assertTrue(new[observed].all())               # every observed pixel is covered

    def test_all_observed_pixels_are_covered_when_a_box_can_hold_them(self):
        rng = np.random.default_rng(UNIT_SEED)
        for _ in range(5):
            r, c = rng.integers(0, 49, size=2)
            observed = np.zeros((1, 64, 64), dtype=bool)
            observed[0, r:r + 15, c:c + 15] = rng.random((15, 15)) < .1
            observed[0, r + 14, c:c + 15] = True           # a full bottom edge: some template placement holds them all
            lit = ~observed & (rng.random((1, 64, 64)) < .5)
            completion = surface_completion(observed, lit, self.templates)
            self.assertTrue(completion[observed].all())


class SeedTests(unittest.TestCase):
    def test_earlier_seed_set_is_complete(self):
        # every seed of every earlier frozen protocol, and every seed-like literal of the earlier code (no literals here)
        from_protocols, from_code = protocol_seeds(), code_seeds()
        self.assertGreater(len(from_protocols), 90)
        self.assertGreater(len(from_code), 50)
        self.assertTrue(set(STAGE_7_SEEDS) <= EARLIER_SEEDS and from_protocols <= EARLIER_SEEDS)
        self.assertGreater(len(EARLIER_SEEDS - set(STAGE_7_SEEDS)), 40)

    def test_new_seeds_are_fresh(self):
        self.assertEqual(len(NEW_SEEDS), len(set(NEW_SEEDS)))
        self.assertTrue(set(NEW_SEEDS).isdisjoint(EARLIER_SEEDS))
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in NEW_SEEDS) + r")\b")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                if (path.is_file() and path.suffix in (".py", ".json", ".md", ".txt", ".log")
                        and "__pycache__" not in path.parts and not name.startswith(runner.OWN_FILES)):
                    if pattern.search(path.read_text(errors="ignore")):
                        hits.append(name)
        self.assertEqual(hits, [])

    def test_no_earlier_seed_literal_in_stage_8_2_files(self):
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in sorted(EARLIER_SEEDS)) + r")\b")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                if (path.is_file() and path.suffix in (".py", ".json", ".md", ".txt", ".log")
                        and "__pycache__" not in path.parts and name.startswith(runner.OWN_FILES)):
                    if pattern.search(path.read_text(errors="ignore")):
                        hits.append(name)
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
