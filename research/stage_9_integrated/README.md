# Stages 9.3–9.8 (integrated): one world model that revises its beliefs across sensors

**Status (2026-12-08): complete.** The single confirmatory test run under `protocol_v2.json` (32 fresh scenes and 64
exact metamer pairs per kind) is executed and verified: its `--verify` regenerates and re-scores it. The training is
executed, not verified (Training, below). Every claim holds for this simulator and this one run only.

**The final checks** ([`final_checks.log`](final_checks.log), 08:27–10:54 EST) chained every unit test and every verify
from Stage 7 through 9.8. Every verify gives its recorded result with unchanged counts, and the two training verifies
fail exactly as recorded. Of the 428 unit tests, 427 pass. The one failure is Stage 9.1's strict seed scan: it flags the
protected snapshots of Stage 9.2 and of this campaign, which list six Stage 6 checkpoint names that carry a seed. It
already fails on the committed Stage 9.2 tree, and it is not fixed here (disclosure 17). A re-run of the full suite
after the chain gives the same result.

- **Supported:**
  - With either sensor wrong, the other sensor lowers the error of the committed belief (R1, R2).
  - The discrepancy singles out the member the committed belief disfavours (R4). Split by kind, this holds for the
    camera pairs only.
  - Three early sonar pings still lower the last-frame error where the camera does not see (R5).
- **Not shown:**
  - that the second sensor leaves doubly ambiguous pairs no worse (R3: no difference detected)
  - that the active policy beats round robin or random
  - that a larger trunk keeps early pings
- **Negative:** the engine does not keep indistinguishable alternatives open. On doubly ambiguous pairs it puts about
  0.20 on the difference pixels, where 0.5 is optimal, and no run holds both completions with mass ≥ 0.01.
- **Recovery:** an injected wrong belief ends 0.0013 [0.0005, 0.0027] worse than an injected right one (R6: a
  difference smaller than the effect floor). The engine recovers by building new hypotheses, not by editing the wrong
  ones.

## Question

Can one world model that keeps explicit hypotheses about the scene, scored by known models of both sensors, revise a
wrong belief formed from one sensor when the other sensor arrives? It must do so in both directions, keep
indistinguishable alternatives open, and do it as revision rather than as reconstruction from scratch.

The six primaries ask:
1. **R1, R2:** when one sensor's evidence is exactly ambiguous between two scenes (exact metamers) and the other sensor
   tells them apart, does the belief formed from the first sensor get better once the second arrives? Camera wrong
   (R1) and sonar wrong (R2).
2. **R3:** when neither sensor tells the two scenes apart (double metamers), does the arrival of the second sensor leave
   the belief no worse? A positive R3 is harm.
3. **R4:** does the discrepancy between what the belief predicts and what arrives single out the member the committed
   belief disfavours? This is detection, within each pair.
4. **R5:** do three early sonar pings still help at the last frame, on the box pixels the camera does not see then?
   This is Stage 9.2's acoustic-memory question, asked of an explicit memory.
5. **R6:** after a wrong belief is injected mid-sequence, does the engine end worse than after an injected right belief,
   on the same later evidence and through the same pipeline? A positive R6 is a recovery cost.

Neither sensor is assumed to be better, and every contrast is two-sided. The secondaries cover every measure of the
campaign: reconstruction, cross-modal prediction, optical and acoustic retention, unfamiliar objects, hypothesis
coverage and coherence, double-metamer calibration, future prediction, recovery from wrong beliefs, robustness to
conflicting, missing and degraded inputs, active efficiency and compute.

## The integrated system

One engine, public inputs only. Each part is named for the study it carries.

| part | study | what it is |
|---|---|---|
| explicit hypotheses | 9.4 | One rigid moving object per hypothesis: any shape mask, and its position in every frame from the simulator's own motion rule (constant velocity per axis, reflected at the canvas limits). Weights: log w = log prior + camera log-likelihood / τ_c + sonar log-likelihood / τ_s. Hypotheses come from proposals, never from a fixed catalog. |
| proposals | 9.4 | The learned trunk's memory and its four hypothesis heads; evidence construction (the observed object pixels) and its hole-filled and hull closures; the best-matching Stage 7.7C library shapes (one source among several); and local edits of the leading hypotheses. All deterministic. |
| known sensor models | 9.4, 9.6 | **Camera:** linear image formation with the strip from the public validity mask, radiances profiled per hypothesis, the blur over a grid from the training optics. **Sonar:** exact first hits of every ray, acoustic region codes, and a table P(intensity bin \| region, range band) per pose fitted on training episodes. Both are prior-free, and exact metamers get bit-identical likelihoods. |
| arbitration | 9.3 | Per frame and ping, reliability r = 1 − P(fault) from one logistic regression per sensor on public self- and cross-consistency features, fitted on training episodes with injected faults. A frame's likelihood enters with weight r. |
| revision | 9.6 | Each step adds the arriving observations, rescores every hypothesis, regenerates proposals from the evidence that counts, reweights and prunes (keep within 25 nats of the best, at most 128, plus exact ties). A lineage trace marks the held support, so revision of the held belief can be told from rebuilding. |
| imagination | 9.5 | Every hypothesis carries its own future: positions from its trajectory, the camera frame from its profiled radiances, and per pose the sonar's bin distribution. The forecast is the weighted mixture; no future observation is read. |
| active perception | 9.7 | Before each ping, a pose (south, west or northeast) is chosen by a pairwise Bhattacharyya lower bound on the mutual information between the top 32 hypotheses and the next ping's bins. |
| learned trunk | 9.8 | WorldTrunk: Stage 9.2's SharedLatentNet design (two encoders, one ConvGRU shared state) plus four multiple-choice hypothesis heads with head scores. It proposes only; no trunk output is ever a weight. Four arms (capacity, latent resolution, training duration) were trained and one chosen on validation. |

**Determinism.** Inference makes no random draws, and every tie-break is keyed on the public inputs only.

**Evidence modes** (inference-time ablations): `full` keeps every observation so far; `current` scores the latest step
only; `belief_state` discards raw observations after each step and freezes each hypothesis's evidence so far into an
inherited term, so each observation counts once.

**What the engine never reads:** the latent scene, the Stage 8.5 visibility categories, the range bands of the truth or
the noise seed. Unit tests check this with positive controls (a leaky observation wrapper is caught, and the PRIVILEGED
oracle is shown to read the truth). The regions used for scoring are evaluator-only.

**The test** ([`PROTOCOL.md`](PROTOCOL.md), read with [`AMENDMENT_1.md`](AMENDMENT_1.md); frozen as
`protocol_v2.json`):
- **Test scenes:** 32 fresh scenes, 8 families × 2 shapes × 12 frames. They cover every optical and acoustic condition,
  at the south pose, plus west and northeast pings and injected faults.
- **Metamer pairs:** 64 fresh exact pairs per kind (camera, sonar, doubly ambiguous), built by Stage 9.2's two-way
  rules.
- **The nominal pair:** optical low, acoustic standard.
- **Intervals:** scene and pair bootstraps give 95% intervals (2,000 replicates).
- **Judging:** each primary is judged alone against its effect floor, 0.002 Brier for R1–R3, R5 and R6 and 0.05 for
  R4's share.

**The first freeze's run stopped without a result.** It halted on a case the engine code had missed: a belief left with
no hypothesis. The fix, the recording added and the re-freeze are in Amendment 1. The re-run uses the same test seeds.

## Verdict

**The test run** (`results/stage_9_integrated/20261208_integrated_test_v2/`):
- **System and conditions:** the integrated engine with the final trunk, at the nominal pair (optical low, acoustic
  standard).
- **K1 held for every kind:** each pair's target sensor was bit-identical on all 64 pairs of each kind.
- **Bootstrap:** every primary had all of its bootstrap replicates defined.
- **The restricted column:** the same contrast over the pairs whose every commit holds a hypothesis (Amendment 1).

| primary | contrast | pixels | estimate [95% interval] | frozen verdict | restricted |
|---|---|---|---|---|---|
| R1 camera wrong | revised − committed; the camera commits, the sonar reveals | difference pixels, both members | −0.263 [−0.287, −0.239] | revision lowers the error on the difference pixels | −0.260 [−0.284, −0.236]; 62 of 64 pairs |
| R2 sonar wrong | revised − committed; the sonar commits, the camera reveals | difference pixels, both members | −0.371 [−0.381, −0.361] | revision lowers the error on the difference pixels | the same; 64 of 64 |
| R3 doubly ambiguous | revised − committed, both directions (positive = harm) | difference pixels, both members | −0.0007 [−0.0119, +0.0104] | no difference detected at this precision | +0.0055 [−0.0063, +0.0171]; 57 of 64 |
| R4 detection | share of pairs whose unweighted surprise is larger on the disfavoured member (null 0.5) | — | 0.695 [0.617, 0.773]; 128 pairs | the discrepancy flags the member the committed belief disfavours | 0.698 [0.611, 0.778]; 126 pairs |
| R5 acoustic retention | `engine_sonar_first3` − `engine_camera_only`, last frame | `camera_unseen_now` | −0.042 [−0.061, −0.024] | three early pings lower the last-frame error | — |
| R6 recovery cost | `engine_injected_wrong` − `engine_injected_right`, last frame (positive = cost) | box | +0.0013 [+0.0005, +0.0027] | a difference smaller than the effect floor (0.002) was detected | — |

**How to read them:**
- **R1, R2:**
  - **Committed → revised error:** 0.374 → 0.110 on the camera pairs, and 0.376 → 0.0046 on the sonar pairs.
  - **The restricted estimates are as large.** By Amendment 1's reading rule, the effect is therefore not only the
    second sensor building a belief where the commit held none.
  - **How the belief changed** is reported from the mechanism (section 1).
- **R3:** "no difference detected" does not show "no worse." The interval allows harm up to 0.010. Over the restricted
  pairs it allows harm up to 0.017, and the point estimate there is positive.
- **R4:** the verdict stands as frozen.
  - **By kind** (a registered secondary; the intervals are post hoc and use the primary's pair bootstrap): 0.83
    [0.73, 0.91] on the camera pairs, 0.56 [0.44, 0.69] on the sonar pairs.
  - **What that means:** when the camera was wrong, the discrepancy flagged the disfavoured member. When the sonar was
    wrong, detection is not shown, although revision still worked (R2).
  - **The other detection secondaries:** the pooled AUROC is 0.546 [0.510, 0.584], and the reliability-weighted share
    is 0.672 [0.586, 0.750].
- **R5:**
  - **The region:** its pixels occur in 57.8% of the test sequences and make up 27.4% of last-frame box pixels
    (computed post hoc from the saved counts).
  - **The precision:** the interval's half-width is 0.018, wider than the pilot's projected 0.013, but the effect is
    larger than either.
  - **What the contrast changes:** two things at once, the explicit memory and the known sonar model (section 5).
- **R6:** the small-effect label comes from the point estimate. The interval's upper end, 0.0027, is above the floor, so
  a cost above 0.002 is not excluded. It is read with the lineage trace (section 2).

**The headline negative: double metamers.** The question asks the engine to keep indistinguishable alternatives open,
and it does not.
- **The probability on the difference pixels** of the doubly ambiguous pairs averages 0.200 committed and 0.194 revised.
  The pair-level optimum is 0.5.
- **The completions:** no run kept both with mass ≥ 0.01, and 27% kept either one.
- **The cost:** a belief at 0.5 on those pixels would score 0.25 on R3's pixels; the engine scores 0.396.
- **What R3 adds:** only that the second sensor did not change this.

## What the results show

Unless a section says otherwise: the integrated engine with the final trunk, the nominal pair, and the box Brier over
every frame. Intervals are 95% bootstrap intervals, over scenes (over pairs for the metamer measures). Every secondary
is uncorrected for multiplicity.

### 1. Cross-modal belief revision (9.6)

**How the belief changed** (after the last reveal step, on the disfavoured member's runs; registered secondaries):

| metamer kind | runs | top hypothesis was held at the commit | top is a local edit of a held one | top is outside the held lineage | mass on the held lineage |
|---|---|---|---|---|---|
| camera wrong | 64 | 0.33 | 0.33 | 0.34 | 0.50 |
| sonar wrong | 64 | 0.23 | 0.38 | 0.39 | 0.55 |

- **The engine revised in three ways, in roughly equal parts:** by reweighting a held hypothesis, by editing one, or by
  building a new one.
  - About a third of the revisions end outside the held lineage.
  - **Most of those rebuild.** The exceptions are the 2 camera pairs whose commit held no hypothesis (3% of the camera
    runs), where the belief was built from none.
  - The demonstration's "edited, not replaced" is one example of the middle case.
- **Locality:** the share of each member's belief change (over the box) that falls on the difference pixels is 0.42 on
  the camera pairs, 0.60 on the sonar pairs and 0.09 on the double pairs.
- **Without regeneration** (`engine_persistent`, on the test sequences), reweighting the held hypotheses alone raises
  the box Brier by 0.171 [0.139, 0.200].
- **The trunk alone, as a reference** (point values, no intervals). The trunk sees both sensors from the start, so this
  is not revision. On the difference pixels:
  - **camera pairs:** 0.089, below the engine's revised 0.110
  - **sonar pairs:** 0.054, above the engine's 0.0046
  - **with its single sensor:** 0.381 and 0.383, like the engine's commits (0.374, 0.376)
- **Double counting is excluded by construction and unit tests, not measured by the test run:**
  - In `full` mode each step rescores every hypothesis on every observation so far, so each observation enters a weight
    once.
  - In `belief_state` mode a unit test shows the weights equal the full-evidence ones up to a constant (the sonar alone,
    without pruning or proposals).
  - The trunk only proposes, so its learned prior never enters a weight beside the likelihoods.

### 2. Recovery from a wrong belief (R6)

- **The lineage after the injection** (at frame 5, under the declared rule that fresh proposals inherit the best held
  term):
  - **Both supports lose most of their mass at the first step,** as the protocol expects under this rule: 0.027
    (wrong) and 0.098 (right) at frame 6.
  - **The wrong support then falls to 0.002 by frame 11** and is never the top. With its local edits it holds
    0.06–0.09, and is the top in 2–10% of sequences.
  - **The right support regains mass,** to 0.23 at frame 11, where it is the top in 27% of sequences.
  - **So:** the engine drops a contradicted belief at once and recovers by building new hypotheses.
- **Under the worst-term rule** (fresh proposals inherit the worst held term):
  - the wrong lineage keeps 0.98 of the mass
  - the wrong belief's cost at the last frame is 0.020 [0.014, 0.026]
  - worst − best rule: +0.021 [0.015, 0.027] for the wrong belief and +0.0026 [−0.0006, +0.0058] for the right one
  - **So the declared rule is what makes recovery cheap.**
- **Against inference from scratch on frames 6–11** (`full` mode):
  - wrong − batch: +0.0042 [0.0025, 0.0064]
  - right − batch: +0.0029 [0.0017, 0.0041]
  - wrong − sequential: +0.0041 [0.0029, 0.0056]
  - **So both injected cells end worse than starting from scratch,** as the protocol anticipated. They run in
    belief-state mode.
  - sequential − batch: +0.00003 [−0.0013, +0.0017], no difference detected
- **Compute** (hypothesis evaluations per sequence): 1,796 for the wrong cell and 1,782 for the right; batch 194,
  sequential 1,937.

### 3. Reconstruction and the baselines

| system | box Brier [95%] | engine − system [95%] |
|---|---|---|
| **engine, both sensors** | 0.0073 [0.0039, 0.0112] | — |
| engine, camera only | 0.0254 [0.0137, 0.0388] | −0.0180 [−0.0279, −0.0094] |
| engine, sonar only | 0.0879 [0.0828, 0.0932] | −0.0806 [−0.0870, −0.0742] |
| late fusion of the frozen arbiters (9.1) | 0.0137 [0.0080, 0.0201] | −0.0064 [−0.0103, −0.0032] |
| FusionNet (9.1, three seeds) | 0.0189 [0.0130, 0.0251] | −0.0116 [−0.0153, −0.0082] |
| SharedLatentNet (9.2, three seeds) | 0.0189 [0.0131, 0.0253] | −0.0116 [−0.0156, −0.0080] |
| the trunk alone (three final seeds) | 0.0229 [0.0159, 0.0304] | −0.0156 [−0.0206, −0.0110] |
| optical arbiter (7.7E) | 0.0314 [0.0167, 0.0475] | −0.0241 [−0.0375, −0.0123] |
| acoustic arbiter (8.4) | 0.0649 [0.0618, 0.0680] | −0.0575 [−0.0624, −0.0526] |

- **Over every frame,** the engine with both sensors is better than with either sensor alone, and better than every
  baseline.
- **This is not like for like.** The engine has the simulator's own motion rule and sensor models fitted on training
  episodes. Its hypothesis space holds the truth exactly in 81% of sequences (section 7). Its gain over the learned
  systems is the value of that knowledge as well as of the architecture.
- **At the last frame no engine − baseline contrast was registered.** The engine (0.0073 [0.0039, 0.0112]) and late
  fusion (0.0081 [0.0044, 0.0124]) have overlapping intervals. The win is claimed over every frame only.
- **By region** (levels only; no region contrast was registered):

  | region | engine | late fusion | FusionNet | SharedLatentNet | trunk |
  |---|---|---|---|---|---|
  | `camera_not_yet` | 0.034 [0.025, 0.043] | 0.061 [0.053, 0.068] | 0.065 [0.059, 0.071] | 0.065 [0.057, 0.070] | 0.077 [0.069, 0.082] |
  | `camera_unseen_now` | 0.023 [0.015, 0.031] | 0.043 [0.031, 0.053] | 0.061 [0.057, 0.065] | 0.061 [0.057, 0.065] | 0.074 [0.069, 0.078] |
  | prior only | 0.055 [0.040, 0.069] | 0.097 [0.087, 0.108] | 0.106 [0.099, 0.113] | 0.105 [0.097, 0.112] | 0.123 [0.114, 0.129] |

  The prior-only pixels are those with no evidence from either sensor (Stage 9.2's regions). In the engine, every
  hypothesis carries one rigid shape along a trajectory under the simulator's own rule, which constrains these pixels.
  No cell separates that constraint from the rest of the engine.

### 4. Cross-modal prediction (camera → sonar)

- **The measure:** the camera-only belief's predictive of the sonar bins, scored on its own scene's sonar, against the
  same-scene partner's camera-only belief.
- **Scores:** −1.877 nats per pixel matched, −1.919 for the partner. Matched − partner: +0.042 [0.034, 0.051].
- **With both beliefs holding a hypothesis** (99.2% of sequences): +0.042 [0.034, 0.051].
- **So** the camera-only belief carries shape information that predicts the sonar.
- **The reverse direction** (sonar → camera) was not measured as such. It enters only through R2 and the
  `engine_camera_first3` cell.

### 5. Retention, and Stage 9.2's acoustic memory

Last-frame contrasts (negative = the early frames still help):

| system | acoustic: camera + pings 0–2 − camera only, `camera_unseen_now` | optical: sonar + camera frames 0–2 − sonar only, box |
|---|---|---|
| engine | −0.042 [−0.061, −0.024] | −0.063 [−0.072, −0.052] |
| SharedLatentNet (9.2), three seeds | −0.0002 [−0.0034, +0.0026] | −0.015 [−0.020, −0.011] |
| the trunk alone (wide), three seeds | −0.0003 [−0.0033, +0.0021] | −0.011 [−0.015, −0.008] |
| 9.8 arm original, one seed | +0.0057 [+0.0015, +0.0117] | −0.0067 [−0.0090, −0.0047] |
| 9.8 arm wide, one seed | −0.0028 [−0.0066, +0.0010] | −0.015 [−0.020, −0.010] |
| 9.8 arm hires, one seed | +0.0068 [+0.0025, +0.0118] | −0.0068 [−0.0106, −0.0030] |
| 9.8 arm long, one seed | +0.0007 [−0.0021, +0.0039] | −0.0046 [−0.0059, −0.0034] |

- **The answer to Stage 9.2's limitation: no learned network here keeps early pings, and every one keeps early camera
  frames.**
  - **Capacity:** four times the original arm's parameters shows no acoustic retention. That is the trunk alone, three
    seeds of the wide arm, with an interval within ±0.0033.
  - **Latent resolution and training length:** neither a 16 × 16 latent (hires) nor three times the training (long)
    shows any.
  - **Harm:** two arms do worse with the early pings (original +0.0057, hires +0.0068).
  - **So** size, latent resolution and training length did not fix it.
- **The explicit engine keeps the pings (R5).** It changes two things at once: an explicit memory, in which hypotheses
  and their evidence persist, and the known sonar model, which makes the early pings informative. So, by the reading
  rule written before the test, the gap is not attributed to the memory architecture alone.

### 6. Unfamiliar objects

Box Brier per family. Point values only; 64 sequences per family; no intervals were registered.

| family | what is new | engine | late fusion | FusionNet | SharedLatentNet | trunk |
|---|---|---|---|---|---|---|
| familiar | nothing | 0.0096 | **0.0012** | 0.0203 | 0.0203 | 0.0261 |
| motion | diagonal motion | 0.0039 | **0.0015** | 0.0164 | 0.0162 | 0.0200 |
| scale_10 | size 10 | **0.0081** | 0.0191 | 0.0189 | 0.0184 | 0.0218 |
| scale_20 | size 20 | **0.0104** | 0.0246 | 0.0272 | 0.0274 | 0.0365 |
| geometry | new shapes | **0.0113** | 0.0227 | 0.0260 | 0.0258 | 0.0287 |
| combined | new shapes, diagonal motion | **0.0045** | 0.0172 | 0.0205 | 0.0204 | 0.0225 |
| polygons | new polygons | **0.0040** | 0.0097 | 0.0089 | 0.0090 | 0.0108 |
| compositions | held-out compositions | **0.0061** | 0.0111 | 0.0122 | 0.0125 | 0.0139 |

- **The engine is lowest in the six families with new shapes or sizes.**
- **Late fusion is lowest in the other two.** Its frozen arbiters hold the familiar shapes, and these two families show
  those shapes at their trained size.

### 7. Hypotheses: coverage and coherence (9.4)

- **Coverage:**
  - The truth is exactly in the final support in 81.3% of the test sequences.
  - The mean posterior mass on it is 0.47.
  - The best hypothesis's last-frame IoU with the truth averages 0.986.
- **Coherence** holds by construction (one rigid object on the simulator's motion rule). It was not measured.
- **Empty supports** (under Amendment 1's convention, they predict the empty scene):
  - never with both sensors
  - 0.6% of the camera-only beliefs
  - 9.0% of the `camera_first3` active sequences
  - 3.1% of the camera-metamer commits and 5.5% of the double-metamer commits

### 8. Imagination (9.5)

Forecasts of frames 9–11 from the joint run after frame 8. No future observation is read.

| horizon | occupancy box Brier: belief / positions frozen; difference | camera MSE: belief / last frame | sonar log score per pixel: belief − frozen |
|---|---|---|---|
| 1 | 0.014 / 0.132; −0.119 [−0.132, −0.105] | 0.00068 / 0.0037 | +0.067 [+0.047, +0.093] |
| 2 | 0.019 / 0.215; −0.196 [−0.216, −0.176] | 0.00087 / 0.0061 | +0.194 [+0.140, +0.260] |
| 3 | 0.024 / 0.266; −0.241 [−0.263, −0.219] | 0.0011 / 0.0079 | +0.324 [+0.235, +0.432] |

- **The strip** extrapolated from the public masks matched the true masks in every case.
- **The baseline freezes the same hypotheses' positions,** so the gain is the value of the motion rule, which is the
  simulator's own.

### 9. Robustness and arbitration (9.3)

Each cell − the engine:

| condition | change in box Brier |
|---|---|
| conflicting sonar (the partner shape's) | +0.0126 [+0.0072, +0.0183] |
| conflicting camera (the partner shape's) | +0.139 [+0.128, +0.149] |
| optical high | +0.0111 [+0.0102, +0.0121] |
| acoustic degraded | +0.0005 [−3 × 10⁻⁶, +0.0011], no difference detected |
| test-range faults, learned arbitration | +0.0020 [+0.0009, +0.0035] |
| faults, arbitration off | +0.0028 [+0.0016, +0.0044] |
| faults, trivial detectors | +0.0019 [+0.0008, +0.0033] |

- **The engine leans on the camera.** A conflicting camera costs eleven times what a conflicting sonar does.
- **Arbitration did not prevent it.** Learned arbitration was on in both conflict cells. It was fitted on faults, not
  on conflicts.
- **Under faults:**
  - learned − off: −0.0008 [−0.0015, −0.0002], below 0.002
  - learned − trivial: +0.0001 [−0.00001, +0.0003], no difference detected
- **Fault detection AUROC on the test faults:** 0.89 learned against 0.68 trivial for the sonar; 1.0 for both for the
  camera. 75% of the injected test faults fall inside the training ranges.
- **So** the learned detector separates sonar faults better, but that does not show in reconstruction.

### 10. Inference-time ablations

Each ablation − the engine:

| ablation | change in box Brier |
|---|---|
| `current`: the latest step's evidence only | +0.034 [+0.026, +0.043] |
| `no_imagination`: no learned heads, closure or library proposals | +0.0018 [+0.0007, +0.0031], below 0.002 |
| `persistent`: no regeneration | +0.171 [+0.139, +0.200] |
| `belief_state`: raw observations discarded after each step | +0.019 [+0.013, +0.025] |
| `arbitration_off`: reliability 1 everywhere | +0.00003 [−0.00002, +0.00011], no difference detected |

- **Most of the engine's accuracy** comes from its memory of raw observations and from regeneration.
- **The extra proposal sources** help by less than 0.002.
- **Arbitration** makes no detectable difference on fault-free data.

### 11. Active perception (9.7)

One ping per frame from the chosen pose, at equal budgets. eig − each policy:

| protocol | contrast | box Brier, every frame | last frame |
|---|---|---|---|
| camera every frame (as designed) | eig − south | −0.0025 [−0.0052, −0.00003] | −0.0022 [−0.0049, +0.0003] |
| | eig − round robin | −0.00004 [−0.0011, +0.0012] | +0.0004 [−0.0011, +0.0022] |
| | eig − random | −0.0004 [−0.0014, +0.0003] | −0.0009 [−0.0021, +0.0003] |
| | eig − oracle (PRIVILEGED) | +0.0016 [+0.0008, +0.0027] | +0.0018 [+0.0006, +0.0033] |
| camera frames 0–2 only (sonar-led) | eig − south | −0.0023 [−0.0072, +0.0022] | −0.0022 [−0.0095, +0.0054] |
| | eig − round robin | +0.0016 [−0.0006, +0.0041] | +0.0015 [−0.0025, +0.0061] |
| | eig − random | +0.0007 [−0.0018, +0.0031] | +0.0001 [−0.0042, +0.0045] |
| | eig − oracle (PRIVILEGED) | +0.0063 [+0.0027, +0.0108] | +0.0080 [+0.0032, +0.0134] |

- **No advantage over round robin or random,** in either protocol.
- **Against always-south,** only the every-frame contrast of the designed protocol excludes zero. It does so barely,
  as one of many uncorrected secondaries, and its last-frame contrast does not.
- **The restricted contrasts** (the sequences where every policy's belief holds a hypothesis: 99.4% and 91.0%) read the
  same.
- **The PRIVILEGED one-step oracle** beats eig by 0.0016 and 0.0063. That is an upper bound on what a better policy
  could gain here, not a claim about what is identifiable.
- **Cost:** eig takes 3.34 CPU seconds per sequence against 2.65–2.67 for the other policies, about 25% more. In the
  sonar-led protocol it takes 2.33 against 1.62–1.63, about 43% more.
- **Poses:** eig spread its pings over all three (south 34%, west 36%, northeast 30%).

### 12. Scaling (9.8)

| system | seeds | parameters | box Brier, both sensors | sonar only |
|---|---|---|---|---|
| arm original | 1 | 613,583 | 0.0238 [0.0166, 0.0314] | 0.099 |
| arm wide | 1 | 2,443,663 | 0.0183 [0.0126, 0.0243] | 0.087 |
| arm hires | 1 | 428,495 | 0.0326 [0.0237, 0.0423] | 0.131 |
| arm long | 1 | 613,583 | 0.0228 [0.0159, 0.0304] | 0.107 |
| the trunk alone (wide) | 3 | 2,443,663 | 0.0229 [0.0159, 0.0304] | 0.105 |
| SharedLatentNet (9.2) | 3 | — | 0.0189 [0.0131, 0.0253] | 0.090 |

- **The arm ranking is not supported on the test.**
  - The three final seeds of wide average 0.0229. That is close to the original arm's 0.0238 and above the sweep's one
    wide seed, 0.0183.
  - So the test cannot tell the sweep's ranking of wide over original from the variation between seeds.
  - No arm-against-arm contrast was registered.
- **The trunk alone did not improve on SharedLatentNet:** 0.0229 against 0.0189. No contrast between them was
  registered, and their intervals overlap. The trunk is 9.2's design plus hypothesis heads, and its role in the engine
  is to propose.
- **Retention:** section 5.

### 13. Compute

- **The test run:** 89 min on the Mac with 8 workers, for 32 scenes and 192 metamer pairs. Its verify took 4 min.
- **Per sequence** (CPU seconds and hypothesis evaluations):

  | cell | CPU seconds | evaluations |
  |---|---|---|
  | engine | 2.04 | 3,384 |
  | camera only | 1.15 | 2,069 |
  | sonar only | 1.39 | 3,023 |
  | `no_imagination` | 0.50 | 1,772 |
  | `persistent` | 0.28 | 1,241 |
  | active eig | 3.34 | 5,241 |
  | the PRIVILEGED oracle | 6.28 | 5,250 |

## Figures

All drawn from the test run's `summary.json` by `experiments/stage_9_integrated_figures.py`, in
[`figures/`](figures/):

| figure | what it shows |
|---|---|
| [`figure_primaries.png`](figures/figure_primaries.png) | R1–R3, R5 and R6 with their intervals and the effect floor, and R4's share; beside R1–R4, the restricted estimates |
| [`figure_reconstruction.png`](figures/figure_reconstruction.png) | box Brier of the engine, its single-sensor cells and every baseline, over every frame and at the last frame |
| [`figure_ablations_robustness.png`](figures/figure_ablations_robustness.png) | each ablation and robustness cell − the engine |
| [`figure_retention.png`](figures/figure_retention.png) | acoustic and optical retention for the engine, SharedLatentNet, the trunk alone and each 9.8 arm |
| [`figure_lineage.png`](figures/figure_lineage.png) | mass on the injected support, and on it plus its edits, frames 6–11, under the declared and the worst-term rules |
| [`figure_forecast.png`](figures/figure_forecast.png) | occupancy and camera forecasts per horizon against their persistence baselines |
| [`figure_active.png`](figures/figure_active.png) | the online box Brier per frame for every policy, in both active protocols |

## The end-to-end demonstration

`experiments/stage_9_integrated_demo.py` runs the final engine on smoke seeds only, never the pilot's or the test's.
- **The engine:** the engine's trunk and calibration v3.
- **Where and how long:** about 40 s, in one process on the CPU.
- **Output:** `results/stage_9_integrated/demo_20261208_b/` (`figure_demo.png`, `demo.json`, `demo.log`).
- **Not evidence:** it shows one example per row.
- **PRIVILEGED inputs:** the truths, the Brier scores and the choice of member shown (the one the committed belief
  disfavours) read the evaluator's latent scene. The engine never does.

`demo_20261208_b` supersedes `demo_20261208`, which is kept. The older run used calibration v2, and its figure was
drawn before the demo script gained integer reveal-step ticks. Every number is the same in both.

1. **Perception and hypotheses.** On one camera metamer pair, the engine commits with the camera over all 12 frames.
   It holds 128 hypotheses, and the top three carry 0.34, 0.33 and 0.33 of the mass. On the member it disfavours, its
   error on the difference pixels (1.3% of the image) is 0.987; on the other member, 0.002.
2. **Prediction.** The committed belief predicts the sonar: the expected intensity bin of each pixel at each frame,
   from its own hypotheses' first hits.
3. **Verification.** The sonar's pings then arrive one per step. The unweighted surprise is largest at the first
   step. The learned arbitration gave the fault-free pings reliabilities of 0.83–0.86, so the weighted surprise is
   lower.
4. **Belief revision.** After the twelfth ping the error on the difference pixels is 0.845, down from 0.987. The held
   support's own mass falls from 0.32 to 0.06, but its lineage (the held hypotheses plus their local edits) keeps 0.995,
   and the top hypothesis is always in it. So here the engine revised its held belief by editing it, and did not
   replace it.
   - **The reverse direction:** on a sonar metamer pair, the sonar commits and the camera reveals. The error on the
     difference pixels falls from 0.975 to 0.001. The surprise falls from 3.0 nats at the first step to 0.06 at the
     last. The held support's mass falls to 0 within six steps, while its lineage keeps 0.90: again an edit of the held
     belief.
5. **Imagination.** From frames 0–8 with both sensors, the hypotheses forecast frames 9–11. Box Brier: 0.086 at each
   horizon, against 0.126, 0.157 and 0.182 for positions frozen at frame 8.
6. **Active exploration.** The camera sees frames 0–2 only; then one ping per frame comes from the pose a policy picks.
   Mean online box Brier: eig 0.109, south 0.094, round robin 0.095 and random 0.099. **On this example eig did worse
   than every fixed policy.** It took the west pose at every step, where its information bound was highest. The
   example is kept as shown.

## What was built

| file | role |
|---|---|
| `src/underwater_world_trunk.py` | WorldTrunk (9.2's design plus four hypothesis heads with head scores), the loss with relaxed winner-take-all, the validation scores, the 9.8 arm measures and score, the training loop, loading and prediction. Pinned by the training protocol; no seed literal |
| `src/underwater_world_sensors.py` | the known sensor models: the exact sonar engine (per-pose crossing tables, first hits, region codes), the intensity-bin table and its likelihood, and the camera model (image formation, profiled radiances, blur grid, noise floor) and its likelihood. No seed literal |
| `src/underwater_world_belief.py` | the belief engine: trajectories, proposals, pruning and the tie rule, the evidence modes, lineage, the surprise, the forecast and the pose information. No seed literal and no random draws |
| `src/underwater_world_arbitration.py` | fault injection (evaluator side), the public features, the reliability model, the trivial detectors and AUROC. No seed literal |
| `experiments/stage_9_integrated_train.py` | the training seeds, the protected snapshot, the training data (Stage 9.1's, checked against its digests), the 9.8 arms and selection, staging for Modal, collection and the training verify |
| `experiments/stage_9_integrated_modal.py` | the Modal side of training: the probe, one GPU call per arm and seed. No seed literal; everything arrives in inputs staged on the Mac. Must never be edited (its hash is pinned) |
| `experiments/stage_9_integrated.py` | the evaluation seeds, the calibration, the cells and baselines, the metamers, the regions, the contrasts and verdicts, the pilot rule, the report and `--verify` |
| `experiments/stage_9_integrated_demo.py` | the end-to-end demonstration, on smoke seeds only |
| `experiments/stage_9_integrated_figures.py` | the figures, read from a run's `summary.json` only |
| `experiments/stage_9_integrated_dev_diagnostics.py` | PRIVILEGED development diagnostics on validation episodes (never part of the pipeline) |
| `experiments/stage_9_integrated_replay_diagnostic.py` | the post-hoc diagnostic of the training verify's replay miss (not imported by any pipeline) |
| `experiments/stage_9_integrated_post_hoc.py` | post hoc descriptions of the test run (R4 per kind, R5's region share), written after the outcome was seen. Not pinned, and read by no pipeline |
| `tests/test_stage_9_integrated.py` | 56 tests: exact sensor engines, metamer invariance, the tie rule, causal imagination, the pose choice, belief-state and injection semantics, proposals that read counting evidence only, lineage, the unweighted surprise, the runner's statistics and verify helpers, leakage with positive controls, seeds in both directions, and the empty-support convention, unit and end to end (Amendment 1) |
| `research/stage_9_integrated/run_all_verifies.sh` | the campaign's unit tests and the training, pilot and test verifies; without `--skip-earlier` it first chains every check from Stage 7 through 9.2 |

**Checkpoints:** the three final trunks are in `results/stage_9_integrated/20261208_final_v1/training/checkpoints/`
and the four 9.8 arms in `results/stage_9_integrated/20261208_sweep_v1/training/checkpoints/`. The calibration
(`calibration.json`, `sonar_tables.npz`) is in `results/stage_9_integrated/20261208_calibration_v3/`.

Reproduce, from the repository root:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest tests.test_stage_9_integrated
.venv/bin/python experiments/stage_9_integrated.py --verify results/stage_9_integrated/pilot_20261208_c
.venv/bin/python experiments/stage_9_integrated.py --verify results/stage_9_integrated/20261208_integrated_test_v2
.venv/bin/python experiments/stage_9_integrated_train.py --verify results/stage_9_integrated/20261208_final_v1
.venv/bin/python experiments/stage_9_integrated_train.py --verify results/stage_9_integrated/20261208_sweep_v1
zsh research/stage_9_integrated/run_all_verifies.sh research/stage_9_integrated/final_checks.log results/stage_9_integrated/20261208_integrated_test_v2
```

The two training verifies exit 1, as recorded (Training, below). Retraining needs Modal; everything else needs only
the Mac. [`STAGE_10_SNAPSHOT.md`](STAGE_10_SNAPSHOT.md) lists the environment, the frozen artifacts and their hashes,
and how to call the engine on new data.

## Training (executed, not verified)

- **Data:** Stage 9.1's training and validation episodes (4,096 and 512), exactly; every array hashes to 9.1's stored
  digests.
- **Recipe:** the Stage 7.2 recipe (batch 16, AdamW at 0.002 with cosine decay, weight decay 10⁻⁴, gradient clip 1.0),
  9.2's presence patterns and loss, plus the two head terms. Every weight was fixed in advance in
  `training_protocol.json`, frozen before any trunk training.
- **The 9.8 sweep,** one seed per arm, selected on validation only:

  | arm | width | state | epochs | parameters | box Brier, both sensors | box Brier, sonar frames 0–2 only | head coverage | arm score |
  |---|---|---|---|---|---|---|---|---|
  | original | 32 | 8 × 8 | 15 | 613,583 | 0.0151 | 0.0386 | 0.0237 | 1.00 |
  | wide | 64 | 8 × 8 | 15 | 2,443,663 | 0.0110 | 0.0311 | 0.0199 | **0.79** |
  | hires | 32 | 16 × 16 | 15 | 428,495 | 0.0193 | 0.0436 | 0.0279 | 1.20 |
  | long | 32 | 8 × 8 | 45 | 613,583 | 0.0138 | 0.0363 | 0.0224 | 0.93 |

  Lower is better in every column, all on validation. The arm score is the mean of the three ratios to the original
  arm. The column with the sonar for frames 0–2 only is the last-frame box Brier with the camera at every frame and
  the sonar for the first three frames: the selection's "retention" measure. It is an absolute error, so it also tracks
  overall accuracy, and wide wins every column. **The arm choice therefore cannot show whether size fixes Stage 9.2's
  acoustic memory;** the test's retention contrast per arm does (What the results show, section 5). The hires arm has
  fewer parameters than the original: a 16 × 16 state drops one downsampling level, so it tests latent resolution, not
  capacity.
- **The final run:** three seeds of wide. The engine's trunk is the final seed with the lowest recorded validation
  objective; its margin over the runner-up is 5.6 × 10⁻⁴, close to a tie (below). All three seeds are evaluated as the
  trunk-alone baseline.
- **Compute:** Modal, one NVIDIA L4 per call. The sweep cost $1.46 and the final run $1.27 (estimated from Modal's
  published rates), plus small probes, under the campaign's $3.00 cap. No further training was possible within it.
- **The training verify fails its last check.** It passes the artifact hashes, the training code, the data (regenerated
  exactly), each seed's initial weights (bit for bit) and the selection (replayed from each checkpoint's history). It
  fails the re-score of the selected weights on the Mac: the largest difference from the recorded GPU scores is
  3.7 × 10⁻⁴ (final) and 2.8 × 10⁻⁴ (sweep), against a frozen tolerance of 10⁻⁴.
  - **The cause, a design error of the protocol:** the tolerance was copied from Stage 9.2, whose scores are continuous
    in the arithmetic. This campaign adds the head-score term, a cross-entropy whose target is the head with the lowest
    BCE (an argmin). Where two heads nearly tie, any arithmetic difference flips the target, so the term jumps.
  - **The evidence** (`training_replay_diagnostic.json`, post hoc): every score without the head-score term replays
    within 7.6 × 10⁻⁶; every miss over 10⁻⁴ is in that term or an objective containing it; TF32 emulation moves the
    Mac no closer to the record; the Mac's own MPS-against-CPU noise is at most 1.2 × 10⁻⁷.
  - **Selections on the Mac:** the re-score picks the same arm (wide) and keeps the order of the two leading final
    seeds, by 6.1 × 10⁻⁴.
  - **Nothing in the verify or its tolerance was changed.** The training is therefore executed, not verified.

## Calibration

All fitted on training and validation episodes only, then hashed and pinned before the pilot
(`results/stage_9_integrated/20261208_calibration_v3/`):
- **The sonar tables:** P(bin | region, range band), one per pose, from 256 training episodes rendered at each pose.
- **The reliability model:** fitted on 96 training episodes with injected faults, checked on 48 validation episodes:
  AUROC 0.88 (learned) against 0.69 (trivial) for the sonar, 1.0 against 1.0 for the camera.
- **By grid search on 48 validation sequences** (the per-pixel log score of the final occupancy, arbitration off),
  sensor by sensor: τ_c = 2,700, the camera noise floor 0.005, τ_s = 540, and the structural prior 0.
  - **Both temperatures ended on the extended grid's ceiling** after the three rounds the edge rule allows, with the
    sonar score still improving there. The structural prior sits at its hard zero bound.
  - **What that means:** the calibrated engine discounts each sensor's log-likelihood by large factors, a sign that the
    models' per-pixel independence overcounts evidence.
- **Fixed in advance, not searched:** `keep_nats` 25, the tie band 10⁻⁹, `tie_cap` 256, `max_hypotheses` 128.
- **Calibration v2** is the same fit run with the reviewed engine. It reproduces v1 bit for bit (tables, every grid
  point, the choices and the reliability coefficients), as the code implies: the review's fixes leave `full`-mode
  inference unchanged.
- **Calibration v3,** the one the test uses, is the same fit again, run with the engine fixed by Amendment 1. It equals
  v2 apart from the recorded belief-module hash, the runner hash and the run time. The sonar tables are bit-identical.
  Calibration never calls the fixed code, because it streams without a forecast frame.

## Limitations

**From the results:**
- **The engine does not keep indistinguishable alternatives open.** On double metamers it puts about 0.20 on the
  difference pixels, against an optimum of 0.5, and never holds both completions with mass ≥ 0.01.
- **R3 does not show "no harm".** Its interval allows harm up to 0.010 (0.017 restricted).
- **Detection is shown when the camera is wrong, not when the sonar is wrong** (by kind, post hoc intervals).
- **Revision is not mainly editing.**
  - About a third of metamer revisions end outside the held lineage.
  - Recovery from an injected wrong belief is almost entirely rebuilding.
  - Without regeneration the box Brier rises by 0.171.
- **The advantage over the learned baselines is not like for like.** The engine knows the simulator's motion rule and
  uses sensor models fitted on its training episodes.
  - On the camera-wrong pairs the trunk alone with both sensors scores lower on the difference pixels than the engine's
    revision (point values).
  - Late fusion is lower on the familiar and motion families (point values).
- **Conflicting inputs:** a conflicting camera costs 0.139, and learned arbitration did not prevent it.
- **Arbitration:** learned arbitration gives no reconstruction gain over trivial detectors, despite a better sonar
  AUROC.
- **Active perception:** eig shows no detected gain over round robin or random, at about 25–43% more CPU time.
- **9.8:**
  - No arm keeps early pings.
  - The test cannot tell the arm ranking from seed variation.
  - The trunk alone did not improve on SharedLatentNet (0.0229 against 0.0189; no contrast registered).
- **The engine's acoustic retention is not attributed to explicit memory alone.** It is confounded with the known sonar
  model.
- **Cross-modal prediction was measured camera → sonar only.**
- **The imagination gain** is measured against frozen positions, under the simulator's own motion rule.
- **Empty supports:** 9.0% of the `camera_first3` active sequences end with an empty support.

**Of the design, known before the test:**
- **One simulator, one test run.** Every scene comes from the Stage 7–9 simulator, and the test is a single run of
  32 scenes and 64 pairs per kind. Nothing here was checked on real sensors.
- **The hypothesis space** is one rigid object translating at constant velocity, reflected at the canvas limits, seen
  from three fixed sonar poses. Rotation, deformation, several objects and a moving platform are outside it.
- **The sonar likelihood is misspecified.** An independent-pixel table over hard region codes cannot represent returns
  that spread in front of the surface and into the acoustic shadow. On validation episodes a wrong hypothesis outscores
  the truth in most episodes (PRIVILEGED development diagnostics). One bounded fix failed its pre-written criterion.
- **Both temperatures sit at the calibration grid's ceiling** (τ_c 2,700, τ_s 540), and the structural prior at its
  zero bound. The models' per-pixel independence overcounts evidence. The temperatures were fitted with arbitration
  off, and the evaluated engine runs with learned arbitration.
- **Empty beliefs follow a convention** (Amendment 1). Hypotheses are proposed only from a trunk pass whose evidence
  anchors a frame. A belief with none predicts the empty scene, and in the active runs the trunk reads the camera only.
- **The active policy maximizes a bound,** a pairwise Bhattacharyya lower bound on the mutual information between the
  top 32 hypotheses and the next ping's bins, not the mutual information itself.
- **The camera cross-consistency feature is 0 outside `full` mode,** so arbitration in the `current`, `belief_state`
  and injected cells rests on self-consistency features, out of its fitted distribution.
- **The training is executed, not verified:** the training verify fails its re-score tolerance (Training, above).
- **R5 was under-powered by design.** The pilot's precision rule was not met at the largest affordable scene count. Its
  projected half-width was about 0.013; the test's was 0.018, and the effect was detected anyway.
- **Unit-test gaps:** fault injection, the active run's use of the chosen pose's table, and the arbitration's
  false-alarm rate on fault-free data.

## Disclosures

Before the first freeze (smoke, pilot and validation seeds only; details in [`PROTOCOL.md`](PROTOCOL.md)):
1. **The design departs from the roadmap's in dated, recorded ways,** each adopted before any test data existed
   (`research/stage_9/ROADMAP.md`, pre-freeze amendments, and `PROTOCOL.md`, deviations). The ones that touch the
   primaries:
   - **R4 is a within-pair share** of the unweighted surprise (null 0.5), not a pooled AUROC: the two kinds' surprises
     are in different units.
   - **R1–R4 use a pair bootstrap,** not a scene bootstrap: metamer pairs are not tied to scenes.
   - **R5's region is `camera_unseen_now`,** the box pixels the camera does not see at the last frame.
   - **R6 = injected wrong − injected right,** not wrong − batch from scratch, which mixes the cost of the wrong belief
     with the cost of the belief-state pipeline. Batch and sequential from scratch are secondaries.
   - **Verdicts need an effect floor, 99% of bootstrap replicates defined, and K1** for R1–R4.
2. **The model departs from the roadmap's too:** an intensity-bin sonar table instead of reader classes, a power
   likelihood instead of a robust mixture for arbitration, regeneration at every step instead of a surprise threshold,
   a Bhattacharyya bound instead of the exact mutual information, and a likelihood tie rule in pruning.
3. **The independent code review's 13 findings were all adopted before the pilot,** two of them blocking (proposals that
   read frozen raw frames, and R6's attribution). The same reviewer's check of the fixes found no new blocking issue.
4. **Calibration:** both temperatures ended on the grid's ceiling, and the structural prior at its zero bound
   (Calibration, above). The temperatures were fitted with arbitration off; the evaluated engine runs with learned
   arbitration.
5. **The sonar likelihood is misspecified,** by the PRIVILEGED development diagnostics on validation episodes. One
   bounded fix, with its criterion written first, failed and was reverted (`dev_diagnostics/`).
6. **The training verify fails its last check** (Training, above). TF32 and cuDNN autotuning were on; 9.2 had them off.
7. **Declared scope limits:** the tie rule rescues ties only within `keep_nats`; the camera cross-consistency feature is
   0 outside `full` mode; the fault detector keeps a one-frame buffer of the raw previous observation, which feeds only
   the reliabilities; R4's unweighted surprise is computed on the support kept under the weighted belief's pruning; the
   runner's engine plumbing lies outside the pinned engine code and was diffed against the calibration's copy at the
   freeze (identical but for the wording rule's sentence on R6).
8. **Seen before the freezes:**
   - the smoke outputs on one scene each, which are not evidence
   - the pilot at 6 scenes and 8 pairs per kind: R1 −0.279, R2 −0.360, R3 −0.013, R4 0.44, R5 −0.036 and R6
     3.4 × 10⁻⁴. All three pilots gave these values, because the two re-pilots reproduce the first exactly.
   - **Before the second freeze only:**
     - **Pilot b's empty shares:** camera-metamer commits 25%, double-metamer commits 6.25%, and the sonar-led active
       sequences 19.8%.
     - **Pilot c's restricted estimates:** R1 −0.244 over 6 of 8 camera pairs, R3 −0.010 over 7 of 8 double pairs, R4
       0.36 over 14 pairs, and 80.2% of the `camera_first3` active sequences kept.

   No primary, contrast, verdict rule or seed changed after any pilot estimate was seen. R4 in particular stays as
   designed. One analysis was added after a pilot observation: the restricted estimates (item 12).

During the first test run (v1), which stopped without a result:

9. **The seed scans were first implemented during that run.** `PROTOCOL.md` (Integrity) describes them, but the
   `SeedTests` class was added to `tests/test_stage_9_integrated.py` while the run was in progress. The test file is
   not pinned by the frozen protocol and is not read by the runner, so no result could depend on it.
10. **Reading rules for R5 and the retention contrasts** were written into `research/stage_9/PROGRESS.md` at 04:58 EST,
    during that run and before any test result existed. They add cautions; they change no contrast or verdict.

Between the failed run and the second freeze ([`AMENDMENT_1.md`](AMENDMENT_1.md)):

11. **The fix.**
    - **The bug:** `top_rows` and `forecast` had no case for a belief with no hypothesis.
    - **The fix:** an empty belief predicts the empty scene, the convention `occupancy_map` already applied.
    - **Tests:** the new tests fail on the pre-fix code.
    - **Non-empty beliefs are unaffected:** the fixed functions are bit-identical to the old ones there.
    - **The re-runs:** calibration v3 and two new pilots reproduce their superseded versions, apart from the new
      records.
    - **The calibration's runner copy** differs from the frozen runner in three places, none of which calibration
      calls: the summary, one settings description and the pilot constant.
    - **The re-freeze:** `protocol_v2.json` was frozen at 06:47 EST. The test seeds are unchanged; the amendment says
      why.
12. **The restricted estimates were added after pilot b showed how often supports are empty,** before any test outcome.
    - **What they are:** R1–R4 over the pairs whose every commit holds a hypothesis, and the active contrasts over the
      sequences where every policy's belief does.
    - **The reading rule:** R1–R4 are read with them. The verdicts stay the frozen ones, over every pair.
    - **The figure:** the primaries figure draws them next to the primaries. It was checked on pilot data only.
13. **`--smoke` is refused** because its calibration predates the fix. This is a known defect (Amendment 1,
    section 8).

After the second freeze:

14. **The test run v2** started at 06:48:11 EST and finished at 08:17:25, after 89 minutes, with exit code 0.
    - **Its verify** passed (08:18–08:22).
    - **Nothing the runner reads changed** between the freeze and the run.
    - **During the run** only files the runner does not read were edited: this README, the Stage 10 snapshot, the
      roadmap and the figures script. The figures script's edit was its retention labels. The primaries change had
      been drawn on pilot c at 06:45, before the run.
    - **The only computation during the run** was a digest of pilot c's summary at 06:51, a JSON read of about a
      second. No figure was drawn, and no test or verify ran.
    - **The timings:** the recorded CPU seconds are process times, so they are little affected by other work on the
      Mac. The 89-minute wall time could be, slightly.
15. **Added after the outcome was seen.** These are descriptive and decide no verdict:
    - **The post hoc script:** `experiments/stage_9_integrated_post_hoc.py` writes
      [`post_hoc_test_v2.json`](post_hoc_test_v2.json). It holds R4's share per kind with the primary's pair bootstrap,
      and R5's region share from the saved counts.
    - **The readings** here beyond the frozen labels, for example R4 by kind, and revisions split into reweighting,
      editing and rebuilding. That split comes from registered secondaries.
16. **The retention figure's titles were re-wrapped.** They overlapped in the first render from the test summary. They
    now run on two lines and the figures were drawn again; nothing else changed. The figures script is not pinned.
17. **The final checks** ran from 08:27:11 to 10:54:40 EST: `run_all_verifies.sh` without `--skip-earlier`, into
    [`final_checks.log`](final_checks.log), with the full output in `final_checks.log.full` and each earlier stage's
    log in `final_checks.log.earlier*`. The script's exit code 0 is not a pass; its lines are read below. They are the
    first recorded complete run of the full suite and of the chain since Stage 8.5: 9.1's final checks were stopped
    during the unit tests at the user's request, and 9.2's ran with `--skip-earlier`.
    - **The verifies:**
      - **Stages 7.1–8.5:** every line equals Stage 8.5's recorded final checks once the timings are removed: exit
        codes, verified files, artifacts, replay differences and verdicts.
      - **9.1 and 9.2:** 9.1's lines equal its recorded verify logs, and 9.2's equal its recorded final checks.
      - **This campaign:** pilot c and test v2 pass with their recorded lines. The two training verifies exit 1 with
        the recorded differences, 0.000282 (sweep) and 0.000370 (final); see "Training".
    - **The unit tests:** 428 ran, which is the 294 of Stage 8.5 plus 32 (9.1), 46 (9.2) and 56 (this campaign).
      427 pass.
    - **The one failure:** `test_no_earlier_seed_inside_identifiers_of_stage_9_1_files` in `tests/test_stage_9_1.py`.
      - **What it checks:** that strict scan reads every file under `research/stage_9/`. It exempts only 9.1's own
        protected snapshot, because a snapshot lists earlier files whose names carry seeds.
      - **What it flags:** the later snapshots in that folder list the same names. In
        `protected_sha256_before_stage_9_2.json` and in this campaign's `protected_sha256_before_stage_9_integrated.json`
        it matches six Stage 6 checkpoint names, `catalog_<seed>.pt` and `structured_<seed>.pt`, and nothing else.
      - **It predates this campaign:** the same scan, run over the committed tree of Stage 9.2 (`a0db880`), fails on
        9.2's snapshot alone. This campaign's snapshot is a second instance of the same failure.
      - **Why it stays:** the test is a protected file of Stage 9.2 and of this campaign, and both verifies fail on any
        changed protected file. A fix in place would make both fail from then on, so this stays a known failure of the
        full suite. Later stages avoid adding to it by writing their protected snapshots outside `research/stage_9/`:
        the scan reads only 9.1's own folders, so a snapshot in, say, `research/stage_10/` adds no hit.
    - **After the chain:** the full suite, re-run from 11:00 to 11:10 EST with the chain's logs in place, gives the same
      428 tests and the same single failure ([`tests_after_final_checks.log`](tests_after_final_checks.log)). This
      campaign's `SeedTests` (6 tests) pass with those logs in place, and the privacy check finds nothing.

## Completion status

Status levels: implemented, executed, verified and scientifically supported. "Supported" holds for this simulator and
this one run only.

| study | implemented | executed | verified | scientifically supported |
|---|---|---|---|---|
| 9.3 arbitration | yes | yes | yes | **in part** |
| 9.4 explicit hypotheses | yes | yes | yes | **coverage only** |
| 9.5 imagination | yes | yes | yes | **yes,** under the simulator's motion rule |
| 9.6 cross-modal belief revision | yes | yes | yes | **R1, R2 and R4, in part** |
| 9.7 active perception | yes | yes | yes | **no** |
| 9.8 scaling | yes | yes (on Modal) | the evaluation yes, the training no | **no** |
| Stage 9.2's acoustic memory | — | yes | yes | **answered** |

- **9.3:** the learned detector separates sonar faults better than trivial ones (AUROC 0.89 against 0.68, no
  interval). It gives no reconstruction gain over the trivial detectors, and its gain over no arbitration is below 0.002.
- **9.4:** the truth is exactly in the support in 81% of sequences. Keeping indistinguishable alternatives open is
  **not supported**.
- **9.5:** the forecasts beat frozen positions at every horizon, for occupancy, the camera and the sonar.
- **9.6:**
  - R1 and R2 hold.
  - R4 holds overall and, by kind, on the camera pairs only.
  - R3 detected no difference.
  - The revisions mix reweighting, editing and rebuilding.
- **9.7:** eig shows no advantage over round robin or random.
- **9.8:** no arm keeps early pings, and the test cannot tell the arm ranking from seed variation.
- **Stage 9.2's acoustic memory:** the learned trunks keep no early pings at any tested size. The engine keeps them
  (R5), together with its known sonar model.

| deliverable | where | status |
|---|---|---|
| the integrated model | `src/underwater_world_*.py`, the engine's trunk and calibration v3 | implemented, executed, verified (the test verify) |
| the training pipeline | `experiments/stage_9_integrated_train.py`, `experiments/stage_9_integrated_modal.py` | implemented and executed; not verified (the re-score tolerance) |
| checkpoints | `results/stage_9_integrated/20261208_final_v1/` and `20261208_sweep_v1/` | present, with their hashes pinned in the protocols |
| the report | this README | written from the verified test run |
| visualizations | [`figures/`](figures/) and the demo figure | drawn from the verified summary; the demo from smoke seeds |
| ablation and scaling results | sections 10 and 12 | executed and verified |
| capabilities and limitations | Limitations, above, and the snapshot | written |
| the end-to-end demonstration | `results/stage_9_integrated/demo_20261208_b/` | executed on smoke seeds; not evidence |
| the reproducible snapshot | [`STAGE_10_SNAPSHOT.md`](STAGE_10_SNAPSHOT.md) | written |
| the final checks, Stage 7 through 9.8 | [`final_checks.log`](final_checks.log), [`tests_after_final_checks.log`](tests_after_final_checks.log) | every verify gives its recorded result; 427 of 428 unit tests pass, and the one failure predates this campaign (disclosure 17) |
