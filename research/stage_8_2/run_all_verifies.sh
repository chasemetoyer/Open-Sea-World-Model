#!/bin/zsh
# Runs every unit test and every --verify of Stages 7.1-7.7E and 8.1 (through the frozen Stage 8.1 script), then the
# Stage 8.2 training --verify and test --verify.
# Usage, from the repository root:
#   zsh research/stage_8_2/run_all_verifies.sh <log file> <Stage 8.2 run folder>
# Exit codes and key counts go to <log>; the full output goes to <log>.full (earlier stages: <log>.earlier*).
log=$1
own=$2
zsh research/stage_8_1/run_all_verifies.sh "$log.earlier" results/stage_8_1/20261130_acoustic_v1
cp "$log.earlier" "$log"
full="$log.full"
: > "$full"
run() {
  local label=$1; shift
  local started=$SECONDS
  "$@" >> "$full" 2>&1
  local code=$?
  print "$label exit=$code ($((SECONDS - started)) s)" >> "$log"
}
run "verify 8.2 training ($own)" .venv/bin/python experiments/stage_8_2_train.py --verify "$own"
run "verify 8.2 ($own)" .venv/bin/python experiments/stage_8_2.py --verify "$own"
print "end $(date)" >> "$log"
grep -E '"training_artifacts_verified"|"data_regenerated"|"baselines_refit_exactly"|"validation_replay_max_difference"|"artifacts_verified"|"summary_reconstructed"|"test_data_regenerated_scenes"|"replay_max_relative_difference"|"verified_files"|"changed_files"|"P1"|"P2"|"P3"' "$full" >> "$log"
