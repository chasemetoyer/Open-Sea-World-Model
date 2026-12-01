# Stage 7.7E executed report — arbitration between imagination sources

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_7e/README.md`. 2 scenes × 8 families × 2 shapes × 3 conditions, seed 799831. Arbiter (selected on validation): a = 0.0, b = 0.3, epsilon = 0.3333, verification off; fixed prior: a = -1.0000, epsilon = 0.3333, verification on; eta when on = 3.0. Primary metric: plain Brier; region: the whole hidden strip; pool: all eight families.

## Verdicts (frozen decision rules, applied mechanically)

- **R1_novelty_rule_beats_no_novelty_rule**: contradicted
- **R2_arbiter_beats_verification_alone**: contradicted
- **R3_arbiter_beats_best_single_source**: contradicted
- **R4_arbitration_gap**: less_than_half_closed
- **R5_how_much**: less_than_half

Best source by family (PRIVILEGED, in-sample): {'familiar': 'library', 'polygons': 'library', 'scale_10': 'library', 'scale_20': 'library', 'geometry': 'library', 'motion': 'library', 'combined': 'library', 'compositions': 'library'}

Novelty AUROC against familiar (descriptive): {'polygons': 1.0, 'scale_10': 0.9930555555555556, 'scale_20': 0.9652777777777778, 'geometry': 1.0, 'motion': 0.4791666666666667, 'combined': 1.0, 'compositions': 0.9305555555555556}

## Ratio estimands

| estimand | families | estimate | 95% interval | denominator interval | meaning |
|---|---|---:|---|---|---|
| removed_strip_hybrid | all_families | -90419.095 | [-1704753.405, -18434.007] | [0.0006352, 0.01424] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid |
| removed_strip_hybrid_broad | all_families | -90418.789 | [-1704755.260, -18433.604] | [0.0006352, 0.01424] | fraction of the familiar network's whole-strip excess over the oracle removed by hybrid_broad |
| removed_strip_smooth | all_families | -90418.214 | [-1704753.934, -18433.063] | [0.0006352, 0.01424] | fraction of the familiar network's whole-strip excess over the oracle removed by smooth |
| removed_strip_library | all_families | -90418.153 | [-1704753.004, -18433.041] | [0.0006352, 0.01424] | fraction of the familiar network's whole-strip excess over the oracle removed by library |
| removed_strip_uniform | all_families | -90418.277 | [-1704753.303, -18433.157] | [0.0006352, 0.01424] | fraction of the familiar network's whole-strip excess over the oracle removed by uniform |
| removed_strip_mixture | all_families | -90418.277 | [-1704753.303, -18433.157] | [0.0006352, 0.01424] | fraction of the familiar network's whole-strip excess over the oracle removed by mixture |
| removed_strip_fixed_prior | all_families | -90418.285 | [-1704753.301, -18433.166] | [0.0006352, 0.01424] | fraction of the familiar network's whole-strip excess over the oracle removed by fixed_prior |
| removed_strip_novelty_gate | all_families | -90418.446 | [-1704753.337, -18433.331] | [0.0006352, 0.01424] | fraction of the familiar network's whole-strip excess over the oracle removed by novelty_gate |
| removed_strip_novelty_verified | all_families | -90418.446 | [-1704753.337, -18433.331] | [0.0006352, 0.01424] | fraction of the familiar network's whole-strip excess over the oracle removed by novelty_verified |
| removed_strip_arbiter | all_families | -90418.446 | [-1704753.337, -18433.331] | [0.0006352, 0.01424] | CO-HEADLINE: fraction of the familiar network's whole-strip excess over the oracle removed by arbiter |
| removed_strip_best_source_by_family | all_families | -90418.153 | [-1704753.004, -18433.041] | [0.0006352, 0.01424] | fraction of the familiar network's whole-strip excess over the oracle removed by best_source_by_family |
| closure_mixture | all_families | -0.000 | [-0.000, -0.000] | [0.00019, 0.001656] | share of the gap between plain averaging and the PRIVILEGED per-family best source closed by mixture |
| closure_fixed_prior | all_families | -0.065 | [-0.074, 0.008] | [0.00019, 0.001656] | share of the gap between plain averaging and the PRIVILEGED per-family best source closed by fixed_prior |
| closure_novelty_gate | all_families | -1.357 | [-1.500, -0.114] | [0.00019, 0.001656] | share of the gap between plain averaging and the PRIVILEGED per-family best source closed by novelty_gate |
| closure_novelty_verified | all_families | -1.357 | [-1.500, -0.114] | [0.00019, 0.001656] | share of the gap between plain averaging and the PRIVILEGED per-family best source closed by novelty_verified |
| closure_arbiter | all_families | -1.357 | [-1.500, -0.114] | [0.00019, 0.001656] | DECISION: share of the gap between plain averaging and the PRIVILEGED per-family best source closed by arbiter |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | role | first − second | family | region | condition | result | scenes |
|---|---|---|---|---|---|---|---:|
| A1_arbiter_vs_fixed_prior | primary (MECHANISM HEADLINE): negative = the validation-selected novelty rule beats the validation-selected rule without novelty (fixed prior; each chooses its parameters and whether to verify) | arbiter − fixed_prior | all_families | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A2_arbiter_vs_verification | primary: negative = the novelty-gated arbiter improves on Stage 7.7D's verification alone (uniform prior) | arbiter − mixture | all_families | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A3_arbiter_vs_library | primary (practical): negative = the arbiter beats the best single source | arbiter − library | all_families | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A4_arbiter_vs_uniform | secondary: against plain averaging | arbiter − uniform | all_families | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A5_verification_on_novelty_prior | secondary: does Stage 7.7D's verification add on top of the same novelty prior? (validation counterpart +0.00029: it hurt; where the gate saturates it cannot move trust between the familiar network and the broad side, but with epsilon > 0 it still reallocates among the broad sources) | novelty_verified − novelty_gate | all_families | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A6_novelty_gate_vs_uniform | secondary: novelty alone against averaging | novelty_gate − uniform | all_families | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A7_fixed_prior_vs_verification | secondary: what the validation-selected rule without novelty adds to Stage 7.7D's verification | fixed_prior − mixture | all_families | strip | all | +0.00000 [-0.00000, +0.00000] | 2 |
| A5_verification_on_novelty_prior_familiar | secondary: verification on top of the novelty prior, by family group (does it correct gate errors under shift?) | novelty_verified − novelty_gate | familiar | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A5_verification_on_novelty_prior_unfamiliar_pooled | secondary: verification on top of the novelty prior, by family group (does it correct gate errors under shift?) | novelty_verified − novelty_gate | unfamiliar_pooled | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A5_verification_on_novelty_prior_shape_unfamiliar | secondary: verification on top of the novelty prior, by family group (does it correct gate errors under shift?) | novelty_verified − novelty_gate | shape_unfamiliar | strip | all | +0.00000 [-0.00000, +0.00000] | 2 |
| A5_verification_on_novelty_prior_size_or_motion | secondary: verification on top of the novelty prior, by family group (does it correct gate errors under shift?) | novelty_verified − novelty_gate | size_or_motion | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A5_verification_on_novelty_prior_held_out_compositions | secondary: verification on top of the novelty prior, by family group (does it correct gate errors under shift?) | novelty_verified − novelty_gate | held_out_compositions | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A5_verification_on_novelty_prior_high | secondary: verification on top of the novelty prior in high water, where blur makes familiar shapes look novel | novelty_verified − novelty_gate | all_families | strip | high | +0.00000 [+0.00000, +0.00000] | 2 |
| A1_strip_unverified | mechanism | arbiter − fixed_prior | all_families | strip_unverified | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A1_strip_verified | mechanism | arbiter − fixed_prior | all_families | strip_verified | all | undefined | 0 |
| A1_completion | mechanism | arbiter − fixed_prior | all_families | completion | all | undefined | 0 |
| A2_strip_unverified | mechanism | arbiter − mixture | all_families | strip_unverified | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A2_strip_verified | mechanism | arbiter − mixture | all_families | strip_verified | all | undefined | 0 |
| A2_completion | mechanism | arbiter − mixture | all_families | completion | all | undefined | 0 |
| A3_strip_unverified | mechanism | arbiter − library | all_families | strip_unverified | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A3_strip_verified | mechanism | arbiter − library | all_families | strip_verified | all | undefined | 0 |
| A3_completion | mechanism | arbiter − library | all_families | completion | all | undefined | 0 |
| A1_unfamiliar_pooled | secondary (family group) | arbiter − fixed_prior | unfamiliar_pooled | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A2_unfamiliar_pooled | secondary (family group) | arbiter − mixture | unfamiliar_pooled | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A3_unfamiliar_pooled | secondary (family group) | arbiter − library | unfamiliar_pooled | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A1_shape_unfamiliar | secondary (family group) | arbiter − fixed_prior | shape_unfamiliar | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A2_shape_unfamiliar | secondary (family group) | arbiter − mixture | shape_unfamiliar | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A3_shape_unfamiliar | secondary (family group) | arbiter − library | shape_unfamiliar | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A1_size_or_motion | secondary (family group) | arbiter − fixed_prior | size_or_motion | strip | all | +0.00000 [-0.00000, +0.00000] | 2 |
| A2_size_or_motion | secondary (family group) | arbiter − mixture | size_or_motion | strip | all | +0.00000 [-0.00000, +0.00000] | 2 |
| A3_size_or_motion | secondary (family group) | arbiter − library | size_or_motion | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A1_held_out_compositions | secondary (family group) | arbiter − fixed_prior | held_out_compositions | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A2_held_out_compositions | secondary (family group) | arbiter − mixture | held_out_compositions | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A3_held_out_compositions | secondary (family group) | arbiter − library | held_out_compositions | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| F_arbiter_vs_hybrid_familiar | secondary: familiar shapes | arbiter − hybrid | familiar | strip | all | -0.00000 [-0.00000, -0.00000] | 2 |
| F_arbiter_vs_library_familiar | secondary: familiar shapes | arbiter − library | familiar | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| F_arbiter_vs_mixture_familiar | secondary: familiar shapes | arbiter − mixture | familiar | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| F_arbiter_vs_hybrid_familiar_high | secondary: familiar shapes in high water, where blur can make them look novel | arbiter − hybrid | familiar | strip | high | -0.00000 [-0.00000, -0.00000] | 2 |
| S_arbiter_vs_best_by_family | secondary: gap to the PRIVILEGED per-family best source (chosen in-sample) | arbiter − best_source_by_family | all_families | strip | all | +0.00000 [+0.00000, +0.00000] | 2 |
| A1_clean | secondary (clean water) | arbiter − fixed_prior | all_families | strip | clean | +0.00000 [+0.00000, +0.00000] | 2 |
| A2_clean | secondary (clean water) | arbiter − mixture | all_families | strip | clean | +0.00000 [+0.00000, +0.00000] | 2 |
| A3_clean | secondary (clean water) | arbiter − library | all_families | strip | clean | +0.00000 [+0.00000, +0.00000] | 2 |
| A1_high | secondary (high water) | arbiter − fixed_prior | all_families | strip | high | +0.00000 [-0.00000, +0.00000] | 2 |
| A2_high | secondary (high water) | arbiter − mixture | all_families | strip | high | +0.00000 [-0.00000, +0.00000] | 2 |
| A3_high | secondary (high water) | arbiter − library | all_families | strip | high | +0.00000 [+0.00000, +0.00000] | 2 |

## familiar: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |

## polygons: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |

## scale_10: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0015 | 0.0015 | 0.0015 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0015 | 0.0015 | 0.0015 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0015 | 0.0015 | 0.0015 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0015 | 0.0015 | 0.0015 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0015 | 0.0015 | 0.0015 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0015 | 0.0015 | 0.0015 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0015 | 0.0015 | 0.0015 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0015 | 0.0015 | 0.0015 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0015 | 0.0015 | 0.0015 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0015 | 0.0015 | 0.0015 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0015 | 0.0015 | 0.0015 | n/a | n/a | n/a |

## scale_20: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |

## geometry: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |

## motion: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0011 | 0.0011 | 0.0011 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0011 | 0.0011 | 0.0011 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0011 | 0.0011 | 0.0011 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0011 | 0.0011 | 0.0011 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0011 | 0.0011 | 0.0011 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0011 | 0.0011 | 0.0011 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0011 | 0.0011 | 0.0011 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0011 | 0.0011 | 0.0011 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0011 | 0.0011 | 0.0011 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0011 | 0.0011 | 0.0011 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0011 | 0.0011 | 0.0011 | n/a | n/a | n/a |

## combined: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0010 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0010 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0010 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0010 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0010 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0010 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0010 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0010 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0010 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0010 | 0.0010 | 0.0010 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0010 | 0.0010 | 0.0010 | n/a | n/a | n/a |

## compositions: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |

## all_families: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |

## unfamiliar_pooled: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |

## shape_unfamiliar: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |

## size_or_motion: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0013 | 0.0013 | 0.0013 | n/a | n/a | n/a |

## held_out_compositions: plain Brier by region (conditions pooled)

| predictor | memory | predictive | never_seen | completion | far | strip | strip_unverified | strip_verified | completion_unverified | completion_verified |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_temporal | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| hybrid | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| hybrid_broad | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| smooth | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| library | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| uniform | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| mixture | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| fixed_prior | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_gate | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| novelty_verified | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| arbiter | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |
| family_oracle | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | n/a | n/a | n/a |
| best_source_by_family | n/a | n/a | n/a | n/a | 0.0014 | 0.0014 | 0.0014 | n/a | n/a | n/a |

## Diagnostics (means over scenes and shapes)

| family | condition | mean_novelty | mean_gate_familiar | evidence_frame_fraction | verified_frame_fraction | final_arbiter_weight_hybrid | final_arbiter_weight_hybrid_broad | final_arbiter_weight_smooth | final_arbiter_weight_library |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| familiar | clean | -18.177 | 0.954 | 1.000 | 0.000 | 0.954 | 0.015 | 0.015 | 0.015 |
| familiar | low | -18.174 | 0.954 | 1.000 | 0.000 | 0.954 | 0.015 | 0.015 | 0.015 |
| familiar | high | 11.476 | 0.469 | 1.000 | 0.000 | 0.469 | 0.177 | 0.177 | 0.177 |
| polygons | clean | 56.194 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| polygons | low | 56.185 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| polygons | high | 69.172 | 0.010 | 0.979 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| scale_10 | clean | 48.731 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| scale_10 | low | 48.724 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| scale_10 | high | 59.238 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| scale_20 | clean | 83.162 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| scale_20 | low | 83.156 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| scale_20 | high | 36.957 | 0.189 | 1.000 | 0.000 | 0.164 | 0.279 | 0.279 | 0.279 |
| geometry | clean | 60.221 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| geometry | low | 60.212 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| geometry | high | 54.539 | 0.250 | 0.500 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| motion | clean | -18.177 | 0.954 | 1.000 | 0.000 | 0.954 | 0.015 | 0.015 | 0.015 |
| motion | low | -18.175 | 0.954 | 1.000 | 0.000 | 0.954 | 0.015 | 0.015 | 0.015 |
| motion | high | 10.663 | 0.471 | 1.000 | 0.000 | 0.471 | 0.176 | 0.176 | 0.176 |
| combined | clean | 60.307 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| combined | low | 60.298 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |
| combined | high | 53.722 | 0.250 | 0.500 | 0.000 | 0.250 | 0.250 | 0.250 | 0.250 |
| compositions | clean | 28.738 | 0.120 | 1.000 | 0.000 | 0.118 | 0.294 | 0.294 | 0.294 |
| compositions | low | 28.746 | 0.120 | 1.000 | 0.000 | 0.118 | 0.294 | 0.294 | 0.294 |
| compositions | high | 48.949 | 0.000 | 1.000 | 0.000 | 0.000 | 0.333 | 0.333 | 0.333 |

## Gate selection (validation episodes only)

- arbiter: a = 0.0, b = 0.3, epsilon = 0.3333, verification off (validation Brier 0.015229; best with verification off / on: {'off': 0.015228869086284619, 'on': 0.015905521667367594}); at a grid edge: {'a': False, 'b': False, 'epsilon': True}
- fixed prior (b = 0): a = -1.0000, epsilon = 0.3333, verification on (validation Brier 0.016282; best with verification off / on: {'off': 0.01633609216357999, 'on': 0.01628214607032765}); at a grid edge: {'a': False, 'epsilon': True}

Device: mps. Protected files verified unchanged: 0.
