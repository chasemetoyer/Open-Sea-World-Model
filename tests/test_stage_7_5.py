"""Stage 7.5 tests: trajectory catalog, evidence maps, exact posterior, proposal, particle convergence."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.underwater_belief import (
    Proposal, TrajectoryCatalog, exact_posterior, learned_evidence, run_particles, velocity_table,
)
from src.underwater_benchmark import CARDINAL_VELOCITIES, FAMILIAR_SHAPES, TEST_SEEDS, build_episode, draw_scene
from src.underwater_environment import shape_mask
from src.underwater_generative import hypothesis_index

TEMPLATES = np.stack([shape_mask(name, 15) for name in FAMILIAR_SHAPES])


def true_hypothesis(catalog, draw, template):
    free = catalog.free
    row = int(draw.row_fraction * free) * free + int(draw.col_fraction * free)
    return template * catalog.rows + CARDINAL_VELOCITIES.index(draw.velocity) * free * free + row


class Stage75Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = TrajectoryCatalog(TEMPLATES)

    def test_catalog_states_match_the_simulator_and_the_structured_index(self):
        draw = draw_scene(TEST_SEEDS["7.5"], 3)
        latent = build_episode(draw, TEMPLATES[1], "triangle", "x", 3)
        h = true_hypothesis(self.catalog, draw, 1)
        for t, state in enumerate(latent.states):
            velocity = CARDINAL_VELOCITIES.index((state.velocity_row, state.velocity_col))
            self.assertEqual(self.catalog.state[h, t], hypothesis_index(1, velocity, state.row, state.col))
            np.testing.assert_array_equal(self.catalog.occupancy(np.array([h]), np.array([1.]), t) > .5, latent.occupancy[t])
        self.assertEqual(velocity_table(15).shape, (12 * 2500, 12))

    def test_learned_evidence_equals_a_direct_sum(self):
        rng = np.random.default_rng(0)
        prob = rng.random((2, 64, 64))
        visible = rng.random((2, 64, 64)) > .3
        base = np.full((64, 64), .05)
        evidence = learned_evidence(prob, visible, base, TEMPLATES, .3)
        r, c = 7, 30
        field = np.where(visible[1], np.log(prob[1] / (1 - prob[1])) - np.log(.05 / .95), 0.)
        direct = .3 * field[r:r + 15, c:c + 15][TEMPLATES[0]].sum()
        self.assertAlmostEqual(evidence[1, 0, r * 50 + c], direct, places=8)

    def test_exact_posterior_is_normalized_and_finds_a_clear_truth(self):
        draw = draw_scene(TEST_SEEDS["7.5"], 5)
        h = true_hypothesis(self.catalog, draw, 0)
        evidence = np.zeros((4, 2, 2500))
        for t in range(4):
            j, position = self.catalog.placement(h, t)
            evidence[t, j, position] = 12.
        log_post = exact_posterior(self.catalog.frame_scores(evidence), np.full(self.catalog.size, -np.log(self.catalog.size)))
        self.assertAlmostEqual(np.exp(log_post[-1]).sum(), 1., places=9)
        self.assertEqual(int(np.argmax(log_post[-1])), h)

    def test_proposal_probabilities_sum_to_one_and_match_sampling(self):
        rng = np.random.default_rng(1)
        state_q = np.zeros(24 * 2500)
        state_q[rng.choice(len(state_q), 5, replace=False)] = [.4, .3, .2, .05, .05]
        proposal = Proposal(self.catalog, state_q, 4)
        every = np.arange(self.catalog.size)
        self.assertAlmostEqual(np.exp(proposal.log_prob(every)).sum(), 1., places=9)
        draws = proposal.sample(200_000, rng)
        top = np.argsort(proposal.log_prob(every))[-3:]
        for h in top:
            self.assertAlmostEqual(np.mean(draws == h), np.exp(proposal.log_prob(np.array([h])))[0], delta=.006)

    def test_particles_converge_to_the_exact_posterior(self):
        rng = np.random.default_rng(2)
        evidence = rng.normal(0, .5, (3, 2, 2500))
        evidence[:, 1] += .3  # mild preference for the second template
        log_prior = np.full(self.catalog.size, -np.log(self.catalog.size))
        exact = np.exp(exact_posterior(self.catalog.frame_scores(evidence), log_prior)[-1])
        exact_template = exact.reshape(2, -1).sum(1)
        state_q = np.full(24 * 2500, 1. / (24 * 2500))
        proposals = [Proposal(self.catalog, state_q, t) for t in range(3)]
        for method in ("fresh", "regenerative"):
            record = run_particles(method, self.catalog, self.catalog.frame_scores(evidence), log_prior, proposals, 40_000, rng)[-1]
            estimate = np.bincount(self.catalog.template_of(record["particles"]), record["weights"], 2)
            self.assertAlmostEqual(estimate[1], exact_template[1], delta=.03, msg=method)


if __name__ == "__main__":
    unittest.main(verbosity=2)
