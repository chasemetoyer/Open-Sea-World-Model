"""Unit tests of the integrated Stage 9.3-9.8 campaign (sensor models, belief engine, arbitration, active policy):
exact sensor engines, metamer invariance, the likelihood tie rule, causal imagination, the pose choice, belief-state and
injection semantics (no double counting), proposals that read counting evidence only, lineage and the inheritance
rules, the unweighted surprise, the runner's statistics, verdict and verify helpers, and the leakage control with a
positive control (the engine's single-sensor phases are bit-identical on exact metamers of that sensor; a leak is
caught).

Run: PYTHONPATH=src:. .venv/bin/python -m unittest tests.test_stage_9_integrated
The engine tests read the smoke calibration and the 9.8 sweep's chosen arm (results/stage_9_integrated).
"""
import inspect
import json
import re
import unittest

import numpy as np

from experiments.stage_9_1 import CONFIG, METAMER_FRACTIONS, OPTICAL
from experiments.stage_9_integrated_train import SMOKE_SEEDS_9_INT
import experiments.stage_9_integrated_train as training
from tests.test_stage_9_2 import EARLIER_SEEDS as EARLIER_THAN_9_2, NEW_SEEDS as STAGE_9_2_SEEDS
from src.underwater_benchmark import CARDINAL_VELOCITIES, draw_scene
from src.underwater_environment import CONDITIONS as OPTICAL_CONDITIONS
from src.underwater_environment_v2 import render_sensor_v2
from src.underwater_grammar import grammar_shapes
from src.underwater_multimodal import SONAR_POSES
from src.underwater_shared_latent_kit import two_way_pair
from src.underwater_sonar import ACOUSTIC_CONDITIONS, fan_geometry, first_hits, render_sonar
from src.underwater_sonar_imagination import grammar_episode
from src.underwater_sonar_perception import acoustic_regions
from src.underwater_world_belief import Belief, crop, place
from src.underwater_world_sensors import (
    PIXELS, CameraModel, SonarEngine, add_statics, camera_loglik, sonar_engine,
)
import experiments.stage_9_integrated as runner
from experiments.stage_9_1 import metamer_task, sensor_identical
from experiments.stage_9_1_train import joint_episode_task

SEED = SMOKE_SEEDS_9_INT["unit_tests"]
SHAPES_SEED = SMOKE_SEEDS_9_INT["unit_test_shapes"]


def unit_shapes(count):
    return grammar_shapes(SHAPES_SEED, count)[0]


def first_pair(kind, direction, shapes, start=0, tries=200):
    """The first accepted metamer pair of a kind on the unit-test draws (fraction rules as Stage 9.1)."""
    for index in range(start, start + tries):
        fraction = METAMER_FRACTIONS[kind] if METAMER_FRACTIONS[kind] is not None else .25
        draw = draw_scene(SEED, index, CARDINAL_VELOCITIES, fraction)
        pair, _ = two_way_pair(kind, direction, draw, shapes[index % len(shapes)], index, SONAR_POSES["south"], CONFIG)
        if pair is not None:
            return pair
    raise AssertionError(f"no {kind} metamer pair in {tries} draws")


def camera_ll(model, occupancy, frames, masks, floor=.005):
    """Profiled camera log-likelihood of hypotheses occupancy [N, T, 64, 64] over all frames."""
    stats, statics = 0., None
    for t in range(len(frames)):
        stats = stats + model.frame_stats(occupancy[:, t], masks[t], frames[t])
        statics = add_statics(statics, model.frame_statics(frames[t], masks[t]))
    return camera_loglik(stats, statics, floor)


class SonarEngineExactness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        shapes = unit_shapes(3)
        cls.latents = [grammar_episode(SEED, i, shapes[i]) for i in range(3)]

    def test_first_hits_equal_the_renderer(self):
        rng = np.random.default_rng(np.random.SeedSequence([SEED, 1]))
        random = rng.random((4, 64, 64)) < .02
        random[0] = False
        random[1, 30:41, 20:35] = True
        for name, pose in SONAR_POSES.items():
            engine = SonarEngine(pose, CONFIG)
            directions = fan_geometry(CONFIG, pose).directions
            occupancies = np.concatenate([random] + [np.asarray(l.occupancy[[0, 6, 11]], dtype=bool)
                                                     for l in self.latents])
            got_rng, got_pixel = engine.first_hits(occupancies)
            for k, occupancy in enumerate(occupancies):
                ref_rng, ref_pixel = first_hits(occupancy, pose, directions)
                flat = np.where(ref_pixel[:, 0] >= 0, ref_pixel[:, 0] * 64 + ref_pixel[:, 1], -1)
                self.assertTrue(np.array_equal(got_rng[k], ref_rng), f"{name} ranges, occupancy {k}")
                self.assertTrue(np.array_equal(got_pixel[k], flat), f"{name} hit pixels, occupancy {k}")

    def test_region_codes_equal_acoustic_regions_of_the_truth(self):
        for name, pose in SONAR_POSES.items():
            engine = SonarEngine(pose, CONFIG)
            for latent in self.latents:
                _, truth = render_sonar(latent, pose, CONFIG, {"clean": ACOUSTIC_CONDITIONS["clean"]})
                codes = engine.regions(np.asarray(latent.occupancy, dtype=bool))
                self.assertTrue(np.array_equal(codes, acoustic_regions(truth)), name)


class MetamerInvariance(unittest.TestCase):
    """Exact metamers must get bit-identical likelihoods from the sensor they fool (both rule directions)."""

    @classmethod
    def setUpClass(cls):
        cls.shapes = unit_shapes(64)

    def test_camera_metamers_tie_under_the_camera_model(self):
        model = CameraModel()
        for direction in (0, 1):
            a, b, _ = first_pair("camera", direction, self.shapes)
            hyp = np.stack([np.asarray(a.occupancy, dtype=bool), np.asarray(b.occupancy, dtype=bool)])
            self.assertFalse(np.array_equal(hyp[0], hyp[1]))
            for condition in OPTICAL:
                packet = render_sensor_v2(a, OPTICAL_CONDITIONS[condition])
                ll, _ = camera_ll(model, hyp, packet.frames, packet.masks)
                self.assertEqual(ll[0], ll[1], (direction, condition))
            shifted = np.roll(hyp[:1], 2, axis=-1)
            packet = render_sensor_v2(a, OPTICAL_CONDITIONS["low"])
            ll, _ = camera_ll(model, np.concatenate([hyp[:1], shifted]), packet.frames, packet.masks)
            self.assertGreater(ll[0], ll[1])

    def test_sonar_metamers_tie_under_the_region_codes(self):
        engine = sonar_engine(SONAR_POSES["south"], CONFIG)
        for direction in (0, 1):
            a, b, _ = first_pair("sonar", direction, self.shapes)
            occ_a, occ_b = np.asarray(a.occupancy, dtype=bool), np.asarray(b.occupancy, dtype=bool)
            self.assertFalse(np.array_equal(occ_a, occ_b))
            self.assertTrue(np.array_equal(engine.regions(occ_a), engine.regions(occ_b)), direction)


class TrainingPins(unittest.TestCase):
    def test_modal_sources_are_the_training_call_import_closure(self):
        """A Modal training call imports exactly MODAL_SOURCES from src (so the pins cover everything it runs)."""
        import subprocess
        import sys
        from experiments.stage_9_integrated_train import MODAL_SOURCES, ROOT
        code = ("import sys\nimport src.underwater_world_trunk, src.underwater_grammar, src.underwater_shared_latent, "
                "src.underwater_benchmark\nprint(sorted(m for m in sys.modules if m.startswith('src.')))")
        out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True,
                             env={"PYTHONPATH": str(ROOT)})
        loaded = {f"src/{m.split('.')[1]}.py" for m in eval(out.stdout)}
        self.assertEqual(loaded, set(MODAL_SOURCES))



# ----------------------------------------------------------------------------- the belief engine

def bare_belief(**calibration):
    """A belief with no sonar engines (only the tie rule and bookkeeping are exercised)."""
    cal = {"beta": 0., "gamma": 0., "keep_nats": 4., "max_hypotheses": 2, "tie_band": 1e-9, "tie_cap": 256,
           **calibration}
    return Belief({"camera": CameraModel(), "engines": {}, "tables": {}}, cal)


class TieRule(unittest.TestCase):
    """Pruning keeps the best max_hypotheses by weight plus, exempt from the cap, every hypothesis within keep_nats whose
    evidence part ties with a kept one's; nothing else."""

    def setUp(self):
        self.prior = np.array([0., -.1, 0., -.2, -3., 0., -10.])
        self.ll = np.array([0., 0., -1., -1., 0., -5., 0.])

    def run_rule(self, **calibration):
        belief = bare_belief(**calibration)
        square = np.ones((5, 5), dtype=bool)
        positions = [np.tile([[r, 10]], (runner.T, 1)) for r in range(10, 17)]
        rows = belief.add([square] * 7, positions, self.prior)
        self.assertEqual(list(rows), list(range(7)))
        belief._prune(self.prior + self.ll)
        return belief, sorted(int(r) - 10 for r in belief.hyp_pos[:, 0, 0])

    def test_a_tie_with_a_kept_hypothesis_survives_the_cap(self):
        belief, kept = self.run_rule()
        # 0 and 1 by weight; 4 ties (evidence 0) with them despite its prior; 2 and 3 tie only with each other; 5 is
        # outside keep_nats; 6 ties but is outside keep_nats
        self.assertEqual(kept, [0, 1, 4])
        self.assertEqual(belief.tied_kept, 1)

    def test_tie_cap_zero_is_the_plain_cap(self):
        belief, kept = self.run_rule(tie_cap=0)
        self.assertEqual(kept, [0, 1])
        self.assertEqual(belief.tied_kept, 0)

    def test_a_wider_keep_window_admits_the_far_tie(self):
        _, kept = self.run_rule(keep_nats=11.)
        self.assertEqual(kept, [0, 1, 4, 6])


class EngineFixture(unittest.TestCase):
    """A real unit-test episode, both sensors, and a belief seeded with the true shape on its true track plus two
    shifted tracks (no trunk, no proposals)."""

    @classmethod
    def setUpClass(cls):
        cls.cal, cls.sensors, _ = runner.load_calibration(runner.SMOKE_CALIBRATION_RUN)
        shape = unit_shapes(1)[0]
        frames, masks, features, occupancy, _, _, _ = joint_episode_task((SEED, 0, shape))
        cls.frames, cls.masks, cls.features = frames, masks, features
        crops = [crop(occupancy[t]) for t in range(runner.T)]
        cls.shape = crops[0][0]
        for m, _, _ in crops:
            assert np.array_equal(m, cls.shape), "the unit-test object must stay whole on the canvas"
        cls.track = np.array([[top, left] for _, top, left in crops])

    def belief(self, obs_mode=None, cal=None):
        belief = Belief(self.sensors, cal or self.cal, {"arbitration": "off", **(obs_mode or {})})
        tracks = [self.track, self.track + [0, 2], self.track + [2, 0]]
        belief.add([self.shape] * 3, tracks, [0., 0., 0.])
        return belief

    def obs(self, frames=None, masks=None, features=None):
        return runner.observations(self.frames if frames is None else frames, self.masks if masks is None else masks,
                                   self.features if features is None else features)


class Imagination(EngineFixture):
    NOW = 5

    def forecast_after(self, obs):
        belief = self.belief()
        for t in range(self.NOW + 1):
            belief.observe(obs, [("camera", t), ("sonar", t)])
        future = range(self.NOW + 1, runner.T)
        return belief, belief.forecast(obs, future, self.NOW), belief.forecast(obs, future, self.NOW, frozen=True)

    def test_the_forecast_reads_no_future_observation(self):
        rng = np.random.default_rng(np.random.SeedSequence([SEED, 2]))
        frames, masks, features = self.frames.copy(), self.masks.copy(), self.features.copy()
        later = slice(self.NOW + 1, None)
        frames[later] = rng.random(frames[later].shape).astype(frames.dtype)
        masks[later] = rng.random(masks[later].shape) < .5
        features[later] = rng.random(features[later].shape).astype(features.dtype)
        _, a, a_frozen = self.forecast_after(self.obs())
        _, b, b_frozen = self.forecast_after(self.obs(frames, masks, features))
        for x, y in ((a, b), (a_frozen, b_frozen)):
            for key in ("occupancy", "camera", "mask"):
                self.assertTrue(np.array_equal(x[key], y[key]), key)
            self.assertEqual(set(x["sonar"]), set(runner.POSE_ORDER))
            for pose in x["sonar"]:
                self.assertTrue(np.array_equal(x["sonar"][pose], y["sonar"][pose]), pose)
        self.assertGreater(np.abs(a["camera"]).sum(), 0.)              # the camera forecast is not empty

    def test_a_camera_first3_belief_never_reads_frames_that_did_not_arrive(self):
        """Frames 3 to NOW never arrived (pings did), so garbling their frames and masks changes nothing."""
        rng = np.random.default_rng(np.random.SeedSequence([SEED, 3]))
        frames, masks = self.frames.copy(), self.masks.copy()
        frames[3:] = rng.random(frames[3:].shape).astype(frames.dtype)
        masks[3:] = rng.random(masks[3:].shape) < .5
        outs = []
        for obs in (self.obs(), self.obs(frames, masks)):
            belief = self.belief()
            for t in range(self.NOW + 1):
                belief.observe(obs, ([("camera", t)] if t < 3 else []) + [("sonar", t)])
            outs.append(belief.forecast(obs, range(self.NOW + 1, runner.T), self.NOW))
        for key in ("occupancy", "camera", "mask"):
            self.assertTrue(np.array_equal(outs[0][key], outs[1][key]), key)
        for pose in outs[0]["sonar"]:
            self.assertTrue(np.array_equal(outs[0]["sonar"][pose], outs[1]["sonar"][pose]), pose)

    def test_the_frozen_control_holds_the_positions_at_now(self):
        obs = self.obs()
        belief, moving, frozen = self.forecast_after(obs)
        now = belief.occupancy_map(obs, self.NOW)
        for i in range(len(frozen["occupancy"])):
            self.assertTrue(np.allclose(frozen["occupancy"][i], now))
        self.assertFalse(np.allclose(moving["occupancy"][-1], now))   # the unit-test object moves

    def test_the_forecast_follows_each_hypothesis_track(self):
        obs = self.obs()
        belief, moving, _ = self.forecast_after(obs)
        rows, w = belief.top_rows(obs)
        for i, t in enumerate(range(self.NOW + 1, runner.T)):
            expected = np.tensordot(w, belief.occupancy(rows, t).astype(np.float64), 1)
            self.assertTrue(np.allclose(moving["occupancy"][i], expected))


class PoseChoice(EngineFixture):
    def test_a_single_hypothesis_ties_every_pose_and_the_order_decides(self):
        obs = self.obs()
        belief = self.belief()
        belief.keep([0])
        for order in (runner.POSE_ORDER, runner.POSE_ORDER[::-1]):
            pose, info = belief.choose_pose(obs, 3, 32, order)
            self.assertEqual(pose, order[0])
            self.assertTrue(all(abs(v) < 1e-12 for v in info.values()), info)

    def test_the_choice_is_deterministic_and_takes_the_largest_information(self):
        obs = self.obs()
        belief = self.belief()
        belief.observe(obs, [("camera", 0)])
        pose, info = belief.choose_pose(obs, 1, 32, runner.POSE_ORDER)
        again, info_again = belief.choose_pose(obs, 1, 32, runner.POSE_ORDER)
        self.assertEqual((pose, info), (again, info_again))
        self.assertGreaterEqual(info[pose], max(info.values()) - 1e-6)
        self.assertTrue(all(v >= -1e-9 for v in info.values()))
        self.assertTrue(any(v > 0 for v in info.values()))


class EmptySupport(EngineFixture):
    """An empty support is a legitimate state (the first test run stopped on one: AMENDMENT_1.md): every output is
    defined on it and the empty scene is its prediction."""

    def empty(self, obs, frames=range(runner.FORECAST_NOW + 1)):
        """A belief that saw both sensors' frames and holds no hypothesis (no trunk: nothing proposes)."""
        belief = self.belief()
        belief.keep(np.zeros(0, dtype=np.int64))
        for t in frames:
            belief.observe(obs, [("camera", t), ("sonar", t)])
        self.assertEqual(len(belief.hyp_shape), 0)
        return belief

    def test_the_top_rows_weights_and_maps_of_an_empty_support(self):
        obs = self.obs()
        belief = self.empty(obs)
        for count in (None, 3):
            rows, w = belief.top_rows(obs, count)
            self.assertEqual((len(rows), len(w)), (0, 0))
        self.assertEqual(len(belief.weights(obs)), 0)
        self.assertFalse(belief.occupancy_maps(obs).any())

    def test_the_forecast_of_an_empty_support_is_the_empty_scene(self):
        obs = self.obs()
        belief = self.empty(obs)
        reference = self.belief()
        for t in range(runner.FORECAST_NOW + 1):
            reference.observe(obs, [("camera", t), ("sonar", t)])
        future = range(runner.FORECAST_NOW + 1, runner.T)
        for frozen in (False, True):
            f = belief.forecast(obs, future, runner.FORECAST_NOW, frozen=frozen)
            g = reference.forecast(obs, future, runner.FORECAST_NOW, frozen=frozen)
            self.assertFalse(f["occupancy"].any())
            self.assertFalse(f["camera"].any())                             # no camera prediction
            self.assertTrue(f["mask"].any())
            self.assertTrue(np.array_equal(f["mask"], g["mask"]))           # extrapolated from the public masks
            self.assertEqual(set(f["sonar"]), set(runner.POSE_ORDER))
            for pose, engine in self.sensors["engines"].items():
                codes = engine.regions(np.zeros((1, 64, 64), dtype=bool)).reshape(-1).astype(np.int64)
                expected = np.exp(self.sensors["tables"][pose].log_p[engine.band.ravel(), codes]).reshape(64, 64, -1)
                self.assertTrue(np.allclose(f["sonar"][pose].sum(-1), 1.), pose)
                for i in range(len(future)):
                    self.assertTrue(np.allclose(f["sonar"][pose][i], expected, rtol=1e-12, atol=0.), pose)
        whole = belief.forecast(obs, range(runner.T), runner.T - 1)        # what the cross-modal step reads
        self.assertEqual(whole["sonar"]["south"].shape[:3], (runner.T, 64, 64))

    def test_the_pose_choice_and_the_lineage_of_an_empty_support(self):
        obs = self.obs()
        belief = self.empty(obs, range(3))
        for order in (runner.POSE_ORDER, runner.POSE_ORDER[::-1]):
            pose, info = belief.choose_pose(obs, 3, runner.EIG_COUNT, order)
            self.assertEqual(pose, order[0])                                # every pose ties at 0: the order decides
            self.assertEqual(info, {p: 0. for p in runner.POSE_ORDER})
        belief.mark_lineage()
        belief.observe(obs, [("camera", 3), ("sonar", 3)])
        self.assertEqual(belief.lineage_trace(obs), {"mass_held": 0., "mass_lineage": 0., "top_held": False,
                                                     "top_lineage": False, "hypotheses": 0})
        support = runner.support_summary(belief, obs)
        self.assertEqual((support["shapes"], len(support["weights"]), len(support["positions"])), ([], 0, 0))

    def test_injecting_an_empty_belief(self):
        """R6's injection from a source belief that holds nothing: the support stays empty and every step works."""
        obs = self.obs()
        source = self.empty(obs)
        belief = self.belief()
        for t in range(runner.INJECT_AT):
            belief.observe(obs, [("camera", t), ("sonar", t)])
        belief.inject(source, obs)
        self.assertEqual(len(belief.hyp_shape), 0)
        for t in range(runner.INJECT_AT, runner.T):
            self.assertEqual(belief.observe(obs, [("camera", t), ("sonar", t)])["hypotheses"], 0)
            self.assertEqual(belief.lineage_trace(obs)["hypotheses"], 0)
        self.assertFalse(belief.occupancy_maps(obs).any())


class BeliefStateSemantics(EngineFixture):
    """Belief-state mode discards raw observations after each step without losing or double counting evidence: with
    the sonar alone (whose log-likelihood is additive over pings) and no pruning or proposals, it ranks the hypotheses
    exactly as the full-evidence mode at every step, also when read between steps. Injection commits another belief's
    evidence as the inherited term."""

    def wide(self):
        return {**self.cal, "keep_nats": 1e9, "max_hypotheses": 1000}

    def test_sonar_only_belief_state_equals_full_evidence_up_to_a_constant(self):
        obs = self.obs()
        full, state = self.belief(cal=self.wide()), self.belief({"evidence": "belief_state"}, cal=self.wide())
        for t in range(runner.T):
            full.observe(obs, [("sonar", t)])
            state.observe(obs, [("sonar", t)])
            difference = state.log_weights(obs) - full.log_weights(obs)
            self.assertTrue(np.allclose(difference, difference[0], atol=1e-6), (t, difference))
            self.assertTrue(np.allclose(state.weights(obs), full.weights(obs), atol=1e-9), t)
        self.assertEqual(state.frozen_through, runner.T - 1)

    def test_a_step_without_arrivals_changes_nothing(self):
        obs = self.obs()
        state = self.belief({"evidence": "belief_state"}, cal=self.wide())
        state.observe(obs, [("camera", 0), ("sonar", 0)])
        before = state.weights(obs)
        state.observe(obs, [])
        self.assertTrue(np.allclose(state.weights(obs), before, atol=1e-12))

    def test_injection_commits_the_source_evidence_once(self):
        obs = self.obs()
        source = self.belief(cal=self.wide())
        for t in range(4):
            source.observe(obs, [("camera", t), ("sonar", t)])
        target = self.belief(cal=self.wide())
        for t in range(4):
            target.observe(obs, [("camera", t), ("sonar", t)])
        target.inject(source, obs)
        self.assertEqual(target.mode["evidence"], "belief_state")
        self.assertTrue(np.array_equal(target.hyp_pos, source.hyp_pos))
        self.assertEqual(target.hyp_inherit.max(), 0.)
        difference = target.log_weights(obs) - source.log_weights(obs)   # the target's own raw frames 0-3 never count
        self.assertTrue(np.allclose(difference, difference[0], atol=1e-6))
        target.observe(obs, [("camera", 4), ("sonar", 4)])
        source.observe(obs, [("camera", 4), ("sonar", 4)])
        self.assertEqual(target.frozen_through, target.step_index)
        self.assertTrue(np.isfinite(target.log_weights(obs)).all())


class ProposalsReadCountingEvidenceOnly(EngineFixture):
    """Proposals read raw observations only where they count (review finding 1). Under "current" and "belief_state"
    evidence, and after an injection, two beliefs with the same held state whose observation bundles differ only at
    frames that no longer count make the same proposals. Sensitivity control: a difference at the current frame changes
    them. Camera evidence is never read through a trunk pass that did not see that frame."""

    def view(self, t, camera_seen=None):
        occupancy = np.zeros((runner.T, 64, 64), dtype=bool)
        for k in range(runner.T):
            place(self.shape, self.track[k], occupancy[k])
        seen = np.ones(runner.T, dtype=bool)
        return {"p": (.05 + .9 * occupancy[:t + 1]).astype(np.float32), "heads": None, "frame": t,
                "camera_seen": (seen if camera_seen is None else camera_seen)[:t + 1], "sonar_seen": seen[:t + 1]}

    def garbled(self, frames_to_garble, salt):
        rng = np.random.default_rng(np.random.SeedSequence([SEED, salt]))
        frames, masks, features = self.frames.copy(), self.masks.copy(), self.features.copy()
        for t in frames_to_garble:
            frames[t] = rng.random(frames[t].shape).astype(frames.dtype)
            masks[t] = rng.random(masks[t].shape) < .5
            features[t] = rng.random(features[t].shape).astype(features.dtype)
        return self.obs(frames, masks, features)

    def support(self, belief, obs):
        lw = belief.log_weights(obs)
        return sorted((belief.shapes[belief.hyp_shape[n]].tobytes(), belief.shapes[belief.hyp_shape[n]].shape,
                       belief.hyp_pos[n].tobytes(), round(float(lw[n]), 6)) for n in range(len(lw)))

    def after_next_step(self, belief, obs_a, obs_b, t):
        a, b = belief.fork(), belief.fork()
        a.observe(obs_a, [("camera", t), ("sonar", t)], self.view(t))
        b.observe(obs_b, [("camera", t), ("sonar", t)], self.view(t))
        return self.support(a, obs_a), self.support(b, obs_b)

    def streamed(self, mode, steps):
        obs = self.obs()
        belief = self.belief({"evidence": mode})
        for t in range(steps):
            belief.observe(obs, [("camera", t), ("sonar", t)], self.view(t))
        return belief, obs

    def test_current_and_belief_state_proposals_ignore_frames_that_no_longer_count(self):
        for mode in ("current", "belief_state"):
            belief, obs = self.streamed(mode, 3)
            a, b = self.after_next_step(belief, obs, self.garbled(range(3), 11), 3)
            self.assertEqual(a, b, mode)
            a, b = self.after_next_step(belief, obs, self.garbled([3], 12), 3)         # sensitivity control
            self.assertNotEqual(a, b, mode)

    def test_an_injected_belief_proposes_from_the_post_injection_frames_only(self):
        obs = self.obs()
        source = self.belief()
        target = self.belief()
        for t in range(runner.INJECT_AT):
            source.observe(obs, [("camera", t), ("sonar", t)], self.view(t))
            target.observe(obs, [("camera", t), ("sonar", t)], self.view(t))
        target.inject(source, obs)
        # which frames the proposals read evidence from (the synthetic trunk view makes the evidence of every frame
        # agree, so equal supports alone would not show it)
        probe, read = target.fork(), []

        def recorder(obs_, trunk, t, *rest, **kwargs):
            out = Belief.frame_evidence(probe, obs_, trunk, t, *rest, **kwargs)
            if any(part.any() for part in out):
                read.append(int(t))
            return out

        probe.frame_evidence = recorder
        now = runner.INJECT_AT
        probe.observe(obs, [("camera", now), ("sonar", now)], self.view(now))
        self.assertTrue(read)
        self.assertEqual(set(read), {now})
        a, b = self.after_next_step(target, obs, self.garbled(range(now), 13), now)
        self.assertEqual(a, b)

    def test_camera_evidence_is_never_read_through_a_pass_that_did_not_see_the_frame(self):
        obs = self.obs()
        belief = self.belief()
        unseen = np.ones(runner.T, dtype=bool)
        unseen[1] = False
        belief.observe(obs, [("camera", 0), ("sonar", 0)], self.view(0))
        with self.assertRaises(AssertionError):
            belief.observe(obs, [("camera", 1), ("sonar", 1)], self.view(1, camera_seen=unseen))


class LineageAndInheritance(EngineFixture):
    """The lineage follows a marked support and its local edits (not fresh proposals); fresh hypotheses inherit the
    best held term (0) or, under fresh_inherit "worst", the worst; an edit inherits its parent's term."""
    view = ProposalsReadCountingEvidenceOnly.view

    def wide(self):
        return {**self.cal, "keep_nats": 1e9, "max_hypotheses": 1000}

    def test_the_lineage_follows_the_marked_support(self):
        obs = self.obs()
        belief = self.belief(cal=self.wide())
        with self.assertRaises(ValueError):
            belief.lineage_trace(obs)
        for t in range(3):
            belief.observe(obs, [("camera", t), ("sonar", t)])
        belief.mark_lineage()
        self.assertEqual(belief.marked_at, belief.step_index)
        trace = belief.lineage_trace(obs)
        self.assertAlmostEqual(trace["mass_held"], 1.)
        self.assertAlmostEqual(trace["mass_lineage"], 1.)
        self.assertTrue(trace["top_held"] and trace["top_lineage"])
        twin = belief.fork()
        belief.observe(obs, [("camera", 3), ("sonar", 3)], self.view(3))       # proposals: fresh rows and edits
        self.assertTrue(np.array_equal(twin.hyp_lineage, np.ones(3, dtype=bool)))   # the fork is independent
        self.assertEqual(len(belief.hyp_lineage), len(belief.hyp_shape))
        held = belief.hyp_birth <= belief.marked_at
        self.assertTrue(held.any() and (~held).any())
        self.assertTrue(belief.hyp_lineage[held].all())
        w = belief.weights(obs)
        trace = belief.lineage_trace(obs)
        self.assertAlmostEqual(trace["mass_held"], float(w[held].sum()))
        self.assertAlmostEqual(trace["mass_lineage"], float(w[belief.hyp_lineage].sum()))
        self.assertGreaterEqual(trace["mass_lineage"], trace["mass_held"])
        self.assertEqual(trace["top_held"], bool(held[int(np.argmax(w))]))
        fresh = belief.add([self.shape], [self.track + [3, 3]], [0.])[0]
        edit = belief.add([self.shape], [self.track + [3, 4]], [0.], parent=0., lineage=True)[0]
        self.assertFalse(belief.hyp_lineage[fresh])
        self.assertTrue(belief.hyp_lineage[edit])

    def test_an_injection_marks_the_injected_support(self):
        obs = self.obs()
        source, target = self.belief(cal=self.wide()), self.belief(cal=self.wide())
        for t in range(3):
            source.observe(obs, [("camera", t), ("sonar", t)])
            target.observe(obs, [("camera", t), ("sonar", t)])
        target.inject(source, obs)
        self.assertEqual(target.marked_at, target.step_index)
        self.assertTrue(target.hyp_lineage.all() and len(target.hyp_lineage) == len(source.hyp_shape))
        self.assertAlmostEqual(target.lineage_trace(obs)["mass_held"], 1.)

    def test_fresh_hypotheses_inherit_the_best_or_the_worst_held_term(self):
        obs = self.obs()
        for rule in ("best", "worst"):
            belief = self.belief({"evidence": "belief_state", "fresh_inherit": rule}, cal=self.wide())
            for t in range(3):
                belief.observe(obs, [("camera", t), ("sonar", t)])
            held = belief.hyp_inherit.copy()
            self.assertEqual(held.max(), 0.)
            self.assertLess(held.min(), 0.)
            fresh = belief.add([self.shape], [self.track + [3, 3]], [0.])[0]
            self.assertEqual(belief.hyp_inherit[fresh], held.min() if rule == "worst" else 0.)
            edit = belief.add([self.shape], [self.track + [3, 4]], [0.], parent=held[1])[0]
            self.assertEqual(belief.hyp_inherit[edit], held[1])
        with self.assertRaises(ValueError):
            self.belief({"fresh_inherit": "median"})


class UnweightedSurprise(EngineFixture):
    """R4 reads the surprise with every reliability 1; computing it never changes the belief's own reliabilities."""

    def test_without_arbitration_the_unweighted_surprise_is_the_surprise(self):
        obs = self.obs()
        belief = self.belief()
        scored = 0
        for t in range(4):
            record = belief.observe(obs, [("camera", t), ("sonar", t)])
            if "surprise" in record:
                self.assertEqual(record["surprise_unweighted"], record["surprise"])
                scored += 1
        self.assertGreater(scored, 0)

    def test_with_learned_arbitration_both_surprises_are_recorded(self):
        obs = self.obs()
        belief = self.belief({"arbitration": "learned"})
        records = [belief.observe(obs, [("camera", t), ("sonar", t)]) for t in range(4)]
        self.assertTrue(belief.reliability and all(0. <= r <= 1. for r in belief.reliability.values()))
        scored = [r for r in records if "surprise" in r]
        self.assertTrue(scored and all("surprise_unweighted" in r for r in scored))
        self.assertTrue(any(r["surprise_unweighted"] != r["surprise"] for r in scored))

    def test_the_unweighted_log_weights_leave_the_reliabilities_alone(self):
        obs = self.obs()
        belief = self.belief(cal={**self.cal, "keep_nats": 1e9, "max_hypotheses": 1000})
        for t in range(3):
            belief.observe(obs, [("camera", t), ("sonar", t)])
        self.assertEqual(len(belief.hyp_shape), 3)
        belief.reliability = {("sonar", 1): .5, ("camera", 2): .25}
        before = dict(belief.reliability)
        weighted = belief.log_weights(obs)
        unweighted = belief.log_weights(obs, reliability={})
        self.assertEqual(belief.reliability, before)
        self.assertTrue(np.array_equal(weighted, belief.log_weights(obs)))
        self.assertFalse(np.allclose(weighted - weighted.max(), unweighted - unweighted.max()))
        self.assertTrue(np.array_equal(unweighted, belief.log_weights(obs, reliability={("sonar", 1): 1.,
                                                                                         ("camera", 2): 1.})))


# ----------------------------------------------------------------------------- the runner's statistics helpers

class RunnerStatistics(unittest.TestCase):
    SETTINGS = {"bootstrap": {"replicates": 200, "seed": SEED}}
    K1_OK = {kind: {"pairs": 2, "k1_all_identical": True} for kind in ("camera", "sonar", "double")}

    def test_the_pair_contrast_is_revised_minus_committed_per_difference_pixel(self):
        pairs = []
        for k in range(6):
            run = {"difference_pixels": 10, "A": {"sse_commit": 4., "sse_revised": 1.},
                   "B": {"sse_commit": 2., "sse_revised": 1. + k % 2}}
            pairs.append({"runs": [run]})
        out = runner.metamer_pair_contrast({"camera": pairs}, "camera", self.SETTINGS)
        expected = (sum(1. + 1. + k % 2 for k in range(6)) - 6 * 6.) / (6 * 20.)
        self.assertAlmostEqual(out["estimate"], expected)
        self.assertEqual(out["pairs"], 6)
        self.assertLess(out["high"], 0.)
        self.assertEqual(runner.verdict(out, "R1_camera_wrong", self.K1_OK),
                         runner.PRIMARY["R1_camera_wrong"]["negative"])
        self.assertIn("not interpretable", runner.verdict(out, "R1_camera_wrong"))

    def test_detection_scores_the_disfavoured_member(self):
        def pair(commit_a, commit_b, surprise_a, surprise_b):   # the weighted surprise reversed: R4 must not read it
            member = lambda c, s: {"sse_commit": c, "max_surprise_unweighted": s, "max_surprise": -s}
            return {"runs": [{"A": member(commit_a, surprise_a), "B": member(commit_b, surprise_b)}]}
        records = {"camera": [pair(5., 1., 3., 1.), pair(1., 5., 0., 2.)], "sonar": [pair(2., 1., 9., 4.)]}
        out = runner.detection(records, self.SETTINGS)
        # within every pair the disfavoured member is the more surprising one (the primary); pooled over pairs,
        # disfavoured (3, 2, 9) against favoured (1, 0, 4) scores order 7 of 9 times (a secondary)
        self.assertEqual(out["estimate"], 1.)
        self.assertEqual((out["low"], out["high"], out["null"]), (1., 1., .5))
        self.assertAlmostEqual(out["pooled_auroc"]["estimate"], 7 / 9)
        self.assertEqual(out["by_kind"], {"camera": 1., "sonar": 1.})
        self.assertEqual((out["pairs"], out["pairs_by_kind"]), (3, {"camera": 2, "sonar": 1}))
        self.assertEqual(out["surprise"], "max_surprise_unweighted")
        self.assertEqual(runner.verdict(out, "R4_detection", self.K1_OK), runner.PRIMARY["R4_detection"]["positive"])
        self.assertEqual(runner.detection(records, self.SETTINGS, key="max_surprise")["estimate"], 0.)
        flipped = {"camera": [pair(5., 1., 1., 3.), pair(1., 5., 2., 2.)], "sonar": [pair(1., 1., 1., 2.)]}
        out = runner.detection(flipped, self.SETTINGS)                  # the commit tie is left out; a surprise tie
        self.assertEqual((out["estimate"], out["pairs"]), (.25, 2))      # scores 0.5

    def test_the_verdict_needs_k1_a_defined_bootstrap_and_the_effect_floor(self):
        def entry(estimate, low, high, defined=1., null=0.):
            return {"estimate": estimate, "low": low, "high": high, "bootstrap_replicates_defined": defined,
                    "null": null}
        six = runner.PRIMARY["R6_recovery_cost"]
        self.assertEqual(runner.verdict(entry(.01, .005, .015), "R6_recovery_cost"), six["positive"])
        self.assertEqual(runner.verdict(entry(-.01, -.015, -.005), "R6_recovery_cost"), six["negative"])
        self.assertIn("effect floor", runner.verdict(entry(.001, .0005, .0015), "R6_recovery_cost"))
        self.assertEqual(runner.verdict(entry(.01, -.005, .015), "R6_recovery_cost"),
                         "no difference detected at this precision")
        self.assertIn("undefined", runner.verdict(entry(.01, .005, .015, defined=.98), "R6_recovery_cost"))
        self.assertEqual(runner.verdict(entry(None, None, None), "R6_recovery_cost"), "undefined")
        one = entry(-.01, -.015, -.005)
        self.assertEqual(runner.verdict(one, "R1_camera_wrong", self.K1_OK),
                         runner.PRIMARY["R1_camera_wrong"]["negative"])
        failed = lambda kind: {**self.K1_OK, kind: {"pairs": 2, "k1_all_identical": False}}
        self.assertIn("not interpretable", runner.verdict(one, "R1_camera_wrong", failed("camera")))
        self.assertEqual(runner.verdict(one, "R1_camera_wrong", failed("sonar")),       # R1 reads the camera pairs
                         runner.PRIMARY["R1_camera_wrong"]["negative"])
        self.assertIn("not interpretable", runner.verdict(one, "R3_doubly_ambiguous", failed("double")))
        self.assertIn("not interpretable", runner.verdict(entry(.9, .8, 1., null=.5), "R4_detection", failed("sonar")))
        self.assertIn("effect floor", runner.verdict(entry(.53, .51, .56, null=.5), "R4_detection", self.K1_OK))
        self.assertEqual(set(runner.EFFECT_FLOOR), set(runner.PRIMARY))

    def test_r6_is_the_injected_wrong_belief_against_the_injected_right_one(self):
        n, s, bins, cells = 5, 2, runner.BINS, runner.ENGINE_CELLS
        rng = np.random.default_rng(np.random.SeedSequence([SEED, 21]))
        counts = rng.integers(1, 20, size=(n, s, bins)).astype(np.float64)
        sse = np.zeros((n, s, len(cells), bins))
        per_pixel = {"engine_injected_wrong": .3, "engine_injected_right": .1, "engine_batch_post": .9,
                     "engine_injected_wrong_worst": .7, "engine_sonar_first3": .2, "engine_camera_only": .25}
        for cell, value in per_pixel.items():
            sse[:, :, cells.index(cell)] = value * counts
        box, unseen = np.zeros(bins, dtype=bool), np.zeros(bins, dtype=bool)
        box[:bins // 2], unseen[bins // 2:] = True, True
        out = runner.scene_primaries({"engine_sse_last": sse, "counts_last": counts}, [],
                                     {"box": box, "camera_unseen_now": unseen}, runner.picks_of(self.SETTINGS, n))
        self.assertAlmostEqual(out["R6_recovery_cost"]["estimate"], .3 - .1)
        self.assertEqual([round(v, 9) for v in out["R6_recovery_cost"]["terms"]], [.3, .1])
        self.assertAlmostEqual(out["R5_acoustic_retention"]["estimate"], .2 - .25)
        self.assertEqual(runner.verdict(out["R6_recovery_cost"], "R6_recovery_cost"),
                         runner.PRIMARY["R6_recovery_cost"]["positive"])

    def test_verify_helpers(self):
        self.assertEqual(runner.settings_mismatch({"a": 1, "b": [1, 2]}, {"a": 1, "b": [1, 2]}), [])
        self.assertEqual(runner.settings_mismatch({"a": 1, "b": 2}, {"a": 1, "b": 3, "c": 0}), ["b", "c"])
        record = {"cpu_seconds": {"engine": 1.}, "evaluations": {"engine": 3}, "nested": [{"cpu_seconds": 2., "x": 1}]}
        self.assertEqual(runner.strip_seconds(record), {"evaluations": {"engine": 3}, "nested": [{"x": 1}]})
        self.assertEqual(runner.as_saved({"t": (1, np.float32(.5)), "n": np.nan}), {"t": [1, .5], "n": None})

    def test_verify_catches_a_changed_setting(self):
        fresh = runner.protocol_settings("smoke")
        self.assertEqual(runner.settings_mismatch(fresh, runner.protocol_settings("smoke")), [])
        tampered = json.loads(json.dumps(fresh))
        tampered["effect_floors"]["R6_recovery_cost"] = 0.
        tampered["analysis_code_sha256"]["experiments/stage_9_integrated.py"] = "0" * 64
        self.assertEqual(runner.settings_mismatch(tampered, fresh), ["analysis_code_sha256", "effect_floors"])

    def test_the_pilot_rule(self):
        def summary(half_width):
            return {"primaries": {cid: {"estimate": .01, "half_width": half_width} for cid in
                                  runner.PILOT_RULE["contrasts"]}}
        timing = {"context_seconds": 60., "scene_seconds": 360., "scenes": 6, "metamer_seconds": 120.,
                  "metamer_pairs": 8}
        # projected: 60 + 60 n + 120 x 64 / 8 = 1020 + 60 n seconds, so every candidate fits the 120-minute cap
        self.assertEqual(runner.projected_seconds(48, timing), 1020. + 60. * 48)
        # half-width .006 at 6 pilot scenes: precise where .006 sqrt(6 / n) <= .0025, n >= 34.56, so 48
        self.assertEqual(runner.pilot_rule(summary(.006), timing), (48, "precision rule met"))
        self.assertEqual(runner.pilot_rule(summary(.001), timing), (12, "precision rule met"))
        n, reason = runner.pilot_rule(summary(.1), timing)
        self.assertEqual(n, 48)
        self.assertIn("not met", reason)
        slow = dict(timing, scene_seconds=6 * 400.)                     # 1020 + 400 n <= 7200 only for n <= 15
        self.assertEqual(runner.pilot_rule(summary(.1), slow)[0], 12)
        heavy = dict(timing, metamer_seconds=1000.)                     # the metamers alone exceed the cap
        n, reason = runner.pilot_rule(summary(.001), heavy)
        self.assertIn("FLAG", reason)

    def test_the_edge_rule_extends_only_at_an_edge(self):
        corner = {"tau_camera": 10., "tau_sonar": 20., "floor": .02, "beta": .05, "gamma": .1}
        grid, extended = runner.extended_grid(runner.GRID, corner)
        self.assertEqual(extended, {"tau_camera": "low", "tau_sonar": "high", "floor": "high", "prior": "high"})
        self.assertEqual((grid["tau_camera"][0], grid["tau_sonar"][-1], grid["floor"][-1], grid["prior"][-1]),
                         (round(10. / 3, 12), 60., .08, [.1, .2]))
        self.assertEqual(runner.on_edge(grid, corner), [])
        inside = {"tau_camera": 30., "tau_sonar": 6., "floor": .005, "beta": 0., "gamma": 0.}
        grid, extended = runner.extended_grid(runner.GRID, inside, ("floor", "prior"))
        self.assertEqual(extended, {"floor": "low"})                     # the zero prior is a hard bound
        self.assertEqual(runner.on_edge(runner.GRID, inside), ["floor (low)"])
        grid, extended = runner.extended_grid(runner.GRID, corner, ("prior",))   # only the search's dimensions
        self.assertEqual(extended, {"prior": "high"})
        self.assertEqual(grid["tau_camera"], runner.GRID["tau_camera"])


# ----------------------------------------------------------------------------- leakage (public inputs only)

class Leakage(unittest.TestCase):
    """The engine's inference reads public inputs only. On an exact metamer pair the target sensor's packets are bit
    identical, so the commit phase (that sensor alone) must give bit-identical beliefs; the other sensor then differs
    and so may the revision. POSITIVE CONTROL: smuggling the latent occupancy into the camera frames is caught."""

    @classmethod
    def setUpClass(cls):
        arms, chosen = runner.sweep_checkpoints()
        runner.sequence_init(runner.SMOKE_CALIBRATION_RUN, arms[chosen])
        shapes = unit_shapes(64)
        cls.pairs = {kind: first_pair(kind, 0, shapes) for kind in ("camera", "sonar")}
        cls.members = {kind: metamer_task((a, b)) for kind, (a, b, _) in cls.pairs.items()}

    def test_inference_entry_points_take_public_bundles_only(self):
        self.assertEqual(list(inspect.signature(runner.engine_outputs).parameters), ["public"])
        self.assertEqual(list(inspect.signature(runner.commit_revise).parameters), ["member", "first_sensor"])
        ma, _ = self.members["camera"]
        self.assertEqual(set(runner.member_public(ma)), {"frames", "masks", "features"})

    def test_the_commit_phase_is_identical_on_exact_metamers(self):
        for kind, sensor_set in (("camera", runner.OPTICAL), ("sonar", runner.ACOUSTIC)):
            ma, mb = self.members[kind]
            self.assertTrue(sensor_identical(ma, mb, kind, sensor_set), kind)
            a = runner.commit_revise(runner.member_public(ma), kind)
            b = runner.commit_revise(runner.member_public(mb), kind)
            self.assertTrue(np.array_equal(a["commit"], b["commit"]), kind)
            self.assertTrue(np.array_equal(a["trunk_commit"], b["trunk_commit"]), kind)
            self.assertEqual(a["evaluations_commit"], b["evaluations_commit"], kind)

    def test_single_sensor_cells_are_identical_on_exact_metamers(self):
        """run_cell (streaming, proposals, imagination and arbitration) with the fooled sensor alone: the maps, the
        forecasts and the arbitration log are bit-identical on the two members."""
        for kind, (camera, sonar), name in (("camera", (runner.ON, runner.OFF), "camera_only"),
                                            ("sonar", (runner.OFF, runner.ON), "sonar_only")):
            outs = []
            for member in self.members[kind]:
                public = runner.member_public(member)
                obs = runner.observations(public["frames"], public["masks"], public["features"])
                passes = runner.trunk_passes(runner.SEQ_WORKER["trunk"], {name: (public["frames"], public["masks"],
                                                                                 public["features"], camera, sonar)})
                outs.append(runner.run_cell(obs, passes, name, camera, sonar, forecast_at=runner.FORECAST_NOW)[0])
            a, b = outs
            self.assertTrue(np.array_equal(a["maps"], b["maps"]), kind)
            self.assertEqual(a["arbitration"], b["arbitration"], kind)
            self.assertEqual([r for r in a["records"]], [r for r in b["records"]], kind)
            for variant in ("belief", "frozen"):
                for key in ("occupancy", "camera", "mask"):
                    self.assertTrue(np.array_equal(a["forecast"][variant][key], b["forecast"][variant][key]),
                                    (kind, variant, key))
                for pose in a["forecast"][variant]["sonar"]:
                    self.assertTrue(np.array_equal(a["forecast"][variant]["sonar"][pose],
                                                   b["forecast"][variant]["sonar"][pose]), (kind, variant, pose))

    def test_positive_control_the_privileged_oracle_reads_the_evaluator_truth(self):
        """The PRIVILEGED oracle cells change when only the evaluator's truth changes; every other engine cell comes
        from engine_outputs(public), which never receives the evaluator."""
        (a, _, _), (ma, _) = self.pairs["camera"], self.members["camera"]
        west, northeast, *_ = runner.extra_render_task((a, ma["camera"]["low"].frames, ma["camera"]["low"].masks, []))
        public = {"frames": {"low": ma["camera"]["low"].frames}, "masks": {"low": ma["camera"]["low"].masks},
                  "features": {"standard": ma["features"]["standard"], "west": west, "northeast": northeast},
                  "random_poses": list(runner.POSE_ORDER) * (runner.T // 3)}
        low = (public["frames"]["low"], public["masks"]["low"], public["features"]["standard"])
        passes = runner.trunk_passes(runner.SEQ_WORKER["trunk"], {"camera_only": (*low, runner.ON, runner.OFF),
                                                                  "camera_first3_only": (*low, runner.first(3),
                                                                                         runner.OFF)})
        truth = np.asarray(a.occupancy, dtype=bool)
        box = np.ones(truth.shape, dtype=bool)
        plain = runner.privileged_outputs(public, {"truth": truth, "box": box}, passes)
        moved = runner.privileged_outputs(public, {"truth": np.roll(truth, 9, axis=-1), "box": box}, passes)
        self.assertEqual(set(plain), {"active_oracle_PRIVILEGED", "active_first3_oracle_PRIVILEGED"})
        self.assertTrue(any(plain[c]["poses"] != moved[c]["poses"] or not np.array_equal(plain[c]["maps"],
                                                                                         moved[c]["maps"])
                            for c in plain))
        self.assertNotIn("evaluator", inspect.signature(runner.engine_outputs).parameters)

    def test_positive_control_a_leak_of_the_latent_is_caught(self):
        (a, b, _), (ma, mb) = self.pairs["camera"], self.members["camera"]
        original = runner.observations
        truth = {}

        def leaky(frames, masks, features, *args, **kwargs):   # POSITIVE CONTROL: the latent occupancy shown as
            frames, hidden = np.array(frames), truth["now"] > 0     # valid red pixels, also where the strip hides it
            frames[..., 0] = np.where(hidden, 1., frames[..., 0])
            return original(frames, np.asarray(masks) | hidden, features, *args, **kwargs)

        runner.observations = leaky
        try:
            outs = []
            for latent, member in ((a, ma), (b, mb)):
                truth["now"] = np.asarray(latent.occupancy, dtype=np.float32)
                outs.append(runner.commit_revise(runner.member_public(member), "camera")["commit"])
        finally:
            runner.observations = original
        self.assertFalse(np.array_equal(outs[0], outs[1]))


SUPERSEDED_PILOT = "results/stage_9_integrated/pilot_20261208"     # a saved run: the summary's input format


class EmptySupportEndToEnd(unittest.TestCase):
    """The first test run stopped in engine_outputs' cross-modal step on a camera-only belief with no hypothesis
    (AMENDMENT_1.md). Here the sequence's own camera-only trunk pass is emptied (p = 0, heads 0: no frame anchors, so
    nothing is proposed; the partner's pass is left alone); the support is asserted empty, and engine_outputs, the
    PRIVILEGED oracle cells, score_sequence, a metamer pair whose commits are emptied, and the summary must complete
    with the empty scene as an empty support's prediction. In process: the patch reaches every trunk call (the run's
    spawn pools are not used)."""

    @classmethod
    def setUpClass(cls):
        arms, chosen = runner.sweep_checkpoints()
        runner.sequence_init(runner.SMOKE_CALIBRATION_RUN, arms[chosen])
        episodes = []
        for index, shape in enumerate(unit_shapes(2)):
            frames, masks, features, occupancy, _, _, positions = joint_episode_task((SEED, index, shape))
            episodes.append((frames, masks, features, np.asarray(occupancy, dtype=bool), positions,
                             grammar_episode(SEED, index, shape)))
        own, partner = episodes
        frames, masks, features, truth, positions, latent = own
        west, northeast, f_frames, f_masks, f_features, _ = runner.extra_render_task((latent, frames, masks, []))
        cls.public = {"frames": {"low": frames, "high": frames}, "masks": {"low": masks, "high": masks},
                      "features": {"standard": features, "degraded": features, "west": west, "northeast": northeast},
                      "partner": {"frames": partner[0], "masks": partner[1], "features": partner[2]},
                      "faulted": {"frames": f_frames, "masks": f_masks, "features": f_features},
                      "random_poses": list(runner.POSE_ORDER) * (runner.T // len(runner.POSE_ORDER))}
        no_faults = {(s, t): False for s in ("camera", "sonar") for t in range(runner.T)}
        cls.evaluator = {"truth": truth, "bins": np.zeros(truth.shape, dtype=np.int64),
                         "box": runner.box_of(positions, masks), "fault_labels": no_faults, "fault_parameters": []}
        original, emptied = runner.trunk_passes, set()

        def emptying(model, encodings):
            passes = original(model, encodings)
            for name in passes:
                if (name, id(encodings[name][0])) in emptied:
                    p, heads, camera_seen, sonar_seen = passes[name]
                    passes[name] = (np.zeros_like(p), None if heads is None else np.zeros_like(heads), camera_seen,
                                    sonar_seen)
            return passes

        runner.trunk_passes = emptying
        try:
            emptied.add(("camera_only", id(frames)))
            cls.outputs, passes = runner.engine_outputs(cls.public)
            cls.outputs.update(runner.privileged_outputs(cls.public, cls.evaluator, passes))
            emptied.clear()
            emptied.update({("commit", id(frames)), ("commit", id(partner[0]))})
            members = [{"frames": e[0], "masks": e[1], "features": e[2]} for e in episodes]
            boxes = (cls.evaluator["box"], runner.box_of(partner[4], partner[1]))
            cls.metamer_entries = runner.metamer_task_engine(("camera", *members, truth, partner[3], *boxes))
            emptied.clear()                     # every pass of both members: the belief never holds a hypothesis
            for e in episodes:
                emptied.update((name, id(e[0])) for name in ["commit"] + [f"reveal{k}" for k in range(runner.T)])
            cls.never_entries = runner.metamer_task_engine(("sonar", *members, truth, partner[3], *boxes))
        finally:
            runner.trunk_passes = original
        cls.scored = runner.score_sequence(cls.outputs, cls.public, cls.evaluator)
        # an empty joint belief at the forecast frame and at the end: its coverage and forecast scores
        obs = runner.observations(frames, masks, features)
        belief = Belief(runner.SEQ_WORKER["sensors"], runner.SEQ_WORKER["cal"])
        steps = [belief.observe(obs, [("camera", t), ("sonar", t)]) for t in range(runner.T)]
        assert not len(belief.hyp_shape)
        now = runner.FORECAST_NOW
        engine = {**cls.outputs["engine"], "support": runner.support_summary(belief, obs), "records": steps,
                  "forecast": {"belief": belief.forecast(obs, range(now + 1, runner.T), now),
                               "frozen": belief.forecast(obs, range(now + 1, runner.T), now, frozen=True)}}
        cls.scored_empty_joint = runner.score_sequence({**cls.outputs, "engine": engine}, cls.public, cls.evaluator)

    def test_the_camera_only_support_is_empty_and_the_joint_one_is_not(self):
        self.assertEqual(self.outputs["engine_camera_only"]["hypotheses"], 0)
        self.assertFalse(self.outputs["engine_camera_only"]["maps"].any())
        self.assertGreater(self.outputs["engine"]["hypotheses"], 0)
        self.assertEqual(self.scored["final_support"]["engine_camera_only"], 0)
        self.assertGreater(self.scored["final_support"]["engine"], 0)
        self.assertEqual(set(self.scored["final_support"]), set(runner.ENGINE_CELLS))
        self.assertEqual(len(self.scored["support_by_step"]), runner.T)
        self.assertEqual(set(self.scored["injected_support"]), set(runner.INJECTION_CELLS))
        self.assertTrue(all(v > 0 for v in self.scored["injected_support"].values()))

    def test_the_cross_modal_score_of_an_empty_camera_belief_is_the_empty_scene_score(self):
        cm = self.outputs["cross_modal"]
        self.assertEqual(cm["matched_support"], 0)
        self.assertGreater(cm["partner_support"], 0)
        sensors = runner.SEQ_WORKER["sensors"]
        engine, table = sensors["engines"]["south"], sensors["tables"]["south"]
        codes = engine.regions(np.zeros((1, 64, 64), dtype=bool)).reshape(-1).astype(np.int64)
        p = np.exp(table.log_p[engine.band.ravel(), codes]).reshape(64, 64, -1)
        covered = runner.COVERAGE > 0
        expected = runner.sonar_log_score(np.broadcast_to(p, (runner.T, *p.shape)),
                                          runner.intensity_bins(self.public["features"]["standard"]), covered)
        self.assertTrue(np.isclose(cm["matched"], expected, rtol=1e-12, atol=0.), (cm["matched"], expected))
        self.assertTrue(np.isfinite(cm["partner"]))
        self.assertEqual(cm["count"], float(covered.sum() * runner.T))
        self.assertEqual(self.scored["cross_modal"], cm)

    def test_the_pose_choice_on_an_empty_support_falls_to_the_public_order(self):
        """The camera_all active runs read the same (emptied) camera-only pass: no hypothesis, every pose ties."""
        for cell in ("active_eig", "active_oracle_PRIVILEGED"):
            self.assertEqual(self.outputs[cell]["hypotheses"], 0, cell)
        self.assertEqual(self.outputs["active_eig"]["poses"], [runner.POSE_ORDER[0]] * runner.T)
        self.assertGreater(self.outputs["active_first3_eig"]["hypotheses"], 0)

    def test_an_empty_commit_is_revised_from_nothing(self):
        (entry,) = self.metamer_entries
        for member in ("A", "B"):
            e = entry[member]
            self.assertEqual(e["p_commit"], 0.)                         # the committed belief is the empty scene
            self.assertIsNone(e["first_surprise"])                      # nothing was held when the sonar arrived
            self.assertIsNone(e["first_surprise_unweighted"])
            self.assertEqual(e["lineage"][0]["mass_held"], 0.)
            self.assertEqual(e["commit_support"], 0)
            self.assertGreater(e["lineage"][-1]["hypotheses"], 0)       # the reveal proposes
        runner.as_saved(self.metamer_entries)

    def test_a_belief_that_never_holds_a_hypothesis_leaves_detection_undefined(self):
        (entry,) = self.never_entries
        for member in ("A", "B"):
            e = entry[member]
            self.assertIsNone(e["max_surprise"])
            self.assertIsNone(e["max_surprise_unweighted"])
            self.assertEqual((e["p_commit"], e["p_revised"]), (0., 0.))
            self.assertEqual(e["lineage"][-1]["hypotheses"], 0)
            self.assertEqual((e["mass_on_A"], e["mass_on_B"]), (0., 0.))
        out = runner.detection({"sonar": [{"runs": runner.as_saved(self.never_entries)}]}, RunnerStatistics.SETTINGS)
        self.assertEqual((out["pairs"], out["estimate"]), (0, None))
        self.assertEqual(runner.verdict(out, "R4_detection", RunnerStatistics.K1_OK), "undefined")

    def test_an_empty_joint_belief_scores(self):
        coverage = self.scored_empty_joint["coverage"]
        self.assertEqual(coverage, {"exact_in_support": False, "mass_on_truth": 0., "best_last_iou": 0.,
                                    "support_size": 0})
        self.assertEqual(self.scored_empty_joint["support_by_step"], [0] * runner.T)
        self.assertEqual(self.scored_empty_joint["surprise"], [None] * runner.T)
        forecast = self.scored_empty_joint["forecast"]
        for key in ("occupancy_belief", "occupancy_frozen", "sonar_belief", "sonar_frozen", "camera_belief"):
            self.assertTrue(np.all(np.isfinite(forecast[key])), key)

    def test_the_summary_builds_with_empty_supports(self):
        """The superseded pilot's saved records (written before the support records existed: every support there
        is set to 1) with this class's empty-support records injected; the summary must build and count them."""
        folder = ROOT / SUPERSEDED_PILOT
        settings = json.loads((folder / "settings_used.json").read_text())
        settings["bootstrap"] = {**settings["bootstrap"], "replicates": 200}
        raw = dict(np.load(folder / "raw.npz"))
        records = json.loads((folder / "records.json").read_text())
        metamers = json.loads((folder / "metamers.json").read_text())
        for scene in records["sequences"]:
            for s in scene:
                s["final_support"] = {cell: 1 for cell in runner.ENGINE_CELLS}
                s["cross_modal"] = {**s["cross_modal"], "matched_support": 1, "partner_support": 1}
                s["support_by_step"] = [1] * runner.T
                s["injected_support"] = {cell: 1 for cell in runner.INJECTION_CELLS}
        for kind in metamers[0]:
            for r in metamers[0][kind]:
                for e in r["runs"]:
                    for m in ("A", "B"):
                        e[m]["commit_support"] = 1
        empty_camera, empty_joint = runner.as_saved(self.scored), runner.as_saved(self.scored_empty_joint)
        first, second = records["sequences"][0][:2]
        first.update(cross_modal=empty_camera["cross_modal"], final_support=empty_camera["final_support"])
        second.update(coverage=empty_joint["coverage"], forecast=empty_joint["forecast"],
                      support_by_step=empty_joint["support_by_step"])
        metamers[0]["camera"][0]["runs"] = runner.as_saved(self.metamer_entries)
        metamers[0]["sonar"][0]["runs"] = runner.as_saved(self.never_entries)
        summary = runner.as_saved(runner.summarize(raw, {**records, "metamers": metamers}, settings))
        n = sum(len(scene) for scene in records["sequences"])
        empty = summary["secondary"]["empty_support"]
        self.assertAlmostEqual(empty["by_cell"]["engine_camera_only"], 1 / n)
        self.assertAlmostEqual(empty["by_cell"]["engine"], 0.)
        self.assertAlmostEqual(empty["cross_modal_matched"], 1 / n)
        self.assertAlmostEqual(empty["cross_modal_partner"], 0.)
        self.assertAlmostEqual(empty["engine_at_forecast_frame"], 1 / n)
        self.assertEqual(empty["injected"], {cell: 0. for cell in runner.INJECTION_CELLS})
        for kind in ("camera", "sonar"):
            runs = sum(len(r["runs"]) for r in metamers[0][kind])
            self.assertAlmostEqual(empty["metamer_commit"][kind], 2 / (2 * runs), msg=kind)
        self.assertAlmostEqual(empty["metamer_commit"]["double"], 0.)
        cross = summary["secondary"]["cross_modal_camera_to_sonar"]
        found = cross["both_beliefs_non_empty"]
        self.assertAlmostEqual(found["share_of_sequences"], (n - 1) / n)
        for key in ("matched_log_score_per_pixel", "partner_log_score_per_pixel", "matched_minus_partner"):
            self.assertTrue(np.isfinite(cross[key]["estimate"]), key)
            self.assertTrue(np.isfinite(found[key]["estimate"]), key)
        self.assertEqual(summary["primaries"]["R4_detection"]["pairs"],
                         json.loads((folder / "summary.json").read_text())["primaries"]["R4_detection"]["pairs"] - 1)
        # the restricted estimates: the two injected pairs committed nothing; the emptied camera-only pass leaves the
        # camera_all active runs of one sequence empty
        held = summary["secondary"]["metamers_with_non_empty_commits"]
        pairs = {kind: len(metamers[0][kind]) for kind in ("camera", "sonar", "double")}
        self.assertEqual(held["share_of_pairs"], {"camera": (pairs["camera"] - 1) / pairs["camera"],
                                                  "sonar": (pairs["sonar"] - 1) / pairs["sonar"], "double": 1.})
        self.assertEqual(held["R1_camera_wrong"]["pairs"], pairs["camera"] - 1)
        self.assertEqual(held["R3_doubly_ambiguous"], summary["primaries"]["R3_doubly_ambiguous"])
        active = summary["secondary"]["active"]
        self.assertAlmostEqual(active["camera_all"]["non_empty"]["share_of_sequences"], (n - 1) / n)
        self.assertAlmostEqual(active["camera_first3"]["non_empty"]["share_of_sequences"], 1.)
        first3 = active["camera_first3"]
        self.assertEqual(first3["non_empty"]["eig_minus_south"], first3["eig_minus_south"])     # nothing left out
        for protocol in ("camera_all", "camera_first3"):
            self.assertTrue(np.isfinite(active[protocol]["non_empty"]["eig_minus_random_last"]["estimate"]), protocol)
        self.assertEqual(set(summary["primaries"]), set(runner.PRIMARY))


# ----------------------------------------------------------------------------- seeds (fresh, scanned both ways)

ROOT = training.ROOT
EARLIER_SEEDS = set(EARLIER_THAN_9_2) | set(STAGE_9_2_SEEDS)
NEW_SEEDS = [runner.TEST_SEED_9_INT, runner.TEST_SHAPES_SEED_9_INT, runner.METAMER_SEED_9_INT,
             runner.METAMER_SHAPES_SEED_9_INT, runner.CALIBRATION_EPISODE_SEED_9_INT, runner.TEST_FAULT_SEED_9_INT,
             runner.ACTIVE_SEED_9_INT, runner.BOOTSTRAP_SEED_9_INT, *runner.EVAL_SMOKE_SEEDS_9_INT.values(),
             *training.TRUNK_SEEDS_9_INT, training.SELECTION_SEED_9_INT, training.DROPOUT_SEED_9_INT,
             training.FAULT_SEED_9_INT, training.CALIBRATION_METAMER_SEED_9_INT, training.CALIBRATION_FAULT_SEED_9_INT,
             *training.SMOKE_SEEDS_9_INT.values(), training.SMOKE_SEEDS_9_INT["smoke_faults"] + 1]
SCANNED = (".py", ".json", ".md", ".txt", ".log", ".full", ".earlier", ".stage7", ".sh")
OWN_FILES = training.OWN_FILES


def scanned_files(own):
    """Every scanned text file under src, experiments, tests, research and results: the campaign's own (own=True) or
    every other one (own=False)."""
    for folder in ("src", "experiments", "tests", "research", "results"):
        for path in (ROOT / folder).rglob("*"):
            name = str(path.relative_to(ROOT))
            if (path.is_file() and path.suffix in SCANNED and "__pycache__" not in path.parts
                    and name.startswith(OWN_FILES) == own):
                yield name, path


class SeedTests(unittest.TestCase):
    """The campaign's seeds are fresh and scanned in both directions: no new seed in any earlier file or in the living
    Stage 9 documents, and no earlier seed in any file of the campaign. Earlier seeds are imported by name from the
    Stage 9.2 tests, which chain back to Stage 7. Added after the test run (an integrity check, not analysis code; the
    test file is not pinned by the frozen protocol)."""

    def test_new_modules_hold_no_seed_literal(self):
        for name in ("src/underwater_world_belief.py", "src/underwater_world_sensors.py",
                     "src/underwater_world_arbitration.py", "src/underwater_world_trunk.py", training.MODAL_SCRIPT):
            for line in (ROOT / name).read_text().splitlines():
                self.assertIsNone(re.search(r"(?<![\w.])\d{5,7}(?![\w.])", line), (name, line))

    def test_earlier_seed_set_covers_stage_9_2(self):
        self.assertTrue(set(STAGE_9_2_SEEDS) <= EARLIER_SEEDS)
        self.assertTrue(set(EARLIER_THAN_9_2) <= EARLIER_SEEDS)

    def test_new_seeds_are_fresh(self):
        self.assertEqual(len(NEW_SEEDS), len(set(NEW_SEEDS)))
        self.assertTrue(set(NEW_SEEDS).isdisjoint(EARLIER_SEEDS))
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in NEW_SEEDS) + r")\b")
        hits = [name for name, path in scanned_files(own=False) if pattern.search(path.read_text(errors="ignore"))]
        self.assertEqual(hits, [])

    def test_no_new_seed_in_the_living_documents(self):
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in NEW_SEEDS) + r")\b")
        for name in ("research/stage_9/ROADMAP.md", "research/stage_9/PROGRESS.md"):
            self.assertIsNone(pattern.search((ROOT / name).read_text()), name)

    def test_no_earlier_seed_inside_identifiers_of_campaign_files(self):
        # Digit boundaries, so instance names such as fusion_s<seed> are caught. Only pinned checkpoint file names
        # (<kind>_seed<seed>.pt) may carry an earlier seed. The protected snapshot is skipped by design (it lists the
        # earlier files' names and digests), and so are the chained final-checks logs of earlier stages
        # (research/stage_9_integrated/<log>.earlier*), which are those frozen scripts' verbatim output. SHA-256
        # digests are removed first.
        pattern = re.compile(r"(?<!\d)(" + "|".join(str(s) for s in sorted(EARLIER_SEEDS)) + r")(?!\d)")
        allowed = re.compile(r"[A-Za-z_]*seed\d+\.pt|\b[0-9a-f]{16,}\b|\b[0-9a-f]{8}…")
        hits = []
        for name, path in scanned_files(own=True):
            earlier_log = name.startswith("research/stage_9_integrated/") and ".log.earlier" in name
            if path != training.MANIFEST and not earlier_log:
                if pattern.search(allowed.sub("", path.read_text(errors="ignore"))):
                    hits.append(name)
        self.assertEqual(hits, [])

    def test_no_earlier_seed_literal_in_campaign_files(self):
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in sorted(EARLIER_SEEDS)) + r")\b")
        hits = [name for name, path in scanned_files(own=True)
                if path != training.MANIFEST and pattern.search(path.read_text(errors="ignore"))]
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
