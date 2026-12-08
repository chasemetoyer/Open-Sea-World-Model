# Stage 9 roadmap: multimodal fusion and cross-modal belief revision

**Status:** Stages 9.1 and 9.2 are complete. Their runs are verified, and their results are in
`research/stage_9_1/README.md` and `research/stage_9_2/README.md`. Stages 9.3–9.8 were built as one integrated campaign
(design at the end of this file, 2026-12-07). Its single test run, under `protocol_v2.json`, is verified, and its
results are in `research/stage_9_integrated/README.md`. The chained final checks across Stages 7–9.8 ran on 2026-12-08
(`research/stage_9_integrated/final_checks.log`). Every verify gives its recorded result, and 427 of 428 unit tests
pass. The one failure, Stage 9.1's strict seed scan on the later protected snapshots, predates the campaign (disclosure
17 of the integrated README).
- The overall status is in `research/stage_9/PROGRESS.md`.
- Stage 8 is complete and frozen: `research/stage_8/`, `research/stage_8_1/` … `research/stage_8_5/`.

This roadmap follows the user's Stage 9 outline. The plan was approved on 2026-12-01.

| study | objective | central question |
|---|---|---|
| 9.1 | Multimodal fusion baselines | Does combining sensors outperform either alone? |
| 9.2 | Shared latent world representation | Can both sensors describe the same underlying object? |
| 9.3 | Adaptive sensory arbitration | Can the model determine which evidence to trust? |
| 9.4 | Joint generative imagination | Can it maintain coherent hypotheses consistent with both sensors? |
| 9.5 | Multimodal future prediction | Can one world state predict future camera frames and sonar returns? |
| 9.6 | Cross-modal belief revision | Can one sense correct an incorrect imagination formed by another? |
| 9.7 | Active multimodal perception | Can it decide what additional evidence to acquire? |
| 9.8 | Integration and scaling | Where do 9.2's limits come from, and does the integrated system work end to end? |

## Goal of Stage 9

Establish whether a world model that combines the camera and the sonar infers the latent scene better than either
sensor alone. The gain must come from scene-specific evidence that each sensor supplies and the other lacks, not merely
from pooling two systems' learned priors.

Then demonstrate the original Open-Sea loop across sensors. `research/hypothesis.md` defines that loop as: hypothesis,
prediction, comparison on what is observed, revision. Across sensors it runs as follows:
- a belief formed from one sensor predicts what the other sensor should return
- the mismatch is detected
- the belief is revised, in both directions

Every outcome is two-sided, and benefit and harm are reported separately (`research/experimental_protocol.md`).
Cross-modality is presented as an extension of the original concept, not as part of it.

**Why Stage 8.5 does not settle this.**
- Stage 8.5 showed complementarity by region. The sonar wins where the camera has not yet looked; the camera wins where
  it sees and the sonar does not, and over each whole box.
- Stage 8.5 also showed that both arbiters sit about 0.10 above a PRIVILEGED family oracle where neither sensor has
  seen. That oracle knows the family templates and, for the sonar, the perfect geometry. So its success shows only that
  the gap closes under those assumptions.
- Whether an unfamiliar object's geometry is identifiable from the real observations is open. Several structures may
  give the same sonar returns, and pixels never seen directly may still be constrained by surrounding observations.
  Stage 9 tests this directly. (See the correction logged in `research/stage_8/PROGRESS.md`.)

## Rules for every Stage 9 study

**Inputs**
- **Public only:**
  - camera: `SensorPacket` frames, validity masks and times
  - sonar: `SonarPacket` images, ranges, bearings, times, pose and `tile_fraction`
  - anything computed from these by public code: `sonar_features`, `coverage_map`, `EvidenceReader` and the frozen
    Stage 7–8 systems
- **Never used as inputs:**
  - `LatentEpisode` fields
  - `AcousticTruth`
  - the Stage 8.5 evidence cells, temporal maps and range bands
  - `noise_seed`
- **A leakage test with a positive control.** Perturbing every forbidden field leaves every output bit-identical,
  including forward-model calls inside inference loops. A deliberately leaky variant must fail the test.

**Predicted observations never reuse the scene's noise**
- **Sonar:** a prediction comes from the hypothesis's geometry (`first_hits`) or a clean (expected) render. It never
  comes from a latent carrying the scene's `noise_seed`.
- **Camera:** a prediction estimates object colour and depth from visible pixels, or integrates them out as
  `SimulatorReferenceV2` does with radiance. It never reads them from the latent.

**New evidence against pooled priors**
- **The mismatch ladder:**

  | control | what the second sensor carries | the step from the row above isolates |
  |---|---|---|
  | removed | nothing (the missing encoding) | — |
  | cross-scene mismatch | another scene of the same family and condition | sonar presence and pooled priors |
  | partner mismatch | the same scene's other shape: same trajectory and draws | position evidence |
  | matched | the true sensor | shape evidence |

- **Controlled reveal:** only the last 0, 1, 3, 6 or 12 sonar pings, or camera frames.
  - **Proposed after 9.1, not yet adopted:** last-k reveals scored at the last frame always include the scored
    observation, so they cannot show evidence accumulating. Later protocols should also reveal the first k and score at
    the last frame.
- **Exact metamer pairs** are built by a pre-registered edit that uses latent geometry only. They are scored pair-level,
  on both members. The original and the edited member are reported separately (benefit and harm). Doubly ambiguous
  pairs are the "should not revise" control.
- **Shared-prior double counting:** every pooling rule has a variant that divides out one copy of the shared prior.
  Calibration (ECE) is reported in the prior-only region.

**Integrity** (as in Stage 8)
- **Seeds:**
  - fresh, scanned in both directions
  - a strict identifier scan that skips the chained `.earlier*` logs by design
  - smoke and pilot seeds only before the freeze
  - no earlier stage's seed literal in any Stage 9 file
- **Protected files:** a snapshot of every Stage 7–8 file before 9.1, now including Stage 8's PROGRESS, its ROADMAP and
  the 8.5 README.
- **Runs:**
  - a power pilot, then the frozen protocol
  - one test run, then `--verify`
  - every earlier `--verify` must still pass
- **Review:** an independent code review by a separately briefed agent.
- **Reporting:**
  - PRIVILEGED references labelled
  - negative results kept
  - JSON holds shares, not counts
  - status given as implemented, executed, verified and scientifically supported
- **Compute:**
  - **9.1:** the MacBook Pro M4 Pro only, with no paid compute.
  - **From 9.2 on, approved by the user on 2026-12-07:** training may run on Modal GPUs, paid with the user's credits.
    - Data generation, test runs and every verify stay on the Mac, so the bit-exact checks hold.
    - The training protocol records the device, the GPU type and the library versions.
  - training batched exactly as recorded
  - numpy renders on 8 workers
  - each test run capped at about 2 h
- **Commits:** only when the user asks.

## 9.1 Multimodal fusion baselines: complete (results in `research/stage_9_1/README.md`)

Does combining the sensors beat either alone, and does the gain come from evidence? The frozen protocol will be
`research/stage_9_1/PROTOCOL.md`.

**Part A: the shared kit** (`src/underwater_fusion.py`), accepted pass or fail before any contrast:
- **Components:**
  - joint scenes, with public-input bundles and the missing-sensor encoding
  - mismatch builders: partner and cross-scene
  - reveal masks
  - the metamer constructor
- **The metamer edits:**
  - **camera:** erase the template pixels hidden by the strip in every frame
  - **sonar:** add canvas pixels behind every ray's first hit in every ping, verified with `first_hits`
  - **doubly ambiguous:** add pixels hidden from both sensors
- **Acceptance:**

  | | criterion |
  |---|---|
  | K1 | every metamer pair is bit-identical in its target sensor, in all three of that sensor's conditions |
  | K2 | the other sensor's packets differ for a pre-set share of pairs |
  | K3 | the leakage tests pass, and their positive control fails |
  | K4 | the mismatch and reveal encodings are exact |

**Part B: systems**
- **FusionNet** (primary):
  - the `PerceptionNet` design with 8 input channels: camera RGB and validity mask, plus sonar mean, max, min and
    coverage
  - trained on the Stage 7.7C broad grammar experience, with sensor, ping and frame dropout in exactly the test encoding
  - three seeds
- **Late fusion over the frozen 7.7E and 8.4 arbiters:**
  - naive product
  - product with one prior copy divided out
  - calibrated pooling
  - gating on public evidence
- **References:**
  - the frozen arbiters and bare broad networks
  - PRIVILEGED: an oracle selector, and gating on the 8.5 evaluator cells (bounds, never inputs)

**Part C: primaries** (two-sided; FusionNet at the nominal pair, optical low and acoustic standard)

| rule | contrast | pixels |
|---|---|---|
| U1 | both sensors − camera only | whole box |
| U2 | both sensors − sonar only | whole box |
| U3 | matched − partner-mismatched sonar | pixels the camera has not yet seen |
| U4 | matched − partner-mismatched camera | camera-advantage region |

The secondaries cover:
- the ladder
- validity checks against the frozen single-sensor networks
- external comparisons with the frozen arbiters
- the late-fusion rules
- ECE
- reveal curves
- metamer pairs
- conditions and families

## 9.2 Shared latent world representation: complete (results in `research/stage_9_2/README.md`)

**Approved** by the user on 2026-12-07 ("Approve, train on Modal"), as written below. The amendment: training runs on
Modal GPUs. Data generation, the test run and every verify stay on the Mac.

**Question.** Can both sensors describe the same underlying object? In 9.2 that means one latent state, built by one
model from either sensor alone, does three things:
1. It predicts the other sensor's actual observations better than the state built from a scene that differs only in
   shape.
2. It lies closer to the state built from the other sensor alone than to that shape-mismatched scene's, beyond what an
   untrained network gets from the shared pixel grid.
3. On exact metamers, its prediction of the other sensor flags the member that its own belief disfavours, in both
   directions. This is the detection half of 9.6.

**Carried over from 9.1**
- **Wording is one-way.** A gain that survives a mismatch is not evidence. But a net harm under the cross-scene control
  does not rule out a prior benefit. Every primary therefore rests on the partner control. It holds the trajectory and
  every draw fixed, so position, colour, depth, the strip, the target strength and the noise all cancel.
- **Reveals.** 9.1's last-k reveals always included the scored frame. 9.2 reveals the first k frames and scores the last
  frame (the proposal under Controlled reveal above).
- **Memory.** FusionNet keeps memory only at 8 × 8, and it scored poorly where the camera had seen before: 0.088 against
  0.009 for pooling, on camera-memory pixels.
  - 9.2 keeps the same backbone, so the occupancy comparison with FusionNet stays like for like. It will likely show the
    same gap.
  - The first-k reveals measure that gap directly.

### Part A: the kit, accepted pass or fail before any contrast

**Reused unchanged** from `src/underwater_fusion.py`, `src/underwater_fusion_kit.py` and `experiments/stage_9_1.py`:
- 9.1's joint scenes and missing-sensor encoding (`pack_inputs`)
- the partner and cross-scene builders
- the metamer constructor

**New.** These go in a new module, because 9.1's `training_presence` is pinned by its training protocol.
- **Encodings:** first-k reveals (`sonar_first{k}`, `camera_first{k}`) and the all-absent encoding `none`.
- **Cross-modal targets:** the scene's actual camera frame on its valid pixels, and its actual sonar features on covered
  pixels.
- **Two-way metamer edits.** 9.1's edits go one way: camera pairs erase hidden pixels, and sonar pairs add shadowed
  ones.
  - 9.2 alternates the direction by pair. Camera pairs also add canvas pixels hidden in every frame, and sonar pairs
    also erase object pixels shadowed in every ping. K1 verifies each pair.
  - Object size then no longer tells which member was edited. L4 and L5 need that.
- **A PRIVILEGED noise floor for camera → sonar:** the true scene's sonar features, averaged over 8 fresh noise draws in
  the same acoustic condition.
  - The display is log-compressed, so a clean render would be a biased floor.
  - It is a bound, never an input.

| | criterion |
|---|---|
| K1–K2 | as in 9.1, on fresh metamer pairs |
| K3 | leakage, covering the new model: every output is bit-identical when the forbidden fields are perturbed, including both sensor heads and the memory states. The leaky positive control fails. |
| K4 | on exact metamers, the blind encoding's outputs and states are bit-identical. This is the sketch's "a single-sensor latent does not separate the pair". It holds by construction, so it is a check, not a result. |
| K5 | the mismatch, reveal and `none` encodings are exact |
| K6 | the training arrays hash to 9.1's stored digests, so the experience is FusionNet's |
| K7 | the floor's noise draws never reuse the scene's `noise_seed` |

### Part B: the model and its training

**SharedLatentNet** is a new model; `src/underwater_models.py` stays frozen.
- **Encoders:** two, each the `PerceptionNet` encoder design (64 → 8 px), with separate weights.
  - camera: RGB and validity mask
  - sonar: mean, max, min and coverage
- **Fusion:** at every scale, the mean over the sensors present in that frame.
  - Presence is public: an all-false mask, or zero coverage.
  - With one sensor present, the fused features are that sensor's encoding. So camera-only and sonar-only encodings
    share one space.
- **The shared latent:** the ConvGRU state at 8 × 8 on the fused codes.
- **Decoders:**
  - **occupancy:** the `PerceptionNet` decoder, with skips from the fused features, as in FusionNet
  - **the two sensors:** one skip-free decoder that reads only the shared state, with an RGB head and a sonar-feature
    head. The state is then the only path from one sensor to the other's prediction, so L1–L3 test one representation.
- **Inputs are public only:** FusionNet's packed inputs, split by sensor.

**Training**
- **Data:** exactly FusionNet's training and validation episodes, regenerated by 9.1's own function (K6).
- **Recipe:** the Stage 7.2 recipe, as in 9.1, with three fresh seeds.
- **Presence patterns,** one drawn per episode and epoch:
  - both, camera only, sonar only, none
  - sonar first k, camera first k (k = 1, 3 or 6)
  - random per-frame dropout
- **Loss:**
  - **occupancy:** binary cross-entropy on every pixel of every frame
  - **each sensor:** squared error on its observed pixels, only on frames where that sensor is withheld from the input.
    A present sensor would simply be copied through, which teaches nothing about the other sensor.
  - **weighting:** each of the three terms is divided by the loss of the training-mean predictor, then they are summed
    with equal weights. The weights are fixed in advance and not tuned.
- **Selection:** the epoch with the lowest validation objective, averaged over both, camera only and sonar only.
- **Negative control:** each seed's untrained initial weights are saved, so each trained seed has its own null.

**References**
- **frozen FusionNet (9.1):** its occupancy, and its camera-only and sonar-only outputs
- **frozen single-sensor networks,** trained separately on the same broad experience: the 7.7C optical and 8.4 acoustic
  networks
- **PRIVILEGED:** the noise floor
- **Not run: the frozen 7.7E and 8.4 arbiters.**
  - Their optical pipeline took most of 9.1's 53 s per scene.
  - The bare 7.7C and 8.4 networks already give separately formed beliefs.

### Part C: data, contrasts and verdicts

- **Scenes:** fresh, as in 9.1.
  - 8 families × 2 shapes × 12 frames, south pose
  - optical clean, low and high × acoustic clean, standard and degraded
- **Metamers:** 64 fresh pairs per kind. 9.1 used 32, but L4 and L5 are shares, so they need more.
- **Primaries:**
  - at the nominal pair (optical low, acoustic standard), over every frame, averaged over the three seeds
  - the scene count comes from the power pilot under the 2 h cap. The pilot sizes L1–L3 only. L4 and L5 depend only on
    the 64 metamer pairs per kind, so that count fixes their precision.
  - intervals: a scene bootstrap with ratio of sums and 9.1's rules for thin regions; a pair bootstrap for metamers

| rule | contrast | measure | where |
|---|---|---|---|
| L1 | camera → sonar: matched − partner camera, camera only in | squared error of the predicted sonar features against the actual ones | the object's acoustic footprint (evaluator-only): observed, mixed or shadow in either partner |
| L2 | sonar → camera: matched − partner sonar, sonar only in | squared error of the predicted RGB against the actual frame | camera-valid pixels of the dilated box |
| L3 | encoding agreement: trained − untrained network, each seed against its own initial weights | share of two-choice trials won. A trial asks whether the camera-only state is closer to its own scene's sonar-only state than to the partner's, and the reverse. | the shared state: cosine similarity after removing each sensor's validation mean, averaged over frames |
| L4 | camera metamers: does the camera-only prediction of the sonar flag the member that its own occupancy disfavours? | share of pairs where the member with the larger sonar residual has the larger camera-only Brier, minus 0.5 | residual over the covered tile; Brier on the difference pixels |
| L5 | sonar metamers: the reverse | the same, with the sensors swapped | residual over the valid camera pixels; Brier on the difference pixels |

**Pre-freeze amendments (2026-12-07).** These were adopted after the independent review of the evaluation runner and
kit. Nothing was frozen yet, and no trained network existed. The rows above stay as approved; where they differ, these
amendments apply.
- **L3's trial is now pair-level.**
  - **The problem:** the two partners share their trajectory and every draw. So in the row's per-anchor trial, the
    state the partners share can decide the outcome. When it does, one partner wins and the other loses, and the share
    sits near 0.5 whatever the encoders learned about shape. A unit-test positive control shows this.
  - **The new trial:** for a sequence i and its partner j, is the true matching more similar in total than the swapped
    one, sim(c_i, s_i) + sim(c_j, s_j) > sim(c_i, s_j) + sim(c_j, s_i)? What the partners share cancels, so only how
    their differences agree across the sensors decides it.
  - **Unchanged:** the contrast (trained − untrained, each seed against its own initial weights), the similarity and
    the state.
  - **Kept as secondaries:** the per-anchor trial, and every agreement reference in both forms.
- **Partner pairs with identical inputs.** Some partner pairs give one sensor bit-identical inputs at the nominal pair.
  Such a pair carries no shape evidence for L1–L3 and dilutes them without bias. The shares are reported. L1–L3 on the
  informative pairs (both sensors' inputs differ) are secondaries.
- **The pilot's floors for L1 and L2 are model-free and small.** They were 2% of the no-input rung's error, which
  depends on the trained model. They are now 0.1% of the error of a constant predictor: each channel's mean of the
  actual observations in the region, over the pilot scenes. It is evaluator-only, because its pixels are the scored
  region.
  - **Why small:** the floor only stops the rule from demanding unbounded precision for an estimate near zero. A floor
    that is large against the effects would pick the smallest scene count exactly when the effects are smallest.
    With a small floor, a pilot that shows no clear effect falls through to the largest count within the 2 h cap.
- **L4 and L5 need an accepted kit.** If K1 or K4 fails for camera (sonar) pairs, L4 (L5) is undefined. A shortfall of
  pairs counts as a K1 failure.
- **Smaller fixes:**
  - `--verify`'s replay check can no longer be fooled by an undefined value
  - the validity check is undefined, not failed, when its interval is undefined
  - the detector's bootstrap uses every replicate
  - PRIVILEGED outputs carry the label in their names
  - the kit's acceptance record holds shares
  - the test run checks the pilot's artifacts against its manifest

- **Verdicts,** as in 9.1:
  - a primary is decided when its 95% interval excludes 0; otherwise it is inconclusive
  - each is judged alone, as in 9.1
- **Wording:**
  - **L1 and L2 negative:** one sensor carries scene-specific shape information that predicts the other sensor's
    observations. Absolute errors are not claims. The camera cannot know the acoustic condition or the target strength,
    and the sonar cannot know colour.
  - **L3 positive:** the two encoders share a latent space beyond what an untrained network gets from the common pixel
    grid. It does not show that the shared state tells which recordings belong together better than two separately
    formed beliefs do. The output-level references below address that.
  - **L4 and L5 positive:** the cross-modal prediction flags the surprising member. This is detection only; revision is
    9.6.
- **Pre-registered qualifiers for L4 and L5.** They decide the wording, not the verdict.
  - **Controls on the same pairs:** the `none` encoding, and the blind sensor taken from another metamer pair. Neither
    knows this scene's object, so their flags show what object size alone does.
  - **Edited member:** the share of pairs whose disfavoured member is the edited one is reported. If it is at least 0.9,
    L4 and L5 are worded as flagging the edited member: the one that departs from the model's typical completion. They
    are not worded as tracking a belief that varies from scene to scene.
  - **Object size:** the share is also reported separately for pairs whose disfavoured member has more object pixels and
    for pairs where it has fewer.
    - L4 and L5 are worded as following the model's belief rather than object size only if both point estimates exceed
      0.5, with at least 10 pairs in each subgroup.
    - The two-way edits make both subgroups possible.
  - **These rules are fixed before training,** because a smoke model's beliefs say nothing about the trained model's.
- **Validity check: occupancy is non-inferior to FusionNet.**
  - **Rule:** at the nominal pair, on the box, for both sensors, camera only and sonar only, the upper 95% bound of
    SharedLatentNet − FusionNet must be below 10% of FusionNet's Brier.
  - **If it fails:** the failure is reported and rules out any "better world representation" wording. It does not
    change L1–L5.

**Secondary**
- **Ladders** for L1 and L2: none, cross-scene, partner, matched.
  - **Sonar → camera:** the magnitudes scale with each object's colour contrast against the water, so the signs carry
    the claim.
  - **Camera → sonar:** also the share of the gap closed between the no-input prediction and the PRIVILEGED floor.
- **Agreement references, on L3's trials:**
  - the model's own decoded camera-only against sonar-only occupancy
  - FusionNet's two single-sensor outputs
  - the 7.7C and 8.4 networks
  - cross-scene and other-family trials
  - an upper reference: within-sensor agreement across conditions (camera low against high, sonar standard against
    degraded)
- **Cross-modal discrepancy as a mismatch detector** (a 9.6 precursor): the public residual's AUROC and paired share,
  matched against partner-mismatched, in both directions.
- **Metamers:**
  - occupancy on the difference pixels, both sensors against the blind one, for SharedLatentNet and FusionNet on the
    same pairs
  - benefit and harm by member
  - the 0.25 bound that any blind system obeys
  - the doubly ambiguous pairs, which are identical by construction
- **First-k reveals:** occupancy at the last frame, with one sensor present throughout and the other for only the first
  0, 1, 3, 6 or 12 frames. Scored on the box, and on the box pixels the camera does not see at the last frame.
- **Occupancy against FusionNet** on 9.1's regions, with ECE.
- **Results by condition pair and family.**

**Link to 9.6**
- The sensor decoders are conditioned on a belief, not on a hypothesis. They serve 9.6's detection step: L4, L5 and the
  discrepancy detector.
- 9.6's learned forward-model variant needs hypothesis → predicted observation, so a decoder that takes an occupancy
  hypothesis. That is left to 9.4, which builds the hypothesis scoring, or to 9.5.

### Files (all new)
- `src/underwater_shared_latent.py`: the model, the presence patterns, the loss and the training loop
- `src/underwater_shared_latent_kit.py`: the two-way metamer edits, the PRIVILEGED noise floor, the regions and the
  L3–L5 statistics
- `experiments/stage_9_2_train.py` and `experiments/stage_9_2.py`, with 9.1's modes
- `experiments/stage_9_2_modal.py`: the Modal side of training (the reproducibility probe, the remote generation of the
  training episodes, one GPU call per seed, spawned by one orchestrating call that survives a lost client). It holds
  no seed literal; everything arrives in inputs staged on the Mac.
- `tests/test_stage_9_2.py`
- `research/stage_9/protected_sha256_before_stage_9_2.json`: every Stage 7–9.1 file except this roadmap and PROGRESS.
  That includes both fusion modules, the 9.1 experiments, tests, research and results, and the 9.1 manifest.
- `research/stage_9_2/`:
  - `PROTOCOL.md`, `training_protocol.json` and `protocol.json`
  - `README.md`
  - `run_all_verifies.sh`, which chains 9.1's
- `results/stage_9_2/<run>/`

### Order of work
1. Implement the module, the kit checks and the tests. Then smoke-train one epoch and smoke-evaluate, on smoke seeds.
2. Get an independent code review of the evaluation runner and kit, and adopt its findings.
   - This moved here from step 3 (2026-12-07). The frozen training protocol pins `src/underwater_shared_latent.py`,
     which the runner also calls, so a fix there after the freeze would break the training verify for good.
3. Take the protected snapshot, freeze the training protocol, train three seeds on Modal and verify the training.
   - The snapshot moved here from step 4 (2026-12-07), so that it covers the training window. `--collect` of a full run
     requires it.
   - The training code had its own independent review before this step.
4. Run the power pilot on smoke seeds and freeze `protocol.json`.
5. Make one test run, then `--verify`.
6. Run the final checks: every unit test, 9.2's verify and the seed scans.
   - The chained verify back to Stage 7 would run 9.1's deferred final checks for the first time.
   - It runs only if you want it.
7. Write the README, then report.

**Estimate:** about 6 h.
- **Training:** about 45–60 min. Two encoders make it about 1.5–2× FusionNet's 10 min per seed.
- **Test run:** about 45 min, without the arbiter pipeline.

## 9.3–9.7 designs

Each later study gets its own protocol after the one before it.

**9.3 Adaptive sensory arbitration**
- **Design:** trust learned from public signals only, such as cross-sensor consistency and each sensor's
  self-consistency.
- **Tests,** under condition shifts and injected faults:
  - frozen camera frames
  - ping dropouts
  - bursts of false returns
  - drift in the sonar gain
- **Measures:** fault-detection AUROC and calibration, against the 7.7E and 8.4 arbiters and the 9.1 rules.

**9.4 Joint generative imagination**
- **Hypotheses:** trajectories (library shape × start × velocity), scored by both sensors.
  - **Camera:** library evidence on camera-valid pixels.
  - **Sonar:** geometry-implied reader classes, through a reader-class confusion table fitted on training episodes
    only. The reader's "first" class behaves like background, so its classes are not equated with geometry.
- **Measures:**
  - posterior coverage of the truth, and entropy
  - on metamers, single-sensor posteriors stay split, and the joint posterior resolves the pair where the other sensor
    sees
- **This builds the scoring engine for 9.6.**

**9.5 Multimodal future prediction**
- **Design:** one state forecasts future camera frames (extending the RGB outputs of the 7.4-v2 forecaster), future
  sonar features and occupancy.
- **Comparisons:**
  - the per-sensor forecasters (7.4-v2, 8.3), persistence and the PRIVILEGED roll-forwards
  - cross-modal forecasting: camera history to the next sonar, and the reverse

**9.6 Cross-modal belief revision (the central experiment)**
- **Traps by construction,** every pair scored on both members:
  - **camera wrong:** camera metamers. The camera sees A and B identically, but they differ under the strip, where the
    sonar sees the difference.
  - **sonar wrong (the reverse):** sonar metamers. They differ only in the always-shadowed back, which the camera sees.
- **Controls:**
  - doubly ambiguous pairs, which should not revise
  - B outside the hypothesis library: detection without discovery, as in Stage 7.6
  - the mismatched-sensor ladder: no improvement, and the conflict flagged
- **The loop:**
  1. Take sensor 1's top K trajectory hypotheses, with K pre-registered.
  2. Predict sensor 2's geometry-implied evidence, plus the clean expected return, which also feeds the figures.
  3. Compare with the actual sensor 2 under the calibrated likelihood. The discrepancy score is the detection signal.
  4. Revise.
     - persistent: over the K hypotheses only
     - regenerative: also draws proposals from sensor 2's own library posterior, so the disfavoured member can enter
- **Primaries** (pair-level, on the pixels where the two members differ):

  | rule | measure |
  |---|---|
  | R1 | revised − sensor-1-only Brier on camera-wrong pairs (H4: revision beats commitment) |
  | R2 | the same on sonar-wrong pairs |
  | R3 | the same on doubly ambiguous pairs (harm if positive) |
  | R4 | the detection AUROC of the discrepancy score |

- **Secondary:**
  - confident error before revision (H3)
  - the benefit and harm split
  - dose–response over revealed pings and frames
  - persistent against regenerative
  - conditions
  - the known sensor model against a learned forward model: hypothesis-conditioned, from 9.4 or 9.5. 9.2's
    belief-conditioned decoders feed only the detection step.
- **Figures,** in both directions: the hypothesis, the predicted against the actual return, and the revised belief.

**9.7 Active multimodal perception**
- **Actions:** choose the next sonar pose or heading (the 8.1 `SONAR_POSES`), or wait for the strip to move.
- **Selection:** expected information gain under the 9.4 joint posterior.
- **Comparisons:** random and fixed policies, and a PRIVILEGED oracle, on belief improvement per action within a budget.
- **Earlier code:** the 9×9 information-gain code of Stages 4–6 does not transfer, but its designs and metrics do.

**Order:** 9.1 through 9.7 as listed. 9.6 needs 9.4's joint scoring. A hypothesis-conditioned learned forward model
from 9.4 or 9.5 adds a secondary variant to 9.6. 9.2's cross-modal decoders add a learned discrepancy to its detection
step.

## Integrated Stages 9.3–9.8: one campaign (design of 2026-12-07)

On 2026-12-07 the user asked for Stages 9.3–9.8 to be built as one system: components implemented and connected
first, then the integrated model trained, then one comprehensive confirmatory evaluation. "Do not stop for approval
between stages." This section supersedes the separate 9.3–9.7 protocols planned above. Those designs stay as the
record of what was planned.

### Interpretations, stated before any code

- **9.3 is folded in** as the arbitration component. It was designed but never run.
- **One campaign, one stage directory:** `stage_9_integrated` (under `research/`, `results/` and `experiments/`), plus
  new modules `src/underwater_world_*.py`. No intermediate research stages. No earlier file is edited.
- **Development checks, not per-component campaigns:**
  - unit tests, integration tests and smoke runs (smoke seeds only) during implementation
  - one power pilot (smoke seeds), one frozen protocol, one test run and one `--verify`
- **Compute:**
  - **Modal:** only for training the learned trunk. Hard cap for the whole campaign: **$3.00** of Modal time (L4 at
    about $0.80 an hour, so about 3.75 GPU-hours). That is the order of magnitude authorized for 9.2's training.
  - **Tracking:** every Modal run records its wall time and its estimated cost.
  - **Over the cap:** if a planned run would push the projected total past the cap, variants are dropped, never
    added.
  - **The Mac:** data generation, calibration fits, the evaluation, every verify and the demo.
- **Deferred:** the historical Stage 7–9.2 regression chain runs once, after the campaign.

### The integrated model

1. **The learned trunk (9.2 generalized).**
   - **Architecture:** SharedLatentNet's encoders, mean fusion, ConvGRU shared state, occupancy decoder and skip-free
     sensor decoder.
   - **Added: K multiple-choice hypothesis heads** with head scores, trained by relaxed winner-take-all. Each head is
     an alternative completion of the object at the current frame. This is the collapse-resistant generator Stage 7
     recommended after the CVAE collapsed (7.3).
   - **Training data:** 9.1's joint grammar episodes, the same experience 9.2 had.
2. **Explicit world hypotheses (9.4).**
   - **A hypothesis** is one rigid moving object: a shape mask on a canvas of side S, at an offset in it, plus a start
     position and a velocity. The whole trajectory follows from the simulator's own transition rule (constant velocity,
     reflection at the canvas limits). So a hypothesis covers geometry, position and motion together.
   - **Proposal sources:**
     - evidence construction in object coordinates: visible parts from the trunk and sonar-observed surfaces, with
       motion from 7.7A's `estimate_offsets`
     - 7.7B closure completions
     - 7.7C broad-library alignment
     - the learned heads
     - local edits that add or erase blobs in unobserved or discrepant pixels
     - motion alternatives
   - **Proposals define the support only.**
     - A hypothesis's weight is structural prior × camera likelihood × sonar likelihood.
     - No network posterior is ever used as a weight, so neither the evidence nor the shared prior is counted twice.
   - **Shapes are not restricted to a catalog.** The library is one proposal source among several.
3. **Known sensor models: prior-free, and exactly invariant on metamers.**
   - **Camera:** linear image formation.
     - The object, background and occluder radiances are profiled by least squares.
     - The strip is composited before the blur, from the public validity mask.
     - The blur σ is on a grid derived from the training-optics range (scattering × turbidity, 0 to 2.4). The test
       conditions' values are never used.
     - Gaussian concentrated likelihood on valid pixels, with a noise floor fitted on validation.
   - **Sonar:**
     - exact per-ray first hits, from per-pose crossing tables. A unit test checks them against `first_hits`.
     - per-pixel acoustic region codes (outside, observed, lit, mixed, shadow). For the true occupancy they must equal
       `acoustic_regions(truth)` bit for bit.
     - a table of P(EvidenceReader class | region), fitted on training episodes only, at each of the three poses
4. **Arbitration (9.3).**
   - **Fault probability:** per frame and per ping, from public signals only:
     - self-consistency: frame-to-frame change and echo-energy statistics
     - cross-consistency: surprise under the belief's own predictive distribution
   - **The model:** logistic, trained on training episodes with injected faults:
     - frozen camera frames
     - ping dropouts
     - bursts of false returns
     - sonar gain drift
   - **Use:** the likelihood becomes the robust mixture (1 − ε)·L + ε·L_null.
   - **References:** trivial detectors (exact frame equality, near-zero echo energy) are reported alongside, so the
     learned detector's AUROC can be read.
   - **Test faults:** each fault type is tested on parameter ranges wider than the training ranges. The remaining
     in-distribution share is disclosed.
5. **Revision (9.6).** For each new observation:
   1. predict it under each hypothesis
   2. compare with what arrived
   3. reweight
   4. reject, modify or regenerate:
      - **reject:** weight falls
      - **modify:** local edits at the discrepant pixels
      - **regenerate:** new proposals from all the evidence so far, when the best hypothesis's surprise exceeds a
        validation threshold or the effective sample size collapses

   Hypotheses within a likelihood tie band of the best are never pruned, so indistinguishable alternatives survive.
6. **Imagination (9.5).**
   - **Per-hypothesis roll-forwards** predict, per hypothesis:
     - future positions, including canvas-margin alternatives where a wall bounce is ambiguous
     - future camera frames, from the fitted radiances and the strip extrapolated from past masks
     - future sonar region and reader-class distributions
     - future occupancy
   - **The predictive** is their mixture.
   - **No future observation is read.**
7. **Active perception (9.7).**
   - **Actions:** for each ping, a pose from the 8.1 `SONAR_POSES`.
   - **Selection:** expected information gain, the mutual information between the hypothesis and the predicted reader
     classes.
   - **Comparisons,** under equal ping budgets: fixed south, random, round robin, and a PRIVILEGED oracle that chooses
     using the truth.
   - **The simulator extension:** per-pose renders, composed per ping. The frozen renderers are called unchanged.
   - **The support is the same under every policy.** The trunk reads the camera only, and sonar from any pose enters
     through pose-aware evidence construction and the likelihood. So no policy gets better proposals than another.

**Determinism.** Inference makes no random draws. Any tie-break is keyed on the public inputs only, never on a sequence
index, member or label. Otherwise the two members of a double metamer could be told apart artificially.

**Calibration artifacts:**
- **What:**
  - the reader tables
  - the temperatures
  - the noise floor
  - the prior parameters
  - the reliability model
  - the regeneration threshold
  - the tie band
- **Where they come from:** training and validation episodes only. Validation metamers come from validation shapes and
  draws.
- **When they are fixed:** they are hashed and pinned before the pilot.
- **Disclosed:** validation covers only 20 px canvases with cardinal motion.

### 9.8: bounded scaling arms

- **Trunk arms.** Each is retrained here with the same heads and loss:

  | arm | width | shared state | schedule |
  |---|---|---|---|
  | original | 32 | 8 × 8 | short |
  | wide | 64 | 8 × 8 | short |
  | hires | 32 | 16 × 16 | short |
  | long | 32 | 8 × 8 | 3 × short |

- **Selection:** one seed per arm, on validation:
  - acoustic retention (9.2's first-k reveals)
  - box Brier
  - head coverage of the true shape

  Three seeds are trained for the chosen arm only.
- **The non-parametric arm:** the engine's explicit object-centric evidence memory, at inference only.
- **The frozen 9.2 checkpoints** are an external anchor, not an arm, because they lack the heads.
- **The question:** does 9.2's acoustic memory limitation come from capacity (wide), latent resolution (hires),
  training duration (long) or the memory architecture (explicit memory)? Size is not assumed to fix it.

### Telling revision from re-reconstruction

With stored evidence and a fixed support, sequential Bayes equals batch inference. So revision is shown only where the
two can differ:
- **Injected wrong belief:** the engine is committed to a wrong hypothesis mid-sequence, then evidence streams in. Its
  recovery is compared with batch inference from scratch on the same evidence. Batch never starts wrong.
- **Agreeing-evidence counterfactual:** when sensor 2 agrees with the committed belief, the belief should barely
  change.
- **Locality:** a revision should be concentrated on the pixels where the hypotheses disagree.
- **Equal compute:** revision and batch, at the same number of hypothesis evaluations.
- **Belief-state-only variant:** raw past observations are discarded after each step, the 7.5 decoy lesson.

### Primaries

All six are for the integrated engine at the nominal pair (optical low, acoustic standard). They are two-sided, with
scene-bootstrap intervals.

| rule | contrast | pixels |
|---|---|---|
| R1 | camera wrong: revised − camera-committed Brier after the sonar arrives (camera metamers, pair-level, both members) | difference pixels |
| R2 | sonar wrong: revised − sonar-committed Brier after the camera arrives (sonar metamers, pair-level) | difference pixels |
| R3 | doubly ambiguous: revised − committed Brier (harm if positive) | difference pixels |
| R4 | detection AUROC of the discrepancy score; positive = the member the committed belief disfavours | one score per trial |
| R5 | acoustic retention: last-frame Brier, sonar for the first 3 frames − sonar never (9.2's reveal cells and scoring, imported by name) | 9.2's reveal region |
| R6 | recovery cost: revised after an injected wrong belief − batch from scratch, last-frame Brier | box |

**Pre-freeze amendments (2026-12-08).** These were adopted during development and after the independent code review,
before the power pilot. No test data existed. The table above stays as designed; where they differ, these amendments
apply. The reasons are in `research/stage_9_integrated/PROTOCOL.md` (deviations, the code review and the pre-freeze
changes).
- **R4** is the within-pair share of pairs where the unweighted surprise is larger for the disfavoured member (null
  0.5), not a pooled AUROC. The two kinds' surprises are in different units. The arbitration-weighted surprise is a
  secondary.
- **R5's region** is `camera_unseen_now`: the box pixels the camera does not see at the last frame.
- **R6 = injected wrong − injected right.** Batch from scratch is a secondary: wrong − batch mixes the cost of the wrong
  belief with the cost of the belief-state pipeline. R6 is read with the lineage trace and is never read as "a wrong
  belief helps".
- **Intervals:** a scene bootstrap for R5 and R6, a pair bootstrap for R1–R4.
- **Verdict gates:** an effect floor per primary, at least 99% of bootstrap replicates defined, and K1 for R1–R4.

**Amendment 1 (2026-12-08), after the first test run failed and before any outcome existed.** The first test run, under
`protocol.json`, stopped on a camera-only belief with no hypothesis. The re-freeze is `protocol_v2.json`, with the same
seeds; the reasons are in `research/stage_9_integrated/AMENDMENT_1.md`. The primaries, seeds and checkpoints are
unchanged. What changed:
- **The engine** now predicts the empty scene from an empty support.
- **The runner** records support sizes and reports the empty shares.
- **The cross-modal secondary** gains an estimate restricted to sequences where both camera-only beliefs hold a
  hypothesis.
- **R1–R4 and the active contrasts gain restricted estimates.** R1–R4 are recomputed over pairs whose every commit
  holds a hypothesis, and the active contrasts over sequences where every policy's belief holds one. They were added
  after the new pilot showed how often supports are empty, on pilot data only. R1–R4 are read with them; the verdicts
  stay the frozen ones, over every pair.
- **The re-freeze:** `protocol_v2.json` was frozen at 06:47 EST, after calibration v3 and the third pilot
  (`pilot_20261208_c`) and its verify.

### Secondaries

**The measures the user listed:**
- multimodal reconstruction
- cross-modal prediction
- optical and acoustic retention
- unfamiliar-object generalization (by family)
- hypothesis coverage and structural coherence
- double-metamer calibration:
  - the level of p on the difference pixels, against the pair-level optimum of 0.5
  - whether both completions are in the support with non-negligible mass
- future world-state prediction
- recovery from injected wrong beliefs
- robustness to conflicting, missing and degraded inputs
- active-perception efficiency
- end-to-end compute

**Further:**
- the revision tests above
- the current-ping-only likelihood ablation, which separates explicit memory from a stronger sonar model
- the 9.8 arms

### Systems

- **Baselines:** frozen late fusion (9.1), FusionNet (9.1), SharedLatentNet (9.2), and the selected trunk alone.
- **Inference-time ablations:**
  - memory: current-frame likelihood only
  - imagination: no learned heads, closure or library
  - arbitration: ε = 0
  - regeneration: persistent support
  - active perception: fixed and random policies
  - belief state only
- **Independently trained controls** only where a causal claim needs one.

### Order of work (risk first)

1. This section, a PROGRESS entry, and the protected snapshot of every Stage 7–9.2 file.
2. **The sonar geometry engine,** with two exact gates:
   - per-ray ranges equal to `first_hits`
   - region codes for the true occupancy equal to `acoustic_regions(truth)`
3. **The camera model,** with its gate: bit-identical log-likelihoods across metamer members, for both sensors.
4. **The belief engine,** with the frozen 9.2 SharedLatentNet as a stand-in trunk plus evidence construction. A smoke run
   on validation metamers measures:
   - R1 and R2's direction
   - the double split
   - seconds per sequence, which sets the counts
5. **The trunk training script and a new Modal script,** written in parallel with step 4. 9.2's Modal script is pinned
   and never edited. Then the one-seed sweep of the arms runs in the background.
6. **Arbitration, imagination and active perception.** Trunk outputs are cached per sequence and encoding, so the
   ablations cost no new network passes.
7. **The closing steps:**
   - the full-engine leakage test, with its positive control
   - an independent code review
   - the pilot and the freeze
   - one test run and its `--verify`
   - the report, the figures, the demo and the Stage 10 snapshot
