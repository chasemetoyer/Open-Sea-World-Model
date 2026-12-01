# Stage 9.1 report (smoke)

Scenes: 2; device mps; protected files verified: 2448; kit accepted: True.

## Primary contrasts (FusionNet, nominal pair optical low, acoustic standard; ratio-of-sums Brier, scene bootstrap 95% intervals)

- **U1_fusion_vs_camera_only**: **undefined**, -0.0268 [-0.0537, +0.0000] (terms 0.0137 and 0.0404; scenes with pixels 2/2)
- **U2_fusion_vs_sonar_only**: **undefined**, -0.0606 [-0.0678, -0.0533] (terms 0.0137 and 0.0742; scenes with pixels 2/2)
- **U3_sonar_shape_evidence**: **undefined**, -0.0901 [-0.0901, -0.0901] (terms 0.0581 and 0.1482; scenes with pixels 1/2)
- **U4_camera_evidence**: **undefined**, -0.2135 [-0.2280, -0.1877] (terms 0.0003 and 0.2137; scenes with pixels 2/2)

Wording rule (frozen): Every claim names its contrast, region, condition pair and system. U1 and U2 compare FusionNet with itself with one sensor removed (like for like); they show what each sensor adds inside one model, not that fusion beats the best single-sensor system, which the secondary V contrasts address. U3 and U4 isolate scene-specific shape evidence: the partner sequence has the same trajectory and draws. A gain that survives mismatch is pooled prior, not evidence.

No correction for multiplicity is applied. PRIVILEGED systems: gated_cells, oracle_select.

## All contrasts

| id | role | estimate [95%] | terms | scenes with pixels |
|---|---|---|---|---|
| U1_fusion_vs_camera_only | primary | -0.0268 [-0.0537, +0.0000] | 0.0137, 0.0404 | 2/2 |
| U2_fusion_vs_sonar_only | primary | -0.0606 [-0.0678, -0.0533] | 0.0137, 0.0742 | 2/2 |
| U3_sonar_shape_evidence | primary | -0.0901 [-0.0901, -0.0901] | 0.0581, 0.1482 | 1/2 |
| U4_camera_evidence | primary | -0.2135 [-0.2280, -0.1877] | 0.0003, 0.2137 | 2/2 |
| S_ladder_sonar_fusion_cross_sonar_minus_fusion_camera_only | secondary | +0.1612 [+0.1612, +0.1612] | 0.3273, 0.1661 | 1/2 |
| S_ladder_sonar_fusion_partner_sonar_minus_fusion_cross_sonar | secondary | -0.1791 [-0.1791, -0.1791] | 0.1482, 0.3273 | 1/2 |
| S_ladder_sonar_fusion_minus_fusion_partner_sonar | secondary | -0.0901 [-0.0901, -0.0901] | 0.0581, 0.1482 | 1/2 |
| S_ladder_sonar_fusion_minus_fusion_camera_only | secondary | -0.1080 [-0.1080, -0.1080] | 0.0581, 0.1661 | 1/2 |
| S_ladder_camera_fusion_cross_camera_minus_fusion_sonar_only | secondary | +0.3062 [+0.2768, +0.3228] | 0.4299, 0.1237 | 2/2 |
| S_ladder_camera_fusion_partner_camera_minus_fusion_cross_camera | secondary | -0.2162 [-0.2184, -0.2149] | 0.2137, 0.4299 | 2/2 |
| S_ladder_camera_fusion_minus_fusion_partner_camera | secondary | -0.2135 [-0.2280, -0.1877] | 0.0003, 0.2137 | 2/2 |
| S_ladder_camera_fusion_minus_fusion_sonar_only | secondary | -0.1234 [-0.1293, -0.1202] | 0.0003, 0.1237 | 2/2 |
| S_U1_fusion_vs_camera_only_object | secondary | -0.0659 [-0.1290, +0.0001] | 0.0208, 0.0867 | 2/2 |
| S_U1_fusion_vs_camera_only_free | secondary | -0.0060 [-0.0121, -0.0000] | 0.0099, 0.0158 | 2/2 |
| S_U1_fusion_vs_camera_only_familiar | secondary | -0.0381 [-0.0762, -0.0000] | 0.0126, 0.0507 | 2/2 |
| S_U1_fusion_vs_camera_only_polygons | secondary | -0.0191 [-0.0381, +0.0000] | 0.0070, 0.0260 | 2/2 |
| S_U1_fusion_vs_camera_only_scale_10 | secondary | -0.0402 [-0.0804, -0.0000] | 0.0114, 0.0516 | 2/2 |
| S_U1_fusion_vs_camera_only_scale_20 | secondary | -0.0331 [-0.0664, -0.0000] | 0.0140, 0.0471 | 2/2 |
| S_U1_fusion_vs_camera_only_geometry | secondary | -0.0170 [-0.0341, +0.0000] | 0.0194, 0.0365 | 2/2 |
| S_U1_fusion_vs_camera_only_motion | secondary | -0.0344 [-0.0689, -0.0000] | 0.0174, 0.0517 | 2/2 |
| S_U1_fusion_vs_camera_only_combined | secondary | -0.0234 [-0.0469, +0.0001] | 0.0220, 0.0454 | 2/2 |
| S_U1_fusion_vs_camera_only_compositions | secondary | -0.0171 [-0.0343, +0.0000] | 0.0078, 0.0249 | 2/2 |
| S_U2_fusion_vs_sonar_only_object | secondary | -0.1132 [-0.1158, -0.1106] | 0.0208, 0.1340 | 2/2 |
| S_U2_fusion_vs_sonar_only_free | secondary | -0.0326 [-0.0432, -0.0217] | 0.0099, 0.0424 | 2/2 |
| S_U2_fusion_vs_sonar_only_familiar | secondary | -0.0514 [-0.0526, -0.0502] | 0.0126, 0.0640 | 2/2 |
| S_U2_fusion_vs_sonar_only_polygons | secondary | -0.0237 [-0.0307, -0.0167] | 0.0070, 0.0307 | 2/2 |
| S_U2_fusion_vs_sonar_only_scale_10 | secondary | -0.0426 [-0.0481, -0.0372] | 0.0114, 0.0540 | 2/2 |
| S_U2_fusion_vs_sonar_only_scale_20 | secondary | -0.1297 [-0.1341, -0.1252] | 0.0140, 0.1437 | 2/2 |
| S_U2_fusion_vs_sonar_only_geometry | secondary | -0.0651 [-0.0794, -0.0507] | 0.0194, 0.0845 | 2/2 |
| S_U2_fusion_vs_sonar_only_motion | secondary | -0.0595 [-0.0641, -0.0548] | 0.0174, 0.0768 | 2/2 |
| S_U2_fusion_vs_sonar_only_combined | secondary | -0.0586 [-0.0809, -0.0362] | 0.0220, 0.0806 | 2/2 |
| S_U2_fusion_vs_sonar_only_compositions | secondary | -0.0255 [-0.0293, -0.0218] | 0.0078, 0.0333 | 2/2 |
| S_U3_sonar_shape_evidence_object | secondary | -0.1151 [-0.1151, -0.1151] | 0.0820, 0.1971 | 1/2 |
| S_U3_sonar_shape_evidence_free | secondary | -0.0749 [-0.0749, -0.0749] | 0.0436, 0.1184 | 1/2 |
| S_U3_sonar_shape_evidence_familiar | secondary | -0.0235 [-0.0235, -0.0235] | 0.0545, 0.0780 | 1/2 |
| S_U3_sonar_shape_evidence_polygons | secondary | -0.0452 [-0.0452, -0.0452] | 0.0257, 0.0709 | 1/2 |
| S_U3_sonar_shape_evidence_scale_10 | secondary | -0.0217 [-0.0217, -0.0217] | 0.0600, 0.0817 | 1/2 |
| S_U3_sonar_shape_evidence_scale_20 | secondary | -0.0351 [-0.0351, -0.0351] | 0.0670, 0.1021 | 1/2 |
| S_U3_sonar_shape_evidence_geometry | secondary | -0.1566 [-0.1566, -0.1566] | 0.0672, 0.2238 | 1/2 |
| S_U3_sonar_shape_evidence_motion | secondary | -0.0247 [-0.0247, -0.0247] | 0.0627, 0.0874 | 1/2 |
| S_U3_sonar_shape_evidence_combined | secondary | -0.1814 [-0.1814, -0.1814] | 0.0785, 0.2598 | 1/2 |
| S_U3_sonar_shape_evidence_compositions | secondary | -0.1762 [-0.1762, -0.1762] | 0.0377, 0.2139 | 1/2 |
| S_U4_camera_evidence_object | secondary | -0.2170 [-0.2191, -0.2159] | 0.0002, 0.2171 | 2/2 |
| S_U4_camera_evidence_free | secondary | -0.2100 [-0.2413, -0.1612] | 0.0003, 0.2103 | 2/2 |
| S_U4_camera_evidence_familiar | secondary | -0.1895 [-0.1963, -0.1770] | 0.0000, 0.1895 | 2/2 |
| S_U4_camera_evidence_polygons | secondary | -0.1030 [-0.1121, -0.0978] | 0.0001, 0.1030 | 2/2 |
| S_U4_camera_evidence_scale_10 | secondary | -0.1701 [-0.1770, -0.1593] | 0.0000, 0.1701 | 2/2 |
| S_U4_camera_evidence_scale_20 | secondary | -0.2027 [-0.2077, -0.1933] | 0.0002, 0.2029 | 2/2 |
| S_U4_camera_evidence_geometry | secondary | -0.3388 [-0.3901, -0.2475] | 0.0006, 0.3394 | 2/2 |
| S_U4_camera_evidence_motion | secondary | -0.1909 [-0.1973, -0.1782] | 0.0000, 0.1909 | 2/2 |
| S_U4_camera_evidence_combined | secondary | -0.3500 [-0.4025, -0.2458] | 0.0008, 0.3508 | 2/2 |
| S_U4_camera_evidence_compositions | secondary | -0.1970 [-0.2050, -0.1865] | 0.0006, 0.1976 | 2/2 |
| V1_camera_only_vs_optical_broad_box | secondary validity | +0.0022 [+0.0000, +0.0043] | 0.0404, 0.0383 | 2/2 |
| V2_sonar_only_vs_acoustic_broad_box | secondary validity | +0.0002 [-0.0019, +0.0024] | 0.0742, 0.0740 | 2/2 |
| V1_camera_only_vs_optical_broad_camera_advantage | secondary validity | +0.0001 [+0.0000, +0.0003] | 0.0002, 0.0001 | 2/2 |
| V2_sonar_only_vs_acoustic_broad_camera_advantage | secondary validity | +0.0031 [+0.0010, +0.0043] | 0.1237, 0.1206 | 2/2 |
| V1_camera_only_vs_optical_broad_camera_not_yet | secondary validity | -0.0018 [-0.0018, -0.0018] | 0.1661, 0.1679 | 1/2 |
| V2_sonar_only_vs_acoustic_broad_camera_not_yet | secondary validity | -0.0030 [-0.0030, -0.0030] | 0.0851, 0.0881 | 1/2 |
| V_fusion_vs_optical_arbiter_box | secondary external | -0.0063 [-0.0126, +0.0000] | 0.0137, 0.0200 | 2/2 |
| V_fusion_vs_acoustic_arbiter_box | secondary external | -0.0426 [-0.0535, -0.0316] | 0.0137, 0.0562 | 2/2 |
| V_pooled_vs_optical_arbiter_box | secondary external | -0.0100 [-0.0202, +0.0001] | 0.0099, 0.0200 | 2/2 |
| V_pooled_vs_acoustic_arbiter_box | secondary external | -0.0463 [-0.0533, -0.0392] | 0.0099, 0.0562 | 2/2 |
| V_fusion_vs_optical_arbiter_new_information | secondary external | -0.0812 [-0.0812, -0.0812] | 0.0019, 0.0831 | 1/2 |
| V_fusion_vs_acoustic_arbiter_new_information | secondary external | -0.0013 [-0.0013, -0.0013] | 0.0019, 0.0032 | 1/2 |
| V_pooled_vs_optical_arbiter_new_information | secondary external | -0.0809 [-0.0809, -0.0809] | 0.0023, 0.0831 | 1/2 |
| V_pooled_vs_acoustic_arbiter_new_information | secondary external | -0.0010 [-0.0010, -0.0010] | 0.0023, 0.0032 | 1/2 |
| V_fusion_vs_optical_arbiter_sensing_vs_camera_memory | secondary external | +0.0021 [+0.0021, +0.0021] | 0.0032, 0.0011 | 1/2 |
| V_fusion_vs_acoustic_arbiter_sensing_vs_camera_memory | secondary external | -0.0045 [-0.0045, -0.0045] | 0.0032, 0.0077 | 1/2 |
| V_pooled_vs_optical_arbiter_sensing_vs_camera_memory | secondary external | -0.0011 [-0.0011, -0.0011] | 0.0000, 0.0011 | 1/2 |
| V_pooled_vs_acoustic_arbiter_sensing_vs_camera_memory | secondary external | -0.0077 [-0.0077, -0.0077] | 0.0000, 0.0077 | 1/2 |
| V_fusion_vs_optical_arbiter_camera_advantage | secondary external | -0.0001 [-0.0004, +0.0000] | 0.0003, 0.0004 | 2/2 |
| V_fusion_vs_acoustic_arbiter_camera_advantage | secondary external | -0.0899 [-0.0900, -0.0898] | 0.0003, 0.0901 | 2/2 |
| V_pooled_vs_optical_arbiter_camera_advantage | secondary external | +0.0005 [+0.0003, +0.0009] | 0.0009, 0.0004 | 2/2 |
| V_pooled_vs_acoustic_arbiter_camera_advantage | secondary external | -0.0893 [-0.0897, -0.0885] | 0.0009, 0.0901 | 2/2 |
| V_fusion_vs_optical_arbiter_prior_only | secondary external | -0.0241 [-0.0241, -0.0241] | 0.1053, 0.1294 | 1/2 |
| V_fusion_vs_acoustic_arbiter_prior_only | secondary external | -0.0021 [-0.0021, -0.0021] | 0.1053, 0.1073 | 1/2 |
| V_pooled_vs_optical_arbiter_prior_only | secondary external | -0.0352 [-0.0352, -0.0352] | 0.0942, 0.1294 | 1/2 |
| V_pooled_vs_acoustic_arbiter_prior_only | secondary external | -0.0131 [-0.0131, -0.0131] | 0.0942, 0.1073 | 1/2 |
| V_fusion_vs_optical_arbiter_camera_not_yet | secondary external | -0.0501 [-0.0501, -0.0501] | 0.0581, 0.1082 | 1/2 |
| V_fusion_vs_acoustic_arbiter_camera_not_yet | secondary external | -0.0016 [-0.0016, -0.0016] | 0.0581, 0.0598 | 1/2 |
| V_pooled_vs_optical_arbiter_camera_not_yet | secondary external | -0.0560 [-0.0560, -0.0560] | 0.0522, 0.1082 | 1/2 |
| V_pooled_vs_acoustic_arbiter_camera_not_yet | secondary external | -0.0076 [-0.0076, -0.0076] | 0.0522, 0.0598 | 1/2 |
| L_product_vs_pooled_box | secondary | +0.0000 [+0.0000, +0.0000] | 0.0099, 0.0099 | 2/2 |
| L_prior_corrected_product_vs_pooled_box | secondary | +0.0010 [+0.0002, +0.0018] | 0.0109, 0.0099 | 2/2 |
| L_gated_public_vs_pooled_box | secondary | -0.0001 [-0.0001, -0.0001] | 0.0098, 0.0099 | 2/2 |
| L_fusion_vs_pooled_box | secondary | +0.0037 [-0.0001, +0.0076] | 0.0137, 0.0099 | 2/2 |
| L_oracle_select_vs_pooled_box | secondary, PRIVILEGED bound | -0.0054 [-0.0107, -0.0002] | 0.0045, 0.0099 | 2/2 |
| L_gated_cells_vs_gated_public_box | secondary, PRIVILEGED | +0.0003 [+0.0000, +0.0006] | 0.0101, 0.0098 | 2/2 |
| L_product_vs_pooled_prior_only | secondary | +0.0000 [+0.0000, +0.0000] | 0.0942, 0.0942 | 1/2 |
| L_prior_corrected_product_vs_pooled_prior_only | secondary | +0.0036 [+0.0036, +0.0036] | 0.0978, 0.0942 | 1/2 |
| L_gated_public_vs_pooled_prior_only | secondary | -0.0002 [-0.0002, -0.0002] | 0.0940, 0.0942 | 1/2 |
| L_fusion_vs_pooled_prior_only | secondary | +0.0111 [+0.0111, +0.0111] | 0.1053, 0.0942 | 1/2 |
| L_oracle_select_vs_pooled_prior_only | secondary, PRIVILEGED bound | -0.0506 [-0.0506, -0.0506] | 0.0436, 0.0942 | 1/2 |
| L_gated_cells_vs_gated_public_prior_only | secondary, PRIVILEGED | +0.0002 [+0.0002, +0.0002] | 0.0942, 0.0940 | 1/2 |
| L_product_vs_pooled_camera_not_yet | secondary | +0.0000 [+0.0000, +0.0000] | 0.0522, 0.0522 | 1/2 |
| L_prior_corrected_product_vs_pooled_camera_not_yet | secondary | +0.0037 [+0.0037, +0.0037] | 0.0559, 0.0522 | 1/2 |
| L_gated_public_vs_pooled_camera_not_yet | secondary | -0.0003 [-0.0003, -0.0003] | 0.0519, 0.0522 | 1/2 |
| L_fusion_vs_pooled_camera_not_yet | secondary | +0.0059 [+0.0059, +0.0059] | 0.0581, 0.0522 | 1/2 |
| L_oracle_select_vs_pooled_camera_not_yet | secondary, PRIVILEGED bound | -0.0279 [-0.0279, -0.0279] | 0.0243, 0.0522 | 1/2 |
| L_gated_cells_vs_gated_public_camera_not_yet | secondary, PRIVILEGED | +0.0007 [+0.0007, +0.0007] | 0.0526, 0.0519 | 1/2 |
| S_grid_camera_only_clean_clean | secondary | -0.0267 [-0.0534, +0.0000] | 0.0134, 0.0400 | 2/2 |
| S_grid_sonar_only_clean_clean | secondary | -0.0603 [-0.0660, -0.0545] | 0.0134, 0.0736 | 2/2 |
| S_grid_camera_only_clean_standard | secondary | -0.0263 [-0.0528, +0.0000] | 0.0137, 0.0400 | 2/2 |
| S_grid_sonar_only_clean_standard | secondary | -0.0605 [-0.0679, -0.0531] | 0.0137, 0.0742 | 2/2 |
| S_grid_camera_only_clean_degraded | secondary | -0.0261 [-0.0523, -0.0000] | 0.0139, 0.0400 | 2/2 |
| S_grid_sonar_only_clean_degraded | secondary | -0.0625 [-0.0698, -0.0553] | 0.0139, 0.0765 | 2/2 |
| S_grid_camera_only_low_clean | secondary | -0.0270 [-0.0541, +0.0000] | 0.0134, 0.0404 | 2/2 |
| S_grid_sonar_only_low_clean | secondary | -0.0602 [-0.0659, -0.0545] | 0.0134, 0.0736 | 2/2 |
| S_grid_camera_only_low_degraded | secondary | -0.0265 [-0.0531, -0.0000] | 0.0139, 0.0404 | 2/2 |
| S_grid_sonar_only_low_degraded | secondary | -0.0626 [-0.0697, -0.0554] | 0.0139, 0.0765 | 2/2 |
| S_grid_camera_only_high_clean | secondary | -0.0352 [-0.0646, -0.0058] | 0.0219, 0.0571 | 2/2 |
| S_grid_sonar_only_high_clean | secondary | -0.0517 [-0.0563, -0.0471] | 0.0219, 0.0736 | 2/2 |
| S_grid_camera_only_high_standard | secondary | -0.0349 [-0.0642, -0.0056] | 0.0222, 0.0571 | 2/2 |
| S_grid_sonar_only_high_standard | secondary | -0.0520 [-0.0580, -0.0459] | 0.0222, 0.0742 | 2/2 |
| S_grid_camera_only_high_degraded | secondary | -0.0347 [-0.0639, -0.0056] | 0.0224, 0.0571 | 2/2 |
| S_grid_sonar_only_high_degraded | secondary | -0.0540 [-0.0599, -0.0482] | 0.0224, 0.0765 | 2/2 |
| R_sonar_last1_vs_camera_only | secondary | -0.1309 [-0.1309, -0.1309] | 0.0402, 0.1710 | 1/2 |
| R_camera_last1_vs_sonar_only | secondary | -0.1376 [-0.1657, -0.1283] | 0.0003, 0.1379 | 2/2 |
| R_sonar_last3_vs_camera_only | secondary | -0.1317 [-0.1317, -0.1317] | 0.0393, 0.1710 | 1/2 |
| R_camera_last3_vs_sonar_only | secondary | -0.1376 [-0.1657, -0.1283] | 0.0003, 0.1379 | 2/2 |
| R_sonar_last6_vs_camera_only | secondary | -0.1304 [-0.1304, -0.1304] | 0.0406, 0.1710 | 1/2 |
| R_camera_last6_vs_sonar_only | secondary | -0.1376 [-0.1657, -0.1283] | 0.0003, 0.1379 | 2/2 |
| R_sonar_last12_vs_camera_only | secondary | -0.1308 [-0.1308, -0.1308] | 0.0402, 0.1710 | 1/2 |
| R_camera_last12_vs_sonar_only | secondary | -0.1376 [-0.1656, -0.1283] | 0.0003, 0.1379 | 2/2 |

## Brier by region and cell (ratio of sums)

### box

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0134 |
| pooled|clean|clean | 0.0095 |
| fusion|clean|standard | 0.0137 |
| pooled|clean|standard | 0.0098 |
| fusion|clean|degraded | 0.0139 |
| pooled|clean|degraded | 0.0097 |
| fusion|low|clean | 0.0134 |
| pooled|low|clean | 0.0096 |
| fusion|low|standard | 0.0137 |
| pooled|low|standard | 0.0099 |
| fusion|low|degraded | 0.0139 |
| pooled|low|degraded | 0.0098 |
| fusion|high|clean | 0.0219 |
| pooled|high|clean | 0.0228 |
| fusion|high|standard | 0.0222 |
| pooled|high|standard | 0.0239 |
| fusion|high|degraded | 0.0224 |
| pooled|high|degraded | 0.0247 |
| fusion_camera_only|clean|- | 0.0400 |
| optical_arbiter|clean|- | 0.0196 |
| optical_broad|clean|- | 0.0380 |
| fusion_camera_only|low|- | 0.0404 |
| optical_arbiter|low|- | 0.0200 |
| optical_broad|low|- | 0.0383 |
| fusion_camera_only|high|- | 0.0571 |
| optical_arbiter|high|- | 0.0425 |
| optical_broad|high|- | 0.0536 |
| fusion_sonar_only|-|clean | 0.0736 |
| acoustic_arbiter|-|clean | 0.0530 |
| acoustic_broad|-|clean | 0.0728 |
| fusion_sonar_only|-|standard | 0.0742 |
| acoustic_arbiter|-|standard | 0.0562 |
| acoustic_broad|-|standard | 0.0740 |
| fusion_sonar_only|-|degraded | 0.0765 |
| acoustic_arbiter|-|degraded | 0.0584 |
| acoustic_broad|-|degraded | 0.0739 |
| fusion_partner_sonar|low|standard | 0.0394 |
| fusion_partner_camera|low|standard | 0.1294 |
| fusion_cross_sonar|low|standard | 0.0851 |
| fusion_cross_camera|low|standard | 0.2819 |
| product|low|standard | 0.0099 |
| prior_corrected_product|low|standard | 0.0109 |
| gated_public|low|standard | 0.0098 |
| gated_cells|low|standard | 0.0101 |
| oracle_select|low|standard | 0.0045 |
| fusion_sonar_last1|low|standard | 0.0382 |
| fusion_sonar_last3|low|standard | 0.0327 |
| fusion_sonar_last6|low|standard | 0.0294 |
| fusion_camera_last1|low|standard | 0.0696 |
| fusion_camera_last3|low|standard | 0.0603 |
| fusion_camera_last6|low|standard | 0.0440 |

### camera_not_yet

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0574 |
| pooled|clean|clean | 0.0504 |
| fusion|clean|standard | 0.0588 |
| pooled|clean|standard | 0.0521 |
| fusion|clean|degraded | 0.0597 |
| pooled|clean|degraded | 0.0516 |
| fusion|low|clean | 0.0572 |
| pooled|low|clean | 0.0505 |
| fusion|low|standard | 0.0581 |
| pooled|low|standard | 0.0522 |
| fusion|low|degraded | 0.0593 |
| pooled|low|degraded | 0.0517 |
| fusion|high|clean | 0.0621 |
| pooled|high|clean | 0.0665 |
| fusion|high|standard | 0.0622 |
| pooled|high|standard | 0.0686 |
| fusion|high|degraded | 0.0635 |
| pooled|high|degraded | 0.0704 |
| fusion_camera_only|clean|- | 0.1643 |
| optical_arbiter|clean|- | 0.1068 |
| optical_broad|clean|- | 0.1663 |
| fusion_camera_only|low|- | 0.1661 |
| optical_arbiter|low|- | 0.1082 |
| optical_broad|low|- | 0.1679 |
| fusion_camera_only|high|- | 0.1851 |
| optical_arbiter|high|- | 0.1490 |
| optical_broad|high|- | 0.1887 |
| fusion_sonar_only|-|clean | 0.0887 |
| acoustic_arbiter|-|clean | 0.0576 |
| acoustic_broad|-|clean | 0.0898 |
| fusion_sonar_only|-|standard | 0.0851 |
| acoustic_arbiter|-|standard | 0.0598 |
| acoustic_broad|-|standard | 0.0881 |
| fusion_sonar_only|-|degraded | 0.0904 |
| acoustic_arbiter|-|degraded | 0.0602 |
| acoustic_broad|-|degraded | 0.0887 |
| fusion_partner_sonar|low|standard | 0.1482 |
| fusion_partner_camera|low|standard | 0.0820 |
| fusion_cross_sonar|low|standard | 0.3273 |
| fusion_cross_camera|low|standard | 0.3286 |
| product|low|standard | 0.0522 |
| prior_corrected_product|low|standard | 0.0559 |
| gated_public|low|standard | 0.0519 |
| gated_cells|low|standard | 0.0526 |
| oracle_select|low|standard | 0.0243 |
| fusion_sonar_last1|low|standard | 0.1643 |
| fusion_sonar_last3|low|standard | 0.1558 |
| fusion_sonar_last6|low|standard | 0.1418 |
| fusion_camera_last1|low|standard | 0.0852 |
| fusion_camera_last3|low|standard | 0.0851 |
| fusion_camera_last6|low|standard | 0.0842 |

### new_information

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0010 |
| pooled|clean|clean | 0.0014 |
| fusion|clean|standard | 0.0022 |
| pooled|clean|standard | 0.0022 |
| fusion|clean|degraded | 0.0035 |
| pooled|clean|degraded | 0.0025 |
| fusion|low|clean | 0.0009 |
| pooled|low|clean | 0.0014 |
| fusion|low|standard | 0.0019 |
| pooled|low|standard | 0.0023 |
| fusion|low|degraded | 0.0033 |
| pooled|low|degraded | 0.0025 |
| fusion|high|clean | 0.0009 |
| pooled|high|clean | 0.0012 |
| fusion|high|standard | 0.0016 |
| pooled|high|standard | 0.0022 |
| fusion|high|degraded | 0.0028 |
| pooled|high|degraded | 0.0025 |
| fusion_camera_only|clean|- | 0.1105 |
| optical_arbiter|clean|- | 0.0829 |
| optical_broad|clean|- | 0.1074 |
| fusion_camera_only|low|- | 0.1077 |
| optical_arbiter|low|- | 0.0831 |
| optical_broad|low|- | 0.1077 |
| fusion_camera_only|high|- | 0.1071 |
| optical_arbiter|high|- | 0.0833 |
| optical_broad|high|- | 0.0994 |
| fusion_sonar_only|-|clean | 0.0002 |
| acoustic_arbiter|-|clean | 0.0017 |
| acoustic_broad|-|clean | 0.0001 |
| fusion_sonar_only|-|standard | 0.0007 |
| acoustic_arbiter|-|standard | 0.0032 |
| acoustic_broad|-|standard | 0.0008 |
| fusion_sonar_only|-|degraded | 0.0010 |
| acoustic_arbiter|-|degraded | 0.0046 |
| acoustic_broad|-|degraded | 0.0007 |
| fusion_partner_sonar|low|standard | 0.0872 |
| fusion_partner_camera|low|standard | 0.0041 |
| fusion_cross_sonar|low|standard | 0.1029 |
| fusion_cross_camera|low|standard | 0.0496 |
| product|low|standard | 0.0023 |
| prior_corrected_product|low|standard | 0.0060 |
| gated_public|low|standard | 0.0019 |
| gated_cells|low|standard | 0.0032 |
| oracle_select|low|standard | 0.0013 |
| fusion_sonar_last1|low|standard | 0.1040 |
| fusion_sonar_last3|low|standard | 0.0948 |
| fusion_sonar_last6|low|standard | 0.0730 |
| fusion_camera_last1|low|standard | 0.0008 |
| fusion_camera_last3|low|standard | 0.0009 |
| fusion_camera_last6|low|standard | 0.0012 |

### sensing_vs_camera_memory

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0025 |
| pooled|clean|clean | 0.0000 |
| fusion|clean|standard | 0.0037 |
| pooled|clean|standard | 0.0000 |
| fusion|clean|degraded | 0.0046 |
| pooled|clean|degraded | 0.0000 |
| fusion|low|clean | 0.0019 |
| pooled|low|clean | 0.0000 |
| fusion|low|standard | 0.0032 |
| pooled|low|standard | 0.0000 |
| fusion|low|degraded | 0.0040 |
| pooled|low|degraded | 0.0000 |
| fusion|high|clean | 0.0012 |
| pooled|high|clean | 0.0133 |
| fusion|high|standard | 0.0028 |
| pooled|high|standard | 0.0192 |
| fusion|high|degraded | 0.0035 |
| pooled|high|degraded | 0.0208 |
| fusion_camera_only|clean|- | 0.0946 |
| optical_arbiter|clean|- | 0.0012 |
| optical_broad|clean|- | 0.0871 |
| fusion_camera_only|low|- | 0.0939 |
| optical_arbiter|low|- | 0.0011 |
| optical_broad|low|- | 0.0866 |
| fusion_camera_only|high|- | 0.1007 |
| optical_arbiter|high|- | 0.0816 |
| optical_broad|high|- | 0.0918 |
| fusion_sonar_only|-|clean | 0.0003 |
| acoustic_arbiter|-|clean | 0.0034 |
| acoustic_broad|-|clean | 0.0004 |
| fusion_sonar_only|-|standard | 0.0018 |
| acoustic_arbiter|-|standard | 0.0077 |
| acoustic_broad|-|standard | 0.0026 |
| fusion_sonar_only|-|degraded | 0.0021 |
| acoustic_arbiter|-|degraded | 0.0104 |
| acoustic_broad|-|degraded | 0.0023 |
| fusion_partner_sonar|low|standard | 0.0874 |
| fusion_partner_camera|low|standard | 0.0062 |
| fusion_cross_sonar|low|standard | 0.1315 |
| fusion_cross_camera|low|standard | 0.0827 |
| product|low|standard | 0.0000 |
| prior_corrected_product|low|standard | 0.0000 |
| gated_public|low|standard | 0.0018 |
| gated_cells|low|standard | 0.0077 |
| oracle_select|low|standard | 0.0000 |
| fusion_sonar_last1|low|standard | 0.0721 |
| fusion_sonar_last3|low|standard | 0.0292 |
| fusion_sonar_last6|low|standard | 0.0128 |
| fusion_camera_last1|low|standard | 0.0017 |
| fusion_camera_last3|low|standard | 0.0028 |
| fusion_camera_last6|low|standard | 0.0030 |

### camera_advantage

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0001 |
| pooled|clean|clean | 0.0007 |
| fusion|clean|standard | 0.0001 |
| pooled|clean|standard | 0.0006 |
| fusion|clean|degraded | 0.0001 |
| pooled|clean|degraded | 0.0006 |
| fusion|low|clean | 0.0002 |
| pooled|low|clean | 0.0009 |
| fusion|low|standard | 0.0003 |
| pooled|low|standard | 0.0009 |
| fusion|low|degraded | 0.0002 |
| pooled|low|degraded | 0.0009 |
| fusion|high|clean | 0.0169 |
| pooled|high|clean | 0.0173 |
| fusion|high|standard | 0.0170 |
| pooled|high|standard | 0.0179 |
| fusion|high|degraded | 0.0167 |
| pooled|high|degraded | 0.0183 |
| fusion_camera_only|clean|- | 0.0001 |
| optical_arbiter|clean|- | 0.0002 |
| optical_broad|clean|- | 0.0000 |
| fusion_camera_only|low|- | 0.0002 |
| optical_arbiter|low|- | 0.0004 |
| optical_broad|low|- | 0.0001 |
| fusion_camera_only|high|- | 0.0185 |
| optical_arbiter|high|- | 0.0142 |
| optical_broad|high|- | 0.0173 |
| fusion_sonar_only|-|clean | 0.1216 |
| acoustic_arbiter|-|clean | 0.0865 |
| acoustic_broad|-|clean | 0.1184 |
| fusion_sonar_only|-|standard | 0.1237 |
| acoustic_arbiter|-|standard | 0.0901 |
| acoustic_broad|-|standard | 0.1206 |
| fusion_sonar_only|-|degraded | 0.1265 |
| acoustic_arbiter|-|degraded | 0.0938 |
| acoustic_broad|-|degraded | 0.1202 |
| fusion_partner_sonar|low|standard | 0.0024 |
| fusion_partner_camera|low|standard | 0.2137 |
| fusion_cross_sonar|low|standard | 0.0003 |
| fusion_cross_camera|low|standard | 0.4299 |
| product|low|standard | 0.0009 |
| prior_corrected_product|low|standard | 0.0016 |
| gated_public|low|standard | 0.0004 |
| gated_cells|low|standard | 0.0004 |
| oracle_select|low|standard | 0.0002 |
| fusion_sonar_last1|low|standard | 0.0002 |
| fusion_sonar_last3|low|standard | 0.0002 |
| fusion_sonar_last6|low|standard | 0.0002 |
| fusion_camera_last1|low|standard | 0.1138 |
| fusion_camera_last3|low|standard | 0.0940 |
| fusion_camera_last6|low|standard | 0.0582 |

### prior_only

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.1049 |
| pooled|clean|clean | 0.0917 |
| fusion|clean|standard | 0.1063 |
| pooled|clean|standard | 0.0941 |
| fusion|clean|degraded | 0.1070 |
| pooled|clean|degraded | 0.0929 |
| fusion|low|clean | 0.1046 |
| pooled|low|clean | 0.0918 |
| fusion|low|standard | 0.1053 |
| pooled|low|standard | 0.0942 |
| fusion|low|degraded | 0.1064 |
| pooled|low|degraded | 0.0930 |
| fusion|high|clean | 0.1136 |
| pooled|high|clean | 0.1216 |
| fusion|high|standard | 0.1131 |
| pooled|high|standard | 0.1245 |
| fusion|high|degraded | 0.1145 |
| pooled|high|degraded | 0.1274 |
| fusion_camera_only|clean|- | 0.2097 |
| optical_arbiter|clean|- | 0.1270 |
| optical_broad|clean|- | 0.2162 |
| fusion_camera_only|low|- | 0.2153 |
| optical_arbiter|low|- | 0.1294 |
| optical_broad|low|- | 0.2188 |
| fusion_camera_only|high|- | 0.2510 |
| optical_arbiter|high|- | 0.2047 |
| optical_broad|high|- | 0.2641 |
| fusion_sonar_only|-|clean | 0.1634 |
| acoustic_arbiter|-|clean | 0.1047 |
| acoustic_broad|-|clean | 0.1655 |
| fusion_sonar_only|-|standard | 0.1561 |
| acoustic_arbiter|-|standard | 0.1073 |
| acoustic_broad|-|standard | 0.1617 |
| fusion_sonar_only|-|degraded | 0.1657 |
| acoustic_arbiter|-|degraded | 0.1069 |
| acoustic_broad|-|degraded | 0.1628 |
| fusion_partner_sonar|low|standard | 0.1984 |
| fusion_partner_camera|low|standard | 0.1474 |
| fusion_cross_sonar|low|standard | 0.5170 |
| fusion_cross_camera|low|standard | 0.5643 |
| product|low|standard | 0.0942 |
| prior_corrected_product|low|standard | 0.0978 |
| gated_public|low|standard | 0.0940 |
| gated_cells|low|standard | 0.0942 |
| oracle_select|low|standard | 0.0436 |
| fusion_sonar_last1|low|standard | 0.2152 |
| fusion_sonar_last3|low|standard | 0.2071 |
| fusion_sonar_last6|low|standard | 0.1998 |
| fusion_camera_last1|low|standard | 0.1562 |
| fusion_camera_last3|low|standard | 0.1560 |
| fusion_camera_last6|low|standard | 0.1540 |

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
| pooled|low|standard | 0.0001 |
| fusion|low|degraded | 0.0000 |
| pooled|low|degraded | 0.0001 |
| fusion|high|clean | 0.0002 |
| pooled|high|clean | 0.0007 |
| fusion|high|standard | 0.0007 |
| pooled|high|standard | 0.0014 |
| fusion|high|degraded | 0.0008 |
| pooled|high|degraded | 0.0019 |
| fusion_camera_only|clean|- | 0.0000 |
| optical_arbiter|clean|- | 0.0001 |
| optical_broad|clean|- | 0.0000 |
| fusion_camera_only|low|- | 0.0001 |
| optical_arbiter|low|- | 0.0001 |
| optical_broad|low|- | 0.0000 |
| fusion_camera_only|high|- | 0.0123 |
| optical_arbiter|high|- | 0.0103 |
| optical_broad|high|- | 0.0115 |
| fusion_sonar_only|-|clean | 0.0001 |
| acoustic_arbiter|-|clean | 0.0034 |
| acoustic_broad|-|clean | 0.0002 |
| fusion_sonar_only|-|standard | 0.0007 |
| acoustic_arbiter|-|standard | 0.0061 |
| acoustic_broad|-|standard | 0.0009 |
| fusion_sonar_only|-|degraded | 0.0009 |
| acoustic_arbiter|-|degraded | 0.0070 |
| acoustic_broad|-|degraded | 0.0010 |
| fusion_partner_sonar|low|standard | 0.0065 |
| fusion_partner_camera|low|standard | 0.0516 |
| fusion_cross_sonar|low|standard | 0.0003 |
| fusion_cross_camera|low|standard | 0.0276 |
| product|low|standard | 0.0001 |
| prior_corrected_product|low|standard | 0.0000 |
| gated_public|low|standard | 0.0001 |
| gated_cells|low|standard | 0.0001 |
| oracle_select|low|standard | 0.0000 |
| fusion_sonar_last1|low|standard | 0.0001 |
| fusion_sonar_last3|low|standard | 0.0001 |
| fusion_sonar_last6|low|standard | 0.0001 |
| fusion_camera_last1|low|standard | 0.0007 |
| fusion_camera_last3|low|standard | 0.0006 |
| fusion_camera_last6|low|standard | 0.0003 |

### camera_memory

| cell | Brier |
|---|---|
| fusion|clean|clean | 0.0712 |
| pooled|clean|clean | 0.0006 |
| fusion|clean|standard | 0.0718 |
| pooled|clean|standard | 0.0006 |
| fusion|clean|degraded | 0.0723 |
| pooled|clean|degraded | 0.0007 |
| fusion|low|clean | 0.0717 |
| pooled|low|clean | 0.0007 |
| fusion|low|standard | 0.0721 |
| pooled|low|standard | 0.0008 |
| fusion|low|degraded | 0.0723 |
| pooled|low|degraded | 0.0008 |
| fusion|high|clean | 0.0793 |
| pooled|high|clean | 0.0603 |
| fusion|high|standard | 0.0796 |
| pooled|high|standard | 0.0619 |
| fusion|high|degraded | 0.0796 |
| pooled|high|degraded | 0.0633 |
| fusion_camera_only|clean|- | 0.1663 |
| optical_arbiter|clean|- | 0.0000 |
| optical_broad|clean|- | 0.1121 |
| fusion_camera_only|low|- | 0.1668 |
| optical_arbiter|low|- | 0.0000 |
| optical_broad|low|- | 0.1117 |
| fusion_camera_only|high|- | 0.1986 |
| optical_arbiter|high|- | 0.0741 |
| optical_broad|high|- | 0.1216 |
| fusion_sonar_only|-|clean | 0.0993 |
| acoustic_arbiter|-|clean | 0.0851 |
| acoustic_broad|-|clean | 0.1090 |
| fusion_sonar_only|-|standard | 0.1018 |
| acoustic_arbiter|-|standard | 0.0900 |
| acoustic_broad|-|standard | 0.1148 |
| fusion_sonar_only|-|degraded | 0.1018 |
| acoustic_arbiter|-|degraded | 0.0934 |
| acoustic_broad|-|degraded | 0.1134 |
| fusion_partner_sonar|low|standard | 0.1562 |
| fusion_partner_camera|low|standard | 0.1180 |
| fusion_cross_sonar|low|standard | 0.5174 |
| fusion_cross_camera|low|standard | 0.5454 |
| product|low|standard | 0.0008 |
| prior_corrected_product|low|standard | 0.0010 |
| gated_public|low|standard | 0.0021 |
| gated_cells|low|standard | 0.0008 |
| oracle_select|low|standard | 0.0000 |
| fusion_sonar_last1|low|standard | 0.1391 |
| fusion_sonar_last3|low|standard | 0.0796 |
| fusion_sonar_last6|low|standard | 0.0752 |
| fusion_camera_last1|low|standard | 0.0951 |
| fusion_camera_last3|low|standard | 0.0793 |
| fusion_camera_last6|low|standard | 0.0730 |

## Calibration (ECE, nominal pair)

| system | box | camera_not_yet | prior_only |
|---|---|---|---|
| fusion | 0.0043 [0.0004, 0.0089] | 0.0227 [0.0227, 0.0227] | 0.0437 [0.0437, 0.0437] |
| fusion_camera_only | 0.0192 [0.0004, 0.0388] | 0.0785 [0.0785, 0.0785] | 0.1857 [0.1857, 0.1857] |
| fusion_sonar_only | 0.0290 [0.0188, 0.0399] | 0.0565 [0.0565, 0.0565] | 0.1042 [0.1042, 0.1042] |
| optical_arbiter | 0.0100 [0.0003, 0.0198] | 0.0498 [0.0498, 0.0498] | 0.0845 [0.0845, 0.0845] |
| acoustic_arbiter | 0.0124 [0.0124, 0.0231] | 0.0211 [0.0211, 0.0211] | 0.0379 [0.0379, 0.0379] |
| product | 0.0044 [0.0003, 0.0088] | 0.0251 [0.0251, 0.0251] | 0.0490 [0.0490, 0.0490] |
| prior_corrected_product | 0.0069 [0.0006, 0.0136] | 0.0352 [0.0352, 0.0352] | 0.0588 [0.0588, 0.0588] |
| pooled | 0.0044 [0.0003, 0.0088] | 0.0251 [0.0251, 0.0251] | 0.0490 [0.0490, 0.0490] |
| gated_public | 0.0038 [0.0003, 0.0079] | 0.0249 [0.0249, 0.0249] | 0.0488 [0.0488, 0.0488] |

## Metamers (pair level, difference pixels, nominal pair)

```
{
 "acceptance": {
  "camera": {
   "accepted": 2,
   "tried": 64,
   "rejections": {
    "edit too small": 48,
    "edited shape too small": 4
   },
   "K1_all_identical": true,
   "K1_identical_share": 1.0,
   "K2_other_sensor_differs_share": 1.0,
   "K3_blind_outputs_identical": true,
   "edit_pixels_mean": 78.5
  },
  "sonar": {
   "accepted": 2,
   "tried": 64,
   "rejections": {},
   "K1_all_identical": true,
   "K1_identical_share": 1.0,
   "K2_other_sensor_differs_share": 1.0,
   "K3_blind_outputs_identical": true,
   "edit_pixels_mean": 70.0
  },
  "double": {
   "accepted": 2,
   "tried": 64,
   "rejections": {
    "edit too small": 47
   },
   "K1_all_identical": true,
   "K1_identical_share": 1.0,
   "K2_other_sensor_differs_share": null,
   "K3_blind_outputs_identical": true,
   "edit_pixels_mean": 24.5
  },
  "accepted": true
 },
 "camera": {
  "pairs": 2,
  "difference_pixels_mean": 942.0,
  "fusion_pair": 0.04227579298039657,
  "fusion_camera_only_pair": 0.3377619862809556,
  "fusion_sonar_only_pair": 0.0799949643433968,
  "fusion_minus_blind_pair": {
   "estimate": -0.29548619330055903,
   "low": -0.3454730904528073,
   "high": -0.17107436038829663
  },
  "fusion_original": 0.07287638759410558,
  "fusion_camera_only_original": 0.20535107428354316,
  "fusion_sonar_only_original": 0.15953688611397066,
  "fusion_minus_blind_original": {
   "estimate": -0.13247468668943757,
   "low": -0.18964710973557972,
   "high": 0.009821121780960649
  },
  "fusion_edited": 0.011675198366687557,
  "fusion_camera_only_edited": 0.470172898278368,
  "fusion_sonar_only_edited": 0.0004530425728229517,
  "fusion_minus_blind_edited": {
   "estimate": -0.45849769991168043,
   "low": -0.5012990711700349,
   "high": -0.35196984255755387
  }
 },
 "sonar": {
  "pairs": 2,
  "difference_pixels_mean": 840.0,
  "fusion_pair": 0.0051766457720077595,
  "fusion_camera_only_pair": 0.004557487725278839,
  "fusion_sonar_only_pair": 0.4002954842079253,
  "fusion_minus_blind_pair": {
   "estimate": -0.3951188384359176,
   "low": -0.4753857677029352,
   "high": -0.33834466895436854
  },
  "fusion_original": 0.005499203356781176,
  "fusion_camera_only_original": 0.0012010783954922641,
  "fusion_sonar_only_original": 0.0689194625332242,
  "fusion_minus_blind_original": {
   "estimate": -0.06342025917644302,
   "low": -0.10747541160118289,
   "high": -0.0011353885069832034
  },
  "fusion_edited": 0.004854088187234343,
  "fusion_camera_only_edited": 0.007913897055065415,
  "fusion_sonar_only_edited": 0.7316715058826265,
  "fusion_minus_blind_edited": {
   "estimate": -0.7268174176953921,
   "low": -0.9496361468988872,
   "high": -0.5692139263075542
  }
 },
 "double": {
  "pairs": 2,
  "difference_pixels_mean": 294.0,
  "fusion_pair": 0.3779471828317156,
  "fusion_camera_only_pair": 0.38062444106251203,
  "fusion_sonar_only_pair": 0.36847417063212823,
  "fusion_original": 0.19805805364839074,
  "fusion_camera_only_original": 0.06808665171772445,
  "fusion_sonar_only_original": 0.12469500945057391,
  "fusion_edited": 0.5578363120150404,
  "fusion_camera_only_edited": 0.6931622304072996,
  "fusion_sonar_only_edited": 0.6122533318136825
 }
}
```

## Region shares (of all pixels inside the dilated box)

| region | share | scenes with pixels | empty-scene share |
|---|---|---|---|
| new_information | 0.0831 | 1 | 0.500 |
| new_information_object | 0.0090 | 1 | 0.500 |
| new_information_free | 0.0741 | 1 | 0.500 |
| sensing_vs_camera_memory | 0.0375 | 1 | 0.500 |
| sensing_vs_camera_memory_object | 0.0050 | 1 | 0.500 |
| sensing_vs_camera_memory_free | 0.0325 | 1 | 0.500 |
| camera_advantage | 0.4401 | 2 | 0.000 |
| camera_advantage_object | 0.2201 | 2 | 0.000 |
| camera_advantage_free | 0.2200 | 2 | 0.000 |
| prior_only | 0.0988 | 1 | 0.500 |
| prior_only_object | 0.0599 | 1 | 0.500 |
| prior_only_free | 0.0389 | 1 | 0.500 |
| both_now | 0.3010 | 2 | 0.000 |
| both_now_object | 0.0304 | 2 | 0.000 |
| both_now_free | 0.2706 | 2 | 0.000 |
| camera_memory | 0.0392 | 1 | 0.500 |
| camera_memory_object | 0.0230 | 1 | 0.500 |
| camera_memory_free | 0.0163 | 1 | 0.500 |
| box | 1.0000 | 2 | 0.000 |
| box_object | 0.3473 | 2 | 0.000 |
| box_free | 0.6527 | 2 | 0.000 |
| camera_not_yet | 0.1822 | 1 | 0.500 |
| camera_not_yet_object | 0.0689 | 1 | 0.500 |
| camera_not_yet_free | 0.1133 | 1 | 0.500 |

Figures: examples.png, metamers.png, ladder.png, reveal.png.
