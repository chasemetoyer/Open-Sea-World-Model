# Contributing to Open-Sea

Thanks for helping. Open-Sea is a research project, so most of its rules are about evidence: what may
be claimed, which files are frozen, and how a result stays checkable after it is reported.

## Ground rules

1. **Report only what was measured.** Never write a result, test outcome or verification status that
   wasn't actually run, and never mark unfinished work as done. Keep null and negative results; never
   delete or soften one. Where a cause wasn't tested, say a result is "consistent with" it, not "caused
   by" it.
2. **Frozen files stay frozen.** Before each stage starts, every earlier file is hashed into a
   protected snapshot (the latest is `research/stage_10/protected_sha256_before_stage_10.json`). Never
   edit, move or rename a file it covers, the root `readme.md` and `.gitignore` included. A frozen
   protocol (`PROTOCOL.md`, `protocol.json`) is never edited, and `DECISIONS.md` files are append-only.
   New work goes in new files.
3. **Fresh seeds, used by name.** Each new study draws new seeds, defines them once and imports them by
   name. Never write an earlier stage's seed as a literal: the seed-scan tests flag 6–7-digit numbers.
4. **Never change a frozen test to make it pass.** The known failures are listed below and disclosed
   in the stage reports.
5. **A model's predictions are never ground truth.** Scores compare predictions with recorded
   observations, through fixed, pre-registered measurement functions.
6. **No secrets in the repository.** Tokens belong in your environment or in Modal secrets. Scan before
   every commit, and judge the scan by its own exit code (piping it into `tail` hides a finding):

   ```sh
   gitleaks git --pre-commit --staged --no-banner --redact && git commit
   ```

7. **Tests never spend money or touch real data.** Cloud jobs start only from the launchers, run by
   hand, under a cost cap.

## Set up

You need Python 3.12. The suite has been tested only on macOS with Apple silicon, where PyTorch 2.15.0
needs macOS 14 or later. `requirements.txt` pins the package versions that the runs recorded.

```sh
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Tests

```sh
.venv/bin/python scripts/run_tests.py
```

This is what CI runs, and it has three steps:
1. It checks every file in the Stage 10 protected snapshot against its hash.
2. It runs the unit-test suite, 479 tests in about 12 minutes on an M4 Pro.
3. It runs the known failures on their own and reports each one.

CI also sets `OPEN_SEA_CPU_ONLY=1`, which keeps PyTorch off the Apple GPU (MPS) to lower the suite's peak
memory. Set it to run the checks exactly as CI does; on an M4 Pro the suite then takes about 27 minutes.

The stage reports run the same suite directly:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests
```

**Known failures.**
- Two fail everywhere, and are disclosed:
  - `test_stage_9_1.SeedTests.test_no_earlier_seed_inside_identifiers_of_stage_9_1_files`. Stage 9.1's
    strict seed scan flags the later protected snapshots (disclosure 17 in
    `research/stage_9_integrated/README.md`).
  - `test_stage_10.IntegrityTests.test_no_earlier_seed_in_stage_10_files`. Two numbers in
    `results/stage_10/confirm_v1_summary.json` equal earlier seeds, although neither is a seed
    (Disclosures, in `research/stage_10/README.md`).
- Two fail on a fresh clone, because they need the 13 model files in `checkpoints/` that `.gitignore`
  keeps out of the repository:
  - `test_stage_10.IntegrityTests.test_protected_files_are_unchanged`, whose snapshot hashes those files.
  - `test_stage_6_extension.StageExtensionTests.test_frozen_baseline_grid_flat_adapter`, which loads one
    of them.

Five files in `tests/` (`test_dataset.py`, `test_environment.py`, `test_information.py`,
`test_model.py` and `test_randomized_environment.py`) are print-based scripts from Stages 1–4. The suite
collects no tests from them.

## Stage 10 and the cloud

Stage 10 runs only on Modal, under your own account, and its jobs cost money. The recordings stream from
Hugging Face into a Modal Volume. Don't download the data, model weights or features into the repository
or a local cache. The launchers in `experiments/stage_10_modal.py` need only the standard library and
the Modal client. They record every job in `research/stage_10/cost_ledger.json`, and they refuse a launch
whose projected total would pass the cap set in `experiments/stage_10.py`. Web endpoint URLs never go
into the repository.

## Pull requests

- Keep each pull request to one change. Say what you verified and how, with the commands you ran and
  what they printed.
- A new study gets new files: its own protected snapshot, a protocol frozen before any test data are
  drawn or downloaded, and fresh seeds.
- If a change alters behavior that a document describes, update it in the same pull request, unless
  the document is frozen. In that case, record the change in a new file, or in a document that isn't
  frozen.
- New dependencies need a reason. Pin them, and record their license in
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- By contributing, you agree that your contribution is licensed under the MIT License.

## Conduct and security

Everyone taking part agrees to the [Code of Conduct](CODE_OF_CONDUCT.md). Report security problems
privately, as [SECURITY.md](SECURITY.md) describes, never in a public issue.
