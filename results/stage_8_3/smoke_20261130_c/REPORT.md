# Stage 8.3 report (smoke)

Scenes: 2 (seed 839902); south pose. PRIVILEGED rows are labelled. Plain Brier unless stated; D3 and D4 use balanced Brier. No correction for multiplicity is applied to the 20 contrasts. Categories are built on the true acoustic evidence (evaluator-only).

## Verdicts

- **M1** (On pixels hidden now but evidenced in an earlier ping (category 2), does adding the acoustic memory (shape-agnostic reader, estimated motion) to the Stage 8.2 temporal network help on shape-unfamiliar objects (hybrid - network)? Category 2 is mostly free floor near the object, wholly lit at one ping and not wholly lit later (mostly partly lit, at the shadow edges); where the memory has no data the hybrid equals the network.): supported
- **M2** (Does the hybrid (memory on remembered hidden pixels, network elsewhere) beat the network on all hidden pixels near shape-unfamiliar objects (categories 2-4 inside the dilated box)?): supported
- **F1** (Does a temporal sonar forecaster beat persistence of the network's reconstruction, 1-4 pings ahead, on familiar shapes (whole tile)?): contradicted
- **F2** (How far is the forecaster from the PRIVILEGED perfect-geometry trajectory reference rolled forward (familiar shapes)?): descriptive (gap reported)

## Contrasts (first - second, scene-paired 95% interval)

| id | role | result | first | second |
|---|---|---|---|---|
| M1_memory_vs_network | primary | -0.0391 [-0.0588, -0.0194] | 0.5692 | 0.6083 |
| M2_hybrid_vs_network | primary | -0.0035 [-0.0054, -0.0016] | 0.4860 | 0.4895 |
| F1_forecaster_vs_persistence | primary | +0.1310 [+0.1222, +0.1397] | 0.1569 | 0.0260 |
| F2_forecaster_vs_reference | primary | +0.1551 [+0.1542, +0.1560] | 0.1569 | 0.0019 |
| S1_memory_vs_network_familiar | secondary | +0.0000 [+0.0000, +0.0000] | 0.0000 | 0.0000 |
| S2_hybrid_vs_network_familiar | secondary | +0.0036 [+0.0007, +0.0065] | 0.0037 | 0.0001 |
| S3_motion_cost | secondary | +0.0000 [+0.0000, +0.0000] | 0.5692 | 0.5692 |
| S4_perception_cost | secondary | +0.5690 [+0.4715, +0.6664] | 0.5692 | 0.0002 |
| S5_hybrid_ceiling | secondary | -0.0107 [-0.0159, -0.0055] | 0.4787 | 0.4895 |
| S6_memory_vs_network_degraded | secondary | -0.1536 [-0.2660, -0.0412] | 0.4371 | 0.5907 |
| S7_hybrid_vs_network_degraded | secondary | -0.0114 [-0.0193, -0.0035] | 0.4710 | 0.4824 |
| D1_before_share_motion_vs_familiar | secondary | +0.0200 [-0.0011, +0.0412] | 0.0213 | 0.0013 |
| D2_before_share_combined_vs_geometry | secondary | +0.0234 [-0.0012, +0.0481] | 0.0347 | 0.0113 |
| D3_hybrid_gain_motion_vs_familiar | secondary | +0.0032 [-0.0005, +0.0069] | 0.0064 | 0.0032 |
| D4_hybrid_gain_combined_vs_geometry | secondary | -0.0033 [-0.0061, -0.0004] | -0.0036 | -0.0003 |
| S8_extrapolation_vs_persistence | secondary | -0.0222 [-0.0308, -0.0135] | 0.0038 | 0.0260 |
| S9_forecaster_vs_persistence_unfamiliar | secondary | +0.1117 [+0.1048, +0.1187] | 0.1494 | 0.0377 |
| S10_forecaster_vs_oracle_unfamiliar | secondary | +0.1485 [+0.1485, +0.1486] | 0.1494 | 0.0009 |
| S11_forecaster_vs_persistence_degraded | secondary | +0.1311 [+0.1224, +0.1398] | 0.1571 | 0.0260 |
| S12_forecaster_vs_extrapolation | secondary | +0.1531 [+0.1530, +0.1532] | 0.1569 | 0.0038 |

## Reconstruction Brier by category (standard)

| group | label | now | before | later | never | unobserved | box_hidden |
|---|---|---|---|---|---|---|---|
| familiar | network | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0000 | 0.0001 |
| familiar | mem_est | 0.1028 | 0.2500 | 0.2500 | 0.2492 | 0.2489 | 0.2492 |
| familiar | mem_true (PRIV.) | 0.1035 | 0.2500 | 0.2500 | 0.2454 | 0.2482 | 0.2454 |
| familiar | mem_perfect (PRIV.) | 0.0000 | 0.0001 | 0.2500 | 0.2500 | 0.2453 | 0.2497 |
| familiar | hybrid_est | 0.0038 | 0.0000 | 0.0000 | 0.0037 | 0.0019 | 0.0037 |
| familiar | hybrid_true (PRIV.) | 0.0038 | 0.0000 | 0.0000 | 0.0070 | 0.0027 | 0.0070 |
| familiar | hybrid_perfect (PRIV.) | 0.0000 | 0.0001 | 0.0000 | 0.0001 | 0.0000 | 0.0001 |
| familiar | reference_temporal (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| familiar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| polygons | network | 0.0817 | 0.4257 | 0.2969 | 0.4333 | 0.1875 | 0.4314 |
| polygons | mem_est | 0.0535 | 0.2500 | 0.2500 | 0.2521 | 0.2484 | 0.2520 |
| polygons | mem_true (PRIV.) | 0.0535 | 0.2500 | 0.2500 | 0.2521 | 0.2484 | 0.2520 |
| polygons | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2408 | 0.2496 |
| polygons | hybrid_est | 0.0786 | 0.4257 | 0.2969 | 0.4343 | 0.1882 | 0.4324 |
| polygons | hybrid_true (PRIV.) | 0.0786 | 0.4257 | 0.2969 | 0.4343 | 0.1882 | 0.4324 |
| polygons | hybrid_perfect (PRIV.) | 0.0817 | 0.0002 | 0.2969 | 0.4333 | 0.1873 | 0.4308 |
| polygons | reference_temporal (PRIV.) | 0.1681 | 0.5000 | 0.6805 | 0.4534 | 0.1904 | 0.4574 |
| polygons | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_10 | network | 0.0989 | 0.3590 | 0.6568 | 0.2999 | 0.1458 | 0.3006 |
| scale_10 | mem_est | 0.1352 | 0.0008 | 0.2500 | 0.2475 | 0.2391 | 0.2469 |
| scale_10 | mem_true (PRIV.) | 0.1359 | 0.2322 | 0.2500 | 0.2434 | 0.2410 | 0.2434 |
| scale_10 | mem_perfect (PRIV.) | 0.0000 | 0.0000 | 0.2500 | 0.2500 | 0.2357 | 0.2494 |
| scale_10 | hybrid_est | 0.0943 | 0.0008 | 0.6568 | 0.3084 | 0.1500 | 0.3082 |
| scale_10 | hybrid_true (PRIV.) | 0.0962 | 0.3589 | 0.6568 | 0.3085 | 0.1502 | 0.3092 |
| scale_10 | hybrid_perfect (PRIV.) | 0.0989 | 0.0000 | 0.6568 | 0.2999 | 0.1456 | 0.2997 |
| scale_10 | reference_temporal (PRIV.) | 0.2055 | 0.3571 | 1.0000 | 0.3139 | 0.1583 | 0.3151 |
| scale_10 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_20 | network | 0.0523 | 0.0000 | 0.0000 | 0.2267 | 0.1063 | 0.2262 |
| scale_20 | mem_est | 0.0989 | 0.2500 | 0.2500 | 0.2493 | 0.2496 | 0.2493 |
| scale_20 | mem_true (PRIV.) | 0.0993 | 0.2500 | 0.2500 | 0.2457 | 0.2484 | 0.2457 |
| scale_20 | mem_perfect (PRIV.) | 0.0000 | 0.0004 | 0.2500 | 0.2500 | 0.2485 | 0.2498 |
| scale_20 | hybrid_est | 0.0532 | 0.0000 | 0.0000 | 0.2283 | 0.1072 | 0.2278 |
| scale_20 | hybrid_true (PRIV.) | 0.0536 | 0.0000 | 0.0000 | 0.2289 | 0.1073 | 0.2283 |
| scale_20 | hybrid_perfect (PRIV.) | 0.0523 | 0.0004 | 0.0000 | 0.2267 | 0.1063 | 0.2262 |
| scale_20 | reference_temporal (PRIV.) | 0.0652 | 0.0000 | 0.0000 | 0.3240 | 0.1508 | 0.3233 |
| scale_20 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| geometry | network | 0.2879 | 0.8024 | 0.4692 | 0.5112 | 0.2269 | 0.5137 |
| geometry | mem_est | 0.0590 | 0.2577 | 0.2515 | 0.2525 | 0.2499 | 0.2525 |
| geometry | mem_true (PRIV.) | 0.0590 | 0.2577 | 0.2515 | 0.2525 | 0.2499 | 0.2525 |
| geometry | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2396 | 0.2472 |
| geometry | hybrid_est | 0.2817 | 0.7748 | 0.4655 | 0.5087 | 0.2256 | 0.5108 |
| geometry | hybrid_true (PRIV.) | 0.2817 | 0.7748 | 0.4655 | 0.5087 | 0.2256 | 0.5108 |
| geometry | hybrid_perfect (PRIV.) | 0.2879 | 0.0002 | 0.4692 | 0.5112 | 0.2234 | 0.5052 |
| geometry | reference_temporal (PRIV.) | 0.2173 | 0.5149 | 0.7369 | 0.4999 | 0.2395 | 0.5022 |
| geometry | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| motion | network | 0.0000 | 0.0011 | 0.0000 | 0.0007 | 0.0005 | 0.0007 |
| motion | mem_est | 0.1114 | 0.2316 | 0.2500 | 0.2495 | 0.2470 | 0.2487 |
| motion | mem_true (PRIV.) | 0.1095 | 0.2254 | 0.2500 | 0.2453 | 0.2451 | 0.2444 |
| motion | mem_perfect (PRIV.) | 0.0000 | 0.0001 | 0.2500 | 0.2500 | 0.2407 | 0.2447 |
| motion | hybrid_est | 0.0132 | 0.0737 | 0.0000 | 0.0041 | 0.0049 | 0.0070 |
| motion | hybrid_true (PRIV.) | 0.0109 | 0.0804 | 0.0000 | 0.0074 | 0.0064 | 0.0105 |
| motion | hybrid_perfect (PRIV.) | 0.0000 | 0.0001 | 0.0000 | 0.0007 | 0.0005 | 0.0007 |
| motion | reference_temporal (PRIV.) | 0.1496 | 0.2548 | 0.4800 | 0.2822 | 0.2004 | 0.2865 |
| motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| combined | network | 0.2383 | 0.5968 | 0.4034 | 0.5265 | 0.3110 | 0.5233 |
| combined | mem_est | 0.0570 | 0.2270 | 0.2738 | 0.2500 | 0.2472 | 0.2508 |
| combined | mem_true (PRIV.) | 0.0570 | 0.2270 | 0.2738 | 0.2500 | 0.2472 | 0.2508 |
| combined | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2361 | 0.2413 |
| combined | hybrid_est | 0.2241 | 0.5071 | 0.4034 | 0.5224 | 0.3050 | 0.5147 |
| combined | hybrid_true (PRIV.) | 0.2241 | 0.5071 | 0.4034 | 0.5224 | 0.3050 | 0.5147 |
| combined | hybrid_perfect (PRIV.) | 0.2383 | 0.0003 | 0.4034 | 0.5265 | 0.2951 | 0.5002 |
| combined | reference_temporal (PRIV.) | 0.2217 | 0.5261 | 0.4477 | 0.5017 | 0.3667 | 0.5021 |
| combined | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| shape_unfamiliar | network | 0.2026 | 0.6083 | 0.3898 | 0.4903 | 0.2418 | 0.4895 |
| shape_unfamiliar | mem_est | 0.0565 | 0.2449 | 0.2584 | 0.2515 | 0.2485 | 0.2518 |
| shape_unfamiliar | mem_true (PRIV.) | 0.0565 | 0.2449 | 0.2584 | 0.2515 | 0.2485 | 0.2518 |
| shape_unfamiliar | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2388 | 0.2460 |
| shape_unfamiliar | hybrid_est | 0.1948 | 0.5692 | 0.3886 | 0.4885 | 0.2396 | 0.4860 |
| shape_unfamiliar | hybrid_true (PRIV.) | 0.1948 | 0.5692 | 0.3886 | 0.4885 | 0.2396 | 0.4860 |
| shape_unfamiliar | hybrid_perfect (PRIV.) | 0.2026 | 0.0002 | 0.3898 | 0.4903 | 0.2353 | 0.4787 |
| shape_unfamiliar | reference_temporal (PRIV.) | 0.2024 | 0.5137 | 0.6217 | 0.4850 | 0.2655 | 0.4872 |
| shape_unfamiliar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| size_or_motion | network | 0.0504 | 0.0604 | 0.1095 | 0.1758 | 0.0842 | 0.1758 |
| size_or_motion | mem_est | 0.1152 | 0.1992 | 0.2500 | 0.2488 | 0.2452 | 0.2483 |
| size_or_motion | mem_true (PRIV.) | 0.1149 | 0.2347 | 0.2500 | 0.2448 | 0.2448 | 0.2445 |
| size_or_motion | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2416 | 0.2480 |
| size_or_motion | hybrid_est | 0.0535 | 0.0370 | 0.1095 | 0.1803 | 0.0874 | 0.1810 |
| size_or_motion | hybrid_true (PRIV.) | 0.0536 | 0.1000 | 0.1095 | 0.1816 | 0.0880 | 0.1827 |
| size_or_motion | hybrid_perfect (PRIV.) | 0.0504 | 0.0002 | 0.1095 | 0.1758 | 0.0841 | 0.1755 |
| size_or_motion | reference_temporal (PRIV.) | 0.1401 | 0.1869 | 0.3267 | 0.3067 | 0.1698 | 0.3083 |
| size_or_motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

## Reconstruction Brier by category (degraded)

| group | label | now | before | later | never | unobserved | box_hidden |
|---|---|---|---|---|---|---|---|
| familiar | network | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0000 | 0.0001 |
| familiar | mem_est | 0.0879 | 0.2500 | 0.2500 | 0.2505 | 0.2491 | 0.2505 |
| familiar | mem_true (PRIV.) | 0.0882 | 0.2500 | 0.2500 | 0.2468 | 0.2482 | 0.2468 |
| familiar | mem_perfect (PRIV.) | 0.0000 | 0.0001 | 0.2500 | 0.2500 | 0.2453 | 0.2497 |
| familiar | hybrid_est | 0.0078 | 0.0000 | 0.0000 | 0.0009 | 0.0004 | 0.0009 |
| familiar | hybrid_true (PRIV.) | 0.0080 | 0.0000 | 0.0000 | 0.0043 | 0.0013 | 0.0043 |
| familiar | hybrid_perfect (PRIV.) | 0.0000 | 0.0001 | 0.0000 | 0.0001 | 0.0000 | 0.0001 |
| familiar | reference_temporal (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| familiar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| polygons | network | 0.0788 | 0.3777 | 0.2633 | 0.4297 | 0.1854 | 0.4274 |
| polygons | mem_est | 0.0455 | 0.2500 | 0.2500 | 0.2536 | 0.2480 | 0.2536 |
| polygons | mem_true (PRIV.) | 0.0455 | 0.2500 | 0.2500 | 0.2536 | 0.2480 | 0.2536 |
| polygons | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2408 | 0.2496 |
| polygons | hybrid_est | 0.0755 | 0.3777 | 0.2633 | 0.4275 | 0.1846 | 0.4252 |
| polygons | hybrid_true (PRIV.) | 0.0755 | 0.3777 | 0.2633 | 0.4275 | 0.1846 | 0.4252 |
| polygons | hybrid_perfect (PRIV.) | 0.0788 | 0.0002 | 0.2633 | 0.4297 | 0.1853 | 0.4269 |
| polygons | reference_temporal (PRIV.) | 0.1681 | 0.5000 | 0.6805 | 0.4534 | 0.1904 | 0.4574 |
| polygons | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_10 | network | 0.0978 | 0.3576 | 0.4966 | 0.2978 | 0.1444 | 0.2983 |
| scale_10 | mem_est | 0.1130 | 0.0008 | 0.2500 | 0.2506 | 0.2406 | 0.2500 |
| scale_10 | mem_true (PRIV.) | 0.1137 | 0.2322 | 0.2500 | 0.2465 | 0.2425 | 0.2465 |
| scale_10 | mem_perfect (PRIV.) | 0.0000 | 0.0000 | 0.2500 | 0.2500 | 0.2357 | 0.2494 |
| scale_10 | hybrid_est | 0.0943 | 0.0008 | 0.4966 | 0.2977 | 0.1441 | 0.2973 |
| scale_10 | hybrid_true (PRIV.) | 0.0962 | 0.3574 | 0.4966 | 0.2978 | 0.1444 | 0.2983 |
| scale_10 | hybrid_perfect (PRIV.) | 0.0978 | 0.0000 | 0.4966 | 0.2978 | 0.1442 | 0.2974 |
| scale_10 | reference_temporal (PRIV.) | 0.2055 | 0.3571 | 1.0000 | 0.3139 | 0.1583 | 0.3151 |
| scale_10 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_20 | network | 0.0434 | 0.0000 | 0.0000 | 0.2240 | 0.1051 | 0.2235 |
| scale_20 | mem_est | 0.0798 | 0.2500 | 0.1554 | 0.2497 | 0.2488 | 0.2496 |
| scale_20 | mem_true (PRIV.) | 0.0802 | 0.2500 | 0.1554 | 0.2461 | 0.2476 | 0.2460 |
| scale_20 | mem_perfect (PRIV.) | 0.0000 | 0.0004 | 0.2500 | 0.2500 | 0.2485 | 0.2498 |
| scale_20 | hybrid_est | 0.0453 | 0.0000 | 0.0002 | 0.2242 | 0.1052 | 0.2237 |
| scale_20 | hybrid_true (PRIV.) | 0.0457 | 0.0000 | 0.0002 | 0.2247 | 0.1054 | 0.2242 |
| scale_20 | hybrid_perfect (PRIV.) | 0.0434 | 0.0004 | 0.0000 | 0.2240 | 0.1051 | 0.2235 |
| scale_20 | reference_temporal (PRIV.) | 0.0652 | 0.0000 | 0.0000 | 0.3240 | 0.1508 | 0.3233 |
| scale_20 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| geometry | network | 0.2890 | 0.8039 | 0.4581 | 0.5080 | 0.2231 | 0.5104 |
| geometry | mem_est | 0.0459 | 0.2190 | 0.2543 | 0.2523 | 0.2487 | 0.2521 |
| geometry | mem_true (PRIV.) | 0.0459 | 0.2190 | 0.2543 | 0.2523 | 0.2487 | 0.2521 |
| geometry | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2396 | 0.2472 |
| geometry | hybrid_est | 0.2768 | 0.6252 | 0.4529 | 0.5048 | 0.2208 | 0.5055 |
| geometry | hybrid_true (PRIV.) | 0.2768 | 0.6252 | 0.4529 | 0.5048 | 0.2208 | 0.5055 |
| geometry | hybrid_perfect (PRIV.) | 0.2890 | 0.0002 | 0.4581 | 0.5080 | 0.2196 | 0.5019 |
| geometry | reference_temporal (PRIV.) | 0.2173 | 0.5149 | 0.7369 | 0.4999 | 0.2395 | 0.5022 |
| geometry | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| motion | network | 0.0000 | 0.0005 | 0.0000 | 0.0006 | 0.0004 | 0.0005 |
| motion | mem_est | 0.0880 | 0.1436 | 0.2201 | 0.2494 | 0.2437 | 0.2473 |
| motion | mem_true (PRIV.) | 0.0900 | 0.2184 | 0.2500 | 0.2479 | 0.2465 | 0.2490 |
| motion | mem_perfect (PRIV.) | 0.0000 | 0.0001 | 0.2500 | 0.2500 | 0.2407 | 0.2447 |
| motion | hybrid_est | 0.0091 | 0.0415 | 0.0001 | 0.0021 | 0.0025 | 0.0037 |
| motion | hybrid_true (PRIV.) | 0.0092 | 0.1301 | 0.0000 | 0.0079 | 0.0082 | 0.0130 |
| motion | hybrid_perfect (PRIV.) | 0.0000 | 0.0001 | 0.0000 | 0.0006 | 0.0004 | 0.0005 |
| motion | reference_temporal (PRIV.) | 0.1496 | 0.2548 | 0.4800 | 0.2822 | 0.2004 | 0.2865 |
| motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| combined | network | 0.2475 | 0.5905 | 0.4072 | 0.5114 | 0.3012 | 0.5095 |
| combined | mem_est | 0.0426 | 0.1631 | 0.2728 | 0.2462 | 0.2411 | 0.2442 |
| combined | mem_true (PRIV.) | 0.0429 | 0.1636 | 0.2733 | 0.2454 | 0.2406 | 0.2435 |
| combined | mem_perfect (PRIV.) | 0.0000 | 0.0003 | 0.2500 | 0.2500 | 0.2361 | 0.2413 |
| combined | hybrid_est | 0.2293 | 0.3084 | 0.4066 | 0.4971 | 0.2822 | 0.4823 |
| combined | hybrid_true (PRIV.) | 0.2294 | 0.3106 | 0.4072 | 0.4922 | 0.2792 | 0.4782 |
| combined | hybrid_perfect (PRIV.) | 0.2475 | 0.0003 | 0.4072 | 0.5114 | 0.2858 | 0.4870 |
| combined | reference_temporal (PRIV.) | 0.2217 | 0.5261 | 0.4477 | 0.5017 | 0.3667 | 0.5021 |
| combined | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| shape_unfamiliar | network | 0.2051 | 0.5907 | 0.3762 | 0.4830 | 0.2366 | 0.4824 |
| shape_unfamiliar | mem_est | 0.0447 | 0.2107 | 0.2590 | 0.2507 | 0.2459 | 0.2499 |
| shape_unfamiliar | mem_true (PRIV.) | 0.0448 | 0.2109 | 0.2592 | 0.2504 | 0.2458 | 0.2497 |
| shape_unfamiliar | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2388 | 0.2460 |
| shape_unfamiliar | hybrid_est | 0.1939 | 0.4371 | 0.3743 | 0.4765 | 0.2292 | 0.4710 |
| shape_unfamiliar | hybrid_true (PRIV.) | 0.1939 | 0.4378 | 0.3745 | 0.4748 | 0.2282 | 0.4696 |
| shape_unfamiliar | hybrid_perfect (PRIV.) | 0.2051 | 0.0002 | 0.3762 | 0.4830 | 0.2302 | 0.4719 |
| shape_unfamiliar | reference_temporal (PRIV.) | 0.2024 | 0.5137 | 0.6217 | 0.4850 | 0.2655 | 0.4872 |
| shape_unfamiliar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| size_or_motion | network | 0.0470 | 0.0599 | 0.0828 | 0.1741 | 0.0833 | 0.1741 |
| size_or_motion | mem_est | 0.0936 | 0.1657 | 0.2243 | 0.2499 | 0.2444 | 0.2490 |
| size_or_motion | mem_true (PRIV.) | 0.0946 | 0.2416 | 0.2342 | 0.2469 | 0.2455 | 0.2472 |
| size_or_motion | mem_perfect (PRIV.) | 0.0000 | 0.0002 | 0.2500 | 0.2500 | 0.2416 | 0.2480 |
| size_or_motion | hybrid_est | 0.0496 | 0.0208 | 0.0828 | 0.1747 | 0.0839 | 0.1749 |
| size_or_motion | hybrid_true (PRIV.) | 0.0504 | 0.1246 | 0.0828 | 0.1768 | 0.0860 | 0.1785 |
| size_or_motion | hybrid_perfect (PRIV.) | 0.0470 | 0.0002 | 0.0828 | 0.1741 | 0.0832 | 0.1738 |
| size_or_motion | reference_temporal (PRIV.) | 0.1401 | 0.1869 | 0.3267 | 0.3067 | 0.1698 | 0.3083 |
| size_or_motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

## Forecast Brier by horizon (standard)

| group | label | t+1 | t+2 | t+3 | t+4 | all | log loss | clipping rate |
|---|---|---|---|---|---|---|---|---|
| familiar | persistence | 0.0110 | 0.0219 | 0.0329 | 0.0439 | 0.0260 | 0.297 | 0.037 |
| familiar | extrapolation | 0.0013 | 0.0029 | 0.0049 | 0.0073 | 0.0038 | 0.043 | 0.085 |
| familiar | forecaster | 0.1787 | 0.1796 | 0.1639 | 0.0909 | 0.1569 | 0.500 | 0.000 |
| familiar | reference_forecast (PRIV.) | 0.0007 | 0.0015 | 0.0024 | 0.0032 | 0.0019 | 0.006 | 0.988 |
| familiar | oracle_forecast (PRIV.) | 0.0007 | 0.0015 | 0.0024 | 0.0032 | 0.0019 | 0.006 | 0.988 |
| polygons | persistence | 0.0246 | 0.0297 | 0.0350 | 0.0383 | 0.0313 | 0.332 | 0.028 |
| polygons | extrapolation | 0.0208 | 0.0213 | 0.0220 | 0.0226 | 0.0216 | 0.224 | 0.078 |
| polygons | forecaster | 0.1747 | 0.1747 | 0.1573 | 0.0769 | 0.1500 | 0.486 | 0.000 |
| polygons | reference_forecast (PRIV.) | 0.0260 | 0.0259 | 0.0257 | 0.0253 | 0.0258 | 0.321 | 0.984 |
| polygons | oracle_forecast (PRIV.) | 0.0004 | 0.0009 | 0.0013 | 0.0016 | 0.0010 | 0.003 | 0.993 |
| scale_10 | persistence | 0.0175 | 0.0228 | 0.0286 | 0.0339 | 0.0250 | 0.272 | 0.031 |
| scale_10 | extrapolation | 0.0129 | 0.0136 | 0.0144 | 0.0155 | 0.0140 | 0.143 | 0.078 |
| scale_10 | forecaster | 0.1750 | 0.1752 | 0.1581 | 0.0784 | 0.1507 | 0.487 | 0.000 |
| scale_10 | reference_forecast (PRIV.) | 0.0209 | 0.0210 | 0.0210 | 0.0209 | 0.0209 | 0.269 | 0.990 |
| scale_10 | oracle_forecast (PRIV.) | 0.0005 | 0.0010 | 0.0015 | 0.0018 | 0.0011 | 0.003 | 0.993 |
| scale_20 | persistence | 0.0312 | 0.0385 | 0.0481 | 0.0607 | 0.0433 | 0.459 | 0.044 |
| scale_20 | extrapolation | 0.0259 | 0.0271 | 0.0289 | 0.0316 | 0.0281 | 0.304 | 0.091 |
| scale_20 | forecaster | 0.1841 | 0.1857 | 0.1722 | 0.1084 | 0.1657 | 0.519 | 0.000 |
| scale_20 | reference_forecast (PRIV.) | 0.0351 | 0.0354 | 0.0362 | 0.0373 | 0.0359 | 0.443 | 0.980 |
| scale_20 | oracle_forecast (PRIV.) | 0.0010 | 0.0021 | 0.0033 | 0.0045 | 0.0025 | 0.008 | 0.984 |
| geometry | persistence | 0.0372 | 0.0399 | 0.0425 | 0.0451 | 0.0408 | 0.411 | 0.034 |
| geometry | extrapolation | 0.0343 | 0.0345 | 0.0349 | 0.0353 | 0.0347 | 0.343 | 0.084 |
| geometry | forecaster | 0.1742 | 0.1739 | 0.1567 | 0.0754 | 0.1492 | 0.484 | 0.000 |
| geometry | reference_forecast (PRIV.) | 0.0359 | 0.0354 | 0.0348 | 0.0344 | 0.0352 | 0.452 | 0.983 |
| geometry | oracle_forecast (PRIV.) | 0.0005 | 0.0009 | 0.0011 | 0.0013 | 0.0009 | 0.003 | 0.993 |
| motion | persistence | 0.0195 | 0.0343 | 0.0468 | 0.0573 | 0.0378 | 0.437 | 0.040 |
| motion | extrapolation | 0.0044 | 0.0108 | 0.0195 | 0.0300 | 0.0151 | 0.170 | 0.129 |
| motion | forecaster | 0.1788 | 0.1794 | 0.1643 | 0.0915 | 0.1572 | 0.501 | 0.000 |
| motion | reference_forecast (PRIV.) | 0.0331 | 0.0390 | 0.0447 | 0.0496 | 0.0409 | 0.537 | 0.987 |
| motion | oracle_forecast (PRIV.) | 0.0007 | 0.0015 | 0.0023 | 0.0032 | 0.0018 | 0.005 | 0.992 |
| combined | persistence | 0.0366 | 0.0397 | 0.0432 | 0.0465 | 0.0411 | 0.421 | 0.035 |
| combined | extrapolation | 0.0333 | 0.0335 | 0.0341 | 0.0350 | 0.0339 | 0.344 | 0.127 |
| combined | forecaster | 0.1742 | 0.1738 | 0.1568 | 0.0754 | 0.1492 | 0.484 | 0.000 |
| combined | reference_forecast (PRIV.) | 0.0383 | 0.0395 | 0.0414 | 0.0432 | 0.0404 | 0.522 | 0.984 |
| combined | oracle_forecast (PRIV.) | 0.0005 | 0.0008 | 0.0010 | 0.0012 | 0.0009 | 0.002 | 0.996 |
| shape_unfamiliar | persistence | 0.0328 | 0.0364 | 0.0402 | 0.0433 | 0.0377 | 0.388 | 0.032 |
| shape_unfamiliar | extrapolation | 0.0294 | 0.0298 | 0.0303 | 0.0310 | 0.0301 | 0.304 | 0.096 |
| shape_unfamiliar | forecaster | 0.1744 | 0.1741 | 0.1569 | 0.0759 | 0.1494 | 0.485 | 0.000 |
| shape_unfamiliar | reference_forecast (PRIV.) | 0.0334 | 0.0336 | 0.0340 | 0.0343 | 0.0338 | 0.432 | 0.984 |
| shape_unfamiliar | oracle_forecast (PRIV.) | 0.0005 | 0.0008 | 0.0011 | 0.0014 | 0.0009 | 0.003 | 0.994 |
| size_or_motion | persistence | 0.0228 | 0.0319 | 0.0412 | 0.0506 | 0.0354 | 0.389 | 0.038 |
| size_or_motion | extrapolation | 0.0144 | 0.0171 | 0.0210 | 0.0257 | 0.0191 | 0.206 | 0.100 |
| size_or_motion | forecaster | 0.1793 | 0.1801 | 0.1649 | 0.0928 | 0.1579 | 0.502 | 0.000 |
| size_or_motion | reference_forecast (PRIV.) | 0.0297 | 0.0318 | 0.0339 | 0.0359 | 0.0326 | 0.417 | 0.986 |
| size_or_motion | oracle_forecast (PRIV.) | 0.0007 | 0.0015 | 0.0024 | 0.0032 | 0.0018 | 0.006 | 0.989 |

## Where the object pixels are (share by category; all frames)

| family | now | before | later | never | before share of box hidden | observed this ping (last frame) | observed so far (last frame) |
|---|---|---|---|---|---|---|---|
| familiar | 0.131 | 0.000 | 0.000 | 0.869 | 0.001 | 0.131 | 0.131 |
| polygons | 0.203 | 0.000 | 0.000 | 0.797 | 0.002 | 0.203 | 0.203 |
| scale_10 | 0.193 | 0.000 | 0.000 | 0.807 | 0.002 | 0.193 | 0.193 |
| scale_20 | 0.099 | 0.000 | 0.000 | 0.901 | 0.001 | 0.099 | 0.099 |
| geometry | 0.212 | 0.001 | 0.003 | 0.784 | 0.011 | 0.211 | 0.216 |
| motion | 0.117 | 0.014 | 0.000 | 0.869 | 0.021 | 0.104 | 0.131 |
| combined | 0.206 | 0.013 | 0.005 | 0.776 | 0.035 | 0.194 | 0.224 |

## Share of category-2 pixels each memory has data for (the rest fall back to the network)

| family | condition | est | true | perfect |
|---|---|---|---|---|
| familiar | standard | 0.000 | 0.000 | 1.000 |
| familiar | degraded | 0.000 | 0.000 | 1.000 |
| polygons | standard | 0.000 | 0.000 | 1.000 |
| polygons | degraded | 0.000 | 0.000 | 1.000 |
| scale_10 | standard | 1.000 | 0.071 | 1.000 |
| scale_10 | degraded | 1.000 | 0.071 | 1.000 |
| scale_20 | standard | 0.000 | 0.000 | 1.000 |
| scale_20 | degraded | 0.000 | 0.000 | 1.000 |
| geometry | standard | 0.056 | 0.056 | 1.000 |
| geometry | degraded | 0.169 | 0.169 | 1.000 |
| motion | standard | 0.699 | 0.799 | 1.000 |
| motion | degraded | 0.792 | 0.900 | 1.000 |
| combined | standard | 0.336 | 0.336 | 1.000 |
| combined | degraded | 0.623 | 0.634 | 1.000 |

## Motion estimated from sonar (shape-agnostic reader)

| family | condition | anchored | exact offsets | exact steps | mean offset error (px) |
|---|---|---|---|---|---|
| familiar | standard | 1.000 | 0.542 | 0.955 | 0.458 |
| familiar | degraded | 1.000 | 0.542 | 0.955 | 0.458 |
| polygons | standard | 1.000 | 1.000 | 1.000 | 0.000 |
| polygons | degraded | 1.000 | 1.000 | 1.000 | 0.000 |
| scale_10 | standard | 1.000 | 0.542 | 0.955 | 0.458 |
| scale_10 | degraded | 1.000 | 0.542 | 0.955 | 0.458 |
| scale_20 | standard | 1.000 | 0.542 | 0.955 | 0.458 |
| scale_20 | degraded | 1.000 | 0.542 | 0.955 | 0.458 |
| geometry | standard | 1.000 | 1.000 | 1.000 | 0.000 |
| geometry | degraded | 1.000 | 1.000 | 1.000 | 0.000 |
| motion | standard | 1.000 | 0.479 | 0.864 | 0.521 |
| motion | degraded | 1.000 | 0.479 | 0.818 | 0.562 |
| combined | standard | 1.000 | 1.000 | 1.000 | 0.000 |
| combined | degraded | 1.000 | 0.938 | 0.909 | 0.062 |

Device: mps. Protected files: {'verified_files': 0, 'changed_files': []}.
