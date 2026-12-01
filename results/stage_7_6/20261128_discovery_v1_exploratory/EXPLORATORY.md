# Stage 7.6 exploratory: intensity-based novelty score

Same misfit as the frozen `static_misfit`, but the visible perception is the shape-agnostic
optical-intensity threshold of Stage 7.2 instead of the learned frame-only network.

| split | family | AUROC vs familiar [scene-bootstrap 95%] | mean misfit familiar / family |
|---|---|---|---|
| exploratory | scale_10 | 0.972 [0.957, 0.984] | 0.108 / 1.024 |
| exploratory | scale_20 | 0.934 [0.909, 0.956] | 0.108 / 0.335 |
| exploratory | geometry | 0.989 [0.980, 0.996] | 0.108 / 2.437 |
| exploratory | motion | 0.500 [0.497, 0.504] | 0.108 / 0.093 |
| exploratory | combined | 0.990 [0.981, 0.998] | 0.108 / 2.492 |
| confirmatory | polygons | 0.994 [0.989, 0.999] | 0.054 / 1.069 |
