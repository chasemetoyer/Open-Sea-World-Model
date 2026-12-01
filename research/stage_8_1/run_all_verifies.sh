#!/bin/zsh
# Runs every unit test and every --verify of Stages 7.1-7.7E (through the frozen Stage 7.7E script), then the
# Stage 8.1 --verify.
# Usage, from the repository root:
#   zsh research/stage_8_1/run_all_verifies.sh <log file> <Stage 8.1 run folder>
# Exit codes and key counts go to <log>; the full output goes to <log>.full (and <log>.stage7.full).
log=$1
own=$2
zsh research/stage_7_7e/run_all_verifies.sh "$log.stage7" results/stage_7_7e/20261130_arbitration_v1
cp "$log.stage7" "$log"
full="$log.full"
: > "$full"
started=$SECONDS
.venv/bin/python experiments/stage_8_1.py --verify "$own" >> "$full" 2>&1
code=$?
print "verify 8.1 ($own) exit=$code ($((SECONDS - started)) s)" >> "$log"
print "end $(date)" >> "$log"
grep -E '"artifacts_verified"|"all_checks_regenerated_bit_for_bit"|"examples_regenerated_bit_for_bit"|"sonar_sequences_regenerated"|"optical_sequences_regenerated"|"verdict"|"verified_files"|"changed_files"' "$full" >> "$log"
