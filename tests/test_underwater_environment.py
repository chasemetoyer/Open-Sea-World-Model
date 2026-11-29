import dataclasses
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.underwater_environment import (
    CONDITIONS, FAMILIAR_SHAPES, HELD_OUT_SHAPES, SPLIT_SEEDS, VELOCITIES,
    ObjectState, OpticalConfig, SceneConfig, SensorPacket, generate_latent,
    masked_mse, render_sensor, shape_mask, transmission, transition,
)


class UnderwaterTests(unittest.TestCase):
    def test_exact_reproducibility_and_random_access(self):
        a = generate_latent("train", 7)
        generate_latent("train", 1)
        b = generate_latent("train", 7)
        self.assertEqual(a.states, b.states)
        for field in ("clean_rgb", "occupancy", "depth", "masks"):
            np.testing.assert_array_equal(getattr(a, field), getattr(b, field))
        for condition in CONDITIONS.values():
            np.testing.assert_array_equal(render_sensor(a, condition).frames,
                                          render_sensor(b, condition).frames)

    def test_split_isolation_and_new_shape_support(self):
        from src.dynamic_environment import SHAPES
        familiar = {shape_mask(s, 15).tobytes() for s in FAMILIAR_SHAPES}
        heldout = {shape_mask(s, 15).tobytes() for s in HELD_OUT_SHAPES}
        self.assertTrue(familiar.isdisjoint(heldout))
        self.assertNotIn("ring", HELD_OUT_SHAPES)
        self.assertNotIn("cross", HELD_OUT_SHAPES)
        for name, mask in SHAPES.items():
            np.testing.assert_array_equal(shape_mask(name, 15),
                                          np.repeat(np.repeat(mask, 3, 0), 3, 1))
        seeds, trajectories = set(), set()
        for split in SPLIT_SEEDS:
            expected = set(HELD_OUT_SHAPES if split == "heldout_test" else FAMILIAR_SHAPES)
            episodes = [generate_latent(split, i) for i in range(16)]
            self.assertEqual({e.states[0].shape for e in episodes}, expected)
            for ep in episodes:
                self.assertNotIn(ep.noise_seed, seeds)
                self.assertNotIn(ep.occupancy.tobytes(), trajectories)
                seeds.add(ep.noise_seed); trajectories.add(ep.occupancy.tobytes())

    def test_clean_identity_and_paired_masks(self):
        ep = generate_latent("heldout_test", 0)
        clean = render_sensor(ep, CONDITIONS["clean"])
        for condition in CONDITIONS.values():
            packet = render_sensor(ep, condition)
            np.testing.assert_array_equal(packet.masks, clean.masks)
            np.testing.assert_array_equal(packet.times, clean.times)
            self.assertTrue(np.isfinite(packet.frames).all())
            self.assertGreaterEqual(packet.frames.min(), 0)
            self.assertLessEqual(packet.frames.max(), 1)
            self.assertTrue((packet.frames[~packet.masks] == 0).all())
        np.testing.assert_array_equal(clean.frames[clean.masks], ep.clean_rgb[clean.masks])
        self.assertEqual(masked_mse(clean.frames, ep.clean_rgb, clean.masks), 0.)

    def test_exhaustive_boundary_and_shape_conservation(self):
        scene = SceneConfig(resolution=24, object_size=10, steps=80)
        limit = scene.resolution-scene.object_size
        for r in range(limit+1):
            for c in range(limit+1):
                for vr, vc in VELOCITIES:
                    old = ObjectState("square", r, c, vr, vc, 3.)
                    new = transition(old, scene)
                    self.assertTrue(0 <= new.row <= limit and 0 <= new.col <= limit)
                    self.assertEqual(abs(new.row-r)+abs(new.col-c), 2)
        for split in ("train", "heldout_test"):
            for i in (0, 1):
                ep = generate_latent(split, i, scene)
                self.assertEqual(ep.occupancy.shape, (80, 24, 24))
                for t, state in enumerate(ep.states):
                    self.assertEqual(ep.occupancy[t].sum(), shape_mask(state.shape, 10).sum())
                    np.testing.assert_array_equal(
                        ep.occupancy[t, state.row:state.row+10, state.col:state.col+10],
                        shape_mask(state.shape, 10))
                    np.testing.assert_allclose(ep.depth[t][ep.occupancy[t]], state.depth)
                    if t:
                        self.assertEqual(state, transition(ep.states[t-1], scene))

    def test_attenuation_formula_depth_and_turbidity(self):
        cfg = OpticalConfig(scattering_sigma=0., noise_std=0.)
        depths = np.array([0., 2., 6.])
        tr = transmission(depths, cfg)
        np.testing.assert_allclose(tr, np.exp(-depths[:, None]*np.array(cfg.attenuation_rgb)))
        np.testing.assert_array_equal(tr[0], np.ones(3))
        self.assertTrue((np.diff(tr, axis=0) < 0).all())
        self.assertTrue((tr[:, 0] <= tr[:, 1]).all())
        self.assertTrue((tr[:, 1] <= tr[:, 2]).all())
        self.assertTrue((transmission(depths, CONDITIONS["high"]) <=
                         transmission(depths, CONDITIONS["low"])).all())
        ep = generate_latent("train", 0, SceneConfig(occlusion_fraction=0.))
        expected = ep.clean_rgb*transmission(ep.depth, cfg) + np.array(cfg.water_rgb)*(1-transmission(ep.depth, cfg))
        np.testing.assert_allclose(render_sensor(ep, cfg).frames, expected, atol=3e-8)

    def test_scattering_reduces_spatial_edge_energy_without_channel_mixing(self):
        ep = generate_latent("train", 0, SceneConfig(occlusion_fraction=0.))
        base = OpticalConfig(turbidity=1., attenuation_rgb=(0., 0., 0.), noise_std=0., scattering_sigma=0.)
        sharp = render_sensor(ep, base).frames
        smooth = render_sensor(ep, dataclasses.replace(base, scattering_sigma=2.)).frames
        energy = lambda x: sum(np.square(np.diff(x.astype(float), axis=a)).sum() for a in (1, 2))
        self.assertLess(energy(smooth), energy(sharp))
        np.testing.assert_allclose(smooth[0, 0, 0], ep.clean_rgb[0, 0, 0], atol=1e-7)

    def test_sensor_noise_statistics_and_common_draws(self):
        ep = generate_latent("train", 0, SceneConfig(occlusion_fraction=0.))
        constant = dataclasses.replace(ep, clean_rgb=np.full_like(ep.clean_rgb, .5))
        cfg = OpticalConfig(turbidity=0., noise_std=.02)
        residual = render_sensor(constant, cfg).frames-.5
        self.assertLess(abs(residual.mean()), .0002)
        self.assertAlmostEqual(float(residual.std()), .02, delta=.0002)
        double = render_sensor(constant, dataclasses.replace(cfg, noise_std=.04)).frames-.5
        np.testing.assert_allclose(double, 2*residual, atol=1e-7)

    def test_occlusion_independent_of_water_and_trajectory(self):
        open_ep = generate_latent("train", 2, SceneConfig(occlusion_fraction=0.))
        ep = generate_latent("train", 2)
        full = generate_latent("train", 2, SceneConfig(occlusion_fraction=1.))
        self.assertTrue(open_ep.masks.all()); self.assertFalse(full.masks.any())
        self.assertEqual(ep.states, open_ep.states)
        np.testing.assert_array_equal(ep.clean_rgb, open_ep.clean_rgb)
        self.assertTrue((~ep.masks).sum(axis=(1, 2)).tolist() == [64*12]*12)
        self.assertTrue(np.any(ep.masks[0] != ep.masks[1]))
        self.assertTrue((render_sensor(full).frames == 0).all())

    def test_packet_boundary_and_causal_prefix(self):
        ep = generate_latent("heldout_test", 0)
        packet = render_sensor(ep)
        self.assertEqual({f.name for f in dataclasses.fields(SensorPacket)}, {"frames", "masks", "times"})
        prefix = packet.prefix(3)
        packet.frames[3:] = .97
        np.testing.assert_array_equal(prefix.frames, packet.frames[:3])
        prefix.frames[:] = 0
        self.assertTrue(packet.frames[:3].any())
        # Rendering a shorter prefix consumes the same noise prefix and no future state.
        short = dataclasses.replace(ep, states=ep.states[:3], clean_rgb=ep.clean_rgb[:3],
                                    depth=ep.depth[:3], masks=ep.masks[:3])
        np.testing.assert_array_equal(render_sensor(short).frames, render_sensor(ep).frames[:3])

    def test_masked_error_ignores_hidden_values_and_empty_is_undefined(self):
        ep = generate_latent("train", 0)
        packet = render_sensor(ep)
        before = masked_mse(packet.frames, ep.clean_rgb, packet.masks)
        packet.frames[~packet.masks] = 1000
        self.assertEqual(masked_mse(packet.frames, ep.clean_rgb, packet.masks), before)
        self.assertTrue(np.isnan(masked_mse(packet.frames, ep.clean_rgb, np.zeros_like(packet.masks))))

    def test_invalid_configuration(self):
        for kwargs in ({"steps": 1}, {"resolution": 12}, {"object_size": 14},
                       {"object_size": 65}, {"steps": 3.5}, {"occlusion_fraction": np.nan},
                       {"occlusion_fraction": -1}, {"occlusion_fraction": 1.1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                SceneConfig(**kwargs)
        for kwargs in ({"turbidity": -1}, {"noise_std": np.nan}, {"scattering_sigma": np.inf},
                       {"water_rgb": (0, 0, 2)}, {"attenuation_rgb": (-1, 0, 0)},
                       {"attenuation_rgb": (1, 2)}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                OpticalConfig(**kwargs)
        for split, index in (("test", 0), ("train", -1), ("train", 1.5)):
            with self.assertRaises(ValueError):
                generate_latent(split, index)
        packet = render_sensor(generate_latent("train", 0))
        for n in (0, 13, 1.5):
            with self.assertRaises(ValueError):
                packet.prefix(n)

    def test_runner_replay_overwrite_guard_and_tamper_detection(self):
        from experiments import stage_7_1 as runner
        original_root = runner.ROOT
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name in ("src/underwater_environment.py", "experiments/stage_7_1.py", "tests/test_underwater_environment.py"):
                (root/name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(original_root/name, root/name)
            output = root/"results"/"stage_7_1"/"smoke"
            with patch.object(runner, "ROOT", root), contextlib.redirect_stdout(io.StringIO()):
                runner.run(output, 2, SceneConfig(steps=2))
                verified = runner.verify(output)
                self.assertEqual(verified["replayed_arrays_exact"], 8*17)
                self.assertEqual(verified["reconstructed_metric_rows"], 24)
                before = (output/"artifact_sha256.json").read_bytes()
                with self.assertRaises(FileExistsError):
                    runner.run(output, 2, SceneConfig(steps=2))
                self.assertEqual(before, (output/"artifact_sha256.json").read_bytes())
                # Even if someone recomputes a changed summary's file checksum,
                # semantic replay must reject its unsupported metric.
                summary = json.loads((output/"summary.json").read_text())
                summary["train"]["clean"]["visible_rgb_mse"]["mean"] = .5
                runner.write_json(output/"summary.json", summary)
                manifest = json.loads(before)
                manifest["summary.json"] = runner.sha(output/"summary.json")
                runner.write_json(output/"artifact_sha256.json", manifest)
                with self.assertRaisesRegex(AssertionError, "Summary does not reconstruct"):
                    runner.verify(output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
