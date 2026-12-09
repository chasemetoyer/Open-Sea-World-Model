# Stage 10.1–10.3: the first real-data Open-Sea prototype (SOVIS camera and imaging sonar)

**Status:** Stages 10.1–10.3 complete (2026-12-08). One confirmatory run on the sealed test dives. Its verification
re-ran every job and reproduced 118 of 133 exactly; the 15 that differed ran on a different CPU instruction set, so
the run is **not verified bit for bit** (see "Integrity"). Stage 10.4 onward is not authorized.

This is the comprehensive report for Stages 10.1–10.3 (deliverable 7). The frozen protocol is
[`PROTOCOL.md`](PROTOCOL.md) with its machine-readable twin `protocol.json`. Every design decision made after the plan
was approved, with its evidence, is in [`DECISIONS.md`](DECISIONS.md): D1–D14 before the freeze, and D15 for the
freeze, the confirmatory run and everything after them. The dataset manifest and partition record is
[`MANIFEST.md`](MANIFEST.md), the outreach summary [`OUTREACH.md`](OUTREACH.md), and the roadmap
[`ROADMAP.md`](ROADMAP.md).

## In brief

- **What was built.** A generative world model that runs on real paired camera and imaging-sonar recordings (SOVIS),
  entirely on cloud compute. It keeps structural hypotheses scored on one shared evidence ledger, imagines measurement
  events for both sensors, revises with lineage, keeps an explicit unknown state, and labels geometry measured or
  inferred. It was evaluated once, on six sealed test dives from three sites, under a protocol frozen before the test
  data were downloaded. A re-run of every job on fresh containers reproduced 118 of the 133 exactly; the 15 that
  differed ran on a different CPU instruction set (see "Integrity").
- **Camera→sonar prediction (P2): no transfer was detected.** The true camera stream predicted the withheld sonar no
  better than a covariate-matched mismatched stream: +0.00003 bits per cell [−0.0018, +0.0017] over 69 clips on the
  measured-sync dives, near zero on each dive. Effects up to about the 0.002 floor are not excluded; the interval came
  out 11 times wider than the pilot projected. Shifting the camera stream by up to 1 s never hurt the sonar
  prediction by more than the floor.
- **Retention (P3): memory helps on every test dive that yields clips** (five of the six). After a 2-s dropout, the
  engine with memory predicts the first returning ping (+0.40 [+0.36, +0.45]) and frame (+0.068 [+0.057, +0.079])
  better than the same engine without memory, within every dive's own interval.
- **Revision (P4): continuous revision beats rebuilding the belief** from the latest ping and frame on the
  measured-sync dives, for the sonar (+0.25 [+0.21, +0.28]) and the camera (+0.043 [+0.026, +0.060]). On `12-17-59`
  the sonar's interval includes 0, and so does the camera's in the low-motion stratum.
- **Read P3 and P4 against simple baselines.** Both compare the engine with its own ablations. Repeating the last ping
  forecasts the sonar 1–2 s ahead better than the engine on `11-16-02` (by 0.70) and `12-15-12` (by 0.11), although
  the engine beat that baseline on both development dives. `11-16-02` supplies 42 of the 69 measured-sync clips and the
  largest P3-sonar and P4-sonar gains. The structure-free grid forecasts the camera better than the engine (−0.020
  pooled).
- **The other direction (P1, sonar→camera)** was unavailable as a primary: the camera's texture events failed the
  pre-registered validity check against the fish boxes.
- **Where cross-modal transfer stops** (after the report: post hoc, on the two development dives only; see
  [`BOTTLENECK.md`](BOTTLENECK.md)).
  - **The largest gap measured is single-sensor.** The engine's own prediction of a withheld sonar ping trails a
    flexible predictor that sees only the sonar's history by 0.073 bits per cell, on both development dives. That
    includes site B, where the predictor had no training data. For the camera, the gap is 0.038. It is about 8 times
    the pooled gain from adding the camera stream to the sonar's history in that predictor (+0.0091).
  - **On the D1 held-out part (site C),** the predictor finds camera→sonar information that the engine does not use:
    +0.0076 with the engine's own camera events. Even extreme camera input barely moves the engine's sonar score
    there. This is within-dive: the predictor was trained on the same dive's fitting part.
  - **On the validation dive (site B),** the camera's information is already in the sonar's own history.
  - **Sonar→camera:** the engine's transfer is slightly harmful, consistent with the weak vertical link.
  - **The test dives' null,** which rests mostly on site D, was not re-examined.
- **Scope.** Six test dives at three sites, with the measured-sync results resting mostly on one dive: these describe
  these dives, not the ocean at large. The vertical geometry is uncalibrated, nothing is claimed in 3D, the
  representation is sensor-relative, and the predictions are measurement events, not images. The whole stage cost
  $8.15 of the $50 cap, including the post hoc diagnostic, on CPU only.

## Question

Stage 9 built a generative world model on a simulator. Stage 10 asks whether the same kind of model survives contact
with real recordings: a piloted ROV's video camera and forward-looking imaging sonar, with no hardware
synchronization, no in-water calibration of the vertical geometry, no platform position and no geometric ground truth.

On those recordings, can one generative world model, which keeps explicit structural hypotheses scored on a shared
evidence ledger, do four things?
1. **Cross-modal prediction (P2):** predict withheld sonar pings better from the true camera stream than from a
   covariate-matched mismatched one.
2. **Retention (P3):** keep what it learned of a sensor's scene through a 2-s dropout of that sensor, better than the
   same engine without memory.
3. **Revision (P4):** forecast both sensors better by revising one belief continuously than by rebuilding it from the
   latest ping and frame.
4. **The other direction (P1, sonar→camera):** unavailable as a primary. The camera's structure events failed the
   pre-registered validity check against the human fish boxes (D12), so its scores are exploratory.

Positive findings were not required. Stage 10.4 onward and large-scale architecture development were not authorized
and were not attempted.

## Authorization and constraints

- **Campaign:** Stages 10.1–10.3, authorized on 2026-12-08 as one continuous campaign, with eight binding amendments
  (synchronization as a central variable; measured ego-translation; a generative model with hypotheses, imagination and
  lineage; revision scored on withheld later evidence with matched controls; diverse hypotheses and an explicit unknown
  state; measured kept apart from inferred geometry; per-dive reporting; the cost and cloud rules). Each is mapped to
  its implementation in `PROTOCOL.md`.
- **Cloud only.** Every dataset file, feature, fitted model, per-clip table and image lives on the Modal Volume
  `open-sea-stage-10`. The Mac holds code, configuration, documents, small JSON summaries and the small final figure
  PNGs in [`figures/`](figures/) (approved, under 5 MB in total). Nothing was pulled down automatically. To check the
  redesigned demonstration (D16), ten small screenshots (JPEG, under 0.5 MB each) came to a temporary folder outside
  the repository.
- **Budget:** $50 for all of Stage 10 across every provider, with a pause at $35. The guard refuses any launch whose
  projected total, against the larger of the local ledger and Modal's own billing report, would pass the cap. Spent:
  $8.15 in the ledger. Modal's own billing report, which counts whole hours only, gave $7.53 at the last
  reconciliation. Brev and paid Hugging Face compute were not used.
- **The demonstration** is a password-protected page on Modal (HTTP Basic auth against a Modal Secret the user
  created). Its address is not in the repository.

## Data

**SOVIS v1.0.0** (Hugging Face `weitung1121/SOVIS`, commit `559ca7cd4ec2e073f415bd45b458ea7d11d23be1`; data CC BY-SA
4.0, tools MIT). A Blueye X3 ROV camera (1725×974 JPEG, about 9.4 Hz) and an Oculus M750d forward-looking sonar (256
beams over ±65° horizontally; 20° vertical aperture at 750 kHz and 12° at 1.2 MHz; about 14.7 Hz), recorded on 17
dives at 6 sites. Every raw ping is in `raw_pings`. The dataset's own `tools/sovis.py` was never executed; its
conventions were re-implemented from the card and tested.

**Partitions** were fixed from the released metadata before any sensor data were read, keyed on the dive ID, and
guarded in code (a sealed dive can be read only in confirmatory mode with the frozen protocol's digest):

| role | dives | sync | duration |
|---|---|---|---|
| training | 8 dives at sites A and C | 5 measured, 3 assumed | 3,820.8 s |
| development and pilot | `2024-07-09_16-27-15` (site B), the only validation dive | measured | 567.4 s |
| fish development | `2024-07-09_17-04-02` (site C), split by D1 into a fitting part, a guard and a held-out part | measured | 1,796.4 s |
| sealed, measured sync | `2024-07-10_11-16-02` (D), `12-15-12` and `12-17-59` (E) | measured | 480.7 s |
| sealed, assumed sync | `2024-07-10_12-20-22`, `12-37-33` (E), `13-04-17` (F) | assumed (±0.4 s) | 1,269.7 s |
| sealed fish | `2024-07-09_17-35-22` (C), the fish-test dive | measured | 198.2 s |

Per-dive counts, settings and content are in `MANIFEST.md`. The test set is 6 dives from 3 sites, and the
measured-sync cross-sensor primaries rest, in effect, on one dive (`11-16-02`, site D): the E dives have no seabed in
the camera (D7). The assumed-sync dive `12-37-33` holds 0.7 s of recording, shorter than one burn-in and one clip, so
it yields no clip: the assumed-sync stratum rests on two dives and the all-dives scope on five (D14). Within-dive
intervals are not evidence of generalization across sites (amendment 7).

## 10.1: the data, synchronization and calibration audit

### Synchronization (amendment 1)

- **There is no hardware synchronization.** SOVIS releases one clock offset per sonar power-on, estimated from the
  vehicle's yaw (`yaw`), from the seabed (`seabed`), or assumed from a neighbouring power-on (`assumed`, uncertain by
  about ±0.4 s). Pairs in the release are matched within ±0.1 s.
- **One clock, the sonar's** (D5). A frame's time on it is t_camera − sync_lag_s, with the released offset never tuned.
  The release's pairing convention (ping_t − (t_camera − lag) = sonar_dt_s) holds on every development frame to within
  1.1–1.5 ms per dive, the timestamps' millisecond rounding, and every paired ping ID exists in `raw_pings`.
- **Each ping enters the evidence once,** keyed on its real ping ID. Frames that share a ping add no sonar evidence (432
  repeated-ping frames in `13-33-22`, 165 in `17-04-02`), and byte-identical consecutive ping images are merged (one in
  all the development dives).
- **The offset-shift curve** repeats the integrated engine with the camera stream shifted by −1.0, −0.5, −0.25,
  +0.25, +0.5 and +1.0 s. It is descriptive and doubles as a temporal mismatch control (results below).
- **The fish annotations' timing.** On the fish-development dive, the released `sonar_ping_dt_s` of the 245 matched
  camera–sonar fish pairs has quantiles −1.128, −1.067, −0.074, 0.067, 0.135, 0.195 and 0.231 s, and only 71% lie
  within 0.2 s: a tail of matched boxes sits more than a second from their frame. Boxes are therefore joined to pings by
  `(session, sonar_ping_id)`, never by timestamp, and every fish measure is stratified by the frame-to-ping gap: paired
  (≤ 0.1 s), near (0.1–0.5 s), far (> 0.5 s) and "ping not found" (rule fixed before the seal; results below).

### Calibration and geometry (amendment 6)

- **Bearing is the one calibrated shared coordinate:** the sonar's beam bearings from `sonar_bearings.csv`, and camera
  columns through the released horizontal lens model (hfov 80°, cx 920, k 0.1; fitted by the dataset authors to 306
  fish correspondences, median residual 1.6°).
- **Range** is measured by the sonar, with the card's sound-speed range-scale correction.
- **Vertical geometry is not calibrated.** Camera fy and cy are unknown and the sonar's tilt was never logged. The camera
  rows are grouped into 6 elevation bands, and the band a sonar return should appear in is inferred through a weak
  fitted link (below). No calibrated elevation and no 3D reconstruction are claimed.
- **The lens and the fish-test dive.** The released lens was fitted on all 306 matches, the fish-test dive's included,
  so the fish checks report it alongside a lens refitted on the fish-development dive alone (hfov 75.25°, cx 936,
  k 0.17; median residual 0.58° on its 105 boxes). The refit uses that dive's held-out part, because its fitting part
  holds no camera–sonar matched box, so the held-out fish checks under the refit are in-sample. It never saw the
  fish-test dive. The engine uses the released lens everywhere; it was fitted on none of the six general test dives.

### Motion (amendment 2)

- **Ego-rotation** comes from the overlay compass (1° steps, about 3 Hz), read 0.1 s late (D3). Against sonar bearing
  registration of consecutive pings, the median residual at that lag is 1.4–4.1° per 1-s window. The best lag differs
  by dive (0.0 s on
  `16-27-15`, flat on `15-51-01`, 0.4–0.6 s on `17-01-17`); pooled over windows, 0.1 s is lowest, matching the card's
  display delay ([figure](figures/compass_lag.png)). The compass inherits the camera clock, so on assumed-sync dives it
  carries the offset's uncertainty.
- **Ego-translation was measured, not corrected** (D4), by Cartesian registration of sonar pings (5-cm grid, rotation
  search, 60 pairs per interval). On the moving dive `15-51-01` the median is 0.22 m at 1 s, 0.46 m at 2 s and 0.73 m
  at 4 s; on the other development dives it is about 0 ([figure](figures/ego_translation.png)). One log-range bin at
  5 m is 0.53 m wide, so within the ≤ 2-s scoring horizons translation stays mostly inside a bin. A first diagnostic run
  on `15-51-01` gave smaller values (0.18 m at 1 s, 0 at 2 and 4 s); D4 cites the second, larger one, and both are
  shown.
- **So every representation is sensor-relative:** the sonar's frame at the current time, rotation-compensated only.
  Results are reported by motion stratum (high motion: mean |1-s heading change| over 5°/s or |depth slope| over
  0.1 m/s).

### Visualizations (deliverable 2)

The synchronized view is the demonstration (below): camera frames, the sonar fan and the belief on one sonar clock.
The figures in [`figures/`](figures/) are drawn from numerical summaries only.

## 10.2: the components

### Measurement functions (D2)

Fixed functions of the raw data, with no fitted model, frozen with the protocol (`src/realsea_data.py`):
- **The grid:** 30 bearing sectors of 2.5° over −40° to +35° (the camera's field of view) × 32 log-spaced range bins
  over 0.5–15 m of true range; and 6 camera elevation bands.
- **Sonar strong-return event:** the cell maximum of the 5×3-smoothed intensity exceeds max(4 × the ping's 10th
  percentile, 40 × gain/100).
- **Camera structure event:** the cell's mean Weber texture, |∇L| / (9×9 local mean L + 0.05), exceeds 0.03, at
  quarter scale.

They were chosen on development data by cross-modal covariation and against the automated seabed tags and the fish
boxes, which are proxies, never ground truth.

### The acoustic likelihood: A1 fails, A2 replaces it (D10, D11)

- **A1** (the plan's first model): per range bin and sonar configuration, a two-component detection model (P_D, P_FA,
  occupancy prior) fitted by EM on 6-ping windows of event counts, identified from the sonar's own persistence. **It
  failed its pre-set calibration check** on held-out development data: rotated persistence beat it at one step on both
  held-out parts, and the PIT of window counts has a heavy top bin (115,543 against about 62,000 in the other bins).
  The camera's C1 failed likewise. Both are kept as negative results.
- **A2/C2**, chosen on fitting data only by a pre-set rule: three latent classes per cell (empty, weak, strong), fitted
  per configuration group and range bin (sonar) or per band (camera), with a 0.5-s evidence half-life. The diagnostic
  located the defects: staleness (a 2-s memory is too slow for a moving vehicle) and rate heterogeneity between cells.
- **Held-out check, run once:** A2 beats A1 by a wide margin at every horizon, and beats rotated persistence on the
  sonar at every horizon on the validation dive and at 0.5–2 s on the D1 held-out part. On the camera, A2 beats
  persistence up to 1 s on the validation dive and ties at 2 s; on the D1 held-out part the two are within 0.004 bits
  per cell at every horizon.
- **Remaining misspecification, reported, not fixed:** the sonar PIT still has a heavy top bin (runs of returns last
  longer than three independent classes allow), and C2 predicts more high window counts than the validation dive shows
  ([figure](figures/emission_pit.png)).

### The camera evidence and its validity gate (D12)

There is no DINOv2 or other learned optical encoder in the final system (a deviation from the plan; no backbone
weights were downloaded). The camera's evidence is the fixed texture measurement with the C2 emission model. The
pre-registered validity gate, on the D1 fitting part:
- **seabed: passes.** Lower-band event rate 0.300 in seabed-tagged frames against 0.003 in untagged ones (difference
  0.297, 95% interval [0.244, 0.352]).
- **fish: fails.** Fish-box cells against the same bands in other sectors: difference 0.0055, 95% interval
  [−0.031, 0.039] (358 boxes, 99 tracks). At the engine's 2.5° × one-sixth-of-the-image cell size, the texture events do
  not register the annotated fish, although a pixel-level comparison during development gave an AUROC of 0.78.

So the sonar→camera direction (P1) is unavailable as a primary, and its scores are labelled "not validated for compact
structure". The camera→sonar direction (P2) does not depend on this gate.

### The cross-modal link (D12)

A seabed surface's top camera band is a0 + a1 g(h, camera tilt, sonar pitch) + delta, delta ~ N(0, sigma), where g is
the band the plane at altitude h would reach under an assumed square-pixel camera. Fitted on 4,953 frame–ping pairs
where both automated tags mark seabed, all in practice from site C: a0 = 3.57, a1 = 0.36, sigma = 1.32 bands,
visibility 3 m. **It is weak** (r = 0.25 between observed and geometric band; visibility not identified), so a
camera-only surface constrains the sonar onset only loosely. This was recorded before any cross-modal outcome.

### The shared representation, memory and dynamics

- **Representation (sensor-relative):** a range–bearing map with elevation bands in the sonar's frame. A surface has an
  altitude, a lateral log-range slope, a bearing span, a range extent and its deviation from the link. A compact object
  has a bearing, a log range, an elevation-band interval and a velocity. Sectors can be marked **unknown**.
- **Measured versus inferred (amendment 6):** the sonar measures (bearing, range) and the camera (bearing, band).
  The band of a sonar-only object, the range of a camera-only object, the surface outside a sensor's view, and every
  retained cell are inferred, and the engine's snapshots flag them (the demo shows the flags).
- **Persistent explicit evidence memory:** the evidence ledger holds decayed (half-life 0.5 s), rotation-aligned event
  counts per cell for each sensor, each ping and each frame once.
- **Short-horizon dynamics:** compass rotation of the ledger and the hypotheses, plus constant velocity for compact
  objects. No translation (D4).

## 10.3: the integrated engine (`src/realsea_world.py`)

### A generative model with predictive imagination (amendment 3)

For each scene hypothesis: structure → per-cell latent class → measurement events. The structure sets each cell's
probability of being non-empty: q_in on structure, q_out_scale × the column's fitted non-empty prior off it, and the
fitted prior itself in unknown sectors; the emissions are A2 and C2. It can be sampled end to end, and the demonstration
shows sampled and expected event maps for both sensors. **These are predicted measurement events (per-cell event
probabilities), not generated images.**

The structure prior was set by a pre-registered sweep on 393 fitting clips (D12 step 4, re-run on the fixed code in
D14 §7; [figure](figures/structure_sweep.png)):
- **The choice:** q_out_scale 1.0, q_in 0.7, in both runs. Structure raises the occupancy on itself and leaves the
  fitted prior elsewhere. Every setting that suppresses occupancy off the structure is worse than the structure-free
  grid.
- **The guard:** where the ledger is thin (forecasts at 1–2 s, first-after scores), the chosen setting matches or beats
  the grid on every component of the objective, by +0.0000 to +0.0029 bits per cell on fitting clips; five of the ten
  components fall below the 0.002 effect floor. At one step it matches the grid (+0.0000 sonar, +0.0002 camera). The
  first run, on the code before the pitch fix, overstated these margins (0.0016–0.0054). So on these data, the
  structural hypotheses change the predictions by about the effect floor, and only where evidence is missing.

### Hypotheses, the unknown state and diversity (amendment 5)

Every hypothesis is scored on the same ledger by its marginal likelihood over its cells' latent classes, tempered by
each sensor's fitted autocorrelation time (sonar 3.97 pings, camera 2.73 frames), so old and new hypotheses are
comparable. Proposals span structure types (surface, compact, unknown) and range alternatives for camera-only evidence;
pruning reserves structurally diverse alternatives; "unresolved" is flagged when the top two are within a fixed
ratio (shown at each step of the demonstration, not aggregated by the evaluation). Because a near-tie is not enough,
the report gives hypothesis-set coverage: the share of withheld sonar
event cells inside the support of the leading hypothesis, and of any hypothesis with weight above 0.01.

### Revision and lineage

At every observation: reweight (all weights from the ledger), modify (refit the leading hypotheses' matched
structure), replace (children that add structure for unexplained evidence or drop structure the evidence contradicts),
from scratch (hypotheses built from the current evidence alone), then prune. The operation that makes a hypothesis lead
is counted: reweight, modify, replace or from scratch. Everything is deterministic (no random numbers), and every
prediction uses only the past (causal prefixes). Runs are not bit-for-bit reproducible across CPU instruction sets,
though: re-run on hosts without AVX-512, 15 of the 133 confirmatory jobs gave different tables (see "Integrity").

### Conditions, baselines and ablations (one engine, switches)

Full (integrated); sonar only; camera only; no memory; no regeneration; late fusion (independent single-sensor beliefs
combined at the output, so neither revises the other); the structure-free grid (same ledger and emissions, no
structure); rotated persistence; base rate; and fresh inference (a new belief from the latest ping and frame).

## Evaluation (one confirmatory run on the sealed dives)

- **Units:** 5-s clips after a 2-s burn-in at the start of each run, with 1-s guards; the engine restarts at every run
  (a run has no camera gap over 5 s and no ping gap over 1 s).
- **Withheld later evidence (amendment 4):** every 1 s inside a clip, probes copy the belief (the true belief is
  untouched) and score events up to 2 s ahead that the copy never sees: forecast (nothing delivered), deliver_X (only
  sensor X's true stream; the other sensor is predicted), mismatched_X and random_X (sensor X's stream from a partner
  window), and fresh. Every probe copy holds the vehicle pitch at its probe-time value, so a delivered stream carries no
  reading from the withheld sensor (D14, review finding 1).
- **Matched controls (amendment 4):** each mismatched partner is the 2.5-s window of the test pool with the same sonar
  mode and gain group and the nearest recorded covariates: range setting, sonar background, first-return range, depth,
  vehicle pitch, camera tilt, brightness, contrast and turn rate. Same-dive partners must be at least 30 s away.
- **Statistics:** pooled bits per cell, contrasts a − b over clips having both, 95% intervals from 2,000 clip-bootstrap
  replicates stratified by dive, per dive (for dives with at least 5 clips) and pooled. Stage 9's verdict rule with an
  effect floor of 0.002 bits per cell. Adjacent clips share the engine's state, so each primary is also reported with a
  run-level block bootstrap, as a sensitivity analysis (D14).

| primary | contrast | dives |
|---|---|---|
| P2 | camera→sonar: full deliver_camera − deliver_camera_mismatched, sonar, 0–2 s | measured sync |
| P3-sonar | sonar retention: full − no memory, first ping after 2 s, sonar masked | all test dives |
| P3-camera | camera retention: full − no memory, first frame after 2 s, camera masked | all test dives |
| P4-sonar | revision: full − fresh inference, sonar forecast, 0–2 s | measured sync |
| P4-camera | revision: full − fresh inference, camera forecast, 0–2 s | measured sync |

## Results

One confirmatory run on the six sealed test dives (D15): 133 jobs, none failed. It gave 234 five-second clips: 69
from the three measured-sync dives (two sites) and 165 from two assumed-sync dives; the third assumed-sync dive,
`12-37-33`, holds 0.7 s of recording and yields no clip. Every number is in bits per cell (mean log2 score per scored
cell), positive when the first condition predicts better. Intervals are 95% clip-bootstrap intervals stratified by dive,
and the labels follow Stage 9's rule with an effect floor of 0.002. The full tables are in
`results/stage_10/confirm_v1_summary.json` (an 830 KB numerical summary; per-clip tables stay on the Volume).

**Read every result per dive.** One dive, `11-16-02`, supplies 42 of the 69 measured-sync clips, and `13-04-17` supplies
119 of the 234. Within-dive intervals describe these dives; they are not evidence of ocean-wide generalization.

### The primaries, pooled and per dive

| primary | dives | clips | estimate [95% clip bootstrap] | run-level blocks | verdict |
|---|---|---|---|---|---|
| P2 | measured sync | 69 | +0.00003 [−0.00184, +0.00175] | +0.00003 [−0.00199, +0.00209] (12 runs) | no difference detected at this precision |
| P3-sonar | all test dives | 234 | +0.404 [+0.364, +0.445] | +0.404 [+0.321, +0.509] (42 runs) | memory improves the first ping after a 2-s sonar dropout |
| P3-camera | all test dives | 234 | +0.0676 [+0.0573, +0.0786] | +0.0676 [+0.0561, +0.0814] (42 runs) | memory improves the first frame after a 2-s camera dropout |
| P4-sonar | measured sync | 69 | +0.246 [+0.211, +0.284] | +0.246 [+0.184, +0.313] (12 runs) | revision forecasts the sonar better than fresh inference |
| P4-camera | measured sync | 69 | +0.0431 [+0.0255, +0.0600] | +0.0431 [+0.0219, +0.0614] (12 runs) | revision forecasts the camera better than fresh inference |

| primary | 11-16-02 (D, measured) | 12-15-12 (E, measured) | 12-17-59 (E, measured) | 12-20-22 (E, assumed) | 13-04-17 (F, assumed) |
|---|---|---|---|---|---|
| P2 | −0.00004 [−0.00317, +0.00267] (42) | +0.00016 [−0.00184, +0.00238] (8) | +0.00014 [−0.00130, +0.00234] (19) | not in scope | not in scope |
| P3-sonar | +0.957 [+0.788, +1.126] (42) | +0.376 [+0.121, +0.706] (8) | +0.104 [+0.039, +0.207] (19) | +0.115 [+0.029, +0.236] (46) | +0.378 [+0.348, +0.406] (119) |
| P3-camera | +0.0827 [+0.0507, +0.1170] (42) | +0.1108 [+0.0337, +0.2392] (8) | +0.0386 [+0.0183, +0.0521] (19) | +0.0601 [+0.0383, +0.0926] (46) | +0.0670 [+0.0587, +0.0782] (119) |
| P4-sonar | +0.374 [+0.313, +0.431] (42) | +0.120 [+0.028, +0.234] (8) | +0.017 [−0.006, +0.040] (19) | not in scope | not in scope |
| P4-camera | +0.0374 [+0.0104, +0.0587] (42) | +0.0777 [+0.0164, +0.1600] (8) | +0.0406 [+0.0168, +0.0555] (19) | not in scope | not in scope |

- **Memory (P3) helps, on every test dive that yields clips.** After a 2-s dropout of either sensor, the engine with memory predicts the
  first returning ping or frame better than the same engine without memory, in every dive's own interval.
- **Continuous revision (P4) helps on the measured-sync dives,** with two exceptions in the details: on `12-17-59`
  alone, P4-sonar's interval includes 0 (+0.017 [−0.006, +0.040]); and in the low-motion stratum, P4-camera's does
  (+0.036 [−0.007, +0.064], 19 clips).
- **No camera→sonar transfer was detected (P2).** The estimate is near zero on every dive. Effects up to about the
  floor cannot be excluded: the run-level interval reaches +0.0021. P2 was also far less precise than planned, with a
  half-width 11 times the pilot's projection (D15 §4).
- **The run-level blocks** (resampling whole runs) widen every interval, and none of the four positive primaries comes
  to include 0.
- **Motion strata:** the gains of memory, and of revision for the sonar, are larger in the low-motion stratum, as in
  the pilot. Unlike the pilot, P4-camera's is not (+0.036 in low motion, with an interval including 0; +0.046 in high),
  and every gain holds under high motion, P4-sonar's included (+0.18; the pilot's was +0.001).

| primary | stratum | clips | estimate [95% interval] | verdict |
|---|---|---|---|---|
| P2 | low motion | 19 | +0.00029 [−0.00070, +0.00143] | no difference detected at this precision |
| P2 | high motion | 50 | −0.00007 [−0.00274, +0.00233] | no difference detected at this precision |
| P3-sonar | low motion | 86 | +0.522 [+0.470, +0.579] | memory improves the first ping after a 2-s sonar dropout |
| P3-sonar | high motion | 148 | +0.333 [+0.286, +0.386] | memory improves the first ping after a 2-s sonar dropout |
| P3-camera | low motion | 86 | +0.0726 [+0.0615, +0.0863] | memory improves the first frame after a 2-s camera dropout |
| P3-camera | high motion | 148 | +0.0647 [+0.0510, +0.0806] | memory improves the first frame after a 2-s camera dropout |
| P4-sonar | low motion | 19 | +0.432 [+0.348, +0.522] | revision forecasts the sonar better than fresh inference |
| P4-sonar | high motion | 50 | +0.176 [+0.138, +0.217] | revision forecasts the sonar better than fresh inference |
| P4-camera | low motion | 19 | +0.0360 [−0.0068, +0.0638] | no difference detected at this precision |
| P4-camera | high motion | 50 | +0.0458 [+0.0251, +0.0678] | revision forecasts the camera better than fresh inference |

**What P3 and P4 compare.** Both compare the engine with its own ablations: the same engine without memory (P3), and
fresh inference from the same evidence (P4). Neither compares it with a simple baseline. Against simple baselines the
engine does worse in places; see "Baselines" below.

### Synchronization: the sync strata and the offset-shift curve

| primary | stratum | clips | estimate [95% interval] | verdict |
|---|---|---|---|---|
| P2 | assumed sync | 165 | −0.00011 [−0.00036, +0.00010] | no difference detected at this precision |
| P2 | all test dives | 234 | −0.00007 [−0.00065, +0.00048] | no difference detected at this precision |
| P3-sonar | measured sync | 69 | +0.652 [+0.542, +0.767] | memory improves the first ping after a 2-s sonar dropout |
| P3-sonar | assumed sync | 165 | +0.312 [+0.278, +0.346] | memory improves the first ping after a 2-s sonar dropout |
| P3-camera | measured sync | 69 | +0.0736 [+0.0487, +0.0997] | memory improves the first frame after a 2-s camera dropout |
| P3-camera | assumed sync | 165 | +0.0651 [+0.0560, +0.0762] | memory improves the first frame after a 2-s camera dropout |
| P4-sonar | assumed sync | 165 | +0.134 [+0.121, +0.148] | revision forecasts the sonar better than fresh inference |
| P4-sonar | all test dives | 234 | +0.166 [+0.152, +0.181] | revision forecasts the sonar better than fresh inference |
| P4-camera | assumed sync | 165 | +0.0642 [+0.0577, +0.0699] | revision forecasts the camera better than fresh inference |
| P4-camera | all test dives | 234 | +0.0579 [+0.0510, +0.0645] | revision forecasts the camera better than fresh inference |

- **P2 stays near zero in the assumed-sync stratum,** with a narrower interval (165 clips on two dives).
- **P3-sonar is larger on the measured-sync dives** (+0.65 against +0.31), mostly through `11-16-02` (+0.96).
- **P4-sonar reverses on `12-20-22`** (−0.015 [−0.029, −0.001], 46 clips), an assumed-sync dive outside P4's primary
  scope. It is the only per-dive estimate of a primary, in any stratum, whose interval excludes 0 against the engine.
  On the other assumed-sync dive, `13-04-17`, P4-sonar is +0.189 [+0.174, +0.206].

**The offset-shift curve** repeats the integrated engine with the camera stream shifted against the sonar. Each value
is the shifted engine minus the unshifted one; * marks a 95% interval that excludes 0
([figure](figures/offset_curve.png); intervals in the summary).

| probe, sensor predicted | stratum | −1 s | −0.5 s | −0.25 s | +0.25 s | +0.5 s | +1 s |
|---|---|---|---|---|---|---|---|
| forecast, sonar | measured sync | +0.0022* | +0.0022* | +0.0007* | +0.0016* | +0.0014 | +0.0015 |
| forecast, sonar | assumed sync | −0.0001 | −0.0001 | −0.0002 | −0.0002 | −0.0003* | −0.0001 |
| forecast, camera | measured sync | −0.0034 | +0.0019 | −0.0018 | +0.0001 | +0.0023 | −0.0001 |
| forecast, camera | assumed sync | −0.0003 | −0.0006 | −0.0011 | −0.0007 | −0.0000 | −0.0001 |
| deliver_camera, sonar | measured sync | +0.0002 | +0.0003 | +0.0001 | −0.0002 | +0.0001 | −0.0003 |
| deliver_camera, sonar | assumed sync | −0.0001 | −0.0000 | −0.0001 | −0.0002 | −0.0004* | −0.0001 |
| deliver_sonar, camera | measured sync | −0.0040 | +0.0007 | −0.0010 | −0.0002 | +0.0026 | +0.0004 |
| deliver_sonar, camera | assumed sync | −0.0006 | −0.0007 | −0.0011 | −0.0006 | +0.0001 | −0.0002 |

- **Alignment barely matters within ±1 s.** Of the 24 cross-modal values (rows 5–8), one interval excludes 0 (camera
  delivered, sonar predicted, assumed sync, +0.5 s: −0.0004, below the floor). That fits the null P2: if aligned
  camera evidence carried information about the sonar, misaligning it should hurt.
- **On the measured-sync dives, every shift made the sonar forecast slightly better** (+0.0007 to +0.0022; four of
  six intervals exclude 0). Read with care. The shift also removes up to |shift| s of camera frames at one end of each
  run, so the curve mixes misalignment with slightly less camera evidence (D15 §5). Either way, the aligned camera
  evidence did not improve the sonar forecast.
- **The camera-side curves on the measured dives are wide** (intervals up to ±0.02) and show no pattern.

**The fish annotations' timing (amendment 1).** On the fish-test dive, all 61 matched camera–sonar fish boxes lie in
the "far" stratum: their frames sit 1.04–1.35 s from their pings. None is paired (≤ 0.1 s) or near (0.1–0.5 s). Boxes
were joined by ping ID, which reproduces the released `sonar_ping_dt_s` within 0.034 s.

### Baselines, ablations and the structure-free grid

| contrast | measured sync (69 clips) | assumed sync (165) | all (234) |
|---|---|---|---|
| sonar→camera, matched − mismatched (P1, exploratory) | −0.00089 [−0.00434, +0.00183] | +0.00002 [−0.00082, +0.00082] | −0.00025 [−0.00135, +0.00076] |
| sonar→camera, matched − random partner | +0.00014 [−0.00225, +0.00239] | +0.00137 [+0.00008, +0.00279] | +0.00101 [−0.00012, +0.00217] |
| camera→sonar, matched − random partner | +0.00071 [−0.00036, +0.00188] | +0.00011 [−0.00020, +0.00037] | +0.00028 [−0.00008, +0.00067] |
| the grid's own matched − mismatched (camera delivered) | +0.00000 [−0.00000, +0.00000] | −0.00000 [−0.00000, +0.00000] | +0.00000 [−0.00000, +0.00000] |
| full − late fusion: camera delivered, sonar predicted | +0.0198 [+0.0075, +0.0339] positive | +0.00083 [+0.00037, +0.00148] | +0.00626 [+0.00256, +0.01060] positive |
| full − late fusion: sonar delivered, camera predicted | +0.00246 [−0.00410, +0.00927] | +0.00059 [−0.00089, +0.00166] | +0.00115 [−0.00104, +0.00338] |
| full − camera-only belief: camera delivered, sonar predicted | +0.733 [+0.633, +0.845] positive | +0.389 [+0.351, +0.434] positive | +0.488 [+0.446, +0.529] positive |
| full − sonar-only belief: sonar delivered, camera predicted | +0.140 [+0.108, +0.179] positive | +0.134 [+0.123, +0.147] positive | +0.136 [+0.123, +0.150] positive |
| full − no regeneration, sonar forecast | −0.00089 [−0.00554, +0.00377] | +0.00174 [+0.00075, +0.00279] | +0.00099 [−0.00050, +0.00255] |
| full − structure-free grid, sonar forecast (1, 2] s | +0.0664 [+0.0546, +0.0787] positive | +0.0161 [+0.0131, +0.0198] positive | +0.0305 [+0.0265, +0.0348] positive |
| full − structure-free grid, camera forecast (1, 2] s | −0.0143 [−0.0264, −0.0038] negative | −0.0218 [−0.0253, −0.0174] negative | −0.0195 [−0.0241, −0.0149] negative |
| full − persistence, sonar forecast (1, 2] s | −0.422 [−0.538, −0.324] negative | +0.0700 [+0.0419, +0.0887] positive | −0.0709 [−0.1075, −0.0375] negative |
| full − persistence, camera forecast (1, 2] s | +0.0190 [+0.0013, +0.0382] positive | −0.0203 [−0.0284, −0.0112] negative | −0.00849 [−0.01653, +0.00029] |
| sonar retention after 2 s: full − grid | +0.138 [+0.114, +0.164] positive | +0.0394 [+0.0336, +0.0458] positive | +0.0663 [+0.0586, +0.0747] positive |
| sonar retention after 2 s: full − persistence | −0.426 [−0.547, −0.319] negative | +0.0450 [+0.0153, +0.0664] positive | −0.0828 [−0.1217, −0.0482] negative |
| stream-swap detection, camera stream | +0.109 [+0.060, +0.159] positive | +0.0183 [+0.0047, +0.0320] positive | +0.0452 [+0.0274, +0.0623] positive |
| stream-swap detection, sonar stream | +0.236 [+0.141, +0.333] positive | +0.117 [+0.091, +0.145] positive | +0.146 [+0.115, +0.180] positive |

The baselines, dive by dive:

| contrast | 11-16-02 (D, measured) | 12-15-12 (E, measured) | 12-17-59 (E, measured) | 12-20-22 (E, assumed) | 13-04-17 (F, assumed) |
|---|---|---|---|---|---|
| full − late fusion: camera delivered, sonar predicted | +0.02896 [+0.00868, +0.05361] | +0.00197 [−0.00284, +0.00750] | +0.00697 [+0.00115, +0.01297] | +0.00067 [−0.00078, +0.00289] | +0.00088 [+0.00059, +0.00124] |
| full − late fusion: sonar delivered, camera predicted | +0.00302 [−0.00792, +0.01461] | +0.00690 [+0.00067, +0.01536] | −0.00086 [−0.00343, +0.00108] | −0.00185 [−0.00626, +0.00063] | +0.00152 [+0.00069, +0.00256] |
| full − structure-free grid, sonar forecast (1, 2] s | +0.1021 [+0.0855, +0.1197] | +0.0330 [+0.0040, +0.0636] | +0.0018 [−0.0109, +0.0205] | +0.0085 [−0.0006, +0.0204] | +0.0190 [+0.0164, +0.0216] |
| full − structure-free grid, camera forecast (1, 2] s | −0.0172 [−0.0343, −0.0019] | −0.0056 [−0.0249, +0.0229] | −0.0116 [−0.0351, +0.0022] | −0.0003 [−0.0082, +0.0103] | −0.0300 [−0.0343, −0.0253] |
| full − persistence, sonar forecast (1, 2] s | −0.6991 [−0.8795, −0.5368] | −0.1057 [−0.1882, −0.0148] | +0.0562 [+0.0218, +0.0827] | −0.0032 [−0.1053, +0.0609] | +0.0971 [+0.0893, +0.1046] |
| full − persistence, camera forecast (1, 2] s | +0.02041 [−0.00398, +0.04784] | +0.06592 [+0.01031, +0.12869] | −0.00530 [−0.03573, +0.01753] | +0.01406 [+0.00012, +0.03235] | −0.03330 [−0.04206, −0.02329] |
| sonar retention after 2 s: full − persistence | −0.7077 [−0.9148, −0.5350] | −0.1262 [−0.2358, −0.0233] | +0.0635 [+0.0350, +0.0823] | +0.0019 [−0.1048, +0.0720] | +0.0594 [+0.0481, +0.0708] |

- **Persistence beats the engine on the dive that dominates the measured stratum.** Repeating the last ping forecasts
  the sonar 1–2 s ahead better than the engine on `11-16-02` (by 0.70) and `12-15-12` (by 0.11), and worse on
  `12-17-59` (by 0.056) and `13-04-17` (by 0.097). The same holds for sonar retention after a 2-s dropout. So the
  engine's large P3-sonar and P4-sonar gains on `11-16-02` are gains over its own ablations on a dive where a trivial
  baseline does better still. An untested explanation: the ledger's 0.5-s half-life lets the belief relax toward the
  prior over 1–2 s, which costs most where consecutive pings change little (D15 §5). The run did not measure how much
  the sonar scene changed, and the vehicle-motion strata do not separate these dives: all 8 clips of `12-15-12` are
  high-motion, and on `13-04-17`, where the engine wins, half the clips are low-motion (D15 §7).
- **The structure-free grid forecasts the camera better than the engine** at 1–2 s (−0.020 pooled), with a negative
  estimate on every dive; the per-dive intervals exclude 0 on `11-16-02` and `13-04-17`. For the sonar, the engine
  beats the grid (+0.031), as the D12 guard required. On fitting data the structure prior had added little (D14 §7);
  on the test dives, structure helps the sonar forecast and hurts the camera's.
- **Against late fusion,** the integrated engine is better when the camera is delivered and the sonar predicted (+0.020
  on the measured dives, +0.006 over all), and shows no difference the other way. Late fusion combines two independent
  single-sensor beliefs at the output. P2 finds that the delivered camera stream's content does not matter, so this
  gain does not come from the frames delivered during the probe. It comes from the integrated belief's state before the
  probe, or from late fusion's way of combining two beliefs; the run does not separate the two.
- **Against single-sensor beliefs** (+0.49 and +0.14): these beliefs never see the other sensor at all, so the gain
  measures the value of that sensor's own past, not transfer between the sensors.
- **Regeneration** (proposing new hypotheses during revision) adds nothing measurable to the sonar forecast over all
  dives (+0.001 [−0.0005, +0.0026]). On the assumed-sync dives it adds a difference below the floor (+0.0017
  [+0.0008, +0.0028]).
- **Stream-swap detection works.** Swapping in a partner's stream makes the belief more surprised than the true stream
  does: for the camera stream in 59% of clips (73% on the measured dives), and for the sonar stream in 83%.
- **The grid's own matched − mismatched contrast is exactly zero,** as it must be: the grid ignores the other sensor.
  This is the negative control for P2's machinery.
- **The exploratory sonar→camera contrasts** (P1, not validated) show no difference against the matched partner. Against
  a random partner on the assumed-sync dives there is a difference smaller than the floor (+0.0014).

### Calibration, coverage and lineage

| condition | sonar forecast | camera forecast | sonar one-step | camera one-step |
|---|---|---|---|---|
| full | 0.057 | 0.026 | 0.036 | 0.011 |
| full_fresh | 0.138 | 0.057 | — | — |
| no_memory | 0.166 | 0.056 | 0.165 | 0.070 |
| late_fusion | 0.057 | 0.031 | 0.036 | 0.016 |
| grid | 0.070 | 0.012 | 0.037 | 0.007 |
| persistence | 0.047 | 0.012 | 0.053 | 0.018 |

| condition | any hypothesis > 0.01, h0 / h1 / h2 | leading hypothesis, h0 / h1 / h2 |
|---|---|---|
| full | 0.882 / 0.807 / 0.731 | 0.879 / 0.803 / 0.718 |
| no_regeneration | 0.882 / 0.808 / 0.727 | 0.879 / 0.802 / 0.715 |
| no_memory | 0.563 / 0.402 / 0.342 | 0.559 / 0.394 / 0.334 |
| grid | 0.850 / 0.765 / 0.650 | 0.850 / 0.765 / 0.650 |

- **Calibration.** The continuous belief's sonar forecast (ECE 0.057) is better calibrated than fresh inference
  (0.138) and no memory (0.166), about equal to late fusion (0.057), and worse than persistence (0.047). Its camera
  forecast (0.026) has about twice the calibration error of the grid and persistence (0.012).
- **Coverage (amendment 5).** Hypotheses with weight above 0.01 cover 88%, 81% and 73% of the withheld sonar events at
  h0, h1 and h2, against the grid's 85%, 77% and 65%; the leading hypothesis alone covers almost as much. Regeneration
  changes coverage by under 0.5 percentage points. Without memory, coverage falls to 56%, 40% and 34%.
- **Lineage.** Over the unshifted run, the full engine's leading hypothesis changed 5,267 times: by reweighting 1,927,
  modification 2,808, replacement 376 and regeneration from scratch 156. It created about 950,000 candidate hypotheses,
  most of them replacements, and pruned each step back to the best by weight, reserving structurally diverse ones.

| condition | lead changes: reweight / modify / replace / from scratch | hypotheses created: modify / replace / from scratch |
|---|---|---|
| full | 1,927 / 2,808 / 376 / 156 | 59,217 / 616,874 / 273,589 |
| no_regeneration | 2,659 / 2,432 / 0 / 0 | 47,937 / 0 / 314 |
| no_memory | 0 / 0 / 0 / 36,728 | 0 / 0 / 208,716 |
| sonar_only | 1,589 / 2,343 / 200 / 43 | 34,390 / 336,399 / 150,542 |
| camera_only | 301 / 508 / 86 / 91 | 4,519 / 46,569 / 44,614 |

### The fish checks (descriptive)

On the sealed fish-test dive (`17-35-22`, site C; 72 boxes in 3 tracks) there are 61 matched camera–sonar boxes and
11 camera-only boxes. All 61 matched boxes are in the "far" stratum (1.04–1.35 s between frame and ping). So these
checks include more than a second of vehicle and fish motion, and they do not measure calibration. They are
descriptive: one dive, one site.

| lens | median absolute bearing residual (quartiles) | median signed residual | bearing spans overlap | box centre inside the beam band | box overlaps the beam band |
|---|---|---|---|---|---|
| released (fitted partly on this dive: in-sample) | 4.3° (3.8–5.0) | −3.9° | 90% | 41% | 80% |
| refit on the fish-development dive (independent) | 5.3° (4.6–6.2) | −4.8° | 93% | 41% | 80% |

The beam band uses the uncalibrated vertical geometry (D12), so the last two columns are a consistency check, not a
measurement. An unannotated fish is not an absent fish.

### Compute and cost

- **The confirmatory run:** 44,998 container-seconds (one core and 6 GiB each) for 1,561 recorded seconds, $1.40 in
  the ledger. The unshifted plan (nine conditions with all their probes) took 12.79 container-seconds per recorded
  second, about 13 container-minutes and $0.02 per minute of recording; each of the six shifts took 2.44–2.83.
- **The sealed fetch and caches:** $0.07. **The demonstration build:** $0.02.
- **The verification:** 48,288 container-seconds, $1.49. **The instruction-set diagnostic** (post hoc): $0.09. **The
  demonstration's two page rewrites:** $0.001.
- **After the report (D16, post hoc):** the bottleneck diagnostic, the five-panel demonstration's rebuild and its
  screenshots, $0.66 in all. B2's 27 tree jobs cost $0.46 and B1's nine engine chunks $0.17.
- **In all:** $8.15 in the ledger for the whole of Stage 10, against the $50 cap (Modal only, CPU only, no GPU). The
  largest items were the structure-prior sweeps ($3.05), the confirmatory run's 133 jobs and their verification
  ($2.89), and the pilots ($0.89). Modal's own billing report, which counts whole hours only, gave $7.53 up to its last
  complete hour at the last reconciliation.

## The demonstration (deliverable 8)

A password-protected web page on Modal. `experiments/stage_10_demo.py` builds its data on Modal from the confirmatory
run, and `experiments/stage_10_demo_app.py` serves it from the Volume behind HTTP Basic auth, checked against the Modal
Secret `open-sea-stage-10-demo` that the user created. It runs at most one container and scales to zero when idle. Its
address is not in the repository.

- **Three sequences, chosen by the rule fixed in `PROTOCOL.md`** among the 19 low-motion test clips of the
  measured-sync dives:
  - the largest camera→sonar gain (+0.0076 bits per cell);
  - the largest sonar→camera gain (+0.0105; exploratory, since P1 is not validated);
  - the most negative camera→sonar gain, the failure case (−0.0041).

  All three come from `11-16-02`. They are the extremes of the per-clip gains, so they show what the engine did on
  those clips, not a typical effect. The page says so and shows the pooled and per-dive results beside them.
- **What each sequence shows,** for every ping and frame from 2 s before the clip to its end (169–175 events).
  After the report, the page was redesigned around five panels on one screen (D16). That was a change of display only:
  the engine, its selection and its numbers are unchanged.
  1. **Optical perception:** the camera frame, downsampled to 480 pixels wide, with the camera's texture events
     outlined on the model's grid (bearing sector × image band).
  2. **Acoustic perception:** the sonar ping drawn as a fan, with its strong returns outlined. The fan is a display
     rendering; the model works on the bearing × range grid.
  3. **The internal world:** the engine's own state, seen from above (sensor-relative bearing and range) and from the
     side (heights from uncalibrated geometry). Four colours keep apart measured sonar evidence, measured camera
     evidence (bearing and band, no range), inferred structure and unresolved regions. The palette was checked with a
     colour-vision validator in dark and light modes.
  4. **Imagination:** the three leading hypotheses, as cards. Each card shows the structure seen from above, its
     weight and lineage, and what it predicts the next ping and frame will register: per-cell event probabilities,
     labelled "not a generated image". Grey outlines mark cells where a prediction differs from the leading
     hypothesis's by at least 0.012, and each card counts them.
  5. **Belief revision:** at each incoming observation, it shows:
     - how well the belief predicted it;
     - what each leading hypothesis, named by id, had predicted for it;
     - the weights before and after;
     - how many hypotheses were proposed and removed;
     - any change of the leading hypothesis.

  Below the panels:
  - a timeline of each observation's score, marking the probes and the changes of leading hypothesis, with a table
    view;
  - at each probe, the matched and mismatched cross-modal predictions;
  - the confirmatory results, pooled and per dive.
- **Why the three cards' predictions often look alike.** Each hypothesis's predicted events combine its structure with
  the evidence the belief holds in memory. Where that evidence is strong, it decides the prediction.
  - In the camera→sonar sequence, the second and third hypotheses predict the next ping identically to the leading
    one in every cell, at 8-bit precision, in 65% of cases. For the next frame, it is 92% (`BOTTLENECK.md`).
  - The page says so in a caveat and beside the cards.
- **Caveats on the page:**
  - the size of the test set and the per-dive reading;
  - the missing hardware synchronization;
  - the uncalibrated vertical geometry;
  - events, not images;
  - that each hypothesis's prediction combines its structure with the evidence in memory (added in D16);
  - the sensor-relative representation;
  - P1's failed validity check;
  - the sparse fish annotations;
  - the selection at the extremes.

  Two more lines are computed from the run's own records:
  - the engine minus persistence (sonar forecast, measured-sync dives) and minus the structure-free grid (camera
    forecast, all dives);
  - the verification's outcome.
- **Protection:** requests without credentials or with wrong ones get 401 (checked from the command line after
  deployment). The page sends noindex and no-framing headers and a content-security policy that admits only its own
  files. A global lockout refuses everyone for up to a minute after 20 failed sign-ins within 60 s (review finding 15,
  disclosed in `PROTOCOL.md`).
- **Inspection, so far:**
  - **The five-panel page:**
    - It was checked on a local build from synthetic data.
    - It was then checked with the real sequences by headless-Chromium screenshots taken on Modal. Those read the
      Volume's static files without signing in, in dark and light modes, and showed no console errors.
    - In Linux fonts at 1440 × 900, the colour key wraps to two lines, and the lead-change maps fall just below the
      fold (the page scrolls).
  - **The user** reviewed an exported copy of the earlier page.
  - **The deployed page itself** has **not** been looked at signed in: the app's browser pane shows the 401 page and
    offers no sign-in prompt for HTTP Basic auth. On it, only the refusal of requests without valid credentials is
    checked.
  - **The record:** the summary the page reads (its sequences, primaries and eleven caveats) is recorded in
    `results/stage_10/confirm_v1_demo.json`.

## Figures (deliverable 9)

Nine PNGs in [`figures/`](figures/) (848 KB in all), drawn by `experiments/stage_10_figures.py` from the numerical
summaries only. Each carries its own caption.

| file | what it shows | source |
|---|---|---|
| [`emission_pit.png`](figures/emission_pit.png) | PIT histograms of 6-observation window counts: the first emission models (A1, C1) against the chosen ones (A2, C2), on the validation dive and the D1 held-out part | D10, D11 |
| [`compass_lag.png`](figures/compass_lag.png) | the residual between sonar bearing registration and the compass rotation, by compass lag | D3 |
| [`ego_translation.png`](figures/ego_translation.png) | ego-translation measured by registering sonar pings (not corrected), against one range bin | D4 |
| [`structure_sweep.png`](figures/structure_sweep.png) | the structure-prior sweep on fitting clips: the re-run on the fixed code, which was used, against the first run | D12, D14 §7 |
| [`primaries.png`](figures/primaries.png) | the five primaries: pooled, the run-level sensitivity interval, and each dive's own estimate | confirmatory |
| [`primary_strata.png`](figures/primary_strata.png) | each primary in its sync strata and in the two motion strata | confirmatory |
| [`offset_curve.png`](figures/offset_curve.png) | the offset-shift curve, shifted minus unshifted; the caption gives the run-edge confound | confirmatory, D15 §5 |
| [`secondaries_measured.png`](figures/secondaries_measured.png), [`secondaries_all.png`](figures/secondaries_all.png) | baselines and ablations on the measured-sync dives and on all test dives, on a symmetric-log axis | confirmatory |

## Capabilities and limitations (deliverable 11)

**What the prototype does, on real recordings:**
- **Runs the whole loop on real data, cloud-only.** It ingests SOVIS straight into cloud storage, puts both sensors on
  one clock keyed on the real ping IDs (each ping counted once), and runs belief → predicted measurement events →
  comparison → revision at every ping and frame, with causal prefixes and no random numbers. A re-run reproduced
  118 of the 133 confirmatory jobs exactly; the other 15 differed across CPU instruction sets (see "Integrity").
- **Stays a generative model.** It keeps structural hypotheses (surface, compact objects, unknown sectors), imagines
  measurement events for both sensors by sampling, revises by reweighting, modifying, replacing and building from
  scratch, and records the lineage. Every geometric quantity carries a measured or inferred flag.
- **Remembers.** Through a 2-s dropout of either sensor, its memory predicts the returning ping or frame better than
  the same engine without memory, on every test dive that yields clips (P3).
- **Revises rather than rebuilds.** Continuous revision forecasts both sensors better than a belief rebuilt from the
  latest ping and frame on the measured-sync dives (P4), with the two exceptions noted above.
- **Notices a swapped stream.** A partner's stream surprises the belief more than the true one in 59% (camera) and 83%
  (sonar) of clips.
- **Keeps its hypotheses wide enough.** Hypotheses with weight above 0.01 cover 88%, 81% and 73% of the withheld sonar
  events at the three horizons, more than the structure-free grid.
- **Is cheap.** One run of the integrated engine with its forecast and delivery probes (an offset-shift run) took
  2.4–2.8 s of one CPU core per recorded second; the whole evaluation, nine conditions with all their probes, 12.8 s,
  about $0.02 per minute of recording. No GPU was used. The engine was not timed without probes.

**What it does not do, or does not yet show:**
- **No cross-modal transfer was detected.** The true camera stream predicts the withheld sonar no better than a
  matched mismatched one (P2), and misaligning the camera by up to 1 s never hurts by more than the floor. Effects up
  to about the 0.002 floor are not excluded. The sonar→camera direction could not be tested as a primary (P1): the camera's texture
  events do not register the annotated fish at the engine's cell size.
  - **Where it stops, on the two development dives** (post hoc; [`BOTTLENECK.md`](BOTTLENECK.md)):
    - **The engine's single-sensor prediction** trails a flexible predictor on the same sensor's history by 0.073
      bits per cell (sonar) and 0.038 (camera).
    - **On the D1 held-out part,** camera→sonar information that such a predictor finds goes unused by the engine.
      Camera evidence reaches the sonar prediction only through the structural hypotheses, and each cell's sonar
      evidence memory dominates that cell's prediction.
    - **On the validation dive,** the camera's information is redundant with the sonar's own history.
    - **The vertical link is too weak** to carry the sonar→camera direction.
- **It does not beat simple baselines everywhere.** P3 and P4 compare the engine with its own ablations. Persistence
  forecasts the sonar better on two of the five dives, with intervals excluding 0 (`11-16-02` and `12-15-12`). The
  structure-free grid forecasts
  the camera better (−0.020 pooled), with a negative estimate on all five dives and an interval excluding 0 on two. The
  engine's camera forecast is less well calibrated than either baseline's (ECE 0.026 against 0.012). Regeneration adds
  nothing measurable over all dives.
- **Integration beats late fusion clearly in one direction, for a reason the run cannot name.** Pooled, the integrated
  belief predicts the sonar better when the camera is delivered (+0.006 over all dives), and shows no difference the
  other way, although two dives show small gains there too (`12-15-12` +0.0069, `13-04-17` +0.0015). Since the
  delivered frames' content does not matter (P2), the gain comes from the belief's state before the probe or from late
  fusion's way of combining two beliefs.
- **The structural hypotheses' effect is small on fitting data and mixed on the test dives.** On fitting data they
  changed the predictions by about the effect floor, and only where evidence was missing (D14 §7). On the test dives,
  against the structure-free grid, they helped the sonar forecast at 1–2 s (+0.031) and hurt the camera's (−0.020).
- **The geometry is sensor-relative and partial.** Only rotation is compensated (from the compass). There is no
  translation correction and no platform position. The vertical geometry is uncalibrated, so elevation is an inferred
  interval of image bands through a weak link (r = 0.25). No 3D is claimed.
- **Predictions are measurement events on a coarse grid,** 2.5° sectors × 32 log-range bins and 6 image bands. The
  system generates no images.
- **The camera evidence is a fixed texture statistic.** No learned optical encoder was used. On the development dives,
  the continuous contrast that the binary events threshold carries about three times their cross-modal information
  (`BOTTLENECK.md`).
- **The emission models are still misspecified.** Runs of sonar returns last longer than three independent classes
  allow, and C2 predicts more high window counts than the validation dive shows.
- **The evidence base is narrow.** Six test dives from three sites, one of which yields no clip. The measured-sync
  results rest mostly on one dive (`11-16-02`, 42 of 69 clips), and the assumed-sync dives' offsets can be off by about
  ±0.4 s. The fish checks are descriptive: all 61 matched boxes sit more than a second from their pings.
- **The ledger forgets fast.** Its fixed 0.5-s half-life may explain the loss to persistence on those two dives (D15
  §5), but this was not tested.
- **Its results are not exactly reproducible across hardware.** Last-bit differences between CPU instruction sets can
  flip a near-tie in the engine's pruning, after which the hypotheses and the scores diverge: 15 of 133 confirmatory
  jobs differed on re-run, by up to 121 bits in a per-clip sum (see "Integrity"). A next protocol should pin numpy's
  and OpenBLAS's instruction-set dispatch, or pre-register a tolerance for the verification.

## Disclosures

- **Deviations from the approved plan,** all decided before the freeze: the fish-development dive split (D1); 5-s clips
  inside runs (D6); A2 as a three-class latent emission model (D10–D11); no DINOv2 features; no separate arbitration
  module, and no conflict-detection AUROC (there is no labelled conflict in the data); P1 unavailable (D12);
  ego-translation measured, not corrected (D4); the offset shift moves the camera stream only (D13 addendum).
- **Stage 9's caveats carry over unchanged:** the Stage 9 training-verification discrepancies and the permanent
  historical Stage 9.1 seed-scan failure. No frozen test was changed.
- **The independent code review and the pilots (D14).** Before the freeze, a read-only reviewer reported 23 findings,
  and all were addressed (the table is in `PROTOCOL.md`). The one that would have changed a confirmatory number let the
  vehicle pitch from the withheld sonar, or from the partner, reach the probes. Pitch is now held at its probe-time
  value in every probe. Pilot v1 ran before the fixes and is kept; pilot v2 ran after them, and the D12 structure-prior
  sweep was re-run on the fixed code, where it chose the same setting with smaller margins.
- **Smaller pre-freeze items (D14):** the D1 fitting part holds no matched fish box, so the lens refit uses the held-out
  part, where its checks are in-sample. The one-step measure predicts each event with that event's own recorded
  settings. The engine's unresolved flag is shown in the demonstration but not aggregated. The numerics check saw one
  hardware presentation. The confirmatory containers run BLAS on one thread.
- **Found after the freeze (D15).** Nothing found after the freeze changed an analysis number; every change after it
  was to an unpinned file.
  - P2 came out 11 times less precise than the pilot projected, and the other primaries 1.5–1.7 times (§4).
  - Persistence beats the engine's sonar forecast on two test dives (§5). The explanation offered there is untested,
    and its heading's "where the scene holds still" goes beyond what the run measured (§7).
  - The offset-shift curve mixes misalignment with slightly less camera evidence at run edges (§5).
  - All 61 matched fish boxes on the fish-test dive sit more than a second from their pings (§5).
  - The demonstration build failed on the display label of an object outside the camera image. That label, and the
    one for objects beyond the sonar grid, were fixed with a regression test, and two caveats were added to the page
    (§6).
  - The verification failed its exact rule on 15 of 133 jobs, all re-run on a different CPU instruction set. With the
    two affected unshifted tables swapped in, the pooled primaries move by at most 7e-7 bits per cell and the per-dive
    values by at most 6e-6, with no verdict change (§7; "Integrity").
  - P4-sonar reverses on the assumed-sync dive `12-20-22`, outside P4's primary scope (§7).
  - The earlier-seed scan `test_no_earlier_seed_in_stage_10_files` now fails on
    `results/stage_10/confirm_v1_summary.json`. A cell count and the decimal digits of one score in that file equal
    seed values of earlier stages; neither is a seed. The test is left unchanged and the failure disclosed (§6).
- **After the report (D16): a five-panel demonstration and a bottleneck diagnostic.** Both are post hoc, and both were
  asked for after the user reviewed an exported copy of the page.
  - **What changed:** the page's display, and new unpinned code (`experiments/stage_10_bottleneck.py`,
    `tests/test_stage_10_bottleneck.py`). Nothing changed a confirmatory number, a frozen file or the engine, and the
    sealed test dives were not re-analysed.
  - **The diagnostic's rules** were fixed in D16 before it ran. Two additions came after its results were read, and
    `BOTTLENECK.md` labels both: checks on the diagnostic itself, and the engine's absolute score level next to the
    probe's.
  - **Two attribution readings were corrected in review before the report was written** (D16 addendum).
  - **DINOv2 features were not run,** by the pre-set rule.

## Integrity

- **Protected snapshot:** every Stage 1–9 file's SHA-256 is recorded in
  `research/stage_10/protected_sha256_before_stage_10.json` and checked by `python3 experiments/stage_10.py --check`.
- **Seeds:** fresh `*_SEED_10` seeds, imported by name everywhere; the seed scans run in both directions.
- **The freeze:** the protocol was frozen on 2026-12-08 at 18:31:45 (UTC−5), before any sealed file was downloaded.
  `protocol.json`'s SHA-256 (`b5870194…`) is recorded in `protocol_sha256.txt`. `protocol.json` also binds
  `PROTOCOL.md` (whole-file SHA-256) and the decision log as it stood at the freeze: the first 60,533 bytes of
  `DECISIONS.md` and their SHA-256. Later decisions are appended after those bytes. Every confirmatory job checks the
  protocol, the model files and the analysis code against it on Modal before reading anything.
- **Verification: the exact rule failed on 15 of 133 jobs** (`results/stage_10/confirm_v1_verify.json`; D15 §7). The
  verification re-ran all 133 confirmatory jobs on fresh containers (every re-run completed) and compared each stored
  table exactly.
  - **What matched:** 118 jobs were identical, including 17 of the 19 unshifted jobs that feed the primaries and
    secondaries, and 101 of the 114 offset-shift jobs. The summary and the fish checks, recomputed from the stored
    tables, were identical too. That shows the summary is deterministic given the tables; it does not show that re-run
    tables would reproduce it.
  - **What differed:** two unshifted jobs (`12-15-12` chunk 0 and `13-04-17` chunk 4) and 13 shift jobs. In each of
    them, the runs, clips, motion strata, parameters, camera dropouts and partners matched. Only the engine's outputs
    differed: the score tables and calibration bins in all 15, the lead changes in 3, and the counts of created
    hypotheses in 4. Seven differ only at rounding level, by at most 1e-6 bits in a table entry (a clip's summed log2
    score for one condition, measure, sensor and horizon). In the other eight, the largest difference in an entry is
    0.04 to 121 bits. That is consistent with near-ties in pruning amplifying last-bit arithmetic differences.
  - **Hardware:** all 15 ran on hosts without AVX-512, where their stored runs had AVX-512. The instruction set of the
    118 identical re-runs was not recorded. This is the risk the pre-freeze numerics check could not rule out, since
    it saw one hardware presentation (D14).
  - **A post-hoc diagnostic** (`results/stage_10/confirm_v1_isa_diagnostic.json`, with its rule fixed in the code
    before it ran) re-ran the two differing unshifted jobs. Both landed on AVX2-only hosts, so it could not test the
    AVX-512 side. All four of its runs reproduced the verification's recorded differences exactly, so the AVX2 result
    is repeatable. With those two AVX2 tables in place of the stored ones, no pooled primary estimate or interval bound
    moves by more than 7e-7 bits per cell, no per-dive value by more than 6e-6, and no verdict changes. The effect of
    the 13 differing shift jobs on the offset-shift curve was not computed.
  - **So:** the confirmatory numbers are the recorded run's. They are not verified bit for bit across hardware, and
    for the primaries the hardware difference that occurred is far below the effect floor.

## Completion status

Status levels: implemented, executed, verified and scientifically supported. "Supported" holds for these six test
dives and this one run only.

| part | implemented | executed | verified | scientifically supported |
|---|---|---|---|---|
| 10.1 ingestion, synchronization and calibration audit, partitions | yes | yes | every fetched data file matched its Git LFS digest | descriptive |
| 10.2 measurement functions and emission models | yes | yes | checked once on held-out development data | A1 and C1 **failed** their check; A2 and C2 pass it, with misspecification left |
| 10.2 the camera validity gate (D12) | yes | yes | yes | seabed **passes**; fish **fails**, so P1 is unavailable |
| 10.3 P2, camera→sonar | yes | yes | not bit for bit: 17 of 19 unshifted jobs identical | **no**: no difference detected, effects up to about the floor not excluded |
| 10.3 P3, retention | yes | yes | not bit for bit: 17 of 19 unshifted jobs identical | **yes,** against the engine's own ablation, on every test dive that yields clips |
| 10.3 P4, revision | yes | yes | not bit for bit: 17 of 19 unshifted jobs identical | **yes,** against fresh inference on the measured-sync dives, with two exceptions |
| baselines and ablations | yes | yes | not bit for bit: 17 of 19 unshifted jobs identical | **mixed:** persistence (sonar, two dives) and the grid (camera) beat the engine |
| hypothesis coverage, lineage, stream-swap detection | yes | yes | not bit for bit: 17 of 19 unshifted jobs identical | coverage above the grid; regeneration adds nothing measurable over all dives |
| the offset-shift curve and the sync strata | yes | yes | not bit for bit: 13 of 114 shifted jobs differ | descriptive; the shift curve has the run-edge confound |
| the fish checks | yes | yes | identical on re-run | descriptive only |
| the demonstration | yes | deployed | refuses requests without valid credentials | not evidence |
| the bottleneck diagnostic (D16, post hoc, development dives) | yes | yes | not re-run | descriptive: the single-sensor gap is the largest measured; on one within-dive part, information the engine does not use |

| deliverable | where | status |
|---|---|---|
| 1. the ingestion pipeline | `src/realsea_data.py`, `experiments/stage_10_cache.py`, `experiments/stage_10_modal.py` | executed: 98 data files, 32.0 GB, straight into the Volume, each matching its Git LFS digest |
| 2. the synchronized visualization | the demonstration | deployed |
| 3. the adapted perception components | `src/realsea_sonar.py` (A1, A2), `src/realsea_camera.py` (C1, C2), `experiments/stage_10_fit.py` | fitted on the training dives; A1 and C1 kept as negative results |
| 4. the shared representation | `src/realsea_world.py` | implemented and executed |
| 5. the integrated real-data engine | `src/realsea_world.py`, `experiments/stage_10_run.py`, `experiments/stage_10_eval.py`, `experiments/stage_10_confirm.py` | executed on the sealed dives; re-run: 118 of 133 jobs identical |
| 6. checkpoints and reproducibility | fitted models on the Volume, their digests in `protocol.json`; `experiments/stage_10_modal.py::verify` | models checked against their digests by every job; the verification failed its exact rule on 15 of 133 jobs, all run on a different CPU instruction set |
| 7. the comprehensive report | this README, with `PROTOCOL.md`, `DECISIONS.md`, `MANIFEST.md` and, after the report, `BOTTLENECK.md` | written from the confirmatory run; the bottleneck diagnostic is post hoc |
| 8. the working demonstration | a password-protected page on Modal, five panels | deployed; refuses requests without valid credentials; the real page checked by screenshots on Modal from the Volume's files; not yet inspected signed in (the app's browser pane cannot sign in with HTTP Basic auth) |
| 9. publication-quality figures | [`figures/`](figures/) | nine PNGs, 848 KB |
| 10. the outreach summary | [`OUTREACH.md`](OUTREACH.md) | written |
| 11. capabilities and limitations | above | written |
| 12. the roadmap | [`ROADMAP.md`](ROADMAP.md) | written; nothing in it is started or authorized |
