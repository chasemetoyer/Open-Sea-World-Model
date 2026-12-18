## What this changes

<!-- One change per pull request. Say what it does and why. -->

## How it was verified

<!-- The commands you ran and what they printed. Name any result that comes from a run, and where its output is. -->

## Checklist

- [ ] `python scripts/run_tests.py` exits 0: the protected snapshot holds, and the only failures are the four known ones in CONTRIBUTING.md.
- [ ] No file in a protected snapshot, no frozen protocol and no frozen test was edited, and `DECISIONS.md` files were only appended to.
- [ ] New seeds are fresh and used by name, and no new file under `src/`, `experiments/`, `tests/`, `research/` or `results/` holds an earlier seed.
- [ ] No secrets and no endpoint URLs: `gitleaks git --pre-commit --staged --no-banner --redact` exits 0.
- [ ] Every result reported here was actually run, and null or negative results are kept.
