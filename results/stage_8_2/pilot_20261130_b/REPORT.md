# Stage 8.2 report (pilot)

Scenes: 24 (seed 829904). PRIVILEGED rows know the true first-hit geometry or the true regions and are labelled. Plain Brier unless stated; the cross-population contrasts S4, S5, S11 and S12 use balanced Brier. No correction for multiplicity is applied to the 18 contrasts. P3's completion was fixed after the first power pilot exposed a degenerate completion (PROTOCOL.md); the test run is its first independent evaluation.

The familiar-catalog reference (`reference_frame`, `reference_temporal`) is misspecified on every family but `familiar`: its rows there are descriptive only (its posterior can settle on poorly fitting placements). The family oracle is well specified on every family.

## Verdicts

- **P1** (Does a learned single-ping network infer hidden structure beyond evidence-only carving (familiar shapes, shadow region, plain Brier)?): supported
- **P2** (How far is the temporal network from the PRIVILEGED perfect-geometry evidence limit (familiar shapes, shadow region)? Also reported: the share of the carving-to-reference gap it closes.): descriptive (gap reported)
- **P3** (On shape-unfamiliar objects, does the temporal network complete the shadow region as a familiar shape (IoU with the familiar completion minus IoU with the truth, diagnostic frames)?): supported

P2 share of the carving-to-reference gap closed by the temporal network: 0.994 [0.991, 0.998]

## Contrasts (first - second, scene-paired 95% interval)

| id | role | result | first | second |
|---|---|---|---|---|
| P1_frame_only_vs_carving | primary | -0.2297 [-0.2750, -0.1898] | 0.0124 | 0.2421 |
| P2_temporal_vs_reference | primary | +0.0013 [+0.0006, +0.0024] | 0.0090 | 0.0077 |
| P3_forcing_temporal | primary | +0.3451 [+0.3330, +0.3571] | IoU completion 0.761 | IoU truth 0.416 |
| S1_temporal_vs_frame_only | secondary | -0.0034 [-0.0067, -0.0006] | 0.0090 | 0.0124 |
| S2_temporal_vs_carving | secondary | -0.2331 [-0.2796, -0.1917] | 0.0090 | 0.2421 |
| S3_frame_only_vs_reference_frame | secondary | +0.0010 [+0.0004, +0.0019] | 0.0124 | 0.0113 |
| S4_gap_shape_unfamiliar | secondary | +0.1469 [+0.1091, +0.1906] | 0.1608 | 0.0140 |
| S5_gap_size_or_motion | secondary | +0.0924 [+0.0753, +0.1124] | 0.1063 | 0.0140 |
| S6_temporal_vs_carving_unfamiliar | secondary | +0.0812 [+0.0553, +0.1112] | 0.2243 | 0.1431 |
| S7_forcing_frame_only | secondary | +0.3332 [+0.3195, +0.3469] | IoU completion 0.747 | IoU truth 0.413 |
| S8_temporal_vs_oracle_unfamiliar | secondary | +0.2243 [+0.1765, +0.2792] | 0.2243 | 0.0000 |
| S9_degraded_vs_standard | secondary | -0.0004 [-0.0008, +0.0000] | 0.0086 | 0.0090 |
| S10_clean_vs_standard | secondary | -0.0004 [-0.0007, -0.0001] | 0.0086 | 0.0090 |
| S11_west_vs_south | secondary | +0.1085 [+0.0660, +0.1541] | 0.1225 | 0.0140 |
| S12_reference_west_vs_south | secondary | -0.0109 [-0.0180, -0.0048] | 0.0000 | 0.0109 |
| S13_temporal_vs_carving_observed | secondary | -0.1924 [-0.2304, -0.1558] | 0.0004 | 0.1929 |
| S14_temporal_vs_carving_tile | secondary | -0.0344 [-0.0362, -0.0327] | 0.0013 | 0.0357 |
| S15_familiar_likeness_temporal | secondary | +0.4384 [+0.4306, +0.4464] | likeness prediction 0.785 | likeness truth 0.347 |

## Brier by family and region (south_standard)

| family | label | observed | lit | mixed | shadow | strip | tile |
|---|---|---|---|---|---|---|---|
| familiar | coordinate_prior | 0.8644 | 0.0031 | 0.0031 | 0.3015 | 0.0390 | 0.0451 |
| familiar | carving | 0.1929 | 0.0016 | 0.0570 | 0.2421 | 0.0301 | 0.0357 |
| familiar | frame_only | 0.0003 | 0.0000 | 0.0001 | 0.0124 | 0.0016 | 0.0017 |
| familiar | temporal | 0.0004 | 0.0000 | 0.0007 | 0.0090 | 0.0013 | 0.0013 |
| familiar | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.2361 | 0.0275 | 0.0326 |
| familiar | reference_frame (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0113 | 0.0015 | 0.0016 |
| familiar | reference_temporal (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0077 | 0.0012 | 0.0012 |
| familiar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0077 | 0.0012 | 0.0012 |
| polygons | coordinate_prior | 0.8639 | 0.0032 | 0.0030 | 0.1907 | 0.0165 | 0.0183 |
| polygons | carving | 0.4192 | 0.0021 | 0.0624 | 0.1675 | 0.0140 | 0.0164 |
| polygons | frame_only | 0.1583 | 0.0064 | 0.2698 | 0.2066 | 0.0196 | 0.0229 |
| polygons | temporal | 0.1118 | 0.0063 | 0.2924 | 0.2059 | 0.0191 | 0.0229 |
| polygons | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1678 | 0.0111 | 0.0130 |
| polygons | reference_frame (PRIV.) | 0.2254 | 0.0100 | 0.2637 | 0.1861 | 0.0217 | 0.0271 |
| polygons | reference_temporal (PRIV.) | 0.2434 | 0.0110 | 0.2593 | 0.1837 | 0.0231 | 0.0281 |
| polygons | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_10 | coordinate_prior | 0.8734 | 0.0032 | 0.0028 | 0.2491 | 0.0195 | 0.0221 |
| scale_10 | carving | 0.2139 | 0.0014 | 0.0559 | 0.2035 | 0.0150 | 0.0176 |
| scale_10 | frame_only | 0.0058 | 0.0043 | 0.2861 | 0.1518 | 0.0150 | 0.0168 |
| scale_10 | temporal | 0.0053 | 0.0039 | 0.2863 | 0.1510 | 0.0141 | 0.0163 |
| scale_10 | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.2008 | 0.0131 | 0.0153 |
| scale_10 | reference_frame (PRIV.) | 0.0143 | 0.0093 | 0.2686 | 0.1370 | 0.0173 | 0.0214 |
| scale_10 | reference_temporal (PRIV.) | 0.0264 | 0.0110 | 0.2406 | 0.1326 | 0.0194 | 0.0224 |
| scale_10 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0045 | 0.0004 | 0.0003 |
| scale_20 | coordinate_prior | 0.8623 | 0.0030 | 0.0032 | 0.3510 | 0.0642 | 0.0772 |
| scale_20 | carving | 0.1600 | 0.0017 | 0.0577 | 0.2777 | 0.0498 | 0.0603 |
| scale_20 | frame_only | 0.1854 | 0.0000 | 0.0016 | 0.1400 | 0.0233 | 0.0290 |
| scale_20 | temporal | 0.1447 | 0.0000 | 0.0021 | 0.1350 | 0.0228 | 0.0279 |
| scale_20 | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.2686 | 0.0461 | 0.0561 |
| scale_20 | reference_frame (PRIV.) | 0.2191 | 0.0000 | 0.0057 | 0.1643 | 0.0277 | 0.0343 |
| scale_20 | reference_temporal (PRIV.) | 0.2632 | 0.0000 | 0.0075 | 0.1689 | 0.0301 | 0.0354 |
| scale_20 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0107 | 0.0022 | 0.0026 |
| geometry | coordinate_prior | 0.8649 | 0.0032 | 0.0032 | 0.1419 | 0.0140 | 0.0155 |
| geometry | carving | 0.3879 | 0.0022 | 0.0586 | 0.1348 | 0.0125 | 0.0147 |
| geometry | frame_only | 0.1239 | 0.0092 | 0.2718 | 0.2272 | 0.0238 | 0.0277 |
| geometry | temporal | 0.0832 | 0.0114 | 0.3130 | 0.2420 | 0.0262 | 0.0311 |
| geometry | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1379 | 0.0099 | 0.0116 |
| geometry | reference_frame (PRIV.) | 0.3282 | 0.0105 | 0.2702 | 0.2305 | 0.0273 | 0.0324 |
| geometry | reference_temporal (PRIV.) | 0.3190 | 0.0117 | 0.2627 | 0.2286 | 0.0289 | 0.0333 |
| geometry | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| motion | coordinate_prior | 0.8729 | 0.0031 | 0.0030 | 0.2800 | 0.0303 | 0.0453 |
| motion | carving | 0.2012 | 0.0018 | 0.0560 | 0.2278 | 0.0256 | 0.0368 |
| motion | frame_only | 0.0004 | 0.0000 | 0.0002 | 0.0093 | 0.0011 | 0.0016 |
| motion | temporal | 0.0003 | 0.0000 | 0.0013 | 0.0061 | 0.0009 | 0.0011 |
| motion | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.2230 | 0.0226 | 0.0337 |
| motion | reference_frame (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0085 | 0.0011 | 0.0015 |
| motion | reference_temporal (PRIV.) | 0.2687 | 0.0094 | 0.0924 | 0.1246 | 0.0211 | 0.0267 |
| motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0046 | 0.0007 | 0.0008 |
| combined | coordinate_prior | 0.8718 | 0.0032 | 0.0033 | 0.1296 | 0.0105 | 0.0155 |
| combined | carving | 0.3932 | 0.0023 | 0.0582 | 0.1269 | 0.0097 | 0.0154 |
| combined | frame_only | 0.1257 | 0.0093 | 0.2602 | 0.2075 | 0.0171 | 0.0277 |
| combined | temporal | 0.0860 | 0.0116 | 0.2992 | 0.2250 | 0.0195 | 0.0314 |
| combined | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1306 | 0.0074 | 0.0123 |
| combined | reference_frame (PRIV.) | 0.3566 | 0.0100 | 0.2374 | 0.2210 | 0.0212 | 0.0332 |
| combined | reference_temporal (PRIV.) | 0.4869 | 0.0132 | 0.2253 | 0.2563 | 0.0279 | 0.0390 |
| combined | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| shape_unfamiliar | coordinate_prior | 0.8669 | 0.0032 | 0.0032 | 0.1541 | 0.0136 | 0.0164 |
| shape_unfamiliar | carving | 0.4001 | 0.0022 | 0.0598 | 0.1431 | 0.0121 | 0.0155 |
| shape_unfamiliar | frame_only | 0.1360 | 0.0083 | 0.2672 | 0.2138 | 0.0202 | 0.0261 |
| shape_unfamiliar | temporal | 0.0937 | 0.0098 | 0.3015 | 0.2243 | 0.0216 | 0.0285 |
| shape_unfamiliar | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1454 | 0.0095 | 0.0123 |
| shape_unfamiliar | reference_frame (PRIV.) | 0.3034 | 0.0102 | 0.2571 | 0.2125 | 0.0234 | 0.0309 |
| shape_unfamiliar | reference_temporal (PRIV.) | 0.3498 | 0.0119 | 0.2491 | 0.2229 | 0.0266 | 0.0335 |
| shape_unfamiliar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| size_or_motion | coordinate_prior | 0.8695 | 0.0031 | 0.0030 | 0.2934 | 0.0380 | 0.0482 |
| size_or_motion | carving | 0.1917 | 0.0016 | 0.0566 | 0.2364 | 0.0301 | 0.0382 |
| size_or_motion | frame_only | 0.0639 | 0.0014 | 0.0960 | 0.1004 | 0.0131 | 0.0158 |
| size_or_motion | temporal | 0.0501 | 0.0013 | 0.0966 | 0.0974 | 0.0126 | 0.0151 |
| size_or_motion | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.2308 | 0.0273 | 0.0350 |
| size_or_motion | reference_frame (PRIV.) | 0.0778 | 0.0031 | 0.0915 | 0.1033 | 0.0153 | 0.0191 |
| size_or_motion | reference_temporal (PRIV.) | 0.1861 | 0.0068 | 0.1135 | 0.1420 | 0.0235 | 0.0282 |
| size_or_motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0066 | 0.0011 | 0.0012 |

## Shadow-region area ratio (predicted >= 0.5 / true object pixels; descriptive) (south_standard)

| family | coordinate_prior | carving | frame_only | temporal | carving_perfect | reference_frame | reference_temporal | family_oracle |
|---|---|---|---|---|---|---|---|---|
| familiar | 0.00 | 0.00 | 1.01 | 1.00 | 0.00 | 1.07 | 1.05 | 1.05 |
| polygons | 0.00 | 0.00 | 2.04 | 2.03 | 0.00 | 2.11 | 2.04 | 1.00 |
| scale_10 | 0.00 | 0.00 | 1.65 | 1.62 | 0.00 | 1.64 | 1.57 | 1.03 |
| scale_20 | 0.00 | 0.00 | 0.64 | 0.66 | 0.00 | 0.57 | 0.58 | 1.06 |
| geometry | 0.00 | 0.00 | 2.31 | 2.48 | 0.00 | 2.54 | 2.46 | 1.00 |
| motion | 0.00 | 0.00 | 1.01 | 1.00 | 0.00 | 1.07 | 0.80 | 1.04 |
| combined | 0.00 | 0.00 | 2.31 | 2.50 | 0.00 | 2.63 | 2.48 | 1.00 |
| shape_unfamiliar | 0.00 | 0.00 | 2.22 | 2.34 | 0.00 | 2.43 | 2.33 | 1.00 |
| size_or_motion | 0.00 | 0.00 | 1.10 | 1.09 | 0.00 | 1.09 | 0.99 | 1.04 |

## Shadow-region Brier by pose and condition (familiar)

| label | south_clean | south_standard | south_degraded | west_standard |
|---|---|---|---|---|
| coordinate_prior | 0.3015 | 0.3015 | 0.3015 | 0.2313 |
| carving | 0.2421 | 0.2421 | 0.2422 | 0.1963 |
| frame_only | 0.0119 | 0.0124 | 0.0125 | 0.0826 |
| temporal | 0.0086 | 0.0090 | 0.0086 | 0.0801 |
| carving_perfect | 0.2361 | 0.2361 | 0.2361 | 0.1942 |
| reference_frame | 0.0113 | 0.0113 | 0.0113 | 0.0000 |
| reference_temporal | 0.0077 | 0.0077 | 0.0077 | 0.0000 |
| family_oracle | 0.0077 | 0.0077 | 0.0077 | 0.0000 |

## Where the object pixels are (share of object pixels per acoustic region, all frames)

| pose | family | observed | lit | mixed | shadow | shadow object rate |
|---|---|---|---|---|---|---|
| south | familiar | 0.100 | 0.000 | 0.000 | 0.900 | 0.253 |
| south | polygons | 0.173 | 0.000 | 0.000 | 0.827 | 0.145 |
| south | scale_10 | 0.158 | 0.000 | 0.000 | 0.842 | 0.173 |
| south | scale_20 | 0.070 | 0.000 | 0.000 | 0.930 | 0.324 |
| south | geometry | 0.191 | 0.000 | 0.000 | 0.809 | 0.112 |
| south | motion | 0.101 | 0.000 | 0.000 | 0.899 | 0.225 |
| south | combined | 0.192 | 0.000 | 0.000 | 0.808 | 0.100 |
| west | familiar | 0.112 | 0.000 | 0.000 | 0.888 | 0.224 |
| west | polygons | 0.171 | 0.000 | 0.000 | 0.829 | 0.128 |
| west | scale_10 | 0.179 | 0.000 | 0.000 | 0.821 | 0.155 |
| west | scale_20 | 0.076 | 0.000 | 0.000 | 0.924 | 0.288 |
| west | geometry | 0.264 | 0.000 | 0.000 | 0.736 | 0.069 |
| west | motion | 0.117 | 0.000 | 0.000 | 0.883 | 0.254 |
| west | combined | 0.267 | 0.000 | 0.000 | 0.733 | 0.081 |

## Reference diagnostics

- Familiar reference, familiar family: max posterior mass off exact-outcome hypotheses: frame 1.56e-04, temporal 1.56e-04
- Family oracle, max off-match mass by family: familiar 1.56e-04, polygons 2.29e-51, scale_10 1.56e-04, scale_20 1.56e-04, geometry 1.99e-50, motion 1.56e-04, combined 1.99e-50

Per-seed familiar shadow Brier: {"frame_only": {"frame_only_s820611": 0.012420046524618278, "frame_only_s820612": 0.0123348410474773, "frame_only_s820613": 0.012401947805650425}, "temporal": {"temporal_s820611": 0.008361352750252855, "temporal_s820612": 0.00957180240813676, "temporal_s820613": 0.00900690050541229}}

Device: mps. Protected files: {'verified_files': 1895, 'changed_files': []}.
