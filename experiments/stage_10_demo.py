"""Stage 10: the demonstration's data, built on Modal after the confirmatory run (never on the Mac).

The sequences follow the rule the protocol fixed before the seal opened (PROTOCOL.md, "Demonstration"): among the
measured-sync test clips in the low-motion stratum,
  * camera_to_sonar: the clip with the largest camera->sonar gain (matched minus mismatched camera stream, sonar masked);
  * sonar_to_camera_exploratory: the clip with the largest sonar->camera gain (not validated for compact structure, D12);
  * failure_camera_to_sonar: the clip with the most negative camera->sonar gain.

For each, the integrated engine runs from the start of the clip's run to its end, exactly as in the confirmatory run,
and every ping and frame from 2 s before the clip records the belief's prediction before the observation (predicted
measurement events, not a generated image), the observation, the hypotheses (weights, lineage, provenance of every
geometric quantity) and one sampled imagination map. At each probe the matched and mismatched cross-modal predictions
are kept. Downsampled camera frames and sonar fans are written beside the data for display only.

After the report (DECISIONS.md D16 §1, post hoc) each recorded step also carries, for the five-panel page, only the
engine's own state: the evidence ledger's measured cells per sensor; the share of hypothesis weight whose structure
covers each cell (where the hypotheses agree, and where they disagree: unresolved); the leading hypotheses as drawable
structures (plane, compact objects with uncalibrated band intervals, unknown sectors) with weights and lineage; what
each predicts for both sensors given the evidence in memory; and the revision itself (weights before and after the
observation by hypothesis, births, prunings, each leading hypothesis's prediction of the incoming observation, and
the change in the leading structure). Nothing here feeds back into the belief.
"""
import base64
import io
import json
from pathlib import Path
import time

import numpy as np

from src import realsea_data as D
from src import realsea_world as W
import experiments.stage_10 as s10
import experiments.stage_10_confirm as confirm
import experiments.stage_10_eval as ev
import experiments.stage_10_fit as fit
import experiments.stage_10_run as run

DEMO = Path("/data/demo")
SOVIS = Path("/data/sovis/data")
CONTEXT_S = 2.0
CAMERA_WIDTH = 480
FAN_SIZE = (480, 236)
SELECTION = {
    "camera_to_sonar": (("full", "deliver_camera", "sonar", "all"), ("full", "deliver_camera_mismatched", "sonar", "all"),
                        "max"),
    "sonar_to_camera_exploratory": (("full", "deliver_sonar", "camera", "all"),
                                    ("full", "deliver_sonar_mismatched", "camera", "all"), "max"),
    "failure_camera_to_sonar": (("full", "deliver_camera", "sonar", "all"),
                                ("full", "deliver_camera_mismatched", "sonar", "all"), "min"),
}


def select(tag, sha256):
    """The pre-stated selection rule, on the confirmatory per-clip tables (unshifted runs)."""
    confirm.protocol(sha256)
    folder = run.RUNS / "confirmatory" / tag
    # the unshifted per-clip tables only: never the job reports stored beside them, nor the summary
    results = [json.loads(p.read_text()) for p in confirm.table_paths(folder) if "_+0_" in p.name]
    sums = run.clip_sums(results)
    motion = {}
    for res in results:
        motion.update(res["motion"])
    out = {}
    for label, (a, b, how) in SELECTION.items():
        gains = []
        for (dive, clip), cell in sorted(sums.items()):
            meta = motion.get(f"{dive}|{clip}")
            if (dive in D.SEALED_MEASURED and meta and meta["stratum"] == "low" and a in cell and b in cell
                    and cell[a][1] and cell[b][1]):
                gains.append((cell[a][0] / cell[a][1] - cell[b][0] / cell[b][1], dive, clip))
        if gains:
            gain, dive, clip = max(gains) if how == "max" else min(gains)
            out[label] = {"dive": dive, "clip": clip, "gain_bits_per_cell": gain, "candidates": len(gains)}
    return out


def _camera_images(dive, frame_ids, folder):
    import pyarrow.parquet as pq
    from PIL import Image
    wanted, names = set(frame_ids), {}
    for shard in sorted(SOVIS.glob(f"frames/*/{dive}-*.parquet")):
        table = pq.read_table(shard, columns=["frame_id", "camera"], filters=[("frame_id", "in", list(wanted))])
        for fid, cam in zip(table.column("frame_id").to_pylist(), table.column("camera").to_pylist()):
            image = Image.open(io.BytesIO(cam["bytes"])).convert("RGB")
            image = image.resize((CAMERA_WIDTH, int(round(CAMERA_WIDTH * image.height / image.width))))
            name = f"c_{len(names):05d}.jpg"
            image.save(folder / name, quality=72)
            names[fid] = name
    return names


BEARINGS_CSV = Path("/data/sovis/calibration/sonar_bearings.csv")


def _fan_px_per_m(bearings, max_range):
    """Pixels per metre of the fan rendering: the whole fan fits (the page overlays the model's grid with it)."""
    width, height = FAN_SIZE
    half = np.radians(float(np.abs(bearings).max()))
    return float(min((height - 10) / max_range, (width / 2 - 4) / (max_range * np.sin(half))))


def _fan(image, bearings, resolution, scale, max_range):
    """A Cartesian rendering of a polar ping (display only)."""
    width, height = FAN_SIZE
    px_per_m = _fan_px_per_m(bearings, max_range)
    xs = (np.arange(width) - width / 2) / px_per_m
    ys = (height - 1 - np.arange(height)) / px_per_m
    x, y = np.meshgrid(xs, ys)
    r = np.hypot(x, y)
    theta = np.degrees(np.arctan2(x, y))
    row = np.round(r / (resolution * scale)).astype(int)
    order = np.argsort(bearings)
    beam = order[np.clip(np.round(np.interp(theta, bearings[order], np.arange(len(bearings)))).astype(int), 0,
                         len(bearings) - 1)]
    ok = (row < image.shape[0]) & (r <= max_range) & (theta >= bearings.min()) & (theta <= bearings.max())
    out = np.zeros((height, width), np.uint8)
    out[ok] = image[row[ok], beam[ok]]
    return out


def _sonar_images(dive, ping_ids, folder, pings):
    import pyarrow.parquet as pq
    from PIL import Image
    bearings = D.read_bearings(BEARINGS_CSV.read_text(), 1)
    table = pq.read_table(SOVIS / "raw_pings" / f"{dive}.parquet",
                          columns=["ping_id", "n_ranges", "n_beams", "range_resolution_m", "oculus_message"],
                          filters=[("ping_id", "in", list(ping_ids))])
    index = {int(p): i for i, p in enumerate(pings["ping_id"])}
    names, max_range = {}, None
    rows = table.to_pydict()
    for k in range(len(rows["ping_id"])):
        i = index[int(rows["ping_id"][k])]
        image = D.decode_raw_ping(rows["oculus_message"][k], rows["n_ranges"][k], rows["n_beams"][k])
        scale = float(pings["range_scale"][i])
        max_range = max_range or float(min(image.shape[0] * rows["range_resolution_m"][k] * scale, 15.0))
        fan = _fan(image, bearings, rows["range_resolution_m"][k], scale, max_range)
        name = f"s_{len(names):05d}.png"
        Image.fromarray(fan).save(folder / name, optimize=True)
        names[int(rows["ping_id"][k])] = name
    return names, max_range


def _fan_scale(max_range):
    """The fan rendering's pixels per metre, for the page's grid overlay. None when no ping was rendered, or when the
    calibration file is not mounted (the unit tests stub the images)."""
    if not max_range or not BEARINGS_CSV.exists():
        return None
    return _fan_px_per_m(D.read_bearings(BEARINGS_CSV.read_text(), 1), max_range)


def _pack(prob):
    return np.round(np.asarray(prob, float) * 255).astype(int).tolist()


def _observation(dive, kind, index):
    if kind == "sonar":
        return dive.sonar_obs(index)
    e, cfg = dive.camera_obs(index)
    return e, np.ones_like(e, bool), cfg


def _bits(prob, e, o):
    """Mean log2 score per observed cell (the evaluation's measure, ev.Scores.add)."""
    p = np.clip(prob[o], 1e-6, 1 - 1e-6)
    return float(np.mean(np.where(e[o], np.log2(p), np.log2(1 - p)))) if len(p) else None


MEMORY_SUPPORT = 0.5          # decayed event count in a cell that counts as "returns in memory" (display only)


def _hyp_summary(model):
    """The engine's snapshot, with each object's range and elevation band marked by whether the evidence ledger holds
    returns of the sensor that measures it at that cell (sonar: range; camera: band); otherwise the quantity is
    inferred. Display labels only: nothing here feeds back into the belief."""
    snap = model.snapshot(top=5)
    s1, c1 = model.ledger.s1, model.ledger.c1
    for hyp in snap["hypotheses"]:
        for obj in hyp["objects"]:
            sector = W.sector_of(obj["bearing_deg"])
            logr = float(np.log(obj["range_m"]))
            in_grid = sector >= 0 and W.LOG_EDGES[0] <= logr <= W.LOG_EDGES[-1]    # range_bin clips, so test first
            k = W.range_bin(logr)
            lo, hi = obj["bands_uncalibrated"]
            start = max(int(np.floor(lo)), 0)
            stop = min(max(int(np.ceil(hi)), int(np.floor(lo)) + 1), W.B)
            in_image = sector >= 0 and stop > start          # the band interval overlaps the image's bands
            sonar = float(s1[sector, k]) if in_grid else 0.0
            camera = float(c1[sector, start:stop].max()) if in_image else 0.0
            obj["range_provenance"] = "sonar returns in memory" if sonar >= MEMORY_SUPPORT else "inferred"
            obj["band_provenance"] = ("camera events in memory" if camera >= MEMORY_SUPPORT
                                      else "inferred (uncalibrated beam geometry)" if in_image or sector < 0
                                      else "inferred, outside the camera image (uncalibrated beam geometry)")
    return {"hypotheses": snap["hypotheses"], "count": snap["count"], "unresolved": snap["unresolved"],
            "lineage": snap["lineage"]}


def _probe_maps(model, dive, future, t_probe, deliver, partner=None):
    """Predicted maps of the withheld sensor at its first observation after 0.5, 1 and 2 s, from a copy that receives
    only `deliver` (true or partner stream). As in ev.fork_probe: the partner stream covers the horizon plus the
    first-after slack, and the copy's vehicle pitch is held at its value at t_probe for every delivered and scored
    event."""
    fork = model.copy()
    held = dive.pitch_at(t_probe)
    other = "camera" if deliver == "sonar" else "sonar"
    items = [(t, dive, kind, index) for t, kind, index in future if t > t_probe and not (partner and kind == deliver)]
    if partner is not None:
        pdive, offset = partner
        items += [(t + offset, pdive, kind, index)
                  for t, kind, index in pdive.stream(t_probe - offset,
                                                     t_probe - offset + ev.PROBE_HORIZON_S + ev.FIRST_AFTER_SLACK_S)
                  if kind == deliver and t + offset > t_probe]
    items.sort(key=lambda x: (x[0], x[2]))
    out, wanted = [], list(ev.MASK_LENGTHS)
    for t, src, kind, index in items:
        if kind == deliver:
            ev._deliver(fork, src, kind, index, t, dive.heading_at(t), pitch=held)
            continue
        lengths = [length for length in wanted if t - t_probe > length]      # as in ev.fork_probe's first-after keys
        if not lengths:
            continue
        wanted = [length for length in wanted if length not in lengths]
        fork.advance(t, dive.heading_at(t))
        e, o, cfg = _observation(dive, kind, index)
        cfg = {**cfg, "pitch": held}
        prob = fork.predict(kind, cfg)
        if prob is not None:
            out.append({"after_s": lengths, "t": t, "sensor": other, "pred": _pack(prob), "obs": e.astype(int).tolist(),
                        "observed": o.astype(int).tolist(), "bits_per_cell": _bits(prob, e, o)})
    return out


STRUCTURE_TOP = 3            # hypotheses drawn as spatial structures (D16 section 1)
WEIGHT_TOP = 6               # hypotheses the revision panel tracks by weight
AGREE_LO, AGREE_HI = .2, .8  # display thresholds on the share of weight whose structure covers a cell
DIFF_MIN = 3                 # uint8 steps (about 0.012 in probability): a hypothesis's predicted cell "differs" from
                             # the leading hypothesis's (outlined on the page; counted by agreement())


def _u8(values):
    """Values in [0, 1] as base64 of row-major uint8 (display only)."""
    a = np.clip(np.round(np.asarray(values, float) * 255), 0, 255).astype(np.uint8)
    return base64.b64encode(a.tobytes()).decode("ascii")


def _bits_b64(mask):
    """A boolean map as base64 of its row-major bits (most significant bit first)."""
    return base64.b64encode(np.packbits(np.asarray(mask, bool).ravel()).tobytes()).decode("ascii")


def _band_elevation(band, cfg):
    """World elevation (degrees, up positive) of the ray through camera band coordinate `band` (0 = top of the
    image): the engine's assumed focal length and centre row, and the unlogged sonar mount taken as level, so it is
    uncalibrated (display only)."""
    relative = np.degrees(np.arctan((W.CY_ASSUMED - band * W.BAND_PX) / W.FY_ASSUMED))
    return float(relative + W.camera_elevation(cfg["tilt"], cfg["pitch"]))


def _height_m(range_m, band, cfg):
    """Height above the sonar (m) where the ray through `band` reaches horizontal distance range_m (uncalibrated)."""
    return float(W.SONAR_BELOW_CAMERA_M + range_m * np.tan(np.radians(_band_elevation(band, cfg))))


def _geometry(model):
    """The sensors' vertical geometry under the engine's current configuration (side view; uncalibrated)."""
    cfg = model.cfg
    return {"sonar_elevation_deg": float(W.sonar_elevation(cfg["pitch"])),
            "half_aperture_deg": float(W.half_aperture(cfg["mode"])),
            "camera_band_edges_deg": [_band_elevation(b, cfg) for b in range(W.B + 1)],
            "camera_above_sonar_m": float(W.SONAR_BELOW_CAMERA_M),
            "visibility_m": float(model.p["link"]["visibility_m"])}


def _provenance(model, theta, logr, b_lo, b_hi):
    """As _hyp_summary: whether the ledger holds returns of the sensor that measures each quantity at that cell."""
    s1, c1 = model.ledger.s1, model.ledger.c1
    sector = W.sector_of(theta)
    in_grid = sector >= 0 and W.LOG_EDGES[0] <= logr <= W.LOG_EDGES[-1]
    k = W.range_bin(logr)
    start = max(int(np.floor(b_lo)), 0)
    stop = min(max(int(np.ceil(b_hi)), int(np.floor(b_lo)) + 1), W.B)
    in_image = sector >= 0 and stop > start
    sonar = float(s1[sector, k]) if in_grid else 0.0
    camera = float(c1[sector, start:stop].max()) if in_image else 0.0
    return sonar >= MEMORY_SUPPORT, camera >= MEMORY_SUPPORT


def _label(h):
    """A short description of a hypothesis's structure."""
    parts = []
    if h.surf is not None:
        parts.append(f"plane {h.surf[0]:.2f} m below")
    for o in h.objs:
        parts.append(f"object {np.exp(o[1]):.1f} m at {o[0]:+.0f}\u00b0")
    unknown = int(h.unk.sum())
    if unknown:
        parts.append(f"{unknown} unknown sector{'s' if unknown > 1 else ''}")
    return ", ".join(parts) if parts else "no structure (background only)"


def _structure(model, h, weight):
    """One hypothesis as a drawable structure in the sensor-relative frame: the plane's footprint per sector (the cells
    its sonar prior marks), compact objects with their uncalibrated band interval and the heights it implies, unknown
    sectors, weight and lineage."""
    cfg = model.cfg
    out = {"hid": int(h.hid), "parent": int(h.parent), "op": h.op, "born": float(h.born),
           "led_since": None if h.led_since is None else float(h.led_since), "weight": float(weight),
           "label": _label(h), "surface": None, "objects": [], "unknown_sectors": np.flatnonzero(h.unk).tolist()}
    if h.surf is not None:
        alt, slope, lo, hi, extent, delta = (float(x) for x in h.surf)
        onset_log = W.surface_onset_log(alt, slope, cfg["pitch"], cfg["mode"])
        onset, end = [], []
        for s_ in range(W.S):
            ok = lo <= W.THETA[s_] <= hi and np.isfinite(onset_log[s_]) and onset_log[s_] < W.LOG_EDGES[-1]
            if ok:
                k0 = int(W.range_bin(onset_log[s_]))
                k1 = min(k0 + max(int(round(extent)), 1), W.R)
                onset.append(round(float(np.exp(W.LOG_EDGES[k0])), 3))
                end.append(round(float(np.exp(W.LOG_EDGES[k1])), 3))
            else:
                onset.append(None)
                end.append(None)
        out["surface"] = {"altitude_m": alt, "span_deg": [lo, hi], "extent_bins": extent, "band_deviation": delta,
                          "onset_m": onset, "end_m": end, "top_band": W.surface_band(h.surf, cfg, model.p["link"]),
                          "lowest_ray_depression_deg": float(W.lowest_depression(cfg["pitch"], cfg["mode"]))}
    for oid, o in zip(h.oid, h.objs):
        theta, logr, b_lo, b_hi, v_theta = (float(x) for x in o[:5])
        r = float(np.exp(logr))
        sonar, camera = _provenance(model, theta, logr, b_lo, b_hi)
        out["objects"].append({"id": int(oid), "bearing_deg": theta, "range_m": r, "bands": [b_lo, b_hi],
                               "heights_m": [_height_m(r, b_hi, cfg), _height_m(r, b_lo, cfg)],
                               "velocity_deg_s": v_theta, "range_measured": bool(sonar),
                               "band_measured": bool(camera)})
    return out


def _support(model, sensor):
    """Share of hypothesis weight whose structure covers each cell (its prior at the structure level): near 1 where the
    hypotheses agree there is structure, in between where they disagree (unresolved)."""
    w = model.weights()
    q_in = model.p["q_in"] if sensor == "sonar" else model.p["q_in_camera"]
    out = np.zeros((W.S, W.R if sensor == "sonar" else W.B))
    for h, wi in zip(model.hyps, w):
        out += wi * (model._prior(sensor, h, model.cfg) >= q_in - 1e-9)
    return np.clip(out, 0, 1)


def _world(model):
    """The internal world after an observation: measured evidence in memory per sensor (the ledger cells the engine
    treats as evidence, and the cells it has observed at all), and where the hypotheses agree or disagree."""
    out = {"geometry": _geometry(model)}
    for sensor in ("sonar", "camera"):
        evidence, known = model._evidence(sensor) if model.ledger.has(sensor) else (None, None)
        out[f"evidence_{sensor}"] = None if evidence is None else _bits_b64(evidence)
        out[f"memory_{sensor}"] = None if known is None else _bits_b64(known)
        out[f"support_{sensor}"] = _u8(_support(model, sensor)) if model.hyps else None
    return out


def _diff(before, after):
    """The change in the leading hypothesis's structure across one observation (text, display only)."""
    if before is None or after is None:
        return []
    out = []
    if before["hid"] != after["hid"]:
        out.append(f"the lead passed from hypothesis {before['hid']} to {after['hid']}")
    a, b = before["surface"], after["surface"]
    if (a is None) != (b is None):
        out.append("plane " + ("added" if b is not None else "removed"))
    elif a is not None and abs(a["altitude_m"] - b["altitude_m"]) >= .05:
        out.append(f"plane {a['altitude_m']:.2f} \u2192 {b['altitude_m']:.2f} m below the sonar")
    ao = {o["id"]: o for o in before["objects"]}
    bo = {o["id"]: o for o in after["objects"]}
    for i in sorted(bo.keys() - ao.keys()):
        out.append(f"object #{i} added at {bo[i]['bearing_deg']:+.0f}\u00b0, {bo[i]['range_m']:.1f} m")
    for i in sorted(ao.keys() - bo.keys()):
        out.append(f"object #{i} removed")
    for i in sorted(ao.keys() & bo.keys()):
        if abs(np.log(bo[i]["range_m"] / ao[i]["range_m"])) >= .1 or \
                abs(bo[i]["bearing_deg"] - ao[i]["bearing_deg"]) >= W.SECTOR_WIDTH:
            out.append(f"object #{i} moved to {bo[i]['bearing_deg']:+.0f}\u00b0, {bo[i]['range_m']:.1f} m")
    du = len(after["unknown_sectors"]) - len(before["unknown_sectors"])
    if du:
        out.append(f"unknown sectors {'+' if du > 0 else ''}{du}")
    return out


def _before(model, kind, e, o, cfg):
    """The belief just before an observation (after the advance): the leading hypotheses' weights, structures, and
    each one's prediction of the incoming observation with its score (bits per cell)."""
    w = model.weights()
    probs, _ = model.hypothesis_maps(kind, cfg)
    top = []
    for n, (h, wi) in enumerate(list(zip(model.hyps, w))[:WEIGHT_TOP]):
        entry = {"hid": int(h.hid), "weight": float(wi), "label": _label(h), "bits": _bits(probs[n], e, o)}
        if n < STRUCTURE_TOP:
            entry["pred"] = _u8(probs[n])
        top.append(entry)
    lead = _structure(model, model.hyps[0], w[0]) if model.hyps else None
    return {"ids": {int(h.hid) for h in model.hyps}, "top": top, "lead": lead, "pruned": model.pruned}


def _after(model, before, kind):
    """The revision across one observation, and the leading hypotheses afterwards with what each predicts next."""
    w = model.weights()
    ids = {int(h.hid) for h in model.hyps}
    sonar_maps, _ = model.hypothesis_maps("sonar")
    camera_maps, _ = model.hypothesis_maps("camera")
    top = []
    for n, (h, wi) in enumerate(list(zip(model.hyps, w))[:STRUCTURE_TOP]):
        entry = _structure(model, h, wi)
        entry["pred_sonar"], entry["pred_camera"] = _u8(sonar_maps[n]), _u8(camera_maps[n])
        top.append(entry)
    after = [{"hid": int(h.hid), "weight": float(wi), "label": _label(h), "born": int(h.hid) not in before["ids"]}
             for h, wi in list(zip(model.hyps, w))[:WEIGHT_TOP]]
    revision = {"sensor": kind, "before": before["top"], "after": after,
                "born": int(sum(i not in before["ids"] for i in ids)),
                "removed": int(model.pruned - before["pruned"]),
                "removed_from_top": [x["hid"] for x in before["top"] if x["hid"] not in ids],
                "lead_before": before["lead"], "lead_diff": _diff(before["lead"], top[0] if top else None)}
    return {"top": top, "revision": revision, "world": _world(model)}


def build(tag, sha256, label, dive, clip):
    """One demonstration sequence: per-event predictions, observations, hypotheses and probes, plus display images.
    The engine starts at the start of the clip's run, exactly as in the confirmatory run (ev.run_window)."""
    start = time.time()
    proto = confirm.protocol(sha256)
    confirm.check_models(proto)
    em_model = json.loads((fit.MODELS / "emissions_v2.json").read_text())
    params = run.engine_params(proto["structure_prior"])
    pool = [run.load_part(d, "all", "confirmatory", sha256) for d in confirm.GENERAL_TEST]
    target = next(x for x in pool if x.name == dive)
    mapping, _ = run.select_partners(pool, pool, seed=s10.PARTNER_SEED_10)
    partners = mapping[dive]
    window = None
    for r0, r1 in ev.runs(target.pings, target.frames):
        if r1 - r0 < ev.BURN_IN_S + ev.CLIP_S:
            continue
        for ca, cb in ev.clip_windows(r0, r1):
            if f"{ca:.2f}" == clip:
                window = (r0, r1, ca, cb)
    if window is None:
        raise ValueError(f"clip {clip} not found in {dive}")
    r0, r1, a, b = window
    model = run.factories(W.Emissions(em_model), em_model["persistence"], params, ["full"])["full"]()
    rng = np.random.default_rng(s10.DEMO_SEED_10)
    stream = target.stream(r0, r1)
    probes = [a + k * ev.PROBE_EVERY_S for k in range(int(round(ev.CLIP_S / ev.PROBE_EVERY_S)))]
    steps, probe_out, last_lineage = [], [], dict(model.lineage)
    for n, (t, kind, index) in enumerate(stream):
        if t > b:
            break
        while probes and probes[0] <= t:
            tp = probes.pop(0)
            future = [x for x in stream[n:] if x[0] <= tp + ev.PROBE_HORIZON_S + ev.FIRST_AFTER_SLACK_S]
            entry = {"t": tp}
            part = partners.get(("mismatched", round(tp, 2)))
            for deliver in ("camera", "sonar"):
                entry[f"deliver_{deliver}"] = _probe_maps(model, target, future, tp, deliver)
                if part is not None:
                    entry[f"deliver_{deliver}_mismatched"] = _probe_maps(model, target, future, tp, deliver,
                                                                         (pool[part[0]], part[1]))
            if part is not None:
                entry["partner"] = {"dive": pool[part[0]].name, "offset_s": part[1]}
            probe_out.append(entry)
        model.advance(t, target.heading_at(t))
        record = t >= a - CONTEXT_S
        e, o, cfg = _observation(target, kind, index)
        prob = sample = before = None
        if record and model.hyps:
            prob = model.predict(kind, cfg)
            sample = model.sample(kind, rng, cfg)
            before = _before(model, kind, e, o, cfg)
        if kind == "sonar":
            model.observe_sonar(e, o, cfg)
        else:
            model.observe_camera(e, cfg)
        if record:
            change = {k: model.lineage[k] - last_lineage[k] for k in model.lineage if model.lineage[k] != last_lineage[k]}
            steps.append({"t": t, "kind": kind, "index": int(index), "in_clip": bool(t >= a),
                          "pred": None if prob is None else _pack(prob), "obs": e.astype(int).tolist(),
                          "observed": o.astype(int).tolist() if kind == "sonar" else None,
                          "bits_per_cell": None if prob is None else _bits(prob, e, o),
                          "sample": None if sample is None else sample.astype(int).tolist(),
                          "lead_change": change, "heading_deg": target.heading_at(t), **_hyp_summary(model),
                          **(_after(model, before, kind) if before is not None else
                             {"top": None, "revision": None, "world": _world(model) if model.hyps else None})})
        last_lineage = dict(model.lineage)
    folder = DEMO / label
    folder.mkdir(parents=True, exist_ok=True)
    frame_ids = [str(target.frames["frame_id"][s["index"]]) for s in steps if s["kind"] == "camera"]
    ping_ids = [int(target.pings["ping_id"][s["index"]]) for s in steps if s["kind"] == "sonar"]
    camera_names = _camera_images(dive, frame_ids, folder)
    sonar_names, max_range = _sonar_images(dive, ping_ids, folder, target.pings)
    px_per_m = _fan_scale(max_range)
    for s in steps:
        if s["kind"] == "camera":
            s["image"] = camera_names.get(str(target.frames["frame_id"][s["index"]]))
        else:
            s["image"] = sonar_names.get(int(target.pings["ping_id"][s["index"]]))
    data = {"label": label, "dive": dive, "clip": clip, "clip_s": [a, b], "run_s": [r0, r1], "context_s": CONTEXT_S,
            "sync": "measured" if dive in D.SEALED_MEASURED else "assumed",
            "grid": {"sector_edges_deg": D.SECTOR_EDGES.tolist(), "range_edges_m": D.RANGE_EDGES.tolist(),
                     "bands": int(W.B)},
            "fan": {"size": list(FAN_SIZE), "max_range_m": max_range, "px_per_m": px_per_m}, "lens": D.LENS,
            "camera_sector_x": [float(D.bearing_to_camera_x(float(e))) for e in D.SECTOR_EDGES],
            "image_size": list(D.IMAGE_SIZE), "steps": steps,
            "probes": probe_out,
            "note": "predicted measurement events (per-cell event probabilities), not a generated image",
            "display": {"structure_top": STRUCTURE_TOP, "weight_top": WEIGHT_TOP, "agree": [AGREE_LO, AGREE_HI],
                        "diff_min": DIFF_MIN,
                        "encoding": "maps: base64 uint8 (value x 255), row-major sector x range or sector x band; "
                                    "masks: base64 bits, row-major, most significant bit first"},
            "protocol_sha256": sha256}
    (folder / "data.json").write_text(json.dumps(data))
    return {"label": label, "dive": dive, "clip": clip, "steps": len(steps), "probes": len(probe_out),
            "images": len(camera_names) + len(sonar_names), "seconds": time.time() - start,
            "bytes": int(sum(p.stat().st_size for p in folder.iterdir()))}


def agreement(data):
    """How often the leading hypotheses predict different events (D16, post hoc, read from a built sequence): the
    next ping and frame of #2 and #3 against #1's, and the three leading hypotheses' scores of each incoming
    observation. A cell differs when the uint8 predictions differ by at least DIFF_MIN."""
    out = {}
    for field in ("pred_sonar", "pred_camera"):
        pairs, identical, differing, cells = 0, 0, [], None
        for step in data["steps"]:
            top = step.get("top") or []
            if len(top) < 2:
                continue
            lead = np.frombuffer(base64.b64decode(top[0][field]), np.uint8).astype(int)
            cells = int(lead.size)
            for other in top[1:]:
                d = np.abs(np.frombuffer(base64.b64decode(other[field]), np.uint8).astype(int) - lead)
                pairs += 1
                identical += int(d.max() == 0)
                differing.append(int((d >= DIFF_MIN).sum()))
        out[field] = {"pairs": pairs, "cells": cells,
                      "identical_share": round(identical / pairs, 4) if pairs else None,
                      "share_with_a_differing_cell": round(float(np.mean(np.array(differing) > 0)), 4) if pairs else None,
                      "median_differing_cells": float(np.median(differing)) if pairs else None,
                      "max_differing_cells": int(max(differing)) if pairs else None}
    same = [max(x["bits"] for x in b[:3]) - min(x["bits"] for x in b[:3]) < 1e-9
            for b in (step["revision"]["before"] for step in data["steps"] if step.get("revision")) if len(b) >= 2]
    out["incoming_scores_identical_share"] = round(float(np.mean(same)), 4) if same else None
    out["incoming_steps"] = len(same)
    return out
