# Stage 7.1-v2 executed report — turbidity re-test with a physically ordered occluder

Generated from `raw_metrics.npz` by the runner. Interpretation: `research/stage_7_1_v2/README.md`.
Test: 720 paired scenes × 2 familiar shapes × 3 conditions × 2 renderers, seed 771300. Network rows average seeds [72011, 72012, 72013]. Reference rows are privileged and matched to the renderer.

## Verdicts (frozen decision rules, applied mechanically)

- **Q1_turbidity_hurts_in_v2**: supported
- **T2_ideal_observer**: turbidity_costs_information
- **Q2_reversal_was_leakage**: supported

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | type | predictor | renderer | metric | table | first − second | result | scenes |
|---|---|---|---|---|---|---|---|---|---:|
| T1_unseen | primary | condition | v2_temporal | v2 | unseen_balanced_brier | all_frames | high − clean | +0.0013 [+0.0009, +0.0018] | 503 |
| T1_deep | primary | condition | v2_temporal | v2 | deep_balanced_brier | all_frames | high − clean | +0.0021 [+0.0014, +0.0029] | 303 |
| T1_unseen_plain | co-reported (proper score) | condition | v2_temporal | v2 | unseen_brier | all_frames | high − clean | +0.0002 [+0.0001, +0.0003] | 720 |
| T1_frame_unseen | secondary | condition | v2_frame_only | v2 | unseen_balanced_brier | all_frames | high − clean | +0.0006 [+0.0004, +0.0008] | 503 |
| T1_frame_deep | secondary | condition | v2_frame_only | v2 | deep_balanced_brier | all_frames | high − clean | +0.0009 [+0.0006, +0.0013] | 303 |
| T1_high_minus_low_unseen | secondary (noise SD held at 0.025) | condition | v2_temporal | v2 | unseen_balanced_brier | all_frames | high − low | +0.0013 [+0.0010, +0.0017] | 503 |
| T1_high_minus_low_deep | secondary (noise SD held at 0.025) | condition | v2_temporal | v2 | deep_balanced_brier | all_frames | high − low | +0.0019 [+0.0013, +0.0026] | 303 |
| T1_visible | descriptive (mechanism: visible evidence) | condition | v2_temporal | v2 | visible_balanced_brier | all_frames | high − clean | +0.0014 [+0.0009, +0.0020] | 714 |
| T2_reference_unseen_plain | ideal-observer check (proper score) | condition | reference_temporal | v2 | unseen_brier | all_frames | high − clean | +0.0001 [+0.0000, +0.0003] | 720 |
| T2_reference_frame_unseen_plain | ideal-observer check (proper score) | condition | reference_frame | v2 | unseen_brier | all_frames | high − clean | +0.0000 [+0.0000, +0.0000] | 720 |
| T2_reference_unseen | descriptive | condition | reference_temporal | v2 | unseen_balanced_brier | all_frames | high − clean | +0.0005 [+0.0001, +0.0012] | 503 |
| T2_reference_deep | descriptive | condition | reference_temporal | v2 | deep_balanced_brier | all_frames | high − clean | +0.0009 [+0.0002, +0.0021] | 303 |
| T3_frozen_unseen | secondary (confounded: trained on 7.1 images) | condition | frozen_temporal | v2 | unseen_balanced_brier | all_frames | high − clean | +0.0415 [+0.0378, +0.0452] | 503 |
| T3_frozen_deep | secondary (confounded: trained on 7.1 images) | condition | frozen_temporal | v2 | deep_balanced_brier | all_frames | high − clean | +0.0189 [+0.0169, +0.0210] | 303 |
| T3_frozen_unseen_plain | secondary (confounded: trained on 7.1 images) | condition | frozen_temporal | v2 | unseen_brier | all_frames | high − clean | +0.0017 [+0.0015, +0.0020] | 720 |
| T3_frozen_frame_unseen | secondary (confounded: trained on 7.1 images) | condition | frozen_frame_only | v2 | unseen_balanced_brier | all_frames | high − clean | +0.0202 [+0.0179, +0.0224] | 503 |
| T3_frozen_frame_deep | secondary (confounded: trained on 7.1 images) | condition | frozen_frame_only | v2 | deep_balanced_brier | all_frames | high − clean | +0.0071 [+0.0055, +0.0089] | 303 |
| A1_replication_frozen_unseen | artifact rule | condition | frozen_temporal | 7.1 | unseen_balanced_brier | all_frames | high − clean | -0.0109 [-0.0148, -0.0075] | 503 |
| A1_replication_frozen_deep | secondary | condition | frozen_temporal | 7.1 | deep_balanced_brier | all_frames | high − clean | -0.0163 [-0.0228, -0.0106] | 303 |
| A1_interaction_frozen_unseen | secondary (confounded by the occluder halo) | interaction | frozen_temporal | both | unseen_balanced_brier | all_frames | high − clean | +0.0524 [+0.0478, +0.0574] | 503 |
| A1_interaction_frozen_deep | secondary (confounded by the occluder halo) | interaction | frozen_temporal | both | deep_balanced_brier | all_frames | high − clean | +0.0352 [+0.0295, +0.0416] | 303 |
| A1_interaction_reference_unseen | artifact rule | interaction | reference_temporal | both | unseen_balanced_brier | all_frames | high − clean | +0.0108 [+0.0072, +0.0149] | 503 |
| A1_interaction_reference_deep | secondary | interaction | reference_temporal | both | deep_balanced_brier | all_frames | high − clean | +0.0181 [+0.0122, +0.0253] | 303 |
| A1_interaction_reference_unseen_plain | co-reported (proper score) | interaction | reference_temporal | both | unseen_brier | all_frames | high − clean | +0.0022 [+0.0014, +0.0031] | 720 |
| A1_world_unseen | secondary (each network in its own world) | world | v2_temporal (v2) vs frozen_temporal (7.1) | both | unseen_balanced_brier | all_frames | high − clean | +0.0122 [+0.0087, +0.0161] | 503 |
| A1_world_deep | secondary (each network in its own world) | world | v2_temporal (v2) vs frozen_temporal (7.1) | both | deep_balanced_brier | all_frames | high − clean | +0.0184 [+0.0126, +0.0251] | 303 |
| A2_replication_frozen_frame | secondary | condition | frozen_frame_only | 7.1 | unseen_balanced_brier | fully_hidden | high − clean | -0.2085 [-0.2264, -0.1912] | 155 |
| A2_replication_reference_frame | secondary | condition | reference_frame | 7.1 | unseen_balanced_brier | fully_hidden | high − clean | -0.2178 [-0.2350, -0.2011] | 155 |
| A2_v2_frozen_frame | secondary (hedging only: no object information) | condition | frozen_frame_only | v2 | unseen_balanced_brier | fully_hidden | high − clean | +0.0092 [+0.0029, +0.0156] | 155 |
| A2_v2_v2_frame | secondary (hedging only: no object information) | condition | v2_frame_only | v2 | unseen_balanced_brier | fully_hidden | high − clean | +0.0029 [+0.0014, +0.0045] | 155 |
| A2_v2_reference_frame | secondary (hedging only: no object information) | condition | reference_frame | v2 | unseen_balanced_brier | fully_hidden | high − clean | +0.0000 [-0.0000, +0.0000] | 155 |
| A2_interaction_frozen_frame | secondary (confounded by the occluder halo) | interaction | frozen_frame_only | both | unseen_balanced_brier | fully_hidden | high − clean | +0.2177 [+0.1990, +0.2381] | 155 |
| A2_interaction_reference_frame | artifact rule | interaction | reference_frame | both | unseen_balanced_brier | fully_hidden | high − clean | +0.2178 [+0.2011, +0.2350] | 155 |
| A2_interaction_frozen_frame_plain | co-reported (proper score) | interaction | frozen_frame_only | both | unseen_brier | fully_hidden | high − clean | +0.0825 [+0.0735, +0.0926] | 155 |
| A2_interaction_reference_frame_plain | co-reported (proper score) | interaction | reference_frame | both | unseen_brier | fully_hidden | high − clean | +0.0791 [+0.0711, +0.0879] | 155 |

## Means by renderer and condition (all frames)

| renderer | condition | predictor | unseen_brier | unseen_balanced_brier | unseen_recall | deep_balanced_brier | deep_recall | visible_balanced_brier |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 7.1 | clean | all_empty | 0.0455 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| 7.1 | clean | coordinate_prior | 0.0428 | 0.4401 | 0.0000 | 0.4412 | 0.0000 | 0.4380 |
| 7.1 | clean | frozen_frame_only | 0.0077 | 0.0382 | 0.8886 | 0.0664 | 0.7999 | 0.0000 |
| 7.1 | clean | frozen_temporal | 0.0050 | 0.0232 | 0.9369 | 0.0370 | 0.8972 | 0.0000 |
| 7.1 | clean | v2_frame_only | 0.0076 | 0.0380 | 0.8887 | 0.0661 | 0.8000 | 0.0000 |
| 7.1 | clean | v2_temporal | 0.0047 | 0.0216 | 0.9405 | 0.0357 | 0.8988 | 0.0000 |
| 7.1 | clean | reference_frame | 0.0076 | 0.0380 | 0.8888 | 0.0661 | 0.8001 | 0.0000 |
| 7.1 | clean | reference_temporal | 0.0033 | 0.0160 | 0.9527 | 0.0273 | 0.9169 | 0.0000 |
| 7.1 | low | all_empty | 0.0455 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| 7.1 | low | coordinate_prior | 0.0428 | 0.4401 | 0.0000 | 0.4412 | 0.0000 | 0.4380 |
| 7.1 | low | frozen_frame_only | 0.0057 | 0.0293 | 0.9145 | 0.0507 | 0.8496 | 0.0000 |
| 7.1 | low | frozen_temporal | 0.0040 | 0.0182 | 0.9511 | 0.0296 | 0.9208 | 0.0000 |
| 7.1 | low | v2_frame_only | 0.0075 | 0.0379 | 0.8887 | 0.0656 | 0.8002 | 0.0000 |
| 7.1 | low | v2_temporal | 0.0046 | 0.0211 | 0.9414 | 0.0354 | 0.8997 | 0.0001 |
| 7.1 | low | reference_frame | 0.0051 | 0.0269 | 0.9209 | 0.0468 | 0.8596 | 0.0000 |
| 7.1 | low | reference_temporal | 0.0020 | 0.0099 | 0.9692 | 0.0172 | 0.9461 | 0.0000 |
| 7.1 | high | all_empty | 0.0455 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| 7.1 | high | coordinate_prior | 0.0428 | 0.4401 | 0.0000 | 0.4412 | 0.0000 | 0.4380 |
| 7.1 | high | frozen_frame_only | 0.0042 | 0.0202 | 0.9408 | 0.0355 | 0.8964 | 0.0022 |
| 7.1 | high | frozen_temporal | 0.0028 | 0.0123 | 0.9692 | 0.0206 | 0.9502 | 0.0019 |
| 7.1 | high | v2_frame_only | 0.0054 | 0.0237 | 0.9371 | 0.0425 | 0.8889 | 0.0063 |
| 7.1 | high | v2_temporal | 0.0038 | 0.0144 | 0.9662 | 0.0250 | 0.9425 | 0.0049 |
| 7.1 | high | reference_frame | 0.0038 | 0.0192 | 0.9419 | 0.0335 | 0.8983 | 0.0001 |
| 7.1 | high | reference_temporal | 0.0012 | 0.0058 | 0.9813 | 0.0101 | 0.9675 | 0.0000 |
| v2 | clean | all_empty | 0.0455 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| v2 | clean | coordinate_prior | 0.0428 | 0.4401 | 0.0000 | 0.4412 | 0.0000 | 0.4380 |
| v2 | clean | frozen_frame_only | 0.0077 | 0.0382 | 0.8886 | 0.0664 | 0.7999 | 0.0000 |
| v2 | clean | frozen_temporal | 0.0050 | 0.0232 | 0.9369 | 0.0370 | 0.8972 | 0.0000 |
| v2 | clean | v2_frame_only | 0.0076 | 0.0380 | 0.8887 | 0.0661 | 0.8000 | 0.0000 |
| v2 | clean | v2_temporal | 0.0047 | 0.0216 | 0.9405 | 0.0357 | 0.8988 | 0.0000 |
| v2 | clean | reference_frame | 0.0076 | 0.0380 | 0.8888 | 0.0661 | 0.8001 | 0.0000 |
| v2 | clean | reference_temporal | 0.0033 | 0.0160 | 0.9527 | 0.0273 | 0.9169 | 0.0000 |
| v2 | low | all_empty | 0.0455 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| v2 | low | coordinate_prior | 0.0428 | 0.4401 | 0.0000 | 0.4412 | 0.0000 | 0.4380 |
| v2 | low | frozen_frame_only | 0.0077 | 0.0385 | 0.8891 | 0.0667 | 0.8011 | 0.0000 |
| v2 | low | frozen_temporal | 0.0051 | 0.0233 | 0.9387 | 0.0374 | 0.9008 | 0.0000 |
| v2 | low | v2_frame_only | 0.0076 | 0.0382 | 0.8887 | 0.0662 | 0.8000 | 0.0000 |
| v2 | low | v2_temporal | 0.0047 | 0.0215 | 0.9409 | 0.0359 | 0.8990 | 0.0000 |
| v2 | low | reference_frame | 0.0076 | 0.0380 | 0.8888 | 0.0661 | 0.8001 | 0.0000 |
| v2 | low | reference_temporal | 0.0033 | 0.0160 | 0.9527 | 0.0273 | 0.9169 | 0.0000 |
| v2 | high | all_empty | 0.0455 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| v2 | high | coordinate_prior | 0.0428 | 0.4401 | 0.0000 | 0.4412 | 0.0000 | 0.4380 |
| v2 | high | frozen_frame_only | 0.0087 | 0.0584 | 0.8348 | 0.0736 | 0.7767 | 0.0076 |
| v2 | high | frozen_temporal | 0.0067 | 0.0647 | 0.8339 | 0.0559 | 0.8557 | 0.0091 |
| v2 | high | v2_frame_only | 0.0077 | 0.0386 | 0.8880 | 0.0670 | 0.7988 | 0.0007 |
| v2 | high | v2_temporal | 0.0049 | 0.0229 | 0.9381 | 0.0378 | 0.8954 | 0.0014 |
| v2 | high | reference_frame | 0.0076 | 0.0381 | 0.8886 | 0.0662 | 0.7999 | 0.0001 |
| v2 | high | reference_temporal | 0.0034 | 0.0165 | 0.9519 | 0.0282 | 0.9156 | 0.0000 |

## Means by renderer and condition (fully hidden)

| renderer | condition | predictor | unseen_brier | unseen_balanced_brier | unseen_recall | deep_balanced_brier | deep_recall | visible_balanced_brier |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 7.1 | clean | all_empty | 0.1439 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| 7.1 | clean | coordinate_prior | 0.1287 | 0.4387 | 0.0000 | 0.4384 | 0.0000 | n/a |
| 7.1 | clean | frozen_frame_only | 0.1157 | 0.3339 | 0.0006 | 0.3222 | 0.0002 | n/a |
| 7.1 | clean | frozen_temporal | 0.0523 | 0.1479 | 0.5888 | 0.1387 | 0.6022 | n/a |
| 7.1 | clean | v2_frame_only | 0.1145 | 0.3353 | 0.0000 | 0.3226 | 0.0000 | n/a |
| 7.1 | clean | v2_temporal | 0.0498 | 0.1453 | 0.5924 | 0.1346 | 0.6090 | n/a |
| 7.1 | clean | reference_frame | 0.1141 | 0.3350 | 0.0000 | 0.3226 | 0.0000 | n/a |
| 7.1 | clean | reference_temporal | 0.0358 | 0.1144 | 0.6639 | 0.1098 | 0.6646 | n/a |
| 7.1 | low | all_empty | 0.1439 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| 7.1 | low | coordinate_prior | 0.1287 | 0.4387 | 0.0000 | 0.4384 | 0.0000 | n/a |
| 7.1 | low | frozen_frame_only | 0.0668 | 0.2111 | 0.3887 | 0.2029 | 0.4020 | n/a |
| 7.1 | low | frozen_temporal | 0.0427 | 0.1216 | 0.6704 | 0.1130 | 0.6923 | n/a |
| 7.1 | low | v2_frame_only | 0.1121 | 0.3319 | 0.0010 | 0.3168 | 0.0013 | n/a |
| 7.1 | low | v2_temporal | 0.0483 | 0.1426 | 0.6002 | 0.1334 | 0.6127 | n/a |
| 7.1 | low | reference_frame | 0.0550 | 0.1826 | 0.4692 | 0.1780 | 0.4709 | n/a |
| 7.1 | low | reference_temporal | 0.0201 | 0.0678 | 0.7950 | 0.0662 | 0.7961 | n/a |
| 7.1 | high | all_empty | 0.1439 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| 7.1 | high | coordinate_prior | 0.1287 | 0.4387 | 0.0000 | 0.4384 | 0.0000 | n/a |
| 7.1 | high | frozen_frame_only | 0.0396 | 0.1254 | 0.6332 | 0.1239 | 0.6380 | n/a |
| 7.1 | high | frozen_temporal | 0.0243 | 0.0673 | 0.8293 | 0.0648 | 0.8405 | n/a |
| 7.1 | high | v2_frame_only | 0.0487 | 0.1471 | 0.6048 | 0.1461 | 0.6058 | n/a |
| 7.1 | high | v2_temporal | 0.0328 | 0.0830 | 0.8021 | 0.0817 | 0.8044 | n/a |
| 7.1 | high | reference_frame | 0.0351 | 0.1172 | 0.6456 | 0.1161 | 0.6481 | n/a |
| 7.1 | high | reference_temporal | 0.0110 | 0.0362 | 0.8846 | 0.0360 | 0.8852 | n/a |
| v2 | clean | all_empty | 0.1439 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| v2 | clean | coordinate_prior | 0.1287 | 0.4387 | 0.0000 | 0.4384 | 0.0000 | n/a |
| v2 | clean | frozen_frame_only | 0.1157 | 0.3339 | 0.0006 | 0.3222 | 0.0002 | n/a |
| v2 | clean | frozen_temporal | 0.0523 | 0.1479 | 0.5888 | 0.1387 | 0.6022 | n/a |
| v2 | clean | v2_frame_only | 0.1145 | 0.3353 | 0.0000 | 0.3226 | 0.0000 | n/a |
| v2 | clean | v2_temporal | 0.0498 | 0.1453 | 0.5924 | 0.1346 | 0.6090 | n/a |
| v2 | clean | reference_frame | 0.1141 | 0.3350 | 0.0000 | 0.3226 | 0.0000 | n/a |
| v2 | clean | reference_temporal | 0.0358 | 0.1144 | 0.6639 | 0.1098 | 0.6646 | n/a |
| v2 | low | all_empty | 0.1439 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| v2 | low | coordinate_prior | 0.1287 | 0.4387 | 0.0000 | 0.4384 | 0.0000 | n/a |
| v2 | low | frozen_frame_only | 0.1174 | 0.3407 | 0.0096 | 0.3263 | 0.0122 | n/a |
| v2 | low | frozen_temporal | 0.0545 | 0.1533 | 0.5916 | 0.1417 | 0.6146 | n/a |
| v2 | low | v2_frame_only | 0.1144 | 0.3367 | 0.0000 | 0.3220 | 0.0000 | n/a |
| v2 | low | v2_temporal | 0.0496 | 0.1457 | 0.5947 | 0.1359 | 0.6089 | n/a |
| v2 | low | reference_frame | 0.1141 | 0.3350 | 0.0000 | 0.3226 | 0.0000 | n/a |
| v2 | low | reference_temporal | 0.0358 | 0.1144 | 0.6639 | 0.1098 | 0.6646 | n/a |
| v2 | high | all_empty | 0.1439 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| v2 | high | coordinate_prior | 0.1287 | 0.4387 | 0.0000 | 0.4384 | 0.0000 | n/a |
| v2 | high | frozen_frame_only | 0.1220 | 0.3430 | 0.0070 | 0.3112 | 0.0146 | n/a |
| v2 | high | frozen_temporal | 0.0613 | 0.1764 | 0.5476 | 0.1499 | 0.6045 | n/a |
| v2 | high | v2_frame_only | 0.1150 | 0.3382 | 0.0000 | 0.3238 | 0.0001 | n/a |
| v2 | high | v2_temporal | 0.0508 | 0.1503 | 0.5863 | 0.1403 | 0.6021 | n/a |
| v2 | high | reference_frame | 0.1141 | 0.3350 | 0.0000 | 0.3226 | 0.0000 | n/a |
| v2 | high | reference_temporal | 0.0363 | 0.1163 | 0.6601 | 0.1118 | 0.6612 | n/a |

## Per network seed: high − clean, unseen balanced Brier (all frames)

| network | seed | 7.1 renderer | v2 renderer |
|---|---|---:|---:|
| frozen_frame_only | 72011 | -0.0180 | 0.0200 |
| frozen_frame_only | 72012 | -0.0179 | 0.0181 |
| frozen_frame_only | 72013 | -0.0181 | 0.0224 |
| frozen_temporal | 72011 | -0.0106 | 0.0325 |
| frozen_temporal | 72012 | -0.0111 | 0.0416 |
| frozen_temporal | 72013 | -0.0109 | 0.0504 |
| v2_frame_only | 72011 | -0.0143 | 0.0005 |
| v2_frame_only | 72012 | -0.0145 | 0.0006 |
| v2_frame_only | 72013 | -0.0142 | 0.0007 |
| v2_temporal | 72011 | -0.0079 | 0.0013 |
| v2_temporal | 72012 | -0.0073 | 0.0016 |
| v2_temporal | 72013 | -0.0063 | 0.0010 |

Scenes with at least one fully hidden frame: 155.
Device: mps. Protected files verified unchanged: 1173.
