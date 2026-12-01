"""Stage 7.6 unfamiliar-object discovery: shifted test families and forcing/novelty measures.

Every shifted family reuses the paired-scene idea: one nuisance draw per scene
(position fractions, color, depth, occluder, sensor noise) is rendered with
the family's shapes, size and motion, so families differ only in the shift.
Nothing here is ever used to train or select a model.
"""
import dataclasses

import numpy as np
import torch
import torch.nn.functional as F

from src.underwater_benchmark import (
    CARDINAL_VELOCITIES, DIAGONAL_VELOCITIES, FAMILIAR_SHAPES, TEST_OCCLUSION_FRACTIONS, build_episode, draw_scene,
)
from src.underwater_environment import CONDITIONS, render_sensor, shape_mask

# family -> (shape names, object size, motion)
EXPLORATORY_FAMILIES = {
    "familiar": (FAMILIAR_SHAPES, 15, "cardinal"),
    "scale_10": (FAMILIAR_SHAPES, 10, "cardinal"),
    "scale_20": (FAMILIAR_SHAPES, 20, "cardinal"),
    "geometry": (("crescent", "chevron"), 15, "cardinal"),
    "motion": (FAMILIAR_SHAPES, 15, "diagonal"),
    "combined": (("crescent", "chevron"), 15, "diagonal"),
}


def family_template(name, size, polygons=None):
    if name.startswith("polygon_"):
        return polygons[name]
    return shape_mask(name, size)


def shifted_scene(seed, index, families, polygons=None, conditions=CONDITIONS):
    """One scene rendered for every family: {family: [(shape, latent, {condition: packet}), ...]}.

    The diagonal velocity comes from its own random stream (component 4), so
    the rest of the draw is identical for cardinal and diagonal families.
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
            out[family].append((name, latent, {c: render_sensor(latent, config) for c, config in conditions.items()}))
    return base, out


def confirmatory_families(index, polygons):
    """Familiar pair plus two frozen polygons (cycled by scene index), all size 15, cardinal motion."""
    names = sorted(polygons)
    pair = (names[(2 * index) % len(names)], names[(2 * index + 1) % len(names)])
    return {"familiar": (FAMILIAR_SHAPES, 15, "cardinal"), "polygons": (pair, 15, "cardinal")}


def familiar_likeness(masks, templates):
    """Best IoU of each mask with any placement of any familiar template (same size), [N].

    High values mean the mask looks like a square/triangle somewhere in the image.
    """
    masks_f = masks.float()[:, None]
    kernel = torch.from_numpy(np.asarray(templates, dtype=np.float32)[:, None]).to(masks.device)
    overlap = F.conv2d(masks_f, kernel)  # [N, J, free, free]
    sizes = masks.flatten(1).sum(1).float()[:, None, None, None]
    template_sizes = kernel.flatten(1).sum(1)[None, :, None, None]
    iou = overlap / (sizes + template_sizes - overlap).clamp(min=1)
    return iou.flatten(1).amax(1)


def evidence_misfit(prob, visible, best_mask):
    """How badly the best familiar explanation fits what the perception model sees, per frame.

    Visible pixels the model calls object (p >= 0.5) but the explanation leaves
    empty, plus visible pixels the explanation fills but the model calls
    background, divided by the number of visible object pixels seen. NaN if the
    model sees no object.
    """
    seen = (prob >= .5) & visible
    explained = best_mask & visible
    disagreement = (seen ^ explained).sum((1, 2)).astype(float)
    count = seen.sum((1, 2)).astype(float)
    return np.where(count > 0, disagreement / np.maximum(count, 1), np.nan)


def auroc(negatives, positives):
    """Probability that a random positive scores above a random negative (ties count half)."""
    a = np.asarray(negatives, dtype=float)
    b = np.asarray(positives, dtype=float)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if len(a) == 0 or len(b) == 0:
        return float("nan")
    values = np.concatenate([a, b])
    ranks = np.empty(len(values))
    ranks[values.argsort(kind="stable")] = np.arange(1, len(values) + 1)
    _, group, counts = np.unique(values, return_inverse=True, return_counts=True)
    ranks = (np.bincount(group, ranks) / counts)[group]  # tied values share their average rank
    return float((ranks[len(a):].sum() - len(b) * (len(b) + 1) / 2) / (len(a) * len(b)))
