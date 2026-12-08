# Stage 9.2: a shared latent world representation

**First: an approved primary's definition changed before the freeze.** L3, the encoding-agreement primary, is scored
with a pair-level trial instead of the per-anchor trial in the approved roadmap row.
- **Why:** the independent review of the evaluation runner found a confound in the per-anchor trial. A sequence and its
  partner share their trajectory and every draw, so the state they share can decide the outcome. One partner then wins
  and the other loses, and the share sits near 0.5 whatever the encoders learned about shape. A unit-test positive
  control shows this.
- **When:** before any trained network existed and before either freeze. The contrast, the similarity and the state are
  unchanged.
- **Where it is recorded:** `research/stage_9/ROADMAP.md` (pre-freeze amendments, 2026-12-07) and
  [`PROTOCOL.md`](PROTOCOL.md) (deviations).
- **The roadmap's per-anchor form** is reported as a secondary. It points the same way: +0.324 [0.303, 0.346].

**Status:** implemented, executed once, and the run verified. The final checks covered Stage 9.2 only. The chained
re-verification of Stages 7–9.1 is deferred at the user's request. Which claims are scientifically supported, and how
strongly, is in the completion table at the end.
- **Frozen plan:** [`PROTOCOL.md`](PROTOCOL.md) (sha256 `a8ed51fa…`), with two frozen files:
  - `training_protocol.json` (sha256 `8bf95f23…`), frozen at 21:32 EST on 2026-12-07, before any training
  - `protocol.json` (sha256 `3dc517b1…`), frozen at 22:24:49 EST, after the power pilot and before the test run
- **Evidence:** `results/stage_9_2/20261207_shared_test_v1/`; the generated report is `report.md`. The SHA-256 of the
  run's `artifact_sha256.json`, recorded in `research/stage_9/PROGRESS.md` right after the run, is `f15e3614…`.
- **Compute:** training ran on Modal, on three NVIDIA L4 GPUs for about 12 minutes per seed, paid with the user's
  credits. Everything else ran on the Mac (M4 Pro, MPS): data generation, the pilot, the test run and every verify.
- **Verified:**
  - **The test run's `--verify`** (`verify.log`):
    - 13 artifacts, and the summary rebuilds from the raw sums
    - all 48 scenes' data regenerate bit for bit, and a two-scene replay differs by 0.0
    - the metamers regenerate, the kit is accepted and the verdicts are the same
    - the 2,596 protected Stage 7–9.1 files are unchanged
  - **Before the run:** the training verify (`training_verify.log`) and the pilot verify (`pilot_verify.log`) pass, as
    do the 46 Stage 9.2 unit tests.
  - **The final checks** (`final_checks.log`, run with `--skip-earlier`, finished 23:05 EST) all pass:
    - the 46 unit tests
    - the training verify again (replay within 9.6 × 10⁻⁹), and the pilot's and the test run's verifies again (replay
      0.0 for both)
    - each with the 2,596 protected files unchanged
  - **After these documents were written:** the Stage 9.2 seed checks (`SeedTests`, in both directions) were rerun,
    and they pass.

## Question

Can both sensors describe the same underlying object? One latent state, built by one model from either sensor alone,
is asked three things:
1. **L1, L2:** does it predict the other sensor's actual observations better than the state built from a scene that
   differs only in the object's shape?
2. **L3:** does it lie closer to the state built from the other sensor alone than to that shape-mismatched scene's,
   beyond what an untrained network gets from the shared pixel grid?
3. **L4, L5:** on exact metamers, does its prediction of the other sensor flag the member that its own belief
   disfavours, in both directions? This is the detection half of 9.6's belief revision.

Neither sensor is assumed to be better, and every contrast is two-sided.

## Design in one paragraph

- **SharedLatentNet** (603,879 parameters; three networks, from seeds `SHARED_SEEDS_9_2`):
  - one encoder per sensor, of the Stage 7.2 PerceptionNet encoder design, with separate weights
  - at every scale, the mean over the sensors present in that frame, so camera-only and sonar-only encodings land in
    one space
  - one shared state: a ConvGRU at 8 × 8, carried through the 12 frames of a sequence
  - an occupancy decoder with skips, as in FusionNet, and one skip-free sensor decoder that reads only the shared state
    and predicts both the camera's RGB and the sonar's features. The state is the only path from one sensor to the
    other's prediction.
- **Inputs:** public only, FusionNet's packed inputs. The model never sees the latent scene, the Stage 8.5 visibility
  categories, the range bands or the noise seed (K3, tested with leaky positive controls).
- **Training:** Stage 9.1's training episodes exactly (K6), the Stage 7.2 recipe (15 epochs), and random presence
  patterns: both, camera only, sonar only, none, the first k frames of one sensor, and per-frame dropout. The loss
  covers occupancy and each withheld sensor's observations. Selection is on validation.
- **The partner control.** A sequence's partner is the same scene's other shape, with the same trajectory, position,
  lighting, strip and noise draws. Only the shape differs, so a matched − partner difference can come only from shape.
- **Primaries:** at the nominal pair (optical low, acoustic standard), averaged over the three networks, on 48 fresh
  test scenes (8 families × 2 shapes × 12 frames) and 64 fresh metamer pairs per kind. Scene and pair bootstraps give
  95% intervals, and each primary is judged alone.
- **Validity check:** SharedLatentNet's occupancy must be non-inferior to FusionNet's (Stage 9.1) at the nominal pair:
  within 10% of FusionNet's box Brier, with both sensors, camera only and sonar only. Otherwise no "better world
  representation" wording is used.

## Verdict

SharedLatentNet at the nominal pair. For L1 and L2, negative means the matched sensor predicts better. For L3–L5,
positive means the trained encodings agree more, or the flag points at the disfavoured member.

| rule | contrast | region | first | second | difference | verdict |
|---|---|---|---|---|---|---|
| L1 | camera → sonar: matched − partner camera, camera only in | the acoustic footprint | 0.00649 | 0.01171 | **−0.00522 [−0.00604, −0.00451]** | matched camera predicts the sonar better |
| L2 | sonar → camera: matched − partner sonar, sonar only in | camera-valid box pixels | 0.0334 | 0.0413 | **−0.00785 [−0.00862, −0.00716]** | matched sonar predicts the camera better |
| L3 | encoding agreement: trained − untrained, share of pair-level trials won | the shared state | 0.955 | 0.581 | **+0.374 [0.342, 0.407]** | the trained encodings agree more |
| L4 | camera metamers: flag share − 0.5 | covered tile; difference pixels | 0.797 | 0.5 | **+0.297 [0.203, 0.391]** | flags the member its own belief disfavours |
| L5 | sonar metamers: flag share − 0.5 | valid camera pixels; difference pixels | 0.844 | 0.5 | **+0.344 [0.250, 0.422]** | flags the member its own belief disfavours |

L1–L3 have pixels in all 48 scenes, and every replicate is defined. The kit was accepted: K1, K2 and K4 hold for all 64
pairs of each kind. The validity check holds (section 4).

**In short** (SharedLatentNet at the nominal pair unless named):
- **Each sensor carries scene-specific shape information that predicts the other sensor's observations** (L1, L2), in
  both directions. Absolute errors are not claims: the camera cannot know the acoustic condition or the target
  strength, and the sonar cannot know colour.
- **The two encoders share a latent space** beyond what an untrained network gets from the shared pixel grid (L3). On
  partner pairs whose inputs differ for both sensors, the trained networks pick the true matching in 0.992 of trials.
  But the shared state does not tell which recordings belong together better than two separately formed beliefs.
  Decoded occupancy does as well (0.960–0.962 against 0.955), whether it comes from SharedLatentNet, FusionNet or the
  frozen single-sensor networks.
- **The cross-modal prediction flags the surprising metamer member in both directions** (L4, L5). This is detection
  only; revision is 9.6. The pre-registered qualifiers limit what the flags mean:
  - **L4 (camera pairs): not separable from object size.** Controls that know nothing about the object flag as often
    (no input 1.0, another pair's camera 0.95). Only 8 of the 64 pairs have a smaller disfavoured member, below the 10
    the qualifier needs.
  - **L5 (sonar pairs): it flags the edited member,** the one that departs from the model's typical completion (0.94 of
    the disfavoured members were edited). That is not explained by object size alone: the flag holds where the
    disfavoured member has more object pixels (1.0 of 30 pairs) and where it has fewer (0.71 of 34). It is not worded
    as tracking a belief that varies from scene to scene.
- **The shared latent costs no occupancy accuracy beyond the margin:** non-inferior to FusionNet with both sensors,
  camera only and sonar only. Sonar only is slightly but clearly worse (+0.0026 on a Brier of 0.094), inside the
  margin. This supports "not worse by more than 10%", not "better".
- **The shared state carries camera evidence forward, but not sonar evidence** (first-k reveals, a secondary without
  intervals; section 5).

## What the results show

**1. Cross-modal prediction (L1, L2): the ladders.** Squared error per element at the nominal pair. The rungs feed the
model the other sensor from nowhere (none), from the next scene (cross-scene), from the partner, or from the scene itself
(matched).

| rung | camera → sonar (L1, acoustic footprint) | sonar → camera (L2, valid box pixels) |
|---|---|---|
| none | 0.0232 | 0.0739 |
| cross-scene | 0.0257 | 0.0777 |
| partner | 0.0117 | 0.0413 |
| matched | 0.0065 | 0.0334 |
| constant predictor (model-free, evaluator-only) | 0.0178 | 0.0554 |
| floor (PRIVILEGED) | 0.0007 | — |

- **A sensor from another scene is worse than none,** in both directions, as in 9.1: it puts the object in the wrong
  place.
- **Most of the drop from none to matched comes at the partner step,** which carries the position, lighting and noise
  that the partner shares with the scene. The shape step (L1, L2) is the rest: about 31% of the span for camera → sonar
  and 19% for sonar → camera (derived from the point estimates; no interval).
- **Camera → sonar closes 74% of the gap** between the no-input prediction and the PRIVILEGED floor
  (`gap_closed_share_PRIVILEGED`). The floor is the true scene's sonar features averaged over fresh noise draws: a
  bound, never an input.
- **Partner pairs with identical inputs.** For 7.6% of the sequences, the partner's sonar inputs at the nominal pair are
  bit-identical; no camera inputs are. Such pairs carry no shape evidence and dilute L1–L3 without bias. On the
  informative pairs: L1 −0.00588 [−0.00682, −0.00507], L2 −0.00859 [−0.00942, −0.00782], L3 +0.405 [0.374, 0.435].
- **By family** (point estimates): L1 and L2 are negative and L3 positive in all eight families. L1 is near zero
  (−0.0001 to −0.0002) in four of them (familiar, scale 10, scale 20, motion) and −0.0085 to −0.0146 in the other
  four.

**2. Encoding agreement (L3) and the agreement references.** Share of matching trials won.

| reference | pair-level | per-anchor |
|---|---|---|
| L3: trained networks, shared state | 0.955 [0.937, 0.971] | 0.848 [0.831, 0.864] |
| L3: each seed's untrained weights | 0.581 [0.554, 0.608] | 0.524 [0.515, 0.532] |
| SharedLatentNet's decoded occupancy | 0.962 [0.945, 0.978] | 0.868 [0.849, 0.887] |
| FusionNet's decoded occupancy | 0.961 [0.944, 0.977] | 0.873 [0.854, 0.891] |
| the frozen single-sensor networks' occupancy | 0.960 [0.941, 0.975] | 0.866 [0.847, 0.883] |
| cross-scene trials | 1.000 [1, 1] | 0.999 [0.996, 1] |
| other-family trials | 0.999 [0.996, 1] | 0.993 [0.983, 0.999] |
| within camera (low against high) | 1.000 [1, 1] | 0.998 [0.997, 0.999] |
| within sonar (standard against degraded) | 0.962 [0.945, 0.978] | 0.957 [0.938, 0.973] |

- **The untrained weights already win 0.581,** above chance: the shared pixel grid alone aligns the encodings a little.
  This is why L3 subtracts each seed's own initial weights.
- **Ties.** The pair-level trial is an exact tie (0.5) for the 7.6% of pairs with identical sonar inputs. On the rest,
  the trained networks win 0.992.
- **Two separately formed beliefs match recordings as well.** Decoding occupancy from the camera-only and sonar-only
  inputs, with SharedLatentNet, FusionNet or the frozen 7.7C and 8.4 networks, wins 0.960–0.962. So L3 shows a shared
  latent space, not a better way to tell which recordings belong together.
- **Telling scenes apart is easy; telling shapes apart is the test.** Cross-scene and other-family trials are won almost
  always. The partner trials are the hard ones.

**3. Exact metamers (L4, L5).** The flag share is the share of pairs where the member with the larger cross-modal
residual also has the larger occupancy Brier, both from the blind sensor's encoding.

| | camera pairs (L4) | sonar pairs (L5) |
|---|---|---|
| blind encoding | 0.797 [0.703, 0.891] | 0.844 [0.750, 0.922] |
| control: no input | 1.0 | 1.0 |
| control: another pair's blind sensor | 0.953 [0.891, 1.0] | 1.0 |
| share of disfavoured members that are the edited one | 0.625 | 0.938 |
| flag share where the disfavoured member is larger | 0.80 (56 pairs) | 1.0 (30 pairs) |
| flag share where the disfavoured member is smaller | 0.75 (8 pairs) | 0.71 (34 pairs) |
| flag share by edit: pixels added / erased | 0.94 / 0.66 | 0.97 / 0.72 |

- **Why the controls score so high.** A prediction that knows nothing about the object disfavours the larger member of
  every pair, and both its residual and its Brier grow with object size. So its flags follow size by construction, and
  a flag share alone cannot show more than that. The pre-registered qualifiers look at the pairs where size and belief
  disagree.
- **L4.** The camera-only belief disfavours the larger member in 56 of the 64 pairs, so size and belief rarely
  disagree. The 8 pairs where they do give 0.75, too few to judge (the qualifier needs 10). The flags cannot be
  separated from object size.
- **L5.** The sonar-only belief disfavours the edited member in 60 of the 64 pairs, whichever way the edit went. In the
  34 pairs where the disfavoured member is the smaller one, a size-only flag would point at the other member; the blind
  encoding flags the disfavoured one in 0.71 of them. So L5 follows the model's belief rather than object size. That
  belief nearly always disfavours the edited member, so L5 is worded as flagging the edited member, the one that
  departs from the model's typical completion. It is not worded as tracking a belief that varies from scene to scene.
- **Occupancy on the difference pixels** (a secondary). Adding the other sensor to the blind one resolves both kinds of
  single-sensor metamer, with a benefit on both members:

  | | both − blind | original member | edited member |
  |---|---|---|---|
  | camera pairs, SharedLatentNet | −0.274 [−0.297, −0.251] | −0.175 | −0.373 |
  | camera pairs, FusionNet | −0.281 [−0.303, −0.260] | −0.156 | −0.405 |
  | sonar pairs, SharedLatentNet | −0.345 [−0.362, −0.326] | −0.116 | −0.575 |
  | sonar pairs, FusionNet | −0.335 [−0.355, −0.312] | −0.097 | −0.573 |

  On doubly ambiguous pairs both sensors' inputs are bit-identical (K1), so every output is identical on both members.
  Their Brier on the difference pixels (0.39–0.40) stays above 0.25, the bound for any system that cannot tell the
  members apart.

**4. Occupancy against FusionNet (the validity check).** Box Brier at the nominal pair.

| encoding | SharedLatentNet | FusionNet | difference | margin (10% of FusionNet) | non-inferior |
|---|---|---|---|---|---|
| both sensors | 0.0108 | 0.0110 | −0.00023 [−0.00065, +0.00012] | 0.0011 | yes |
| camera only | 0.0245 | 0.0245 | −0.00008 [−0.00093, +0.00088] | 0.0025 | yes |
| sonar only | 0.0962 | 0.0936 | +0.00258 [+0.00114, +0.00414] | 0.0094 | yes |

- **The check holds:** the shared latent and its sensor decoder cost no occupancy accuracy beyond the margin. With sonar
  only, SharedLatentNet is clearly worse, by 2.8% of FusionNet's Brier.
- **The pilot's projection was wrong.** `PROTOCOL.md` recorded, before the test run, that the check was expected to fail
  at every candidate size. In the 24 pilot scenes the difference with both sensors was +0.0011, on a FusionNet Brier of
  0.0164. In the 48 test scenes it is −0.0002, on 0.0110. Pilot numbers are not results, which is why they are not
  cited as findings.
- **Across the nine condition pairs** (both sensors, point estimates), SharedLatentNet − FusionNet ranges from −0.0011
  to +0.0015. SharedLatentNet is slightly worse in high turbidity (+0.0010 to +0.0015), and equal or slightly better
  elsewhere.
- **Calibration (ECE) at the nominal pair:** SharedLatentNet is at or below FusionNet in each region: box 0.0034
  against 0.0037, camera-not-yet 0.026 against 0.031, and prior only 0.040 against 0.048.
- **Against the frozen single-sensor networks:** camera only 0.0245 against the 7.7C broad network's 0.0234, and sonar
  only 0.0962 against the 8.4 broad network's 0.0938.

**5. Does the shared state hold evidence? First-k reveals** (a secondary; point estimates, no intervals). Box Brier at
the last frame, with one sensor present at every frame and the other for only the first k frames.

| k | camera throughout, sonar for the first k frames | sonar throughout, camera for the first k frames |
|---|---|---|
| 0 | 0.0287 | 0.0896 |
| 1 | 0.0290 | 0.0755 |
| 3 | 0.0291 | 0.0728 |
| 6 | 0.0289 | 0.0695 |
| 12 | 0.0131 | 0.0131 |

- **Camera evidence persists, in part.** Early camera frames lower the last frame's error from 0.0896 to 0.0695 at
  k = 6. On the box pixels the camera cannot see at the last frame, six early frames give 0.070, against 0.091 with none
  and 0.061 with all twelve: about 70% of the benefit (derived).
- **Sonar evidence does not persist.** Early pings leave the last frame's error unchanged (0.0287–0.0291 for k = 0 to
  6); only a ping at the scored frame helps. The same holds on the box pixels the camera cannot see at that frame
  (0.136–0.138, against 0.061).
- **Not for lack of training:** the training patterns included the sonar's first k frames. Why the state drops the
  sonar's evidence is not established. Its 8 × 8 memory is FusionNet's design, which also remembered poorly in 9.1.
- 9.1 could not answer the reveal question, because every last-k reveal included the scored frame. These first-k
  reveals answer it for SharedLatentNet.

**6. The cross-modal mismatch detector** (a secondary; a 9.6 precursor). The public residual between a prediction and
the other sensor's actual observation, for the matched against the partner-mismatched input.

| direction | AUROC (positive = mismatched) | paired share |
|---|---|---|
| camera → sonar | 0.700 [0.686, 0.712] | 0.823 |
| sonar → camera | 0.617 [0.603, 0.634] | 0.863 |

- Within a sequence, the mismatched prediction's residual is the larger one in 82–86% of cases. Across sequences, the
  residual separates matched from mismatched only weakly. A likely reason, not tested here, is that residuals vary more
  between scenes than between partners. If so, a detection step would do better to compare hypotheses within a scene,
  as 9.6's loop does, than to threshold one residual. That is a suggestion, not a finding.

## Figures

All are in `results/stage_9_2/20261207_shared_test_v1/`.
- **`figure_examples.png`:** test scene 0, the last frame, the nominal pair, the first network, shape 0 of the first
  four families (familiar, polygons, scale 10, scale 20).
  - **Columns:** camera, sonar, the camera-only prediction of the sonar (c2s), the same from the partner's camera, the
    sonar-only prediction of the camera (s2c), truth, and occupancy with both sensors, camera only and sonar only.
  - **What it can show:** three of the four families shown (familiar, scale 10 and scale 20) are among the four where
    L1 is near zero, so the figure under-illustrates L1: here the c2s prediction and the partner's look alike. The s2c
    prediction is a blurred, dim object, because the sonar cannot know colour. Sonar-only occupancy recovers the near
    face and fades behind it, where the sonar is in shadow.
- **`figure_ladders_agreement.png`:** the two ladders, with the constant predictor and the PRIVILEGED floor, and the
  pair-level agreement references.
- **`figure_metamers.png`:** the flag shares of the blind encoding and its two controls, for L4 and L5.

## What was built

| file | role |
|---|---|
| `src/underwater_shared_latent.py` | SharedLatentNet (two encoders, the mean over present sensors, the 8 × 8 shared state, the occupancy and sensor decoders), the presence patterns, the loss and the training loop. Pinned by the training protocol; no seed literal |
| `src/underwater_shared_latent_kit.py` | the two-way metamer edits, the PRIVILEGED noise floor, the regions and the L3–L5 statistics, including the pair-level trial. No seed literal |
| `experiments/stage_9_2_train.py` | the training seeds, the protected snapshot, the training data (Stage 9.1's, checked by K6), staging for Modal, `--collect` and the training verify |
| `experiments/stage_9_2_modal.py` | the Modal side of training: the reproducibility probe, the remote generation, one GPU call per seed and the orchestrating call. No seed literal; everything arrives in inputs staged on the Mac |
| `experiments/stage_9_2.py` | the test, metamer, floor and bootstrap seeds; the encodings; the regions; the contrasts and verdicts; the pilot rule; the report; verify |
| `tests/test_stage_9_2.py` | 46 tests: encodings, the model, the loss, the selection, exact metamers, the floor, the statistics, the summary, wiring on a real scene with leaky positive controls (K3), and seeds in both directions |
| `research/stage_9_2/run_all_verifies.sh` | the 9.2 unit tests and the training, pilot and test verifies; without `--skip-earlier` it first chains every check from Stage 7 through 9.1 |

Reproduce, from the repository root:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest tests.test_stage_9_2
.venv/bin/python experiments/stage_9_2_train.py --verify results/stage_9_2/20261207_shared_v1
.venv/bin/python experiments/stage_9_2.py --verify results/stage_9_2/pilot_20261207
.venv/bin/python experiments/stage_9_2.py --verify results/stage_9_2/20261207_shared_test_v1
zsh research/stage_9_2/run_all_verifies.sh research/stage_9_2/final_checks.log results/stage_9_2/20261207_shared_test_v1 --skip-earlier
```

Retraining needs Modal; the verifies need only the Mac.

## Limitations

- **Two simulators, not real sensors,** with Stage 8.5's limits: the sonar is a 2D approximation, the camera is the
  Stage 7.1-v2 renderer with a moving strip occluder, the objects are tall, opaque and pixelated, and there is one pose
  (south) with translation only.
- **One model design at one training budget.** The selected epochs were 14, 15 and 15 of 15, so the validation
  objective was still falling, and the networks may be undertrained.
- **The 8 × 8 shared state** is FusionNet's design, kept so the occupancy comparison stays like for like. The first-k
  reveals show that it does not carry the sonar's evidence forward.
- **A shared latent space is not a better matcher.** Decoded occupancy from separately formed beliefs matches recordings
  as well (section 2).
- **The metamer flags are shares of sign agreements.** Object size alone produces high shares, so only the size
  subgroups separate belief from size, and L4's smaller subgroup had 8 pairs. Metamer yields reflect the constructor's
  thresholds, not how often such ambiguities occur in natural scenes.
- **The cross-modal predictions are belief-conditioned, not hypothesis-conditioned.** They predict from the model's one
  blended belief, so they serve 9.6's detection step only. Revision needs 9.4's hypotheses.
- **Statistics:** no multiplicity correction across the secondaries, and the regions use evaluator-only truth. The
  reveals, the per-family and per-condition results and the derived shares have no intervals.
- **The test used the smallest candidate scene count** (48), as the pilot rule gave. Every primary's interval excludes
  0.

## Disclosures

Before the freeze (smoke, pilot and probe seeds only; details in `PROTOCOL.md`):
1. **L3's definition changed** (see the top of this README).
2. **The evaluation review's other findings were adopted:**
   - partner pairs with identical inputs are counted
   - the pilot floors are model-free and small
   - L4 and L5 are gated by the kit
   - the validity check is undefined, not failed, when its interval is
   - the replay check no longer has a NaN hole
3. **Training ran on Modal.** The remote generation of the training data differed from the Mac's, in the sonar arrays
   only.
   - As the frozen training protocol prescribes, the Modal copy was discarded. The Mac's arrays, which hash to Stage
     9.1's digests, were uploaded, and every training call re-hashed them.
   - GPU training is not claimed to be bit-reproducible. The training verify re-scores the selected weights on the Mac
     within 9.6 × 10⁻⁹ of every recorded validation score.
4. **Superseded smoke runs no longer verify, by design.**
   - Smoke evaluations a and b pin the runner's earlier hash.
   - Smoke training b stops at the training-code hash, because the code changed after it was staged.
   - Smoke c's collect failed and left no results folder.
5. **`experiments/stage_9_2_modal.py` must never be edited.** Every 9.2 settings build checks it against the training
   protocol's pin (`check_training_code`), so an edit would break every 9.2 verify. A later stage that trains on Modal
   needs its own script.
6. **Seen before the freeze:**
   - the smoke outputs at 2 scenes, where every verdict is undefined
   - the pilot at 24 scenes: L1–L3 in the expected direction, and L4 and L5 undefined at 8 pairs

   Two pilot observations were written into `PROTOCOL.md` before the test run. Neither changed a rule.

After the test run (no analysis code, input or result changed):

7. **The pilot's projection for the validity check was wrong** (section 4).
8. **Derived numbers.** This README adds arithmetic on the frozen point estimates: the ladder shares, the reveal share
   and the reading of the metamer controls. They have no pre-registered interval, and they change no verdict.
9. **The chained re-verification of Stages 7–9.1 was not run,** at the user's request. The protected-file check shows
   that none of the 2,596 earlier files changed.

## Completion status

SharedLatentNet at the nominal pair (optical low, acoustic standard) unless another system or condition is named.

| claim | implemented | executed | verified | scientifically supported |
|---|---|---|---|---|
| The kit's metamers are exact: K1, K2 and K4 hold for every camera, sonar and double pair | yes | yes | yes | yes, by construction and by check |
| The model reads only public inputs (K3) | yes | yes, in unit tests with leaky positive controls | yes | yes, by test |
| L1: on the acoustic footprint, the matched camera predicts the sonar better than the partner camera, so camera-only input carries scene-specific shape information about the sonar | yes | yes | yes | yes, for these simulators: −0.0052 [−0.0060, −0.0045]; the same sign in all eight families (point estimates, four near zero) |
| L2: on camera-valid box pixels, the matched sonar predicts the camera better than the partner sonar | yes | yes | yes | yes: −0.0079 [−0.0086, −0.0072]; the same sign in all eight families (point estimates) |
| L3: the camera-only and sonar-only states share a latent space beyond what the untrained network gets from the pixel grid | yes | yes | yes | yes: +0.374 [0.342, 0.407], pair-level (amended before the freeze); the per-anchor form agrees |
| The shared state tells which recordings belong together better than two separately formed beliefs | yes, as references | yes | yes | no: decoded occupancy from FusionNet or the frozen networks does as well |
| L4: on camera metamers, the camera-only prediction of the sonar flags the member its own occupancy disfavours | yes | yes | yes | yes as a flag (+0.297 [0.203, 0.391]), but not separable from object size |
| L5: on sonar metamers, the sonar-only prediction of the camera flags the member its own occupancy disfavours | yes | yes | yes | yes (+0.344 [0.250, 0.422]): it flags the edited member, not explained by object size alone, and not a belief that varies from scene to scene |
| SharedLatentNet's occupancy is non-inferior to FusionNet's, with both sensors, camera only and sonar only | yes | yes | yes | yes, within the 10% margin; sonar only is slightly worse (+0.0026) |
| A better world representation than FusionNet | — | — | — | not claimed: non-inferiority only |
| The shared state carries camera evidence forward over frames | yes | yes | yes | consistent with it, as a secondary without intervals |
| The shared state carries sonar evidence forward over frames | yes | yes | yes | no, as a secondary: early pings do not help the last frame |
| On single-sensor metamers, adding the other sensor resolves the pair with no harm to either member | yes | yes | yes | yes, as a secondary: −0.274 (camera pairs) and −0.345 (sonar pairs), with a benefit on both members |
| The cross-modal residual detects a partner-mismatched sensor | yes | yes | yes | weakly, as a secondary: AUROC 0.70 (camera → sonar) and 0.62 (sonar → camera) |
| Cross-modal belief revision | not in 9.2 | — | — | left to 9.6 |
| Nothing earlier was modified | yes | yes | yes: the 2,596 protected files are unchanged | the full re-verification of Stages 7–9.1 is deferred at the user's request |
