# Stage 7.2 — underwater optical perception

Status: see "Completion status" at the end. The frozen plan is
[`PROTOCOL.md`](PROTOCOL.md) / `protocol.json` (sha256
`76d74ceda2823683b534a5ef082769b56020c75659253661c08f6d5b56297247`).
Executed evidence: `results/stage_7_2/20261128_perception_v1/`.

## What was built

| File | Role |
|---|---|
| `src/underwater_benchmark.py` | New scene sampler on top of the frozen 7.1 simulator (paired shapes, randomized nuisances, reserved shift axes, frozen confirmatory polygons) |
| `src/underwater_models.py` | `PerceptionNet`: encoder → ConvGRU memory (8×8) → decoder; `temporal=False` resets memory every frame |
| `src/underwater_reference.py` | Privileged simulator-informed Bayesian reference (exact enumeration, radiance integrated out) |
| `src/underwater_metrics.py` | Region scores, deep-unseen region, calibration, familiar completion, bootstrap |
| `experiments/stage_7_2.py` | Data → baselines → training → single test pass → statistics → figures → report → `--verify` |
| `tests/test_stage_7_2.py` | 13 tests (bit-for-bit 7.1 reproduction, pairing, seeds, reference maths, leakage, metrics, causality) |

## Reproduce

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python experiments/stage_7_2.py --output results/stage_7_2/<new folder>
.venv/bin/python experiments/stage_7_2.py --verify results/stage_7_2/20261128_perception_v1
```

The run refuses to start if its settings differ from `protocol.json` and
refuses to overwrite an existing folder. Training on Apple MPS is not
guaranteed bit-reproducible across machines; checkpoints are saved, and
`--verify` replays test scenes from them, regenerates all data from seeds,
and rebuilds every summary number from the raw per-frame metrics.

## Deviations from the written plan (disclosed)

1. **Deep-unseen region added before freezing.** Two smoke runs
   (`results/stage_7_2/smoke_20261128_a`, `_b`; 64 training episodes,
   1 epoch, throwaway networks) evaluated the first 6 scenes of the real 7.2
   test seed. There the privileged reference reconstructed hidden pixels
   better at high turbidity than in clean water — blur leakage across the
   strip edge. The deep-unseen region (> 5 columns inside the strip) and three
   deep contrasts were added to the protocol before it was frozen and before
   any real training. No learned-model, threshold or training choice used
   those scenes. Better practice, adopted from Stage 7.3 on: smoke runs use
   dedicated seeds and never touch test data.
2. Nothing else deviates from `protocol.json`.

## Results

Test: 240 paired scenes × 4 shapes × 3 optical conditions (2,880 sequences,
34,560 frames), evaluated once. Learned rows average three training seeds per
scene. "Reference" rows are privileged (they know the renderer, optics and a
shape catalog). Full tables: `results/stage_7_2/20261128_perception_v1/REPORT.md`.

**Familiar shapes (square/triangle), conditions pooled**

| predictor | unseen Brier | unseen balanced Brier | unseen IoU | unseen recall | deep balanced Brier | unseen ECE |
|---|---:|---:|---:|---:|---:|---:|
| all-empty | 0.0450 | 0.5000 | 0.000 | 0.000 | 0.5000 | 0.0462 |
| coordinate prior | 0.0422 | 0.4387 | 0.000 | 0.000 | 0.4419 | 0.0022 |
| frame-only network | 0.0052 | 0.0252 | 0.924 | 0.925 | 0.0474 | 0.0006 |
| temporal network | 0.0037 | 0.0171 | 0.946 | 0.952 | 0.0291 | 0.0012 |
| reference, frame-only (privileged) | 0.0050 | 0.0243 | 0.926 | 0.927 | 0.0458 | 0.0008 |
| reference, temporal (privileged) | 0.0027 | 0.0132 | 0.959 | 0.959 | 0.0236 | 0.0007 |

**Held-out shapes (crescent/chevron; same scenes), conditions pooled**

| predictor | unseen Brier | unseen balanced Brier | unseen IoU | unseen precision | visible IoU | unseen ECE |
|---|---:|---:|---:|---:|---:|---:|
| all-empty | 0.0131 | 0.5000 | 0.000 | n/a | 0.000 | 0.0134 |
| optical intensity | 0.0146 | 0.4370 | 0.000 | n/a | 0.847 | 0.0349 |
| frame-only network | 0.0509 | 0.1402 | 0.108 | 0.135 | 0.477 | 0.0528 |
| temporal network | 0.0532 | 0.1269 | 0.125 | 0.140 | 0.567 | 0.0539 |
| reference, familiar catalog (privileged) | 0.0421 | 0.1265 | 0.157 | 0.176 | 0.331 | 0.0455 |
| reference, expanded catalog (privileged; knows the held-out templates) | 0.0020 | 0.0372 | 0.904 | 0.990 | 1.000 | 0.0021 |

**Prespecified contrasts** (first − second, scene-paired 95% interval, conditions pooled):

| | contrast | result |
|---|---|---|
| H1 | temporal − frame-only, unseen Brier | −0.0015 [−0.0023, −0.0009] |
| H1 | temporal − frame-only, unseen balanced Brier | −0.0081 [−0.0123, −0.0043] |
| H1 | temporal − frame-only, deep balanced Brier | −0.0183 [−0.0260, −0.0112] |
| H2 | temporal − coordinate prior, unseen balanced Brier | −0.4216 [−0.4288, −0.4136] |
| H2 | frame-only − coordinate prior, unseen balanced Brier | −0.4135 [−0.4224, −0.4038] |
| H2 | temporal − coordinate prior, deep balanced Brier | −0.4129 [−0.4256, −0.3982] |
| H3 | temporal, high − clean turbidity | **−0.0101 [−0.0153, −0.0055]** (high is *better*) |
| H3 | temporal, 26-px − 6-px occluder (different scenes) | +0.0365 [+0.0216, +0.0539] |
| H4 | temporal, held-out − familiar | +0.1086 [+0.1014, +0.1164] |
| H4 | temporal, held-out − familiar, deep region | +0.2151 [+0.2000, +0.2297] |
| H4 | held-out: agreement with familiar completion − with truth | +0.4908 [+0.4578, +0.5215] |
| H5 | temporal − privileged temporal reference, unseen balanced Brier | +0.0039 [+0.0020, +0.0059] |
| — | visible Brier, temporal − optical intensity (familiar) | −0.0020 [−0.0024, −0.0017] (all of it at high turbidity) |

All 18 contrasts, per condition, are in `REPORT.md`. They are not corrected
for multiplicity; most intervals are far from zero, so this matters little.
Every one of the three temporal seeds (0.0158–0.0184) beats every one of the
three frame-only seeds (0.0251–0.0253) on unseen balanced Brier, so H1 does not
rest on one lucky seed.

**Exploratory follow-ups (asked after seeing the results; not prespecified).**
`experiments/stage_7_2_exploratory.py` →
`results/stage_7_2/20261128_perception_v1_exploratory_v2/` (the `_exploratory`
folder without `_v2` is marked INVALID: an indexing bug in E2).

| | question | result |
|---|---|---|
| E1 | completely hidden frames, frame-only network (no memory): high − clean | −0.200 [−0.233, −0.168] (0.337 → 0.138; 44 scenes) |
| E1 | same, frame-only privileged reference | −0.211 [−0.245, −0.180] |
| E2 | held-out, clean water: visible IoU, frame-only − optical intensity | −0.478 [−0.495, −0.462] (0.52 vs 1.00; 236 scenes) |
| E2 | same, temporal − optical intensity | −0.391 [−0.404, −0.377] (0.61 vs 1.00) |
| E3 | 6-px occluder only: temporal − frame-only (familiar) | +0.0023 [+0.0013, +0.0039] (46 scenes) |

## Interpretation

**Verdicts.** H1 supported. H2 supported. H3 split: occlusion width
supported, turbidity *contradicted*. H4 supported. H5 descriptive: a small
positive gap to the simulator-informed reference.

1. **Learned perception reconstructs hidden familiar geometry well, and not
   by predicting background.** Both networks find ~92–95% of hidden object
   pixels with ~98% precision and are calibrated in the hidden region
   (ECE ≤ 0.0012), against balanced Brier ≈ 0.44 for the coordinate prior.
   Memory helps (H1), most in the deep region and with wide occluders. With a
   narrow strip, memory slightly hurts (E3, exploratory): there the current
   frame suffices and the recurrent state adds small errors.
2. **The learned models sit close to the privileged reference.** The frame-only
   network matches the frame-only reference (0.0252 vs 0.0243); the temporal
   network trails the temporal reference by 0.004 balanced Brier. The
   reference ignores pixel clipping and floors the noise SD, so this is a gap
   to a *simulator-informed* reference, not to the exact Bayes optimum.
3. **Turbidity helped, contrary to H3, because of how the simulator occludes.**
   The 7.1 renderer blurs the whole image and only then removes the strip, so
   a hidden object's light leaks into visible pixels next to the strip. E1
   shows this directly: on frames where the object is *entirely* hidden,
   memoryless predictors improve from 0.34 to 0.14 when turbidity rises.
   This is a property of the toy simulator (a physical occluder would block
   the light before it scatters), not evidence that turbidity aids perception.
   The deep region removes *direct* leakage from deep pixels, but not
   *indirect* leakage: light from the object's shallow part plus shape
   knowledge still locates the deep part. "Deep = pure imagination" is
   therefore weaker than the protocol claimed. Visible-pixel segmentation, the
   one thing high turbidity can only make harder, does get harder (the
   intensity baseline's visible IoU falls 1.00 → 0.82; the networks 1.00 → 0.99).
4. **Unfamiliar shapes are forced into familiar ones (H4).** On crescents and
   chevrons the hidden-region IoU collapses to ~0.13 and plain Brier becomes
   *worse than predicting nothing* (0.053 vs 0.013): imagination fills the
   strip with square/triangle parts. Hidden predictions agree with the best
   square/triangle completion (IoU 0.62) far more than with the truth (0.13).
   The temporal network behaves almost exactly like exact Bayesian inference
   restricted to the familiar catalog (balanced Brier 0.127 vs 0.127). The
   information to do better is in the data: the privileged reference that
   knows the held-out templates reaches 0.037.
5. **Forcing reaches the visible pixels too (E2, exploratory, the strongest
   new finding).** In clean water, where a crescent is plainly visible, the
   networks label it with IoU 0.52–0.61 while a shape-agnostic intensity
   threshold gets 1.00. Trained on two shapes, the networks learned "where is
   the square or triangle", not generic segmentation; held-out calibration
   is correspondingly poor (ECE ≈ 0.053).

**Consequences recorded before the later stages' results exist.**
- 7.4's turbidity contrast (H4) will probably also show high ≥ clean for the
  same leakage reason; a "degradation hurts" reading would need occluder width.
- 7.5 names high turbidity as its "ambiguous observations" source. Here high
  turbidity is *less* ambiguous. 7.5's genuine ambiguity analysis should
  therefore use the 26-px occluder scenes (scene index mod 3 = 2), reported
  as a post-hoc breakdown.
- 7.6's frozen novelty scores compare the frame-only network's visible
  perception with the best familiar explanation. Because that perception
  already reshapes crescents toward squares (E2), those scores will likely
  *understate* novelty. An intensity-based misfit may be run afterwards as an
  explicitly exploratory comparison; the frozen protocol is not amended.

## Limitations

- Simplified 2-D, unitless optical toy with a supplied validity mask; blur
  before masking leaks hidden light (see 3).
- Two familiar shapes make the learned shape prior close to two templates.
- Crescent/chevron were visible in 7.1 QA images, so held-out results are
  exploratory; Stage 7.6 has frozen confirmatory shapes.
- Three training seeds; MPS training is not bit-reproducible across machines
  (inference replay from the saved checkpoints is exact on this machine).
- Width comparisons use different scene subsets (only scenes where the object
  enters the strip have defined scores).

## Completion status

| | |
|---|---|
| Implemented | yes |
| Tested | 13 unit tests (all 45 repository tests passed before the run) |
| Executed | yes, once, frozen protocol, 240 test scenes |
| Verified | `--verify`: 25 artifacts, data regenerated exactly, summary rebuilt from raw metrics, checkpoint replay difference 0.0, 792 protected files unchanged (`verify.log`) |
| Scientifically supported | H1, H2, H3 (occlusion), H4 |
| Scientifically unsupported | H3 (turbidity) — contradicted, explained by simulator leakage (E1, exploratory) |
| Blocked | none |
