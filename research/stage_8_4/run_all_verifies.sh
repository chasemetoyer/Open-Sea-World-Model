#!/bin/zsh
# Runs every unit test and every --verify of Stages 7.1-7.7E, 8.1, 8.2 and 8.3 (through the frozen Stage 8.3 script), then
# the Stage 8.4 training --verify and test --verify.
# Usage, from the repository root:
#   zsh research/stage_8_4/run_all_verifies.sh <log file> <Stage 8.4 run folder>
# Exit codes and key counts go to <log>; the full output goes to <log>.full (earlier stages: <log>.earlier*).
log=$1
own=$2
zsh research/stage_8_3/run_all_verifies.sh "$log.earlier" results/stage_8_3/20261130_acoustic_memory_v1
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
run "verify 8.4 training ($own)" .venv/bin/python experiments/stage_8_4_train.py --verify "$own"
run "verify 8.4 ($own)" .venv/bin/python experiments/stage_8_4.py --verify "$own"
print "end $(date)" >> "$log"
grep -E '"training_artifacts_verified"|"data_regenerated"|"familiar_validation_identical_to_stage_8_2"|"experience_identical_to_stage_7_7c"|"validation_replay_max_difference"|"calibration_refit_max_difference"|"artifacts_verified"|"summary_reconstructed"|"test_data_regenerated_scenes"|"replay_max_relative_difference"|"verified_files"|"changed_files"|"R1"|"R2"|"R3"|"R4"|"R5"' "$full" >> "$log"
