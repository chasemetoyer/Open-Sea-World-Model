"""Stage 8.5 unit tests: exact replicas of the frozen optical (7.7E) and acoustic (8.4) compositions, shared latents,
evidence cells, range bands, seeds.

Unit-test seeds only (SMOKE_SEEDS_8_5 "unit_tests" and "unit_test_shapes"); no test scene of the study is generated here.
"""
import json
from multiprocessing import get_context
from pathlib import Path
import re
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import experiments.stage_7_7c as optical_7_7c
import experiments.stage_7_7e as optical_7_7e
import experiments.stage_8_4 as acoustic_8_4
import experiments.stage_8_4_train as training_8_4
import experiments.stage_8_5 as runner
from experiments.stage_7_2 import pick_device
from experiments.stage_7_4_7_6_v2 import ReferenceCache
from experiments.stage_7_7a import FALLBACK, MIN_COUNT, intensity_probability
from experiments.stage_7_7d import PAIRS
from src.underwater_benchmark import frozen_polygon_family
from src.underwater_completion import region_masks, region_sums
from src.underwater_memory import estimate_offsets, pixel_categories
from src.underwater_multimodal import SONAR_POSES
from src.underwater_sonar import SonarConfig
from src.underwater_sonar_imagination import FAMILIES, acoustic_scene
from src.underwater_sonar_perception import LIT, OBSERVED, SHADOW
from src.underwater_sonar_reference import render_test_sequence
from src.underwater_verification import verification_losses
from src.underwater_modality_comparison import (
    CELLS, COMBINED, acoustic_condition_predictions, acoustic_perfect, evidence_cells, optical_combinations,
    pixel_distances, range_bands,
)
from tests.test_stage_8_4 import EARLIER_SEEDS as EARLIER_THAN_8_4

UNIT_SEED, UNIT_SHAPES = runner.SMOKE_SEEDS_8_5["unit_tests"], runner.SMOKE_SEEDS_8_5["unit_test_shapes"]
CONFIG = SonarConfig()
POSE = SONAR_POSES["south"]
STAGE_8_4_SEEDS = {training_8_4.TEST_SEED_8_4, training_8_4.TEST_SHAPES_SEED_8_4, training_8_4.BOOTSTRAP_SEED_8_4,
                   *training_8_4.BROAD_SEEDS_8_4, *training_8_4.SMOKE_SEEDS_8_4.values()}
EARLIER_SEEDS = set(EARLIER_THAN_8_4) | STAGE_8_4_SEEDS
NEW_SEEDS = [runner.TEST_SEED_8_5, runner.TEST_SHAPES_SEED_8_5, runner.BOOTSTRAP_SEED_8_5, *runner.SMOKE_SEEDS_8_5.values()]
SCANNED = (".py", ".json", ".md", ".txt", ".log", ".full", ".earlier", ".stage7", ".sh")
SETTINGS = {"test_seed": UNIT_SEED, "compositions_shapes_seed": UNIT_SHAPES, "test_scenes": 1}


class OpticalReplicaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.device = pick_device()
        cls.models, cls.libs = optical_7_7c.load_networks(cls.device), optical_7_7c.libraries()
        cls.calibration = json.loads((ROOT / "results/stage_7_7e/20261130_arbitration_v1/calibration.json").read_text())
        cls.polygons = frozen_polygon_family()
        cls.held_out = optical_7_7c.compositions_shapes(SETTINGS)

    def test_combinations_reproduce_stage_7_7e_exactly(self):
        theirs, _, _ = optical_7_7e.scene_evaluation(SETTINGS, 0, self.models, ReferenceCache(), self.polygons,
                                                     self.held_out, self.libs, self.calibration, self.device)
        keep = {}
        optical_7_7c.scene_evaluation(SETTINGS, 0, self.models, ReferenceCache(), self.polygons, self.held_out, self.libs,
                                      self.calibration["sources"], self.device, keep)
        perception = intensity_probability(keep["frames"], keep["masks"],
                                           self.calibration["sources"]["memory"]["intensity_weights"])
        combos, _, _, _ = optical_combinations(keep, perception, self.calibration, self.libs, PAIRS)
        names = optical_7_7e.instances()
        conditions_seen = set()
        for k, (f, s, c) in enumerate(keep["keys"]):
            offsets, anchored = estimate_offsets(perception[k], keep["masks"][k])
            _, counts = verification_losses(perception[k], keep["masks"][k], offsets, anchored,
                                            np.zeros((1,) + keep["masks"][k].shape))
            verified = counts[:, 1] >= 1
            base = region_masks(keep["categories"][(f, s)], keep["masks"][k])
            regions = np.concatenate([base & ~verified[None, :, None, None], base & verified[None, :, None, None]])
            for name in COMBINED:
                for i in range(len(PAIRS)):
                    ours = region_sums(combos[name][k, i], keep["truths"][k], regions)
                    self.assertTrue(np.array_equal(ours, theirs[f, s, c, names.index(f"{name}_s{i}")]), (name, k, i))
            conditions_seen.add(c)
        self.assertEqual(conditions_seen, {0, 1, 2})                    # clean, low and high

    def test_scene_code_shares_latents_with_the_acoustic_scene(self):
        keys, families, templates, frames, masks, truths, positions, sizes, _ = optical_7_7c.scene_arrays(
            SETTINGS, 0, self.polygons, self.held_out)
        library, validation = training_8_4.experience()
        held_out = acoustic_8_4.compositions_shapes(SETTINGS, library, validation)
        self.assertTrue(np.array_equal(held_out, self.held_out))
        _, acoustic_templates, latents = acoustic_scene(UNIT_SEED, 0, self.polygons, held_out, CONFIG)
        for k, (f, s, c) in enumerate(keys):
            latent = latents[FAMILIES[f]][s][1]
            self.assertTrue(np.array_equal(truths[k], latent.occupancy))
            self.assertTrue(np.array_equal(masks[k], latent.masks))
            self.assertTrue(np.array_equal(positions[k], [[st.row, st.col] for st in latent.states]))
        for name in families["compositions"][0]:
            self.assertTrue(np.array_equal(templates[name], acoustic_templates[name]))


class AcousticReplicaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.device = pick_device()
        cls.settings = {**SETTINGS, "training_run": acoustic_8_4.TRAINING_RUN, "smoke": False}
        cls.pool = get_context("spawn").Pool(8)
        cls.context = acoustic_8_4.evaluation_context(cls.settings, cls.pool, cls.device)

    @classmethod
    def tearDownClass(cls):
        cls.pool.close()
        cls.pool.join()

    def test_predictions_reproduce_stage_8_4_exactly(self):
        arrays, _, _ = acoustic_8_4.scene_evaluation(self.settings, 0, self.context)
        context, names = self.context, acoustic_8_4.instance_names()
        calibration, libs = context["calibration"], context["libs"]
        families, templates, latents = acoustic_scene(UNIT_SEED, 0, context["polygons"], context["held_out"], CONFIG)
        sequences = [(f, s, latent) for f in FAMILIES for s, (_, latent) in enumerate(latents[f])]
        conditions = acoustic_8_4.CONDITIONS
        rendered = self.pool.map(render_test_sequence, [(latent, {"south": POSE}, {"south": list(conditions)}, CONFIG)
                                                        for *_, latent in sequences])
        features_all = np.stack([[r["features"][("south", c)] for c in conditions] for r in rendered])
        flat = features_all.reshape(-1, *features_all.shape[2:])           # batched exactly as Stage 8.4 batches them
        shape_out = (len(sequences), len(conditions)) + features_all.shape[2:5]
        familiar_out = [acoustic_8_4.predict_sonar(m, flat, context["coverage"], self.device).reshape(shape_out)
                        for m in context["familiar"]]
        broad_out = [acoustic_8_4.predict_sonar(m, flat, context["coverage"], self.device).reshape(shape_out)
                     for m in context["broad"]]
        composition_catalog = acoustic_8_4.PlacementCatalog(
            {n: templates[n] for n in families["compositions"][0]}, POSE, CONFIG, acoustic_8_4.VELOCITY_SETS,
            mapper=self.pool.map)
        for n, (family, s, latent) in enumerate(sequences):
            f = FAMILIES.index(family)
            truth = np.asarray(latent.occupancy, dtype=bool)
            positions = np.array([[st.row, st.col] for st in latent.states])
            codes, outcomes = rendered[n]["regions"]["south"], rendered[n]["outcomes"]["south"]
            true_evidence = (codes == OBSERVED) | (codes == LIT)
            categories = pixel_categories(positions, families[family][1], true_evidence, acoustic_8_4.DILATION)
            shadow = codes == SHADOW
            regions = np.stack([shadow, (categories == 3) | (categories == 4), shadow & (categories == 0),
                                ~np.asarray(latent.masks, dtype=bool)])
            if family == "compositions":
                oracle = acoustic_8_4.oracle_posterior(composition_catalog, outcomes, context["table"], families[family][2])
            else:
                catalog_name, motion = acoustic_8_4.ORACLE[family]
                catalog = context["catalogs"][catalog_name]
                oracle = acoustic_8_4.oracle_posterior(catalog, outcomes, context["table"], motion,
                                                      [catalog.names.index(name) for name, _ in latents[family]])
            perfect = acoustic_perfect(np.where(true_evidence, truth, False).astype(np.float64), true_evidence, positions,
                                       context["alpha"], libs, calibration["priors"], FALLBACK, MIN_COUNT)
            for c, condition in enumerate(conditions):
                features = features_all[n, c]
                familiar, broad = [o[n, c] for o in familiar_out], [o[n, c] for o in broad_out]
                preds, _ = acoustic_condition_predictions(features, familiar, broad, context["reader"], context["alpha"],
                                                          libs, calibration, context["coverage"], POSE, perfect, oracle,
                                                          FALLBACK, MIN_COUNT)
                for g, name in enumerate(names):
                    self.assertTrue(np.array_equal(region_sums(preds[name], truth, regions), arrays["recon"][f, s, c, g]),
                                    (family, s, condition, name))

    def test_runner_network_outputs_batch_standard_and_degraded_as_stage_8_4(self):
        _, _, latents = acoustic_scene(UNIT_SEED, 0, self.context["polygons"], self.context["held_out"], CONFIG)
        sequences = [latent for f in FAMILIES for _, latent in latents[f]]
        rendered = self.pool.map(render_test_sequence, [(latent, {"south": POSE}, {"south": list(runner.ACOUSTIC)}, CONFIG)
                                                        for latent in sequences])
        features = np.stack([[r["features"][("south", c)] for c in runner.ACOUSTIC] for r in rendered])
        model = self.context["familiar"][0]
        ours = runner.network_outputs(model, features, self.context["coverage"], self.device)
        pair = features[:, 1:]                                   # Stage 8.4's layout: [sequences, standard/degraded]
        theirs = acoustic_8_4.predict_sonar(model, pair.reshape(-1, *pair.shape[2:]), self.context["coverage"],
                                            self.device).reshape(pair.shape[:5])
        self.assertTrue(np.array_equal(ours[:, 1:], theirs))
        clean = acoustic_8_4.predict_sonar(model, features[:, 0], self.context["coverage"], self.device)
        self.assertTrue(np.array_equal(ours[:, 0], clean))

    def test_rendering_clean_as_well_leaves_the_other_conditions_unchanged(self):
        _, _, latents = acoustic_scene(UNIT_SEED, 0, self.context["polygons"], self.context["held_out"], CONFIG)
        latent = latents["geometry"][0][1]
        two = render_test_sequence((latent, {"south": POSE}, {"south": ["standard", "degraded"]}, CONFIG))
        three = render_test_sequence((latent, {"south": POSE}, {"south": ["clean", "standard", "degraded"]}, CONFIG))
        for condition in ("standard", "degraded"):
            self.assertTrue(np.array_equal(two["features"][("south", condition)], three["features"][("south", condition)]))
        self.assertTrue(np.array_equal(two["regions"]["south"], three["regions"]["south"]))


class CellTests(unittest.TestCase):
    def test_cells_partition_by_both_evidences(self):
        rng = np.random.default_rng([UNIT_SEED, 1])
        mask = rng.random((12, 64, 64)) < .8
        codes = rng.integers(0, 5, (12, 64, 64)).astype(np.int8)
        cells = evidence_cells(mask, codes)
        acoustic = (codes == OBSERVED) | (codes == LIT)
        self.assertTrue(np.array_equal(cells == CELLS.index("both"), mask & acoustic))
        self.assertTrue(np.array_equal(cells == CELLS.index("optical_only"), mask & ~acoustic))
        self.assertTrue(np.array_equal(cells == CELLS.index("acoustic_only"), ~mask & acoustic))
        self.assertTrue(np.array_equal(cells == CELLS.index("neither"), ~mask & ~acoustic))

    def test_range_bands_follow_the_geometry(self):
        distance = pixel_distances(POSE)
        self.assertAlmostEqual(distance[63, 32], np.hypot(3.25 - 3.2, 6.35 - 8.8))
        bands = range_bands(POSE, runner.RANGE_EDGES_M)
        self.assertEqual(set(np.unique(bands)), {0, 1, 2})
        edges = runner.RANGE_EDGES_M
        for b in range(3):
            self.assertTrue(((distance[bands == b] >= edges[b]) & (distance[bands == b] < edges[b + 1])).all())
        self.assertLessEqual(edges[0], distance.min())
        self.assertGreater(edges[-1], distance.max())


def synthetic_raw(scenes=4):
    shape = (scenes, len(FAMILIES), 2)
    return {"counts": np.zeros(shape + (runner.BINS,)),
            "optical_sse": np.zeros(shape + (3, len(runner.SYSTEMS), runner.BINS)),
            "acoustic_sse": np.zeros(shape + (3, len(runner.SYSTEMS), runner.BINS))}


class StatisticsTests(unittest.TestCase):
    def test_bins_and_regions(self):
        camera = np.array([[[0, 1, 2, 3]]])
        sonar = np.array([[[0, 2, 2, 3]]])
        truth = np.array([[[True, False, True, False]]])
        band = np.array([[0, 1, 2, 0]])
        bins = runner.bin_index(camera, sonar, truth, band[None])
        regions = runner.regions_with_classes()
        self.assertIn(int(bins[0, 0, 0]), regions["both_now_object_near"])
        self.assertNotIn(int(bins[0, 0, 1]), regions["camera_advantage"])        # camera before x sonar not yet
        self.assertNotIn(int(bins[0, 0, 1]), regions["prior_only"])
        self.assertIn(int(bins[0, 0, 2]), regions["prior_only_object"])
        self.assertNotIn(int(bins[0, 0, 3]), regions["box"])                     # outside the box
        cross = [set(runner.region_bins([c], [s])) for c in runner.TEMPORAL[:3] for s in runner.TEMPORAL[:3]]
        self.assertEqual(set().union(*cross), set(regions["box"]))
        self.assertEqual(sum(len(x) for x in cross), len(regions["box"]))        # the nine cells partition the box
        self.assertEqual(len(set(regions["box"])), len(runner.TEMPORAL[:3]) ** 2 * 2 * 3)

    def test_camera_advantage_is_camera_now_and_sonar_not_now(self):
        bins = set(runner.region_bins(["now"], ["before", "not_yet"]))
        self.assertEqual(set(runner.regions_with_classes()["camera_advantage"]), bins)

    def test_ratio_of_sums_contrast_with_empty_scenes(self):
        raw = synthetic_raw()
        regions = runner.regions_with_classes()
        bins = regions["new_information"]
        g, c_o, c_a = runner.SYSTEMS.index("arbiter"), runner.OPTICAL.index("low"), runner.ACOUSTIC.index("standard")
        raw["counts"][1, 0, 0, bins[0]] = 10.          # scenes 0 and 2 have no pixels in the region
        raw["counts"][3, 2, 1, bins[1]] = 30.
        raw["optical_sse"][1, 0, 0, c_o, g, bins[0]] = 4.
        raw["optical_sse"][3, 2, 1, c_o, g, bins[1]] = 3.
        raw["acoustic_sse"][1, 0, 0, c_a, g, bins[0]] = 1.
        raw["acoustic_sse"][3, 2, 1, c_a, g, bins[1]] = 1.
        spec = next(c for c in runner.CONTRASTS if c["id"] == "P1_new_information")
        result = runner.contrast_result(raw, {"bootstrap": {"replicates": 200, "seed": UNIT_SEED}}, spec, regions)
        self.assertAlmostEqual(result["estimate"], (1. + 1.) / 40. - (4. + 3.) / 40.)
        self.assertEqual(result["term_values"], [2. / 40., 7. / 40.])
        self.assertEqual((result["scenes_with_pixels"], result["scenes"]), (2, 4))
        self.assertLessEqual(result["low"], result["estimate"])
        self.assertGreaterEqual(result["high"], result["estimate"])
        verdict = runner.verdicts([{**result, "id": key} if key == "P1_new_information" else
                                   {"id": key, "low": None, "high": None} for key in runner.VERDICT_RULES])
        self.assertEqual(verdict["P1_new_information"], "undefined")       # pixels in only 2 scenes (< 10)
        self.assertEqual(verdict["P2_sensing_vs_camera_memory"], "undefined")

    def test_thin_contrasts_get_no_verdict(self):
        base = {"low": -.2, "high": -.1, "scenes_with_pixels": 40, "bootstrap_replicates_defined": 1.}
        keys = list(runner.VERDICT_RULES)
        cases = [base, {**base, "scenes_with_pixels": 9}, {**base, "bootstrap_replicates_defined": .98},
                 {**base, "low": .1, "high": .2}]
        verdict = runner.verdicts([{**case, "id": key} for case, key in zip(cases, keys)])
        self.assertEqual(list(verdict.values()), ["acoustic better", "undefined", "undefined", "optical better"])

    def test_contrasts_are_well_formed(self):
        regions = runner.regions_with_classes()
        ids = [c["id"] for c in runner.CONTRASTS]
        self.assertEqual(len(ids), len(set(ids)))
        primaries = [c for c in runner.CONTRASTS if c["role"].startswith("primary")]
        self.assertEqual([c["id"] for c in primaries], list(runner.VERDICT_RULES))
        self.assertEqual([c["id"] for c in primaries], runner.PILOT_RULE["contrasts"])
        for c in primaries:
            self.assertEqual([(t["system"], t["modality"], t["condition"]) for t in c["terms"]],
                             [("arbiter", "acoustic", "standard"), ("arbiter", "optical", "low")])
            self.assertEqual(c["coefficients"], [1., -1.])
        for c in runner.CONTRASTS:
            self.assertEqual(len(c["terms"]), len(c["coefficients"]))
            for t in c["terms"]:
                self.assertIn(t["region"], regions)
                self.assertIn(t["system"], runner.SYSTEMS)
                self.assertIn(t["condition"], runner.OPTICAL if t["modality"] == "optical" else runner.ACOUSTIC)

    def test_pilot_rule_scales_the_half_width(self):
        raw = synthetic_raw(scenes=24)
        rng = np.random.default_rng([UNIT_SEED, 2])
        raw["counts"][...] = 5.
        raw["optical_sse"][...] = rng.uniform(0., 1., raw["optical_sse"].shape)
        raw["acoustic_sse"][...] = rng.uniform(0., 1., raw["acoustic_sse"].shape)
        settings = {"bootstrap": {"replicates": 200, "seed": UNIT_SEED}}
        fast = runner.pilot_recommendation(raw, settings, seconds_per_scene=20.)
        self.assertIn(fast["recommended_test_scenes"], runner.PILOT_RULE["candidates"])
        slow = runner.pilot_recommendation(raw, settings, seconds_per_scene=1000.)
        self.assertEqual(slow["recommended_test_scenes"], runner.PILOT_RULE["candidates"][0])
        self.assertTrue(slow["time_cap_exceeded_by_every_candidate"])


class SeedTests(unittest.TestCase):
    def test_src_module_holds_no_seed_literal(self):
        text = (ROOT / "src" / "underwater_modality_comparison.py").read_text()
        for line in text.splitlines():
            if re.search("seed", line, re.I):
                self.assertIsNone(re.search(r"(?<![\w.])\d{5,7}(?![\w.])", line), line)

    def test_earlier_seed_set_covers_stage_8_4(self):
        self.assertTrue(STAGE_8_4_SEEDS <= EARLIER_SEEDS)
        self.assertTrue(set(EARLIER_THAN_8_4) <= EARLIER_SEEDS)

    def test_new_seeds_are_fresh(self):
        self.assertEqual(len(NEW_SEEDS), len(set(NEW_SEEDS)))
        self.assertTrue(set(NEW_SEEDS).isdisjoint(EARLIER_SEEDS))
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in NEW_SEEDS) + r")\b")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                if (path.is_file() and path.suffix in SCANNED and "__pycache__" not in path.parts
                        and not name.startswith(runner.OWN_FILES)):
                    if pattern.search(path.read_text(errors="ignore")):
                        hits.append(name)
        self.assertEqual(hits, [])

    def test_no_earlier_seed_inside_identifiers_of_stage_8_5_files(self):
        # stricter than the word-boundary scans: digit boundaries, so instance names such as hybrid_s<seed> are caught;
        # only the pinned checkpoint file names (<kind>_seed<seed>.pt) are allowed to carry an earlier seed
        # the protected snapshot is skipped (it lists the earlier files' names and digests by construction), and
        # SHA-256 digests (full, or abbreviated to 8 characters and an ellipsis) are removed first
        # added after the test run: the earlier stages' final-checks logs (research/stage_8_5/<log>.earlier*) are
        # skipped too. They are the frozen earlier scripts' verbatim output, which prints earlier instance names such as
        # <kind>_s<seed> by construction; the word-boundary scan below still covers them
        pattern = re.compile(r"(?<!\d)(" + "|".join(str(s) for s in sorted(EARLIER_SEEDS)) + r")(?!\d)")
        allowed = re.compile(r"[A-Za-z_]*seed\d+\.pt|\b[0-9a-f]{16,}\b|\b[0-9a-f]{8}…")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                earlier_log = name.startswith("research/stage_8_5/") and ".log.earlier" in name
                if (path.is_file() and path.suffix in SCANNED and "__pycache__" not in path.parts
                        and name.startswith(runner.OWN_FILES) and path != runner.MANIFEST and not earlier_log):
                    if pattern.search(allowed.sub("", path.read_text(errors="ignore"))):
                        hits.append(name)
        self.assertEqual(hits, [])

    def test_no_earlier_seed_literal_in_stage_8_5_files(self):
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in sorted(EARLIER_SEEDS)) + r")\b")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                if (path.is_file() and path.suffix in SCANNED and "__pycache__" not in path.parts
                        and name.startswith(runner.OWN_FILES)):
                    if pattern.search(path.read_text(errors="ignore")):
                        hits.append(name)
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
