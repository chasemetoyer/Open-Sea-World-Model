# Stage 9.2 test run: 20261207_shared_test_v1

Scenes: 48; metamer pairs per kind: 64; nominal pair: low optical, standard acoustic; device mps.

## Primaries (95% intervals)

| rule | estimate | verdict |
|---|---|---|
| L1_camera_to_sonar | -0.00522 [-0.00604, -0.00451] | matched camera predicts the sonar better |
| L2_sonar_to_camera | -0.00785 [-0.00862, -0.00716] | matched sonar predicts the camera better |
| L3_encoding_agreement | +0.374 [0.342, 0.407] | the trained encodings agree more than the untrained ones |
| L4_camera_metamers | +0.297 [0.203, 0.391] | flags the member its own belief disfavours |
| L5_sonar_metamers | +0.344 [0.25, 0.422] | flags the member its own belief disfavours |

## Secondary (95% intervals)

| contrast | estimate |
|---|---|
| L1_camera_to_sonar_informative_pairs | -0.00588 [-0.00682, -0.00507] |
| L2_sonar_to_camera_informative_pairs | -0.00859 [-0.00942, -0.00782] |
| L3_encoding_agreement_informative_pairs | +0.405 [0.374, 0.435] |
| L3_anchor_trials | +0.324 [0.303, 0.346] |

Partner pairs at the nominal pair (shares of sequences): sonar inputs bit-identical 0.076; camera inputs bit-identical 0.000; informative (both differ) 0.924.

## Ladders (squared error per element)

The constant predictor is model-free but evaluator-only (its pixels are the scored region); the floor is PRIVILEGED (it reads the true scene). Neither is an input.

- L1: matched 0.006489; partner 0.01171; cross 0.02569; none 0.02317; floor_PRIVILEGED 0.0007107; constant_mean_evaluator_only 0.01781; gap_closed_share_PRIVILEGED 0.7427
- L2: matched 0.03341; partner 0.04126; cross 0.07765; none 0.07389; constant_mean_evaluator_only 0.05544

## Validity: occupancy against FusionNet (box Brier, SharedLatentNet - FusionNet)

| encoding | difference | FusionNet Brier | non-inferior |
|---|---|---|---|
| both | -0.000227 [-0.000651, 0.000124] | 0.011 | True |
| camera_only | -7.86e-05 [-0.000925, 0.000879] | 0.02454 | True |
| sonar_only | +0.00258 [0.00114, 0.00414] | 0.09359 | True |

Validity holds: True (undefined when an interval is).

## Agreement references (share of trials won, 95% interval: pair-level; per-anchor)

| reference | pair-level | per-anchor |
|---|---|---|
| l3_trained | 0.955 [0.937, 0.971] | 0.848 [0.831, 0.864] |
| l3_initial | 0.581 [0.554, 0.608] | 0.524 [0.515, 0.532] |
| occupancy_shared | 0.962 [0.945, 0.978] | 0.868 [0.849, 0.887] |
| cross_scene | 1.000 [1, 1] | 0.999 [0.996, 1] |
| other_family | 0.999 [0.996, 1] | 0.993 [0.983, 0.999] |
| within_camera | 1.000 [1, 1] | 0.998 [0.997, 0.999] |
| within_sonar | 0.962 [0.945, 0.978] | 0.957 [0.938, 0.973] |
| fusion_occupancy | 0.961 [0.944, 0.977] | 0.873 [0.854, 0.891] |
| frozen_occupancy | 0.960 [0.941, 0.975] | 0.866 [0.847, 0.883] |

## Cross-modal mismatch detector (positive = partner-mismatched)

- camera_to_sonar: AUROC 0.7 [0.686, 0.712]; paired share 0.823
- sonar_to_camera: AUROC 0.617 [0.603, 0.634]; paired share 0.863

## L4 and L5 qualifiers (blind encoding)

- L4: 64 pairs; edited share 0.625; larger-member share 0.8035714285714286 (56 pairs); smaller-member share 0.75 (8 pairs); follows belief False; not decided by the edited member. Controls: none +0.5 [0.5, 0.5], other pair +0.453 [0.391, 0.5].
- L5: 64 pairs; edited share 0.9375; larger-member share 1.0 (30 pairs); smaller-member share 0.7058823529411765 (34 pairs); follows belief True; flags the edited member. Controls: none +0.5 [0.5, 0.5], other pair +0.5 [0.5, 0.5].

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
