# Stage 7.7D executed report — hypothesis verification against later-revealed evidence

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7d/README.md`. 2 scenes × 8 families × 2 shapes × 3 conditions, seed 799821. eta = 0.3. Primary metric: plain Brier; primary region: the whole hidden strip; primary pool: all eight families.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_mixture_beats_library**: contradicted
- **R2_verification_beats_averaging**: null
- **R3_mixture_beats_every_source**: not_supported
- **R4_separate_arbitration_study**: needed
- **R5_how_much**: most

Best source by family (PRIVILEGED, in-sample): {'familiar': 'hybrid', 'polygons': 'smooth', 'scale_10': 'library', 'scale_20': 'library', 'geometry': 'smooth', 'motion': 'hybrid', 'combined': 'smooth', 'compositions': 'hybrid'}

## Ratio estimands

| estimand | families | estimate | 95% interval | meaning |
|---|---|---:|---|---|
| removed_strip_hybrid | all_families | 0.629 | [0.005, 0.958] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid, all eight families |
| removed_strip_hybrid_broad | all_families | 0.941 | [0.908, 0.958] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid_broad, all eight families |
| removed_strip_smooth | all_families | 0.395 | [-0.673, 0.958] | fraction of the familiar network's whole-strip excess over the oracle removed by smooth, all eight families |
| removed_strip_library | all_families | 0.940 | [0.906, 0.958] | fraction of the familiar network's whole-strip excess over the oracle removed by library, all eight families |
| removed_strip_uniform | all_families | 0.898 | [0.783, 0.958] | fraction of the familiar network's whole-strip excess over the oracle removed by uniform, all eight families |
| removed_strip_ftl | all_families | 0.898 | [0.783, 0.958] | fraction of the familiar network's whole-strip excess over the oracle removed by ftl, all eight families |
| removed_strip_mixture | all_families | 0.898 | [0.783, 0.958] | CO-HEADLINE: fraction of the familiar network's whole-strip excess over the oracle removed by mixture, all eight families |
| removed_strip_best_source_by_family | all_families | 0.949 | [0.933, 0.958] | fraction of the familiar network's whole-strip excess over the oracle removed by best_source_by_family, all eight families |
| removed_strip_library_unfamiliar | unfamiliar_pooled | 0.953 | [0.928, 0.969] | same, six unfamiliar families |
| removed_strip_uniform_unfamiliar | unfamiliar_pooled | 0.900 | [0.790, 0.969] | same, six unfamiliar families |
| removed_strip_mixture_unfamiliar | unfamiliar_pooled | 0.900 | [0.791, 0.969] | same, six unfamiliar families |
| arbitration_closure | all_families | 0.002 | [-0.000, 0.002] | DECISION: share of the gap between plain averaging and the PRIVILEGED per-family best source that verified trust closes (all eight families) |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | condition | result | scenes |
|---|---|---|---|---|---|---|---:|
| P1_mixture_vs_library | primary (practical): negative = verified trust beats the best single source of Stage 7.7C | mixture − library | all_families | strip | all | +0.00064 [+0.00000, +0.00129] | 2 |
| P2_mixture_vs_uniform | primary (the test of verification): negative = trust from verification beats plain averaging | mixture − uniform | all_families | strip | all | -0.00000 [-0.00000, +0.00000] | 2 |
| P3_mixture_vs_hybrid | stricter rule: the mixture beats every single source | mixture − hybrid | all_families | strip | all | -0.00408 [-0.00815, -0.00000] | 2 |
| P3_mixture_vs_hybrid_broad | stricter rule: the mixture beats every single source | mixture − hybrid_broad | all_families | strip | all | +0.00065 [-0.00000, +0.00131] | 2 |
| P3_mixture_vs_smooth | stricter rule: the mixture beats every single source | mixture − smooth | all_families | strip | all | -0.00763 [-0.01526, +0.00000] | 2 |
| P1_strip_verified | mechanism: where verification has information | mixture − library | all_families | strip_verified | all | undefined | 0 |
| P1_strip_unverified | mechanism: where verification has information | mixture − library | all_families | strip_unverified | all | +0.00064 [+0.00000, +0.00129] | 2 |
| P1_completion | mechanism: where verification has information | mixture − library | all_families | completion | all | +0.00615 [+0.00615, +0.00615] | 1 |
| P1_completion_verified | mechanism: where verification has information | mixture − library | all_families | completion_verified | all | undefined | 0 |
| P2_strip_verified | mechanism: where verification has information | mixture − uniform | all_families | strip_verified | all | undefined | 0 |
| P2_strip_unverified | mechanism: where verification has information | mixture − uniform | all_families | strip_unverified | all | -0.00000 [-0.00000, +0.00000] | 2 |
| P2_completion | mechanism: where verification has information | mixture − uniform | all_families | completion | all | +0.00000 [+0.00000, +0.00000] | 1 |
| P2_completion_verified | mechanism: where verification has information | mixture − uniform | all_families | completion_verified | all | undefined | 0 |
| P1_unfamiliar_pooled | secondary (family group) | mixture − library | unfamiliar_pooled | strip | all | +0.00096 [+0.00000, +0.00192] | 2 |
| P2_unfamiliar_pooled | secondary (family group) | mixture − uniform | unfamiliar_pooled | strip | all | -0.00000 [-0.00000, +0.00000] | 2 |
| P1_shape_unfamiliar | secondary (family group) | mixture − library | shape_unfamiliar | strip | all | +0.00067 [+0.00000, +0.00134] | 2 |
| P2_shape_unfamiliar | secondary (family group) | mixture − uniform | shape_unfamiliar | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| P1_size_or_motion | secondary (family group) | mixture − library | size_or_motion | strip | all | +0.00125 [+0.00000, +0.00249] | 2 |
| P2_size_or_motion | secondary (family group) | mixture − uniform | size_or_motion | strip | all | -0.00000 [-0.00001, +0.00000] | 2 |
| P1_held_out_compositions | secondary (family group) | mixture − library | held_out_compositions | strip | all | -0.00042 [-0.00084, +0.00000] | 2 |
| P2_held_out_compositions | secondary (family group) | mixture − uniform | held_out_compositions | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| F_hybrid_familiar | secondary: cost of arbitration on familiar shapes | mixture − hybrid | familiar | strip | all | +0.00002 [-0.00000, +0.00004] | 2 |
| F_library_familiar | secondary: cost of arbitration on familiar shapes | mixture − library | familiar | strip | all | -0.00019 [-0.00037, +0.00000] | 2 |
| F_uniform_familiar | secondary: cost of arbitration on familiar shapes | mixture − uniform | familiar | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| S1_mixture_vs_leader | secondary: exponential weights vs follow-the-leader | mixture − ftl | all_families | strip | all | +0.00000 [-0.00000, +0.00000] | 2 |
| S2_mixture_vs_best_by_family | secondary: gap to the PRIVILEGED per-family best source (chosen in-sample) | mixture − best_source_by_family | all_families | strip | all | +0.00078 [+0.00000, +0.00157] | 2 |
| P1_clean | secondary (clean water; verification uses perception) | mixture − library | all_families | strip | clean | +0.00065 [+0.00000, +0.00130] | 2 |
| P2_clean | secondary (clean water; verification uses perception) | mixture − uniform | all_families | strip | clean | -0.00000 [-0.00000, +0.00000] | 2 |
| P1_high | secondary (high water; verification uses perception) | mixture − library | all_families | strip | high | +0.00063 [+0.00000, +0.00126] | 2 |
| P2_high | secondary (high water; verification uses perception) | mixture − uniform | all_families | strip | high | -0.00000 [-0.00001, +0.00000] | 2 |

## familiar: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.0006 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0001 | n/a | 0.0000 | n/a |
| hybrid | 0.0095 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0015 | 0.0015 | n/a | 0.0000 | n/a |
| hybrid_broad | 0.0095 | n/a | 0.0008 | 0.0008 | 0.0006 | 0.0015 | 0.0015 | n/a | 0.0008 | n/a |
| smooth | 0.0095 | n/a | 0.0027 | 0.0027 | 0.0006 | 0.0015 | 0.0015 | n/a | 0.0027 | n/a |
| library | 0.0095 | n/a | 0.0078 | 0.0078 | 0.0007 | 0.0017 | 0.0017 | n/a | 0.0078 | n/a |
| uniform | 0.0095 | n/a | 0.0008 | 0.0008 | 0.0006 | 0.0015 | 0.0015 | n/a | 0.0008 | n/a |
| ftl | 0.0095 | n/a | 0.0008 | 0.0008 | 0.0006 | 0.0015 | 0.0015 | n/a | 0.0008 | n/a |
| mixture | 0.0095 | n/a | 0.0008 | 0.0008 | 0.0006 | 0.0015 | 0.0015 | n/a | 0.0008 | n/a |
| family_oracle | 0.0000 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | 0.0095 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0015 | 0.0015 | n/a | 0.0000 | n/a |

## polygons: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3570 | n/a | 0.1989 | 0.1989 | 0.0039 | 0.0427 | 0.0427 | n/a | 0.1989 | n/a |
| hybrid | 0.0054 | n/a | 0.1989 | 0.1989 | 0.0021 | 0.0043 | 0.0043 | n/a | 0.1989 | n/a |
| hybrid_broad | 0.0054 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0010 | 0.0010 | n/a | 0.0000 | n/a |
| smooth | 0.0054 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0010 | 0.0010 | n/a | 0.0000 | n/a |
| library | 0.0054 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0010 | 0.0010 | n/a | 0.0000 | n/a |
| uniform | 0.0054 | n/a | 0.0124 | 0.0124 | 0.0007 | 0.0012 | 0.0012 | n/a | 0.0124 | n/a |
| ftl | 0.0054 | n/a | 0.0124 | 0.0124 | 0.0007 | 0.0012 | 0.0012 | n/a | 0.0124 | n/a |
| mixture | 0.0054 | n/a | 0.0124 | 0.0124 | 0.0007 | 0.0012 | 0.0012 | n/a | 0.0124 | n/a |
| family_oracle | 0.0000 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | 0.0054 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0010 | 0.0010 | n/a | 0.0000 | n/a |

## scale_10: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4365 | n/a | n/a | n/a | 0.0155 | 0.0330 | 0.0330 | n/a | n/a | n/a |
| hybrid | 0.0093 | n/a | n/a | n/a | 0.0023 | 0.0026 | 0.0026 | n/a | n/a | n/a |
| hybrid_broad | 0.0093 | n/a | n/a | n/a | 0.0005 | 0.0009 | 0.0009 | n/a | n/a | n/a |
| smooth | 0.0093 | n/a | n/a | n/a | 0.0005 | 0.0009 | 0.0009 | n/a | n/a | n/a |
| library | 0.0093 | n/a | n/a | n/a | 0.0005 | 0.0009 | 0.0009 | n/a | n/a | n/a |
| uniform | 0.0093 | n/a | n/a | n/a | 0.0007 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| ftl | 0.0093 | n/a | n/a | n/a | 0.0006 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| mixture | 0.0093 | n/a | n/a | n/a | 0.0006 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| family_oracle | 0.0000 | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | 0.0093 | n/a | n/a | n/a | 0.0005 | 0.0009 | 0.0009 | n/a | n/a | n/a |

## scale_20: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2366 | n/a | 0.2222 | 0.2222 | 0.0000 | 0.0429 | 0.0429 | n/a | 0.2222 | n/a |
| hybrid | 0.0071 | n/a | 0.2222 | 0.2222 | 0.0006 | 0.0093 | 0.0093 | n/a | 0.2222 | n/a |
| hybrid_broad | 0.0071 | n/a | 0.1033 | 0.1033 | 0.0007 | 0.0052 | 0.0052 | n/a | 0.1033 | n/a |
| smooth | 0.0071 | n/a | 0.4440 | 0.4440 | 0.0572 | 0.0697 | 0.0697 | n/a | 0.4440 | n/a |
| library | 0.0071 | n/a | 0.0799 | 0.0799 | 0.0006 | 0.0043 | 0.0043 | n/a | 0.0799 | n/a |
| uniform | 0.0071 | n/a | 0.0928 | 0.0928 | 0.0042 | 0.0081 | 0.0081 | n/a | 0.0928 | n/a |
| ftl | 0.0071 | n/a | 0.0928 | 0.0928 | 0.0042 | 0.0081 | 0.0081 | n/a | 0.0928 | n/a |
| mixture | 0.0071 | n/a | 0.0928 | 0.0928 | 0.0042 | 0.0081 | 0.0081 | n/a | 0.0928 | n/a |
| family_oracle | 0.0000 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | 0.0071 | n/a | 0.0799 | 0.0799 | 0.0006 | 0.0043 | 0.0043 | n/a | 0.0799 | n/a |

## geometry: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.6001 | n/a | 0.3607 | 0.3607 | 0.0222 | 0.0861 | 0.0861 | n/a | 0.3607 | n/a |
| hybrid | 0.0157 | n/a | 0.3607 | 0.3607 | 0.0118 | 0.0165 | 0.0165 | n/a | 0.3607 | n/a |
| hybrid_broad | 0.0157 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0021 | 0.0021 | n/a | 0.0000 | n/a |
| smooth | 0.0157 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0021 | 0.0021 | n/a | 0.0000 | n/a |
| library | 0.0157 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0021 | 0.0021 | n/a | 0.0000 | n/a |
| uniform | 0.0157 | n/a | 0.0226 | 0.0226 | 0.0013 | 0.0030 | 0.0030 | n/a | 0.0226 | n/a |
| ftl | 0.0157 | n/a | 0.0226 | 0.0226 | 0.0013 | 0.0030 | 0.0030 | n/a | 0.0226 | n/a |
| mixture | 0.0157 | n/a | 0.0226 | 0.0226 | 0.0013 | 0.0030 | 0.0030 | n/a | 0.0226 | n/a |
| family_oracle | 0.0000 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | 0.0157 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0021 | 0.0021 | n/a | 0.0000 | n/a |

## motion: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| hybrid | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| hybrid_broad | n/a | n/a | 0.0004 | 0.0004 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0004 | n/a |
| smooth | n/a | n/a | 0.0031 | 0.0031 | 0.0001 | 0.0001 | 0.0001 | n/a | 0.0031 | n/a |
| library | n/a | n/a | 0.0078 | 0.0078 | 0.0001 | 0.0002 | 0.0002 | n/a | 0.0078 | n/a |
| uniform | n/a | n/a | 0.0008 | 0.0008 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0008 | n/a |
| ftl | n/a | n/a | 0.0008 | 0.0008 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0008 | n/a |
| mixture | n/a | n/a | 0.0008 | 0.0008 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0008 | n/a |
| family_oracle | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |

## combined: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | 0.3469 | 0.3469 | 0.0115 | 0.0145 | 0.0145 | n/a | 0.3469 | n/a |
| hybrid | n/a | n/a | 0.3469 | 0.3469 | 0.0115 | 0.0145 | 0.0145 | n/a | 0.3469 | n/a |
| hybrid_broad | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| smooth | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| library | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| uniform | n/a | n/a | 0.0217 | 0.0217 | 0.0007 | 0.0009 | 0.0009 | n/a | 0.0217 | n/a |
| ftl | n/a | n/a | 0.0217 | 0.0217 | 0.0007 | 0.0009 | 0.0009 | n/a | 0.0217 | n/a |
| mixture | n/a | n/a | 0.0217 | 0.0217 | 0.0007 | 0.0009 | 0.0009 | n/a | 0.0217 | n/a |
| family_oracle | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |

## compositions: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2334 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0347 | 0.0347 | n/a | 0.0000 | n/a |
| hybrid | 0.0100 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0019 | 0.0019 | n/a | 0.0000 | n/a |
| hybrid_broad | 0.0100 | n/a | 0.0031 | 0.0031 | 0.0006 | 0.0020 | 0.0020 | n/a | 0.0031 | n/a |
| smooth | 0.0100 | n/a | 0.0369 | 0.0369 | 0.0011 | 0.0036 | 0.0036 | n/a | 0.0369 | n/a |
| library | 0.0100 | n/a | 0.0201 | 0.0201 | 0.0006 | 0.0026 | 0.0026 | n/a | 0.0201 | n/a |
| uniform | 0.0100 | n/a | 0.0075 | 0.0075 | 0.0006 | 0.0022 | 0.0022 | n/a | 0.0075 | n/a |
| ftl | 0.0100 | n/a | 0.0075 | 0.0075 | 0.0006 | 0.0022 | 0.0022 | n/a | 0.0075 | n/a |
| mixture | 0.0100 | n/a | 0.0075 | 0.0075 | 0.0006 | 0.0022 | 0.0022 | n/a | 0.0075 | n/a |
| family_oracle | 0.0000 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | 0.0100 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0019 | 0.0019 | n/a | 0.0000 | n/a |

## all_families: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3107 | n/a | 0.1613 | 0.1613 | 0.0066 | 0.0317 | 0.0317 | n/a | 0.1613 | n/a |
| hybrid | 0.0095 | n/a | 0.1613 | 0.1613 | 0.0037 | 0.0063 | 0.0063 | n/a | 0.1613 | n/a |
| hybrid_broad | 0.0095 | n/a | 0.0154 | 0.0154 | 0.0005 | 0.0016 | 0.0016 | n/a | 0.0154 | n/a |
| smooth | 0.0095 | n/a | 0.0695 | 0.0695 | 0.0076 | 0.0099 | 0.0099 | n/a | 0.0695 | n/a |
| library | 0.0095 | n/a | 0.0165 | 0.0165 | 0.0005 | 0.0016 | 0.0016 | n/a | 0.0165 | n/a |
| uniform | 0.0095 | n/a | 0.0227 | 0.0227 | 0.0011 | 0.0023 | 0.0023 | n/a | 0.0227 | n/a |
| ftl | 0.0095 | n/a | 0.0227 | 0.0227 | 0.0011 | 0.0022 | 0.0022 | n/a | 0.0227 | n/a |
| mixture | 0.0095 | n/a | 0.0227 | 0.0227 | 0.0011 | 0.0023 | 0.0023 | n/a | 0.0227 | n/a |
| family_oracle | 0.0000 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | 0.0095 | n/a | 0.0114 | 0.0114 | 0.0004 | 0.0015 | 0.0015 | n/a | 0.0114 | n/a |

## unfamiliar_pooled: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4076 | n/a | 0.2258 | 0.2258 | 0.0088 | 0.0365 | 0.0365 | n/a | 0.2258 | n/a |
| hybrid | 0.0094 | n/a | 0.2258 | 0.2258 | 0.0047 | 0.0079 | 0.0079 | n/a | 0.2258 | n/a |
| hybrid_broad | 0.0094 | n/a | 0.0207 | 0.0207 | 0.0004 | 0.0015 | 0.0015 | n/a | 0.0207 | n/a |
| smooth | 0.0094 | n/a | 0.0894 | 0.0894 | 0.0098 | 0.0123 | 0.0123 | n/a | 0.0894 | n/a |
| library | 0.0094 | n/a | 0.0175 | 0.0175 | 0.0004 | 0.0014 | 0.0014 | n/a | 0.0175 | n/a |
| uniform | 0.0094 | n/a | 0.0301 | 0.0301 | 0.0013 | 0.0024 | 0.0024 | n/a | 0.0301 | n/a |
| ftl | 0.0094 | n/a | 0.0301 | 0.0301 | 0.0013 | 0.0024 | 0.0024 | n/a | 0.0301 | n/a |
| mixture | 0.0094 | n/a | 0.0301 | 0.0301 | 0.0013 | 0.0024 | 0.0024 | n/a | 0.0301 | n/a |
| family_oracle | 0.0000 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | 0.0094 | n/a | 0.0160 | 0.0160 | 0.0004 | 0.0014 | 0.0014 | n/a | 0.0160 | n/a |

## shape_unfamiliar: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.4786 | n/a | 0.3022 | 0.3022 | 0.0125 | 0.0478 | 0.0478 | n/a | 0.3022 | n/a |
| hybrid | 0.0106 | n/a | 0.3022 | 0.3022 | 0.0084 | 0.0118 | 0.0118 | n/a | 0.3022 | n/a |
| hybrid_broad | 0.0106 | n/a | 0.0000 | 0.0000 | 0.0004 | 0.0011 | 0.0011 | n/a | 0.0000 | n/a |
| smooth | 0.0106 | n/a | 0.0000 | 0.0000 | 0.0004 | 0.0011 | 0.0011 | n/a | 0.0000 | n/a |
| library | 0.0106 | n/a | 0.0000 | 0.0000 | 0.0004 | 0.0011 | 0.0011 | n/a | 0.0000 | n/a |
| uniform | 0.0106 | n/a | 0.0189 | 0.0189 | 0.0009 | 0.0017 | 0.0017 | n/a | 0.0189 | n/a |
| ftl | 0.0106 | n/a | 0.0189 | 0.0189 | 0.0009 | 0.0017 | 0.0017 | n/a | 0.0189 | n/a |
| mixture | 0.0106 | n/a | 0.0189 | 0.0189 | 0.0009 | 0.0017 | 0.0017 | n/a | 0.0189 | n/a |
| family_oracle | 0.0000 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | 0.0106 | n/a | 0.0000 | 0.0000 | 0.0004 | 0.0011 | 0.0011 | n/a | 0.0000 | n/a |

## size_or_motion: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.3366 | n/a | 0.1111 | 0.1111 | 0.0052 | 0.0253 | 0.0253 | n/a | 0.1111 | n/a |
| hybrid | 0.0082 | n/a | 0.1111 | 0.1111 | 0.0010 | 0.0040 | 0.0040 | n/a | 0.1111 | n/a |
| hybrid_broad | 0.0082 | n/a | 0.0518 | 0.0518 | 0.0004 | 0.0020 | 0.0020 | n/a | 0.0518 | n/a |
| smooth | 0.0082 | n/a | 0.2235 | 0.2235 | 0.0193 | 0.0236 | 0.0236 | n/a | 0.2235 | n/a |
| library | 0.0082 | n/a | 0.0438 | 0.0438 | 0.0004 | 0.0018 | 0.0018 | n/a | 0.0438 | n/a |
| uniform | 0.0082 | n/a | 0.0468 | 0.0468 | 0.0016 | 0.0030 | 0.0030 | n/a | 0.0468 | n/a |
| ftl | 0.0082 | n/a | 0.0468 | 0.0468 | 0.0016 | 0.0030 | 0.0030 | n/a | 0.0468 | n/a |
| mixture | 0.0082 | n/a | 0.0468 | 0.0468 | 0.0016 | 0.0030 | 0.0030 | n/a | 0.0468 | n/a |
| family_oracle | 0.0000 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | 0.0082 | n/a | 0.0399 | 0.0399 | 0.0004 | 0.0017 | 0.0017 | n/a | 0.0399 | n/a |

## held_out_compositions: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | 0.2334 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0347 | 0.0347 | n/a | 0.0000 | n/a |
| hybrid | 0.0100 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0019 | 0.0019 | n/a | 0.0000 | n/a |
| hybrid_broad | 0.0100 | n/a | 0.0031 | 0.0031 | 0.0006 | 0.0020 | 0.0020 | n/a | 0.0031 | n/a |
| smooth | 0.0100 | n/a | 0.0369 | 0.0369 | 0.0011 | 0.0036 | 0.0036 | n/a | 0.0369 | n/a |
| library | 0.0100 | n/a | 0.0201 | 0.0201 | 0.0006 | 0.0026 | 0.0026 | n/a | 0.0201 | n/a |
| uniform | 0.0100 | n/a | 0.0075 | 0.0075 | 0.0006 | 0.0022 | 0.0022 | n/a | 0.0075 | n/a |
| ftl | 0.0100 | n/a | 0.0075 | 0.0075 | 0.0006 | 0.0022 | 0.0022 | n/a | 0.0075 | n/a |
| mixture | 0.0100 | n/a | 0.0075 | 0.0075 | 0.0006 | 0.0022 | 0.0022 | n/a | 0.0075 | n/a |
| family_oracle | 0.0000 | n/a | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | n/a | 0.0000 | n/a |
| best_source_by_family | 0.0100 | n/a | 0.0000 | 0.0000 | 0.0006 | 0.0019 | 0.0019 | n/a | 0.0000 | n/a |

## Diagnostics (means over scenes and shapes)

| family | condition | verified_cells | verified_object_cells | verified_frame_fraction | self_verification_loss | final_weight_hybrid | final_weight_hybrid_broad | final_weight_smooth | final_weight_library |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| familiar | clean | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| familiar | low | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| familiar | high | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| polygons | clean | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| polygons | low | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| polygons | high | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| scale_10 | clean | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| scale_10 | low | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| scale_10 | high | 208.000 | 0.000 | 0.000 | 0.002 | 0.207 | 0.264 | 0.264 | 0.264 |
| scale_20 | clean | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| scale_20 | low | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| scale_20 | high | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| geometry | clean | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| geometry | low | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| geometry | high | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| motion | clean | 0.000 | 0.000 | 0.000 | n/a | 0.250 | 0.250 | 0.250 | 0.250 |
| motion | low | 0.000 | 0.000 | 0.000 | n/a | 0.250 | 0.250 | 0.250 | 0.250 |
| motion | high | 0.000 | 0.000 | 0.000 | n/a | 0.250 | 0.250 | 0.250 | 0.250 |
| combined | clean | 0.000 | 0.000 | 0.000 | n/a | 0.250 | 0.250 | 0.250 | 0.250 |
| combined | low | 0.000 | 0.000 | 0.000 | n/a | 0.250 | 0.250 | 0.250 | 0.250 |
| combined | high | 0.000 | 0.000 | 0.000 | n/a | 0.250 | 0.250 | 0.250 | 0.250 |
| compositions | clean | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| compositions | low | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| compositions | high | 192.000 | 0.000 | 0.000 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |

## eta selection (validation episodes only)

grid [0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0]; Brier [0.016263, 0.016165, 0.016004, 0.016045, 0.016313, 0.016398, 0.016366, 0.016293]; selected 0.3 (interior: True); uniform 0.016379; follow-the-leader 0.017045

Device: mps. Protected files verified unchanged: 0.
