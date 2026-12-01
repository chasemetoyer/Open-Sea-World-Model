# Stage 7.6 protocol — unfamiliar underwater object discovery

Frozen as `protocol.json` before any Stage 7.3–7.6 test result existed (at
the same time as the 7.4 and 7.5 protocols). No model is trained or selected
in this stage. The evaluation runs once, after Stage 7.5 is closed. Smoke runs
use seeds 799760/799761 only.

## Research question

Can a generative perception system reconstruct objects outside its learned
distribution, without simply forcing unfamiliar observations into familiar
categories? If it fails, which mechanism is responsible?

## Test families (all paired by scene: one nuisance draw rendered per family)

Exploratory, seed 760300, 96 scenes (crescent/chevron were already seen in 7.1 QA images):

| Family | Shapes | Size | Motion |
|---|---|---|---|
| familiar | square, triangle | 15 | cardinal (speeds 1–3) |
| scale_10 | square, triangle | 10 | cardinal |
| scale_20 | square, triangle | 20 | cardinal |
| geometry | crescent, chevron | 15 | cardinal |
| motion | square, triangle | 15 | diagonal (speeds 1–2) |
| combined | crescent, chevron | 15 | diagonal |

Confirmatory, seed 760400, 96 scenes: familiar pair + two of the eight frozen procedural
polygons (seed 760900; hashes frozen in the Stage 7.2 protocol; never rendered
for viewing or used in any design decision before this stage), size 15,
cardinal motion. Conditions: the three exact 7.1 optical conditions.

## What is evaluated (frozen checkpoints only)

- Stage 7.2 perception (frame-only, temporal): unseen and deep-unseen
  reconstruction; familiar-completion agreement vs truth agreement.
- Stage 7.3 generators: CVAE discovery (best-of-K IoU, coverage) and forcing
  (fraction of samples that look like a placed square/triangle, IoU ≥ 0.9,
  versus fraction that match the truth); structured catalog support (zero for
  every shifted shape/size by construction).
- Stage 7.4 forecasters and trajectory CVAE under unfamiliar motion.
- Evidence-versus-prior conflict (non-privileged): misfit between the 7.2
  frame-only perception of visible pixels and the best familiar explanation
  (per frame placement; and best whole familiar trajectory under the 7.5
  learned likelihood). Used as a novelty score: AUROC familiar vs each family,
  and risk–coverage curves for abstention.
- Privileged references: familiar-catalog reference (misspecified on shifts)
  and a family-aware oracle that knows the true family's templates, size and
  motion. Labelled privileged; they bound what the evidence allows.

## Pre-registered confirmatory hypotheses (frozen polygons)

- C1: temporal unseen balanced Brier is worse on polygons than on familiar
  shapes in the same scenes.
- C2: CVAE samples on polygons look familiar (likeness ≥ 0.9) more often than
  they match the truth (IoU ≥ 0.9) — the forcing signature.
- C3: the trajectory-misfit novelty score separates polygons from familiar
  shapes (AUROC > 0.5, scene-bootstrap interval excluding 0.5).
