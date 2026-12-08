"""Integrated Stages 9.3-9.8 on Modal: training of the learned trunk (WorldTrunk), one GPU call per (arm, seed).

Approved by the user on 2026-12-07 ("Approve, train on Modal"), under the campaign cap of $3.00
(experiments/stage_9_integrated_train.py BUDGET_USD). Data checks, calibration, the test run and every verify stay on
the Mac.

Holds no seed literal. Every job (arm, seed), expected digest and code pin arrives in the staged inputs, written on the
Mac by experiments/stage_9_integrated_train.py --stage-inputs and uploaded to this campaign's volume.

Usage, from the repository root, with the Modal CLI (already logged in). <w> is a local workspace folder outside the
repository, holding the staged inputs in <w>/inputs:
  modal volume put open-sea-stage-9-integrated <w>/inputs /inputs/<name>
  modal run experiments/stage_9_integrated_modal.py::probe --inputs <name> --report <w>/probe.json
  modal run --detach experiments/stage_9_integrated_modal.py::train --inputs <name> --run <run> --report <w>/training.json
  mkdir <w>/run && modal volume get open-sea-stage-9-integrated /runs/<run>/ <w>/run/
Then experiments/stage_9_integrated_train.py --collect results/stage_9_integrated/<run> --modal <w>.

**Data.** The training and validation arrays are the ones Stage 9.2 placed on its own volume (open-sea-stage-9-2,
/arrays/full_v1), mounted here and only read. Every training call re-hashes them against Stage 9.1's stored digests
(staged as `expected`) before training, and refuses on any difference.

**Checks in every call:** the image's versions, the GPU, the pinned code (the training-side src modules and this
script), the arrays, the coverage map and the job's initial weights. Modal retries a training call from scratch on any
failure, up to twice; each start is a line in trunk_<arm>_seed<seed>.attempts. A run name that exists is refused.
Training is not claimed to be bit-reproducible (TF32 and cuDNN autotuning are on, as the protocol states).

Local entrypoints use the standard library only (the Modal CLI's Python has neither numpy nor torch).
"""
import json
from pathlib import Path
import time

import modal

ROOT = Path(__file__).resolve().parents[1]
NAME = "open-sea-stage-9-integrated"          # the app and this campaign's volume (inputs and runs)
DATA_92 = "open-sea-stage-9-2"                # Stage 9.2's volume: the arrays are read from it, never written
ARRAYS_92 = "/arrays/full_v1"
COMPUTE = {"platform": "Modal", "gpu": "L4", "gpu_name": "NVIDIA L4", "cpu": 2, "memory_gib": 16, "python": "3.12",
           "numpy": "2.5.5", "torch": "2.15.0"}  # must equal the staged protocol's compute block
GIB = 1024
PROJECT = "/root/project"
DATA = "/data"
DATA_READ = "/data92"
ARRAY_KEYS = ("frames", "masks", "features", "occupancy", "regions", "positions")
SCRIPT = "experiments/stage_9_integrated_modal.py"
STARTUP_ALLOWANCE_SECONDS = 60                # added to each call's measured seconds for the cost estimate

image = (modal.Image.debian_slim(python_version=COMPUTE["python"])
         .pip_install(f"numpy=={COMPUTE['numpy']}", f"torch=={COMPUTE['torch']}")
         .add_local_dir(ROOT / "src", f"{PROJECT}/src", ignore=["**/__pycache__/**"]))
volume = modal.Volume.from_name(NAME, create_if_missing=True)
volume_92 = modal.Volume.from_name(DATA_92)
app = modal.App(NAME, image=image)


# ----------------------------------------------------------------------------- remote helpers

def _project():
    import sys
    if PROJECT not in sys.path:
        sys.path.insert(0, PROJECT)


def _inputs(name):
    import numpy as np
    folder = Path(DATA) / "inputs" / name
    inputs = json.loads((folder / "inputs.json").read_text())
    staged = {key: inputs["settings"]["compute"].get(key) for key in COMPUTE}
    if staged != COMPUTE:
        raise RuntimeError(f"the staged protocol's compute block differs from this script's: {staged}")
    return inputs, np.load(folder / "coverage.npy")


def _environment():
    import platform
    import numpy
    import torch
    out = {"python": platform.python_version(), "platform": platform.platform(), "machine": platform.machine(),
           "numpy": str(numpy.__version__), "torch": str(torch.__version__)}
    if torch.cuda.is_available():
        out.update(cuda=str(torch.version.cuda), cudnn=int(torch.backends.cudnn.version()),
                   gpu=str(torch.cuda.get_device_name(0)))
    return out


def _check_environment(environment, gpu):
    expected = {key: COMPUTE[key] for key in ("numpy", "torch")}
    if {key: environment[key].split("+")[0] for key in expected} != expected:
        raise RuntimeError(f"the image's versions differ from the protocol: {environment}")
    if not environment["python"].startswith(COMPUTE["python"] + "."):
        raise RuntimeError(f"the image's Python differs from the protocol: {environment['python']}")
    if gpu and environment.get("gpu") != COMPUTE["gpu_name"]:
        raise RuntimeError(f"not on an {COMPUTE['gpu_name']}: {environment.get('gpu')}")


def _digests(data):
    """Stage 9.1's digests of one part (experiments/stage_9_1_train.py sonar_hashes and camera_hashes)."""
    import numpy as np
    from src.underwater_benchmark import array_sha256
    return {"sonar": {"arrays": array_sha256(data["features"], data["occupancy"], data["regions"]),
                      "conditions": array_sha256(np.frombuffer(json.dumps(data["conditions"]).encode(),
                                                               dtype=np.uint8)),
                      "positions": array_sha256(data["positions"])},
            "camera": {"frames_masks": array_sha256(data["frames"], data["masks"])}}


def _load_part(folder, part):
    import numpy as np
    data = {key: np.load(folder / f"{part}_{key}.npy") for key in ARRAY_KEYS}
    data["conditions"] = json.loads((folder / f"{part}_conditions.json").read_text())
    return data


def _write(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=1) + "\n")


def _plain(value):
    return json.loads(json.dumps(value))


def _code_digests(names, root):
    import hashlib
    out = {}
    for name in names:
        path = Path(__file__) if name == SCRIPT else Path(root) / name
        out[name] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    return out


def _check_code(pins, root):
    found = _code_digests(pins, root)
    changed = sorted(name for name in pins if found[name] != pins[name])
    if changed:
        raise RuntimeError(f"the code differs from the staged pins: {changed}")
    return found


# ----------------------------------------------------------------------------- remote functions

@app.function(cpu=2, memory=4 * GIB, volumes={DATA: volume}, timeout=900)
def probe_remote(name):
    """The image's environment and every staged job's initial weights, against the Mac's digests (CPU only)."""
    _project()
    from src.underwater_shared_latent import state_digest
    from src.underwater_world_trunk import initial_trunk
    environment = _environment()
    _check_environment(environment, gpu=False)
    inputs, _ = _inputs(name)
    code = _check_code(inputs["code_sha256"], PROJECT)
    arms = inputs["settings"]["arms"]
    initial = {f"{arm}_{seed}": state_digest(initial_trunk(int(seed), arms[arm]).state_dict())
               for arm, seed in inputs["jobs"]}
    report = {"environment": environment, "initial_sha256": initial,
              "initial_weights_identical": initial == inputs["initial_sha256"], "code_sha256": code}
    _write(Path(DATA) / "inputs" / name / "probe_report.json", report)
    volume.commit()
    return _plain(report)


@app.function(gpu=COMPUTE["gpu"], cpu=COMPUTE["cpu"], memory=COMPUTE["memory_gib"] * GIB,
              volumes={DATA: volume, DATA_READ: volume_92}, timeout=4 * 3600,
              retries=modal.Retries(max_retries=2, initial_delay=10.0))
def train_remote(name, run, arm, seed):
    """Train one (arm, seed) job on Stage 9.2's arrays and save its checkpoint, log, report and attempts in
    /runs/<run>."""
    started = time.time()
    _project()
    import hashlib
    import torch
    from src.underwater_benchmark import array_sha256
    from src.underwater_grammar import CANVAS
    from src.underwater_shared_latent import box_masks, state_digest
    from src.underwater_world_trunk import checkpoint_record, initial_trunk, train_trunk
    environment = _environment()
    _check_environment(environment, gpu=True)
    inputs, coverage = _inputs(name)
    settings, seed = inputs["settings"], int(seed)
    backends = settings["compute"]["backends"]
    torch.backends.cuda.matmul.allow_tf32 = backends["tf32_matmul"]
    torch.backends.cudnn.allow_tf32 = backends["tf32_cudnn"]
    torch.backends.cudnn.deterministic = backends["cudnn_deterministic"]
    torch.backends.cudnn.benchmark = backends["cudnn_benchmark"]
    code = _check_code(inputs["code_sha256"], PROJECT)
    if [arm, seed] not in [[a, int(s)] for a, s in inputs["jobs"]]:
        raise ValueError(f"job ({arm}, {seed}) is not staged")
    run_dir = Path(DATA) / "runs" / run
    run_dir.mkdir(parents=True, exist_ok=True)
    stem = f"trunk_{arm}_seed{seed}"
    log_path = run_dir / f"{stem}.log"
    earlier = log_path.read_text() if log_path.exists() else ""
    lines = []

    def log(message):
        lines.append(f"[{time.strftime('%H:%M:%S')}] {message}")
        print(lines[-1], flush=True)
        log_path.write_text(earlier + "\n".join(lines) + "\n")

    folder = Path(DATA_READ) / ARRAYS_92.strip("/")
    data = {part: _load_part(folder, part) for part in ("train", "validation")}
    digests = {part: _digests(data[part]) for part in data}
    if digests != inputs["expected"]:
        raise AssertionError("the arrays on Stage 9.2's volume do not hash to Stage 9.1's digests")
    if array_sha256(coverage) != inputs["coverage_sha256"]:
        raise AssertionError("the staged coverage map does not hash to the Mac's")
    staged_initial = inputs["initial_sha256"][f"{arm}_{seed}"]
    if state_digest(initial_trunk(seed, settings["arms"][arm]).state_dict()) != staged_initial:
        raise AssertionError(f"({arm}, {seed})'s initial weights differ from the Mac's")
    attempts = run_dir / f"{stem}.attempts"
    previous = attempts.read_text().splitlines() if attempts.exists() else []
    attempts.write_text("\n".join([*previous, time.strftime("%Y-%m-%d %H:%M:%S")]) + "\n")
    volume.commit()
    log(f"{arm} seed {seed} attempt {len(previous) + 1} on {environment.get('gpu')} (torch {environment['torch']}, "
        f"CUDA {environment.get('cuda')}); arrays, coverage map and initial weights checked "
        f"({time.time() - started:.0f} s)")
    boxes = box_masks(data["validation"]["positions"], data["validation"]["masks"], CANVAS,
                      settings["selection"]["dilation"])
    model, history, best, initial = train_trunk(seed, data["train"], data["validation"], boxes, settings,
                                                settings["arms"][arm], coverage, torch.device("cuda"), log=log)
    if state_digest(initial) != staged_initial:
        raise AssertionError(f"({arm}, {seed}) trained from other initial weights than the Mac's")
    path = run_dir / f"{stem}.pt"
    torch.save(checkpoint_record(seed, arm, settings["arms"][arm], best, history, initial, model,
                                 settings["experience"]), path)
    seconds = time.time() - started
    report = {"arm": arm, "seed": seed, "attempts": len(previous) + 1, "environment": environment,
              "code_sha256": code, "data_digests": digests, "data_identical": digests == inputs["expected"],
              "initial_sha256": state_digest(initial), "selected_sha256": state_digest(best["state"]),
              "checkpoint_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
              "selected_epoch": best["epoch"], "selected_validation": best["scores"], "seconds": seconds,
              "billed_seconds": seconds + STARTUP_ALLOWANCE_SECONDS,
              "backends": {"tf32_matmul": torch.backends.cuda.matmul.allow_tf32,
                           "tf32_cudnn": torch.backends.cudnn.allow_tf32,
                           "cudnn_deterministic": torch.backends.cudnn.deterministic,
                           "cudnn_benchmark": torch.backends.cudnn.benchmark}}
    _write(run_dir / f"{stem}.json", report)
    log(f"{arm} seed {seed} done: selected epoch {best['epoch']} ({seconds:.0f} s)")
    volume.commit()
    return _plain(report)


@app.function(cpu=1, volumes={DATA: volume}, timeout=13 * 3600)
def train_all_remote(name, run):
    """Spawn one training call per staged job and wait for every one (the call a detached run keeps alive)."""
    inputs = json.loads((Path(DATA) / "inputs" / name / "inputs.json").read_text())
    _check_code(inputs["code_sha256"], PROJECT)
    jobs = [(arm, int(seed)) for arm, seed in inputs["jobs"]]
    calls = [train_remote.spawn(name, run, arm, seed) for arm, seed in jobs]
    results, failures = [], []
    for job, call in zip(jobs, calls):
        try:
            results.append(call.get())
        except Exception as error:
            failures.append({"job": list(job), "error": repr(error)})
    if failures:
        raise RuntimeError(f"training calls failed: {failures}")
    return results


@app.function(cpu=1, volumes={DATA: volume}, timeout=300)
def staged_remote(name, run=""):
    inputs = json.loads((Path(DATA) / "inputs" / name / "inputs.json").read_text())
    return {"jobs": inputs["jobs"], "code_sha256": inputs["code_sha256"],
            "run_exists": bool(run) and (Path(DATA) / "runs" / run).exists()}


# ----------------------------------------------------------------------------- local entrypoints (standard library only)

@app.local_entrypoint()
def probe(inputs: str, report: str):
    _check_code(staged_remote.remote(inputs)["code_sha256"], ROOT)
    result = probe_remote.remote(inputs)
    _write(report, result)
    print(json.dumps({k: result[k] for k in ("initial_weights_identical", "environment")}, indent=1))


@app.local_entrypoint()
def train(inputs: str, run: str, report: str):
    staged = staged_remote.remote(inputs, run)
    if staged["run_exists"]:
        raise FileExistsError(f"/runs/{run} exists on the volume; train into a new run name")
    _check_code(staged["code_sha256"], ROOT)
    results = train_all_remote.remote(inputs, run)
    _write(report, results)
    print(json.dumps([{k: r[k] for k in ("arm", "seed", "selected_epoch", "seconds", "data_identical")}
                      for r in results], indent=1))
