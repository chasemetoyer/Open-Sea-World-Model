# Stage 7.7B exploratory 2 (post hoc): strip ratios per family group

Same definitions as the frozen runner, computed per prespecified family group from `raw_metrics.npz`. Not prespecified.

| group | removed_strip_hybrid | removed_strip_near | removed_strip_smooth | removed_strip_convex | added_strip_near | added_strip_smooth | added_strip_convex |
|---|---|---|---|---|---|---|---|
| unfamiliar_pooled | 0.292 [0.239, 0.352] | 0.450 [0.384, 0.515] | 0.545 [0.487, 0.601] | 0.478 [0.413, 0.539] | 0.158 [0.115, 0.197] | 0.252 [0.213, 0.290] | 0.185 [0.142, 0.224] |
| shape_unfamiliar | 0.346 [0.292, 0.403] | 0.734 [0.705, 0.762] | 0.764 [0.732, 0.794] | 0.737 [0.709, 0.765] | 0.388 [0.346, 0.427] | 0.417 [0.374, 0.459] | 0.391 [0.350, 0.430] |
| size_or_motion | 0.200 [0.141, 0.264] | -0.038 [-0.147, 0.069] | 0.169 [0.074, 0.258] | 0.031 [-0.075, 0.136] | -0.237 [-0.315, -0.168] | -0.031 [-0.092, 0.024] | -0.168 [-0.244, -0.100] |

## Far region's share of the summed squared-error difference on the strip

Numerator: the difference (near minus prior) summed over the far region (hidden background outside the dilated box); denominator: the same difference summed over the whole strip.

| group | near − smooth | near − convex |
|---|---|---|
| unfamiliar_pooled | 0.033 [-0.062, 0.100] | 0.088 [0.004, 0.153] |
| shape_unfamiliar | 0.279 [0.235, 0.325] | 1.120 [0.905, 1.450] |
| size_or_motion | -0.028 [-0.151, 0.052] | 0.004 [-0.097, 0.071] |
