# Stage 7.1-v2 protocol: turbidity re-test with a physically ordered occluder

Written before any Stage 7.1-v2 test scene was generated. The machine-readable,
frozen versions are `training_protocol.json` (sha256 `69ecf528…03f3dc`, frozen
2026-11-29 04:04, before retraining began) and `protocol.json` (sha256
`0fa052d3…874249`, frozen 04:15, before any test scene existed). Both runners
refuse to run if their settings differ from these files.

## Why

Stage 7.2 found that high turbidity made hidden-region reconstruction *better*
(H3 contradicted: temporal network, high − clean unseen balanced Brier −0.0101
[−0.0153, −0.0055]). Its exploratory E1 traced this to the Stage 7.1 renderer.
7.1 blurs the whole image and only then removes the strip, so a hidden object's
light leaks into visible pixels, and the leak grows with turbidity. 7.4 and 7.6
showed the same reversal. This study builds a corrected simulator version and
re-tests the question.

## Questions

- **Q1 (primary).** Once hidden-object light can no longer reach visible pixels,
  does turbidity hurt hidden-region reconstruction?
- **Q2.** Was the 7.2 reversal a leakage artifact?

## Simulator: Stage 7.1-v2 (`src/underwater_environment_v2.py`)

Stage 7.1 (`src/underwater_environment.py`) is frozen and imported unchanged.
v2 changes one thing: the strip becomes an opaque occluder composited into the
scene radiance and depth *before* attenuation, blur, noise and clipping:

    J' = J with strip pixels := occluder albedo,  D' = D with strip pixels := occluder depth
    I  = clip(blur(J'·T(D') + B·(1 − T(D'))) + noise), strip pixels then zero-filled

Occluder: a matte body with the 7.1 background albedo (0.035, 0.045, 0.055) at
depth 1.0, in front of every object (objects are at depths 2–6). Its footprint
is exactly the 7.1 strip. Nothing else changes: latent episodes, masks,
packets, conditions, blur, noise stream, clipping. The module docstring lists
every difference and the idealization. Unit-tested consequences
(`tests/test_stage_7_1_v2.py`, 16 tests):
- The clean condition is bit-identical to 7.1.
- A zero-width strip gives output bit-identical to 7.1 in every condition.
- An object fully behind the occluder leaves every pixel bit-identical to an
  empty scene, at clean, low, high and random training optics. The same object
  in 7.1 does leak.
- Frames depend only on the visible part of the object.
- Pixels beyond the blur radius of the strip match 7.1 exactly.
- The privileged v2 reference's sufficient statistics match brute-force blurs.

## Data and predictors

- **Retraining** (`experiments/stage_7_1_v2_train.py`, `training_protocol.json`).
  The frozen 7.2 networks learned from leaky 7.1 images. On v2 images their
  mismatch is zero in clean water and grows with turbidity, which biases their
  high − clean contrast. So the 7.2 networks are retrained on v2 renders. Only
  the renderer changes: the scene draws (seeds 720100/720200; 4,096/512
  episodes), optics distribution, architecture, recipe (15 epochs, AdamW, …),
  network seeds 72011–72013 and selection rule are the same. These blocks are
  copied from the frozen 7.2 protocol, and the training function is imported
  unchanged.
- **Test.** Fresh seed 771300, which appears in no earlier file (unit-tested).
  The design is the 7.2 paired-scene design with familiar shapes only (square,
  triangle) and strip widths 0.10/0.25/0.40 by scene index mod 3. Every scene
  is rendered from one latent episode by both renderers (7.1 and v2) in the
  three exact 7.1 conditions (clean, low, high).
- **Predictors:**
  - all-empty and coordinate-prior baselines
  - the frozen 7.2 frame-only and temporal networks (checkpoint SHA-256s frozen)
  - the v2-retrained frame-only and temporal networks
  - the privileged exact-enumeration reference matched to each renderer: the
    7.2 `SimulatorReference` for 7.1 images, the new `SimulatorReferenceV2` for
    v2 images (same hypothesis space and radiance integral, with the v2
    observation model)
- **Scene count.** 720, set by a power pilot on smoke seed 799774
  (`power_pilot.json`). All contrasts, metrics and rules were written before
  the pilot; the pilot set only N. The rule: the smallest N giving a projected
  95% half-width ≤ 0.0025 on the unseen-balanced-Brier high − clean contrast,
  bounded to [240, 720]. It reached the cap.
- **Metrics and aggregation (as in 7.2).** Unseen, deep-unseen (more than 5
  columns inside the strip) and visible regions; Brier, balanced Brier, IoU,
  recall and more. Aggregation: frames → sequence mean → mean over the two
  shapes per scene → seeds averaged. Scenes are the bootstrap unit: 2,000
  paired resamples, seed 771900, 95% percentile intervals.
- **Fully hidden frames.** No visible object pixel and at least one hidden
  object pixel; this is the 7.2 E1 selection, now prespecified.

## Prespecified contrasts (35; all in `protocol.json`)

Main ones (high − clean unless stated; positive = turbidity hurts):

| id | predictor | renderer | metric | role |
|---|---|---|---|---|
| T1_unseen / T1_deep | v2 temporal | v2 | unseen / deep balanced Brier | **primary** |
| T1_unseen_plain | v2 temporal | v2 | unseen Brier | co-reported (proper score) |
| T1_frame_* | v2 frame-only | v2 | unseen / deep balanced | secondary |
| T1_high_minus_low_* | v2 temporal | v2 | high − low (noise held at 0.025) | secondary |
| T1_visible | v2 temporal | v2 | visible balanced Brier | descriptive (mechanism) |
| T2_reference_unseen_plain | reference temporal | v2 | unseen Brier | ideal-observer check |
| T3_frozen_* | frozen 7.2 temporal / frame-only | v2 | unseen / deep balanced | secondary, confounded |
| A1_replication_frozen_unseen | frozen 7.2 temporal | 7.1 | unseen balanced | artifact rule |
| A1_interaction_reference_unseen | reference temporal | both: (high−clean)v2 − (high−clean)7.1 | unseen balanced | artifact rule |
| A1_interaction_frozen_* , A1_world_* | frozen / v2 temporal | both | unseen / deep | secondary |
| A2_interaction_reference_frame | reference frame-only, fully hidden frames | both | unseen balanced | artifact rule |
| A2_* (others) | frame-only predictors, fully hidden frames | 7.1 / v2 / both | unseen balanced, plain | secondary |

## Decision rules (applied mechanically by the runner)

"Above 0" means the interval's lower end is > 0; "below 0" means its upper end is < 0.

- **Q1**, from T1_unseen and T1_deep:
  - supported: both above 0
  - partially supported: exactly one above 0 and neither below 0
  - mixed: one above 0 and one below 0
  - contradicted: any below 0 and none above 0
  - null: both include 0. Meaning: no detectable effect at this N. If neither
    interval is below 0, the reversal does not recur, but "turbidity hurts" is
    not shown.
- **T2 (ideal observer).** Outcomes: turbidity costs information (above 0); no
  detectable cost (includes 0); better when turbid (below 0, which would be a
  leakage signature or a bug).
  - In v2, high turbidity is a garbling of clean, so exact Bayes cannot gain in
    expected plain Brier.
  - The pilot found the v2 reference turbidity-invariant (0.0000, SD < 5e-5),
    because v2 images depend only on the visible occupancy, which an ideal
    observer still recovers. So T2 is expected to be ≈ 0.
  - These labels were reworded after the pilot from "passes / inconclusive /
    fails"; the intervals they map to are unchanged.
- **Q2 supported** requires all four of:
  - A1_replication_frozen_unseen below 0 (the reversal replicates under 7.1 on
    fresh scenes)
  - A1_interaction_reference_unseen above 0
  - A2_interaction_reference_frame above 0
  - T1_unseen not below 0

  Not supported: either reference interaction is below 0, or neither is above
  0. Partially supported: otherwise.
  - The references isolate the leak because each knows its renderer exactly,
    including the v2 occluder halo. The frozen networks' interactions also
    contain their mismatch to the halo, so they are secondary.
  - This rule was tightened after the pilot and before freezing. Before, it
    also required the frozen-network interactions and did not require
    T1_unseen, so "supported" is now harder to reach.
- **Frozen networks (T3).** These networks never saw v2's absent leak or its
  occluder halo, and their mismatch exists only in turbid water. A positive T3
  is therefore not evidence that turbidity hurts. A negative T3 would mean the
  reversal survives without leakage.
- **Fully hidden frames in v2.** Such frames are bit-identical to empty-scene
  frames. Any v2 high − clean difference there is a change in hedging, not
  information.

## Execution discipline

- Runtime checks on every test scene:
  - v2 clean packets are bit-identical to 7.1 clean packets
  - v2 frames are bit-identical to frames rendered with all hidden object
    pixels removed
- Other checks:
  - the coordinate prior equals 7.2's
  - part-1 code is unchanged, and its data regenerate exactly
  - all earlier files are unchanged (snapshot
    `research/stage_7/protected_sha256_before_stage_7_1_v2.json`, taken right
    before the single evaluation)
- Smoke runs and the pilot use only dedicated seeds 799771–799775, never test
  data.
- Debug smoke folders `smoke_20261129_a`, `_b` and `_c` ran against earlier
  versions of the code, so their `--verify` no longer passes (`_c` verified at
  the time: `smoke_c_verify.log`). `smoke_20261129_d` ran the final code and
  verifies (`smoke_d_verify.log`).
- Restart policy: a rerun after a crash is allowed only if no metrics file was
  written. Every attempt is logged and any restart is disclosed.
- `--verify` re-checks all hashes, regenerates the training data and every
  test scene (re-running the runtime checks), rebuilds the summary and verdicts
  from raw metrics, and replays two test scenes for every network and
  reference.

## Code-only changes after the freeze, before the run

`protocol.json` is unchanged and still equals the runner's settings.

- 04:18, at the request of the session that started this study: the living
  doc `research/stage_7/CODE_WALKTHROUGH.md` was added to the protected-snapshot
  skip list. Living Stage-7 docs were also excluded from the unit test's
  "seed never used" scan.
- 04:33, after an independent read-only code review that found no error in the
  contrasts, verdicts, tables, indexing or reference maths:
  - the living ledger `research/stage_7/final_verification.log` was added to the
    skip list
  - `--verify` now fails if a real run's snapshot is missing
  - the post-evaluation write-up was moved into `finish()`, also available as
    `--finish`; it uses only saved metrics and never re-evaluates
  - a protected-file change detected after evaluation is recorded and makes
    `--verify` fail, instead of aborting the write-up

## Known caveats (stated in advance)

- One unitless 2-D toy simulator.
- v2 neglects scattering of hidden light behind the occluder, which is the
  opposite idealization to 7.1.
- The occluder halo is new relative to 7.1.
- The validity mask is supplied.
- Two familiar shapes only.
- Three network seeds; intervals are conditional on those networks.
- Deep and fully hidden scores exist only on wide-strip scenes.
- No multiplicity correction; the primary contrasts are T1_unseen and T1_deep.
