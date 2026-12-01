"""Build the machine-readable Stage 7 completion manifest.

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_manifest.py

Reads each stage's frozen protocol, executed run folder and saved verification
log, plus the hand-written statuses in research/stage_7/hypothesis_status.json,
and writes research/stage_7/completion_manifest.json. It never runs an experiment.

Covers Stages 7.1-7.6, the corrected-simulator re-tests 7.1-v2 and 7.4/7.6-v2, and
Stages 7.7A-E (with the 7.7C training run as its own entry). A living Stage 7 file:
every protected snapshot excludes it.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import sha, write_json

STAGES = {
    "7.1": {"protocol": None, "run": "results/stage_7_1/20261128_optical_v2", "readme": "research/stage_7_1/README.md",
            "verify_log": "research/stage_7_1/replay_final.log"},
    "7.2": {"protocol": "research/stage_7_2/protocol.json", "run": "results/stage_7_2/20261128_perception_v1",
            "readme": "research/stage_7_2/README.md", "verify_log": "research/stage_7_2/verify.log"},
    "7.3": {"protocol": "research/stage_7_3/protocol.json", "run": "results/stage_7_3/20261128_imagination_v1",
            "readme": "research/stage_7_3/README.md", "verify_log": "research/stage_7_3/verify.log"},
    "7.4": {"protocol": "research/stage_7_4/protocol.json", "run": "results/stage_7_4/20261128_prediction_v1",
            "readme": "research/stage_7_4/README.md", "verify_log": "research/stage_7_4/verify.log"},
    "7.5": {"protocol": "research/stage_7_5/protocol.json", "run": "results/stage_7_5/20261128_belief_v1",
            "readme": "research/stage_7_5/README.md", "verify_log": "research/stage_7_5/verify.log"},
    "7.6": {"protocol": "research/stage_7_6/protocol.json", "run": "results/stage_7_6/20261128_discovery_v1",
            "readme": "research/stage_7_6/README.md", "verify_log": "research/stage_7_6/verify.log"},
    "7.1-v2": {"protocol": "research/stage_7_1_v2/protocol.json",
               "training_protocol": "research/stage_7_1_v2/training_protocol.json",
               "run": "results/stage_7_1_v2/20261129_turbidity_v1", "readme": "research/stage_7_1_v2/README.md",
               "verify_log": "research/stage_7_1_v2/verify.log"},
    "7.4/7.6-v2": {"protocol": "research/stage_7_4_7_6_v2/protocol.json",
                   "training_protocol": "research/stage_7_4_7_6_v2/training_protocol.json",
                   "run": "results/stage_7_4_7_6_v2/20261129_retest_v1", "readme": "research/stage_7_4_7_6_v2/README.md",
                   "verify_log": "research/stage_7_4_7_6_v2/verify.log"},
    "7.7A": {"protocol": "research/stage_7_7a/protocol.json", "run": "results/stage_7_7a/20261129_memory_v1",
             "readme": "research/stage_7_7a/README.md", "verify_log": "research/stage_7_7a/verify.log"},
    "7.7B": {"protocol": "research/stage_7_7b/protocol.json", "run": "results/stage_7_7b/20261129_completion_v1",
             "readme": "research/stage_7_7b/README.md", "verify_log": "research/stage_7_7b/verify.log"},
    "7.7C training": {"protocol": "research/stage_7_7c/training_protocol.json", "run": "results/stage_7_7c/20261129_broad_v1",
                      "readme": "research/stage_7_7c/README.md", "verify_log": "research/stage_7_7c/train_verify.log"},
    "7.7C": {"protocol": "research/stage_7_7c/protocol.json", "run": "results/stage_7_7c/20261130_compositional_v1",
             "readme": "research/stage_7_7c/README.md", "verify_log": "research/stage_7_7c/verify.log"},
    "7.7D": {"protocol": "research/stage_7_7d/protocol.json", "run": "results/stage_7_7d/20261130_verification_v1",
             "readme": "research/stage_7_7d/README.md", "verify_log": "research/stage_7_7d/verify.log"},
    "7.7E": {"protocol": "research/stage_7_7e/protocol.json", "run": "results/stage_7_7e/20261130_arbitration_v1",
             "readme": "research/stage_7_7e/README.md", "verify_log": "research/stage_7_7e/verify.log"},
}
ARTIFACT_FILES = ("artifact_sha256.json", "training/training_artifact_sha256.json")   # the second: training-only runs
STATUS_WORDS = ("implemented", "tested", "executed", "supported", "unsupported", "blocked")


def file_entry(name):
    path = ROOT / name if name else None
    return {"path": name, "exists": bool(path and path.exists()), "sha256": sha(path) if path and path.is_file() else None}


def artifact_count(run):
    for name in ARTIFACT_FILES:
        if (run / name).exists():
            return len(json.loads((run / name).read_text()))
    return None


def main():
    statuses = json.loads((ROOT / "research" / "stage_7" / "hypothesis_status.json").read_text())
    missing = sorted(set(STAGES) - set(statuses))
    if missing:
        raise SystemExit(f"hypothesis_status.json has no entry for {missing}")
    manifest = {"schema": 1, "status_words": STATUS_WORDS, "stages": {}}
    for stage, entry in STAGES.items():
        run = ROOT / entry["run"]
        manifest["stages"][stage] = {
            "protocol": file_entry(entry["protocol"]),
            **({"training_protocol": file_entry(entry["training_protocol"])} if "training_protocol" in entry else {}),
            "run_folder": entry["run"], "run_exists": run.exists(),
            "artifact_count": artifact_count(run),
            "readme": file_entry(entry["readme"]),
            "verification_log": file_entry(entry["verify_log"]),
            "verification_text": (ROOT / entry["verify_log"]).read_text() if (ROOT / entry["verify_log"]).exists() else None,
            **statuses.get(stage, {}),
        }
    write_json(ROOT / "research" / "stage_7" / "completion_manifest.json", manifest)
    print(json.dumps({stage: {k: v for k, v in entry.items() if k in ("run_exists", "artifact_count", "status")}
                      for stage, entry in manifest["stages"].items()}, indent=1))


if __name__ == "__main__":
    main()
