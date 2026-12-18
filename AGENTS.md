# Notes for coding agents

You're working on Open-Sea, a research codebase for world models that predict what an underwater
vehicle's camera and sonar should register, and revise a belief when they disagree. It is organised by
stage: Stages 1–9 run in simulators, and Stage 10 runs on real SOVIS recordings, on Modal only.

## Where things are

- `src/`: the simulators, models and engines. `realsea_*.py` is Stage 10's engine (data, sonar,
  camera, world).
- `experiments/`: one script per study. `stage_10.py` holds the integrity check, the cost ledger and
  its guard. `*_modal.py` are the cloud launchers.
- `tests/`: `test_stage_*.py`, one file per stage.
- `research/`: per stage, the plan, the frozen protocol, the decisions and the report. Start with
  `research/stage_10/README.md`.
- `results/`: every run's outputs and logs, committed as produced.
- `scripts/run_tests.py`: the CI runner.

## Commands

```sh
.venv/bin/python scripts/run_tests.py                              # what CI runs, with OPEN_SEA_CPU_ONLY=1 (CONTRIBUTING.md)
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests    # the suite as the reports run it
python3 experiments/stage_10.py --check                            # the protected snapshot
python3 experiments/stage_10.py --ledger                           # Stage 10's spending against its cap
```

## Rules

- Report only what you ran and saw. Never invent a result, a test outcome or a verification status,
  and never call unfinished work done. Keep null and negative results.
- Never edit, move or rename a file in a protected snapshot (`research/**/protected_sha256_*.json`),
  the root `readme.md` and `.gitignore` included. Never edit a frozen `PROTOCOL.md` or `protocol.json`.
  `DECISIONS.md` files are append-only. New work goes in new files.
- Never change a frozen test to make it pass. The known failures are listed in CONTRIBUTING.md.
- Seeds are drawn fresh for each study and used by name. Never write an earlier stage's seed, or any
  other 6–7-digit number, into a new file under `src/`, `experiments/`, `tests/`, `research/` or
  `results/`: the seed scans read those trees.
- A model's predictions are never ground truth, and no predicted image, hypothesis weight or metric
  is ever made up.
- Stage 10's data, model weights, features and videos stay on the Modal Volume. Never download them
  into the repository or a local cache. Estimate a cloud job's cost before launching it, and never
  pass the cap.
- Never read, print or commit a secret. Never write a web endpoint URL into the repository, and strip
  URLs from logs you keep. Scan with gitleaks before committing, judged by its own exit code.
- Say an effect is "consistent with" a cause unless the cause was tested.
