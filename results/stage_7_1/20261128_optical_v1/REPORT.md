# Stage 7.1 executed simulator validation

Generated 64 unique latent episodes, 192 sensor sequences, and 2304 RGB frames. Each sequence has 12 frames at 64×64. All three optical conditions share each episode's trajectory, appearance, occlusion, and base noise draws.

| Test split | Clean visible RGB MSE | Low | High |
|---|---:|---:|---:|
| familiar_test | 0.00000000 | 0.00282536 | 0.01520015 |
| heldout_test | 0.00000000 | 0.00194884 | 0.00944364 |

Scores average episodes and use visible RGB pixels only. Object-only scores, object visibility, transmission and defined episode counts are in `summary.json`; raw per-episode scores are in `episode_metrics.json`. These are descriptive simulator diagnostics, not recognition or imagination performance.

Verified 257 pre-existing files unchanged by SHA256. No checkpoints loaded or trained. Familiar shapes: square, triangle. New held-out shapes: crescent, chevron. Ring/cross from Stage 6.7 are not treated as fresh holdouts.

Sensor archives contain only `frames`, `masks`, and `times`. Ground truth, shape labels, positions, velocities, depths, and unoccluded RGB are in `evaluator_only/`. Held-out test data must not be used for model fitting, threshold selection or architecture selection. Inspection here is simulator QA; future confirmatory shape families must be newly frozen.

This is a single-object, 2D, unitless toy: supplied cardinal motion, exponential RGB attenuation and additive water-color veiling, global Gaussian blur as a scattering proxy, Gaussian sensor noise and an explicit moving missing-data strip. The mask is supplied by the simulator, not inferred from imagery. No calibrated radiometry, 3D transport, fluid dynamics, biological realism, sonar, model adaptation, or open-world discovery has been demonstrated.

See `research/stage_7_1/README.md` for interface boundaries and reproduction commands.
