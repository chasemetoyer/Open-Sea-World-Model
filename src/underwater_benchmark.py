"""Stage 7.2+ benchmark scenes, built on the frozen Stage 7.1 simulator.

This module never changes how images are made. It only chooses scene
parameters (position, motion, color, occluder, optics) and then calls the
validated Stage 7.1 functions `shape_mask`, `transition` and `render_sensor`.
A unit test shows `build_episode` reproduces Stage 7.1 `generate_latent`
bit-for-bit when it is given the same parameters.

Nuisance values come from random streams that never depend on the shape, so
one scene can be rendered with several shapes (paired familiar/unfamiliar tests).
"""
from dataclasses import dataclass
import hashlib

import numpy as np

from src.underwater_environment import (
    CONDITIONS, LatentEpisode, ObjectState, OpticalConfig, SceneConfig,
    render_sensor, shape_mask, transition,
)

FAMILIAR_SHAPES = ("square", "triangle")
EXPLORATORY_SHAPES = ("crescent", "chevron")  # shown in 7.1 QA images, so exploratory only
RESOLUTION, STEPS, OBJECT_SIZE = 64, 12, 15
BACKGROUND_RGB = np.array([.035, .045, .055], dtype=np.float32)  # same as Stage 7.1

TRAIN_SEED, VALIDATION_SEED = 720100, 720200
TEST_SEEDS = {"7.2": 720300, "7.3": 730300, "7.4": 740300, "7.5": 750300,
              "7.6": 760300, "7.6_confirmatory": 760400}
FROZEN_SHAPE_SEED = 760900

# Familiar motion: 4 cardinal directions x speeds 1, 2, 3.
CARDINAL_VELOCITIES = tuple((dr * speed, dc * speed) for speed in (1, 2, 3)
                            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)))
# Reserved for Stage 7.6 only: never used in training or validation.
DIAGONAL_VELOCITIES = tuple((dr * speed, dc * speed) for speed in (1, 2)
                            for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)))
RESERVED_SIZES = (10, 20)
TEST_OCCLUSION_FRACTIONS = (.10, .25, .40)


@dataclass(frozen=True)
class SceneDraw:
    """Everything about a scene except the object's shape."""
    row_fraction: float  # position as a fraction of the free range, so any size can share it
    col_fraction: float
    velocity: tuple
    depth: float
    color: tuple
    occluder_start: int
    occlusion_fraction: float
    noise_seed: tuple


def draw_scene(seed, index, velocities=CARDINAL_VELOCITIES, occlusion_fraction=None):
    """Draw the shape-independent nuisance values of one scene."""
    scene_rng = np.random.default_rng(np.random.SeedSequence([seed, index, 0]))
    occluder_rng = np.random.default_rng(np.random.SeedSequence([seed, index, 1]))
    velocity = velocities[int(scene_rng.integers(len(velocities)))]
    row_fraction, col_fraction = scene_rng.random(2)
    depth = float(scene_rng.uniform(2., 6.))
    color = tuple(float(c) for c in scene_rng.uniform(.30, .95, size=3))
    start = int(occluder_rng.integers(RESOLUTION))
    if occlusion_fraction is None:
        occlusion_fraction = float(occluder_rng.uniform(.05, .45))
    return SceneDraw(float(row_fraction), float(col_fraction), (int(velocity[0]), int(velocity[1])),
                     depth, color, start, float(occlusion_fraction), (seed, index, 2))


def build_episode(draw, template, shape_name, label, index, steps=STEPS, resolution=RESOLUTION):
    """Simulate one latent episode from explicit parameters, exactly as Stage 7.1 does."""
    size = template.shape[0]
    scene = SceneConfig(resolution=resolution, object_size=size, steps=steps,
                        occlusion_fraction=draw.occlusion_fraction)
    free = resolution - size + 1  # number of possible top-left positions on each axis
    state = ObjectState(shape_name, int(draw.row_fraction * free), int(draw.col_fraction * free),
                        draw.velocity[0], draw.velocity[1], draw.depth)
    color = np.array(draw.color, dtype=np.float32)
    width = int(round(resolution * draw.occlusion_fraction))
    states, clean, occupancy, depths, masks = [], [], [], [], []
    for t in range(steps):
        occupied = np.zeros((resolution, resolution), dtype=bool)
        occupied[state.row:state.row + size, state.col:state.col + size] = template
        rgb = np.broadcast_to(BACKGROUND_RGB, (resolution, resolution, 3)).copy()
        rgb[occupied] = color
        depth = np.full((resolution, resolution), 8., dtype=np.float32)
        depth[occupied] = state.depth
        # Stage 7.1 occluder: a vertical missing-data strip moving one column per frame.
        valid = np.ones((resolution, resolution), dtype=bool)
        valid[:, (draw.occluder_start + t + np.arange(width)) % resolution] = False
        states.append(state)
        clean.append(rgb)
        occupancy.append(occupied)
        depths.append(depth)
        masks.append(valid)
        state = transition(state, scene)
    return LatentEpisode(tuple(states), np.stack(clean), np.stack(occupancy), np.stack(depths),
                         np.stack(masks), label, index, scene, draw.noise_seed)


def training_optics(seed, index):
    """Random optics for the familiar training/validation distribution."""
    rng = np.random.default_rng(np.random.SeedSequence([seed, index, 3]))
    turbidity = float(rng.uniform(0., 1.5))
    scattering = float(rng.uniform(.8, 1.6))
    scale = float(rng.uniform(.75, 1.25))
    noise = float(rng.uniform(0., .05))
    attenuation = tuple(float(scale * a) for a in OpticalConfig().attenuation_rgb)
    return OpticalConfig(turbidity=turbidity, attenuation_rgb=attenuation,
                         scattering_sigma=scattering, noise_std=noise)


def familiar_dataset(seed, count):
    """Training/validation arrays: familiar shapes only (alternating), random optics."""
    frames = np.zeros((count, STEPS, RESOLUTION, RESOLUTION, 3), dtype=np.float32)
    masks = np.zeros((count, STEPS, RESOLUTION, RESOLUTION), dtype=bool)
    occupancy = np.zeros_like(masks)
    for index in range(count):
        name = FAMILIAR_SHAPES[index % 2]
        latent = build_episode(draw_scene(seed, index), shape_mask(name, OBJECT_SIZE),
                               name, f"familiar_{seed}", index)
        packet = render_sensor(latent, training_optics(seed, index))
        frames[index], masks[index], occupancy[index] = packet.frames, packet.masks, latent.occupancy
    return {"frames": frames, "masks": masks, "occupancy": occupancy}


def paired_test_scene(seed, index, templates, conditions=CONDITIONS,
                      occlusion_fractions=TEST_OCCLUSION_FRACTIONS, velocities=CARDINAL_VELOCITIES):
    """One test scene rendered with every shape and every optical condition.

    All shapes share one nuisance draw, so familiar-vs-unfamiliar differences
    are paired by construction. `templates` maps shape name -> boolean mask.
    Returns the draw and {shape: (latent, {condition: packet})}.
    """
    fraction = occlusion_fractions[index % len(occlusion_fractions)]
    draw = draw_scene(seed, index, velocities, fraction)
    episodes = {}
    for name, template in templates.items():
        latent = build_episode(draw, template, name, f"test_{seed}", index)
        episodes[name] = (latent, {c: render_sensor(latent, config) for c, config in conditions.items()})
    return draw, episodes


def standard_templates(names, size=OBJECT_SIZE):
    return {name: shape_mask(name, size) for name in names}


def array_sha256(*arrays):
    """One SHA-256 over the raw bytes of several arrays (used to prove exact regeneration)."""
    digest = hashlib.sha256()
    for array in arrays:
        digest.update(np.ascontiguousarray(array).tobytes())
    return digest.hexdigest()


def is_connected(mask):
    """True if the True pixels form one 4-connected component (and there is at least one)."""
    points = list(zip(*np.nonzero(mask)))
    if not points:
        return False
    seen, stack = {points[0]}, [points[0]]
    while stack:
        r, c = stack.pop()
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < mask.shape[0] and 0 <= nc < mask.shape[1] and mask[nr, nc] and (nr, nc) not in seen:
                seen.add((nr, nc))
                stack.append((nr, nc))
    return len(seen) == len(points)


def _polygon_mask(rng, size):
    """A random star-shaped polygon, rasterized at pixel centers (even-odd rule)."""
    count = int(rng.integers(5, 9))
    angles = np.sort(rng.uniform(0., 2 * np.pi, count))
    radii = rng.uniform(.35, 1., count)
    vx, vy = radii * np.cos(angles), radii * np.sin(angles)
    y, x = np.mgrid[:size, :size].astype(float)
    x, y = 2 * x / (size - 1) - 1, 2 * y / (size - 1) - 1
    inside = np.zeros((size, size), dtype=bool)
    for i in range(count):
        x1, y1, x2, y2 = vx[i], vy[i], vx[i - 1], vy[i - 1]
        crosses = (y1 > y) != (y2 > y)
        edge_x = x1 + (y - y1) * (x2 - x1) / np.where(y2 == y1, 1e-12, y2 - y1)
        inside ^= crosses & (x < edge_x)
    return inside


def frozen_polygon_family(count=8, size=OBJECT_SIZE):
    """Stage 7.6 confirmatory shapes. Frozen by seed; do not visualize before Stage 7.6.

    Accepted shapes are one connected piece, cover 30-75% of the box, and
    overlap each familiar template (same placement) with IoU < 0.8.
    """
    rng = np.random.default_rng(FROZEN_SHAPE_SEED)
    familiar = [shape_mask(name, size) for name in FAMILIAR_SHAPES]
    shapes = {}
    while len(shapes) < count:
        mask = _polygon_mask(rng, size)
        area = mask.mean()
        ious = [(mask & f).sum() / (mask | f).sum() for f in familiar]
        duplicate = any(np.array_equal(mask, other) for other in shapes.values())
        if is_connected(mask) and .30 <= area <= .75 and max(ious) < .8 and not duplicate:
            shapes[f"polygon_{len(shapes)}"] = mask
    return shapes
