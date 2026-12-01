#!/bin/zsh
# Runs every unit test and every --verify of Stages 7.1-7.7E, 8.1 and 8.2 (through the frozen Stage 8.2 script), then
# the Stage 8.3 training --verify and test --verify.
# Usage, from the repository root:
#   zsh research/stage_8_3/run_all_verifies.sh <log file> <Stage 8.3 run folder>
# Exit codes and key counts go to <log>; the full output goes to <log>.full (earlier stages: <log>.earlier*).
log=$1
own=$2
zsh research/stage_8_2/run_all_verifies.sh "$log.earlier" results/stage_8_2/20261130_sonar_perception_v1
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
run "verify 8.3 training ($own)" .venv/bin/python experiments/stage_8_3_train.py --verify "$own"
run "verify 8.3 ($own)" .venv/bin/python experiments/stage_8_3.py --verify "$own"
print "end $(date)" >> "$log"
grep -E '"training_artifacts_verified"|"data_regenerated"|"identical_to_stage_8_2_episodes"|"reader_and_alpha_refit_exactly"|"validation_replay_max_difference"|"artifacts_verified"|"summary_reconstructed"|"test_data_regenerated_scenes"|"replay_max_relative_difference"|"verified_files"|"changed_files"|"M1"|"M2"|"F1"|"F2"' "$full" >> "$log"
