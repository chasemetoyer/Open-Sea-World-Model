# Stage 7.1-v2 exploratory follow-up (post hoc, not prespecified)

E1: is the high - clean cost (v2 renderer) concentrated in low-contrast scenes? Contrast = largest channel difference between object and background radiance at high turbidity (from the scene's colour and depth).

Contrast over all test scenes: min 0.124, 10% 0.227, median 0.383, max 0.656.

| predictor, metric | scenes with cost > 1e-6 | median contrast (costly / other) | share of total cost in lowest-contrast 10% | mean cost (lowest 10% / rest) | Spearman(cost, contrast) |
|---|---:|---|---:|---|---:|
| reference_temporal_unseen_brier | 34 / 720 | 0.291 / 0.386 | 0.08 | +0.00008 / +0.00010 | -0.06 |
| reference_temporal_unseen_balanced_brier | 44 / 503 | 0.307 / 0.394 | 0.08 | +0.00040 / +0.00054 | -0.06 |
| reference_frame_unseen_brier | 62 / 720 | 0.296 / 0.389 | 0.41 | +0.00006 / +0.00001 | -0.14 |
| reference_frame_unseen_balanced_brier | 83 / 503 | 0.314 / 0.397 | 0.34 | +0.00016 / +0.00003 | -0.14 |
| v2_temporal_unseen_brier | 306 / 720 | 0.363 / 0.398 | 0.25 | +0.00053 / +0.00018 | -0.18 |
| v2_temporal_unseen_balanced_brier | 316 / 503 | 0.370 / 0.403 | 0.23 | +0.00302 / +0.00112 | -0.14 |
| v2_frame_only_unseen_brier | 244 / 720 | 0.362 / 0.394 | 0.33 | +0.00025 / +0.00006 | -0.20 |
| v2_frame_only_unseen_balanced_brier | 292 / 503 | 0.376 / 0.403 | 0.22 | +0.00129 / +0.00051 | -0.11 |
