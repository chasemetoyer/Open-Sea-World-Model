"""Stage 8.1 scenes: one latent episode observed by the corrected camera and by the sonar.

The optical side is exactly Stage 7.4/7.6-v2 `shifted_scene_both_renderers` (frozen, imported unchanged): the seven
Stage 7.6 families of one nuisance draw (same position fractions, colour, depth, strip, noise; diagonal velocity from
stream 4), and only its v2 packets are used. The acoustic side is src/underwater_sonar.py, reading the same latent
episodes. Acoustic draws use streams 5-7 of the scene's (seed, index) and never depend on the shape, so paired
familiar and unfamiliar shapes share them, as they share the optical nuisance draws.

Seeds of this study. None occurs in any earlier file (tests/test_stage_8_1.py scans for them).
"""
import numpy as np

from src.underwater_environment import CONDITIONS
from src.underwater_retest_v2 import DISCOVERY_FAMILIES, discovery_families, shifted_scene_both_renderers
from src.underwater_sonar import CAMERA_HEIGHT, SonarConfig, SonarPose

VALIDATION_SEED_8_1 = 810300
SMOKE_SEEDS_8_1 = {"smoke": 819901, "unit_tests": 819902, "timing": 819903, "examples": 819904}
SONAR_POSES = {
    "south": SonarPose(3.2, 8.8, -90.),       # default: faces the patch from the south and covers all of it
    "west": SonarPose(-2.4, 3.2, 0.),         # faces it from the west and covers all of it
    "northeast": SonarPose(7.6, -1.2, 135.),  # oblique, partial coverage (near corner blind, far corner out of range)
}
FAMILIES = DISCOVERY_FAMILIES


def check_tall_objects(latent, config=SonarConfig()):
    """EVALUATOR-SIDE CHECK of the 2D model's premise: every object is taller than the sonar's altitude.

    Object height = camera height - depth. The sonar itself never reads depth.
    """
    heights = CAMERA_HEIGHT - np.array([state.depth for state in latent.states])
    if not (heights > config.altitude).all():
        raise AssertionError("an object is not taller than the sonar altitude: the full-shadow model does not apply")


def multimodal_scene(seed, index, polygons, optical_conditions=CONDITIONS, config=SonarConfig()):
    """{family: [(shape name, latent, {optical condition: v2 SensorPacket}), ...]} for one scene."""
    families = discovery_families(index, polygons)
    _, rendered = shifted_scene_both_renderers(seed, index, families, polygons, optical_conditions)
    out = {}
    for family in FAMILIES:
        out[family] = []
        for name, latent, packets in rendered[family]:
            check_tall_objects(latent, config)
            out[family].append((name, latent, packets["v2"]))
    return out
