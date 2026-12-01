# Stage 8.2 report (test)

Scenes: 48 (seed 820300). PRIVILEGED rows know the true first-hit geometry or the true regions and are labelled. Plain Brier unless stated; the cross-population contrasts S4, S5, S11 and S12 use balanced Brier. No correction for multiplicity is applied to the 18 contrasts. P3's completion was fixed after the first power pilot exposed a degenerate completion (PROTOCOL.md); the test run is its first independent evaluation.

The familiar-catalog reference (`reference_frame`, `reference_temporal`) is misspecified on every family but `familiar`: its rows there are descriptive only (its posterior can settle on poorly fitting placements). The family oracle is well specified on every family.

## Verdicts

- **P1** (Does a learned single-ping network infer hidden structure beyond evidence-only carving (familiar shapes, shadow region, plain Brier)?): supported
- **P2** (How far is the temporal network from the PRIVILEGED perfect-geometry evidence limit (familiar shapes, shadow region)? Also reported: the share of the carving-to-reference gap it closes.): descriptive (gap reported)
- **P3** (On shape-unfamiliar objects, does the temporal network complete the shadow region as a familiar shape (IoU with the familiar completion minus IoU with the truth, diagnostic frames)?): supported

P2 share of the carving-to-reference gap closed by the temporal network: 0.996 [0.991, 0.998]

## Contrasts (first - second, scene-paired 95% interval)

| id | role | result | first | second |
|---|---|---|---|---|
| P1_frame_only_vs_carving | primary | -0.2291 [-0.2539, -0.2053] | 0.0072 | 0.2363 |
| P2_temporal_vs_reference | primary | +0.0010 [+0.0004, +0.0020] | 0.0036 | 0.0026 |
| P3_forcing_temporal | primary | +0.3504 [+0.3412, +0.3589] | IoU completion 0.764 | IoU truth 0.413 |
| S1_temporal_vs_frame_only | secondary | -0.0036 [-0.0060, -0.0013] | 0.0036 | 0.0072 |
| S2_temporal_vs_carving | secondary | -0.2327 [-0.2589, -0.2080] | 0.0036 | 0.2363 |
| S3_frame_only_vs_reference_frame | secondary | +0.0007 [+0.0004, +0.0011] | 0.0072 | 0.0065 |
| S4_gap_shape_unfamiliar | secondary | +0.1437 [+0.1204, +0.1685] | 0.1493 | 0.0056 |
| S5_gap_size_or_motion | secondary | +0.0938 [+0.0837, +0.1051] | 0.0994 | 0.0056 |
| S6_temporal_vs_carving_unfamiliar | secondary | +0.0783 [+0.0615, +0.0952] | 0.2155 | 0.1372 |
| S7_forcing_frame_only | secondary | +0.3348 [+0.3253, +0.3431] | IoU completion 0.751 | IoU truth 0.416 |
| S8_temporal_vs_oracle_unfamiliar | secondary | +0.2155 [+0.1863, +0.2455] | 0.2155 | 0.0000 |
| S9_degraded_vs_standard | secondary | -0.0002 [-0.0008, +0.0002] | 0.0034 | 0.0036 |
| S10_clean_vs_standard | secondary | -0.0006 [-0.0014, -0.0001] | 0.0031 | 0.0036 |
| S11_west_vs_south | secondary | +0.1437 [+0.1116, +0.1776] | 0.1493 | 0.0056 |
| S12_reference_west_vs_south | secondary | -0.0035 [-0.0062, -0.0015] | 0.0000 | 0.0035 |
| S13_temporal_vs_carving_observed | secondary | -0.2236 [-0.2504, -0.1973] | 0.0003 | 0.2238 |
| S14_temporal_vs_carving_tile | secondary | -0.0346 [-0.0356, -0.0338] | 0.0006 | 0.0353 |
| S15_familiar_likeness_temporal | secondary | +0.4401 [+0.4335, +0.4465] | likeness prediction 0.786 | likeness truth 0.346 |

## Brier by family and region (south_standard)

| family | label | observed | lit | mixed | shadow | strip | tile |
|---|---|---|---|---|---|---|---|
| familiar | coordinate_prior | 0.8665 | 0.0032 | 0.0029 | 0.2918 | 0.0520 | 0.0452 |
| familiar | carving | 0.2238 | 0.0016 | 0.0550 | 0.2363 | 0.0397 | 0.0353 |
| familiar | frame_only | 0.0003 | 0.0000 | 0.0002 | 0.0072 | 0.0009 | 0.0010 |
| familiar | temporal | 0.0003 | 0.0000 | 0.0003 | 0.0036 | 0.0003 | 0.0006 |
| familiar | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.2307 | 0.0351 | 0.0318 |
| familiar | reference_frame (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0065 | 0.0007 | 0.0009 |
| familiar | reference_temporal (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0026 | 0.0002 | 0.0004 |
| familiar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0026 | 0.0002 | 0.0004 |
| polygons | coordinate_prior | 0.8657 | 0.0032 | 0.0029 | 0.1785 | 0.0207 | 0.0183 |
| polygons | carving | 0.4078 | 0.0021 | 0.0631 | 0.1605 | 0.0178 | 0.0162 |
| polygons | frame_only | 0.1448 | 0.0059 | 0.2443 | 0.2011 | 0.0248 | 0.0223 |
| polygons | temporal | 0.1040 | 0.0059 | 0.2635 | 0.2016 | 0.0252 | 0.0224 |
| polygons | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1614 | 0.0136 | 0.0127 |
| polygons | reference_frame (PRIV.) | 0.2381 | 0.0096 | 0.2552 | 0.1957 | 0.0301 | 0.0274 |
| polygons | reference_temporal (PRIV.) | 0.2262 | 0.0111 | 0.2465 | 0.1792 | 0.0303 | 0.0272 |
| polygons | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| scale_10 | coordinate_prior | 0.8757 | 0.0033 | 0.0025 | 0.2441 | 0.0234 | 0.0221 |
| scale_10 | carving | 0.2522 | 0.0015 | 0.0551 | 0.2010 | 0.0178 | 0.0172 |
| scale_10 | frame_only | 0.0070 | 0.0039 | 0.2473 | 0.1548 | 0.0163 | 0.0165 |
| scale_10 | temporal | 0.0052 | 0.0035 | 0.2479 | 0.1530 | 0.0161 | 0.0160 |
| scale_10 | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1985 | 0.0144 | 0.0145 |
| scale_10 | reference_frame (PRIV.) | 0.0179 | 0.0085 | 0.2707 | 0.1504 | 0.0205 | 0.0213 |
| scale_10 | reference_temporal (PRIV.) | 0.0234 | 0.0099 | 0.2442 | 0.1438 | 0.0221 | 0.0218 |
| scale_10 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0011 | 0.0001 | 0.0001 |
| scale_20 | coordinate_prior | 0.8642 | 0.0031 | 0.0031 | 0.3352 | 0.0884 | 0.0773 |
| scale_20 | carving | 0.1800 | 0.0017 | 0.0557 | 0.2679 | 0.0679 | 0.0600 |
| scale_20 | frame_only | 0.1755 | 0.0000 | 0.0044 | 0.1360 | 0.0321 | 0.0294 |
| scale_20 | temporal | 0.1378 | 0.0000 | 0.0053 | 0.1275 | 0.0300 | 0.0276 |
| scale_20 | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.2596 | 0.0628 | 0.0556 |
| scale_20 | reference_frame (PRIV.) | 0.2286 | 0.0000 | 0.0056 | 0.1610 | 0.0362 | 0.0350 |
| scale_20 | reference_temporal (PRIV.) | 0.2643 | 0.0001 | 0.0099 | 0.1650 | 0.0383 | 0.0359 |
| scale_20 | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0059 | 0.0010 | 0.0014 |
| geometry | coordinate_prior | 0.8681 | 0.0032 | 0.0031 | 0.1354 | 0.0176 | 0.0155 |
| geometry | carving | 0.3787 | 0.0022 | 0.0594 | 0.1311 | 0.0158 | 0.0145 |
| geometry | frame_only | 0.1253 | 0.0091 | 0.2601 | 0.2153 | 0.0306 | 0.0274 |
| geometry | temporal | 0.0839 | 0.0115 | 0.3044 | 0.2372 | 0.0359 | 0.0317 |
| geometry | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1345 | 0.0120 | 0.0113 |
| geometry | reference_frame (PRIV.) | 0.3481 | 0.0103 | 0.2449 | 0.2359 | 0.0364 | 0.0335 |
| geometry | reference_temporal (PRIV.) | 0.3334 | 0.0119 | 0.2502 | 0.2281 | 0.0371 | 0.0339 |
| geometry | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| motion | coordinate_prior | 0.8637 | 0.0032 | 0.0030 | 0.2614 | 0.0504 | 0.0450 |
| motion | carving | 0.2287 | 0.0016 | 0.0557 | 0.2170 | 0.0397 | 0.0358 |
| motion | frame_only | 0.0003 | 0.0000 | 0.0003 | 0.0061 | 0.0010 | 0.0010 |
| motion | temporal | 0.0001 | 0.0000 | 0.0004 | 0.0026 | 0.0003 | 0.0005 |
| motion | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.2130 | 0.0360 | 0.0324 |
| motion | reference_frame (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0055 | 0.0009 | 0.0009 |
| motion | reference_temporal (PRIV.) | 0.3035 | 0.0082 | 0.1074 | 0.1125 | 0.0275 | 0.0262 |
| motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0018 | 0.0001 | 0.0003 |
| combined | coordinate_prior | 0.8652 | 0.0032 | 0.0032 | 0.1182 | 0.0174 | 0.0155 |
| combined | carving | 0.3807 | 0.0022 | 0.0587 | 0.1200 | 0.0165 | 0.0149 |
| combined | frame_only | 0.1214 | 0.0095 | 0.2490 | 0.1871 | 0.0311 | 0.0276 |
| combined | temporal | 0.0833 | 0.0120 | 0.2936 | 0.2076 | 0.0360 | 0.0320 |
| combined | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1243 | 0.0129 | 0.0117 |
| combined | reference_frame (PRIV.) | 0.3568 | 0.0102 | 0.2376 | 0.2082 | 0.0367 | 0.0329 |
| combined | reference_temporal (PRIV.) | 0.4729 | 0.0138 | 0.2287 | 0.2324 | 0.0434 | 0.0388 |
| combined | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| shape_unfamiliar | coordinate_prior | 0.8663 | 0.0032 | 0.0031 | 0.1440 | 0.0186 | 0.0164 |
| shape_unfamiliar | carving | 0.3891 | 0.0022 | 0.0604 | 0.1372 | 0.0167 | 0.0152 |
| shape_unfamiliar | frame_only | 0.1305 | 0.0082 | 0.2511 | 0.2012 | 0.0288 | 0.0258 |
| shape_unfamiliar | temporal | 0.0904 | 0.0098 | 0.2872 | 0.2155 | 0.0323 | 0.0287 |
| shape_unfamiliar | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.1401 | 0.0129 | 0.0119 |
| shape_unfamiliar | reference_frame (PRIV.) | 0.3143 | 0.0100 | 0.2459 | 0.2133 | 0.0344 | 0.0313 |
| shape_unfamiliar | reference_temporal (PRIV.) | 0.3442 | 0.0122 | 0.2418 | 0.2133 | 0.0369 | 0.0333 |
| shape_unfamiliar | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| size_or_motion | coordinate_prior | 0.8679 | 0.0032 | 0.0029 | 0.2802 | 0.0541 | 0.0481 |
| size_or_motion | carving | 0.2203 | 0.0016 | 0.0555 | 0.2286 | 0.0418 | 0.0377 |
| size_or_motion | frame_only | 0.0609 | 0.0013 | 0.0840 | 0.0989 | 0.0165 | 0.0156 |
| size_or_motion | temporal | 0.0477 | 0.0012 | 0.0845 | 0.0944 | 0.0155 | 0.0147 |
| size_or_motion | carving_perfect (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.2237 | 0.0377 | 0.0342 |
| size_or_motion | reference_frame (PRIV.) | 0.0822 | 0.0028 | 0.0921 | 0.1056 | 0.0192 | 0.0191 |
| size_or_motion | reference_temporal (PRIV.) | 0.1971 | 0.0061 | 0.1205 | 0.1404 | 0.0293 | 0.0280 |
| size_or_motion | family_oracle (PRIV.) | 0.0000 | 0.0000 | 0.0000 | 0.0029 | 0.0004 | 0.0006 |

## Shadow-region area ratio (predicted >= 0.5 / true object pixels; descriptive) (south_standard)

| family | coordinate_prior | carving | frame_only | temporal | carving_perfect | reference_frame | reference_temporal | family_oracle |
|---|---|---|---|---|---|---|---|---|
| familiar | 0.00 | 0.00 | 1.00 | 0.99 | 0.00 | 1.04 | 1.02 | 1.02 |
| polygons | 0.00 | 0.00 | 2.03 | 2.03 | 0.00 | 2.06 | 1.92 | 1.00 |
| scale_10 | 0.00 | 0.00 | 1.66 | 1.62 | 0.00 | 1.65 | 1.55 | 1.01 |
| scale_20 | 0.00 | 0.00 | 0.64 | 0.67 | 0.00 | 0.57 | 0.59 | 1.03 |
| geometry | 0.00 | 0.00 | 2.28 | 2.52 | 0.00 | 2.54 | 2.39 | 1.00 |
| motion | 0.00 | 0.00 | 1.01 | 1.00 | 0.00 | 1.04 | 0.77 | 1.02 |
| combined | 0.00 | 0.00 | 2.27 | 2.51 | 0.00 | 2.54 | 2.32 | 1.00 |
| shape_unfamiliar | 0.00 | 0.00 | 2.19 | 2.35 | 0.00 | 2.38 | 2.21 | 1.00 |
| size_or_motion | 0.00 | 0.00 | 1.10 | 1.10 | 0.00 | 1.09 | 0.97 | 1.02 |

## Shadow-region Brier by pose and condition (familiar)

| label | south_clean | south_standard | south_degraded | west_standard |
|---|---|---|---|---|
| coordinate_prior | 0.2918 | 0.2918 | 0.2918 | 0.2740 |
| carving | 0.2363 | 0.2363 | 0.2366 | 0.2243 |
| frame_only | 0.0068 | 0.0072 | 0.0074 | 0.1168 |
| temporal | 0.0031 | 0.0036 | 0.0034 | 0.1189 |
| carving_perfect | 0.2307 | 0.2307 | 0.2307 | 0.2199 |
| reference_frame | 0.0065 | 0.0065 | 0.0065 | 0.0000 |
| reference_temporal | 0.0026 | 0.0026 | 0.0026 | 0.0000 |
| family_oracle | 0.0026 | 0.0026 | 0.0026 | 0.0000 |

## Where the object pixels are (share of object pixels per acoustic region, all frames)

| pose | family | observed | lit | mixed | shadow | shadow object rate |
|---|---|---|---|---|---|---|
| south | familiar | 0.109 | 0.000 | 0.000 | 0.891 | 0.268 |
| south | polygons | 0.179 | 0.000 | 0.000 | 0.821 | 0.153 |
| south | scale_10 | 0.171 | 0.000 | 0.000 | 0.829 | 0.195 |
| south | scale_20 | 0.074 | 0.000 | 0.000 | 0.926 | 0.333 |
| south | geometry | 0.199 | 0.000 | 0.000 | 0.801 | 0.116 |
| south | motion | 0.109 | 0.000 | 0.000 | 0.891 | 0.248 |
| south | combined | 0.197 | 0.000 | 0.000 | 0.803 | 0.108 |
| west | familiar | 0.109 | 0.000 | 0.000 | 0.891 | 0.234 |
| west | polygons | 0.171 | 0.000 | 0.000 | 0.829 | 0.134 |
| west | scale_10 | 0.168 | 0.000 | 0.000 | 0.832 | 0.159 |
| west | scale_20 | 0.076 | 0.000 | 0.000 | 0.924 | 0.303 |
| west | geometry | 0.261 | 0.000 | 0.000 | 0.739 | 0.073 |
| west | motion | 0.107 | 0.000 | 0.000 | 0.893 | 0.208 |
| west | combined | 0.260 | 0.000 | 0.000 | 0.740 | 0.064 |

## Reference diagnostics

- Familiar reference, familiar family: max posterior mass off exact-outcome hypotheses: frame 1.56e-04, temporal 1.56e-04
- Family oracle, max off-match mass by family: familiar 1.56e-04, polygons 1.79e-48, scale_10 1.56e-04, scale_20 1.56e-04, geometry 4.14e-53, motion 1.56e-04, combined 4.14e-53

Per-seed familiar shadow Brier: {"frame_only": {"frame_only_s820611": 0.007193073294716516, "frame_only_s820612": 0.0072885280469401235, "frame_only_s820613": 0.007197955310932422}, "temporal": {"temporal_s820611": 0.0033228953608560314, "temporal_s820612": 0.0037285532714957732, "temporal_s820613": 0.003817787559250776}}

Device: mps. Protected files: {'verified_files': 1895, 'changed_files': []}.
