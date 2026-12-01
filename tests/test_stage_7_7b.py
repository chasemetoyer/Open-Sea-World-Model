"""Stage 7.7B tests: exact harmonic interpolation, closure and proximity features, the completion pipeline,
evaluation regions, statistics and fresh seeds.

Scenes come from explicit arrays or the dedicated unit-test seed SMOKE_SEEDS_7_7B["unit_tests"]. No test renders
this study's test seed or any earlier stage's test seed.
"""
import re
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import stage_7_7a
from experiments import stage_7_7b as runner
from src.underwater_benchmark import (
    FROZEN_SHAPE_SEED, TEST_OCCLUSION_FRACTIONS, TEST_SEEDS, TRAIN_SEED, VALIDATION_SEED, build_episode, draw_scene,
    frozen_polygon_family,
)
from src.underwater_benchmark_v2 import BOOTSTRAP_SEED_V2, SMOKE_SEEDS_V2, TEST_SEED_V2
from src.underwater_completion import (
    HULL_CLIP, NEAR_CLIP, chebyshev_distance, completion_features, component_sizes, convex_hull, fit_isotonic, harmonic_fill,
    hull_signed_distance, isotonic_probability, object_cells, prior_input, prior_probability, region_masks, region_sums,
    unknown_components_touch_known,
)
from src.underwater_environment import CONDITIONS, SPLIT_SEEDS, shape_mask
from src.underwater_memory import memory_predictions, pixel_categories
from src.underwater_retest_v2 import BOOTSTRAP_SEEDS_RETEST, SAMPLING_SEED_RETEST, SMOKE_SEEDS_RETEST, TEST_SEEDS_RETEST

ROOT = Path(__file__).resolve().parents[1]
UNIT_SEED = runner.SMOKE_SEEDS_7_7B["unit_tests"]
# Not scanned for earlier use of the new seeds: this study's own files and the living Stage-7 documents.
OWN_FILES = ("research/stage_7_7b/", "results/stage_7_7b/", "src/underwater_completion.py", "experiments/stage_7_7b",
             "tests/test_stage_7_7b.py", "research/stage_7/protected_sha256_before_stage_7_7b.json", "research/stage_7_7/",
             "research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/STAGE_7_REPORT.md",
             "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json",
             "research/stage_7/final_verification.log")
TEMPLATES = {"square": shape_mask("square", 15), "triangle": shape_mask("triangle", 15),
             "crescent": shape_mask("crescent", 15), "chevron": shape_mask("chevron", 15)}


def unit_latents(count=12):
    for index in range(count):
        draw = draw_scene(UNIT_SEED, index, occlusion_fraction=TEST_OCCLUSION_FRACTIONS[index % 3])
        for name, template in TEMPLATES.items():
            yield build_episode(draw, template, name, "unit", index), template.shape[0]


def positions_of(latent):
    return np.array([[state.row, state.col] for state in latent.states])


def dense_harmonic(values, known):
    """Reference: the same linear system assembled densely and solved with np.linalg.solve."""
    height, width = values.shape
    unknown = np.argwhere(~known)
    index = -np.ones((height, width), dtype=int)
    for n, (r, c) in enumerate(unknown):
        index[r, c] = n
    matrix, rhs = np.zeros((len(unknown), len(unknown))), np.zeros(len(unknown))
    for n, (r, c) in enumerate(unknown):
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < height and 0 <= cc < width:
                matrix[n, n] += 1
                if known[rr, cc]:
                    rhs[n] += values[rr, cc]
                else:
                    matrix[n, index[rr, cc]] -= 1
    out = np.where(known, values, 0.)
    out[~known] = np.linalg.solve(matrix, rhs)
    return out


class HarmonicTests(unittest.TestCase):
    def test_matches_a_dense_solve_including_wrapping_strips(self):
        rng = np.random.default_rng(UNIT_SEED)
        for _ in range(40):
            height, width = rng.integers(4, 13, 2)
            values = rng.random((height, width))
            known = np.ones((height, width), dtype=bool)
            known[:, (rng.integers(width) + np.arange(rng.integers(1, width - 1))) % width] = False   # may wrap
            known[rng.random((height, width)) < .2] = True                                           # remembered cells
            got = harmonic_fill(values[None], known[None])[0]
            np.testing.assert_allclose(got, dense_harmonic(values, known), atol=1e-12)

    def test_linear_ramp_across_a_band_and_maximum_principle(self):
        values = np.zeros((1, 20, 30))
        values[0, :, 20:] = 1.
        known = np.ones((1, 20, 30), dtype=bool)
        known[0, :, 10:20] = False                    # band between a 0 column (9) and a 1 column (20)
        h = harmonic_fill(values, known)[0]
        np.testing.assert_allclose(h[:, 10:20], np.tile(np.arange(1, 11) / 11, (20, 1)), atol=1e-12)
        rng = np.random.default_rng(UNIT_SEED)
        values = rng.random((3, 64, 64))
        known = np.ones((3, 64, 64), dtype=bool)
        for b in range(3):
            known[b][:, (55 + 3 * b + np.arange(26)) % 64] = False
        h = harmonic_fill(values, known)
        np.testing.assert_array_equal(h[known], values[known])
        self.assertTrue((h[~known] >= values[known].min() - 1e-12).all() and (h[~known] <= values[known].max() + 1e-12).all())

    def test_undetermined_problem_is_refused(self):
        known = np.zeros((1, 8, 8), dtype=bool)
        self.assertFalse(unknown_components_touch_known(known))
        with self.assertRaises(ValueError):
            harmonic_fill(np.zeros((1, 8, 8)), known)
        known[0, 0, 0] = True
        self.assertTrue(unknown_components_touch_known(known))


class ShapeFeatureTests(unittest.TestCase):
    def test_convex_hull_and_signed_distance(self):
        square = np.argwhere(np.ones((5, 5), dtype=bool)) + 10
        vertices = convex_hull(square)
        self.assertEqual(sorted(map(tuple, vertices.tolist())), [(10., 10.), (10., 14.), (14., 10.), (14., 14.)])
        d = hull_signed_distance(vertices, [[12, 12], [10, 12], [12, 17], [30, 30]])
        np.testing.assert_allclose(d, [2., 0., -3., -np.hypot(16, 16)])      # no effective cap inside the image
        segment = convex_hull([[3, 0], [3, 4], [3, 2]])
        self.assertEqual(len(segment), 2)
        np.testing.assert_allclose(hull_signed_distance(segment, [[3, 2], [6, 2], [3, 7]], clip=1e9), [0., -3., -3.])
        np.testing.assert_allclose(hull_signed_distance(convex_hull(np.zeros((0, 2))), [[1, 1]]), [-HULL_CLIP])

    def test_outside_distance_is_euclidean_at_corners(self):
        """Beyond a corner the distance is to the vertex, not to the edge lines (review finding)."""
        square = convex_hull(np.argwhere(np.ones((5, 5), dtype=bool)) + 10)
        np.testing.assert_allclose(hull_signed_distance(square, [[17, 17]], clip=1e9), [-np.sqrt(18)])
        thin = convex_hull([[0, 10], [20, 8], [20, 12]])
        np.testing.assert_allclose(hull_signed_distance(thin, [[-5, 10], [-8, 10]], clip=1e9), [-5., -8.])
        rng = np.random.default_rng(UNIT_SEED)
        for _ in range(50):   # |d| equals the distance to a dense sampling of the boundary
            vertices = convex_hull(rng.integers(0, 30, (8, 2)))
            if len(vertices) < 3:
                continue
            q = rng.uniform(-10, 40, (40, 2))
            ends = np.roll(vertices, -1, axis=0)
            ts = np.linspace(0, 1, 4001)
            boundary = (vertices[:, None] + ts[None, :, None] * (ends - vertices)[:, None]).reshape(-1, 2)
            dense = np.hypot(q[:, None, 0] - boundary[None, :, 0], q[:, None, 1] - boundary[None, :, 1]).min(1)
            np.testing.assert_allclose(np.abs(hull_signed_distance(vertices, q, clip=1e9)), dense, atol=5e-3)

    def test_hull_fills_a_square_seen_on_both_sides_of_a_strip(self):
        cells = np.zeros((40, 40), dtype=bool)
        cells[10:25, 5:20] = True
        hidden = np.zeros((40, 40), dtype=bool)
        hidden[:, 9:15] = True
        seen = cells & ~hidden
        d = hull_signed_distance(convex_hull(np.argwhere(seen)), np.argwhere(hidden))
        inside = (d >= 0).reshape(-1)
        np.testing.assert_array_equal(inside, cells[hidden])

    def test_components_object_cells_and_chebyshev_distance(self):
        cells = np.zeros((12, 12), dtype=bool)
        cells[1:3, 1:3] = True          # 4 cells: kept
        cells[8, 8] = cells[9, 9] = True  # diagonal pair: one 8-connected component of 2 cells: dropped
        sizes = component_sizes(cells)
        self.assertEqual(sizes[1, 1], 4)
        self.assertEqual(sizes[8, 8], 2)
        kept = object_cells(cells.astype(float), np.ones_like(cells))
        np.testing.assert_array_equal(kept, cells & (sizes >= 4))
        distance = chebyshev_distance(kept)
        self.assertEqual(distance[0, 0], 1.)
        self.assertEqual(distance[2, 6], 4.)
        self.assertEqual(distance[11, 11], 9.)                         # no effective cap inside the image
        self.assertTrue((chebyshev_distance(np.zeros((5, 5), dtype=bool)) == NEAR_CLIP).all())
        far = np.zeros((64, 64), dtype=bool)
        far[0, 0] = True
        self.assertEqual(chebyshev_distance(far)[63, 63], 63.)

    def test_prior_inputs_are_oriented_towards_object(self):
        np.testing.assert_array_equal(prior_input("near", np.array([1., 8.])), [-1., -8.])
        np.testing.assert_array_equal(prior_input("smooth", np.array([.2, .9])), [.2, .9])
        np.testing.assert_array_equal(prior_input("convex", np.array([-3., 2.])), [-3., 2.])


class CalibrationTests(unittest.TestCase):
    def test_isotonic_fit_pools_violators_and_keeps_monotone_rates(self):
        x = np.repeat([0., 1., 2., 3.], 10)
        y = np.concatenate([np.r_[np.ones(1), np.zeros(9)], np.r_[np.ones(5), np.zeros(5)],
                            np.r_[np.ones(3), np.zeros(7)], np.r_[np.ones(9), np.zeros(1)]])   # rates .1 .5 .3 .9
        fit = fit_isotonic(x, y)
        np.testing.assert_allclose(fit["edges"], [0., 1., 2., 3.])
        np.testing.assert_allclose(fit["values"], [.1, .4, .4, .9])                          # .5 and .3 pooled
        np.testing.assert_allclose(isotonic_probability([-5., 0., 1.5, 2., 7.], fit), [.1, .1, .4, .4, .9])

    def test_isotonic_fit_is_monotone_and_never_worse_than_the_base_rate(self):
        rng = np.random.default_rng(UNIT_SEED)
        x = rng.normal(size=20000)
        y = (rng.random(20000) < 1 / (1 + np.exp(-3 * x))).astype(float)
        fit = fit_isotonic(x, y, max_bins=64)
        self.assertTrue((np.diff(fit["values"]) >= 0).all())
        fitted = isotonic_probability(x, fit)
        self.assertLess(((fitted - y) ** 2).mean(), y.mean() * (1 - y.mean()))
        self.assertAlmostEqual(fitted.mean(), y.mean(), places=12)       # isotonic fits preserve the mean

    def test_prior_probability_uses_the_oriented_feature(self):
        fit = fit_isotonic(np.array([-3., -2., -1.]), np.array([0., .5, 1.]))
        np.testing.assert_allclose(prior_probability("near", np.array([1., 3., 10.]), fit), [1., 0., 0.])


class CompletionTests(unittest.TestCase):
    def test_priors_answer_exactly_the_hidden_pixels_memory_cannot(self):
        for latent, _ in unit_latents(6):
            positions = positions_of(latent)
            p = np.where(latent.masks, latent.occupancy, False).astype(float)
            always = np.ones(12, dtype=bool)
            _, remembered = memory_predictions(p, latent.masks, positions, always, .5, .03, 1.)
            features = completion_features(p, latent.masks, positions, always, .03)
            expected = ~latent.masks & ~remembered & features["evidence"][:, None, None]
            np.testing.assert_array_equal(features["unknown"], expected)
            seen = np.cumsum((latent.masks & latent.occupancy).reshape(12, -1).any(1)) > 0
            np.testing.assert_array_equal(features["evidence"], seen)   # perfect evidence: from the first visible object pixel

    def test_unknown_object_pixels_are_categories_3_and_4_under_true_motion(self):
        for latent, size in unit_latents(6):
            positions = positions_of(latent)
            p = np.where(latent.masks, latent.occupancy, False).astype(float)
            features = completion_features(p, latent.masks, positions, np.ones(12, dtype=bool), .03)
            categories = pixel_categories(positions, size, latent.masks, dilation=2)
            in_box = categories > 0
            unknown = features["unknown"] & in_box
            self.assertTrue(np.isin(categories[unknown], (3, 4)).all())
            answered = (categories >= 3) & features["evidence"][:, None, None]
            np.testing.assert_array_equal(unknown, answered)

    def test_features_are_causal(self):
        latent, _ = next(unit_latents(1))
        positions = positions_of(latent)
        p = np.where(latent.masks, latent.occupancy, False).astype(float)
        before = completion_features(p, latent.masks, positions, np.ones(12, dtype=bool), .1)
        changed = p.copy()
        changed[8:] = 1 - changed[8:]
        after = completion_features(changed, latent.masks, positions, np.ones(12, dtype=bool), .1)
        for name in ("unknown", "near", "smooth", "convex"):
            np.testing.assert_array_equal(before[name][:8], after[name][:8])

    def test_perfect_closure_is_exact_for_squares_seen_on_both_sides(self):
        """With perfect evidence, unknown pixels inside the hull of a square are exactly the square's hidden pixels."""
        checked = 0
        for latent, _ in unit_latents(12):
            if latent.states[0].shape != "square":
                continue
            positions = positions_of(latent)
            p = np.where(latent.masks, latent.occupancy, False).astype(float)
            features = completion_features(p, latent.masks, positions, np.ones(12, dtype=bool), .03)
            for t in range(12):
                unknown = features["unknown"][t]
                seen_cols = np.nonzero((latent.masks[t] & latent.occupancy[t]).any(0))[0]
                object_cols = np.nonzero(latent.occupancy[t].any(0))[0]
                if not unknown.any() or not len(seen_cols) or seen_cols.min() != object_cols.min() \
                        or seen_cols.max() != object_cols.max():
                    continue   # only frames where both side edges of the square are seen
                inside = features["convex"][t][unknown] >= 0
                np.testing.assert_array_equal(inside, latent.occupancy[t][unknown])
                checked += 1
        self.assertGreater(checked, 0)


class RegionTests(unittest.TestCase):
    def test_region_sums_arithmetic(self):
        truth = np.zeros((1, 2, 3), dtype=bool)
        truth[0, 0, 0] = True
        categories = np.array([[[2, 3, 0], [4, 0, 1]]], dtype=np.int8)
        masks = np.array([[[False, False, False], [False, True, True]]])
        prob = np.array([[[.75, .5, .6], [.25, .9, .1]]])
        sums = region_sums(prob, truth, region_masks(categories, masks))
        np.testing.assert_allclose(sums[0], [1, 0, .0625, 0, 1, 0])       # memory: object .75
        np.testing.assert_allclose(sums[1], [0, 1, 0, .25, 0, 1])         # predictive: background .5 (counts as >= .5)
        np.testing.assert_allclose(sums[2], [0, 1, 0, .0625, 0, 0])       # never seen: background .25
        np.testing.assert_allclose(sums[3], [0, 1, 0, .36, 0, 1])         # far: hidden, outside the box (.6)
        derived = runner.region_table(sums[None])[0]
        np.testing.assert_allclose(derived[runner.REGION_LIST.index("strip")], sums.sum(0))
        np.testing.assert_allclose(derived[runner.REGION_LIST.index("completion")], sums[1] + sums[2])

    def test_far_region_holds_no_object_pixels(self):
        for latent, size in unit_latents(4):
            categories = pixel_categories(positions_of(latent), size, latent.masks, dilation=2)
            far = region_masks(categories, latent.masks)[3]
            self.assertFalse((far & latent.occupancy).any())

    def test_metrics_from_statistics(self):
        sums = np.array([[2., 6., .5, .6, 1., 3.]])
        brier, balanced, recall, fpr, obj, bg = runner.sequence_metrics(sums)[0]
        self.assertAlmostEqual(brier, 1.1 / 8)
        self.assertAlmostEqual(balanced, .5 * (.25 + .1))
        self.assertAlmostEqual(recall, .5)
        self.assertAlmostEqual(fpr, .5)
        self.assertAlmostEqual(obj, .25)
        self.assertAlmostEqual(bg, .1)


class StatisticsTests(unittest.TestCase):
    def test_undefined_contrast_gives_an_undefined_verdict(self):
        self.assertEqual(runner.three_way({"mean": None, "low": None, "high": None}), "undefined")
        self.assertEqual(runner.three_way({"mean": .0, "low": -.1, "high": .1}), "null")
        self.assertEqual(set(runner.verdicts([{"id": e["id"], "mean": .1, "low": -1., "high": 1.} for e in runner.CONTRASTS],
                                             {"removed_strip_smooth": {"estimable": False},
                                              "removed_strip_convex": {"estimable": False}})),
                         {key for key in runner.DECISION_RULES if key.startswith("R")})

    def test_verdict_rules(self):
        def entries(values):
            out = [{"id": e["id"], "mean": 0., "low": -1., "high": 1.} for e in runner.CONTRASTS]
            for cid, (low, high) in values.items():
                next(e for e in out if e["id"] == cid).update(low=low, high=high)
            return out
        ratios = {"removed_strip_smooth": {"estimable": True, "low": .55, "high": .7},
                  "removed_strip_convex": {"estimable": True, "low": .2, "high": .45}}
        result = runner.verdicts(entries({"P1_smooth_vs_network": (-.02, -.01), "P2_convex_vs_network": (.01, .02),
                                          "P3_smooth_vs_near": (-.01, .01), "P4_completion": (-.03, -.01)}), ratios)
        self.assertEqual(result, {"R1_smooth_beats_network": "supported", "R2_convex_beats_network": "contradicted",
                                  "R3_smoothness_beyond_proximity": "null",
                                  "R3m_smoothness_beyond_proximity_completion": "null",
                                  "R4_closure_beyond_proximity": "null",
                                  "R4m_closure_beyond_proximity_completion": "supported",
                                  "R5_how_much_memory_and_smooth_solve": "most",
                                  "R5_how_much_memory_and_convex_solve": "less_than_half"})
        ratios["removed_strip_smooth"] = {"estimable": False, "low": None, "high": None}
        ratios["removed_strip_convex"] = {"estimable": True, "low": .4, "high": .6}
        result = runner.verdicts(entries({}), ratios)
        self.assertEqual(result["R5_how_much_memory_and_smooth_solve"], "not_estimable")
        self.assertEqual(result["R5_how_much_memory_and_convex_solve"], "unresolved")

    def test_ratio_terms_use_network_minus_oracle_and_network_minus_predictor(self):
        sse = np.zeros((2, len(runner.LABELS), len(runner.REGION_LIST)))
        strip = runner.REGION_LIST.index("strip")
        sse[:, runner.LABELS.index("v2_temporal"), strip] = [10., 20.]
        sse[:, runner.LABELS.index("family_oracle"), strip] = [2., 4.]
        sse[:, runner.LABELS.index("smooth"), strip] = [6., 12.]
        numerator, denominator = runner.ratio_terms(sse, runner.RATIOS["removed_strip_smooth"])
        np.testing.assert_allclose(numerator, [4., 8.])
        np.testing.assert_allclose(denominator, [8., 16.])
        self.assertAlmostEqual(runner.ratio_estimate(numerator, denominator, 100, 1)["estimate"], .5)
        sse[:, runner.LABELS.index("hybrid"), strip] = [8., 14.]
        added, _ = runner.ratio_terms(sse, runner.RATIOS["added_strip_smooth"])
        np.testing.assert_allclose(added, [2., 2.])                                 # hybrid minus smooth

    def test_every_contrast_and_ratio_names_known_labels_regions_and_families(self):
        for spec in runner.CONTRASTS:
            self.assertIn(spec["first"], runner.LABELS)
            self.assertIn(spec["second"], runner.LABELS)
            self.assertIn(spec["region"], runner.REGION_LIST)
            self.assertIn(spec["family"], runner.TABLE_FAMILIES)
        self.assertEqual(len({spec["id"] for spec in runner.CONTRASTS}), len(runner.CONTRASTS))
        for spec in runner.RATIOS.values():
            self.assertIn(spec["families"], runner.GROUPS)
            for term in (spec["numerator"], spec["denominator"]):
                self.assertIn(term[0], ("excess", "gain", "added"))
                self.assertIn(term[1], runner.REGION_LIST)
                if term[0] != "excess":
                    self.assertIn(term[2], runner.LABELS)

    def test_memory_settings_are_the_7_7a_ones(self):
        self.assertEqual(runner.NETWORK_SEEDS, stage_7_7a.NETWORK_SEEDS)
        self.assertEqual(runner.MIN_COUNT, 1.)   # completion_features treats every observed cell as known


class SeedTests(unittest.TestCase):
    def test_new_seeds_were_never_used_before(self):
        seeds = [runner.TEST_SEED_7_7B, runner.BOOTSTRAP_SEED_7_7B, *runner.SMOKE_SEEDS_7_7B.values()]
        self.assertEqual(len(seeds), len(set(seeds)))
        earlier = (set(TEST_SEEDS.values()) | set(SPLIT_SEEDS.values()) | {TRAIN_SEED, VALIDATION_SEED, FROZEN_SHAPE_SEED}
                   | {TEST_SEED_V2, BOOTSTRAP_SEED_V2, *SMOKE_SEEDS_V2.values()}
                   | {*TEST_SEEDS_RETEST.values(), *BOOTSTRAP_SEEDS_RETEST.values(), SAMPLING_SEED_RETEST,
                      *SMOKE_SEEDS_RETEST.values()}
                   | {stage_7_7a.TEST_SEED_7_7A, stage_7_7a.BOOTSTRAP_SEED_7_7A, *stage_7_7a.SMOKE_SEEDS_7_7A.values()}
                   | set(stage_7_7a.NETWORK_SEEDS))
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
