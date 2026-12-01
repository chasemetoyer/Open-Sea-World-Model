# Stage 8.2 protocol: sonar-only perception and reconstruction

**Status: FROZEN.** It was written before any training or test data of this study existed, and frozen in two steps:
- `training_protocol.json`, at 16:50:42 on 2026-11-30, before training (sha256 `93a88cc7…`)
- `protocol.json`, at 18:08:11 on 2026-11-30, after the power pilots and before the single test run (sha256 `42cb3fed…`)

The runners refuse to run if their settings differ from those files. `protocol.json` pins the SHA-256 of the analysis
code and of every training artifact the test run uses. The analysis code is:
- `src/underwater_sonar_perception.py`: what training uses (inputs, regions, conditions, carving)
- `src/underwater_sonar_reference.py`: test-time only (the privileged references and the test renderer)
- `experiments/stage_8_2_train.py`
- `experiments/stage_8_2.py`

The training verify hashes only the code that training uses, so a fix to test-time code cannot break it.

**Authorization.** The user, 2026-11-30: "Yes, start 8.2" (the Stage 8.2 design in `research/stage_8/ROADMAP.md`).
- **Not authorized:** learned multimodal fusion (Stage 9) and paid compute.
- **Constraints:** nothing earlier is modified, and nothing is committed.

## Question

From sonar pings alone, how well is an object's footprint reconstructed on the camera grid? Where does the acoustic
evidence suffice, and where does a learned model fall back on familiar-shape priors? This is the acoustic analogue of
the Stage 7.2 forcing result.

The Stage 8.1 facts that shape the design:
- The sonar observes only the outline facing it.
- On the unit-test and smoke seeds, about 90% of a familiar object's pixels lie in acoustic shadow in every ping.
- The interior and the far side are never observed.

## Data

**Seeds.** All fresh, in `src/underwater_sonar_perception.py`. A test checks that none occurs in any earlier file, and
that no earlier seed literal occurs in any Stage 8.2 file:
- training episodes `TRAIN_SEED_8_2`
- validation episodes `VALIDATION_SEED_8_2`
- test scenes `TEST_SEED_8_2`
- bootstrap `BOOTSTRAP_SEED_8_2`
- networks `NETWORK_SEEDS_8_2`
- smoke, pilot and unit tests `SMOKE_SEEDS_8_2`

**Training and validation episodes.** 4,096 training and 512 validation episodes:
- **Shapes:** familiar (square and triangle alternating), size 15.
- **Scene draw:** the Stage 7.2 `draw_scene`, with cardinal velocities.
- **Premise check:** `check_tall_objects` on every latent episode.
- **Sonar:** rendered by the frozen Stage 8.1 sonar at the south pose.
- **Acoustic condition:** each episode has its own condition, drawn from stream `[seed, index, 8]`:
  - clean with probability 1/8
  - otherwise speckled, with SNR U[−5, 15] dB, false returns U[0, 4] per ping and extra attenuation U[0, 0.75] dB/m
  - The three test conditions lie inside this support. This avoids the train/test mismatch that biased Stage 7.2's
    condition contrast (the lesson of 7.1-v2).

**Test scenes.** Stage 8.1 `multimodal_scene` on `TEST_SEED_8_2`:
- the seven Stage 7.6 families × 2 shapes × 12 pings, paired by one nuisance draw per scene
- only latent episodes; no optical image is rendered
- sonar at the south pose in the clean, standard and degraded conditions, and at the west pose in the standard
  condition
- **primary:** south, standard

The number of scenes comes from the power pilot (rule below).

## Inputs (not privileged)

**Network input.** Each display image is scan-converted onto the 64 × 64 camera grid at 4 × 4 bilinear sub-points per
pixel, giving three channels: the mean, maximum and minimum over the sub-points inside the window.
- A return is 5–7.5 cm deep and a pixel is 10 cm, so one sample at the pixel centre can miss it.
- **In the clean condition**, a test checks that every observed object pixel is bright in the maximum channel. Under
  speckle and noise some observed object pixels are dim: the reviewer found maximum-channel values of 0.15–0.20 on the
  unit-test seed.
- The mask channel is the config-only coverage map, which is 1 everywhere at the south and west poses.

**What the input can and cannot tell apart.** A return straddles the pixel boundary at the object's face. The free
pixel in front of the face and the object pixel behind it therefore get nearly the same values. The context (lit floor
in front, shadow behind) is what tells them apart.

## Predictors

| name | what | privileged? |
|---|---|---|
| `coordinate_prior` | per-pixel mean training occupancy | no |
| `carving` | non-learned beam carving on the maximum channel (below) | no |
| `frame_only` | Stage 7.2 `PerceptionNet`, memory reset each ping; 3 seeds | no |
| `temporal` | the same with ConvGRU memory over pings 0..t; 3 seeds | no |
| `carving_perfect` | the training object rate of each true acoustic region | **yes** (true regions) |
| `reference_frame` | perfect-geometry Bayes over the familiar catalog, ping t only | **yes** |
| `reference_temporal` | perfect-geometry Bayes over familiar-catalog paths, pings 0..t | **yes** |
| `family_oracle` | as `reference_temporal`, but told the family's two templates, size and motion set | **yes** |

**Networks.**
- `PerceptionNet` is imported unchanged: 3 data channels plus 1 mask channel, as in Stage 7.2.
- The recipe is copied key by key from the frozen Stage 7.2 protocol and checked against it: 15 epochs, batch 16,
  learning rate 2e-3 with cosine decay, weight decay 1e-4, gradient clip 1, mean BCE on every pixel and frame.
- **One change:** checkpoint selection uses the validation shadow-region Brier instead of the optical unseen-strip
  Brier.
- Training runs on MPS.

**Beam carving.** It reads the same three channels the networks see, so P1 compares learning, not input resolution.
- **Detection:** a pixel whose maximum reaches the threshold.
- **Classes**, along the line of sight from the sonar (sampled every 1 cm):
  - *lit:* no earlier detection
  - *first:* the first detection
  - *near:* within 0.15 m behind the nearest earlier detection, which is the surface pixel behind the
    boundary-straddling return
  - *behind:* everything else
- **Fit:** the threshold is chosen from 0.30–0.90 in steps of 0.05 by the lowest training shadow-region Brier, which
  is the networks' checkpoint-selection criterion. Ties go to the lowest threshold. The class values are training
  class means over all pixels. Both are fitted on the first 512 training episodes only.
- **Why the near class exists:** the class rule was refined on the smoke seed before any freeze. With only lit, first
  and behind, the first-detection class held 0.8% object pixels, because the return straddles the boundary.

**Why the reference is "perfect geometry" and not exact Bayes on the image** (a deviation from the roadmap). An exact
image likelihood is intractable under the Stage 8.1 model, for three reasons:
- **The observations are intensities only.** They come from a speckle field correlated across neighbouring cells
  (beams 0.47° apart with a 1° width; a 7.5 cm pulse over 5 cm bins).
- **Seafloor speckle is static across pings.** An independent-cell exponential likelihood would overcount evidence
  roughly 3× per ping, and up to about 12× across pings.
- **Other mismatches:** clipping, a mixture of false returns, and a ±3 dB target strength.

**What the reference conditions on instead.** Each fine ray's first-hit outcome: its range bin inside the window,
NONE, or NEAR (blocked before the minimum range).
- The likelihood treats rays as independent and is fixed in advance: an observed bin is the hypothesized bin with a
  Gaussian error of SD 1 bin, mixed with ε = 0.01 uniform. NONE and NEAR are observed as themselves with probability
  1 − ε plus the uniform share.
- Every sonar image is a noisy function of the first-hit profile, plus nuisances that do not depend on the shape or
  position. So on familiar scenes, where the prior matches the scenes, the posterior given the exact profile bounds
  what any sonar-only predictor can achieve.
- **Fidelity to that exact-profile posterior is reported:** the posterior mass on hypotheses whose outcomes differ
  from the observed ones on some ray. It is 1.6e-4 or less on the smoke and unit-test seeds.
- **Other details:**
  - *Frame-only prior:* the exact marginal of the position at frame t under the familiar motion.
  - *Temporal prior:* uniform over (template, start, velocity), with the simulator's own wall reflection.
- On unfamiliar families the familiar reference is misspecified. Its posterior can land on poorly fitting placements,
  so it is reported descriptively only. The family oracle is well specified on every family.

## Regions (evaluator-only, per pixel and ping, from the Stage 8.1 AcousticTruth)

The regions partition every pixel:
- outside (not wholly inside the window)
- **observed** (an object pixel carrying an imaged first hit)
- **lit** (wholly ensonified; never an object pixel)
- **mixed** (partly ensonified)
- **shadow** (wholly behind the first hits; the primary region)

Two further regions are also scored:
- **strip:** the camera's strip inside the window. It is a cross-modal region kept for Stage 8.5.
- **tile:** every pixel inside the window.

## Metrics and pooling

- **Primary metric:** plain Brier. Balanced Brier, IoU, recall and precision at 0.5 are also reported.
- **Cross-population contrasts** (S4, S5, S11, S12) use balanced Brier: families and poses differ in their shadow base
  rates (on the smoke seed, 0.19 for familiar, 0.10 for polygons, 0.27 for scale 20, and 0.37 at west).
- **IoU** is tp / (tp + fp + fn), undefined only when that sum is 0. Unlike Stage 7.2, a region with no object pixels
  but some false positives scores 0. No verdict uses a region IoU.
- **Per-scene values** are ratios of sums over the family's two shapes and 12 frames. Network seeds are averaged per
  scene, and family groups are means of their families per scene.
- **Intervals:** scene-paired 95% percentile bootstrap, 2,000 replicates. Undefined values are reported as undefined.
- **Family groups:**
  - familiar
  - shape-unfamiliar (polygons, geometry, combined)
  - size-or-motion (scale 10, scale 20, motion)
  - unfamiliar pooled
- **Forcing.**
  - *Completion* (`surface_completion`, changed after the first power pilot; see below): the familiar template
    placement (size-15 square or triangle) that covers the most observed object pixels, with ties going to the fewest
    lit pixels covered and then to the first maximum. **Disclosed bias:** when a square and a triangle tie (the same
    front and the same lit count), the first maximum is always the square.
  - *Statistic:* IoU(prediction ≥ 0.5, completion) − IoU(prediction ≥ 0.5, truth), inside the shadow region, on frames
    with an observed object pixel and a shadowed object pixel. Both IoUs are ratios of sums.
  - *Narrow reading.* A positive value means the prediction agrees more with a familiar template anchored on the
    observed surface than with the truth. On its own it cannot tell "imposes a familiar template" from "fills a
    generic solid of roughly familiar extent". The template-specific companion S15 addresses that.
  - *S15, familiar likeness* (secondary, descriptive; added after the first pilot): the frozen Stage 7.6
    `familiar_likeness` of the whole thresholded prediction minus that of the true mask, per diagnostic frame. It is
    each mask's best IoU with any placement of a size-15 square or triangle, so it does not depend on any placement
    rule.
  - *Area ratio* (descriptive, added after the first pilot): (tp + fp) / (tp + fn) per region, the predicted object
    area over the true object area.

## Contrasts and verdicts (two-sided; first − second)

| id | contrast | role | verdict rule |
|---|---|---|---|
| P1 | frame-only − carving, familiar, shadow Brier | primary | supported if the interval is < 0; contradicted if > 0; else inconclusive |
| P2 | temporal − reference_temporal, familiar, shadow Brier | primary, descriptive | flag if the interval is < 0 (the reference is not a bound) |
| P3 | forcing statistic, temporal, shape-unfamiliar | primary (comparator fixed after the first pilot; see below) | supported if > 0; contradicted if < 0; else inconclusive |

Also reported with P2: the share of the carving-to-reference gap that the temporal network closes. It is a ratio of
scene means, with a bootstrap interval.

Secondary contrasts (S1–S14, intervals only, no verdicts):
- memory (temporal − frame-only)
- temporal − carving, on familiar and unfamiliar shapes
- the frame-only gap to the frame reference
- family gaps (shape-unfamiliar, size-or-motion)
- frame-only forcing
- temporal − family oracle on unfamiliar shapes
- conditions: degraded − standard, clean − standard
- pose transfer (west − south), for the network and for the reference
- the evidence regions: observed and tile

No correction for multiplicity is applied; the report says so. It also marks the familiar-reference rows on unfamiliar
families as misspecified and descriptive only.

## Power pilot (before the protocol freeze)

### First pilot and the P3 defect

**The first pilot** (`results/stage_8_2/pilot_20261130`): 24 scenes on the pilot smoke seed, with the trained
networks. It was verified before any change.

| contrast | mean | SD |
|---|---|---|
| P1 | −0.230 | 0.106 |
| P2 | +0.0013 | 0.0025 |
| P3 | −0.184 | 0.248 |

The rule recommended 144 scenes.

**The P3 comparator had degenerated.** The first pilot used Stage 7.2's `familiar_completion`, which weighs +1 per
observed object pixel against −1 per lit pixel.
- With sonar evidence the observed outline is thin and surrounded by lit floor. For an unfamiliar shape, every
  placement covering the outline also covers more lit pixels than outline pixels.
- The maximum was therefore an arbitrary placement entirely inside the shadow, ending up at the far end of the shadow
  wedge.
- On pilot scene 1 (crescent and chevron) the completion's IoU with the temporal network was 0.025 and 0.010, against
  0.435 and 0.321 with the truth.
- So the negative P3 compared the network with a misplaced square, not with a familiar completion of the object.

**The fix.** The principle is that forcing means a familiar template behind the observed surface. The completion now
covers the most observed object pixels first (`surface_completion` above), and unit tests check the three defining
cases. The companion S15 and the area ratio were added at the same time. This is a change of a primary measure after a
pilot (smoke seed only, no test data).
- **Commitment:** the definition will not be revisited whatever the second pilot shows.
- **The second pilot only recomputes the number of test scenes**, under the rule below. Both pilots' P3 values are
  reported.
- **P3's label:** "comparator fixed after the first power pilot exposed a degenerate completion; the test run is its
  first independent evaluation".

### Second pilot (final definitions)

The second pilot (`results/stage_8_2/pilot_20261130_b`) used the same 24 scenes, the final code, and was verified
before `TEST_SCENES` was set.

| contrast | mean | SD |
|---|---|---|
| P1 | −0.230 | 0.106 |
| P2 | +0.0013 | 0.0025 |
| P3 | +0.345 | 0.030 |

**The rule gives 48 test scenes** (projected 9.3 min). The descriptive companions on the same smoke scenes:
- S15 is +0.44
- the shadow area ratio on shape-unfamiliar objects is about 2.3

These are pilot values on a smoke seed, not results. The first pilot no longer verifies under the final code (the P3
comparator changed), as expected; its folder and logs are kept as the record of the defect.

### Rule

The pilot uses the trained networks on 24 scenes of the pilot smoke seed. The number of test scenes is the smallest of
48, 96, 144, 192 and 240 that meets two conditions:
- **Precision:** 1.96 × SD / √N ≤ max(0.25 × |mean|, 0.002) for P1, P2 and P3, with the pilot's per-scene paired
  differences.
- **Time:** projected evaluation time within 120 min.

If no candidate meets the precision rule within the time cap, the largest candidate within the cap is used.

## Deviations from the roadmap design (ROADMAP.md, 8.2)

1. **Reference:** perfect-geometry Bayes over first-hit outcomes instead of exact Bayes on the image (reasons above).
2. **Inputs:** mean, maximum and minimum of a 4 × 4 sub-point scan conversion, plus coverage. The roadmap's "ping
   plus coverage map" would have needed a changed input layer; `PerceptionNet` stays unchanged.
3. **Training conditions:** randomized per episode over a support that contains all three test conditions. The
   roadmap named only the standard condition as the input.
4. **P1** compares the frame-only network with carving, not the temporal one, so that both sides see one ping. The
   temporal comparison is S2.
5. **P3** is the forcing statistic (agreement with the familiar completion minus agreement with the truth), as in
   Stage 7.2's H4. The roadmap's unfamiliar-minus-familiar gap is S4, scored in balanced Brier.

## Integrity

- Smoke runs and the pilot use only `SMOKE_SEEDS_8_2`.
- A protected snapshot (`research/stage_8/protected_sha256_before_stage_8_2.json`) of every earlier file is taken
  before training. It covers all of Stage 7 and Stage 8.1, documents and results included. Training refuses to start
  without it, and refuses a device other than the frozen one (MPS).
- The pilot's `--verify` runs before `TEST_SCENES` is set in the runner, since setting it changes the pinned code
  hash.
- An independent code review comes before the freezes.
- One test run.
- **`--verify`** checks that:
  - artifact, code and checkpoint hashes are unchanged
  - settings reproduce from the code
  - the summary reconstructs from the raw sums
  - the data digest of every test scene regenerates (sonar images, regions, first-hit outcomes, occupancy, strip)
  - a full replay of 3 scenes matches within a relative tolerance of 1e-6 (MPS networks)
  - protected files are unchanged
- **The training verify** checks that:
  - the data regenerate and the baselines refit exactly
  - each checkpoint is the first epoch with the lowest validation shadow Brier, as recorded in the training history
  - each checkpoint's validation score replays
  - the training code and the protected files are unchanged
- **Final checks:** every earlier `--verify` (Stage 7 and Stage 8.1), the full test suite and every seed scan are
  rerun.

## Pre-freeze changes (smoke seeds only)

1. **Carving.** A near class was added: with only lit, first and behind, the first-detection class held 0.8% object
   pixels.
2. **Contrast S8.** It now compares the temporal network with the family oracle. The original comparison, oracle −
   familiar reference, depends on the misspecified reference's odd placements.
3. **Independent review** (a separate agent, briefed with the code, not the conclusions). It found no blocking bug.
   It confirmed:
   - no leakage
   - the regions, the aggregation, the bootstrap, the forcing statistic, the closure ratio and the verdict and pilot
     rules
   - the perfect-geometry reference
   - the training loop against Stage 7.2
   - a byte-for-byte smoke reproduction, with a passing smoke verify

   All 13 of its should-fix and minor findings were adopted before any freeze:
   1. Test-time code was moved out of the files the training verify hashes (`src/underwater_sonar_reference.py`;
      `predict_sonar` moved to the runner). The pilot is verified before `TEST_SCENES` is set.
   2. The earlier-seed set of the scans now holds every seed of every earlier frozen protocol and every seed-like
      literal of the earlier code; the inherited set missed about 50.
   3. Pixel counts in `baselines.json` became shares, so no count can collide with a seed literal.
   4. The cross-population contrasts S4, S5, S11 and S12 use balanced Brier, and the deviations from the roadmap are
      listed above.
   5. The training verify rechecks the selected epoch and the training history.
   6. The test verify asserts the scene counts, reports the actual replay count and recomputes `pilot.json`.
   7. The report states the absence of a multiplicity correction and the misspecification caveat.
   8. The near band is pinned in the training protocol, and the class rule text is updated.
   9. Thresholds are tried in ascending order, so ties go to the lowest, and the unit test checks that.
   10. The maximum-channel claim is restricted to the clean condition.
   11. Carving's threshold is selected on the networks' criterion, the shadow-region Brier.
   12. Training enforces the protected snapshot and the MPS device.
   13. The IoU convention is documented.
