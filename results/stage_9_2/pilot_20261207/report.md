# Stage 9.2 pilot run: pilot_20261207

Scenes: 24; metamer pairs per kind: 8; nominal pair: low optical, standard acoustic; device mps.

## Primaries (95% intervals)

| rule | estimate | verdict |
|---|---|---|
| L1_camera_to_sonar | -0.00519 [-0.00636, -0.00431] | matched camera predicts the sonar better |
| L2_sonar_to_camera | -0.00845 [-0.00955, -0.00733] | matched sonar predicts the camera better |
| L3_encoding_agreement | +0.408 [0.335, 0.476] | the trained encodings agree more than the untrained ones |
| L4_camera_metamers | +0.5 [0.5, 0.5] | undefined |
| L5_sonar_metamers | +0.25 [-0.125, 0.5] | undefined |

## Secondary (95% intervals)

| contrast | estimate |
|---|---|
| L1_camera_to_sonar_informative_pairs | -0.00607 [-0.00748, -0.00503] |
| L2_sonar_to_camera_informative_pairs | -0.00918 [-0.0104, -0.00796] |
| L3_encoding_agreement_informative_pairs | +0.466 [0.41, 0.52] |
| L3_anchor_trials | +0.311 [0.266, 0.349] |

Partner pairs at the nominal pair (shares of sequences): sonar inputs bit-identical 0.073; camera inputs bit-identical 0.057; informative (both differ) 0.875.

## Ladders (squared error per element)

The constant predictor is model-free but evaluator-only (its pixels are the scored region); the floor is PRIVILEGED (it reads the true scene). Neither is an input.

- L1: matched 0.006977; partner 0.01217; cross 0.02579; none 0.02358; floor_PRIVILEGED 0.0007084; constant_mean_evaluator_only 0.01853; gap_closed_share_PRIVILEGED 0.726
- L2: matched 0.03066; partner 0.03911; cross 0.07351; none 0.073; constant_mean_evaluator_only 0.05436

## Validity: occupancy against FusionNet (box Brier, SharedLatentNet - FusionNet)

| encoding | difference | FusionNet Brier | non-inferior |
|---|---|---|---|
| both | +0.00111 [-0.000197, 0.0033] | 0.01644 | False |
| camera_only | +0.00037 [-0.000827, 0.0017] | 0.04244 | True |
| sonar_only | +0.00366 [0.00147, 0.006] | 0.08568 | True |

Validity holds: False (undefined when an interval is).

## Agreement references (share of trials won, 95% interval: pair-level; per-anchor)

| reference | pair-level | per-anchor |
|---|---|---|
| l3_trained | 0.934 [0.883, 0.976] | 0.831 [0.789, 0.865] |
| l3_initial | 0.526 [0.479, 0.571] | 0.520 [0.505, 0.536] |
| occupancy_shared | 0.938 [0.891, 0.977] | 0.868 [0.819, 0.908] |
| cross_scene | 1.000 [1, 1] | 0.975 [0.93, 1] |
| other_family | 0.981 [0.951, 1] | 0.967 [0.928, 0.997] |
| within_camera | 0.971 [0.935, 1] | 0.969 [0.931, 0.999] |
| within_sonar | 0.964 [0.935, 0.987] | 0.960 [0.93, 0.984] |
| fusion_occupancy | 0.936 [0.888, 0.977] | 0.870 [0.822, 0.909] |
| frozen_occupancy | 0.938 [0.891, 0.977] | 0.870 [0.824, 0.91] |

## Cross-modal mismatch detector (positive = partner-mismatched)

- camera_to_sonar: AUROC 0.693 [0.664, 0.718]; paired share 0.841
- sonar_to_camera: AUROC 0.603 [0.581, 0.631]; paired share 0.844

## L4 and L5 qualifiers (blind encoding)

- L4: 8 pairs; edited share 0.5; larger-member share 1.0 (8 pairs); smaller-member share None (0 pairs); follows belief False; not decided by the edited member. Controls: none +0.5 [0.5, 0.5], other pair +0.5 [0.5, 0.5].
- L5: 8 pairs; edited share 1.0; larger-member share 1.0 (4 pairs); smaller-member share 0.5 (4 pairs); follows belief False; flags the edited member. Controls: none +0.5 [0.5, 0.5], other pair +0.375 [0.125, 0.5].

## Kit acceptance

accepted: True

## Wording rules

- Every claim names its contrast, region, condition pair and system.
- One sensor carries scene-specific shape information that predicts the other sensor's observations. Absolute errors are not claims: the camera cannot know the acoustic condition or the target strength, and the sonar cannot know colour.
- The two encoders share a latent space beyond what an untrained network gets from the common pixel grid. It does not show that the shared state tells which recordings belong together better than two separately formed beliefs do (see the output-level references).
- The cross-modal prediction flags the surprising member. This is detection only; revision is 9.6.
- If the share of pairs whose disfavoured member is the edited one is at least 0.9, L4 and L5 are worded as flagging the edited member (the one that departs from the model's typical completion), not as tracking a belief that varies from scene to scene.
- L4 and L5 are worded as following the model's belief rather than object size only if both size subgroups' flag shares exceed 0.5 with at least 10 pairs each.
- If SharedLatentNet's occupancy is not shown non-inferior to FusionNet's (upper 95% bound of the box Brier difference below 10% of FusionNet's, for both, camera only and sonar only at the nominal pair), no 'better world representation' wording is used. L1-L5 are unchanged.

Protected files: {"verified_files": 2596, "changed_files": []}
