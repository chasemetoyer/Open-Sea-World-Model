# Stage 7.7C protocol: compositional imagination for unfamiliar objects

Written before any test scene of this study existed.
- Machine-readable version: `protocol.json` (sha256 `8afda7bb…0a2274ce`, frozen 2026-11-29
  00:29 on 30 November). The runner refuses to run if its settings differ from that file.
- `protocol.json` pins the SHA-256 of the analysis code: the runner, pilot, inference and grammar
  modules, the training script, and the frozen Stage 7.7A/B code they import.
- Training of the broad networks has its own frozen protocol: `training_protocol.json` (sha256
  `741523f0…aa0fb936d`, frozen 23:27, before training).

**Authorization:** the user, 2026-11-29: "Proceed with 7.7C, then 7.7D, and then do the
arbitration study if you still see it as a needed fit". Not authorized: full program induction,
category creation, a large generative model. Only the small Stage 7.2 perception network is
retrained, with the Stage 7.2 recipe, on broader shapes.

## Why

Stage 7.7B found that generic priors (smoothness, closure) beat the learned network on unfamiliar
shapes. But they cannot know how far an object extends beyond what was seen: even with perfect
evidence, smoothness removes only 47% of the not-yet-seen excess. The privileged family oracle,
told the family's two templates, is near perfect. The open question is whether broad structural
knowledge of shapes, learned from experience, recovers that extent without being told the family.

## Questions

- **Q1.** Where memory is silent, does explicit Bayesian inference with a library of composed
  shapes beat a network trained on exactly the same shapes? (P1)
- **Q2.** Does the compositional prior beat generic smoothness (Stage 7.7B)? (P2)
- **Q3.** Do both answers hold on held-out combinations of the parts: new grammar shapes, never
  identical to a library shape? (P1c, P2c)
- **Q4.** How much of the hidden-region problem do memory and the library solve together? (R4)

## The part grammar and the experience

**Grammar** (`src/underwater_grammar.py`, fixed before any 7.7C data). A shape is the union of
1–3 parts.
- **Parts.** Each part is a rectangle, an ellipse or an isosceles triangle.
  - Major extent: U[4, 20], so a part may span the canvas.
  - Minor extent: U[3, major].
  - Rotation: a multiple of 15°.
- **Assembly.** The first part is centred. Each later part is centred on a random boundary pixel
  of the union so far.
- **Rejection.** A shape is redrawn if its bounding box exceeds the 20 × 20 canvas or its area is
  below 25.

This is a generic primitive set (boxes, ellipses, wedges) combined by union, as in part-assembly
models.

The design check below gives the resulting sizes. Rasterizing a thin rotated tip leaves exactly one
stray pixel in about 1% of shapes; nothing else is disconnected.

**Experience** (`experiments/stage_7_7c_train.py`). The same for the Bayesian model and the broad
network:
- **Library.** 4,096 grammar shapes (seed 779100).
- **Broad network.**
  - The Stage 7.2 temporal PerceptionNet with the Stage 7.2 recipe.
  - Trained on 4,096 v2 episodes: the Stage 7.2 familiar training draws with library shape i in
    episode i. The two training sets differ in their shapes and, because the 20 px canvas allows 45
    rather than 50 start positions per axis, in the exact object positions and bounces. The
    training script's own docstring says they differ "only in their shapes"; that is imprecise,
    and it affects only the broad-versus-familiar network comparison (S1). The training
    protocol's "uniform 1-3" parts describes the draws before rejection; the accepted library
    holds 1,426, 1,509 and 1,161 shapes with 1, 2 and 3 parts.
  - Three seeds, 779611–779613.
- **Validation.** 512 episodes (the Stage 7.2 validation draws) with held-out grammar shapes (seed
  779200, never identical to a library shape). They are used for checkpoint selection and, the
  first 256 of them, for calibrating the priors.

## Test families

- the seven Stage 7.6 families, rendered exactly as in Stages 7.7A–B
- **`compositions` (new):** two held-out grammar shapes per scene, drawn from seed 779400
  - 2–3 parts
  - never identical to a library or validation shape
  - 20 px canvas, cardinal motion, the scene's nuisance draw

The compositions family is added to the families dictionary of the frozen
`shifted_scene_both_renderers`. Its template names carry the prefix `polygon_` only so that the
frozen template lookup returns them. Scenes use test seed 779300, with strip width 0.10/0.25/0.40
by scene index mod 3, three conditions, and runtime no-leak checks on every scene.

Family groups:

| group | families |
|---|---|
| `unfamiliar_pooled` | the six Stage 7.6 shifted families |
| `shape_unfamiliar` | polygons, geometry, combined |
| `size_or_motion` | scale 10, scale 20, motion |
| `held_out_compositions` | compositions |

## Predictors

All predictors use the Stage 7.7A memory (perception, motion estimate, α), unchanged and
reproduced exactly.

**Answer mask** (shared). The hidden pixels whose object-relative cell has never been observed, in
frames whose memory window holds a noise-filtered object cell (Stage 7.7B `object_cells`). Every
completion predictor answers exactly these pixels and equals `hybrid_broad` elsewhere.

| name | answer on the answer mask | privileged? |
|---|---|---|
| `v2_temporal`, `hybrid` | familiar network; Stage 7.7A hybrid (reference) | no |
| `v2_broad`, `hybrid_broad` | broad network; memory + broad network | no |
| `smooth` | Stage 7.7B harmonic interpolation | no |
| `library` | Bayesian inference with the 4,096-shape library | no |
| `library_familiar` | the same inference with only the familiar square and triangle | no |
| `hybrid_broad_perfect`, `smooth_perfect`, `library_perfect` | the same with perfect evidence | yes |
| `family_oracle` | knows the family's templates, size and motion | yes |

### Library inference (`src/underwater_compositional.py`)

- **Evidence weight.** For known cells, W(u) = logit(clip(m(u), 0.05, 0.95)), where m is the soft
  memory value; unknown cells weigh 0.
- **Score.** The score of shape s with its canvas at p is Σ_u S_s(u − p) W(u). This is the exact
  log-likelihood under independent cells, up to a constant.
- **Prior.** Uniform over library shapes, and for each shape uniform over the positions that keep
  it inside the image.
- **Posterior.** softmax(score / τ + log prior). The predictive occupancy of a cell is the
  posterior mass of the hypotheses covering it.
- **Placements.** Only canvases that cover the bounding box of the filtered object cells are
  searched. This is a modelling assumption: the object covers every filtered object cell. If no
  canvas covers the box, every position is searched, and the frame is counted as "relaxed".
- **Implementation.** Dense float64 matrix products; bitwise deterministic. A unit test shows the
  result equals a brute-force posterior.

### Calibration

All calibration uses held-out grammar validation episodes only; no test data.
- **Temperature τ.** Chosen from {1, 2, 4, …, 128} by the lowest plain Brier on answered
  pixels, separately for each library and evidence type.
- **Isotonic map.** Each predictor's raw value (harmonic h, or the library predictive at its τ)
  then gets the Stage 7.7B isotonic calibration.

## Regions, metrics and pooling

Exactly as Stage 7.7B:
- **Primary metric:** plain Brier.
- **Primary region:** the whole hidden strip.
- **Other regions:**
  - completion (categories 3 + 4): mechanism
  - far (hidden pixels outside the dilated box)
- **Pooling:**
  - statistics summed over the 12 frames of a sequence
  - shapes averaged per scene
  - network seeds averaged
  - conditions averaged
  - a family group is the mean of its families

## Prespecified contrasts

Each contrast is first − second, plain Brier on the strip, conditions pooled, with a scene-paired
bootstrap (2,000 resamples).

**Primary:**
- `P1`: `library` − `hybrid_broad`, `unfamiliar_pooled`
- `P2`: `library` − `smooth`, `unfamiliar_pooled`
- `P1c`, `P2c`: the same on `held_out_compositions`

**Mechanism:** P1 and P2 on the completion, predictive, never-seen and far regions; P1c and P2c on
the completion region.

**Secondary:**
- `hybrid_broad` − `hybrid` (does broad experience help the network?), pooled, compositions and
  familiar
- `library` − `library_familiar` (breadth within the same inference), pooled and compositions
- P1 and P2 per family group, per family, and in clean and high water

**Ceiling (privileged):** `library_perfect` − `hybrid_broad_perfect` and `library_perfect` −
`smooth_perfect`.

**Evidence cost:** `library` − `library_perfect` in the completion region.

## Ratio estimands

**Construction.** Ratios of sums with a joint scene bootstrap. The excess is the familiar network
minus the oracle, as in Stage 7.7B.

**Estimands:**
- `removed_strip_{hybrid, hybrid_broad, smooth, library, library_familiar, library_perfect}`
  - the co-headline is `removed_strip_library`
  - also for the compositions family and for the shape-unfamiliar and size-or-motion groups
- `added_strip_library`: (`hybrid_broad` − `library`) over the excess
- `removed_completion_*`: mechanism

## Decision rules (applied by code)

**Three-way rule.** Used by R1–R3:
- supported: the interval is below 0
- contradicted: the interval is above 0
- null: otherwise
- undefined: no scene defines the contrast

**Verdicts:**
- **R1:** P1. **R2:** P2. **R3a:** P1c. **R3b:** P2c.
- **R4 (how much):** from `removed_strip_library`:
  - "most": lower end ≥ 0.5
  - "less than half": upper end < 0.5
  - "unresolved": otherwise
  - "not estimable": the denominator interval includes 0

**Descriptive.** Every other ratio, the ceilings and the expressibility covariate.

**Expressibility covariate.** Computed in the run, after everything was frozen: for every test
template, the best IoU with any library shape over all translations. It reports where the grammar
can express a family's shapes. It was never used to change anything. The grammar was designed by
someone who knew the test families:
- squares, triangles and, approximately, chevrons are expressible
- crescents (which need subtraction) and the frozen star polygons are expressible only roughly

## Scene count

Power pilot (`experiments/stage_7_7c_pilot.py`):
- pilot seed 799812, 36 scenes
- records SDs and half-widths only

Rule: the smallest multiple of 12 giving projected 95% half-widths of
- ≤ 0.0015 for P1 and P2
- ≤ 0.003 for P1c and P2c (a single family)
- ≤ 0.05 for `removed_strip_library`

bounded to [96, 288].

Result: **168 scenes.**
- Scene-level SDs on the pilot: P1 0.0020, P2 0.0016, P1c 0.0023, P2c 0.0035. Every primary
  contrast was defined in every pilot scene.
- The ratio's bootstrap half-width at 36 scenes was 0.105.
- Projected half-widths at 168 scenes: P1 0.0003, P2 0.0002, P1c 0.0004, P2c 0.0005, and 0.049 for
  `removed_strip_library`. The ratio set the count.
- Estimated run time: 28 min.

The runner reads N from `power_pilot.json`. `protocol_settings` refuses to run if the SHA-256 of any
analysis-code file differs from the pilot's record.

## Execution discipline

- **Seeds.** Smoke runs, the pilot, unit tests and design checks use only seeds 799811–799817
  (799816 and 799817 for the smoke and pilot compositions shapes). The
  experience seeds (779100, 779200, 779611–779613) generate no test data.
- **Snapshot.** `research/stage_7/protected_sha256_before_stage_7_7c.json`, taken right before the
  single evaluation. It includes every earlier file, including all of Stages 7.7A and 7.7B.
- **Restart policy.** A rerun after a crash is allowed only if no metrics file was written. A second
  non-smoke evaluation is refused.
- **`--verify`:**
  - re-checks hashes and the protocol
  - re-derives the calibration, including the 7.7A reproduction, and the expressibility covariate
  - rebuilds the summary and verdicts
  - regenerates every test scene with the no-leak checks
  - replays two scenes with exact pixel counts
- **Training `--verify`:** re-checks the training artifacts and code, regenerates the training and
  validation data, and replays the validation selection of every checkpoint.

## Design checks and changes before the freeze

These used only the design-check seed 799814, the unit-test seed 799813 and the experience
(library and grammar validation) data. They checked the implementation and the modelling
choices the advisor flagged. No predictor was chosen on predictive performance in any test-like
scene.

**Design review before any code** (advisor). Three points were fixed:
- one shared answer mask for every completion predictor
- pruning treated as a modelling assumption, with relaxation to all positions instead of "no
  answer"
- part extents set by a stated principle (a part may span the canvas)

The advisor also asked for:
- a wider temperature grid
- a bitwise reproducibility check
- the expressibility covariate

**Grammar** (2,000 design-check shapes, prior samples only):
- parts: 32% one part, 38% two, 30% three
- largest side: median 15 px, 5–95% range 8–20 px; 28% are at least 18 px
- area: median 98 pixels
- about 1% of shapes carry exactly one stray pixel from a rasterized thin tip

**Reproducibility and speed.** Library inference and the whole calibration are bitwise
reproducible: the calibration was run twice and the results compared bit for bit. Inference takes
about 14 ms per frame for 6 temperatures; an evaluated scene takes 10 s.

**Temperatures (grammar validation).** First grid {1, …, 32}:
- the broad library chose τ = 4, inside the grid
- the familiar-only library chose 32, the grid's edge

The grid was widened to {1, …, 128}. The familiar-only library still chose the edge (128), with
validation Brier still falling there: two templates are a misspecified model of grammar shapes,
so it approaches the prior-only limit. This affects only the secondary breadth contrast (S2).

Calibrated validation Brier on answered pixels:

| predictor | estimated evidence | perfect evidence |
|---|---:|---:|
| library | 0.0082 (τ = 4) | 0.0090 (τ = 4) |
| smooth | 0.0105 | 0.0125 |
| library_familiar | 0.0094 | |
| constant base rate | 0.0157 | |

**Pruning** (40 grammar validation episodes, 125 frames). Restricting placements to canvases that
cover the seen object cells is the better model, not only a faster one. Plain Brier on unknown
cells, pruned against full search:

| τ | pruned | full search |
|---:|---:|---:|
| 1 | 0.0099 | 0.0102 |
| 4 | 0.0094 | 0.0117 |
| 16 | 0.0102 | 0.0143 |

- At τ = 4 the two agree in the median frame (difference 1e-5).
- In about 10% of frames they differ by more than 0.3 at some cell. These are frames with only a
  few seen object cells, where the full search spreads its hypotheses away from what was seen.

**Design-check scenes** (12 scenes):
- The priors answer 92% of category 3 + 4 pixels with estimated evidence (91% for compositions)
  and 98% with perfect evidence.
- About 1% of frames need the relaxed full search: 0.15 frames per sequence, and none for
  compositions or with perfect evidence.
- The motion offset is exact in 91% of anchored frames.
- The example figure behaves as designed. The library extends a half-seen square as a rectangle
  with exactly the seen height, where smoothing gives a rounded blur.

**Training** (frozen protocol, then trained once). Selected epochs 12, 13 and 10; validation
unseen Brier 0.0120–0.0122. `--verify` passes: data regenerated, code unchanged, validation
replay 0.0. The smoke training `smoke_train_20261129_a` also verifies.

**Independent code review (read-only, before the pilot).** It found no defect that would change
results. Checks it ran passed:
- library inference against a brute-force loop on 36 random cases, including image borders, the
  relaxed search and the familiar library (largest difference 7e-15)
- the seven original families bitwise identical to Stage 7.7A's scenes; the compositions family
  sharing masks, positions and noise draws with its siblings; the oracle receiving the right two
  templates; the `polygon_` names reaching only the template lookup and the per-scene oracle cache
- every completion predictor equal to its hybrid outside the answer mask; seed averaging picking
  exactly each label's own seeds
- P1, P2, P1c, S2, `removed_strip_library` and `added_strip_library` recomputed independently
  from the smoke raw metrics, matching to about 1e-16
- the calibration re-deriving bit for bit in a fresh process, with one BLAS thread and with the
  default; at full size it reproduces Stage 7.7A's memory calibration and picks τ = 4

Fixed before the pilot:
1. **Shared random streams in smoke and pilot runs.** Their compositions shapes used the scene
   seed. numpy's `SeedSequence([seed, i])` equals `SeedSequence([seed, i, 0])`, which is the
   scene's nuisance stream, so shape i shared random bits with scene i's draw. The real run was
   unaffected (shapes 779400, scenes 779300). The smoke and pilot shapes now have their own seeds,
   799816 and 799817.
2. Minor: the relaxed-frame diagnostic is now a fraction of frames, like the answer-frame
   diagnostic; P2's description now says what "smoothness" means here.

Checked and left as is:
- **`library_familiar` at τ = 128, the edge.** The reviewer extended the grid on validation data:
  raw Brier keeps falling, but the isotonic-calibrated Brier, which the predictor actually uses, is
  best at 128 (0.00937, against 0.00945 at 512 and 0.00972 at τ → ∞). The edge does not
  under-tune it.
- **τ chosen by raw rather than calibrated Brier.** This could only under-tune `library`, which
  makes any "supported" verdict conservative.
- **Calibration asymmetry.** The priors get isotonic maps fitted on answered validation pixels; the
  broad network does not (as in Stage 7.7B). Disclosed.

**Smoke runs:**
- `smoke_20261129_a`: code from before the review; its `--verify` no longer passes.
- `smoke_20261129_b`: final code.

## Known caveats

- One unitless 2-D toy; rigidity and pure translation are exactly true here.
- **The grammar is given, not learned.** The experience is many composed shapes; learning the
  primitives themselves is not tested.
- **The library is a finite sample of the grammar.** Held-out compositions are matched only
  approximately.
- **Pruning is a modelling assumption.** Searching only covering canvases assumes the object
  covers every filtered object cell. The design check reports how much it changes the posterior.
- **Privileged evaluation.** The validity mask is supplied, and the categories use the true
  positions (evaluator-only). The oracle and the `*_perfect` controls are privileged.
- **Network seeds.** Three seeds per network kind; intervals are conditional on those networks.
- **Storage and logging.** Predictions are stored as float32; `execution.log` is not hashed.
- **No multiplicity correction.** The primaries are P1, P2, P1c and P2c, and the co-headline is
  `removed_strip_library`.
