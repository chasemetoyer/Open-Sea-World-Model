# Security policy

Open-Sea is research code. Most of it runs locally on simulated data. Stage 10 is different: its
launchers start paid jobs on Modal under your account, read data from Hugging Face, and deploy a
password-protected web demonstration. Security reports are welcome and taken seriously.

## Reporting a vulnerability

Please report it privately through GitHub: open the repository's **Security** tab and choose
**Report a vulnerability**. Don't open a public issue, and don't include real secrets in the
report; describe where a secret was exposed instead.

Include what you found, how to reproduce it, and the commit you tested. You'll get an
acknowledgement, and the fix will be credited to you unless you'd rather it weren't.

## What is in scope

- **The demonstration** (`experiments/stage_10_demo_app.py`): any way to read its pages or data
  without valid credentials, or to make it run more containers than its limit allows.
- **Secrets:** any path by which a Modal or Hugging Face token, or the demonstration's password,
  reaches a log, a result file, the repository or a third party.
- **Spending:** any way for a Stage 10 launcher to start a job that bypasses the cost ledger and its
  guard (`experiments/stage_10.py`), or that exceeds the launcher's container limits.
- **Code execution from files:** a checkpoint, result or data file in this repository that runs
  code when the documented commands load it.

## Supported versions

Only the latest commit on `main` is supported.
