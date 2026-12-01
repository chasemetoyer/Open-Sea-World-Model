# Stage 7.7A executed report — object-centric memory for unfamiliar objects

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7a/README.md`. 2 scenes × 7 families × 2 shapes × 3 conditions, v2 renderer, seed 799791. Network and hybrid rows average three seeds; mem_perfect and family_oracle are privileged.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_memory_beats_network_on_seen_parts**: supported
- **R2_alignment_costs_accuracy**: supported
- **R3_how_much_memory_solves**: unresolved

## Ratio estimands (unfamiliar families pooled; ratio of sums; joint scene bootstrap)

| estimand | estimate | 95% interval | denominator interval | meaning |
|---|---:|---|---|---|
| share_memory | 0.613 | [0.542, 0.682] | [29534.2, 30718.3] | share of the network's hidden-region excess squared error over the family oracle that lies in the memory category (2) |
| share_predictive | 0.387 | [0.318, 0.458] | [29534.2, 30718.3] | share in the predictive-imagination category (3) |
| share_never_seen | 0.000 | [0.000, 0.000] | [29534.2, 30718.3] | share in the never-seen category (4) |
| removed_memory_mem_est | 0.789 | [0.608, 0.927] | [16004.4, 20948.6] | fraction of the network's memory-category excess removed by mem_est |
| removed_memory_mem_oracle_motion | 0.971 | [0.961, 0.983] | [16004.4, 20948.6] | same for mem_oracle_motion |
| removed_memory_mem_perfect | 1.005 | [0.995, 1.016] | [16004.4, 20948.6] | same for mem_perfect |
| removed_hidden_hybrid | 0.406 | [0.171, 0.631] | [29534.2, 30718.3] | HEADLINE: fraction of the network's whole hidden-region excess (categories 2-4) over the family oracle removed by the hybrid (memory where it has evidence) |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | metric | condition | result | scenes |
|---|---|---|---|---|---|---|---|---:|
| P1_memory_vs_network | primary (mechanism): negative = memory better | mem_est − v2_temporal | unfamiliar_pooled | memory | balanced_brier | all | -0.1599 [-0.2279, -0.0919] | 2 |
| P2_alignment_cost | primary: positive = estimated motion costs accuracy | mem_est − mem_oracle_motion | unfamiliar_pooled | memory | balanced_brier | all | +0.0486 [+0.0177, +0.0795] | 2 |
| P1_plain | co-reported (proper score) | mem_est − v2_temporal | unfamiliar_pooled | memory | brier | all | -0.2624 [-0.3103, -0.2146] | 2 |
| P2_plain | co-reported (proper score) | mem_est − mem_oracle_motion | unfamiliar_pooled | memory | brier | all | +0.0827 [+0.0115, +0.1538] | 2 |
| P1_familiar | secondary (per family) | mem_est − v2_temporal | familiar | memory | balanced_brier | all | +0.0535 [+0.0147, +0.0922] | 2 |
| P1_polygons | secondary (per family) | mem_est − v2_temporal | polygons | memory | balanced_brier | all | -0.1075 [-0.1974, -0.0176] | 2 |
| P1_scale_10 | secondary (per family) | mem_est − v2_temporal | scale_10 | memory | balanced_brier | all | -0.1690 [-0.2578, -0.0802] | 2 |
| P1_scale_20 | secondary (per family) | mem_est − v2_temporal | scale_20 | memory | balanced_brier | all | -0.2373 [-0.3292, -0.1454] | 2 |
| P1_geometry | secondary (per family) | mem_est − v2_temporal | geometry | memory | balanced_brier | all | -0.2494 [-0.3617, -0.1372] | 2 |
| P1_motion | secondary (per family) | mem_est − v2_temporal | motion | memory | balanced_brier | all | +0.0636 [+0.0134, +0.1138] | 2 |
| P1_combined | secondary (per family) | mem_est − v2_temporal | combined | memory | balanced_brier | all | -0.2599 [-0.4187, -0.1011] | 2 |
| P1_clean | secondary (clean water) | mem_est − v2_temporal | unfamiliar_pooled | memory | balanced_brier | clean | -0.1931 [-0.2601, -0.1261] | 2 |
| P1_high | secondary (high turbidity) | mem_est − v2_temporal | unfamiliar_pooled | memory | balanced_brier | high | -0.0918 [-0.1627, -0.0208] | 2 |
| P2_high | secondary (high turbidity) | mem_est − mem_oracle_motion | unfamiliar_pooled | memory | balanced_brier | high | +0.0056 [-0.0418, +0.0530] | 2 |
| S1_perception_memory_vs_perfect | secondary: cost of perception + alignment | mem_est − mem_perfect | unfamiliar_pooled | memory | balanced_brier | all | +0.1044 [+0.0340, +0.1748] | 2 |
| S2_hybrid_strip | secondary: whole hidden strip (Stage 7.6 region) | hybrid − v2_temporal | unfamiliar_pooled | strip | balanced_brier | all | -0.0348 [-0.0551, -0.0144] | 2 |
| S2_hybrid_strip_plain | co-reported (proper score) | hybrid − v2_temporal | unfamiliar_pooled | strip | brier | all | -0.0368 [-0.0668, -0.0067] | 2 |
| S2_hybrid_strip_familiar | secondary: does memory hurt where the prior is right? | hybrid − v2_temporal | familiar | strip | balanced_brier | all | +0.0182 [+0.0045, +0.0319] | 2 |
| S2_hybrid_strip_polygons | secondary (per family) | hybrid − v2_temporal | polygons | strip | balanced_brier | all | -0.0117 [-0.0212, -0.0021] | 2 |
| S2_hybrid_strip_scale_10 | secondary (per family) | hybrid − v2_temporal | scale_10 | strip | balanced_brier | all | -0.0028 [-0.0062, +0.0007] | 2 |
| S2_hybrid_strip_scale_20 | secondary (per family) | hybrid − v2_temporal | scale_20 | strip | balanced_brier | all | -0.1153 [-0.1218, -0.1088] | 2 |
| S2_hybrid_strip_geometry | secondary (per family) | hybrid − v2_temporal | geometry | strip | balanced_brier | all | -0.0392 [-0.0739, -0.0046] | 2 |
| S2_hybrid_strip_motion | secondary (per family) | hybrid − v2_temporal | motion | strip | balanced_brier | all | +0.0237 [+0.0020, +0.0455] | 2 |
| S2_hybrid_strip_combined | secondary (per family) | hybrid − v2_temporal | combined | strip | balanced_brier | all | -0.0633 [-0.1225, -0.0042] | 2 |
| S3_visible_perception | secondary (mechanism): shape-agnostic intensity perception vs the network on visible pixels | mem_est − v2_temporal | unfamiliar_pooled | perception | balanced_brier | all | -0.0388 [-0.0457, -0.0320] | 2 |

## familiar: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0003 / 1.000 | 0.0024 / 0.997 | 0.0042 / 0.996 | n/a / n/a | 0.0014 / 0.997 |
| v2_frame_only | 0.0001 / 1.000 | 0.0010 / 0.998 | 0.0008 / 1.000 | n/a / n/a | 0.0004 / 0.999 |
| hybrid | 0.0003 / 1.000 | 0.0558 / 0.888 | 0.0071 / 0.989 | n/a / n/a | 0.0196 / 0.958 |
| mem_est | 0.0156 / 0.985 | 0.0558 / 0.888 | — | — | — |
| mem_oracle_motion | 0.0156 / 0.985 | 0.0205 / 0.969 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0030 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0000 / 1.000 | 0.0000 / 1.000 | n/a / n/a | 0.0000 / 1.000 |

## polygons: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0583 / 0.970 | 0.2480 / 0.929 | 0.2951 / 0.834 | n/a / n/a | 0.1094 / 0.842 |
| v2_frame_only | 0.0670 / 0.970 | 0.2842 / 0.756 | 0.2858 / 0.699 | n/a / n/a | 0.1322 / 0.704 |
| hybrid | 0.0583 / 0.970 | 0.1296 / 0.898 | 0.2948 / 0.834 | n/a / n/a | 0.0978 / 0.820 |
| mem_est | 0.0130 / 0.974 | 0.1405 / 0.940 | — | — | — |
| mem_oracle_motion | 0.0130 / 0.974 | 0.0717 / 0.830 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0036 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0122 / 1.000 | 0.0225 / 0.947 | n/a / n/a | 0.0199 / 0.950 |

## scale_10: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0613 / 0.998 | 0.3121 / 0.998 | 0.3163 / 0.996 | n/a / n/a | 0.0343 / 0.996 |
| v2_frame_only | 0.0858 / 0.995 | 0.3318 / 0.800 | 0.3246 / 0.768 | n/a / n/a | 0.0925 / 0.771 |
| hybrid | 0.0613 / 0.998 | 0.1876 / 0.969 | 0.3163 / 0.996 | n/a / n/a | 0.0316 / 0.972 |
| mem_est | 0.0171 / 0.975 | 0.1431 / 0.971 | — | — | — |
| mem_oracle_motion | 0.0171 / 0.975 | 0.0798 / 0.828 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0041 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0273 / 1.000 | 0.0351 / 0.923 | n/a / n/a | 0.0277 / 0.931 |

## scale_20: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0410 / 0.909 | 0.2705 / 0.449 | 0.0991 / 0.793 | n/a / n/a | 0.1787 / 0.634 |
| v2_frame_only | 0.0495 / 0.890 | 0.2833 / 0.427 | 0.1119 / 0.768 | n/a / n/a | 0.1915 / 0.609 |
| hybrid | 0.0410 / 0.909 | 0.0332 / 0.933 | 0.0986 / 0.794 | n/a / n/a | 0.0634 / 0.866 |
| mem_est | 0.0138 / 0.992 | 0.0332 / 0.933 | — | — | — |
| mem_oracle_motion | 0.0138 / 0.992 | 0.0131 / 0.988 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0024 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0000 / 1.000 | 0.0000 / 1.000 | n/a / n/a | 0.0000 / 1.000 |

## geometry: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0939 / 0.957 | 0.3933 / 0.817 | 0.4165 / 0.624 | n/a / n/a | 0.1873 / 0.649 |
| v2_frame_only | 0.1132 / 0.957 | 0.4207 / 0.586 | 0.3995 / 0.531 | n/a / n/a | 0.1973 / 0.562 |
| hybrid | 0.0939 / 0.957 | 0.1662 / 0.829 | 0.4206 / 0.588 | n/a / n/a | 0.1481 / 0.654 |
| mem_est | 0.0269 / 0.940 | 0.1439 / 0.915 | — | — | — |
| mem_oracle_motion | 0.0269 / 0.940 | 0.0923 / 0.792 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0037 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0304 / 0.942 | 0.0697 / 0.827 | n/a / n/a | 0.0681 / 0.827 |

## motion: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0001 / 1.000 | 0.0027 / 0.997 | 0.0060 / 0.996 | n/a / n/a | 0.0015 / 0.996 |
| v2_frame_only | 0.0001 / 1.000 | 0.0006 / 1.000 | 0.0014 / 1.000 | n/a / n/a | 0.0002 / 1.000 |
| hybrid | 0.0001 / 1.000 | 0.0656 / 0.873 | 0.0186 / 0.976 | n/a / n/a | 0.0253 / 0.945 |
| mem_est | 0.0162 / 0.990 | 0.0664 / 0.873 | — | — | — |
| mem_oracle_motion | 0.0162 / 0.990 | 0.0191 / 0.967 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0034 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0000 / 1.000 | 0.0000 / 1.000 | n/a / n/a | 0.0000 / 1.000 |

## combined: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0874 / 0.956 | 0.3801 / 0.886 | 0.3543 / 0.766 | n/a / n/a | 0.1643 / 0.704 |
| v2_frame_only | 0.1043 / 0.955 | 0.4160 / 0.585 | 0.3528 / 0.643 | n/a / n/a | 0.1924 / 0.575 |
| hybrid | 0.0874 / 0.956 | 0.1297 / 0.938 | 0.3543 / 0.766 | n/a / n/a | 0.1010 / 0.764 |
| mem_est | 0.0220 / 0.957 | 0.1202 / 0.969 | — | — | — |
| mem_oracle_motion | 0.0220 / 0.957 | 0.0797 / 0.824 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0035 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0368 / 0.983 | 0.0848 / 0.792 | n/a / n/a | 0.0809 / 0.797 |

## unfamiliar_pooled: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0570 / 0.965 | 0.2678 / 0.846 | 0.2479 / 0.835 | n/a / n/a | 0.1126 / 0.804 |
| v2_frame_only | 0.0700 / 0.961 | 0.2894 / 0.692 | 0.2460 / 0.735 | n/a / n/a | 0.1343 / 0.704 |
| hybrid | 0.0570 / 0.965 | 0.1187 / 0.907 | 0.2505 / 0.825 | n/a / n/a | 0.0779 / 0.837 |
| mem_est | 0.0182 / 0.971 | 0.1079 / 0.934 | — | — | — |
| mem_oracle_motion | 0.0182 / 0.971 | 0.0593 / 0.871 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0035 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0178 / 0.988 | 0.0353 / 0.915 | n/a / n/a | 0.0328 / 0.918 |

## Hidden object pixels by category (share of hidden object pixels)

| family | memory | predictive | never seen |
|---|---:|---:|---:|
| familiar | 0.524 | 0.476 | 0.000 |
| polygons | 0.453 | 0.547 | 0.000 |
| scale_10 | 0.507 | 0.493 | 0.000 |
| scale_20 | 0.532 | 0.468 | 0.000 |
| geometry | 0.402 | 0.598 | 0.000 |
| motion | 0.430 | 0.570 | 0.000 |
| combined | 0.304 | 0.696 | 0.000 |

## Motion estimation (mem_est): exact offset since the anchor / exact frame-to-frame step

| family | clean | low | high |
|---|---:|---:|---:|
| familiar | 1.000 / 1.000 | 1.000 / 1.000 | 0.417 / 0.773 |
| polygons | 0.542 / 0.886 | 0.542 / 0.886 | 0.583 / 0.773 |
| scale_10 | 0.542 / 0.864 | 0.542 / 0.864 | 0.750 / 0.909 |
| scale_20 | 1.000 / 1.000 | 1.000 / 1.000 | 0.521 / 0.864 |
| geometry | 0.771 / 0.932 | 0.771 / 0.932 | 0.667 / 0.727 |
| motion | 1.000 / 1.000 | 1.000 / 1.000 | 0.479 / 0.682 |
| combined | 0.771 / 0.909 | 0.771 / 0.909 | 0.736 / 0.878 |

Calibration: {'intensity_weights': [57.40762020222963, -10.35449198403889], 'alpha': 0.1, 'alpha_grid': [0.01, 0.03, 0.1, 0.3, 1.0], 'validation_brier_on_remembered_pixels': [0.046094505625084055, 0.04580705170189609, 0.04576535956808806, 0.049833786330668074, 0.07243724016582613], 'remembered_pixels': 88203, 'validation_data_sha256': '1585eb8f29be980e9744e5cd508ed3441d9a07fe1e1f22f603b27f37c6e2ff0f'}.
Device: mps. Protected files verified unchanged: 0.
