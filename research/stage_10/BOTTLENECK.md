# Stage 10: where cross-modal transfer stops (the D16 bottleneck diagnostic)

The confirmatory run found no camera→sonar transfer on the test dives (P2: +0.00003 bits per cell [−0.00184, +0.00175],
69 clips). This diagnostic asks why. It examines five candidate sources: the dataset's calibration, synchronization,
the perception encoders, the observation models and the internal representation.

**Status.**
- It is post hoc, and it runs on **development data only**: the validation dive `16-27-15` (site B, yaw sync, 72 clips)
  and the D1 held-out part of `17-04-02` (site C, seabed sync, 44 clips).
- The rules were fixed in `DECISIONS.md` D16 before anything ran. Two additions came after the results were read (the
  D16 addendum), and both are marked as post hoc wherever they appear:
  - checks on the diagnostic itself, including the demonstration's agreement numbers;
  - the engine's absolute score next to the probe's.
- Nothing here changes a confirmatory number, a frozen file or the engine, and the sealed test dives were not
  re-analysed.
- The diagnostic was executed once. It was not independently re-run.

Units are bits per cell (log2 score per observed cell; higher is better), with 95% clip-bootstrap intervals stratified by
dive. A result **clears** the Stage 10 effect floor when its interval excludes 0 and |estimate| ≥ 0.002. An interval that
excludes 0 with a smaller estimate reads "below the floor". Readings say "consistent with", never "caused by". Within-dive
intervals describe these two development parts, not the ocean at large.

## In brief

**On both development dives, the largest gap measured is single-sensor, not cross-modal (post hoc).**
- With nothing from the camera during the 2-s withholding, the engine predicts the withheld sonar at −0.568 bits per
  cell.
- A flexible predictor that sees only the sonar's own history (gradient-boosted trees, "S") reaches −0.494 on the same
  cells.
- The gap is −0.073 [−0.086, −0.061]: −0.067 on `16-27-15` and −0.085 on `17-04-02`.
- For the camera as the target, the gap is −0.038 [−0.049, −0.028].
- That is about 8 times the pooled true-minus-mismatched gain of the history-plus-camera predictor with continuous
  camera features at zero shift (+0.0091), and 24 times the gain with the engine's own camera events (+0.0031). On
  `17-04-02` it is 4.5 times the same gain there (+0.0186).
- The gap holds on `16-27-15`, where the predictor had no training data from that site, so it is not an artifact of
  training on the target dive.

**`17-04-02`, held-out part (site C): the camera carries information about the sonar that the engine does not use.**
- The same kind of predictor, given the sonar's history plus the camera stream, scores better with the true stream than
  with a covariate-matched mismatched one:
  - +0.0076 [+0.0010, +0.0158] with the engine's own binary texture events;
  - +0.0186 [+0.0106, +0.0287] with the continuous contrast and luminance those events threshold.
- The engine on the same probes and cells: +0.00002 [−0.00025, +0.00029].
- Even the most extreme camera inputs move the engine's sonar score there by less than the floor, against the copy that
  received nothing:
  - every texture cell an event: −0.00052 [−0.00198, +0.00099];
  - no events: −0.00044 [−0.00128, +0.00024].
  
  The all-events stream still changes the leading structure in 89% of probes.
- **Caveat:** this is within-dive. The predictors' training included this dive's D1 fitting part, separated from the
  held-out part by a guard, so the result does not show transfer across sites.

**`16-27-15` (site B): what the camera knows about the sonar, the sonar's own history already knows.**
- Camera features alone predict the sonar better with the true stream than with the mismatched one: +0.0298 [+0.0023,
  +0.0589].
- Once the sonar's history is in the model, no gain is detected: +0.0037 [−0.0014, +0.0101] (continuous features) and
  +0.0006 [−0.0009, +0.0021] (the engine's events).
- The predictors had no training data from site B.

**In the other direction (sonar→camera), the engine's transfer is slightly harmful.**
- The true sonar stream predicts the camera a little worse than a mismatched one: −0.00145 [−0.00267, −0.00036], below
  the floor. With the sonar's evidence at full weight, the deficit clears the floor: −0.00258 [−0.00381, −0.00145].
- This is consistent with the weak vertical link between the sensors (B3: r = 0.20–0.39 on development data).
- This direction was already exploratory, because the camera events were not validated for compact structure (D12).

**The sync and calibration answers.**
- **Sync:** the cross-modal information is time-local. Using camera frames from 0.25 s earlier halves the gain, so the
  ±0.4-s error of the assumed sync offsets matters. On these measured-sync dives, though, the curve's shape fits
  look-ahead as well as a clock offset, so no misalignment is shown.
- **Horizontal calibration:** it carries the information. Mirroring the bearing removes about two thirds of it.
- **Vertical calibration:** it carries little. Pooling the camera's elevation bands keeps about 70%, and the vertical
  link is weak.

**For the test dives:** the P2 null rests mostly on site D (`11-16-02`, 42 of 69 clips), which this diagnostic did not
examine.

## The five candidates

| candidate | what the diagnostic found (development dives) | reading |
|---|---|---|
| **observation models** (single-sensor) | the engine's sonar prediction trails a flexible predictor on the sonar's own history by 0.073 bits per cell, and its camera prediction by 0.038, on both dives (post hoc) | the largest limit measured; it is single-sensor. It cannot be split here between the emission model, the evidence memory and the dynamics |
| **observation models** (cross-modal weighting) | setting the delivered sensor's evidence tempering to 1 releases no camera→sonar gain (−0.00065, below the floor). In sonar→camera it makes the true stream worse than a mismatched one (−0.00258) | the weighting does not hide usable camera evidence. In sonar→camera, the tempering limits harm from a misspecified link |
| **internal representation** | where information exists (`17-04-02`), the engine uses none of it. There, extreme camera input reorganizes the leading structure but barely moves the predicted sonar (mean change 0.0055 in probability) | consistent with the coupling between the structural hypotheses and the per-cell sonar evidence memory being where the camera's information is lost |
| **perception encoders** | the engine's binary events carry detectable information pooled (+0.0031) and on `17-04-02` (+0.0076). The continuous encoder carries about three times as much, and only its nested gain is detected. DINOv2 was not run (the rule) | the binary encoder loses part of the information, not all; it is not the main block |
| **calibration** | the information is mostly bearing-registered (mirroring removes about two thirds). Pooling bands keeps about 70%. The vertical link explains 4–15% of altitude variance | horizontal calibration is adequate for what was found. The vertical calibration limits the surface (sonar→camera) pathway |
| **synchronization** | the gain halves when the camera is shifted 0.25 s earlier, and rises or plateaus when it is shifted later, on both dives | sync error at the assumed offsets' scale (±0.4 s) could remove much of the information. On measured-sync dives, the shape fits look-ahead, not a demonstrated offset |
| **data** (not on the list) | on site B, the camera's information is redundant with the sonar's own history | there was little for the camera to add on site B |

How the camera reaches the sonar in the engine (`src/realsea_world.py`):
- **Two pathways, both through the structural hypotheses:**
  - camera evidence re-weights and revises the hypotheses (the plane or surface, compact objects, unknown sectors);
  - for a surface, the camera's top texture band constrains the surface's altitude through the fitted link, and the
    altitude sets the sonar onset.
- **What decides each cell's predicted sonar events:** a hypothesis's structure enters only as a prior over per-cell
  classes. That prior is combined with the cell's sonar evidence memory, which dominates wherever it is strong.
- This is why competing hypotheses often predict identical events (see "The demonstration's agreement numbers").
- The diagnostic separates the evidence weighting (the tempering probe) from the rest. It cannot separate the sonar
  observation model from the way the representation combines structure with the per-cell memory.

## What ran

All of it ran on Modal (`experiments/stage_10_bottleneck.py`, entrypoints in `experiments/stage_10_modal.py`), using the
pilots' probe times, partners and 2-s withholding, with P2's scoring: every withheld observation of the target sensor in
(0, 2] s, summed. There were 580 probes in 116 clips.

- **B1, coupling inside the engine (`bottleneck_b1`, which also runs B3).**
  - The full engine runs with its frozen parameters.
  - At each probe, copies of the belief receive one sensor while the other is withheld. They get nothing, the true
    stream, the covariate-matched mismatched partner's stream, an all-events stream, a no-events stream, or the true
    stream with that sensor's tempering set to 1.
- **B2, information in the data (`bottleneck_b2`).**
  - **The predictors:** LightGBM 4.7.0, deterministic, 200 rounds, 63 leaves, no bagging or feature subsampling. They
    predict each observed cell of each withheld observation.
  - **Training:** the measured-sync training dives (`15-22-33`, `15-37-26`, `15-51-01` at site A; `17-01-17`, `17-34-05`
    at site C) plus the D1 fitting part of `17-04-02`. A robustness row adds the assumed-sync training dives.
  - **Feature sets:** S (the target's own history, settings and cell position); S+X (S plus the other sensor's stream
    during the withholding); X (the other sensor and the settings only).
  - **Camera encoders:** e1 (the engine's binary texture events) and e2 (the continuous Weber contrast, with luminance
    mean and spread).
  - **Further analyses:** a mirrored-bearing control, a pooled-band control, overlap strata, and the sync curve.
- **B3, the link on development data:** the frozen link's correlation, recomputed.
- **Post hoc:**
  - **Checks on the diagnostic itself (`d16_checks`):** that B1 and B2 score the same cells, where the partners come
    from, and the demonstration's agreement numbers.
  - **The absolute levels (`d16_levels`):** added after the results were read.

## Results

### B1: coupling inside the engine

| contrast | pooled (116 clips) | `16-27-15` (72) | `17-04-02` held-out (44) |
|---|---|---|---|
| camera→sonar: true − mismatched | +0.00005 [−0.00009, +0.00019] | +0.00008 [−0.00005, +0.00021] | +0.00002 [−0.00025, +0.00029] |
| camera→sonar: true − none | +0.00004 [−0.00025, +0.00033] | −0.00004 [−0.00042, +0.00031] | +0.00018 [−0.00027, +0.00071] |
| camera→sonar: all events − none | −0.00566 [−0.00754, −0.00379] (**clears**) | −0.00861 [−0.01139, −0.00578] (**clears**) | −0.00052 [−0.00198, +0.00099] |
| camera→sonar: no events − none | −0.00023 [−0.00062, +0.00016] | −0.00010 [−0.00055, +0.00033] | −0.00044 [−0.00128, +0.00024] |
| camera→sonar: true at tempering 1 − mismatched | −0.00065 [−0.00113, −0.00020] (below the floor) | −0.00056 [−0.00110, −0.00006] (below the floor) | −0.00081 [−0.00173, +0.00006] |
| sonar→camera: true − mismatched | −0.00145 [−0.00267, −0.00036] (below the floor) | −0.00197 [−0.00318, −0.00082] (below the floor) | −0.00059 [−0.00320, +0.00170] |
| sonar→camera: true − none | −0.00189 [−0.00317, −0.00079] (below the floor) | −0.00153 [−0.00233, −0.00075] (below the floor) | −0.00247 [−0.00544, +0.00014] |
| sonar→camera: all events − none | −0.01207 [−0.01470, −0.00948] (**clears**) | −0.01404 [−0.01701, −0.01106] (**clears**) | −0.00881 [−0.01334, −0.00418] (**clears**) |
| sonar→camera: no events − none | +0.00597 [+0.00407, +0.00772] (**clears**) | +0.00421 [+0.00174, +0.00625] (**clears**) | +0.00886 [+0.00564, +0.01203] (**clears**) |
| sonar→camera: true at tempering 1 − mismatched | −0.00258 [−0.00381, −0.00145] (**clears, harmful**) | −0.00319 [−0.00450, −0.00189] (**clears, harmful**) | −0.00157 [−0.00434, +0.00060] |

How much the camera moves the engine's sonar prediction. Each copy is compared with the copy that received nothing:

| camera input | mean absolute change of predicted P: pooled (`16-27-15` / `17-04-02`) | leading structure differs: pooled (`16-27-15` / `17-04-02`) |
|---|---|---|
| true stream | 0.0013 (0.0013 / 0.0013) | 23.5% (20% / 29%) |
| mismatched stream | 0.0014 (0.0013 / 0.0015) | 27.3% (20% / 39%) |
| all events | 0.0106 (0.0136 / 0.0055) | 86.9% (86% / 89%) |
| no events | 0.0015 (0.0014 / 0.0016) | 24.5% (21% / 31%) |
| true stream, tempering 1 | 0.0025 (0.0021 / 0.0033) | 38.6% (30% / 53%) |

- The camera→sonar pathway has capacity on `16-27-15`: an all-events stream lowers the sonar score by 0.009 there.
  It has almost none on `17-04-02`.
- The true and mismatched streams move the prediction by the same small amount (0.0013 against 0.0014).
- In sonar→camera, a no-events sonar stream predicts the camera better than no input at all (+0.006). This is
  consistent with the engine predicting too many camera texture events from sonar evidence.

### The engine's absolute level next to the probe's (post hoc)

The same withheld cells, both directions (cell counts identical for the sonar target; see the checks below).

| target, model | pooled | `16-27-15` | `17-04-02` held-out |
|---|---|---|---|
| sonar: engine, nothing from the camera | −0.5679 [−0.6023, −0.5358] | −0.4379 | −0.7941 |
| sonar: engine, true camera stream | −0.5679 [−0.6024, −0.5356] | −0.4380 | −0.7939 |
| sonar: probe S (own history) | −0.4944 [−0.5238, −0.4659] | −0.3708 | −0.7096 |
| sonar: probe S+X e1 (true camera, the engine's events) | −0.4932 [−0.5221, −0.4653] | −0.3723 | −0.7036 |
| sonar: probe S+X e2 (true camera, continuous) | −0.4894 [−0.5179, −0.4616] | −0.3746 | −0.6892 |
| **sonar: engine (nothing) − probe S** | **−0.0735 [−0.0863, −0.0609]** | **−0.0672 [−0.0838, −0.0503]** | **−0.0845 [−0.1013, −0.0668]** |
| sonar: engine (true) − probe S+X e1 | −0.0747 [−0.0875, −0.0624] | −0.0657 [−0.0814, −0.0485] | −0.0904 [−0.1082, −0.0715] |
| camera: engine, nothing from the sonar | −0.1511 [−0.1826, −0.1251] | −0.1280 | −0.1893 |
| camera: engine, true sonar stream | −0.1530 [−0.1837, −0.1271] | −0.1295 | −0.1918 |
| camera: probe S (own history) | −0.1127 [−0.1479, −0.0828] | −0.0978 | −0.1374 |
| camera: probe S+X (true sonar) | −0.1098 [−0.1418, −0.0819] | −0.0951 | −0.1341 |
| **camera: engine (nothing) − probe S** | **−0.0384 [−0.0487, −0.0280]** | **−0.0302 [−0.0387, −0.0183]** | **−0.0519 [−0.0764, −0.0329]** |
| camera: engine (true) − probe S+X | −0.0432 [−0.0526, −0.0350] | −0.0344 [−0.0404, −0.0278] | −0.0578 [−0.0823, −0.0390] |

The gap is as large on `16-27-15` (site B, no training data from that site) as on `17-04-02`, so it does not come
from training on the target dive.

The comparison is not fully like for like:
- S is a discriminative predictor, trained with labels on the training dives.
- The engine is a generative model with fitted emissions and fixed dynamics.
- The engine's belief at the probe also holds the other sensor's history from before the probe, which S does not see.

The gap agrees with the confirmatory report's finding that persistence beats the engine's sonar forecast on two test
dives (README, "Baselines").

### B2: information in the data, camera→sonar

| model (features), contrast | pooled (116 clips) | `16-27-15` (72) | `17-04-02` held-out (44) |
|---|---|---|---|
| S+X, e1 (the engine's binary events): true − mismatched | +0.0031 [+0.0006, +0.0061] (**clears**) | +0.0006 [−0.0009, +0.0021] | +0.0076 [+0.0010, +0.0158] (**clears**) |
| S+X, e1: S+X − S (nested gain) | +0.0013 [−0.0032, +0.0057] | −0.0015 [−0.0066, +0.0034] | +0.0060 [−0.0016, +0.0135] |
| S+X, e2 (continuous contrast, luminance): true − mismatched | +0.0091 [+0.0045, +0.0145] (**clears**) | +0.0037 [−0.0014, +0.0101] | +0.0186 [+0.0106, +0.0287] (**clears**) |
| S+X, e2: S+X − S | +0.0050 [+0.0008, +0.0095] (**clears**) | −0.0038 [−0.0084, +0.0009] | +0.0204 [+0.0121, +0.0293] (**clears**) |
| S+X, e2 from the mirrored bearing: true − mismatched | +0.0032 [−0.0006, +0.0074] | +0.0013 [−0.0035, +0.0070] | +0.0064 [+0.0018, +0.0114] (**clears**) |
| S+X, e2 from the mirrored bearing: S+X − S | +0.0017 [−0.0033, +0.0070] | −0.0035 [−0.0100, +0.0023] | +0.0107 [+0.0011, +0.0194] (**clears**) |
| S+X, e2 with bands pooled: true − mismatched | +0.0063 [+0.0024, +0.0109] (**clears**) | +0.0028 [−0.0020, +0.0087] | +0.0125 [+0.0065, +0.0197] (**clears**) |
| S+X, e2 with bands pooled: S+X − S | +0.0041 [+0.0001, +0.0085] (**clears**) | −0.0039 [−0.0088, +0.0007] | +0.0180 [+0.0104, +0.0259] (**clears**) |
| X only, e1: true − mismatched | +0.0066 [−0.0073, +0.0227] | −0.0092 [−0.0214, +0.0026] | +0.0341 [+0.0051, +0.0727] (**clears**) |
| X only, e2: true − mismatched | +0.0408 [+0.0190, +0.0639] (**clears**) | +0.0298 [+0.0023, +0.0589] (**clears**) | +0.0600 [+0.0256, +0.1038] (**clears**) |
| robustness, assumed-sync dives added to training, S+X e2: true − mismatched | +0.0068 [+0.0031, +0.0110] (**clears**) | +0.0024 [−0.0012, +0.0066] | +0.0146 [+0.0076, +0.0234] (**clears**) |
| robustness, S+X e2: S+X − S | +0.0041 [+0.0002, +0.0083] (**clears**) | −0.0007 [−0.0041, +0.0030] | +0.0125 [+0.0037, +0.0209] (**clears**) |

Over the link's visibility (3 m):

| S+X model, true − mismatched | cells within 3 m (pooled) | beyond 3 m (pooled) | within / beyond, `16-27-15` | within / beyond, `17-04-02` |
|---|---|---|---|---|
| e1 | +0.0039 [+0.0004, +0.0080] | +0.0017 [+0.0004, +0.0030] | +0.0004 / +0.0008 | +0.0097 / +0.0035 |
| e2 | +0.0104 [+0.0045, +0.0179] | +0.0067 [+0.0026, +0.0108] | +0.0057 / +0.0002 | +0.0183 / +0.0189 |

S scores −0.554 bits per cell within 3 m and −0.390 beyond.

What these show:
- **The mirror control is an upper bound on information that is not bearing-registered.**
  - e2's frame luminance is global, so mirroring leaves it unchanged.
  - The two central sectors (2 of the 28 with a mirror inside the grid) mirror onto each other, so their ±1-neighbour
    features overlap.
  - About a third of the gain on `17-04-02` survives mirroring. Most of the information sits at the right bearing.
- **Some of the information may concern local conditions rather than co-observed structure.**
  - The main support: pooled bands keep about 70% of the gain, and e2 includes the frame's global luminance.
  - On `17-04-02` the gain is as large in cells beyond 3 m (+0.0189) as within 3 m (+0.0183). The 3-m split is the
    link's fitted visibility, which is not identified (B3), so this is a range stratum, not a boundary of what the
    camera sees. Equal gains fit either reading: the camera seeing farther than 3 m, or conditions both sensors
    register, such as turbidity or the kind of seabed.

### B2: information in the data, sonar→camera

| model, contrast | pooled | `16-27-15` | `17-04-02` held-out |
|---|---|---|---|
| S+X: true − mismatched | +0.0048 [−0.0007, +0.0130] | +0.0070 [−0.0015, +0.0198] | +0.0011 [−0.0009, +0.0032] |
| S+X − S | +0.0029 [−0.0009, +0.0079] | +0.0027 [−0.0030, +0.0103] | +0.0034 [+0.0001, +0.0067] (**clears**) |
| X only: true − mismatched | −0.0001 [−0.0155, +0.0172] | −0.0104 [−0.0318, +0.0126] | +0.0169 [−0.0016, +0.0369] |

S scores −0.113 bits per cell for the camera. No sonar→camera information is detected pooled. A small nested gain is
detected on `17-04-02` only.

### Synchronization: the camera→sonar gain against a camera shift

Convention: frame time = sonar-clock time + shift.
- A negative shift moves the camera window later, so it includes frames recorded up to |shift| after the withheld sonar
  observations. No online system has those frames.
- A positive shift moves the window earlier, into the period the sonar's own history covers.

| camera shift (s) | S+X e2: true − mismatched, pooled | `16-27-15` | `17-04-02` | S+X e2: S+X − S, pooled | S+X e1: true − mismatched, pooled |
|---|---|---|---|---|---|
| −1 | +0.0115 [+0.0065, +0.0177] | +0.0088 [+0.0020, +0.0173] | +0.0162 [+0.0086, +0.0250] | +0.0111 [+0.0065, +0.0162] | +0.0048 [+0.0017, +0.0086] |
| −0.5 | +0.0111 [+0.0058, +0.0173] | +0.0055 [−0.0010, +0.0133] | +0.0208 [+0.0122, +0.0309] | +0.0102 [+0.0052, +0.0155] | +0.0044 [+0.0010, +0.0083] |
| −0.25 | +0.0124 [+0.0068, +0.0193] | +0.0065 [+0.0002, +0.0149] | +0.0228 [+0.0132, +0.0353] | +0.0081 [+0.0032, +0.0135] | +0.0045 [+0.0013, +0.0082] |
| 0 | +0.0091 [+0.0045, +0.0145] | +0.0037 [−0.0014, +0.0101] | +0.0186 [+0.0106, +0.0287] | +0.0050 [+0.0008, +0.0095] | +0.0031 [+0.0006, +0.0061] |
| +0.25 | +0.0046 [+0.0013, +0.0081] | +0.0011 [−0.0027, +0.0053] | +0.0107 [+0.0048, +0.0177] | +0.0013 [−0.0033, +0.0064] | +0.0020 [−0.0003, +0.0047] |
| +0.5 | +0.0018 [−0.0006, +0.0043] | −0.0002 [−0.0029, +0.0026] | +0.0054 [+0.0007, +0.0110] | −0.0011 [−0.0052, +0.0032] | +0.0019 [−0.0000, +0.0042] |
| +1 | +0.0013 [−0.0011, +0.0040] | +0.0005 [−0.0022, +0.0038] | +0.0027 [−0.0021, +0.0078] | −0.0026 [−0.0075, +0.0021] | +0.0011 [−0.0004, +0.0029] |

- **The robust part:** at +0.25 s the gain falls below half its peak, on both dives. The information is time-local at
  the scale of the assumed offsets' error.
- **The peak's location is not resolved:** the intervals from −1 to −0.25 s overlap.
- **The asymmetry fits look-ahead:**
  - later camera frames carry what the sonar's own past cannot;
  - earlier ones overlap what it already holds.
  
  That needs no clock offset. Both dives, synchronized by different methods (yaw and seabed), show the same shape.
- The mismatched partners' streams are unshifted in every setting, so each point compares the shifted true stream with
  the same partners.

### B3: the cross-modal link on development data

The frozen link (D12): a0 3.57, a1 0.359, sigma 1.32 bands, visibility 3 m. It was fitted on 4,953 seabed-tagged
fitting pairs, nearly all at site C, with r = 0.25.

| part, pairs | rows (visible) | r, geometric band vs observed top band | variance of log altitude explained by the band | no camera band found | refit visibility |
|---|---|---|---|---|---|
| `16-27-15`, seabed-tagged | 186 (181) | 0.364 | 6.1% | 57.5% | 4 m |
| `16-27-15`, all pairs (the pre-registered measure) | 4,634 (4,542) | 0.199 | 4.1% | 96.5% | 12 m |
| `17-04-02` held-out, seabed-tagged | 3,069 (3,069) | 0.273 | 7.3% | 65.2% | 2 m |
| `17-04-02` held-out, all pairs | 4,201 (4,201) | 0.390 | 14.6% | 72.1% | 2 m |

The link stays weak on development data, and its visibility is not identified (the refit ranges from 2 to 12 m). On
`16-27-15`, the camera finds no surface band in 96.5% of the frame–ping pairs where the sonar finds a surface.

### Checks on the diagnostic itself (post hoc, `results/stage_10/bottleneck_checks.json`)

- **The same cells.** For camera→sonar, B1 and B2 score identical cells: 8,324,040 on `16-27-15` and 4,782,960 on
  `17-04-02`, with no clip differing. For sonar→camera, B2 scores 540 and 1,080 more cells (9 frames, 0.08%) in 9 of 116
  clips.
- **The partners.**
  - Every mismatched partner comes from the same dive as its target, at least 30 s away: 360 on `16-27-15` and 220 on
    `17-04-02`.
  - 99.3% share the exact sonar configuration.
  - Their covariate distances (10 covariates, in standard deviations) have quartiles 0.62, 0.86 and 1.52.
- **The encoders.** The engine-encoder block (e1) carries no luminance (a unit test). e2 adds the continuous contrast
  and the frame's luminance mean and spread, so the e2 − e1 difference mixes the two.
- **The unrun encoder.** DINOv2 (e3) was not run: the rule ran it only if e2's camera→sonar upper bound fell below the
  floor, and it is +0.0145.

### The demonstration's agreement numbers (post hoc)

How often the second and third hypotheses predict something different from the leading one, in the three demonstration
sequences:
- **Identical** means equal in every cell at the display's 8-bit precision (about 0.004).
- **Differing** means at least one cell differs by 3 steps or more (about 0.012): the threshold for the demo's
  outlines.
- **Incoming score identical** means the three leading hypotheses scored the incoming observation equally, to within
  1e-9 bits.

| sequence | next ping: identical / differing / most cells differing (of 960) | next frame: identical / differing / most cells (of 180) | incoming score identical |
|---|---|---|---|
| camera→sonar (336 pairs, 168 steps) | 65.2% / 26.5% / 8 | 92.3% / 3.0% / 2 | 32% |
| sonar→camera, exploratory (344 pairs) | 57.9% / 24.1% / 184 | 42.7% / 45.1% / 23 | 23% |
| failure case (350 pairs) | 64.6% / 24.6% / 57 | 64.3% / 24.3% / 63 | 45% |

This is the same mechanism seen from the inside: the structures differ, but the evidence memory decides most cells'
predictions.

The demonstration's conditional fish sequence was not added. Its trigger required that, in every sequence, fewer than
25% of recorded steps have a compact object among the three leading hypotheses. The shares were 100%, 98% and 99%.

## The pre-registered attribution, applied

| pattern (D16) | pooled | `16-27-15` | `17-04-02` held-out |
|---|---|---|---|
| B1: the extreme inputs change the other sensor's score by less than the floor → little cross-modal capacity (representation) | does not fire (camera→sonar all events −0.0057) | does not fire (−0.0086) | **fires** (−0.0005 and −0.0004; both bounds within ±0.002) |
| B1: the extremes clear, but true and mismatched score alike → the engine passes input through; read B2 | **fires**; B2 contradicts "the input carries nothing" (e1 +0.0031) | **fires**; B2 agrees (no S+X gain) | does not apply (the extremes do not clear) |
| B1: with tempering 1, true − mismatched clears → the weighting suppressed usable evidence | camera→sonar: does not fire (−0.00065). Sonar→camera: **clears with the harmful sign** (−0.00258), so the reading does not apply; see the text | camera→sonar: does not fire. Sonar→camera: clears, harmful (−0.00319) | does not fire in either direction |
| B2: every encoder's S+X upper bound below the floor → no detectable information | does not fire | does not fire (e1's upper bound is +0.0021, just above) | does not fire |
| B2: X clears but S+X does not → redundancy | does not fire | **fires** (X e2 +0.0298; S+X e2 +0.0037 not detected) | does not fire |
| B2: S+X clears with e2 but not e1 → the encoder loses it | does not fire (e1 clears too) | does not fire (neither clears) | does not fire (e1 clears too) |
| B2: S+X clears with e1 while B1's true − mismatched does not → the observation model or representation loses it | **fires** | does not fire | **fires** |
| sync curve: peak at a nonzero shift, or below half the peak within ±0.5 s → sync matters at the assumed offsets' scale | **fires** (half the peak at +0.25 s; the peak at −0.25 s is not resolved) | **fires** | **fires** |
| mirrored features keep the gain → not bearing-registered | does not fire (+0.0032, not detected) | does not fire | partly: a third survives (+0.0064), an upper bound |
| B3: r stays low → the vertical link limits the surface pathway (calibration) | **fires** (r 0.20–0.39) | **fires** | **fires** |
| **post hoc:** the engine's single-sensor prediction trails the own-history probe | −0.073 (sonar), −0.038 (camera) | −0.067, −0.030 | −0.085, −0.052 |

On the τ1 row: the pre-registered reading assumes that full weight would reveal a gain. In sonar→camera the opposite
happens. At full weight, the true sonar stream predicts the camera worse than a mismatched one does. This is consistent
with a misspecified sonar→camera link (B3), which the fitted tempering partly protects against.

## What this diagnostic cannot say

- **Development data only.** Its parts are site B and site C. The confirmatory P2 null rests mostly on site D
  (`11-16-02`, 42 of 69 clips) and was not re-examined.
- **Within-dive, not cross-site.** On `17-04-02`, the probe's training included the same dive's fitting part.
- **A probe, not a world model.**
  - The trees' gain is a lower bound on what those features carry: a better predictor could find more.
  - It is an estimate of what a discriminatively trained predictor can use.
  - It does not show that the engine could reach it.
- **The engine's level comparison (post hoc)** sets a supervised discriminative predictor against a generative model.
  The gap measures how much a flexible model extracts from the same history, not a fault in any one component.
- **Observation model against representation.** Only the evidence weighting is separated from the rest.
- **Multiplicity.** There are about 150 contrasts and no correction for multiplicity, so the readings are pattern-level.
- **Generalization.** Within-dive intervals describe these parts. They are not evidence about other sites or waters.

## What would address it (suggestions only; not authorized, not implemented)

Each of these is new modelling work beyond Stage 10.3 and needs your authorization.

1. **The single-sensor prediction first.** The engine trails a flexible predictor by 0.07 bits per cell on the sonar.
   Candidates:
   - fit the evidence memory's half-life (fixed at 0.5 s), which may also explain the loss to persistence on two test
     dives;
   - learn the per-cell emission from the cell's recent history.
2. **A cross-modal emission term.** Let bearing-registered camera features enter the sonar's per-cell observation model
   directly, instead of only through the structural hypotheses. Fit it on training dives, and test it on a held-out site.
3. **Continuous camera features in the engine** (contrast and luminance), in place of or beside the binary events.
4. **Vertical calibration** (an in-water target, a logged sonar tilt) before relying on the surface link. Until then,
   keep the sonar→camera direction tempered and exploratory.
5. **Measured sync on every dive.** Any offset estimate made from data must come from development dives only.

## Files and cost

- **Code:** `experiments/stage_10_bottleneck.py`, and the D16 entrypoints in `experiments/stage_10_modal.py`
  (`bottleneck_b1`, `bottleneck_b2`, `d16_checks`, `d16_levels`, `demo_profile`, `demo_shots`). Tests:
  `tests/test_stage_10_bottleneck.py`.
- **Results:** `results/stage_10/bottleneck_b1_coupling.json`, `bottleneck_b2_information.json`,
  `bottleneck_b3_link.json`, `bottleneck_levels.json` (post hoc), `bottleneck_checks.json` (post hoc) and
  `bottleneck_demo_profile.json`.
  - Each B1 and B2 job records its host's CPU flags. The hosts were mixed (avx2, some avx512).
  - Per-clip tables stay on the Modal Volume.
- **Cost:** D16 as a whole cost about $0.66 on Modal, including the demonstration's rebuild and screenshots. The
  Stage 10 ledger stands at $8.15 against the $50 cap. Modal billed $7.53 for the two Stage 10 apps (whole hours to the
  last reconciliation).
