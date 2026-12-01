# Stage 7.6 executed report — unfamiliar underwater object discovery

Generated from `raw_exploratory.npz` / `raw_confirmatory.npz`. Interpretation: `research/stage_7_6/README.md`.
Means over scenes (two shapes per family averaged, learned seeds averaged), conditions pooled unless stated.

## exploratory: means

| metric | familiar | scale_10 | scale_20 | geometry | motion | combined |
|---|---:|---:|---:|---:|---:|---:|
| temporal_unseen_balanced_brier | 0.0183 | 0.0637 | 0.3392 | 0.1363 | 0.0218 | 0.1429 |
| temporal_deep_balanced_brier | 0.0288 | 0.0891 | 0.3745 | 0.2495 | 0.0398 | 0.2680 |
| temporal_unseen_iou | 0.9452 | 0.3796 | 0.3116 | 0.1339 | 0.9340 | 0.1333 |
| temporal_unseen_recall | 0.9511 | 0.8976 | 0.3119 | 0.7997 | 0.9430 | 0.7873 |
| temporal_completion_agreement | 0.9924 | 0.8126 | 0.6943 | 0.6422 | 0.9904 | 0.6332 |
| temporal_truth_agreement | 0.9924 | 0.4055 | 0.3162 | 0.1387 | 0.9904 | 0.1379 |
| frame_unseen_balanced_brier | 0.0243 | 0.0964 | 0.3469 | 0.1519 | 0.0263 | 0.1510 |
| cvae_best_unseen_iou | 0.9430 | 0.3798 | 0.3088 | 0.1358 | 0.9308 | 0.1333 |
| cvae_coverage90 | 0.9089 | 0.0038 | 0.0301 | 0.0000 | 0.8932 | 0.0000 |
| cvae_familiar_like_rate | 0.9516 | 0.0573 | 0.0078 | 0.0348 | 0.9464 | 0.0211 |
| cvae_truth_match_rate | 0.9436 | 0.3205 | 0.1909 | 0.0006 | 0.9383 | 0.0008 |
| cvae_valid_rate | 0.9219 | 0.6126 | 0.0275 | 0.1200 | 0.9061 | 0.1126 |
| cvae_unseen_diversity | 0.0001 | 0.0002 | 0.0001 | 0.0003 | 0.0001 | 0.0003 |
| structured_unseen_balanced_brier | 0.0155 | 0.1259 | 0.3678 | 0.1804 | 0.0298 | 0.2039 |
| reference_familiar_unseen_balanced_brier | 0.0117 | 0.0723 | 0.3385 | 0.1314 | 0.2047 | 0.2334 |
| family_oracle_unseen_balanced_brier | 0.0117 | 0.0416 | 0.0023 | 0.0464 | 0.0136 | 0.0461 |
| forecaster_future_balanced_brier | 0.0332 | 0.0470 | 0.1160 | 0.0777 | 0.1252 | 0.1682 |
| trajectory_cvae_coverage | 0.5553 | 0.0000 | 0.0032 | 0.0000 | 0.0000 | 0.0000 |
| structured_rollout_future_balanced_brier | 0.0122 | 0.2075 | 0.2002 | 0.1493 | 0.1596 | 0.2533 |
| family_oracle_future_balanced_brier | 0.0085 | 0.0278 | 0.0012 | 0.0316 | 0.0079 | 0.0236 |
| static_misfit | 0.0157 | 0.5614 | 0.2345 | 0.7960 | 0.0450 | 0.7705 |
| trajectory_misfit | 0.0099 | 0.6921 | 0.3073 | 1.0137 | 0.6362 | 1.2656 |
| temporal_unseen_entropy | 0.0106 | 0.0247 | 0.0057 | 0.0304 | 0.0108 | 0.0282 |

## exploratory: paired difference vs familiar (key metrics)

| family | temporal unseen bal. Brier | oracle unseen bal. Brier | CVAE best unseen IoU | forecaster future bal. Brier |
|---|---|---|---|---|
| scale_10 | +0.0424 [+0.0355, +0.0496] | +0.0274 [+0.0144, +0.0437] | -0.5546 [-0.5851, -0.5248] | +0.0137 [+0.0054, +0.0226] |
| scale_20 | +0.3054 [+0.2755, +0.3333] | -0.0091 [-0.0157, -0.0035] | -0.6046 [-0.6634, -0.5396] | +0.0828 [+0.0722, +0.0912] |
| geometry | +0.1170 [+0.1073, +0.1268] | +0.0337 [+0.0181, +0.0523] | -0.8050 [-0.8354, -0.7725] | +0.0444 [+0.0355, +0.0531] |
| motion | +0.0028 [-0.0110, +0.0149] | +0.0018 [-0.0048, +0.0093] | -0.0100 [-0.0412, +0.0235] | +0.0919 [+0.0771, +0.1057] |
| combined | +0.1277 [+0.1149, +0.1409] | +0.0381 [+0.0182, +0.0623] | -0.8001 [-0.8314, -0.7643] | +0.1350 [+0.1195, +0.1511] |

## exploratory: novelty AUROC (family vs familiar; scene-bootstrap interval)

| family | static_misfit | trajectory_misfit | cvae_unseen_diversity | temporal_unseen_entropy |
|---|---|---|---|---|
| scale_10 | 0.987 [0.9784713084795321, 0.9950154622395833] | 0.994 [0.9876659606214797, 0.9981915886019483] | 0.677 [0.6353659924165702, 0.7204370192539545] | 0.619 [0.570362232349537, 0.6704356252411265] |
| scale_20 | 0.978 [0.9628849735966435, 0.9904815297067902] | 0.990 [0.9803477346161266, 0.996929328824267] | 0.617 [0.5856647632740162, 0.6521183720341435] | 0.515 [0.4636351785542053, 0.564451015142747] |
| geometry | 0.992 [0.9858091164966201, 0.9974923854775829] | 0.997 [0.9937028524987841, 0.9996675284889817] | 0.795 [0.7503458658854166, 0.8388698624975887] | 0.715 [0.6697040322386189, 0.7670551818094136] |
| motion | 0.497 [0.4833493155836342, 0.5093900565283108] | 0.995 [0.9894972440187926, 0.9994766953341241] | 0.516 [0.4728150921103395, 0.5605577256944444] | 0.508 [0.458362117814429, 0.5562462323977623] |
| combined | 0.993 [0.9867355045027538, 0.9979609659387688] | 0.999 [0.9983181986764514, 1.0] | 0.792 [0.7414800196518133, 0.841371738763503] | 0.722 [0.6695098500192902, 0.776100742669753] |

## exploratory: forcing (CVAE samples familiar-like vs truth-matching)

| family | familiar-like | truth-match | difference |
|---|---:|---:|---|
| familiar | 0.9516 | 0.9436 | +0.0080 [+0.0044, +0.0122] |
| scale_10 | 0.0573 | 0.3205 | -0.2633 [-0.3227, -0.2052] |
| scale_20 | 0.0078 | 0.1909 | -0.1831 [-0.2172, -0.1493] |
| geometry | 0.0348 | 0.0006 | +0.0342 [+0.0252, +0.0442] |
| motion | 0.9464 | 0.9383 | +0.0081 [+0.0046, +0.0119] |
| combined | 0.0211 | 0.0008 | +0.0203 [+0.0148, +0.0261] |

## confirmatory: means

| metric | familiar | polygons |
|---|---:|---:|
| temporal_unseen_balanced_brier | 0.0169 | 0.0910 |
| temporal_deep_balanced_brier | 0.0292 | 0.1245 |
| temporal_unseen_iou | 0.9474 | 0.2245 |
| temporal_unseen_recall | 0.9542 | 0.8544 |
| temporal_completion_agreement | 0.9925 | 0.6840 |
| temporal_truth_agreement | 0.9925 | 0.2482 |
| frame_unseen_balanced_brier | 0.0247 | 0.0977 |
| cvae_best_unseen_iou | 0.9480 | 0.2274 |
| cvae_coverage90 | 0.9149 | 0.0003 |
| cvae_familiar_like_rate | 0.9525 | 0.0265 |
| cvae_truth_match_rate | 0.9446 | 0.0194 |
| cvae_valid_rate | 0.9292 | 0.4943 |
| cvae_unseen_diversity | 0.0001 | 0.0002 |
| structured_unseen_balanced_brier | 0.0150 | 0.1509 |
| reference_familiar_unseen_balanced_brier | 0.0106 | 0.0722 |
| family_oracle_unseen_balanced_brier | 0.0106 | 0.0291 |
| forecaster_future_balanced_brier | 0.0333 | 0.0566 |
| trajectory_cvae_coverage | 0.5587 | 0.0000 |
| structured_rollout_future_balanced_brier | 0.0125 | 0.1673 |
| family_oracle_future_balanced_brier | 0.0087 | 0.0182 |
| static_misfit | 0.0228 | 0.6946 |
| trajectory_misfit | 0.0188 | 0.8419 |
| temporal_unseen_entropy | 0.0092 | 0.0202 |

## confirmatory: paired difference vs familiar (key metrics)

| family | temporal unseen bal. Brier | oracle unseen bal. Brier | CVAE best unseen IoU | forecaster future bal. Brier |
|---|---|---|---|---|
| polygons | +0.0734 [+0.0606, +0.0892] | +0.0177 [+0.0085, +0.0283] | -0.7178 [-0.7558, -0.6769] | +0.0233 [+0.0166, +0.0304] |

## confirmatory: novelty AUROC (family vs familiar; scene-bootstrap interval)

| family | static_misfit | trajectory_misfit | cvae_unseen_diversity | temporal_unseen_entropy |
|---|---|---|---|---|
| polygons | 0.994 [0.9872151490247454, 0.9990042798375061] | 0.996 [0.9907035996827861, 0.9999939718364198] | 0.700 [0.6586223837770062, 0.7433045940634645] | 0.625 [0.5688344696421682, 0.6856128080391589] |

## confirmatory: forcing (CVAE samples familiar-like vs truth-matching)

| family | familiar-like | truth-match | difference |
|---|---:|---:|---|
| familiar | 0.9525 | 0.9446 | +0.0078 [+0.0041, +0.0121] |
| polygons | 0.0265 | 0.0194 | +0.0070 [-0.0059, +0.0213] |

## Confirmatory tests (frozen polygons)

- C1: +0.0734 [+0.0606, +0.0892] — temporal unseen balanced Brier worse on polygons than familiar (paired difference interval > 0)
- C2: +0.0070 [-0.0059, +0.0213] — on polygons, CVAE familiar-like rate exceeds truth-match rate (paired difference interval > 0)
- C3: AUROC 0.996, interval [0.9907035996827861, 0.9999939718364198] — trajectory-misfit AUROC (polygons vs familiar) > 0.5 with bootstrap interval excluding 0.5

Device: mps. Protected files verified: 1104.
