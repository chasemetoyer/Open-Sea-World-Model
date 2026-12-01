# Stage 7.2 executed report — underwater optical perception

Numbers are generated from `raw_metrics.npz` by the runner. Interpretation is in
`research/stage_7_2/README.md`. Unseen = pixels inside the missing-data strip.

Test: 6 paired scenes × 4 shapes × 3 conditions, seed 720300. Learned seeds averaged per scene (72011). Reference rows are privileged (they know the renderer and the catalog).

## familiar shapes

| predictor | condition | unseen Brier | unseen bal. Brier | unseen IoU | unseen recall | unseen precision | deep bal. Brier | deep recall | visible Brier | visible IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| all_empty | clean | 0.0397 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0483 | 0.0000 |
| coordinate_prior | clean | 0.0392 | 0.4585 | 0.0000 | 0.0000 | n/a | 0.4505 | 0.0000 | 0.0466 | 0.0000 |
| optical_intensity | clean | 0.0392 | 0.4585 | 0.0000 | 0.0000 | n/a | 0.4505 | 0.0000 | 0.0000 | 1.0000 |
| frame_only | clean | 0.0535 | 0.3301 | 0.0000 | 0.0000 | n/a | 0.3713 | 0.0000 | 0.0370 | 0.4969 |
| temporal | clean | 0.0549 | 0.3204 | 0.0000 | 0.0000 | n/a | 0.3606 | 0.0000 | 0.0361 | 0.5532 |
| reference_frame_familiar | clean | 0.0073 | 0.0402 | 0.8889 | 0.8889 | 1.0000 | 0.0607 | 0.8258 | 0.0000 | 1.0000 |
| reference_temporal_familiar | clean | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| reference_frame_expanded | clean | 0.0076 | 0.0471 | 0.8889 | 0.8889 | 1.0000 | 0.0704 | 0.8258 | 0.0000 | 1.0000 |
| reference_temporal_expanded | clean | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| all_empty | low | 0.0397 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0483 | 0.0000 |
| coordinate_prior | low | 0.0392 | 0.4585 | 0.0000 | 0.0000 | n/a | 0.4505 | 0.0000 | 0.0466 | 0.0000 |
| optical_intensity | low | 0.0392 | 0.4585 | 0.0000 | 0.0000 | n/a | 0.4505 | 0.0000 | 0.0000 | 1.0000 |
| frame_only | low | 0.0518 | 0.3433 | 0.0000 | 0.0000 | n/a | 0.3778 | 0.0000 | 0.0411 | 0.1829 |
| temporal | low | 0.0531 | 0.3350 | 0.0000 | 0.0000 | n/a | 0.3683 | 0.0000 | 0.0398 | 0.3144 |
| reference_frame_familiar | low | 0.0018 | 0.0118 | 0.9705 | 0.9713 | 0.9991 | 0.0184 | 0.9532 | 0.0000 | 1.0000 |
| reference_temporal_familiar | low | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| reference_frame_expanded | low | 0.0018 | 0.0131 | 0.9694 | 0.9702 | 0.9991 | 0.0208 | 0.9519 | 0.0000 | 1.0000 |
| reference_temporal_expanded | low | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| all_empty | high | 0.0397 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0483 | 0.0000 |
| coordinate_prior | high | 0.0392 | 0.4585 | 0.0000 | 0.0000 | n/a | 0.4505 | 0.0000 | 0.0466 | 0.0000 |
| optical_intensity | high | 0.0392 | 0.4585 | 0.0000 | 0.0000 | n/a | 0.4505 | 0.0000 | 0.0101 | 0.7621 |
| frame_only | high | 0.0496 | 0.3630 | 0.0000 | 0.0000 | n/a | 0.3872 | 0.0000 | 0.0506 | 0.0000 |
| temporal | high | 0.0505 | 0.3574 | 0.0000 | 0.0000 | n/a | 0.3797 | 0.0000 | 0.0491 | 0.0001 |
| reference_frame_familiar | high | 0.0000 | 0.0001 | 1.0000 | 1.0000 | 1.0000 | 0.0002 | 1.0000 | 0.0000 | 1.0000 |
| reference_temporal_familiar | high | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| reference_frame_expanded | high | 0.0000 | 0.0001 | 1.0000 | 1.0000 | 1.0000 | 0.0002 | 1.0000 | 0.0000 | 1.0000 |
| reference_temporal_expanded | high | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| all_empty | all | 0.0397 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0483 | 0.0000 |
| coordinate_prior | all | 0.0392 | 0.4585 | 0.0000 | 0.0000 | n/a | 0.4505 | 0.0000 | 0.0466 | 0.0000 |
| optical_intensity | all | 0.0392 | 0.4585 | 0.0000 | 0.0000 | n/a | 0.4505 | 0.0000 | 0.0034 | 0.9207 |
| frame_only | all | 0.0516 | 0.3455 | 0.0000 | 0.0000 | n/a | 0.3788 | 0.0000 | 0.0429 | 0.2266 |
| temporal | all | 0.0529 | 0.3376 | 0.0000 | 0.0000 | n/a | 0.3695 | 0.0000 | 0.0416 | 0.2892 |
| reference_frame_familiar | all | 0.0030 | 0.0174 | 0.9531 | 0.9534 | 0.9997 | 0.0264 | 0.9263 | 0.0000 | 1.0000 |
| reference_temporal_familiar | all | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| reference_frame_expanded | all | 0.0031 | 0.0201 | 0.9528 | 0.9530 | 0.9997 | 0.0305 | 0.9259 | 0.0000 | 1.0000 |
| reference_temporal_expanded | all | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |

## held_out shapes

| predictor | condition | unseen Brier | unseen bal. Brier | unseen IoU | unseen recall | unseen precision | deep bal. Brier | deep recall | visible Brier | visible IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| all_empty | clean | 0.0133 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0133 | 0.0000 |
| coordinate_prior | clean | 0.0156 | 0.4401 | 0.0000 | 0.0000 | n/a | 0.4470 | 0.0000 | 0.0156 | 0.0000 |
| optical_intensity | clean | 0.0156 | 0.4401 | 0.0000 | 0.0000 | n/a | 0.4470 | 0.0000 | 0.0000 | 1.0000 |
| frame_only | clean | 0.0364 | 0.3624 | 0.0000 | 0.0000 | n/a | 0.3725 | 0.0000 | 0.0299 | 0.1913 |
| temporal | clean | 0.0386 | 0.3549 | 0.0000 | 0.0000 | n/a | 0.3635 | 0.0000 | 0.0295 | 0.2371 |
| reference_frame_familiar | clean | 0.0272 | 0.2199 | 0.1130 | 0.4529 | 0.2216 | 0.2570 | 0.3195 | 0.0258 | 0.3251 |
| reference_temporal_familiar | clean | 0.0403 | 0.1469 | 0.2156 | 0.8178 | 0.2205 | 0.1741 | 0.7894 | 0.0265 | 0.3017 |
| reference_frame_expanded | clean | 0.0069 | 0.1846 | 0.5417 | 0.5417 | 1.0000 | 0.2274 | 0.4291 | 0.0000 | 1.0000 |
| reference_temporal_expanded | clean | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| all_empty | low | 0.0133 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0133 | 0.0000 |
| coordinate_prior | low | 0.0156 | 0.4401 | 0.0000 | 0.0000 | n/a | 0.4470 | 0.0000 | 0.0156 | 0.0000 |
| optical_intensity | low | 0.0156 | 0.4401 | 0.0000 | 0.0000 | n/a | 0.4470 | 0.0000 | 0.0000 | 1.0000 |
| frame_only | low | 0.0342 | 0.3707 | 0.0000 | 0.0000 | n/a | 0.3780 | 0.0000 | 0.0318 | 0.0052 |
| temporal | low | 0.0361 | 0.3640 | 0.0000 | 0.0000 | n/a | 0.3698 | 0.0000 | 0.0313 | 0.0208 |
| reference_frame_familiar | low | 0.0320 | 0.2522 | 0.1179 | 0.4638 | 0.1700 | 0.2907 | 0.3612 | 0.0267 | 0.3236 |
| reference_temporal_familiar | low | 0.0387 | 0.1321 | 0.2285 | 0.8466 | 0.2332 | 0.1648 | 0.8125 | 0.0273 | 0.3055 |
| reference_frame_expanded | low | 0.0068 | 0.1893 | 0.5417 | 0.5417 | 1.0000 | 0.2318 | 0.4291 | 0.0000 | 1.0000 |
| reference_temporal_expanded | low | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| all_empty | high | 0.0133 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0133 | 0.0000 |
| coordinate_prior | high | 0.0156 | 0.4401 | 0.0000 | 0.0000 | n/a | 0.4470 | 0.0000 | 0.0156 | 0.0000 |
| optical_intensity | high | 0.0156 | 0.4401 | 0.0000 | 0.0000 | n/a | 0.4470 | 0.0000 | 0.0071 | 0.3757 |
| frame_only | high | 0.0310 | 0.3813 | 0.0000 | 0.0000 | n/a | 0.3865 | 0.0000 | 0.0359 | 0.0000 |
| temporal | high | 0.0325 | 0.3761 | 0.0000 | 0.0000 | n/a | 0.3795 | 0.0000 | 0.0353 | 0.0000 |
| reference_frame_familiar | high | 0.0305 | 0.2049 | 0.1444 | 0.5623 | 0.2051 | 0.2661 | 0.4341 | 0.0269 | 0.3150 |
| reference_temporal_familiar | high | 0.0359 | 0.0965 | 0.2474 | 0.9139 | 0.2515 | 0.1302 | 0.8773 | 0.0279 | 0.2926 |
| reference_frame_expanded | high | 0.0054 | 0.1490 | 0.6317 | 0.6381 | 0.9863 | 0.1856 | 0.5409 | 0.0000 | 0.9954 |
| reference_temporal_expanded | high | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| all_empty | all | 0.0133 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0133 | 0.0000 |
| coordinate_prior | all | 0.0156 | 0.4401 | 0.0000 | 0.0000 | n/a | 0.4470 | 0.0000 | 0.0156 | 0.0000 |
| optical_intensity | all | 0.0156 | 0.4401 | 0.0000 | 0.0000 | n/a | 0.4470 | 0.0000 | 0.0024 | 0.7919 |
| frame_only | all | 0.0339 | 0.3715 | 0.0000 | 0.0000 | n/a | 0.3790 | 0.0000 | 0.0325 | 0.0655 |
| temporal | all | 0.0358 | 0.3650 | 0.0000 | 0.0000 | n/a | 0.3709 | 0.0000 | 0.0320 | 0.0860 |
| reference_frame_familiar | all | 0.0299 | 0.2257 | 0.1251 | 0.4930 | 0.1989 | 0.2713 | 0.3716 | 0.0265 | 0.3212 |
| reference_temporal_familiar | all | 0.0383 | 0.1252 | 0.2305 | 0.8594 | 0.2351 | 0.1564 | 0.8264 | 0.0273 | 0.2999 |
| reference_frame_expanded | all | 0.0064 | 0.1743 | 0.5717 | 0.5738 | 0.9954 | 0.2149 | 0.4664 | 0.0000 | 0.9985 |
| reference_temporal_expanded | all | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | contrast | clean | low | high | all |
|---|---|---|---|---|---|
| H1_brier |  temporal − frame_only (familiar, unseen_brier) | +0.0015 [+0.0002, +0.0026] | +0.0013 [+0.0002, +0.0023] | +0.0010 [+0.0001, +0.0018] | +0.0012 [+0.0002, +0.0022] |
| H1_balanced |  temporal − frame_only (familiar, unseen_balanced_brier) | -0.0098 [-0.0105, -0.0090] | -0.0083 [-0.0093, -0.0074] | -0.0056 [-0.0069, -0.0044] | -0.0079 [-0.0089, -0.0069] |
| H2_temporal_vs_empty |  temporal − all_empty (familiar, unseen_balanced_brier) | -0.1796 [-0.2050, -0.1543] | -0.1650 [-0.1874, -0.1426] | -0.1426 [-0.1591, -0.1262] | -0.1624 [-0.1838, -0.1410] |
| H2_frame_vs_empty |  frame_only − all_empty (familiar, unseen_balanced_brier) | -0.1699 [-0.1959, -0.1438] | -0.1567 [-0.1800, -0.1333] | -0.1370 [-0.1547, -0.1193] | -0.1545 [-0.1769, -0.1322] |
| H2_temporal_vs_prior |  temporal − coordinate_prior (familiar, unseen_balanced_brier) | -0.1381 [-0.1764, -0.0998] | -0.1235 [-0.1588, -0.0881] | -0.1011 [-0.1305, -0.0717] | -0.1209 [-0.1552, -0.0865] |
| H2_frame_vs_prior |  frame_only − coordinate_prior (familiar, unseen_balanced_brier) | -0.1283 [-0.1673, -0.0893] | -0.1151 [-0.1514, -0.0788] | -0.0955 [-0.1261, -0.0648] | -0.1130 [-0.1483, -0.0777] |
| H3_turbidity | temporal high − clean (familiar, unseen_balanced_brier) | | | | +0.0370 [+0.0282, +0.0458] |
| H3_occlusion | temporal 0.4 − 0.1 (familiar, unseen_balanced_brier) | | | | undefined |
| H4_family_temporal | temporal held_out − familiar (, unseen_balanced_brier) | +0.0114 [+0.0096, +0.0133] | +0.0087 [+0.0064, +0.0111] | +0.0040 [+0.0021, +0.0059] | +0.0081 [+0.0060, +0.0101] |
| H4_family_frame | frame_only held_out − familiar (, unseen_balanced_brier) | +0.0085 [+0.0075, +0.0095] | +0.0062 [+0.0048, +0.0075] | +0.0026 [+0.0014, +0.0037] | +0.0057 [+0.0046, +0.0069] |
| H4_completion_temporal | temporal completion_agreement_iou − truth_iou_on_diagnostic_frames (held_out, ) | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| H1_deep_balanced |  temporal − frame_only (familiar, deep_balanced_brier) | -0.0107 [-0.0108, -0.0105] | -0.0095 [-0.0099, -0.0091] | -0.0075 [-0.0084, -0.0065] | -0.0092 [-0.0097, -0.0087] |
| H2_temporal_vs_prior_deep |  temporal − coordinate_prior (familiar, deep_balanced_brier) | -0.0898 [-0.0944, -0.0853] | -0.0822 [-0.0868, -0.0776] | -0.0708 [-0.0754, -0.0661] | -0.0809 [-0.0855, -0.0763] |
| H4_family_temporal_deep | temporal held_out − familiar (, deep_balanced_brier) | +0.0029 [+0.0014, +0.0044] | +0.0015 [+0.0001, +0.0028] | -0.0003 [-0.0010, +0.0005] | +0.0014 [+0.0002, +0.0026] |
| H5_reference_gap |  temporal − reference_temporal_familiar (familiar, unseen_brier) | +0.0549 [+0.0297, +0.0866] | +0.0531 [+0.0267, +0.0863] | +0.0505 [+0.0226, +0.0858] | +0.0529 [+0.0263, +0.0862] |
| H5_reference_gap_balanced |  temporal − reference_temporal_familiar (familiar, unseen_balanced_brier) | +0.3204 [+0.2950, +0.3457] | +0.3350 [+0.3126, +0.3574] | +0.3574 [+0.3409, +0.3738] | +0.3376 [+0.3162, +0.3590] |
| visible_temporal_vs_intensity |  temporal − optical_intensity (familiar, visible_brier) | +0.0361 [+0.0319, +0.0416] | +0.0398 [+0.0346, +0.0459] | +0.0389 [+0.0334, +0.0433] | +0.0383 [+0.0349, +0.0422] |
| visible_frame_vs_intensity |  frame_only − optical_intensity (familiar, visible_brier) | +0.0370 [+0.0325, +0.0429] | +0.0411 [+0.0357, +0.0477] | +0.0405 [+0.0349, +0.0449] | +0.0396 [+0.0360, +0.0437] |

## Calibration (ECE, 15 bins, conditions pooled)

| predictor | unseen familiar | unseen held_out | deep familiar | deep held_out |
|---|---:|---:|---:|---:|
| all_empty | 0.0484 | 0.0163 | 0.0481 | 0.0175 |
| coordinate_prior | 0.0239 | 0.0339 | 0.0332 | 0.0319 |
| optical_intensity | 0.0239 | 0.0339 | 0.0332 | 0.0319 |
| frame_only | 0.1069 | 0.1396 | 0.1019 | 0.1330 |
| temporal | 0.1139 | 0.1463 | 0.1102 | 0.1410 |
| reference_frame_familiar | 0.0021 | 0.0421 | 0.0032 | 0.0546 |
| reference_temporal_familiar | 0.0000 | 0.0472 | 0.0000 | 0.0604 |
| reference_frame_expanded | 0.0025 | 0.0041 | 0.0027 | 0.0070 |
| reference_temporal_expanded | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

## Learned models: per-seed means (familiar, conditions pooled)

| model | seed | unseen Brier | unseen balanced Brier | selected epoch |
|---|---|---:|---:|---:|
| frame_only | 72011 | 0.0516 | 0.3455 | 1 |
| temporal | 72011 | 0.0529 | 0.3376 | 1 |

Parameters per network: 444801. Device: mps. Optical-intensity logistic weights: [59.57190517800306, -11.012227131581826].
Protected files verified unchanged: 792.
