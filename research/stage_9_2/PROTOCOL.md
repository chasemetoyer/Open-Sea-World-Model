# Stage 9.2 protocol: a shared latent world representation

**Status: FROZEN.** Written before any test data of this study existed. `protocol.json` was frozen at 22:24:49 EST
on 2026-12-07 (sha256 `3dc517b1…`), after the power pilot and before the single test run. There are two
freezes:
1. **`training_protocol.json`**, 21:32 EST on 2026-12-07 (sha256 `8bf95f23…`), before any SharedLatentNet
   training of the study. It pins:
   - `src/underwater_shared_latent.py`, `experiments/stage_9_2_train.py` and `experiments/stage_9_2_modal.py`
   - the data, the recipe, the presence patterns, the loss and its scales, the selection rule and the compute block
2. **`protocol.json`.** The runner refuses to run if its settings differ from this file. It pins the SHA-256 of:
   - **the analysis code:** `src/underwater_shared_latent.py`, `src/underwater_shared_latent_kit.py`,
     `src/underwater_fusion.py`, `src/underwater_fusion_kit.py`, `experiments/stage_9_2.py` and
     `experiments/stage_9_2_train.py`. The runner also checks, at every settings build, that the training code still
     hashes to the training protocol's pins.
   - **every frozen input:**
     - the Stage 9.1 training protocol, dataset digests, artifact manifest and the three FusionNet checkpoints
     - the three Stage 7.7C `v2_broad` checkpoints
     - the Stage 8.4 broad checkpoints, calibration, dataset digests, artifact manifest and protocol used
     - the Stage 9.2 training run's artifact manifest, protocol used and three checkpoints
   - **the protected-file snapshot** `research/stage_9/protected_sha256_before_stage_9_2.json`: 2,596 files,
     all of Stages 7 to 9.1
   - **the power pilot's `pilot.json` and artifact manifest.** The test scene count is read from `pilot.json`, so no code
     changes between the pilot and the test run.

**Authorization.** The user approved Stage 9.2 on 2026-12-07: "Approve, train on Modal".
- The design is Stage 9.2 in `research/stage_9/ROADMAP.md`.
- **Compute:** training runs on Modal GPUs (an NVIDIA L4), paid with the user's credits. Data generation, the pilot,
  the test run and every verify run on the Mac.
- Not authorized: any other external compute, and commits unless the user asks.

## Question

Can both sensors describe the same underlying object? One latent state, built by one model from either sensor alone, is
asked three things:
1. **L1, L2:** does it predict the other sensor's actual observations better than the state built from a scene that
   differs only in shape?
2. **L3:** does it lie closer to the state built from the other sensor alone than to that shape-mismatched scene's,
   beyond what an untrained network gets from the shared pixel grid?
3. **L4, L5:** on exact metamers, does its prediction of the other sensor flag the member that its own belief
   disfavours, in both directions? This is the detection half of 9.6.

Neither sensor is assumed to be better, and every contrast is two-sided.

## Systems (public inputs only)

**SharedLatentNet** (primary): three networks, from seeds `SHARED_SEEDS_9_2` of the frozen training run.
- **Architecture** (603,879 parameters):
  - two encoders of the Stage 7.2 PerceptionNet encoder design, with separate weights: camera RGB and validity mask;
    sonar mean, max and min (`sonar_features`) and the coverage map
  - at every scale, the mean over the sensors present in that frame. With one sensor present, the fused features are
    that sensor's encoding, so camera-only and sonar-only encodings share one space.
  - the shared latent: one ConvGRU state at 8 × 8
  - the PerceptionNet occupancy decoder with skips from the fused features, as in FusionNet
  - one skip-free sensor decoder that reads only the shared state, with an RGB head and a sonar-feature head. The state
    is the only path from one sensor to the other's prediction.
- **Presence is public:** read from the inputs. An all-false validity mask means no camera frame; zero coverage means no
  ping. These are FusionNet's packed inputs (`pack_inputs`, unchanged).
- **Training** (`training_protocol.json`):
  - **data:** Stage 9.1's training and validation episodes exactly. K6: every array hashes to 9.1's stored digests.
  - **recipe:** the Stage 7.2 recipe: 15 epochs, batch 16, AdamW at 0.002 with cosine decay, weight decay 1e-4,
    gradient clip 1.0
  - **presence patterns,** one per episode and epoch: both, camera only, sonar only, none, sonar first k, camera first k
    (k = 1, 3, 6), and random per-frame dropout
  - **loss:** occupancy binary cross-entropy on every pixel of every frame; each sensor's squared error on its observed
    pixels, only on frames where that sensor is withheld. Each term is divided by the loss of the training-mean
    predictor, and the three are summed with equal weights fixed in advance.
  - **selection:** the epoch with the lowest validation objective, averaged over both, camera only and sonar only. A
    non-finite objective never wins, ties go to the earliest epoch, and training fails if no epoch is finite.
  - **null:** each seed's untrained initial weights are saved in its checkpoint, so each trained seed has its own L3
    null.

**SharedLatentNet encodings,** per sequence:

| encoding | camera | sonar |
|---|---|---|
| shared | true | true, at each of the 9 condition pairs |
| shared_camera_only | true, at each optical condition | missing |
| shared_sonar_only | missing | true, at each acoustic condition |
| shared_none | missing | missing |
| shared_cross_camera_only | the next scene's, nominal | missing |
| shared_cross_sonar_only | missing | the next scene's, nominal |
| shared_sonar_first{k}, k = 1, 3, 6 | true, nominal | the first k pings only, nominal |
| shared_camera_first{k}, k = 1, 3, 6 | the first k frames only, nominal | true, nominal |
| initial_camera_only, initial_sonar_only | as camera only and sonar only at the nominal condition, with each seed's untrained weights | |

- **Partner mismatch:** the same scene's other shape slot of the family, with the same trajectory and draws. A
  partner-mismatched prediction is the partner sequence's own single-sensor prediction.
- **Cross-scene mismatch:** the same family and shape slot in the next test scene, (i + 1) mod N, at the nominal
  conditions.
- **Batching:** one batch per group of the scene's 16 sequences, in (family, slot) order; metamer members in batches of
  two (A, B). On MPS, so replays reproduce.

**References**
- **FusionNet** (Stage 9.1, frozen): fusion at the 9 condition pairs, camera only at the 3 optical conditions, sonar only
  at the 3 acoustic conditions. The occupancy reference and the validity check.
- **The frozen single-sensor networks,** trained separately on the same broad experience: Stage 7.7C `v2_broad` (camera,
  nominal optical) and Stage 8.4 broad (sonar, nominal acoustic), instance i with instance i. Agreement references.
- **PRIVILEGED, a bound and never an input:** the noise floor for camera → sonar. The predictor is the true scene's sonar
  features at the nominal acoustic condition, averaged over 8 fresh noise draws (`FLOOR_SEED_9_2`). Its squared error is
  scaled by 8/9, which removes the extra variance of a finite mean. K7: the draws never reuse the scene's `noise_seed`.
- **Not run:** the Stage 7.7E and 8.4 arbiters. Their optical pipeline took most of 9.1's 53 s per scene, and the bare
  7.7C and 8.4 networks already give separately formed beliefs.

## Scenes, conditions, regions

- **Scenes:** as Stage 9.1, on the fresh `TEST_SEED_9_2` and `TEST_SHAPES_SEED_9_2`: eight families × 2 shapes × 12
  frames, south pose.
- **Conditions:** optical clean, low and high × acoustic clean, standard and degraded. The nominal pair is optical low,
  acoustic standard.
- **Regions** (evaluator-only, for scoring only):
  - **L1:** the object's acoustic footprint: pixels whose true acoustic region is observed, mixed or shadow in the
    sequence or its partner, every frame
  - **L2:** the camera-valid pixels (nominal optical condition) of the dilated object box (Stage 7.7A categories ≠ 0 at
    dilation 2), every frame
  - **the detector's residuals** are public: the covered tile for camera → sonar, the valid camera pixels for sonar →
    camera
  - **occupancy:** 9.1's regions (the box, `camera_not_yet`, prior only and the Stage 8.5 primary regions), plus
    `camera_unseen_now`: box pixels the camera does not see at the frame
  - reveals score the last frame (frame 11) only

## Metrics and statistics

- **L1, L2:** squared error summed over the region and the three channels, averaged over the networks, ratio of sums
  over sequences and scenes. Rungs: matched, partner, cross-scene and none.
- **L3:** pair-level matching trials (`pair_trials`). For a sequence i and its partner j, is the true matching of
  camera-only and sonar-only states more similar in total than the swapped one, sim(c_i, s_i) + sim(c_j, s_j) >
  sim(c_i, s_j) + sim(c_j, s_i)?
  - sim is the cosine of the states after removing each network's validation mean of that encoding, per frame, averaged
    over frames.
  - The trial is computed as the sign of ⟨c_i − c_j, s_i − s_j⟩, which equals the difference of the two sides up to a
    positive factor. What the partners share cancels, and a pair whose inputs to one sensor are bit-identical is an
    exact tie (0.5).
  - The trial is symmetric, so each partner pair enters once per member: twice, with one value. The intervals resample
    scenes, so this adds no false precision.
  - The measure is the share of trials won by the trained networks minus the share won by each seed's own untrained
    weights, averaged over the networks.
  - This replaces the roadmap's per-anchor trial (a pre-freeze amendment; see the deviations below). The per-anchor
    trial is a secondary.
- **L4, L5,** per metamer pair, from the blind encoding (camera only for camera pairs, sonar only for sonar pairs):
  - its prediction of the other sensor, as a squared-error residual against each member's actual observation: sonar
    features on the covered tile for camera pairs, RGB on the member's valid camera pixels for sonar pairs
  - its occupancy Brier on the difference pixels, for each member
  - both averaged over the networks before taking signs
  - flag score (1 + sign Δresidual × sign ΔBrier) / 2; L = mean score − 0.5
- **Brier:** plain Brier, ratio of sums; each pixel's squared error is averaged over the networks.
- **Intervals:** a scene bootstrap with 2,000 replicates, 95% percentile, seed `BOOTSTRAP_SEED_9_2`. Metamers use a pair
  bootstrap.
- **Verdicts:** a primary is decided when its 95% interval excludes 0, else inconclusive. It is undefined when fewer
  than 10 scenes have pixels, when fewer than 99% of the replicates are defined, or (L4, L5) with fewer than 10 pairs
  or when the kit's K1 or K4 fails for that kind (a shortfall of pairs counts as a K1 failure).
- **ECE:** 10 equal-width bins at the nominal pair, for SharedLatentNet and FusionNet with both sensors, camera only and
  sonar only. Regions: the box, `camera_not_yet` and prior only.

## Contrasts and verdicts

**Primaries** (SharedLatentNet at the nominal pair, two-sided, each judged alone):

| rule | contrast | where | negative means | positive means |
|---|---|---|---|---|
| L1 | camera → sonar: matched − partner camera, camera only in | the acoustic footprint | matched camera predicts the sonar better | partner camera predicts it better |
| L2 | sonar → camera: matched − partner sonar, sonar only in | camera-valid box pixels | matched sonar predicts the camera better | partner sonar predicts it better |
| L3 | encoding agreement: trained − untrained, each seed against its own initial weights | the shared state | the untrained encodings agree more | the trained encodings agree more |
| L4 | camera metamers: does the camera-only prediction of the sonar flag the member its own occupancy disfavours? | covered tile; difference pixels | it flags the favoured member | it flags the disfavoured member |
| L5 | sonar metamers: the reverse | valid camera pixels; difference pixels | it flags the favoured member | it flags the disfavoured member |

**Wording** (frozen):
- **Every claim** names its contrast, region, condition pair and system.
- **L1 and L2 negative:** one sensor carries scene-specific shape information that predicts the other sensor's
  observations. Absolute errors are not claims: the camera cannot know the acoustic condition or the target strength,
  and the sonar cannot know colour.
- **L3 positive:** the two encoders share a latent space beyond what an untrained network gets from the common pixel
  grid. It does not show that the shared state tells which recordings belong together better than two separately formed
  beliefs do; the output-level references address that.
- **L4 and L5 positive:** the cross-modal prediction flags the surprising member. This is detection only; revision is
  9.6.
- **One-way wording, from 9.1.** A gain that survives a mismatch is not evidence, but a net harm under the cross-scene
  control does not rule out a prior benefit. Every primary therefore rests on the partner control, which holds the
  trajectory and every draw fixed.

**Pre-registered qualifiers for L4 and L5.** They decide the wording, not the verdict.
- **Controls on the same pairs:** the `none` encoding, and the blind sensor taken from the next pair of the same kind.
  Neither knows this scene's object, so their flags show what object size alone does.
- **Edited member:** if at least 0.9 of the pairs' disfavoured members are the edited ones, L4 and L5 are worded as
  flagging the edited member, the one that departs from the model's typical completion. They are not worded as tracking
  a belief that varies from scene to scene.
- **Object size:** the flag share is reported separately for pairs whose disfavoured member has more object pixels and
  for pairs where it has fewer. L4 and L5 are worded as following the model's belief rather than object size only if
  both shares exceed 0.5, with at least 10 pairs in each subgroup.

**Validity check: occupancy non-inferior to FusionNet.** At the nominal pair, on the box, for both sensors, camera only
and sonar only, the upper 95% bound of SharedLatentNet − FusionNet must be below 10% of FusionNet's Brier. If it fails,
the failure is reported and no "better world representation" wording is used. L1–L5 are unchanged. The check is
undefined, not failed, when an interval is undefined.

**Secondaries** (no multiplicity correction):
- **the ladders** for L1 and L2: none, cross-scene, partner, matched, with a model-free constant predictor (each
  channel's mean of the actual observations in the region; evaluator-only, because its pixels are the scored region).
  For camera → sonar, also the PRIVILEGED floor and the share of the gap it closes between the no-input prediction and
  the floor (`floor_PRIVILEGED`, `gap_closed_share_PRIVILEGED`).
- **L3's per-anchor trial** (the roadmap's form): is c_i closer to s_i than to s_j, and is s_i closer to c_i than to
  c_j? The same contrast.
- **partner pairs with identical inputs:** the shares of sequences whose partner's sonar (camera) inputs at the nominal
  pair are bit-identical. Such a pair carries no shape evidence for L1–L3 and dilutes them without bias. L1, L2 and L3
  are also reported on the informative pairs, where both sensors' inputs differ.
- **agreement references,** in the pair-level and the per-anchor form: the decoded camera-only against sonar-only
  occupancy of SharedLatentNet, FusionNet and the frozen networks (similarity: the negative mean squared difference);
  cross-scene and other-family trials; the upper reference, within-sensor agreement across conditions (camera low
  against high, sonar standard against degraded)
- **the cross-modal mismatch detector** (a 9.6 precursor): the public residual of the matched against the
  partner-mismatched prediction, in both directions, as an AUROC (positive = mismatched; scene bootstrap over every
  replicate) and a paired share
- **metamers:** occupancy on the difference pixels, both sensors against the blind encoding, for SharedLatentNet and
  FusionNet on the same pairs; benefit and harm by member; the doubly ambiguous pairs, identical by construction
- **first-k reveals:** occupancy at the last frame, with one sensor present throughout and the other for only the first
  0, 1, 3, 6 or 12 frames, on the box and on `camera_unseen_now`
- **occupancy against FusionNet** on 9.1's regions, with ECE
- results by condition pair and family

## Kit acceptance, in the run

The run builds a fresh metamer set on `METAMER_SEED_9_2` and `METAMER_SHAPES_SEED_9_2`: 64 pairs per kind.
- **Rules:** `src/underwater_shared_latent_kit.py` `two_way_pair`. Direction 0 is Stage 9.1's rule, direction 1 the
  reverse: camera pairs erase hidden pixels or add canvas pixels hidden in every frame; sonar pairs add shadowed pixels
  or erase object pixels shadowed in every ping. Pair p has direction p mod 2. Doubly ambiguous pairs keep 9.1's rule.
- **Draws:** as Stage 9.1; a reversible kind's direction d takes draw 2j + d with base template j.

| | criterion |
|---|---|
| K1 | every pair is bit-identical in its target sensor(s), in all three conditions |
| K2 | the other sensor differs at the nominal condition for ≥ 90% of camera and sonar pairs |
| K3 | leakage: every network output, including both sensor heads and the states, is bit-identical when every forbidden latent field is perturbed; a leaky positive control fails (unit tests on a real unit-test scene) |
| K4 | on exact metamers, every SharedLatentNet output under the blind encoding (occupancy, both sensor heads, states) is bit-identical on both members. It holds by construction, so it is a check, not a result. |
| K5 | the mismatch, reveal and `none` encodings are exact (unit tests) |
| K6 | the training arrays hash to Stage 9.1's stored digests (training) |
| K7 | the floor's noise draws never reuse the scene's `noise_seed` (unit test) |

If K1, K2 or K4 fail in the run, the run records it and the metamer secondaries are not interpreted. If K1 or K4 fails
for camera (sonar) pairs, L4 (L5) is undefined. L1–L3 do not use the metamers. `kit_acceptance.json` records the
acceptance and rejection shares of the candidates examined.

## Power pilot

Run on the pilot smoke seeds (the `pilot` entries of `SMOKE_SEEDS_9_2`): 24 scenes and 8 metamer pairs per kind.
- **Candidates:** 48, 96, 144, 192 and 240 scenes, with a 120-minute cap. 20 minutes are reserved for the context and
  the metamers, so the scenes get 100.
- **Precision rule:** each of L1–L3 must meet it. L4 and L5 are fixed by their 64 pairs per kind.
  - **Eligibility:** a defined pilot verdict: pixels in at least 10 pilot scenes, and at least 99% of the replicates
    defined.
  - **Threshold:** half-width × √(24 / N) ≤ max(0.25 |estimate|, floor).
  - **Floors:** for L1 and L2, 0.1% of the mean squared error of a model-free constant predictor (evaluator-only); for
    L3, 0.02. They only stop an unbounded demand for precision near zero.
- **Choice:** the smallest candidate within the cap at which all three meet the rule; else the largest within the cap.
  If no candidate is within the cap, the smallest, and `pilot.json` flags it.

**The pilot as run** (`results/stage_9_2/pilot_20261207`, 22:07–22:17 EST on 2026-12-07, pilot smoke seeds, MPS). Its verify passes: 14 artifacts, the summary rebuilds from the
raw sums, all 24 scenes' data regenerate bit for bit, a two-scene replay differs by 0.0, the metamers regenerate
and the kit is accepted, and the 2,596 protected files are unchanged.
- **Timing:** 21.0 s per scene, so every candidate is within the cap: 48 scenes take 17 minutes and 240 take 84.
- **Each primary in the pilot:**

  | primary | scenes with pixels | estimate | half-width at 24 scenes | floor | meets the rule at 48 scenes |
  |---|---|---|---|---|---|
  | L1 | 24/24 | −0.00519 | 0.00102 | 1.85 × 10⁻⁵ | yes |
  | L2 | 24/24 | −0.00845 | 0.00111 | 5.44 × 10⁻⁵ | yes |
  | L3 | 24/24 | +0.408 | 0.0703 | 0.02 | yes |

- **Choice:** all three meet the rule at every candidate, so the rule gives the smallest: **48 test scenes**.
- **L4 and L5** are undefined in the pilot by design: 8 pairs per kind is fewer than the 10 a verdict needs.
- **Kit:** accepted on the pilot's metamers, with K1, K2 and K4 holding for every pair. The shares of candidates
  accepted were 0.29 and 0.36 for camera pairs (directions 0 and 1), 1.0 and 0.27 for sonar pairs, and 0.28 for doubly
  ambiguous pairs.
  The search may examine up to 4,000 candidates per kind and direction (`MAX_METAMER_CANDIDATES`, from 9.1). At these
  shares, the test's 64 pairs per kind need at most about 230.
- **What did not change:** no rule was changed after the pilot. The pilot sizes L1–L3 only. The pilot's numbers are
  not results and are not cited as findings.
- **Two observations, recorded before any test data existed.** They change no rule; they fix how the test run will
  be read.
  - **The validity check is expected to fail at every candidate size, not because of the choice of 48.** In the
    pilot, SharedLatentNet − FusionNet on the box with both sensors was +0.00111 [−0.00020, 0.00330], against a
    margin of 0.00164 (10% of FusionNet's 0.01644). Scaling the upper half-width by √(24 / N) projects upper bounds
    of 0.0027 at 48 scenes and 0.0018 at 240, both above the margin. Camera only and sonar only were within their
    margins at every candidate. A failure in the test run therefore reads "not shown non-inferior", never
    "inferior".
  - **The metamer controls flag as often as the blind encoding.** For camera pairs (L4), the blind encoding, the
    `none` control and the other-pair control each flagged all 8 pairs, and every disfavoured member was the larger
    one, so the object-size qualifier had no pairs with a smaller disfavoured member. For sonar pairs (L5), the
    blind encoding flagged 0.75 of the pairs, below its controls (1.0 and 0.875). The pre-registered qualifiers
    decide the wording in exactly this case.

## Integrity

- **Seeds:**
  - fresh, scanned in both directions
  - the strict identifier scan skips the protected snapshot and the chained `.earlier*` logs by design
  - no earlier seed literal in any Stage 9.2 file
- **Runs:**
  - one test run; restarts keep their mode
  - `--verify` checks the artifacts, the settings against the code, the summary rebuilt from the raw sums, every
    scene's data regenerated bit for bit, a replay of two scenes within a relative difference of 1e-6, the metamer set
    and its checks regenerated, and the protected files. In the replay, every undefined entry must stay undefined and
    equal, so an undefined value cannot hide a change; counts and the partner-identity flags must match exactly.
  - **not replayed:** the networks' outputs on scenes beyond the first two. Their inputs regenerate bit for bit, and the
    checkpoints are hash-pinned.
- **Device:** MPS is required for the pilot, the test run and their verifies.
- **Training on Modal:** the training verify regenerates the data on the Mac (K6), recomputes the loss scales exactly,
  regenerates each seed's initial weights bit for bit, replays the selection from each checkpoint's history, and
  re-scores the selected weights on MPS within 1e-4 of every recorded validation score.

## Deviations from the roadmap design

All were adopted before either freeze and before any trained network existed. The roadmap records them under 9.2,
dated, without rewriting the approved rows.
- **L3's trial is pair-level** (the roadmap's L3 row describes the per-anchor trial).
  - **Why:** the partners share their trajectory and every draw, so in the per-anchor trial the state they share can
    decide the outcome. One partner then wins and the other loses, and the share sits near 0.5 whatever the encoders
    learned about shape. A unit-test positive control shows this.
  - **Unchanged:** the contrast, the similarity and the state. The per-anchor trial is a secondary.
- **Partner pairs with bit-identical inputs** to one sensor are counted and reported, with L1–L3 on the informative
  pairs as secondaries. This is new and adds no primary.
- **The pilot's floors for L1 and L2 are model-free and small:** 0.1% of a constant predictor's error, not 2% of the
  no-input rung's. A floor large against the effects would pick the smallest scene count exactly when the effects
  are smallest; a small one lets a pilot without a clear effect fall through to the largest count within the cap.
- **L4 and L5 are undefined if the kit fails** K1 or K4 for that kind of pair. A shortfall of pairs counts as a K1
  failure.
- **The validity check is undefined, not failed,** when an interval is undefined.
- **Order of work:** the independent review of the evaluation runner moved before the training freeze, and the
  protected snapshot before the training. The frozen training protocol pins `src/underwater_shared_latent.py`, which
  the runner also calls.
- **Compute:** training ran on Modal (an NVIDIA L4), as approved. Everything else ran on the Mac.

## Independent code reviews

Two independent reviews, each by a separately briefed agent. Every finding was adopted.

**1. The training code** (`src/underwater_shared_latent.py`, `experiments/stage_9_2_train.py`,
`experiments/stage_9_2_modal.py`). Nothing found would have made the trained networks or the selection wrong while the
numbers stayed finite.
1. **NaN handling:** a non-finite validation objective now never wins the selection, training fails if no epoch is
   finite, and the verify requires every score to be finite.
2. **The record:** each seed's Modal environment is recorded, and the Mac is labelled as the collector. The retry
   wording matches Modal's behaviour (any failure, up to twice).
3. **Attempts and checks:** a run name that exists on the volume is refused; the attempts line is written after the
   data, coverage-map and initial-weight checks; the initial weights are checked before and after training; the report
   carries the checkpoint's SHA-256.
4. **Cross-checks:** `--collect` checks the code pins, the probe and every seed's report, attempts and checkpoint
   before writing anything, including the selection replayed from each checkpoint's history.
5. **The GPU check** is equality with the device name, and the protocol's compute block must equal the Modal script's.
6. **Smoke training** runs two networks for two epochs, so the selection and the multi-seed paths run.

**2. The evaluation runner and kit** (`experiments/stage_9_2.py`, `src/underwater_shared_latent_kit.py`).
1. **Blocking: the replay check had a NaN hole.** Every replayed array must now keep its shape and its undefined
   entries, and the final check fails unless the difference is a number within the tolerance.
2. **L3's trial** became pair-level (see the deviations).
3. **Partner pairs with identical inputs** are counted, with informative-pair secondaries.
4. **Model-free pilot floors.**
5. **L4 and L5 gated by the kit.**
6. **K3 gaps:** new tests show that no network reads the range bands, and that the metamer path reads only a rendered
   member's public fields, each with a leaky positive control.
7. **The validity check** is undefined when an interval is.
8. **Labels and smaller fixes:** PRIVILEGED outputs carry the label in their names; the detector's bootstrap uses
   every replicate; the kit's record holds shares; the test run checks the pilot's artifacts; the pilot record gives
   each candidate's projected minutes and precision, and flags a cap that no candidate fits.

## Pre-freeze changes and disclosures (smoke and probe seeds only)

Everything below used smoke, pilot or unit-test seeds only. No test scene, test metamer or test floor draw of this
study was generated before the freeze of `protocol.json`.
- **Smoke trainings:** a (on the Mac: one seed, one epoch), then b, c, d and e on Modal (two seeds, two epochs from d
  on). Smoke c's collect failed and left no results folder. Smoke e also tested a detached run: the local client was killed when the first seed started, and both seeds
  still finished, were collected and verified.
- **Smoke evaluations:** a and b on smoke a's network, c on smoke e's two networks. Each ran end to end, and the
  verifies of b and c passed. Every primary was undefined at 2 scenes, and nothing was interpreted. A and b no
  longer verify, by design: their settings pin the runner's earlier hash.
- **What the smoke outputs informed:** the evaluation review read the smoke evaluation's code and outputs, and its
  analysis of the per-anchor L3 trial led to the pair-level trial. The smoke scenes also showed partner pairs with
  bit-identical sonar inputs (a quarter of the sequences). Both changes came before any trained network existed.
- **Measured on smoke checkpoints:** the GPU → Mac validation replay: 5.9 × 10⁻⁷ on smoke c's, 3.1 × 10⁻⁷ on smoke d's
  and e's, far under the 10⁻⁴ tolerance.
- **Recomputed:** the loss scales, from the regenerated training episodes, exactly equal to the pinned values.
