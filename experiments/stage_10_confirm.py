"""Stage 10: the confirmatory run on the sealed dives, its verification, and the fish checks (runs on Modal).

  * every confirmatory job checks the frozen protocol shipped with the code against the digest it is given, and the
    model files on the Volume against the digests the protocol records; sealed dives are read only through the
    partition guard, in confirmatory mode with that digest;
  * per-clip tables go to /data/runs/confirmatory/<tag>/ (never to the Mac), each with its job report beside it
    (<table>.report.json); jobs return timing and the partner summary only;
  * the summary applies the protocol's primaries, strata, effect floors and Stage 9's verdict rule (copied), after
    checking that the tables are exactly the expected jobs' and were all made under the frozen protocol;
  * the bootstrap draws come from one BOOTSTRAP_SEED_10 stream in a fixed order (BOOTSTRAP_ORDER; each contrast's
    per-dive intervals are drawn right after its pooled interval);
  * verification re-runs every job on fresh containers and compares the stored tables exactly;
  * the fish checks are descriptive: camera-versus-sonar bearing agreement and the predicted beam band on matched fish
    boxes, joined to pings by (session, sonar_ping_id), stratified by the camera-frame-to-ping gap.
"""
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from src import realsea_data as D
from src import realsea_world as W
import experiments.stage_10 as s10
import experiments.stage_10_eval as ev
import experiments.stage_10_fit as fit
import experiments.stage_10_run as run

PROTOCOL_IN_IMAGE = Path("/root/project/research/stage_10/protocol.json")
GENERAL_TEST = D.SEALED_MEASURED + D.SEALED_ASSUMED
DEFINED_SHARE = 0.99
REPLICATES = 2000
BOOTSTRAP_ORDER = ("primaries, each followed by its secondary strata", "secondaries (every other contrast; all, "
                   "measured, assumed)", "shares (all, measured)", "shift curve", "primaries by motion stratum (low, "
                   "high)", "primaries with run-level blocks")
NOT_VALIDATED = "exploratory: the camera events were not validated for compact structure"
P1_LABELS = {"positive": f"positive ({NOT_VALIDATED})", "negative": f"negative ({NOT_VALIDATED})"}


# ----------------------------------------------------------------------------- the frozen protocol

def protocol(sha256, path=None):
    """The frozen protocol shipped with the code; refuses a digest that does not match it."""
    raw = Path(PROTOCOL_IN_IMAGE if path is None else path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise PermissionError("the protocol shipped with the code does not match the digest given")
    return json.loads(raw)


ANALYSIS_CODE = ("src/realsea_data.py", "src/realsea_sonar.py", "src/realsea_camera.py", "src/realsea_world.py",
                 "experiments/stage_10.py", "experiments/stage_10_cache.py", "experiments/stage_10_eval.py",
                 "experiments/stage_10_fit.py", "experiments/stage_10_tune.py", "experiments/stage_10_run.py",
                 "experiments/stage_10_confirm.py")
PROJECT = Path("/root/project")


def check_models(proto, project=PROJECT):
    """The emission model and link on the Volume, and the analysis code in the image, are the ones the protocol
    froze (the launcher, experiments/stage_10_modal.py, is not pinned: the demo is added to it later)."""
    for name, digest in proto["model_files_sha256"].items():
        if s10.sha(fit.MODELS / name) != digest:
            raise PermissionError(f"/data/models/{name} differs from the frozen protocol's digest")
    for name, digest in proto["analysis_code_sha256"].items():
        if s10.sha(project / name) != digest:
            raise PermissionError(f"{name} differs from the frozen protocol's digest")


def verdict(entry, floor, labels, null=0.0):
    """Stage 9's verdict rule (experiments/stage_9_integrated.py, copied): a directional label needs an interval that
    excludes the null and an estimate at least the effect floor from it."""
    if entry["estimate"] is None or entry["low"] is None:
        return "undefined"
    if entry.get("bootstrap_replicates_defined", 0.) < DEFINED_SHARE:
        return f"undefined: fewer than {DEFINED_SHARE:.0%} of the bootstrap replicates are defined"
    if entry["high"] < null or entry["low"] > null:
        if abs(entry["estimate"] - null) < floor:
            return f"a difference smaller than the effect floor ({floor}) was detected"
        return labels["negative"] if entry["high"] < null else labels["positive"]
    return "no difference detected at this precision"


# ----------------------------------------------------------------------------- the confirmatory jobs

def _job(dive, chunk, n_chunks, shift, tag, sha256, folder_name):
    import experiments.stage_10_tune as tune
    start = time.time()
    proto = protocol(sha256)
    check_models(proto)
    em_model = json.loads((fit.MODELS / "emissions_v2.json").read_text())
    params = run.engine_params(proto["structure_prior"])
    if shift:
        target = run.load_part(dive, "all", "confirmatory", sha256, camera_shift_s=shift)
        pool, partners, names, plan, partner_summary = [target], None, list(run.SHIFT_PLAN), run.SHIFT_PLAN, None
    else:
        pool = [run.load_part(d, "all", "confirmatory", sha256) for d in GENERAL_TEST]
        target = next(x for x in pool if x.name == dive)
        mapping, partner_summary = run.select_partners(pool, pool, seed=s10.PARTNER_SEED_10)
        partners, names, plan = mapping[dive], list(run.PLAN), run.PLAN
    runs = [r for r in ev.runs(target.pings, target.frames) if r[1] - r[0] >= ev.BURN_IN_S + ev.CLIP_S]
    chosen = tune.run_chunks(runs, n_chunks)[chunk] if runs else []
    res = run.run_part(target, pool, partners, em_model, params, names, plan, runs=chosen)
    res["params"], res["protocol_sha256"] = params, sha256
    folder = run.RUNS / folder_name / tag
    folder.mkdir(parents=True, exist_ok=True)
    return folder / job_name(dive, chunk, shift), res, partner_summary, time.time() - start


def job_name(dive, chunk, shift):
    return f"{dive}_all_{shift:+g}_{chunk}.json"


def job_path(dive, chunk, shift, tag):
    return run.RUNS / "confirmatory" / tag / job_name(dive, chunk, shift)


def report_path(table_path):
    """The job report stored beside a per-clip table."""
    return table_path.with_name(table_path.stem + ".report.json")


def confirm_job(dive, chunk, n_chunks, shift, tag, sha256):
    """One confirmatory job, executed once: a job whose table already exists (an interrupted launch resumed) is not
    re-run and nothing is overwritten; its stored report is returned, partner summary included, after checking that
    the table was made under the same frozen protocol and has not changed since its report was written."""
    existing = job_path(dive, chunk, shift, tag)
    if existing.exists():
        digest = hashlib.sha256(existing.read_bytes()).hexdigest()
        if json.loads(existing.read_text()).get("protocol_sha256") != sha256:
            raise PermissionError(f"{existing.name} was made under another protocol")
        sidecar = report_path(existing)
        out = json.loads(sidecar.read_text()) if sidecar.exists() else \
            {"file": existing.name, "dive": dive, "shift": shift, "chunk": chunk, "report_missing": True}
        if out.get("sha256", digest) != digest:
            raise RuntimeError(f"{existing.name} changed after its report was written")
        out.update({"existing": True, "sha256": digest})
        return out
    path, res, partner_summary, seconds = _job(dive, chunk, n_chunks, shift, tag, sha256, "confirmatory")
    if path.exists():
        raise FileExistsError(f"{path} appeared during the job")
    path.write_text(json.dumps(res))
    out = {"file": path.name, "dive": dive, "shift": shift, "chunk": chunk, "runs": res["runs"],
           "recorded_seconds": res["recorded_seconds"], "seconds": seconds,
           "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "numerics": numerics()}
    if partner_summary is not None:
        out["partners"] = json.loads(json.dumps(partner_summary))
    report_path(path).write_text(json.dumps(out))
    return out


def numerics():
    """The container's CPU flags that matter for floating point and numpy's enabled SIMD features (recorded in job
    reports, never in the tables), so that a verification difference can be traced."""
    flags = []
    try:
        with open("/proc/cpuinfo") as handle:
            for line in handle:
                key, _, value = line.partition(":")
                if key.strip() == "flags":
                    flags = sorted(f for f in value.split() if f in ("avx", "avx2", "fma", "avx512f", "avx512bw"))
                    break
    except OSError:
        pass
    from numpy._core._multiarray_umath import __cpu_features__ as features
    return {"cpu_flags": flags, "numpy": np.__version__, "numpy_enabled": sorted(k for k, v in features.items() if v)}


def largest_difference(a, b):
    """(same structure, largest absolute difference between corresponding numbers) of two JSON values."""
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str) or isinstance(b, str):
        return a == b, 0.0
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return True, abs(float(a) - float(b))
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        worst, same = 0.0, True
        for x, y in zip(a, b):
            ok, d = largest_difference(x, y)
            same, worst = same and ok, max(worst, d)
        return same, worst
    if isinstance(a, dict) and isinstance(b, dict) and set(a) == set(b):
        return largest_difference([a[k] for k in sorted(a)], [b[k] for k in sorted(b)])
    return False, float("inf")


VERIFIED_FIELDS = ("tables", "calibration", "motion", "clip_runs", "camera_dropouts", "lineage", "created", "runs",
                   "recorded_seconds", "params", "protocol_sha256")


def verify_job(dive, chunk, n_chunks, shift, tag, sha256):
    """Re-run one confirmatory job on a fresh container and compare its tables (and its partner summary) with the
    stored ones exactly (the stored files are not touched)."""
    path, res, partner_summary, seconds = _job(dive, chunk, n_chunks, shift, tag, sha256, "confirmatory")
    stored = json.loads(path.read_text())
    fresh = json.loads(json.dumps(res))
    same = {k: stored.get(k) == fresh.get(k) for k in VERIFIED_FIELDS}
    sidecar = report_path(path)
    stored_report = json.loads(sidecar.read_text()) if sidecar.exists() else {}
    if partner_summary is not None:
        same["partners"] = stored_report.get("partners") == json.loads(json.dumps(partner_summary))
    out = {"file": path.name, "identical": all(same.values()), "fields": same, "seconds": seconds,
           "stored_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "numerics": numerics(),
           "stored_numerics": stored_report.get("numerics")}
    if not out["identical"]:                       # how large the difference is, field by field (reported, not used)
        out["differences"] = {k: dict(zip(("same_structure", "largest_abs"), largest_difference(stored.get(k),
                                                                                              fresh.get(k))))
                              for k in VERIFIED_FIELDS if not same[k]}
    return out


def summarize_by_sync(results):
    """Bits per cell by sync stratum (measured, assumed) for every condition, measure, sensor and horizon."""
    sums = run.clip_sums(results)
    table = {}
    for (dive, clip), cell in sums.items():
        scope = "sync_measured" if dive in D.SEALED_MEASURED else "sync_assumed"
        for key, (ll, n) in cell.items():
            entry = table.setdefault(scope + "|" + "|".join(key), [0.0, 0])
            entry[0] += ll
            entry[1] += n
    return {k: round(v[0] / v[1], 5) for k, v in sorted(table.items()) if v[1]}


def table_paths(folder):
    """The per-clip tables of a run folder (not the summary, not the job reports beside the tables)."""
    return [p for p in sorted(folder.glob("*.json")) if p.name != "summary.json" and not p.name.endswith(".report.json")]


def confirm_summary(tag, sha256, write=True, expected=None):
    """The confirmatory summary under the frozen protocol. `expected` lists the table names of every job the launcher
    planned: a folder holding any other set of tables is refused, as is a table made under another protocol."""
    proto = protocol(sha256)
    check_models(proto)
    folder = run.RUNS / "confirmatory" / tag
    paths = table_paths(folder)
    if expected is not None:
        found, wanted = {p.name for p in paths}, set(expected)
        if found != wanted:
            raise RuntimeError(f"the confirmatory tables are not the planned jobs': missing {sorted(wanted - found)[:5]}"
                               f", unexpected {sorted(found - wanted)[:5]}")
    results = [json.loads(p.read_text()) for p in paths]
    stale = [p.name for p, res in zip(paths, results) if res.get("protocol_sha256") != sha256]
    if stale:
        raise PermissionError(f"tables made under another protocol: {stale[:5]}")
    sums = run.clip_sums(results)
    rng = np.random.default_rng(s10.BOOTSTRAP_SEED_10)
    measured, assumed = set(D.SEALED_MEASURED), set(D.SEALED_ASSUMED)
    scopes = {"all": None, "measured": measured, "assumed": assumed}
    out = {"tag": tag, "protocol_sha256": sha256, "files": len(results), "bootstrap_order": list(BOOTSTRAP_ORDER),
           "primaries": {}, "primary_strata": {}, "secondaries": {}, "shares": {}, "shift_curve": {},
           "primary_motion_strata": {}, "primaries_run_bootstrap": {}}
    for p in proto["primaries"]:
        c = run.contrast(sums, tuple(p["a"]), tuple(p["b"]), rng, REPLICATES, dives=scopes[p["dives"]])
        c["verdict"] = verdict(c, p["floor"], p["labels"])
        c["dives_scope"] = p["dives"]
        out["primaries"][p["name"]] = c
        for scope in p["secondary_strata"]:
            s = run.contrast(sums, tuple(p["a"]), tuple(p["b"]), rng, REPLICATES, dives=scopes[scope])
            s["verdict"] = verdict(s, p["floor"], p["labels"])
            out["primary_strata"][f"{p['name']}|{scope}"] = s
    primary_pairs = {(tuple(p["a"]), tuple(p["b"])) for p in proto["primaries"]}
    for name, (a, b) in run.CONTRASTS.items():
        if (a, b) in primary_pairs:          # reported once, as a primary with its pre-registered strata
            continue
        labels = P1_LABELS if name.startswith("P1") else {"positive": "positive", "negative": "negative"}
        for scope in ("all", "measured", "assumed"):
            c = run.contrast(sums, a, b, rng, REPLICATES, dives=scopes[scope])
            c["verdict"] = verdict(c, proto["effect_floor_bits_per_cell"], labels)
            out["secondaries"][f"{name}|{scope}"] = c
    for name, (a, b) in run.SHARES.items():
        for scope in ("all", "measured"):
            out["shares"][f"{name}|{scope}"] = run.paired_share(sums, a, b, rng, REPLICATES, dives=scopes[scope])
    for shift in proto["offset_shifts_s"]:
        for sensor, other in (("sonar", "camera"), ("camera", "sonar")):
            for probe in ("forecast", f"deliver_{other}"):
                a = ("full", probe, sensor, "all")
                b = (run.shifted("full", shift), probe, sensor, "all")
                for scope in ("measured", "assumed"):
                    out["shift_curve"][f"{shift:+g}|{probe}|{sensor}|{scope}"] = run.contrast(
                        sums, b, a, rng, REPLICATES, dives=scopes[scope])
    # motion strata and run blocks come from the unshifted runs (the strata use the compass, which is never shifted)
    motion, blocks, dropouts = {}, {}, {}
    for res in results:
        if res.get("camera_shift_s"):
            continue
        for key, meta in res["motion"].items():
            dive, clip = key.split("|")
            motion[(dive, clip)] = meta["stratum"] if meta else "unknown"
        for key, t0 in res["clip_runs"].items():
            dive, clip = key.split("|")
            blocks[(dive, clip)] = t0
        agg = dropouts.setdefault(res["dive"], {"count": 0, "seconds": 0.0})
        agg["count"] += res["camera_dropouts"]["count"]
        agg["seconds"] += res["camera_dropouts"]["seconds"]
    for p in proto["primaries"]:              # secondary strata: D13 pools every motion stratum in the primaries
        for stratum in ("low", "high"):
            keep = {k for k, s in motion.items() if s == stratum}
            c = run.contrast(sums, tuple(p["a"]), tuple(p["b"]), rng, REPLICATES, dives=scopes[p["dives"]],
                             keep=keep)
            c["verdict"] = verdict(c, p["floor"], p["labels"])
            out["primary_motion_strata"][f"{p['name']}|{stratum}"] = c
    for p in proto["primaries"]:              # sensitivity: adjacent clips of a run share the engine's state
        c = run.contrast(sums, tuple(p["a"]), tuple(p["b"]), rng, REPLICATES, dives=scopes[p["dives"]],
                         block_of=blocks, per_dive=False)
        c["verdict"] = verdict(c, p["floor"], p["labels"])
        out["primaries_run_bootstrap"][p["name"]] = c
    out["clips_by_motion_stratum"] = {s: sum(1 for v in motion.values() if v == s) for s in ("low", "high", "unknown")}
    out["camera_dropouts"] = dropouts
    partner_reports = []
    for path in paths:
        sidecar = report_path(path)
        if sidecar.exists():
            rep = json.loads(sidecar.read_text())
            if "partners" in rep:
                partner_reports.append(rep["partners"])
    distinct = {json.dumps(x, sort_keys=True) for x in partner_reports}
    out["partners"] = partner_reports[0] if len(distinct) == 1 else None
    out["partner_reports"] = {"jobs": len(partner_reports), "identical": len(distinct) == 1}
    out["summary"] = run.summarize(results)
    out["by_sync"] = summarize_by_sync(results)
    lineage, created, seconds, recorded = {}, {}, {}, {}
    for res in results:
        key = run.shifted("all", res.get("camera_shift_s", 0.0))
        seconds[key] = seconds.get(key, 0.0) + res["seconds"]
        recorded[key] = recorded.get(key, 0.0) + res["recorded_seconds"]
        for source, target in ((res["lineage"], lineage), (res["created"], created)):
            for name, ops in source.items():
                agg = target.setdefault(run.shifted(name, res.get("camera_shift_s", 0.0)), {})
                for op, n in ops.items():
                    agg[op] = agg.get(op, 0) + n
    out["lineage"], out["created"] = lineage, created
    out["compute"] = {k: {"seconds": seconds[k], "recorded_seconds": recorded[k],
                          "per_recorded_second": seconds[k] / max(recorded[k], 1)} for k in seconds}
    out["clips_by_dive"] = {d: sum(1 for (dd, _) in sums if dd == d) for d in GENERAL_TEST}
    if write:
        (folder / "summary.json").write_text(json.dumps(out))
    return out


# ----------------------------------------------------------------------------- fish checks (descriptive)

GAP_STRATA = ((0.0, 0.1, "paired (<= 0.1 s)"), (0.1, 0.5, "near (0.1-0.5 s)"), (0.5, np.inf, "far (> 0.5 s)"))


def gap_stratum(gap):
    if gap is None or not np.isfinite(gap):
        return "ping not found"
    for lo, hi, label in GAP_STRATA:
        inside = (lo <= abs(gap) <= hi) if lo == 0.0 else (lo < abs(gap) <= hi)
        if inside:
            return label
    return GAP_STRATA[-1][2]


def fish_rows(dive, mode="development", sha256=None):
    """Matched fish boxes of a dive (camera box with a sonar box), joined to the raw pings by sonar_ping_id."""
    pings, frames, fish = ev.load(dive, mode, sha256)
    by_id = {int(p): i for i, p in enumerate(pings["ping_id"])}
    index = {str(f): j for j, f in enumerate(frames["frame_id"])}
    rows, camera_only = [], 0
    for frame_id, boxes in fish.items():
        j = index.get(str(frame_id))
        if j is None:
            continue
        for box in boxes:
            if box.get("sonar_ping_id") is None or box.get("sonar_bearing_min_deg") is None:
                camera_only += 1
                continue
            i = by_id.get(int(box["sonar_ping_id"]))
            gap = float(pings["t"][i] - frames["t_sonar_clock"][j]) if i is not None else float("nan")
            pitch = float(pings["pitch_deg"][i]) if i is not None and np.isfinite(pings["pitch_deg"][i]) else 0.0
            rows.append({"frame": str(frame_id), "track": str(box.get("track_id")), "t": float(frames["t_sonar_clock"][j]),
                         "x": float(box["x"]), "y": float(box["y"]), "w": float(box["w"]), "h": float(box["h"]),
                         "sonar_bearing": (float(box["sonar_bearing_min_deg"]), float(box["sonar_bearing_max_deg"])),
                         "sonar_range": (float(box["sonar_range_min_m"]), float(box["sonar_range_max_m"])),
                         "released_dt_s": float(box["sonar_ping_dt_s"]) if box.get("sonar_ping_dt_s") is not None
                         else float("nan"),
                         "gap_s": gap, "tilt": float(frames["tilt_deg"][j]), "pitch": pitch,
                         "mode": int(pings["mode"][i]) if i is not None else 1,
                         "d1_part": str(ev.d1_part(dive, np.array([frames["t_camera"][j]]))[0])})
    return rows, camera_only


def fish_measures(rows, lens):
    out = []
    for r in rows:
        cam = D.camera_x_to_bearing(np.array([r["x"], r["x"] + r["w"]]), lens)
        son = r["sonar_bearing"]
        r_mid = float(np.mean(r["sonar_range"]))
        top, bottom = W.beam_band(r_mid, r["tilt"], r["pitch"], r["mode"])
        b0, b1 = r["y"] / W.BAND_PX, (r["y"] + r["h"]) / W.BAND_PX
        centre = float(D.camera_x_to_bearing(np.array([r["x"] + r["w"] / 2]), lens)[0])   # as in the lens refit
        out.append({"track": r["track"], "stratum": gap_stratum(r["gap_s"]),
                    "bearing_residual_deg": centre - float(np.mean(son)),
                    "bearing_overlap": bool(min(cam.max(), max(son)) >= max(cam.min(), min(son))),
                    "band_centre_in_beam": bool(top <= (b0 + b1) / 2 <= bottom),
                    "band_overlaps_beam": bool(min(b1, bottom) >= max(b0, top)),
                    "range_m": r_mid})
    return out


def _describe(items):
    if not items:
        return {"boxes": 0}
    res = np.array([m["bearing_residual_deg"] for m in items])
    return {"boxes": len(items), "tracks": len({m["track"] for m in items}),
            "abs_bearing_residual_deg_quartiles": np.quantile(np.abs(res), [.25, .5, .75]).round(3).tolist(),
            "bearing_residual_deg_median": float(np.median(res)),
            "bearing_overlap_share": float(np.mean([m["bearing_overlap"] for m in items])),
            "band_centre_in_beam_share": float(np.mean([m["band_centre_in_beam"] for m in items])),
            "band_overlaps_beam_share": float(np.mean([m["band_overlaps_beam"] for m in items]))}


def fish_summary(rows, lenses):
    out = {"matched_boxes": len(rows), "gaps_s_quantiles": None, "by_lens": {}}
    gaps = np.array([r["gap_s"] for r in rows], float)
    released = np.array([r["released_dt_s"] for r in rows], float)
    if len(rows):
        good = np.isfinite(gaps)
        out["gaps_s_quantiles"] = np.quantile(gaps[good], [0, .1, .25, .5, .75, .9, 1]).round(3).tolist() \
            if good.any() else None
        both = good & np.isfinite(released)
        out["gap_minus_released_dt_s_max_abs"] = float(np.abs(gaps[both] - released[both]).max()) if both.any() else None
    for name, lens in lenses.items():
        measures = fish_measures(rows, lens)
        entry = {"all": _describe(measures)}
        for _, _, label in GAP_STRATA + ((None, None, "ping not found"),):
            entry[label] = _describe([m for m in measures if m["stratum"] == label])
        out["by_lens"][name] = entry
    return out


REFIT_PART = "heldout"        # D14: the D1 fitting part holds no camera-sonar matched box


def fish_development():
    """The fish-development dive (D1): the lens refit (its fitting part) and the descriptive checks by part."""
    rows, camera_only = fish_rows(ev.D1_DIVE)
    # The refit uses simultaneous correspondences only: boxes whose ping is within the pairing tolerance of the frame.
    # The fitting part holds no camera-sonar matched box (D14), so the refit uses the held-out part's, and the
    # held-out checks under the refit lens are in-sample. Either way the refit never sees the fish-test dive.
    simultaneous = lambda r: np.isfinite(r["gap_s"]) and abs(r["gap_s"]) <= 0.1
    usable = [r for r in rows if r["d1_part"] == REFIT_PART and simultaneous(r)]
    x = [r["x"] + r["w"] / 2 for r in usable]
    theta = [float(np.mean(r["sonar_bearing"])) for r in usable]
    refit = D.fit_lens(x, theta) if usable else None
    lenses = {"released": D.LENS}
    if refit:
        lenses["refit_D1"] = {k: refit[k] for k in ("hfov_deg", "cx", "k")}
    matched = {part: sum(1 for r in rows if r["d1_part"] == part) for part in ("fit", "guard", "heldout")}
    out = {"dive": ev.D1_DIVE, "camera_only_boxes": camera_only, "lens_refit": refit,
           "lens_refit_rows": {"part": REFIT_PART, "max_abs_gap_s": 0.1, "boxes": len(usable),
                               "matched_boxes_by_part": matched,
                               "in_sample": f"the {REFIT_PART} part's checks under refit_D1"},
           "parts": {part: fish_summary([r for r in rows if r["d1_part"] == part], lenses)
                     for part in ("fit", "heldout")}}
    return out


def fish_confirmatory(sha256):
    proto = protocol(sha256)
    check_models(proto)
    rows, camera_only = fish_rows(D.SEALED_FISH[0], "confirmatory", sha256)
    lenses = {"released": D.LENS, "refit_D1": {k: proto["lens_refit_D1"][k] for k in ("hfov_deg", "cx", "k")}}
    return {"dive": D.SEALED_FISH[0], "camera_only_boxes": camera_only, **fish_summary(rows, lenses)}
