# Stage 7.7A protocol: how much of unfamiliar-object reconstruction does object-centric memory solve?

Written before any test scene of this study existed.
- Machine-readable version: `protocol.json` (sha256 `389e7154…c332d432be`, frozen
  2026-11-29 11:24).
- The runner refuses to run if its settings differ from that file.
- `protocol.json` pins the SHA-256 of the analysis code (runner, pilot, memory module).

**Authorization:** `research/stage_7_7/PROPOSAL.md`, decision of 2026-11-29: Stage 7.7A
only. Not authorized: program induction, category creation, new large generative models.
No model is trained in this stage.

## Why

Stage 7.6 found that no learned system reconstructs unfamiliar objects. Hidden parts are
completed as familiar parts. A geometry-only measurement made while planning this stage
(`PROPOSAL.md`) found that much of a hidden object is not truly unseen:

| strip width | hidden object pixels seen in an earlier frame | seen in some frame | never seen |
|---|---:|---:|---:|
| 6 px | 74% | 95% | 5% |
| 16 px | 46% | 76% | 24% |
| 26 px | 27% | 50% | 50% |

The Stage 7.4/7.6-v2 example scene shows the effect directly. A crescent is fully visible,
and once the strip covers it the networks fill it with a familiar blob. So part of the
"imagination" failure may be a failure of object-centric memory. This stage measures how
much, before any constructive imagination is built (7.7B–D).

## Questions

- **Q1 (mechanism).** On hidden pixels of unfamiliar objects whose object-relative point was
  visible earlier, is a non-privileged memory more accurate than the learned temporal
  network?
- **Q2 (alignment).** How much does estimating the motion cost, compared with the true motion?
- **Q3 (headline).** What fraction of the network's hidden-region excess error over the
  privileged family oracle does memory remove?
- **Q4 (what remains).** How is the excess split between "seen before", "first seen later"
  and "never seen"? The last two are the target for constructive imagination.

## Simulator and data

- **Renderer.** The corrected Stage 7.1-v2 renderer only. Hidden-object light never reaches
  the sensor.
- **Test scenes.** Fresh seed 777300 (unit-tested as never used before), 288 scenes set by
  the pilot.
- **Families in every scene.** The seven Stage 7.6 families, from one nuisance draw per
  scene, produced by `src/underwater_retest_v2.py` (frozen; imported) and using its v2
  packets:
  - familiar
  - frozen polygons (pair cycled by scene index)
  - scale 10 and scale 20
  - geometry (crescent/chevron)
  - diagonal motion
  - combined
- **Strip width.** 0.10/0.25/0.40 by scene index mod 3.
- **Conditions.** The three 7.1 conditions.
- **Runtime checks on every scene:** v2 frames do not depend on hidden object pixels; clean
  v2 frames equal clean 7.1 frames.

## Predictors (causal: frame t uses frames 0..t)

| name | what it is | privileged? |
|---|---|---|
| `mem_est` (primary) | object memory: shape-agnostic intensity perception, motion estimated from the evidence | no |
| `mem_oracle_motion` | same memory and perception, true positions | motion only (control) |
| `mem_perfect` | memory with the true visible occupancy and true positions: pure observability | yes |
| `hybrid` | `mem_est` on hidden pixels it remembers, the v2 temporal network elsewhere (one per network seed) | no |
| `v2_temporal`, `v2_frame_only` | Stage 7.1-v2 retrained 7.2 networks, seeds 72011–72013 (checkpoint SHA-256s frozen) | no |
| `family_oracle` | v2 trajectory reference that knows the family's templates, size and motion | yes |

### The memory (`src/underwater_memory.py`)

**Assumption.** One rigid object that translates. Shape, size, motion family and speed are
not assumed.

**Perception.** The Stage 7.2 optical-intensity logistic on the per-pixel contrast to the
frame's median valid colour. It is shape-agnostic, with two parameters refit on v2 renders
of the first 512 shared familiar training episodes. A design check on smoke seed 799794
found:
- the refit is nearly identical to the frozen 7.2 weights
- visible segmentation is perfect in clean and low water
- recall is 0.88–0.91 at high turbidity
- false positives next to the strip are no higher than elsewhere (no halo artifact)

**Evidence.**
- Each visible pixel adds p to the soft object evidence at its object-relative location.
- Observations are counted exactly (integer counts), so float rounding cannot drop a
  location from memory.

**Motion estimate.** It works on the thresholded perception: a visible pixel counts as
"object" when p ≥ 0.5.
- **Anchor.** The first frame with at least one detected object pixel. A design check found
  0 detected pixels in all 207 frames whose object was fully hidden, in every condition.
- **Displacement.** Each later integer displacement (|d| ≤ 4 per axis) maximizes agreement
  with the detected observations of earlier frames. Background over background scores
  exactly 0, so neither the static background nor its tiny probabilities can bias the
  estimate.
- **Ties.** Ties prefer the previous displacement (penalty 0.001 per pixel of change).
  Stronger constant-velocity priors (penalty 1, 3, 10, 30) were no better or were worse.
- **Design check** on smoke seed 799794 (24 scenes, after the review fixes):
  - exact offset since the anchor: 98.7% of frames in clean and low water, 84.8% at high
    turbidity
  - exact frame-to-frame step: 99.8% and 89.4%
  - with true motion, the memory recalls 100% of category-2 unfamiliar-object pixels in
    clean and low water, and 86% at high turbidity, where the perception misses dim
    pixels

**Prediction.**
- Visible pixels: the current perception.
- Hidden pixels observed at least once: (object evidence + α) / (count + 2α).
- Otherwise, the fallback: 0.5 for the memory-only predictors, the network for `hybrid`.
- α is chosen from {0.01, 0.03, 0.1, 0.3, 1}. The criterion is the lowest plain Brier on
  remembered hidden pixels of 256 v2 familiar validation episodes (seed 720200), with
  estimated motion. α is chosen before any test scene and re-derived by `--verify`.

## Categories, metrics and pooling

Each pixel near the object belongs to one evaluator-only category. Categories are defined
from the true positions, in the object's box dilated by 2 px:

| category | definition | capability tested |
|---|---|---|
| 1 | visible now | perception |
| 2 | hidden now; the same object-relative point was visible earlier | memory |
| 3 | hidden now and in every earlier frame; visible later | predictive imagination |
| 4 | never visible in the sequence | structural completion |

Also reported: the whole hidden strip (the Stage 7.6 unseen region).

**Metrics:**
- balanced Brier (object and background halves)
- plain Brier (proper)
- object recall
- object Brier

**Pooling:**
- squared errors and pixel counts summed over the 12 frames of a sequence
- shapes averaged per scene
- network seeds averaged
- conditions averaged ("all")
- `unfamiliar_pooled` = mean over the six unfamiliar families

**Not reported.** Memory-only predictors in categories 3 and 4 and in the strip: their
constant fallback answers there.

## Prespecified contrasts and estimands (all in `protocol.json`)

**Primary.** Both use category 2 balanced Brier, pooled over the unfamiliar families,
conditions pooled:
- `P1_memory_vs_network`: `mem_est` − `v2_temporal`
- `P2_alignment_cost`: `mem_est` − `mem_oracle_motion`

**Co-reported (plain Brier):** `P1_plain`, `P2_plain`.

**Secondary:**
- P1 per family (including familiar)
- P1 in clean and in high water; P2 in high water
- `mem_est` − `mem_perfect` (perception + alignment)
- `hybrid` − `v2_temporal` on the whole strip: pooled, each family, familiar
- visible-pixel perception: intensity versus network

**Ratio estimands.**
- Construction:
  - sums over the six unfamiliar families, shapes, conditions and scenes of squared error
    in the category's region
  - ratio of sums, numerator and denominator resampled jointly by scene (2,000 resamples)
  - "not estimable" if the denominator's interval includes 0
- Estimands:
  - `share_memory`, `share_predictive`, `share_never_seen`: how the network's hidden-region
    excess over the family oracle splits across categories 2, 3 and 4
  - `removed_memory_<predictor>`: fraction of the category-2 excess removed by `mem_est`,
    `mem_oracle_motion` and `mem_perfect`
  - **`removed_hidden_hybrid` (headline):** fraction of the whole hidden-region excess
    (categories 2–4) removed by `hybrid`

## Decision rules (applied mechanically)

**R1 (memory beats the network on seen parts):**
- supported: P1 below 0
- contradicted: P1 above 0
- null: otherwise

**R2 (alignment costs accuracy):**
- supported: P2 above 0
- contradicted: P2 below 0
- null: otherwise

**R3 (how much memory solves), from `removed_hidden_hybrid`:**
- "most": lower end ≥ 0.5
- "less than half": upper end < 0.5
- "unresolved": otherwise
- "not estimable": the denominator interval includes 0

**Remaining target (descriptive).** `share_predictive` + `share_never_seen`.

## Scene count

Power pilot (`experiments/stage_7_7a_pilot.py`):
- pilot seed 799792, 36 scenes
- records SDs and half-widths only

Rule: the smallest multiple of 12 giving projected 95% half-widths of
- ≤ 0.01 for P1 and P2
- ≤ 0.05 for `removed_hidden_hybrid`

bounded to [96, 288].

Result: 288, the upper bound. Projected half-widths: P1 0.012, P2 0.007, `removed_hidden_hybrid` 0.053; the cap
leaves P1 and the headline slightly above target. Estimated run time 18 min. The runner reads N from `power_pilot.json`, so the analysis code is
unchanged after the pilot. `protocol_settings` refuses to run if the SHA-256 of the
runner, pilot or memory module differs from the pilot's record.

## Execution discipline

- **Seeds.** Smoke runs, the pilot and the design checks use only seeds 799791–799794;
  test data are never touched.
- **Snapshot.** `research/stage_7/protected_sha256_before_stage_7_7a.json`, taken right before
  the single evaluation.
  - Includes every earlier file, including all of Stage 7.1-v2 and Stage 7.4/7.6-v2.
  - Skips the living documents and `research/stage_7_7/` (the living roadmap).
- **Restart policy.** A rerun after a crash is allowed only if no metrics file was written.
  Metrics are written only after the whole evaluation. The runner refuses a second
  non-smoke evaluation in another folder.
- **`--verify`:**
  - re-checks hashes and the protocol
  - re-derives the calibration
  - rebuilds the summary and verdicts
  - regenerates every test scene, re-running the runtime checks
  - replays two scenes

## Changes before the freeze

An independent read-only code review ran before the pilot. Its statistics checks passed:
an independent recomputation reproduced every contrast and ratio from the smoke run. It
found two defects that would have changed results. Both were fixed before the pilot:
1. **Float32 rounding.** The perception came out in float32, so a location seen once could
   end with an observation count just below 1 and be dropped. Fix: perception in float64,
   and exact integer observation counts.
2. **Background noise.** Tiny background probabilities summed over thousands of pixels
   outweighed the tie-break and could trigger anchoring. Fix: score motion and anchoring
   on the thresholded perception; soft evidence is used only in the predictions.

It also raised two minor points, both fixed:
- a second test evaluation into another folder was not blocked
- the scene count was a constant edited after the pilot; it is now read from
  `power_pilot.json`

The motion diagnostic now also reports the exact frame-to-frame step. One early miss no
longer marks every later frame wrong.

Debug smoke runs:
- `smoke_20261129_a` ran the pre-fix code; its `--verify` no longer passes.
- `smoke_20261129_b` ran the final code and verifies.

## Known caveats

- One unitless 2-D toy. The memory's rigidity assumption is exactly true here; real objects
  deform.
- The validity mask is supplied. Categories use the true positions (evaluator-only).
- The family oracle is privileged (given the templates), so "excess over the oracle" is
  measured against an observer that knows the shape family.
- Three network seeds; intervals are conditional on them.
- No multiplicity correction. The primary contrasts are P1 and P2, and the headline
  estimand is `removed_hidden_hybrid`.
