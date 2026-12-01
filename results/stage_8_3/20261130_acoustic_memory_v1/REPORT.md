# Stage 8.3 report (test)

Scenes: 48 (seed 830300); south pose. PRIVILEGED rows are labelled. Plain Brier unless stated; D3 and D4 use balanced Brier. No correction for multiplicity is applied to the 20 contrasts. Categories are built on the true acoustic evidence (evaluator-only).

## Verdicts

- **M1** (On pixels hidden now but evidenced in an earlier ping (category 2), does adding the acoustic memory (shape-agnostic reader, estimated motion) to the Stage 8.2 temporal network help on shape-unfamiliar objects (hybrid - network)? Category 2 is mostly free floor near the object, wholly lit at one ping and not wholly lit later (mostly partly lit, at the shadow edges); where the memory has no data the hybrid equals the network.): supported
- **M2** (Does the hybrid (memory on remembered hidden pixels, network elsewhere) beat the network on all hidden pixels near shape-unfamiliar objects (categories 2-4 inside the dilated box)?): supported
- **F1** (Does a temporal sonar forecaster beat persistence of the network's reconstruction, 1-4 pings ahead, on familiar shapes (whole tile)?): supported
- **F2** (How far is the forecaster from the PRIVILEGED perfect-geometry trajectory reference rolled forward (familiar shapes)?): descriptive (gap reported)

## Contrasts (first - second, scene-paired 95% interval)

| id | role | result | first | second |
|---|---|---|---|---|
| M1_memory_vs_network | primary | -0.1104 [-0.1314, -0.0908] | 0.3236 | 0.4339 |
| M2_hybrid_vs_network | primary | -0.0111 [-0.0135, -0.0088] | 0.4645 | 0.4756 |
| F1_forecaster_vs_persistence | primary | -0.0282 [-0.0313, -0.0251] | 0.0049 | 0.0332 |
| F2_forecaster_vs_reference | primary | +0.0019 [+0.0018, +0.0020] | 0.0049 | 0.0030 |
| S1_memory_vs_network_familiar | secondary | +0.0496 [+0.0324, +0.0692] | 0.0499 | 0.0003 |
| S2_hybrid_vs_network_familiar | secondary | +0.0056 [+0.0035, +0.0085] | 0.0165 | 0.0109 |
| S3_motion_cost | secondary | +0.0031 [+0.0008, +0.0058] | 0.3236 | 0.3205 |
| S4_perception_cost | secondary | +0.3203 [+0.2920, +0.3507] | 0.3205 | 0.0002 |
| S5_hybrid_ceiling | secondary | -0.0271 [-0.0315, -0.0231] | 0.4485 | 0.4756 |
| S6_memory_vs_network_degraded | secondary | -0.1482 [-0.1727, -0.1257] | 0.2745 | 0.4227 |
| S7_hybrid_vs_network_degraded | secondary | -0.0155 [-0.0181, -0.0131] | 0.4497 | 0.4652 |
| D1_before_share_motion_vs_familiar | secondary | +0.0078 [-0.0053, +0.0214] | 0.0347 | 0.0270 |
| D2_before_share_combined_vs_geometry | secondary | +0.0111 [-0.0057, +0.0280] | 0.0740 | 0.0630 |
| D3_hybrid_gain_motion_vs_familiar | secondary | -0.0003 [-0.0032, +0.0023] | 0.0055 | 0.0058 |
| D4_hybrid_gain_combined_vs_geometry | secondary | -0.0008 [-0.0044, +0.0030] | -0.0079 | -0.0071 |
| S8_extrapolation_vs_persistence | secondary | -0.0239 [-0.0271, -0.0207] | 0.0093 | 0.0332 |
| S9_forecaster_vs_persistence_unfamiliar | secondary | -0.0108 [-0.0117, -0.0098] | 0.0279 | 0.0386 |
| S10_forecaster_vs_oracle_unfamiliar | secondary | +0.0268 [+0.0264, +0.0272] | 0.0279 | 0.0011 |
| S11_forecaster_vs_persistence_degraded | secondary | -0.0281 [-0.0312, -0.0250] | 0.0050 | 0.0331 |
| S12_forecaster_vs_extrapolation | secondary | -0.0044 [-0.0059, -0.0028] | 0.0049 | 0.0093 |

## Reconstruction Brier by category (standard)

| group | label | now | before | later | never | unobserved | box_hidden |
|---|---|---|---|---|---|---|---|
| familiar | network | 0.0000 | 0.0003 | 0.0052 | 0.0111 | 0.0049 | 0.0109 |
| familiar | mem_est | 0.0804 | 0.2506 | 0.2574 | 0.2511 | 0.2361 | 0.2504 |
| familiar | mem_true (PRIV.) | 0.0804 | 0.2469 | 0.2579 | 0.2506 | 0.2360 | 0.2493 |
| familiar | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2290 | 0.2433 |
| familiar | hybrid_est | 0.0080 | 0.0499 | 0.0064 | 0.0139 | 0.0068 | 0.0165 |
| familiar | hybrid_true (PRIV.) | 0.0079 | 0.0472 | 0.0064 | 0.0127 | 0.0065 | 0.0152 |
| familiar | hybrid_perfect (PRIV.) | 0.0000 | 0.0003 | 0.0052 | 0.0111 | 0.0049 | 0.0109 |
| familiar | reference_temporal (PRIV.) | 0.0000 | 0.0000 | 0.0042 | 0.0099 | 0.0043 | 0.0097 |
| familiar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0042 | 0.0099 | 0.0043 | 0.0097 |
| polygons | network | 0.1005 | 0.3794 | 0.4107 | 0.4208 | 0.1768 | 0.4179 |
| polygons | mem_est | 0.0458 | 0.2297 | 0.2683 | 0.2493 | 0.2299 | 0.2483 |
| polygons | mem_true (PRIV.) | 0.0457 | 0.2292 | 0.2684 | 0.2493 | 0.2299 | 0.2482 |
| polygons | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2192 | 0.2376 |
| polygons | hybrid_est | 0.0930 | 0.3080 | 0.4095 | 0.4197 | 0.1749 | 0.4119 |
| polygons | hybrid_true (PRIV.) | 0.0930 | 0.3076 | 0.4100 | 0.4197 | 0.1749 | 0.4119 |
| polygons | hybrid_perfect (PRIV.) | 0.1005 | 0.0002 | 0.4107 | 0.4208 | 0.1694 | 0.3992 |
| polygons | reference_temporal (PRIV.) | 0.1870 | 0.3378 | 0.3912 | 0.3983 | 0.1651 | 0.3968 |
| polygons | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_10 | network | 0.1233 | 0.5566 | 0.5097 | 0.3275 | 0.1411 | 0.3434 |
| scale_10 | mem_est | 0.0954 | 0.2264 | 0.2553 | 0.2508 | 0.2308 | 0.2501 |
| scale_10 | mem_true (PRIV.) | 0.0954 | 0.2246 | 0.2560 | 0.2506 | 0.2305 | 0.2495 |
| scale_10 | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2208 | 0.2420 |
| scale_10 | hybrid_est | 0.1110 | 0.4657 | 0.5066 | 0.3284 | 0.1396 | 0.3398 |
| scale_10 | hybrid_true (PRIV.) | 0.1117 | 0.4567 | 0.5080 | 0.3283 | 0.1392 | 0.3391 |
| scale_10 | hybrid_perfect (PRIV.) | 0.1233 | 0.0003 | 0.5097 | 0.3275 | 0.1344 | 0.3281 |
| scale_10 | reference_temporal (PRIV.) | 0.1849 | 0.4751 | 0.4891 | 0.3140 | 0.1315 | 0.3259 |
| scale_10 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0037 | 0.0060 | 0.0020 | 0.0058 |
| scale_20 | network | 0.0355 | 0.1856 | 0.1489 | 0.2342 | 0.1095 | 0.2322 |
| scale_20 | mem_est | 0.0693 | 0.2208 | 0.2501 | 0.2515 | 0.2390 | 0.2501 |
| scale_20 | mem_true (PRIV.) | 0.0692 | 0.2226 | 0.2498 | 0.2502 | 0.2391 | 0.2487 |
| scale_20 | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2340 | 0.2444 |
| scale_20 | hybrid_est | 0.0382 | 0.1364 | 0.1493 | 0.2360 | 0.1096 | 0.2328 |
| scale_20 | hybrid_true (PRIV.) | 0.0381 | 0.1271 | 0.1493 | 0.2348 | 0.1091 | 0.2310 |
| scale_20 | hybrid_perfect (PRIV.) | 0.0355 | 0.0003 | 0.1489 | 0.2342 | 0.1076 | 0.2276 |
| scale_20 | reference_temporal (PRIV.) | 0.0653 | 0.1167 | 0.0899 | 0.3082 | 0.1412 | 0.2997 |
| scale_20 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0071 | 0.0168 | 0.0079 | 0.0165 |
| geometry | network | 0.2151 | 0.4582 | 0.5152 | 0.5083 | 0.2138 | 0.5035 |
| geometry | mem_est | 0.0516 | 0.2199 | 0.2648 | 0.2495 | 0.2305 | 0.2464 |
| geometry | mem_true (PRIV.) | 0.0516 | 0.2179 | 0.2648 | 0.2495 | 0.2302 | 0.2461 |
| geometry | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2185 | 0.2343 |
| geometry | hybrid_est | 0.2013 | 0.3377 | 0.5081 | 0.5060 | 0.2093 | 0.4907 |
| geometry | hybrid_true (PRIV.) | 0.2015 | 0.3340 | 0.5081 | 0.5061 | 0.2093 | 0.4902 |
| geometry | hybrid_perfect (PRIV.) | 0.2151 | 0.0002 | 0.5152 | 0.5083 | 0.2026 | 0.4747 |
| geometry | reference_temporal (PRIV.) | 0.2012 | 0.4202 | 0.4384 | 0.4358 | 0.2162 | 0.4302 |
| geometry | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| motion | network | 0.0001 | 0.0017 | 0.0114 | 0.0104 | 0.0037 | 0.0102 |
| motion | mem_est | 0.0799 | 0.2026 | 0.2530 | 0.2501 | 0.2351 | 0.2488 |
| motion | mem_true (PRIV.) | 0.0797 | 0.1983 | 0.2545 | 0.2497 | 0.2347 | 0.2475 |
| motion | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2268 | 0.2413 |
| motion | hybrid_est | 0.0089 | 0.0586 | 0.0120 | 0.0122 | 0.0054 | 0.0152 |
| motion | hybrid_true (PRIV.) | 0.0088 | 0.0553 | 0.0141 | 0.0122 | 0.0054 | 0.0149 |
| motion | hybrid_perfect (PRIV.) | 0.0001 | 0.0003 | 0.0114 | 0.0104 | 0.0037 | 0.0101 |
| motion | reference_temporal (PRIV.) | 0.1796 | 0.2010 | 0.3015 | 0.2702 | 0.1031 | 0.2714 |
| motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0067 | 0.0069 | 0.0025 | 0.0067 |
| combined | network | 0.2146 | 0.4643 | 0.4843 | 0.5127 | 0.1921 | 0.5052 |
| combined | mem_est | 0.0507 | 0.1885 | 0.2602 | 0.2496 | 0.2300 | 0.2454 |
| combined | mem_true (PRIV.) | 0.0506 | 0.1864 | 0.2602 | 0.2496 | 0.2298 | 0.2452 |
| combined | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2160 | 0.2315 |
| combined | hybrid_est | 0.1991 | 0.3250 | 0.4842 | 0.5100 | 0.1874 | 0.4909 |
| combined | hybrid_true (PRIV.) | 0.1990 | 0.3199 | 0.4842 | 0.5099 | 0.1872 | 0.4905 |
| combined | hybrid_perfect (PRIV.) | 0.2146 | 0.0002 | 0.4843 | 0.5127 | 0.1802 | 0.4715 |
| combined | reference_temporal (PRIV.) | 0.1870 | 0.1786 | 0.4453 | 0.4068 | 0.2248 | 0.3910 |
| combined | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| shape_unfamiliar | network | 0.1768 | 0.4339 | 0.4701 | 0.4806 | 0.1943 | 0.4756 |
| shape_unfamiliar | mem_est | 0.0493 | 0.2127 | 0.2645 | 0.2495 | 0.2301 | 0.2467 |
| shape_unfamiliar | mem_true (PRIV.) | 0.0493 | 0.2112 | 0.2645 | 0.2495 | 0.2300 | 0.2465 |
| shape_unfamiliar | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2179 | 0.2345 |
| shape_unfamiliar | hybrid_est | 0.1644 | 0.3236 | 0.4673 | 0.4786 | 0.1905 | 0.4645 |
| shape_unfamiliar | hybrid_true (PRIV.) | 0.1645 | 0.3205 | 0.4674 | 0.4785 | 0.1905 | 0.4642 |
| shape_unfamiliar | hybrid_perfect (PRIV.) | 0.1768 | 0.0002 | 0.4701 | 0.4806 | 0.1841 | 0.4485 |
| shape_unfamiliar | reference_temporal (PRIV.) | 0.1917 | 0.3122 | 0.4250 | 0.4136 | 0.2021 | 0.4060 |
| shape_unfamiliar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| size_or_motion | network | 0.0530 | 0.2462 | 0.2208 | 0.1907 | 0.0848 | 0.1953 |
| size_or_motion | mem_est | 0.0815 | 0.2166 | 0.2526 | 0.2508 | 0.2350 | 0.2497 |
| size_or_motion | mem_true (PRIV.) | 0.0814 | 0.2149 | 0.2533 | 0.2502 | 0.2348 | 0.2486 |
| size_or_motion | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2272 | 0.2426 |
| size_or_motion | hybrid_est | 0.0527 | 0.2186 | 0.2201 | 0.1922 | 0.0849 | 0.1959 |
| size_or_motion | hybrid_true (PRIV.) | 0.0529 | 0.2114 | 0.2212 | 0.1918 | 0.0846 | 0.1950 |
| size_or_motion | hybrid_perfect (PRIV.) | 0.0530 | 0.0003 | 0.2208 | 0.1907 | 0.0819 | 0.1886 |
| size_or_motion | reference_temporal (PRIV.) | 0.1433 | 0.2634 | 0.2925 | 0.2975 | 0.1253 | 0.2990 |
| size_or_motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0057 | 0.0099 | 0.0041 | 0.0097 |

## Reconstruction Brier by category (degraded)

| group | label | now | before | later | never | unobserved | box_hidden |
|---|---|---|---|---|---|---|---|
| familiar | network | 0.0001 | 0.0003 | 0.0062 | 0.0111 | 0.0049 | 0.0109 |
| familiar | mem_est | 0.0665 | 0.2037 | 0.2399 | 0.2510 | 0.2333 | 0.2492 |
| familiar | mem_true (PRIV.) | 0.0654 | 0.2051 | 0.2361 | 0.2507 | 0.2327 | 0.2486 |
| familiar | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2290 | 0.2433 |
| familiar | hybrid_est | 0.0083 | 0.0350 | 0.0072 | 0.0129 | 0.0064 | 0.0146 |
| familiar | hybrid_true (PRIV.) | 0.0090 | 0.0461 | 0.0068 | 0.0131 | 0.0065 | 0.0147 |
| familiar | hybrid_perfect (PRIV.) | 0.0001 | 0.0003 | 0.0062 | 0.0111 | 0.0049 | 0.0109 |
| familiar | reference_temporal (PRIV.) | 0.0000 | 0.0000 | 0.0042 | 0.0099 | 0.0043 | 0.0097 |
| familiar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0042 | 0.0099 | 0.0043 | 0.0097 |
| polygons | network | 0.1049 | 0.3662 | 0.3900 | 0.4096 | 0.1692 | 0.4062 |
| polygons | mem_est | 0.0370 | 0.1911 | 0.2489 | 0.2489 | 0.2275 | 0.2463 |
| polygons | mem_true (PRIV.) | 0.0370 | 0.1894 | 0.2490 | 0.2489 | 0.2274 | 0.2462 |
| polygons | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2192 | 0.2376 |
| polygons | hybrid_est | 0.0968 | 0.2614 | 0.3686 | 0.4050 | 0.1648 | 0.3952 |
| polygons | hybrid_true (PRIV.) | 0.0967 | 0.2590 | 0.3689 | 0.4050 | 0.1648 | 0.3950 |
| polygons | hybrid_perfect (PRIV.) | 0.1049 | 0.0002 | 0.3900 | 0.4096 | 0.1621 | 0.3881 |
| polygons | reference_temporal (PRIV.) | 0.1870 | 0.3378 | 0.3912 | 0.3983 | 0.1651 | 0.3968 |
| polygons | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_10 | network | 0.1300 | 0.5438 | 0.4888 | 0.3285 | 0.1426 | 0.3438 |
| scale_10 | mem_est | 0.0785 | 0.1859 | 0.2376 | 0.2555 | 0.2281 | 0.2530 |
| scale_10 | mem_true (PRIV.) | 0.0770 | 0.1844 | 0.2339 | 0.2552 | 0.2279 | 0.2527 |
| scale_10 | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2208 | 0.2420 |
| scale_10 | hybrid_est | 0.1145 | 0.3431 | 0.4772 | 0.3287 | 0.1398 | 0.3367 |
| scale_10 | hybrid_true (PRIV.) | 0.1121 | 0.3321 | 0.4766 | 0.3284 | 0.1399 | 0.3362 |
| scale_10 | hybrid_perfect (PRIV.) | 0.1300 | 0.0003 | 0.4888 | 0.3285 | 0.1359 | 0.3287 |
| scale_10 | reference_temporal (PRIV.) | 0.1849 | 0.4751 | 0.4891 | 0.3140 | 0.1315 | 0.3259 |
| scale_10 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0037 | 0.0060 | 0.0020 | 0.0058 |
| scale_20 | network | 0.0325 | 0.1821 | 0.1475 | 0.2331 | 0.1087 | 0.2311 |
| scale_20 | mem_est | 0.0564 | 0.2154 | 0.2449 | 0.2552 | 0.2400 | 0.2538 |
| scale_20 | mem_true (PRIV.) | 0.0555 | 0.2154 | 0.2450 | 0.2569 | 0.2411 | 0.2551 |
| scale_20 | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2340 | 0.2444 |
| scale_20 | hybrid_est | 0.0346 | 0.1677 | 0.1480 | 0.2372 | 0.1112 | 0.2347 |
| scale_20 | hybrid_true (PRIV.) | 0.0348 | 0.1651 | 0.1479 | 0.2391 | 0.1126 | 0.2360 |
| scale_20 | hybrid_perfect (PRIV.) | 0.0325 | 0.0003 | 0.1475 | 0.2331 | 0.1067 | 0.2266 |
| scale_20 | reference_temporal (PRIV.) | 0.0653 | 0.1167 | 0.0899 | 0.3082 | 0.1412 | 0.2997 |
| scale_20 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0071 | 0.0168 | 0.0079 | 0.0165 |
| geometry | network | 0.2240 | 0.4504 | 0.5029 | 0.4990 | 0.2070 | 0.4938 |
| geometry | mem_est | 0.0423 | 0.1864 | 0.2545 | 0.2499 | 0.2287 | 0.2445 |
| geometry | mem_true (PRIV.) | 0.0423 | 0.1839 | 0.2550 | 0.2501 | 0.2284 | 0.2443 |
| geometry | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2185 | 0.2343 |
| geometry | hybrid_est | 0.2084 | 0.3014 | 0.4893 | 0.4965 | 0.2015 | 0.4784 |
| geometry | hybrid_true (PRIV.) | 0.2086 | 0.2973 | 0.4912 | 0.4970 | 0.2015 | 0.4782 |
| geometry | hybrid_perfect (PRIV.) | 0.2240 | 0.0002 | 0.5029 | 0.4990 | 0.1960 | 0.4654 |
| geometry | reference_temporal (PRIV.) | 0.2012 | 0.4202 | 0.4384 | 0.4358 | 0.2162 | 0.4302 |
| geometry | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| motion | network | 0.0002 | 0.0016 | 0.0118 | 0.0108 | 0.0039 | 0.0105 |
| motion | mem_est | 0.0659 | 0.1900 | 0.2412 | 0.2528 | 0.2318 | 0.2502 |
| motion | mem_true (PRIV.) | 0.0656 | 0.1867 | 0.2404 | 0.2523 | 0.2315 | 0.2489 |
| motion | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2268 | 0.2413 |
| motion | hybrid_est | 0.0100 | 0.0639 | 0.0158 | 0.0156 | 0.0068 | 0.0179 |
| motion | hybrid_true (PRIV.) | 0.0096 | 0.0581 | 0.0156 | 0.0155 | 0.0067 | 0.0173 |
| motion | hybrid_perfect (PRIV.) | 0.0002 | 0.0003 | 0.0118 | 0.0108 | 0.0038 | 0.0104 |
| motion | reference_temporal (PRIV.) | 0.1796 | 0.2010 | 0.3015 | 0.2702 | 0.1031 | 0.2714 |
| motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0067 | 0.0069 | 0.0025 | 0.0067 |
| combined | network | 0.2237 | 0.4515 | 0.4778 | 0.5035 | 0.1859 | 0.4957 |
| combined | mem_est | 0.0413 | 0.1478 | 0.2496 | 0.2489 | 0.2262 | 0.2417 |
| combined | mem_true (PRIV.) | 0.0414 | 0.1441 | 0.2499 | 0.2490 | 0.2261 | 0.2416 |
| combined | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2160 | 0.2315 |
| combined | hybrid_est | 0.2064 | 0.2608 | 0.4683 | 0.4982 | 0.1785 | 0.4756 |
| combined | hybrid_true (PRIV.) | 0.2064 | 0.2521 | 0.4691 | 0.4984 | 0.1784 | 0.4752 |
| combined | hybrid_perfect (PRIV.) | 0.2237 | 0.0002 | 0.4778 | 0.5035 | 0.1745 | 0.4630 |
| combined | reference_temporal (PRIV.) | 0.1870 | 0.1786 | 0.4453 | 0.4068 | 0.2248 | 0.3910 |
| combined | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| shape_unfamiliar | network | 0.1842 | 0.4227 | 0.4569 | 0.4707 | 0.1874 | 0.4652 |
| shape_unfamiliar | mem_est | 0.0402 | 0.1751 | 0.2510 | 0.2493 | 0.2275 | 0.2442 |
| shape_unfamiliar | mem_true (PRIV.) | 0.0402 | 0.1725 | 0.2513 | 0.2494 | 0.2273 | 0.2440 |
| shape_unfamiliar | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2179 | 0.2345 |
| shape_unfamiliar | hybrid_est | 0.1705 | 0.2745 | 0.4421 | 0.4666 | 0.1816 | 0.4497 |
| shape_unfamiliar | hybrid_true (PRIV.) | 0.1706 | 0.2695 | 0.4431 | 0.4668 | 0.1815 | 0.4495 |
| shape_unfamiliar | hybrid_perfect (PRIV.) | 0.1842 | 0.0002 | 0.4569 | 0.4707 | 0.1775 | 0.4388 |
| shape_unfamiliar | reference_temporal (PRIV.) | 0.1917 | 0.3122 | 0.4250 | 0.4136 | 0.2021 | 0.4060 |
| shape_unfamiliar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| size_or_motion | network | 0.0542 | 0.2407 | 0.2140 | 0.1908 | 0.0850 | 0.1952 |
| size_or_motion | mem_est | 0.0669 | 0.1977 | 0.2411 | 0.2545 | 0.2333 | 0.2523 |
| size_or_motion | mem_true (PRIV.) | 0.0660 | 0.1959 | 0.2395 | 0.2548 | 0.2335 | 0.2522 |
| size_or_motion | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2272 | 0.2426 |
| size_or_motion | hybrid_est | 0.0530 | 0.1915 | 0.2117 | 0.1938 | 0.0859 | 0.1964 |
| size_or_motion | hybrid_true (PRIV.) | 0.0521 | 0.1850 | 0.2114 | 0.1943 | 0.0864 | 0.1965 |
| size_or_motion | hybrid_perfect (PRIV.) | 0.0542 | 0.0003 | 0.2140 | 0.1908 | 0.0822 | 0.1886 |
| size_or_motion | reference_temporal (PRIV.) | 0.1433 | 0.2634 | 0.2925 | 0.2975 | 0.1253 | 0.2990 |
| size_or_motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0057 | 0.0099 | 0.0041 | 0.0097 |

## Forecast Brier by horizon (standard)

| group | label | t+1 | t+2 | t+3 | t+4 | all | log loss | clipping rate |
|---|---|---|---|---|---|---|---|---|
| familiar | persistence | 0.0156 | 0.0289 | 0.0421 | 0.0527 | 0.0332 | 0.375 | 0.039 |
| familiar | extrapolation | 0.0035 | 0.0075 | 0.0121 | 0.0163 | 0.0093 | 0.099 | 0.108 |
| familiar | forecaster | 0.0030 | 0.0044 | 0.0058 | 0.0073 | 0.0049 | 0.016 | 0.042 |
| familiar | reference_forecast (PRIV.) | 0.0016 | 0.0027 | 0.0037 | 0.0047 | 0.0030 | 0.009 | 0.983 |
| familiar | oracle_forecast (PRIV.) | 0.0016 | 0.0027 | 0.0037 | 0.0047 | 0.0030 | 0.009 | 0.983 |
| polygons | persistence | 0.0254 | 0.0312 | 0.0376 | 0.0424 | 0.0334 | 0.341 | 0.030 |
| polygons | extrapolation | 0.0225 | 0.0239 | 0.0253 | 0.0264 | 0.0243 | 0.240 | 0.099 |
| polygons | forecaster | 0.0200 | 0.0219 | 0.0226 | 0.0231 | 0.0218 | 0.141 | 0.033 |
| polygons | reference_forecast (PRIV.) | 0.0276 | 0.0277 | 0.0278 | 0.0280 | 0.0277 | 0.336 | 0.973 |
| polygons | oracle_forecast (PRIV.) | 0.0006 | 0.0011 | 0.0015 | 0.0018 | 0.0012 | 0.004 | 0.992 |
| scale_10 | persistence | 0.0209 | 0.0280 | 0.0360 | 0.0423 | 0.0308 | 0.331 | 0.030 |
| scale_10 | extrapolation | 0.0168 | 0.0182 | 0.0197 | 0.0212 | 0.0188 | 0.187 | 0.099 |
| scale_10 | forecaster | 0.0153 | 0.0173 | 0.0185 | 0.0188 | 0.0173 | 0.098 | 0.033 |
| scale_10 | reference_forecast (PRIV.) | 0.0228 | 0.0237 | 0.0246 | 0.0256 | 0.0240 | 0.295 | 0.979 |
| scale_10 | oracle_forecast (PRIV.) | 0.0008 | 0.0015 | 0.0019 | 0.0023 | 0.0016 | 0.005 | 0.990 |
| scale_20 | persistence | 0.0349 | 0.0461 | 0.0587 | 0.0705 | 0.0510 | 0.543 | 0.045 |
| scale_20 | extrapolation | 0.0287 | 0.0322 | 0.0373 | 0.0427 | 0.0346 | 0.366 | 0.113 |
| scale_20 | forecaster | 0.0282 | 0.0309 | 0.0333 | 0.0352 | 0.0316 | 0.215 | 0.046 |
| scale_20 | reference_forecast (PRIV.) | 0.0364 | 0.0380 | 0.0400 | 0.0423 | 0.0389 | 0.466 | 0.970 |
| scale_20 | oracle_forecast (PRIV.) | 0.0032 | 0.0047 | 0.0062 | 0.0079 | 0.0053 | 0.016 | 0.971 |
| geometry | persistence | 0.0352 | 0.0399 | 0.0437 | 0.0469 | 0.0409 | 0.421 | 0.033 |
| geometry | extrapolation | 0.0319 | 0.0327 | 0.0334 | 0.0339 | 0.0329 | 0.332 | 0.102 |
| geometry | forecaster | 0.0259 | 0.0282 | 0.0290 | 0.0294 | 0.0280 | 0.235 | 0.035 |
| geometry | reference_forecast (PRIV.) | 0.0340 | 0.0338 | 0.0335 | 0.0332 | 0.0337 | 0.405 | 0.967 |
| geometry | oracle_forecast (PRIV.) | 0.0007 | 0.0010 | 0.0013 | 0.0015 | 0.0011 | 0.004 | 0.992 |
| motion | persistence | 0.0205 | 0.0364 | 0.0499 | 0.0621 | 0.0404 | 0.460 | 0.040 |
| motion | extrapolation | 0.0039 | 0.0081 | 0.0136 | 0.0198 | 0.0107 | 0.114 | 0.138 |
| motion | forecaster | 0.0103 | 0.0192 | 0.0283 | 0.0368 | 0.0225 | 0.143 | 0.040 |
| motion | reference_forecast (PRIV.) | 0.0349 | 0.0418 | 0.0481 | 0.0535 | 0.0438 | 0.562 | 0.979 |
| motion | oracle_forecast (PRIV.) | 0.0014 | 0.0025 | 0.0036 | 0.0046 | 0.0029 | 0.008 | 0.985 |
| combined | persistence | 0.0356 | 0.0403 | 0.0445 | 0.0482 | 0.0416 | 0.429 | 0.033 |
| combined | extrapolation | 0.0320 | 0.0327 | 0.0337 | 0.0347 | 0.0332 | 0.336 | 0.132 |
| combined | forecaster | 0.0276 | 0.0331 | 0.0373 | 0.0399 | 0.0339 | 0.287 | 0.035 |
| combined | reference_forecast (PRIV.) | 0.0409 | 0.0422 | 0.0435 | 0.0444 | 0.0426 | 0.537 | 0.970 |
| combined | oracle_forecast (PRIV.) | 0.0007 | 0.0010 | 0.0012 | 0.0014 | 0.0010 | 0.003 | 0.993 |
| shape_unfamiliar | persistence | 0.0321 | 0.0371 | 0.0419 | 0.0458 | 0.0386 | 0.397 | 0.032 |
| shape_unfamiliar | extrapolation | 0.0288 | 0.0298 | 0.0308 | 0.0317 | 0.0301 | 0.303 | 0.111 |
| shape_unfamiliar | forecaster | 0.0245 | 0.0277 | 0.0296 | 0.0308 | 0.0279 | 0.221 | 0.034 |
| shape_unfamiliar | reference_forecast (PRIV.) | 0.0342 | 0.0346 | 0.0350 | 0.0352 | 0.0347 | 0.426 | 0.970 |
| shape_unfamiliar | oracle_forecast (PRIV.) | 0.0007 | 0.0011 | 0.0013 | 0.0016 | 0.0011 | 0.004 | 0.992 |
| size_or_motion | persistence | 0.0254 | 0.0368 | 0.0482 | 0.0583 | 0.0407 | 0.445 | 0.038 |
| size_or_motion | extrapolation | 0.0165 | 0.0195 | 0.0235 | 0.0279 | 0.0213 | 0.222 | 0.117 |
| size_or_motion | forecaster | 0.0179 | 0.0225 | 0.0267 | 0.0303 | 0.0238 | 0.152 | 0.040 |
| size_or_motion | reference_forecast (PRIV.) | 0.0314 | 0.0345 | 0.0376 | 0.0405 | 0.0356 | 0.441 | 0.976 |
| size_or_motion | oracle_forecast (PRIV.) | 0.0018 | 0.0029 | 0.0039 | 0.0049 | 0.0032 | 0.010 | 0.982 |

## Where the object pixels are (share by category; all frames)

| family | now | before | later | never | before share of box hidden | observed this ping (last frame) | observed so far (last frame) |
|---|---|---|---|---|---|---|---|
| familiar | 0.108 | 0.010 | 0.007 | 0.875 | 0.027 | 0.107 | 0.125 |
| polygons | 0.175 | 0.009 | 0.008 | 0.808 | 0.050 | 0.175 | 0.192 |
| scale_10 | 0.168 | 0.013 | 0.009 | 0.810 | 0.032 | 0.165 | 0.190 |
| scale_20 | 0.075 | 0.007 | 0.006 | 0.912 | 0.022 | 0.075 | 0.088 |
| geometry | 0.197 | 0.011 | 0.009 | 0.784 | 0.063 | 0.196 | 0.216 |
| motion | 0.106 | 0.014 | 0.012 | 0.868 | 0.035 | 0.108 | 0.132 |
| combined | 0.197 | 0.013 | 0.011 | 0.779 | 0.074 | 0.196 | 0.221 |

## Share of category-2 pixels each memory has data for (the rest fall back to the network)

| family | condition | est | true | perfect |
|---|---|---|---|---|
| familiar | standard | 0.609 | 0.643 | 1.000 |
| familiar | degraded | 0.560 | 0.610 | 1.000 |
| polygons | standard | 0.438 | 0.443 | 1.000 |
| polygons | degraded | 0.489 | 0.499 | 1.000 |
| scale_10 | standard | 0.541 | 0.572 | 1.000 |
| scale_10 | degraded | 0.543 | 0.590 | 1.000 |
| scale_20 | standard | 0.606 | 0.624 | 1.000 |
| scale_20 | degraded | 0.531 | 0.623 | 1.000 |
| geometry | standard | 0.462 | 0.476 | 1.000 |
| geometry | degraded | 0.541 | 0.558 | 1.000 |
| motion | standard | 0.590 | 0.667 | 1.000 |
| motion | degraded | 0.611 | 0.657 | 1.000 |
| combined | standard | 0.453 | 0.461 | 1.000 |
| combined | degraded | 0.558 | 0.573 | 1.000 |

## Motion estimated from sonar (shape-agnostic reader)

| family | condition | anchored | exact offsets | exact steps | mean offset error (px) |
|---|---|---|---|---|---|
| familiar | standard | 1.000 | 0.915 | 0.939 | 0.122 |
| familiar | degraded | 1.000 | 0.854 | 0.859 | 0.150 |
| polygons | standard | 1.000 | 0.995 | 0.993 | 0.005 |
| polygons | degraded | 1.000 | 0.989 | 0.991 | 0.011 |
| scale_10 | standard | 1.000 | 0.957 | 0.952 | 0.043 |
| scale_10 | degraded | 1.000 | 0.890 | 0.878 | 0.112 |
| scale_20 | standard | 1.000 | 0.825 | 0.907 | 0.255 |
| scale_20 | degraded | 1.000 | 0.803 | 0.850 | 0.201 |
| geometry | standard | 1.000 | 0.972 | 0.983 | 0.028 |
| geometry | degraded | 1.000 | 0.952 | 0.985 | 0.057 |
| motion | standard | 1.000 | 0.890 | 0.921 | 0.115 |
| motion | degraded | 1.000 | 0.781 | 0.843 | 0.225 |
| combined | standard | 1.000 | 0.978 | 0.993 | 0.022 |
| combined | degraded | 1.000 | 0.960 | 0.984 | 0.040 |

Device: mps. Protected files: {'verified_files': 2051, 'changed_files': []}.
