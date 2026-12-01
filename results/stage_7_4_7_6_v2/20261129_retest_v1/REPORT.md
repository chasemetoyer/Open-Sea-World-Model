# Stage 7.4/7.6-v2 executed report — turbidity re-test of forecasting and discovery

Generated from `raw_forecasting.npz` and `raw_discovery.npz` by the runner. Interpretation: `research/stage_7_4_7_6_v2/README.md`.
Forecasting: 150 paired scenes × 2 familiar shapes × 3 conditions × 2 renderers, seed 774300. Discovery: 264 scenes × 7 families × 2 shapes × 3 conditions × 2 renderers, seed 776300. Learned rows average 3 model seed(s) per group. Reference and family-oracle rows are privileged and matched to the renderer.

## Verdicts (frozen decision rules, applied mechanically)

- **R_F1_turbidity_degrades_forecasts_in_v2**: supported
- **R_FA_stage_7_4_result_was_leakage**: supported
- **stage_7_4_claim**: overturned (turbidity degrades forecasts once leakage is removed)
- **R_D1_turbidity_hurts_unfamiliar_reconstruction_in_v2**: null
- **R_DA_stage_7_6_benefit_was_leakage**: supported
- **stage_7_6_claim**: not upheld (no detectable benefit, or cost, without leakage)
- **ideal_observer_forecasting**: turbidity_costs_information
- **ideal_observer_discovery**: turbidity_costs_information
- **v2_interval_excludes_original_estimate**: {'F1_forecaster_brier': True, 'F1_cvae_energy': True, 'D1_polygons_unseen': True, 'D1_polygons_deep': True}

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

Positive = high turbidity worse for error metrics (lower is better); for IoU and coverage (higher is better) positive = high turbidity better.

| id | role | type | predictor | family | renderer | metric | lower is better | first − second | result | scenes |
|---|---|---|---|---|---|---|---|---|---|---:|
| F1_forecaster_brier | primary | condition | v2_temporal_forecaster | familiar | v2 | future_brier | yes | high − clean | +0.00024 [+0.00002, +0.00041] | 150 |
| F1_cvae_energy | primary | condition | v2_trajectory_cvae | familiar | v2 | energy_score | yes | high − clean | +0.00210 [+0.00152, +0.00277] | 150 |
| F1_forecaster_nll | co-reported (strictly proper score) | condition | v2_temporal_forecaster | familiar | v2 | future_nll | yes | high − clean | +8.76199 [-7.36677, +20.09778] | 150 |
| F1_forecaster_balanced | secondary | condition | v2_temporal_forecaster | familiar | v2 | future_balanced_brier | yes | high − clean | +0.00259 [+0.00140, +0.00369] | 150 |
| F1_forecaster_iou | secondary (higher is better) | condition | v2_temporal_forecaster | familiar | v2 | future_iou | no | high − clean | -0.00908 [-0.01143, -0.00681] | 150 |
| F1_cvae_coverage | secondary (higher is better) | condition | v2_trajectory_cvae | familiar | v2 | coverage_all_iou90 | no | high − clean | -0.01500 [-0.03056, -0.00083] | 150 |
| F1_cvae_brier | secondary (marginal = mean decoder probability over the K samples, as Stage 7.4) | condition | v2_trajectory_cvae | familiar | v2 | future_brier | yes | high − clean | +0.00025 [+0.00014, +0.00039] | 150 |
| F1_frame_brier | secondary | condition | v2_frame_only_forecaster | familiar | v2 | future_brier | yes | high − clean | +0.00012 [+0.00002, +0.00022] | 150 |
| F1_forecaster_high_minus_low | secondary (noise SD held at 0.025) | condition | v2_temporal_forecaster | familiar | v2 | future_brier | yes | high − low | +0.00031 [+0.00014, +0.00045] | 150 |
| F1_cvae_high_minus_low | secondary (noise SD held at 0.025) | condition | v2_trajectory_cvae | familiar | v2 | energy_score | yes | high − low | +0.00221 [+0.00170, +0.00280] | 150 |
| F2_reference_brier | ideal-observer check (proper score) | condition | reference | familiar | v2 | future_brier | yes | high − clean | +0.00001 [+0.00000, +0.00005] | 150 |
| F2_reference_energy | descriptive | condition | reference | familiar | v2 | energy_score | yes | high − clean | +0.00010 [-0.00000, +0.00040] | 150 |
| F3_frozen_forecaster_brier | secondary (confounded: trained on 7.1 images) | condition | frozen_temporal_forecaster | familiar | v2 | future_brier | yes | high − clean | +0.00147 [+0.00110, +0.00183] | 150 |
| F3_frozen_cvae_energy | secondary (confounded: trained on 7.1 images) | condition | frozen_trajectory_cvae | familiar | v2 | energy_score | yes | high − clean | +0.00858 [+0.00702, +0.01021] | 150 |
| FA_replication_forecaster_brier | artifact rule | condition | frozen_temporal_forecaster | familiar | 7.1 | future_brier | yes | high − clean | -0.00062 [-0.00120, -0.00014] | 150 |
| FA_replication_cvae_energy | secondary | condition | frozen_trajectory_cvae | familiar | 7.1 | energy_score | yes | high − clean | -0.00167 [-0.00348, -0.00013] | 150 |
| FA_interaction_reference_brier | artifact rule | interaction | reference | familiar | both | future_brier | yes | high − clean | +0.00105 [+0.00040, +0.00187] | 150 |
| FA_interaction_reference_energy | secondary | interaction | reference | familiar | both | energy_score | yes | high − clean | +0.00376 [+0.00153, +0.00651] | 150 |
| FA_interaction_frozen_forecaster_brier | secondary (confounded by the occluder halo) | interaction | frozen_temporal_forecaster | familiar | both | future_brier | yes | high − clean | +0.00209 [+0.00158, +0.00266] | 150 |
| FA_world_forecaster_brier | secondary (each model in its own world) | world | v2_temporal_forecaster (v2) vs frozen_temporal_forecaster (7.1) | familiar | both | future_brier | yes | high − clean | +0.00087 [+0.00047, +0.00134] | 150 |
| FA_world_cvae_energy | secondary (each model in its own world) | world | v2_trajectory_cvae (v2) vs frozen_trajectory_cvae (7.1) | familiar | both | energy_score | yes | high − clean | +0.00377 [+0.00231, +0.00546] | 150 |
| D1_polygons_unseen | primary | condition | v2_temporal | polygons | v2 | unseen_balanced_brier | yes | high − clean | +0.00202 [-0.00001, +0.00432] | 169 |
| D1_polygons_deep | primary | condition | v2_temporal | polygons | v2 | deep_balanced_brier | yes | high − clean | -0.00012 [-0.00424, +0.00441] | 98 |
| D1_polygons_unseen_plain | co-reported (proper score) | condition | v2_temporal | polygons | v2 | unseen_brier | yes | high − clean | +0.00051 [+0.00027, +0.00076] | 264 |
| D1_familiar_unseen | secondary | condition | v2_temporal | familiar | v2 | unseen_balanced_brier | yes | high − clean | +0.00147 [+0.00079, +0.00229] | 182 |
| D1_scale_10_unseen | secondary | condition | v2_temporal | scale_10 | v2 | unseen_balanced_brier | yes | high − clean | +0.00249 [+0.00119, +0.00404] | 154 |
| D1_scale_20_unseen | secondary | condition | v2_temporal | scale_20 | v2 | unseen_balanced_brier | yes | high − clean | +0.00179 [+0.00120, +0.00243] | 197 |
| D1_geometry_unseen | secondary | condition | v2_temporal | geometry | v2 | unseen_balanced_brier | yes | high − clean | +0.00470 [+0.00232, +0.00727] | 175 |
| D1_motion_unseen | secondary | condition | v2_temporal | motion | v2 | unseen_balanced_brier | yes | high − clean | +0.00128 [+0.00039, +0.00227] | 184 |
| D1_combined_unseen | secondary | condition | v2_temporal | combined | v2 | unseen_balanced_brier | yes | high − clean | +0.00375 [+0.00158, +0.00584] | 177 |
| D1_shifted_pooled_unseen | secondary (mean over the six unfamiliar families) | condition | v2_temporal | shifted_pooled | v2 | unseen_balanced_brier | yes | high − clean | +0.00226 [+0.00143, +0.00312] | 220 |
| D1_frame_polygons_unseen | secondary | condition | v2_frame_only | polygons | v2 | unseen_balanced_brier | yes | high − clean | +0.00441 [+0.00332, +0.00556] | 169 |
| D1_forecaster_polygons | secondary (Stage 7.6 forecasting metric) | condition | v2_temporal_forecaster | polygons | v2 | forecast_future_balanced_brier | yes | high − clean | -0.00089 [-0.00232, +0.00068] | 264 |
| D1_forecaster_motion | secondary (unfamiliar motion) | condition | v2_temporal_forecaster | motion | v2 | forecast_future_balanced_brier | yes | high − clean | +0.00002 [-0.00065, +0.00073] | 264 |
| D1_forecaster_polygons_plain | co-reported (proper score) | condition | v2_temporal_forecaster | polygons | v2 | forecast_future_brier | yes | high − clean | +0.00024 [+0.00013, +0.00034] | 264 |
| D1_polygons_visible | descriptive (mechanism: visible evidence) | condition | v2_temporal | polygons | v2 | visible_balanced_brier | yes | high − clean | +0.02267 [+0.01767, +0.02910] | 259 |
| D2_oracle_polygons_unseen_plain | ideal-observer check (proper score) | condition | family_oracle | polygons | v2 | unseen_brier | yes | high − clean | +0.00018 [+0.00008, +0.00029] | 264 |
| D2_oracle_polygons_unseen | descriptive | condition | family_oracle | polygons | v2 | unseen_balanced_brier | yes | high − clean | +0.00277 [+0.00149, +0.00439] | 169 |
| D3_frozen_polygons_unseen | secondary (confounded: trained on 7.1 images) | condition | frozen_temporal | polygons | v2 | unseen_balanced_brier | yes | high − clean | +0.01395 [+0.00916, +0.01967] | 169 |
| DA_replication_frozen_polygons_unseen | artifact rule | condition | frozen_temporal | polygons | 7.1 | unseen_balanced_brier | yes | high − clean | -0.01201 [-0.01900, -0.00593] | 169 |
| DA_replication_frozen_shifted_pooled | secondary | condition | frozen_temporal | shifted_pooled | 7.1 | unseen_balanced_brier | yes | high − clean | -0.01067 [-0.01304, -0.00844] | 220 |
| DA_interaction_oracle_polygons_unseen | artifact rule | interaction | family_oracle | polygons | both | unseen_balanced_brier | yes | high − clean | +0.01711 [+0.00991, +0.02597] | 169 |
| DA_interaction_oracle_polygons_unseen_plain | co-reported (proper score) | interaction | family_oracle | polygons | both | unseen_brier | yes | high − clean | +0.00112 [+0.00063, +0.00167] | 264 |
| DA_interaction_frozen_polygons_unseen | secondary (confounded by the occluder halo) | interaction | frozen_temporal | polygons | both | unseen_balanced_brier | yes | high − clean | +0.02596 [+0.01960, +0.03343] | 169 |
| DA_world_polygons_unseen | secondary (each network in its own world) | world | v2_temporal (v2) vs frozen_temporal (7.1) | polygons | both | unseen_balanced_brier | yes | high − clean | +0.01403 [+0.00786, +0.02108] | 169 |

## Forecasting: means by renderer and condition (familiar shapes)

| renderer | condition | predictor | future_brier | future_balanced_brier | future_iou | energy_score | nearest_error | best_mean_iou | coverage_all_iou90 | consistent_rate | valid_rate | future_nll |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 7.1 | clean | frozen_frame_only_forecaster | 0.02443 | 0.17161 | 0.42424 | n/a | n/a | n/a | n/a | n/a | n/a | 1276.74 |
| 7.1 | clean | frozen_temporal_forecaster | 0.00582 | 0.03667 | 0.85419 | n/a | n/a | n/a | n/a | n/a | n/a | 331.41 |
| 7.1 | clean | v2_frame_only_forecaster | 0.02444 | 0.17243 | 0.42324 | n/a | n/a | n/a | n/a | n/a | n/a | 1276.96 |
| 7.1 | clean | v2_temporal_forecaster | 0.00574 | 0.03653 | 0.85633 | n/a | n/a | n/a | n/a | n/a | n/a | 325.96 |
| 7.1 | clean | frozen_trajectory_cvae | 0.00695 | 0.04444 | 0.83302 | 0.05360 | 0.00532 | 0.89748 | 0.54583 | 0.07207 | 0.37263 | n/a |
| 7.1 | clean | v2_trajectory_cvae | 0.00681 | 0.04475 | 0.83344 | 0.05245 | 0.00516 | 0.90105 | 0.54750 | 0.07483 | 0.37566 | n/a |
| 7.1 | clean | reference | 0.00152 | 0.01238 | 0.96233 | 0.00570 | 0.00092 | 0.98635 | 0.97083 | 1.00000 | 1.00000 | n/a |
| 7.1 | low | frozen_frame_only_forecaster | 0.02417 | 0.17142 | 0.42694 | n/a | n/a | n/a | n/a | n/a | n/a | 1260.25 |
| 7.1 | low | frozen_temporal_forecaster | 0.00557 | 0.03545 | 0.85868 | n/a | n/a | n/a | n/a | n/a | n/a | 313.24 |
| 7.1 | low | v2_frame_only_forecaster | 0.02439 | 0.17377 | 0.42274 | n/a | n/a | n/a | n/a | n/a | n/a | 1272.41 |
| 7.1 | low | v2_temporal_forecaster | 0.00566 | 0.03647 | 0.85737 | n/a | n/a | n/a | n/a | n/a | n/a | 319.90 |
| 7.1 | low | frozen_trajectory_cvae | 0.00679 | 0.04341 | 0.83537 | 0.05288 | 0.00519 | 0.90004 | 0.55083 | 0.06981 | 0.36952 | n/a |
| 7.1 | low | v2_trajectory_cvae | 0.00679 | 0.04452 | 0.83388 | 0.05232 | 0.00514 | 0.90135 | 0.55194 | 0.07185 | 0.36624 | n/a |
| 7.1 | low | reference | 0.00112 | 0.00879 | 0.97143 | 0.00444 | 0.00055 | 0.99152 | 0.97917 | 1.00000 | 1.00000 | n/a |
| 7.1 | high | frozen_frame_only_forecaster | 0.02398 | 0.16844 | 0.42199 | n/a | n/a | n/a | n/a | n/a | n/a | 1241.82 |
| 7.1 | high | frozen_temporal_forecaster | 0.00520 | 0.03250 | 0.86485 | n/a | n/a | n/a | n/a | n/a | n/a | 291.10 |
| 7.1 | high | v2_frame_only_forecaster | 0.02410 | 0.16775 | 0.42247 | n/a | n/a | n/a | n/a | n/a | n/a | 1250.05 |
| 7.1 | high | v2_temporal_forecaster | 0.00577 | 0.03368 | 0.85476 | n/a | n/a | n/a | n/a | n/a | n/a | 324.61 |
| 7.1 | high | frozen_trajectory_cvae | 0.00618 | 0.03881 | 0.84553 | 0.05193 | 0.00483 | 0.90489 | 0.56056 | 0.12538 | 0.43373 | n/a |
| 7.1 | high | v2_trajectory_cvae | 0.00671 | 0.04060 | 0.83354 | 0.05497 | 0.00530 | 0.89732 | 0.50639 | 0.09851 | 0.36163 | n/a |
| 7.1 | high | reference | 0.00048 | 0.00370 | 0.98855 | 0.00203 | 0.00028 | 0.99559 | 0.98833 | 1.00000 | 1.00000 | n/a |
| v2 | clean | frozen_frame_only_forecaster | 0.02443 | 0.17161 | 0.42424 | n/a | n/a | n/a | n/a | n/a | n/a | 1276.74 |
| v2 | clean | frozen_temporal_forecaster | 0.00582 | 0.03667 | 0.85419 | n/a | n/a | n/a | n/a | n/a | n/a | 331.41 |
| v2 | clean | v2_frame_only_forecaster | 0.02444 | 0.17243 | 0.42324 | n/a | n/a | n/a | n/a | n/a | n/a | 1276.96 |
| v2 | clean | v2_temporal_forecaster | 0.00574 | 0.03653 | 0.85633 | n/a | n/a | n/a | n/a | n/a | n/a | 325.96 |
| v2 | clean | frozen_trajectory_cvae | 0.00695 | 0.04444 | 0.83302 | 0.05360 | 0.00532 | 0.89748 | 0.54583 | 0.07207 | 0.37263 | n/a |
| v2 | clean | v2_trajectory_cvae | 0.00681 | 0.04475 | 0.83344 | 0.05245 | 0.00516 | 0.90105 | 0.54750 | 0.07483 | 0.37566 | n/a |
| v2 | clean | reference | 0.00152 | 0.01238 | 0.96233 | 0.00570 | 0.00092 | 0.98635 | 0.97083 | 1.00000 | 1.00000 | n/a |
| v2 | low | frozen_frame_only_forecaster | 0.02438 | 0.17357 | 0.42364 | n/a | n/a | n/a | n/a | n/a | n/a | 1273.01 |
| v2 | low | frozen_temporal_forecaster | 0.00575 | 0.03724 | 0.85530 | n/a | n/a | n/a | n/a | n/a | n/a | 325.93 |
| v2 | low | v2_frame_only_forecaster | 0.02440 | 0.17395 | 0.42269 | n/a | n/a | n/a | n/a | n/a | n/a | 1273.46 |
| v2 | low | v2_temporal_forecaster | 0.00567 | 0.03666 | 0.85723 | n/a | n/a | n/a | n/a | n/a | n/a | 320.74 |
| v2 | low | frozen_trajectory_cvae | 0.00693 | 0.04465 | 0.83279 | 0.05351 | 0.00531 | 0.89756 | 0.54694 | 0.07086 | 0.37383 | n/a |
| v2 | low | v2_trajectory_cvae | 0.00679 | 0.04464 | 0.83383 | 0.05233 | 0.00514 | 0.90130 | 0.55333 | 0.07337 | 0.37028 | n/a |
| v2 | low | reference | 0.00152 | 0.01238 | 0.96233 | 0.00570 | 0.00092 | 0.98635 | 0.97083 | 1.00000 | 1.00000 | n/a |
| v2 | high | frozen_frame_only_forecaster | 0.02461 | 0.17704 | 0.40615 | n/a | n/a | n/a | n/a | n/a | n/a | 1286.07 |
| v2 | high | frozen_temporal_forecaster | 0.00729 | 0.04950 | 0.81975 | n/a | n/a | n/a | n/a | n/a | n/a | 423.43 |
| v2 | high | v2_frame_only_forecaster | 0.02456 | 0.17535 | 0.40858 | n/a | n/a | n/a | n/a | n/a | n/a | 1280.76 |
| v2 | high | v2_temporal_forecaster | 0.00598 | 0.03912 | 0.84726 | n/a | n/a | n/a | n/a | n/a | n/a | 334.72 |
| v2 | high | frozen_trajectory_cvae | 0.00827 | 0.05568 | 0.80067 | 0.06218 | 0.00678 | 0.86877 | 0.41500 | 0.13500 | 0.45181 | n/a |
| v2 | high | v2_trajectory_cvae | 0.00706 | 0.04681 | 0.82566 | 0.05455 | 0.00552 | 0.89342 | 0.53250 | 0.12218 | 0.42936 | n/a |
| v2 | high | reference | 0.00153 | 0.01246 | 0.96188 | 0.00580 | 0.00091 | 0.98645 | 0.97083 | 1.00000 | 1.00000 | n/a |

## Discovery: means by family, renderer and condition

| family | renderer | condition | predictor | unseen_brier | unseen_balanced_brier | deep_balanced_brier | unseen_recall | visible_balanced_brier | forecast_future_balanced_brier |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| familiar | 7.1 | clean | frozen_frame_only | 0.0062 | 0.0303 | 0.0522 | 0.9076 | 0.0000 | n/a |
| familiar | 7.1 | clean | frozen_temporal | 0.0028 | 0.0135 | 0.0194 | 0.9596 | 0.0000 | n/a |
| familiar | 7.1 | clean | v2_frame_only | 0.0062 | 0.0305 | 0.0527 | 0.9082 | 0.0000 | n/a |
| familiar | 7.1 | clean | v2_temporal | 0.0028 | 0.0126 | 0.0198 | 0.9624 | 0.0000 | n/a |
| familiar | 7.1 | clean | family_oracle | 0.0020 | 0.0091 | 0.0148 | 0.9716 | 0.0000 | 0.0055 |
| familiar | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0258 |
| familiar | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0255 |
| familiar | 7.1 | low | frozen_frame_only | 0.0043 | 0.0228 | 0.0387 | 0.9338 | 0.0000 | n/a |
| familiar | 7.1 | low | frozen_temporal | 0.0025 | 0.0117 | 0.0177 | 0.9685 | 0.0000 | n/a |
| familiar | 7.1 | low | v2_frame_only | 0.0061 | 0.0303 | 0.0522 | 0.9084 | 0.0000 | n/a |
| familiar | 7.1 | low | v2_temporal | 0.0026 | 0.0121 | 0.0192 | 0.9643 | 0.0000 | n/a |
| familiar | 7.1 | low | family_oracle | 0.0012 | 0.0064 | 0.0106 | 0.9799 | 0.0000 | 0.0037 |
| familiar | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0251 |
| familiar | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0255 |
| familiar | 7.1 | high | frozen_frame_only | 0.0029 | 0.0150 | 0.0261 | 0.9573 | 0.0017 | n/a |
| familiar | 7.1 | high | frozen_temporal | 0.0019 | 0.0090 | 0.0148 | 0.9788 | 0.0014 | n/a |
| familiar | 7.1 | high | v2_frame_only | 0.0041 | 0.0179 | 0.0314 | 0.9536 | 0.0060 | n/a |
| familiar | 7.1 | high | v2_temporal | 0.0028 | 0.0102 | 0.0175 | 0.9768 | 0.0045 | n/a |
| familiar | 7.1 | high | family_oracle | 0.0008 | 0.0041 | 0.0070 | 0.9883 | 0.0000 | 0.0025 |
| familiar | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0249 |
| familiar | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0253 |
| familiar | v2 | clean | frozen_frame_only | 0.0062 | 0.0303 | 0.0522 | 0.9076 | 0.0000 | n/a |
| familiar | v2 | clean | frozen_temporal | 0.0028 | 0.0135 | 0.0194 | 0.9596 | 0.0000 | n/a |
| familiar | v2 | clean | v2_frame_only | 0.0062 | 0.0305 | 0.0527 | 0.9082 | 0.0000 | n/a |
| familiar | v2 | clean | v2_temporal | 0.0028 | 0.0126 | 0.0198 | 0.9624 | 0.0000 | n/a |
| familiar | v2 | clean | family_oracle | 0.0020 | 0.0091 | 0.0148 | 0.9716 | 0.0000 | 0.0055 |
| familiar | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0258 |
| familiar | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0255 |
| familiar | v2 | low | frozen_frame_only | 0.0063 | 0.0310 | 0.0533 | 0.9085 | 0.0000 | n/a |
| familiar | v2 | low | frozen_temporal | 0.0030 | 0.0141 | 0.0203 | 0.9610 | 0.0000 | n/a |
| familiar | v2 | low | v2_frame_only | 0.0062 | 0.0307 | 0.0529 | 0.9082 | 0.0000 | n/a |
| familiar | v2 | low | v2_temporal | 0.0028 | 0.0127 | 0.0199 | 0.9629 | 0.0000 | n/a |
| familiar | v2 | low | family_oracle | 0.0020 | 0.0091 | 0.0148 | 0.9716 | 0.0000 | 0.0055 |
| familiar | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0268 |
| familiar | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0258 |
| familiar | v2 | high | frozen_frame_only | 0.0076 | 0.0563 | 0.0621 | 0.8433 | 0.0062 | n/a |
| familiar | v2 | high | frozen_temporal | 0.0047 | 0.0577 | 0.0390 | 0.8496 | 0.0072 | n/a |
| familiar | v2 | high | v2_frame_only | 0.0064 | 0.0313 | 0.0537 | 0.9072 | 0.0005 | n/a |
| familiar | v2 | high | v2_temporal | 0.0030 | 0.0141 | 0.0217 | 0.9597 | 0.0010 | n/a |
| familiar | v2 | high | family_oracle | 0.0020 | 0.0091 | 0.0148 | 0.9715 | 0.0000 | 0.0054 |
| familiar | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0404 |
| familiar | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0286 |
| polygons | 7.1 | clean | frozen_frame_only | 0.0296 | 0.1039 | 0.1661 | 0.7907 | 0.0165 | n/a |
| polygons | 7.1 | clean | frozen_temporal | 0.0295 | 0.0824 | 0.1168 | 0.8734 | 0.0140 | n/a |
| polygons | 7.1 | clean | v2_frame_only | 0.0312 | 0.1074 | 0.1705 | 0.7870 | 0.0142 | n/a |
| polygons | 7.1 | clean | v2_temporal | 0.0312 | 0.0842 | 0.1204 | 0.8715 | 0.0158 | n/a |
| polygons | 7.1 | clean | family_oracle | 0.0020 | 0.0303 | 0.0582 | 0.9264 | 0.0000 | 0.0191 |
| polygons | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0521 |
| polygons | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0535 |
| polygons | 7.1 | low | frozen_frame_only | 0.0294 | 0.1047 | 0.1681 | 0.7970 | 0.0217 | n/a |
| polygons | 7.1 | low | frozen_temporal | 0.0291 | 0.0829 | 0.1169 | 0.8753 | 0.0181 | n/a |
| polygons | 7.1 | low | v2_frame_only | 0.0312 | 0.1070 | 0.1690 | 0.7888 | 0.0172 | n/a |
| polygons | 7.1 | low | v2_temporal | 0.0314 | 0.0843 | 0.1206 | 0.8733 | 0.0177 | n/a |
| polygons | 7.1 | low | family_oracle | 0.0017 | 0.0265 | 0.0511 | 0.9336 | 0.0000 | 0.0164 |
| polygons | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0530 |
| polygons | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0546 |
| polygons | 7.1 | high | frozen_frame_only | 0.0297 | 0.0854 | 0.1314 | 0.8638 | 0.0425 | n/a |
| polygons | 7.1 | high | frozen_temporal | 0.0284 | 0.0704 | 0.0958 | 0.9143 | 0.0375 | n/a |
| polygons | 7.1 | high | v2_frame_only | 0.0347 | 0.0887 | 0.1348 | 0.8673 | 0.0394 | n/a |
| polygons | 7.1 | high | v2_temporal | 0.0334 | 0.0692 | 0.0951 | 0.9272 | 0.0328 | n/a |
| polygons | 7.1 | high | family_oracle | 0.0010 | 0.0159 | 0.0304 | 0.9584 | 0.0010 | 0.0088 |
| polygons | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0428 |
| polygons | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0437 |
| polygons | v2 | clean | frozen_frame_only | 0.0296 | 0.1039 | 0.1661 | 0.7907 | 0.0165 | n/a |
| polygons | v2 | clean | frozen_temporal | 0.0295 | 0.0824 | 0.1168 | 0.8734 | 0.0140 | n/a |
| polygons | v2 | clean | v2_frame_only | 0.0312 | 0.1074 | 0.1705 | 0.7870 | 0.0142 | n/a |
| polygons | v2 | clean | v2_temporal | 0.0312 | 0.0842 | 0.1204 | 0.8715 | 0.0158 | n/a |
| polygons | v2 | clean | family_oracle | 0.0020 | 0.0303 | 0.0582 | 0.9264 | 0.0000 | 0.0191 |
| polygons | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0521 |
| polygons | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0535 |
| polygons | v2 | low | frozen_frame_only | 0.0294 | 0.1067 | 0.1714 | 0.7902 | 0.0223 | n/a |
| polygons | v2 | low | frozen_temporal | 0.0291 | 0.0843 | 0.1182 | 0.8722 | 0.0187 | n/a |
| polygons | v2 | low | v2_frame_only | 0.0312 | 0.1076 | 0.1698 | 0.7866 | 0.0174 | n/a |
| polygons | v2 | low | v2_temporal | 0.0314 | 0.0850 | 0.1214 | 0.8713 | 0.0179 | n/a |
| polygons | v2 | low | family_oracle | 0.0020 | 0.0303 | 0.0582 | 0.9264 | 0.0000 | 0.0191 |
| polygons | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0534 |
| polygons | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0549 |
| polygons | v2 | high | frozen_frame_only | 0.0279 | 0.1189 | 0.1737 | 0.7506 | 0.0488 | n/a |
| polygons | v2 | high | frozen_temporal | 0.0266 | 0.0964 | 0.1173 | 0.8353 | 0.0486 | n/a |
| polygons | v2 | high | v2_frame_only | 0.0316 | 0.1118 | 0.1768 | 0.7734 | 0.0445 | n/a |
| polygons | v2 | high | v2_temporal | 0.0317 | 0.0863 | 0.1203 | 0.8658 | 0.0384 | n/a |
| polygons | v2 | high | family_oracle | 0.0021 | 0.0330 | 0.0647 | 0.9167 | 0.0042 | 0.0204 |
| polygons | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0543 |
| polygons | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0526 |
| scale_10 | 7.1 | clean | frozen_frame_only | 0.0248 | 0.0964 | 0.1683 | 0.7857 | 0.0022 | n/a |
| scale_10 | 7.1 | clean | frozen_temporal | 0.0230 | 0.0580 | 0.0868 | 0.9060 | 0.0011 | n/a |
| scale_10 | 7.1 | clean | v2_frame_only | 0.0258 | 0.0983 | 0.1704 | 0.7860 | 0.0023 | n/a |
| scale_10 | 7.1 | clean | v2_temporal | 0.0240 | 0.0596 | 0.0876 | 0.9049 | 0.0013 | n/a |
| scale_10 | 7.1 | clean | family_oracle | 0.0025 | 0.0340 | 0.0620 | 0.9159 | 0.0000 | 0.0184 |
| scale_10 | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0384 |
| scale_10 | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0382 |
| scale_10 | 7.1 | low | frozen_frame_only | 0.0243 | 0.0891 | 0.1525 | 0.8162 | 0.0023 | n/a |
| scale_10 | 7.1 | low | frozen_temporal | 0.0226 | 0.0549 | 0.0816 | 0.9218 | 0.0013 | n/a |
| scale_10 | 7.1 | low | v2_frame_only | 0.0257 | 0.0981 | 0.1690 | 0.7860 | 0.0026 | n/a |
| scale_10 | 7.1 | low | v2_temporal | 0.0240 | 0.0594 | 0.0873 | 0.9068 | 0.0016 | n/a |
| scale_10 | 7.1 | low | family_oracle | 0.0021 | 0.0278 | 0.0505 | 0.9292 | 0.0000 | 0.0152 |
| scale_10 | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0378 |
| scale_10 | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0391 |
| scale_10 | 7.1 | high | frozen_frame_only | 0.0247 | 0.0687 | 0.1113 | 0.8900 | 0.0096 | n/a |
| scale_10 | 7.1 | high | frozen_temporal | 0.0225 | 0.0478 | 0.0701 | 0.9528 | 0.0061 | n/a |
| scale_10 | 7.1 | high | v2_frame_only | 0.0286 | 0.0728 | 0.1146 | 0.8917 | 0.0153 | n/a |
| scale_10 | 7.1 | high | v2_temporal | 0.0266 | 0.0514 | 0.0716 | 0.9520 | 0.0102 | n/a |
| scale_10 | 7.1 | high | family_oracle | 0.0011 | 0.0166 | 0.0295 | 0.9576 | 0.0002 | 0.0090 |
| scale_10 | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0332 |
| scale_10 | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0352 |
| scale_10 | v2 | clean | frozen_frame_only | 0.0248 | 0.0964 | 0.1683 | 0.7857 | 0.0022 | n/a |
| scale_10 | v2 | clean | frozen_temporal | 0.0230 | 0.0580 | 0.0868 | 0.9060 | 0.0011 | n/a |
| scale_10 | v2 | clean | v2_frame_only | 0.0258 | 0.0983 | 0.1704 | 0.7860 | 0.0023 | n/a |
| scale_10 | v2 | clean | v2_temporal | 0.0240 | 0.0596 | 0.0876 | 0.9049 | 0.0013 | n/a |
| scale_10 | v2 | clean | family_oracle | 0.0025 | 0.0340 | 0.0620 | 0.9159 | 0.0000 | 0.0184 |
| scale_10 | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0384 |
| scale_10 | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0382 |
| scale_10 | v2 | low | frozen_frame_only | 0.0247 | 0.0985 | 0.1722 | 0.7880 | 0.0024 | n/a |
| scale_10 | v2 | low | frozen_temporal | 0.0226 | 0.0579 | 0.0858 | 0.9105 | 0.0013 | n/a |
| scale_10 | v2 | low | v2_frame_only | 0.0257 | 0.0983 | 0.1696 | 0.7860 | 0.0026 | n/a |
| scale_10 | v2 | low | v2_temporal | 0.0240 | 0.0597 | 0.0877 | 0.9062 | 0.0015 | n/a |
| scale_10 | v2 | low | family_oracle | 0.0025 | 0.0340 | 0.0620 | 0.9159 | 0.0000 | 0.0184 |
| scale_10 | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0391 |
| scale_10 | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0391 |
| scale_10 | v2 | high | frozen_frame_only | 0.0241 | 0.0993 | 0.1660 | 0.7821 | 0.0154 | n/a |
| scale_10 | v2 | high | frozen_temporal | 0.0214 | 0.0648 | 0.0893 | 0.8958 | 0.0146 | n/a |
| scale_10 | v2 | high | v2_frame_only | 0.0267 | 0.0998 | 0.1710 | 0.7851 | 0.0081 | n/a |
| scale_10 | v2 | high | v2_temporal | 0.0251 | 0.0621 | 0.0898 | 0.9044 | 0.0056 | n/a |
| scale_10 | v2 | high | family_oracle | 0.0025 | 0.0341 | 0.0623 | 0.9158 | 0.0000 | 0.0184 |
| scale_10 | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0399 |
| scale_10 | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0392 |
| scale_20 | 7.1 | clean | frozen_frame_only | 0.0419 | 0.3592 | 0.3848 | 0.2646 | 0.0449 | n/a |
| scale_20 | 7.1 | clean | frozen_temporal | 0.0389 | 0.3475 | 0.3718 | 0.2952 | 0.0332 | n/a |
| scale_20 | 7.1 | clean | v2_frame_only | 0.0422 | 0.3604 | 0.3856 | 0.2632 | 0.0296 | n/a |
| scale_20 | 7.1 | clean | v2_temporal | 0.0396 | 0.3504 | 0.3743 | 0.2902 | 0.0221 | n/a |
| scale_20 | 7.1 | clean | family_oracle | 0.0006 | 0.0015 | 0.0025 | 0.9939 | 0.0000 | 0.0012 |
| scale_20 | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1089 |
| scale_20 | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1111 |
| scale_20 | 7.1 | low | frozen_frame_only | 0.0414 | 0.3575 | 0.3833 | 0.2697 | 0.0453 | n/a |
| scale_20 | 7.1 | low | frozen_temporal | 0.0389 | 0.3469 | 0.3723 | 0.2973 | 0.0326 | n/a |
| scale_20 | 7.1 | low | v2_frame_only | 0.0422 | 0.3606 | 0.3857 | 0.2631 | 0.0314 | n/a |
| scale_20 | 7.1 | low | v2_temporal | 0.0395 | 0.3499 | 0.3738 | 0.2913 | 0.0231 | n/a |
| scale_20 | 7.1 | low | family_oracle | 0.0006 | 0.0014 | 0.0023 | 0.9940 | 0.0000 | 0.0008 |
| scale_20 | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1083 |
| scale_20 | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1106 |
| scale_20 | 7.1 | high | frozen_frame_only | 0.0399 | 0.3500 | 0.3793 | 0.2888 | 0.0653 | n/a |
| scale_20 | 7.1 | high | frozen_temporal | 0.0382 | 0.3420 | 0.3724 | 0.3082 | 0.0487 | n/a |
| scale_20 | 7.1 | high | v2_frame_only | 0.0400 | 0.3504 | 0.3741 | 0.2888 | 0.0630 | n/a |
| scale_20 | 7.1 | high | v2_temporal | 0.0383 | 0.3421 | 0.3669 | 0.3087 | 0.0485 | n/a |
| scale_20 | 7.1 | high | family_oracle | 0.0001 | 0.0002 | 0.0006 | 0.9995 | 0.0000 | 0.0000 |
| scale_20 | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1114 |
| scale_20 | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1119 |
| scale_20 | v2 | clean | frozen_frame_only | 0.0419 | 0.3592 | 0.3848 | 0.2646 | 0.0449 | n/a |
| scale_20 | v2 | clean | frozen_temporal | 0.0389 | 0.3475 | 0.3718 | 0.2952 | 0.0332 | n/a |
| scale_20 | v2 | clean | v2_frame_only | 0.0422 | 0.3604 | 0.3856 | 0.2632 | 0.0296 | n/a |
| scale_20 | v2 | clean | v2_temporal | 0.0396 | 0.3504 | 0.3743 | 0.2902 | 0.0221 | n/a |
| scale_20 | v2 | clean | family_oracle | 0.0006 | 0.0015 | 0.0025 | 0.9939 | 0.0000 | 0.0012 |
| scale_20 | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1089 |
| scale_20 | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1111 |
| scale_20 | v2 | low | frozen_frame_only | 0.0420 | 0.3599 | 0.3851 | 0.2639 | 0.0453 | n/a |
| scale_20 | v2 | low | frozen_temporal | 0.0392 | 0.3482 | 0.3725 | 0.2947 | 0.0330 | n/a |
| scale_20 | v2 | low | v2_frame_only | 0.0423 | 0.3612 | 0.3860 | 0.2621 | 0.0317 | n/a |
| scale_20 | v2 | low | v2_temporal | 0.0397 | 0.3506 | 0.3741 | 0.2901 | 0.0234 | n/a |
| scale_20 | v2 | low | family_oracle | 0.0006 | 0.0015 | 0.0025 | 0.9939 | 0.0000 | 0.0012 |
| scale_20 | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1094 |
| scale_20 | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1110 |
| scale_20 | v2 | high | frozen_frame_only | 0.0442 | 0.3692 | 0.3882 | 0.2455 | 0.0669 | n/a |
| scale_20 | v2 | high | frozen_temporal | 0.0417 | 0.3607 | 0.3793 | 0.2689 | 0.0524 | n/a |
| scale_20 | v2 | high | v2_frame_only | 0.0431 | 0.3632 | 0.3868 | 0.2576 | 0.0595 | n/a |
| scale_20 | v2 | high | v2_temporal | 0.0403 | 0.3522 | 0.3750 | 0.2866 | 0.0475 | n/a |
| scale_20 | v2 | high | family_oracle | 0.0007 | 0.0019 | 0.0031 | 0.9937 | 0.0000 | 0.0012 |
| scale_20 | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1265 |
| scale_20 | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1188 |
| geometry | 7.1 | clean | frozen_frame_only | 0.0494 | 0.1463 | 0.2794 | 0.7338 | 0.0271 | n/a |
| geometry | 7.1 | clean | frozen_temporal | 0.0527 | 0.1296 | 0.2421 | 0.8087 | 0.0162 | n/a |
| geometry | 7.1 | clean | v2_frame_only | 0.0501 | 0.1527 | 0.2682 | 0.7198 | 0.0317 | n/a |
| geometry | 7.1 | clean | v2_temporal | 0.0544 | 0.1299 | 0.2286 | 0.8093 | 0.0285 | n/a |
| geometry | 7.1 | clean | family_oracle | 0.0019 | 0.0356 | 0.0684 | 0.9147 | 0.0000 | 0.0215 |
| geometry | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0677 |
| geometry | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0692 |
| geometry | 7.1 | low | frozen_frame_only | 0.0488 | 0.1487 | 0.2871 | 0.7369 | 0.0355 | n/a |
| geometry | 7.1 | low | frozen_temporal | 0.0522 | 0.1302 | 0.2489 | 0.8136 | 0.0245 | n/a |
| geometry | 7.1 | low | v2_frame_only | 0.0505 | 0.1510 | 0.2688 | 0.7261 | 0.0366 | n/a |
| geometry | 7.1 | low | v2_temporal | 0.0548 | 0.1293 | 0.2321 | 0.8135 | 0.0324 | n/a |
| geometry | 7.1 | low | family_oracle | 0.0018 | 0.0341 | 0.0658 | 0.9174 | 0.0000 | 0.0194 |
| geometry | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0681 |
| geometry | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0697 |
| geometry | 7.1 | high | frozen_frame_only | 0.0481 | 0.1306 | 0.2387 | 0.8042 | 0.0644 | n/a |
| geometry | 7.1 | high | frozen_temporal | 0.0496 | 0.1111 | 0.2013 | 0.8710 | 0.0565 | n/a |
| geometry | 7.1 | high | v2_frame_only | 0.0548 | 0.1313 | 0.2388 | 0.8124 | 0.0567 | n/a |
| geometry | 7.1 | high | v2_temporal | 0.0564 | 0.1099 | 0.1971 | 0.8787 | 0.0507 | n/a |
| geometry | 7.1 | high | family_oracle | 0.0013 | 0.0242 | 0.0462 | 0.9401 | 0.0020 | 0.0135 |
| geometry | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0630 |
| geometry | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0626 |
| geometry | v2 | clean | frozen_frame_only | 0.0494 | 0.1463 | 0.2794 | 0.7338 | 0.0271 | n/a |
| geometry | v2 | clean | frozen_temporal | 0.0527 | 0.1296 | 0.2421 | 0.8087 | 0.0162 | n/a |
| geometry | v2 | clean | v2_frame_only | 0.0501 | 0.1527 | 0.2682 | 0.7198 | 0.0317 | n/a |
| geometry | v2 | clean | v2_temporal | 0.0544 | 0.1299 | 0.2286 | 0.8093 | 0.0285 | n/a |
| geometry | v2 | clean | family_oracle | 0.0019 | 0.0356 | 0.0684 | 0.9147 | 0.0000 | 0.0215 |
| geometry | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0677 |
| geometry | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0692 |
| geometry | v2 | low | frozen_frame_only | 0.0486 | 0.1504 | 0.2901 | 0.7314 | 0.0367 | n/a |
| geometry | v2 | low | frozen_temporal | 0.0521 | 0.1322 | 0.2490 | 0.8082 | 0.0258 | n/a |
| geometry | v2 | low | v2_frame_only | 0.0503 | 0.1529 | 0.2703 | 0.7197 | 0.0376 | n/a |
| geometry | v2 | low | v2_temporal | 0.0547 | 0.1311 | 0.2324 | 0.8084 | 0.0337 | n/a |
| geometry | v2 | low | family_oracle | 0.0019 | 0.0356 | 0.0684 | 0.9147 | 0.0000 | 0.0215 |
| geometry | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0684 |
| geometry | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0703 |
| geometry | v2 | high | frozen_frame_only | 0.0424 | 0.1736 | 0.2978 | 0.6595 | 0.0695 | n/a |
| geometry | v2 | high | frozen_temporal | 0.0456 | 0.1524 | 0.2375 | 0.7521 | 0.0668 | n/a |
| geometry | v2 | high | v2_frame_only | 0.0485 | 0.1608 | 0.2838 | 0.6940 | 0.0698 | n/a |
| geometry | v2 | high | v2_temporal | 0.0532 | 0.1346 | 0.2237 | 0.7968 | 0.0643 | n/a |
| geometry | v2 | high | family_oracle | 0.0021 | 0.0407 | 0.0802 | 0.9020 | 0.0062 | 0.0244 |
| geometry | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0749 |
| geometry | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0729 |
| motion | 7.1 | clean | frozen_frame_only | 0.0058 | 0.0281 | 0.0500 | 0.9126 | 0.0000 | n/a |
| motion | 7.1 | clean | frozen_temporal | 0.0050 | 0.0217 | 0.0364 | 0.9459 | 0.0000 | n/a |
| motion | 7.1 | clean | v2_frame_only | 0.0058 | 0.0282 | 0.0505 | 0.9132 | 0.0000 | n/a |
| motion | 7.1 | clean | v2_temporal | 0.0048 | 0.0206 | 0.0354 | 0.9485 | 0.0000 | n/a |
| motion | 7.1 | clean | family_oracle | 0.0021 | 0.0093 | 0.0160 | 0.9735 | 0.0000 | 0.0068 |
| motion | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1240 |
| motion | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1221 |
| motion | 7.1 | low | frozen_frame_only | 0.0042 | 0.0218 | 0.0384 | 0.9355 | 0.0000 | n/a |
| motion | 7.1 | low | frozen_temporal | 0.0046 | 0.0195 | 0.0341 | 0.9554 | 0.0000 | n/a |
| motion | 7.1 | low | v2_frame_only | 0.0057 | 0.0282 | 0.0501 | 0.9134 | 0.0000 | n/a |
| motion | 7.1 | low | v2_temporal | 0.0047 | 0.0199 | 0.0345 | 0.9505 | 0.0000 | n/a |
| motion | 7.1 | low | family_oracle | 0.0013 | 0.0064 | 0.0112 | 0.9810 | 0.0000 | 0.0051 |
| motion | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1236 |
| motion | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1223 |
| motion | 7.1 | high | frozen_frame_only | 0.0031 | 0.0149 | 0.0263 | 0.9555 | 0.0020 | n/a |
| motion | 7.1 | high | frozen_temporal | 0.0037 | 0.0156 | 0.0285 | 0.9657 | 0.0017 | n/a |
| motion | 7.1 | high | v2_frame_only | 0.0042 | 0.0179 | 0.0318 | 0.9524 | 0.0077 | n/a |
| motion | 7.1 | high | v2_temporal | 0.0041 | 0.0148 | 0.0264 | 0.9685 | 0.0058 | n/a |
| motion | 7.1 | high | family_oracle | 0.0009 | 0.0045 | 0.0082 | 0.9860 | 0.0000 | 0.0032 |
| motion | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1203 |
| motion | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1165 |
| motion | v2 | clean | frozen_frame_only | 0.0058 | 0.0281 | 0.0500 | 0.9126 | 0.0000 | n/a |
| motion | v2 | clean | frozen_temporal | 0.0050 | 0.0217 | 0.0364 | 0.9459 | 0.0000 | n/a |
| motion | v2 | clean | v2_frame_only | 0.0058 | 0.0282 | 0.0505 | 0.9132 | 0.0000 | n/a |
| motion | v2 | clean | v2_temporal | 0.0048 | 0.0206 | 0.0354 | 0.9485 | 0.0000 | n/a |
| motion | v2 | clean | family_oracle | 0.0021 | 0.0093 | 0.0160 | 0.9735 | 0.0000 | 0.0068 |
| motion | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1240 |
| motion | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1221 |
| motion | v2 | low | frozen_frame_only | 0.0058 | 0.0286 | 0.0507 | 0.9137 | 0.0000 | n/a |
| motion | v2 | low | frozen_temporal | 0.0051 | 0.0220 | 0.0372 | 0.9478 | 0.0000 | n/a |
| motion | v2 | low | v2_frame_only | 0.0058 | 0.0285 | 0.0507 | 0.9133 | 0.0000 | n/a |
| motion | v2 | low | v2_temporal | 0.0048 | 0.0204 | 0.0353 | 0.9493 | 0.0000 | n/a |
| motion | v2 | low | family_oracle | 0.0021 | 0.0093 | 0.0160 | 0.9735 | 0.0000 | 0.0068 |
| motion | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1249 |
| motion | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1227 |
| motion | v2 | high | frozen_frame_only | 0.0071 | 0.0477 | 0.0609 | 0.8635 | 0.0066 | n/a |
| motion | v2 | high | frozen_temporal | 0.0069 | 0.0596 | 0.0623 | 0.8527 | 0.0079 | n/a |
| motion | v2 | high | v2_frame_only | 0.0059 | 0.0289 | 0.0515 | 0.9122 | 0.0008 | n/a |
| motion | v2 | high | v2_temporal | 0.0051 | 0.0219 | 0.0375 | 0.9459 | 0.0014 | n/a |
| motion | v2 | high | family_oracle | 0.0021 | 0.0093 | 0.0161 | 0.9734 | 0.0000 | 0.0068 |
| motion | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1350 |
| motion | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1221 |
| combined | 7.1 | clean | frozen_frame_only | 0.0532 | 0.1534 | 0.2824 | 0.7108 | 0.0268 | n/a |
| combined | 7.1 | clean | frozen_temporal | 0.0569 | 0.1450 | 0.2708 | 0.7717 | 0.0160 | n/a |
| combined | 7.1 | clean | v2_frame_only | 0.0540 | 0.1604 | 0.2698 | 0.6957 | 0.0317 | n/a |
| combined | 7.1 | clean | v2_temporal | 0.0586 | 0.1446 | 0.2527 | 0.7747 | 0.0283 | n/a |
| combined | 7.1 | clean | family_oracle | 0.0022 | 0.0396 | 0.0749 | 0.9072 | 0.0000 | 0.0249 |
| combined | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1633 |
| combined | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1600 |
| combined | 7.1 | low | frozen_frame_only | 0.0526 | 0.1545 | 0.2871 | 0.7171 | 0.0358 | n/a |
| combined | 7.1 | low | frozen_temporal | 0.0563 | 0.1456 | 0.2766 | 0.7793 | 0.0245 | n/a |
| combined | 7.1 | low | v2_frame_only | 0.0542 | 0.1586 | 0.2688 | 0.7022 | 0.0367 | n/a |
| combined | 7.1 | low | v2_temporal | 0.0589 | 0.1441 | 0.2568 | 0.7788 | 0.0326 | n/a |
| combined | 7.1 | low | family_oracle | 0.0019 | 0.0361 | 0.0688 | 0.9131 | 0.0000 | 0.0217 |
| combined | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1646 |
| combined | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1614 |
| combined | 7.1 | high | frozen_frame_only | 0.0520 | 0.1342 | 0.2369 | 0.7912 | 0.0640 | n/a |
| combined | 7.1 | high | frozen_temporal | 0.0546 | 0.1265 | 0.2247 | 0.8406 | 0.0573 | n/a |
| combined | 7.1 | high | v2_frame_only | 0.0585 | 0.1352 | 0.2421 | 0.7990 | 0.0571 | n/a |
| combined | 7.1 | high | v2_temporal | 0.0612 | 0.1214 | 0.2138 | 0.8552 | 0.0507 | n/a |
| combined | 7.1 | high | family_oracle | 0.0014 | 0.0263 | 0.0498 | 0.9343 | 0.0021 | 0.0165 |
| combined | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1520 |
| combined | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1489 |
| combined | v2 | clean | frozen_frame_only | 0.0532 | 0.1534 | 0.2824 | 0.7108 | 0.0268 | n/a |
| combined | v2 | clean | frozen_temporal | 0.0569 | 0.1450 | 0.2708 | 0.7717 | 0.0160 | n/a |
| combined | v2 | clean | v2_frame_only | 0.0540 | 0.1604 | 0.2698 | 0.6957 | 0.0317 | n/a |
| combined | v2 | clean | v2_temporal | 0.0586 | 0.1446 | 0.2527 | 0.7747 | 0.0283 | n/a |
| combined | v2 | clean | family_oracle | 0.0022 | 0.0396 | 0.0749 | 0.9072 | 0.0000 | 0.0249 |
| combined | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1633 |
| combined | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1600 |
| combined | v2 | low | frozen_frame_only | 0.0524 | 0.1568 | 0.2899 | 0.7095 | 0.0367 | n/a |
| combined | v2 | low | frozen_temporal | 0.0562 | 0.1479 | 0.2774 | 0.7727 | 0.0260 | n/a |
| combined | v2 | low | v2_frame_only | 0.0541 | 0.1609 | 0.2712 | 0.6957 | 0.0378 | n/a |
| combined | v2 | low | v2_temporal | 0.0589 | 0.1462 | 0.2574 | 0.7731 | 0.0340 | n/a |
| combined | v2 | low | family_oracle | 0.0022 | 0.0396 | 0.0749 | 0.9072 | 0.0000 | 0.0249 |
| combined | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1648 |
| combined | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1618 |
| combined | v2 | high | frozen_frame_only | 0.0464 | 0.1831 | 0.2973 | 0.6293 | 0.0699 | n/a |
| combined | v2 | high | frozen_temporal | 0.0499 | 0.1722 | 0.2722 | 0.7075 | 0.0683 | n/a |
| combined | v2 | high | v2_frame_only | 0.0524 | 0.1679 | 0.2767 | 0.6696 | 0.0688 | n/a |
| combined | v2 | high | v2_temporal | 0.0577 | 0.1483 | 0.2413 | 0.7648 | 0.0638 | n/a |
| combined | v2 | high | family_oracle | 0.0025 | 0.0446 | 0.0862 | 0.8913 | 0.0062 | 0.0272 |
| combined | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1626 |
| combined | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1568 |
| shifted_pooled | 7.1 | clean | frozen_frame_only | 0.0341 | 0.1622 | 0.2358 | 0.6788 | 0.0199 | n/a |
| shifted_pooled | 7.1 | clean | frozen_temporal | 0.0343 | 0.1487 | 0.2090 | 0.7328 | 0.0135 | n/a |
| shifted_pooled | 7.1 | clean | v2_frame_only | 0.0348 | 0.1652 | 0.2308 | 0.6741 | 0.0183 | n/a |
| shifted_pooled | 7.1 | clean | v2_temporal | 0.0354 | 0.1493 | 0.2038 | 0.7330 | 0.0160 | n/a |
| shifted_pooled | 7.1 | clean | family_oracle | 0.0019 | 0.0194 | 0.0339 | 0.9524 | 0.0000 | 0.0153 |
| shifted_pooled | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0924 |
| shifted_pooled | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0924 |
| shifted_pooled | 7.1 | low | frozen_frame_only | 0.0335 | 0.1607 | 0.2339 | 0.6889 | 0.0238 | n/a |
| shifted_pooled | 7.1 | low | frozen_temporal | 0.0339 | 0.1480 | 0.2102 | 0.7382 | 0.0171 | n/a |
| shifted_pooled | 7.1 | low | v2_frame_only | 0.0349 | 0.1646 | 0.2305 | 0.6762 | 0.0209 | n/a |
| shifted_pooled | 7.1 | low | v2_temporal | 0.0356 | 0.1489 | 0.2049 | 0.7352 | 0.0180 | n/a |
| shifted_pooled | 7.1 | low | family_oracle | 0.0016 | 0.0171 | 0.0300 | 0.9571 | 0.0000 | 0.0131 |
| shifted_pooled | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0926 |
| shifted_pooled | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0929 |
| shifted_pooled | 7.1 | high | frozen_frame_only | 0.0329 | 0.1475 | 0.2030 | 0.7336 | 0.0420 | n/a |
| shifted_pooled | 7.1 | high | frozen_temporal | 0.0328 | 0.1380 | 0.1864 | 0.7683 | 0.0353 | n/a |
| shifted_pooled | 7.1 | high | v2_frame_only | 0.0368 | 0.1493 | 0.2046 | 0.7363 | 0.0402 | n/a |
| shifted_pooled | 7.1 | high | v2_temporal | 0.0367 | 0.1374 | 0.1826 | 0.7741 | 0.0333 | n/a |
| shifted_pooled | 7.1 | high | family_oracle | 0.0010 | 0.0114 | 0.0198 | 0.9709 | 0.0010 | 0.0085 |
| shifted_pooled | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0871 |
| shifted_pooled | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0865 |
| shifted_pooled | v2 | clean | frozen_frame_only | 0.0341 | 0.1622 | 0.2358 | 0.6788 | 0.0199 | n/a |
| shifted_pooled | v2 | clean | frozen_temporal | 0.0343 | 0.1487 | 0.2090 | 0.7328 | 0.0135 | n/a |
| shifted_pooled | v2 | clean | v2_frame_only | 0.0348 | 0.1652 | 0.2308 | 0.6741 | 0.0183 | n/a |
| shifted_pooled | v2 | clean | v2_temporal | 0.0354 | 0.1493 | 0.2038 | 0.7330 | 0.0160 | n/a |
| shifted_pooled | v2 | clean | family_oracle | 0.0019 | 0.0194 | 0.0339 | 0.9524 | 0.0000 | 0.0153 |
| shifted_pooled | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0924 |
| shifted_pooled | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0924 |
| shifted_pooled | v2 | low | frozen_frame_only | 0.0338 | 0.1642 | 0.2402 | 0.6784 | 0.0244 | n/a |
| shifted_pooled | v2 | low | frozen_temporal | 0.0340 | 0.1499 | 0.2115 | 0.7328 | 0.0178 | n/a |
| shifted_pooled | v2 | low | v2_frame_only | 0.0349 | 0.1656 | 0.2315 | 0.6738 | 0.0213 | n/a |
| shifted_pooled | v2 | low | v2_temporal | 0.0356 | 0.1498 | 0.2054 | 0.7328 | 0.0185 | n/a |
| shifted_pooled | v2 | low | family_oracle | 0.0019 | 0.0194 | 0.0339 | 0.9524 | 0.0000 | 0.0153 |
| shifted_pooled | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0933 |
| shifted_pooled | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0933 |
| shifted_pooled | v2 | high | frozen_frame_only | 0.0320 | 0.1796 | 0.2453 | 0.6345 | 0.0472 | n/a |
| shifted_pooled | v2 | high | frozen_temporal | 0.0320 | 0.1696 | 0.2140 | 0.6820 | 0.0442 | n/a |
| shifted_pooled | v2 | high | v2_frame_only | 0.0347 | 0.1689 | 0.2353 | 0.6633 | 0.0426 | n/a |
| shifted_pooled | v2 | high | v2_temporal | 0.0355 | 0.1515 | 0.2004 | 0.7282 | 0.0376 | n/a |
| shifted_pooled | v2 | high | family_oracle | 0.0020 | 0.0212 | 0.0376 | 0.9473 | 0.0030 | 0.0164 |
| shifted_pooled | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0988 |
| shifted_pooled | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0937 |

## Per model seed: high − clean (mean over scenes)

| metric | instance | 7.1 images | v2 images |
|---|---|---:|---:|
| future_brier | frozen_frame_only_forecaster_s74011 | -0.00044 | 0.00016 |
| future_brier | frozen_frame_only_forecaster_s74012 | -0.00051 | 0.00015 |
| future_brier | frozen_frame_only_forecaster_s74013 | -0.00039 | 0.00022 |
| future_brier | frozen_temporal_forecaster_s74021 | -0.00059 | 0.00120 |
| future_brier | frozen_temporal_forecaster_s74022 | -0.00070 | 0.00159 |
| future_brier | frozen_temporal_forecaster_s74023 | -0.00058 | 0.00161 |
| future_brier | v2_frame_only_forecaster_s74011 | -0.00034 | 0.00011 |
| future_brier | v2_frame_only_forecaster_s74012 | -0.00040 | 0.00009 |
| future_brier | v2_frame_only_forecaster_s74013 | -0.00029 | 0.00015 |
| future_brier | v2_temporal_forecaster_s74021 | -0.00002 | 0.00029 |
| future_brier | v2_temporal_forecaster_s74022 | -0.00002 | 0.00024 |
| future_brier | v2_temporal_forecaster_s74023 | 0.00013 | 0.00020 |
| future_brier | frozen_trajectory_cvae_s74031 | -0.00074 | 0.00137 |
| future_brier | frozen_trajectory_cvae_s74032 | -0.00066 | 0.00135 |
| future_brier | frozen_trajectory_cvae_s74033 | -0.00091 | 0.00123 |
| future_brier | v2_trajectory_cvae_s74031 | -0.00007 | 0.00031 |
| future_brier | v2_trajectory_cvae_s74032 | -0.00001 | 0.00032 |
| future_brier | v2_trajectory_cvae_s74033 | -0.00023 | 0.00013 |
| energy_score | frozen_trajectory_cvae_s74031 | -0.00097 | 0.00874 |
| energy_score | frozen_trajectory_cvae_s74032 | -0.00222 | 0.00850 |
| energy_score | frozen_trajectory_cvae_s74033 | -0.00181 | 0.00850 |
| energy_score | v2_trajectory_cvae_s74031 | 0.00274 | 0.00240 |
| energy_score | v2_trajectory_cvae_s74032 | 0.00168 | 0.00234 |
| energy_score | v2_trajectory_cvae_s74033 | 0.00314 | 0.00155 |
| polygons_unseen_balanced_brier | frozen_frame_only_s72011 | -0.01834 | 0.01718 |
| polygons_unseen_balanced_brier | frozen_frame_only_s72012 | -0.01950 | 0.01105 |
| polygons_unseen_balanced_brier | frozen_frame_only_s72013 | -0.01771 | 0.01669 |
| polygons_unseen_balanced_brier | frozen_temporal_s72011 | -0.01044 | 0.01693 |
| polygons_unseen_balanced_brier | frozen_temporal_s72012 | -0.01496 | 0.01147 |
| polygons_unseen_balanced_brier | frozen_temporal_s72013 | -0.01063 | 0.01345 |
| polygons_unseen_balanced_brier | v2_frame_only_s72011 | -0.01837 | 0.00372 |
| polygons_unseen_balanced_brier | v2_frame_only_s72012 | -0.01951 | 0.00412 |
| polygons_unseen_balanced_brier | v2_frame_only_s72013 | -0.01826 | 0.00538 |
| polygons_unseen_balanced_brier | v2_temporal_s72011 | -0.01553 | 0.00161 |
| polygons_unseen_balanced_brier | v2_temporal_s72012 | -0.01609 | 0.00168 |
| polygons_unseen_balanced_brier | v2_temporal_s72013 | -0.01353 | 0.00277 |
| polygons_deep_balanced_brier | frozen_frame_only_s72011 | -0.03561 | 0.00705 |
| polygons_deep_balanced_brier | frozen_frame_only_s72012 | -0.03365 | 0.00675 |
| polygons_deep_balanced_brier | frozen_frame_only_s72013 | -0.03491 | 0.00905 |
| polygons_deep_balanced_brier | frozen_temporal_s72011 | -0.01875 | 0.00501 |
| polygons_deep_balanced_brier | frozen_temporal_s72012 | -0.02425 | -0.00198 |
| polygons_deep_balanced_brier | frozen_temporal_s72013 | -0.02012 | -0.00173 |
| polygons_deep_balanced_brier | v2_frame_only_s72011 | -0.03430 | 0.00547 |
| polygons_deep_balanced_brier | v2_frame_only_s72012 | -0.03712 | 0.00614 |
| polygons_deep_balanced_brier | v2_frame_only_s72013 | -0.03571 | 0.00745 |
| polygons_deep_balanced_brier | v2_temporal_s72011 | -0.02539 | -0.00008 |
| polygons_deep_balanced_brier | v2_temporal_s72012 | -0.02741 | -0.00020 |
| polygons_deep_balanced_brier | v2_temporal_s72013 | -0.02314 | -0.00007 |

## Primary contrasts by occluder width (mean high − clean, scenes)

| width | contrast | mean | scenes |
|---|---|---:|---:|
| 0.1 | F1_forecaster_brier | 0.00039 | 50 |
| 0.1 | F1_cvae_energy | 0.00290 | 50 |
| 0.1 | D1_polygons_unseen | 0.00389 | 41 |
| 0.1 | D1_polygons_deep | n/a | 0 |
| 0.25 | F1_forecaster_brier | 0.00039 | 50 |
| 0.25 | F1_cvae_energy | 0.00217 | 50 |
| 0.25 | D1_polygons_unseen | -0.00028 | 65 |
| 0.25 | D1_polygons_deep | -0.00232 | 49 |
| 0.4 | F1_forecaster_brier | -0.00004 | 50 |
| 0.4 | F1_cvae_energy | 0.00123 | 50 |
| 0.4 | D1_polygons_unseen | 0.00317 | 63 |
| 0.4 | D1_polygons_deep | 0.00209 | 49 |

Device: mps. Protected files verified unchanged: 1318.
