# Stage 7.7B: do generic structural priors complete what memory cannot?

**Status:** complete. The evaluation ran once (2026-11-29, 22:36–22:53) and verified.

**Frozen plan:** [`PROTOCOL.md`](PROTOCOL.md) and `protocol.json` (sha256
`fcc7e838…16e4789f`, frozen 22:35). The protocol pins the SHA-256 of the analysis code
recorded at the power pilot:
- the runner, the pilot and the completion module
- the frozen Stage 7.7A code they import

**Evidence:**
- `results/stage_7_7b/20261129_completion_v1/`, with the generated `REPORT.md`
- two post hoc analyses: `results/stage_7_7b/20261129_completion_v1_exploratory_families/`
  (ratios per family) and `…_exploratory_groups/` (memory alone per family group, and where
  the structure differences lie)

**Authorization:** the user authorized Stage 7.7B on 2026-11-29. No model was trained, and
no program induction, category creation or new generative model was built.

**Earlier work:** every earlier file is unchanged (1,511 protected files), and every
earlier `--verify` passes (end of this file).

## Setup in one paragraph

Each scene renders the seven Stage 7.6 families with the corrected v2 renderer, in three
water conditions. Every predictor except the network and the privileged family oracle starts
from Stage 7.7A's object memory, which answers hidden pixels whose object-relative point was
seen earlier. They differ only on the **unknown** pixels: hidden pixels whose object-relative
point has not been observed so far, in frames where the memory holds object evidence. There
the predictors answer as follows:

| predictor | answer on unknown pixels |
|---|---|
| `hybrid` (Stage 7.7A) | the v2 temporal network |
| `near` | proximity: distance to the seen object cells |
| `smooth` | smoothness: harmonic, minimum-energy interpolation of the memory into the gap |
| `convex` | closure: signed distance to the convex hull of the seen object cells |

Each prior is turned into a probability by the same isotonic calibration, fitted on familiar
validation data only. The `*_perfect` controls run the same priors on privileged perfect
evidence (true visible occupancy and true motion).

The primary metric is plain Brier (proper). The primary region is the whole hidden strip,
which is defined by the validity mask alone. "Unfamiliar" pools the six shifted families.

## Verdicts

The rules were frozen before the run and are applied by code. Scene-paired 95% intervals;
negative means the first predictor is better.

### R1: smoothness beats the network where memory is silent. **Supported.**

- `smooth` − `hybrid` on the strip: **−0.0074 [−0.0089, −0.0059]**.
- Strip plain Brier:

  | network | hybrid | smooth | oracle |
  |---:|---:|---:|---:|
  | 0.0349 | 0.0220 | 0.0146 | 0.0039 |

- On the not-yet-seen region (categories 3 + 4), plain Brier falls from 0.315 (hybrid) to
  0.166, against 0.041 for the oracle (contrast −0.149 [−0.177, −0.121]).

### R2: closure beats the network where memory is silent. **Supported.**

- `convex` − `hybrid` on the strip: **−0.0056 [−0.0070, −0.0042]**.
- Categories 3 + 4: from 0.315 to 0.218 (−0.097 [−0.127, −0.067]).

### R3: smoothness adds to proximity. **Supported**, on the strip and in categories 3 + 4.

- `smooth` − `near` on the strip: **−0.0026 [−0.0031, −0.0021]**.
- Categories 3 + 4: −0.060 [−0.070, −0.051] (R3m supported).
- Far background: −0.0004 [−0.0006, −0.0002].

Post hoc, in summed squared errors, only 3% [−6%, 10%] of the strip difference between
`near` and `smooth` lies in the far background. The structural gain comes from next to the
object.

### R4: closure adds to proximity. **Supported, but small.**

- `convex` − `near` on the strip: **−0.0008 [−0.0010, −0.0006]**.
- Categories 3 + 4: −0.008 [−0.011, −0.006] (R4m supported).
- Far background: −0.00007.

Post hoc, 9% [0%, 15%] of closure's strip gain over proximity lies in the far background. For
the shape-unfamiliar group all of it does: next to concave objects, closure is slightly worse
than proximity.

### R5: how much memory and a prior solve together. **Unresolved** for both priors.

The table gives the fraction of the network's whole-strip excess over the oracle that each
predictor removes.

| predictor | removes |
|---|---|
| memory alone (`hybrid`) | 0.292 [0.239, 0.352] |
| memory + `near` | 0.450 [0.384, 0.515] |
| **memory + `smooth`** | **0.545 [0.487, 0.601]** |
| **memory + `convex`** | **0.478 [0.413, 0.539]** |

Added by each prior beyond memory (`added_strip_*`):
- `near` 0.158 [0.115, 0.197]
- `smooth` 0.252 [0.213, 0.290]
- `convex` 0.185 [0.142, 0.224]

"Most" needed the interval's lower end to be at least 0.5. Both intervals contain 0.5, so
the verdict is unresolved. These intervals came out wider than the pilot projected (±0.06
against ±0.037).

**Comparable with the Stage 7.7A headline** (box categories 2–4):
- memory alone removes 0.293 [0.235, 0.356] here (Stage 7.7A: 0.36 [0.32, 0.41])
- memory + `smooth`: 0.518 [0.457, 0.577]
- memory + `convex`: 0.428 [0.354, 0.498]

## Results in more detail

### Generic structure works where the shape is new (prespecified family groups)

**On the whole strip** (proper region): for shape-unfamiliar objects, memory + `smooth`
removes **0.764 [0.732, 0.794]** of the network's excess over the oracle. Memory alone
removes 0.346 [0.292, 0.403] (post hoc), so `smooth` adds 0.417 [0.374, 0.459]. Most of that
is proximity: `near` adds 0.388 and `convex` 0.391. For the size-or-motion group, memory alone
removes 0.200 [0.141, 0.264]. There `smooth` adds nothing (−0.031 [−0.092, 0.024]), while
`convex` (−0.168) and `near` (−0.237) make things worse (all post hoc).

**In categories 3 + 4** (box regions; mechanism only, because the box is selected with the
true position): plain Brier, and the fraction of the network's excess over the oracle
removed:

| group | network | hybrid | near | smooth | convex | oracle | removed by smooth (cat. 3+4; strip) | removed by convex (cat. 3+4; strip) |
|---|---:|---:|---:|---:|---:|---:|---|---|
| shape-unfamiliar (polygons, geometry, combined) | 0.420 | 0.414 | 0.151 | **0.114** | 0.150 | 0.041 | **0.715 [0.678, 0.757]; 0.764 [0.732, 0.794]** | 0.662 [0.631, 0.693]; 0.737 [0.709, 0.765] |
| size-or-motion (scale 10, scale 20, motion) | 0.236 | 0.241 | 0.294 | 0.221 | 0.277 | 0.044 | −0.133 [−0.242, −0.037]; 0.169 [0.074, 0.258] | −0.396 [−0.524, −0.280]; 0.031 [−0.075, 0.136] |

Strip contrasts by group:

| group | smooth − hybrid | convex − hybrid | smooth − near | convex − near |
|---|---|---|---|---|
| shape-unfamiliar | −0.0147 | −0.0135 | −0.0013 | −0.0001 |
| size-or-motion | −0.0001 [−0.0011, +0.0009] | +0.0023 [+0.0012, +0.0035] | −0.0038 | −0.0014 |

Closure adds more beyond proximity for the convex shapes (squares and triangles) than for
the non-convex ones, as expected.

**Why the size-or-motion contrast and ratio disagree.** The contrasts weight every scene
equally; the ratios sum squared error over pixels.
- On the per-scene mean, `smooth` is slightly better than the network in categories 3 + 4
  (0.221 against 0.236).
- Summed over pixels it is worse (ratio −0.13).

A post hoc per-family breakdown (`…_exploratory_families/EXPLORATORY.md`) shows why:

| family | network, cat. 3+4 Brier | `smooth`, cat. 3+4 Brier | `smooth` removes (cat. 3+4) |
|---|---:|---:|---|
| motion (familiar squares and triangles, diagonal motion) | 0.072 | 0.237 | −2.9× |
| scale 20 | 0.288 | 0.225 | 0.08 [−0.01, 0.17] |
| scale 10 | 0.408 | 0.229 | **0.43 [0.34, 0.56]** |

- **Motion.** The network is already close to the oracle (0.043), and every prior is far
  worse. Because the network's excess there is small, the loss shows up as a large negative
  ratio.
- **Scale 20.** `smooth` roughly ties the network. `convex` loses: strip +0.0033 [+0.0010,
  +0.0057]; categories 3 + 4 ratio −0.18 [−0.29, −0.07].
- **Scale 10.** All three priors beat the network.

### Per family (prespecified strip contrasts)

| family | smooth − hybrid | convex − hybrid |
|---|---|---|
| familiar | +0.0082 [+0.0063, +0.0102] | +0.0103 [+0.0081, +0.0127] |
| polygons | −0.0091 [−0.0112, −0.0072] | −0.0084 [−0.0103, −0.0066] |
| scale 10 | −0.0063 [−0.0077, −0.0049] | −0.0055 [−0.0068, −0.0042] |
| scale 20 | −0.0016 [−0.0034, +0.0004] | +0.0033 [+0.0010, +0.0057] |
| geometry | −0.0168 [−0.0200, −0.0136] | −0.0155 [−0.0185, −0.0126] |
| motion | +0.0076 [+0.0059, +0.0093] | +0.0091 [+0.0073, +0.0109] |
| combined | −0.0182 [−0.0216, −0.0149] | −0.0167 [−0.0197, −0.0138] |

**Familiar shapes: the learned prior wins.** In categories 3 + 4 the network scores 0.055
against 0.227 for `smooth`. For squares and triangles it knows the extent that no generic
prior can infer.

### Water condition: turbidity costs through the estimated evidence

- **Strip contrast `smooth` − `hybrid`:** −0.0088 [−0.0105, −0.0071] in clean water and
  −0.0044 [−0.0057, −0.0032] at high turbidity.
- **Cost of estimated evidence for `smooth` in categories 3 + 4:**
  - clean water: 0.149, against 0.148 with perfect evidence (cost about 0.001)
  - high turbidity: 0.201 (cost about 0.053)
- The perfect-evidence controls do not depend on the water condition by design: their
  inputs are the true visible occupancy and true positions. Their constancy is therefore not
  evidence. The measured cost is.
- **Where the cost comes from:** at high turbidity the priors answer fewer category 3 + 4
  pixels (67% against 83% in clean and low water), and the motion offset is exact in fewer
  anchored frames (75% against 97.5%).

### Ceiling with perfect evidence (privileged)

Fraction of the category 3 + 4 excess removed, with estimated evidence and with perfect
evidence:

| prior | estimated evidence | perfect evidence |
|---|---:|---:|
| `smooth` | 0.339 | 0.467 [0.403, 0.526] |
| `convex` | 0.193 | 0.250 [0.166, 0.326] |
| `near` | 0.137 | 0.181 |

- **Cost of the estimated evidence** in categories 3 + 4: +0.018 [+0.010, +0.026] for
  `smooth` and +0.011 [+0.007, +0.015] for `convex`.
- **Ceiling contrasts on the strip.** All four are below 0:
  - `smooth_perfect` − `hybrid_perfect`: −0.0089
  - `convex_perfect` − `hybrid_perfect`: −0.0063
  - `smooth_perfect` − `near_perfect`: −0.0037
  - `convex_perfect` − `near_perfect`: −0.0011

### What still remains

Unfamiliar objects, categories 3 + 4:

| | plain Brier | object recall | false-positive rate |
|---|---:|---:|---:|
| `smooth` | 0.166 | 0.44 | 0.084 |
| `smooth`, perfect evidence | 0.148 | | |
| network | 0.315 | 0.57 | 0.27 |
| oracle | 0.041 | 0.82 | 0.002 |

The priors remove the network's confident false parts. But no generic prior can know how far
an object extends when only one side of it has been seen. The oracle can, because it knows
the shape family. The example figure (`example_clean.png`, chosen by the frozen
geometry-only rule) shows both effects on a 20-px square cut by a strip that wraps around
the image edge:
- the network truncates the square at the strip
- `smooth` fills it to the image border
- `near` and `convex` fade out within a few pixels

This case flatters `smooth`. The gap touches the image border, where zero flux carries the
object's value all the way to the edge, and this square does reach the wall.

### Replication of Stage 7.7A on fresh scenes

| quantity | Stage 7.7B | Stage 7.7A |
|---|---|---|
| network's box hidden excess in parts seen earlier | 0.388 [0.329, 0.452] | 0.449 |
| in parts first seen later | 0.249 | 0.24 |
| in parts never seen | 0.363 | 0.31 |
| removed by memory alone | 0.293 | 0.36 |

The difference is sampling, not a change of method:
- The same scene design and code run on a different seed.
- Here 29% of hidden object pixels had been seen earlier, against 42% in Stage 7.7A. The
  scene-bootstrap intervals, [0.23, 0.35] and [0.36, 0.48], nearly touch.
- The per-scene distribution is heavy-tailed: the top 10% of scenes hold 35–37% of all hidden
  object pixels, while the median scene is identical in both runs (3,085 pixels).
- `--verify` replays scenes with exact pixel counts.

## Interpretation

1. **For unfamiliar shapes, generic structure completes far better than learned familiar
   parts.** For polygons, crescents and chevrons, memory plus a smoothness prior removes
   76% of the network's hidden-strip excess; memory alone removes 35% (post hoc). In the box
   regions of the parts not yet seen, it removes 72% (mechanism). The learned network fails
   there because it completes with squares and triangles. A prior that says only "continue
   from what you saw" does much better, and most of that gain is already proximity.
2. **Smoothness, then closure, then proximity.** All three beat the network on unfamiliar
   shapes, and smoothness wins every comparison:
   - On the strip: −0.0018 [−0.0022, −0.0014] against `convex`.
   - In categories 3 + 4: −0.051 against `convex`.
   - Closure adds only a little beyond proximity. It fills a gap only when both sides of the
     object have been seen, and it overfills concave shapes.
3. **Where the learned prior is right, it should be used.** The network beats every generic
   prior by a wide margin on familiar shapes, and on familiar shapes under new motion. For
   size changes the picture is mixed: scale 10 favours every prior; on scale 20 `smooth`
   ties and `convex` loses. This
   repeats the 7.7A finding one level up: learned shape knowledge, memory and generic
   structure are complementary. An arbitration rule that decides when the familiar
   explanation fails is the natural next step, but it was not tested here. The Stage 7.6
   misfit detector is the obvious candidate.
4. **These three priors cannot finish the job.** With perfect evidence, smoothness still removes
   only about half (47%) of the excess in the not-yet-seen parts. The rest needs knowledge of
   shapes: how far an object extends beyond what was seen. That is the target of 7.7C
   (compositional shape priors) and 7.7D (testing hypotheses against later evidence).
5. **Turbidity costs through the estimated evidence.** In the parts not yet seen, the gap
   between estimated and perfect evidence for `smooth` is about 0.001 in clean water but
   0.053 at high turbidity. Fewer pixels are answered and the motion estimate fails more
   often.

## Deviations and disclosures

1. **Changes before the freeze** (details in `PROTOCOL.md`):
   - An independent read-only code review found one defect that would have changed results.
     The hull distance was wrong outside the hull; it was fixed before the pilot, along with
     several minor points.
   - After a further review, the calibration was changed using validation data only: from a
     logistic on capped features to an isotonic fit on uncapped features, the same for every
     prior. The caps had given `near` and `convex` a probability floor far from the object
     that `smooth` lacked.
   - The visualization rule was changed after the first smoke run, because scene 0 showed no
     hidden object.
2. **Pilot.**
   - It used seed 799802 (36 scenes) and recorded only SDs and half-widths. It chose 192
     scenes, set by P1.
   - Realized half-widths: P1 ±0.0015, P2 ±0.0014, P3 ±0.0005, P4 ±0.0002.
   - The co-headline ratios came out at ±0.057 and ±0.063, wider than the projected ±0.037.
3. **Calibration bins.** The code starts bins at the 513 quantiles 0, 1/512, …, 1, so it can
   produce 513 bins; `smooth` used 513. The protocol says "at most 512". This is immaterial.
4. **Smoke runs and seeds.**
   - `smoke_20261129_a` and `_b` ran superseded code; their `--verify` no longer passes.
   - `smoke_20261129_c` ran the final code and verifies.
   - Design checks used seed 799804 and unit tests 799803.
5. **Single attempt.** One evaluation attempt, no restart.
6. **Two post hoc analyses**, both reading only saved metrics:
   - `stage_7_7b_exploratory_families.py`: ratio estimands per family, prompted by the sign
     disagreement between the scene-weighted contrasts and the pixel-weighted ratios in the
     size-or-motion group
   - `stage_7_7b_exploratory_groups.py`: memory alone and what each prior adds, per family
     group, and the far region's share of the structure differences, prompted by the final
     review of this write-up
7. **Replication differences from Stage 7.7A** are sampling variation (see above).

## Limitations

- **One unitless 2-D toy.** The occluder is a vertical strip, so the unknown band is usually
  bounded by evidence on both sides. Other occluder geometries could favour different priors.
- **The image border may favour `smooth`.** Objects bounce off the image walls, and the
  harmonic solve has zero flux at the border, so where a gap touches the border `smooth`
  extends the object to the edge. That is right when the object touches the wall, which this
  simulator makes common.
- **Privileged evaluation.** The validity mask is supplied, and the categories use the
  true positions (evaluator-only). The family oracle and the `*_perfect` controls are
  privileged.
- **Narrow calibration.** The priors are calibrated on familiar shapes only (squares and
  triangles).
- **Simple priors.** The priors are simple and deterministic. Their only uncertainty is
  their calibration. A probabilistic shape prior that weighs alternative extents could do
  better.
- **Three network seeds.** Intervals are conditional on those networks.
- **No multiplicity correction.** The primaries are P1–P4 and the co-headline ratios.

## Reproduce

From the repository root, with the existing `.venv`:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests          # 132 tests
.venv/bin/python experiments/stage_7_7b.py --verify results/stage_7_7b/20261129_completion_v1
zsh research/stage_7_7b/run_all_verifies.sh <log file> results/stage_7_7b/20261129_completion_v1
```

## Completion status

| | |
|---|---|
| Implemented | yes: `src/underwater_completion.py`, `experiments/stage_7_7b{,_pilot,_exploratory_families}.py`, `tests/test_stage_7_7b.py` (24 tests) |
| Tested | 132/132 repository tests pass (`tests_before_run.log`) |
| Executed | once, frozen protocol: 192 scenes × 7 families × 2 shapes × 3 conditions, 17 min (`run_stdout.log`) |
| Verified | `--verify` (`verify.log`): 12 artifacts; calibration re-derived, including the Stage 7.7A reproduction; summary and verdicts rebuilt from raw metrics; all 192 test scenes regenerated with the no-leak checks re-run; 2 scenes replayed for every predictor, with exact pixel counts (difference 0.0); 1,511 protected files unchanged |
| Earlier stages | 22:58–23:09 (`final_checks.log`). 132/132 tests pass. Every `--verify` passes: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447) and 7.7B (1,511) |
| Supported | R1 (smoothness beats the network); R2 (closure beats the network); R3 and R3m (smoothness adds to proximity); R4 and R4m (closure adds to proximity, small) |
| Unresolved | R5: memory + `smooth` removes 0.545 [0.487, 0.601] of the strip excess, memory + `convex` 0.478 [0.413, 0.539] (memory alone 0.292) |
| Answer to the question | for shape-unfamiliar objects, memory + a smoothness prior removes 76% of the network's hidden-strip excess (memory alone 35%, post hoc; 72% of the not-yet-seen box excess, mechanism). Generic structure loses to learned shape knowledge on familiar shapes, and even with perfect evidence smoothness removes only about half of the not-yet-seen excess |
