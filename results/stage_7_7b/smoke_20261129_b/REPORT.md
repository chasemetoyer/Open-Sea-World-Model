# Stage 7.7B executed report — generic structural completion of unfamiliar objects

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7b/README.md`. 2 scenes × 7 families × 2 shapes × 3 conditions, v2 renderer, seed 799801. Every row except the oracle averages three network seeds; *_perfect and family_oracle are privileged. Primary metric: plain Brier; primary region: the whole hidden strip.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_smooth_beats_network**: supported
- **R2_convex_beats_network**: null
- **R3_smoothness_beyond_proximity**: null
- **R3m_smoothness_beyond_proximity_completion**: supported
- **R4_closure_beyond_proximity**: supported
- **R4m_closure_beyond_proximity_completion**: supported
- **R5_how_much_memory_and_smooth_solve**: less_than_half
- **R5_how_much_memory_and_convex_solve**: unresolved

## Ratio estimands (ratio of sums; joint scene bootstrap)

| estimand | families | estimate | 95% interval | denominator interval | meaning |
|---|---|---:|---|---|---|
| share_memory | unfamiliar_pooled | 0.000 | [0.000, 0.000] | [0.0, 17417.5] | replication of 7.7A: share of the network's box hidden-region excess over the family oracle in the memory category (2) |
| share_predictive | unfamiliar_pooled | 1.000 | [1.000, 1.000] | [0.0, 17417.5] | replication: share in category 3 |
| share_never_seen | unfamiliar_pooled | 0.000 | [0.000, 0.000] | [0.0, 17417.5] | replication: share in category 4 |
| removed_hidden_hybrid | unfamiliar_pooled | 0.000 | [0.000, 0.000] | [0.0, 17417.5] | replication of the 7.7A headline (box categories 2-4, memory + network) |
| removed_strip_hybrid | unfamiliar_pooled | -0.039 | [-1.509, -0.023] | [228.5, 21891.2] | fraction of the network's whole-strip excess over the oracle removed by hybrid (proper region: defined by the validity mask only) |
| removed_strip_near | unfamiliar_pooled | 0.433 | [-2.865, 0.467] | [228.5, 21891.2] | fraction of the network's whole-strip excess over the oracle removed by near (proper region: defined by the validity mask only) |
| removed_strip_smooth | unfamiliar_pooled | 0.362 | [-0.531, 0.371] | [228.5, 21891.2] | CO-HEADLINE: fraction of the network's whole-strip excess over the oracle removed by smooth (proper region: defined by the validity mask only) |
| removed_strip_convex | unfamiliar_pooled | 0.477 | [-1.855, 0.501] | [228.5, 21891.2] | CO-HEADLINE: fraction of the network's whole-strip excess over the oracle removed by convex (proper region: defined by the validity mask only) |
| removed_completion_near | unfamiliar_pooled | 0.443 | [-177612439.348, 0.450] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by near (box region, selected with the true position) |
| removed_completion_smooth | unfamiliar_pooled | 0.535 | [-160006.265, 0.535] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by smooth (box region, selected with the true position) |
| removed_completion_convex | unfamiliar_pooled | 0.445 | [-140291374.991, 0.451] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by convex (box region, selected with the true position) |
| removed_completion_near_perfect | unfamiliar_pooled | 0.410 | [-214686384.101, 0.419] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by near_perfect (box region, selected with the true position) |
| removed_completion_smooth_perfect | unfamiliar_pooled | 0.409 | [-1364.892, 0.409] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by smooth_perfect (box region, selected with the true position) |
| removed_completion_convex_perfect | unfamiliar_pooled | 0.442 | [-139380057.238, 0.447] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by convex_perfect (box region, selected with the true position) |
| removed_hidden_smooth | unfamiliar_pooled | 0.535 | [-160006.265, 0.535] | [0.0, 17417.5] | box categories 2-4 removed by smooth (comparable with the 7.7A headline) |
| removed_hidden_convex | unfamiliar_pooled | 0.445 | [-140291374.991, 0.451] | [0.0, 17417.5] | box categories 2-4 removed by convex (comparable with the 7.7A headline) |
| removed_strip_smooth_shape_unfamiliar | shape_unfamiliar | 0.757 | [0.235, 0.765] | [228.5, 15944.8] | strip ratio for smooth, shape_unfamiliar families |
| removed_strip_smooth_size_or_motion | size_or_motion | -0.714 | [-859397.660, -0.685] | [0.0, 5946.4] | strip ratio for smooth, size_or_motion families |
| removed_strip_convex_shape_unfamiliar | shape_unfamiliar | 0.786 | [-0.085, 0.798] | [228.5, 15944.8] | strip ratio for convex, shape_unfamiliar families |
| removed_strip_convex_size_or_motion | size_or_motion | -0.363 | [-1985426.088, -0.295] | [0.0, 5946.4] | strip ratio for convex, size_or_motion families |
| removed_completion_smooth_shape_unfamiliar | shape_unfamiliar | 0.756 | not estimable | [0.0, 12737.3] | completion ratio for smooth, shape_unfamiliar families |
| removed_completion_smooth_size_or_motion | size_or_motion | -0.068 | [-160006.265, -0.068] | [0.0, 4680.2] | completion ratio for smooth, size_or_motion families |
| removed_completion_convex_shape_unfamiliar | shape_unfamiliar | 0.797 | not estimable | [0.0, 12737.3] | completion ratio for convex, shape_unfamiliar families |
| removed_completion_convex_size_or_motion | size_or_motion | -0.510 | [-140291374.991, -0.490] | [0.0, 4680.2] | completion ratio for convex, size_or_motion families |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | metric | condition | result | scenes |
|---|---|---|---|---|---|---|---|---:|
| P1_smooth_vs_network | primary (practical): negative = the smoothness prior beats the learned network where memory is silent | smooth − hybrid | unfamiliar_pooled | strip | brier | all | -0.00522 [-0.00976, -0.00067] | 2 |
| P2_convex_vs_network | primary (practical): negative = the closure prior beats the learned network where memory is silent | convex − hybrid | unfamiliar_pooled | strip | brier | all | -0.00637 [-0.01298, +0.00024] | 2 |
| P3_smooth_vs_near | primary (structure): negative = smoothness adds to proximity | smooth − near | unfamiliar_pooled | strip | brier | all | +0.00038 [-0.00161, +0.00237] | 2 |
| P4_convex_vs_near | primary (structure): negative = closure adds to proximity | convex − near | unfamiliar_pooled | strip | brier | all | -0.00077 [-0.00085, -0.00070] | 2 |
| P3_completion | structure, mechanism (categories 3+4) | smooth − near | unfamiliar_pooled | completion | brier | all | -0.22560 [-0.41801, -0.03320] | 2 |
| P4_completion | structure, mechanism (categories 3+4) | convex − near | unfamiliar_pooled | completion | brier | all | -0.04447 [-0.08791, -0.00102] | 2 |
| P1_completion | mechanism | smooth − hybrid | unfamiliar_pooled | completion | brier | all | -0.10712 [-0.21462, +0.00038] | 2 |
| P1_predictive | mechanism | smooth − hybrid | unfamiliar_pooled | predictive | brier | all | -0.10712 [-0.21462, +0.00038] | 2 |
| P1_never_seen | mechanism | smooth − hybrid | unfamiliar_pooled | never_seen | brier | all | undefined | 0 |
| P1_far | mechanism | smooth − hybrid | unfamiliar_pooled | far | brier | all | +0.00009 [-0.00067, +0.00086] | 2 |
| P2_completion | mechanism | convex − hybrid | unfamiliar_pooled | completion | brier | all | +0.07401 [-0.18244, +0.33047] | 2 |
| P2_predictive | mechanism | convex − hybrid | unfamiliar_pooled | predictive | brier | all | +0.07401 [-0.18244, +0.33047] | 2 |
| P2_never_seen | mechanism | convex − hybrid | unfamiliar_pooled | never_seen | brier | all | undefined | 0 |
| P2_far | mechanism | convex − hybrid | unfamiliar_pooled | far | brier | all | -0.00218 [-0.00431, -0.00005] | 2 |
| P1_completion_balanced | co-reported (balanced Brier; improper, for comparability with Stage 7.7A) | smooth − hybrid | unfamiliar_pooled | completion | balanced_brier | all | -0.06362 [-0.06362, -0.06362] | 1 |
| P2_completion_balanced | co-reported (balanced Brier; improper, for comparability with Stage 7.7A) | convex − hybrid | unfamiliar_pooled | completion | balanced_brier | all | -0.01606 [-0.01606, -0.01606] | 1 |
| N1_near_vs_network | reference: proximity alone vs the learned network | near − hybrid | unfamiliar_pooled | strip | brier | all | -0.00560 [-0.01213, +0.00093] | 2 |
| N1_completion | reference, mechanism | near − hybrid | unfamiliar_pooled | completion | brier | all | +0.11848 [-0.18142, +0.41839] | 2 |
| S1_smooth_vs_convex | secondary | smooth − convex | unfamiliar_pooled | strip | brier | all | +0.00115 [-0.00091, +0.00322] | 2 |
| S1_completion | secondary, mechanism | smooth − convex | unfamiliar_pooled | completion | brier | all | -0.18114 [-0.33009, -0.03218] | 2 |
| P1_shape_unfamiliar | secondary (family group) | smooth − hybrid | shape_unfamiliar | strip | brier | all | -0.01476 [-0.02815, -0.00136] | 2 |
| P2_shape_unfamiliar | secondary (family group) | convex − hybrid | shape_unfamiliar | strip | brier | all | -0.01514 [-0.02935, -0.00092] | 2 |
| P3_shape_unfamiliar | secondary (family group) | smooth − near | shape_unfamiliar | strip | brier | all | -0.00016 [-0.00019, -0.00013] | 2 |
| P4_shape_unfamiliar | secondary (family group) | convex − near | shape_unfamiliar | strip | brier | all | -0.00054 [-0.00133, +0.00026] | 2 |
| P1_size_or_motion | secondary (family group) | smooth − hybrid | size_or_motion | strip | brier | all | +0.00433 [+0.00002, +0.00864] | 2 |
| P2_size_or_motion | secondary (family group) | convex − hybrid | size_or_motion | strip | brier | all | +0.00240 [+0.00140, +0.00340] | 2 |
| P3_size_or_motion | secondary (family group) | smooth − near | size_or_motion | strip | brier | all | +0.00092 [-0.00303, +0.00487] | 2 |
| P4_size_or_motion | secondary (family group) | convex − near | size_or_motion | strip | brier | all | -0.00101 [-0.00165, -0.00036] | 2 |
| P1_familiar | secondary (per family) | smooth − hybrid | familiar | strip | brier | all | +0.00934 [+0.00002, +0.01866] | 2 |
| P1_polygons | secondary (per family) | smooth − hybrid | polygons | strip | brier | all | -0.00738 [-0.01479, +0.00002] | 2 |
| P1_scale_10 | secondary (per family) | smooth − hybrid | scale_10 | strip | brier | all | -0.00447 [-0.00895, +0.00002] | 2 |
| P1_scale_20 | secondary (per family) | smooth − hybrid | scale_20 | strip | brier | all | +0.00408 [+0.00002, +0.00815] | 2 |
| P1_geometry | secondary (per family) | smooth − hybrid | geometry | strip | brier | all | -0.01503 [-0.02781, -0.00226] | 2 |
| P1_motion | secondary (per family) | smooth − hybrid | motion | strip | brier | all | +0.01336 [+0.00001, +0.02672] | 2 |
| P1_combined | secondary (per family) | smooth − hybrid | combined | strip | brier | all | -0.02186 [-0.04187, -0.00185] | 2 |
| P2_familiar | secondary (per family) | convex − hybrid | familiar | strip | brier | all | +0.00798 [+0.00054, +0.01542] | 2 |
| P2_polygons | secondary (per family) | convex − hybrid | polygons | strip | brier | all | -0.00763 [-0.01581, +0.00054] | 2 |
| P2_scale_10 | secondary (per family) | convex − hybrid | scale_10 | strip | brier | all | -0.00469 [-0.00992, +0.00054] | 2 |
| P2_scale_20 | secondary (per family) | convex − hybrid | scale_20 | strip | brier | all | +0.00112 [-0.00113, +0.00337] | 2 |
| P2_geometry | secondary (per family) | convex − hybrid | geometry | strip | brier | all | -0.01549 [-0.02925, -0.00173] | 2 |
| P2_motion | secondary (per family) | convex − hybrid | motion | strip | brier | all | +0.01077 [+0.00028, +0.02125] | 2 |
| P2_combined | secondary (per family) | convex − hybrid | combined | strip | brier | all | -0.02229 [-0.04300, -0.00158] | 2 |
| P1_clean | secondary (clean water) | smooth − hybrid | unfamiliar_pooled | strip | brier | clean | -0.00472 [-0.00877, -0.00066] | 2 |
| P2_clean | secondary (clean water) | convex − hybrid | unfamiliar_pooled | strip | brier | clean | -0.00649 [-0.01325, +0.00027] | 2 |
| P1_high | secondary (high water) | smooth − hybrid | unfamiliar_pooled | strip | brier | high | -0.00610 [-0.01154, -0.00066] | 2 |
| P2_high | secondary (high water) | convex − hybrid | unfamiliar_pooled | strip | brier | high | -0.00600 [-0.01221, +0.00021] | 2 |
| C1_smooth_perfect_vs_network | ceiling (privileged evidence) | smooth_perfect − hybrid_perfect | unfamiliar_pooled | strip | brier | all | -0.00287 [-0.00505, -0.00069] | 2 |
| C2_convex_perfect_vs_network | ceiling (privileged evidence) | convex_perfect − hybrid_perfect | unfamiliar_pooled | strip | brier | all | -0.00629 [-0.01294, +0.00036] | 2 |
| C3_smooth_perfect_vs_near_perfect | ceiling, structure | smooth_perfect − near_perfect | unfamiliar_pooled | strip | brier | all | +0.00192 [-0.00217, +0.00602] | 2 |
| C4_convex_perfect_vs_near_perfect | ceiling, structure | convex_perfect − near_perfect | unfamiliar_pooled | strip | brier | all | -0.00150 [-0.00187, -0.00112] | 2 |
| C1_completion | ceiling, mechanism | smooth_perfect − hybrid_perfect | unfamiliar_pooled | completion | brier | all | -0.08544 [-0.17089, +0.00000] | 2 |
| C2_completion | ceiling, mechanism | convex_perfect − hybrid_perfect | unfamiliar_pooled | completion | brier | all | +0.07396 [-0.18040, +0.32832] | 2 |
| E1_smooth_evidence_cost | cost of estimated evidence (perception + alignment); positive = estimated evidence costs accuracy | smooth − smooth_perfect | unfamiliar_pooled | completion | brier | all | -0.02168 [-0.04374, +0.00037] | 2 |
| E2_convex_evidence_cost | cost of estimated evidence | convex − convex_perfect | unfamiliar_pooled | completion | brier | all | +0.00005 [-0.00205, +0.00215] | 2 |

## familiar: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | 0.0007 / 0.999 / 0.001 | 0.0000 / n/a / 0.000 | 0.0000 / 0.999 / 0.000 |
| hybrid | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | 0.0007 / 0.999 / 0.001 | 0.0008 / n/a / 0.000 | 0.0008 / 0.999 / 0.000 |
| near | n/a / n/a / n/a | 0.2861 / 0.469 / 0.292 | n/a / n/a / n/a | 0.2861 / 0.469 / 0.292 | 0.2861 / 0.469 / 0.292 | 0.0023 / n/a / 0.002 | 0.0089 / 0.469 / 0.005 |
| smooth | n/a / n/a / n/a | 0.2020 / 0.927 / 0.550 | n/a / n/a / n/a | 0.2020 / 0.927 / 0.550 | 0.2020 / 0.927 / 0.550 | 0.0057 / n/a / 0.007 | 0.0101 / 0.927 / 0.013 |
| convex | n/a / n/a / n/a | 0.3139 / 0.324 / 0.125 | n/a / n/a / n/a | 0.3139 / 0.324 / 0.125 | 0.3139 / 0.324 / 0.125 | 0.0015 / n/a / 0.000 | 0.0088 / 0.324 / 0.002 |
| hybrid_perfect | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | 0.0007 / 0.999 / 0.001 | 0.0008 / n/a / 0.000 | 0.0008 / 0.999 / 0.000 |
| near_perfect | n/a / n/a / n/a | 0.2846 / 0.471 / 0.295 | n/a / n/a / n/a | 0.2846 / 0.471 / 0.295 | 0.2846 / 0.471 / 0.295 | 0.0028 / n/a / 0.002 | 0.0093 / 0.471 / 0.005 |
| smooth_perfect | n/a / n/a / n/a | 0.2656 / 0.988 / 0.760 | n/a / n/a / n/a | 0.2656 / 0.988 / 0.760 | 0.2656 / 0.988 / 0.760 | 0.0079 / n/a / 0.009 | 0.0138 / 0.988 / 0.018 |
| convex_perfect | n/a / n/a / n/a | 0.3140 / 0.326 / 0.143 | n/a / n/a / n/a | 0.3140 / 0.326 / 0.143 | 0.3140 / 0.326 / 0.143 | 0.0016 / n/a / 0.000 | 0.0089 / 0.326 / 0.002 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## polygons: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | 0.4244 / 0.825 / 0.490 | 0.0010 / n/a / 0.001 | 0.0108 / 0.825 / 0.011 |
| hybrid | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | 0.4244 / 0.825 / 0.490 | 0.0018 / n/a / 0.001 | 0.0116 / 0.825 / 0.011 |
| near | n/a / n/a / n/a | 0.1355 / 0.551 / 0.160 | n/a / n/a / n/a | 0.1355 / 0.551 / 0.160 | 0.1355 / 0.551 / 0.160 | 0.0011 / n/a / 0.000 | 0.0042 / 0.551 / 0.003 |
| smooth | n/a / n/a / n/a | 0.1276 / 0.470 / 0.096 | n/a / n/a / n/a | 0.1276 / 0.470 / 0.096 | 0.1276 / 0.470 / 0.096 | 0.0013 / n/a / 0.000 | 0.0042 / 0.470 / 0.002 |
| convex | n/a / n/a / n/a | 0.1137 / 0.366 / 0.049 | n/a / n/a / n/a | 0.1137 / 0.366 / 0.049 | 0.1137 / 0.366 / 0.049 | 0.0014 / n/a / 0.000 | 0.0040 / 0.366 / 0.001 |
| hybrid_perfect | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | 0.4244 / 0.825 / 0.490 | 0.0018 / n/a / 0.001 | 0.0116 / 0.825 / 0.011 |
| near_perfect | n/a / n/a / n/a | 0.1436 / 0.589 / 0.167 | n/a / n/a / n/a | 0.1436 / 0.589 / 0.167 | 0.1436 / 0.589 / 0.167 | 0.0012 / n/a / 0.000 | 0.0045 / 0.589 / 0.003 |
| smooth_perfect | n/a / n/a / n/a | 0.1464 / 0.590 / 0.195 | n/a / n/a / n/a | 0.1464 / 0.590 / 0.195 | 0.1464 / 0.590 / 0.195 | 0.0016 / n/a / 0.001 | 0.0050 / 0.590 / 0.005 |
| convex_perfect | n/a / n/a / n/a | 0.1095 / 0.394 / 0.055 | n/a / n/a / n/a | 0.1095 / 0.394 / 0.055 | 0.1095 / 0.394 / 0.055 | 0.0015 / n/a / 0.000 | 0.0040 / 0.394 / 0.001 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## scale_10: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | 0.3700 / 0.996 / 0.670 | 0.0044 / n/a / 0.005 | 0.0098 / 0.996 / 0.010 |
| hybrid | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | 0.3700 / 0.996 / 0.670 | 0.0052 / n/a / 0.005 | 0.0106 / 0.996 / 0.010 |
| near | n/a / n/a / n/a | 0.2713 / 0.617 / 0.375 | n/a / n/a / n/a | 0.2713 / 0.617 / 0.375 | 0.2713 / 0.617 / 0.375 | 0.0021 / n/a / 0.002 | 0.0061 / 0.617 / 0.005 |
| smooth | n/a / n/a / n/a | 0.1972 / 0.807 / 0.329 | n/a / n/a / n/a | 0.1972 / 0.807 / 0.329 | 0.1972 / 0.807 / 0.329 | 0.0032 / n/a / 0.003 | 0.0061 / 0.807 / 0.006 |
| convex | n/a / n/a / n/a | 0.2831 / 0.462 / 0.245 | n/a / n/a / n/a | 0.2831 / 0.462 / 0.245 | 0.2831 / 0.462 / 0.245 | 0.0017 / n/a / 0.000 | 0.0059 / 0.462 / 0.002 |
| hybrid_perfect | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | 0.3700 / 0.996 / 0.670 | 0.0052 / n/a / 0.005 | 0.0105 / 0.996 / 0.010 |
| near_perfect | n/a / n/a / n/a | 0.2821 / 0.504 / 0.322 | n/a / n/a / n/a | 0.2821 / 0.504 / 0.322 | 0.2821 / 0.504 / 0.322 | 0.0023 / n/a / 0.001 | 0.0064 / 0.504 / 0.004 |
| smooth_perfect | n/a / n/a / n/a | 0.2094 / 0.837 / 0.464 | n/a / n/a / n/a | 0.2094 / 0.837 / 0.464 | 0.2094 / 0.837 / 0.464 | 0.0045 / n/a / 0.005 | 0.0075 / 0.837 / 0.009 |
| convex_perfect | n/a / n/a / n/a | 0.2948 / 0.333 / 0.197 | n/a / n/a / n/a | 0.2948 / 0.333 / 0.197 | 0.2948 / 0.333 / 0.197 | 0.0016 / n/a / 0.000 | 0.0060 / 0.333 / 0.002 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## scale_20: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | 0.1770 / 0.316 / 0.000 | 0.0000 / n/a / 0.000 | 0.0104 / 0.316 / 0.000 |
| hybrid | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | 0.1770 / 0.316 / 0.000 | 0.0008 / n/a / 0.000 | 0.0111 / 0.316 / 0.000 |
| near | n/a / n/a / n/a | 0.3534 / 0.474 / 0.568 | n/a / n/a / n/a | 0.3534 / 0.474 / 0.568 | 0.3534 / 0.474 / 0.568 | 0.0053 / n/a / 0.007 | 0.0148 / 0.474 / 0.013 |
| smooth | n/a / n/a / n/a | 0.1190 / 0.989 / 0.351 | n/a / n/a / n/a | 0.1190 / 0.989 / 0.351 | 0.1190 / 0.989 / 0.351 | 0.0088 / n/a / 0.010 | 0.0152 / 0.989 / 0.020 |
| convex | n/a / n/a / n/a | 0.3243 / 0.333 / 0.419 | n/a / n/a / n/a | 0.3243 / 0.333 / 0.419 | 0.3243 / 0.333 / 0.419 | 0.0021 / n/a / 0.000 | 0.0123 / 0.333 / 0.004 |
| hybrid_perfect | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | 0.1770 / 0.316 / 0.000 | 0.0008 / n/a / 0.000 | 0.0111 / 0.316 / 0.000 |
| near_perfect | n/a / n/a / n/a | 0.3954 / 0.474 / 0.568 | n/a / n/a / n/a | 0.3954 / 0.474 / 0.568 | 0.3954 / 0.474 / 0.568 | 0.0070 / n/a / 0.007 | 0.0165 / 0.474 / 0.013 |
| smooth_perfect | n/a / n/a / n/a | 0.1535 / 1.000 / 0.408 | n/a / n/a / n/a | 0.1535 / 1.000 / 0.408 | 0.1535 / 1.000 / 0.408 | 0.0114 / n/a / 0.013 | 0.0197 / 1.000 / 0.024 |
| convex_perfect | n/a / n/a / n/a | 0.3234 / 0.334 / 0.443 | n/a / n/a / n/a | 0.3234 / 0.334 / 0.443 | 0.3234 / 0.334 / 0.443 | 0.0023 / n/a / 0.000 | 0.0124 / 0.334 / 0.004 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## geometry: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | 0.5883 / 0.838 / 0.667 | 0.0055 / n/a / 0.006 | 0.0189 / 0.838 / 0.019 |
| hybrid | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | 0.5883 / 0.838 / 0.667 | 0.0063 / n/a / 0.006 | 0.0197 / 0.838 / 0.019 |
| near | n/a / n/a / n/a | 0.1405 / 0.614 / 0.204 | n/a / n/a / n/a | 0.1405 / 0.614 / 0.204 | 0.1405 / 0.614 / 0.204 | 0.0014 / n/a / 0.000 | 0.0046 / 0.614 / 0.004 |
| smooth | n/a / n/a / n/a | 0.1502 / 0.485 / 0.162 | n/a / n/a / n/a | 0.1502 / 0.485 / 0.162 | 0.1502 / 0.485 / 0.162 | 0.0012 / n/a / 0.000 | 0.0047 / 0.485 / 0.003 |
| convex | n/a / n/a / n/a | 0.1162 / 0.438 / 0.111 | n/a / n/a / n/a | 0.1162 / 0.438 / 0.111 | 0.1162 / 0.438 / 0.111 | 0.0016 / n/a / 0.000 | 0.0042 / 0.438 / 0.002 |
| hybrid_perfect | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | 0.5883 / 0.838 / 0.667 | 0.0063 / n/a / 0.006 | 0.0197 / 0.838 / 0.019 |
| near_perfect | n/a / n/a / n/a | 0.1683 / 0.589 / 0.208 | n/a / n/a / n/a | 0.1683 / 0.589 / 0.208 | 0.1683 / 0.589 / 0.208 | 0.0015 / n/a / 0.000 | 0.0053 / 0.589 / 0.005 |
| smooth_perfect | n/a / n/a / n/a | 0.2035 / 0.645 / 0.239 | n/a / n/a / n/a | 0.2035 / 0.645 / 0.239 | 0.2035 / 0.645 / 0.239 | 0.0011 / n/a / 0.000 | 0.0058 / 0.645 / 0.005 |
| convex_perfect | n/a / n/a / n/a | 0.1177 / 0.426 / 0.110 | n/a / n/a / n/a | 0.1177 / 0.426 / 0.110 | 0.1177 / 0.426 / 0.110 | 0.0015 / n/a / 0.000 | 0.0042 / 0.426 / 0.002 |
| family_oracle | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | 0.0001 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## motion: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | 0.0005 / 0.999 / 0.001 | 0.0000 / n/a / 0.000 | 0.0000 / 0.999 / 0.000 |
| hybrid | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | 0.0005 / 0.999 / 0.001 | 0.0009 / n/a / 0.000 | 0.0009 / 0.999 / 0.000 |
| near | n/a / n/a / n/a | 0.2846 / 0.484 / 0.294 | n/a / n/a / n/a | 0.2846 / 0.484 / 0.294 | 0.2846 / 0.484 / 0.294 | 0.0028 / n/a / 0.003 | 0.0119 / 0.484 / 0.007 |
| smooth | n/a / n/a / n/a | 0.2179 / 0.935 / 0.580 | n/a / n/a / n/a | 0.2179 / 0.935 / 0.580 | 0.2179 / 0.935 / 0.580 | 0.0076 / n/a / 0.009 | 0.0142 / 0.935 / 0.019 |
| convex | n/a / n/a / n/a | 0.3118 / 0.339 / 0.145 | n/a / n/a / n/a | 0.3118 / 0.339 / 0.145 | 0.3118 / 0.339 / 0.145 | 0.0016 / n/a / 0.000 | 0.0116 / 0.339 / 0.002 |
| hybrid_perfect | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | 0.0005 / 0.999 / 0.001 | 0.0009 / n/a / 0.000 | 0.0009 / 0.999 / 0.000 |
| near_perfect | n/a / n/a / n/a | 0.2850 / 0.486 / 0.298 | n/a / n/a / n/a | 0.2850 / 0.486 / 0.298 | 0.2850 / 0.486 / 0.298 | 0.0036 / n/a / 0.003 | 0.0126 / 0.486 / 0.008 |
| smooth_perfect | n/a / n/a / n/a | 0.2884 / 0.991 / 0.779 | n/a / n/a / n/a | 0.2884 / 0.991 / 0.779 | 0.2884 / 0.991 / 0.779 | 0.0105 / n/a / 0.011 | 0.0192 / 0.991 / 0.024 |
| convex_perfect | n/a / n/a / n/a | 0.3122 / 0.344 / 0.165 | n/a / n/a / n/a | 0.3122 / 0.344 / 0.165 | 0.3122 / 0.344 / 0.165 | 0.0017 / n/a / 0.000 | 0.0118 / 0.344 / 0.003 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## combined: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | 0.6069 / 0.826 / 0.681 | 0.0071 / n/a / 0.007 | 0.0264 / 0.826 / 0.027 |
| hybrid | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | 0.6069 / 0.826 / 0.681 | 0.0080 / n/a / 0.007 | 0.0272 / 0.826 / 0.027 |
| near | n/a / n/a / n/a | 0.1354 / 0.628 / 0.207 | n/a / n/a / n/a | 0.1354 / 0.628 / 0.207 | 0.1354 / 0.628 / 0.207 | 0.0016 / n/a / 0.000 | 0.0059 / 0.628 / 0.006 |
| smooth | n/a / n/a / n/a | 0.1261 / 0.435 / 0.124 | n/a / n/a / n/a | 0.1261 / 0.435 / 0.124 | 0.1261 / 0.435 / 0.124 | 0.0013 / n/a / 0.000 | 0.0054 / 0.435 / 0.004 |
| convex | n/a / n/a / n/a | 0.1066 / 0.475 / 0.102 | n/a / n/a / n/a | 0.1066 / 0.475 / 0.102 | 0.1066 / 0.475 / 0.102 | 0.0015 / n/a / 0.000 | 0.0050 / 0.475 / 0.003 |
| hybrid_perfect | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | 0.6069 / 0.826 / 0.681 | 0.0079 / n/a / 0.007 | 0.0272 / 0.826 / 0.027 |
| near_perfect | n/a / n/a / n/a | 0.1640 / 0.632 / 0.224 | n/a / n/a / n/a | 0.1640 / 0.632 / 0.224 | 0.1640 / 0.632 / 0.224 | 0.0016 / n/a / 0.000 | 0.0069 / 0.632 / 0.007 |
| smooth_perfect | n/a / n/a / n/a | 0.1641 / 0.569 / 0.192 | n/a / n/a / n/a | 0.1641 / 0.569 / 0.192 | 0.1641 / 0.569 / 0.192 | 0.0013 / n/a / 0.000 | 0.0066 / 0.569 / 0.006 |
| convex_perfect | n/a / n/a / n/a | 0.1092 / 0.488 / 0.106 | n/a / n/a / n/a | 0.1092 / 0.488 / 0.106 | 0.1092 / 0.488 / 0.106 | 0.0015 / n/a / 0.000 | 0.0050 / 0.488 / 0.003 |
| family_oracle | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | 0.0001 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## unfamiliar_pooled: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | 0.1954 / 0.800 / 0.209 | 0.0030 / n/a / 0.003 | 0.0127 / 0.800 / 0.011 |
| hybrid | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | 0.1954 / 0.800 / 0.209 | 0.0038 / n/a / 0.003 | 0.0135 / 0.800 / 0.011 |
| near | n/a / n/a / n/a | 0.3138 / 0.561 / 0.554 | n/a / n/a / n/a | 0.3138 / 0.561 / 0.554 | 0.3138 / 0.561 / 0.554 | 0.0024 / n/a / 0.002 | 0.0079 / 0.561 / 0.006 |
| smooth | n/a / n/a / n/a | 0.0882 / 0.687 / 0.166 | n/a / n/a / n/a | 0.0882 / 0.687 / 0.166 | 0.0882 / 0.687 / 0.166 | 0.0039 / n/a / 0.004 | 0.0083 / 0.687 / 0.009 |
| convex | n/a / n/a / n/a | 0.2694 / 0.402 / 0.422 | n/a / n/a / n/a | 0.2694 / 0.402 / 0.422 | 0.2694 / 0.402 / 0.422 | 0.0016 / n/a / 0.000 | 0.0072 / 0.402 / 0.002 |
| hybrid_perfect | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | 0.1954 / 0.800 / 0.209 | 0.0038 / n/a / 0.003 | 0.0135 / 0.800 / 0.011 |
| near_perfect | n/a / n/a / n/a | 0.3635 / 0.546 / 0.552 | n/a / n/a / n/a | 0.3635 / 0.546 / 0.552 | 0.3635 / 0.546 / 0.552 | 0.0029 / n/a / 0.002 | 0.0087 / 0.546 / 0.007 |
| smooth_perfect | n/a / n/a / n/a | 0.1099 / 0.772 / 0.224 | n/a / n/a / n/a | 0.1099 / 0.772 / 0.224 | 0.1099 / 0.772 / 0.224 | 0.0051 / n/a / 0.005 | 0.0106 / 0.772 / 0.012 |
| convex_perfect | n/a / n/a / n/a | 0.2693 / 0.387 / 0.439 | n/a / n/a / n/a | 0.2693 / 0.387 / 0.439 | 0.2693 / 0.387 / 0.439 | 0.0017 / n/a / 0.000 | 0.0072 / 0.387 / 0.002 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## shape_unfamiliar: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | 0.5399 / 0.830 / 0.612 | 0.0045 / n/a / 0.005 | 0.0187 / 0.830 / 0.019 |
| hybrid | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | 0.5399 / 0.830 / 0.612 | 0.0054 / n/a / 0.005 | 0.0195 / 0.830 / 0.019 |
| near | n/a / n/a / n/a | 0.1371 / 0.597 / 0.190 | n/a / n/a / n/a | 0.1371 / 0.597 / 0.190 | 0.1371 / 0.597 / 0.190 | 0.0014 / n/a / 0.000 | 0.0049 / 0.597 / 0.005 |
| smooth | n/a / n/a / n/a | 0.1346 / 0.463 / 0.128 | n/a / n/a / n/a | 0.1346 / 0.463 / 0.128 | 0.1346 / 0.463 / 0.128 | 0.0013 / n/a / 0.000 | 0.0048 / 0.463 / 0.003 |
| convex | n/a / n/a / n/a | 0.1122 / 0.426 / 0.087 | n/a / n/a / n/a | 0.1122 / 0.426 / 0.087 | 0.1122 / 0.426 / 0.087 | 0.0015 / n/a / 0.000 | 0.0044 / 0.426 / 0.002 |
| hybrid_perfect | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | 0.5399 / 0.830 / 0.612 | 0.0053 / n/a / 0.005 | 0.0195 / 0.830 / 0.019 |
| near_perfect | n/a / n/a / n/a | 0.1586 / 0.604 / 0.199 | n/a / n/a / n/a | 0.1586 / 0.604 / 0.199 | 0.1586 / 0.604 / 0.199 | 0.0014 / n/a / 0.000 | 0.0056 / 0.604 / 0.005 |
| smooth_perfect | n/a / n/a / n/a | 0.1713 / 0.601 / 0.209 | n/a / n/a / n/a | 0.1713 / 0.601 / 0.209 | 0.1713 / 0.601 / 0.209 | 0.0014 / n/a / 0.001 | 0.0058 / 0.601 / 0.006 |
| convex_perfect | n/a / n/a / n/a | 0.1121 / 0.436 / 0.090 | n/a / n/a / n/a | 0.1121 / 0.436 / 0.090 | 0.1121 / 0.436 / 0.090 | 0.0015 / n/a / 0.000 | 0.0044 / 0.436 / 0.002 |
| family_oracle | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | 0.0001 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## size_or_motion: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | 0.1208 / 0.770 / 0.112 | 0.0015 / n/a / 0.002 | 0.0067 / 0.770 / 0.003 |
| hybrid | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | 0.1208 / 0.770 / 0.112 | 0.0023 / n/a / 0.002 | 0.0075 / 0.770 / 0.003 |
| near | n/a / n/a / n/a | 0.3499 / 0.525 / 0.586 | n/a / n/a / n/a | 0.3499 / 0.525 / 0.586 | 0.3499 / 0.525 / 0.586 | 0.0034 / n/a / 0.004 | 0.0109 / 0.525 / 0.008 |
| smooth | n/a / n/a / n/a | 0.1090 / 0.911 / 0.268 | n/a / n/a / n/a | 0.1090 / 0.911 / 0.268 | 0.1090 / 0.911 / 0.268 | 0.0065 / n/a / 0.007 | 0.0119 / 0.911 / 0.015 |
| convex | n/a / n/a / n/a | 0.3174 / 0.378 / 0.443 | n/a / n/a / n/a | 0.3174 / 0.378 / 0.443 | 0.3174 / 0.378 / 0.443 | 0.0018 / n/a / 0.000 | 0.0099 / 0.378 / 0.003 |
| hybrid_perfect | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | 0.1208 / 0.770 / 0.112 | 0.0023 / n/a / 0.002 | 0.0075 / 0.770 / 0.003 |
| near_perfect | n/a / n/a / n/a | 0.3949 / 0.488 / 0.577 | n/a / n/a / n/a | 0.3949 / 0.488 / 0.577 | 0.3949 / 0.488 / 0.577 | 0.0043 / n/a / 0.004 | 0.0119 / 0.488 / 0.008 |
| smooth_perfect | n/a / n/a / n/a | 0.1341 / 0.943 / 0.343 | n/a / n/a / n/a | 0.1341 / 0.943 / 0.343 | 0.1341 / 0.943 / 0.343 | 0.0088 / n/a / 0.010 | 0.0155 / 0.943 / 0.019 |
| convex_perfect | n/a / n/a / n/a | 0.3184 / 0.337 / 0.458 | n/a / n/a / n/a | 0.3184 / 0.337 / 0.458 | 0.3184 / 0.337 / 0.458 | 0.0019 / n/a / 0.000 | 0.0100 / 0.337 / 0.003 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## Hidden object pixels by category (share of hidden object pixels)

| family | memory | predictive | never seen |
|---|---:|---:|---:|
| familiar | 0.000 | 1.000 | 0.000 |
| polygons | 0.000 | 1.000 | 0.000 |
| scale_10 | 0.000 | 1.000 | 0.000 |
| scale_20 | 0.000 | 1.000 | 0.000 |
| geometry | 0.000 | 1.000 | 0.000 |
| motion | 0.000 | 1.000 | 0.000 |
| combined | 0.000 | 1.000 | 0.000 |

## Diagnostics (means over scenes and shapes)

| family | condition | answered_by_prior_est | answered_by_prior_perfect | evidence_frames_est | evidence_frames_perfect | exact_offset_est |
|---|---|---:|---:|---:|---:|---:|
| familiar | clean | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| familiar | low | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| familiar | high | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| polygons | clean | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| polygons | low | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| polygons | high | 1.000 | 1.000 | 1.000 | 1.000 | 0.771 |
| scale_10 | clean | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| scale_10 | low | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| scale_10 | high | 0.577 | 1.000 | 0.958 | 1.000 | 1.000 |
| scale_20 | clean | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| scale_20 | low | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| scale_20 | high | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| geometry | clean | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| geometry | low | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| geometry | high | 0.800 | 1.000 | 0.979 | 1.000 | 0.773 |
| motion | clean | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| motion | low | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| motion | high | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| combined | clean | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| combined | low | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| combined | high | 0.857 | 1.000 | 0.979 | 1.000 | 0.773 |

## Calibration (familiar validation data only)

| prior | weights (a, b) | validation Brier | base-rate Brier | unknown pixels | object rate |
|---|---|---:|---:|---:|---:|
| near | -0.7528, 2.3817 | 0.0433 | 0.0601 | 114933 | 0.0642 |
| smooth | 2.5440, 1.1171 | 0.0272 | 0.0601 | 114933 | 0.0642 |
| convex | 1.3055, 3.3185 | 0.0448 | 0.0601 | 114933 | 0.0642 |
| near_perfect | -0.7840, 2.7664 | 0.0489 | 0.0739 | 121608 | 0.0804 |
| smooth_perfect | 3.4716, 2.0028 | 0.0225 | 0.0739 | 121608 | 0.0804 |
| convex_perfect | 1.2427, 3.1207 | 0.0494 | 0.0739 | 121608 | 0.0804 |

Memory calibration (Stage 7.7A, reproduced): intensity weights [57.40762020222963, -10.35449198403889], alpha 0.1.
Device: mps. Protected files verified unchanged: 0.
