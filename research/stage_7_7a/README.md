# Stage 7.7A: how much of unfamiliar-object reconstruction does object-centric memory solve?

**Status:** complete. The evaluation ran once (2026-11-29, 11:24–11:42) and verified.

**Frozen plan:** [`PROTOCOL.md`](PROTOCOL.md) and `protocol.json` (sha256 `389e7154…c332d432be`,
frozen 11:24). The protocol pins the SHA-256 of the analysis code recorded at the power pilot.

**Evidence:**
- `results/stage_7_7a/20261129_memory_v1/`, with the generated `REPORT.md`
- one post hoc analysis in `results/stage_7_7a/20261129_memory_v1_exploratory/`

**Authorization:** `research/stage_7_7/PROPOSAL.md`. Only 7.7A was authorized. No model was
trained, and no program induction or category creation was built.

**Earlier work:** every earlier file is unchanged (1,447 protected files), and every
earlier `--verify` passes (end of this file).

## Verdicts

The rules were frozen before the run and are applied by code. Scene-paired 95% intervals.
"Unfamiliar" pools the six Stage 7.6 shifted families (frozen polygons, scale 10, scale
20, crescent/chevron geometry, diagonal motion, combined). The comparison network is the
v2-retrained 7.2 temporal network.

### R1: memory beats the network on already-seen parts of unfamiliar objects. **Supported.**

Hidden pixels whose object-relative point was visible in an earlier frame (category 2):

| | memory, estimated motion | network | memory − network |
|---|---:|---:|---|
| balanced Brier, all conditions | 0.080 | 0.280 | **−0.200 [−0.214, −0.186]** |
| plain Brier (proper) | | | −0.272 [−0.292, −0.251] |

- Memory is better in every unfamiliar family: polygons −0.16, scale 10 −0.22, scale 20
  −0.25, geometry −0.26, combined −0.28. The one exception is diagonal motion with
  familiar shapes: +0.020 [+0.010, +0.030].
- In clean water memory nearly solves these pixels: 0.021 vs 0.278; recall 0.97 vs 0.73.

### R2: estimating the motion costs accuracy. **Supported.**

- Memory with estimated motion minus memory with true motion: +0.031 [+0.026, +0.038]
  (balanced Brier, category 2).
- At high turbidity the cost is larger: +0.052 [+0.041, +0.062].
- Motion is estimated exactly on 97.6–99.3% of frame-to-frame steps in clean and low
  water, but only on 75–87% at high turbidity.

### R3: how much of the gap memory solves. **Less than half.**

**Headline:** the hybrid (memory where it has evidence, network elsewhere) removes **36%
[32%, 41%]** of the network's hidden-region excess error over the family oracle.

That ceiling comes from geometry. The network's excess splits into three parts:

| category | share of the network's excess | what can address it | removed by memory |
|---|---|---|---|
| hidden now, seen earlier (memory) | **45% [40%, 50%]** | memory | estimated motion 80% [77%, 83%]; true motion 93% [91%, 94%]; perfect perception and motion 100% |
| first seen later (predictive imagination) | **24% [20%, 27%]** | constructive imagination only | 0 by construction |
| never seen (structural completion) | **31% [26%, 36%]** | constructive imagination only | 0 by construction |

So memory can address at most 45%. It removes 80% of that, which gives 36%. The other
**55%** is the real target for constructive imagination (Stages 7.7B–D).

**About the R3 threshold.** "Most" required the interval's lower end to be at least 0.5,
but memory cannot remove more than the seen-earlier share, 0.449 [0.399, 0.504]. "Less
than half" was therefore close to forced by the geometry of occlusion, not by the quality
of the memory. `removed_memory_mem_est` (80% [77%, 83%]) is the informative measure of
memory itself. This threshold was fixed before the run; its relation to the ceiling is
noted here, after the fact.

**The headline mixes families with different shape novelty** (post hoc, per family; see
below). It is 42% [37%, 48%] for the three shape-unfamiliar families (polygons,
crescent/chevron, combined), where memory removes 85% of its category. It is lower for
size or motion changes, and negative (−31%) for familiar shapes under unfamiliar motion,
where the network already knows the shape.

## Results in more detail

### Water condition decides how much memory delivers (post hoc, by condition)

From the exploratory analysis; same definitions:

| | clean | low | high |
|---|---|---|---|
| memory removes, of the "seen earlier" excess (estimated motion) | 95% [92%, 97%] | 95% [92%, 97%] | 51% [44%, 57%] |
| same with true motion | 100% | 100% | 79% [74%, 82%] |
| hybrid removes, of the whole hidden excess | 43% [38%, 48%] | 43% [38%, 48%] | 23% [19%, 29%] |

- **Clean and low water: memory almost reaches its ceiling.** It removes 95% of what it
  can address (100% with true motion), and the hybrid solves 43% of the total. Over the
  whole hidden strip it halves the network's error on unfamiliar objects (balanced Brier
  0.143 → 0.075).
- **High turbidity: perception limits memory.** The shape-agnostic intensity perception
  misses dim, blurred object pixels (visible-pixel recall 0.88–0.91), and alignment
  errors grow. The hybrid is then worse than the network over the whole strip
  (0.146 → 0.170).
- The geometric shares do not depend on the water: 45 / 24 / 31%.

### Per family (post hoc)

From `results/stage_7_7a/20261129_memory_v1_exploratory_families/`; same definitions,
conditions pooled:

| family or group | seen-earlier share | memory removes, of the seen-earlier excess | hybrid removes, of the whole excess |
|---|---|---|---|
| polygons | 44% | 84% [81%, 87%] | 38% [33%, 45%] |
| crescent/chevron (geometry) | 47% | 86% [83%, 88%] | 43% [37%, 49%] |
| combined (geometry + diagonal motion) | 51% | 86% [84%, 88%] | 45% [39%, 50%] |
| **shape-unfamiliar, pooled** | **48%** | **85% [83%, 87%]** | **42% [37%, 48%]** |
| scale 10 | 52% | 73% [68%, 78%] | 37% [31%, 45%] |
| scale 20 | 36% | 81% [76%, 85%] | 28% [23%, 34%] |
| diagonal motion (familiar shapes) | 46% | −40% [−97%, −4%] | −31% [−68%, −9%] |
| all six (the frozen headline) | 45% | 80% [77%, 83%] | 36% [32%, 41%] |

- **Scale 20 does not inflate the headline.** The worry was that its large objects and
  large network errors would dominate the summed ratio; it sits below the pooled value.
- **Memory helps most when the shape is unfamiliar.** For familiar shapes under
  unfamiliar motion, the network's excess over the oracle is small and memory's
  high-turbidity misses exceed it, so memory makes things worse.

### Familiar shapes: the learned prior wins

On familiar squares and triangles the network already knows the shape. Memory then helps
only in clean and low water:

| water | memory, category 2 | network, category 2 |
|---|---|---|
| clean / low | 0.013 (better) | 0.019 |
| high | 0.156 (worse) | 0.021 |

- Pooled over conditions, memory is worse on familiar shapes: P1_familiar +0.041
  [+0.032, +0.050].
- The hybrid also hurts familiar objects over the whole strip: +0.019 [+0.015, +0.024].
- A system that uses memory only when the object is unfamiliar, or only when perception is
  reliable, would avoid this. The Stage 7.6 novelty detector could make that choice. This
  was not tested here.

### Whole hidden strip (Stage 7.6 region), and why it hides the gain

Hybrid − network, balanced Brier over every hidden pixel:

| family | hybrid − network |
|---|---|
| unfamiliar pooled | −0.038 [−0.049, −0.028] |
| scale 20 | −0.145 |
| combined | −0.013 |
| geometry | −0.006 (n.s.) |
| polygons | +0.007 [+0.000, +0.013] |
| scale 10 | +0.019 |
| diagonal motion | +0.014 |
| familiar | +0.019 |

The category view shows why polygons barely change over the strip although memory
transforms category 2 (0.254 → 0.095):
- Most of the network's category-2 error on unfamiliar shapes is false object pixels: it
  fills concavities with familiar parts, and memory correctly says "background" there.
- The strip metric averages its background half over thousands of easy background
  pixels, so that gain is diluted, while memory's misses at high turbidity count in full.
- On 20-px objects the network under-fills: category-2 recall 0.41, against 0.90 for
  memory. That is an object-pixel gain, and it shows up in the strip metric.

### Perception of visible pixels (category 1)

- On unfamiliar objects the shape-agnostic intensity perception beats the network:
  0.035 vs 0.054, contrast −0.019 [−0.023, −0.016]. In clean water it is exact (0.000 vs
  0.043). The network distorts even visible unfamiliar shapes, which reproduces Stage
  7.2's exploratory E2 on the corrected renderer.
- At high turbidity the network is better (0.073 vs 0.104).

### What constructive imagination must solve (categories 3 and 4)

In the 55% that memory cannot address, the network is far from the privileged oracle on
unfamiliar objects:

| category | network | family oracle |
|---|---:|---:|
| first seen later | 0.314 | 0.037 |
| never seen | 0.320 | 0.066 |

Pixel shares of hidden object pixels are stable across families: about 42% seen earlier,
21% first seen later, 37% never seen.

Full tables are in the run's `REPORT.md`, for every family, predictor and category:
balanced Brier and object recall, the motion diagnostics, and all 25 contrasts.

Figures:
- `categories.png`
- `example_clean.png` and `example_high.png`: a crescent, with the truth, the category
  map, the network, memory, hybrid and oracle. The selection was fixed in advance (scene
  0), and in that scene the object never passes under the strip, so the figure shows
  perception rather than memory:
  - the network adds a phantom part in the crescent's concavity although the whole
    crescent is visible
  - the memory's perception is exact
  - the teal regions are the pure memory's 0.5 fallback for locations it never observed

## Interpretation

1. **Part of the Stage 7.6 "imagination failure" was a memory failure.** On unfamiliar
   objects, 45% of the network's excess error lies in parts the sensor had already shown.
   An explicit memory that knows only "the object is rigid and translates" removes 80% of
   that excess, and 95% in clear water. The learned temporal network, despite its
   recurrent memory, overwrites what it saw with familiar parts.
2. **Memory alone is not enough.** It removes 36% of the total gap (43% in clear water).
   The remaining 55% consists of parts not yet seen (24%) and parts never seen (31%).
   Only constructive imagination can address them. These are the targets for 7.7B–D, now
   with a measured baseline in each category.
3. **Alignment matters, perception matters more in turbid water.**
   - In clear water, estimated motion costs about 5% of the remembered excess, and true
     motion makes memory perfect.
   - At high turbidity the shape-agnostic perception misses blurred pixels and alignment
     degrades. Memory then removes only half of what it could.
   - Geometric visibility is not the same as usable information under turbidity, as the
     review of the proposal had cautioned.
4. **Memory and learned priors are complementary.** For familiar objects the learned
   prior is already better, especially in turbid water. A combined system should choose
   between them, for example with the 7.6 misfit detector. That would be a separate,
   prespecified study.

## Deviations and disclosures

1. **Independent code review before the pilot** (findings in `PROTOCOL.md`). It found two
   defects that would have changed results, and both were fixed before the pilot:
   - float32 rounding dropped locations seen once
   - tiny background probabilities could bias the motion estimate and anchoring

   Two minor points were also fixed: a second evaluation is now blocked, and the scene
   count is read from the pilot file.
2. **Pilot.**
   - It used seed 799792 and recorded only SDs and half-widths.
   - It chose the upper bound of 288 scenes. Projected half-widths for P1 (0.012) and the
     headline (0.053) remained slightly above their targets; the realized intervals are
     ±0.014 and ±0.05.
   - The analysis code is unchanged since the pilot; the protocol pins its SHA-256.
3. **α at the edge of the grid.** The calibration chose α = 0.01, the smallest value in
   the grid. Validation Brier was nearly flat at that end (0.01283 vs 0.01290 for 0.03).
   A smaller α would barely change the results.
4. **Smoke runs.**
   - `smoke_20261129_a` ran the pre-fix code; its `--verify` no longer passes.
   - `smoke_20261129_b` ran the final code and verifies.
   - Design checks used seed 799794 and the pilot used 799792; neither used test data.
5. **Single attempt.** One evaluation attempt, no restart.
6. **Two post hoc analyses**, both reading only saved metrics:
   - `stage_7_7a_exploratory.py`: the ratio estimands by water condition
   - `stage_7_7a_exploratory_families.py`: the ratio estimands per family, prompted by a
     final review question about whether scale 20 drives the pooled ratio (it does not)
7. **Ratios slightly above 1.** `removed_memory_mem_perfect` and the true-motion ratios in
   clean water are slightly above 1 (1.001). In category 2, perfect memory is slightly
   more accurate than the family oracle, whose posterior keeps a little uncertainty.
8. **R3 threshold above the ceiling.** R3's "most" threshold (0.5) sat above memory's
   attainable ceiling (`share_memory` 0.449 [0.399, 0.504]). See the note under the
   Verdicts.

## Limitations

- **One unitless 2-D toy.** The memory's rigidity assumption is exactly true in this
  simulator. Real objects deform, rotate and change appearance.
- **Privileged evaluation.** The validity mask is supplied, and the categories use the
  true positions (evaluator-only).
- **Privileged oracle.** The family oracle is given the true templates. "Excess over the
  oracle" is therefore measured against an observer that already knows the shape family.
  Whether a model without that knowledge can close the remaining 55% is the open
  question.
- **Simple perception and motion.** The perception is a two-parameter intensity
  threshold, and the motion estimate is greedy (one hypothesis). A learned or multi-
  hypothesis tracker might recover part of the high-turbidity loss.
- **Narrow data.** Three network seeds; intervals are conditional on those networks.
  Deep categories exist only where the object passes under the strip.
- **No multiplicity correction.** The primary contrasts are P1 and P2, and the headline
  estimand is `removed_hidden_hybrid`.

## Reproduce

From the repository root, with the existing `.venv`:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests          # 108 tests
.venv/bin/python experiments/stage_7_7a.py --verify results/stage_7_7a/20261129_memory_v1
zsh research/stage_7_7a/run_all_verifies.sh <log file> results/stage_7_7a/20261129_memory_v1
```

## Completion status

| | |
|---|---|
| Implemented | yes: `src/underwater_memory.py`, `experiments/stage_7_7a{,_pilot,_exploratory}.py`, `tests/test_stage_7_7a.py` (11 tests) |
| Tested | 108/108 repository tests pass (`tests_before_run.log`) |
| Executed | once, frozen protocol: 288 scenes × 7 families × 2 shapes × 3 conditions, 18 min (`run_stdout.log`) |
| Verified | `--verify` (`verify.log`): 12 artifacts; calibration re-derived from the training and validation data; summary and verdicts rebuilt from raw metrics; all 288 test scenes regenerated with the no-leak and clean-identity checks re-run; 2 scenes replayed for every predictor (difference 0.0); 1,447 protected files unchanged |
| Earlier stages | 11:45–11:54 (`final_checks.log`). 108/108 tests pass. Every `--verify` passes: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318) and 7.7A (1,447) |
| Supported | R1 (memory beats the network on seen parts of unfamiliar objects); R2 (estimated motion costs accuracy) |
| Answer to the question | memory alone solves 36% [32%, 41%] of the unfamiliar-object gap. Post hoc: 43% in clear water; 42% for shape-unfamiliar objects; negative for familiar shapes under unfamiliar motion. 55% remains for constructive imagination |
