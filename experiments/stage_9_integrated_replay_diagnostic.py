"""Stage 9 (integrated): post-hoc diagnostic of the training verify's replay miss. Not a verify; changes nothing.

The pre-registered training --verify (experiments/stage_9_integrated_train.py --verify) re-scores each selected trunk on
the Mac and requires every validation entry to match the score recorded on the GPU within VALIDATION_TOLERANCE. The
final run failed that one check (research/stage_9_integrated/training_verify_final_v1.log) after its artifact, source,
data, initial-weight and selection checks had passed. The frozen training protocol enabled TF32 for the GPU's
convolutions and matrix products (10 explicit mantissa bits instead of float32's 23). Per checkpoint and validation
entry, this script records:

- the recorded GPU score, the Mac re-score (MPS, float32: what the verify computes), and a TF32 emulation on the Mac (the
  inputs and weights of every convolution and linear layer rounded to TF32, products accumulated in float32, as tensor
  cores do; the GPU's own algorithms and summation order are not emulated);
- the Mac's own device noise: MPS against the CPU, both float32, on the first SUBSET validation episodes;
- the selection margins: per checkpoint, how far the selected epoch's recorded validation objective is from the
  next-best epoch's; for the sweep, the arm scores recomputed from the Mac re-scores against the recorded choice.

It replaces no check and changes no tolerance; a verify that failed stays failed. It writes only OUTPUT.

    PYTHONPATH=src:. .venv/bin/python experiments/stage_9_integrated_replay_diagnostic.py \\
        results/stage_9_integrated/20261208_final_v1 results/stage_9_integrated/20261208_sweep_v1
"""

import argparse
import contextlib
import json
from pathlib import Path
import platform
import time

import numpy as np
import torch
import torch.nn.functional as F

import experiments.stage_9_1_train as training_9_1
from experiments.stage_7_2 import clean_json, log, pick_device, sha, write_json
from experiments.stage_9_integrated_train import CANVAS, CONFIG, DILATION, POSE, VALIDATION_TOLERANCE
from src.underwater_shared_latent import SELECTION_ENCODINGS, box_masks
from src.underwater_sonar_perception import coverage_map
from src.underwater_world_trunk import RETENTION_ENCODING, WorldTrunk, arm_score, validation_scores

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "research" / "stage_9_integrated" / "training_replay_diagnostic.json"
DROPPED_BITS = 23 - 10          # float32's mantissa bits minus TF32's
SUBSET = 64                     # validation episodes of the MPS-against-CPU noise check
CALLS = {"conv2d": 0, "linear": 0}


def tf32(x):
    """x rounded to TF32 (10-bit mantissa, round half away from zero), stored as float32."""
    if x.dtype != torch.float32:
        return x
    bits = x.contiguous().view(torch.int32)
    bits = (bits + (1 << (DROPPED_BITS - 1))) & -(1 << DROPPED_BITS)
    return bits.view(torch.float32)


@contextlib.contextmanager
def emulated_tf32():
    """F.conv2d and F.linear (what nn.Conv2d and nn.Linear call) on TF32-rounded inputs and weights; biases are added
    in float32."""
    conv2d, linear = F.conv2d, F.linear

    def conv2d_tf32(x, weight, bias=None, *args, **kwargs):
        CALLS["conv2d"] += 1
        return conv2d(tf32(x), tf32(weight), bias, *args, **kwargs)

    def linear_tf32(x, weight, bias=None):
        CALLS["linear"] += 1
        return linear(tf32(x), tf32(weight), bias)

    F.conv2d, F.linear = conv2d_tf32, linear_tf32
    try:
        yield
    finally:
        F.conv2d, F.linear = conv2d, linear


def check_rounding(device):
    """The rounding is exact on both devices: below half a TF32 step rounds down, above it up, symmetric in sign."""
    x = torch.tensor([1 + 2 ** -12, 1 + 3 * 2 ** -12, -(1 + 3 * 2 ** -12), 1 + 2 ** -10, 3.], dtype=torch.float32)
    expected = torch.tensor([1., 1 + 2 ** -10, -(1 + 2 ** -10), 1 + 2 ** -10, 3.], dtype=torch.float32)
    for where in ("cpu", device):
        if not torch.equal(tf32(x.to(where)).cpu(), expected):
            raise AssertionError(f"the TF32 rounding is wrong on {where}")


def validation_data():
    """Stage 9.1's validation episodes (the trunk's validation set) and their digests, without the training set."""
    _, validation_set = training_9_1.experience()
    validation = training_9_1.joint_dataset(training_9_1.VALIDATION_SEED_8_2, validation_set)
    return validation, {"sonar": training_9_1.sonar_hashes(validation), "camera": training_9_1.camera_hashes(validation)}


def subset(data, n):
    count = len(data["frames"])
    return {k: (v[:n] if isinstance(v, np.ndarray) and v.ndim and len(v) == count else v) for k, v in data.items()}


def entries(scores):
    """The entries the verify compares: every value of every selection encoding and of RETENTION_ENCODING, and the
    mean objective."""
    out = {f"{encoding}/{key}": float(value) for encoding in SELECTION_ENCODINGS + (RETENTION_ENCODING,)
           for key, value in scores[encoding].items()}
    out["objective_mean"] = float(scores["objective_mean"])
    return out


def largest(a, b):
    name = max(a, key=lambda k: abs(a[k] - b[k]))
    return {"entry": name, "difference": abs(a[name] - b[name]),
            "relative": abs(a[name] - b[name]) / abs(b[name]) if b[name] else None}


def selection_margin(entry):
    """The smallest (other epoch's recorded objective - selected epoch's): how much the selected epoch's score could
    move before another epoch would have been chosen (non-finite objectives count as infinite, as in training)."""
    objective = {e["epoch"]: e["validation"]["objective_mean"] for e in entry["history"]}
    value = {epoch: (v if np.isfinite(v) else float("inf")) for epoch, v in objective.items()}
    chosen = value[entry["selected_epoch"]]
    others = [v - chosen for epoch, v in value.items() if epoch != entry["selected_epoch"]]
    return {"selected_epoch": entry["selected_epoch"], "epochs": len(value),
            "margin": float(min(others)) if others else None}


def diagnose_run(run, validation, digests, device, path):
    training_dir = (ROOT / run).resolve() / "training"
    manifest = json.loads((training_dir / "training_artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(training_dir / name) != digest:
            raise AssertionError(f"training artifact changed: {run} {name}")
    if json.loads((training_dir / "dataset_sha256.json").read_text())["validation"] != digests:
        raise AssertionError(f"{run}: the validation episodes do not regenerate exactly")
    settings = json.loads((training_dir / "training_protocol_used.json").read_text())
    histories = json.loads((training_dir / "training_history.json").read_text())
    scales = settings["loss"]["scales"]
    boxes = box_masks(validation["positions"], validation["masks"], CANVAS, DILATION)
    small, small_boxes = subset(validation, SUBSET), boxes[:SUBSET]
    coverage = torch.from_numpy(coverage_map(POSE, CONFIG))
    checkpoints, mac_measures = {}, {}
    for checkpoint in sorted((training_dir / "checkpoints").glob("trunk_*.pt")):
        began = time.time()
        saved = torch.load(checkpoint, map_location="cpu", weights_only=False)
        model = WorldTrunk(**saved["network"])
        model.load_state_dict(saved["state_dict"])
        recorded = entries(saved["selected_validation"])
        model = model.to(device)
        mac_scores = validation_scores(model, validation, boxes, coverage.to(device), scales, device)
        mac = entries(mac_scores)
        calls = CALLS["conv2d"]
        with emulated_tf32():
            emulated = entries(validation_scores(model, validation, boxes, coverage.to(device), scales, device))
        if CALLS["conv2d"] == calls:
            raise AssertionError("the TF32 emulation was never called")
        small_mps = entries(validation_scores(model, small, small_boxes, coverage.to(device), scales, device))
        cpu = torch.device("cpu")
        small_cpu = entries(validation_scores(model.to(cpu), small, small_boxes, coverage, scales, cpu))
        key = f"{saved['arm']}_s{saved['seed']}"
        mac_measures[saved["arm"]] = mac_scores["arm_measures"]
        checkpoints[checkpoint.name] = {
            "mac_minus_recorded": largest(mac, recorded),
            "emulated_minus_recorded": largest(emulated, recorded),
            "emulated_minus_mac": largest(emulated, mac),
            "subset_mps_minus_cpu": largest(small_mps, small_cpu),
            "entries_over_tolerance": float(np.mean([abs(mac[k] - recorded[k]) > VALIDATION_TOLERANCE
                                                     for k in recorded])),
            "selection": selection_margin(histories[key]),
            "entries": {k: {"recorded": recorded[k], "mac": mac[k], "tf32_emulated": emulated[k]} for k in recorded},
            "seconds": time.time() - began}
        log(f"{run} {checkpoint.name}: mac-recorded {checkpoints[checkpoint.name]['mac_minus_recorded']['difference']:.2e}"
            f" emulated-mac {checkpoints[checkpoint.name]['emulated_minus_mac']['difference']:.2e}"
            f" ({time.time() - began:.0f} s)", path)
    out = {"checkpoints": checkpoints}
    selection_file = training_dir / "arm_selection.json"
    if selection_file.exists():
        recorded_selection = json.loads(selection_file.read_text())
        reference = mac_measures[settings["reference_arm"]]
        scores = {arm: arm_score(m, reference) for arm, m in mac_measures.items()}
        out["arm_selection"] = {"recorded_choice": recorded_selection["chosen"],
                                "recorded_arm_score": recorded_selection["arm_score"],
                                "mac_arm_score": scores, "mac_choice": min(scores, key=scores.get)}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+")
    args = parser.parse_args()
    if OUTPUT.exists():
        raise FileExistsError(f"{OUTPUT} exists; the diagnostic is written once")
    path = OUTPUT.with_suffix(".log")
    device = pick_device()
    check_rounding(device)
    began = time.time()
    validation, digests = validation_data()
    log(f"validation episodes regenerated ({time.time() - began:.0f} s) on {device}", path)
    runs = {run: diagnose_run(run, validation, digests, device, path) for run in args.runs}
    every = [c for r in runs.values() for c in r["checkpoints"].values()]
    summary = {
        "largest_mac_minus_recorded": max(c["mac_minus_recorded"]["difference"] for c in every),
        "largest_emulated_minus_mac": max(c["emulated_minus_mac"]["difference"] for c in every),
        "largest_emulated_minus_recorded": max(c["emulated_minus_recorded"]["difference"] for c in every),
        "largest_subset_mps_minus_cpu": max(c["subset_mps_minus_cpu"]["difference"] for c in every),
        "smallest_selection_margin": min(c["selection"]["margin"] for c in every
                                         if c["selection"]["margin"] is not None),
        "verify_tolerance": VALIDATION_TOLERANCE}
    write_json(OUTPUT, clean_json({
        "what": "post-hoc diagnostic of the training verify's replay miss; replaces no check and changes no tolerance",
        "emulation": "inputs and weights of every F.conv2d and F.linear call rounded to TF32 (10-bit mantissa, round "
                     "half away from zero), float32 accumulation; the GPU's algorithms and summation order are not "
                     "emulated",
        "subset_episodes": SUBSET, "device": str(device), "machine": platform.platform(),
        "torch": torch.__version__, "script_sha256": sha(Path(__file__)), "summary": summary, "runs": runs,
        "seconds": time.time() - began}))
    print(json.dumps(clean_json(summary), indent=1))


if __name__ == "__main__":
    main()
