# Executed stages 6.4B–6.7

All values below come from saved per-episode arrays. Original Stage 6.4 is frozen. Three independent training seeds; test evaluation was not used for selection.

## Main findings

- The catalog and structured decoders produce coherent familiar trajectories, but the structured decoder is worse than the catalog and frozen joint pixel model on occupancy Brier. Complete-trajectory likelihood improves greatly; exact Bayes remains stronger.
- Regeneration reduces future Brier from 0.052375 (fresh) to 0.042173 at the matched logical budget. Paired difference −0.010203, 95% episode interval [−0.012194, −0.008239]. It still drops truth on 9.68% of frame forecasts; resampling alone is worse than persistent SIS in this run.
- At the same 72-reading budget, neural information-gain sensing reduces future Brier under fixed exact replay from 0.032512 to 0.011597. The comparison fixes inference, so it isolates the policy effect within this simulator.
- All three shifted families have zero true-trajectory support for the familiar catalog/structured generators and regenerative particles. Their exact shifted trajectory NLL is infinite. Broad open-world generalization has not been achieved.
- Six trained checkpoints (two architectures × three seeds); 512 fresh passive episodes, 256 paired active episodes, and 256 episodes per held-out family. Twenty unit tests and existing temporal/generative invariant suites passed.

## Stage 6.4B: representation and exact support mass

| Method | Trajectory NLL | Occupancy Brier | Valid mass |
|---|---:|---:|---:|
| frozen_independent | 61.785186 | 0.112679 | 1.945e-07 |
| frozen_joint | 75.537917 | 0.096182 | 5.644e-09 |
| frozen_dependency_ablation | 69.998430 | 0.096182 | 9.937e-11 |
| catalog | 3.398040 | 0.103368 | 1.000e+00 |
| structured | 3.577186 | 0.108870 | 1.000e+00 |
| exact_bayes | 1.364484 | 0.053028 | 1.000e+00 |

| Frozen 6.3 vs new models | Horizon 1 Brier | Horizon 3 Brier | Horizon 5 Brier |
|---|---:|---:|---:|
| frozen_6_3 | 0.088760 | 0.096116 | 0.089199 |
| frozen_joint | 0.090188 | 0.100436 | 0.092637 |
| catalog | 0.099599 | 0.104341 | 0.101831 |
| structured | 0.105773 | 0.107954 | 0.109243 |
| exact_bayes | 0.046686 | 0.056317 | 0.052659 |

For the frozen joint model, mean trajectory NLL 75.537917 decomposes into 35.415299 nats for leaving valid support plus 40.122618 nats for selecting the truth conditional on valid support. Both structural generation and within-support selection are poor; restricting the old pixel model to valid trajectories alone would not match the new catalog model.

Support probabilities are exact sums over distinct familiar futures, evaluated in float64 log space. Raw NLL = structural NLL + conditional NLL was checked for every episode/prefix. Catalog and structured validity are guaranteed by supplied physics, not evidence of learned structure. The Stage 6.3 adapter was repaired and executed on the same fresh episodes; its horizon metrics are in `6_4b/metrics.json`.

## Stage 6.5: matched-budget temporal regeneration

| Method | Future Brier | Posterior TV | Zero truth mass |
|---|---:|---:|---:|
| fresh | 0.052375 | 0.356828 | 23.470% |
| persistent | 0.093127 | 0.719306 | 62.500% |
| resample | 0.109344 | 0.738329 | 64.789% |
| regenerative | 0.042173 | 0.288875 | 9.679% |

Fresh importance sampling divides by q. Persistent SIS only multiplies new evidence. Regeneration uses independent Metropolis–Hastings against prior × full observed likelihood, including both proposal probabilities. All methods draw 64 candidates and score 128 full-history targets per frame; persistent/resampling controls discard padded work. Logical work is matched, not measured FLOPs. Shared proposal forwards are timed separately. Empirical NLL is infinite on zero-mass episodes; the finite diagnostic is explicitly clipped.

## Stage 6.6: sensing policy separated from inference

| Policy / replay inference | Future Brier | Zero truth mass |
|---|---:|---:|
| random/regenerative | 0.045383 | 11.296% |
| random/exact | 0.032512 | 0.000% |
| random/amortized | 0.104785 | 0.000% |
| neural_ig/regenerative | 0.019013 | 2.756% |
| neural_ig/exact | 0.011597 | 0.000% |
| neural_ig/amortized | 0.083508 | 0.000% |
| oracle_ig/regenerative | 0.017474 | 2.648% |
| oracle_ig/exact | 0.010661 | 0.000% |
| oracle_ig/amortized | 0.085747 | 0.000% |

Each policy acquires six distinct cells per frame, 72 readings per episode. The three policies share worlds and potential noise by cell/time. Exact replay isolates policy effects; replaying each recorded trace with amortized and regenerative inference isolates inference effects. The neural planner mixes its learned posterior with 10% uniform support at each new frame and uses exact sensor updates within the frame. Oracle sensing is a supplied-model diagnostic.

## Stage 6.7: held-out dynamics and structure

| Family / method | Occupancy Brier | Zero truth mass |
|---|---:|---:|
| familiar/structured | 0.108916 | 0.000% |
| familiar/catalog | 0.102378 | 0.000% |
| familiar/restricted_bayes | 0.053919 | 0.000% |
| familiar/family_oracle | 0.053919 | 0.000% |
| familiar/regenerative | 0.066117 | 14.714% |
| familiar/frozen_independent | 0.113778 | pixel likelihood has full support |
| familiar/frozen_joint | 0.094403 | pixel likelihood has full support |
| diagonal_motion/structured | 0.146655 | 100.000% |
| diagonal_motion/catalog | 0.142648 | 100.000% |
| diagonal_motion/restricted_bayes | 0.141640 | 100.000% |
| diagonal_motion/family_oracle | 0.038755 | 0.000% |
| diagonal_motion/regenerative | 0.148680 | 100.000% |
| diagonal_motion/frozen_independent | 0.160496 | pixel likelihood has full support |
| diagonal_motion/frozen_joint | 0.131729 | pixel likelihood has full support |
| ring_cross_structure/structured | 0.156103 | 100.000% |
| ring_cross_structure/catalog | 0.157670 | 100.000% |
| ring_cross_structure/restricted_bayes | 0.151164 | 100.000% |
| ring_cross_structure/family_oracle | 0.046301 | 0.000% |
| ring_cross_structure/regenerative | 0.168033 | 100.000% |
| ring_cross_structure/frozen_independent | 0.152211 | pixel likelihood has full support |
| ring_cross_structure/frozen_joint | 0.166056 | pixel likelihood has full support |
| combined/structured | 0.168975 | 100.000% |
| combined/catalog | 0.170880 | 100.000% |
| combined/restricted_bayes | 0.183857 | 100.000% |
| combined/family_oracle | 0.042901 | 0.000% |
| combined/regenerative | 0.194235 | 100.000% |
| combined/frozen_independent | 0.169533 | pixel likelihood has full support |
| combined/frozen_joint | 0.175470 | pixel likelihood has full support |

Diagonal velocities, ring/cross shapes, and their combination were absent from familiar training and validation. Shifted truth has exactly zero familiar five-frame support at every tested prefix. Structured and restricted Bayesian NLL are therefore infinite on those families. Family-aware oracles use shifted banks only inside evaluation and assume the correct family; they measure the cost of support misspecification, not learned generalization.

## Paired comparisons, including negative and null results

| Stage and contrast (first − second) | Metric | Mean | Episode 95% interval |
|---|---|---:|---:|
| 6_4b structured minus catalog | occupancy_brier | +0.005501 | [+0.004321, +0.006745] |
| 6_4b structured minus frozen_joint | occupancy_brier | +0.012688 | [+0.010087, +0.015213] |
| 6_4b structured minus exact_bayes | occupancy_brier | +0.055842 | [+0.053680, +0.058065] |
| 6_4b frozen_joint minus frozen_dependency_ablation | occupancy_brier | +0.000000 | [+0.000000, +0.000000] |
| 6_4b frozen_joint minus frozen_independent | occupancy_brier | -0.016497 | [-0.019102, -0.013834] |
| 6_5 regenerative minus fresh | future_brier | -0.010203 | [-0.012194, -0.008239] |
| 6_5 regenerative minus persistent | future_brier | -0.050954 | [-0.053917, -0.048218] |
| 6_5 regenerative minus resample | future_brier | -0.067172 | [-0.070699, -0.063720] |
| 6_5 regenerative minus exact_bayes | future_brier | +0.010142 | [+0.008706, +0.011609] |
| 6_6 neural_ig/exact minus random/exact | future_brier | -0.020915 | [-0.023460, -0.018572] |
| 6_6 oracle_ig/exact minus random/exact | future_brier | -0.021850 | [-0.024338, -0.019547] |
| 6_6 random/regenerative minus random/exact | future_brier | +0.012871 | [+0.010502, +0.015210] |
| 6_6 neural_ig/regenerative minus neural_ig/exact | future_brier | +0.007416 | [+0.006278, +0.008535] |
| 6_6 oracle_ig/regenerative minus oracle_ig/exact | future_brier | +0.006813 | [+0.005757, +0.007826] |
| 6_6 random/amortized minus random/exact | future_brier | +0.072273 | [+0.069045, +0.075788] |
| 6_6 neural_ig/amortized minus neural_ig/exact | future_brier | +0.071911 | [+0.069238, +0.074666] |
| 6_6 oracle_ig/amortized minus oracle_ig/exact | future_brier | +0.075085 | [+0.072493, +0.077735] |
| 6_7 familiar/structured minus familiar/family_oracle | occupancy_brier | +0.054997 | [+0.051428, +0.058469] |
| 6_7 familiar/restricted_bayes minus familiar/family_oracle | occupancy_brier | +0.000000 | [+0.000000, +0.000000] |
| 6_7 diagonal_motion/structured minus diagonal_motion/family_oracle | occupancy_brier | +0.107900 | [+0.105098, +0.110604] |
| 6_7 diagonal_motion/restricted_bayes minus diagonal_motion/family_oracle | occupancy_brier | +0.102885 | [+0.099091, +0.106557] |
| 6_7 ring_cross_structure/structured minus ring_cross_structure/family_oracle | occupancy_brier | +0.109802 | [+0.105731, +0.113870] |
| 6_7 ring_cross_structure/restricted_bayes minus ring_cross_structure/family_oracle | occupancy_brier | +0.104863 | [+0.101068, +0.108999] |
| 6_7 combined/structured minus combined/family_oracle | occupancy_brier | +0.126074 | [+0.121522, +0.130567] |
| 6_7 combined/restricted_bayes minus combined/family_oracle | occupancy_brier | +0.140956 | [+0.136231, +0.145827] |

Positive differences in error mean the first method is worse. All prespecified comparisons, including nulls and negative results, remain in the JSON. Prefixes/frames and training seeds are averaged within episode before 2,000 paired bootstrap resamples. JSON also reports separate seed means and sample SD. These intervals describe episode variability conditional on three trained models; they are not a population-level training-seed interval or multiplicity-adjusted confirmatory tests.

## Limitations

- Controlled 9×9 deterministic simulator, two familiar shapes, known rendering, known reflection dynamics and known 5% sensor error. This is a diagnostic study, not underwater perception or learned physics.
- Structured autoregressive attributes still have a finite familiar support. They are not an open-world generator; all exact held-out support failures are retained.
- Three new training seeds versus one historical seed for frozen 6.3/6.4. Architectures have different parameter counts; equal training schedules do not imply equal capacity or FLOPs.
- Active histories differ from passive training. Planner and replay inference share supplied familiar geometry. The oracle knows its true family; compare it only as a diagnostic.
- Particle approximations can drop truth, even with correct correction formulas. MH can have slow mixing. The 10% full-support proposal prevents mathematically impossible proposals, not finite-budget collapse.
- No hyperparameter search or held-out retraining was performed. No novelty, broad intelligence, causal mechanism beyond these interventions, or real-world performance claim follows.

## Reproduction and evidence

Protocol SHA256: `b149df43612260a1a63c41c33cb39da638e979ba3c4f0f12feb88751e6efdaa1`. Full environment/source/checkpoint hashes: `manifest.json`. Split seeds, training schedule and primary metrics: `protocol.json`. Validation curves: `training_history.json`. Per-episode metrics, recorded sensing traces and plots are in each stage directory.

Run from the repository root:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python experiments/stages_6_4b_6_7.py --stage all --output results/dynamic_world_model/stages_6_4b_6_7_reproduction
```

The new output directory must not exist when training begins. Individual stages can be invoked with `--stage 6_4b`, `6_5`, `6_6`, `6_7`, `generation_audit`, or `report` against an already trained output directory. Completed stage directories are never overwritten. See `execution.log` for the actual executed command output. The frozen snapshot lives under `research/stages_6_4b_6_7/frozen/`.

## Executed generation and artifact checks

Generated 786,432 trajectories with 64 draws per episode/prefix/model seed. All catalog/structured draws are in familiar physical support. Observed 64-draw truth coverage is 75.90% for the catalog and 73.37% for structured attributes. These are descriptive sampling diagnostics, not checkpoint-selection criteria.

Reconstructed 352 summary means from raw arrays and verified validation-only selection of all six checkpoints. Sample indices and a predetermined first-episode visualization are saved under `generation_audit/`. The source-only adapter change is excluded from the frozen hash comparison; all 12 other frozen files match.

The initial run stopped on a float32 categorical-normalization tolerance error. Probabilities are now normalized in float64 before sampling, with a regression test. No training or hyperparameter changes followed test inspection. The first Stage 6.4B result is retained under `6_4b_initial_float32/`; the initial failure remains in `execution.log`. Stage 6.7 metadata was clarified for empirical zero-mass NLL events and the restricted-posterior TV reference; all numerical arrays are unchanged and the original metadata is retained.

Plots: `validation_curves.png`, `6_4b/comparison.png`, `6_4b/mass_decomposition.png`, `6_5/comparison.png`, `6_5/temporal_curves.png`, `6_6/comparison.png`, `6_6/temporal_curves.png`, `6_7/comparison.png`, and `generation_audit/generated_trajectories.png`.

Dependency versions are saved in `research/stages_6_4b_6_7/requirements-lock.txt`; test logs are beside that file. Stage-specific execution logs are `execution_6_5.log`, `execution_6_6.log`, and `execution_6_7.log`.

The complete 12-frame sequential evaluation extends past the trained prefix lengths (1, 3, 6, 7). Temporal curves mark that boundary; these later-frame results include inference-horizon extrapolation. Particle posterior TV on shifted data is measured against the restricted familiar posterior, not the family-aware oracle. Support mass refers to each method’s own support and does not mean shifted validity.

Trainable parameter counts: catalog: 45,920, structured: 52,550. Frozen Stage 6.4 models have 298,585 parameters each.
