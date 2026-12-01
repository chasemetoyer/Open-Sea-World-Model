"""Stage 7.3 tests: catalog indexing, validity, sample-set metrics, shuffle ablation, causality."""
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.stage_7_3 import catalog_marginal, generator_of, render_catalog
from src.underwater_benchmark import (
    CARDINAL_VELOCITIES, FAMILIAR_SHAPES, TEST_SEEDS, TRAIN_SEED, build_episode, draw_scene, standard_templates,
)
from src.underwater_environment import CONDITIONS, render_sensor, shape_mask
from src.underwater_generative import (
    CENTER, FREE, ImaginationCVAE, SamplingReference, catalog_logits, component_counts, familiar_state_labels,
    hypothesis_index, place_templates, sample_set_metrics, shuffle_across_samples, split_hypothesis,
    structurally_valid,
)

TEMPLATES = np.stack([shape_mask(name, 15) for name in FAMILIAR_SHAPES])


class Stage73Tests(unittest.TestCase):
    def test_catalog_index_round_trip_and_labels_render_the_truth(self):
        index = hypothesis_index(1, 7, 23, 41)
        self.assertEqual(tuple(int(x) for x in split_hypothesis(index)), (1, 7, 23, 41))
        labels = familiar_state_labels(TRAIN_SEED, 4)
        for episode in range(4):
            name = FAMILIAR_SHAPES[episode % 2]
            latent = build_episode(draw_scene(TRAIN_SEED, episode), shape_mask(name, 15), name, "x", episode)
            template, velocity, row, col = split_hypothesis(labels[episode])
            np.testing.assert_array_equal(place_templates(TEMPLATES, template, row, col), latent.occupancy)
            self.assertEqual([CARDINAL_VELOCITIES[v] for v in velocity],
                             [(s.velocity_row, s.velocity_col) for s in latent.states])

    def test_catalog_logits_read_the_object_centre(self):
        output = torch.zeros(1, 1, 24, 64, 64)
        template, velocity, row, col = 1, 5, 10, 33
        output[0, 0, template * 12 + velocity, row + CENTER, col + CENTER] = 9.
        self.assertEqual(int(catalog_logits(output)[0, 0].argmax()), hypothesis_index(template, velocity, row, col))

    def test_catalog_rendering_and_marginal(self):
        templates = torch.from_numpy(TEMPLATES.astype(np.float32))
        indices = torch.tensor([hypothesis_index(0, 0, 3, 4), hypothesis_index(1, 11, 49, 0)])
        rendered = render_catalog(indices, templates).numpy()
        np.testing.assert_array_equal(rendered, place_templates(TEMPLATES, [0, 1], [3, 49], [4, 0]))
        probabilities = torch.zeros(1, 24 * FREE * FREE)
        probabilities[0, indices[0]] = .25
        probabilities[0, indices[1]] = .75
        np.testing.assert_allclose(catalog_marginal(probabilities, templates)[0].numpy(), .25 * rendered[0] + .75 * rendered[1])

    def test_structural_validity(self):
        masks = torch.zeros(5, 64, 64, dtype=torch.bool)
        masks[0, 10:25, 10:25] = True                        # one 15 x 15 object: valid
        masks[1, 10:15, 10:15] = masks[1, 30:35, 30:35] = True  # two pieces
        masks[2, 10:12, 5:21] = True                         # 16 pixels wide
        masks[4, 3, 3] = masks[4, 4, 4] = True               # touching only diagonally
        self.assertEqual(component_counts(masks).tolist(), [1, 2, 1, 0, 2])
        self.assertEqual(structurally_valid(masks).tolist(), [True, False, False, False, False])

    def test_sample_set_metrics_by_hand(self):
        truth = torch.zeros(1, 4, 4, dtype=torch.bool)
        truth[0, 0, :2] = True                               # two object pixels
        region = torch.ones(1, 4, 4, dtype=torch.bool)
        samples = torch.zeros(1, 2, 4, 4, dtype=torch.bool)
        samples[0, 0, 0, :2] = True                          # exact
        samples[0, 1, 3, 3] = True                           # wrong: 3 pixels differ
        m = {k: float(v[0]) for k, v in sample_set_metrics(samples, truth, region).items()}
        self.assertAlmostEqual(m["nearest_error"], 0.)
        self.assertEqual(m["exact_coverage"], 1.)
        self.assertAlmostEqual(m["best_iou"], 1.)
        self.assertAlmostEqual(m["diversity"], 3 / 16)       # the two samples differ in 3 pixels
        self.assertAlmostEqual(m["energy_score"], .5 * (0 + np.sqrt(3 / 16)) - .5 * np.sqrt(3 / 16), places=6)
        frequency = samples[0].float().mean(0)
        self.assertAlmostEqual(m["marginal_brier"], float(((frequency - truth[0].float()) ** 2).mean()), places=6)

    def test_shuffle_keeps_every_pixel_frequency(self):
        generator = torch.Generator().manual_seed(0)
        samples = torch.rand(3, 16, 64, 64, generator=generator) < .3
        shuffled = shuffle_across_samples(samples, generator)
        torch.testing.assert_close(shuffled.float().mean(1), samples.float().mean(1))
        self.assertFalse(torch.equal(shuffled, samples))
        torch.testing.assert_close(torch.sort(shuffled.float(), 1)[0], torch.sort(samples.float(), 1)[0])

    def test_cvae_is_causal_and_kl_is_nonnegative(self):
        torch.manual_seed(0)
        model = ImaginationCVAE().eval()
        frames, masks = torch.rand(2, 5, 64, 64, 3), torch.rand(2, 5, 64, 64) > .2
        future = frames.clone()
        future[:, 3:] = torch.rand_like(future[:, 3:])
        with torch.no_grad():
            base = model.sample(frames, masks, 4, torch.Generator().manual_seed(1))
            changed = model.sample(future, masks, 4, torch.Generator().manual_seed(1))
            torch.testing.assert_close(changed[:, :3], base[:, :3])  # frames 0..2 never see frames 3..4
            _, kl = model(frames, masks, (torch.rand(2, 5, 1, 64, 64) > .9).float())
        self.assertTrue((kl >= -1e-5).all())
        self.assertEqual(tuple(base.shape), (2, 5, 4, 1, 64, 64))
        self.assertEqual(generator_of("cvae_shuffled_s73011"), "cvae_shuffled")
        self.assertEqual(generator_of("cvae_s73011"), "cvae")
        self.assertEqual(generator_of("reference_familiar"), "reference_familiar")

    def test_reference_samples_concentrate_on_truth_when_unambiguous(self):
        templates = standard_templates(FAMILIAR_SHAPES)
        latent = build_episode(draw_scene(TEST_SEEDS["7.3"], 1, occlusion_fraction=0.), templates["triangle"], "triangle", "x", 1)
        packet = render_sensor(latent, CONDITIONS["clean"])
        reference = SamplingReference(templates, CONDITIONS["clean"])
        masses = reference.posterior_masses(packet.frames[:3], packet.masks[:3], (2,))[2]
        np.testing.assert_allclose(masses.sum((1, 2)), 1.)
        samples = reference.samples_from_masses(masses, 5, np.random.default_rng(0))
        for t in range(3):
            for k in range(5):
                np.testing.assert_array_equal(samples[t, k], latent.occupancy[t])


if __name__ == "__main__":
    unittest.main(verbosity=2)
