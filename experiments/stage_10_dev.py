"""Stage 10 development diagnostics (development dives only; run on Modal by experiments/stage_10_modal.py).

They choose the fixed measurement functions before anything is fitted:
  1. raw-ping decoding: the raw_pings image equals the frames PNG for the same (dive, ping ID);
  2. the sonar background statistic: candidates compared on seabed-tagged and untagged pings (the tags are automated
     proxies, used here only to compare candidates);
  3. the camera texture statistic and its absolute floor: water-column frames (site A) against seabed-tagged frames,
     and fish-box cells against other cells;
  4. the rotation source: sonar-to-sonar bearing registration against the compass, over a range of compass lags;
  5. ego-translation (amendment 2): Cartesian registration of pings 1 to 60 pings apart.
Everything returned is a small JSON summary.
"""
import io
import json
from pathlib import Path

import numpy as np

from src import realsea_data as D

SOVIS = Path("/data/sovis/data")


# ----------------------------------------------------------------------------- loading

def frame_shards(dive):
    return sorted(SOVIS.glob(f"frames/*/{dive}-*.parquet"))


def load_frames(dive, columns):
    import pyarrow.parquet as pq
    D.check_access([dive], "development")
    import pyarrow as pa
    return pa.concat_tables([pq.read_table(path, columns=columns) for path in frame_shards(dive)]).to_pydict()


def load_raw(dive, columns):
    import pyarrow.parquet as pq
    D.check_access([dive], "development")
    return pq.read_table(SOVIS / "raw_pings" / f"{dive}.parquet", columns=columns).to_pydict()


def seconds(timestamps):
    """POSIX seconds of a list of datetimes."""
    return np.array([t.timestamp() for t in timestamps], float)


def png(data):
    from PIL import Image
    return np.array(Image.open(io.BytesIO(data)))


def camera_small(data):
    """Luminance of the camera JPEG decoded at 1/4 scale (243 x 431), float in [0, 1], plus mean RGB."""
    from PIL import Image
    image = Image.open(io.BytesIO(data))
    image.draft("RGB", D.CAMERA_SMALL)
    rgb = np.asarray(image.convert("RGB").resize(D.CAMERA_SMALL), float) / 255.
    return rgb @ np.array([.299, .587, .114]), rgb.reshape(-1, 3).mean(0)


def bearings():
    text = (Path("/data/sovis/calibration/sonar_bearings.csv")).read_text()
    return D.read_bearings(text, 1)


# ----------------------------------------------------------------------------- 1. decoding

def decode_check(dive, n=60):
    frames = load_frames(dive, ["sonar_ping_id", "sonar"])
    raw = load_raw(dive, ["ping_id", "n_ranges", "n_beams", "oculus_message"])
    where = {pid: i for i, pid in enumerate(raw["ping_id"])}
    picks = np.linspace(0, len(frames["sonar_ping_id"]) - 1, n).astype(int)
    equal, shapes = 0, set()
    for i in picks:
        image = png(frames["sonar"][i]["bytes"])
        j = where[frames["sonar_ping_id"][i]]
        decoded = D.decode_raw_ping(raw["oculus_message"][j], raw["n_ranges"][j], raw["n_beams"][j])
        shapes.add((image.shape, decoded.shape))
        equal += int(image.shape == decoded.shape and np.array_equal(image, decoded))
    return {"checked": int(n), "byte_equal": equal, "shapes": sorted(str(s) for s in shapes)}


# ----------------------------------------------------------------------------- 2. sonar background

def _tags_by_ping(frames, key):
    return {pid: bool(tag) for pid, tag in zip(frames["sonar_ping_id"], frames[key])}


def sonar_background(dive, n=400):
    frames = load_frames(dive, ["sonar_ping_id", "seabed_in_sonar"])
    tags = _tags_by_ping(frames, "seabed_in_sonar")
    raw = load_raw(dive, ["ping_id", "n_ranges", "n_beams", "range_resolution_m", "speed_of_sound_mps",
                          "temperature_c", "pressure_bar", "gain_percent", "oculus_message"])
    tagged = [i for i, pid in enumerate(raw["ping_id"]) if pid in tags]
    picks = np.array(tagged)[np.linspace(0, len(tagged) - 1, min(n, len(tagged))).astype(int)]
    beam_sector = D.beam_sector_index(bearings())
    out = {"pings": 0, "by_tag": {}}
    rows_profile = {True: [], False: []}
    for i in picks:
        image = D.decode_raw_ping(raw["oculus_message"][i], raw["n_ranges"][i], raw["n_beams"][i]).astype(float)
        scale = D.range_scale(raw["temperature_c"][i], raw["pressure_bar"][i] * 9.93, raw["speed_of_sound_mps"][i])
        row_bin = D.row_range_index(raw["n_ranges"][i], raw["range_resolution_m"][i], scale)
        valid = row_bin >= 0
        if valid.sum() < 20:
            continue
        tag = tags[raw["ping_id"][i]]
        sub = image[valid]
        flat = sub.ravel()
        p10, p30, p50 = np.percentile(flat, [10, 30, 50])
        candidates = {
            "B1_row_median": (np.median(sub, 1, keepdims=True), 1.4826 * np.median(np.abs(sub - np.median(sub, 1, keepdims=True)), 1, keepdims=True)),
            "B2_ping_p30": (np.full((1, 1), p30), np.full((1, 1), max((p50 - p10) / 1.28, 2.))),
            "B3_row_q25": (np.percentile(sub, 25, 1, keepdims=True), np.maximum((np.percentile(sub, 50, 1, keepdims=True) - np.percentile(sub, 10, 1, keepdims=True)) / 1.28, 2.)),
        }
        smooths = {"s33": _box(sub, 3, 3), "s53": _box(sub, 5, 3)}
        entry = out["by_tag"].setdefault(str(tag), {"pings": 0, "percentiles": [], "events": {}})
        entry["pings"] += 1
        entry["percentiles"].append([p10, p30, p50, *np.percentile(flat, [90, 99])])
        for (name, (centre, spread)), sname in [(c, sm) for c in candidates.items() for sm in smooths]:
            if name != "B2_ping_p30" and sname != "s33":
                continue
            z = (smooths[sname] - centre) / np.maximum(spread, 2.)
            full = np.full(image.shape, -np.inf)
            full[valid] = z
            pooled, observed = D.pool_cells(full, row_bin, beam_sector)
            for threshold in ((6., 8., 10., 12.) if name == "B2_ping_p30" else (8.,)):
                name_s = f"{name}_{sname}"
                events = (pooled > threshold) & observed
                key = f"{name_s}@{threshold:g}"
                entry["events"].setdefault(key, []).append(
                    [events.sum() / max(observed.sum(), 1), *(events.sum(0)[:D.N_RANGES] / np.maximum(observed.sum(0), 1))])
        profile = np.full(D.N_RANGES, np.nan)
        med = np.median(sub, 1) / max(p50, 1.)
        for r in range(D.N_RANGES):
            sel = row_bin[valid] == r
            if sel.any():
                profile[r] = med[sel].mean()
        rows_profile[tag].append(profile)
        out["pings"] += 1
    for tag, entry in out["by_tag"].items():
        entry["percentiles"] = np.nanmean(entry["percentiles"], 0).round(1).tolist()
        entry["events"] = {key: {"overall_mean": float(np.mean([v[0] for v in values])),
                                 "overall_q": np.quantile([v[0] for v in values], [.1, .5, .9]).round(4).tolist(),
                                 "by_range": np.nanmean([v[1:] for v in values], 0).round(3).tolist()}
                           for key, values in entry["events"].items()}
    out["row_median_over_ping_median_by_range"] = {str(tag): (np.nanmean(p, 0).round(2).tolist() if p else None)
                                                   for tag, p in rows_profile.items()}
    return out


def _box(image, rows, cols):
    """Mean over a rows x cols window (same size, edges by reflection)."""
    padded = np.pad(image, ((rows // 2, rows // 2), (cols // 2, cols // 2)), mode="reflect")
    c = padded.cumsum(0).cumsum(1)
    c = np.pad(c, ((1, 0), (1, 0)))
    h, w = image.shape
    return (c[rows:rows + h, cols:cols + w] - c[:h, cols:cols + w] - c[rows:rows + h, :w] + c[:h, :w]) / (rows * cols)


# ----------------------------------------------------------------------------- 3. camera texture

def camera_texture(dive, n=300):
    columns = ["camera", "seabed_in_camera", "fish_boxes", "camera_tilt_deg"]
    frames = load_frames(dive, columns)
    picks = np.linspace(0, len(frames["seabed_in_camera"]) - 1, min(n, len(frames["seabed_in_camera"]))).astype(int)
    fish_rows = [i for i, boxes in enumerate(frames["fish_boxes"]) if boxes]
    picks = np.unique(np.r_[picks, fish_rows[:150]]).astype(int)
    col_sector, row_band = D.camera_column_sector(), D.camera_row_band()
    out = {"frames": 0, "by_tag": {}, "fish": {"box_cells": [], "other_cells": []}}
    for i in picks:
        lum, rgb = camera_small(frames["camera"][i]["bytes"])
        smooth = _box(lum, 2, 2)
        grad = np.abs(np.diff(smooth, axis=1, append=smooth[:, -1:])) + np.abs(np.diff(smooth, axis=0, append=smooth[-1:]))
        weber = grad / (_box(lum, 9, 9) + .05)
        cells = np.full((D.N_SECTORS, D.N_BANDS), np.nan)
        wcells = np.full((D.N_SECTORS, D.N_BANDS), np.nan)
        for s in range(D.N_SECTORS):
            cs = col_sector == s
            for b in range(D.N_BANDS):
                cells[s, b] = grad[np.ix_(row_band == b, cs)].mean()
                wcells[s, b] = weber[np.ix_(row_band == b, cs)].mean()
        med, mad = np.nanmedian(cells), 1.4826 * np.nanmedian(np.abs(cells - np.nanmedian(cells)))
        tag = str(bool(frames["seabed_in_camera"][i]))
        entry = out["by_tag"].setdefault(tag, {"frames": 0, "cell_q": [], "band_mean": [], "lum": [], "contrast": [],
                                              "rgb": [], "frame_median": [], "frame_mad": [], "weber_q": [],
                                              "weber_band_mean": [], "weber_event_rate": []})
        entry["frames"] += 1
        entry["cell_q"].append(np.nanquantile(cells, [.1, .5, .9, .99]))
        entry["band_mean"].append(np.nanmean(cells, 0))
        entry["lum"].append(lum.mean())
        entry["contrast"].append(lum.std())
        entry["rgb"].append(rgb)
        entry["frame_median"].append(med)
        entry["frame_mad"].append(mad)
        entry["weber_q"].append(np.nanquantile(wcells, [.1, .5, .9, .99]))
        entry["weber_band_mean"].append(np.nanmean(wcells, 0))
        entry["weber_event_rate"].append([np.nanmean(wcells > c) for c in (.02, .025, .03, .035, .04, .05)])
        for box in frames["fish_boxes"][i] or []:
            x0, x1 = box["x"] / 4, (box["x"] + box["w"]) / 4
            y0, y1 = box["y"] / 4, (box["y"] + box["h"]) / 4
            xs = (np.arange(D.CAMERA_SMALL[0]) + .5 >= x0) & (np.arange(D.CAMERA_SMALL[0]) + .5 <= x1)
            ys = (np.arange(D.CAMERA_SMALL[1]) + .5 >= y0) & (np.arange(D.CAMERA_SMALL[1]) + .5 <= y1)
            in_box = np.zeros_like(cells, bool)
            for s in set(col_sector[xs]) - {-1}:
                for b in set(row_band[ys]):
                    in_box[s, b] = True
            out["fish"]["box_cells"] += cells[in_box].tolist()
            out["fish"]["other_cells"] += cells[~in_box & ~np.isnan(cells)].tolist()[:20]
            out["fish"].setdefault("wbox", []).extend(wcells[in_box].tolist())
            out["fish"].setdefault("wother", []).extend(wcells[~in_box & ~np.isnan(wcells)].tolist()[:20])
        out["frames"] += 1
    for tag, entry in out["by_tag"].items():
        for key in list(entry):
            if key != "frames":
                entry[key] = np.nanmean(np.array(entry[key], float), 0).round(5).tolist()
    box, other = np.array(out["fish"]["box_cells"]), np.array(out["fish"]["other_cells"])
    wbox, wother = np.array(out["fish"].get("wbox", [])), np.array(out["fish"].get("wother", []))
    out["fish"] = {"box_cells": int(len(box)), "other_cells": int(len(other)),
                   "auroc_raw": _auroc(box, other) if len(box) and len(other) else None,
                   "auroc_weber": _auroc(wbox, wother) if len(wbox) and len(wother) else None,
                   "wbox_q": np.quantile(wbox, [.1, .5, .9]).round(4).tolist() if len(wbox) else None,
                   "wother_q": np.quantile(wother, [.1, .5, .9]).round(4).tolist() if len(wother) else None,
                   "box_q": np.quantile(box, [.1, .5, .9]).round(5).tolist() if len(box) else None,
                   "other_q": np.quantile(other, [.1, .5, .9]).round(5).tolist() if len(other) else None}
    return out


def _auroc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    values = np.r_[pos, neg]
    ranks = np.argsort(np.argsort(values, kind="mergesort"), kind="mergesort") + 1.
    # average ranks over ties
    order = np.argsort(values, kind="mergesort")
    sorted_values = values[order]
    start = 0
    for end in range(1, len(values) + 1):
        if end == len(values) or sorted_values[end] != sorted_values[start]:
            ranks[order[start:end]] = (start + 1 + end) / 2.
            start = end
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


# ----------------------------------------------------------------------------- 4. rotation and 5. translation

UNIFORM = np.arange(-64., 64.01, .25)


def _uniform_columns(image, beam_bearings, rows):
    sub = image[rows].astype(float)
    out = np.empty((sub.shape[0], len(UNIFORM)))
    for r in range(sub.shape[0]):
        out[r] = np.interp(UNIFORM, beam_bearings, sub[r])
    return out


def _shift(a, b, max_shift=32):
    """Bearing shift (degrees) that best aligns b onto a: b(theta) ~ a(theta - shift)."""
    a = a - a.mean(1, keepdims=True)
    b = b - b.mean(1, keepdims=True)
    scores = np.array([np.sum(a[:, max_shift:-max_shift] * np.roll(b, -k, 1)[:, max_shift:-max_shift])
                       for k in range(-max_shift, max_shift + 1)])
    norm = np.sqrt(np.sum(a[:, max_shift:-max_shift] ** 2) * np.sum(b[:, max_shift:-max_shift] ** 2)) + 1e-9
    k = int(np.argmax(scores))
    offset = 0.
    if 0 < k < len(scores) - 1:
        denom = scores[k - 1] - 2 * scores[k] + scores[k + 1]
        offset = .5 * (scores[k - 1] - scores[k + 1]) / denom if denom != 0 else 0.
    return (k - max_shift + offset) * .25, float(scores[k] / norm)


def rotation(dive, max_pairs=3000, window_s=1.0):
    raw = load_raw(dive, ["ping_id", "timestamp_utc", "n_ranges", "n_beams", "range_resolution_m", "oculus_message"])
    frames = load_frames(dive, ["timestamp_utc", "heading_deg", "sync_lag_s"])
    lag = float(np.median(frames["sync_lag_s"]))
    t_ping = seconds(raw["timestamp_utc"])
    t_cam = seconds(frames["timestamp_utc"]) - lag          # camera time on the sonar clock
    heading = np.unwrap(np.radians(np.array(frames["heading_deg"], float)))
    beam_bearings = bearings()
    step = max(1, len(t_ping) // max_pairs)
    shifts, strengths, times = [], [], []
    previous = None
    for i in range(0, len(t_ping), 1 if step == 1 else 1):
        if len(times) >= max_pairs * 2:
            break
        rows = (np.arange(raw["n_ranges"][i]) * raw["range_resolution_m"][i] > .5) & \
               (np.arange(raw["n_ranges"][i]) * raw["range_resolution_m"][i] < 6.)
        if rows.sum() < 10:
            previous = None
            continue
        image = D.decode_raw_ping(raw["oculus_message"][i], raw["n_ranges"][i], raw["n_beams"][i])
        current = _uniform_columns(_box(image.astype(float), 5, 1), beam_bearings, rows)
        current = current[::4]
        if previous is not None and previous[0].shape == current.shape and 0 < t_ping[i] - previous[1] < .2:
            s, strength = _shift(previous[0], current)
            shifts.append(s)
            strengths.append(strength)
            times.append(t_ping[i])
        previous = (current, t_ping[i])
    shifts, strengths, times = np.array(shifts), np.array(strengths), np.array(times)
    out = {"pairs": int(len(shifts)), "lag_s": lag, "shift_q": np.quantile(np.abs(shifts), [.5, .9, .99]).round(3).tolist(),
           "strength_q": np.quantile(strengths, [.1, .5, .9]).round(3).tolist(), "by_compass_lag": {}}
    edges = np.arange(times.min(), times.max(), window_s)
    for compass_lag in (0., .1, .2, .3, .4, .6):
        reg, comp = [], []
        for a in edges:
            sel = (times >= a) & (times < a + window_s) & (strengths > .5)
            if sel.sum() < 8:
                continue
            h0 = np.interp(a + compass_lag, t_cam, heading)
            h1 = np.interp(a + window_s + compass_lag, t_cam, heading)
            reg.append(shifts[sel].sum() * (np.sum((times >= a) & (times < a + window_s)) / sel.sum()))
            comp.append(-np.degrees(h1 - h0))
        reg, comp = np.array(reg), np.array(comp)
        if len(reg) > 5:
            out["by_compass_lag"][f"{compass_lag:.1f}"] = {
                "windows": int(len(reg)), "corr": float(np.corrcoef(reg, comp)[0, 1]),
                "median_abs_residual_deg": float(np.median(np.abs(reg - comp))),
                "q90_abs_residual_deg": float(np.quantile(np.abs(reg - comp), .9)),
                "median_abs_rotation_deg": float(np.median(np.abs(comp)))}
    return out


def _cartesian(image, resolution, beam_bearings, cell=.05, x_max=8., y_max=6.):
    xs = np.arange(cell / 2, x_max, cell)
    ys = np.arange(-y_max + cell / 2, y_max, cell)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    r = np.hypot(X, Y)
    theta = np.degrees(np.arctan2(Y, X))
    row = np.round(r / resolution).astype(int)
    col = np.round(np.interp(theta, beam_bearings, np.arange(len(beam_bearings)))).astype(int)
    ok = (row < image.shape[0]) & (theta >= beam_bearings[0]) & (theta <= beam_bearings[-1]) & (r > .5)
    out = np.zeros(X.shape)
    out[ok] = image[row[ok], col[ok]]
    return out, ok


def _rotate_cartesian(image, angle_deg, cell=.05, x_max=8., y_max=6.):
    xs = np.arange(cell / 2, x_max, cell)
    ys = np.arange(-y_max + cell / 2, y_max, cell)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    a = np.radians(angle_deg)
    Xs, Ys = np.cos(a) * X + np.sin(a) * Y, -np.sin(a) * X + np.cos(a) * Y
    i = np.round((Xs - cell / 2) / cell).astype(int)
    j = np.round((Ys + y_max - cell / 2) / cell).astype(int)
    ok = (i >= 0) & (i < len(xs)) & (j >= 0) & (j < len(ys))
    out = np.zeros_like(image)
    out[ok] = image[i[ok], j[ok]]
    return out


def _phase(a, b):
    """Translation (cells) of b relative to a by phase correlation, and the peak height."""
    A, B = np.fft.rfft2(a - a.mean()), np.fft.rfft2(b - b.mean())
    R = A * np.conj(B)
    R /= np.abs(R) + 1e-9
    corr = np.fft.irfft2(R, a.shape)
    k = np.unravel_index(np.argmax(corr), corr.shape)
    shift = [(k[d] if k[d] <= a.shape[d] // 2 else k[d] - a.shape[d]) for d in range(2)]
    return np.array(shift, float), float(corr[k])


def translation(dive, pairs=60, horizons=(1, 3, 15, 30, 60), cell=.05):
    raw = load_raw(dive, ["timestamp_utc", "n_ranges", "n_beams", "range_resolution_m", "oculus_message"])
    t = seconds(raw["timestamp_utc"])
    beam_bearings = bearings()
    out = {}
    starts = np.linspace(0, len(t) - max(horizons) - 1, pairs).astype(int)
    shapes = np.array(raw["n_ranges"])
    common = np.bincount(shapes).argmax()
    sample = [i for i in np.linspace(0, len(t) - 1, 80).astype(int) if shapes[i] == common]
    background = np.median([_cartesian(_box(D.decode_raw_ping(raw["oculus_message"][i], raw["n_ranges"][i]).astype(float), 3, 3),
                                       raw["range_resolution_m"][i], beam_bearings, cell)[0] for i in sample], 0)
    xs = np.arange(cell / 2, 8., cell)[:, None] * np.ones((1, len(np.arange(-6 + cell / 2, 6., cell))))
    ys = np.ones((len(np.arange(cell / 2, 8., cell)), 1)) * np.arange(-6 + cell / 2, 6., cell)[None, :]
    near = np.hypot(xs, ys) < 1.
    for h in horizons:
        moves, peaks, angles = [], [], []
        for i in starts:
            j = i + h
            if raw["n_ranges"][i] != raw["n_ranges"][j] or not (0 < t[j] - t[i] < h * .2):
                continue
            a, _ = _cartesian(_box(D.decode_raw_ping(raw["oculus_message"][i], raw["n_ranges"][i]).astype(float), 3, 3),
                              raw["range_resolution_m"][i], beam_bearings, cell)
            b, _ = _cartesian(_box(D.decode_raw_ping(raw["oculus_message"][j], raw["n_ranges"][j]).astype(float), 3, 3),
                              raw["range_resolution_m"][j], beam_bearings, cell)
            if raw["n_ranges"][i] == common:
                a, b = a - background, b - background
            a[near], b[near] = 0., 0.
            best = None
            for angle in np.arange(-12., 12.01, 1.):
                shift, peak = _phase(a, _rotate_cartesian(b, angle, cell))
                if best is None or peak > best[1]:
                    best = (shift, peak, angle)
            moves.append(np.hypot(*best[0]) * cell)
            peaks.append(best[1])
            angles.append(best[2])
        if moves:
            moves, peaks = np.array(moves), np.array(peaks)
            strong = peaks > np.median(peaks)
            out[str(h)] = {"pairs": int(len(moves)), "seconds_apart_median": float(np.median(np.diff(t)) * h),
                           "translation_m_q": np.quantile(moves, [.25, .5, .75, .9]).round(3).tolist(),
                           "translation_m_q_strong_peaks": np.quantile(moves[strong], [.25, .5, .75, .9]).round(3).tolist(),
                           "rotation_deg_q": np.quantile(np.abs(angles), [.5, .9]).round(2).tolist(),
                           "peak_q": np.quantile(peaks, [.1, .5, .9]).round(4).tolist()}
    return out


def diagnose(dive, parts=("decode", "sonar", "camera", "rotation", "translation")):
    out = {"dive": dive}
    if "decode" in parts:
        out["decode"] = decode_check(dive)
    if "sonar" in parts:
        out["sonar_background"] = sonar_background(dive)
    if "camera" in parts:
        out["camera_texture"] = camera_texture(dive)
    if "rotation" in parts:
        out["rotation"] = rotation(dive)
    if "translation" in parts:
        out["translation"] = translation(dive)
    if "candidates" in parts:
        out["sonar_candidates"] = sonar_candidates(dive)
    return json.loads(json.dumps(out, default=float))


# ----------------------------------------------------------------------------- 6. sonar candidates against the camera

def _spearman(a, b):
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    return float(np.corrcoef(ra, rb)[0, 1])


def sonar_candidates(dive, n=300):
    """Each candidate sonar event definition, scored by how its per-sector event count co-varies with the camera's
    lower-band texture in the same sector (matched frames) against shuffled frames (mismatched)."""
    frames = load_frames(dive, ["sonar_ping_id", "sonar", "camera", "sonar_gain_percent", "sonar_range_resolution_m",
                                "sonar_speed_of_sound_mps", "water_temperature_c", "depth_m", "seabed_in_sonar"])
    picks = np.linspace(0, len(frames["sonar_ping_id"]) - 1, min(n, len(frames["sonar_ping_id"]))).astype(int)
    beam_sector = D.beam_sector_index(bearings())
    col_sector, row_band = D.camera_column_sector(), D.camera_row_band()
    names = ("B2_p30_s53@8", "B2_p30_s53@10", "B5_3xp10_s53", "B5_4xp10_s53", "B6_abs45_s53", "B6_abs60_s53",
             "B1_row_median_s33@8")
    sonar_rows = {k: [] for k in names}
    camera_rows, tags, gains, floors = [], [], [], []
    for i in picks:
        image = png(frames["sonar"][i]["bytes"]).astype(float)
        scale = D.range_scale(frames["water_temperature_c"][i], frames["depth_m"][i], frames["sonar_speed_of_sound_mps"][i])
        row_bin = D.row_range_index(image.shape[0], frames["sonar_range_resolution_m"][i], scale)
        valid = row_bin >= 0
        sub = image[valid]
        p10, p30, p50 = np.percentile(sub, [10, 30, 50])
        s53, s33 = _box(sub, 5, 3), _box(sub, 3, 3)
        gain = frames["sonar_gain_percent"][i] / 100.
        rowmed = np.median(sub, 1, keepdims=True)
        rowmad = np.maximum(1.4826 * np.median(np.abs(sub - rowmed), 1, keepdims=True), 2.)
        maps = {"B2_p30_s53@8": (s53 - p30) / max((p50 - p10) / 1.28, 2.) > 8,
                "B2_p30_s53@10": (s53 - p30) / max((p50 - p10) / 1.28, 2.) > 10,
                "B5_3xp10_s53": s53 > 3 * max(p10, 3.),
                "B5_4xp10_s53": s53 > 4 * max(p10, 3.),
                "B6_abs45_s53": s53 > 45 * gain, "B6_abs60_s53": s53 > 60 * gain,
                "B1_row_median_s33@8": (s33 - rowmed) / rowmad > 8}
        for name, event in maps.items():
            full = np.zeros(image.shape)
            full[valid] = event
            pooled, observed = D.pool_cells(full, row_bin, beam_sector)
            sonar_rows[name].append(np.nansum(np.where(observed, pooled, 0), 1) / np.maximum(observed.sum(1), 1))
        lum, _ = camera_small(frames["camera"][i]["bytes"])
        smooth = _box(lum, 2, 2)
        grad = np.abs(np.diff(smooth, axis=1, append=smooth[:, -1:])) + np.abs(np.diff(smooth, axis=0, append=smooth[-1:]))
        weber = grad / (_box(lum, 9, 9) + .05)
        cam = np.array([weber[np.ix_(row_band >= 3, col_sector == s)].mean() for s in range(D.N_SECTORS)])
        camera_rows.append(cam)
        tags.append(bool(frames["seabed_in_sonar"][i]))
        gains.append(gain)
        floors.append([p10, p30, p50])
    camera_rows = np.array(camera_rows)
    order = np.roll(np.arange(len(picks)), len(picks) // 2)       # a fixed mismatch: the frame half a dive away
    out = {"frames": int(len(picks)), "seabed_in_sonar_share": float(np.mean(tags)), "candidates": {}}
    for name in names:
        rows = np.array(sonar_rows[name])
        matched = _spearman(rows.ravel(), camera_rows.ravel())
        mismatched = _spearman(rows[order].ravel(), camera_rows.ravel())
        tagged = np.array(tags)
        out["candidates"][name] = {"event_rate": float(rows.mean()),
                                   "event_rate_tagged": float(rows[tagged].mean()) if tagged.any() else None,
                                   "event_rate_untagged": float(rows[~tagged].mean()) if (~tagged).any() else None,
                                   "spearman_matched": matched, "spearman_mismatched": mismatched,
                                   "difference": matched - mismatched}
    out["floors_by_gain"] = {f"{g:.2f}": np.median([f for f, gg in zip(floors, gains) if gg == g], 0).round(1).tolist()
                             for g in sorted(set(gains))}
    return out
