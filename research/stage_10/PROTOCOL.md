# Stage 10.1–10.3 protocol: the first real-data Open-Sea prototype, one confirmatory evaluation

**Status: frozen,** at the time recorded in `protocol.json` (`frozen_at`), before any sealed file was downloaded. The
SHA-256 of `protocol.json` is in `protocol_sha256.txt`. This document is hashed into `protocol.json` (`inputs_sha256`),
so it is not edited after the freeze: anything found later goes in the README ("Found after the freeze") and in a new
entry of `DECISIONS.md`, appended after the bytes that `protocol.json` records.

**Authorization.**
- On 2026-12-08 the user authorized Stages 10.1–10.3 as one continuous campaign on the SOVIS real camera and sonar
  data. Development uses cheap tests, then fitting, then one comprehensive confirmatory evaluation. Positive findings
  are not required. Stage 10.4 onward, and large-scale architecture development, are not authorized.
- **The binding amendments** (approved with the plan) are folded in below: synchronization as a central variable (1),
  measured ego-translation (2), a generative world model with hypotheses, imagination and lineage (3), revision scored
  on withheld later evidence with matched controls (4), diverse hypotheses and an explicit unknown state (5), measured
  kept apart from inferred geometry (6), per-dive reporting (7), and the cost and cloud rules (8).
- **Compute:** cloud only, on Modal, under a $50 cap for all of Stage 10 across every provider, with a pause at $35.
  No dataset, weight, feature, checkpoint, video or large artifact reaches the Mac; it holds code, configuration,
  documents and small JSON summaries.
- **The demonstration** is a password-protected page on Modal (HTTP Basic auth from the user's Modal Secret).

## Question

On real recordings from a piloted underwater vehicle, can one generative world model, which keeps explicit structural
hypotheses scored on a shared evidence ledger, do four things?
1. **Cross-modal prediction (P2):** carry information from the camera to the sonar, predicting withheld sonar pings
   better from the true camera stream than from a mismatched one.
2. **Retention (P3):** keep what it learned of a sensor's scene through a 2-s dropout of that sensor, better than the
   same engine without memory.
3. **Revision (P4):** forecast both sensors better by revising one belief continuously than by rebuilding it from the
   latest ping and frame.
4. **The other direction (P1, sonar→camera):** unavailable as a primary. The camera's structure events failed the
   pre-registered validity check against the fish annotations (D12). Its scores are reported as exploratory.

Every contrast is two-sided; neither sensor is assumed to be better.

## Data and partitions (fixed from metadata before any sensor data were read)

**SOVIS v1.0.0** (Hugging Face `weitung1121/SOVIS`, revision `v1.0.0`, commit `559ca7cd…`; CC BY-SA 4.0; the dataset's
`tools/sovis.py` is never executed). A Blueye X3 ROV camera (1725 × 974 JPEG, about 9.4 Hz) and an Oculus M750d
forward-looking imaging sonar (256 beams over ±65°, about 14.7 Hz; 750 kHz or 1.2 MHz), with no hardware
synchronization, no position, no DVL and no IMU.

| use | dives (site, sync) |
|---|---|
| training (fitting) | A: `15-09-42` (assumed), `15-22-33`, `15-37-26`, `15-51-01` (yaw), `13-33-22` (07-10, assumed); C: `17-01-17`, `17-34-05` (seabed), `10-52-25` (07-10, assumed), plus the D1 fitting part of `17-04-02` |
| development and pilot | B: `16-27-15` (yaw, the only validation dive); C: the D1 held-out part of `17-04-02` (D1) |
| confirmatory, measured sync, sealed | D: `2024-07-10_11-16-02` (seabed); E: `2024-07-10_12-15-12`, `2024-07-10_12-17-59` (yaw, one power-on) |
| confirmatory, assumed sync, sealed | E: `2024-07-10_12-20-22`, `2024-07-10_12-37-33`; F: `2024-07-10_13-04-17` |
| confirmatory fish, sealed | C: `2024-07-09_17-35-22` (the fish-test dive; 72 fish boxes, 3 tracks) |

The 07-09 session IDs begin `2024-07-09_`. The partition guard keys on the session ID
(`src/realsea_data.py check_access`): a sealed dive can be read only in confirmatory mode, with a digest equal to that of
the frozen `protocol.json` shipped with the code (in the repository and in the Modal image).
The sealed files are downloaded into the Modal Volume only after the freeze (`experiments/stage_10_modal.py::sealed`),
and that fetch records only digests, row counts and durations.

**What the sealed sets hold (D7).** The measured-sync stratum is about 299 + 50 + 132 s of recording: roughly 50 + 7 +
21 five-second clips. In effect the cross-sensor primary rests on one dive (`11-16-02`) at one site (D), and the E dives
have no seabed in the camera. Intervals are within-dive intervals and are not evidence of generalization across sites
(amendment 7).
- The assumed-sync dive `12-37-33` holds 0.7 s of recording (8 frames, from the released session metadata). That is
  shorter than one burn-in and one clip, so it yields no clip. The assumed-sync stratum therefore rests on two dives
  (`12-20-22`, `13-04-17`; about 321 + 948 s), and the all-dives scope on five. The dive stays in the plan, and its
  zero clips are reported.

## Synchronization (amendment 1)

- **The clock** is the sonar's. A frame's time on it is t_camera − sync_lag_s, with the released offset never tuned
  (D5). The released convention was checked on every development frame (largest gap 1.1–1.5 ms, the timestamps'
  rounding).
- **Every ping enters the evidence once**, keyed on its real ping ID from `raw_pings`. Frames that share a ping add no
  sonar evidence, and byte-identical consecutive ping images are merged (D5). Pings are put in time order before
  duplicate images are marked. A row repeating a ping ID with the same timestamp and image is dropped and counted; a
  ping ID repeated with a different timestamp or image stops the cache build (D14). All ten development files were
  already in time order, with unique ping IDs.
- **Strata.** Every cross-sensor result is reported for the measured-sync dives (`yaw` or `seabed`) and the assumed-sync
  dives (offsets uncertain by about ±0.4 s) separately. The cross-sensor primaries use the measured-sync dives.
- **The offset-shift curve.** The confirmatory run repeats the integrated engine with the camera stream shifted by
  −1.0, −0.5, −0.25, +0.25, +0.5 and +1.0 s against the sonar. The compass stays on its sonar-registered timeline (D13
  addendum). The curve shows how each cross-modal and forecast score depends on alignment. Each point is the shifted
  engine's score minus the unshifted engine's, in bits per cell, so a point below zero means the shift made the
  prediction worse. (The development pilot's summary in D14 reports the opposite difference, unshifted minus shifted.)
  It is descriptive: nothing is tuned on it.
- **The fish annotations' timing.** Boxes are joined to pings by `(session, sonar_ping_id)`, never by timestamp. Each
  matched pair's frame-to-ping gap is reported, and every fish measure is stratified by it: paired (≤ 0.1 s), near
  (0.1–0.5 s) and far (> 0.5 s), plus "ping not found".

## Geometry and motion (amendments 2 and 6)

- **Measured coordinates.** Bearing is the one calibrated shared coordinate: the sonar's beam bearings
  (`sonar_bearings.csv`) and the camera's columns through the released horizontal lens model (hfov 80°, cx 920, k 0.1).
  Range is measured by the sonar (with the card's sound-speed correction), and image rows by the camera.
- **Not measured.** The camera's vertical calibration (fy, cy) and the sonar's tilt were never measured, so elevation
  is an uncalibrated interval of image bands. No calibrated elevation and no 3D reconstruction is claimed. Automated
  seabed tags and fish boxes are proxies; they select frames and cells and are never scored against as geometry.
- **Ego-rotation** comes from the video overlay's compass at a 0.1-s lag, for every condition (D3).
- **Ego-translation** was measured on development dives (median 0.22 m per second on the moving dive, about 0 on the
  others) and is not corrected (D4). Every representation is **sensor-relative**: the sonar's frame at the current time,
  rotation-compensated only. Results are reported by motion stratum (low or high, from the compass turn rate and the
  depth slope, D4 and D11).

## Measurements (fixed functions of the raw data, D2)

- **The grid:** 30 bearing sectors of 2.5° over −40° to +35°; 32 log-spaced range bins over 0.5–15 m of true range;
  6 camera elevation bands (rows of the released image).
- **Sonar strong-return event:** the cell maximum of the 5 × 3-smoothed intensity exceeds max(4 × the ping's 10th
  percentile, 40 × gain / 100). Cells beyond the ping's range are unobserved.
- **Camera structure event:** the cell mean Weber texture |∇L| / (9 × 9 local mean L + 0.05) exceeds 0.03, on the image
  decoded at quarter scale.
- These contain no fitted model. Every score is a log score of the model's predicted event probability for each
  observed cell, in bits per cell; higher is better.

## The integrated engine (`src/realsea_world.py`; frozen inputs pinned below)

- **Generative model (D8, D11).** For each scene hypothesis: structure → per-cell latent class (empty, weak, strong) →
  measurement events. Structure is at most one extended surface (seabed or wall), compact objects, and sectors marked
  **unknown**. The structure sets each cell's probability of being non-empty: q_in on structure, q_out_scale × the
  column's fitted non-empty prior off it, and the fitted prior itself in unknown sectors. Emissions: sonar A2 (per
  configuration group and range bin) and camera C2 (per band), `emissions_v2.json`. It can be sampled end to end; its
  predictions are measurement events, not generated images.
- **The cross-modal link (D12).** A surface's top camera band = a0 + a1 g(h, camera tilt, sonar pitch) + delta, with
  delta ~ N(0, sigma) (`link_v1.json`: a0 3.57, a1 0.36, sigma 1.32 bands, visibility 3 m). The sonar pins the altitude
  h, the camera pins the band, and the link ties them. The link is weak (r = 0.25) and was fitted at one site.
- **The structure prior (D12 step 4):** q_out_scale 1.0 and q_in 0.7 for both sensors, chosen on 393 fitting clips by
  the pre-registered rule, in the sweep's re-run on the fixed code (D14 §7; the first run chose the same setting). On
  those clips it matches or beats the structure-free grid on every objective component, by +0.0000 to +0.0029 bits per
  cell (a selection, with no interval), and five of the ten components fall below the 0.002 effect floor. Every setting
  that suppresses occupancy off the structure (q_out_scale < 1) is worse than the grid, and the chosen setting sits at
  the edge of the swept range (D12 outcome 4).
- **The evidence ledger** holds decayed (half-life 0.5 s), rotation-aligned event counts per cell, each ping and each
  frame once. Every hypothesis is scored on it by its marginal likelihood over the latent classes, tempered by each
  sensor's fitted autocorrelation time (sonar 3.97 pings, camera 2.73 frames).
- **Revision, at every observation:** reweight, then modify (refit the leading hypotheses' matched structure), then
  replace (children that add structure for unexplained evidence or drop structure the evidence contradicts), then
  from scratch (hypotheses built from the current evidence alone), then pruning that reserves structurally diverse
  alternatives (amendment 5). The operation that makes a hypothesis lead is counted in the lineage: reweight, modify,
  replace or from scratch.
- **Unresolved** is flagged when the top two hypotheses' weight ratio is below the engine's fixed threshold (2). The
  flag is shown at every step of the demonstration; the evaluation does not aggregate it (D14).
  **Hypothesis-set coverage** (amendment 5) is reported for the sonar forecasts: the share of withheld event cells
  inside the support of the leading hypothesis, and of any hypothesis with weight above 0.01.
- **Deterministic.** The engine uses no random numbers, so every run replays bit for bit.

## Conditions and probes (`experiments/stage_10_run.py`, `PLAN`)

**Conditions,** all in one engine: full (integrated); sonar only; camera only; no memory (the ledger holds only the
current observation); no regeneration (no replace or from-scratch after initialization); late fusion (independent
sonar-only and camera-only beliefs combined at the output); the structure-free grid; rotated persistence; base rate.

**Scoring.** Within each clip every condition predicts every incoming ping and frame before it is observed (one step).
Every 1 s inside a clip, probes copy the belief (the true belief is untouched) and score withheld future events up to
2 s ahead, in disjoint horizon bins h0 (0, 0.5], h1 (0.5, 1] and h2 (1, 2] s, so a contrast "at h2" covers (1, 2] s only.
First-after scores are taken at the first observation after 0.5, 1 and 2 s, with 0.5 s of slack. Every probe copy holds
the vehicle pitch at its value at the probe time (the latest ping at or before it), for every delivered observation and
every prediction it is scored on, so no delivered stream carries attitude readings from the masked sensor or from a
partner (D14, review finding 1). A withheld event is predicted with its other recorded settings (sonar mode, gain and
range; camera tilt), identically in every arm.
- **forecast:** the copy receives nothing.
- **deliver_X:** the copy receives only sensor X's true stream and predicts the other sensor, which it never sees
  (amendment 4).
- **mismatched_X / random_X:** as deliver_X, with sensor X's stream from a partner window instead (below).
- **fresh:** a new belief built from the latest ping and frame only, forecasting the same events.

**Partners (D13 §3).** For each probe, the mismatched partner is the 2.5-s window of the pool with the same sonar mode
and gain group and the smallest standardized distance on recorded covariates: log range setting, the sonar background's
10th and 50th percentiles, the first-return log range, depth, vehicle pitch (window mean), camera tilt, brightness,
contrast and the compass turn rate. A covariate missing on one side counts as 2 SD, on both sides as 0. Same-dive
partners must be at least 30 s away. The partner's stream covers the whole 2.5-s window. The random partner is any eligible window, drawn with
`PARTNER_SEED_10`. **The confirmatory pool is the six general test dives** (selected with `PARTNER_SEED_10`). The
partner summary (matched-configuration share, same-dive share, distances) is reported.

## Units and statistics

- **Units:** 5-s clips after a 2-s burn-in at the start of each run, with 1-s guards (D6). A run has no camera gap over
  5 s and no ping gap over 1 s, and the engine restarts at every run.
- **Contrasts** are differences of pooled bits per cell (a minus b, over the clips having both), pooled over the scope's
  dives and per dive.
- **Intervals:** 95% percentile intervals from 2,000 clip-bootstrap replicates stratified by dive (each replicate
  resamples every dive's clips, keeping its clip count), all drawn from one `BOOTSTRAP_SEED_10` stream in this order
  (`BOOTSTRAP_ORDER` in `experiments/stage_10_confirm.py`): each primary followed by its secondary sync strata; the
  secondaries (all, measured, assumed); the shares (all, measured); the shift curve; each primary by motion stratum
  (low, high); each primary with run-level blocks. Within each contrast, the per-dive intervals are drawn right after
  the pooled interval, from the same stream.
- **Adjacent clips are not independent.** The engine runs continuously through a run, and the last probe of a clip
  scores up to 2.5 s ahead, across the 1-s guard into the next clip. The clip bootstrap may therefore understate the
  uncertainty. As a sensitivity analysis, each primary is also reported with a bootstrap that resamples whole runs
  within dives (D14).
- **The verdict rule (Stage 9's, copied):** a directional label needs an interval that excludes 0 and an estimate at
  least the effect floor from 0; an interval that excludes 0 with a smaller estimate reads "a difference smaller than the
  effect floor (0.002) was detected"; fewer than 99% of replicates defined is "undefined"; otherwise "no difference
  detected at this precision".
- **Effect floor:** 0.002 bits per cell for every log-score contrast (D13 §4 and its addendum).
- **Per dive (amendment 7):** every contrast is also reported for each test dive, with its own within-dive interval
  when the dive has at least 5 clips (fewer give no meaningful interval: one clip gives zero width).
- **The 99%-defined rule cannot fire** for these contrasts: a contrast uses only clips with scored cells on both sides,
  so every replicate is defined. It is kept as written in Stage 9's rule.

## Primaries (fixed in D13 before the pilot)

| primary | a | b | dives | strata reported |
|---|---|---|---|---|
| P2 | full, deliver_camera, sonar, h0–h2 | full, deliver_camera_mismatched, sonar, h0–h2 | measured sync | assumed sync; all |
| P3-sonar | full, deliver_camera first-after 2 s, sonar | no memory, the same | all test dives | measured; assumed |
| P3-camera | full, deliver_sonar first-after 2 s, camera | no memory, the same | all test dives | measured; assumed |
| P4-sonar | full, forecast, sonar, h0–h2 | full_fresh, forecast, sonar, h0–h2 | measured sync | assumed sync; all |
| P4-camera | full, forecast, camera, h0–h2 | full_fresh, forecast, camera, h0–h2 | measured sync | assumed sync; all |

Positive means the first condition predicts better. P1 (sonar→camera, deliver_sonar matched − mismatched) is reported
only as exploratory, its verdicts labelled "not validated for compact structure".

**Motion strata.** D4 called the low-motion stratum "the primary stratum", but D13 fixed the primaries over every clip of
their dives. The primaries stay as D13 fixed them, and each is also reported in the low-motion and high-motion strata as
pre-registered secondary strata, with intervals (D14; decided before pilot v1's results were seen).

## Secondary and diagnostic measures (none is a primary)

- **Baselines and ablations** (`CONTRASTS` in `experiments/stage_10_run.py`): the matched−random partner for both
  directions; full against the grid and against persistence at h2; the grid's own matched−mismatched contrast (a
  control: it has no cross-modal path); full against late fusion and against the single-sensor beliefs for each deliver
  probe; full against no regeneration; sonar retention against the grid and persistence. All for scopes all, measured
  and assumed. A primary's contrast is not repeated among the secondaries: it is reported once, with its strata.
- **Stream-swap detection** (D13 addendum): the belief's surprise at the delivered stream in its first 0.5 s, true minus
  swapped (null 0), and the share of clips where the true stream is less surprising (null 0.5). The delivered sensor's
  own history dominates it.
- **Calibration:** expected calibration error from 10-bin histograms for every condition, measure and sensor.
- **Lineage:** counts of reweight, modify, replace and from scratch, and the hypotheses created.
- **Coverage, the motion strata, the sync strata, the offset-shift curve and the compute** ($ and seconds per minute of
  recording).
- **Natural camera dropouts** inside runs (frame gaps over 0.5 s) are counted per test dive, with their total
  duration. Artificial masking is the probe design above, labelled as such.

## Fish checks (descriptive; `experiments/stage_10_confirm.py`)

On the sealed fish-test dive, for every human camera box matched to a sonar box (joined by ping ID):
- the frame-to-ping gap and its stratum (above)
- the bearing residual, camera centre bearing (the box's centre column through the lens, as in the refit) minus sonar
  centre bearing, under the released lens and under the lens refitted on the fish-development dive alone
  (`dev/fish_d1_refit_heldout.json`): hfov 75.25°, cx 936, k 0.17, with a median residual of 0.58° on the 105 boxes it
  was fitted to. Those are the held-out part's boxes with |gap| ≤ 0.1 s, because the fitting part holds no matched box
  (D14), so the held-out checks under the refit are in-sample. The refit never saw the fish-test dive.
- whether the camera box's band centre lies inside, and whether the box overlaps, the camera band the sonar beam covers
  at the box's sonar range, under the logged camera tilt and sonar pitch (uncalibrated vertical geometry)

The released lens was fitted on all 306 matches, the fish-test dive's included, so its fish-test residuals are not
independent; both lenses are reported. The engine uses the released lens everywhere (D13 addendum). Fish results are
sparse and from one site; an unannotated object is not an absent object.

## Development pilot (D13 §6, D14; `research/stage_10/dev/pilot_v2.json`)

The pilot ran the confirmatory plan on the two development dives (`16-27-15`, and the D1 held-out part of `17-04-02`;
both measured sync), with two of the six offset shifts (−0.5 s and +1 s). That gave 116 clips (58 low-motion, 58
high-motion) from 849.5 s of runs, in 33 jobs, and none failed. It ran on the code after the review's fixes. Pilot v1,
on the code before them, is kept (`dev/pilot_v1.json`). The primaries were fixed in D13 before either pilot, and
neither pilot changed them. The pilot's contrasts are development results, listed in D14; they are not evidence.
- **Compute:** 11.78 container-seconds (one core) per recorded second for the unshifted plan, and 2.74 and 2.44 for the
  two shifts. The estimates below use 11.78 and the larger shift figure.
- **Every primary is defined:** all 2,000 bootstrap replicates of each primary were defined.
- **Projected precision.** The confirmatory sets should give about 77 measured-sync clips and about 287 clips over all
  test dives (from the released durations). Scaling the pilot's half-widths by √(116 / n) projects these half-widths:

  | primary | projected half-width (bits per cell) |
  |---|---|
  | P2 | 0.00016 |
  | P3-sonar | 0.027 |
  | P3-camera | 0.0068 |
  | P4-sonar | 0.021 |
  | P4-camera | 0.011 |

  P2's projected half-width is far below the effect floor (0.002); the others are wider than it. The projection assumes
  the test clips vary as the development clips do. One dive (`11-16-02`) supplies most of the measured-sync clips.
- **Partners:** 580 probes. 99.3% found a partner window with the same sonar mode and gain group; the rest fell back to
  the nearest window on the continuous covariates. The median standardized distance was 0.86 (quartiles 0.62 and
  1.52). Every partner came from the target's own dive, at least 30 s away.
- **Calibration (ECE, 10 bins).** For the full engine, 0.033 for its sonar forecasts and 0.033 for its camera
  forecasts; 0.023 and 0.012 for the one-step predictions of the next ping and frame. The fresh rebuild's forecasts had
  0.042 (sonar) and 0.064 (camera).
- **Hypothesis-set coverage of the withheld sonar events** (full engine, forecasts): 0.84, 0.74 and 0.65 at h0, h1 and
  h2 for any hypothesis with weight above 0.01. The leading hypothesis alone covered 0.83, 0.74 and 0.64. The
  structure-free grid covered 0.83, 0.73 and 0.62, and the no-memory engine 0.62, 0.51 and 0.45.
- **Stream-swap shares:** the true stream was the less surprising one in 72% of clips for the camera stream and 94%
  for the sonar stream (null 50%).
- **The fish-development check** (`dev/fish_d1_refit_heldout.json`; the held-out part's 187 matched boxes in 12
  tracks; gaps −0.17 to +0.22 s): the released lens's median absolute bearing residual was 1.0° (quartiles 0.65° and
  1.62°). Every box's bearing interval overlapped its sonar box's. The box's band centre lay inside the sonar beam's
  band in 92% of boxes, and the box overlapped it in 94%. The refitted lens's residuals there are in-sample (above).

## The confirmatory run

- **Once,** after the freeze: `modal run experiments/stage_10_modal.py::sealed`, then `::confirm`, then `::verify`.
- **Jobs:** each of the six general test dives in chunks of whole runs, for the unshifted plan and for each offset
  shift. A dive has one chunk per 100 s of scored runs, rounded up (at least one), and its runs go longest first to the
  least-loaded chunk. Every job checks the protocol digest, the model files' and the analysis
  code's digests before reading anything, writes its per-clip tables to the Volume with its job report beside them,
  and never overwrites a table. A relaunch resumes: a finished job is not re-run, its stored report (partner summary
  included) is returned after its table's protocol digest is checked, and the cost of every finished job is recorded
  before a launch with failed jobs stops.
- **The summary** is computed only if the tables on the Volume are exactly the planned jobs' and every table was made
  under this protocol's digest; it also checks the pinned code and model files. The partner summary is taken from the
  job reports, which must all agree.
- **Verification** re-runs every job on fresh containers and requires bit-identical tables (and partner summaries). It
  recomputes the whole summary and the fish checks and requires them to equal the stored ones, all but compute times.
  Any failed job fails the verification.
- **The sealed fetch** downloads once. If some sealed caches fail, the download and the finished caches are kept, and a
  relaunch builds only the missing caches.
- **Compute estimate.** The six general test dives hold about 1,750 s of recording (from the released durations; the
  launcher uses the scored-run seconds the sealed fetch records). That makes 21 chunks, so 147 jobs: the unshifted plan
  and six shifts. At the pilot's rates (11.78 and 2.74 container-seconds per recorded second), plus 60 s of loading per
  job, that is about 16 core-hours. The launcher prices it at about $1.6 per run, or $1.8 with its 10% margin. The
  verification costs the same, and the sealed fetch with its caches well under $0.5. The ledger stood at $2.83 before
  the D12 sweep was re-run (about $1.5), so the projected Stage 10 total is about $9, against the $50 cap and the $35
  pause. If the projection passes $35, the run stops and the reason is reported before going on.

## Demonstration (deliverable 8)

- **Selection rule, fixed now.** Among the measured-sync test clips in the low-motion stratum, from the confirmatory
  per-clip tables:
  1. the clip with the largest camera→sonar gain (P2's matched minus mismatched, for that clip);
  2. the clip with the largest sonar→camera gain (exploratory; P1 is not validated);
  3. the clip with the most negative camera→sonar gain, the failure case.
- **What is built** (`experiments/stage_10_demo.py`, on Modal): the integrated engine replayed exactly as in the
  confirmatory run from the start of each clip's run. For every ping and frame from 2 s before the clip, it records the
  prediction before the observation, the observation, the leading hypotheses with weights, lineage and provenance, and
  one imagined sample (`DEMO_SEED_10`), labelled "predicted measurement events, not a generated image". At each probe
  it keeps the matched and mismatched cross-modal predictions.
- **Served** by `experiments/stage_10_demo_app.py` behind HTTP Basic auth from the Modal Secret
  `open-sea-stage-10-demo`, at most one container, scaled to zero when idle. Its URL is never written into the
  repository.

## Integrity

- **Frozen inputs** (`protocol.json`): the SHA-256 of the analysis code (`src/realsea_{data,sonar,camera,world}.py`,
  `experiments/stage_10.py`, `_cache`, `_eval`, `_fit`, `_tune`, `_run`, `_confirm`) and of the model files
  (`emissions_v2.json`, `link_v1.json`). Every sealed cache build and every confirmatory job checks them on Modal.
- **The protected snapshot** of every Stage 1–9 file (`research/stage_10/protected_sha256_before_stage_10.json`) is
  checked by the Stage 10 tests and the final checks.
- **Seeds** are fresh (`*_SEED_10` in `experiments/stage_10.py`), used by name only, and scanned in both directions.
- **Privacy:** no service URL or personal detail in any Stage 10 file (a unit test).
- **Stage 9 caveats, disclosed again:** the known Stage 9 training-verification discrepancy and the permanent historical
  Stage 9.1 seed-scan failure. No frozen test was changed.
- **Costs:** every call is entered in `research/stage_10/cost_ledger.json`; the guard takes the larger of the ledger and
  Modal's own billing report for the Stage 10 apps.

## Deviations from the approved plan (all decided before the freeze)

1. **D1:** the fish-development dive was split into a fitting part, a 30-s guard and a held-out development part.
2. **D6:** 5-s clips inside runs replace 10-s clips cut from released segments.
3. **D10–D11:** A1 failed its calibration check; A2 is a three-class latent emission model, not a learned per-cell
   intensity network.
4. **The camera:** no DINOv2 features. The camera's evidence is the fixed texture measurement with the C2 emission
   model, so no backbone weights were downloaded.
5. **No separate arbitration module** (`realsea_arbitration`): missing input is handled by the probe masks and the
   ledger, and there is no labelled conflict, so no conflict-detection AUROC is claimed.
6. **P1 unavailable** (D12): the camera events failed the fish validity check.
7. **D4:** ego-translation is measured, not corrected; everything is sensor-relative.
8. **D13 addendum:** the offset shift moves the camera stream only.

## Independent code review

Before the freeze, a separate reviewer (an agent working read-only, given the code and documents) reviewed the Stage 10
code and the protocol. It reported 23 findings: one that would change a confirmatory number (A), nine rule,
documentation or robustness mismatches (B) and thirteen minor ones (C). Every finding was addressed before the freeze
(D14):

| # | finding | resolution |
|---|---|---|
| 1 (A) | Vehicle pitch arrived with each delivered camera frame (from the masked sonar's later readings, or from the partner's) and re-weighted the whole ledger. On a synthetic same-scene partner 2–4° apart in pitch it gave a false P2 of +0.008 to +0.018 bits per cell. | Pitch is read causally and held at its probe-time value in every probe copy and arm; vehicle pitch is a partner covariate; a regression test with a positive control; the pilot was re-run (pilot v2), and pilot v1 is kept |
| 2 | A failed launch lost cost records and the partner summary; the sealed caches were mapped without returned exceptions | finished jobs are recorded before a launch stops; job reports are stored beside the tables and returned on resume; the sealed fetch resumes |
| 3 | The guard accepted any digest; the fish check and the summary skipped the code check | the guard compares the digest with the shipped protocol's; the fish check and the summary check the pinned code and models |
| 4 | The summary and the resume trusted whatever files were on the Volume | the tables must be exactly the planned jobs', each under the protocol's digest |
| 5 | The lens refit used the held-out part | the planned fix (the fitting part only) proved impossible: the fitting part holds no camera–sonar matched box (fitting / guard / held-out: 0 / 57 / 187). The refit stays on the held-out part's 105 paired boxes, the held-out checks under it are labelled in-sample, and it never saw the fish-test dive (D14) |
| 6 | Primaries were computed twice; P1 lacked its label | the secondaries skip the primaries; P1's verdicts carry the label |
| 7 | No contrasts by motion stratum | each primary is reported in the low and high strata |
| 8 | Verification compared only the primaries | it compares the whole summary and the fish checks, and fails on any failed job |
| 9 | Natural camera dropouts were not counted | counted per test dive |
| 10 | Adjacent clips share engine state, and the last probe scores across the guard | disclosed; a run-level block bootstrap of each primary |
| 11 | The bootstrap order was described inexactly | described exactly (`BOOTSTRAP_ORDER`) |
| 12 | The partner stream covered 2.0 s, not 2.5 s | 2.5 s, in the evaluation and in the demo |
| 13 | Covariates missing on both sides counted differently in the two partner paths | one distance function for both |
| 14 | Stale text said the compass shifts with the camera | corrected |
| 15 | The demo's route pattern matched a trailing newline; its sign-in lockout is global | whole-path matching; the lockout is disclosed |
| 16 | The horizon wording | "disjoint bins" |
| 17 | Withheld events are predicted with their recorded settings | disclosed (pitch is now held) |
| 18 | The 99%-defined rule cannot fire; per-dive intervals from very few clips | disclosed; per-dive intervals need at least 5 clips |
| 19 | The demo's probe maps run a separate code path | they hold pitch too; the demo test checks them against the evaluation's first-after scores, with the compass wrapping through north |
| 20 | The fish residual used the mean of the box's edge bearings | the centre column, as in the refit |
| 21 | The cost estimate, silent billing-report failures, older entrypoints without returned exceptions | 60 s per job in the estimates; a warning when the billing report is unavailable; disclosed |
| 22 | Part assignment by median lag; duplicates marked in file order; ping-ID uniqueness never checked | disclosed (development only); time order first, the repeated-ID rule, and an order check of the development files |
| 23 | Weak tests | strengthened: a fake digest is refused, the partner seed matters, `/summary.json` is served, the bootstrap is stratified, and pitch is tested |

The reviewer also checked, and found correct: leakage (probes never modify the true belief, withheld events are never
delivered, every event is scored before it is observed, the fresh probe uses only the latest ping and frame); the
partners (exclusion, offsets, only the delivered sensor from the partner, the compass the target's); scoring (clips,
burn-in, slack, horizon bins, duplicate pings, the restart at each run); the statistics and the verdict rule; the shift
curve; the freeze; the sealed paths; and the demo's sign-in, routes and content policy.

## Pre-freeze changes and disclosures

Every item here was decided before the freeze. Each is also listed in `protocol.json` (`disclosures`).
- **The review and the pilots (D14).** The review's 23 findings were fixed after pilot v1 and before pilot v2. Pilot v1
  ran on the code before the fixes and is kept (`dev/pilot_v1.json`, `dev/fish_d1.json`). Pilot v2 ran on the fixed
  code and is the pilot this protocol cites (`dev/pilot_v2.json`, `dev/fish_d1_pilot_v2.json`). Both enter
  `inputs_sha256`.
- **Held pitch (finding 1).** Every probe copy holds the vehicle pitch at its probe-time value. Before the fix, delivered
  camera frames carried the masked sonar's later pitch readings, or the partner's, and in every arm each withheld
  event was predicted with its own later pitch reading.
- **The structure-prior sweep, re-run (D14).** The D12 sweep ran on the code before that fix. It was re-run on the
  fixed code (`dev/sweep_d12_v2.json`), and the protocol uses that run's pre-registered choice. It is the first run's
  choice (q_out_scale 1.0, q_in 0.7), with the same ranking of all seven settings, so pilot v2 stands. The margin over
  the structure-free grid shrank from 0.0032 to 0.0026 bits per cell on the summed objective; the grid's own scores did
  not change, since it does not use pitch. Both runs enter `inputs_sha256`.
- **The lens refit (finding 5).** The fitting part of the fish-development dive holds no camera–sonar matched box, so
  the refit uses the held-out part's 105 paired boxes, and the held-out fish checks under it are in-sample. The refit
  never saw the fish-test dive.
- **Dependence between clips (finding 10).** Adjacent clips share the engine's state, and a clip's last probe scores
  across the 1-s guard. The clip bootstrap stays the primary interval; each primary is also reported with a run-level
  block bootstrap.
- **Motion strata (finding 7).** D4 called low motion the primary stratum. The primaries pool both strata (D13), and
  the low and high strata are reported as secondary strata.
- **The 99% rule and per-dive intervals (finding 18).** The 99%-defined rule cannot fire for these contrasts, and is
  kept. Per-dive intervals are given only for dives with at least 5 clips.
- **Recorded settings (finding 17).** Withheld events are predicted with their recorded sensor settings (sonar mode,
  gain and range; camera tilt), identically in every arm.
- **The demonstration's lockout (finding 15).** It is global: 20 failed sign-ins within 60 s refuse everyone for up to
  a minute.
- **Development only (findings 21–22).** The D1 dive's pings are assigned to its parts by the dive's median sync lag.
  The development launches before the review gathered results without returned exceptions; none failed.
- **The dive with no clips.** `12-37-33` (0.7 s) yields no clip; the assumed-sync stratum rests on two dives.
- **The one-step measure.** It predicts each incoming ping or frame with that event's own recorded settings, its
  pitch reading included, identically in every condition. No stream is masked there, and it is not a primary.
- **The unresolved flag** is shown at each step of the demonstration and is not aggregated by the evaluation.
- **Numerics (D14).** A development check ran the same numpy computations on 8 Modal containers. All of them
  presented the same CPU flags (AVX2 and FMA, no AVX-512, no CPU model name) and gave identical results, so it saw
  one hardware presentation and does not show stability across CPU types. Each confirmatory job report records its
  container's CPU flags and numpy features, and a verification difference is reported with its size.
- **One thread (D14).** After pilot v2 the Modal image pins BLAS and OpenMP to one thread, so the confirmatory run and
  its verification share one summation order. The pilot ran without the pin.
- **Carried over:** the deviations listed above, the released lens in the engine, and Stage 9's caveats.
