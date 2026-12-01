# Stage 8.4 report (test)

Scenes: 192; device mps; protected files verified: 2210.

## Verdicts

- **R1** (I1_broad_vs_familiar_network): **supported**, -0.1183 [-0.1282, -0.1086]. Does broad shape experience beat the familiar network in the acoustic shadow of shape-unfamiliar objects (hybrid_broad - hybrid)?
- **R2** (I2_library_vs_broad_network): **contradicted**, +0.0139 [+0.0123, +0.0154]. Does Bayesian inference over the library beat the network trained on the same shapes (library - hybrid_broad), shape-unfamiliar objects?
- **R3** (I3_library_vs_smoothness): **contradicted**, +0.0108 [+0.0095, +0.0120]. Does the library beat generic smoothness (library - smooth), shape-unfamiliar objects?
- **R4** (I4_compositions_library_vs_broad_network): **contradicted**, +0.0080 [+0.0059, +0.0101]. On held-out combinations of the parts, does the library beat the broad network?
- **R5** (I5_arbiter_vs_fixed_prior): **supported**, -0.0101 [-0.0110, -0.0092]. Does the novelty-gated arbiter beat the best rule without novelty, all eight families?

Wording rule (frozen): A claim that a predictor generalizes better to unfamiliar shapes rests on the shape_unfamiliar group and the compositions family; the size_or_motion group (familiar shapes at another size or with diagonal motion) and the unfamiliar_pooled group are reported beside them and never stand alone for it.

No correction for multiplicity is applied across the 5 primary and 25 secondary contrasts. (PRIV.) marks privileged predictors, and ratios that compare a privileged predictor or the privileged per-family best source; every removed share is normalized by the PRIVILEGED family oracle.

## Contrasts (first - second; scene-paired 95% intervals)

| id | role | first | second | group | region | condition | first mean | second mean | difference |
|---|---|---|---|---|---|---|---|---|---|
| I1_broad_vs_familiar_network | primary | hybrid_broad | hybrid | shape_unfamiliar | shadow | standard | +0.0608 | +0.1791 | -0.1183 [-0.1282, -0.1086] |
| I2_library_vs_broad_network | primary | library | hybrid_broad | shape_unfamiliar | shadow | standard | +0.0747 | +0.0608 | +0.0139 [+0.0123, +0.0154] |
| I3_library_vs_smoothness | primary | library | smooth | shape_unfamiliar | shadow | standard | +0.0747 | +0.0639 | +0.0108 [+0.0095, +0.0120] |
| I4_compositions_library_vs_broad_network | primary | library | hybrid_broad | compositions | shadow | standard | +0.0514 | +0.0435 | +0.0080 [+0.0059, +0.0101] |
| I5_arbiter_vs_fixed_prior | primary | arbiter | fixed_prior | all_families | shadow | standard | +0.0452 | +0.0553 | -0.0101 [-0.0110, -0.0092] |
| S1_broad_vs_familiar_network_size_or_motion | secondary | hybrid_broad | hybrid | size_or_motion | shadow | standard | +0.0659 | +0.0814 | -0.0155 [-0.0190, -0.0123] |
| S2_library_vs_broad_network_size_or_motion | secondary | library | hybrid_broad | size_or_motion | shadow | standard | +0.0470 | +0.0659 | -0.0188 [-0.0216, -0.0162] |
| S3_library_vs_smoothness_size_or_motion | secondary | library | smooth | size_or_motion | shadow | standard | +0.0470 | +0.0709 | -0.0239 [-0.0269, -0.0212] |
| S4_broad_vs_familiar_network_unfamiliar_pooled | secondary (the Stage 7.7C pool) | hybrid_broad | hybrid | unfamiliar_pooled | shadow | standard | +0.0633 | +0.1303 | -0.0669 [-0.0726, -0.0613] |
| S5_library_vs_broad_network_unfamiliar_pooled | secondary (the Stage 7.7C pool) | library | hybrid_broad | unfamiliar_pooled | shadow | standard | +0.0609 | +0.0633 | -0.0025 [-0.0039, -0.0011] |
| S6_library_vs_smoothness_unfamiliar_pooled | secondary (the Stage 7.7C pool) | library | smooth | unfamiliar_pooled | shadow | standard | +0.0609 | +0.0674 | -0.0065 [-0.0080, -0.0052] |
| S7_compositions_library_vs_smoothness | secondary | library | smooth | compositions | shadow | standard | +0.0514 | +0.0526 | -0.0012 [-0.0051, +0.0022] |
| S8_compositions_broad_vs_familiar_network | secondary | hybrid_broad | hybrid | compositions | shadow | standard | +0.0435 | +0.1170 | -0.0735 [-0.0828, -0.0647] |
| S9_familiar_broad_vs_familiar_network | secondary | hybrid_broad | hybrid | familiar | shadow | standard | +0.0542 | +0.0070 | +0.0472 [+0.0423, +0.0528] |
| S10_familiar_library_vs_familiar_network | secondary | library | hybrid | familiar | shadow | standard | +0.0424 | +0.0070 | +0.0354 [+0.0329, +0.0381] |
| S11_arbiter_vs_library | secondary | arbiter | library | all_families | shadow | standard | +0.0452 | +0.0574 | -0.0122 [-0.0132, -0.0113] |
| S12_arbiter_vs_smoothness | secondary | arbiter | smooth | all_families | shadow | standard | +0.0452 | +0.0660 | -0.0209 [-0.0231, -0.0188] |
| S13_arbiter_vs_mixture | secondary | arbiter | mixture | all_families | shadow | standard | +0.0452 | +0.0548 | -0.0096 [-0.0104, -0.0088] |
| S14_verification_vs_uniform | secondary | mixture | uniform | all_families | shadow | standard | +0.0548 | +0.0553 | -0.0005 [-0.0006, -0.0004] |
| S15_verification_on_novelty | secondary | novelty_verified | novelty_gate | all_families | shadow | standard | +0.0452 | +0.0452 | -0.0000 [-0.0000, -0.0000] |
| S16_library_breadth | secondary | library | library_familiar | shape_unfamiliar | shadow | standard | +0.0747 | +0.0750 | -0.0003 [-0.0012, +0.0007] |
| S17_evidence_and_motion_cost | secondary, PRIVILEGED reference | library | library_perfect (PRIV.) | shape_unfamiliar | shadow | standard | +0.0747 | +0.0632 | +0.0115 [+0.0101, +0.0129] |
| S18_exact_prior_beyond_broad_experience | secondary, PRIVILEGED references | library_perfect (PRIV.) | family_oracle (PRIV.) | shape_unfamiliar | shadow | standard | +0.0632 | +0.0000 | +0.0632 [+0.0587, +0.0677] |
| S19_broad_vs_familiar_network_degraded | secondary | hybrid_broad | hybrid | shape_unfamiliar | shadow | degraded | +0.0627 | +0.1715 | -0.1088 [-0.1172, -0.1005] |
| S20_library_vs_broad_network_degraded | secondary | library | hybrid_broad | shape_unfamiliar | shadow | degraded | +0.0688 | +0.0627 | +0.0061 [+0.0050, +0.0071] |
| S21_arbiter_vs_fixed_prior_degraded | secondary | arbiter | fixed_prior | all_families | shadow | degraded | +0.0511 | +0.0585 | -0.0074 [-0.0083, -0.0065] |
| S22_broad_vs_familiar_network_completion | secondary (mechanism region) | hybrid_broad | hybrid | shape_unfamiliar | completion | standard | +0.1528 | +0.4759 | -0.3231 [-0.3270, -0.3192] |
| S23_library_vs_broad_network_completion | secondary (mechanism region) | library | hybrid_broad | shape_unfamiliar | completion | standard | +0.1946 | +0.1528 | +0.0418 [+0.0384, +0.0451] |
| S24_library_vs_smoothness_completion | secondary (mechanism region) | library | smooth | shape_unfamiliar | completion | standard | +0.1946 | +0.1616 | +0.0330 [+0.0304, +0.0355] |
| S25_forcing_familiar_vs_broad | secondary | hybrid | hybrid_broad | shape_unfamiliar | shadow | standard | +0.3450 | +0.0130 | +0.3320 [+0.3206, +0.3433] |

## Ratios of sums (standard, shadow)

| ratio | estimate | 95% interval | estimable |
|---|---|---|---|
| removed_shadow_hybrid_broad_shape_unfamiliar | 0.647 | [0.641, 0.652] | True |
| removed_shadow_smooth_shape_unfamiliar | 0.646 | [0.641, 0.651] | True |
| removed_shadow_library_shape_unfamiliar | 0.574 | [0.568, 0.580] | True |
| removed_shadow_library_familiar_shape_unfamiliar | 0.566 | [0.560, 0.572] | True |
| removed_shadow_arbiter_shape_unfamiliar | 0.657 | [0.654, 0.660] | True |
| removed_shadow_library_perfect_shape_unfamiliar (PRIV.) | 0.640 | [0.636, 0.644] | True |
| removed_shadow_hybrid_broad_compositions | 0.604 | [0.578, 0.629] | True |
| removed_shadow_smooth_compositions | 0.535 | [0.497, 0.567] | True |
| removed_shadow_library_compositions | 0.535 | [0.506, 0.560] | True |
| removed_shadow_library_familiar_compositions | 0.344 | [0.283, 0.400] | True |
| removed_shadow_arbiter_compositions | 0.582 | [0.554, 0.607] | True |
| removed_shadow_library_perfect_compositions (PRIV.) | 0.571 | [0.541, 0.599] | True |
| removed_shadow_hybrid_broad_size_or_motion | 0.067 | [0.031, 0.103] | True |
| removed_shadow_smooth_size_or_motion | 0.028 | [-0.005, 0.062] | True |
| removed_shadow_library_size_or_motion | 0.394 | [0.381, 0.406] | True |
| removed_shadow_library_familiar_size_or_motion | -0.905 | [-0.930, -0.879] | True |
| removed_shadow_arbiter_size_or_motion | 0.435 | [0.416, 0.454] | True |
| removed_shadow_library_perfect_size_or_motion (PRIV.) | 0.598 | [0.581, 0.616] | True |
| removed_shadow_hybrid_broad_all_families | 0.359 | [0.343, 0.375] | True |
| removed_shadow_smooth_all_families | 0.308 | [0.292, 0.323] | True |
| removed_shadow_library_all_families | 0.445 | [0.438, 0.452] | True |
| removed_shadow_library_familiar_all_families | -0.068 | [-0.084, -0.053] | True |
| removed_shadow_arbiter_all_families | 0.556 | [0.548, 0.564] | True |
| removed_shadow_library_perfect_all_families (PRIV.) | 0.567 | [0.559, 0.574] | True |
| arbitration_gap_closed_all_families (PRIV.) | 0.655 | [0.628, 0.680] | True |

## Shadow Brier by family (standard)

| family | network | broad_network | hybrid | hybrid_broad | smooth | library | library_familiar | hybrid_broad_perfect (PRIV.) | smooth_perfect (PRIV.) | library_perfect (PRIV.) | uniform | mixture | fixed_prior | novelty_gate | novelty_verified | arbiter | family_oracle (PRIV.) | best_source_by_family (PRIV.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| familiar | 0.0055 | 0.0537 | 0.0070 | 0.0542 | 0.0711 | 0.0424 | 0.0557 | 0.0527 | 0.0704 | 0.0357 | 0.0295 | 0.0296 | 0.0295 | 0.0110 | 0.0111 | 0.0110 | 0.0046 | 0.0070 |
| polygons | 0.1619 | 0.0290 | 0.1623 | 0.0299 | 0.0344 | 0.0460 | 0.0394 | 0.0285 | 0.0308 | 0.0339 | 0.0443 | 0.0438 | 0.0443 | 0.0317 | 0.0317 | 0.0317 | 0.0000 | 0.0299 |
| scale_10 | 0.1267 | 0.0399 | 0.1273 | 0.0406 | 0.0486 | 0.0400 | 0.0514 | 0.0388 | 0.0453 | 0.0248 | 0.0414 | 0.0411 | 0.0414 | 0.0366 | 0.0367 | 0.0366 | 0.0020 | 0.0406 |
| scale_20 | 0.1122 | 0.1010 | 0.1115 | 0.1014 | 0.0995 | 0.0599 | 0.2392 | 0.0998 | 0.1031 | 0.0401 | 0.0769 | 0.0765 | 0.0769 | 0.0764 | 0.0761 | 0.0764 | 0.0092 | 0.0599 |
| geometry | 0.1895 | 0.0763 | 0.1876 | 0.0768 | 0.0794 | 0.0893 | 0.0931 | 0.0757 | 0.0661 | 0.0786 | 0.0878 | 0.0865 | 0.0878 | 0.0754 | 0.0755 | 0.0754 | 0.0000 | 0.0794 |
| motion | 0.0039 | 0.0555 | 0.0054 | 0.0556 | 0.0647 | 0.0412 | 0.0530 | 0.0538 | 0.0632 | 0.0325 | 0.0275 | 0.0277 | 0.0275 | 0.0100 | 0.0100 | 0.0100 | 0.0027 | 0.0054 |
| combined | 0.1895 | 0.0754 | 0.1875 | 0.0758 | 0.0779 | 0.0888 | 0.0926 | 0.0747 | 0.0649 | 0.0771 | 0.0868 | 0.0853 | 0.0868 | 0.0743 | 0.0743 | 0.0743 | 0.0000 | 0.0779 |
| compositions | 0.1170 | 0.0428 | 0.1170 | 0.0435 | 0.0526 | 0.0514 | 0.0699 | 0.0423 | 0.0493 | 0.0473 | 0.0479 | 0.0475 | 0.0479 | 0.0459 | 0.0459 | 0.0459 | 0.0000 | 0.0435 |
| shape_unfamiliar | 0.1803 | 0.0603 | 0.1791 | 0.0608 | 0.0639 | 0.0747 | 0.0750 | 0.0596 | 0.0540 | 0.0632 | 0.0730 | 0.0719 | 0.0730 | 0.0605 | 0.0605 | 0.0605 | 0.0000 | 0.0624 |
| size_or_motion | 0.0809 | 0.0655 | 0.0814 | 0.0659 | 0.0709 | 0.0470 | 0.1145 | 0.0641 | 0.0705 | 0.0324 | 0.0486 | 0.0484 | 0.0486 | 0.0410 | 0.0409 | 0.0410 | 0.0046 | 0.0353 |
| unfamiliar_pooled | 0.1306 | 0.0629 | 0.1303 | 0.0633 | 0.0674 | 0.0609 | 0.0948 | 0.0619 | 0.0622 | 0.0478 | 0.0608 | 0.0601 | 0.0608 | 0.0507 | 0.0507 | 0.0507 | 0.0023 | 0.0489 |
| all_families | 0.1133 | 0.0592 | 0.1132 | 0.0597 | 0.0660 | 0.0574 | 0.0868 | 0.0583 | 0.0616 | 0.0462 | 0.0553 | 0.0548 | 0.0553 | 0.0452 | 0.0452 | 0.0452 | 0.0023 | 0.0430 |

## Generalization gap (descriptive): (Brier - oracle) shape_unfamiliar minus familiar

- hybrid: +0.1767 [+0.1629, +0.1904]
- hybrid_broad: +0.0112 [+0.0076, +0.0143]
- smooth: -0.0026 [-0.0067, +0.0012]
- library: +0.0369 [+0.0335, +0.0403]
- arbiter: +0.0540 [+0.0494, +0.0586]

## Forcing statistic (shadow, diagnostic frames, standard)

| group | hybrid | hybrid_broad | smooth | library | arbiter | family_oracle (PRIV.) |
|---|---|---|---|---|---|---|
| familiar | -0.053 | -0.045 | -0.048 | -0.040 | -0.054 | -0.027 |
| shape_unfamiliar | +0.345 | +0.013 | +0.021 | +0.158 | +0.039 | -0.533 |
| size_or_motion | +0.088 | -0.090 | -0.123 | -0.113 | -0.100 | -0.277 |
| compositions | +0.180 | -0.087 | -0.095 | -0.041 | -0.066 | -0.393 |

## Diagnostics (means over sequences)

| family | condition | answer_frames | relaxed_frames | mean_novelty | familiar_gate | verified_frames | final_hybrid | final_hybrid_broad | final_smooth | final_library | exact_offsets | shadow_evidence | shadow_remembered | shadow_answer | shadow_other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| familiar | standard | 1.000 | 0.001 | -1.641 | 0.781 | 0.770 | 0.765 | 0.078 | 0.078 | 0.078 | 0.918 | 0.002 | 0.044 | 0.954 | 0.000 |
| familiar | degraded | 1.000 | 0.002 | -0.262 | 0.832 | 0.618 | 0.777 | 0.074 | 0.074 | 0.074 | 0.865 | 0.003 | 0.049 | 0.948 | 0.000 |
| polygons | standard | 1.000 | 0.001 | 51.966 | 0.000 | 0.803 | 0.000 | 0.333 | 0.333 | 0.333 | 0.989 | 0.017 | 0.057 | 0.926 | 0.000 |
| polygons | degraded | 1.000 | 0.001 | 64.272 | 0.000 | 0.786 | 0.000 | 0.333 | 0.333 | 0.333 | 0.991 | 0.013 | 0.061 | 0.926 | 0.000 |
| scale_10 | standard | 1.000 | 0.001 | 41.273 | 0.004 | 0.734 | 0.000 | 0.333 | 0.333 | 0.333 | 0.932 | 0.003 | 0.061 | 0.936 | 0.000 |
| scale_10 | degraded | 1.000 | 0.002 | 55.911 | 0.004 | 0.645 | 0.000 | 0.333 | 0.333 | 0.333 | 0.887 | 0.003 | 0.069 | 0.928 | 0.000 |
| scale_20 | standard | 1.000 | 0.996 | 0.644 | 0.391 | 0.749 | 0.332 | 0.223 | 0.223 | 0.223 | 0.872 | 0.002 | 0.036 | 0.963 | 0.000 |
| scale_20 | degraded | 1.000 | 0.991 | 0.567 | 0.499 | 0.543 | 0.484 | 0.172 | 0.172 | 0.172 | 0.792 | 0.003 | 0.038 | 0.959 | 0.000 |
| geometry | standard | 1.000 | 0.001 | 72.913 | 0.000 | 0.754 | 0.000 | 0.333 | 0.333 | 0.333 | 0.980 | 0.017 | 0.059 | 0.924 | 0.000 |
| geometry | degraded | 1.000 | 0.002 | 84.497 | 0.000 | 0.761 | 0.000 | 0.333 | 0.333 | 0.333 | 0.968 | 0.013 | 0.064 | 0.923 | 0.000 |
| motion | standard | 1.000 | 0.002 | -1.770 | 0.776 | 0.810 | 0.753 | 0.082 | 0.082 | 0.082 | 0.878 | 0.002 | 0.046 | 0.952 | 0.000 |
| motion | degraded | 1.000 | 0.002 | -0.290 | 0.797 | 0.691 | 0.723 | 0.092 | 0.092 | 0.092 | 0.795 | 0.003 | 0.056 | 0.941 | 0.000 |
| combined | standard | 1.000 | 0.002 | 75.229 | 0.000 | 0.772 | 0.000 | 0.333 | 0.333 | 0.333 | 0.966 | 0.017 | 0.066 | 0.917 | 0.000 |
| combined | degraded | 1.000 | 0.002 | 87.492 | 0.000 | 0.789 | 0.000 | 0.333 | 0.333 | 0.333 | 0.966 | 0.013 | 0.072 | 0.914 | 0.000 |
| compositions | standard | 1.000 | 0.156 | 39.471 | 0.062 | 0.830 | 0.057 | 0.314 | 0.314 | 0.314 | 0.984 | 0.015 | 0.047 | 0.938 | 0.000 |
| compositions | degraded | 1.000 | 0.137 | 46.509 | 0.065 | 0.801 | 0.062 | 0.313 | 0.313 | 0.313 | 0.980 | 0.012 | 0.054 | 0.935 | 0.000 |

PRIVILEGED per-family best source (in-sample): {"familiar": {"standard": "hybrid", "degraded": "hybrid"}, "polygons": {"standard": "hybrid_broad", "degraded": "hybrid_broad"}, "scale_10": {"standard": "hybrid_broad", "degraded": "hybrid_broad"}, "scale_20": {"standard": "library", "degraded": "library"}, "geometry": {"standard": "smooth", "degraded": "smooth"}, "motion": {"standard": "hybrid", "degraded": "hybrid"}, "combined": {"standard": "smooth", "degraded": "smooth"}, "compositions": {"standard": "hybrid_broad", "degraded": "hybrid_broad"}}

Figures: examples.png, shadow_brier.png, novelty.png, removed_share.png.
