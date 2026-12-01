# Stage 7.7B executed report — generic structural completion of unfamiliar objects

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7b/README.md`. 192 scenes × 7 families × 2 shapes × 3 conditions, v2 renderer, seed 778300. Every row except the oracle averages three network seeds; *_perfect and family_oracle are privileged. Primary metric: plain Brier; primary region: the whole hidden strip.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_smooth_beats_network**: supported
- **R2_convex_beats_network**: supported
- **R3_smoothness_beyond_proximity**: supported
- **R3m_smoothness_beyond_proximity_completion**: supported
- **R4_closure_beyond_proximity**: supported
- **R4m_closure_beyond_proximity_completion**: supported
- **R5_how_much_memory_and_smooth_solve**: unresolved
- **R5_how_much_memory_and_convex_solve**: unresolved

## Ratio estimands (ratio of sums; joint scene bootstrap)

| estimand | families | estimate | 95% interval | denominator interval | meaning |
|---|---|---:|---|---|---|
| share_memory | unfamiliar_pooled | 0.388 | [0.329, 0.452] | [1610242.0, 2097272.4] | replication of 7.7A: share of the network's box hidden-region excess over the family oracle in the memory category (2) |
| share_predictive | unfamiliar_pooled | 0.249 | [0.198, 0.303] | [1610242.0, 2097272.4] | replication: share in category 3 |
| share_never_seen | unfamiliar_pooled | 0.363 | [0.298, 0.428] | [1610242.0, 2097272.4] | replication: share in category 4 |
| removed_hidden_hybrid | unfamiliar_pooled | 0.293 | [0.235, 0.356] | [1610242.0, 2097272.4] | replication of the 7.7A headline (box categories 2-4, memory + network) |
| removed_strip_hybrid | unfamiliar_pooled | 0.292 | [0.239, 0.352] | [2198350.4, 2815252.1] | fraction of the network's whole-strip excess over the oracle removed by hybrid (proper region: defined by the validity mask only) |
| removed_strip_near | unfamiliar_pooled | 0.450 | [0.384, 0.515] | [2198350.4, 2815252.1] | fraction of the network's whole-strip excess over the oracle removed by near (proper region: defined by the validity mask only) |
| removed_strip_smooth | unfamiliar_pooled | 0.545 | [0.487, 0.601] | [2198350.4, 2815252.1] | CO-HEADLINE: fraction of the network's whole-strip excess over the oracle removed by smooth (proper region: defined by the validity mask only) |
| removed_strip_convex | unfamiliar_pooled | 0.478 | [0.413, 0.539] | [2198350.4, 2815252.1] | CO-HEADLINE: fraction of the network's whole-strip excess over the oracle removed by convex (proper region: defined by the validity mask only) |
| added_strip_near | unfamiliar_pooled | 0.158 | [0.115, 0.197] | [2198350.4, 2815252.1] | what near adds beyond memory: (hybrid - near) squared error over the network's strip excess (equals removed_strip_near - removed_strip_hybrid); report next to R5 |
| added_strip_smooth | unfamiliar_pooled | 0.252 | [0.213, 0.290] | [2198350.4, 2815252.1] | what smooth adds beyond memory: (hybrid - smooth) squared error over the network's strip excess (equals removed_strip_smooth - removed_strip_hybrid); report next to R5 |
| added_strip_convex | unfamiliar_pooled | 0.185 | [0.142, 0.224] | [2198350.4, 2815252.1] | what convex adds beyond memory: (hybrid - convex) squared error over the network's strip excess (equals removed_strip_convex - removed_strip_hybrid); report next to R5 |
| removed_completion_near | unfamiliar_pooled | 0.137 | [0.049, 0.216] | [929475.3, 1349630.3] | mechanism: fraction of the network's category 3+4 excess removed by near (box region, selected with the true position) |
| removed_completion_smooth | unfamiliar_pooled | 0.339 | [0.269, 0.405] | [929475.3, 1349630.3] | mechanism: fraction of the network's category 3+4 excess removed by smooth (box region, selected with the true position) |
| removed_completion_convex | unfamiliar_pooled | 0.193 | [0.110, 0.268] | [929475.3, 1349630.3] | mechanism: fraction of the network's category 3+4 excess removed by convex (box region, selected with the true position) |
| removed_completion_near_perfect | unfamiliar_pooled | 0.181 | [0.093, 0.262] | [929475.3, 1349630.3] | mechanism: fraction of the network's category 3+4 excess removed by near_perfect (box region, selected with the true position) |
| removed_completion_smooth_perfect | unfamiliar_pooled | 0.467 | [0.403, 0.526] | [929475.3, 1349630.3] | mechanism: fraction of the network's category 3+4 excess removed by smooth_perfect (box region, selected with the true position) |
| removed_completion_convex_perfect | unfamiliar_pooled | 0.250 | [0.166, 0.326] | [929475.3, 1349630.3] | mechanism: fraction of the network's category 3+4 excess removed by convex_perfect (box region, selected with the true position) |
| removed_hidden_smooth | unfamiliar_pooled | 0.518 | [0.457, 0.577] | [1610242.0, 2097272.4] | box categories 2-4 removed by smooth (comparable with the 7.7A headline) |
| removed_hidden_convex | unfamiliar_pooled | 0.428 | [0.354, 0.498] | [1610242.0, 2097272.4] | box categories 2-4 removed by convex (comparable with the 7.7A headline) |
| removed_strip_smooth_shape_unfamiliar | shape_unfamiliar | 0.764 | [0.732, 0.794] | [1391042.8, 1769791.5] | strip ratio for smooth, shape_unfamiliar families |
| removed_strip_smooth_size_or_motion | size_or_motion | 0.169 | [0.074, 0.258] | [780167.4, 1058796.3] | strip ratio for smooth, size_or_motion families |
| removed_strip_convex_shape_unfamiliar | shape_unfamiliar | 0.737 | [0.709, 0.765] | [1391042.8, 1769791.5] | strip ratio for convex, shape_unfamiliar families |
| removed_strip_convex_size_or_motion | size_or_motion | 0.031 | [-0.075, 0.136] | [780167.4, 1058796.3] | strip ratio for convex, size_or_motion families |
| removed_completion_smooth_shape_unfamiliar | shape_unfamiliar | 0.715 | [0.678, 0.757] | [508265.8, 752364.6] | completion ratio for smooth, shape_unfamiliar families |
| removed_completion_smooth_size_or_motion | size_or_motion | -0.133 | [-0.242, -0.037] | [404475.6, 601850.6] | completion ratio for smooth, size_or_motion families |
| removed_completion_convex_shape_unfamiliar | shape_unfamiliar | 0.662 | [0.631, 0.693] | [508265.8, 752364.6] | completion ratio for convex, shape_unfamiliar families |
| removed_completion_convex_size_or_motion | size_or_motion | -0.396 | [-0.524, -0.280] | [404475.6, 601850.6] | completion ratio for convex, size_or_motion families |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | metric | condition | result | scenes |
|---|---|---|---|---|---|---|---|---:|
| P1_smooth_vs_network | primary (practical): negative = the smoothness prior beats the learned network where memory is silent | smooth − hybrid | unfamiliar_pooled | strip | brier | all | -0.00739 [-0.00888, -0.00587] | 192 |
| P2_convex_vs_network | primary (practical): negative = the closure prior beats the learned network where memory is silent | convex − hybrid | unfamiliar_pooled | strip | brier | all | -0.00562 [-0.00695, -0.00424] | 192 |
| P3_smooth_vs_near | primary (structure): negative = smoothness adds to proximity | smooth − near | unfamiliar_pooled | strip | brier | all | -0.00255 [-0.00305, -0.00207] | 192 |
| P4_convex_vs_near | primary (structure): negative = closure adds to proximity | convex − near | unfamiliar_pooled | strip | brier | all | -0.00078 [-0.00101, -0.00058] | 192 |
| P3_completion | structure, mechanism (categories 3+4) | smooth − near | unfamiliar_pooled | completion | brier | all | -0.05963 [-0.06988, -0.05095] | 110 |
| P4_completion | structure, mechanism (categories 3+4) | convex − near | unfamiliar_pooled | completion | brier | all | -0.00832 [-0.01083, -0.00564] | 110 |
| P3_far | structure, mechanism (hidden background away from the object) | smooth − near | unfamiliar_pooled | far | brier | all | -0.00040 [-0.00062, -0.00016] | 192 |
| P4_far | structure, mechanism (hidden background away from the object) | convex − near | unfamiliar_pooled | far | brier | all | -0.00007 [-0.00012, -0.00002] | 192 |
| P1_completion | mechanism | smooth − hybrid | unfamiliar_pooled | completion | brier | all | -0.14867 [-0.17740, -0.12106] | 110 |
| P1_predictive | mechanism | smooth − hybrid | unfamiliar_pooled | predictive | brier | all | -0.15008 [-0.18091, -0.11976] | 102 |
| P1_never_seen | mechanism | smooth − hybrid | unfamiliar_pooled | never_seen | brier | all | -0.10761 [-0.13806, -0.07708] | 73 |
| P1_far | mechanism | smooth − hybrid | unfamiliar_pooled | far | brier | all | -0.00273 [-0.00331, -0.00218] | 192 |
| P2_completion | mechanism | convex − hybrid | unfamiliar_pooled | completion | brier | all | -0.09736 [-0.12718, -0.06671] | 110 |
| P2_predictive | mechanism | convex − hybrid | unfamiliar_pooled | predictive | brier | all | -0.09868 [-0.12963, -0.06666] | 102 |
| P2_never_seen | mechanism | convex − hybrid | unfamiliar_pooled | never_seen | brier | all | -0.08184 [-0.11151, -0.05170] | 73 |
| P2_far | mechanism | convex − hybrid | unfamiliar_pooled | far | brier | all | -0.00241 [-0.00295, -0.00188] | 192 |
| P1_completion_balanced | co-reported (balanced Brier; improper, for comparability with Stage 7.7A) | smooth − hybrid | unfamiliar_pooled | completion | balanced_brier | all | -0.07938 [-0.10066, -0.05978] | 99 |
| P2_completion_balanced | co-reported (balanced Brier; improper, for comparability with Stage 7.7A) | convex − hybrid | unfamiliar_pooled | completion | balanced_brier | all | -0.07632 [-0.09813, -0.05534] | 99 |
| N1_near_vs_network | reference: proximity alone vs the learned network | near − hybrid | unfamiliar_pooled | strip | brier | all | -0.00484 [-0.00606, -0.00359] | 192 |
| N1_completion | reference, mechanism | near − hybrid | unfamiliar_pooled | completion | brier | all | -0.08904 [-0.11836, -0.06003] | 110 |
| S1_smooth_vs_convex | secondary | smooth − convex | unfamiliar_pooled | strip | brier | all | -0.00177 [-0.00216, -0.00140] | 192 |
| S1_completion | secondary, mechanism | smooth − convex | unfamiliar_pooled | completion | brier | all | -0.05131 [-0.06317, -0.04108] | 110 |
| P1_shape_unfamiliar | secondary (family group) | smooth − hybrid | shape_unfamiliar | strip | brier | all | -0.01468 [-0.01709, -0.01221] | 192 |
| P2_shape_unfamiliar | secondary (family group) | convex − hybrid | shape_unfamiliar | strip | brier | all | -0.01354 [-0.01575, -0.01127] | 192 |
| P3_shape_unfamiliar | secondary (family group) | smooth − near | shape_unfamiliar | strip | brier | all | -0.00127 [-0.00159, -0.00097] | 192 |
| P4_shape_unfamiliar | secondary (family group) | convex − near | shape_unfamiliar | strip | brier | all | -0.00013 [-0.00018, -0.00009] | 192 |
| P1_size_or_motion | secondary (family group) | smooth − hybrid | size_or_motion | strip | brier | all | -0.00010 [-0.00113, +0.00091] | 192 |
| P2_size_or_motion | secondary (family group) | convex − hybrid | size_or_motion | strip | brier | all | +0.00230 [+0.00122, +0.00350] | 192 |
| P3_size_or_motion | secondary (family group) | smooth − near | size_or_motion | strip | brier | all | -0.00383 [-0.00475, -0.00296] | 192 |
| P4_size_or_motion | secondary (family group) | convex − near | size_or_motion | strip | brier | all | -0.00143 [-0.00186, -0.00105] | 192 |
| P1_familiar | secondary (per family) | smooth − hybrid | familiar | strip | brier | all | +0.00819 [+0.00627, +0.01023] | 192 |
| P1_polygons | secondary (per family) | smooth − hybrid | polygons | strip | brier | all | -0.00910 [-0.01115, -0.00717] | 192 |
| P1_scale_10 | secondary (per family) | smooth − hybrid | scale_10 | strip | brier | all | -0.00631 [-0.00772, -0.00494] | 192 |
| P1_scale_20 | secondary (per family) | smooth − hybrid | scale_20 | strip | brier | all | -0.00157 [-0.00340, +0.00038] | 192 |
| P1_geometry | secondary (per family) | smooth − hybrid | geometry | strip | brier | all | -0.01677 [-0.01995, -0.01360] | 192 |
| P1_motion | secondary (per family) | smooth − hybrid | motion | strip | brier | all | +0.00757 [+0.00588, +0.00932] | 192 |
| P1_combined | secondary (per family) | smooth − hybrid | combined | strip | brier | all | -0.01816 [-0.02161, -0.01486] | 192 |
| P2_familiar | secondary (per family) | convex − hybrid | familiar | strip | brier | all | +0.01029 [+0.00809, +0.01265] | 192 |
| P2_polygons | secondary (per family) | convex − hybrid | polygons | strip | brier | all | -0.00840 [-0.01031, -0.00656] | 192 |
| P2_scale_10 | secondary (per family) | convex − hybrid | scale_10 | strip | brier | all | -0.00549 [-0.00678, -0.00420] | 192 |
| P2_scale_20 | secondary (per family) | convex − hybrid | scale_20 | strip | brier | all | +0.00328 [+0.00102, +0.00568] | 192 |
| P2_geometry | secondary (per family) | convex − hybrid | geometry | strip | brier | all | -0.01550 [-0.01845, -0.01262] | 192 |
| P2_motion | secondary (per family) | convex − hybrid | motion | strip | brier | all | +0.00910 [+0.00728, +0.01091] | 192 |
| P2_combined | secondary (per family) | convex − hybrid | combined | strip | brier | all | -0.01671 [-0.01970, -0.01375] | 192 |
| P1_clean | secondary (clean water) | smooth − hybrid | unfamiliar_pooled | strip | brier | clean | -0.00882 [-0.01054, -0.00707] | 192 |
| P2_clean | secondary (clean water) | convex − hybrid | unfamiliar_pooled | strip | brier | clean | -0.00618 [-0.00762, -0.00467] | 192 |
| P1_high | secondary (high water) | smooth − hybrid | unfamiliar_pooled | strip | brier | high | -0.00443 [-0.00570, -0.00317] | 192 |
| P2_high | secondary (high water) | convex − hybrid | unfamiliar_pooled | strip | brier | high | -0.00440 [-0.00554, -0.00323] | 192 |
| C1_smooth_perfect_vs_network | ceiling (privileged evidence) | smooth_perfect − hybrid_perfect | unfamiliar_pooled | strip | brier | all | -0.00885 [-0.01058, -0.00706] | 192 |
| C2_convex_perfect_vs_network | ceiling (privileged evidence) | convex_perfect − hybrid_perfect | unfamiliar_pooled | strip | brier | all | -0.00630 [-0.00778, -0.00472] | 192 |
| C3_smooth_perfect_vs_near_perfect | ceiling, structure | smooth_perfect − near_perfect | unfamiliar_pooled | strip | brier | all | -0.00367 [-0.00434, -0.00299] | 192 |
| C4_convex_perfect_vs_near_perfect | ceiling, structure | convex_perfect − near_perfect | unfamiliar_pooled | strip | brier | all | -0.00113 [-0.00140, -0.00088] | 192 |
| C1_completion | ceiling, mechanism | smooth_perfect − hybrid_perfect | unfamiliar_pooled | completion | brier | all | -0.16716 [-0.19949, -0.13547] | 110 |
| C2_completion | ceiling, mechanism | convex_perfect − hybrid_perfect | unfamiliar_pooled | completion | brier | all | -0.10847 [-0.13963, -0.07628] | 110 |
| E1_smooth_evidence_cost | cost of estimated evidence (perception + alignment); positive = estimated evidence costs accuracy | smooth − smooth_perfect | unfamiliar_pooled | completion | brier | all | +0.01797 [+0.00966, +0.02601] | 110 |
| E2_convex_evidence_cost | cost of estimated evidence | convex − convex_perfect | unfamiliar_pooled | completion | brier | all | +0.01059 [+0.00654, +0.01461] | 110 |

## familiar: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.0196 / 0.948 / 0.020 | 0.0611 / 0.837 / 0.008 | 0.0933 / 0.780 / 0.036 | 0.0552 / 0.862 / 0.017 | 0.0398 / 0.903 / 0.014 | 0.0013 / n/a / 0.001 | 0.0061 / 0.903 / 0.001 |
| hybrid | 0.0448 / 0.890 / 0.017 | 0.0632 / 0.832 / 0.008 | 0.1171 / 0.739 / 0.034 | 0.0648 / 0.843 / 0.016 | 0.0540 / 0.871 / 0.015 | 0.0014 / n/a / 0.001 | 0.0080 / 0.871 / 0.002 |
| near | 0.0491 / 0.878 / 0.022 | 0.2800 / 0.437 / 0.295 | 0.3304 / 0.292 / 0.147 | 0.2944 / 0.424 / 0.272 | 0.1836 / 0.616 / 0.142 | 0.0027 / n/a / 0.000 | 0.0196 / 0.616 / 0.004 |
| smooth | 0.0495 / 0.879 / 0.021 | 0.2185 / 0.494 / 0.104 | 0.2671 / 0.408 / 0.086 | 0.2275 / 0.503 / 0.112 | 0.1482 / 0.664 / 0.072 | 0.0021 / n/a / 0.001 | 0.0162 / 0.664 / 0.003 |
| convex | 0.0498 / 0.884 / 0.023 | 0.2618 / 0.446 / 0.214 | 0.3089 / 0.315 / 0.117 | 0.2747 / 0.438 / 0.205 | 0.1724 / 0.622 / 0.105 | 0.0027 / n/a / 0.000 | 0.0183 / 0.622 / 0.003 |
| hybrid_perfect | 0.0000 / 1.000 / 0.000 | 0.0611 / 0.837 / 0.008 | 0.0933 / 0.780 / 0.036 | 0.0552 / 0.862 / 0.017 | 0.0360 / 0.908 / 0.009 | 0.0013 / n/a / 0.001 | 0.0057 / 0.908 / 0.001 |
| near_perfect | 0.0000 / 1.000 / 0.000 | 0.2831 / 0.449 / 0.334 | 0.3249 / 0.283 / 0.168 | 0.2949 / 0.431 / 0.306 | 0.1701 / 0.646 / 0.151 | 0.0028 / n/a / 0.000 | 0.0180 / 0.646 / 0.004 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.1994 / 0.616 / 0.136 | 0.2360 / 0.491 / 0.107 | 0.2036 / 0.621 / 0.145 | 0.1216 / 0.758 / 0.085 | 0.0019 / n/a / 0.001 | 0.0129 / 0.758 / 0.003 |
| convex_perfect | 0.0000 / 1.000 / 0.000 | 0.2593 / 0.471 / 0.248 | 0.2976 / 0.319 / 0.130 | 0.2688 / 0.458 / 0.233 | 0.1559 / 0.660 / 0.109 | 0.0025 / n/a / 0.000 | 0.0163 / 0.660 / 0.003 |
| family_oracle | 0.0037 / 0.977 / 0.002 | 0.0543 / 0.848 / 0.000 | 0.0745 / 0.799 / 0.005 | 0.0445 / 0.876 / 0.002 | 0.0306 / 0.915 / 0.002 | 0.0010 / n/a / 0.000 | 0.0048 / 0.915 / 0.000 |

## polygons: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3245 / 0.868 / 0.372 | 0.3120 / 0.721 / 0.325 | 0.3128 / 0.461 / 0.277 | 0.3332 / 0.662 / 0.342 | 0.3434 / 0.755 / 0.368 | 0.0063 / n/a / 0.005 | 0.0310 / 0.755 / 0.027 |
| hybrid | 0.0348 / 0.816 / 0.021 | 0.3110 / 0.717 / 0.322 | 0.3093 / 0.430 / 0.264 | 0.3309 / 0.647 / 0.334 | 0.1927 / 0.728 / 0.186 | 0.0045 / n/a / 0.003 | 0.0193 / 0.728 / 0.014 |
| near | 0.0243 / 0.804 / 0.008 | 0.1322 / 0.515 / 0.080 | 0.1704 / 0.229 / 0.058 | 0.1463 / 0.454 / 0.080 | 0.0911 / 0.607 / 0.044 | 0.0027 / n/a / 0.000 | 0.0114 / 0.607 / 0.003 |
| smooth | 0.0239 / 0.803 / 0.008 | 0.0901 / 0.420 / 0.021 | 0.1525 / 0.228 / 0.030 | 0.1062 / 0.384 / 0.026 | 0.0709 / 0.568 / 0.018 | 0.0024 / n/a / 0.000 | 0.0102 / 0.568 / 0.002 |
| convex | 0.0242 / 0.804 / 0.008 | 0.1206 / 0.494 / 0.044 | 0.1624 / 0.226 / 0.040 | 0.1347 / 0.439 / 0.047 | 0.0852 / 0.598 / 0.027 | 0.0026 / n/a / 0.000 | 0.0109 / 0.598 / 0.002 |
| hybrid_perfect | 0.0000 / 1.000 / 0.000 | 0.3120 / 0.721 / 0.325 | 0.3128 / 0.461 / 0.277 | 0.3332 / 0.662 / 0.342 | 0.1840 / 0.781 / 0.184 | 0.0046 / n/a / 0.003 | 0.0183 / 0.781 / 0.014 |
| near_perfect | 0.0000 / 1.000 / 0.000 | 0.1358 / 0.521 / 0.084 | 0.1554 / 0.243 / 0.047 | 0.1437 / 0.468 / 0.079 | 0.0818 / 0.659 / 0.040 | 0.0024 / n/a / 0.000 | 0.0098 / 0.659 / 0.002 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.0811 / 0.504 / 0.020 | 0.1292 / 0.282 / 0.013 | 0.0911 / 0.469 / 0.019 | 0.0552 / 0.660 / 0.011 | 0.0020 / n/a / 0.000 | 0.0080 / 0.660 / 0.001 |
| convex_perfect | 0.0000 / 1.000 / 0.000 | 0.1166 / 0.517 / 0.043 | 0.1421 / 0.247 / 0.023 | 0.1243 / 0.467 / 0.041 | 0.0719 / 0.658 / 0.020 | 0.0022 / n/a / 0.000 | 0.0090 / 0.658 / 0.001 |
| family_oracle | 0.0003 / 0.972 / 0.000 | 0.0348 / 0.789 / 0.002 | 0.0735 / 0.576 / 0.001 | 0.0420 / 0.745 / 0.001 | 0.0278 / 0.827 / 0.001 | 0.0003 / n/a / 0.000 | 0.0039 / 0.827 / 0.000 |

## scale_10: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4196 / 0.926 / 0.595 | 0.4102 / 0.764 / 0.515 | 0.3776 / 0.498 / 0.379 | 0.4078 / 0.708 / 0.508 | 0.4250 / 0.786 / 0.555 | 0.0115 / n/a / 0.010 | 0.0258 / 0.786 / 0.022 |
| hybrid | 0.0690 / 0.853 / 0.039 | 0.4120 / 0.755 / 0.511 | 0.3846 / 0.465 / 0.355 | 0.4110 / 0.690 / 0.497 | 0.2564 / 0.753 / 0.288 | 0.0075 / n/a / 0.006 | 0.0177 / 0.753 / 0.012 |
| near | 0.0581 / 0.834 / 0.025 | 0.2669 / 0.487 / 0.300 | 0.3064 / 0.233 / 0.137 | 0.2775 / 0.431 / 0.266 | 0.1807 / 0.584 / 0.154 | 0.0039 / n/a / 0.001 | 0.0128 / 0.584 / 0.003 |
| smooth | 0.0571 / 0.832 / 0.019 | 0.2105 / 0.437 / 0.083 | 0.2849 / 0.256 / 0.072 | 0.2285 / 0.404 / 0.088 | 0.1534 / 0.571 / 0.059 | 0.0031 / n/a / 0.001 | 0.0114 / 0.571 / 0.002 |
| convex | 0.0592 / 0.837 / 0.025 | 0.2510 / 0.473 / 0.183 | 0.2934 / 0.234 / 0.096 | 0.2616 / 0.422 / 0.168 | 0.1719 / 0.579 / 0.099 | 0.0038 / n/a / 0.001 | 0.0122 / 0.579 / 0.003 |
| hybrid_perfect | 0.0000 / 1.000 / 0.000 | 0.4102 / 0.764 / 0.515 | 0.3776 / 0.498 / 0.379 | 0.4078 / 0.708 / 0.508 | 0.2371 / 0.797 / 0.282 | 0.0074 / n/a / 0.006 | 0.0163 / 0.797 / 0.012 |
| near_perfect | 0.0000 / 1.000 / 0.000 | 0.2639 / 0.503 / 0.330 | 0.2810 / 0.245 / 0.145 | 0.2676 / 0.448 / 0.290 | 0.1594 / 0.629 / 0.157 | 0.0035 / n/a / 0.000 | 0.0108 / 0.629 / 0.003 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.1904 / 0.545 / 0.101 | 0.2388 / 0.320 / 0.047 | 0.1994 / 0.506 / 0.095 | 0.1219 / 0.669 / 0.058 | 0.0025 / n/a / 0.000 | 0.0087 / 0.669 / 0.001 |
| convex_perfect | 0.0000 / 1.000 / 0.000 | 0.2393 / 0.506 / 0.205 | 0.2613 / 0.256 / 0.091 | 0.2431 / 0.454 / 0.182 | 0.1459 / 0.633 / 0.096 | 0.0032 / n/a / 0.000 | 0.0099 / 0.633 / 0.002 |
| family_oracle | 0.0025 / 0.986 / 0.002 | 0.0836 / 0.779 / 0.001 | 0.1663 / 0.551 / 0.001 | 0.0993 / 0.731 / 0.000 | 0.0671 / 0.808 / 0.001 | 0.0005 / n/a / 0.000 | 0.0049 / 0.808 / 0.000 |

## scale_20: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2519 / 0.372 / 0.008 | 0.2689 / 0.350 / 0.001 | 0.2864 / 0.368 / 0.010 | 0.2882 / 0.357 / 0.004 | 0.2922 / 0.342 / 0.004 | 0.0006 / n/a / 0.000 | 0.0396 / 0.342 / 0.001 |
| hybrid | 0.0458 / 0.891 / 0.014 | 0.2699 / 0.348 / 0.001 | 0.2923 / 0.358 / 0.011 | 0.2910 / 0.352 / 0.004 | 0.1814 / 0.612 / 0.009 | 0.0007 / n/a / 0.000 | 0.0261 / 0.612 / 0.001 |
| near | 0.0461 / 0.892 / 0.018 | 0.2815 / 0.440 / 0.275 | 0.3490 / 0.266 / 0.148 | 0.3142 / 0.415 / 0.259 | 0.1982 / 0.615 / 0.133 | 0.0029 / n/a / 0.000 | 0.0320 / 0.615 / 0.006 |
| smooth | 0.0471 / 0.895 / 0.017 | 0.2008 / 0.565 / 0.096 | 0.2621 / 0.446 / 0.119 | 0.2249 / 0.558 / 0.121 | 0.1494 / 0.704 / 0.083 | 0.0028 / n/a / 0.003 | 0.0246 / 0.704 / 0.006 |
| convex | 0.0463 / 0.896 / 0.018 | 0.2553 / 0.474 / 0.222 | 0.3244 / 0.297 / 0.124 | 0.2880 / 0.449 / 0.221 | 0.1838 / 0.631 / 0.107 | 0.0029 / n/a / 0.000 | 0.0294 / 0.631 / 0.005 |
| hybrid_perfect | 0.0000 / 1.000 / 0.000 | 0.2689 / 0.350 / 0.001 | 0.2864 / 0.368 / 0.010 | 0.2882 / 0.357 / 0.004 | 0.1665 / 0.643 / 0.002 | 0.0005 / n/a / 0.000 | 0.0236 / 0.643 / 0.000 |
| near_perfect | 0.0000 / 1.000 / 0.000 | 0.2806 / 0.457 / 0.319 | 0.3482 / 0.263 / 0.168 | 0.3136 / 0.428 / 0.296 | 0.1840 / 0.648 / 0.143 | 0.0030 / n/a / 0.000 | 0.0299 / 0.648 / 0.006 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.1701 / 0.698 / 0.131 | 0.2420 / 0.546 / 0.156 | 0.1974 / 0.690 / 0.164 | 0.1205 / 0.806 / 0.103 | 0.0030 / n/a / 0.003 | 0.0198 / 0.806 / 0.007 |
| convex_perfect | 0.0000 / 1.000 / 0.000 | 0.2501 / 0.504 / 0.263 | 0.3191 / 0.310 / 0.142 | 0.2823 / 0.476 / 0.257 | 0.1674 / 0.672 / 0.114 | 0.0027 / n/a / 0.000 | 0.0268 / 0.672 / 0.005 |
| family_oracle | 0.0004 / 1.000 / 0.001 | 0.0194 / 0.940 / 0.000 | 0.0191 / 0.934 / 0.000 | 0.0124 / 0.959 / 0.000 | 0.0089 / 0.971 / 0.000 | 0.0009 / n/a / 0.000 | 0.0026 / 0.971 / 0.000 |

## geometry: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4962 / 0.814 / 0.556 | 0.4511 / 0.640 / 0.467 | 0.3880 / 0.376 / 0.362 | 0.4657 / 0.587 / 0.478 | 0.5013 / 0.684 / 0.534 | 0.0164 / n/a / 0.015 | 0.0498 / 0.684 / 0.046 |
| hybrid | 0.0543 / 0.781 / 0.041 | 0.4479 / 0.633 / 0.462 | 0.3748 / 0.347 / 0.343 | 0.4575 / 0.568 / 0.466 | 0.2663 / 0.657 / 0.262 | 0.0092 / n/a / 0.008 | 0.0282 / 0.657 / 0.023 |
| near | 0.0354 / 0.773 / 0.020 | 0.1387 / 0.473 / 0.105 | 0.1669 / 0.254 / 0.076 | 0.1508 / 0.441 / 0.105 | 0.0972 / 0.567 / 0.060 | 0.0036 / n/a / 0.001 | 0.0126 / 0.567 / 0.005 |
| smooth | 0.0349 / 0.769 / 0.020 | 0.0994 / 0.285 / 0.040 | 0.1576 / 0.196 / 0.056 | 0.1164 / 0.282 / 0.049 | 0.0797 / 0.476 / 0.034 | 0.0032 / n/a / 0.001 | 0.0114 / 0.476 / 0.003 |
| convex | 0.0354 / 0.773 / 0.020 | 0.1439 / 0.455 / 0.088 | 0.1697 / 0.239 / 0.065 | 0.1556 / 0.422 / 0.089 | 0.0997 / 0.556 / 0.052 | 0.0035 / n/a / 0.001 | 0.0127 / 0.556 / 0.005 |
| hybrid_perfect | 0.0000 / 1.000 / 0.000 | 0.4511 / 0.640 / 0.467 | 0.3880 / 0.376 / 0.362 | 0.4657 / 0.587 / 0.478 | 0.2511 / 0.736 / 0.252 | 0.0089 / n/a / 0.007 | 0.0264 / 0.736 / 0.022 |
| near_perfect | 0.0000 / 1.000 / 0.000 | 0.1349 / 0.508 / 0.099 | 0.1533 / 0.282 / 0.052 | 0.1432 / 0.485 / 0.094 | 0.0785 / 0.659 / 0.044 | 0.0029 / n/a / 0.000 | 0.0101 / 0.659 / 0.003 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.0818 / 0.323 / 0.020 | 0.1388 / 0.223 / 0.029 | 0.0962 / 0.327 / 0.025 | 0.0547 / 0.570 / 0.013 | 0.0023 / n/a / 0.000 | 0.0084 / 0.570 / 0.001 |
| convex_perfect | 0.0000 / 1.000 / 0.000 | 0.1347 / 0.497 / 0.081 | 0.1528 / 0.266 / 0.038 | 0.1426 / 0.470 / 0.074 | 0.0783 / 0.650 / 0.035 | 0.0026 / n/a / 0.000 | 0.0099 / 0.650 / 0.003 |
| family_oracle | 0.0003 / 0.985 / 0.000 | 0.0332 / 0.748 / 0.000 | 0.0710 / 0.546 / 0.001 | 0.0405 / 0.718 / 0.000 | 0.0264 / 0.805 / 0.000 | 0.0002 / n/a / 0.000 | 0.0036 / 0.805 / 0.000 |

## motion: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.0453 / 0.910 / 0.035 | 0.0607 / 0.836 / 0.022 | 0.1158 / 0.759 / 0.064 | 0.0717 / 0.840 / 0.033 | 0.0562 / 0.879 / 0.027 | 0.0022 / n/a / 0.002 | 0.0093 / 0.879 / 0.003 |
| hybrid | 0.0628 / 0.867 / 0.029 | 0.0634 / 0.833 / 0.023 | 0.1395 / 0.715 / 0.060 | 0.0819 / 0.820 / 0.032 | 0.0676 / 0.852 / 0.028 | 0.0019 / n/a / 0.001 | 0.0103 / 0.852 / 0.003 |
| near | 0.0654 / 0.849 / 0.028 | 0.2910 / 0.433 / 0.297 | 0.3057 / 0.302 / 0.154 | 0.2996 / 0.417 / 0.264 | 0.1823 / 0.619 / 0.130 | 0.0030 / n/a / 0.001 | 0.0206 / 0.619 / 0.005 |
| smooth | 0.0671 / 0.850 / 0.031 | 0.2245 / 0.492 / 0.109 | 0.2645 / 0.402 / 0.104 | 0.2372 / 0.494 / 0.121 | 0.1496 / 0.668 / 0.075 | 0.0028 / n/a / 0.002 | 0.0179 / 0.668 / 0.004 |
| convex | 0.0672 / 0.856 / 0.033 | 0.2701 / 0.461 / 0.228 | 0.2838 / 0.321 / 0.115 | 0.2783 / 0.440 / 0.205 | 0.1719 / 0.629 / 0.098 | 0.0031 / n/a / 0.001 | 0.0194 / 0.629 / 0.004 |
| hybrid_perfect | 0.0000 / 1.000 / 0.000 | 0.0607 / 0.836 / 0.022 | 0.1158 / 0.759 / 0.064 | 0.0717 / 0.840 / 0.033 | 0.0425 / 0.900 / 0.015 | 0.0017 / n/a / 0.001 | 0.0073 / 0.900 / 0.002 |
| near_perfect | 0.0000 / 1.000 / 0.000 | 0.2945 / 0.428 / 0.331 | 0.2821 / 0.335 / 0.198 | 0.2955 / 0.423 / 0.294 | 0.1600 / 0.659 / 0.130 | 0.0027 / n/a / 0.000 | 0.0176 / 0.659 / 0.004 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.2037 / 0.594 / 0.132 | 0.2133 / 0.539 / 0.114 | 0.2082 / 0.615 / 0.147 | 0.1146 / 0.769 / 0.078 | 0.0023 / n/a / 0.002 | 0.0132 / 0.769 / 0.003 |
| convex_perfect | 0.0000 / 1.000 / 0.000 | 0.2664 / 0.472 / 0.261 | 0.2561 / 0.364 / 0.141 | 0.2675 / 0.460 / 0.231 | 0.1465 / 0.676 / 0.094 | 0.0024 / n/a / 0.000 | 0.0159 / 0.676 / 0.003 |
| family_oracle | 0.0025 / 0.994 / 0.002 | 0.0463 / 0.866 / 0.011 | 0.0641 / 0.825 / 0.012 | 0.0430 / 0.883 / 0.008 | 0.0284 / 0.921 / 0.004 | 0.0009 / n/a / 0.000 | 0.0046 / 0.921 / 0.001 |

## combined: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4896 / 0.733 / 0.542 | 0.4487 / 0.588 / 0.466 | 0.4092 / 0.400 / 0.388 | 0.4614 / 0.555 / 0.470 | 0.4957 / 0.650 / 0.529 | 0.0172 / n/a / 0.016 | 0.0541 / 0.650 / 0.050 |
| hybrid | 0.0789 / 0.755 / 0.059 | 0.4449 / 0.581 / 0.461 | 0.3979 / 0.376 / 0.369 | 0.4535 / 0.539 / 0.458 | 0.2584 / 0.643 / 0.248 | 0.0100 / n/a / 0.009 | 0.0302 / 0.643 / 0.025 |
| near | 0.0477 / 0.738 / 0.025 | 0.1479 / 0.439 / 0.113 | 0.1567 / 0.295 / 0.090 | 0.1556 / 0.431 / 0.109 | 0.1010 / 0.572 / 0.062 | 0.0037 / n/a / 0.001 | 0.0134 / 0.572 / 0.006 |
| smooth | 0.0468 / 0.733 / 0.024 | 0.1115 / 0.276 / 0.045 | 0.1375 / 0.215 / 0.053 | 0.1208 / 0.283 / 0.050 | 0.0846 / 0.494 / 0.037 | 0.0032 / n/a / 0.001 | 0.0121 / 0.494 / 0.004 |
| convex | 0.0479 / 0.737 / 0.024 | 0.1527 / 0.422 / 0.093 | 0.1613 / 0.282 / 0.080 | 0.1603 / 0.414 / 0.092 | 0.1033 / 0.563 / 0.055 | 0.0035 / n/a / 0.001 | 0.0135 / 0.563 / 0.005 |
| hybrid_perfect | 0.0000 / 1.000 / 0.000 | 0.4487 / 0.588 / 0.466 | 0.4092 / 0.400 / 0.388 | 0.4614 / 0.555 / 0.470 | 0.2343 / 0.738 / 0.233 | 0.0094 / n/a / 0.008 | 0.0270 / 0.738 / 0.023 |
| near_perfect | 0.0000 / 1.000 / 0.000 | 0.1422 / 0.469 / 0.107 | 0.1363 / 0.327 / 0.067 | 0.1455 / 0.471 / 0.097 | 0.0744 / 0.675 / 0.042 | 0.0026 / n/a / 0.000 | 0.0096 / 0.675 / 0.003 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.0941 / 0.312 / 0.026 | 0.1079 / 0.239 / 0.019 | 0.0989 / 0.324 / 0.026 | 0.0529 / 0.602 / 0.012 | 0.0020 / n/a / 0.000 | 0.0078 / 0.602 / 0.001 |
| convex_perfect | 0.0000 / 1.000 / 0.000 | 0.1418 / 0.455 / 0.084 | 0.1378 / 0.313 / 0.054 | 0.1451 / 0.455 / 0.077 | 0.0743 / 0.667 / 0.033 | 0.0023 / n/a / 0.000 | 0.0095 / 0.667 / 0.003 |
| family_oracle | 0.0007 / 0.974 / 0.000 | 0.0387 / 0.723 / 0.003 | 0.0513 / 0.602 / 0.002 | 0.0416 / 0.715 / 0.002 | 0.0251 / 0.814 / 0.001 | 0.0002 / n/a / 0.000 | 0.0034 / 0.814 / 0.000 |

## unfamiliar_pooled: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3116 / 0.723 / 0.312 | 0.3018 / 0.584 / 0.264 | 0.3030 / 0.528 / 0.240 | 0.3155 / 0.567 / 0.274 | 0.3417 / 0.678 / 0.326 | 0.0090 / n/a / 0.008 | 0.0349 / 0.678 / 0.025 |
| hybrid | 0.0550 / 0.822 / 0.032 | 0.3011 / 0.581 / 0.262 | 0.3035 / 0.501 / 0.229 | 0.3150 / 0.553 / 0.267 | 0.1793 / 0.724 / 0.148 | 0.0056 / n/a / 0.004 | 0.0220 / 0.724 / 0.013 |
| near | 0.0457 / 0.806 / 0.021 | 0.2109 / 0.499 / 0.219 | 0.2310 / 0.334 / 0.143 | 0.2260 / 0.477 / 0.216 | 0.1298 / 0.646 / 0.096 | 0.0033 / n/a / 0.001 | 0.0171 / 0.646 / 0.005 |
| smooth | 0.0458 / 0.806 / 0.020 | 0.1510 / 0.450 / 0.072 | 0.1959 / 0.357 / 0.092 | 0.1663 / 0.441 / 0.084 | 0.1041 / 0.633 / 0.050 | 0.0029 / n/a / 0.001 | 0.0146 / 0.633 / 0.003 |
| convex | 0.0462 / 0.810 / 0.022 | 0.2024 / 0.498 / 0.165 | 0.2217 / 0.338 / 0.113 | 0.2176 / 0.476 / 0.166 | 0.1251 / 0.645 / 0.073 | 0.0032 / n/a / 0.001 | 0.0164 / 0.645 / 0.004 |
| hybrid_perfect | 0.0000 / 1.000 / 0.000 | 0.3018 / 0.584 / 0.264 | 0.3030 / 0.528 / 0.240 | 0.3155 / 0.567 / 0.274 | 0.1610 / 0.792 / 0.138 | 0.0054 / n/a / 0.004 | 0.0198 / 0.792 / 0.012 |
| near_perfect | 0.0000 / 1.000 / 0.000 | 0.2116 / 0.511 / 0.241 | 0.2168 / 0.358 / 0.148 | 0.2231 / 0.498 / 0.233 | 0.1111 / 0.716 / 0.090 | 0.0029 / n/a / 0.000 | 0.0146 / 0.716 / 0.004 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.1353 / 0.539 / 0.083 | 0.1694 / 0.445 / 0.093 | 0.1484 / 0.539 / 0.095 | 0.0780 / 0.739 / 0.044 | 0.0023 / n/a / 0.001 | 0.0110 / 0.739 / 0.002 |
| convex_perfect | 0.0000 / 1.000 / 0.000 | 0.1956 / 0.522 / 0.182 | 0.2015 / 0.373 / 0.112 | 0.2071 / 0.508 / 0.179 | 0.1033 / 0.720 / 0.065 | 0.0026 / n/a / 0.000 | 0.0135 / 0.720 / 0.003 |
| family_oracle | 0.0010 / 0.987 / 0.001 | 0.0386 / 0.826 / 0.004 | 0.0517 / 0.756 / 0.003 | 0.0406 / 0.819 / 0.002 | 0.0258 / 0.887 / 0.001 | 0.0005 / n/a / 0.000 | 0.0039 / 0.887 / 0.000 |

## shape_unfamiliar: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4500 / 0.785 / 0.502 | 0.4116 / 0.635 / 0.425 | 0.4141 / 0.470 / 0.400 | 0.4201 / 0.608 / 0.430 | 0.4619 / 0.725 / 0.497 | 0.0133 / n/a / 0.012 | 0.0450 / 0.725 / 0.041 |
| hybrid | 0.0578 / 0.772 / 0.040 | 0.4081 / 0.630 / 0.420 | 0.4028 / 0.440 / 0.382 | 0.4140 / 0.591 / 0.420 | 0.2163 / 0.698 / 0.209 | 0.0079 / n/a / 0.006 | 0.0259 / 0.698 / 0.021 |
| near | 0.0391 / 0.757 / 0.020 | 0.1436 / 0.479 / 0.102 | 0.1606 / 0.326 / 0.087 | 0.1509 / 0.453 / 0.098 | 0.0894 / 0.619 / 0.052 | 0.0033 / n/a / 0.001 | 0.0125 / 0.619 / 0.005 |
| smooth | 0.0385 / 0.753 / 0.019 | 0.1039 / 0.335 / 0.038 | 0.1393 / 0.263 / 0.053 | 0.1145 / 0.321 / 0.041 | 0.0734 / 0.559 / 0.029 | 0.0029 / n/a / 0.001 | 0.0112 / 0.559 / 0.003 |
| convex | 0.0391 / 0.756 / 0.020 | 0.1432 / 0.461 / 0.077 | 0.1616 / 0.315 / 0.073 | 0.1502 / 0.436 / 0.076 | 0.0892 / 0.611 / 0.043 | 0.0032 / n/a / 0.001 | 0.0124 / 0.611 / 0.004 |
| hybrid_perfect | 0.0000 / 1.000 / 0.000 | 0.4116 / 0.635 / 0.425 | 0.4141 / 0.470 / 0.400 | 0.4201 / 0.608 / 0.430 | 0.1982 / 0.789 / 0.198 | 0.0076 / n/a / 0.006 | 0.0239 / 0.789 / 0.020 |
| near_perfect | 0.0000 / 1.000 / 0.000 | 0.1410 / 0.498 / 0.099 | 0.1424 / 0.361 / 0.065 | 0.1441 / 0.487 / 0.090 | 0.0694 / 0.715 / 0.037 | 0.0026 / n/a / 0.000 | 0.0098 / 0.715 / 0.003 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.0885 / 0.383 / 0.024 | 0.1114 / 0.306 / 0.023 | 0.0954 / 0.379 / 0.023 | 0.0482 / 0.668 / 0.011 | 0.0021 / n/a / 0.000 | 0.0080 / 0.668 / 0.001 |
| convex_perfect | 0.0000 / 1.000 / 0.000 | 0.1343 / 0.488 / 0.070 | 0.1387 / 0.352 / 0.048 | 0.1373 / 0.476 / 0.064 | 0.0664 / 0.710 / 0.026 | 0.0024 / n/a / 0.000 | 0.0094 / 0.710 / 0.002 |
| family_oracle | 0.0005 / 0.973 / 0.000 | 0.0376 / 0.739 / 0.002 | 0.0513 / 0.645 / 0.001 | 0.0413 / 0.732 / 0.001 | 0.0235 / 0.844 / 0.000 | 0.0003 / n/a / 0.000 | 0.0037 / 0.844 / 0.000 |

## size_or_motion: plain Brier / object recall / false-positive rate by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | hidden | far | strip |
|---|---|---|---|---|---|---|---|
| v2_temporal | 0.1930 / 0.702 / 0.144 | 0.2220 / 0.592 / 0.133 | 0.2190 / 0.576 / 0.111 | 0.2361 / 0.583 / 0.147 | 0.2313 / 0.656 / 0.162 | 0.0048 / n/a / 0.004 | 0.0249 / 0.656 / 0.008 |
| hybrid | 0.0560 / 0.871 / 0.025 | 0.2235 / 0.589 / 0.133 | 0.2304 / 0.549 / 0.104 | 0.2410 / 0.571 / 0.144 | 0.1457 / 0.757 / 0.088 | 0.0034 / n/a / 0.003 | 0.0181 / 0.757 / 0.005 |
| near | 0.0552 / 0.859 / 0.023 | 0.2762 / 0.480 / 0.309 | 0.2989 / 0.321 / 0.181 | 0.2944 / 0.455 / 0.294 | 0.1692 / 0.661 / 0.133 | 0.0033 / n/a / 0.001 | 0.0218 / 0.661 / 0.005 |
| smooth | 0.0561 / 0.860 / 0.023 | 0.2037 / 0.522 / 0.104 | 0.2536 / 0.425 / 0.127 | 0.2209 / 0.511 / 0.118 | 0.1351 / 0.698 / 0.069 | 0.0029 / n/a / 0.002 | 0.0180 / 0.698 / 0.004 |
| convex | 0.0564 / 0.864 / 0.025 | 0.2581 / 0.497 / 0.230 | 0.2790 / 0.343 / 0.141 | 0.2766 / 0.470 / 0.225 | 0.1598 / 0.668 / 0.099 | 0.0033 / n/a / 0.001 | 0.0204 / 0.668 / 0.004 |
| hybrid_perfect | 0.0000 / 1.000 / 0.000 | 0.2220 / 0.592 / 0.133 | 0.2190 / 0.576 / 0.111 | 0.2361 / 0.583 / 0.147 | 0.1260 / 0.802 / 0.078 | 0.0032 / n/a / 0.002 | 0.0157 / 0.802 / 0.005 |
| near_perfect | 0.0000 / 1.000 / 0.000 | 0.2781 / 0.487 / 0.350 | 0.2855 / 0.340 / 0.210 | 0.2926 / 0.467 / 0.329 | 0.1504 / 0.705 / 0.136 | 0.0031 / n/a / 0.000 | 0.0194 / 0.705 / 0.004 |
| smooth_perfect | 0.0000 / 1.000 / 0.000 | 0.1843 / 0.638 / 0.134 | 0.2223 / 0.543 / 0.147 | 0.1985 / 0.635 / 0.151 | 0.1059 / 0.796 / 0.075 | 0.0026 / n/a / 0.002 | 0.0139 / 0.796 / 0.004 |
| convex_perfect | 0.0000 / 1.000 / 0.000 | 0.2523 / 0.520 / 0.267 | 0.2593 / 0.377 / 0.161 | 0.2668 / 0.497 / 0.255 | 0.1378 / 0.718 / 0.098 | 0.0028 / n/a / 0.000 | 0.0176 / 0.718 / 0.003 |
| family_oracle | 0.0015 / 0.995 / 0.002 | 0.0437 / 0.880 / 0.005 | 0.0556 / 0.838 / 0.005 | 0.0436 / 0.877 / 0.003 | 0.0286 / 0.923 / 0.002 | 0.0008 / n/a / 0.000 | 0.0041 / 0.923 / 0.000 |

## Hidden object pixels by category (share of hidden object pixels)

| family | memory | predictive | never seen |
|---|---:|---:|---:|
| familiar | 0.264 | 0.245 | 0.492 |
| polygons | 0.240 | 0.232 | 0.528 |
| scale_10 | 0.246 | 0.232 | 0.522 |
| scale_20 | 0.284 | 0.240 | 0.476 |
| geometry | 0.249 | 0.228 | 0.523 |
| motion | 0.333 | 0.262 | 0.405 |
| combined | 0.340 | 0.268 | 0.392 |

## Diagnostics (means over scenes and shapes)

| family | condition | answered_by_prior_est | answered_by_prior_perfect | evidence_frames_est | evidence_frames_perfect | exact_offset_est |
|---|---|---:|---:|---:|---:|---:|
| familiar | clean | 0.894 | 0.902 | 0.956 | 0.959 | 0.977 |
| familiar | low | 0.894 | 0.902 | 0.956 | 0.959 | 0.977 |
| familiar | high | 0.781 | 0.902 | 0.931 | 0.959 | 0.737 |
| polygons | clean | 0.796 | 0.800 | 0.911 | 0.912 | 0.985 |
| polygons | low | 0.796 | 0.800 | 0.911 | 0.912 | 0.985 |
| polygons | high | 0.621 | 0.800 | 0.858 | 0.912 | 0.770 |
| scale_10 | clean | 0.749 | 0.763 | 0.902 | 0.908 | 0.974 |
| scale_10 | low | 0.749 | 0.763 | 0.902 | 0.908 | 0.974 |
| scale_10 | high | 0.603 | 0.763 | 0.868 | 0.908 | 0.769 |
| scale_20 | clean | 0.959 | 0.963 | 0.979 | 0.982 | 0.985 |
| scale_20 | low | 0.959 | 0.963 | 0.979 | 0.982 | 0.985 |
| scale_20 | high | 0.878 | 0.963 | 0.955 | 0.982 | 0.776 |
| geometry | clean | 0.770 | 0.773 | 0.899 | 0.900 | 0.985 |
| geometry | low | 0.770 | 0.773 | 0.899 | 0.900 | 0.985 |
| geometry | high | 0.534 | 0.773 | 0.796 | 0.900 | 0.735 |
| motion | clean | 0.889 | 0.896 | 0.954 | 0.955 | 0.951 |
| motion | low | 0.889 | 0.896 | 0.954 | 0.955 | 0.951 |
| motion | high | 0.745 | 0.896 | 0.918 | 0.955 | 0.740 |
| combined | clean | 0.767 | 0.773 | 0.904 | 0.904 | 0.966 |
| combined | low | 0.767 | 0.773 | 0.904 | 0.904 | 0.966 |
| combined | high | 0.515 | 0.773 | 0.792 | 0.904 | 0.705 |

## Calibration (familiar validation data only)

| prior | isotonic bins | validation Brier | base-rate Brier | unknown pixels | object rate |
|---|---:|---:|---:|---:|---:|
| near | 51 | 0.0241 | 0.0358 | 1977140 | 0.0371 |
| smooth | 513 | 0.0200 | 0.0358 | 1977140 | 0.0371 |
| convex | 423 | 0.0217 | 0.0358 | 1977140 | 0.0371 |
| near_perfect | 49 | 0.0253 | 0.0390 | 2020213 | 0.0407 |
| smooth_perfect | 306 | 0.0175 | 0.0390 | 2020213 | 0.0407 |
| convex_perfect | 415 | 0.0220 | 0.0390 | 2020213 | 0.0407 |

Memory calibration (Stage 7.7A, reproduced): intensity weights [56.43413529298248, -10.076346669653644], alpha 0.01.
Device: mps. Protected files verified unchanged: 1511.
