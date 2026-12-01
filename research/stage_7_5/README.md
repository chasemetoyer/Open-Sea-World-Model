# Stage 7.5 — evidence-driven belief revision

Frozen plan: [`PROTOCOL.md`](PROTOCOL.md) / `protocol.json` (sha256
`1ed4b43892c22f2f827784ad98c8ae8b51c378e4a4e329b6548f831b631a8862`).
Executed evidence: `results/stage_7_5/20261128_belief_v1/`.

## What was built

| File | Role |
|---|---|
| `src/underwater_belief.py` | 60,000-hypothesis trajectory catalog, learned evidence maps, exact posterior, amortized proposal, fresh/persistent/resample/regenerative particle methods |
| `experiments/stage_7_5.py` | β calibration on validation, scenarios (standard/blackout/conflict) × priors × methods, failure-mode decomposition, statistics, figures, report, `--verify` |
| `tests/test_stage_7_5.py` | 5 tests (catalog = simulator = 7.3 index, evidence maths, exact posterior, proposal normalization/sampling, particle convergence) |

## Reproduce

```sh
.venv/bin/python experiments/stage_7_5.py --snapshot-protected      # only once
.venv/bin/python experiments/stage_7_5.py --output results/stage_7_5/<new folder>
.venv/bin/python experiments/stage_7_5.py --verify results/stage_7_5/20261128_belief_v1
```

## Deviations and disclosures

Fixed before the run after an independent code review (code only; frozen
settings unchanged): the ESS < N/2 resampling rule is now applied at every
frame including frame 0, as the protocol states; each (prior, method) run has
its own reproducible random stream. Budget wording: the N-proposal /
2N-evaluation *allowance* is matched across methods (Stage 6.5 convention);
actual use is not — fresh uses N evaluations, regenerative 2N, persistent and
resample draw and discard their proposals.

## Results

96 test scenes × 2 familiar shapes × 3 scenarios × 3 conditions × 3 agents ×
4 priors × 6 inference methods, evaluated once. The evidence temperature chosen
on validation by the fixed rule was β = 0.03 for all three agents. Full
tables: `results/stage_7_5/20261128_belief_v1/REPORT.md`.

**Strongly incorrect prior (P(true identity) = 0.05), standard scenario**

| method | final P(true identity) | recovered | revision frame | final P(true trajectory) | ever generated near-true | ESS / 128 | unique hypotheses |
|---|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.995 | 0.995 | 0.36 | 0.947 | 1.000 | 105 | 17.6 |
| persistent | 0.058 | 0.056 | — | 0.000 | 0.002 | 1.7 | 127.8 |
| resample | 0.075 | 0.075 | — | 0.001 | 0.002 | 123 | 2.4 |
| regenerative | 0.990 | 0.990 | 0.60 | 0.958 | 0.993 | 125 | 4.1 |
| exact (same likelihood) | 0.991 | 0.990 | 0.33 | 0.958 | — | — | — |
| reference (privileged) | 1.000 | 1.000 | 0.21 | 0.966 | — | — | — |

**Neutral prior: blackout (frames 3–5 invisible) and conflict (frames 4–5 show the other shape)**

| method | blackout: P(true id) at end of blackout | blackout: final | conflict: minimum P(true id) | conflict: final |
|---|---:|---:|---:|---:|
| fresh | 0.897 | 0.993 | **0.020** | 0.989 |
| persistent | 0.545 | 0.532 | 0.470 | 0.535 |
| resample | 0.575 | 0.579 | 0.570 | 0.571 |
| regenerative | 0.966 | 0.990 | 0.933 | 0.987 |
| exact | 0.977 | 0.992 | 0.864 | 0.986 |
| reference (privileged) | 0.985 | 1.000 | 0.913 | 0.990 |

**Prespecified contrasts** (scene-paired 95% intervals, conditions pooled):

| | contrast | result |
|---|---|---|
| H1 | regenerative − persistent, final P(true id), strongly incorrect | +0.932 [+0.907, +0.950] |
| H1 | regenerative − resample, same | +0.915 [+0.888, +0.933] |
| H1 | regenerative − fresh, same | −0.004 [−0.018, +0.003] (null) |
| H2 | regenerative − fresh, occupancy Brier, neutral | +0.000 [−0.000, +0.000] (null) |
| H2 | regenerative − exact, occupancy Brier, neutral | +0.000 [+0.000, +0.001] (tiny gap) |
| H3 | regenerative − resample, final P(true id), blackout | +0.411 [+0.384, +0.438] |
| H4 | regenerative − resample, final P(true id), conflict | +0.417 [+0.389, +0.444] |
| H4 | regenerative − exact, minimum P(true id) during conflict | +0.069 [+0.044, +0.096] |
| H5 | exact (learned likelihood) − privileged reference, strongly incorrect | −0.009 [−0.037, +0.000] |

**Failure modes** (episodes × agents with final P(true identity) ≤ 0.5, out of 1,728 per cell):

| method | strongly incorrect, standard | neutral, conflict |
|---|---|---|
| persistent | 1,631 failed: 1,613 cannot generate, 18 evidence/model | 801 failed: 791 cannot generate, 10 evidence/model |
| resample | 1,599 failed: 1,581 cannot generate, 18 evidence/model | 741 failed: 730 cannot generate, 11 evidence/model |
| fresh | 9 failed: 6 evidence/model, 3 cannot retain | 20 failed: 14 evidence/model, 2 cannot retain, 4 insufficient probability |
| regenerative | 17 failed: all 17 evidence/model (exact inference also fails) | 22 failed: 15 evidence/model, 1 cannot accept, 4 cannot retain, 2 insufficient probability |

**Exploratory breakdown by occluder width** (announced in the 7.2 README before
this run; `results/stage_7_5/20261128_belief_v1_exploratory/EXPLORATORY.md`):
with 6- and 16-px occluders every competent method ends at P(true identity)
1.000. All residual errors are in the 26-px scenes, where, e.g. under a
strongly incorrect prior with blackout, exact = regenerative = 0.942,
fresh 0.960 (but trajectory 0.869 vs 0.906), and the privileged reference 1.000.

## Interpretation

**Verdicts.** H1 supported against persistent and resample-only inference,
unsupported against fresh inference (equal). H2 unsupported (regeneration and
fresh inference have the same occupancy Brier; both are near exact). H3 and
H4 supported as stated, but those contrasts are dominated by resample-only
inference's inability to generate the truth at all. H4's dip contrast is the
opposite of a virtue (see 3). H5: learned-likelihood exact inference ≈ the
privileged reference except in the most ambiguous scenes.

1. **Why beliefs fail to revise: almost always "cannot generate".**
   Persistent and resample-only populations start from the (wrong) prior and
   never contain a near-true hypothesis (0.2% of episodes). Weighting cannot
   promote a hypothesis that was never imagined. Regeneration fixes this by
   proposing new hypotheses from the amortized network, and then fails only
   when exact inference fails too.
2. **Fresh inference generates well but has no memory.** It matches
   regeneration on recovery and Brier, but every frame it re-imagines from the
   current proposal. Conflicting evidence therefore captures it completely: during
   the two decoy frames its belief in the true identity falls to 0.02 (exact
   inference: 0.86). It recovers only once the true evidence returns. It also
   loses more during a blackout (0.90 vs 0.97). Memory plus regeneration
   is what gives robustness.
3. **"Resisting" conflict better than exact Bayes is impoverishment, not
   wisdom.** Regenerative particles dip to 0.93 while the exact posterior dips
   to 0.86. With only ~4 unique hypotheses, the particle set simply does not
   represent the alternative explanation that the decoy frames support. This is
   overconfidence relative to the correct posterior that happens to look like
   resistance. The same mechanism makes persistent/resample inference "stable"
   at wrong beliefs.
4. **The prior manipulation is weak relative to the evidence.** With β = 0.03
   one or two frames of evidence overturn even a 95:5 wrong prior for exact
   inference (revision frame 0.3–0.6). The informative contrasts are therefore
   about generating and retaining hypotheses, not about overcoming strong
   priors.
5. **Ambiguity lives in wide occluders, not turbidity** (as predicted from
   7.2): only 26-px scenes leave errors; there the learned likelihood is worse
   than the simulator likelihood (0.94 vs 1.00).

## Limitations

The hypothesis space contains only familiar shapes and cardinal motion with the
supplied transition (unfamiliar objects: Stage 7.6). Matched allowance, not
matched use, of the computational budget. Three agents (seed pairs). The
learned likelihood treats pixels as independent (tempered by β).

## Completion status

| | |
|---|---|
| Implemented | yes |
| Tested | 5 unit tests (66 repository tests passed before the run) |
| Executed | yes, once, frozen protocol, 96 scenes |
| Verified | `--verify`: 8 artifacts, summary rebuilt from raw metrics, 970 protected files unchanged (`verify.log`) |
| Scientifically supported | H1 (vs persistent/resample), H3, H4 (final), H5 (approximately equal) |
| Scientifically unsupported | H1 (vs fresh), H2 |
| Blocked | none |
