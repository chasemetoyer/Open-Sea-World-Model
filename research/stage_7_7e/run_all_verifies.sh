#!/bin/zsh
# Runs the repository unit tests and every --verify: Stages 7.1-7.6, 7.1-v2, 7.4/7.6-v2, 7.7A, 7.7B, the 7.7C training, 7.7C, 7.7D and (optionally) 7.7E.
# Usage, from the repository root:
#   zsh research/stage_7_7e/run_all_verifies.sh <log file> [Stage 7.7E run folder]
# Exit codes and key counts go to <log>; the full output goes to <log>.full.
log=$1
own=$2
full="$log.full"
: > "$full"
print "start $(date)" > "$log"
run() {
  local label=$1; shift
  local started=$SECONDS
  "$@" >> "$full" 2>&1
  local code=$?
  print "$label exit=$code ($((SECONDS - started)) s)" >> "$log"
}
run "unittest (all tests)" env PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests
run "verify 7.1" .venv/bin/python experiments/stage_7_1.py --verify results/stage_7_1/20261128_optical_v2
run "verify 7.2" .venv/bin/python experiments/stage_7_2.py --verify results/stage_7_2/20261128_perception_v1
run "verify 7.3" .venv/bin/python experiments/stage_7_3.py --verify results/stage_7_3/20261128_imagination_v1
run "verify 7.4" .venv/bin/python experiments/stage_7_4.py --verify results/stage_7_4/20261128_prediction_v1
run "verify 7.5" .venv/bin/python experiments/stage_7_5.py --verify results/stage_7_5/20261128_belief_v1
run "verify 7.6" .venv/bin/python experiments/stage_7_6.py --verify results/stage_7_6/20261128_discovery_v1
run "verify 7.1-v2" .venv/bin/python experiments/stage_7_1_v2.py --verify results/stage_7_1_v2/20261129_turbidity_v1
run "verify 7.4/7.6-v2" .venv/bin/python experiments/stage_7_4_7_6_v2.py --verify results/stage_7_4_7_6_v2/20261129_retest_v1
run "verify 7.7A" .venv/bin/python experiments/stage_7_7a.py --verify results/stage_7_7a/20261129_memory_v1
run "verify 7.7B" .venv/bin/python experiments/stage_7_7b.py --verify results/stage_7_7b/20261129_completion_v1
run "verify 7.7C training" .venv/bin/python experiments/stage_7_7c_train.py --verify results/stage_7_7c/20261129_broad_v1
run "verify 7.7C" .venv/bin/python experiments/stage_7_7c.py --verify results/stage_7_7c/20261130_compositional_v1
run "verify 7.7D" .venv/bin/python experiments/stage_7_7d.py --verify results/stage_7_7d/20261130_verification_v1
if [[ -n "$own" ]]; then
  run "verify 7.7E ($own)" .venv/bin/python experiments/stage_7_7e.py --verify "$own"
fi
print "end $(date)" >> "$log"
print "" >> "$log"
grep -E '^Ran [0-9]+ tests|^OK|^FAILED|"verified_files"|"changed_files"|"replayed_arrays_exact"|"artifacts_verified"|replay_max' "$full" >> "$log"
