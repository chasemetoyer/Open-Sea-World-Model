"""Stage 9.1 unit tests: FusionNet inputs and the missing-sensor encoding, the leakage control, exact metamers, the
late-fusion rules, the runner's cells and contrasts, the training data, and the seed scans.

Only unit-test seeds are used: SMOKE_SEEDS_9_1 "unit_tests" and "unit_test_shapes". No test scene of the study is
generated here.
"""
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import experiments.stage_7_7c as optical_7_7c
import experiments.stage_8_5 as runner_8_5
import experiments.stage_9_1 as runner
import experiments.stage_9_1_train as training
from experiments.stage_7_7a import FALLBACK, MIN_COUNT
from experiments.stage_8_2_train import load_network
from experiments.stage_8_4 import TRAINING_RUN as STAGE_8_4_RUN, broad_paths
from experiments.stage_8_4_train import experience, libraries as acoustic_libraries, reader_and_alpha
from experiments.stage_8_4_train import stage_8_2_networks
from src.underwater_benchmark import CARDINAL_VELOCITIES, build_episode, draw_scene, frozen_polygon_family
from src.underwater_benchmark import training_optics
from src.underwater_environment import CONDITIONS as OPTICAL_CONDITIONS, shape_mask
from src.underwater_environment_v2 import render_sensor_v2
from src.underwater_fusion import (
    CHANNELS, TRAINING_PATTERNS, FusionNet, pack_inputs, pack_tensors, predict_fusion, presence, training_presence,
)
from src.underwater_fusion_kit import (
    EDIT_REACH, MIN_EDIT, always_hidden, always_shadowed, calibration_sums, dilate, expected_calibration_error,
    fit_pooling, gated, logit, metamer_pair, oracle_select, pooled, prior_corrected_product, product_rule, sigmoid,
)
from src.underwater_grammar import familiar_canvas_shapes, grammar_dataset_v2, grammar_shapes
from src.underwater_models import PerceptionNet
from src.underwater_multimodal import SONAR_POSES
from src.underwater_sonar import ACOUSTIC_CONDITIONS, SonarConfig, fan_geometry, first_hits, render_sonar
from src.underwater_sonar_imagination import FAMILIES, acoustic_scene, grammar_episode, render_grammar_episode
from src.underwater_sonar_perception import coverage_map, sonar_features
from src.underwater_sonar_reference import render_test_sequence
from src.underwater_modality_comparison import acoustic_condition_predictions
from tests.test_stage_8_5 import EARLIER_SEEDS as EARLIER_THAN_8_5

UNIT_SEED, UNIT_SHAPES = runner.SMOKE_SEEDS_9_1["unit_tests"], runner.SMOKE_SEEDS_9_1["unit_test_shapes"]
CONFIG = SonarConfig()
POSE = SONAR_POSES["south"]
STAGE_8_5_SEEDS = {runner_8_5.TEST_SEED_8_5, runner_8_5.TEST_SHAPES_SEED_8_5, runner_8_5.BOOTSTRAP_SEED_8_5,
                   *runner_8_5.SMOKE_SEEDS_8_5.values()}
EARLIER_SEEDS = set(EARLIER_THAN_8_5) | STAGE_8_5_SEEDS
NEW_SEEDS = [runner.TEST_SEED_9_1, runner.TEST_SHAPES_SEED_9_1, runner.METAMER_SEED_9_1, runner.METAMER_SHAPES_SEED_9_1,
             runner.BOOTSTRAP_SEED_9_1, *runner.SMOKE_SEEDS_9_1.values(), *training.FUSION_SEEDS_9_1,
             training.DROPOUT_SEED_9_1, *training.SMOKE_TRAINING_SEEDS_9_1.values()]
SCANNED = (".py", ".json", ".md", ".txt", ".log", ".full", ".earlier", ".stage7", ".sh")
OWN_FILES = training.OWN_FILES


def find_metamer(kind, limit=400):
    """The first metamer of a rule among the unit-test draws (the familiar square on the 20 px canvas, or held-out
    grammar shapes)."""
    square = familiar_canvas_shapes([shape_mask("square", 15)])[0]
    shapes = grammar_shapes(UNIT_SHAPES, limit // 2 + 1)[0]
    fraction = .40 if kind in ("camera", "double") else .25
    for i in range(limit):
        template = square if i % 2 == 0 else shapes[i // 2]
        pair, _ = metamer_pair(kind, draw_scene(UNIT_SEED, i, CARDINAL_VELOCITIES, fraction), template, i, POSE, CONFIG)
        if pair is not None:
            return pair
    raise AssertionError(f"no {kind} metamer among {limit} unit-test draws")


class InputTests(unittest.TestCase):
    def test_torch_and_numpy_packing_agree(self):
        rng = np.random.default_rng(UNIT_SEED)
        frames = rng.random((3, 12, 64, 64, 3)).astype(np.float32)
        masks = rng.random((3, 12, 64, 64)) > .3
        features = rng.random((3, 12, 64, 64, 3)).astype(np.float32)
        coverage = coverage_map(POSE, CONFIG)
        drawn = [training_presence(rng) for _ in range(3)]
        camera, sonar = np.stack([d[0] for d in drawn]), np.stack([d[1] for d in drawn])
        a, va = pack_inputs(frames, masks, features, coverage, camera, sonar)
        b, vb = pack_tensors(*(torch.from_numpy(x) for x in (frames, masks, features, coverage, camera, sonar)))
        self.assertTrue(np.array_equal(a, b.numpy()))
        self.assertTrue(np.array_equal(va, vb.numpy()))

    def test_missing_encoding(self):
        rng = np.random.default_rng(UNIT_SEED)
        frames = rng.random((12, 64, 64, 3)).astype(np.float32)
        masks = np.ones((12, 64, 64), dtype=bool)
        features = rng.random((12, 64, 64, 3)).astype(np.float32) + .1
        coverage = coverage_map(POSE, CONFIG)
        packed, validity = pack_inputs(frames, masks, features, coverage, *presence("camera_only"))
        self.assertTrue((packed[..., 3:] == 0).all())
        self.assertTrue(np.array_equal(packed[..., :3], frames))
        packed, validity = pack_inputs(frames, masks, features, coverage, *presence("sonar_only"))
        self.assertTrue((packed[..., :3] == 0).all() and not validity.any())
        self.assertTrue(np.array_equal(packed[..., 6], np.broadcast_to(coverage, (12, 64, 64))))
        packed, validity = pack_inputs(frames, masks, features, coverage, *presence("sonar_last3"))
        self.assertTrue((packed[:9, ..., 3:] == 0).all() and (packed[9:, ..., 6] > 0).all())
        self.assertTrue(validity.all())
        # the south pose covers the whole tile, so a present ping always has a positive coverage plane
        self.assertTrue((coverage > 0).all())

    def test_encodings(self):
        self.assertEqual([x.sum() for x in presence("both")], [12, 12])
        self.assertEqual([x.sum() for x in presence("camera_last6")], [6, 12])
        self.assertTrue(presence("camera_last6")[0][6:].all() and not presence("camera_last6")[0][:6].any())
        with self.assertRaises(ValueError):
            presence("sonar_last13")
        names = {d[2] for d in (training_presence(np.random.default_rng(i)) for i in range(400))}
        self.assertEqual(names, {name for name, _ in TRAINING_PATTERNS})
        a = [training_presence(np.random.default_rng(UNIT_SEED))[2] for _ in range(3)]
        self.assertEqual(len(set(a)), 1)    # deterministic per generator state

    def test_fusion_net_is_perception_net_with_an_8_channel_first_layer(self):
        torch.manual_seed(0)
        fusion, base = FusionNet(), PerceptionNet()
        self.assertEqual(fusion.enc1[0].in_channels, CHANNELS)
        shapes = {k: v.shape for k, v in fusion.state_dict().items() if not k.startswith("enc1.0.weight")}
        self.assertEqual(shapes, {k: v.shape for k, v in base.state_dict().items() if not k.startswith("enc1.0.weight")})
        out = fusion(torch.zeros(2, 12, 64, 64, CHANNELS - 1), torch.zeros(2, 12, 64, 64, dtype=torch.bool))
        self.assertEqual(tuple(out.shape), (2, 12, 1, 64, 64))


class MetamerTests(unittest.TestCase):
    """Exact single-sensor metamers (K1, K2) and the leakage control with its positive control (K3)."""

    @classmethod
    def setUpClass(cls):
        cls.pairs = {kind: find_metamer(kind) for kind in ("camera", "sonar", "double")}
        cls.renders = {kind: [runner.render_member(latent) for latent in pair[:2]] for kind, pair in cls.pairs.items()}

    def test_camera_metamers_are_identical_to_the_camera_only(self):
        a, b = self.renders["camera"]
        self.assertTrue(runner.sensor_identical(a, b, "camera", tuple(OPTICAL_CONDITIONS)))
        self.assertFalse(runner.packets_equal(a["sonar"]["standard"], b["sonar"]["standard"]))

    def test_sonar_metamers_are_identical_to_the_sonar_only(self):
        a, b = self.renders["sonar"]
        self.assertTrue(runner.sensor_identical(a, b, "sonar", tuple(ACOUSTIC_CONDITIONS)))
        self.assertFalse(runner.packets_equal(a["camera"]["low"], b["camera"]["low"]))

    def test_double_metamers_are_identical_to_both(self):
        a, b = self.renders["double"]
        self.assertTrue(runner.sensor_identical(a, b, "camera", tuple(OPTICAL_CONDITIONS)))
        self.assertTrue(runner.sensor_identical(a, b, "sonar", tuple(ACOUSTIC_CONDITIONS)))

    def test_packet_comparison_covers_every_public_field(self):
        a, _ = self.renders["sonar"]
        packet = a["sonar"]["standard"]
        from dataclasses import replace
        self.assertTrue(runner.packets_equal(packet, packet))
        self.assertFalse(runner.packets_equal(packet, replace(packet, times=packet.times + 1)))
        self.assertFalse(runner.packets_equal(packet, replace(packet, tile_fraction=packet.tile_fraction * 0)))
        camera = a["camera"]["low"]
        self.assertFalse(runner.packets_equal(camera, replace(camera, masks=~camera.masks)))

    def test_edits_follow_the_rules(self):
        for kind, (a, b, edit) in self.pairs.items():
            size = edit.shape[0]
            template_a = np.asarray(a.occupancy[0][a.states[0].row:a.states[0].row + size,
                                                   a.states[0].col:a.states[0].col + size], dtype=bool)
            self.assertGreaterEqual(int(edit.sum()), MIN_EDIT)
            hidden = always_hidden(a, size)
            if kind == "camera":
                self.assertTrue((edit <= (template_a & hidden)).all())
            else:
                near = dilate(template_a, EDIT_REACH) & ~template_a
                shadowed = always_shadowed(a, size, POSE, CONFIG)
                self.assertTrue((edit <= (near & shadowed)).all())
                self.assertTrue((edit <= (hidden if kind == "double" else ~hidden)).all())
            self.assertEqual([(s.row, s.col) for s in a.states], [(s.row, s.col) for s in b.states])

    def test_first_hits_identical_for_sonar_metamers(self):
        a, b, _ = self.pairs["sonar"]
        directions = fan_geometry(CONFIG, POSE).directions
        for t in range(12):
            self.assertTrue(np.array_equal(first_hits(a.occupancy[t], POSE, directions)[0],
                                           first_hits(b.occupancy[t], POSE, directions)[0]))

    def test_outputs_are_identical_where_the_inputs_cannot_see_the_edit_and_a_leak_is_caught(self):
        torch.manual_seed(0)
        model = FusionNet().eval()
        coverage = coverage_map(POSE, CONFIG)
        a, b = self.renders["camera"]
        (la, lb, _) = self.pairs["camera"]

        def run(member, latent, leaky):
            packed, validity = pack_inputs(member["camera"]["low"].frames, member["camera"]["low"].masks,
                                           member["features"]["standard"], coverage, *presence("camera_only"))
            if leaky:   # POSITIVE CONTROL: smuggle the latent occupancy into the coverage plane
                packed = packed.copy()
                packed[..., 6] = np.asarray(latent.occupancy, dtype=np.float32)
            return predict_fusion(model, packed[None], validity[None], torch.device("cpu"))

        self.assertTrue(np.array_equal(run(a, la, False), run(b, lb, False)))
        self.assertFalse(np.array_equal(run(a, la, True), run(b, lb, True)))


class AcousticArbiterTests(unittest.TestCase):
    def test_the_arbiter_does_not_read_the_privileged_inputs(self):
        device = torch.device("cpu")
        polygons = frozen_polygon_family()
        held_out = optical_7_7c.compositions_shapes({"compositions_shapes_seed": UNIT_SHAPES, "test_scenes": 1})
        _, _, latents = acoustic_scene(UNIT_SEED, 0, polygons, held_out, CONFIG)
        latent = latents["polygons"][0][1]
        rendered = render_test_sequence((latent, {"south": POSE}, {"south": ["standard"]}, CONFIG))
        features = rendered["features"][("south", "standard")]
        coverage = coverage_map(POSE, CONFIG)
        familiar = [load_network(ROOT / p, device)[0] for p, _ in stage_8_2_networks().values()]
        import json
        training_8_4 = json.loads((ROOT / STAGE_8_4_RUN / "training" / "training_protocol_used.json").read_text())
        broad = [load_network(p, device)[0] for p in broad_paths(STAGE_8_4_RUN, training_8_4)]
        from experiments.stage_8_2 import predict_sonar
        fam = [predict_sonar(m, features[None], coverage, device)[0] for m in familiar]
        bro = [predict_sonar(m, features[None], coverage, device)[0] for m in broad]
        reader, alpha = reader_and_alpha()
        calibration = json.loads((ROOT / STAGE_8_4_RUN / "training" / "calibration.json").read_text())
        libs = acoustic_libraries(experience()[0])
        rng = np.random.default_rng(UNIT_SEED)
        placeholder = runner.placeholder_privileged()
        other = ((rng.random((12, 64, 64)), rng.random((12, 64, 64)) > .5, rng.random((12, 64, 64)) > .5,
                  rng.random((12, 64, 64)), rng.random((12, 64, 64))), rng.random((12, 64, 64)))
        outs = [acoustic_condition_predictions(features, fam, bro, reader, alpha, libs, calibration, coverage, POSE,
                                               perfect, oracle, FALLBACK, MIN_COUNT)[0] for perfect, oracle in
                (placeholder, other)]
        for j in (1, 2, 3):
            self.assertTrue(np.array_equal(outs[0][f"arbiter_{j}"], outs[1][f"arbiter_{j}"]))
            self.assertTrue(np.array_equal(outs[0][f"broad_network_{j}"], outs[1][f"broad_network_{j}"]))
        self.assertFalse(np.array_equal(outs[0]["library_perfect_1"], outs[1]["library_perfect_1"]))


class RuleTests(unittest.TestCase):
    def test_rules(self):
        rng = np.random.default_rng(UNIT_SEED)
        po, pa = rng.random(1000), rng.random(1000)
        self.assertTrue(np.allclose(product_rule(po, pa), sigmoid(logit(po) + logit(pa))))
        self.assertTrue(np.allclose(prior_corrected_product(po, np.full(1000, .2), .2), np.clip(po, 1e-6, 1 - 1e-6)))
        self.assertTrue(np.allclose(pooled(po, pa, (1., 0., 0.)), np.clip(po, 1e-6, 1 - 1e-6)))
        camera, sonar = rng.random(1000) > .5, rng.random(1000) > .5
        g = gated(po, pa, camera, sonar, np.full(1000, -1.))
        self.assertTrue(np.array_equal(g, np.where(camera, po, np.where(sonar, pa, -1.))))
        truth = rng.random(1000) > .5
        best = oracle_select(po, pa, truth)
        self.assertTrue((((best - truth) ** 2) <= np.minimum((po - truth) ** 2, (pa - truth) ** 2) + 1e-15).all())

    def test_pooling_fit_recovers_known_weights(self):
        rng = np.random.default_rng(UNIT_SEED)
        po, pa = rng.random(200000), rng.random(200000)
        truth = rng.random(200000) < sigmoid(.7 * logit(po) + .4 * logit(pa) - .3)
        w = fit_pooling(po, pa, truth)
        self.assertTrue(np.allclose(w, (.7, .4, -.3), atol=.03))

    def test_ece(self):
        p = np.array([.05, .05, .95, .95])
        y = np.array([0, 0, 1, 1])
        sums = calibration_sums(p, y, np.ones(4, dtype=bool))
        self.assertAlmostEqual(expected_calibration_error(sums), .05)
        self.assertTrue(np.isnan(expected_calibration_error(np.zeros((10, 3)))))


class RunnerTests(unittest.TestCase):
    def test_contrasts_are_well_formed(self):
        regions = runner.regions_with_classes()
        ids = [c["id"] for c in runner.CONTRASTS]
        self.assertEqual(len(ids), len(set(ids)))
        for c in runner.CONTRASTS:
            self.assertEqual(len(c["terms"]), len(c["coefficients"]))
            for t in c["terms"]:
                cell = (t["system"], t["optical"], t["acoustic"])
                self.assertIn(cell, runner.LAST_INDEX if t["frame"] == "last" else runner.CELL_INDEX)
                self.assertIn(t["region"], regions)
                self.assertTrue(t["family"] is None or t["family"] in FAMILIES)
        self.assertEqual(list(runner.VERDICT_RULES), [c["id"] for c in runner.CONTRASTS[:4]])

    def test_camera_not_yet_region(self):
        regions = runner.regions_with_classes()
        expected = set(runner_8_5.region_bins(["not_yet"], ["now"]) + runner_8_5.region_bins(["not_yet"], ["before"])
                       + runner_8_5.region_bins(["not_yet"], ["not_yet"]))
        self.assertEqual(set(regions["camera_not_yet"]), expected)
        self.assertTrue(set(regions["new_information"]) <= expected and set(regions["prior_only"]) <= expected)

    def test_thin_contrasts_get_no_verdict(self):
        contrasts = [{"id": cid, "low": -1., "high": -.5, "scenes_with_pixels": 9, "bootstrap_replicates_defined": 1.}
                     for cid in runner.VERDICT_RULES]
        self.assertEqual(set(runner.verdicts(contrasts).values()), {"undefined"})
        contrasts = [dict(c, scenes_with_pixels=10) for c in contrasts]
        self.assertEqual(runner.verdicts(contrasts)["U1_fusion_vs_camera_only"], "both sensors better")

    def test_ratio_of_sums_with_empty_scenes(self):
        raw = {"counts": np.zeros((3, len(FAMILIES), 2, runner.BINS)),
               "sse": np.zeros((3, len(FAMILIES), 2, len(runner.CELLS), runner.BINS))}
        box = runner.regions_with_classes()["box"]
        raw["counts"][0, 0, 0, box[0]] = 10
        raw["sse"][0, 0, 0, runner.CELL_INDEX[("fusion", "low", "standard")], box[0]] = 2.
        raw["counts"][2, 1, 1, box[1]] = 30
        raw["sse"][2, 1, 1, runner.CELL_INDEX[("fusion", "low", "standard")], box[1]] = 3.
        spec = {"terms": [runner._n("fusion", "box")], "coefficients": [1.]}
        self.assertAlmostEqual(runner.combination(raw, spec, runner.regions_with_classes()), 5. / 40.)

    def test_partner_sequences_share_the_draw(self):
        polygons = frozen_polygon_family()
        held_out = optical_7_7c.compositions_shapes({"compositions_shapes_seed": UNIT_SHAPES, "test_scenes": 1})
        _, _, latents = acoustic_scene(UNIT_SEED, 0, polygons, held_out, CONFIG)
        for family in FAMILIES:
            (_, a), (_, b) = latents[family]
            self.assertTrue(np.array_equal(a.masks, b.masks))
            self.assertEqual(a.noise_seed, b.noise_seed)
            self.assertEqual([(s.row, s.col) for s in a.states], [(s.row, s.col) for s in b.states])
            self.assertFalse(np.array_equal(a.occupancy, b.occupancy))
        sequences = [(f, s, latent) for f in FAMILIES for s, (_, latent) in enumerate(latents[f])]
        self.assertEqual(runner.partner_index(sequences), [i ^ 1 for i in range(len(sequences))])
        with self.assertRaises(AssertionError):     # positive control: a wrong pairing is caught
            runner.partner_index(sequences[1:] + sequences[:1])


class SettingsTests(unittest.TestCase):
    def test_pilot_and_test_settings_differ_only_in_mode_fields(self):
        pilot = runner.mode_settings("pilot")
        record = {"run": runner.PILOT_RUN, "pilot_json_sha256": "0" * 64, "artifact_manifest_sha256": "0" * 64,
                  "recommended_test_scenes": 144, "pooling_weights": [.8, .6, .3]}
        test = runner.mode_settings("test", record)
        self.assertEqual(runner.settings_mismatch(test, pilot), [])
        self.assertNotEqual(test["metamer_pairs"], pilot["metamer_pairs"])
        self.assertEqual(runner.settings_mismatch(dict(test, metamers={}), pilot), ["metamers"])   # positive control
        with self.assertRaises(ValueError):
            runner.mode_settings("test")

    def test_the_training_code_is_pinned(self):
        runner.check_training_code()
        self.assertIn("experiments/stage_9_1_train.py", runner.ANALYSIS_CODE)

    def test_the_precision_rule_needs_a_defined_pilot_verdict(self):
        def details(scenes_with_pixels, defined=1.):
            return {cid: {"estimate": -.05, "half_width": .001, "scenes_with_pixels": scenes_with_pixels, "scenes": 24,
                          "bootstrap_replicates_defined": defined} for cid in runner.PRIMARY}
        # 46 s per scene: 48, 96 and 144 scenes are within the 120-minute cap
        self.assertEqual(runner.choose_scene_count(details(10), 24, 46.)[0], 48)
        self.assertEqual(runner.choose_scene_count(details(1), 24, 46.)[0], 144)        # degenerate: falls through
        self.assertEqual(runner.choose_scene_count(details(10, .9), 24, 46.)[0], 144)
        thin = details(10)
        thin["U3_sonar_shape_evidence"]["scenes_with_pixels"] = 9
        self.assertEqual(runner.choose_scene_count(thin, 24, 46.)[0], 144)


class WiringTests(unittest.TestCase):
    """The per-sequence wiring of a real unit-test scene. FusionNet and the public rules read no evaluator-only input,
    while the PRIVILEGED rules do (the positive control). The partner and cross-scene mappings are also checked."""

    @classmethod
    def setUpClass(cls):
        from multiprocessing import get_context
        from experiments.stage_7_2 import pick_device
        cls.settings = runner.mode_settings("smoke")
        cls.settings.update(test_seed=UNIT_SEED, compositions_shapes_seed=UNIT_SHAPES, test_scenes=2)
        cls.pool = get_context("spawn").Pool(4)
        cls.context = runner.evaluation_context(cls.settings, cls.pool, pick_device())
        cls.data = runner.scene_data(cls.settings, 0, cls.context)
        cls.fusion_out = runner.fusion_outputs(cls.data, cls.context)

    @classmethod
    def tearDownClass(cls):
        cls.pool.close()
        cls.pool.join()

    def test_public_outputs_ignore_the_evaluator_only_inputs(self):
        from experiments.stage_8_1 import perturbed_fields
        from src.underwater_sonar_perception import LIT, OBSERVED
        perturbed = dict(self.data)
        perturbed["rendered"] = [dict(r, regions={k: np.roll(v, 7, axis=-1) for k, v in r["regions"].items()},
                                      outcomes={k: v[::-1].copy() for k, v in r["outcomes"].items()})
                                 for r in self.data["rendered"]]
        perturbed["sequences"] = [(f, s, perturbed_fields(latent)) for f, s, latent in self.data["sequences"]]
        again = runner.fusion_outputs(perturbed, self.context)
        for cell in self.fusion_out:
            self.assertTrue(np.array_equal(self.fusion_out[cell], again[cell]), cell)
        for n in (0, 9):
            a = runner.public_outputs(n, self.data, self.fusion_out, self.context, self.settings)
            b = runner.public_outputs(n, perturbed, again, self.context, self.settings)
            self.assertEqual(set(a), set(runner.CELLS) - {(r, *runner.NOMINAL) for r in runner.PRIVILEGED})
            for cell in a:
                self.assertTrue(np.array_equal(a[cell], b[cell]), cell)
            validity = self.data["keep"]["masks"][self.data["key"][n][runner.OPTICAL.index("low")]]
            truth = np.asarray(self.data["sequences"][n][2].occupancy, dtype=bool)
            codes = self.data["rendered"][n]["regions"]["south"]
            evidence = (codes == OBSERVED) | (codes == LIT)
            p1 = runner.privileged_outputs(a, validity, truth, evidence)
            p2 = runner.privileged_outputs(a, validity, ~truth, ~evidence)
            for cell in p1:       # positive control: the PRIVILEGED cells do read the truth
                self.assertFalse(np.array_equal(p1[cell], p2[cell]), cell)

    def test_the_pilot_pooling_rows_regenerate_and_slice_back(self):
        first = runner.scene_evaluation(self.settings, 0, self.context, collect_pooling=True)[3]
        second = runner.scene_evaluation(self.settings, 0, self.context, collect_pooling=True)[3]
        self.assertEqual(first.ndim, 2)
        self.assertEqual(first.shape[1], 3)
        self.assertGreater(len(first), 0)
        self.assertTrue(np.array_equal(first, second))
        self.assertTrue(set(np.unique(first[:, 2])) <= {0., 1.})
        saved = np.concatenate([first, second[::-1]])           # two "scenes" in the saved layout
        offsets = np.concatenate([[0], np.cumsum([len(first), len(second)])])
        self.assertTrue(np.array_equal(saved[offsets[0]:offsets[1]], first))
        n = 0
        outputs = runner.public_outputs(n, self.data, self.fusion_out, self.context, self.settings)
        truth = np.asarray(self.data["sequences"][n][2].occupancy, dtype=bool)
        latent = self.data["sequences"][n][2]
        f, s = 0, 0
        from src.underwater_memory import pixel_categories
        from src.underwater_sonar_perception import LIT, OBSERVED
        codes = self.data["rendered"][n]["regions"]["south"]
        sonar = runner.temporal(pixel_categories(np.array([[st.row, st.col] for st in latent.states]),
                                                 self.data["families"][FAMILIES[f]][1], (codes == OBSERVED) | (codes == LIT),
                                                 runner.DILATION))
        bins = runner.bin_index(runner.temporal(self.data["keep"]["categories"][(f, s)]), sonar, truth,
                                self.context["bands"][None])
        box = np.isin(bins, runner.regions_with_classes()["box"])
        rows = np.concatenate(runner.pooling_rows(outputs, truth, box))
        self.assertTrue(np.array_equal(rows, first[:len(rows)]))   # sequence 0's rows open the scene's block

    def test_partner_and_cross_scene_mappings(self):
        groups = runner.fusion_groups(self.data, self.context)
        matched = groups[("fusion", "low", "standard")][0]
        partner_sonar = groups[("fusion_partner_sonar", "low", "standard")][0]
        partner_camera = groups[("fusion_partner_camera", "low", "standard")][0]
        cross_sonar = groups[("fusion_cross_sonar", "low", "standard")][0]
        cross_camera = groups[("fusion_cross_camera", "low", "standard")][0]
        polygons = frozen_polygon_family()
        _, _, latents = acoustic_scene(UNIT_SEED, 1, polygons, self.context["held_out"], CONFIG)
        next_latents = [latent for f in FAMILIES for _, latent in latents[f]]
        opt_settings = {k: self.settings[k] for k in ("test_seed", "compositions_shapes_seed", "test_scenes")}
        keys, _, _, frames, masks, _, _, _, _ = optical_7_7c.scene_arrays(opt_settings, 1, polygons,
                                                                          self.context["held_out"])
        for i in range(len(matched)):
            j = i ^ 1
            self.assertTrue(np.array_equal(partner_sonar[i][..., :3], matched[i][..., :3]))
            self.assertTrue(np.array_equal(partner_sonar[i][..., 3:], matched[j][..., 3:]))
            self.assertTrue(np.array_equal(partner_camera[i][..., :3], matched[j][..., :3]))
            self.assertTrue(np.array_equal(partner_camera[i][..., 3:], matched[i][..., 3:]))
            self.assertTrue(np.array_equal(cross_sonar[i][..., :3], matched[i][..., :3]))
            self.assertTrue(np.array_equal(cross_camera[i][..., 3:], matched[i][..., 3:]))
        for i in (0, 5, 15):    # the next scene's sequence in the same slot
            f, s = divmod(i, 2)
            rendered = render_test_sequence((next_latents[i], {"south": POSE}, {"south": ["standard"]}, CONFIG))
            self.assertTrue(np.array_equal(cross_sonar[i][..., 3:6], rendered["features"][("south", "standard")]))
            self.assertTrue(np.array_equal(cross_camera[i][..., :3], frames[keys.index((f, s, 1))]))


class TrainingDataTests(unittest.TestCase):
    def test_joint_episodes_are_the_stage_8_4_sonar_and_the_v2_camera(self):
        shapes = experience()[0][:2]
        for i in range(2):
            frames, masks, features, occupancy, regions, condition, positions = training.joint_episode_task(
                (UNIT_SEED, i, shapes[i]))
            f, o, r, c, p = render_grammar_episode(UNIT_SEED, i, shapes[i])
            self.assertTrue(np.array_equal(features, f) and np.array_equal(occupancy, o) and np.array_equal(regions, r))
            packet = render_sensor_v2(grammar_episode(UNIT_SEED, i, shapes[i]), training_optics(UNIT_SEED, i))
            self.assertTrue(np.array_equal(frames, packet.frames) and np.array_equal(masks, packet.masks))
        reference = grammar_dataset_v2(UNIT_SEED, shapes)
        self.assertTrue(np.array_equal(reference["frames"][1], frames))   # the label does not reach the camera


class SeedTests(unittest.TestCase):
    def test_src_modules_hold_no_seed_literal(self):
        for name in ("underwater_fusion.py", "underwater_fusion_kit.py"):
            for line in (ROOT / "src" / name).read_text().splitlines():
                if re.search("seed", line, re.I):
                    self.assertIsNone(re.search(r"(?<![\w.])\d{5,7}(?![\w.])", line), line)

    def test_earlier_seed_set_covers_stage_8_5(self):
        self.assertTrue(STAGE_8_5_SEEDS <= EARLIER_SEEDS)
        self.assertTrue(set(EARLIER_THAN_8_5) <= EARLIER_SEEDS)

    def test_new_seeds_are_fresh(self):
        self.assertEqual(len(NEW_SEEDS), len(set(NEW_SEEDS)))
        self.assertTrue(set(NEW_SEEDS).isdisjoint(EARLIER_SEEDS))
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in NEW_SEEDS) + r")\b")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                if (path.is_file() and path.suffix in SCANNED and "__pycache__" not in path.parts
                        and not name.startswith(OWN_FILES)):
                    if pattern.search(path.read_text(errors="ignore")):
                        hits.append(name)
        self.assertEqual(hits, [])

    def test_no_earlier_seed_inside_identifiers_of_stage_9_1_files(self):
        # Stricter than the word-boundary scan: digit boundaries, so instance names such as hybrid_s<seed> are caught.
        # Only pinned checkpoint file names (<kind>_seed<seed>.pt) may carry an earlier seed. Two kinds of file are
        # skipped by design: the protected snapshot, which lists the earlier files' names and digests, and the chained
        # final-checks logs of the earlier stages (research/stage_9_1/<log>.earlier*), which are those frozen scripts'
        # verbatim output. SHA-256 digests (full, or 8 hex characters and an ellipsis) are removed first.
        pattern = re.compile(r"(?<!\d)(" + "|".join(str(s) for s in sorted(EARLIER_SEEDS)) + r")(?!\d)")
        allowed = re.compile(r"[A-Za-z_]*seed\d+\.pt|\b[0-9a-f]{16,}\b|\b[0-9a-f]{8}…")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                earlier_log = name.startswith("research/stage_9_1/") and ".log.earlier" in name
                if (path.is_file() and path.suffix in SCANNED and "__pycache__" not in path.parts
                        and name.startswith(OWN_FILES) and path != training.MANIFEST and not earlier_log):
                    if pattern.search(allowed.sub("", path.read_text(errors="ignore"))):
                        hits.append(name)
        self.assertEqual(hits, [])

    def test_no_earlier_seed_literal_in_stage_9_1_files(self):
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in sorted(EARLIER_SEEDS)) + r")\b")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                if (path.is_file() and path.suffix in SCANNED and "__pycache__" not in path.parts
                        and name.startswith(OWN_FILES) and path != training.MANIFEST):
                    if pattern.search(path.read_text(errors="ignore")):
                        hits.append(name)
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
