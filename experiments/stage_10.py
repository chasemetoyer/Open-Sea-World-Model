"""Stage 10.1-10.3 (the first real-data Open-Sea prototype, SOVIS): integrity, the cost ledger and its guard.

Standard library only: the Modal CLI's Python (Homebrew, 3.15) has no numpy, and the launchers in
experiments/stage_10_modal.py import this module locally.

Cloud-only (the user's binding amendment of 2026-12-08): every dataset, weight file, feature cache, checkpoint, video
and large artifact lives on the Modal Volume `open-sea-stage-10`. The Mac holds code, configuration, documents, small
JSON summaries and (approved) a few small final figure PNGs. Nothing is pulled down automatically.

Usage (repository root):
  python3 experiments/stage_10.py --snapshot    # once, before any Stage 10 run: hash every earlier file
  python3 experiments/stage_10.py --check       # the protected files are unchanged
  python3 experiments/stage_10.py --ledger      # the spending so far, against the cap
"""
import argparse
import hashlib
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research" / "stage_10"
RESULTS = ROOT / "results" / "stage_10"
MANIFEST = RESEARCH / "protected_sha256_before_stage_10.json"
LEDGER = RESEARCH / "cost_ledger.json"
# Stage 10's own files, and the two living Stage 9 documents (no earlier snapshot covers them either).
OWN_FILES = ("src/realsea_", "experiments/stage_10", "tests/test_stage_10", "research/stage_10/", "results/stage_10/",
             "research/stage_9/ROADMAP.md", "research/stage_9/PROGRESS.md")

# ----------------------------------------------------------------------------- spending (all providers together)

CAP_USD = 50.00            # the user's cap for all of Stage 10, across Modal, Brev and any paid Hugging Face compute
PAUSE_USD = 35.00          # past this projection, stop and explain before going on (the approved plan)
SAFETY = 1.10              # every estimate is inflated by 10% before it is compared with the cap
# Modal's published rates, per second (audited 2026-12-08): a physical CPU core, a GiB of memory, an L4 GPU.
RATES = {"cpu_core_s": 0.0000131, "memory_gib_s": 0.00000222, "gpu_s": {"L4": 0.000206, "T4": 0.000150,
                                                                       "A10": 0.000275}}
STARTUP_ALLOWANCE_S = 60   # added to each container's measured seconds (start-up, image pull, shutdown)

# Fresh Stage 10 seeds (scanned against every earlier stage's seeds by tests/test_stage_10.py). Modules import them by
# name; nothing else in the campaign holds a seed literal.
PIT_SEED_10 = 1040211            # randomized PIT draws of the emission checks (a display statistic)
BOOTSTRAP_SEED_10 = 1040223      # dive-stratified clip bootstrap
PARTNER_SEED_10 = 1040237        # the random (unmatched) partner control
DEMO_SEED_10 = 1040251           # sampled imagination maps shown in the demo
PILOT_SEED_10 = 1040269          # development pilot bootstraps (never used by the confirmatory run)
STORAGE = {"usd_per_gib_month": 0.09, "free_gib": 1024, "note": "Modal Volume storage; under the free allowance"}
EGRESS = {"usd_per_gib": 0.04, "free_gib": 1024, "note": "Modal egress (JSON summaries, the demo's pages)"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=1, sort_keys=False) + "\n")


def container_cost(seconds, cpu, memory_gib, gpu=None, containers=1):
    """Estimated Modal price of `containers` containers each running `seconds` (plus the start-up allowance)."""
    per_s = cpu * RATES["cpu_core_s"] + memory_gib * RATES["memory_gib_s"] + (RATES["gpu_s"][gpu] if gpu else 0.)
    return containers * (seconds + STARTUP_ALLOWANCE_S) * per_s


def load_ledger():
    if LEDGER.exists():
        return json.loads(LEDGER.read_text())
    return {"cap_usd": CAP_USD, "pause_usd": PAUSE_USD, "rates": RATES, "storage": STORAGE, "egress": EGRESS,
            "calls": []}


def spent(ledger=None):
    ledger = ledger or load_ledger()
    return sum(call["cost_usd"] for call in ledger["calls"])


APP_NAME = "open-sea-stage-10"
APP_NAMES = (APP_NAME, "open-sea-stage-10-demo")         # the analysis app and the demo's web app
BILLING_START = "2026-12-08"


def billed():
    """Modal's own billing report for the Stage 10 apps since the first was created (whole hours only: the current hour
    is not yet reported). Returns (total USD, rows), or (None, error) if the report is unavailable."""
    import subprocess
    try:
        out = subprocess.run(["modal", "billing", "report", "--start", BILLING_START, "--resolution", "h", "--json"],
                             capture_output=True, text=True, timeout=180)
        rows = [r for r in json.loads(out.stdout) if r.get("description") in APP_NAMES]
    except Exception as error:                                   # the CLI is missing or the report failed
        return None, str(error)[:200]
    return float(sum(float(r["cost"]) for r in rows)), rows


def guard(estimate_usd, what):
    """Refuse a launch whose (inflated) estimate would push the projected total past the cap; warn past the pause.
    The spending so far is the larger of the local ledger and Modal's billing report."""
    billed_usd, rows = billed()
    if billed_usd is None:
        print(f"warning: Modal's billing report is unavailable ({rows}); the guard uses the local ledger only")
    total = max(spent(), billed_usd or 0.0) + SAFETY * estimate_usd
    if total > CAP_USD:
        raise SystemExit(f"refused: {what} would bring the projected Stage 10 total to ${total:.2f}, past the "
                         f"${CAP_USD:.2f} cap")
    if total > PAUSE_USD:
        raise SystemExit(f"paused: {what} would bring the projected total to ${total:.2f}, past ${PAUSE_USD:.2f}; "
                         f"the plan says to stop and explain before going on")
    return total


def record_call(what, seconds, cpu, memory_gib, gpu=None, containers=1, provider="Modal", extra=None):
    ledger = load_ledger()
    cost = container_cost(seconds, cpu, memory_gib, gpu, containers)
    entry = {"when": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "provider": provider, "what": what,
             "seconds": round(float(seconds), 1), "containers": containers, "cpu": cpu, "memory_gib": memory_gib,
             "gpu": gpu, "cost_usd": round(cost, 4)}
    if extra:
        entry.update(extra)
    ledger["calls"].append(entry)
    write_json(LEDGER, ledger)
    return entry


# ----------------------------------------------------------------------------- protected earlier files

def protected_files():
    """Every earlier file (Stages 1-9: code, tests, documents, results and checkpoints), except Stage 10's own files
    and the two living Stage 9 documents."""
    files = {}
    for folder in ("checkpoints", "data", "experiments", "research", "results", "src", "tests"):
        for path in sorted((ROOT / folder).rglob("*")):
            name = str(path.relative_to(ROOT))
            if (path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store"
                    and not name.startswith(OWN_FILES)):
                files[name] = sha(path)
    for name in ("readme.md", ".gitignore"):
        files[name] = sha(ROOT / name)
    return files


def snapshot_protected():
    if MANIFEST.exists():
        raise FileExistsError(f"{MANIFEST} is frozen; it is never overwritten")
    write_json(MANIFEST, protected_files())
    print(f"wrote {MANIFEST.relative_to(ROOT)} ({len(json.loads(MANIFEST.read_text()))} files)")


def check_protected():
    manifest = json.loads(MANIFEST.read_text())
    changed = [name for name, digest in manifest.items() if not (ROOT / name).is_file() or sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"Protected files changed: {changed}")
    return {"verified_files": len(manifest), "changed_files": changed}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--snapshot", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--ledger", action="store_true")
    parser.add_argument("--billing", action="store_true", help="reconcile the ledger with Modal's billing report")
    args = parser.parse_args()
    if args.snapshot:
        snapshot_protected()
    if args.check:
        print(json.dumps(check_protected()))
    if args.ledger:
        ledger = load_ledger()
        print(json.dumps({"calls": len(ledger["calls"]), "spent_usd": round(spent(ledger), 4), "cap_usd": CAP_USD,
                          "pause_usd": PAUSE_USD}, indent=1))
    if args.billing:
        total, rows = billed()
        print(json.dumps({"ledger_usd": round(spent(), 4), "modal_billed_usd": None if total is None else round(total, 4),
                          "billed_hours": None if total is None else len({r["interval_start"] for r in rows}),
                          "note": "the billing report covers whole hours only"}, indent=1))


if __name__ == "__main__":
    main()
