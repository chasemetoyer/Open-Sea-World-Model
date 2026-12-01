# Stage 7.7C executed report — compositional imagination for unfamiliar objects

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7c/README.md`. 2 scenes × 8 families × 2 shapes × 3 conditions, v2 renderer, seed 799811. Seeded rows average three network seeds; *_perfect and family_oracle are privileged. Primary metric: plain Brier; primary region: the whole hidden strip.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_library_beats_broad_network**: supported
- **R2_library_beats_smoothness**: supported
- **R3a_held_out_compositions_vs_broad_network**: supported
- **R3b_held_out_compositions_vs_smoothness**: supported
- **R4_how_much_memory_and_library_solve**: most

## Ratio estimands (ratio of sums; joint scene bootstrap)

| estimand | families | estimate | 95% interval | meaning |
|---|---|---:|---|---|
| removed_strip_hybrid | unfamiliar_pooled | 0.882 | [0.866, 0.933] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid |
| removed_strip_hybrid_broad | unfamiliar_pooled | 0.933 | [0.933, 0.933] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid_broad |
| removed_strip_smooth | unfamiliar_pooled | 0.897 | [0.886, 0.933] | fraction of the familiar network's whole-strip excess over the oracle removed by smooth |
| removed_strip_library | unfamiliar_pooled | 0.939 | [0.933, 0.941] | CO-HEADLINE: fraction of the familiar network's whole-strip excess over the oracle removed by library |
| removed_strip_library_familiar | unfamiliar_pooled | 0.928 | [0.927, 0.933] | fraction of the familiar network's whole-strip excess over the oracle removed by library_familiar |
| removed_strip_library_perfect | unfamiliar_pooled | 0.972 | [0.971, 0.972] | fraction of the familiar network's whole-strip excess over the oracle removed by library_perfect |
| removed_strip_hybrid_compositions | held_out_compositions | 0.890 | [0.888, 0.912] | same, held-out compositions family |
| removed_strip_hybrid_broad_compositions | held_out_compositions | 0.935 | [0.912, 0.937] | same, held-out compositions family |
| removed_strip_smooth_compositions | held_out_compositions | 0.935 | [0.912, 0.937] | same, held-out compositions family |
| removed_strip_library_compositions | held_out_compositions | 0.935 | [0.912, 0.937] | same, held-out compositions family |
| removed_strip_library_perfect_compositions | held_out_compositions | 0.975 | [0.913, 0.981] | same, held-out compositions family |
| added_strip_library | unfamiliar_pooled | 0.006 | [0.000, 0.007] | what the library adds beyond memory + the broad network (equals removed_strip_library - removed_strip_hybrid_broad) |
| added_strip_library_compositions | held_out_compositions | 0.000 | [0.000, 0.000] | same, held-out compositions |
| removed_completion_hybrid_broad | unfamiliar_pooled | 0.266 | not estimable | mechanism: category 3+4 excess removed by hybrid_broad (box region) |
| removed_completion_smooth | unfamiliar_pooled | -0.497 | not estimable | mechanism: category 3+4 excess removed by smooth (box region) |
| removed_completion_library | unfamiliar_pooled | 0.630 | not estimable | mechanism: category 3+4 excess removed by library (box region) |
| removed_completion_library_perfect | unfamiliar_pooled | 0.626 | not estimable | mechanism: category 3+4 excess removed by library_perfect (box region) |
| removed_completion_hybrid_broad_compositions | held_out_compositions | 0.997 | not estimable | mechanism, held-out compositions |
| removed_completion_smooth_compositions | held_out_compositions | 0.999 | not estimable | mechanism, held-out compositions |
| removed_completion_library_compositions | held_out_compositions | 0.999 | not estimable | mechanism, held-out compositions |
| removed_completion_library_perfect_compositions | held_out_compositions | 1.000 | not estimable | mechanism, held-out compositions |
| removed_strip_library_shape_unfamiliar | shape_unfamiliar | 0.959 | [0.958, 0.961] | library, shape_unfamiliar families |
| removed_strip_library_size_or_motion | size_or_motion | 0.891 | [0.686, 0.910] | library, size_or_motion families |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | metric | condition | result | scenes |
|---|---|---|---|---|---|---|---|---:|
| P1_library_vs_broad_network | primary: negative = explicit compositional inference beats a network trained on the same shapes, where memory is silent | library − hybrid_broad | unfamiliar_pooled | strip | brier | all | -0.00016 [-0.00032, -0.00000] | 2 |
| P2_library_vs_smoothness | primary: negative = the compositional prior beats generic smoothness (the Stage 7.7B harmonic field, answering on this study's answer mask and calibrated on grammar validation) | library − smooth | unfamiliar_pooled | strip | brier | all | -0.00118 [-0.00236, -0.00000] | 2 |
| P1c_held_out_compositions | primary (held-out combinations of the parts) | library − hybrid_broad | held_out_compositions | strip | brier | all | -0.00000 [-0.00001, -0.00000] | 2 |
| P2c_held_out_compositions | primary (held-out combinations of the parts) | library − smooth | held_out_compositions | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P1_completion | mechanism | library − hybrid_broad | unfamiliar_pooled | completion | brier | all | -0.08088 [-0.08088, -0.08088] | 1 |
| P1_predictive | mechanism | library − hybrid_broad | unfamiliar_pooled | predictive | brier | all | -0.08088 [-0.08088, -0.08088] | 1 |
| P1_never_seen | mechanism | library − hybrid_broad | unfamiliar_pooled | never_seen | brier | all | undefined | 0 |
| P1_far | mechanism | library − hybrid_broad | unfamiliar_pooled | far | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P2_completion | mechanism | library − smooth | unfamiliar_pooled | completion | brier | all | -0.25042 [-0.25042, -0.25042] | 1 |
| P2_predictive | mechanism | library − smooth | unfamiliar_pooled | predictive | brier | all | -0.25042 [-0.25042, -0.25042] | 1 |
| P2_never_seen | mechanism | library − smooth | unfamiliar_pooled | never_seen | brier | all | undefined | 0 |
| P2_far | mechanism | library − smooth | unfamiliar_pooled | far | brier | all | -0.00085 [-0.00171, -0.00000] | 2 |
| P1c_completion | mechanism (held-out compositions) | library − hybrid_broad | held_out_compositions | completion | brier | all | -0.00027 [-0.00027, -0.00027] | 1 |
| P2c_completion | mechanism (held-out compositions) | library − smooth | held_out_compositions | completion | brier | all | -0.00000 [-0.00000, -0.00000] | 1 |
| S1_broad_vs_familiar_network | secondary: does broad experience help the network? | hybrid_broad − hybrid | unfamiliar_pooled | strip | brier | all | -0.00146 [-0.00293, +0.00000] | 2 |
| S1c_broad_vs_familiar_network | secondary | hybrid_broad − hybrid | held_out_compositions | strip | brier | all | -0.00124 [-0.00247, +0.00000] | 2 |
| S1_familiar | secondary: cost of breadth on familiar shapes | hybrid_broad − hybrid | familiar | strip | brier | all | +0.00000 [+0.00000, +0.00001] | 2 |
| S2_library_breadth | secondary: breadth within the same inference | library − library_familiar | unfamiliar_pooled | strip | brier | all | -0.00031 [-0.00061, -0.00000] | 2 |
| S2c_library_breadth | secondary | library − library_familiar | held_out_compositions | strip | brier | all | -0.00007 [-0.00014, -0.00000] | 2 |
| P1_shape_unfamiliar | secondary (family group) | library − hybrid_broad | shape_unfamiliar | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P2_shape_unfamiliar | secondary (family group) | library − smooth | shape_unfamiliar | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P1_size_or_motion | secondary (family group) | library − hybrid_broad | size_or_motion | strip | brier | all | -0.00032 [-0.00064, -0.00000] | 2 |
| P2_size_or_motion | secondary (family group) | library − smooth | size_or_motion | strip | brier | all | -0.00236 [-0.00473, -0.00000] | 2 |
| P1_familiar | secondary (per family) | library − hybrid_broad | familiar | strip | brier | all | -0.00000 [-0.00001, -0.00000] | 2 |
| P1_polygons | secondary (per family) | library − hybrid_broad | polygons | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P1_scale_10 | secondary (per family) | library − hybrid_broad | scale_10 | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P1_scale_20 | secondary (per family) | library − hybrid_broad | scale_20 | strip | brier | all | -0.00095 [-0.00191, -0.00000] | 2 |
| P1_geometry | secondary (per family) | library − hybrid_broad | geometry | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P1_motion | secondary (per family) | library − hybrid_broad | motion | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P1_combined | secondary (per family) | library − hybrid_broad | combined | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P2_familiar | secondary (per family) | library − smooth | familiar | strip | brier | all | -0.00000 [-0.00000, +0.00000] | 2 |
| P2_polygons | secondary (per family) | library − smooth | polygons | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P2_scale_10 | secondary (per family) | library − smooth | scale_10 | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P2_scale_20 | secondary (per family) | library − smooth | scale_20 | strip | brier | all | -0.00709 [-0.01418, -0.00000] | 2 |
| P2_geometry | secondary (per family) | library − smooth | geometry | strip | brier | all | +0.00000 [-0.00000, +0.00000] | 2 |
| P2_motion | secondary (per family) | library − smooth | motion | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P2_combined | secondary (per family) | library − smooth | combined | strip | brier | all | -0.00000 [-0.00000, -0.00000] | 2 |
| P1_clean | secondary (clean water) | library − hybrid_broad | unfamiliar_pooled | strip | brier | clean | -0.00015 [-0.00029, -0.00000] | 2 |
| P2_clean | secondary (clean water) | library − smooth | unfamiliar_pooled | strip | brier | clean | -0.00138 [-0.00277, +0.00000] | 2 |
| P1_high | secondary (high water) | library − hybrid_broad | unfamiliar_pooled | strip | brier | high | -0.00019 [-0.00037, -0.00000] | 2 |
| P2_high | secondary (high water) | library − smooth | unfamiliar_pooled | strip | brier | high | -0.00078 [-0.00155, -0.00000] | 2 |
| C1_library_perfect_vs_broad_network | ceiling (privileged evidence) | library_perfect − hybrid_broad_perfect | unfamiliar_pooled | strip | brier | all | -0.00016 [-0.00031, -0.00000] | 2 |
| C2_library_perfect_vs_smoothness | ceiling (privileged evidence) | library_perfect − smooth_perfect | unfamiliar_pooled | strip | brier | all | -0.00145 [-0.00289, +0.00000] | 2 |
| C1_completion | ceiling, mechanism | library_perfect − hybrid_broad_perfect | unfamiliar_pooled | completion | brier | all | -0.07992 [-0.07992, -0.07992] | 1 |
| C1c_completion | ceiling, mechanism | library_perfect − hybrid_broad_perfect | held_out_compositions | completion | brier | all | -0.00027 [-0.00027, -0.00027] | 1 |
| E1_library_evidence_cost | cost of estimated evidence (perception + alignment); positive = estimated evidence costs accuracy | library − library_perfect | unfamiliar_pooled | completion | brier | all | -0.00096 [-0.00096, -0.00096] | 1 |

## familiar: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.0014 / 0.998 / 0.001 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0014 / 0.998 / 0.001 | 0.0000 / n/a / 0.000 | 0.0002 / 0.998 / 0.000 |
| hybrid | 0.0222 / 0.869 / 0.011 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0222 / 0.869 / 0.011 | 0.0010 / n/a / 0.000 | 0.0024 / 0.869 / 0.001 |
| v2_broad | 0.1054 / 0.886 / 0.192 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.1054 / 0.886 / 0.192 | 0.0004 / n/a / 0.000 | 0.0076 / 0.886 / 0.008 |
| hybrid_broad | 0.0222 / 0.869 / 0.011 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0222 / 0.869 / 0.011 | 0.0010 / n/a / 0.000 | 0.0024 / 0.869 / 0.001 |
| smooth | 0.0222 / 0.869 / 0.011 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0222 / 0.869 / 0.011 | 0.0010 / n/a / 0.000 | 0.0024 / 0.869 / 0.001 |
| library | 0.0222 / 0.869 / 0.011 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0222 / 0.869 / 0.011 | 0.0010 / n/a / 0.000 | 0.0024 / 0.869 / 0.001 |
| library_familiar | 0.0222 / 0.869 / 0.011 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0222 / 0.869 / 0.011 | 0.0010 / n/a / 0.000 | 0.0024 / 0.869 / 0.001 |
| hybrid_broad_perfect | 0.0010 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0010 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| smooth_perfect | 0.0010 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0010 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| library_perfect | 0.0010 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0010 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## polygons: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3795 / 0.929 / 0.436 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.3795 / 0.929 / 0.436 | 0.0068 / n/a / 0.008 | 0.0323 / 0.929 / 0.034 |
| hybrid | 0.0065 / 0.966 / 0.005 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0065 / 0.966 / 0.005 | 0.0012 / n/a / 0.000 | 0.0018 / 0.966 / 0.001 |
| v2_broad | 0.0277 / 0.711 / 0.013 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0277 / 0.711 / 0.013 | 0.0000 / n/a / 0.000 | 0.0032 / 0.711 / 0.001 |
| hybrid_broad | 0.0065 / 0.966 / 0.005 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0065 / 0.966 / 0.005 | 0.0010 / n/a / 0.000 | 0.0017 / 0.966 / 0.000 |
| smooth | 0.0065 / 0.966 / 0.005 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0065 / 0.966 / 0.005 | 0.0010 / n/a / 0.000 | 0.0017 / 0.966 / 0.000 |
| library | 0.0065 / 0.966 / 0.005 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0065 / 0.966 / 0.005 | 0.0010 / n/a / 0.000 | 0.0017 / 0.966 / 0.000 |
| library_familiar | 0.0065 / 0.966 / 0.005 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0065 / 0.966 / 0.005 | 0.0010 / n/a / 0.000 | 0.0017 / 0.966 / 0.000 |
| hybrid_broad_perfect | 0.0010 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0010 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| smooth_perfect | 0.0010 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0010 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| library_perfect | 0.0010 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0010 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## scale_10: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4840 / 0.980 / 0.638 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.4840 / 0.980 / 0.638 | 0.0132 / n/a / 0.014 | 0.0240 / 0.980 / 0.026 |
| hybrid | 0.0089 / 0.979 / 0.010 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0089 / 0.979 / 0.010 | 0.0010 / n/a / 0.000 | 0.0016 / 0.979 / 0.000 |
| v2_broad | 0.0600 / 0.708 / 0.037 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0600 / 0.708 / 0.037 | 0.0001 / n/a / 0.000 | 0.0039 / 0.708 / 0.001 |
| hybrid_broad | 0.0089 / 0.979 / 0.010 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0089 / 0.979 / 0.010 | 0.0010 / n/a / 0.000 | 0.0016 / 0.979 / 0.000 |
| smooth | 0.0089 / 0.979 / 0.010 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0089 / 0.979 / 0.010 | 0.0010 / n/a / 0.000 | 0.0016 / 0.979 / 0.000 |
| library | 0.0089 / 0.979 / 0.010 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0089 / 0.979 / 0.010 | 0.0010 / n/a / 0.000 | 0.0016 / 0.979 / 0.000 |
| library_familiar | 0.0089 / 0.979 / 0.010 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0089 / 0.979 / 0.010 | 0.0010 / n/a / 0.000 | 0.0016 / 0.979 / 0.000 |
| hybrid_broad_perfect | 0.0006 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0006 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| smooth_perfect | 0.0006 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0006 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| library_perfect | 0.0006 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0006 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## scale_20: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2564 / 0.260 / 0.000 | 0.2222 / 0.000 / 0.000 | n/a / n/a / n/a | 0.2222 / 0.000 / 0.000 | 0.2507 / 0.249 / 0.000 | 0.0000 / n/a / 0.000 | 0.0335 / 0.249 / 0.000 |
| hybrid | 0.0163 / 0.942 / 0.002 | 0.2222 / 0.000 / 0.000 | n/a / n/a / n/a | 0.2222 / 0.000 / 0.000 | 0.0290 / 0.920 / 0.002 | 0.0010 / n/a / 0.000 | 0.0053 / 0.920 / 0.000 |
| v2_broad | 0.0982 / 0.829 / 0.102 | 0.1631 / 0.178 / 0.020 | n/a / n/a / n/a | 0.1631 / 0.178 / 0.020 | 0.1014 / 0.815 / 0.095 | 0.0001 / n/a / 0.000 | 0.0133 / 0.815 / 0.005 |
| hybrid_broad | 0.0163 / 0.942 / 0.002 | 0.1631 / 0.178 / 0.020 | n/a / n/a / n/a | 0.1631 / 0.178 / 0.020 | 0.0253 / 0.924 / 0.005 | 0.0010 / n/a / 0.000 | 0.0046 / 0.924 / 0.000 |
| smooth | 0.0163 / 0.942 / 0.002 | 0.3327 / 0.951 / 0.550 | n/a / n/a / n/a | 0.3327 / 0.951 / 0.550 | 0.0359 / 0.942 / 0.076 | 0.0061 / n/a / 0.007 | 0.0108 / 0.942 / 0.012 |
| library | 0.0163 / 0.942 / 0.002 | 0.0822 / 0.500 / 0.000 | n/a / n/a / n/a | 0.0822 / 0.500 / 0.000 | 0.0203 / 0.933 / 0.002 | 0.0010 / n/a / 0.000 | 0.0037 / 0.933 / 0.000 |
| library_familiar | 0.0163 / 0.942 / 0.002 | 0.2158 / 0.000 / 0.000 | n/a / n/a / n/a | 0.2158 / 0.000 / 0.000 | 0.0286 / 0.920 / 0.002 | 0.0010 / n/a / 0.000 | 0.0052 / 0.920 / 0.000 |
| hybrid_broad_perfect | 0.0011 / 1.000 / 0.000 | 0.1631 / 0.178 / 0.020 | n/a / n/a / n/a | 0.1631 / 0.178 / 0.020 | 0.0112 / 0.982 / 0.003 | 0.0010 / n/a / 0.000 | 0.0029 / 0.982 / 0.000 |
| smooth_perfect | 0.0011 / 1.000 / 0.000 | 0.3725 / 1.000 / 0.621 | n/a / n/a / n/a | 0.3725 / 1.000 / 0.621 | 0.0243 / 1.000 / 0.084 | 0.0075 / n/a / 0.009 | 0.0107 / 1.000 / 0.015 |
| library_perfect | 0.0011 / 1.000 / 0.000 | 0.0832 / 0.500 / 0.000 | n/a / n/a / n/a | 0.0832 / 0.500 / 0.000 | 0.0062 / 0.990 / 0.000 | 0.0009 / n/a / 0.000 | 0.0020 / 0.990 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## geometry: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.6177 / 0.939 / 0.683 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.6177 / 0.939 / 0.683 | 0.0363 / n/a / 0.038 | 0.0743 / 0.939 / 0.078 |
| hybrid | 0.0126 / 0.783 / 0.007 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0126 / 0.783 / 0.007 | 0.0060 / n/a / 0.005 | 0.0068 / 0.783 / 0.005 |
| v2_broad | 0.0539 / 0.738 / 0.045 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0539 / 0.738 / 0.045 | 0.0000 / n/a / 0.000 | 0.0059 / 0.738 / 0.004 |
| hybrid_broad | 0.0126 / 0.783 / 0.007 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0126 / 0.783 / 0.007 | 0.0010 / n/a / 0.000 | 0.0023 / 0.783 / 0.001 |
| smooth | 0.0126 / 0.783 / 0.007 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0126 / 0.783 / 0.007 | 0.0010 / n/a / 0.000 | 0.0023 / 0.783 / 0.001 |
| library | 0.0126 / 0.783 / 0.007 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0126 / 0.783 / 0.007 | 0.0010 / n/a / 0.000 | 0.0023 / 0.783 / 0.001 |
| library_familiar | 0.0126 / 0.783 / 0.007 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0126 / 0.783 / 0.007 | 0.0012 / n/a / 0.000 | 0.0025 / 0.783 / 0.001 |
| hybrid_broad_perfect | 0.0010 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0010 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| smooth_perfect | 0.0010 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0010 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| library_perfect | 0.0010 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0010 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## motion: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.0009 / 0.997 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0009 / 0.997 / 0.000 | 0.0000 / n/a / 0.000 | 0.0001 / 0.997 / 0.000 |
| hybrid | 0.0132 / 0.973 / 0.003 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0132 / 0.973 / 0.003 | 0.0009 / n/a / 0.000 | 0.0024 / 0.973 / 0.000 |
| v2_broad | 0.1339 / 0.668 / 0.075 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.1339 / 0.668 / 0.075 | 0.0000 / n/a / 0.000 | 0.0107 / 0.668 / 0.003 |
| hybrid_broad | 0.0132 / 0.973 / 0.003 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0132 / 0.973 / 0.003 | 0.0009 / n/a / 0.000 | 0.0024 / 0.973 / 0.000 |
| smooth | 0.0132 / 0.973 / 0.003 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0132 / 0.973 / 0.003 | 0.0009 / n/a / 0.000 | 0.0024 / 0.973 / 0.000 |
| library | 0.0132 / 0.973 / 0.003 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0132 / 0.973 / 0.003 | 0.0009 / n/a / 0.000 | 0.0024 / 0.973 / 0.000 |
| library_familiar | 0.0132 / 0.973 / 0.003 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0132 / 0.973 / 0.003 | 0.0009 / n/a / 0.000 | 0.0024 / 0.973 / 0.000 |
| hybrid_broad_perfect | 0.0002 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0002 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0009 / 1.000 / 0.000 |
| smooth_perfect | 0.0002 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0002 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0009 / 1.000 / 0.000 |
| library_perfect | 0.0002 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0002 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0009 / 1.000 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## combined: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.6275 / 0.875 / 0.739 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.6275 / 0.875 / 0.739 | 0.0260 / n/a / 0.027 | 0.0736 / 0.875 / 0.075 |
| hybrid | 0.0250 / 0.818 / 0.015 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0250 / 0.818 / 0.015 | 0.0045 / n/a / 0.004 | 0.0067 / 0.818 / 0.004 |
| v2_broad | 0.0973 / 0.332 / 0.026 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0973 / 0.332 / 0.026 | 0.0000 / n/a / 0.000 | 0.0098 / 0.332 / 0.003 |
| hybrid_broad | 0.0250 / 0.818 / 0.015 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0250 / 0.818 / 0.015 | 0.0009 / n/a / 0.000 | 0.0032 / 0.818 / 0.001 |
| smooth | 0.0250 / 0.818 / 0.015 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0250 / 0.818 / 0.015 | 0.0009 / n/a / 0.000 | 0.0032 / 0.818 / 0.001 |
| library | 0.0250 / 0.818 / 0.015 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0250 / 0.818 / 0.015 | 0.0009 / n/a / 0.000 | 0.0032 / 0.818 / 0.001 |
| library_familiar | 0.0250 / 0.818 / 0.015 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0250 / 0.818 / 0.015 | 0.0010 / n/a / 0.000 | 0.0033 / 0.818 / 0.001 |
| hybrid_broad_perfect | 0.0002 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0002 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0009 / 1.000 / 0.000 |
| smooth_perfect | 0.0002 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0002 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0009 / 1.000 / 0.000 |
| library_perfect | 0.0002 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0002 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0009 / 1.000 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## compositions: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2379 / 0.797 / 0.251 | 0.1108 / n/a / 0.121 | n/a / n/a / n/a | 0.1108 / n/a / 0.121 | 0.2265 / 0.797 / 0.235 | 0.0016 / n/a / 0.002 | 0.0315 / 0.797 / 0.029 |
| hybrid | 0.0079 / 0.954 / 0.006 | 0.1059 / n/a / 0.116 | n/a / n/a / n/a | 0.1059 / n/a / 0.116 | 0.0135 / 0.954 / 0.013 | 0.0010 / n/a / 0.000 | 0.0034 / 0.954 / 0.002 |
| v2_broad | 0.0291 / 0.774 / 0.025 | 0.0003 / n/a / 0.000 | n/a / n/a / n/a | 0.0003 / n/a / 0.000 | 0.0255 / 0.774 / 0.021 | 0.0000 / n/a / 0.000 | 0.0048 / 0.774 / 0.003 |
| hybrid_broad | 0.0079 / 0.954 / 0.006 | 0.0004 / n/a / 0.000 | n/a / n/a / n/a | 0.0004 / n/a / 0.000 | 0.0069 / 0.954 / 0.005 | 0.0010 / n/a / 0.000 | 0.0021 / 0.954 / 0.001 |
| smooth | 0.0079 / 0.954 / 0.006 | 0.0001 / n/a / 0.000 | n/a / n/a / n/a | 0.0001 / n/a / 0.000 | 0.0069 / 0.954 / 0.005 | 0.0010 / n/a / 0.000 | 0.0021 / 0.954 / 0.001 |
| library | 0.0079 / 0.954 / 0.006 | 0.0001 / n/a / 0.000 | n/a / n/a / n/a | 0.0001 / n/a / 0.000 | 0.0069 / 0.954 / 0.005 | 0.0010 / n/a / 0.000 | 0.0021 / 0.954 / 0.001 |
| library_familiar | 0.0079 / 0.954 / 0.006 | 0.0056 / n/a / 0.000 | n/a / n/a / n/a | 0.0056 / n/a / 0.000 | 0.0073 / 0.954 / 0.005 | 0.0010 / n/a / 0.000 | 0.0022 / 0.954 / 0.001 |
| hybrid_broad_perfect | 0.0011 / 1.000 / 0.000 | 0.0003 / n/a / 0.000 | n/a / n/a / n/a | 0.0003 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| smooth_perfect | 0.0011 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | n/a / n/a / n/a | 0.0000 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| library_perfect | 0.0011 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | n/a / n/a / n/a | 0.0000 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | n/a / n/a / n/a | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## unfamiliar_pooled: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3943 / 0.789 / 0.416 | 0.2222 / 0.000 / 0.000 | n/a / n/a / n/a | 0.2222 / 0.000 / 0.000 | 0.3934 / 0.787 / 0.416 | 0.0137 / n/a / 0.015 | 0.0396 / 0.787 / 0.035 |
| hybrid | 0.0137 / 0.889 / 0.007 | 0.2222 / 0.000 / 0.000 | n/a / n/a / n/a | 0.2222 / 0.000 / 0.000 | 0.0158 / 0.885 / 0.007 | 0.0024 / n/a / 0.002 | 0.0041 / 0.885 / 0.002 |
| v2_broad | 0.0785 / 0.671 / 0.050 | 0.1631 / 0.178 / 0.020 | n/a / n/a / n/a | 0.1631 / 0.178 / 0.020 | 0.0790 / 0.669 / 0.049 | 0.0000 / n/a / 0.000 | 0.0078 / 0.669 / 0.003 |
| hybrid_broad | 0.0137 / 0.889 / 0.007 | 0.1631 / 0.178 / 0.020 | n/a / n/a / n/a | 0.1631 / 0.178 / 0.020 | 0.0152 / 0.886 / 0.007 | 0.0010 / n/a / 0.000 | 0.0026 / 0.886 / 0.000 |
| smooth | 0.0137 / 0.889 / 0.007 | 0.3327 / 0.951 / 0.550 | n/a / n/a / n/a | 0.3327 / 0.951 / 0.550 | 0.0170 / 0.889 / 0.019 | 0.0018 / n/a / 0.001 | 0.0037 / 0.889 / 0.002 |
| library | 0.0137 / 0.889 / 0.007 | 0.0822 / 0.500 / 0.000 | n/a / n/a / n/a | 0.0822 / 0.500 / 0.000 | 0.0144 / 0.887 / 0.007 | 0.0010 / n/a / 0.000 | 0.0025 / 0.887 / 0.000 |
| library_familiar | 0.0137 / 0.889 / 0.007 | 0.2158 / 0.000 / 0.000 | n/a / n/a / n/a | 0.2158 / 0.000 / 0.000 | 0.0158 / 0.885 / 0.007 | 0.0010 / n/a / 0.000 | 0.0028 / 0.885 / 0.000 |
| hybrid_broad_perfect | 0.0007 / 1.000 / 0.000 | 0.1631 / 0.178 / 0.020 | n/a / n/a / n/a | 0.1631 / 0.178 / 0.020 | 0.0023 / 0.997 / 0.000 | 0.0010 / n/a / 0.000 | 0.0013 / 0.997 / 0.000 |
| smooth_perfect | 0.0007 / 1.000 / 0.000 | 0.3725 / 1.000 / 0.621 | n/a / n/a / n/a | 0.3725 / 1.000 / 0.621 | 0.0045 / 1.000 / 0.014 | 0.0020 / n/a / 0.002 | 0.0026 / 1.000 / 0.003 |
| library_perfect | 0.0007 / 1.000 / 0.000 | 0.0832 / 0.500 / 0.000 | n/a / n/a / n/a | 0.0832 / 0.500 / 0.000 | 0.0015 / 0.998 / 0.000 | 0.0010 / n/a / 0.000 | 0.0011 / 0.998 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## shape_unfamiliar: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.5416 / 0.912 / 0.620 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.5416 / 0.912 / 0.620 | 0.0230 / n/a / 0.024 | 0.0600 / 0.912 / 0.062 |
| hybrid | 0.0147 / 0.820 / 0.009 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0147 / 0.820 / 0.009 | 0.0039 / n/a / 0.003 | 0.0051 / 0.820 / 0.004 |
| v2_broad | 0.0596 / 0.590 / 0.028 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0596 / 0.590 / 0.028 | 0.0000 / n/a / 0.000 | 0.0063 / 0.590 / 0.003 |
| hybrid_broad | 0.0147 / 0.820 / 0.009 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0147 / 0.820 / 0.009 | 0.0010 / n/a / 0.000 | 0.0024 / 0.820 / 0.001 |
| smooth | 0.0147 / 0.820 / 0.009 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0147 / 0.820 / 0.009 | 0.0010 / n/a / 0.000 | 0.0024 / 0.820 / 0.001 |
| library | 0.0147 / 0.820 / 0.009 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0147 / 0.820 / 0.009 | 0.0010 / n/a / 0.000 | 0.0024 / 0.820 / 0.001 |
| library_familiar | 0.0147 / 0.820 / 0.009 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0147 / 0.820 / 0.009 | 0.0011 / n/a / 0.000 | 0.0025 / 0.820 / 0.001 |
| hybrid_broad_perfect | 0.0007 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0007 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| smooth_perfect | 0.0007 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0007 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| library_perfect | 0.0007 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0007 / 1.000 / 0.000 | 0.0010 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | n/a / n/a / n/a | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## size_or_motion: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2471 / 0.666 / 0.213 | 0.2222 / 0.000 / 0.000 | n/a / n/a / n/a | 0.2222 / 0.000 / 0.000 | 0.2452 / 0.662 / 0.213 | 0.0044 / n/a / 0.005 | 0.0192 / 0.662 / 0.009 |
| hybrid | 0.0128 / 0.958 / 0.005 | 0.2222 / 0.000 / 0.000 | n/a / n/a / n/a | 0.2222 / 0.000 / 0.000 | 0.0170 / 0.950 / 0.005 | 0.0010 / n/a / 0.000 | 0.0031 / 0.950 / 0.000 |
| v2_broad | 0.0974 / 0.752 / 0.071 | 0.1631 / 0.178 / 0.020 | n/a / n/a / n/a | 0.1631 / 0.178 / 0.020 | 0.0984 / 0.748 / 0.069 | 0.0001 / n/a / 0.000 | 0.0093 / 0.748 / 0.003 |
| hybrid_broad | 0.0128 / 0.958 / 0.005 | 0.1631 / 0.178 / 0.020 | n/a / n/a / n/a | 0.1631 / 0.178 / 0.020 | 0.0158 / 0.952 / 0.006 | 0.0010 / n/a / 0.000 | 0.0029 / 0.952 / 0.000 |
| smooth | 0.0128 / 0.958 / 0.005 | 0.3327 / 0.951 / 0.550 | n/a / n/a / n/a | 0.3327 / 0.951 / 0.550 | 0.0193 / 0.957 / 0.030 | 0.0027 / n/a / 0.002 | 0.0049 / 0.957 / 0.004 |
| library | 0.0128 / 0.958 / 0.005 | 0.0822 / 0.500 / 0.000 | n/a / n/a / n/a | 0.0822 / 0.500 / 0.000 | 0.0141 / 0.954 / 0.005 | 0.0010 / n/a / 0.000 | 0.0026 / 0.954 / 0.000 |
| library_familiar | 0.0128 / 0.958 / 0.005 | 0.2158 / 0.000 / 0.000 | n/a / n/a / n/a | 0.2158 / 0.000 / 0.000 | 0.0169 / 0.950 / 0.005 | 0.0010 / n/a / 0.000 | 0.0031 / 0.950 / 0.000 |
| hybrid_broad_perfect | 0.0006 / 1.000 / 0.000 | 0.1631 / 0.178 / 0.020 | n/a / n/a / n/a | 0.1631 / 0.178 / 0.020 | 0.0040 / 0.994 / 0.001 | 0.0010 / n/a / 0.000 | 0.0016 / 0.994 / 0.000 |
| smooth_perfect | 0.0006 / 1.000 / 0.000 | 0.3725 / 1.000 / 0.621 | n/a / n/a / n/a | 0.3725 / 1.000 / 0.621 | 0.0083 / 1.000 / 0.028 | 0.0031 / n/a / 0.003 | 0.0042 / 1.000 / 0.005 |
| library_perfect | 0.0006 / 1.000 / 0.000 | 0.0832 / 0.500 / 0.000 | n/a / n/a / n/a | 0.0832 / 0.500 / 0.000 | 0.0023 / 0.997 / 0.000 | 0.0010 / n/a / 0.000 | 0.0013 / 0.997 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## held_out_compositions: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2379 / 0.797 / 0.251 | 0.1108 / n/a / 0.121 | n/a / n/a / n/a | 0.1108 / n/a / 0.121 | 0.2265 / 0.797 / 0.235 | 0.0016 / n/a / 0.002 | 0.0315 / 0.797 / 0.029 |
| hybrid | 0.0079 / 0.954 / 0.006 | 0.1059 / n/a / 0.116 | n/a / n/a / n/a | 0.1059 / n/a / 0.116 | 0.0135 / 0.954 / 0.013 | 0.0010 / n/a / 0.000 | 0.0034 / 0.954 / 0.002 |
| v2_broad | 0.0291 / 0.774 / 0.025 | 0.0003 / n/a / 0.000 | n/a / n/a / n/a | 0.0003 / n/a / 0.000 | 0.0255 / 0.774 / 0.021 | 0.0000 / n/a / 0.000 | 0.0048 / 0.774 / 0.003 |
| hybrid_broad | 0.0079 / 0.954 / 0.006 | 0.0004 / n/a / 0.000 | n/a / n/a / n/a | 0.0004 / n/a / 0.000 | 0.0069 / 0.954 / 0.005 | 0.0010 / n/a / 0.000 | 0.0021 / 0.954 / 0.001 |
| smooth | 0.0079 / 0.954 / 0.006 | 0.0001 / n/a / 0.000 | n/a / n/a / n/a | 0.0001 / n/a / 0.000 | 0.0069 / 0.954 / 0.005 | 0.0010 / n/a / 0.000 | 0.0021 / 0.954 / 0.001 |
| library | 0.0079 / 0.954 / 0.006 | 0.0001 / n/a / 0.000 | n/a / n/a / n/a | 0.0001 / n/a / 0.000 | 0.0069 / 0.954 / 0.005 | 0.0010 / n/a / 0.000 | 0.0021 / 0.954 / 0.001 |
| library_familiar | 0.0079 / 0.954 / 0.006 | 0.0056 / n/a / 0.000 | n/a / n/a / n/a | 0.0056 / n/a / 0.000 | 0.0073 / 0.954 / 0.005 | 0.0010 / n/a / 0.000 | 0.0022 / 0.954 / 0.001 |
| hybrid_broad_perfect | 0.0011 / 1.000 / 0.000 | 0.0003 / n/a / 0.000 | n/a / n/a / n/a | 0.0003 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| smooth_perfect | 0.0011 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | n/a / n/a / n/a | 0.0000 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| library_perfect | 0.0011 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | n/a / n/a / n/a | 0.0000 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 | 0.0009 / n/a / 0.000 | 0.0010 / 1.000 / 0.000 |
| family_oracle | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | n/a / n/a / n/a | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## Diagnostics (means over scenes and shapes)

| family | condition | answered_by_prior_est | answered_by_prior_perfect | answer_frames_est | answer_frames_perfect | relaxed_library_frames_est | relaxed_library_frames_perfect | exact_offset_est |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| familiar | clean | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| familiar | low | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| familiar | high | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 0.896 |
| polygons | clean | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| polygons | low | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| polygons | high | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 0.896 |
| scale_10 | clean | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| scale_10 | low | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| scale_10 | high | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 0.917 |
| scale_20 | clean | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| scale_20 | low | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| scale_20 | high | 1.000 | 1.000 | 1.000 | 1.000 | 0.146 | 0.000 | 0.708 |
| geometry | clean | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| geometry | low | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| geometry | high | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 0.917 |
| motion | clean | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| motion | low | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| motion | high | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 0.917 |
| combined | clean | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| combined | low | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| combined | high | n/a | n/a | 1.000 | 1.000 | 0.000 | 0.000 | 0.896 |
| compositions | clean | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| compositions | low | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| compositions | high | 0.958 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.875 |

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
  "median": 0.8416512059369202,
  "q10": 0.8223376623376624,
  "q90": 0.8750493745885451,
  "min": 0.8163265306122449,
  "shapes": 4
 }
}
```

## Calibration (held-out grammar validation episodes only)

| predictor | temperature | isotonic bins | validation Brier | base-rate Brier | answered pixels |
|---|---:|---:|---:|---:|---:|
| smooth | — | 513 | 0.0185 | 0.0296 | 104975 |
| library | 4.0 | 113 | 0.0163 | 0.0296 | 104975 |
| library_familiar | 128.0 | 81 | 0.0169 | 0.0296 | 104975 |
| smooth_perfect | — | 341 | 0.0254 | 0.0499 | 116040 |
| library_perfect | 4.0 | 127 | 0.0219 | 0.0499 | 116040 |

Device: mps. Protected files verified unchanged: 0.
