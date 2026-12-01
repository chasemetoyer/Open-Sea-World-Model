#!/bin/zsh
# Runs every unit test and every --verify of Stages 7.1-7.7E and 8.1-8.4 (through the frozen Stage 8.4 script), then the
# Stage 8.5 pilot and test --verify. Stage 8.5 trains nothing.
# Usage, from the repository root:
#   zsh research/stage_8_5/run_all_verifies.sh <log file> <Stage 8.5 run folder>
# Exit codes and key counts go to <log>; the full output goes to <log>.full (earlier stages: <log>.earlier*).
log=$1
own=$2
zsh research/stage_8_4/run_all_verifies.sh "$log.earlier" results/stage_8_4/20261130_imagination_v1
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
run "verify 8.5 pilot (results/stage_8_5/pilot_20261201)" .venv/bin/python experiments/stage_8_5.py --verify results/stage_8_5/pilot_20261201
run "verify 8.5 ($own)" .venv/bin/python experiments/stage_8_5.py --verify "$own"
print "end $(date)" >> "$log"
grep -E '"artifacts_verified"|"summary_reconstructed"|"test_data_regenerated_scenes"|"replay_max_relative_difference"|"verified_files"|"changed_files"|"P1_new_information"|"P2_sensing_vs_camera_memory"|"P3_camera_advantage"|"P4_prior_only"' "$full" >> "$log"
