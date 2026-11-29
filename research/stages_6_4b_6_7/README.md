# Executed continuation: stages 6.4B–6.7

The completed experiment and all negative outcomes are documented in
[the stage summary](../../results/dynamic_world_model/stages_6_4b_6_7_20261128/SUMMARY.md).

The original Stage 6.4 checkpoints and results are unchanged. `frozen/` contains
an independent snapshot and SHA256 manifest from before implementation. Only
the original adapter source was edited: Stage 6.3 inputs are flattened to
`batch × time × 81`, as required by the existing model.

## Implementation

- `src/structured_dynamics.py`: learned catalog and autoregressive structured
  initial-state distributions; supplied renderer/transition; exact log-space
  support scoring; static-parameter temporal SIS, resampling, importance
  sampling, and independent-MH regeneration.
- `experiments/stages_6_4b_6_7.py`: validation-selected training, frozen-baseline
  evaluation, paired bootstrap, dynamic active sensing with inference replay,
  evaluator-only unfamiliar-family oracles, plots and provenance.
- `experiments/audit_stage_6_evidence.py`: executed trajectory draws and saved
  sample indices, fixed first-episode visualization, reconstruction of all
  summary means, validation-selection checks and frozen-file verification.
- `tests/test_stage_6_extension.py`: numerical identities, detailed balance,
  convergence, sensing information gain, masking/causality, held-out support
  separation, floating-point proposal normalization and baseline integration.

The structured model learns attributes of an initial state and uses supplied
physics to render its whole trajectory. It does **not** learn physics or create
unseen shapes/velocities. Catalog support is extracted only from training data.
Shifted oracle banks are evaluator-only and never condition learned agents.

## Reproduce

From the repository root, using the existing environment:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python experiments/stages_6_4b_6_7.py \
  --stage all \
  --output results/dynamic_world_model/stages_6_4b_6_7_reproduction
```

The new output directory must be unused. The protocol fixes all split seeds,
three model seeds, training epochs, selection criterion, particle counts,
sensing budgets and held-out families. The runner refuses to overwrite model
or completed stage directories. For a stopped run, invoke a missing stage with
`--stage 6_4b`, `6_5`, `6_6`, `6_7`, `generation_audit`, or `report` against its
existing trained output directory. Report regeneration only reads evidence.

`requirements-lock.txt` records the environment versions actually used. They
can be installed into a clean environment with `uv pip install --python
.venv/bin/python -r research/stages_6_4b_6_7/requirements-lock.txt`. Apple MPS
and CPU may differ slightly numerically; this is not a bit-for-bit guarantee.

The run used `--stage all` for training and 6.4B, then stage-specific resume
commands after repairing categorical normalization. The initial failure and
initial 6.4B outputs are retained. No retraining, setting changes or selection
used test results. A later Stage 6.7 metadata clarification changed no numeric
arrays and retained the original metadata.

## Statistical interpretation

Episode is the bootstrap unit. Prefixes/frames and model seeds are averaged
inside each episode; 2,000 paired resamples provide conditional episode
intervals. Each method's individual seed means and sample SD are also saved.
Three model seeds do not support a broad training-population claim. Frozen
historical models each have one training seed. All prespecified comparisons,
including nulls and regressions, are retained.

The 6.5 budgets match particle count, proposal draws and full-history target
scorings. Persistent/resample controls execute discarded proposals as explicit
compute padding. Forward proposals are computed once and attributed equally
across methods; timing is reported separately. This is logical work matching,
not measured FLOP or hardware-efficiency matching.

Particle NLL is infinite on empirical zero-truth-mass events. Any finite
clipped NLL is labeled with its floor. Under unfamiliar dynamics, familiar
structured/catalog support is exactly disjoint from every true future. A
family-aware oracle knows the correct rendering and motion family and is only
a diagnostic. On shifted data, particle posterior TV compares with restricted
familiar Bayes; it does not compare different-support distributions as if they
shared a state space.
