"""Stage 8.1: a 2D forward-looking sonar (FLS) channel for the Stage 7 underwater world.

PHYSICAL APPROXIMATION, NOT A CALIBRATED ACOUSTIC SIMULATOR. No beam pattern, source level, target strength,
seafloor backscatter or gain law here was measured on a real device. Levels are relative (dB re an arbitrary
reference). research/stage_8_1/LITERATURE.md gives the source of each model component and lists what calibration
would require.

World, shared with the optical camera of src/underwater_environment_v2.py (which is imported nowhere here and is
not modified):
- The 64 x 64 latent plane is a seafloor patch with PIXEL_SIZE = 0.1 m per pixel. Pixel (row, col) covers
  x in [col, col + 1) * PIXEL_SIZE and y in [row, row + 1) * PIXEL_SIZE. y points down the image, and angles are
  measured from +x toward +y.
- The camera looks down from CAMERA_HEIGHT = 8 m (the Stage 7 background depth). Objects are upright prisms standing
  on the floor: footprint = latent.occupancy, height = 8 - depth >= 2 m.
- The sonar sits at a nominal altitude of 0.5 m with the top edge of its beam horizontal. It ensonifies only the
  floor and the object walls below 0.5 m. Every object is taller, so it blocks the beam completely and its shadow
  runs to the end of the range window (the regime H <= h of the shadow geometry). The optical strip, a camera-side
  occluder at 7 m, is never ensonified, so the sonar sees under it.
- 2D approximation. Ranges are horizontal ranges and elevation is collapsed. Not modelled: a vertical beam pattern,
  layover, near-range dimming, multipath, crosstalk, Doppler, refraction, finite shadows. One ping per frame, with
  motion during a ping ignored.

What the sonar reads from a LatentEpisode: `occupancy`, and the scene identity `noise_seed[:2]`, which seeds its
own random streams. Nothing else: not depth, colour, the strip mask, states or labels. The image depends on the
scene only through the first-hit range of each fine ray, so geometry behind the visible surface cannot leak.

Image formation per ping:
1. First hits. A fixed fan of fine rays at the centres of equal angular steps; with an even number of rays (the
   default) no ray points exactly along the heading. The exact entry distance of each ray into the nearest occupied
   pixel square (slab method), or none.
2. Incidence. A least-squares line through the chain of neighbouring hit points (the visible surface only).
3. Echo energy per fine element (linear power before gain), with L(r) = r^-4 10^(-2 alpha0 r / 10):
     wall hit  mu_obj * ts * [(1 - kappa) cos a + kappa exp(-a^2 / (2 w^2))] * r dbeta * band * L(r)
               (Lambert cos^2 per unit area times the 1 / cos a footprint, plus a narrow specular lobe;
               band = the ensonified wall height, the sonar altitude)
     seafloor  mu_floor * sin^2(g) * r dbeta dr * L(r), with g = atan(altitude / r). Only before the ray's first hit.
     clutter   sigma_c * L(r) for false-return points, only before the first hit.
4. Coherent speckle. Element amplitude sqrt(E) * g with g ~ CN(0, 1), fixed per episode on the fine polar grid
   (world-fixed for a static sonar). Seafloor speckle is therefore static, while object speckle changes as the
   object moves. Clutter points carry their own random phase.
5. Resolution. The amplitude pattern of a shaded line array (Hann by default: 1 deg at -3 dB, -32 dB sidelobes) is
   applied along bearing, and a Gaussian pulse envelope along range. Both are evaluated at the output beams and range
   bins by fixed-order shifted sums with zero padding: float64, no BLAS, so outputs are bit-reproducible.
6. Condition. Extra attenuation per range bin, complex Gaussian receiver noise, then |.|^2. The clean condition is
   the noise-free expectation: element powers convolved with the squared patterns.
7. Gain 30 log10 r + 2 alpha0 r (the seafloor law), dB re a fixed reference, a fixed dynamic range, float32 in [0, 1].
   There is no per-frame normalization.
"""
from dataclasses import asdict, dataclass
from functools import lru_cache

import numpy as np

ENVIRONMENT_VERSION = "8.1"
PIXEL_SIZE = .1          # metres per latent pixel (a Stage 8 declaration; the Stage 7 world is unitless)
CAMERA_HEIGHT = 8.       # the Stage 7 background depth, read as the camera height above the seafloor (m)
RESOLUTION = 64
TILE = RESOLUTION * PIXEL_SIZE
SHADINGS = ("hann", "uniform")
CATEGORY_NAMES = ("seafloor", "object_surface", "shadow", "mixed")   # polar cell categories (evaluator-only)


# ----------------------------------------------------------------------------- configuration

def _finite(value, name, minimum=None, strict=False):
    if isinstance(value, (bool, np.bool_)) or not np.isscalar(value) or not np.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if minimum is not None and (value <= minimum if strict else value < minimum):
        raise ValueError(f"{name} must be {'>' if strict else '>='} {minimum}")


def _integer(value, name, minimum):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


@dataclass(frozen=True)
class SonarPose:
    """Sonar position (m, world frame) and heading of the fan centre (degrees, from +x toward +y)."""
    x: float
    y: float
    heading_deg: float

    def __post_init__(self):
        for name in ("x", "y", "heading_deg"):
            _finite(getattr(self, name), name)


@dataclass(frozen=True)
class SonarConfig:
    """Sensor and medium. Defaults are in the range of commercial 0.7-1.2 MHz FLS (LITERATURE.md, section 1).

    frequency_hz and sound_speed are descriptive: they name the device the defaults correspond to and are not used
    in computation. The beam pattern is set by beamwidth_deg, and the absorption is given directly.
    """
    frequency_hz: float = 900e3
    sound_speed: float = 1500.
    aperture_deg: float = 120.           # horizontal fan
    beams: int = 256
    rays_per_beam: int = 4               # fine rays per beam spacing
    beamwidth_deg: float = 1.            # -3 dB (power) width of a receive beam, the same at every bearing
    shading: str = "hann"                # aperture shading of the receive array: "hann" (-32 dB) or "uniform" (-13 dB)
    beam_support_deg: float = 4.         # pattern truncated beyond +-4 deg: at about -58 dB (hann), -21 dB (uniform)
    min_range: float = 2.
    max_range: float = 10.
    range_bins: int = 160
    pulse_fwhm: float = .075             # power FWHM of the pulse envelope: the range resolution (m)
    fine_range_step: float = .0125
    altitude: float = .5                 # nominal sonar altitude (m): grazing angle and ensonified wall band
    absorption_db_per_m: float = .3      # nominal one-way absorption alpha0 (seawater, 0.9 MHz, Francois-Garrison)
    mu_object_db: float = -10.           # wall backscatter coefficient (illustrative, relative)
    mu_floor_db: float = -20.            # seafloor backscatter coefficient (illustrative, relative)
    specular_fraction: float = .2        # kappa
    specular_width_deg: float = 10.      # w
    target_strength_spread_db: float = 3.    # per-scene target-strength factor, uniform in +-spread
    surface_window: float = .1           # half-width (m) of the least-squares surface fit
    surface_gap: float = .15             # neighbouring hit points farther apart than this break the surface chain
    surface_rays: int = 48               # largest ray offset searched for the surface fit
    isolated_incidence_deg: float = 80.  # incidence given to a hit without enough neighbours (near grazing)
    false_candidates: int = 64           # fixed number of false-return candidates per ping
    false_strength_db: float = -45.      # mean clutter point strength (linear energy units of the model, dB)
    false_strength_spread_db: float = 6.
    dynamic_range_db: float = 60.
    headroom_db: float = 6.              # a normal-incidence wall return maps to 1 - headroom / dynamic range

    def __post_init__(self):
        for name in ("frequency_hz", "sound_speed", "aperture_deg", "beamwidth_deg", "beam_support_deg", "pulse_fwhm",
                     "fine_range_step", "altitude", "dynamic_range_db", "surface_window", "surface_gap",
                     "specular_width_deg"):
            _finite(getattr(self, name), name, 0., strict=True)
        for name in ("absorption_db_per_m", "target_strength_spread_db", "false_strength_spread_db", "headroom_db",
                     "isolated_incidence_deg"):
            _finite(getattr(self, name), name, 0.)
        for name in ("mu_object_db", "mu_floor_db", "false_strength_db"):
            _finite(getattr(self, name), name)
        for name, minimum in (("beams", 1), ("rays_per_beam", 1), ("range_bins", 1), ("surface_rays", 1),
                              ("false_candidates", 0)):
            _integer(getattr(self, name), name, minimum)
        if self.shading not in SHADINGS:
            raise ValueError(f"shading must be one of {SHADINGS}")
        if not 0 <= self.specular_fraction <= 1:
            raise ValueError("specular_fraction must lie in [0, 1]")
        if not self.aperture_deg < 180:
            raise ValueError("aperture_deg must be < 180")
        if not 0 < self.min_range < self.max_range:
            raise ValueError("need 0 < min_range < max_range")
        if self.isolated_incidence_deg > 90:
            raise ValueError("isolated_incidence_deg must be <= 90")
        fine = (self.max_range - self.min_range) / self.fine_range_step
        ratio = fine / self.range_bins
        if abs(fine - round(fine)) > 1e-9 or abs(ratio - round(ratio)) > 1e-9 or round(ratio) < 1:
            raise ValueError("the range window must hold an integer number of fine steps per range bin")


@dataclass(frozen=True)
class AcousticCondition:
    """Acoustic degradation, independent of the optical turbidity conditions.

    speckle False gives the noise-free expectation and requires no noise and no false returns.
    snr_db: the mean seafloor echo at the last range bin over the receiver noise power, before gain and BEFORE the
      extra attenuation. With extra attenuation the effective SNR at the last bin is lower by
      2 * extra_attenuation_db_per_m * r (degraded: 0 dB nominal, about -10 dB effective at 10 m).
    false_returns_per_ping: the expected number of ACTIVE false-return candidates per ping, before the shadow cut.
      Candidates behind the first hit of their ray are not seen, so the visible rate is lower (about 0.9 times in
      the validation scenes).
    """
    speckle: bool
    snr_db: float | None
    false_returns_per_ping: float
    extra_attenuation_db_per_m: float

    def __post_init__(self):
        _finite(self.false_returns_per_ping, "false_returns_per_ping", 0.)
        _finite(self.extra_attenuation_db_per_m, "extra_attenuation_db_per_m", 0.)
        if self.snr_db is not None:
            _finite(self.snr_db, "snr_db")
        if not self.speckle and (self.snr_db is not None or self.false_returns_per_ping > 0):
            raise ValueError("a condition without speckle is the noise-free expectation: no noise, no false returns")


ACOUSTIC_CONDITIONS = {
    "clean": AcousticCondition(speckle=False, snr_db=None, false_returns_per_ping=0., extra_attenuation_db_per_m=0.),
    "standard": AcousticCondition(speckle=True, snr_db=10., false_returns_per_ping=1., extra_attenuation_db_per_m=0.),
    "degraded": AcousticCondition(speckle=True, snr_db=0., false_returns_per_ping=3., extra_attenuation_db_per_m=.5),
}
DEFAULT_POSE = SonarPose(3.2, 8.8, -90.)    # south of the patch, facing it; covers the whole camera tile


# ----------------------------------------------------------------------------- coordinate frames

def pixel_centres():
    """World coordinates (x, y) of the 64 x 64 pixel centres, each [64, 64]."""
    rows, cols = np.mgrid[:RESOLUTION, :RESOLUTION].astype(np.float64)
    return (cols + .5) * PIXEL_SIZE, (rows + .5) * PIXEL_SIZE


def world_to_pixel(x, y):
    """Continuous pixel coordinates (row, col) of world points; pixel (r, c) spans [r, r + 1) x [c, c + 1)."""
    return np.asarray(y, dtype=np.float64) / PIXEL_SIZE, np.asarray(x, dtype=np.float64) / PIXEL_SIZE


def wrap_angle(angle):
    """Wrap radians to [-pi, pi)."""
    return (np.asarray(angle, dtype=np.float64) + np.pi) % (2 * np.pi) - np.pi


def world_to_polar(x, y, pose):
    """Range (m) and bearing (rad, positive to starboard) of world points seen from the sonar pose."""
    dx = np.asarray(x, dtype=np.float64) - pose.x
    dy = np.asarray(y, dtype=np.float64) - pose.y
    return np.hypot(dx, dy), wrap_angle(np.arctan2(dy, dx) - np.radians(pose.heading_deg))


def polar_to_world(rng, bearing, pose):
    angle = np.radians(pose.heading_deg) + np.asarray(bearing, dtype=np.float64)
    rng = np.asarray(rng, dtype=np.float64)
    return pose.x + rng * np.cos(angle), pose.y + rng * np.sin(angle)


# ----------------------------------------------------------------------------- fan geometry (static per config and pose)

def aperture_pattern(f, shading):
    """Amplitude pattern of a shaded continuous line aperture against f = (L / lambda) sin(angle); 1 at f = 0.

    uniform: sinc(f), first sidelobe -13 dB. hann: sinc(f) / (1 - f^2), the transform of a raised cosine,
    peak sidelobe -32 dB (Harris 1978).
    """
    f = np.asarray(f, dtype=np.float64)
    if shading == "uniform":
        return np.sinc(f)
    denominator = 1. - f * f
    near = np.abs(denominator) < 1e-12
    return np.where(near, .5, np.sinc(f) / np.where(near, 1., denominator))


def half_power_point(shading):
    """f at which the power pattern falls to one half (bisection on the monotone main lobe)."""
    low, high = 0., 1. if shading == "uniform" else 2.
    for _ in range(200):
        middle = (low + high) / 2
        if aperture_pattern(middle, shading) ** 2 > .5:
            low = middle
        else:
            high = middle
    return (low + high) / 2


@dataclass(frozen=True)
class FanGeometry:
    """Everything about the fan that depends only on the config and the pose (never on the scene)."""
    ray_bearings: np.ndarray    # [rays] rad, relative to the heading
    directions: np.ndarray      # [rays, 2] unit vectors (dx, dy)
    fine_ranges: np.ndarray     # [fine] centres of the fine range steps (m)
    bin_ranges: np.ndarray      # [range_bins] centres of the output range bins (m)
    beam_bearings: np.ndarray   # [beams] centres of the output beams (rad)
    beam_offsets: np.ndarray    # fine-ray offsets m of the beam taps (output beam b reads ray rays_per_beam*b + m)
    beam_weights: np.ndarray    # amplitude weights of those taps
    range_offsets: np.ndarray   # fine-range offsets of the pulse taps
    range_weights: np.ndarray   # amplitude weights of those taps
    floor_energy: np.ndarray    # [fine] seafloor echo energy of a lit fine element, before gain
    spreading: np.ndarray       # [fine] L(r) = r^-4 10^(-2 alpha0 r / 10) at the fine range centres
    gain: np.ndarray            # [range_bins] 30 log10 r + 2 alpha0 r, linear
    reference: float            # gain-compensated clean intensity of a normal-incidence wall (0 dB of the display)
    floor_last_bin: float       # mean clean seafloor power in the last range bin, before gain (the SNR reference)
    ray_step: float             # angular spacing of the fine rays (rad)
    tile_fraction: np.ndarray   # [range_bins, beams] fraction of each polar cell's nominal footprint on the camera tile


def _readonly(array):
    array = np.ascontiguousarray(array)
    array.setflags(write=False)
    return array


@lru_cache(maxsize=16)
def fan_geometry(config, pose):
    aperture = np.radians(config.aperture_deg)
    rays = config.beams * config.rays_per_beam
    step = aperture / rays
    ray_bearings = -aperture / 2 + (np.arange(rays) + .5) * step
    angles = np.radians(pose.heading_deg) + ray_bearings
    directions = np.stack([np.cos(angles), np.sin(angles)], 1)
    fine = int(round((config.max_range - config.min_range) / config.fine_range_step))
    ratio = fine // config.range_bins
    fine_ranges = config.min_range + (np.arange(fine) + .5) * config.fine_range_step
    bin_width = (config.max_range - config.min_range) / config.range_bins
    bin_ranges = config.min_range + (np.arange(config.range_bins) + .5) * bin_width
    beam_bearings = -aperture / 2 + (np.arange(config.beams) + .5) * (aperture / config.beams)
    # Beam taps. Output beam b and fine ray j = rays_per_beam * b + m differ in bearing by (c - m) * step. The pattern
    # depends on the aperture in wavelengths only, set so that the -3 dB width equals beamwidth_deg.
    aperture_over_lambda = half_power_point(config.shading) / np.sin(np.radians(config.beamwidth_deg) / 2)
    c = (config.rays_per_beam - 1) / 2
    support = np.radians(config.beam_support_deg)
    reach = int(np.floor(support / step + c)) + 1
    m = np.arange(-reach, reach + 1)
    keep = np.abs((c - m) * step) <= support
    beam_offsets = m[keep]
    beam_weights = aperture_pattern(aperture_over_lambda * np.sin((c - beam_offsets) * step), config.shading)
    # Pulse taps (Gaussian amplitude envelope whose power has FWHM pulse_fwhm), within +-4 sigma of the power.
    sigma = config.pulse_fwhm / (2 * np.sqrt(2 * np.log(2)))
    cr = (ratio - 1) / 2
    reach_r = int(np.floor(4 * sigma / config.fine_range_step + cr)) + 1
    mr = np.arange(-reach_r, reach_r + 1)
    keep_r = np.abs((cr - mr) * config.fine_range_step) <= 4 * sigma
    range_offsets = mr[keep_r]
    range_weights = np.exp(-((cr - range_offsets) * config.fine_range_step) ** 2 / (4 * sigma ** 2))
    # Medium and levels.
    alpha0 = config.absorption_db_per_m
    spreading = fine_ranges ** -4 * 10 ** (-2 * alpha0 * fine_ranges / 10)
    grazing_sin2 = config.altitude ** 2 / (config.altitude ** 2 + fine_ranges ** 2)
    floor_energy = (10 ** (config.mu_floor_db / 10) * grazing_sin2 * fine_ranges * step * config.fine_range_step
                    * spreading)
    gain = bin_ranges ** 3 * 10 ** (2 * alpha0 * bin_ranges / 10)
    beam_power = float((beam_weights ** 2).sum())
    reference = 10 ** (config.mu_object_db / 10) * config.altitude * step * beam_power
    # Mean clean seafloor power in the last bin (uniform lit floor across rays, zero padding beyond the window).
    last = ratio * (config.range_bins - 1) + range_offsets
    inside = (last >= 0) & (last < fine)
    floor_last_bin = float((range_weights[inside] ** 2 * floor_energy[last[inside]]).sum() * beam_power)
    # Fraction of each polar cell's nominal footprint (its fine rays x fine steps) that lies on the camera tile.
    x, y = polar_to_world(fine_ranges[None, :], ray_bearings[:, None], pose)
    on_tile = (x >= 0) & (x < TILE) & (y >= 0) & (y < TILE)
    tile_fraction = on_tile.reshape(config.beams, config.rays_per_beam, config.range_bins, ratio).mean((1, 3)).T
    return FanGeometry(_readonly(ray_bearings), _readonly(directions), _readonly(fine_ranges), _readonly(bin_ranges),
                       _readonly(beam_bearings), _readonly(beam_offsets), _readonly(beam_weights),
                       _readonly(range_offsets), _readonly(range_weights), _readonly(floor_energy), _readonly(spreading),
                       _readonly(gain), float(reference), floor_last_bin, float(step),
                       _readonly(tile_fraction.astype(np.float32)))


# ----------------------------------------------------------------------------- first hits and the visible surface

def first_hits(occupancy, pose, directions):
    """Exact first hit of every ray with the occupied pixel squares (slab method).

    Returns (range [rays], +inf where the ray hits nothing; hit pixel [rays, 2] as (row, col), -1 where none).
    A ray that only touches a pixel corner or edge (zero-length chord) does not hit it.
    """
    rows, cols = np.nonzero(occupancy)
    count = len(directions)
    if len(rows) == 0:
        return np.full(count, np.inf), np.full((count, 2), -1, dtype=np.int64)
    x0, x1 = cols * PIXEL_SIZE, (cols + 1) * PIXEL_SIZE
    y0, y1 = rows * PIXEL_SIZE, (rows + 1) * PIXEL_SIZE

    def slab(origin, direction, low, high):
        d = direction[:, None]
        with np.errstate(divide="ignore", invalid="ignore"):
            t_low, t_high = (low[None] - origin) / d, (high[None] - origin) / d
        near, far = np.minimum(t_low, t_high), np.maximum(t_low, t_high)
        parallel = d == 0
        inside = (low[None] <= origin) & (origin < high[None])
        near = np.where(parallel, np.where(inside, -np.inf, np.inf), near)
        far = np.where(parallel, np.where(inside, np.inf, -np.inf), far)
        return near, far

    near_x, far_x = slab(pose.x, directions[:, 0], x0, x1)
    near_y, far_y = slab(pose.y, directions[:, 1], y0, y1)
    enter, leave = np.maximum(near_x, near_y), np.minimum(far_x, far_y)
    if ((enter < 0) & (leave > 0)).any():
        raise ValueError("the sonar lies inside an occupied pixel")
    hit = (enter < leave) & (leave > 0)
    distance = np.where(hit, enter, np.inf)
    best = distance.argmin(1)
    rng = distance[np.arange(count), best]
    pixel = np.stack([rows[best], cols[best]], 1).astype(np.int64)
    pixel[~np.isfinite(rng)] = -1
    return rng, pixel


def surface_incidence(points, hit, directions, config):
    """Incidence angle (rad) of each hit from a least-squares line through neighbouring visible hit points.

    Neighbours are hits on rays within config.surface_rays, on the same unbroken chain of hits (consecutive hit
    points at most surface_gap apart) and within surface_window of the hit. Fewer than 3 points: the hit counts as
    isolated (near grazing). Only visible surface points are used, never the mask: a smoothed or Sobel gradient
    would reach behind the surface and leak hidden geometry. NaN where a ray has no hit.
    """
    count = len(hit)
    alpha = np.full(count, np.nan)
    if not hit.any():
        return alpha
    p = np.where(hit[:, None], points, 0.)
    linked = np.zeros(count, dtype=bool)
    step = np.hypot(p[1:, 0] - p[:-1, 0], p[1:, 1] - p[:-1, 1])
    linked[1:] = hit[1:] & hit[:-1] & (step <= config.surface_gap)
    chain = np.cumsum(~linked)
    index = np.arange(count)
    n = np.zeros(count)
    sx, sy, sxx, syy, sxy = (np.zeros(count) for _ in range(5))
    window2 = config.surface_window ** 2
    for m in range(-config.surface_rays, config.surface_rays + 1):
        k = np.clip(index + m, 0, count - 1)
        dx, dy = p[k, 0] - p[:, 0], p[k, 1] - p[:, 1]
        ok = ((index + m >= 0) & (index + m < count) & hit & hit[k] & (chain[k] == chain)
              & (dx * dx + dy * dy <= window2))
        w = ok.astype(np.float64)
        n += w
        sx += w * dx
        sy += w * dy
        sxx += w * dx * dx
        syy += w * dy * dy
        sxy += w * dx * dy
    with np.errstate(divide="ignore", invalid="ignore"):
        mx, my = sx / n, sy / n
        cxx, cyy, cxy = sxx / n - mx * mx, syy / n - my * my, sxy / n - mx * my
    theta = .5 * np.arctan2(2 * cxy, cxx - cyy)          # tangent direction of the fitted line
    normal_dot = np.abs(-np.sin(theta) * directions[:, 0] + np.cos(theta) * directions[:, 1])
    alpha = np.arccos(np.clip(normal_dot, 0., 1.))
    alpha[hit & (n < 3)] = np.radians(config.isolated_incidence_deg)
    alpha[~hit] = np.nan
    return alpha


def wall_energy(rng, alpha, ts, config, geometry):
    """Echo energy (before gain) of wall hits at range rng with incidence alpha (Lambert + specular lobe)."""
    kappa, width = config.specular_fraction, np.radians(config.specular_width_deg)
    response = (1 - kappa) * np.cos(alpha) + kappa * np.exp(-alpha ** 2 / (2 * width ** 2))
    spreading = rng ** -4 * 10 ** (-2 * config.absorption_db_per_m * rng / 10)
    return 10 ** (config.mu_object_db / 10) * ts * response * rng * geometry.ray_step * config.altitude * spreading


# ----------------------------------------------------------------------------- resolution (fixed-order shifted sums)

def _resolve(field, geometry, config, power):
    """Apply the pulse envelope along range and the beam pattern along bearing, sampled at the output cells.

    field [rays, fine] (complex amplitudes, or real powers when power=True). Returns [range_bins, beams].
    """
    ratio_b, ratio_r = config.rays_per_beam, len(geometry.fine_ranges) // config.range_bins
    w_r = geometry.range_weights ** 2 if power else geometry.range_weights
    w_b = geometry.beam_weights ** 2 if power else geometry.beam_weights
    pad = int(np.abs(geometry.range_offsets).max())
    padded = np.zeros((field.shape[0], field.shape[1] + 2 * pad), dtype=field.dtype)
    padded[:, pad:pad + field.shape[1]] = field
    along = np.zeros((field.shape[0], config.range_bins), dtype=field.dtype)
    for offset, weight in zip(geometry.range_offsets, w_r):
        start = pad + int(offset)
        along += weight * padded[:, start:start + ratio_r * config.range_bins:ratio_r]
    pad_b = int(np.abs(geometry.beam_offsets).max())
    padded = np.zeros((field.shape[0] + 2 * pad_b, config.range_bins), dtype=field.dtype)
    padded[pad_b:pad_b + field.shape[0]] = along
    out = np.zeros((config.beams, config.range_bins), dtype=field.dtype)
    for offset, weight in zip(geometry.beam_offsets, w_b):
        start = pad_b + int(offset)
        out += weight * padded[start:start + ratio_b * config.beams:ratio_b]
    return out.T


def _point_taps(j, k, geometry, config):
    """Output cells (bins, beams) and amplitude weights reached by one fine element (j, k)."""
    ratio_b, ratio_r = config.rays_per_beam, len(geometry.fine_ranges) // config.range_bins
    ok_b = (j - geometry.beam_offsets) % ratio_b == 0
    beams = (j - geometry.beam_offsets[ok_b]) // ratio_b
    w_b = geometry.beam_weights[ok_b]
    keep = (beams >= 0) & (beams < config.beams)
    ok_r = (k - geometry.range_offsets) % ratio_r == 0
    bins = (k - geometry.range_offsets[ok_r]) // ratio_r
    w_r = geometry.range_weights[ok_r]
    keep_r = (bins >= 0) & (bins < config.range_bins)
    return bins[keep_r], w_r[keep_r], beams[keep], w_b[keep]


# ----------------------------------------------------------------------------- packets

@dataclass(frozen=True)
class SonarPacket:
    """What the sonar outputs. images: T x range_bins x beams, float32 in [0, 1] (row 0 = nearest range bin).

    ranges and bearings are the bin and beam centres (m, rad; positive bearing = starboard). tile_fraction is
    config-only: which polar cells lie on the camera tile. There is no shadow or validity mask.
    """
    images: np.ndarray
    ranges: np.ndarray
    bearings: np.ndarray
    times: np.ndarray
    pose: SonarPose
    tile_fraction: np.ndarray

    def prefix(self, length):
        """A copied prefix for causal consumers; contains no future pings."""
        _integer(length, "length", 1)
        if length > len(self.images):
            raise ValueError("prefix exceeds packet length")
        return SonarPacket(self.images[:length].copy(), self.ranges.copy(), self.bearings.copy(),
                           self.times[:length].copy(), self.pose, self.tile_fraction.copy())


@dataclass(frozen=True)
class AcousticTruth:
    """EVALUATOR-ONLY. Never pass to a perception model. Arrays are per ping (leading axis T)."""
    first_hit_range: np.ndarray      # [T, rays] m, +inf where the ray hits nothing
    hit_pixel: np.ndarray            # [T, rays, 2] (row, col) of the first-hit pixel, -1 where none
    hit_point: np.ndarray            # [T, rays, 2] world (x, y) of the first hit, NaN where none
    incidence: np.ndarray            # [T, rays] rad, NaN where none
    imaged: np.ndarray               # [T, rays] the hit lies inside the range window (it returns an echo)
    clean_intensity: np.ndarray      # [T, range_bins, beams] noise-free, gain-compensated linear intensity
    object_intensity: np.ndarray     # [T, range_bins, beams] the same from wall hits only
    categories: np.ndarray           # [T, range_bins, beams] int8 index into CATEGORY_NAMES
    observed_object: np.ndarray      # [T, 64, 64] object pixels carrying an imaged first hit
    lit_fraction: np.ndarray         # [T, 64, 64] fraction of each pixel ensonified (in the window, before the hit)
    shadow_fraction: np.ndarray      # [T, 64, 64] fraction in the window but behind the first hit
    window_fraction: np.ndarray      # [64, 64] fraction inside the fan and the range window (static)
    false_returns: dict              # condition -> [T, candidates] bool: active and visible
    false_positions: np.ndarray      # [T, candidates, 2] range (m), bearing (rad)


def acoustic_streams(latent):
    """The three acoustic random streams of a scene: components 5, 6 and 7 of its (seed, index)."""
    seed, index = int(latent.noise_seed[0]), int(latent.noise_seed[1])
    return tuple(np.random.default_rng(np.random.SeedSequence([seed, index, k])) for k in (5, 6, 7))


def _sub_points(geometry, pose, per_pixel=4):
    """Static per pose: polar coordinates of per_pixel x per_pixel sub-points of every pixel, and their nearest ray."""
    offsets = (np.arange(RESOLUTION * per_pixel) + .5) / per_pixel * PIXEL_SIZE
    x, y = np.meshgrid(offsets, offsets)
    rng, bearing = world_to_polar(x, y, pose)
    first = geometry.ray_bearings[0]
    ray = np.floor((bearing - first) / geometry.ray_step + .5).astype(np.int64)
    in_fan = (ray >= 0) & (ray < len(geometry.ray_bearings))
    return rng, np.clip(ray, 0, len(geometry.ray_bearings) - 1), in_fan


def render_sonar(latent, pose=DEFAULT_POSE, config=SonarConfig(), conditions=ACOUSTIC_CONDITIONS, with_truth=True):
    """Sonar packets {condition: SonarPacket} of one latent episode, and its evaluator-only AcousticTruth.

    Reads latent.occupancy and latent.noise_seed[:2] only. All conditions share the scene's random draws.
    """
    occupancy = np.asarray(latent.occupancy, dtype=bool)
    if occupancy.ndim != 3 or occupancy.shape[1:] != (RESOLUTION, RESOLUTION):
        raise ValueError("occupancy must be [T, 64, 64]")
    steps = len(occupancy)
    geometry = fan_geometry(config, pose)
    rays, fine = len(geometry.ray_bearings), len(geometry.fine_ranges)
    ratio_r = fine // config.range_bins
    episode_rng, noise_rng, false_rng = acoustic_streams(latent)
    ts = 10 ** (episode_rng.uniform(-1., 1.) * config.target_strength_spread_db / 10)
    phases = episode_rng.standard_normal((2, rays, fine))
    phases = (phases[0] + 1j * phases[1]) / np.sqrt(2)
    noise = noise_rng.standard_normal((steps, 2, config.range_bins, config.beams))
    noise = (noise[:, 0] + 1j * noise[:, 1]) / np.sqrt(2)
    false_u = false_rng.random((steps, config.false_candidates, 3))
    false_z = false_rng.standard_normal((steps, config.false_candidates))
    false_phase = false_rng.standard_normal((steps, config.false_candidates, 2))
    false_phase = (false_phase[..., 0] + 1j * false_phase[..., 1]) / np.sqrt(2)
    aperture = np.radians(config.aperture_deg)
    false_bearing = -aperture / 2 + false_u[..., 0] * aperture
    false_range = np.sqrt(config.min_range ** 2 + false_u[..., 1] * (config.max_range ** 2 - config.min_range ** 2))
    false_ray = np.minimum(np.floor((false_bearing + aperture / 2) / geometry.ray_step).astype(np.int64), rays - 1)
    false_fine = np.minimum(np.floor((false_range - config.min_range) / config.fine_range_step).astype(np.int64),
                            fine - 1)
    false_energy = (10 ** ((config.false_strength_db + config.false_strength_spread_db * false_z) / 10)
                    * false_range ** -4 * 10 ** (-2 * config.absorption_db_per_m * false_range / 10))
    amplitude = {}
    for name, condition in conditions.items():
        att = 10 ** (-condition.extra_attenuation_db_per_m * geometry.bin_ranges / 10)     # amplitude, two-way power
        noise_power = (geometry.floor_last_bin / 10 ** (condition.snr_db / 10)) if condition.snr_db is not None else 0.
        amplitude[name] = (att, noise_power)
    images = {name: np.zeros((steps, config.range_bins, config.beams), dtype=np.float32) for name in conditions}
    truth = None
    if with_truth:
        sub_rng, sub_ray, sub_in_fan = _sub_points(geometry, pose)
        sub_window = sub_in_fan & (sub_rng >= config.min_range) & (sub_rng < config.max_range)
        truth = dict(first_hit_range=np.zeros((steps, rays)), hit_pixel=np.zeros((steps, rays, 2), dtype=np.int64),
                     hit_point=np.zeros((steps, rays, 2)), incidence=np.zeros((steps, rays)),
                     imaged=np.zeros((steps, rays), dtype=bool),
                     clean_intensity=np.zeros((steps, config.range_bins, config.beams)),
                     object_intensity=np.zeros((steps, config.range_bins, config.beams)),
                     categories=np.zeros((steps, config.range_bins, config.beams), dtype=np.int8),
                     observed_object=np.zeros((steps, RESOLUTION, RESOLUTION), dtype=bool),
                     lit_fraction=np.zeros((steps, RESOLUTION, RESOLUTION)),
                     shadow_fraction=np.zeros((steps, RESOLUTION, RESOLUTION)),
                     window_fraction=sub_window.reshape(RESOLUTION, 4, RESOLUTION, 4).mean((1, 3)),
                     false_returns={name: np.zeros((steps, config.false_candidates), dtype=bool) for name in conditions},
                     false_positions=np.stack([false_range, false_bearing], -1))
    for t in range(steps):
        rng, pixel = first_hits(occupancy[t], pose, geometry.directions)
        hit = np.isfinite(rng)
        points = np.where(hit[:, None], np.array([pose.x, pose.y]) + np.where(hit, rng, 0.)[:, None]
                          * geometry.directions, np.nan)
        alpha = surface_incidence(points, hit, geometry.directions, config)
        lit = geometry.fine_ranges[None, :] < rng[:, None]
        energy = np.where(lit, geometry.floor_energy[None, :], 0.)
        imaged = hit & (rng >= config.min_range) & (rng < config.max_range)
        j_hit = np.nonzero(imaged)[0]
        k_hit = np.minimum(np.floor((rng[imaged] - config.min_range) / config.fine_range_step).astype(np.int64),
                           fine - 1)
        walls = np.zeros((rays, fine))
        walls[j_hit, k_hit] = wall_energy(rng[imaged], alpha[imaged], ts, config, geometry)
        energy = energy + walls
        clean = _resolve(energy, geometry, config, power=True)
        coherent = None
        if any(c.speckle for c in conditions.values()):
            coherent = _resolve(np.sqrt(energy) * phases, geometry, config, power=False)
        visible_false = false_range[t] < rng[false_ray[t]]
        for name, condition in conditions.items():
            att, noise_power = amplitude[name]
            if condition.speckle:
                field = coherent.copy()
                active = visible_false & (false_u[t, :, 2] < condition.false_returns_per_ping
                                          / max(config.false_candidates, 1))
                for c in np.nonzero(active)[0]:
                    bins, w_r, beams, w_b = _point_taps(int(false_ray[t, c]), int(false_fine[t, c]), geometry, config)
                    contribution = np.sqrt(false_energy[t, c]) * false_phase[t, c] * np.outer(w_r, w_b)
                    np.add.at(field, (bins[:, None], beams[None, :]), contribution)
                field = field * att[:, None] + np.sqrt(noise_power) * noise[t]
                intensity = (field.real ** 2 + field.imag ** 2)
                if with_truth:
                    truth["false_returns"][name][t] = active
            else:
                intensity = clean * (att[:, None] ** 2)
            compensated = intensity * geometry.gain[:, None]
            level = 10 * np.log10(np.maximum(compensated, geometry.reference * 1e-30) / geometry.reference)
            images[name][t] = np.clip((level + config.dynamic_range_db - config.headroom_db) / config.dynamic_range_db,
                                      0., 1.).astype(np.float32)
        if with_truth:
            truth["first_hit_range"][t], truth["hit_pixel"][t], truth["hit_point"][t] = rng, pixel, points
            truth["incidence"][t], truth["imaged"][t] = alpha, imaged
            truth["clean_intensity"][t] = clean * geometry.gain[:, None]
            truth["object_intensity"][t] = _resolve(walls, geometry, config, power=True) * geometry.gain[:, None]
            lit_cells = lit.reshape(config.beams, config.rays_per_beam, config.range_bins, ratio_r).sum((1, 3)).T
            hits_cells = np.zeros((config.range_bins, config.beams), dtype=np.int64)
            np.add.at(hits_cells, (k_hit // ratio_r, j_hit // config.rays_per_beam), 1)
            full = config.rays_per_beam * ratio_r
            categories = np.full((config.range_bins, config.beams), 3, dtype=np.int8)
            categories[lit_cells == full] = 0
            categories[lit_cells == 0] = 2
            categories[hits_cells > 0] = 1
            truth["categories"][t] = categories
            observed = np.zeros((RESOLUTION, RESOLUTION), dtype=bool)
            observed[pixel[imaged, 0], pixel[imaged, 1]] = True
            truth["observed_object"][t] = observed
            sub_lit = sub_window & (sub_rng < rng[sub_ray])
            sub_shadow = sub_window & ~sub_lit
            truth["lit_fraction"][t] = sub_lit.reshape(RESOLUTION, 4, RESOLUTION, 4).mean((1, 3))
            truth["shadow_fraction"][t] = sub_shadow.reshape(RESOLUTION, 4, RESOLUTION, 4).mean((1, 3))
    packets = {name: SonarPacket(images[name], np.array(geometry.bin_ranges), np.array(geometry.beam_bearings),
                                 np.arange(steps), pose, np.array(geometry.tile_fraction)) for name in conditions}
    return packets, (AcousticTruth(**truth) if with_truth else None)


# ----------------------------------------------------------------------------- scan conversion and description

def scan_convert(image, pose, config=SonarConfig(), x=None, y=None):
    """Bilinear resampling of a polar image [range_bins, beams] at world points (default: the 64 x 64 pixel centres).

    Returns (values, inside): NaN and False outside the fan or the range window.
    """
    geometry = fan_geometry(config, pose)
    if x is None:
        x, y = pixel_centres()
    rng, bearing = world_to_polar(x, y, pose)
    bin_width = (config.max_range - config.min_range) / config.range_bins
    beam_width = np.radians(config.aperture_deg) / config.beams
    fi = (rng - config.min_range) / bin_width - .5
    fb = (bearing - geometry.beam_bearings[0]) / beam_width
    inside = (rng >= config.min_range) & (rng < config.max_range) & (np.abs(bearing) <= np.radians(config.aperture_deg) / 2)
    fi_c = np.clip(fi, 0, config.range_bins - 1)
    fb_c = np.clip(fb, 0, config.beams - 1)
    i0 = np.minimum(np.floor(fi_c).astype(np.int64), config.range_bins - 2)
    b0 = np.minimum(np.floor(fb_c).astype(np.int64), config.beams - 2)
    di, db = fi_c - i0, fb_c - b0
    image = np.asarray(image, dtype=np.float64)
    values = ((1 - di) * (1 - db) * image[i0, b0] + di * (1 - db) * image[i0 + 1, b0]
              + (1 - di) * db * image[i0, b0 + 1] + di * db * image[i0 + 1, b0 + 1])
    return np.where(inside, values, np.nan), inside


def environment_description(config=SonarConfig(), conditions=ACOUSTIC_CONDITIONS):
    """Machine-readable summary of the acoustic environment for frozen protocols."""
    return {
        "version": ENVIRONMENT_VERSION,
        "module": "src/underwater_sonar.py",
        "approximation_level": "physically motivated 2D approximation; NOT a calibrated acoustic simulator (no "
                               "measured beam pattern, source level, receiver sensitivity, target strength, seafloor "
                               "backscatter or gain law; levels are relative)",
        "world": {"pixel_size_m": PIXEL_SIZE, "camera_height_m": CAMERA_HEIGHT, "tile_m": TILE,
                  "objects": "upright prisms on the seafloor: footprint = occupancy, height = 8 - depth >= 2 m",
                  "sonar": "nominal altitude config.altitude, top beam edge horizontal: every object blocks the beam "
                           "completely and its shadow reaches the end of the range window",
                  "optical_strip": "camera-side occluder at 7 m, never ensonified"},
        "reads_from_latent": ["occupancy", "noise_seed[:2] (scene identity for the acoustic random streams)"],
        "image_formation": [
            "exact first hits of fixed fine rays with occupied pixel squares (slab method)",
            "incidence from a least-squares line through neighbouring visible hit points",
            "echo energy: Lambert cos^2 x footprint + specular lobe (walls), Lambert's law sin^2(grazing) (seafloor, "
            "before the first hit only), point clutter; all x r^-4 10^(-2 alpha0 r / 10)",
            "coherent speckle: CN(0,1) phases fixed per episode on the fine polar grid; clutter has its own phases",
            "shaded line-array beam pattern along bearing and Gaussian pulse along range, at the output cells",
            "per condition: extra attenuation, complex Gaussian receiver noise, |.|^2; clean = noise-free expectation",
            "gain 30 log10 r + 2 alpha0 r, dB re a fixed reference, fixed dynamic range, float32 in [0, 1]",
        ],
        "not_modelled": ["vertical beam pattern and elevation (2D approximation)", "layover", "near-range dimming",
                         "slant-range correction", "multipath", "crosstalk", "Doppler", "refraction",
                         "finite shadows from object height", "motion during a ping",
                         "off-axis beam broadening (a steered line array widens as 1/cos(bearing); here the beam width "
                         "is the same at every bearing)"],
        "condition_semantics": {"snr_db": "mean seafloor echo at the last range bin over the receiver noise, before "
                                          "gain and before extra attenuation",
                                "false_returns_per_ping": "expected active false-return candidates per ping, before "
                                                          "the shadow cut"},
        "descriptive_parameters": ["frequency_hz", "sound_speed (not used in computation; the beam pattern is set by "
                                   "beamwidth_deg and the absorption is given directly)"],
        "calibration_would_require": ["measured transmit/receive beam patterns", "source level and receiver "
                                      "sensitivity", "pulse length and bandwidth", "absolute gain, TVG, saturation, ADC "
                                      "range and self-noise", "measured target strength", "measured seafloor "
                                      "backscatter versus angle at the operating frequency", "sound-speed profile and "
                                      "absorption", "quantitative validation against recorded images"],
        "random_streams": {"5": "per-episode speckle phases and target-strength factor",
                           "6": "per-ping receiver noise", "7": "per-ping false-return candidates"},
        "config": asdict(config),
        "conditions": {name: asdict(c) for name, c in conditions.items()},
        "literature": "research/stage_8_1/LITERATURE.md",
    }
