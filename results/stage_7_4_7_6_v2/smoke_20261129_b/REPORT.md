# Stage 7.4/7.6-v2 executed report — turbidity re-test of forecasting and discovery

Generated from `raw_forecasting.npz` and `raw_discovery.npz` by the runner. Interpretation: `research/stage_7_4_7_6_v2/README.md`.
Forecasting: 2 paired scenes × 2 familiar shapes × 3 conditions × 2 renderers, seed 799781. Discovery: 1 scenes × 7 families × 2 shapes × 3 conditions × 2 renderers, seed 799782. Learned rows average 1 model seed(s) per group. Reference and family-oracle rows are privileged and matched to the renderer.

## Verdicts (frozen decision rules, applied mechanically)

- **R_F1_turbidity_degrades_forecasts_in_v2**: contradicted
- **R_FA_stage_7_4_result_was_leakage**: not_supported
- **stage_7_4_claim**: upheld (turbidity still improves forecasts without leakage)
- **R_D1_turbidity_hurts_unfamiliar_reconstruction_in_v2**: null
- **R_DA_stage_7_6_benefit_was_leakage**: not_supported
- **stage_7_6_claim**: not upheld (no detectable benefit, or cost, without leakage)
- **ideal_observer_forecasting**: no_detectable_cost
- **ideal_observer_discovery**: no_detectable_cost
- **v2_interval_excludes_original_estimate**: {'F1_forecaster_brier': True, 'F1_cvae_energy': True, 'D1_polygons_unseen': None, 'D1_polygons_deep': None}

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

Positive = high turbidity worse for error metrics (lower is better); for IoU and coverage (higher is better) positive = high turbidity better.

| id | role | type | predictor | family | renderer | metric | lower is better | first − second | result | scenes |
|---|---|---|---|---|---|---|---|---|---|---:|
| F1_forecaster_brier | primary | condition | v2_temporal_forecaster | familiar | v2 | future_brier | yes | high − clean | -0.00232 [-0.00306, -0.00158] | 2 |
| F1_cvae_energy | primary | condition | v2_trajectory_cvae | familiar | v2 | energy_score | yes | high − clean | -0.00262 [-0.00366, -0.00158] | 2 |
| F1_forecaster_nll | co-reported (strictly proper score) | condition | v2_temporal_forecaster | familiar | v2 | future_nll | yes | high − clean | -91.67258 [-121.39661, -61.94855] | 2 |
| F1_forecaster_balanced | secondary | condition | v2_temporal_forecaster | familiar | v2 | future_balanced_brier | yes | high − clean | -0.01167 [-0.01449, -0.00886] | 2 |
| F1_forecaster_iou | secondary (higher is better) | condition | v2_temporal_forecaster | familiar | v2 | future_iou | no | high − clean | +0.00000 [+0.00000, +0.00000] | 2 |
| F1_cvae_coverage | secondary (higher is better) | condition | v2_trajectory_cvae | familiar | v2 | coverage_all_iou90 | no | high − clean | +0.00000 [+0.00000, +0.00000] | 2 |
| F1_cvae_brier | secondary (marginal = mean decoder probability over the K samples, as Stage 7.4) | condition | v2_trajectory_cvae | familiar | v2 | future_brier | yes | high − clean | +0.00239 [+0.00221, +0.00256] | 2 |
| F1_frame_brier | secondary | condition | v2_frame_only_forecaster | familiar | v2 | future_brier | yes | high − clean | +0.00096 [+0.00057, +0.00135] | 2 |
| F1_forecaster_high_minus_low | secondary (noise SD held at 0.025) | condition | v2_temporal_forecaster | familiar | v2 | future_brier | yes | high − low | -0.00119 [-0.00153, -0.00085] | 2 |
| F1_cvae_high_minus_low | secondary (noise SD held at 0.025) | condition | v2_trajectory_cvae | familiar | v2 | energy_score | yes | high − low | -0.00076 [-0.00185, +0.00033] | 2 |
| F2_reference_brier | ideal-observer check (proper score) | condition | reference | familiar | v2 | future_brier | yes | high − clean | +0.00000 [+0.00000, +0.00000] | 2 |
| F2_reference_energy | descriptive | condition | reference | familiar | v2 | energy_score | yes | high − clean | +0.00000 [+0.00000, +0.00000] | 2 |
| F3_frozen_forecaster_brier | secondary (confounded: trained on 7.1 images) | condition | frozen_temporal_forecaster | familiar | v2 | future_brier | yes | high − clean | +0.00042 [+0.00035, +0.00050] | 2 |
| F3_frozen_cvae_energy | secondary (confounded: trained on 7.1 images) | condition | frozen_trajectory_cvae | familiar | v2 | energy_score | yes | high − clean | +0.00654 [+0.00444, +0.00865] | 2 |
| FA_replication_forecaster_brier | artifact rule | condition | frozen_temporal_forecaster | familiar | 7.1 | future_brier | yes | high − clean | -0.00014 [-0.00078, +0.00050] | 2 |
| FA_replication_cvae_energy | secondary | condition | frozen_trajectory_cvae | familiar | 7.1 | energy_score | yes | high − clean | -0.00033 [-0.00527, +0.00460] | 2 |
| FA_interaction_reference_brier | artifact rule | interaction | reference | familiar | both | future_brier | yes | high − clean | +0.00000 [+0.00000, +0.00000] | 2 |
| FA_interaction_reference_energy | secondary | interaction | reference | familiar | both | energy_score | yes | high − clean | +0.00000 [+0.00000, +0.00000] | 2 |
| FA_interaction_frozen_forecaster_brier | secondary (confounded by the occluder halo) | interaction | frozen_temporal_forecaster | familiar | both | future_brier | yes | high − clean | +0.00056 [-0.00000, +0.00113] | 2 |
| FA_world_forecaster_brier | secondary (each model in its own world) | world | v2_temporal_forecaster (v2) vs frozen_temporal_forecaster (7.1) | familiar | both | future_brier | yes | high − clean | -0.00218 [-0.00228, -0.00209] | 2 |
| FA_world_cvae_energy | secondary (each model in its own world) | world | v2_trajectory_cvae (v2) vs frozen_trajectory_cvae (7.1) | familiar | both | energy_score | yes | high − clean | -0.00229 [-0.00618, +0.00161] | 2 |
| D1_polygons_unseen | primary | condition | v2_temporal | polygons | v2 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| D1_polygons_deep | primary | condition | v2_temporal | polygons | v2 | deep_balanced_brier | yes | high − clean | undefined | 0 |
| D1_polygons_unseen_plain | co-reported (proper score) | condition | v2_temporal | polygons | v2 | unseen_brier | yes | high − clean | +0.00073 [+0.00073, +0.00073] | 1 |
| D1_familiar_unseen | secondary | condition | v2_temporal | familiar | v2 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| D1_scale_10_unseen | secondary | condition | v2_temporal | scale_10 | v2 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| D1_scale_20_unseen | secondary | condition | v2_temporal | scale_20 | v2 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| D1_geometry_unseen | secondary | condition | v2_temporal | geometry | v2 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| D1_motion_unseen | secondary | condition | v2_temporal | motion | v2 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| D1_combined_unseen | secondary | condition | v2_temporal | combined | v2 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| D1_shifted_pooled_unseen | secondary (mean over the six unfamiliar families) | condition | v2_temporal | shifted_pooled | v2 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| D1_frame_polygons_unseen | secondary | condition | v2_frame_only | polygons | v2 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| D1_forecaster_polygons | secondary (Stage 7.6 forecasting metric) | condition | v2_temporal_forecaster | polygons | v2 | forecast_future_balanced_brier | yes | high − clean | -0.01806 [-0.01806, -0.01806] | 1 |
| D1_forecaster_motion | secondary (unfamiliar motion) | condition | v2_temporal_forecaster | motion | v2 | forecast_future_balanced_brier | yes | high − clean | -0.02354 [-0.02354, -0.02354] | 1 |
| D1_forecaster_polygons_plain | co-reported (proper score) | condition | v2_temporal_forecaster | polygons | v2 | forecast_future_brier | yes | high − clean | -0.00149 [-0.00149, -0.00149] | 1 |
| D1_polygons_visible | descriptive (mechanism: visible evidence) | condition | v2_temporal | polygons | v2 | visible_balanced_brier | yes | high − clean | +0.00687 [+0.00687, +0.00687] | 1 |
| D2_oracle_polygons_unseen_plain | ideal-observer check (proper score) | condition | family_oracle | polygons | v2 | unseen_brier | yes | high − clean | +0.00000 [+0.00000, +0.00000] | 1 |
| D2_oracle_polygons_unseen | descriptive | condition | family_oracle | polygons | v2 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| D3_frozen_polygons_unseen | secondary (confounded: trained on 7.1 images) | condition | frozen_temporal | polygons | v2 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| DA_replication_frozen_polygons_unseen | artifact rule | condition | frozen_temporal | polygons | 7.1 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| DA_replication_frozen_shifted_pooled | secondary | condition | frozen_temporal | shifted_pooled | 7.1 | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| DA_interaction_oracle_polygons_unseen | artifact rule | interaction | family_oracle | polygons | both | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| DA_interaction_oracle_polygons_unseen_plain | co-reported (proper score) | interaction | family_oracle | polygons | both | unseen_brier | yes | high − clean | +0.00000 [+0.00000, +0.00000] | 1 |
| DA_interaction_frozen_polygons_unseen | secondary (confounded by the occluder halo) | interaction | frozen_temporal | polygons | both | unseen_balanced_brier | yes | high − clean | undefined | 0 |
| DA_world_polygons_unseen | secondary (each network in its own world) | world | v2_temporal (v2) vs frozen_temporal (7.1) | polygons | both | unseen_balanced_brier | yes | high − clean | undefined | 0 |

## Forecasting: means by renderer and condition (familiar shapes)

| renderer | condition | predictor | future_brier | future_balanced_brier | future_iou | energy_score | nearest_error | best_mean_iou | coverage_all_iou90 | consistent_rate | valid_rate | future_nll |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 7.1 | clean | frozen_frame_only_forecaster | 0.01867 | 0.12892 | 0.57042 | n/a | n/a | n/a | n/a | n/a | n/a | 989.65 |
| 7.1 | clean | frozen_temporal_forecaster | 0.00276 | 0.01519 | 0.92438 | n/a | n/a | n/a | n/a | n/a | n/a | 156.34 |
| 7.1 | clean | v2_frame_only_forecaster | 0.16075 | 0.23615 | 0.10079 | n/a | n/a | n/a | n/a | n/a | n/a | 8310.21 |
| 7.1 | clean | v2_temporal_forecaster | 0.11756 | 0.30859 | 0.00000 | n/a | n/a | n/a | n/a | n/a | n/a | 6819.43 |
| 7.1 | clean | frozen_trajectory_cvae | 0.00229 | 0.01174 | 0.93970 | 0.03263 | 0.00240 | 0.95129 | 0.81250 | 0.13867 | 0.42139 | n/a |
| 7.1 | clean | v2_trajectory_cvae | 0.15301 | 0.24803 | 0.06623 | 0.22662 | 0.05666 | 0.06999 | 0.00000 | 0.00000 | 0.02539 | n/a |
| 7.1 | clean | reference | 0.00000 | 0.00000 | 1.00000 | 0.00000 | 0.00000 | 1.00000 | 1.00000 | 1.00000 | 1.00000 | n/a |
| 7.1 | low | frozen_frame_only_forecaster | 0.01884 | 0.13280 | 0.55866 | n/a | n/a | n/a | n/a | n/a | n/a | 993.56 |
| 7.1 | low | frozen_temporal_forecaster | 0.00254 | 0.01469 | 0.92814 | n/a | n/a | n/a | n/a | n/a | n/a | 143.59 |
| 7.1 | low | v2_frame_only_forecaster | 0.16077 | 0.24390 | 0.04246 | n/a | n/a | n/a | n/a | n/a | n/a | 8311.72 |
| 7.1 | low | v2_temporal_forecaster | 0.11644 | 0.30333 | 0.00000 | n/a | n/a | n/a | n/a | n/a | n/a | 6775.19 |
| 7.1 | low | frozen_trajectory_cvae | 0.00225 | 0.01137 | 0.94056 | 0.03277 | 0.00231 | 0.95284 | 0.87500 | 0.15430 | 0.40625 | n/a |
| 7.1 | low | v2_trajectory_cvae | 0.15379 | 0.25309 | 0.04791 | 0.22479 | 0.05732 | 0.05291 | 0.00000 | 0.00000 | 0.02930 | n/a |
| 7.1 | low | reference | 0.00000 | 0.00000 | 1.00000 | 0.00000 | 0.00000 | 1.00000 | 1.00000 | 1.00000 | 1.00000 | n/a |
| 7.1 | high | frozen_frame_only_forecaster | 0.01941 | 0.13608 | 0.51782 | n/a | n/a | n/a | n/a | n/a | n/a | 1014.99 |
| 7.1 | high | frozen_temporal_forecaster | 0.00262 | 0.01441 | 0.92761 | n/a | n/a | n/a | n/a | n/a | n/a | 149.29 |
| 7.1 | high | v2_frame_only_forecaster | 0.16148 | 0.25921 | 0.01279 | n/a | n/a | n/a | n/a | n/a | n/a | 8339.35 |
| 7.1 | high | v2_temporal_forecaster | 0.11526 | 0.29706 | 0.00000 | n/a | n/a | n/a | n/a | n/a | n/a | 6728.78 |
| 7.1 | high | frozen_trajectory_cvae | 0.00214 | 0.01126 | 0.94240 | 0.03229 | 0.00205 | 0.95627 | 0.93750 | 0.16211 | 0.47949 | n/a |
| 7.1 | high | v2_trajectory_cvae | 0.15534 | 0.26308 | 0.02417 | 0.22454 | 0.05850 | 0.03273 | 0.00000 | 0.00000 | 0.01709 | n/a |
| 7.1 | high | reference | 0.00000 | 0.00000 | 1.00000 | 0.00000 | 0.00000 | 1.00000 | 1.00000 | 1.00000 | 1.00000 | n/a |
| v2 | clean | frozen_frame_only_forecaster | 0.01867 | 0.12892 | 0.57042 | n/a | n/a | n/a | n/a | n/a | n/a | 989.65 |
| v2 | clean | frozen_temporal_forecaster | 0.00276 | 0.01519 | 0.92438 | n/a | n/a | n/a | n/a | n/a | n/a | 156.34 |
| v2 | clean | v2_frame_only_forecaster | 0.16075 | 0.23615 | 0.10079 | n/a | n/a | n/a | n/a | n/a | n/a | 8310.21 |
| v2 | clean | v2_temporal_forecaster | 0.11756 | 0.30859 | 0.00000 | n/a | n/a | n/a | n/a | n/a | n/a | 6819.43 |
| v2 | clean | frozen_trajectory_cvae | 0.00229 | 0.01174 | 0.93970 | 0.03263 | 0.00240 | 0.95129 | 0.81250 | 0.13867 | 0.42139 | n/a |
| v2 | clean | v2_trajectory_cvae | 0.15301 | 0.24803 | 0.06623 | 0.22662 | 0.05666 | 0.06999 | 0.00000 | 0.00000 | 0.02539 | n/a |
| v2 | clean | reference | 0.00000 | 0.00000 | 1.00000 | 0.00000 | 0.00000 | 1.00000 | 1.00000 | 1.00000 | 1.00000 | n/a |
| v2 | low | frozen_frame_only_forecaster | 0.01884 | 0.13283 | 0.55839 | n/a | n/a | n/a | n/a | n/a | n/a | 993.45 |
| v2 | low | frozen_temporal_forecaster | 0.00268 | 0.01506 | 0.92554 | n/a | n/a | n/a | n/a | n/a | n/a | 150.32 |
| v2 | low | v2_frame_only_forecaster | 0.16079 | 0.24408 | 0.04167 | n/a | n/a | n/a | n/a | n/a | n/a | 8312.25 |
| v2 | low | v2_temporal_forecaster | 0.11643 | 0.30325 | 0.00000 | n/a | n/a | n/a | n/a | n/a | n/a | 6774.60 |
| v2 | low | frozen_trajectory_cvae | 0.00225 | 0.01118 | 0.94051 | 0.03275 | 0.00229 | 0.95333 | 0.87500 | 0.16211 | 0.40430 | n/a |
| v2 | low | v2_trajectory_cvae | 0.15380 | 0.25315 | 0.04763 | 0.22476 | 0.05732 | 0.05277 | 0.00000 | 0.00000 | 0.02930 | n/a |
| v2 | low | reference | 0.00000 | 0.00000 | 1.00000 | 0.00000 | 0.00000 | 1.00000 | 1.00000 | 1.00000 | 1.00000 | n/a |
| v2 | high | frozen_frame_only_forecaster | 0.01944 | 0.13732 | 0.51619 | n/a | n/a | n/a | n/a | n/a | n/a | 1015.49 |
| v2 | high | frozen_temporal_forecaster | 0.00318 | 0.01870 | 0.91074 | n/a | n/a | n/a | n/a | n/a | n/a | 175.93 |
| v2 | high | v2_frame_only_forecaster | 0.16171 | 0.26074 | 0.01276 | n/a | n/a | n/a | n/a | n/a | n/a | 8347.65 |
| v2 | high | v2_temporal_forecaster | 0.11524 | 0.29692 | 0.00000 | n/a | n/a | n/a | n/a | n/a | n/a | 6727.75 |
| v2 | high | frozen_trajectory_cvae | 0.00284 | 0.01455 | 0.92431 | 0.03917 | 0.00303 | 0.93786 | 0.87500 | 0.05469 | 0.35547 | n/a |
| v2 | high | v2_trajectory_cvae | 0.15540 | 0.26374 | 0.02416 | 0.22400 | 0.05843 | 0.03270 | 0.00000 | 0.00000 | 0.01660 | n/a |
| v2 | high | reference | 0.00000 | 0.00000 | 1.00000 | 0.00000 | 0.00000 | 1.00000 | 1.00000 | 1.00000 | 1.00000 | n/a |

## Discovery: means by family, renderer and condition

| family | renderer | condition | predictor | unseen_brier | unseen_balanced_brier | deep_balanced_brier | unseen_recall | visible_balanced_brier | forecast_future_balanced_brier |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| familiar | 7.1 | clean | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | clean | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | clean | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | clean | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| familiar | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0106 |
| familiar | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3257 |
| familiar | 7.1 | low | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | low | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | low | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | low | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| familiar | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0094 |
| familiar | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3159 |
| familiar | 7.1 | high | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | high | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | high | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | high | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | 7.1 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| familiar | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0126 |
| familiar | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3016 |
| familiar | v2 | clean | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | clean | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | clean | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | clean | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| familiar | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0106 |
| familiar | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3257 |
| familiar | v2 | low | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | low | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | low | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | low | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| familiar | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0094 |
| familiar | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3159 |
| familiar | v2 | high | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | high | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | high | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | high | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| familiar | v2 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| familiar | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0125 |
| familiar | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3016 |
| polygons | 7.1 | clean | frozen_frame_only | 0.0017 | n/a | n/a | n/a | 0.0164 | n/a |
| polygons | 7.1 | clean | frozen_temporal | 0.0009 | n/a | n/a | n/a | 0.0167 | n/a |
| polygons | 7.1 | clean | v2_frame_only | 0.0060 | n/a | n/a | n/a | 0.0137 | n/a |
| polygons | 7.1 | clean | v2_temporal | 0.0040 | n/a | n/a | n/a | 0.0176 | n/a |
| polygons | 7.1 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| polygons | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0132 |
| polygons | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3176 |
| polygons | 7.1 | low | frozen_frame_only | 0.0015 | n/a | n/a | n/a | 0.0177 | n/a |
| polygons | 7.1 | low | frozen_temporal | 0.0007 | n/a | n/a | n/a | 0.0173 | n/a |
| polygons | 7.1 | low | v2_frame_only | 0.0062 | n/a | n/a | n/a | 0.0154 | n/a |
| polygons | 7.1 | low | v2_temporal | 0.0040 | n/a | n/a | n/a | 0.0172 | n/a |
| polygons | 7.1 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| polygons | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0132 |
| polygons | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3098 |
| polygons | 7.1 | high | frozen_frame_only | 0.0011 | n/a | n/a | n/a | 0.0226 | n/a |
| polygons | 7.1 | high | frozen_temporal | 0.0003 | n/a | n/a | n/a | 0.0259 | n/a |
| polygons | 7.1 | high | v2_frame_only | 0.0070 | n/a | n/a | n/a | 0.0250 | n/a |
| polygons | 7.1 | high | v2_temporal | 0.0051 | n/a | n/a | n/a | 0.0250 | n/a |
| polygons | 7.1 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| polygons | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0131 |
| polygons | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.2996 |
| polygons | v2 | clean | frozen_frame_only | 0.0017 | n/a | n/a | n/a | 0.0164 | n/a |
| polygons | v2 | clean | frozen_temporal | 0.0009 | n/a | n/a | n/a | 0.0167 | n/a |
| polygons | v2 | clean | v2_frame_only | 0.0060 | n/a | n/a | n/a | 0.0137 | n/a |
| polygons | v2 | clean | v2_temporal | 0.0040 | n/a | n/a | n/a | 0.0176 | n/a |
| polygons | v2 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| polygons | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0132 |
| polygons | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3176 |
| polygons | v2 | low | frozen_frame_only | 0.0015 | n/a | n/a | n/a | 0.0177 | n/a |
| polygons | v2 | low | frozen_temporal | 0.0006 | n/a | n/a | n/a | 0.0173 | n/a |
| polygons | v2 | low | v2_frame_only | 0.0062 | n/a | n/a | n/a | 0.0154 | n/a |
| polygons | v2 | low | v2_temporal | 0.0040 | n/a | n/a | n/a | 0.0172 | n/a |
| polygons | v2 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| polygons | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0132 |
| polygons | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3098 |
| polygons | v2 | high | frozen_frame_only | 0.0009 | n/a | n/a | n/a | 0.0223 | n/a |
| polygons | v2 | high | frozen_temporal | 0.0002 | n/a | n/a | n/a | 0.0252 | n/a |
| polygons | v2 | high | v2_frame_only | 0.0067 | n/a | n/a | n/a | 0.0249 | n/a |
| polygons | v2 | high | v2_temporal | 0.0048 | n/a | n/a | n/a | 0.0245 | n/a |
| polygons | v2 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| polygons | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0130 |
| polygons | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.2996 |
| scale_10 | 7.1 | clean | frozen_frame_only | 0.0015 | n/a | n/a | n/a | 0.0024 | n/a |
| scale_10 | 7.1 | clean | frozen_temporal | 0.0002 | n/a | n/a | n/a | 0.0006 | n/a |
| scale_10 | 7.1 | clean | v2_frame_only | 0.0034 | n/a | n/a | n/a | 0.0021 | n/a |
| scale_10 | 7.1 | clean | v2_temporal | 0.0021 | n/a | n/a | n/a | 0.0003 | n/a |
| scale_10 | 7.1 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_10 | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0045 |
| scale_10 | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3199 |
| scale_10 | 7.1 | low | frozen_frame_only | 0.0014 | n/a | n/a | n/a | 0.0024 | n/a |
| scale_10 | 7.1 | low | frozen_temporal | 0.0001 | n/a | n/a | n/a | 0.0007 | n/a |
| scale_10 | 7.1 | low | v2_frame_only | 0.0034 | n/a | n/a | n/a | 0.0021 | n/a |
| scale_10 | 7.1 | low | v2_temporal | 0.0020 | n/a | n/a | n/a | 0.0004 | n/a |
| scale_10 | 7.1 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_10 | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0047 |
| scale_10 | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3115 |
| scale_10 | 7.1 | high | frozen_frame_only | 0.0010 | n/a | n/a | n/a | 0.0032 | n/a |
| scale_10 | 7.1 | high | frozen_temporal | 0.0001 | n/a | n/a | n/a | 0.0017 | n/a |
| scale_10 | 7.1 | high | v2_frame_only | 0.0041 | n/a | n/a | n/a | 0.0042 | n/a |
| scale_10 | 7.1 | high | v2_temporal | 0.0031 | n/a | n/a | n/a | 0.0021 | n/a |
| scale_10 | 7.1 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_10 | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0058 |
| scale_10 | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.2999 |
| scale_10 | v2 | clean | frozen_frame_only | 0.0015 | n/a | n/a | n/a | 0.0024 | n/a |
| scale_10 | v2 | clean | frozen_temporal | 0.0002 | n/a | n/a | n/a | 0.0006 | n/a |
| scale_10 | v2 | clean | v2_frame_only | 0.0034 | n/a | n/a | n/a | 0.0021 | n/a |
| scale_10 | v2 | clean | v2_temporal | 0.0021 | n/a | n/a | n/a | 0.0003 | n/a |
| scale_10 | v2 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_10 | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0045 |
| scale_10 | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3199 |
| scale_10 | v2 | low | frozen_frame_only | 0.0014 | n/a | n/a | n/a | 0.0024 | n/a |
| scale_10 | v2 | low | frozen_temporal | 0.0001 | n/a | n/a | n/a | 0.0007 | n/a |
| scale_10 | v2 | low | v2_frame_only | 0.0034 | n/a | n/a | n/a | 0.0021 | n/a |
| scale_10 | v2 | low | v2_temporal | 0.0020 | n/a | n/a | n/a | 0.0004 | n/a |
| scale_10 | v2 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_10 | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0047 |
| scale_10 | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3115 |
| scale_10 | v2 | high | frozen_frame_only | 0.0010 | n/a | n/a | n/a | 0.0033 | n/a |
| scale_10 | v2 | high | frozen_temporal | 0.0001 | n/a | n/a | n/a | 0.0018 | n/a |
| scale_10 | v2 | high | v2_frame_only | 0.0036 | n/a | n/a | n/a | 0.0041 | n/a |
| scale_10 | v2 | high | v2_temporal | 0.0028 | n/a | n/a | n/a | 0.0020 | n/a |
| scale_10 | v2 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_10 | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0058 |
| scale_10 | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.2999 |
| scale_20 | 7.1 | clean | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0783 | n/a |
| scale_20 | 7.1 | clean | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0528 | n/a |
| scale_20 | 7.1 | clean | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0665 | n/a |
| scale_20 | 7.1 | clean | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0416 | n/a |
| scale_20 | 7.1 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_20 | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0665 |
| scale_20 | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3261 |
| scale_20 | 7.1 | low | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0812 | n/a |
| scale_20 | 7.1 | low | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0539 | n/a |
| scale_20 | 7.1 | low | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0716 | n/a |
| scale_20 | 7.1 | low | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0457 | n/a |
| scale_20 | 7.1 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_20 | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0632 |
| scale_20 | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3169 |
| scale_20 | 7.1 | high | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.1030 | n/a |
| scale_20 | 7.1 | high | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0758 | n/a |
| scale_20 | 7.1 | high | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.1056 | n/a |
| scale_20 | 7.1 | high | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0749 | n/a |
| scale_20 | 7.1 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_20 | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0679 |
| scale_20 | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3021 |
| scale_20 | v2 | clean | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0783 | n/a |
| scale_20 | v2 | clean | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0528 | n/a |
| scale_20 | v2 | clean | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0665 | n/a |
| scale_20 | v2 | clean | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0416 | n/a |
| scale_20 | v2 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_20 | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0665 |
| scale_20 | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3261 |
| scale_20 | v2 | low | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0812 | n/a |
| scale_20 | v2 | low | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0539 | n/a |
| scale_20 | v2 | low | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0716 | n/a |
| scale_20 | v2 | low | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0457 | n/a |
| scale_20 | v2 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_20 | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0632 |
| scale_20 | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3169 |
| scale_20 | v2 | high | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.1027 | n/a |
| scale_20 | v2 | high | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0754 | n/a |
| scale_20 | v2 | high | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.1053 | n/a |
| scale_20 | v2 | high | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0746 | n/a |
| scale_20 | v2 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| scale_20 | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0676 |
| scale_20 | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3021 |
| geometry | 7.1 | clean | frozen_frame_only | 0.0179 | n/a | n/a | n/a | 0.0308 | n/a |
| geometry | 7.1 | clean | frozen_temporal | 0.0181 | n/a | n/a | n/a | 0.0162 | n/a |
| geometry | 7.1 | clean | v2_frame_only | 0.0197 | n/a | n/a | n/a | 0.0356 | n/a |
| geometry | 7.1 | clean | v2_temporal | 0.0181 | n/a | n/a | n/a | 0.0217 | n/a |
| geometry | 7.1 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| geometry | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0160 |
| geometry | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3096 |
| geometry | 7.1 | low | frozen_frame_only | 0.0171 | n/a | n/a | n/a | 0.0352 | n/a |
| geometry | 7.1 | low | frozen_temporal | 0.0175 | n/a | n/a | n/a | 0.0210 | n/a |
| geometry | 7.1 | low | v2_frame_only | 0.0196 | n/a | n/a | n/a | 0.0386 | n/a |
| geometry | 7.1 | low | v2_temporal | 0.0184 | n/a | n/a | n/a | 0.0247 | n/a |
| geometry | 7.1 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| geometry | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0159 |
| geometry | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3038 |
| geometry | 7.1 | high | frozen_frame_only | 0.0138 | n/a | n/a | n/a | 0.0410 | n/a |
| geometry | 7.1 | high | frozen_temporal | 0.0127 | n/a | n/a | n/a | 0.0313 | n/a |
| geometry | 7.1 | high | v2_frame_only | 0.0173 | n/a | n/a | n/a | 0.0568 | n/a |
| geometry | 7.1 | high | v2_temporal | 0.0159 | n/a | n/a | n/a | 0.0351 | n/a |
| geometry | 7.1 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| geometry | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0177 |
| geometry | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.2969 |
| geometry | v2 | clean | frozen_frame_only | 0.0179 | n/a | n/a | n/a | 0.0308 | n/a |
| geometry | v2 | clean | frozen_temporal | 0.0181 | n/a | n/a | n/a | 0.0162 | n/a |
| geometry | v2 | clean | v2_frame_only | 0.0197 | n/a | n/a | n/a | 0.0356 | n/a |
| geometry | v2 | clean | v2_temporal | 0.0181 | n/a | n/a | n/a | 0.0217 | n/a |
| geometry | v2 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| geometry | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0160 |
| geometry | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3096 |
| geometry | v2 | low | frozen_frame_only | 0.0171 | n/a | n/a | n/a | 0.0352 | n/a |
| geometry | v2 | low | frozen_temporal | 0.0175 | n/a | n/a | n/a | 0.0210 | n/a |
| geometry | v2 | low | v2_frame_only | 0.0196 | n/a | n/a | n/a | 0.0386 | n/a |
| geometry | v2 | low | v2_temporal | 0.0184 | n/a | n/a | n/a | 0.0247 | n/a |
| geometry | v2 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| geometry | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0159 |
| geometry | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3038 |
| geometry | v2 | high | frozen_frame_only | 0.0135 | n/a | n/a | n/a | 0.0396 | n/a |
| geometry | v2 | high | frozen_temporal | 0.0117 | n/a | n/a | n/a | 0.0297 | n/a |
| geometry | v2 | high | v2_frame_only | 0.0172 | n/a | n/a | n/a | 0.0553 | n/a |
| geometry | v2 | high | v2_temporal | 0.0154 | n/a | n/a | n/a | 0.0342 | n/a |
| geometry | v2 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| geometry | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0177 |
| geometry | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.2969 |
| motion | 7.1 | clean | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | 7.1 | clean | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | 7.1 | clean | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | 7.1 | clean | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | 7.1 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| motion | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0598 |
| motion | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3244 |
| motion | 7.1 | low | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | 7.1 | low | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | 7.1 | low | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | 7.1 | low | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | 7.1 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| motion | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0615 |
| motion | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3147 |
| motion | 7.1 | high | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | 7.1 | high | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0001 | n/a |
| motion | 7.1 | high | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | 7.1 | high | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | 7.1 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| motion | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0652 |
| motion | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3009 |
| motion | v2 | clean | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | v2 | clean | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | v2 | clean | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | v2 | clean | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | v2 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| motion | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0598 |
| motion | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3244 |
| motion | v2 | low | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | v2 | low | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | v2 | low | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | v2 | low | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | v2 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| motion | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0615 |
| motion | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3147 |
| motion | v2 | high | frozen_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | v2 | high | frozen_temporal | 0.0000 | n/a | n/a | n/a | 0.0001 | n/a |
| motion | v2 | high | v2_frame_only | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | v2 | high | v2_temporal | 0.0000 | n/a | n/a | n/a | 0.0000 | n/a |
| motion | v2 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| motion | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0657 |
| motion | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3008 |
| combined | 7.1 | clean | frozen_frame_only | 0.0174 | n/a | n/a | n/a | 0.0325 | n/a |
| combined | 7.1 | clean | frozen_temporal | 0.0167 | n/a | n/a | n/a | 0.0178 | n/a |
| combined | 7.1 | clean | v2_frame_only | 0.0197 | n/a | n/a | n/a | 0.0362 | n/a |
| combined | 7.1 | clean | v2_temporal | 0.0180 | n/a | n/a | n/a | 0.0256 | n/a |
| combined | 7.1 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| combined | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1044 |
| combined | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3081 |
| combined | 7.1 | low | frozen_frame_only | 0.0171 | n/a | n/a | n/a | 0.0354 | n/a |
| combined | 7.1 | low | frozen_temporal | 0.0168 | n/a | n/a | n/a | 0.0216 | n/a |
| combined | 7.1 | low | v2_frame_only | 0.0198 | n/a | n/a | n/a | 0.0390 | n/a |
| combined | 7.1 | low | v2_temporal | 0.0183 | n/a | n/a | n/a | 0.0279 | n/a |
| combined | 7.1 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| combined | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1030 |
| combined | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3030 |
| combined | 7.1 | high | frozen_frame_only | 0.0126 | n/a | n/a | n/a | 0.0402 | n/a |
| combined | 7.1 | high | frozen_temporal | 0.0131 | n/a | n/a | n/a | 0.0347 | n/a |
| combined | 7.1 | high | v2_frame_only | 0.0176 | n/a | n/a | n/a | 0.0569 | n/a |
| combined | 7.1 | high | v2_temporal | 0.0171 | n/a | n/a | n/a | 0.0381 | n/a |
| combined | 7.1 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| combined | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0845 |
| combined | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.2967 |
| combined | v2 | clean | frozen_frame_only | 0.0174 | n/a | n/a | n/a | 0.0325 | n/a |
| combined | v2 | clean | frozen_temporal | 0.0167 | n/a | n/a | n/a | 0.0178 | n/a |
| combined | v2 | clean | v2_frame_only | 0.0197 | n/a | n/a | n/a | 0.0362 | n/a |
| combined | v2 | clean | v2_temporal | 0.0180 | n/a | n/a | n/a | 0.0256 | n/a |
| combined | v2 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| combined | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1044 |
| combined | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3081 |
| combined | v2 | low | frozen_frame_only | 0.0170 | n/a | n/a | n/a | 0.0354 | n/a |
| combined | v2 | low | frozen_temporal | 0.0167 | n/a | n/a | n/a | 0.0216 | n/a |
| combined | v2 | low | v2_frame_only | 0.0198 | n/a | n/a | n/a | 0.0390 | n/a |
| combined | v2 | low | v2_temporal | 0.0182 | n/a | n/a | n/a | 0.0279 | n/a |
| combined | v2 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| combined | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.1030 |
| combined | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3030 |
| combined | v2 | high | frozen_frame_only | 0.0125 | n/a | n/a | n/a | 0.0385 | n/a |
| combined | v2 | high | frozen_temporal | 0.0118 | n/a | n/a | n/a | 0.0329 | n/a |
| combined | v2 | high | v2_frame_only | 0.0175 | n/a | n/a | n/a | 0.0552 | n/a |
| combined | v2 | high | v2_temporal | 0.0167 | n/a | n/a | n/a | 0.0372 | n/a |
| combined | v2 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| combined | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0852 |
| combined | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.2966 |
| shifted_pooled | 7.1 | clean | frozen_frame_only | 0.0064 | n/a | n/a | n/a | 0.0268 | n/a |
| shifted_pooled | 7.1 | clean | frozen_temporal | 0.0060 | n/a | n/a | n/a | 0.0173 | n/a |
| shifted_pooled | 7.1 | clean | v2_frame_only | 0.0081 | n/a | n/a | n/a | 0.0257 | n/a |
| shifted_pooled | 7.1 | clean | v2_temporal | 0.0070 | n/a | n/a | n/a | 0.0178 | n/a |
| shifted_pooled | 7.1 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| shifted_pooled | 7.1 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0441 |
| shifted_pooled | 7.1 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3176 |
| shifted_pooled | 7.1 | low | frozen_frame_only | 0.0062 | n/a | n/a | n/a | 0.0287 | n/a |
| shifted_pooled | 7.1 | low | frozen_temporal | 0.0058 | n/a | n/a | n/a | 0.0191 | n/a |
| shifted_pooled | 7.1 | low | v2_frame_only | 0.0082 | n/a | n/a | n/a | 0.0278 | n/a |
| shifted_pooled | 7.1 | low | v2_temporal | 0.0071 | n/a | n/a | n/a | 0.0193 | n/a |
| shifted_pooled | 7.1 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| shifted_pooled | 7.1 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0436 |
| shifted_pooled | 7.1 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3099 |
| shifted_pooled | 7.1 | high | frozen_frame_only | 0.0048 | n/a | n/a | n/a | 0.0350 | n/a |
| shifted_pooled | 7.1 | high | frozen_temporal | 0.0044 | n/a | n/a | n/a | 0.0283 | n/a |
| shifted_pooled | 7.1 | high | v2_frame_only | 0.0077 | n/a | n/a | n/a | 0.0414 | n/a |
| shifted_pooled | 7.1 | high | v2_temporal | 0.0069 | n/a | n/a | n/a | 0.0292 | n/a |
| shifted_pooled | 7.1 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| shifted_pooled | 7.1 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0424 |
| shifted_pooled | 7.1 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.2993 |
| shifted_pooled | v2 | clean | frozen_frame_only | 0.0064 | n/a | n/a | n/a | 0.0268 | n/a |
| shifted_pooled | v2 | clean | frozen_temporal | 0.0060 | n/a | n/a | n/a | 0.0173 | n/a |
| shifted_pooled | v2 | clean | v2_frame_only | 0.0081 | n/a | n/a | n/a | 0.0257 | n/a |
| shifted_pooled | v2 | clean | v2_temporal | 0.0070 | n/a | n/a | n/a | 0.0178 | n/a |
| shifted_pooled | v2 | clean | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| shifted_pooled | v2 | clean | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0441 |
| shifted_pooled | v2 | clean | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3176 |
| shifted_pooled | v2 | low | frozen_frame_only | 0.0062 | n/a | n/a | n/a | 0.0287 | n/a |
| shifted_pooled | v2 | low | frozen_temporal | 0.0058 | n/a | n/a | n/a | 0.0191 | n/a |
| shifted_pooled | v2 | low | v2_frame_only | 0.0082 | n/a | n/a | n/a | 0.0278 | n/a |
| shifted_pooled | v2 | low | v2_temporal | 0.0071 | n/a | n/a | n/a | 0.0193 | n/a |
| shifted_pooled | v2 | low | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| shifted_pooled | v2 | low | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0436 |
| shifted_pooled | v2 | low | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.3099 |
| shifted_pooled | v2 | high | frozen_frame_only | 0.0047 | n/a | n/a | n/a | 0.0344 | n/a |
| shifted_pooled | v2 | high | frozen_temporal | 0.0040 | n/a | n/a | n/a | 0.0275 | n/a |
| shifted_pooled | v2 | high | v2_frame_only | 0.0075 | n/a | n/a | n/a | 0.0408 | n/a |
| shifted_pooled | v2 | high | v2_temporal | 0.0066 | n/a | n/a | n/a | 0.0287 | n/a |
| shifted_pooled | v2 | high | family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 |
| shifted_pooled | v2 | high | frozen_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.0425 |
| shifted_pooled | v2 | high | v2_temporal_forecaster | n/a | n/a | n/a | n/a | n/a | 0.2993 |

## Per model seed: high − clean (mean over scenes)

| metric | instance | 7.1 images | v2 images |
|---|---|---:|---:|
| future_brier | frozen_frame_only_forecaster_s74011 | 0.00074 | 0.00077 |
| future_brier | frozen_temporal_forecaster_s74021 | -0.00014 | 0.00042 |
| future_brier | v2_frame_only_forecaster_s74011 | 0.00073 | 0.00096 |
| future_brier | v2_temporal_forecaster_s74021 | -0.00230 | -0.00232 |
| future_brier | frozen_trajectory_cvae_s74031 | -0.00016 | 0.00055 |
| future_brier | v2_trajectory_cvae_s74031 | 0.00233 | 0.00239 |
| energy_score | frozen_trajectory_cvae_s74031 | -0.00033 | 0.00654 |
| energy_score | v2_trajectory_cvae_s74031 | -0.00209 | -0.00262 |
| polygons_unseen_balanced_brier | frozen_frame_only_s72011 | n/a | n/a |
| polygons_unseen_balanced_brier | frozen_temporal_s72011 | n/a | n/a |
| polygons_unseen_balanced_brier | v2_frame_only_s72011 | n/a | n/a |
| polygons_unseen_balanced_brier | v2_temporal_s72011 | n/a | n/a |
| polygons_deep_balanced_brier | frozen_frame_only_s72011 | n/a | n/a |
| polygons_deep_balanced_brier | frozen_temporal_s72011 | n/a | n/a |
| polygons_deep_balanced_brier | v2_frame_only_s72011 | n/a | n/a |
| polygons_deep_balanced_brier | v2_temporal_s72011 | n/a | n/a |

## Primary contrasts by occluder width (mean high − clean, scenes)

| width | contrast | mean | scenes |
|---|---|---:|---:|
| 0.1 | F1_forecaster_brier | -0.00306 | 1 |
| 0.1 | F1_cvae_energy | -0.00366 | 1 |
| 0.1 | D1_polygons_unseen | n/a | 0 |
| 0.1 | D1_polygons_deep | n/a | 0 |
| 0.25 | F1_forecaster_brier | -0.00158 | 1 |
| 0.25 | F1_cvae_energy | -0.00158 | 1 |
| 0.25 | D1_polygons_unseen | n/a | 0 |
| 0.25 | D1_polygons_deep | n/a | 0 |
| 0.4 | F1_forecaster_brier | n/a | 0 |
| 0.4 | F1_cvae_energy | n/a | 0 |
| 0.4 | D1_polygons_unseen | n/a | 0 |
| 0.4 | D1_polygons_deep | n/a | 0 |

Device: mps. Protected files verified unchanged: 0.
