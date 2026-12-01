"""Stage 7.7D tests: prequential verification, trust weights, the reuse of Stage 7.7C's sources, statistics and seeds.

Data come from explicit arrays or the dedicated unit-test seed SMOKE_SEEDS_7_7D["unit_tests"]; the source-consistency test
renders one smoke scene of the dedicated smoke seed. No test renders this study's test seed or an earlier test seed.
"""
import re
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import stage_7_7a, stage_7_7b, stage_7_7c
from experiments import stage_7_7c_train as training
from experiments import stage_7_7d as runner
from experiments.stage_7_2 import pick_device
from src.underwater_benchmark import (
    FROZEN_SHAPE_SEED, TEST_SEEDS, TRAIN_SEED, VALIDATION_SEED, frozen_polygon_family,
)
from src.underwater_benchmark_v2 import BOOTSTRAP_SEED_V2, SMOKE_SEEDS_V2, TEST_SEED_V2
from src.underwater_environment import SPLIT_SEEDS
from src.underwater_memory import estimate_offsets
from src.underwater_retest_v2 import BOOTSTRAP_SEEDS_RETEST, SAMPLING_SEED_RETEST, SMOKE_SEEDS_RETEST, TEST_SEEDS_RETEST
from src.underwater_verification import combine, leader_weights, trust_weights, verification_losses
from experiments.stage_7_4_7_6_v2 import ReferenceCache

ROOT = Path(__file__).resolve().parents[1]
UNIT_SEED = runner.SMOKE_SEEDS_7_7D["unit_tests"]
OWN_FILES = ("research/stage_7_7d/", "results/stage_7_7d/", "src/underwater_verification.py", "experiments/stage_7_7d",
             "tests/test_stage_7_7d.py", "research/stage_7/protected_sha256_before_stage_7_7d.json", "research/stage_7_7/",
             "research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/STAGE_7_REPORT.md",
             "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json",
             "research/stage_7/final_verification.log")


def revealing_sequence():
    """A static 6x6 object hidden by a strip that moves right by one column per frame, so the object is revealed."""
    steps = 8
    truth = np.zeros((steps, 64, 64), dtype=bool)
    truth[:, 20:26, 30:36] = True
    masks = np.ones((steps, 64, 64), dtype=bool)
    for t in range(steps):
        masks[t][:, 30 + t:44] = False        # the strip's left edge moves right: columns 30.. are revealed over time
    p = np.where(masks, truth, False).astype(float)
    return truth, masks, p


class VerificationTests(unittest.TestCase):
    def test_the_right_source_accumulates_less_loss_and_counts_are_causal(self):
        truth, masks, p = revealing_sequence()
        offsets, anchored = np.zeros((8, 2), dtype=int), np.ones(8, dtype=bool)
        right = truth.astype(float)                                   # knows the hidden part
        wrong = np.where(masks, truth, 0.).astype(float)              # predicts no object where it cannot see
        losses, counts = verification_losses(p, masks, offsets, anchored, np.stack([right, wrong]))
        self.assertEqual(losses[0].tolist(), [0., 0.])                # nothing verified at the first frame
        self.assertEqual(losses[-1, 0], 0.)
        self.assertGreater(losses[-1, 1], 0.)
        self.assertTrue((np.diff(losses, axis=0) >= 0).all())         # cumulative
        self.assertEqual(counts[-1, 1], 36)                           # all 36 object cells were hidden at t=0, revealed later
        changed = np.stack([right, wrong]).copy()
        changed[:, 5:] = .5                                           # later predictions cannot change earlier losses
        later, _ = verification_losses(p, masks, offsets, anchored, changed)
        np.testing.assert_array_equal(later[:6], losses[:6])

    def test_weights(self):
        losses = np.array([[0., 0., 0.], [1., 3., 1.]])
        uniform = trust_weights(losses, 1e-9)
        np.testing.assert_allclose(uniform.sum(1), 1.)
        np.testing.assert_allclose(uniform[0], 1 / 3)
        sharp = trust_weights(losses, 50.)
        np.testing.assert_allclose(sharp[1], [.5, 0., .5], atol=1e-12)
        np.testing.assert_allclose(leader_weights(losses), [[1 / 3] * 3, [.5, 0., .5]])
        sources = np.arange(3 * 2 * 1 * 1, dtype=float).reshape(3, 2, 1, 1)
        np.testing.assert_allclose(combine(sources, leader_weights(losses))[:, 0, 0], [(0 + 2 + 4) / 3, (1 + 5) / 2])


class ReuseTests(unittest.TestCase):
    def test_validation_sources_equal_the_stage_7_7c_test_sources(self):
        """sequence_sources (used for eta selection) composes exactly what Stage 7.7C's scene_evaluation produces."""
        settings = runner.protocol_settings(smoke=True)
        device = pick_device()
        libs, models = stage_7_7c.libraries(), stage_7_7c.load_networks(device)
        calibration = stage_7_7c.calibrate(settings["source_calibration"]["settings"], libs)
        held_out = stage_7_7c.compositions_shapes(settings)
        keep = {}
        stage_7_7c.scene_evaluation(settings, 0, models, ReferenceCache(), frozen_polygon_family(), held_out, libs, calibration,
                                    device, keep)
        perception = stage_7_7a.intensity_probability(keep["frames"], keep["masks"], calibration["memory"]["intensity_weights"])
        for k in (0, 7, 25, 47):
            offsets, anchored = estimate_offsets(perception[k], keep["masks"][k])
            familiar = [keep["predictions"][f"v2_temporal_s{seed}"][k] for seed in stage_7_7a.NETWORK_SEEDS]
            broad = [keep["predictions"][f"v2_broad_s{seed}"][k] for seed in training.NETWORK_SEEDS_7_7C]
            sources = runner.sequence_sources(perception[k], keep["masks"][k], offsets, anchored, familiar, broad, calibration, libs)
            for i, (f, b) in enumerate(runner.PAIRS):
                expected = [keep["predictions"][f"hybrid_s{f}"][k], keep["predictions"][f"hybrid_broad_s{b}"][k],
                            keep["predictions"][f"smooth_s{b}"][k], keep["predictions"][f"library_s{b}"][k]]
                np.testing.assert_allclose(sources[i], np.stack(expected), atol=1e-6)


class StatisticsTests(unittest.TestCase):
    def test_best_source_is_chosen_by_summed_strip_squared_error(self):
        names = runner.instances()
        scenes, families = 3, len(runner.FAMILIES)
        sums = np.zeros((scenes, families, 2, 3, len(names), len(runner.STORED_REGIONS), 6))
        sums[..., 2] = 5.                                               # object squared error everywhere
        for f in range(families):
            winner = runner.SOURCE_LABELS[f % 4]
            for g, name in enumerate(names):
                if name.rsplit("_s", 1)[0] == winner:
                    sums[:, f, :, :, g, :, 2] = 1.
        raw = {"sums": sums, "predictors": np.array(names)}
        self.assertEqual(runner.best_sources(raw), [runner.SOURCE_LABELS[f % 4] for f in range(families)])

    def test_ratio_terms_and_verdicts(self):
        sse = np.zeros((2, len(runner.LABELS), len(runner.REGION_LIST)))
        strip = runner.REGION_LIST.index("strip")
        sse[:, runner.LABELS.index("uniform"), strip] = [10., 10.]
        sse[:, runner.LABELS.index("mixture"), strip] = [8., 7.]
        sse[:, runner.LABELS.index("best_source_by_family"), strip] = [6., 6.]
        numerator, denominator = runner.ratio_terms(sse, runner.RATIOS["arbitration_closure"])
        np.testing.assert_allclose(numerator, [2., 3.])
        np.testing.assert_allclose(denominator, [4., 4.])
        entries = [{"id": e["id"], "mean": -.1, "low": -.2, "high": -.01} for e in runner.CONTRASTS]
        ratios = {"arbitration_closure": {"estimable": True, "low": .55, "high": .8, "denominator_interval": [1., 2.]},
                  "removed_strip_mixture": {"estimable": True, "low": .2, "high": .4}}
        self.assertEqual(runner.verdicts(entries, ratios),
                         {"R1_mixture_beats_library": "supported", "R2_verification_beats_averaging": "supported",
                          "R3_mixture_beats_every_source": "supported", "R4_separate_arbitration_study": "not_needed",
                          "R5_how_much": "less_than_half"})
        next(e for e in entries if e["id"] == "P3_mixture_vs_hybrid").update(low=-.1, high=.1)
        ratios["arbitration_closure"] = {"estimable": True, "low": .3, "high": .9, "denominator_interval": [1., 2.]}
        result = runner.verdicts(entries, ratios)
        self.assertEqual(result["R3_mixture_beats_every_source"], "not_supported")
        self.assertEqual(result["R4_separate_arbitration_study"], "needed")
        # review finding: averaging beats the per-family best source (negative denominator) while the mixture is worse
        # than averaging (negative numerator) gives a positive ratio; it must not read as "not_needed"
        ratios["arbitration_closure"] = {"estimable": True, "low": .56, "high": .64, "denominator_interval": [-12., -8.]}
        self.assertEqual(runner.verdicts(entries, ratios)["R4_separate_arbitration_study"],
                         "not_needed_averaging_beats_selection")
        ratios["arbitration_closure"] = {"estimable": False, "low": None, "high": None, "denominator_interval": [-1., 2.]}
        self.assertEqual(runner.verdicts(entries, ratios)["R4_separate_arbitration_study"], "needed")

    def test_specifications(self):
        for spec in runner.CONTRASTS:
            self.assertIn(spec["first"], runner.LABELS)
            self.assertIn(spec["second"], runner.LABELS)
            self.assertIn(spec["region"], runner.REGION_LIST)
            self.assertIn(spec["family"], runner.TABLE_FAMILIES)
        self.assertEqual(len({spec["id"] for spec in runner.CONTRASTS}), len(runner.CONTRASTS))
        self.assertEqual(set(runner.verdicts([{"id": e["id"], "mean": 0., "low": -1., "high": 1.} for e in runner.CONTRASTS],
                                             {"arbitration_closure": {"estimable": False, "low": None,
                                                                      "denominator_interval": [-1., 1.]},
                                              "removed_strip_mixture": {"estimable": False}})),
                         {key for key in runner.DECISION_RULES if key.startswith("R")})
        self.assertNotIn(0., runner.ETA_GRID)


class SeedTests(unittest.TestCase):
    def test_new_seeds_were_never_used_before(self):
        seeds = [runner.TEST_SEED_7_7D, runner.BOOTSTRAP_SEED_7_7D, runner.TEST_SHAPES_SEED_7_7D, *runner.SMOKE_SEEDS_7_7D.values()]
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
                      *training.NETWORK_SEEDS_7_7C, training.SMOKE_TRAINING_SEED_7_7C})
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
