# Stage 7.6 executed report — unfamiliar underwater object discovery

Generated from `raw_exploratory.npz` / `raw_confirmatory.npz`. Interpretation: `research/stage_7_6/README.md`.
Means over scenes (two shapes per family averaged, learned seeds averaged), conditions pooled unless stated.

## exploratory: means

| metric | familiar | scale_10 | scale_20 | geometry | motion | combined |
|---|---:|---:|---:|---:|---:|---:|
| temporal_unseen_balanced_brier | n/a | n/a | n/a | n/a | n/a | n/a |
| temporal_deep_balanced_brier | n/a | n/a | n/a | n/a | n/a | n/a |
| temporal_unseen_iou | n/a | n/a | n/a | n/a | n/a | n/a |
| temporal_unseen_recall | n/a | n/a | n/a | n/a | n/a | n/a |
| temporal_completion_agreement | n/a | n/a | n/a | n/a | n/a | n/a |
| temporal_truth_agreement | n/a | n/a | n/a | n/a | n/a | n/a |
| frame_unseen_balanced_brier | n/a | n/a | n/a | n/a | n/a | n/a |
| cvae_best_unseen_iou | n/a | n/a | n/a | n/a | n/a | n/a |
| cvae_coverage90 | n/a | n/a | n/a | n/a | n/a | n/a |
| cvae_familiar_like_rate | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 |
| cvae_truth_match_rate | 1.0000 | 0.5312 | 0.6667 | 0.0000 | 1.0000 | 0.0000 |
| cvae_valid_rate | 1.0000 | 0.7917 | 0.0000 | 0.0000 | 1.0000 | 0.0000 |
| cvae_unseen_diversity | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| structured_unseen_balanced_brier | n/a | n/a | n/a | n/a | n/a | n/a |
| reference_familiar_unseen_balanced_brier | n/a | n/a | n/a | n/a | n/a | n/a |
| family_oracle_unseen_balanced_brier | n/a | n/a | n/a | n/a | n/a | n/a |
| forecaster_future_balanced_brier | 0.0135 | 0.0150 | 0.0704 | 0.0250 | 0.0672 | 0.1033 |
| trajectory_cvae_coverage | 0.4167 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| structured_rollout_future_balanced_brier | 0.0000 | 0.2787 | 0.1774 | 0.0964 | 0.0890 | 0.1377 |
| family_oracle_future_balanced_brier | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| static_misfit | 0.0000 | 0.6760 | 0.2590 | 0.7861 | 0.0000 | 0.8040 |
| trajectory_misfit | 0.0000 | 0.6777 | 0.2590 | 0.8090 | 0.4500 | 1.0180 |
| temporal_unseen_entropy | 0.0002 | 0.0002 | 0.0001 | 0.0002 | 0.0002 | 0.0002 |

## exploratory: paired difference vs familiar (key metrics)

| family | temporal unseen bal. Brier | oracle unseen bal. Brier | CVAE best unseen IoU | forecaster future bal. Brier |
|---|---|---|---|---|
| scale_10 | undefined | undefined | undefined | +0.0015 [+0.0015, +0.0015] |
| scale_20 | undefined | undefined | undefined | +0.0570 [+0.0570, +0.0570] |
| geometry | undefined | undefined | undefined | +0.0115 [+0.0115, +0.0115] |
| motion | undefined | undefined | undefined | +0.0537 [+0.0537, +0.0537] |
| combined | undefined | undefined | undefined | +0.0898 [+0.0898, +0.0898] |

## exploratory: novelty AUROC (family vs familiar; scene-bootstrap interval)

| family | static_misfit | trajectory_misfit | cvae_unseen_diversity | temporal_unseen_entropy |
|---|---|---|---|---|
| scale_10 | 1.000 [1.0, 1.0] | 1.000 [1.0, 1.0] | 0.500 [0.5, 0.5] | 0.194 [0.19444444444444445, 0.19444444444444445] |
| scale_20 | 1.000 [1.0, 1.0] | 1.000 [1.0, 1.0] | 0.500 [0.5, 0.5] | 0.000 [0.0, 0.0] |
| geometry | 1.000 [1.0, 1.0] | 1.000 [1.0, 1.0] | 0.500 [0.5, 0.5] | 0.278 [0.2777777777777778, 0.2777777777777778] |
| motion | 0.500 [0.5, 0.5] | 1.000 [1.0, 1.0] | 0.500 [0.5, 0.5] | 0.500 [0.5, 0.5] |
| combined | 1.000 [1.0, 1.0] | 1.000 [1.0, 1.0] | 0.500 [0.5, 0.5] | 0.444 [0.4444444444444444, 0.4444444444444444] |

## exploratory: forcing (CVAE samples familiar-like vs truth-matching)

| family | familiar-like | truth-match | difference |
|---|---:|---:|---|
| familiar | 1.0000 | 1.0000 | +0.0000 [+0.0000, +0.0000] |
| scale_10 | 0.0000 | 0.5312 | -0.5312 [-0.5312, -0.5312] |
| scale_20 | 0.0000 | 0.6667 | -0.6667 [-0.6667, -0.6667] |
| geometry | 0.0000 | 0.0000 | +0.0000 [+0.0000, +0.0000] |
| motion | 1.0000 | 1.0000 | +0.0000 [+0.0000, +0.0000] |
| combined | 0.0000 | 0.0000 | +0.0000 [+0.0000, +0.0000] |

## confirmatory: means

| metric | familiar | polygons |
|---|---:|---:|
| temporal_unseen_balanced_brier | 0.0005 | 0.0733 |
| temporal_deep_balanced_brier | n/a | n/a |
| temporal_unseen_iou | 0.9990 | 0.4371 |
| temporal_unseen_recall | 0.9990 | 0.9530 |
| temporal_completion_agreement | 0.9990 | 0.8131 |
| temporal_truth_agreement | 0.9990 | 0.4371 |
| frame_unseen_balanced_brier | 0.0000 | 0.0722 |
| cvae_best_unseen_iou | 0.9979 | 0.4231 |
| cvae_coverage90 | 1.0000 | 0.0000 |
| cvae_familiar_like_rate | 1.0000 | 0.0000 |
| cvae_truth_match_rate | 1.0000 | 0.0000 |
| cvae_valid_rate | 0.9861 | 0.5208 |
| cvae_unseen_diversity | 0.0000 | 0.0004 |
| structured_unseen_balanced_brier | 0.0000 | 0.2681 |
| reference_familiar_unseen_balanced_brier | 0.0000 | 0.0535 |
| family_oracle_unseen_balanced_brier | 0.0000 | 0.0000 |
| forecaster_future_balanced_brier | 0.0225 | 0.0132 |
| trajectory_cvae_coverage | 0.2500 | 0.0000 |
| structured_rollout_future_balanced_brier | 0.0000 | 0.2872 |
| family_oracle_future_balanced_brier | 0.0000 | 0.0000 |
| static_misfit | 0.0000 | 0.5441 |
| trajectory_misfit | 0.0000 | 0.8648 |
| temporal_unseen_entropy | 0.0027 | 0.0131 |

## confirmatory: paired difference vs familiar (key metrics)

| family | temporal unseen bal. Brier | oracle unseen bal. Brier | CVAE best unseen IoU | forecaster future bal. Brier |
|---|---|---|---|---|
| polygons | +0.0727 [+0.0727, +0.0727] | +0.0000 [+0.0000, +0.0000] | -0.5748 [-0.5748, -0.5748] | -0.0092 [-0.0092, -0.0092] |

## confirmatory: novelty AUROC (family vs familiar; scene-bootstrap interval)

| family | static_misfit | trajectory_misfit | cvae_unseen_diversity | temporal_unseen_entropy |
|---|---|---|---|---|
| polygons | 1.000 [1.0, 1.0] | 1.000 [1.0, 1.0] | 1.000 [1.0, 1.0] | 1.000 [1.0, 1.0] |

## confirmatory: forcing (CVAE samples familiar-like vs truth-matching)

| family | familiar-like | truth-match | difference |
|---|---:|---:|---|
| familiar | 1.0000 | 1.0000 | +0.0000 [+0.0000, +0.0000] |
| polygons | 0.0000 | 0.0000 | +0.0000 [+0.0000, +0.0000] |

## Confirmatory tests (frozen polygons)

- C1: +0.0727 [+0.0727, +0.0727] — temporal unseen balanced Brier worse on polygons than familiar (paired difference interval > 0)
- C2: +0.0000 [+0.0000, +0.0000] — on polygons, CVAE familiar-like rate exceeds truth-match rate (paired difference interval > 0)
- C3: AUROC 1.000, interval [1.0, 1.0] — trajectory-misfit AUROC (polygons vs familiar) > 0.5 with bootstrap interval excluding 0.5

Device: mps. Protected files verified: 0.
