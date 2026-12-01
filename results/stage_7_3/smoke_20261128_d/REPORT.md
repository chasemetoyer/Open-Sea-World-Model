# Stage 7.3 executed report — generative underwater imagination

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_3/README.md`. Each generator draws K = 8 masks per frame. Means are over frames with hidden object pixels (deep_*: object pixels in the deep region), then scenes. Reference rows are privileged.

## familiar shapes

| generator | condition | unseen_marginal_brier | unseen_energy_score | unseen_coverage_iou90 | unseen_best_iou | unseen_nearest_error | unseen_diversity | visible_diversity | valid_rate | deep_energy_score | deep_coverage_iou90 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single_reconstruction | clean | 0.0596 | 0.1742 | 0.5000 | 0.4984 | 0.0596 | 0.0000 | 0.0000 | 0.5000 | 0.3625 | 0.0000 |
| factorized | clean | 0.0474 | 0.1037 | 0.4792 | 0.5864 | 0.0824 | 0.0937 | 0.0001 | 0.4141 | 0.2097 | 0.0000 |
| cvae | clean | 0.1307 | 0.3484 | 0.0000 | 0.0974 | 0.1299 | 0.0009 | 0.0002 | 0.2917 | 0.3625 | 0.0000 |
| cvae_shuffled | clean | 0.1307 | 0.3479 | 0.0000 | 0.0916 | 0.1304 | 0.0009 | 0.0002 | 0.2917 | 0.3625 | 0.0000 |
| structured | clean | 0.1276 | 0.2618 | 0.0000 | 0.3265 | 0.1031 | 0.1202 | 0.0831 | 1.0000 | 0.2691 | 0.0000 |
| structured_shuffled | clean | 0.1276 | 0.2498 | 0.0000 | 0.0986 | 0.1670 | 0.1202 | 0.0831 | 0.0000 | 0.2556 | 0.0000 |
| reference_familiar | clean | 0.0501 | 0.1023 | 0.5000 | 0.7747 | 0.0359 | 0.0974 | 0.0000 | 1.0000 | 0.2104 | 0.0417 |
| reference_expanded | clean | 0.0515 | 0.1108 | 0.5000 | 0.6810 | 0.0460 | 0.0577 | 0.0000 | 1.0000 | 0.2247 | 0.0417 |
| single_reconstruction | low | 0.0467 | 0.1509 | 0.5000 | 0.6616 | 0.0467 | 0.0000 | 0.0000 | 0.8958 | 0.3037 | 0.0000 |
| factorized | low | 0.0420 | 0.0960 | 0.5000 | 0.6370 | 0.0694 | 0.0733 | 0.0001 | 0.4141 | 0.1948 | 0.0000 |
| cvae | low | 0.1413 | 0.3634 | 0.0000 | 0.0162 | 0.1396 | 0.0011 | 0.0002 | 0.3073 | 0.3625 | 0.0000 |
| cvae_shuffled | low | 0.1413 | 0.3624 | 0.0000 | 0.0097 | 0.1408 | 0.0011 | 0.0002 | 0.2969 | 0.3625 | 0.0000 |
| structured | low | 0.1225 | 0.2558 | 0.0208 | 0.3725 | 0.1039 | 0.1191 | 0.0797 | 1.0000 | 0.2596 | 0.0000 |
| structured_shuffled | low | 0.1225 | 0.2424 | 0.0000 | 0.1153 | 0.1629 | 0.1191 | 0.0797 | 0.0000 | 0.2457 | 0.0000 |
| reference_familiar | low | 0.0062 | 0.0146 | 0.9375 | 0.9651 | 0.0062 | 0.0161 | 0.0000 | 1.0000 | 0.0306 | 0.8750 |
| reference_expanded | low | 0.0071 | 0.0164 | 0.9583 | 0.9649 | 0.0042 | 0.0104 | 0.0000 | 1.0000 | 0.0339 | 0.9167 |
| single_reconstruction | high | 0.0023 | 0.0293 | 0.9792 | 0.9802 | 0.0023 | 0.0000 | 0.0000 | 0.8125 | 0.0635 | 0.9583 |
| factorized | high | 0.0018 | 0.0187 | 0.9792 | 0.9769 | 0.0026 | 0.0045 | 0.0006 | 0.4349 | 0.0406 | 0.9583 |
| cvae | high | 0.1425 | 0.3694 | 0.0000 | 0.0000 | 0.1425 | 0.0000 | 0.0010 | 0.3698 | 0.3625 | 0.0000 |
| cvae_shuffled | high | 0.1425 | 0.3694 | 0.0000 | 0.0000 | 0.1425 | 0.0000 | 0.0010 | 0.2865 | 0.3625 | 0.0000 |
| structured | high | 0.1294 | 0.2667 | 0.0000 | 0.3006 | 0.1137 | 0.1186 | 0.0806 | 1.0000 | 0.2567 | 0.0000 |
| structured_shuffled | high | 0.1294 | 0.2525 | 0.0000 | 0.0884 | 0.1693 | 0.1186 | 0.0806 | 0.0000 | 0.2446 | 0.0000 |
| reference_familiar | high | 0.0003 | 0.0021 | 1.0000 | 1.0000 | 0.0000 | 0.0002 | 0.0000 | 1.0000 | 0.0044 | 1.0000 |
| reference_expanded | high | 0.0004 | 0.0028 | 0.9792 | 0.9966 | 0.0004 | 0.0000 | 0.0000 | 1.0000 | 0.0058 | 0.9583 |
| single_reconstruction | all | 0.0362 | 0.1182 | 0.6597 | 0.7134 | 0.0362 | 0.0000 | 0.0000 | 0.7361 | 0.2432 | 0.3194 |
| factorized | all | 0.0304 | 0.0728 | 0.6528 | 0.7334 | 0.0515 | 0.0572 | 0.0003 | 0.4210 | 0.1484 | 0.3194 |
| cvae | all | 0.1381 | 0.3604 | 0.0000 | 0.0379 | 0.1373 | 0.0007 | 0.0005 | 0.3229 | 0.3625 | 0.0000 |
| cvae_shuffled | all | 0.1381 | 0.3599 | 0.0000 | 0.0338 | 0.1379 | 0.0007 | 0.0005 | 0.2917 | 0.3625 | 0.0000 |
| structured | all | 0.1265 | 0.2614 | 0.0069 | 0.3332 | 0.1069 | 0.1193 | 0.0812 | 1.0000 | 0.2618 | 0.0000 |
| structured_shuffled | all | 0.1265 | 0.2483 | 0.0000 | 0.1008 | 0.1664 | 0.1193 | 0.0812 | 0.0000 | 0.2486 | 0.0000 |
| reference_familiar | all | 0.0189 | 0.0397 | 0.8125 | 0.9133 | 0.0140 | 0.0379 | 0.0000 | 1.0000 | 0.0818 | 0.6389 |
| reference_expanded | all | 0.0197 | 0.0433 | 0.8125 | 0.8809 | 0.0169 | 0.0227 | 0.0000 | 1.0000 | 0.0881 | 0.6389 |

## held_out shapes

| generator | condition | unseen_marginal_brier | unseen_energy_score | unseen_coverage_iou90 | unseen_best_iou | unseen_nearest_error | unseen_diversity | visible_diversity | valid_rate | deep_energy_score | deep_coverage_iou90 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single_reconstruction | clean | 0.1111 | 0.3086 | 0.0000 | 0.0973 | 0.1111 | 0.0000 | 0.0000 | 0.0312 | 0.1875 | 0.0000 |
| factorized | clean | 0.1195 | 0.2714 | 0.0000 | 0.1431 | 0.1543 | 0.0971 | 0.0014 | 0.0117 | 0.1728 | 0.0000 |
| cvae | clean | 0.0440 | 0.1965 | 0.0000 | 0.0686 | 0.0438 | 0.0003 | 0.0001 | 0.3750 | 0.1875 | 0.0000 |
| cvae_shuffled | clean | 0.0440 | 0.1963 | 0.0000 | 0.0680 | 0.0438 | 0.0003 | 0.0001 | 0.3750 | 0.1875 | 0.0000 |
| structured | clean | 0.0495 | 0.1500 | 0.0000 | 0.1323 | 0.0447 | 0.1199 | 0.0835 | 1.0000 | 0.1403 | 0.0000 |
| structured_shuffled | clean | 0.0495 | 0.1446 | 0.0000 | 0.0607 | 0.0892 | 0.1199 | 0.0835 | 0.0000 | 0.1364 | 0.0000 |
| reference_familiar | clean | 0.1123 | 0.2734 | 0.0000 | 0.1991 | 0.1403 | 0.1000 | 0.0008 | 1.0000 | 0.1787 | 0.0000 |
| reference_expanded | clean | 0.0217 | 0.0667 | 0.5000 | 0.5840 | 0.0277 | 0.0630 | 0.0000 | 1.0000 | 0.1403 | 0.0000 |
| single_reconstruction | low | 0.1123 | 0.3121 | 0.0000 | 0.0986 | 0.1123 | 0.0000 | 0.0000 | 0.2542 | 0.1997 | 0.0000 |
| factorized | low | 0.1231 | 0.2759 | 0.0000 | 0.1289 | 0.1557 | 0.0908 | 0.0013 | 0.0195 | 0.1851 | 0.0000 |
| cvae | low | 0.0455 | 0.1996 | 0.0000 | 0.0126 | 0.0452 | 0.0004 | 0.0001 | 0.3469 | 0.1875 | 0.0000 |
| cvae_shuffled | low | 0.0455 | 0.1993 | 0.0000 | 0.0113 | 0.0452 | 0.0004 | 0.0001 | 0.3469 | 0.1875 | 0.0000 |
| structured | low | 0.0492 | 0.1490 | 0.0000 | 0.1594 | 0.0458 | 0.1197 | 0.0834 | 1.0000 | 0.1373 | 0.0000 |
| structured_shuffled | low | 0.0492 | 0.1439 | 0.0000 | 0.0743 | 0.0897 | 0.1197 | 0.0834 | 0.0000 | 0.1334 | 0.0000 |
| reference_familiar | low | 0.1153 | 0.2864 | 0.0000 | 0.1962 | 0.1406 | 0.0965 | 0.0000 | 1.0000 | 0.1803 | 0.0000 |
| reference_expanded | low | 0.0197 | 0.0635 | 0.5417 | 0.6247 | 0.0231 | 0.0521 | 0.0000 | 1.0000 | 0.1325 | 0.0833 |
| single_reconstruction | high | 0.1306 | 0.3526 | 0.0000 | 0.1735 | 0.1306 | 0.0000 | 0.0000 | 0.3312 | 0.3545 | 0.0000 |
| factorized | high | 0.1259 | 0.2924 | 0.0000 | 0.1840 | 0.1413 | 0.0454 | 0.0011 | 0.1359 | 0.2515 | 0.0000 |
| cvae | high | 0.0460 | 0.2025 | 0.0000 | 0.0000 | 0.0460 | 0.0000 | 0.0000 | 0.0000 | 0.1875 | 0.0000 |
| cvae_shuffled | high | 0.0460 | 0.2025 | 0.0000 | 0.0000 | 0.0460 | 0.0000 | 0.0000 | 0.0000 | 0.1875 | 0.0000 |
| structured | high | 0.0505 | 0.1490 | 0.0000 | 0.1378 | 0.0465 | 0.1250 | 0.0782 | 1.0000 | 0.1376 | 0.0000 |
| structured_shuffled | high | 0.0505 | 0.1463 | 0.0000 | 0.0630 | 0.0911 | 0.1250 | 0.0782 | 0.0000 | 0.1359 | 0.0000 |
| reference_familiar | high | 0.1079 | 0.2971 | 0.0000 | 0.2186 | 0.1149 | 0.0433 | 0.0022 | 1.0000 | 0.2650 | 0.0000 |
| reference_expanded | high | 0.0086 | 0.0314 | 0.7500 | 0.7875 | 0.0120 | 0.0246 | 0.0000 | 1.0000 | 0.0772 | 0.5000 |
| single_reconstruction | all | 0.1180 | 0.3244 | 0.0000 | 0.1231 | 0.1180 | 0.0000 | 0.0000 | 0.2056 | 0.2472 | 0.0000 |
| factorized | all | 0.1228 | 0.2799 | 0.0000 | 0.1520 | 0.1504 | 0.0778 | 0.0013 | 0.0557 | 0.2031 | 0.0000 |
| cvae | all | 0.0452 | 0.1995 | 0.0000 | 0.0271 | 0.0450 | 0.0002 | 0.0001 | 0.2406 | 0.1875 | 0.0000 |
| cvae_shuffled | all | 0.0452 | 0.1994 | 0.0000 | 0.0265 | 0.0450 | 0.0002 | 0.0001 | 0.2406 | 0.1875 | 0.0000 |
| structured | all | 0.0497 | 0.1493 | 0.0000 | 0.1432 | 0.0457 | 0.1215 | 0.0817 | 1.0000 | 0.1384 | 0.0000 |
| structured_shuffled | all | 0.0497 | 0.1449 | 0.0000 | 0.0660 | 0.0900 | 0.1215 | 0.0817 | 0.0000 | 0.1352 | 0.0000 |
| reference_familiar | all | 0.1118 | 0.2856 | 0.0000 | 0.2046 | 0.1319 | 0.0799 | 0.0010 | 1.0000 | 0.2080 | 0.0000 |
| reference_expanded | all | 0.0167 | 0.0539 | 0.5972 | 0.6654 | 0.0210 | 0.0465 | 0.0000 | 1.0000 | 0.1167 | 0.1944 |

## Probability of the exact true mask (conditions pooled)

| generator | family | zero-support rate | mean finite log p (nats) | note |
|---|---|---:|---:|---|
| factorized | familiar | 0.0000 | -150.31 | exact |
| cvae | familiar | 0.0000 | -1304.21 | IWAE lower bound, Bernoulli decoder |
| structured | familiar | 0.0000 | -8.19 | exact |
| reference_familiar | familiar | 0.0000 | -1.24 | exact |
| reference_expanded | familiar | 0.0000 | -1.44 | exact |
| factorized | held_out | 0.0000 | -703.84 | exact |
| cvae | held_out | 0.0000 | -1216.06 | IWAE lower bound, Bernoulli decoder |
| structured | held_out | 1.0000 | n/a | exact |
| reference_familiar | held_out | 1.0000 | n/a | exact |
| reference_expanded | held_out | 0.0000 | -2.89 | exact |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | contrast | clean | low | high | all |
|---|---|---|---|---|---|
| H1_coverage | cvae − factorized (familiar, unseen_coverage_iou90) | -0.4792 [-0.9583, +0.0000] | -0.5000 [-1.0000, +0.0000] | -0.9792 [-1.0000, -0.9583] | -0.6528 [-0.9861, -0.3194] |
| H1_energy | cvae − factorized (familiar, unseen_energy_score) | +0.2448 [+0.1408, +0.3488] | +0.2674 [+0.1523, +0.3825] | +0.3507 [+0.3072, +0.3942] | +0.2876 [+0.2001, +0.3751] |
| H1_valid | cvae − factorized (familiar, valid_rate) | -0.1224 [-0.2448, +0.0000] | -0.1068 [-0.2135, +0.0000] | -0.0651 [-0.0990, -0.0312] | -0.0981 [-0.1858, -0.0104] |
| H1_nearest | cvae − factorized (familiar, unseen_nearest_error) | +0.0475 [-0.0456, +0.1406] | +0.0702 [-0.0199, +0.1603] | +0.1399 [+0.1137, +0.1660] | +0.0858 [+0.0161, +0.1556] |
| H2_marginal_identity | cvae_shuffled − cvae (familiar, unseen_marginal_brier) | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H2_coverage | cvae_shuffled − cvae (familiar, unseen_coverage_iou90) | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H2_energy | cvae_shuffled − cvae (familiar, unseen_energy_score) | -0.0005 [-0.0011, +0.0000] | -0.0010 [-0.0020, +0.0000] | +0.0000 [+0.0000, +0.0000] | -0.0005 [-0.0010, +0.0000] |
| H2_valid | cvae_shuffled − cvae (familiar, valid_rate) | +0.0000 [+0.0000, +0.0000] | -0.0104 [-0.0208, +0.0000] | -0.0833 [-0.1667, +0.0000] | -0.0312 [-0.0625, +0.0000] |
| H2_structured_coverage | structured_shuffled − structured (familiar, unseen_coverage_iou90) | +0.0000 [+0.0000, +0.0000] | -0.0208 [-0.0417, +0.0000] | +0.0000 [+0.0000, +0.0000] | -0.0069 [-0.0139, +0.0000] |
| H3_energy_vs_single | cvae − single_reconstruction (familiar, unseen_energy_score) | +0.1742 [+0.0000, +0.3485] | +0.2125 [+0.0423, +0.3827] | +0.3401 [+0.2855, +0.3946] | +0.2423 [+0.1092, +0.3753] |
| H3_deep_energy_vs_single | cvae − single_reconstruction (familiar, deep_energy_score) | +0.0000 [+0.0000, +0.0000] | +0.0588 [+0.0588, +0.0588] | +0.2991 [+0.2991, +0.2991] | +0.1193 [+0.1193, +0.1193] |
| H3_diversity_where | cvae: unseen_diversity − visible_diversity (familiar) | +0.0008 [+0.0000, +0.0015] | +0.0008 [+0.0000, +0.0017] | -0.0010 [-0.0020, +0.0000] | +0.0002 [+0.0000, +0.0004] |
| H4_structured_vs_cvae_coverage | structured − cvae (familiar, unseen_coverage_iou90) | +0.0000 [+0.0000, +0.0000] | +0.0208 [+0.0000, +0.0417] | +0.0000 [+0.0000, +0.0000] | +0.0069 [+0.0000, +0.0139] |
| H4_structured_vs_cvae_energy | structured − cvae (familiar, unseen_energy_score) | -0.0866 [-0.0999, -0.0733] | -0.1077 [-0.1079, -0.1075] | -0.1027 [-0.1087, -0.0967] | -0.0990 [-0.1054, -0.0926] |
| H4_heldout_structured_vs_cvae | structured − cvae (held_out, unseen_best_iou) | +0.0636 [+0.0277, +0.0996] | +0.1468 [+0.1461, +0.1474] | +0.1378 [+0.1245, +0.1512] | +0.1161 [+0.1083, +0.1238] |
| H4_family_cvae | cvae: held_out − familiar (unseen_best_iou) | -0.0288 [-0.0576, +0.0000] | -0.0036 [-0.0072, +0.0000] | +0.0000 [+0.0000, +0.0000] | -0.0108 [-0.0216, +0.0000] |
| H5_reference_gap_energy | cvae − reference_familiar (familiar, unseen_energy_score) | +0.2461 [+0.1395, +0.3527] | +0.3488 [+0.3149, +0.3827] | +0.3673 [+0.3399, +0.3946] | +0.3208 [+0.2648, +0.3767] |
| H5_reference_gap_coverage | cvae − reference_familiar (familiar, unseen_coverage_iou90) | -0.5000 [-1.0000, +0.0000] | -0.9375 [-1.0000, -0.8750] | -1.0000 [-1.0000, -1.0000] | -0.8125 [-1.0000, -0.6250] |

## Unseen-pixel calibration of sample frequencies (ECE, conditions pooled)

| generator | familiar | held_out |
|---|---:|---:|
| single_reconstruction | 0.0392 | 0.0501 |
| factorized | 0.0168 | 0.0751 |
| cvae | 0.0842 | 0.0242 |
| cvae_shuffled | 0.0842 | 0.0242 |
| structured | 0.0494 | 0.0486 |
| structured_shuffled | 0.0494 | 0.0486 |
| reference_familiar | 0.0083 | 0.0731 |
| reference_expanded | 0.0121 | 0.0263 |

## Training

| model | seed | selected epoch | validation score at selection |
|---|---|---:|---:|
| cvae | 73011 | 1 | 0.326653 |
| structured | 73021 | 1 | 10.695869 |

Parameters: {'cvae': 621185, 'structured': 445560}. Device: mps. Protected files verified unchanged: 0.
