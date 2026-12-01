# Stage 7.7D protocol: hypothesis verification against later-revealed evidence

Written before any test scene of this study existed.
- Machine-readable version: `protocol.json` (sha256 `e655041c…5fb83f582a24`, frozen 2026-11-30
  01:53). The runner refuses to run if its settings differ from that file.
- `protocol.json` pins the SHA-256 of the analysis code: the runner, pilot, verification module, and
  the frozen Stage 7.7A–C code it reuses.

**Authorization:** the user, 2026-11-29: "Proceed with 7.7C, then 7.7D, and then do the
arbitration study if you still see it as a needed fit". No model is trained in this stage.

## Why

Stage 7.7C left no single imagination source best everywhere:
- the familiar network wins on familiar shapes
- the broad network and smoothness win on shapes outside the grammar
- the library wins on simple shapes at new sizes

Stages 7.7A–C chose the source by design, not per object. The roadmap's Stage 7.7D tests
predictions against evidence revealed later. Here the system does this itself, and uses the record
on the object in front of it to decide whom to trust.

## Questions

- **Q1 (practical).** Does verified trust beat the best single source of Stage 7.7C, `library`?
  (P1)
- **Q2 (the test of verification).** Does it beat plain averaging of the same sources? (P2)
- **Q3 (stricter).** Does it beat every single source? (R3)
- **Q4 (arbitration decision).** How much of the gap between averaging and a privileged per-family
  choice of source does verification close? (R4: decides whether the separate arbitration study is
  needed)

## Scenes and sources (Stage 7.7C, reused exactly)

**Scenes.** Stage 7.7C's `scene_evaluation` is called unchanged, with this study's test seed 775300
and held-out compositions shapes from seed 775400. Everything else is identical to Stage 7.7C: the
same eight families, renderer, conditions, memory, answer mask, networks, library and calibrations.
The calibration must reproduce Stage 7.7C's frozen `calibration.json` exactly.

**The four sources:**

| source | what it is |
|---|---|
| `hybrid` | memory + the familiar network |
| `hybrid_broad` | memory + the broad network |
| `smooth` | Stage 7.7C smoothness |
| `library` | Stage 7.7C library inference |

They agree on remembered pixels (memory). They differ on never-observed hidden pixels.

## Verification (`src/underwater_verification.py`)

**Bookkeeping.** For each source, in object coordinates (the Stage 7.7A memory canvas, updated
exactly as in `memory_predictions`), the system stores the source's most recent prediction for every
cell it has not observed yet.

**Scoring.** When a cell is observed for the first time, each source pays the squared error between
its stored prediction and the system's own observation of the cell (the perception value). No
evaluator knowledge is used.

**Trust.** Before predicting frame t, the weights are w_k ∝ exp(−η L_k(t)), where L_k(t) is the
source's cumulative loss over the cells first observed in frames 0..t.
- **`mixture`** = Σ w_k P_k.
- **`uniform`** = the plain average.
- **`ftl`** (follow-the-leader) = equal weight on the sources with the smallest loss.

Mixture instance i pairs familiar network seed i with broad network seed i.

**Phases.** A frame counts as "verified" once the system has verified at least one cell it observed
as object (perception ≥ 0.5). This is a signal the system itself can observe. Results are reported
separately for the two phases.

**η.** Chosen from {0.03, 0.1, 0.3, 1, 3, 10, 30, 100} by the lowest plain Brier of the mixture on
every hidden pixel of validation episodes 256–511 of both validation sets: the Stage 7.2 familiar
set and the Stage 7.7C grammar set.
- These indices fitted none of the Stage 7.7A–C calibrations, which used episodes 0–255.
- They did serve network checkpoint selection.

## Controls

- **`best_source_by_family`** (PRIVILEGED, in-sample): for each family, the source with the lowest
  strip squared error summed over the test scenes. This is the quantity the ratio estimands use.
- **`family_oracle`** (privileged).
- **`v2_temporal`**: the familiar network, the reference for the ratio estimands.

## Regions, metrics and pooling

**Primary pool:** all eight families (`all_families`; familiar weighs 1/8). Arbitration matters in a
mixed world.

**Other pools:**
- `unfamiliar_pooled`
- `shape_unfamiliar`
- `size_or_motion`
- `held_out_compositions`
- the familiar family alone

**Metric and regions.**
- Primary metric: plain Brier.
- Primary region: the whole hidden strip.
- Each region is split into before and after verification (`strip_verified`, `strip_unverified`,
  completion).

## Prespecified contrasts and estimands

Each contrast is first − second on the strip, all eight families, conditions pooled, with a
scene-paired bootstrap (2,000 resamples).

**Primary:**
- P1 = `mixture` − `library`
- P2 = `mixture` − `uniform`

**Stricter rule:** `mixture` − each of `hybrid`, `hybrid_broad` and `smooth`.

**Mechanism:** P1 and P2 in `strip_verified`, `strip_unverified`, completion and
`completion_verified`.

**Secondary:**
- P1 and P2 per family group
- on the familiar family: `mixture` − `hybrid`, − `library` and − `uniform`
- `mixture` − `ftl`
- `mixture` − `best_source_by_family`
- P1 and P2 in clean and high water

**Ratios.** Ratio of sums with a joint scene bootstrap; excess = familiar network minus oracle.
- `removed_strip_<label>` for the four sources, `uniform`, `ftl`, `mixture` and
  `best_source_by_family`. The co-headline is `removed_strip_mixture`.
- **`arbitration_closure`** (the decision ratio) = (`uniform` − `mixture`) / (`uniform` −
  `best_source_by_family`), all eight families.

## Decision rules (applied by code)

**Three-way rule.** Used by R1 and R2:
- supported: the interval is below 0
- contradicted: the interval is above 0
- null: otherwise
- undefined: no scene defines the contrast

**Verdicts:**
- **R1:** P1. **R2:** P2.
- **R3 (beats every source):** supported if P1 and the three stricter contrasts are all below 0;
  not supported otherwise.
- **R4 (the separate arbitration study):**
  - "not needed": the closure's denominator interval (`uniform` − `best_source_by_family`) lies above
    0 and the closure's lower end is ≥ 0.5
  - "not needed: averaging beats selection": the denominator interval lies below 0
  - "needed" otherwise, including a denominator interval that contains 0; the novelty-gated
    arbitration study is then run
- **R5 (how much):** from `removed_strip_mixture`:
  - "most": lower end ≥ 0.5
  - "less than half": upper end < 0.5
  - "unresolved": otherwise

## Scene count

Power pilot (`experiments/stage_7_7d_pilot.py`):
- pilot seed 799822, with shapes from 799826, 36 scenes
- records SDs and half-widths only

Rule: the smallest multiple of 12 giving projected 95% half-widths of
- ≤ 0.0003 for P1 and P2
- ≤ 0.05 for `removed_strip_mixture`
- ≤ 0.15 for `arbitration_closure`

bounded to [96, 288].

Result: **120 scenes.**
- Scene-level SDs on the pilot: P1 0.0014, P2 0.0010. Both
  contrasts were defined in every pilot scene.
- Ratio bootstrap half-widths at 36 scenes: `removed_strip_mixture` 0.087,
  `arbitration_closure` 0.079.
- Projected half-widths at 120 scenes: P1 0.00026,
  P2 0.00018, `removed_strip_mixture` 0.048,
  `arbitration_closure` 0.043.
- The pilot's calibration selected η = 3.0.
- Estimated run time: 21 min.

The runner reads N from `power_pilot.json`. `protocol_settings` refuses to run if the SHA-256 of any
analysis-code file differs from the pilot's record.

## Execution discipline

- **Seeds.** Smoke runs, the pilot, unit tests and design checks use only seeds 799821–799826.
- **Snapshot.** `research/stage_7/protected_sha256_before_stage_7_7d.json`, taken right before the
  single evaluation, including every file of Stages 7.7A–C.
- **Restart policy.** A rerun is allowed only if no metrics file was written. A second non-smoke
  evaluation is refused.
- **`--verify`:**
  - re-checks hashes and the protocol
  - re-derives the Stage 7.7C calibration and η
  - rebuilds the summary and verdicts
  - regenerates every test scene with the no-leak checks
  - replays two scenes with exact pixel counts

## Design checks and changes before the freeze

These used only validation episodes and the dedicated design-check and unit-test seeds.

**Design review before any code** (advisor). Adopted:
- an η grid without 0, geometric from 0.03 to 100, so that the uniform mixture stays a separate
  control
- η selected on validation indices 256–511, which fitted none of the earlier calibrations
- exact reuse of Stage 7.7C's `scene_evaluation`, with no perfect-evidence mixture
- a signal-density check before the run
- a prespecified rule for the arbitration decision
- named headlines: P2 tests verification; P1 is the practical test

**Signal density** (validation episodes 256–511). Share of category 3+4 object pixel-frames that occur
after the system has verified at least k object cells:

| validation set | k ≥ 1 | k ≥ 10 | k ≥ 50 |
|---|---:|---:|---:|
| familiar | 26% | 25% | 12% |
| grammar | 25% | 20% | 9% |

179 of 256 familiar and 188 of 256 grammar sequences never verify an object cell. Verification
therefore informs only a minority of the hardest pixels. This is a property of the setting, and
the reason results are split by phase.

**η** (full size, validation only):

| η | 0.03 | 0.1 | 0.3 | 1 | 3 | 10 | 30 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| plain Brier | 0.012554 | 0.012527 | 0.012518 | 0.012484 | **0.012473** | 0.012490 | 0.012501 | 0.012528 |

The minimum is at η = 3, inside the grid. For comparison, the uniform average scores 0.012611 and
follow-the-leader 0.013244.

**Reuse.** A unit test shows that the validation-side `sequence_sources` reproduces Stage 7.7C's
test-side predictions. The review also found the 7.7D source sums equal to 7.7C's within 2.3e-13 on
6 design-check scenes.

**Independent code review (read-only, before the pilot).** Checks it ran passed:
- the verification bookkeeping against a naive per-cell reimplementation (losses within 2e-19,
  identical counts)
- causality, windowing and the use of perception only
- every statistic recomputed exactly from the smoke raw metrics

Fixed before the pilot:
1. **R4 sign.** `ratio_estimate` calls a ratio estimable whenever its denominator's interval
   excludes 0 on either side. If plain averaging beat the per-family best source and the mixture were
   worse than averaging, the ratio would be positive and R4 could read "not needed". R4 now requires
   a positive denominator for "not needed" and gives the negative case its own verdict. A unit test
   covers it.
2. **Best-source metric.** `best_source_by_family` is now chosen by the summed strip squared error,
   the quantity the ratios use, rather than by the mean per-scene Brier.
3. **`--verify` robustness.** It now requires the same η and the same data, with the
   network-dependent Brier values and diagnostics compared at 1e-6, so that it does not fail falsely
   on other hardware. The Stage 7.7C calibration is still compared exactly.

Coverage notes:
- The two smoke scenes happen to contain no true object reveal.
- On the design-check seed, 95 of 288 sequences reach the verified phase.
- No design-check scene had category-4 pixels in a verified frame, for geometric reasons, so
  `completion_verified` effectively tests category 3.

**Smoke runs:**
- `smoke_20261130_a`: code from before the review fixes; its `--verify` no longer passes.
- `smoke_20261130_b`: final code; it verifies.

## Known caveats

- **One unitless 2-D toy.** The sources and their calibrations are Stage 7.7C's.
- **Verification needs reveals.** On validation episodes, only about a quarter of the category 3+4
  object pixel-frames occur after the system has verified any object cell. Most sequences never
  verify an object cell; revealed background cells still carry signal.
- **Verification is against perception, not truth.** At high turbidity perception misses blurred
  object pixels, which penalizes sources that correctly predict object there. Hence P1 and P2 are
  also reported by condition.
- **The per-family best source is privileged and chosen in-sample.**
- **Privileged evaluation.** The validity mask is supplied, and categories use the true positions.
- **No multiplicity correction.** The primaries are P1 and P2, and the decision ratio is
  `arbitration_closure`.
