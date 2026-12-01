# Stage 7.7E: can a first-frame novelty signal decide whom to trust?

**Status:** complete. The evaluation ran once (2026-11-30, 04:02–05:13). It verified.

**Frozen plan:** [`PROTOCOL.md`](PROTOCOL.md) and `protocol.json` (sha256 `4d407752…5f1a82a1e569`, frozen 2026-11-30 04:00).

**Evidence:** `results/stage_7_7e/20261130_arbitration_v1/`, with the generated `REPORT.md` and `arbitration.png`;
one post hoc analysis in `…_exploratory_split_bound/`.

**Authorization:** the user, 2026-11-29 (7.7C, then 7.7D, then the arbitration study if still
needed). Stage 7.7D's frozen rule R4 returned "needed". No model was trained.

**Earlier work:** every earlier file is unchanged (1,723 protected files), and every earlier
`--verify` passes (end of this file).

## Setup in one paragraph

**Sources and verification.** Scenes, sources and calibrations are exactly Stage 7.7C's, and
verification is exactly Stage 7.7D's (η = 3). Stage 7.7C's evaluation code was called unchanged,
with a new test seed and new held-out shapes. The four sources:

| source | what it is |
|---|---|
| `hybrid` | memory + the familiar network |
| `hybrid_broad` | memory + the broad network |
| `smooth` | smoothness |
| `library` | Bayesian inference with the grammar library |

**Novelty** (`src/underwater_arbitration.py`). From the first frame in which the object has been
seen, the system asks whether the familiar shapes (square, triangle) explain the evidence in memory
as well as the broad library does. Novelty is the log Bayes factor of the broad library over the
familiar shapes, with Stage 7.7C's model; no evaluator knowledge is used.

**Arbiter.** Novelty sets the prior trust: g = sigmoid(a − b · novelty) on the familiar network,
the rest split over the broad sources by ε. Stage 7.7D's verification can then update it (w ∝
prior × exp(−η L), η = 3) or be left off. The arbiter is the validation-selected rule: a, b, ε and
whether to verify were chosen on validation episodes only. Validation chose a = 0, b = 0.3, ε = 1/3
(the upper end of its range) and **verification off**, so the arbiter is `novelty_gate`. For the
fixed prior it chose a = −1, ε = 1/6 and verification on.

**Controls:**
- `fixed_prior`: the best rule without novelty, with its own fitted prior and its own choice of
  verification. A1 = `arbiter` − `fixed_prior` compares the best rule with novelty against the
  best rule without it.
- `novelty_gate` and `novelty_verified`: the arbiter's prior without and with verification
  (A5 = their difference).
- `mixture`: Stage 7.7D's verified average (uniform prior).
- `uniform`: the plain average.
- `best_source_by_family`: PRIVILEGED, chosen per family on the test data.

**Scoring.** Plain Brier on the whole hidden strip; the primary pool is all eight families
(familiar included). 288 scenes.

## Verdicts

The rules were frozen before the run and are applied by code. Scene-paired 95% intervals; strip
Brier, all eight families.

| rule | verdict | contrast or ratio |
|---|---|---|
| R1: the best rule with novelty beats the best rule without it | **supported** | `arbiter` − `fixed_prior` −0.00064 [−0.00081, −0.00047] |
| R2: the arbiter beats verification alone | **supported** | `arbiter` − `mixture` −0.00060 [−0.00076, −0.00045] |
| R3: the arbiter beats the best single source | **supported** | `arbiter` − `library` −0.00073 [−0.00090, −0.00056] |
| R4: how much of the arbitration gap it closes | **less than half closed** | **37% [28%, 46%]** of the gap between averaging and the privileged per-family choice |
| R5: how much the arbiter solves | **most** | removes 0.716 [0.683, 0.750] of the familiar network's strip excess over the oracle |

- **Verification is off, so the arbiter is `novelty_gate`.** R2 therefore compares novelty without
  verification against verification without novelty. A4 and A6 are the same contrast, and
  `closure_arbiter` is `closure_novelty_gate`.
- **R4.** The gap's denominator interval is positive: per-family selection clearly beats averaging.
  The pilot had projected a half-width of ±0.33 for this ratio and warned that R4 might end
  "unresolved"; the realized half-width is ±0.09.
- **R5 does not discriminate much.** `library` alone already removes 0.693 and `uniform` 0.697; the
  arbiter adds about 0.02.

All eight families:

| predictor | strip Brier | fraction of the strip excess removed | share of the arbitration gap closed |
|---|---:|---:|---:|
| `hybrid` | 0.01826 | 0.389 | |
| `smooth` | 0.01131 | 0.638 | |
| `hybrid_broad` | 0.01051 | 0.669 | |
| `library` | 0.01012 | 0.693 | |
| `fixed_prior` | 0.01003 | 0.696 | −0.016 [−0.069, +0.035] |
| `uniform` | 0.01001 | 0.697 | 0 (by definition) |
| `mixture` (Stage 7.7D) | 0.00999 | 0.697 | −0.004 [−0.048, +0.035] |
| `novelty_verified` | 0.00958 | 0.709 | 0.224 [0.124, 0.323] |
| **`arbiter`** (= `novelty_gate`) | **0.00939** | **0.716 [0.683, 0.750]** | **0.373 [0.280, 0.463]** |
| `best_source_by_family` (privileged) | 0.00868 | 0.749 | 1 (by definition) |

Brier values are scene means; the two ratios are ratios of sums pooled over scenes and families,
as frozen (see disclosure 7).

## Results in more detail

### Novelty separates familiar from unfamiliar shapes

- **Separation.** AUROC of the sequence-mean novelty against the familiar family: 0.978–0.994 for
  the six families with unfamiliar shapes or sizes (compositions 0.978, scale 10 0.986, scale 20
  0.987, polygons 0.990, geometry 0.991, combined 0.994). Motion: 0.49, as intended. Those are
  familiar shapes, and the familiar network is their best source.
- **Timing.** Novelty is available in 79–99% of frames, by family and condition; verification only
  in 10–30%.
- **Prior trust in the familiar network** (mean over frames; low water matches clean water):

| family | clean water | high turbidity |
|---|---:|---:|
| familiar | 0.92 | 0.69 |
| motion | 0.91 | 0.69 |
| the six others | 0.03–0.07 | 0.06–0.12 |

At high turbidity blur makes familiar shapes look novel: their mean novelty is −1.7, against −15.6
in clean water. On the broad side the three sources get equal shares, by construction (ε = 1/3).
Novelty does not choose among them.

### Where the gain comes from

**By family.** From the frozen per-family tables (scene means), `arbiter` − `fixed_prior` is
−0.0016 on familiar, −0.0015 on motion and −0.0015 on scale 20. These three families carry 90% of
A1. The other five range from −0.0004 (combined) to +0.0001 (polygons, geometry). Novelty wins by
trusting the familiar network on familiar shapes and dropping it on the others.

**By region** (mechanism):

| region | A1: `arbiter` − `fixed_prior` | A2: `arbiter` − `mixture` | A3: `arbiter` − `library` |
|---|---|---|---|
| whole strip | −0.00064 [−0.00081, −0.00047] | −0.00060 [−0.00076, −0.00045] | −0.00073 [−0.00090, −0.00056] |
| strip, frames before any verification | −0.00107 [−0.00138, −0.00077] | −0.00101 [−0.00132, −0.00071] | −0.00155 [−0.00195, −0.00117] |
| strip, verified frames (134 scenes) | −0.00056 [−0.00088, −0.00022] | −0.00048 [−0.00077, −0.00017] | −0.00122 [−0.00162, −0.00081] |
| not-yet-seen parts (categories 3 + 4; 168 scenes) | −0.0154 [−0.0181, −0.0125] | −0.0155 [−0.0178, −0.0130] | −0.0210 [−0.0243, −0.0176] |

- **Before verification.** On the strip, the gain before any verification is about twice the gain
  after it. The split uses the system's own phase signal.
- **Not-yet-seen parts.** The gain is largest there. That region is selected with the true
  position, and only 168 scenes define it, so it is mechanism only.

### Prespecified groups and conditions

| group | A1: `arbiter` − `fixed_prior` | A2: `arbiter` − `mixture` | A3: `arbiter` − `library` |
|---|---|---|---|
| size or motion (scale 10, scale 20, motion) | −0.00106 [−0.00130, −0.00082] | −0.00122 [−0.00146, −0.00098] | −0.00120 [−0.00152, −0.00092] |
| unfamiliar pooled (the seven non-familiar families) | −0.00058 [−0.00077, −0.00039] | −0.00050 [−0.00068, −0.00032] | −0.00029 [−0.00047, −0.00013] |
| shape-unfamiliar (polygons, geometry, combined) | −0.00010 [−0.00037, +0.00015] | +0.00022 [−0.00004, +0.00047] | **+0.00062 [+0.00040, +0.00083]** |
| held-out compositions | −0.00006 [−0.00023, +0.00010] | −0.00001 [−0.00017, +0.00015] | +0.00001 [−0.00018, +0.00021] |

- **Shape-unfamiliar families.** The arbiter ties the other rules there and is worse than
  `library`.
- **Familiar family.**
  - It beats `library` (−0.0041 [−0.0047, −0.0034]) and `mixture` (−0.0018 [−0.0022, −0.0015]).
  - It is still worse than the familiar network alone: +0.00074 [+0.00052, +0.00096], and
    +0.0020 [+0.0015, +0.0027] at high turbidity.
- **Water.** A1–A3 hold in clean water and at high turbidity alike, all with intervals below 0:

| contrast | clean water | high turbidity |
|---|---:|---:|
| A1 | −0.00065 | −0.00062 |
| A2 | −0.00063 | −0.00055 |
| A3 | −0.00063 | −0.00092 |

### Verification on top of novelty hurts (A5)

`novelty_verified` − `novelty_gate` = +0.00019 [+0.00013, +0.00025]. Validation had +0.00029
(design check 3b), so validation's choice of "off" holds on test.

| group | A5 |
|---|---|
| familiar | +0.00052 [+0.00036, +0.00070] |
| size or motion | +0.00049 [+0.00035, +0.00063] |
| unfamiliar pooled | +0.00015 [+0.00010, +0.00020] |
| held-out compositions | +0.00011 [+0.00004, +0.00020] |
| **shape-unfamiliar** | **−0.00019 [−0.00025, −0.00013]** |
| high turbidity, all families | +0.00036 [+0.00025, +0.00047] |

- **Where it helps.** Verification helps only on the shape-unfamiliar families. That is where the
  choice among the broad sources matters: smoothness is the best source for geometry and combined.
- **Turbidity.** It does not repair the gate at high turbidity.

### Without novelty, a tuned prior adds nothing

A7 = `fixed_prior` − `mixture` = +0.000034 [+0.000003, +0.000066]. On test, the validation-selected
rule without novelty is marginally worse than Stage 7.7D's mixture (validation: −0.00008).

R1 does not rest on a weak control. Against `mixture` (R2) the gain is about the same size.

### Stage 7.7D replicates

On these fresh scenes, `mixture`:
- closes −0.4% [−4.8%, +3.5%] of the gap (Stage 7.7D: 4% [−1%, 8%])
- removes 0.697 of the strip excess (Stage 7.7D: 0.684)

### Where the rest of the gap is (post hoc)

**Method.** `experiments/stage_7_7e_exploratory_split_bound.py` was decided after the verdicts were
seen.
- It reads the raw sums, with the same pooling as `closure_arbiter`. There are no intervals.
- **Independent check.** It recomputes `closure_arbiter` (0.373) and the other frozen ratios with
  numpy only, outside the runner; all match.

**A perfect familiar/unfamiliar split.** It sends familiar and motion to `hybrid` and the other six
families to the broad side, without verification. It would close:

| broad side | share of the gap closed |
|---|---:|
| `library` alone (ε = 0) | **0.78** exactly |
| the selected even split (ε = 1/3) | **at least 0.54** |

- The ε = 1/3 figure is a convexity bound: the split's squared error is at most the average of the
  three broad sources'.
- Design check 5 had 0.85 on six design scenes.
- So at ε = 1/3 the gate loses at least 0.16 of the gap that a perfect split would close.

| family | share of the gap | best source | arbiter's closure within the family | perfect split, ε = 1/3 (lower bound) |
|---|---:|---|---:|---:|
| familiar | 0.28 | `hybrid` | 0.74 | 1.00 |
| motion | 0.22 | `hybrid` | 0.77 | 1.00 |
| geometry | 0.20 | `smooth` | −0.08 | 0.69 |
| combined | 0.18 | `smooth` | −0.02 | 0.68 |
| polygons | 0.06 | `library` | −0.22 | 0.89 |
| scale 10 | 0.04 | `library` | −0.77 | 0.12 |
| scale 20 and compositions | 0.02 and 0.00 | `library` | unstable (tiny gaps) | |

- **Geometry and combined** hold 38% of the gap. The arbiter closes none of it, while a perfect
  split with the same even broad mix would close at least two-thirds.
  - There the familiar network's mean trust is only 0.06 in clean water and 0.11–0.12 at high
    turbidity.
  - But its strip Brier is 3–4× the broad sources', so that small trust is costly.
- **Frames without object evidence** (descriptive, not measured as a cause). On those two families,
  frames with no object evidence yet hold two-thirds (clean water) to nine-tenths (high turbidity)
  of the familiar network's mean trust.
  - In such frames novelty is 0, and the gate gives the familiar network sigmoid(a) = 1/2.
  - The shares come from the diagnostics table of the generated `REPORT.md`, as ½ × (1 −
    evidence frame fraction) ÷ mean trust in the familiar network. That is exact only because
    validation chose a = 0.
  - That matches the validation mix, which is half familiar shapes. The test mix is 2/8
    familiar-shaped.
  - No stored region separates these frames, so their share of the error is unknown.

## Interpretation

1. **A signal available from the first frame does what verification could not.**
   - Asking whether the evidence looks like a familiar shape lets the system choose whom to trust
     before anything is revealed.
   - The rule with novelty beats the best rule without it, Stage 7.7D's verification and the best
     single source, in clean water and at high turbidity.
   - It closes 37% [28%, 46%] of the gap between averaging and the privileged per-family choice.
     Without novelty, neither verification nor a tuned prior closes any detectable share.
2. **The gain is where Stage 7.7D found the error:** before any verification, and in the
   not-yet-seen parts of objects (mechanism).
3. **Novelty makes a two-way split.**
   - Its gain comes from trusting the familiar network on familiar shapes and dropping it
     elsewhere.
   - It does not choose among the broad sources.
   - Where that choice matters (the shape-unfamiliar families; smoothness is best on geometry and
     combined), the arbiter does not beat the other rules and is worse than `library`.
4. **In this form, verification does not add to novelty.** On top of the novelty prior it hurts, as
   it did on validation. The exception is the shape-unfamiliar families, where it helps pick among
   the broad sources. A novelty gate with verification only within the broad side is a natural
   next step; it was not tested.
5. **Less than half the gap is closed, and the gate accounts for part of the rest.**
   - A perfect familiar/unfamiliar split with the same even broad mix would close at least 54%
     (post hoc bound; 85% on the six design scenes). So the gate costs at least 0.16 of the gap.
   - The loss is clearest on geometry and combined (38% of the gap). There the arbiter closes none
     of it, while a perfect split would close at least two-thirds: a little trust left on a much
     worse source cancels the gain.
   - Two weaknesses anticipated in the protocol are visible:
     - Before any evidence, the gate's trust in the familiar network (1/2) matches the validation
       mix (half familiar), not the test mix (2/8 familiar-shaped).
     - Blur makes familiar shapes look novel (trust 0.69 instead of 0.92 at high turbidity).
6. **Practically**, the arbiter is the best non-privileged predictor tested here on the primary
   pool. Its strip Brier is 0.00939, against 0.01001 for averaging and 0.01012 for `library` (−6%
   and −7%).

## Deviations and disclosures

1. **Changes before the freeze** (details in `PROTOCOL.md`):
   - **Design review** (advisor):
     - the `fixed_prior` control
     - the snapshot after Stage 7.7D's final checks
     - design check 3 as the validation analog of the primaries
     - the turbidity confound and the ε-dependence of R4, stated in advance
     - what A5 can and cannot show, stated in advance
   - **One structural change after the grids were committed.**
     - Design check 3b showed on validation that verification hurt on top of the novelty prior
       (0.011488 against 0.011779).
     - Verification therefore became a validation choice (on or off) for both rules, with the new
       `novelty_verified` predictor.
     - No grid was extended.
     - A first pilot, already running, was stopped before it wrote anything.
   - **Two bugs, fixed before the pilot.** Both are now computed in log space and covered by unit
     tests.
     - 0/0 arbiter weights, found by a unit test.
     - A prior that saturated in linear space, found by the independent review. It changes results,
       but the validation selection did not move: the grid changed by at most 6.6e-9 relative.
   - **Independent code review and a focused re-review:** after these fixes, no defect that changes
     results.
2. **Pilot.**
   - It used seed 799832, with shapes from 799836, and 36 scenes.
   - It chose 288 scenes, the upper bound, because of the decision ratio.
   - Realized half-widths: A1 ±0.00017, A2 ±0.00015, A3 ±0.00017; `removed_strip_arbiter` ±0.034;
     `closure_arbiter` ±0.092 (target 0.10; projected ±0.33).
3. **Smoke runs.**
   - `smoke_20261130_a`–`d` predate later fixes; their `--verify` no longer passes.
   - `smoke_20261130_e` (final code) verifies.
   - Their two scenes contain no hidden object pixel.
4. **Single attempt.** One evaluation, no restart.
5. **ε at the upper end of its range.**
   - Validation chose ε = 1/3, the design bound (the library keeps at least an equal share of the
     broad side).
   - The range was not extended.
6. **A7 changed sign from validation:** −0.00008 there, +0.000034 [+0.000003, +0.000066] on test.
   R1 does not rest on it: A2, against `mixture`, is about the same size.
7. **Two poolings.** Brier values and contrasts are scene means. The ratios are ratios of sums
   pooled over scenes and families, as frozen. On the scene-mean basis the arbiter's closure would
   read 0.46; the frozen estimand is 0.373.
8. **Privileged reference.**
   - `best_source_by_family` is chosen in-sample, by summed strip squared error. It is a reference,
     not a predictor.
   - On polygons and compositions, its pick (`library`) does not have the lowest scene-mean Brier;
     `hybrid_broad` does, by under 0.0001.
9. **One post hoc analysis** (`…_exploratory_split_bound/`). It was decided after the verdicts were
   seen, and gives no intervals.
10. **Test mix.** The gain sits in the familiar-shaped families. These are 2/8 of the test pool but
    half of the validation mix.

## Limitations

- **One unitless 2-D toy.** The sources, their calibrations and η are Stages 7.7C–D's.
- **Novelty knows two familiar shapes.** It separates familiar from unfamiliar; it cannot say which
  broad source suits an unfamiliar object. That is left to ε and to verification.
- **Novelty is computed on perceived evidence.** At high turbidity familiar shapes can look novel.
- **Frames before any evidence.** There novelty is 0 and trust is sigmoid(a), fitted on the
  validation mix.
- **The gate was fitted on a 50/50 validation mix** with no out-of-grammar shapes. The test is 1/8
  familiar (2/8 familiar-shaped, counting motion).
- **Privileged evaluation.** The validity mask is supplied, and categories use the true positions.
- **Network seeds.** Seeds are paired (familiar seed i with broad seed i); intervals are conditional
  on the networks.

## Reproduce

From the repository root, with the existing `.venv`:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests          # 165 tests
.venv/bin/python experiments/stage_7_7e.py --verify results/stage_7_7e/20261130_arbitration_v1
.venv/bin/python experiments/stage_7_7e_exploratory_split_bound.py      # post hoc
zsh research/stage_7_7e/run_all_verifies.sh <log file> results/stage_7_7e/20261130_arbitration_v1
```

## Completion status

| | |
|---|---|
| Implemented | yes: `src/underwater_arbitration.py`, `experiments/stage_7_7e{,_pilot,_exploratory_split_bound}.py`, `tests/test_stage_7_7e.py` (12 tests) |
| Tested | 165/165 repository tests pass (`tests_before_run.log`) |
| Executed | once, frozen protocol: 288 scenes × 8 families × 2 shapes × 3 conditions, 70 min (`run_stdout.log`) |
| Verified | `--verify` (`verify.log`): 9 artifacts; the Stage 7.7C calibration re-derived exactly, η checked, and both gate selections re-derived; summary and verdicts rebuilt from raw metrics; all 288 test scenes regenerated with the no-leak checks re-run; 2 scenes replayed with exact pixel counts (difference 0.0); 1,723 protected files unchanged |
| Earlier stages | 05:29–05:58 (`final_checks.log`). 165/165 tests pass. Every `--verify` passes: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C training, 7.7C (1,589), 7.7D (1,674) and 7.7E (1,723) |
| Supported | R1 (the best rule with novelty beats the best rule without it); R2 (beats verification alone); R3 (beats the best single source); R5 "most" (72% of the strip excess removed; `library` alone 69%) |
| Null or not supported | none of the primaries. On the shape-unfamiliar families the arbiter is worse than `library` (secondary) |
| Decision | R4: less than half of the arbitration gap closed, 37% [28%, 46%]. Post hoc, a perfect familiar/unfamiliar split would close at least 54% with the same broad mix |
| Answer to the question | yes. A novelty signal available from the first frame (do the familiar shapes explain what has been seen?) chooses whom to trust better than verification or any fixed rule. It works by trusting the familiar network on familiar shapes and dropping it on the rest, and the gain comes before any verification. It closes 37% of the gap to the privileged per-family choice. What is left has two parts. The gate keeps some trust in the familiar network on unfamiliar shapes (on geometry and combined, mostly in frames before any evidence) and loses trust on familiar shapes at high turbidity; on geometry and combined the leftover trust alone cancels the gain. And novelty gives no signal for choosing among the broad sources |
