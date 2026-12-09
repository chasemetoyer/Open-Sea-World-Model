"""Stage 10: the per-dive cell cache (run on Modal; never on the Mac).

Each dive becomes two compact arrays files on the Volume, read by everything downstream (no JPEG or PNG is decoded
again):
  /data/cache/<dive>/pings.npz   every raw ping, keyed on its real ping ID and sonar timestamp: settings, attitude,
                                  global intensity percentiles, the (sector x range bin) cell maxima, and the bearing
                                  registration against the previous ping
  /data/cache/<dive>/frames.npz  every camera frame of `frames`: camera time, the camera time on the sonar clock, the
                                  paired ping ID, sync fields, overlay heading and tilt, tags, the (sector x band)
                                  texture cells and frame-level image statistics
  /data/cache/<dive>/fish.json   the frame's fish boxes (where annotated)
The sealed dives are processed by the same code, only in confirmatory mode after the protocol is frozen.

Pings are put in time order before duplicate images are marked (an image byte-identical to the previous ping's in time
order). A row repeating an earlier ping ID with the same timestamp and the same image is the same ping recorded twice:
it is dropped and counted. A ping ID repeated with a different timestamp or image stops the build (nothing is guessed).
The bearing registration is computed in file order against the previous row within 0.25 s, so a row out of time order
gets none; whether the file was already in time order is recorded.
"""
import hashlib
import io
import json
from pathlib import Path
import time

import numpy as np

from src import realsea_data as D

SOVIS = Path("/data/sovis/data")
CACHE = Path("/data/cache")
UNIFORM = np.arange(-64., 64.01, .25)
FRAME_COLUMNS = ["frame_id", "frame_index", "segment", "timestamp_utc", "sonar_ping_id", "sonar_timestamp_utc",
                 "sonar_dt_s", "sonar_repeat", "sync_lag_s", "sync_measured", "sync_quality", "sonar_mode",
                 "sonar_gain_percent", "sonar_max_range_m", "depth_m", "water_temperature_c", "heading_deg",
                 "camera_tilt_deg", "seabed_in_camera", "seabed_in_sonar", "fish_boxes"]
PING_COLUMNS = ["ping_id", "timestamp_utc", "sonar_mode", "frequency_hz", "range_setting_m", "gain_percent",
                "speed_of_sound_mps", "range_resolution_m", "n_ranges", "n_beams", "temperature_c", "pressure_bar",
                "pitch_deg", "roll_deg", "gamma", "oculus_message"]


def _bearings():
    return D.read_bearings(Path("/data/sovis/calibration/sonar_bearings.csv").read_text(), 1)


def _uniform(image, beam_bearings, resolution):
    """Rows from 0.5 to 6 m (every 4th), resampled onto a uniform 0.25-degree bearing grid, for registration."""
    rng = np.arange(image.shape[0]) * resolution
    rows = np.flatnonzero((rng > .5) & (rng < 6.))[::4]
    if len(rows) < 5:
        return None
    sub = D.box_mean(image.astype(float), 5, 1)[rows]
    return np.array([np.interp(UNIFORM, beam_bearings, row) for row in sub])


def _shift(a, b, max_shift=32):
    """Bearing shift s (degrees) with b(theta) ~ a(theta - s), by cross-correlation, and its normalized strength."""
    a = a - a.mean(1, keepdims=True)
    b = b - b.mean(1, keepdims=True)
    inner = slice(max_shift, -max_shift)
    scores = np.array([np.sum(a[:, inner] * np.roll(b, -k, 1)[:, inner]) for k in range(-max_shift, max_shift + 1)])
    norm = np.sqrt(np.sum(a[:, inner] ** 2) * np.sum(b[:, inner] ** 2)) + 1e-9
    k = int(np.argmax(scores))
    offset = 0.
    if 0 < k < len(scores) - 1:
        denom = scores[k - 1] - 2 * scores[k] + scores[k + 1]
        offset = .5 * (scores[k - 1] - scores[k + 1]) / denom if denom != 0 else 0.
    return (k - max_shift + offset) * .25, float(scores[k] / norm)


def _seconds(values):
    return np.array([v.timestamp() for v in values], float)


def build_pings(dive, beam_bearings):
    import pyarrow.parquet as pq
    beam_sector = D.beam_sector_index(beam_bearings)
    handle = pq.ParquetFile(SOVIS / "raw_pings" / f"{dive}.parquet")
    out = {key: [] for key in ("ping_id", "t", "mode", "frequency_hz", "range_setting_m", "gain", "resolution_m",
                               "n_ranges", "range_scale", "temperature_c", "depth_m", "pitch_deg", "roll_deg",
                               "gamma", "last_bin", "p10", "p30", "p50", "p90", "rotation_deg", "rotation_strength",
                               "duplicate_of_previous")}
    cells_all, digests = [], []
    previous, previous_t = None, None
    for batch in handle.iter_batches(batch_size=256, columns=PING_COLUMNS):
        rows = batch.to_pydict()
        for i in range(len(rows["ping_id"])):
            n_ranges, n_beams = rows["n_ranges"][i], rows["n_beams"][i]
            image = D.decode_raw_ping(rows["oculus_message"][i], n_ranges, n_beams)
            depth = rows["pressure_bar"][i] * 9.93
            scale = float(D.range_scale(rows["temperature_c"][i], depth, rows["speed_of_sound_mps"][i]))
            cells, last_bin, pct = D.sonar_cells(image, rows["range_resolution_m"][i], scale, beam_sector)
            t = rows["timestamp_utc"][i].timestamp()
            uniform = _uniform(image, beam_bearings, rows["range_resolution_m"][i])
            rotation, strength = np.nan, np.nan
            if (uniform is not None and previous is not None and previous.shape == uniform.shape
                    and 0 < t - previous_t < .25):
                rotation, strength = _shift(previous, uniform)
            digests.append(hashlib.blake2b(repr(image.shape).encode() + bytes(image.data), digest_size=16).digest())
            previous, previous_t = uniform, t
            for key, value in (("ping_id", rows["ping_id"][i]), ("t", t), ("mode", rows["sonar_mode"][i]),
                               ("frequency_hz", rows["frequency_hz"][i]), ("range_setting_m", rows["range_setting_m"][i]),
                               ("gain", rows["gain_percent"][i]), ("resolution_m", rows["range_resolution_m"][i]),
                               ("n_ranges", n_ranges), ("range_scale", scale), ("temperature_c", rows["temperature_c"][i]),
                               ("depth_m", depth), ("pitch_deg", rows["pitch_deg"][i]), ("roll_deg", rows["roll_deg"][i]),
                               ("gamma", rows["gamma"][i]), ("last_bin", last_bin), ("p10", pct[0]), ("p30", pct[1]),
                               ("p50", pct[2]), ("p90", pct[3]), ("rotation_deg", rotation),
                               ("rotation_strength", strength)):
                out[key].append(value)
            cells_all.append(cells)
    out.pop("duplicate_of_previous")
    arrays = {key: np.array(value) for key, value in out.items()}
    for key in ("pitch_deg", "roll_deg"):
        values = arrays[key].astype(float)
        values[np.abs(values) > 90] = np.nan          # the card: fewer than 0.1 % carry invalid values
        arrays[key] = values
    arrays["cells"] = np.stack(cells_all)
    return order_pings(arrays, digests, dive)


def order_pings(arrays, digests, dive):
    """Time order, repeated rows and duplicate images (the rule in the module docstring). `digests`: one digest of
    each row's image (shape and bytes), in file order. Returns the arrays and what was found."""
    info = {"file_order_sorted": bool(np.all(np.diff(arrays["t"]) >= 0))}
    order = np.argsort(arrays["t"], kind="stable")
    arrays = {key: value[order] for key, value in arrays.items()}
    digests = [digests[k] for k in order]
    keep, seen = np.ones(len(digests), bool), {}
    for k, pid in enumerate(arrays["ping_id"].tolist()):
        if pid not in seen:
            seen[pid] = k
        elif arrays["t"][seen[pid]] == arrays["t"][k] and digests[seen[pid]] == digests[k]:
            keep[k] = False                           # the same ping recorded twice
        else:
            raise ValueError(f"{dive}: ping ID {pid} appears twice with a different timestamp or image")
    info["repeated_rows_dropped"] = int((~keep).sum())
    arrays = {key: value[keep] for key, value in arrays.items()}
    digests = [d for d, k in zip(digests, keep) if k]
    arrays["duplicate_of_previous"] = np.array([k > 0 and digests[k] == digests[k - 1] for k in range(len(digests))],
                                               bool)
    return arrays, info


def build_frames(dive):
    import pyarrow.parquet as pq
    from PIL import Image
    col_sector, row_band = D.camera_column_sector(), D.camera_row_band()
    out = {key: [] for key in ("frame_index", "segment", "t_camera", "t_sonar_clock", "ping_id", "ping_t",
                               "sonar_dt_s", "sonar_repeat", "sync_lag_s", "sync_measured", "sync_quality", "mode",
                               "gain", "max_range_m", "depth_m", "temperature_c", "heading_deg", "tilt_deg",
                               "seabed_in_camera", "seabed_in_sonar", "lum_mean", "lum_std", "dark_fraction",
                               "bright_fraction", "r_mean", "g_mean", "b_mean")}
    weber_all, grad_all, fish, frame_ids = [], [], {}, []
    for shard in sorted(SOVIS.glob(f"frames/*/{dive}-*.parquet")):
        handle = pq.ParquetFile(shard)
        for batch in handle.iter_batches(batch_size=128, columns=FRAME_COLUMNS + ["camera"]):
            rows = batch.to_pydict()
            for i in range(len(rows["frame_id"])):
                image = Image.open(io.BytesIO(rows["camera"][i]["bytes"]))
                image.draft("RGB", D.CAMERA_SMALL)
                rgb = np.asarray(image.convert("RGB").resize(D.CAMERA_SMALL), float) / 255.
                lum = rgb @ np.array([.299, .587, .114])
                weber, grad = D.camera_cells(lum, col_sector, row_band)
                weber_all.append(weber.astype(np.float16))
                grad_all.append(grad.astype(np.float16))
                t_cam = rows["timestamp_utc"][i].timestamp()
                lag = rows["sync_lag_s"][i]
                means = rgb.reshape(-1, 3).mean(0)
                for key, value in (("frame_index", rows["frame_index"][i]), ("segment", rows["segment"][i]),
                                   ("t_camera", t_cam), ("t_sonar_clock", t_cam - lag), ("ping_id", rows["sonar_ping_id"][i]),
                                   ("ping_t", rows["sonar_timestamp_utc"][i].timestamp()), ("sonar_dt_s", rows["sonar_dt_s"][i]),
                                   ("sonar_repeat", rows["sonar_repeat"][i]), ("sync_lag_s", lag),
                                   ("sync_measured", rows["sync_measured"][i]), ("sync_quality", rows["sync_quality"][i]),
                                   ("mode", rows["sonar_mode"][i]), ("gain", rows["sonar_gain_percent"][i]),
                                   ("max_range_m", rows["sonar_max_range_m"][i]), ("depth_m", rows["depth_m"][i]),
                                   ("temperature_c", rows["water_temperature_c"][i]), ("heading_deg", rows["heading_deg"][i]),
                                   ("tilt_deg", rows["camera_tilt_deg"][i]), ("seabed_in_camera", rows["seabed_in_camera"][i]),
                                   ("seabed_in_sonar", rows["seabed_in_sonar"][i]), ("lum_mean", lum.mean()),
                                   ("lum_std", lum.std()), ("dark_fraction", float(np.mean(lum < .05))),
                                   ("bright_fraction", float(np.mean(lum > .95))), ("r_mean", means[0]),
                                   ("g_mean", means[1]), ("b_mean", means[2])):
                    out[key].append(value)
                frame_ids.append(rows["frame_id"][i])
                if rows["fish_boxes"][i]:
                    fish[rows["frame_id"][i]] = rows["fish_boxes"][i]
    arrays = {key: np.array(value) for key, value in out.items()}
    arrays["weber"] = np.stack(weber_all)
    arrays["grad"] = np.stack(grad_all)
    arrays["frame_id"] = np.array(frame_ids)
    order = np.argsort(arrays["t_camera"], kind="stable")
    return {key: value[order] for key, value in arrays.items()}, fish


def build(dive, mode="development", protocol_sha256=None):
    start = time.time()
    D.check_access([dive], mode, protocol_sha256)
    beam_bearings = _bearings()
    folder = CACHE / dive
    folder.mkdir(parents=True, exist_ok=True)
    pings, ping_info = build_pings(dive, beam_bearings)
    frames, fish = build_frames(dive)
    np.savez(folder / "pings.npz", **pings)
    np.savez(folder / "frames.npz", **frames)
    (folder / "fish.json").write_text(json.dumps(fish, default=str))
    in_raw = np.isin(frames["ping_id"], pings["ping_id"])
    events = []
    for i in np.linspace(0, len(pings["t"]) - 1, min(500, len(pings["t"]))).astype(int):
        e, o = D.sonar_events(pings["cells"][i], pings["last_bin"][i], pings["p10"][i], pings["gain"][i])
        events.append(e.sum() / max(o.sum(), 1))
    summary = {"dive": dive, "role": D.ROLE[dive], "pings": int(len(pings["t"])),
               "unique_ping_ids": int(len(np.unique(pings["ping_id"]))), **ping_info,
               "duplicate_ping_images": int(pings["duplicate_of_previous"].sum()),
               "frames": int(len(frames["t_camera"])), "frames_with_ping_in_raw": float(in_raw.mean()),
               "frames_sonar_repeat": int(frames["sonar_repeat"].sum()),
               "unique_paired_pings": int(len(np.unique(frames["ping_id"]))),
               "segments": int(len(np.unique(frames["segment"]))), "fish_frames": len(fish),
               "sonar_event_rate_mean": float(np.mean(events)),
               "camera_event_rate_mean": float(np.mean(D.camera_events(frames["weber"].astype(float)))),
               "rotation_valid_share": float(np.mean(np.isfinite(pings["rotation_deg"]))),
               "pitch_invalid": int(np.isnan(pings["pitch_deg"]).sum()),
               "bytes": {name: (folder / name).stat().st_size for name in ("pings.npz", "frames.npz", "fish.json")},
               "seconds": time.time() - start}
    (folder / "summary.json").write_text(json.dumps(summary, indent=1))
    return summary
