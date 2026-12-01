# Stage 8.1 acoustic environment validation (SMOKE)

Verdict: **environment rejected** (all criteria pass: False).

2 scenes x 7 families x 2 shapes x 12 frames, 3 poses, 3 acoustic x 3 optical conditions. Device: cpu (numpy).

| Criterion | Pass | Detail |
|---|---|---|
| E exact invariances | True | sequences fully checked: 42 |
| G geometry | True | max range difference 0.00e+00 m |
| S shadows | True | in-fan pings with cells wholly behind: 914/1003 |
| R range | False | 28301/29132 beams |
| A alignment | True | see summary.json by family |
| D degradation | True | AUROC per family, pose and condition |
| C coverage | True | rate 1.0 over 1003 in-fan pings |

Figures: overview.png, families.png, conditions.png, poses.png, validation.png, sequence.gif.

Descriptive statistics (not hypotheses) are in summary.json under `descriptive`, `levels_by_range` and `false_returns`. The interpretation is in research/stage_8_1/README.md.
