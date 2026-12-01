"""Stage 7.6 tests: shifted families stay paired, forcing and novelty measures behave as defined."""
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.underwater_benchmark import CARDINAL_VELOCITIES, DIAGONAL_VELOCITIES, FAMILIAR_SHAPES, TEST_SEEDS, frozen_polygon_family
from src.underwater_discovery import (
    EXPLORATORY_FAMILIES, auroc, confirmatory_families, evidence_misfit, familiar_likeness, shifted_scene,
)
from src.underwater_environment import shape_mask
from src.underwater_generative import place_templates

TEMPLATES = np.stack([shape_mask(name, 15) for name in FAMILIAR_SHAPES])


class Stage76Tests(unittest.TestCase):
    def test_shifted_families_share_one_nuisance_draw(self):
        base, scene = shifted_scene(TEST_SEEDS["7.6"], 2, EXPLORATORY_FAMILIES)
        reference = scene["familiar"][0][1]
        for family, entries in scene.items():
            for name, latent, packets in entries:
                np.testing.assert_array_equal(latent.masks, reference.masks)
                self.assertEqual(latent.noise_seed, reference.noise_seed)
                velocity = (latent.states[0].velocity_row, latent.states[0].velocity_col)
                expected = DIAGONAL_VELOCITIES if EXPLORATORY_FAMILIES[family][2] == "diagonal" else CARDINAL_VELOCITIES
                self.assertIn(velocity, expected)
                self.assertEqual(latent.occupancy[0].sum(), shape_mask(name, EXPLORATORY_FAMILIES[family][1]).sum())
        self.assertEqual(scene["motion"][0][1].states[0].depth, reference.states[0].depth)

    def test_confirmatory_scenes_use_frozen_polygons(self):
        polygons = frozen_polygon_family()
        families = confirmatory_families(3, polygons)
        self.assertEqual(families["polygons"][0], ("polygon_6", "polygon_7"))
        _, scene = shifted_scene(TEST_SEEDS["7.6_confirmatory"], 3, families, polygons)
        name, latent, _ = scene["polygons"][0]
        self.assertEqual(latent.occupancy[0].sum(), polygons[name].sum())

    def test_familiar_likeness_and_misfit(self):
        square = torch.from_numpy(place_templates(TEMPLATES, [0], [5], [9]))
        crescent = torch.from_numpy(place_templates(shape_mask("crescent", 15)[None], [0], [5], [9]))
        likeness = familiar_likeness(torch.cat([square, crescent]), TEMPLATES)
        self.assertAlmostEqual(float(likeness[0]), 1.)
        self.assertLess(float(likeness[1]), .9)
        visible = np.ones((1, 64, 64), dtype=bool)
        prob = square.numpy().astype(float)
        self.assertEqual(evidence_misfit(prob, visible, square.numpy())[0], 0.)
        self.assertGreater(evidence_misfit(crescent.numpy().astype(float), visible, square.numpy())[0], .3)
        self.assertTrue(np.isnan(evidence_misfit(np.zeros((1, 64, 64)), visible, square.numpy())[0]))

    def test_auroc(self):
        self.assertEqual(auroc([0, 1, 2], [3, 4]), 1.)
        self.assertEqual(auroc([3, 4], [0, 1]), 0.)
        self.assertEqual(auroc([1, 1], [1, 1]), .5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
