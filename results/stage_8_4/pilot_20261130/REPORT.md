# Stage 8.4 report (pilot)

Scenes: 24; device mps; protected files verified: 2210.

## Verdicts

- **R1** (I1_broad_vs_familiar_network): **supported**, -0.1349 [-0.1655, -0.1056]. Does broad shape experience beat the familiar network in the acoustic shadow of shape-unfamiliar objects (hybrid_broad - hybrid)?
- **R2** (I2_library_vs_broad_network): **contradicted**, +0.0132 [+0.0095, +0.0168]. Does Bayesian inference over the library beat the network trained on the same shapes (library - hybrid_broad), shape-unfamiliar objects?
- **R3** (I3_library_vs_smoothness): **contradicted**, +0.0128 [+0.0099, +0.0160]. Does the library beat generic smoothness (library - smooth), shape-unfamiliar objects?
- **R4** (I4_compositions_library_vs_broad_network): **contradicted**, +0.0153 [+0.0057, +0.0257]. On held-out combinations of the parts, does the library beat the broad network?
- **R5** (I5_arbiter_vs_fixed_prior): **supported**, -0.0123 [-0.0147, -0.0098]. Does the novelty-gated arbiter beat the best rule without novelty, all eight families?

Wording rule (frozen): A claim that a predictor generalizes better to unfamiliar shapes rests on the shape_unfamiliar group and the compositions family; the size_or_motion group (familiar shapes at another size or with diagonal motion) and the unfamiliar_pooled group are reported beside them and never stand alone for it.

No correction for multiplicity is applied across the 5 primary and 25 secondary contrasts. (PRIV.) marks privileged predictors, and ratios that compare a privileged predictor or the privileged per-family best source; every removed share is normalized by the PRIVILEGED family oracle.

## Contrasts (first - second; scene-paired 95% intervals)

| id | role | first | second | group | region | condition | first mean | second mean | difference |
|---|---|---|---|---|---|---|---|---|---|
| I1_broad_vs_familiar_network | primary | hybrid_broad | hybrid | shape_unfamiliar | shadow | standard | +0.0697 | +0.2045 | -0.1349 [-0.1655, -0.1056] |
| I2_library_vs_broad_network | primary | library | hybrid_broad | shape_unfamiliar | shadow | standard | +0.0828 | +0.0697 | +0.0132 [+0.0095, +0.0168] |
| I3_library_vs_smoothness | primary | library | smooth | shape_unfamiliar | shadow | standard | +0.0828 | +0.0700 | +0.0128 [+0.0099, +0.0160] |
| I4_compositions_library_vs_broad_network | primary | library | hybrid_broad | compositions | shadow | standard | +0.0698 | +0.0545 | +0.0153 [+0.0057, +0.0257] |
| I5_arbiter_vs_fixed_prior | primary | arbiter | fixed_prior | all_families | shadow | standard | +0.0516 | +0.0638 | -0.0123 [-0.0147, -0.0098] |
| S1_broad_vs_familiar_network_size_or_motion | secondary | hybrid_broad | hybrid | size_or_motion | shadow | standard | +0.0787 | +0.0944 | -0.0157 [-0.0258, -0.0073] |
| S2_library_vs_broad_network_size_or_motion | secondary | library | hybrid_broad | size_or_motion | shadow | standard | +0.0537 | +0.0787 | -0.0251 [-0.0347, -0.0164] |
| S3_library_vs_smoothness_size_or_motion | secondary | library | smooth | size_or_motion | shadow | standard | +0.0537 | +0.0821 | -0.0284 [-0.0391, -0.0185] |
| S4_broad_vs_familiar_network_unfamiliar_pooled | secondary (the Stage 7.7C pool) | hybrid_broad | hybrid | unfamiliar_pooled | shadow | standard | +0.0742 | +0.1495 | -0.0753 [-0.0917, -0.0597] |
| S5_library_vs_broad_network_unfamiliar_pooled | secondary (the Stage 7.7C pool) | library | hybrid_broad | unfamiliar_pooled | shadow | standard | +0.0682 | +0.0742 | -0.0060 [-0.0105, -0.0016] |
| S6_library_vs_smoothness_unfamiliar_pooled | secondary (the Stage 7.7C pool) | library | smooth | unfamiliar_pooled | shadow | standard | +0.0682 | +0.0760 | -0.0078 [-0.0127, -0.0031] |
| S7_compositions_library_vs_smoothness | secondary | library | smooth | compositions | shadow | standard | +0.0698 | +0.0599 | +0.0099 [+0.0029, +0.0181] |
| S8_compositions_broad_vs_familiar_network | secondary | hybrid_broad | hybrid | compositions | shadow | standard | +0.0545 | +0.1477 | -0.0931 [-0.1264, -0.0661] |
| S9_familiar_broad_vs_familiar_network | secondary | hybrid_broad | hybrid | familiar | shadow | standard | +0.0620 | +0.0070 | +0.0550 [+0.0413, +0.0694] |
| S10_familiar_library_vs_familiar_network | secondary | library | hybrid | familiar | shadow | standard | +0.0429 | +0.0070 | +0.0359 [+0.0304, +0.0416] |
| S11_arbiter_vs_library | secondary | arbiter | library | all_families | shadow | standard | +0.0516 | +0.0653 | -0.0137 [-0.0156, -0.0116] |
| S12_arbiter_vs_smoothness | secondary | arbiter | smooth | all_families | shadow | standard | +0.0516 | +0.0741 | -0.0225 [-0.0282, -0.0167] |
| S13_arbiter_vs_mixture | secondary | arbiter | mixture | all_families | shadow | standard | +0.0516 | +0.0632 | -0.0117 [-0.0139, -0.0094] |
| S14_verification_vs_uniform | secondary | mixture | uniform | all_families | shadow | standard | +0.0632 | +0.0638 | -0.0006 [-0.0008, -0.0004] |
| S15_verification_on_novelty | secondary | novelty_verified | novelty_gate | all_families | shadow | standard | +0.0515 | +0.0516 | -0.0000 [-0.0001, -0.0000] |
| S16_library_breadth | secondary | library | library_familiar | shape_unfamiliar | shadow | standard | +0.0828 | +0.0833 | -0.0005 [-0.0033, +0.0024] |
| S17_evidence_and_motion_cost | secondary, PRIVILEGED reference | library | library_perfect (PRIV.) | shape_unfamiliar | shadow | standard | +0.0828 | +0.0718 | +0.0111 [+0.0082, +0.0140] |
| S18_exact_prior_beyond_broad_experience | secondary, PRIVILEGED references | library_perfect (PRIV.) | family_oracle (PRIV.) | shape_unfamiliar | shadow | standard | +0.0718 | +0.0000 | +0.0718 [+0.0587, +0.0847] |
| S19_broad_vs_familiar_network_degraded | secondary | hybrid_broad | hybrid | shape_unfamiliar | shadow | degraded | +0.0730 | +0.1942 | -0.1211 [-0.1459, -0.0967] |
| S20_library_vs_broad_network_degraded | secondary | library | hybrid_broad | shape_unfamiliar | shadow | degraded | +0.0778 | +0.0730 | +0.0048 [+0.0015, +0.0084] |
| S21_arbiter_vs_fixed_prior_degraded | secondary | arbiter | fixed_prior | all_families | shadow | degraded | +0.0603 | +0.0681 | -0.0078 [-0.0109, -0.0040] |
| S22_broad_vs_familiar_network_completion | secondary (mechanism region) | hybrid_broad | hybrid | shape_unfamiliar | completion | standard | +0.1575 | +0.4809 | -0.3235 [-0.3375, -0.3096] |
| S23_library_vs_broad_network_completion | secondary (mechanism region) | library | hybrid_broad | shape_unfamiliar | completion | standard | +0.1945 | +0.1575 | +0.0371 [+0.0272, +0.0466] |
| S24_library_vs_smoothness_completion | secondary (mechanism region) | library | smooth | shape_unfamiliar | completion | standard | +0.1945 | +0.1612 | +0.0334 [+0.0267, +0.0407] |
| S25_forcing_familiar_vs_broad | secondary | hybrid | hybrid_broad | shape_unfamiliar | shadow | standard | +0.3430 | +0.0194 | +0.3236 [+0.2973, +0.3504] |

## Ratios of sums (standard, shadow)

| ratio | estimate | 95% interval | estimable |
|---|---|---|---|
| removed_shadow_hybrid_broad_shape_unfamiliar | 0.639 | [0.618, 0.658] | True |
| removed_shadow_smooth_shape_unfamiliar | 0.653 | [0.635, 0.668] | True |
| removed_shadow_library_shape_unfamiliar | 0.578 | [0.559, 0.595] | True |
| removed_shadow_library_familiar_shape_unfamiliar | 0.572 | [0.554, 0.589] | True |
| removed_shadow_arbiter_shape_unfamiliar | 0.656 | [0.645, 0.667] | True |
| removed_shadow_library_perfect_shape_unfamiliar (PRIV.) | 0.640 | [0.624, 0.654] | True |
| removed_shadow_hybrid_broad_compositions | 0.616 | [0.555, 0.668] | True |
| removed_shadow_smooth_compositions | 0.591 | [0.509, 0.661] | True |
| removed_shadow_library_compositions | 0.497 | [0.402, 0.586] | True |
| removed_shadow_library_familiar_compositions | 0.414 | [0.245, 0.554] | True |
| removed_shadow_arbiter_compositions | 0.617 | [0.553, 0.670] | True |
| removed_shadow_library_perfect_compositions (PRIV.) | 0.602 | [0.536, 0.665] | True |
| removed_shadow_hybrid_broad_size_or_motion | 0.032 | [-0.067, 0.128] | True |
| removed_shadow_smooth_size_or_motion | 0.002 | [-0.089, 0.091] | True |
| removed_shadow_library_size_or_motion | 0.389 | [0.358, 0.418] | True |
| removed_shadow_library_familiar_size_or_motion | -0.901 | [-0.981, -0.830] | True |
| removed_shadow_arbiter_size_or_motion | 0.423 | [0.379, 0.468] | True |
| removed_shadow_library_perfect_size_or_motion (PRIV.) | 0.576 | [0.529, 0.619] | True |
| removed_shadow_hybrid_broad_all_families | 0.348 | [0.304, 0.395] | True |
| removed_shadow_smooth_all_families | 0.320 | [0.281, 0.359] | True |
| removed_shadow_library_all_families | 0.446 | [0.422, 0.469] | True |
| removed_shadow_library_familiar_all_families | -0.047 | [-0.097, -0.000] | True |
| removed_shadow_arbiter_all_families | 0.562 | [0.543, 0.581] | True |
| removed_shadow_library_perfect_all_families (PRIV.) | 0.564 | [0.544, 0.585] | True |
| arbitration_gap_closed_all_families (PRIV.) | 0.691 | [0.650, 0.737] | True |

## Shadow Brier by family (standard)

| family | network | broad_network | hybrid | hybrid_broad | smooth | library | library_familiar | hybrid_broad_perfect (PRIV.) | smooth_perfect (PRIV.) | library_perfect (PRIV.) | uniform | mixture | fixed_prior | novelty_gate | novelty_verified | arbiter | family_oracle (PRIV.) | best_source_by_family (PRIV.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| familiar | 0.0054 | 0.0621 | 0.0070 | 0.0620 | 0.0767 | 0.0429 | 0.0638 | 0.0607 | 0.0805 | 0.0406 | 0.0317 | 0.0318 | 0.0317 | 0.0086 | 0.0086 | 0.0086 | 0.0047 | 0.0070 |
| polygons | 0.1915 | 0.0349 | 0.1922 | 0.0361 | 0.0395 | 0.0547 | 0.0449 | 0.0343 | 0.0369 | 0.0410 | 0.0521 | 0.0518 | 0.0521 | 0.0379 | 0.0379 | 0.0379 | 0.0000 | 0.0361 |
| scale_10 | 0.1472 | 0.0532 | 0.1477 | 0.0535 | 0.0543 | 0.0473 | 0.0605 | 0.0518 | 0.0574 | 0.0314 | 0.0477 | 0.0473 | 0.0477 | 0.0439 | 0.0439 | 0.0439 | 0.0027 | 0.0473 |
| scale_20 | 0.1278 | 0.1184 | 0.1269 | 0.1185 | 0.1145 | 0.0689 | 0.2656 | 0.1169 | 0.1224 | 0.0479 | 0.0904 | 0.0899 | 0.0904 | 0.0906 | 0.0902 | 0.0906 | 0.0113 | 0.0689 |
| geometry | 0.2272 | 0.0912 | 0.2257 | 0.0919 | 0.0925 | 0.1033 | 0.1095 | 0.0905 | 0.0796 | 0.0927 | 0.1035 | 0.1014 | 0.1035 | 0.0887 | 0.0887 | 0.0887 | 0.0000 | 0.0925 |
| motion | 0.0075 | 0.0641 | 0.0086 | 0.0642 | 0.0775 | 0.0448 | 0.0629 | 0.0631 | 0.0824 | 0.0403 | 0.0339 | 0.0341 | 0.0339 | 0.0103 | 0.0103 | 0.0103 | 0.0059 | 0.0086 |
| combined | 0.1969 | 0.0805 | 0.1957 | 0.0811 | 0.0780 | 0.0904 | 0.0956 | 0.0799 | 0.0674 | 0.0816 | 0.0897 | 0.0882 | 0.0897 | 0.0777 | 0.0777 | 0.0777 | 0.0000 | 0.0780 |
| compositions | 0.1481 | 0.0541 | 0.1477 | 0.0545 | 0.0599 | 0.0698 | 0.0869 | 0.0533 | 0.0541 | 0.0558 | 0.0617 | 0.0612 | 0.0617 | 0.0548 | 0.0549 | 0.0548 | 0.0000 | 0.0545 |
| shape_unfamiliar | 0.2052 | 0.0689 | 0.2045 | 0.0697 | 0.0700 | 0.0828 | 0.0833 | 0.0682 | 0.0613 | 0.0718 | 0.0817 | 0.0805 | 0.0817 | 0.0681 | 0.0681 | 0.0681 | 0.0000 | 0.0689 |
| size_or_motion | 0.0942 | 0.0785 | 0.0944 | 0.0787 | 0.0821 | 0.0537 | 0.1297 | 0.0773 | 0.0874 | 0.0398 | 0.0574 | 0.0571 | 0.0574 | 0.0483 | 0.0481 | 0.0483 | 0.0066 | 0.0416 |
| unfamiliar_pooled | 0.1497 | 0.0737 | 0.1495 | 0.0742 | 0.0760 | 0.0682 | 0.1065 | 0.0727 | 0.0743 | 0.0558 | 0.0695 | 0.0688 | 0.0695 | 0.0582 | 0.0581 | 0.0582 | 0.0033 | 0.0552 |
| all_families | 0.1314 | 0.0698 | 0.1314 | 0.0702 | 0.0741 | 0.0653 | 0.0987 | 0.0688 | 0.0726 | 0.0539 | 0.0638 | 0.0632 | 0.0638 | 0.0516 | 0.0515 | 0.0516 | 0.0031 | 0.0491 |

## Generalization gap (descriptive): (Brier - oracle) shape_unfamiliar minus familiar

- hybrid: +0.2022 [+0.1613, +0.2433]
- hybrid_broad: +0.0123 [+0.0035, +0.0213]
- smooth: -0.0021 [-0.0114, +0.0061]
- library: +0.0446 [+0.0351, +0.0537]
- arbiter: +0.0642 [+0.0522, +0.0761]

## Forcing statistic (shadow, diagnostic frames, standard)

| group | hybrid | hybrid_broad | smooth | library | arbiter | family_oracle (PRIV.) |
|---|---|---|---|---|---|---|
| familiar | -0.067 | -0.045 | -0.054 | -0.038 | -0.067 | -0.041 |
| shape_unfamiliar | +0.343 | +0.019 | +0.018 | +0.154 | +0.039 | -0.528 |
| size_or_motion | +0.086 | -0.079 | -0.121 | -0.104 | -0.091 | -0.267 |
| compositions | +0.230 | -0.037 | -0.066 | +0.018 | -0.035 | -0.432 |

## Diagnostics (means over sequences)

| family | condition | answer_frames | relaxed_frames | mean_novelty | familiar_gate | verified_frames | final_hybrid | final_hybrid_broad | final_smooth | final_library | exact_offsets | shadow_evidence | shadow_remembered | shadow_answer | shadow_other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| familiar | standard | 1.000 | 0.000 | -2.529 | 0.866 | 0.748 | 0.825 | 0.058 | 0.058 | 0.058 | 0.858 | 0.002 | 0.043 | 0.955 | 0.000 |
| familiar | degraded | 1.000 | 0.000 | -1.763 | 0.793 | 0.590 | 0.716 | 0.095 | 0.095 | 0.095 | 0.740 | 0.005 | 0.051 | 0.944 | 0.000 |
| polygons | standard | 1.000 | 0.000 | 55.530 | 0.000 | 0.833 | 0.000 | 0.333 | 0.333 | 0.333 | 1.000 | 0.021 | 0.060 | 0.919 | 0.000 |
| polygons | degraded | 1.000 | 0.000 | 70.737 | 0.000 | 0.812 | 0.000 | 0.333 | 0.333 | 0.333 | 0.986 | 0.016 | 0.071 | 0.913 | 0.000 |
| scale_10 | standard | 1.000 | 0.000 | 49.805 | 0.000 | 0.759 | 0.000 | 0.333 | 0.333 | 0.333 | 0.903 | 0.002 | 0.057 | 0.940 | 0.000 |
| scale_10 | degraded | 1.000 | 0.000 | 64.699 | 0.001 | 0.670 | 0.000 | 0.333 | 0.333 | 0.333 | 0.800 | 0.003 | 0.067 | 0.931 | 0.000 |
| scale_20 | standard | 1.000 | 0.993 | 0.466 | 0.412 | 0.741 | 0.352 | 0.216 | 0.216 | 0.216 | 0.891 | 0.001 | 0.029 | 0.969 | 0.000 |
| scale_20 | degraded | 1.000 | 0.986 | 1.135 | 0.473 | 0.620 | 0.387 | 0.204 | 0.204 | 0.204 | 0.719 | 0.004 | 0.039 | 0.957 | 0.000 |
| geometry | standard | 1.000 | 0.000 | 79.153 | 0.000 | 0.785 | 0.000 | 0.333 | 0.333 | 0.333 | 0.981 | 0.021 | 0.064 | 0.916 | 0.000 |
| geometry | degraded | 1.000 | 0.000 | 92.721 | 0.000 | 0.781 | 0.000 | 0.333 | 0.333 | 0.333 | 0.984 | 0.016 | 0.074 | 0.910 | 0.000 |
| motion | standard | 1.000 | 0.000 | -2.482 | 0.868 | 0.773 | 0.890 | 0.037 | 0.037 | 0.037 | 0.922 | 0.002 | 0.041 | 0.957 | 0.000 |
| motion | degraded | 1.000 | 0.000 | -0.742 | 0.842 | 0.648 | 0.729 | 0.090 | 0.090 | 0.090 | 0.783 | 0.004 | 0.053 | 0.944 | 0.000 |
| combined | standard | 1.000 | 0.000 | 78.110 | 0.000 | 0.740 | 0.000 | 0.333 | 0.333 | 0.333 | 0.964 | 0.018 | 0.064 | 0.918 | 0.000 |
| combined | degraded | 1.000 | 0.000 | 90.916 | 0.000 | 0.750 | 0.000 | 0.333 | 0.333 | 0.333 | 0.964 | 0.014 | 0.070 | 0.916 | 0.000 |
| compositions | standard | 1.000 | 0.177 | 47.569 | 0.049 | 0.811 | 0.043 | 0.319 | 0.319 | 0.319 | 0.974 | 0.017 | 0.047 | 0.936 | 0.000 |
| compositions | degraded | 1.000 | 0.122 | 57.693 | 0.045 | 0.792 | 0.041 | 0.320 | 0.320 | 0.320 | 0.990 | 0.014 | 0.056 | 0.931 | 0.000 |

PRIVILEGED per-family best source (in-sample): {"familiar": {"standard": "hybrid", "degraded": "hybrid"}, "polygons": {"standard": "hybrid_broad", "degraded": "hybrid_broad"}, "scale_10": {"standard": "library", "degraded": "library"}, "scale_20": {"standard": "library", "degraded": "library"}, "geometry": {"standard": "smooth", "degraded": "smooth"}, "motion": {"standard": "hybrid", "degraded": "hybrid"}, "combined": {"standard": "smooth", "degraded": "smooth"}, "compositions": {"standard": "hybrid_broad", "degraded": "hybrid_broad"}}

Figures: examples.png, shadow_brier.png, novelty.png, removed_share.png.
