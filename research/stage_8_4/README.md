# Stage 8.4: acoustic generative imagination and unfamiliar-object generalization

**Status:** implemented, executed once, verified. Which claims are scientifically supported, and how strongly, is in
the completion table at the end.
- **Frozen plans:**
  - [`PROTOCOL.md`](PROTOCOL.md)
  - `training_protocol.json` (sha256 `d3279d13…`, frozen 23:53:47 before training; it pins the Stage 8.4 training code)
  - `protocol.json` (sha256 `194a4021…`, frozen 01:12:48 before the test run; it pins the pilot, the protected snapshot
    and the frozen Stage 8.3, 8.2 and 7.7C inputs)
- **Evidence:** `results/stage_8_4/20261130_imagination_v1/`. Training is under `training/`; the generated report is
  `REPORT.md`. The SHA-256 of the run's `artifact_sha256.json`, recorded in `research/stage_8/PROGRESS.md` right after
  the run, is `05e65b7b…`.
- **Nothing earlier was modified:** the 2,210 protected files are unchanged. The final checks (`final_checks.log`,
  02:40–04:07) pass:
  - 276/276 tests
  - all 14 Stage 7 verifies, with unchanged counts
  - the Stage 8.1 verify (6,048 sonar and 2,016 optical sequences bit for bit)
  - both Stage 8.2 and both Stage 8.3 verifies (replay differences 0.0; the same verdicts)
  - both Stage 8.4 verifies (replay and refit differences 0.0; the same verdicts)
  - every seed scan, rerun after these documents were written

  Apart from the new test count, the exit codes and the key counts that `final_checks.log` extracts are identical to
  the Stage 8.3 final checks (compared with timings removed).

## Question

Can the Stage 7.7 imagination machinery, run on acoustic evidence, complete the parts of objects that the sonar never
observes? And how much of what it gets right comes from the evidence, and how much from prior knowledge?

The sonar sees the front outline of each object, the free floor in front of it and beside its shadow, and nothing
behind. Stage 8.3 showed that a translating object keeps showing the fixed sonar the same face. So everything in the
acoustic shadow must come from prior knowledge, constrained by the outline and the shadow's width.

## Verdict

The test set is 192 fresh scenes × 8 families (the seven Stage 7.6 families and held-out compositions) × 2 shapes × 12
pings, south pose. Unless stated otherwise: standard acoustic condition, plain Brier in the true acoustic shadow,
scene-paired 95% intervals.

| rule | contrast | group | result | verdict |
|---|---|---|---|---|
| R1 | memory + broad network − memory + familiar network | shape_unfamiliar | **−0.118 [−0.128, −0.109]** (0.061 against 0.179) | supported |
| R2 | library − broad network | shape_unfamiliar | **+0.014 [+0.012, +0.015]** (0.075 against 0.061) | contradicted |
| R3 | library − smoothness | shape_unfamiliar | **+0.011 [+0.010, +0.012]** (0.075 against 0.064) | contradicted |
| R4 | library − broad network | held-out compositions | **+0.008 [+0.006, +0.010]** (0.051 against 0.044) | contradicted |
| R5 | novelty-gated arbiter − best rule without novelty | all eight families | **−0.010 [−0.011, −0.009]** (0.045 against 0.055) | supported |

shape_unfamiliar is polygons, geometry (crescents, chevrons) and combined (the same with diagonal motion).

**Co-headlines** (ratios of sums; standard condition):
- **Breadth removes about two thirds of the error.** On shape-unfamiliar objects, the broad network removes **0.647
  [0.641, 0.652]** of the familiar hybrid's shadow excess over the family oracle. The library removes 0.574 [0.568,
  0.580].
- **The arbiter closes 0.655 [0.628, 0.680]** of the gap between plain averaging and the privileged per-family choice
  of source, over all eight families. Stage 7.7E's optical arbiter closed 0.373; that is context only, since the regions,
  sources and oracles differ.

**In one sentence.** Broad shape experience is what lets the sonar imagine unfamiliar objects. A network trained on
many shapes does this better than explicit Bayesian inference over the same shapes, and about as well as plain
smoothness (descriptive: 0.061 against 0.064; no prespecified contrast). A first-ping novelty signal decides well when to
fall back on the familiar network. What remains is mostly prior knowledge, not evidence.

## What the results show

**1. The familiar network over-fills, and breadth fixes it.**

| shape-unfamiliar, shadow | Brier | object recall | free pixels called object | forcing toward a familiar shape |
|---|---|---|---|---|
| memory + familiar network | 0.179 | 0.97 | 22% | +0.345 |
| memory + broad network | 0.061 | 0.80 | 6.5% | +0.013 |
| smoothness | 0.064 | 0.78 | 8.1% | +0.021 |
| library | 0.075 | 0.83 | 10% | +0.158 |
| family oracle (PRIV.) | 0.000 | 1.00 | 0% | −0.533 |

- The familiar network places a familiar-sized blob behind every front. It catches almost all of the object, but it
  also fills 22% of the free shadow with object.
- The forcing statistic (Stage 8.2) shows the pull toward a familiar shape: +0.345 for the familiar network, about 0 for
  the broad network (S25: +0.332 [+0.321, +0.343]).
- **Breadth costs on familiar shapes.** There the familiar network is almost exact (0.007), and the broad network is
  worse by +0.047 [+0.042, +0.053] (S9).

**2. Explicit library inference does not beat the network trained on the same shapes.**
- **It loses on unfamiliar objects.** On the shape-unfamiliar families and the compositions it loses to the broad network
  (R2, R4) and to smoothness (R3). Against smoothness on the compositions the interval contains 0: −0.0012 [−0.0051,
  +0.0022] (S7).
- **It wins only on familiar shapes at another size or with diagonal motion** (size_or_motion, where its rectangles and
  triangles fit):
  - against the broad network, −0.019 [−0.022, −0.016] (S2)
  - against smoothness, −0.024 [−0.027, −0.021] (S3)
  - **The pooled verdict would mislead.** Pooled over the six shifted families (the Stage 7.7C pool) the library looks
    slightly better: −0.0025 against the broad network, −0.0065 against smoothness (S5, S6). The frozen wording rule
    forbids reading that as generalization to unfamiliar shapes; the probe had shown the sign flip.
- **Its 4,096 shapes add nothing there.** On shape-unfamiliar objects the full library does no better than the same
  inference over the familiar square and triangle: −0.0003 [−0.0012, +0.0007] (S16). The latter's temperature, 512, is
  so high that it is almost a flat prior.
- **Perfect evidence does not rescue it.** With the true acoustic evidence (PRIV.), the library scores 0.063, no better
  than the broad network on estimated evidence (0.061).
- **Compared with Stage 7.7C** (optical evidence, the whole hidden strip; magnitudes are not comparable across the
  regions):
  - **The directions agree on the same groups.**
    - On shape-unfamiliar objects 7.7C's broad network also beat the library (+0.0005).
    - On size-or-motion the library also won (−0.0017).
    - On crescents and chevrons the library also lost to smoothness (+0.0015).
    - Pooled over the six shifted families, the library is slightly better in both studies (7.7C −0.0006; here −0.0025).
  - **Three things differ.**
    - Polygons: a tie in 7.7C; here the broad network wins (0.030 against 0.046).
    - Compositions: a tie in 7.7C (−0.00005); here the broad network wins (R4).
    - The library's breadth: it helped in 7.7C (−0.0024 against the familiar-only library) and adds nothing here (S16).

**3. Novelty arbitration works on sonar.**

| family | novelty (log Bayes factor, broad − familiar) | prior trust in the familiar network | arbiter Brier | best single source (PRIV.)¹ |
|---|---|---|---|---|
| familiar | −1.6 | 0.78 | 0.011 | memory + familiar network, 0.007 |
| motion (familiar shapes, diagonal) | −1.8 | 0.78 | 0.010 | memory + familiar network, 0.005 |
| scale_20 | +0.6 | 0.39 | 0.076 | library, 0.060 |
| compositions | +39.5 | 0.06 | 0.046 | broad network, 0.044 |
| scale_10 | +41.3 | 0.004 | 0.037 | broad network, 0.041 |
| polygons | +52.0 | 0.000 | 0.032 | broad network, 0.030 |
| geometry | +72.9 | 0.000 | 0.075 | smoothness, 0.079 |
| combined | +75.2 | 0.000 | 0.074 | smoothness, 0.078 |

¹ Chosen per family by the frozen in-sample rule: the lowest squared error summed over scenes. On three families it
differs from the lowest scene-mean Brier: geometry and combined (the broad network, 0.077 and 0.076) and scale_10 (the
library, 0.040). The arbitration-gap ratio uses the frozen rule.

- **The arbiter is the best non-privileged predictor** over all eight families: 0.045, against 0.057 for the library,
  0.060 for the broad network and 0.055 for plain averaging (S11–S13 all exclude 0).
- **Validation chose the arbiter's shape.** It is the novelty gate without verification. Without novelty, validation
  chose plain averaging, so R5 compares the gate with averaging.
- **The pre-registered weak point appeared as predicted.** Scale_20's novelty is about 0, so the gate gives the familiar
  network 0.39 of the trust (0.50 degraded) and scores 0.076 there, against the library's 0.060. All its frames
  searched every placement.
- **Verification adds almost nothing,** as predicted:
  - validation chose the lowest η of the Stage 7.7D grid
  - the verified mixture beats plain averaging by −0.0005 [−0.0006, −0.0004] (S14)
  - on top of novelty it adds nothing (S15)

**4. Evidence against prior.**
- **With the right prior and perfect acoustic geometry, the evidence suffices.** The family oracle is exact on the
  shape-unfamiliar families and the compositions. It is PRIVILEGED: exact templates, every ray's first hit, and the
  known motion set, which is richer than the true pixel evidence that library_perfect uses.
- **What the exact prior adds** beyond broad experience (PRIV.): +0.063 [+0.059, +0.068] (S18). This is an upper bound,
  because the oracle's evidence is also richer.
- **What estimated evidence and motion cost** the library: +0.012 [+0.010, +0.013] (S17).
- So most of the remaining shadow error is missing prior knowledge, not missing evidence.
- **The stated risk is borne out, descriptively.** The removed shares here (0.57–0.66 on shape-unfamiliar objects) are
  below Stage 7.7C's optical 0.70. That comparison is context only: the regions differ, and 7.7C's oracle had real error.

**5. Generalization gap** (descriptive): each predictor's excess over the oracle on shape_unfamiliar minus its excess on
familiar.

| predictor | gap |
|---|---|
| memory + familiar network | +0.177 |
| arbiter | +0.054 |
| library | +0.037 |
| memory + broad network | +0.011 |
| smoothness | −0.003, interval contains 0 |

Smoothness is equally good (and equally limited) on familiar and unfamiliar shapes.

**Degraded water** changes little. Broad against familiar network: −0.109 (S19). Library against broad network: +0.006
(S20). Arbiter against fixed prior: −0.007 (S21).

## Figures

All are in `results/stage_8_4/20261130_imagination_v1/`.
- **`examples.png`:** test scene 0, frame 11, four families × 2 shapes. Columns: input, truth, familiar network, broad
  network, smoothness, library, arbiter, family oracle (PRIV.). The white line is the true acoustic shadow.
  - The familiar network puts a square blob behind the chevron and the crescent; the broad network and smoothness follow
    the front.
  - On a 20 px square the familiar network predicts a 15 px square; the library predicts a 20 px box of uncertain depth.
  - One composition with a flat front gets novelty −3.6, and the gate trusts the familiar network (0.97).
- **`shadow_brier.png`:** shadow Brier per family and predictor, standard and degraded.
- **`novelty.png`:** mean novelty and the prior trust in the familiar network per family.
- **`removed_share.png`:** removed shares by group, with intervals.

## What was built

| file | role |
|---|---|
| `src/underwater_sonar_imagination.py` | scenes with held-out compositions, grammar sonar episodes, the Stage 7.7C/D sources on acoustic evidence with the answer-mask identity check. No seed literal |
| `experiments/stage_8_4_train.py` | all Stage 8.4 seeds; the broad networks (the Stage 8.2 recipe on the 7.7C library); calibration of priors, η and gates on validation; training verify |
| `experiments/stage_8_4.py` | test evaluation, privileged references, statistics, pilot rule, figures, report, verify |
| `experiments/stage_8_4_feasibility.py` | the smoke-seed probe that shaped the design |
| `tests/test_stage_8_4.py` | 23 tests: scenes, episodes, sources, calibration rules against brute force, statistics, seeds |
| `research/stage_8_4/run_all_verifies.sh` | every unit test and every verify from Stage 7 through 8.4 |

Reproduce, from the repository root:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests
.venv/bin/python experiments/stage_8_4_train.py --verify results/stage_8_4/20261130_imagination_v1
.venv/bin/python experiments/stage_8_4.py --verify results/stage_8_4/20261130_imagination_v1
```

## Limitations

- **The simulated sonar is a 2D physical approximation, not a calibrated simulator** (Stage 8.1). It assumes tall
  opaque objects and pixelated geometry.
- **Objects only translate and the sonar is fixed,** so the aspect barely changes; more viewpoints would add evidence.
- **One shared experience.** The library and the broad network share it: the Stage 7.7C grammar, designed by someone who
  knew the test families. On optical evidence the library was nearly as broad in what it could express.
- **Validation reuse.** The broad networks' epochs, the priors and the gates are all chosen on validation episodes that
  overlap.
- **The gate's validation mix** is one quarter familiar by episodes, about 0.30 by shadow pixels. Validation holds no
  20 px familiar-shaped episodes.
- **The family oracle is exact** on shape-unfamiliar objects and compositions, so the removed shares there are error
  reductions relative to the familiar hybrid.
- **Regions and categories use the true acoustic evidence** (evaluator-only).
- **192 test scenes,** as the pilot rule gave, and no correction for multiplicity across the 30 contrasts.

## Disclosures (before the freezes; smoke and probe seeds only)

1. **The feasibility probe shaped the design.** It used smoke seeds, and its script and results are in the repository.
   Its results led to these decisions before any freeze:
   - keep the Stage 7.7C placement rule
   - extend the temperature grid
   - drop the near and convex priors
   - make shape_unfamiliar and the compositions the primary pools, under a frozen wording rule
   - pre-register the scale_20 weakness with its prediction

   The primary pool was chosen after the probe showed library − smoothness changing sign. The choice follows the
   question, not a favourable direction: on the probe the library lost there.
2. **Independent code review.** It found no blocking bug, and it recomputed the primary contrasts and ratios from the
   raw sums. All its findings were adopted (listed in PROTOCOL.md). The main ones:
   - the training code is pinned
   - no raw sum is written to JSON
   - an interrupted run is restartable
   - the pilot, the snapshot and the frozen inputs are pinned
3. **Calibration edges.**
   - library_familiar chose the grid's upper edge, as anticipated.
   - η chose the lower edge: verification is best almost off.
   - ε chose its upper edge, as in Stage 7.7E.
4. **No measure was changed after the power pilot.** It recommended 192 scenes, set by the compositions contrast I4, and
   was verified before the count was set.
5. **Smoke runs before the review** no longer verify. They are superseded by `smoke_train_20261130_c` and
   `smoke_20261130_c`.

## Completion status

| claim | implemented | executed | verified | scientifically supported |
|---|---|---|---|---|
| Broad shape experience beats the familiar network on shape-unfamiliar objects in the acoustic shadow (R1) | yes | yes | yes | yes, for this simulated sensor; −0.118, two thirds of the excess removed |
| Library inference beats the network trained on the same shapes (R2) | yes | yes | yes | **no: contradicted** (the network is better, +0.014) |
| Library inference beats generic smoothness (R3) | yes | yes | yes | **no: contradicted** (+0.011) |
| The same on held-out compositions (R4) | yes | yes | yes | **no: contradicted** (+0.008) |
| A first-ping novelty gate beats the best rule without it (R5) | yes | yes | yes | yes; −0.010, and 0.655 of the arbitration gap closed |
| The library wins on familiar shapes at other sizes or motion (S2, S3) | yes | yes | yes | supported as secondary contrasts |
| Verification adds little on sonar | yes | yes | yes | supported descriptively (−0.0005, S14) |
| Remaining shadow error is mostly prior knowledge, not evidence (S17, S18) | yes | yes | yes | descriptive, with privileged references; S18 is an upper bound |
