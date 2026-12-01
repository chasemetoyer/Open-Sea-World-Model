# Stage 7.4 — predictive underwater imagination

Frozen plan: [`PROTOCOL.md`](PROTOCOL.md) / `protocol.json` (sha256
`d54d8a13d58bfbe912ed04dbb4d0a423c58291f7460aac4fd0065f7572fdcbb1`).
Executed evidence: `results/stage_7_4/20261128_prediction_v1/`.

## What was built

| File | Role |
|---|---|
| `src/underwater_forecast.py` | future targets, supplied-transition rollout tables, privileged trajectory reference, best-shift rigid consistency, trajectory-set metrics |
| `experiments/stage_7_4.py` | train forecasters and trajectory CVAE (`--train-only`), snapshot, single test evaluation (`--resume`), statistics, figures, report, `--verify` |
| `tests/test_stage_7_4.py` | 4 tests (future shifting, rollout = simulator, rigid consistency, no future leakage) |

## Reproduce

```sh
.venv/bin/python experiments/stage_7_4.py --output results/stage_7_4/<folder> --train-only
.venv/bin/python experiments/stage_7_4.py --snapshot-protected      # only once
.venv/bin/python experiments/stage_7_4.py --output results/stage_7_4/<folder> --resume
.venv/bin/python experiments/stage_7_4.py --verify results/stage_7_4/20261128_prediction_v1
```

## Deviations and disclosures

1. Fixed before the run after an independent code review (code only): the
   zero-support rate of the true-future log-likelihood is now split per
   forecast before averaging; the independent-Bernoulli log-likelihood is
   computed exactly from logits (it had been clamped).
2. Training ran with `--train-only` before Stage 7.3 closed (protocol already
   frozen; no test data). The checkpoints were trained by a slightly older
   runner version (run-mode and skip-list edits only); the reviewer replayed
   validation selection with the current code: identical to 1e-9 for the
   forecasters, RNG-noise level for the CVAE.
3. The example figure leaves the first two columns of sample rows blank (only
   future horizons are drawn); cosmetic.

## Results

Test: 150 paired scenes × 4 shapes × 3 conditions; forecasts after 2, 4, 6 and
8 observed frames for the next 4 frames; K = 32 imagined trajectories;
evaluated once. Means pool horizons, prefixes and conditions. Full tables:
`results/stage_7_4/20261128_prediction_v1/REPORT.md`.

**Familiar shapes: marginal future occupancy and sensory forecasts**

| predictor | dynamics | future Brier | balanced Brier | IoU | Brier t+1 → t+4 | RGB MSE, object region |
|---|---|---:|---:|---:|---|---:|
| persistence | none | 0.0351 | 0.194 | 0.494 | 0.016 → 0.053 | 0.116 (last frame) |
| frame-only forecaster | learned | 0.0242 | 0.170 | 0.423 | 0.013 → 0.034 | 0.071 |
| temporal forecaster | learned | 0.0050 | 0.030 | 0.871 | 0.003 → 0.007 | 0.025 |
| trajectory CVAE | learned | 0.0060 | 0.037 | 0.850 | 0.004 → 0.009 | — |
| structured rollout | supplied | 0.0012 | 0.008 | 0.974 | 0.001 → 0.001 | — |
| reference (privileged) | supplied | 0.0004 | 0.003 | 0.991 | 0.000 → 0.000 | — |

(Background-only RGB prediction: object-region MSE 0.159.)

**Familiar shapes: imagined trajectories (K = 32)**

| generator | energy score | nearest error | coverage (all 4 horizons IoU ≥ 0.9) | consistent (rigid motion) | valid | log p(true future) |
|---|---:|---:|---:|---:|---:|---:|
| static imagination (7.3 CVAE, not moved) | 0.184 | 0.036 | 0.000 | 0.92 (by construction) | 0.92 | — |
| independent (frame-only marginals) | 0.109 | 0.045 | 0.000 | 0.00 | 0.00 | −1,255 |
| independent (temporal marginals) | 0.047 | 0.009 | 0.116 | 0.00 | 0.00 | −278 |
| trajectory CVAE | 0.051 | 0.005 | 0.548 | 0.09 | 0.39 | ≥ −187 (IWAE) |
| trajectory CVAE, time-shuffled | 0.051 | 0.006 | 0.444 | 0.07 | 0.39 | — |
| structured rollout (supplied physics) | 0.006 | 0.001 | 0.972 | 1.00 | 1.00 | −0.30 |
| reference (privileged) | 0.001 | 0.000 | 0.993 | 1.00 | 1.00 | −0.06 |

**Held-out shapes (exploratory here; main analysis in 7.6)**: future balanced
Brier — temporal forecaster 0.083, trajectory CVAE 0.099, frame-only 0.199,
structured rollout 0.159 (zero support), familiar-catalog reference 0.089,
expanded reference 0.029. No learned generator covers a held-out future.

**Prespecified contrasts** (scene-paired 95% intervals, all conditions):

| | contrast | result |
|---|---|---|
| H1 | temporal − frame-only forecaster, future Brier | −0.0193 [−0.0202, −0.0182] |
| H1 | temporal forecaster − persistence, future Brier | −0.0301 [−0.0321, −0.0281] |
| H1 | temporal − frame-only, balanced Brier | −0.140 [−0.146, −0.133] |
| H2 | trajectory CVAE − independent, coverage | +0.432 [+0.402, +0.463] |
| H2 | trajectory CVAE − independent, energy score | **+0.0047 [+0.0035, +0.0060]** (opposite) |
| H2 | trajectory CVAE − independent, consistency | +0.090 [+0.077, +0.104] |
| H2 | time-shuffled − CVAE, consistency | −0.019 [−0.022, −0.017] |
| H2 | time-shuffled − CVAE, coverage | −0.104 [−0.116, −0.092] |
| H2 | static − moving imagination, energy score | +0.132 [+0.127, +0.138] |
| H3 | learned (CVAE) − supplied (structured), energy | +0.046 [+0.043, +0.048] |
| H3 | learned − supplied, coverage | −0.424 [−0.466, −0.381] |
| H3 | structured rollout − privileged reference, energy | +0.0043 [+0.0023, +0.0067] |
| H4 | trajectory CVAE, high − clean turbidity, energy | −0.0015 [−0.0035, +0.0000] |
| H4 | temporal forecaster, high − clean, Brier | −0.0007 [−0.0012, −0.0002] |
| H5 | temporal forecaster − persistence, RGB MSE object region | −0.091 [−0.098, −0.084] |
| H5 | same, all future-valid pixels | −0.0061 [−0.0068, −0.0055] |
| H5 | temporal forecaster − background-only, object region | −0.135 [−0.144, −0.125] |

## Interpretation

**Verdicts.** H1 supported. H2 mostly supported (coverage, consistency, the
time-shuffle ablation and moving-vs-static imagination as predicted) but the
energy score goes the other way. H3: supplied simulator dynamics beat learned
dynamics decisively on familiar shapes. H4 unsupported — degradation did not
hurt, as predicted in advance from 7.2's leakage finding. H5 supported.

1. **Learned temporal imagination supports real prediction.** With memory,
   a learned network forecasts where the object will be four frames ahead
   six to seven times more accurately than persistence or a frame-only
   network. It also predicts what the sensor will see there: object-region
   RGB error falls from 0.116 (last frame) to 0.025.
2. **Joint imagined trajectories carry information independent sampling
   lacks.** The trajectory CVAE did not collapse here: its samples differ, and
   pairing horizons correctly matters (time-shuffling costs 0.10 coverage).
   It covers the true four-frame future 55% of the time versus 12% for
   independent sampling. But its imagined objects are not physical: only 39%
   of its future masks are single objects within the size limit and 9% of its
   trajectories move rigidly. Shapes blur into blobs over the horizon
   (`example_trajectories.png`, median and worst cases). As in 7.3, the energy
   score rewards the hedging of independent samples, so it disagrees with
   coverage and consistency.
3. **Hard-coded physics wins for familiar objects — and fails for unfamiliar
   ones.** Rolling the structured catalog forward with the true simulator
   transition gives 97% coverage and perfectly rigid trajectories; this is
   supplied knowledge, not learned dynamics. On crescents and chevrons the
   same machinery has zero support and is beaten by the learned forecaster
   (balanced Brier 0.159 vs 0.083; exploratory). Learned pixel-level dynamics
   generalize better than catalog dynamics; neither covers unfamiliar futures.
4. **Turbidity again does not degrade forecasts** (−0.0007 Brier, high vs
   clean), consistent with the blur-before-mask leakage of the simulator.
   The sensory advantage over persistence shrinks at high turbidity
   (−0.156 clean → −0.023 high) because RGB contrast itself shrinks.

## Limitations

Learned dynamics were trained on one motion family (cardinal, constant speed,
reflection); the structured rollout and references use the true transition;
the consistency criterion requires exact rigidity within a 0.9 IoU tolerance;
energy scores are dominated by empty background pixels; held-out results are
exploratory (7.6 has the confirmatory analysis).

## Completion status

| | |
|---|---|
| Implemented | yes |
| Tested | 4 unit tests (66 repository tests passed before the run) |
| Executed | yes, once, frozen protocol, 150 test scenes |
| Verified | `--verify`: 22 artifacts, data regenerated exactly, summary rebuilt, scene-0 replay difference 0.0, 966 protected files unchanged (`verify.log`) |
| Scientifically supported | H1, H2 (coverage, consistency, ablations), H3 (supplied > learned), H5 |
| Scientifically unsupported | H2 (energy score), H4 |
| Blocked | none |
