# Stage 7.3 executed report — generative underwater imagination

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_3/README.md`. Each generator draws K = 8 masks per frame. Means are over frames with hidden object pixels (deep_*: object pixels in the deep region), then scenes. Reference rows are privileged.

## familiar shapes

| generator | condition | unseen_marginal_brier | unseen_energy_score | unseen_coverage_iou90 | unseen_best_iou | unseen_nearest_error | unseen_diversity | visible_diversity | valid_rate | deep_energy_score | deep_coverage_iou90 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single_reconstruction | clean | 0.0028 | 0.0268 | 0.9773 | 0.9828 | 0.0028 | 0.0000 | 0.0000 | 0.8409 | 0.0554 | 0.9000 |
| factorized | clean | 0.0021 | 0.0165 | 0.9545 | 0.9847 | 0.0025 | 0.0033 | 0.0002 | 0.5455 | 0.0338 | 1.0000 |
| cvae | clean | 0.1472 | 0.3680 | 0.0000 | 0.0772 | 0.1457 | 0.0022 | 0.0003 | 0.6136 | 0.4241 | 0.0000 |
| cvae_shuffled | clean | 0.1472 | 0.3668 | 0.0000 | 0.0656 | 0.1474 | 0.0022 | 0.0003 | 0.6136 | 0.4241 | 0.0000 |
| structured | clean | 0.1392 | 0.2915 | 0.0000 | 0.3906 | 0.1187 | 0.1121 | 0.0905 | 1.0000 | 0.3218 | 0.0000 |
| structured_shuffled | clean | 0.1392 | 0.2667 | 0.0000 | 0.1030 | 0.1734 | 0.1121 | 0.0905 | 0.0000 | 0.2946 | 0.0000 |
| reference_familiar | clean | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| reference_expanded | clean | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| single_reconstruction | low | 0.0021 | 0.0234 | 0.9545 | 0.9850 | 0.0021 | 0.0000 | 0.0000 | 0.8409 | 0.0491 | 0.9500 |
| factorized | low | 0.0017 | 0.0153 | 0.9773 | 0.9869 | 0.0022 | 0.0038 | 0.0002 | 0.6193 | 0.0298 | 0.9500 |
| cvae | low | 0.1581 | 0.3920 | 0.0000 | 0.0000 | 0.1581 | 0.0000 | 0.0005 | 0.6974 | 0.4241 | 0.0000 |
| cvae_shuffled | low | 0.1581 | 0.3920 | 0.0000 | 0.0000 | 0.1581 | 0.0000 | 0.0005 | 0.6832 | 0.4241 | 0.0000 |
| structured | low | 0.1270 | 0.2752 | 0.0000 | 0.4139 | 0.1058 | 0.1027 | 0.0879 | 1.0000 | 0.3394 | 0.0000 |
| structured_shuffled | low | 0.1270 | 0.2536 | 0.0000 | 0.1483 | 0.1606 | 0.1027 | 0.0879 | 0.0000 | 0.3108 | 0.0000 |
| reference_familiar | low | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| reference_expanded | low | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| single_reconstruction | high | 0.0016 | 0.0213 | 0.9773 | 0.9888 | 0.0016 | 0.0000 | 0.0000 | 0.9091 | 0.0329 | 0.9500 |
| factorized | high | 0.0014 | 0.0149 | 0.9773 | 0.9897 | 0.0016 | 0.0029 | 0.0005 | 0.5852 | 0.0226 | 1.0000 |
| cvae | high | 0.1581 | 0.3920 | 0.0000 | 0.0000 | 0.1581 | 0.0000 | 0.0004 | 0.4062 | 0.4241 | 0.0000 |
| cvae_shuffled | high | 0.1581 | 0.3920 | 0.0000 | 0.0000 | 0.1581 | 0.0000 | 0.0004 | 0.2969 | 0.4241 | 0.0000 |
| structured | high | 0.1441 | 0.2976 | 0.0000 | 0.3236 | 0.1245 | 0.1125 | 0.0902 | 1.0000 | 0.3300 | 0.0000 |
| structured_shuffled | high | 0.1441 | 0.2719 | 0.0000 | 0.0965 | 0.1798 | 0.1125 | 0.0902 | 0.0000 | 0.2995 | 0.0000 |
| reference_familiar | high | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| reference_expanded | high | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| single_reconstruction | all | 0.0022 | 0.0239 | 0.9697 | 0.9856 | 0.0022 | 0.0000 | 0.0000 | 0.8636 | 0.0458 | 0.9333 |
| factorized | all | 0.0017 | 0.0156 | 0.9697 | 0.9871 | 0.0021 | 0.0033 | 0.0003 | 0.5833 | 0.0287 | 0.9833 |
| cvae | all | 0.1545 | 0.3840 | 0.0000 | 0.0257 | 0.1540 | 0.0007 | 0.0004 | 0.5724 | 0.4241 | 0.0000 |
| cvae_shuffled | all | 0.1545 | 0.3836 | 0.0000 | 0.0219 | 0.1545 | 0.0007 | 0.0004 | 0.5312 | 0.4241 | 0.0000 |
| structured | all | 0.1368 | 0.2881 | 0.0000 | 0.3760 | 0.1163 | 0.1091 | 0.0895 | 1.0000 | 0.3304 | 0.0000 |
| structured_shuffled | all | 0.1368 | 0.2641 | 0.0000 | 0.1160 | 0.1713 | 0.1091 | 0.0895 | 0.0000 | 0.3016 | 0.0000 |
| reference_familiar | all | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| reference_expanded | all | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |

## held_out shapes

| generator | condition | unseen_marginal_brier | unseen_energy_score | unseen_coverage_iou90 | unseen_best_iou | unseen_nearest_error | unseen_diversity | visible_diversity | valid_rate | deep_energy_score | deep_coverage_iou90 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single_reconstruction | clean | 0.1721 | 0.4121 | 0.0000 | 0.1735 | 0.1721 | 0.0000 | 0.0000 | 0.1477 | 0.4028 | 0.0000 |
| factorized | clean | 0.1615 | 0.3447 | 0.0000 | 0.1823 | 0.1663 | 0.0212 | 0.0014 | 0.0031 | 0.3179 | 0.0000 |
| cvae | clean | 0.0443 | 0.1932 | 0.0000 | 0.0982 | 0.0448 | 0.0015 | 0.0001 | 0.4509 | 0.2513 | 0.0000 |
| cvae_shuffled | clean | 0.0443 | 0.1919 | 0.0000 | 0.0958 | 0.0439 | 0.0015 | 0.0001 | 0.4540 | 0.2513 | 0.0000 |
| structured | clean | 0.0466 | 0.1471 | 0.0000 | 0.1664 | 0.0449 | 0.1268 | 0.0872 | 1.0000 | 0.1979 | 0.0000 |
| structured_shuffled | clean | 0.0466 | 0.1411 | 0.0000 | 0.0779 | 0.0797 | 0.1268 | 0.0872 | 0.0000 | 0.1781 | 0.0000 |
| reference_familiar | clean | 0.1334 | 0.3560 | 0.0000 | 0.2283 | 0.1328 | 0.0042 | 0.0006 | 1.0000 | 0.3781 | 0.0000 |
| reference_expanded | clean | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| single_reconstruction | low | 0.1720 | 0.4117 | 0.0000 | 0.1715 | 0.1720 | 0.0000 | 0.0000 | 0.1682 | 0.4101 | 0.0000 |
| factorized | low | 0.1621 | 0.3478 | 0.0000 | 0.1813 | 0.1656 | 0.0204 | 0.0013 | 0.0000 | 0.3241 | 0.0000 |
| cvae | low | 0.0452 | 0.2042 | 0.0000 | 0.0000 | 0.0452 | 0.0000 | 0.0001 | 0.4165 | 0.2513 | 0.0000 |
| cvae_shuffled | low | 0.0452 | 0.2042 | 0.0000 | 0.0000 | 0.0452 | 0.0000 | 0.0001 | 0.3852 | 0.2513 | 0.0000 |
| structured | low | 0.0474 | 0.1547 | 0.0000 | 0.1402 | 0.0442 | 0.1090 | 0.0880 | 1.0000 | 0.1903 | 0.0000 |
| structured_shuffled | low | 0.0474 | 0.1410 | 0.0000 | 0.0713 | 0.0779 | 0.1090 | 0.0880 | 0.0000 | 0.1750 | 0.0000 |
| reference_familiar | low | 0.1324 | 0.3573 | 0.0000 | 0.2218 | 0.1309 | 0.0021 | 0.0003 | 1.0000 | 0.3781 | 0.0000 |
| reference_expanded | low | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| single_reconstruction | high | 0.1595 | 0.3969 | 0.0000 | 0.1953 | 0.1595 | 0.0000 | 0.0000 | 0.3409 | 0.4038 | 0.0000 |
| factorized | high | 0.1528 | 0.3343 | 0.0000 | 0.2015 | 0.1563 | 0.0198 | 0.0010 | 0.1349 | 0.3205 | 0.0000 |
| cvae | high | 0.0452 | 0.2042 | 0.0000 | 0.0000 | 0.0452 | 0.0000 | 0.0000 | 0.0000 | 0.2513 | 0.0000 |
| cvae_shuffled | high | 0.0452 | 0.2042 | 0.0000 | 0.0000 | 0.0452 | 0.0000 | 0.0000 | 0.0000 | 0.2513 | 0.0000 |
| structured | high | 0.0526 | 0.1633 | 0.0000 | 0.1334 | 0.0460 | 0.1211 | 0.0844 | 1.0000 | 0.1988 | 0.0000 |
| structured_shuffled | high | 0.0526 | 0.1533 | 0.0000 | 0.0801 | 0.0940 | 0.1211 | 0.0844 | 0.0000 | 0.1767 | 0.0000 |
| reference_familiar | high | 0.1433 | 0.3769 | 0.0000 | 0.2167 | 0.1433 | 0.0000 | 0.0000 | 1.0000 | 0.3797 | 0.0000 |
| reference_expanded | high | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| single_reconstruction | all | 0.1679 | 0.4069 | 0.0000 | 0.1801 | 0.1679 | 0.0000 | 0.0000 | 0.2189 | 0.4056 | 0.0000 |
| factorized | all | 0.1588 | 0.3423 | 0.0000 | 0.1884 | 0.1627 | 0.0205 | 0.0012 | 0.0460 | 0.3208 | 0.0000 |
| cvae | all | 0.0449 | 0.2005 | 0.0000 | 0.0327 | 0.0451 | 0.0005 | 0.0001 | 0.2891 | 0.2513 | 0.0000 |
| cvae_shuffled | all | 0.0449 | 0.2001 | 0.0000 | 0.0319 | 0.0447 | 0.0005 | 0.0001 | 0.2797 | 0.2513 | 0.0000 |
| structured | all | 0.0489 | 0.1550 | 0.0000 | 0.1467 | 0.0450 | 0.1189 | 0.0865 | 1.0000 | 0.1957 | 0.0000 |
| structured_shuffled | all | 0.0489 | 0.1452 | 0.0000 | 0.0764 | 0.0839 | 0.1189 | 0.0865 | 0.0000 | 0.1766 | 0.0000 |
| reference_familiar | all | 0.1364 | 0.3634 | 0.0000 | 0.2223 | 0.1357 | 0.0021 | 0.0003 | 1.0000 | 0.3786 | 0.0000 |
| reference_expanded | all | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |

## Probability of the exact true mask (conditions pooled)

| generator | family | zero-support rate | mean finite log p (nats) | note |
|---|---|---:|---:|---|
| factorized | familiar | 0.0000 | -6.15 | exact |
| cvae | familiar | 0.0000 | -1286.48 | IWAE lower bound, Bernoulli decoder |
| structured | familiar | 0.0000 | -8.13 | exact |
| reference_familiar | familiar | 0.0000 | 0.00 | exact |
| reference_expanded | familiar | 0.0000 | 0.00 | exact |
| factorized | held_out | 0.0000 | -1004.24 | exact |
| cvae | held_out | 0.0000 | -1203.87 | IWAE lower bound, Bernoulli decoder |
| structured | held_out | 1.0000 | n/a | exact |
| reference_familiar | held_out | 1.0000 | n/a | exact |
| reference_expanded | held_out | 0.0000 | 0.00 | exact |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | contrast | clean | low | high | all |
|---|---|---|---|---|---|
| H1_coverage | cvae − factorized (familiar, unseen_coverage_iou90) | -0.9545 [-1.0000, -0.9091] | -0.9773 [-1.0000, -0.9545] | -0.9773 [-1.0000, -0.9545] | -0.9697 [-1.0000, -0.9394] |
| H1_energy | cvae − factorized (familiar, unseen_energy_score) | +0.3515 [+0.3409, +0.3620] | +0.3766 [+0.3434, +0.4099] | +0.3771 [+0.3441, +0.4100] | +0.3684 [+0.3428, +0.3940] |
| H1_valid | cvae − factorized (familiar, valid_rate) | +0.0682 [-0.1875, +0.3239] | +0.0781 [-0.0312, +0.1875] | -0.1790 [-0.3580, +0.0000] | -0.0109 [-0.0729, +0.0511] |
| H1_nearest | cvae − factorized (familiar, unseen_nearest_error) | +0.1432 [+0.1393, +0.1471] | +0.1560 [+0.1400, +0.1719] | +0.1565 [+0.1412, +0.1719] | +0.1519 [+0.1402, +0.1636] |
| H2_marginal_identity | cvae_shuffled − cvae (familiar, unseen_marginal_brier) | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H2_coverage | cvae_shuffled − cvae (familiar, unseen_coverage_iou90) | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H2_energy | cvae_shuffled − cvae (familiar, unseen_energy_score) | -0.0011 [-0.0023, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | -0.0004 [-0.0008, +0.0000] |
| H2_valid | cvae_shuffled − cvae (familiar, valid_rate) | +0.0000 [+0.0000, +0.0000] | -0.0142 [-0.0284, +0.0000] | -0.1094 [-0.2188, +0.0000] | -0.0412 [-0.0729, -0.0095] |
| H2_structured_coverage | structured_shuffled − structured (familiar, unseen_coverage_iou90) | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H3_energy_vs_single | cvae − single_reconstruction (familiar, unseen_energy_score) | +0.3412 [+0.3203, +0.3620] | +0.3686 [+0.3271, +0.4100] | +0.3706 [+0.3313, +0.4100] | +0.3601 [+0.3262, +0.3940] |
| H3_deep_energy_vs_single | cvae − single_reconstruction (familiar, deep_energy_score) | +0.3687 [+0.3687, +0.3687] | +0.3751 [+0.3751, +0.3751] | +0.3912 [+0.3912, +0.3912] | +0.3784 [+0.3784, +0.3784] |
| H3_diversity_where | cvae: unseen_diversity − visible_diversity (familiar) | +0.0018 [-0.0002, +0.0039] | -0.0005 [-0.0007, -0.0003] | -0.0004 [-0.0007, +0.0000] | +0.0003 [-0.0002, +0.0008] |
| H4_structured_vs_cvae_coverage | structured − cvae (familiar, unseen_coverage_iou90) | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H4_structured_vs_cvae_energy | structured − cvae (familiar, unseen_energy_score) | -0.0765 [-0.0998, -0.0532] | -0.1168 [-0.1460, -0.0876] | -0.0944 [-0.1013, -0.0875] | -0.0959 [-0.1002, -0.0916] |
| H4_heldout_structured_vs_cvae | structured − cvae (held_out, unseen_best_iou) | +0.0682 [-0.0124, +0.1488] | +0.1402 [+0.1361, +0.1442] | +0.1334 [+0.1184, +0.1484] | +0.1139 [+0.0834, +0.1445] |
| H4_family_cvae | cvae: held_out − familiar (unseen_best_iou) | +0.0210 [+0.0000, +0.0421] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0070 [+0.0000, +0.0140] |
| H5_reference_gap_energy | cvae − reference_familiar (familiar, unseen_energy_score) | +0.3680 [+0.3620, +0.3740] | +0.3920 [+0.3740, +0.4100] | +0.3920 [+0.3740, +0.4100] | +0.3840 [+0.3740, +0.3940] |
| H5_reference_gap_coverage | cvae − reference_familiar (familiar, unseen_coverage_iou90) | -1.0000 [-1.0000, -1.0000] | -1.0000 [-1.0000, -1.0000] | -1.0000 [-1.0000, -1.0000] | -1.0000 [-1.0000, -1.0000] |

## Unseen-pixel calibration of sample frequencies (ECE, conditions pooled)

| generator | familiar | held_out |
|---|---:|---:|
| single_reconstruction | 0.0013 | 0.0479 |
| factorized | 0.0006 | 0.0456 |
| cvae | 0.0475 | 0.0152 |
| cvae_shuffled | 0.0475 | 0.0152 |
| structured | 0.0464 | 0.0510 |
| structured_shuffled | 0.0464 | 0.0510 |
| reference_familiar | 0.0000 | 0.0426 |
| reference_expanded | 0.0000 | 0.0000 |

## Training

| model | seed | selected epoch | validation score at selection |
|---|---|---:|---:|
| cvae | 73011 | 1 | 0.326653 |
| structured | 73021 | 1 | 10.695869 |

Parameters: {'cvae': 621185, 'structured': 445560}. Device: mps. Protected files verified unchanged: 0.
