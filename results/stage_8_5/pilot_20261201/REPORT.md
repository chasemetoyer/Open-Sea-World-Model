# Stage 8.5 report (pilot)

Scenes: 24; device mps; protected files verified: 2343.

## Primary contrasts (acoustic - optical arbiter, nominal pair optical low, acoustic standard; ratio-of-sums Brier, scene bootstrap 95% intervals)

- **P1_new_information**: **acoustic better**, -0.0673 [-0.0834, -0.0452] (acoustic 0.0062, optical 0.0735; scenes with pixels 13/24)
- **P2_sensing_vs_camera_memory**: **inconclusive**, -0.0092 [-0.0248, +0.0017] (acoustic 0.0048, optical 0.0140; scenes with pixels 18/24)
- **P3_camera_advantage**: **optical better**, +0.1059 [+0.0992, +0.1132] (acoustic 0.1061, optical 0.0002; scenes with pixels 24/24)
- **P4_prior_only**: **inconclusive**, -0.0553 [-0.1139, +0.0088] (acoustic 0.1055, optical 0.1608; scenes with pixels 11/24)

Wording rule (frozen): No overall verdict on which modality is better is drawn. Every claim names its region, pixel class, condition pair and system pair. The interaction of the two conditions is identically zero by construction (each modality's score depends only on its own condition, with no fusion), so the roadmap's C4 is reported as each modality's own-condition effect. Distances to the privileged references are read within one modality only: the optical oracle scores the noisy frames, the acoustic oracle the first-hit outcomes, so the two are not commensurable.

No correction for multiplicity is applied. (PRIV.) marks privileged references.

## All contrasts

| id | role | estimate [95%] | terms | scenes with pixels |
|---|---|---|---|---|
| P1_new_information | primary | -0.0673 [-0.0834, -0.0452] | 0.0062, 0.0735 | 13/24 |
| P2_sensing_vs_camera_memory | primary | -0.0092 [-0.0248, +0.0017] | 0.0048, 0.0140 | 18/24 |
| P3_camera_advantage | primary | +0.1059 [+0.0992, +0.1132] | 0.1061, 0.0002 | 24/24 |
| P4_prior_only | primary | -0.0553 [-0.1139, +0.0088] | 0.1055, 0.1608 | 11/24 |
| S_hybrid_broad_new_information | secondary | -0.0829 [-0.1073, -0.0585] | 0.0051, 0.0880 | 13/24 |
| S_hybrid_broad_sensing_vs_camera_memory | secondary | -0.0095 [-0.0249, +0.0010] | 0.0044, 0.0139 | 18/24 |
| S_hybrid_broad_camera_advantage | secondary | +0.1521 [+0.1402, +0.1661] | 0.1522, 0.0001 | 24/24 |
| S_hybrid_broad_prior_only | secondary | -0.0655 [-0.1129, -0.0018] | 0.1630, 0.2285 | 11/24 |
| S_network_new_information | secondary | -0.1898 [-0.2391, -0.1263] | 0.1168, 0.3067 | 13/24 |
| S_network_sensing_vs_camera_memory | secondary | -0.1677 [-0.2138, -0.1188] | 0.0952, 0.2628 | 18/24 |
| S_network_camera_advantage | secondary | +0.1994 [+0.1919, +0.2081] | 0.2492, 0.0499 | 24/24 |
| S_network_prior_only | secondary | -0.0610 [-0.0925, -0.0334] | 0.2479, 0.3089 | 11/24 |
| S_grid_new_information_clean_clean | secondary | -0.0686 [-0.0849, -0.0466] | 0.0040, 0.0727 | 13/24 |
| S_grid_new_information_clean_standard | secondary | -0.0665 [-0.0825, -0.0442] | 0.0062, 0.0727 | 13/24 |
| S_grid_new_information_clean_degraded | secondary | -0.0658 [-0.0819, -0.0431] | 0.0069, 0.0727 | 13/24 |
| S_grid_new_information_low_clean | secondary | -0.0695 [-0.0858, -0.0475] | 0.0040, 0.0735 | 13/24 |
| S_grid_new_information_low_degraded | secondary | -0.0666 [-0.0827, -0.0440] | 0.0069, 0.0735 | 13/24 |
| S_grid_new_information_high_clean | secondary | -0.0817 [-0.0985, -0.0631] | 0.0040, 0.0857 | 13/24 |
| S_grid_new_information_high_standard | secondary | -0.0795 [-0.0963, -0.0612] | 0.0062, 0.0857 | 13/24 |
| S_grid_new_information_high_degraded | secondary | -0.0788 [-0.0955, -0.0603] | 0.0069, 0.0857 | 13/24 |
| S_new_information_object | secondary | -0.3093 [-0.3986, -0.2121] | 0.0215, 0.3308 | 11/24 |
| S_new_information_free | secondary | -0.0442 [-0.0585, -0.0281] | 0.0048, 0.0489 | 13/24 |
| S_grid_sensing_vs_camera_memory_clean_clean | secondary | -0.0106 [-0.0265, +0.0006] | 0.0034, 0.0140 | 18/24 |
| S_grid_sensing_vs_camera_memory_clean_standard | secondary | -0.0092 [-0.0248, +0.0017] | 0.0048, 0.0140 | 18/24 |
| S_grid_sensing_vs_camera_memory_clean_degraded | secondary | -0.0092 [-0.0257, +0.0015] | 0.0048, 0.0140 | 18/24 |
| S_grid_sensing_vs_camera_memory_low_clean | secondary | -0.0106 [-0.0265, +0.0007] | 0.0034, 0.0140 | 18/24 |
| S_grid_sensing_vs_camera_memory_low_degraded | secondary | -0.0092 [-0.0256, +0.0016] | 0.0048, 0.0140 | 18/24 |
| S_grid_sensing_vs_camera_memory_high_clean | secondary | -0.0744 [-0.1038, -0.0482] | 0.0034, 0.0779 | 18/24 |
| S_grid_sensing_vs_camera_memory_high_standard | secondary | -0.0731 [-0.1020, -0.0474] | 0.0048, 0.0779 | 18/24 |
| S_grid_sensing_vs_camera_memory_high_degraded | secondary | -0.0731 [-0.1026, -0.0473] | 0.0048, 0.0779 | 18/24 |
| S_sensing_vs_camera_memory_object | secondary | -0.0346 [-0.1009, +0.0008] | 0.0116, 0.0462 | 14/24 |
| S_sensing_vs_camera_memory_free | secondary | -0.0059 [-0.0204, +0.0034] | 0.0039, 0.0098 | 18/24 |
| S_grid_camera_advantage_clean_clean | secondary | +0.1035 [+0.0970, +0.1107] | 0.1036, 0.0001 | 24/24 |
| S_grid_camera_advantage_clean_standard | secondary | +0.1060 [+0.0993, +0.1133] | 0.1061, 0.0001 | 24/24 |
| S_grid_camera_advantage_clean_degraded | secondary | +0.1143 [+0.1058, +0.1243] | 0.1144, 0.0001 | 24/24 |
| S_grid_camera_advantage_low_clean | secondary | +0.1035 [+0.0970, +0.1106] | 0.1036, 0.0002 | 24/24 |
| S_grid_camera_advantage_low_degraded | secondary | +0.1142 [+0.1057, +0.1243] | 0.1144, 0.0002 | 24/24 |
| S_grid_camera_advantage_high_clean | secondary | +0.0874 [+0.0809, +0.0946] | 0.1036, 0.0162 | 24/24 |
| S_grid_camera_advantage_high_standard | secondary | +0.0899 [+0.0832, +0.0972] | 0.1061, 0.0162 | 24/24 |
| S_grid_camera_advantage_high_degraded | secondary | +0.0982 [+0.0894, +0.1088] | 0.1144, 0.0162 | 24/24 |
| S_camera_advantage_object | secondary | +0.1120 [+0.0971, +0.1288] | 0.1121, 0.0001 | 24/24 |
| S_camera_advantage_free | secondary | +0.0990 [+0.0907, +0.1090] | 0.0992, 0.0003 | 24/24 |
| S_grid_prior_only_clean_clean | secondary | -0.0537 [-0.1115, +0.0094] | 0.1066, 0.1603 | 11/24 |
| S_grid_prior_only_clean_standard | secondary | -0.0549 [-0.1122, +0.0088] | 0.1055, 0.1603 | 11/24 |
| S_grid_prior_only_clean_degraded | secondary | -0.0459 [-0.1043, +0.0170] | 0.1144, 0.1603 | 11/24 |
| S_grid_prior_only_low_clean | secondary | -0.0542 [-0.1124, +0.0091] | 0.1066, 0.1608 | 11/24 |
| S_grid_prior_only_low_degraded | secondary | -0.0463 [-0.1059, +0.0172] | 0.1144, 0.1608 | 11/24 |
| S_grid_prior_only_high_clean | secondary | -0.1101 [-0.1652, -0.0477] | 0.1066, 0.2167 | 11/24 |
| S_grid_prior_only_high_standard | secondary | -0.1113 [-0.1648, -0.0488] | 0.1055, 0.2167 | 11/24 |
| S_grid_prior_only_high_degraded | secondary | -0.1023 [-0.1557, -0.0410] | 0.1144, 0.2167 | 11/24 |
| S_prior_only_object | secondary | -0.1083 [-0.2272, +0.0184] | 0.1210, 0.2294 | 11/24 |
| S_prior_only_free | secondary | +0.0075 [-0.0128, +0.0283] | 0.0870, 0.0795 | 11/24 |
| S_grid_both_now_clean_clean | secondary | +0.0037 [+0.0030, +0.0044] | 0.0038, 0.0000 | 24/24 |
| S_grid_both_now_clean_standard | secondary | +0.0055 [+0.0047, +0.0063] | 0.0056, 0.0000 | 24/24 |
| S_grid_both_now_clean_degraded | secondary | +0.0063 [+0.0052, +0.0074] | 0.0063, 0.0000 | 24/24 |
| S_grid_both_now_low_clean | secondary | +0.0037 [+0.0030, +0.0044] | 0.0038, 0.0001 | 24/24 |
| S_grid_both_now_low_standard | secondary | +0.0055 [+0.0046, +0.0063] | 0.0056, 0.0001 | 24/24 |
| S_grid_both_now_low_degraded | secondary | +0.0063 [+0.0052, +0.0074] | 0.0063, 0.0001 | 24/24 |
| S_grid_both_now_high_clean | secondary | -0.0081 [-0.0101, -0.0064] | 0.0038, 0.0118 | 24/24 |
| S_grid_both_now_high_standard | secondary | -0.0063 [-0.0085, -0.0044] | 0.0056, 0.0118 | 24/24 |
| S_grid_both_now_high_degraded | secondary | -0.0055 [-0.0076, -0.0036] | 0.0063, 0.0118 | 24/24 |
| S_both_now_object | secondary | +0.0144 [+0.0121, +0.0168] | 0.0149, 0.0005 | 24/24 |
| S_both_now_free | secondary | +0.0044 [+0.0036, +0.0051] | 0.0044, 0.0000 | 24/24 |
| S_grid_camera_memory_clean_clean | secondary | +0.0798 [+0.0585, +0.0969] | 0.1004, 0.0206 | 17/24 |
| S_grid_camera_memory_clean_standard | secondary | +0.0807 [+0.0595, +0.0982] | 0.1013, 0.0206 | 17/24 |
| S_grid_camera_memory_clean_degraded | secondary | +0.0893 [+0.0613, +0.1152] | 0.1099, 0.0206 | 17/24 |
| S_grid_camera_memory_low_clean | secondary | +0.0797 [+0.0585, +0.0969] | 0.1004, 0.0206 | 17/24 |
| S_grid_camera_memory_low_standard | secondary | +0.0807 [+0.0595, +0.0982] | 0.1013, 0.0206 | 17/24 |
| S_grid_camera_memory_low_degraded | secondary | +0.0893 [+0.0614, +0.1151] | 0.1099, 0.0206 | 17/24 |
| S_grid_camera_memory_high_clean | secondary | -0.0678 [-0.1000, -0.0222] | 0.1004, 0.1682 | 17/24 |
| S_grid_camera_memory_high_standard | secondary | -0.0669 [-0.0994, -0.0190] | 0.1013, 0.1682 | 17/24 |
| S_grid_camera_memory_high_degraded | secondary | -0.0583 [-0.0932, -0.0138] | 0.1099, 0.1682 | 17/24 |
| S_camera_memory_object | secondary | +0.0617 [+0.0216, +0.1095] | 0.0895, 0.0278 | 14/24 |
| S_camera_memory_free | secondary | +0.1032 [+0.0689, +0.1306] | 0.1153, 0.0121 | 17/24 |
| S_grid_box_clean_clean | secondary | +0.0464 [+0.0339, +0.0565] | 0.0630, 0.0167 | 24/24 |
| S_grid_box_clean_standard | secondary | +0.0483 [+0.0355, +0.0589] | 0.0649, 0.0167 | 24/24 |
| S_grid_box_clean_degraded | secondary | +0.0535 [+0.0400, +0.0647] | 0.0702, 0.0167 | 24/24 |
| S_grid_box_low_clean | secondary | +0.0462 [+0.0337, +0.0564] | 0.0630, 0.0168 | 24/24 |
| S_grid_box_low_standard | secondary | +0.0481 [+0.0353, +0.0588] | 0.0649, 0.0168 | 24/24 |
| S_grid_box_low_degraded | secondary | +0.0534 [+0.0398, +0.0646] | 0.0702, 0.0168 | 24/24 |
| S_grid_box_high_clean | secondary | +0.0217 [+0.0056, +0.0353] | 0.0630, 0.0413 | 24/24 |
| S_grid_box_high_standard | secondary | +0.0236 [+0.0074, +0.0373] | 0.0649, 0.0413 | 24/24 |
| S_grid_box_high_degraded | secondary | +0.0289 [+0.0125, +0.0434] | 0.0702, 0.0413 | 24/24 |
| S_box_object | secondary | +0.0694 [+0.0418, +0.0946] | 0.1000, 0.0305 | 24/24 |
| S_box_free | secondary | +0.0361 [+0.0293, +0.0424] | 0.0451, 0.0091 | 24/24 |
| S_turbidity_new_information_clean | secondary | -0.0008 [-0.0011, -0.0005] | 0.0727, 0.0735 | 13/24 |
| S_turbidity_new_information_high | secondary | +0.0122 [+0.0030, +0.0224] | 0.0857, 0.0735 | 13/24 |
| S_degradation_new_information_clean | secondary | -0.0022 [-0.0032, -0.0009] | 0.0040, 0.0062 | 13/24 |
| S_degradation_new_information_degraded | secondary | +0.0007 [-0.0004, +0.0017] | 0.0069, 0.0062 | 13/24 |
| S_reference_optical_new_information_library_perfect | secondary, PRIVILEGED reference, within one modality only | -0.0075 [-0.0155, -0.0014] | 0.0735, 0.0810 | 13/24 |
| S_reference_optical_new_information_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0640 [+0.0409, +0.0857] | 0.0735, 0.0095 | 13/24 |
| S_reference_acoustic_new_information_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0049 [+0.0027, +0.0072] | 0.0062, 0.0013 | 13/24 |
| S_reference_acoustic_new_information_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0062 [+0.0034, +0.0089] | 0.0062, 0.0000 | 13/24 |
| S_turbidity_sensing_vs_camera_memory_clean | secondary | +0.0000 [-0.0000, +0.0000] | 0.0140, 0.0140 | 18/24 |
| S_turbidity_sensing_vs_camera_memory_high | secondary | +0.0639 [+0.0461, +0.0788] | 0.0779, 0.0140 | 18/24 |
| S_degradation_sensing_vs_camera_memory_clean | secondary | -0.0014 [-0.0021, -0.0007] | 0.0034, 0.0048 | 18/24 |
| S_degradation_sensing_vs_camera_memory_degraded | secondary | -0.0000 [-0.0012, +0.0008] | 0.0048, 0.0048 | 18/24 |
| S_reference_optical_sensing_vs_camera_memory_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0140 [+0.0026, +0.0299] | 0.0140, 0.0000 | 18/24 |
| S_reference_optical_sensing_vs_camera_memory_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0139 [+0.0023, +0.0298] | 0.0140, 0.0001 | 18/24 |
| S_reference_acoustic_sensing_vs_camera_memory_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0033 [+0.0016, +0.0051] | 0.0048, 0.0015 | 18/24 |
| S_reference_acoustic_sensing_vs_camera_memory_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0048 [+0.0029, +0.0066] | 0.0048, 0.0000 | 18/24 |
| S_turbidity_camera_advantage_clean | secondary | -0.0001 [-0.0001, -0.0001] | 0.0001, 0.0002 | 24/24 |
| S_turbidity_camera_advantage_high | secondary | +0.0160 [+0.0142, +0.0184] | 0.0162, 0.0002 | 24/24 |
| S_degradation_camera_advantage_clean | secondary | -0.0025 [-0.0038, -0.0010] | 0.1036, 0.1061 | 24/24 |
| S_degradation_camera_advantage_degraded | secondary | +0.0083 [+0.0034, +0.0140] | 0.1144, 0.1061 | 24/24 |
| S_reference_optical_camera_advantage_library_perfect | secondary, PRIVILEGED reference, within one modality only | +0.0001 [+0.0000, +0.0001] | 0.0002, 0.0001 | 24/24 |
| S_reference_optical_camera_advantage_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0002 [+0.0001, +0.0003] | 0.0002, 0.0000 | 24/24 |
| S_reference_acoustic_camera_advantage_library_perfect | secondary, PRIVILEGED reference, within one modality only | -0.0006 [-0.0046, +0.0038] | 0.1061, 0.1067 | 24/24 |
| S_reference_acoustic_camera_advantage_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0981 [+0.0943, +0.1022] | 0.1061, 0.0080 | 24/24 |
| S_turbidity_prior_only_clean | secondary | -0.0005 [-0.0016, +0.0006] | 0.1603, 0.1608 | 11/24 |
| S_turbidity_prior_only_high | secondary | +0.0560 [+0.0298, +0.0928] | 0.2167, 0.1608 | 11/24 |
| S_degradation_prior_only_clean | secondary | +0.0012 [-0.0015, +0.0044] | 0.1066, 0.1055 | 11/24 |
| S_degradation_prior_only_degraded | secondary | +0.0090 [+0.0000, +0.0219] | 0.1144, 0.1055 | 11/24 |
| S_reference_optical_prior_only_library_perfect | secondary, PRIVILEGED reference, within one modality only | -0.0336 [-0.0484, -0.0198] | 0.1608, 0.1944 | 11/24 |
| S_reference_optical_prior_only_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.1076 [+0.0772, +0.1383] | 0.1608, 0.0532 | 11/24 |
| S_reference_acoustic_prior_only_library_perfect | secondary, PRIVILEGED reference, within one modality only | -0.0085 [-0.0161, -0.0004] | 0.1055, 0.1140 | 11/24 |
| S_reference_acoustic_prior_only_family_oracle | secondary, PRIVILEGED reference, within one modality only | +0.0900 [+0.0772, +0.0996] | 0.1055, 0.0154 | 11/24 |
| S_range_near | secondary | +0.0110 [+0.0078, +0.0139] | 0.0115, 0.0004 | 19/24 |
| S_range_mid | secondary | +0.0159 [+0.0126, +0.0195] | 0.0164, 0.0006 | 24/24 |
| S_range_far | secondary | +0.0249 [+0.0186, +0.0319] | 0.0251, 0.0003 | 10/24 |
| S_range_far_minus_near | secondary | +0.0138 [+0.0068, +0.0214] | 0.0251, 0.0003, 0.0115, 0.0004 | 10/24 |

## Brier by region, modality, system and condition (ratio of sums)

### new_information

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.3051 | low: 0.3067 | high: 0.3034 |
| optical | hybrid_broad | clean: 0.0858 | low: 0.0880 | high: 0.0926 |
| optical | arbiter | clean: 0.0727 | low: 0.0735 | high: 0.0857 |
| optical | library_perfect (PRIV.) | clean: 0.0809 | low: 0.0810 | high: 0.0807 |
| optical | family_oracle (PRIV.) | clean: 0.0095 | low: 0.0095 | high: 0.0101 |
| acoustic | network | clean: 0.1158 | standard: 0.1168 | degraded: 0.1205 |
| acoustic | hybrid_broad | clean: 0.0027 | standard: 0.0051 | degraded: 0.0051 |
| acoustic | arbiter | clean: 0.0040 | standard: 0.0062 | degraded: 0.0069 |
| acoustic | library_perfect (PRIV.) | clean: 0.0003 | standard: 0.0013 | degraded: 0.0012 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### sensing_vs_camera_memory

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.2617 | low: 0.2628 | high: 0.2670 |
| optical | hybrid_broad | clean: 0.0139 | low: 0.0139 | high: 0.0780 |
| optical | arbiter | clean: 0.0140 | low: 0.0140 | high: 0.0779 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| optical | family_oracle (PRIV.) | clean: 0.0001 | low: 0.0001 | high: 0.0001 |
| acoustic | network | clean: 0.0978 | standard: 0.0952 | degraded: 0.0957 |
| acoustic | hybrid_broad | clean: 0.0029 | standard: 0.0044 | degraded: 0.0044 |
| acoustic | arbiter | clean: 0.0034 | standard: 0.0048 | degraded: 0.0048 |
| acoustic | library_perfect (PRIV.) | clean: 0.0010 | standard: 0.0015 | degraded: 0.0014 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### camera_advantage

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0467 | low: 0.0499 | high: 0.0820 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0001 | high: 0.0173 |
| optical | arbiter | clean: 0.0001 | low: 0.0002 | high: 0.0162 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0001 | high: 0.0173 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.2461 | standard: 0.2492 | degraded: 0.2462 |
| acoustic | hybrid_broad | clean: 0.1474 | standard: 0.1522 | degraded: 0.1500 |
| acoustic | arbiter | clean: 0.1036 | standard: 0.1061 | degraded: 0.1144 |
| acoustic | library_perfect (PRIV.) | clean: 0.1067 | standard: 0.1067 | degraded: 0.1067 |
| acoustic | family_oracle (PRIV.) | clean: 0.0080 | standard: 0.0080 | degraded: 0.0080 |

### prior_only

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.3068 | low: 0.3089 | high: 0.3106 |
| optical | hybrid_broad | clean: 0.2328 | low: 0.2285 | high: 0.2619 |
| optical | arbiter | clean: 0.1603 | low: 0.1608 | high: 0.2167 |
| optical | library_perfect (PRIV.) | clean: 0.1940 | low: 0.1944 | high: 0.1961 |
| optical | family_oracle (PRIV.) | clean: 0.0532 | low: 0.0532 | high: 0.0550 |
| acoustic | network | clean: 0.2434 | standard: 0.2479 | degraded: 0.2429 |
| acoustic | hybrid_broad | clean: 0.1616 | standard: 0.1630 | degraded: 0.1633 |
| acoustic | arbiter | clean: 0.1066 | standard: 0.1055 | degraded: 0.1144 |
| acoustic | library_perfect (PRIV.) | clean: 0.1140 | standard: 0.1140 | degraded: 0.1140 |
| acoustic | family_oracle (PRIV.) | clean: 0.0154 | standard: 0.0154 | degraded: 0.0154 |

### both_now

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0525 | low: 0.0533 | high: 0.0555 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0000 | high: 0.0120 |
| optical | arbiter | clean: 0.0000 | low: 0.0001 | high: 0.0118 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0120 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.1006 | standard: 0.1001 | degraded: 0.1041 |
| acoustic | hybrid_broad | clean: 0.0026 | standard: 0.0046 | degraded: 0.0051 |
| acoustic | arbiter | clean: 0.0038 | standard: 0.0056 | degraded: 0.0063 |
| acoustic | library_perfect (PRIV.) | clean: 0.0004 | standard: 0.0014 | degraded: 0.0014 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### camera_memory

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.2479 | low: 0.2483 | high: 0.2488 |
| optical | hybrid_broad | clean: 0.0206 | low: 0.0206 | high: 0.1686 |
| optical | arbiter | clean: 0.0206 | low: 0.0206 | high: 0.1682 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| optical | family_oracle (PRIV.) | clean: 0.0001 | low: 0.0001 | high: 0.0001 |
| acoustic | network | clean: 0.2363 | standard: 0.2385 | degraded: 0.2368 |
| acoustic | hybrid_broad | clean: 0.1335 | standard: 0.1382 | degraded: 0.1380 |
| acoustic | arbiter | clean: 0.1004 | standard: 0.1013 | degraded: 0.1099 |
| acoustic | library_perfect (PRIV.) | clean: 0.1022 | standard: 0.1022 | degraded: 0.1022 |
| acoustic | family_oracle (PRIV.) | clean: 0.0018 | standard: 0.0018 | degraded: 0.0018 |

### box

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0974 | low: 0.0994 | high: 0.1155 |
| optical | hybrid_broad | clean: 0.0223 | low: 0.0222 | high: 0.0454 |
| optical | arbiter | clean: 0.0167 | low: 0.0168 | high: 0.0413 |
| optical | library_perfect (PRIV.) | clean: 0.0181 | low: 0.0181 | high: 0.0303 |
| optical | family_oracle (PRIV.) | clean: 0.0041 | low: 0.0041 | high: 0.0043 |
| acoustic | network | clean: 0.1875 | standard: 0.1892 | degraded: 0.1889 |
| acoustic | hybrid_broad | clean: 0.0887 | standard: 0.0921 | degraded: 0.0913 |
| acoustic | arbiter | clean: 0.0630 | standard: 0.0649 | degraded: 0.0702 |
| acoustic | library_perfect (PRIV.) | clean: 0.0636 | standard: 0.0640 | degraded: 0.0640 |
| acoustic | family_oracle (PRIV.) | clean: 0.0049 | standard: 0.0049 | degraded: 0.0049 |

### both_now_object_near

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0584 | low: 0.0656 | high: 0.1097 |
| optical | hybrid_broad | clean: 0.0001 | low: 0.0003 | high: 0.0704 |
| optical | arbiter | clean: 0.0002 | low: 0.0004 | high: 0.0620 |
| optical | library_perfect (PRIV.) | clean: 0.0001 | low: 0.0003 | high: 0.0704 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.0435 | standard: 0.0481 | degraded: 0.0459 |
| acoustic | hybrid_broad | clean: 0.0076 | standard: 0.0131 | degraded: 0.0161 |
| acoustic | arbiter | clean: 0.0058 | standard: 0.0115 | degraded: 0.0172 |
| acoustic | library_perfect (PRIV.) | clean: 0.0059 | standard: 0.0105 | degraded: 0.0093 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### both_now_object_mid

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0721 | low: 0.0815 | high: 0.1357 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0001 | high: 0.0791 |
| optical | arbiter | clean: 0.0004 | low: 0.0006 | high: 0.0705 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0001 | high: 0.0791 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0002 |
| acoustic | network | clean: 0.0669 | standard: 0.0785 | degraded: 0.0770 |
| acoustic | hybrid_broad | clean: 0.0026 | standard: 0.0149 | degraded: 0.0283 |
| acoustic | arbiter | clean: 0.0053 | standard: 0.0164 | degraded: 0.0368 |
| acoustic | library_perfect (PRIV.) | clean: 0.0022 | standard: 0.0111 | degraded: 0.0109 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

### both_now_object_far

| modality | system | condition 1 | condition 2 | condition 3 |
|---|---|---|---|---|
| optical | network | clean: 0.0999 | low: 0.1131 | high: 0.1722 |
| optical | hybrid_broad | clean: 0.0000 | low: 0.0002 | high: 0.1010 |
| optical | arbiter | clean: 0.0000 | low: 0.0003 | high: 0.0905 |
| optical | library_perfect (PRIV.) | clean: 0.0000 | low: 0.0002 | high: 0.1010 |
| optical | family_oracle (PRIV.) | clean: 0.0000 | low: 0.0000 | high: 0.0000 |
| acoustic | network | clean: 0.0950 | standard: 0.1073 | degraded: 0.1093 |
| acoustic | hybrid_broad | clean: 0.0035 | standard: 0.0241 | degraded: 0.0475 |
| acoustic | arbiter | clean: 0.0064 | standard: 0.0251 | degraded: 0.0691 |
| acoustic | library_perfect (PRIV.) | clean: 0.0035 | standard: 0.0217 | degraded: 0.0258 |
| acoustic | family_oracle (PRIV.) | clean: 0.0000 | standard: 0.0000 | degraded: 0.0000 |

## Region shares (of all pixels inside the dilated box)

| region | share | scenes with pixels | empty-scene share |
|---|---|---|---|
| new_information | 0.0607 | 13 | 0.458 |
| new_information_object | 0.0053 | 11 | 0.542 |
| new_information_free | 0.0554 | 13 | 0.458 |
| sensing_vs_camera_memory | 0.0262 | 18 | 0.250 |
| sensing_vs_camera_memory_object | 0.0030 | 14 | 0.417 |
| sensing_vs_camera_memory_free | 0.0232 | 18 | 0.250 |
| camera_advantage | 0.4785 | 24 | 0.000 |
| camera_advantage_object | 0.2564 | 24 | 0.000 |
| camera_advantage_free | 0.2222 | 24 | 0.000 |
| prior_only | 0.0662 | 11 | 0.542 |
| prior_only_object | 0.0359 | 11 | 0.542 |
| prior_only_free | 0.0303 | 11 | 0.542 |
| both_now | 0.3189 | 24 | 0.000 |
| both_now_object | 0.0346 | 24 | 0.000 |
| both_now_free | 0.2844 | 24 | 0.000 |
| camera_memory | 0.0471 | 17 | 0.292 |
| camera_memory_object | 0.0255 | 14 | 0.417 |
| camera_memory_free | 0.0216 | 17 | 0.292 |
| box | 1.0000 | 24 | 0.000 |
| box_object | 0.3610 | 24 | 0.000 |
| box_free | 0.6390 | 24 | 0.000 |
| both_now_object_near | 0.0160 | 19 | 0.208 |
| both_now_object_mid | 0.0154 | 24 | 0.000 |
| both_now_object_far | 0.0031 | 10 | 0.583 |

Figures: examples.png, condition_grid.png, region_brier.png.
