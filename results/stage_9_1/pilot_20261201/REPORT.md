# Stage 9.1 report (pilot)

Scenes: 24; device mps; protected files verified: 2448; kit accepted: True.

## Primary contrasts (FusionNet, nominal pair optical low, acoustic standard; ratio-of-sums Brier, scene bootstrap 95% intervals)

- **U1_fusion_vs_camera_only**: **both sensors better**, -0.0214 [-0.0368, -0.0107] (terms 0.0150 and 0.0364; scenes with pixels 24/24)
- **U2_fusion_vs_sonar_only**: **both sensors better**, -0.0708 [-0.0806, -0.0614] (terms 0.0150 and 0.0858; scenes with pixels 24/24)
- **U3_sonar_shape_evidence**: **matched sonar better**, -0.0559 [-0.0726, -0.0321] (terms 0.0672 and 0.1231; scenes with pixels 11/24)
- **U4_camera_evidence**: **matched camera better**, -0.2289 [-0.2365, -0.2217] (terms 0.0002 and 0.2291; scenes with pixels 24/24)

Wording rule (frozen): Every claim names its contrast, region, condition pair and system. U1 and U2 compare FusionNet with itself with one sensor removed (like for like); they show what each sensor adds inside one model, not that fusion beats the best single-sensor system, which the secondary V contrasts address. U3 and U4 isolate scene-specific shape evidence: the partner sequence has the same trajectory and draws. A gain that survives mismatch is pooled prior, not evidence.

No correction for multiplicity is applied. PRIVILEGED systems: gated_cells, oracle_select.

## All contrasts

| id | role | estimate [95%] | terms | scenes with pixels |
|---|---|---|---|---|
| U1_fusion_vs_camera_only | primary | -0.0214 [-0.0368, -0.0107] | 0.0150, 0.0364 | 24/24 |
| U2_fusion_vs_sonar_only | primary | -0.0708 [-0.0806, -0.0614] | 0.0150, 0.0858 | 24/24 |
| U3_sonar_shape_evidence | primary | -0.0559 [-0.0726, -0.0321] | 0.0672, 0.1231 | 11/24 |
| U4_camera_evidence | primary | -0.2289 [-0.2365, -0.2217] | 0.0002, 0.2291 | 24/24 |
| S_ladder_sonar_fusion_cross_sonar_minus_fusion_camera_only | secondary | +0.0897 [+0.0714, +0.1114] | 0.2812, 0.1916 | 11/24 |
| S_ladder_sonar_fusion_partner_sonar_minus_fusion_cross_sonar | secondary | -0.1581 [-0.1815, -0.1079] | 0.1231, 0.2812 | 11/24 |
| S_ladder_sonar_fusion_minus_fusion_partner_sonar | secondary | -0.0559 [-0.0726, -0.0321] | 0.0672, 0.1231 | 11/24 |
| S_ladder_sonar_fusion_minus_fusion_camera_only | secondary | -0.1244 [-0.1704, -0.0738] | 0.0672, 0.1916 | 11/24 |
| S_ladder_camera_fusion_cross_camera_minus_fusion_sonar_only | secondary | +0.2908 [+0.2566, +0.3264] | 0.4352, 0.1444 | 24/24 |
| S_ladder_camera_fusion_partner_camera_minus_fusion_cross_camera | secondary | -0.2061 [-0.2363, -0.1742] | 0.2291, 0.4352 | 24/24 |
| S_ladder_camera_fusion_minus_fusion_partner_camera | secondary | -0.2289 [-0.2365, -0.2217] | 0.0002, 0.2291 | 24/24 |
| S_ladder_camera_fusion_minus_fusion_sonar_only | secondary | -0.1441 [-0.1584, -0.1309] | 0.0002, 0.1444 | 24/24 |
| S_U1_fusion_vs_camera_only_object | secondary | -0.0536 [-0.0978, -0.0245] | 0.0215, 0.0751 | 24/24 |
| S_U1_fusion_vs_camera_only_free | secondary | -0.0025 [-0.0047, -0.0002] | 0.0112, 0.0137 | 24/24 |
| S_U1_fusion_vs_camera_only_familiar | secondary | -0.0267 [-0.0505, -0.0117] | 0.0135, 0.0402 | 24/24 |
| S_U1_fusion_vs_camera_only_polygons | secondary | -0.0148 [-0.0246, -0.0073] | 0.0061, 0.0208 | 24/24 |
| S_U1_fusion_vs_camera_only_scale_10 | secondary | -0.0316 [-0.0539, -0.0145] | 0.0126, 0.0442 | 24/24 |
| S_U1_fusion_vs_camera_only_scale_20 | secondary | -0.0335 [-0.0590, -0.0158] | 0.0232, 0.0568 | 24/24 |
| S_U1_fusion_vs_camera_only_geometry | secondary | -0.0109 [-0.0161, -0.0063] | 0.0190, 0.0298 | 24/24 |
| S_U1_fusion_vs_camera_only_motion | secondary | -0.0290 [-0.0548, -0.0107] | 0.0148, 0.0439 | 24/24 |
| S_U1_fusion_vs_camera_only_combined | secondary | -0.0122 [-0.0198, -0.0057] | 0.0198, 0.0320 | 24/24 |
| S_U1_fusion_vs_camera_only_compositions | secondary | -0.0142 [-0.0249, -0.0067] | 0.0085, 0.0227 | 24/24 |
| S_U2_fusion_vs_sonar_only_object | secondary | -0.1409 [-0.1695, -0.1163] | 0.0215, 0.1624 | 24/24 |
| S_U2_fusion_vs_sonar_only_free | secondary | -0.0298 [-0.0356, -0.0238] | 0.0112, 0.0409 | 24/24 |
| S_U2_fusion_vs_sonar_only_familiar | secondary | -0.0766 [-0.0985, -0.0575] | 0.0135, 0.0901 | 24/24 |
| S_U2_fusion_vs_sonar_only_polygons | secondary | -0.0246 [-0.0282, -0.0211] | 0.0061, 0.0307 | 24/24 |
| S_U2_fusion_vs_sonar_only_scale_10 | secondary | -0.0533 [-0.0644, -0.0430] | 0.0126, 0.0660 | 24/24 |
| S_U2_fusion_vs_sonar_only_scale_20 | secondary | -0.1401 [-0.1666, -0.1167] | 0.0232, 0.1633 | 24/24 |
| S_U2_fusion_vs_sonar_only_geometry | secondary | -0.0632 [-0.0710, -0.0538] | 0.0190, 0.0821 | 24/24 |
| S_U2_fusion_vs_sonar_only_motion | secondary | -0.0817 [-0.0978, -0.0659] | 0.0148, 0.0966 | 24/24 |
| S_U2_fusion_vs_sonar_only_combined | secondary | -0.0631 [-0.0744, -0.0504] | 0.0198, 0.0829 | 24/24 |
| S_U2_fusion_vs_sonar_only_compositions | secondary | -0.0355 [-0.0420, -0.0295] | 0.0085, 0.0440 | 24/24 |
| S_U3_sonar_shape_evidence_object | secondary | -0.0871 [-0.1109, -0.0607] | 0.1190, 0.2061 | 10/24 |
| S_U3_sonar_shape_evidence_free | secondary | -0.0410 [-0.0583, -0.0202] | 0.0423, 0.0832 | 11/24 |
| S_U3_sonar_shape_evidence_familiar | secondary | -0.0245 [-0.0459, +0.0004] | 0.0636, 0.0881 | 10/24 |
| S_U3_sonar_shape_evidence_polygons | secondary | -0.0428 [-0.0538, -0.0170] | 0.0205, 0.0633 | 10/24 |
| S_U3_sonar_shape_evidence_scale_10 | secondary | -0.0254 [-0.0475, +0.0005] | 0.0536, 0.0790 | 6/24 |
| S_U3_sonar_shape_evidence_scale_20 | secondary | -0.0242 [-0.0444, -0.0000] | 0.1224, 0.1466 | 11/24 |
| S_U3_sonar_shape_evidence_geometry | secondary | -0.0923 [-0.1218, -0.0386] | 0.0538, 0.1461 | 10/24 |
| S_U3_sonar_shape_evidence_motion | secondary | -0.0210 [-0.0484, +0.0003] | 0.0658, 0.0868 | 10/24 |
| S_U3_sonar_shape_evidence_combined | secondary | -0.0856 [-0.1162, -0.0399] | 0.0959, 0.1814 | 10/24 |
| S_U3_sonar_shape_evidence_compositions | secondary | -0.1036 [-0.1247, -0.0855] | 0.0331, 0.1367 | 11/24 |
| S_U4_camera_evidence_object | secondary | -0.2219 [-0.2300, -0.2146] | 0.0002, 0.2222 | 24/24 |
| S_U4_camera_evidence_free | secondary | -0.2372 [-0.2476, -0.2276] | 0.0002, 0.2374 | 24/24 |
| S_U4_camera_evidence_familiar | secondary | -0.1955 [-0.1995, -0.1922] | 0.0000, 0.1955 | 24/24 |
| S_U4_camera_evidence_polygons | secondary | -0.1286 [-0.1543, -0.1056] | 0.0001, 0.1287 | 24/24 |
| S_U4_camera_evidence_scale_10 | secondary | -0.1796 [-0.1828, -0.1766] | 0.0001, 0.1797 | 24/24 |
| S_U4_camera_evidence_scale_20 | secondary | -0.2027 [-0.2062, -0.1994] | 0.0000, 0.2027 | 24/24 |
| S_U4_camera_evidence_geometry | secondary | -0.3563 [-0.3719, -0.3390] | 0.0011, 0.3574 | 24/24 |
| S_U4_camera_evidence_motion | secondary | -0.1972 [-0.2035, -0.1930] | 0.0000, 0.1973 | 24/24 |
| S_U4_camera_evidence_combined | secondary | -0.3596 [-0.3751, -0.3427] | 0.0010, 0.3607 | 24/24 |
| S_U4_camera_evidence_compositions | secondary | -0.2570 [-0.3027, -0.2141] | 0.0001, 0.2571 | 24/24 |
| V1_camera_only_vs_optical_broad_box | secondary validity | +0.0016 [+0.0002, +0.0032] | 0.0364, 0.0347 | 24/24 |
| V2_sonar_only_vs_acoustic_broad_box | secondary validity | -0.0025 [-0.0053, +0.0002] | 0.0858, 0.0882 | 24/24 |
| V1_camera_only_vs_optical_broad_camera_advantage | secondary validity | +0.0000 [+0.0000, +0.0000] | 0.0001, 0.0001 | 24/24 |
| V2_sonar_only_vs_acoustic_broad_camera_advantage | secondary validity | -0.0046 [-0.0101, +0.0004] | 0.1444, 0.1490 | 24/24 |
| V1_camera_only_vs_optical_broad_camera_not_yet | secondary validity | +0.0010 [-0.0026, +0.0065] | 0.1916, 0.1906 | 11/24 |
| V2_sonar_only_vs_acoustic_broad_camera_not_yet | secondary validity | +0.0015 [-0.0021, +0.0047] | 0.0833, 0.0818 | 11/24 |
| V_fusion_vs_optical_arbiter_box | secondary external | -0.0025 [-0.0165, +0.0063] | 0.0150, 0.0175 | 24/24 |
| V_fusion_vs_acoustic_arbiter_box | secondary external | -0.0509 [-0.0566, -0.0449] | 0.0150, 0.0658 | 24/24 |
| V_pooled_vs_optical_arbiter_box | secondary external | -0.0081 [-0.0192, -0.0016] | 0.0094, 0.0175 | 24/24 |
| V_pooled_vs_acoustic_arbiter_box | secondary external | -0.0565 [-0.0635, -0.0483] | 0.0094, 0.0658 | 24/24 |
| V_fusion_vs_optical_arbiter_new_information | secondary external | -0.0777 [-0.0979, -0.0469] | 0.0016, 0.0794 | 11/24 |
| V_fusion_vs_acoustic_arbiter_new_information | secondary external | -0.0038 [-0.0065, -0.0005] | 0.0016, 0.0055 | 11/24 |
| V_pooled_vs_optical_arbiter_new_information | secondary external | -0.0710 [-0.0874, -0.0444] | 0.0083, 0.0794 | 11/24 |
| V_pooled_vs_acoustic_arbiter_new_information | secondary external | +0.0029 [+0.0009, +0.0041] | 0.0083, 0.0055 | 11/24 |
| V_fusion_vs_optical_arbiter_sensing_vs_camera_memory | secondary external | -0.0102 [-0.0199, -0.0012] | 0.0017, 0.0120 | 19/24 |
| V_fusion_vs_acoustic_arbiter_sensing_vs_camera_memory | secondary external | -0.0033 [-0.0049, -0.0019] | 0.0017, 0.0051 | 19/24 |
| V_pooled_vs_optical_arbiter_sensing_vs_camera_memory | secondary external | -0.0094 [-0.0166, -0.0026] | 0.0026, 0.0120 | 19/24 |
| V_pooled_vs_acoustic_arbiter_sensing_vs_camera_memory | secondary external | -0.0025 [-0.0057, +0.0010] | 0.0026, 0.0051 | 19/24 |
| V_fusion_vs_optical_arbiter_camera_advantage | secondary external | +0.0001 [-0.0001, +0.0002] | 0.0002, 0.0002 | 24/24 |
| V_fusion_vs_acoustic_arbiter_camera_advantage | secondary external | -0.1053 [-0.1131, -0.0980] | 0.0002, 0.1056 | 24/24 |
| V_pooled_vs_optical_arbiter_camera_advantage | secondary external | +0.0002 [+0.0001, +0.0003] | 0.0004, 0.0002 | 24/24 |
| V_pooled_vs_acoustic_arbiter_camera_advantage | secondary external | -0.1052 [-0.1130, -0.0979] | 0.0004, 0.1056 | 24/24 |
| V_fusion_vs_optical_arbiter_prior_only | secondary external | -0.0828 [-0.1640, +0.0027] | 0.1148, 0.1976 | 10/24 |
| V_fusion_vs_acoustic_arbiter_prior_only | secondary external | +0.0071 [-0.0030, +0.0154] | 0.1148, 0.1077 | 10/24 |
| V_pooled_vs_optical_arbiter_prior_only | secondary external | -0.0771 [-0.1425, -0.0114] | 0.1205, 0.1976 | 10/24 |
| V_pooled_vs_acoustic_arbiter_prior_only | secondary external | +0.0128 [-0.0145, +0.0308] | 0.1205, 0.1077 | 10/24 |
| V_fusion_vs_optical_arbiter_camera_not_yet | secondary external | -0.0809 [-0.1350, -0.0203] | 0.0672, 0.1480 | 11/24 |
| V_fusion_vs_acoustic_arbiter_camera_not_yet | secondary external | +0.0024 [-0.0025, +0.0077] | 0.0672, 0.0648 | 11/24 |
| V_pooled_vs_optical_arbiter_camera_not_yet | secondary external | -0.0745 [-0.1176, -0.0269] | 0.0735, 0.1480 | 11/24 |
| V_pooled_vs_acoustic_arbiter_camera_not_yet | secondary external | +0.0087 [-0.0069, +0.0196] | 0.0735, 0.0648 | 11/24 |
| L_product_vs_pooled_box | secondary | +0.0000 [+0.0000, +0.0000] | 0.0094, 0.0094 | 24/24 |
| L_prior_corrected_product_vs_pooled_box | secondary | -0.0003 [-0.0019, +0.0008] | 0.0090, 0.0094 | 24/24 |
| L_gated_public_vs_pooled_box | secondary | -0.0002 [-0.0005, -0.0000] | 0.0091, 0.0094 | 24/24 |
| L_fusion_vs_pooled_box | secondary | +0.0056 [+0.0020, +0.0090] | 0.0150, 0.0094 | 24/24 |
| L_oracle_select_vs_pooled_box | secondary, PRIVILEGED bound | -0.0058 [-0.0104, -0.0024] | 0.0035, 0.0094 | 24/24 |
| L_gated_cells_vs_gated_public_box | secondary, PRIVILEGED | +0.0002 [+0.0001, +0.0003] | 0.0093, 0.0091 | 24/24 |
| L_product_vs_pooled_prior_only | secondary | +0.0000 [+0.0000, +0.0000] | 0.1205, 0.1205 | 10/24 |
| L_prior_corrected_product_vs_pooled_prior_only | secondary | -0.0042 [-0.0204, +0.0198] | 0.1163, 0.1205 | 10/24 |
| L_gated_public_vs_pooled_prior_only | secondary | -0.0001 [-0.0006, +0.0003] | 0.1204, 0.1205 | 10/24 |
| L_fusion_vs_pooled_prior_only | secondary | -0.0057 [-0.0229, +0.0176] | 0.1148, 0.1205 | 10/24 |
| L_oracle_select_vs_pooled_prior_only | secondary, PRIVILEGED bound | -0.0663 [-0.0812, -0.0451] | 0.0542, 0.1205 | 10/24 |
| L_gated_cells_vs_gated_public_prior_only | secondary, PRIVILEGED | +0.0001 [-0.0003, +0.0006] | 0.1205, 0.1204 | 10/24 |
| L_product_vs_pooled_camera_not_yet | secondary | +0.0000 [+0.0000, +0.0000] | 0.0735, 0.0735 | 11/24 |
| L_prior_corrected_product_vs_pooled_camera_not_yet | secondary | -0.0026 [-0.0123, +0.0129] | 0.0710, 0.0735 | 11/24 |
| L_gated_public_vs_pooled_camera_not_yet | secondary | -0.0014 [-0.0019, -0.0006] | 0.0722, 0.0735 | 11/24 |
| L_fusion_vs_pooled_camera_not_yet | secondary | -0.0064 [-0.0177, +0.0085] | 0.0672, 0.0735 | 11/24 |
| L_oracle_select_vs_pooled_camera_not_yet | secondary, PRIVILEGED bound | -0.0410 [-0.0504, -0.0246] | 0.0325, 0.0735 | 11/24 |
| L_gated_cells_vs_gated_public_camera_not_yet | secondary, PRIVILEGED | +0.0002 [-0.0002, +0.0004] | 0.0724, 0.0722 | 11/24 |
| S_grid_camera_only_clean_clean | secondary | -0.0218 [-0.0371, -0.0111] | 0.0147, 0.0366 | 24/24 |
| S_grid_sonar_only_clean_clean | secondary | -0.0697 [-0.0800, -0.0603] | 0.0147, 0.0845 | 24/24 |
| S_grid_camera_only_clean_standard | secondary | -0.0214 [-0.0365, -0.0108] | 0.0152, 0.0366 | 24/24 |
| S_grid_sonar_only_clean_standard | secondary | -0.0706 [-0.0805, -0.0611] | 0.0152, 0.0858 | 24/24 |
| S_grid_camera_only_clean_degraded | secondary | -0.0206 [-0.0354, -0.0105] | 0.0159, 0.0366 | 24/24 |
| S_grid_sonar_only_clean_degraded | secondary | -0.0705 [-0.0809, -0.0606] | 0.0159, 0.0864 | 24/24 |
| S_grid_camera_only_low_clean | secondary | -0.0219 [-0.0374, -0.0110] | 0.0145, 0.0364 | 24/24 |
| S_grid_sonar_only_low_clean | secondary | -0.0700 [-0.0803, -0.0607] | 0.0145, 0.0845 | 24/24 |
| S_grid_camera_only_low_degraded | secondary | -0.0209 [-0.0361, -0.0105] | 0.0155, 0.0364 | 24/24 |
| S_grid_sonar_only_low_degraded | secondary | -0.0709 [-0.0812, -0.0612] | 0.0155, 0.0864 | 24/24 |
| S_grid_camera_only_high_clean | secondary | -0.0276 [-0.0431, -0.0169] | 0.0225, 0.0501 | 24/24 |
| S_grid_sonar_only_high_clean | secondary | -0.0620 [-0.0717, -0.0532] | 0.0225, 0.0845 | 24/24 |
| S_grid_camera_only_high_standard | secondary | -0.0270 [-0.0424, -0.0163] | 0.0232, 0.0501 | 24/24 |
| S_grid_sonar_only_high_standard | secondary | -0.0626 [-0.0720, -0.0540] | 0.0232, 0.0858 | 24/24 |
| S_grid_camera_only_high_degraded | secondary | -0.0267 [-0.0419, -0.0163] | 0.0234, 0.0501 | 24/24 |
| S_grid_sonar_only_high_degraded | secondary | -0.0630 [-0.0727, -0.0541] | 0.0234, 0.0864 | 24/24 |
| R_sonar_last1_vs_camera_only | secondary | -0.1061 [-0.1459, -0.0599] | 0.0721, 0.1782 | 6/24 |
| R_camera_last1_vs_sonar_only | secondary | -0.1429 [-0.1597, -0.1270] | 0.0002, 0.1431 | 24/24 |
| R_sonar_last3_vs_camera_only | secondary | -0.1130 [-0.1592, -0.0590] | 0.0652, 0.1782 | 6/24 |
| R_camera_last3_vs_sonar_only | secondary | -0.1429 [-0.1597, -0.1270] | 0.0002, 0.1431 | 24/24 |
| R_sonar_last6_vs_camera_only | secondary | -0.1139 [-0.1601, -0.0609] | 0.0643, 0.1782 | 6/24 |
| R_camera_last6_vs_sonar_only | secondary | -0.1429 [-0.1597, -0.1270] | 0.0002, 0.1431 | 24/24 |
| R_sonar_last12_vs_camera_only | secondary | -0.1149 [-0.1601, -0.0636] | 0.0633, 0.1782 | 6/24 |
| R_camera_last12_vs_sonar_only | secondary | -0.1429 [-0.1597, -0.1270] | 0.0002, 0.1431 | 24/24 |

## Brier by region and cell (ratio of sums)

### box

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0147 |
| pooled|clean|clean | 0.0087 |
| fusion|clean|standard | 0.0152 |
| pooled|clean|standard | 0.0093 |
| fusion|clean|degraded | 0.0159 |
| pooled|clean|degraded | 0.0109 |
| fusion|low|clean | 0.0145 |
| pooled|low|clean | 0.0088 |
| fusion|low|standard | 0.0150 |
| pooled|low|standard | 0.0094 |
| fusion|low|degraded | 0.0155 |
| pooled|low|degraded | 0.0110 |
| fusion|high|clean | 0.0225 |
| pooled|high|clean | 0.0269 |
| fusion|high|standard | 0.0232 |
| pooled|high|standard | 0.0280 |
| fusion|high|degraded | 0.0234 |
| pooled|high|degraded | 0.0300 |
| fusion_camera_only|clean|- | 0.0366 |
| optical_arbiter|clean|- | 0.0172 |
| optical_broad|clean|- | 0.0349 |
| fusion_camera_only|low|- | 0.0364 |
| optical_arbiter|low|- | 0.0175 |
| optical_broad|low|- | 0.0347 |
| fusion_camera_only|high|- | 0.0501 |
| optical_arbiter|high|- | 0.0425 |
| optical_broad|high|- | 0.0484 |
| fusion_sonar_only|-|clean | 0.0845 |
| acoustic_arbiter|-|clean | 0.0628 |
| acoustic_broad|-|clean | 0.0860 |
| fusion_sonar_only|-|standard | 0.0858 |
| acoustic_arbiter|-|standard | 0.0658 |
| acoustic_broad|-|standard | 0.0882 |
| fusion_sonar_only|-|degraded | 0.0864 |
| acoustic_arbiter|-|degraded | 0.0736 |
| acoustic_broad|-|degraded | 0.0881 |
| fusion_partner_sonar|low|standard | 0.0324 |
| fusion_partner_camera|low|standard | 0.1466 |
| fusion_cross_sonar|low|standard | 0.0728 |
| fusion_cross_camera|low|standard | 0.2856 |
| product|low|standard | 0.0094 |
| prior_corrected_product|low|standard | 0.0090 |
| gated_public|low|standard | 0.0091 |
| gated_cells|low|standard | 0.0093 |
| oracle_select|low|standard | 0.0035 |
| fusion_sonar_last1|low|standard | 0.0343 |
| fusion_sonar_last3|low|standard | 0.0302 |
| fusion_sonar_last6|low|standard | 0.0244 |
| fusion_camera_last1|low|standard | 0.0805 |
| fusion_camera_last3|low|standard | 0.0701 |
| fusion_camera_last6|low|standard | 0.0546 |

### camera_not_yet

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0671 |
| pooled|clean|clean | 0.0677 |
| fusion|clean|standard | 0.0689 |
| pooled|clean|standard | 0.0727 |
| fusion|clean|degraded | 0.0747 |
| pooled|clean|degraded | 0.0885 |
| fusion|low|clean | 0.0654 |
| pooled|low|clean | 0.0685 |
| fusion|low|standard | 0.0672 |
| pooled|low|standard | 0.0735 |
| fusion|low|degraded | 0.0718 |
| pooled|low|degraded | 0.0894 |
| fusion|high|clean | 0.0669 |
| pooled|high|clean | 0.0810 |
| fusion|high|standard | 0.0681 |
| pooled|high|standard | 0.0862 |
| fusion|high|degraded | 0.0715 |
| pooled|high|degraded | 0.1020 |
| fusion_camera_only|clean|- | 0.1915 |
| optical_arbiter|clean|- | 0.1461 |
| optical_broad|clean|- | 0.1903 |
| fusion_camera_only|low|- | 0.1916 |
| optical_arbiter|low|- | 0.1480 |
| optical_broad|low|- | 0.1906 |
| fusion_camera_only|high|- | 0.1982 |
| optical_arbiter|high|- | 0.1674 |
| optical_broad|high|- | 0.2035 |
| fusion_sonar_only|-|clean | 0.0805 |
| acoustic_arbiter|-|clean | 0.0598 |
| acoustic_broad|-|clean | 0.0794 |
| fusion_sonar_only|-|standard | 0.0833 |
| acoustic_arbiter|-|standard | 0.0648 |
| acoustic_broad|-|standard | 0.0818 |
| fusion_sonar_only|-|degraded | 0.0829 |
| acoustic_arbiter|-|degraded | 0.0817 |
| acoustic_broad|-|degraded | 0.0823 |
| fusion_partner_sonar|low|standard | 0.1231 |
| fusion_partner_camera|low|standard | 0.0808 |
| fusion_cross_sonar|low|standard | 0.2812 |
| fusion_cross_camera|low|standard | 0.2638 |
| product|low|standard | 0.0735 |
| prior_corrected_product|low|standard | 0.0710 |
| gated_public|low|standard | 0.0722 |
| gated_cells|low|standard | 0.0724 |
| oracle_select|low|standard | 0.0325 |
| fusion_sonar_last1|low|standard | 0.1857 |
| fusion_sonar_last3|low|standard | 0.1714 |
| fusion_sonar_last6|low|standard | 0.1461 |
| fusion_camera_last1|low|standard | 0.0827 |
| fusion_camera_last3|low|standard | 0.0824 |
| fusion_camera_last6|low|standard | 0.0803 |

### new_information

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0009 |
| pooled|clean|clean | 0.0051 |
| fusion|clean|standard | 0.0021 |
| pooled|clean|standard | 0.0083 |
| fusion|clean|degraded | 0.0035 |
| pooled|clean|degraded | 0.0108 |
| fusion|low|clean | 0.0006 |
| pooled|low|clean | 0.0051 |
| fusion|low|standard | 0.0016 |
| pooled|low|standard | 0.0083 |
| fusion|low|degraded | 0.0028 |
| pooled|low|degraded | 0.0108 |
| fusion|high|clean | 0.0004 |
| pooled|high|clean | 0.0076 |
| fusion|high|standard | 0.0013 |
| pooled|high|standard | 0.0110 |
| fusion|high|degraded | 0.0021 |
| pooled|high|degraded | 0.0133 |
| fusion_camera_only|clean|- | 0.0924 |
| optical_arbiter|clean|- | 0.0789 |
| optical_broad|clean|- | 0.0895 |
| fusion_camera_only|low|- | 0.0923 |
| optical_arbiter|low|- | 0.0794 |
| optical_broad|low|- | 0.0907 |
| fusion_camera_only|high|- | 0.0939 |
| optical_arbiter|high|- | 0.0884 |
| optical_broad|high|- | 0.0930 |
| fusion_sonar_only|-|clean | 0.0003 |
| acoustic_arbiter|-|clean | 0.0029 |
| acoustic_broad|-|clean | 0.0004 |
| fusion_sonar_only|-|standard | 0.0011 |
| acoustic_arbiter|-|standard | 0.0055 |
| acoustic_broad|-|standard | 0.0013 |
| fusion_sonar_only|-|degraded | 0.0014 |
| acoustic_arbiter|-|degraded | 0.0069 |
| acoustic_broad|-|degraded | 0.0014 |
| fusion_partner_sonar|low|standard | 0.0541 |
| fusion_partner_camera|low|standard | 0.0038 |
| fusion_cross_sonar|low|standard | 0.1236 |
| fusion_cross_camera|low|standard | 0.0828 |
| product|low|standard | 0.0083 |
| prior_corrected_product|low|standard | 0.0078 |
| gated_public|low|standard | 0.0051 |
| gated_cells|low|standard | 0.0055 |
| oracle_select|low|standard | 0.0027 |
| fusion_sonar_last1|low|standard | 0.0879 |
| fusion_sonar_last3|low|standard | 0.0775 |
| fusion_sonar_last6|low|standard | 0.0585 |
| fusion_camera_last1|low|standard | 0.0011 |
| fusion_camera_last3|low|standard | 0.0011 |
| fusion_camera_last6|low|standard | 0.0012 |

### sensing_vs_camera_memory

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0015 |
| pooled|clean|clean | 0.0025 |
| fusion|clean|standard | 0.0023 |
| pooled|clean|standard | 0.0028 |
| fusion|clean|degraded | 0.0029 |
| pooled|clean|degraded | 0.0024 |
| fusion|low|clean | 0.0010 |
| pooled|low|clean | 0.0023 |
| fusion|low|standard | 0.0017 |
| pooled|low|standard | 0.0026 |
| fusion|low|degraded | 0.0023 |
| pooled|low|degraded | 0.0022 |
| fusion|high|clean | 0.0008 |
| pooled|high|clean | 0.0088 |
| fusion|high|standard | 0.0014 |
| pooled|high|standard | 0.0112 |
| fusion|high|degraded | 0.0018 |
| pooled|high|degraded | 0.0103 |
| fusion_camera_only|clean|- | 0.0883 |
| optical_arbiter|clean|- | 0.0120 |
| optical_broad|clean|- | 0.0833 |
| fusion_camera_only|low|- | 0.0878 |
| optical_arbiter|low|- | 0.0120 |
| optical_broad|low|- | 0.0838 |
| fusion_camera_only|high|- | 0.0956 |
| optical_arbiter|high|- | 0.0784 |
| optical_broad|high|- | 0.0897 |
| fusion_sonar_only|-|clean | 0.0004 |
| acoustic_arbiter|-|clean | 0.0037 |
| acoustic_broad|-|clean | 0.0006 |
| fusion_sonar_only|-|standard | 0.0011 |
| acoustic_arbiter|-|standard | 0.0051 |
| acoustic_broad|-|standard | 0.0013 |
| fusion_sonar_only|-|degraded | 0.0015 |
| acoustic_arbiter|-|degraded | 0.0055 |
| acoustic_broad|-|degraded | 0.0012 |
| fusion_partner_sonar|low|standard | 0.0858 |
| fusion_partner_camera|low|standard | 0.0085 |
| fusion_cross_sonar|low|standard | 0.1452 |
| fusion_cross_camera|low|standard | 0.0693 |
| product|low|standard | 0.0026 |
| prior_corrected_product|low|standard | 0.0018 |
| gated_public|low|standard | 0.0015 |
| gated_cells|low|standard | 0.0051 |
| oracle_select|low|standard | 0.0001 |
| fusion_sonar_last1|low|standard | 0.0737 |
| fusion_sonar_last3|low|standard | 0.0483 |
| fusion_sonar_last6|low|standard | 0.0178 |
| fusion_camera_last1|low|standard | 0.0012 |
| fusion_camera_last3|low|standard | 0.0013 |
| fusion_camera_last6|low|standard | 0.0015 |

### camera_advantage

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0001 |
| pooled|clean|clean | 0.0003 |
| fusion|clean|standard | 0.0001 |
| pooled|clean|standard | 0.0003 |
| fusion|clean|degraded | 0.0000 |
| pooled|clean|degraded | 0.0003 |
| fusion|low|clean | 0.0002 |
| pooled|low|clean | 0.0004 |
| fusion|low|standard | 0.0002 |
| pooled|low|standard | 0.0004 |
| fusion|low|degraded | 0.0002 |
| pooled|low|degraded | 0.0004 |
| fusion|high|clean | 0.0167 |
| pooled|high|clean | 0.0191 |
| fusion|high|standard | 0.0168 |
| pooled|high|standard | 0.0192 |
| fusion|high|degraded | 0.0165 |
| pooled|high|degraded | 0.0202 |
| fusion_camera_only|clean|- | 0.0000 |
| optical_arbiter|clean|- | 0.0001 |
| optical_broad|clean|- | 0.0000 |
| fusion_camera_only|low|- | 0.0001 |
| optical_arbiter|low|- | 0.0002 |
| optical_broad|low|- | 0.0001 |
| fusion_camera_only|high|- | 0.0179 |
| optical_arbiter|high|- | 0.0154 |
| optical_broad|high|- | 0.0170 |
| fusion_sonar_only|-|clean | 0.1435 |
| acoustic_arbiter|-|clean | 0.1023 |
| acoustic_broad|-|clean | 0.1459 |
| fusion_sonar_only|-|standard | 0.1444 |
| acoustic_arbiter|-|standard | 0.1056 |
| acoustic_broad|-|standard | 0.1490 |
| fusion_sonar_only|-|degraded | 0.1459 |
| acoustic_arbiter|-|degraded | 0.1174 |
| acoustic_broad|-|degraded | 0.1492 |
| fusion_partner_sonar|low|standard | 0.0018 |
| fusion_partner_camera|low|standard | 0.2291 |
| fusion_cross_sonar|low|standard | 0.0007 |
| fusion_cross_camera|low|standard | 0.4352 |
| product|low|standard | 0.0004 |
| prior_corrected_product|low|standard | 0.0006 |
| gated_public|low|standard | 0.0002 |
| gated_cells|low|standard | 0.0002 |
| oracle_select|low|standard | 0.0001 |
| fusion_sonar_last1|low|standard | 0.0001 |
| fusion_sonar_last3|low|standard | 0.0001 |
| fusion_sonar_last6|low|standard | 0.0002 |
| fusion_camera_last1|low|standard | 0.1334 |
| fusion_camera_last3|low|standard | 0.1119 |
| fusion_camera_last6|low|standard | 0.0808 |

### prior_only

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.1151 |
| pooled|clean|clean | 0.1129 |
| fusion|clean|standard | 0.1175 |
| pooled|clean|standard | 0.1191 |
| fusion|clean|degraded | 0.1264 |
| pooled|clean|degraded | 0.1447 |
| fusion|low|clean | 0.1125 |
| pooled|low|clean | 0.1143 |
| fusion|low|standard | 0.1148 |
| pooled|low|standard | 0.1205 |
| fusion|low|degraded | 0.1220 |
| pooled|low|degraded | 0.1462 |
| fusion|high|clean | 0.1152 |
| pooled|high|clean | 0.1338 |
| fusion|high|standard | 0.1167 |
| pooled|high|standard | 0.1403 |
| fusion|high|degraded | 0.1219 |
| pooled|high|degraded | 0.1661 |
| fusion_camera_only|clean|- | 0.2641 |
| optical_arbiter|clean|- | 0.1947 |
| optical_broad|clean|- | 0.2641 |
| fusion_camera_only|low|- | 0.2643 |
| optical_arbiter|low|- | 0.1976 |
| optical_broad|low|- | 0.2637 |
| fusion_camera_only|high|- | 0.2748 |
| optical_arbiter|high|- | 0.2249 |
| optical_broad|high|- | 0.2846 |
| fusion_sonar_only|-|clean | 0.1389 |
| acoustic_arbiter|-|clean | 0.1008 |
| acoustic_broad|-|clean | 0.1370 |
| fusion_sonar_only|-|standard | 0.1431 |
| acoustic_arbiter|-|standard | 0.1077 |
| acoustic_broad|-|standard | 0.1404 |
| fusion_sonar_only|-|degraded | 0.1422 |
| acoustic_arbiter|-|degraded | 0.1360 |
| acoustic_broad|-|degraded | 0.1413 |
| fusion_partner_sonar|low|standard | 0.1727 |
| fusion_partner_camera|low|standard | 0.1369 |
| fusion_cross_sonar|low|standard | 0.3977 |
| fusion_cross_camera|low|standard | 0.3968 |
| product|low|standard | 0.1205 |
| prior_corrected_product|low|standard | 0.1163 |
| gated_public|low|standard | 0.1204 |
| gated_cells|low|standard | 0.1205 |
| oracle_select|low|standard | 0.0542 |
| fusion_sonar_last1|low|standard | 0.2575 |
| fusion_sonar_last3|low|standard | 0.2403 |
| fusion_sonar_last6|low|standard | 0.2103 |
| fusion_camera_last1|low|standard | 0.1421 |
| fusion_camera_last3|low|standard | 0.1416 |
| fusion_camera_last6|low|standard | 0.1379 |

### both_now

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0000 |
| pooled|clean|clean | 0.0000 |
| fusion|clean|standard | 0.0000 |
| pooled|clean|standard | 0.0000 |
| fusion|clean|degraded | 0.0000 |
| pooled|clean|degraded | 0.0000 |
| fusion|low|clean | 0.0000 |
| pooled|low|clean | 0.0000 |
| fusion|low|standard | 0.0000 |
| pooled|low|standard | 0.0000 |
| fusion|low|degraded | 0.0000 |
| pooled|low|degraded | 0.0000 |
| fusion|high|clean | 0.0003 |
| pooled|high|clean | 0.0009 |
| fusion|high|standard | 0.0008 |
| pooled|high|standard | 0.0016 |
| fusion|high|degraded | 0.0010 |
| pooled|high|degraded | 0.0020 |
| fusion_camera_only|clean|- | 0.0000 |
| optical_arbiter|clean|- | 0.0001 |
| optical_broad|clean|- | 0.0000 |
| fusion_camera_only|low|- | 0.0001 |
| optical_arbiter|low|- | 0.0002 |
| optical_broad|low|- | 0.0000 |
| fusion_camera_only|high|- | 0.0124 |
| optical_arbiter|high|- | 0.0114 |
| optical_broad|high|- | 0.0115 |
| fusion_sonar_only|-|clean | 0.0004 |
| acoustic_arbiter|-|clean | 0.0038 |
| acoustic_broad|-|clean | 0.0004 |
| fusion_sonar_only|-|standard | 0.0013 |
| acoustic_arbiter|-|standard | 0.0058 |
| acoustic_broad|-|standard | 0.0014 |
| fusion_sonar_only|-|degraded | 0.0017 |
| acoustic_arbiter|-|degraded | 0.0064 |
| acoustic_broad|-|degraded | 0.0015 |
| fusion_partner_sonar|low|standard | 0.0083 |
| fusion_partner_camera|low|standard | 0.0694 |
| fusion_cross_sonar|low|standard | 0.0031 |
| fusion_cross_camera|low|standard | 0.0623 |
| product|low|standard | 0.0000 |
| prior_corrected_product|low|standard | 0.0000 |
| gated_public|low|standard | 0.0002 |
| gated_cells|low|standard | 0.0002 |
| oracle_select|low|standard | 0.0000 |
| fusion_sonar_last1|low|standard | 0.0001 |
| fusion_sonar_last3|low|standard | 0.0001 |
| fusion_sonar_last6|low|standard | 0.0001 |
| fusion_camera_last1|low|standard | 0.0012 |
| fusion_camera_last3|low|standard | 0.0010 |
| fusion_camera_last6|low|standard | 0.0007 |

### camera_memory

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0857 |
| pooled|clean|clean | 0.0175 |
| fusion|clean|standard | 0.0881 |
| pooled|clean|standard | 0.0176 |
| fusion|clean|degraded | 0.0894 |
| pooled|clean|degraded | 0.0178 |
| fusion|low|clean | 0.0840 |
| pooled|low|clean | 0.0173 |
| fusion|low|standard | 0.0868 |
| pooled|low|standard | 0.0174 |
| fusion|low|degraded | 0.0873 |
| pooled|low|degraded | 0.0176 |
| fusion|high|clean | 0.0882 |
| pooled|high|clean | 0.1026 |
| fusion|high|standard | 0.0914 |
| pooled|high|standard | 0.1047 |
| fusion|high|degraded | 0.0908 |
| pooled|high|degraded | 0.1038 |
| fusion_camera_only|clean|- | 0.1418 |
| optical_arbiter|clean|- | 0.0188 |
| optical_broad|clean|- | 0.1278 |
| fusion_camera_only|low|- | 0.1392 |
| optical_arbiter|low|- | 0.0188 |
| optical_broad|low|- | 0.1250 |
| fusion_camera_only|high|- | 0.1486 |
| optical_arbiter|high|- | 0.1243 |
| optical_broad|high|- | 0.1345 |
| fusion_sonar_only|-|clean | 0.1271 |
| acoustic_arbiter|-|clean | 0.1028 |
| acoustic_broad|-|clean | 0.1328 |
| fusion_sonar_only|-|standard | 0.1307 |
| acoustic_arbiter|-|standard | 0.1066 |
| acoustic_broad|-|standard | 0.1361 |
| fusion_sonar_only|-|degraded | 0.1290 |
| acoustic_arbiter|-|degraded | 0.1124 |
| acoustic_broad|-|degraded | 0.1323 |
| fusion_partner_sonar|low|standard | 0.1367 |
| fusion_partner_camera|low|standard | 0.1468 |
| fusion_cross_sonar|low|standard | 0.3954 |
| fusion_cross_camera|low|standard | 0.4440 |
| product|low|standard | 0.0174 |
| prior_corrected_product|low|standard | 0.0157 |
| gated_public|low|standard | 0.0174 |
| gated_cells|low|standard | 0.0174 |
| oracle_select|low|standard | 0.0018 |
| fusion_sonar_last1|low|standard | 0.1308 |
| fusion_sonar_last3|low|standard | 0.1147 |
| fusion_sonar_last6|low|standard | 0.0944 |
| fusion_camera_last1|low|standard | 0.1281 |
| fusion_camera_last3|low|standard | 0.1205 |
| fusion_camera_last6|low|standard | 0.1081 |

## Calibration (ECE, nominal pair)

| system | box | camera_not_yet | prior_only |
|---|---|---|---|
| fusion | 0.0044 [0.0026, 0.0068] | 0.0244 [0.0158, 0.0362] | 0.0435 [0.0302, 0.0683] |
| fusion_camera_only | 0.0198 [0.0083, 0.0376] | 0.1292 [0.0720, 0.1843] | 0.2201 [0.1193, 0.3149] |
| fusion_sonar_only | 0.0490 [0.0364, 0.0636] | 0.0459 [0.0192, 0.0827] | 0.0793 [0.0336, 0.1528] |
| optical_arbiter | 0.0101 [0.0021, 0.0241] | 0.0840 [0.0257, 0.1406] | 0.1327 [0.0327, 0.2364] |
| acoustic_arbiter | 0.0116 [0.0067, 0.0193] | 0.0109 [0.0100, 0.0330] | 0.0195 [0.0175, 0.0639] |
| product | 0.0062 [0.0025, 0.0126] | 0.0477 [0.0297, 0.0668] | 0.0784 [0.0553, 0.1108] |
| prior_corrected_product | 0.0051 [0.0022, 0.0088] | 0.0407 [0.0247, 0.0685] | 0.0685 [0.0417, 0.1116] |
| pooled | 0.0062 [0.0025, 0.0126] | 0.0477 [0.0297, 0.0668] | 0.0784 [0.0553, 0.1108] |
| gated_public | 0.0057 [0.0022, 0.0119] | 0.0456 [0.0289, 0.0637] | 0.0777 [0.0548, 0.1099] |

## Metamers (pair level, difference pixels, nominal pair)

```
{
 "acceptance": {
  "camera": {
   "accepted": 8,
   "tried": 33,
   "rejections": {
    "edit too small": 23,
    "edited shape too small": 2
   },
   "K1_all_identical": true,
   "K1_identical_share": 1.0,
   "K2_other_sensor_differs_share": 1.0,
   "K3_blind_outputs_identical": true,
   "edit_pixels_mean": 61.125
  },
  "sonar": {
   "accepted": 8,
   "tried": 8,
   "rejections": {},
   "K1_all_identical": true,
   "K1_identical_share": 1.0,
   "K2_other_sensor_differs_share": 1.0,
   "K3_blind_outputs_identical": true,
   "edit_pixels_mean": 48.375
  },
  "double": {
   "accepted": 8,
   "tried": 29,
   "rejections": {
    "edit too small": 21
   },
   "K1_all_identical": true,
   "K1_identical_share": 1.0,
   "K2_other_sensor_differs_share": null,
   "K3_blind_outputs_identical": true,
   "edit_pixels_mean": 28.875
  },
  "accepted": true
 },
 "camera": {
  "pairs": 8,
  "difference_pixels_mean": 733.5,
  "fusion_pair": 0.059990346331059284,
  "fusion_camera_only_pair": 0.3398985594717319,
  "fusion_sonar_only_pair": 0.08110816465532107,
  "fusion_minus_blind_pair": {
   "estimate": -0.27990821314067266,
   "low": -0.31348148081920263,
   "high": -0.2153550669283213
  },
  "fusion_original": 0.09256798721095558,
  "fusion_camera_only_original": 0.2829371330002973,
  "fusion_sonar_only_original": 0.1602399728215231,
  "fusion_minus_blind_original": {
   "estimate": -0.19036914578934175,
   "low": -0.2997330598876658,
   "high": -0.07813491958027936
  },
  "fusion_edited": 0.027412705451163016,
  "fusion_camera_only_edited": 0.39685998594316657,
  "fusion_sonar_only_edited": 0.0019763564891190208,
  "fusion_minus_blind_edited": {
   "estimate": -0.36944728049200354,
   "low": -0.4744416365846872,
   "high": -0.2427598012913727
  }
 },
 "sonar": {
  "pairs": 8,
  "difference_pixels_mean": 580.5,
  "fusion_pair": 0.021051572050148678,
  "fusion_camera_only_pair": 0.022044369844911375,
  "fusion_sonar_only_pair": 0.3940039119857806,
  "fusion_minus_blind_pair": {
   "estimate": -0.3729523399356319,
   "low": -0.4245413692085899,
   "high": -0.3194543057109333
  },
  "fusion_original": 0.0108503619871682,
  "fusion_camera_only_original": 0.009869013281558507,
  "fusion_sonar_only_original": 0.1123952426702404,
  "fusion_minus_blind_original": {
   "estimate": -0.10154488068307219,
   "low": -0.22253906794206946,
   "high": -0.019623588829471607
  },
  "fusion_edited": 0.03125278211312916,
  "fusion_camera_only_edited": 0.03421972640826424,
  "fusion_sonar_only_edited": 0.675612581301321,
  "fusion_minus_blind_edited": {
   "estimate": -0.6443597991881918,
   "low": -0.8088298219309392,
   "high": -0.44355612483445184
  }
 },
 "double": {
  "pairs": 8,
  "difference_pixels_mean": 346.5,
  "fusion_pair": 0.39875518453058284,
  "fusion_camera_only_pair": 0.3694635729865412,
  "fusion_sonar_only_pair": 0.413313728671665,
  "fusion_original": 0.08364633783915972,
  "fusion_camera_only_original": 0.08632854790272804,
  "fusion_sonar_only_original": 0.04736871615247577,
  "fusion_edited": 0.7138640312220058,
  "fusion_camera_only_edited": 0.6525985980703545,
  "fusion_sonar_only_edited": 0.7792587411908543
 }
}
```

## Region shares (of all pixels inside the dilated box)

| region | share | scenes with pixels | empty-scene share |
|---|---|---|---|
| new_information | 0.0419 | 11 | 0.542 |
| new_information_object | 0.0042 | 10 | 0.583 |
| new_information_free | 0.0378 | 11 | 0.542 |
| sensing_vs_camera_memory | 0.0465 | 19 | 0.208 |
| sensing_vs_camera_memory_object | 0.0063 | 17 | 0.292 |
| sensing_vs_camera_memory_free | 0.0402 | 19 | 0.208 |
| camera_advantage | 0.4496 | 24 | 0.000 |
| camera_advantage_object | 0.2450 | 24 | 0.000 |
| camera_advantage_free | 0.2045 | 24 | 0.000 |
| prior_only | 0.0586 | 10 | 0.583 |
| prior_only_object | 0.0288 | 10 | 0.583 |
| prior_only_free | 0.0299 | 10 | 0.583 |
| both_now | 0.3109 | 24 | 0.000 |
| both_now_object | 0.0331 | 24 | 0.000 |
| both_now_free | 0.2777 | 24 | 0.000 |
| camera_memory | 0.0914 | 18 | 0.250 |
| camera_memory_object | 0.0516 | 17 | 0.292 |
| camera_memory_free | 0.0398 | 18 | 0.250 |
| box | 1.0000 | 24 | 0.000 |
| box_object | 0.3691 | 24 | 0.000 |
| box_free | 0.6309 | 24 | 0.000 |
| camera_not_yet | 0.1017 | 11 | 0.542 |
| camera_not_yet_object | 0.0330 | 10 | 0.583 |
| camera_not_yet_free | 0.0686 | 11 | 0.542 |

Figures: examples.png, metamers.png, ladder.png, reveal.png.
