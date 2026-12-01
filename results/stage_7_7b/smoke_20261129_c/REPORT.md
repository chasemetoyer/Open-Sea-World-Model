# Stage 7.7B executed report — generic structural completion of unfamiliar objects

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7b/README.md`. 2 scenes × 7 families × 2 shapes × 3 conditions, v2 renderer, seed 799801. Every row except the oracle averages three network seeds; *_perfect and family_oracle are privileged. Primary metric: plain Brier; primary region: the whole hidden strip.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_smooth_beats_network**: supported
- **R2_convex_beats_network**: null
- **R3_smoothness_beyond_proximity**: null
- **R3m_smoothness_beyond_proximity_completion**: supported
- **R4_closure_beyond_proximity**: null
- **R4m_closure_beyond_proximity_completion**: null
- **R5_how_much_memory_and_smooth_solve**: less_than_half
- **R5_how_much_memory_and_convex_solve**: less_than_half

## Ratio estimands (ratio of sums; joint scene bootstrap)

| estimand | families | estimate | 95% interval | denominator interval | meaning |
|---|---|---:|---|---|---|
| share_memory | unfamiliar_pooled | 0.000 | [0.000, 0.000] | [0.0, 17417.5] | replication of 7.7A: share of the network's box hidden-region excess over the family oracle in the memory category (2) |
| share_predictive | unfamiliar_pooled | 1.000 | [1.000, 1.000] | [0.0, 17417.5] | replication: share in category 3 |
| share_never_seen | unfamiliar_pooled | 0.000 | [0.000, 0.000] | [0.0, 17417.5] | replication: share in category 4 |
| removed_hidden_hybrid | unfamiliar_pooled | 0.000 | [0.000, 0.000] | [0.0, 17417.5] | replication of the 7.7A headline (box categories 2-4, memory + network) |
| removed_strip_hybrid | unfamiliar_pooled | -0.039 | [-1.509, -0.023] | [228.5, 21891.2] | fraction of the network's whole-strip excess over the oracle removed by hybrid (proper region: defined by the validity mask only) |
| removed_strip_near | unfamiliar_pooled | 0.361 | [-4.759, 0.415] | [228.5, 21891.2] | fraction of the network's whole-strip excess over the oracle removed by near (proper region: defined by the validity mask only) |
| removed_strip_smooth | unfamiliar_pooled | 0.281 | [-0.513, 0.290] | [228.5, 21891.2] | CO-HEADLINE: fraction of the network's whole-strip excess over the oracle removed by smooth (proper region: defined by the validity mask only) |
| removed_strip_convex | unfamiliar_pooled | 0.394 | [-4.932, 0.449] | [228.5, 21891.2] | CO-HEADLINE: fraction of the network's whole-strip excess over the oracle removed by convex (proper region: defined by the validity mask only) |
| added_strip_near | unfamiliar_pooled | 0.400 | [-3.249, 0.438] | [228.5, 21891.2] | what near adds beyond memory: (hybrid - near) squared error over the network's strip excess (equals removed_strip_near - removed_strip_hybrid); report next to R5 |
| added_strip_smooth | unfamiliar_pooled | 0.320 | [0.313, 0.996] | [228.5, 21891.2] | what smooth adds beyond memory: (hybrid - smooth) squared error over the network's strip excess (equals removed_strip_smooth - removed_strip_hybrid); report next to R5 |
| added_strip_convex | unfamiliar_pooled | 0.432 | [-3.423, 0.472] | [228.5, 21891.2] | what convex adds beyond memory: (hybrid - convex) squared error over the network's strip excess (equals removed_strip_convex - removed_strip_hybrid); report next to R5 |
| removed_completion_near | unfamiliar_pooled | 0.479 | [-129603922.947, 0.484] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by near (box region, selected with the true position) |
| removed_completion_smooth | unfamiliar_pooled | 0.490 | [-218432.561, 0.490] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by smooth (box region, selected with the true position) |
| removed_completion_convex | unfamiliar_pooled | 0.503 | [-145509184.368, 0.509] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by convex (box region, selected with the true position) |
| removed_completion_near_perfect | unfamiliar_pooled | 0.451 | [-165568339.344, 0.457] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by near_perfect (box region, selected with the true position) |
| removed_completion_smooth_perfect | unfamiliar_pooled | 0.421 | [0.421, 1.000] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by smooth_perfect (box region, selected with the true position) |
| removed_completion_convex_perfect | unfamiliar_pooled | 0.499 | [-138310679.873, 0.505] | [0.0, 17417.5] | mechanism: fraction of the network's category 3+4 excess removed by convex_perfect (box region, selected with the true position) |
| removed_hidden_smooth | unfamiliar_pooled | 0.490 | [-218432.561, 0.490] | [0.0, 17417.5] | box categories 2-4 removed by smooth (comparable with the 7.7A headline) |
| removed_hidden_convex | unfamiliar_pooled | 0.503 | [-145509184.368, 0.509] | [0.0, 17417.5] | box categories 2-4 removed by convex (comparable with the 7.7A headline) |
| removed_strip_smooth_shape_unfamiliar | shape_unfamiliar | 0.720 | [0.244, 0.727] | [228.5, 15944.8] | strip ratio for smooth, shape_unfamiliar families |
| removed_strip_smooth_size_or_motion | size_or_motion | -0.913 | [-849802.780, -0.884] | [0.0, 5946.4] | strip ratio for smooth, size_or_motion families |
| removed_strip_convex_shape_unfamiliar | shape_unfamiliar | 0.707 | [-0.112, 0.718] | [228.5, 15944.8] | strip ratio for convex, shape_unfamiliar families |
| removed_strip_convex_size_or_motion | size_or_motion | -0.457 | [-5408859.461, -0.272] | [0.0, 5946.4] | strip ratio for convex, size_or_motion families |
| removed_completion_smooth_shape_unfamiliar | shape_unfamiliar | 0.725 | not estimable | [0.0, 12737.3] | completion ratio for smooth, shape_unfamiliar families |
| removed_completion_smooth_size_or_motion | size_or_motion | -0.150 | [-218432.561, -0.150] | [0.0, 4680.2] | completion ratio for smooth, size_or_motion families |
| removed_completion_convex_shape_unfamiliar | shape_unfamiliar | 0.731 | not estimable | [0.0, 12737.3] | completion ratio for convex, shape_unfamiliar families |
| removed_completion_convex_size_or_motion | size_or_motion | -0.117 | [-145509184.368, -0.096] | [0.0, 4680.2] | completion ratio for convex, size_or_motion families |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | metric | condition | result | scenes |
|---|---|---|---|---|---|---|---|---:|
| P1_smooth_vs_network | primary (practical): negative = the smoothness prior beats the learned network where memory is silent | smooth − hybrid | unfamiliar_pooled | strip | brier | all | -0.00421 [-0.00774, -0.00069] | 2 |
| P2_convex_vs_network | primary (practical): negative = the closure prior beats the learned network where memory is silent | convex − hybrid | unfamiliar_pooled | strip | brier | all | -0.00467 [-0.01169, +0.00236] | 2 |
| P3_smooth_vs_near | primary (structure): negative = smoothness adds to proximity | smooth − near | unfamiliar_pooled | strip | brier | all | +0.00009 [-0.00292, +0.00310] | 2 |
| P4_convex_vs_near | primary (structure): negative = closure adds to proximity | convex − near | unfamiliar_pooled | strip | brier | all | -0.00037 [-0.00085, +0.00012] | 2 |
| P3_completion | structure, mechanism (categories 3+4) | smooth − near | unfamiliar_pooled | completion | brier | all | -0.15405 [-0.30478, -0.00332] | 2 |
| P4_completion | structure, mechanism (categories 3+4) | convex − near | unfamiliar_pooled | completion | brier | all | +0.01392 [-0.00963, +0.03747] | 2 |
| P3_far | structure, mechanism (hidden background away from the object) | smooth − near | unfamiliar_pooled | far | brier | all | +0.00037 [-0.00267, +0.00340] | 2 |
| P4_far | structure, mechanism (hidden background away from the object) | convex − near | unfamiliar_pooled | far | brier | all | -0.00015 [-0.00039, +0.00009] | 2 |
| P1_completion | mechanism | smooth − hybrid | unfamiliar_pooled | completion | brier | all | -0.09850 [-0.19752, +0.00051] | 2 |
| P1_predictive | mechanism | smooth − hybrid | unfamiliar_pooled | predictive | brier | all | -0.09850 [-0.19752, +0.00051] | 2 |
| P1_never_seen | mechanism | smooth − hybrid | unfamiliar_pooled | never_seen | brier | all | undefined | 0 |
| P1_far | mechanism | smooth − hybrid | unfamiliar_pooled | far | brier | all | +0.00068 [-0.00069, +0.00205] | 2 |
| P2_completion | mechanism | convex − hybrid | unfamiliar_pooled | completion | brier | all | +0.06947 [-0.20383, +0.34276] | 2 |
| P2_predictive | mechanism | convex − hybrid | unfamiliar_pooled | predictive | brier | all | +0.06947 [-0.20383, +0.34276] | 2 |
| P2_never_seen | mechanism | convex − hybrid | unfamiliar_pooled | never_seen | brier | all | undefined | 0 |
| P2_far | mechanism | convex − hybrid | unfamiliar_pooled | far | brier | all | +0.00016 [-0.00174, +0.00207] | 2 |
| P1_completion_balanced | co-reported (balanced Brier; improper, for comparability with Stage 7.7A) | smooth − hybrid | unfamiliar_pooled | completion | balanced_brier | all | -0.06050 [-0.06050, -0.06050] | 1 |
| P2_completion_balanced | co-reported (balanced Brier; improper, for comparability with Stage 7.7A) | convex − hybrid | unfamiliar_pooled | completion | balanced_brier | all | -0.06865 [-0.06865, -0.06865] | 1 |
| N1_near_vs_network | reference: proximity alone vs the learned network | near − hybrid | unfamiliar_pooled | strip | brier | all | -0.00430 [-0.01084, +0.00224] | 2 |
| N1_completion | reference, mechanism | near − hybrid | unfamiliar_pooled | completion | brier | all | +0.05555 [-0.19420, +0.30530] | 2 |
| S1_smooth_vs_convex | secondary | smooth − convex | unfamiliar_pooled | strip | brier | all | +0.00045 [-0.00304, +0.00395] | 2 |
| S1_completion | secondary, mechanism | smooth − convex | unfamiliar_pooled | completion | brier | all | -0.16797 [-0.34225, +0.00632] | 2 |
| P1_shape_unfamiliar | secondary (family group) | smooth − hybrid | shape_unfamiliar | strip | brier | all | -0.01409 [-0.02680, -0.00138] | 2 |
| P2_shape_unfamiliar | secondary (family group) | convex − hybrid | shape_unfamiliar | strip | brier | all | -0.01368 [-0.02647, -0.00089] | 2 |
| P3_shape_unfamiliar | secondary (family group) | smooth − near | shape_unfamiliar | strip | brier | all | -0.00061 [-0.00073, -0.00048] | 2 |
| P4_shape_unfamiliar | secondary (family group) | convex − near | shape_unfamiliar | strip | brier | all | -0.00020 [-0.00024, -0.00016] | 2 |
| P1_size_or_motion | secondary (family group) | smooth − hybrid | size_or_motion | strip | brier | all | +0.00566 [+0.00000, +0.01131] | 2 |
| P2_size_or_motion | secondary (family group) | convex − hybrid | size_or_motion | strip | brier | all | +0.00435 [+0.00309, +0.00560] | 2 |
| P3_size_or_motion | secondary (family group) | smooth − near | size_or_motion | strip | brier | all | +0.00078 [-0.00512, +0.00668] | 2 |
| P4_size_or_motion | secondary (family group) | convex − near | size_or_motion | strip | brier | all | -0.00053 [-0.00154, +0.00048] | 2 |
| P1_familiar | secondary (per family) | smooth − hybrid | familiar | strip | brier | all | +0.01103 [+0.00000, +0.02206] | 2 |
| P1_polygons | secondary (per family) | smooth − hybrid | polygons | strip | brier | all | -0.00666 [-0.01332, +0.00000] | 2 |
| P1_scale_10 | secondary (per family) | smooth − hybrid | scale_10 | strip | brier | all | -0.00316 [-0.00632, +0.00000] | 2 |
| P1_scale_20 | secondary (per family) | smooth − hybrid | scale_20 | strip | brier | all | +0.00499 [+0.00001, +0.00997] | 2 |
| P1_geometry | secondary (per family) | smooth − hybrid | geometry | strip | brier | all | -0.01440 [-0.02653, -0.00227] | 2 |
| P1_motion | secondary (per family) | smooth − hybrid | motion | strip | brier | all | +0.01514 [+0.00000, +0.03028] | 2 |
| P1_combined | secondary (per family) | smooth − hybrid | combined | strip | brier | all | -0.02120 [-0.04054, -0.00186] | 2 |
| P2_familiar | secondary (per family) | convex − hybrid | familiar | strip | brier | all | +0.00919 [+0.00360, +0.01477] | 2 |
| P2_polygons | secondary (per family) | convex − hybrid | polygons | strip | brier | all | -0.00682 [-0.01425, +0.00061] | 2 |
| P2_scale_10 | secondary (per family) | convex − hybrid | scale_10 | strip | brier | all | -0.00413 [-0.00899, +0.00074] | 2 |
| P2_scale_20 | secondary (per family) | convex − hybrid | scale_20 | strip | brier | all | +0.00574 [-0.00238, +0.01386] | 2 |
| P2_geometry | secondary (per family) | convex − hybrid | geometry | strip | brier | all | -0.01413 [-0.02652, -0.00175] | 2 |
| P2_motion | secondary (per family) | convex − hybrid | motion | strip | brier | all | +0.01143 [+0.00220, +0.02065] | 2 |
| P2_combined | secondary (per family) | convex − hybrid | combined | strip | brier | all | -0.02009 [-0.03865, -0.00152] | 2 |
| P1_clean | secondary (clean water) | smooth − hybrid | unfamiliar_pooled | strip | brier | clean | -0.00359 [-0.00651, -0.00067] | 2 |
| P2_clean | secondary (clean water) | convex − hybrid | unfamiliar_pooled | strip | brier | clean | -0.00470 [-0.01190, +0.00250] | 2 |
| P1_high | secondary (high water) | smooth − hybrid | unfamiliar_pooled | strip | brier | high | -0.00534 [-0.01002, -0.00067] | 2 |
| P2_high | secondary (high water) | convex − hybrid | unfamiliar_pooled | strip | brier | high | -0.00447 [-0.01106, +0.00212] | 2 |
| C1_smooth_perfect_vs_network | ceiling (privileged evidence) | smooth_perfect − hybrid_perfect | unfamiliar_pooled | strip | brier | all | -0.00297 [-0.00526, -0.00069] | 2 |
| C2_convex_perfect_vs_network | ceiling (privileged evidence) | convex_perfect − hybrid_perfect | unfamiliar_pooled | strip | brier | all | -0.00432 [-0.01131, +0.00267] | 2 |
| C3_smooth_perfect_vs_near_perfect | ceiling, structure | smooth_perfect − near_perfect | unfamiliar_pooled | strip | brier | all | +0.00014 [-0.00380, +0.00408] | 2 |
| C4_convex_perfect_vs_near_perfect | ceiling, structure | convex_perfect − near_perfect | unfamiliar_pooled | strip | brier | all | -0.00121 [-0.00198, -0.00045] | 2 |
| C1_completion | ceiling, mechanism | smooth_perfect − hybrid_perfect | unfamiliar_pooled | completion | brier | all | -0.08739 [-0.17478, -0.00000] | 2 |
| C2_completion | ceiling, mechanism | convex_perfect − hybrid_perfect | unfamiliar_pooled | completion | brier | all | +0.06139 [-0.20302, +0.32581] | 2 |
| E1_smooth_evidence_cost | cost of estimated evidence (perception + alignment); positive = estimated evidence costs accuracy | smooth − smooth_perfect | unfamiliar_pooled | completion | brier | all | -0.01111 [-0.02274, +0.00051] | 2 |
| E2_convex_evidence_cost | cost of estimated evidence | convex − convex_perfect | unfamiliar_pooled | completion | brier | all | +0.00807 [-0.00081, +0.01696] | 2 |

## familiar: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | 0.0007 / 0.999 / 0.001 | 0.0000 / n/a / 0.000 | 0.0000 / 0.999 / 0.000 |
| hybrid | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | 0.0007 / 0.999 / 0.001 | 0.0008 / n/a / 0.000 | 0.0008 / 0.999 / 0.000 |
| near | n/a / n/a / n/a | 0.2521 / 0.326 / 0.158 | n/a / n/a / n/a | 0.2521 / 0.326 / 0.158 | 0.2521 / 0.326 / 0.158 | 0.0049 / n/a / 0.000 | 0.0106 / 0.326 / 0.002 |
| smooth | n/a / n/a / n/a | 0.2280 / 0.978 / 0.759 | n/a / n/a / n/a | 0.2280 / 0.978 / 0.759 | 0.2280 / 0.978 / 0.759 | 0.0068 / n/a / 0.010 | 0.0118 / 0.978 / 0.019 |
| convex | n/a / n/a / n/a | 0.2267 / 0.455 / 0.211 | n/a / n/a / n/a | 0.2267 / 0.455 / 0.211 | 0.2267 / 0.455 / 0.211 | 0.0048 / n/a / 0.001 | 0.0100 / 0.455 / 0.003 |
| hybrid_perfect | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0007 / 0.999 / 0.001 | 0.0007 / 0.999 / 0.001 | 0.0008 / n/a / 0.000 | 0.0008 / 0.999 / 0.000 |
| near_perfect | n/a / n/a / n/a | 0.2473 / 0.471 / 0.295 | n/a / n/a / n/a | 0.2473 / 0.471 / 0.295 | 0.2473 / 0.471 / 0.295 | 0.0061 / n/a / 0.002 | 0.0116 / 0.471 / 0.005 |
| smooth_perfect | n/a / n/a / n/a | 0.2592 / 0.988 / 0.765 | n/a / n/a / n/a | 0.2592 / 0.988 / 0.765 | 0.2592 / 0.988 / 0.765 | 0.0079 / n/a / 0.009 | 0.0136 / 0.988 / 0.018 |
| convex_perfect | n/a / n/a / n/a | 0.2251 / 0.463 / 0.225 | n/a / n/a / n/a | 0.2251 / 0.463 / 0.225 | 0.2251 / 0.463 / 0.225 | 0.0053 / n/a / 0.001 | 0.0104 / 0.463 / 0.003 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## polygons: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | 0.4244 / 0.825 / 0.490 | 0.0010 / n/a / 0.001 | 0.0108 / 0.825 / 0.011 |
| hybrid | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | 0.4244 / 0.825 / 0.490 | 0.0018 / n/a / 0.001 | 0.0116 / 0.825 / 0.011 |
| near | n/a / n/a / n/a | 0.1407 / 0.382 / 0.063 | n/a / n/a / n/a | 0.1407 / 0.382 / 0.063 | 0.1407 / 0.382 / 0.063 | 0.0021 / n/a / 0.000 | 0.0053 / 0.382 / 0.001 |
| smooth | n/a / n/a / n/a | 0.1442 / 0.579 / 0.185 | n/a / n/a / n/a | 0.1442 / 0.579 / 0.185 | 0.1442 / 0.579 / 0.185 | 0.0017 / n/a / 0.002 | 0.0050 / 0.579 / 0.005 |
| convex | n/a / n/a / n/a | 0.1328 / 0.501 / 0.088 | n/a / n/a / n/a | 0.1328 / 0.501 / 0.088 | 0.1328 / 0.501 / 0.088 | 0.0018 / n/a / 0.000 | 0.0048 / 0.501 / 0.002 |
| hybrid_perfect | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | n/a / n/a / n/a | 0.4244 / 0.825 / 0.490 | 0.4244 / 0.825 / 0.490 | 0.0018 / n/a / 0.001 | 0.0116 / 0.825 / 0.011 |
| near_perfect | n/a / n/a / n/a | 0.1489 / 0.589 / 0.167 | n/a / n/a / n/a | 0.1489 / 0.589 / 0.167 | 0.1489 / 0.589 / 0.167 | 0.0025 / n/a / 0.000 | 0.0059 / 0.589 / 0.003 |
| smooth_perfect | n/a / n/a / n/a | 0.1454 / 0.590 / 0.197 | n/a / n/a / n/a | 0.1454 / 0.590 / 0.197 | 0.1454 / 0.590 / 0.197 | 0.0017 / n/a / 0.001 | 0.0050 / 0.590 / 0.005 |
| convex_perfect | n/a / n/a / n/a | 0.1283 / 0.548 / 0.092 | n/a / n/a / n/a | 0.1283 / 0.548 / 0.092 | 0.1283 / 0.548 / 0.092 | 0.0018 / n/a / 0.000 | 0.0048 / 0.548 / 0.002 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## scale_10: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | 0.3700 / 0.996 / 0.670 | 0.0044 / n/a / 0.005 | 0.0098 / 0.996 / 0.010 |
| hybrid | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | 0.3700 / 0.996 / 0.670 | 0.0052 / n/a / 0.005 | 0.0106 / 0.996 / 0.010 |
| near | n/a / n/a / n/a | 0.2469 / 0.469 / 0.287 | n/a / n/a / n/a | 0.2469 / 0.469 / 0.287 | 0.2469 / 0.469 / 0.287 | 0.0034 / n/a / 0.000 | 0.0070 / 0.469 / 0.003 |
| smooth | n/a / n/a / n/a | 0.2142 / 0.899 / 0.560 | n/a / n/a / n/a | 0.2142 / 0.899 / 0.560 | 0.2142 / 0.899 / 0.560 | 0.0043 / n/a / 0.006 | 0.0074 / 0.899 / 0.011 |
| convex | n/a / n/a / n/a | 0.2255 / 0.600 / 0.292 | n/a / n/a / n/a | 0.2255 / 0.600 / 0.292 | 0.2255 / 0.600 / 0.292 | 0.0032 / n/a / 0.001 | 0.0064 / 0.600 / 0.003 |
| hybrid_perfect | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | n/a / n/a / n/a | 0.3700 / 0.996 / 0.670 | 0.3700 / 0.996 / 0.670 | 0.0052 / n/a / 0.005 | 0.0105 / 0.996 / 0.010 |
| near_perfect | n/a / n/a / n/a | 0.2496 / 0.504 / 0.322 | n/a / n/a / n/a | 0.2496 / 0.504 / 0.322 | 0.2496 / 0.504 / 0.322 | 0.0039 / n/a / 0.001 | 0.0076 / 0.504 / 0.004 |
| smooth_perfect | n/a / n/a / n/a | 0.2109 / 0.837 / 0.464 | n/a / n/a / n/a | 0.2109 / 0.837 / 0.464 | 0.2109 / 0.837 / 0.464 | 0.0047 / n/a / 0.005 | 0.0077 / 0.837 / 0.009 |
| convex_perfect | n/a / n/a / n/a | 0.2193 / 0.496 / 0.241 | n/a / n/a / n/a | 0.2193 / 0.496 / 0.241 | 0.2193 / 0.496 / 0.241 | 0.0032 / n/a / 0.000 | 0.0064 / 0.496 / 0.002 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## scale_20: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | 0.1770 / 0.316 / 0.000 | 0.0000 / n/a / 0.000 | 0.0104 / 0.316 / 0.000 |
| hybrid | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | 0.1770 / 0.316 / 0.000 | 0.0008 / n/a / 0.000 | 0.0111 / 0.316 / 0.000 |
| near | n/a / n/a / n/a | 0.2799 / 0.334 / 0.476 | n/a / n/a / n/a | 0.2799 / 0.334 / 0.476 | 0.2799 / 0.334 / 0.476 | 0.0089 / n/a / 0.000 | 0.0170 / 0.334 / 0.004 |
| smooth | n/a / n/a / n/a | 0.1243 / 0.997 / 0.413 | n/a / n/a / n/a | 0.1243 / 0.997 / 0.413 | 0.1243 / 0.997 / 0.413 | 0.0094 / n/a / 0.014 | 0.0161 / 0.997 / 0.025 |
| convex | n/a / n/a / n/a | 0.2856 / 0.470 / 0.506 | n/a / n/a / n/a | 0.2856 / 0.470 / 0.506 | 0.2856 / 0.470 / 0.506 | 0.0095 / n/a / 0.004 | 0.0169 / 0.470 / 0.009 |
| hybrid_perfect | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | n/a / n/a / n/a | 0.1770 / 0.316 / 0.000 | 0.1770 / 0.316 / 0.000 | 0.0008 / n/a / 0.000 | 0.0111 / 0.316 / 0.000 |
| near_perfect | n/a / n/a / n/a | 0.3188 / 0.474 / 0.568 | n/a / n/a / n/a | 0.3188 / 0.474 / 0.568 | 0.3188 / 0.474 / 0.568 | 0.0112 / n/a / 0.007 | 0.0192 / 0.474 / 0.013 |
| smooth_perfect | n/a / n/a / n/a | 0.1457 / 1.000 / 0.409 | n/a / n/a / n/a | 0.1457 / 1.000 / 0.409 | 0.1457 / 1.000 / 0.409 | 0.0111 / n/a / 0.013 | 0.0190 / 1.000 / 0.024 |
| convex_perfect | n/a / n/a / n/a | 0.2766 / 0.474 / 0.529 | n/a / n/a / n/a | 0.2766 / 0.474 / 0.529 | 0.2766 / 0.474 / 0.529 | 0.0104 / n/a / 0.004 | 0.0177 / 0.474 / 0.010 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## geometry: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | 0.5883 / 0.838 / 0.667 | 0.0055 / n/a / 0.006 | 0.0189 / 0.838 / 0.019 |
| hybrid | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | 0.5883 / 0.838 / 0.667 | 0.0063 / n/a / 0.006 | 0.0197 / 0.838 / 0.019 |
| near | n/a / n/a / n/a | 0.1442 / 0.457 / 0.106 | n/a / n/a / n/a | 0.1442 / 0.457 / 0.106 | 0.1442 / 0.457 / 0.106 | 0.0024 / n/a / 0.000 | 0.0056 / 0.457 / 0.002 |
| smooth | n/a / n/a / n/a | 0.1707 / 0.581 / 0.254 | n/a / n/a / n/a | 0.1707 / 0.581 / 0.254 | 0.1707 / 0.581 / 0.254 | 0.0014 / n/a / 0.001 | 0.0053 / 0.581 / 0.006 |
| convex | n/a / n/a / n/a | 0.1560 / 0.551 / 0.164 | n/a / n/a / n/a | 0.1560 / 0.551 / 0.164 | 0.1560 / 0.551 / 0.164 | 0.0020 / n/a / 0.000 | 0.0056 / 0.551 / 0.003 |
| hybrid_perfect | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | n/a / n/a / n/a | 0.5883 / 0.838 / 0.667 | 0.5883 / 0.838 / 0.667 | 0.0063 / n/a / 0.006 | 0.0197 / 0.838 / 0.019 |
| near_perfect | n/a / n/a / n/a | 0.1737 / 0.589 / 0.208 | n/a / n/a / n/a | 0.1737 / 0.589 / 0.208 | 0.1737 / 0.589 / 0.208 | 0.0028 / n/a / 0.000 | 0.0068 / 0.589 / 0.005 |
| smooth_perfect | n/a / n/a / n/a | 0.2037 / 0.645 / 0.239 | n/a / n/a / n/a | 0.2037 / 0.645 / 0.239 | 0.2037 / 0.645 / 0.239 | 0.0012 / n/a / 0.000 | 0.0059 / 0.645 / 0.005 |
| convex_perfect | n/a / n/a / n/a | 0.1652 / 0.560 / 0.171 | n/a / n/a / n/a | 0.1652 / 0.560 / 0.171 | 0.1652 / 0.560 / 0.171 | 0.0021 / n/a / 0.000 | 0.0059 / 0.560 / 0.004 |
| family_oracle | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | 0.0001 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## motion: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | 0.0005 / 0.999 / 0.001 | 0.0000 / n/a / 0.000 | 0.0000 / 0.999 / 0.000 |
| hybrid | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | 0.0005 / 0.999 / 0.001 | 0.0009 / n/a / 0.000 | 0.0009 / 0.999 / 0.000 |
| near | n/a / n/a / n/a | 0.2527 / 0.342 / 0.182 | n/a / n/a / n/a | 0.2527 / 0.342 / 0.182 | 0.2527 / 0.342 / 0.182 | 0.0053 / n/a / 0.000 | 0.0132 / 0.342 / 0.003 |
| smooth | n/a / n/a / n/a | 0.2403 / 0.981 / 0.766 | n/a / n/a / n/a | 0.2403 / 0.981 / 0.766 | 0.2403 / 0.981 / 0.766 | 0.0087 / n/a / 0.013 | 0.0160 / 0.981 / 0.025 |
| convex | n/a / n/a / n/a | 0.2268 / 0.469 / 0.222 | n/a / n/a / n/a | 0.2268 / 0.469 / 0.222 | 0.2268 / 0.469 / 0.222 | 0.0052 / n/a / 0.001 | 0.0123 / 0.469 / 0.005 |
| hybrid_perfect | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | n/a / n/a / n/a | 0.0005 / 0.999 / 0.001 | 0.0005 / 0.999 / 0.001 | 0.0009 / n/a / 0.000 | 0.0009 / 0.999 / 0.000 |
| near_perfect | n/a / n/a / n/a | 0.2505 / 0.486 / 0.298 | n/a / n/a / n/a | 0.2505 / 0.486 / 0.298 | 0.2505 / 0.486 / 0.298 | 0.0065 / n/a / 0.003 | 0.0144 / 0.486 / 0.008 |
| smooth_perfect | n/a / n/a / n/a | 0.2802 / 0.991 / 0.782 | n/a / n/a / n/a | 0.2802 / 0.991 / 0.782 | 0.2802 / 0.991 / 0.782 | 0.0104 / n/a / 0.012 | 0.0189 / 0.991 / 0.024 |
| convex_perfect | n/a / n/a / n/a | 0.2261 / 0.480 / 0.238 | n/a / n/a / n/a | 0.2261 / 0.480 / 0.238 | 0.2261 / 0.480 / 0.238 | 0.0057 / n/a / 0.001 | 0.0128 / 0.480 / 0.005 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## combined: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | 0.6069 / 0.826 / 0.681 | 0.0071 / n/a / 0.007 | 0.0264 / 0.826 / 0.027 |
| hybrid | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | 0.6069 / 0.826 / 0.681 | 0.0080 / n/a / 0.007 | 0.0272 / 0.826 / 0.027 |
| near | n/a / n/a / n/a | 0.1401 / 0.482 / 0.097 | n/a / n/a / n/a | 0.1401 / 0.482 / 0.097 | 0.1401 / 0.482 / 0.097 | 0.0028 / n/a / 0.000 | 0.0072 / 0.482 / 0.003 |
| smooth | n/a / n/a / n/a | 0.1416 / 0.497 / 0.185 | n/a / n/a / n/a | 0.1416 / 0.497 / 0.185 | 0.1416 / 0.497 / 0.185 | 0.0015 / n/a / 0.001 | 0.0060 / 0.497 / 0.006 |
| convex | n/a / n/a / n/a | 0.1517 / 0.587 / 0.162 | n/a / n/a / n/a | 0.1517 / 0.587 / 0.162 | 0.1517 / 0.587 / 0.162 | 0.0023 / n/a / 0.000 | 0.0072 / 0.587 / 0.005 |
| hybrid_perfect | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | n/a / n/a / n/a | 0.6069 / 0.826 / 0.681 | 0.6069 / 0.826 / 0.681 | 0.0079 / n/a / 0.007 | 0.0272 / 0.826 / 0.027 |
| near_perfect | n/a / n/a / n/a | 0.1692 / 0.632 / 0.224 | n/a / n/a / n/a | 0.1692 / 0.632 / 0.224 | 0.1692 / 0.632 / 0.224 | 0.0033 / n/a / 0.000 | 0.0086 / 0.632 / 0.007 |
| smooth_perfect | n/a / n/a / n/a | 0.1640 / 0.569 / 0.192 | n/a / n/a / n/a | 0.1640 / 0.569 / 0.192 | 0.1640 / 0.569 / 0.192 | 0.0014 / n/a / 0.001 | 0.0066 / 0.569 / 0.006 |
| convex_perfect | n/a / n/a / n/a | 0.1598 / 0.610 / 0.176 | n/a / n/a / n/a | 0.1598 / 0.610 / 0.176 | 0.1598 / 0.610 / 0.176 | 0.0025 / n/a / 0.000 | 0.0075 / 0.610 / 0.005 |
| family_oracle | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | 0.0001 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## unfamiliar_pooled: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | 0.1954 / 0.800 / 0.209 | 0.0030 / n/a / 0.003 | 0.0127 / 0.800 / 0.011 |
| hybrid | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | 0.1954 / 0.800 / 0.209 | 0.0038 / n/a / 0.003 | 0.0135 / 0.800 / 0.011 |
| near | n/a / n/a / n/a | 0.2509 / 0.411 / 0.473 | n/a / n/a / n/a | 0.2509 / 0.411 / 0.473 | 0.2509 / 0.411 / 0.473 | 0.0041 / n/a / 0.000 | 0.0092 / 0.411 / 0.003 |
| smooth | n/a / n/a / n/a | 0.0968 / 0.756 / 0.231 | n/a / n/a / n/a | 0.0968 / 0.756 / 0.231 | 0.0968 / 0.756 / 0.231 | 0.0045 / n/a / 0.006 | 0.0093 / 0.756 / 0.013 |
| convex | n/a / n/a / n/a | 0.2648 / 0.530 / 0.494 | n/a / n/a / n/a | 0.2648 / 0.530 / 0.494 | 0.2648 / 0.530 / 0.494 | 0.0040 / n/a / 0.001 | 0.0089 / 0.530 / 0.004 |
| hybrid_perfect | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | n/a / n/a / n/a | 0.1954 / 0.800 / 0.209 | 0.1954 / 0.800 / 0.209 | 0.0038 / n/a / 0.003 | 0.0135 / 0.800 / 0.011 |
| near_perfect | n/a / n/a / n/a | 0.2983 / 0.546 / 0.552 | n/a / n/a / n/a | 0.2983 / 0.546 / 0.552 | 0.2983 / 0.546 / 0.552 | 0.0050 / n/a / 0.002 | 0.0104 / 0.546 / 0.007 |
| smooth_perfect | n/a / n/a / n/a | 0.1080 / 0.772 / 0.224 | n/a / n/a / n/a | 0.1080 / 0.772 / 0.224 | 0.1080 / 0.772 / 0.224 | 0.0051 / n/a / 0.005 | 0.0105 / 0.772 / 0.012 |
| convex_perfect | n/a / n/a / n/a | 0.2567 / 0.528 / 0.512 | n/a / n/a / n/a | 0.2567 / 0.528 / 0.512 | 0.2567 / 0.528 / 0.512 | 0.0043 / n/a / 0.001 | 0.0092 / 0.528 / 0.005 |
| family_oracle | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0000 / 1.000 / 0.000 | 0.0000 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## shape_unfamiliar: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | 0.5399 / 0.830 / 0.612 | 0.0045 / n/a / 0.005 | 0.0187 / 0.830 / 0.019 |
| hybrid | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | 0.5399 / 0.830 / 0.612 | 0.0054 / n/a / 0.005 | 0.0195 / 0.830 / 0.019 |
| near | n/a / n/a / n/a | 0.1417 / 0.440 / 0.089 | n/a / n/a / n/a | 0.1417 / 0.440 / 0.089 | 0.1417 / 0.440 / 0.089 | 0.0024 / n/a / 0.000 | 0.0060 / 0.440 / 0.002 |
| smooth | n/a / n/a / n/a | 0.1522 / 0.552 / 0.208 | n/a / n/a / n/a | 0.1522 / 0.552 / 0.208 | 0.1522 / 0.552 / 0.208 | 0.0015 / n/a / 0.001 | 0.0054 / 0.552 / 0.006 |
| convex | n/a / n/a / n/a | 0.1468 / 0.546 / 0.138 | n/a / n/a / n/a | 0.1468 / 0.546 / 0.138 | 0.1468 / 0.546 / 0.138 | 0.0020 / n/a / 0.000 | 0.0058 / 0.546 / 0.003 |
| hybrid_perfect | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | n/a / n/a / n/a | 0.5399 / 0.830 / 0.612 | 0.5399 / 0.830 / 0.612 | 0.0053 / n/a / 0.005 | 0.0195 / 0.830 / 0.019 |
| near_perfect | n/a / n/a / n/a | 0.1639 / 0.604 / 0.199 | n/a / n/a / n/a | 0.1639 / 0.604 / 0.199 | 0.1639 / 0.604 / 0.199 | 0.0029 / n/a / 0.000 | 0.0071 / 0.604 / 0.005 |
| smooth_perfect | n/a / n/a / n/a | 0.1710 / 0.601 / 0.209 | n/a / n/a / n/a | 0.1710 / 0.601 / 0.209 | 0.1710 / 0.601 / 0.209 | 0.0014 / n/a / 0.001 | 0.0059 / 0.601 / 0.006 |
| convex_perfect | n/a / n/a / n/a | 0.1511 / 0.572 / 0.146 | n/a / n/a / n/a | 0.1511 / 0.572 / 0.146 | 0.1511 / 0.572 / 0.146 | 0.0021 / n/a / 0.000 | 0.0061 / 0.572 / 0.004 |
| family_oracle | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | n/a / n/a / n/a | 0.0001 / 1.000 / 0.000 | 0.0001 / 1.000 / 0.000 | 0.0000 / n/a / 0.000 | 0.0000 / 1.000 / 0.000 |

## size_or_motion: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | 0.1208 / 0.770 / 0.112 | 0.0015 / n/a / 0.002 | 0.0067 / 0.770 / 0.003 |
| hybrid | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | 0.1208 / 0.770 / 0.112 | 0.0023 / n/a / 0.002 | 0.0075 / 0.770 / 0.003 |
| near | n/a / n/a / n/a | 0.2783 / 0.382 / 0.503 | n/a / n/a / n/a | 0.2783 / 0.382 / 0.503 | 0.2783 / 0.382 / 0.503 | 0.0059 / n/a / 0.000 | 0.0124 / 0.382 / 0.003 |
| smooth | n/a / n/a / n/a | 0.1174 / 0.959 / 0.359 | n/a / n/a / n/a | 0.1174 / 0.959 / 0.359 | 0.1174 / 0.959 / 0.359 | 0.0075 / n/a / 0.011 | 0.0132 / 0.959 / 0.020 |
| convex | n/a / n/a / n/a | 0.2848 / 0.513 / 0.521 | n/a / n/a / n/a | 0.2848 / 0.513 / 0.521 | 0.2848 / 0.513 / 0.521 | 0.0059 / n/a / 0.002 | 0.0119 / 0.513 / 0.006 |
| hybrid_perfect | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | n/a / n/a / n/a | 0.1208 / 0.770 / 0.112 | 0.1208 / 0.770 / 0.112 | 0.0023 / n/a / 0.002 | 0.0075 / 0.770 / 0.003 |
| near_perfect | n/a / n/a / n/a | 0.3196 / 0.488 / 0.577 | n/a / n/a / n/a | 0.3196 / 0.488 / 0.577 | 0.3196 / 0.488 / 0.577 | 0.0072 / n/a / 0.004 | 0.0137 / 0.488 / 0.008 |
| smooth_perfect | n/a / n/a / n/a | 0.1304 / 0.943 / 0.344 | n/a / n/a / n/a | 0.1304 / 0.943 / 0.344 | 0.1304 / 0.943 / 0.344 | 0.0087 / n/a / 0.010 | 0.0152 / 0.943 / 0.019 |
| convex_perfect | n/a / n/a / n/a | 0.2750 / 0.483 / 0.534 | n/a / n/a / n/a | 0.2750 / 0.483 / 0.534 | 0.2750 / 0.483 / 0.534 | 0.0065 / n/a / 0.002 | 0.0123 / 0.483 / 0.006 |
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

| prior | isotonic bins | validation Brier | base-rate Brier | unknown pixels | object rate |
|---|---:|---:|---:|---:|---:|
| near | 51 | 0.0405 | 0.0601 | 114933 | 0.0642 |
| smooth | 513 | 0.0260 | 0.0601 | 114933 | 0.0642 |
| convex | 410 | 0.0362 | 0.0601 | 114933 | 0.0642 |
| near_perfect | 49 | 0.0456 | 0.0739 | 121608 | 0.0804 |
| smooth_perfect | 354 | 0.0223 | 0.0739 | 121608 | 0.0804 |
| convex_perfect | 376 | 0.0396 | 0.0739 | 121608 | 0.0804 |

Memory calibration (Stage 7.7A, reproduced): intensity weights [57.40762020222963, -10.35449198403889], alpha 0.1.
Device: mps. Protected files verified unchanged: 0.
