# Stage 7.7C: does broad, part-based shape knowledge complete unfamiliar objects?

**Status:** complete. The evaluation ran once (2026-11-30, 00:32–00:59) and verified.

**Frozen plan:** [`PROTOCOL.md`](PROTOCOL.md) and `protocol.json` (sha256
`8afda7bb…0a2274ce`, frozen 00:29). The broad networks were trained once under their own
protocol, `training_protocol.json` (sha256 `741523f0…aa0fb936d`, frozen before training).

**Evidence:**
- `results/stage_7_7c/20261130_compositional_v1/`, with the generated `REPORT.md`
- `results/stage_7_7c/20261129_broad_v1/` (training)
- one post hoc analysis in `…_exploratory_expressibility/`

**Authorization:** the user, 2026-11-29 ("Proceed with 7.7C, then 7.7D, and then do the
arbitration study if you still see it as a needed fit"). Only the small Stage 7.2 perception
network was retrained, with its own recipe, on broader shapes. No program induction, category
creation or large generative model.

**Earlier work:** every earlier file is unchanged (1,589 protected files), and every earlier
`--verify` passes (end of this file).

## Setup in one paragraph

**Experience.** Experience is 4,096 shapes from a part grammar: unions of 1–3 rectangles,
ellipses or triangles, rotated in 15° steps, on a 20 px canvas. Two systems get exactly this
experience:
- **the library model:** Bayesian inference over shape and position with those 4,096 shapes
- **the broad network:** the same small temporal network as Stage 7.2, trained on episodes
  showing those shapes

**Predictors.** All start from the Stage 7.7A memory. They differ only on a shared answer mask:
hidden pixels never observed so far, in frames where the memory holds a noise-filtered object
cell.

| predictor | answer on the mask |
|---|---|
| `hybrid_broad` | the broad network |
| `smooth` | the Stage 7.7B harmonic field |
| `library` | the library posterior |
| `library_familiar` | the same inference with only the familiar square and triangle |

The familiar network (`hybrid`) and the privileged family oracle are references. Priors are
calibrated on held-out grammar validation episodes.

**Test families.** The seven Stage 7.6 families, plus a new `compositions` family: two held-out
grammar shapes per scene, new combinations of the parts that are never identical to a library
shape.

**Scoring.** Plain Brier on the whole hidden strip; 168 scenes, three conditions. "Unfamiliar"
pools the six Stage 7.6 shifted families.

## Verdicts

The rules were frozen before the run and are applied by code. Scene-paired 95% intervals;
negative means the first predictor is better.

### R1: the library beats a network trained on the same shapes. **Supported, small.**

- `library` − `hybrid_broad` on the strip, unfamiliar: **−0.00060 [−0.00086, −0.00033]**.
- Strip plain Brier:

  | familiar network | `hybrid` | broad network | `hybrid_broad` | **`library`** | oracle |
  |---:|---:|---:|---:|---:|---:|
  | 0.0338 | 0.0204 | 0.0137 | 0.0112 | **0.0106** | 0.0029 |

- In the not-yet-seen region (categories 3 + 4): 0.157 (`hybrid_broad`) → 0.135 (`library`),
  against 0.032 for the oracle.

### R2: the library beats generic smoothness. **Supported.**

`library` − `smooth`: **−0.00100 [−0.00134, −0.00070]**.

### R3: held-out combinations of the parts.

- **R3a, against the broad network: null.** −0.00005 [−0.00049, +0.00037].
- **R3b, against smoothness: supported.** −0.00137 [−0.00193, −0.00089].

On new combinations of the same parts, explicit inference over the library does exactly as well
as the network trained on the same shapes.

### R4: how much memory + library solve. **Most.**

The table gives the fraction of the familiar network's whole-strip excess over the oracle that each
predictor removes.

| predictor | unfamiliar families | held-out compositions |
|---|---|---|
| memory + familiar network (`hybrid`) | 0.366 [0.304, 0.433] | 0.355 |
| memory + broad network | 0.673 [0.630, 0.718] | 0.639 |
| memory + smoothness | 0.663 [0.622, 0.707] | 0.592 |
| **memory + library** | **0.703 [0.664, 0.742]** | 0.654 |
| memory + library, perfect evidence | 0.809 [0.776, 0.842] | 0.779 |

The library adds **0.030 [0.020, 0.040]** beyond memory + the broad network. On compositions it
adds 0.015 [−0.004, 0.035].

## Results in more detail

### Breadth of experience does most of the work

Training the same small network on 4,096 part-based shapes instead of squares and triangles:
- **Halves its strip error on unfamiliar objects.** The network alone goes from 0.0338 to 0.0137.
  With memory, `hybrid_broad` − `hybrid` is −0.0092 [−0.0110, −0.0074].
- **Shrinks its error on the not-yet-seen parts of shape-unfamiliar objects fourfold.** In
  categories 3 + 4 it goes from 0.437 to 0.104 (oracle 0.033).
- **Costs accuracy on familiar shapes.** `hybrid_broad` − `hybrid` is +0.0049 [+0.0037, +0.0062]
  on the familiar family.

**Coverage matters for reading this.** The grammar contains squares and triangles at every size, so
scale 10, scale 20 and motion are not unfamiliar to the broad network; its shapes approximately
cover five of the seven families (expressibility 0.85–1.0). The clean out-of-grammar test is the
crescent and chevron families (geometry and combined; expressibility 0.61).

Descriptively, on per-scene means (not prespecified), the broad network removes this fraction of
the familiar network's excess over the oracle:

| family | strip | categories 3 + 4 |
|---|---:|---:|
| geometry | 0.84 | 0.82 |
| combined | 0.83 | 0.82 |
| polygons | 0.81 | 0.82 |
| held-out compositions | 0.63 | 0.62 |
| scale 10 | 0.73 | 0.63 |
| scale 20 | 0.31 | 0.17 |

So the gain holds on shapes the grammar covers poorly. It is smallest for large squares and
triangles: the library has few 20 px shapes (median largest side 15 px). There the library model
does better, 0.170 against 0.230 in categories 3 + 4.

### Where explicit inference wins: where the library can express the shape

**Expressibility** is the best IoU of a test template with any library shape. It is a prespecified
descriptive covariate; ordering the families by it was post hoc.

| family | expressibility | `library` − broad network | `library` − `smooth` |
|---|---:|---|---|
| scale 10 | 0.93 | −0.0003 [−0.0007, −0.0000] | −0.0006 [−0.0011, −0.0003] |
| scale 20 | 0.93 | **−0.0037 [−0.0050, −0.0025]** | −0.0050 [−0.0065, −0.0037] |
| familiar | 0.92 | −0.0004 [−0.0011, +0.0003] | −0.0030 [−0.0038, −0.0022] |
| motion | 0.92 | −0.0010 [−0.0017, −0.0003] | −0.0030 [−0.0041, −0.0021] |
| polygons | 0.85 | +0.0000 [−0.0002, +0.0003] | −0.0002 [−0.0005, +0.0001] |
| geometry (crescent, chevron) | 0.61 | +0.0007 [+0.0004, +0.0010] | +0.0015 [+0.0011, +0.0019] |
| combined (crescent, chevron) | 0.61 | +0.0007 [+0.0003, +0.0011] | +0.0014 [+0.0010, +0.0019] |

- **Near-exact copies available** (squares and triangles at new sizes or motion): the library
  wins.
- **Polygons:** it ties.
- **Shapes its grammar cannot express well** (crescents need subtraction; the chevron's best match
  is IoU 0.55): it loses to both the broad network and smoothness.

At group level (prespecified):
- shape-unfamiliar: `library` − broad network +0.0005 [+0.0002, +0.0007]
- size-or-motion: −0.0017 [−0.0022, −0.0011]

**Held-out compositions.** The library's best match to a new combination has median IoU 0.83
(10–90%: 0.74–0.91); a finite library approximates new combinations only roughly. Post hoc, within
this family the library's advantage over the broad network does not depend on how well it matches:
- Spearman correlation +0.01 over 168 scenes
- −0.00005 in both halves of the expressibility distribution

### Breadth within the same inference

`library` − `library_familiar`:
- unfamiliar: −0.0024 [−0.0029, −0.0019]
- compositions: −0.0007 [−0.0010, −0.0004]

A broad library beats a familiar-only one in the same machinery.

### Familiar shapes: the familiar network still wins

On the strip: familiar network 0.0045, `library` 0.0112, broad network 0.0136.

### Water condition

`library` − broad network:
- clean water: −0.00097 [−0.00129, −0.00067]
- high turbidity: +0.00013 [−0.00025, +0.00053]

At high turbidity:
- the priors answer fewer not-yet-seen pixels (66% against 84%)
- the motion offset is exact in fewer anchored frames (75% against 98%)
- relaxed searches rise from 0.1% to 4% of frames

So the library's advantage needs clean evidence.

### Ceiling and evidence cost

- With perfect evidence the library removes 81% of the strip excess. In categories 3 + 4 it scores
  0.121, against 0.135 with estimated evidence.
- Evidence cost: +0.015 [+0.011, +0.018].
- Ceiling contrasts (perfect evidence): `library_perfect` − `hybrid_broad_perfect` −0.0013 and
  `library_perfect` − `smooth_perfect` −0.0009 on the strip.

### What still remains

In categories 3 + 4 the best non-privileged predictor (`library`) scores 0.135, against the oracle's
0.032. The oracle is told the two exact templates.

## Interpretation

1. **Narrow experience was most of the Stage 7.6 failure, including for shapes the experience covers
   poorly.** The same small network trained on many part-based shapes, rather than on squares and
   triangles, cuts its error on unfamiliar objects in half. With memory it removes two thirds of
   the gap to the privileged oracle. Most test families are approximately inside the grammar, so
   the clean test is crescents and chevrons (best library match IoU 0.61). There the broad network
   still removes 82–84% of the familiar network's excess (descriptive). Breadth of experience
   generalizes beyond the shapes it contains.
2. **Explicit Bayesian inference over the experience adds little, and only where the library holds
   near-exact copies.** On average it adds 3% of the excess; it wins clearly for squares and
   triangles at new sizes. Where the object lies outside what the grammar expresses (crescents,
   chevrons), the network generalizes better. On new combinations of the same parts the two tie.
3. **A finite library is not compositionality.** New combinations are matched at IoU 0.83 at best.
   Beating the network there would need a model that assembles parts on the fly to fit the
   evidence (program induction), which was not authorized and not tested.
4. **Arbitration still matters.** The familiar network remains best on familiar shapes, and
   breadth costs accuracy there. No single source of shape knowledge is best everywhere.
5. **Turbidity again acts through perception.** The library's advantage needs clean evidence.

## Deviations and disclosures

1. **Changes before the freeze** (details in `PROTOCOL.md`):
   - **Design review** (advisor):
     - a shared answer mask
     - pruning as a stated modelling assumption with relaxation
     - principled part extents
     - a wider temperature grid
     - a reproducibility check
     - the expressibility covariate
   - **Independent code review.** It found no defect that would change results. One fix was made:
     smoke and pilot held-out shapes shared random streams with the scene draws. The real run
     never did.
2. **Temperature for `library_familiar`.** It chose the grid's edge (τ = 128). The reviewer showed
   its calibrated Brier is best there, so it is not under-tuned. `library` chose τ = 4, inside the
   grid.
3. **Facts about the grammar and the experience.** Both systems share this experience, so none of
   these biases R1–R3:
   - About 1% of grammar shapes carry one stray pixel.
   - The accepted library has 1,426, 1,509 and 1,161 shapes with 1, 2 and 3 parts.
   - The broad and familiar training sets differ in object positions as well as shapes, because the
     canvas sizes differ; the training script's docstring says "only in their shapes". This
     affects only the broad-versus-familiar network comparison.
4. **Calibration asymmetry.** The priors get isotonic maps fitted on validation; the networks do
   not, as in Stage 7.7B.
5. **Pilot.**
   - It used seed 799812, with shapes from 799817.
   - It chose 168 scenes, set by the ratio.
   - Realized half-widths:
     - P1 ±0.0003, P2 ±0.0003
     - P1c ±0.0004, P2c ±0.0005
     - `removed_strip_library` ±0.039
6. **Smoke runs.**
   - `smoke_20261129_a` predates the review fix; its `--verify` no longer passes.
   - `smoke_20261129_b` ran the final code.
   - The training smoke run `smoke_train_20261129_a` verifies.
7. **Single attempt.** One evaluation attempt, no restart.
8. **One post hoc analysis**, reading saved metrics and regenerating only the frozen held-out
   templates: `stage_7_7c_exploratory_expressibility.py` (expressibility against the library's
   advantage).
9. **Template routing.** The compositions templates carry the prefix `polygon_` only to route the
   frozen template lookup. The review confirmed it reaches no other code path.

## Limitations

- **One unitless 2-D toy.** Rigidity and pure translation are exactly true here.
- **The grammar is given, not learned.** It was designed by someone who knew the test families.
  The expressibility covariate shows where it fits.
- **A sample, not a composer.** The library is a finite sample of the grammar, not a compositional
  inference engine.
- **Privileged evaluation.** The validity mask is supplied, and categories use the true positions.
  The oracle and the `*_perfect` controls are privileged.
- **Three network seeds per network kind.** Intervals are conditional on those networks.
- **No multiplicity correction.** The primaries are P1, P2, P1c and P2c, and the co-headline is
  `removed_strip_library`.

## Reproduce

From the repository root, with the existing `.venv`:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests          # 146 tests
.venv/bin/python experiments/stage_7_7c_train.py --verify results/stage_7_7c/20261129_broad_v1
.venv/bin/python experiments/stage_7_7c.py --verify results/stage_7_7c/20261130_compositional_v1
zsh research/stage_7_7c/run_all_verifies.sh <log file> results/stage_7_7c/20261130_compositional_v1
```

## Completion status

| | |
|---|---|
| Implemented | yes: `src/underwater_grammar.py`, `src/underwater_compositional.py`, `experiments/stage_7_7c{,_train,_pilot,_exploratory_expressibility}.py`, `tests/test_stage_7_7c.py` (14 tests) |
| Tested | 146/146 repository tests pass (`tests_before_run.log`) |
| Trained | once, frozen training protocol: three broad networks, about 8 min each (`train_stdout.log`); training `--verify` passes (`train_verify.log`) |
| Executed | once, frozen protocol: 168 scenes × 8 families × 2 shapes × 3 conditions, 27 min (`run_stdout.log`) |
| Verified | `--verify` (`verify.log`): 13 artifacts; calibration re-derived (including the Stage 7.7A reproduction) and expressibility re-derived; summary and verdicts rebuilt from raw metrics; all 168 test scenes regenerated with the no-leak checks re-run; 2 scenes replayed for every predictor with exact pixel counts (difference 0.0); 1,589 protected files unchanged |
| Earlier stages | 01:04–01:20 (`final_checks.log`). 146/146 tests pass. Every `--verify` passes: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C training, and 7.7C (1,589) |
| Supported | R1 (library beats the same-experience network, small), R2 (library beats smoothness), R3b (on held-out compositions, library beats smoothness), R4 "most" (memory + library remove 70% of the strip excess) |
| Null | R3a (on held-out compositions, library ties the same-experience network) |
| Answer to the question | broad part-based experience recovers most of the unfamiliar-object gap, including on shapes it covers poorly (crescents and chevrons: 82–84% of the familiar network's excess, descriptive). A network trained on it does nearly as well as explicit Bayesian inference over the same shapes, which adds 3% of the excess, only where the library holds near-exact copies |
