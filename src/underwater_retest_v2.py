"""Stage 7.4/7.6-v2: turbidity re-test of forecasting (7.4) and unfamiliar-object discovery (7.6).

Everything here builds on frozen modules and changes no image formation:
- `TrajectoryReferenceV2`: the Stage 7.4 privileged trajectory reference
  (`src/underwater_forecast.py` TrajectoryReference: trajectory posterior, roll-forward)
  with the Stage 7.1-v2 observation model (`src/underwater_reference_v2.py`
  SimulatorReferenceV2: per-frame sufficient statistics of the v2 renderer). Only the
  per-frame statistics differ from the Stage 7.4/7.6 reference.
- `shifted_scene_both_renderers`: Stage 7.6 `shifted_scene` (same nuisance draw, same
  diagonal-velocity stream), with every latent episode rendered by the frozen Stage 7.1
  renderer and by the v2 renderer, so 7.1-vs-v2 comparisons are paired pixel for pixel.
- Common random numbers: `sample_cvae_with_noise` decodes the CVAE prior with supplied
  noise (identical to `ImaginationCVAE.sample` when given the noise `sample` would draw),
  and `choice_from_uniforms` draws from a discrete posterior by inverse CDF (the
  procedure numpy's `Generator.choice` uses). Sharing the noise across the renderer and
  condition versions of one shape changes only the variance of paired contrasts, never
  the expected score.
"""
import dataclasses

import numpy as np
import torch

from src.underwater_benchmark import CARDINAL_VELOCITIES, DIAGONAL_VELOCITIES, TEST_OCCLUSION_FRACTIONS, build_episode, draw_scene
from src.underwater_benchmark_v2 import RENDERERS
from src.underwater_discovery import EXPLORATORY_FAMILIES, confirmatory_families, family_template
from src.underwater_environment import CONDITIONS
from src.underwater_forecast import TrajectoryReference
from src.underwater_reference_v2 import SimulatorReferenceV2

# Seeds of this study. None occurs in any earlier file (tests/test_stage_7_4_7_6_v2.py scans for them).
TEST_SEEDS_RETEST = {"forecasting": 774300, "discovery": 776300}
BOOTSTRAP_SEEDS_RETEST = {"forecasting": 774900, "discovery": 776900}
SAMPLING_SEED_RETEST = 774700  # shared CVAE / reference sampling noise of the forecasting part
SMOKE_SEEDS_RETEST = {"test_forecasting": 799781, "test_discovery": 799782, "train": 799783, "validation": 799784,
                      "pilot_forecasting": 799785, "pilot_discovery": 799786, "unit_tests": 799787, "sampling": 799788}

# Discovery families in a fixed order: the Stage 7.6 confirmatory polygons first among the shifts,
# then the Stage 7.6 exploratory families. family -> (shape names or None for polygons, size, motion).
DISCOVERY_FAMILIES = ("familiar", "polygons", "scale_10", "scale_20", "geometry", "motion", "combined")
SHIFTED_FAMILIES = DISCOVERY_FAMILIES[1:]


class TrajectoryReferenceV2(SimulatorReferenceV2, TrajectoryReference):
    """PRIVILEGED trajectory reference for the v2 renderer.

    Method resolution: __init__ and frame_statistics from SimulatorReferenceV2 (v2
    observation model); trajectory_weights and future_marginal from the Stage 7.4
    TrajectoryReference; log_evidence and occupancy from the Stage 7.2 reference.
    """


def reference_for(renderer, templates, optics, velocities=CARDINAL_VELOCITIES):
    """The privileged trajectory reference matched to a renderer ("7.1" or "v2")."""
    cls = TrajectoryReference if renderer == "7.1" else TrajectoryReferenceV2
    return cls(templates, optics, velocities=velocities)


def discovery_families(index, polygons):
    """The seven Stage 7.6 families of one discovery scene, in DISCOVERY_FAMILIES order.

    Polygons: the Stage 7.6 confirmatory pair, cycled by scene index ((2i, 2i+1) mod 8).
    """
    families = {"familiar": EXPLORATORY_FAMILIES["familiar"],
                "polygons": confirmatory_families(index, polygons)["polygons"]}
    families.update({name: EXPLORATORY_FAMILIES[name] for name in DISCOVERY_FAMILIES[2:]})
    return {name: families[name] for name in DISCOVERY_FAMILIES}


def shifted_scene_both_renderers(seed, index, families, polygons=None, conditions=CONDITIONS):
    """Stage 7.6 `shifted_scene`, every latent rendered by both renderers.

    Returns (base draw, {family: [(shape, latent, {renderer: {condition: packet}}), ...]}).
    The draw logic is copied from src/underwater_discovery.py shifted_scene (unit-tested to
    give bit-identical 7.1 packets).
    """
    fraction = TEST_OCCLUSION_FRACTIONS[index % len(TEST_OCCLUSION_FRACTIONS)]
    base = draw_scene(seed, index, CARDINAL_VELOCITIES, fraction)
    motion_rng = np.random.default_rng(np.random.SeedSequence([seed, index, 4]))
    diagonal = DIAGONAL_VELOCITIES[int(motion_rng.integers(len(DIAGONAL_VELOCITIES)))]
    out = {}
    for family, (shapes, size, motion) in families.items():
        draw = base if motion == "cardinal" else dataclasses.replace(base, velocity=diagonal)
        out[family] = []
        for name in shapes:
            latent = build_episode(draw, family_template(name, size, polygons), name, f"shift_{seed}", index)
            out[family].append((name, latent, {renderer: {c: render(latent, config) for c, config in conditions.items()}
                                               for renderer, render in RENDERERS.items()}))
    return base, out



@torch.no_grad()
def sample_cvae_with_noise(model, frames, masks, noise, rows=None):
    """Decoder probabilities of `ImaginationCVAE` prior draws z = mean + sd * noise[k].

    frames [B,T,H,W,3], masks [B,T,H,W] (tensors on the model's device); noise [K, B*T, latent]
    (any device). `rows` optionally selects which of the B*T (sequence, frame) rows to decode.
    Returns [K, rows, outputs, H, W]. With rows=None and noise[k] equal to the k-th draw that
    `model.sample` makes, the result equals `model.sample(...)` (axes reordered).
    """
    h, skips = model.observe(frames, masks)
    mean, log_sd = model.prior(h)
    if rows is not None:
        rows = torch.as_tensor(rows, device=h.device)
        h, mean, log_sd = h[rows], mean[rows], log_sd[rows]
        skips = tuple(s[rows] for s in skips)
        noise = noise[:, rows.cpu()] if noise.device.type == "cpu" else noise[:, rows]
    draws = [torch.sigmoid(model.decode(h, skips, mean + log_sd.exp() * noise[k].to(mean.device)))
             for k in range(len(noise))]
    return torch.stack(draws)


def choice_from_uniforms(weights, uniforms):
    """Indices drawn from the discrete distribution `weights` (any shape, flattened) by inverse CDF.

    Same procedure as numpy Generator.choice(p=...): cdf = cumsum(p) / total, index =
    searchsorted(cdf, u, side="right"). Sharing `uniforms` across conditions couples the draws.
    """
    cdf = np.cumsum(np.asarray(weights, dtype=float).ravel())
    cdf /= cdf[-1]
    return np.minimum(np.searchsorted(cdf, uniforms, side="right"), len(cdf) - 1)
