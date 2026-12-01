# Stage 8.5 report (test)

Scenes: 144; device mps; protected files verified: 2343.

## Primary contrasts (acoustic - optical arbiter, nominal pair optical low, acoustic standard; ratio-of-sums Brier, scene bootstrap 95% intervals)

- **P1_new_information**: **acoustic better**, -0.0804 [-0.0874, -0.0717] (acoustic 0.0057, optical 0.0860; scenes with pixels 99/144)
- **P2_sensing_vs_camera_memory**: **acoustic better**, -0.0050 [-0.0108, -0.0000] (acoustic 0.0070, optical 0.0120; scenes with pixels 104/144)
- **P3_camera_advantage**: **optical better**, +0.1048 [+0.1019, +0.1076] (acoustic 0.1050, optical 0.0002; scenes with pixels 144/144)
- **P4_prior_only**: **acoustic better**, -0.1008 [-0.1342, -0.0649] (acoustic 0.1095, optical 0.2103; scenes with pixels 94/144)

Wording rule (frozen): No overall verdict on which modality is better is drawn. Every claim names its region, pixel class, condition pair and system pair. The interaction of the two conditions is identically zero by construction (each modality's score depends only on its own condition, with no fusion), so the roadmap's C4 is reported as each modality's own-condition effect. Distances to the privileged references are read within one modality only: the optical oracle scores the noisy frames, the acoustic oracle the first-hit outcomes, so the two are not commensurable.

No correction for multiplicity is applied. (PRIV.) marks privileged references.

## All contrasts

| id | role | estimate [95%] | terms | scenes with pixels |
|---|---|---|---|---|
| P1_new_information | primary | -0.0804 [-0.0874, -0.0717] | 0.0057, 0.0860 | 99/144 |
| P2_sensing_vs_camera_memory | primary | -0.0050 [-0.0108, -0.0000] | 0.0070, 0.0120 | 104/144 |
| P3_camera_advantage | primary | +0.1048 [+0.1019, +0.1076] | 0.1050, 0.0002 | 144/144 |
| P4_prior_only | primary | -0.1008 [-0.1342, -0.0649] | 0.1095, 0.2103 | 94/144 |
| S_hybrid_broad_new_information | secondary | -0.0942 [-0.1000, -0.0872] | 0.0046, 0.0988 | 99/144 |
| S_hybrid_broad_sensing_vs_camera_memory | secondary | -0.0044 [-0.0096, +0.0004] | 0.0062, 0.0106 | 104/144 |
| S_hybrid_broad_camera_advantage | secondary | +0.1465 [+0.1413, +0.1517] | 0.1466, 0.0001 | 144/144 |
| S_hybrid_broad_prior_only | secondary | -0.1170 [-0.1495, -0.0813] | 0.1559, 0.2729 | 94/144 |
| S_network_new_information | secondary | -0.1383 [-0.1646, -0.1140] | 0.1062, 0.2445 | 99/144 |
| S_network_sensing_vs_camera_memory | secondary | -0.1580 [-0.1769, -0.1378] | 0.1039, 0.2619 | 104/144 |
| S_network_camera_advantage | secondary | +0.1982 [+0.1951, +0.2015] | 0.2461, 0.0479 | 144/144 |
| S_network_prior_only | secondary | -0.0586 [-0.0775, -0.0411] | 0.2393, 0.2979 | 94/144 |
| S_grid_new_information_clean_clean | secondary | -0.0813 [-0.0884, -0.0726] | 0.0043, 0.0855 | 99/144 |
| S_grid_new_information_clean_standard | secondary | -0.0798 [-0.0870, -0.0710] | 0.0057, 0.0855 | 99/144 |
| S_grid_new_information_clean_degraded | secondary | -0.0793 [-0.0864, -0.0707] | 0.0062, 0.0855 | 99/144 |
| S_grid_new_information_low_clean | secondary | -0.0818 [-0.0889, -0.0730] | 0.0043, 0.0860 | 99/144 |
| S_grid_new_information_low_degraded | secondary | -0.0798 [-0.0869, -0.0712] | 0.0062, 0.0860 | 99/144 |
| S_grid_new_information_high_clean | secondary | -0.0920 [-0.0992, -0.0833] | 0.0043, 0.0962 | 99/144 |
| S_grid_new_information_high_standard | secondary | -0.0906 [-0.0978, -0.0819] | 0.0057, 0.0962 | 99/144 |
| S_grid_new_information_high_degraded | secondary | -0.0901 [-0.0972, -0.0816] | 0.0062, 0.0962 | 99/144 |
| S_new_information_object | secondary | -0.4051 [-0.4737, -0.3343] | 0.0162, 0.4213 | 85/144 |
| S_new_information_free | secondary | -0.0440 [-0.0524, -0.0352] | 0.0045, 0.0485 | 99/144 |
| S_grid_sensing_vs_camera_memory_clean_clean | secondary | -0.0070 [-0.0127, -0.0020] | 0.0050, 0.0120 | 104/144 |
| S_grid_sensing_vs_camera_memory_clean_standard | secondary | -0.0050 [-0.0107, -0.0000] | 0.0070, 0.0120 | 104/144 |
| S_grid_sensing_vs_camera_memory_clean_degraded | secondary | -0.0038 [-0.0093, +0.0013] | 0.0083, 0.0120 | 104/144 |
| S_grid_sensing_vs_camera_memory_low_clean | secondary | -0.0071 [-0.0127, -0.0020] | 0.0050, 0.0120 | 104/144 |
| S_grid_sensing_vs_camera_memory_low_degraded | secondary | -0.0038 [-0.0093, +0.0014] | 0.0083, 0.0120 | 104/144 |
| S_grid_sensing_vs_camera_memory_high_clean | secondary | -0.0754 [-0.0844, -0.0652] | 0.0050, 0.0803 | 104/144 |
| S_grid_sensing_vs_camera_memory_high_standard | secondary | -0.0733 [-0.0823, -0.0634] | 0.0070, 0.0803 | 104/144 |
| S_grid_sensing_vs_camera_memory_high_degraded | secondary | -0.0721 [-0.0808, -0.0623] | 0.0083, 0.0803 | 104/144 |
| S_sensing_vs_camera_memory_object | secondary | -0.0372 [-0.0725, -0.0079] | 0.0207, 0.0580 | 95/144 |
| S_sensing_vs_camera_memory_free | secondary | -0.0011 [-0.0058, +0.0029] | 0.0053, 0.0064 | 104/144 |
| S_grid_camera_advantage_clean_clean | secondary | +0.1030 [+0.1005, +0.1055] | 0.1032, 0.0001 | 144/144 |
| S_grid_camera_advantage_clean_standard | secondary | +0.1049 [+0.1020, +0.1077] | 0.1050, 0.0001 | 144/144 |
| S_grid_camera_advantage_clean_degraded | secondary | +0.1169 [+0.1132, +0.1210] | 0.1170, 0.0001 | 144/144 |
| S_grid_camera_advantage_low_clean | secondary | +0.1029 [+0.1004, +0.1054] | 0.1032, 0.0002 | 144/144 |
| S_grid_camera_advantage_low_degraded | secondary | +0.1168 [+0.1131, +0.1209] | 0.1170, 0.0002 | 144/144 |
| S_grid_camera_advantage_high_clean | secondary | +0.0863 [+0.0837, +0.0889] | 0.1032, 0.0169 | 144/144 |
| S_grid_camera_advantage_high_standard | secondary | +0.0881 [+0.0851, +0.0911] | 0.1050, 0.0169 | 144/144 |
| S_grid_camera_advantage_high_degraded | secondary | +0.1001 [+0.0966, +0.1039] | 0.1170, 0.0169 | 144/144 |
| S_camera_advantage_object | secondary | +0.1133 [+0.1072, +0.1196] | 0.1134, 0.0001 | 143/144 |
| S_camera_advantage_free | secondary | +0.0948 [+0.0919, +0.0978] | 0.0951, 0.0003 | 144/144 |
| S_grid_prior_only_clean_clean | secondary | -0.1018 [-0.1343, -0.0664] | 0.1073, 0.2091 | 94/144 |
| S_grid_prior_only_clean_standard | secondary | -0.0996 [-0.1324, -0.0643] | 0.1095, 0.2091 | 94/144 |
| S_grid_prior_only_clean_degraded | secondary | -0.0892 [-0.1241, -0.0523] | 0.1199, 0.2091 | 94/144 |
| S_grid_prior_only_low_clean | secondary | -0.1030 [-0.1361, -0.0670] | 0.1073, 0.2103 | 94/144 |
| S_grid_prior_only_low_degraded | secondary | -0.0904 [-0.1259, -0.0528] | 0.1199, 0.2103 | 94/144 |
| S_grid_prior_only_high_clean | secondary | -0.1678 [-0.1929, -0.1400] | 0.1073, 0.2751 | 94/144 |
| S_grid_prior_only_high_standard | secondary | -0.1656 [-0.1908, -0.1380] | 0.1095, 0.2751 | 94/144 |
| S_grid_prior_only_high_degraded | secondary | -0.1552 [-0.1820, -0.1265] | 0.1199, 0.2751 | 94/144 |
| S_prior_only_object | secondary | -0.1956 [-0.2652, -0.1234] | 0.1180, 0.3137 | 84/144 |
| S_prior_only_free | secondary | +0.0202 [+0.0039, +0.0349] | 0.0986, 0.0783 | 94/144 |
| S_grid_both_now_clean_clean | secondary | +0.0044 [+0.0040, +0.0048] | 0.0045, 0.0001 | 144/144 |
| S_grid_both_now_clean_standard | secondary | +0.0060 [+0.0056, +0.0065] | 0.0061, 0.0001 | 144/144 |
| S_grid_both_now_clean_degraded | secondary | +0.0070 [+0.0064, +0.0076] | 0.0071, 0.0001 | 144/144 |
| S_grid_both_now_low_clean | secondary | +0.0044 [+0.0040, +0.0048] | 0.0045, 0.0001 | 144/144 |
| S_grid_both_now_low_standard | secondary | +0.0060 [+0.0056, +0.0064] | 0.0061, 0.0001 | 144/144 |
| S_grid_both_now_low_degraded | secondary | +0.0069 [+0.0064, +0.0075] | 0.0071, 0.0001 | 144/144 |
| S_grid_both_now_high_clean | secondary | -0.0080 [-0.0092, -0.0070] | 0.0045, 0.0125 | 144/144 |
| S_grid_both_now_high_standard | secondary | -0.0064 [-0.0076, -0.0054] | 0.0061, 0.0125 | 144/144 |
| S_grid_both_now_high_degraded | secondary | -0.0055 [-0.0066, -0.0044] | 0.0071, 0.0125 | 144/144 |
| S_both_now_object | secondary | +0.0176 [+0.0156, +0.0200] | 0.0183, 0.0008 | 143/144 |
| S_both_now_free | secondary | +0.0046 [+0.0043, +0.0050] | 0.0047, 0.0001 | 144/144 |
| S_grid_camera_memory_clean_clean | secondary | +0.0854 [+0.0694, +0.0983] | 0.1039, 0.0184 | 102/144 |
| S_grid_camera_memory_clean_standard | secondary | +0.0886 [+0.0721, +0.1026] | 0.1070, 0.0184 | 102/144 |
| S_grid_camera_memory_clean_degraded | secondary | +0.1040 [+0.0880, +0.1172] | 0.1224, 0.0184 | 102/144 |
| S_grid_camera_memory_low_clean | secondary | +0.0854 [+0.0694, +0.0983] | 0.1039, 0.0184 | 102/144 |
| S_grid_camera_memory_low_standard | secondary | +0.0886 [+0.0721, +0.1026] | 0.1070, 0.0184 | 102/144 |
| S_grid_camera_memory_low_degraded | secondary | +0.1040 [+0.0880, +0.1172] | 0.1224, 0.0184 | 102/144 |
| S_grid_camera_memory_high_clean | secondary | -0.0889 [-0.1235, -0.0567] | 0.1039, 0.1928 | 102/144 |
| S_grid_camera_memory_high_standard | secondary | -0.0858 [-0.1214, -0.0529] | 0.1070, 0.1928 | 102/144 |
| S_grid_camera_memory_high_degraded | secondary | -0.0704 [-0.1046, -0.0379] | 0.1224, 0.1928 | 102/144 |
| S_camera_memory_object | secondary | +0.0877 [+0.0570, +0.1143] | 0.1153, 0.0276 | 95/144 |
| S_camera_memory_free | secondary | +0.0897 [+0.0802, +0.0996] | 0.0968, 0.0071 | 102/144 |
| S_grid_box_clean_clean | secondary | +0.0372 [+0.0281, +0.0450] | 0.0635, 0.0263 | 144/144 |
| S_grid_box_clean_standard | secondary | +0.0391 [+0.0300, +0.0470] | 0.0653, 0.0263 | 144/144 |
| S_grid_box_clean_degraded | secondary | +0.0467 [+0.0374, +0.0551] | 0.0729, 0.0263 | 144/144 |
| S_grid_box_low_clean | secondary | +0.0370 [+0.0279, +0.0449] | 0.0635, 0.0265 | 144/144 |
| S_grid_box_low_standard | secondary | +0.0389 [+0.0298, +0.0468] | 0.0653, 0.0265 | 144/144 |
| S_grid_box_low_degraded | secondary | +0.0465 [+0.0372, +0.0550] | 0.0729, 0.0265 | 144/144 |
| S_grid_box_high_clean | secondary | +0.0050 [-0.0061, +0.0151] | 0.0635, 0.0584 | 144/144 |
| S_grid_box_high_standard | secondary | +0.0069 [-0.0043, +0.0171] | 0.0653, 0.0584 | 144/144 |
| S_grid_box_high_degraded | secondary | +0.0145 [+0.0035, +0.0247] | 0.0729, 0.0584 | 144/144 |
| S_box_object | secondary | +0.0488 [+0.0256, +0.0684] | 0.1030, 0.0543 | 144/144 |
| S_box_free | secondary | +0.0332 [+0.0299, +0.0360] | 0.0436, 0.0104 | 144/144 |
| S_turbidity_new_information_clean | secondary | -0.0005 [-0.0008, -0.0002] | 0.0855, 0.0860 | 99/144 |
| S_turbidity_new_information_high | secondary | +0.0102 [+0.0062, +0.0148] | 0.0962, 0.0860 | 99/144 |
| S_degradation_new_information_clean | secondary | -0.0014 [-0.0018, -0.0010] | 0.0043, 0.0057 | 99/144 |
| S_degradation_new_information_degraded | secondary | +0.0005 [-0.0001, +0.0011] | 0.0062, 0.0057 | 99/144 |
| S_reference_optical_new_information_library_perfect | secondary, PRIVILEGED reference, within one modality only | -0.0026 [-0.0066, +0.0014] | 0.0860, 0.0886 | 99/144 |
| S_reference_optical_new_information_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0599 [+0.0492, +0.0705] | 0.0860, 0.0261 | 99/144 |
| S_reference_acoustic_new_information_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0043 [+0.0035, +0.0051] | 0.0057, 0.0014 | 99/144 |
| S_reference_acoustic_new_information_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0057 [+0.0048, +0.0066] | 0.0057, 0.0000 | 99/144 |
| S_turbidity_sensing_vs_camera_memory_clean | secondary | -0.0000 [-0.0001, +0.0000] | 0.0120, 0.0120 | 104/144 |
| S_turbidity_sensing_vs_camera_memory_high | secondary | +0.0683 [+0.0585, +0.0773] | 0.0803, 0.0120 | 104/144 |
| S_degradation_sensing_vs_camera_memory_clean | secondary | -0.0020 [-0.0026, -0.0014] | 0.0050, 0.0070 | 104/144 |
| S_degradation_sensing_vs_camera_memory_degraded | secondary | +0.0013 [+0.0004, +0.0022] | 0.0083, 0.0070 | 104/144 |
| S_reference_optical_sensing_vs_camera_memory_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0120 [+0.0073, +0.0175] | 0.0120, 0.0000 | 104/144 |
| S_reference_optical_sensing_vs_camera_memory_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0115 [+0.0070, +0.0167] | 0.0120, 0.0005 | 104/144 |
| S_reference_acoustic_sensing_vs_camera_memory_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0051 [+0.0042, +0.0061] | 0.0070, 0.0019 | 104/144 |
| S_reference_acoustic_sensing_vs_camera_memory_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0070 [+0.0057, +0.0084] | 0.0070, 0.0000 | 104/144 |
| S_turbidity_camera_advantage_clean | secondary | -0.0001 [-0.0001, -0.0001] | 0.0001, 0.0002 | 144/144 |
| S_turbidity_camera_advantage_high | secondary | +0.0166 [+0.0156, +0.0178] | 0.0169, 0.0002 | 144/144 |
| S_degradation_camera_advantage_clean | secondary | -0.0018 [-0.0029, -0.0008] | 0.1032, 0.1050 | 144/144 |
| S_degradation_camera_advantage_degraded | secondary | +0.0120 [+0.0091, +0.0154] | 0.1170, 0.1050 | 144/144 |
| S_reference_optical_camera_advantage_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0001 [+0.0001, +0.0002] | 0.0002, 0.0001 | 144/144 |
| S_reference_optical_camera_advantage_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0002 [+0.0002, +0.0003] | 0.0002, 0.0000 | 144/144 |
| S_reference_acoustic_camera_advantage_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0014 [-0.0006, +0.0035] | 0.1050, 0.1036 | 144/144 |
| S_reference_acoustic_camera_advantage_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0980 [+0.0962, +0.0997] | 0.1050, 0.0070 | 144/144 |
| S_turbidity_prior_only_clean | secondary | -0.0012 [-0.0020, -0.0004] | 0.2091, 0.2103 | 94/144 |
| S_turbidity_prior_only_high | secondary | +0.0648 [+0.0485, +0.0842] | 0.2751, 0.2103 | 94/144 |
| S_degradation_prior_only_clean | secondary | -0.0022 [-0.0031, -0.0012] | 0.1073, 0.1095 | 94/144 |
| S_degradation_prior_only_degraded | secondary | +0.0104 [+0.0051, +0.0179] | 0.1199, 0.1095 | 94/144 |
| S_reference_optical_prior_only_library_perfect | secondary, PRIVILEGED reference, within one modality only | -0.0254 [-0.0331, -0.0170] | 0.2103, 0.2356 | 94/144 |
| S_reference_optical_prior_only_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.1076 [+0.0949, +0.1226] | 0.2103, 0.1027 | 94/144 |
| S_reference_acoustic_prior_only_library_perfect | secondary, PRIVILEGED reference, within one modality only | -0.0043 [-0.0090, +0.0004] | 0.1095, 0.1138 | 94/144 |
| S_reference_acoustic_prior_only_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0995 [+0.0947, +0.1042] | 0.1095, 0.0100 | 94/144 |
| S_range_near | secondary | +0.0159 [+0.0125, +0.0210] | 0.0165, 0.0006 | 105/144 |
| S_range_mid | secondary | +0.0175 [+0.0158, +0.0192] | 0.0183, 0.0008 | 140/144 |
| S_range_far | secondary | +0.0242 [+0.0202, +0.0285] | 0.0253, 0.0011 | 75/144 |
| S_range_far_minus_near | secondary | +0.0083 [+0.0018, +0.0143] | 0.0253, 0.0011, 0.0165, 0.0006 | 75/144 |

## Brier by region, modality, system and condition (ratio of sums)

### new_information

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.2437 | low: 0.2445 | high: 0.2388 |
| optical | hybrid_broad | clean: 0.0972 | low: 0.0988 | high: 0.1003 |
| optical | arbiter | clean: 0.0855 | low: 0.0860 | high: 0.0962 |
| optical | library_perfect (PRIV.) | clean: 0.0887 | low: 0.0886 | high: 0.0883 |
| optical | family_oracle (PRIV.) | clean: 0.0261 | low: 0.0261 | high: 0.0273 |
| acoustic | network | clean: 0.1052 | standard: 0.1062 | degraded: 0.1096 |
| acoustic | hybrid_broad | clean: 0.0030 | standard: 0.0046 | degraded: 0.0048 |
| acoustic | arbiter | clean: 0.0043 | standard: 0.0057 | degraded: 0.0062 |
| acoustic | library_perfect (PRIV.) | clean: 0.0006 | standard: 0.0014 | degraded: 0.0015 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### sensing_vs_camera_memory

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.2603 | low: 0.2619 | high: 0.2621 |
| optical | hybrid_broad | clean: 0.0106 | low: 0.0106 | high: 0.0774 |
| optical | arbiter | clean: 0.0120 | low: 0.0120 | high: 0.0803 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| optical | family_oracle (PRIV.) | clean: 0.0005 | low: 0.0005 | high: 0.0006 |
| acoustic | network | clean: 0.1033 | standard: 0.1039 | degraded: 0.1092 |
| acoustic | hybrid_broad | clean: 0.0038 | standard: 0.0062 | degraded: 0.0072 |
| acoustic | arbiter | clean: 0.0050 | standard: 0.0070 | degraded: 0.0083 |
| acoustic | library_perfect (PRIV.) | clean: 0.0009 | standard: 0.0019 | degraded: 0.0020 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### camera_advantage

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0449 | low: 0.0479 | high: 0.0788 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0001 | high: 0.0176 |
| optical | arbiter | clean: 0.0001 | low: 0.0002 | high: 0.0169 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0001 | high: 0.0176 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.2431 | standard: 0.2461 | degraded: 0.2424 |
| acoustic | hybrid_broad | clean: 0.1419 | standard: 0.1466 | degraded: 0.1460 |
| acoustic | arbiter | clean: 0.1032 | standard: 0.1050 | degraded: 0.1170 |
| acoustic | library_perfect (PRIV.) | clean: 0.1036 | standard: 0.1036 | degraded: 0.1036 |
| acoustic | family_oracle (PRIV.) | clean: 0.0070 | standard: 0.0070 | degraded: 0.0070 |

### prior_only

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.2959 | low: 0.2979 | high: 0.2995 |
| optical | hybrid_broad | clean: 0.2748 | low: 0.2729 | high: 0.3120 |
| optical | arbiter | clean: 0.2091 | low: 0.2103 | high: 0.2751 |
| optical | library_perfect (PRIV.) | clean: 0.2346 | low: 0.2356 | high: 0.2402 |
| optical | family_oracle (PRIV.) | clean: 0.1027 | low: 0.1027 | high: 0.1071 |
| acoustic | network | clean: 0.2361 | standard: 0.2393 | degraded: 0.2363 |
| acoustic | hybrid_broad | clean: 0.1515 | standard: 0.1559 | degraded: 0.1550 |
| acoustic | arbiter | clean: 0.1073 | standard: 0.1095 | degraded: 0.1199 |
| acoustic | library_perfect (PRIV.) | clean: 0.1138 | standard: 0.1138 | degraded: 0.1138 |
| acoustic | family_oracle (PRIV.) | clean: 0.0100 | standard: 0.0100 | degraded: 0.0100 |

### both_now

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0548 | low: 0.0551 | high: 0.0562 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0000 | high: 0.0121 |
| optical | arbiter | clean: 0.0001 | low: 0.0001 | high: 0.0125 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0121 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.1041 | standard: 0.1041 | degraded: 0.1084 |
| acoustic | hybrid_broad | clean: 0.0031 | standard: 0.0051 | degraded: 0.0058 |
| acoustic | arbiter | clean: 0.0045 | standard: 0.0061 | degraded: 0.0071 |
| acoustic | library_perfect (PRIV.) | clean: 0.0008 | standard: 0.0016 | degraded: 0.0017 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### camera_memory

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.2582 | low: 0.2591 | high: 0.2589 |
| optical | hybrid_broad | clean: 0.0183 | low: 0.0183 | high: 0.1917 |
| optical | arbiter | clean: 0.0184 | low: 0.0184 | high: 0.1928 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| optical | family_oracle (PRIV.) | clean: 0.0003 | low: 0.0003 | high: 0.0003 |
| acoustic | network | clean: 0.2441 | standard: 0.2471 | degraded: 0.2437 |
| acoustic | hybrid_broad | clean: 0.1448 | standard: 0.1522 | degraded: 0.1525 |
| acoustic | arbiter | clean: 0.1039 | standard: 0.1070 | degraded: 0.1224 |
| acoustic | library_perfect (PRIV.) | clean: 0.1021 | standard: 0.1021 | degraded: 0.1021 |
| acoustic | family_oracle (PRIV.) | clean: 0.0064 | standard: 0.0064 | degraded: 0.0064 |

### box

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.1076 | low: 0.1094 | high: 0.1229 |
| optical | hybrid_broad | clean: 0.0328 | low: 0.0328 | high: 0.0620 |
| optical | arbiter | clean: 0.0263 | low: 0.0265 | high: 0.0584 |
| optical | library_perfect (PRIV.) | clean: 0.0270 | low: 0.0271 | high: 0.0386 |
| optical | family_oracle (PRIV.) | clean: 0.0109 | low: 0.0109 | high: 0.0114 |
| acoustic | network | clean: 0.1862 | standard: 0.1881 | degraded: 0.1877 |
| acoustic | hybrid_broad | clean: 0.0865 | standard: 0.0902 | degraded: 0.0902 |
| acoustic | arbiter | clean: 0.0635 | standard: 0.0653 | degraded: 0.0729 |
| acoustic | library_perfect (PRIV.) | clean: 0.0624 | standard: 0.0628 | degraded: 0.0628 |
| acoustic | family_oracle (PRIV.) | clean: 0.0044 | standard: 0.0044 | degraded: 0.0044 |

### both_now_object_near

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0610 | low: 0.0678 | high: 0.1223 |
| optical | hybrid_broad | clean: 0.0001 | low: 0.0001 | high: 0.0685 |
| optical | arbiter | clean: 0.0005 | low: 0.0006 | high: 0.0627 |
| optical | library_perfect (PRIV.) | clean: 0.0001 | low: 0.0001 | high: 0.0685 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0001 |
| acoustic | network | clean: 0.0445 | standard: 0.0502 | degraded: 0.0477 |
| acoustic | hybrid_broad | clean: 0.0128 | standard: 0.0170 | degraded: 0.0202 |
| acoustic | arbiter | clean: 0.0118 | standard: 0.0165 | degraded: 0.0220 |
| acoustic | library_perfect (PRIV.) | clean: 0.0115 | standard: 0.0145 | degraded: 0.0125 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### both_now_object_mid

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0742 | low: 0.0842 | high: 0.1388 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0001 | high: 0.0814 |
| optical | arbiter | clean: 0.0006 | low: 0.0008 | high: 0.0759 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0001 | high: 0.0814 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0002 |
| acoustic | network | clean: 0.0683 | standard: 0.0788 | degraded: 0.0773 |
| acoustic | hybrid_broad | clean: 0.0054 | standard: 0.0155 | degraded: 0.0311 |
| acoustic | arbiter | clean: 0.0092 | standard: 0.0183 | degraded: 0.0412 |
| acoustic | library_perfect (PRIV.) | clean: 0.0034 | standard: 0.0118 | degraded: 0.0118 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### both_now_object_far

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0795 | low: 0.0917 | high: 0.1431 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0002 | high: 0.0976 |
| optical | arbiter | clean: 0.0008 | low: 0.0011 | high: 0.0870 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0002 | high: 0.0976 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0004 |
| acoustic | network | clean: 0.0796 | standard: 0.0911 | degraded: 0.0913 |
| acoustic | hybrid_broad | clean: 0.0067 | standard: 0.0250 | degraded: 0.0662 |
| acoustic | arbiter | clean: 0.0092 | standard: 0.0253 | degraded: 0.0829 |
| acoustic | library_perfect (PRIV.) | clean: 0.0044 | standard: 0.0201 | degraded: 0.0246 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

## Region shares (of all pixels inside the dilated box)

| region | share | scenes with pixels | empty-scene share |
|---|---|---|---|
| new_information | 0.0678 | 99 | 0.312 |
| new_information_object | 0.0068 | 85 | 0.410 |
| new_information_free | 0.0610 | 99 | 0.312 |
| sensing_vs_camera_memory | 0.0450 | 104 | 0.278 |
| sensing_vs_camera_memory_object | 0.0049 | 95 | 0.340 |
| sensing_vs_camera_memory_free | 0.0401 | 104 | 0.278 |
| camera_advantage | 0.4380 | 144 | 0.000 |
| camera_advantage_object | 0.2359 | 143 | 0.007 |
| camera_advantage_free | 0.2022 | 144 | 0.000 |
| prior_only | 0.0878 | 94 | 0.347 |
| prior_only_object | 0.0492 | 84 | 0.417 |
| prior_only_free | 0.0386 | 94 | 0.347 |
| both_now | 0.2928 | 144 | 0.000 |
| both_now_object | 0.0314 | 143 | 0.007 |
| both_now_free | 0.2614 | 144 | 0.000 |
| camera_memory | 0.0663 | 102 | 0.292 |
| camera_memory_object | 0.0367 | 95 | 0.340 |
| camera_memory_free | 0.0296 | 102 | 0.292 |
| box | 1.0000 | 144 | 0.000 |
| box_object | 0.3654 | 144 | 0.000 |
| box_free | 0.6346 | 144 | 0.000 |
| both_now_object_near | 0.0135 | 105 | 0.271 |
| both_now_object_mid | 0.0144 | 140 | 0.028 |
| both_now_object_far | 0.0034 | 75 | 0.479 |

Figures: examples.png, condition_grid.png, region_brier.png.
