# Stage 8.5 report (smoke)

Scenes: 2; device mps; protected files verified: 0.

## Primary contrasts (acoustic - optical arbiter, nominal pair optical low, acoustic standard; ratio-of-sums Brier, scene bootstrap 95% intervals)

- **P1_new_information**: **undefined**, -0.0681 [-0.0681, -0.0681] (acoustic 0.0037, optical 0.0718; scenes with pixels 1/2)
- **P2_sensing_vs_camera_memory**: **undefined**, +0.0045 [+0.0045, +0.0045] (acoustic 0.0045, optical 0.0000; scenes with pixels 1/2)
- **P3_camera_advantage**: **undefined**, +0.0955 [+0.0857, +0.1065] (acoustic 0.0958, optical 0.0002; scenes with pixels 2/2)
- **P4_prior_only**: **undefined**, -0.0054 [-0.0054, -0.0054] (acoustic 0.1175, optical 0.1229; scenes with pixels 1/2)

Wording rule (frozen): No overall verdict on which modality is better is drawn. Every claim names its region, pixel class, condition pair and system pair. The interaction of the two conditions is identically zero by construction (each modality's score depends only on its own condition, with no fusion), so the roadmap's C4 is reported as each modality's own-condition effect. Distances to the privileged references are read within one modality only: the optical oracle scores the noisy frames, the acoustic oracle the first-hit outcomes, so the two are not commensurable.

No correction for multiplicity is applied. (PRIV.) marks privileged references.

## All contrasts

| id | role | estimate [95%] | terms | scenes with pixels |
|---|---|---|---|---|
| P1_new_information | primary | -0.0681 [-0.0681, -0.0681] | 0.0037, 0.0718 | 1/2 |
| P2_sensing_vs_camera_memory | primary | +0.0045 [+0.0045, +0.0045] | 0.0045, 0.0000 | 1/2 |
| P3_camera_advantage | primary | +0.0955 [+0.0857, +0.1065] | 0.0958, 0.0002 | 2/2 |
| P4_prior_only | primary | -0.0054 [-0.0054, -0.0054] | 0.1175, 0.1229 | 1/2 |
| S_hybrid_broad_new_information | secondary | -0.1074 [-0.1074, -0.1074] | 0.0034, 0.1108 | 1/2 |
| S_hybrid_broad_sensing_vs_camera_memory | secondary | +0.0044 [+0.0044, +0.0044] | 0.0044, 0.0000 | 1/2 |
| S_hybrid_broad_camera_advantage | secondary | +0.1288 [+0.1144, +0.1450] | 0.1288, 0.0001 | 2/2 |
| S_hybrid_broad_prior_only | secondary | +0.0111 [+0.0111, +0.0111] | 0.1735, 0.1624 | 1/2 |
| S_network_new_information | secondary | -0.2742 [-0.2742, -0.2742] | 0.0651, 0.3393 | 1/2 |
| S_network_sensing_vs_camera_memory | secondary | -0.2951 [-0.2951, -0.2951] | 0.0559, 0.3511 | 1/2 |
| S_network_camera_advantage | secondary | +0.2217 [+0.2173, +0.2267] | 0.2721, 0.0504 | 2/2 |
| S_network_prior_only | secondary | -0.0996 [-0.0996, -0.0996] | 0.2071, 0.3067 | 1/2 |
| S_grid_new_information_clean_clean | secondary | -0.0672 [-0.0672, -0.0672] | 0.0027, 0.0698 | 1/2 |
| S_grid_new_information_clean_standard | secondary | -0.0661 [-0.0661, -0.0661] | 0.0037, 0.0698 | 1/2 |
| S_grid_new_information_clean_degraded | secondary | -0.0662 [-0.0662, -0.0662] | 0.0037, 0.0698 | 1/2 |
| S_grid_new_information_low_clean | secondary | -0.0691 [-0.0691, -0.0691] | 0.0027, 0.0718 | 1/2 |
| S_grid_new_information_low_degraded | secondary | -0.0681 [-0.0681, -0.0681] | 0.0037, 0.0718 | 1/2 |
| S_grid_new_information_high_clean | secondary | -0.0924 [-0.0924, -0.0924] | 0.0027, 0.0950 | 1/2 |
| S_grid_new_information_high_standard | secondary | -0.0913 [-0.0913, -0.0913] | 0.0037, 0.0950 | 1/2 |
| S_grid_new_information_high_degraded | secondary | -0.0913 [-0.0913, -0.0913] | 0.0037, 0.0950 | 1/2 |
| S_new_information_object | secondary | -0.1677 [-0.1677, -0.1677] | 0.0200, 0.1876 | 1/2 |
| S_new_information_free | secondary | -0.0611 [-0.0611, -0.0611] | 0.0026, 0.0637 | 1/2 |
| S_grid_sensing_vs_camera_memory_clean_clean | secondary | +0.0057 [+0.0057, +0.0057] | 0.0057, 0.0000 | 1/2 |
| S_grid_sensing_vs_camera_memory_clean_standard | secondary | +0.0045 [+0.0045, +0.0045] | 0.0045, 0.0000 | 1/2 |
| S_grid_sensing_vs_camera_memory_clean_degraded | secondary | +0.0033 [+0.0033, +0.0033] | 0.0033, 0.0000 | 1/2 |
| S_grid_sensing_vs_camera_memory_low_clean | secondary | +0.0057 [+0.0057, +0.0057] | 0.0057, 0.0000 | 1/2 |
| S_grid_sensing_vs_camera_memory_low_degraded | secondary | +0.0033 [+0.0033, +0.0033] | 0.0033, 0.0000 | 1/2 |
| S_grid_sensing_vs_camera_memory_high_clean | secondary | -0.0010 [-0.0010, -0.0010] | 0.0057, 0.0067 | 1/2 |
| S_grid_sensing_vs_camera_memory_high_standard | secondary | -0.0022 [-0.0022, -0.0022] | 0.0045, 0.0067 | 1/2 |
| S_grid_sensing_vs_camera_memory_high_degraded | secondary | -0.0034 [-0.0034, -0.0034] | 0.0033, 0.0067 | 1/2 |
| S_sensing_vs_camera_memory_object | secondary | +0.0186 [+0.0186, +0.0186] | 0.0186, 0.0000 | 1/2 |
| S_sensing_vs_camera_memory_free | secondary | +0.0039 [+0.0039, +0.0039] | 0.0039, 0.0000 | 1/2 |
| S_grid_camera_advantage_clean_clean | secondary | +0.0992 [+0.0917, +0.1077] | 0.0994, 0.0001 | 2/2 |
| S_grid_camera_advantage_clean_standard | secondary | +0.0956 [+0.0857, +0.1067] | 0.0958, 0.0001 | 2/2 |
| S_grid_camera_advantage_clean_degraded | secondary | +0.1294 [+0.1137, +0.1434] | 0.1295, 0.0001 | 2/2 |
| S_grid_camera_advantage_low_clean | secondary | +0.0991 [+0.0917, +0.1075] | 0.0994, 0.0002 | 2/2 |
| S_grid_camera_advantage_low_degraded | secondary | +0.1293 [+0.1135, +0.1434] | 0.1295, 0.0002 | 2/2 |
| S_grid_camera_advantage_high_clean | secondary | +0.0831 [+0.0788, +0.0879] | 0.0994, 0.0163 | 2/2 |
| S_grid_camera_advantage_high_standard | secondary | +0.0795 [+0.0729, +0.0870] | 0.0958, 0.0163 | 2/2 |
| S_grid_camera_advantage_high_degraded | secondary | +0.1133 [+0.0939, +0.1305] | 0.1295, 0.0163 | 2/2 |
| S_camera_advantage_object | secondary | +0.1000 [+0.0708, +0.1340] | 0.1001, 0.0001 | 2/2 |
| S_camera_advantage_free | secondary | +0.0903 [+0.0760, +0.1036] | 0.0907, 0.0004 | 2/2 |
| S_grid_prior_only_clean_clean | secondary | -0.0055 [-0.0055, -0.0055] | 0.1163, 0.1218 | 1/2 |
| S_grid_prior_only_clean_standard | secondary | -0.0043 [-0.0043, -0.0043] | 0.1175, 0.1218 | 1/2 |
| S_grid_prior_only_clean_degraded | secondary | -0.0008 [-0.0008, -0.0008] | 0.1210, 0.1218 | 1/2 |
| S_grid_prior_only_low_clean | secondary | -0.0066 [-0.0066, -0.0066] | 0.1163, 0.1229 | 1/2 |
| S_grid_prior_only_low_degraded | secondary | -0.0019 [-0.0019, -0.0019] | 0.1210, 0.1229 | 1/2 |
| S_grid_prior_only_high_clean | secondary | -0.1352 [-0.1352, -0.1352] | 0.1163, 0.2515 | 1/2 |
| S_grid_prior_only_high_standard | secondary | -0.1340 [-0.1340, -0.1340] | 0.1175, 0.2515 | 1/2 |
| S_grid_prior_only_high_degraded | secondary | -0.1305 [-0.1305, -0.1305] | 0.1210, 0.2515 | 1/2 |
| S_prior_only_object | secondary | +0.0461 [+0.0461, +0.0461] | 0.1726, 0.1266 | 1/2 |
| S_prior_only_free | secondary | -0.0557 [-0.0557, -0.0557] | 0.0636, 0.1193 | 1/2 |
| S_grid_both_now_clean_clean | secondary | +0.0052 [+0.0017, +0.0074] | 0.0053, 0.0001 | 2/2 |
| S_grid_both_now_clean_standard | secondary | +0.0073 [+0.0035, +0.0098] | 0.0074, 0.0001 | 2/2 |
| S_grid_both_now_clean_degraded | secondary | +0.0071 [+0.0043, +0.0090] | 0.0073, 0.0001 | 2/2 |
| S_grid_both_now_low_clean | secondary | +0.0052 [+0.0016, +0.0074] | 0.0053, 0.0002 | 2/2 |
| S_grid_both_now_low_standard | secondary | +0.0073 [+0.0034, +0.0098] | 0.0074, 0.0002 | 2/2 |
| S_grid_both_now_low_degraded | secondary | +0.0071 [+0.0042, +0.0090] | 0.0073, 0.0002 | 2/2 |
| S_grid_both_now_high_clean | secondary | -0.0069 [-0.0156, -0.0013] | 0.0053, 0.0122 | 2/2 |
| S_grid_both_now_high_standard | secondary | -0.0048 [-0.0138, +0.0011] | 0.0074, 0.0122 | 2/2 |
| S_grid_both_now_high_degraded | secondary | -0.0049 [-0.0129, +0.0002] | 0.0073, 0.0122 | 2/2 |
| S_both_now_object | secondary | +0.0152 [+0.0147, +0.0157] | 0.0160, 0.0008 | 2/2 |
| S_both_now_free | secondary | +0.0063 [+0.0017, +0.0091] | 0.0063, 0.0001 | 2/2 |
| S_grid_camera_memory_clean_clean | secondary | +0.1012 [+0.1012, +0.1012] | 0.1012, 0.0000 | 1/2 |
| S_grid_camera_memory_clean_standard | secondary | +0.0941 [+0.0941, +0.0941] | 0.0941, 0.0000 | 1/2 |
| S_grid_camera_memory_clean_degraded | secondary | +0.1409 [+0.1409, +0.1409] | 0.1409, 0.0000 | 1/2 |
| S_grid_camera_memory_low_clean | secondary | +0.1012 [+0.1012, +0.1012] | 0.1012, 0.0000 | 1/2 |
| S_grid_camera_memory_low_standard | secondary | +0.0941 [+0.0941, +0.0941] | 0.0941, 0.0000 | 1/2 |
| S_grid_camera_memory_low_degraded | secondary | +0.1409 [+0.1409, +0.1409] | 0.1409, 0.0000 | 1/2 |
| S_grid_camera_memory_high_clean | secondary | +0.0811 [+0.0811, +0.0811] | 0.1012, 0.0201 | 1/2 |
| S_grid_camera_memory_high_standard | secondary | +0.0740 [+0.0740, +0.0740] | 0.0941, 0.0201 | 1/2 |
| S_grid_camera_memory_high_degraded | secondary | +0.1209 [+0.1209, +0.1209] | 0.1409, 0.0201 | 1/2 |
| S_camera_memory_object | secondary | +0.0730 [+0.0730, +0.0730] | 0.0730, 0.0000 | 1/2 |
| S_camera_memory_free | secondary | +0.1136 [+0.1136, +0.1136] | 0.1136, 0.0000 | 1/2 |
| S_grid_box_clean_clean | secondary | +0.0505 [+0.0446, +0.0565] | 0.0627, 0.0121 | 2/2 |
| S_grid_box_clean_standard | secondary | +0.0494 [+0.0449, +0.0540] | 0.0615, 0.0121 | 2/2 |
| S_grid_box_clean_degraded | secondary | +0.0678 [+0.0490, +0.0869] | 0.0800, 0.0121 | 2/2 |
| S_grid_box_low_clean | secondary | +0.0503 [+0.0441, +0.0565] | 0.0627, 0.0124 | 2/2 |
| S_grid_box_low_standard | secondary | +0.0491 [+0.0444, +0.0540] | 0.0615, 0.0124 | 2/2 |
| S_grid_box_low_degraded | secondary | +0.0676 [+0.0485, +0.0869] | 0.0800, 0.0124 | 2/2 |
| S_grid_box_high_clean | secondary | +0.0282 [+0.0113, +0.0453] | 0.0627, 0.0344 | 2/2 |
| S_grid_box_high_standard | secondary | +0.0271 [+0.0116, +0.0427] | 0.0615, 0.0344 | 2/2 |
| S_grid_box_high_degraded | secondary | +0.0455 [+0.0156, +0.0757] | 0.0800, 0.0344 | 2/2 |
| S_box_object | secondary | +0.0832 [+0.0644, +0.1016] | 0.0963, 0.0131 | 2/2 |
| S_box_free | secondary | +0.0299 [+0.0117, +0.0481] | 0.0419, 0.0120 | 2/2 |
| S_turbidity_new_information_clean | secondary | -0.0019 [-0.0019, -0.0019] | 0.0698, 0.0718 | 1/2 |
| S_turbidity_new_information_high | secondary | +0.0232 [+0.0232, +0.0232] | 0.0950, 0.0718 | 1/2 |
| S_degradation_new_information_clean | secondary | -0.0010 [-0.0010, -0.0010] | 0.0027, 0.0037 | 1/2 |
| S_degradation_new_information_degraded | secondary | -0.0000 [-0.0000, -0.0000] | 0.0037, 0.0037 | 1/2 |
| S_reference_optical_new_information_library_perfect | secondary, PRIVILEGED reference, within one modality only | -0.0086 [-0.0086, -0.0086] | 0.0718, 0.0804 | 1/2 |
| S_reference_optical_new_information_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0718 [+0.0718, +0.0718] | 0.0718, 0.0000 | 1/2 |
| S_reference_acoustic_new_information_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0018 [+0.0018, +0.0018] | 0.0037, 0.0019 | 1/2 |
| S_reference_acoustic_new_information_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0037 [+0.0037, +0.0037] | 0.0037, 0.0000 | 1/2 |
| S_turbidity_sensing_vs_camera_memory_clean | secondary | -0.0000 [-0.0000, -0.0000] | 0.0000, 0.0000 | 1/2 |
| S_turbidity_sensing_vs_camera_memory_high | secondary | +0.0067 [+0.0067, +0.0067] | 0.0067, 0.0000 | 1/2 |
| S_degradation_sensing_vs_camera_memory_clean | secondary | +0.0012 [+0.0012, +0.0012] | 0.0057, 0.0045 | 1/2 |
| S_degradation_sensing_vs_camera_memory_degraded | secondary | -0.0011 [-0.0011, -0.0011] | 0.0033, 0.0045 | 1/2 |
| S_reference_optical_sensing_vs_camera_memory_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0000 [+0.0000, +0.0000] | 0.0000, 0.0000 | 1/2 |
| S_reference_optical_sensing_vs_camera_memory_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0000 [+0.0000, +0.0000] | 0.0000, 0.0000 | 1/2 |
| S_reference_acoustic_sensing_vs_camera_memory_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0034 [+0.0034, +0.0034] | 0.0045, 0.0011 | 1/2 |
| S_reference_acoustic_sensing_vs_camera_memory_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0045 [+0.0045, +0.0045] | 0.0045, 0.0000 | 1/2 |
| S_turbidity_camera_advantage_clean | secondary | -0.0001 [-0.0002, -0.0000] | 0.0001, 0.0002 | 2/2 |
| S_turbidity_camera_advantage_high | secondary | +0.0160 [+0.0128, +0.0196] | 0.0163, 0.0002 | 2/2 |
| S_degradation_camera_advantage_clean | secondary | +0.0036 [+0.0009, +0.0060] | 0.0994, 0.0958 | 2/2 |
| S_degradation_camera_advantage_degraded | secondary | +0.0338 [+0.0069, +0.0577] | 0.1295, 0.0958 | 2/2 |
| S_reference_optical_camera_advantage_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0002 [-0.0000, +0.0004] | 0.0002, 0.0001 | 2/2 |
| S_reference_optical_camera_advantage_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0002 [+0.0000, +0.0005] | 0.0002, 0.0000 | 2/2 |
| S_reference_acoustic_camera_advantage_library_perfect | secondary, PRIVILEGED reference, within one modality only | -0.0040 [-0.0061, -0.0021] | 0.0958, 0.0997 | 2/2 |
| S_reference_acoustic_camera_advantage_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0907 [+0.0857, +0.0964] | 0.0958, 0.0050 | 2/2 |
| S_turbidity_prior_only_clean | secondary | -0.0011 [-0.0011, -0.0011] | 0.1218, 0.1229 | 1/2 |
| S_turbidity_prior_only_high | secondary | +0.1286 [+0.1286, +0.1286] | 0.2515, 0.1229 | 1/2 |
| S_degradation_prior_only_clean | secondary | -0.0012 [-0.0012, -0.0012] | 0.1163, 0.1175 | 1/2 |
| S_degradation_prior_only_degraded | secondary | +0.0035 [+0.0035, +0.0035] | 0.1210, 0.1175 | 1/2 |
| S_reference_optical_prior_only_library_perfect | secondary, PRIVILEGED reference, within one modality only | -0.0365 [-0.0365, -0.0365] | 0.1229, 0.1594 | 1/2 |
| S_reference_optical_prior_only_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.1229 [+0.1229, +0.1229] | 0.1229, 0.0000 | 1/2 |
| S_reference_acoustic_prior_only_library_perfect | secondary, PRIVILEGED reference, within one modality only | -0.0092 [-0.0092, -0.0092] | 0.1175, 0.1267 | 1/2 |
| S_reference_acoustic_prior_only_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0832 [+0.0832, +0.0832] | 0.1175, 0.0343 | 1/2 |
| S_range_near | secondary | +0.0141 [+0.0141, +0.0141] | 0.0162, 0.0021 | 1/2 |
| S_range_mid | secondary | +0.0116 [+0.0094, +0.0175] | 0.0116, 0.0000 | 2/2 |
| S_range_far | secondary | +0.0200 [+0.0000, +0.0200] | 0.0200, 0.0000 | 2/2 |
| S_range_far_minus_near | secondary | +0.0059 [-0.0141, +0.0059] | 0.0200, 0.0000, 0.0162, 0.0021 | 1/2 |

## Brier by region, modality, system and condition (ratio of sums)

### new_information

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.3389 | low: 0.3393 | high: 0.3369 |
| optical | hybrid_broad | clean: 0.1022 | low: 0.1108 | high: 0.0992 |
| optical | arbiter | clean: 0.0698 | low: 0.0718 | high: 0.0950 |
| optical | library_perfect (PRIV.) | clean: 0.0804 | low: 0.0804 | high: 0.0804 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0001 |
| acoustic | network | clean: 0.0711 | standard: 0.0651 | degraded: 0.0653 |
| acoustic | hybrid_broad | clean: 0.0009 | standard: 0.0034 | degraded: 0.0031 |
| acoustic | arbiter | clean: 0.0027 | standard: 0.0037 | degraded: 0.0037 |
| acoustic | library_perfect (PRIV.) | clean: 0.0003 | standard: 0.0019 | degraded: 0.0019 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### sensing_vs_camera_memory

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.3490 | low: 0.3511 | high: 0.3657 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0000 | high: 0.0067 |
| optical | arbiter | clean: 0.0000 | low: 0.0000 | high: 0.0067 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.0672 | standard: 0.0559 | degraded: 0.0654 |
| acoustic | hybrid_broad | clean: 0.0053 | standard: 0.0044 | degraded: 0.0031 |
| acoustic | arbiter | clean: 0.0057 | standard: 0.0045 | degraded: 0.0033 |
| acoustic | library_perfect (PRIV.) | clean: 0.0001 | standard: 0.0011 | degraded: 0.0011 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### camera_advantage

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0481 | low: 0.0504 | high: 0.0796 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0001 | high: 0.0175 |
| optical | arbiter | clean: 0.0001 | low: 0.0002 | high: 0.0163 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0001 | high: 0.0175 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.2695 | standard: 0.2721 | degraded: 0.2686 |
| acoustic | hybrid_broad | clean: 0.1292 | standard: 0.1288 | degraded: 0.1355 |
| acoustic | arbiter | clean: 0.0994 | standard: 0.0958 | degraded: 0.1295 |
| acoustic | library_perfect (PRIV.) | clean: 0.0997 | standard: 0.0997 | degraded: 0.0997 |
| acoustic | family_oracle (PRIV.) | clean: 0.0050 | standard: 0.0050 | degraded: 0.0050 |

### prior_only

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.3039 | low: 0.3067 | high: 0.3087 |
| optical | hybrid_broad | clean: 0.1598 | low: 0.1624 | high: 0.2065 |
| optical | arbiter | clean: 0.1218 | low: 0.1229 | high: 0.2515 |
| optical | library_perfect (PRIV.) | clean: 0.1601 | low: 0.1594 | high: 0.1600 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0011 |
| acoustic | network | clean: 0.2045 | standard: 0.2071 | degraded: 0.2078 |
| acoustic | hybrid_broad | clean: 0.1825 | standard: 0.1735 | degraded: 0.1805 |
| acoustic | arbiter | clean: 0.1163 | standard: 0.1175 | degraded: 0.1210 |
| acoustic | library_perfect (PRIV.) | clean: 0.1267 | standard: 0.1267 | degraded: 0.1267 |
| acoustic | family_oracle (PRIV.) | clean: 0.0343 | standard: 0.0343 | degraded: 0.0343 |

### both_now

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0602 | low: 0.0597 | high: 0.0581 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0000 | high: 0.0118 |
| optical | arbiter | clean: 0.0001 | low: 0.0002 | high: 0.0122 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0118 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.1098 | standard: 0.1066 | degraded: 0.1166 |
| acoustic | hybrid_broad | clean: 0.0037 | standard: 0.0066 | degraded: 0.0060 |
| acoustic | arbiter | clean: 0.0053 | standard: 0.0074 | degraded: 0.0073 |
| acoustic | library_perfect (PRIV.) | clean: 0.0005 | standard: 0.0019 | degraded: 0.0026 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### camera_memory

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.3127 | low: 0.3144 | high: 0.3156 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0000 | high: 0.0201 |
| optical | arbiter | clean: 0.0000 | low: 0.0000 | high: 0.0201 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.1701 | standard: 0.1650 | degraded: 0.1649 |
| acoustic | hybrid_broad | clean: 0.1110 | standard: 0.1099 | degraded: 0.1172 |
| acoustic | arbiter | clean: 0.1012 | standard: 0.0941 | degraded: 0.1409 |
| acoustic | library_perfect (PRIV.) | clean: 0.0378 | standard: 0.0378 | degraded: 0.0378 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### box

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0921 | low: 0.0933 | high: 0.1084 |
| optical | hybrid_broad | clean: 0.0164 | low: 0.0172 | high: 0.0325 |
| optical | arbiter | clean: 0.0121 | low: 0.0124 | high: 0.0344 |
| optical | library_perfect (PRIV.) | clean: 0.0150 | low: 0.0150 | high: 0.0281 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0001 |
| acoustic | network | clean: 0.1978 | standard: 0.1978 | degraded: 0.1993 |
| acoustic | hybrid_broad | clean: 0.0820 | standard: 0.0823 | degraded: 0.0861 |
| acoustic | arbiter | clean: 0.0627 | standard: 0.0615 | degraded: 0.0800 |
| acoustic | library_perfect (PRIV.) | clean: 0.0612 | standard: 0.0617 | degraded: 0.0620 |
| acoustic | family_oracle (PRIV.) | clean: 0.0048 | standard: 0.0048 | degraded: 0.0048 |

### both_now_object_near

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0919 | low: 0.0948 | high: 0.1249 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0002 | high: 0.0770 |
| optical | arbiter | clean: 0.0019 | low: 0.0021 | high: 0.0746 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0002 | high: 0.0770 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0003 |
| acoustic | network | clean: 0.0598 | standard: 0.0659 | degraded: 0.0649 |
| acoustic | hybrid_broad | clean: 0.0023 | standard: 0.0121 | degraded: 0.0121 |
| acoustic | arbiter | clean: 0.0071 | standard: 0.0162 | degraded: 0.0204 |
| acoustic | library_perfect (PRIV.) | clean: 0.0014 | standard: 0.0078 | degraded: 0.0072 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### both_now_object_mid

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0754 | low: 0.0793 | high: 0.1316 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0000 | high: 0.0537 |
| optical | arbiter | clean: 0.0000 | low: 0.0000 | high: 0.0467 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0537 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.0808 | standard: 0.0835 | degraded: 0.0820 |
| acoustic | hybrid_broad | clean: 0.0033 | standard: 0.0165 | degraded: 0.0198 |
| acoustic | arbiter | clean: 0.0073 | standard: 0.0116 | degraded: 0.0264 |
| acoustic | library_perfect (PRIV.) | clean: 0.0021 | standard: 0.0158 | degraded: 0.0150 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### both_now_object_far

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0678 | low: 0.0747 | high: 0.1142 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0000 | high: 0.0657 |
| optical | arbiter | clean: 0.0000 | low: 0.0000 | high: 0.0579 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0657 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.0660 | standard: 0.0753 | degraded: 0.0712 |
| acoustic | hybrid_broad | clean: 0.0063 | standard: 0.0230 | degraded: 0.0618 |
| acoustic | arbiter | clean: 0.0052 | standard: 0.0200 | degraded: 0.0749 |
| acoustic | library_perfect (PRIV.) | clean: 0.0063 | standard: 0.0146 | degraded: 0.0150 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

## Region shares (of all pixels inside the dilated box)

| region | share | scenes with pixels | empty-scene share |
|---|---|---|---|
| new_information | 0.0641 | 1 | 0.500 |
| new_information_object | 0.0042 | 1 | 0.500 |
| new_information_free | 0.0599 | 1 | 0.500 |
| sensing_vs_camera_memory | 0.0108 | 1 | 0.500 |
| sensing_vs_camera_memory_object | 0.0004 | 1 | 0.500 |
| sensing_vs_camera_memory_free | 0.0104 | 1 | 0.500 |
| camera_advantage | 0.5296 | 2 | 0.000 |
| camera_advantage_object | 0.2841 | 2 | 0.000 |
| camera_advantage_free | 0.2455 | 2 | 0.000 |
| prior_only | 0.0618 | 1 | 0.500 |
| prior_only_object | 0.0305 | 1 | 0.500 |
| prior_only_free | 0.0312 | 1 | 0.500 |
| both_now | 0.3249 | 2 | 0.000 |
| both_now_object | 0.0371 | 2 | 0.000 |
| both_now_free | 0.2878 | 2 | 0.000 |
| camera_memory | 0.0089 | 1 | 0.500 |
| camera_memory_object | 0.0043 | 1 | 0.500 |
| camera_memory_free | 0.0046 | 1 | 0.500 |
| box | 1.0000 | 2 | 0.000 |
| box_object | 0.3606 | 2 | 0.000 |
| box_free | 0.6394 | 2 | 0.000 |
| both_now_object_near | 0.0136 | 1 | 0.500 |
| both_now_object_mid | 0.0114 | 2 | 0.000 |
| both_now_object_far | 0.0121 | 2 | 0.000 |

Figures: examples.png, condition_grid.png, region_brier.png.
