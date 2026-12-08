# Stage 9.2 smoke run: smoke_eval_20261207_a

Scenes: 2; metamer pairs per kind: 4; nominal pair: low optical, standard acoustic; device mps.

## Primaries (95% intervals)

| rule | estimate | verdict |
|---|---|---|
| L1_camera_to_sonar | -0.0000 [-0.0000, -0.0000] | undefined |
| L2_sonar_to_camera | -0.0000 [-0.0001, -0.0000] | undefined |
| L3_encoding_agreement | +0.0156 [0.0000, 0.0312] | undefined |
| L4_camera_metamers | +0.5000 [0.5000, 0.5000] | undefined |
| L5_sonar_metamers | +0.2500 [-0.2500, 0.5000] | undefined |

## Validity: occupancy against FusionNet (box Brier, SharedLatentNet - FusionNet)

| encoding | difference | FusionNet Brier | non-inferior |
|---|---|---|---|
| both | +0.2268 [0.2172, 0.2364] | 0.02388730816623536 | False |
| camera_only | +0.1899 [0.1575, 0.2224] | 0.057613484967370614 | False |
| sonar_only | +0.1372 [0.1192, 0.1551] | 0.11190400974317341 | False |

## L4 and L5 qualifiers (blind encoding)

- L4: 4 pairs; edited share 0.5; larger-member share 1.0 (4 pairs); smaller-member share None (0 pairs); follows belief False; not decided by the edited member. Controls: none +0.5000 [0.5000, 0.5000], other pair +0.5000 [0.5000, 0.5000].
- L5: 4 pairs; edited share 0.5; larger-member share 0.75 (4 pairs); smaller-member share None (0 pairs); follows belief False; not decided by the edited member. Controls: none +0.2500 [-0.2500, 0.5000], other pair +0.2500 [-0.2500, 0.5000].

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

Protected files: {"verified_files": 0, "changed_files": []}
