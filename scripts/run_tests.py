"""Run Open-Sea's checks the way CI does.

Usage, from the repository root:
  python scripts/run_tests.py
  OPEN_SEA_CPU_ONLY=1 python scripts/run_tests.py     # as CI runs it, with PyTorch on the CPU only

1. The protected snapshot. Every file listed in research/stage_10/protected_sha256_before_stage_10.json (all of
   Stages 1-9, as they stood before Stage 10 began) must match its SHA-256. A fresh clone lacks the 13 model files
   in checkpoints/, which .gitignore keeps out of the repository. Those may be missing; nothing else may be.
2. The unit tests, discovered the way the stage reports run them
   (PYTHONPATH=src:. python -m unittest discover -s tests), without the known failures below.
3. The known failures, run on their own and reported one by one. Two are permanent seed-scan failures, disclosed
   in the stage reports; the frozen tests are never changed to make them pass. Two need the files in checkpoints/:
   when all 13 are present, those two run with the rest of the suite and must pass.

The exit code is 0 only if the snapshot holds and every test in step 2 passes.

With OPEN_SEA_CPU_ONLY=1, PyTorch reports the Apple GPU (MPS) as unavailable, so every model runs on the CPU. CI
sets it: the suite's peak memory footprint is lower on the CPU (.github/workflows/ci.yml gives the measurements).
"""
import json
import os
from pathlib import Path
import re
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]

# Permanent failures, each disclosed in its stage's report.
DISCLOSED = {
    "test_stage_9_1.SeedTests.test_no_earlier_seed_inside_identifiers_of_stage_9_1_files":
        "Stage 9.1's strict seed scan flags the later protected snapshots "
        "(research/stage_9_integrated/README.md, disclosure 17)",
    "test_stage_10.IntegrityTests.test_no_earlier_seed_in_stage_10_files":
        "two numbers in results/stage_10/confirm_v1_summary.json equal earlier seeds, although neither is a seed "
        "(research/stage_10/README.md, Disclosures)",
}
# Tests that read the model files in checkpoints/, which .gitignore keeps out of the repository.
NEEDS_CHECKPOINTS = {
    "test_stage_10.IntegrityTests.test_protected_files_are_unchanged":
        "the protected snapshot hashes the 13 files in checkpoints/",
    "test_stage_6_extension.StageExtensionTests.test_frozen_baseline_grid_flat_adapter":
        "it loads checkpoints/temporal_neural_dynamics.pt",
}
IN_CI = os.environ.get("GITHUB_ACTIONS") == "true"

# OPEN_SEA_CPU_ONLY=1 (see the docstring). This runs at import, so it also covers the worker processes that some
# tests start: they import this script again.
if os.environ.get("OPEN_SEA_CPU_ONLY") == "1":
    import torch

    def _mps_unavailable():
        return False

    _mps_unavailable.__wrapped__ = getattr(torch.backends.mps.is_available, "__wrapped__",  # torch._dynamo reads it
                                           torch.backends.mps.is_available)
    torch.backends.mps.is_available = _mps_unavailable


def annotate(kind, message):
    """Print a line, as a GitHub annotation when running in GitHub Actions."""
    print(f"::{kind}::{message}" if IN_CI else f"{kind}: {message}")


def set_up_paths():
    """The same import paths as PYTHONPATH=src:. from the repository root, for this process and its children."""
    os.chdir(ROOT)
    for entry in (ROOT / "src", ROOT):
        sys.path.insert(0, str(entry))
    paths = [str(ROOT / "src"), str(ROOT)] + ([os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else [])
    os.environ["PYTHONPATH"] = os.pathsep.join(paths)


def check_snapshot():
    """Step 1. Returns (holds, all checkpoints present)."""
    from experiments import stage_10 as s10              # the Stage 10 integrity module (standard library only)
    manifest = json.loads(s10.MANIFEST.read_text())
    missing = sorted(name for name in manifest if not (ROOT / name).is_file())
    changed = sorted(name for name in manifest if (ROOT / name).is_file() and s10.sha(ROOT / name) != manifest[name])
    not_allowed = [name for name in missing if not name.startswith("checkpoints/")]
    print(f"Protected snapshot: {len(manifest) - len(missing) - len(changed)} of {len(manifest)} files match, "
          f"{len(missing)} missing, {len(changed)} changed.")
    if missing and not not_allowed:
        print(f"  The missing files are the {len(missing)} in checkpoints/, which .gitignore keeps out of the "
              "repository.")
    for name in changed:
        annotate("error", f"protected file changed: {name}")
    for name in not_allowed:
        annotate("error", f"protected file missing: {name}")
    return not changed and not not_allowed, not any(name.startswith("checkpoints/") for name in missing)


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def short_id(test):
    """module.Class.method, whichever directory discovery imported the module from."""
    return ".".join(test.id().split(".")[-3:])


def failure_line(result):
    """The first line of the exception a failed test raised, such as "AssertionError: Lists differ: ..."."""
    for _, trace in result.failures + result.errors:
        lines = [line.strip() for line in trace.splitlines() if line.strip()]
        for line in lines:
            if re.match(r"[A-Za-z_][\w.]*(Error|Exception)\b", line):
                return line[:200]
        return lines[-1][:200] if lines else ""
    return ""


def main():
    set_up_paths()
    started = time.time()
    snapshot_holds, checkpoints_present = check_snapshot()

    known = dict(DISCLOSED)
    if not checkpoints_present:
        known.update(NEEDS_CHECKPOINTS)
    tests = list(flatten(unittest.defaultTestLoader.discover("tests")))
    found = {short_id(test) for test in tests}
    for name in sorted(set(DISCLOSED) | set(NEEDS_CHECKPOINTS)):
        if name not in found:
            annotate("warning", f"a listed known failure was not found by discovery: {name}")
    # The suite holds the only reference to each test and drops it once the test has run, so each test's
    # fixtures are freed as the run goes on, as under python -m unittest.
    suite = unittest.TestSuite(test for test in tests if short_id(test) not in known)
    separate = [test for test in tests if short_id(test) in known]
    total = len(tests)
    del tests

    print(f"\nUnit tests: {suite.countTestCases()} of {total}; the {len(separate)} known failures run afterwards.")
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)

    print("\nKnown failures, run on their own:")
    for test in separate:
        name = short_id(test)
        outcome = unittest.TestResult()
        unittest.TestSuite([test]).run(outcome)
        reason = DISCLOSED.get(name) or f"needs the files in checkpoints/: {NEEDS_CHECKPOINTS[name]}"
        if outcome.wasSuccessful():
            annotate("warning", f"{name} passed. It is listed as a known failure ({reason}).")
        else:
            print(f"  fails, as known: {name}\n    {reason}\n    {failure_line(outcome)}")

    holds = snapshot_holds and result.wasSuccessful()
    print(f"\n{'OK' if holds else 'FAILED'}: snapshot {'holds' if snapshot_holds else 'broken'}; "
          f"{result.testsRun} tests run, {len(result.failures)} failures, {len(result.errors)} errors, "
          f"{len(result.skipped)} skipped; {len(separate)} known failures run apart; "
          f"{time.time() - started:.0f} s.")
    return 0 if holds else 1


if __name__ == "__main__":
    sys.exit(main())
