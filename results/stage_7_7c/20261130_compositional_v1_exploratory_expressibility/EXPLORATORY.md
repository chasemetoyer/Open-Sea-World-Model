# Stage 7.7C exploratory (post hoc): does the library win where it can express the shape?

Not prespecified. Strip plain Brier differences (negative = library better).

| family | mean expressibility (best IoU) | library − broad network | library − smooth |
|---|---:|---|---|
| scale_10 | 0.929 | -0.00032 [-0.00066, -0.00003] | -0.00062 [-0.00105, -0.00031] |
| scale_20 | 0.929 | -0.00369 [-0.00498, -0.00251] | -0.00502 [-0.00645, -0.00373] |
| familiar | 0.916 | -0.00038 [-0.00106, +0.00027] | -0.00295 [-0.00379, -0.00215] |
| motion | 0.916 | -0.00096 [-0.00169, -0.00029] | -0.00304 [-0.00411, -0.00212] |
| polygons | 0.854 | +0.00003 [-0.00020, +0.00026] | -0.00019 [-0.00047, +0.00005] |
| geometry | 0.607 | +0.00071 [+0.00040, +0.00104] | +0.00146 [+0.00106, +0.00187] |
| combined | 0.607 | +0.00065 [+0.00028, +0.00106] | +0.00142 [+0.00095, +0.00191] |

## Held-out compositions, per scene

- Spearman correlation of the scene's mean expressibility with library − broad network: +0.012 (168 scenes)
- scenes at or below the median expressibility (0.826): -0.00005 [-0.00069, +0.00056]
- scenes above it: -0.00005 [-0.00066, +0.00050]
