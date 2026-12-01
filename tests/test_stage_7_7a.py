"""Stage 7.7A tests: pixel categories, object memory, motion estimation, statistics and fresh seeds.

Scenes come from explicit draws or the dedicated unit-test seed SMOKE_SEEDS_7_7A["unit_tests"]. No test
renders this study's test seed or any earlier stage's test seed.
"""
import re
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import stage_7_7a as runner
from src.underwater_benchmark import (
    FROZEN_SHAPE_SEED, TEST_OCCLUSION_FRACTIONS, TEST_SEEDS, TRAIN_SEED, VALIDATION_SEED, build_episode, draw_scene,
    frozen_polygon_family,
)
from src.underwater_benchmark_v2 import BOOTSTRAP_SEED_V2, SMOKE_SEEDS_V2, TEST_SEED_V2
from src.underwater_environment import CONDITIONS, SPLIT_SEEDS, shape_mask
from src.underwater_environment_v2 import render_sensor_v2
from src.underwater_memory import (
    ObjectMemory, _score_maps, category_sums, estimate_offsets, memory_predictions, offset_score, pixel_categories,
)
from src.underwater_retest_v2 import BOOTSTRAP_SEEDS_RETEST, SAMPLING_SEED_RETEST, SMOKE_SEEDS_RETEST, TEST_SEEDS_RETEST

ROOT = Path(__file__).resolve().parents[1]
UNIT_SEED = runner.SMOKE_SEEDS_7_7A["unit_tests"]
# Not scanned for earlier use of the new seeds: this study's own files and the living Stage-7 documents.
OWN_FILES = ("research/stage_7_7a/", "results/stage_7_7a/", "src/underwater_memory.py", "experiments/stage_7_7a",
             "tests/test_stage_7_7a.py", "research/stage_7/protected_sha256_before_stage_7_7a.json", "research/stage_7_7/",
             "research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/STAGE_7_REPORT.md",
             "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json",
             "research/stage_7/final_verification.log")
TEMPLATES = {"square": shape_mask("square", 15), "triangle": shape_mask("triangle", 15),
             **{name: mask for name, mask in sorted(frozen_polygon_family().items())[:2]}}


def unit_latents(count=24):
    for index in range(count):
        draw = draw_scene(UNIT_SEED, index, occlusion_fraction=TEST_OCCLUSION_FRACTIONS[index % 3])
        for name, template in TEMPLATES.items():
            yield build_episode(draw, template, name, "unit", index), template.shape[0]


def positions_of(latent):
    return np.array([[state.row, state.col] for state in latent.states])


class CategoryTests(unittest.TestCase):
    def test_categories_match_a_brute_force_per_object_point(self):
        for latent, size in unit_latents(12):
            positions = positions_of(latent)
            categories = pixel_categories(positions, size, latent.masks, dilation=2)
            ii, jj = np.mgrid[-2:size + 2, -2:size + 2].reshape(2, -1)
            for t in range(12):
                rows, cols = positions[t, 0] + ii, positions[t, 1] + jj
                inside = (rows >= 0) & (rows < 64) & (cols >= 0) & (cols < 64)
                seen = []
                for s in range(12):
                    r, c = positions[s, 0] + ii, positions[s, 1] + jj
                    ok = (r >= 0) & (r < 64) & (c >= 0) & (c < 64)
                    seen.append(ok & latent.masks[s][np.clip(r, 0, 63), np.clip(c, 0, 63)])
                seen = np.array(seen)
                expected = np.where(seen[t], 1, np.where(seen[:t].any(0), 2, np.where(seen[t + 1:].any(0), 3, 4)))
                np.testing.assert_array_equal(categories[t, rows[inside], cols[inside]], expected[inside])
                outside = np.ones((64, 64), dtype=bool)
                outside[rows[inside], cols[inside]] = False
                self.assertTrue((categories[t][outside] == 0).all())

    def test_category_sums_arithmetic(self):
        truth = np.zeros((1, 2, 2), dtype=bool)
        truth[0, 0, 0] = True
        categories = np.array([[[2, 2], [3, 0]]], dtype=np.int8)
        masks = np.array([[[False, False], [False, True]]])
        prob = np.array([[[.75, .5], [.25, .9]]])
        sums = category_sums(prob, truth, categories, masks)
        np.testing.assert_allclose(sums[1], [1, 1, .0625, .25, 1])     # memory: object .75, background .5
        np.testing.assert_allclose(sums[2], [0, 1, 0, .0625, 0])       # predictive: background .25
        np.testing.assert_allclose(sums[4], [1, 2, .0625, .3125, 1])   # strip = every hidden pixel


class MemoryTests(unittest.TestCase):
    def test_perfect_memory_recovers_every_previously_seen_point_and_nothing_else(self):
        for latent, size in unit_latents(10):
            positions = positions_of(latent)
            visible_truth = np.where(latent.masks, latent.occupancy, False).astype(float)
            prediction, remembered = memory_predictions(visible_truth, latent.masks, positions, np.ones(12, bool), .5, .01)
            categories = pixel_categories(positions, size, latent.masks, dilation=2)
            memory = categories == 2
            np.testing.assert_array_equal(prediction[memory] >= .5, latent.occupancy[memory])
            self.assertTrue(remembered[memory].all())
            self.assertFalse(remembered[(categories == 3) | (categories == 4)].any())   # never answers unseen points

    def test_memory_is_causal(self):
        latent, _ = next(unit_latents(1))
        p = np.where(latent.masks, latent.occupancy, False).astype(float)
        positions = positions_of(latent)
        before, _ = memory_predictions(p, latent.masks, positions, np.ones(12, bool), .5, .1)
        changed = p.copy()
        changed[8:] = 1 - changed[8:]
        after, _ = memory_predictions(changed, latent.masks, positions, np.ones(12, bool), .5, .1)
        np.testing.assert_array_equal(before[:8], after[:8])
        offsets_before, _ = estimate_offsets(p, latent.masks)
        offsets_after, _ = estimate_offsets(changed, latent.masks)
        np.testing.assert_array_equal(offsets_before[:8], offsets_after[:8])

    def test_motion_estimate_recovers_true_motion_from_clean_perception(self):
        exact, total = 0, 0
        for latent, _ in unit_latents(16):
            p = np.where(latent.masks, latent.occupancy, False).astype(float)
            offsets, anchored = estimate_offsets(p, latent.masks)
            first = np.nonzero(anchored)[0]
            if not len(first):
                continue
            truth = positions_of(latent)[first] - positions_of(latent)[first[0]]
            exact += (offsets[first] == truth).all(1).sum()
            total += len(first)
        self.assertGreater(exact / total, .95)

    def test_score_has_no_background_background_term_even_with_noisy_background(self):
        """Tiny background probabilities (as in turbid water) must not make the score depend on the offset."""
        rng = np.random.default_rng(UNIT_SEED)
        memory = ObjectMemory()
        valid = np.ones((64, 64), dtype=bool)
        valid[:, 20:30] = False
        for offset in ((0, 0), (1, 2), (2, 4)):
            memory.update(rng.uniform(0, 3e-4, (64, 64)), valid, offset)   # background observations only
        signed, q = _score_maps(memory)
        frame = rng.uniform(0, 3e-4, (64, 64))
        scores = {offset_score(signed, q, frame, valid, offset) for offset in ((0, 0), (3, -2), (-4, 4), (2, 4))}
        self.assertEqual(scores, {0.})
        offsets, anchored = estimate_offsets(np.stack([frame] * 12), np.stack([valid] * 12))
        self.assertFalse(anchored.any())   # sub-threshold noise never anchors the object frame

    def test_float32_perception_keeps_every_location_seen_once(self):
        """Observation counts are exact, so float32 probabilities cannot drop a location from memory."""
        for latent, size in unit_latents(6):
            positions = positions_of(latent)
            rng = np.random.default_rng(UNIT_SEED)
            p = np.where(latent.masks, np.where(latent.occupancy, .9, rng.uniform(0, .49, latent.masks.shape)), 0.)
            p = p.astype(np.float32)
            _, remembered = memory_predictions(p, latent.masks, positions, np.ones(12, bool), .5, .1)
            categories = pixel_categories(positions, size, latent.masks, dilation=2)
            region = categories > 0
            np.testing.assert_array_equal(remembered[region], categories[region] == 2)

    def test_perception_ignores_invalid_pixels(self):
        """The memory's perception is zero on invalid (strip) pixels, so hidden pixels never add evidence."""
        weights = np.array([57.75, -10.47])
        for latent, size in unit_latents(6):
            packet = render_sensor_v2(latent, CONDITIONS["high"])
            p = runner.intensity_probability(packet.frames[None], packet.masks[None], weights)[0]
            self.assertTrue((p[~packet.masks] == 0).all())


class StatisticsTests(unittest.TestCase):
    def test_ratio_of_sums_and_estimability(self):
        numerator, denominator = np.array([1., 2., 3.]), np.array([2., 4., 6.])
        result = runner.ratio_estimate(numerator, denominator, 200, 1)
        self.assertAlmostEqual(result["estimate"], .5)
        self.assertTrue(result["estimable"])
        self.assertAlmostEqual(result["low"], .5)
        unstable = runner.ratio_estimate(np.array([1., -1., 1.]), np.array([1., -1.5, .4]), 200, 1)
        self.assertFalse(unstable["estimable"])
        self.assertIsNone(unstable["low"])

    def test_verdict_rules(self):
        def entries(p1, p2):
            out = [{"id": e["id"], "low": -1., "high": 1.} for e in runner.CONTRASTS]
            next(e for e in out if e["id"] == "P1_memory_vs_network").update(low=p1[0], high=p1[1])
            next(e for e in out if e["id"] == "P2_alignment_cost").update(low=p2[0], high=p2[1])
            return out
        ratios = {"removed_hidden_hybrid": {"estimable": True, "low": .55, "high": .7}}
        result = runner.verdicts(entries((-.2, -.1), (.01, .02)), ratios)
        self.assertEqual(result, {"R1_memory_beats_network_on_seen_parts": "supported", "R2_alignment_costs_accuracy": "supported",
                                  "R3_how_much_memory_solves": "most"})
        ratios = {"removed_hidden_hybrid": {"estimable": True, "low": .2, "high": .45}}
        self.assertEqual(runner.verdicts(entries((-.1, .1), (-.1, .1)), ratios)["R3_how_much_memory_solves"], "less_than_half")
        ratios = {"removed_hidden_hybrid": {"estimable": False, "low": None, "high": None}}
        self.assertEqual(runner.verdicts(entries((.1, .2), (-.1, .1)), ratios),
                         {"R1_memory_beats_network_on_seen_parts": "contradicted", "R2_alignment_costs_accuracy": "null",
                          "R3_how_much_memory_solves": "not_estimable"})


class SeedTests(unittest.TestCase):
    def test_new_seeds_were_never_used_before(self):
        seeds = [runner.TEST_SEED_7_7A, runner.BOOTSTRAP_SEED_7_7A, *runner.SMOKE_SEEDS_7_7A.values()]
        self.assertEqual(len(seeds), len(set(seeds)))
        earlier = (set(TEST_SEEDS.values()) | set(SPLIT_SEEDS.values()) | {TRAIN_SEED, VALIDATION_SEED, FROZEN_SHAPE_SEED}
                   | {TEST_SEED_V2, BOOTSTRAP_SEED_V2, *SMOKE_SEEDS_V2.values()}
                   | {*TEST_SEEDS_RETEST.values(), *BOOTSTRAP_SEEDS_RETEST.values(), SAMPLING_SEED_RETEST,
                      *SMOKE_SEEDS_RETEST.values()})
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
