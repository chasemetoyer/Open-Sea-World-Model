"""Stage 7.1-v2 data: Stage 7.2 benchmark scenes rendered with the v2 occluder ordering.

Scene parameters come from the frozen Stage 7.2 sampler (`draw_scene`,
`build_episode`, `training_optics`, `TEST_OCCLUSION_FRACTIONS`); only the
renderer changes. A test scene can be rendered with both renderers from one
latent episode, so 7.1-vs-v2 comparisons are paired pixel for pixel.
"""
import numpy as np

from src.underwater_benchmark import (
    CARDINAL_VELOCITIES, FAMILIAR_SHAPES, OBJECT_SIZE, RESOLUTION, STEPS, TEST_OCCLUSION_FRACTIONS,
    build_episode, draw_scene, training_optics,
)
from src.underwater_environment import CONDITIONS, render_sensor, shape_mask
from src.underwater_environment_v2 import render_sensor_v2

# Seeds for the Stage 7.1-v2 turbidity re-test. None appears anywhere in earlier work
# (checked by tests/test_stage_7_1_v2.py). The training/validation scene draws are
# the shared Stage 7 seeds 720100/720200, re-rendered with v2.
TEST_SEED_V2 = 771300
BOOTSTRAP_SEED_V2 = 771900
SMOKE_SEEDS_V2 = {"test": 799771, "train": 799772, "validation": 799773, "pilot": 799774, "unit_tests": 799775}
RENDERERS = {"7.1": render_sensor, "v2": render_sensor_v2}


def familiar_dataset_v2(seed, count):
    """Stage 7.2 `familiar_dataset`, rendered with v2: same scenes, shapes and optics."""
    frames = np.zeros((count, STEPS, RESOLUTION, RESOLUTION, 3), dtype=np.float32)
    masks = np.zeros((count, STEPS, RESOLUTION, RESOLUTION), dtype=bool)
    occupancy = np.zeros_like(masks)
    for index in range(count):
        name = FAMILIAR_SHAPES[index % 2]
        latent = build_episode(draw_scene(seed, index), shape_mask(name, OBJECT_SIZE), name, f"familiar_{seed}", index)
        packet = render_sensor_v2(latent, training_optics(seed, index))
        frames[index], masks[index], occupancy[index] = packet.frames, packet.masks, latent.occupancy
    return {"frames": frames, "masks": masks, "occupancy": occupancy}


def paired_scene_both_renderers(seed, index, templates, conditions=CONDITIONS,
                                occlusion_fractions=TEST_OCCLUSION_FRACTIONS, velocities=CARDINAL_VELOCITIES):
    """One Stage 7.2-style paired test scene rendered by both renderers.

    The nuisance draw is exactly `paired_test_scene`'s (occluder width by index
    modulo 3). Returns (draw, {shape: (latent, {renderer: {condition: packet}})}).
    """
    fraction = occlusion_fractions[index % len(occlusion_fractions)]
    draw = draw_scene(seed, index, velocities, fraction)
    episodes = {}
    for name, template in templates.items():
        latent = build_episode(draw, template, name, f"test_{seed}", index)
        episodes[name] = (latent, {renderer: {c: render(latent, config) for c, config in conditions.items()}
                                   for renderer, render in RENDERERS.items()})
    return draw, episodes
