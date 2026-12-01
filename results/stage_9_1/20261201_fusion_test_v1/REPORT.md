# Stage 9.1 report (test)

Scenes: 96; device mps; protected files verified: 2448; kit accepted: True.

## Primary contrasts (FusionNet, nominal pair optical low, acoustic standard; ratio-of-sums Brier, scene bootstrap 95% intervals)

- **U1_fusion_vs_camera_only**: **both sensors better**, -0.0277 [-0.0361, -0.0203] (terms 0.0181 and 0.0458; scenes with pixels 96/96)
- **U2_fusion_vs_sonar_only**: **both sensors better**, -0.0712 [-0.0768, -0.0659] (terms 0.0181 and 0.0893; scenes with pixels 96/96)
- **U3_sonar_shape_evidence**: **matched sonar better**, -0.0640 [-0.0703, -0.0575] (terms 0.0769 and 0.1409; scenes with pixels 58/96)
- **U4_camera_evidence**: **matched camera better**, -0.2266 [-0.2302, -0.2235] (terms 0.0003 and 0.2269; scenes with pixels 96/96)

Wording rule (frozen): Every claim names its contrast, region, condition pair and system. U1 and U2 compare FusionNet with itself with one sensor removed (like for like); they show what each sensor adds inside one model, not that fusion beats the best single-sensor system, which the secondary V contrasts address. U3 and U4 isolate scene-specific shape evidence: the partner sequence has the same trajectory and draws. A gain that survives mismatch is pooled prior, not evidence.

No correction for multiplicity is applied. PRIVILEGED systems: gated_cells, oracle_select.

## All contrasts

| id | role | estimate [95%] | terms | scenes with pixels |
|---|---|---|---|---|
| U1_fusion_vs_camera_only | primary | -0.0277 [-0.0361, -0.0203] | 0.0181, 0.0458 | 96/96 |
| U2_fusion_vs_sonar_only | primary | -0.0712 [-0.0768, -0.0659] | 0.0181, 0.0893 | 96/96 |
| U3_sonar_shape_evidence | primary | -0.0640 [-0.0703, -0.0575] | 0.0769, 0.1409 | 58/96 |
| U4_camera_evidence | primary | -0.2266 [-0.2302, -0.2235] | 0.0003, 0.2269 | 96/96 |
| S_ladder_sonar_fusion_cross_sonar_minus_fusion_camera_only | secondary | +0.1176 [+0.1008, +0.1339] | 0.3248, 0.2072 | 58/96 |
| S_ladder_sonar_fusion_partner_sonar_minus_fusion_cross_sonar | secondary | -0.1839 [-0.2011, -0.1645] | 0.1409, 0.3248 | 58/96 |
| S_ladder_sonar_fusion_minus_fusion_partner_sonar | secondary | -0.0640 [-0.0703, -0.0575] | 0.0769, 0.1409 | 58/96 |
| S_ladder_sonar_fusion_minus_fusion_camera_only | secondary | -0.1302 [-0.1449, -0.1134] | 0.0769, 0.2072 | 58/96 |
| S_ladder_camera_fusion_cross_camera_minus_fusion_sonar_only | secondary | +0.2955 [+0.2788, +0.3124] | 0.4429, 0.1475 | 96/96 |
| S_ladder_camera_fusion_partner_camera_minus_fusion_cross_camera | secondary | -0.2160 [-0.2317, -0.1999] | 0.2269, 0.4429 | 96/96 |
| S_ladder_camera_fusion_minus_fusion_partner_camera | secondary | -0.2266 [-0.2302, -0.2235] | 0.0003, 0.2269 | 96/96 |
| S_ladder_camera_fusion_minus_fusion_sonar_only | secondary | -0.1472 [-0.1547, -0.1403] | 0.0003, 0.1475 | 96/96 |
| S_U1_fusion_vs_camera_only_object | secondary | -0.0732 [-0.0976, -0.0517] | 0.0286, 0.1018 | 96/96 |
| S_U1_fusion_vs_camera_only_free | secondary | -0.0017 [-0.0037, +0.0005] | 0.0121, 0.0138 | 96/96 |
| S_U1_fusion_vs_camera_only_familiar | secondary | -0.0383 [-0.0513, -0.0262] | 0.0204, 0.0587 | 96/96 |
| S_U1_fusion_vs_camera_only_polygons | secondary | -0.0219 [-0.0288, -0.0157] | 0.0070, 0.0290 | 96/96 |
| S_U1_fusion_vs_camera_only_scale_10 | secondary | -0.0429 [-0.0568, -0.0303] | 0.0196, 0.0624 | 96/96 |
| S_U1_fusion_vs_camera_only_scale_20 | secondary | -0.0375 [-0.0496, -0.0268] | 0.0256, 0.0631 | 96/96 |
| S_U1_fusion_vs_camera_only_geometry | secondary | -0.0137 [-0.0176, -0.0103] | 0.0214, 0.0351 | 96/96 |
| S_U1_fusion_vs_camera_only_motion | secondary | -0.0439 [-0.0603, -0.0298] | 0.0208, 0.0647 | 96/96 |
| S_U1_fusion_vs_camera_only_combined | secondary | -0.0150 [-0.0193, -0.0111] | 0.0226, 0.0376 | 96/96 |
| S_U1_fusion_vs_camera_only_compositions | secondary | -0.0165 [-0.0220, -0.0116] | 0.0090, 0.0255 | 96/96 |
| S_U2_fusion_vs_sonar_only_object | secondary | -0.1458 [-0.1613, -0.1316] | 0.0286, 0.1743 | 96/96 |
| S_U2_fusion_vs_sonar_only_free | secondary | -0.0285 [-0.0319, -0.0253] | 0.0121, 0.0406 | 96/96 |
| S_U2_fusion_vs_sonar_only_familiar | secondary | -0.0798 [-0.0909, -0.0691] | 0.0204, 0.1002 | 96/96 |
| S_U2_fusion_vs_sonar_only_polygons | secondary | -0.0244 [-0.0262, -0.0224] | 0.0070, 0.0314 | 96/96 |
| S_U2_fusion_vs_sonar_only_scale_10 | secondary | -0.0560 [-0.0630, -0.0495] | 0.0196, 0.0755 | 96/96 |
| S_U2_fusion_vs_sonar_only_scale_20 | secondary | -0.1499 [-0.1634, -0.1370] | 0.0256, 0.1755 | 96/96 |
| S_U2_fusion_vs_sonar_only_geometry | secondary | -0.0626 [-0.0675, -0.0574] | 0.0214, 0.0841 | 96/96 |
| S_U2_fusion_vs_sonar_only_motion | secondary | -0.0755 [-0.0845, -0.0670] | 0.0208, 0.0963 | 96/96 |
| S_U2_fusion_vs_sonar_only_combined | secondary | -0.0596 [-0.0653, -0.0538] | 0.0226, 0.0822 | 96/96 |
| S_U2_fusion_vs_sonar_only_compositions | secondary | -0.0315 [-0.0355, -0.0278] | 0.0090, 0.0406 | 96/96 |
| S_U3_sonar_shape_evidence_object | secondary | -0.0778 [-0.0873, -0.0686] | 0.1201, 0.1979 | 49/96 |
| S_U3_sonar_shape_evidence_free | secondary | -0.0555 [-0.0615, -0.0491] | 0.0500, 0.1055 | 58/96 |
| S_U3_sonar_shape_evidence_familiar | secondary | -0.0229 [-0.0314, -0.0141] | 0.0883, 0.1112 | 49/96 |
| S_U3_sonar_shape_evidence_polygons | secondary | -0.0583 [-0.0670, -0.0507] | 0.0300, 0.0883 | 49/96 |
| S_U3_sonar_shape_evidence_scale_10 | secondary | -0.0297 [-0.0376, -0.0218] | 0.0839, 0.1135 | 44/96 |
| S_U3_sonar_shape_evidence_scale_20 | secondary | -0.0109 [-0.0167, -0.0051] | 0.1129, 0.1238 | 58/96 |
| S_U3_sonar_shape_evidence_geometry | secondary | -0.1323 [-0.1463, -0.1176] | 0.0887, 0.2210 | 49/96 |
| S_U3_sonar_shape_evidence_motion | secondary | -0.0224 [-0.0311, -0.0131] | 0.0815, 0.1038 | 49/96 |
| S_U3_sonar_shape_evidence_combined | secondary | -0.1297 [-0.1432, -0.1151] | 0.0928, 0.2225 | 49/96 |
| S_U3_sonar_shape_evidence_compositions | secondary | -0.0985 [-0.1201, -0.0760] | 0.0391, 0.1375 | 58/96 |
| S_U4_camera_evidence_object | secondary | -0.2197 [-0.2232, -0.2165] | 0.0003, 0.2200 | 96/96 |
| S_U4_camera_evidence_free | secondary | -0.2348 [-0.2401, -0.2298] | 0.0002, 0.2350 | 96/96 |
| S_U4_camera_evidence_familiar | secondary | -0.1951 [-0.1970, -0.1934] | 0.0000, 0.1952 | 96/96 |
| S_U4_camera_evidence_polygons | secondary | -0.1256 [-0.1390, -0.1139] | 0.0002, 0.1258 | 96/96 |
| S_U4_camera_evidence_scale_10 | secondary | -0.1795 [-0.1812, -0.1779] | 0.0001, 0.1796 | 96/96 |
| S_U4_camera_evidence_scale_20 | secondary | -0.2022 [-0.2043, -0.2002] | 0.0000, 0.2023 | 96/96 |
| S_U4_camera_evidence_geometry | secondary | -0.3670 [-0.3745, -0.3593] | 0.0010, 0.3680 | 96/96 |
| S_U4_camera_evidence_motion | secondary | -0.1952 [-0.1974, -0.1930] | 0.0000, 0.1952 | 93/96 |
| S_U4_camera_evidence_combined | secondary | -0.3652 [-0.3734, -0.3565] | 0.0011, 0.3662 | 93/96 |
| S_U4_camera_evidence_compositions | secondary | -0.2383 [-0.2586, -0.2190] | 0.0003, 0.2386 | 96/96 |
| V1_camera_only_vs_optical_broad_box | secondary validity | +0.0011 [+0.0003, +0.0020] | 0.0458, 0.0447 | 96/96 |
| V2_sonar_only_vs_acoustic_broad_box | secondary validity | +0.0006 [-0.0007, +0.0020] | 0.0893, 0.0887 | 96/96 |
| V1_camera_only_vs_optical_broad_camera_advantage | secondary validity | +0.0000 [+0.0000, +0.0001] | 0.0001, 0.0001 | 96/96 |
| V2_sonar_only_vs_acoustic_broad_camera_advantage | secondary validity | -0.0000 [-0.0024, +0.0024] | 0.1475, 0.1475 | 96/96 |
| V1_camera_only_vs_optical_broad_camera_not_yet | secondary validity | +0.0025 [-0.0016, +0.0068] | 0.2072, 0.2046 | 58/96 |
| V2_sonar_only_vs_acoustic_broad_camera_not_yet | secondary validity | +0.0025 [+0.0000, +0.0055] | 0.0982, 0.0957 | 58/96 |
| V_fusion_vs_optical_arbiter_box | secondary external | -0.0097 [-0.0159, -0.0041] | 0.0181, 0.0278 | 96/96 |
| V_fusion_vs_acoustic_arbiter_box | secondary external | -0.0487 [-0.0532, -0.0442] | 0.0181, 0.0668 | 96/96 |
| V_pooled_vs_optical_arbiter_box | secondary external | -0.0154 [-0.0219, -0.0098] | 0.0124, 0.0278 | 96/96 |
| V_pooled_vs_acoustic_arbiter_box | secondary external | -0.0545 [-0.0583, -0.0505] | 0.0124, 0.0668 | 96/96 |
| V_fusion_vs_optical_arbiter_new_information | secondary external | -0.0877 [-0.0954, -0.0783] | 0.0036, 0.0913 | 58/96 |
| V_fusion_vs_acoustic_arbiter_new_information | secondary external | -0.0032 [-0.0046, -0.0016] | 0.0036, 0.0068 | 58/96 |
| V_pooled_vs_optical_arbiter_new_information | secondary external | -0.0843 [-0.0918, -0.0753] | 0.0070, 0.0913 | 58/96 |
| V_pooled_vs_acoustic_arbiter_new_information | secondary external | +0.0002 [-0.0008, +0.0014] | 0.0070, 0.0068 | 58/96 |
| V_fusion_vs_optical_arbiter_sensing_vs_camera_memory | secondary external | -0.0094 [-0.0148, -0.0044] | 0.0030, 0.0123 | 71/96 |
| V_fusion_vs_acoustic_arbiter_sensing_vs_camera_memory | secondary external | -0.0031 [-0.0041, -0.0020] | 0.0030, 0.0060 | 71/96 |
| V_pooled_vs_optical_arbiter_sensing_vs_camera_memory | secondary external | -0.0110 [-0.0163, -0.0062] | 0.0013, 0.0123 | 71/96 |
| V_pooled_vs_acoustic_arbiter_sensing_vs_camera_memory | secondary external | -0.0047 [-0.0058, -0.0037] | 0.0013, 0.0060 | 71/96 |
| V_fusion_vs_optical_arbiter_camera_advantage | secondary external | +0.0001 [+0.0000, +0.0001] | 0.0003, 0.0002 | 96/96 |
| V_fusion_vs_acoustic_arbiter_camera_advantage | secondary external | -0.1079 [-0.1119, -0.1039] | 0.0003, 0.1082 | 96/96 |
| V_pooled_vs_optical_arbiter_camera_advantage | secondary external | +0.0009 [+0.0007, +0.0011] | 0.0011, 0.0002 | 96/96 |
| V_pooled_vs_acoustic_arbiter_camera_advantage | secondary external | -0.1071 [-0.1110, -0.1031] | 0.0011, 0.1082 | 96/96 |
| V_fusion_vs_optical_arbiter_prior_only | secondary external | -0.0807 [-0.1066, -0.0539] | 0.1237, 0.2044 | 56/96 |
| V_fusion_vs_acoustic_arbiter_prior_only | secondary external | +0.0115 [+0.0028, +0.0201] | 0.1237, 0.1122 | 56/96 |
| V_pooled_vs_optical_arbiter_prior_only | secondary external | -0.0970 [-0.1224, -0.0705] | 0.1074, 0.2044 | 56/96 |
| V_pooled_vs_acoustic_arbiter_prior_only | secondary external | -0.0048 [-0.0109, +0.0008] | 0.1074, 0.1122 | 56/96 |
| V_fusion_vs_optical_arbiter_camera_not_yet | secondary external | -0.0830 [-0.0998, -0.0647] | 0.0769, 0.1599 | 58/96 |
| V_fusion_vs_acoustic_arbiter_camera_not_yet | secondary external | +0.0059 [+0.0004, +0.0112] | 0.0769, 0.0710 | 58/96 |
| V_pooled_vs_optical_arbiter_camera_not_yet | secondary external | -0.0916 [-0.1076, -0.0736] | 0.0683, 0.1599 | 58/96 |
| V_pooled_vs_acoustic_arbiter_camera_not_yet | secondary external | -0.0027 [-0.0065, +0.0007] | 0.0683, 0.0710 | 58/96 |
| L_product_vs_pooled_box | secondary | +0.0012 [+0.0005, +0.0020] | 0.0136, 0.0124 | 96/96 |
| L_prior_corrected_product_vs_pooled_box | secondary | +0.0005 [+0.0001, +0.0009] | 0.0128, 0.0124 | 96/96 |
| L_gated_public_vs_pooled_box | secondary | -0.0004 [-0.0005, -0.0003] | 0.0120, 0.0124 | 96/96 |
| L_fusion_vs_pooled_box | secondary | +0.0057 [+0.0044, +0.0072] | 0.0181, 0.0124 | 96/96 |
| L_oracle_select_vs_pooled_box | secondary, PRIVILEGED bound | -0.0063 [-0.0083, -0.0046] | 0.0060, 0.0124 | 96/96 |
| L_gated_cells_vs_gated_public_box | secondary, PRIVILEGED | +0.0002 [+0.0001, +0.0003] | 0.0122, 0.0120 | 96/96 |
| L_product_vs_pooled_prior_only | secondary | +0.0130 [+0.0092, +0.0167] | 0.1204, 0.1074 | 56/96 |
| L_prior_corrected_product_vs_pooled_prior_only | secondary | +0.0045 [+0.0011, +0.0083] | 0.1119, 0.1074 | 56/96 |
| L_gated_public_vs_pooled_prior_only | secondary | -0.0000 [-0.0002, +0.0000] | 0.1074, 0.1074 | 56/96 |
| L_fusion_vs_pooled_prior_only | secondary | +0.0163 [+0.0108, +0.0221] | 0.1237, 0.1074 | 56/96 |
| L_oracle_select_vs_pooled_prior_only | secondary, PRIVILEGED bound | -0.0512 [-0.0562, -0.0468] | 0.0562, 0.1074 | 56/96 |
| L_gated_cells_vs_gated_public_prior_only | secondary, PRIVILEGED | +0.0000 [-0.0000, +0.0002] | 0.1074, 0.1074 | 56/96 |
| L_product_vs_pooled_camera_not_yet | secondary | +0.0085 [+0.0060, +0.0110] | 0.0769, 0.0683 | 58/96 |
| L_prior_corrected_product_vs_pooled_camera_not_yet | secondary | +0.0038 [+0.0017, +0.0061] | 0.0721, 0.0683 | 58/96 |
| L_gated_public_vs_pooled_camera_not_yet | secondary | -0.0005 [-0.0010, -0.0001] | 0.0679, 0.0683 | 58/96 |
| L_fusion_vs_pooled_camera_not_yet | secondary | +0.0086 [+0.0051, +0.0124] | 0.0769, 0.0683 | 58/96 |
| L_oracle_select_vs_pooled_camera_not_yet | secondary, PRIVILEGED bound | -0.0329 [-0.0361, -0.0296] | 0.0355, 0.0683 | 58/96 |
| L_gated_cells_vs_gated_public_camera_not_yet | secondary, PRIVILEGED | +0.0004 [+0.0002, +0.0007] | 0.0683, 0.0679 | 58/96 |
| S_grid_camera_only_clean_clean | secondary | -0.0282 [-0.0367, -0.0206] | 0.0177, 0.0460 | 96/96 |
| S_grid_sonar_only_clean_clean | secondary | -0.0695 [-0.0752, -0.0639] | 0.0177, 0.0873 | 96/96 |
| S_grid_camera_only_clean_standard | secondary | -0.0276 [-0.0359, -0.0202] | 0.0183, 0.0460 | 96/96 |
| S_grid_sonar_only_clean_standard | secondary | -0.0710 [-0.0766, -0.0656] | 0.0183, 0.0893 | 96/96 |
| S_grid_camera_only_clean_degraded | secondary | -0.0268 [-0.0350, -0.0194] | 0.0191, 0.0460 | 96/96 |
| S_grid_sonar_only_clean_degraded | secondary | -0.0695 [-0.0754, -0.0638] | 0.0191, 0.0886 | 96/96 |
| S_grid_camera_only_low_clean | secondary | -0.0283 [-0.0369, -0.0207] | 0.0176, 0.0458 | 96/96 |
| S_grid_sonar_only_low_clean | secondary | -0.0697 [-0.0753, -0.0642] | 0.0176, 0.0873 | 96/96 |
| S_grid_camera_only_low_degraded | secondary | -0.0272 [-0.0356, -0.0198] | 0.0186, 0.0458 | 96/96 |
| S_grid_sonar_only_low_degraded | secondary | -0.0700 [-0.0759, -0.0644] | 0.0186, 0.0886 | 96/96 |
| S_grid_camera_only_high_clean | secondary | -0.0338 [-0.0421, -0.0263] | 0.0259, 0.0596 | 96/96 |
| S_grid_sonar_only_high_clean | secondary | -0.0614 [-0.0667, -0.0562] | 0.0259, 0.0873 | 96/96 |
| S_grid_camera_only_high_standard | secondary | -0.0332 [-0.0414, -0.0258] | 0.0265, 0.0596 | 96/96 |
| S_grid_sonar_only_high_standard | secondary | -0.0628 [-0.0680, -0.0579] | 0.0265, 0.0893 | 96/96 |
| S_grid_camera_only_high_degraded | secondary | -0.0332 [-0.0415, -0.0258] | 0.0264, 0.0596 | 96/96 |
| S_grid_sonar_only_high_degraded | secondary | -0.0622 [-0.0676, -0.0571] | 0.0264, 0.0886 | 96/96 |
| R_sonar_last1_vs_camera_only | secondary | -0.1231 [-0.1445, -0.0962] | 0.0883, 0.2114 | 30/96 |
| R_camera_last1_vs_sonar_only | secondary | -0.1454 [-0.1527, -0.1384] | 0.0002, 0.1456 | 96/96 |
| R_sonar_last3_vs_camera_only | secondary | -0.1276 [-0.1509, -0.0992] | 0.0837, 0.2114 | 30/96 |
| R_camera_last3_vs_sonar_only | secondary | -0.1454 [-0.1527, -0.1384] | 0.0002, 0.1456 | 96/96 |
| R_sonar_last6_vs_camera_only | secondary | -0.1290 [-0.1519, -0.1001] | 0.0824, 0.2114 | 30/96 |
| R_camera_last6_vs_sonar_only | secondary | -0.1454 [-0.1527, -0.1384] | 0.0002, 0.1456 | 96/96 |
| R_sonar_last12_vs_camera_only | secondary | -0.1301 [-0.1524, -0.1018] | 0.0813, 0.2114 | 30/96 |
| R_camera_last12_vs_sonar_only | secondary | -0.1454 [-0.1527, -0.1384] | 0.0002, 0.1456 | 96/96 |

## Brier by region and cell (ratio of sums)

### box

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0177 |
| pooled|clean|clean | 0.0119 |
| fusion|clean|standard | 0.0183 |
| pooled|clean|standard | 0.0122 |
| fusion|clean|degraded | 0.0191 |
| pooled|clean|degraded | 0.0145 |
| fusion|low|clean | 0.0176 |
| pooled|low|clean | 0.0120 |
| fusion|low|standard | 0.0181 |
| pooled|low|standard | 0.0124 |
| fusion|low|degraded | 0.0186 |
| pooled|low|degraded | 0.0147 |
| fusion|high|clean | 0.0259 |
| pooled|high|clean | 0.0306 |
| fusion|high|standard | 0.0265 |
| pooled|high|standard | 0.0315 |
| fusion|high|degraded | 0.0264 |
| pooled|high|degraded | 0.0352 |
| fusion_camera_only|clean|- | 0.0460 |
| optical_arbiter|clean|- | 0.0277 |
| optical_broad|clean|- | 0.0450 |
| fusion_camera_only|low|- | 0.0458 |
| optical_arbiter|low|- | 0.0278 |
| optical_broad|low|- | 0.0447 |
| fusion_camera_only|high|- | 0.0596 |
| optical_arbiter|high|- | 0.0610 |
| optical_broad|high|- | 0.0594 |
| fusion_sonar_only|-|clean | 0.0873 |
| acoustic_arbiter|-|clean | 0.0649 |
| acoustic_broad|-|clean | 0.0864 |
| fusion_sonar_only|-|standard | 0.0893 |
| acoustic_arbiter|-|standard | 0.0668 |
| acoustic_broad|-|standard | 0.0887 |
| fusion_sonar_only|-|degraded | 0.0886 |
| acoustic_arbiter|-|degraded | 0.0757 |
| acoustic_broad|-|degraded | 0.0881 |
| fusion_partner_sonar|low|standard | 0.0369 |
| fusion_partner_camera|low|standard | 0.1423 |
| fusion_cross_sonar|low|standard | 0.0795 |
| fusion_cross_camera|low|standard | 0.2881 |
| product|low|standard | 0.0136 |
| prior_corrected_product|low|standard | 0.0128 |
| gated_public|low|standard | 0.0120 |
| gated_cells|low|standard | 0.0122 |
| oracle_select|low|standard | 0.0060 |
| fusion_sonar_last1|low|standard | 0.0441 |
| fusion_sonar_last3|low|standard | 0.0403 |
| fusion_sonar_last6|low|standard | 0.0341 |
| fusion_camera_last1|low|standard | 0.0835 |
| fusion_camera_last3|low|standard | 0.0718 |
| fusion_camera_last6|low|standard | 0.0544 |

### camera_not_yet

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0757 |
| pooled|clean|clean | 0.0669 |
| fusion|clean|standard | 0.0783 |
| pooled|clean|standard | 0.0685 |
| fusion|clean|degraded | 0.0821 |
| pooled|clean|degraded | 0.0804 |
| fusion|low|clean | 0.0745 |
| pooled|low|clean | 0.0668 |
| fusion|low|standard | 0.0769 |
| pooled|low|standard | 0.0683 |
| fusion|low|degraded | 0.0794 |
| pooled|low|degraded | 0.0802 |
| fusion|high|clean | 0.0770 |
| pooled|high|clean | 0.0803 |
| fusion|high|standard | 0.0787 |
| pooled|high|standard | 0.0827 |
| fusion|high|degraded | 0.0784 |
| pooled|high|degraded | 0.0961 |
| fusion_camera_only|clean|- | 0.2077 |
| optical_arbiter|clean|- | 0.1598 |
| optical_broad|clean|- | 0.2059 |
| fusion_camera_only|low|- | 0.2072 |
| optical_arbiter|low|- | 0.1599 |
| optical_broad|low|- | 0.2046 |
| fusion_camera_only|high|- | 0.2143 |
| optical_arbiter|high|- | 0.2090 |
| optical_broad|high|- | 0.2209 |
| fusion_sonar_only|-|clean | 0.0950 |
| acoustic_arbiter|-|clean | 0.0693 |
| acoustic_broad|-|clean | 0.0935 |
| fusion_sonar_only|-|standard | 0.0982 |
| acoustic_arbiter|-|standard | 0.0710 |
| acoustic_broad|-|standard | 0.0957 |
| fusion_sonar_only|-|degraded | 0.0961 |
| acoustic_arbiter|-|degraded | 0.0850 |
| acoustic_broad|-|degraded | 0.0947 |
| fusion_partner_sonar|low|standard | 0.1409 |
| fusion_partner_camera|low|standard | 0.0935 |
| fusion_cross_sonar|low|standard | 0.3248 |
| fusion_cross_camera|low|standard | 0.3018 |
| product|low|standard | 0.0769 |
| prior_corrected_product|low|standard | 0.0721 |
| gated_public|low|standard | 0.0679 |
| gated_cells|low|standard | 0.0683 |
| oracle_select|low|standard | 0.0355 |
| fusion_sonar_last1|low|standard | 0.2021 |
| fusion_sonar_last3|low|standard | 0.1896 |
| fusion_sonar_last6|low|standard | 0.1646 |
| fusion_camera_last1|low|standard | 0.0977 |
| fusion_camera_last3|low|standard | 0.0964 |
| fusion_camera_last6|low|standard | 0.0933 |

### new_information

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0027 |
| pooled|clean|clean | 0.0057 |
| fusion|clean|standard | 0.0041 |
| pooled|clean|standard | 0.0070 |
| fusion|clean|degraded | 0.0053 |
| pooled|clean|degraded | 0.0082 |
| fusion|low|clean | 0.0023 |
| pooled|low|clean | 0.0057 |
| fusion|low|standard | 0.0036 |
| pooled|low|standard | 0.0070 |
| fusion|low|degraded | 0.0046 |
| pooled|low|degraded | 0.0082 |
| fusion|high|clean | 0.0021 |
| pooled|high|clean | 0.0067 |
| fusion|high|standard | 0.0033 |
| pooled|high|standard | 0.0083 |
| fusion|high|degraded | 0.0041 |
| pooled|high|degraded | 0.0096 |
| fusion_camera_only|clean|- | 0.1023 |
| optical_arbiter|clean|- | 0.0912 |
| optical_broad|clean|- | 0.1015 |
| fusion_camera_only|low|- | 0.1017 |
| optical_arbiter|low|- | 0.0913 |
| optical_broad|low|- | 0.1022 |
| fusion_camera_only|high|- | 0.1042 |
| optical_arbiter|high|- | 0.1024 |
| optical_broad|high|- | 0.1027 |
| fusion_sonar_only|-|clean | 0.0020 |
| acoustic_arbiter|-|clean | 0.0056 |
| acoustic_broad|-|clean | 0.0023 |
| fusion_sonar_only|-|standard | 0.0031 |
| acoustic_arbiter|-|standard | 0.0068 |
| acoustic_broad|-|standard | 0.0028 |
| fusion_sonar_only|-|degraded | 0.0035 |
| acoustic_arbiter|-|degraded | 0.0071 |
| acoustic_broad|-|degraded | 0.0028 |
| fusion_partner_sonar|low|standard | 0.0737 |
| fusion_partner_camera|low|standard | 0.0060 |
| fusion_cross_sonar|low|standard | 0.1355 |
| fusion_cross_camera|low|standard | 0.0801 |
| product|low|standard | 0.0085 |
| prior_corrected_product|low|standard | 0.0091 |
| gated_public|low|standard | 0.0059 |
| gated_cells|low|standard | 0.0068 |
| oracle_select|low|standard | 0.0031 |
| fusion_sonar_last1|low|standard | 0.0979 |
| fusion_sonar_last3|low|standard | 0.0885 |
| fusion_sonar_last6|low|standard | 0.0693 |
| fusion_camera_last1|low|standard | 0.0031 |
| fusion_camera_last3|low|standard | 0.0032 |
| fusion_camera_last6|low|standard | 0.0033 |

### sensing_vs_camera_memory

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0025 |
| pooled|clean|clean | 0.0010 |
| fusion|clean|standard | 0.0036 |
| pooled|clean|standard | 0.0013 |
| fusion|clean|degraded | 0.0049 |
| pooled|clean|degraded | 0.0017 |
| fusion|low|clean | 0.0020 |
| pooled|low|clean | 0.0009 |
| fusion|low|standard | 0.0030 |
| pooled|low|standard | 0.0013 |
| fusion|low|degraded | 0.0040 |
| pooled|low|degraded | 0.0017 |
| fusion|high|clean | 0.0017 |
| pooled|high|clean | 0.0052 |
| fusion|high|standard | 0.0025 |
| pooled|high|standard | 0.0079 |
| fusion|high|degraded | 0.0032 |
| pooled|high|degraded | 0.0101 |
| fusion_camera_only|clean|- | 0.0757 |
| optical_arbiter|clean|- | 0.0123 |
| optical_broad|clean|- | 0.0723 |
| fusion_camera_only|low|- | 0.0757 |
| optical_arbiter|low|- | 0.0123 |
| optical_broad|low|- | 0.0734 |
| fusion_camera_only|high|- | 0.0803 |
| optical_arbiter|high|- | 0.0778 |
| optical_broad|high|- | 0.0757 |
| fusion_sonar_only|-|clean | 0.0013 |
| acoustic_arbiter|-|clean | 0.0045 |
| acoustic_broad|-|clean | 0.0015 |
| fusion_sonar_only|-|standard | 0.0020 |
| acoustic_arbiter|-|standard | 0.0060 |
| acoustic_broad|-|standard | 0.0019 |
| fusion_sonar_only|-|degraded | 0.0024 |
| acoustic_arbiter|-|degraded | 0.0067 |
| acoustic_broad|-|degraded | 0.0020 |
| fusion_partner_sonar|low|standard | 0.0589 |
| fusion_partner_camera|low|standard | 0.0065 |
| fusion_cross_sonar|low|standard | 0.1134 |
| fusion_cross_camera|low|standard | 0.0632 |
| product|low|standard | 0.0023 |
| prior_corrected_product|low|standard | 0.0019 |
| gated_public|low|standard | 0.0020 |
| gated_cells|low|standard | 0.0060 |
| oracle_select|low|standard | 0.0003 |
| fusion_sonar_last1|low|standard | 0.0662 |
| fusion_sonar_last3|low|standard | 0.0480 |
| fusion_sonar_last6|low|standard | 0.0231 |
| fusion_camera_last1|low|standard | 0.0022 |
| fusion_camera_last3|low|standard | 0.0024 |
| fusion_camera_last6|low|standard | 0.0028 |

### camera_advantage

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0001 |
| pooled|clean|clean | 0.0006 |
| fusion|clean|standard | 0.0001 |
| pooled|clean|standard | 0.0007 |
| fusion|clean|degraded | 0.0000 |
| pooled|clean|degraded | 0.0007 |
| fusion|low|clean | 0.0003 |
| pooled|low|clean | 0.0009 |
| fusion|low|standard | 0.0003 |
| pooled|low|standard | 0.0011 |
| fusion|low|degraded | 0.0002 |
| pooled|low|degraded | 0.0012 |
| fusion|high|clean | 0.0174 |
| pooled|high|clean | 0.0238 |
| fusion|high|standard | 0.0174 |
| pooled|high|standard | 0.0241 |
| fusion|high|degraded | 0.0171 |
| pooled|high|degraded | 0.0254 |
| fusion_camera_only|clean|- | 0.0001 |
| optical_arbiter|clean|- | 0.0001 |
| optical_broad|clean|- | 0.0000 |
| fusion_camera_only|low|- | 0.0001 |
| optical_arbiter|low|- | 0.0002 |
| optical_broad|low|- | 0.0001 |
| fusion_camera_only|high|- | 0.0184 |
| optical_arbiter|high|- | 0.0171 |
| optical_broad|high|- | 0.0175 |
| fusion_sonar_only|-|clean | 0.1452 |
| acoustic_arbiter|-|clean | 0.1061 |
| acoustic_broad|-|clean | 0.1442 |
| fusion_sonar_only|-|standard | 0.1475 |
| acoustic_arbiter|-|standard | 0.1082 |
| acoustic_broad|-|standard | 0.1475 |
| fusion_sonar_only|-|degraded | 0.1467 |
| acoustic_arbiter|-|degraded | 0.1197 |
| acoustic_broad|-|degraded | 0.1465 |
| fusion_partner_sonar|low|standard | 0.0019 |
| fusion_partner_camera|low|standard | 0.2269 |
| fusion_cross_sonar|low|standard | 0.0012 |
| fusion_cross_camera|low|standard | 0.4429 |
| product|low|standard | 0.0005 |
| prior_corrected_product|low|standard | 0.0008 |
| gated_public|low|standard | 0.0002 |
| gated_cells|low|standard | 0.0002 |
| oracle_select|low|standard | 0.0001 |
| fusion_sonar_last1|low|standard | 0.0002 |
| fusion_sonar_last3|low|standard | 0.0002 |
| fusion_sonar_last6|low|standard | 0.0002 |
| fusion_camera_last1|low|standard | 0.1347 |
| fusion_camera_last3|low|standard | 0.1097 |
| fusion_camera_last6|low|standard | 0.0730 |

### prior_only

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.1223 |
| pooled|clean|clean | 0.1059 |
| fusion|clean|standard | 0.1257 |
| pooled|clean|standard | 0.1076 |
| fusion|clean|degraded | 0.1311 |
| pooled|clean|degraded | 0.1264 |
| fusion|low|clean | 0.1206 |
| pooled|low|clean | 0.1057 |
| fusion|low|standard | 0.1237 |
| pooled|low|standard | 0.1074 |
| fusion|low|degraded | 0.1273 |
| pooled|low|degraded | 0.1261 |
| fusion|high|clean | 0.1248 |
| pooled|high|clean | 0.1273 |
| fusion|high|standard | 0.1270 |
| pooled|high|standard | 0.1303 |
| fusion|high|degraded | 0.1260 |
| pooled|high|degraded | 0.1515 |
| fusion_camera_only|clean|- | 0.2765 |
| optical_arbiter|clean|- | 0.2043 |
| optical_broad|clean|- | 0.2741 |
| fusion_camera_only|low|- | 0.2760 |
| optical_arbiter|low|- | 0.2044 |
| optical_broad|low|- | 0.2714 |
| fusion_camera_only|high|- | 0.2862 |
| optical_arbiter|high|- | 0.2787 |
| optical_broad|high|- | 0.2982 |
| fusion_sonar_only|-|clean | 0.1551 |
| acoustic_arbiter|-|clean | 0.1101 |
| acoustic_broad|-|clean | 0.1528 |
| fusion_sonar_only|-|standard | 0.1596 |
| acoustic_arbiter|-|standard | 0.1122 |
| acoustic_broad|-|standard | 0.1560 |
| fusion_sonar_only|-|degraded | 0.1560 |
| acoustic_arbiter|-|degraded | 0.1349 |
| acoustic_broad|-|degraded | 0.1545 |
| fusion_partner_sonar|low|standard | 0.1828 |
| fusion_partner_camera|low|standard | 0.1495 |
| fusion_cross_sonar|low|standard | 0.4501 |
| fusion_cross_camera|low|standard | 0.4474 |
| product|low|standard | 0.1204 |
| prior_corrected_product|low|standard | 0.1119 |
| gated_public|low|standard | 0.1074 |
| gated_cells|low|standard | 0.1074 |
| oracle_select|low|standard | 0.0562 |
| fusion_sonar_last1|low|standard | 0.2701 |
| fusion_sonar_last3|low|standard | 0.2557 |
| fusion_sonar_last6|low|standard | 0.2270 |
| fusion_camera_last1|low|standard | 0.1589 |
| fusion_camera_last3|low|standard | 0.1565 |
| fusion_camera_last6|low|standard | 0.1514 |

### both_now

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0000 |
| pooled|clean|clean | 0.0000 |
| fusion|clean|standard | 0.0000 |
| pooled|clean|standard | 0.0001 |
| fusion|clean|degraded | 0.0000 |
| pooled|clean|degraded | 0.0001 |
| fusion|low|clean | 0.0000 |
| pooled|low|clean | 0.0001 |
| fusion|low|standard | 0.0000 |
| pooled|low|standard | 0.0001 |
| fusion|low|degraded | 0.0000 |
| pooled|low|degraded | 0.0001 |
| fusion|high|clean | 0.0004 |
| pooled|high|clean | 0.0008 |
| fusion|high|standard | 0.0010 |
| pooled|high|standard | 0.0014 |
| fusion|high|degraded | 0.0012 |
| pooled|high|degraded | 0.0021 |
| fusion_camera_only|clean|- | 0.0000 |
| optical_arbiter|clean|- | 0.0001 |
| optical_broad|clean|- | 0.0000 |
| fusion_camera_only|low|- | 0.0001 |
| optical_arbiter|low|- | 0.0002 |
| optical_broad|low|- | 0.0001 |
| fusion_camera_only|high|- | 0.0127 |
| optical_arbiter|high|- | 0.0123 |
| optical_broad|high|- | 0.0119 |
| fusion_sonar_only|-|clean | 0.0007 |
| acoustic_arbiter|-|clean | 0.0046 |
| acoustic_broad|-|clean | 0.0008 |
| fusion_sonar_only|-|standard | 0.0017 |
| acoustic_arbiter|-|standard | 0.0062 |
| acoustic_broad|-|standard | 0.0017 |
| fusion_sonar_only|-|degraded | 0.0023 |
| acoustic_arbiter|-|degraded | 0.0070 |
| acoustic_broad|-|degraded | 0.0018 |
| fusion_partner_sonar|low|standard | 0.0073 |
| fusion_partner_camera|low|standard | 0.0646 |
| fusion_cross_sonar|low|standard | 0.0031 |
| fusion_cross_camera|low|standard | 0.0619 |
| product|low|standard | 0.0001 |
| prior_corrected_product|low|standard | 0.0000 |
| gated_public|low|standard | 0.0002 |
| gated_cells|low|standard | 0.0002 |
| oracle_select|low|standard | 0.0000 |
| fusion_sonar_last1|low|standard | 0.0001 |
| fusion_sonar_last3|low|standard | 0.0001 |
| fusion_sonar_last6|low|standard | 0.0001 |
| fusion_camera_last1|low|standard | 0.0016 |
| fusion_camera_last3|low|standard | 0.0013 |
| fusion_camera_last6|low|standard | 0.0009 |

### camera_memory

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0871 |
| pooled|clean|clean | 0.0090 |
| fusion|clean|standard | 0.0888 |
| pooled|clean|standard | 0.0091 |
| fusion|clean|degraded | 0.0914 |
| pooled|clean|degraded | 0.0135 |
| fusion|low|clean | 0.0861 |
| pooled|low|clean | 0.0094 |
| fusion|low|standard | 0.0879 |
| pooled|low|standard | 0.0094 |
| fusion|low|degraded | 0.0894 |
| pooled|low|degraded | 0.0138 |
| fusion|high|clean | 0.0930 |
| pooled|high|clean | 0.1111 |
| fusion|high|standard | 0.0941 |
| pooled|high|standard | 0.1134 |
| fusion|high|degraded | 0.0948 |
| pooled|high|degraded | 0.1237 |
| fusion_camera_only|clean|- | 0.1448 |
| optical_arbiter|clean|- | 0.0128 |
| optical_broad|clean|- | 0.1363 |
| fusion_camera_only|low|- | 0.1433 |
| optical_arbiter|low|- | 0.0129 |
| optical_broad|low|- | 0.1337 |
| fusion_camera_only|high|- | 0.1555 |
| optical_arbiter|high|- | 0.2069 |
| optical_broad|high|- | 0.1471 |
| fusion_sonar_only|-|clean | 0.1408 |
| acoustic_arbiter|-|clean | 0.1001 |
| acoustic_broad|-|clean | 0.1377 |
| fusion_sonar_only|-|standard | 0.1443 |
| acoustic_arbiter|-|standard | 0.1021 |
| acoustic_broad|-|standard | 0.1412 |
| fusion_sonar_only|-|degraded | 0.1410 |
| acoustic_arbiter|-|degraded | 0.1242 |
| acoustic_broad|-|degraded | 0.1401 |
| fusion_partner_sonar|low|standard | 0.1390 |
| fusion_partner_camera|low|standard | 0.1482 |
| fusion_cross_sonar|low|standard | 0.3356 |
| fusion_cross_camera|low|standard | 0.4214 |
| product|low|standard | 0.0098 |
| prior_corrected_product|low|standard | 0.0091 |
| gated_public|low|standard | 0.0099 |
| gated_cells|low|standard | 0.0094 |
| oracle_select|low|standard | 0.0016 |
| fusion_sonar_last1|low|standard | 0.1345 |
| fusion_sonar_last3|low|standard | 0.1183 |
| fusion_sonar_last6|low|standard | 0.0994 |
| fusion_camera_last1|low|standard | 0.1412 |
| fusion_camera_last3|low|standard | 0.1328 |
| fusion_camera_last6|low|standard | 0.1181 |

## Calibration (ECE, nominal pair)

| system | box | camera_not_yet | prior_only |
|---|---|---|---|
| fusion | 0.0073 [0.0050, 0.0101] | 0.0371 [0.0282, 0.0478] | 0.0602 [0.0465, 0.0775] |
| fusion_camera_only | 0.0281 [0.0192, 0.0385] | 0.1502 [0.1237, 0.1733] | 0.2529 [0.2140, 0.2875] |
| fusion_sonar_only | 0.0550 [0.0477, 0.0627] | 0.0584 [0.0438, 0.0760] | 0.0949 [0.0709, 0.1245] |
| optical_arbiter | 0.0153 [0.0093, 0.0224] | 0.0909 [0.0694, 0.1126] | 0.1603 [0.1226, 0.1968] |
| acoustic_arbiter | 0.0126 [0.0094, 0.0167] | 0.0124 [0.0092, 0.0188] | 0.0229 [0.0161, 0.0357] |
| product | 0.0089 [0.0058, 0.0128] | 0.0521 [0.0426, 0.0627] | 0.0832 [0.0689, 0.1012] |
| prior_corrected_product | 0.0068 [0.0046, 0.0094] | 0.0403 [0.0327, 0.0477] | 0.0634 [0.0519, 0.0746] |
| pooled | 0.0048 [0.0029, 0.0074] | 0.0297 [0.0236, 0.0379] | 0.0495 [0.0392, 0.0638] |
| gated_public | 0.0045 [0.0027, 0.0070] | 0.0292 [0.0230, 0.0370] | 0.0494 [0.0390, 0.0635] |

## Metamers (pair level, difference pixels, nominal pair)

```
{
 "acceptance": {
  "camera": {
   "accepted": 32,
   "tried": 144,
   "rejections": {
    "edit too small": 96,
    "edited shape too small": 16
   },
   "K1_all_identical": true,
   "K1_identical_share": 1.0,
   "K2_other_sensor_differs_share": 1.0,
   "K3_blind_outputs_identical": true,
   "edit_pixels_mean": 81.375
  },
  "sonar": {
   "accepted": 32,
   "tried": 33,
   "rejections": {
    "edit too small": 1
   },
   "K1_all_identical": true,
   "K1_identical_share": 1.0,
   "K2_other_sensor_differs_share": 1.0,
   "K3_blind_outputs_identical": true,
   "edit_pixels_mean": 52.3125
  },
  "double": {
   "accepted": 32,
   "tried": 84,
   "rejections": {
    "edit too small": 52
   },
   "K1_all_identical": true,
   "K1_identical_share": 1.0,
   "K2_other_sensor_differs_share": null,
   "K3_blind_outputs_identical": true,
   "edit_pixels_mean": 32.09375
  },
  "accepted": true
 },
 "camera": {
  "pairs": 32,
  "difference_pixels_mean": 976.5,
  "fusion_pair": 0.06727170313854479,
  "fusion_camera_only_pair": 0.3617934831594014,
  "fusion_sonar_only_pair": 0.06695884437421226,
  "fusion_minus_blind_pair": {
   "estimate": -0.2945217800208567,
   "low": -0.3115422011823844,
   "high": -0.2751815343424596
  },
  "fusion_original": 0.09337743045611269,
  "fusion_camera_only_original": 0.4758122306795781,
  "fusion_sonar_only_original": 0.10860111406404632,
  "fusion_minus_blind_original": {
   "estimate": -0.3824348002234655,
   "low": -0.45745501539422617,
   "high": -0.3020759088266173
  },
  "fusion_edited": 0.04116597582097687,
  "fusion_camera_only_edited": 0.24777473563922475,
  "fusion_sonar_only_edited": 0.025316574684378184,
  "fusion_minus_blind_edited": {
   "estimate": -0.20660875981824786,
   "low": -0.27036568348871437,
   "high": -0.14976033382503132
  }
 },
 "sonar": {
  "pairs": 32,
  "difference_pixels_mean": 627.75,
  "fusion_pair": 0.03355646586076584,
  "fusion_camera_only_pair": 0.031530703781768664,
  "fusion_sonar_only_pair": 0.36940427419449373,
  "fusion_minus_blind_pair": {
   "estimate": -0.33584780833372796,
   "low": -0.35770195747432715,
   "high": -0.3123930476128845
  },
  "fusion_original": 0.029038377730187238,
  "fusion_camera_only_original": 0.022853268589885307,
  "fusion_sonar_only_original": 0.12366493312256668,
  "fusion_minus_blind_original": {
   "estimate": -0.09462655539237945,
   "low": -0.13458576721361426,
   "high": -0.05818704874843687
  },
  "fusion_edited": 0.03807455399134445,
  "fusion_camera_only_edited": 0.04020813897365202,
  "fusion_sonar_only_edited": 0.6151436152664208,
  "fusion_minus_blind_edited": {
   "estimate": -0.5770690612750764,
   "low": -0.6481707460139127,
   "high": -0.5030300220667663
  }
 },
 "double": {
  "pairs": 32,
  "difference_pixels_mean": 385.125,
  "fusion_pair": 0.365089327201546,
  "fusion_camera_only_pair": 0.41090968879192,
  "fusion_sonar_only_pair": 0.35120653970280763,
  "fusion_original": 0.15141124547870766,
  "fusion_camera_only_original": 0.03959812883576918,
  "fusion_sonar_only_original": 0.16257836223088978,
  "fusion_edited": 0.5787674089243843,
  "fusion_camera_only_edited": 0.7822212487480708,
  "fusion_sonar_only_edited": 0.5398347171747256
 }
}
```

## Region shares (of all pixels inside the dilated box)

| region | share | scenes with pixels | empty-scene share |
|---|---|---|---|
| new_information | 0.0636 | 58 | 0.396 |
| new_information_object | 0.0072 | 49 | 0.490 |
| new_information_free | 0.0564 | 58 | 0.396 |
| sensing_vs_camera_memory | 0.0416 | 71 | 0.260 |
| sensing_vs_camera_memory_object | 0.0041 | 66 | 0.312 |
| sensing_vs_camera_memory_free | 0.0375 | 71 | 0.260 |
| camera_advantage | 0.4342 | 96 | 0.000 |
| camera_advantage_object | 0.2346 | 96 | 0.000 |
| camera_advantage_free | 0.1996 | 96 | 0.000 |
| prior_only | 0.0987 | 56 | 0.417 |
| prior_only_object | 0.0555 | 49 | 0.490 |
| prior_only_free | 0.0432 | 56 | 0.417 |
| both_now | 0.3005 | 96 | 0.000 |
| both_now_object | 0.0313 | 96 | 0.000 |
| both_now_free | 0.2692 | 96 | 0.000 |
| camera_memory | 0.0588 | 70 | 0.271 |
| camera_memory_object | 0.0310 | 66 | 0.312 |
| camera_memory_free | 0.0278 | 70 | 0.271 |
| box | 1.0000 | 96 | 0.000 |
| box_object | 0.3642 | 96 | 0.000 |
| box_free | 0.6358 | 96 | 0.000 |
| camera_not_yet | 0.1650 | 58 | 0.396 |
| camera_not_yet_object | 0.0633 | 49 | 0.490 |
| camera_not_yet_free | 0.1017 | 58 | 0.396 |

Figures: examples.png, metamers.png, ladder.png, reveal.png.
