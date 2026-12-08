"""Stage 9.2 on Modal: the reproducibility probe, the training episodes, and SharedLatentNet training, one GPU call per
seed.

Approved by the user on 2026-12-07 ("Approve, train on Modal"): training may run on Modal GPUs, paid with the user's
credits. Data checks, the test run and every verify stay on the Mac.

Holds no seed literal. Every seed, shape and expected digest arrives in the staged inputs, written on the Mac by
experiments/stage_9_2_train.py --stage-inputs and uploaded to the volume.

Usage, from the repository root, with the Modal CLI (already logged in). <w> is a local workspace folder outside the
repository, holding the staged inputs in <w>/inputs:
  modal volume put open-sea-stage-9-2 <w>/inputs /inputs/<name>
  modal run experiments/stage_9_2_modal.py::probe --inputs <name> --report <w>/probe.json
  modal run experiments/stage_9_2_modal.py::generate --inputs <name> --report <w>/generation.json
  modal run --detach experiments/stage_9_2_modal.py::train --inputs <name> --run <run> --report <w>/training.json
  mkdir <w>/run && modal volume get open-sea-stage-9-2 /runs/<run>/ <w>/run/
Then experiments/stage_9_2_train.py --collect results/stage_9_2/<run> --modal <w>. The per-seed reports in the run
folder are the record; <w>/training.json exists only if the local client outlives a detached run.

**Bit-exactness**
- probe: renders the staged probe episodes, the coverage map and each seed's initial weights, and compares their
  digests with the Mac's.
- generate: renders every training and validation episode and keeps them only if they hash to the expected digests.
  Otherwise the Mac's arrays are uploaded to the same place (experiments/stage_9_2_train.py --export-arrays).
- train: re-hashes the arrays, the coverage map and the seed's initial weights before training, with TF32 off and
  deterministic cuDNN. The Mac's verify re-scores the selected weights on MPS within a pre-stated tolerance. Training
  itself is not claimed to be bit-reproducible: not every CUDA backward kernel is deterministic, so a retried call may
  select different weights.
- retries: Modal retries a training call from scratch on any failure, up to twice. Each start that passes the checks
  adds a line to shared_seed<seed>.attempts, the log keeps every attempt's lines, and the report counts the attempts.
  The train entrypoint refuses a run name that already exists on the volume.
- detached runs: Modal keeps alive only the last function a detached local entrypoint triggered if the Mac disconnects.
  The train entrypoint therefore makes one call, train_all_remote, which spawns and awaits every seed's training call.
- code: every call, and every local entrypoint before it launches one, hashes all of src/ and this script against the
  pins staged on the Mac, and refuses on any difference. The reports carry the hashes.

Local entrypoints use the standard library only, because the Modal CLI's own Python has neither numpy nor torch. The
image pins the Mac's versions.
"""
import json
from pathlib import Path
import time

import modal

ROOT = Path(__file__).resolve().parents[1]
NAME = "open-sea-stage-9-2"                 # the app and the volume
COMPUTE = {"platform": "Modal", "gpu": "L4", "gpu_name": "NVIDIA L4", "python": "3.12", "numpy": "2.5.5",
           "torch": "2.15.0"}                # must equal the staged protocol's compute block
GENERATION_CPUS = 16
GIB = 1024                                  # Modal memory is in MiB
PROJECT = "/root/project"
DATA = "/data"
ARRAY_KEYS = ("frames", "masks", "features", "occupancy", "regions", "positions")
SCRIPT = "experiments/stage_9_2_modal.py"

image = (modal.Image.debian_slim(python_version=COMPUTE["python"])
         .pip_install(f"numpy=={COMPUTE['numpy']}", f"torch=={COMPUTE['torch']}")
         .add_local_dir(ROOT / "src", f"{PROJECT}/src", ignore=["**/__pycache__/**"]))
volume = modal.Volume.from_name(NAME, create_if_missing=True)
app = modal.App(NAME, image=image)


# ----------------------------------------------------------------------------- remote helpers (numpy and torch inside)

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
    shapes = {key: np.load(folder / f"{key}.npy") for key in ("library", "validation_shapes")}
    return inputs, shapes, np.load(folder / "coverage.npy")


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


def _joint_episode(task):
    """experiments/stage_9_1_train.py joint_episode_task, with the same src functions (the experiments folder is not
    in the image). The digests prove the arrays equal."""
    from dataclasses import asdict
    import numpy as np
    from src.underwater_benchmark import training_optics
    from src.underwater_environment_v2 import render_sensor_v2
    from src.underwater_sonar_imagination import grammar_episode, render_grammar_episode
    seed, index, shape = task
    features, occupancy, regions, condition, positions = render_grammar_episode(seed, index, shape)
    latent = grammar_episode(seed, index, shape)
    if not np.array_equal(np.asarray(latent.occupancy, dtype=bool), occupancy):
        raise AssertionError("the camera and the sonar must see the same latent episode")
    packet = render_sensor_v2(latent, training_optics(seed, index))
    return packet.frames, packet.masks, features, occupancy, regions, asdict(condition), positions


def _render(seed, shapes, workers=GENERATION_CPUS):
    """experiments/stage_9_1_train.py joint_dataset: episodes 0..len(shapes)-1 of the draws of `seed`."""
    from multiprocessing import get_context
    import numpy as np
    count = len(shapes)
    data = {"frames": np.zeros((count, 12, 64, 64, 3), dtype=np.float32),
            "masks": np.zeros((count, 12, 64, 64), dtype=bool),
            "features": np.zeros((count, 12, 64, 64, 3), dtype=np.float32),
            "occupancy": np.zeros((count, 12, 64, 64), dtype=bool),
            "regions": np.zeros((count, 12, 64, 64), dtype=np.int8),
            "positions": np.zeros((count, 12, 2), dtype=np.int64), "conditions": []}
    with get_context("fork").Pool(workers) as pool:
        tasks = [(int(seed), i, shapes[i]) for i in range(count)]
        for i, (fr, ma, fe, oc, re, co, po) in enumerate(pool.imap(_joint_episode, tasks, chunksize=16)):
            data["frames"][i], data["masks"][i], data["features"][i] = fr, ma, fe
            data["occupancy"][i], data["regions"][i], data["positions"][i] = oc, re, po
            data["conditions"].append(co)
    return data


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
    """A JSON round trip, so a returned value never needs numpy or torch to unpickle on the Mac's Modal CLI."""
    return json.loads(json.dumps(value))


def _code_digests(names, root):
    """SHA-256 of each pinned file: src/<file> under root, and this script itself."""
    import hashlib
    out = {}
    for name in names:
        path = Path(__file__) if name == SCRIPT else Path(root) / name
        out[name] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    return out


def _check_code(pins, root):
    """Raise unless every pinned file (all of src/ and this script, staged on the Mac) hashes to its pin."""
    found = _code_digests(pins, root)
    changed = sorted(name for name in pins if found[name] != pins[name])
    if changed:
        raise RuntimeError(f"the code differs from the staged pins: {changed}")
    return found


# ----------------------------------------------------------------------------- remote functions

@app.function(cpu=GENERATION_CPUS, memory=8 * GIB, volumes={DATA: volume}, timeout=1800)
def probe_remote(name):
    """Digests of the probe episodes, the coverage map and each seed's initial weights, against the Mac's."""
    _project()
    from src.underwater_benchmark import array_sha256
    from src.underwater_shared_latent import initial_state, state_digest
    from src.underwater_sonar import DEFAULT_POSE, SonarConfig
    from src.underwater_sonar_perception import coverage_map
    environment = _environment()
    _check_environment(environment, gpu=False)
    inputs, shapes, _ = _inputs(name)
    code = _check_code(inputs["code_sha256"], PROJECT)
    probe = inputs["probe"]
    started = time.time()
    digests = _digests(_render(probe["seed"], shapes["library"][:probe["episodes"]]))
    initial = {seed: state_digest(initial_state(int(seed), inputs["settings"]["network"]["width"]))
               for seed in inputs["initial_sha256"]}
    coverage = array_sha256(coverage_map(DEFAULT_POSE, SonarConfig()))
    report = {"environment": environment, "episodes": probe["episodes"], "seconds": time.time() - started,
              "episodes_identical": digests == probe["expected"], "coverage_identical": coverage == probe["coverage_sha256"],
              "initial_weights_identical": initial == inputs["initial_sha256"], "digests": digests,
              "initial_sha256": initial, "coverage_sha256": coverage, "code_sha256": code}
    _write(Path(DATA) / "inputs" / name / "probe_report.json", report)
    volume.commit()
    return _plain(report)


@app.function(cpu=GENERATION_CPUS, memory=32 * GIB, volumes={DATA: volume}, timeout=3600)
def generate_remote(name):
    """Render every training and validation episode; keep each part only if it hashes to the expected digests."""
    _project()
    import numpy as np
    environment = _environment()
    _check_environment(environment, gpu=False)
    inputs, shapes, _ = _inputs(name)
    code = _check_code(inputs["code_sha256"], PROJECT)
    folder = Path(DATA) / "arrays" / name
    folder.mkdir(parents=True, exist_ok=True)
    report = {"environment": environment, "source": "generated on Modal", "digests": {}, "identical": {},
              "seconds": {}, "code_sha256": code}
    for part in ("train", "validation"):
        spec = inputs["data"][part]
        started = time.time()
        data = _render(spec["seed"], shapes[spec["shapes"]][:spec["episodes"]])
        report["digests"][part] = _digests(data)
        report["identical"][part] = report["digests"][part] == inputs["expected"][part]
        if report["identical"][part]:
            for key in ARRAY_KEYS:
                np.save(folder / f"{part}_{key}.npy", data[key])
            (folder / f"{part}_conditions.json").write_text(json.dumps(data["conditions"]))
        report["seconds"][part] = time.time() - started
        del data
    _write(folder / "generation_report.json", report)
    volume.commit()
    return _plain(report)


@app.function(gpu=COMPUTE["gpu"], cpu=4, memory=32 * GIB, volumes={DATA: volume}, timeout=4 * 3600,
              retries=modal.Retries(max_retries=2, initial_delay=10.0))
def train_remote(name, run, seed):
    """Train one seed on the arrays in /arrays/<name> and save its checkpoint, log, report and attempts in /runs/<run>.
    Before training: the arrays, the coverage map and the seed's initial weights must hash to the Mac's."""
    _project()
    import hashlib
    import torch
    from src.underwater_benchmark import array_sha256
    from src.underwater_grammar import CANVAS
    from src.underwater_shared_latent import box_masks, checkpoint_record, initial_state, state_digest, train_shared
    environment = _environment()
    _check_environment(environment, gpu=True)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    inputs, _, coverage = _inputs(name)
    code = _check_code(inputs["code_sha256"], PROJECT)
    settings, seed = inputs["settings"], int(seed)
    if seed not in settings["training"]["seeds"]:
        raise ValueError(f"seed {seed} is not in the staged protocol")
    run_dir = Path(DATA) / "runs" / run
    run_dir.mkdir(parents=True, exist_ok=True)
    log_path = run_dir / f"shared_seed{seed}.log"
    earlier = log_path.read_text() if log_path.exists() else ""     # a retried call keeps the earlier attempts' lines
    lines = []

    def log(message):
        lines.append(f"[{time.strftime('%H:%M:%S')}] {message}")
        print(lines[-1], flush=True)
        log_path.write_text(earlier + "\n".join(lines) + "\n")

    started = time.time()
    folder = Path(DATA) / "arrays" / name
    data = {part: _load_part(folder, part) for part in ("train", "validation")}
    digests = {part: _digests(data[part]) for part in data}
    if digests != inputs["expected"]:
        raise AssertionError("the arrays on the volume do not hash to the expected digests")
    if array_sha256(coverage) != inputs["probe"]["coverage_sha256"]:
        raise AssertionError("the staged coverage map does not hash to the Mac's")
    staged_initial = inputs["initial_sha256"][str(seed)]
    if state_digest(initial_state(seed, settings["network"]["width"])) != staged_initial:
        raise AssertionError(f"seed {seed}'s initial weights differ from the Mac's")
    attempts = run_dir / f"shared_seed{seed}.attempts"     # one line per training start, so a retry is on record
    previous = attempts.read_text().splitlines() if attempts.exists() else []
    attempts.write_text("\n".join([*previous, time.strftime("%Y-%m-%d %H:%M:%S")]) + "\n")
    volume.commit()
    log(f"seed {seed} attempt {len(previous) + 1} on {environment.get('gpu')} (torch {environment['torch']}, CUDA "
        f"{environment.get('cuda')}); arrays, coverage map and initial weights checked ({time.time() - started:.0f} s)")
    boxes = box_masks(data["validation"]["positions"], data["validation"]["masks"], CANVAS,
                      settings["selection"]["dilation"])
    model, history, best, initial = train_shared(seed, data["train"], data["validation"], boxes, settings, coverage,
                                                 torch.device("cuda"), log=log)
    if state_digest(initial) != staged_initial:
        raise AssertionError(f"seed {seed} trained from other initial weights than the Mac's")
    path = run_dir / f"shared_seed{seed}.pt"
    torch.save(checkpoint_record(seed, best, history, initial, model, settings["experience"]), path)
    report = {"seed": seed, "attempts": len(previous) + 1, "environment": environment, "code_sha256": code,
              "data_digests": digests, "data_identical": digests == inputs["expected"],
              "initial_sha256": state_digest(initial), "initial_identical": state_digest(initial) == staged_initial,
              "selected_sha256": state_digest(best["state"]),
              "checkpoint_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
              "selected_epoch": best["epoch"], "selected_validation": best["scores"], "seconds": time.time() - started,
              "backends": {"tf32_matmul": torch.backends.cuda.matmul.allow_tf32,
                           "tf32_cudnn": torch.backends.cudnn.allow_tf32,
                           "cudnn_deterministic": torch.backends.cudnn.deterministic,
                           "cudnn_benchmark": torch.backends.cudnn.benchmark}}
    _write(run_dir / f"shared_seed{seed}.json", report)
    log(f"seed {seed} done: selected epoch {best['epoch']} ({time.time() - started:.0f} s)")
    volume.commit()
    return _plain(report)


@app.function(cpu=1, volumes={DATA: volume}, timeout=13 * 3600)
def train_all_remote(name, run):
    """Spawn one training call per staged seed and wait for every one. A detached `modal run` keeps alive only the last
    function its local entrypoint triggered if the Mac disconnects; this is that function, so every seed's call survives
    a lost client. Not retried, so no seed is ever trained by two calls at once (train_remote retries itself)."""
    inputs = json.loads((Path(DATA) / "inputs" / name / "inputs.json").read_text())
    _check_code(inputs["code_sha256"], PROJECT)
    seeds = list(inputs["settings"]["training"]["seeds"])
    calls = [train_remote.spawn(name, run, seed) for seed in seeds]
    results, failures = [], []
    for seed, call in zip(seeds, calls):
        try:
            results.append(call.get())
        except Exception as error:                  # wait for every seed before failing
            failures.append({"seed": seed, "error": repr(error)})
    if failures:
        raise RuntimeError(f"training calls failed: {failures}")
    return results


@app.function(cpu=1, volumes={DATA: volume}, timeout=300)
def staged_remote(name, run=""):
    """The staged protocol's seeds and code pins, and whether the run folder /runs/<run> exists already."""
    inputs = json.loads((Path(DATA) / "inputs" / name / "inputs.json").read_text())
    return {"seeds": list(inputs["settings"]["training"]["seeds"]), "code_sha256": inputs["code_sha256"],
            "run_exists": bool(run) and (Path(DATA) / "runs" / run).exists()}


# ----------------------------------------------------------------------------- local entrypoints (standard library only)

@app.local_entrypoint()
def probe(inputs: str, report: str):
    _check_code(staged_remote.remote(inputs)["code_sha256"], ROOT)
    result = probe_remote.remote(inputs)
    _write(report, result)
    print(json.dumps({k: result[k] for k in ("episodes_identical", "coverage_identical", "initial_weights_identical",
                                             "seconds", "environment")}, indent=1))


@app.local_entrypoint()
def generate(inputs: str, report: str):
    _check_code(staged_remote.remote(inputs)["code_sha256"], ROOT)
    result = generate_remote.remote(inputs)
    _write(report, result)
    print(json.dumps({k: result[k] for k in ("identical", "seconds", "environment")}, indent=1))


@app.local_entrypoint()
def train(inputs: str, run: str, report: str):
    staged = staged_remote.remote(inputs, run)
    if staged["run_exists"]:
        raise FileExistsError(f"/runs/{run} exists on the volume; train into a new run name")
    _check_code(staged["code_sha256"], ROOT)       # the code about to be sent must be the staged code
    results = train_all_remote.remote(inputs, run)  # the one call a detached run keeps alive (see train_all_remote)
    _write(report, results)
    print(json.dumps([{k: r[k] for k in ("seed", "selected_epoch", "seconds", "data_identical")} for r in results],
                     indent=1))
