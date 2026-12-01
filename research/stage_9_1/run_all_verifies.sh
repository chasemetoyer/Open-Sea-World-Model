#!/bin/zsh
# Runs every unit test and every --verify of Stages 7.1-7.7E and 8.1-8.5 (through the frozen Stage 8.5 script), then the
# Stage 9.1 training, pilot and test --verify.
# Usage, from the repository root:
#   zsh research/stage_9_1/run_all_verifies.sh <log file> <Stage 9.1 run folder>
# Exit codes and key counts go to <log>; the full output goes to <log>.full (earlier stages: <log>.earlier*).
log=$1
own=$2
zsh research/stage_8_5/run_all_verifies.sh "$log.earlier" results/stage_8_5/20261201_modalities_v1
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
run "verify 9.1 training (results/stage_9_1/20261201_fusion_v1)" .venv/bin/python experiments/stage_9_1_train.py --verify results/stage_9_1/20261201_fusion_v1
run "verify 9.1 pilot (results/stage_9_1/pilot_20261201)" .venv/bin/python experiments/stage_9_1.py --verify results/stage_9_1/pilot_20261201
run "verify 9.1 ($own)" .venv/bin/python experiments/stage_9_1.py --verify "$own"
print "end $(date)" >> "$log"
grep -E '"training_artifacts_verified"|"sonar_experience_identical_to_stage_8_4"|"validation_replay_max_difference"|"artifacts_verified"|"summary_reconstructed"|"test_data_regenerated_scenes"|"metamers_regenerated"|"kit_accepted"|"replay_max_relative_difference"|"verified_files"|"changed_files"|"U1_fusion_vs_camera_only"|"U2_fusion_vs_sonar_only"|"U3_sonar_shape_evidence"|"U4_camera_evidence"' "$full" >> "$log"
