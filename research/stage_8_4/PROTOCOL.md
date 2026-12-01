# Stage 8.4 protocol: acoustic generative imagination and unfamiliar-object generalization

**Status: FROZEN.** Written before any training or test data of this study existed, and frozen in two steps:
- `training_protocol.json`, at 23:53:47 on 2026-11-30, before training (sha256 `d3279d13…`): the broad sonar networks
  and the calibration. It pins the SHA-256 of the Stage 8.4 training code (`src/underwater_sonar_imagination.py`,
  `experiments/stage_8_4_train.py`), so the calibration rules cannot change after this freeze.
- `protocol.json`, at 01:12:48 on 2026-12-01, after the power pilot and before the single test run (sha256
  `194a4021…`)

The runners refuse to run if their settings differ from those files. `protocol.json` pins the SHA-256 of:
- the analysis code
- the three Stage 8.2 familiar networks, the Stage 8.3 `memory_fit.json`, the Stage 8.2 dataset digests and the Stage
  7.7C training protocol (the library record)
- the Stage 8.4 training artifacts: the broad network checkpoints, `calibration.json`, `dataset_sha256.json`,
  `training_protocol_used.json` and the manifest `training_artifact_sha256.json`, which training writes last
- the protected-file snapshot `research/stage_8/protected_sha256_before_stage_8_4.json`
- the power pilot's `pilot.json` and artifact manifest. `TEST_SCENES` must equal the pilot's recommendation, and the
  pilot must be a finished pilot run with the same training artifacts.

The analysis code is:
- `src/underwater_sonar_imagination.py`: scenes with held-out compositions, grammar sonar episodes, the sources on
  acoustic evidence; it holds no seed literal
- `experiments/stage_8_4_train.py`: all Stage 8.4 seeds; the broad networks and the calibration
- `experiments/stage_8_4.py`: test-time only

**Authorization:** the user, 2026-11-30: "Yes, start 8.4" (the Stage 8.4 design in `research/stage_8/ROADMAP.md`).
- **Not authorized:** learned multimodal fusion (Stage 9) and paid compute.
- **Constraints:** nothing earlier is modified, and nothing is committed.

## Question

Can the Stage 7.7 imagination machinery, run on acoustic evidence, complete the parts of objects that the sonar never
observes? The machinery:
- **7.7B** generic smoothness (the harmonic field)
- **7.7C** Bayesian inference over the 4,096-shape grammar library, and a broad network trained on the same shapes
- **7.7D** verification against later pings
- **7.7E** novelty-gated arbitration

And how much of what it gets right comes from the evidence, and how much from prior knowledge?

The acoustic evidence is the front outline, the free floor in front of it and beside the shadow. The shadow's angular
extent bounds the object's width. Nothing behind the front is ever observed. Stage 8.3 showed that a translating object
keeps showing the fixed sonar the same face, so completions must come from priors, not accumulated evidence.

## Reused, unchanged

| what | from |
|---|---|
| sonar, scenes, tall-object check | Stage 8.1 (`src/underwater_sonar.py`, `src/underwater_multimodal.py`) |
| sonar features, acoustic regions, familiar networks, recipe, perfect-geometry references, surface completion | Stage 8.2 |
| evidence reader and memory alpha (`memory_fit.json`) | Stage 8.3 |
| object memory, motion estimate, pixel categories | Stage 7.7A |
| harmonic field, isotonic calibration, region sums | Stage 7.7B (`src/underwater_completion.py`) |
| grammar, library, validation shapes, library inference and placements | Stage 7.7C |
| verification losses, trust weights, η grid | Stage 7.7D (`src/underwater_verification.py`) |
| novelty, prior trust, arbiter weights, gate grids and selection rule | Stage 7.7E |

## Feasibility probe (smoke seeds; before the design was settled)

`experiments/stage_8_4_feasibility.py`, `results/stage_8_4/feasibility_20261130/feasibility.json`.
- **Setup:** 6 scenes on `SMOKE_SEEDS_8_4["feasibility"]`, the eight families, standard and degraded.
- **Inputs:** the first Stage 8.2 familiar network, the Stage 8.3 reader and alpha, and the 7.7C library.
- **Calibration:** priors calibrated on 32 smoke grammar episodes with the 7.7C temperature grid.
- **No broad network existed yet,** so the probe's base outside the answer mask is the familiar hybrid.

It is a design check, not a tuning step. Findings:

1. **The 7.7C placement rule holds on sonar evidence, except at 20 px.**
   - The rule needs one 20 px canvas to cover the filtered object cells.
   - That fails on 0% of answer frames in every family except scale_10 (0.7%) and scale_20 (100%).
   - The beam spreads a 20 px front to a 23 px bounding box, so every scale_20 frame searches every placement (the
     7.7C relaxation).
   - No object-cell component lay off the object (0–0.7% of frames).
   - Inference takes 2–5 ms per restricted frame and 0.15 s per relaxed one.
2. **The priors answer almost all of the true acoustic shadow.** Of shadow pixels:
   - 91–97% lie in the answer mask
   - 3–9% are remembered
   - 0–2% are reader evidence
   - none fall elsewhere

   Every frame is an answer frame. The 7.7C identity (answer mask = non-evidence, non-remembered pixels of answer
   frames) held in every sequence.
3. **Rough shadow Brier, standard** (familiar-hybrid base; PRIV. = privileged):

   | group | hybrid | smooth | library | library_familiar | library_perfect (PRIV.) | family oracle (PRIV.) |
   |---|---|---|---|---|---|---|
   | familiar | 0.0059 | 0.0586 | 0.0361 | 0.0486 | 0.0330 | 0.0043 |
   | shape_unfamiliar | 0.1598 | 0.0560 | 0.0641 | 0.0684 | 0.0564 | 0.0000 |
   | size_or_motion | 0.0714 | 0.0704 | 0.0501 | 0.1405 | 0.0301 | 0.0039 |
   | compositions | 0.1067 | 0.0392 | 0.0431 | 0.0460 | 0.0409 | 0.0000 |
   | six shifted families pooled | 0.1038 | 0.0651 | 0.0552 | 0.1141 | 0.0398 | 0.0025 |

   - **The library beats smoothness pooled but loses on shape_unfamiliar and compositions.** The pooled advantage comes
     from familiar shapes at another size or motion.
   - **The priors are far worse than the familiar network on familiar shapes.**
4. **Cost:** about 32 s per scene.
5. **The convex hull of the object cells is degenerate** (2 or fewer vertices) on 10–24% of answer frames for the
   flat-fronted families (standard; up to 58% degraded), and on 0% for the others. A flat front collapses the hull to a
   segment, which turns the convex prior into a proximity measure.
6. **Novelty separates familiar shapes from unfamiliar ones, except scale_20.** Medians, standard:
   - familiar −3.4
   - motion −2.6
   - scale_20 −0.0
   - compositions +15
   - polygons, scale_10, geometry and combined +52 to +81
7. **Temperature grid edges.** On the 7.7C grid (1–128):
   - library chose the lower edge, τ = 1 (raw Brier 0.03968 against 0.03974 at τ = 2)
   - library_familiar chose the upper edge, 128
   - library_perfect chose τ = 2, an interior value

**Decisions taken from the probe, before any freeze:**
1. **The 7.7C object-cell rule and placements are kept unchanged.** The scale_20 relaxation is pre-registered below.
2. **The temperature grid is extended at both ends** to 0.25, 0.5, 1, 2, …, 128, 256, 512. Calibration records an edge
   flag.
3. **Near and convex are dropped.**
   - Stages 7.7C–E carried only smooth, the strongest 7.7B prior.
   - On sonar evidence, a flat front makes the convex prior a proximity measure on 10–24% of frames (up to 58% degraded).
   - The roadmap listed them as a proposal.
4. **The primary pool is shape_unfamiliar** (polygons, geometry, combined), plus the held-out compositions. These are the
   unfamiliar objects.
   - size_or_motion (scale_10, scale_20, motion) and the 7.7C pool of six shifted families are prespecified secondary
     splits.
   - A **wording rule** is frozen below.
5. **Two weaknesses are pre-registered** with their predicted consequences (see "Stated risks and predictions").

## Experience and training (`experiments/stage_8_4_train.py`)

- **Experience** is the same for the library model and the broad network, as in Stage 7.7C:
  - the 7.7C grammar library: `broad_library`, 4,096 shapes on a 20 px canvas
  - its 512 held-out validation shapes: `validation_shapes`

  Both are imported by function name and checked against the SHA-256 that Stage 7.7C recorded in
  `research/stage_7_7c/training_protocol.json`.
- **Episodes** (`grammar_episode_task`):
  - the Stage 8.2 training draws (`TRAIN_SEED_8_2`) and validation draws (`VALIDATION_SEED_8_2`), imported by name
  - episode i shows library shape i (training) or validation shape i (validation)
  - each episode keeps the 8.2 episode's acoustic condition; south pose; 12 pings
  - the latent label holds no seed

  A grammar episode differs from the 8.2 familiar episode of the same index only in the shape and, through the 20 px
  canvas, the start position. A unit test shows that with the familiar shape it is the same episode.
- **Broad networks.** Three networks, seeds `BROAD_SEEDS_8_4`.
  - The Stage 8.2 temporal `PerceptionNet` and recipe (Stage 7.2's), trained by the 8.2 `train_network`, unchanged.
  - Selection: the epoch with the lowest validation shadow Brier, on the grammar validation episodes.
- **Familiar validation episodes:** the Stage 8.2 validation set, regenerated and checked against its stored digests.

## Calibration (validation episodes only)

Every predictor reads the Stage 8.3 reader's output, with motion estimated by the Stage 7.7A `estimate_offsets`. The
PRIVILEGED perfect-evidence controls read the true acoustic evidence (observed object = 1, wholly lit = 0) with the true
positions.

1. **Priors** (the Stage 7.7C rule), on grammar validation episodes 0–255.
   - Per library: the temperature with the lowest raw Brier on answer-mask pixels, then an isotonic map of that
     temperature's predictive.
   - Smooth: an isotonic map of the harmonic field.
   - Fitted for smooth, library, library_familiar (the square and triangle, size 15), smooth_perfect and
     library_perfect.
2. **η** (the Stage 7.7D rule and grid, re-selected for the sonar). The value with the lowest plain Brier of the
   verified mixture (uniform prior). Scored on the true shadow pixels of the selection episodes; an interior flag is
   recorded. It is re-selected, not reused, because the loss scale depends on how many cells the sensor ever verifies.
3. **Gates** (the Stage 7.7E rule and grids), at the selected η, on the same pixels and episodes.
   - **Arbiter:** a, b, ε and verification on/off.
   - **Fixed prior:** a, ε and verification on/off, with no novelty.
   - Novelty uses the library's temperature.

**Selection episodes:** grammar validation episodes 256–447 and Stage 8.2 familiar validation episodes 256–319.
- That is one quarter familiar: the share of familiar shapes at the familiar size in the test pool (familiar and motion,
  2 of 8 families).
- It was chosen before any fit. Stage 7.7E fitted on a half-familiar mix and disclosed the mismatch.

**Source pairs:** pair i joins familiar network i (Stage 8.2 checkpoint order) with broad network i.

## Test scenes and families

- **Scenes:** `acoustic_scene` on `TEST_SEED_8_4`. This is the Stage 8.1 scene (the seven Stage 7.6 families of one
  nuisance draw) plus an eighth family:
  - **compositions:** two held-out grammar shapes per scene, from `TEST_SHAPES_SEED_8_4`
  - 2–3 parts, never byte-identical to a library or validation shape
  - 20 px canvas, cardinal motion
  - 2 shapes × 12 pings per family
- **Unchanged families.** Adding the family changes none of the other families' latents; a unit test checks this against
  `multimodal_scene`.
- **Conditions:** south pose, standard (primary) and degraded.
- **Groups:**

  | group | families |
  |---|---|
  | familiar | familiar |
  | shape_unfamiliar | polygons, geometry, combined |
  | size_or_motion | scale_10, scale_20, motion |
  | unfamiliar_pooled | the six shifted families (the 7.7C pool) |
  | all_families | all eight |

## Predictors

All are built on the shared answer mask. Outside it, every broad source uses `hybrid_broad`, so library and smooth
differ from `hybrid_broad`, and from each other, only on the answer mask. The combinations (uniform, mixture,
fixed_prior, the novelty gates and the arbiter) also weight the familiar `hybrid` everywhere, including on the reader's
evidence pixels; inside the shadow those are 0–2% of the pixels.

| predictor | definition |
|---|---|
| network | the frozen Stage 8.2 temporal (familiar) networks alone |
| broad_network | the Stage 8.4 broad networks alone |
| hybrid | memory + familiar network (the Stage 8.3 hybrid) |
| hybrid_broad | memory + broad network |
| smooth | harmonic field on the answer mask (isotonic); hybrid_broad elsewhere |
| library | library posterior predictive on the answer mask (isotonic); hybrid_broad elsewhere |
| library_familiar | the same inference with the familiar square and triangle only |
| uniform | the plain average of the four sources (hybrid, hybrid_broad, smooth, library) |
| mixture | Stage 7.7D verified average |
| fixed_prior | Stage 7.7E control: the best rule without novelty |
| novelty_gate, novelty_verified | the novelty prior without and with verification |
| arbiter | whichever of the two the validation selected |
| hybrid_broad_perfect, smooth_perfect, library_perfect | PRIVILEGED: true acoustic evidence and true motion |
| family_oracle | PRIVILEGED: the Stage 8.2 perfect-geometry temporal posterior over the family's true templates and motion set (the compositions' catalog is built per scene) |
| best_source_by_family | PRIVILEGED, in-sample: per family and condition, the source with the lowest shadow squared error over scenes (for the arbitration gap only) |

## Regions, metrics, pooling

- **Regions** are evaluator-only, from the true acoustic regions and the Stage 7.7A categories on the true acoustic
  evidence:
  - **shadow (primary):** pixels wholly in the true acoustic shadow
  - **completion (mechanism):** categories 3 and 4 inside the dilated box
  - **far_shadow:** shadow pixels outside the box
  - **strip:** the camera's hidden strip; descriptive, for Stage 8.5
- **Primary metric:** plain Brier.
- **Pooling:**
  - per scene, family, condition and instance: sums over the 2 shapes and 12 pings, then ratios
  - instances averaged per scene
  - groups are the mean of their families per scene
  - scenes are the bootstrap unit (2,000 replicates, `BOOTSTRAP_SEED_8_4`, 95% percentile, scene-paired)
- **Removed share** (ratio of sums, pooled over the group's families and the scenes):
  (SSE hybrid − SSE predictor) / (SSE hybrid − SSE family oracle), in the shadow.
  - The family oracle is about exact on shape_unfamiliar and compositions, so the removed share there is the error
    removed relative to the hybrid.
  - Stage 7.7C's 0.70 (strip region, an oracle with real error) is context only, not a comparison.
- **Arbitration gap closed:** (SSE uniform − SSE arbiter) / (SSE uniform − SSE best_source_by_family), all families.
- **Generalization gap** (descriptive), per predictor: per scene (Brier − oracle Brier) on shape_unfamiliar minus the
  same on familiar.
- **Forcing** (secondary; the Stage 8.2 statistic):
  - IoU(prediction ≥ 0.5, familiar surface completion) − IoU(prediction ≥ 0.5, truth)
  - inside the shadow, on diagnostic frames
  - ratios of sums per scene and family

## Contrasts and verdicts (two-sided; first − second; shadow, standard)

| rule | contrast | group | question |
|---|---|---|---|
| R1 | I1: hybrid_broad − hybrid | shape_unfamiliar | does broad experience beat the familiar network? |
| R2 | I2: library − hybrid_broad | shape_unfamiliar | does explicit inference beat the network trained on the same shapes? |
| R3 | I3: library − smooth | shape_unfamiliar | does broad shape knowledge beat generic smoothness? |
| R4 | I4: library − hybrid_broad | compositions | the same as I2 on held-out combinations of the parts |
| R5 | I5: arbiter − fixed_prior | all_families | does the novelty gate beat the best rule without it? |

**Verdict:** supported if the 95% interval lies below 0, contradicted if above 0, otherwise inconclusive.

**Wording rule (frozen).** A claim that a predictor generalizes better to unfamiliar shapes rests on the
shape_unfamiliar group and the compositions family. The size_or_motion and unfamiliar_pooled groups are reported beside
them and never stand alone for it.

**Co-headlines (ratios):**
- the library's removed share on shape_unfamiliar
- the broad network's removed share on shape_unfamiliar
- the arbitration gap closed

**Secondary contrasts** (S1–S25; intervals only):
- **Other groups:** I1–I3 on size_or_motion and on unfamiliar_pooled; library − smooth and hybrid_broad − hybrid on
  compositions.
- **Familiar shapes:** hybrid_broad − hybrid and library − hybrid on familiar (breadth expected to cost here).
- **Arbitration and verification:** arbiter against library, smooth and mixture; mixture − uniform (verification;
  expected null); novelty_verified − novelty_gate.
- **Breadth within one inference:** library − library_familiar.
- **Evidence against prior:**
  - library − library_perfect: the *evidence and motion cost* (PRIVILEGED reference)
  - library_perfect − family_oracle: what the exact family prior adds beyond broad experience (PRIVILEGED; the oracle
    also uses perfect geometry)
- **Degraded condition:** I1, I2 and I5.
- **Mechanism region:** I1–I3 on the completion region.
- **Forcing:** forcing(hybrid) − forcing(hybrid_broad).

No correction for multiplicity is applied; the report says so.

## Power pilot

24 scenes on `SMOKE_SEEDS_8_4["pilot"]` (shapes from `"pilot_shapes"`), with the trained networks and calibration. The
number of test scenes is the smallest of 48, 96, 144, 192 and 240 that meets two conditions:
- **Precision:** 1.96 × SD / √N ≤ max(0.25 × |mean|, 0.002) for all five primary contrasts.
- **Time:** projected evaluation time within 120 min.

If no candidate meets the precision rule within the cap, the largest candidate within it is used. If even 48 scenes exceed
the cap, 48 are used and the pilot record flags it. The pilot's `--verify` runs before `TEST_SCENES` is set.

**Result** (`results/stage_8_4/pilot_20261130`; 24 scenes on the pilot smoke seed, with the trained networks and the
calibration; 24.9 s per scene):

| contrast | mean | SD | smallest N meeting the precision rule |
|---|---|---|---|
| I1 | −0.135 | 0.077 | 48 |
| I2 | +0.013 | 0.0094 | 48 |
| I3 | +0.013 | 0.0079 | 48 |
| I4 | +0.015 | 0.025 | 192 |
| I5 | −0.012 | 0.0063 | 48 |

The rule gives **192 test scenes** (projected 80 min). These are pilot values on a smoke seed, not results. No measure
was changed after the pilot.

## Stated risks and predictions (before the run)

1. **The sonar sees less of each object than the camera:** only the outline, never the top. Completions may depend more
   on priors than in Stage 7.7, and the removed shares may be lower than 7.7C's. Both outcomes are reported.
2. **Scale_20 is the gate's weak point.**
   - All its frames search every placement, and its novelty is about 0.
   - The cause lies in the evidence model:
     - a familiar shape that is too small only misses near cells, about 1.3 each
     - one that is too large covers lit cells, about 2.9 each

     So objects larger than familiar look familiar.
   - **Prediction:** the gate leans toward the familiar network on scale_20.
3. **Verification is expected to add little:** little is revealed later (Stage 8.3).
4. **Validation coverage.** The gates are fitted without 20 px familiar-shaped episodes or out-of-grammar shapes.
5. **library_familiar may choose the grid's upper edge,** as in Stage 7.7C. Its raw Brier falls with temperature
   because the familiar shapes fit unfamiliar evidence badly.

## Integrity

- **Seeds.** Smoke runs, the probe and the pilot generate data only from `SMOKE_SEEDS_8_4`. The 8.2 draws and the 7.7C
  shapes are reused by name and hash. No earlier seed appears as a number in any 8.4 file, and no 8.4 seed appears in
  any other file; both are scanned (whole-number matches). The pinned paths of the Stage 8.2 checkpoints carry their
  seeds inside file names (`temporal_seed…`), as in Stage 8.3; the scans do not count digits inside identifiers.
  JSON holds shares and Brier values, not pixel counts or squared-error sums.
- **Protected snapshot.** `research/stage_8/protected_sha256_before_stage_8_4.json` hashes every earlier file before
  training: all of Stage 7, 8.1, 8.2 and 8.3, documents and results included. The exceptions are the living
  `research/stage_8/PROGRESS.md` and `ROADMAP.md`.
- **Training** refuses to start without the snapshot and on any device but MPS.
- **Pilot and test runs and their verifies** refuse any device but MPS. They require exactly the three broad networks of
  the frozen training protocol and a finished training run.
- An independent code review comes before the freezes. There is one test run.
- **The training verify checks that:**
  - the data regenerate, and the familiar validation set equals Stage 8.2's
  - the experience equals Stage 7.7C's
  - the checkpoint selection rechecks and replays
  - the calibration refits within 1e-9
- **`--verify` checks that:**
  - the hashes are unchanged
  - the settings reproduce from the code
  - the scene counts agree
  - the summary reconstructs from the raw sums
  - every test scene's data digest regenerates
  - three scenes replay within a relative tolerance of 1e-6
  - the protected files are unchanged
- **Final checks:** `research/stage_8_4/run_all_verifies.sh` chains the frozen Stage 8.3 script (all unit tests and
  every Stage 7, 8.1, 8.2 and 8.3 verify), then both Stage 8.4 verifies and every seed scan.

## Deviations from the roadmap design (ROADMAP.md, 8.4)

1. **Near and convex are dropped;** smooth is the generic prior (see the probe).
2. **Regions.** The roadmap's "shadow and strip": the shadow is primary, the strip descriptive.
3. **The primary pool is shape_unfamiliar plus compositions,** with size_or_motion and the six-family pool secondary.
4. **η is re-selected** on sonar validation with the Stage 7.7D rule.
5. **The arbiter's selection mix is one quarter familiar,** matching the test pool.

## Pre-freeze changes (smoke and probe seeds only)

1. The decisions taken from the feasibility probe (above).
2. **Smoke runs.**
   - `smoke_train_20261130_a` (training and calibration, 42 s) and `smoke_20261130_b` (2 scenes, 24 s per scene); both
     verifies passed, with replay and refit differences of 0.0.
   - `smoke_20261130_a` predates a figure change.
   - Every smoke run before the review predates the review's changes; their verifies no longer pass. They are
     superseded by `smoke_train_20261130_c` and `smoke_20261130_c`.
3. **Independent code review** (a separate agent, briefed with the code and the design, not the conclusions).
   - **Result:** no blocking bug.
   - **Confirmed:**
     - no leakage into non-privileged predictors or the calibration
     - faithfulness to the Stage 7.7C/D/E rules, grid order and composition
     - the scene builder leaves the Stage 8.1 families unchanged, and no seed is shared between shapes and scenes
     - it recomputed I1–I5, the removed shares, the arbitration gap and the best-source choice from the smoke raw sums:
       they match the summary exactly (largest difference 3e-16)
   - **All findings were adopted:**
     1. the training protocol now pins the SHA-256 of the Stage 8.4 training code
     2. the report states that no multiplicity correction is applied, and marks privileged predictors and ratios
     3. the summary holds no raw squared-error sum: the ratio estimates' denominator interval is made relative
     4. the raw metrics are written last, so an interrupted run can be restarted; restarts are counted in the hashed
        `environment.json`
     5. the test protocol pins the protected snapshot, the frozen Stage 8.3/8.2/7.7C inputs and the pilot's artifact
        manifest, and checks that the pilot is a finished pilot run with the same training artifacts
     6. the single-run guard searches every nested results folder; `.DS_Store` files are excluded from run manifests
     7. the pilot rule now gives an answer when even 48 scenes exceed the time cap
     8. the diagnostic `exact_steps` was renamed `exact_offsets` (exact offsets relative to the anchor)
     9. unit tests use seed sequences distinct from every scene stream
     10. the protocol's claims about the answer mask and about seeds were corrected
   - **Disclosures it asked for:**
     - **Validation reuse.** The broad networks' epoch is chosen on all 512 grammar validation episodes, which include
       the priors (0–255) and selection (256–447) episodes. The Stage 8.2 networks were chosen on the Stage 8.2
       validation set, which includes the familiar selection episodes (256–319). Stages 7.7C–E did the same.
     - **The mix is by episodes, the score by pixels.** The selection mix is one quarter familiar by episode count. The
       score is pixel-weighted; on 6 smoke episodes the familiar share of shadow pixels was about 0.30.
     - **The primary pool was chosen after the probe** showed library − smooth changing sign between the pooled
       families and shape_unfamiliar. The choice follows the question (unfamiliar objects), not a favourable
       direction: on the probe the library lost there.
     - **The smoke training seeds its one network with the first broad seed,** as Stages 8.2 and 8.3 did; it generates
       no data.
     - **A tamper-evident anchor.** `--verify` cannot detect a coordinated change to the raw metrics of unreplayed
       scenes together with the summary and the artifact manifest. So the SHA-256 of the test run's
       `artifact_sha256.json` is recorded in `research/stage_8/PROGRESS.md` right after the run.
