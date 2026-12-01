# Stage 7.4 executed report — predictive underwater imagination

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_4/README.md`. Forecasts use frames 0..t only (prefixes 2, 4, 6, 8; horizons 1-4). Means average horizons and prefixes, then scenes. Reference rows are privileged; structured/reference dynamics are the supplied simulator transition.

## familiar: marginal future occupancy

| predictor | condition | Brier | balanced Brier | IoU | Brier h=1 | Brier h=4 |
|---|---|---:|---:|---:|---:|---:|
| persistence | clean | 0.0352 | 0.1955 | 0.4889 | 0.0162 | 0.0530 |
| frame_only_forecaster | clean | 0.0245 | 0.1710 | 0.4215 | 0.0133 | 0.0337 |
| temporal_forecaster | clean | 0.0054 | 0.0324 | 0.8633 | 0.0037 | 0.0071 |
| trajectory_cvae | clean | 0.0063 | 0.0390 | 0.8444 | 0.0037 | 0.0090 |
| structured_rollout | clean | 0.0017 | 0.0113 | 0.9643 | 0.0015 | 0.0018 |
| reference_familiar | clean | 0.0008 | 0.0066 | 0.9772 | 0.0008 | 0.0009 |
| reference_expanded | clean | 0.0009 | 0.0082 | 0.9772 | 0.0008 | 0.0010 |
| persistence | low | 0.0350 | 0.1939 | 0.4948 | 0.0159 | 0.0530 |
| frame_only_forecaster | low | 0.0242 | 0.1700 | 0.4260 | 0.0128 | 0.0335 |
| temporal_forecaster | low | 0.0049 | 0.0295 | 0.8733 | 0.0032 | 0.0067 |
| trajectory_cvae | low | 0.0060 | 0.0374 | 0.8483 | 0.0035 | 0.0088 |
| structured_rollout | low | 0.0013 | 0.0086 | 0.9726 | 0.0011 | 0.0016 |
| reference_familiar | low | 0.0002 | 0.0012 | 0.9957 | 0.0002 | 0.0002 |
| reference_expanded | low | 0.0002 | 0.0014 | 0.9957 | 0.0002 | 0.0002 |
| persistence | high | 0.0350 | 0.1932 | 0.4981 | 0.0155 | 0.0531 |
| frame_only_forecaster | high | 0.0241 | 0.1675 | 0.4217 | 0.0126 | 0.0335 |
| temporal_forecaster | high | 0.0047 | 0.0280 | 0.8773 | 0.0032 | 0.0064 |
| trajectory_cvae | high | 0.0056 | 0.0340 | 0.8582 | 0.0032 | 0.0083 |
| structured_rollout | high | 0.0007 | 0.0040 | 0.9858 | 0.0005 | 0.0008 |
| reference_familiar | high | 0.0000 | 0.0002 | 0.9993 | 0.0000 | 0.0001 |
| reference_expanded | high | 0.0000 | 0.0002 | 0.9993 | 0.0000 | 0.0001 |
| persistence | all | 0.0351 | 0.1942 | 0.4940 | 0.0158 | 0.0530 |
| frame_only_forecaster | all | 0.0242 | 0.1695 | 0.4231 | 0.0129 | 0.0335 |
| temporal_forecaster | all | 0.0050 | 0.0299 | 0.8713 | 0.0034 | 0.0067 |
| trajectory_cvae | all | 0.0060 | 0.0368 | 0.8503 | 0.0035 | 0.0087 |
| structured_rollout | all | 0.0012 | 0.0080 | 0.9742 | 0.0010 | 0.0014 |
| reference_familiar | all | 0.0004 | 0.0027 | 0.9907 | 0.0003 | 0.0004 |
| reference_expanded | all | 0.0004 | 0.0033 | 0.9907 | 0.0003 | 0.0004 |

## familiar: imagined trajectories (K = 32)

| generator | condition | energy | nearest error | best mean IoU | coverage | consistent | valid | zero support | log lik (finite) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| static_imagination | clean | 0.1842 | 0.0357 | 0.4887 | 0.0000 | 0.9261 | 0.9261 | n/a | n/a |
| frame_only_independent | clean | 0.1097 | 0.0459 | 0.3797 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -1272.11 |
| temporal_independent | clean | 0.0475 | 0.0098 | 0.8282 | 0.1178 | 0.0000 | 0.0029 | 0.0000 | -298.94 |
| trajectory_cvae | clean | 0.0522 | 0.0048 | 0.9063 | 0.5356 | 0.0716 | 0.3753 | 0.0000 | -196.82 |
| trajectory_cvae_time_shuffled | clean | 0.0518 | 0.0061 | 0.8854 | 0.4344 | 0.0561 | 0.3753 | n/a | n/a |
| structured_rollout | clean | 0.0070 | 0.0009 | 0.9860 | 0.9650 | 1.0000 | 1.0000 | 0.0000 | -0.40 |
| reference_familiar | clean | 0.0032 | 0.0003 | 0.9956 | 0.9850 | 1.0000 | 1.0000 | 0.0000 | -0.13 |
| reference_expanded | clean | 0.0034 | 0.0005 | 0.9912 | 0.9850 | 1.0000 | 1.0000 | 0.0000 | -0.15 |
| static_imagination | low | 0.1836 | 0.0355 | 0.4947 | 0.0000 | 0.9341 | 0.9341 | n/a | n/a |
| frame_only_independent | low | 0.1091 | 0.0451 | 0.3840 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -1252.16 |
| temporal_independent | low | 0.0462 | 0.0091 | 0.8366 | 0.1353 | 0.0000 | 0.0037 | 0.0000 | -273.05 |
| trajectory_cvae | low | 0.0512 | 0.0046 | 0.9103 | 0.5511 | 0.0721 | 0.3734 | 0.0000 | -187.11 |
| trajectory_cvae_time_shuffled | low | 0.0508 | 0.0059 | 0.8900 | 0.4536 | 0.0554 | 0.3734 | n/a | n/a |
| structured_rollout | low | 0.0063 | 0.0007 | 0.9886 | 0.9678 | 1.0000 | 1.0000 | 0.0000 | -0.33 |
| reference_familiar | low | 0.0009 | 0.0001 | 0.9991 | 0.9958 | 1.0000 | 1.0000 | 0.0000 | -0.03 |
| reference_expanded | low | 0.0009 | 0.0001 | 0.9988 | 0.9967 | 1.0000 | 1.0000 | 0.0000 | -0.04 |
| static_imagination | high | 0.1832 | 0.0353 | 0.4982 | 0.0000 | 0.9075 | 0.9075 | n/a | n/a |
| frame_only_independent | high | 0.1089 | 0.0449 | 0.3849 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -1240.57 |
| temporal_independent | high | 0.0462 | 0.0087 | 0.8379 | 0.0942 | 0.0000 | 0.0027 | 0.0000 | -262.07 |
| trajectory_cvae | high | 0.0507 | 0.0043 | 0.9142 | 0.5572 | 0.1260 | 0.4241 | 0.0000 | -175.56 |
| trajectory_cvae_time_shuffled | high | 0.0503 | 0.0055 | 0.8947 | 0.4431 | 0.1010 | 0.4241 | n/a | n/a |
| structured_rollout | high | 0.0039 | 0.0003 | 0.9956 | 0.9842 | 1.0000 | 1.0000 | 0.0000 | -0.18 |
| reference_familiar | high | 0.0002 | 0.0000 | 0.9997 | 0.9992 | 1.0000 | 1.0000 | 0.0000 | -0.01 |
| reference_expanded | high | 0.0002 | 0.0000 | 0.9997 | 0.9992 | 1.0000 | 1.0000 | 0.0000 | -0.01 |
| static_imagination | all | 0.1836 | 0.0355 | 0.4939 | 0.0000 | 0.9226 | 0.9226 | n/a | n/a |
| frame_only_independent | all | 0.1092 | 0.0453 | 0.3829 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -1254.95 |
| temporal_independent | all | 0.0466 | 0.0092 | 0.8343 | 0.1157 | 0.0000 | 0.0031 | 0.0000 | -278.02 |
| trajectory_cvae | all | 0.0513 | 0.0046 | 0.9103 | 0.5480 | 0.0899 | 0.3909 | 0.0000 | -186.50 |
| trajectory_cvae_time_shuffled | all | 0.0509 | 0.0058 | 0.8900 | 0.4437 | 0.0708 | 0.3909 | n/a | n/a |
| structured_rollout | all | 0.0057 | 0.0006 | 0.9901 | 0.9723 | 1.0000 | 1.0000 | 0.0000 | -0.30 |
| reference_familiar | all | 0.0014 | 0.0001 | 0.9981 | 0.9933 | 1.0000 | 1.0000 | 0.0000 | -0.06 |
| reference_expanded | all | 0.0015 | 0.0002 | 0.9966 | 0.9936 | 1.0000 | 1.0000 | 0.0000 | -0.07 |

## familiar: sensory forecasts (RGB MSE)

| predictor | condition | future-valid pixels | object region |
|---|---|---:|---:|
| background_rgb | clean | 0.01797 | 0.26850 |
| persistence_rgb | clean | 0.01319 | 0.20038 |
| frame_only_forecaster | clean | 0.00944 | 0.12292 |
| temporal_forecaster | clean | 0.00346 | 0.04456 |
| background_rgb | low | 0.01137 | 0.16161 |
| persistence_rgb | low | 0.00894 | 0.11868 |
| frame_only_forecaster | low | 0.00597 | 0.07264 |
| temporal_forecaster | low | 0.00229 | 0.02439 |
| background_rgb | high | 0.00395 | 0.04797 |
| persistence_rgb | high | 0.00315 | 0.02835 |
| frame_only_forecaster | high | 0.00217 | 0.01832 |
| temporal_forecaster | high | 0.00114 | 0.00594 |
| background_rgb | all | 0.01109 | 0.15936 |
| persistence_rgb | all | 0.00843 | 0.11580 |
| frame_only_forecaster | all | 0.00586 | 0.07129 |
| temporal_forecaster | all | 0.00230 | 0.02496 |

## held_out: marginal future occupancy

| predictor | condition | Brier | balanced Brier | IoU | Brier h=1 | Brier h=4 |
|---|---|---:|---:|---:|---:|---:|
| persistence | clean | 0.0332 | 0.2795 | 0.1510 | 0.0278 | 0.0370 |
| frame_only_forecaster | clean | 0.0179 | 0.2026 | 0.1682 | 0.0174 | 0.0182 |
| temporal_forecaster | clean | 0.0251 | 0.0860 | 0.2758 | 0.0220 | 0.0275 |
| trajectory_cvae | clean | 0.0257 | 0.1055 | 0.2649 | 0.0229 | 0.0269 |
| structured_rollout | clean | 0.0338 | 0.1658 | 0.1838 | 0.0332 | 0.0342 |
| reference_familiar | clean | 0.0311 | 0.0845 | 0.2537 | 0.0308 | 0.0314 |
| reference_expanded | clean | 0.0010 | 0.0320 | 0.9195 | 0.0010 | 0.0010 |
| persistence | low | 0.0328 | 0.2779 | 0.1574 | 0.0271 | 0.0367 |
| frame_only_forecaster | low | 0.0178 | 0.2029 | 0.1711 | 0.0172 | 0.0181 |
| temporal_forecaster | low | 0.0250 | 0.0867 | 0.2776 | 0.0218 | 0.0274 |
| trajectory_cvae | low | 0.0256 | 0.1055 | 0.2653 | 0.0229 | 0.0269 |
| structured_rollout | low | 0.0340 | 0.1645 | 0.1864 | 0.0335 | 0.0344 |
| reference_familiar | low | 0.0330 | 0.0904 | 0.2573 | 0.0325 | 0.0337 |
| reference_expanded | low | 0.0009 | 0.0303 | 0.9257 | 0.0009 | 0.0009 |
| persistence | high | 0.0325 | 0.2492 | 0.1867 | 0.0258 | 0.0375 |
| frame_only_forecaster | high | 0.0191 | 0.1908 | 0.1819 | 0.0188 | 0.0189 |
| temporal_forecaster | high | 0.0255 | 0.0756 | 0.2842 | 0.0230 | 0.0270 |
| trajectory_cvae | high | 0.0265 | 0.0850 | 0.2733 | 0.0246 | 0.0273 |
| structured_rollout | high | 0.0334 | 0.1455 | 0.1995 | 0.0327 | 0.0340 |
| reference_familiar | high | 0.0330 | 0.0905 | 0.2568 | 0.0325 | 0.0335 |
| reference_expanded | high | 0.0008 | 0.0236 | 0.9384 | 0.0007 | 0.0008 |
| persistence | all | 0.0329 | 0.2688 | 0.1650 | 0.0269 | 0.0371 |
| frame_only_forecaster | all | 0.0182 | 0.1988 | 0.1737 | 0.0178 | 0.0184 |
| temporal_forecaster | all | 0.0252 | 0.0828 | 0.2792 | 0.0222 | 0.0273 |
| trajectory_cvae | all | 0.0259 | 0.0987 | 0.2678 | 0.0235 | 0.0270 |
| structured_rollout | all | 0.0337 | 0.1586 | 0.1899 | 0.0331 | 0.0342 |
| reference_familiar | all | 0.0324 | 0.0885 | 0.2559 | 0.0319 | 0.0329 |
| reference_expanded | all | 0.0009 | 0.0286 | 0.9279 | 0.0009 | 0.0009 |

## held_out: imagined trajectories (K = 32)

| generator | condition | energy | nearest error | best mean IoU | coverage | consistent | valid | zero support | log lik (finite) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| static_imagination | clean | 0.1733 | 0.0325 | 0.1529 | 0.0000 | 0.1126 | 0.1126 | n/a | n/a |
| frame_only_independent | clean | 0.0950 | 0.0392 | 0.1584 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -1004.98 |
| temporal_independent | clean | 0.1208 | 0.0326 | 0.2771 | 0.0000 | 0.0000 | 0.0021 | 0.0000 | -2041.39 |
| trajectory_cvae | clean | 0.1339 | 0.0266 | 0.3026 | 0.0000 | 0.0077 | 0.3009 | 0.0000 | -2600.29 |
| trajectory_cvae_time_shuffled | clean | 0.1323 | 0.0282 | 0.2904 | 0.0000 | 0.0044 | 0.3009 | n/a | n/a |
| structured_rollout | clean | 0.1609 | 0.0371 | 0.2351 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_familiar | clean | 0.1648 | 0.0338 | 0.2750 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_expanded | clean | 0.0064 | 0.0012 | 0.9482 | 0.9292 | 1.0000 | 1.0000 | 0.0000 | -0.66 |
| static_imagination | low | 0.1742 | 0.0328 | 0.1563 | 0.0000 | 0.1260 | 0.1260 | n/a | n/a |
| frame_only_independent | low | 0.0946 | 0.0384 | 0.1622 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -994.70 |
| temporal_independent | low | 0.1209 | 0.0321 | 0.2793 | 0.0000 | 0.0000 | 0.0029 | 0.0000 | -2062.11 |
| trajectory_cvae | low | 0.1341 | 0.0266 | 0.3028 | 0.0000 | 0.0097 | 0.3246 | 0.0000 | -2617.39 |
| trajectory_cvae_time_shuffled | low | 0.1325 | 0.0282 | 0.2909 | 0.0000 | 0.0054 | 0.3246 | n/a | n/a |
| structured_rollout | low | 0.1619 | 0.0371 | 0.2360 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_familiar | low | 0.1776 | 0.0341 | 0.2709 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_expanded | low | 0.0058 | 0.0010 | 0.9533 | 0.9367 | 1.0000 | 1.0000 | 0.0000 | -0.58 |
| static_imagination | high | 0.1784 | 0.0341 | 0.1865 | 0.0000 | 0.1759 | 0.1759 | n/a | n/a |
| frame_only_independent | high | 0.0977 | 0.0391 | 0.1672 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -1047.21 |
| temporal_independent | high | 0.1221 | 0.0318 | 0.2833 | 0.0000 | 0.0000 | 0.0028 | 0.0000 | -2129.98 |
| trajectory_cvae | high | 0.1371 | 0.0280 | 0.3059 | 0.0000 | 0.0200 | 0.4130 | 0.0000 | -2823.36 |
| trajectory_cvae_time_shuffled | high | 0.1354 | 0.0293 | 0.2959 | 0.0000 | 0.0113 | 0.4130 | n/a | n/a |
| structured_rollout | high | 0.1613 | 0.0363 | 0.2444 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_familiar | high | 0.1769 | 0.0343 | 0.2693 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_expanded | high | 0.0051 | 0.0007 | 0.9670 | 0.9517 | 1.0000 | 1.0000 | 0.0000 | -0.41 |
| static_imagination | all | 0.1753 | 0.0332 | 0.1653 | 0.0000 | 0.1381 | 0.1381 | n/a | n/a |
| frame_only_independent | all | 0.0957 | 0.0389 | 0.1626 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -1015.63 |
| temporal_independent | all | 0.1212 | 0.0322 | 0.2799 | 0.0000 | 0.0000 | 0.0026 | 0.0000 | -2077.82 |
| trajectory_cvae | all | 0.1350 | 0.0270 | 0.3037 | 0.0000 | 0.0125 | 0.3462 | 0.0000 | -2680.35 |
| trajectory_cvae_time_shuffled | all | 0.1334 | 0.0285 | 0.2924 | 0.0000 | 0.0070 | 0.3462 | n/a | n/a |
| structured_rollout | all | 0.1614 | 0.0368 | 0.2385 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_familiar | all | 0.1731 | 0.0341 | 0.2717 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_expanded | all | 0.0058 | 0.0010 | 0.9562 | 0.9392 | 1.0000 | 1.0000 | 0.0000 | -0.55 |

## held_out: sensory forecasts (RGB MSE)

| predictor | condition | future-valid pixels | object region |
|---|---|---:|---:|
| background_rgb | clean | 0.00531 | 0.21388 |
| persistence_rgb | clean | 0.00742 | 0.28925 |
| frame_only_forecaster | clean | 0.00514 | 0.14607 |
| temporal_forecaster | clean | 0.00527 | 0.08807 |
| background_rgb | low | 0.00358 | 0.11930 |
| persistence_rgb | low | 0.00519 | 0.15584 |
| frame_only_forecaster | low | 0.00329 | 0.07847 |
| temporal_forecaster | low | 0.00356 | 0.04669 |
| background_rgb | high | 0.00120 | 0.02069 |
| persistence_rgb | high | 0.00174 | 0.01909 |
| frame_only_forecaster | high | 0.00127 | 0.01086 |
| temporal_forecaster | high | 0.00147 | 0.00841 |
| background_rgb | all | 0.00336 | 0.11795 |
| persistence_rgb | all | 0.00478 | 0.15473 |
| frame_only_forecaster | all | 0.00324 | 0.07847 |
| temporal_forecaster | all | 0.00344 | 0.04772 |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | clean | low | high | all |
|---|---|---|---|---|
| H1_temporal_vs_frame | -0.0191 [-0.0202, -0.0181] | -0.0193 [-0.0203, -0.0182] | -0.0194 [-0.0203, -0.0184] | -0.0193 [-0.0202, -0.0182] |
| H1_temporal_vs_persistence | -0.0298 [-0.0319, -0.0278] | -0.0301 [-0.0321, -0.0281] | -0.0303 [-0.0322, -0.0283] | -0.0301 [-0.0321, -0.0281] |
| H1_balanced | -0.1387 [-0.1458, -0.1314] | -0.1406 [-0.1474, -0.1338] | -0.1395 [-0.1462, -0.1327] | -0.1396 [-0.1463, -0.1328] |
| H2_joint_vs_independent_coverage | +0.4178 [+0.3869, +0.4495] | +0.4158 [+0.3875, +0.4458] | +0.4631 [+0.4300, +0.4964] | +0.4322 [+0.4021, +0.4631] |
| H2_joint_vs_independent_energy | +0.0046 [+0.0033, +0.0062] | +0.0050 [+0.0038, +0.0064] | +0.0045 [+0.0034, +0.0057] | +0.0047 [+0.0035, +0.0060] |
| H2_joint_vs_independent_consistency | +0.0716 [+0.0607, +0.0831] | +0.0721 [+0.0618, +0.0830] | +0.1260 [+0.1068, +0.1475] | +0.0899 [+0.0774, +0.1039] |
| H2_time_shuffle_consistency | -0.0155 [-0.0182, -0.0129] | -0.0167 [-0.0195, -0.0140] | -0.0250 [-0.0283, -0.0217] | -0.0191 [-0.0216, -0.0165] |
| H2_time_shuffle_coverage | -0.1011 [-0.1150, -0.0878] | -0.0975 [-0.1106, -0.0844] | -0.1142 [-0.1286, -0.1003] | -0.1043 [-0.1162, -0.0923] |
| H2_static_vs_trajectory | +0.1320 [+0.1262, +0.1376] | +0.1324 [+0.1266, +0.1380] | +0.1325 [+0.1268, +0.1378] | +0.1323 [+0.1265, +0.1378] |
| H3_learned_vs_supplied_dynamics_energy | +0.0451 [+0.0427, +0.0476] | +0.0449 [+0.0424, +0.0473] | +0.0468 [+0.0447, +0.0490] | +0.0456 [+0.0432, +0.0479] |
| H3_learned_vs_supplied_dynamics_coverage | -0.4294 [-0.4717, -0.3842] | -0.4167 [-0.4589, -0.3736] | -0.4269 [-0.4717, -0.3819] | -0.4244 [-0.4662, -0.3806] |
| H3_structured_vs_reference | +0.0038 [+0.0020, +0.0062] | +0.0053 [+0.0028, +0.0085] | +0.0037 [+0.0019, +0.0058] | +0.0043 [+0.0023, +0.0067] |
| H4_cvae_turbidity |  |  |  | -0.0015 [-0.0035, +0.0000] |
| H4_forecaster_turbidity |  |  |  | -0.0007 [-0.0012, -0.0002] |
| H5_sensory_object | -0.1559 [-0.1677, -0.1442] | -0.0944 [-0.1023, -0.0868] | -0.0225 [-0.0253, -0.0199] | -0.0909 [-0.0983, -0.0837] |
| H5_sensory_valid | -0.0097 [-0.0108, -0.0087] | -0.0067 [-0.0074, -0.0060] | -0.0020 [-0.0023, -0.0018] | -0.0061 [-0.0068, -0.0055] |
| H5_sensory_vs_background | -0.2241 [-0.2386, -0.2095] | -0.1373 [-0.1468, -0.1277] | -0.0421 [-0.0464, -0.0382] | -0.1345 [-0.1435, -0.1252] |

## Training

| model | seed | selected epoch | validation score |
|---|---|---:|---:|
| frame_only_forecaster | 74011 | 10 | 0.022451 |
| frame_only_forecaster | 74012 | 10 | 0.022426 |
| frame_only_forecaster | 74013 | 10 | 0.022486 |
| temporal_forecaster | 74021 | 10 | 0.006727 |
| temporal_forecaster | 74022 | 10 | 0.006502 |
| temporal_forecaster | 74023 | 10 | 0.006702 |
| trajectory_cvae | 74031 | 10 | 0.046705 |
| trajectory_cvae | 74032 | 9 | 0.050365 |
| trajectory_cvae | 74033 | 10 | 0.040691 |

Parameters: {'frame_only_forecaster': 445296, 'temporal_forecaster': 445296, 'trajectory_cvae': 622469}. Device: mps. Protected files verified: 966.
