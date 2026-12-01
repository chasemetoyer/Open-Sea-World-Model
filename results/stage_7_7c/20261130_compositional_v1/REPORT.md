# Stage 7.7C executed report — compositional imagination for unfamiliar objects

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7c/README.md`. 168 scenes × 8 families × 2 shapes × 3 conditions, v2 renderer, seed 779300. Seeded rows average three network seeds; *_perfect and family_oracle are privileged. Primary metric: plain Brier; primary region: the whole hidden strip.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_library_beats_broad_network**: supported
- **R2_library_beats_smoothness**: supported
- **R3a_held_out_compositions_vs_broad_network**: null
- **R3b_held_out_compositions_vs_smoothness**: supported
- **R4_how_much_memory_and_library_solve**: most

## Ratio estimands (ratio of sums; joint scene bootstrap)

| estimand | families | estimate | 95% interval | meaning |
|---|---|---:|---|---|
| removed_strip_hybrid | unfamiliar_pooled | 0.366 | [0.304, 0.433] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid |
| removed_strip_hybrid_broad | unfamiliar_pooled | 0.673 | [0.630, 0.718] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid_broad |
| removed_strip_smooth | unfamiliar_pooled | 0.663 | [0.622, 0.707] | fraction of the familiar network's whole-strip excess over the oracle removed by smooth |
| removed_strip_library | unfamiliar_pooled | 0.703 | [0.664, 0.742] | CO-HEADLINE: fraction of the familiar network's whole-strip excess over the oracle removed by library |
| removed_strip_library_familiar | unfamiliar_pooled | 0.616 | [0.570, 0.664] | fraction of the familiar network's whole-strip excess over the oracle removed by library_familiar |
| removed_strip_library_perfect | unfamiliar_pooled | 0.809 | [0.776, 0.842] | fraction of the familiar network's whole-strip excess over the oracle removed by library_perfect |
| removed_strip_hybrid_compositions | held_out_compositions | 0.355 | [0.288, 0.429] | same, held-out compositions family |
| removed_strip_hybrid_broad_compositions | held_out_compositions | 0.639 | [0.584, 0.697] | same, held-out compositions family |
| removed_strip_smooth_compositions | held_out_compositions | 0.592 | [0.530, 0.653] | same, held-out compositions family |
| removed_strip_library_compositions | held_out_compositions | 0.654 | [0.609, 0.702] | same, held-out compositions family |
| removed_strip_library_perfect_compositions | held_out_compositions | 0.779 | [0.739, 0.820] | same, held-out compositions family |
| added_strip_library | unfamiliar_pooled | 0.030 | [0.020, 0.040] | what the library adds beyond memory + the broad network (equals removed_strip_library - removed_strip_hybrid_broad) |
| added_strip_library_compositions | held_out_compositions | 0.015 | [-0.004, 0.035] | same, held-out compositions |
| removed_completion_hybrid_broad | unfamiliar_pooled | 0.361 | [0.282, 0.433] | mechanism: category 3+4 excess removed by hybrid_broad (box region) |
| removed_completion_smooth | unfamiliar_pooled | 0.392 | [0.317, 0.457] | mechanism: category 3+4 excess removed by smooth (box region) |
| removed_completion_library | unfamiliar_pooled | 0.436 | [0.373, 0.493] | mechanism: category 3+4 excess removed by library (box region) |
| removed_completion_library_perfect | unfamiliar_pooled | 0.517 | [0.472, 0.562] | mechanism: category 3+4 excess removed by library_perfect (box region) |
| removed_completion_hybrid_broad_compositions | held_out_compositions | 0.457 | [0.374, 0.536] | mechanism, held-out compositions |
| removed_completion_smooth_compositions | held_out_compositions | 0.378 | [0.285, 0.464] | mechanism, held-out compositions |
| removed_completion_library_compositions | held_out_compositions | 0.485 | [0.421, 0.547] | mechanism, held-out compositions |
| removed_completion_library_perfect_compositions | held_out_compositions | 0.569 | [0.514, 0.621] | mechanism, held-out compositions |
| removed_strip_library_shape_unfamiliar | shape_unfamiliar | 0.835 | [0.815, 0.855] | library, shape_unfamiliar families |
| removed_strip_library_size_or_motion | size_or_motion | 0.449 | [0.373, 0.529] | library, size_or_motion families |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | metric | condition | result | scenes |
|---|---|---|---|---|---|---|---|---:|
| P1_library_vs_broad_network | primary: negative = explicit compositional inference beats a network trained on the same shapes, where memory is silent | library − hybrid_broad | unfamiliar_pooled | strip | brier | all | -0.00060 [-0.00086, -0.00033] | 168 |
| P2_library_vs_smoothness | primary: negative = the compositional prior beats generic smoothness (the Stage 7.7B harmonic field, answering on this study's answer mask and calibrated on grammar validation) | library − smooth | unfamiliar_pooled | strip | brier | all | -0.00100 [-0.00134, -0.00070] | 168 |
| P1c_held_out_compositions | primary (held-out combinations of the parts) | library − hybrid_broad | held_out_compositions | strip | brier | all | -0.00005 [-0.00049, +0.00037] | 168 |
| P2c_held_out_compositions | primary (held-out combinations of the parts) | library − smooth | held_out_compositions | strip | brier | all | -0.00137 [-0.00193, -0.00089] | 168 |
| P1_completion | mechanism | library − hybrid_broad | unfamiliar_pooled | completion | brier | all | -0.02139 [-0.03186, -0.01288] | 92 |
| P1_predictive | mechanism | library − hybrid_broad | unfamiliar_pooled | predictive | brier | all | -0.01080 [-0.01770, -0.00486] | 81 |
| P1_never_seen | mechanism | library − hybrid_broad | unfamiliar_pooled | never_seen | brier | all | -0.02559 [-0.03895, -0.01376] | 59 |
| P1_far | mechanism | library − hybrid_broad | unfamiliar_pooled | far | brier | all | -0.00005 [-0.00012, +0.00002] | 168 |
| P2_completion | mechanism | library − smooth | unfamiliar_pooled | completion | brier | all | -0.02853 [-0.04232, -0.01723] | 92 |
| P2_predictive | mechanism | library − smooth | unfamiliar_pooled | predictive | brier | all | -0.01983 [-0.02930, -0.01126] | 81 |
| P2_never_seen | mechanism | library − smooth | unfamiliar_pooled | never_seen | brier | all | -0.02689 [-0.04441, -0.01216] | 59 |
| P2_far | mechanism | library − smooth | unfamiliar_pooled | far | brier | all | -0.00049 [-0.00071, -0.00029] | 168 |
| P1c_completion | mechanism (held-out compositions) | library − hybrid_broad | held_out_compositions | completion | brier | all | +0.00240 [-0.00251, +0.00748] | 92 |
| P2c_completion | mechanism (held-out compositions) | library − smooth | held_out_compositions | completion | brier | all | -0.01158 [-0.01692, -0.00639] | 92 |
| S1_broad_vs_familiar_network | secondary: does broad experience help the network? | hybrid_broad − hybrid | unfamiliar_pooled | strip | brier | all | -0.00917 [-0.01098, -0.00743] | 168 |
| S1c_broad_vs_familiar_network | secondary | hybrid_broad − hybrid | held_out_compositions | strip | brier | all | -0.00703 [-0.00878, -0.00543] | 168 |
| S1_familiar | secondary: cost of breadth on familiar shapes | hybrid_broad − hybrid | familiar | strip | brier | all | +0.00487 [+0.00365, +0.00617] | 168 |
| S2_library_breadth | secondary: breadth within the same inference | library − library_familiar | unfamiliar_pooled | strip | brier | all | -0.00238 [-0.00290, -0.00191] | 168 |
| S2c_library_breadth | secondary | library − library_familiar | held_out_compositions | strip | brier | all | -0.00067 [-0.00100, -0.00039] | 168 |
| P1_shape_unfamiliar | secondary (family group) | library − hybrid_broad | shape_unfamiliar | strip | brier | all | +0.00046 [+0.00021, +0.00074] | 168 |
| P2_shape_unfamiliar | secondary (family group) | library − smooth | shape_unfamiliar | strip | brier | all | +0.00090 [+0.00063, +0.00119] | 168 |
| P1_size_or_motion | secondary (family group) | library − hybrid_broad | size_or_motion | strip | brier | all | -0.00165 [-0.00221, -0.00114] | 168 |
| P2_size_or_motion | secondary (family group) | library − smooth | size_or_motion | strip | brier | all | -0.00290 [-0.00358, -0.00224] | 168 |
| P1_familiar | secondary (per family) | library − hybrid_broad | familiar | strip | brier | all | -0.00038 [-0.00106, +0.00027] | 168 |
| P1_polygons | secondary (per family) | library − hybrid_broad | polygons | strip | brier | all | +0.00003 [-0.00020, +0.00026] | 168 |
| P1_scale_10 | secondary (per family) | library − hybrid_broad | scale_10 | strip | brier | all | -0.00032 [-0.00066, -0.00003] | 168 |
| P1_scale_20 | secondary (per family) | library − hybrid_broad | scale_20 | strip | brier | all | -0.00369 [-0.00498, -0.00251] | 168 |
| P1_geometry | secondary (per family) | library − hybrid_broad | geometry | strip | brier | all | +0.00071 [+0.00040, +0.00104] | 168 |
| P1_motion | secondary (per family) | library − hybrid_broad | motion | strip | brier | all | -0.00096 [-0.00169, -0.00029] | 168 |
| P1_combined | secondary (per family) | library − hybrid_broad | combined | strip | brier | all | +0.00065 [+0.00028, +0.00106] | 168 |
| P2_familiar | secondary (per family) | library − smooth | familiar | strip | brier | all | -0.00295 [-0.00379, -0.00215] | 168 |
| P2_polygons | secondary (per family) | library − smooth | polygons | strip | brier | all | -0.00019 [-0.00047, +0.00005] | 168 |
| P2_scale_10 | secondary (per family) | library − smooth | scale_10 | strip | brier | all | -0.00062 [-0.00105, -0.00031] | 168 |
| P2_scale_20 | secondary (per family) | library − smooth | scale_20 | strip | brier | all | -0.00502 [-0.00645, -0.00373] | 168 |
| P2_geometry | secondary (per family) | library − smooth | geometry | strip | brier | all | +0.00146 [+0.00106, +0.00187] | 168 |
| P2_motion | secondary (per family) | library − smooth | motion | strip | brier | all | -0.00304 [-0.00411, -0.00212] | 168 |
| P2_combined | secondary (per family) | library − smooth | combined | strip | brier | all | +0.00142 [+0.00095, +0.00191] | 168 |
| P1_clean | secondary (clean water) | library − hybrid_broad | unfamiliar_pooled | strip | brier | clean | -0.00097 [-0.00129, -0.00067] | 168 |
| P2_clean | secondary (clean water) | library − smooth | unfamiliar_pooled | strip | brier | clean | -0.00078 [-0.00115, -0.00045] | 168 |
| P1_high | secondary (high water) | library − hybrid_broad | unfamiliar_pooled | strip | brier | high | +0.00013 [-0.00025, +0.00053] | 168 |
| P2_high | secondary (high water) | library − smooth | unfamiliar_pooled | strip | brier | high | -0.00143 [-0.00210, -0.00089] | 168 |
| C1_library_perfect_vs_broad_network | ceiling (privileged evidence) | library_perfect − hybrid_broad_perfect | unfamiliar_pooled | strip | brier | all | -0.00132 [-0.00171, -0.00096] | 168 |
| C2_library_perfect_vs_smoothness | ceiling (privileged evidence) | library_perfect − smooth_perfect | unfamiliar_pooled | strip | brier | all | -0.00093 [-0.00127, -0.00061] | 168 |
| C1_completion | ceiling, mechanism | library_perfect − hybrid_broad_perfect | unfamiliar_pooled | completion | brier | all | -0.03366 [-0.04477, -0.02466] | 92 |
| C1c_completion | ceiling, mechanism | library_perfect − hybrid_broad_perfect | held_out_compositions | completion | brier | all | -0.00406 [-0.00988, +0.00184] | 92 |
| E1_library_evidence_cost | cost of estimated evidence (perception + alignment); positive = estimated evidence costs accuracy | library − library_perfect | unfamiliar_pooled | completion | brier | all | +0.01466 [+0.01138, +0.01827] | 92 |

## familiar: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.0152 / 0.974 / 0.020 | 0.0448 / 0.876 / 0.007 | 0.0712 / 0.810 / 0.029 | 0.0492 / 0.871 / 0.013 | 0.0343 / 0.916 / 0.013 | 0.0008 / n/a / 0.000 | 0.0045 / 0.916 / 0.001 |
| hybrid | 0.0468 / 0.893 / 0.014 | 0.0488 / 0.871 / 0.009 | 0.0984 / 0.749 / 0.028 | 0.0603 / 0.849 / 0.015 | 0.0541 / 0.870 / 0.014 | 0.0009 / n/a / 0.000 | 0.0068 / 0.870 / 0.001 |
| v2_broad | 0.1126 / 0.767 / 0.126 | 0.1599 / 0.585 / 0.070 | 0.1959 / 0.477 / 0.081 | 0.1713 / 0.584 / 0.077 | 0.1492 / 0.678 / 0.104 | 0.0007 / n/a / 0.001 | 0.0136 / 0.678 / 0.004 |
| hybrid_broad | 0.0484 / 0.887 / 0.017 | 0.1623 / 0.585 / 0.072 | 0.2116 / 0.456 / 0.079 | 0.1776 / 0.578 / 0.078 | 0.1131 / 0.734 / 0.043 | 0.0006 / n/a / 0.000 | 0.0116 / 0.734 / 0.002 |
| smooth | 0.0494 / 0.887 / 0.017 | 0.2172 / 0.402 / 0.049 | 0.2294 / 0.355 / 0.048 | 0.2203 / 0.426 / 0.057 | 0.1348 / 0.659 / 0.039 | 0.0011 / n/a / 0.000 | 0.0142 / 0.659 / 0.001 |
| library | 0.0493 / 0.888 / 0.017 | 0.1666 / 0.572 / 0.071 | 0.1879 / 0.504 / 0.056 | 0.1728 / 0.586 / 0.073 | 0.1104 / 0.738 / 0.044 | 0.0005 / n/a / 0.000 | 0.0112 / 0.738 / 0.002 |
| library_familiar | 0.0484 / 0.880 / 0.014 | 0.1895 / 0.382 / 0.007 | 0.2050 / 0.369 / 0.014 | 0.1934 / 0.399 / 0.009 | 0.1227 / 0.654 / 0.012 | 0.0004 / n/a / 0.000 | 0.0124 / 0.654 / 0.001 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.1599 / 0.585 / 0.070 | 0.1959 / 0.477 / 0.081 | 0.1713 / 0.584 / 0.077 | 0.0898 / 0.782 / 0.034 | 0.0005 / n/a / 0.000 | 0.0091 / 0.782 / 0.002 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.1879 / 0.499 / 0.059 | 0.1994 / 0.430 / 0.048 | 0.1880 / 0.534 / 0.067 | 0.1004 / 0.750 / 0.036 | 0.0010 / n/a / 0.000 | 0.0105 / 0.750 / 0.001 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.1441 / 0.703 / 0.105 | 0.1497 / 0.637 / 0.068 | 0.1442 / 0.722 / 0.103 | 0.0768 / 0.847 / 0.049 | 0.0003 / n/a / 0.000 | 0.0074 / 0.847 / 0.002 |
| family_oracle | 0.0002 / 1.000 / 0.000 | 0.0346 / 0.900 / 0.000 | 0.0512 / 0.839 / 0.000 | 0.0365 / 0.893 / 0.000 | 0.0234 / 0.932 / 0.000 | 0.0006 / n/a / 0.000 | 0.0031 / 0.932 / 0.000 |

## polygons: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3229 / 0.863 / 0.384 | 0.3360 / 0.738 / 0.365 | 0.3280 / 0.563 / 0.324 | 0.3472 / 0.692 / 0.371 | 0.3435 / 0.783 / 0.387 | 0.0053 / n/a / 0.005 | 0.0312 / 0.783 / 0.029 |
| hybrid | 0.0377 / 0.814 / 0.018 | 0.3338 / 0.724 / 0.359 | 0.3207 / 0.515 / 0.303 | 0.3422 / 0.664 / 0.359 | 0.1683 / 0.749 / 0.164 | 0.0037 / n/a / 0.003 | 0.0178 / 0.749 / 0.014 |
| v2_broad | 0.0499 / 0.660 / 0.039 | 0.0867 / 0.614 / 0.060 | 0.1078 / 0.385 / 0.050 | 0.0917 / 0.571 / 0.054 | 0.0725 / 0.635 / 0.043 | 0.0006 / n/a / 0.000 | 0.0080 / 0.635 / 0.004 |
| hybrid_broad | 0.0270 / 0.804 / 0.007 | 0.0916 / 0.605 / 0.063 | 0.1145 / 0.359 / 0.047 | 0.0967 / 0.553 / 0.055 | 0.0613 / 0.705 / 0.029 | 0.0006 / n/a / 0.000 | 0.0071 / 0.705 / 0.002 |
| smooth | 0.0268 / 0.803 / 0.006 | 0.0901 / 0.376 / 0.018 | 0.1144 / 0.249 / 0.018 | 0.0982 / 0.363 / 0.017 | 0.0631 / 0.600 / 0.012 | 0.0006 / n/a / 0.000 | 0.0074 / 0.600 / 0.001 |
| library | 0.0273 / 0.804 / 0.007 | 0.0932 / 0.531 / 0.046 | 0.1108 / 0.399 / 0.039 | 0.0975 / 0.519 / 0.042 | 0.0626 / 0.682 / 0.024 | 0.0006 / n/a / 0.000 | 0.0072 / 0.682 / 0.002 |
| library_familiar | 0.0276 / 0.808 / 0.007 | 0.1106 / 0.605 / 0.084 | 0.1218 / 0.469 / 0.059 | 0.1138 / 0.582 / 0.075 | 0.0685 / 0.703 / 0.037 | 0.0006 / n/a / 0.000 | 0.0077 / 0.703 / 0.003 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.0867 / 0.614 / 0.060 | 0.1078 / 0.385 / 0.050 | 0.0917 / 0.571 / 0.054 | 0.0468 / 0.778 / 0.024 | 0.0005 / n/a / 0.000 | 0.0054 / 0.778 / 0.002 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.0801 / 0.455 / 0.012 | 0.1049 / 0.287 / 0.012 | 0.0883 / 0.440 / 0.013 | 0.0469 / 0.701 / 0.007 | 0.0005 / n/a / 0.000 | 0.0054 / 0.701 / 0.000 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.0864 / 0.645 / 0.063 | 0.1003 / 0.489 / 0.051 | 0.0899 / 0.630 / 0.059 | 0.0474 / 0.800 / 0.029 | 0.0004 / n/a / 0.000 | 0.0052 / 0.800 / 0.002 |
| family_oracle | 0.0006 / 0.961 / 0.000 | 0.0306 / 0.804 / 0.001 | 0.0519 / 0.672 / 0.002 | 0.0363 / 0.774 / 0.001 | 0.0220 / 0.861 / 0.001 | 0.0002 / n/a / 0.000 | 0.0026 / 0.861 / 0.000 |

## scale_10: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3804 / 0.963 / 0.595 | 0.4087 / 0.781 / 0.526 | 0.3762 / 0.595 / 0.422 | 0.4075 / 0.746 / 0.529 | 0.3970 / 0.840 / 0.567 | 0.0113 / n/a / 0.011 | 0.0249 / 0.840 / 0.023 |
| hybrid | 0.0582 / 0.869 / 0.026 | 0.4085 / 0.772 / 0.520 | 0.3719 / 0.563 / 0.390 | 0.4050 / 0.727 / 0.514 | 0.2015 / 0.789 / 0.231 | 0.0067 / n/a / 0.006 | 0.0155 / 0.789 / 0.011 |
| v2_broad | 0.1048 / 0.736 / 0.108 | 0.1861 / 0.602 / 0.145 | 0.2573 / 0.390 / 0.113 | 0.2076 / 0.554 / 0.143 | 0.1566 / 0.646 / 0.120 | 0.0011 / n/a / 0.001 | 0.0091 / 0.646 / 0.004 |
| hybrid_broad | 0.0517 / 0.863 / 0.016 | 0.1902 / 0.600 / 0.148 | 0.2651 / 0.385 / 0.115 | 0.2125 / 0.550 / 0.146 | 0.1267 / 0.713 / 0.073 | 0.0010 / n/a / 0.001 | 0.0078 / 0.713 / 0.002 |
| smooth | 0.0521 / 0.860 / 0.015 | 0.2000 / 0.383 / 0.048 | 0.2605 / 0.314 / 0.042 | 0.2202 / 0.386 / 0.051 | 0.1329 / 0.620 / 0.032 | 0.0008 / n/a / 0.000 | 0.0081 / 0.620 / 0.001 |
| library | 0.0519 / 0.863 / 0.015 | 0.1722 / 0.591 / 0.081 | 0.2361 / 0.476 / 0.075 | 0.1910 / 0.574 / 0.084 | 0.1188 / 0.716 / 0.046 | 0.0010 / n/a / 0.000 | 0.0075 / 0.716 / 0.001 |
| library_familiar | 0.0527 / 0.864 / 0.018 | 0.2112 / 0.620 / 0.194 | 0.2663 / 0.483 / 0.178 | 0.2302 / 0.595 / 0.203 | 0.1331 / 0.723 / 0.098 | 0.0013 / n/a / 0.001 | 0.0083 / 0.723 / 0.003 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.1861 / 0.602 / 0.145 | 0.2573 / 0.390 / 0.113 | 0.2076 / 0.554 / 0.143 | 0.1013 / 0.771 / 0.063 | 0.0008 / n/a / 0.000 | 0.0061 / 0.771 / 0.002 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.1808 / 0.470 / 0.053 | 0.2380 / 0.368 / 0.034 | 0.1996 / 0.471 / 0.055 | 0.1015 / 0.714 / 0.026 | 0.0007 / n/a / 0.000 | 0.0060 / 0.714 / 0.000 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.1565 / 0.718 / 0.154 | 0.2059 / 0.572 / 0.112 | 0.1722 / 0.694 / 0.154 | 0.0886 / 0.824 / 0.073 | 0.0008 / n/a / 0.000 | 0.0053 / 0.824 / 0.002 |
| family_oracle | 0.0014 / 0.990 / 0.000 | 0.0715 / 0.802 / 0.006 | 0.1392 / 0.630 / 0.005 | 0.0883 / 0.763 / 0.004 | 0.0514 / 0.855 / 0.002 | 0.0003 / n/a / 0.000 | 0.0033 / 0.855 / 0.000 |

## scale_20: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2494 / 0.403 / 0.005 | 0.2765 / 0.356 / 0.001 | 0.2539 / 0.382 / 0.010 | 0.2714 / 0.352 / 0.003 | 0.2706 / 0.377 / 0.003 | 0.0003 / n/a / 0.000 | 0.0375 / 0.377 / 0.000 |
| hybrid | 0.0407 / 0.902 / 0.012 | 0.2766 / 0.356 / 0.001 | 0.2610 / 0.371 / 0.014 | 0.2734 / 0.349 / 0.005 | 0.1520 / 0.656 / 0.009 | 0.0005 / n/a / 0.000 | 0.0230 / 0.656 / 0.001 |
| v2_broad | 0.1319 / 0.703 / 0.083 | 0.2178 / 0.507 / 0.048 | 0.2603 / 0.402 / 0.066 | 0.2283 / 0.492 / 0.060 | 0.1856 / 0.616 / 0.078 | 0.0004 / n/a / 0.000 | 0.0264 / 0.616 / 0.004 |
| hybrid_broad | 0.0406 / 0.902 / 0.012 | 0.2183 / 0.507 / 0.049 | 0.2651 / 0.397 / 0.066 | 0.2295 / 0.491 / 0.060 | 0.1374 / 0.711 / 0.038 | 0.0004 / n/a / 0.000 | 0.0214 / 0.711 / 0.002 |
| smooth | 0.0417 / 0.901 / 0.012 | 0.2379 / 0.524 / 0.099 | 0.2484 / 0.499 / 0.122 | 0.2394 / 0.560 / 0.130 | 0.1367 / 0.722 / 0.074 | 0.0029 / n/a / 0.002 | 0.0228 / 0.722 / 0.005 |
| library | 0.0411 / 0.902 / 0.012 | 0.1790 / 0.510 / 0.016 | 0.1845 / 0.483 / 0.023 | 0.1699 / 0.525 / 0.018 | 0.1089 / 0.715 / 0.015 | 0.0003 / n/a / 0.000 | 0.0177 / 0.715 / 0.001 |
| library_familiar | 0.0412 / 0.901 / 0.012 | 0.3392 / 0.205 / 0.001 | 0.3208 / 0.217 / 0.010 | 0.3285 / 0.204 / 0.004 | 0.1835 / 0.573 / 0.008 | 0.0003 / n/a / 0.000 | 0.0287 / 0.573 / 0.001 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.2178 / 0.507 / 0.048 | 0.2603 / 0.402 / 0.066 | 0.2283 / 0.492 / 0.060 | 0.1196 / 0.750 / 0.031 | 0.0003 / n/a / 0.000 | 0.0184 / 0.750 / 0.002 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.2047 / 0.644 / 0.125 | 0.2293 / 0.593 / 0.147 | 0.2106 / 0.685 / 0.164 | 0.1062 / 0.819 / 0.086 | 0.0030 / n/a / 0.003 | 0.0175 / 0.819 / 0.006 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.1504 / 0.612 / 0.022 | 0.1487 / 0.583 / 0.017 | 0.1389 / 0.634 / 0.021 | 0.0762 / 0.804 / 0.009 | 0.0001 / n/a / 0.000 | 0.0123 / 0.804 / 0.001 |
| family_oracle | 0.0007 / 0.996 / 0.000 | 0.0166 / 0.956 / 0.001 | 0.0135 / 0.962 / 0.004 | 0.0112 / 0.969 / 0.001 | 0.0078 / 0.978 / 0.001 | 0.0007 / n/a / 0.000 | 0.0019 / 0.978 / 0.000 |

## geometry: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4983 / 0.765 / 0.570 | 0.4797 / 0.639 / 0.516 | 0.4273 / 0.418 / 0.433 | 0.4935 / 0.596 / 0.525 | 0.5155 / 0.700 / 0.567 | 0.0156 / n/a / 0.015 | 0.0516 / 0.700 / 0.050 |
| hybrid | 0.0524 / 0.760 / 0.037 | 0.4721 / 0.614 / 0.503 | 0.4087 / 0.373 / 0.403 | 0.4800 / 0.562 / 0.505 | 0.2336 / 0.685 / 0.231 | 0.0097 / n/a / 0.009 | 0.0279 / 0.685 / 0.024 |
| v2_broad | 0.0706 / 0.513 / 0.068 | 0.1125 / 0.527 / 0.120 | 0.1234 / 0.304 / 0.101 | 0.1144 / 0.492 / 0.112 | 0.0934 / 0.516 / 0.083 | 0.0008 / n/a / 0.000 | 0.0104 / 0.516 / 0.007 |
| hybrid_broad | 0.0304 / 0.747 / 0.013 | 0.1155 / 0.513 / 0.120 | 0.1276 / 0.267 / 0.097 | 0.1181 / 0.467 / 0.111 | 0.0714 / 0.634 / 0.054 | 0.0009 / n/a / 0.000 | 0.0084 / 0.634 / 0.005 |
| smooth | 0.0299 / 0.741 / 0.012 | 0.0955 / 0.291 / 0.039 | 0.1137 / 0.182 / 0.038 | 0.1014 / 0.289 / 0.039 | 0.0638 / 0.539 / 0.024 | 0.0007 / n/a / 0.000 | 0.0076 / 0.539 / 0.002 |
| library | 0.0314 / 0.744 / 0.014 | 0.1306 / 0.448 / 0.125 | 0.1427 / 0.301 / 0.113 | 0.1333 / 0.416 / 0.120 | 0.0802 / 0.605 / 0.064 | 0.0009 / n/a / 0.000 | 0.0091 / 0.605 / 0.006 |
| library_familiar | 0.0313 / 0.745 / 0.014 | 0.1478 / 0.441 / 0.176 | 0.1502 / 0.252 / 0.143 | 0.1508 / 0.393 / 0.170 | 0.0853 / 0.594 / 0.081 | 0.0010 / n/a / 0.000 | 0.0095 / 0.594 / 0.007 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.1125 / 0.527 / 0.120 | 0.1234 / 0.304 / 0.101 | 0.1144 / 0.492 / 0.112 | 0.0545 / 0.729 / 0.048 | 0.0007 / n/a / 0.000 | 0.0065 / 0.729 / 0.004 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.0867 / 0.320 / 0.025 | 0.1047 / 0.228 / 0.028 | 0.0922 / 0.338 / 0.027 | 0.0450 / 0.641 / 0.013 | 0.0006 / n/a / 0.000 | 0.0055 / 0.641 / 0.001 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.1320 / 0.549 / 0.149 | 0.1389 / 0.408 / 0.126 | 0.1333 / 0.524 / 0.142 | 0.0651 / 0.737 / 0.068 | 0.0007 / n/a / 0.000 | 0.0073 / 0.737 / 0.006 |
| family_oracle | 0.0004 / 0.933 / 0.000 | 0.0293 / 0.794 / 0.000 | 0.0454 / 0.592 / 0.001 | 0.0333 / 0.752 / 0.000 | 0.0200 / 0.842 / 0.000 | 0.0002 / n/a / 0.000 | 0.0024 / 0.842 / 0.000 |

## motion: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.0299 / 0.956 / 0.036 | 0.0513 / 0.860 / 0.019 | 0.0987 / 0.736 / 0.034 | 0.0612 / 0.841 / 0.018 | 0.0477 / 0.897 / 0.020 | 0.0013 / n/a / 0.000 | 0.0068 / 0.897 / 0.001 |
| hybrid | 0.0610 / 0.874 / 0.027 | 0.0594 / 0.848 / 0.019 | 0.1203 / 0.689 / 0.029 | 0.0716 / 0.821 / 0.018 | 0.0642 / 0.853 / 0.018 | 0.0014 / n/a / 0.001 | 0.0086 / 0.853 / 0.001 |
| v2_broad | 0.1632 / 0.626 / 0.123 | 0.1692 / 0.568 / 0.079 | 0.2307 / 0.428 / 0.084 | 0.1854 / 0.550 / 0.081 | 0.1859 / 0.588 / 0.101 | 0.0012 / n/a / 0.001 | 0.0175 / 0.588 / 0.005 |
| hybrid_broad | 0.0658 / 0.846 / 0.025 | 0.1761 / 0.561 / 0.079 | 0.2404 / 0.417 / 0.082 | 0.1908 / 0.546 / 0.081 | 0.1298 / 0.717 / 0.051 | 0.0009 / n/a / 0.001 | 0.0139 / 0.717 / 0.003 |
| smooth | 0.0661 / 0.852 / 0.027 | 0.2109 / 0.415 / 0.047 | 0.2572 / 0.322 / 0.061 | 0.2220 / 0.409 / 0.055 | 0.1468 / 0.648 / 0.043 | 0.0016 / n/a / 0.001 | 0.0160 / 0.648 / 0.002 |
| library | 0.0652 / 0.855 / 0.026 | 0.1684 / 0.562 / 0.071 | 0.2121 / 0.471 / 0.057 | 0.1784 / 0.563 / 0.071 | 0.1225 / 0.723 / 0.046 | 0.0008 / n/a / 0.001 | 0.0130 / 0.723 / 0.002 |
| library_familiar | 0.0661 / 0.843 / 0.025 | 0.1934 / 0.379 / 0.009 | 0.2286 / 0.309 / 0.013 | 0.1990 / 0.374 / 0.008 | 0.1334 / 0.640 / 0.014 | 0.0006 / n/a / 0.000 | 0.0141 / 0.640 / 0.001 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.1692 / 0.568 / 0.079 | 0.2307 / 0.428 / 0.084 | 0.1854 / 0.550 / 0.081 | 0.1048 / 0.768 / 0.040 | 0.0006 / n/a / 0.001 | 0.0112 / 0.768 / 0.002 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.1744 / 0.528 / 0.056 | 0.2149 / 0.435 / 0.062 | 0.1845 / 0.531 / 0.066 | 0.1071 / 0.751 / 0.038 | 0.0012 / n/a / 0.000 | 0.0117 / 0.751 / 0.001 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.1345 / 0.713 / 0.101 | 0.1708 / 0.617 / 0.066 | 0.1454 / 0.710 / 0.099 | 0.0842 / 0.840 / 0.049 | 0.0004 / n/a / 0.000 | 0.0087 / 0.840 / 0.002 |
| family_oracle | 0.0010 / 0.999 / 0.001 | 0.0326 / 0.906 / 0.008 | 0.0740 / 0.768 / 0.007 | 0.0443 / 0.871 / 0.006 | 0.0297 / 0.921 / 0.003 | 0.0009 / n/a / 0.000 | 0.0045 / 0.921 / 0.000 |

## combined: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.5092 / 0.767 / 0.577 | 0.4747 / 0.621 / 0.514 | 0.4219 / 0.474 / 0.420 | 0.4860 / 0.602 / 0.516 | 0.5155 / 0.690 / 0.562 | 0.0173 / n/a / 0.017 | 0.0508 / 0.690 / 0.049 |
| hybrid | 0.0680 / 0.748 / 0.048 | 0.4660 / 0.608 / 0.502 | 0.4119 / 0.446 / 0.403 | 0.4754 / 0.580 / 0.500 | 0.2627 / 0.674 / 0.259 | 0.0108 / n/a / 0.010 | 0.0296 / 0.674 / 0.026 |
| v2_broad | 0.0860 / 0.415 / 0.052 | 0.1087 / 0.511 / 0.117 | 0.1186 / 0.360 / 0.088 | 0.1112 / 0.496 / 0.108 | 0.1001 / 0.447 / 0.071 | 0.0012 / n/a / 0.001 | 0.0107 / 0.447 / 0.007 |
| hybrid_broad | 0.0428 / 0.735 / 0.020 | 0.1105 / 0.507 / 0.117 | 0.1209 / 0.341 / 0.085 | 0.1131 / 0.484 / 0.107 | 0.0779 / 0.621 / 0.058 | 0.0010 / n/a / 0.001 | 0.0087 / 0.621 / 0.005 |
| smooth | 0.0420 / 0.727 / 0.018 | 0.0954 / 0.301 / 0.038 | 0.1071 / 0.201 / 0.036 | 0.0982 / 0.281 / 0.036 | 0.0707 / 0.515 / 0.026 | 0.0008 / n/a / 0.000 | 0.0079 / 0.515 / 0.002 |
| library | 0.0440 / 0.731 / 0.021 | 0.1225 / 0.417 / 0.116 | 0.1383 / 0.345 / 0.110 | 0.1275 / 0.418 / 0.114 | 0.0871 / 0.586 / 0.067 | 0.0010 / n/a / 0.001 | 0.0093 / 0.586 / 0.006 |
| library_familiar | 0.0440 / 0.732 / 0.021 | 0.1422 / 0.411 / 0.173 | 0.1476 / 0.286 / 0.135 | 0.1464 / 0.390 / 0.166 | 0.0949 / 0.572 / 0.088 | 0.0011 / n/a / 0.001 | 0.0098 / 0.572 / 0.007 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.1087 / 0.511 / 0.117 | 0.1186 / 0.360 / 0.088 | 0.1112 / 0.496 / 0.108 | 0.0564 / 0.734 / 0.049 | 0.0008 / n/a / 0.001 | 0.0066 / 0.734 / 0.004 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.0878 / 0.329 / 0.024 | 0.0997 / 0.261 / 0.034 | 0.0907 / 0.328 / 0.026 | 0.0468 / 0.638 / 0.013 | 0.0006 / n/a / 0.000 | 0.0056 / 0.638 / 0.001 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.1227 / 0.498 / 0.135 | 0.1433 / 0.441 / 0.143 | 0.1296 / 0.520 / 0.139 | 0.0679 / 0.735 / 0.071 | 0.0007 / n/a / 0.000 | 0.0074 / 0.735 / 0.006 |
| family_oracle | 0.0003 / 0.982 / 0.000 | 0.0267 / 0.788 / 0.001 | 0.0426 / 0.643 / 0.002 | 0.0313 / 0.766 / 0.001 | 0.0196 / 0.854 / 0.001 | 0.0002 / n/a / 0.000 | 0.0024 / 0.854 / 0.000 |

## compositions: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.1690 / 0.736 / 0.176 | 0.1787 / 0.613 / 0.165 | 0.1851 / 0.506 / 0.164 | 0.1801 / 0.609 / 0.165 | 0.1802 / 0.703 / 0.174 | 0.0018 / n/a / 0.001 | 0.0284 / 0.703 / 0.023 |
| hybrid | 0.0284 / 0.838 / 0.010 | 0.1787 / 0.606 / 0.162 | 0.1868 / 0.465 / 0.150 | 0.1801 / 0.592 / 0.160 | 0.0994 / 0.749 / 0.079 | 0.0014 / n/a / 0.001 | 0.0173 / 0.749 / 0.011 |
| v2_broad | 0.0464 / 0.654 / 0.035 | 0.0752 / 0.520 / 0.035 | 0.0948 / 0.353 / 0.039 | 0.0768 / 0.512 / 0.033 | 0.0625 / 0.615 / 0.033 | 0.0003 / n/a / 0.000 | 0.0117 / 0.615 / 0.005 |
| hybrid_broad | 0.0239 / 0.834 / 0.006 | 0.0780 / 0.518 / 0.036 | 0.1036 / 0.328 / 0.037 | 0.0811 / 0.501 / 0.034 | 0.0526 / 0.687 / 0.019 | 0.0004 / n/a / 0.000 | 0.0103 / 0.687 / 0.003 |
| smooth | 0.0242 / 0.832 / 0.006 | 0.0975 / 0.348 / 0.014 | 0.1081 / 0.265 / 0.018 | 0.0951 / 0.369 / 0.015 | 0.0590 / 0.600 / 0.011 | 0.0005 / n/a / 0.000 | 0.0116 / 0.600 / 0.001 |
| library | 0.0243 / 0.833 / 0.006 | 0.0859 / 0.427 / 0.029 | 0.0937 / 0.377 / 0.033 | 0.0835 / 0.443 / 0.029 | 0.0531 / 0.648 / 0.017 | 0.0003 / n/a / 0.000 | 0.0102 / 0.648 / 0.002 |
| library_familiar | 0.0242 / 0.831 / 0.006 | 0.0955 / 0.373 / 0.035 | 0.1011 / 0.282 / 0.032 | 0.0926 / 0.369 / 0.033 | 0.0571 / 0.633 / 0.018 | 0.0003 / n/a / 0.000 | 0.0109 / 0.633 / 0.003 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.0752 / 0.520 / 0.035 | 0.0948 / 0.353 / 0.039 | 0.0768 / 0.512 / 0.033 | 0.0397 / 0.758 / 0.016 | 0.0003 / n/a / 0.000 | 0.0078 / 0.758 / 0.002 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.0837 / 0.438 / 0.014 | 0.0942 / 0.309 / 0.015 | 0.0814 / 0.464 / 0.015 | 0.0425 / 0.706 / 0.008 | 0.0004 / n/a / 0.000 | 0.0084 / 0.706 / 0.001 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.0773 / 0.526 / 0.039 | 0.0759 / 0.489 / 0.040 | 0.0727 / 0.557 / 0.037 | 0.0374 / 0.767 / 0.018 | 0.0002 / n/a / 0.000 | 0.0071 / 0.767 / 0.003 |
| family_oracle | 0.0001 / 1.000 / 0.000 | 0.0154 / 0.890 / 0.000 | 0.0188 / 0.822 / 0.000 | 0.0142 / 0.884 / 0.000 | 0.0094 / 0.921 / 0.000 | 0.0002 / n/a / 0.000 | 0.0020 / 0.921 / 0.000 |

## unfamiliar_pooled: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3049 / 0.709 / 0.311 | 0.3127 / 0.535 / 0.269 | 0.2883 / 0.489 / 0.242 | 0.3157 / 0.493 / 0.265 | 0.3356 / 0.671 / 0.327 | 0.0085 / n/a / 0.008 | 0.0338 / 0.671 / 0.026 |
| hybrid | 0.0465 / 0.833 / 0.024 | 0.3121 / 0.524 / 0.263 | 0.2865 / 0.461 / 0.228 | 0.3127 / 0.478 / 0.256 | 0.1538 / 0.730 / 0.123 | 0.0054 / n/a / 0.005 | 0.0204 / 0.730 / 0.013 |
| v2_broad | 0.0979 / 0.585 / 0.073 | 0.1400 / 0.538 / 0.087 | 0.1724 / 0.397 / 0.096 | 0.1544 / 0.513 / 0.092 | 0.1275 / 0.590 / 0.085 | 0.0009 / n/a / 0.001 | 0.0137 / 0.590 / 0.005 |
| hybrid_broad | 0.0393 / 0.813 / 0.014 | 0.1441 / 0.531 / 0.087 | 0.1764 / 0.383 / 0.092 | 0.1568 / 0.505 / 0.092 | 0.0907 / 0.723 / 0.050 | 0.0008 / n/a / 0.001 | 0.0112 / 0.723 / 0.003 |
| smooth | 0.0397 / 0.814 / 0.014 | 0.1531 / 0.442 / 0.068 | 0.1777 / 0.367 / 0.079 | 0.1640 / 0.476 / 0.086 | 0.0942 / 0.669 / 0.042 | 0.0012 / n/a / 0.001 | 0.0116 / 0.669 / 0.002 |
| library | 0.0396 / 0.816 / 0.014 | 0.1333 / 0.497 / 0.065 | 0.1508 / 0.448 / 0.069 | 0.1354 / 0.500 / 0.062 | 0.0834 / 0.702 / 0.037 | 0.0007 / n/a / 0.000 | 0.0106 / 0.702 / 0.003 |
| library_familiar | 0.0399 / 0.812 / 0.015 | 0.1893 / 0.350 / 0.086 | 0.1882 / 0.298 / 0.078 | 0.1919 / 0.326 / 0.083 | 0.1026 / 0.652 / 0.045 | 0.0008 / n/a / 0.000 | 0.0130 / 0.652 / 0.004 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.1400 / 0.538 / 0.087 | 0.1724 / 0.397 / 0.096 | 0.1544 / 0.513 / 0.092 | 0.0722 / 0.796 / 0.043 | 0.0006 / n/a / 0.000 | 0.0090 / 0.796 / 0.003 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.1338 / 0.531 / 0.074 | 0.1624 / 0.446 / 0.089 | 0.1486 / 0.576 / 0.100 | 0.0711 / 0.775 / 0.041 | 0.0011 / n/a / 0.001 | 0.0086 / 0.775 / 0.002 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.1184 / 0.612 / 0.088 | 0.1333 / 0.555 / 0.084 | 0.1208 / 0.616 / 0.083 | 0.0599 / 0.816 / 0.040 | 0.0005 / n/a / 0.000 | 0.0077 / 0.816 / 0.003 |
| family_oracle | 0.0008 / 0.979 / 0.000 | 0.0280 / 0.875 / 0.003 | 0.0405 / 0.802 / 0.003 | 0.0319 / 0.863 / 0.002 | 0.0199 / 0.913 / 0.001 | 0.0004 / n/a / 0.000 | 0.0029 / 0.913 / 0.000 |

## shape_unfamiliar: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4494 / 0.809 / 0.514 | 0.4257 / 0.657 / 0.457 | 0.4115 / 0.526 / 0.425 | 0.4373 / 0.631 / 0.466 | 0.4741 / 0.749 / 0.523 | 0.0127 / n/a / 0.012 | 0.0445 / 0.749 / 0.043 |
| hybrid | 0.0470 / 0.782 / 0.030 | 0.4194 / 0.638 / 0.447 | 0.3988 / 0.486 / 0.400 | 0.4274 / 0.603 / 0.449 | 0.1927 / 0.726 / 0.189 | 0.0081 / n/a / 0.007 | 0.0251 / 0.726 / 0.021 |
| v2_broad | 0.0643 / 0.520 / 0.048 | 0.0984 / 0.549 / 0.093 | 0.1189 / 0.379 / 0.092 | 0.1040 / 0.521 / 0.090 | 0.0829 / 0.527 / 0.059 | 0.0008 / n/a / 0.001 | 0.0097 / 0.527 / 0.006 |
| hybrid_broad | 0.0308 / 0.772 / 0.012 | 0.1017 / 0.539 / 0.094 | 0.1234 / 0.352 / 0.088 | 0.1075 / 0.503 / 0.089 | 0.0626 / 0.684 / 0.042 | 0.0008 / n/a / 0.000 | 0.0081 / 0.684 / 0.004 |
| smooth | 0.0304 / 0.768 / 0.011 | 0.0903 / 0.318 / 0.030 | 0.1137 / 0.215 / 0.034 | 0.0976 / 0.315 / 0.030 | 0.0588 / 0.597 / 0.019 | 0.0007 / n/a / 0.000 | 0.0076 / 0.597 / 0.002 |
| library | 0.0316 / 0.770 / 0.013 | 0.1116 / 0.467 / 0.093 | 0.1365 / 0.372 / 0.104 | 0.1175 / 0.454 / 0.091 | 0.0681 / 0.659 / 0.046 | 0.0008 / n/a / 0.000 | 0.0085 / 0.659 / 0.004 |
| library_familiar | 0.0316 / 0.772 / 0.013 | 0.1302 / 0.481 / 0.141 | 0.1449 / 0.342 / 0.128 | 0.1347 / 0.458 / 0.135 | 0.0735 / 0.658 / 0.060 | 0.0009 / n/a / 0.000 | 0.0090 / 0.658 / 0.006 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.0984 / 0.549 / 0.093 | 0.1189 / 0.379 / 0.092 | 0.1040 / 0.521 / 0.090 | 0.0451 / 0.784 / 0.035 | 0.0007 / n/a / 0.000 | 0.0062 / 0.784 / 0.004 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.0818 / 0.362 / 0.020 | 0.1040 / 0.262 / 0.027 | 0.0888 / 0.375 / 0.022 | 0.0397 / 0.710 / 0.009 | 0.0005 / n/a / 0.000 | 0.0055 / 0.710 / 0.001 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.1101 / 0.570 / 0.112 | 0.1354 / 0.481 / 0.130 | 0.1157 / 0.562 / 0.111 | 0.0516 / 0.793 / 0.048 | 0.0006 / n/a / 0.000 | 0.0066 / 0.793 / 0.005 |
| family_oracle | 0.0004 / 0.965 / 0.000 | 0.0289 / 0.791 / 0.001 | 0.0386 / 0.689 / 0.002 | 0.0330 / 0.766 / 0.001 | 0.0177 / 0.874 / 0.000 | 0.0002 / n/a / 0.000 | 0.0025 / 0.874 / 0.000 |

## size_or_motion: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.1990 / 0.704 / 0.159 | 0.2257 / 0.552 / 0.127 | 0.1928 / 0.541 / 0.094 | 0.2267 / 0.512 / 0.127 | 0.2214 / 0.660 / 0.166 | 0.0043 / n/a / 0.004 | 0.0231 / 0.660 / 0.008 |
| hybrid | 0.0505 / 0.878 / 0.021 | 0.2303 / 0.543 / 0.125 | 0.2011 / 0.517 / 0.088 | 0.2296 / 0.502 / 0.124 | 0.1212 / 0.761 / 0.068 | 0.0028 / n/a / 0.002 | 0.0157 / 0.761 / 0.004 |
| v2_broad | 0.1333 / 0.654 / 0.095 | 0.1833 / 0.545 / 0.085 | 0.2270 / 0.428 / 0.094 | 0.1986 / 0.517 / 0.092 | 0.1686 / 0.626 / 0.101 | 0.0009 / n/a / 0.001 | 0.0177 / 0.626 / 0.004 |
| hybrid_broad | 0.0515 / 0.862 / 0.017 | 0.1884 / 0.540 / 0.085 | 0.2319 / 0.422 / 0.092 | 0.2011 / 0.516 / 0.092 | 0.1170 / 0.747 / 0.053 | 0.0008 / n/a / 0.001 | 0.0144 / 0.747 / 0.002 |
| smooth | 0.0524 / 0.863 / 0.018 | 0.2140 / 0.486 / 0.087 | 0.2426 / 0.435 / 0.107 | 0.2196 / 0.520 / 0.108 | 0.1250 / 0.712 / 0.054 | 0.0018 / n/a / 0.001 | 0.0156 / 0.712 / 0.003 |
| library | 0.0515 / 0.865 / 0.017 | 0.1635 / 0.537 / 0.049 | 0.1797 / 0.504 / 0.048 | 0.1620 / 0.541 / 0.048 | 0.1012 / 0.742 / 0.031 | 0.0007 / n/a / 0.000 | 0.0127 / 0.742 / 0.002 |
| library_familiar | 0.0520 / 0.860 / 0.018 | 0.2468 / 0.318 / 0.047 | 0.2431 / 0.312 / 0.042 | 0.2435 / 0.305 / 0.050 | 0.1321 / 0.663 / 0.033 | 0.0007 / n/a / 0.001 | 0.0171 / 0.663 / 0.002 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.1833 / 0.545 / 0.085 | 0.2270 / 0.428 / 0.094 | 0.1986 / 0.517 / 0.092 | 0.0959 / 0.797 / 0.044 | 0.0006 / n/a / 0.000 | 0.0119 / 0.797 / 0.002 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.1836 / 0.603 / 0.104 | 0.2175 / 0.533 / 0.122 | 0.1953 / 0.639 / 0.133 | 0.0952 / 0.809 / 0.057 | 0.0016 / n/a / 0.001 | 0.0118 / 0.809 / 0.002 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.1357 / 0.663 / 0.077 | 0.1472 / 0.617 / 0.057 | 0.1362 / 0.663 / 0.075 | 0.0701 / 0.840 / 0.035 | 0.0004 / n/a / 0.000 | 0.0088 / 0.840 / 0.001 |
| family_oracle | 0.0013 / 0.994 / 0.000 | 0.0312 / 0.919 / 0.006 | 0.0473 / 0.857 / 0.004 | 0.0362 / 0.902 / 0.003 | 0.0234 / 0.937 / 0.001 | 0.0006 / n/a / 0.000 | 0.0032 / 0.937 / 0.000 |

## held_out_compositions: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.1690 / 0.736 / 0.176 | 0.1787 / 0.613 / 0.165 | 0.1851 / 0.506 / 0.164 | 0.1801 / 0.609 / 0.165 | 0.1802 / 0.703 / 0.174 | 0.0018 / n/a / 0.001 | 0.0284 / 0.703 / 0.023 |
| hybrid | 0.0284 / 0.838 / 0.010 | 0.1787 / 0.606 / 0.162 | 0.1868 / 0.465 / 0.150 | 0.1801 / 0.592 / 0.160 | 0.0994 / 0.749 / 0.079 | 0.0014 / n/a / 0.001 | 0.0173 / 0.749 / 0.011 |
| v2_broad | 0.0464 / 0.654 / 0.035 | 0.0752 / 0.520 / 0.035 | 0.0948 / 0.353 / 0.039 | 0.0768 / 0.512 / 0.033 | 0.0625 / 0.615 / 0.033 | 0.0003 / n/a / 0.000 | 0.0117 / 0.615 / 0.005 |
| hybrid_broad | 0.0239 / 0.834 / 0.006 | 0.0780 / 0.518 / 0.036 | 0.1036 / 0.328 / 0.037 | 0.0811 / 0.501 / 0.034 | 0.0526 / 0.687 / 0.019 | 0.0004 / n/a / 0.000 | 0.0103 / 0.687 / 0.003 |
| smooth | 0.0242 / 0.832 / 0.006 | 0.0975 / 0.348 / 0.014 | 0.1081 / 0.265 / 0.018 | 0.0951 / 0.369 / 0.015 | 0.0590 / 0.600 / 0.011 | 0.0005 / n/a / 0.000 | 0.0116 / 0.600 / 0.001 |
| library | 0.0243 / 0.833 / 0.006 | 0.0859 / 0.427 / 0.029 | 0.0937 / 0.377 / 0.033 | 0.0835 / 0.443 / 0.029 | 0.0531 / 0.648 / 0.017 | 0.0003 / n/a / 0.000 | 0.0102 / 0.648 / 0.002 |
| library_familiar | 0.0242 / 0.831 / 0.006 | 0.0955 / 0.373 / 0.035 | 0.1011 / 0.282 / 0.032 | 0.0926 / 0.369 / 0.033 | 0.0571 / 0.633 / 0.018 | 0.0003 / n/a / 0.000 | 0.0109 / 0.633 / 0.003 |
| hybrid_broad_perfect | 0.0000 / 1.000 / 0.000 | 0.0752 / 0.520 / 0.035 | 0.0948 / 0.353 / 0.039 | 0.0768 / 0.512 / 0.033 | 0.0397 / 0.758 / 0.016 | 0.0003 / n/a / 0.000 | 0.0078 / 0.758 / 0.002 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.0837 / 0.438 / 0.014 | 0.0942 / 0.309 / 0.015 | 0.0814 / 0.464 / 0.015 | 0.0425 / 0.706 / 0.008 | 0.0004 / n/a / 0.000 | 0.0084 / 0.706 / 0.001 |
| library_perfect | 0.0000 / 1.000 / 0.000 | 0.0773 / 0.526 / 0.039 | 0.0759 / 0.489 / 0.040 | 0.0727 / 0.557 / 0.037 | 0.0374 / 0.767 / 0.018 | 0.0002 / n/a / 0.000 | 0.0071 / 0.767 / 0.003 |
| family_oracle | 0.0001 / 1.000 / 0.000 | 0.0154 / 0.890 / 0.000 | 0.0188 / 0.822 / 0.000 | 0.0142 / 0.884 / 0.000 | 0.0094 / 0.921 / 0.000 | 0.0002 / n/a / 0.000 | 0.0020 / 0.921 / 0.000 |

## Diagnostics (means over scenes and shapes)

| family | condition | answered_by_prior_est | answered_by_prior_perfect | answer_frames_est | answer_frames_perfect | relaxed_library_frames_est | relaxed_library_frames_perfect | exact_offset_est |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| familiar | clean | 0.907 | 0.910 | 0.968 | 0.968 | 0.000 | 0.000 | 0.990 |
| familiar | low | 0.907 | 0.910 | 0.968 | 0.968 | 0.000 | 0.000 | 0.990 |
| familiar | high | 0.769 | 0.910 | 0.940 | 0.968 | 0.001 | 0.000 | 0.753 |
| polygons | clean | 0.793 | 0.796 | 0.927 | 0.927 | 0.000 | 0.000 | 0.987 |
| polygons | low | 0.793 | 0.796 | 0.927 | 0.927 | 0.000 | 0.000 | 0.987 |
| polygons | high | 0.598 | 0.796 | 0.864 | 0.927 | 0.000 | 0.000 | 0.746 |
| scale_10 | clean | 0.780 | 0.784 | 0.937 | 0.937 | 0.001 | 0.000 | 0.987 |
| scale_10 | low | 0.780 | 0.784 | 0.937 | 0.937 | 0.001 | 0.000 | 0.987 |
| scale_10 | high | 0.593 | 0.784 | 0.889 | 0.937 | 0.001 | 0.000 | 0.750 |
| scale_20 | clean | 0.974 | 0.974 | 0.991 | 0.991 | 0.000 | 0.000 | 0.995 |
| scale_20 | low | 0.974 | 0.974 | 0.991 | 0.991 | 0.000 | 0.000 | 0.995 |
| scale_20 | high | 0.877 | 0.974 | 0.960 | 0.991 | 0.308 | 0.000 | 0.773 |
| geometry | clean | 0.732 | 0.735 | 0.905 | 0.905 | 0.000 | 0.000 | 0.984 |
| geometry | low | 0.732 | 0.735 | 0.905 | 0.905 | 0.000 | 0.000 | 0.984 |
| geometry | high | 0.464 | 0.735 | 0.764 | 0.905 | 0.001 | 0.000 | 0.729 |
| motion | clean | 0.880 | 0.895 | 0.956 | 0.956 | 0.004 | 0.000 | 0.965 |
| motion | low | 0.880 | 0.895 | 0.956 | 0.956 | 0.004 | 0.000 | 0.965 |
| motion | high | 0.795 | 0.895 | 0.931 | 0.956 | 0.000 | 0.000 | 0.762 |
| combined | clean | 0.741 | 0.747 | 0.902 | 0.903 | 0.000 | 0.000 | 0.962 |
| combined | low | 0.741 | 0.747 | 0.902 | 0.903 | 0.000 | 0.000 | 0.962 |
| combined | high | 0.479 | 0.747 | 0.755 | 0.903 | 0.000 | 0.000 | 0.717 |
| compositions | clean | 0.898 | 0.901 | 0.956 | 0.956 | 0.000 | 0.000 | 0.989 |
| compositions | low | 0.898 | 0.901 | 0.956 | 0.956 | 0.000 | 0.000 | 0.989 |
| compositions | high | 0.729 | 0.901 | 0.904 | 0.956 | 0.005 | 0.000 | 0.734 |

## Expressibility (descriptive; best IoU of each test template with any library shape)

```
{
 "familiar": {
  "square": 1.0,
  "triangle": 0.8315217391304348
 },
 "polygons": {
  "polygon_0": 0.8493150684931506,
  "polygon_1": 0.868421052631579,
  "polygon_2": 0.8051948051948052,
  "polygon_3": 0.8666666666666667,
  "polygon_4": 0.8974358974358975,
  "polygon_5": 0.8701298701298701,
  "polygon_6": 0.8354430379746836,
  "polygon_7": 0.8405797101449275
 },
 "scale_10": {
  "square": 1.0,
  "triangle": 0.8571428571428571
 },
 "scale_20": {
  "square": 1.0,
  "triangle": 0.8571428571428571
 },
 "geometry": {
  "crescent": 0.6666666666666666,
  "chevron": 0.5471698113207547
 },
 "motion": {
  "square": 1.0,
  "triangle": 0.8315217391304348
 },
 "combined": {
  "crescent": 0.6666666666666666,
  "chevron": 0.5471698113207547
 },
 "compositions": {
  "median": 0.8282895339254647,
  "q10": 0.7406896551724138,
  "q90": 0.9081537019681349,
  "min": 0.635036496350365,
  "shapes": 336
 }
}
```

## Calibration (held-out grammar validation episodes only)

| predictor | temperature | isotonic bins | validation Brier | base-rate Brier | answered pixels |
|---|---:|---:|---:|---:|---:|
| smooth | — | 513 | 0.0105 | 0.0157 | 1859002 |
| library | 4.0 | 69 | 0.0082 | 0.0157 | 1859002 |
| library_familiar | 128.0 | 46 | 0.0094 | 0.0157 | 1859002 |
| smooth_perfect | — | 293 | 0.0125 | 0.0197 | 1969188 |
| library_perfect | 4.0 | 73 | 0.0090 | 0.0197 | 1969188 |

Device: mps. Protected files verified unchanged: 1589.
