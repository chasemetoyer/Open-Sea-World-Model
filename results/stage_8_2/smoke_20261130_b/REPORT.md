# Stage 8.2 report (smoke)

Scenes: 2 (seed 829903). PRIVILEGED rows know the true first-hit geometry or the true regions and are labelled. Plain Brier unless stated; the cross-population contrasts S4, S5, S11 and S12 use balanced Brier. No correction for multiplicity is applied to the 17 contrasts.

The familiar-catalog reference (`reference_frame`, `reference_temporal`) is misspecified on every family but `familiar`: its rows there are descriptive only (its posterior can settle on poorly fitting placements). The family oracle is well specified on every family.

## Verdicts

- **P1** (Does a learned single-ping network infer hidden structure beyond evidence-only carving (familiar shapes, shadow region, plain Brier)?): contradicted
- **P2** (How far is the temporal network from the PRIVILEGED perfect-geometry evidence limit (familiar shapes, shadow region)? Also reported: the share of the carving-to-reference gap it closes.): descriptive (gap reported)
- **P3** (On shape-unfamiliar objects, does the temporal network complete the shadow region as a familiar shape (IoU with the familiar completion minus IoU with the truth, diagnostic frames)?): inconclusive

P2 share of the carving-to-reference gap closed by the temporal network: -0.014 [-0.023, 0.000]

## Contrasts (first - second, scene-paired 95% interval)

| id | role | result | first | second |
|---|---|---|---|---|
| P1_frame_only_vs_carving | primary | +0.0041 [+0.0008, +0.0073] | 0.1794 | 0.1753 |
| P2_temporal_vs_reference | primary | +0.1748 [+0.1245, +0.2251] | 0.1778 | 0.0030 |
| P3_forcing_temporal | primary | +0.0000 [+0.0000, +0.0000] | IoU completion 0.000 | IoU truth 0.000 |
| S1_temporal_vs_frame_only | secondary | -0.0016 [-0.0023, -0.0008] | 0.1778 | 0.1794 |
| S2_temporal_vs_carving | secondary | +0.0025 [-0.0000, +0.0050] | 0.1778 | 0.1753 |
| S3_frame_only_vs_reference_frame | secondary | +0.1764 [+0.1253, +0.2274] | 0.1794 | 0.0030 |
| S4_gap_shape_unfamiliar | secondary | +0.0013 [+0.0006, +0.0019] | 0.3477 | 0.3464 |
| S5_gap_size_or_motion | secondary | +0.0003 [+0.0000, +0.0005] | 0.3467 | 0.3464 |
| S6_temporal_vs_carving_unfamiliar | secondary | -0.0001 [-0.0016, +0.0014] | 0.1164 | 0.1165 |
| S7_forcing_frame_only | secondary | +0.0000 [+0.0000, +0.0000] | IoU completion 0.000 | IoU truth 0.000 |
| S8_temporal_vs_oracle_unfamiliar | secondary | +0.1164 [+0.0871, +0.1457] | 0.1164 | 0.0000 |
| S9_degraded_vs_standard | secondary | -0.0003 [-0.0011, +0.0005] | 0.1775 | 0.1778 |
| S10_clean_vs_standard | secondary | -0.0001 [-0.0006, +0.0004] | 0.1777 | 0.1778 |
| S11_west_vs_south | secondary | +0.0111 [+0.0096, +0.0126] | 0.3575 | 0.3464 |
| S12_reference_west_vs_south | secondary | -0.0035 [-0.0069, -0.0000] | 0.0000 | 0.0035 |
| S13_temporal_vs_carving_observed | secondary | +0.4789 [+0.4776, +0.4803] | 0.6867 | 0.2077 |
| S14_temporal_vs_carving_tile | secondary | +0.0278 [+0.0240, +0.0315] | 0.0654 | 0.0376 |

## Brier by family and region (south_standard)

| family | label | observed | lit | mixed | shadow | strip | tile |
|---|---|---|---|---|---|---|---|
| familiar | coordinate_prior | 0.8826 | 0.0040 | 0.0033 | 0.2001 | 0.0125 | 0.0460 |
| familiar | carving | 0.2077 | 0.0013 | 0.0531 | 0.1753 | 0.0114 | 0.0376 |
| familiar | frame_only | 0.6863 | 0.0347 | 0.0374 | 0.1794 | 0.0440 | 0.0658 |
| familiar | temporal | 0.6867 | 0.0345 | 0.0370 | 0.1778 | 0.0433 | 0.0654 |
| familiar | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1749 | 0.0082 | 0.0351 |
| familiar | reference_frame (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0030 | 0.0000 | 0.0004 |
| familiar | reference_temporal (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0030 | 0.0000 | 0.0004 |
| familiar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0030 | 0.0000 | 0.0004 |
| polygons | coordinate_prior | 0.8754 | 0.0039 | 0.0032 | 0.1125 | 0.0051 | 0.0187 |
| polygons | carving | 0.3763 | 0.0019 | 0.0636 | 0.1164 | 0.0024 | 0.0177 |
| polygons | frame_only | 0.7035 | 0.0350 | 0.0360 | 0.1154 | 0.0384 | 0.0461 |
| polygons | temporal | 0.7043 | 0.0349 | 0.0357 | 0.1149 | 0.0377 | 0.0460 |
| polygons | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1202 | 0.0012 | 0.0148 |
| polygons | reference_frame (PRIV.) | 0.2615 | 0.0089 | 0.1899 | 0.1387 | 0.0051 | 0.0264 |
| polygons | reference_temporal (PRIV.) | 0.4290 | 0.0078 | 0.1672 | 0.1762 | 0.0035 | 0.0329 |
| polygons | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_10 | coordinate_prior | 0.8821 | 0.0040 | 0.0027 | 0.1363 | 0.0042 | 0.0225 |
| scale_10 | carving | 0.2629 | 0.0011 | 0.0502 | 0.1325 | 0.0013 | 0.0193 |
| scale_10 | frame_only | 0.6900 | 0.0349 | 0.0368 | 0.1338 | 0.0377 | 0.0489 |
| scale_10 | temporal | 0.6901 | 0.0347 | 0.0365 | 0.1329 | 0.0371 | 0.0487 |
| scale_10 | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1352 | 0.0003 | 0.0173 |
| scale_10 | reference_frame (PRIV.) | 0.0271 | 0.0070 | 0.1869 | 0.1027 | 0.0002 | 0.0208 |
| scale_10 | reference_temporal (PRIV.) | 0.0271 | 0.0070 | 0.1870 | 0.1021 | 0.0002 | 0.0207 |
| scale_10 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_20 | coordinate_prior | 0.8896 | 0.0039 | 0.0033 | 0.2634 | 0.0298 | 0.0786 |
| scale_20 | carving | 0.0790 | 0.0019 | 0.0534 | 0.2183 | 0.0298 | 0.0625 |
| scale_20 | frame_only | 0.6931 | 0.0344 | 0.0366 | 0.2249 | 0.0569 | 0.0894 |
| scale_20 | temporal | 0.6950 | 0.0342 | 0.0361 | 0.2229 | 0.0560 | 0.0887 |
| scale_20 | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.2149 | 0.0258 | 0.0595 |
| scale_20 | reference_frame (PRIV.) | 0.2408 | 0.0000 | 0.0000 | 0.1268 | 0.0069 | 0.0355 |
| scale_20 | reference_temporal (PRIV.) | 0.2425 | 0.0000 | 0.0000 | 0.1274 | 0.0069 | 0.0356 |
| scale_20 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0158 | 0.0030 | 0.0046 |
| geometry | coordinate_prior | 0.8804 | 0.0039 | 0.0032 | 0.0881 | 0.0061 | 0.0160 |
| geometry | carving | 0.4139 | 0.0020 | 0.0598 | 0.1005 | 0.0034 | 0.0164 |
| geometry | frame_only | 0.7016 | 0.0350 | 0.0356 | 0.0998 | 0.0392 | 0.0444 |
| geometry | temporal | 0.7020 | 0.0349 | 0.0355 | 0.0995 | 0.0385 | 0.0442 |
| geometry | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1054 | 0.0020 | 0.0134 |
| geometry | reference_frame (PRIV.) | 0.3488 | 0.0090 | 0.1476 | 0.1692 | 0.0033 | 0.0339 |
| geometry | reference_temporal (PRIV.) | 0.3647 | 0.0102 | 0.1609 | 0.1710 | 0.0033 | 0.0358 |
| geometry | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| motion | coordinate_prior | 0.8755 | 0.0038 | 0.0030 | 0.2991 | 0.0034 | 0.0454 |
| motion | carving | 0.1593 | 0.0009 | 0.0524 | 0.2457 | 0.0002 | 0.0334 |
| motion | frame_only | 0.6837 | 0.0348 | 0.0381 | 0.2543 | 0.0372 | 0.0656 |
| motion | temporal | 0.6849 | 0.0347 | 0.0377 | 0.2525 | 0.0366 | 0.0653 |
| motion | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.2403 | 0.0001 | 0.0306 |
| motion | reference_frame (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0157 | 0.0000 | 0.0016 |
| motion | reference_temporal (PRIV.) | 0.1949 | 0.0082 | 0.1077 | 0.1092 | 0.0000 | 0.0231 |
| motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0157 | 0.0000 | 0.0016 |
| combined | coordinate_prior | 0.8695 | 0.0038 | 0.0031 | 0.1342 | 0.0034 | 0.0159 |
| combined | carving | 0.3773 | 0.0017 | 0.0568 | 0.1327 | 0.0000 | 0.0133 |
| combined | frame_only | 0.7006 | 0.0350 | 0.0369 | 0.1353 | 0.0374 | 0.0443 |
| combined | temporal | 0.7021 | 0.0349 | 0.0365 | 0.1348 | 0.0368 | 0.0442 |
| combined | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1355 | 0.0000 | 0.0104 |
| combined | reference_frame (PRIV.) | 0.3429 | 0.0091 | 0.2547 | 0.2702 | 0.0009 | 0.0336 |
| combined | reference_temporal (PRIV.) | 0.4338 | 0.0150 | 0.2075 | 0.2705 | 0.0000 | 0.0386 |
| combined | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| shape_unfamiliar | coordinate_prior | 0.8751 | 0.0038 | 0.0032 | 0.1116 | 0.0049 | 0.0168 |
| shape_unfamiliar | carving | 0.3892 | 0.0019 | 0.0601 | 0.1165 | 0.0019 | 0.0158 |
| shape_unfamiliar | frame_only | 0.7019 | 0.0350 | 0.0362 | 0.1168 | 0.0383 | 0.0450 |
| shape_unfamiliar | temporal | 0.7028 | 0.0349 | 0.0359 | 0.1164 | 0.0377 | 0.0448 |
| shape_unfamiliar | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1203 | 0.0010 | 0.0128 |
| shape_unfamiliar | reference_frame (PRIV.) | 0.3178 | 0.0090 | 0.1974 | 0.1927 | 0.0031 | 0.0313 |
| shape_unfamiliar | reference_temporal (PRIV.) | 0.4092 | 0.0110 | 0.1786 | 0.2059 | 0.0023 | 0.0358 |
| shape_unfamiliar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| size_or_motion | coordinate_prior | 0.8824 | 0.0039 | 0.0030 | 0.2329 | 0.0125 | 0.0489 |
| size_or_motion | carving | 0.1670 | 0.0013 | 0.0520 | 0.1989 | 0.0104 | 0.0384 |
| size_or_motion | frame_only | 0.6890 | 0.0347 | 0.0372 | 0.2043 | 0.0439 | 0.0680 |
| size_or_motion | temporal | 0.6900 | 0.0345 | 0.0368 | 0.2028 | 0.0432 | 0.0676 |
| size_or_motion | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1968 | 0.0087 | 0.0358 |
| size_or_motion | reference_frame (PRIV.) | 0.0893 | 0.0023 | 0.0623 | 0.0818 | 0.0024 | 0.0193 |
| size_or_motion | reference_temporal (PRIV.) | 0.1548 | 0.0051 | 0.0982 | 0.1129 | 0.0024 | 0.0265 |
| size_or_motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0105 | 0.0010 | 0.0021 |

## Shadow-region Brier by pose and condition (familiar)

| label | south_clean | south_standard | south_degraded | west_standard |
|---|---|---|---|---|
| coordinate_prior | 0.2001 | 0.2001 | 0.2001 | 0.3311 |
| carving | 0.1753 | 0.1753 | 0.1752 | 0.2630 |
| frame_only | 0.1793 | 0.1794 | 0.1791 | 0.2806 |
| temporal | 0.1777 | 0.1778 | 0.1775 | 0.2783 |
| carving_perfect | 0.1749 | 0.1749 | 0.1749 | 0.2564 |
| reference_frame | 0.0030 | 0.0030 | 0.0030 | 0.0000 |
| reference_temporal | 0.0030 | 0.0030 | 0.0030 | 0.0000 |
| family_oracle | 0.0030 | 0.0030 | 0.0030 | 0.0000 |

## Where the object pixels are (share of object pixels per acoustic region, all frames)

| pose | family | observed | lit | mixed | shadow | shadow object rate |
|---|---|---|---|---|---|---|
| south | familiar | 0.106 | 0.000 | 0.000 | 0.894 | 0.193 |
| south | polygons | 0.177 | 0.000 | 0.000 | 0.823 | 0.103 |
| south | scale_10 | 0.183 | 0.000 | 0.000 | 0.817 | 0.117 |
| south | scale_20 | 0.061 | 0.000 | 0.000 | 0.939 | 0.269 |
| south | geometry | 0.202 | 0.000 | 0.000 | 0.798 | 0.081 |
| south | motion | 0.101 | 0.000 | 0.000 | 0.899 | 0.329 |
| south | combined | 0.194 | 0.000 | 0.000 | 0.806 | 0.142 |
| west | familiar | 0.096 | 0.000 | 0.000 | 0.904 | 0.373 |
| west | polygons | 0.179 | 0.000 | 0.000 | 0.821 | 0.240 |
| west | scale_10 | 0.170 | 0.000 | 0.000 | 0.830 | 0.267 |
| west | scale_20 | 0.065 | 0.000 | 0.000 | 0.935 | 0.454 |
| west | geometry | 0.258 | 0.000 | 0.000 | 0.742 | 0.118 |
| west | motion | 0.105 | 0.000 | 0.000 | 0.895 | 0.344 |
| west | combined | 0.258 | 0.000 | 0.000 | 0.742 | 0.107 |

## Reference diagnostics

- Familiar reference, familiar family: max posterior mass off exact-outcome hypotheses: frame 1.56e-04, temporal 1.56e-04
- Family oracle, max off-match mass by family: familiar 1.56e-04, polygons 3.74e-64, scale_10 1.56e-04, scale_20 2.44e-08, geometry 7.55e-83, motion 3.82e-12, combined 7.55e-83

Per-seed familiar shadow Brier: {"frame_only": {"frame_only_s820611": 0.17936943037811587}, "temporal": {"temporal_s820611": 0.17779142006131382}}

Device: mps. Protected files: {'verified_files': 0, 'changed_files': []}.
