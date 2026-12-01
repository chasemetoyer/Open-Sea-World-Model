# Stage 7.7A exploratory (post hoc): ratio estimands by water condition

Same definitions as the frozen runner, computed separately per condition from `raw_metrics.npz`. Not prespecified.

| estimand | clean | low | high |
|---|---|---|---|
| share_memory | 0.447 [0.397, 0.502] | 0.447 [0.397, 0.502] | 0.454 [0.403, 0.507] |
| share_predictive | 0.236 [0.200, 0.274] | 0.236 [0.200, 0.274] | 0.236 [0.200, 0.274] |
| share_never_seen | 0.317 [0.266, 0.366] | 0.316 [0.266, 0.365] | 0.310 [0.260, 0.359] |
| removed_memory_mem_est | 0.945 [0.924, 0.965] | 0.946 [0.924, 0.965] | 0.511 [0.444, 0.573] |
| removed_memory_mem_oracle_motion | 1.001 [1.001, 1.002] | 1.001 [1.001, 1.002] | 0.785 [0.742, 0.820] |
| removed_memory_mem_perfect | 1.001 [1.001, 1.002] | 1.001 [1.001, 1.002] | 1.002 [1.001, 1.003] |
| removed_hidden_hybrid | 0.425 [0.375, 0.480] | 0.425 [0.375, 0.480] | 0.234 [0.188, 0.286] |
