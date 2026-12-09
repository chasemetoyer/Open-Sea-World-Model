"""Stage 10 on Modal: every data, feature, fitting, evaluation and demo step of the real-data prototype (SOVIS).

Cloud-only (the user's binding amendment of 2026-12-08). The dataset streams from Hugging Face straight into the Modal
Volume `open-sea-stage-10`, pinned at revision v1.0.0; the Hugging Face and torch caches live on the Volume too. Nothing
large ever reaches the Mac: each call returns only a small JSON summary, which the local entrypoint writes under
research/stage_10/ or results/stage_10/ and enters in the cost ledger (experiments/stage_10.py).

Local entrypoints use the standard library only (the Modal CLI's Python has no numpy). Usage, from the repository root:
  modal run experiments/stage_10_modal.py::probe
  modal run experiments/stage_10_modal.py::metadata
  modal run experiments/stage_10_modal.py::fetch --step dev
  modal run experiments/stage_10_modal.py::inspect
"""
import json
from pathlib import Path
import sys
import time

import modal

ROOT = Path(__file__).resolve().parents[1]
NAME = "open-sea-stage-10"
REPO = "weitung1121/SOVIS"
REVISION = "v1.0.0"
DATA = "/data"
SOVIS = f"{DATA}/sovis"
PROJECT = "/root/project"
CPU_SPEC = {"cpu": 2.0, "memory_gib": 8}
PINS = ["numpy==2.5.5", "pyarrow==26.0.1", "huggingface_hub==2.6.0", "pillow==13.0.0", "pyyaml==6.0.4"]  # probe, 12-08


def _own_files():
    files = sorted((ROOT / "src").glob("realsea_*.py")) + sorted((ROOT / "experiments").glob("stage_10*.py"))
    out = [(path, f"{PROJECT}/{path.parent.name}/{path.name}") for path in files]
    protocol = ROOT / "research" / "stage_10" / "protocol.json"       # the frozen protocol, once it exists
    if protocol.exists():
        out.append((protocol, f"{PROJECT}/research/stage_10/protocol.json"))
    return out


def _with_project(image):
    for local, remote in _own_files():
        image = image.add_local_file(local, remote)
    return image


cpu_image = _with_project(modal.Image.debian_slim(python_version="3.12")
                          .pip_install(*PINS)
                          .env({"HF_HOME": f"{DATA}/hf_cache", "HF_HUB_DISABLE_TELEMETRY": "1",
                                "TORCH_HOME": f"{DATA}/torch_cache",
                                # one BLAS thread, so no reduction depends on the cores a container sees (D14)
                                "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}))
volume = modal.Volume.from_name(NAME, create_if_missing=True)
app = modal.App(NAME, image=cpu_image)

if modal.is_local():
    sys.path.insert(0, str(ROOT))
    import experiments.stage_10 as s10      # standard library only


# ----------------------------------------------------------------------------- remote helpers

def _project():
    if PROJECT not in sys.path:
        sys.path.insert(0, PROJECT)


def _environment():
    import platform
    out = {"python": platform.python_version(), "platform": platform.platform(), "machine": platform.machine()}
    for module in ("numpy", "pyarrow", "huggingface_hub", "PIL", "yaml", "torch", "transformers"):
        try:
            out[module] = str(__import__(module).__version__)
        except Exception:                                  # not in this image
            out[module] = None
    import os
    out["cpu_count"] = os.cpu_count()
    return out


def _sha(path):
    import hashlib
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 22), b""):
            digest.update(block)
    return digest.hexdigest()


def _download(filename):
    from huggingface_hub import hf_hub_download
    path = hf_hub_download(REPO, filename, repo_type="dataset", revision=REVISION, local_dir=SOVIS)
    return Path(path)


# ----------------------------------------------------------------------------- remote functions

@app.function(cpu=CPU_SPEC["cpu"], memory=CPU_SPEC["memory_gib"] * 1024, timeout=600, max_containers=1)
def probe_remote():
    start = time.time()
    return {"environment": _environment(), "seconds": time.time() - start}


@app.function(cpu=CPU_SPEC["cpu"], memory=CPU_SPEC["memory_gib"] * 1024, timeout=1200, max_containers=1,
              volumes={DATA: volume})
def metadata_remote():
    """The dataset's revision, its full file list with sizes, and the small metadata files (calibration, sessions,
    highlights, the card). No sensor data are read."""
    start = time.time()
    from huggingface_hub import HfApi
    import pyarrow.parquet as pq
    api = HfApi()
    info = api.dataset_info(REPO, revision=REVISION, files_metadata=True)
    files = sorted(({"path": s.rfilename, "size": s.size, "lfs_sha256": (s.lfs.sha256 if s.lfs else None)}
                    for s in info.siblings), key=lambda f: f["path"])
    wanted = [f["path"] for f in files if f["path"].startswith("calibration/") or f["path"] in
              ("README.md", "data/sessions.parquet", "data/highlights.parquet", "LICENSE", "CITATION.cff")]
    out = {"repo": REPO, "revision": REVISION, "commit": info.sha, "files": files, "metadata": {}}
    for name in wanted:
        path = _download(name)
        entry = {"bytes": path.stat().st_size, "sha256": _sha(path)}
        if name.endswith(".parquet"):
            table = pq.read_table(path)
            entry["schema"] = [f"{field.name}: {field.type}" for field in table.schema]
            entry["rows"] = table.to_pylist()
        elif path.stat().st_size < 400_000:
            entry["text"] = path.read_text(errors="replace")
        out["metadata"][name] = entry
    volume.commit()
    out["environment"] = _environment()
    out["seconds"] = time.time() - start
    return json.loads(json.dumps(out, default=str))


DEVELOPMENT_DIVES = ("2024-07-09_15-09-42", "2024-07-09_15-22-33", "2024-07-09_15-37-26", "2024-07-09_15-51-01",
                     "2024-07-10_13-33-22", "2024-07-09_17-01-17", "2024-07-09_17-34-05", "2024-07-10_10-52-25",
                     "2024-07-09_16-27-15", "2024-07-09_17-04-02")   # mirror of realsea_data.DEVELOPMENT (checked)
DEV_STEP_1 = {"dives": ("2024-07-09_16-27-15", "2024-07-09_15-51-01", "2024-07-09_17-01-17"),
              "extra": ("data/fish/train.parquet",)}


def _files_index():
    meta = json.loads((Path(DATA) / "sovis_metadata.json").read_text())
    return meta, {f["path"]: f for f in meta["files"]}


@app.function(cpu=CPU_SPEC["cpu"], memory=CPU_SPEC["memory_gib"] * 1024, timeout=3600, max_containers=1,
              volumes={DATA: volume})
def fetch_remote(paths, mode="development", protocol_sha256=None, metadata=None):
    """Download repository files into the Volume (pinned revision), after the partition guard, and check each file's
    SHA-256 against the repository's LFS digest. The fish files are opened to confirm the dives they hold."""
    start = time.time()
    _project()
    from concurrent.futures import ThreadPoolExecutor
    from src import realsea_data as D
    if metadata is not None:
        (Path(DATA) / "sovis_metadata.json").write_text(json.dumps(metadata))
    meta, index = _files_index()
    for path in paths:
        D.check_access(D.file_sessions(path), mode, protocol_sha256)

    def one(path):
        local = _download(path)
        digest = _sha(local)
        expected = index[path]["lfs_sha256"]
        if expected and digest != expected:
            local.unlink()
            raise RuntimeError(f"digest mismatch for {path}")
        return path, {"bytes": local.stat().st_size, "sha256": digest, "lfs_match": bool(expected)}

    with ThreadPoolExecutor(6) as pool:
        out = dict(pool.map(one, paths))
    import pyarrow.parquet as pq
    for path in paths:
        if path in D.FISH_FILES:
            found = set(pq.read_table(Path(SOVIS) / path, columns=["session"]).column("session").to_pylist())
            if found != set(D.FISH_FILES[path]):
                (Path(SOVIS) / path).unlink()
                raise RuntimeError(f"{path} holds dives {sorted(found)}, not {D.FISH_FILES[path]}")
    volume.commit()
    return {"files": out, "commit": meta["commit"], "seconds": time.time() - start}


IMAGE_COLUMNS = ("camera", "sonar")


@app.function(cpu=4.0, memory=16 * 1024, timeout=3600, max_containers=1, volumes={DATA: volume})
def inspect_remote(dives):
    """Schemas and summary statistics of the downloaded development dives (no image is returned)."""
    start = time.time()
    _project()
    import io
    import numpy as np
    import pyarrow.parquet as pq
    from PIL import Image
    from src import realsea_data as D
    D.check_access(dives, "development")
    root = Path(SOVIS) / "data"
    out = {"dives": {}}
    for dive in dives:
        shards = sorted((root / "frames").glob(f"*/{dive}-*.parquet"))
        schema = pq.read_schema(shards[0])
        columns = [name for name in schema.names if name not in IMAGE_COLUMNS]
        table = pq.read_table(shards, columns=columns) if len(shards) > 1 else pq.read_table(shards[0], columns=columns)
        frames = table.to_pydict()
        n = len(frames["frame_id"])
        heading = np.array(frames["heading_deg"], float)
        times = np.array([np.datetime64(str(t).replace("+00:00", "")) for t in frames["timestamp_utc"]], "datetime64[ns]")
        dt = np.diff(times).astype(float) / 1e9
        dh = (np.diff(heading) + 180) % 360 - 180
        rate = np.abs(dh[dt > 0] / dt[dt > 0])
        pings = np.array(frames["sonar_ping_id"])
        summary = {"frames": n, "segments": len(set(frames["segment"])), "unique_pings": int(len(set(pings.tolist()))),
                   "sonar_repeat": int(np.sum(frames["sonar_repeat"])),
                   "sonar_dt_s_q": np.quantile(np.array(frames["sonar_dt_s"], float), [0, .05, .5, .95, 1]).round(3).tolist(),
                   "sync_lag_s": sorted(set(np.round(np.array(frames["sync_lag_s"], float), 3).tolist())),
                   "sync_quality": sorted(set(frames["sync_quality"])),
                   "gain": sorted(set(np.round(np.array(frames["sonar_gain_percent"], float), 1).tolist())),
                   "max_range_m": sorted(set(np.round(np.array(frames["sonar_max_range_m"], float), 2).tolist()))[:20],
                   "range_resolution_m": sorted(set(np.round(np.array(frames["sonar_range_resolution_m"], float), 5).tolist()))[:20],
                   "n_ranges": sorted(set(frames["sonar_n_ranges"]))[:20],
                   "modes": {str(m): int(np.sum(np.array(frames["sonar_mode"]) == m)) for m in set(frames["sonar_mode"])},
                   "tilt_deg": [float(np.min(frames["camera_tilt_deg"])), float(np.max(frames["camera_tilt_deg"]))],
                   "depth_m_q": np.quantile(np.array(frames["depth_m"], float), [0, .5, 1]).round(2).tolist(),
                   "frame_dt_s_q": np.quantile(dt, [0, .05, .5, .95, 1]).round(3).tolist(),
                   "turn_rate_deg_s_q": np.quantile(rate, [.5, .75, .9, .99]).round(2).tolist(),
                   "seabed_in_camera": int(np.sum(frames["seabed_in_camera"])),
                   "seabed_in_sonar": int(np.sum(frames["seabed_in_sonar"])),
                   "fish_frames": int(sum(1 for b in frames["fish_boxes"] if b))}
        if dive == dives[0]:
            out["frames_schema"] = [f"{f.name}: {f.type}" for f in schema]
            row = pq.read_table(shards[0], columns=list(IMAGE_COLUMNS)).slice(0, 1).to_pylist()[0]
            cam = np.array(Image.open(io.BytesIO(row["camera"]["bytes"])))
            son = np.array(Image.open(io.BytesIO(row["sonar"]["bytes"])))
            out["image_check"] = {"camera_shape": list(cam.shape), "camera_dtype": str(cam.dtype),
                                  "sonar_shape": list(son.shape), "sonar_dtype": str(son.dtype),
                                  "sonar_mean": float(son.mean()), "sonar_q99": float(np.quantile(son, .99)),
                                  "image_struct_keys": sorted(row["camera"].keys())}
            out["first_row"] = {k: (str(v) if not isinstance(v, (int, float, bool, type(None))) else v)
                                for k, v in pq.read_table(shards[0], columns=columns).slice(0, 1).to_pylist()[0].items()}
        raw = root / "raw_pings" / f"{dive}.parquet"
        if raw.exists():
            rschema = pq.read_schema(raw)
            rcols = [c for c in rschema.names if c not in ("oculus_message",)]
            r = pq.read_table(raw, columns=rcols).to_pydict()
            ids = np.array(r[rcols[0]]) if "ping_id" not in r else np.array(r["ping_id"])
            summary["raw"] = {"pings": len(ids), "unique_ids": int(len(set(ids.tolist()))),
                              "frame_pings_in_raw": float(np.mean(np.isin(pings, ids)))}
            for key in ("pitch_deg", "roll_deg", "gamma", "gain_percent", "range_m", "frequency_hz", "ping_rate"):
                if key in r:
                    values = np.array([v for v in r[key] if v is not None], float)
                    summary["raw"][key + "_q"] = np.quantile(values, [0, .05, .5, .95, 1]).round(3).tolist()
            if dive == dives[0]:
                out["raw_schema"] = [f"{f.name}: {f.type}" for f in rschema]
                out["raw_first_row"] = {k: (str(v)[:80]) for k, v in pq.read_table(raw, columns=rcols).slice(0, 1).to_pylist()[0].items()}
        out["dives"][dive] = summary
    fish = root / "fish" / "train.parquet"
    if fish.exists():
        boxes = [b for row in pq.read_table(fish, columns=["fish_boxes"]).column("fish_boxes").to_pylist() for b in (row or [])]
        dts = np.array([b["sonar_ping_dt_s"] for b in boxes if b.get("sonar_ping_dt_s") is not None], float)
        out["fish_train"] = {"boxes": len(boxes), "matched": int(np.sum([b.get("sonar_bearing_min_deg") is not None for b in boxes])),
                             "tracks": len(set(b["track_id"] for b in boxes)),
                             "sonar_ping_dt_s_q": np.quantile(dts, [0, .05, .25, .5, .75, .95, 1]).round(3).tolist() if len(dts) else None,
                             "within_0.2s": float(np.mean(np.abs(dts) <= .2)) if len(dts) else None,
                             "box_keys": sorted(boxes[0].keys()) if boxes else None}
    out["seconds"] = time.time() - start
    return json.loads(json.dumps(out, default=str))


@app.function(cpu=2.0, memory=16 * 1024, timeout=3600, max_containers=10, volumes={DATA: volume})
def diagnose_remote(dive, parts):
    start = time.time()
    _project()
    import experiments.stage_10_dev as dev
    out = dev.diagnose(dive, tuple(parts))
    out["seconds"] = time.time() - start
    return out


@app.function(cpu=2.0, memory=16 * 1024, timeout=7200, max_containers=10, volumes={DATA: volume})
def cache_remote(dive, mode="development", protocol_sha256=None):
    _project()
    import experiments.stage_10_cache as cache
    volume.reload()
    summary = cache.build(dive, mode, protocol_sha256)
    volume.commit()
    return summary


@app.function(cpu=2.0, memory=8 * 1024, timeout=1800, max_containers=10, volumes={DATA: volume})
def check_remote(dive):
    """Sync convention, duplicates, segments, clip counts and (for the fish-development dive) the D1 parts."""
    start = time.time()
    _project()
    import experiments.stage_10_eval as ev
    out = ev.check(dive)
    out["seconds"] = time.time() - start
    return json.loads(json.dumps(out, default=str))


@app.function(cpu=4.0, memory=16 * 1024, timeout=3600, max_containers=1, volumes={DATA: volume})
def fit_remote(version="v2"):
    """Fit the emissions (v1: A1/C1; v2: A2/C2, DECISIONS.md D11), persistence flips and evidence tempering (training
    dives + the D1 fitting part); check on held-out development data. The model stays on the Volume; only its digest
    and summaries are returned."""
    _project()
    import experiments.stage_10_fit as fit
    volume.reload()
    summary = fit.fit(version=version)
    volume.commit()
    return json.loads(json.dumps(summary, default=float))


@app.function(cpu=4.0, memory=16 * 1024, timeout=3600, max_containers=1, volumes={DATA: volume})
def emission_models_remote():
    """Fit the K = 2 and K = 3 rate-class variants (with transition autocorrelations) on the fitting data."""
    start = time.time()
    _project()
    import experiments.stage_10_emission_dev as dev
    import experiments.stage_10_fit as fit
    volume.reload()
    fit_dives = [(d, "all") for d in fit.D.TRAINING] + [(fit.ev.D1_DIVE, "fit")]
    models = dev.build_models(fit_dives)
    (Path(DATA) / "models").mkdir(exist_ok=True)
    (Path(DATA) / "models" / "variants_dev.json").write_text(json.dumps(dev.to_payload(models)))
    volume.commit()
    return {"summary": dev.summarize_model(models), "fit_dives": fit_dives, "seconds": time.time() - start}


@app.function(cpu=2.0, memory=8 * 1024, timeout=3600, max_containers=10, volumes={DATA: volume})
def emission_diag_remote(dive, part):
    _project()
    import experiments.stage_10_emission_dev as dev
    volume.reload()
    return dev.diagnose(dive, part)


@app.function(cpu=4.0, memory=16 * 1024, timeout=3600, max_containers=1, volumes={DATA: volume})
def tune_remote():
    """DECISIONS.md D12 on fitting data: the camera-event validity gate, the cross-modal link fit (written to the
    Volume), motion-stratum values and an engine profile."""
    _project()
    import experiments.stage_10_tune as tune
    volume.reload()
    out = tune.run_tune()
    volume.commit()
    return json.loads(json.dumps(out, default=float))


@app.function(cpu=1.0, memory=6 * 1024, timeout=7200, max_containers=20, volumes={DATA: volume})
def sweep_remote(dive, part, chunk, n_chunks, setting_index):
    """One chunk of the D12 structure-prior sweep (fitting data only); returns summed scores only."""
    _project()
    import experiments.stage_10_tune as tune
    volume.reload()
    return json.loads(json.dumps(tune.sweep_job(dive, part, chunk, n_chunks, setting_index), default=float))


@app.function(cpu=1.0, memory=6 * 1024, timeout=10800, max_containers=20, volumes={DATA: volume})
def pilot_remote(dive, part, chunk, n_chunks, shift, tag, prior):
    """One chunk of the development pilot (validation dive and D1 held-out part, everything fixed)."""
    _project()
    import experiments.stage_10_run as run
    volume.reload()
    out = run.pilot_job(dive, part, chunk, n_chunks, shift, tag, prior)
    volume.commit()
    return json.loads(json.dumps(out, default=float))


@app.function(cpu=2.0, memory=8 * 1024, timeout=3600, max_containers=1, volumes={DATA: volume})
def pilot_summary_remote(tag):
    start = time.time()
    _project()
    import experiments.stage_10_run as run
    volume.reload()
    out = run.pilot_summary(tag)
    volume.commit()
    out["seconds"] = time.time() - start
    return json.loads(json.dumps(out, default=float))


@app.function(cpu=1.0, memory=4 * 1024, timeout=1800, max_containers=1, volumes={DATA: volume})
def fish_dev_remote():
    """The fish-development dive's descriptive fish checks and the lens refit (development data)."""
    start = time.time()
    _project()
    import experiments.stage_10_confirm as confirm
    volume.reload()
    out = confirm.fish_development()
    out["seconds"] = time.time() - start
    return json.loads(json.dumps(out, default=float))


@app.function(cpu=2.0, memory=16 * 1024, timeout=7200, max_containers=7, volumes={DATA: volume})
def sealed_cache_remote(dive, sha256):
    """Build a sealed dive's cache (confirmatory mode, under the frozen protocol's digest). Returns counts, durations
    and digests only: no statistic of the sensor data."""
    start = time.time()
    _project()
    import experiments.stage_10_cache as cache
    import experiments.stage_10_confirm as confirm
    import experiments.stage_10_eval as ev
    volume.reload()
    confirm.check_models(confirm.protocol(sha256))       # the frozen model files and analysis code, ingest included
    summary = cache.build(dive, "confirmatory", sha256)
    pings, frames, _ = ev.load(dive, "confirmatory", sha256)
    runs = [r for r in ev.runs(pings, frames) if r[1] - r[0] >= ev.BURN_IN_S + ev.CLIP_S]
    volume.commit()
    keep = ("dive", "role", "pings", "unique_ping_ids", "file_order_sorted", "repeated_rows_dropped",
            "duplicate_ping_images", "frames", "frames_with_ping_in_raw", "frames_sonar_repeat", "unique_paired_pings",
            "segments", "fish_frames", "bytes")
    out = {k: summary[k] for k in keep}
    out.update({"scored_runs": len(runs), "run_seconds": float(sum(b - a for a, b in runs)),
                "sync_quality": sorted({str(q) for q in frames["sync_quality"]}), "seconds": time.time() - start})
    return json.loads(json.dumps(out, default=float))


@app.function(cpu=1.0, memory=6 * 1024, timeout=86400, max_containers=20, volumes={DATA: volume})   # a run is never split
def confirm_remote(dive, chunk, n_chunks, shift, tag, sha256):
    _project()
    import experiments.stage_10_confirm as confirm
    volume.reload()
    out = confirm.confirm_job(dive, chunk, n_chunks, shift, tag, sha256)
    volume.commit()
    out.setdefault("seconds", 0.0)
    return json.loads(json.dumps(out, default=float))


@app.function(cpu=1.0, memory=6 * 1024, timeout=86400, max_containers=20, volumes={DATA: volume})   # a run is never split
def verify_remote(dive, chunk, n_chunks, shift, tag, sha256):
    _project()
    import experiments.stage_10_confirm as confirm
    volume.reload()
    return json.loads(json.dumps(confirm.verify_job(dive, chunk, n_chunks, shift, tag, sha256), default=float))


@app.function(cpu=2.0, memory=8 * 1024, timeout=3600, max_containers=1, volumes={DATA: volume})
def confirm_summary_remote(tag, sha256, write=True, expected=None):
    start = time.time()
    _project()
    import experiments.stage_10_confirm as confirm
    volume.reload()
    out = confirm.confirm_summary(tag, sha256, write=write, expected=expected)
    if write:
        volume.commit()
    out["seconds"] = time.time() - start
    return json.loads(json.dumps(out, default=float))


@app.function(cpu=1.0, memory=4 * 1024, timeout=1800, max_containers=1, volumes={DATA: volume})
def fish_confirm_remote(sha256):
    start = time.time()
    _project()
    import experiments.stage_10_confirm as confirm
    volume.reload()
    out = confirm.fish_confirmatory(sha256)
    out["seconds"] = time.time() - start
    return json.loads(json.dumps(out, default=float))


@app.function(cpu=0.5, memory=1024, timeout=600, max_containers=1, volumes={DATA: volume})
def model_digests_remote():
    """SHA-256 and size of every fitted model file on the Volume (for the protocol; the files stay on the Volume)."""
    start = time.time()
    volume.reload()
    out = {path.name: {"sha256": _sha(path), "bytes": path.stat().st_size}
           for path in sorted(Path(f"{DATA}/models").glob("*")) if path.is_file()}
    return {"models": out, "seconds": time.time() - start}


@app.function(cpu=2.0, memory=4 * 1024, timeout=1200, max_containers=1, volumes={DATA: volume})
def order_check_remote(dives):
    """Development dives only: whether each raw_pings file is in time order and its ping IDs are unique (two columns
    are read; no image). The development caches marked duplicate images in file order (DECISIONS.md D14)."""
    start = time.time()
    _project()
    import numpy as np
    import pyarrow.parquet as pq
    from src import realsea_data as D
    D.check_access(dives, "development")
    out = {}
    for dive in dives:
        table = pq.read_table(Path(SOVIS) / "data" / "raw_pings" / f"{dive}.parquet",
                              columns=["ping_id", "timestamp_utc"])
        ids = np.array(table.column("ping_id").to_pylist())
        t = np.array([v.timestamp() for v in table.column("timestamp_utc").to_pylist()])
        by_time = ids[np.argsort(t, kind="stable")]
        out[dive] = {"rows": int(len(ids)), "file_order_sorted": bool(np.all(np.diff(t) >= 0)),
                     "unique_ping_ids": int(len(np.unique(ids))),
                     "ids_increase_with_time": bool(np.all(np.diff(by_time) > 0))}
    return {"dives": out, "seconds": time.time() - start}


@app.function(cpu=1.0, memory=4 * 1024, timeout=1800, max_containers=1, volumes={DATA: volume})
def demo_select_remote(tag, sha256):
    """The demonstration's sequences by the protocol's pre-stated rule (confirmatory per-clip tables)."""
    start = time.time()
    _project()
    import experiments.stage_10_demo as demo
    volume.reload()
    out = {"selection": demo.select(tag, sha256)}
    out["seconds"] = time.time() - start
    return json.loads(json.dumps(out, default=float))


@app.function(cpu=2.0, memory=8 * 1024, timeout=3600, max_containers=3, volumes={DATA: volume})
def demo_build_remote(tag, sha256, label, dive, clip):
    """One demonstration sequence, written to /data/demo/<label>/ (data and display images stay on the Volume)."""
    start = time.time()
    _project()
    import experiments.stage_10_demo as demo
    volume.reload()
    out = demo.build(tag, sha256, label, dive, clip)
    volume.commit()
    out["seconds"] = time.time() - start
    return json.loads(json.dumps(out, default=float))


@app.function(cpu=0.5, memory=1024, timeout=600, max_containers=1, volumes={DATA: volume})
def demo_page_remote(page):
    """The page's headline numbers, sequence list and caveats, written to /data/demo/summary.json."""
    start = time.time()
    path = Path(DATA) / "demo" / "summary.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(page))
    volume.commit()
    return {"seconds": time.time() - start, "bytes": path.stat().st_size}


# ----------------------------------------------------------------------------- numerics across CPU types (development)

NUMERICS_SCRIPT = r"""
import hashlib, json
import numpy as np
from numpy._core._multiarray_umath import __cpu_features__ as features

def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()[:16]

n = 2 * 10 ** 5 + 3                  # the value the check ran with (written so no 6-digit literal)
x = np.linspace(-30.0, 30.0, n)
y = np.sin(np.arange(n) * 0.37) * 3.0
ops = {"exp": np.exp(x), "log": np.log(np.abs(x) + 1e-3), "log1p": np.log1p(np.abs(y)),
       "logaddexp": np.logaddexp(x, y), "sum": np.array([np.sum(y * x), np.sum(np.exp(-np.abs(y)))]),
       "einsum": np.einsum("ksc,kc->sc", np.exp(y[:2880].reshape(3, 30, 32)), np.abs(x[:96].reshape(3, 32))),
       "matmul": y[:4096].reshape(64, 64) @ x[:4096].reshape(64, 64),
       "polyfit": np.polyfit(x[:500], y[:500], 1), "power": np.power(np.abs(y) + 0.5, 0.37)}
print(json.dumps({"ops": {k: digest(v) for k, v in ops.items()},
                  "enabled": sorted(k for k, v in features.items() if v), "numpy": np.__version__}))
"""
NUMERICS_SETTINGS = {
    "default": {},
    "pinned": {"NPY_ENABLE_CPU_FEATURES": "SSE SSE2 SSE3 SSSE3 SSE41 POPCNT SSE42 AVX F16C FMA3 AVX2",
               "OPENBLAS_CORETYPE": "Haswell", "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"},
}


@app.function(cpu=1.0, memory=1024, timeout=600, max_containers=8)
def numerics_remote(index):
    """Development only: digests of a few numpy operations under the default and the pinned CPU settings, with the
    container's CPU model. No SOVIS data is read."""
    import os
    import subprocess
    start = time.time()
    cpu = {}
    with open("/proc/cpuinfo") as handle:
        for line in handle:
            key, _, value = line.partition(":")
            if key.strip() == "model name" and "model" not in cpu:
                cpu["model"] = value.strip()
            if key.strip() == "flags" and "flags" not in cpu:
                cpu["flags"] = sorted(f for f in value.split() if f in ("avx2", "fma", "avx512f", "avx512bw"))
    out = {"index": index, "cpu": cpu, "task": os.environ.get("MODAL_TASK_ID"), "settings": {}}
    for name, env in NUMERICS_SETTINGS.items():
        proc = subprocess.run([sys.executable, "-c", NUMERICS_SCRIPT], env={**os.environ, **env}, capture_output=True,
                              text=True, timeout=300)
        out["settings"][name] = json.loads(proc.stdout) if proc.returncode == 0 else {"error": proc.stderr[-800:]}
    time.sleep(20)                                   # keep the container busy so the next inputs start others
    out["seconds"] = time.time() - start
    return out


@app.function(cpu=2.0, memory=8 * 1024, timeout=1800, max_containers=1, volumes={DATA: volume})
def short_dive_check_remote(dive, other, prior):
    """Development only: the first 0.7 s of a development dive (as short as the sealed dive 12-37-33) through the
    code path of the sealed caches and the confirmatory jobs: cache.build, ev.load, run.load_part (unshifted and
    shifted), partner selection with a full dive in the pool, and run_part with no scored run. Temporary files only;
    nothing on the Volume changes."""
    import shutil
    import tempfile
    start = time.time()
    _project()
    import numpy as np
    import pyarrow.parquet as pq
    import experiments.stage_10 as s10_remote
    import experiments.stage_10_cache as cache
    import experiments.stage_10_eval as ev
    import experiments.stage_10_fit as fit
    import experiments.stage_10_run as run
    volume.reload()
    tmp = Path(tempfile.mkdtemp())
    try:
        sovis, cache_root = tmp / "sovis", tmp / "cache"
        (sovis / "raw_pings").mkdir(parents=True)
        (sovis / "frames" / "validation").mkdir(parents=True)
        cache_root.mkdir()
        shard = sorted(Path("/data/sovis/data/frames").glob(f"*/{dive}-*.parquet"))[0]
        table = pq.read_table(shard)
        t = np.array([x.timestamp() for x in table.column("timestamp_utc").to_pylist()])
        keep = np.flatnonzero(t <= t.min() + 0.7)[:8]
        pq.write_table(table.take(keep), sovis / "frames" / "validation" / f"{dive}-000.parquet")
        lag = float(np.median(np.array(table.column("sync_lag_s").to_pylist(), float)))
        raw = pq.read_table(f"/data/sovis/data/raw_pings/{dive}.parquet")
        rt = np.array([x.timestamp() for x in raw.column("timestamp_utc").to_pylist()])
        t0 = float(t[keep].min()) - lag
        keep_r = np.flatnonzero((rt >= t0 - 0.05) & (rt <= t0 + 0.75))
        pq.write_table(raw.take(keep_r), sovis / "raw_pings" / f"{dive}.parquet")
        (cache_root / other).symlink_to(Path("/data/cache") / other)
        cache.SOVIS, cache.CACHE, ev.CACHE = sovis, cache_root, cache_root
        summary = cache.build(dive, "development")
        pings, frames, _ = ev.load(dive)
        runs = [r for r in ev.runs(pings, frames) if r[1] - r[0] >= ev.BURN_IN_S + ev.CLIP_S]
        tiny, full = run.load_part(dive, "all"), run.load_part(other, "all")
        pool = [tiny, full]
        mapping, partner_summary = run.select_partners(pool, pool, seed=s10_remote.PARTNER_SEED_10)
        em = json.loads((fit.MODELS / "emissions_v2.json").read_text())
        params = run.engine_params(prior)
        res = run.run_part(tiny, pool, mapping[tiny.name], em, params, list(run.PLAN), run.PLAN, runs=[])
        shifted = run.load_part(dive, "all", camera_shift_s=0.5)
        res_s = run.run_part(shifted, [shifted], None, em, params, list(run.SHIFT_PLAN), run.SHIFT_PLAN, runs=[])
        out = {"dive": dive, "frames": int(len(frames["t_camera"])), "pings": int(len(pings["t"])),
               "recorded_s": float(frames["t_camera"].max() - frames["t_camera"].min()), "scored_runs": len(runs),
               "cache_summary": {k: summary[k] for k in ("pings", "frames", "file_order_sorted",
                                                         "repeated_rows_dropped", "duplicate_ping_images")},
               "sync_quality": sorted({str(q) for q in frames["sync_quality"]}),
               "partner_probes": partner_summary["probes"], "tiny_partner_entries": len(mapping[tiny.name]),
               "run_part": {"runs": res["runs"], "tables": len(res["tables"]), "keys": sorted(res)},
               "run_part_shifted": {"runs": res_s["runs"], "tables": len(res_s["tables"])}, "ok": True}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out["seconds"] = time.time() - start
    return json.loads(json.dumps(out, default=float))


# ----------------------------------------------------------------------------- local entrypoints (standard library only)

def _gather(results, jobs):
    """Split a starmap(return_exceptions=True) into finished reports and failed jobs (printed; their cost is
    reconciled from Modal's billing report, see experiments/stage_10.py --billing)."""
    reports, failed = [], []
    for job, result in zip(jobs, results):
        if isinstance(result, BaseException):
            failed.append([str(x) for x in job[:4]] + [type(result).__name__ + ": " + str(result)[:200]])
        else:
            reports.append(result)
    for f in failed:
        print("FAILED", f)
    return reports, failed


def _record(what, report, spec=CPU_SPEC, gpu=None, containers=1):
    entry = s10.record_call(what, report["seconds"], spec["cpu"], spec["memory_gib"], gpu, containers)
    print(f"ledger: {what}: {entry['seconds']} s, ${entry['cost_usd']:.4f}; Stage 10 total ${s10.spent():.4f}")


@app.local_entrypoint()
def short_dive_check():
    """Development check before the freeze (D14): a 0.7-s dive through the sealed path's code. Writes
    research/stage_10/dev/short_dive_check.json."""
    s10.guard(s10.container_cost(600, 2, 8), "short-dive check")
    ran = json.loads((s10.RESEARCH / "dev" / "pilot_v2.json").read_text())["structure_prior"]   # any prior will do
    prior = {k: v for k, v in ran.items() if k != "sweep_setting"}
    out = short_dive_check_remote.remote("2024-07-09_16-27-15", "2024-07-09_17-01-17", prior)
    _record("short-dive check", out, spec={"cpu": 2.0, "memory_gib": 8})
    s10.write_json(s10.RESEARCH / "dev" / "short_dive_check.json", out)
    print(json.dumps(out, indent=1))


@app.local_entrypoint()
def numerics(containers: int = 8):
    """Development check before the freeze: do numpy's floating-point results depend on the container's CPU, and do
    the pinned settings remove the dependence? Writes research/stage_10/dev/numerics_check.json."""
    s10.guard(s10.container_cost(90, 1, 1, containers=containers), "numerics check")
    reports, failed = _gather(numerics_remote.map(range(containers), return_exceptions=True),
                              [(i,) for i in range(containers)])
    for r in reports:
        _record(f"numerics check {r['index']}", r, spec={"cpu": 1.0, "memory_gib": 1})
    summary = {}
    for name in NUMERICS_SETTINGS:
        variants = {}
        for r in reports:
            ops = r["settings"][name].get("ops")
            key = json.dumps(ops, sort_keys=True) if ops else "error: " + r["settings"][name].get("error", "")[-200:]
            variants.setdefault(key, set()).add(r["cpu"].get("model", "?"))
        summary[name] = {"distinct_results": len(variants), "cpus_by_result": [sorted(v) for v in variants.values()]}
    out = {"containers": len(reports), "distinct_tasks": len({r["task"] for r in reports}),
           "cpu_models": sorted({r["cpu"].get("model", "?") for r in reports}), "summary": summary,
           "settings": NUMERICS_SETTINGS, "reports": reports, "failed": failed}
    s10.write_json(s10.RESEARCH / "dev" / "numerics_check.json", out)
    print(json.dumps({k: out[k] for k in ("containers", "distinct_tasks", "cpu_models", "summary")}, indent=1))


@app.local_entrypoint()
def probe():
    s10.guard(s10.container_cost(120, CPU_SPEC["cpu"], CPU_SPEC["memory_gib"]), "probe")
    report = probe_remote.remote()
    _record("probe", report)
    print(json.dumps(report["environment"], indent=1))


@app.local_entrypoint()
def metadata():
    s10.guard(s10.container_cost(600, CPU_SPEC["cpu"], CPU_SPEC["memory_gib"]), "metadata")
    report = metadata_remote.remote()
    _record("metadata", report)
    s10.write_json(s10.RESEARCH / "sovis_metadata.json", report)
    print(f"wrote research/stage_10/sovis_metadata.json: commit {report['commit']}, {len(report['files'])} files")


@app.local_entrypoint()
def fetch(step: str = "dev"):
    meta = json.loads((s10.RESEARCH / "sovis_metadata.json").read_text())
    if step == "dev":
        paths = _dev_paths(meta, DEV_STEP_1["dives"]) + list(DEV_STEP_1["extra"])
    elif step == "train":          # the rest of the development dives: training and the fish-development dive
        done = set(json.loads((s10.RESEARCH / "fetch_dev.json").read_text())["files"])
        paths = [p for p in _dev_paths(meta, DEVELOPMENT_DIVES) if p not in done]
    else:
        raise SystemExit(f"unknown step {step}")
    s10.guard(s10.container_cost(1800, CPU_SPEC["cpu"], CPU_SPEC["memory_gib"]), f"fetch {step}")
    report = fetch_remote.remote(paths, "development", None, meta)
    _record(f"fetch {step}", report)
    total = sum(v["bytes"] for v in report["files"].values())
    s10.write_json(s10.RESEARCH / f"fetch_{step}.json", report)
    print(f"fetched {len(paths)} files, {total / 1e9:.2f} GB, all digests match: "
          f"{all(v['lfs_match'] for v in report['files'].values() if v['bytes'] > 1e6)}")


def _dev_paths(meta, dives):
    """Frames and raw_pings files of the given dives (standard library mirror of realsea_data.dev_file_list)."""
    out = []
    for entry in meta["files"]:
        path = entry["path"]
        if path.startswith(("data/frames/", "data/raw_pings/")) and path.rsplit("/", 1)[-1][:19] in dives:
            out.append(path)
    return sorted(out)


@app.local_entrypoint()
def inspect(dives: str = ",".join(DEV_STEP_1["dives"])):
    s10.guard(s10.container_cost(900, 4, 16), "inspect")
    report = inspect_remote.remote(dives.split(","))
    _record("inspect", report, spec={"cpu": 4.0, "memory_gib": 16})
    s10.write_json(s10.RESEARCH / "inspect_dev.json", report)
    print(json.dumps({k: v for k, v in report.items() if k != "dives"}, indent=1)[:6000])
    print(json.dumps(report["dives"], indent=1)[:8000])



@app.local_entrypoint()
def diagnose(dives: str, parts: str = "decode,sonar,camera,rotation,translation", tag: str = "dev"):
    names = dives.split(",")
    s10.guard(s10.container_cost(1500, 2, 16, containers=len(names)), "diagnose")
    reports = list(diagnose_remote.map(names, [parts.split(",")] * len(names)))
    for report in reports:
        _record(f"diagnose {report['dive']}", report, spec={"cpu": 2.0, "memory_gib": 16})
    s10.write_json(s10.RESEARCH / "dev" / f"diagnostics_{tag}.json", reports)
    print(f"wrote research/stage_10/dev/diagnostics_{tag}.json")



@app.local_entrypoint()
def cache(dives: str = ",".join(DEVELOPMENT_DIVES)):
    names = dives.split(",")
    s10.guard(s10.container_cost(900, 2, 16, containers=len(names)), "cache")
    summaries = list(cache_remote.map(names))
    for summary in summaries:
        _record(f"cache {summary['dive']}", summary, spec={"cpu": 2.0, "memory_gib": 16})
    s10.write_json(s10.RESEARCH / "dev" / "cache_development.json", summaries)
    for summary in summaries:
        print({k: summary[k] for k in ("dive", "pings", "duplicate_ping_images", "frames", "frames_with_ping_in_raw",
                                       "sonar_event_rate_mean", "camera_event_rate_mean", "seconds")})


@app.local_entrypoint()
def check(dives: str = ",".join(DEVELOPMENT_DIVES)):
    names = dives.split(",")
    s10.guard(s10.container_cost(120, 2, 8, containers=len(names)), "check")
    reports = list(check_remote.map(names))
    for report in reports:
        _record(f"check {report['dive']}", report, spec={"cpu": 2.0, "memory_gib": 8})
    s10.write_json(s10.RESEARCH / "dev" / "check_development.json", reports)
    for report in reports:
        print(report["dive"], json.dumps(report["sync"]), report["segments"], json.dumps(report["parts"]))


@app.local_entrypoint()
def order_check(dives: str = ",".join(DEVELOPMENT_DIVES)):
    names = dives.split(",")
    s10.guard(s10.container_cost(300, 2, 4), "raw ping order check")
    report = order_check_remote.remote(names)
    _record("raw ping order check, development dives", report, spec={"cpu": 2.0, "memory_gib": 4})
    s10.write_json(s10.RESEARCH / "dev" / "order_check_development.json", report)
    print(json.dumps(report["dives"], indent=1))


@app.local_entrypoint()
def fit(version: str = "v2"):
    s10.guard(s10.container_cost(1800, 4, 16), "fit")
    report = fit_remote.remote(version)
    _record(f"fit emissions {version}", report, spec={"cpu": 4.0, "memory_gib": 16})
    s10.write_json(s10.RESEARCH / "dev" / f"fit_{version}.json", report)
    print("model sha256", report["sha256"], "tempering", report["tempering"])
    for c in report["checks"]:
        print(c["dive"], c["part"], "clips", c.get("clips"), "PIT sonar", c["pit_sonar"], "PIT camera", c["pit_camera"])
        if "one_step" in c:
            print(json.dumps(c["one_step"]))
            continue
        print("    v1 PIT sonar", c.get("pit_sonar_v1"), "PIT camera", c.get("pit_camera_v1"))
        table = c["bits_per_cell"]
        for stratum in ("all", "low", "high"):
            for sensor in ("sonar", "camera"):
                print(f"  --- {stratum} {sensor}: next | h0 h1 h2")
                for name in ("base_v1", "grid_v1", "base", "persistence", "grid"):
                    vals = [table.get(f"{stratum}|{name}|next|{sensor}|None")] + \
                           [table.get(f"{stratum}|{name}|forecast|{sensor}|h{i}") for i in range(3)]
                    print(f"  {name:12s}", " ".join("   n/a " if v is None else f"{v:+.4f}" for v in vals))


@app.local_entrypoint()
def emission_diag():
    s10.guard(s10.container_cost(600, 4, 16) + s10.container_cost(900, 2, 8, containers=9), "emission diagnostic")
    models = emission_models_remote.remote()
    _record("emission variants fit", models, spec={"cpu": 4.0, "memory_gib": 16})
    pairs = [tuple(x) for x in models["fit_dives"]]
    reports = list(emission_diag_remote.starmap(pairs))
    for r in reports:
        _record(f"emission diagnostic {r['dive']} {r['part']}", r, spec={"cpu": 2.0, "memory_gib": 8})
    pooled = {}
    for r in reports:
        for key, (ll, n) in r["sums"].items():
            entry = pooled.setdefault(key, [0.0, 0])
            entry[0] += ll
            entry[1] += n
    table = {key: round(ll / n, 4) for key, (ll, n) in pooled.items() if n}
    out = {"models": models["summary"], "per_dive": [{k: r[k] for k in ("dive", "part", "clips", "strata", "seconds")}
                                                     for r in reports], "pooled_bits_per_cell": table,
           "pooled_cells": {key: n for key, (ll, n) in pooled.items()}}
    s10.write_json(s10.RESEARCH / "dev" / "emission_diagnostic.json", out)
    for st in ("all", "low", "high"):
        for sensor in ("sonar", "camera"):
            rows = sorted({k.split("|")[1] for k in table})
            print(f"--- {st} {sensor}: next | h0 h1 h2")
            for name in rows:
                vals = [table.get(f"{st}|{name}|next|{sensor}|None")] + \
                       [table.get(f"{st}|{name}|forecast|{sensor}|h{i}") for i in range(3)]
                print(f"{name:16s}", " ".join("   n/a " if v is None else f"{v:+.4f}" for v in vals))


@app.local_entrypoint()
def tune():
    s10.guard(s10.container_cost(1800, 4, 16), "tune")
    report = tune_remote.remote()
    _record("tune: gate, link, motion, profile", report, spec={"cpu": 4.0, "memory_gib": 16})
    s10.write_json(s10.RESEARCH / "dev" / "tune_d12.json", report)
    g = report["gate"]
    print("gate passes:", g["passes"], "seabed", json.dumps(g["seabed"]), "fish", json.dumps(g["fish"]))
    print("link rows", json.dumps(report["link_rows"]))
    print("link", json.dumps(report["link"]["fitted"]), "| with assumed sync", json.dumps(report["link_with_assumed_sync"]["fitted"]))
    for row in report["link"]["by_visibility"]:
        print("   ", json.dumps(row))
    for m in report["motion"]:
        clips = m["clips"]
        turns = sorted(c[0] for c in clips)
        depths = sorted(c[1] for c in clips)
        q = lambda v: [round(v[int(f * (len(v) - 1))], 3) for f in (0, .25, .5, .75, 1)] if v else []
        print("motion", m["dive"], m["part"], len(clips), "low", sum(c[2] == "low" for c in clips),
              "turn q", q(turns), "depth q", q(depths))
    for name, c in report["profile"]["conditions"].items():
        print("profile", name, round(c["per_recorded_second"], 2), "s per s", json.dumps(c["lineage"]))


SWEEP_SETTINGS_LOCAL = [{"q_out_scale": a, "q_in": b} for a in (0.1, 0.5, 1.0) for b in (0.7, 0.9)]   # = tune's
SWEEP_OBJECTIVE_LOCAL = ["forecast|sonar|h1", "forecast|sonar|h2", "forecast|camera|h1", "forecast|camera|h2",
                         "deliver_sonar_first_after_0.5|camera|None", "deliver_sonar_first_after_1|camera|None",
                         "deliver_sonar_first_after_2|camera|None", "deliver_camera_first_after_0.5|sonar|None",
                         "deliver_camera_first_after_1|sonar|None", "deliver_camera_first_after_2|sonar|None"]


@app.local_entrypoint()
def sweep(tag: str = "sweep_d12_v2"):
    """DECISIONS.md D12 step 4 on measured-sync fitting data: 6 structure-prior settings and the grid. Writes
    research/stage_10/dev/<tag>.json and never overwrites one (D14: the sweep was rerun on the code after the review's
    fixes; the first sweep, sweep_d12.json, is kept)."""
    out_path = s10.RESEARCH / "dev" / f"{tag}.json"
    if out_path.exists():
        raise SystemExit(f"{out_path.name} exists: a sweep is never overwritten")
    checks = {r["dive"]: r for r in json.loads((s10.RESEARCH / "dev" / "check_development.json").read_text())}
    assumed = {"2024-07-09_15-09-42", "2024-07-10_13-33-22", "2024-07-10_10-52-25"}
    training = DEVELOPMENT_DIVES[:8]                       # the eight training dives (mirror of realsea_data)
    parts = [(d, "all") for d in training if d not in assumed] + [("2024-07-09_17-04-02", "fit")]
    jobs = []
    for dive, part in parts:
        seconds = checks[dive]["parts"][part]["run_seconds"]
        n_chunks = max(1, int(-(-seconds // 250.0)))
        for setting in range(-1, len(SWEEP_SETTINGS_LOCAL)):
            for chunk in range(n_chunks):
                jobs.append((dive, part, chunk, n_chunks, setting))
    recorded = sum(checks[d]["parts"][p]["run_seconds"] for d, p in parts)
    estimate = s10.container_cost(recorded * 1.5 * len(SWEEP_SETTINGS_LOCAL) / 10 + recorded * .1, 1, 6, containers=10)
    s10.guard(estimate, "sweep")
    print(f"sweep: {len(jobs)} jobs over {recorded:.0f} recorded s; guard estimate ${estimate:.2f}")
    reports = list(sweep_remote.starmap(jobs))
    for r in reports:
        _record(f"sweep {r['dive']} {r['part']} chunk {r['chunk']} setting {r['setting']}", r,
                spec={"cpu": 1.0, "memory_gib": 6})
    totals = {}
    for r in reports:
        agg = totals.setdefault(r["setting"], {"sums": {}, "coverage": {}, "lineage": {}, "recorded_seconds": 0.0,
                                               "seconds": 0.0, "clips": 0})
        for key, (ll, n) in r["sums"].items():
            e = agg["sums"].setdefault(key, [0.0, 0])
            e[0] += ll
            e[1] += n
        for key, (v, n) in r["coverage"].items():
            e = agg["coverage"].setdefault(key, [0.0, 0])
            e[0] += v
            e[1] += n
        for name, ops in (r["lineage"] or {}).items():
            for op, n in (ops or {}).items():
                agg["lineage"][op] = agg["lineage"].get(op, 0) + n
        agg["recorded_seconds"] += r["recorded_seconds"]
        agg["seconds"] += r["seconds"]
        agg["clips"] += r["clips"]
    out = {"settings": SWEEP_SETTINGS_LOCAL, "objective": SWEEP_OBJECTIVE_LOCAL, "parts": parts, "by_setting": {}}
    for setting, agg in sorted(totals.items()):
        bits = {k: round(v[0] / v[1], 5) for k, v in sorted(agg["sums"].items()) if v[1]}
        objective = sum(agg["sums"].get(f"all|{k}", [0.0, 0])[0] for k in SWEEP_OBJECTIVE_LOCAL)
        cells = sum(agg["sums"].get(f"all|{k}", [0.0, 0])[1] for k in SWEEP_OBJECTIVE_LOCAL)
        out["by_setting"][str(setting)] = {"bits_per_cell": bits, "objective_bits": objective,
                                           "objective_cells": cells,
                                           "objective_bits_per_cell": objective / cells if cells else None,
                                           "coverage": {k: round(v[0] / v[1], 4) for k, v in agg["coverage"].items()
                                                        if v[1]},
                                           "lineage": agg["lineage"], "clips": agg["clips"],
                                           "per_recorded_second": agg["seconds"] / max(agg["recorded_seconds"], 1)}
    s10.write_json(out_path, out)
    print("setting | objective bits/cell | forecast sonar h1 h2 | camera h1 h2 | first-after cam 2 | sonar 2")
    for setting, entry in out["by_setting"].items():
        b = entry["bits_per_cell"]
        label = "grid" if setting == "-1" else json.dumps(SWEEP_SETTINGS_LOCAL[int(setting)])
        vals = [b.get(f"all|{k}") for k in ("forecast|sonar|h1", "forecast|sonar|h2", "forecast|camera|h1",
                                              "forecast|camera|h2", "deliver_sonar_first_after_2|camera|None",
                                              "deliver_camera_first_after_2|sonar|None")]
        print(f"{label:34s} {entry['objective_bits_per_cell']:+.5f} |",
              " ".join("n/a" if v is None else f"{v:+.4f}" for v in vals), "| s/s", round(entry["per_recorded_second"], 2))


PILOT_TARGETS_LOCAL = [("2024-07-09_16-27-15", "all"), ("2024-07-09_17-04-02", "heldout")]   # = stage_10_run's
PILOT_SHIFTS_LOCAL = (-0.5, 1.0)
JOB_LOAD_S = 60.0              # estimate of each job's data loading and partner selection, on top of the engine


SWEEP_FILE_LOCAL = "sweep_d12_v2"     # D14: the sweep on the fixed code (= stage_10_freeze.SWEEP)


def chosen_structure_prior():
    """D12 step 4's pre-registered choice: the sweep setting (not the grid) with the largest summed objective."""
    sweep = json.loads((s10.RESEARCH / "dev" / f"{SWEEP_FILE_LOCAL}.json").read_text())
    scored = [(entry["objective_bits"], int(k)) for k, entry in sweep["by_setting"].items() if int(k) >= 0]
    best = max(scored)[1]
    setting = sweep["settings"][best]
    return best, {"q_out_scale": setting["q_out_scale"], "q_out_scale_camera": setting["q_out_scale"],
                  "q_in": setting["q_in"], "q_in_camera": setting["q_in"]}


@app.local_entrypoint()
def fish_dev(tag: str = "refit_heldout"):
    """The fish-development check alone (development data): writes research/stage_10/dev/fish_d1_<tag>.json, never
    overwriting one. D14: rerun after the lens refit moved to the held-out part's paired boxes."""
    path = s10.RESEARCH / "dev" / f"fish_d1_{tag}.json"
    if path.exists():
        raise SystemExit(f"{path.name} exists: a fish check is never overwritten")
    s10.guard(s10.container_cost(600, 1, 4), "fish-development check")
    fish = fish_dev_remote.remote()
    _record("fish-development check", fish, spec={"cpu": 1.0, "memory_gib": 4})
    s10.write_json(path, fish)
    print(json.dumps({"lens_refit": fish["lens_refit"], "lens_refit_rows": fish["lens_refit_rows"]}, indent=1))


@app.local_entrypoint()
def pilot(tag: str = "pilot_v2"):
    """The development pilot: every condition and probe on the two development parts, plus two offset shifts. Each
    pilot keeps its own summary and fish check (pilot v1, before the review's fixes, wrote dev/fish_d1.json)."""
    if (s10.RESEARCH / "dev" / f"{tag}.json").exists():
        raise SystemExit(f"research/stage_10/dev/{tag}.json exists: a pilot is never overwritten")
    checks = {r["dive"]: r for r in json.loads((s10.RESEARCH / "dev" / "check_development.json").read_text())}
    best, prior = chosen_structure_prior()
    print("structure prior: sweep setting", best, json.dumps(prior))
    jobs = []
    recorded = 0.0
    for dive, part in PILOT_TARGETS_LOCAL:
        seconds = checks[dive]["parts"][part]["run_seconds"]
        recorded += seconds
        n_chunks = max(1, int(-(-seconds // 100.0)))
        for shift in (0.0,) + PILOT_SHIFTS_LOCAL:
            for chunk in range(n_chunks):
                jobs.append((dive, part, chunk, n_chunks, shift, tag, prior))
    estimate = s10.container_cost(recorded * (16.0 + 2 * 2.6) / 20, 1, 6, containers=20) + \
        s10.container_cost(JOB_LOAD_S * len(jobs), 1, 6) + s10.container_cost(600, 2, 8) + s10.container_cost(300, 1, 4)
    s10.guard(estimate, "pilot")
    print(f"pilot: {len(jobs)} jobs over {recorded:.0f} recorded s; guard estimate ${estimate:.2f}")
    reports, failed = _gather(pilot_remote.starmap(jobs, return_exceptions=True), jobs)
    for r in reports:
        _record(f"pilot {r['dive']} {r['part']} shift {r['shift']} chunk {r['chunk']}", r,
                spec={"cpu": 1.0, "memory_gib": 6})
    summary = pilot_summary_remote.remote(tag)
    _record("pilot summary", summary, spec={"cpu": 2.0, "memory_gib": 8})
    fish = fish_dev_remote.remote()
    _record("fish checks, development dive", fish, spec={"cpu": 1.0, "memory_gib": 4})
    s10.write_json(s10.RESEARCH / "dev" / f"fish_d1_{tag}.json", fish)
    print("fish lens refit", json.dumps(fish["lens_refit"]))
    summary["structure_prior"] = {"sweep_setting": best, **prior}
    summary["failed_jobs"] = failed
    summary["jobs"] = [{k: v for k, v in r.items() if k != "partners"} for r in reports]
    summary["partners"] = next((r["partners"] for r in reports if "partners" in r), None)
    s10.write_json(s10.RESEARCH / "dev" / f"{tag}.json", summary)
    print("compute", json.dumps(summary["compute"]))
    print("partners", json.dumps(summary["partners"]))
    for name, c in summary["contrasts"].items():
        print(f"{name:48s} {c['estimate'] if c['estimate'] is None else round(c['estimate'], 5)} "
              f"[{c['low'] if c['low'] is None else round(c['low'], 5)}, {c['high'] if c['high'] is None else round(c['high'], 5)}]"
              f" clips {c['clips']}")
    for name, c in summary["shift_contrasts"].items():
        print(f"{name:48s} {c['estimate'] if c['estimate'] is None else round(c['estimate'], 5)} clips {c['clips']}")
    for group in ("motion_strata", "run_bootstrap"):
        for name, c in summary.get(group, {}).items():
            interval = "" if c["low"] is None else f" [{c['low']:+.5f}, {c['high']:+.5f}]"
            estimate = "n/a" if c["estimate"] is None else f"{c['estimate']:+.5f}"
            print(f"{group} {name:52s} {estimate}{interval} clips {c['clips']} units {c.get('resampled_units')}")


# ----------------------------------------------------------------------------- the confirmatory run (after the freeze)

SEALED_MEASURED_LOCAL = ("2024-07-10_11-16-02", "2024-07-10_12-15-12", "2024-07-10_12-17-59")    # = realsea_data's
SEALED_ASSUMED_LOCAL = ("2024-07-10_12-20-22", "2024-07-10_12-37-33", "2024-07-10_13-04-17")
SEALED_FISH_LOCAL = ("2024-07-09_17-35-22",)
SEALED_LOCAL = SEALED_MEASURED_LOCAL + SEALED_ASSUMED_LOCAL + SEALED_FISH_LOCAL


def _protocol_sha256():
    """The frozen protocol's digest; refuses a protocol file that changed after the freeze."""
    digest = s10.sha(s10.RESEARCH / "protocol.json")
    recorded = (s10.RESEARCH / "protocol_sha256.txt").read_text().split()[0]
    if digest != recorded:
        raise SystemExit("research/stage_10/protocol.json differs from its frozen digest")
    return digest


@app.local_entrypoint()
def sealed():
    """Download the sealed files into the Volume and build their caches (confirmatory mode, the frozen digest). If
    some caches fail, the download and the finished caches are kept in research/stage_10/sealed_fetch_partial.json,
    and a relaunch builds only the missing caches (the files are not downloaded again)."""
    sha256 = _protocol_sha256()
    out_path, partial_path = s10.RESEARCH / "sealed_fetch.json", s10.RESEARCH / "sealed_fetch_partial.json"
    if out_path.exists():
        raise SystemExit(f"{out_path} exists: the sealed files were fetched once")
    partial = json.loads(partial_path.read_text()) if partial_path.exists() else None
    if partial is not None and partial["protocol_sha256"] != sha256:
        raise SystemExit(f"{partial_path} was made under another protocol")
    meta = json.loads((s10.RESEARCH / "sovis_metadata.json").read_text())
    paths = _dev_paths(meta, SEALED_LOCAL) + ["data/fish/test.parquet"]
    done = {c["dive"]: c for c in (partial or {}).get("caches", [])}
    todo = [d for d in SEALED_LOCAL if d not in done]
    s10.guard((0.0 if partial else s10.container_cost(1800, CPU_SPEC["cpu"], CPU_SPEC["memory_gib"])) +
              s10.container_cost(1200, 2, 16, containers=len(todo)), "sealed fetch and cache")
    if partial is None:
        report = fetch_remote.remote(paths, "confirmatory", sha256, None)
        _record("fetch sealed", report)
        fetched = {"files": report["files"], "commit": report["commit"]}
    else:
        fetched = {"files": partial["files"], "commit": partial["commit"]}
    jobs = [(d, sha256) for d in todo]
    caches, failed = _gather(sealed_cache_remote.starmap(jobs, return_exceptions=True), jobs)
    for c in caches:
        _record(f"cache sealed {c['dive']}", c, spec={"cpu": 2.0, "memory_gib": 16})
        done[c["dive"]] = c
    record = {"protocol_sha256": sha256, **fetched, "caches": [done[d] for d in SEALED_LOCAL if d in done]}
    if failed:
        s10.write_json(partial_path, {**record, "failed": failed})
        raise SystemExit(f"{len(failed)} sealed caches failed; the download and the finished caches are kept in "
                         f"{partial_path.name}, and a relaunch builds only the missing caches")
    s10.write_json(out_path, record)
    total = sum(v["bytes"] for v in fetched["files"].values())
    print(f"sealed: {len(paths)} files, {total / 1e9:.2f} GB; digests match: "
          f"{all(v['lfs_match'] for v in fetched['files'].values() if v['bytes'] > 1e6)}")
    for c in record["caches"]:
        print(c["dive"], c["pings"], c["frames"], c["scored_runs"], round(c["run_seconds"], 1), c["sync_quality"],
              "in time order:", c.get("file_order_sorted"), "repeated rows dropped:", c.get("repeated_rows_dropped"))


def _confirm_jobs(tag, sha256):
    """The planned confirmatory jobs, their table names (= stage_10_confirm.job_name) and the recorded seconds."""
    proto = json.loads((s10.RESEARCH / "protocol.json").read_text())
    caches = {c["dive"]: c for c in json.loads((s10.RESEARCH / "sealed_fetch.json").read_text())["caches"]}
    jobs, recorded = [], 0.0
    for dive in SEALED_MEASURED_LOCAL + SEALED_ASSUMED_LOCAL:
        seconds = caches[dive]["run_seconds"]
        recorded += seconds
        n_chunks = max(1, int(-(-seconds // proto["chunk_s"])))
        for shift in [0.0] + list(proto["offset_shifts_s"]):
            for chunk in range(n_chunks):
                jobs.append((dive, chunk, n_chunks, shift, tag, sha256))
    names = [f"{dive}_all_{shift:+g}_{chunk}.json" for dive, chunk, _, shift, _, _ in jobs]
    return proto, jobs, names, recorded


def _run_estimate(proto, jobs, recorded):
    per_s = proto["compute_s_per_recorded_s"]
    return s10.container_cost(recorded * (per_s["all"] + per_s["shift"] * len(proto["offset_shifts_s"])) / 20,
                              1, 6, containers=20) + s10.container_cost(JOB_LOAD_S * len(jobs), 1, 6)


@app.local_entrypoint()
def confirm(tag: str = "confirm_v1"):
    """The single confirmatory run: every condition on the six general test dives, the offset-shift curve, the
    summary under the frozen protocol, and the sealed fish checks."""
    sha256 = _protocol_sha256()
    proto, jobs, names, recorded = _confirm_jobs(tag, sha256)
    estimate = _run_estimate(proto, jobs, recorded) + s10.container_cost(900, 2, 8) + s10.container_cost(300, 1, 4)
    s10.guard(estimate, "confirmatory run")
    print(f"confirmatory: {len(jobs)} jobs over {recorded:.0f} recorded s; guard estimate ${estimate:.2f}")
    reports, failed = _gather(confirm_remote.starmap(jobs, return_exceptions=True), jobs)
    for r in reports:                  # a resumed job's cost was recorded by the launch that ran it
        if not r.get("existing"):
            _record(f"confirm {r['dive']} shift {r['shift']} chunk {r['chunk']}", r, spec={"cpu": 1.0, "memory_gib": 6})
    if failed:
        raise SystemExit(f"{len(failed)} confirmatory jobs failed ({failed[:3]}); finished tables and their reports are "
                         f"kept on the Volume, and a relaunch resumes without re-running them")
    summary = confirm_summary_remote.remote(tag, sha256, True, names)
    _record("confirmatory summary", summary, spec={"cpu": 2.0, "memory_gib": 8})
    fish = fish_confirm_remote.remote(sha256)
    _record("fish checks, sealed fish dive", fish, spec={"cpu": 1.0, "memory_gib": 4})
    summary["fish"] = fish
    summary["jobs"] = [{k: v for k, v in r.items() if k != "partners"} for r in reports]
    s10.write_json(s10.RESULTS / f"{tag}_summary.json", summary)
    for name, c in summary["primaries"].items():
        print(f"{name:12s} {c['estimate']} [{c['low']}, {c['high']}] clips {c['clips']}: {c['verdict']}")


@app.local_entrypoint()
def verify(tag: str = "confirm_v1"):
    """Re-run every confirmatory job on fresh containers and compare its tables exactly; recompute the whole summary
    and the fish checks and compare them with the stored ones (all but compute times). Any failed job, differing table
    or differing summary field fails the verification."""
    sha256 = _protocol_sha256()
    proto, jobs, names, recorded = _confirm_jobs(tag, sha256)
    estimate = _run_estimate(proto, jobs, recorded) + s10.container_cost(900, 2, 8) + s10.container_cost(300, 1, 4)
    s10.guard(estimate, "verification")
    reports, failed = _gather(verify_remote.starmap(jobs, return_exceptions=True), jobs)
    for r in reports:
        _record(f"verify {r['file']}", r, spec={"cpu": 1.0, "memory_gib": 6})
    again = confirm_summary_remote.remote(tag, sha256, False, names)
    _record("verify summary", again, spec={"cpu": 2.0, "memory_gib": 8})
    fish = fish_confirm_remote.remote(sha256)
    _record("verify fish checks", fish, spec={"cpu": 1.0, "memory_gib": 4})
    stored = json.loads((s10.RESULTS / f"{tag}_summary.json").read_text())
    canonical = lambda x: json.dumps(x, sort_keys=True)
    timing = ("compute", "seconds")
    differ = sorted(k for k in again if k not in timing and canonical(stored.get(k)) != canonical(again[k]))
    fish_same = canonical({k: v for k, v in stored["fish"].items() if k != "seconds"}) == \
        canonical({k: v for k, v in fish.items() if k != "seconds"})
    out = {"tag": tag, "protocol_sha256": sha256, "jobs_planned": len(jobs), "jobs_run": len(reports),
           "jobs_identical": sum(r["identical"] for r in reports),
           "not_identical": [r for r in reports if not r["identical"]], "failed_jobs": failed,
           "summary_fields_compared": sorted(k for k in again if k not in timing), "summary_fields_differing": differ,
           "fish_identical": fish_same}
    out["verified"] = (not failed and out["jobs_identical"] == len(jobs) and not differ and fish_same)
    s10.write_json(s10.RESULTS / f"{tag}_verify.json", out)
    print(json.dumps({k: v for k, v in out.items() if k not in ("not_identical", "summary_fields_compared")}),
          len(out["not_identical"]), "differ")


# ----------------------------------------------------------------------------- after the freeze: the instruction-set diagnostic (D15 §7)
#
# Post hoc and descriptive. The verification re-ran every confirmatory job; 15 of 133 tables differed from the stored
# ones, and every one of those 15 ran on a host without AVX-512 where its stored run had AVX-512. Two of them are
# unshifted jobs, which feed the primaries. This re-runs those two, each under numpy's default dispatch and under an
# AVX2-level dispatch (with OpenBLAS's AVX2 kernels), writes the tables to a diagnostic folder (never the confirmatory
# one), and checks, by a rule fixed before it runs, whether the AVX2-level runs reproduce the verification's recorded
# differences exactly. Only if both do are the primaries recomputed with those two tables in place of the stored ones.
# The confirmatory numbers stay as recorded.

ISA_JOBS = (("2024-07-10_12-15-12", 0), ("2024-07-10_13-04-17", 4))
AVX2_HOST_FEATURES = ("AVX", "AVX2", "BMI", "BMI2", "CX16", "F16C", "FMA3", "LAHF", "LZCNT", "MMX", "MOVBE", "POPCNT",
                      "SSE", "SSE2", "SSE3", "SSE41", "SSE42", "SSSE3", "VAES", "VPCLMULQDQ", "X86_V2", "X86_V3")
ISA_PROBE = r"""
import ctypes, glob, json, os
import numpy as np
from numpy._core import _multiarray_umath as umath
features, dispatch = umath.__cpu_features__, getattr(umath, "__cpu_dispatch__", None)
core = None
for lib in sorted(glob.glob(os.path.join(os.path.dirname(np.__file__), os.pardir, "numpy.libs", "*openblas*"))):
    for symbol in ("scipy_openblas_get_corename64_", "scipy_openblas_get_corename", "openblas_get_corename64_",
                   "openblas_get_corename"):
        try:
            fn = getattr(ctypes.CDLL(lib), symbol)
            fn.restype = ctypes.c_char_p
            core = fn().decode()
            break
        except (OSError, AttributeError):
            continue
print(json.dumps({"enabled": sorted(k for k, v in features.items() if v),
                  "dispatch": sorted(dispatch) if dispatch is not None else None, "blas_core": core}))
"""
ISA_JOB_SCRIPT = r"""
import json, sys
from pathlib import Path
sys.path.insert(0, "/root/project")
dive, chunk, n_chunks, shift, tag, sha256, setting = json.loads(sys.argv[1])
import experiments.stage_10_confirm as confirm
path, res, _, seconds = confirm._job(dive, chunk, n_chunks, shift, tag, sha256, "confirmatory")
stored = json.loads(path.read_text())
fresh = json.loads(json.dumps(res))
same = {k: stored.get(k) == fresh.get(k) for k in confirm.VERIFIED_FIELDS}
folder = Path("/data/runs/diagnostic_isa") / tag / setting
folder.mkdir(parents=True, exist_ok=True)
(folder / path.name).write_text(json.dumps(fresh))
diff = {k: dict(zip(("same_structure", "largest_abs"), confirm.largest_difference(stored.get(k), fresh.get(k))))
        for k in confirm.VERIFIED_FIELDS if not same[k]}
print(json.dumps({"file": path.name, "identical": all(same.values()), "differences": diff,
                  "numerics": confirm.numerics(), "seconds": seconds}, default=float))
"""
ISA_PRIMARIES_SCRIPT = r"""
import json, sys
from pathlib import Path
sys.path.insert(0, "/root/project")
tag, sha256, setting, names = json.loads(sys.argv[1])
import numpy as np
from src import realsea_data as D
import experiments.stage_10 as s10
import experiments.stage_10_confirm as confirm
import experiments.stage_10_run as run
proto = confirm.protocol(sha256)
paths = confirm.table_paths(run.RUNS / "confirmatory" / tag)
stored = [json.loads(p.read_text()) for p in paths]
diagnostic = Path("/data/runs/diagnostic_isa") / tag / setting
swapped = [json.loads((diagnostic / p.name).read_text()) if p.name in names else t for p, t in zip(paths, stored)]
scopes = {"all": None, "measured": set(D.SEALED_MEASURED), "assumed": set(D.SEALED_ASSUMED)}

def primaries(results):      # the confirmatory summary's first steps, in its order (the same bootstrap draws)
    sums = run.clip_sums(results)
    rng = np.random.default_rng(s10.BOOTSTRAP_SEED_10)
    out = {}
    for p in proto["primaries"]:
        c = run.contrast(sums, tuple(p["a"]), tuple(p["b"]), rng, confirm.REPLICATES, dives=scopes[p["dives"]])
        c["verdict"] = confirm.verdict(c, p["floor"], p["labels"])
        out[p["name"]] = c
        for scope in p["secondary_strata"]:
            s = run.contrast(sums, tuple(p["a"]), tuple(p["b"]), rng, confirm.REPLICATES, dives=scopes[scope])
            s["verdict"] = confirm.verdict(s, p["floor"], p["labels"])
            out[p["name"] + "|" + scope] = s
    return out

print(json.dumps({"stored": primaries(stored), "swapped": primaries(swapped), "swapped_files": sorted(names),
                  "tables": len(paths)}, default=float))
"""


def _isa_env(setting):
    """The environment of one setting: numpy's dispatch limited to what the AVX2-only hosts enabled by default (the
    features this host enables beyond them are disabled), and OpenBLAS's AVX2 kernels; or the default."""
    import os
    import subprocess
    env = dict(os.environ)
    probe = json.loads(subprocess.run([sys.executable, "-c", ISA_PROBE], env=env, capture_output=True, text=True,
                                      check=True, timeout=120).stdout)
    dispatch = set(probe["dispatch"] if probe["dispatch"] is not None else probe["enabled"])
    if setting == "avx2":
        disable = sorted((set(probe["enabled"]) - set(AVX2_HOST_FEATURES)) & dispatch)
        if disable:
            env["NPY_DISABLE_CPU_FEATURES"] = " ".join(disable)
        env["OPENBLAS_CORETYPE"] = "Haswell"
    after = json.loads(subprocess.run([sys.executable, "-c", ISA_PROBE], env=env, capture_output=True, text=True,
                                      check=True, timeout=120).stdout)
    return env, {"host_default": probe, "applied": {k: env[k] for k in ("NPY_DISABLE_CPU_FEATURES",
                                                                       "OPENBLAS_CORETYPE") if k in env},
                 "after": after,       # numpy's dispatched features as on the AVX2-only hosts?
                 "dispatch_matches_avx2_hosts": sorted(set(after["enabled"]) & dispatch) ==
                 sorted(set(AVX2_HOST_FEATURES) & dispatch)}


@app.function(cpu=1.0, memory=6 * 1024, timeout=7200, max_containers=2, volumes={DATA: volume})
def isa_job_remote(dive, chunk, n_chunks, shift, tag, sha256):
    """Both settings of one job, one after the other on the same host, each in a fresh interpreter."""
    import subprocess
    start = time.time()
    volume.reload()
    out = {"dive": dive, "chunk": chunk, "settings": {}}
    for setting in ("default", "avx2"):
        env, numerics = _isa_env(setting)
        proc = subprocess.run([sys.executable, "-c", ISA_JOB_SCRIPT,
                               json.dumps([dive, chunk, n_chunks, shift, tag, sha256, setting])],
                              env=env, capture_output=True, text=True, timeout=3300)
        result = json.loads(proc.stdout.strip().splitlines()[-1]) if proc.returncode == 0 else \
            {"error": proc.stderr[-1500:]}
        out["settings"][setting] = {**result, "dispatch": numerics}
    volume.commit()
    out["seconds"] = time.time() - start
    return out


@app.function(cpu=2.0, memory=8 * 1024, timeout=1800, max_containers=1, volumes={DATA: volume})
def isa_primaries_remote(tag, sha256, setting, names):
    import os
    import subprocess
    start = time.time()
    volume.reload()
    proc = subprocess.run([sys.executable, "-c", ISA_PRIMARIES_SCRIPT, json.dumps([tag, sha256, setting, names])],
                          env=dict(os.environ), capture_output=True, text=True, timeout=1700)
    out = json.loads(proc.stdout.strip().splitlines()[-1]) if proc.returncode == 0 else {"error": proc.stderr[-1500:]}
    out["seconds"] = time.time() - start
    return out


ISA_RULE = ("Fixed before the run: the AVX2-level run of a job reproduces the verification if its differing fields "
            "and their largest absolute differences from the stored table equal those the verification recorded, "
            "exactly. If both jobs reproduce, the primaries are recomputed with their AVX2-level tables in place of "
            "the stored ones; otherwise the cause stays unconfirmed and nothing is recomputed.")


@app.local_entrypoint()
def isa_diagnostic(tag: str = "confirm_v1"):
    """D15 §7 (post hoc): the two unshifted jobs that the verification found different, re-run under the default and an
    AVX2-level dispatch, by ISA_RULE. Writes results/stage_10/<tag>_isa_diagnostic.json."""
    sha256 = _protocol_sha256()
    proto, jobs, names, recorded = _confirm_jobs(tag, sha256)
    chosen = [j for j in jobs if (j[0], j[1]) in ISA_JOBS and j[3] == 0.0]
    verification = {r["file"]: r for r in json.loads((s10.RESULTS / f"{tag}_verify.json").read_text())["not_identical"]}
    s10.guard(s10.container_cost(2 * 1100, 1, 6, containers=2) + s10.container_cost(300, 2, 8),
              "instruction-set diagnostic")
    reports = list(isa_job_remote.starmap(chosen))
    out = {"tag": tag, "protocol_sha256": sha256, "rule": ISA_RULE, "jobs": []}
    for r in reports:
        _record(f"isa diagnostic {r['dive']} chunk {r['chunk']}", r, spec={"cpu": 1.0, "memory_gib": 6})
        name = f"{r['dive']}_all_+0_{r['chunk']}.json"
        want = {k: v["largest_abs"] for k, v in verification[name]["differences"].items()}
        entry = {"file": name, "verification_recorded": want}
        for setting, res in r["settings"].items():
            got = {k: v["largest_abs"] for k, v in res.get("differences", {}).items()}
            entry[setting] = {"identical_to_stored": res.get("identical"), "differences": got,
                              "reproduces_verification": "error" not in res and got == want,
                              "cpu_flags": res.get("numerics", {}).get("cpu_flags"),
                              "numpy_enabled": res.get("numerics", {}).get("numpy_enabled"),
                              "dispatch": res.get("dispatch"), "seconds": res.get("seconds"), "error": res.get("error")}
        out["jobs"].append(entry)
    both = all(e["avx2"]["reproduces_verification"] for e in out["jobs"])
    out["avx2_reproduces_verification_for_both"] = both
    if both:
        swapped = isa_primaries_remote.remote(tag, sha256, "avx2", [e["file"] for e in out["jobs"]])
        _record("isa diagnostic primaries", swapped, spec={"cpu": 2.0, "memory_gib": 8})
        out["primaries"] = swapped
    s10.write_json(s10.RESULTS / f"{tag}_isa_diagnostic.json", out)
    for e in out["jobs"]:
        print(e["file"], {s: (e[s]["identical_to_stored"], e[s]["reproduces_verification"], e[s]["cpu_flags"])
                          for s in ("default", "avx2")})
    print("AVX2-level runs reproduce the verification for both jobs:", both)


DEMO_SEQUENCES_LOCAL = {     # the labels and wording of the pre-stated selection rule (PROTOCOL.md, "Demonstration")
    "camera_to_sonar": ("Camera → sonar: largest gain",
                        "The measured-sync, low-motion test clip where the true camera stream most improved the "
                        "prediction of the withheld sonar over a mismatched camera stream."),
    "sonar_to_camera_exploratory": ("Sonar → camera: exploratory",
                                    "The measured-sync, low-motion test clip with the largest sonar → camera gain. "
                                    "Exploratory only: this direction did not pass its validity check and is not a "
                                    "primary result."),
    "failure_camera_to_sonar": ("Failure case",
                                "The measured-sync, low-motion test clip where the true camera stream predicted the "
                                "withheld sonar worst relative to a mismatched stream."),
}
DEMO_CAVEATS_LOCAL = [
    "Six sealed test dives from three sites; {contributing} of them yield scored clips (a dive shorter than the "
    "burn-in and one clip yields none). The camera → sonar result rests on the dives at two sites with measured clock "
    "offsets. Intervals within these dives are not evidence of ocean-wide generalization.",
    "The sensors have no hardware synchronization. Clock offsets are the dataset's own, estimated from the vehicle's "
    "yaw or from the seabed, or assumed from a neighbouring recording; the assumed ones can be off by about 0.4 s. The "
    "three sequences here come from a dive whose offset was estimated from the seabed.",
    "Vertical geometry is uncalibrated: the camera's vertical calibration and the sonar's tilt were never measured. "
    "No 3D reconstruction is claimed.",
    "Predictions are measurement events on a coarse grid (bearing × range for the sonar, bearing × image band for "
    "the camera). They are not images.",
    "Each hypothesis's predicted events combine its structure with the evidence the belief holds in memory. Where that "
    "evidence is strong, competing structures predict the same events; panels 4 and 5 outline the cells where a "
    "prediction differs from the leading hypothesis's by at least 0.01.",
    "Only rotation is compensated (from the compass). The representation is sensor-relative, not a map of the world.",
    "The sonar → camera direction is not a primary result: the camera's structure events did not pass the "
    "pre-registered validity check against the fish annotations.",
    "Fish annotations are sparse and come from one site. An unannotated object is not an absent object.",
    "The three sequences are chosen by a pre-stated rule at the extremes of the per-clip gains. An extreme clip shows "
    "what the engine did on that clip, not a typical effect: read each one against its primary's pooled result.",
]


def _baseline_caveat(summary):
    """One caveat line, written from the run's own numbers: P3 and P4 compare the engine with its own ablations, so
    the page also shows two pre-registered contrasts against simple baselines (secondaries of the same run)."""
    sec = summary.get("secondaries", {})
    rows = [("full_vs_persistence_sonar_h2|measured", "the engine minus persistence (repeat the last ping), sonar "
             "forecast at 1–2 s, measured-sync dives"),
            ("guard_full_vs_grid_camera_h2|all", "the engine minus the structure-free grid, camera forecast at "
             "1–2 s, all dives")]
    parts = [f"{text}: {c['estimate']:+.3f} [{c['low']:+.3f}, {c['high']:+.3f}] bits per cell"
             for key, text in rows if (c := sec.get(key)) and c.get("estimate") is not None and c.get("low") is not None]
    if not parts:
        return []
    return ["P3 and P4 compare the engine with its own ablations (no memory; fresh inference), not with simple "
            "baselines. Two baseline contrasts from the same run: " + "; ".join(parts) + ". A negative value means "
            "the simple baseline predicted better."]


def _verification_caveat(tag):
    """One caveat line from the verification's own record: how many confirmatory jobs a re-run reproduced exactly."""
    path = s10.RESULTS / f"{tag}_verify.json"
    if not path.exists():
        return []
    v = json.loads(path.read_text())
    if v.get("verified"):
        return [f"A re-run of all {v['jobs_planned']} confirmatory jobs on fresh machines reproduced every table "
                f"exactly."]
    differing = v.get("not_identical", [])
    other_isa = sum(1 for r in differing if (r.get("numerics") or {}).get("cpu_flags") !=
                    (r.get("stored_numerics") or {}).get("cpu_flags"))
    where = ("all on hosts with a different CPU instruction set from their recorded runs"
             if differing and other_isa == len(differing) else
             f"{other_isa} of them on hosts with a different CPU instruction set from their recorded runs")
    return [f"A re-run of the {v['jobs_planned']} confirmatory jobs on fresh machines reproduced "
            f"{v['jobs_identical']} exactly. The other {v['jobs_planned'] - v['jobs_identical']} gave different "
            f"tables, {where}, so the run is not verified bit for bit. The numbers shown are the recorded run's."]


def _page(summary, selection, proto):
    """The page's numbers: each primary's pooled estimate and interval, verdict and per-dive estimates."""
    rows = []
    for p in proto["primaries"]:
        c = summary["primaries"][p["name"]]
        rows.append({"name": p["name"], "question": p.get("question", ""), "scope": {
            "measured": "measured-sync test dives", "all": "all test dives", "assumed": "assumed-sync test dives"
        }[p["dives"]], "clips": c["clips"], "estimate": c["estimate"], "low": c["low"], "high": c["high"],
            "verdict": c["verdict"], "per_dive": {d: v["estimate"] for d, v in c.get("per_dive", {}).items()}})
    sequences = [{"label": label, "title": DEMO_SEQUENCES_LOCAL[label][0], "what": DEMO_SEQUENCES_LOCAL[label][1],
                  "dive": v["dive"], "clip": v["clip"], "gain_bits_per_cell": v["gain_bits_per_cell"],
                  "candidates": v["candidates"]} for label, v in selection.items()]
    contributing = sum(1 for n in summary.get("clips_by_dive", {}).values() if n)
    caveats = [c.format(contributing=contributing) if "{contributing}" in c else c for c in DEMO_CAVEATS_LOCAL]
    caveats += _baseline_caveat(summary) + _verification_caveat(summary.get("tag", "confirm_v1"))
    return {"sequences": sequences, "primaries": rows, "caveats": caveats,
            "units": "Differences in mean log2 score per cell (bits per cell), positive when the first condition "
                     "predicts better. 95% intervals from a clip bootstrap stratified by dive. Per-dive columns give "
                     "each test dive's own estimate.",
            "protocol_sha256": summary["protocol_sha256"]}


@app.local_entrypoint()
def demo(tag: str = "confirm_v1", page_only: bool = False):
    """Build the demonstration's sequences and page summary on the Volume, after the confirmatory run. Deploy the
    password-protected page with `modal deploy experiments/stage_10_demo_app.py` (needs the user's Modal Secret).
    With --page-only, rewrite only the page summary (its numbers and caveats) for the recorded selection."""
    sha256 = _protocol_sha256()
    proto = json.loads((s10.RESEARCH / "protocol.json").read_text())
    summary = json.loads((s10.RESULTS / f"{tag}_summary.json").read_text())
    if page_only:
        record = json.loads((s10.RESULTS / f"{tag}_demo.json").read_text())
        s10.guard(s10.container_cost(60, 0.5, 1), "demonstration page summary")
        page = _page(summary, record["selection"], proto)
        written = demo_page_remote.remote(page)
        _record("demo page summary, rewritten", written, spec={"cpu": 0.5, "memory_gib": 1})
        s10.write_json(s10.RESULTS / f"{tag}_demo.json", {**record, "page": page})
        print("page summary rewritten:", written["bytes"], "bytes")
        return
    s10.guard(s10.container_cost(300, 1, 4) + s10.container_cost(900, 2, 8, containers=3) +
              s10.container_cost(60, 0.5, 1), "demonstration build")
    chosen = demo_select_remote.remote(tag, sha256)
    _record("demo selection", chosen, spec={"cpu": 1.0, "memory_gib": 4})
    jobs = [(tag, sha256, label, v["dive"], v["clip"]) for label, v in chosen["selection"].items()]
    builds = list(demo_build_remote.starmap(jobs))
    for b in builds:
        _record(f"demo build {b['label']}", b, spec={"cpu": 2.0, "memory_gib": 8})
    page = _page(summary, chosen["selection"], proto)
    written = demo_page_remote.remote(page)
    _record("demo page summary", written, spec={"cpu": 0.5, "memory_gib": 1})
    s10.write_json(s10.RESULTS / f"{tag}_demo.json", {"selection": chosen["selection"], "builds": builds,
                                                       "page": page})
    for b in builds:
        print(b["label"], b["dive"], b["clip"], b["steps"], "steps", b["images"], "images", f"{b['bytes'] / 1e6:.1f} MB")


@app.local_entrypoint()
def digests():
    """Record the fitted model files' digests (research/stage_10/dev/model_digests.json) before the protocol freeze."""
    s10.guard(s10.container_cost(60, 0.5, 1), "model digests")
    report = model_digests_remote.remote()
    _record("model digests", report, spec={"cpu": 0.5, "memory_gib": 1})
    s10.write_json(s10.RESEARCH / "dev" / "model_digests.json", report["models"])
    for name, v in report["models"].items():
        print(name, v["bytes"], v["sha256"][:12])


# ----------------------------------------------------------------------------- after the report: D16 (post hoc)

DEMO_LABELS_LOCAL = ("camera_to_sonar", "sonar_to_camera_exploratory", "failure_camera_to_sonar")
OBJECT_SHARE_TRIGGER = 0.25        # D16 §1: add the development fish sequence if every sequence is below this


@app.function(cpu=0.5, memory=2 * 1024, timeout=600, max_containers=1, volumes={DATA: volume})
def demo_profile_remote(labels):
    """D16 §1's profile of the built sequences: the share of recorded steps whose three leading hypotheses hold at
    least one compact object, and how structurally different those three are."""
    start = time.time()
    volume.reload()
    out = {}
    for label in labels:
        data = json.loads((Path(DATA) / "demo" / label / "data.json").read_text())
        steps = data["steps"]
        with_object, signatures, plane_only, counts = 0, {}, 0, []
        for s in steps:
            top = s["hypotheses"][:3]
            counts.append(len(top))
            if any(h["objects"] for h in top):
                with_object += 1
            kinds = tuple(sorted({(h["surface"] is not None, min(len(h["objects"]), 3), bool(h["unknown_sectors"]))
                                  for h in top}))
            signatures[str(kinds)] = signatures.get(str(kinds), 0) + 1
            if top and all(h["surface"] is not None and not h["objects"] and not h["unknown_sectors"] for h in top):
                plane_only += 1
        n = max(len(steps), 1)
        out[label] = {"steps": len(steps), "object_share": round(with_object / n, 4),
                      "plane_only_share": round(plane_only / n, 4),
                      "distinct_top3_signatures": len(signatures),
                      "most_common_signatures": sorted(signatures.items(), key=lambda x: -x[1])[:4],
                      "unresolved_share": round(sum(bool(s["unresolved"]) for s in steps) / n, 4),
                      "lead_change_steps": sum(bool(s["lead_change"]) for s in steps)}
    out["seconds"] = time.time() - start
    return out


@app.local_entrypoint()
def demo_profile():
    """D16 §1: profile the three rule-chosen sequences, and apply the pre-stated trigger for the development sequence."""
    s10.guard(s10.container_cost(60, 0.5, 2), "demonstration profile (D16)")
    report = demo_profile_remote.remote(list(DEMO_LABELS_LOCAL))
    _record("demo profile (D16)", report, spec={"cpu": 0.5, "memory_gib": 2})
    shares = [report[label]["object_share"] for label in DEMO_LABELS_LOCAL]
    report["trigger"] = {"rule": f"add the development fish sequence if every object_share < {OBJECT_SHARE_TRIGGER}",
                         "add_fish_sequence": all(x < OBJECT_SHARE_TRIGGER for x in shares)}
    report.pop("seconds", None)
    s10.write_json(s10.RESULTS / "bottleneck_demo_profile.json", report)
    print(json.dumps(report, indent=1))


# D16 §2, B1 and B3 (experiments/stage_10_bottleneck.py): development data only

B1_TARGETS_LOCAL = [("2024-07-09_16-27-15", "all"), ("2024-07-09_17-04-02", "heldout")]   # = run.PILOT_TARGETS
B1_SECONDS_PER_RECORDED_S = 8.0     # guard estimate: about 4 s per probe at about one probe per recorded second, x2


@app.function(cpu=1.0, memory=4 * 1024, timeout=1800, max_containers=1, volumes={DATA: volume})
def b1_plan_remote():
    """Chunks and recorded seconds of the two development parts (for the guard and the job list)."""
    start = time.time()
    _project()
    import experiments.stage_10_bottleneck as bn
    import experiments.stage_10_eval as ev
    import experiments.stage_10_run as run
    volume.reload()
    out = {"parts": []}
    for dive, part in bn.TARGETS:
        target = run.load_part(dive, part)
        runs = [r for r in ev.runs(target.pings, target.frames) if r[1] - r[0] >= ev.BURN_IN_S + ev.CLIP_S]
        total = float(sum(b - a for a, b in runs))
        out["parts"].append({"dive": dive, "part": part, "runs": len(runs), "recorded_seconds": total,
                             "n_chunks": max(1, min(len(runs), int(-(-total // bn.CHUNK_S))))})
    out["seconds"] = time.time() - start
    return out


@app.function(cpu=1.0, memory=6 * 1024, timeout=10800, max_containers=20, volumes={DATA: volume})
def b1_remote(dive, part, chunk, n_chunks, tag, prior):
    _project()
    import experiments.stage_10_bottleneck as bn
    volume.reload()
    out = bn.coupling_job(dive, part, chunk, n_chunks, tag, prior)
    volume.commit()
    return out


@app.function(cpu=2.0, memory=8 * 1024, timeout=3600, max_containers=1, volumes={DATA: volume})
def b1_summary_remote(tag):
    start = time.time()
    _project()
    import experiments.stage_10_bottleneck as bn
    volume.reload()
    results = [json.loads(p.read_text()) for p in sorted((bn.OUT / tag / "b1").glob("*.json"))]
    out = bn.b1_summary(results)
    out["files"] = len(results)
    out["seconds"] = time.time() - start
    return out


@app.function(cpu=1.0, memory=6 * 1024, timeout=3600, max_containers=1, volumes={DATA: volume})
def b3_remote(tag):
    _project()
    import experiments.stage_10_bottleneck as bn
    volume.reload()
    out = bn.link_job(tag)
    volume.commit()
    return out


@app.local_entrypoint()
def bottleneck_b1(tag: str = "d16"):
    """D16 §2 B1 (coupling inside the engine) and B3 (the link on development data); development data only."""
    proto = json.loads((s10.RESEARCH / "protocol.json").read_text())
    s10.guard(s10.container_cost(120, 1, 4), "B1 plan (D16)")
    plan = b1_plan_remote.remote()
    _record("bottleneck B1 plan (D16)", plan, spec={"cpu": 1.0, "memory_gib": 4})
    recorded = sum(p["recorded_seconds"] for p in plan["parts"])
    jobs = [(p["dive"], p["part"], c, p["n_chunks"], tag, proto["structure_prior"])
            for p in plan["parts"] for c in range(p["n_chunks"])]
    estimate = s10.container_cost(recorded * B1_SECONDS_PER_RECORDED_S, 1, 6) + s10.container_cost(600, 1, 6) + \
        s10.container_cost(300, 2, 8)
    print(f"B1: {len(jobs)} jobs over {recorded:.0f} recorded s; guard estimate ${estimate:.3f}")
    s10.guard(estimate, "bottleneck B1 + B3 (D16)")
    link_call = b3_remote.spawn(tag)
    reports, failed = _gather(list(b1_remote.starmap(jobs, return_exceptions=True)), jobs)
    for r in reports:
        _record(f"bottleneck B1 {r['dive']} {r['part']} chunk {r['chunk']}", r, spec={"cpu": 1.0, "memory_gib": 6})
    link = link_call.get()
    _record("bottleneck B3 link", link, spec={"cpu": 1.0, "memory_gib": 6})
    link.pop("seconds", None)
    s10.write_json(s10.RESULTS / "bottleneck_b3_link.json", link)
    if failed:
        print("B1 incomplete: not summarizing")
        return
    summary = b1_summary_remote.remote(tag)
    _record("bottleneck B1 summary", summary, spec={"cpu": 2.0, "memory_gib": 8})
    summary.pop("seconds", None)
    summary["jobs"] = [{k: r[k] for k in ("dive", "part", "chunk", "probes", "recorded_seconds", "cpu_flags")}
                       for r in reports]
    s10.write_json(s10.RESULTS / "bottleneck_b1_coupling.json", summary)
    for key, value in summary["contrasts"].items():
        if isinstance(value, dict) and "estimate" in value:
            print(key, value["estimate"], [value["low"], value["high"]], value["clips"])


# D16 §2, B2 (experiments/stage_10_bottleneck.py): flexible predictors; training dives and development targets only

b2_image = _with_project(modal.Image.debian_slim(python_version="3.12")
                         .apt_install("libgomp1")
                         .pip_install(*PINS, "lightgbm")            # version recorded in every report (D16)
                         .env({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}))
B2_SHIFTS_LOCAL = (-1.0, -0.5, -0.25, 0.25, 0.5, 1.0)              # = the protocol's offset_shifts_s (checked below)


def _b2_settings():
    """(direction, shift, robust, models) of every B2 training setting (D16 §2)."""
    out = [("camera_to_sonar", 0.0, False, None), ("sonar_to_camera", 0.0, False, None),
           ("camera_to_sonar", 0.0, True, ["S", "SX_e2"])]
    out += [("camera_to_sonar", s, False, ["SX_e1", "SX_e2"]) for s in B2_SHIFTS_LOCAL]
    return out


@app.function(image=b2_image, cpu=4.0, memory=16 * 1024, timeout=10800, max_containers=9, volumes={DATA: volume})
def b2_train_remote(direction, shift, tag, robust, names):
    _project()
    import experiments.stage_10_bottleneck as bn
    volume.reload()
    out = bn.b2_train_job(direction, shift, tag, robust, names)
    volume.commit()
    return out


@app.function(image=b2_image, cpu=2.0, memory=8 * 1024, timeout=10800, max_containers=18, volumes={DATA: volume})
def b2_eval_remote(direction, shift, tag, dive, part, robust):
    _project()
    import experiments.stage_10_bottleneck as bn
    volume.reload()
    out = bn.b2_eval_job(direction, shift, tag, dive, part, robust)
    volume.commit()
    return out


@app.function(image=b2_image, cpu=2.0, memory=8 * 1024, timeout=3600, max_containers=1, volumes={DATA: volume})
def b2_summary_remote(tag):
    start = time.time()
    _project()
    import experiments.stage_10_bottleneck as bn
    volume.reload()
    results = [json.loads(p.read_text()) for p in sorted((bn.OUT / tag / "b2" / "eval").glob("*.json"))]
    out = bn.b2_summary(results)
    out["files"] = len(results)
    out["seconds"] = time.time() - start
    return out


@app.local_entrypoint()
def bottleneck_b2(tag: str = "d16", outstanding_usd: float = 0.0):
    """D16 §2 B2: does the recorded data carry camera->sonar (and sonar->camera) information that a flexible predictor
    can use? Trains on the measured-sync training dives (plus the assumed-sync ones in a robustness row), scores the
    two development parts. outstanding_usd: the projected cost of jobs still running (counted by the guard)."""
    proto = json.loads((s10.RESEARCH / "protocol.json").read_text())
    assert tuple(proto["offset_shifts_s"]) == B2_SHIFTS_LOCAL, "the protocol's shift points changed"
    settings = _b2_settings()
    train_estimate = s10.container_cost(2700, 4, 16, containers=len(settings))
    eval_estimate = s10.container_cost(1800, 2, 8, containers=len(settings) * len(B1_TARGETS_LOCAL))
    estimate = train_estimate + eval_estimate + s10.container_cost(600, 2, 8) + float(outstanding_usd)
    print(f"B2: {len(settings)} training settings, {len(settings) * len(B1_TARGETS_LOCAL)} scoring jobs; "
          f"guard estimate ${estimate:.3f} (including ${float(outstanding_usd):.3f} outstanding)")
    s10.guard(estimate, "bottleneck B2 (D16)")
    jobs = [(d, s, tag, r, n) for d, s, r, n in settings]
    trained, failed = _gather(list(b2_train_remote.starmap(jobs, return_exceptions=True)), jobs)
    for r in trained:
        _record(f"bottleneck B2 train {r['setting']}", r, spec={"cpu": 4.0, "memory_gib": 16})
    if failed:
        print("B2 training incomplete: not scoring")
        return
    eval_jobs = [(d, s, tag, dive, part, r) for d, s, r, _ in settings for dive, part in B1_TARGETS_LOCAL]
    scored, failed = _gather(list(b2_eval_remote.starmap(eval_jobs, return_exceptions=True)), eval_jobs)
    for r in scored:
        _record(f"bottleneck B2 score {r['setting']} {r['dive']} {r['part']}", r, spec={"cpu": 2.0, "memory_gib": 8})
    if failed:
        print("B2 scoring incomplete: not summarizing")
        return
    summary = b2_summary_remote.remote(tag)
    _record("bottleneck B2 summary", summary, spec={"cpu": 2.0, "memory_gib": 8})
    summary.pop("seconds", None)
    summary["training"] = [{k: r[k] for k in ("setting", "models", "lightgbm", "cpu_flags")} for r in trained]
    summary["scoring_jobs"] = [{k: r[k] for k in ("setting", "dive", "part", "probes", "cpu_flags")} for r in scored]
    s10.write_json(s10.RESULTS / "bottleneck_b2_information.json", summary)
    for key, value in summary["contrasts"].items():
        if isinstance(value, dict) and "estimate" in value and key.endswith("|all"):
            print(key, value["estimate"], [value["low"], value["high"]], value["clips"])


# ----------------------------------------------------------------------------- D16: post hoc checks

@app.function(cpu=1.0, memory=6 * 1024, timeout=1800, max_containers=1, volumes={DATA: volume})
def d16_checks_remote(tag, labels):
    """Checks on the diagnostic and the demonstration, after B2 and the rebuild: B1 and B2 cell counts, the origin
    of the mismatched partners, and how often the leading hypotheses predict different events in each sequence."""
    start = time.time()
    _project()
    import experiments.stage_10_bottleneck as bn
    import experiments.stage_10_demo as demo
    import experiments.stage_10_run as run
    volume.reload()
    b1 = [json.loads(p.read_text()) for p in sorted((bn.OUT / tag / "b1").glob("*.json"))]
    b2 = [json.loads(p.read_text()) for p in sorted((bn.OUT / tag / "b2" / "eval").glob("*_+0_*.json"))]
    pool = [run.load_part(d, p) for d, p in bn.TARGETS]
    mapping, partner_summary = run.select_partners(pool, pool)
    out = bn.checks(b1, b2, pool, mapping)
    out["partner_summary"] = partner_summary
    out["b2_files"] = [p["setting"] + " " + p["dive"] + " " + p["part"] for p in b2]
    out["demo_agreement"] = {label: demo.agreement(json.loads((Path(DATA) / "demo" / label / "data.json").read_text()))
                             for label in labels}
    out["diff_min"] = demo.DIFF_MIN
    out["seconds"] = time.time() - start
    return out


@app.local_entrypoint()
def d16_checks(tag: str = "d16"):
    """Run the D16 checks (cheap) and write results/stage_10/bottleneck_checks.json."""
    s10.guard(s10.container_cost(300, 1, 6), "D16 checks")
    report = d16_checks_remote.remote(tag, list(DEMO_LABELS_LOCAL))
    _record("D16 checks", report, spec={"cpu": 1.0, "memory_gib": 6})
    report.pop("seconds", None)
    s10.write_json(s10.RESULTS / "bottleneck_checks.json", report)
    print(json.dumps({k: v for k, v in report.items() if k != "b2_files"}, indent=1)[:4000])


@app.function(cpu=1.0, memory=6 * 1024, timeout=1200, max_containers=1, volumes={DATA: volume})
def d16_levels_remote(tag):
    """Post hoc (D16 addendum): the engine's absolute scores next to B2's, on the same withheld cells."""
    start = time.time()
    _project()
    import experiments.stage_10_bottleneck as bn
    volume.reload()
    b1 = [json.loads(p.read_text()) for p in sorted((bn.OUT / tag / "b1").glob("*.json"))]
    b2 = [json.loads(p.read_text()) for p in sorted((bn.OUT / tag / "b2" / "eval").glob("*_+0_*.json"))]
    return {"directions": bn.levels(b1, b2), "b1_files": len(b1),
            "b2_files": sorted(p["setting"] + " " + p["dive"] + " " + p["part"] for p in b2),
            "seconds": time.time() - start}


@app.local_entrypoint()
def d16_levels(tag: str = "d16"):
    """Write results/stage_10/bottleneck_levels.json (post hoc; cheap)."""
    s10.guard(s10.container_cost(300, 1, 6), "D16 levels")
    report = d16_levels_remote.remote(tag)
    _record("D16 levels", report, spec={"cpu": 1.0, "memory_gib": 6})
    report.pop("seconds", None)
    s10.write_json(s10.RESULTS / "bottleneck_levels.json", report)
    print(json.dumps(report, indent=1)[:4000])


# ----------------------------------------------------------------------------- D16 §1: screenshots on Modal

shot_image = (modal.Image.debian_slim(python_version="3.12")
              .pip_install("playwright==1.48.0")
              .run_commands("playwright install --with-deps chromium")
              .add_local_dir(str(ROOT / "experiments" / "stage_10_demo_site"), "/root/site"))


def _shot_step(steps):
    """The step to show: the first in-clip lead change, else the middle of the scored clip."""
    scored = [i for i, s in enumerate(steps) if s.get("in_clip") and s.get("revision")]
    changes = [i for i in scored if steps[i].get("lead_change")]
    return changes[0] if changes else (scored[len(scored) // 2] if scored else 0)


@app.function(image=shot_image, cpu=2.0, memory=4 * 1024, timeout=900, max_containers=1, volumes={DATA: volume})
def demo_shots_remote(labels):
    """D16 §1's check: a headless browser opens the built page from the Volume's static files (no sign-in, no
    deployment) and returns a few small JPEG screenshots with any console errors."""
    import functools
    import http.server
    import socketserver
    import tempfile
    import threading
    from playwright.sync_api import sync_playwright
    start = time.time()
    volume.reload()
    root = Path(tempfile.mkdtemp())
    for name in ("index.html", "app.js", "style.css"):
        (root / name).write_bytes((Path("/root/site") / name).read_bytes())
    (root / "summary.json").symlink_to(Path(DATA) / "demo" / "summary.json")
    (root / "seq").mkdir()
    for label in labels:
        (root / "seq" / label).symlink_to(Path(DATA) / "demo" / label)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/index.html"
    steps = {label: _shot_step(json.loads((Path(DATA) / "demo" / label / "data.json").read_text())["steps"])
             for label in labels}
    shots, errors = {}, []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for scheme in ("dark", "light"):
            context = browser.new_context(viewport={"width": 1440, "height": 900}, color_scheme=scheme,
                                          device_scale_factor=1)
            page = context.new_page()
            page.on("console", lambda m: errors.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.goto(url, wait_until="networkidle")
            for label in (labels if scheme == "dark" else labels[:1]):
                page.click(f'#sequences button[data-label="{label}"]')
                page.wait_for_function(f'state.data && state.label === "{label}"', timeout=60000)
                page.evaluate('n => { const s = document.getElementById("scrub"); s.value = n; '
                              's.dispatchEvent(new Event("input")); }', steps[label])
                page.wait_for_function('document.getElementById("camera-image").complete && '
                                       'document.getElementById("sonar-image").complete', timeout=30000)
                page.wait_for_timeout(800)
                shots[f"{scheme}_{label}"] = page.screenshot(type="jpeg", quality=72)
                if scheme == "dark" and label == labels[0]:
                    shots[f"{scheme}_{label}_full"] = page.screenshot(type="jpeg", quality=60, full_page=True)
            context.close()
        browser.close()
    server.shutdown()
    return {"shots": shots, "steps": steps, "errors": errors[:50], "seconds": time.time() - start}


@app.local_entrypoint()
def demo_shots(folder: str = ""):
    """D16 §1: screenshots of the built page, taken on Modal. A few small JPEGs go to `folder`, a scratch directory
    outside the repository (the author's own check; not part of the record)."""
    out = Path(folder).resolve() if folder else None
    if out is None or out == ROOT or ROOT in out.parents:
        raise SystemExit("give --folder: a scratch directory outside the repository")
    s10.guard(s10.container_cost(600, 2, 4), "demo screenshots (D16)")
    report = demo_shots_remote.remote(list(DEMO_LABELS_LOCAL))
    _record("demo screenshots (D16)", report, spec={"cpu": 2.0, "memory_gib": 4})
    out.mkdir(parents=True, exist_ok=True)
    for name, data in report["shots"].items():
        (out / f"{name}.jpg").write_bytes(data)
        print(name, len(data), "bytes")
    print("steps:", report["steps"])
    print("console:", report["errors"] or "no errors or warnings")
