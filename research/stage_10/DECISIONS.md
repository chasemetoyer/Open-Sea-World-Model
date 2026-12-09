# Stage 10 decisions log

This log records every design decision made after the plan was approved and before the protocol is frozen. Each entry
gives the date, what was decided, the development evidence behind it, and what it changes in the approved plan. All
evidence comes from development dives (the training dives, the validation dive `2024-07-09_16-27-15` and the
fish-development dive `2024-07-09_17-04-02`). No sealed dive has been downloaded.

Numbers are copied from the JSON summaries in `research/stage_10/dev/`.

---

## D1 (2026-12-08): the fish-development dive is split into a fitting part and a held-out development part

**This changes the approved partition. The change was made before the freeze, and it is disclosed here and in the
report.**

**The problem.** The approved plan kept `17-04-02` out of all general training. But the eight training dives hold only
560 seabed-in-camera frames, almost all in `17-34-05` (469) and `10-52-25` (91). The camera–sonar link for the seabed,
the main cross-modal channel these data offer, could not be fitted on them. `17-04-02` has 8,988 such frames. The main
sealed test dive `11-16-02` has 1,813.

**The split.** The released `sync.csv` has two lag rows for `17-04-02`. They meet at the video-file boundary,
2024-07-09T15:22:48.3 UTC on the camera clock.

| part | camera time (UTC) | frames | run seconds | 5-s clips | seabed in camera | fish frames | fish boxes | fish tracks |
|---|---|---|---|---|---|---|---|---|
| fitting | 15:04:02 to 15:22:18.3 | 8,559 | 891.7 | see D6 | 5,159 | 233 | 358 | 99 |
| guard (30 s each side) | 15:22:18.3 to 15:23:18.3 | 415 | 45.7 | — | 312 | 16 | 57 | 5 |
| held-out development | 15:23:18.3 to 15:33:58 | 4,747 | 489.3 | see D6 | 3,517 | 178 | 188 | 12 |

**How each part is used:**
- **The fitting part** joins the training dives for every fitted component: the sonar and camera emissions, the
  cross-modal geometric link and the vertical beam calibration. Its fish boxes fit the vertical calibration.
  *[Correction, D14: the fitting part holds no camera–sonar matched fish box (fitting / guard / held-out: 0 / 57 /
  187). Its camera boxes served the camera-event validity gate (D12), and the vertical link was fitted on seabed-tag
  pairs (D12), not on fish boxes.]*
- **The held-out part** is development data. It checks the calibration of the fitted models, runs the cross-modal
  pilot and the power check, and holds the fish checks.
- **The guard** is used by neither part.

**What is not pristine.** The event rules (D2) were chosen on development data that included 300 frames sampled across
the whole of `17-04-02`, before this split. The held-out part is clean for the fitted models, not for the measurement
rules. That is acceptable for development; the confirmatory evidence comes only from the sealed dives.

**Why this boundary.** It is the dive's own natural break: the released synchronization was estimated separately on
each side. It was chosen before any model was fitted. Both sides have ample seabed and fish frames.

---

## D2 (2026-12-08): the fixed measurement functions

These turn raw data into evaluation targets. They contain no fitted model. They are fixed now and frozen with the
protocol. Code: `src/realsea_data.py` (`SONAR_EVENT`, `CAMERA_EVENT`).

**The grid.**
- 30 bearing sectors of 2.5°, over −40° to +35° (the camera's field of view).
- 32 log-spaced range bins over 0.5 to 15 m of true range (the range-scale correction from the card is applied).
- 6 camera elevation bands (rows of the released image).

**Sonar strong-return event.** The cell maximum of the 5×3-smoothed intensity exceeds max(4 × the ping's 10th
percentile, 40 × gain/100).

**Camera structure event.** The cell mean Weber texture, |∇L| / (9×9 local mean L + 0.05), exceeds 0.03. The image is
decoded at quarter scale.

**The evidence:**
- **Sonar candidates were compared by cross-modal covariation.** Each was scored by the Spearman correlation between a
  sector's sonar event count and the camera's lower-band texture, on matched frames minus a half-dive-shifted mismatch.
  The chosen rule scored 0.41 (`17-04-02`), 0.40 (`17-34-05`) and 0.58 (`10-52-25`), and about 0 in open water.
- **Relative per-ping normalizations failed.** Row-median and 30th-percentile thresholds cancelled the extended seabed:
  seabed-tagged pings had fewer events than untagged ones.
- **The camera rule tracks the proxies.** Against the fish-development boxes it gives an AUROC of 0.78. Seabed-tagged
  frames have 15.7–22% events, against 0.3% for untagged frames.
- **A relative camera threshold failed.** Median + 3·MAD per frame would suppress frames dominated by seabed.

**The pre-registered validity check** (plan, "a validity check") is met on development data for both sensors.

Seabed tags and fish boxes are proxies. They are not geometric ground truth (amendment 6).

---

## D3 (2026-12-08): ego-rotation comes from the overlay compass, for every condition

**The rule.** The true heading at sonar time s is the overlay heading at s + 0.1 s. Rotation between events is the
difference of the unwrapped, interpolated heading.

**The evidence.** Bearing registration of consecutive pings was compared against the compass at lags 0–0.6 s.
- Correlation 0.6–0.86.
- Residual 1.3–4.2° per 1-s window.
- 0.1 s fits best, which matches the card's display delay.

**Why the compass, not registration.** Registration would let sonar information into the rotation of camera-only
beliefs. The compass keeps every condition on the same footing.

**Consequences (disclosed):**
- **The compass inherits the camera clock.** It is read off the video overlay, so on the sonar clock it inherits the
  released sync offset, which is uncertain by up to ±0.4 s on assumed-sync dives. The offset-shift curve therefore moves
  the compass together with the camera stream.
- **Its precision is limited.** The compass has 1° steps at about 3 Hz and is median-filtered.
- **Across camera dropouts** of up to 5 s inside a run (D6), it is linearly interpolated.

---

## D4 (2026-12-08): ego-translation is measured, not corrected; the representation is sensor-relative

**The measurement.** On development dives, ego-translation was measured by registering consecutive sonar images in
Cartesian space (5-cm grid, with a rotation search).

| interval | moving dive (`15-51-01`), median | other dives |
|---|---|---|
| 1 s | 0.22 m | about 0 |
| 2 s | 0.46 m | |
| 4 s | 0.73 m | |

**Against the grid.** At 5 m one log-range bin is about 0.53 m wide, so translation within the scoring horizons (≤ 2 s)
stays mostly inside a bin. Over the 2-s ledger half-life (D8) it reaches about one bin in moving segments.

**Decision:**
- No translation registration is added.
- Every representation is called **sensor-relative**: the sonar's frame at the current time, rotation-compensated
  only.
- Results are reported by motion stratum. The stratum is decided from public signals only:
  - **high motion:** the clip's median |turn rate| from the compass exceeds 5°/s, or its |depth rate| exceeds 0.1 m/s
  - **low motion:** everything else, and it is the primary stratum

Horizontal translation is not observable from the logged signals. It enters the strata only through this disclosure.

---

## D5 (2026-12-08): the common clock, the pairing convention and the evidence units

**The clock.** The common clock is the sonar's.

**A frame's time.** A frame's time on it is t_camera − sync_lag_s. The released offset is never tuned.

**The convention, checked on every development frame.** The check is ping_t − (t_camera − lag) = sonar_dt_s.
- The largest gap is 1.1–1.5 ms per dive, which is the released timestamps' millisecond rounding. The tolerance is set
  to 2 ms.
- Every paired ping ID exists in `raw_pings`, at the same time to within 1 ms.

**Each ping enters the evidence once.** Sonar evidence comes only from `pings.npz`, keyed on the real ping ID.
- Frames that share a ping (`sonar_repeat`) add no sonar evidence. That is 432 repeated-ping frames in `13-33-22` and
  165 in `17-04-02`.
- Byte-identical consecutive ping images are merged: there is 1 in all the development dives (`13-33-22`).

---

## D6 (2026-12-08): runs and scoring clips (replaces the plan's 10-s clips cut from released segments)

**The problem.** The released camera segments break at gaps over 0.5 s. `17-04-02` has 159 segments with a median of
6.3 s, so 10-s clips cut from segments would leave 14 in its held-out part and 30 in the validation dive.

**Decision:**
- **The engine runs over runs.** A run is a maximal interval with no camera gap over 5 s and no ping gap over 1 s. Camera
  gaps of 0.5–5 s inside a run are natural camera dropouts. They are counted, and reported separately.
- **The engine restarts at every run.**
- **Scoring clips** are 5-s windows after a 2-s burn-in at the start of each run, separated by 1-s guards.
- **The bootstrap** resamples clips within dives, stratified by dive.

**The released camera gaps are mostly long.** Runs barely merge segments: 155 runs against 159 segments in `17-04-02`.
So the shorter clip is what recovers units. Clips have about 70 pings and 47 frames each.

The decision was made from counts alone, before any engine result.

---

## D7 (2026-12-08): power expectation (written before the freeze, from released metadata only)

**What the measured-sync stratum holds.**
- **Dives:** `11-16-02` (299 s), `12-15-12` (50 s) and `12-17-59` (132 s). By duration, that is roughly 50 + 7 + 21
  5-s clips.
- **The E dives** (`12-15-12`, `12-17-59`) have no seabed-in-camera frames (surface and descent).

**So the cross-sensor primaries rest, in effect, on one dive (`11-16-02`) at one site (D).**
- Their intervals are within-dive intervals.
- They are not evidence of generalization across sites (amendment 7).
- The sealed dives are not reshuffled to change this.

---

## D8 (2026-12-08): the belief's emission structure (decided before any engine result on real data)

**What the first engine did.** A first version made each hypothesis emit events only from its coarse structure: a
surface onset and compact blobs.

**Why it was replaced.** On real data, per-cell events persist from ping to ping far beyond what a few structural
parameters capture, so rotated persistence would beat it almost everywhere. That would say nothing about the world
model.

**The design now:**
- **Structure is a prior over a per-cell latent occupancy** (sonar: sector × range; camera: sector × band).
- **Each hypothesis is scored** by the marginal likelihood of one shared evidence ledger. It marginalizes over the
  occupancy, under the fitted emissions.
- **The ledger** is decayed, rotated with ego-motion, and holds each ping and frame once.
- **Prediction** is from the per-cell occupancy posterior.

**What is preserved.** The model stays generative: structure → occupancy → events can be sampled (amendment 3). The
structural hypotheses matter where evidence is thin:
- a masked sensor
- sectors rotated into view
- the other sensor, through the shared structure

**The baseline this requires.** A structure-free occupancy grid is added: the same ledger and emissions, with a uniform
prior at the fitted occupancy rate. Where evidence is rich and comes from one sensor, the engine is expected to approach
this grid, and that is reported.

**The ledger decays in time, not per observation.** Under time decay a masked sensor's counts fade, so retention after
masking tests the structural memory, not a frozen ledger. The half-life and the mask lengths are fixed on development
dives before the freeze.

---

## D9 (2026-12-08): the validation dive is a weak cross-modal pilot

**The problem.** `16-27-15` has a camera event rate of 1.8% and 186 seabed-in-camera frames.

**Decision.**
- **Cross-modal pilot and power check:** these also run on the held-out part of `17-04-02` (D1).
- **Single-sensor checks:** these use both.

---

## D10 (2026-12-08): model A1 fails its pre-set calibration check (a negative result, kept)

**What was fitted.** A1 and C1 were fitted on the training dives plus the D1 fitting part. Model file
`/data/models/emissions_v1.json` on the Volume, SHA-256 `6530c5aa…`. Summary: `research/stage_10/dev/fit_v1.json`.

**The integrated autocorrelation time of a cell's event series** is 3.97 pings for the sonar and 2.73 frames for the
camera. Consecutive observations are therefore far from independent.

**Held-out checks.** These ran once on the validation dive and once on the D1 held-out part. The scores are one-step
log scores in bits per cell; higher is better.

| data | sensor | base rate | rotated persistence | A1/C1 occupancy grid (2-s half-life) |
|---|---|---|---|---|
| `16-27-15` | sonar | −0.676 | **−0.315** | −0.468 |
| `16-27-15` | camera | −0.206 | **−0.096** | −0.105 |
| `17-04-02` held-out | sonar | −0.977 | **−0.500** | −0.865 |
| `17-04-02` held-out | camera | −0.328 | **−0.121** | −0.191 |

**PIT histograms of 6-ping window counts.** These are 10 bins.

| data | PIT bins |
|---|---|
| `16-27-15` | 62,671 · 61,955 · 61,295 · 62,289 · 64,434 · 65,018 · 64,012 · 66,572 · 70,450 · **115,543** |
| `17-04-02` held-out | 44,875 · 45,047 · 43,459 · 36,258 · 55,379 · 37,887 · 43,111 · 44,675 · 59,476 · **72,653** |

The heavy top bin means cells fire nearly every ping more often than a two-rate mixture allows. That points to rate
heterogeneity between cells, temporal correlation, or both.

The camera PIT (C1) is light in its top bins on validation (11,030 down to 1,342).

**The verdict.** A1 fails its check, so the plan's contingency applies: model A2. A1 and C1 stay in the report as
negative results.

**How A2 will be selected.** A2 is chosen on the fitting data only: the training dives and the D1 fitting part. The
diagnostics are:
- the motion-stratum split of the persistence − grid gap
- a half-life sweep
- rate heterogeneity (three rate classes)
- last-state conditioning, relaxed toward the stationary rate with elapsed time

Each is scored at one step and at the probe horizons. The held-out parts have now been looked at once. They will be
checked once more for the chosen A2, and both the A1 and A2 held-out numbers will be reported.

**Departure from the plan.** The plan described A2 as "a small learned per-cell intensity model with a fitted
temperature". The A2 actually chosen is recorded in D11.

---

## D11 (2026-12-08): model A2, chosen on the fitting data only

**Where it was chosen.** On the training dives plus the D1 fitting part (`research/stage_10/dev/emission_diagnostic.json`;
633 five-second clips). Each variant of the structure-free grid was scored at one step and at forecasts of 0.5, 1 and
2 s. A forecast is made from a copy that sees nothing. The scores are pooled log scores in bits per cell; higher is
better.

| variant | sonar next | sonar ≤0.5 s | sonar ≤1 s | sonar ≤2 s | camera next | camera ≤0.5 s | camera ≤1 s | camera ≤2 s |
|---|---|---|---|---|---|---|---|---|
| rotated persistence | −0.382 | −0.466 | −0.569 | −0.617 | −0.234 | −0.267 | −0.310 | −0.328 |
| A1/C1 (2 classes, H 2 s) | −0.536 | −0.574 | −0.632 | −0.664 | −0.267 | −0.281 | −0.305 | −0.318 |
| 2 classes, H 0.5 s | −0.426 | −0.491 | −0.554 | −0.549 | −0.226 | −0.247 | −0.271 | −0.304 |
| **3 classes, H 0.5 s (A2/C2)** | **−0.371** | **−0.438** | **−0.511** | **−0.541** | **−0.210** | **−0.232** | **−0.266** | **−0.302** |
| 3 classes, H 0.5 s, last state | −0.342 | −0.432 | −0.511 | −0.541 | −0.197 | −0.228 | −0.266 | −0.302 |
| 3 classes, H 0.25 s, last state | −0.316 | −0.410 | −0.524 | −0.645 | −0.198 | −0.236 | −0.324 | −0.398 |

**What dominated:**
- **Staleness.** A 2-s ledger is too slow for a moving vehicle. The half-life sweep favours 0.5 s at the probe
  horizons.
- **Rate heterogeneity.** A third rate class helps at every horizon. For the sonar, at range bin 20 the three classes
  have rates 0.004, 0.50 and 0.97.
- **Temporal correlation.** It matters only at one step. The last-state term helps there (−0.371 → −0.342), relaxes
  with elapsed time as required, and leaves the forecasts unchanged.

**A2/C2.** For each cell there are three latent classes (empty, weak, strong). Their rates and class priors are
fitted:
- **sonar:** per configuration group and range bin
- **camera:** per band

They are fitted by EM on 6-observation windows. The ledger half-life is 0.5 s. A2 is the simplest variant that beats
rotated persistence at every probe horizon on the fitting data (the rule fixed before the diagnostic was read).

**Last-state conditioning is not adopted.** It helps only at one step and at 0.5 s (sonar one-step −0.371 → −0.342, 0.5 s
−0.438 → −0.432), changes nothing at 1–2 s, and would replace the count ledger with a Markov one. The per-class
autocorrelations it would use are small (sonar, range bin 10: 0.015, 0.21 and 0.043 for the three classes).

**The structure prior.** Structure sets the prior over classes. Every hypothesis gives each cell a probability q of
being non-empty:
- **on its structure:** q_in
- **off it:** q_out
- **in its unknown sectors:** the fitted non-empty prior

The non-empty mass q is split between weak and strong in the fitted proportions. So an unknown sector, and the
structure-free grid everywhere, take exactly the fitted class priors. A hypothesis is still scored on the shared ledger
by its marginal likelihood (now over three classes), and predictions use the per-cell class posterior.

**Tempering.** The weights keep the fitted integrated autocorrelation times (sonar 3.97, camera 2.73), read from the
fitted model file. They were measured with each cell's window mean subtracted, so they describe correlation within a
class, not the class's persistence.

**Against persistence (grid alone).** On the fitting data, A2 as a structure-free grid beats rotated persistence at one
step and at every forecast horizon, for both sensors and in both motion strata. That is expected of a short-memory
occupancy grid, and it says nothing yet about structure. Structure and the cross-modal paths are judged on the masked
and cross-modal probes, where the advisor's guard applies: the occupancy posteriors must still respond to the structure
prior, which they can only where the 0.5-s ledger is thin (after masking, at 1–2 s, in cells rotating into view).

**Departure from the plan.** The plan described A2 as "a small learned per-cell intensity model with a fitted
temperature". The A2 chosen instead is a latent-class emission model, picked because the diagnostic located the defects
(staleness and rate heterogeneity; short-lag correlation was found to matter only at one step), and a learned
intensity model would not have addressed them specifically. A1/C1 stay in the code (two classes in the same form), so
the D10 numbers can be replayed.

**Refinement of D4's motion stratum (made before any primary-related result).** As first computed, the per-clip motion
statistics put 598 of 633 fitting clips in the high-motion stratum:
- the frame-to-frame depth gradient is dominated by pressure noise
- the turn rate was the median of an interpolated, whole-degree compass

They are now computed as:
- **turn rate:** the mean absolute 1-s heading change over the clip
- **depth rate:** the absolute slope of a linear fit of depth over the clip

The thresholds (5°/s, 0.1 m/s) are unchanged.

**Held-out check of A2/C2 (run once, after D11 was written; `research/stage_10/dev/fit_v2.json`).** The fitted model
file has sha256 `7115c52daf6f539361e7982ba93b2969e920339bb9c0d33244999db0ac65fbaa`. The tempering is unchanged (sonar 3.97, camera
2.73). The check is scored on the same clips and probes as the diagnostic: validation dive
72 clips, D1 held-out part 44 clips. Bits per cell,
higher is better:

*validation dive (16-27-15)*

| model | sonar next | ≤0.5 s | ≤1 s | ≤2 s | camera next | ≤0.5 s | ≤1 s | ≤2 s |
|---|---|---|---|---|---|---|---|---|
| base rate, A1/C1 | −0.695 | −0.698 | −0.691 | −0.690 | −0.206 | −0.204 | −0.208 | −0.208 |
| A1/C1 grid, H 2 s | −0.475 | −0.518 | −0.576 | −0.624 | −0.104 | −0.106 | −0.125 | −0.125 |
| rotated persistence | −0.319 | −0.389 | −0.474 | −0.531 | −0.095 | −0.111 | −0.136 | −0.138 |
| **A2/C2 grid, H 0.5 s** | −0.299 | −0.365 | −0.438 | −0.481 | −0.082 | −0.092 | −0.118 | −0.138 |

*D1 held-out part*

| model | sonar next | ≤0.5 s | ≤1 s | ≤2 s | camera next | ≤0.5 s | ≤1 s | ≤2 s |
|---|---|---|---|---|---|---|---|---|
| base rate, A1/C1 | −0.976 | −0.975 | −0.976 | −0.975 | −0.282 | −0.288 | −0.275 | −0.263 |
| A1/C1 grid, H 2 s | −0.864 | −0.928 | −1.065 | −1.153 | −0.170 | −0.189 | −0.214 | −0.228 |
| rotated persistence | −0.510 | −0.673 | −0.906 | −1.012 | −0.106 | −0.135 | −0.170 | −0.190 |
| **A2/C2 grid, H 0.5 s** | −0.543 | −0.652 | −0.814 | −0.862 | −0.103 | −0.137 | −0.172 | −0.194 |

- **A2 against A1:** a large gain at every horizon on both parts.
- **A2 against rotated persistence:**
  - **sonar:** A2 is better at every horizon on the validation dive. On the D1 held-out part, persistence is better at
    one step and A2 is better at 0.5–2 s.
  - **camera:** on the validation dive, A2 is better up to 1 s and the two tie at 2 s. On the D1 held-out part, A2 is
    slightly better at one step (by 0.003) and persistence slightly better at 0.5–2 s (by 0.002–0.004).
- **The replay:** the generalized K-class code reproduced the D10 check of A1/C1 exactly (zero difference in every score
  and identical PIT histograms; `v1_replay` in the same file).
- **The motion strata are now balanced:** validation 36 low and
  36 high; D1 held-out 22 low and
  22 high.
- **Remaining misspecification (reported, not fixed):**
  - **sonar:** the PIT of window counts still has a heavy top bin on the validation dive (88 thousand windows, against
    about 67 thousand in a middle bin; A1 had 115 thousand). Runs of returns are longer than three independent
    classes allow.
  - **camera:** C2 predicts more high window counts than the validation dive shows (top PIT bin 1.3 thousand against
    about 10.8 thousand).

---

## D12 (2026-12-08): the camera-event validity gate, the cross-modal link and the structure prior, on fitting data

Written before the job that runs them. Every step uses fitting data only: the training dives and the D1 fitting part.
The validation dive and the D1 held-out part are kept for one pilot with everything fixed.

**1. The camera-event validity gate (the plan's pre-registered check).** The camera structure events must track the
dataset's automated tags and the human fish boxes better than chance. On the D1 fitting part, two comparisons:
- **seabed:** the event rate of the lower three bands, in frames tagged `seabed_in_camera` against untagged frames.
  Each frame contributes its mean over the lower-band cells.
- **fish:** the event rate in cells covered by a fish box, against cells of the same bands in other sectors of the same
  frames. A box maps to cells by its pixel columns (through the released lens model) and its rows.

Each comparison passes if the difference is positive and its 95% cluster-bootstrap interval excludes zero:
- **clusters:** 10-s blocks of frames for the seabed comparison; fish tracks for the fish comparison
- **resampling:** 2,000 resamples, randomized with `PILOT_SEED_10`

If either fails, the sonar→camera direction (P1) is reported as unavailable, and the link is not tuned for it. The
tags and boxes are proxies, not geometric ground truth: they select frames and cells; they are never scored against.

**2. The cross-modal link (a0, a1, sigma, visibility).** It is fitted from frame–ping pairs where both automated tags
mark seabed:
- **pairs:** each frame is paired with its nearest kept ping (duplicate images dropped), and each ping is used once (its
  first frame).
- **the two measurements:** the sonar's altitude comes from the engine's own surface rule (`sonar_surface` on the
  ping's events), and the camera's top band from the engine's own rule (`camera_surface_top` on the frame's events).
- **the fit:** for each visibility on a grid (2, 3, 4, 6, 8, 12 m), a least-squares line of the observed band on the
  geometric band. Pairs whose geometric band is "not visible" are predicted as the bottom edge. The visibility with the
  smallest total squared error is chosen, and sigma is the residual standard deviation there.
- **which dives:** measured-sync fitting dives only (sync `yaw` or `seabed`). The assumed-sync fitting dives (15-09-42,
  13-33-22, 10-52-25) are reported as a robustness row, not used (amendment 1).

**3. Two checks before any sweep:**
- **motion strata:** the per-clip turn and depth-slope values, to check that the two development parts' exact 36/36 and
  22/22 splits are not a units error or values sitting on the thresholds. These are covariates, not outcomes.
- **profile:** one fitting-data run with full, sonar_only, camera_only, grid and persistence, running the forecast and
  deliver probes; seconds per recorded second.

**4. The structure prior (a small sweep).** Settings:
- **off-structure prior:** q_out_scale ∈ {0.1, 0.5, 1.0}, times each column's fitted non-empty prior
- **on-structure prior:** q_in ∈ {0.7, 0.9}
- **sharing:** both sensors take the same value

The setting is chosen on fitting clips only, by the full engine's summed log score over three measures:
- the 1–2 s forecasts of both sensors
- deliver_sonar's camera first-after scores
- deliver_camera's sonar first-after scores

One-step scores are reported but not used.

The advisor's guard is checked and reported for the chosen setting: where the ledger is thin (forecasts at 1–2 s, and
first-after), the structured engine's predictions must differ measurably from the structure-free grid's. That is, the
occupancy posteriors still respond to the structure prior. If the full engine does not beat the grid at those horizons
under any setting, that is reported as a finding, not tuned away.

**Outcomes (`research/stage_10/dev/tune_d12.json`; one Modal job, $0.028).**

*1. Gate: fails on the fish comparison.*
- **seabed:** passes. Lower-band event rate 0.300 in tagged frames against
  0.003 in untagged ones: difference 0.297, 95% interval
  [0.244, 0.352]. That is 5159 and
  3400 frames in 110 ten-second blocks.
- **fish:** fails. Box cells against the same bands elsewhere: difference 0.0055, 95% interval
  [-0.031, 0.039]. That is 358 boxes in
  99 tracks.

So, by the rule above, **the sonar→camera direction (P1) is unavailable as a primary**. What remains true:
- The camera's texture events measure seabed texture.
- At the 2.5° × one-sixth-of-the-image cell size, they do not register the annotated fish.

Sonar→camera scores are still computed (the engine is one model). They are reported only as exploratory and labelled
"not validated for compact structure". The camera→sonar direction (P2) does not depend on this gate.

*2. Link: weak.* It was fitted on 4953 pairs. In practice all of them come from site C:
- the D1 fitting part: 4486 pairs
- 17-34-05: 467 pairs

No other measured-sync fitting dive has frames tagged seabed by both sensors.

The fitted values:
- **a0:** 3.57
- **a1:** 0.36
- **sigma:** 1.32 bands
- **visibility:** 3 m

The observed top band correlates only weakly with the geometric band (r = 0.25). The squared error hardly depends on
the visibility (8,671–8,731 over 2–12 m), so visibility is not identified. The assumed-sync robustness row (adding
10-52-25's 90 pairs) gives a0 = 3.59 and
a1 = 0.35.

The camera→sonar path therefore carries little altitude information: a camera-only surface constrains the sonar onset
only loosely. This is recorded before any cross-modal outcome is computed.

*3a. Motion strata: values are sensible, with no units error and no pile-up at the thresholds.* The two development
parts' exact half splits are a coincidence; the fitting parts split 70/137, 40/110, 59/218 and 49/92. Development
quartiles (turn °/s; depth slope m/s):
- **validation:** turn [0.96, 1.57, 3.48], depth [0.02, 0.06, 0.17]
- **D1 held-out:** turn [1.5, 3.71, 7.29], depth [0.01, 0.04, 0.08]

*3b. Profile.* Seconds of compute per recorded second on Modal, with the forecast and both deliver probes, on 60 s of
the D1 fitting part:
- **full:** 2.55
- **sonar_only:** 1.69
- **camera_only:** 0.44
- **grid:** 0.03
- **persistence:** 0.01

The full engine's lead hypothesis changed 171 times in that minute:
- **reweight:** 88
- **modify:** 60
- **replace:** 18
- **from scratch:** 5

*4. Structure prior (`research/stage_10/dev/sweep_d12.json`; 105 Modal jobs, $1.47 in the ledger).* It ran on 393
fitting clips: the five measured-sync training dives (`15-22-33`, `15-37-26`, `15-51-01`, `17-01-17`, `17-34-05`) and
the D1 fitting part. Every setting is scored on the same 45,531,240 cells. Scores are pooled bits per cell, higher is
better. The objective sums the forecasts at h1–h2 and the first-after scores at 0.5, 1 and 2 s; the table shows the
2-s first-after columns.

| setting | objective | sonar forecast h1 | h2 | camera forecast h1 | h2 | camera first-after 2 s (sonar delivered) | sonar first-after 2 s (camera delivered) |
|---|---|---|---|---|---|---|---|
| structure-free grid | −0.52414 | −0.5399 | −0.5685 | −0.2777 | −0.3086 | −0.3407 | −0.5866 |
| q_out_scale 0.1, q_in 0.7 | −0.56765 | −0.5662 | −0.6179 | −0.2919 | −0.3295 | −0.3877 | −0.7776 |
| q_out_scale 0.1, q_in 0.9 | −0.57047 | −0.5667 | −0.6200 | −0.2984 | −0.3398 | −0.4030 | −0.7881 |
| q_out_scale 0.5, q_in 0.7 | −0.54066 | −0.5534 | −0.5903 | −0.2780 | −0.3056 | −0.3409 | −0.6171 |
| q_out_scale 0.5, q_in 0.9 | −0.54403 | −0.5541 | −0.5934 | −0.2848 | −0.3158 | −0.3616 | −0.6240 |
| **q_out_scale 1.0, q_in 0.7** | **−0.52095** | **−0.5367** | **−0.5654** | **−0.2737** | **−0.3032** | **−0.3371** | **−0.5850** |
| q_out_scale 1.0, q_in 0.9 | −0.52378 | −0.5377 | −0.5686 | −0.2773 | −0.3084 | −0.3533 | −0.5889 |

**Chosen by the rule:** q_out_scale 1.0 and q_in 0.7, for both sensors (setting 4). It has the largest summed
objective.

**The guard holds, narrowly.** These are full minus grid for the chosen setting, on fitting clips:

| measure | full − grid (bits per cell) |
|---|---|
| sonar forecast | +0.0014 (h0), +0.0032 (h1), +0.0031 (h2) |
| camera forecast | +0.0022 (h0), +0.0040 (h1), +0.0054 (h2) |
| sonar with the camera delivered | +0.0012 to +0.0028 by horizon; first-after +0.0022, +0.0027, +0.0016 |
| camera with the sonar delivered | +0.0015 to +0.0025 by horizon; first-after +0.0030, +0.0021, +0.0036 |
| one step (next observation) | +0.0000 (sonar), +0.0004 (camera) |

- **Where the structure acts:** only where the ledger is thin, as designed.
- **How large the gains are:** of the order of the effect floor (0.002 bits per cell).
- **No intervals are given.** This is a selection on fitting data, not a test.
- **Corrected in D14 §7 (added before the freeze).** This sweep ran on the code before the fix of finding A, in which
  every arm predicted withheld events with their own later pitch readings; that favoured the structured settings over
  the grid. The re-run on the fixed code chose the same setting, with smaller margins: +0.0000 to +0.0029 on the
  objective's components, five of them below the floor. The margins above are overstated.

**What the sweep says about structure:**
- **Suppressing occupancy off the structure is harmful.** Every setting with q_out_scale below 1 scores worse than the
  structure-free grid.
- **The chosen setting is at the edge of the swept range.** At q_out_scale 1.0, cells off the structure keep the
  fitted prior, and the structure only raises the occupancy on it, to q_in = 0.7.
- **The optimum may lie beyond the range.** It was not explored, because the sweep was pre-registered.

**Coverage (amendment 5).** This is the share of withheld sonar event cells inside the support of a hypothesis
(posterior P(non-empty) > 0.5), for the chosen setting:

| horizon | any hypothesis with weight > 0.01 | leading hypothesis | grid |
|---|---|---|---|
| h0 | 0.770 | 0.767 | 0.764 |
| h1 | 0.657 | 0.650 | 0.643 |
| h2 | 0.547 | 0.528 | 0.509 |

**Lineage of the chosen setting (lead changes).**
- **reweight:** 6,270
- **modify:** 4,979
- **replace:** 538
- **from scratch:** 29

**Compute.** The full engine took 2.9–3.2 s per recorded second here, with the forecast and both deliver probes. The
profile in 3b had measured 2.55 s on 60 s of data. The guard's estimate assumed 1.5 s, so the sweep cost about twice
its estimate ($1.47 against $0.77). The pilot and confirmatory estimates use measured rates.

---

## D13 (2026-12-08): baselines, partners, effect floors and primaries, fixed before the development pilot

Written before the pilot job exists on the Volume, and before any pilot outcome.

**1. A fitting detail of D11, disclosed here: degenerate classes are merged.** On the camera's three upper bands, EM
returned two classes with the same rate. Classes whose fitted rates differ by less than `MERGE_RATE` = 0.01 are now
merged, and the merged class's prior mass moves to the lower class. A merged column therefore has one non-empty class.
- **Where it applies:** 3 of the 6 camera columns. In the sonar, by group (32 range-bin columns each): m1g0 28, m1g1 6,
  m1g2 2, m2g1 26, m2g2 0, and 2 in the pooled fallback.
- **Which results it affects:** none retroactively. The model checked in D11 (SHA-256 `7115c52d…`) already includes the
  merge; the rule was added while fitting, before the held-out check.

**2. Two baselines added to the plan's list.**
- **Base rate:** each cell's fitted marginal event probability, whatever was observed. It has no memory and no
  structure, and every model must beat it.
- **Late fusion** (the plan's "simple late fusion"): a sonar-only belief and a camera-only belief, each updated by its
  own sensor alone, combined at the output as independent evidence about each cell: logit p = logit p_sonar-belief +
  logit p_camera-belief − logit p_base. There is no shared state, so neither sensor revises the other's belief. Against
  it, the integrated engine's cross-modal gain is the gain from sharing structure, not from seeing two sensors.

**3. Partners for the matched-versus-mismatched controls (amendment 4).** For each probe at time t_p:
- **The window:** [t_p, t_p + 2.5 s), the probe horizon plus the first-after slack.
- **Covariates, all recorded data:**
  - exact: sonar mode (frequency) and gain group
  - continuous: log range setting, the sonar background's 10th and 50th percentiles, the first-return log range (median
    over sectors), depth, camera tilt, camera brightness and contrast, and the compass turn rate
- **The mismatched partner** is the window from the pool, on a 0.5-s grid and wholly inside a run, with the same exact
  covariates and the smallest standardized distance on the continuous ones. A missing value on one side counts as 2 SD.
  If no window has the same configuration, the nearest on the continuous covariates is used, and that share is
  reported.
- **Same-dive partners** are allowed only at least 30 s from t_p.
- **The random partner** is any eligible window, drawn with `PARTNER_SEED_10`.
- **What is delivered:** the partner's stream of the delivered sensor, at its own time offset. The target's other sensor
  stays masked, exactly as in the matched probe.
- **The pool:** the two development parts in the pilot. The confirmatory pool is fixed in the protocol.

**4. Effect floors (Stage 9's verdict rule, copied).** For every log-score contrast, primary or secondary, the floor is
**0.002 bits per scored cell**. A directional label needs an interval that excludes 0 and an estimate at least the floor
from 0. Fewer than 99% of bootstrap replicates defined makes the verdict undefined.

**5. The primaries, fixed now.** The sonar→camera direction (P1) is unavailable (D12). The remaining five candidates are
all primaries:

| primary | contrast | horizon | dives |
|---|---|---|---|
| P2 | camera→sonar: matched − mismatched camera stream, the sonar masked | 0–2 s, summed | measured-sync test dives |
| P3-sonar | sonar retention: full − no memory, sonar masked, camera delivered | first ping after 2 s | all test dives |
| P3-camera | camera retention: full − no memory, camera masked, sonar delivered | first frame after 2 s | all test dives |
| P4-sonar | revision − fresh inference from the latest ping and frame, sonar forecast | 0–2 s, summed | measured-sync test dives |
| P4-camera | the same, camera forecast | 0–2 s, summed | measured-sync test dives |

- **Sync strata:** P2 and P4 depend on camera–sonar alignment, so they use the measured-sync dives, with the
  assumed-sync dives as a pre-registered secondary stratum. P3 is a single-sensor retention measure (plan: "sonar
  forecasting and retention… use all test dives"); its sync strata are reported.
- **The pilot can only remove a primary** that is undefined there (no clips, or fewer than 99% of replicates defined),
  and that is reported. The pilot's estimates and intervals never select, reorder or reshape a primary.

**6. The development pilot.**
- **Data:** the validation dive (all of it) and the D1 held-out part (D9).
- **Everything fixed:** emissions v2 (D11), link v1 (D12), the structure prior chosen in D12 step 4, and every engine
  default.
- **Conditions:** full, sonar only, camera only, no memory, no regeneration, late fusion, grid, persistence and base
  rate, each with the probes listed in `experiments/stage_10_run.py` (`PLAN`).
- **Partners:** as in 3, with the two development parts as the pool.
- **Offset shifts:** the camera stream (and the compass, which is read from the camera overlay) shifted by −0.5 s and
  +1.0 s, for the integrated engine with the forecast and deliver probes. This costs the confirmatory offset-shift curve
  before the freeze. Its points are fixed at the freeze.
- **What the pilot decides:**
  - the confirmatory compute budget, from measured seconds per recorded second
  - whether each primary is defined (5)
  - the projected precision of each primary: the pilot's interval half-width scaled by the square root of the ratio of
    pilot to confirmatory clips. This is reported and changes nothing.
- **What it does not change:** the engine, its parameters, the floors and the primaries. A bug found by the pilot is
  fixed, disclosed and followed by a full re-run of the pilot.

**7. Addendum, before the pilot (after an independent review of D13 and the code).**
- **The offset shift moves the camera stream only.** This supersedes D3's statement that the curve "moves the compass
  together with the camera stream".
  - **Why:** the compass lag was registered against the sonar itself (D3: bearing registration of consecutive pings, best
    at 0.1 s). Shifting the compass too would rotate the sonar ledger with the wrong heading, so the sonar scores would
    fall with no camera→sonar transfer at all. The curve would then mix cross-modal misalignment with compass
    misregistration.
  - **What the curve now measures:** the integrated engine's scores against the camera stream's alignment with the sonar
    and the rotation.
  - Only shifted runs change; every unshifted score is unaffected.
- **Measures added after D13 was first written, declared now as secondary and diagnostic (none is a primary):**
  - **Stream-swap detection.** Each delivered event of the first 0.5 s is scored just before it is delivered (measure
    `<probe>_delivered`): the belief's surprise at the stream it is given.
    - **The contrast:** true minus swapped (mismatched partner) stream, in bits per cell, null 0. Positive means the
      belief finds the true stream less surprising.
    - **The share:** within each clip, whether the true stream scores better than the swapped one (ties one half), null
      0.5.
    - **The limit:** the delivered sensor's own recent history dominates this measure. It shows that a swapped feed is
      noticed, not that the other sensor's belief noticed it, and it is reported that way.
  - **Calibration:** the expected calibration error of every condition, measure and sensor, from 10-bin histograms.
- **Why 0.002 bits per cell.** It is set on the log score's own scale, not carried over from Stage 9's Brier floor:
  - **per observation:** the 30 × 32 sonar cells and 30 × 6 camera cells make it about 1.9 bits per ping and 0.36 bits
    per frame. That is roughly one binary decision per ping.
  - **against the fitting data:** it is 2.6% of the sonar gap between the A2 grid and rotated persistence at ≤ 2 s
    (0.076 bits per cell, D11), and 7.7% of the camera gap (0.026).
- **Bootstrap order.** The confirmatory summary draws every interval from one `BOOTSTRAP_SEED_10` stream, in the
  protocol's order: the primaries, their strata, the secondaries, the shares, then the shift curve. Intervals are
  reproducible because verification uses the same order. They would differ slightly under another order.
- **The lens.** The engine maps camera columns to bearing sectors with the released lens model on every dive. That model
  was fitted partly on the fish-test dive, but on none of the six general test dives. The lens refitted on the
  fish-development dive is used only for the fish checks, where both lenses are reported.
- **Pinned code.** The protocol records the SHA-256 of the analysis code, ingest included (`src/realsea_*.py`,
  `experiments/stage_10.py`, `_cache`, `_eval`, `_fit`, `_tune`, `_run`, `_confirm`), and of the model files. Every
  confirmatory job and every sealed cache build checks them on Modal before it reads anything. The launcher
  (`experiments/stage_10_modal.py`) is not pinned, because the demo is added to it later.
- **Ledger integrity.**
  - The cost guard takes the larger of the local ledger and Modal's own billing report for the Stage 10 app
    (`python3 experiments/stage_10.py --billing`). Leaving out the sweep, which was still running, Modal had billed
    $0.39 against $0.46 in the ledger: the start-up allowance makes the ledger conservative.
  - Launches gather results with exceptions returned, so one failed job cannot hide the others' records.

---

## D14 (2026-12-08): the independent code review, its fixes, pilot v2 and the sweep re-run (before the freeze)

Written after the review and both development pilots, and before the freeze. Nothing here comes from a sealed dive.

**1. The review.** Before the freeze, a separate reviewer (an agent working read-only, given the code and the
documents) reviewed the Stage 10 code and the draft protocol. It reported 23 findings: one that would change a
confirmatory number (A), nine mismatches between the rules and the code, or robustness gaps (B), and thirteen minor
ones (C). Every finding was addressed before the freeze. The table in `PROTOCOL.md` ("Independent code review") lists
each one with its resolution. The review came back while pilot v1 was running. Pilot v1 was left to finish, so that it
would show the size of finding A on development data. Then the findings were fixed, and the pilot was re-run in full
as pilot v2 (D13 §6: "A bug found by the pilot is fixed, disclosed and followed by a full re-run of the pilot"). Pilot
v1 (`dev/pilot_v1.json`, `dev/fish_d1.json`) is kept.

**2. Finding A: vehicle pitch leaked into the probes.**
- **What it was.** The engine reads the vehicle pitch from the sonar's tilt sensor. Pitch sets the vertical geometry
  the structured belief uses for both sensors: where a seabed starts in the sonar's range, and which camera band each
  sonar cell maps to. In a probe, each delivered camera frame carried a pitch reading with it: in a sonar-masked probe,
  the masked sonar's later readings; in a mismatched probe, the partner's. The pitch then re-weighted the whole ledger,
  so a "camera-only" delivery also delivered information from the withheld sonar (or from the partner's). On a
  synthetic same-scene partner whose pitch differs by 2–4°, it produced a false P2 of +0.008 to +0.018 bits per cell.
- **A second path.** Before the fix, every arm also predicted each withheld event with that event's own pitch reading,
  which is later than the probe time. That gave every arm the true future pitch, whatever it was delivered. It does
  not favour the matched arm over the mismatched one. It does favour the conditions that use pitch (every structured
  belief) over those that do not (the structure-free grid, persistence and the base rate). This path was recognised
  after pilot v2, in a pre-freeze check of which earlier results had run on the code before the fix (§7).
- **The fix.** Pitch is read causally (the last reading at or before the time). Every probe copy, in every arm, holds
  it at its probe-time value for every delivered observation and every prediction it is scored on, which closes both
  paths. Vehicle pitch is a partner covariate. A regression test checks that a partner differing only in pitch
  predicts exactly like the true stream, with a positive control, and that P2 is zero for it.
- **The one-step measure** still predicts each incoming ping or frame with that event's own recorded settings, its
  pitch reading included. No stream is masked there, every condition sees the same readings, and no primary uses it.
  It is disclosed.
- **Its size on development data** (pilot v1 against pilot v2). The difference also contains two other fixes that
  change the same contrasts: partners now match on vehicle pitch (finding 1), and the partner stream covers 2.5 s
  instead of 2.0 s (finding 12). So the v1 − v2 difference is the combined effect of the three, not of the leak alone.
  Estimates in bits per cell, with 95% clip-bootstrap intervals where shown:

| contrast | pilot v1 | pilot v2 | v2 − v1 |
|---|---|---|---|
| P2 (camera→sonar, matched − mismatched) | −0.00114 [−0.00252, −0.00007] | +0.00005 [−0.00007, +0.00019] | +0.00119 |
| P2, matched − random partner | +0.00116 [−0.00095, +0.00322] | +0.00017 [−0.00017, +0.00050] | −0.00099 |
| P1 (sonar→camera, exploratory) | −0.00032 [−0.00187, +0.00126] | −0.00145 [−0.00263, −0.00038] | −0.00113 |
| P1, matched − random partner | +0.00190 [−0.00020, +0.00416] | +0.00231 [+0.00025, +0.00452] | +0.00042 |
| P3-sonar | +0.15563 | +0.15551 [+0.11817, +0.20233] | −0.00011 |
| P3-camera | +0.02567 | +0.02540 [+0.01369, +0.03512] | −0.00027 |
| P4-sonar | +0.04044 [+0.02324, +0.05865] | +0.03449 [+0.01792, +0.05254] | −0.00595 |
| P4-camera | +0.04078 | +0.04042 [+0.03027, +0.04885] | −0.00036 |
| full − grid, sonar, h2 | +0.00793 | +0.00423 [+0.00143, +0.00710] | −0.00370 |
| full − grid, camera, h2 | −0.01342 | −0.01592 [−0.02262, −0.01031] | −0.00250 |
| full − persistence, sonar, h2 | +0.09441 | +0.09071 | −0.00370 |
| full − no regeneration, sonar forecast | +0.00280 [+0.00130, +0.00446] | +0.00097 [−0.00037, +0.00237] | −0.00183 |
| full − late fusion, camera delivered, sonar | −0.00092 [−0.00196, +0.00013] | +0.00078 [+0.00009, +0.00161] | +0.00170 |
| full − late fusion, sonar delivered, camera | +0.00896 | +0.01058 [+0.00638, +0.01557] | +0.00162 |

- **What the comparison shows.**
  - **P2 changed sign.** In pilot v1, P2 was negative with an interval excluding 0: the mismatched camera stream
    predicted the withheld sonar better than the true one. That is the opposite sign to the synthetic leak's. In pilot
    v2, P2 is +0.00005 with an interval that includes 0. Which of the three fixes produced v1's negative value is not
    identified. Pilot v2 shows no camera→sonar transfer on development data at this precision.
  - **The structured belief lost part of its sonar advantage.** Full − grid and full − persistence (sonar, h2) fell by
    0.004. That is the direction the second path predicts, since it helped only the conditions that use pitch. P4-sonar
    fell by 0.006, and full − no regeneration by 0.002, to an interval that includes 0: the leak need not have helped
    the continuous belief and its rebuilt or non-regenerating variants equally. These are readings of a combined
    difference, not tests.
  - **Retention barely moved** (P3, under 0.0003).

**3. Pilot v2.** Same data, models, engine parameters and plan as pilot v1 (D13 §6), with the review's fixes. It gave
116 clips (58 low-motion, 58 high-motion) from 849.5 s of runs, in 33 jobs, and none failed. The primaries, in bits per
cell (development results, not evidence):

| primary | estimate [95% clip bootstrap] | low motion | high motion | run blocks (44 runs) |
|---|---|---|---|---|
| P2 | +0.00005 [−0.00007, +0.00019] | −0.00005 [−0.00023, +0.00013] | +0.00015 [−0.00004, +0.00035] | [−0.00007, +0.00020] |
| P3-sonar | +0.156 [+0.118, +0.202] | +0.235 [+0.168, +0.305] | +0.074 [+0.045, +0.105] | [+0.083, +0.225] |
| P3-camera | +0.025 [+0.014, +0.035] | +0.036 [+0.028, +0.046] | +0.015 [−0.008, +0.031] | [+0.008, +0.039] |
| P4-sonar | +0.034 [+0.018, +0.053] | +0.069 [+0.042, +0.095] | +0.001 [−0.018, +0.021] | [+0.008, +0.060] |
| P4-camera | +0.040 [+0.030, +0.049] | +0.051 [+0.044, +0.058] | +0.030 [+0.011, +0.044] | [+0.026, +0.053] |

- **By dive** (validation dive `16-27-15`, then the D1 held-out part): P2 +0.00008 and +0.00002; P3-sonar 0.189 and
  0.098; P3-camera 0.037 and 0.007; P4-sonar 0.051 and 0.005; P4-camera 0.052 and 0.022.
- **Motion matters.** The gains of memory and of continuous revision are largest in the low-motion stratum. Under high
  motion, P4-sonar is about zero and P3-camera's interval includes 0. The representation is sensor-relative and
  corrects rotation only (D4), so this is the expected direction.
- **The run blocks** (resampling whole runs) widen every interval, but none of the four that excluded 0 comes to
  include it.
- **Other v2 results.**
  - The full engine beat late fusion when the sonar was delivered and the camera predicted (+0.011), and by a margin
    below the floor in the other direction (+0.0008).
  - Against single-sensor beliefs, which never see the other sensor: +0.112 (camera predicted) and +0.216 (sonar
    predicted).
  - Sonar retention: +0.012 against the grid and +0.103 against persistence.
  - Stream-swap detection: +0.058 for the camera stream (true stream less surprising in 72% of clips) and +0.250 for
    the sonar stream (94%).
  - The offset shifts (unshifted minus shifted): under 0.0001 for the sonar scores at both shifts, consistent with P2
    near zero, and −0.004 (−0.5 s) and +0.003 (+1 s) for the camera scores, with intervals including 0.
  - Lineage of the full engine: the leading hypothesis changed 2,638 times, by reweight 1,259, modify 1,223, replace
    146 and from scratch 10.
  - Natural camera dropouts: one per dive (0.52 s and 0.75 s).

**4. What pilot v2 decides (D13 §6), and nothing else.**
- **Defined primaries:** every primary, with all 2,000 replicates defined.
- **Compute:** 11.78 container-seconds per recorded second for the unshifted plan, and 2.74 and 2.44 for the two
  shifted plans. The protocol's estimates use 11.78 and 2.74.
- **Chunks:** one job per 100 s of scored runs, rounded up per dive. Runs are never split.
- **Projected precision** (the pilot's half-width × √(pilot clips / confirmatory clips); reported, changes nothing):
  P2 0.00016, P3-sonar 0.027, P3-camera 0.0068, P4-sonar 0.021, P4-camera 0.011.
- **The confirmatory estimate:** about $1.6 per run ($1.8 with the guard's margin), and the same for its verification.

**5. Decisions taken with the review (before pilot v1's outcome was read).**
- **Motion strata (finding 7).** D4 called the low-motion stratum "the primary stratum", but D13 fixed every primary
  over all clips of its dives. The primaries stay as D13 fixed them. Each is also reported in the low-motion and
  high-motion strata, as a pre-registered secondary stratum.
- **Dependence between clips (finding 10).** Clips inside a run share the engine's state (the belief carries over the
  1-s guard), and a clip's last probe scores events up to 2.5 s ahead, across the guard. So adjacent clips are not
  independent. The clip bootstrap stays the primary interval (D13). Each primary is also reported with a run-level
  block bootstrap that resamples whole runs within dives, as a sensitivity analysis.
- **Per-dive intervals (finding 18).** A per-dive interval is given only for a dive with at least 5 clips. The rule
  that fewer than 99% of defined replicates makes a verdict undefined cannot fire for these contrasts: a contrast keeps
  only clips scored in both conditions, so every replicate is defined. The rule is kept, and disclosed.

**6. The lens refit (finding 5).**
- Finding 5 said the lens refit used the held-out part. The planned fix was to refit on the fitting part only, but
  that proved impossible: the D1 fitting part holds no camera–sonar matched fish box (fitting / guard / held-out: 0 /
  57 / 187). Pilot v2's fish file (`dev/fish_d1_pilot_v2.json`) therefore has no refit. Left so, the sealed fish check
  would have failed after the freeze for want of one.
- So the refit uses the held-out part's 105 simultaneous boxes (|gap| ≤ 0.1 s), as in pilot v1: hfov 75.25°, cx 936,
  k 0.17, median residual 0.58° (`dev/fish_d1_refit_heldout.json`). The held-out checks under the refit are labelled
  in-sample. The refit never saw the fish-test dive, and that is what it is for: the released lens was fitted partly on
  that dive.
- Only the fish check was re-run (10 s on one container). No engine table depends on it, because the engine uses the
  released lens everywhere.
- D1's text is corrected where it implied that the fitting part's fish boxes fitted the vertical calibration.

**7. The structure-prior sweep, re-run on the fixed code** (`dev/sweep_d12_v2.json`; 105 Modal jobs, $1.58 in the
ledger). The D12 sweep ran on the code before the fix of finding A, in which every arm predicted withheld events with
their own later pitch readings (§2). That path favours the structured settings over the structure-free grid, and D12's
rule compares them. So the sweep was re-run unchanged on the fixed code before the freeze: the same 393 fitting clips,
the same 45,531,240 cells and the same settings. The first run (`dev/sweep_d12.json`) is kept. Summed objective, bits
per cell:

| setting | first run | re-run |
|---|---|---|
| structure-free grid | −0.52414 | −0.52414 |
| q_out_scale 0.1, q_in 0.7 | −0.56765 | −0.56746 |
| q_out_scale 0.1, q_in 0.9 | −0.57047 | −0.56985 |
| q_out_scale 0.5, q_in 0.7 | −0.54066 | −0.54184 |
| q_out_scale 0.5, q_in 0.9 | −0.54403 | −0.54486 |
| **q_out_scale 1.0, q_in 0.7** | **−0.52095** | **−0.52156** |
| q_out_scale 1.0, q_in 0.9 | −0.52378 | −0.52380 |

- **The rule picks the same setting:** q_out_scale 1.0 and q_in 0.7 (setting 4), with the same ranking of all seven
  rows. Pilot v2 ran with it, so pilot v2 stands, and no third pilot is needed.
- **The grid's scores are identical in both runs.** The grid does not use pitch, so the fix could not change it. That
  is what the leak's mechanism predicts.
- **The margin over the grid shrank,** from 0.0032 to 0.0026 bits per cell on the summed objective. The chosen
  setting, minus the grid, in the re-run (first run in brackets):

| measure | chosen − grid (bits per cell) |
|---|---|
| sonar forecast | +0.0011 (h0), +0.0025 (h1), +0.0029 (h2) [+0.0014, +0.0032, +0.0031] |
| camera forecast | +0.0012 (h0), +0.0019 (h1), +0.0027 (h2) [+0.0022, +0.0040, +0.0054] |
| sonar, camera delivered | +0.0011 to +0.0024 by horizon; first-after +0.0020, +0.0025, +0.0009 [+0.0012 to +0.0028; +0.0022, +0.0027, +0.0016] |
| camera, sonar delivered | −0.0009 to +0.0011 by horizon; first-after +0.0018, +0.0000, +0.0016 [+0.0015 to +0.0025; +0.0030, +0.0021, +0.0036] |
| one step (next observation) | +0.0000 (sonar), +0.0002 (camera) [+0.0000, +0.0004] |

- **The guard, re-read.** Every one of the ten objective components still matches or beats the grid, by +0.0000 to
  +0.0029, but five of them now fall below the 0.002 effect floor. The camera margins shrank most: the fix removed about
  half of each camera forecast margin (46–54%), and from 39% to all of each camera margin with the sonar delivered. With
  the sonar delivered, the camera predictions sit within 0.002 of the grid's at every horizon, and in the (1, 2] s bin
  slightly below it (−0.0009, a measure outside the objective). So on fitting data the structural
  hypotheses add little to the structure-free grid's predictions. That is reported as a finding; nothing was tuned on
  it.
- **Coverage** of the withheld sonar events by any hypothesis with weight above 0.01: 0.7705, 0.6579 and 0.5497 at h0,
  h1 and h2 (the leading hypothesis alone: 0.7669, 0.6500, 0.5295), against the grid's 0.7638, 0.6430 and 0.5093.

**8. Checks before the freeze (development or synthetic data only).**
- **The sealed set, from the released metadata.** The assumed-sync dive `12-37-33` holds 0.7 s of recording (8
  frames). That is shorter than one burn-in and one clip, so it yields no clip. The assumed-sync stratum therefore rests
  on two dives, and the all-dives scope on five. A 0.63-s window of the validation dive (7 frames, 12 pings) was run
  through the cache summary, partner selection and the engine, unshifted and shifted (`dev/short_dive_check.json`). It
  gave zero runs and zero clips, and nothing failed.
- **Numerics.** The same numpy computations ran on 8 Modal containers (`dev/numerics_check.json`). All of them
  presented the same CPU flags (AVX2 and FMA, no AVX-512, no CPU model name) and gave identical results. So the check
  saw one hardware presentation, and it does not show stability across CPU types. Each confirmatory job report
  records its container's CPU flags and numpy features, and the verification reports every difference with its size.
- **One thread.** After pilot v2 the Modal image pins BLAS and OpenMP to one thread, so the confirmatory run and its
  verification share one summation order. The pilot ran without the pin.
- **Run length.** A run is never split across jobs, so the longest run sets a job's length. The confirmatory and
  verification functions allow 24 hours.

**9. Pinned code changed after pilot v2.** `experiments/stage_10_confirm.py` changed after pilot v2, before the
freeze. The job reports gained the numerics fields; the verification reports the size of every difference; and the
fish check takes the refit described in §6. The pilot does not run this file's confirmatory functions, and none of the
changes alters a table or a summary number of the engine.

**10. Found while the protocol was filled in, and in a rehearsal.**
- **The unresolved share.** The draft protocol listed "the unresolved share" among the lineage measures, but the
  evaluation never aggregated the engine's unresolved flag. The flag stays in the demonstration. The measure was
  removed from the protocol, rather than added to the pinned code after the pilot.
- **A rehearsal of the confirmatory pipeline.** The pilot runs the evaluation's own summary, not the confirmatory one.
  So the confirmatory summary was rehearsed on two synthetic 14-s dives named as one measured-sync and one assumed-sync
  test dive (no SOVIS data), with the full plan, the frozen primaries and all six offset shifts. Every primary, sync
  stratum, secondary, share and shift-curve point, the motion strata (an empty stratum is reported as undefined), the
  run blocks and the partner reports came out.
- **What it found.** The demonstration's selection rule read the job reports stored beside the per-clip tables as if
  they were tables, and failed. It now reads only the per-clip tables, and a regression test covers it. The rehearsal
  also showed that one shared axis hid P2's interval next to P3's. The figures now give each primary its own panel and
  scale, and the secondaries a symmetric-log axis that is linear within the effect floor. Neither file is pinned.

---

## D15 (2026-12-08): after the freeze: the sealed fetch, the confirmatory run, and what reading it found

Written after the freeze and appended after the 60,533 bytes of this log that `protocol.json` records
(`decisions_at_freeze`). Nothing above this entry was edited after the freeze. Nothing here changed an analysis number:
every change below is to an unpinned file (the demonstration, its launcher, the figures, the tests).

**1. The freeze.** `protocol.json` was written on 2026-12-08 at 18:31:45 (UTC−5), SHA-256 `b5870194…`
(`protocol_sha256.txt`), before any sealed file was downloaded. It binds the pinned analysis code and model files, both
pilots, both sweeps, the fish-development checks, the protected snapshot, `PROTOCOL.md` (whole file) and this log's first
60,533 bytes. The last two bindings were added to the (unpinned) freeze script just before the freeze, so that the
human-readable protocol is checkably frozen as well as the machine-readable one.

**2. The sealed fetch** (`research/stage_10/sealed_fetch.json`; $0.07). 29 files, 7.69 GB, straight into the Modal
Volume; every file over 1 MB matched its Git LFS digest. The seven sealed caches were built in confirmatory mode under
the frozen digest. Every file was already in time order, and no repeated row was dropped.

| dive | sync | pings | frames | scored runs | scored seconds |
|---|---|---|---|---|---|
| `11-16-02` | measured (seabed) | 4,266 | 2,713 | 8 | 276.4 |
| `12-15-12` | measured (yaw) | 863 | 496 | 1 | 49.5 |
| `12-17-59` | measured (yaw) | 1,915 | 1,144 | 3 | 123.9 |
| `12-20-22` | assumed | 4,550 | 2,814 | 6 | 294.5 |
| `12-37-33` | assumed | 9 | 8 | 0 | 0.0 |
| `13-04-17` | assumed | 11,689 | 8,098 | 24 | 816.8 |
| `17-35-22` (fish) | measured (seabed) | 2,481 | 1,560 | 7 | 133.2 |

As D14 §8 predicted, `12-37-33` yields no clip.

**3. The confirmatory run** (`results/stage_10/confirm_v1_summary.json`). 133 jobs, not the 147 the protocol
estimated: the launcher sizes chunks from the scored-run seconds that the sealed fetch recorded (19 chunks), and the
protocol's estimate had used the released durations (21). None failed. They used 44,998 container-seconds and cost
$1.40 in the ledger, against the guard's estimate of $1.46. The unshifted plan took 12.79 container-seconds per recorded
second (the pilot: 11.78), and the six shifts 2.44–2.83. The run gave 234 clips: 69 from the measured-sync dives (42,
8 and 19) and 165 from the assumed-sync dives (46 and 119); 86 low-motion and 148 high-motion.

**4. Precision fell short of the projection.** The run gave fewer clips than projected (69 measured-sync clips against
about 77; 234 against about 287 over all dives), and every interval came out wider than D14 §4 projected:

| primary | projected half-width | observed half-width | ratio |
|---|---|---|---|
| P2 | 0.00016 | 0.0018 | 11.2 |
| P3-sonar | 0.027 | 0.040 | 1.5 |
| P3-camera | 0.0068 | 0.0106 | 1.6 |
| P4-sonar | 0.021 | 0.037 | 1.7 |
| P4-camera | 0.011 | 0.017 | 1.6 |

P2's projection came from the development dives, where the per-clip camera→sonar contrast barely varied. On the test
dives it varies far more, mostly on `11-16-02` (its within-dive interval spans −0.0032 to +0.0027). So P2 is much less
precise than planned: it detects no difference, and it cannot exclude effects up to about the effect floor (the
run-level interval reaches +0.0021).

**5. Found while reading the results (descriptive; nothing was re-run on the sealed data).**
- **Persistence beats the engine where the scene holds still.** On the measured-sync dives, repeating the last ping
  forecasts the sonar 1–2 s ahead better than the engine does (full − persistence −0.42 [−0.54, −0.32]). That comes
  from `11-16-02` (−0.70) and `12-15-12` (−0.11); on `12-17-59` and `13-04-17` the engine beats persistence (+0.056
  and +0.097). The same dive, `11-16-02`, gives the largest P3-sonar and P4-sonar gains (+0.96 and +0.37). An untested
  explanation: the ledger's 0.5-s half-life lets the belief relax toward the prior over 1–2 s, which a static scene
  punishes. Adaptive decay is a roadmap item; it was not tried here.
- **The offset-shift curve has a confound.** Runs are cut on the unshifted clock, so a shift moves camera frames out
  of each run at one end (the start for a positive shift, the end for a negative one), and a shifted run delivers up to
  |shift| s less camera evidence there. The curve therefore mixes misalignment with slightly less camera evidence at
  run edges. On the measured-sync dives every shift made the sonar forecast slightly better (+0.0007 to +0.0022 bits
  per cell); that fits the null P2, but the edge effect could also produce it. It is reported as described, not
  tested.
- **Missing covariates.** The workers logged numpy "All-NaN slice" warnings, as the pilots did. The first-return
  covariate is NaN for a ping with fewer than four sectors holding a return, by design, and the partner distance counts
  a value missing on one side as a fixed mismatch and on both sides as 0 (D13 §3). Nothing failed. All 1,170 partner
  probes matched the exact configuration keys, and the partner selection, recomputed in each of the 19 unshifted
  jobs, came out identical in all of them.
- **Fish timing.** All 61 matched fish boxes on the fish-test dive fall in the "far" stratum: their frames sit 1.04 to
  1.35 s from their pings (the join by ping ID reproduces the released `sonar_ping_dt_s` within 0.034 s). No box is
  paired or near. So their bearing residuals (median absolute 4.3° with the released lens, 5.3° with the refit lens)
  include more than a second of vehicle motion and are not a calibration measure. The released lens was fitted partly
  on this dive, so its figure is in-sample; the refit's is the independent one.

**6. Changes after the freeze (unpinned files only).**
- **The demonstration build failed on a display label.** An object whose uncalibrated band interval lay wholly
  outside the image gave an empty band slice. Such an object is now labelled "inferred, outside the camera image", and
  an object beyond the sonar grid is labelled inferred instead of borrowing the grid's edge bin. A regression test
  covers both. The rebuild repeated the (deterministic) selection.
- **Two caveats were added to the demonstration page.** The sequences are chosen at the extremes of the per-clip
  gains, so an extreme clip is not a typical effect. And a line written from the run's own numbers gives two baseline
  contrasts (persistence for the sonar forecast, the structure-free grid for the camera forecast), because P3 and P4
  compare the engine only with its own ablations.
- **The demonstration's selection.** All three sequences come from `11-16-02`, among 19 low-motion measured-sync
  candidate clips. The camera→sonar clip's gain is +0.0076 bits per cell and the failure clip's −0.0040; the exploratory
  sonar→camera clip's is +0.0105.
- **A test now fails, and stays failing.** The earlier-seed scan (`test_no_earlier_seed_in_stage_10_files`) flags
  `results/stage_10/confirm_v1_summary.json`. Two numbers in it, a cell count and the decimal digits of one score,
  happen to equal seed values used in earlier stages. Neither is a seed: Stage 10's seeds are its own `*_SEED_10`
  constants, used by name, and the other two seed tests pass. The test is left unchanged and its failure disclosed,
  like Stage 9.1's historical one.

**7. The verification, a post-hoc diagnostic, and corrections to this entry.**
- **The verification failed its exact rule on 15 of 133 jobs** (`results/stage_10/confirm_v1_verify.json`; 48,288
  container-seconds, $1.49). It re-ran every confirmatory job on fresh containers, and none failed. 118 tables were
  identical. The 15 that were not are two of the 19 unshifted jobs (`12-15-12` chunk 0 and `13-04-17` chunk 4), which
  feed the primaries and secondaries, and 13 of the 114 offset-shift jobs.
  - In every differing job the runs, clips, motion strata, parameters, camera dropouts and recorded seconds matched,
    and so did the partners in the two unshifted jobs. Only the engine's outputs differed: the score tables and
    calibration bins in all 15, the lead changes in 3, and the counts of created hypotheses in 4.
  - Seven differ only at rounding level: at most 1e-6 bits in one table entry, which is a clip's summed log2 score for
    one condition, measure, sensor and horizon. The other eight differ by 0.04 to 121 bits in one entry, and three of
    them also by one or two lead changes.
  - All 15 ran on hosts without AVX-512, where their stored runs had AVX-512. The instruction set of the 118 identical
    re-runs was not recorded.
  - This is consistent with last-bit differences in vectorized arithmetic flipping near-ties in pruning. The pre-freeze
    numerics check could not rule that out, because it saw one hardware presentation (D14).
  - The summary and the fish checks, recomputed from the stored tables, were identical. That shows only that the
    summary is deterministic given the tables.
  - `PROTOCOL.md`'s "every run replays bit for bit" therefore does not hold across instruction sets. `PROTOCOL.md`
    stays as frozen, and the README qualifies the claim.
- **A post-hoc diagnostic** (`results/stage_10/confirm_v1_isa_diagnostic.json`; $0.09; `isa_diagnostic` in the
  launcher, with its rule fixed in the code before it ran). It re-ran the two differing unshifted jobs, each under
  numpy's default dispatch and under an AVX2-level one.
  - Both containers landed on AVX2-only hosts, where the AVX2-level setting changes nothing. So the diagnostic did not
    test whether an AVX-512 host reproduces the stored tables.
  - On those hosts, all four runs reproduced the verification's recorded differences exactly: the same differing fields
    and the same largest differences. The AVX2 result is therefore repeatable.
  - As the rule required, the primaries were then recomputed with the two AVX2 tables in place of the stored ones. No
    pooled estimate or interval bound moved by more than 7e-7 bits per cell (the largest, P3-camera on the
    measured-sync dives, moved by 6.8e-7), no per-dive value by more than 6e-6, and no verdict changed. In the same
    container, the primaries recomputed from the stored tables equal the recorded ones exactly.
  - The 13 differing shift jobs' effect on the offset-shift curve was not computed.
- **Corrections to §5 and §6:**
  - §5's first heading, "where the scene holds still", goes beyond the run. The motion strata measure the vehicle's
    turning and depth change, and they do not separate the dives where persistence wins from those where it loses. All
    8 clips of `12-15-12` are high-motion. `11-16-02` has 19 low-motion and 23 high-motion clips. On `13-04-17`, where
    the engine beats persistence, 60 of the 119 clips are low-motion. How much the sonar scene changed was not measured.
    The finding is that persistence beats the engine's sonar forecast on two of the five scored dives, with intervals
    excluding 0. The half-life explanation stays untested, and on both development dives the engine had beaten
    persistence (pilot v2: +0.09 [+0.08, +0.10] bits per cell).
  - §5 did not report one reversal. P4-sonar on the assumed-sync dive `12-20-22` is −0.015 [−0.029, −0.001] (46
    clips). That dive is outside P4's primary scope, and this is the only per-dive estimate of a primary, in any
    stratum, whose interval excludes 0 against the engine. On `13-04-17`, P4-sonar is +0.189.
  - §6's failure-clip gain is −0.0041 bits per cell (−0.00405), not −0.0040.
- **The demonstration** was changed in two ways, by rewriting only its page summary (`demo --page-only`, twice,
  $0.001). The selection and the sequence data are unchanged.
  - **The synchronization caveat** said the clock offsets came from the dataset's yaw alignment. The three sequences
    come from `11-16-02`, whose offset was estimated from the seabed, so the caveat now names both methods and the
    sequences' own.
  - **A verification caveat** was added, written from this verification's own record.

  The demonstration's replays ran on hosts whose instruction set was not recorded, and they were not compared with the
  confirmatory tables, so on those clips they may differ slightly from the confirmatory run.
- **Where these points came from:** a read-only cross-check of the write-up against the summary files, made after the
  confirmatory run. It found every number in the README's results tables equal to the summary.

## D16 (2026-12-08): after the report: a five-panel demonstration and a cross-modal bottleneck diagnostic (post hoc)

**Why.** The user reviewed an exported copy of the deployed demonstration and asked for two things:
1. **A visualization that shows the internal world** instead of describing it. Five simultaneous panels: optical
   perception, acoustic perception, the internal world, imagination (the top three competing hypotheses) and belief
   revision (before and after each observation). Distinct colours for measured optical evidence, measured acoustic
   evidence, inferred structure and unresolved regions.
2. **An investigation of why no cross-modal transfer was detected.** Is it the dataset's calibration limits,
   synchronization, the perception encoders, the observation models, or the internal representation?

Both are post hoc. Nothing here changes a confirmatory number, a frozen file or the engine, and the sealed test dives
are not re-analysed. Every rule below is fixed before any of it runs. The expected cost is about $2.

### 1. The demonstration (display only)

- **What is drawn:** only the engine's own state at each step, its predictions, and the recorded observations.
  - The state is the `Hyp` fields: the plane, compact objects with their uncalibrated band intervals, unknown sectors,
    weights and lineage.
  - The engine has no shadow model and no object shape, so no shadows, no anatomy and no generated images are drawn.
- **Per-hypothesis predictions** are the engine's own maps (`hypothesis_maps`), labelled "what this hypothesis predicts
  given the evidence in memory".
- **Revision:**
  - Hypotheses are matched by id before the observation (after the advance) and after it.
  - Those born at this step are marked, and those pruned are listed.
  - The sensor whose observation caused the change is named.
- **Colours:** four categorical colours, checked with a colour-vision validator in dark and light modes.
- **Sequences:** the three chosen by the frozen rule. One addition is conditional, and its rule is fixed now.
  - **The trigger:** a profile of the three existing sequences counts the recorded steps whose three leading hypotheses
    hold at least one compact object. If that share is below 25% in every sequence, one development sequence is added.
  - **Which:** in the D1 held-out part, the fish track with the most camera–sonar matched boxes whose sonar bearing lies
    inside the grid's sectors. Ties go to the earlier track.
  - **Its window:** from 1 s before the track's first matched box to 1 s after its last, capped at 10 s, plus the usual
    2 s of context. The engine runs from the start of the containing run, as in the confirmatory run.
  - **Labels:** development data, chosen after the run, not evidence. Its annotated boxes are drawn as human
    annotations (proxies), never as model output or ground truth.
- **The check:** a local preview built from synthetic data; then the real build on Modal; then screenshots taken on
  Modal by a headless browser that reads the Volume's static files (no sign-in). A few small JPEGs come to the Mac.

### 2. The bottleneck diagnostic

**Data.**
- **Targets:** development data only, the pilots' two parts: the validation dive `16-27-15` (site B, yaw sync) and
  the D1 held-out part (site C, seabed sync).
- **Training (B2's predictors):** the measured-sync training dives (`15-22-33`, `15-37-26`, `15-51-01`, `17-01-17`,
  `17-34-05`) and the D1 fitting part. The assumed-sync training dives (`15-09-42`, `13-33-22`, `10-52-25`) are added
  only in a robustness row.
- **Scope:** the development dives are sites B and C, while the test-dive P2 null rests mostly on site D
  (`11-16-02`). Conclusions here describe the development dives.

**Units and statistics.**
- Bits per cell, with clip-bootstrap intervals stratified by dive: 2,000 resamples, `BOOTSTRAP_SEED_10`, 95%.
- The Stage 10 effect floor, 0.002 bits per cell.
- As in the pilots and P2:
  - the probe times;
  - the partners (`run.select_partners` on the development pool with `PARTNER_SEED_10`);
  - the 2-s withholding, with first-after scoring (the first observation after 0.5, 1 and 2 s, observed cells only,
    summed);
  - the held vehicle pitch.
- Every result records its host's CPU flags.

**B1. Coupling inside the engine, both directions.** The full engine runs over each development part with the frozen
parameters. At each probe, copies of the belief receive one sensor while the other is withheld:
- nothing (the baseline copy);
- the true stream;
- the covariate-matched mismatched partner's stream, as in P2;
- an all-events stream and a no-events stream, at the true stream's observation times and settings. These extreme
  inputs give the largest change any input of that sensor can make;
- the true stream with that sensor's evidence tempering set to 1 in the copy only (the observation model's weighting).

At each first-after observation, every copy records:
- its log2 score;
- the mean absolute change of its predicted event probabilities from the baseline copy's, over observed cells;
- whether its leading hypothesis's structure differs from the baseline copy's.

**B2. Information in the data: flexible predictors, both directions.** For each target sensor (the sonar for P2's
direction, the camera for the other), deterministic gradient-boosted trees predict each observed cell of the first
observation after the withholding. The trees are LightGBM with fixed settings: no bagging, no feature subsampling,
fixed rounds, no early stopping. Three feature sets:
- **S, the target's own history:**
  - a decayed, compass-rotated event rate per cell up to the probe (the engine's half-life);
  - the last observation's events in the cell and its neighbours;
  - the observation's recorded settings, the cell's position and the horizon.
- **S+X:** S plus the other sensor's stream during the withholding, summarized per bearing sector.
  - From the camera: each band at the cell's sector and its two neighbours, plus frame luminance.
  - From the sonar: event counts by range stratum in the sector, the first-return range and the sonar-surface
    altitude.
- **X:** the other sensor's features and the settings, without the target's history.

Camera encoders:
- **e1:** the engine's binary texture events.
- **e2:** the continuous Weber contrast that the events threshold, with luminance mean and spread.
- **e3:** frozen DINOv2-small features per bearing sector. It runs only if e2's camera→sonar matched-minus-mismatched
  gain has its upper bound below the floor. Otherwise it is not run, and the report says so.

Contrasts on the development targets:
- **P2's analogue:** S+X with the true stream minus S+X with the mismatched partner's stream.
- **The nested gain:** S+X minus S.
- **Without history:** X with the true stream minus X with the mismatched stream. This is information about the target
  that does not need the target's own history.

Three further analyses:
- **Sync (camera→sonar, the better of e1 and e2):** separate models trained and evaluated with the camera stream shifted
  by each of the protocol's offsets (−1 to +1 s), reported as the matched-minus-mismatched gain against the shift.
- **Calibration:** camera features from the bearing-mirrored sector (the same model, retrained), and bands pooled into
  one value per sector.
- **Overlap:** the camera→sonar gain over cells within the link's visibility (3 m) and over cells beyond it.

**B3. The link on development data.** D12's link statistics (r, a1, sigma), recomputed on all development frame–ping
pairs where both surface rules return a value, without tags.

**Attribution, fixed now.** More than one reading can hold at once, and the report says "consistent with", never
"caused by".

| pattern | reading |
|---|---|
| B1: the extreme inputs change the other sensor's score by less than the floor | the representation's cross-modal pathways have little capacity (internal representation) |
| B1: the extreme inputs clear the floor, but true and mismatched streams score alike | the engine passes the input through, but the real input does not carry what the other sensor sees (read B2) |
| B1: with tempering 1, true minus mismatched clears the floor | the weighting suppressed usable evidence (observation model) |
| B2: S+X true minus mismatched, upper bound below the floor, for every encoder run | no detectable scene-specific information with these encoders (data: read sync, calibration and overlap below) |
| B2: X true minus mismatched clears the floor, but S+X true minus mismatched does not | redundancy: the other sensor knows what the target's own history already knows |
| B2: S+X true minus mismatched clears the floor with e2 or e3 but not with e1 | the engine's camera encoder loses it (perception encoder) |
| B2: S+X true minus mismatched clears the floor with e1, while B1's true minus mismatched does not | the engine's observation model or representation loses what its own encoder delivers |
| sync curve: peak at a nonzero shift, or below half its peak within ±0.5 s | synchronization matters at the scale of the assumed offsets' error |
| mirrored features keep the gain | the information is not bearing-registered, so horizontal calibration does not carry it |
| B3: r stays low on development data | the uncalibrated vertical link limits the surface pathway (calibration) |

**Where it goes.** Results are written to `results/stage_10/bottleneck_*.json`, with values rounded to fixed decimals.
The report is a separate `research/stage_10/BOTTLENECK.md`, with a pointer from the README. The demonstration's
rebuild record goes to `results/stage_10/confirm_v1_demo.json`, as before.

**A correction to §2, made before any of it ran.** P2 sums every withheld observation within 0–2 s of the probe (its
three horizon bins; the protocol's P2 keys are `deliver_camera` with horizon `all`). It does not use only the first
observation after 0.5, 1 and 2 s, as §2 said.
- **B1 and B2 follow P2:** they score every withheld observation of the target sensor in (0, 2] s, summed. The
  first-after scores are recorded as a secondary measure.
- **B2's targets:** training targets are subsampled (every second probe, every third withheld observation);
  development targets are not.
- **No target content leaks into the features:** they use only the target observation's recorded settings (sonar
  mode, gain and range; camera tilt), never its image statistics.

### D16 addendum (2026-12-08, after the runs): what ran, and what was added after the results were read

**What ran, all on Modal.**
- **The demonstration profile:**
  - The fish sequence's trigger was not met. The share of steps with a compact object among the three leading
    hypotheses was 100%, 98% and 99%, so no development sequence was added.
  - The page was rebuilt from the frozen selection. `results/stage_10/confirm_v1_demo.json` was rewritten, with its pin
    unchanged, and the page was redeployed.
- **Screenshots:** headless Chromium (Playwright 1.48.0) on Modal, reading the Volume's static files without sign-in.
  - Two rounds of five small JPEGs (180–500 KB each) came to the session's scratchpad, outside the repository. They
    showed no console errors.
  - Linux fonts overflow slightly at 1440 × 900: the legend wraps, and the bottom of the lead-change maps is cut. This
    is accepted.
  - The deployed page was again checked only for refusing requests without credentials: 401 for the page, its script
    and a sequence file.
- **B1:** 9 chunks.
- **B3:** with B1.
- **B2:** 9 settings (seven camera shifts, the robustness row and sonar→camera), with 9 training jobs and 18 evaluation
  jobs.
- **e3 (DINOv2) was not run.** e2's camera→sonar matched-minus-mismatched upper bound was +0.0145, above the floor.

**Added after the results were read.** These are post hoc and descriptive, and `BOTTLENECK.md` labels them so.
1. **`d16_checks`** writes `bottleneck_checks.json`:
   - B1 and B2 score the same cells;
   - where the mismatched partners come from;
   - the demonstration's agreement numbers: how often the leading hypotheses predict different events.
2. **`d16_levels`** writes `bottleneck_levels.json`: the engine's absolute scores next to the probe's, on the same
   cells, and their differences. It came from a review of the draft reading, and it reorders the answer. The engine's
   single-sensor gap (−0.073 bits per cell on the sonar, −0.038 on the camera) is the largest difference measured.
3. **Two readings of the attribution table, corrected in that review before the report was written:**
   - **The capacity row** is judged on each extreme input against the copy that received nothing (B1's
     `extreme_range`), per dive, not on all events minus no events.
   - **The tempering row** clears in sonar→camera with the harmful sign. Its pre-registered reading, "suppressed usable
     evidence", assumes a gain, so the report records the pattern and does not apply that reading.

**Display rules added to the demonstration (display only).**
- **Outlines:** panels 4 and 5 outline cells where a hypothesis's prediction differs from the leading hypothesis's by
  at least `DIFF_MIN` = 3 uint8 steps (about 0.012). Each card says how many cells differ.
- **A page caveat and an on-page note:** each hypothesis's predicted events combine its structure with the evidence the
  belief holds in memory, so competing structures often predict the same events. The page now carries eleven caveats.
- **The revision panel names hypotheses by id, not by rank,** so its before and after views cannot be confused with
  the cards' ranks.

**A code change in an unpinned file.** In `experiments/stage_10_demo.py`, the sonar fan's pixels-per-metre scale moved
into a separate `_fan_scale`, so that `_sonar_images` keeps the two-value return that the frozen test stubs. No pinned
file changed.

**Cost.** D16 cost $0.66 in all: the ledger's D16 entries plus the demonstration's rebuild. The Stage 10 ledger stands
at $8.15.
