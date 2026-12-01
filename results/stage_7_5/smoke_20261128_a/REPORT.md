# Stage 7.5 executed report — evidence-driven belief revision

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_5/README.md`. Means over scenes (two familiar shapes, agents averaged within scene), conditions pooled unless stated. `reference` is privileged.

Evidence temperatures chosen on validation: [0.01].

## correct/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.583 | 0.583 | 10.083 | 0.043 | 0.000 | 0.083 | 0.000 | 1.126 | 31.986 | 0.993 | 0.649 | 0.819 |
| persistent | 1.000 | 1.000 | 0.167 | 0.049 | 0.000 | 0.000 | n/a | 1.117 | 32.000 | 1.000 | 1.000 | 1.000 |
| resample | 0.917 | 0.917 | 0.000 | 0.063 | 0.000 | 0.000 | n/a | 28.138 | 3.972 | 1.000 | 0.917 | 0.917 |
| regenerative | 0.581 | 0.583 | 3.208 | 0.038 | 0.000 | 0.000 | n/a | 28.279 | 4.424 | 0.993 | 0.586 | 0.586 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## neutral/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.499 | 0.500 | 10.500 | 0.043 | 0.000 | 0.167 | 0.000 | 1.101 | 31.986 | 1.000 | 0.317 | 0.483 |
| persistent | 0.716 | 0.750 | 5.167 | 0.052 | 0.000 | 0.083 | 1.000 | 1.130 | 32.000 | 1.000 | 0.334 | 0.358 |
| resample | 0.260 | 0.250 | 1.000 | 0.070 | 0.000 | 0.000 | n/a | 27.908 | 4.076 | 1.000 | 0.287 | 0.288 |
| regenerative | 0.583 | 0.583 | 3.750 | 0.033 | 0.000 | 0.250 | 1.000 | 28.204 | 4.479 | 0.993 | 0.592 | 0.633 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## incorrect/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.500 | 0.500 | 10.083 | 0.040 | 0.000 | 0.167 | 0.000 | 1.090 | 32.000 | 0.992 | 0.250 | 0.500 |
| persistent | 0.220 | 0.250 | 7.250 | 0.053 | 0.000 | 0.000 | n/a | 1.149 | 32.000 | 1.000 | 0.167 | 0.167 |
| resample | 0.167 | 0.167 | 0.500 | 0.067 | 0.000 | 0.000 | n/a | 28.838 | 3.812 | 1.000 | 0.167 | 0.167 |
| regenerative | 0.503 | 0.500 | 2.750 | 0.032 | 0.000 | 0.250 | 1.000 | 28.668 | 4.507 | 0.999 | 0.418 | 0.418 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## strongly_incorrect/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.500 | 0.500 | 9.083 | 0.045 | 0.000 | 0.167 | 0.500 | 1.091 | 31.993 | 0.980 | 0.281 | 0.749 |
| persistent | 0.000 | 0.000 | n/a | 0.051 | 0.000 | 0.000 | n/a | 1.122 | 32.000 | 1.000 | 0.083 | 0.083 |
| resample | 0.167 | 0.167 | 0.000 | 0.070 | 0.000 | 0.000 | n/a | 29.263 | 3.757 | 1.000 | 0.167 | 0.167 |
| regenerative | 0.514 | 0.500 | 4.917 | 0.032 | 0.000 | 0.083 | 1.000 | 28.365 | 4.632 | 0.992 | 0.399 | 0.408 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## correct/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.500 | 0.500 | 9.833 | 0.050 | 0.000 | 0.000 | n/a | 1.169 | 31.979 | 1.000 | 0.323 | 0.573 |
| persistent | 0.927 | 0.917 | 0.000 | 0.050 | 0.000 | 0.000 | n/a | 1.096 | 32.000 | 1.000 | 1.000 | 1.000 |
| resample | 1.000 | 1.000 | 0.083 | 0.066 | 0.000 | 0.000 | n/a | 29.250 | 3.694 | 1.000 | 1.000 | 1.000 |
| regenerative | 0.346 | 0.333 | 2.750 | 0.044 | 0.000 | 0.083 | 1.000 | 28.560 | 4.674 | 1.000 | 0.534 | 0.539 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## neutral/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.622 | 0.583 | 9.375 | 0.047 | 0.000 | 0.250 | 0.000 | 1.110 | 31.979 | 0.981 | 0.421 | 0.803 |
| persistent | 0.667 | 0.667 | 4.583 | 0.052 | 0.000 | 0.000 | n/a | 1.129 | 32.000 | 0.992 | 0.588 | 0.588 |
| resample | 0.500 | 0.500 | 0.167 | 0.059 | 0.000 | 0.083 | 1.000 | 29.246 | 3.660 | 0.993 | 0.583 | 0.583 |
| regenerative | 0.578 | 0.583 | 5.250 | 0.043 | 0.000 | 0.000 | n/a | 28.151 | 5.083 | 1.000 | 0.500 | 0.503 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## incorrect/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.667 | 0.667 | 8.750 | 0.047 | 0.000 | 0.083 | 0.000 | 1.094 | 31.986 | 0.986 | 0.252 | 0.481 |
| persistent | 0.167 | 0.167 | 5.000 | 0.052 | 0.000 | 0.000 | n/a | 1.272 | 32.000 | 0.993 | 0.168 | 0.168 |
| resample | 0.250 | 0.250 | 0.000 | 0.066 | 0.000 | 0.000 | n/a | 28.099 | 3.847 | 1.000 | 0.270 | 0.270 |
| regenerative | 0.492 | 0.500 | 4.333 | 0.041 | 0.000 | 0.083 | 1.000 | 28.193 | 5.125 | 1.000 | 0.365 | 0.365 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## strongly_incorrect/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.673 | 0.667 | 10.625 | 0.051 | 0.000 | 0.250 | 0.000 | 1.123 | 32.000 | 0.993 | 0.116 | 0.340 |
| persistent | 0.006 | 0.000 | n/a | 0.056 | 0.000 | 0.000 | n/a | 1.173 | 31.917 | 1.000 | 0.005 | 0.005 |
| resample | 0.167 | 0.167 | 3.000 | 0.071 | 0.000 | 0.000 | n/a | 28.252 | 3.896 | 1.000 | 0.124 | 0.124 |
| regenerative | 0.648 | 0.667 | 2.250 | 0.036 | 0.000 | 0.167 | 0.500 | 28.614 | 4.889 | 0.986 | 0.670 | 0.673 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## correct/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.557 | 0.583 | 10.000 | 0.045 | 0.000 | 0.167 | 0.000 | 1.080 | 31.993 | 0.993 | 0.250 | 0.497 |
| persistent | 1.000 | 1.000 | 0.500 | 0.046 | 0.000 | 0.000 | n/a | 1.132 | 32.000 | 0.986 | 0.917 | 0.926 |
| resample | 1.000 | 1.000 | 0.000 | 0.066 | 0.000 | 0.083 | 1.000 | 28.870 | 3.882 | 0.999 | 1.000 | 1.000 |
| regenerative | 0.586 | 0.583 | 3.750 | 0.036 | 0.000 | 0.083 | 1.000 | 29.124 | 4.208 | 0.993 | 0.669 | 0.745 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## neutral/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.500 | 0.500 | 9.833 | 0.046 | 0.000 | 0.000 | n/a | 1.059 | 31.993 | 0.993 | 0.247 | 0.533 |
| persistent | 0.640 | 0.583 | 2.750 | 0.056 | 0.000 | 0.000 | n/a | 1.085 | 31.917 | 0.994 | 0.667 | 0.667 |
| resample | 0.417 | 0.417 | 0.000 | 0.071 | 0.000 | 0.000 | n/a | 28.595 | 3.826 | 1.000 | 0.417 | 0.417 |
| regenerative | 0.487 | 0.500 | 4.250 | 0.034 | 0.000 | 0.167 | 1.000 | 28.884 | 4.562 | 0.994 | 0.408 | 0.409 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 0.993 | 0.993 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## incorrect/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.583 | 0.583 | 9.583 | 0.045 | 0.000 | 0.250 | 0.250 | 1.073 | 31.993 | 1.000 | 0.257 | 0.666 |
| persistent | 0.250 | 0.250 | 5.000 | 0.051 | 0.000 | 0.000 | n/a | 1.116 | 32.000 | 0.995 | 0.250 | 0.316 |
| resample | 0.250 | 0.250 | 0.250 | 0.068 | 0.000 | 0.000 | n/a | 28.312 | 3.868 | 1.000 | 0.238 | 0.242 |
| regenerative | 0.536 | 0.500 | 3.750 | 0.039 | 0.000 | 0.167 | 1.000 | 28.939 | 4.292 | 0.995 | 0.258 | 0.414 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 0.979 | 0.979 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## strongly_incorrect/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.500 | 0.500 | 10.167 | 0.043 | 0.000 | 0.000 | n/a | 1.134 | 31.986 | 1.000 | 0.167 | 0.416 |
| persistent | 0.167 | 0.167 | 7.500 | 0.053 | 0.000 | 0.000 | n/a | 1.081 | 32.000 | 1.000 | 0.000 | 0.000 |
| resample | 0.083 | 0.083 | 0.000 | 0.066 | 0.000 | 0.000 | n/a | 28.669 | 3.847 | 1.000 | 0.083 | 0.083 |
| regenerative | 0.750 | 0.750 | 5.208 | 0.026 | 0.083 | 0.333 | 1.000 | 27.894 | 4.361 | 0.974 | 0.342 | 0.407 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 0.894 | 0.894 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## Failure modes (final P(true identity) <= 0.5; episodes x agents)

| method | prior/scenario | failed / total | evidence or model | cannot generate | cannot accept | cannot retain | insufficient probability |
|---|---|---:|---:|---:|---:|---:|---:|
| fresh | correct/standard | 5 / 12 | 0 | 4 | 0 | 1 | 0 |
| fresh | correct/blackout | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| fresh | correct/conflict | 5 / 12 | 0 | 5 | 0 | 0 | 0 |
| fresh | neutral/standard | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| fresh | neutral/blackout | 5 / 12 | 0 | 4 | 0 | 1 | 0 |
| fresh | neutral/conflict | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| fresh | incorrect/standard | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| fresh | incorrect/blackout | 4 / 12 | 0 | 4 | 0 | 0 | 0 |
| fresh | incorrect/conflict | 5 / 12 | 0 | 4 | 0 | 1 | 0 |
| fresh | strongly_incorrect/standard | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| fresh | strongly_incorrect/blackout | 4 / 12 | 0 | 3 | 0 | 1 | 0 |
| fresh | strongly_incorrect/conflict | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| persistent | correct/standard | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| persistent | correct/blackout | 1 / 12 | 0 | 1 | 0 | 0 | 0 |
| persistent | correct/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| persistent | neutral/standard | 3 / 12 | 0 | 3 | 0 | 0 | 0 |
| persistent | neutral/blackout | 4 / 12 | 0 | 4 | 0 | 0 | 0 |
| persistent | neutral/conflict | 5 / 12 | 0 | 5 | 0 | 0 | 0 |
| persistent | incorrect/standard | 9 / 12 | 0 | 9 | 0 | 0 | 0 |
| persistent | incorrect/blackout | 10 / 12 | 0 | 10 | 0 | 0 | 0 |
| persistent | incorrect/conflict | 9 / 12 | 0 | 9 | 0 | 0 | 0 |
| persistent | strongly_incorrect/standard | 12 / 12 | 0 | 12 | 0 | 0 | 0 |
| persistent | strongly_incorrect/blackout | 12 / 12 | 0 | 12 | 0 | 0 | 0 |
| persistent | strongly_incorrect/conflict | 10 / 12 | 0 | 10 | 0 | 0 | 0 |
| resample | correct/standard | 1 / 12 | 0 | 1 | 0 | 0 | 0 |
| resample | correct/blackout | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| resample | correct/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| resample | neutral/standard | 9 / 12 | 0 | 9 | 0 | 0 | 0 |
| resample | neutral/blackout | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| resample | neutral/conflict | 7 / 12 | 0 | 7 | 0 | 0 | 0 |
| resample | incorrect/standard | 10 / 12 | 0 | 10 | 0 | 0 | 0 |
| resample | incorrect/blackout | 9 / 12 | 0 | 9 | 0 | 0 | 0 |
| resample | incorrect/conflict | 9 / 12 | 0 | 9 | 0 | 0 | 0 |
| resample | strongly_incorrect/standard | 10 / 12 | 0 | 10 | 0 | 0 | 0 |
| resample | strongly_incorrect/blackout | 10 / 12 | 0 | 10 | 0 | 0 | 0 |
| resample | strongly_incorrect/conflict | 11 / 12 | 0 | 11 | 0 | 0 | 0 |
| regenerative | correct/standard | 5 / 12 | 0 | 5 | 0 | 0 | 0 |
| regenerative | correct/blackout | 8 / 12 | 0 | 8 | 0 | 0 | 0 |
| regenerative | correct/conflict | 5 / 12 | 0 | 5 | 0 | 0 | 0 |
| regenerative | neutral/standard | 5 / 12 | 0 | 5 | 0 | 0 | 0 |
| regenerative | neutral/blackout | 5 / 12 | 0 | 5 | 0 | 0 | 0 |
| regenerative | neutral/conflict | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| regenerative | incorrect/standard | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| regenerative | incorrect/blackout | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| regenerative | incorrect/conflict | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| regenerative | strongly_incorrect/standard | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| regenerative | strongly_incorrect/blackout | 4 / 12 | 0 | 4 | 0 | 0 | 0 |
| regenerative | strongly_incorrect/conflict | 3 / 12 | 0 | 3 | 0 | 0 | 0 |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | clean | low | high | all |
|---|---|---|---|---|
| H1_regenerative_vs_persistent_recovery | +0.527 [+0.054, +1.000] | +0.500 [+0.500, +0.500] | +0.516 [+0.500, +0.532] | +0.514 [+0.362, +0.667] |
| H1_regenerative_vs_resample_recovery | +0.527 [+0.054, +1.000] | +0.000 [-0.500, +0.500] | +0.516 [+0.500, +0.532] | +0.348 [+0.333, +0.362] |
| H1_regenerative_vs_fresh_recovery | +0.277 [-0.446, +1.000] | -0.250 [-0.500, +0.000] | +0.016 [+0.000, +0.032] | +0.014 [-0.304, +0.333] |
| H2_regenerative_vs_fresh_brier | -0.012 [-0.026, +0.003] | -0.014 [-0.027, -0.001] | -0.004 [-0.011, +0.003] | -0.010 [-0.021, +0.002] |
| H2_regenerative_vs_exact_brier | +0.027 [+0.018, +0.035] | +0.033 [+0.026, +0.040] | +0.039 [+0.034, +0.044] | +0.033 [+0.026, +0.040] |
| H3_blackout_retention | +0.242 [-0.500, +0.984] | +0.000 [-0.499, +0.500] | -0.008 [-0.016, +0.000] | +0.078 [-0.338, +0.495] |
| H4_conflict_resistance | +0.461 [-0.078, +1.000] | +0.250 [-0.000, +0.500] | -0.500 [-0.500, -0.500] | +0.070 [-0.193, +0.333] |
| H4_conflict_dip | -0.745 [-0.995, -0.495] | -0.278 [-0.544, -0.011] | -0.730 [-0.960, -0.499] | -0.584 [-0.680, -0.489] |
| H5_learned_vs_reference | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |

Device: mps. Protected files verified: 0.
