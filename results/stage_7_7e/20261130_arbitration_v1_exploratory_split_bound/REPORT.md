# Stage 7.7E post hoc analysis: what could a perfect familiar/unfamiliar split close?

POST HOC and exploratory (decided after the verdicts were seen). Descriptive, no intervals. Source: `experiments/stage_7_7e_exploratory_split_bound.py`, reading `20261130_arbitration_v1/raw_metrics.npz`.

## 1. Independent recomputation of the frozen ratios (numpy only)

| ratio | recomputed | frozen | match |
|---|---:|---:|---|
| closure_mixture | -0.003808 | -0.003808 | True |
| closure_fixed_prior | -0.015714 | -0.015714 | True |
| closure_novelty_gate | 0.372550 | 0.372550 | True |
| closure_novelty_verified | 0.223956 | 0.223956 | True |
| closure_arbiter | 0.372550 | 0.372550 | True |
| removed_strip_library | 0.693196 | 0.693196 | True |
| removed_strip_uniform | 0.696902 | 0.696902 | True |
| removed_strip_mixture | 0.696702 | 0.696702 | True |
| removed_strip_arbiter | 0.716495 | 0.716495 | True |

## 2. Closure a perfect familiar/unfamiliar split would reach (no verification)

Familiar and motion families: all trust in `hybrid`; the other six: all trust on the broad side, split by epsilon. Same pooling as `closure_arbiter` (0.373).

| epsilon | closure | kind | design check 5 (6 scenes) |
|---|---:|---|---:|
| 0 | 0.779 | exact | 0.71 |
| 1/6 | 0.658 | lower bound (convexity) | 0.84 |
| 1/3 | 0.538 | lower bound (convexity) | 0.85 |

## 3. Per family (shares of pooled strip squared error)

Closures within a family divide by that family's own gap (`uniform` − best source); they are unstable where that gap is small (scale 20, compositions).

| family | best source | share of the gap | share of the arbiter's residual | share of A1 | arbiter's closure in the family | perfect split, epsilon 1/3 (lower bound) | perfect split, epsilon 0 (exact) |
|---|---|---:|---:|---:|---:|---:|---:|
| familiar | hybrid | 0.28 | 0.12 | 0.38 | 0.74 | 1.00 | 1.00 |
| polygons | library | 0.06 | 0.13 | -0.05 | -0.22 | 0.89 | 1.00 |
| scale_10 | library | 0.04 | 0.12 | 0.01 | -0.77 | 0.12 | 1.00 |
| scale_20 | library | 0.02 | -0.10 | 0.43 | 3.60 | -10.36 | 1.00 |
| geometry | smooth | 0.20 | 0.34 | -0.09 | -0.08 | 0.69 | 0.40 |
| motion | hybrid | 0.22 | 0.08 | 0.32 | 0.77 | 1.00 | 1.00 |
| combined | smooth | 0.18 | 0.29 | -0.00 | -0.02 | 0.68 | 0.41 |
| compositions | library | 0.00 | 0.03 | -0.01 | -4.04 | -7.93 | 1.00 |

For comparison, the same closure computed from the scene-equal mean Brier values of the frozen report (a different pooling, not the frozen estimand): 0.461.
