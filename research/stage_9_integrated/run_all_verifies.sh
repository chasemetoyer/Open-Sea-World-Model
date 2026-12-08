#!/bin/zsh
# Runs every unit test and every --verify of Stages 7.1-9.2 (through the frozen Stage 9.2 script), then the integrated
# Stage 9.3-9.8 unit tests and the training, pilot and test --verify.
# Usage, from the repository root:
#   zsh research/stage_9_integrated/run_all_verifies.sh <log file> <test run folder> [--skip-earlier]
# Exit codes and key lines go to <log>; the full output goes to <log>.full (earlier stages: <log>.earlier*).
#
# The two training verifies are EXPECTED TO EXIT 1. Every check in them passes up to the last one, the re-score of the
# selected weights on the Mac, which misses its frozen tolerance of 1e-4 (final run 3.7e-4, sweep 2.8e-4). The
# tolerance was copied from Stage 9.2, whose scores are continuous; this campaign's head-score term takes an argmin
# target, and near-tied heads flip under any arithmetic difference. Every other score replays within 7.6e-6
# (research/stage_9_integrated/PROTOCOL.md, "Training"). The failure is recorded, not hidden: their exit codes and
# assertion lines are written to <log> like every other result.
log=$1
own=$2
if [[ "$3" == "--skip-earlier" ]]; then
  print "earlier stages skipped (--skip-earlier): Stages 7.1-9.2 were not re-verified in this run" > "$log"
else
  zsh research/stage_9_2/run_all_verifies.sh "$log.earlier" results/stage_9_2/20261207_shared_test_v1
  cp "$log.earlier" "$log"
fi
full="$log.full"
: > "$full"
run() {
  local label=$1; shift
  local started=$SECONDS
  "$@" >> "$full" 2>&1
  local code=$?
  print "$label exit=$code ($((SECONDS - started)) s)" >> "$log"
}
run "unit tests 9.3-9.8" env PYTHONPATH=src:. .venv/bin/python -m unittest tests.test_stage_9_integrated
run "verify 9.3-9.8 training sweep (results/stage_9_integrated/20261208_sweep_v1; expected exit=1, see the header)" env PYTHONPATH=src:. .venv/bin/python experiments/stage_9_integrated_train.py --verify results/stage_9_integrated/20261208_sweep_v1
run "verify 9.3-9.8 training final (results/stage_9_integrated/20261208_final_v1; expected exit=1, see the header)" env PYTHONPATH=src:. .venv/bin/python experiments/stage_9_integrated_train.py --verify results/stage_9_integrated/20261208_final_v1
# The pilot of protocol_v2.json. The superseded pilots are kept, not chained: they ran earlier code and no longer
# verify against it (AMENDMENT_1.md). pilot_20261208 (protocol.json's) ran the engine before the empty-support fix;
# pilot_20261208_b ran the runner before the restricted metamer and active estimates.
run "verify 9.3-9.8 pilot (results/stage_9_integrated/pilot_20261208_c)" env PYTHONPATH=src:. .venv/bin/python experiments/stage_9_integrated.py --verify results/stage_9_integrated/pilot_20261208_c
run "verify 9.3-9.8 ($own)" env PYTHONPATH=src:. .venv/bin/python experiments/stage_9_integrated.py --verify "$own"
print "end $(date)" >> "$log"
grep -E '^Ran |^OK|^FAILED|AssertionError|^verified |"verified_files"|"changed_files"' "$full" >> "$log"
