"""Unit tests of the D16 additions (post hoc, after the Stage 10 report): the cross-modal bottleneck diagnostic's
feature blocks, setting names and consistency checks, and the demonstration's hypothesis-agreement summary.

Everything runs on small synthetic inputs built here: no SOVIS data is read, nothing is downloaded, and no frozen test
or pinned file is touched.

Run: PYTHONPATH=src:. .venv/bin/python -m unittest tests.test_stage_10_bottleneck
"""
import base64
from pathlib import Path
import re
import unittest

import numpy as np

from src import realsea_world as W
import experiments.stage_10 as s10
import experiments.stage_10_bottleneck as bn
import experiments.stage_10_demo as demo

ROOT = s10.ROOT


def window(seed=0):
    rng = np.random.default_rng(seed)
    return {"e1": (rng.random((W.S, W.B)) < .3).astype(float), "e2": rng.random((W.S, W.B)), "n": 4.0, "tilt": -20.0,
            "lum": 0.4, "lum_std": 0.1}


class FeatureBlockTests(unittest.TestCase):
    def test_setting_names(self):
        self.assertEqual(bn.setting_name("camera_to_sonar", 0.0), "camera_to_sonar_+0")
        self.assertEqual(bn.setting_name("camera_to_sonar", -0.5), "camera_to_sonar_-0.5")
        self.assertEqual(bn.setting_name("camera_to_sonar", 0.25, True), "camera_to_sonar_+0.25_robust")

    def test_camera_blocks_widths_and_the_engine_encoder_has_no_luminance(self):
        s_idx = np.array([0, 5, W.S - 1])
        blocks = bn.camera_x_blocks(window(), s_idx)
        self.assertEqual(blocks["X1"].shape, (3, 3 * W.B + 2))        # e1 events, frame count, tilt
        self.assertEqual(blocks["X2"].shape, (3, 3 * W.B + 4))        # e2 contrast, luminance mean and spread, ...
        self.assertEqual(blocks["X2m"].shape, (3, 3 * W.B + 4))
        self.assertEqual(blocks["X2p"].shape, (3, 3 + 4))
        win = window()
        x1 = bn.camera_x_blocks(win, s_idx)["X1"]
        win2 = dict(win, lum=0.9, lum_std=0.5)                         # luminance must not reach the e1 block
        np.testing.assert_array_equal(x1, bn.camera_x_blocks(win2, s_idx)["X1"])
        self.assertFalse(np.array_equal(bn.camera_x_blocks(win, s_idx)["X2"], bn.camera_x_blocks(win2, s_idx)["X2"]))

    def test_the_own_sector_comes_first_and_edges_are_missing(self):
        win = window(1)
        x1 = bn.camera_x_blocks(win, np.array([0]))["X1"][0]
        np.testing.assert_array_equal(x1[:W.B], win["e1"][0])          # the cell's own sector
        self.assertTrue(np.isnan(x1[W.B:2 * W.B]).all())                # sector -1 is outside the grid

    def test_mirrored_features_come_from_the_mirrored_bearing(self):
        win = window(2)
        s = int(np.flatnonzero(bn.MIRROR >= 0)[3])
        x2m = bn.camera_x_blocks(win, np.array([s]))["X2m"][0]
        np.testing.assert_allclose(x2m[:W.B], win["e2"][bn.MIRROR[s]])

    def test_no_window_gives_missing_features(self):
        blocks = bn.camera_x_blocks(None, np.arange(4))
        self.assertTrue(all(np.isnan(v).all() for v in blocks.values()))


class CheckTests(unittest.TestCase):
    def test_cell_counts_and_partner_origin(self):
        b1 = [{"table": [[["d1", "all", "0.00", "camera_to_sonar", "true", "score", h], [-1.0, 10]]
                         for h in ("h0", "h1", "h2")]
                        + [[["d1", "all", "0.00", "sonar_to_camera", "true", "score", "h0"], [-1.0, 180]]]}]
        b2 = [{"setting": "camera_to_sonar_+0",
               "table": [[["d1", "all", "0.00", "S", "true", "all"], [-2.0, 30]]]},
              {"setting": "sonar_to_camera_+0",
               "table": [[["d1", "all", "0.00", "S", "true", "all"], [-2.0, 360]]]}]

        class Dive:
            def __init__(self, name):
                self.name = name
        pool = [Dive("d1"), Dive("d2")]
        mapping = {"d1": {("mismatched", 1.0): (0, 40.0), ("mismatched", 2.0): (1, 3.0), ("random", 1.0): (1, 5.0)},
                   "d2": {("mismatched", 1.0): (1, 50.0)}}
        out = bn.checks(b1, b2, pool, mapping)
        c2s = out["cell_counts"]["camera_to_sonar"]["d1"]
        self.assertEqual((c2s["b1_cells"], c2s["b2_cells"], c2s["clips_differing"]), (30, 30, 0))
        s2c = out["cell_counts"]["sonar_to_camera"]["d1"]
        self.assertEqual((s2c["b1_cells"], s2c["b2_cells"], s2c["clips_differing"]), (180, 360, 1))
        self.assertEqual(out["partner_origin"]["d1"], {"mismatched_partners": 2, "same_dive_share": 0.5})
        self.assertEqual(out["partner_origin"]["d2"]["same_dive_share"], 1.0)

    def test_levels_put_the_engine_and_the_probe_on_the_same_cells(self):
        b1, b2 = [{"table": []}], []
        for clip in ("0.00", "10.00"):
            b1[0]["table"] += [[["d1", "all", clip, "camera_to_sonar", "none", "score", "h0"], [-60.0, 100]],
                               [["d1", "all", clip, "camera_to_sonar", "true", "score", "h0"], [-59.0, 100]]]
            b2.append({"setting": "camera_to_sonar_+0",
                       "table": [[["d1", "all", clip, "S", "true", "all"], [-50.0, 100]],
                                 [["d1", "all", clip, "SX_e1", "true", "all"], [-49.0, 100]],
                                 [["d1", "all", clip, "SX_e2", "true", "all"], [-48.0, 100]],
                                 [["d1", "all", clip, "S", "true", "near"], [-9.0, 10]]]})
        out = bn.levels(b1, b2)["camera_to_sonar"]
        self.assertAlmostEqual(out["levels"]["engine_none"]["estimate"], -0.60)
        self.assertAlmostEqual(out["levels"]["probe_S"]["estimate"], -0.50)
        self.assertAlmostEqual(out["levels"]["probe_SX_e2"]["estimate"], -0.48)
        self.assertAlmostEqual(out["engine_none_minus_probe_S"]["estimate"], -0.10)
        self.assertAlmostEqual(out["engine_true_minus_probe_SX_e1"]["estimate"], -0.10)
        self.assertIsNone(bn.levels(b1, b2)["sonar_to_camera"]["levels"]["engine_none"]["estimate"])


def u8(values):
    return base64.b64encode(np.asarray(values, np.uint8).tobytes()).decode()


class AgreementTests(unittest.TestCase):
    def test_identical_and_differing_predictions(self):
        lead_s, lead_c = np.full(960, 100), np.full(180, 50)
        other_s = lead_s.copy()
        other_s[:4] += 3                                    # four cells at the threshold
        other_s[4] += 2                                     # one below it
        steps = [{"top": [{"pred_sonar": u8(lead_s), "pred_camera": u8(lead_c)},
                          {"pred_sonar": u8(lead_s), "pred_camera": u8(lead_c)},
                          {"pred_sonar": u8(other_s), "pred_camera": u8(lead_c)}],
                  "revision": {"before": [{"bits": -0.5}, {"bits": -0.5}, {"bits": -0.6}]}},
                 {"top": [{"pred_sonar": u8(lead_s), "pred_camera": u8(lead_c)}],
                  "revision": {"before": [{"bits": -0.4}, {"bits": -0.4}]}},
                 {"top": None, "revision": None}]
        out = demo.agreement({"steps": steps})
        self.assertEqual(out["pred_sonar"]["pairs"], 2)
        self.assertEqual(out["pred_sonar"]["identical_share"], 0.5)
        self.assertEqual(out["pred_sonar"]["max_differing_cells"], 4)
        self.assertEqual(out["pred_sonar"]["share_with_a_differing_cell"], 0.5)
        self.assertEqual(out["pred_camera"]["identical_share"], 1.0)
        self.assertEqual(out["incoming_steps"], 2)
        self.assertEqual(out["incoming_scores_identical_share"], 0.5)
        self.assertEqual(demo.DIFF_MIN, 3)


class HygieneTests(unittest.TestCase):
    """The frozen integrity tests list their modules; these cover the D16 modules the same way."""

    def test_no_seed_literals_in_the_d16_modules(self):
        for name in ("experiments/stage_10_bottleneck.py", "tests/test_stage_10_bottleneck.py"):
            for line in (ROOT / name).read_text().splitlines():
                self.assertIsNone(re.search(r"(?<![\w.])\d{6,7}(?![\w.])", line), (name, line))

    def test_the_d16_results_carry_no_service_urls(self):
        pattern = re.compile("|".join([re.escape("modal" + ".run"), re.escape("modal" + ".com"),
                                       re.escape("north" + "eastern")]))
        for path in sorted((ROOT / "results" / "stage_10").glob("bottleneck_*.json")):
            self.assertIsNone(pattern.search(path.read_text()), path.name)


if __name__ == "__main__":
    unittest.main()
