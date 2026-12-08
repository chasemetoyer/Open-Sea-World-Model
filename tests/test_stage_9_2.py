"""Stage 9.2 unit tests: SharedLatentNet and its encodings (K5), the loss masking, blind-encoding identity with a leak
positive control (K4), the two-way metamer edits (K1, K2), the PRIVILEGED noise floor (K7), the statistics of L1-L5
(the pair-level L3 trial with a positive control for what the partners share), the runner's summary helpers (undefined
trials, masks, the model-free constant predictor, the NaN-safe replay check, the pilot rule), the runner's wiring (K3:
every network output, on the scene path and the metamer path, reads public inputs only, with leaky positive controls;
the partner and cross-scene mappings), and the seed scans.

Only unit-test seeds are used: SMOKE_SEEDS_9_2 "unit_tests" and "unit_test_shapes". No test scene of the study is
generated here.
"""
from dataclasses import replace
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import experiments.stage_9_1 as runner_9_1
import experiments.stage_9_2 as runner
import experiments.stage_9_2_train as training
from src.underwater_benchmark import CARDINAL_VELOCITIES, draw_scene
from src.underwater_environment import CONDITIONS as OPTICAL_CONDITIONS, shape_mask
from src.underwater_fusion import pack_inputs, pack_tensors
from src.underwater_fusion_kit import EDIT_REACH, MIN_EDIT, always_hidden, always_shadowed, dilate
from src.underwater_grammar import familiar_canvas_shapes, grammar_shapes
from src.underwater_multimodal import SONAR_POSES
import src.underwater_shared_latent as shared_module
from src.underwater_shared_latent import (
    LOSS_TERMS, SELECTION_ENCODINGS, TRAINING_PATTERNS, SharedLatentNet, initial_state, loss_scales, predict_shared,
    presence, present_flags, selected_epoch, selection_value, shared_loss, state_digest, term_sums, train_shared,
    training_presence,
)
from src.underwater_shared_latent_kit import (
    EDIT_SIGNS, FLOOR_CORRECTION, FLOOR_DRAWS, FOOTPRINT_CODES, acoustic_footprint, agreement_trials, always_behind,
    auroc, flag_qualifiers, flag_scores, floor_noise_seeds, masked_brier, masked_sse, noise_floor_features,
    pair_choice, pair_trials, similarity, two_choice, two_way_pair, unit_frames,
)
from src.underwater_sonar import ACOUSTIC_CONDITIONS, SonarConfig, fan_geometry, first_hits, render_sonar
from src.underwater_sonar_perception import LIT, OUTSIDE, coverage_map, sonar_features
from tests.test_stage_9_1 import EARLIER_SEEDS as EARLIER_THAN_9_1, NEW_SEEDS as STAGE_9_1_SEEDS

UNIT_SEED, UNIT_SHAPES = runner.SMOKE_SEEDS_9_2["unit_tests"], runner.SMOKE_SEEDS_9_2["unit_test_shapes"]
CONFIG = SonarConfig()
POSE = SONAR_POSES["south"]
EARLIER_SEEDS = set(EARLIER_THAN_9_1) | set(STAGE_9_1_SEEDS)
NEW_SEEDS = [runner.TEST_SEED_9_2, runner.TEST_SHAPES_SEED_9_2, runner.METAMER_SEED_9_2, runner.METAMER_SHAPES_SEED_9_2,
             runner.FLOOR_SEED_9_2, runner.BOOTSTRAP_SEED_9_2, *runner.SMOKE_SEEDS_9_2.values(),
             *training.SHARED_SEEDS_9_2, training.DROPOUT_SEED_9_2, *training.SMOKE_TRAINING_SEEDS_9_2.values()]
SCANNED = (".py", ".json", ".md", ".txt", ".log", ".full", ".earlier", ".stage7", ".sh")
OWN_FILES = training.OWN_FILES
COVERAGE = coverage_map(POSE, CONFIG)


def find_pair(kind, direction, limit=400):
    """The first metamer of a rule and direction among the unit-test draws (the familiar square on the 20 px canvas, or
    held-out grammar shapes)."""
    square = familiar_canvas_shapes([shape_mask("square", 15)])[0]
    shapes = grammar_shapes(UNIT_SHAPES, limit // 2 + 1)[0]
    fraction = .40 if kind in ("camera", "double") else .25
    for i in range(limit):
        template = square if i % 2 == 0 else shapes[i // 2]
        draw = draw_scene(UNIT_SEED, i, CARDINAL_VELOCITIES, fraction)
        pair, _ = two_way_pair(kind, direction, draw, template, i, POSE, CONFIG)
        if pair is not None:
            return pair
    raise AssertionError(f"no {kind} metamer in direction {direction} among {limit} unit-test draws")


def random_inputs(rng, n=2):
    frames = rng.random((n, 12, 64, 64, 3)).astype(np.float32)
    masks = rng.random((n, 12, 64, 64)) > .3
    features = (rng.random((n, 12, 64, 64, 3)) + .1).astype(np.float32)
    return frames, masks, features


def run_model(model, packed, validity):
    return predict_shared(model, packed, validity, torch.device("cpu"))


class EncodingTests(unittest.TestCase):
    """K5: the reveal and `none` encodings are exact, and presence is read from the public inputs."""

    def test_encodings(self):
        self.assertEqual([x.sum() for x in presence("both")], [12, 12])
        self.assertEqual([x.sum() for x in presence("none")], [0, 0])
        camera, sonar = presence("sonar_first3")
        self.assertTrue(camera.all() and sonar[:3].all() and not sonar[3:].any())
        camera, sonar = presence("camera_first6")
        self.assertTrue(sonar.all() and camera[:6].all() and not camera[6:].any())
        self.assertEqual([x.sum() for x in presence("sonar_first0")], [12, 0])
        self.assertEqual([x.sum() for x in presence("camera_first12")], [12, 12])
        for bad in ("sonar_first13", "camera_last3", "sonar"):
            with self.assertRaises(ValueError):
                presence(bad)

    def test_training_patterns(self):
        names = {training_presence(np.random.default_rng(i))[2] for i in range(600)}
        self.assertEqual(names, {name for name, _ in TRAINING_PATTERNS})
        self.assertAlmostEqual(sum(p for _, p in TRAINING_PATTERNS), 1.)
        a = [training_presence(np.random.default_rng(UNIT_SEED))[:2] for _ in range(2)]
        self.assertTrue(all(np.array_equal(x, y) for x, y in zip(a[0], a[1])))

    def test_presence_is_read_from_the_inputs(self):
        rng = np.random.default_rng(UNIT_SEED)
        frames, masks, features = random_inputs(rng, 1)
        for name in ("both", "none", "sonar_first3", "camera_first6", "camera_only", "sonar_only"):
            camera, sonar = presence(name)
            packed, validity = pack_inputs(frames, masks, features, COVERAGE, camera[None], sonar[None])
            c, s = present_flags(torch.from_numpy(packed), torch.from_numpy(validity))
            self.assertTrue(np.array_equal(c.numpy()[0], camera) and np.array_equal(s.numpy()[0], sonar), name)
        self.assertTrue((COVERAGE > 0).all())

    def test_numpy_and_torch_packing_agree_on_the_new_encodings(self):
        rng = np.random.default_rng(UNIT_SEED)
        frames, masks, features = random_inputs(rng)
        for name in ("none", "sonar_first1", "camera_first3"):
            camera, sonar = (np.broadcast_to(x, (2, 12)).copy() for x in presence(name))
            a, va = pack_inputs(frames, masks, features, COVERAGE, camera, sonar)
            b, vb = pack_tensors(*(torch.from_numpy(x) for x in (frames, masks, features, COVERAGE, camera, sonar)))
            self.assertTrue(np.array_equal(a, b.numpy()) and np.array_equal(va, vb.numpy()), name)


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.manual_seed(0)
        cls.model = SharedLatentNet().eval()
        rng = np.random.default_rng(UNIT_SEED)
        cls.frames, cls.masks, cls.features = random_inputs(rng)

    def pack(self, name, frames=None, features=None):
        camera, sonar = (np.broadcast_to(x, (2, 12)).copy() for x in presence(name))
        return pack_inputs(self.frames if frames is None else frames, self.masks,
                           self.features if features is None else features, COVERAGE, camera, sonar)

    def test_shapes(self):
        out = run_model(self.model, *self.pack("both"))
        self.assertEqual(out["occupancy"].shape, (2, 12, 64, 64))
        self.assertEqual(out["camera"].shape, (2, 12, 64, 64, 3))
        self.assertEqual(out["sonar"].shape, (2, 12, 64, 64, 3))
        self.assertEqual(out["states"].shape, (2, 12, 64, 8, 8))

    def test_an_absent_sensor_is_ignored_even_if_its_data_were_not_zeroed(self):
        packed, validity = self.pack("camera_only")
        smuggled = packed.copy()
        smuggled[..., 3:6] = self.features      # sonar data without coverage: the presence flag says absent
        a, b = run_model(self.model, packed, validity), run_model(self.model, smuggled, validity)
        for key in a:
            self.assertTrue(np.array_equal(a[key], b[key]), key)
        packed, validity = self.pack("sonar_only")
        smuggled = packed.copy()
        smuggled[..., :3] = self.frames         # RGB without a valid pixel: the presence flag says absent
        a, b = run_model(self.model, packed, validity), run_model(self.model, smuggled, validity)
        for key in a:
            self.assertTrue(np.array_equal(a[key], b[key]), key)

    def test_one_sensor_present_gives_that_sensors_encoding(self):
        packed, validity = self.pack("camera_only")
        x = torch.from_numpy(packed).flatten(0, 1).permute(0, 3, 1, 2)
        m = torch.from_numpy(validity).flatten(0, 1).unsqueeze(1).float()
        with torch.no_grad():
            codes = self.model.camera_encoder(torch.cat([x[:, 0:3], m], 1))[-1].unflatten(0, (2, 12))
            memory, states = torch.zeros_like(codes[:, 0]), []
            for t in range(12):
                memory = self.model.memory(codes[:, t], memory)
                states.append(memory)
        expected = torch.stack(states, 1).numpy()
        self.assertTrue(np.allclose(run_model(self.model, packed, validity)["states"], expected, atol=1e-6))

    def test_the_sensor_decoder_reads_only_the_shared_state(self):
        packed, validity = self.pack("both")
        out = run_model(self.model, packed, validity)
        h = torch.from_numpy(out["states"]).flatten(0, 1)
        up = torch.nn.functional.interpolate
        with torch.no_grad():
            g = self.model.sensor3(up(h, scale_factor=2))
            g = self.model.sensor2(up(g, scale_factor=2))
            g = self.model.sensor1(up(g, scale_factor=2))
            sensors = torch.sigmoid(self.model.sensor_head(g)).unflatten(0, (2, 12)).permute(0, 1, 3, 4, 2).numpy()
        self.assertTrue(np.allclose(sensors[..., :3], out["camera"], atol=1e-6))
        self.assertTrue(np.allclose(sensors[..., 3:], out["sonar"], atol=1e-6))

    def test_initial_weights_depend_only_on_the_seed(self):
        a = state_digest(initial_state(UNIT_SEED))
        torch.manual_seed(12345)
        torch.rand(7)
        self.assertEqual(state_digest(initial_state(UNIT_SEED)), a)
        self.assertNotEqual(state_digest(initial_state(UNIT_SEED + 1)), a)


class LossTests(unittest.TestCase):
    def test_sensor_terms_count_only_withheld_frames_on_observed_pixels(self):
        torch.manual_seed(0)
        model = SharedLatentNet().eval()
        rng = np.random.default_rng(UNIT_SEED)
        frames, masks, features = random_inputs(rng, 1)
        camera = np.ones((1, 12), dtype=bool)
        camera[0, 6:] = False
        sonar = np.zeros((1, 12), dtype=bool)
        sonar[0, :4] = True
        t = {k: torch.from_numpy(v) for k, v in dict(frames=frames, masks=masks, features=features, camera=camera,
                                                         sonar=sonar).items()}
        coverage = torch.from_numpy(COVERAGE)
        packed, validity = pack_tensors(t["frames"], t["masks"], t["features"], coverage, t["camera"], t["sonar"])
        target = torch.from_numpy(rng.random((1, 12, 64, 64)) > .8).float()
        with torch.no_grad():
            sums = term_sums(model(packed, validity), target, t["frames"], t["masks"], t["features"], coverage > 0,
                             t["camera"], t["sonar"])
        self.assertEqual(float(sums["camera"][1]), 3. * masks[0, 6:].sum())
        self.assertEqual(float(sums["sonar"][1]), 3. * 8 * (COVERAGE > 0).sum())
        self.assertEqual(float(sums["occupancy"][1]), 12 * 64 * 64)
        with torch.no_grad():   # every sensor present: the sensor terms vanish
            both = torch.ones(1, 12, dtype=torch.bool)
            packed, validity = pack_tensors(t["frames"], t["masks"], t["features"], coverage, both, both)
            sums = term_sums(model(packed, validity), target, t["frames"], t["masks"], t["features"], coverage > 0,
                             both, both)
        self.assertEqual(float(sums["camera"][1]) + float(sums["sonar"][1]), 0.)
        scales = {name: 1. for name in LOSS_TERMS}
        self.assertAlmostEqual(float(shared_loss(sums, scales)), float(sums["occupancy"][0]) / (12 * 64 * 64), places=5)

    def test_loss_scales_are_the_training_mean_predictor_losses(self):
        rng = np.random.default_rng(UNIT_SEED)
        frames, masks, features = random_inputs(rng, 3)
        occupancy = rng.random((3, 12, 64, 64)) > .85
        scales = loss_scales(occupancy, frames, masks, features, COVERAGE, chunk=2)
        p = occupancy.mean()
        self.assertAlmostEqual(scales["occupancy"], -(p * np.log(p) + (1 - p) * np.log(1 - p)), places=12)
        rgb = frames[masks].astype(np.float64)
        self.assertAlmostEqual(scales["camera"], float(rgb.var(0).mean()), places=10)
        sonar = features.astype(np.float64).reshape(-1, 3)
        self.assertAlmostEqual(scales["sonar"], float(sonar.var(0).mean()), places=10)


class SelectionTests(unittest.TestCase):
    """Epoch selection: a non-finite objective never wins, ties go to the earliest epoch, training fails if no epoch is
    finite, and the collect and verify checks catch a selection that does not replay from the history."""

    @staticmethod
    def history(values):
        return [{"epoch": i + 1, "validation": {"objective_mean": v, "both": {"objective": v}}}
                for i, v in enumerate(values)]

    def test_selected_epoch_skips_non_finite_and_takes_the_earliest_tie(self):
        self.assertEqual(selected_epoch(self.history([np.nan, 2., 2., 3.])), 2)
        self.assertEqual(selected_epoch(self.history([np.inf, np.nan, 5.])), 3)
        self.assertEqual(selected_epoch(self.history([1., np.nan, 1.])), 1)
        self.assertEqual(selection_value({"objective_mean": np.nan}), float("inf"))

    def test_selection_problems_catch_a_selection_that_does_not_replay(self):
        history = self.history([3., 1., 2.])
        good = {"history": history, "selected_epoch": 2, "selected_validation": history[1]["validation"]}
        self.assertEqual(training.selection_problems(good, 3), [])
        self.assertTrue(training.selection_problems(dict(good, selected_epoch=3), 3))
        self.assertTrue(training.selection_problems(dict(good, selected_validation=history[2]["validation"]), 3))
        self.assertTrue(training.selection_problems(good, 4))
        nan = self.history([np.nan, np.nan])
        self.assertTrue(training.selection_problems(
            {"history": nan, "selected_epoch": 1, "selected_validation": nan[0]["validation"]}, 2))

    def test_training_fails_if_no_epoch_is_finite(self):
        rng = np.random.default_rng(UNIT_SEED)
        frames, masks, features = random_inputs(rng, 2)
        data = {"frames": frames, "masks": masks, "features": features,
                "occupancy": rng.random((2, 12, 64, 64)) > .8}
        settings = training.training_settings(True, {name: 1. for name in LOSS_TERMS})
        settings["training"].update(epochs=2, batch_size=2)
        nan_scores = {name: {"objective": np.nan, "box_brier": np.nan} for name in SELECTION_ENCODINGS}
        original = shared_module.validation_scores
        shared_module.validation_scores = lambda *args, **kwargs: dict(nan_scores, objective_mean=np.nan)
        try:
            with self.assertRaises(FloatingPointError):
                train_shared(UNIT_SEED, data, data, None, settings, COVERAGE, torch.device("cpu"), log=lambda m: None)
        finally:
            shared_module.validation_scores = original


class MetamerTests(unittest.TestCase):
    """The two-way edits (K1, K2), the blind encoding's identity on exact metamers (K4), and the leakage control with
    its positive control (K3)."""

    @classmethod
    def setUpClass(cls):
        cls.pairs = {(kind, d): find_pair(kind, d) for kind in ("camera", "sonar") for d in (0, 1)}
        cls.pairs[("double", 0)] = find_pair("double", 0)
        cls.renders = {key: [runner_9_1.render_member(latent) for latent in pair[:2]] for key, pair in cls.pairs.items()}

    def test_k1_k2_blind_sensor_identical_and_the_other_differs(self):
        for (kind, d), (a, b) in self.renders.items():
            camera_same = runner_9_1.sensor_identical(a, b, "camera", tuple(OPTICAL_CONDITIONS))
            sonar_same = runner_9_1.sensor_identical(a, b, "sonar", tuple(ACOUSTIC_CONDITIONS))
            self.assertEqual((camera_same, sonar_same),
                             {"camera": (True, False), "sonar": (False, True), "double": (True, True)}[kind], (kind, d))

    def test_reverse_edits_follow_the_rules(self):
        for (kind, d), (a, b, edit) in self.pairs.items():
            size = edit.shape[0]
            window = lambda latent: np.asarray(latent.occupancy[0][latent.states[0].row:latent.states[0].row + size,
                                                                   latent.states[0].col:latent.states[0].col + size],
                                               dtype=bool)
            ta, tb = window(a), window(b)
            self.assertGreaterEqual(int(edit.sum()), MIN_EDIT)
            self.assertTrue(np.array_equal(ta ^ tb, edit))
            sign = EDIT_SIGNS[(kind, d)]
            self.assertTrue(np.array_equal(tb, ta | edit) if sign == "add" else np.array_equal(tb, ta & ~edit))
            self.assertEqual([(s.row, s.col) for s in a.states], [(s.row, s.col) for s in b.states])
            hidden = always_hidden(a, size)
            if (kind, d) == ("camera", 1):
                near = dilate(ta, EDIT_REACH) & ~ta
                self.assertTrue((edit <= (near & hidden & ~always_shadowed(a, size, POSE, CONFIG))).all())
            if (kind, d) == ("sonar", 1):
                self.assertTrue((edit <= (ta & always_behind(a, size, POSE, CONFIG) & ~hidden)).all())

    def test_the_directions_reverse_the_size_of_the_edited_member(self):
        for (kind, d), (a, b, _) in self.pairs.items():
            larger = np.asarray(b.occupancy).sum() > np.asarray(a.occupancy).sum()
            self.assertEqual(larger, EDIT_SIGNS[(kind, d)] == "add", (kind, d))
        self.assertEqual({EDIT_SIGNS[("camera", 0)], EDIT_SIGNS[("camera", 1)]}, {"add", "erase"})
        self.assertEqual({EDIT_SIGNS[("sonar", 0)], EDIT_SIGNS[("sonar", 1)]}, {"add", "erase"})

    def test_first_hits_identical_for_sonar_erasures(self):
        a, b, _ = self.pairs[("sonar", 1)]
        directions = fan_geometry(CONFIG, POSE).directions
        for t in range(12):
            self.assertTrue(np.array_equal(first_hits(a.occupancy[t], POSE, directions)[0],
                                           first_hits(b.occupancy[t], POSE, directions)[0]))

    def test_k4_blind_outputs_identical_and_a_leak_is_caught(self):
        torch.manual_seed(0)
        model = SharedLatentNet().eval()
        blind = {"camera": "camera_only", "sonar": "sonar_only", "double": "both"}

        def run(member, latent, encoding, leaky):
            packed, validity = pack_inputs(member["camera"]["low"].frames, member["camera"]["low"].masks,
                                           member["features"]["standard"], COVERAGE, *presence(encoding))
            if leaky:   # POSITIVE CONTROL: smuggle the latent occupancy into a plane of a present sensor
                packed = packed.copy()
                packed[..., 0 if encoding == "camera_only" else 6] += np.asarray(latent.occupancy, dtype=np.float32)
            return run_model(model, packed[None], validity[None])

        for (kind, d), (ra, rb) in self.renders.items():
            (la, lb, _) = self.pairs[(kind, d)]
            oa, ob = run(ra, la, blind[kind], False), run(rb, lb, blind[kind], False)
            for key in oa:      # K4: outputs and states bit-identical under the blind encoding
                self.assertTrue(np.array_equal(oa[key], ob[key]), (kind, d, key))
            la_out, lb_out = run(ra, la, blind[kind], True), run(rb, lb, blind[kind], True)
            for key in ("occupancy", "states"):
                self.assertFalse(np.array_equal(la_out[key], lb_out[key]), (kind, d, key))


class FloorTests(unittest.TestCase):
    """K7 and the PRIVILEGED noise floor."""

    @classmethod
    def setUpClass(cls):
        cls.latent = find_pair("sonar", 0)[0]

    def test_k7_the_floor_never_reuses_the_scene_noise_seed(self):
        seeds = floor_noise_seeds(self.latent, runner.SMOKE_SEEDS_9_2["smoke_floor"], 0)
        self.assertEqual(len(seeds), FLOOR_DRAWS)
        self.assertEqual(len({s[:2] for s in seeds}), FLOOR_DRAWS)
        self.assertNotIn(tuple(self.latent.noise_seed[:2]), {s[:2] for s in seeds})
        clash = replace(self.latent, noise_seed=(runner.SMOKE_SEEDS_9_2["smoke_floor"], 3, 2))
        with self.assertRaises(AssertionError):
            floor_noise_seeds(clash, runner.SMOKE_SEEDS_9_2["smoke_floor"], 0)

    def test_the_floor_is_the_mean_over_fresh_draws(self):
        floor_seed = runner.SMOKE_SEEDS_9_2["smoke_floor"]
        floor = noise_floor_features(self.latent, "standard", floor_seed, 10, POSE, CONFIG, draws=2)
        renders = []
        for seed in floor_noise_seeds(self.latent, floor_seed, 10, draws=2):
            packets, _ = render_sonar(replace(self.latent, noise_seed=seed), POSE, CONFIG,
                                      {"standard": ACOUSTIC_CONDITIONS["standard"]}, with_truth=False)
            renders.append(sonar_features(packets["standard"].images, POSE, CONFIG).astype(np.float64))
        self.assertTrue(np.array_equal(floor, (renders[0] + renders[1]) / 2))
        own, _ = render_sonar(self.latent, POSE, CONFIG, {"standard": ACOUSTIC_CONDITIONS["standard"]},
                              with_truth=False)
        self.assertFalse(np.array_equal(renders[0], sonar_features(own["standard"].images, POSE, CONFIG)))
        self.assertAlmostEqual(FLOOR_CORRECTION, FLOOR_DRAWS / (FLOOR_DRAWS + 1))


class StatisticsTests(unittest.TestCase):
    def test_flag_scores(self):
        residual = np.array([[1., 2.], [1., 2.], [2., 1.], [1., 1.], [1., 2.]])
        brier = np.array([[0., 1.], [1., 0.], [0., 1.], [0., 1.], [3., 3.]])
        self.assertTrue(np.array_equal(flag_scores(residual, brier), [1., 0., 0., .5, .5]))

    def test_flag_qualifiers(self):
        residual = np.array([[1., 2.]] * 12 + [[2., 1.]] * 12 + [[1., 2.]])
        brier = np.array([[0., 1.]] * 12 + [[1., 0.]] * 12 + [[1., 1.]])
        sizes = np.array([[10, 20]] * 12 + [[10, 20]] * 12 + [[10, 20]])   # B larger in every pair
        q = flag_qualifiers(residual, brier, sizes)
        self.assertEqual((q["larger_pairs"], q["smaller_pairs"]), (12, 12))
        self.assertEqual((q["larger_share"], q["smaller_share"]), (1., 1.))
        self.assertAlmostEqual(q["edited_share"], (12 + .5) / 25)
        self.assertTrue(q["follows_belief"])
        q = flag_qualifiers(residual[:20], brier[:20], sizes[:20])
        self.assertFalse(q["follows_belief"])      # only 8 pairs in the smaller subgroup

    def test_auroc_against_brute_force(self):
        rng = np.random.default_rng(UNIT_SEED)
        pos, neg = rng.integers(0, 5, 40).astype(float), rng.integers(0, 5, 30).astype(float)
        brute = np.mean([1. if p > n else .5 if p == n else 0. for p in pos for n in neg])
        self.assertAlmostEqual(auroc(pos, neg), brute)
        self.assertTrue(np.isnan(auroc([], neg)))

    def test_agreement_trials(self):
        rng = np.random.default_rng(UNIT_SEED)
        base = rng.normal(size=(4, 12, 5))
        camera = base + .01 * rng.normal(size=base.shape)
        sonar = base + .01 * rng.normal(size=base.shape)
        mean = np.zeros((12, 5))
        cu, su = unit_frames(camera[..., None, None], mean[..., None, None]), unit_frames(sonar[..., None, None],
                                                                                          mean[..., None, None])
        self.assertTrue(np.allclose(np.linalg.norm(cu, axis=-1), 1.))
        trials = agreement_trials(cu, su, [1, 0, 3, 2])
        self.assertTrue((trials == 1.).all())
        trials = agreement_trials(cu, su[[1, 0, 3, 2]], [1, 0, 3, 2])     # every pairing swapped: every trial lost
        self.assertTrue((trials == 0.).all())
        zero = unit_frames(np.zeros((1, 12, 5, 1, 1)), mean[..., None, None])
        self.assertTrue((zero == 0).all())
        self.assertTrue(np.allclose(similarity(cu, cu).diagonal(), 1.))
        self.assertTrue(np.array_equal(two_choice([1., 1., 1.], [0., 1., 2.]), [1., .5, 0.]))

    def test_pair_trials_cancel_what_the_partners_share(self):
        """Positive control: a large state that both partners share decides every per-anchor trial by chance (in each
        pair one partner wins and the other loses), while the pair-level trial reads how the partners' differences
        agree across the sensors."""
        rng = np.random.default_rng(UNIT_SEED)
        partner = [1, 0, 3, 2]
        shared = np.repeat(100 * rng.normal(size=(2, 12, 6)), 2, axis=0)
        own = rng.normal(size=(4, 12, 6))
        camera = shared + .1 * own
        sonar = shared + .1 * own + .03 * rng.normal(size=(4, 12, 6))
        self.assertTrue(np.array_equal(pair_trials(camera, sonar, partner), np.ones(4)))
        anchors = agreement_trials(camera, sonar, partner)
        self.assertTrue(np.array_equal(anchors[[0, 2]] + anchors[[1, 3]], np.ones((2, 2))))
        swapped = pair_trials(camera, sonar[partner], partner)
        self.assertTrue(np.array_equal(swapped, np.zeros(4)))

    def test_pair_trials_are_pair_choice_on_cosine_and_msd_similarities(self):
        rng = np.random.default_rng(UNIT_SEED)
        mean = np.zeros((12, 5, 1, 1))
        cu = unit_frames(rng.normal(size=(6, 12, 5, 1, 1)), mean)
        su = unit_frames(rng.normal(size=(6, 12, 5, 1, 1)), mean)
        other = [3, 4, 5, 0, 1, 2]
        trials = pair_trials(cu, su, other)
        self.assertTrue(np.array_equal(trials, pair_choice(similarity(cu, su), other)))
        frame_mean = np.einsum("itd,itd->it", cu - cu[other], su - su[other]).mean(1)
        self.assertTrue(np.array_equal(trials, np.where(frame_mean > 0, 1., 0.)))
        a, b = rng.random((6, 12, 8, 8)), rng.random((6, 12, 8, 8))
        flat_a, flat_b = a.reshape(6, -1), b.reshape(6, -1)
        msd = ((flat_a[:, None] - flat_b[None]) ** 2).mean(-1)
        self.assertTrue(np.array_equal(pair_trials(a, b, other), pair_choice(-msd, other)))

    def test_identical_inputs_to_one_sensor_tie_exactly(self):
        rng = np.random.default_rng(UNIT_SEED)
        camera, sonar = rng.normal(size=(4, 12, 6)), rng.normal(size=(4, 12, 6))
        sonar[1] = sonar[0]                             # partners 0 and 1: identical sonar
        trials = pair_trials(camera, sonar, [1, 0, 3, 2])
        self.assertTrue(np.array_equal(trials[:2], [.5, .5]))
        self.assertTrue(np.isin(trials[2:], [0., 1.]).all())
        camera[2, 0, 0] = np.nan                        # an undefined input: an undefined trial, never a loss
        trials = pair_trials(camera, sonar, [1, 0, 3, 2])
        self.assertTrue(np.isnan(trials[2:]).all())
        self.assertTrue(np.isnan(two_choice([np.nan, 1.], [0., np.nan])).all())

    def test_masked_errors_and_the_footprint(self):
        p = np.zeros((2, 4, 4, 3))
        t = np.ones((2, 4, 4, 3))
        mask = np.zeros((2, 4, 4), dtype=bool)
        mask[0, 0, 0] = mask[1, 2, 3] = True
        self.assertEqual(masked_sse(p, t, mask), 6.)
        self.assertEqual(masked_brier(np.full((2, 4, 4), .5), np.zeros((2, 4, 4)), mask), .5)
        codes_a = np.array([[[OUTSIDE, LIT], [FOOTPRINT_CODES[0], LIT]]])
        codes_b = np.array([[[LIT, FOOTPRINT_CODES[2]], [LIT, LIT]]])
        self.assertTrue(np.array_equal(acoustic_footprint(codes_a, codes_b), [[[False, True], [True, False]]]))


class SummaryTests(unittest.TestCase):
    """The runner's summary helpers: undefined trials and masks, the model-free constant predictor, the NaN-safe
    replay check and the pilot rule."""

    def test_trial_terms_leave_out_undefined_trials_and_masked_sequences(self):
        trials = np.array([[[[1., 1.], [0., np.nan]]], [[[.5, .5], [1., 0.]]]])     # [N, F, 2, networks]
        num, den = runner.trial_terms(trials)
        self.assertTrue(np.array_equal(num, [1., 1.]))
        self.assertTrue(np.array_equal(den, [1., 2.]))
        num, den = runner.trial_terms(trials, np.array([[[False, True]], [[True, False]]]))
        self.assertTrue(np.array_equal(num, [0., .5]))
        self.assertTrue(np.array_equal(den, [0., 1.]))
        num, den = runner.trial_terms(np.stack([trials, trials], -1))              # per-anchor layout
        self.assertTrue(np.array_equal(num, [2., 2.]))
        self.assertTrue(np.array_equal(den, [2., 4.]))

    def test_rung_terms_with_a_mask(self):
        rng = np.random.default_rng(UNIT_SEED)
        raw = {"l2": rng.random((3, 2, 2, 2, len(runner.RUNGS))),
               "l2_count": rng.integers(1, 9, (3, 2, 2)).astype(np.float64)}
        plain = runner.rung_terms(raw, "l2")
        everything = runner.rung_terms(raw, "l2", np.ones((3, 2, 2), dtype=bool))
        for rung in runner.RUNGS:
            self.assertTrue(np.array_equal(plain[rung][0], everything[rung][0]))
            self.assertTrue(np.array_equal(plain[rung][1], everything[rung][1]))
        mask = np.zeros((3, 2, 2), dtype=bool)
        mask[:, 0, 1] = True
        masked = runner.rung_terms(raw, "l2", mask)
        self.assertTrue(np.allclose(masked["matched"][0], raw["l2"][:, 0, 1, :, 0].mean(-1)))
        self.assertTrue(np.array_equal(masked["matched"][1], raw["l2_count"][:, 0, 1]))

    def test_the_constant_predictor_is_each_channels_pooled_mean(self):
        rng = np.random.default_rng(UNIT_SEED)
        values = [rng.random((k, 3)) for k in (5, 0, 7, 2)]
        raw = {"l1_moments": np.stack([np.stack([v.sum(0), (v ** 2).sum(0)]) for v in values]).reshape(2, 1, 2, 2, 3),
               "l1_count": np.array([3. * len(v) for v in values]).reshape(2, 1, 2)}
        pooled = np.concatenate(values)
        self.assertAlmostEqual(runner.constant_mean_mse(raw, "l1"), float(((pooled - pooled.mean(0)) ** 2).mean()),
                               places=12)
        empty = {"l1_moments": np.zeros((1, 1, 2, 2, 3)), "l1_count": np.zeros((1, 1, 2))}
        self.assertIsNone(runner.constant_mean_mse(empty, "l1"))

    def test_replay_difference_never_lets_an_undefined_entry_hide_a_change(self):
        old = np.array([1., np.nan, 4.])
        self.assertEqual(runner.replay_difference(old.copy(), old, "x"), 0.)
        self.assertAlmostEqual(runner.replay_difference(np.array([1., np.nan, 4.4]), old, "x"), .1)
        for new in (np.array([1., 2., 4.]), np.array([np.nan, np.nan, 4.]), np.array([1., np.inf, 4.]),
                    np.array([1., np.nan])):
            with self.assertRaises(AssertionError):
                runner.replay_difference(new, old, "x")
        with self.assertRaises(AssertionError):
            runner.replay_difference(np.array([1., -np.inf]), np.array([1., np.inf]), "x")
        nans = np.full(3, np.nan)
        self.assertEqual(runner.replay_difference(nans.copy(), nans, "x"), 0.)

    def test_the_pilot_rule(self):
        detail = {"half_width": .1, "estimate": 1., "scenes_with_pixels": 24, "bootstrap_replicates_defined": 1.}
        summary = {"contrasts": {c: dict(detail) for c in runner.PILOT_RULE["contrasts"]},
                   "ladders": {"L1": {"constant_mean_evaluator_only": 2.}, "L2": {"constant_mean_evaluator_only": None}}}
        candidates = runner.PILOT_RULE["candidates"]
        fast = runner.pilot_recommendation(summary, {"test_scenes": 24}, 1.)
        self.assertEqual(fast["recommended_test_scenes"], candidates[0])
        self.assertFalse(fast["no_candidate_within_cap"])
        self.assertTrue(fast["precision_met_at_recommended"])
        self.assertEqual(fast["floors"]["L1_camera_to_sonar"], runner.PILOT_RULE["floor_share_of_constant"] * 2.)
        self.assertIsNone(fast["floors"]["L2_sonar_to_camera"])
        wide = dict(summary, contrasts={c: dict(detail, half_width=10.) for c in runner.PILOT_RULE["contrasts"]})
        loose = runner.pilot_recommendation(wide, {"test_scenes": 24}, 1.)
        self.assertEqual(loose["recommended_test_scenes"], candidates[-1])
        self.assertFalse(loose["precision_met_at_recommended"])
        slow = runner.pilot_recommendation(summary, {"test_scenes": 24}, 3600.)
        self.assertTrue(slow["no_candidate_within_cap"])
        self.assertEqual(slow["candidates_within_cap"], [])
        self.assertEqual(slow["recommended_test_scenes"], candidates[0])
        self.assertEqual(set(slow["projected_scene_minutes"]), {str(n) for n in candidates})


def forbidden_perturbation(latent):
    """The same latent with every evaluator-only field changed: Stage 8.1's perturbed_fields (colour, depth, strip,
    states, labels), plus the occupancy and the noise seed."""
    from experiments.stage_8_1 import perturbed_fields
    return replace(perturbed_fields(latent), occupancy=np.roll(latent.occupancy, 5, axis=-1),
                   noise_seed=tuple(int(x) + 1 for x in latent.noise_seed))


class WiringTests(unittest.TestCase):
    """K3 on a real unit-test scene: every network output of the runner (occupancy, both sensor heads, the states,
    FusionNet and the frozen networks) reads public inputs only. A deliberately leaky packing is caught, and so is the
    PRIVILEGED floor's dependence on the latent. Also the partner and cross-scene mappings."""

    @classmethod
    def setUpClass(cls):
        from multiprocessing import get_context
        from experiments.stage_7_2 import pick_device
        cls.settings = runner.mode_settings("smoke")
        cls.settings.update(test_seed=UNIT_SEED, compositions_shapes_seed=UNIT_SHAPES, test_scenes=2)
        cls.pool = get_context("spawn").Pool(4)
        cls.context = runner.evaluation_context(cls.settings, cls.pool, pick_device())
        cls.data = runner.scene_data(cls.settings, 0, cls.context)
        cls.outputs = runner.network_predictions(cls.data, cls.context)
        perturbed = dict(cls.data)
        perturbed["rendered"] = [dict(r, regions={k: np.roll(v, 7, axis=-1) for k, v in r["regions"].items()},
                                      outcomes={k: v[::-1].copy() for k, v in r["outcomes"].items()})
                                 for r in cls.data["rendered"]]
        perturbed["sequences"] = [(f, s, forbidden_perturbation(latent)) for f, s, latent in cls.data["sequences"]]
        perturbed["positions"] = cls.data["positions"][..., ::-1].copy()
        perturbed["sizes"] = cls.data["sizes"] + 1
        cls.perturbed = perturbed

    @classmethod
    def tearDownClass(cls):
        cls.pool.close()
        cls.pool.join()

    def test_k3_network_outputs_ignore_every_evaluator_only_input(self):
        occupancy, extras = runner.network_predictions(self.perturbed, self.context)
        self.assertEqual(set(occupancy), set(runner.CELLS))
        for cell in occupancy:
            self.assertTrue(np.array_equal(occupancy[cell], self.outputs[0][cell]), cell)
        for key in extras:
            self.assertTrue(np.array_equal(extras[key], self.outputs[1][key]), key)
        self.assertEqual(set(extras), set(self.outputs[1]))

    def test_k3_positive_control_a_leaky_packing_is_caught(self):
        original = runner.pack_group

        def leaky(data, context, cell):     # POSITIVE CONTROL: the latent occupancy smuggled into the RGB plane
            packed, validity = original(data, context, cell)
            truth = np.stack([np.asarray(latent.occupancy, dtype=np.float32) for *_, latent in data["sequences"]])
            packed = packed.copy()
            packed[..., 0] += truth
            return packed, validity

        runner.pack_group = leaky
        try:
            a = runner.network_predictions(self.data, self.context)[0]
            b = runner.network_predictions(self.perturbed, self.context)[0]
        finally:
            runner.pack_group = original
        self.assertFalse(all(np.array_equal(a[cell], b[cell]) for cell in a if cell[0].startswith("shared")))

    def test_k3_range_bands_are_never_read_by_a_network(self):
        context = dict(self.context, bands=self.context["bands"] + 1)
        occupancy, extras = runner.network_predictions(self.data, context)
        for cell in occupancy:
            self.assertTrue(np.array_equal(occupancy[cell], self.outputs[0][cell]), cell)
        for key in extras:
            self.assertTrue(np.array_equal(extras[key], self.outputs[1][key]), key)
        original = runner.pack_group

        def leaky(data, context, cell):     # POSITIVE CONTROL: the evaluator-only range bands added to the RGB plane
            packed, validity = original(data, context, cell)
            packed = packed.copy()
            packed[..., 0] += np.asarray(context["bands"], dtype=np.float32)
            return packed, validity

        runner.pack_group = leaky
        try:
            a = runner.network_predictions(self.data, self.context)[0]
            b = runner.network_predictions(self.data, context)[0]
        finally:
            runner.pack_group = original
        self.assertFalse(all(np.array_equal(a[cell], b[cell]) for cell in a if cell[0].startswith("shared")))

    def test_k3_the_metamer_path_reads_public_member_fields_only(self):
        a, b, _ = find_pair("camera", 0)
        members = [runner_9_1.render_member(x) for x in (a, b)]
        loaded = [dict(m, truth=np.asarray(x.occupancy, dtype=np.float32)) for m, x in zip(members, (a, b))]
        context = dict(self.context, bands=self.context["bands"] + 1)
        for encoding in ("both", "camera_only", "sonar_only", "none"):
            plain = runner.pair_outputs(self.context, members, encoding)
            perturbed = runner.pair_outputs(context, loaded, encoding)
            for x, y in zip(plain, perturbed):
                for key in x:
                    self.assertTrue(np.array_equal(x[key], y[key]), (encoding, key))
        original = runner.member_inputs

        def leaky(member, coverage, encoding):     # POSITIVE CONTROL: the evaluator-only payload in the RGB plane
            packed, validity = original(member, coverage, encoding)
            packed = packed.copy()
            packed[..., 0] += member.get("truth", np.float32(0))
            return packed, validity

        runner.member_inputs = leaky
        try:
            leaked = runner.pair_outputs(self.context, loaded, "both")
        finally:
            runner.member_inputs = original
        plain = runner.pair_outputs(self.context, members, "both")
        self.assertFalse(all(np.array_equal(x["occupancy"], y["occupancy"]) for x, y in zip(plain, leaked)))

    def test_k3_positive_control_the_privileged_floor_reads_the_latent(self):
        latent = self.data["sequences"][3][2]
        floor = runner.floor_task((latent, runner.SMOKE_SEEDS_9_2["smoke_floor"], 0))
        moved = runner.floor_task((replace(latent, occupancy=np.roll(latent.occupancy, 9, axis=-2)),
                                   runner.SMOKE_SEEDS_9_2["smoke_floor"], 0))
        self.assertFalse(np.array_equal(floor, moved))

    def test_partner_and_cross_scene_mappings(self):
        self.assertEqual(self.data["partner"], [i ^ 1 for i in range(len(self.data["sequences"]))])
        following = runner.scene_inputs(self.settings, 1, self.context)
        o, a = runner.OPTICAL.index(runner.NOMINAL[0]), runner.ACOUSTIC.index(runner.NOMINAL[1])
        for n in (0, 5, 15):
            frames, masks = self.data["cross_camera"][n]
            self.assertTrue(np.array_equal(frames, following["frames"][following["key"][n][o]]))
            self.assertTrue(np.array_equal(masks, following["masks"][following["key"][n][o]]))
            self.assertTrue(np.array_equal(self.data["cross_features"][n], following["features"][n, a]))
        packed, _ = runner.pack_group(self.data, self.context, ("shared_cross_camera_only", runner.NOMINAL[0], "-"))
        self.assertTrue(np.array_equal(packed[2, ..., :3], following["frames"][following["key"][2][o]]))
        self.assertFalse(packed[..., 3:].any())

    def test_a_partner_mismatched_prediction_is_the_partners_own(self):
        cell = ("shared_camera_only", runner.NOMINAL[0], "-")
        packed, validity = runner.pack_group(self.data, self.context, cell)
        partner = self.data["partner"]
        swapped = runner.shared_outputs(self.context["shared"], packed[partner], validity[partner], self.context["device"])
        for i, out in enumerate(swapped):          # the same rows in another order: the same per-row outputs
            self.assertTrue(np.allclose(out["sonar"], self.outputs[1]["c2s"][i][partner], atol=1e-6))


class SeedTests(unittest.TestCase):
    def test_src_modules_hold_no_seed_literal(self):
        for name in ("src/underwater_shared_latent.py", "src/underwater_shared_latent_kit.py",
                     "experiments/stage_9_2_modal.py"):
            for line in (ROOT / name).read_text().splitlines():
                self.assertIsNone(re.search(r"(?<![\w.])\d{5,7}(?![\w.])", line), (name, line))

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

    def test_no_new_seed_in_the_living_documents(self):
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in NEW_SEEDS) + r")\b")
        for name in ("research/stage_9/ROADMAP.md", "research/stage_9/PROGRESS.md"):
            self.assertIsNone(pattern.search((ROOT / name).read_text()), name)

    def test_no_earlier_seed_inside_identifiers_of_stage_9_2_files(self):
        # Digit boundaries, so instance names such as fusion_s<seed> are caught. Only pinned checkpoint file names
        # (<kind>_seed<seed>.pt) may carry an earlier seed. The protected snapshot is skipped by design (it lists the
        # earlier files' names and digests), and so are the chained final-checks logs of earlier stages
        # (research/stage_9_2/<log>.earlier*). SHA-256 digests are removed first.
        pattern = re.compile(r"(?<!\d)(" + "|".join(str(s) for s in sorted(EARLIER_SEEDS)) + r")(?!\d)")
        allowed = re.compile(r"[A-Za-z_]*seed\d+\.pt|\b[0-9a-f]{16,}\b|\b[0-9a-f]{8}…")
        hits = []
        for folder in ("src", "experiments", "tests", "research", "results"):
            for path in (ROOT / folder).rglob("*"):
                name = str(path.relative_to(ROOT))
                earlier_log = name.startswith("research/stage_9_2/") and ".log.earlier" in name
                if (path.is_file() and path.suffix in SCANNED and "__pycache__" not in path.parts
                        and name.startswith(OWN_FILES) and path != training.MANIFEST and not earlier_log):
                    if pattern.search(allowed.sub("", path.read_text(errors="ignore"))):
                        hits.append(name)
        self.assertEqual(hits, [])

    def test_no_earlier_seed_literal_in_stage_9_2_files(self):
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
