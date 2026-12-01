# Stage 7.7A executed report — object-centric memory for unfamiliar objects

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7a/README.md`. 2 scenes × 7 families × 2 shapes × 3 conditions, v2 renderer, seed 799791. Network and hybrid rows average three seeds; mem_perfect and family_oracle are privileged.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_memory_beats_network_on_seen_parts**: null
- **R2_alignment_costs_accuracy**: supported
- **R3_how_much_memory_solves**: unresolved

## Ratio estimands (unfamiliar families pooled; ratio of sums; joint scene bootstrap)

| estimand | estimate | 95% interval | denominator interval | meaning |
|---|---:|---|---|---|
| share_memory | 0.613 | [0.542, 0.682] | [29534.2, 30718.3] | share of the network's hidden-region excess squared error over the family oracle that lies in the memory category (2) |
| share_predictive | 0.387 | [0.318, 0.458] | [29534.2, 30718.3] | share in the predictive-imagination category (3) |
| share_never_seen | 0.000 | [0.000, 0.000] | [29534.2, 30718.3] | share in the never-seen category (4) |
| removed_memory_mem_est | 0.805 | [0.685, 0.897] | [16004.4, 20948.6] | fraction of the network's memory-category excess removed by mem_est |
| removed_memory_mem_oracle_motion | 0.928 | [0.917, 0.937] | [16004.4, 20948.6] | same for mem_oracle_motion |
| removed_memory_mem_perfect | 1.005 | [0.995, 1.016] | [16004.4, 20948.6] | same for mem_perfect |
| removed_hidden_hybrid | 0.455 | [0.301, 0.603] | [29534.2, 30718.3] | HEADLINE: fraction of the network's whole hidden-region excess (categories 2-4) over the family oracle removed by the hybrid (memory where it has evidence) |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | metric | condition | result | scenes |
|---|---|---|---|---|---|---|---|---:|
| P1_memory_vs_network | primary (mechanism): negative = memory better | mem_est − v2_temporal | unfamiliar_pooled | memory | balanced_brier | all | -0.0819 [-0.2157, +0.0518] | 2 |
| P2_alignment_cost | primary: positive = estimated motion costs accuracy | mem_est − mem_oracle_motion | unfamiliar_pooled | memory | balanced_brier | all | +0.1317 [+0.0215, +0.2418] | 2 |
| P1_plain | co-reported (proper score) | mem_est − v2_temporal | unfamiliar_pooled | memory | brier | all | -0.2775 [-0.2984, -0.2565] | 2 |
| P2_plain | co-reported (proper score) | mem_est − mem_oracle_motion | unfamiliar_pooled | memory | brier | all | +0.0484 [+0.0133, +0.0835] | 2 |
| P1_familiar | secondary (per family) | mem_est − v2_temporal | familiar | memory | balanced_brier | all | +0.1667 [+0.0183, +0.3150] | 2 |
| P1_polygons | secondary (per family) | mem_est − v2_temporal | polygons | memory | balanced_brier | all | -0.0318 [-0.1941, +0.1304] | 2 |
| P1_scale_10 | secondary (per family) | mem_est − v2_temporal | scale_10 | memory | balanced_brier | all | -0.1017 [-0.2489, +0.0455] | 2 |
| P1_scale_20 | secondary (per family) | mem_est − v2_temporal | scale_20 | memory | balanced_brier | all | -0.2186 [-0.2960, -0.1412] | 2 |
| P1_geometry | secondary (per family) | mem_est − v2_temporal | geometry | memory | balanced_brier | all | -0.1466 [-0.3458, +0.0526] | 2 |
| P1_motion | secondary (per family) | mem_est − v2_temporal | motion | memory | balanced_brier | all | +0.1699 [+0.0362, +0.3035] | 2 |
| P1_combined | secondary (per family) | mem_est − v2_temporal | combined | memory | balanced_brier | all | -0.1628 [-0.4006, +0.0750] | 2 |
| P1_clean | secondary (clean water) | mem_est − v2_temporal | unfamiliar_pooled | memory | balanced_brier | clean | -0.0989 [-0.2601, +0.0622] | 2 |
| P1_high | secondary (high turbidity) | mem_est − v2_temporal | unfamiliar_pooled | memory | balanced_brier | high | -0.0238 [-0.1392, +0.0917] | 2 |
| P2_high | secondary (high turbidity) | mem_est − mem_oracle_motion | unfamiliar_pooled | memory | balanced_brier | high | +0.1101 [+0.0646, +0.1556] | 2 |
| S1_perception_memory_vs_perfect | secondary: cost of perception + alignment | mem_est − mem_perfect | unfamiliar_pooled | memory | balanced_brier | all | +0.1824 [+0.0462, +0.3186] | 2 |
| S2_hybrid_strip | secondary: whole hidden strip (Stage 7.6 region) | hybrid − v2_temporal | unfamiliar_pooled | strip | balanced_brier | all | +0.0051 [-0.0513, +0.0616] | 2 |
| S2_hybrid_strip_plain | co-reported (proper score) | hybrid − v2_temporal | unfamiliar_pooled | strip | brier | all | -0.0391 [-0.0642, -0.0141] | 2 |
| S2_hybrid_strip_familiar | secondary: does memory hurt where the prior is right? | hybrid − v2_temporal | familiar | strip | balanced_brier | all | +0.0565 [+0.0044, +0.1086] | 2 |
| S2_hybrid_strip_polygons | secondary (per family) | hybrid − v2_temporal | polygons | strip | balanced_brier | all | +0.0443 [-0.0195, +0.1082] | 2 |
| S2_hybrid_strip_scale_10 | secondary (per family) | hybrid − v2_temporal | scale_10 | strip | balanced_brier | all | +0.0659 [-0.0031, +0.1350] | 2 |
| S2_hybrid_strip_scale_20 | secondary (per family) | hybrid − v2_temporal | scale_20 | strip | balanced_brier | all | -0.1119 [-0.1154, -0.1085] | 2 |
| S2_hybrid_strip_geometry | secondary (per family) | hybrid − v2_temporal | geometry | strip | balanced_brier | all | -0.0026 [-0.0644, +0.0592] | 2 |
| S2_hybrid_strip_motion | secondary (per family) | hybrid − v2_temporal | motion | strip | balanced_brier | all | +0.0538 [+0.0018, +0.1058] | 2 |
| S2_hybrid_strip_combined | secondary (per family) | hybrid − v2_temporal | combined | strip | balanced_brier | all | -0.0187 [-0.1140, +0.0767] | 2 |
| S3_visible_perception | secondary (mechanism): shape-agnostic intensity perception vs the network on visible pixels | mem_est − v2_temporal | unfamiliar_pooled | perception | balanced_brier | all | -0.0388 [-0.0457, -0.0320] | 2 |

## familiar: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0003 / 1.000 | 0.0024 / 0.997 | 0.0042 / 0.996 | n/a / n/a | 0.0014 / 0.997 |
| v2_frame_only | 0.0001 / 1.000 | 0.0010 / 0.998 | 0.0008 / 1.000 | n/a / n/a | 0.0004 / 0.999 |
| hybrid | 0.0003 / 1.000 | 0.1586 / 0.690 | 0.0358 / 0.957 | n/a / n/a | 0.0578 / 0.876 |
| mem_est | 0.0156 / 0.985 | 0.1690 / 0.690 | — | — | — |
| mem_oracle_motion | 0.0156 / 0.985 | 0.0266 / 0.978 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0030 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0000 / 1.000 | 0.0000 / 1.000 | n/a / n/a | 0.0000 / 1.000 |

## polygons: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0583 / 0.970 | 0.2480 / 0.929 | 0.2951 / 0.834 | n/a / n/a | 0.1094 / 0.842 |
| v2_frame_only | 0.0670 / 0.970 | 0.2842 / 0.756 | 0.2858 / 0.699 | n/a / n/a | 0.1322 / 0.704 |
| hybrid | 0.0583 / 0.970 | 0.2095 / 0.547 | 0.3251 / 0.715 | n/a / n/a | 0.1538 / 0.676 |
| mem_est | 0.0130 / 0.974 | 0.2161 / 0.559 | — | — | — |
| mem_oracle_motion | 0.0130 / 0.974 | 0.0732 / 0.860 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0036 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0122 / 1.000 | 0.0225 / 0.947 | n/a / n/a | 0.0199 / 0.950 |

## scale_10: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0613 / 0.998 | 0.3121 / 0.998 | 0.3163 / 0.996 | n/a / n/a | 0.0343 / 0.996 |
| v2_frame_only | 0.0858 / 0.995 | 0.3318 / 0.800 | 0.3246 / 0.768 | n/a / n/a | 0.0925 / 0.771 |
| hybrid | 0.0613 / 0.998 | 0.2101 / 0.580 | 0.3500 / 0.850 | n/a / n/a | 0.1003 / 0.799 |
| mem_est | 0.0171 / 0.975 | 0.2104 / 0.581 | — | — | — |
| mem_oracle_motion | 0.0171 / 0.975 | 0.0737 / 0.925 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0041 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0273 / 1.000 | 0.0351 / 0.923 | n/a / n/a | 0.0277 / 0.931 |

## scale_20: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0410 / 0.909 | 0.2705 / 0.449 | 0.0991 / 0.793 | n/a / n/a | 0.1787 / 0.634 |
| v2_frame_only | 0.0495 / 0.890 | 0.2833 / 0.427 | 0.1119 / 0.768 | n/a / n/a | 0.1915 / 0.609 |
| hybrid | 0.0410 / 0.909 | 0.0462 / 0.920 | 0.1020 / 0.793 | n/a / n/a | 0.0668 / 0.860 |
| mem_est | 0.0138 / 0.992 | 0.0519 / 0.921 | — | — | — |
| mem_oracle_motion | 0.0138 / 0.992 | 0.0188 / 0.991 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0024 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0000 / 1.000 | 0.0000 / 1.000 | n/a / n/a | 0.0000 / 1.000 |

## geometry: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0939 / 0.957 | 0.3933 / 0.817 | 0.4165 / 0.624 | n/a / n/a | 0.1873 / 0.649 |
| v2_frame_only | 0.1132 / 0.957 | 0.4207 / 0.586 | 0.3995 / 0.531 | n/a / n/a | 0.1973 / 0.562 |
| hybrid | 0.0939 / 0.957 | 0.2447 / 0.482 | 0.4378 / 0.509 | n/a / n/a | 0.1847 / 0.563 |
| mem_est | 0.0269 / 0.940 | 0.2468 / 0.491 | — | — | — |
| mem_oracle_motion | 0.0269 / 0.940 | 0.0651 / 0.923 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0037 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0304 / 0.942 | 0.0697 / 0.827 | n/a / n/a | 0.0681 / 0.827 |

## motion: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0001 / 1.000 | 0.0027 / 0.997 | 0.0060 / 0.996 | n/a / n/a | 0.0015 / 0.996 |
| v2_frame_only | 0.0001 / 1.000 | 0.0006 / 1.000 | 0.0014 / 1.000 | n/a / n/a | 0.0002 / 1.000 |
| hybrid | 0.0001 / 1.000 | 0.1572 / 0.677 | 0.0280 / 0.965 | n/a / n/a | 0.0553 / 0.879 |
| mem_est | 0.0162 / 0.990 | 0.1726 / 0.678 | — | — | — |
| mem_oracle_motion | 0.0162 / 0.990 | 0.0355 / 0.976 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0034 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0000 / 1.000 | 0.0000 / 1.000 | n/a / n/a | 0.0000 / 1.000 |

## combined: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0874 / 0.956 | 0.3801 / 0.886 | 0.3543 / 0.766 | n/a / n/a | 0.1643 / 0.704 |
| v2_frame_only | 0.1043 / 0.955 | 0.4160 / 0.585 | 0.3528 / 0.643 | n/a / n/a | 0.1924 / 0.575 |
| hybrid | 0.0874 / 0.956 | 0.2231 / 0.565 | 0.3811 / 0.668 | n/a / n/a | 0.1456 / 0.655 |
| mem_est | 0.0220 / 0.957 | 0.2173 / 0.565 | — | — | — |
| mem_oracle_motion | 0.0220 / 0.957 | 0.0589 / 0.949 | — | — | — |
| mem_perfect | 0.0000 / 1.000 | 0.0035 / 1.000 | — | — | — |
| family_oracle | 0.0000 / 1.000 | 0.0368 / 0.983 | 0.0848 / 0.792 | n/a / n/a | 0.0809 / 0.797 |

## unfamiliar_pooled: balanced Brier / object recall by category (conditions pooled)

| predictor | perception | memory | predictive | never seen | strip |
|---|---|---|---|---|---|
| v2_temporal | 0.0570 / 0.965 | 0.2678 / 0.846 | 0.2479 / 0.835 | n/a / n/a | 0.1126 / 0.804 |
| v2_frame_only | 0.0700 / 0.961 | 0.2894 / 0.692 | 0.2460 / 0.735 | n/a / n/a | 0.1343 / 0.704 |
| hybrid | 0.0570 / 0.965 | 0.1818 / 0.629 | 0.2707 / 0.750 | n/a / n/a | 0.1177 / 0.739 |
| mem_est | 0.0182 / 0.971 | 0.1858 / 0.633 | — | — | — |
| mem_oracle_motion | 0.0182 / 0.971 | 0.0542 / 0.937 | — | — | — |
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

## Motion estimation (mem_est): fraction of anchored frames with the exact true offset

| family | clean | low | high |
|---|---:|---:|---:|
| familiar | 0.583 | 0.583 | 0.417 |
| polygons | 0.542 | 0.542 | 0.167 |
| scale_10 | 0.542 | 0.542 | 0.292 |
| scale_20 | 1.000 | 1.000 | 0.500 |
| geometry | 0.771 | 0.771 | 0.250 |
| motion | 0.583 | 0.583 | 0.500 |
| combined | 0.771 | 0.771 | 0.500 |

Calibration: {'intensity_weights': [57.40762020222963, -10.35449198403889], 'alpha': 0.1, 'alpha_grid': [0.01, 0.03, 0.1, 0.3, 1.0], 'validation_brier_on_remembered_pixels': [0.07122600641392282, 0.07029030945824274, 0.06842825228404296, 0.06944686761071252, 0.0882339055341261], 'remembered_pixels': 105487, 'validation_data_sha256': '1585eb8f29be980e9744e5cd508ed3441d9a07fe1e1f22f603b27f37c6e2ff0f'}.
Device: mps. Protected files verified unchanged: 0.
