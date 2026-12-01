# Stage 7.5 executed report — evidence-driven belief revision

Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_5/README.md`. Means over scenes (two familiar shapes, agents averaged within scene), conditions pooled unless stated. `reference` is privileged.

Evidence temperatures chosen on validation: [0.03, 0.03, 0.03].

## correct/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.997 | 0.997 | 0.068 | 0.001 | 0.949 | 1.000 | 0.994 | 105.452 | 17.663 | 0.043 | 0.997 | 0.998 |
| persistent | 0.955 | 0.955 | 0.449 | 0.036 | 0.003 | 0.046 | 0.870 | 1.665 | 127.771 | 0.980 | 0.950 | 0.956 |
| resample | 0.963 | 0.964 | 0.032 | 0.058 | 0.003 | 0.036 | 0.885 | 123.465 | 2.242 | 0.989 | 0.964 | 0.965 |
| regenerative | 0.999 | 1.000 | 0.017 | 0.002 | 0.958 | 0.997 | 0.995 | 124.745 | 4.100 | 0.058 | 0.998 | 0.999 |
| exact | 1.000 | 1.000 | 0.000 | 0.001 | 0.959 | n/a | n/a | n/a | n/a | n/a | 0.999 | 0.999 |
| reference | 1.000 | 1.000 | 0.000 | 0.001 | 0.966 | n/a | n/a | n/a | n/a | n/a | 0.999 | 0.999 |

## neutral/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.996 | 0.997 | 0.266 | 0.001 | 0.946 | 0.999 | 0.998 | 105.559 | 17.696 | 0.045 | 0.987 | 0.988 |
| persistent | 0.533 | 0.531 | 3.075 | 0.037 | 0.001 | 0.022 | 0.935 | 1.630 | 127.857 | 0.990 | 0.521 | 0.573 |
| resample | 0.548 | 0.549 | 0.668 | 0.059 | 0.002 | 0.023 | 0.922 | 123.561 | 2.308 | 0.994 | 0.549 | 0.556 |
| regenerative | 0.995 | 0.996 | 0.311 | 0.002 | 0.959 | 0.997 | 0.997 | 124.680 | 4.508 | 0.058 | 0.988 | 0.989 |
| exact | 0.996 | 1.000 | 0.153 | 0.001 | 0.958 | n/a | n/a | n/a | n/a | n/a | 0.989 | 0.990 |
| reference | 1.000 | 1.000 | 0.146 | 0.001 | 0.966 | n/a | n/a | n/a | n/a | n/a | 0.993 | 0.995 |

## incorrect/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.995 | 0.994 | 0.348 | 0.001 | 0.947 | 1.000 | 0.997 | 105.549 | 17.675 | 0.045 | 0.983 | 0.986 |
| persistent | 0.285 | 0.281 | 4.606 | 0.038 | 0.002 | 0.010 | 0.824 | 1.669 | 127.829 | 0.993 | 0.268 | 0.300 |
| resample | 0.308 | 0.308 | 1.074 | 0.059 | 0.001 | 0.009 | 0.750 | 123.116 | 2.381 | 0.997 | 0.291 | 0.297 |
| regenerative | 0.994 | 0.994 | 0.496 | 0.002 | 0.958 | 0.997 | 0.994 | 124.859 | 4.346 | 0.059 | 0.982 | 0.984 |
| exact | 0.994 | 0.993 | 0.369 | 0.001 | 0.958 | n/a | n/a | n/a | n/a | n/a | 0.984 | 0.984 |
| reference | 1.000 | 1.000 | 0.196 | 0.001 | 0.966 | n/a | n/a | n/a | n/a | n/a | 0.990 | 0.992 |

## strongly_incorrect/standard

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.995 | 0.995 | 0.358 | 0.002 | 0.947 | 1.000 | 0.995 | 105.399 | 17.648 | 0.048 | 0.980 | 0.982 |
| persistent | 0.058 | 0.056 | 5.681 | 0.039 | 0.000 | 0.002 | 1.000 | 1.689 | 127.764 | 0.997 | 0.054 | 0.065 |
| resample | 0.075 | 0.075 | 1.072 | 0.059 | 0.001 | 0.002 | 1.000 | 122.645 | 2.410 | 0.997 | 0.074 | 0.075 |
| regenerative | 0.990 | 0.990 | 0.601 | 0.002 | 0.958 | 0.993 | 0.993 | 125.027 | 4.119 | 0.063 | 0.968 | 0.978 |
| exact | 0.991 | 0.990 | 0.333 | 0.001 | 0.958 | n/a | n/a | n/a | n/a | n/a | 0.978 | 0.980 |
| reference | 1.000 | 1.000 | 0.208 | 0.001 | 0.966 | n/a | n/a | n/a | n/a | n/a | 0.987 | 0.989 |

## correct/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.996 | 0.997 | 0.805 | 0.005 | 0.938 | 0.999 | 0.992 | 74.341 | 25.213 | 0.191 | 0.897 | 0.932 |
| persistent | 0.959 | 0.959 | 0.361 | 0.038 | 0.002 | 0.047 | 0.910 | 1.823 | 127.758 | 0.982 | 0.972 | 0.972 |
| resample | 0.964 | 0.965 | 0.067 | 0.058 | 0.001 | 0.032 | 0.932 | 123.483 | 2.510 | 0.988 | 0.960 | 0.960 |
| regenerative | 0.999 | 1.000 | 0.010 | 0.002 | 0.948 | 0.998 | 0.989 | 124.987 | 4.865 | 0.079 | 0.997 | 0.997 |
| exact | 0.999 | 1.000 | 0.000 | 0.002 | 0.949 | n/a | n/a | n/a | n/a | n/a | 0.998 | 0.998 |
| reference | 1.000 | 1.000 | 0.000 | 0.001 | 0.966 | n/a | n/a | n/a | n/a | n/a | 0.998 | 0.998 |

## neutral/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.993 | 0.992 | 1.224 | 0.005 | 0.936 | 0.999 | 0.992 | 74.559 | 25.193 | 0.192 | 0.857 | 0.897 |
| persistent | 0.532 | 0.530 | 3.498 | 0.040 | 0.003 | 0.024 | 0.863 | 1.796 | 127.867 | 0.989 | 0.545 | 0.545 |
| resample | 0.579 | 0.582 | 0.683 | 0.059 | 0.003 | 0.025 | 0.921 | 123.440 | 2.521 | 0.991 | 0.575 | 0.575 |
| regenerative | 0.990 | 0.990 | 0.389 | 0.002 | 0.948 | 0.998 | 0.986 | 124.896 | 5.333 | 0.078 | 0.965 | 0.966 |
| exact | 0.992 | 0.998 | 0.172 | 0.002 | 0.948 | n/a | n/a | n/a | n/a | n/a | 0.977 | 0.977 |
| reference | 1.000 | 1.000 | 0.179 | 0.001 | 0.966 | n/a | n/a | n/a | n/a | n/a | 0.985 | 0.985 |

## incorrect/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.990 | 0.990 | 1.367 | 0.005 | 0.936 | 0.999 | 0.991 | 74.425 | 25.243 | 0.193 | 0.835 | 0.874 |
| persistent | 0.256 | 0.256 | 5.016 | 0.040 | 0.001 | 0.009 | 0.821 | 1.824 | 127.832 | 0.995 | 0.304 | 0.304 |
| resample | 0.281 | 0.278 | 1.056 | 0.059 | 0.001 | 0.010 | 1.000 | 123.220 | 2.605 | 0.996 | 0.292 | 0.292 |
| regenerative | 0.985 | 0.983 | 0.672 | 0.002 | 0.948 | 0.995 | 0.986 | 125.358 | 5.187 | 0.080 | 0.942 | 0.942 |
| exact | 0.986 | 0.983 | 0.362 | 0.002 | 0.948 | n/a | n/a | n/a | n/a | n/a | 0.963 | 0.963 |
| reference | 1.000 | 1.000 | 0.238 | 0.001 | 0.966 | n/a | n/a | n/a | n/a | n/a | 0.978 | 0.978 |

## strongly_incorrect/blackout

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.987 | 0.986 | 1.502 | 0.005 | 0.935 | 1.000 | 0.991 | 74.233 | 25.178 | 0.196 | 0.802 | 0.850 |
| persistent | 0.070 | 0.069 | 6.886 | 0.040 | 0.000 | 0.002 | 1.000 | 1.849 | 127.738 | 0.998 | 0.070 | 0.070 |
| resample | 0.075 | 0.075 | 1.022 | 0.059 | 0.000 | 0.003 | 0.833 | 122.565 | 2.637 | 0.998 | 0.077 | 0.077 |
| regenerative | 0.981 | 0.980 | 0.667 | 0.003 | 0.947 | 0.995 | 0.986 | 125.095 | 4.908 | 0.083 | 0.925 | 0.925 |
| exact | 0.981 | 0.979 | 0.381 | 0.002 | 0.948 | n/a | n/a | n/a | n/a | n/a | 0.942 | 0.942 |
| reference | 1.000 | 1.000 | 0.260 | 0.001 | 0.966 | n/a | n/a | n/a | n/a | n/a | 0.971 | 0.971 |

## correct/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.989 | 0.990 | 5.885 | 0.004 | 0.939 | 1.000 | 0.995 | 103.127 | 17.743 | 0.198 | 0.030 | 0.035 |
| persistent | 0.954 | 0.954 | 0.362 | 0.036 | 0.004 | 0.039 | 0.900 | 1.655 | 127.741 | 0.982 | 0.948 | 0.954 |
| resample | 0.954 | 0.954 | 0.047 | 0.059 | 0.006 | 0.036 | 0.909 | 123.470 | 2.235 | 0.985 | 0.955 | 0.956 |
| regenerative | 0.991 | 0.991 | 0.161 | 0.002 | 0.951 | 0.995 | 0.996 | 124.832 | 4.172 | 0.072 | 0.968 | 0.969 |
| exact | 0.989 | 0.990 | 0.606 | 0.001 | 0.948 | n/a | n/a | n/a | n/a | n/a | 0.893 | 0.893 |
| reference | 0.990 | 0.990 | 0.419 | 0.001 | 0.955 | n/a | n/a | n/a | n/a | n/a | 0.922 | 0.922 |

## neutral/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.989 | 0.988 | 6.008 | 0.004 | 0.938 | 1.000 | 0.994 | 103.304 | 17.783 | 0.197 | 0.020 | 0.025 |
| persistent | 0.535 | 0.536 | 3.392 | 0.037 | 0.003 | 0.027 | 0.963 | 1.664 | 127.867 | 0.989 | 0.470 | 0.507 |
| resample | 0.571 | 0.571 | 0.596 | 0.059 | 0.002 | 0.016 | 0.966 | 123.407 | 2.320 | 0.993 | 0.570 | 0.577 |
| regenerative | 0.987 | 0.987 | 0.598 | 0.002 | 0.949 | 0.992 | 0.990 | 124.909 | 4.526 | 0.074 | 0.933 | 0.935 |
| exact | 0.986 | 0.990 | 0.836 | 0.001 | 0.948 | n/a | n/a | n/a | n/a | n/a | 0.864 | 0.864 |
| reference | 0.990 | 0.990 | 0.525 | 0.001 | 0.955 | n/a | n/a | n/a | n/a | n/a | 0.913 | 0.913 |

## incorrect/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.986 | 0.986 | 6.019 | 0.004 | 0.940 | 1.000 | 0.993 | 103.229 | 17.773 | 0.197 | 0.017 | 0.023 |
| persistent | 0.274 | 0.271 | 4.653 | 0.038 | 0.002 | 0.013 | 0.864 | 1.656 | 127.852 | 0.993 | 0.240 | 0.271 |
| resample | 0.283 | 0.282 | 0.896 | 0.060 | 0.001 | 0.011 | 0.941 | 122.709 | 2.287 | 0.996 | 0.278 | 0.281 |
| regenerative | 0.984 | 0.983 | 0.760 | 0.002 | 0.948 | 0.994 | 0.994 | 125.044 | 4.443 | 0.076 | 0.920 | 0.921 |
| exact | 0.983 | 0.983 | 1.020 | 0.001 | 0.948 | n/a | n/a | n/a | n/a | n/a | 0.847 | 0.847 |
| reference | 0.990 | 0.990 | 0.551 | 0.001 | 0.955 | n/a | n/a | n/a | n/a | n/a | 0.910 | 0.910 |

## strongly_incorrect/conflict

| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fresh | 0.986 | 0.986 | 6.025 | 0.004 | 0.941 | 1.000 | 0.993 | 102.979 | 17.747 | 0.199 | 0.014 | 0.018 |
| persistent | 0.067 | 0.067 | 5.586 | 0.038 | 0.000 | 0.002 | 0.750 | 1.644 | 127.769 | 0.997 | 0.054 | 0.063 |
| resample | 0.059 | 0.058 | 0.824 | 0.059 | 0.000 | 0.003 | 0.800 | 122.742 | 2.375 | 0.998 | 0.060 | 0.061 |
| regenerative | 0.982 | 0.982 | 0.971 | 0.002 | 0.949 | 0.992 | 0.986 | 124.834 | 4.167 | 0.081 | 0.897 | 0.899 |
| exact | 0.980 | 0.979 | 1.141 | 0.002 | 0.948 | n/a | n/a | n/a | n/a | n/a | 0.817 | 0.817 |
| reference | 0.990 | 0.990 | 0.553 | 0.001 | 0.955 | n/a | n/a | n/a | n/a | n/a | 0.907 | 0.907 |

## Failure modes (final P(true identity) <= 0.5; episodes x agents)

| method | prior/scenario | failed / total | evidence or model | cannot generate | cannot accept | cannot retain | insufficient probability |
|---|---|---:|---:|---:|---:|---:|---:|
| fresh | correct/standard | 5 / 1728 | 0 | 0 | 0 | 4 | 1 |
| fresh | correct/blackout | 6 / 1728 | 0 | 1 | 0 | 3 | 2 |
| fresh | correct/conflict | 18 / 1728 | 14 | 0 | 0 | 1 | 3 |
| fresh | neutral/standard | 6 / 1728 | 0 | 0 | 0 | 3 | 3 |
| fresh | neutral/blackout | 14 / 1728 | 1 | 0 | 0 | 4 | 9 |
| fresh | neutral/conflict | 20 / 1728 | 14 | 0 | 0 | 2 | 4 |
| fresh | incorrect/standard | 10 / 1728 | 5 | 0 | 0 | 2 | 3 |
| fresh | incorrect/blackout | 17 / 1728 | 11 | 0 | 0 | 3 | 3 |
| fresh | incorrect/conflict | 24 / 1728 | 22 | 0 | 0 | 1 | 1 |
| fresh | strongly_incorrect/standard | 9 / 1728 | 6 | 0 | 0 | 3 | 0 |
| fresh | strongly_incorrect/blackout | 24 / 1728 | 22 | 0 | 0 | 2 | 0 |
| fresh | strongly_incorrect/conflict | 25 / 1728 | 20 | 0 | 0 | 4 | 1 |
| persistent | correct/standard | 77 / 1728 | 0 | 77 | 0 | 0 | 0 |
| persistent | correct/blackout | 70 / 1728 | 0 | 70 | 0 | 0 | 0 |
| persistent | correct/conflict | 79 / 1728 | 0 | 79 | 0 | 0 | 0 |
| persistent | neutral/standard | 810 / 1728 | 0 | 810 | 0 | 0 | 0 |
| persistent | neutral/blackout | 813 / 1728 | 2 | 811 | 0 | 0 | 0 |
| persistent | neutral/conflict | 801 / 1728 | 10 | 791 | 0 | 0 | 0 |
| persistent | incorrect/standard | 1242 / 1728 | 11 | 1230 | 0 | 1 | 0 |
| persistent | incorrect/blackout | 1286 / 1728 | 22 | 1264 | 0 | 0 | 0 |
| persistent | incorrect/conflict | 1259 / 1728 | 26 | 1232 | 0 | 1 | 0 |
| persistent | strongly_incorrect/standard | 1631 / 1728 | 18 | 1613 | 0 | 0 | 0 |
| persistent | strongly_incorrect/blackout | 1609 / 1728 | 36 | 1573 | 0 | 0 | 0 |
| persistent | strongly_incorrect/conflict | 1612 / 1728 | 36 | 1576 | 0 | 0 | 0 |
| resample | correct/standard | 63 / 1728 | 0 | 63 | 0 | 0 | 0 |
| resample | correct/blackout | 61 / 1728 | 0 | 61 | 0 | 0 | 0 |
| resample | correct/conflict | 79 / 1728 | 0 | 79 | 0 | 0 | 0 |
| resample | neutral/standard | 780 / 1728 | 0 | 780 | 0 | 0 | 0 |
| resample | neutral/blackout | 723 / 1728 | 2 | 721 | 0 | 0 | 0 |
| resample | neutral/conflict | 741 / 1728 | 11 | 730 | 0 | 0 | 0 |
| resample | incorrect/standard | 1195 / 1728 | 6 | 1189 | 0 | 0 | 0 |
| resample | incorrect/blackout | 1247 / 1728 | 27 | 1220 | 0 | 0 | 0 |
| resample | incorrect/conflict | 1240 / 1728 | 24 | 1215 | 0 | 1 | 0 |
| resample | strongly_incorrect/standard | 1599 / 1728 | 18 | 1581 | 0 | 0 | 0 |
| resample | strongly_incorrect/blackout | 1599 / 1728 | 35 | 1564 | 0 | 0 | 0 |
| resample | strongly_incorrect/conflict | 1628 / 1728 | 34 | 1594 | 0 | 0 | 0 |
| regenerative | correct/standard | 0 / 1728 | 0 | 0 | 0 | 0 | 0 |
| regenerative | correct/blackout | 0 / 1728 | 0 | 0 | 0 | 0 | 0 |
| regenerative | correct/conflict | 15 / 1728 | 14 | 0 | 1 | 0 | 0 |
| regenerative | neutral/standard | 7 / 1728 | 0 | 0 | 2 | 3 | 2 |
| regenerative | neutral/blackout | 17 / 1728 | 0 | 0 | 1 | 9 | 7 |
| regenerative | neutral/conflict | 22 / 1728 | 15 | 0 | 1 | 4 | 2 |
| regenerative | incorrect/standard | 10 / 1728 | 9 | 0 | 1 | 0 | 0 |
| regenerative | incorrect/blackout | 30 / 1728 | 24 | 0 | 3 | 3 | 0 |
| regenerative | incorrect/conflict | 29 / 1728 | 26 | 0 | 3 | 0 | 0 |
| regenerative | strongly_incorrect/standard | 17 / 1728 | 17 | 0 | 0 | 0 | 0 |
| regenerative | strongly_incorrect/blackout | 35 / 1728 | 35 | 0 | 0 | 0 | 0 |
| regenerative | strongly_incorrect/conflict | 31 / 1728 | 31 | 0 | 0 | 0 | 0 |

## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)

| id | clean | low | high | all |
|---|---|---|---|---|
| H1_regenerative_vs_persistent_recovery | +0.936 [+0.908, +0.959] | +0.930 [+0.901, +0.955] | +0.930 [+0.901, +0.954] | +0.932 [+0.907, +0.950] |
| H1_regenerative_vs_resample_recovery | +0.924 [+0.897, +0.949] | +0.911 [+0.881, +0.936] | +0.909 [+0.876, +0.937] | +0.915 [+0.888, +0.933] |
| H1_regenerative_vs_fresh_recovery | -0.002 [-0.011, +0.005] | -0.003 [-0.019, +0.007] | -0.008 [-0.033, +0.000] | -0.004 [-0.018, +0.003] |
| H2_regenerative_vs_fresh_brier | +0.000 [-0.000, +0.000] | +0.000 [-0.000, +0.000] | +0.000 [-0.000, +0.000] | +0.000 [-0.000, +0.000] |
| H2_regenerative_vs_exact_brier | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.001] | +0.001 [+0.000, +0.001] | +0.000 [+0.000, +0.001] |
| H3_blackout_retention | +0.423 [+0.377, +0.468] | +0.426 [+0.376, +0.476] | +0.384 [+0.339, +0.430] | +0.411 [+0.384, +0.438] |
| H4_conflict_resistance | +0.415 [+0.368, +0.460] | +0.416 [+0.373, +0.462] | +0.419 [+0.382, +0.455] | +0.417 [+0.389, +0.444] |
| H4_conflict_dip | +0.065 [+0.039, +0.094] | +0.066 [+0.040, +0.096] | +0.075 [+0.048, +0.102] | +0.069 [+0.044, +0.096] |
| H5_learned_vs_reference | -0.009 [-0.037, +0.000] | -0.009 [-0.037, +0.000] | -0.010 [-0.038, +0.000] | -0.009 [-0.037, +0.000] |

Device: mps. Protected files verified: 970.
