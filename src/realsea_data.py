"""RealSea data layer for SOVIS v1.0.0 (Stage 10): partitions and their guard, sensor conventions, and the fixed
measurement functions that turn raw camera and sonar data into evaluation targets.

Conventions are re-implemented from the dataset card and calibration/ files (the dataset's tools/sovis.py is never
executed). Everything here is numpy; images are decoded by the caller (PIL) into arrays.

Partitions are keyed on the dive (session) ID, never on a config or split name: the fish-test dive is inside the
official `frames` train split and is also the whole `mini` config.
"""
import hashlib
from pathlib import Path

import numpy as np

REPO = "weitung1121/SOVIS"
REVISION = "v1.0.0"
PROTOCOL_PATH = Path(__file__).resolve().parents[1] / "research" / "stage_10" / "protocol.json"   # once frozen

# ----------------------------------------------------------------------------- partitions (fixed before any data)

TRAINING = ("2024-07-09_15-09-42", "2024-07-09_15-22-33", "2024-07-09_15-37-26", "2024-07-09_15-51-01",
            "2024-07-10_13-33-22", "2024-07-09_17-01-17", "2024-07-09_17-34-05", "2024-07-10_10-52-25")
VALIDATION = ("2024-07-09_16-27-15",)
FISH_DEVELOPMENT = ("2024-07-09_17-04-02",)
SEALED_MEASURED = ("2024-07-10_11-16-02", "2024-07-10_12-15-12", "2024-07-10_12-17-59")
SEALED_ASSUMED = ("2024-07-10_12-20-22", "2024-07-10_12-37-33", "2024-07-10_13-04-17")
SEALED_FISH = ("2024-07-09_17-35-22",)
DEVELOPMENT = TRAINING + VALIDATION + FISH_DEVELOPMENT
SEALED = SEALED_MEASURED + SEALED_ASSUMED + SEALED_FISH
ALL_SESSIONS = DEVELOPMENT + SEALED
ROLE = {**{s: "training" for s in TRAINING}, **{s: "validation" for s in VALIDATION},
        **{s: "fish_development" for s in FISH_DEVELOPMENT}, **{s: "sealed_measured" for s in SEALED_MEASURED},
        **{s: "sealed_assumed" for s in SEALED_ASSUMED}, **{s: "sealed_fish" for s in SEALED_FISH}}
FISH_FILES = {"data/fish/train.parquet": FISH_DEVELOPMENT, "data/fish/test.parquet": SEALED_FISH}


class SealedError(PermissionError):
    """A sealed (confirmatory) dive was requested outside the confirmatory mode."""


def file_sessions(path):
    """The dives a repository file holds (an empty tuple for metadata files)."""
    if path in FISH_FILES:
        return FISH_FILES[path]
    name = path.rsplit("/", 1)[-1]
    if path.startswith("data/frames/") or path.startswith("data/raw_pings/"):
        session = name[:19]
        if session not in ROLE:
            raise ValueError(f"unknown dive in {path}")
        return (session,)
    if path.startswith("data/"):
        if path in ("data/sessions.parquet", "data/highlights.parquet"):
            return ()
        raise ValueError(f"unexpected data file {path}")
    return ()


def check_access(sessions, mode, protocol_sha256=None):
    """Refuse sealed dives unless the mode is 'confirmatory' and the digest given is that of the frozen protocol
    shipped with the code (PROTOCOL_PATH: research/stage_10/protocol.json, in the repository and in the Modal image)."""
    if mode not in ("development", "confirmatory"):
        raise ValueError(mode)
    sealed = sorted(set(sessions) & set(SEALED))
    if not sealed:
        return True
    if mode != "confirmatory" or not protocol_sha256:
        raise SealedError(f"sealed dives requested in {mode} mode: {sealed}")
    if not PROTOCOL_PATH.exists():
        raise SealedError(f"sealed dives requested, but no frozen protocol is shipped with the code: {sealed}")
    if hashlib.sha256(PROTOCOL_PATH.read_bytes()).hexdigest() != protocol_sha256:
        raise SealedError(f"sealed dives requested with a digest that is not the shipped protocol's: {sealed}")
    return True


def dev_file_list(files, dives):
    """The repository's frames and raw_pings files of the given (development) dives."""
    out = []
    for entry in files:
        path = entry["path"]
        if (path.startswith("data/frames/") or path.startswith("data/raw_pings/")) and file_sessions(path)[0] in dives:
            out.append(path)
    return sorted(out)


# ----------------------------------------------------------------------------- sensor conventions (the card)

CROP = {"x0": 0, "x1": 1725, "y0": 51, "y1": 1025}
IMAGE_SIZE = (1725, 974)                      # width, height of the released camera image
LENS = {"hfov_deg": 80.0, "cx": 920.0, "k": 0.1}      # released horizontal model (fitted on all 306 fish matches)
SONAR_IN_CAMERA_M = (0.01, 0.0, 0.37)
VERTICAL_APERTURE_DEG = {1: 20.0, 2: 12.0}    # full aperture by sonar mode (manufacturer)
N_BEAMS = 256


def camera_x_to_bearing(x, lens=LENS):
    """Bearing (degrees, + starboard) of camera column x under a horizontal lens model."""
    xn = (np.asarray(x, float) - lens["cx"]) / lens["cx"]
    return lens["hfov_deg"] / 2 * xn * (1 + lens["k"] * (1 - xn ** 2))


def bearing_to_camera_x(theta, lens=LENS, iterations=30):
    """Inverse of camera_x_to_bearing by Newton's method (the model is monotonic over the image for small k)."""
    theta = np.asarray(theta, float)
    a, k = lens["hfov_deg"] / 2, lens["k"]
    xn = theta / a
    for _ in range(iterations):
        f = a * xn * (1 + k * (1 - xn ** 2)) - theta
        df = a * (1 + k * (1 - 3 * xn ** 2))
        xn = xn - f / df
    return lens["cx"] + xn * lens["cx"]


def fit_lens(x, theta, hfov_grid=np.arange(60., 100.01, .25), k_grid=np.arange(-.3, .301, .01), cx_grid=None):
    """Least-absolute-deviation grid fit of the horizontal lens model to (camera column, sonar bearing) pairs."""
    x, theta = np.asarray(x, float), np.asarray(theta, float)
    cx_grid = np.arange(880., 960.01, 2.) if cx_grid is None else cx_grid
    best = None
    for cx in cx_grid:
        xn = (x - cx) / cx
        for k in k_grid:
            shape = xn * (1 + k * (1 - xn ** 2))
            for hfov in hfov_grid:
                residual = np.median(np.abs(hfov / 2 * shape - theta))
                if best is None or residual < best[0]:
                    best = (residual, {"hfov_deg": float(hfov), "cx": float(cx), "k": float(round(k, 4))})
    return {**best[1], "median_residual_deg": float(best[0]), "pairs": int(len(x))}


def mackenzie_speed(temperature_c, depth_m, salinity_psu=33.0):
    """Mackenzie (1981) sound speed in sea water, m/s."""
    t, d, s = np.asarray(temperature_c, float), np.clip(np.asarray(depth_m, float), 0, None), salinity_psu
    return (1448.96 + 4.591 * t - 5.304e-2 * t ** 2 + 2.374e-4 * t ** 3 + 1.340 * (s - 35) + 1.630e-2 * d
            + 1.675e-7 * d ** 2 - 1.025e-2 * t * (s - 35) - 7.139e-13 * t * d ** 3)


def range_scale(temperature_c, depth_m, speed_used_mps, salinity_psu=33.0):
    """Factor that turns the sonar's ranges (fresh-water sound speed) into true ranges."""
    return mackenzie_speed(temperature_c, depth_m, salinity_psu) / np.asarray(speed_used_mps, float)


def read_bearings(csv_text, mode=1):
    rows = [line.split(",") for line in csv_text.strip().splitlines()[1:]]
    return np.array([float(row[mode]) for row in rows])


# ----------------------------------------------------------------------------- decoding and the shared grid

RAW_IMAGE_OFFSET = 2048        # the card: the 8-bit image starts at byte image_offset (2048) of oculus_message
SECTOR_EDGES = np.arange(-40.0, 35.01, 2.5)          # 30 bearing sectors over the camera's field of view
RANGE_EDGES = np.geomspace(0.5, 15.0, 33)            # 32 log-spaced range bins (true range, metres)
N_SECTORS, N_RANGES = len(SECTOR_EDGES) - 1, len(RANGE_EDGES) - 1
N_BANDS = 6                                          # camera elevation bands (rows of the released image)
CAMERA_SMALL = (431, 243)                            # the camera image decoded at 1/4 scale (width, height)


def decode_raw_ping(message, n_ranges, n_beams=N_BEAMS, offset=RAW_IMAGE_OFFSET):
    """The 8-bit polar image of a raw Oculus SimplePingResult2 message (rows = ranges, columns = beams)."""
    data = np.frombuffer(message, dtype=np.uint8, count=n_ranges * n_beams, offset=offset)
    return data.reshape(n_ranges, n_beams)


def beam_sector_index(bearings):
    """Sector of each beam (-1 outside the camera's field of view)."""
    index = np.searchsorted(SECTOR_EDGES, bearings, side="right") - 1
    index[(bearings < SECTOR_EDGES[0]) | (bearings >= SECTOR_EDGES[-1])] = -1
    return index


def row_range_index(n_ranges, resolution_m, scale):
    """Range bin of each sonar row (true range = row x resolution x scale), -1 outside the grid."""
    true_range = np.arange(n_ranges) * resolution_m * scale
    index = np.searchsorted(RANGE_EDGES, true_range, side="right") - 1
    index[(true_range < RANGE_EDGES[0]) | (true_range >= RANGE_EDGES[-1])] = -1
    return index


def pool_cells(image, row_bins, beam_sectors, reducer=np.maximum):
    """Reduce a (rows x beams) image to (sectors x range bins) with `reducer` (max by default); cells with no pixel
    (beyond the ping's range) are NaN. Returns the pooled array and the observed mask."""
    out = np.full((N_SECTORS, N_RANGES), np.nan)
    rows = row_bins >= 0
    cols = beam_sectors >= 0
    if not rows.any():
        return out, np.zeros_like(out, bool)
    sub = image[rows][:, cols].astype(float)
    rb, bs = row_bins[rows], beam_sectors[cols]
    r_starts = np.flatnonzero(np.r_[True, rb[1:] != rb[:-1]])
    s_starts = np.flatnonzero(np.r_[True, bs[1:] != bs[:-1]])
    pooled = reducer.reduceat(reducer.reduceat(sub, r_starts, axis=0), s_starts, axis=1)
    out[np.ix_(bs[s_starts], rb[r_starts])] = pooled.T
    return out, ~np.isnan(out)


def camera_column_sector(width=CAMERA_SMALL[0], lens=LENS):
    """Sector of each column of the 1/4-scale camera image under a lens model (-1 outside the sectors)."""
    x = (np.arange(width) + .5) * (IMAGE_SIZE[0] / width)
    return beam_sector_index(camera_x_to_bearing(x, lens))


def camera_row_band(height=CAMERA_SMALL[1]):
    return np.minimum((np.arange(height) * N_BANDS) // height, N_BANDS - 1)


# ----------------------------------------------------------------------------- per-ping and per-frame cell statistics

def box_mean(image, rows, cols):
    """Mean over a rows x cols window (same size; edges by reflection)."""
    padded = np.pad(image, ((rows // 2, rows - 1 - rows // 2), (cols // 2, cols - 1 - cols // 2)), mode="reflect")
    c = np.pad(padded.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    h, w = image.shape
    return (c[rows:rows + h, cols:cols + w] - c[:h, cols:cols + w] - c[rows:rows + h, :w] + c[:h, :w]) / (rows * cols)


SONAR_SMOOTH = (5, 3)          # rows x beams box before max-pooling (speckle suppression)


def sonar_cells(image, resolution_m, scale, beam_sector):
    """Cell statistics of one ping: the max-pooled smoothed intensity of each (sector, range bin) cell (uint8; cells
    beyond the ping's range are 0 and flagged by last_bin), the last observed range bin, and the ping's global
    intensity percentiles over the valid rows (0.5 m to min(max range, 15 m))."""
    row_bin = row_range_index(image.shape[0], resolution_m, scale)
    valid = row_bin >= 0
    if valid.sum() < 3:
        return np.zeros((N_SECTORS, N_RANGES), np.uint8), -1, np.full(4, np.nan)
    sub = image[valid].astype(float)
    smooth = box_mean(sub, *SONAR_SMOOTH)
    full = np.zeros(image.shape)
    full[valid] = smooth
    pooled, observed = pool_cells(full, row_bin, beam_sector)
    cells = np.where(observed, np.clip(np.round(pooled), 0, 255), 0).astype(np.uint8)
    return cells, int(row_bin[valid].max()), np.percentile(sub, [10, 30, 50, 90])


def camera_cells(luminance, col_sector=None, row_band=None):
    """Cell statistics of one camera frame (luminance in [0, 1] at 1/4 scale): the mean Weber texture
    |grad L| / (local mean L + 0.05) and the mean raw gradient of each (sector, band) cell."""
    col_sector = camera_column_sector() if col_sector is None else col_sector
    row_band = camera_row_band() if row_band is None else row_band
    smooth = box_mean(luminance, 2, 2)
    grad = (np.abs(np.diff(smooth, axis=1, append=smooth[:, -1:])) +
            np.abs(np.diff(smooth, axis=0, append=smooth[-1:])))
    weber = grad / (box_mean(luminance, 9, 9) + .05)
    cols = col_sector >= 0
    bands_start = np.flatnonzero(np.r_[True, row_band[1:] != row_band[:-1]])
    sectors_start = np.flatnonzero(np.r_[True, col_sector[cols][1:] != col_sector[cols][:-1]])
    counts = np.add.reduceat(np.add.reduceat(np.ones_like(grad[:, cols]), bands_start, 0), sectors_start, 1)
    out = []
    for field in (weber, grad):
        sums = np.add.reduceat(np.add.reduceat(field[:, cols], bands_start, 0), sectors_start, 1)
        cells = np.zeros((N_SECTORS, N_BANDS))
        cells[np.ix_(col_sector[cols][sectors_start], row_band[bands_start])] = (sums / counts).T
        out.append(cells)
    return out[0], out[1]


# The fixed event definitions (chosen on development dives, research/stage_10/dev/; frozen with the protocol).
SONAR_EVENT = {"rule": "cell max of the 5x3-smoothed intensity > max(4 x ping p10, 40 x gain fraction)",
               "p10_factor": 4.0, "absolute_floor_at_full_gain": 40.0}
CAMERA_EVENT = {"rule": "cell mean Weber texture > 0.03", "threshold": 0.03}


def sonar_events(cells, last_bin, p10, gain_percent, rule=SONAR_EVENT):
    """Binary strong-return events (sectors x range bins) and the observed mask of one ping."""
    threshold = max(rule["p10_factor"] * p10, rule["absolute_floor_at_full_gain"] * gain_percent / 100.)
    observed = np.zeros((N_SECTORS, N_RANGES), bool)
    observed[:, :last_bin + 1] = True
    return (cells > threshold) & observed, observed


def camera_events(weber, rule=CAMERA_EVENT):
    return weber > rule["threshold"]
