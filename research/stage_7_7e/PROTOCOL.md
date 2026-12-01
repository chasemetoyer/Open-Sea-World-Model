# Stage 7.7E protocol: arbitration from the first frame (novelty) and from later evidence (verification)

Written before any test scene of this study existed.
- Machine-readable version: `protocol.json` (sha256 `4d407752…5f1a82a1e569`, frozen 2026-11-30 04:00). The runner refuses to run if its settings
  differ from that file.
- `protocol.json` pins the SHA-256 of the analysis code: the runner, pilot, arbitration module, and
  the frozen Stage 7.7A–D code it reuses.

**Authorization:** the user, 2026-11-29: "Proceed with 7.7C, then 7.7D, and then do the
arbitration study if you still see it as a needed fit". Stage 7.7D's frozen rule R4 returned
"needed". No model is trained in this stage.

## Why

Stage 7.7D showed that the system can verify its imagination: once hidden parts are revealed,
trust moves to the source that predicted them. But verification arrives late.
- Only about a quarter of the hardest hidden object pixel-frames occur after any object cell has
  been verified.
- Verification therefore closed only 4% [−1%, 8%] of the gap between averaging the four sources
  and a privileged per-family choice of source.

Choosing whom to trust needs a signal available from the first frame. The obvious candidate is
whether the visible evidence looks like a familiar shape.

## Questions

- **Q1 (mechanism headline).** Does the best rule with novelty beat the best rule without it, each
  configured on validation? (A1)
- **Q2.** Does the novelty arbiter improve on Stage 7.7D's verification alone? (A2)
- **Q3 (practical).** Does it beat the best single source, `library`? (A3)
- **Q4 (decision).** How much of the gap between averaging and the privileged per-family choice does
  it close? (R4)
- **Q5.** How much of the familiar network's strip excess over the oracle does it remove? (R5)

## Scenes, sources and verification (Stages 7.7C–D, reused exactly)

**Scenes.** Stage 7.7C's `scene_evaluation` is called unchanged, with this study's test seed 773300
and held-out compositions shapes from seed 773400. Everything else is identical to Stage 7.7C: the
same eight families, renderer, conditions, memory, answer mask, networks, library and calibrations.
The calibration must reproduce Stage 7.7C's frozen `calibration.json` exactly.

**Sources** (in this order everywhere): `hybrid` (memory + the familiar network), `hybrid_broad`
(memory + the broad network), `smooth`, `library`.

**Verification** is Stage 7.7D's (`src/underwater_verification.py`), with η = 3, Stage 7.7D's frozen
selection; the runner checks η against Stage 7.7D's `calibration.json`. A unit test shows that on a
smoke scene every predictor shared with Stage 7.7D (the sources, `uniform`, `mixture`) gives sums
identical to Stage 7.7D's.

## Novelty (`src/underwater_arbitration.py`)

At every frame whose Stage 7.7A memory window holds noise-filtered object cells (the frames where
Stage 7.7C's completion predictors answer), novelty is a log Bayes factor:

- **log evidence** of a shape space = log Σ over (shape, position) of exp(score / τ + log prior) −
  log (number of shapes), with Stage 7.7C's likelihood (score = Σ shape × logit(clipped memory
  value)), prior form (uniform over shapes and over in-image positions) and placements (canvases
  covering the filtered object cells, relaxed to every position when none is valid).
- **novelty** = log evidence of the broad 4,096-shape library − log evidence of the familiar shape
  space (Stage 7.7C `library_familiar`: the square and the triangle).
- τ = 4, the broad library's calibrated temperature (Stage 7.7C).
- Positive novelty: the familiar shapes explain what has been seen worse than the broad library,
  after the larger library's Occam penalty.
- Frames without filtered object cells carry no novelty information (value 0).

It is causal (frame t uses frames 0..t) and uses only the system's perception. Unit tests check:
- the log evidence and its posterior against a brute-force enumeration and Stage 7.7C's
  `library_predictive`
- causality
- the sign on clean synthetic shapes (square and triangle below 0, crescent and chevron above)

## Arbiter and controls

**Prior trust** over (`hybrid`, `hybrid_broad`, `smooth`, `library`):
- g = sigmoid(a − b · novelty) on `hybrid`
- (1 − g) ε on `hybrid_broad` and on `smooth`
- (1 − g)(1 − 2ε) on `library`

ε ranges over [0, 1/3], so the library keeps at least an equal share of the broad side. The design
gates the familiar network against the best single source of Stage 7.7C; ε lets the other broad
sources share.

**Verification, on or off.** With verification on, the posterior trust is w_k ∝ prior_k ×
exp(−η L_k), with Stage 7.7D's cumulative verification losses and its η = 3, computed in log space.
With verification off, the weights are the prior alone. Whether to verify is chosen on validation,
together with the prior's parameters, for each rule (see "Selection"). No η grid is opened: "on"
is Stage 7.7D's verification exactly.

| predictor | prior | verification |
|---|---|---|
| **`arbiter`** | novelty-gated (a, b, ε) | chosen on validation |
| `novelty_gate` | the arbiter's prior | off |
| `novelty_verified` | the arbiter's prior | on (η = 3) |
| `fixed_prior` | g = sigmoid(a) in every frame, its own (a, ε) | chosen on validation |
| `mixture` (Stage 7.7D) | uniform | on (η = 3) |
| `uniform` | uniform | off |

The arbiter equals `novelty_gate` or `novelty_verified`, whichever validation chose.

`fixed_prior` is the control for novelty. It is the same rule without novelty, with the same
freedom: its own prior and its own choice of verification. A1 = `arbiter` − `fixed_prior` therefore
compares the best rule with novelty against the best rule without it, each configured on
validation. The fixed prior's family contains both Stage 7.7D predictors: the uniform average
(a = −log 3, ε = 1/3, verification off) and the mixture (the same prior, on). A unit test checks
both.

Instance i pairs familiar network seed i with broad network seed i, as in Stage 7.7D.

**Other references:** the four sources, `best_source_by_family` (PRIVILEGED, in-sample: per family,
the source with the lowest strip squared error summed over the test scenes), `family_oracle`
(privileged) and `v2_temporal` (the familiar network, the reference for the ratio estimands).

**Selection** (validation data only). The arbiter's (a, b, ε, verification) from a ∈ {−3, …, 3},
b ∈ {0.03, 0.1, 0.3, 1, 3}, ε ∈ {0, 1/6, 1/3}, verification ∈ {off, on}; the fixed prior's (a, ε,
verification) from a ∈ {−3, …, 3} ∪ {−log 3}, the same ε and the same choice of verification.
Each by the lowest plain Brier on every hidden pixel of validation episodes 256–511 of both
validation sets (the Stage 7.2 familiar set and the Stage 7.7C grammar set). These are the
episodes Stage 7.7D used to choose η. They fitted none of the Stage 7.7A–C calibrations, but they did
serve network checkpoint selection.

**The grids are fixed as drafted** (recorded before the first pilot). A selection at a grid edge
is disclosed with its best-Brier-by-parameter profile; a grid is never extended in response.

**One structural change after that commitment, before the freeze:** verification became a
validation choice (on/off) for both rules. Design check 3b (validation only) showed that, with the
gate selected with verification on, the same prior without verification scored better (0.011488
against 0.011779). Freezing a primary already dominated on validation would have made the frozen
verdicts answer the wrong question. This adds an on/off option, not a grid extension: "on" is Stage
7.7D's frozen verification, unchanged. The first pilot, already running, was stopped before it
wrote anything (see "Scene count").

## Regions, metrics and pooling

As in Stage 7.7D.
- **Primary pool:** all eight families (`all_families`; familiar weighs 1/8).
- **Other pools:** `unfamiliar_pooled`, `shape_unfamiliar`, `size_or_motion`,
  `held_out_compositions`, the familiar family alone.
- **Metric:** plain Brier. **Primary region:** the whole hidden strip, also split by Stage 7.7D's
  phase signal (`strip_verified`, `strip_unverified`) and completion.

## Prespecified contrasts and estimands

Each contrast is first − second on the strip, all eight families, conditions pooled, with a
scene-paired bootstrap (2,000 resamples).

**Primary:**
- A1 = `arbiter` − `fixed_prior` (the mechanism headline: does the best rule with novelty beat the
  best rule without it?)
- A2 = `arbiter` − `mixture`
- A3 = `arbiter` − `library`

**Secondary:**
- A4 = `arbiter` − `uniform`
- A5 = `novelty_verified` − `novelty_gate`: does Stage 7.7D's verification add on top of the same
  novelty prior? Where the gate saturates, verification cannot move trust between the familiar
  network and the broad side; with ε > 0 it can still reallocate among the broad sources. On
  validation it hurt (design check 3b), and design check 5 suggests the reallocation costs
  accuracy when the split is right. A5 is also reported per family group and in high water, where
  verification might correct gate errors under shift (validation has no out-of-grammar shapes).
- A6 = `novelty_gate` − `uniform`
- A7 = `fixed_prior` − `mixture` (what the best rule without novelty adds to Stage 7.7D)
- A1–A3 per family group, and in clean and high water
- on the familiar family: `arbiter` − `hybrid`, − `library` and − `mixture`; and `arbiter` −
  `hybrid` in high water, where blur can make familiar shapes look novel
- `arbiter` − `best_source_by_family`

**Mechanism:** A1–A3 in `strip_unverified`, `strip_verified` and completion.

**Ratios.** Ratio of sums with a joint scene bootstrap; excess = familiar network minus oracle.
- `removed_strip_<label>` for the four sources, `uniform`, `mixture`, `fixed_prior`,
  `novelty_gate`, `novelty_verified`, `arbiter` and `best_source_by_family`. The co-headline is
  `removed_strip_arbiter`.
- `closure_<label>` = (`uniform` − label) / (`uniform` − `best_source_by_family`) for `mixture`,
  `fixed_prior`, `novelty_gate`, `novelty_verified` and `arbiter`. The decision ratio is
  **`closure_arbiter`**.

## Decision rules (applied by code)

**Three-way rule** (R1–R3): supported if the interval is below 0; contradicted if above 0; null
otherwise; undefined if no scene defines the contrast.

- **R1 (the best rule with novelty beats the best rule without):** A1.
- **R2 (beats verification alone):** A2.
- **R3 (beats the best single source):** A3.
- **R4 (arbitration gap):** from `closure_arbiter` and its denominator (`uniform` −
  `best_source_by_family`):
  - "most closed": denominator interval above 0 and closure lower end ≥ 0.5
  - "less than half closed": denominator interval above 0 and closure upper end < 0.5
  - "unresolved": denominator interval above 0 otherwise
  - "averaging beats selection": denominator interval below 0
  - "not estimable": denominator interval contains 0
- **R5 (how much):** from `removed_strip_arbiter`: "most" if the lower end ≥ 0.5, "less than half"
  if the upper end < 0.5, "unresolved" otherwise; "negative excess" if the denominator interval
  lies below 0 (the familiar network beating the oracle; not expected).

**How to read R4 against ε.** Novelty separates familiar from unfamiliar shapes only. Which broad
source suits an unfamiliar object is left to ε and to verification. So the share of the gap that
even a perfect familiar/unfamiliar split can close depends on ε. Design check 5 (below) measures
it on the design-check seed:

| ε | perfect split, no verification | perfect split, with verification |
|---|---:|---:|
| 0 | 0.71 | 0.71 |
| 1/6 | 0.84 | 0.74 |
| **1/3 (selected)** | **0.85** | **0.73** |

6 design-check scenes × 8 families × 2 shapes × 3 conditions (indicative only). The perfect split
sends the familiar and motion families to the familiar network and the others to the broad side.
- On these scenes the gap (`uniform` − per-family best source) is 17.5% of `uniform`'s strip squared
  error.
- With the selected rule (ε = 1/3, verification off), a perfect split would close 0.85 of the gap,
  so "most closed" is attainable in principle. A "less than half" verdict would then reflect
  imperfect novelty, not the ε range.
- With a perfect split, verification lowers the attainable closure: it reallocates weight among the
  broad sources and away from an already good split. Verification can help only by correcting gate
  errors.
- The earlier estimate from Stage 7.7D's outputs (0.755 with the library alone on the broad side,
  0.44 with the four-source average) used the four-source average as a stand-in for an even broad
  side. That stand-in includes the familiar network and understated the even split.

## Scene count

Power pilot (`experiments/stage_7_7e_pilot.py`):
- pilot seed 799832, with shapes from 799836, 36 scenes
- records SDs and half-widths only
- pins the SHA-256 of all 30 analysis-code files at its start, and refuses to write if any changed
  while it ran

Rule: the smallest multiple of 12 giving projected 95% half-widths of
- ≤ 0.0003 for A1, A2 and A3
- ≤ 0.05 for `removed_strip_arbiter`
- ≤ 0.10 for `closure_arbiter`

bounded to [96, 288].

Result: **288 scenes**, the upper bound.
- Scene-level SDs on the pilot: A1 0.00137, A2 0.00131, A3 0.00178. All three contrasts were
  defined in every pilot scene.
- Ratio bootstrap half-widths at 36 scenes: `removed_strip_arbiter` 0.092, **`closure_arbiter`
  0.92**. The decision ratio forced the upper bound.
- Projected half-widths at 288 scenes: A1 0.00016, A2 0.00015, A3 0.00021, `removed_strip_arbiter`
  0.032, `closure_arbiter` 0.33.
- **Stated in advance:** the projected half-width of the decision ratio (0.33) exceeds its target.
  Its denominator (`uniform` − per-family best source) was small and noisy on the pilot scenes, so
  R4 may end "unresolved" even at the bound. The projection assumes 1/√N scaling, which a ratio with
  a small denominator need not follow.
- The pilot's calibration selected the same rules as design check 3 (arbiter: a = 0, b = 0.3,
  ε = 1/3, verification off; fixed prior: a = −1, ε = 1/6, verification on).
- Estimated run time: 69 min (timed while the design checks ran in parallel).
- **A first pilot** was started before verification became a validation choice and was stopped
  before it wrote anything (`pilot_stopped_before_redesign_stdout.log`, empty).

The runner reads N from `power_pilot.json`. `protocol_settings` refuses to run if the SHA-256 of any
analysis-code file differs from the pilot's record.

## Execution discipline

- **Seeds.** Smoke runs, the pilot, unit tests and design checks use only seeds 799831–799836.
- **Snapshot.** `research/stage_7/protected_sha256_before_stage_7_7e.json`, taken right before the
  single evaluation, including every file of Stages 7.7A–D. It is taken after Stage 7.7D's final
  checks finished and its README placeholders were filled, so that no protected file is still being
  written.
- **Restart policy.** A rerun is allowed only if no metrics file was written. A second non-smoke
  evaluation is refused.
- **`--verify`:**
  - re-checks hashes and the protocol
  - re-derives the Stage 7.7C calibration exactly, checks η, and re-derives both gate selections
    (same parameters and data; network-dependent Brier values within 1e-6)
  - rebuilds the summary and verdicts
  - regenerates every test scene with the no-leak checks
  - replays two scenes with exact pixel counts

## Design checks and changes before the freeze

These used only validation episodes 256–511 and the dedicated design-check and unit-test seeds.
Script and output: `design_checks.py`, `design_checks.log`. The log is the last run, with the final
code (the same code as smoke run e and the pilot); every number below is from it.

**Design review before the freeze** (advisor). Adopted:
- **the `fixed_prior` control.** A1 = `arbiter` − `fixed_prior` compares the best rule with novelty
  against the best rule without it (since the verification choice was added, each also chooses
  whether to verify; A1 no longer holds verification fixed). The fixed prior is a separate
  predictor, not b = 0 inside the arbiter's grid, so that validation cannot quietly switch novelty
  off.
- the snapshot only after Stage 7.7D's final checks
- design check 3 as the validation analog of the primaries
- the turbidity confound and the ε-dependence of R4, written into the caveats and the reading of R4
- what A5 can and cannot show is stated in advance (corrected after design check 5: with ε > 0,
  verification still acts among the broad sources even where the gate saturates)
- **after design check 3b: verification as a validation choice** (on/off, for both rules), with the
  new `novelty_verified` predictor so that A5 tests verification on top of the same prior; the
  running pilot was stopped before writing anything. A focused re-review of the changed code
  followed.

**Two bugs found and fixed before the pilot:**
1. **0/0 weights** (found by a unit test). When the gate gave zero prior to the source with the
   lowest verification loss (ε = 0) and the other weights underflowed, the arbiter weights became
   0/0. The weights are now computed in log space; a unit test covers the case.
2. **Saturated prior** (found by the independent review; it changes results). The prior was formed
   in linear space, where 1 − g rounds to exactly 0 once a − b · novelty ≥ 37; the broad sources
   then had zero prior and verification could never bring them back. The prior is now carried in
   log space (log g = −log(1 + e^(−z)), log(1 − g) = −log(1 + e^z)); a unit test covers the
   reviewer's case. Design check 3 was re-run after the fix.

**1. Timing** (validation). Share of category 3+4 object pixel-frames:

| validation set | novelty available | after ≥ 1 verified object cell | novelty available, not yet verified |
|---|---:|---:|---:|
| familiar | 75% | 26% | 49% |
| grammar | 60% | 25% | 36% |

Novelty is available from the first frame in most sequences (first-evidence frame: median 0;
249/256 familiar and 245/256 grammar sequences have it at some frame).

**2. Separation** (validation). AUROC of novelty, familiar against grammar shapes: 0.972 for the
sequence mean, 0.968 at the first evidence frame. Median sequence novelty: −7.6 (familiar), +32.3
(grammar).

**3. Gate selection at full size** (validation; final code, after the log-space fix and with
verification as a validation choice):

| predictor (validation episodes 256–511, both sets) | selected | plain Brier |
|---|---|---:|
| **`arbiter`** | a = 0, b = 0.3, ε = 1/3, **verification off** | **0.011488** |
| `novelty_verified` (the arbiter's prior, verification on) | — | 0.011779 |
| `fixed_prior` | a = −1, ε = 1/6, verification on | 0.012397 |
| the fixed prior's best with verification off | — | 0.012539 |
| `mixture` (Stage 7.7D, η = 3) | — | 0.012473 |
| `uniform` | — | 0.012611 |

- Validation counterparts: A1 ≈ −0.00091 (`arbiter` − `fixed_prior`), A2 ≈ −0.00098 (`arbiter` −
  `mixture`), A5 ≈ +0.00029 (`novelty_verified` − `novelty_gate`: verification hurts on top of the
  novelty prior), A7 ≈ −0.00008 (`fixed_prior` − `mixture`). The design check recomputes the
  selected rules' Brier independently; both match the selection exactly.
- With verification on, the best arbiter (0.011779) had the same prior parameters, and so did the
  selection before the log-space fix.
- Profiles for the selected option (verification off): a = 0 is inside its grid (best Brier
  0.011563 at −1, **0.011488** at 0, 0.011889 at 1); b = 0.3 is inside its grid (0.011693 at 0.1,
  **0.011488** at 0.3, 0.011662 at 1).
- **ε = 1/3 is at the upper end of its range.** The best Brier by ε is 0.011765 (0), 0.011582 (1/6)
  and 0.011488 (1/3): diminishing steps. The range [0, 1/3] is a design bound (the library keeps at
  least an equal share of the broad side), fixed in the design draft before any check; it was not
  extended.
- The fixed prior's selection is inside both of its numeric grids.

**3b. Verification on top of the novelty prior** (validation). At the selected priors:

| | verification off | verification on |
|---|---:|---:|
| novelty prior (a = 0, b = 0.3, ε = 1/3) | **0.011488** | 0.011779 |
| fixed prior (a = −1, ε = 1/6) | 0.012539 | **0.012397** |

Verification helps without novelty and hurts with it. Design check 5 explains why: once the
familiar/unfamiliar split is right, verification moves weight among the broad sources on few,
noisy reveals.

**4. Transfer** (design-check seed, 6 scenes × 8 families × 2 shapes × 3 conditions; no Brier):

| family | novelty AUROC against familiar | prior trust in the familiar network: clean | high turbidity |
|---|---:|---:|---:|
| familiar | — | 0.913 | 0.549 |
| polygons | 0.986 | 0.080 | 0.068 |
| scale 10 | 0.981 | 0.101 | 0.089 |
| scale 20 | 0.980 | 0.041 | 0.188 |
| geometry | 0.987 | 0.091 | 0.140 |
| motion | 0.451 | 0.936 | 0.673 |
| combined | 1.000 | 0.039 | 0.085 |
| compositions | 0.964 | 0.121 | 0.223 |

- Low water matches clean water to three decimals.
- Novelty is available in 85–100% of frames, by family.
- **Motion's AUROC near 0.5 is intended.** Those are familiar shapes, and the familiar network is
  their best source in Stage 7.7D. The high AUROC for the scale families is also desirable, since
  the library is their best source. The AUROC is read as agreement with the best-source split, not as
  detection quality.
- **Turbidity confound.** At high turbidity the familiar shapes get a prior trust of 0.55 instead of
  0.91: blur makes them look novel.

**Independent code review (read-only, before the pilot).** Checks it ran passed:
- causality (novelty from frames 0..t and the system's own perception only), selection on
  validation episodes only, the source order everywhere, and the fixed prior as b = 0 with its own
  (a, ε)
- the real `select_gate` code against brute force on all 105 arbiter and 24 fixed-prior grid points
  (relative difference 3e-16), including the nesting of Stage 7.7D's mixture
- every contrast, ratio, diagnostic and verdict recomputed independently, on the smoke raw metrics
  and on a synthetic 24-scene set that exercises every R4 branch (within 1e-9)
- the would-be snapshot includes all 1,674 files of the Stage 7.7D manifest, unchanged

Fixed before the pilot:
1. **Saturated prior** (changes results): see bug 2 above.
2. **A5 text** (misstated): the frozen role text and caveat said A5 is near 0 by construction where
   the gate saturates. That is false for ε > 0; they now say what A5 can and cannot show.
3. Optional items taken:
   - R5 keeps a negative excess apart ("negative_excess") instead of reading "most"
   - the pilot pins the code hashes at its start and refuses to write if anything changed while
     it ran
   - every module the run imports is pinned (three transitively imported modules were added)
   - the family groups are recorded in `protocol.json`
   - the report prints ratio denominators at any scale
   - the reuse test uses a scene with reveals (see "Smoke runs")
4. Not taken, with reasons:
   - the protected-file skip list omits the living Stage 7 documents and `research/stage_7_7/`, as
     every earlier manifest did; no file of Stages 7.7A–D is skipped
   - the design checks share the smoke run's held-out shapes seed (799835); both are non-test

**Focused re-review (same reviewer, read-only) of the verification choice and the fixes.** No defect
that changes results. Checks it ran passed:
- the real `select_gate` against brute force on all 210 arbiter and 48 fixed-prior cells (≤ 3.9e-16
  relative), including the ordering of the verification option and the nesting of both Stage 7.7D
  predictors
- η = 0 reproduces the prior (3e-16); the real `scene_evaluation` under all four flag combinations
  against an independent expectation (exact)
- all 45 contrasts, 16 ratios, the diagnostics and verdicts recomputed on the smoke raw metrics and
  four synthetic variants, including the `negative_excess` branch
- `selections_match` rejects a flipped flag and 1e-5 changes, and accepts 1e-8
- the log-space fix moved the validation grid by at most 6.6e-9 relative; no selection changed

Items taken (all before the pilot): the docs' arbiter and A1 wording; the report header now names
both rules' verification choice; the figure shows `novelty_verified`; `selections_match` compares
dict-valued numbers key by key and returns False (instead of raising) on a length mismatch; a unit
test now also runs both rules with verification off (the fixed prior at the uniform point then
equals `uniform`); R1 is renamed `R1_novelty_rule_beats_no_novelty_rule`, since A1 no longer holds
verification fixed.

**Smoke runs:**
- `smoke_20261130_a`: code from before the `fixed_prior` control; its `--verify` no longer passes.
- `smoke_20261130_b`: code from before the review fixes; its `--verify` no longer passes.
- `smoke_20261130_c`: code from before verification became a validation choice; its `--verify` no
  longer passes.
- `smoke_20261130_d`: code from before the re-review's cosmetic items; its `--verify` no longer
  passes.
- `smoke_20261130_e`: final code; it verifies.
- The two smoke scenes (seed 799831, scenes 0–1) contain no hidden object pixel and no verified
  frame, so their statistics and verdicts carry no information; they test the pipeline only. The
  reuse unit test therefore uses unit-test-seed scene 2, which has 53,991 hidden object pixels and
  verified frames in 35 of 48 sequences, and asserts both.

## Known caveats

- **One unitless 2-D toy.** The sources, their calibrations and η are Stages 7.7C–D's.
- **The gate is fitted on a 50/50 mix** of familiar and grammar validation shapes. The test mix is
  1/8 familiar (2/8 familiar-shaped with the motion family). Validation contains no out-of-grammar
  shapes, on which both libraries fit poorly.
- **Novelty is computed on perceived evidence.** Blur at high turbidity can make familiar shapes
  look novel (design check 4), so novelty partly measures image quality, not only shape.
- **No-evidence frames.** Where no filtered object cell is in memory, novelty is 0 and the prior is
  sigmoid(a) on the familiar network. There every broad source equals `hybrid_broad`, so the gate
  is then a familiar-versus-broad-network split.
- **Saturation.** With novelty of tens of nats the gate saturates for clearly unfamiliar shapes.
  There verification cannot bring the familiar network back (or the broad side in, for clearly
  familiar shapes); with ε > 0 it still reallocates among the broad sources, so A5 measures mainly
  that reallocation.
- **R4 depends on ε** (see "How to read R4 against ε").
- **The per-family best source is privileged and chosen in-sample.**
- **Privileged evaluation.** The validity mask is supplied, and categories use the true positions.
- **No multiplicity correction.** The primaries are A1–A3, and the decision ratio is
  `closure_arbiter`.
