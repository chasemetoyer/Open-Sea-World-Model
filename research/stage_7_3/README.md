# Stage 7.3 — generative underwater imagination

Frozen plan: [`PROTOCOL.md`](PROTOCOL.md) / `protocol.json` (sha256
`4be46b9f3e86fe90bf24364687fd92d35cc4afe3b2ccd88b32b56781131354f1`).
Executed evidence: `results/stage_7_3/20261128_imagination_v1/`.

## What was built

| File | Role |
|---|---|
| `src/underwater_generative.py` | `ImaginationCVAE`, structured catalog net, catalog indexing, privileged posterior sampling, validity checker, sample-set metrics, shuffle ablation |
| `experiments/stage_7_3.py` | train (`--train-only`), snapshot, single test evaluation (`--resume`), statistics, figures, report, `--verify` |
| `tests/test_stage_7_3.py` | 8 tests (catalog alignment, validity, hand-checked metrics, shuffle keeps marginals, CVAE causality, reference sampling) |

## Reproduce

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python experiments/stage_7_3.py --output results/stage_7_3/<folder> --train-only
.venv/bin/python experiments/stage_7_3.py --snapshot-protected      # only once, already taken for the reviewed run
.venv/bin/python experiments/stage_7_3.py --output results/stage_7_3/<folder> --resume
.venv/bin/python experiments/stage_7_3.py --verify results/stage_7_3/20261128_imagination_v1
```

## Deviations and disclosures

1. Test seed 730310 instead of the planned 730300: an early smoke run had
   evaluated the first 3 scenes of 730300 (see `PROTOCOL.md`).
2. Training ran with `--train-only` while Stage 7.2 was still evaluating,
   with this protocol already frozen, so 7.3's training could not be
   influenced by 7.2's test results. Between training and evaluation the
   runner changed only in its protected-file skip list and run modes.
3. The factorized generator's exact-mask log-probability uses pixel
   probabilities clipped to [1e-6, 1 − 1e-6] (at most 13.8 nats per pixel),
   although the protocol says "exact". It is therefore a slightly
   optimistic value. (Found by the later code review; fixed in 7.4.)

## Results

Test: 180 paired scenes × 4 shapes × 3 conditions, K = 32 samples per frame,
evaluated once. Means over frames with hidden object pixels, then scenes;
learned rows average three seeds per scene. Full tables:
`results/stage_7_3/20261128_imagination_v1/REPORT.md`.

**Familiar shapes, conditions pooled (energy score and nearest error: lower is better)**

| generator | marginal Brier | energy score | coverage (IoU ≥ 0.9) | nearest error | diversity hidden / visible | valid samples | log p(exact true mask) |
|---|---:|---:|---:|---:|---:|---:|---:|
| single reconstruction (7.2 temporal) | 0.0069 | 0.0318 | 0.897 | 0.0069 | 0.0000 / 0.0000 | 0.879 | — |
| factorized (independent pixels) | 0.0056 | 0.0212 | 0.902 | 0.0084 | 0.0093 / 0.0002 | 0.629 | −29.4 (clipped) |
| CVAE | 0.0070 | 0.0317 | 0.901 | 0.0069 | 0.0001 / 0.0000 | 0.867 | ≥ −29.2 (IWAE bound) |
| CVAE shuffled | 0.0070 | 0.0317 | 0.901 | 0.0069 | 0.0001 / 0.0000 | 0.867 | — |
| structured catalog | 0.0053 | 0.0144 | 0.951 | 0.0029 | 0.0078 / 0.0002 | 1.000 | −0.48 |
| structured shuffled | 0.0053 | 0.0152 | 0.924 | 0.0080 | 0.0078 / 0.0002 | 0.846 | — |
| reference, familiar (privileged) | 0.0030 | 0.0067 | 0.973 | 0.0014 | 0.0057 / 0.0000 | 1.000 | −0.21 |

**Held-out shapes (crescent/chevron)**: no learned generator ever produced a
sample matching the truth (coverage 0.000 for all); best-of-32 hidden IoU
0.14 (CVAE), 0.15 (factorized), 0.20 (structured; it cannot represent the
shapes at all — zero support in 100% of frames). Only the privileged
reference that knows the held-out templates covers the truth (0.917).
Sample-frequency calibration (ECE) on hidden pixels: familiar 0.002–0.007
for learned generators; held-out 0.046–0.057.

**Prespecified contrasts** (scene-paired 95% intervals, conditions pooled):

| | contrast (first − second, familiar unless noted) | result | reading |
|---|---|---|---|
| H1 | CVAE − factorized, coverage | −0.0009 [−0.0041, +0.0025] | null |
| H1 | CVAE − factorized, energy score | +0.0106 [+0.0073, +0.0142] | **opposite** (CVAE worse) |
| H1 | CVAE − factorized, valid rate | +0.238 [+0.227, +0.249] | as predicted |
| H1 | CVAE − factorized, nearest error | −0.0015 [−0.0025, −0.0006] | as predicted |
| H2 | CVAE shuffled − CVAE, marginal Brier | +0.0000 (exact) | built-in check holds |
| H2 | CVAE shuffled − CVAE, coverage / energy / valid | −0.0003 / −0.0000 / −0.0003 | nothing to destroy |
| H2 | structured shuffled − structured, coverage | −0.0272 [−0.0380, −0.0173] | as predicted |
| H3 | CVAE − single reconstruction, energy score | −0.0001 [−0.0008, +0.0006] | null |
| H3 | same, deep region | +0.0016 [+0.0001, +0.0031] | CVAE slightly worse |
| H3 | CVAE hidden − visible diversity | +0.0001 [+0.0001, +0.0001] | tiny |
| H4 | structured − CVAE, coverage | +0.050 [+0.036, +0.066] | structured better |
| H4 | structured − CVAE, energy score | −0.017 [−0.021, −0.014] | structured better |
| H4 | structured − CVAE, held-out best IoU | +0.063 [+0.056, +0.069] | descriptive |
| H4 | CVAE held-out − familiar, best IoU | −0.806 [−0.827, −0.782] | collapse on unfamiliar |
| H5 | CVAE − reference, energy / coverage | +0.025 / −0.072 | gap to privileged reference |

## Interpretation

**Verdicts.** H1 unsupported as stated (mixed: validity and nearest error as
predicted, coverage null, energy score opposite). H2 unsupported for the CVAE
(nothing to test: it has no diversity) and supported for the structured
model. H3 unsupported (the CVAE shows no useful diversity). H4 supported on
familiar shapes; on held-out shapes neither represents the truth. H5 descriptive.

1. **The pre-registered CVAE collapsed into a deterministic predictor.** Its
   validation KL fell to ~0.0007 nats per frame for every seed; on test
   frames its 32 samples are essentially identical (diversity 0.0001) and it
   matches the single reconstruction on every metric. The decoder, which has
   the current frame's skip features and the recurrent memory, can predict
   without the latent code. This is a negative result about this standard
   design, not proof that learned generators cannot represent shape
   uncertainty. It was not "fixed" after the fact (no free bits added); a
   collapse-resistant design would need its own protocol and test set.
2. **There is real but limited ambiguity, and only the structured model
   captured it.** For familiar shapes, temporal evidence usually fixes the
   hidden geometry (e.g. `samples_scene1_square.png`: a mostly hidden square
   that every method, including the references, reconstructs identically).
   The ambiguity that remains is coherent ("which placement / which shape"),
   and the structured catalog model represents it: best learned energy score
   and coverage, valid samples by construction, and on average −0.48 nats of
   log-probability on the exact true mask, against about −29 for pixel-wise
   models. Shuffling its samples destroys part of that benefit (coverage
   −0.027, validity 1.0 → 0.85), so its joint structure matters.
3. **Diversity is not the same as useful uncertainty — in both directions.**
   Independent pixel sampling scores a better energy score than the collapsed
   CVAE because hedging is rewarded by a proper score, but its "diversity" is
   speckle: only 63% of its samples are single coherent objects, and it gives
   the true mask ~e^−29 probability. The collapsed CVAE has clean, valid
   samples with no uncertainty at all. The structured model is the only one
   whose diversity is both coherent and well scored.
4. **No learned generator imagines unfamiliar objects.** On crescents and
   chevrons the best of 32 samples overlaps the hidden truth with IoU
   0.14–0.20 and never covers it; the structured model cannot even represent
   them. The privileged reference shows the evidence would allow it (0.92
   coverage) if the right shapes were in the hypothesis space.

**Consequences recorded before later results exist.** 7.4's trajectory CVAE
uses the same design and may collapse the same way (its training logs did not
record KL). 7.5 uses the structured model as its proposal; its good familiar
calibration makes regeneration feasible there, but on unfamiliar objects
(7.6) its proposals have zero support by construction.

## Limitations

Two familiar shapes; the structured model's renderer and catalog are supplied;
three seeds; the energy score is weakly sensitive to dependence (coverage,
nearest error and validity carry most of the joint-structure evidence);
held-out shapes are exploratory here (7.6 has frozen confirmatory shapes).

## Completion status

| | |
|---|---|
| Implemented | yes |
| Tested | 8 unit tests (66 repository tests passed before the run) |
| Executed | yes, once, frozen protocol, 180 test scenes |
| Verified | `--verify`: 21 artifacts, data regenerated exactly, summary rebuilt, scene-0 replay difference 0.0 (all 20 generator instances, sampling included), 883 protected files unchanged (`verify.log`) |
| Scientifically supported | H2 (structured model), H4 (familiar) |
| Scientifically unsupported | H1 (mixed), H2 (CVAE: untestable after collapse), H3 |
| Blocked | none |
