# Stage 8.4 report (smoke)

Scenes: 2; device mps; protected files verified: 0.

## Verdicts

- **R1** (I1_broad_vs_familiar_network): **supported**, -0.0323 [-0.0437, -0.0209]. Does broad shape experience beat the familiar network in the acoustic shadow of shape-unfamiliar objects (hybrid_broad - hybrid)?
- **R2** (I2_library_vs_broad_network): **supported**, -0.0339 [-0.0375, -0.0302]. Does Bayesian inference over the library beat the network trained on the same shapes (library - hybrid_broad), shape-unfamiliar objects?
- **R3** (I3_library_vs_smoothness): **contradicted**, +0.0070 [+0.0042, +0.0098]. Does the library beat generic smoothness (library - smooth), shape-unfamiliar objects?
- **R4** (I4_compositions_library_vs_broad_network): **supported**, -0.0655 [-0.0658, -0.0651]. On held-out combinations of the parts, does the library beat the broad network?
- **R5** (I5_arbiter_vs_fixed_prior): **supported**, -0.0008 [-0.0010, -0.0006]. Does the novelty-gated arbiter beat the best rule without novelty, all eight families?

Wording rule (frozen): A claim that a predictor generalizes better to unfamiliar shapes rests on the shape_unfamiliar group and the compositions family; the size_or_motion group (familiar shapes at another size or with diagonal motion) and the unfamiliar_pooled group are reported beside them and never stand alone for it.

No correction for multiplicity is applied across the 5 primary and 25 secondary contrasts. (PRIV.) marks privileged predictors, and ratios that compare a privileged predictor or the privileged per-family best source; every removed share is normalized by the PRIVILEGED family oracle.

## Contrasts (first - second; scene-paired 95% intervals)

| id | role | first | second | group | region | condition | first mean | second mean | difference |
|---|---|---|---|---|---|---|---|---|---|
| I1_broad_vs_familiar_network | primary | hybrid_broad | hybrid | shape_unfamiliar | shadow | standard | +0.0933 | +0.1256 | -0.0323 [-0.0437, -0.0209] |
| I2_library_vs_broad_network | primary | library | hybrid_broad | shape_unfamiliar | shadow | standard | +0.0594 | +0.0933 | -0.0339 [-0.0375, -0.0302] |
| I3_library_vs_smoothness | primary | library | smooth | shape_unfamiliar | shadow | standard | +0.0594 | +0.0524 | +0.0070 [+0.0042, +0.0098] |
| I4_compositions_library_vs_broad_network | primary | library | hybrid_broad | compositions | shadow | standard | +0.0536 | +0.1190 | -0.0655 [-0.0658, -0.0651] |
| I5_arbiter_vs_fixed_prior | primary | arbiter | fixed_prior | all_families | shadow | standard | +0.0435 | +0.0443 | -0.0008 [-0.0010, -0.0006] |
| S1_broad_vs_familiar_network_size_or_motion | secondary | hybrid_broad | hybrid | size_or_motion | shadow | standard | +0.1665 | +0.0792 | +0.0872 [+0.0808, +0.0936] |
| S2_library_vs_broad_network_size_or_motion | secondary | library | hybrid_broad | size_or_motion | shadow | standard | +0.0378 | +0.1665 | -0.1287 [-0.1479, -0.1095] |
| S3_library_vs_smoothness_size_or_motion | secondary | library | smooth | size_or_motion | shadow | standard | +0.0378 | +0.0602 | -0.0224 [-0.0272, -0.0176] |
| S4_broad_vs_familiar_network_unfamiliar_pooled | secondary (the Stage 7.7C pool) | hybrid_broad | hybrid | unfamiliar_pooled | shadow | standard | +0.1299 | +0.1024 | +0.0275 [+0.0250, +0.0300] |
| S5_library_vs_broad_network_unfamiliar_pooled | secondary (the Stage 7.7C pool) | library | hybrid_broad | unfamiliar_pooled | shadow | standard | +0.0486 | +0.1299 | -0.0813 [-0.0927, -0.0698] |
| S6_library_vs_smoothness_unfamiliar_pooled | secondary (the Stage 7.7C pool) | library | smooth | unfamiliar_pooled | shadow | standard | +0.0486 | +0.0563 | -0.0077 [-0.0115, -0.0039] |
| S7_compositions_library_vs_smoothness | secondary | library | smooth | compositions | shadow | standard | +0.0536 | +0.0319 | +0.0217 [+0.0056, +0.0378] |
| S8_compositions_broad_vs_familiar_network | secondary | hybrid_broad | hybrid | compositions | shadow | standard | +0.1190 | +0.0861 | +0.0329 [+0.0015, +0.0644] |
| S9_familiar_broad_vs_familiar_network | secondary | hybrid_broad | hybrid | familiar | shadow | standard | +0.1715 | +0.0017 | +0.1698 [+0.1366, +0.2030] |
| S10_familiar_library_vs_familiar_network | secondary | library | hybrid | familiar | shadow | standard | +0.0365 | +0.0017 | +0.0348 [+0.0240, +0.0456] |
| S11_arbiter_vs_library | secondary | arbiter | library | all_families | shadow | standard | +0.0435 | +0.0477 | -0.0042 [-0.0060, -0.0025] |
| S12_arbiter_vs_smoothness | secondary | arbiter | smooth | all_families | shadow | standard | +0.0435 | +0.0532 | -0.0097 [-0.0137, -0.0058] |
| S13_arbiter_vs_mixture | secondary | arbiter | mixture | all_families | shadow | standard | +0.0435 | +0.0441 | -0.0006 [-0.0010, -0.0002] |
| S14_verification_vs_uniform | secondary | mixture | uniform | all_families | shadow | standard | +0.0441 | +0.0477 | -0.0036 [-0.0047, -0.0026] |
| S15_verification_on_novelty | secondary | novelty_verified | novelty_gate | all_families | shadow | standard | +0.0427 | +0.0435 | -0.0007 [-0.0008, -0.0007] |
| S16_library_breadth | secondary | library | library_familiar | shape_unfamiliar | shadow | standard | +0.0594 | +0.0563 | +0.0031 [+0.0016, +0.0047] |
| S17_evidence_and_motion_cost | secondary, PRIVILEGED reference | library | library_perfect (PRIV.) | shape_unfamiliar | shadow | standard | +0.0594 | +0.0483 | +0.0111 [+0.0086, +0.0137] |
| S18_exact_prior_beyond_broad_experience | secondary, PRIVILEGED references | library_perfect (PRIV.) | family_oracle (PRIV.) | shape_unfamiliar | shadow | standard | +0.0483 | +0.0000 | +0.0483 [+0.0373, +0.0592] |
| S19_broad_vs_familiar_network_degraded | secondary | hybrid_broad | hybrid | shape_unfamiliar | shadow | degraded | +0.0932 | +0.1229 | -0.0297 [-0.0397, -0.0197] |
| S20_library_vs_broad_network_degraded | secondary | library | hybrid_broad | shape_unfamiliar | shadow | degraded | +0.0570 | +0.0932 | -0.0361 [-0.0391, -0.0332] |
| S21_arbiter_vs_fixed_prior_degraded | secondary | arbiter | fixed_prior | all_families | shadow | degraded | +0.0428 | +0.0450 | -0.0023 [-0.0035, -0.0011] |
| S22_broad_vs_familiar_network_completion | secondary (mechanism region) | hybrid_broad | hybrid | shape_unfamiliar | completion | standard | +0.2297 | +0.4787 | -0.2490 [-0.2677, -0.2304] |
| S23_library_vs_broad_network_completion | secondary (mechanism region) | library | hybrid_broad | shape_unfamiliar | completion | standard | +0.2213 | +0.2297 | -0.0084 [-0.0123, -0.0046] |
| S24_library_vs_smoothness_completion | secondary (mechanism region) | library | smooth | shape_unfamiliar | completion | standard | +0.2213 | +0.1977 | +0.0235 [+0.0069, +0.0401] |
| S25_forcing_familiar_vs_broad | secondary | hybrid | hybrid_broad | shape_unfamiliar | shadow | standard | +0.3876 | -0.0117 | +0.3993 [+0.3645, +0.4340] |

## Ratios of sums (standard, shadow)

| ratio | estimate | 95% interval | estimable |
|---|---|---|---|
| removed_shadow_hybrid_broad_shape_unfamiliar | 0.254 | [0.205, 0.299] | True |
| removed_shadow_smooth_shape_unfamiliar | 0.580 | [0.563, 0.599] | True |
| removed_shadow_library_shape_unfamiliar | 0.520 | [0.503, 0.536] | True |
| removed_shadow_library_familiar_shape_unfamiliar | 0.541 | [0.519, 0.562] | True |
| removed_shadow_arbiter_shape_unfamiliar | 0.568 | [0.567, 0.569] | True |
| removed_shadow_library_perfect_shape_unfamiliar (PRIV.) | 0.612 | [0.587, 0.638] | True |
| removed_shadow_hybrid_broad_compositions | -0.368 | [-0.777, -0.017] | True |
| removed_shadow_smooth_compositions | 0.636 | [0.465, 0.783] | True |
| removed_shadow_library_compositions | 0.392 | [0.009, 0.720] | True |
| removed_shadow_library_familiar_compositions | 0.492 | [0.246, 0.703] | True |
| removed_shadow_arbiter_compositions | 0.408 | [0.254, 0.540] | True |
| removed_shadow_library_perfect_compositions (PRIV.) | 0.630 | [0.454, 0.782] | True |
| removed_shadow_hybrid_broad_size_or_motion | -1.680 | [-1.754, -1.610] | True |
| removed_shadow_smooth_size_or_motion | 0.106 | [0.097, 0.114] | True |
| removed_shadow_library_size_or_motion | 0.468 | [0.456, 0.481] | True |
| removed_shadow_library_familiar_size_or_motion | -0.824 | [-0.933, -0.720] | True |
| removed_shadow_arbiter_size_or_motion | 0.371 | [0.357, 0.386] | True |
| removed_shadow_library_perfect_size_or_motion (PRIV.) | 0.674 | [0.607, 0.737] | True |
| removed_shadow_hybrid_broad_all_families | -0.892 | [-0.920, -0.865] | True |
| removed_shadow_smooth_all_families | 0.306 | [0.264, 0.351] | True |
| removed_shadow_library_all_families | 0.419 | [0.376, 0.464] | True |
| removed_shadow_library_familiar_all_families | -0.060 | [-0.091, -0.030] | True |
| removed_shadow_arbiter_all_families | 0.469 | [0.447, 0.492] | True |
| removed_shadow_library_perfect_all_families (PRIV.) | 0.593 | [0.587, 0.600] | True |
| arbitration_gap_closed_all_families (PRIV.) | 0.356 | [0.260, 0.434] | True |

## Shadow Brier by family (standard)

| family | network | broad_network | hybrid | hybrid_broad | smooth | library | library_familiar | hybrid_broad_perfect (PRIV.) | smooth_perfect (PRIV.) | library_perfect (PRIV.) | uniform | mixture | fixed_prior | novelty_gate | novelty_verified | arbiter | family_oracle (PRIV.) | best_source_by_family (PRIV.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| familiar | 0.0017 | 0.1729 | 0.0017 | 0.1715 | 0.0560 | 0.0365 | 0.0384 | 0.1701 | 0.0458 | 0.0250 | 0.0300 | 0.0252 | 0.0232 | 0.0035 | 0.0054 | 0.0035 | 0.0016 | 0.0017 |
| polygons | 0.1202 | 0.1107 | 0.1190 | 0.1044 | 0.0278 | 0.0387 | 0.0313 | 0.1033 | 0.0149 | 0.0194 | 0.0418 | 0.0397 | 0.0425 | 0.0371 | 0.0365 | 0.0371 | 0.0000 | 0.0278 |
| scale_10 | 0.1357 | 0.1558 | 0.1351 | 0.1510 | 0.0593 | 0.0411 | 0.0376 | 0.1501 | 0.0365 | 0.0181 | 0.0533 | 0.0515 | 0.0477 | 0.0509 | 0.0509 | 0.0509 | 0.0008 | 0.0411 |
| scale_20 | 0.0964 | 0.2055 | 0.0965 | 0.2039 | 0.0712 | 0.0428 | 0.2089 | 0.2039 | 0.0611 | 0.0232 | 0.0627 | 0.0486 | 0.0444 | 0.0729 | 0.0586 | 0.0729 | 0.0029 | 0.0428 |
| geometry | 0.1419 | 0.0967 | 0.1415 | 0.0914 | 0.0724 | 0.0758 | 0.0725 | 0.0892 | 0.0455 | 0.0684 | 0.0656 | 0.0693 | 0.0731 | 0.0680 | 0.0723 | 0.0680 | 0.0000 | 0.0724 |
| motion | 0.0057 | 0.1478 | 0.0061 | 0.1445 | 0.0500 | 0.0294 | 0.0452 | 0.1438 | 0.0557 | 0.0265 | 0.0308 | 0.0221 | 0.0193 | 0.0074 | 0.0072 | 0.0074 | 0.0054 | 0.0061 |
| combined | 0.1171 | 0.0879 | 0.1161 | 0.0841 | 0.0571 | 0.0638 | 0.0650 | 0.0820 | 0.0400 | 0.0570 | 0.0544 | 0.0572 | 0.0611 | 0.0565 | 0.0601 | 0.0565 | 0.0000 | 0.0571 |
| compositions | 0.0859 | 0.1249 | 0.0861 | 0.1190 | 0.0319 | 0.0536 | 0.0445 | 0.1181 | 0.0329 | 0.0324 | 0.0431 | 0.0389 | 0.0430 | 0.0514 | 0.0508 | 0.0514 | 0.0000 | 0.0319 |
| shape_unfamiliar | 0.1264 | 0.0984 | 0.1256 | 0.0933 | 0.0524 | 0.0594 | 0.0563 | 0.0915 | 0.0335 | 0.0483 | 0.0539 | 0.0554 | 0.0589 | 0.0538 | 0.0563 | 0.0538 | 0.0000 | 0.0524 |
| size_or_motion | 0.0793 | 0.1697 | 0.0792 | 0.1665 | 0.0602 | 0.0378 | 0.0972 | 0.1659 | 0.0511 | 0.0226 | 0.0489 | 0.0407 | 0.0371 | 0.0437 | 0.0389 | 0.0437 | 0.0030 | 0.0300 |
| unfamiliar_pooled | 0.1028 | 0.1341 | 0.1024 | 0.1299 | 0.0563 | 0.0486 | 0.0768 | 0.1287 | 0.0423 | 0.0354 | 0.0514 | 0.0481 | 0.0480 | 0.0488 | 0.0476 | 0.0488 | 0.0015 | 0.0412 |
| all_families | 0.0881 | 0.1378 | 0.0878 | 0.1337 | 0.0532 | 0.0477 | 0.0679 | 0.1326 | 0.0416 | 0.0337 | 0.0477 | 0.0441 | 0.0443 | 0.0435 | 0.0427 | 0.0435 | 0.0013 | 0.0351 |

## Generalization gap (descriptive): (Brier - oracle) shape_unfamiliar minus familiar

- hybrid: +0.1255 [+0.1020, +0.1490]
- hybrid_broad: -0.0766 [-0.0977, -0.0555]
- smooth: -0.0020 [-0.0127, +0.0087]
- library: +0.0245 [+0.0221, +0.0269]
- arbiter: +0.0519 [+0.0428, +0.0611]

## Forcing statistic (shadow, diagnostic frames, standard)

| group | hybrid | hybrid_broad | smooth | library | arbiter | family_oracle (PRIV.) |
|---|---|---|---|---|---|---|
| familiar | -0.013 | +0.000 | -0.023 | -0.020 | -0.030 | -0.003 |
| shape_unfamiliar | +0.388 | -0.012 | +0.066 | +0.153 | +0.173 | -0.556 |
| size_or_motion | +0.145 | -0.002 | -0.112 | -0.116 | +0.039 | -0.270 |
| compositions | +0.226 | -0.006 | -0.164 | -0.066 | +0.092 | -0.417 |

## Diagnostics (means over sequences)

| family | condition | answer_frames | relaxed_frames | mean_novelty | familiar_gate | verified_frames | final_hybrid | final_hybrid_broad | final_smooth | final_library | exact_offsets | shadow_evidence | shadow_remembered | shadow_answer | shadow_other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| familiar | standard | 1.000 | 0.000 | -2.544 | 0.778 | 0.833 | 0.766 | 0.039 | 0.039 | 0.156 | 1.000 | 0.000 | 0.026 | 0.974 | 0.000 |
| familiar | degraded | 1.000 | 0.000 | -2.889 | 0.784 | 0.771 | 0.774 | 0.038 | 0.038 | 0.150 | 1.000 | 0.002 | 0.028 | 0.971 | 0.000 |
| polygons | standard | 1.000 | 0.000 | 46.417 | 0.059 | 0.896 | 0.058 | 0.157 | 0.157 | 0.628 | 1.000 | 0.008 | 0.101 | 0.891 | 0.000 |
| polygons | degraded | 1.000 | 0.000 | 48.156 | 0.046 | 0.875 | 0.047 | 0.159 | 0.159 | 0.635 | 1.000 | 0.006 | 0.103 | 0.891 | 0.000 |
| scale_10 | standard | 1.000 | 0.000 | 42.732 | 0.150 | 0.896 | 0.291 | 0.118 | 0.118 | 0.473 | 1.000 | 0.000 | 0.069 | 0.930 | 0.000 |
| scale_10 | degraded | 1.000 | 0.000 | 46.607 | 0.146 | 0.771 | 0.272 | 0.121 | 0.121 | 0.485 | 0.833 | 0.000 | 0.077 | 0.923 | 0.000 |
| scale_20 | standard | 1.000 | 1.000 | 1.066 | 0.709 | 0.917 | 0.698 | 0.050 | 0.050 | 0.201 | 1.000 | 0.000 | 0.014 | 0.986 | 0.000 |
| scale_20 | degraded | 1.000 | 1.000 | 0.452 | 0.722 | 0.792 | 0.715 | 0.047 | 0.047 | 0.190 | 0.562 | 0.001 | 0.016 | 0.983 | 0.000 |
| geometry | standard | 1.000 | 0.000 | 75.127 | 0.106 | 0.854 | 0.102 | 0.150 | 0.150 | 0.599 | 0.812 | 0.011 | 0.083 | 0.906 | 0.000 |
| geometry | degraded | 1.000 | 0.000 | 79.683 | 0.080 | 0.854 | 0.071 | 0.155 | 0.155 | 0.619 | 0.812 | 0.009 | 0.084 | 0.907 | 0.000 |
| motion | standard | 1.000 | 0.000 | -3.256 | 0.790 | 0.917 | 0.784 | 0.036 | 0.036 | 0.144 | 0.958 | 0.001 | 0.064 | 0.935 | 0.000 |
| motion | degraded | 1.000 | 0.000 | -3.355 | 0.792 | 0.917 | 0.786 | 0.036 | 0.036 | 0.143 | 0.521 | 0.000 | 0.068 | 0.932 | 0.000 |
| combined | standard | 1.000 | 0.000 | 74.137 | 0.090 | 0.875 | 0.044 | 0.159 | 0.159 | 0.637 | 1.000 | 0.009 | 0.085 | 0.906 | 0.000 |
| combined | degraded | 1.000 | 0.000 | 82.806 | 0.096 | 0.896 | 0.049 | 0.158 | 0.158 | 0.634 | 1.000 | 0.008 | 0.112 | 0.881 | 0.000 |
| compositions | standard | 1.000 | 0.000 | 54.406 | 0.168 | 0.875 | 0.150 | 0.142 | 0.142 | 0.566 | 1.000 | 0.006 | 0.096 | 0.899 | 0.000 |
| compositions | degraded | 1.000 | 0.000 | 56.326 | 0.162 | 0.812 | 0.139 | 0.143 | 0.143 | 0.574 | 1.000 | 0.004 | 0.095 | 0.901 | 0.000 |

PRIVILEGED per-family best source (in-sample): {"familiar": {"standard": "hybrid", "degraded": "hybrid"}, "polygons": {"standard": "smooth", "degraded": "smooth"}, "scale_10": {"standard": "library", "degraded": "library"}, "scale_20": {"standard": "library", "degraded": "smooth"}, "geometry": {"standard": "smooth", "degraded": "smooth"}, "motion": {"standard": "hybrid", "degraded": "hybrid"}, "combined": {"standard": "smooth", "degraded": "smooth"}, "compositions": {"standard": "smooth", "degraded": "smooth"}}

Figures: examples.png, shadow_brier.png, novelty.png, removed_share.png.
