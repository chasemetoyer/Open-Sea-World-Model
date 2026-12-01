"""Stage 7.7C tests: the part grammar, exact Bayesian library inference, the shared answer mask, statistics and fresh
seeds.

Scenes and shapes come from explicit arrays or the dedicated unit-test seed SMOKE_SEEDS_7_7C["unit_tests"]. No test
renders this study's test seed or any earlier stage's test seed.
"""
import itertools
import re
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import stage_7_7a, stage_7_7b
from experiments import stage_7_7c as runner
from experiments import stage_7_7c_train as training
from src.underwater_benchmark import (
    FROZEN_SHAPE_SEED, TEST_OCCLUSION_FRACTIONS, TEST_SEEDS, TRAIN_SEED, VALIDATION_SEED, build_episode, draw_scene,
)
from src.underwater_benchmark_v2 import BOOTSTRAP_SEED_V2, SMOKE_SEEDS_V2, TEST_SEED_V2
from src.underwater_completion import component_sizes
from src.underwater_compositional import (
    CANVAS, ShapeLibrary, best_iou, compositional_features, evidence_weights, library_predictive, placement_grid,
)
from src.underwater_environment import SPLIT_SEEDS
from src.underwater_grammar import MIN_AREA, grammar_shapes, part_mask
from src.underwater_memory import memory_predictions
from src.underwater_retest_v2 import BOOTSTRAP_SEEDS_RETEST, SAMPLING_SEED_RETEST, SMOKE_SEEDS_RETEST, TEST_SEEDS_RETEST

ROOT = Path(__file__).resolve().parents[1]
UNIT_SEED = runner.SMOKE_SEEDS_7_7C["unit_tests"]
OWN_FILES = ("research/stage_7_7c/", "results/stage_7_7c/", "src/underwater_compositional.py", "src/underwater_grammar.py",
             "experiments/stage_7_7c", "tests/test_stage_7_7c.py", "research/stage_7/protected_sha256_before_stage_7_7c.json",
             "research/stage_7_7/", "research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md",
             "research/stage_7/STAGE_7_REPORT.md", "research/stage_7/hypothesis_status.json",
             "research/stage_7/completion_manifest.json", "research/stage_7/final_verification.log")


def brute_force_predictive(library, weights, cells, tau):
    """Explicit loops over shapes and covering canvases (same model as library_predictive)."""
    rr, cc = np.nonzero(cells)
    rows = range(rr.max() - CANVAS + 1, rr.min() + 1)
    cols = range(cc.max() - CANVAS + 1, cc.min() + 1)
    logits, hypotheses = [], []
    for s, mask in enumerate(library.masks):
        for pr, pc in itertools.product(rows, cols):
            r, c = np.nonzero(mask)
            r, c = r + pr, c + pc
            if r.min() < 0 or c.min() < 0 or r.max() > 63 or c.max() > 63:
                continue
            logits.append(weights[r, c].sum() / tau + library.log_prior[s])
            hypotheses.append((r, c))
    logits = np.array(logits)
    post = np.exp(logits - logits.max())
    post /= post.sum()
    out = np.zeros((64, 64))
    for w, (r, c) in zip(post, hypotheses):
        out[r, c] += w
    return out


class GrammarTests(unittest.TestCase):
    def test_shapes_are_deterministic_connected_and_fit_the_canvas(self):
        shapes, parts = grammar_shapes(UNIT_SEED, 200)
        again, _ = grammar_shapes(UNIT_SEED, 200)
        np.testing.assert_array_equal(shapes, again)
        self.assertEqual(shapes.shape, (200, CANVAS, CANVAS))
        self.assertTrue(((parts >= 1) & (parts <= 3)).all())
        self.assertTrue((shapes.sum((1, 2)) >= MIN_AREA).all())
        stray = np.array([shape.sum() - component_sizes(shape)[shape].max() for shape in shapes])
        # Parts are attached at the union's boundary; rasterizing a thin rotated tip can leave one stray pixel
        # (about 1% of shapes in a 2,000-shape design check); nothing else is disconnected.
        self.assertLessEqual(stray.max(), 1)
        self.assertLess((stray > 0).mean(), .05)

    def test_exclusion_and_minimum_parts(self):
        library, _ = grammar_shapes(UNIT_SEED, 300)
        held_out, parts = grammar_shapes(UNIT_SEED + 1, 100, min_parts=2, exclude={s.tobytes() for s in library})
        self.assertTrue((parts >= 2).all())
        self.assertFalse({s.tobytes() for s in held_out} & {s.tobytes() for s in library})

    def test_part_masks(self):
        rectangle = part_mask("rectangle", 10, 4, 0, (32, 32))
        self.assertEqual(rectangle.sum(), 40)
        np.testing.assert_array_equal(part_mask("rectangle", 10, 4, 90, (32, 32)), rectangle.T)
        triangle = part_mask("triangle", 12, 8, 0, (32, 32))
        cols = np.nonzero(triangle)[1]
        widths = [triangle[:, c].sum() for c in range(cols.min(), cols.max() + 1)]
        self.assertGreater(widths[0], widths[-1])                    # base on the left, apex on the right at 0 degrees


class InferenceTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(UNIT_SEED)
        self.library = ShapeLibrary(grammar_shapes(UNIT_SEED, 6)[0])
        self.weights = np.where(rng.random((64, 64)) < .3, 0., rng.normal(0, 1.5, (64, 64)))
        self.cells = np.zeros((64, 64), dtype=bool)
        self.cells[20:26, 30:34] = True

    def test_predictive_equals_a_brute_force_posterior(self):
        for tau in (1., 4.):
            fast, relaxed = library_predictive(self.library, self.weights, self.cells, (tau,))
            self.assertFalse(relaxed)
            np.testing.assert_allclose(fast[0], brute_force_predictive(self.library, self.weights, self.cells, tau),
                                       atol=1e-12)

    def test_relaxation_when_no_canvas_covers_the_cells(self):
        cells = np.zeros((64, 64), dtype=bool)
        cells[5, 5] = cells[40, 40] = True
        self.assertTrue(placement_grid(cells)[4])
        predictive, relaxed = library_predictive(self.library, self.weights, cells, (2.,))
        self.assertTrue(relaxed)
        self.assertEqual(predictive.shape, (1, 64, 64))
        self.assertTrue(np.isfinite(predictive).all())

    def test_true_shape_is_recovered_from_clean_evidence(self):
        shape = self.library.masks[3]
        truth = np.zeros((64, 64), dtype=bool)
        truth[22:22 + CANVAS, 18:18 + CANVAS] = shape
        known = np.ones((64, 64), dtype=bool)
        cols = np.nonzero(truth.any(0))[0]
        known[:, cols[len(cols) // 2]:cols[len(cols) // 2] + 3] = False   # a hidden band through the object
        values = np.where(known, np.where(truth, .99, .01), 0.)
        cells = known & truth
        predictive, _ = library_predictive(self.library, evidence_weights(values, known), cells, (1.,))
        hidden = ~known
        np.testing.assert_allclose(predictive[0][hidden], truth[hidden], atol=1e-3)

    def test_inference_is_bitwise_deterministic(self):
        a, _ = library_predictive(self.library, self.weights, self.cells, (1., 8.))
        b, _ = library_predictive(self.library, self.weights, self.cells, (1., 8.))
        self.assertTrue(np.array_equal(a, b))

    def test_best_iou(self):
        self.assertAlmostEqual(best_iou(self.library, np.roll(self.library.masks[2], 1, axis=1)), 1.)
        self.assertLess(best_iou(self.library, np.eye(CANVAS, dtype=bool)), 1.)


class FeatureTests(unittest.TestCase):
    def test_answer_mask_is_the_hidden_never_observed_cells_of_answer_frames(self):
        library = ShapeLibrary(grammar_shapes(UNIT_SEED, 8)[0])
        shapes = grammar_shapes(UNIT_SEED + 2, 4)[0]
        for index, shape in enumerate(shapes):
            draw = draw_scene(UNIT_SEED, index, occlusion_fraction=TEST_OCCLUSION_FRACTIONS[index % 3])
            latent = build_episode(draw, shape, "unit", "unit", index)
            positions = np.array([[state.row, state.col] for state in latent.states])
            p = np.where(latent.masks, latent.occupancy, False).astype(float)
            always = np.ones(12, dtype=bool)
            _, remembered = memory_predictions(p, latent.masks, positions, always, .5, .01, 1.)
            features = compositional_features(p, latent.masks, positions, always, .01, {"lib": (library, (2.,))})
            expected = ~latent.masks & ~remembered & features["answer"][:, None, None]
            np.testing.assert_array_equal(features["unknown"], expected)
            self.assertTrue((features["lib"][:, ~features["unknown"]] == 0).all())
            changed = p.copy()
            changed[8:] = 1 - changed[8:]
            later = compositional_features(changed, latent.masks, positions, always, .01, {"lib": (library, (2.,))})
            for name in ("unknown", "smooth", "lib"):
                np.testing.assert_array_equal(features[name][..., :8, :, :] if name == "lib" else features[name][:8],
                                              later[name][..., :8, :, :] if name == "lib" else later[name][:8])


class StatisticsTests(unittest.TestCase):
    def test_ratio_terms(self):
        sse = np.zeros((2, len(runner.LABELS), len(runner.REGION_LIST)))
        strip = runner.REGION_LIST.index("strip")
        sse[:, runner.LABELS.index("v2_temporal"), strip] = [10., 20.]
        sse[:, runner.LABELS.index("family_oracle"), strip] = [2., 4.]
        sse[:, runner.LABELS.index("library"), strip] = [6., 12.]
        sse[:, runner.LABELS.index("hybrid_broad"), strip] = [8., 14.]
        numerator, denominator = runner.ratio_terms(sse, runner.RATIOS["removed_strip_library"])
        np.testing.assert_allclose(numerator, [4., 8.])
        np.testing.assert_allclose(denominator, [8., 16.])
        added, _ = runner.ratio_terms(sse, runner.RATIOS["added_strip_library"])
        np.testing.assert_allclose(added, [2., 2.])

    def test_specifications_name_known_labels_regions_and_families(self):
        for spec in runner.CONTRASTS:
            self.assertIn(spec["first"], runner.LABELS)
            self.assertIn(spec["second"], runner.LABELS)
            self.assertIn(spec["region"], runner.REGION_LIST)
            self.assertIn(spec["family"], runner.TABLE_FAMILIES)
        self.assertEqual(len({spec["id"] for spec in runner.CONTRASTS}), len(runner.CONTRASTS))
        for spec in runner.RATIOS.values():
            self.assertIn(spec["families"], runner.GROUPS)
            for term in (spec["numerator"], spec["denominator"]):
                self.assertIn(term[1], runner.REGION_LIST)
                for label in term[2:]:
                    self.assertIn(label, runner.LABELS)

    def test_verdicts(self):
        entries = [{"id": e["id"], "mean": 0., "low": -1., "high": 1.} for e in runner.CONTRASTS]
        next(e for e in entries if e["id"] == "P1_library_vs_broad_network").update(low=-.02, high=-.01)
        next(e for e in entries if e["id"] == "P2c_held_out_compositions").update(low=.01, high=.02)
        result = runner.verdicts(entries, {"removed_strip_library": {"estimable": True, "low": .55, "high": .7}})
        self.assertEqual(result, {"R1_library_beats_broad_network": "supported", "R2_library_beats_smoothness": "null",
                                  "R3a_held_out_compositions_vs_broad_network": "null",
                                  "R3b_held_out_compositions_vs_smoothness": "contradicted",
                                  "R4_how_much_memory_and_library_solve": "most"})
        self.assertEqual(set(result), {key for key in runner.DECISION_RULES if key.startswith("R")})

    def test_instances_use_each_network_kinds_seeds(self):
        names = runner.instances()
        self.assertIn(f"hybrid_s{stage_7_7a.NETWORK_SEEDS[0]}", names)
        self.assertIn(f"library_s{training.NETWORK_SEEDS_7_7C[0]}", names)
        self.assertNotIn(f"library_s{stage_7_7a.NETWORK_SEEDS[0]}", names)
        self.assertEqual(len(names), 2 * 3 + 8 * 3 + 1)


class SeedTests(unittest.TestCase):
    def test_new_seeds_were_never_used_before(self):
        seeds = [runner.TEST_SEED_7_7C, runner.BOOTSTRAP_SEED_7_7C, runner.TEST_SHAPES_SEED_7_7C,
                 *runner.SMOKE_SEEDS_7_7C.values(), training.LIBRARY_SEED_7_7C, training.VALIDATION_SHAPES_SEED_7_7C,
                 *training.NETWORK_SEEDS_7_7C, training.SMOKE_TRAINING_SEED_7_7C]
        self.assertEqual(len(seeds), len(set(seeds)))
        earlier = (set(TEST_SEEDS.values()) | set(SPLIT_SEEDS.values()) | {TRAIN_SEED, VALIDATION_SEED, FROZEN_SHAPE_SEED}
                   | {TEST_SEED_V2, BOOTSTRAP_SEED_V2, *SMOKE_SEEDS_V2.values()}
                   | {*TEST_SEEDS_RETEST.values(), *BOOTSTRAP_SEEDS_RETEST.values(), SAMPLING_SEED_RETEST,
                      *SMOKE_SEEDS_RETEST.values()}
                   | {stage_7_7a.TEST_SEED_7_7A, stage_7_7a.BOOTSTRAP_SEED_7_7A, *stage_7_7a.SMOKE_SEEDS_7_7A.values()}
                   | set(stage_7_7a.NETWORK_SEEDS)
                   | {stage_7_7b.TEST_SEED_7_7B, stage_7_7b.BOOTSTRAP_SEED_7_7B, *stage_7_7b.SMOKE_SEEDS_7_7B.values()})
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
