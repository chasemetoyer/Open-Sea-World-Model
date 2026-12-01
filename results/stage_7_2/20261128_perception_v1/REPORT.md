# Stage 7.2 executed report — underwater optical perception

Numbers are generated from `raw_metrics.npz` by the runner. Interpretation is in
`research/stage_7_2/README.md`. Unseen = pixels inside the missing-data strip.

Test: 240 paired scenes × 4 shapes × 3 conditions, seed 720300. Learned seeds averaged per scene (72011, 72012, 72013). Reference rows are privileged (they know the renderer and the catalog).

## familiar shapes

| predictor | condition | unseen Brier | unseen bal. Brier | unseen IoU | unseen recall | unseen precision | deep bal. Brier | deep recall | visible Brier | visible IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| all_empty | clean | 0.0450 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0489 | 0.0000 |
| coordinate_prior | clean | 0.0422 | 0.4387 | 0.0000 | 0.0000 | n/a | 0.4419 | 0.0000 | 0.0457 | 0.0000 |
| optical_intensity | clean | 0.0422 | 0.4387 | 0.0000 | 0.0000 | n/a | 0.4419 | 0.0000 | 0.0000 | 1.0000 |
| frame_only | clean | 0.0066 | 0.0318 | 0.9046 | 0.9047 | 0.9990 | 0.0598 | 0.8158 | 0.0000 | 0.9999 |
| temporal | clean | 0.0046 | 0.0219 | 0.9316 | 0.9358 | 0.9736 | 0.0370 | 0.8885 | 0.0000 | 0.9999 |
| reference_frame_familiar | clean | 0.0065 | 0.0321 | 0.9048 | 0.9048 | 1.0000 | 0.0603 | 0.8158 | 0.0000 | 1.0000 |
| reference_temporal_familiar | clean | 0.0037 | 0.0178 | 0.9455 | 0.9457 | 0.9998 | 0.0321 | 0.8992 | 0.0000 | 1.0000 |
| reference_frame_expanded | clean | 0.0069 | 0.0379 | 0.9048 | 0.9048 | 1.0000 | 0.0715 | 0.8158 | 0.0000 | 1.0000 |
| reference_temporal_expanded | clean | 0.0039 | 0.0215 | 0.9455 | 0.9457 | 0.9998 | 0.0391 | 0.8992 | 0.0000 | 1.0000 |
| all_empty | low | 0.0450 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0489 | 0.0000 |
| coordinate_prior | low | 0.0422 | 0.4387 | 0.0000 | 0.0000 | n/a | 0.4419 | 0.0000 | 0.0457 | 0.0000 |
| optical_intensity | low | 0.0422 | 0.4387 | 0.0000 | 0.0000 | n/a | 0.4419 | 0.0000 | 0.0000 | 1.0000 |
| frame_only | low | 0.0053 | 0.0258 | 0.9219 | 0.9232 | 0.9852 | 0.0484 | 0.8543 | 0.0000 | 0.9998 |
| temporal | low | 0.0038 | 0.0175 | 0.9442 | 0.9493 | 0.9772 | 0.0296 | 0.9124 | 0.0000 | 0.9999 |
| reference_frame_familiar | low | 0.0049 | 0.0240 | 0.9272 | 0.9280 | 0.9985 | 0.0452 | 0.8621 | 0.0000 | 1.0000 |
| reference_temporal_familiar | low | 0.0027 | 0.0129 | 0.9596 | 0.9598 | 0.9996 | 0.0231 | 0.9271 | 0.0000 | 1.0000 |
| reference_frame_expanded | low | 0.0052 | 0.0290 | 0.9259 | 0.9265 | 0.9991 | 0.0549 | 0.8592 | 0.0000 | 1.0000 |
| reference_temporal_expanded | low | 0.0030 | 0.0162 | 0.9590 | 0.9592 | 0.9996 | 0.0291 | 0.9261 | 0.0000 | 1.0000 |
| all_empty | high | 0.0450 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0489 | 0.0000 |
| coordinate_prior | high | 0.0422 | 0.4387 | 0.0000 | 0.0000 | n/a | 0.4419 | 0.0000 | 0.0457 | 0.0000 |
| optical_intensity | high | 0.0422 | 0.4387 | 0.0000 | 0.0000 | n/a | 0.4419 | 0.0000 | 0.0061 | 0.8224 |
| frame_only | high | 0.0039 | 0.0179 | 0.9441 | 0.9461 | 0.9754 | 0.0339 | 0.8982 | 0.0000 | 0.9953 |
| temporal | high | 0.0028 | 0.0118 | 0.9631 | 0.9697 | 0.9780 | 0.0206 | 0.9484 | 0.0000 | 0.9944 |
| reference_frame_familiar | high | 0.0035 | 0.0168 | 0.9467 | 0.9477 | 0.9902 | 0.0318 | 0.9012 | 0.0000 | 0.9990 |
| reference_temporal_familiar | high | 0.0019 | 0.0088 | 0.9719 | 0.9726 | 0.9966 | 0.0156 | 0.9511 | 0.0000 | 1.0000 |
| reference_frame_expanded | high | 0.0039 | 0.0217 | 0.9429 | 0.9436 | 0.9970 | 0.0413 | 0.8921 | 0.0000 | 0.9988 |
| reference_temporal_expanded | high | 0.0021 | 0.0115 | 0.9705 | 0.9710 | 0.9990 | 0.0204 | 0.9481 | 0.0000 | 1.0000 |
| all_empty | all | 0.0450 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0489 | 0.0000 |
| coordinate_prior | all | 0.0422 | 0.4387 | 0.0000 | 0.0000 | n/a | 0.4419 | 0.0000 | 0.0457 | 0.0000 |
| optical_intensity | all | 0.0422 | 0.4387 | 0.0000 | 0.0000 | n/a | 0.4419 | 0.0000 | 0.0020 | 0.9408 |
| frame_only | all | 0.0052 | 0.0252 | 0.9235 | 0.9247 | 0.9812 | 0.0474 | 0.8561 | 0.0000 | 0.9984 |
| temporal | all | 0.0037 | 0.0171 | 0.9463 | 0.9516 | 0.9763 | 0.0291 | 0.9164 | 0.0000 | 0.9981 |
| reference_frame_familiar | all | 0.0050 | 0.0243 | 0.9262 | 0.9268 | 0.9924 | 0.0458 | 0.8597 | 0.0000 | 0.9997 |
| reference_temporal_familiar | all | 0.0027 | 0.0132 | 0.9590 | 0.9594 | 0.9970 | 0.0236 | 0.9258 | 0.0000 | 1.0000 |
| reference_frame_expanded | all | 0.0053 | 0.0295 | 0.9245 | 0.9250 | 0.9987 | 0.0559 | 0.8557 | 0.0000 | 0.9996 |
| reference_temporal_expanded | all | 0.0030 | 0.0164 | 0.9583 | 0.9587 | 0.9995 | 0.0295 | 0.9245 | 0.0000 | 1.0000 |

## held_out shapes

| predictor | condition | unseen Brier | unseen bal. Brier | unseen IoU | unseen recall | unseen precision | deep bal. Brier | deep recall | visible Brier | visible IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| all_empty | clean | 0.0131 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0144 | 0.0000 |
| coordinate_prior | clean | 0.0146 | 0.4370 | 0.0000 | 0.0000 | n/a | 0.4413 | 0.0000 | 0.0157 | 0.0000 |
| optical_intensity | clean | 0.0146 | 0.4370 | 0.0000 | 0.0000 | n/a | 0.4413 | 0.0000 | 0.0000 | 1.0000 |
| frame_only | clean | 0.0517 | 0.1455 | 0.1015 | 0.7397 | 0.1375 | 0.2817 | 0.3677 | 0.0147 | 0.5188 |
| temporal | clean | 0.0544 | 0.1348 | 0.1172 | 0.7889 | 0.1365 | 0.2608 | 0.4871 | 0.0092 | 0.6078 |
| reference_frame_familiar | clean | 0.0448 | 0.1550 | 0.1168 | 0.7177 | 0.1547 | 0.2232 | 0.4867 | 0.0256 | 0.3491 |
| reference_temporal_familiar | clean | 0.0423 | 0.1261 | 0.1530 | 0.7988 | 0.1756 | 0.1768 | 0.6713 | 0.0268 | 0.3339 |
| reference_frame_expanded | clean | 0.0042 | 0.0738 | 0.8135 | 0.8135 | 1.0000 | 0.1579 | 0.5942 | 0.0000 | 1.0000 |
| reference_temporal_expanded | clean | 0.0023 | 0.0411 | 0.8944 | 0.8961 | 0.9920 | 0.0840 | 0.7845 | 0.0000 | 1.0000 |
| all_empty | low | 0.0131 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0144 | 0.0000 |
| coordinate_prior | low | 0.0146 | 0.4370 | 0.0000 | 0.0000 | n/a | 0.4413 | 0.0000 | 0.0157 | 0.0000 |
| optical_intensity | low | 0.0146 | 0.4370 | 0.0000 | 0.0000 | n/a | 0.4413 | 0.0000 | 0.0000 | 0.9998 |
| frame_only | low | 0.0511 | 0.1464 | 0.1026 | 0.7406 | 0.1330 | 0.2875 | 0.3664 | 0.0151 | 0.4920 |
| temporal | low | 0.0538 | 0.1327 | 0.1213 | 0.7966 | 0.1375 | 0.2640 | 0.4970 | 0.0092 | 0.5927 |
| reference_frame_familiar | low | 0.0470 | 0.1596 | 0.1199 | 0.7250 | 0.1503 | 0.2345 | 0.5107 | 0.0265 | 0.3496 |
| reference_temporal_familiar | low | 0.0434 | 0.1286 | 0.1561 | 0.8027 | 0.1757 | 0.1794 | 0.6882 | 0.0275 | 0.3350 |
| reference_frame_expanded | low | 0.0041 | 0.0743 | 0.8147 | 0.8147 | 0.9944 | 0.1586 | 0.5977 | 0.0000 | 1.0000 |
| reference_temporal_expanded | low | 0.0021 | 0.0382 | 0.9030 | 0.9032 | 0.9938 | 0.0788 | 0.7984 | 0.0000 | 1.0000 |
| all_empty | high | 0.0131 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0144 | 0.0000 |
| coordinate_prior | high | 0.0146 | 0.4370 | 0.0000 | 0.0000 | n/a | 0.4413 | 0.0000 | 0.0157 | 0.0000 |
| optical_intensity | high | 0.0146 | 0.4370 | 0.0000 | 0.0000 | n/a | 0.4413 | 0.0000 | 0.0049 | 0.5419 |
| frame_only | high | 0.0498 | 0.1288 | 0.1191 | 0.7957 | 0.1354 | 0.2409 | 0.5276 | 0.0171 | 0.4214 |
| temporal | high | 0.0514 | 0.1132 | 0.1378 | 0.8564 | 0.1450 | 0.2128 | 0.6597 | 0.0112 | 0.4999 |
| reference_frame_familiar | high | 0.0444 | 0.1394 | 0.1257 | 0.7715 | 0.1477 | 0.2241 | 0.5487 | 0.0272 | 0.3375 |
| reference_temporal_familiar | high | 0.0406 | 0.1250 | 0.1605 | 0.8130 | 0.1767 | 0.1783 | 0.7039 | 0.0283 | 0.3229 |
| reference_frame_expanded | high | 0.0036 | 0.0619 | 0.8362 | 0.8411 | 0.9763 | 0.1317 | 0.6583 | 0.0000 | 0.9929 |
| reference_temporal_expanded | high | 0.0018 | 0.0321 | 0.9156 | 0.9177 | 0.9842 | 0.0659 | 0.8297 | 0.0000 | 0.9987 |
| all_empty | all | 0.0131 | 0.5000 | 0.0000 | 0.0000 | n/a | 0.5000 | 0.0000 | 0.0144 | 0.0000 |
| coordinate_prior | all | 0.0146 | 0.4370 | 0.0000 | 0.0000 | n/a | 0.4413 | 0.0000 | 0.0157 | 0.0000 |
| optical_intensity | all | 0.0146 | 0.4370 | 0.0000 | 0.0000 | n/a | 0.4413 | 0.0000 | 0.0016 | 0.8472 |
| frame_only | all | 0.0509 | 0.1402 | 0.1077 | 0.7587 | 0.1353 | 0.2700 | 0.4206 | 0.0156 | 0.4774 |
| temporal | all | 0.0532 | 0.1269 | 0.1254 | 0.8140 | 0.1397 | 0.2459 | 0.5479 | 0.0099 | 0.5668 |
| reference_frame_familiar | all | 0.0454 | 0.1513 | 0.1208 | 0.7381 | 0.1504 | 0.2273 | 0.5154 | 0.0264 | 0.3454 |
| reference_temporal_familiar | all | 0.0421 | 0.1265 | 0.1566 | 0.8048 | 0.1763 | 0.1782 | 0.6878 | 0.0275 | 0.3306 |
| reference_frame_expanded | all | 0.0040 | 0.0700 | 0.8215 | 0.8231 | 0.9889 | 0.1494 | 0.6167 | 0.0000 | 0.9976 |
| reference_temporal_expanded | all | 0.0020 | 0.0372 | 0.9043 | 0.9057 | 0.9895 | 0.0762 | 0.8042 | 0.0000 | 0.9996 |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | contrast | clean | low | high | all |
|---|---|---|---|---|---|
| H1_brier | temporal − frame_only (familiar, unseen_brier) | -0.0020 [-0.0029, -0.0012] | -0.0015 [-0.0023, -0.0007] | -0.0011 [-0.0019, -0.0005] | -0.0015 [-0.0023, -0.0009] |
| H1_balanced | temporal − frame_only (familiar, unseen_balanced_brier) | -0.0099 [-0.0146, -0.0054] | -0.0084 [-0.0130, -0.0040] | -0.0060 [-0.0100, -0.0025] | -0.0081 [-0.0123, -0.0043] |
| H2_temporal_vs_empty | temporal − all_empty (familiar, unseen_balanced_brier) | -0.4781 [-0.4863, -0.4688] | -0.4825 [-0.4893, -0.4750] | -0.4882 [-0.4934, -0.4820] | -0.4829 [-0.4895, -0.4758] |
| H2_frame_vs_empty | frame_only − all_empty (familiar, unseen_balanced_brier) | -0.4682 [-0.4779, -0.4579] | -0.4742 [-0.4830, -0.4648] | -0.4821 [-0.4895, -0.4744] | -0.4748 [-0.4833, -0.4656] |
| H2_temporal_vs_prior | temporal − coordinate_prior (familiar, unseen_balanced_brier) | -0.4167 [-0.4252, -0.4068] | -0.4212 [-0.4285, -0.4132] | -0.4269 [-0.4329, -0.4200] | -0.4216 [-0.4288, -0.4136] |
| H2_frame_vs_prior | frame_only − coordinate_prior (familiar, unseen_balanced_brier) | -0.4069 [-0.4170, -0.3962] | -0.4129 [-0.4221, -0.4031] | -0.4208 [-0.4285, -0.4124] | -0.4135 [-0.4224, -0.4038] |
| H3_turbidity | temporal: high − clean (familiar, unseen_balanced_brier) |  |  |  | -0.0101 [-0.0153, -0.0055] |
| H3_occlusion | temporal: 0.4 − 0.1 (familiar, unseen_balanced_brier) |  |  |  | +0.0365 [+0.0216, +0.0539] |
| H4_family_temporal | temporal: held_out − familiar (unseen_balanced_brier) | +0.1113 [+0.1032, +0.1201] | +0.1140 [+0.1062, +0.1224] | +0.1005 [+0.0933, +0.1084] | +0.1086 [+0.1014, +0.1164] |
| H4_family_frame | frame_only: held_out − familiar (unseen_balanced_brier) | +0.1110 [+0.1031, +0.1191] | +0.1184 [+0.1099, +0.1268] | +0.1095 [+0.1014, +0.1174] | +0.1129 [+0.1051, +0.1207] |
| H4_completion_temporal | temporal: completion_agreement_iou − truth_iou_on_diagnostic_frames (held_out) | +0.4946 [+0.4616, +0.5252] | +0.4926 [+0.4597, +0.5230] | +0.4852 [+0.4523, +0.5165] | +0.4908 [+0.4578, +0.5215] |
| H1_deep_balanced | temporal − frame_only (familiar, deep_balanced_brier) | -0.0229 [-0.0319, -0.0147] | -0.0188 [-0.0275, -0.0105] | -0.0133 [-0.0208, -0.0063] | -0.0183 [-0.0260, -0.0112] |
| H2_temporal_vs_prior_deep | temporal − coordinate_prior (familiar, deep_balanced_brier) | -0.4050 [-0.4207, -0.3871] | -0.4123 [-0.4253, -0.3977] | -0.4213 [-0.4318, -0.4083] | -0.4129 [-0.4256, -0.3982] |
| H4_family_temporal_deep | temporal: held_out − familiar (deep_balanced_brier) | +0.2215 [+0.2038, +0.2395] | +0.2326 [+0.2150, +0.2506] | +0.1910 [+0.1756, +0.2057] | +0.2151 [+0.2000, +0.2297] |
| H5_reference_gap | temporal − reference_temporal_familiar (familiar, unseen_brier) | +0.0009 [+0.0005, +0.0016] | +0.0011 [+0.0004, +0.0019] | +0.0009 [+0.0003, +0.0015] | +0.0010 [+0.0005, +0.0015] |
| H5_reference_gap_balanced | temporal − reference_temporal_familiar (familiar, unseen_balanced_brier) | +0.0041 [+0.0022, +0.0067] | +0.0045 [+0.0019, +0.0076] | +0.0030 [+0.0006, +0.0053] | +0.0039 [+0.0020, +0.0059] |
| visible_temporal_vs_intensity | temporal − optical_intensity (familiar, visible_brier) | +0.0000 [+0.0000, +0.0000] | +0.0000 [-0.0000, +0.0000] | -0.0061 [-0.0071, -0.0051] | -0.0020 [-0.0024, -0.0017] |
| visible_frame_vs_intensity | frame_only − optical_intensity (familiar, visible_brier) | +0.0000 [+0.0000, +0.0000] | +0.0000 [-0.0000, +0.0000] | -0.0061 [-0.0071, -0.0052] | -0.0020 [-0.0024, -0.0017] |

## Calibration (ECE, 15 bins, conditions pooled)

| predictor | unseen familiar | unseen held_out | deep familiar | deep held_out |
|---|---:|---:|---:|---:|
| all_empty | 0.0462 | 0.0134 | 0.0438 | 0.0122 |
| coordinate_prior | 0.0022 | 0.0349 | 0.0040 | 0.0341 |
| optical_intensity | 0.0022 | 0.0349 | 0.0040 | 0.0341 |
| frame_only | 0.0006 | 0.0528 | 0.0012 | 0.0570 |
| temporal | 0.0012 | 0.0539 | 0.0024 | 0.0568 |
| reference_frame_familiar | 0.0008 | 0.0483 | 0.0016 | 0.0528 |
| reference_temporal_familiar | 0.0007 | 0.0455 | 0.0013 | 0.0504 |
| reference_frame_expanded | 0.0045 | 0.0047 | 0.0080 | 0.0085 |
| reference_temporal_expanded | 0.0028 | 0.0021 | 0.0052 | 0.0039 |

## Learned models: per-seed means (familiar, conditions pooled)

| model | seed | unseen Brier | unseen balanced Brier | selected epoch |
|---|---|---:|---:|---:|
| frame_only | 72011 | 0.0052 | 0.0253 | 13 |
| frame_only | 72012 | 0.0052 | 0.0251 | 13 |
| frame_only | 72013 | 0.0053 | 0.0251 | 13 |
| temporal | 72011 | 0.0037 | 0.0170 | 11 |
| temporal | 72012 | 0.0039 | 0.0184 | 10 |
| temporal | 72013 | 0.0035 | 0.0158 | 12 |

Parameters per network: 444801. Device: mps. Optical-intensity logistic weights: [57.7506882475386, -10.473526667484858].
Protected files verified unchanged: 792.
