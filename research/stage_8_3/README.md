# Stage 8.3: acoustic object memory and temporal prediction

**Status:** implemented, executed once, verified. Which claims are scientifically supported, and how strongly, is in
the completion table at the end.
- **Frozen plans:**
  - [`PROTOCOL.md`](PROTOCOL.md)
  - `training_protocol.json` (sha256 `746b00af…`, frozen 20:29:17 before training)
  - `protocol.json` (sha256 `6d78a18e…`, frozen 21:10:00 before the test run; it pins the pilot's `pilot.json`)
- **Evidence:** `results/stage_8_3/20261130_acoustic_memory_v1/`. Training is under `training/`; the generated report is
  `REPORT.md`.
- **Nothing earlier was modified:** the 2,051 protected files are unchanged. The final checks (`final_checks.log`,
  21:16–22:20) pass:
  - 253/253 tests
  - all 14 Stage 7 verifies, with unchanged counts
  - the Stage 8.1 verify (6,048 sonar and 2,016 optical sequences bit for bit)
  - both Stage 8.2 verifies (replay difference 0.0; the same verdicts)
  - both Stage 8.3 verifies (replay difference 0.0; the same verdicts)
  - every seed scan, rerun after these documents were written

  Apart from the new test count, the exit codes and the key counts that `final_checks.log` extracts are identical to
  the Stage 8.2 final checks (compared with timings removed).

## Questions

1. Does accumulating acoustic evidence over pings in object coordinates reconstruct what one ping misses?
2. Can the object's motion be estimated from sonar alone?
3. Can future occupancy be predicted 1–4 pings ahead?

## Verdict

The test set is 48 fresh scenes × 7 families × 2 shapes × 12 pings, south pose. Unless stated otherwise: standard
acoustic condition, plain Brier, scene-paired 95% intervals.

**M1, supported.** Adding the acoustic memory to the frozen Stage 8.2 network helps on shape-unfamiliar objects, on the
pixels the memory could know about.
- These are the pixels hidden now but evidenced in an earlier ping (category 2).
- Hybrid against network there: 0.324 against 0.434, a difference of **−0.110 [−0.131, −0.091]**.

**M2, supported, but small.** Over all hidden pixels near those objects (categories 2–4 inside the dilated box), the
hybrid scores 0.4645 against the network's 0.4756: **−0.011 [−0.014, −0.009]**.

**F1, supported.** A temporal sonar forecaster predicts future occupancy far better than holding the current
reconstruction fixed.
- Familiar shapes, 1–4 pings ahead: 0.0049 against 0.0332, a difference of **−0.028 [−0.031, −0.025]**.

**F2 (descriptive).** The forecaster sits **+0.0019 [+0.0018, +0.0020]** above the privileged perfect-geometry
trajectory reference rolled forward (0.0049 against 0.0030).

**In one sentence.** Memory works mechanically: motion is recovered from sonar alone on 84–99% of steps. But a
translating object keeps showing the sonar the same face, so memory has little to remember, and what it remembers is
mostly free floor at the shadow edges. Forecasting familiar objects, by contrast, is nearly as good as the privileged
limit.

## Why memory adds so little

**The aspect barely changes.**

| family | object pixels observed this ping | observed in this or any earlier ping, after 12 pings |
|---|---|---|
| familiar | 10.8% | 12.5% |
| polygons | 17.5% | 19.2% |
| scale 10 / scale 20 | 16.5% / 7.5% | 19.0% / 8.8% |
| geometry (crescent, chevron) | 19.6% | 21.6% |
| motion (familiar shapes, diagonal) | 10.8% | 13.2% |
| combined (geometry + diagonal) | 19.6% | 22.1% |

- Twelve pings add only about two percentage points of each object to what one ping shows. The rest (78–91% of object
  pixels) is never observed.
- Category 2 ("seen before, hidden now") is only 2–7% of the hidden pixels inside the box, and is mostly free floor.
  Those pixels were wholly lit at one ping and are partly lit later, at the shadow edges.

**Where it helps, it corrects the network's familiar prior.** On unfamiliar shapes the Stage 8.2 network over-fills the
shadow with a familiar-sized blob (Stage 8.2, P3). Remembered lit floor at the blob's edges trims it: on polygons the
category-2 Brier goes from 0.379 to 0.308.

**The bottleneck is perception, not motion.** On category 2 of shape-unfamiliar objects:

| step | Brier |
|---|---|
| network | 0.434 |
| hybrid, reader with estimated motion | 0.324 |
| hybrid, reader with true motion (PRIV.) | 0.321 |
| hybrid, perfect evidence with true motion (PRIV.) | 0.0002 |

- **Motion cost:** +0.0031 [+0.0008, +0.0058] (S3).
- **Perception cost:** +0.320 [+0.292, +0.351] (S4).
- **Coverage:** the shape-agnostic reader has data for only 44–61% of category-2 pixels. It reads the shadow edges
  conservatively, filing pixels next to an object's returns as "behind".

**Even perfect evidence would gain little overall.** The perfect-evidence hybrid's ceiling over all hidden pixels near
the object is −0.027 [−0.032, −0.023] (S5; 0.4485 against 0.4756). Most of those pixels are never evidenced at all, so
memory cannot reach them.

**Memory hurts where the prior is already right.**
- On familiar shapes the network is already almost exact on category 2 (0.0003). The reader's soft values (near-class
  0.80, echo 0.58) are worse, so the hybrid's category-2 Brier rises to 0.050 (S1: +0.050 [+0.032, +0.069]).
- Over all hidden pixels near familiar shapes the rise is +0.0056 (S2).
- This repeats Stage 7.7A's finding for familiar shapes.

**Memory helps more in degraded water** (S6: −0.148; S7: −0.016), where the network is worse.

**The roadmap's expectation about diagonal motion is not supported.** It predicted larger memory gains under diagonal
than cardinal motion. In the test, the category-2 share rose only slightly and not reliably under diagonal motion:
- motion − familiar: +0.008 [−0.005, +0.021] (D1)
- combined − geometry: +0.011 [−0.006, +0.028] (D2)

The hybrid's gains did not differ either (D3: −0.0003; D4: −0.0008; both intervals contain 0). The pilot had shown
clearer shares (+0.026, +0.032), but that was a smoke seed, and the test gives the answer.

## Motion from sonar alone

The causal Stage 7.7A alignment ran on the shape-agnostic reader. The object frame was anchored in every sequence.

| family | exact steps, standard | exact steps, degraded | mean offset error, standard (px) |
|---|---|---|---|
| familiar | 0.94 | 0.86 | 0.12 |
| polygons | 0.99 | 0.99 | 0.005 |
| scale 10 | 0.95 | 0.88 | 0.04 |
| scale 20 | 0.91 | 0.85 | 0.26 |
| geometry | 0.98 | 0.99 | 0.03 |
| motion (diagonal) | 0.92 | 0.84 | 0.12 |
| combined | 0.99 | 0.98 | 0.02 |

Irregular outlines (polygons, crescents and chevrons) align almost perfectly. A flat 15–20 px front slides along
itself, which makes it harder: the aperture problem. See `REPORT.md` for every row.

## Forecasting (whole tile, Brier)

| group | persistence | extrapolation | forecaster | reference (PRIV.) | family oracle (PRIV.) |
|---|---|---|---|---|---|
| familiar, all horizons | 0.0332 | 0.0093 | **0.0049** | 0.0030 | 0.0030 |
| familiar, t+1 → t+4 | 0.016 → 0.053 | 0.004 → 0.016 | **0.003 → 0.007** | 0.002 → 0.005 | |
| shape-unfamiliar, all horizons | 0.0386 | 0.0301 | **0.0279** | 0.0347 | 0.0011 |
| size or motion, all horizons | 0.0407 | **0.0213** | 0.0238 | 0.0356 | 0.0032 |

- **Familiar shapes.** The learned forecaster beats persistence (F1) and constant-velocity extrapolation (S12: −0.0044
  [−0.0059, −0.0028]). It sits close to the privileged roll-forward. Future IoU: 0.865 for the forecaster, 0.911 for
  the reference.
- **Unfamiliar shapes.** The forecaster still beats persistence (S9: −0.011 [−0.012, −0.010]). But it carries the
  network's familiar-shaped over-fill into the future, so it stays far from the family oracle (S10: +0.027).
- **Size or motion shifts.** Here plain extrapolation of the network's reconstruction does as well as the forecaster,
  or slightly better.
- **Degraded water** does not change F1 (S11: −0.028).

## Figures

All are in `results/stage_8_3/20261130_acoustic_memory_v1/`.
- `examples_memory.png`: test scene 0, frame 11, for the familiar, geometry and combined families. Columns: input,
  categories (true evidence), truth, network, pure memory, hybrid, perfect memory (PRIV.), family oracle (PRIV.). The
  hybrid trims the edges of the network's blob on crescents and chevrons. The never-seen region stays filled.
- `examples_forecast.png`: forecasts made at frame 5 for frame 9.
- `observed_share.png`: the share of object pixels observed in this ping, and in this or an earlier ping, per family.
- `horizons.png`: forecast Brier against horizon.

## What was built

| file | role |
|---|---|
| `src/underwater_sonar_memory.py` | the shape-agnostic evidence reader: Stage 8.2 carving plus an "echo" class for detections beyond the near band; its fit. No seed literal |
| `experiments/stage_8_3_train.py` | all Stage 8.3 seeds; the Stage 8.2 episodes regenerated and digest-checked; reader fit; memory alpha; forecasters (`PerceptionNet` unchanged, 4 outputs, Stage 7.2 recipe); snapshot; training verify |
| `experiments/stage_8_3.py` | memory variants and hybrids (Stage 7.7A code, unchanged); privileged roll-forward references; persistence; extrapolation; forecasts; categories; statistics; report; verify |
| `tests/test_stage_8_3.py` | 21 tests: reader, categories, roll-forward against brute force, extrapolation, forecast sums, causality, motion diagnostics, metrics, verdicts, recipe, seeds |
| `research/stage_8_3/run_all_verifies.sh` | every unit test and every verify from Stage 7 through 8.3 |

Reproduce, from the repository root:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests
.venv/bin/python experiments/stage_8_3_train.py --verify results/stage_8_3/20261130_acoustic_memory_v1
.venv/bin/python experiments/stage_8_3.py --verify results/stage_8_3/20261130_acoustic_memory_v1
```

## Limitations

- **The simulated sonar is a 2D physical approximation, not a calibrated simulator** (Stage 8.1). It assumes tall
  opaque objects and pixelated geometry.
- **Objects only translate, and the sonar is fixed.** That is why the aspect barely changes. A rotating object, or a
  moving sonar (several poses), would give memory far more to remember. That is the natural lever, and it is out of
  scope here.
- **The evidence reader is a simple non-learned inverse sensor model.** The perception cost (0.32 on category 2) shows
  that a better evidence reader is the main lever for memory.
- **The networks and the forecaster were trained on familiar shapes only.** Broad shape experience is Stage 8.4's
  question.
- **The categories use the true acoustic evidence** and are evaluator-only.
- **48 test scenes,** as the pilot rule gave. No correction for multiplicity across the 20 contrasts.
- **Forecasts cover occupancy only;** no ping (sensory) forecasting. Extrapolation ignores wall reflection.
- **Log loss is secondary.** The privileged references output exact 0/1 almost everywhere, so their log loss is clipped
  (clipping rate 0.98). Brier is primary.

## Disclosures (before the freezes; smoke and probe seeds only)

1. **The "echo" class was added after a feasibility probe on a smoke seed.** Stage 8.2's carving holds only about 62% of
   the truly observed surface pixels; the echo class raises this to about 95%.
2. **Memory contrasts were switched from pure memories to hybrids after the first smoke run.** A pure memory's fallback
   (0.5) scored 0.25 on category-2 pixels it had never covered, whatever the truth. `hybrid_true` was added for the
   motion and perception costs.
3. **Independent code review.** It found no blocking bug and independently recomputed the primary contrasts from the
   raw sums. All seven of its findings were adopted, listed in PROTOCOL.md. The two that mattered:
   - no pixel count is written to JSON, so none can collide with an earlier seed literal
   - pilot and test runs require exactly the three frozen forecasters and a finished training run
4. **No measure was changed after the power pilot.** The pilot (M1 −0.088, M2 −0.0092, F1 −0.025) gave 48 scenes and
   was verified before the scene count was set. The frozen protocol pins its `pilot.json`.
5. **Training data identity:** the training and validation episodes were checked by digest to be exactly the Stage 8.2
   episodes.

## Completion status

| claim | implemented | executed | verified | scientifically supported |
|---|---|---|---|---|
| Acoustic memory helps the network on seen-before pixels of unfamiliar objects (M1) | yes | yes | yes | yes, for this simulated sensor; category 2 is mostly free floor at the shadow edges |
| The hybrid improves all hidden pixels near unfamiliar objects, slightly (M2) | yes | yes | yes | yes; the effect is small (−0.011), and even perfect evidence caps it at −0.027 |
| A temporal sonar forecaster beats persistence (F1), close to the privileged limit (F2) | yes | yes | yes | yes, for familiar shapes; descriptive gap +0.0019 |
| Motion is recoverable from sonar alone | yes | yes | yes | descriptive (84–99% exact steps) |
| Perception, not motion, limits acoustic memory (S3, S4) | yes | yes | yes | supported as secondary contrasts |
| Memory hurts on familiar shapes (S1, S2) | yes | yes | yes | supported as secondary contrasts |
| Diagonal motion helps memory more than cardinal motion (D1–D4) | yes | yes | yes | **not supported** (all intervals contain 0) |
