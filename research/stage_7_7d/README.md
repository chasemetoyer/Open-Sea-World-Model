# Stage 7.7D: can the system verify its imagination against later evidence and use it?

**Status:** complete. The evaluation ran once (2026-11-30, 01:54–02:19). It verified.

**Frozen plan:** [`PROTOCOL.md`](PROTOCOL.md) and `protocol.json` (sha256
`e655041c…5fb83f582a24`, frozen 01:53).

**Evidence:** `results/stage_7_7d/20261130_verification_v1/`, with the generated `REPORT.md` and
`verification.png`.

**Authorization:** the user, 2026-11-29 (7.7C, then 7.7D, then the arbitration study if still
needed). No model was trained.

**Earlier work:** every earlier file is unchanged (1,674 protected files), and every earlier
`--verify` passes (end of this file).

## Setup in one paragraph

**Sources.** Scenes, sources and calibrations are exactly Stage 7.7C's: its evaluation code was
called unchanged, with a new test seed and new held-out shapes. The four imagination sources are
Stage 7.7C's predictors:

| source | what it is |
|---|---|
| `hybrid` | memory + the familiar network |
| `hybrid_broad` | memory + the broad network |
| `smooth` | smoothness |
| `library` | Bayesian inference with the grammar library |

**Verification** (`src/underwater_verification.py`):
- In object coordinates, the system keeps each source's latest prediction for every cell it has not
  seen yet.
- When a cell is first observed, each source pays its squared error against what the system
  perceives there. No evaluator knowledge is used.
- Trust is exp(−η × cumulative loss), with η = 3 chosen on validation, inside the grid.
- `mixture` is the trust-weighted average of the sources.

**Controls:** the plain average (`uniform`), follow-the-leader (`ftl`), and a PRIVILEGED per-family
best source chosen on the test data.

**Scoring.** Plain Brier on the whole hidden strip; the primary pool is all eight families
(familiar included). 120 scenes.

## Verdicts

The rules were frozen before the run and are applied by code. Scene-paired 95% intervals.

| rule | verdict | contrast or ratio |
|---|---|---|
| R1: `mixture` beats `library`, the best single source | **null** | −0.00010 [−0.00026, +0.00006] |
| R2: verification beats plain averaging | **supported** (small) | `mixture` − `uniform` −0.00011 [−0.00019, −0.00004] |
| R3: `mixture` beats every source | **not supported** | beats `hybrid` (−0.0092), `hybrid_broad` (−0.0008) and `smooth` (−0.0013); ties `library` |
| R4: is the separate arbitration study needed? | **needed** | verification closes only **4% [−1%, 8%]** of the gap between averaging and the privileged per-family choice |
| R5: how much `mixture` solves | **most** | removes 0.684 [0.645, 0.732] of the familiar network's strip excess over the oracle |

For R4, the gap's denominator interval is positive: per-family selection clearly beats averaging.

Fraction of the familiar network's strip excess removed, all eight families:

| predictor | removed |
|---|---:|
| `hybrid` | 0.320 |
| `smooth` | 0.634 |
| `ftl` | 0.637 |
| `hybrid_broad` | 0.645 |
| `uniform` | 0.682 |
| `library` | 0.683 |
| **`mixture`** | **0.684** |
| `best_source_by_family` (privileged) | 0.744 |

## Results in more detail

### Verification helps in the not-yet-seen parts once reveals have happened (mechanism)

Results split by the system's own phase signal (a frame is "verified" once at least one hidden
object cell has been revealed and checked):

| region | `mixture` − `uniform` | `mixture` − `library` |
|---|---|---|
| not-yet-seen parts, verified frames | **−0.0079 [−0.0150, −0.0004]** | **−0.0107 [−0.0198, −0.0006]** |
| not-yet-seen parts, all frames | −0.0032 [−0.0051, −0.0013] | −0.0023 [−0.0057, +0.0012] |
| whole strip, verified frames | −0.0004 [−0.0010, +0.0001] | −0.0004 [−0.0010, +0.0000] |
| whole strip, unverified frames | −0.00003 [−0.00009, +0.00002] | −0.0002 [−0.0005, +0.0001] |

The significant gains are in the not-yet-seen box region of verified frames. That box is selected
with the true position, so this is mechanism. On the whole strip of verified frames, the proper
region, the gain (−0.0004) is not significant.

**Trust moves toward the right source.** Final weights (clean water):

| family | weight moved toward |
|---|---|
| familiar | the familiar network, 0.49; it is 0.15–0.18 in the unfamiliar families |
| scale 20 | the library, 0.34 |
| crescents and chevrons | the broad network (0.37) and smoothness (0.28) |

The per-family best sources were `hybrid` for familiar and motion, `library` for scale 10, scale
20 and compositions, and `smooth` for polygons, geometry and combined.

### But it arrives too late for most of the error

- **Few frames reach the verified phase:** 18–32% in clean and low water across all eight
  families, and 11–31% at high turbidity.
- **Late in the sequence:** on validation, only about a quarter of the category 3+4 object
  pixel-frames occur after any object cell has been verified (design check).
- **Few object cells:** in clean water a sequence verifies on average 6 object cells (geometry) to
  44 (scale 20), out of about 650 verified cells.

So on the whole strip verification beats averaging only slightly, ties the best single source, and
recovers 4% of what perfect per-family arbitration would gain.

### Where it helps and hurts (prespecified groups; `mixture` − `uniform`)

| group or family | `mixture` − `uniform` | note |
|---|---|---|
| shape-unfamiliar | −0.0004 [−0.0005, −0.0003] | |
| size-or-motion | **+0.0002 [+0.0001, +0.0004]** | worse than averaging |
| held-out compositions | null | |
| familiar | −0.0004 [−0.0006, −0.0002] | `mixture` is still +0.0025 [+0.0015, +0.0037] worse than the familiar network alone |

### Water condition

`mixture` − `uniform`:
- clean water: −0.0002 [−0.0003, −0.0001]
- high turbidity: +0.0001 [−0.0001, +0.0002]

At high turbidity, verification is checked against a perception that misses blurred object pixels,
and it stops helping. Against `library`, the mixture is better at high turbidity (−0.0005
[−0.0008, −0.0002]), because `library` itself weakens there.

### Follow-the-leader

Exponential weights beat greedy selection: `mixture` − `ftl` −0.0009 [−0.0012, −0.0006].

## Interpretation

1. **The system can verify its own imagination.** Once hidden parts are revealed, the sources that
   predicted them correctly are the ones to trust for what is still unseen. Trust shifts to the
   right kind of knowledge for each kind of object, and no evaluator knowledge is involved.
   - In the not-yet-seen parts of verified frames, error falls (mechanism, box region).
   - On the whole strip of verified frames, the gain is not significant.
2. **In this setting verification comes too late.** Most of the error on hidden parts occurs before
   any of them has been revealed. Overall, verified trust is only marginally better than averaging
   the sources and ties the best single source. It recovers 4% of what perfect per-family
   arbitration would gain.
3. **Choosing the right source needs a signal available from the start.** The obvious candidate is
   whether the visible evidence looks familiar. By the frozen rule (R4), the separate arbitration
   study is needed.
4. **Turbidity again acts through perception.** It removes the verification gain, because what is
   "revealed" is itself mis-perceived.

## Deviations and disclosures

1. **Changes before the freeze** (details in `PROTOCOL.md`):
   - **Design review** (advisor):
     - an η grid without 0
     - η selected on validation episodes not used for any earlier calibration (they did serve
       network checkpoint selection)
     - exact reuse of Stage 7.7C
     - a signal-density check
     - a prespecified arbitration rule
   - **Independent code review.** It found no defect that would change results. Three fixes:
     - R4's sign handling (a negative denominator must not read "not needed")
     - choosing the privileged best source by the same summed squared error the ratio uses
     - `--verify` tolerances for network-dependent numbers
2. **Pilot.**
   - It used seed 799822, with shapes from 799826.
   - It chose 120 scenes.
   - Realized half-widths:
     - P1 ±0.00016, P2 ±0.00008
     - `removed_strip_mixture` ±0.044
     - `arbitration_closure` ±0.046
3. **Smoke runs.**
   - `smoke_20261130_a` predates the review fixes; its `--verify` no longer passes.
   - `smoke_20261130_b` verifies.
   - The two smoke scenes happen to contain no true object reveal.
4. **Single attempt.** One evaluation attempt, no restart.
5. **Privileged reference.** `best_source_by_family` is privileged and chosen in-sample on the test
   data. It is a reference for what perfect per-family arbitration could gain, not a predictor.
6. **Coverage of the verified phase.** No design-check scene had category-4 pixels in a verified
   frame, so `completion_verified` effectively tests category 3.

## Limitations

- **One unitless 2-D toy.** The sources and their calibrations are Stage 7.7C's.
- **Simple verification.** Only first observations are checked, with squared error against
  perception, and there is a single η for all objects. Richer schemes (for example per-source
  learning rates, or verifying against later re-observations) were not tested.
- **The sources are combined, not revised.** No source updates its own hypothesis because of a
  failed prediction; Stage 7.7C's library posterior already does that through its memory evidence.
- **Privileged evaluation.** The validity mask is supplied, and categories use the true positions.
- **Network seeds.** Seeds are paired (familiar seed i with broad seed i); intervals are conditional
  on the networks.

## Reproduce

From the repository root, with the existing `.venv`:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests          # 153 tests
.venv/bin/python experiments/stage_7_7d.py --verify results/stage_7_7d/20261130_verification_v1
zsh research/stage_7_7d/run_all_verifies.sh <log file> results/stage_7_7d/20261130_verification_v1
```

## Completion status

| | |
|---|---|
| Implemented | yes: `src/underwater_verification.py`, `experiments/stage_7_7d{,_pilot}.py`, `tests/test_stage_7_7d.py` (7 tests) |
| Tested | 153/153 repository tests pass (`tests_before_run.log`) |
| Executed | once, frozen protocol: 120 scenes × 8 families × 2 shapes × 3 conditions, 23 min (`run_stdout.log`) |
| Verified | `--verify` (`verify.log`): 9 artifacts; the Stage 7.7C calibration re-derived exactly and η re-derived; summary and verdicts rebuilt from raw metrics; all 120 test scenes regenerated with the no-leak checks re-run; 2 scenes replayed with exact pixel counts (difference 0.0); 1,674 protected files unchanged |
| Earlier stages | 02:24–02:45 (`final_checks.log`). 153/153 tests pass. Every `--verify` passes: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C training, 7.7C (1,589) and 7.7D (1,674) |
| Supported | R2 (verification beats averaging, small); R5 "most" (68% of the strip excess removed) |
| Null or not supported | R1 (ties the best single source); R3 (does not beat every source) |
| Decision | R4: the separate arbitration study is needed (closure 4% [−1%, 8%]) |
| Answer to the question | the system can test its imagination against revealed evidence. Trust moves to the right source, and error falls in the not-yet-seen parts of verified frames (mechanism; not significant on the whole strip of those frames). But most hidden-part pixel-frames come before any reveal, so verification alone barely improves on averaging. Choosing whom to trust needs a signal available from the first frame |
