# Stage 7.5 executed report — evidence-driven belief revision

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_5/README.md`. Means over scenes (two familiar shapes, agents averaged within scene), conditions pooled unless stated. `reference` is privileged.

Evidence temperatures chosen on validation: [0.01].

## correct/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 0.000 | 0.000 | 0.770 | 1.000 | 1.000 | 27.970 | 5.451 | 0.012 | 1.000 | 1.000 |
| persistent | 1.000 | 1.000 | 0.000 | 0.048 | 0.000 | 0.083 | 1.000 | 1.098 | 31.917 | 1.000 | 1.000 | 1.000 |
| resample | 0.917 | 0.917 | 0.000 | 0.070 | 0.000 | 0.000 | n/a | 31.285 | 1.278 | 1.000 | 0.917 | 0.917 |
| regenerative | 1.000 | 1.000 | 0.000 | 0.001 | 0.749 | 1.000 | 1.000 | 31.125 | 2.264 | 0.053 | 1.000 | 1.000 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## neutral/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 0.000 | 0.000 | 0.721 | 1.000 | 1.000 | 28.125 | 5.361 | 0.013 | 1.000 | 1.000 |
| persistent | 0.500 | 0.500 | 7.083 | 0.049 | 0.000 | 0.000 | n/a | 1.120 | 32.000 | 1.000 | 0.489 | 0.489 |
| resample | 0.467 | 0.500 | 1.833 | 0.068 | 0.000 | 0.000 | n/a | 30.574 | 1.694 | 0.993 | 0.393 | 0.393 |
| regenerative | 1.000 | 1.000 | 0.083 | 0.000 | 0.771 | 1.000 | 1.000 | 31.098 | 2.292 | 0.048 | 1.000 | 1.000 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## incorrect/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 0.000 | 0.000 | 0.737 | 1.000 | 1.000 | 27.866 | 5.549 | 0.015 | 1.000 | 1.000 |
| persistent | 0.333 | 0.333 | 4.500 | 0.051 | 0.000 | 0.000 | n/a | 1.212 | 32.000 | 1.000 | 0.167 | 0.226 |
| resample | 0.750 | 0.750 | 0.500 | 0.068 | 0.000 | 0.000 | n/a | 31.623 | 1.222 | 1.000 | 0.750 | 0.750 |
| regenerative | 1.000 | 1.000 | 0.250 | 0.000 | 0.779 | 1.000 | 1.000 | 30.724 | 2.299 | 0.045 | 1.000 | 1.000 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## strongly_incorrect/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 0.000 | 0.000 | 0.760 | 1.000 | 1.000 | 28.361 | 5.312 | 0.018 | 1.000 | 1.000 |
| persistent | 0.083 | 0.083 | 9.000 | 0.059 | 0.000 | 0.000 | n/a | 1.208 | 32.000 | 1.000 | 0.000 | 0.000 |
| resample | 0.083 | 0.083 | 0.000 | 0.066 | 0.000 | 0.000 | n/a | 29.522 | 1.993 | 1.000 | 0.084 | 0.084 |
| regenerative | 1.000 | 1.000 | 0.167 | 0.001 | 0.746 | 1.000 | 1.000 | 30.056 | 2.347 | 0.069 | 1.000 | 1.000 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## correct/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 0.500 | 0.002 | 0.752 | 1.000 | 1.000 | 21.149 | 8.125 | 0.095 | 0.917 | 0.917 |
| persistent | 1.000 | 1.000 | 0.917 | 0.057 | 0.000 | 0.000 | n/a | 1.077 | 32.000 | 1.000 | 1.000 | 1.000 |
| resample | 1.000 | 1.000 | 0.000 | 0.070 | 0.000 | 0.000 | n/a | 29.952 | 1.535 | 1.000 | 1.000 | 1.000 |
| regenerative | 1.000 | 1.000 | 0.000 | 0.001 | 0.751 | 1.000 | 1.000 | 29.681 | 2.694 | 0.059 | 1.000 | 1.000 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## neutral/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 1.500 | 0.002 | 0.740 | 1.000 | 1.000 | 20.582 | 8.465 | 0.114 | 0.750 | 0.750 |
| persistent | 0.493 | 0.500 | 2.500 | 0.057 | 0.000 | 0.000 | n/a | 1.192 | 32.000 | 1.000 | 0.735 | 0.735 |
| resample | 0.750 | 0.750 | 1.917 | 0.063 | 0.000 | 0.000 | n/a | 29.985 | 1.806 | 1.000 | 0.638 | 0.638 |
| regenerative | 1.000 | 1.000 | 0.083 | 0.001 | 0.731 | 1.000 | 1.000 | 31.098 | 2.542 | 0.050 | 1.000 | 1.000 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## incorrect/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 1.500 | 0.002 | 0.768 | 1.000 | 1.000 | 21.416 | 8.417 | 0.118 | 0.749 | 0.749 |
| persistent | 0.167 | 0.167 | 4.000 | 0.059 | 0.000 | 0.000 | n/a | 1.117 | 32.000 | 1.000 | 0.056 | 0.056 |
| resample | 0.083 | 0.083 | 1.000 | 0.063 | 0.000 | 0.000 | n/a | 31.462 | 1.389 | 1.000 | 0.138 | 0.138 |
| regenerative | 1.000 | 1.000 | 0.083 | 0.001 | 0.760 | 1.000 | 1.000 | 30.338 | 2.681 | 0.072 | 1.000 | 1.000 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## strongly_incorrect/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 2.000 | 0.002 | 0.733 | 1.000 | 1.000 | 20.986 | 8.444 | 0.115 | 0.659 | 0.659 |
| persistent | 0.083 | 0.083 | 0.000 | 0.056 | 0.000 | 0.000 | n/a | 1.120 | 32.000 | 1.000 | 0.161 | 0.161 |
| resample | 0.000 | 0.000 | n/a | 0.066 | 0.000 | 0.000 | n/a | 31.476 | 1.521 | 1.000 | 0.000 | 0.000 |
| regenerative | 1.000 | 1.000 | 0.333 | 0.000 | 0.749 | 1.000 | 1.000 | 30.467 | 2.556 | 0.048 | 0.989 | 0.989 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## correct/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 6.000 | 0.002 | 0.748 | 1.000 | 1.000 | 28.447 | 5.062 | 0.179 | 0.000 | 0.000 |
| persistent | 1.000 | 1.000 | 0.083 | 0.055 | 0.000 | 0.000 | n/a | 1.082 | 32.000 | 1.000 | 1.000 | 1.000 |
| resample | 1.000 | 1.000 | 0.000 | 0.064 | 0.000 | 0.000 | n/a | 30.517 | 1.521 | 1.000 | 1.000 | 1.000 |
| regenerative | 1.000 | 1.000 | 0.000 | 0.000 | 0.739 | 1.000 | 1.000 | 30.889 | 2.347 | 0.026 | 1.000 | 1.000 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## neutral/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 6.000 | 0.002 | 0.725 | 1.000 | 1.000 | 28.236 | 5.285 | 0.180 | 0.000 | 0.000 |
| persistent | 0.588 | 0.583 | 4.000 | 0.049 | 0.000 | 0.000 | n/a | 1.116 | 32.000 | 1.000 | 0.417 | 0.417 |
| resample | 0.500 | 0.500 | 0.625 | 0.066 | 0.000 | 0.000 | n/a | 28.813 | 2.097 | 1.000 | 0.417 | 0.495 |
| regenerative | 1.000 | 1.000 | 0.083 | 0.000 | 0.747 | 1.000 | 1.000 | 30.049 | 2.535 | 0.047 | 1.000 | 1.000 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 0.993 | 0.993 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## incorrect/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 6.000 | 0.002 | 0.743 | 1.000 | 1.000 | 27.901 | 5.542 | 0.179 | 0.000 | 0.000 |
| persistent | 0.167 | 0.167 | 6.500 | 0.053 | 0.000 | 0.000 | n/a | 1.139 | 32.000 | 1.000 | 0.083 | 0.083 |
| resample | 0.333 | 0.333 | 0.250 | 0.068 | 0.000 | 0.000 | n/a | 31.473 | 1.243 | 0.993 | 0.333 | 0.333 |
| regenerative | 1.000 | 1.000 | 0.000 | 0.000 | 0.733 | 1.000 | 1.000 | 30.959 | 2.354 | 0.053 | 1.000 | 1.000 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 0.979 | 0.979 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## strongly_incorrect/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 1.000 | 1.000 | 6.000 | 0.002 | 0.724 | 1.000 | 1.000 | 28.013 | 5.299 | 0.169 | 0.000 | 0.000 |
| persistent | 0.081 | 0.083 | 11.000 | 0.050 | 0.000 | 0.000 | n/a | 1.060 | 32.000 | 1.000 | 0.000 | 0.000 |
| resample | 0.000 | 0.000 | n/a | 0.066 | 0.000 | 0.000 | n/a | 29.628 | 1.785 | 1.000 | 0.000 | 0.000 |
| regenerative | 1.000 | 1.000 | 0.250 | 0.001 | 0.744 | 1.000 | 1.000 | 30.286 | 2.271 | 0.065 | 1.000 | 1.000 |
| exact | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 0.894 | 0.894 |
| reference | 1.000 | 1.000 | 0.000 | 0.000 | 0.750 | n/a | n/a | n/a | n/a | n/a | 1.000 | 1.000 |

## Failure modes (final P(true identity) <= 0.5; episodes x agents)

| method | prior/scenario | failed / total | evidence or model | cannot generate | cannot accept | cannot retain | insufficient probability |
|---|---|---:|---:|---:|---:|---:|---:|
| fresh | correct/standard | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| fresh | correct/blackout | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| fresh | correct/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| fresh | neutral/standard | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| fresh | neutral/blackout | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| fresh | neutral/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| fresh | incorrect/standard | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| fresh | incorrect/blackout | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| fresh | incorrect/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| fresh | strongly_incorrect/standard | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| fresh | strongly_incorrect/blackout | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| fresh | strongly_incorrect/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| persistent | correct/standard | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| persistent | correct/blackout | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| persistent | correct/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| persistent | neutral/standard | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| persistent | neutral/blackout | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| persistent | neutral/conflict | 5 / 12 | 0 | 5 | 0 | 0 | 0 |
| persistent | incorrect/standard | 8 / 12 | 0 | 8 | 0 | 0 | 0 |
| persistent | incorrect/blackout | 10 / 12 | 0 | 10 | 0 | 0 | 0 |
| persistent | incorrect/conflict | 10 / 12 | 0 | 10 | 0 | 0 | 0 |
| persistent | strongly_incorrect/standard | 11 / 12 | 0 | 11 | 0 | 0 | 0 |
| persistent | strongly_incorrect/blackout | 11 / 12 | 0 | 11 | 0 | 0 | 0 |
| persistent | strongly_incorrect/conflict | 11 / 12 | 0 | 11 | 0 | 0 | 0 |
| resample | correct/standard | 1 / 12 | 0 | 1 | 0 | 0 | 0 |
| resample | correct/blackout | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| resample | correct/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| resample | neutral/standard | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| resample | neutral/blackout | 3 / 12 | 0 | 3 | 0 | 0 | 0 |
| resample | neutral/conflict | 6 / 12 | 0 | 6 | 0 | 0 | 0 |
| resample | incorrect/standard | 3 / 12 | 0 | 3 | 0 | 0 | 0 |
| resample | incorrect/blackout | 11 / 12 | 0 | 11 | 0 | 0 | 0 |
| resample | incorrect/conflict | 8 / 12 | 0 | 8 | 0 | 0 | 0 |
| resample | strongly_incorrect/standard | 11 / 12 | 0 | 11 | 0 | 0 | 0 |
| resample | strongly_incorrect/blackout | 12 / 12 | 0 | 12 | 0 | 0 | 0 |
| resample | strongly_incorrect/conflict | 12 / 12 | 0 | 12 | 0 | 0 | 0 |
| regenerative | correct/standard | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| regenerative | correct/blackout | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| regenerative | correct/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| regenerative | neutral/standard | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| regenerative | neutral/blackout | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| regenerative | neutral/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| regenerative | incorrect/standard | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| regenerative | incorrect/blackout | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| regenerative | incorrect/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| regenerative | strongly_incorrect/standard | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| regenerative | strongly_incorrect/blackout | 0 / 12 | 0 | 0 | 0 | 0 | 0 |
| regenerative | strongly_incorrect/conflict | 0 / 12 | 0 | 0 | 0 | 0 | 0 |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | clean | low | high | all |
|---|---|---|---|---|
| H1_regenerative_vs_persistent_recovery | +0.750 [+0.500, +1.000] | +1.000 [+1.000, +1.000] | +1.000 [+1.000, +1.000] | +0.917 [+0.833, +1.000] |
| H1_regenerative_vs_resample_recovery | +1.000 [+1.000, +1.000] | +0.750 [+0.500, +1.000] | +1.000 [+1.000, +1.000] | +0.917 [+0.833, +1.000] |
| H1_regenerative_vs_fresh_recovery | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| H2_regenerative_vs_fresh_brier | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.001] | +0.001 [+0.001, +0.001] | +0.000 [+0.000, +0.001] |
| H2_regenerative_vs_exact_brier | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.001] | +0.001 [+0.001, +0.001] | +0.000 [+0.000, +0.001] |
| H3_blackout_retention | +0.000 [+0.000, +0.000] | +0.500 [+0.500, +0.500] | +0.250 [+0.000, +0.500] | +0.250 [+0.167, +0.333] |
| H4_conflict_resistance | +0.750 [+0.500, +1.000] | +0.250 [+0.000, +0.500] | +0.500 [+0.500, +0.500] | +0.500 [+0.500, +0.500] |
| H4_conflict_dip | +0.005 [+0.005, +0.005] | +0.005 [+0.005, +0.005] | +0.013 [+0.009, +0.016] | +0.007 [+0.006, +0.009] |
| H5_learned_vs_reference | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |

Device: mps. Protected files verified: 0.
