# Stage 8.3 report (pilot)

Scenes: 24 (seed 839903); south pose. PRIVILEGED rows are labelled. Plain Brier unless stated; D3 and D4 use balanced Brier. No correction for multiplicity is applied to the 20 contrasts. Categories are built on the true acoustic evidence (evaluator-only).

## Verdicts

- **M1** (On pixels hidden now but evidenced in an earlier ping (category 2), does adding the acoustic memory (shape-agnostic reader, estimated motion) to the Stage 8.2 temporal network help on shape-unfamiliar objects (hybrid - network)? Category 2 is mostly free floor near the object, wholly lit at one ping and not wholly lit later (mostly partly lit, at the shadow edges); where the memory has no data the hybrid equals the network.): supported
- **M2** (Does the hybrid (memory on remembered hidden pixels, network elsewhere) beat the network on all hidden pixels near shape-unfamiliar objects (categories 2-4 inside the dilated box)?): supported
- **F1** (Does a temporal sonar forecaster beat persistence of the network's reconstruction, 1-4 pings ahead, on familiar shapes (whole tile)?): supported
- **F2** (How far is the forecaster from the PRIVILEGED perfect-geometry trajectory reference rolled forward (familiar shapes)?): descriptive (gap reported)

## Contrasts (first - second, scene-paired 95% interval)

| id | role | result | first | second |
|---|---|---|---|---|
| M1_memory_vs_network | primary | -0.0877 [-0.1075, -0.0676] | 0.3193 | 0.4070 |
| M2_hybrid_vs_network | primary | -0.0092 [-0.0120, -0.0066] | 0.4625 | 0.4717 |
| F1_forecaster_vs_persistence | primary | -0.0251 [-0.0299, -0.0206] | 0.0052 | 0.0302 |
| F2_forecaster_vs_reference | primary | +0.0021 [+0.0019, +0.0024] | 0.0052 | 0.0030 |
| S1_memory_vs_network_familiar | secondary | +0.0444 [+0.0276, +0.0640] | 0.0445 | 0.0002 |
| S2_hybrid_vs_network_familiar | secondary | +0.0041 [+0.0018, +0.0074] | 0.0153 | 0.0112 |
| S3_motion_cost | secondary | -0.0014 [-0.0085, +0.0034] | 0.3193 | 0.3207 |
| S4_perception_cost | secondary | +0.3204 [+0.2749, +0.3657] | 0.3207 | 0.0002 |
| S5_hybrid_ceiling | secondary | -0.0241 [-0.0293, -0.0195] | 0.4476 | 0.4717 |
| S6_memory_vs_network_degraded | secondary | -0.1278 [-0.1537, -0.1031] | 0.2732 | 0.4011 |
| S7_hybrid_vs_network_degraded | secondary | -0.0129 [-0.0154, -0.0105] | 0.4482 | 0.4611 |
| D1_before_share_motion_vs_familiar | secondary | +0.0262 [+0.0077, +0.0431] | 0.0433 | 0.0171 |
| D2_before_share_combined_vs_geometry | secondary | +0.0317 [+0.0050, +0.0532] | 0.0823 | 0.0505 |
| D3_hybrid_gain_motion_vs_familiar | secondary | +0.0014 [-0.0023, +0.0044] | 0.0049 | 0.0036 |
| D4_hybrid_gain_combined_vs_geometry | secondary | -0.0039 [-0.0080, +0.0010] | -0.0086 | -0.0047 |
| S8_extrapolation_vs_persistence | secondary | -0.0197 [-0.0242, -0.0150] | 0.0106 | 0.0302 |
| S9_forecaster_vs_persistence_unfamiliar | secondary | -0.0100 [-0.0113, -0.0088] | 0.0281 | 0.0381 |
| S10_forecaster_vs_oracle_unfamiliar | secondary | +0.0270 [+0.0263, +0.0277] | 0.0281 | 0.0011 |
| S11_forecaster_vs_persistence_degraded | secondary | -0.0250 [-0.0298, -0.0205] | 0.0052 | 0.0302 |
| S12_forecaster_vs_extrapolation | secondary | -0.0054 [-0.0080, -0.0031] | 0.0052 | 0.0106 |

## Reconstruction Brier by category (standard)

| group | label | now | before | later | never | unobserved | box_hidden |
|---|---|---|---|---|---|---|---|
| familiar | network | 0.0001 | 0.0002 | 0.0090 | 0.0113 | 0.0044 | 0.0112 |
| familiar | mem_est | 0.0832 | 0.1981 | 0.2662 | 0.2517 | 0.2413 | 0.2499 |
| familiar | mem_true (PRIV.) | 0.0839 | 0.2088 | 0.2654 | 0.2507 | 0.2423 | 0.2494 |
| familiar | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2356 | 0.2457 |
| familiar | hybrid_est | 0.0102 | 0.0445 | 0.0122 | 0.0145 | 0.0057 | 0.0153 |
| familiar | hybrid_true (PRIV.) | 0.0102 | 0.0424 | 0.0100 | 0.0127 | 0.0052 | 0.0134 |
| familiar | hybrid_perfect (PRIV.) | 0.0001 | 0.0003 | 0.0090 | 0.0113 | 0.0044 | 0.0112 |
| familiar | reference_temporal (PRIV.) | 0.0000 | 0.0000 | 0.0063 | 0.0095 | 0.0036 | 0.0092 |
| familiar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0063 | 0.0095 | 0.0036 | 0.0092 |
| polygons | network | 0.0998 | 0.3518 | 0.4270 | 0.4188 | 0.1678 | 0.4144 |
| polygons | mem_est | 0.0450 | 0.2585 | 0.2772 | 0.2500 | 0.2387 | 0.2494 |
| polygons | mem_true (PRIV.) | 0.0449 | 0.2582 | 0.2772 | 0.2501 | 0.2387 | 0.2494 |
| polygons | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2279 | 0.2391 |
| polygons | hybrid_est | 0.0933 | 0.3295 | 0.4266 | 0.4187 | 0.1672 | 0.4122 |
| polygons | hybrid_true (PRIV.) | 0.0931 | 0.3293 | 0.4266 | 0.4187 | 0.1672 | 0.4121 |
| polygons | hybrid_perfect (PRIV.) | 0.0998 | 0.0003 | 0.4270 | 0.4188 | 0.1629 | 0.3995 |
| polygons | reference_temporal (PRIV.) | 0.1783 | 0.3978 | 0.4308 | 0.4077 | 0.1809 | 0.4068 |
| polygons | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_10 | network | 0.1239 | 0.5304 | 0.4476 | 0.3309 | 0.1355 | 0.3388 |
| scale_10 | mem_est | 0.0928 | 0.2362 | 0.2505 | 0.2515 | 0.2392 | 0.2508 |
| scale_10 | mem_true (PRIV.) | 0.0918 | 0.2362 | 0.2505 | 0.2516 | 0.2392 | 0.2508 |
| scale_10 | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2300 | 0.2444 |
| scale_10 | hybrid_est | 0.1169 | 0.4984 | 0.4476 | 0.3321 | 0.1351 | 0.3369 |
| scale_10 | hybrid_true (PRIV.) | 0.1139 | 0.4985 | 0.4476 | 0.3321 | 0.1351 | 0.3369 |
| scale_10 | hybrid_perfect (PRIV.) | 0.1239 | 0.0002 | 0.4476 | 0.3309 | 0.1319 | 0.3280 |
| scale_10 | reference_temporal (PRIV.) | 0.1424 | 0.5753 | 0.4444 | 0.3325 | 0.1374 | 0.3397 |
| scale_10 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0035 | 0.0072 | 0.0026 | 0.0071 |
| scale_20 | network | 0.0348 | 0.2590 | 0.2269 | 0.2370 | 0.1102 | 0.2396 |
| scale_20 | mem_est | 0.0727 | 0.2070 | 0.2473 | 0.2509 | 0.2452 | 0.2500 |
| scale_20 | mem_true (PRIV.) | 0.0728 | 0.2079 | 0.2473 | 0.2500 | 0.2452 | 0.2491 |
| scale_20 | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2407 | 0.2470 |
| scale_20 | hybrid_est | 0.0379 | 0.1330 | 0.2248 | 0.2381 | 0.1101 | 0.2389 |
| scale_20 | hybrid_true (PRIV.) | 0.0378 | 0.1318 | 0.2250 | 0.2375 | 0.1096 | 0.2382 |
| scale_20 | hybrid_perfect (PRIV.) | 0.0348 | 0.0003 | 0.2269 | 0.2370 | 0.1084 | 0.2356 |
| scale_20 | reference_temporal (PRIV.) | 0.0717 | 0.1389 | 0.1052 | 0.3134 | 0.1454 | 0.3093 |
| scale_20 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0096 | 0.0189 | 0.0086 | 0.0188 |
| geometry | network | 0.2158 | 0.4191 | 0.4921 | 0.5044 | 0.2001 | 0.4993 |
| geometry | mem_est | 0.0502 | 0.2042 | 0.2665 | 0.2505 | 0.2373 | 0.2470 |
| geometry | mem_true (PRIV.) | 0.0503 | 0.2085 | 0.2667 | 0.2506 | 0.2375 | 0.2471 |
| geometry | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2273 | 0.2374 |
| geometry | hybrid_est | 0.2033 | 0.3211 | 0.4899 | 0.5017 | 0.1969 | 0.4895 |
| geometry | hybrid_true (PRIV.) | 0.2036 | 0.3291 | 0.4904 | 0.5021 | 0.1974 | 0.4902 |
| geometry | hybrid_perfect (PRIV.) | 0.2158 | 0.0003 | 0.4921 | 0.5044 | 0.1932 | 0.4791 |
| geometry | reference_temporal (PRIV.) | 0.2193 | 0.3935 | 0.4777 | 0.4297 | 0.2030 | 0.4303 |
| geometry | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| motion | network | 0.0001 | 0.0019 | 0.0080 | 0.0175 | 0.0064 | 0.0163 |
| motion | mem_est | 0.0734 | 0.2129 | 0.2531 | 0.2501 | 0.2340 | 0.2481 |
| motion | mem_true (PRIV.) | 0.0737 | 0.2097 | 0.2552 | 0.2497 | 0.2337 | 0.2474 |
| motion | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2248 | 0.2392 |
| motion | hybrid_est | 0.0070 | 0.0549 | 0.0090 | 0.0194 | 0.0079 | 0.0209 |
| motion | hybrid_true (PRIV.) | 0.0071 | 0.0557 | 0.0122 | 0.0195 | 0.0079 | 0.0210 |
| motion | hybrid_perfect (PRIV.) | 0.0001 | 0.0003 | 0.0080 | 0.0175 | 0.0063 | 0.0161 |
| motion | reference_temporal (PRIV.) | 0.1750 | 0.2105 | 0.3456 | 0.2719 | 0.1068 | 0.2705 |
| motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0054 | 0.0127 | 0.0046 | 0.0117 |
| combined | network | 0.2110 | 0.4500 | 0.4844 | 0.5094 | 0.1879 | 0.5012 |
| combined | mem_est | 0.0490 | 0.1879 | 0.2617 | 0.2491 | 0.2292 | 0.2445 |
| combined | mem_true (PRIV.) | 0.0490 | 0.1860 | 0.2620 | 0.2491 | 0.2290 | 0.2444 |
| combined | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2144 | 0.2294 |
| combined | hybrid_est | 0.1939 | 0.3073 | 0.4823 | 0.5061 | 0.1835 | 0.4857 |
| combined | hybrid_true (PRIV.) | 0.1943 | 0.3036 | 0.4833 | 0.5063 | 0.1835 | 0.4857 |
| combined | hybrid_perfect (PRIV.) | 0.2110 | 0.0002 | 0.4844 | 0.5094 | 0.1752 | 0.4642 |
| combined | reference_temporal (PRIV.) | 0.1946 | 0.1474 | 0.4566 | 0.4101 | 0.2321 | 0.3873 |
| combined | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| shape_unfamiliar | network | 0.1755 | 0.4070 | 0.4678 | 0.4775 | 0.1853 | 0.4717 |
| shape_unfamiliar | mem_est | 0.0481 | 0.2169 | 0.2685 | 0.2499 | 0.2351 | 0.2470 |
| shape_unfamiliar | mem_true (PRIV.) | 0.0481 | 0.2176 | 0.2686 | 0.2499 | 0.2351 | 0.2470 |
| shape_unfamiliar | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2232 | 0.2353 |
| shape_unfamiliar | hybrid_est | 0.1635 | 0.3193 | 0.4663 | 0.4755 | 0.1825 | 0.4625 |
| shape_unfamiliar | hybrid_true (PRIV.) | 0.1637 | 0.3207 | 0.4668 | 0.4757 | 0.1827 | 0.4627 |
| shape_unfamiliar | hybrid_perfect (PRIV.) | 0.1755 | 0.0002 | 0.4678 | 0.4775 | 0.1771 | 0.4476 |
| shape_unfamiliar | reference_temporal (PRIV.) | 0.1974 | 0.3129 | 0.4550 | 0.4158 | 0.2053 | 0.4081 |
| shape_unfamiliar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| size_or_motion | network | 0.0529 | 0.2637 | 0.2191 | 0.1951 | 0.0840 | 0.1982 |
| size_or_motion | mem_est | 0.0796 | 0.2187 | 0.2503 | 0.2508 | 0.2394 | 0.2496 |
| size_or_motion | mem_true (PRIV.) | 0.0794 | 0.2179 | 0.2510 | 0.2504 | 0.2394 | 0.2491 |
| size_or_motion | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2318 | 0.2435 |
| size_or_motion | hybrid_est | 0.0539 | 0.2288 | 0.2188 | 0.1965 | 0.0844 | 0.1989 |
| size_or_motion | hybrid_true (PRIV.) | 0.0530 | 0.2287 | 0.2199 | 0.1964 | 0.0842 | 0.1987 |
| size_or_motion | hybrid_perfect (PRIV.) | 0.0529 | 0.0003 | 0.2191 | 0.1951 | 0.0822 | 0.1932 |
| size_or_motion | reference_temporal (PRIV.) | 0.1297 | 0.3082 | 0.2903 | 0.3059 | 0.1299 | 0.3065 |
| size_or_motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0064 | 0.0129 | 0.0053 | 0.0126 |

## Reconstruction Brier by category (degraded)

| group | label | now | before | later | never | unobserved | box_hidden |
|---|---|---|---|---|---|---|---|
| familiar | network | 0.0001 | 0.0000 | 0.0086 | 0.0112 | 0.0044 | 0.0110 |
| familiar | mem_est | 0.0690 | 0.2020 | 0.2560 | 0.2525 | 0.2394 | 0.2517 |
| familiar | mem_true (PRIV.) | 0.0679 | 0.1776 | 0.2481 | 0.2523 | 0.2385 | 0.2509 |
| familiar | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2356 | 0.2457 |
| familiar | hybrid_est | 0.0114 | 0.0485 | 0.0175 | 0.0154 | 0.0066 | 0.0160 |
| familiar | hybrid_true (PRIV.) | 0.0098 | 0.0357 | 0.0091 | 0.0149 | 0.0063 | 0.0153 |
| familiar | hybrid_perfect (PRIV.) | 0.0001 | 0.0003 | 0.0086 | 0.0112 | 0.0044 | 0.0110 |
| familiar | reference_temporal (PRIV.) | 0.0000 | 0.0000 | 0.0063 | 0.0095 | 0.0036 | 0.0092 |
| familiar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0063 | 0.0095 | 0.0036 | 0.0092 |
| polygons | network | 0.1053 | 0.3511 | 0.4056 | 0.4080 | 0.1609 | 0.4038 |
| polygons | mem_est | 0.0366 | 0.2153 | 0.2631 | 0.2505 | 0.2350 | 0.2480 |
| polygons | mem_true (PRIV.) | 0.0365 | 0.2148 | 0.2631 | 0.2505 | 0.2350 | 0.2480 |
| polygons | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2279 | 0.2391 |
| polygons | hybrid_est | 0.0975 | 0.2783 | 0.3767 | 0.4045 | 0.1580 | 0.3965 |
| polygons | hybrid_true (PRIV.) | 0.0975 | 0.2780 | 0.3767 | 0.4046 | 0.1580 | 0.3965 |
| polygons | hybrid_perfect (PRIV.) | 0.1053 | 0.0003 | 0.4056 | 0.4080 | 0.1560 | 0.3888 |
| polygons | reference_temporal (PRIV.) | 0.1783 | 0.3978 | 0.4308 | 0.4077 | 0.1809 | 0.4068 |
| polygons | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_10 | network | 0.1301 | 0.5223 | 0.4351 | 0.3306 | 0.1343 | 0.3383 |
| scale_10 | mem_est | 0.0740 | 0.1909 | 0.2275 | 0.2559 | 0.2361 | 0.2544 |
| scale_10 | mem_true (PRIV.) | 0.0739 | 0.1827 | 0.2198 | 0.2554 | 0.2355 | 0.2537 |
| scale_10 | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2300 | 0.2444 |
| scale_10 | hybrid_est | 0.1162 | 0.4185 | 0.4221 | 0.3318 | 0.1330 | 0.3354 |
| scale_10 | hybrid_true (PRIV.) | 0.1150 | 0.3918 | 0.4266 | 0.3293 | 0.1315 | 0.3326 |
| scale_10 | hybrid_perfect (PRIV.) | 0.1301 | 0.0002 | 0.4351 | 0.3306 | 0.1307 | 0.3276 |
| scale_10 | reference_temporal (PRIV.) | 0.1424 | 0.5753 | 0.4444 | 0.3325 | 0.1374 | 0.3397 |
| scale_10 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0035 | 0.0072 | 0.0026 | 0.0071 |
| scale_20 | network | 0.0327 | 0.2547 | 0.2253 | 0.2346 | 0.1089 | 0.2372 |
| scale_20 | mem_est | 0.0569 | 0.2319 | 0.2463 | 0.2517 | 0.2442 | 0.2512 |
| scale_20 | mem_true (PRIV.) | 0.0567 | 0.2252 | 0.2451 | 0.2514 | 0.2436 | 0.2508 |
| scale_20 | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2407 | 0.2470 |
| scale_20 | hybrid_est | 0.0354 | 0.2193 | 0.2286 | 0.2362 | 0.1092 | 0.2382 |
| scale_20 | hybrid_true (PRIV.) | 0.0351 | 0.2131 | 0.2282 | 0.2362 | 0.1092 | 0.2382 |
| scale_20 | hybrid_perfect (PRIV.) | 0.0327 | 0.0003 | 0.2253 | 0.2346 | 0.1071 | 0.2333 |
| scale_20 | reference_temporal (PRIV.) | 0.0717 | 0.1389 | 0.1052 | 0.3134 | 0.1454 | 0.3093 |
| scale_20 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0096 | 0.0189 | 0.0086 | 0.0188 |
| geometry | network | 0.2252 | 0.4144 | 0.4817 | 0.4932 | 0.1929 | 0.4883 |
| geometry | mem_est | 0.0412 | 0.1854 | 0.2539 | 0.2500 | 0.2348 | 0.2453 |
| geometry | mem_true (PRIV.) | 0.0412 | 0.1843 | 0.2540 | 0.2500 | 0.2345 | 0.2451 |
| geometry | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2273 | 0.2374 |
| geometry | hybrid_est | 0.2111 | 0.2949 | 0.4545 | 0.4890 | 0.1883 | 0.4758 |
| geometry | hybrid_true (PRIV.) | 0.2114 | 0.2945 | 0.4548 | 0.4891 | 0.1883 | 0.4758 |
| geometry | hybrid_perfect (PRIV.) | 0.2252 | 0.0003 | 0.4817 | 0.4932 | 0.1859 | 0.4682 |
| geometry | reference_temporal (PRIV.) | 0.2193 | 0.3935 | 0.4777 | 0.4297 | 0.2030 | 0.4303 |
| geometry | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| motion | network | 0.0002 | 0.0015 | 0.0082 | 0.0177 | 0.0066 | 0.0165 |
| motion | mem_est | 0.0610 | 0.1919 | 0.2436 | 0.2537 | 0.2325 | 0.2503 |
| motion | mem_true (PRIV.) | 0.0610 | 0.1932 | 0.2475 | 0.2535 | 0.2326 | 0.2499 |
| motion | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2248 | 0.2392 |
| motion | hybrid_est | 0.0076 | 0.0544 | 0.0093 | 0.0238 | 0.0105 | 0.0241 |
| motion | hybrid_true (PRIV.) | 0.0079 | 0.0593 | 0.0125 | 0.0236 | 0.0105 | 0.0239 |
| motion | hybrid_perfect (PRIV.) | 0.0002 | 0.0003 | 0.0082 | 0.0177 | 0.0065 | 0.0164 |
| motion | reference_temporal (PRIV.) | 0.1750 | 0.2105 | 0.3456 | 0.2719 | 0.1068 | 0.2705 |
| motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0054 | 0.0127 | 0.0046 | 0.0117 |
| combined | network | 0.2195 | 0.4377 | 0.4738 | 0.4997 | 0.1808 | 0.4911 |
| combined | mem_est | 0.0413 | 0.1524 | 0.2533 | 0.2490 | 0.2262 | 0.2417 |
| combined | mem_true (PRIV.) | 0.0415 | 0.1495 | 0.2536 | 0.2490 | 0.2259 | 0.2414 |
| combined | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2144 | 0.2294 |
| combined | hybrid_est | 0.2028 | 0.2465 | 0.4675 | 0.4962 | 0.1742 | 0.4722 |
| combined | hybrid_true (PRIV.) | 0.2034 | 0.2421 | 0.4685 | 0.4966 | 0.1742 | 0.4722 |
| combined | hybrid_perfect (PRIV.) | 0.2195 | 0.0002 | 0.4738 | 0.4997 | 0.1687 | 0.4553 |
| combined | reference_temporal (PRIV.) | 0.1946 | 0.1474 | 0.4566 | 0.4101 | 0.2321 | 0.3873 |
| combined | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| shape_unfamiliar | network | 0.1833 | 0.4011 | 0.4537 | 0.4670 | 0.1782 | 0.4611 |
| shape_unfamiliar | mem_est | 0.0397 | 0.1844 | 0.2568 | 0.2498 | 0.2320 | 0.2450 |
| shape_unfamiliar | mem_true (PRIV.) | 0.0397 | 0.1829 | 0.2569 | 0.2499 | 0.2318 | 0.2448 |
| shape_unfamiliar | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2232 | 0.2353 |
| shape_unfamiliar | hybrid_est | 0.1705 | 0.2732 | 0.4329 | 0.4633 | 0.1735 | 0.4482 |
| shape_unfamiliar | hybrid_true (PRIV.) | 0.1708 | 0.2715 | 0.4333 | 0.4634 | 0.1735 | 0.4481 |
| shape_unfamiliar | hybrid_perfect (PRIV.) | 0.1833 | 0.0002 | 0.4537 | 0.4670 | 0.1702 | 0.4374 |
| shape_unfamiliar | reference_temporal (PRIV.) | 0.1974 | 0.3129 | 0.4550 | 0.4158 | 0.2053 | 0.4081 |
| shape_unfamiliar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| size_or_motion | network | 0.0543 | 0.2595 | 0.2146 | 0.1943 | 0.0832 | 0.1973 |
| size_or_motion | mem_est | 0.0640 | 0.2049 | 0.2397 | 0.2538 | 0.2376 | 0.2520 |
| size_or_motion | mem_true (PRIV.) | 0.0638 | 0.2004 | 0.2382 | 0.2534 | 0.2372 | 0.2515 |
| size_or_motion | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2318 | 0.2435 |
| size_or_motion | hybrid_est | 0.0531 | 0.2307 | 0.2120 | 0.1973 | 0.0842 | 0.1993 |
| size_or_motion | hybrid_true (PRIV.) | 0.0526 | 0.2214 | 0.2143 | 0.1963 | 0.0837 | 0.1982 |
| size_or_motion | hybrid_perfect (PRIV.) | 0.0543 | 0.0003 | 0.2146 | 0.1943 | 0.0815 | 0.1924 |
| size_or_motion | reference_temporal (PRIV.) | 0.1297 | 0.3082 | 0.2903 | 0.3059 | 0.1299 | 0.3065 |
| size_or_motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0064 | 0.0129 | 0.0053 | 0.0126 |

## Forecast Brier by horizon (standard)

| group | label | t+1 | t+2 | t+3 | t+4 | all | log loss | clipping rate |
|---|---|---|---|---|---|---|---|---|
| familiar | persistence | 0.0146 | 0.0265 | 0.0384 | 0.0474 | 0.0302 | 0.342 | 0.041 |
| familiar | extrapolation | 0.0038 | 0.0084 | 0.0135 | 0.0193 | 0.0106 | 0.114 | 0.103 |
| familiar | forecaster | 0.0031 | 0.0045 | 0.0061 | 0.0079 | 0.0052 | 0.017 | 0.042 |
| familiar | reference_forecast (PRIV.) | 0.0016 | 0.0026 | 0.0037 | 0.0047 | 0.0030 | 0.009 | 0.982 |
| familiar | oracle_forecast (PRIV.) | 0.0016 | 0.0026 | 0.0037 | 0.0047 | 0.0030 | 0.009 | 0.982 |
| polygons | persistence | 0.0252 | 0.0302 | 0.0359 | 0.0406 | 0.0323 | 0.328 | 0.030 |
| polygons | extrapolation | 0.0228 | 0.0241 | 0.0255 | 0.0269 | 0.0246 | 0.242 | 0.093 |
| polygons | forecaster | 0.0197 | 0.0219 | 0.0229 | 0.0235 | 0.0218 | 0.140 | 0.031 |
| polygons | reference_forecast (PRIV.) | 0.0286 | 0.0287 | 0.0288 | 0.0288 | 0.0287 | 0.351 | 0.972 |
| polygons | oracle_forecast (PRIV.) | 0.0006 | 0.0011 | 0.0015 | 0.0018 | 0.0012 | 0.004 | 0.992 |
| scale_10 | persistence | 0.0199 | 0.0262 | 0.0335 | 0.0390 | 0.0288 | 0.305 | 0.031 |
| scale_10 | extrapolation | 0.0165 | 0.0178 | 0.0196 | 0.0212 | 0.0186 | 0.183 | 0.094 |
| scale_10 | forecaster | 0.0152 | 0.0174 | 0.0190 | 0.0198 | 0.0176 | 0.098 | 0.031 |
| scale_10 | reference_forecast (PRIV.) | 0.0230 | 0.0242 | 0.0254 | 0.0266 | 0.0246 | 0.304 | 0.978 |
| scale_10 | oracle_forecast (PRIV.) | 0.0008 | 0.0015 | 0.0020 | 0.0023 | 0.0016 | 0.005 | 0.990 |
| scale_20 | persistence | 0.0353 | 0.0452 | 0.0558 | 0.0650 | 0.0490 | 0.522 | 0.045 |
| scale_20 | extrapolation | 0.0295 | 0.0330 | 0.0386 | 0.0448 | 0.0358 | 0.376 | 0.106 |
| scale_20 | forecaster | 0.0284 | 0.0314 | 0.0345 | 0.0376 | 0.0326 | 0.228 | 0.047 |
| scale_20 | reference_forecast (PRIV.) | 0.0391 | 0.0412 | 0.0436 | 0.0463 | 0.0422 | 0.515 | 0.971 |
| scale_20 | oracle_forecast (PRIV.) | 0.0034 | 0.0048 | 0.0064 | 0.0082 | 0.0055 | 0.016 | 0.969 |
| geometry | persistence | 0.0345 | 0.0389 | 0.0425 | 0.0452 | 0.0398 | 0.407 | 0.033 |
| geometry | extrapolation | 0.0318 | 0.0327 | 0.0335 | 0.0341 | 0.0329 | 0.331 | 0.097 |
| geometry | forecaster | 0.0256 | 0.0281 | 0.0290 | 0.0294 | 0.0279 | 0.233 | 0.034 |
| geometry | reference_forecast (PRIV.) | 0.0339 | 0.0338 | 0.0337 | 0.0334 | 0.0337 | 0.403 | 0.966 |
| geometry | oracle_forecast (PRIV.) | 0.0007 | 0.0010 | 0.0013 | 0.0015 | 0.0011 | 0.004 | 0.991 |
| motion | persistence | 0.0215 | 0.0376 | 0.0515 | 0.0640 | 0.0418 | 0.471 | 0.041 |
| motion | extrapolation | 0.0047 | 0.0096 | 0.0155 | 0.0222 | 0.0122 | 0.130 | 0.144 |
| motion | forecaster | 0.0111 | 0.0201 | 0.0291 | 0.0378 | 0.0233 | 0.151 | 0.040 |
| motion | reference_forecast (PRIV.) | 0.0351 | 0.0421 | 0.0484 | 0.0537 | 0.0440 | 0.560 | 0.977 |
| motion | oracle_forecast (PRIV.) | 0.0019 | 0.0031 | 0.0042 | 0.0053 | 0.0035 | 0.010 | 0.981 |
| combined | persistence | 0.0361 | 0.0410 | 0.0453 | 0.0490 | 0.0423 | 0.435 | 0.033 |
| combined | extrapolation | 0.0319 | 0.0328 | 0.0339 | 0.0349 | 0.0332 | 0.336 | 0.137 |
| combined | forecaster | 0.0280 | 0.0338 | 0.0380 | 0.0410 | 0.0346 | 0.289 | 0.035 |
| combined | reference_forecast (PRIV.) | 0.0421 | 0.0431 | 0.0443 | 0.0451 | 0.0435 | 0.541 | 0.966 |
| combined | oracle_forecast (PRIV.) | 0.0007 | 0.0010 | 0.0012 | 0.0015 | 0.0011 | 0.003 | 0.993 |
| shape_unfamiliar | persistence | 0.0319 | 0.0367 | 0.0412 | 0.0449 | 0.0381 | 0.390 | 0.032 |
| shape_unfamiliar | extrapolation | 0.0288 | 0.0299 | 0.0310 | 0.0320 | 0.0303 | 0.303 | 0.109 |
| shape_unfamiliar | forecaster | 0.0244 | 0.0279 | 0.0300 | 0.0313 | 0.0281 | 0.220 | 0.033 |
| shape_unfamiliar | reference_forecast (PRIV.) | 0.0348 | 0.0352 | 0.0356 | 0.0358 | 0.0353 | 0.432 | 0.968 |
| shape_unfamiliar | oracle_forecast (PRIV.) | 0.0007 | 0.0011 | 0.0013 | 0.0016 | 0.0011 | 0.004 | 0.992 |
| size_or_motion | persistence | 0.0256 | 0.0363 | 0.0469 | 0.0560 | 0.0399 | 0.433 | 0.039 |
| size_or_motion | extrapolation | 0.0169 | 0.0201 | 0.0245 | 0.0294 | 0.0222 | 0.230 | 0.115 |
| size_or_motion | forecaster | 0.0182 | 0.0229 | 0.0275 | 0.0317 | 0.0245 | 0.159 | 0.039 |
| size_or_motion | reference_forecast (PRIV.) | 0.0324 | 0.0358 | 0.0392 | 0.0422 | 0.0370 | 0.460 | 0.975 |
| size_or_motion | oracle_forecast (PRIV.) | 0.0021 | 0.0031 | 0.0042 | 0.0053 | 0.0035 | 0.010 | 0.980 |

## Where the object pixels are (share by category; all frames)

| family | now | before | later | never | before share of box hidden | observed this ping (last frame) | observed so far (last frame) |
|---|---|---|---|---|---|---|---|
| familiar | 0.110 | 0.008 | 0.008 | 0.874 | 0.017 | 0.114 | 0.126 |
| polygons | 0.179 | 0.005 | 0.006 | 0.811 | 0.044 | 0.181 | 0.189 |
| scale_10 | 0.173 | 0.009 | 0.008 | 0.810 | 0.022 | 0.180 | 0.190 |
| scale_20 | 0.074 | 0.007 | 0.007 | 0.912 | 0.012 | 0.074 | 0.088 |
| geometry | 0.198 | 0.007 | 0.008 | 0.787 | 0.051 | 0.198 | 0.213 |
| motion | 0.100 | 0.012 | 0.011 | 0.876 | 0.043 | 0.102 | 0.124 |
| combined | 0.192 | 0.013 | 0.012 | 0.783 | 0.082 | 0.194 | 0.217 |

## Share of category-2 pixels each memory has data for (the rest fall back to the network)

| family | condition | est | true | perfect |
|---|---|---|---|---|
| familiar | standard | 0.677 | 0.546 | 1.000 |
| familiar | degraded | 0.374 | 0.492 | 1.000 |
| polygons | standard | 0.307 | 0.308 | 1.000 |
| polygons | degraded | 0.391 | 0.395 | 1.000 |
| scale_10 | standard | 0.531 | 0.531 | 1.000 |
| scale_10 | degraded | 0.502 | 0.512 | 1.000 |
| scale_20 | standard | 0.535 | 0.571 | 1.000 |
| scale_20 | degraded | 0.488 | 0.559 | 1.000 |
| geometry | standard | 0.455 | 0.451 | 1.000 |
| geometry | degraded | 0.488 | 0.505 | 1.000 |
| motion | standard | 0.513 | 0.541 | 1.000 |
| motion | degraded | 0.498 | 0.514 | 1.000 |
| combined | standard | 0.462 | 0.469 | 1.000 |
| combined | degraded | 0.546 | 0.560 | 1.000 |

## Motion estimated from sonar (shape-agnostic reader)

| family | condition | anchored | exact offsets | exact steps | mean offset error (px) |
|---|---|---|---|---|---|
| familiar | standard | 1.000 | 0.925 | 0.939 | 0.155 |
| familiar | degraded | 1.000 | 0.863 | 0.862 | 0.151 |
| polygons | standard | 1.000 | 0.995 | 0.991 | 0.005 |
| polygons | degraded | 1.000 | 0.995 | 0.991 | 0.005 |
| scale_10 | standard | 1.000 | 0.988 | 0.973 | 0.012 |
| scale_10 | degraded | 1.000 | 0.898 | 0.907 | 0.108 |
| scale_20 | standard | 1.000 | 0.875 | 0.943 | 0.264 |
| scale_20 | degraded | 1.000 | 0.833 | 0.864 | 0.207 |
| geometry | standard | 1.000 | 0.964 | 0.985 | 0.036 |
| geometry | degraded | 1.000 | 0.983 | 0.991 | 0.017 |
| motion | standard | 1.000 | 0.941 | 0.924 | 0.066 |
| motion | degraded | 1.000 | 0.861 | 0.852 | 0.144 |
| combined | standard | 1.000 | 0.969 | 0.973 | 0.031 |
| combined | degraded | 1.000 | 0.953 | 0.987 | 0.047 |

Device: mps. Protected files: {'verified_files': 2051, 'changed_files': []}.
