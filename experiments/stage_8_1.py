"""Stage 8.1: build and validate the acoustic environment (a 2D forward-looking sonar) on fresh seeds.

Usage, from the repository root:
  .venv/bin/python experiments/stage_8_1.py --write-protocol
  .venv/bin/python experiments/stage_8_1.py --snapshot-protected
  .venv/bin/python experiments/stage_8_1.py --output results/stage_8_1/<run>
  .venv/bin/python experiments/stage_8_1.py --smoke --output results/stage_8_1/<smoke run>
  .venv/bin/python experiments/stage_8_1.py --verify results/stage_8_1/<run>
  .venv/bin/python experiments/stage_8_1.py --finish results/stage_8_1/<run>   (only if the write-up crashed after
      the raw checks were saved; it re-reads them and never regenerates)

No model is trained or evaluated. Every scene holds the seven Stage 7.6 families, two shapes each and 12 frames,
rendered by the corrected Stage 7.1-v2 camera (clean/low/high turbidity) and by the sonar (src/underwater_sonar.py)
from three poses in three acoustic conditions (clean/standard/degraded). The run applies the frozen acceptance
criteria E, G, S, R, A, D and C to every ping and records descriptive statistics (not hypotheses). Packets are not
stored. Their SHA-256 digests are, and --verify regenerates everything and compares bit for bit.
"""
import argparse
from dataclasses import asdict, replace
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import clean_json, log, sha, write_json
from src.underwater_benchmark import array_sha256, frozen_polygon_family
from src.underwater_discovery import auroc
from src.underwater_environment import CONDITIONS
from src.underwater_environment_v2 import environment_description as optical_description, render_sensor_v2
from src.underwater_multimodal import FAMILIES, SMOKE_SEEDS_8_1, SONAR_POSES, VALIDATION_SEED_8_1, multimodal_scene
from src.underwater_sonar import (
    ACOUSTIC_CONDITIONS, PIXEL_SIZE, RESOLUTION, SonarConfig, environment_description, fan_geometry, first_hits,
    polar_to_world, render_sonar, scan_convert, wall_energy, world_to_polar,
)

PROTOCOL_FILE = ROOT / "research" / "stage_8_1" / "protocol.json"
MANIFEST = ROOT / "research" / "stage_8" / "protected_sha256_before_stage_8_1.json"
RESULTS_DIR = ROOT / "results" / "stage_8_1"
TEST_SCENES = 48            # fixed before the timing smoke (rule: 24 if the smoke projects more than 2 h)
SMOKE_SCENES = 2
FULL_CHECK_EVERY = 4        # scenes 0, 4, 8, ...: full-packet invariance and determinism replay
OPTICAL = tuple(CONDITIONS)
ACOUSTIC = tuple(ACOUSTIC_CONDITIONS)
POSES = tuple(SONAR_POSES)
STEPS = 12
LEVELS = 4096               # display values are quantized to this many levels for the histogram AUROC (criterion D)
NEAR_FAR_RANGE = 6.         # m: near / far split of criterion D
EXAMPLE_SCENE = 0
EXAMPLE_FRAMES = (0, 6, 11)
SOURCES = ("src/underwater_environment.py", "src/underwater_environment_v2.py", "src/underwater_benchmark.py",
           "src/underwater_discovery.py", "src/underwater_retest_v2.py", "src/underwater_sonar.py",
           "src/underwater_multimodal.py", "experiments/stage_7_2.py", "experiments/stage_8_1.py",
           "tests/test_stage_8_1.py")
ANALYSIS_CODE = ("src/underwater_sonar.py", "src/underwater_multimodal.py", "experiments/stage_8_1.py")
OWN_FILES = ("research/stage_8/", "research/stage_8_1/", "results/stage_8_1/", "experiments/stage_8_1",
             "tests/test_stage_8_1.py", "src/underwater_sonar.py", "src/underwater_multimodal.py")

ACCEPTANCE = {
    "E_exact_invariances": "optical packets equal a fresh render_sensor_v2 after sonar rendering and the latent arrays "
                           "are unchanged (every sequence); first-hit profiles are bit-identical for the object hollowed "
                           "to its hit pixels and with its shadow filled (every ping); full sonar packets are "
                           "bit-identical for the hollowed, shadow-filled and disallowed-field variants, and a repeat "
                           "render is bit-identical (every sequence of scenes 0, 4, 8, ...)",
    "G_geometry": "first hits of the slab method match an independently written grid traversal on every ray of every "
                  "ping: same hit/no-hit status, ranges within 1e-9 m",
    "S_shadows": "on every ping: every clean polar cell whose whole support lies behind the first hits is exactly 0; "
                 "every clean cell whose whole support is ensonified seafloor is > 0; where all of the object's pixel "
                 "corners lie within the fan's bearings (at any range, blind zone and beyond the window included), the "
                 "extreme bearings of rays that hit it are within one ray spacing of the extreme corner bearings",
    "R_range": "on beams whose main lobe (every fine ray within +-beamwidth/2 of the beam centre) sees one well-defined "
               "surface (all those rays hit the object inside the range window, their hit ranges span at most one "
               "range bin, mean incidence < 60 deg), the clean intensity peaks within +-1 range bin of their mean hit "
               "range: >= 99% of such beams. (Beams whose main lobe holds surfaces at several ranges, e.g. steps or "
               "the pockets of concave shapes, have no single true range and are not scored.)",
    "A_alignment": "on in-fan pings, for every family in >= 99% of pings: (A1, image centring: are the image's range "
                   "and bearing axes consistent with the ray geometry?) the intensity-weighted centroid of the clean "
                   "object-only polar image, read on the image's own range and bearing axes, lies within 0.01 m of the "
                   "energy-weighted centroid of the true hits; a one-bin, one-beam, one-ray or one-fine-step offset "
                   "would exceed it; (A2, optical/acoustic alignment, end to end in the world frame) the brightest "
                   "pixel of the scan-converted object image lies within 1 px (Chebyshev) of an observed object pixel "
                   "of the camera grid",
    "D_degradation": "AUROC of the public display values (quantized to 4,096 levels). By condition: object-surface "
                     "versus seafloor cells, clean >= standard > degraded for every family and pose. By range: pure "
                     "seafloor versus pure shadow cells (whole point-spread support ensonified seafloor, or wholly "
                     "behind the first hits: the contrast that makes a shadow visible, free of blurred object energy), "
                     "near (< 6 m) > far for standard and for degraded, for every pose (families pooled). "
                     "Object-versus-seafloor contrast is not used "
                     "for the range test because the seafloor return falls with range faster than the gain compensates "
                     "(Lambert sin^2 grazing), which raises that contrast with range",
    "C_coverage": "on pings where the whole object footprint lies inside the fan and the range window: an imaged hit "
                  "and a shadow cell are present in >= 99% of pings",
    "failure": "any failed criterion rejects the simulator; it is fixed in a new version and rerun on a new seed, and "
               "the failure stays on record",
}
DESCRIPTIVE = ("share of each object's outline pixels carrying an imaged first hit, by family and pose",
               "share of optically hidden (strip) object pixels the sonar observes, and share observed by neither",
               "display level of object-surface and shadow cells against range, by acoustic condition",
               "false-return candidates active and visible per ping, by condition")


# ----------------------------------------------------------------------------- protocol and protected files

def protocol_settings(smoke=False):
    config = SonarConfig()
    polygons = frozen_polygon_family()
    settings = {
        "stage": "8.1", "smoke": smoke,
        "purpose": "build and validate a 2D forward-looking sonar observing the same latent scenes as the corrected "
                   "Stage 7.1-v2 camera; environment only, no model is trained or evaluated",
        "acoustic_environment": environment_description(config),
        "optical_environment": optical_description(),
        "seeds": {"validation": SMOKE_SEEDS_8_1["smoke"] if smoke else VALIDATION_SEED_8_1},
        "registered_smoke_seeds": SMOKE_SEEDS_8_1,
        "scenes": SMOKE_SCENES if smoke else TEST_SCENES,
        "scene_count_rule": "48 scenes, fixed before the timing smoke; 24 if the smoke projected more than 2 h",
        "families": list(FAMILIES), "shapes_per_family": 2, "frames": STEPS,
        "frozen_polygons_sha256": array_sha256(*[polygons[name] for name in sorted(polygons)]),
        "scene_source": "src/underwater_retest_v2.py shifted_scene_both_renderers (v2 packets), as in Stages 7.7A-E",
        "poses": {name: asdict(pose) for name, pose in SONAR_POSES.items()},
        "optical_conditions": list(OPTICAL),
        "acoustic_conditions": {name: asdict(c) for name, c in ACOUSTIC_CONDITIONS.items()},
        "acceptance": ACCEPTANCE, "descriptive": list(DESCRIPTIVE),
        "full_check_every": FULL_CHECK_EVERY, "auroc_levels": LEVELS, "near_far_range_m": NEAR_FAR_RANGE,
        "examples": {"scene": EXAMPLE_SCENE, "frames": list(EXAMPLE_FRAMES)},
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
    }
    return json.loads(json.dumps(settings))      # the JSON form (tuples become lists), so it equals the frozen file


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    PROTOCOL_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(PROTOCOL_FILE, protocol_settings())
    print(f"wrote {PROTOCOL_FILE}")


def protected_files():
    """Every earlier file (all of Stage 7, its documents included), hashed right before the single run."""
    files = {}
    for folder in ("checkpoints", "data", "experiments", "research", "results", "src", "tests"):
        for path in sorted((ROOT / folder).rglob("*")):
            name = str(path.relative_to(ROOT))
            if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store" and not name.startswith(OWN_FILES):
                files[name] = sha(path)
    for name in ("readme.md", ".gitignore"):
        files[name] = sha(ROOT / name)
    return files


def snapshot_protected():
    if MANIFEST.exists():
        raise FileExistsError(f"{MANIFEST} is frozen; it is never overwritten")
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    write_json(MANIFEST, protected_files())
    print(f"wrote {MANIFEST.name} ({len(json.loads(MANIFEST.read_text()))} files)")


def check_protected():
    manifest = json.loads(MANIFEST.read_text())
    changed = [name for name, digest in manifest.items() if not (ROOT / name).is_file() or sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"Protected files changed: {changed}")
    return {"verified_files": len(manifest), "changed_files": changed}


# ----------------------------------------------------------------------------- independent geometry (criteria G, E)

_TRAVERSALS = {}


def traversal_table(pose, config=SonarConfig()):
    """INDEPENDENT of the slab method: for every fine ray, the tile pixels it crosses in order (flat index, -1 for
    padding or off-tile segments) and the distance at which it enters each. Static per pose.

    Crossings with every grid line are sorted along the ray, and each segment's midpoint names the pixel it crosses.
    Zero-length segments (corner touches) are dropped.
    """
    key = (pose, config)
    if key not in _TRAVERSALS:
        directions = fan_geometry(config, pose).directions
        lines = np.arange(RESOLUTION + 1) * PIXEL_SIZE
        with np.errstate(divide="ignore", invalid="ignore"):
            tx = (lines[None, :] - pose.x) / directions[:, :1]
            ty = (lines[None, :] - pose.y) / directions[:, 1:]
        crossings = np.concatenate([np.zeros((len(directions), 1)), tx, ty], 1)
        crossings = np.sort(np.where(np.isfinite(crossings) & (crossings >= 0), crossings, np.inf), 1)
        t0, t1 = crossings[:, :-1], crossings[:, 1:]
        with np.errstate(invalid="ignore"):
            ok = np.isfinite(t1) & (t1 - t0 > 1e-12)
        middle = np.where(ok, (t0 + t1) / 2, 0.)
        col = np.floor((pose.x + middle * directions[:, :1]) / PIXEL_SIZE).astype(np.int64)
        row = np.floor((pose.y + middle * directions[:, 1:]) / PIXEL_SIZE).astype(np.int64)
        ok &= (row >= 0) & (row < RESOLUTION) & (col >= 0) & (col < RESOLUTION)
        _TRAVERSALS[key] = (np.where(ok, row * RESOLUTION + col, -1), np.where(ok, t0, np.inf))
    return _TRAVERSALS[key]


def traversal_hits(occupancy, pose, config=SonarConfig()):
    """First-hit range per ray from the traversal table, the index of the hit along each ray (-1 if none)."""
    pixel, entry = traversal_table(pose, config)
    occupied = (pixel >= 0) & occupancy.ravel()[np.maximum(pixel, 0)]
    found = occupied.any(1)
    index = np.where(found, occupied.argmax(1), -1)
    rng = np.where(found, entry[np.arange(len(pixel)), np.maximum(index, 0)], np.inf)
    return rng, index


def shadow_fill(occupancy, pose, config=SonarConfig()):
    """The occupancy plus every pixel that rays cross only after their first hit (never before one, never on a ray
    without a hit): an object placed there is hidden from every ray."""
    pixel, _ = traversal_table(pose, config)
    _, index = traversal_hits(occupancy, pose, config)
    position = np.arange(pixel.shape[1])[None, :]
    hits = index[:, None] >= 0
    before = (pixel >= 0) & (~hits | (position < index[:, None]))
    after = (pixel >= 0) & hits & (position > index[:, None])
    seen = np.zeros(RESOLUTION * RESOLUTION, dtype=bool)
    seen[pixel[before]] = True
    behind = np.zeros(RESOLUTION * RESOLUTION, dtype=bool)
    behind[pixel[after]] = True
    return occupancy | (behind & ~seen).reshape(RESOLUTION, RESOLUTION)


def hollow(occupancy, pose, config=SonarConfig(), pixel=None):
    """Only the pixels that carry a first hit (pixel: the first-hit pixels if already known)."""
    if pixel is None:
        _, pixel = first_hits(occupancy, pose, fan_geometry(config, pose).directions)
    out = np.zeros_like(occupancy)
    hit = pixel[:, 0] >= 0
    out[pixel[hit, 0], pixel[hit, 1]] = True
    return out


def perturbed_fields(latent):
    """The same latent with every field the sonar must not read changed (depth, colour, strip, states, labels)."""
    return replace(latent, clean_rgb=1. - latent.clean_rgb, depth=latent.depth + 1., masks=~latent.masks,
                   states=tuple(replace(state, row=0, col=0, depth=3.) for state in latent.states),
                   split="perturbed", episode_index=latent.episode_index + 1)


def packet_digest(packets):
    digest = hashlib.sha256()
    for name in sorted(packets):
        digest.update(name.encode())
        digest.update(np.ascontiguousarray(packets[name].images).tobytes())
    return digest.hexdigest()


def latent_digest(latent):
    return array_sha256(latent.occupancy, latent.masks, latent.clean_rgb, latent.depth)


# ----------------------------------------------------------------------------- per-ping checks and statistics

def outline(mask):
    """Object pixels with a 4-neighbour outside the object or the tile."""
    padded = np.pad(mask, 1)
    inner = padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:]
    return mask & ~inner


def corner_bearings(mask, pose):
    rows, cols = np.nonzero(mask)
    corners_x = np.concatenate([cols, cols + 1, cols, cols + 1]) * PIXEL_SIZE
    corners_y = np.concatenate([rows, rows, rows + 1, rows + 1]) * PIXEL_SIZE
    rng, bearing = world_to_polar(corners_x, corners_y, pose)
    return rng, bearing


def pure_cells(rng, geometry, config):
    """Polar cells whose whole point-spread support lies behind the first hits (pure shadow: no signal at all) and
    cells whose whole support is ensonified seafloor (pure seafloor: no object energy). Each is [range_bins, beams]."""
    hit = np.isfinite(rng)
    ratio_r = len(geometry.fine_ranges) // config.range_bins
    k_hit = np.where(hit, np.floor((rng - config.min_range) / config.fine_range_step), np.inf)
    support = config.rays_per_beam * np.arange(config.beams)[:, None] + geometry.beam_offsets[None, :]
    inside = (support >= 0) & (support < len(rng))
    sup = np.clip(support, 0, len(rng) - 1)
    k_max = np.where(inside, k_hit[sup], -np.inf).max(1)     # latest hit sample among a beam's support rays
    k_min = np.where(inside, k_hit[sup], np.inf).min(1)      # earliest hit sample (inf where a ray has no hit)
    lo = ratio_r * np.arange(config.range_bins) + geometry.range_offsets.min()
    hi = ratio_r * np.arange(config.range_bins) + geometry.range_offsets.max()
    all_hit = np.where(inside, hit[sup], True).all(1)
    behind = all_hit[None, :] & (k_max[None, :] < lo[:, None])
    # pure seafloor needs the whole support inside the fan and the range window, ensonified before every hit
    lit = (inside.all(1)[None, :] & (k_min[None, :] > hi[:, None]) & (hi[:, None] < len(geometry.fine_ranges))
           & (lo[:, None] >= 0))
    return behind, lit


def frame_checks(t, latent, truth, packets, pose, config, geometry):
    """Criteria S, R, A, C and G for one ping. Returns a dict of scalars."""
    occupancy = latent.occupancy[t]
    rng, pixel = truth.first_hit_range[t], truth.hit_pixel[t]
    hit = np.isfinite(rng)
    clean = truth.clean_intensity[t]
    aperture = np.radians(config.aperture_deg)
    out = {}
    # G: independent traversal.
    rng_t, _ = traversal_hits(occupancy, pose, config)
    same = np.isfinite(rng_t) == hit
    out["g_status"] = bool(same.all())
    out["g_diff"] = float(np.max(np.abs(rng[hit & same] - rng_t[hit & same]), initial=0.))
    # Footprint inside the fan and the window (corner test).
    c_rng, c_bearing = corner_bearings(occupancy, pose)
    in_fan = bool(len(c_rng) and (np.abs(c_bearing) < aperture / 2).all() and (c_rng >= config.min_range).all()
                  and (c_rng < config.max_range).all())
    out["in_fan"] = in_fan
    # S: exact zeros behind, positivity in front, shadow edges.
    behind, lit = pure_cells(rng, geometry, config)
    out["s_behind_cells"] = int(behind.sum())
    out["s_zero_ok"] = bool((clean[behind] == 0).all())
    out["s_positive_ok"] = bool((clean[lit] > 0).all())
    angular_in_fan = bool(len(c_bearing) and (np.abs(c_bearing) < aperture / 2).all())
    out["s_edges_checked"] = angular_in_fan and bool(hit.any())
    if out["s_edges_checked"]:
        ray_bearing = geometry.ray_bearings[hit]
        out["s_edges_ok"] = bool(abs(ray_bearing.min() - c_bearing.min()) <= geometry.ray_step
                                 and abs(ray_bearing.max() - c_bearing.max()) <= geometry.ray_step)
    else:
        out["s_edges_ok"] = True
    # R: range of the clean peak on beams whose main lobe sees one well-defined surface.
    imaged = truth.imaged[t]
    bin_width = (config.max_range - config.min_range) / config.range_bins
    half, c = np.radians(config.beamwidth_deg) / 2, (config.rays_per_beam - 1) / 2
    reach = int(np.ceil(half / geometry.ray_step + c)) + 1
    m = np.arange(-reach, reach + 1)
    m = m[np.abs((c - m) * geometry.ray_step) <= half]
    lobe = config.rays_per_beam * np.arange(config.beams)[:, None] + m[None, :]
    valid = ((lobe >= 0) & (lobe < len(rng))).all(1)
    lobe = np.clip(lobe, 0, len(rng) - 1)
    lobe_imaged = imaged[lobe].all(1) & valid
    lobe_range = np.where(lobe_imaged[:, None], rng[lobe], 0.)
    with np.errstate(invalid="ignore"):
        steep = np.degrees(np.where(lobe_imaged[:, None], truth.incidence[t][lobe], np.nan)).mean(1) < 60
    flat = lobe_imaged & (lobe_range.max(1) - lobe_range.min(1) <= bin_width) & steep
    beams = np.nonzero(flat)[0]
    true_range = lobe_range[beams].mean(1)
    peak = geometry.bin_ranges[clean[:, beams].argmax(0)]
    out["r_beams"] = int(len(beams))
    out["r_ok"] = int((np.abs(peak - true_range) <= bin_width + 1e-12).sum())
    # A: centroids and brightest scan-converted pixel (in-fan pings with an imaged hit).
    obj = truth.object_intensity[t]
    out["a_centroid_error"] = np.nan
    out["a_bright_ok"] = True
    if in_fan and imaged.any() and obj.sum() > 0:
        weight = obj / obj.sum()
        r_img = float((weight.sum(1) * geometry.bin_ranges).sum())
        b_img = float((weight.sum(0) * geometry.beam_bearings).sum())
        energy = wall_energy(rng[imaged], truth.incidence[t][imaged], 1., config, geometry) * (
            rng[imaged] ** 3 * 10 ** (2 * config.absorption_db_per_m * rng[imaged] / 10))
        energy = energy / energy.sum()
        r_true = float((energy * rng[imaged]).sum())
        b_true = float((energy * geometry.ray_bearings[imaged]).sum())
        xi, yi = polar_to_world(r_img, b_img, pose)
        xt, yt = polar_to_world(r_true, b_true, pose)
        out["a_centroid_error"] = float(np.hypot(xi - xt, yi - yt))
        values, inside_px = scan_convert(obj, pose, config)
        values = np.where(inside_px, values, -np.inf)
        row, col = np.unravel_index(np.argmax(values), values.shape)
        observed = truth.observed_object[t]
        window = observed[max(row - 1, 0):row + 2, max(col - 1, 0):col + 2]
        out["a_bright_ok"] = bool(window.any())
    # C: return and shadow present on in-fan pings.
    out["c_ok"] = bool(imaged.any() and (truth.categories[t] == 2).any()) if in_fan else True
    return out


def sequence_statistics(latent, truth, packets, geometry, config, hist, level_sums):
    """Descriptive statistics and histogram counts of one sequence (accumulated in place)."""
    stats = {"outline": [], "outline_observed": [], "strip_object": [], "strip_observed": [], "neither": [],
             "object": []}
    for t in range(STEPS):
        occupancy, observed = latent.occupancy[t], truth.observed_object[t]
        edge = outline(occupancy)
        hidden = occupancy & ~latent.masks[t]
        stats["outline"].append(int(edge.sum()))
        stats["outline_observed"].append(int((edge & observed).sum()))
        stats["strip_object"].append(int(hidden.sum()))
        stats["strip_observed"].append(int((hidden & observed).sum()))
        stats["neither"].append(int((hidden & ~observed).sum()))
        stats["object"].append(int(occupancy.sum()))
        categories = truth.categories[t]
        near = (geometry.bin_ranges < NEAR_FAR_RANGE)[:, None] & np.ones((1, config.beams), dtype=bool)
        behind, lit = pure_cells(truth.first_hit_range[t], geometry, config)
        classes = (categories == 0, categories == 1, categories == 2, lit, behind)
        for a, name in enumerate(ACOUSTIC):
            image = packets[name].images[t]
            quantized = np.minimum((image * LEVELS).astype(np.int64), LEVELS - 1)
            # classes: seafloor, object surface, shadow (categories); pure seafloor, pure shadow (whole support)
            for cls, member in enumerate(classes):
                for zone, mask in ((0, near), (1, ~near)):
                    cells = member & mask
                    hist[a, zone, cls] += np.bincount(quantized[cells], minlength=LEVELS)
            for kind, cells in enumerate((categories == 1, lit, behind)):   # object surface, pure seafloor, pure shadow
                level_sums[a, kind, 0] += np.where(cells, image, 0.).sum(1)
                level_sums[a, kind, 1] += cells.sum(1)
    return {key: np.array(value) for key, value in stats.items()}


# ----------------------------------------------------------------------------- the run

def evaluate(settings, log_path=None, scenes=None):
    """Every scene: render, check, accumulate. Returns (raw arrays, examples). Nothing is written here."""
    config = SonarConfig()
    seed, scenes = settings["seeds"]["validation"], settings["scenes"] if scenes is None else scenes
    polygons = frozen_polygon_family()
    geometries = {name: fan_geometry(config, pose) for name, pose in SONAR_POSES.items()}
    shape = (scenes, len(FAMILIES), 2, len(POSES), STEPS)
    per_ping = {key: np.zeros(shape, dtype=dtype) for key, dtype in (
        ("g_status", bool), ("g_diff", float), ("in_fan", bool), ("s_behind_cells", np.int64), ("s_zero_ok", bool),
        ("s_positive_ok", bool), ("s_edges_checked", bool), ("s_edges_ok", bool), ("r_beams", np.int64), ("r_ok", np.int64),
        ("a_centroid_error", float), ("a_bright_ok", bool), ("c_ok", bool), ("e_profile_ok", bool))}
    full_checked = np.full(shape[:4], -1, dtype=np.int8)
    replay_ok = np.full(shape[:4], -1, dtype=np.int8)
    optical_ok = np.zeros(shape[:3], dtype=bool)
    descriptive = {key: np.zeros(shape, dtype=np.int64) for key in
                   ("outline", "outline_observed", "strip_object", "strip_observed", "neither", "object")}
    false_active = np.zeros(shape[:4] + (len(ACOUSTIC), STEPS), dtype=np.int64)
    false_visible = np.zeros_like(false_active)
    hist = np.zeros((len(FAMILIES), len(POSES), len(ACOUSTIC), 2, 5, LEVELS), dtype=np.int64)
    level_sums = np.zeros((len(POSES), len(ACOUSTIC), 3, 2, config.range_bins))
    sonar_digest = np.empty(shape[:4] + (len(ACOUSTIC),), dtype=object)
    optical_digest = np.empty(shape[:3] + (len(OPTICAL),), dtype=object)
    examples = {}
    started = time.time()
    for s in range(scenes):
        scene = multimodal_scene(seed, s, polygons)
        for f, family in enumerate(FAMILIES):
            for k, (name, latent, optical) in enumerate(scene[family]):
                before = latent_digest(latent)
                for o, cond in enumerate(OPTICAL):
                    optical_digest[s, f, k, o] = hashlib.sha256(optical[cond].frames.tobytes()).hexdigest()
                for p, pose_name in enumerate(POSES):
                    pose, geometry = SONAR_POSES[pose_name], geometries[pose_name]
                    packets, truth = render_sonar(latent, pose, config)
                    for a, cond in enumerate(ACOUSTIC):
                        sonar_digest[s, f, k, p, a] = packet_digest({cond: packets[cond]})
                        false_active[s, f, k, p, a] = (truth.false_returns[cond].sum(1) if cond in truth.false_returns
                                                       else 0)
                    # Visible false returns are the active ones (activation requires visibility); count candidates
                    # in front of the first hit separately.
                    for a, cond in enumerate(ACOUSTIC):
                        ray = np.floor((truth.false_positions[..., 1] + np.radians(config.aperture_deg) / 2)
                                       / geometry.ray_step).astype(np.int64).clip(0, len(geometry.ray_bearings) - 1)
                        front = truth.false_positions[..., 0] < np.take_along_axis(truth.first_hit_range, ray, 1)
                        false_visible[s, f, k, p, a] = front.sum(1)
                    for t in range(STEPS):
                        checks = frame_checks(t, latent, truth, packets, pose, config, geometry)
                        for key, value in checks.items():
                            per_ping[key][s, f, k, p, t] = value
                        occupancy = latent.occupancy[t]
                        base = truth.first_hit_range[t]
                        directions = geometry.directions
                        hollowed = first_hits(hollow(occupancy, pose, config, truth.hit_pixel[t]), pose, directions)[0]
                        filled = first_hits(shadow_fill(occupancy, pose, config), pose, directions)[0]
                        per_ping["e_profile_ok"][s, f, k, p, t] = (np.array_equal(hollowed, base)
                                                                   and np.array_equal(filled, base))
                    if s % FULL_CHECK_EVERY == 0:
                        digest = packet_digest(packets)
                        variants = [replace(latent, occupancy=np.stack([hollow(latent.occupancy[t], pose, config)
                                                                        for t in range(STEPS)])),
                                    replace(latent, occupancy=np.stack([shadow_fill(latent.occupancy[t], pose, config)
                                                                        for t in range(STEPS)])),
                                    perturbed_fields(latent)]
                        full_checked[s, f, k, p] = all(packet_digest(render_sonar(v, pose, config, with_truth=False)[0])
                                                       == digest for v in variants)
                        replay_ok[s, f, k, p] = packet_digest(render_sonar(latent, pose, config, with_truth=False)[0]) == digest
                    level_view = level_sums[p]
                    stats = sequence_statistics(latent, truth, packets, geometry, config, hist[f, p], level_view)
                    for key, value in stats.items():
                        descriptive[key][s, f, k, p] = value
                    if s == EXAMPLE_SCENE and k == 0:
                        examples[(family, pose_name)] = (latent, optical, packets, truth)
                optical_ok[s, f, k] = (latent_digest(latent) == before and all(
                    np.array_equal(render_sensor_v2(latent, CONDITIONS[cond]).frames, optical[cond].frames)
                    for cond in OPTICAL))
        if log_path is not None:
            log(f"scene {s + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    raw = {**{f"ping_{key}": value for key, value in per_ping.items()},
           **{f"desc_{key}": value for key, value in descriptive.items()},
           "full_checked": full_checked, "replay_ok": replay_ok, "optical_ok": optical_ok,
           "false_active": false_active, "false_visible": false_visible, "hist": hist, "level_sums": level_sums,
           "sonar_digest": sonar_digest.astype(str), "optical_digest": optical_digest.astype(str),
           "families": np.array(FAMILIES), "poses": np.array(POSES), "acoustic": np.array(ACOUSTIC),
           "optical": np.array(OPTICAL)}
    return raw, examples


def histogram_auroc(negative, positive):
    """AUROC of quantized values from count histograms (ties count half)."""
    n_neg, n_pos = negative.sum(), positive.sum()
    if n_neg == 0 or n_pos == 0:
        return float("nan")
    below = np.cumsum(negative) - negative
    return float(((below + .5 * negative) * positive).sum() / (n_neg * n_pos))


def summarize(raw, settings):
    ping = {key[5:]: raw[key] for key in raw if key.startswith("ping_")}
    in_fan = ping["in_fan"]
    families, poses = list(raw["families"]), list(raw["poses"])
    criteria = {}
    full = raw["full_checked"]
    criteria["E"] = {"optical_and_latent_unchanged": bool(raw["optical_ok"].all()),
                     "first_hit_profiles_identical": bool(ping["e_profile_ok"].all()),
                     "full_packets_identical": bool((full[full >= 0] == 1).all()) and bool((full >= 0).any()),
                     "replay_identical": bool((raw["replay_ok"][raw["replay_ok"] >= 0] == 1).all()),
                     "sequences_full_checked": int((full >= 0).sum())}
    criteria["E"]["pass"] = all(v for k, v in criteria["E"].items() if k != "sequences_full_checked")
    criteria["G"] = {"status_identical": bool(ping["g_status"].all()), "max_range_difference": float(ping["g_diff"].max())}
    criteria["G"]["pass"] = criteria["G"]["status_identical"] and criteria["G"]["max_range_difference"] <= 1e-9
    criteria["S"] = {"zero_behind": bool(ping["s_zero_ok"].all()), "positive_in_front": bool(ping["s_positive_ok"].all()),
                     "edges": bool(ping["s_edges_ok"].all()),
                     "pings_with_edges_checked": int(ping["s_edges_checked"].sum()),
                     "pings_with_cells_wholly_behind": int((ping["s_behind_cells"] > 0).sum()),
                     "in_fan_pings_with_cells_wholly_behind": int(((ping["s_behind_cells"] > 0) & in_fan).sum()),
                     "in_fan_pings": int(in_fan.sum())}
    criteria["S"]["pass"] = criteria["S"]["zero_behind"] and criteria["S"]["positive_in_front"] and criteria["S"]["edges"]
    beams, ok = int(ping["r_beams"].sum()), int(ping["r_ok"].sum())
    criteria["R"] = {"beams": beams, "within_one_bin": ok, "rate": ok / beams if beams else None}
    criteria["R"]["pass"] = bool(beams and ok / beams >= .99)
    a_rates = {}
    for f, family in enumerate(families):
        errors = ping["a_centroid_error"][:, f][in_fan[:, f]]
        errors = errors[np.isfinite(errors)]
        bright = ping["a_bright_ok"][:, f][in_fan[:, f]]
        a_rates[family] = {"pings": int(len(errors)), "centroid_rate": float((errors <= .01).mean()) if len(errors) else None,
                           "centroid_error_median_m": float(np.median(errors)) if len(errors) else None,
                           "centroid_error_p99_m": float(np.quantile(errors, .99)) if len(errors) else None,
                           "bright_rate": float(bright.mean()) if len(bright) else None}
    criteria["A"] = {"by_family": a_rates}
    criteria["A"]["pass"] = all(v["centroid_rate"] is not None and v["centroid_rate"] >= .99 and v["bright_rate"] >= .99
                                for v in a_rates.values())
    hist = raw["hist"]          # [F, P, A, zone, class (seafloor, object, shadow, pure seafloor, pure shadow), levels]
    d_table, d_ok = {}, True
    for f, family in enumerate(families):
        for p, pose in enumerate(poses):
            values = [histogram_auroc(hist[f, p, a, :, 0].sum(0), hist[f, p, a, :, 1].sum(0)) for a in range(len(ACOUSTIC))]
            d_table[f"{family}/{pose}"] = dict(zip(ACOUSTIC, values))
            d_ok &= bool(values[0] >= values[1] > values[2])
    near_far = {}
    for p, pose in enumerate(poses):
        for a, cond in enumerate(ACOUSTIC):
            near = histogram_auroc(hist[:, p, a, 0, 4].sum(0), hist[:, p, a, 0, 3].sum(0))   # pure shadow < pure seafloor
            far = histogram_auroc(hist[:, p, a, 1, 4].sum(0), hist[:, p, a, 1, 3].sum(0))
            near_far[f"{pose}/{cond}"] = {"seafloor_vs_shadow_near": near, "seafloor_vs_shadow_far": far}
            if cond != "clean":
                d_ok &= bool(near > far)
    criteria["D"] = {"auroc": d_table, "near_far": near_far, "pass": d_ok}
    c_pings = int(in_fan.sum())
    criteria["C"] = {"in_fan_pings": c_pings, "rate": float(ping["c_ok"][in_fan].mean()) if c_pings else None}
    criteria["C"]["pass"] = bool(c_pings and ping["c_ok"][in_fan].mean() >= .99)
    descriptive = {}
    for f, family in enumerate(families):
        for p, pose in enumerate(poses):
            d = {key: raw[f"desc_{key}"][:, f, :, p].sum() for key in
                 ("outline", "outline_observed", "strip_object", "strip_observed", "neither", "object")}
            descriptive[f"{family}/{pose}"] = {
                "outline_observed_share": d["outline_observed"] / d["outline"] if d["outline"] else None,
                "strip_object_share_of_object": d["strip_object"] / d["object"] if d["object"] else None,
                "strip_observed_share": d["strip_observed"] / d["strip_object"] if d["strip_object"] else None,
                "neither_share_of_object": d["neither"] / d["object"] if d["object"] else None}
    level_sums = raw["level_sums"]
    with np.errstate(invalid="ignore", divide="ignore"):
        levels = {f"{pose}/{cond}": {kind: (level_sums[p, a, k, 0] / level_sums[p, a, k, 1]).tolist()
                                     for k, kind in enumerate(("object_surface", "pure_seafloor", "pure_shadow"))}
                  for p, pose in enumerate(poses) for a, cond in enumerate(ACOUSTIC)}
    false = {cond: {"active_per_ping": float(raw["false_active"][..., a, :].mean()),
                    "candidates_in_front_per_ping": float(raw["false_visible"][..., a, :].mean())}
             for a, cond in enumerate(ACOUSTIC)}
    passed = all(criteria[key]["pass"] for key in "EGSRADC")
    return clean_json({"stage": "8.1", "smoke": settings["smoke"], "scenes": settings["scenes"],
                       "pings_per_pose": int(np.prod(in_fan.shape) / len(poses)),
                       "criteria": criteria, "all_criteria_pass": passed,
                       "verdict": "environment validated" if passed else "environment rejected",
                       "descriptive": descriptive, "levels_by_range": levels, "false_returns": false})


# ----------------------------------------------------------------------------- figures and report

def make_figures(output, examples, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Wedge
    config = SonarConfig()
    extent_polar = [-config.aperture_deg / 2, config.aperture_deg / 2, config.min_range, config.max_range]
    px = (np.arange(RESOLUTION) + .5) * PIXEL_SIZE
    tile = RESOLUTION * PIXEL_SIZE
    fine = (np.arange(4 * RESOLUTION) + .5) / (4 * RESOLUTION) * tile
    fx, fy = np.meshgrid(fine, fine)

    def fan(ax, pose, color="w"):
        ax.add_patch(Wedge((pose.x, pose.y), config.max_range, pose.heading_deg - config.aperture_deg / 2,
                           pose.heading_deg + config.aperture_deg / 2, width=config.max_range - config.min_range,
                           fill=False, ec=color, lw=.8, ls="--"))
        ax.plot(pose.x, pose.y, "^", color=color, ms=7)
        ax.plot([0, tile, tile, 0, 0], [0, 0, tile, tile, 0], color="tab:green", lw=.8)   # camera tile

    def outline_contour(ax, mask, color="c"):
        ax.contour(px, px, mask.astype(float), levels=[.5], colors=color, linewidths=.9)

    # 1. Overview: one ping in full.
    latent, optical, packets, truth = examples[("familiar", "south")]
    pose, t = SONAR_POSES["south"], EXAMPLE_FRAMES[1]
    fig, axes = plt.subplots(2, 4, figsize=(20, 9.5))
    ax = axes[0, 0]
    ax.imshow(latent.occupancy[t], cmap="gray_r", extent=[0, tile, tile, 0], vmin=0, vmax=2)
    ax.imshow(np.ma.masked_less(truth.shadow_fraction[t], .5), cmap="Blues", alpha=.45, extent=[0, tile, tile, 0], vmin=0, vmax=1)
    ax.imshow(np.ma.masked_equal(truth.observed_object[t].astype(float), 0), cmap="autumn", extent=[0, tile, tile, 0])
    fan(ax, pose, "k")
    ax.set_xlim(-3, 10); ax.set_ylim(10, -2); ax.set_aspect("equal")
    ax.set_title("latent scene: object (grey), observed outline (red),\nacoustic shadow (blue), sonar fan (dashed)")
    ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
    axes[0, 1].imshow(optical["low"].frames[t], extent=[0, tile, tile, 0])
    axes[0, 1].set_title("optical v2 frame (low turbidity); dark band = camera-side strip")
    for c, cond in enumerate(("clean", "standard")):
        axes[0, 2 + c].imshow(packets[cond].images[t], origin="lower", aspect="auto", cmap="copper", vmin=0, vmax=1,
                              extent=extent_polar)
        axes[0, 2 + c].set_title(f"sonar polar image ({cond})"); axes[0, 2 + c].set_xlabel("bearing (deg)")
        axes[0, 2 + c].set_ylabel("range (m)")
    axes[1, 0].imshow(packets["degraded"].images[t], origin="lower", aspect="auto", cmap="copper", vmin=0, vmax=1,
                      extent=extent_polar)
    axes[1, 0].set_title("sonar polar image (degraded)"); axes[1, 0].set_xlabel("bearing (deg)")
    axes[1, 1].imshow(truth.categories[t], origin="lower", aspect="auto", cmap="viridis", vmin=0, vmax=3,
                      extent=extent_polar)
    axes[1, 1].set_title("evaluator-only polar categories\n(seafloor, object surface, shadow, mixed)")
    values, inside = scan_convert(packets["standard"].images[t], pose, config, fx, fy)
    axes[1, 2].imshow(np.where(inside, values, np.nan), cmap="copper", vmin=0, vmax=1, extent=[0, tile, tile, 0])
    outline_contour(axes[1, 2], latent.occupancy[t])
    for r in (3, 4, 5, 6, 7, 8, 9):
        theta = np.radians(np.linspace(pose.heading_deg - 60, pose.heading_deg + 60, 200))
        axes[1, 2].plot(pose.x + r * np.cos(theta), pose.y + r * np.sin(theta), color="w", lw=.3, alpha=.5)
    for b in range(-50, 51, 10):
        a = np.radians(pose.heading_deg + b)
        axes[1, 2].plot([pose.x + 2 * np.cos(a), pose.x + 10 * np.cos(a)], [pose.y + 2 * np.sin(a), pose.y + 10 * np.sin(a)],
                        color="w", lw=.3, alpha=.5)
    axes[1, 2].set_xlim(0, tile); axes[1, 2].set_ylim(tile, 0)
    axes[1, 2].set_title("scan-converted sonar (standard) on the camera grid;\ncyan = true outline, lines = range/bearing")
    vis = np.zeros(latent.occupancy[t].shape + (3,))
    occ = latent.occupancy[t]
    optical_vis = occ & latent.masks[t]
    acoustic_vis = truth.observed_object[t]
    vis[occ] = (.35, .35, .35)
    vis[optical_vis & ~acoustic_vis] = (.2, .6, 1.)
    vis[acoustic_vis & ~optical_vis] = (1., .45, .1)
    vis[optical_vis & acoustic_vis] = (.2, .85, .3)
    axes[1, 3].imshow(vis, extent=[0, tile, tile, 0])
    axes[1, 3].imshow(np.ma.masked_equal((~latent.masks[t]).astype(float), 0), cmap="Greys", alpha=.25, extent=[0, tile, tile, 0])
    axes[1, 3].set_title("object pixels: optical only (blue), acoustic only (orange),\nboth (green), neither (grey); strip shaded")
    fig.tight_layout(); fig.savefig(output / "overview.png", dpi=90); plt.close(fig)

    # 2. Families: optical, sonar polar, scan-converted (south, standard).
    fig, axes = plt.subplots(len(FAMILIES), 3, figsize=(12, 3.1 * len(FAMILIES)))
    for row, family in enumerate(FAMILIES):
        latent, optical, packets, truth = examples[(family, "south")]
        axes[row, 0].imshow(optical["low"].frames[t], extent=[0, tile, tile, 0])
        axes[row, 0].set_ylabel(family)
        axes[row, 1].imshow(packets["standard"].images[t], origin="lower", aspect="auto", cmap="copper", vmin=0, vmax=1,
                            extent=extent_polar)
        values, inside = scan_convert(packets["standard"].images[t], SONAR_POSES["south"], config, fx, fy)
        axes[row, 2].imshow(np.where(inside, values, np.nan), cmap="copper", vmin=0, vmax=1, extent=[0, tile, tile, 0])
        outline_contour(axes[row, 2], latent.occupancy[t])
    axes[0, 0].set_title("optical v2 (low)"); axes[0, 1].set_title("sonar polar (standard)")
    axes[0, 2].set_title("scan-converted + true outline")
    fig.tight_layout(); fig.savefig(output / "families.png", dpi=80); plt.close(fig)

    # 3. Independent control: optical conditions and acoustic conditions of one latent.
    latent, optical, packets, truth = examples[("geometry", "south")]
    fig, axes = plt.subplots(2, 3, figsize=(14, 8))
    for c, cond in enumerate(OPTICAL):
        axes[0, c].imshow(optical[cond].frames[t], extent=[0, tile, tile, 0]); axes[0, c].set_title(f"optical: {cond}")
    for c, cond in enumerate(ACOUSTIC):
        axes[1, c].imshow(packets[cond].images[t], origin="lower", aspect="auto", cmap="copper", vmin=0, vmax=1,
                          extent=extent_polar)
        axes[1, c].set_title(f"acoustic: {cond}")
    fig.suptitle("one latent scene: optical turbidity and acoustic degradation are controlled independently")
    fig.tight_layout(); fig.savefig(output / "conditions.png", dpi=80); plt.close(fig)

    # 4. Poses: latent with fan and scan-converted sonar for each pose.
    fig, axes = plt.subplots(2, len(POSES), figsize=(5.5 * len(POSES), 10))
    for c, pose_name in enumerate(POSES):
        latent, optical, packets, truth = examples[("familiar", pose_name)]
        pose = SONAR_POSES[pose_name]
        ax = axes[0, c]
        ax.imshow(latent.occupancy[t], cmap="gray_r", extent=[0, tile, tile, 0], vmin=0, vmax=2)
        ax.imshow(np.ma.masked_less(truth.shadow_fraction[t], .5), cmap="Blues", alpha=.45, extent=[0, tile, tile, 0], vmin=0, vmax=1)
        fan(ax, pose, "k"); ax.set_xlim(-4, 11); ax.set_ylim(11, -4); ax.set_aspect("equal")
        ax.set_title(f"{pose_name}: fan and shadow")
        values, inside = scan_convert(packets["standard"].images[t], pose, config, fx, fy)
        axes[1, c].imshow(np.where(inside, values, np.nan), cmap="copper", vmin=0, vmax=1, extent=[0, tile, tile, 0])
        outline_contour(axes[1, c], latent.occupancy[t]); axes[1, c].set_title(f"{pose_name}: scan-converted (standard)")
    fig.tight_layout(); fig.savefig(output / "poses.png", dpi=80); plt.close(fig)

    # 5. Validation plots.
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    ranges = fan_geometry(config, SONAR_POSES["south"]).bin_ranges
    for cond, style in zip(ACOUSTIC, ("-", "--", ":")):
        levels = summary["levels_by_range"][f"south/{cond}"]
        for kind, color in (("object_surface", "tab:orange"), ("pure_seafloor", "tab:brown"), ("pure_shadow", "tab:blue")):
            axes[0].plot(ranges, np.array(levels[kind], dtype=float), style, color=color, label=f"{kind}, {cond}")
    axes[0].set_xlabel("range (m)"); axes[0].set_ylabel("mean display level"); axes[0].legend(fontsize=6, ncol=2)
    axes[0].set_title("distance-dependent degradation (south pose): the pure-shadow\nlevel is the receiver noise "
                      "after gain; it rises to meet the fading seafloor")
    d = summary["criteria"]["D"]["auroc"]
    for c, cond in enumerate(ACOUSTIC):
        axes[1].bar(np.arange(len(FAMILIES)) + .27 * (c - 1),
                    [max(1 - d[f"{family}/south"][cond], 1e-5) for family in FAMILIES], width=.27, label=cond)
    axes[1].set_yscale("log")
    axes[1].set_xticks(np.arange(len(FAMILIES))); axes[1].set_xticklabels(FAMILIES, rotation=30, fontsize=8)
    axes[1].set_ylabel("1 - AUROC, object surface vs seafloor (log)"); axes[1].legend()
    nf = summary["criteria"]["D"]["near_far"]
    axes[1].set_title("separability by acoustic condition (south pose); shadow contrast\nnear/far: standard "
                      f"{nf['south/standard']['seafloor_vs_shadow_near']:.3f}/{nf['south/standard']['seafloor_vs_shadow_far']:.3f}"
                      f", degraded {nf['south/degraded']['seafloor_vs_shadow_near']:.3f}/"
                      f"{nf['south/degraded']['seafloor_vs_shadow_far']:.3f}", fontsize=9)
    a = summary["criteria"]["A"]["by_family"]
    axes[2].bar(np.arange(len(FAMILIES)), [a[family]["centroid_error_p99_m"] or 0 for family in FAMILIES],
                color="tab:green", label="99th percentile")
    axes[2].bar(np.arange(len(FAMILIES)), [a[family]["centroid_error_median_m"] or 0 for family in FAMILIES],
                color="tab:olive", label="median")
    axes[2].axhline(.01, color="k", ls="--", lw=.8, label="0.01 m (criterion A1)")
    axes[2].set_xticks(np.arange(len(FAMILIES))); axes[2].set_xticklabels(FAMILIES, rotation=30, fontsize=8)
    axes[2].set_ylabel("centroid error (m)"); axes[2].legend()
    axes[2].set_title("A1: object image centred on the true hits\n(range and bearing axes against the ray geometry)")
    fig.tight_layout(); fig.savefig(output / "validation.png", dpi=90); plt.close(fig)

    # 6. GIF: optical next to sonar over the 12 frames.
    from PIL import Image
    latent, optical, packets, truth = examples[("familiar", "south")]
    frames = []
    for step in range(STEPS):
        left = (np.repeat(np.repeat(optical["low"].frames[step], 3, 0), 3, 1) * 255).astype(np.uint8)
        right = packets["standard"].images[step][::-1]
        right = np.stack([right * 255, right * 170, right * 90], -1).astype(np.uint8)
        right = np.array(Image.fromarray(right).resize((192, 192), Image.NEAREST))
        frames.append(Image.fromarray(np.concatenate([left, np.zeros((192, 8, 3), np.uint8), right], 1)))
    frames[0].save(output / "sequence.gif", save_all=True, append_images=frames[1:], duration=300, loop=0)


def write_report(output, summary, settings, info):
    c = summary["criteria"]
    lines = [f"# Stage 8.1 acoustic environment validation {'(SMOKE)' if settings['smoke'] else ''}", "",
             f"Verdict: **{summary['verdict']}** (all criteria pass: {summary['all_criteria_pass']}).", "",
             f"{settings['scenes']} scenes x {len(FAMILIES)} families x 2 shapes x {STEPS} frames, {len(POSES)} poses, "
             f"{len(ACOUSTIC)} acoustic x {len(OPTICAL)} optical conditions. Device: {info['device']}.", "",
             "| Criterion | Pass | Detail |", "|---|---|---|",
             f"| E exact invariances | {c['E']['pass']} | sequences fully checked: {c['E']['sequences_full_checked']} |",
             f"| G geometry | {c['G']['pass']} | max range difference {c['G']['max_range_difference']:.2e} m |",
             f"| S shadows | {c['S']['pass']} | in-fan pings with cells wholly behind: "
             f"{c['S']['in_fan_pings_with_cells_wholly_behind']}/{c['S']['in_fan_pings']} |",
             f"| R range | {c['R']['pass']} | {c['R']['within_one_bin']}/{c['R']['beams']} beams |",
             f"| A alignment | {c['A']['pass']} | see summary.json by family |",
             f"| D degradation | {c['D']['pass']} | AUROC per family, pose and condition |",
             f"| C coverage | {c['C']['pass']} | rate {c['C']['rate']} over {c['C']['in_fan_pings']} in-fan pings |", "",
             "Figures: overview.png, families.png, conditions.png, poses.png, validation.png, sequence.gif.", "",
             "Descriptive statistics (not hypotheses) are in summary.json under `descriptive`, `levels_by_range` and "
             "`false_returns`. The interpretation is in research/stage_8_1/README.md."]
    (output / "REPORT.md").write_text("\n".join(lines) + "\n")


def save_examples(output, examples):
    (output / "evaluator_only").mkdir(exist_ok=True)
    np.savez_compressed(output / "evaluator_only" / "examples.npz", **example_arrays(examples))


def example_arrays(examples):
    """The figure examples at the example frames: every family from the south pose, the familiar shape from all."""
    arrays, frames = {}, list(EXAMPLE_FRAMES)
    for (family, pose_name), (latent, optical, packets, truth) in examples.items():
        if pose_name != "south" and family != "familiar":
            continue
        key = f"{family}__{pose_name}"
        arrays[f"{key}__occupancy"] = latent.occupancy[frames]
        arrays[f"{key}__strip_valid"] = latent.masks[frames]
        arrays[f"{key}__optical_low"] = optical["low"].frames[frames]
        for cond in ACOUSTIC:
            arrays[f"{key}__sonar_{cond}"] = packets[cond].images[frames]
        arrays[f"{key}__truth_categories"] = truth.categories[frames]
        arrays[f"{key}__truth_observed_object"] = truth.observed_object[frames]
        arrays[f"{key}__truth_shadow_fraction"] = truth.shadow_fraction[frames].astype(np.float32)
        arrays[f"{key}__truth_first_hit_range"] = truth.first_hit_range[frames]
    return arrays


def run(output, smoke):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_8_1") from None
    if any((output / name).exists() for name in ("raw_checks.npz", "summary.json")):
        raise FileExistsError("this run folder was already evaluated; the validation set is run once")
    if (output / "protocol_used.json").exists():
        log("RESTART: an earlier attempt ended before writing any checks file", output / "execution.log")
    settings = protocol_settings(smoke)
    if not smoke:
        if not PROTOCOL_FILE.exists() or json.loads(PROTOCOL_FILE.read_text()) != settings:
            raise AssertionError("settings differ from the frozen protocol (or it is missing)")
        if not MANIFEST.exists():
            raise FileNotFoundError("take the protected-file snapshot first (--snapshot-protected)")
        for other in RESULTS_DIR.glob("*/protocol_used.json"):
            if other.parent != output and not json.loads(other.read_text())["smoke"]:
                raise FileExistsError(f"the validation set was already run (or attempted) in {other.parent.name}")
    if MANIFEST.exists():
        check_protected()
    output.mkdir(parents=True, exist_ok=True)
    log_path = output / "execution.log"
    write_json(output / "protocol_used.json", settings)
    write_json(output / "environment.json", {
        "python": platform.python_version(), "machine": platform.machine(), "processor": platform.processor(),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "matplotlib", "pillow")},
        "frozen_protocol_sha256": None if smoke else sha(PROTOCOL_FILE),
        "source_sha256": {name: sha(ROOT / name) for name in SOURCES}})
    log(f"Stage 8.1 validation -> {output} (smoke={smoke})", log_path)
    started = time.time()
    raw, examples = evaluate(settings, log_path)
    np.savez_compressed(output / "raw_checks.npz", **raw)
    save_examples(output, examples)
    log(f"evaluation finished in {time.time() - started:.0f} s", log_path)
    finish(output, examples)


def finish(output, examples=None):
    output = output.resolve()
    for name in ("protocol_used.json", "environment.json", "raw_checks.npz"):
        if not (output / name).exists():
            raise FileNotFoundError(f"{name} is missing: the evaluation did not complete")
    if (output / "artifact_sha256.json").exists():
        raise FileExistsError("this run is already finished")
    settings = json.loads((output / "protocol_used.json").read_text())
    raw = dict(np.load(output / "raw_checks.npz", allow_pickle=False))
    summary = summarize(raw, settings)
    write_json(output / "summary.json", summary)
    if examples is None:
        _, examples = evaluate(settings, scenes=EXAMPLE_SCENE + 1)    # regenerate the example scene only
    make_figures(output, examples, summary)
    try:
        protected = check_protected() if MANIFEST.exists() else {"verified_files": 0, "changed_files": []}
    except AssertionError as error:
        protected = {"verified_files": 0, "error": str(error)}
    info = {"device": "cpu (numpy)", "protected": protected, "verdict": summary["verdict"]}
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", info)
    write_json(output / "artifact_sha256.json", {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*"))
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log")})
    log(f"done: {summary['verdict']}", output / "execution.log")


def verify(output):
    """Read-only: hashes, protocol, full regeneration of every check and digest (bit for bit), summary rebuild."""
    output = output.resolve()
    settings = json.loads((output / "protocol_used.json").read_text())
    if not settings["smoke"] and not MANIFEST.exists():
        raise FileNotFoundError("the protected-file snapshot of this study is missing")
    manifest = json.loads((output / "artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(output / name) != digest:
            raise AssertionError(f"artifact changed: {name}")
    if "error" in json.loads((output / "run_info.json").read_text())["protected"]:
        raise AssertionError("protected files changed during the run (see run_info.json)")
    for name, digest in json.loads((output / "environment.json").read_text())["source_sha256"].items():
        if sha(ROOT / name) != digest:
            raise AssertionError(f"source changed: {name}")
    if settings != protocol_settings(settings["smoke"]):
        raise AssertionError("settings no longer reproduce from the code")
    if not settings["smoke"] and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("frozen protocol differs from the protocol used")
    saved = dict(np.load(output / "raw_checks.npz", allow_pickle=False))
    if summarize(saved, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from the raw checks")
    fresh, examples = evaluate(settings)

    def same(a, b):
        return a.shape == b.shape and (np.array_equal(a, b, equal_nan=True) if a.dtype.kind == "f" else np.array_equal(a, b))

    for key in saved:
        if not same(saved[key], fresh[key]):
            raise AssertionError(f"regeneration differs: {key}")
    saved_examples = dict(np.load(output / "evaluator_only" / "examples.npz", allow_pickle=False))
    fresh_examples = example_arrays(examples)
    if sorted(saved_examples) != sorted(fresh_examples) or not all(same(saved_examples[k], fresh_examples[k])
                                                                    for k in saved_examples):
        raise AssertionError("the example arrays do not regenerate")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True, "all_checks_regenerated_bit_for_bit": True,
              "examples_regenerated_bit_for_bit": True,
              "sonar_sequences_regenerated": int(saved["sonar_digest"].size),
              "optical_sequences_regenerated": int(saved["optical_digest"].size),
              "verdict": json.loads((output / "summary.json").read_text())["verdict"],
              "protected": check_protected() if MANIFEST.exists() else None}
    print(json.dumps(result, indent=1))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write-protocol", action="store_true")
    mode.add_argument("--snapshot-protected", action="store_true")
    mode.add_argument("--output", type=Path)
    mode.add_argument("--finish", type=Path)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.write_protocol:
        write_protocol()
    elif args.snapshot_protected:
        snapshot_protected()
    elif args.finish:
        finish(args.finish)
    elif args.verify:
        verify(args.verify)
    else:
        run(args.output, args.smoke)


if __name__ == "__main__":
    main()
