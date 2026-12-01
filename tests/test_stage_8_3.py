"""Stage 8.3 acoustic memory and prediction: reader, categories, rollouts, forecasts, metrics, protocol, seeds.

Unit-test seed only (SMOKE_SEEDS_8_3["unit_tests"]); no test scene of the study is generated here.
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
import experiments.stage_8_3 as runner
import experiments.stage_8_3_train as training
from experiments.stage_8_2_train import frozen_stage_7_2_protocol
from src.underwater_benchmark import CARDINAL_VELOCITIES, FAMILIAR_SHAPES, STEPS, build_episode, draw_scene
from src.underwater_environment import shape_mask
from src.underwater_forecast import HORIZONS
from src.underwater_memory import ObjectMemory, pixel_categories
from src.underwater_models import PerceptionNet
from src.underwater_sonar import ACOUSTIC_CONDITIONS, DEFAULT_POSE, SonarConfig, render_sonar
from src.underwater_sonar_memory import EVIDENCE, EVIDENCE_CLASSES, EvidenceReader, evidence_classes, fit_evidence_reader
from src.underwater_sonar_perception import (
    BOOTSTRAP_SEED_8_2, LIT, NETWORK_SEEDS_8_2, OBSERVED, SMOKE_SEEDS_8_2, TEST_SEED_8_2, TRAIN_SEED_8_2,
    VALIDATION_SEED_8_2, acoustic_regions, carving_classes, coverage_map, familiar_episode, sonar_features,
)
from src.underwater_sonar_reference import (
    PlacementCatalog, first_hit_outcomes, outcome_log_table, perfect_geometry_posteriors,
)
from tests.test_stage_8_2 import EARLIER_SEEDS as EARLIER_THAN_8_2

UNIT_SEED = training.SMOKE_SEEDS_8_3["unit_tests"]
CONFIG = SonarConfig()
STAGE_8_2_SEEDS = {TRAIN_SEED_8_2, VALIDATION_SEED_8_2, TEST_SEED_8_2, BOOTSTRAP_SEED_8_2, *NETWORK_SEEDS_8_2,
                   *SMOKE_SEEDS_8_2.values()}
EARLIER_SEEDS = set(EARLIER_THAN_8_2) | STAGE_8_2_SEEDS
NEW_SEEDS = [training.TEST_SEED_8_3, training.BOOTSTRAP_SEED_8_3, *training.FORECASTER_SEEDS_8_3,
             *training.SMOKE_SEEDS_8_3.values()]
# text files the scans read: the earlier stages' suffixes plus the derived log names of the final-check scripts
SCANNED = (".py", ".json", ".md", ".txt", ".log", ".full", ".earlier", ".stage7", ".sh")


class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.latent = familiar_episode(UNIT_SEED, 0)
        packets, cls.truth = render_sonar(cls.latent, DEFAULT_POSE, CONFIG)
        cls.features = sonar_features(packets["standard"].images, DEFAULT_POSE)
        cls.coverage = coverage_map(DEFAULT_POSE)

    def test_classes_extend_carving_by_detection(self):
        threshold = .55
        carving = carving_classes(self.features[..., 1], self.coverage, threshold, DEFAULT_POSE)
        classes = evidence_classes(self.features[..., 1], self.coverage, threshold, DEFAULT_POSE)
        detected = self.features[..., 1] >= threshold
        for name in ("lit", "first", "near"):
            np.testing.assert_array_equal(classes == EVIDENCE_CLASSES.index(name), carving == ["lit", "first", "near"].index(name))
        behind = carving == 3
        np.testing.assert_array_equal(classes == EVIDENCE_CLASSES.index("echo"), behind & detected)
        np.testing.assert_array_equal(classes == EVIDENCE_CLASSES.index("behind"), behind & ~detected)

    def test_read_gives_class_values_on_evidence_only(self):
        values = tuple(float(v) for v in np.linspace(.1, .6, len(EVIDENCE_CLASSES)))
        reader = EvidenceReader(.55, values)
        p, evidence = reader.read(self.features, self.coverage, DEFAULT_POSE)
        classes = evidence_classes(self.features[..., 1], self.coverage, .55, DEFAULT_POSE)
        np.testing.assert_array_equal(evidence, np.isin(classes, EVIDENCE))
        np.testing.assert_allclose(p, np.where(evidence, np.asarray(values)[classes], 0.))

    def test_reader_covers_most_observed_surface(self):
        reader = EvidenceReader(.55, (0.,) * len(EVIDENCE_CLASSES))
        _, evidence = reader.read(self.features, self.coverage, DEFAULT_POSE)
        observed = acoustic_regions(self.truth) == OBSERVED
        self.assertGreater((evidence & observed).sum() / observed.sum(), .8)

    def test_fit_is_class_means(self):
        occupancy = np.asarray(self.latent.occupancy)[None]
        reader, shares = fit_evidence_reader(self.features[None], occupancy, self.coverage, DEFAULT_POSE, .55)
        classes = evidence_classes(self.features[..., 1], self.coverage, .55, DEFAULT_POSE)
        for k in range(len(EVIDENCE_CLASSES)):
            if (classes == k).any():
                self.assertAlmostEqual(reader.values[k], occupancy[0][classes == k].mean())
        self.assertAlmostEqual(sum(shares), 1.)


class CategoryTests(unittest.TestCase):
    def test_category_two_was_evidence_earlier_at_the_same_object_point(self):
        latent = build_episode(draw_scene(UNIT_SEED, 4), shape_mask("square", 15), "square", "unit", 4)
        _, truth = render_sonar(latent, DEFAULT_POSE, CONFIG, {"clean": ACOUSTIC_CONDITIONS["clean"]})
        codes = acoustic_regions(truth)
        evidence = (codes == OBSERVED) | (codes == LIT)
        positions = np.array([[s.row, s.col] for s in latent.states])
        categories = pixel_categories(positions, 15, evidence, 2)
        frames = [t for t in range(1, STEPS) if (categories[t] == 2).any()]
        self.assertTrue(frames, "the test episode must have category-2 pixels")
        t = frames[0]
        rows, cols = np.nonzero(categories[t] == 2)
        for r, c in list(zip(rows, cols))[:40]:
            u = np.array([r, c]) - positions[t]
            earlier = [evidence[s][tuple(u + positions[s])] for s in range(t)
                       if (0 <= u + positions[s]).all() and (u + positions[s] < 64).all()]
            self.assertTrue(any(earlier) and not evidence[t][r, c])


class RolloutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.templates = {n: shape_mask(n, 20) for n in FAMILIAR_SHAPES}
        cls.catalog = PlacementCatalog(cls.templates, DEFAULT_POSE, CONFIG, {"cardinal": CARDINAL_VELOCITIES})
        cls.latent = build_episode(draw_scene(UNIT_SEED, 9), cls.templates["square"], "square", "unit", 9)
        _, truth = render_sonar(cls.latent, DEFAULT_POSE, CONFIG, {"clean": ACOUSTIC_CONDITIONS["clean"]})
        cls.observed = first_hit_outcomes(truth.first_hit_range)
        cls.table = outcome_log_table()

    def test_reconstruction_equals_the_stage_8_2_temporal_posterior(self):
        recon, _ = runner.trajectory_forecasts(self.catalog, self.observed, self.table, "cardinal")
        _, temporal, _, _ = perfect_geometry_posteriors(self.catalog, self.observed, self.table, "cardinal",
                                                        frame_only=False, off_mass=False)
        np.testing.assert_allclose(recon, temporal, atol=1e-12)

    def test_future_marginal_equals_brute_force(self):
        _, future = runner.trajectory_forecasts(self.catalog, self.observed, self.table, "cardinal")
        paths = self.catalog.paths["cardinal"]
        t, h = 3, 2
        lls = np.stack([self.catalog.log_likelihood(self.observed[s], self.table) for s in range(t + 1)])
        logw = np.stack([sum(lls[s, j, paths[:, s]] for s in range(t + 1)) for j in range(2)])
        w = np.exp(logw - logw.max())
        w /= w.sum()
        expected = np.zeros((64, 64))
        for j in range(2):
            for k in np.nonzero(w[j] > 1e-15)[0]:
                r, c = divmod(int(paths[k, t + h]), self.catalog.free)
                expected[r:r + 20, c:c + 20] += w[j, k] * self.catalog.templates[j]
        np.testing.assert_allclose(future[t, h - 1], expected, atol=1e-12)
        self.assertTrue((future[STEPS - 1] == 0).all() and (future[STEPS - 2, 1:] == 0).all())
        self.assertLess(((future[t, h - 1] - self.latent.occupancy[t + h]) ** 2).mean(), .01)


class ForecastTests(unittest.TestCase):
    def test_shift(self):
        image = np.zeros((64, 64))
        image[10, 20] = 1.
        np.testing.assert_array_equal(np.argwhere(runner.shift(image, 3, -5)), [[13, 15]])
        self.assertEqual(runner.shift(image, 60, 0).sum(), 0.)
        np.testing.assert_array_equal(runner.shift(image, 0, 0), image)

    def test_extrapolation_uses_the_last_step(self):
        recon = np.zeros((STEPS, 64, 64))
        recon[:, 30, 30] = 1.
        offsets = np.array([[0, 0], [1, 2]] + [[1, 2]] * (STEPS - 2))
        anchored = np.ones(STEPS, dtype=bool)
        out = runner.extrapolations(recon, offsets, anchored)
        np.testing.assert_array_equal(np.argwhere(out[1, 2]), [[33, 36]])     # step (1, 2) x horizon 3
        np.testing.assert_array_equal(np.argwhere(out[0, 0]), [[30, 30]])     # no step yet: persistence
        np.testing.assert_array_equal(np.argwhere(out[2, 0]), [[30, 30]])     # last step (0, 0)

    def test_forecast_sums_against_loops(self):
        rng = np.random.default_rng(UNIT_SEED)
        truth = rng.random((STEPS, 64, 64)) < .2
        forecasts = rng.random((2, STEPS, HORIZONS, 64, 64))
        forecasts[0, 0, 0, 0, :3] = [0., 1., 1e-9]
        sums = runner.forecast_sums(forecasts, truth)
        for k in range(2):
            for h in range(HORIZONS):
                p = np.stack([forecasts[k, t, h] for t in range(STEPS - h - 1)])
                y = np.stack([truth[t + h + 1] for t in range(STEPS - h - 1)])
                clipped = np.clip(p, runner.CLIP, 1 - runner.CLIP)
                expected = [y.size, y.sum(), ((p - y) ** 2).sum(), ((p - y) ** 2 * y).sum(),
                            -np.where(y, np.log(clipped), np.log(1 - clipped)).sum(),
                            ((p < runner.CLIP) | (p > 1 - runner.CLIP)).sum(), ((p >= .5) & y).sum(),
                            ((p >= .5) & ~y).sum(), ((p < .5) & y).sum()]
                np.testing.assert_allclose(sums[k, h], expected, rtol=1e-12)

    def test_forecaster_is_causal(self):
        torch.manual_seed(0)
        model = PerceptionNet(temporal=True, outputs=HORIZONS).eval()
        rng = np.random.default_rng(UNIT_SEED)
        features = rng.random((2, STEPS, 64, 64, 3)).astype(np.float32)
        coverage = coverage_map(DEFAULT_POSE)
        a = runner.predict_forecast(model, features, coverage, torch.device("cpu"))
        self.assertEqual(a.shape, (2, STEPS, HORIZONS, 64, 64))
        changed = features.copy()
        changed[:, 7:] = rng.random(changed[:, 7:].shape)
        b = runner.predict_forecast(model, changed, coverage, torch.device("cpu"))
        np.testing.assert_allclose(a[:, :7], b[:, :7], atol=1e-6)

    def test_motion_diagnostics(self):
        positions = np.array([[5, 5], [6, 5], [7, 5], [8, 5]])
        offsets = np.array([[0, 0], [1, 0], [3, 0], [4, 0]])
        anchored = np.ones(4, dtype=bool)
        anchored_share, exact_offsets, exact_steps, error = runner.motion_diagnostics(offsets, anchored, positions)
        self.assertEqual((anchored_share, exact_offsets, exact_steps), (1., .5, 2 / 3))
        self.assertAlmostEqual(error, .5)


class MetricTests(unittest.TestCase):
    def test_region_block_and_metrics(self):
        recon = np.arange(25, dtype=float).reshape(5, 5)
        np.testing.assert_array_equal(runner.region_block(recon, "box_hidden"), recon[1:4].sum(0))
        block = np.array([4., 6., 1., 2., 3.])
        self.assertAlmostEqual(float(runner.recon_metric(block, "brier")), .3)
        self.assertAlmostEqual(float(runner.recon_metric(block, "balanced_brier")), .5 * (1 / 4 + 2 / 6))
        self.assertAlmostEqual(float(runner.recon_metric(block, "recall")), .75)

    def test_members_and_names(self):
        names = runner.recon_names()
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual([names[i] for i in runner.members(names, "hybrid_est")], ["hybrid_est_1", "hybrid_est_2", "hybrid_est_3"])
        self.assertEqual([names[i] for i in runner.members(names, "mem_est")], ["mem_est"])
        fnames = runner.forecast_names()
        self.assertEqual([fnames[i] for i in runner.members(fnames, "reference_forecast")], ["reference_forecast"])

    def test_verdicts(self):
        def contrasts(m1, m2, f1, f2):
            return [{"id": "M1_memory_vs_network", "low": m1[0], "high": m1[1]},
                    {"id": "M2_hybrid_vs_network", "low": m2[0], "high": m2[1]},
                    {"id": "F1_forecaster_vs_persistence", "low": f1[0], "high": f1[1]},
                    {"id": "F2_forecaster_vs_reference", "low": f2[0], "high": f2[1]}]
        self.assertEqual(runner.verdicts(contrasts((-2, -1), (-2, -1), (-2, -1), (1, 2))),
                         {"M1": "supported", "M2": "supported", "F1": "supported", "F2": "descriptive (gap reported)"})
        self.assertEqual(runner.verdicts(contrasts((1, 2), (-1, 1), (1, 2), (-2, -1))),
                         {"M1": "contradicted", "M2": "inconclusive", "F1": "contradicted",
                          "F2": "flag: the reference is not a bound here"})

    def test_contrasts_are_well_formed(self):
        for c in runner.CONTRASTS:
            if c["type"] in ("recon",):
                self.assertIn(c["first"], runner.RECON_LABELS)
                self.assertIn(c["second"], runner.RECON_LABELS)
                self.assertIn(c["region"], runner.REGIONS)
            if c["type"] == "forecast":
                self.assertIn(c["first"], runner.FORECAST_LABELS)
                self.assertIn(c["second"], runner.FORECAST_LABELS)
            if c["type"] in ("share", "gain"):
                self.assertIn(c["first"], runner.FAMILIES)
                self.assertIn(c["second"], runner.FAMILIES)
            if "group" in c:
                self.assertIn(c["group"], runner.FAMILY_GROUPS)
        self.assertEqual(json.loads(json.dumps(runner.CONTRASTS)), runner.CONTRASTS)
        self.assertEqual(json.loads(json.dumps(runner.VERDICT_RULES)), runner.VERDICT_RULES)


class TrainingTests(unittest.TestCase):
    def test_recipe_and_settings(self):
        frozen = frozen_stage_7_2_protocol()
        for smoke in (False, True):
            settings = training.training_settings(smoke)
            self.assertEqual(json.loads(json.dumps(settings)), settings)
            for key in ("epochs", "batch_size", "learning_rate", "schedule", "weight_decay", "gradient_clip"):
                if not (smoke and key == "epochs"):
                    self.assertEqual(settings["forecaster"][key], frozen["training"][key])
        real = training.training_settings()
        self.assertEqual(real["data"]["stage_8_2_dataset_sha256"],
                         json.loads((ROOT / training.STAGE_8_2_TRAINING / "dataset_sha256.json").read_text()))

    def test_training_code_holds_no_test_time_code(self):
        self.assertNotIn("experiments/stage_8_3.py", training.TRAIN_SOURCES)
        self.assertFalse(hasattr(training, "predict_forecast") or hasattr(training, "trajectory_forecasts"))

    def test_src_module_holds_no_seed_literal(self):
        # Stage 8.2's seed scan reads every src/underwater_*.py for literals on lines that mention a seed
        text = (ROOT / "src" / "underwater_sonar_memory.py").read_text()
        for line in text.splitlines():
            if re.search("seed", line, re.I):
                self.assertIsNone(re.search(r"(?<![\w.])\d{5,7}(?![\w.])", line), line)


class SeedTests(unittest.TestCase):
    def test_new_seeds_are_fresh(self):
        self.assertEqual(len(NEW_SEEDS), len(set(NEW_SEEDS)))
        self.assertTrue(set(NEW_SEEDS).isdisjoint(EARLIER_SEEDS))
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in NEW_SEEDS) + r")\b")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                if (path.is_file() and path.suffix in SCANNED and "__pycache__" not in path.parts
                        and not name.startswith(training.OWN_FILES)):
                    if pattern.search(path.read_text(errors="ignore")):
                        hits.append(name)
        self.assertEqual(hits, [])

    def test_no_earlier_seed_literal_in_stage_8_3_files(self):
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in sorted(EARLIER_SEEDS)) + r")\b")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                if (path.is_file() and path.suffix in SCANNED and "__pycache__" not in path.parts
                        and name.startswith(training.OWN_FILES)):
                    if pattern.search(path.read_text(errors="ignore")):
                        hits.append(name)
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
