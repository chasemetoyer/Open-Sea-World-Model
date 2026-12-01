# Stage 7.4/7.6-v2: re-testing the 7.4 and 7.6 turbidity conclusions without leakage

**Status:** complete. The evaluation ran once (2026-11-29, 09:26–10:34) and verified.

**Frozen plans:**
- [`PROTOCOL.md`](PROTOCOL.md)
- `training_protocol.json` (sha256 `acf2336f…a1a37b8`, frozen 08:12)
- `protocol.json` (sha256 `58ed57df…7d1413`, frozen 09:25)

**Evidence:** `results/stage_7_4_7_6_v2/20261129_retest_v1/`, with the generated
`REPORT.md`.

**Earlier work:** every Stage 7.1–7.6 and 7.1-v2 file is unchanged, and their `--verify`
runs pass (end of this file).

## Verdicts

The decision rules were frozen before any test scene existed and are applied by code.
"High − clean" is the scene-paired 95% interval; positive means turbidity hurts.

### Stage 7.4: "Turbidity again does not degrade forecasts". **Overturned.**

Once leakage is removed and the models are retrained on corrected images, high
turbidity degrades forecasts. Both primary contrasts are above 0
(R_F1 = supported):

| primary contrast (v2-trained model, v2 images) | clean → high | high − clean | original 7.4 estimate |
|---|---|---|---|
| temporal forecaster, future Brier | 0.00574 → 0.00598 (+4%) | **+0.00024 [+0.00002, +0.00041]** | −0.00066 (excluded) |
| trajectory CVAE, energy score | 0.05245 → 0.05455 (+4%) | **+0.0021 [+0.0015, +0.0028]** | −0.0015 (excluded) |

- **Small but consistent cost.** All three seeds of each model agree (forecaster
  +0.00029, +0.00024, +0.00020; CVAE +0.0024, +0.0023, +0.0016).
- **Secondary metrics agree:**
  - balanced Brier +0.0026 [+0.0014, +0.0037]
  - IoU −0.009 [−0.011, −0.007]
  - CVAE coverage −0.015 [−0.031, −0.001]
  - frame-only forecaster +0.00012 [+0.00002, +0.00022]
  - with noise held fixed (high − low), +0.00031 [+0.00014, +0.00045]: the cost
    comes from blur and attenuation, not from the extra noise
- **The strictly proper log score does not resolve it.** Its interval includes 0:
  negative log-likelihood +8.8 [−7.4, +20.1] nats. The Brier and energy scores are
  also proper and decide the rule.
- **The 7.4 result was leakage (R_FA = supported):**
  - On the same fresh scenes rendered by 7.1, the frozen 7.4 forecaster again
    improves with turbidity: −0.00062 [−0.00120, −0.00014] (7.4 reported −0.00066).
    The frozen CVAE does too: −0.0017 [−0.0035, −0.0001].
  - For the ideal observer, removing the leak makes high turbidity worse relative to
    clean: interaction +0.00105 [+0.00040, +0.00187].
- **Ideal observer.** Its own cost is negligible: +0.000012 future Brier, interval
  [+0.000000005, +0.000049] (0.00152 → 0.00153). The mechanical label "turbidity costs
  information" is correct, because the lower end is above 0 by 5e-9, but the effect is
  essentially nil. Most of the learned models' cost is therefore not lost information.

### Stage 7.6: "Turbidity again slightly helps". **Not upheld; the benefit was leakage.**

The frozen primary rule on the confirmatory polygons gives **null** (R_D1):

| primary contrast (v2-trained 7.2 temporal network, v2 images, frozen polygons) | clean → high | high − clean | original 7.6 estimate |
|---|---|---|---|
| unseen balanced Brier | 0.0842 → 0.0863 | +0.0020 [−0.00001, +0.0043] | −0.0172 (excluded) |
| deep-unseen balanced Brier | 0.1204 → 0.1203 | −0.0001 [−0.0042, +0.0044] | −0.0315 (excluded) |

- **The "helps" part is gone.** Both intervals exclude the original improvement, and
  all three network seeds have a non-negative unseen contrast (+0.0016, +0.0017,
  +0.0028).
- **The 7.6 benefit was leakage (R_DA = supported):**
  - On the same scenes rendered by 7.1, the frozen 7.2 network still improves:
    −0.0120 [−0.0190, −0.0059].
  - The family-oracle interaction is +0.0171 [+0.0099, +0.0260]. On 7.1 images the
    leak alone halves the oracle's error (0.0303 → 0.0159); on v2 images there is no
    such gain (0.0303 → 0.0330).
- **The other evidence points to a small cost, not a benefit.** The frozen rule rests
  only on the two polygon contrasts, and the unseen interval misses "above 0" by
  0.00001. Its mapped wording, "no detectable benefit, or cost", describes those two
  contrasts only. The rest:
  - the co-reported proper score: polygons plain unseen Brier
    +0.00051 [+0.00027, +0.00076]
  - each of the five other unfamiliar families (scale 10, scale 20, geometry, diagonal
    motion, combined) and the familiar family has an interval above 0, from +0.0013 to
    +0.0047. Pooled over all six unfamiliar families: +0.0023 [+0.0014, +0.0031].
    Familiar: +0.0015 [+0.0008, +0.0023], matching Stage 7.1-v2's +0.0013
  - the ideal observer: +0.00018 [+0.00008, +0.00029] plain Brier, a small genuine
    information cost
  - the best reading: without leakage, turbidity slightly hurts unfamiliar-object
    reconstruction too, but the prespecified polygon test alone is not decisive
- **Forecasting of unfamiliar objects (7.6's forecaster metric).** Null:
  - polygons −0.0009 [−0.0023, +0.0007]
  - diagonal motion +0.00002 [−0.0007, +0.0007]
  - the proper plain Brier on polygons: +0.00024 [+0.00013, +0.00034]

### Models trained in the leaky simulator are fragile, again

On v2 images the frozen models overstate the turbidity cost:

| frozen model | future Brier | energy score | polygon reconstruction |
|---|---|---|---|
| frozen 7.4 forecaster | +0.00147 (6×) | | |
| frozen 7.4 trajectory CVAE | | +0.0086 (4×; coverage 0.55 → 0.42) | |
| frozen 7.2 network | | | +0.0140 (7×) |

This is the same failure Stage 7.1-v2 found for perception (30×): the models learned to
rely on leaked light.

## What was built (new files only)

| file | role |
|---|---|
| `src/underwater_retest_v2.py` | this study's seeds; `TrajectoryReferenceV2` (the 7.4 trajectory posterior with the 7.1-v2 observation model); the 7.6 `shifted_scene` rendered by both renderers; common-random-number samplers |
| `experiments/stage_7_4_7_6_v2_train.py` | part 1: the nine 7.4 models retrained on v2 images (recipe and seeds copied from the frozen 7.4 protocol; `train_model` imported unchanged) |
| `experiments/stage_7_4_7_6_v2_pilot.py` | power pilot on dedicated seeds; set the scene counts |
| `experiments/stage_7_4_7_6_v2.py` | part 2: single evaluation, 45 contrasts, mechanical verdicts, figures, report, `--verify`, `--finish` |
| `tests/test_stage_7_4_7_6_v2.py` | 15 tests (list below) |
| `run_earlier_verifies.sh` | runs the repository tests and every earlier `--verify` |

The 15 tests cover:
- the v2 reference equals the 7.4 reference in clean water for sizes 10/15/20,
  polygons and diagonal motion
- v2 sufficient statistics equal brute-force blurs for sizes 10 and 20 and a polygon
- the both-renderer scene reproduces the 7.6 scene bit for bit
- the no-leak runtime check catches leaked light
- the noise sampler reproduces `ImaginationCVAE.sample` exactly
- the contrast and verdict logic
- the new seeds occur in no earlier file

## Design (details: [`PROTOCOL.md`](PROTOCOL.md))

**Retraining.**
- The nine 7.4 models (frame-only forecasters, temporal forecasters, trajectory CVAEs;
  seeds 74011–74033) were retrained on v2 renders of the 7.4 training scenes. Only the
  renderer changed.
- The v2 versions of the 7.2 perception networks come from Stage 7.1-v2.

**Test.** Fresh seeds, unit-tested as never used before. Every scene is rendered from
one latent episode by both renderers in the three 7.1 conditions.
- Forecasting: 150 paired scenes, 7.4 design, familiar shapes.
- Discovery: 264 scenes, each with all seven 7.6 families (familiar, frozen polygons,
  scale 10, scale 20, geometry, diagonal motion, combined).

**Common random numbers.** CVAE noise and reference sampling uniforms are shared across
renderer × condition. This lowers the variance of paired contrasts and does not change
expected scores.

**Statistics.** 2,000 scene-paired bootstrap resamples.

## Results

### Forecasting (familiar shapes; prefixes and horizons pooled)

| predictor | images | future Brier clean / low / high | energy clean / high | coverage clean / high |
|---|---|---|---|---|
| v2 temporal forecaster | v2 | 0.00574 / 0.00567 / 0.00598 | | |
| v2 trajectory CVAE | v2 | | 0.0525 / 0.0546 | 0.548 / 0.533 |
| frozen 7.4 forecaster | 7.1 | 0.00582 / 0.00557 / 0.00520 | | |
| frozen 7.4 forecaster | v2 | 0.00582 / 0.00575 / 0.00729 | | |
| frozen trajectory CVAE | v2 | | 0.0536 / 0.0622 | 0.546 / 0.415 |
| reference (privileged) | 7.1 | 0.00152 / 0.00112 / 0.00048 | 0.0057 / 0.0020 | 0.971 / 0.988 |
| reference (privileged) | v2 | 0.00152 / 0.00152 / 0.00153 | 0.0057 / 0.0058 | 0.971 / 0.971 |

### Discovery (unseen balanced Brier, clean / low / high)

| family | v2 temporal, v2 images | frozen 7.2 temporal, 7.1 images | family oracle, v2 images |
|---|---|---|---|
| familiar | 0.0126 / 0.0127 / 0.0141 | 0.0135 / 0.0117 / 0.0090 | 0.0091 / 0.0091 / 0.0091 |
| frozen polygons | 0.0842 / 0.0850 / 0.0863 | 0.0824 / 0.0829 / 0.0704 | 0.0303 / 0.0303 / 0.0330 |
| scale 10 | 0.0596 / 0.0597 / 0.0621 | 0.0580 / 0.0549 / 0.0478 | 0.0340 / 0.0340 / 0.0341 |
| scale 20 | 0.3504 / 0.3506 / 0.3522 | 0.3475 / 0.3469 / 0.3420 | 0.0015 / 0.0015 / 0.0019 |
| geometry | 0.1299 / 0.1311 / 0.1346 | 0.1296 / 0.1302 / 0.1111 | 0.0356 / 0.0356 / 0.0407 |
| diagonal motion | 0.0206 / 0.0204 / 0.0219 | 0.0217 / 0.0195 / 0.0156 | 0.0093 / 0.0093 / 0.0093 |
| combined | 0.1446 / 0.1462 / 0.1483 | 0.1450 / 0.1456 / 0.1265 | 0.0396 / 0.0396 / 0.0446 |

All 45 contrasts, every renderer × condition × predictor mean, the per-seed values and
the per-occluder-width breakdown are in the run's `REPORT.md`.

Figures:
- `forecasting_by_turbidity.png`
- `discovery_by_turbidity.png`
- `contrasts_sign.png`
- `example_discovery_scene.png` (a crescent, both renderers, high turbidity)

## Interpretation

1. **Both turbidity statements described the leaky renderer.**
   - On fresh scenes rendered by 7.1, both reversals replicate (forecasting −0.00062;
     polygons −0.0120).
   - With the corrected renderer, the improvement disappears for every model, and for
     the ideal observer.
2. **Without leakage, turbidity costs a little, as in 7.1-v2.**
   - Forecasts get about 4% worse at high turbidity.
   - Hidden-region reconstruction gets worse for every family: +0.0013 to +0.0047
     unseen balanced Brier, or 0.5–12% relative (polygons +0.0020, interval touching
     0).
   - The ideal observer's cost is close to zero in both parts. The images still pin
     down the visible part of the object, so its posterior hardly changes.
   - The learned models' cost follows their visible-region perception. On polygons,
     the v2 temporal network's visible balanced Brier rises from 0.016 to 0.038 at
     high turbidity, while the oracle's stays near 0.
3. **The 7.6 primary test is not decisive; the totality points to a small cost.**
   - The polygon unseen interval sits at [−0.00001, +0.0043], and the deep region
     (98 scenes) is noisy.
   - The frozen verdict is null. The co-reported proper score and every secondary
     family show a cost, so "turbidity helps unfamiliar-object reconstruction" should
     no longer be stated. "Turbidity hurts it" is supported only by secondary
     evidence.
4. **Simulator artifacts are learned.** On corrected images, models trained in the
   leaky simulator overstate the turbidity cost 4–7×. Any model trained on 7.1 images
   needs retraining before turbidity is studied.
5. **An incidental observation, not a prespecified analysis, motivates the next
   step.**
   - In the example scene, the crescent is fully visible in frames 0–3. Once the strip
     covers it, both networks fill its hidden part with a blocky familiar blob; the
     family oracle keeps the crescent.
   - A geometry-only measurement on a dedicated unit-test seed found that 27–74% of
     hidden object pixels (by strip width) were visible in an earlier frame, and
     50–95% in some frame. Details: `research/stage_7_7/PROPOSAL.md`.
   - So part of the unfamiliar-object failure may be a failure of object memory rather
     than of imagination. Stage 7.7A is authorized to test this.

## Deviations and disclosures

1. **Two-part freeze.**
   - The training protocol was frozen at 08:12, before training.
   - The evaluation protocol was frozen at 09:25, after training. The pilot needed the
     trained models.
   - The training telemetry seen before the freeze was pooled over random optics and
     never split by turbidity condition.
2. **Pilot.**
   - The pilot (seeds 799785/799786; sampling 799788) recorded only SDs, defined
     fractions and timing, never mean differences. It set 150 forecasting and 264
     discovery scenes.
   - After the pilot the runner changed in one line only, `TEST_SCENES`
     (`runner_diff_after_pilot.txt`).
   - `protocol.json` pins the SHA-256 of the runner, pilot, training script and source
     module.
3. **Independent code review before the pilot.** It found no error that changes a
   number, interval or verdict. Its seven minor points were fixed before the pilot
   (list in `PROTOCOL.md`).
4. **Training telemetry.** Trajectory-CVAE seed 74032 converged more slowly. Its
   selected validation negative ELBO was 0.064, against 0.041 and 0.046. The frozen
   recipe was kept, and its per-seed contrasts agree with the others.
5. **Smoke runs.**
   - `smoke_20261129_train_a` and `smoke_20261129_b` are debug runs against earlier
     runner versions: `_b` predates the one-line `TEST_SCENES` edit. Their `--verify`
     therefore fails with "source or checkpoint changed", which is expected.
   - `smoke_20261129_c` ran the final code and verifies (`smoke_c_verify.log`; re-checked
     after the run).
   - All smoke runs used only smoke seeds.
6. **Single attempt.** One evaluation attempt, no restart (`execution.log`).
7. **Wording of the 7.6 mapping.** The frozen mapping text for R_D1 = null reads "no
   detectable benefit, or cost". It is reported unchanged. Section "Verdicts" explains
   why secondary evidence points to a small cost.
8. **Observability measurement.** The measurement in Interpretation item 5 is
   exploratory, outside this protocol and made after the run started. It used a
   dedicated unit-test seed and no test data.

## Limitations

- One unitless 2-D toy. v2 neglects scattering behind the occluder, and the occluder
  halo is new relative to 7.1.
- The validity mask is supplied.
- Three model seeds; intervals are conditional on those models.
- Unseen and deep scores exist only where the object passes under the strip. Deep
  scores exist only for wide strips (98 polygon scenes).
- The 7.3 generators (CVAE discovery and forcing rates, structured catalog) and the
  7.6 novelty AUROCs were not re-tested; they would need their own v2 retraining.
- No multiplicity correction across 45 contrasts. The four primary contrasts and the
  two artifact rules decide the verdicts.

## Reproduce

From the repository root, with the existing `.venv`:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests          # 97 tests
.venv/bin/python experiments/stage_7_4_7_6_v2.py --verify results/stage_7_4_7_6_v2/20261129_retest_v1
zsh research/stage_7_4_7_6_v2/run_earlier_verifies.sh <log file>         # every earlier --verify
```

Re-executing from scratch needs a new run folder; the runners refuse to overwrite. MPS
training is not bit-reproducible across machines; evaluation from the saved
checkpoints is.

## Completion status

| | |
|---|---|
| Implemented | yes: v2 trajectory reference, both-renderer 7.6 scenes, retraining, pilot, evaluation runner |
| Tested | 15 new unit tests; 97/97 repository tests pass (`tests_before_run.log`) |
| Executed | once, frozen protocols: 150 forecasting and 264 discovery scenes, 68 min (`run_stdout.log`) |
| Verified | `--verify` (`verify.log`): 28 artifacts; summary and verdicts rebuilt from raw metrics; all 414 test scenes regenerated with the no-leak and clean-identity checks re-run; 2 scenes per part replayed for every model and reference (difference 0.0); training data regenerated, training code unchanged, validation selection replayed (0.0); 1,318 protected files unchanged |
| Earlier stages | baseline before the run and final checks after it: every `--verify` passes (`baseline_checks.log`, `final_checks.log`) |
| Supported | 7.4 statement overturned (R_F1 supported); both reversals were leakage (R_FA, R_DA supported) |
| Unsupported / null | R_D1 (primary 7.6 test) null; turbidity cost on unfamiliar objects supported only by secondary contrasts and the proper score |
