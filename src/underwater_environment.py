"""Stage 7.1: a controlled 2D optical toy, independent of frozen Stage 6.

No learned model, sonar, or physically calibrated underwater rendering. Public
sensor packets contain RGB frames and validity masks only; latent state is a
separate evaluator object. All distances and optical coefficients are unitless.
"""
from dataclasses import dataclass, replace

import numpy as np


FAMILIAR_SHAPES = ("square", "triangle")
# Ring/cross were inspected in Stage 6.7 and are not fresh holdouts.
HELD_OUT_SHAPES = ("crescent", "chevron")
SPLIT_SEEDS = {"train": 710100, "validation": 710200,
               "familiar_test": 710300, "heldout_test": 710400}
VELOCITIES = ((-2, 0), (2, 0), (0, -2), (0, 2))


def _integer(value, name, minimum):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


@dataclass(frozen=True)
class SceneConfig:
    resolution: int = 64
    object_size: int = 15
    steps: int = 12
    occlusion_fraction: float = .18

    def __post_init__(self):
        _integer(self.resolution, "resolution", 16)
        _integer(self.object_size, "object_size", 10)
        _integer(self.steps, "steps", 2)
        if self.object_size % 5 or self.object_size > self.resolution - 4:
            raise ValueError("object_size must be a multiple of 5 with a >=4 pixel motion margin")
        if not np.isfinite(self.occlusion_fraction) or not 0 <= self.occlusion_fraction <= 1:
            raise ValueError("occlusion_fraction must lie in [0,1]")


@dataclass(frozen=True)
class OpticalConfig:
    turbidity: float = 1.
    attenuation_rgb: tuple = (.30, .14, .08)
    water_rgb: tuple = (.025, .16, .23)
    scattering_sigma: float = 1.2
    noise_std: float = .025

    def __post_init__(self):
        for name in ("turbidity", "scattering_sigma", "noise_std"):
            value = getattr(self, name)
            if not np.isscalar(value) or not np.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative")
        for name in ("attenuation_rgb", "water_rgb"):
            value = np.asarray(getattr(self, name), dtype=float)
            if value.shape != (3,) or not np.isfinite(value).all() or (value < 0).any():
                raise ValueError(f"{name} must have three finite nonnegative entries")
            if name == "water_rgb" and (value > 1).any():
                raise ValueError("water_rgb must lie in [0,1]")


CONDITIONS = {
    "clean": OpticalConfig(turbidity=0., scattering_sigma=0., noise_std=0.),
    "low": OpticalConfig(turbidity=.35),
    "high": OpticalConfig(turbidity=1.2),
}


@dataclass(frozen=True)
class ObjectState:
    shape: str
    row: int
    col: int
    velocity_row: int
    velocity_col: int
    depth: float


@dataclass(frozen=True)
class LatentEpisode:
    """Evaluator only. Never pass this object to a perception model."""
    states: tuple
    clean_rgb: np.ndarray
    occupancy: np.ndarray
    depth: np.ndarray
    masks: np.ndarray
    split: str
    episode_index: int
    scene: SceneConfig
    noise_seed: tuple


@dataclass(frozen=True)
class SensorPacket:
    frames: np.ndarray  # T,H,W,3 float32, [0,1]; invalid pixels filled with zero
    masks: np.ndarray   # T,H,W bool; explicit validity, not an intensity threshold
    times: np.ndarray   # integer frame times (unit time step)

    def prefix(self, length):
        """A copied prefix for causal consumers; contains no future observations."""
        _integer(length, "length", 1)
        if length > len(self.frames):
            raise ValueError("prefix exceeds packet length")
        return SensorPacket(self.frames[:length].copy(), self.masks[:length].copy(),
                            self.times[:length].copy())


def shape_mask(name, size):
    """Familiar masks preserve Stage 6 geometry via nearest-neighbor scaling."""
    if name not in FAMILIAR_SHAPES + HELD_OUT_SHAPES:
        raise ValueError("Unknown shape")
    _integer(size, "size", 10)
    if size % 5:
        raise ValueError("Shape size must be a multiple of 5")
    if name in FAMILIAR_SHAPES:
        template = np.ones((5, 5), dtype=bool)
        if name == "triangle":
            template[:2] = [[0, 0, 1, 0, 0], [0, 1, 1, 1, 0]]
        return np.repeat(np.repeat(template, size // 5, axis=0), size // 5, axis=1)
    y, x = np.mgrid[:size, :size].astype(float)
    x = 2 * x / (size - 1) - 1
    y = 2 * y / (size - 1) - 1
    if name == "crescent":
        return (x*x + y*y <= 1) & ((x-.50)**2 + y*y > .82**2)
    return (np.abs(x - (.60 - .95*np.abs(y))) <= .24) & (np.abs(y) <= .90)


def transition(state, scene):
    """Reflect constant cardinal velocity at image boundaries, no wrapping."""
    limit = scene.resolution - scene.object_size
    vr, vc = state.velocity_row, state.velocity_col
    if not 0 <= state.row + vr <= limit:
        vr = -vr
    if not 0 <= state.col + vc <= limit:
        vc = -vc
    return replace(state, row=state.row+vr, col=state.col+vc,
                   velocity_row=vr, velocity_col=vc)


def generate_latent(split, episode_index, scene=SceneConfig()):
    """Random access: episode k never depends on which episodes ran before it.

    Balanced shape assignment is fixed by index. Held-out templates can only be
    selected in heldout_test; train/validation/familiar_test use familiar shapes.
    Separate streams control motion/appearance, occlusion, and sensor noise.
    """
    if split not in SPLIT_SEEDS:
        raise ValueError(f"split must be one of {tuple(SPLIT_SEEDS)}")
    _integer(episode_index, "episode_index", 0)
    seed = SPLIT_SEEDS[split]
    rng = np.random.default_rng(np.random.SeedSequence([seed, episode_index, 0]))
    occ_rng = np.random.default_rng(np.random.SeedSequence([seed, episode_index, 1]))
    shapes = HELD_OUT_SHAPES if split == "heldout_test" else FAMILIAR_SHAPES
    name = shapes[episode_index % len(shapes)]
    limit = scene.resolution - scene.object_size
    vr, vc = VELOCITIES[int(rng.integers(len(VELOCITIES)))]
    state = ObjectState(name, int(rng.integers(limit+1)), int(rng.integers(limit+1)),
                        vr, vc, float(rng.uniform(2., 6.)))
    color = rng.uniform(.65, .95, size=3).astype(np.float32)
    background = np.array([.035, .045, .055], dtype=np.float32)
    template = shape_mask(name, scene.object_size)
    h = scene.resolution
    start = int(occ_rng.integers(h))
    width = int(round(h*scene.occlusion_fraction))
    states, clean, occupancy, depths, masks = [], [], [], [], []
    for t in range(scene.steps):
        occupied = np.zeros((h, h), dtype=bool)
        occupied[state.row:state.row+scene.object_size,
                 state.col:state.col+scene.object_size] = template
        rgb = np.broadcast_to(background, (h, h, 3)).copy()
        rgb[occupied] = color
        depth = np.full((h, h), 8., dtype=np.float32)
        depth[occupied] = state.depth
        # A moving foreground strip provides missing evidence, not object erasure.
        # Its wrap is independent of the reflecting object's trajectory.
        valid = np.ones((h, h), dtype=bool)
        valid[:, (start+t+np.arange(width)) % h] = False
        states.append(state); clean.append(rgb); occupancy.append(occupied)
        depths.append(depth); masks.append(valid)
        state = transition(state, scene)
    return LatentEpisode(tuple(states), np.stack(clean), np.stack(occupancy),
                         np.stack(depths), np.stack(masks), split, episode_index,
                         scene, (seed, episode_index, 2))


def transmission(depth, config):
    depth = np.asarray(depth)
    if not np.isfinite(depth).all() or (depth < 0).any():
        raise ValueError("depth must be finite and nonnegative")
    return np.exp(-depth[..., None] * config.turbidity * np.asarray(config.attenuation_rgb))


def _blur(frame, sigma):
    if sigma <= 0:
        return frame.copy()
    # Finite normalized Gaussian kernel, edge padding, spatial axes only.
    radius = int(np.ceil(3*sigma))
    x = np.arange(-radius, radius+1)
    kernel = np.exp(-.5*(x/sigma)**2)
    kernel /= kernel.sum()
    result = frame
    for axis in (0, 1):
        pad = [(0, 0)] * 3
        pad[axis] = (radius, radius)
        padded = np.pad(result, pad, mode="edge")
        result = np.zeros_like(frame, dtype=np.float64)
        for k, weight in enumerate(kernel):
            slices = [slice(None)] * 3
            slices[axis] = slice(k, k+frame.shape[axis])
            result += weight * padded[tuple(slices)]
    return result


def render_sensor(latent, config=OpticalConfig()):
    """I = blur(J*T + B*(1-T)) + Gaussian noise, then clip and mask.

    Scattering is a global image blur proxy; no volumetric transport is solved.
    The foreground strip is treated as a sensor validity mask after optics.
    """
    tr = transmission(latent.depth, config)
    water = np.asarray(config.water_rgb)
    signal = latent.clean_rgb*tr + water*(1-tr)
    frames = np.stack([_blur(frame, config.scattering_sigma*config.turbidity)
                       for frame in signal])
    # Every condition shares base Gaussian draws, independent of scene generation.
    rng = np.random.default_rng(np.random.SeedSequence(latent.noise_seed))
    frames += config.noise_std*rng.standard_normal(frames.shape)
    frames = np.clip(frames, 0., 1.).astype(np.float32)
    frames[~latent.masks] = 0.
    return SensorPacket(frames, latent.masks.copy(), np.arange(len(frames)))


def masked_mse(prediction, target, mask):
    """RGB MSE over valid pixels; undefined for no evidence (returns NaN)."""
    if prediction.shape != target.shape or prediction.shape[:-1] != mask.shape:
        raise ValueError("Incompatible RGB frame and mask shapes")
    if not np.any(mask):
        return float("nan")
    return float(np.mean((prediction[mask].astype(float)-target[mask])**2))
