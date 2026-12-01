# Stage 7.6 — unfamiliar underwater object discovery

Frozen plan: [`PROTOCOL.md`](PROTOCOL.md) / `protocol.json` (sha256
`41719e7783f77b28352c63538507f00c7f5b670765556ab3a6c7487e3864a4cc`).
Executed evidence: `results/stage_7_6/20261128_discovery_v1/`.

## What was built

| File | Role |
|---|---|
| `src/underwater_discovery.py` | paired shifted families (size, geometry, motion, combined, frozen polygons), familiar-likeness, evidence misfit, AUROC |
| `experiments/stage_7_6.py` | evaluation of frozen 7.2–7.4 checkpoints, privileged family-aware oracles, novelty/abstention, confirmatory tests, report, `--verify` |
| `tests/test_stage_7_6.py` | 4 tests (pairing across families, frozen polygons, forcing/misfit measures, AUROC) |

## Reproduce

```sh
.venv/bin/python experiments/stage_7_6.py --snapshot-protected      # only once
.venv/bin/python experiments/stage_7_6.py --output results/stage_7_6/<new folder>
.venv/bin/python experiments/stage_7_6.py --verify results/stage_7_6/20261128_discovery_v1
```

## Deviations and disclosures

1. Fixed before the run after an independent code review: the confirmatory
   C3 interval now uses the protocol's 2,000 bootstrap resamples (the code had
   silently used 1,000).
2. Unit tests render one confirmatory polygon scene for geometry checks
   (pixel counts only; no model outputs; never viewed).
3. `--verify` here checks artifact/source/checkpoint hashes and rebuilds every
   summary number from the raw arrays; it does not replay scenes.

## Results

96 exploratory scenes × 6 families × 2 shapes × 3 conditions, and 96
confirmatory scenes (familiar pair + 2 frozen polygons), evaluated once with
frozen 7.2–7.4 checkpoints. Learned rows average three seeds; "oracle" =
PRIVILEGED family-aware simulator reference. Full tables:
`results/stage_7_6/20261128_discovery_v1/REPORT.md`.

**Hidden-region reconstruction and imagination (conditions pooled)**

| family | temporal unseen bal. Brier | temporal unseen IoU | completion agreement / truth agreement | CVAE coverage | structured catalog bal. Brier | familiar-catalog reference | family oracle |
|---|---:|---:|---|---:|---:|---:|---:|
| familiar | 0.018 | 0.945 | 0.99 / 0.99 | 0.909 | 0.016 | 0.012 | 0.012 |
| scale 10 px | 0.064 | 0.380 | 0.81 / 0.41 | 0.004 | 0.126 | 0.072 | 0.042 |
| scale 20 px | 0.339 | 0.312 | 0.69 / 0.32 | 0.030 | 0.368 | 0.339 | 0.002 |
| geometry (crescent/chevron) | 0.136 | 0.134 | 0.64 / 0.14 | 0.000 | 0.180 | 0.131 | 0.046 |
| motion (diagonal) | 0.022 | 0.934 | 0.99 / 0.99 | 0.893 | 0.030 | 0.205 | 0.014 |
| combined | 0.143 | 0.133 | 0.63 / 0.14 | 0.000 | 0.204 | 0.233 | 0.046 |
| **confirmatory: frozen polygons** | 0.091 | 0.225 | 0.68 / 0.25 | 0.000 | 0.151 | 0.072 | 0.029 |

**Forecasting (future balanced Brier, prefixes 4 and 8)**: temporal forecaster
familiar 0.033 → motion 0.125, combined 0.168, polygons 0.057; trajectory-CVAE
coverage 0.56 familiar → 0.00 for every shifted family; structured rollout
0.012 → 0.16–0.25; family oracle 0.001–0.032.

**Novelty detection (AUROC, family vs familiar sequences)**

| family | static misfit | trajectory misfit | CVAE diversity | temporal entropy |
|---|---:|---:|---:|---:|
| scale 10 | 0.987 | 0.994 | 0.677 | 0.619 |
| scale 20 | 0.978 | 0.990 | 0.617 | 0.515 |
| geometry | 0.992 | 0.997 | 0.795 | 0.715 |
| motion | 0.497 | 0.995 | 0.516 | 0.508 |
| combined | 0.993 | 0.999 | 0.792 | 0.722 |
| frozen polygons | 0.994 | 0.996 [0.991, 1.000] | 0.700 | 0.625 |

**Abstention** (familiar + shifted sequences pooled; temporal unseen balanced
Brier of the kept sequences when the most novel are set aside by trajectory
misfit): polygons 0.048 at full coverage → 0.039 keeping 75% → 0.015 keeping
50%; geometry 0.072 → 0.017; scale 20 0.186 → 0.044.

**Confirmatory tests (frozen polygons)**

| test | result | verdict |
|---|---|---|
| C1 temporal unseen balanced Brier, polygons − familiar | +0.0734 [+0.0606, +0.0892] | supported |
| C2 CVAE familiar-like rate − truth-match rate on polygons | +0.0070 [−0.0059, +0.0213] | not supported |
| C3 trajectory-misfit AUROC polygons vs familiar | 0.996 [0.991, 1.000] | supported |

**Exploratory, announced in advance** (`results/stage_7_6/20261128_discovery_v1_exploratory/`):
an intensity-threshold version of the static misfit (no learned shape
knowledge) gives AUROC 0.972 / 0.934 / 0.989 / 0.500 / 0.990 / 0.994 for scale
10 / scale 20 / geometry / motion / combined / polygons — equal to or lower
than the frozen learned-perception score. The prediction recorded in the 7.2
README that the frozen score would *understate* novelty was wrong.

## Interpretation

**Verdicts.** C1 supported, C2 not supported, C3 supported. Answer to the
research question: **no** — none of the learned systems reconstructs objects
outside its learned distribution (CVAE coverage 0 for crescent/chevron and
polygons, ≤ 3% for size shifts; the only partial success is a pure size
change, where 19–32% of CVAE samples match the whole object), but the system
can reliably *detect* that an object is unfamiliar.

1. **The evidence is sufficient; the hypothesis space is not.** A privileged
   oracle that knows the true family reconstructs every shift well (0.002–0.046
   balanced Brier), so the failure is not missing information. Catalog-based
   models (structured catalog, familiar reference, 7.5's belief machinery)
   have zero support for unfamiliar shapes, sizes or motions and cannot
   generate the truth — the same "cannot generate" failure as in 7.5.
2. **Pixel-level learned models distort rather than reshape whole objects.**
   In the hidden region their completions follow the best square/triangle
   completion far more than the truth (agreement 0.64–0.81 vs 0.14–0.41) —
   prior suppression of unfamiliar geometry. But the confirmatory forcing test
   C2 is null: only 2.7% of CVAE samples on polygons are whole familiar-looking
   objects (and 1.9% match the truth); most are hybrids (valid rate 0.49).
   Forcing is local (hidden parts completed as familiar parts), not global.
3. **Size is imposed.** 20-px squares are under-completed (recall 0.31; balanced
   Brier 0.34, the worst family) and 10-px squares over-completed (IoU 0.38):
   the learned completion assumes the familiar 15-px extent.
4. **Static perception generalizes across motion; prediction does not.**
   Under diagonal motion, hidden reconstruction is unchanged (0.022 vs 0.018,
   paired difference +0.003 [−0.011, +0.015]) — the pixel model never assumed a
   motion law — while a Bayesian reference with familiar motion fails badly
   (0.205). But forecasting collapses (future balanced Brier 0.033 → 0.125) and
   no learned generator covers an unfamiliar future.
5. **Knowing that it does not know.** The models' own uncertainty is a poor
   novelty signal (entropy/diversity AUROC 0.51–0.80): they are not
   appropriately uncertain about unfamiliar objects. An explicit
   evidence-versus-familiar-explanation misfit is a near-perfect detector
   (0.93–1.00), including unfamiliar motion through the whole-trajectory
   misfit (0.995). Abstaining on high-misfit objects reliably rejects the
   unfamiliar ones (with AUROC ≈ 1, keeping the least-novel half of a 50/50
   pool is essentially keeping the familiar half): rejection, not better
   handling. This is detection, not discovery: the system can flag the unknown
   but cannot yet imagine it.

## Limitations

Novelty here is defined relative to two training shapes, one size and one
motion family, so large shifts are easy to detect; subtler shifts were not
tested. Oracles are privileged. The trajectory misfit uses the supplied
familiar motion catalog. Turbidity again slightly helps (leakage).

## Completion status

| | |
|---|---|
| Implemented | yes |
| Tested | 4 unit tests (66 repository tests passed before the run) |
| Executed | yes, once, frozen protocol (96 exploratory + 96 confirmatory scenes) |
| Verified | `--verify`: 9 artifacts, summary rebuilt from raw arrays, 1,104 protected files unchanged (`verify.log`) |
| Scientifically supported | C1, C3; novelty detection and abstention (exploratory families) |
| Scientifically unsupported | C2; open-world reconstruction/discovery by any learned system (partial exception: pure size change) |
| Blocked | none |
