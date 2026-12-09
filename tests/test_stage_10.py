"""Unit tests of the Stage 10.1-10.3 real-data prototype (SOVIS): the partition guard and the fixed measurement rules,
the emission fit (EM recovery, the degenerate-class merge, PIT uniformity), the engine's class algebra and copies, the
evaluation harness's causality and its leakage test with a positive control (a withheld sensor never reaches the
model; altering a delivered sensor does change the predictions; the structure-free grid has no cross-modal path), the
partners, the clip bootstrap, the integrity checks (protected files, fresh seeds scanned both ways, no seed literal in
the modules, standard-library launchers) and a privacy scan.

Everything runs on synthetic dives built here: no SOVIS data is read, and nothing is downloaded.

Run: PYTHONPATH=src:. .venv/bin/python -m unittest tests.test_stage_10
"""
import ast
import copy
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

import numpy as np

from src import realsea_data as D
from src import realsea_sonar as SON
from src import realsea_world as W
import experiments.stage_10 as s10
import experiments.stage_10_cache as cache
import experiments.stage_10_eval as ev
import experiments.stage_10_run as run
import experiments.stage_10_confirm as confirm
import experiments.stage_10_demo as demo
import experiments.stage_10_demo_app as demo_app
from tests.test_stage_9_integrated import EARLIER_SEEDS as EARLIER_THAN_9_INT, NEW_SEEDS as STAGE_9_INT_SEEDS

S, R, B = W.S, W.R, W.B
ROOT = s10.ROOT


# ----------------------------------------------------------------------------- synthetic fixtures

def k3_model():
    """A three-class emission model in the fitted file's format (constant over columns)."""
    grp = {"rates": [[.01] * R, [.4] * R, [.9] * R], "priors": [[.7] * R, [.15] * R, [.15] * R],
           "lam": [[0] * R] * 3, "windows": [999] * R, "fallback": [False] * R, "merged": [False] * R}
    return {"format": "classes", "version": "test",
            "sonar": {"format": "classes", "K": 3, "window": 6, "groups": {"m1g2": grp}, "pooled": grp},
            "camera": {"format": "classes", "K": 3, "window": 6, "rates": [[.01] * B, [.35] * B, [.9] * B],
                       "priors": [[.8] * B, [.1] * B, [.1] * B], "lam": [[0] * B] * 3, "windows": [999] * B},
            "persistence": {"sonar": {"eps0": [.04] * R, "eps1": [.3] * R},
                            "camera": {"eps0": [.03] * B, "eps1": [.4] * B}},
            "tempering": {"sonar": 3.97, "camera": 2.73}}


def synthetic_dive(name="synthetic", seconds=20.0, seed=0, altitude=lambda t: 1.5, turn_deg_s=1.0, pitch=10.0,
                   tilt=-20.0, camera_shift_s=0.0, heading0=100.0):
    """A dive with a seabed at altitude(t): sonar returns from its onset, camera texture below the linked band."""
    rng = np.random.default_rng(seed)
    tp = np.arange(0, seconds, 1 / 14.7)
    tf = np.arange(0.03, seconds, 1 / 9.4)
    cells = []
    for t in tp:
        onset = W.surface_onset_log(altitude(t), 0.0, pitch, 1)
        occ = np.zeros((S, R), bool)
        for s in range(S):
            if np.isfinite(onset[s]) and onset[s] < W.LOG_EDGES[-1]:
                r0 = int(W.range_bin(onset[s]))
                occ[s, r0:r0 + 6] = True
        e = np.where(occ, rng.random((S, R)) < .7, rng.random((S, R)) < .05)
        cells.append(np.where(e, 200, 10).astype(np.uint8))       # threshold max(4 x 5, 40 x 1) = 40
    weber = []
    for t in tf:
        top, _ = W.link_band(altitude(t), {"tilt": tilt, "pitch": pitch}, W.DEFAULTS["link"])
        occ = np.zeros((S, B), bool)
        occ[:, (np.arange(1, B + 1) - top) > .5] = True
        e = np.where(occ, rng.random((S, B)) < .6, rng.random((S, B)) < .03)
        weber.append(np.where(e, .1, 0.).astype(np.float16))
    n, m = len(tp), len(tf)
    pings = {"ping_id": np.arange(n), "t": tp, "mode": np.ones(n, int), "gain": np.full(n, 100.0),
             "last_bin": np.full(n, R - 1), "p10": np.full(n, 5.0), "pitch_deg": np.full(n, pitch),
             "duplicate_of_previous": np.zeros(n, bool), "cells": np.array(cells),
             "range_setting_m": np.full(n, 15.0), "p50": np.full(n, 10.0)}
    frames = {"t_sonar_clock": tf, "t_camera": tf + 1.0, "heading_deg": (heading0 + turn_deg_s * tf) % 360,
              "tilt_deg": np.full(m, tilt), "weber": np.array(weber), "lum_mean": np.full(m, .3),
              "lum_std": np.full(m, .1), "depth_m": np.full(m, 5.0), "segment": np.zeros(m, int),
              "sync_lag_s": np.ones(m), "frame_id": np.arange(m).astype(str)}
    dive = ev.Dive(name, camera_shift_s=camera_shift_s, arrays=(pings, frames, {}))
    dive.part = "all"
    return dive


def warm(model, dive, t1):
    for t, kind, i in dive.stream(0.0, t1):
        ev._deliver(model, dive, kind, i, t, dive.heading_at(t))
    return model


def recorded_predictions(model, dive, future, t_probe, deliver, sensor, partner=None):
    """The predictions fork_probe scores for `sensor`, in order."""
    out = []
    original = ev.Scores.add

    def add(self, key, prob, events, mask):
        if key[3] == sensor and prob is not None:
            out.append(np.array(prob, copy=True))
        return original(self, key, prob, events, mask)

    with mock.patch.object(ev.Scores, "add", add):
        ev.fork_probe(ev.Scores(), "clip", "condition", model, dive, future, t_probe, deliver=deliver, partner=partner)
    return out


# ----------------------------------------------------------------------------- data conventions

class DataTests(unittest.TestCase):
    def test_partitions_are_disjoint_and_keyed_by_session(self):
        self.assertTrue(set(D.DEVELOPMENT).isdisjoint(D.SEALED))
        self.assertEqual(len(D.ALL_SESSIONS), len(set(D.ALL_SESSIONS)))
        self.assertEqual(set(D.ROLE), set(D.ALL_SESSIONS))
        # the fish-test dive's frames sit in the released train split, but its session is sealed
        fish_test = D.SEALED_FISH[0]
        self.assertEqual(D.file_sessions(f"data/frames/train/{fish_test}-000.parquet"), (fish_test,))
        self.assertEqual(D.file_sessions("data/fish/test.parquet"), D.SEALED_FISH)

    def test_sealed_reads_need_the_confirmatory_mode_and_the_shipped_protocols_digest(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "protocol.json"
            with mock.patch.object(D, "PROTOCOL_PATH", path):
                for dive in D.SEALED:
                    with self.assertRaises(D.SealedError):
                        D.check_access([dive], "development")
                    with self.assertRaises(D.SealedError):
                        D.check_access([dive], "confirmatory")
                    with self.assertRaises(D.SealedError):          # no frozen protocol shipped yet
                        D.check_access([dive], "confirmatory", protocol_sha256="0" * 64)
                digest = tiny_protocol(path)
                for dive in D.SEALED:
                    with self.assertRaises(D.SealedError):          # a digest that is not the shipped protocol's
                        D.check_access([dive], "confirmatory", protocol_sha256="0" * 64)
                    self.assertTrue(D.check_access([dive], "confirmatory", protocol_sha256=digest))
        self.assertTrue(D.check_access(list(D.DEVELOPMENT), "development"))
        with self.assertRaises(ValueError):
            D.check_access(list(D.DEVELOPMENT), "anything")

    def test_pings_are_put_in_time_order_before_duplicates_are_marked(self):
        t = np.array([0.0, 0.2, 0.1, 0.3, 0.3])
        ids = np.array([1, 3, 2, 4, 4])
        digests = [b"a", b"b", b"b", b"c", b"c"]               # file order: 1 a, 3 b, 2 b, 4 c, 4 c (repeated row)
        arrays, info = cache.order_pings({"t": t, "ping_id": ids}, digests, "d")
        self.assertEqual(arrays["ping_id"].tolist(), [1, 2, 3, 4])
        self.assertEqual(arrays["duplicate_of_previous"].tolist(), [False, False, True, False])
        self.assertEqual(info, {"file_order_sorted": False, "repeated_rows_dropped": 1})
        with self.assertRaises(ValueError):                    # a repeated ID with another image stops the build
            cache.order_pings({"t": t, "ping_id": ids}, digests[:4] + [b"d"], "d")
        with self.assertRaises(ValueError):                    # ... and so does one with another timestamp
            cache.order_pings({"t": np.array([0.0, 0.1, 0.2]), "ping_id": np.array([1, 1, 2])}, [b"a", b"a", b"b"],
                              "d")

    def test_sonar_event_rule(self):
        cells = np.full((S, R), 30, np.uint8)
        cells[3, 5] = 41
        cells[4, 25] = 200
        events, observed = D.sonar_events(cells, last_bin=20, p10=5.0, gain_percent=100.0)
        self.assertTrue(events[3, 5])                     # above max(4 x 5, 40)
        self.assertFalse(events[0, 0])                    # 30 < 40
        self.assertFalse(events[4, 25] or observed[4, 25])   # beyond the last observed bin
        events, _ = D.sonar_events(cells, last_bin=R - 1, p10=12.0, gain_percent=100.0)
        self.assertFalse(events[3, 5])                    # 41 < 4 x 12
        self.assertTrue(np.array_equal(D.camera_events(np.array([.02, .031])), [False, True]))

    def test_lens_round_trip(self):
        x = np.linspace(50, 1675, 30)
        self.assertLess(np.abs(D.bearing_to_camera_x(D.camera_x_to_bearing(x)) - x).max(), 0.05)

    def test_clips_runs_and_horizons(self):
        self.assertEqual(ev.clip_windows(0.0, 20.0), [(2.0, 7.0), (8.0, 13.0), (14.0, 19.0)])
        self.assertEqual([ev.horizon_bin(x) for x in (0.2, 0.5, 0.51, 1.0, 2.0, 2.01)],
                         ["h0", "h0", "h1", "h1", "h2", None])
        pings = {"t": np.r_[np.arange(0, 10, .07), np.arange(12, 20, .07)]}
        frames = {"t_sonar_clock": np.arange(0, 20, .1)}
        self.assertEqual(len(ev.runs(pings, frames)), 2)     # a 2-s ping gap breaks the run


# ----------------------------------------------------------------------------- the emission fit

class EmissionTests(unittest.TestCase):
    def test_em_recovers_a_three_class_mixture(self):
        rng = np.random.default_rng(s10.PIT_SEED_10)
        rates, priors, n = np.array([.02, .4, .9]), np.array([.6, .25, .15]), 6
        cls = rng.choice(3, size=200_000, p=priors)
        counts = rng.binomial(n, rates[cls])
        hist = np.bincount(counts, minlength=n + 1).astype(float)
        fitted_rates, fitted_priors = SON.em_mixture(hist, n, 3)
        self.assertLess(np.abs(np.array(fitted_rates) - rates).max(), 0.02)
        self.assertLess(np.abs(np.array(fitted_priors) - priors).max(), 0.02)

    def test_degenerate_classes_are_merged_downwards(self):
        rates, priors = SON.merge_degenerate(np.array([.010, .015, .80]), np.array([.5, .3, .2]))
        self.assertTrue(np.allclose(priors, [.8, 0., .2]))
        self.assertTrue(np.allclose(rates, [.010, .015, .80]))
        rates, priors = SON.merge_degenerate(np.array([.01, .3, .305]), np.array([.5, .3, .2]))
        self.assertTrue(np.allclose(priors, [.5, .5, 0.]))

    def test_pit_is_uniform_under_the_model(self):
        rng = np.random.default_rng(s10.PIT_SEED_10)
        rates, priors, n = np.array([.02, .4, .9]), np.array([.6, .25, .15]), 6
        cls = rng.choice(3, size=50_000, p=priors)
        counts = rng.binomial(n, rates[cls])
        pit = SON.mixture_pit(counts, n, rates, priors, rng)
        hist = np.histogram(pit, bins=10, range=(0, 1))[0] / len(pit)
        self.assertLess(np.abs(hist - .1).max(), .01)


# ----------------------------------------------------------------------------- the engine

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.em = W.Emissions(k3_model())

    def test_class_priors_are_distributions(self):
        _, priors = self.em.sonar(1, 100.0)
        q = np.random.default_rng(0).random((S, R))
        cp = W.class_priors(q, priors)
        self.assertTrue(np.allclose(cp.sum(0), 1.0))
        self.assertTrue(np.allclose(1 - cp[0], q))

    def test_a_probe_copy_leaves_the_belief_untouched(self):
        dive = synthetic_dive(seconds=8.0, seed=1)
        model = warm(W.Engine(self.em), dive, 4.0)
        before = {s: model.predict(s).copy() for s in ("sonar", "camera")}
        fork = model.copy()
        for t, kind, i in dive.stream(4.0, 6.0):
            ev._deliver(fork, dive, kind, i, t, dive.heading_at(t))
        for sensor in ("sonar", "camera"):
            self.assertTrue(np.array_equal(model.predict(sensor), before[sensor]), sensor)
        self.assertIs(fork.em, model.em)                    # emissions are shared, everything else is copied

    def test_ledger_rotation_round_trip_and_one_sector_shift(self):
        led = W.Ledger(1.0)                                # dt = 0 below: no decay
        events = np.zeros((S, R), bool)
        events[10, 4] = True
        led.advance(0.0, 0.0)
        led.add_sonar(events, np.ones((S, R), bool))
        led.advance(0.0, -W.SECTOR_WIDTH)                   # turning left by one sector moves the scene right
        self.assertEqual(int(np.argmax(led.s1[:, 4])), 11)
        led.advance(0.0, W.SECTOR_WIDTH)
        self.assertEqual(int(np.argmax(led.s1[:, 4])), 10)
        self.assertAlmostEqual(float(led.s1.sum()), 1.0)


# ----------------------------------------------------------------------------- the harness

class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.em = W.Emissions(k3_model())
        self.dive = synthetic_dive(seconds=9.0, seed=2)
        self.tp = 4.0
        self.future = [x for x in self.dive.stream(self.tp, self.tp + ev.PROBE_HORIZON_S + ev.FIRST_AFTER_SLACK_S)]

    def altered(self, kind):
        """The same dive with every `kind` event inside the probe window inverted."""
        dive = copy.deepcopy(self.dive)
        idx = [i for t, k, i in self.future if k == kind and t > self.tp]
        if kind == "camera":
            dive.camera_events[idx] = ~dive.camera_events[idx]
        else:
            dive.sonar_events[idx] = ~dive.sonar_events[idx] & dive.sonar_observed[idx]
        return dive

    def test_a_withheld_sensor_never_reaches_the_model(self):
        model = warm(W.Engine(self.em), self.dive, self.tp)
        true = recorded_predictions(model, self.dive, self.future, self.tp, ("sonar",), "camera")
        altered = self.altered("camera")
        future = [x for x in altered.stream(self.tp, self.tp + 2.5)]
        other = recorded_predictions(model, altered, future, self.tp, ("sonar",), "camera")
        self.assertGreater(len(true), 10)
        self.assertEqual(len(true), len(other))
        for a, b in zip(true, other):
            self.assertTrue(np.array_equal(a, b))

    def test_positive_control_altering_the_delivered_sensor_changes_the_predictions(self):
        model = warm(W.Engine(self.em), self.dive, self.tp)
        true = recorded_predictions(model, self.dive, self.future, self.tp, ("sonar",), "camera")
        altered = self.altered("sonar")
        future = [x for x in altered.stream(self.tp, self.tp + 2.5)]
        other = recorded_predictions(model, altered, future, self.tp, ("sonar",), "camera")
        self.assertTrue(any(not np.array_equal(a, b) for a, b in zip(true, other)))

    def test_the_structure_free_grid_has_no_cross_modal_path(self):
        model = warm(W.Engine(self.em, structure=False), self.dive, self.tp)
        true = recorded_predictions(model, self.dive, self.future, self.tp, ("sonar",), "camera")
        altered = self.altered("sonar")
        future = [x for x in altered.stream(self.tp, self.tp + 2.5)]
        other = recorded_predictions(model, altered, future, self.tp, ("sonar",), "camera")
        self.assertGreater(len(true), 10)
        for a, b in zip(true, other):
            self.assertTrue(np.array_equal(a, b))

    def pitch_only_partner(self, degrees=3.0):
        """The same dive (same scene, same events) whose recorded vehicle pitch differs by `degrees`."""
        partner = copy.deepcopy(self.dive)
        partner.name = "pitch_only"
        partner.pings["pitch_deg"] = partner.pings["pitch_deg"] + degrees
        partner.pitch_v = partner.pitch_v + degrees
        return partner

    def test_a_partner_differing_only_in_pitch_predicts_exactly_like_the_true_stream(self):
        """Regression for review finding A1: the probe copy holds the vehicle pitch at the probe time, so neither the
        masked sensor's later attitude nor a partner's reaches it. Positive control: pitch does change predictions."""
        model = warm(W.Engine(self.em), self.dive, self.tp)
        partner = self.pitch_only_partner()
        true = recorded_predictions(model, self.dive, self.future, self.tp, ("camera",), "sonar")
        swapped = recorded_predictions(model, self.dive, self.future, self.tp, ("camera",), "sonar",
                                       partner=(partner, 0.0, "mismatched"))
        self.assertGreater(len(true), 10)
        self.assertEqual(len(true), len(swapped))
        for a, b in zip(true, swapped):
            self.assertTrue(np.array_equal(a, b))
        tilted = recorded_predictions(model, partner, self.future, self.tp, ("camera",), "sonar")
        self.assertTrue(any(not np.array_equal(a, b) for a, b in zip(true, tilted)))

    def test_the_matched_minus_mismatched_contrast_is_zero_for_a_pitch_only_partner(self):
        dive = synthetic_dive("target", seconds=14.0, seed=8)
        partner = copy.deepcopy(dive)
        partner.name = "pitch_only"
        partner.pings["pitch_deg"] = partner.pings["pitch_deg"] + 4.0
        partner.pitch_v = partner.pitch_v + 4.0
        mapping = {("mismatched", round(float(tp), 2)): (1, 0.0) for tp in run.probe_times(dive)}
        plan = {"full": ["deliver_camera", "mismatched_camera"]}
        res = run.run_part(dive, [dive, partner], mapping, k3_model(), {}, list(plan), plan)
        a, b = run.CONTRASTS["P2_camera_to_sonar_matched_vs_mismatched"]
        out = run.contrast(run.clip_sums([res]), a, b, np.random.default_rng(s10.BOOTSTRAP_SEED_10), replicates=50)
        self.assertGreater(out["clips"], 0)
        self.assertLess(abs(out["estimate"]), 1e-12)

    def test_scores_before_a_change_are_unchanged_by_it(self):
        """Causal prefixes: altering everything after 13.5 s leaves the first clip and every one-step score before
        13.5 s bit-identical."""
        dive = synthetic_dive(seconds=20.0, seed=3)
        later = copy.deepcopy(dive)
        later.sonar_events[dive.pings["t"] > 13.5] = False
        later.camera_events[dive.frame_t > 13.5] = True
        facs = run.factories(self.em, k3_model()["persistence"], {}, ["full", "grid"])
        plan = {"full": ["forecast", "deliver_camera"], "grid": ["forecast"]}
        a = dict((tuple(k), v) for k, v in ev.run_window(dive, 0.0, 19.9, facs, plan)["table"])
        b = dict((tuple(k), v) for k, v in ev.run_window(later, 0.0, 19.9, facs, plan)["table"])
        first = [k for k in a if k[0] == "2.00"]
        self.assertTrue(first)
        for key in first + [k for k in a if k[0] == "8.00" and k[2] == "next"]:
            self.assertEqual(a[key], b[key], key)
        self.assertTrue(any(a[k] != b.get(k) for k in a if k[0] == "14.00"))


# ----------------------------------------------------------------------------- partners and statistics

class DriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dives = [synthetic_dive("dive_a", seconds=70.0, seed=4),
                     synthetic_dive("dive_b", seconds=70.0, seed=5, altitude=lambda t: 2.5)]

    def test_partners_respect_the_exclusion_and_are_reproducible(self):
        mapping, summary = run.select_partners(self.dives, self.dives)
        again, _ = run.select_partners(self.dives, self.dives)
        self.assertEqual(mapping, again)
        self.assertEqual(summary["exact_configuration_share"], 1.0)
        for target in self.dives:
            for (which, tp), (k, offset) in mapping[target.name].items():
                start = tp - offset
                if self.dives[k].name == target.name:
                    self.assertGreaterEqual(abs(start - tp), ev.PARTNER_EXCLUSION_S - 1e-6)
                runs = ev.runs(self.dives[k].pings, self.dives[k].frames)
                self.assertTrue(any(a - 1e-6 <= start and start + run.PARTNER_WINDOW_S <= b + 1e-6 for a, b in runs))
        other, _ = run.select_partners(self.dives, self.dives, seed=s10.PARTNER_SEED_10)
        self.assertEqual(other, mapping)                     # the default seed is PARTNER_SEED_10
        reseeded, _ = run.select_partners(self.dives, self.dives, seed=s10.PARTNER_SEED_10 + 1)
        for name in mapping:
            pick = lambda m, which: {k: v for k, v in m[name].items() if k[0] == which}
            self.assertEqual(pick(reseeded, "mismatched"), pick(mapping, "mismatched"))
        self.assertTrue(any(pick(reseeded, "random") != pick(mapping, "random") for name in mapping))

    def test_contrast_is_a_ratio_of_sums_with_a_stratified_bootstrap(self):
        rng = np.random.default_rng(s10.BOOTSTRAP_SEED_10)
        a, b = ("full", "m", "sonar", "all"), ("grid", "m", "sonar", "all")
        sums = {}
        for dive in ("d1", "d2"):
            for clip in range(12):
                n = int(rng.integers(50, 150))
                sums[(dive, f"{clip}")] = {a: [-.50 * n + rng.normal(0, 1), n], b: [-.55 * n + rng.normal(0, 1), n]}
        out = run.contrast(sums, a, b, np.random.default_rng(s10.BOOTSTRAP_SEED_10), replicates=400)
        la = sum(c[a][0] for c in sums.values()) / sum(c[a][1] for c in sums.values())
        lb = sum(c[b][0] for c in sums.values()) / sum(c[b][1] for c in sums.values())
        self.assertAlmostEqual(out["estimate"], la - lb)
        self.assertLess(out["low"], out["estimate"])
        self.assertGreater(out["high"], out["estimate"])
        self.assertEqual(out["clips"], 24)
        self.assertEqual(set(out["per_dive"]), {"d1", "d2"})
        self.assertEqual(out["bootstrap_replicates_defined"], 1.0)
        self.assertIsNone(run.contrast(sums, a, ("none", "m", "sonar", "all"), rng)["estimate"])

    def test_the_bootstrap_resamples_within_dives_and_by_run_blocks(self):
        a, b = ("full", "m", "sonar", "all"), ("grid", "m", "sonar", "all")
        sums = {("d1", f"{c}"): {a: [-.5 * 100, 100], b: [-.6 * 100, 100]} for c in range(9)}
        sums.update({("d2", f"{c}"): {a: [-.5 * 100, 100], b: [-.4 * 100, 100]} for c in range(3)})
        sizes = []

        class Recording:                                            # records every resampling draw's size
            generator = np.random.default_rng(s10.BOOTSTRAP_SEED_10)

            def integers(self, low, high, size):
                sizes.append((high, size))
                return self.generator.integers(low, high, size)

        out = run.contrast(sums, a, b, Recording(), replicates=20)
        self.assertEqual(set(sizes), {(9, 9), (3, 3)})              # each replicate keeps every dive's clip count
        self.assertIsNotNone(out["per_dive"]["d1"]["low"])
        self.assertIsNone(out["per_dive"]["d2"]["low"])             # fewer than MIN_DIVE_CLIPS clips: no interval
        self.assertAlmostEqual(out["per_dive"]["d2"]["estimate"], -0.1)
        blocks = {k: f"{int(k[1]) // 3}" for k in sums}              # three clips per run
        by_run = run.contrast(sums, a, b, np.random.default_rng(s10.BOOTSTRAP_SEED_10), replicates=20,
                              block_of=blocks, per_dive=False)
        self.assertEqual((by_run["clips"], by_run["resampled_units"]), (12, 4))
        self.assertAlmostEqual(by_run["estimate"], out["estimate"])
        self.assertNotIn("per_dive", by_run)
        low = run.contrast(sums, a, b, np.random.default_rng(s10.BOOTSTRAP_SEED_10), replicates=20,
                           keep={k for k in sums if k[0] == "d2"})
        self.assertEqual(low["clips"], 3)
        self.assertAlmostEqual(low["estimate"], -0.1)

    def test_clip_sums_add_an_all_horizon_and_label_shifts(self):
        res = {"camera_shift_s": -0.5, "tables": [[["d", "all", "2.00", "full", "forecast", "sonar", h], [-1.0, 10, 1]]
                                                  for h in ("h0", "h1", "h2")]}
        sums = run.clip_sums([res])
        cell = sums[("d", "2.00")]
        self.assertEqual(cell[("full@-0.5", "forecast", "sonar", "all")], [-3.0, 30])
        self.assertEqual(run.shifted("full", 0.0), "full")


# ----------------------------------------------------------------------------- the confirmatory run's rules

def tiny_protocol(path):
    proto = {"primaries": [
        {"name": "P2", "a": ["full", "deliver_camera", "sonar", "all"],
         "b": ["full", "deliver_camera_mismatched", "sonar", "all"], "dives": "measured", "floor": 0.002,
         "labels": {"positive": "transfer", "negative": "harm"}, "secondary_strata": ["assumed"]},
        {"name": "P3-sonar", "a": ["full", "deliver_camera_first_after_2", "sonar", "None"],
         "b": ["no_memory", "deliver_camera_first_after_2", "sonar", "None"], "dives": "all", "floor": 0.002,
         "labels": {"positive": "memory helps", "negative": "memory hurts"}, "secondary_strata": ["measured"]}],
        "effect_floor_bits_per_cell": 0.002, "offset_shifts_s": [], "model_files_sha256": {},
        "analysis_code_sha256": {}}
    path.write_text(json.dumps(proto))
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ConfirmTests(unittest.TestCase):
    LABELS = {"positive": "up", "negative": "down"}

    def test_verdict_rule(self):
        v = lambda est, lo, hi, d=1.0: confirm.verdict({"estimate": est, "low": lo, "high": hi,
                                                        "bootstrap_replicates_defined": d}, 0.002, self.LABELS)
        self.assertEqual(v(.01, .005, .02), "up")
        self.assertEqual(v(-.01, -.02, -.005), "down")
        self.assertTrue(v(.001, .0005, .0015).startswith("a difference smaller than the effect floor"))
        self.assertEqual(v(.01, -.001, .02), "no difference detected at this precision")
        self.assertTrue(v(.01, .005, .02, d=.98).startswith("undefined"))
        self.assertEqual(v(None, None, None), "undefined")

    def test_gap_strata_and_fish_measures(self):
        self.assertEqual([confirm.gap_stratum(g) for g in (0.05, -0.1, 0.3, -1.1, float("nan"))],
                         ["paired (<= 0.1 s)", "paired (<= 0.1 s)", "near (0.1-0.5 s)", "far (> 0.5 s)",
                          "ping not found"])
        x = float(D.bearing_to_camera_x(np.array([10.0]))[0])
        top, bottom = W.beam_band(4.0, -20.0, 10.0, 1)
        y = (top + bottom) / 2 * W.BAND_PX - 10
        row = {"track": "t", "gap_s": 0.05, "x": x - 20, "w": 40, "y": y, "h": 20, "sonar_bearing": (9.0, 11.0),
               "sonar_range": (3.9, 4.1), "tilt": -20.0, "pitch": 10.0, "mode": 1}
        m = confirm.fish_measures([row], D.LENS)[0]
        self.assertLess(abs(m["bearing_residual_deg"]), 0.1)
        self.assertTrue(m["bearing_overlap"] and m["band_centre_in_beam"] and m["band_overlaps_beam"])

    def test_the_launcher_mirrors_the_partitions(self):
        tree = ast.parse((ROOT / "experiments" / "stage_10_modal.py").read_text())
        values = {}
        for node in tree.body:
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Tuple):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        values[target.id] = ast.literal_eval(node.value)
        self.assertEqual(values["SEALED_MEASURED_LOCAL"], D.SEALED_MEASURED)
        self.assertEqual(values["SEALED_ASSUMED_LOCAL"], D.SEALED_ASSUMED)
        self.assertEqual(values["SEALED_FISH_LOCAL"], D.SEALED_FISH)
        self.assertEqual(values["DEVELOPMENT_DIVES"], D.DEVELOPMENT)

    def test_a_protocol_digest_mismatch_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "protocol.json"
            digest = tiny_protocol(path)
            self.assertEqual(confirm.protocol(digest, path)["effect_floor_bits_per_cell"], 0.002)
            with self.assertRaises(PermissionError):
                confirm.protocol("0" * 64, path)

    def test_the_summary_applies_the_protocol(self):
        em = k3_model()
        dives = [synthetic_dive(D.SEALED_MEASURED[0], seconds=12.0, seed=6),
                 synthetic_dive(D.SEALED_ASSUMED[0], seconds=12.0, seed=7, altitude=lambda t: 2.5)]
        partners = {dives[0].name: {("mismatched", round(float(tp), 2)): (1, 0.0) for tp in run.probe_times(dives[0])},
                    dives[1].name: {("mismatched", round(float(tp), 2)): (0, 0.0) for tp in run.probe_times(dives[1])}}
        plan = {"full": ["deliver_camera", "mismatched_camera"], "no_memory": ["deliver_camera"]}
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            digest = tiny_protocol(folder / "protocol.json")
            out_dir = folder / "runs" / "confirmatory" / "t"
            out_dir.mkdir(parents=True)
            names = [confirm.job_name(dive.name, 0, 0.0) for dive in dives]
            for name, dive in zip(names, dives):
                res = run.run_part(dive, dives, partners[dive.name], em, {}, list(plan), plan)
                res["protocol_sha256"] = digest
                (out_dir / name).write_text(json.dumps(res))
            with mock.patch.object(run, "RUNS", folder / "runs"), \
                    mock.patch.object(confirm, "PROTOCOL_IN_IMAGE", folder / "protocol.json"):
                out = confirm.confirm_summary("t", digest, expected=names)
                with self.assertRaises(RuntimeError):                # a planned job without its table
                    confirm.confirm_summary("t", digest, write=False, expected=names + ["planned_all_+0_0.json"])
                stale = json.loads((out_dir / names[0]).read_text())
                stale["protocol_sha256"] = "0" * 64
                (out_dir / confirm.job_name("stale", 0, 0.0)).write_text(json.dumps(stale))
                with self.assertRaises(PermissionError):             # a table made under another protocol
                    confirm.confirm_summary("t", digest, write=False)
        self.assertEqual(set(out["primaries"]), {"P2", "P3-sonar"})
        self.assertEqual(out["primaries"]["P2"]["clips"], 1)            # measured-sync dives only
        self.assertEqual(out["primaries"]["P3-sonar"]["clips"], 2)      # all dives
        self.assertIn("P2|assumed", out["primary_strata"])
        for c in out["primaries"].values():
            self.assertIn("verdict", c)
        self.assertEqual(out["clips_by_dive"][D.SEALED_MEASURED[0]], 1)
        for primary in ("P2_camera_to_sonar_matched_vs_mismatched", "P3_sonar_retention_full_vs_no_memory_2s"):
            self.assertFalse(any(k.startswith(primary + "|") for k in out["secondaries"]))   # reported once
        self.assertIn("P2r_camera_to_sonar_matched_vs_random|all", out["secondaries"])
        self.assertEqual(set(out["primary_motion_strata"]),
                         {f"{n}|{s}" for n in ("P2", "P3-sonar") for s in ("low", "high")})
        self.assertEqual(out["primaries_run_bootstrap"]["P3-sonar"]["resampled_units"], 2)    # one run per dive
        self.assertEqual(set(out["camera_dropouts"]), {dive.name for dive in dives})
        self.assertEqual(out["bootstrap_order"], list(confirm.BOOTSTRAP_ORDER))

    def test_a_resumed_job_returns_its_stored_report_and_checks_the_protocol(self):
        calls = []

        def job(dive, chunk, n_chunks, shift, tag, sha256, folder_name):
            calls.append(dive)
            path = run.RUNS / folder_name / tag / confirm.job_name(dive, chunk, shift)
            return path, {"protocol_sha256": sha256, "runs": 1, "recorded_seconds": 5.0}, {"probes": 3}, 1.0

        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "runs" / "confirmatory" / "t").mkdir(parents=True)
            with mock.patch.object(run, "RUNS", folder / "runs"), mock.patch.object(confirm, "_job", job):
                first = confirm.confirm_job("d", 0, 1, 0.0, "t", "a" * 64)
                again = confirm.confirm_job("d", 0, 1, 0.0, "t", "a" * 64)
                with self.assertRaises(PermissionError):
                    confirm.confirm_job("d", 0, 1, 0.0, "t", "b" * 64)
        self.assertEqual(calls, ["d"])                                  # executed once
        self.assertTrue(again["existing"])
        self.assertEqual((again["partners"], again["sha256"]), ({"probes": 3}, first["sha256"]))

    def test_changed_model_files_or_analysis_code_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "models").mkdir()
            (folder / "models" / "m.json").write_text("{}")
            (folder / "code.py").write_text("x = 1\n")
            proto = {"model_files_sha256": {"m.json": hashlib.sha256(b"{}").hexdigest()},
                     "analysis_code_sha256": {"code.py": hashlib.sha256(b"x = 1\n").hexdigest()}}
            with mock.patch.object(confirm.fit, "MODELS", folder / "models"):
                confirm.check_models(proto, project=folder)
                (folder / "code.py").write_text("x = 2\n")
                with self.assertRaises(PermissionError):
                    confirm.check_models(proto, project=folder)
                (folder / "code.py").write_text("x = 1\n")
                (folder / "models" / "m.json").write_text('{"changed": 1}')
                with self.assertRaises(PermissionError):
                    confirm.check_models(proto, project=folder)


# ----------------------------------------------------------------------------- demonstration

def _asgi(site, path, method="GET", auth=None, encoding=b""):
    """One request through the ASGI app; returns (status, headers, body)."""
    import asyncio
    import base64
    headers = [(b"accept-encoding", encoding)]
    if auth is not None:
        headers.append((b"authorization", b"Basic " + base64.b64encode(auth.encode())))
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    async def no_wait(_):
        return None

    with mock.patch.object(demo_app.asyncio, "sleep", no_wait):
        asyncio.run(site({"type": "http", "method": method, "path": path, "headers": headers}, receive, send))
    return sent[0]["status"], dict(sent[0]["headers"]), sent[1]["body"]


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "site").mkdir()
        (root / "site" / "index.html").write_text("<!DOCTYPE html><title>t</title>")
        (root / "demo" / "camera_to_sonar").mkdir(parents=True)
        (root / "demo" / "camera_to_sonar" / "data.json").write_text('{"steps": []}')
        (root / "secret.txt").write_text("not served")
        self.root = root

    def tearDown(self):
        self.tmp.cleanup()

    def site(self, user="viewer", password="pass word:1"):
        return demo_app.Site(self.root / "site", self.root / "demo", user=user, password=password)

    def test_every_request_needs_the_secret_credentials(self):
        site = self.site()
        status, headers, _ = _asgi(site, "/")
        self.assertEqual(status, 401)
        self.assertIn(b"www-authenticate", headers)
        self.assertEqual(_asgi(site, "/", auth="viewer:wrong")[0], 401)
        self.assertEqual(_asgi(site, "/", auth="Viewer:pass word:1")[0], 401)
        status, headers, body = _asgi(site, "/", auth="viewer:pass word:1")
        self.assertEqual((status, body[:15]), (200, b"<!DOCTYPE html>"))
        self.assertIn(b"content-security-policy", headers)
        for missing in (self.site(user=""), self.site(password="")):       # no secret: nothing is served
            self.assertEqual(_asgi(missing, "/", auth=":")[0], 401)
            self.assertEqual(_asgi(missing, "/", auth="viewer:")[0], 401)

    def test_only_the_fixed_routes_are_served(self):
        site, auth = self.site(), "viewer:pass word:1"
        self.assertEqual(_asgi(site, "/seq/camera_to_sonar/data.json", auth=auth)[2], b'{"steps": []}')
        for path in ("/../secret.txt", "/seq/camera_to_sonar/../../secret.txt", "/seq/other/data.json",
                     "/seq/camera_to_sonar/c_1.jpg", "/index.html/", "//secret.txt", "/summary.json"):
            self.assertEqual(_asgi(site, path, auth=auth)[0], 404, path)
        self.assertIsNone(demo_app.resolve("/seq/camera_to_sonar/%2e%2e/data.json"))
        self.assertEqual(_asgi(site, "/", method="POST", auth=auth)[0], 405)
        status, headers, body = _asgi(site, "/", method="HEAD", auth=auth)
        self.assertEqual((status, body), (200, b""))
        status, headers, body = _asgi(site, "/seq/camera_to_sonar/data.json", auth=auth, encoding=b"gzip")
        self.assertEqual(headers[b"content-encoding"], b"gzip")
        import gzip
        self.assertEqual(gzip.decompress(body), b'{"steps": []}')
        for path in ("/index.html\n", "/summary.json\n", "/seq/camera_to_sonar/data.json\n"):
            self.assertIsNone(demo_app.resolve(path), repr(path))          # the whole path must match
        (self.root / "demo" / "summary.json").write_text('{"primaries": []}')
        self.assertEqual(_asgi(site, "/summary.json", auth=auth)[::2], (200, b'{"primaries": []}'))

    def test_repeated_failed_signins_are_refused_for_a_while(self):
        site = self.site()
        for _ in range(demo_app.FAILURE_LIMIT):
            self.assertEqual(_asgi(site, "/", auth="viewer:guess")[0], 401)
        self.assertEqual(_asgi(site, "/", auth="viewer:pass word:1")[0], 429)

    def test_the_demo_labels_objects_outside_the_image_or_grid_as_inferred(self):
        """An object whose uncalibrated band interval lies above or below the image, or whose range lies beyond the
        sonar grid, is labelled inferred instead of failing (the confirmatory demo build met such an object)."""
        from types import SimpleNamespace
        s1, c1 = np.ones((W.S, W.R)), np.ones((W.S, W.B))            # returns everywhere in memory
        objects = [{"bearing_deg": 0.0, "range_m": 3.0, "bands_uncalibrated": [1.2, 2.6]},      # in view
                   {"bearing_deg": 0.0, "range_m": 3.0, "bands_uncalibrated": [W.B + 0.4, W.B + 2.0]},   # above
                   {"bearing_deg": 0.0, "range_m": 3.0, "bands_uncalibrated": [-3.0, -0.5]},    # below
                   {"bearing_deg": 0.0, "range_m": 40.0, "bands_uncalibrated": [1.0, 2.0]},     # beyond the grid
                   {"bearing_deg": 70.0, "range_m": 3.0, "bands_uncalibrated": [1.0, 2.0]}]     # outside the wedge
        snap = {"hypotheses": [{"objects": objects}], "count": 1, "unresolved": False, "lineage": {}}
        model = SimpleNamespace(snapshot=lambda top: snap, ledger=SimpleNamespace(s1=s1, c1=c1))
        out = demo._hyp_summary(model)["hypotheses"][0]["objects"]
        self.assertEqual([o["range_provenance"] for o in out],
                         ["sonar returns in memory"] * 3 + ["inferred", "inferred"])
        self.assertEqual(out[0]["band_provenance"], "camera events in memory")
        self.assertTrue(out[1]["band_provenance"].startswith("inferred, outside the camera image"))
        self.assertTrue(out[2]["band_provenance"].startswith("inferred, outside the camera image"))
        self.assertEqual(out[3]["band_provenance"], "camera events in memory")
        self.assertEqual(out[4]["band_provenance"], "inferred (uncalibrated beam geometry)")

    def test_the_demo_selection_reads_only_the_unshifted_tables(self):
        """The pre-stated rule picks measured-sync, low-motion clips from the unshifted per-clip tables; the job
        reports stored beside the tables, the shifted tables and the summary are never read as tables."""
        em = k3_model()
        dive = synthetic_dive(D.SEALED_MEASURED[0], seconds=14.0, seed=6)
        other = synthetic_dive(D.SEALED_ASSUMED[0], seconds=14.0, seed=7, altitude=lambda t: 2.5)
        pool = [dive, other]
        partners = {("mismatched", round(float(tp), 2)): (1, 0.0) for tp in run.probe_times(dive)}
        plan = {"full": ["deliver_camera", "mismatched_camera"]}
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            digest = tiny_protocol(folder / "protocol.json")
            out_dir = folder / "runs" / "confirmatory" / "t"
            out_dir.mkdir(parents=True)
            res = run.run_part(dive, pool, partners, em, {}, list(plan), plan)
            table = out_dir / confirm.job_name(dive.name, 0, 0.0)
            table.write_text(json.dumps(res))
            confirm.report_path(table).write_text(json.dumps({"file": table.name, "partners": {"probes": 1}}))
            (out_dir / confirm.job_name(dive.name, 0, 0.5)).write_text(json.dumps({"tables": "not read"}))
            (out_dir / "summary.json").write_text("{}")
            with mock.patch.object(run, "RUNS", folder / "runs"), \
                    mock.patch.object(confirm, "PROTOCOL_IN_IMAGE", folder / "protocol.json"):
                chosen = demo.select("t", digest)
        clips = {key.split("|")[1] for key in res["clip_runs"]}
        self.assertEqual(set(chosen), {"camera_to_sonar", "failure_camera_to_sonar"})   # no deliver_sonar arms
        for entry in chosen.values():
            self.assertEqual(entry["dive"], dive.name)
            self.assertIn(entry["clip"], clips)

    def test_the_demo_replays_the_evaluated_engine_exactly(self):
        """The demo's per-event predictions are the evaluation's next-event predictions of the full engine (same
        start of run, same order of probes and observations), so its log scores sum to the evaluation's; and its probe
        maps are the evaluation's first-after predictions. The compass wraps through north during the clip."""
        prior = {"q_out_scale": .5, "q_out_scale_camera": .5, "q_in": .9, "q_in_camera": .9}
        dives = {name: synthetic_dive(name, seconds=13.0, seed=k, turn_deg_s=2.0, heading0=352.0)
                 for k, name in enumerate(confirm.GENERAL_TEST)}
        for name, dive in dives.items():
            dive.part = "all"
        link = {"link": {}}
        with tempfile.TemporaryDirectory() as folder:
            models = Path(folder) / "models"
            models.mkdir()
            em = k3_model()
            (models / "emissions_v2.json").write_text(json.dumps(em))
            (models / "link_v1.json").write_text(json.dumps(link))
            with mock.patch.object(run, "load_part", lambda dive, part, *a, **k: dives[dive]), \
                    mock.patch.object(confirm, "protocol", lambda sha256, path=None: {"structure_prior": prior}), \
                    mock.patch.object(confirm, "check_models", lambda proto, project=None: None), \
                    mock.patch.object(run.fit, "MODELS", models), mock.patch.object(demo.fit, "MODELS", models), \
                    mock.patch.object(demo, "DEMO", Path(folder) / "demo"), \
                    mock.patch.object(demo, "_camera_images", lambda d, ids, f: {i: "c.jpg" for i in ids}), \
                    mock.patch.object(demo, "_sonar_images", lambda d, ids, f, p: ({i: "s.png" for i in ids}, 12.0)):
                target = dives[D.SEALED_MEASURED[0]]
                r0, r1 = [r for r in ev.runs(target.pings, target.frames) if r[1] - r[0] >= ev.BURN_IN_S + ev.CLIP_S][0]
                a, b = ev.clip_windows(r0, r1)[0]
                demo.build("test", "0" * 64, "camera_to_sonar", target.name, f"{a:.2f}")
                data = json.loads((Path(folder) / "demo" / "camera_to_sonar" / "data.json").read_text())
                facs = run.factories(W.Emissions(em), em["persistence"], run.engine_params(prior), ["full"])
                plan = {"full": ["deliver_camera", "deliver_sonar"]}
                table = {tuple(k): v for k, v in ev.run_window(target, r0, r1, facs, plan)["table"]}
        self.assertEqual(len(data["probes"]), int(round(ev.CLIP_S / ev.PROBE_EVERY_S)))
        for sensor in ("sonar", "camera"):
            ll, n, count = table[(f"{a:.2f}", "full", "next", sensor, None)]
            mine = [s for s in data["steps"] if s["in_clip"] and s["kind"] == sensor]
            cells = [int(np.sum(s["observed"])) if sensor == "sonar" else S * B for s in mine]
            self.assertEqual((len(mine), sum(cells)), (count, n))
            self.assertAlmostEqual(sum(s["bits_per_cell"] * c for s, c in zip(mine, cells)), ll, places=6)
        for deliver, other in (("camera", "sonar"), ("sonar", "camera")):
            for length in ev.MASK_LENGTHS:
                ll, n, _ = table[(f"{a:.2f}", "full", f"deliver_{deliver}_first_after_{length:g}", other, None)]
                maps = [m for p in data["probes"] for m in p[f"deliver_{deliver}"] if length in m["after_s"]]
                cells = [int(np.sum(m["observed"])) if other == "sonar" else S * B for m in maps]
                self.assertEqual(sum(cells), n, (deliver, length))
                self.assertAlmostEqual(sum(m["bits_per_cell"] * c for m, c in zip(maps, cells)), ll, places=6)
        self.assertEqual(data["note"], "predicted measurement events (per-cell event probabilities), not a generated image")
        self.assertTrue(all(len(s["sample"]) == S for s in data["steps"] if s["sample"] is not None))


# ----------------------------------------------------------------------------- integrity

EARLIER_SEEDS = set(EARLIER_THAN_9_INT) | set(STAGE_9_INT_SEEDS)
NEW_SEEDS = [s10.PIT_SEED_10, s10.BOOTSTRAP_SEED_10, s10.PARTNER_SEED_10, s10.DEMO_SEED_10, s10.PILOT_SEED_10]
SCANNED = (".py", ".json", ".md", ".txt", ".log", ".sh", ".html", ".csv")
MODULES = ["src/realsea_data.py", "src/realsea_sonar.py", "src/realsea_camera.py", "src/realsea_world.py",
           "experiments/stage_10_eval.py", "experiments/stage_10_fit.py", "experiments/stage_10_tune.py",
           "experiments/stage_10_run.py", "experiments/stage_10_cache.py", "experiments/stage_10_modal.py",
           "experiments/stage_10_confirm.py", "experiments/stage_10_demo.py", "experiments/stage_10_demo_app.py",
           "experiments/stage_10_freeze.py"]


def scanned_files(own):
    for folder in ("src", "experiments", "tests", "research", "results"):
        for path in (ROOT / folder).rglob("*"):
            name = str(path.relative_to(ROOT))
            if (path.is_file() and path.suffix in SCANNED and "__pycache__" not in path.parts
                    and name.startswith(s10.OWN_FILES) == own):
                yield name, path


class IntegrityTests(unittest.TestCase):
    def test_protected_files_are_unchanged(self):
        self.assertEqual(s10.check_protected()["changed_files"], [])

    def test_new_seeds_are_fresh_and_appear_nowhere_earlier(self):
        self.assertEqual(len(NEW_SEEDS), len(set(NEW_SEEDS)))
        self.assertTrue(set(NEW_SEEDS).isdisjoint(EARLIER_SEEDS))
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in NEW_SEEDS) + r")\b")
        hits = [name for name, path in scanned_files(own=False) if pattern.search(path.read_text(errors="ignore"))]
        self.assertEqual(hits, [])

    def test_no_earlier_seed_in_stage_10_files(self):
        pattern = re.compile(r"(?<!\d)(" + "|".join(str(s) for s in sorted(EARLIER_SEEDS)) + r")(?!\d)")
        allowed = re.compile(r"\b[0-9a-f]{16,}\b|\b[0-9a-f]{8}…")         # SHA-256 digests and their prefixes
        hits = []
        for name, path in scanned_files(own=True):
            if path != s10.MANIFEST and pattern.search(allowed.sub("", path.read_text(errors="ignore"))):
                hits.append(name)
        self.assertEqual(hits, [])

    def test_seeds_are_used_by_name_only(self):
        pattern = re.compile(r"\b(" + "|".join(str(s) for s in NEW_SEEDS) + r")\b")
        hits = [name for name, path in scanned_files(own=True)
                if name != "experiments/stage_10.py" and pattern.search(path.read_text(errors="ignore"))]
        self.assertEqual(hits, [])
        for name in MODULES:
            for line in (ROOT / name).read_text().splitlines():
                self.assertIsNone(re.search(r"(?<![\w.])\d{6,7}(?![\w.])", line), (name, line))

    def test_the_local_launchers_need_only_the_standard_library(self):
        allowed = {"argparse", "hashlib", "json", "os", "pathlib", "sys", "time", "modal", "experiments",
                   "experiments.stage_10"}
        for name in ("experiments/stage_10.py", "experiments/stage_10_modal.py"):
            tree = ast.parse((ROOT / name).read_text())
            for node in tree.body:
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module]
                else:
                    continue
                for module in names:
                    self.assertIn(module, allowed, (name, module))

    def test_no_service_urls_or_personal_details_in_stage_10_files(self):
        pattern = re.compile("|".join([re.escape("modal" + ".run"), re.escape("modal" + ".com/apps"),
                                       "north" + "eastern"]), re.IGNORECASE)
        hits = [name for name, path in scanned_files(own=True) if pattern.search(path.read_text(errors="ignore"))]
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
