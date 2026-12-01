# Stage 7.7E executed report — arbitration between imagination sources

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7e/README.md`. 288 scenes × 8 families × 2 shapes × 3 conditions, seed 773300. Arbiter (selected on validation): a = 0.0, b = 0.3, epsilon = 0.3333, verification off; fixed prior: a = -1.0000, epsilon = 0.1667, verification on; eta when on = 3.0. Primary metric: plain Brier; region: the whole hidden strip; pool: all eight families.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_novelty_rule_beats_no_novelty_rule**: supported
- **R2_arbiter_beats_verification_alone**: supported
- **R3_arbiter_beats_best_single_source**: supported
- **R4_arbitration_gap**: less_than_half_closed
- **R5_how_much**: most

Best source by family (PRIVILEGED, in-sample): {'familiar': 'hybrid', 'polygons': 'library', 'scale_10': 'library', 'scale_20': 'library', 'geometry': 'smooth', 'motion': 'hybrid', 'combined': 'smooth', 'compositions': 'library'}

Novelty AUROC against familiar (descriptive): {'polygons': 0.9899298389565602, 'scale_10': 0.9864744081346656, 'scale_20': 0.9873220358210729, 'geometry': 0.9913028174601457, 'motion': 0.4915491936026901, 'combined': 0.9939526111823878, 'compositions': 0.9784098491994868}

## Ratio estimands

| estimand | families | estimate | 95% interval | denominator interval | meaning |
|---|---|---:|---|---|---|
| removed_strip_hybrid | all_families | 0.389 | [0.343, 0.441] | [4.238e+06, 5.172e+06] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid |
| removed_strip_hybrid_broad | all_families | 0.669 | [0.631, 0.706] | [4.238e+06, 5.172e+06] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid_broad |
| removed_strip_smooth | all_families | 0.638 | [0.600, 0.677] | [4.238e+06, 5.172e+06] | fraction of the familiar network's whole-strip excess over the oracle removed by smooth |
| removed_strip_library | all_families | 0.693 | [0.659, 0.727] | [4.238e+06, 5.172e+06] | fraction of the familiar network's whole-strip excess over the oracle removed by library |
| removed_strip_uniform | all_families | 0.697 | [0.666, 0.728] | [4.238e+06, 5.172e+06] | fraction of the familiar network's whole-strip excess over the oracle removed by uniform |
| removed_strip_mixture | all_families | 0.697 | [0.665, 0.728] | [4.238e+06, 5.172e+06] | fraction of the familiar network's whole-strip excess over the oracle removed by mixture |
| removed_strip_fixed_prior | all_families | 0.696 | [0.664, 0.728] | [4.238e+06, 5.172e+06] | fraction of the familiar network's whole-strip excess over the oracle removed by fixed_prior |
| removed_strip_novelty_gate | all_families | 0.716 | [0.683, 0.750] | [4.238e+06, 5.172e+06] | fraction of the familiar network's whole-strip excess over the oracle removed by novelty_gate |
| removed_strip_novelty_verified | all_families | 0.709 | [0.675, 0.742] | [4.238e+06, 5.172e+06] | fraction of the familiar network's whole-strip excess over the oracle removed by novelty_verified |
| removed_strip_arbiter | all_families | 0.716 | [0.683, 0.750] | [4.238e+06, 5.172e+06] | CO-HEADLINE: fraction of the familiar network's whole-strip excess over the oracle removed by arbiter |
| removed_strip_best_source_by_family | all_families | 0.749 | [0.720, 0.779] | [4.238e+06, 5.172e+06] | fraction of the familiar network's whole-strip excess over the oracle removed by best_source_by_family |
| closure_mixture | all_families | -0.004 | [-0.048, 0.035] | [2.077e+05, 2.864e+05] | share of the gap between plain averaging and the PRIVILEGED per-family best source closed by mixture |
| closure_fixed_prior | all_families | -0.016 | [-0.069, 0.035] | [2.077e+05, 2.864e+05] | share of the gap between plain averaging and the PRIVILEGED per-family best source closed by fixed_prior |
| closure_novelty_gate | all_families | 0.373 | [0.280, 0.463] | [2.077e+05, 2.864e+05] | share of the gap between plain averaging and the PRIVILEGED per-family best source closed by novelty_gate |
| closure_novelty_verified | all_families | 0.224 | [0.124, 0.323] | [2.077e+05, 2.864e+05] | share of the gap between plain averaging and the PRIVILEGED per-family best source closed by novelty_verified |
| closure_arbiter | all_families | 0.373 | [0.280, 0.463] | [2.077e+05, 2.864e+05] | DECISION: share of the gap between plain averaging and the PRIVILEGED per-family best source closed by arbiter |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | condition | result | scenes |
|---|---|---|---|---|---|---|---:|
| A1_arbiter_vs_fixed_prior | primary (MECHANISM HEADLINE): negative = the validation-selected novelty rule beats the validation-selected rule without novelty (fixed prior; each chooses its parameters and whether to verify) | arbiter − fixed_prior | all_families | strip | all | -0.00064 [-0.00081, -0.00047] | 288 |
| A2_arbiter_vs_verification | primary: negative = the novelty-gated arbiter improves on Stage 7.7D's verification alone (uniform prior) | arbiter − mixture | all_families | strip | all | -0.00060 [-0.00076, -0.00045] | 288 |
| A3_arbiter_vs_library | primary (practical): negative = the arbiter beats the best single source | arbiter − library | all_families | strip | all | -0.00073 [-0.00090, -0.00056] | 288 |
| A4_arbiter_vs_uniform | secondary: against plain averaging | arbiter − uniform | all_families | strip | all | -0.00061 [-0.00078, -0.00046] | 288 |
| A5_verification_on_novelty_prior | secondary: does Stage 7.7D's verification add on top of the same novelty prior? (validation counterpart +0.00029: it hurt; where the gate saturates it cannot move trust between the familiar network and the broad side, but with epsilon > 0 it still reallocates among the broad sources) | novelty_verified − novelty_gate | all_families | strip | all | +0.00019 [+0.00013, +0.00025] | 288 |
| A6_novelty_gate_vs_uniform | secondary: novelty alone against averaging | novelty_gate − uniform | all_families | strip | all | -0.00061 [-0.00078, -0.00046] | 288 |
| A7_fixed_prior_vs_verification | secondary: what the validation-selected rule without novelty adds to Stage 7.7D's verification | fixed_prior − mixture | all_families | strip | all | +0.00003 [+0.00000, +0.00007] | 288 |
| A5_verification_on_novelty_prior_familiar | secondary: verification on top of the novelty prior, by family group (does it correct gate errors under shift?) | novelty_verified − novelty_gate | familiar | strip | all | +0.00052 [+0.00035, +0.00070] | 288 |
| A5_verification_on_novelty_prior_unfamiliar_pooled | secondary: verification on top of the novelty prior, by family group (does it correct gate errors under shift?) | novelty_verified − novelty_gate | unfamiliar_pooled | strip | all | +0.00015 [+0.00010, +0.00020] | 288 |
| A5_verification_on_novelty_prior_shape_unfamiliar | secondary: verification on top of the novelty prior, by family group (does it correct gate errors under shift?) | novelty_verified − novelty_gate | shape_unfamiliar | strip | all | -0.00019 [-0.00025, -0.00013] | 288 |
| A5_verification_on_novelty_prior_size_or_motion | secondary: verification on top of the novelty prior, by family group (does it correct gate errors under shift?) | novelty_verified − novelty_gate | size_or_motion | strip | all | +0.00049 [+0.00035, +0.00063] | 288 |
| A5_verification_on_novelty_prior_held_out_compositions | secondary: verification on top of the novelty prior, by family group (does it correct gate errors under shift?) | novelty_verified − novelty_gate | held_out_compositions | strip | all | +0.00011 [+0.00004, +0.00020] | 288 |
| A5_verification_on_novelty_prior_high | secondary: verification on top of the novelty prior in high water, where blur makes familiar shapes look novel | novelty_verified − novelty_gate | all_families | strip | high | +0.00036 [+0.00025, +0.00047] | 288 |
| A1_strip_unverified | mechanism | arbiter − fixed_prior | all_families | strip_unverified | all | -0.00107 [-0.00138, -0.00077] | 288 |
| A1_strip_verified | mechanism | arbiter − fixed_prior | all_families | strip_verified | all | -0.00056 [-0.00088, -0.00022] | 134 |
| A1_completion | mechanism | arbiter − fixed_prior | all_families | completion | all | -0.01536 [-0.01808, -0.01250] | 168 |
| A2_strip_unverified | mechanism | arbiter − mixture | all_families | strip_unverified | all | -0.00101 [-0.00132, -0.00071] | 288 |
| A2_strip_verified | mechanism | arbiter − mixture | all_families | strip_verified | all | -0.00048 [-0.00077, -0.00017] | 134 |
| A2_completion | mechanism | arbiter − mixture | all_families | completion | all | -0.01546 [-0.01777, -0.01304] | 168 |
| A3_strip_unverified | mechanism | arbiter − library | all_families | strip_unverified | all | -0.00155 [-0.00195, -0.00117] | 288 |
| A3_strip_verified | mechanism | arbiter − library | all_families | strip_verified | all | -0.00122 [-0.00162, -0.00081] | 134 |
| A3_completion | mechanism | arbiter − library | all_families | completion | all | -0.02096 [-0.02431, -0.01755] | 168 |
| A1_unfamiliar_pooled | secondary (family group) | arbiter − fixed_prior | unfamiliar_pooled | strip | all | -0.00058 [-0.00077, -0.00039] | 288 |
| A2_unfamiliar_pooled | secondary (family group) | arbiter − mixture | unfamiliar_pooled | strip | all | -0.00050 [-0.00068, -0.00032] | 288 |
| A3_unfamiliar_pooled | secondary (family group) | arbiter − library | unfamiliar_pooled | strip | all | -0.00029 [-0.00047, -0.00013] | 288 |
| A1_shape_unfamiliar | secondary (family group) | arbiter − fixed_prior | shape_unfamiliar | strip | all | -0.00010 [-0.00037, +0.00015] | 288 |
| A2_shape_unfamiliar | secondary (family group) | arbiter − mixture | shape_unfamiliar | strip | all | +0.00022 [-0.00004, +0.00047] | 288 |
| A3_shape_unfamiliar | secondary (family group) | arbiter − library | shape_unfamiliar | strip | all | +0.00062 [+0.00040, +0.00083] | 288 |
| A1_size_or_motion | secondary (family group) | arbiter − fixed_prior | size_or_motion | strip | all | -0.00106 [-0.00130, -0.00082] | 288 |
| A2_size_or_motion | secondary (family group) | arbiter − mixture | size_or_motion | strip | all | -0.00122 [-0.00146, -0.00098] | 288 |
| A3_size_or_motion | secondary (family group) | arbiter − library | size_or_motion | strip | all | -0.00120 [-0.00152, -0.00092] | 288 |
| A1_held_out_compositions | secondary (family group) | arbiter − fixed_prior | held_out_compositions | strip | all | -0.00006 [-0.00023, +0.00010] | 288 |
| A2_held_out_compositions | secondary (family group) | arbiter − mixture | held_out_compositions | strip | all | -0.00001 [-0.00017, +0.00015] | 288 |
| A3_held_out_compositions | secondary (family group) | arbiter − library | held_out_compositions | strip | all | +0.00001 [-0.00018, +0.00021] | 288 |
| F_arbiter_vs_hybrid_familiar | secondary: familiar shapes | arbiter − hybrid | familiar | strip | all | +0.00074 [+0.00052, +0.00096] | 288 |
| F_arbiter_vs_library_familiar | secondary: familiar shapes | arbiter − library | familiar | strip | all | -0.00406 [-0.00469, -0.00339] | 288 |
| F_arbiter_vs_mixture_familiar | secondary: familiar shapes | arbiter − mixture | familiar | strip | all | -0.00182 [-0.00215, -0.00149] | 288 |
| F_arbiter_vs_hybrid_familiar_high | secondary: familiar shapes in high water, where blur can make them look novel | arbiter − hybrid | familiar | strip | high | +0.00202 [+0.00147, +0.00266] | 288 |
| S_arbiter_vs_best_by_family | secondary: gap to the PRIVILEGED per-family best source (chosen in-sample) | arbiter − best_source_by_family | all_families | strip | all | +0.00072 [+0.00055, +0.00088] | 288 |
| A1_clean | secondary (clean water) | arbiter − fixed_prior | all_families | strip | clean | -0.00065 [-0.00084, -0.00047] | 288 |
| A2_clean | secondary (clean water) | arbiter − mixture | all_families | strip | clean | -0.00063 [-0.00080, -0.00046] | 288 |
| A3_clean | secondary (clean water) | arbiter − library | all_families | strip | clean | -0.00063 [-0.00081, -0.00045] | 288 |
| A1_high | secondary (high water) | arbiter − fixed_prior | all_families | strip | high | -0.00062 [-0.00080, -0.00043] | 288 |
| A2_high | secondary (high water) | arbiter − mixture | all_families | strip | high | -0.00055 [-0.00073, -0.00037] | 288 |
| A3_high | secondary (high water) | arbiter − library | all_families | strip | high | -0.00092 [-0.00113, -0.00071] | 288 |

## familiar: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.0129 | 0.0519 | 0.0635 | 0.0422 | 0.0007 | 0.0041 | 0.0066 | 0.0009 | 0.0559 | 0.0050 |
| hybrid | 0.0452 | 0.0563 | 0.0865 | 0.0514 | 0.0008 | 0.0064 | 0.0081 | 0.0067 | 0.0619 | 0.0219 |
| hybrid_broad | 0.0472 | 0.1732 | 0.2283 | 0.1778 | 0.0006 | 0.0116 | 0.0169 | 0.0173 | 0.1896 | 0.1639 |
| smooth | 0.0489 | 0.2208 | 0.2483 | 0.2171 | 0.0016 | 0.0140 | 0.0226 | 0.0218 | 0.2363 | 0.2050 |
| library | 0.0485 | 0.1838 | 0.2043 | 0.1792 | 0.0005 | 0.0112 | 0.0172 | 0.0160 | 0.1905 | 0.1605 |
| uniform | 0.0464 | 0.1242 | 0.1570 | 0.1208 | 0.0006 | 0.0091 | 0.0132 | 0.0123 | 0.1339 | 0.0989 |
| mixture | 0.0464 | 0.1213 | 0.1481 | 0.1166 | 0.0005 | 0.0089 | 0.0134 | 0.0112 | 0.1356 | 0.0852 |
| fixed_prior | 0.0464 | 0.1179 | 0.1429 | 0.1127 | 0.0005 | 0.0087 | 0.0129 | 0.0109 | 0.1302 | 0.0819 |
| novelty_gate | 0.0462 | 0.0774 | 0.1058 | 0.0717 | 0.0005 | 0.0071 | 0.0095 | 0.0084 | 0.0834 | 0.0456 |
| novelty_verified | 0.0468 | 0.0917 | 0.1125 | 0.0834 | 0.0006 | 0.0076 | 0.0098 | 0.0106 | 0.0863 | 0.0761 |
| arbiter | 0.0462 | 0.0774 | 0.1058 | 0.0717 | 0.0005 | 0.0071 | 0.0095 | 0.0084 | 0.0834 | 0.0456 |
| family_oracle | 0.0007 | 0.0437 | 0.0473 | 0.0314 | 0.0006 | 0.0029 | 0.0051 | 0.0000 | 0.0443 | 0.0000 |
| best_source_by_family | 0.0452 | 0.0563 | 0.0865 | 0.0514 | 0.0008 | 0.0064 | 0.0081 | 0.0067 | 0.0619 | 0.0219 |

## polygons: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3571 | 0.3443 | 0.3592 | 0.3649 | 0.0058 | 0.0353 | 0.0398 | 0.0519 | 0.3551 | 0.3608 |
| hybrid | 0.0433 | 0.3404 | 0.3511 | 0.3590 | 0.0038 | 0.0180 | 0.0268 | 0.0284 | 0.3490 | 0.3623 |
| hybrid_broad | 0.0272 | 0.0801 | 0.1111 | 0.0865 | 0.0005 | 0.0065 | 0.0096 | 0.0072 | 0.0965 | 0.0711 |
| smooth | 0.0275 | 0.0898 | 0.1097 | 0.0923 | 0.0006 | 0.0068 | 0.0110 | 0.0097 | 0.1049 | 0.0965 |
| library | 0.0282 | 0.0849 | 0.1084 | 0.0886 | 0.0005 | 0.0066 | 0.0099 | 0.0086 | 0.0977 | 0.0887 |
| uniform | 0.0288 | 0.0970 | 0.1229 | 0.1028 | 0.0008 | 0.0072 | 0.0106 | 0.0091 | 0.1106 | 0.0947 |
| mixture | 0.0279 | 0.0903 | 0.1205 | 0.0973 | 0.0008 | 0.0070 | 0.0107 | 0.0083 | 0.1102 | 0.0816 |
| fixed_prior | 0.0282 | 0.0931 | 0.1240 | 0.1005 | 0.0008 | 0.0071 | 0.0110 | 0.0086 | 0.1142 | 0.0845 |
| novelty_gate | 0.0292 | 0.0858 | 0.1180 | 0.0915 | 0.0010 | 0.0072 | 0.0109 | 0.0091 | 0.1029 | 0.0873 |
| novelty_verified | 0.0285 | 0.0856 | 0.1163 | 0.0912 | 0.0010 | 0.0071 | 0.0110 | 0.0086 | 0.1038 | 0.0835 |
| arbiter | 0.0292 | 0.0858 | 0.1180 | 0.0915 | 0.0010 | 0.0072 | 0.0109 | 0.0091 | 0.1029 | 0.0873 |
| family_oracle | 0.0007 | 0.0285 | 0.0434 | 0.0273 | 0.0002 | 0.0022 | 0.0034 | 0.0000 | 0.0337 | 0.0000 |
| best_source_by_family | 0.0282 | 0.0849 | 0.1084 | 0.0886 | 0.0005 | 0.0066 | 0.0099 | 0.0086 | 0.0977 | 0.0887 |

## scale_10: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3934 | 0.3796 | 0.4235 | 0.4025 | 0.0131 | 0.0282 | 0.0318 | 0.0409 | 0.3850 | 0.3519 |
| hybrid | 0.0686 | 0.3828 | 0.4283 | 0.4056 | 0.0069 | 0.0157 | 0.0226 | 0.0236 | 0.3864 | 0.3558 |
| hybrid_broad | 0.0594 | 0.1992 | 0.2554 | 0.2112 | 0.0010 | 0.0078 | 0.0111 | 0.0084 | 0.2235 | 0.1432 |
| smooth | 0.0595 | 0.2204 | 0.2532 | 0.2266 | 0.0010 | 0.0082 | 0.0129 | 0.0105 | 0.2498 | 0.1591 |
| library | 0.0600 | 0.1820 | 0.2255 | 0.1879 | 0.0010 | 0.0074 | 0.0108 | 0.0086 | 0.2059 | 0.1201 |
| uniform | 0.0593 | 0.1928 | 0.2394 | 0.2019 | 0.0015 | 0.0079 | 0.0111 | 0.0089 | 0.2120 | 0.1346 |
| mixture | 0.0610 | 0.1992 | 0.2492 | 0.2089 | 0.0016 | 0.0082 | 0.0113 | 0.0109 | 0.2160 | 0.1540 |
| fixed_prior | 0.0614 | 0.1973 | 0.2504 | 0.2072 | 0.0017 | 0.0083 | 0.0113 | 0.0114 | 0.2140 | 0.1544 |
| novelty_gate | 0.0603 | 0.1864 | 0.2366 | 0.1937 | 0.0018 | 0.0081 | 0.0118 | 0.0098 | 0.2084 | 0.1330 |
| novelty_verified | 0.0621 | 0.1946 | 0.2450 | 0.2018 | 0.0019 | 0.0084 | 0.0119 | 0.0114 | 0.2110 | 0.1563 |
| arbiter | 0.0603 | 0.1864 | 0.2366 | 0.1937 | 0.0018 | 0.0081 | 0.0118 | 0.0098 | 0.2084 | 0.1330 |
| family_oracle | 0.0016 | 0.0779 | 0.1075 | 0.0736 | 0.0003 | 0.0029 | 0.0045 | 0.0000 | 0.0928 | 0.0000 |
| best_source_by_family | 0.0600 | 0.1820 | 0.2255 | 0.1879 | 0.0010 | 0.0074 | 0.0108 | 0.0086 | 0.2059 | 0.1201 |

## scale_20: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2747 | 0.2730 | 0.2740 | 0.2866 | 0.0003 | 0.0418 | 0.0521 | 0.0530 | 0.2993 | 0.2714 |
| hybrid | 0.0367 | 0.2739 | 0.2790 | 0.2885 | 0.0004 | 0.0239 | 0.0404 | 0.0282 | 0.3008 | 0.2740 |
| hybrid_broad | 0.0365 | 0.2039 | 0.2382 | 0.2135 | 0.0004 | 0.0203 | 0.0331 | 0.0248 | 0.2395 | 0.1768 |
| smooth | 0.0385 | 0.2156 | 0.2298 | 0.2154 | 0.0031 | 0.0215 | 0.0361 | 0.0238 | 0.2398 | 0.1711 |
| library | 0.0374 | 0.1639 | 0.1855 | 0.1652 | 0.0003 | 0.0172 | 0.0290 | 0.0191 | 0.1927 | 0.1400 |
| uniform | 0.0364 | 0.1723 | 0.1926 | 0.1755 | 0.0005 | 0.0176 | 0.0296 | 0.0197 | 0.2011 | 0.1423 |
| mixture | 0.0368 | 0.1856 | 0.2048 | 0.1868 | 0.0008 | 0.0187 | 0.0298 | 0.0223 | 0.2036 | 0.1617 |
| fixed_prior | 0.0369 | 0.1803 | 0.2016 | 0.1817 | 0.0007 | 0.0183 | 0.0290 | 0.0221 | 0.1969 | 0.1615 |
| novelty_gate | 0.0365 | 0.1602 | 0.1807 | 0.1620 | 0.0006 | 0.0168 | 0.0279 | 0.0190 | 0.1868 | 0.1307 |
| novelty_verified | 0.0371 | 0.1707 | 0.1922 | 0.1714 | 0.0010 | 0.0177 | 0.0280 | 0.0214 | 0.1883 | 0.1505 |
| arbiter | 0.0365 | 0.1602 | 0.1807 | 0.1620 | 0.0006 | 0.0168 | 0.0279 | 0.0190 | 0.1868 | 0.1307 |
| family_oracle | 0.0004 | 0.0179 | 0.0132 | 0.0100 | 0.0006 | 0.0019 | 0.0045 | 0.0000 | 0.0185 | 0.0000 |
| best_source_by_family | 0.0374 | 0.1639 | 0.1855 | 0.1652 | 0.0003 | 0.0172 | 0.0290 | 0.0191 | 0.1927 | 0.1400 |

## geometry: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.5374 | 0.4972 | 0.4740 | 0.5223 | 0.0186 | 0.0597 | 0.0646 | 0.0876 | 0.5033 | 0.5530 |
| hybrid | 0.0598 | 0.4864 | 0.4498 | 0.5057 | 0.0104 | 0.0288 | 0.0405 | 0.0455 | 0.4873 | 0.5495 |
| hybrid_broad | 0.0346 | 0.1036 | 0.1284 | 0.1098 | 0.0010 | 0.0081 | 0.0121 | 0.0100 | 0.1207 | 0.1139 |
| smooth | 0.0343 | 0.0945 | 0.1108 | 0.0972 | 0.0009 | 0.0075 | 0.0117 | 0.0097 | 0.1092 | 0.1073 |
| library | 0.0359 | 0.1208 | 0.1357 | 0.1238 | 0.0010 | 0.0087 | 0.0131 | 0.0132 | 0.1305 | 0.1612 |
| uniform | 0.0369 | 0.1310 | 0.1475 | 0.1362 | 0.0017 | 0.0096 | 0.0142 | 0.0131 | 0.1447 | 0.1501 |
| mixture | 0.0361 | 0.1158 | 0.1421 | 0.1237 | 0.0015 | 0.0090 | 0.0139 | 0.0110 | 0.1400 | 0.1225 |
| fixed_prior | 0.0365 | 0.1227 | 0.1491 | 0.1313 | 0.0016 | 0.0094 | 0.0148 | 0.0114 | 0.1509 | 0.1271 |
| novelty_gate | 0.0386 | 0.1160 | 0.1433 | 0.1209 | 0.0017 | 0.0094 | 0.0142 | 0.0135 | 0.1340 | 0.1421 |
| novelty_verified | 0.0378 | 0.1105 | 0.1370 | 0.1159 | 0.0016 | 0.0091 | 0.0141 | 0.0113 | 0.1331 | 0.1246 |
| arbiter | 0.0386 | 0.1160 | 0.1433 | 0.1209 | 0.0017 | 0.0094 | 0.0142 | 0.0135 | 0.1340 | 0.1421 |
| family_oracle | 0.0005 | 0.0305 | 0.0400 | 0.0278 | 0.0002 | 0.0022 | 0.0032 | 0.0000 | 0.0340 | 0.0000 |
| best_source_by_family | 0.0343 | 0.0945 | 0.1108 | 0.0972 | 0.0009 | 0.0075 | 0.0117 | 0.0097 | 0.1092 | 0.1073 |

## motion: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.0297 | 0.0463 | 0.0967 | 0.0576 | 0.0013 | 0.0067 | 0.0086 | 0.0012 | 0.0665 | 0.0037 |
| hybrid | 0.0510 | 0.0512 | 0.1094 | 0.0652 | 0.0013 | 0.0077 | 0.0091 | 0.0043 | 0.0731 | 0.0129 |
| hybrid_broad | 0.0530 | 0.1652 | 0.2220 | 0.1828 | 0.0009 | 0.0126 | 0.0176 | 0.0113 | 0.1907 | 0.1443 |
| smooth | 0.0543 | 0.1977 | 0.2470 | 0.2164 | 0.0017 | 0.0150 | 0.0229 | 0.0141 | 0.2317 | 0.1715 |
| library | 0.0540 | 0.1631 | 0.2116 | 0.1805 | 0.0007 | 0.0122 | 0.0176 | 0.0100 | 0.1888 | 0.1345 |
| uniform | 0.0520 | 0.1102 | 0.1663 | 0.1272 | 0.0008 | 0.0102 | 0.0138 | 0.0078 | 0.1367 | 0.0796 |
| mixture | 0.0520 | 0.1035 | 0.1663 | 0.1228 | 0.0007 | 0.0101 | 0.0139 | 0.0068 | 0.1389 | 0.0599 |
| fixed_prior | 0.0521 | 0.1004 | 0.1618 | 0.1194 | 0.0007 | 0.0098 | 0.0134 | 0.0066 | 0.1339 | 0.0582 |
| novelty_gate | 0.0515 | 0.0677 | 0.1256 | 0.0835 | 0.0008 | 0.0083 | 0.0103 | 0.0053 | 0.0920 | 0.0318 |
| novelty_verified | 0.0521 | 0.0766 | 0.1288 | 0.0904 | 0.0008 | 0.0086 | 0.0104 | 0.0063 | 0.0940 | 0.0528 |
| arbiter | 0.0515 | 0.0677 | 0.1256 | 0.0835 | 0.0008 | 0.0083 | 0.0103 | 0.0053 | 0.0920 | 0.0318 |
| family_oracle | 0.0012 | 0.0273 | 0.0722 | 0.0399 | 0.0008 | 0.0043 | 0.0057 | 0.0000 | 0.0472 | 0.0000 |
| best_source_by_family | 0.0510 | 0.0512 | 0.1094 | 0.0652 | 0.0013 | 0.0077 | 0.0091 | 0.0043 | 0.0731 | 0.0129 |

## combined: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.5484 | 0.4976 | 0.4382 | 0.4965 | 0.0181 | 0.0568 | 0.0634 | 0.0758 | 0.4805 | 0.5605 |
| hybrid | 0.0629 | 0.4883 | 0.4228 | 0.4852 | 0.0104 | 0.0288 | 0.0413 | 0.0336 | 0.4703 | 0.5526 |
| hybrid_broad | 0.0381 | 0.1034 | 0.1154 | 0.1074 | 0.0009 | 0.0081 | 0.0121 | 0.0067 | 0.1162 | 0.1169 |
| smooth | 0.0376 | 0.0903 | 0.1010 | 0.0949 | 0.0008 | 0.0075 | 0.0117 | 0.0058 | 0.1056 | 0.1065 |
| library | 0.0393 | 0.1179 | 0.1212 | 0.1197 | 0.0009 | 0.0086 | 0.0132 | 0.0081 | 0.1272 | 0.1551 |
| uniform | 0.0403 | 0.1283 | 0.1324 | 0.1313 | 0.0017 | 0.0095 | 0.0142 | 0.0086 | 0.1392 | 0.1471 |
| mixture | 0.0395 | 0.1159 | 0.1299 | 0.1222 | 0.0015 | 0.0091 | 0.0140 | 0.0071 | 0.1357 | 0.1199 |
| fixed_prior | 0.0398 | 0.1243 | 0.1380 | 0.1309 | 0.0016 | 0.0095 | 0.0150 | 0.0073 | 0.1468 | 0.1245 |
| novelty_gate | 0.0416 | 0.1154 | 0.1201 | 0.1170 | 0.0016 | 0.0091 | 0.0142 | 0.0081 | 0.1294 | 0.1317 |
| novelty_verified | 0.0411 | 0.1114 | 0.1185 | 0.1141 | 0.0015 | 0.0089 | 0.0140 | 0.0071 | 0.1281 | 0.1205 |
| arbiter | 0.0416 | 0.1154 | 0.1201 | 0.1170 | 0.0016 | 0.0091 | 0.0142 | 0.0081 | 0.1294 | 0.1317 |
| family_oracle | 0.0005 | 0.0195 | 0.0441 | 0.0283 | 0.0002 | 0.0024 | 0.0033 | 0.0000 | 0.0326 | 0.0000 |
| best_source_by_family | 0.0376 | 0.0903 | 0.1010 | 0.0949 | 0.0008 | 0.0075 | 0.0117 | 0.0058 | 0.1056 | 0.1065 |

## compositions: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.1893 | 0.1872 | 0.1728 | 0.1900 | 0.0014 | 0.0304 | 0.0361 | 0.0441 | 0.1944 | 0.2090 |
| hybrid | 0.0259 | 0.1866 | 0.1725 | 0.1893 | 0.0013 | 0.0168 | 0.0263 | 0.0243 | 0.1935 | 0.2116 |
| hybrid_broad | 0.0215 | 0.0728 | 0.0849 | 0.0746 | 0.0004 | 0.0090 | 0.0137 | 0.0121 | 0.0824 | 0.0822 |
| smooth | 0.0217 | 0.0861 | 0.0909 | 0.0839 | 0.0006 | 0.0099 | 0.0164 | 0.0146 | 0.0954 | 0.1024 |
| library | 0.0219 | 0.0795 | 0.0798 | 0.0776 | 0.0004 | 0.0091 | 0.0146 | 0.0138 | 0.0861 | 0.1028 |
| uniform | 0.0218 | 0.0764 | 0.0816 | 0.0762 | 0.0005 | 0.0090 | 0.0140 | 0.0126 | 0.0843 | 0.0875 |
| mixture | 0.0217 | 0.0768 | 0.0830 | 0.0768 | 0.0005 | 0.0091 | 0.0140 | 0.0129 | 0.0845 | 0.0912 |
| fixed_prior | 0.0217 | 0.0779 | 0.0835 | 0.0778 | 0.0005 | 0.0091 | 0.0142 | 0.0131 | 0.0860 | 0.0933 |
| novelty_gate | 0.0220 | 0.0743 | 0.0808 | 0.0736 | 0.0006 | 0.0091 | 0.0143 | 0.0130 | 0.0827 | 0.0871 |
| novelty_verified | 0.0219 | 0.0763 | 0.0820 | 0.0753 | 0.0006 | 0.0092 | 0.0143 | 0.0131 | 0.0834 | 0.0919 |
| arbiter | 0.0220 | 0.0743 | 0.0808 | 0.0736 | 0.0006 | 0.0091 | 0.0143 | 0.0130 | 0.0827 | 0.0871 |
| family_oracle | 0.0006 | 0.0158 | 0.0214 | 0.0148 | 0.0002 | 0.0022 | 0.0035 | 0.0000 | 0.0192 | 0.0000 |
| best_source_by_family | 0.0219 | 0.0795 | 0.0798 | 0.0776 | 0.0004 | 0.0091 | 0.0146 | 0.0138 | 0.0861 | 0.1028 |

## all_families: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2837 | 0.2588 | 0.2568 | 0.2635 | 0.0074 | 0.0329 | 0.0379 | 0.0427 | 0.2623 | 0.2708 |
| hybrid | 0.0456 | 0.2570 | 0.2555 | 0.2618 | 0.0044 | 0.0183 | 0.0269 | 0.0219 | 0.2602 | 0.2741 |
| hybrid_broad | 0.0375 | 0.1260 | 0.1407 | 0.1300 | 0.0007 | 0.0105 | 0.0158 | 0.0124 | 0.1404 | 0.1275 |
| smooth | 0.0380 | 0.1406 | 0.1469 | 0.1428 | 0.0013 | 0.0113 | 0.0182 | 0.0132 | 0.1564 | 0.1379 |
| library | 0.0382 | 0.1219 | 0.1292 | 0.1215 | 0.0007 | 0.0101 | 0.0157 | 0.0116 | 0.1320 | 0.1306 |
| uniform | 0.0380 | 0.1158 | 0.1253 | 0.1176 | 0.0010 | 0.0100 | 0.0151 | 0.0111 | 0.1276 | 0.1130 |
| mixture | 0.0379 | 0.1129 | 0.1272 | 0.1160 | 0.0010 | 0.0100 | 0.0151 | 0.0109 | 0.1279 | 0.1048 |
| fixed_prior | 0.0381 | 0.1129 | 0.1283 | 0.1159 | 0.0010 | 0.0100 | 0.0152 | 0.0110 | 0.1279 | 0.1059 |
| novelty_gate | 0.0384 | 0.0990 | 0.1087 | 0.1005 | 0.0011 | 0.0094 | 0.0141 | 0.0104 | 0.1120 | 0.0943 |
| novelty_verified | 0.0385 | 0.1022 | 0.1123 | 0.1036 | 0.0011 | 0.0096 | 0.0142 | 0.0108 | 0.1127 | 0.1019 |
| arbiter | 0.0384 | 0.0990 | 0.1087 | 0.1005 | 0.0011 | 0.0094 | 0.0141 | 0.0104 | 0.1120 | 0.0943 |
| family_oracle | 0.0007 | 0.0250 | 0.0322 | 0.0250 | 0.0004 | 0.0026 | 0.0041 | 0.0000 | 0.0320 | 0.0000 |
| best_source_by_family | 0.0373 | 0.0885 | 0.0976 | 0.0906 | 0.0007 | 0.0087 | 0.0131 | 0.0094 | 0.1019 | 0.0877 |

## unfamiliar_pooled: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3426 | 0.3101 | 0.3071 | 0.3165 | 0.0096 | 0.0381 | 0.0434 | 0.0496 | 0.3126 | 0.3329 |
| hybrid | 0.0494 | 0.3070 | 0.3030 | 0.3132 | 0.0055 | 0.0205 | 0.0301 | 0.0251 | 0.3091 | 0.3343 |
| hybrid_broad | 0.0388 | 0.1363 | 0.1512 | 0.1421 | 0.0008 | 0.0106 | 0.0159 | 0.0124 | 0.1531 | 0.1284 |
| smooth | 0.0392 | 0.1518 | 0.1582 | 0.1565 | 0.0013 | 0.0111 | 0.0177 | 0.0127 | 0.1700 | 0.1355 |
| library | 0.0396 | 0.1253 | 0.1364 | 0.1270 | 0.0007 | 0.0101 | 0.0156 | 0.0114 | 0.1381 | 0.1292 |
| uniform | 0.0396 | 0.1278 | 0.1386 | 0.1310 | 0.0012 | 0.0103 | 0.0156 | 0.0114 | 0.1413 | 0.1209 |
| mixture | 0.0395 | 0.1246 | 0.1432 | 0.1293 | 0.0012 | 0.0103 | 0.0156 | 0.0113 | 0.1413 | 0.1121 |
| fixed_prior | 0.0398 | 0.1241 | 0.1449 | 0.1288 | 0.0012 | 0.0104 | 0.0158 | 0.0114 | 0.1412 | 0.1134 |
| novelty_gate | 0.0402 | 0.1130 | 0.1248 | 0.1158 | 0.0013 | 0.0098 | 0.0149 | 0.0110 | 0.1279 | 0.1050 |
| novelty_verified | 0.0403 | 0.1151 | 0.1297 | 0.1179 | 0.0013 | 0.0100 | 0.0149 | 0.0113 | 0.1284 | 0.1098 |
| arbiter | 0.0402 | 0.1130 | 0.1248 | 0.1158 | 0.0013 | 0.0098 | 0.0149 | 0.0110 | 0.1279 | 0.1050 |
| family_oracle | 0.0007 | 0.0257 | 0.0343 | 0.0267 | 0.0004 | 0.0026 | 0.0041 | 0.0000 | 0.0335 | 0.0000 |
| best_source_by_family | 0.0389 | 0.1000 | 0.1124 | 0.1033 | 0.0008 | 0.0090 | 0.0137 | 0.0098 | 0.1154 | 0.0960 |

## shape_unfamiliar: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4905 | 0.4482 | 0.4462 | 0.4581 | 0.0142 | 0.0506 | 0.0559 | 0.0719 | 0.4434 | 0.4900 |
| hybrid | 0.0511 | 0.4385 | 0.4305 | 0.4463 | 0.0082 | 0.0252 | 0.0362 | 0.0361 | 0.4321 | 0.4860 |
| hybrid_broad | 0.0317 | 0.0949 | 0.1090 | 0.0994 | 0.0008 | 0.0076 | 0.0113 | 0.0086 | 0.1091 | 0.1052 |
| smooth | 0.0316 | 0.0883 | 0.0978 | 0.0930 | 0.0007 | 0.0073 | 0.0115 | 0.0088 | 0.1045 | 0.1069 |
| library | 0.0327 | 0.1060 | 0.1145 | 0.1087 | 0.0008 | 0.0080 | 0.0121 | 0.0105 | 0.1163 | 0.1391 |
| uniform | 0.0335 | 0.1175 | 0.1281 | 0.1214 | 0.0014 | 0.0087 | 0.0130 | 0.0108 | 0.1294 | 0.1344 |
| mixture | 0.0327 | 0.1062 | 0.1247 | 0.1126 | 0.0013 | 0.0084 | 0.0129 | 0.0094 | 0.1266 | 0.1119 |
| fixed_prior | 0.0330 | 0.1124 | 0.1323 | 0.1191 | 0.0014 | 0.0087 | 0.0136 | 0.0097 | 0.1351 | 0.1159 |
| novelty_gate | 0.0346 | 0.1040 | 0.1190 | 0.1078 | 0.0015 | 0.0086 | 0.0131 | 0.0108 | 0.1199 | 0.1249 |
| novelty_verified | 0.0339 | 0.1008 | 0.1159 | 0.1051 | 0.0014 | 0.0084 | 0.0130 | 0.0096 | 0.1194 | 0.1137 |
| arbiter | 0.0346 | 0.1040 | 0.1190 | 0.1078 | 0.0015 | 0.0086 | 0.0131 | 0.0108 | 0.1199 | 0.1249 |
| family_oracle | 0.0006 | 0.0242 | 0.0343 | 0.0273 | 0.0002 | 0.0023 | 0.0033 | 0.0000 | 0.0328 | 0.0000 |
| best_source_by_family | 0.0318 | 0.0870 | 0.0973 | 0.0918 | 0.0007 | 0.0072 | 0.0111 | 0.0086 | 0.1022 | 0.1049 |

## size_or_motion: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2178 | 0.2132 | 0.2241 | 0.2226 | 0.0049 | 0.0256 | 0.0308 | 0.0337 | 0.2264 | 0.2111 |
| hybrid | 0.0498 | 0.2160 | 0.2298 | 0.2263 | 0.0029 | 0.0158 | 0.0241 | 0.0187 | 0.2294 | 0.2162 |
| hybrid_broad | 0.0475 | 0.1819 | 0.2012 | 0.1876 | 0.0007 | 0.0136 | 0.0206 | 0.0161 | 0.2017 | 0.1547 |
| smooth | 0.0484 | 0.2045 | 0.2157 | 0.2094 | 0.0019 | 0.0149 | 0.0240 | 0.0167 | 0.2270 | 0.1632 |
| library | 0.0482 | 0.1558 | 0.1731 | 0.1581 | 0.0007 | 0.0123 | 0.0191 | 0.0131 | 0.1738 | 0.1296 |
| uniform | 0.0472 | 0.1477 | 0.1640 | 0.1512 | 0.0009 | 0.0119 | 0.0182 | 0.0129 | 0.1652 | 0.1169 |
| mixture | 0.0479 | 0.1513 | 0.1731 | 0.1553 | 0.0010 | 0.0123 | 0.0183 | 0.0138 | 0.1677 | 0.1199 |
| fixed_prior | 0.0480 | 0.1465 | 0.1710 | 0.1507 | 0.0010 | 0.0121 | 0.0179 | 0.0138 | 0.1620 | 0.1194 |
| novelty_gate | 0.0474 | 0.1287 | 0.1451 | 0.1315 | 0.0011 | 0.0111 | 0.0167 | 0.0121 | 0.1458 | 0.0956 |
| novelty_verified | 0.0482 | 0.1362 | 0.1543 | 0.1383 | 0.0012 | 0.0116 | 0.0168 | 0.0136 | 0.1473 | 0.1140 |
| arbiter | 0.0474 | 0.1287 | 0.1451 | 0.1315 | 0.0011 | 0.0111 | 0.0167 | 0.0121 | 0.1458 | 0.0956 |
| family_oracle | 0.0009 | 0.0312 | 0.0401 | 0.0306 | 0.0006 | 0.0030 | 0.0049 | 0.0000 | 0.0397 | 0.0000 |
| best_source_by_family | 0.0474 | 0.1216 | 0.1389 | 0.1235 | 0.0009 | 0.0108 | 0.0163 | 0.0115 | 0.1392 | 0.0915 |

## held_out_compositions: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.1893 | 0.1872 | 0.1728 | 0.1900 | 0.0014 | 0.0304 | 0.0361 | 0.0441 | 0.1944 | 0.2090 |
| hybrid | 0.0259 | 0.1866 | 0.1725 | 0.1893 | 0.0013 | 0.0168 | 0.0263 | 0.0243 | 0.1935 | 0.2116 |
| hybrid_broad | 0.0215 | 0.0728 | 0.0849 | 0.0746 | 0.0004 | 0.0090 | 0.0137 | 0.0121 | 0.0824 | 0.0822 |
| smooth | 0.0217 | 0.0861 | 0.0909 | 0.0839 | 0.0006 | 0.0099 | 0.0164 | 0.0146 | 0.0954 | 0.1024 |
| library | 0.0219 | 0.0795 | 0.0798 | 0.0776 | 0.0004 | 0.0091 | 0.0146 | 0.0138 | 0.0861 | 0.1028 |
| uniform | 0.0218 | 0.0764 | 0.0816 | 0.0762 | 0.0005 | 0.0090 | 0.0140 | 0.0126 | 0.0843 | 0.0875 |
| mixture | 0.0217 | 0.0768 | 0.0830 | 0.0768 | 0.0005 | 0.0091 | 0.0140 | 0.0129 | 0.0845 | 0.0912 |
| fixed_prior | 0.0217 | 0.0779 | 0.0835 | 0.0778 | 0.0005 | 0.0091 | 0.0142 | 0.0131 | 0.0860 | 0.0933 |
| novelty_gate | 0.0220 | 0.0743 | 0.0808 | 0.0736 | 0.0006 | 0.0091 | 0.0143 | 0.0130 | 0.0827 | 0.0871 |
| novelty_verified | 0.0219 | 0.0763 | 0.0820 | 0.0753 | 0.0006 | 0.0092 | 0.0143 | 0.0131 | 0.0834 | 0.0919 |
| arbiter | 0.0220 | 0.0743 | 0.0808 | 0.0736 | 0.0006 | 0.0091 | 0.0143 | 0.0130 | 0.0827 | 0.0871 |
| family_oracle | 0.0006 | 0.0158 | 0.0214 | 0.0148 | 0.0002 | 0.0022 | 0.0035 | 0.0000 | 0.0192 | 0.0000 |
| best_source_by_family | 0.0219 | 0.0795 | 0.0798 | 0.0776 | 0.0004 | 0.0091 | 0.0146 | 0.0138 | 0.0861 | 0.1028 |

## Diagnostics (means over scenes and shapes)

| family | condition | mean_novelty | mean_gate_familiar | evidence_frame_fraction | verified_frame_fraction | final_arbiter_weight_hybrid | final_arbiter_weight_hybrid_broad | final_arbiter_weight_smooth | final_arbiter_weight_library |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| familiar | clean | -15.639 | 0.920 | 0.970 | 0.245 | 0.930 | 0.023 | 0.023 | 0.023 |
| familiar | low | -15.637 | 0.920 | 0.970 | 0.245 | 0.930 | 0.023 | 0.023 | 0.023 |
| familiar | high | -1.664 | 0.687 | 0.941 | 0.216 | 0.693 | 0.102 | 0.102 | 0.102 |
| polygons | clean | 45.155 | 0.059 | 0.939 | 0.197 | 0.032 | 0.323 | 0.323 | 0.323 |
| polygons | low | 45.154 | 0.059 | 0.939 | 0.197 | 0.032 | 0.323 | 0.323 | 0.323 |
| polygons | high | 49.918 | 0.065 | 0.898 | 0.151 | 0.046 | 0.318 | 0.318 | 0.318 |
| scale_10 | clean | 39.998 | 0.067 | 0.944 | 0.195 | 0.038 | 0.321 | 0.321 | 0.321 |
| scale_10 | low | 39.997 | 0.067 | 0.944 | 0.195 | 0.038 | 0.321 | 0.321 | 0.321 |
| scale_10 | high | 41.200 | 0.070 | 0.901 | 0.159 | 0.053 | 0.316 | 0.316 | 0.316 |
| scale_20 | clean | 68.659 | 0.030 | 0.987 | 0.303 | 0.014 | 0.329 | 0.329 | 0.329 |
| scale_20 | low | 68.651 | 0.030 | 0.987 | 0.303 | 0.014 | 0.329 | 0.329 | 0.329 |
| scale_20 | high | 45.539 | 0.088 | 0.965 | 0.280 | 0.070 | 0.310 | 0.310 | 0.310 |
| geometry | clean | 49.452 | 0.064 | 0.915 | 0.193 | 0.035 | 0.322 | 0.322 | 0.322 |
| geometry | low | 49.452 | 0.064 | 0.915 | 0.193 | 0.035 | 0.322 | 0.322 | 0.322 |
| geometry | high | 54.794 | 0.118 | 0.789 | 0.104 | 0.099 | 0.300 | 0.300 | 0.300 |
| motion | clean | -15.795 | 0.913 | 0.959 | 0.217 | 0.921 | 0.026 | 0.026 | 0.026 |
| motion | low | -15.794 | 0.913 | 0.959 | 0.217 | 0.921 | 0.026 | 0.026 | 0.026 |
| motion | high | -1.952 | 0.687 | 0.939 | 0.189 | 0.678 | 0.107 | 0.107 | 0.107 |
| combined | clean | 51.171 | 0.060 | 0.915 | 0.181 | 0.032 | 0.323 | 0.323 | 0.323 |
| combined | low | 51.170 | 0.060 | 0.915 | 0.181 | 0.032 | 0.323 | 0.323 | 0.323 |
| combined | high | 55.697 | 0.115 | 0.792 | 0.098 | 0.095 | 0.302 | 0.302 | 0.302 |
| compositions | clean | 32.749 | 0.067 | 0.955 | 0.238 | 0.042 | 0.319 | 0.319 | 0.319 |
| compositions | low | 32.748 | 0.067 | 0.955 | 0.238 | 0.042 | 0.319 | 0.319 | 0.319 |
| compositions | high | 34.848 | 0.078 | 0.915 | 0.182 | 0.056 | 0.315 | 0.315 | 0.315 |

## Gate selection (validation episodes only)

- arbiter: a = 0.0, b = 0.3, epsilon = 0.3333, verification off (validation Brier 0.011488; best with verification off / on: {'off': 0.011488385107823622, 'on': 0.011778500718390572}); at a grid edge: {'a': False, 'b': False, 'epsilon': True}
- fixed prior (b = 0): a = -1.0000, epsilon = 0.1667, verification on (validation Brier 0.012397; best with verification off / on: {'off': 0.012539289624452306, 'on': 0.01239694090943488}); at a grid edge: {'a': False, 'epsilon': False}

Device: mps. Protected files verified unchanged: 1723.
