# Stage 7.7D executed report — hypothesis verification against later-revealed evidence

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7d/README.md`. 120 scenes × 8 families × 2 shapes × 3 conditions, seed 775300. eta = 3.0. Primary metric: plain Brier; primary region: the whole hidden strip; primary pool: all eight families.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_mixture_beats_library**: null
- **R2_verification_beats_averaging**: supported
- **R3_mixture_beats_every_source**: not_supported
- **R4_separate_arbitration_study**: needed
- **R5_how_much**: most

Best source by family (PRIVILEGED, in-sample): {'familiar': 'hybrid', 'polygons': 'smooth', 'scale_10': 'library', 'scale_20': 'library', 'geometry': 'smooth', 'motion': 'hybrid', 'combined': 'smooth', 'compositions': 'library'}

## Ratio estimands

| estimand | families | estimate | 95% interval | meaning |
|---|---|---:|---|---|
| removed_strip_hybrid | all_families | 0.320 | [0.261, 0.394] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid, all eight families |
| removed_strip_hybrid_broad | all_families | 0.645 | [0.592, 0.705] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid_broad, all eight families |
| removed_strip_smooth | all_families | 0.634 | [0.588, 0.687] | fraction of the familiar network's whole-strip excess over the oracle removed by smooth, all eight families |
| removed_strip_library | all_families | 0.683 | [0.643, 0.733] | fraction of the familiar network's whole-strip excess over the oracle removed by library, all eight families |
| removed_strip_uniform | all_families | 0.682 | [0.644, 0.729] | fraction of the familiar network's whole-strip excess over the oracle removed by uniform, all eight families |
| removed_strip_ftl | all_families | 0.637 | [0.589, 0.695] | fraction of the familiar network's whole-strip excess over the oracle removed by ftl, all eight families |
| removed_strip_mixture | all_families | 0.684 | [0.645, 0.732] | CO-HEADLINE: fraction of the familiar network's whole-strip excess over the oracle removed by mixture, all eight families |
| removed_strip_best_source_by_family | all_families | 0.744 | [0.706, 0.787] | fraction of the familiar network's whole-strip excess over the oracle removed by best_source_by_family, all eight families |
| removed_strip_library_unfamiliar | unfamiliar_pooled | 0.722 | [0.685, 0.767] | same, six unfamiliar families |
| removed_strip_uniform_unfamiliar | unfamiliar_pooled | 0.711 | [0.675, 0.754] | same, six unfamiliar families |
| removed_strip_mixture_unfamiliar | unfamiliar_pooled | 0.711 | [0.674, 0.755] | same, six unfamiliar families |
| arbitration_closure | all_families | 0.037 | [-0.010, 0.081] | DECISION: share of the gap between plain averaging and the PRIVILEGED per-family best source that verified trust closes (all eight families) |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | condition | result | scenes |
|---|---|---|---|---|---|---|---:|
| P1_mixture_vs_library | primary (practical): negative = verified trust beats the best single source of Stage 7.7C | mixture − library | all_families | strip | all | -0.00010 [-0.00026, +0.00006] | 120 |
| P2_mixture_vs_uniform | primary (the test of verification): negative = trust from verification beats plain averaging | mixture − uniform | all_families | strip | all | -0.00011 [-0.00019, -0.00004] | 120 |
| P3_mixture_vs_hybrid | stricter rule: the mixture beats every single source | mixture − hybrid | all_families | strip | all | -0.00918 [-0.01122, -0.00706] | 120 |
| P3_mixture_vs_hybrid_broad | stricter rule: the mixture beats every single source | mixture − hybrid_broad | all_families | strip | all | -0.00076 [-0.00115, -0.00041] | 120 |
| P3_mixture_vs_smooth | stricter rule: the mixture beats every single source | mixture − smooth | all_families | strip | all | -0.00125 [-0.00183, -0.00075] | 120 |
| P1_strip_verified | mechanism: where verification has information | mixture − library | all_families | strip_verified | all | -0.00044 [-0.00098, +0.00003] | 59 |
| P1_strip_unverified | mechanism: where verification has information | mixture − library | all_families | strip_unverified | all | -0.00021 [-0.00052, +0.00006] | 120 |
| P1_completion | mechanism: where verification has information | mixture − library | all_families | completion | all | -0.00233 [-0.00574, +0.00124] | 73 |
| P1_completion_verified | mechanism: where verification has information | mixture − library | all_families | completion_verified | all | -0.01068 [-0.01983, -0.00058] | 56 |
| P2_strip_verified | mechanism: where verification has information | mixture − uniform | all_families | strip_verified | all | -0.00041 [-0.00097, +0.00007] | 59 |
| P2_strip_unverified | mechanism: where verification has information | mixture − uniform | all_families | strip_unverified | all | -0.00003 [-0.00009, +0.00002] | 120 |
| P2_completion | mechanism: where verification has information | mixture − uniform | all_families | completion | all | -0.00318 [-0.00513, -0.00132] | 73 |
| P2_completion_verified | mechanism: where verification has information | mixture − uniform | all_families | completion_verified | all | -0.00792 [-0.01498, -0.00042] | 56 |
| P1_unfamiliar_pooled | secondary (family group) | mixture − library | unfamiliar_pooled | strip | all | +0.00024 [+0.00009, +0.00041] | 120 |
| P2_unfamiliar_pooled | secondary (family group) | mixture − uniform | unfamiliar_pooled | strip | all | -0.00008 [-0.00016, +0.00001] | 120 |
| P1_shape_unfamiliar | secondary (family group) | mixture − library | shape_unfamiliar | strip | all | +0.00041 [+0.00023, +0.00059] | 120 |
| P2_shape_unfamiliar | secondary (family group) | mixture − uniform | shape_unfamiliar | strip | all | -0.00039 [-0.00052, -0.00027] | 120 |
| P1_size_or_motion | secondary (family group) | mixture − library | size_or_motion | strip | all | +0.00007 [-0.00020, +0.00036] | 120 |
| P2_size_or_motion | secondary (family group) | mixture − uniform | size_or_motion | strip | all | +0.00024 [+0.00007, +0.00042] | 120 |
| P1_held_out_compositions | secondary (family group) | mixture − library | held_out_compositions | strip | all | +0.00022 [-0.00013, +0.00057] | 120 |
| P2_held_out_compositions | secondary (family group) | mixture − uniform | held_out_compositions | strip | all | -0.00006 [-0.00021, +0.00011] | 120 |
| F_hybrid_familiar | secondary: cost of arbitration on familiar shapes | mixture − hybrid | familiar | strip | all | +0.00250 [+0.00153, +0.00372] | 120 |
| F_library_familiar | secondary: cost of arbitration on familiar shapes | mixture − library | familiar | strip | all | -0.00242 [-0.00328, -0.00163] | 120 |
| F_uniform_familiar | secondary: cost of arbitration on familiar shapes | mixture − uniform | familiar | strip | all | -0.00037 [-0.00056, -0.00021] | 120 |
| S1_mixture_vs_leader | secondary: exponential weights vs follow-the-leader | mixture − ftl | all_families | strip | all | -0.00088 [-0.00124, -0.00055] | 120 |
| S2_mixture_vs_best_by_family | secondary: gap to the PRIVILEGED per-family best source (chosen in-sample) | mixture − best_source_by_family | all_families | strip | all | +0.00138 [+0.00103, +0.00174] | 120 |
| P1_clean | secondary (clean water; verification uses perception) | mixture − library | all_families | strip | clean | +0.00008 [-0.00010, +0.00027] | 120 |
| P2_clean | secondary (clean water; verification uses perception) | mixture − uniform | all_families | strip | clean | -0.00020 [-0.00031, -0.00010] | 120 |
| P1_high | secondary (high water; verification uses perception) | mixture − library | all_families | strip | high | -0.00045 [-0.00075, -0.00017] | 120 |
| P2_high | secondary (high water; verification uses perception) | mixture − uniform | all_families | strip | high | +0.00006 [-0.00005, +0.00019] | 120 |

## familiar: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.0197 | 0.0205 | 0.0486 | 0.0301 | 0.0008 | 0.0035 | 0.0049 | 0.0006 | 0.0372 | 0.0017 |
| hybrid | 0.0398 | 0.0265 | 0.0627 | 0.0370 | 0.0008 | 0.0048 | 0.0059 | 0.0030 | 0.0425 | 0.0133 |
| hybrid_broad | 0.0415 | 0.1818 | 0.2094 | 0.1879 | 0.0006 | 0.0107 | 0.0167 | 0.0112 | 0.1989 | 0.1446 |
| smooth | 0.0413 | 0.2213 | 0.2103 | 0.2139 | 0.0012 | 0.0125 | 0.0212 | 0.0130 | 0.2347 | 0.1680 |
| library | 0.0417 | 0.1704 | 0.1727 | 0.1667 | 0.0004 | 0.0097 | 0.0153 | 0.0093 | 0.1756 | 0.1291 |
| uniform | 0.0406 | 0.1109 | 0.1274 | 0.1135 | 0.0005 | 0.0077 | 0.0117 | 0.0069 | 0.1235 | 0.0809 |
| ftl | 0.0406 | 0.0948 | 0.1324 | 0.1063 | 0.0006 | 0.0076 | 0.0119 | 0.0052 | 0.1290 | 0.0444 |
| mixture | 0.0405 | 0.0967 | 0.1192 | 0.1013 | 0.0004 | 0.0073 | 0.0116 | 0.0052 | 0.1230 | 0.0469 |
| family_oracle | 0.0000 | 0.0135 | 0.0257 | 0.0165 | 0.0005 | 0.0020 | 0.0030 | 0.0000 | 0.0220 | 0.0000 |
| best_source_by_family | 0.0398 | 0.0265 | 0.0627 | 0.0370 | 0.0008 | 0.0048 | 0.0059 | 0.0030 | 0.0425 | 0.0133 |

## polygons: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3336 | 0.3843 | 0.3813 | 0.3935 | 0.0043 | 0.0289 | 0.0356 | 0.0418 | 0.3823 | 0.3817 |
| hybrid | 0.0416 | 0.3799 | 0.3746 | 0.3891 | 0.0029 | 0.0179 | 0.0271 | 0.0234 | 0.3779 | 0.3814 |
| hybrid_broad | 0.0270 | 0.0633 | 0.1098 | 0.0779 | 0.0005 | 0.0058 | 0.0084 | 0.0044 | 0.0870 | 0.0536 |
| smooth | 0.0275 | 0.0701 | 0.0994 | 0.0771 | 0.0005 | 0.0058 | 0.0089 | 0.0051 | 0.0897 | 0.0630 |
| library | 0.0285 | 0.0696 | 0.1044 | 0.0798 | 0.0005 | 0.0057 | 0.0085 | 0.0049 | 0.0883 | 0.0639 |
| uniform | 0.0286 | 0.0875 | 0.1188 | 0.0972 | 0.0007 | 0.0064 | 0.0095 | 0.0058 | 0.1050 | 0.0784 |
| ftl | 0.0288 | 0.0919 | 0.1457 | 0.1096 | 0.0008 | 0.0073 | 0.0107 | 0.0052 | 0.1225 | 0.0662 |
| mixture | 0.0280 | 0.0778 | 0.1150 | 0.0896 | 0.0006 | 0.0061 | 0.0095 | 0.0048 | 0.1029 | 0.0615 |
| family_oracle | 0.0009 | 0.0147 | 0.0230 | 0.0161 | 0.0002 | 0.0015 | 0.0025 | 0.0000 | 0.0230 | 0.0000 |
| best_source_by_family | 0.0275 | 0.0701 | 0.0994 | 0.0771 | 0.0005 | 0.0058 | 0.0089 | 0.0051 | 0.0897 | 0.0630 |

## scale_10: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3850 | 0.4623 | 0.4618 | 0.4669 | 0.0104 | 0.0222 | 0.0293 | 0.0306 | 0.4440 | 0.4751 |
| hybrid | 0.0630 | 0.4635 | 0.4596 | 0.4660 | 0.0068 | 0.0148 | 0.0230 | 0.0173 | 0.4432 | 0.4751 |
| hybrid_broad | 0.0531 | 0.1657 | 0.2374 | 0.1909 | 0.0011 | 0.0069 | 0.0097 | 0.0043 | 0.1983 | 0.1292 |
| smooth | 0.0535 | 0.1689 | 0.2025 | 0.1863 | 0.0008 | 0.0069 | 0.0103 | 0.0049 | 0.2001 | 0.1417 |
| library | 0.0542 | 0.1402 | 0.1831 | 0.1536 | 0.0009 | 0.0060 | 0.0088 | 0.0040 | 0.1654 | 0.0993 |
| uniform | 0.0537 | 0.1714 | 0.2104 | 0.1865 | 0.0014 | 0.0066 | 0.0097 | 0.0049 | 0.1913 | 0.1410 |
| ftl | 0.0549 | 0.1969 | 0.2671 | 0.2160 | 0.0021 | 0.0080 | 0.0109 | 0.0067 | 0.2175 | 0.1496 |
| mixture | 0.0550 | 0.1692 | 0.2212 | 0.1872 | 0.0014 | 0.0068 | 0.0097 | 0.0060 | 0.1914 | 0.1387 |
| family_oracle | 0.0000 | 0.0367 | 0.0422 | 0.0373 | 0.0002 | 0.0017 | 0.0031 | 0.0000 | 0.0519 | 0.0000 |
| best_source_by_family | 0.0542 | 0.1402 | 0.1831 | 0.1536 | 0.0009 | 0.0060 | 0.0088 | 0.0040 | 0.1654 | 0.0993 |

## scale_20: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2441 | 0.2523 | 0.3188 | 0.2741 | 0.0003 | 0.0356 | 0.0479 | 0.0447 | 0.2941 | 0.2446 |
| hybrid | 0.0315 | 0.2528 | 0.3197 | 0.2747 | 0.0003 | 0.0228 | 0.0400 | 0.0256 | 0.2941 | 0.2493 |
| hybrid_broad | 0.0323 | 0.1857 | 0.2607 | 0.1994 | 0.0003 | 0.0179 | 0.0305 | 0.0222 | 0.2189 | 0.1750 |
| smooth | 0.0329 | 0.2028 | 0.2356 | 0.2086 | 0.0024 | 0.0192 | 0.0335 | 0.0215 | 0.2266 | 0.1893 |
| library | 0.0329 | 0.1435 | 0.1992 | 0.1484 | 0.0001 | 0.0150 | 0.0257 | 0.0176 | 0.1736 | 0.1206 |
| uniform | 0.0319 | 0.1542 | 0.2124 | 0.1633 | 0.0003 | 0.0158 | 0.0272 | 0.0181 | 0.1857 | 0.1348 |
| ftl | 0.0322 | 0.1773 | 0.2416 | 0.1888 | 0.0008 | 0.0179 | 0.0285 | 0.0210 | 0.1982 | 0.1683 |
| mixture | 0.0320 | 0.1674 | 0.2181 | 0.1739 | 0.0006 | 0.0166 | 0.0273 | 0.0202 | 0.1869 | 0.1589 |
| family_oracle | 0.0000 | 0.0045 | 0.0065 | 0.0029 | 0.0003 | 0.0007 | 0.0011 | 0.0000 | 0.0044 | 0.0000 |
| best_source_by_family | 0.0329 | 0.1435 | 0.1992 | 0.1484 | 0.0001 | 0.0150 | 0.0257 | 0.0176 | 0.1736 | 0.1206 |

## geometry: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.5162 | 0.5484 | 0.5185 | 0.5566 | 0.0157 | 0.0498 | 0.0576 | 0.0739 | 0.5363 | 0.5834 |
| hybrid | 0.0493 | 0.5416 | 0.4915 | 0.5407 | 0.0098 | 0.0293 | 0.0407 | 0.0438 | 0.5206 | 0.5817 |
| hybrid_broad | 0.0326 | 0.0898 | 0.1382 | 0.1051 | 0.0010 | 0.0076 | 0.0108 | 0.0089 | 0.1156 | 0.1004 |
| smooth | 0.0323 | 0.0758 | 0.1122 | 0.0867 | 0.0007 | 0.0067 | 0.0100 | 0.0088 | 0.0998 | 0.0910 |
| library | 0.0338 | 0.1065 | 0.1433 | 0.1154 | 0.0009 | 0.0080 | 0.0115 | 0.0100 | 0.1256 | 0.1146 |
| uniform | 0.0340 | 0.1213 | 0.1520 | 0.1304 | 0.0016 | 0.0088 | 0.0127 | 0.0110 | 0.1398 | 0.1282 |
| ftl | 0.0339 | 0.1197 | 0.1826 | 0.1414 | 0.0019 | 0.0097 | 0.0140 | 0.0104 | 0.1571 | 0.1084 |
| mixture | 0.0336 | 0.1059 | 0.1459 | 0.1187 | 0.0014 | 0.0083 | 0.0125 | 0.0100 | 0.1349 | 0.1054 |
| family_oracle | 0.0007 | 0.0194 | 0.0229 | 0.0182 | 0.0001 | 0.0015 | 0.0024 | 0.0000 | 0.0237 | 0.0000 |
| best_source_by_family | 0.0323 | 0.0758 | 0.1122 | 0.0867 | 0.0007 | 0.0067 | 0.0100 | 0.0088 | 0.0998 | 0.0910 |

## motion: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.0254 | 0.0450 | 0.0231 | 0.0329 | 0.0006 | 0.0033 | 0.0061 | 0.0005 | 0.0441 | 0.0023 |
| hybrid | 0.0413 | 0.0483 | 0.0352 | 0.0378 | 0.0006 | 0.0040 | 0.0061 | 0.0044 | 0.0469 | 0.0233 |
| hybrid_broad | 0.0432 | 0.1913 | 0.1859 | 0.1818 | 0.0007 | 0.0097 | 0.0169 | 0.0110 | 0.1933 | 0.1669 |
| smooth | 0.0423 | 0.2315 | 0.2097 | 0.2173 | 0.0013 | 0.0115 | 0.0213 | 0.0122 | 0.2300 | 0.1900 |
| library | 0.0433 | 0.1781 | 0.1557 | 0.1675 | 0.0005 | 0.0086 | 0.0152 | 0.0095 | 0.1739 | 0.1563 |
| uniform | 0.0419 | 0.1225 | 0.1062 | 0.1110 | 0.0005 | 0.0067 | 0.0116 | 0.0075 | 0.1208 | 0.0973 |
| ftl | 0.0420 | 0.1110 | 0.1071 | 0.1052 | 0.0006 | 0.0066 | 0.0117 | 0.0063 | 0.1255 | 0.0646 |
| mixture | 0.0419 | 0.1116 | 0.1007 | 0.1026 | 0.0005 | 0.0065 | 0.0117 | 0.0063 | 0.1226 | 0.0659 |
| family_oracle | 0.0001 | 0.0207 | 0.0063 | 0.0130 | 0.0002 | 0.0010 | 0.0028 | 0.0000 | 0.0210 | 0.0000 |
| best_source_by_family | 0.0413 | 0.0483 | 0.0352 | 0.0378 | 0.0006 | 0.0040 | 0.0061 | 0.0044 | 0.0469 | 0.0233 |

## combined: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.5524 | 0.5389 | 0.5196 | 0.5510 | 0.0180 | 0.0536 | 0.0631 | 0.0678 | 0.5394 | 0.5680 |
| hybrid | 0.0682 | 0.5362 | 0.5080 | 0.5446 | 0.0107 | 0.0297 | 0.0436 | 0.0382 | 0.5327 | 0.5713 |
| hybrid_broad | 0.0347 | 0.1057 | 0.1133 | 0.1024 | 0.0008 | 0.0068 | 0.0105 | 0.0080 | 0.1118 | 0.1094 |
| smooth | 0.0333 | 0.0883 | 0.1010 | 0.0860 | 0.0006 | 0.0062 | 0.0098 | 0.0075 | 0.0966 | 0.1030 |
| library | 0.0363 | 0.1175 | 0.1245 | 0.1135 | 0.0008 | 0.0073 | 0.0114 | 0.0094 | 0.1238 | 0.1362 |
| uniform | 0.0376 | 0.1313 | 0.1375 | 0.1292 | 0.0015 | 0.0083 | 0.0128 | 0.0101 | 0.1375 | 0.1390 |
| ftl | 0.0370 | 0.1309 | 0.1520 | 0.1338 | 0.0015 | 0.0085 | 0.0134 | 0.0094 | 0.1486 | 0.1220 |
| mixture | 0.0363 | 0.1177 | 0.1364 | 0.1196 | 0.0013 | 0.0079 | 0.0126 | 0.0088 | 0.1345 | 0.1150 |
| family_oracle | 0.0007 | 0.0242 | 0.0292 | 0.0212 | 0.0002 | 0.0015 | 0.0026 | 0.0000 | 0.0262 | 0.0000 |
| best_source_by_family | 0.0333 | 0.0883 | 0.1010 | 0.0860 | 0.0006 | 0.0062 | 0.0098 | 0.0075 | 0.0966 | 0.1030 |

## compositions: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.1622 | 0.1656 | 0.2315 | 0.1875 | 0.0015 | 0.0261 | 0.0330 | 0.0351 | 0.1884 | 0.1993 |
| hybrid | 0.0262 | 0.1643 | 0.2281 | 0.1857 | 0.0013 | 0.0173 | 0.0261 | 0.0215 | 0.1865 | 0.2005 |
| hybrid_broad | 0.0211 | 0.0478 | 0.1018 | 0.0606 | 0.0004 | 0.0080 | 0.0116 | 0.0082 | 0.0677 | 0.0581 |
| smooth | 0.0212 | 0.0594 | 0.0999 | 0.0655 | 0.0006 | 0.0086 | 0.0136 | 0.0089 | 0.0781 | 0.0645 |
| library | 0.0212 | 0.0493 | 0.0919 | 0.0595 | 0.0003 | 0.0077 | 0.0119 | 0.0078 | 0.0684 | 0.0582 |
| uniform | 0.0215 | 0.0514 | 0.0972 | 0.0622 | 0.0004 | 0.0080 | 0.0118 | 0.0083 | 0.0696 | 0.0596 |
| ftl | 0.0214 | 0.0585 | 0.1128 | 0.0710 | 0.0006 | 0.0089 | 0.0131 | 0.0089 | 0.0792 | 0.0665 |
| mixture | 0.0213 | 0.0503 | 0.0966 | 0.0609 | 0.0004 | 0.0079 | 0.0118 | 0.0084 | 0.0693 | 0.0614 |
| family_oracle | 0.0000 | 0.0063 | 0.0229 | 0.0105 | 0.0003 | 0.0019 | 0.0026 | 0.0000 | 0.0133 | 0.0000 |
| best_source_by_family | 0.0212 | 0.0493 | 0.0919 | 0.0595 | 0.0003 | 0.0077 | 0.0119 | 0.0078 | 0.0684 | 0.0582 |

## all_families: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2666 | 0.2526 | 0.2969 | 0.2629 | 0.0064 | 0.0279 | 0.0347 | 0.0377 | 0.2632 | 0.2732 |
| hybrid | 0.0408 | 0.2521 | 0.2932 | 0.2611 | 0.0042 | 0.0176 | 0.0266 | 0.0230 | 0.2611 | 0.2784 |
| hybrid_broad | 0.0326 | 0.1154 | 0.1553 | 0.1204 | 0.0007 | 0.0092 | 0.0144 | 0.0109 | 0.1290 | 0.1272 |
| smooth | 0.0322 | 0.1287 | 0.1531 | 0.1313 | 0.0010 | 0.0097 | 0.0161 | 0.0116 | 0.1427 | 0.1422 |
| library | 0.0331 | 0.1044 | 0.1333 | 0.1045 | 0.0006 | 0.0085 | 0.0136 | 0.0101 | 0.1149 | 0.1112 |
| uniform | 0.0330 | 0.1023 | 0.1305 | 0.1054 | 0.0009 | 0.0085 | 0.0134 | 0.0101 | 0.1143 | 0.1084 |
| ftl | 0.0329 | 0.1073 | 0.1518 | 0.1150 | 0.0011 | 0.0093 | 0.0143 | 0.0101 | 0.1256 | 0.1041 |
| mixture | 0.0327 | 0.0984 | 0.1296 | 0.1022 | 0.0008 | 0.0084 | 0.0133 | 0.0097 | 0.1135 | 0.1005 |
| family_oracle | 0.0002 | 0.0135 | 0.0156 | 0.0131 | 0.0002 | 0.0015 | 0.0025 | 0.0000 | 0.0178 | 0.0000 |
| best_source_by_family | 0.0321 | 0.0701 | 0.0932 | 0.0732 | 0.0006 | 0.0070 | 0.0109 | 0.0084 | 0.0841 | 0.0741 |

## unfamiliar_pooled: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3183 | 0.3078 | 0.3504 | 0.3159 | 0.0082 | 0.0322 | 0.0399 | 0.0425 | 0.3172 | 0.3308 |
| hybrid | 0.0436 | 0.3067 | 0.3443 | 0.3130 | 0.0052 | 0.0198 | 0.0301 | 0.0256 | 0.3139 | 0.3355 |
| hybrid_broad | 0.0338 | 0.1265 | 0.1658 | 0.1327 | 0.0007 | 0.0091 | 0.0145 | 0.0110 | 0.1413 | 0.1320 |
| smooth | 0.0334 | 0.1412 | 0.1655 | 0.1490 | 0.0011 | 0.0094 | 0.0156 | 0.0116 | 0.1592 | 0.1471 |
| library | 0.0344 | 0.1098 | 0.1392 | 0.1101 | 0.0006 | 0.0084 | 0.0135 | 0.0103 | 0.1220 | 0.1147 |
| uniform | 0.0344 | 0.1158 | 0.1444 | 0.1189 | 0.0010 | 0.0088 | 0.0139 | 0.0105 | 0.1288 | 0.1188 |
| ftl | 0.0344 | 0.1236 | 0.1709 | 0.1324 | 0.0013 | 0.0096 | 0.0149 | 0.0108 | 0.1422 | 0.1174 |
| mixture | 0.0341 | 0.1132 | 0.1441 | 0.1169 | 0.0010 | 0.0087 | 0.0139 | 0.0103 | 0.1278 | 0.1129 |
| family_oracle | 0.0003 | 0.0154 | 0.0145 | 0.0136 | 0.0002 | 0.0013 | 0.0024 | 0.0000 | 0.0188 | 0.0000 |
| best_source_by_family | 0.0334 | 0.0838 | 0.1068 | 0.0850 | 0.0006 | 0.0073 | 0.0115 | 0.0089 | 0.0982 | 0.0838 |

## shape_unfamiliar: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4860 | 0.4887 | 0.4920 | 0.5014 | 0.0127 | 0.0441 | 0.0521 | 0.0649 | 0.4872 | 0.5255 |
| hybrid | 0.0514 | 0.4845 | 0.4753 | 0.4926 | 0.0078 | 0.0256 | 0.0371 | 0.0396 | 0.4784 | 0.5263 |
| hybrid_broad | 0.0322 | 0.0902 | 0.1129 | 0.0941 | 0.0008 | 0.0067 | 0.0099 | 0.0084 | 0.1036 | 0.0989 |
| smooth | 0.0318 | 0.0807 | 0.0966 | 0.0823 | 0.0006 | 0.0062 | 0.0096 | 0.0085 | 0.0943 | 0.0969 |
| library | 0.0333 | 0.1004 | 0.1154 | 0.1018 | 0.0007 | 0.0070 | 0.0105 | 0.0095 | 0.1114 | 0.1168 |
| uniform | 0.0340 | 0.1156 | 0.1302 | 0.1180 | 0.0012 | 0.0078 | 0.0117 | 0.0105 | 0.1265 | 0.1268 |
| ftl | 0.0337 | 0.1161 | 0.1565 | 0.1272 | 0.0014 | 0.0085 | 0.0127 | 0.0097 | 0.1415 | 0.1083 |
| mixture | 0.0332 | 0.1032 | 0.1273 | 0.1085 | 0.0011 | 0.0074 | 0.0115 | 0.0092 | 0.1232 | 0.1031 |
| family_oracle | 0.0006 | 0.0207 | 0.0194 | 0.0183 | 0.0001 | 0.0015 | 0.0025 | 0.0000 | 0.0240 | 0.0000 |
| best_source_by_family | 0.0318 | 0.0807 | 0.0966 | 0.0823 | 0.0006 | 0.0062 | 0.0096 | 0.0085 | 0.0943 | 0.0969 |

## size_or_motion: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.1798 | 0.2144 | 0.2346 | 0.2197 | 0.0038 | 0.0204 | 0.0278 | 0.0242 | 0.2285 | 0.1902 |
| hybrid | 0.0392 | 0.2153 | 0.2382 | 0.2210 | 0.0026 | 0.0139 | 0.0230 | 0.0142 | 0.2291 | 0.1979 |
| hybrid_broad | 0.0383 | 0.1688 | 0.2214 | 0.1742 | 0.0007 | 0.0115 | 0.0190 | 0.0131 | 0.1852 | 0.1572 |
| smooth | 0.0381 | 0.1935 | 0.2201 | 0.1986 | 0.0015 | 0.0125 | 0.0217 | 0.0136 | 0.2106 | 0.1784 |
| library | 0.0386 | 0.1368 | 0.1724 | 0.1362 | 0.0005 | 0.0099 | 0.0166 | 0.0107 | 0.1508 | 0.1203 |
| uniform | 0.0377 | 0.1336 | 0.1656 | 0.1358 | 0.0007 | 0.0097 | 0.0162 | 0.0103 | 0.1483 | 0.1146 |
| ftl | 0.0380 | 0.1466 | 0.1923 | 0.1519 | 0.0012 | 0.0108 | 0.0170 | 0.0113 | 0.1610 | 0.1224 |
| mixture | 0.0379 | 0.1369 | 0.1689 | 0.1381 | 0.0008 | 0.0099 | 0.0162 | 0.0109 | 0.1490 | 0.1180 |
| family_oracle | 0.0001 | 0.0152 | 0.0109 | 0.0128 | 0.0002 | 0.0011 | 0.0023 | 0.0000 | 0.0188 | 0.0000 |
| best_source_by_family | 0.0379 | 0.1003 | 0.1252 | 0.1000 | 0.0006 | 0.0084 | 0.0135 | 0.0087 | 0.1153 | 0.0729 |

## held_out_compositions: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.1622 | 0.1656 | 0.2315 | 0.1875 | 0.0015 | 0.0261 | 0.0330 | 0.0351 | 0.1884 | 0.1993 |
| hybrid | 0.0262 | 0.1643 | 0.2281 | 0.1857 | 0.0013 | 0.0173 | 0.0261 | 0.0215 | 0.1865 | 0.2005 |
| hybrid_broad | 0.0211 | 0.0478 | 0.1018 | 0.0606 | 0.0004 | 0.0080 | 0.0116 | 0.0082 | 0.0677 | 0.0581 |
| smooth | 0.0212 | 0.0594 | 0.0999 | 0.0655 | 0.0006 | 0.0086 | 0.0136 | 0.0089 | 0.0781 | 0.0645 |
| library | 0.0212 | 0.0493 | 0.0919 | 0.0595 | 0.0003 | 0.0077 | 0.0119 | 0.0078 | 0.0684 | 0.0582 |
| uniform | 0.0215 | 0.0514 | 0.0972 | 0.0622 | 0.0004 | 0.0080 | 0.0118 | 0.0083 | 0.0696 | 0.0596 |
| ftl | 0.0214 | 0.0585 | 0.1128 | 0.0710 | 0.0006 | 0.0089 | 0.0131 | 0.0089 | 0.0792 | 0.0665 |
| mixture | 0.0213 | 0.0503 | 0.0966 | 0.0609 | 0.0004 | 0.0079 | 0.0118 | 0.0084 | 0.0693 | 0.0614 |
| family_oracle | 0.0000 | 0.0063 | 0.0229 | 0.0105 | 0.0003 | 0.0019 | 0.0026 | 0.0000 | 0.0133 | 0.0000 |
| best_source_by_family | 0.0212 | 0.0493 | 0.0919 | 0.0595 | 0.0003 | 0.0077 | 0.0119 | 0.0078 | 0.0684 | 0.0582 |

## Diagnostics (means over scenes and shapes)

| family | condition | verified_cells | verified_object_cells | verified_frame_fraction | self_verification_loss | final_weight_hybrid | final_weight_hybrid_broad | final_weight_smooth | final_weight_library |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| familiar | clean | 659.408 | 23.512 | 0.240 | 0.002 | 0.494 | 0.170 | 0.164 | 0.173 |
| familiar | low | 659.408 | 23.512 | 0.240 | 0.002 | 0.494 | 0.169 | 0.165 | 0.173 |
| familiar | high | 698.100 | 15.679 | 0.224 | 0.004 | 0.322 | 0.221 | 0.241 | 0.217 |
| polygons | clean | 653.612 | 7.904 | 0.182 | 0.003 | 0.164 | 0.365 | 0.261 | 0.210 |
| polygons | low | 653.612 | 7.904 | 0.182 | 0.003 | 0.163 | 0.358 | 0.267 | 0.213 |
| polygons | high | 712.546 | 4.396 | 0.152 | 0.003 | 0.177 | 0.271 | 0.281 | 0.272 |
| scale_10 | clean | 653.342 | 9.308 | 0.183 | 0.003 | 0.180 | 0.260 | 0.254 | 0.306 |
| scale_10 | low | 653.342 | 9.308 | 0.183 | 0.003 | 0.179 | 0.261 | 0.251 | 0.310 |
| scale_10 | high | 698.592 | 5.517 | 0.165 | 0.003 | 0.183 | 0.249 | 0.250 | 0.318 |
| scale_20 | clean | 667.017 | 43.883 | 0.319 | 0.010 | 0.171 | 0.232 | 0.255 | 0.342 |
| scale_20 | low | 667.017 | 43.883 | 0.319 | 0.010 | 0.169 | 0.239 | 0.250 | 0.342 |
| scale_20 | high | 685.667 | 31.142 | 0.305 | 0.008 | 0.187 | 0.264 | 0.283 | 0.267 |
| geometry | clean | 648.554 | 6.254 | 0.176 | 0.005 | 0.150 | 0.365 | 0.279 | 0.206 |
| geometry | low | 648.554 | 6.254 | 0.176 | 0.005 | 0.149 | 0.351 | 0.291 | 0.210 |
| geometry | high | 674.321 | 2.408 | 0.107 | 0.005 | 0.154 | 0.247 | 0.376 | 0.223 |
| motion | clean | 661.550 | 26.450 | 0.259 | 0.003 | 0.455 | 0.176 | 0.176 | 0.194 |
| motion | low | 661.550 | 26.450 | 0.259 | 0.002 | 0.453 | 0.176 | 0.177 | 0.194 |
| motion | high | 659.796 | 15.975 | 0.235 | 0.004 | 0.291 | 0.250 | 0.245 | 0.214 |
| combined | clean | 647.692 | 7.404 | 0.197 | 0.006 | 0.153 | 0.366 | 0.283 | 0.197 |
| combined | low | 647.692 | 7.408 | 0.197 | 0.006 | 0.153 | 0.345 | 0.302 | 0.200 |
| combined | high | 656.958 | 3.250 | 0.108 | 0.006 | 0.160 | 0.259 | 0.369 | 0.212 |
| compositions | clean | 654.583 | 11.696 | 0.206 | 0.005 | 0.183 | 0.314 | 0.247 | 0.256 |
| compositions | low | 654.583 | 11.696 | 0.206 | 0.005 | 0.183 | 0.305 | 0.254 | 0.258 |
| compositions | high | 703.583 | 7.050 | 0.166 | 0.004 | 0.184 | 0.267 | 0.296 | 0.253 |

## eta selection (validation episodes only)

grid [0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0]; Brier [0.012554, 0.012527, 0.012518, 0.012484, 0.012473, 0.01249, 0.012501, 0.012528]; selected 3.0 (interior: True); uniform 0.012611; follow-the-leader 0.013244

Device: mps. Protected files verified unchanged: 1674.
