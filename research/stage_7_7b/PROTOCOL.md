# Stage 7.7B protocol: do generic structural priors complete what memory cannot?

Written before any test scene of this study existed.
- Machine-readable version: `protocol.json` (sha256 `fcc7e838…16e4789f`, frozen 2026-11-29
  22:35).
- The runner refuses to run if its settings differ from that file.
- `protocol.json` pins the SHA-256 of the analysis code (runner, pilot, completion module).

**Authorization:** the user, 2026-11-29: "You are authorized to proceed with 7.7B"
(roadmap: `research/stage_7_7/PROPOSAL.md`, where 7.7B is "generic structural completion:
smoothness, shape-agnostic priors"). Not authorized: program induction, category creation,
new large generative models. No model is trained in this stage.

## Why

Stage 7.7A found that object-centric memory removes 36% [32%, 41%] of the learned network's
hidden-region excess error over the privileged family oracle on unfamiliar objects. Of that
excess:
- 45% lies in parts seen earlier, which memory handles
- 55% lies in parts not seen so far: 24% first seen later (category 3), 31% never seen
  (category 4)

In those two categories the network is confidently wrong on unfamiliar objects. Its plain
Brier is 0.32–0.34, worse than a constant 0.5 (0.25); the oracle's is 0.02–0.035. This stage
asks whether generic, shape-agnostic structure fills that gap: no template, no size, no
motion family.

## Questions

- **Q1 (practical).** Where memory has no evidence, does a generic prior beat the learned
  network? One prior is tested per question: smoothness (P1) and closure (P2).
- **Q2 (structure).** Does the prior add anything beyond proximity to the seen part of the
  object? Smoothness (P3) and closure (P4) against a proximity prior. A calibrated prior
  that grows from the seen object pixels could beat an overconfident network without using
  any structure, so this is the test of structure.
- **Q3 (how much).** What fraction of the network's hidden-region excess over the oracle do
  memory and a generic prior remove together?
- **Q4 (ceiling).** How much would the priors remove with perfect evidence (true visible
  occupancy and true motion)?

## Simulator and data

- **Renderer.** The corrected Stage 7.1-v2 renderer only.
- **Test scenes.** Fresh seed 778300 (unit-tested as never used before); the scene count is
  set by the pilot.
- **Scene design.** Exactly Stage 7.7A's (`experiments/stage_7_7a.py` `scene_arrays`,
  imported unchanged): one nuisance draw per scene rendered for the seven Stage 7.6
  families, strip width 0.10/0.25/0.40 by scene index mod 3, the three 7.1 conditions, and
  the runtime no-leak checks on every scene.
- **Family shapes.**

  | families | shapes | convex? |
  |---|---|---|
  | familiar, scale 10, scale 20, diagonal motion | square, triangle | about convex |
  | geometry, combined | crescent, chevron | no |
  | polygons | frozen random star-shaped polygons | generally no |

  Closure is right for the first group and wrong for the other two by construction. No prior
  contains the frozen polygon generator.
- **Prespecified family groups.** `shape_unfamiliar` = polygons, geometry, combined;
  `size_or_motion` = scale 10, scale 20, motion; `unfamiliar_pooled` = all six.

## The memory (Stage 7.7A, unchanged)

`src/underwater_memory.py` and Stage 7.7A's calibration are imported unchanged: intensity
perception, causal motion estimate, exact observation counts, soft memory value
m = (object evidence + α) / (count + 2α). Outside smoke runs the runner re-derives the
calibration and refuses to continue unless it equals Stage 7.7A's frozen
`calibration.json`.

## Where the priors answer

At frame t the memory window (the current image in object coordinates) has:
- **known cells:** observed at least once (every visible pixel, plus remembered hidden
  pixels), each with soft value m
- **unknown cells:** never observed (memory count 0); always hidden, because visible pixels
  enter the memory first

A frame is an **evidence frame** when its window holds a known cell with m ≥ 0.5.

In practice the unknown cells form a band inside the strip. The band is bounded on one side
by visible pixels and on the other by remembered pixels (at frame 0, by visible pixels on
both sides), so the priors usually see the object on both sides of the gap.

## Predictors (causal: frame t uses frames 0..t)

Every predictor except the oracle uses the network on visible pixels and on hidden pixels
that neither its memory nor (in evidence frames) its prior answers. Outside evidence frames,
each completion predictor therefore equals its hybrid. Each predictor is evaluated once per
network seed (three) and averaged.

| name | hidden, remembered | unknown (evidence frames) | privileged? |
|---|---|---|---|
| `v2_temporal` | network | network | no |
| `hybrid` (Stage 7.7A) | memory | network | no |
| `near` | memory | proximity prior | no |
| `smooth` | memory | smoothness prior | no |
| `convex` | memory | closure prior | no |
| `hybrid_perfect`, `near_perfect`, `smooth_perfect`, `convex_perfect` | perfect memory | as above | yes (true visible occupancy and true motion) |
| `family_oracle` | knows the family's templates, size and motion | | yes |

### The priors (`src/underwater_completion.py`)

**Object cells** (used by `near` and `convex`): known cells with m ≥ 0.5, without 8-connected
components of fewer than 4 cells (isolated sensor-noise detections).

No feature is capped inside the image.

- **`near` (proximity).** Chebyshev distance d to the nearest object cell (64 = no object
  cell).
- **`smooth` (smoothness).**
  - Feature: harmonic interpolation h of the known soft values into the unknown cells. This
    is the minimum-energy ("good continuation") inpainting: a 5-point Laplacian with zero
    flux across the image border.
  - Solver: solved exactly by block-tridiagonal elimination over rows, after cropping each
    frame to the columns of its unknown cells ±1. The strip can wrap around the image edge,
    so columns are coupled only when image-adjacent.
  - The solver refuses a problem in which an unknown component touches no known cell. This
    cannot happen here, because some pixels are always visible.
- **`convex` (closure).** Euclidean signed distance d of the pixel centre to the convex hull
  of the object cells.
  - Inside, d is the distance to the boundary.
  - Outside, d is minus the distance to the nearest edge or vertex.
  - With fewer than 3 hull vertices, d is minus the distance to the point or segment.
  - With no cells, d is −91.

**Calibration.** The same for every prior, so the priors differ only in the information
their feature carries:
- Each feature is oriented so that larger means "more likely object": −d for `near`, h for
  `smooth`, d for `convex`.
- It is mapped to a probability by isotonic regression: the object rates of at most 512
  quantile bins, made non-decreasing by pool-adjacent-violators weighted by pixel counts.
- The fit uses every unknown pixel of every evidence frame of the 256 v2 familiar validation
  episodes, the same episodes Stage 7.7A used to choose α.
- Estimated evidence is used for `near`, `smooth` and `convex`; perfect evidence for the
  `*_perfect` controls.
- No test data are used. `--verify` re-derives the calibration.
- The familiar validation shapes are squares and triangles, where closure is exactly true.
  So `convex` is tuned where it is right, and its losses on non-convex families are partly
  overconfidence.

## Regions, metrics and pooling

**Regions.** Evaluator-only; categories come from the frozen Stage 7.7A `pixel_categories`
(true positions, the object's box dilated by 2 px):

| region | pixels |
|---|---|
| memory | category 2 |
| predictive | category 3 |
| never_seen | category 4 |
| completion | categories 3 + 4 |
| hidden | categories 2 + 3 + 4 (the 7.7A hidden region) |
| far | hidden pixels outside the dilated box (background only) |
| **strip (primary)** | every hidden pixel; defined by the validity mask only |

Why the strip is primary: the box regions are selected with the true object position. They
favour any predictor that puts object mass next to the seen object, and a constant 0.5 would
"win" there (0.25 against the network's 0.32). On the whole strip a predictor pays for every
object pixel it imagines away from the object.

**Metrics.**
- **plain Brier (primary, proper)**
- balanced Brier (improper: it rewards hedging; co-reported only)
- object recall
- false-positive rate
- object Brier and background Brier

**Pooling:**
- statistics summed over the 12 frames of a sequence
- shapes averaged per scene
- network seeds averaged
- conditions averaged ("all")
- a family group is the mean of its families

## Prespecified contrasts (all in `protocol.json`)

Each contrast is first − second, plain Brier, `unfamiliar_pooled`, conditions pooled, with
a scene-paired bootstrap (2,000 resamples).

**Primary (strip):**
- `P1_smooth_vs_network`: `smooth` − `hybrid`
- `P2_convex_vs_network`: `convex` − `hybrid`
- `P3_smooth_vs_near`: `smooth` − `near`
- `P4_convex_vs_near`: `convex` − `near`

The predictors in each primary pair differ only on unknown pixels of evidence frames.

**Mechanism:**
- P3 and P4 on the completion region and on the far region (splits a strip-level structure
  verdict into its near-object and far parts)
- P1 and P2 on the completion, predictive, never_seen and far regions
- P1 and P2 on the completion region in balanced Brier, for comparability with Stage 7.7A

**Reference and secondary:**
- `near` − `hybrid` (strip, completion)
- `smooth` − `convex` (strip, completion)
- P1–P4 for each family group
- P1 and P2 for each of the seven families, including familiar (does a generic prior hurt
  where the learned prior is right?)
- P1 and P2 in clean and in high water

**Ceiling (privileged):**
- `smooth_perfect` − `hybrid_perfect` and `convex_perfect` − `hybrid_perfect` (strip,
  completion)
- `smooth_perfect` − `near_perfect` and `convex_perfect` − `near_perfect` (strip)

**Evidence cost:** `smooth` − `smooth_perfect` and `convex` − `convex_perfect` (completion).

## Ratio estimands

**Construction:**
- squared errors summed over the group's families, both shapes, the three conditions and the
  scenes (seeded predictors averaged over seeds)
- ratio of sums, with numerator and denominator resampled jointly by scene (2,000 resamples)
- "not estimable" if the denominator's interval includes 0
- excess = network − oracle; gain = network − predictor

**Estimands:**
- **Replication of Stage 7.7A:** `share_memory`, `share_predictive`, `share_never_seen`,
  `removed_hidden_hybrid`.
- **Co-headlines (proper region):** `removed_strip_smooth` and `removed_strip_convex`.
  `removed_strip_hybrid` (memory alone) and `removed_strip_near` are also reported.
- **What each prior adds beyond memory:** `added_strip_{near, smooth, convex}` = (hybrid −
  prior) squared error over the network's strip excess (= `removed_strip_X` −
  `removed_strip_hybrid`). Memory alone may already remove close to half of the strip
  excess, so these are always reported next to R5.
- **Mechanism (descriptive):** `removed_completion_{near, smooth, convex}` and the ceilings
  `removed_completion_{near,smooth,convex}_perfect`. These are fractions of the network's
  category 3+4 excess, comparable with the 55% target.
- **Comparable with the 7.7A headline:** `removed_hidden_{smooth, convex}` (box categories
  2–4).
- **Family groups:** `removed_{strip,completion}_{smooth,convex}` for `shape_unfamiliar` and
  `size_or_motion`.

## Decision rules (applied by code)

**Three-way rule.** Used by every verdict below except R5:
- supported: the interval is below 0
- contradicted: the interval is above 0
- null: otherwise

**Verdicts:**
- **R1 (smoothness beats the network):** P1.
- **R2 (closure beats the network):** P2.
- **R3 (smoothness adds to proximity):** P3 on the strip; R3m on the completion region
  (mechanism).
- **R4 (closure adds to proximity):** P4 on the strip; R4m on the completion region
  (mechanism).
- **R5 (how much memory and the prior solve):** one verdict each from `removed_strip_smooth`
  and `removed_strip_convex`:
  - "most": lower end ≥ 0.5
  - "less than half": upper end < 0.5
  - "unresolved": otherwise
  - "not estimable": the denominator interval includes 0

**Without a verdict:** the box-region ratios and the ceilings are descriptive.

## Scene count

Power pilot (`experiments/stage_7_7b_pilot.py`):
- pilot seed 799802, 36 scenes
- records SDs and half-widths only

Rule: the smallest multiple of 12 giving projected 95% half-widths of
- ≤ 0.0015 plain Brier for P1–P4
- ≤ 0.05 for `removed_strip_smooth` and `removed_strip_convex`

bounded to [96, 288]. For scale: Stage 7.7A's hybrid − network strip contrast had a
scene-level SD of about 0.019.

Result: **192 scenes.**
- Scene-level SDs on the pilot: P1 0.0106, P2 0.0092, P3 0.0040, P4 0.0018. Every primary
  contrast was defined in every pilot scene.
- Ratio bootstrap half-widths at 36 scenes: 0.086 (`removed_strip_smooth`), 0.085
  (`removed_strip_convex`).
- Projected half-widths at 192 scenes: P1 0.0015, P2 0.0013, P3 0.0006, P4 0.0003, and 0.037
  for each co-headline ratio. P1 set the count.
- Estimated run time: 17 min.

The runner reads N from `power_pilot.json`, so the analysis code is unchanged after the
pilot. `protocol_settings` refuses to run if the SHA-256 of any of these differs from the
pilot's record:
- the runner and the pilot
- the completion module
- the frozen Stage 7.7A code it imports (`src/underwater_memory.py`,
  `experiments/stage_7_7a.py`)

## Execution discipline

- **Seeds.** Smoke runs, the pilot, unit tests and design checks use only seeds
  799801–799804. Test data are never touched before the single evaluation.
- **Snapshot.** `research/stage_7/protected_sha256_before_stage_7_7b.json`, taken right before
  the single evaluation.
  - Includes every earlier file, including all of Stage 7.1-v2, Stage 7.4/7.6-v2 and
    Stage 7.7A.
  - Skips the living documents and `research/stage_7_7/` (the living roadmap).
- **Restart policy.** A rerun after a crash is allowed only if no metrics file was written.
  Metrics are written only after the whole evaluation. The runner refuses a second
  non-smoke evaluation in another folder.
- **`--verify`:**
  - re-checks hashes and the protocol
  - re-derives the calibration, including the Stage 7.7A reproduction
  - rebuilds the summary and verdicts
  - regenerates every test scene, re-running the runtime checks
  - replays two scenes

## Design checks and changes before the freeze

These used only the dedicated design-check seed 799804, the unit-test seed 799803 and the
familiar validation data. They checked the implementation; no prior was chosen or tuned on
predictive performance in any test-like scene.

**Design checks:**
- The harmonic solver matches a dense solve to about 1e-15.
- The full calibration takes 26 s and reproduces Stage 7.7A's perception and α exactly.
- On 12 design-check scenes (5.3 s per scene), with the final code:
  - The priors answer 81% of the completion-region pixels with estimated evidence (61% at
    high turbidity) and 91% with perfect evidence. The rest lie in frames without object
    evidence (answered by the network) or are wrongly remembered under misestimated motion.
  - 96% of frames are evidence frames with estimated evidence, 98% with perfect evidence.
  - The motion offset is exact in 92% of anchored frames (82% at high turbidity).
- The example figures behave as designed:
  - When the object has been seen on only one side of the gap, every prior is weak, because
    none can know how far the object extends.
  - When it has been seen on both sides, closure and smoothness fill the gap.

**Visualization rule.** The first smoke run's example (scene 0) showed no hidden object: in
that scene the object never passes under the strip, the problem Stage 7.7A disclosed. Before
the pilot the rule was changed to the first scene in which a candidate has at least 100
category 3+4 object pixel-frames. The rule uses geometry only.

**Independent code review (read-only, before the pilot).** Checks it ran passed:
- the harmonic solver against dense solves on 913 images (maximum error 8e-15), including
  wrapped strips, image borders and padded columns
- hull orientation and degenerate hulls; components and Chebyshev distances by brute force
- the metric table, ratio sums and region table, recomputed from the smoke raw metrics
- seed averaging, causality, the pilot arithmetic and the verdict logic
- the calibration: familiar data only, and Stage 7.7A reproduced

It found one defect that would have changed results. It was fixed before the pilot:
1. **Hull distance outside the hull.** The closure feature used the minimum signed distance
   to the edge lines. Beyond a corner that understates the distance, toward 0 at sharp
   corners. Fix: outside the hull, minus the Euclidean distance to the nearest edge or
   vertex. Unit tests were added: a square corner, a thin triangle, and dense sampling of
   the boundary.

Minor points, all fixed:
- the R5 rule names now match the code
- wording: outside evidence frames each completion predictor equals its hybrid, not the
  network
- a contrast that no scene defines now gets the verdict "undefined" rather than "null"
- a stricter replay in `--verify`: exact pixel counts, 1e-6 relative tolerance, and the
  diagnostics and shape names compared
- the frozen Stage 7.7A code that the runner imports is pinned in the protocol
- the pilot no longer crashes on a contrast defined in fewer than two scenes

Not changed, and disclosed under the caveats: predictions are stored as float32, and
`execution.log` is not hashed.

**Calibration change (after a further review; validation data only).** The first design
capped `near` at 8 px and `convex` at ±5 px, and calibrated each with a two-parameter
logistic.
- **Problem.** On the familiar validation pixels the caps lumped unlike pixels. The object
  rate was 7.6% at 8–10 px from the seen object cells but 0.25% beyond 20 px.
- **Consequence.** `near` and `convex` gave every far pixel a probability floor (about 0.012
  and 0.020) that `smooth` did not have (about 0.003). This would have biased the strip-level
  structure contrasts for reasons unrelated to structure.
- **Why not just remove the caps.** A logistic on uncapped distances fits badly: one slope
  cannot follow both the steep drop next to the object and the long tail.
- **Fix.** No caps inside the image, and the same isotonic calibration for every prior.

Results on the familiar validation unknown pixels:

| prior | validation Brier, old → new | mean probability beyond 20 px (new) |
|---|---|---:|
| `near` | 0.0250 → 0.0241 | 0.0020 |
| `convex` | 0.0254 → 0.0217 | 0.0018 |
| `smooth` | 0.0201 → 0.0200 | 0.0027 |

The object rate beyond 20 px is 0.0025. P3 and P4 on the far region and the
`added_strip_*` ratios were added at the same time.

**Smoke runs:**
- `smoke_20261129_a`: code from before the review; its `--verify` no longer passes.
- `smoke_20261129_b`: after the review fixes, before the calibration change; its `--verify`
  no longer passes.
- `smoke_20261129_c`: final code; it verifies.

## Known caveats

- One unitless 2-D toy. Rigidity and pure translation are exactly true here.
- The priors answer only in evidence frames. Elsewhere each completion predictor equals its
  hybrid, so P1–P4 measure the priors exactly where they answer. The diagnostics report how
  much of the completion region that covers.
- Predictions are stored as float32, as in Stage 7.7A. This can move a probability within
  6e-8 of 0.5 across the threshold used for recall and false-positive counts; no Brier score
  is affected.
- The validity mask is supplied. Categories use the true positions (evaluator-only).
- Calibration uses familiar shapes only (see above).
- The family oracle and the `*_perfect` controls are privileged.
- Three network seeds; intervals are conditional on them.
- No multiplicity correction. The primaries are P1–P4 and the co-headlines
  `removed_strip_smooth` and `removed_strip_convex`.
