# Stage 7.3 executed report — generative underwater imagination

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_3/README.md`. Each generator draws K = 32 masks per frame. Means are over frames with hidden object pixels (deep_*: object pixels in the deep region), then scenes. Reference rows are privileged.

## familiar shapes

| generator | condition | unseen_marginal_brier | unseen_energy_score | unseen_coverage_iou90 | unseen_best_iou | unseen_nearest_error | unseen_diversity | visible_diversity | valid_rate | deep_energy_score | deep_coverage_iou90 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single_reconstruction | clean | 0.0089 | 0.0364 | 0.8814 | 0.9340 | 0.0089 | 0.0000 | 0.0000 | 0.8727 | 0.0705 | 0.8105 |
| factorized | clean | 0.0074 | 0.0243 | 0.8871 | 0.9427 | 0.0112 | 0.0118 | 0.0001 | 0.6410 | 0.0462 | 0.8139 |
| cvae | clean | 0.0089 | 0.0359 | 0.8880 | 0.9357 | 0.0088 | 0.0001 | 0.0000 | 0.8735 | 0.0719 | 0.8136 |
| cvae_shuffled | clean | 0.0089 | 0.0359 | 0.8882 | 0.9356 | 0.0088 | 0.0001 | 0.0000 | 0.8731 | 0.0718 | 0.8111 |
| structured | clean | 0.0070 | 0.0175 | 0.9395 | 0.9767 | 0.0040 | 0.0100 | 0.0002 | 1.0000 | 0.0361 | 0.8985 |
| structured_shuffled | clean | 0.0070 | 0.0182 | 0.9118 | 0.9484 | 0.0107 | 0.0100 | 0.0002 | 0.8436 | 0.0373 | 0.8491 |
| reference_familiar | clean | 0.0043 | 0.0096 | 0.9613 | 0.9864 | 0.0020 | 0.0083 | 0.0000 | 1.0000 | 0.0202 | 0.9285 |
| reference_expanded | clean | 0.0045 | 0.0100 | 0.9607 | 0.9805 | 0.0030 | 0.0051 | 0.0000 | 1.0000 | 0.0212 | 0.9255 |
| single_reconstruction | low | 0.0074 | 0.0324 | 0.8940 | 0.9448 | 0.0074 | 0.0000 | 0.0000 | 0.8894 | 0.0645 | 0.8188 |
| factorized | low | 0.0060 | 0.0215 | 0.8944 | 0.9497 | 0.0092 | 0.0103 | 0.0001 | 0.6388 | 0.0421 | 0.8219 |
| cvae | low | 0.0073 | 0.0320 | 0.8969 | 0.9448 | 0.0072 | 0.0001 | 0.0000 | 0.8821 | 0.0654 | 0.8205 |
| cvae_shuffled | low | 0.0073 | 0.0319 | 0.8966 | 0.9447 | 0.0072 | 0.0001 | 0.0000 | 0.8819 | 0.0653 | 0.8207 |
| structured | low | 0.0057 | 0.0154 | 0.9457 | 0.9800 | 0.0032 | 0.0084 | 0.0001 | 1.0000 | 0.0320 | 0.9078 |
| structured_shuffled | low | 0.0057 | 0.0161 | 0.9185 | 0.9546 | 0.0088 | 0.0084 | 0.0001 | 0.8568 | 0.0333 | 0.8629 |
| reference_familiar | low | 0.0031 | 0.0070 | 0.9700 | 0.9893 | 0.0016 | 0.0060 | 0.0000 | 1.0000 | 0.0153 | 0.9448 |
| reference_expanded | low | 0.0032 | 0.0074 | 0.9691 | 0.9849 | 0.0022 | 0.0036 | 0.0000 | 1.0000 | 0.0162 | 0.9423 |
| single_reconstruction | high | 0.0045 | 0.0267 | 0.9154 | 0.9661 | 0.0045 | 0.0000 | 0.0000 | 0.8753 | 0.0521 | 0.8521 |
| factorized | high | 0.0035 | 0.0176 | 0.9235 | 0.9696 | 0.0049 | 0.0057 | 0.0003 | 0.6079 | 0.0337 | 0.8597 |
| cvae | high | 0.0049 | 0.0273 | 0.9174 | 0.9648 | 0.0048 | 0.0001 | 0.0000 | 0.8455 | 0.0546 | 0.8456 |
| cvae_shuffled | high | 0.0049 | 0.0273 | 0.9168 | 0.9648 | 0.0048 | 0.0001 | 0.0000 | 0.8451 | 0.0545 | 0.8458 |
| structured | high | 0.0031 | 0.0102 | 0.9676 | 0.9903 | 0.0014 | 0.0049 | 0.0002 | 1.0000 | 0.0218 | 0.9457 |
| structured_shuffled | high | 0.0031 | 0.0114 | 0.9410 | 0.9732 | 0.0046 | 0.0049 | 0.0002 | 0.8384 | 0.0238 | 0.9066 |
| reference_familiar | high | 0.0014 | 0.0037 | 0.9867 | 0.9958 | 0.0006 | 0.0029 | 0.0000 | 1.0000 | 0.0083 | 0.9752 |
| reference_expanded | high | 0.0016 | 0.0042 | 0.9860 | 0.9943 | 0.0009 | 0.0020 | 0.0000 | 1.0000 | 0.0096 | 0.9738 |
| single_reconstruction | all | 0.0069 | 0.0318 | 0.8969 | 0.9483 | 0.0069 | 0.0000 | 0.0000 | 0.8791 | 0.0624 | 0.8271 |
| factorized | all | 0.0056 | 0.0212 | 0.9017 | 0.9540 | 0.0084 | 0.0093 | 0.0002 | 0.6292 | 0.0406 | 0.8318 |
| cvae | all | 0.0070 | 0.0317 | 0.9008 | 0.9484 | 0.0069 | 0.0001 | 0.0000 | 0.8670 | 0.0640 | 0.8266 |
| cvae_shuffled | all | 0.0070 | 0.0317 | 0.9005 | 0.9483 | 0.0069 | 0.0001 | 0.0000 | 0.8667 | 0.0639 | 0.8259 |
| structured | all | 0.0053 | 0.0144 | 0.9509 | 0.9823 | 0.0029 | 0.0078 | 0.0002 | 1.0000 | 0.0300 | 0.9173 |
| structured_shuffled | all | 0.0053 | 0.0152 | 0.9238 | 0.9587 | 0.0080 | 0.0078 | 0.0002 | 0.8463 | 0.0314 | 0.8728 |
| reference_familiar | all | 0.0030 | 0.0067 | 0.9727 | 0.9905 | 0.0014 | 0.0057 | 0.0000 | 1.0000 | 0.0146 | 0.9495 |
| reference_expanded | all | 0.0031 | 0.0072 | 0.9719 | 0.9866 | 0.0020 | 0.0036 | 0.0000 | 1.0000 | 0.0157 | 0.9472 |

## held_out shapes

| generator | condition | unseen_marginal_brier | unseen_energy_score | unseen_coverage_iou90 | unseen_best_iou | unseen_nearest_error | unseen_diversity | visible_diversity | valid_rate | deep_energy_score | deep_coverage_iou90 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single_reconstruction | clean | 0.1245 | 0.3431 | 0.0000 | 0.1298 | 0.1245 | 0.0000 | 0.0000 | 0.1164 | 0.3569 | 0.0000 |
| factorized | clean | 0.1208 | 0.2951 | 0.0000 | 0.1429 | 0.1309 | 0.0342 | 0.0016 | 0.0307 | 0.2873 | 0.0000 |
| cvae | clean | 0.1206 | 0.3318 | 0.0000 | 0.1349 | 0.1201 | 0.0005 | 0.0001 | 0.1623 | 0.3421 | 0.0000 |
| cvae_shuffled | clean | 0.1206 | 0.3317 | 0.0000 | 0.1348 | 0.1202 | 0.0005 | 0.0001 | 0.1615 | 0.3418 | 0.0000 |
| structured | clean | 0.0865 | 0.2433 | 0.0000 | 0.2068 | 0.0826 | 0.0482 | 0.0111 | 1.0000 | 0.2648 | 0.0000 |
| structured_shuffled | clean | 0.0865 | 0.2335 | 0.0033 | 0.1697 | 0.1018 | 0.0482 | 0.0111 | 0.1908 | 0.2542 | 0.0054 |
| reference_familiar | clean | 0.0982 | 0.2894 | 0.0000 | 0.1989 | 0.1041 | 0.0277 | 0.0009 | 1.0000 | 0.3049 | 0.0000 |
| reference_expanded | clean | 0.0042 | 0.0144 | 0.9053 | 0.9333 | 0.0044 | 0.0123 | 0.0000 | 1.0000 | 0.0364 | 0.8024 |
| single_reconstruction | low | 0.1252 | 0.3449 | 0.0000 | 0.1331 | 0.1252 | 0.0000 | 0.0000 | 0.1647 | 0.3650 | 0.0000 |
| factorized | low | 0.1204 | 0.2950 | 0.0000 | 0.1442 | 0.1297 | 0.0320 | 0.0015 | 0.0373 | 0.2899 | 0.0000 |
| cvae | low | 0.1207 | 0.3321 | 0.0000 | 0.1355 | 0.1202 | 0.0005 | 0.0001 | 0.1771 | 0.3440 | 0.0000 |
| cvae_shuffled | low | 0.1207 | 0.3320 | 0.0000 | 0.1354 | 0.1202 | 0.0005 | 0.0001 | 0.1764 | 0.3437 | 0.0000 |
| structured | low | 0.0876 | 0.2456 | 0.0000 | 0.2059 | 0.0825 | 0.0453 | 0.0114 | 1.0000 | 0.2693 | 0.0000 |
| structured_shuffled | low | 0.0876 | 0.2357 | 0.0006 | 0.1673 | 0.1016 | 0.0453 | 0.0114 | 0.1957 | 0.2578 | 0.0013 |
| reference_familiar | low | 0.1029 | 0.3043 | 0.0000 | 0.1921 | 0.1066 | 0.0184 | 0.0001 | 1.0000 | 0.3259 | 0.0000 |
| reference_expanded | low | 0.0040 | 0.0140 | 0.9119 | 0.9365 | 0.0040 | 0.0104 | 0.0000 | 1.0000 | 0.0356 | 0.8164 |
| single_reconstruction | high | 0.1259 | 0.3475 | 0.0000 | 0.1510 | 0.1259 | 0.0000 | 0.0000 | 0.3224 | 0.3918 | 0.0000 |
| factorized | high | 0.1194 | 0.2973 | 0.0000 | 0.1584 | 0.1252 | 0.0230 | 0.0014 | 0.1250 | 0.3101 | 0.0000 |
| cvae | high | 0.1249 | 0.3401 | 0.0000 | 0.1526 | 0.1244 | 0.0006 | 0.0001 | 0.2472 | 0.3796 | 0.0000 |
| cvae_shuffled | high | 0.1249 | 0.3399 | 0.0000 | 0.1525 | 0.1245 | 0.0006 | 0.0001 | 0.2464 | 0.3794 | 0.0000 |
| structured | high | 0.0919 | 0.2554 | 0.0000 | 0.1980 | 0.0848 | 0.0417 | 0.0131 | 1.0000 | 0.2915 | 0.0000 |
| structured_shuffled | high | 0.0919 | 0.2464 | 0.0007 | 0.1647 | 0.1043 | 0.0417 | 0.0131 | 0.1990 | 0.2799 | 0.0006 |
| reference_familiar | high | 0.1006 | 0.3024 | 0.0000 | 0.1923 | 0.1027 | 0.0148 | 0.0006 | 1.0000 | 0.3236 | 0.0000 |
| reference_expanded | high | 0.0031 | 0.0114 | 0.9326 | 0.9533 | 0.0028 | 0.0077 | 0.0000 | 1.0000 | 0.0292 | 0.8638 |
| single_reconstruction | all | 0.1252 | 0.3452 | 0.0000 | 0.1380 | 0.1252 | 0.0000 | 0.0000 | 0.2012 | 0.3712 | 0.0000 |
| factorized | all | 0.1202 | 0.2958 | 0.0000 | 0.1485 | 0.1286 | 0.0297 | 0.0015 | 0.0643 | 0.2958 | 0.0000 |
| cvae | all | 0.1221 | 0.3347 | 0.0000 | 0.1410 | 0.1215 | 0.0005 | 0.0001 | 0.1955 | 0.3552 | 0.0000 |
| cvae_shuffled | all | 0.1221 | 0.3345 | 0.0000 | 0.1409 | 0.1216 | 0.0005 | 0.0001 | 0.1947 | 0.3549 | 0.0000 |
| structured | all | 0.0887 | 0.2481 | 0.0000 | 0.2036 | 0.0833 | 0.0451 | 0.0119 | 1.0000 | 0.2752 | 0.0000 |
| structured_shuffled | all | 0.0887 | 0.2385 | 0.0015 | 0.1672 | 0.1026 | 0.0451 | 0.0119 | 0.1952 | 0.2640 | 0.0024 |
| reference_familiar | all | 0.1006 | 0.2987 | 0.0000 | 0.1944 | 0.1045 | 0.0203 | 0.0005 | 1.0000 | 0.3181 | 0.0000 |
| reference_expanded | all | 0.0038 | 0.0133 | 0.9166 | 0.9410 | 0.0037 | 0.0101 | 0.0000 | 1.0000 | 0.0337 | 0.8276 |

## Probability of the exact true mask (conditions pooled)

| generator | family | zero-support rate | mean finite log p (nats) | note |
|---|---|---:|---:|---|
| factorized | familiar | 0.0000 | -29.43 | exact |
| cvae | familiar | 0.0000 | -29.15 | IWAE lower bound, Bernoulli decoder |
| structured | familiar | 0.0000 | -0.48 | exact |
| reference_familiar | familiar | 0.0000 | -0.21 | exact |
| reference_expanded | familiar | 0.0000 | -0.24 | exact |
| factorized | held_out | 0.0000 | -1136.30 | exact |
| cvae | held_out | 0.0000 | -1231.42 | IWAE lower bound, Bernoulli decoder |
| structured | held_out | 1.0000 | n/a | exact |
| reference_familiar | held_out | 1.0000 | n/a | exact |
| reference_expanded | held_out | 0.0000 | -0.66 | exact |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | contrast | clean | low | high | all |
|---|---|---|---|---|---|
| H1_coverage | cvae − factorized (familiar, unseen_coverage_iou90) | +0.0009 [-0.0055, +0.0067] | +0.0026 [-0.0015, +0.0076] | -0.0061 [-0.0099, -0.0026] | -0.0009 [-0.0041, +0.0025] |
| H1_energy | cvae − factorized (familiar, unseen_energy_score) | +0.0116 [+0.0079, +0.0156] | +0.0104 [+0.0069, +0.0143] | +0.0097 [+0.0069, +0.0129] | +0.0106 [+0.0073, +0.0142] |
| H1_valid | cvae − factorized (familiar, valid_rate) | +0.2325 [+0.2191, +0.2463] | +0.2433 [+0.2302, +0.2564] | +0.2376 [+0.2272, +0.2497] | +0.2378 [+0.2271, +0.2491] |
| H1_nearest | cvae − factorized (familiar, unseen_nearest_error) | -0.0024 [-0.0041, -0.0010] | -0.0020 [-0.0033, -0.0009] | -0.0000 [-0.0005, +0.0004] | -0.0015 [-0.0025, -0.0006] |
| H2_marginal_identity | cvae_shuffled − cvae (familiar, unseen_marginal_brier) | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H2_coverage | cvae_shuffled − cvae (familiar, unseen_coverage_iou90) | +0.0002 [-0.0004, +0.0008] | -0.0004 [-0.0007, +0.0000] | -0.0006 [-0.0015, +0.0001] | -0.0003 [-0.0006, +0.0001] |
| H2_energy | cvae_shuffled − cvae (familiar, unseen_energy_score) | -0.0000 [-0.0001, -0.0000] | -0.0000 [-0.0000, -0.0000] | -0.0000 [-0.0001, -0.0000] | -0.0000 [-0.0000, -0.0000] |
| H2_valid | cvae_shuffled − cvae (familiar, valid_rate) | -0.0003 [-0.0006, -0.0001] | -0.0003 [-0.0005, -0.0001] | -0.0004 [-0.0009, -0.0000] | -0.0003 [-0.0005, -0.0002] |
| H2_structured_coverage | structured_shuffled − structured (familiar, unseen_coverage_iou90) | -0.0277 [-0.0392, -0.0176] | -0.0272 [-0.0397, -0.0165] | -0.0266 [-0.0384, -0.0168] | -0.0272 [-0.0380, -0.0173] |
| H3_energy_vs_single | cvae − single_reconstruction (familiar, unseen_energy_score) | -0.0005 [-0.0013, +0.0004] | -0.0005 [-0.0014, +0.0004] | +0.0006 [-0.0002, +0.0014] | -0.0001 [-0.0008, +0.0006] |
| H3_deep_energy_vs_single | cvae − single_reconstruction (familiar, deep_energy_score) | +0.0013 [-0.0004, +0.0031] | +0.0009 [-0.0012, +0.0030] | +0.0025 [+0.0008, +0.0043] | +0.0016 [+0.0001, +0.0031] |
| H3_diversity_where | cvae: unseen_diversity − visible_diversity (familiar) | +0.0001 [+0.0001, +0.0002] | +0.0001 [+0.0001, +0.0001] | +0.0001 [+0.0001, +0.0001] | +0.0001 [+0.0001, +0.0001] |
| H4_structured_vs_cvae_coverage | structured − cvae (familiar, unseen_coverage_iou90) | +0.0515 [+0.0376, +0.0679] | +0.0488 [+0.0340, +0.0656] | +0.0502 [+0.0337, +0.0695] | +0.0502 [+0.0357, +0.0661] |
| H4_structured_vs_cvae_energy | structured − cvae (familiar, unseen_energy_score) | -0.0184 [-0.0226, -0.0146] | -0.0166 [-0.0205, -0.0128] | -0.0171 [-0.0209, -0.0135] | -0.0174 [-0.0212, -0.0136] |
| H4_heldout_structured_vs_cvae | structured − cvae (held_out, unseen_best_iou) | +0.0719 [+0.0643, +0.0800] | +0.0705 [+0.0633, +0.0781] | +0.0453 [+0.0396, +0.0513] | +0.0626 [+0.0560, +0.0694] |
| H4_family_cvae | cvae: held_out − familiar (unseen_best_iou) | -0.7988 [-0.8228, -0.7712] | -0.8076 [-0.8306, -0.7812] | -0.8111 [-0.8291, -0.7912] | -0.8058 [-0.8269, -0.7821] |
| H5_reference_gap_energy | cvae − reference_familiar (familiar, unseen_energy_score) | +0.0264 [+0.0199, +0.0342] | +0.0250 [+0.0187, +0.0321] | +0.0237 [+0.0182, +0.0298] | +0.0250 [+0.0190, +0.0318] |
| H5_reference_gap_coverage | cvae − reference_familiar (familiar, unseen_coverage_iou90) | -0.0733 [-0.1009, -0.0501] | -0.0731 [-0.1000, -0.0491] | -0.0693 [-0.0963, -0.0448] | -0.0719 [-0.0974, -0.0496] |

## Unseen-pixel calibration of sample frequencies (ECE, conditions pooled)

| generator | familiar | held_out |
|---|---:|---:|
| single_reconstruction | 0.0070 | 0.0559 |
| factorized | 0.0023 | 0.0565 |
| cvae | 0.0071 | 0.0539 |
| cvae_shuffled | 0.0071 | 0.0539 |
| structured | 0.0030 | 0.0457 |
| structured_shuffled | 0.0030 | 0.0457 |
| reference_familiar | 0.0008 | 0.0482 |
| reference_expanded | 0.0018 | 0.0020 |

## Training

| model | seed | selected epoch | validation score at selection |
|---|---|---:|---:|
| cvae | 73011 | 12 | 0.003752 |
| cvae | 73012 | 11 | 0.004095 |
| cvae | 73013 | 9 | 0.003899 |
| structured | 73021 | 11 | 0.549028 |
| structured | 73022 | 10 | 0.518461 |
| structured | 73023 | 9 | 0.548719 |

Parameters: {'cvae': 621185, 'structured': 445560}. Device: mps. Protected files verified unchanged: 883.
