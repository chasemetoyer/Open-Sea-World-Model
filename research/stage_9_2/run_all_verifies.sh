#!/bin/zsh
# Runs every unit test and every --verify of Stages 7.1-7.7E, 8.1-8.5 and 9.1 (through the frozen Stage 9.1 script),
# then the Stage 9.2 training, pilot and test --verify.
# Usage, from the repository root:
#   zsh research/stage_9_2/run_all_verifies.sh <log file> <Stage 9.2 run folder> [--skip-earlier]
# Exit codes and key counts go to <log>; the full output goes to <log>.full (earlier stages: <log>.earlier*).
# --skip-earlier runs only the Stage 9.2 part (the earlier stages' chain was deferred by the user on 2026-12-07).
log=$1
own=$2
if [[ "$3" == "--skip-earlier" ]]; then
  print "earlier stages skipped (--skip-earlier): Stages 7.1-9.1 were not re-verified in this run" > "$log"
else
  zsh research/stage_9_1/run_all_verifies.sh "$log.earlier" results/stage_9_1/20261201_fusion_test_v1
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
run "unit tests 9.2" env PYTHONPATH=src:. .venv/bin/python -m unittest tests.test_stage_9_2
run "verify 9.2 training (results/stage_9_2/20261207_shared_v1)" .venv/bin/python experiments/stage_9_2_train.py --verify results/stage_9_2/20261207_shared_v1
run "verify 9.2 pilot (results/stage_9_2/pilot_20261207)" .venv/bin/python experiments/stage_9_2.py --verify results/stage_9_2/pilot_20261207
run "verify 9.2 ($own)" .venv/bin/python experiments/stage_9_2.py --verify "$own"
print "end $(date)" >> "$log"
grep -E '^Ran |^OK|^FAILED|"training_artifacts_verified"|"experience_identical_to_stage_9_1"|"selection_replayed"|"modal_reports_agree"|"validation_replay_max_difference"|"artifacts_verified"|"summary_reconstructed"|"test_data_regenerated_scenes"|"metamers_regenerated"|"kit_accepted"|"replay_max_relative_difference"|"verified_files"|"changed_files"|"L1_camera_to_sonar"|"L2_sonar_to_camera"|"L3_encoding_agreement"|"L4_camera_metamers"|"L5_sonar_metamers"' "$full" >> "$log"
