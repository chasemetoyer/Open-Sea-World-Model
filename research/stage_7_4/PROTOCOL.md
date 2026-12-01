# Stage 7.4 protocol — predictive underwater imagination

Frozen as `protocol.json` (written by `experiments/stage_7_4.py --write-protocol`)
before any Stage 7.3 or 7.4 test result existed. Training uses only the shared
familiar training/validation data (`--train-only`); the protected-file
snapshot and the single test evaluation happen after Stage 7.3 is closed.

## Research question

Can internally imagined underwater objects support accurate predictions of
future latent states and future sensory observations — and is that ability
learned, or supplied by hard-coded simulator dynamics?

## Data

Training/validation: the shared familiar sets (seeds 720100 / 720200). Test:
seed 740300, 150 paired scenes (50 per occluder width), each rendered with
square, triangle, crescent, chevron and the three 7.1 optical conditions.
A forecast is made after observing frames 0..t with t + 1 ∈ {2, 4, 6, 8}
(prefixes) and targets frames t+1..t+4 (horizons 1–4). Nothing after frame t
is ever an input. Smoke runs use seed 799740 only.

## Predictors

| Name | Kind | Dynamics |
|---|---|---|
| persistence | Stage 7.2 temporal occupancy at t, held fixed | none |
| frame_only_forecaster | `PerceptionNet(temporal=False, 16 outputs)`: future occupancy + RGB from frame t only | learned |
| temporal_forecaster | same network, memory carried (frames 0..t) — non-generative temporal inference | learned |
| frame_only_independent / temporal_independent | K samples drawn independently per pixel and per horizon from those marginals | learned |
| static_imagination | Stage 7.3 CVAE samples at t, held fixed | none |
| trajectory_cvae | `ImaginationCVAE(outputs=5)`: one latent z → current + 4 future masks jointly | learned |
| trajectory_cvae_time_shuffled | dependency ablation: each horizon's samples permuted independently (per-horizon sets unchanged, temporal pairing destroyed) | learned |
| structured_rollout | Stage 7.3 structured catalog states at t, rolled forward by the supplied 7.1 transition | supplied (hard-coded) |
| reference_familiar / reference_expanded | PRIVILEGED exact trajectory posterior, rolled forward | supplied |

New models: forecasters (seeds 74011–3 frame-only, 74021–3 temporal) and
trajectory CVAE (74031–3); AdamW, lr 2e-3 cosine, weight decay 1e-4, batch 16,
10 epochs (Stage 7.2 validation curves plateau by ~10), gradient clip 1.0.
Forecaster loss: mean BCE on available future occupancy + MSE of RGB on future
pixels that will be valid; selection by validation future-occupancy Brier.
Trajectory CVAE: per-pixel negative ELBO over available frames, β 0 → 1 over 2
epochs; selection by validation negative ELBO. Same CVAE design as Stage 7.3
(no free bits), so the two stages stay comparable.

## Metrics

- Marginal: future occupancy Brier, balanced Brier and IoU per horizon/prefix.
- Joint (K = 32 sampled trajectories): energy score over the stacked future
  masks; nearest-trajectory error; best mean IoU; true-trajectory coverage
  (some sample with IoU ≥ 0.9 at every horizon); trajectory consistency (all
  masks structurally valid and consecutive masks translates of each other,
  IoU ≥ 0.9 after the best ≤ 4-px shift); validity.
- Trajectory likelihood of the true future: exact for catalog rollouts and
  independent Bernoulli forecasts (zero support → −∞, reported as a rate);
  IWAE lower bound for the trajectory CVAE.
- Sensory: RGB MSE of predicted future frames on pixels that will be valid,
  and on the object region (where the object is at t+h or was at t), versus
  persistence (last frame) and a background-only prediction.
- Breakdowns by optical condition, prefix and horizon; familiar vs held-out.

## Hypotheses (17 prespecified contrasts in `protocol.json`)

- **H1** temporal evidence improves forecasting: temporal forecaster beats the
  frame-only forecaster and persistence on future Brier.
- **H2** joint imagination beats independent prediction: the trajectory CVAE
  beats independent per-pixel samples on coverage, energy score and
  consistency; time-shuffling its samples lowers consistency/coverage while
  keeping per-horizon sample sets; static imagination is worse than moving
  imagination.
- **H3** learned vs supplied dynamics: trajectory CVAE vs structured rollout,
  and structured rollout vs the privileged reference.
- **H4** degradation: high vs clean turbidity for the trajectory CVAE and the
  temporal forecaster.
- **H5** sensory forecasts beat persistence on the object region.

Examples (fixed rule): familiar sequences, high turbidity, prefix 4, scenes
0–29, first trajectory-CVAE seed — the lowest-, median- and highest-error
imagined trajectories, so both successes and failures are shown.

## Caveats stated in advance

Held-out shapes are exploratory here (main analysis in 7.6). The structured
rollout and the references use the true simulator transition; their
accuracy is not evidence of learned physics.
