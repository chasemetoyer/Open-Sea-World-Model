"""Stage 7.4/7.6-v2 tests: v2 trajectory reference, both-renderer Stage 7.6 scenes, common random numbers,
contrast/verdict logic and fresh seeds.

Scenes come from explicit draws or the dedicated unit-test seed SMOKE_SEEDS_RETEST["unit_tests"]. No test
renders this study's test seeds or any earlier stage's test seed.
"""
import re
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import stage_7_4_7_6_v2 as runner
from experiments.stage_7_4_7_6_v2_train import SMOKE_TRAIN_SEED, SMOKE_VALIDATION_SEED
from src.underwater_benchmark import (
    CARDINAL_VELOCITIES, DIAGONAL_VELOCITIES, FAMILIAR_SHAPES, FROZEN_SHAPE_SEED, TEST_SEEDS, TRAIN_SEED,
    VALIDATION_SEED, build_episode, draw_scene, frozen_polygon_family,
)
from src.underwater_benchmark_v2 import BOOTSTRAP_SEED_V2, SMOKE_SEEDS_V2, TEST_SEED_V2
from src.underwater_discovery import EXPLORATORY_FAMILIES, confirmatory_families, family_template, shifted_scene
from src.underwater_environment import CONDITIONS, SPLIT_SEEDS, _blur, render_sensor, shape_mask
from src.underwater_environment_v2 import render_sensor_v2
from src.underwater_forecast import TrajectoryReference
from src.underwater_generative import ImaginationCVAE
from src.underwater_retest_v2 import (
    BOOTSTRAP_SEEDS_RETEST, DISCOVERY_FAMILIES, SAMPLING_SEED_RETEST, SMOKE_SEEDS_RETEST, TEST_SEEDS_RETEST,
    TrajectoryReferenceV2, choice_from_uniforms, discovery_families, reference_for, sample_cvae_with_noise,
    shifted_scene_both_renderers,
)

ROOT = Path(__file__).resolve().parents[1]
UNIT_SEED = SMOKE_SEEDS_RETEST["unit_tests"]
# Not scanned for earlier use of the new seeds: this study's own files and the living Stage-7 documents,
# which may legitimately describe this study later.
OWN_FILES = ("research/stage_7_4_7_6_v2/", "results/stage_7_4_7_6_v2/", "src/underwater_retest_v2.py",
             "experiments/stage_7_4_7_6_v2", "tests/test_stage_7_4_7_6_v2.py",
             "research/stage_7/protected_sha256_before_stage_7_4_7_6_v2.json",
             "research/stage_7/PROGRESS.md", "research/stage_7/CODE_WALKTHROUGH.md", "research/stage_7/STAGE_7_REPORT.md",
             "research/stage_7/hypothesis_status.json", "research/stage_7/completion_manifest.json",
             "research/stage_7/final_verification.log")
POLYGONS = frozen_polygon_family()


def unit_scene(index, families):
    """A unit-seed Stage 7.6-style scene with the 40% strip (index 2 mod 3), both renderers."""
    return shifted_scene_both_renderers(UNIT_SEED, index, families, POLYGONS)


class ReferenceV2Tests(unittest.TestCase):
    def test_method_resolution_combines_v2_statistics_with_the_trajectory_posterior(self):
        mro = TrajectoryReferenceV2.__mro__
        self.assertEqual(TrajectoryReferenceV2.frame_statistics.__qualname__, "SimulatorReferenceV2.frame_statistics")
        self.assertEqual(TrajectoryReferenceV2.trajectory_weights.__qualname__, "TrajectoryReference.trajectory_weights")
        self.assertEqual(TrajectoryReferenceV2.future_marginal.__qualname__, "TrajectoryReference.future_marginal")
        self.assertLess(mro.index(TrajectoryReference), len(mro))
        self.assertIs(reference_for("7.1", {"square": shape_mask("square", 15)}, CONDITIONS["low"]).__class__, TrajectoryReference)

    def test_v2_reference_equals_the_stage_7_4_reference_in_clean_water_for_every_family(self):
        """Clean v2 frames equal 7.1 frames, so the two references must agree (weights and marginals)."""
        families = discovery_families(5, POLYGONS)
        _, rendered = unit_scene(5, families)
        for family in ("familiar", "polygons", "scale_10", "scale_20", "motion"):
            shapes, size, motion = families[family]
            templates = {name: family_template(name, size, POLYGONS) for name in shapes}
            velocities = CARDINAL_VELOCITIES if motion == "cardinal" else DIAGONAL_VELOCITIES
            old = TrajectoryReference(templates, CONDITIONS["clean"], velocities=velocities)
            new = TrajectoryReferenceV2(templates, CONDITIONS["clean"], velocities=velocities)
            _, latent, packets = rendered[family][1]
            packet = packets["v2"]["clean"]
            np.testing.assert_array_equal(packet.frames, packets["7.1"]["clean"].frames)
            w_old = old.trajectory_weights(packet.frames, packet.masks, (2,))[2]
            w_new = new.trajectory_weights(packet.frames, packet.masks, (2,))[2]
            np.testing.assert_allclose(w_new, w_old, atol=1e-6)
            for t in (2, 7, 11):
                np.testing.assert_allclose(new.future_marginal(w_new[t], t), old.future_marginal(w_old[t], t), atol=1e-5)
            if family == "motion":  # the oracle with the true motion family recovers the visible object
                truth = latent.occupancy[-1]
                predicted = new.future_marginal(w_new[-1], 11) >= .5
                self.assertGreater((predicted & truth).sum() / (predicted | truth).sum(), .9)

    def test_v2_statistics_match_brute_force_for_other_sizes_and_polygons(self):
        rng = np.random.default_rng(UNIT_SEED)
        frame = rng.uniform(0, 1, (64, 64, 3)).astype(np.float32)
        mask = np.ones((64, 64), dtype=bool)
        mask[:, [62, 63, *range(0, 14)]] = False  # a strip that wraps around the image border
        for templates in ({"square": shape_mask("square", 10), "triangle": shape_mask("triangle", 10)},
                          {"square": shape_mask("square", 20), "triangle": shape_mask("triangle", 20)},
                          {name: POLYGONS[name] for name in sorted(POLYGONS)[:2]}):
            size = next(iter(templates.values())).shape[0]
            for condition in ("low", "high"):
                config = CONDITIONS[condition]
                sigma = config.scattering_sigma * config.turbidity
                reference = TrajectoryReferenceV2(templates, config)
                s1, s2 = reference.frame_statistics(frame, mask)
                covered = _blur((~mask)[..., None].astype(float), sigma)
                residual = (frame - reference.background - (reference.occluder - reference.background) * covered) * mask[..., None]
                free = 64 - size + 1
                for j, template in enumerate(reference.templates):
                    for r, c in ((0, 0), (0, free - 1), (free - 1, 0), (free - 1, free - 1), (17, 3), (9, free - 5)):
                        placement = np.zeros((64, 64))
                        placement[r:r + size, c:c + size] = template
                        phi = _blur((placement * mask)[..., None], sigma)[..., 0]
                        index = r * reference.free + c
                        np.testing.assert_allclose(s1[j, index], (residual * (phi * mask)[..., None]).sum((0, 1)), rtol=1e-9, atol=1e-9)
                        np.testing.assert_allclose(s2[j, index], (phi ** 2 * mask).sum(), rtol=1e-9, atol=1e-9)


class SceneTests(unittest.TestCase):
    def test_both_renderer_scene_reproduces_the_stage_7_6_scene(self):
        for index in (0, 2, 3):
            families = discovery_families(index, POLYGONS)
            _, old = shifted_scene(UNIT_SEED, index, families, POLYGONS)
            _, new = unit_scene(index, families)
            self.assertEqual(list(new), list(DISCOVERY_FAMILIES))
            for family in DISCOVERY_FAMILIES:
                for (name, latent, packets), (old_name, old_latent, old_packets) in zip(new[family], old[family]):
                    self.assertEqual(name, old_name)
                    self.assertEqual(latent.states, old_latent.states)  # includes the diagonal draw of its own stream
                    np.testing.assert_array_equal(latent.occupancy, old_latent.occupancy)
                    for condition, config in CONDITIONS.items():
                        np.testing.assert_array_equal(packets["7.1"][condition].frames, old_packets[condition].frames)
                        np.testing.assert_array_equal(packets["v2"][condition].frames, render_sensor_v2(latent, config).frames)

    def test_discovery_families_are_the_stage_7_6_families(self):
        for index in range(5):
            families = discovery_families(index, POLYGONS)
            self.assertEqual(families["polygons"], confirmatory_families(index, POLYGONS)["polygons"])
            for name in DISCOVERY_FAMILIES:
                if name != "polygons":
                    self.assertEqual(families[name], EXPLORATORY_FAMILIES[name])
        self.assertEqual(set(DISCOVERY_FAMILIES), set(EXPLORATORY_FAMILIES) | {"polygons"})

    def test_runtime_check_catches_leaked_light(self):
        families = {"familiar": EXPLORATORY_FAMILIES["familiar"]}
        for index in range(40):
            _, rendered = unit_scene(index, families)
            episodes = [(latent, packets) for _, latent, packets in rendered["familiar"]]
            partly = [(latent.occupancy & ~latent.masks).any() and (latent.occupancy & latent.masks).any() for latent, _ in episodes]
            if any(partly):
                break
        runner.scene_runtime_checks(episodes)  # the genuine v2 packets pass
        latent, packets = episodes[partly.index(True)]
        leaky = {"7.1": packets["7.1"], "v2": dict(packets["v2"], high=packets["7.1"]["high"])}
        with self.assertRaises(AssertionError):
            runner.scene_runtime_checks([(latent, leaky)])


class SamplingTests(unittest.TestCase):
    def test_noise_sampler_reproduces_model_sample(self):
        torch.manual_seed(UNIT_SEED)
        model = ImaginationCVAE(latent=16, outputs=5).eval()
        frames = torch.rand(3, 4, 64, 64, 3)
        masks = torch.rand(3, 4, 64, 64) > .3
        expected = model.sample(frames, masks, 5, torch.Generator().manual_seed(11))  # [B, T, K, outputs, H, W]
        generator = torch.Generator().manual_seed(11)
        noise = torch.stack([torch.randn((12, 16), generator=generator) for _ in range(5)])
        got = sample_cvae_with_noise(model, frames, masks, noise)  # [K, B*T, outputs, H, W]
        torch.testing.assert_close(got.transpose(0, 1).unflatten(0, (3, 4)), expected, rtol=0, atol=0)
        rows = np.array([1, 3, 6, 11])
        torch.testing.assert_close(sample_cvae_with_noise(model, frames, masks, noise, rows), got[:, rows], rtol=0, atol=1e-6)

    def test_inverse_cdf_choice_matches_numpy_choice(self):
        weights = np.random.default_rng(UNIT_SEED).random((2, 300)) ** 4
        expected = np.random.default_rng(5).choice(weights.size, size=64, p=weights.ravel() / weights.sum())
        got = choice_from_uniforms(weights, np.random.default_rng(5).random(64))
        np.testing.assert_array_equal(got, expected)

    def test_shared_uniforms_couple_identical_posteriors(self):
        weights = np.random.default_rng(UNIT_SEED).random(50)
        u = np.random.default_rng(1).random(32)
        np.testing.assert_array_equal(choice_from_uniforms(weights, u), choice_from_uniforms(weights * 3, u))


class StatisticsTests(unittest.TestCase):
    def test_five_way_rule(self):
        self.assertEqual(runner.five_way([True, True], [False, False]), "supported")
        self.assertEqual(runner.five_way([True, False], [False, False]), "partially_supported")
        self.assertEqual(runner.five_way([True, False], [False, True]), "mixed")
        self.assertEqual(runner.five_way([False, False], [True, False]), "contradicted")
        self.assertEqual(runner.five_way([False, False], [False, False]), "null")

    def test_verdicts_follow_the_frozen_rules(self):
        def entries(values):
            out = [{"id": e["id"], "low": -1., "high": 1.} for e in runner.CONTRASTS]  # all include 0
            for cid, (low, high) in values.items():
                next(e for e in out if e["id"] == cid).update(low=low, high=high)
            return out
        result = runner.verdicts(entries({"F1_forecaster_brier": (.1, .2), "F1_cvae_energy": (.1, .2),
                                          "FA_replication_forecaster_brier": (-.2, -.1),
                                          "FA_interaction_reference_brier": (.1, .2),
                                          "D1_polygons_unseen": (-.2, -.1), "D1_polygons_deep": (-.3, .1),
                                          "DA_interaction_oracle_polygons_unseen": (-.1, .3)}))
        self.assertEqual(result["R_F1_turbidity_degrades_forecasts_in_v2"], "supported")
        self.assertEqual(result["R_FA_stage_7_4_result_was_leakage"], "supported")
        self.assertTrue(result["stage_7_4_claim"].startswith("overturned"))
        self.assertEqual(result["R_D1_turbidity_hurts_unfamiliar_reconstruction_in_v2"], "contradicted")
        self.assertTrue(result["stage_7_6_claim"].startswith("upheld"))
        self.assertEqual(result["R_DA_stage_7_6_benefit_was_leakage"], "not_supported")
        self.assertEqual(result["ideal_observer_forecasting"], "no_detectable_cost")
        # An interval of (-1, 1) contains every original estimate; (0.1, 0.2) excludes the negative ones.
        self.assertTrue(result["v2_interval_excludes_original_estimate"]["F1_forecaster_brier"])
        self.assertFalse(result["v2_interval_excludes_original_estimate"]["D1_polygons_deep"])
        partial = runner.verdicts(entries({"FA_interaction_reference_brier": (.1, .2),
                                           "FA_replication_forecaster_brier": (-.1, .1)}))
        self.assertEqual(partial["R_FA_stage_7_4_result_was_leakage"], "partially_supported")
        self.assertEqual(partial["R_F1_turbidity_degrades_forecasts_in_v2"], "null")

    def test_contrast_types_and_signs(self):
        """condition, interaction and world contrasts on a synthetic table with known effects."""
        scenes = 6
        table = np.zeros((scenes, 2, 3, len(runner.F_MARGINAL_LABELS), len(runner.F_TABLE_METRICS)))
        m, high, clean = runner.F_TABLE_METRICS.index("future_brier"), 2, 0
        v2_label, frozen_label = (runner.F_MARGINAL_LABELS.index(name) for name in ("v2_temporal_forecaster", "frozen_temporal_forecaster"))
        table[:, 1, high, v2_label, m] = .3     # v2 images: high worse by 0.3 for the v2 model
        table[:, 0, high, v2_label, m] = -.1    # 7.1 images: high better by 0.1
        table[:, 0, high, frozen_label, m] = -.2
        tables = {"forecasting": table}
        spec = dict(next(e for e in runner.CONTRASTS if e["id"] == "F1_forecaster_brier"))
        np.testing.assert_allclose(runner.contrast_differences(spec, tables), .3)
        spec.update(type="interaction")
        np.testing.assert_allclose(runner.contrast_differences(spec, tables), .4)
        world = next(e for e in runner.CONTRASTS if e["id"] == "FA_world_forecaster_brier")
        np.testing.assert_allclose(runner.contrast_differences(world, tables), .5)

    def test_tables_average_shapes_then_seeds_and_pool_unfamiliar_families(self):
        names = ["frozen_frame_only_s1", "frozen_temporal_s1", "frozen_temporal_s2", "v2_frame_only_s1", "v2_temporal_s1",
                 "family_oracle"]
        recon = np.zeros((1, len(DISCOVERY_FAMILIES), 2, 2, 3, len(names), len(runner.D_RECON_METRICS)))
        recon[0, :, 0, :, :, 1] = 1.
        recon[0, :, 1, :, :, 1] = 3.          # frozen_temporal seed 1: shapes 1 and 3 -> 2
        recon[0, :, :, :, :, 2] = 4.          # frozen_temporal seed 2: 4 -> seed mean 3
        recon[0, 1:, :, :, :, 4] = np.arange(1, len(DISCOVERY_FAMILIES))[:, None, None, None, None]
        forecast = np.zeros((1, len(DISCOVERY_FAMILIES), 2, 2, 3, 3, 2, 4, 3))
        raw = {"recon": recon, "forecast": forecast, "recon_predictors": np.array(names),
               "forecast_predictors": np.array(["frozen_temporal_forecaster_s1", "v2_temporal_forecaster_s1", "family_oracle"])}
        table = runner.discovery_table(raw)
        labels = runner.D_TABLE_LABELS
        np.testing.assert_allclose(table[0, 0, 0, 0, labels.index("frozen_temporal"), 0], 3.)
        np.testing.assert_allclose(table[0, -1, 0, 0, labels.index("v2_temporal"), 0], np.mean(np.arange(1, 7)))


class SeedTests(unittest.TestCase):
    def test_training_smoke_seeds_are_the_registered_ones(self):
        self.assertEqual((SMOKE_TRAIN_SEED, SMOKE_VALIDATION_SEED), (SMOKE_SEEDS_RETEST["train"], SMOKE_SEEDS_RETEST["validation"]))

    def test_new_seeds_were_never_used_before(self):
        seeds = [*TEST_SEEDS_RETEST.values(), *BOOTSTRAP_SEEDS_RETEST.values(), SAMPLING_SEED_RETEST, *SMOKE_SEEDS_RETEST.values()]
        self.assertEqual(len(seeds), len(set(seeds)))
        earlier = (set(TEST_SEEDS.values()) | set(SPLIT_SEEDS.values()) | {TRAIN_SEED, VALIDATION_SEED, FROZEN_SHAPE_SEED}
                   | {TEST_SEED_V2, BOOTSTRAP_SEED_V2, *SMOKE_SEEDS_V2.values()})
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
