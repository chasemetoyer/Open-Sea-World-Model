# Stage 7.4/7.6-v2 protocol: re-testing the 7.4 and 7.6 turbidity conclusions without leakage

Written before any test scene of this study was generated. The machine-readable,
frozen versions are:
- `training_protocol.json` (sha256 `acf2336f…a1a37b8`, frozen 2026-11-29 08:12, before
  retraining began)
- `protocol.json` (sha256 `58ed57df…7d1413`, frozen 2026-11-29 09:25, after the power
  pilot and before any test scene existed)

Both runners refuse to run if their settings differ from these files.

## Why

Stage 7.1-v2 showed that the Stage 7.2 finding "high turbidity improves hidden-object
reconstruction" was a simulator artifact. The frozen Stage 7.1 renderer blurs the whole
image before it masks the missing-data strip, so a hidden object's light leaks into
visible pixels, more so in turbid water. With the occluder composited before the
optics (the v2 renderer), turbidity slightly hurts reconstruction.

Stages 7.4 and 7.6 used the same leaky renderer. Their turbidity statements were never
re-tested:

| stage | statement (README) | evidence behind it |
|---|---|---|
| 7.4 | "Turbidity again does not degrade forecasts (−0.0007 Brier, high vs clean)"; H4 unsupported | H4_forecaster_turbidity: temporal forecaster, familiar shapes, future Brier, high − clean −0.00066 [−0.0012, −0.0002]; H4_cvae_turbidity: trajectory CVAE, energy score, −0.0015 [−0.0035, +0.0000] |
| 7.6 | "Turbidity again slightly helps (leakage)" (limitations) | no prespecified contrast; every family's per-condition means improve from clean to high, e.g. frozen polygons, temporal unseen balanced Brier 0.0969 → 0.0798 (scene-paired mean −0.0172 on 63 scenes) |

## Questions

- **Forecasting (7.4).** Once hidden-object light can no longer leak into visible pixels,
  does turbidity degrade forecasts of future occupancy? Was the 7.4 "no degradation" a
  leakage artifact?
- **Discovery (7.6).** Once leakage is removed, does turbidity still help hidden-region
  reconstruction of unfamiliar objects? Was the 7.6 benefit a leakage artifact?

## Simulator

The Stage 7.1-v2 renderer (`src/underwater_environment_v2.py`), unchanged and reused
read-only. The strip is an opaque occluder (7.1 background albedo, depth 1.0)
composited into scene radiance and depth before attenuation, blur, noise and clipping.
Its README lists every difference from 7.1. Every test scene of this study is rendered
from one latent episode by both renderers.

## Part 1: retraining (`experiments/stage_7_4_7_6_v2_train.py`, `training_protocol.json`)

**Why retrain.** Models trained on leaky 7.1 images are confounded on v2 images:
- their mismatch to v2 is zero in clean water (v2 equals 7.1 there) and grows with
  turbidity
- Stage 7.1-v2 found that this makes the frozen Stage 7.2 networks overstate the
  turbidity cost about 30-fold

**What is retrained.** The nine Stage 7.4 models, on v2 renders of the same scene draws:
- frame-only forecasters (seeds 74011–74013)
- temporal forecasters (seeds 74021–74023)
- trajectory CVAEs (seeds 74031–74033)

Only the renderer changes. The scene draws (seeds 720100/720200; 4,096/512 episodes),
optics distribution, architectures, losses, recipe (10 epochs, AdamW, cosine, …), model
seeds and selection rules are the same: these blocks are copied from the frozen 7.4
protocol (sha256 `d54d8a13…`), and `train_model` is imported unchanged from
`experiments/stage_7_4.py`.

**What is reused, not retrained.**
- The Stage 7.2 perception networks: Stage 7.1-v2 already retrained them on v2 images
  with the identical recipe and seeds. Their checkpoints
  (`results/stage_7_1_v2/20261129_turbidity_v1/training/checkpoints/`) are read-only
  here.
- Frozen checkpoints of 7.2 (`results/stage_7_2/20261128_perception_v1`) and 7.4
  (`results/stage_7_4/20261128_prediction_v1`). Their SHA-256s are frozen in
  `protocol.json`.

## Part 2: test design (`experiments/stage_7_4_7_6_v2.py`, `protocol.json`)

**Fresh seeds.** None occurs in any earlier file (`tests/test_stage_7_4_7_6_v2.py` scans
for them):

| role | seed |
|---|---|
| forecasting test scenes | 774300 |
| discovery test scenes | 776300 |
| bootstrap | 774900 (forecasting), 776900 (discovery) |
| shared sampling noise | 774700 (smoke and pilot runs: 799788) |
| smoke, pilot, unit tests | 799781–799788 |

**Forecasting part (re-tests 7.4 H4).**
- The 7.4 design on familiar shapes: one nuisance draw per scene, rendered with square
  and triangle, cardinal motion, occluder width 0.10/0.25/0.40 by scene index mod 3.
- Three conditions (clean, low, high), both renderers.
- Forecasts after 2, 4, 6 and 8 observed frames for the next 4 frames; K = 32 sampled
  trajectories.
- Predictors:
  - frozen 7.4 frame-only forecaster, temporal forecaster and trajectory CVAE
  - the same three retrained on v2 (part 1)
  - the privileged trajectory reference (familiar catalog) matched to the renderer:
    `TrajectoryReference` for 7.1, `TrajectoryReferenceV2` for v2. The latter is the
    7.4 trajectory posterior combined with the Stage 7.1-v2 observation model
    (`src/underwater_retest_v2.py`).
- Metrics, as in 7.4:
  - marginal: future Brier, balanced Brier, IoU
  - joint: energy score, nearest error, best mean IoU, coverage, consistency, validity
  - new, for the forecasters: the exact Bernoulli negative log-likelihood of the true
    future, a strictly proper score

**Discovery part (re-tests 7.6).**
- The seven Stage 7.6 families in every scene, all from one nuisance draw:
  - familiar
  - frozen polygons: the 7.6 confirmatory pair, cycled by scene index
  - scale 10 and scale 20
  - geometry (crescent/chevron)
  - motion (diagonal)
  - combined
- Three conditions, both renderers.
- Predictors:
  - frozen 7.2 frame-only and temporal networks (the networks of 7.6)
  - their Stage 7.1-v2 v2-retrained versions
  - frozen and v2 temporal forecasters
  - the privileged family oracle, which knows the true family's two templates, size
    and motion, matched to the renderer
- Metrics:
  - unseen, deep-unseen and visible balanced Brier
  - plain unseen and deep Brier (proper)
  - unseen IoU and recall
  - future balanced/plain Brier and IoU of forecasts after 4 and 8 frames

**Common random numbers.** The CVAE prior noise and the reference's posterior-sampling
uniforms are drawn once per (scene, shape, sample) and shared by the two renderers and
three conditions, and by every CVAE (all seeds, frozen and v2). `sample_cvae_with_noise`
reproduces `ImaginationCVAE.sample` exactly when given unshared noise (unit-tested). This
changes only the variance of paired contrasts, never the expected score.

**Aggregation.**
- Forecasting: prefixes and horizons averaged per sequence, then shapes per scene,
  then model seeds.
- Discovery: frames averaged per sequence, then the family's two shapes per scene,
  then model seeds.
- Scenes are the bootstrap unit: 2,000 paired percentile resamples.

**Scene counts.** Set by a power pilot (`experiments/stage_7_4_7_6_v2_pilot.py`):
- run on dedicated smoke seeds 799785/799786 (sampling noise 799788), never test data
- uses the real part-1 models
- records only SDs, defined fractions, timing and the chosen counts, never mean
  differences
- rule (written before the pilot): the smallest N, a multiple of 3 (forecasting) or 12
  (discovery), with projected 95% half-width ≤ target for both primary contrasts of the
  part
  - targets: F1_forecaster_brier 0.00025, F1_cvae_energy 0.0008,
    D1_polygons_unseen 0.0025, D1_polygons_deep 0.004
  - bounds: [150, 450] (forecasting) and [96, 288] (discovery)
- result (`power_pilot.json`): 150 forecasting scenes (the lower bound; projected
  half-widths 0.00007 future Brier, 0.0004 energy) and 264 discovery scenes (the deep
  contrast binds: projected half-width 0.0040; unseen 0.0015). Estimated run time 1.1 h

## Prespecified contrasts (45; all in `protocol.json`)

All are high − clean unless stated. For error metrics (every primary and artifact-rule
contrast) positive means turbidity hurts; for the secondary IoU and coverage contrasts
(higher is better) positive means turbidity helps.

| id | predictor | images | metric | role |
|---|---|---|---|---|
| F1_forecaster_brier | v2 temporal forecaster | v2 | future Brier (7.4 H4 metric) | **primary** |
| F1_cvae_energy | v2 trajectory CVAE | v2 | energy score (7.4 H4 metric) | **primary** |
| F1_forecaster_nll | v2 temporal forecaster | v2 | future NLL | co-reported (strictly proper) |
| F1_* (others) | v2 models | v2 | balanced Brier, IoU, coverage, frame-only, high − low | secondary |
| F2_reference_brier | reference | v2 | future Brier | ideal-observer check |
| F3_frozen_* | frozen 7.4 models | v2 | Brier / energy | secondary, confounded |
| FA_replication_forecaster_brier | frozen temporal forecaster | 7.1 | future Brier | artifact rule |
| FA_interaction_reference_brier | reference | (v2 − 7.1) of high − clean | future Brier | artifact rule |
| FA_* (others) | interactions, "each model in its own world" | both | | secondary |
| D1_polygons_unseen / D1_polygons_deep | v2 temporal network | v2 | unseen / deep balanced Brier (7.6 C1 metric) | **primary** |
| D1_polygons_unseen_plain | v2 temporal network | v2 | unseen Brier | co-reported (proper) |
| D1_<family>_unseen, D1_shifted_pooled_unseen | v2 temporal network | v2 | unseen balanced Brier | secondary |
| D1_frame_*, D1_forecaster_* | v2 frame-only network, v2 temporal forecaster | v2 | | secondary |
| D2_oracle_polygons_unseen_plain | family oracle | v2 | unseen Brier | ideal-observer check |
| D3_frozen_polygons_unseen | frozen 7.2 temporal network | v2 | | secondary, confounded |
| DA_replication_frozen_polygons_unseen | frozen 7.2 temporal network | 7.1 | unseen balanced Brier | artifact rule |
| DA_interaction_oracle_polygons_unseen | family oracle | (v2 − 7.1) | unseen balanced Brier | artifact rule |
| DA_* (others) | interactions, own world, pooled | both | | secondary |

## Decision rules (applied mechanically by the runner)

"Above 0" means the interval's lower end is > 0; "below 0" means its upper end is < 0.

**Forecasting, R_F1 (turbidity degrades forecasts in v2)**, from F1_forecaster_brier and
F1_cvae_energy:
- supported: both above 0
- partially supported: exactly one above 0 and neither below 0
- mixed: one above 0 and one below 0
- contradicted: any below 0 and none above 0
- null: both include 0

**Fate of the 7.4 statement**, a fixed mapping from R_F1:

| R_F1 | 7.4 statement |
|---|---|
| supported | overturned |
| partially supported | partially overturned |
| null | upheld only as "no detectable degradation at this sample size" |
| contradicted | upheld (turbidity still improves forecasts) |
| mixed | mixed |

**R_FA (the 7.4 result was leakage):**
- supported: FA_replication_forecaster_brier below 0, FA_interaction_reference_brier
  above 0, and F1_forecaster_brier not below 0
- not supported: FA_interaction_reference_brier not above 0
- partially supported: otherwise

**Discovery, R_D1 (turbidity hurts unfamiliar-object reconstruction in v2)**, from
D1_polygons_unseen and D1_polygons_deep, with the same five outcomes as R_F1.

**Fate of the 7.6 statement**, a fixed mapping from R_D1:

| R_D1 | 7.6 statement |
|---|---|
| contradicted | upheld (helps without leakage) |
| null | not upheld (no detectable benefit) |
| supported | reversed (turbidity hurts) |
| partially supported | partially reversed |
| mixed | mixed |

**R_DA (the 7.6 benefit was leakage):** the same shape as R_FA, with
DA_replication_frozen_polygons_unseen, DA_interaction_oracle_polygons_unseen and
D1_polygons_unseen.

**Ideal-observer checks** (F2_reference_brier, D2_oracle_polygons_unseen_plain):
- turbidity costs information (above 0)
- no detectable cost (includes 0)
- better when turbid (below 0: a leakage signature or a bug)

**Descriptive.** For each primary contrast, whether the v2 interval excludes the
original 7.4/7.6 point estimate (−0.00066, −0.0015, −0.0172, −0.0315). This separates a
null that excludes the original improvement from one that cannot.

**Why the references decide the artifact rules.** Each reference knows its renderer
exactly, including the v2 occluder halo, so its interaction isolates the leak. The
frozen models' interactions also contain their mismatch to the halo, so they are
secondary.

## Order of work and changes before the freeze

1. 08:12: `training_protocol.json` frozen; training of the nine models started.
2. While it trained:
   - the evaluation runner, the new source module, the pilot and 15 unit tests were
     written
   - debug smoke runs (`smoke_20261129_train_a`, `_b`) ran on smoke seeds
   - an independent read-only code review found no error that changes a number,
     interval or verdict; its seven minor points were fixed before the pilot:
     - metrics are written only after both parts finish, so a crash cannot block a
       permitted restart
     - smoke and pilot runs use their own sampling seed
     - the analysis code's SHA-256 is pinned in `protocol.json`
     - contrast directions are shown in the report
     - one contrast label and three statements in this file were corrected
3. 08:55: baseline before any evaluation: 97/97 tests and all seven earlier `--verify`
   runs pass (`baseline_checks.log`).
4. 09:12: training finished. The validation telemetry seen before the freeze was pooled
   over random optics and never split by turbidity condition. Trajectory-CVAE seed
   74032 converged more slowly (selected validation negative ELBO 0.064 vs 0.041–0.046).
5. 09:13–09:22: power pilot on the pilot seeds. It set only the two scene counts and
   recorded no mean difference.
6. After the pilot the runner changed in one line only, `TEST_SCENES`
   (`runner_diff_after_pilot.txt`). Then:
   - the final-code smoke run `smoke_20261129_c` verified (`smoke_c_verify.log`)
   - 97/97 tests passed (`tests_before_run.log`)
   - `protocol.json` was frozen

## Not re-tested (scope, stated in advance)

- **7.6 quantities that use the Stage 7.3 generators:** CVAE discovery/forcing rates
  and the structured catalog. They would need their own v2 retraining. The core of the
  7.6 claim is hidden-region reconstruction (its C1 metric), which is re-tested here.
- **7.6 novelty AUROCs:** detection measures, not part of "turbidity helps".
- **7.4 H1–H3 and H5:** not turbidity claims.

## Execution discipline

- **Runtime checks on every test scene, shape and family:**
  - v2 clean packets are bit-identical to 7.1 clean packets
  - v2 frames are bit-identical to frames rendered with all hidden object pixels
    removed (no leakage)
  - validity masks are identical within a scene
- **Other checks:**
  - part-1 code is unchanged, its data regenerate exactly and its validation
    selection replays
  - all earlier files are unchanged: snapshot
    `research/stage_7/protected_sha256_before_stage_7_4_7_6_v2.json`, taken right
    before the single evaluation; it includes every Stage 7.1-v2 file
- **Seeds.** Smoke runs and the pilot use only seeds 799781–799788 (scenes, training data
  and sampling noise), never test data.
- **Pinned analysis code.** `protocol.json` records the SHA-256 of the runner, the pilot,
  the training script and `src/underwater_retest_v2.py`, so any edit after the freeze makes
  the runner refuse to run.
- **Restart policy.** A rerun after a crash is allowed only if no metrics file was
  written. Every attempt is logged and any restart is disclosed.
- **`--verify`:**
  - re-checks all hashes
  - regenerates the training data and every test scene, re-running the runtime checks
  - replays validation selection
  - rebuilds the summary and verdicts from raw metrics
  - replays two test scenes of each part for every model and reference

## Known caveats (stated in advance)

- One unitless 2-D toy simulator.
- v2 neglects scattering of hidden light behind the occluder (the opposite
  idealization to 7.1); the occluder halo is new relative to 7.1.
- The validity mask is supplied.
- Three model seeds; intervals are conditional on those models.
- Balanced Brier, IoU and recall in the unseen/deep regions exist only where the object
  passes under the strip (deep: wide strips only). Plain unseen Brier is defined on every
  scene, so the plain-Brier contrasts also include scenes whose object never enters the
  strip (differences near 0 there).
- No multiplicity correction. The primary contrasts are F1_forecaster_brier,
  F1_cvae_energy, D1_polygons_unseen and D1_polygons_deep.
