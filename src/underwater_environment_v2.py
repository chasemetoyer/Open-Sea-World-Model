"""Stage 7.1-v2: the Stage 7.1 optical toy with a physically ordered foreground occluder.

Version "7.1-v2". The frozen Stage 7.1 simulator (`src/underwater_environment.py`)
is imported, never modified. This module changes exactly one thing: where the
missing-data strip enters image formation.

Stage 7.1 (frozen)
    I = clip(blur(J * T(D) + B * (1 - T(D))) + noise), then strip pixels are set to 0.
    The strip is a sensor validity mask applied AFTER the optics, so the blur
    carries light from an object behind the strip into visible pixels next to it
    (the "leak" found in Stage 7.2: high turbidity made hidden reconstruction better).

Stage 7.1-v2 (this module)
    J' = J with every strip pixel replaced by the occluder albedo,
    D' = D with every strip pixel replaced by the occluder depth,
    I  = clip(blur(J' * T(D') + B * (1 - T(D'))) + noise), then strip pixels are set to 0.
    The strip is an opaque body in the scene, in front of the object. Light from
    whatever is behind it never reaches attenuation, scattering or the sensor.

Complete list of differences from Stage 7.1
    1. Order of image formation: the occluder is composited into the scene radiance
       and depth maps BEFORE attenuation, scattering (blur), noise and clipping.
       In 7.1 the strip is only a validity mask applied after all optics.
    2. One new scene element, the occluder: a matte body with albedo equal to the
       Stage 7.1 background RGB (0.035, 0.045, 0.055) at depth 1.0, i.e. in front of
       every object (objects: depth U[2, 6); background: 8). Its footprint is
       exactly the 7.1 strip (`~latent.masks`). Under water it is less veiled than
       the far background, so at turbidity > 0 the blur spreads its dark silhouette
       a few pixels into the visible image (a halo that is the same whatever the
       hidden object does). In the clean condition it is never seen.
    Unchanged: latent episodes (shapes, motion, wall reflection, colours, depths,
    strip width/position/motion), the `SensorPacket` interface (frames, masks,
    times only), validity masks, optical conditions and coefficients, the
    depth-independent Gaussian blur (edge padding, radius ceil(3 sigma)), the noise
    stream (`latent.noise_seed`, shared by all conditions), clipping to [0, 1],
    zero fill of strip pixels. `latent.clean_rgb` stays the unoccluded scene
    (evaluator-only ground truth), as in 7.1.

Consequences (unit-tested in tests/test_stage_7_1_v2.py)
    - Clean condition (no water, no blur, no noise): bit-identical to 7.1, every pixel.
    - Zero-width strip: bit-identical to 7.1 in every condition.
    - Object entirely behind the occluder: frames bit-identical to an empty scene,
      every condition.
    - Partly hidden object: frames depend only on its visible part.
    - Pixels farther than the blur radius from the strip: bit-identical to 7.1.

Idealization (stated, not solved). The blur stands for forward scattering of light
leaving the composited scene, so scattering of hidden-object light BEHIND the
occluder is neglected, as if the occluder sat just in front of the object. Stage
7.1 is the opposite idealization (all scattering in front of the mask, which is
what happens for missing data at the sensor). The blur stays depth-independent,
so the near occluder is blurred like everything else; attenuation uses the
occluder's own depth. Unitless 2-D toy, not a calibrated ocean model.
"""
from dataclasses import asdict, dataclass, replace

import numpy as np

from src.underwater_environment import OpticalConfig, SensorPacket, _blur, transmission

ENVIRONMENT_VERSION = "7.1-v2"
BACKGROUND_ALBEDO = (.035, .045, .055)  # Stage 7.1 background RGB (generate_latent)
BACKGROUND_DEPTH = 8.                    # Stage 7.1 background depth
NEAREST_OBJECT_DEPTH = 2.                # Stage 7.1/7.2 object depth ~ U[2, 6)


@dataclass(frozen=True)
class OccluderConfig:
    """A matte foreground body covering the strip. Depth must be in front of every object."""
    albedo_rgb: tuple = BACKGROUND_ALBEDO
    depth: float = 1.

    def __post_init__(self):
        albedo = np.asarray(self.albedo_rgb, dtype=float)
        if albedo.shape != (3,) or not np.isfinite(albedo).all() or (albedo < 0).any() or (albedo > 1).any():
            raise ValueError("albedo_rgb must have three finite entries in [0, 1]")
        if not np.isscalar(self.depth) or not np.isfinite(self.depth) or not 0 <= self.depth < NEAREST_OBJECT_DEPTH:
            raise ValueError("occluder depth must be finite, >= 0 and in front of every object (< 2)")


OCCLUDER = OccluderConfig()


def composite_scene(latent, occluder=OCCLUDER):
    """Scene radiance [T,H,W,3] and depth [T,H,W] with the occluder in front of the strip.

    The occluder footprint is the Stage 7.1 strip (`~latent.masks`). Whatever lies
    behind it (object or background) is replaced, so it cannot reach the optics.
    """
    covered = ~latent.masks
    rgb = latent.clean_rgb.copy()
    rgb[covered] = np.asarray(occluder.albedo_rgb, dtype=rgb.dtype)
    depth = latent.depth.copy()
    depth[covered] = occluder.depth
    return rgb, depth


def render_sensor_v2(latent, config=OpticalConfig(), occluder=OCCLUDER):
    """I = clip(blur(J'*T(D') + B*(1-T(D'))) + noise), strip pixels zero-filled.

    J', D' come from `composite_scene`. Everything after compositing is the
    Stage 7.1 `render_sensor` code path (same transmission, blur, noise stream,
    clipping, mask and packet), so any difference from 7.1 comes from the occluder.
    """
    rgb, depth = composite_scene(latent, occluder)
    tr = transmission(depth, config)
    water = np.asarray(config.water_rgb)
    signal = rgb*tr + water*(1-tr)
    frames = np.stack([_blur(frame, config.scattering_sigma*config.turbidity) for frame in signal])
    rng = np.random.default_rng(np.random.SeedSequence(latent.noise_seed))
    frames += config.noise_std*rng.standard_normal(frames.shape)
    frames = np.clip(frames, 0., 1.).astype(np.float32)
    frames[~latent.masks] = 0.
    return SensorPacket(frames, latent.masks.copy(), np.arange(len(frames)))


def occluder_radiance(config, occluder=OCCLUDER):
    """Apparent RGB of the occluder before blur: albedo*T(depth) + water*(1-T(depth))."""
    tr = transmission(np.array(float(occluder.depth)), config)
    return np.asarray(occluder.albedo_rgb, dtype=float)*tr + np.asarray(config.water_rgb)*(1-tr)


def visible_part_only(latent):
    """Evaluator utility: the same episode with every object pixel under the strip removed.

    Hidden object pixels become background (Stage 7.1 albedo and depth). Used to
    check that v2 frames depend only on the visible part of the object.
    """
    hidden = latent.occupancy & ~latent.masks
    rgb = latent.clean_rgb.copy()
    rgb[hidden] = np.asarray(BACKGROUND_ALBEDO, dtype=rgb.dtype)
    depth = latent.depth.copy()
    depth[hidden] = BACKGROUND_DEPTH
    return replace(latent, clean_rgb=rgb, depth=depth, occupancy=latent.occupancy & latent.masks)


def environment_description():
    """Machine-readable summary of the v2 environment for frozen protocols."""
    return {
        "version": ENVIRONMENT_VERSION,
        "module": "src/underwater_environment_v2.py",
        "frozen_base": "src/underwater_environment.py (Stage 7.1, unmodified)",
        "image_formation": "composite occluder into scene radiance and depth -> attenuation T = exp(-depth*turbidity*attenuation) "
                           "and water veil -> Gaussian blur (sigma = scattering_scale*turbidity, edge padding) -> noise (same stream "
                           "as 7.1) -> clip to [0,1] -> strip pixels zero-filled; validity mask supplied",
        "occluder": asdict(OCCLUDER),
        "occluder_rationale": "matte body with the Stage 7.1 background albedo (no new colour constant) at depth 1.0, "
                              "in front of every object (depth U[2,6)); footprint = the Stage 7.1 strip",
        "differences_from_7_1": [
            "the strip is an opaque occluder composited into scene radiance and depth before attenuation, blur, noise "
            "and clipping (7.1: validity mask applied after all optics)",
            "new scene element: occluder albedo (0.035, 0.045, 0.055), depth 1.0; at turbidity > 0 its blurred silhouette "
            "darkens visible pixels within the blur radius of the strip (independent of the hidden object)",
        ],
        "unchanged": ["latent episodes and scene sampling", "SensorPacket interface", "validity masks",
                      "optical conditions and coefficients", "depth-independent blur", "noise stream", "clipping",
                      "zero fill of strip pixels"],
        "idealization": "scattering of hidden-object light behind the occluder is neglected (occluder treated as just in front "
                        "of the object); blur is depth-independent as in 7.1",
    }
