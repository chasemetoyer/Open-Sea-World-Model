"""Stage 8.4 unit tests: scenes, grammar sonar episodes, sources, calibration rules, statistics, seeds.

Unit-test seed only (SMOKE_SEEDS_8_4["unit_tests"]); no test scene of the study is generated here.
"""
import itertools
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import experiments.stage_8_4 as runner
import experiments.stage_8_4_train as training
from experiments.stage_7_7c_train import LIBRARY_SEED_7_7C, VALIDATION_SHAPES_SEED_7_7C
from experiments.stage_7_7e import A_GRID, B_GRID, EPSILON_GRID, FIXED_A_GRID
from experiments.stage_8_2_train import frozen_stage_7_2_protocol
from experiments.stage_8_3_train import BOOTSTRAP_SEED_8_3, FORECASTER_SEEDS_8_3, SMOKE_SEEDS_8_3, TEST_SEED_8_3
from src.underwater_arbitration import arbiter_weights, log_prior_trust
from src.underwater_benchmark import FAMILIAR_SHAPES, STEPS, frozen_polygon_family
from src.underwater_environment import shape_mask
from src.underwater_memory import estimate_offsets, memory_predictions
from src.underwater_multimodal import multimodal_scene
from src.underwater_sonar import DEFAULT_POSE, SonarConfig
from src.underwater_sonar_imagination import (
    FAMILIES, GRAMMAR_LABEL, SOURCE_ORDER, acoustic_scene, calibrated, grammar_episode, imagination_features,
    render_grammar_episode, source_stack,
)
from src.underwater_sonar_perception import (
    TRAIN_SEED_8_2, VALIDATION_SEED_8_2, coverage_map, familiar_episode, render_training_episode,
)
from src.underwater_verification import ETA_GRID, combine, trust_weights
from tests.test_stage_8_3 import EARLIER_SEEDS as EARLIER_THAN_8_3

UNIT_SEED = training.SMOKE_SEEDS_8_4["unit_tests"]
CONFIG = SonarConfig()
STAGE_8_3_SEEDS = {TEST_SEED_8_3, BOOTSTRAP_SEED_8_3, *FORECASTER_SEEDS_8_3, *SMOKE_SEEDS_8_3.values()}
EARLIER_SEEDS = set(EARLIER_THAN_8_3) | STAGE_8_3_SEEDS
NEW_SEEDS = [training.TEST_SEED_8_4, training.TEST_SHAPES_SEED_8_4, training.BOOTSTRAP_SEED_8_4,
             *training.BROAD_SEEDS_8_4, *training.SMOKE_SEEDS_8_4.values()]
SCANNED = (".py", ".json", ".md", ".txt", ".log", ".full", ".earlier", ".stage7", ".sh")


class SceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library, cls.validation = training.experience()
        cls.polygons = frozen_polygon_family()

    def test_compositions_family_leaves_the_stage_8_1_scene_unchanged(self):
        held_out = self.library[:2]
        families, templates, latents = acoustic_scene(UNIT_SEED, 0, self.polygons, held_out, CONFIG)
        reference = multimodal_scene(UNIT_SEED, 0, self.polygons, {}, CONFIG)
        self.assertEqual(list(latents), list(FAMILIES))
        for family in FAMILIES[:-1]:
            for (name, latent), (ref_name, ref_latent, _) in zip(latents[family], reference[family]):
                self.assertEqual(name, ref_name)
                self.assertTrue(np.array_equal(latent.occupancy, ref_latent.occupancy))
                self.assertTrue(np.array_equal(latent.masks, ref_latent.masks))
                self.assertEqual(latent.states, ref_latent.states)
                self.assertEqual(tuple(latent.noise_seed), tuple(ref_latent.noise_seed))
        names, size, motion = families["compositions"]
        self.assertEqual((size, motion), (20, "cardinal"))
        for s, (name, latent) in enumerate(latents["compositions"]):
            self.assertTrue(np.array_equal(templates[name], held_out[s]))
            first = latent.states[0]
            self.assertTrue(np.array_equal(latent.occupancy[0, first.row:first.row + 20, first.col:first.col + 20],
                                           held_out[s]))
            self.assertEqual(latent.occupancy[0].sum(), held_out[s].sum())

    def test_compositions_are_held_out(self):
        shapes = runner.compositions_shapes({"compositions_shapes_seed": UNIT_SEED, "test_scenes": 3}, self.library,
                                            self.validation)
        self.assertEqual(shapes.shape, (6, 20, 20))
        seen = {s.tobytes() for s in self.library} | {s.tobytes() for s in self.validation}
        self.assertTrue(all(s.tobytes() not in seen for s in shapes))
        first = runner.compositions_shapes({"compositions_shapes_seed": UNIT_SEED, "test_scenes": 1}, self.library,
                                           self.validation)
        self.assertTrue(np.array_equal(first, shapes[:2]))        # shape i depends only on (seed, i)

    def test_experience_is_the_stage_7_7c_library(self):
        self.assertEqual(self.library.shape, (4096, 20, 20))
        self.assertEqual(self.validation.shape, (512, 20, 20))
        library = {s.tobytes() for s in self.library}
        self.assertTrue(all(s.tobytes() not in library for s in self.validation))


class GrammarEpisodeTests(unittest.TestCase):
    def test_only_the_shape_differs_from_the_stage_8_2_episode(self):
        for index in (0, 1):
            shape = shape_mask(FAMILIAR_SHAPES[index % 2], 15)
            latent, reference = grammar_episode(UNIT_SEED, index, shape), familiar_episode(UNIT_SEED, index)
            self.assertTrue(np.array_equal(latent.occupancy, reference.occupancy))
            self.assertEqual(tuple(latent.noise_seed), tuple(reference.noise_seed))
            self.assertEqual([(s.row, s.col, s.velocity_row, s.velocity_col, s.depth) for s in latent.states],
                             [(s.row, s.col, s.velocity_row, s.velocity_col, s.depth) for s in reference.states])
        ours = render_grammar_episode(UNIT_SEED, 0, shape_mask(FAMILIAR_SHAPES[0], 15))
        theirs = render_training_episode(UNIT_SEED, 0)
        for a, b in zip(ours[:3], theirs[:3]):
            self.assertTrue(np.array_equal(a, b))
        self.assertEqual(ours[3], theirs[3])

    def test_labels_carry_no_seed(self):
        latent = grammar_episode(UNIT_SEED, 3, shape_mask("square", 15))
        self.assertEqual(latent.split, GRAMMAR_LABEL)                  # build_episode's label argument
        self.assertIsNone(re.search(r"\d", GRAMMAR_LABEL))
        self.assertEqual(latent.states[0].shape, "grammar_3")          # the episode index only


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library = training.experience()[0]
        cls.libs = training.libraries(cls.library)
        cls.reader, cls.alpha = training.reader_and_alpha()
        cls.coverage = coverage_map(DEFAULT_POSE)
        cls.features, cls.truth, cls.regions, _, cls.positions = render_grammar_episode(UNIT_SEED, 2, cls.library[7])

    def test_answer_mask_is_non_evidence_not_remembered(self):
        p, evidence = self.reader.read(self.features, self.coverage, DEFAULT_POSE)
        offsets, anchored = estimate_offsets(p, evidence)
        memory, remembered, features = imagination_features(p, evidence, offsets, anchored, self.alpha,
                                                            {"library": (self.libs["library"], (1.,))}, runner.FALLBACK,
                                                            runner.MIN_COUNT)
        expected_memory, expected_remembered = memory_predictions(p, evidence, offsets, anchored, runner.FALLBACK,
                                                                  self.alpha, runner.MIN_COUNT)
        self.assertTrue(np.array_equal(memory, expected_memory) and np.array_equal(remembered, expected_remembered))
        answer = features["answer"]
        self.assertTrue(answer.any())
        self.assertTrue(np.array_equal(features["unknown"], ~evidence & ~remembered & answer[:, None, None]))
        self.assertFalse((features["unknown"] & evidence).any())

    def test_source_stack(self):
        rng = np.random.default_rng([UNIT_SEED, 3])
        shape = (STEPS, 64, 64)
        memory, familiar, broad, smooth, library = (rng.random(shape) for _ in range(5))
        remembered = rng.random(shape) < .2
        unknown = (rng.random(shape) < .5) & ~remembered
        stack = source_stack(memory, remembered, unknown, familiar, broad, smooth, library)
        self.assertEqual(SOURCE_ORDER, ("hybrid", "hybrid_broad", "smooth", "library"))
        base = np.where(remembered, memory, broad)
        expected = [np.where(remembered, memory, familiar), base, np.where(unknown, smooth, base),
                    np.where(unknown, library, base)]
        for got, want in zip(stack, expected):
            self.assertTrue(np.array_equal(got, want))

    def test_calibrated_uses_the_named_map(self):
        features = {"smooth": np.array([[.1, .9]]), "library": np.array([[[.2, .8]]])}
        priors = {"smooth": {"edges": [0., .5], "values": [.0, 1.]}, "smooth_perfect": {"edges": [0., .5], "values": [.3, .7]},
                  "library": {"edges": [0., .5], "values": [.1, .6]}}
        self.assertTrue(np.array_equal(calibrated(features, "smooth", priors), [[0., 1.]]))
        self.assertTrue(np.array_equal(calibrated(features, "smooth", priors, "smooth_perfect"), [[.3, .7]]))
        self.assertTrue(np.array_equal(calibrated(features, "library", priors), [[.1, .6]]))


def synthetic_selection(seed, pairs=2, episodes=2):
    """Full-size sources and the selection inputs built from them exactly as experiments/stage_8_4_train.py does."""
    rng = np.random.default_rng(seed)
    full, inputs = [], []
    for _ in range(episodes):
        sources = rng.random((pairs, 4, STEPS, 6, 6))
        shadow = rng.random((STEPS, 6, 6)) < .4
        truth = rng.random((STEPS, 6, 6)) < .3
        losses = np.cumsum(rng.random((pairs, STEPS, 4)), axis=1)
        novelty = rng.normal(0., 20., STEPS)
        full.append((sources, shadow, truth, losses, novelty))
        inputs.append((sources[:, :, shadow], np.nonzero(shadow)[0], losses, novelty, truth[shadow]))
    return full, inputs


class CalibrationTests(unittest.TestCase):
    def test_eta_selection_matches_full_arrays(self):
        full, inputs = synthetic_selection([UNIT_SEED, 1])
        result = training.select_eta(inputs)
        brier = []
        for eta in ETA_GRID:
            sse = pixels = 0.
            for sources, shadow, truth, losses, _ in full:
                for pair, loss in zip(sources, losses):
                    sse += ((combine(pair, trust_weights(loss, eta)) - truth) ** 2)[shadow].sum()
                    pixels += shadow.sum()
            brier.append(sse / pixels)
        np.testing.assert_allclose(result["brier_by_eta"], brier, rtol=1e-12)
        self.assertEqual(result["eta"], ETA_GRID[int(np.argmin(brier))])

    def test_gate_selection_matches_full_arrays(self):
        full, inputs = synthetic_selection([UNIT_SEED, 2])
        eta = 3.
        result = training.select_gate(inputs, eta)

        def brier(log_prior_of, verified):
            sse = pixels = 0.
            for sources, shadow, truth, losses, novelty in full:
                for pair, loss in zip(sources, losses):
                    w = arbiter_weights(log_prior_of(novelty), loss, eta if verified else 0.)
                    sse += ((combine(pair, w) - truth) ** 2)[shadow].sum()
                    pixels += shadow.sum()
            return sse / pixels

        grid = list(itertools.product(A_GRID, B_GRID, EPSILON_GRID, (False, True)))
        values = [brier(lambda n, a=a, b=b, e=e: log_prior_trust(n, a, b, e), v) for a, b, e, v in grid]
        np.testing.assert_allclose(result["brier_grid"], values, rtol=1e-10)
        a, b, e, v = grid[int(np.argmin(values))]
        self.assertEqual((result["a"], result["b"], result["epsilon"], result["verification"]), (a, b, e, v))
        fixed_grid = list(itertools.product(FIXED_A_GRID, EPSILON_GRID, (False, True)))
        fixed = [brier(lambda n, a=a, e=e: log_prior_trust(np.zeros_like(n), a, 0., e), v) for a, e, v in fixed_grid]
        np.testing.assert_allclose(result["fixed_prior"]["brier_grid"], fixed, rtol=1e-10)

    def test_settings_recipe_and_pins(self):
        settings = training.training_settings()
        self.assertEqual(settings, json.loads(json.dumps(settings)))
        self.assertEqual(settings, training.training_settings())
        frozen = frozen_stage_7_2_protocol()
        for key in training.RECIPE_KEYS:
            self.assertEqual(settings["training"][key], frozen["training"][key])
        self.assertEqual(settings["training"]["seeds"], list(training.BROAD_SEEDS_8_4))
        record = training.stage_7_7c_record()
        self.assertEqual(settings["experience"]["library_sha256"], record["library_sha256"])
        self.assertEqual(settings["code_sha256"], {name: training.sha(ROOT / name) for name in training.TRAINING_CODE})
        self.assertEqual(set(training.TRAINING_CODE), {name for name in training.TRAIN_SOURCES
                                                       if name.startswith(training.OWN_FILES)})
        smoke = training.training_settings(True)
        self.assertEqual(smoke["data"]["seeds"], [training.SMOKE_SEEDS_8_4["smoke_train"],
                                                  training.SMOKE_SEEDS_8_4["smoke_validation"]])
        self.assertEqual(smoke["training"]["epochs"], 1)

    def test_selection_mix_and_spans(self):
        spans = training.EPISODES
        grammar = spans["selection_grammar"][1] - spans["selection_grammar"][0]
        familiar = spans["selection_familiar"][1] - spans["selection_familiar"][0]
        self.assertEqual(familiar / (familiar + grammar), .25)
        self.assertLessEqual(spans["priors"][1], spans["selection_grammar"][0])
        self.assertLessEqual(spans["selection_grammar"][1], 512)
        smoke = training.SMOKE_EPISODES
        self.assertEqual((smoke["selection_familiar"][1] - smoke["selection_familiar"][0])
                         / (smoke["selection_familiar"][1] - smoke["selection_familiar"][0]
                            + smoke["selection_grammar"][1] - smoke["selection_grammar"][0]), .25)

    def test_tau_grid_extends_the_stage_7_7c_grid(self):
        from src.underwater_compositional import TAU_GRID
        self.assertTrue(set(TAU_GRID) < set(training.TAU_GRID_8_4))
        self.assertLess(min(training.TAU_GRID_8_4), min(TAU_GRID))
        self.assertGreater(max(training.TAU_GRID_8_4), max(TAU_GRID))

    def test_training_code_holds_no_test_time_code(self):
        self.assertNotIn("experiments/stage_8_4.py", training.TRAIN_SOURCES)
        self.assertFalse(hasattr(training, "scene_evaluation") or hasattr(training, "compositions_shapes"))

    def test_src_module_holds_no_seed_literal(self):
        text = (ROOT / "src" / "underwater_sonar_imagination.py").read_text()
        for line in text.splitlines():
            if re.search("seed", line, re.I):
                self.assertIsNone(re.search(r"(?<![\w.])\d{5,7}(?![\w.])", line), line)


def synthetic_raw(scenes=3):
    names = runner.instance_names()
    recon = np.zeros((scenes, len(FAMILIES), 2, len(runner.CONDITIONS), len(names), len(runner.REGIONS),
                      len(runner.QUANTITIES)))
    recon[..., 0], recon[..., 1] = 10., 30.                                  # 40 pixels per shape and region
    return {"recon": recon, "forcing": np.zeros((scenes, len(FAMILIES), 2, len(runner.CONDITIONS), len(names), 5)),
            "diagnostics": np.zeros((scenes, len(FAMILIES), 2, len(runner.CONDITIONS), len(runner.DIAGNOSTICS))),
            "predictors": np.array(names)}


def set_error(raw, label, family, value):
    """Squared error per shape and region so that the Brier of `label` on `family` is `value` (all scenes, conditions)."""
    names = list(raw["predictors"])
    for i in runner.members(names, label):
        raw["recon"][:, FAMILIES.index(family), :, :, i, :, 2] = value * 40.
        raw["recon"][:, FAMILIES.index(family), :, :, i, :, 3] = 0.


class StatisticsTests(unittest.TestCase):
    def test_names_and_members(self):
        names = runner.instance_names()
        self.assertEqual(len(names), len(runner.SEEDED) * runner.PAIRS + 1)
        self.assertEqual(len(set(names)), len(names))
        for label in runner.SEEDED:
            self.assertEqual(len(runner.members(names, label)), runner.PAIRS)
        self.assertEqual(runner.members(names, "family_oracle"), [len(names) - 1])
        self.assertTrue(set(runner.members(names, "hybrid")).isdisjoint(runner.members(names, "hybrid_broad")))
        self.assertTrue(set(runner.members(names, "hybrid_broad")).isdisjoint(runner.members(names,
                                                                                            "hybrid_broad_perfect")))

    def test_group_values_ratios_and_best_source(self):
        raw = synthetic_raw()
        for family in FAMILIES:
            for label in runner.LABELS:
                set_error(raw, label, family, .5)
            set_error(raw, "hybrid", family, .2)
            set_error(raw, "family_oracle", family, 0.)
            set_error(raw, "library", family, .08)
        set_error(raw, "library", "polygons", .02)
        choice = runner.best_sources(raw)
        self.assertEqual(choice["polygons"]["standard"], "library")
        values = runner.recon_values(raw, "library", "shape_unfamiliar", "standard", "shadow", "brier", choice)
        np.testing.assert_allclose(values, (.02 + .08 + .08) / 3)
        best = runner.recon_values(raw, "best_source_by_family", "polygons", "standard", "shadow", "brier", choice)
        np.testing.assert_allclose(best, .02)
        settings = {"bootstrap": {"replicates": 50, "seed": UNIT_SEED}}
        ratios = runner.ratio_results(raw, settings, choice)
        removed = ratios["removed_shadow_library_shape_unfamiliar"]
        self.assertNotIn("denominator_interval", removed)                   # no raw squared-error sum in the summary
        np.testing.assert_allclose(removed["denominator_interval_relative"], [1., 1.])
        np.testing.assert_allclose(removed["estimate"], 1 - (.02 + .08 + .08) / (3 * .2))
        np.testing.assert_allclose(ratios["removed_shadow_library_compositions"]["estimate"], 1 - .08 / .2)

    def test_pilot_rule(self):
        raw = synthetic_raw(scenes=4)
        rng = np.random.default_rng([UNIT_SEED, 4])
        for family in FAMILIES:
            for label in runner.LABELS:
                for i in runner.members(list(raw["predictors"]), label):
                    raw["recon"][:, FAMILIES.index(family), :, :, i, :, 2] = 40. * rng.uniform(.01, .2, (4, 1, 1, 1))
        settings = {"bootstrap": {"replicates": 50, "seed": UNIT_SEED}}
        fast = runner.pilot_recommendation(raw, settings, seconds_per_scene=20.)
        self.assertIn(fast["recommended_test_scenes"], runner.PILOT_RULE["candidates"])
        self.assertFalse(fast["time_cap_exceeded_by_every_candidate"])
        slow = runner.pilot_recommendation(raw, settings, seconds_per_scene=1000.)
        self.assertEqual(slow["recommended_test_scenes"], runner.PILOT_RULE["candidates"][0])
        self.assertTrue(slow["time_cap_exceeded_by_every_candidate"])

    def test_verdicts(self):
        contrasts = [{"id": rule["contrast"], "low": low, "high": high}
                     for rule, (low, high) in zip(runner.VERDICT_RULES.values(),
                                                  ((-.2, -.1), (.1, .2), (-.1, .1), (None, None), (-.3, -.01)))]
        self.assertEqual(list(runner.verdicts(contrasts).values()),
                         ["supported", "contradicted", "inconclusive", "undefined", "supported"])

    def test_contrasts_are_well_formed(self):
        ids = [c["id"] for c in runner.CONTRASTS]
        self.assertEqual(len(ids), len(set(ids)))
        primaries = [c for c in runner.CONTRASTS if c["role"].startswith("primary")]
        self.assertEqual([c["id"] for c in primaries], runner.PILOT_RULE["contrasts"])
        self.assertEqual([c["group"] for c in primaries], ["shape_unfamiliar"] * 3 + ["compositions", "all_families"])
        self.assertTrue(all(c["region"] == "shadow" and c["condition"] == "standard" for c in primaries))
        self.assertEqual(runner.FAMILY_GROUPS["shape_unfamiliar"], ("polygons", "geometry", "combined"))
        for c in runner.CONTRASTS:
            self.assertIn(c["first"], runner.LABELS)
            self.assertIn(c["second"], runner.LABELS)
            self.assertTrue(c["group"] in runner.FAMILY_GROUPS or c["group"] in FAMILIES)
            self.assertIn(c["region"], runner.REGIONS)
        self.assertEqual({r["contrast"] for r in runner.VERDICT_RULES.values()}, set(runner.PILOT_RULE["contrasts"]))
        for name in runner.CO_HEADLINES:
            self.assertTrue(name.startswith(("removed_shadow_", "arbitration_gap")))


class SeedTests(unittest.TestCase):
    def test_earlier_seed_set_covers_reused_stages(self):
        for seed in (LIBRARY_SEED_7_7C, VALIDATION_SHAPES_SEED_7_7C, TRAIN_SEED_8_2, VALIDATION_SEED_8_2, TEST_SEED_8_3):
            self.assertIn(seed, EARLIER_SEEDS)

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

    def test_no_earlier_seed_literal_in_stage_8_4_files(self):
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
