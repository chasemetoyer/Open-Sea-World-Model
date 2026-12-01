# Stage 7.1-v2 executed report — turbidity re-test with a physically ordered occluder

Generated from `raw_metrics.npz` by the runner. Interpretation: `research/stage_7_1_v2/README.md`.
Test: 3 paired scenes × 2 familiar shapes × 3 conditions × 2 renderers, seed 799771. Network rows average seeds [72011]. Reference rows are privileged and matched to the renderer.

## Verdicts (frozen decision rules, applied mechanically)

- **Q1_turbidity_hurts_in_v2**: supported
- **T2_ideal_observer**: no_detectable_cost
- **Q2_reversal_was_leakage**: partially_supported

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | type | predictor | renderer | metric | table | first − second | result | scenes |
|---|---|---|---|---|---|---|---|---|---:|
| T1_unseen | primary | condition | v2_temporal | v2 | unseen_balanced_brier | all_frames | high − clean | +0.0257 [+0.0170, +0.0309] | 3 |
| T1_deep | primary | condition | v2_temporal | v2 | deep_balanced_brier | all_frames | high − clean | +0.0112 [+0.0104, +0.0120] | 2 |
| T1_unseen_plain | co-reported (proper score) | condition | v2_temporal | v2 | unseen_brier | all_frames | high − clean | -0.0031 [-0.0046, -0.0023] | 3 |
| T1_frame_unseen | secondary | condition | v2_frame_only | v2 | unseen_balanced_brier | all_frames | high − clean | +0.0235 [+0.0153, +0.0287] | 3 |
| T1_frame_deep | secondary | condition | v2_frame_only | v2 | deep_balanced_brier | all_frames | high − clean | +0.0106 [+0.0100, +0.0112] | 2 |
| T1_high_minus_low_unseen | secondary (noise SD held at 0.025) | condition | v2_temporal | v2 | unseen_balanced_brier | all_frames | high − low | +0.0150 [+0.0097, +0.0184] | 3 |
| T1_high_minus_low_deep | secondary (noise SD held at 0.025) | condition | v2_temporal | v2 | deep_balanced_brier | all_frames | high − low | +0.0065 [+0.0061, +0.0070] | 2 |
| T1_visible | descriptive (mechanism: visible evidence) | condition | v2_temporal | v2 | visible_balanced_brier | all_frames | high − clean | +0.0786 [+0.0631, +0.0883] | 3 |
| T2_reference_unseen_plain | ideal-observer check (proper score) | condition | reference_temporal | v2 | unseen_brier | all_frames | high − clean | -0.0000 [-0.0000, +0.0000] | 3 |
| T2_reference_frame_unseen_plain | ideal-observer check (proper score) | condition | reference_frame | v2 | unseen_brier | all_frames | high − clean | +0.0000 [+0.0000, +0.0000] | 3 |
| T2_reference_unseen | descriptive | condition | reference_temporal | v2 | unseen_balanced_brier | all_frames | high − clean | +0.0000 [+0.0000, +0.0000] | 3 |
| T2_reference_deep | descriptive | condition | reference_temporal | v2 | deep_balanced_brier | all_frames | high − clean | +0.0000 [+0.0000, +0.0000] | 2 |
| T3_frozen_unseen | secondary (confounded: trained on 7.1 images) | condition | frozen_temporal | v2 | unseen_balanced_brier | all_frames | high − clean | +0.0349 [+0.0295, +0.0429] | 3 |
| T3_frozen_deep | secondary (confounded: trained on 7.1 images) | condition | frozen_temporal | v2 | deep_balanced_brier | all_frames | high − clean | +0.0216 [+0.0101, +0.0331] | 2 |
| T3_frozen_unseen_plain | secondary (confounded: trained on 7.1 images) | condition | frozen_temporal | v2 | unseen_brier | all_frames | high − clean | +0.0014 [+0.0008, +0.0019] | 3 |
| T3_frozen_frame_unseen | secondary (confounded: trained on 7.1 images) | condition | frozen_frame_only | v2 | unseen_balanced_brier | all_frames | high − clean | +0.0199 [+0.0091, +0.0301] | 3 |
| T3_frozen_frame_deep | secondary (confounded: trained on 7.1 images) | condition | frozen_frame_only | v2 | deep_balanced_brier | all_frames | high − clean | +0.0120 [+0.0001, +0.0238] | 2 |
| A1_replication_frozen_unseen | artifact rule | condition | frozen_temporal | 7.1 | unseen_balanced_brier | all_frames | high − clean | -0.0092 [-0.0185, +0.0002] | 3 |
| A1_replication_frozen_deep | secondary | condition | frozen_temporal | 7.1 | deep_balanced_brier | all_frames | high − clean | -0.0157 [-0.0320, +0.0006] | 2 |
| A1_interaction_frozen_unseen | secondary (confounded by the occluder halo) | interaction | frozen_temporal | both | unseen_balanced_brier | all_frames | high − clean | +0.0441 [+0.0353, +0.0507] | 3 |
| A1_interaction_frozen_deep | secondary (confounded by the occluder halo) | interaction | frozen_temporal | both | deep_balanced_brier | all_frames | high − clean | +0.0373 [+0.0096, +0.0651] | 2 |
| A1_interaction_reference_unseen | artifact rule | interaction | reference_temporal | both | unseen_balanced_brier | all_frames | high − clean | +0.0161 [+0.0000, +0.0322] | 3 |
| A1_interaction_reference_deep | secondary | interaction | reference_temporal | both | deep_balanced_brier | all_frames | high − clean | +0.0313 [+0.0000, +0.0625] | 2 |
| A1_interaction_reference_unseen_plain | co-reported (proper score) | interaction | reference_temporal | both | unseen_brier | all_frames | high − clean | +0.0025 [+0.0000, +0.0049] | 3 |
| A1_world_unseen | secondary (each network in its own world) | world | v2_temporal (v2) vs frozen_temporal (7.1) | both | unseen_balanced_brier | all_frames | high − clean | +0.0349 [+0.0171, +0.0489] | 3 |
| A1_world_deep | secondary (each network in its own world) | world | v2_temporal (v2) vs frozen_temporal (7.1) | both | deep_balanced_brier | all_frames | high − clean | +0.0269 [+0.0114, +0.0424] | 2 |
| A2_replication_frozen_frame | secondary | condition | frozen_frame_only | 7.1 | unseen_balanced_brier | fully_hidden | high − clean | -0.1018 [-0.1018, -0.1018] | 1 |
| A2_replication_reference_frame | secondary | condition | reference_frame | 7.1 | unseen_balanced_brier | fully_hidden | high − clean | -0.1726 [-0.1726, -0.1726] | 1 |
| A2_v2_frozen_frame | secondary (hedging only: no object information) | condition | frozen_frame_only | v2 | unseen_balanced_brier | fully_hidden | high − clean | +0.0437 [+0.0437, +0.0437] | 1 |
| A2_v2_v2_frame | secondary (hedging only: no object information) | condition | v2_frame_only | v2 | unseen_balanced_brier | fully_hidden | high − clean | +0.0091 [+0.0091, +0.0091] | 1 |
| A2_v2_reference_frame | secondary (hedging only: no object information) | condition | reference_frame | v2 | unseen_balanced_brier | fully_hidden | high − clean | +0.0000 [+0.0000, +0.0000] | 1 |
| A2_interaction_frozen_frame | secondary (confounded by the occluder halo) | interaction | frozen_frame_only | both | unseen_balanced_brier | fully_hidden | high − clean | +0.1455 [+0.1455, +0.1455] | 1 |
| A2_interaction_reference_frame | artifact rule | interaction | reference_frame | both | unseen_balanced_brier | fully_hidden | high − clean | +0.1726 [+0.1726, +0.1726] | 1 |
| A2_interaction_frozen_frame_plain | co-reported (proper score) | interaction | frozen_frame_only | both | unseen_brier | fully_hidden | high − clean | +0.0383 [+0.0383, +0.0383] | 1 |
| A2_interaction_reference_frame_plain | co-reported (proper score) | interaction | reference_frame | both | unseen_brier | fully_hidden | high − clean | +0.0448 [+0.0448, +0.0448] | 1 |

## Means by renderer and condition (all frames)

| renderer | condition | predictor | unseen_brier | unseen_balanced_brier | unseen_recall | deep_balanced_brier | deep_recall | visible_balanced_brier |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 7.1 | clean | all_empty | 0.0320 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| 7.1 | clean | coordinate_prior | 0.0333 | 0.4486 | 0.0000 | 0.4740 | 0.0000 | 0.4433 |
| 7.1 | clean | frozen_frame_only | 0.0052 | 0.0309 | 0.9048 | 0.0622 | 0.8000 | 0.0000 |
| 7.1 | clean | frozen_temporal | 0.0053 | 0.0313 | 0.9048 | 0.0615 | 0.8000 | 0.0000 |
| 7.1 | clean | v2_frame_only | 0.0454 | 0.3625 | 0.0000 | 0.3833 | 0.0000 | 0.2162 |
| 7.1 | clean | v2_temporal | 0.0455 | 0.3581 | 0.0000 | 0.3812 | 0.0000 | 0.2022 |
| 7.1 | clean | reference_frame | 0.0054 | 0.0329 | 0.9048 | 0.0663 | 0.8000 | 0.0000 |
| 7.1 | clean | reference_temporal | 0.0053 | 0.0325 | 0.9048 | 0.0655 | 0.8000 | 0.0000 |
| 7.1 | low | all_empty | 0.0320 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| 7.1 | low | coordinate_prior | 0.0333 | 0.4486 | 0.0000 | 0.4740 | 0.0000 | 0.4433 |
| 7.1 | low | frozen_frame_only | 0.0053 | 0.0325 | 0.9048 | 0.0658 | 0.8000 | 0.0000 |
| 7.1 | low | frozen_temporal | 0.0050 | 0.0307 | 0.9048 | 0.0602 | 0.8000 | 0.0000 |
| 7.1 | low | v2_frame_only | 0.0441 | 0.3719 | 0.0000 | 0.3876 | 0.0000 | 0.2399 |
| 7.1 | low | v2_temporal | 0.0442 | 0.3683 | 0.0000 | 0.3858 | 0.0000 | 0.2266 |
| 7.1 | low | reference_frame | 0.0054 | 0.0329 | 0.9048 | 0.0661 | 0.8000 | 0.0000 |
| 7.1 | low | reference_temporal | 0.0053 | 0.0322 | 0.9048 | 0.0646 | 0.8000 | 0.0000 |
| 7.1 | high | all_empty | 0.0320 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| 7.1 | high | coordinate_prior | 0.0333 | 0.4486 | 0.0000 | 0.4740 | 0.0000 | 0.4433 |
| 7.1 | high | frozen_frame_only | 0.0037 | 0.0212 | 0.9432 | 0.0441 | 0.8811 | 0.0000 |
| 7.1 | high | frozen_temporal | 0.0036 | 0.0221 | 0.9432 | 0.0458 | 0.8839 | 0.0000 |
| 7.1 | high | v2_frame_only | 0.0424 | 0.3852 | 0.0000 | 0.3940 | 0.0000 | 0.2879 |
| 7.1 | high | v2_temporal | 0.0424 | 0.3829 | 0.0000 | 0.3924 | 0.0000 | 0.2781 |
| 7.1 | high | reference_frame | 0.0029 | 0.0164 | 0.9487 | 0.0342 | 0.8925 | 0.0000 |
| 7.1 | high | reference_temporal | 0.0029 | 0.0164 | 0.9487 | 0.0342 | 0.8925 | 0.0000 |
| v2 | clean | all_empty | 0.0320 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| v2 | clean | coordinate_prior | 0.0333 | 0.4486 | 0.0000 | 0.4740 | 0.0000 | 0.4433 |
| v2 | clean | frozen_frame_only | 0.0052 | 0.0309 | 0.9048 | 0.0622 | 0.8000 | 0.0000 |
| v2 | clean | frozen_temporal | 0.0053 | 0.0313 | 0.9048 | 0.0615 | 0.8000 | 0.0000 |
| v2 | clean | v2_frame_only | 0.0454 | 0.3625 | 0.0000 | 0.3833 | 0.0000 | 0.2162 |
| v2 | clean | v2_temporal | 0.0455 | 0.3581 | 0.0000 | 0.3812 | 0.0000 | 0.2022 |
| v2 | clean | reference_frame | 0.0054 | 0.0329 | 0.9048 | 0.0663 | 0.8000 | 0.0000 |
| v2 | clean | reference_temporal | 0.0053 | 0.0325 | 0.9048 | 0.0655 | 0.8000 | 0.0000 |
| v2 | low | all_empty | 0.0320 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| v2 | low | coordinate_prior | 0.0333 | 0.4486 | 0.0000 | 0.4740 | 0.0000 | 0.4433 |
| v2 | low | frozen_frame_only | 0.0052 | 0.0326 | 0.9048 | 0.0658 | 0.8000 | 0.0000 |
| v2 | low | frozen_temporal | 0.0050 | 0.0311 | 0.9028 | 0.0606 | 0.8000 | 0.0000 |
| v2 | low | v2_frame_only | 0.0441 | 0.3723 | 0.0000 | 0.3877 | 0.0000 | 0.2402 |
| v2 | low | v2_temporal | 0.0442 | 0.3688 | 0.0000 | 0.3858 | 0.0000 | 0.2270 |
| v2 | low | reference_frame | 0.0054 | 0.0329 | 0.9048 | 0.0663 | 0.8000 | 0.0000 |
| v2 | low | reference_temporal | 0.0053 | 0.0325 | 0.9048 | 0.0655 | 0.8000 | 0.0000 |
| v2 | high | all_empty | 0.0320 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | 0.5000 |
| v2 | high | coordinate_prior | 0.0333 | 0.4486 | 0.0000 | 0.4740 | 0.0000 | 0.4433 |
| v2 | high | frozen_frame_only | 0.0062 | 0.0509 | 0.8689 | 0.0741 | 0.7902 | 0.0001 |
| v2 | high | frozen_temporal | 0.0066 | 0.0662 | 0.8176 | 0.0831 | 0.7807 | 0.0003 |
| v2 | high | v2_frame_only | 0.0424 | 0.3859 | 0.0000 | 0.3939 | 0.0000 | 0.2904 |
| v2 | high | v2_temporal | 0.0424 | 0.3838 | 0.0000 | 0.3923 | 0.0000 | 0.2808 |
| v2 | high | reference_frame | 0.0054 | 0.0329 | 0.9048 | 0.0663 | 0.8000 | 0.0000 |
| v2 | high | reference_temporal | 0.0053 | 0.0325 | 0.9048 | 0.0655 | 0.8000 | 0.0000 |

## Means by renderer and condition (fully hidden)

| renderer | condition | predictor | unseen_brier | unseen_balanced_brier | unseen_recall | deep_balanced_brier | deep_recall | visible_balanced_brier |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 7.1 | clean | all_empty | 0.1190 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| 7.1 | clean | coordinate_prior | 0.1150 | 0.4752 | 0.0000 | 0.4770 | 0.0000 | n/a |
| 7.1 | clean | frozen_frame_only | 0.0935 | 0.3239 | 0.0000 | 0.3104 | 0.0000 | n/a |
| 7.1 | clean | frozen_temporal | 0.0937 | 0.3239 | 0.0000 | 0.3060 | 0.0000 | n/a |
| 7.1 | clean | v2_frame_only | 0.1103 | 0.3752 | 0.0000 | 0.3769 | 0.0000 | n/a |
| 7.1 | clean | v2_temporal | 0.1100 | 0.3752 | 0.0000 | 0.3770 | 0.0000 | n/a |
| 7.1 | clean | reference_frame | 0.0967 | 0.3449 | 0.0000 | 0.3316 | 0.0000 | n/a |
| 7.1 | clean | reference_temporal | 0.0961 | 0.3414 | 0.0000 | 0.3274 | 0.0000 | n/a |
| 7.1 | low | all_empty | 0.1190 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| 7.1 | low | coordinate_prior | 0.1150 | 0.4752 | 0.0000 | 0.4770 | 0.0000 | n/a |
| 7.1 | low | frozen_frame_only | 0.0945 | 0.3411 | 0.0000 | 0.3286 | 0.0000 | n/a |
| 7.1 | low | frozen_temporal | 0.0891 | 0.3179 | 0.0000 | 0.2996 | 0.0000 | n/a |
| 7.1 | low | v2_frame_only | 0.1098 | 0.3790 | 0.0000 | 0.3808 | 0.0000 | n/a |
| 7.1 | low | v2_temporal | 0.1095 | 0.3790 | 0.0000 | 0.3808 | 0.0000 | n/a |
| 7.1 | low | reference_frame | 0.0974 | 0.3450 | 0.0000 | 0.3304 | 0.0000 | n/a |
| 7.1 | low | reference_temporal | 0.0962 | 0.3385 | 0.0000 | 0.3228 | 0.0000 | n/a |
| 7.1 | high | all_empty | 0.1190 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| 7.1 | high | coordinate_prior | 0.1150 | 0.4752 | 0.0000 | 0.4770 | 0.0000 | n/a |
| 7.1 | high | frozen_frame_only | 0.0661 | 0.2221 | 0.4039 | 0.2204 | 0.4053 | n/a |
| 7.1 | high | frozen_temporal | 0.0640 | 0.2265 | 0.4198 | 0.2249 | 0.4265 | n/a |
| 7.1 | high | v2_frame_only | 0.1093 | 0.3843 | 0.0000 | 0.3864 | 0.0000 | n/a |
| 7.1 | high | v2_temporal | 0.1090 | 0.3843 | 0.0000 | 0.3864 | 0.0000 | n/a |
| 7.1 | high | reference_frame | 0.0519 | 0.1724 | 0.4614 | 0.1712 | 0.4625 | n/a |
| 7.1 | high | reference_temporal | 0.0518 | 0.1723 | 0.4614 | 0.1711 | 0.4625 | n/a |
| v2 | clean | all_empty | 0.1190 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| v2 | clean | coordinate_prior | 0.1150 | 0.4752 | 0.0000 | 0.4770 | 0.0000 | n/a |
| v2 | clean | frozen_frame_only | 0.0935 | 0.3239 | 0.0000 | 0.3104 | 0.0000 | n/a |
| v2 | clean | frozen_temporal | 0.0937 | 0.3239 | 0.0000 | 0.3060 | 0.0000 | n/a |
| v2 | clean | v2_frame_only | 0.1103 | 0.3752 | 0.0000 | 0.3769 | 0.0000 | n/a |
| v2 | clean | v2_temporal | 0.1100 | 0.3752 | 0.0000 | 0.3770 | 0.0000 | n/a |
| v2 | clean | reference_frame | 0.0967 | 0.3449 | 0.0000 | 0.3316 | 0.0000 | n/a |
| v2 | clean | reference_temporal | 0.0961 | 0.3414 | 0.0000 | 0.3274 | 0.0000 | n/a |
| v2 | low | all_empty | 0.1190 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| v2 | low | coordinate_prior | 0.1150 | 0.4752 | 0.0000 | 0.4770 | 0.0000 | n/a |
| v2 | low | frozen_frame_only | 0.0944 | 0.3410 | 0.0000 | 0.3286 | 0.0000 | n/a |
| v2 | low | frozen_temporal | 0.0895 | 0.3198 | 0.0000 | 0.3018 | 0.0000 | n/a |
| v2 | low | v2_frame_only | 0.1098 | 0.3790 | 0.0000 | 0.3808 | 0.0000 | n/a |
| v2 | low | v2_temporal | 0.1095 | 0.3790 | 0.0000 | 0.3808 | 0.0000 | n/a |
| v2 | low | reference_frame | 0.0967 | 0.3449 | 0.0000 | 0.3316 | 0.0000 | n/a |
| v2 | low | reference_temporal | 0.0961 | 0.3414 | 0.0000 | 0.3274 | 0.0000 | n/a |
| v2 | high | all_empty | 0.1190 | 0.5000 | 0.0000 | 0.5000 | 0.0000 | n/a |
| v2 | high | coordinate_prior | 0.1150 | 0.4752 | 0.0000 | 0.4770 | 0.0000 | n/a |
| v2 | high | frozen_frame_only | 0.1045 | 0.3676 | 0.0000 | 0.3510 | 0.0000 | n/a |
| v2 | high | frozen_temporal | 0.1065 | 0.3884 | 0.0000 | 0.3765 | 0.0000 | n/a |
| v2 | high | v2_frame_only | 0.1093 | 0.3843 | 0.0000 | 0.3862 | 0.0000 | n/a |
| v2 | high | v2_temporal | 0.1090 | 0.3843 | 0.0000 | 0.3862 | 0.0000 | n/a |
| v2 | high | reference_frame | 0.0967 | 0.3449 | 0.0000 | 0.3316 | 0.0000 | n/a |
| v2 | high | reference_temporal | 0.0961 | 0.3414 | 0.0000 | 0.3274 | 0.0000 | n/a |

## Per network seed: high − clean, unseen balanced Brier (all frames)

| network | seed | 7.1 renderer | v2 renderer |
|---|---|---:|---:|
| frozen_frame_only | 72011 | -0.0098 | 0.0199 |
| frozen_temporal | 72011 | -0.0092 | 0.0349 |
| v2_frame_only | 72011 | 0.0228 | 0.0235 |
| v2_temporal | 72011 | 0.0248 | 0.0257 |

Scenes with at least one fully hidden frame: 1.
Device: mps. Protected files verified unchanged: 0.
