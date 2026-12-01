# Stage 7.4 executed report — predictive underwater imagination

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_4/README.md`. Forecasts use frames 0..t only (prefixes 2, 4, 6, 8; horizons 1-4). Means average horizons and prefixes, then scenes. Reference rows are privileged; structured/reference dynamics are the supplied simulator transition.

## familiar: marginal future occupancy

| predictor | condition | Brier | balanced Brier | IoU | Brier h=1 | Brier h=4 |
|---|---|---:|---:|---:|---:|---:|
| persistence | clean | 0.0182 | 0.1007 | 0.6874 | 0.0073 | 0.0289 |
| frame_only_forecaster | clean | 0.1603 | 0.2185 | 0.3398 | 0.1034 | 0.1249 |
| temporal_forecaster | clean | 0.1180 | 0.3123 | 0.0000 | 0.1123 | 0.1162 |
| trajectory_cvae | clean | 0.1513 | 0.2284 | 0.2118 | 0.1257 | 0.2334 |
| structured_rollout | clean | 0.0393 | 0.3789 | 0.0000 | 0.0380 | 0.0408 |
| reference_familiar | clean | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 |
| reference_expanded | clean | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 |
| persistence | low | 0.0182 | 0.1007 | 0.6874 | 0.0073 | 0.0289 |
| frame_only_forecaster | low | 0.1601 | 0.2297 | 0.2496 | 0.1041 | 0.1254 |
| temporal_forecaster | low | 0.1162 | 0.3021 | 0.0000 | 0.1100 | 0.1144 |
| trajectory_cvae | low | 0.1528 | 0.2404 | 0.1549 | 0.1271 | 0.2337 |
| structured_rollout | low | 0.0405 | 0.3912 | 0.0000 | 0.0395 | 0.0417 |
| reference_familiar | low | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 |
| reference_expanded | low | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 |
| persistence | high | 0.0182 | 0.1005 | 0.6874 | 0.0073 | 0.0289 |
| frame_only_forecaster | high | 0.1615 | 0.2562 | 0.0020 | 0.1087 | 0.1269 |
| temporal_forecaster | high | 0.1146 | 0.2926 | 0.0000 | 0.1080 | 0.1131 |
| trajectory_cvae | high | 0.1556 | 0.2606 | 0.0681 | 0.1296 | 0.2343 |
| structured_rollout | high | 0.0425 | 0.4113 | 0.0000 | 0.0420 | 0.0431 |
| reference_familiar | high | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 |
| reference_expanded | high | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 |
| persistence | all | 0.0182 | 0.1006 | 0.6874 | 0.0073 | 0.0289 |
| frame_only_forecaster | all | 0.1606 | 0.2348 | 0.1972 | 0.1054 | 0.1257 |
| temporal_forecaster | all | 0.1163 | 0.3024 | 0.0000 | 0.1101 | 0.1146 |
| trajectory_cvae | all | 0.1532 | 0.2431 | 0.1449 | 0.1274 | 0.2338 |
| structured_rollout | all | 0.0408 | 0.3938 | 0.0000 | 0.0398 | 0.0418 |
| reference_familiar | all | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 |
| reference_expanded | all | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 |

## familiar: imagined trajectories (K = 8)

| generator | condition | energy | nearest error | best mean IoU | coverage | consistent | valid | zero support | log lik (finite) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| static_imagination | clean | 0.1398 | 0.0210 | 0.6014 | 0.0000 | 1.0000 | 1.0000 | n/a | n/a |
| frame_only_independent | clean | 0.2859 | 0.3843 | 0.0603 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -8289.64 |
| temporal_independent | clean | 0.2491 | 0.3256 | 0.0412 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -6839.06 |
| trajectory_cvae | clean | 0.2087 | 0.0484 | 0.2141 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -7971.20 |
| trajectory_cvae_time_shuffled | clean | 0.2088 | 0.0484 | 0.2143 | 0.0000 | 0.0000 | 0.0000 | n/a | n/a |
| structured_rollout | clean | 0.1396 | 0.0518 | 0.3147 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | -9.50 |
| reference_familiar | clean | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.00 |
| reference_expanded | clean | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.00 |
| static_imagination | low | 0.1478 | 0.0245 | 0.5268 | 0.0000 | 1.0000 | 1.0000 | n/a | n/a |
| frame_only_independent | low | 0.2853 | 0.3837 | 0.0576 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -8282.78 |
| temporal_independent | low | 0.2477 | 0.3239 | 0.0441 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -6765.13 |
| trajectory_cvae | low | 0.2081 | 0.0511 | 0.1607 | 0.0000 | 0.0000 | 0.0293 | 0.0000 | -8023.42 |
| trajectory_cvae_time_shuffled | low | 0.2081 | 0.0511 | 0.1613 | 0.0000 | 0.0000 | 0.0293 | n/a | n/a |
| structured_rollout | low | 0.1417 | 0.0538 | 0.3149 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | -9.71 |
| reference_familiar | low | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.00 |
| reference_expanded | low | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.00 |
| static_imagination | high | 0.2176 | 0.0481 | 0.0058 | 0.0000 | 0.0625 | 0.0625 | n/a | n/a |
| frame_only_independent | high | 0.2863 | 0.3839 | 0.0519 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -8330.59 |
| temporal_independent | high | 0.2459 | 0.3209 | 0.0463 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -6704.27 |
| trajectory_cvae | high | 0.2184 | 0.0555 | 0.0713 | 0.0000 | 0.0000 | 0.0391 | 0.0000 | -8126.05 |
| trajectory_cvae_time_shuffled | high | 0.2184 | 0.0555 | 0.0713 | 0.0000 | 0.0000 | 0.0391 | n/a | n/a |
| structured_rollout | high | 0.1523 | 0.0692 | 0.1846 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | -10.29 |
| reference_familiar | high | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.00 |
| reference_expanded | high | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.00 |
| static_imagination | all | 0.1684 | 0.0312 | 0.3780 | 0.0000 | 0.6875 | 0.6875 | n/a | n/a |
| frame_only_independent | all | 0.2859 | 0.3840 | 0.0566 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -8301.01 |
| temporal_independent | all | 0.2476 | 0.3235 | 0.0439 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -6769.49 |
| trajectory_cvae | all | 0.2117 | 0.0517 | 0.1487 | 0.0000 | 0.0000 | 0.0228 | 0.0000 | -8040.23 |
| trajectory_cvae_time_shuffled | all | 0.2118 | 0.0517 | 0.1490 | 0.0000 | 0.0000 | 0.0228 | n/a | n/a |
| structured_rollout | all | 0.1445 | 0.0582 | 0.2714 | 0.0000 | 1.0000 | 1.0000 | 0.0000 | -9.83 |
| reference_familiar | all | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.00 |
| reference_expanded | all | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.00 |

## familiar: sensory forecasts (RGB MSE)

| predictor | condition | future-valid pixels | object region |
|---|---|---:|---:|
| background_rgb | clean | 0.03265 | 0.50371 |
| persistence_rgb | clean | 0.01216 | 0.18575 |
| frame_only_forecaster | clean | 0.19493 | 0.12793 |
| temporal_forecaster | clean | 0.17739 | 0.14467 |
| background_rgb | low | 0.01754 | 0.26161 |
| persistence_rgb | low | 0.00705 | 0.09096 |
| frame_only_forecaster | low | 0.17378 | 0.06465 |
| temporal_forecaster | low | 0.15551 | 0.06407 |
| background_rgb | high | 0.00468 | 0.06105 |
| persistence_rgb | high | 0.00201 | 0.01312 |
| frame_only_forecaster | high | 0.14973 | 0.07140 |
| temporal_forecaster | high | 0.13186 | 0.06067 |
| background_rgb | all | 0.01829 | 0.27546 |
| persistence_rgb | all | 0.00707 | 0.09661 |
| frame_only_forecaster | all | 0.17281 | 0.08799 |
| temporal_forecaster | all | 0.15492 | 0.08980 |

## held_out: marginal future occupancy

| predictor | condition | Brier | balanced Brier | IoU | Brier h=1 | Brier h=4 |
|---|---|---:|---:|---:|---:|---:|
| persistence | clean | 0.0300 | 0.2577 | 0.2078 | 0.0221 | 0.0371 |
| frame_only_forecaster | clean | 0.1556 | 0.2424 | 0.1311 | 0.0984 | 0.1136 |
| temporal_forecaster | clean | 0.1019 | 0.3061 | 0.0000 | 0.0947 | 0.1002 |
| trajectory_cvae | clean | 0.1472 | 0.2523 | 0.0500 | 0.1192 | 0.2341 |
| structured_rollout | clean | 0.0145 | 0.4019 | 0.0000 | 0.0142 | 0.0149 |
| reference_familiar | clean | 0.0321 | 0.0454 | 0.2799 | 0.0322 | 0.0319 |
| reference_expanded | clean | 0.0004 | 0.0101 | 0.9535 | 0.0002 | 0.0005 |
| persistence | low | 0.0291 | 0.2481 | 0.2178 | 0.0211 | 0.0363 |
| frame_only_forecaster | low | 0.1550 | 0.2505 | 0.0224 | 0.0989 | 0.1137 |
| temporal_forecaster | low | 0.1014 | 0.2991 | 0.0000 | 0.0939 | 0.0997 |
| trajectory_cvae | low | 0.1476 | 0.2588 | 0.0196 | 0.1195 | 0.2343 |
| structured_rollout | low | 0.0148 | 0.4118 | 0.0000 | 0.0146 | 0.0150 |
| reference_familiar | low | 0.0335 | 0.0494 | 0.2847 | 0.0337 | 0.0334 |
| reference_expanded | low | 0.0000 | 0.0009 | 1.0000 | 0.0000 | 0.0000 |
| persistence | high | 0.0263 | 0.1813 | 0.2982 | 0.0198 | 0.0334 |
| frame_only_forecaster | high | 0.1546 | 0.2683 | 0.0002 | 0.1007 | 0.1142 |
| temporal_forecaster | high | 0.1010 | 0.2931 | 0.0000 | 0.0932 | 0.0994 |
| trajectory_cvae | high | 0.1483 | 0.2696 | 0.0135 | 0.1200 | 0.2345 |
| structured_rollout | high | 0.0151 | 0.4219 | 0.0000 | 0.0150 | 0.0152 |
| reference_familiar | high | 0.0332 | 0.0545 | 0.2860 | 0.0332 | 0.0332 |
| reference_expanded | high | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 |
| persistence | all | 0.0284 | 0.2290 | 0.2413 | 0.0210 | 0.0356 |
| frame_only_forecaster | all | 0.1551 | 0.2537 | 0.0512 | 0.0994 | 0.1138 |
| temporal_forecaster | all | 0.1014 | 0.2995 | 0.0000 | 0.0940 | 0.0997 |
| trajectory_cvae | all | 0.1477 | 0.2603 | 0.0277 | 0.1195 | 0.2343 |
| structured_rollout | all | 0.0148 | 0.4119 | 0.0000 | 0.0146 | 0.0150 |
| reference_familiar | all | 0.0329 | 0.0498 | 0.2835 | 0.0331 | 0.0328 |
| reference_expanded | all | 0.0001 | 0.0037 | 0.9845 | 0.0001 | 0.0002 |

## held_out: imagined trajectories (K = 8)

| generator | condition | energy | nearest error | best mean IoU | coverage | consistent | valid | zero support | log lik (finite) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| static_imagination | clean | 0.1146 | 0.0145 | 0.2785 | 0.0000 | 0.8672 | 0.8672 | n/a | n/a |
| frame_only_independent | clean | 0.2813 | 0.3780 | 0.0178 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -8127.05 |
| temporal_independent | clean | 0.2350 | 0.3091 | 0.0144 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -6267.11 |
| trajectory_cvae | clean | 0.1540 | 0.0265 | 0.0527 | 0.0000 | 0.0000 | 0.0176 | 0.0000 | -7834.26 |
| trajectory_cvae_time_shuffled | clean | 0.1540 | 0.0265 | 0.0529 | 0.0000 | 0.0000 | 0.0176 | n/a | n/a |
| structured_rollout | clean | 0.0939 | 0.0470 | 0.1096 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_familiar | clean | 0.1665 | 0.0337 | 0.2861 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_expanded | clean | 0.0022 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | -0.07 |
| static_imagination | low | 0.1109 | 0.0138 | 0.1975 | 0.0000 | 0.4844 | 0.4844 | n/a | n/a |
| frame_only_independent | low | 0.2815 | 0.3785 | 0.0168 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -8104.55 |
| temporal_independent | low | 0.2341 | 0.3083 | 0.0152 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -6246.08 |
| trajectory_cvae | low | 0.1501 | 0.0272 | 0.0211 | 0.0000 | 0.0000 | 0.0273 | 0.0000 | -7852.75 |
| trajectory_cvae_time_shuffled | low | 0.1500 | 0.0272 | 0.0211 | 0.0000 | 0.0000 | 0.0273 | n/a | n/a |
| structured_rollout | low | 0.0970 | 0.0504 | 0.0779 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_familiar | low | 0.1806 | 0.0338 | 0.2847 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_expanded | low | 0.0006 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | -0.01 |
| static_imagination | high | 0.1185 | 0.0142 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | n/a |
| frame_only_independent | high | 0.2807 | 0.3772 | 0.0160 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -8093.93 |
| temporal_independent | high | 0.2339 | 0.3076 | 0.0152 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -6230.18 |
| trajectory_cvae | high | 0.1501 | 0.0274 | 0.0159 | 0.0000 | 0.0000 | 0.0137 | 0.0000 | -7879.12 |
| trajectory_cvae_time_shuffled | high | 0.1501 | 0.0274 | 0.0159 | 0.0000 | 0.0000 | 0.0137 | n/a | n/a |
| structured_rollout | high | 0.0941 | 0.0478 | 0.1024 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_familiar | high | 0.1815 | 0.0332 | 0.2860 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_expanded | high | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | -0.00 |
| static_imagination | all | 0.1147 | 0.0141 | 0.1587 | 0.0000 | 0.4505 | 0.4505 | n/a | n/a |
| frame_only_independent | all | 0.2812 | 0.3779 | 0.0169 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -8108.51 |
| temporal_independent | all | 0.2343 | 0.3083 | 0.0149 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | -6247.79 |
| trajectory_cvae | all | 0.1514 | 0.0270 | 0.0299 | 0.0000 | 0.0000 | 0.0195 | 0.0000 | -7855.38 |
| trajectory_cvae_time_shuffled | all | 0.1514 | 0.0270 | 0.0300 | 0.0000 | 0.0000 | 0.0195 | n/a | n/a |
| structured_rollout | all | 0.0950 | 0.0484 | 0.0966 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_familiar | all | 0.1762 | 0.0336 | 0.2856 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | n/a |
| reference_expanded | all | 0.0009 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | -0.03 |

## held_out: sensory forecasts (RGB MSE)

| predictor | condition | future-valid pixels | object region |
|---|---|---:|---:|
| background_rgb | clean | 0.00986 | 0.38750 |
| persistence_rgb | clean | 0.01032 | 0.38858 |
| frame_only_forecaster | clean | 0.19806 | 0.14419 |
| temporal_forecaster | clean | 0.17822 | 0.14519 |
| background_rgb | low | 0.00539 | 0.18803 |
| persistence_rgb | low | 0.00578 | 0.17258 |
| frame_only_forecaster | low | 0.17872 | 0.08106 |
| temporal_forecaster | low | 0.15932 | 0.07521 |
| background_rgb | high | 0.00135 | 0.02620 |
| persistence_rgb | high | 0.00151 | 0.01139 |
| frame_only_forecaster | high | 0.15373 | 0.08998 |
| temporal_forecaster | high | 0.13538 | 0.07660 |
| background_rgb | all | 0.00554 | 0.20058 |
| persistence_rgb | all | 0.00587 | 0.19085 |
| frame_only_forecaster | all | 0.17684 | 0.10508 |
| temporal_forecaster | all | 0.15764 | 0.09900 |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | clean | low | high | all |
|---|---|---|---|---|
| H1_temporal_vs_frame | -0.0422 [-0.0440, -0.0405] | -0.0439 [-0.0457, -0.0421] | -0.0469 [-0.0488, -0.0450] | -0.0444 [-0.0462, -0.0425] |
| H1_temporal_vs_persistence | +0.0999 [+0.0998, +0.0999] | +0.0980 [+0.0977, +0.0982] | +0.0964 [+0.0960, +0.0969] | +0.0981 [+0.0978, +0.0984] |
| H1_balanced | +0.0938 [+0.0838, +0.1037] | +0.0725 [+0.0635, +0.0814] | +0.0364 [+0.0300, +0.0429] | +0.0676 [+0.0591, +0.0760] |
| H2_joint_vs_independent_coverage | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H2_joint_vs_independent_energy | -0.0404 [-0.0487, -0.0321] | -0.0396 [-0.0433, -0.0358] | -0.0276 [-0.0323, -0.0228] | -0.0358 [-0.0414, -0.0302] |
| H2_joint_vs_independent_consistency | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H2_time_shuffle_consistency | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H2_time_shuffle_coverage | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H2_static_vs_trajectory | -0.0689 [-0.0894, -0.0484] | -0.0603 [-0.0790, -0.0417] | -0.0007 [-0.0038, +0.0023] | -0.0433 [-0.0574, -0.0293] |
| H3_learned_vs_supplied_dynamics_energy | +0.0691 [+0.0506, +0.0877] | +0.0664 [+0.0617, +0.0712] | +0.0660 [+0.0610, +0.0711] | +0.0672 [+0.0577, +0.0766] |
| H3_learned_vs_supplied_dynamics_coverage | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H3_structured_vs_reference | +0.1396 [+0.1297, +0.1494] | +0.1417 [+0.1403, +0.1431] | +0.1523 [+0.1521, +0.1526] | +0.1445 [+0.1407, +0.1484] |
| H4_cvae_turbidity |  |  |  | +0.0097 [+0.0057, +0.0136] |
| H4_forecaster_turbidity |  |  |  | -0.0034 [-0.0039, -0.0029] |
| H5_sensory_object | -0.0411 [-0.0447, -0.0375] | -0.0269 [-0.0308, -0.0230] | +0.0476 [+0.0435, +0.0516] | -0.0068 [-0.0106, -0.0030] |
| H5_sensory_valid | +0.1652 [+0.1637, +0.1667] | +0.1485 [+0.1470, +0.1500] | +0.1298 [+0.1284, +0.1313] | +0.1478 [+0.1464, +0.1493] |
| H5_sensory_vs_background | -0.3590 [-0.3780, -0.3401] | -0.1975 [-0.2157, -0.1794] | -0.0004 [-0.0117, +0.0110] | -0.1857 [-0.2018, -0.1695] |

## Training

| model | seed | selected epoch | validation score |
|---|---|---:|---:|
| frame_only_forecaster | 74011 | 1 | 0.161933 |
| temporal_forecaster | 74021 | 1 | 0.114966 |
| trajectory_cvae | 74031 | 1 | 1.967332 |

Parameters: {'frame_only_forecaster': 445296, 'temporal_forecaster': 445296, 'trajectory_cvae': 622469}. Device: mps. Protected files verified: 0.
