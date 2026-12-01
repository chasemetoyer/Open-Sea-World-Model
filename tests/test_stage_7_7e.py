"""Stage 7.7E tests: the novelty signal (exact reuse of the Stage 7.7C model), the gate and arbiter, the reuse of Stage
7.7D, statistics and fresh seeds.

Data come from explicit arrays or the dedicated unit-test seed SMOKE_SEEDS_7_7E["unit_tests"]; the reuse test renders one
smoke scene of the dedicated smoke seed. No test renders this study's test seed or an earlier test seed.
"""
import itertools
import re
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import stage_7_7a, stage_7_7b, stage_7_7c, stage_7_7d
from experiments import stage_7_7c_train as training
from experiments import stage_7_7e as runner
from experiments.stage_7_2 import pick_device
from experiments.stage_7_4_7_6_v2 import ReferenceCache
from src.underwater_arbitration import _scores, arbiter_weights, log_evidence, log_prior_trust, novelty_features, prior_trust
from src.underwater_benchmark import (
    FROZEN_SHAPE_SEED, TEST_SEEDS, TRAIN_SEED, VALIDATION_SEED, frozen_polygon_family,
)
from src.underwater_benchmark_v2 import BOOTSTRAP_SEED_V2, SMOKE_SEEDS_V2, TEST_SEED_V2
from src.underwater_compositional import CANVAS, RESOLUTION, ShapeLibrary, library_predictive, placement_grid
from src.underwater_environment import SPLIT_SEEDS, shape_mask
from src.underwater_grammar import grammar_shapes
from src.underwater_retest_v2 import BOOTSTRAP_SEEDS_RETEST, SAMPLING_SEED_RETEST, SMOKE_SEEDS_RETEST, TEST_SEEDS_RETEST
from src.underwater_verification import trust_weights

ROOT = Path(__file__).resolve().parents[1]
UNIT_SEED = runner.SMOKE_SEEDS_7_7E["unit_tests"]
REUSE_SCENE = 2         # a unit-test-seed scene with hidden object pixels and verified frames (asserted in the test)
OWN_FILES = ("research/stage_7_7e/", "results/stage_7_7e/", "src/underwater_arbitration.py", "experiments/stage_7_7e",
             "tests/test_stage_7_7e.py", "research/stage_7/protected_sha256_before_stage_7_7e.json", "research/stage_7_7/",
             "research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/STAGE_7_REPORT.md",
             "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json",
             "research/stage_7/final_verification.log")


def small_library():
    """Three shapes: the familiar square on the canvas and two grammar shapes of the unit-test seed."""
    square = np.zeros((CANVAS, CANVAS), dtype=bool)
    square[2:17, 3:18] = shape_mask("square", 15)
    return ShapeLibrary(np.concatenate([square[None], grammar_shapes(UNIT_SEED, 2)[0]]))


def placed_sequence(name, steps=6):
    """A static 15-pixel shape, partly hidden by a strip that recedes by two columns per frame."""
    mask = shape_mask(name, 15)
    p = np.zeros((steps, 64, 64))
    masks = np.ones((steps, 64, 64), dtype=bool)
    p[:, 20:20 + mask.shape[0], 25:25 + mask.shape[1]] = mask
    for t in range(steps):
        masks[t][:, 30 + 2 * t:40] = False
    return np.where(masks, p, 0.), masks


class NoveltyTests(unittest.TestCase):
    def test_log_evidence_is_the_stage_7_7c_model(self):
        """Brute force over (shape, position): the log evidence, and the posterior it implies equals library_predictive."""
        library = small_library()
        rng = np.random.default_rng(UNIT_SEED)
        weights = np.zeros((RESOLUTION, RESOLUTION))
        weights[18:40, 20:44] = rng.normal(0., 2., (22, 24))
        cells = np.zeros((RESOLUTION, RESOLUTION), dtype=bool)
        cells[24:30, 28:33] = True
        tau = 4.
        row_start, rows, col_start, cols, relaxed = placement_grid(cells)
        self.assertFalse(relaxed)
        padded = np.pad(weights, CANVAS)
        logits, placed = [], []
        for n in range(len(library)):
            for r in range(row_start, row_start + rows):
                for c in range(col_start, col_start + cols):
                    if not (r + library.r0[n] >= 0 and r + library.r1[n] <= RESOLUTION - 1
                            and c + library.c0[n] >= 0 and c + library.c1[n] <= RESOLUTION - 1):
                        continue
                    window = padded[r + CANVAS:r + 2 * CANVAS, c + CANVAS:c + 2 * CANVAS]
                    logits.append((library.masks[n] * window).sum() / tau + library.log_prior[n])
                    canvas = np.zeros((RESOLUTION + 2 * CANVAS,) * 2)
                    canvas[r + CANVAS:r + 2 * CANVAS, c + CANVAS:c + 2 * CANVAS] = library.masks[n]
                    placed.append(canvas[CANVAS:-CANVAS, CANVAS:-CANVAS])
        logits = np.array(logits)
        top = logits.max()
        expected = top + np.log(np.exp(logits - top).sum()) - np.log(len(library))
        self.assertAlmostEqual(log_evidence(library, weights, cells, tau), expected, places=9)
        posterior = np.exp(logits - top) / np.exp(logits - top).sum()
        predictive, _ = library_predictive(library, weights, cells, (tau,))
        np.testing.assert_allclose(np.tensordot(posterior, np.array(placed), 1), predictive[0], atol=1e-10)

    def test_log_evidence_without_evidence_is_the_prior_mass_of_the_covering_placements(self):
        library = small_library()
        cells = np.zeros((RESOLUTION, RESOLUTION), dtype=bool)
        cells[30, 30] = True
        _, valid = _scores(library, np.zeros((RESOLUTION, RESOLUTION)), placement_grid(cells))
        mass = (valid.sum(1) * np.exp(library.log_prior)).sum() / len(library)
        self.assertAlmostEqual(log_evidence(library, np.zeros((RESOLUTION, RESOLUTION)), cells, 4.), np.log(mass), places=10)

    def test_novelty_separates_familiar_from_unfamiliar_shapes_and_is_causal(self):
        libs = stage_7_7c.libraries()
        offsets, anchored = np.zeros((6, 2), dtype=int), np.ones(6, dtype=bool)
        means = {}
        for name in ("square", "triangle", "crescent", "chevron"):
            p, masks = placed_sequence(name)
            novelty, evidence = novelty_features(p, masks, offsets, anchored, .01, libs["library"], libs["library_familiar"], 4.)
            self.assertTrue(np.all(novelty[~evidence] == 0.))
            means[name] = novelty[evidence].mean()
            changed = p.copy()
            changed[4:] = 0.                                              # later frames cannot change earlier novelty
            later, _ = novelty_features(changed, masks, offsets, anchored, .01, libs["library"], libs["library_familiar"], 4.)
            np.testing.assert_array_equal(later[:4], novelty[:4])
        self.assertLess(max(means["square"], means["triangle"]), 0.)
        self.assertGreater(min(means["crescent"], means["chevron"]), 0.)
        empty, flags = novelty_features(np.zeros((3, 64, 64)), np.ones((3, 64, 64), dtype=bool), np.zeros((3, 2), dtype=int),
                                        np.ones(3, dtype=bool), .01, libs["library"], libs["library_familiar"], 4.)
        self.assertEqual(empty.tolist(), [0., 0., 0.])
        self.assertFalse(flags.any())


class ArbiterTests(unittest.TestCase):
    def test_prior_trust(self):
        novelty = np.array([-10., 0., 10.])
        prior = prior_trust(novelty, 1., .5, 1 / 6)
        np.testing.assert_allclose(prior.sum(1), 1.)
        g = 1 / (1 + np.exp(-(1. - .5 * novelty)))
        np.testing.assert_allclose(prior[:, 0], g)
        np.testing.assert_allclose(prior[:, 1], (1 - g) / 6)
        np.testing.assert_allclose(prior[:, 2], (1 - g) / 6)
        np.testing.assert_allclose(prior[:, 3], (1 - g) * 2 / 3)
        self.assertTrue((np.diff(prior[:, 0]) < 0).all())                 # more novelty, less trust in the familiar network
        np.testing.assert_allclose(prior_trust(novelty, 0., 0., 1 / 3), [[.5, 1 / 6, 1 / 6, 1 / 6]] * 3)
        np.testing.assert_allclose(prior_trust(novelty, -2., 1., 0.)[:, 1:3], 0.)
        np.testing.assert_allclose(np.exp(log_prior_trust(novelty, 1., .5, 1 / 6)), prior, rtol=1e-12)
        saturated = log_prior_trust(np.array([-15., -300.]), 0., 3., 1 / 3)       # z = 45 and 900: 1 - g underflows linearly
        np.testing.assert_allclose(saturated[:, 1], -np.array([45., 900.]) + np.log(1 / 3), rtol=1e-12)
        self.assertTrue(np.isfinite(saturated).all())
        self.assertTrue(np.isneginf(log_prior_trust(novelty, 0., 1., 0.)[:, 1:3]).all())

    def test_arbiter_weights(self):
        losses = np.array([[0., 0., 0., 0.], [1., 3., 1., 2.], [2., 9., 1., 4.]])
        uniform = np.log(np.full((3, 4), .25))
        np.testing.assert_allclose(arbiter_weights(uniform, losses, 3.), trust_weights(losses, 3.))   # Stage 7.7D mixture
        log_prior = log_prior_trust(np.array([5., 5., 5.]), 0., .2, 1 / 6)
        prior = np.exp(log_prior)
        np.testing.assert_allclose(arbiter_weights(log_prior, losses, 3.)[0], prior[0])             # nothing verified yet
        np.testing.assert_allclose(arbiter_weights(log_prior, np.zeros((3, 4)), 3.), prior)         # novelty gate
        sharp = arbiter_weights(log_prior, losses, 1e3)
        np.testing.assert_allclose(sharp[2], [0., 0., 1., 0.], atol=1e-12)
        zero_share = arbiter_weights(log_prior_trust(np.zeros(3), 0., 1., 0.), losses, 1e3)        # epsilon 0
        np.testing.assert_allclose(zero_share[2, 1:3], 0.)
        np.testing.assert_allclose(zero_share[2], [1., 0., 0., 0.], atol=1e-12)
        # review finding: a prior saturated in linear space (1 - g rounds to 0) must still let verification move trust
        weights = arbiter_weights(log_prior_trust(np.array([-15.]), 0., 3., 1 / 3), np.array([[20., 0., 0., 0.]]), 3.)
        hybrid = 1 / (1 + 3 * np.exp(-45. + np.log(1 / 3) + 60.))
        np.testing.assert_allclose(weights[0], [hybrid] + [(1 - hybrid) / 3] * 3, rtol=1e-9)
        self.assertGreater(weights[0, 0], 3e-7)
        self.assertLess(weights[0, 0], 3.2e-7)

    def test_the_fixed_prior_family_contains_both_stage_7_7d_predictors(self):
        a = float(-np.log(3.))
        self.assertIn(a, runner.FIXED_A_GRID)
        self.assertIn(1 / 3, runner.EPSILON_GRID)
        self.assertEqual(runner.VERIFICATION_OPTIONS, (False, True))
        log_prior = log_prior_trust(np.zeros(3), a, 0., 1 / 3)
        np.testing.assert_allclose(np.exp(log_prior), .25)
        losses = np.array([[0., 0., 0., 0.], [1., 3., 1., 2.], [2., 9., 1., 4.]])
        np.testing.assert_allclose(arbiter_weights(log_prior, losses, runner.ETA), trust_weights(losses, runner.ETA),
                                   rtol=1e-12)                                       # verification on: the mixture
        np.testing.assert_allclose(arbiter_weights(log_prior, losses, 0.), .25, rtol=1e-12)   # off: the plain average

    def test_selection_with_the_verification_choice(self):
        grid = list(itertools.product((-1., 0., 1.), runner.VERIFICATION_OPTIONS))
        sums = np.array([5., 4., 3., 6., 7., 8.])                      # best: a = 0 without verification
        chosen = runner._selection(grid, sums, 10, ("a", "verification"), ((-1., 0., 1.), runner.VERIFICATION_OPTIONS))
        self.assertEqual((chosen["a"], chosen["verification"]), (0., False))
        self.assertIs(chosen["verification"], False)
        self.assertEqual(chosen["selected_at_grid_edge"], {"a": False})
        self.assertEqual(chosen["best_brier_by_verification"], {"off": .3, "on": .4})
        saved = {**chosen, "fixed_prior": dict(chosen)}
        self.assertTrue(runner.selections_match({**saved, "brier": .3 * (1 + 1e-8)}, saved))
        self.assertFalse(runner.selections_match({**saved, "verification": True}, saved))
        self.assertFalse(runner.selections_match({**saved, "fixed_prior": {**chosen, "best_brier_by_verification":
                                                                           {"off": .3, "on": .41}}}, saved))
        reordered = {**chosen, "best_brier_by_verification": {"on": .4, "off": .3}}
        self.assertTrue(runner.selections_match({**reordered, "fixed_prior": dict(chosen)}, saved))     # key order is irrelevant
        self.assertFalse(runner.selections_match({**saved, "brier_grid": chosen["brier_grid"][:-1]}, saved))  # no exception


class ReuseTests(unittest.TestCase):
    def test_shared_predictors_equal_stage_7_7d(self):
        """On one unit-test-seed scene with hidden object pixels and reveals, every predictor shared with Stage 7.7D
        (sources, uniform, mixture) gives identical sums, and a fixed prior set to the uniform prior reproduces the
        Stage 7.7D mixture."""
        settings = runner.protocol_settings(smoke=True)
        settings.update(test_seed=UNIT_SEED, test_scenes=REUSE_SCENE + 1)
        device = pick_device()
        libs, models = stage_7_7c.libraries(), stage_7_7c.load_networks(device)
        sources = stage_7_7c.calibrate(settings["source_calibration"]["settings"], libs)
        held_out = stage_7_7c.compositions_shapes(settings)
        polygons, references = frozen_polygon_family(), ReferenceCache()
        old, _, old_hash = stage_7_7d.scene_evaluation(settings, REUSE_SCENE, models, references, polygons, held_out, libs,
                                                       {"sources": sources, "eta": {"eta": runner.ETA}}, device)
        calibration = {"sources": sources, "eta": runner.ETA, "novelty_tau": sources["priors"]["library"]["tau"],
                       "gate": {"a": 0., "b": .3, "epsilon": 1 / 6, "verification": True,
                                "fixed_prior": {"a": float(-np.log(3.)), "epsilon": 1 / 3, "verification": True}}}
        new, diagnostics, new_hash = runner.scene_evaluation(settings, REUSE_SCENE, models, references, polygons, held_out,
                                                             libs, calibration, device)
        self.assertEqual(old_hash, new_hash)
        self.assertGreater(new[..., 0, :, 0].sum(), 0)          # hidden object pixels (stat 0 summed over the strip regions)
        self.assertGreater(np.nanmax(diagnostics[..., runner.DIAGNOSTICS.index("verified_frame_fraction")]), 0)
        old_names, new_names = stage_7_7d.instances(), runner.instances()
        shared = [name for name in new_names if name in old_names]
        self.assertEqual(len(shared), len(new_names) - 4 * len(runner.PAIRS))     # all but the four new combinations
        for name in shared:
            np.testing.assert_array_equal(new[:, :, :, new_names.index(name)], old[:, :, :, old_names.index(name)])
        for i in range(len(runner.PAIRS)):
            fixed, mixture = new[:, :, :, new_names.index(f"fixed_prior_s{i}")], new[:, :, :, new_names.index(f"mixture_s{i}")]
            np.testing.assert_array_equal(fixed[..., :2], mixture[..., :2])
            np.testing.assert_allclose(fixed, mixture, rtol=1e-9, atol=1e-9)
            np.testing.assert_array_equal(new[:, :, :, new_names.index(f"arbiter_s{i}")],              # verification on
                                          new[:, :, :, new_names.index(f"novelty_verified_s{i}")])
        # the other flag combination: both rules without verification (the fixed prior at the uniform point = uniform)
        calibration["gate"] = {**calibration["gate"], "verification": False,
                               "fixed_prior": {**calibration["gate"]["fixed_prior"], "verification": False}}
        off, _, _ = runner.scene_evaluation(settings, REUSE_SCENE, models, references, polygons, held_out, libs, calibration,
                                            device)
        for name in shared + [f"novelty_gate_s{i}" for i in range(len(runner.PAIRS))]:
            np.testing.assert_array_equal(off[:, :, :, new_names.index(name)], new[:, :, :, new_names.index(name)])
        for i in range(len(runner.PAIRS)):
            np.testing.assert_array_equal(off[:, :, :, new_names.index(f"arbiter_s{i}")],
                                          off[:, :, :, new_names.index(f"novelty_gate_s{i}")])
            np.testing.assert_allclose(off[:, :, :, new_names.index(f"fixed_prior_s{i}")],
                                       off[:, :, :, new_names.index(f"uniform_s{i}")], rtol=1e-9, atol=1e-9)
        self.assertTrue(np.isfinite(diagnostics[..., runner.DIAGNOSTICS.index("mean_gate_familiar")]).all())
        weights = diagnostics[..., [runner.DIAGNOSTICS.index(f"final_arbiter_weight_{label}") for label in runner.SOURCE_LABELS]]
        np.testing.assert_allclose(weights.sum(-1), 1.)


class StatisticsTests(unittest.TestCase):
    def test_ratio_terms_and_verdicts(self):
        sse = np.zeros((2, len(runner.LABELS), len(runner.REGION_LIST)))
        strip = runner.REGION_LIST.index("strip")
        sse[:, runner.LABELS.index("uniform"), strip] = [10., 10.]
        sse[:, runner.LABELS.index("arbiter"), strip] = [8., 7.]
        sse[:, runner.LABELS.index("best_source_by_family"), strip] = [6., 6.]
        numerator, denominator = runner.ratio_terms(sse, runner.RATIOS["closure_arbiter"])
        np.testing.assert_allclose(numerator, [2., 3.])
        np.testing.assert_allclose(denominator, [4., 4.])
        entries = [{"id": e["id"], "mean": -.1, "low": -.2, "high": -.01} for e in runner.CONTRASTS]
        ratios = {"closure_arbiter": {"estimable": True, "low": .55, "high": .8, "denominator_interval": [1., 2.]},
                  "removed_strip_arbiter": {"estimable": True, "low": .52, "high": .7, "denominator_interval": [5., 9.]}}
        self.assertEqual(runner.verdicts(entries, ratios),
                         {"R1_novelty_rule_beats_no_novelty_rule": "supported", "R2_arbiter_beats_verification_alone": "supported",
                          "R3_arbiter_beats_best_single_source": "supported", "R4_arbitration_gap": "most_closed",
                          "R5_how_much": "most"})
        cases = [((.1, .4, [1., 2.]), "less_than_half_closed"), ((.3, .9, [1., 2.]), "unresolved"),
                 ((.56, .64, [-12., -8.]), "averaging_beats_selection"), ((None, None, [-1., 2.]), "not_estimable"),
                 ((.6, .9, [-1., 2.]), "not_estimable")]
        for (low, high, denominator), expected in cases:
            ratios["closure_arbiter"] = {"estimable": low is not None, "low": low, "high": high,
                                         "denominator_interval": denominator}
            self.assertEqual(runner.verdicts(entries, ratios)["R4_arbitration_gap"], expected)
        next(e for e in entries if e["id"] == "A1_arbiter_vs_fixed_prior").update(low=.01, high=.2)
        next(e for e in entries if e["id"] == "A2_arbiter_vs_verification").update(low=-.01, high=.2)
        result = runner.verdicts(entries, ratios)
        self.assertEqual(result["R1_novelty_rule_beats_no_novelty_rule"], "contradicted")
        self.assertEqual(result["R2_arbiter_beats_verification_alone"], "null")
        self.assertEqual(result["R3_arbiter_beats_best_single_source"], "supported")
        # review finding: a negative excess (the familiar network beating the oracle) must not read as "most"
        ratios["removed_strip_arbiter"] = {"estimable": True, "low": .85, "high": .95, "denominator_interval": [-9., -5.]}
        self.assertEqual(runner.verdicts(entries, ratios)["R5_how_much"], "negative_excess")

    def test_novelty_auroc(self):
        diagnostics = np.full((4, len(runner.FAMILIES), 2, 3, len(runner.DIAGNOSTICS)), np.nan)
        column = runner.DIAGNOSTICS.index("mean_novelty")
        for f, family in enumerate(runner.FAMILIES):
            diagnostics[..., f, :, :, column] = -5. if family == "familiar" else f
        diagnostics[0, runner.FAMILIES.index("motion"), :, :, column] = np.nan     # sequences without evidence are skipped
        result = runner.novelty_auroc({"diagnostics": diagnostics})
        self.assertNotIn("familiar", result)
        self.assertEqual(set(result.values()), {1.})

    def test_specifications(self):
        for spec in runner.CONTRASTS:
            self.assertIn(spec["first"], runner.LABELS)
            self.assertIn(spec["second"], runner.LABELS)
            self.assertIn(spec["region"], runner.REGION_LIST)
            self.assertIn(spec["family"], runner.TABLE_FAMILIES)
        self.assertEqual(len({spec["id"] for spec in runner.CONTRASTS}), len(runner.CONTRASTS))
        for spec in runner.RATIOS.values():
            for term in (spec["numerator"], spec["denominator"]):
                self.assertIn(term[1], runner.REGION_LIST)
                self.assertTrue(all(label in runner.LABELS for label in term[2:]))
        self.assertEqual(set(runner.verdicts([{"id": e["id"], "mean": 0., "low": -1., "high": 1.} for e in runner.CONTRASTS],
                                             {"closure_arbiter": {"estimable": False, "low": None, "high": None,
                                                                  "denominator_interval": [-1., 1.]},
                                              "removed_strip_arbiter": {"estimable": False,
                                                                        "denominator_interval": [-1., 1.]}})),
                         {key for key in runner.DECISION_RULES if key.startswith("R")})
        self.assertEqual(runner.SOURCE_LABELS, ("hybrid", "hybrid_broad", "smooth", "library"))   # prior_trust's order
        self.assertIn(0., runner.A_GRID)
        self.assertIn(1 / 3, runner.EPSILON_GRID)                     # the equal split over the broad sources is a candidate


class SeedTests(unittest.TestCase):
    def test_new_seeds_were_never_used_before(self):
        seeds = [runner.TEST_SEED_7_7E, runner.BOOTSTRAP_SEED_7_7E, runner.TEST_SHAPES_SEED_7_7E, *runner.SMOKE_SEEDS_7_7E.values()]
        self.assertEqual(len(seeds), len(set(seeds)))
        earlier = (set(TEST_SEEDS.values()) | set(SPLIT_SEEDS.values()) | {TRAIN_SEED, VALIDATION_SEED, FROZEN_SHAPE_SEED}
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
                      *stage_7_7d.SMOKE_SEEDS_7_7D.values()})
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
