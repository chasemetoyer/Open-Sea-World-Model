# Stage 7.7A executed report — object-centric memory for unfamiliar objects

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7a/README.md`. 288 scenes × 7 families × 2 shapes × 3 conditions, v2 renderer, seed 777300. Network and hybrid rows average three seeds; mem_perfect and family_oracle are privileged.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_memory_beats_network_on_seen_parts**: supported
- **R2_alignment_costs_accuracy**: supported
- **R3_how_much_memory_solves**: less_than_half

## Ratio estimands (unfamiliar families pooled; ratio of sums; joint scene bootstrap)

| estimand | estimate | 95% interval | denominator interval | meaning |
|---|---:|---|---|---|
| share_memory | 0.449 | [0.399, 0.504] | [2762226.5, 3422848.4] | share of the network's hidden-region excess squared error over the family oracle that lies in the memory category (2) |
| share_predictive | 0.236 | [0.200, 0.274] | [2762226.5, 3422848.4] | share in the predictive-imagination category (3) |
| share_never_seen | 0.314 | [0.264, 0.364] | [2762226.5, 3422848.4] | share in the never-seen category (4) |
| removed_memory_mem_est | 0.800 | [0.769, 0.829] | [1208053.4, 1579225.8] | fraction of the network's memory-category excess removed by mem_est |
| removed_memory_mem_oracle_motion | 0.929 | [0.914, 0.941] | [1208053.4, 1579225.8] | same for mem_oracle_motion |
| removed_memory_mem_perfect | 1.001 | [1.001, 1.003] | [1208053.4, 1579225.8] | same for mem_perfect |
| removed_hidden_hybrid | 0.362 | [0.315, 0.414] | [2762226.5, 3422848.4] | HEADLINE: fraction of the network's whole hidden-region excess (categories 2-4) over the family oracle removed by the hybrid (memory where it has evidence) |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | metric | condition | result | scenes |
|---|---|---|---|---|---|---|---|---:|
| P1_memory_vs_network | primary (mechanism): negative = memory better | mem_est − v2_temporal | unfamiliar_pooled | memory | balanced_brier | all | -0.2000 [-0.2142, -0.1863] | 209 |
| P2_alignment_cost | primary: positive = estimated motion costs accuracy | mem_est − mem_oracle_motion | unfamiliar_pooled | memory | balanced_brier | all | +0.0313 [+0.0256, +0.0378] | 209 |
| P1_plain | co-reported (proper score) | mem_est − v2_temporal | unfamiliar_pooled | memory | brier | all | -0.2719 [-0.2924, -0.2509] | 220 |
| P2_plain | co-reported (proper score) | mem_est − mem_oracle_motion | unfamiliar_pooled | memory | brier | all | +0.0315 [+0.0252, +0.0386] | 220 |
| P1_familiar | secondary (per family) | mem_est − v2_temporal | familiar | memory | balanced_brier | all | +0.0405 [+0.0324, +0.0498] | 139 |
| P1_polygons | secondary (per family) | mem_est − v2_temporal | polygons | memory | balanced_brier | all | -0.1606 [-0.1771, -0.1430] | 122 |
| P1_scale_10 | secondary (per family) | mem_est − v2_temporal | scale_10 | memory | balanced_brier | all | -0.2242 [-0.2455, -0.2020] | 110 |
| P1_scale_20 | secondary (per family) | mem_est − v2_temporal | scale_20 | memory | balanced_brier | all | -0.2461 [-0.2710, -0.2210] | 162 |
| P1_geometry | secondary (per family) | mem_est − v2_temporal | geometry | memory | balanced_brier | all | -0.2608 [-0.2792, -0.2422] | 133 |
| P1_motion | secondary (per family) | mem_est − v2_temporal | motion | memory | balanced_brier | all | +0.0196 [+0.0096, +0.0298] | 145 |
| P1_combined | secondary (per family) | mem_est − v2_temporal | combined | memory | balanced_brier | all | -0.2833 [-0.2995, -0.2664] | 140 |
| P1_clean | secondary (clean water) | mem_est − v2_temporal | unfamiliar_pooled | memory | balanced_brier | clean | -0.2569 [-0.2704, -0.2433] | 209 |
| P1_high | secondary (high turbidity) | mem_est − v2_temporal | unfamiliar_pooled | memory | balanced_brier | high | -0.0853 [-0.1051, -0.0645] | 209 |
| P2_high | secondary (high turbidity) | mem_est − mem_oracle_motion | unfamiliar_pooled | memory | balanced_brier | high | +0.0516 [+0.0405, +0.0623] | 209 |
| S1_perception_memory_vs_perfect | secondary: cost of perception + alignment | mem_est − mem_perfect | unfamiliar_pooled | memory | balanced_brier | all | +0.0803 [+0.0717, +0.0894] | 209 |
| S2_hybrid_strip | secondary: whole hidden strip (Stage 7.6 region) | hybrid − v2_temporal | unfamiliar_pooled | strip | balanced_brier | all | -0.0380 [-0.0491, -0.0278] | 247 |
| S2_hybrid_strip_plain | co-reported (proper score) | hybrid − v2_temporal | unfamiliar_pooled | strip | brier | all | -0.0152 [-0.0174, -0.0130] | 288 |
| S2_hybrid_strip_familiar | secondary: does memory hurt where the prior is right? | hybrid − v2_temporal | familiar | strip | balanced_brier | all | +0.0193 [+0.0149, +0.0238] | 201 |
| S2_hybrid_strip_polygons | secondary (per family) | hybrid − v2_temporal | polygons | strip | balanced_brier | all | +0.0066 [+0.0001, +0.0130] | 184 |
| S2_hybrid_strip_scale_10 | secondary (per family) | hybrid − v2_temporal | scale_10 | strip | balanced_brier | all | +0.0185 [+0.0125, +0.0247] | 169 |
| S2_hybrid_strip_scale_20 | secondary (per family) | hybrid − v2_temporal | scale_20 | strip | balanced_brier | all | -0.1447 [-0.1675, -0.1227] | 219 |
| S2_hybrid_strip_geometry | secondary (per family) | hybrid − v2_temporal | geometry | strip | balanced_brier | all | -0.0060 [-0.0126, +0.0006] | 193 |
| S2_hybrid_strip_motion | secondary (per family) | hybrid − v2_temporal | motion | strip | balanced_brier | all | +0.0137 [+0.0094, +0.0185] | 213 |
| S2_hybrid_strip_combined | secondary (per family) | hybrid − v2_temporal | combined | strip | balanced_brier | all | -0.0127 [-0.0199, -0.0059] | 205 |
| S3_visible_perception | secondary (mechanism): shape-agnostic intensity perception vs the network on visible pixels | mem_est − v2_temporal | unfamiliar_pooled | perception | balanced_brier | all | -0.0193 [-0.0229, -0.0160] | 288 |

## familiar: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0004 / 0.999 | 0.0198 / 0.967 | 0.0396 / 0.895 | 0.0720 / 0.839 | 0.0227 / 0.937 |
| v2_frame_only | 0.0002 / 1.000 | 0.0560 / 0.844 | 0.0493 / 0.862 | 0.0992 / 0.708 | 0.0472 / 0.858 |
| hybrid | 0.0004 / 0.999 | 0.0587 / 0.882 | 0.0416 / 0.891 | 0.0883 / 0.807 | 0.0420 / 0.893 |
| mem_est | 0.0255 / 0.955 | 0.0603 / 0.883 | — | — | — |
| mem_oracle_motion | 0.0255 / 0.955 | 0.0313 / 0.931 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0000 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0002 / 1.000 | 0.0322 / 0.909 | 0.0402 / 0.881 | 0.0151 / 0.954 |

## polygons: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0552 / 0.955 | 0.2543 / 0.863 | 0.2656 / 0.833 | 0.2946 / 0.649 | 0.0909 / 0.823 |
| v2_frame_only | 0.0650 / 0.956 | 0.2889 / 0.671 | 0.2731 / 0.770 | 0.3000 / 0.463 | 0.1226 / 0.701 |
| hybrid | 0.0552 / 0.955 | 0.0951 / 0.801 | 0.2691 / 0.817 | 0.3067 / 0.601 | 0.0975 / 0.781 |
| mem_est | 0.0306 / 0.930 | 0.0937 / 0.815 | — | — | — |
| mem_oracle_motion | 0.0306 / 0.930 | 0.0527 / 0.872 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0000 / 1.000 | — | — | — |
| family_oracle | 0.0010 / 0.998 | 0.0080 / 0.978 | 0.0418 / 0.899 | 0.0864 / 0.787 | 0.0359 / 0.912 |

## scale_10: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0496 / 0.998 | 0.3055 / 0.943 | 0.3237 / 0.830 | 0.3394 / 0.594 | 0.0692 / 0.852 |
| v2_frame_only | 0.0755 / 0.997 | 0.3504 / 0.721 | 0.3344 / 0.774 | 0.3462 / 0.359 | 0.1157 / 0.705 |
| hybrid | 0.0496 / 0.998 | 0.0826 / 0.838 | 0.3250 / 0.814 | 0.3469 / 0.549 | 0.0877 / 0.792 |
| mem_est | 0.0290 / 0.943 | 0.0813 / 0.846 | — | — | — |
| mem_oracle_motion | 0.0290 / 0.943 | 0.0428 / 0.901 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0000 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0057 / 0.981 | 0.0679 / 0.832 | 0.1583 / 0.610 | 0.0538 / 0.867 |

## scale_20: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0327 / 0.929 | 0.2938 / 0.407 | 0.3396 / 0.310 | 0.3339 / 0.324 | 0.3180 / 0.353 |
| v2_frame_only | 0.0424 / 0.907 | 0.3172 / 0.340 | 0.3407 / 0.300 | 0.3468 / 0.259 | 0.3312 / 0.311 |
| hybrid | 0.0327 / 0.929 | 0.0492 / 0.900 | 0.3394 / 0.310 | 0.3389 / 0.315 | 0.1733 / 0.641 |
| mem_est | 0.0210 / 0.966 | 0.0477 / 0.910 | — | — | — |
| mem_oracle_motion | 0.0210 / 0.966 | 0.0320 / 0.930 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0000 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0008 / 0.998 | 0.0048 / 0.983 | 0.0090 / 0.969 | 0.0031 / 0.988 |

## geometry: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0943 / 0.934 | 0.3664 / 0.806 | 0.3899 / 0.690 | 0.3947 / 0.483 | 0.1369 / 0.745 |
| v2_frame_only | 0.1139 / 0.925 | 0.3817 / 0.625 | 0.3873 / 0.645 | 0.3748 / 0.307 | 0.1664 / 0.626 |
| hybrid | 0.0943 / 0.934 | 0.1115 / 0.767 | 0.3907 / 0.669 | 0.4025 / 0.430 | 0.1309 / 0.707 |
| mem_est | 0.0510 / 0.885 | 0.1056 / 0.796 | — | — | — |
| mem_oracle_motion | 0.0510 / 0.885 | 0.0702 / 0.828 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0000 / 1.000 | — | — | — |
| family_oracle | 0.0034 / 0.992 | 0.0125 / 0.966 | 0.0756 / 0.824 | 0.1335 / 0.682 | 0.0479 / 0.886 |

## motion: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0004 / 0.999 | 0.0338 / 0.954 | 0.0450 / 0.899 | 0.0922 / 0.814 | 0.0287 / 0.929 |
| v2_frame_only | 0.0002 / 1.000 | 0.0392 / 0.890 | 0.0458 / 0.872 | 0.0827 / 0.761 | 0.0364 / 0.891 |
| hybrid | 0.0004 / 0.999 | 0.0524 / 0.902 | 0.0483 / 0.892 | 0.1047 / 0.788 | 0.0425 / 0.897 |
| mem_est | 0.0236 / 0.960 | 0.0534 / 0.905 | — | — | — |
| mem_oracle_motion | 0.0236 / 0.960 | 0.0266 / 0.944 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0000 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0008 / 1.000 | 0.0235 / 0.936 | 0.0410 / 0.888 | 0.0149 / 0.957 |

## combined: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0914 / 0.939 | 0.3976 / 0.782 | 0.3953 / 0.686 | 0.3983 / 0.543 | 0.1491 / 0.728 |
| v2_frame_only | 0.1098 / 0.936 | 0.3914 / 0.654 | 0.3890 / 0.627 | 0.3820 / 0.452 | 0.1620 / 0.645 |
| hybrid | 0.0914 / 0.939 | 0.1216 / 0.766 | 0.3970 / 0.670 | 0.4074 / 0.503 | 0.1363 / 0.709 |
| mem_est | 0.0496 / 0.887 | 0.1143 / 0.792 | — | — | — |
| mem_oracle_motion | 0.0496 / 0.887 | 0.0644 / 0.848 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0000 / 1.000 | — | — | — |
| family_oracle | 0.0013 / 0.997 | 0.0059 / 0.990 | 0.0709 / 0.838 | 0.1092 / 0.751 | 0.0443 / 0.898 |

## unfamiliar_pooled: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0539 / 0.958 | 0.2803 / 0.728 | 0.3143 / 0.597 | 0.3198 / 0.520 | 0.1444 / 0.717 |
| v2_frame_only | 0.0678 / 0.952 | 0.2961 / 0.615 | 0.3149 / 0.559 | 0.3162 / 0.427 | 0.1639 / 0.641 |
| hybrid | 0.0539 / 0.958 | 0.0839 / 0.830 | 0.3154 / 0.587 | 0.3265 / 0.491 | 0.1064 / 0.766 |
| mem_est | 0.0346 / 0.928 | 0.0803 / 0.850 | — | — | — |
| mem_oracle_motion | 0.0346 / 0.928 | 0.0490 / 0.885 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0000 / 1.000 | — | — | — |
| family_oracle | 0.0012 / 0.997 | 0.0062 / 0.985 | 0.0372 / 0.910 | 0.0659 / 0.838 | 0.0256 / 0.937 |

## Hidden object pixels by category (share of hidden object pixels)

| family | memory | predictive | never seen |
|---|---:|---:|---:|
| familiar | 0.415 | 0.229 | 0.356 |
| polygons | 0.419 | 0.216 | 0.364 |
| scale_10 | 0.410 | 0.229 | 0.360 |
| scale_20 | 0.405 | 0.235 | 0.359 |
| geometry | 0.422 | 0.207 | 0.370 |
| motion | 0.431 | 0.202 | 0.368 |
| combined | 0.437 | 0.192 | 0.371 |

## Motion estimation (mem_est): exact offset since the anchor / exact frame-to-frame step

| family | clean | low | high |
|---|---:|---:|---:|
| familiar | 0.985 / 0.991 | 0.985 / 0.991 | 0.767 / 0.829 |
| polygons | 0.977 / 0.981 | 0.977 / 0.981 | 0.756 / 0.802 |
| scale_10 | 0.978 / 0.984 | 0.978 / 0.984 | 0.761 / 0.815 |
| scale_20 | 0.988 / 0.993 | 0.988 / 0.993 | 0.805 / 0.866 |
| geometry | 0.979 / 0.981 | 0.979 / 0.981 | 0.728 / 0.762 |
| motion | 0.977 / 0.985 | 0.977 / 0.985 | 0.796 / 0.841 |
| combined | 0.971 / 0.976 | 0.971 / 0.976 | 0.701 / 0.746 |

Calibration: {'intensity_weights': [56.43413529298248, -10.076346669653644], 'alpha': 0.01, 'alpha_grid': [0.01, 0.03, 0.1, 0.3, 1.0], 'validation_brier_on_remembered_pixels': [0.012832440857745769, 0.012895690850977123, 0.014157015729582471, 0.02189571275260753, 0.0531963644546286], 'remembered_pixels': 1091923, 'validation_data_sha256': 'c0d33c4067d20753176760859174bcbb2d84460eb763981ed83d9add62447f53'}.
Device: mps. Protected files verified unchanged: 1447.
