# Integrated Stages 9.3–9.8 protocol: one world model, one confirmatory evaluation

**Status: FROZEN at 04:37:14 EST on 2026-12-08,** after the power pilot and its `--verify`, before the single test run.
`protocol.json` sha256 `21042712387e2c23a84ba8ec92ea14a911b1ba780595734ce80bb02f393924b1`. This document was written
before any test data of this campaign existed; only this status line changed at the freeze. There are two freezes:
1. **`training_protocol.json`**, frozen before any trunk training of the campaign. It pins:
   - `src/underwater_world_trunk.py`, `experiments/stage_9_integrated_train.py` and
     `experiments/stage_9_integrated_modal.py`
   - the data, the recipe, the presence patterns, the loss and its scales, the arms, the selection rules and the
     compute block (TF32 and cuDNN autotuning on)
   - the training verify and its tolerance, through the pinned training script (see "Training" for why that
     tolerance failed)
2. **`protocol.json`,** written by `experiments/stage_9_integrated.py --write-protocol` after the power pilot and before
   the single test run. The runner refuses to run if its settings differ from this file. It pins the SHA-256 of:
   - **the analysis code** (`ANALYSIS_CODE`): `src/underwater_world_belief.py`, `src/underwater_world_sensors.py`,
     `src/underwater_world_arbitration.py`, `src/underwater_world_trunk.py`, `experiments/stage_9_integrated.py` and
     `experiments/stage_9_integrated_train.py`. Building the settings also re-checks the training code (the train,
     Modal and trunk scripts) against the frozen training protocol's pins.
   - **every frozen input:** the calibration artifacts (`calibration.json`, `sonar_tables.npz`), the engine trunk, every
     final trunk and every sweep arm, the training protocol and the protected-file snapshot
   - **the power pilot's `pilot.json`.** The test scene count is read from it, so no code changes between the pilot and
     the test run.

**Authorization.**
- The user asked on 2026-12-07 for Stages 9.3–9.8 to be built as one system, trained once, and evaluated in one
  comprehensive confirmatory run: "Do not stop for approval between stages."
- The design is "Integrated Stages 9.3–9.8" in `research/stage_9/ROADMAP.md`.
- **Compute:** training on Modal GPUs (an NVIDIA L4) under a campaign cap of $3.00 ("Approve, train on Modal" covers
  Modal for training only). Data generation, calibration, the pilot, the test run, every verify and the demo run on
  the Mac.
- Not authorized: any other external compute, and commits unless the user asks.

## Question

Can one world model that keeps explicit hypotheses about the scene, scored by known models of both sensors, revise a
wrong belief formed from one sensor when the other sensor arrives? It must do so in both directions, keep
indistinguishable alternatives open, and do it as revision rather than as reconstruction from scratch.

The six primaries ask:
1. **R1, R2:** when one sensor's evidence is exactly ambiguous between two scenes (exact metamers) and the other sensor
   tells them apart, does the belief formed from the first sensor get better once the second arrives? Camera wrong
   (R1) and sonar wrong (R2).
2. **R3:** when neither sensor tells the two scenes apart (double metamers), does the arrival of the second sensor
   leave the belief no worse? A positive R3 is harm.
3. **R4:** does the discrepancy between what the belief predicts and what arrives single out the member the committed
   belief disfavours? This is detection, within each pair.
4. **R5:** do three early sonar pings still help at the last frame, in the box pixels the camera does not see then?
   This is 9.2's acoustic-memory question, asked of an explicit memory.
5. **R6:** after a wrong belief is injected mid-sequence, does the engine end worse than after an injected right
   belief, on the same later evidence and through the same pipeline? A positive R6 is a recovery cost. Whether the
   engine recovers by revising the held belief or by building a new one is read from the lineage trace, not from R6.

Neither sensor is assumed to be better, and every contrast is two-sided.

## The integrated system (public inputs only)

**1. The learned trunk** (`src/underwater_world_trunk.py` WorldTrunk; 9.2 generalized).
- SharedLatentNet's design: two PerceptionNet-design encoders, the mean over the sensors present, one ConvGRU shared
  state, an occupancy decoder with fused skips, and a skip-free sensor decoder.
- **Added:** K = 4 multiple-choice hypothesis heads with head scores, trained by relaxed winner-take-all (winner weight
  0.95). Each head is an alternative completion of the object at the current frame.
- **Inputs:** FusionNet's packed public inputs. Presence is read from the inputs.
- **Role in the engine:** proposals only. No trunk output is ever a weight.

**2. Explicit world hypotheses (9.4)** (`src/underwater_world_belief.py`).
- **A hypothesis** is one rigid moving object: a shape mask (any shape) and its position in every frame. The positions
  follow the simulator's own motion rule per axis (constant velocity, reflection at the canvas limits). The canvas
  margins are hypothesis variables. Distinct (start, velocity, margins) with the same positions are merged and their
  prior masses summed.
- **Weights:** log w = log prior(shape) + log prior(trajectory) + camera log-likelihood / τ_c + sonar log-likelihood /
  τ_s.
- **Proposal sources** (all deterministic):
  - trunk memory: the trunk's occupancy aligned on the estimated motion (7.7A `estimate_offsets`)
  - trunk heads
  - evidence construction: the observed object pixels; closure: their hole-filled and hull closures
  - library alignment: the best-matching Stage 7.7C broad-library shapes (one source among several, never a catalog)
  - local edits of the leading hypotheses: blobs of never-observed pixels added or erased, pixels the evidence calls
    object added and pixels it calls free erased
- **Pruning:** hypotheses within `keep_nats` of the best are kept, the best `max_hypotheses` by weight, plus (exempt
  from that cap, at most `tie_cap`) every other one whose evidence part ties within `tie_band` with a kept one's. So
  completions the evidence cannot tell apart survive whatever their prior.

**3. Known sensor models** (`src/underwater_world_sensors.py`), prior-free and exactly invariant on metamers.
- **Camera:** linear image formation, I = blur(o′a + g′b + s c) + noise, with the strip s from the public validity mask
  composited before the blur. Per hypothesis the object, background and occluder radiances are profiled by least
  squares, the blur σ over a grid derived from the training-optics range only, and the noise variance with a floor
  fitted on validation. Exact camera metamers get bit-identical likelihoods.
- **Sonar:**
  - exact first hits of every fine ray, by per-pose crossing tables with the slab arithmetic of `first_hits`
  - acoustic region codes per pixel; for the true occupancy they equal `acoustic_regions(truth)` bit for bit
  - the observation is the public max channel of the sonar features, binned; the likelihood is a table P(bin | region,
    range band) per pose, fitted on training episodes only (`RANGE_BANDS` = 6)
  - a hypothesis enters only through its first hits, so exact sonar metamers get bit-identical likelihoods

**4. Arbitration (9.3)** (`src/underwater_world_arbitration.py`).
- **Reliability** per frame and per ping = 1 − P(fault), from one logistic regression per sensor fitted on training
  episodes with injected faults.
- **Features, public only:** self-consistency (the change from the previous present frame or ping; for the sonar also
  the echo energy and the share of bright covered pixels) and cross-consistency (the observation's goodness of fit
  under the belief's current best hypothesis).
- **Use:** a frame's likelihood terms enter with weight r (a power likelihood).
- **Faults:** frozen camera frames, sonar dropouts, bursts of false returns and sonar gain drift. The test ranges are
  wider than the training ranges, and the in-distribution share is reported. Trivial detectors (exact frame equality,
  near-zero echo energy) are reported beside the learned one.

**5. Revision (9.6).** Each step adds the arriving observations, scores every hypothesis on them, regenerates proposals
from the evidence that counts (in `full` mode every observation so far; in `current` and `belief_state` mode the
step's own observations, with the trunk's recurrent state), merges, reweights and prunes. Regeneration runs at every
step (no threshold). Camera evidence is read only through a trunk pass that was given that frame (asserted).
- **Lineage:** after an injection or a metamer commit, the held support is marked. Its local edits carry the mark;
  fresh proposals do not. After each later step the trace gives the posterior mass on the marked hypotheses, and on
  them plus their edits, and whether the top hypothesis is one of them. This is how revision of the held belief is told
  apart from re-reconstruction.

**6. Imagination (9.5)** (`forecast`). Per hypothesis: future positions from its own trajectory, the camera frame from
its own profiled radiances with the strip extrapolated from the public masks, and per pose the bin distribution of its
sonar region codes. The predictive is the weighted mixture. No future observation is read, and only frames that
arrived are used.

**7. Active perception (9.7).** For each ping, a pose from `SONAR_POSES` (south, west, northeast) is chosen before the
ping arrives, by the pairwise Bhattacharyya lower bound on the mutual information between the hypothesis (the top
`EIG_COUNT` = 32) and the next ping's bins. Ties go to the fixed order south, west, northeast.

**Determinism.** Inference makes no random draws. Every tie-break is keyed on the public inputs only, never on a
sequence index, member or label.

**Evidence modes** (inference-time ablations):
- `full`: every observation so far
- `current`: the latest step's observations only
- `belief_state`: raw observations are discarded after each step. Every hypothesis's evidence so far is frozen into an
  inherited term (the best held one is 0). A frozen step's observations never count again, so reading the belief
  between steps counts each observation once. A local edit inherits its parent's term. Any other new hypothesis
  inherits the best held term, 0 (`fresh_inherit` "best", the declared rule), or, in the secondary `_worst` cells, the
  worst (`fresh_inherit` "worst").

## Training (Modal) and its verify

- **Data:** Stage 9.1's training and validation episodes (4,096 and 512), exactly. Every array hashes to 9.1's stored
  digests. On Modal they were read from the Stage 9.2 volume.
- **Recipe:** the Stage 7.2 recipe (batch 16, AdamW at 0.002 with cosine decay, weight decay 1e-4, gradient clip 1.0).
  The presence patterns and the loss are 9.2's, plus the two head terms. Every weight was fixed in advance.
- **9.8 arms,** one seed each (`SELECTION_SEED_9_INT`): original (width 32, state 8 × 8, 15 epochs), wide (width 64),
  hires (state 16 × 16) and long (45 epochs).
- **Selection:**
  - **epoch:** the lowest validation objective, averaged over both, camera only and sonar only
  - **arm:** the lowest arm score, the mean of three ratios to the original arm (box Brier with both sensors, acoustic
    retention under `sonar_first3`, head coverage)
  - **chosen:** wide (arm score 0.79; long 0.93, original 1.00, hires 1.20)
  - **final:** three seeds of wide (`TRUNK_SEEDS_9_INT`)
- **The engine's trunk:** the final seed with the lowest recorded validation objective at its selected epoch. Its
  margin over the runner-up is 5.6 × 10⁻⁴. That is the size of the head-score term's replay jumps below (up to
  3.7 × 10⁻⁴ on the Mac, 5.5 × 10⁻⁴ under the TF32 emulation), so the pick between those two seeds is close to a tie.
  The Mac re-score keeps the same order, by 6.1 × 10⁻⁴. Every final seed is evaluated as the trunk-alone baseline.
- **Compute:** sweep $1.46, final $1.27, plus the probes. The campaign stayed under the $3.00 cap.
- **The training verify failed one check.**
  - **Passed:** the artifact hashes, the training code, the data regenerated exactly, each seed's initial weights
    regenerated bit for bit, and the selection replayed from each checkpoint's history.
  - **Failed:** the re-score of the selected weights on the Mac. The final run's largest difference from the recorded
    GPU scores was 3.7 × 10⁻⁴ and the sweep's 2.8 × 10⁻⁴, against a tolerance of 10⁻⁴
    (`research/stage_9_integrated/training_verify_{final,sweep}_v1.log`).
  - **The cause, as a design error of this protocol:** the 10⁻⁴ tolerance was copied from Stage 9.2, whose scores are
    continuous in the arithmetic. This campaign adds the head-score term: per frame, a cross-entropy whose target is the
    head with the lowest BCE (`head_terms`, an argmin). Where two heads nearly tie, any arithmetic difference can flip
    that target, so the term jumps instead of drifting. The tolerance was not re-derived for a discontinuous term.
  - **The evidence** (a post-hoc diagnostic, below):
    - **Continuous terms replay:** every score without the head-score term is within 7.6 × 10⁻⁶ of the GPU record.
    - **Only the head-score term misses:** every difference over 10⁻⁴ is in the head-score term or an objective that
      contains it.
    - **TF32 is not the explanation.** An earlier draft of this section blamed TF32 (on in this campaign, off in 9.2).
      Rounding every convolution and linear input to TF32 on the Mac moves the head-score term by up to 5.5 × 10⁻⁴ on
      checkpoints that otherwise replay. For the engine's trunk (the 3.7 × 10⁻⁴ miss) it moves the Mac no closer to
      the record (3.6 × 10⁻⁴ after emulation). Any arithmetic difference flips near-ties: the GPU's summation order,
      TF32 or the Mac's kernels.
    - **The Mac's own noise is small:** MPS against CPU on the Mac differs by at most 1.2 × 10⁻⁷.
  - **Selections on the Mac:**
    - **The arm choice:** the Mac re-score picks the same arm (wide).
    - **The engine's trunk:** the Mac re-score keeps the same order of the two leading final seeds, by 6.1 × 10⁻⁴.
  - **What was done:** nothing in the verify or its tolerance was changed. The diagnostic
    (`experiments/stage_9_integrated_replay_diagnostic.py`, not imported by any pipeline) records:
    - the per-entry differences
    - a TF32 emulation (inputs and weights of convolutions and linear layers rounded; the GPU's algorithms and
      summation order are not emulated)
    - the Mac's own device noise
    - the selection margins

    Its output is `research/stage_9_integrated/training_replay_diagnostic.json`.
  - **Status:** the training is executed, not verified.

## Calibration (training and validation episodes only)

All of the following come from training and validation episodes only, and are hashed and pinned before the pilot. The
calibration records the hashes of the engine code it ran (`ENGINE_CODE`) and keeps a copy of its runner. The evaluation
refuses a calibration fitted with other engine code.
- **The sonar tables:** P(bin | region, range band), one per pose, from 256 training episodes rendered at each pose.
- **The margin prior:** the canvas margins of the training-library shapes.
- **The reliability model:** fitted on 96 training episodes with injected faults (`FAULT_SEED_9_INT`), checked on 48
  validation episodes (`CALIBRATION_FAULT_SEED_9_INT`).
- **The temperatures, the camera noise floor and the structural prior,** by grid search on 48 validation sequences:
  - **objective:** the mean per-pixel log score (p clipped to [10⁻⁴, 1 − 10⁻⁴]) of the final occupancy maps on the
    7.7A dilated box pixels, every frame, with arbitration off
  - **per-sensor searches,** in order: the camera temperature and noise floor on camera-only runs; the sonar
    temperature on sonar-only runs; the structural prior last, on joint runs with the chosen temperatures and floor.
    The joint protocol alone leaves the sonar temperature unidentified, because the camera dominates it.
  - **the edge rule:** a choice on the edge of its dimension's grid adds one further value on that side
    (temperatures × 3 or ÷ 3, the floor × 4 or ÷ 4, the prior pair × 2; the zero prior is a hard bound), up to three
    rounds per search. A choice still on an edge after them is reported as a limitation.
- **Fixed in advance, not searched:** `keep_nats` 25, `tie_band` 10⁻⁹, `tie_cap` 256, `max_hypotheses` 128, the
  memory thresholds 0.35, 0.5 and 0.65.
- **Disclosed:** validation covers only 20-pixel canvases with cardinal motion.

## Systems and cells

Every cell runs on every test sequence at the nominal pair (optical low, acoustic standard) unless its name says
otherwise.

**The integrated engine** (primary): `engine` (both sensors, every frame; the trunk's pass of both sensors proposes).

**Single-sensor and reveal cells:** `engine_camera_only`, `engine_sonar_only`, `engine_sonar_first3` (the camera every
frame, the sonar for frames 0–2), `engine_camera_first3` (the sonar every frame, the camera for frames 0–2).

**Inference-time ablations:**

| cell | change |
|---|---|
| `engine_current` | memory: the current step's likelihood and proposal evidence only (the trunk's state still carries memory, and the fault detector keeps its one-frame buffer) |
| `engine_no_imagination` | no learned heads, closure or library proposals |
| `engine_persistent` | no regeneration after the commit |
| `engine_belief_state` | raw observations discarded after each step |
| `engine_arbitration_off` | reliability 1 everywhere |

**Robustness cells:** conflicting inputs (`engine_partner_sonar`, `engine_partner_camera`: the same scene's other
shape, with the same trajectory and draws), degraded inputs (`engine_optical_high`, `engine_acoustic_degraded`), and
test-range faults with arbitration learned, off and trivial (`engine_faults`, `engine_faults_off`,
`engine_faults_trivial`).

**Revision tests (R6):** the engine sees frames 0–5, then its support is replaced after frame 5 and it continues in
belief-state mode on frames 6–11. After the injection the trunk reads frames 6–11 only.
- `engine_injected_wrong`: the injected support is the one the engine formed on the partner sequence's frames 0–5
- `engine_injected_right`: its own (the agreeing counterfactual)
- **R6 = wrong − right.** Both cells run the same pipeline, so the difference is the cost of the wrong belief.
- `engine_injected_wrong_worst`, `engine_injected_right_worst` (secondaries): the same, with fresh proposals inheriting
  the worst held term
- the lineage trace after each of frames 6–11, per cell
- references (secondaries): `engine_batch_post` (frames 6–11 in one step, from scratch) and `engine_sequential_post`
  (frames 6–11 step by step, from scratch)
- compute is reported, not equalized: hypothesis evaluations per sequence for each cell

**Active perception:** one ping per frame, from a pose chosen before it arrives; the trunk reads the camera only, so
no policy gets better proposals.
- policies: `eig`, `south`, `round_robin`, `random` (`ACTIVE_SEED_9_INT`), and PRIVILEGED `oracle_PRIVILEGED` (a
  one-step lookahead on the true box Brier; a bound, never an input)
- two protocols: `active_*` (the camera sees every frame, as designed) and `active_first3_*` (the camera sees frames
  0–2 only, then the pings carry the sequence)

**Imagination:** forecasts of frames 9–11 from the joint run after frame 8, against positions frozen at frame 8
(persistence) and the camera's last frame.

**Cross-modal prediction:** the camera-only belief's predictive of the sonar bins, matched against the same-scene
partner's camera-only belief.

**Baselines,** frozen, on the same scenes:
- FusionNet (9.1, three seeds)
- 9.1's pooled late fusion of the frozen 7.7E and 8.4 arbiters, and the two arbiters alone
- SharedLatentNet (9.2, three seeds)
- the trunk alone (the three final seeds), and the four sweep arms as secondaries

## Scenes, conditions, regions

- **Scenes:** Stage 9.1's test scenes (`experiments/stage_9_1.py` `scene_data`) on the fresh `TEST_SEED_9_INT` and
  `TEST_SHAPES_SEED_9_INT`: eight families × 2 shapes × 12 frames, every optical and acoustic condition, south pose;
  plus the sonar at west and northeast, and the nominal sequence with injected faults (`TEST_FAULT_SEED_9_INT`).
- **Conditions:** optical clean, low and high × acoustic clean, standard and degraded. The nominal pair is optical low,
  acoustic standard.
- **Metamers:** a fresh set on `METAMER_SEED_9_INT` and `METAMER_SHAPES_SEED_9_INT`, 64 pairs per kind (camera, sonar,
  doubly ambiguous), built by Stage 9.2's two-way rules. Each pair is committed with one sensor over all frames, then
  the other sensor's frames arrive one per step: camera pairs camera first, sonar pairs sonar first, double pairs both
  ways.
- **Regions** (evaluator-only, for scoring only): Stage 9.2's regions (`regions_with_classes`): the box (the 7.7A
  dilated object box), `camera_not_yet`, `camera_unseen_now`, prior only and the Stage 8.5 bins.

## Metrics and statistics

- **Brier:** plain Brier, ratio of sums over sequences and scenes.
- **R1–R3:** pair-level. Per pair, revised − committed squared error summed over both members and the pixels where the
  members differ, divided by twice the difference-pixel count; double pairs over both directions. A pair bootstrap.
- **R4:** within each camera or sonar pair, 1 if the largest revise-phase surprise is larger for the member the
  committed belief disfavours (the larger committed error on the difference pixels), 0.5 for a tie, else 0. The share
  over pairs, null 0.5, a pair bootstrap. Pairs with tied committed errors are left out.
  - **The surprise is the unweighted one** (every reliability 1), so the arbitration's discount of a revealing
    observation cannot hide the discrepancy. The reliability-weighted surprise is a secondary.
  - The pooled AUROC and the share per kind are secondaries: the surprises of the two kinds are in different units.
- **R5, R6:** scene bootstrap.
- **Intervals:** 2,000 replicates, 95% percentile, `BOOTSTRAP_SEED_9_INT`.
- **Verdicts:**
  - **Directional labels:** an interval wholly below the null gives the negative label and wholly above the positive
    label, when the estimate is at least the primary's effect floor from the null. The floors are 0.002 for R1–R3, R5
    and R6 (per-pixel Brier) and 0.05 for R4 (the within-pair share).
  - **Small effects:** an interval that excludes the null with a smaller estimate is "a difference smaller than the
    effect floor".
  - **No difference:** otherwise, "no difference detected at this precision".
  - **Undefined:** an undefined estimate or interval, or fewer than 99% of the bootstrap replicates defined.
  - **Not interpretable:** R1–R4, unless K1 (the target sensor bit-identical on every pair) holds for their kinds. R4
    needs both camera and sonar.

## Contrasts and verdicts

**Primaries** (the integrated engine with the engine trunk, at the nominal pair, two-sided, each judged alone):

| rule | contrast | where | negative means | positive means |
|---|---|---|---|---|
| R1 | camera wrong: revised − camera-committed, after the sonar arrives (camera metamers) | difference pixels, both members | revision lowers the error | revision raises it |
| R2 | sonar wrong: revised − sonar-committed, after the camera arrives (sonar metamers) | difference pixels, both members | revision lowers the error | revision raises it |
| R3 | doubly ambiguous: revised − committed | difference pixels, both members, both directions | revision lowers the error | harm |
| R4 | detection: share of pairs where the unweighted surprise is larger for the disfavoured member (null 0.5) | one trial per pair | the surprise favours the favoured member | it flags the disfavoured member |
| R5 | acoustic retention: `engine_sonar_first3` − `engine_camera_only`, last frame | `camera_unseen_now` | three early pings lower the last-frame error | they raise it |
| R6 | recovery cost: `engine_injected_wrong` − `engine_injected_right`, last frame | box | the injected wrong belief ends better than the right one | the wrong belief costs |

**Wording** (frozen):
- Every claim names its contrast, region, condition pair and system.
- R1–R3 are pair-level: both members, the error summed over the pixels where they differ.
- Oracle gaps are upper bounds, never identifiability.
- Revision versus re-reconstruction is reported from the mechanism, never assumed from an error contrast: the lineage
  trace after an injection (R6) or a metamer commit (R1–R3).
- **Reading R6's sign** (fixed before any test data; the re-review's note 2a). R6 is never read as "a wrong belief
  helps".
  - A negative R6 is read with the lineage trace. Suppose the injected wrong support loses its mass at the first step
    after the injection, while the injected right support keeps mass. Then the reading is that the engine discards a
    contradicted belief at once, and that keeping an agreeing belief cost more than rebuilding would have.
  - Under the declared best-term rule, fresh single-frame proposals enter level with the best held hypothesis. So both
    injected cells can also end worse than batch inference from scratch. The `*_against_batch` and worst-rule
    secondaries report this.

**Secondaries** (no multiplicity correction):
- **reconstruction:** every cell's box Brier, all frames and last frame; regions `camera_not_yet`, `camera_unseen_now`
  and prior only for the engine and the main baselines; the engine against each baseline and against its own
  single-sensor cells
- **retention:** acoustic (`sonar_first3` − `camera_only` on `camera_unseen_now`, last frame) and optical
  (`camera_first3` − `sonar_only` on the box, last frame) for the engine, SharedLatentNet, the trunk and every arm
- **the ablations and the robustness cells,** each against the engine; arbitration learned − off and learned − trivial
- **revision tests:**
  - injected wrong − batch, injected right − batch, injected wrong − sequential, sequential − batch
  - under the worst-term rule: wrong − right, and each cell against its best-term twin
  - evaluations per sequence, and the lineage trace per injection cell and frame
  - locality: the share of each metamer member's belief change that falls on the difference pixels
- **the revision mechanism on metamers:** after the last reveal step, the mass on the committed hypotheses and their
  edits, and whether the top hypothesis is one of them; over every run and over the disfavoured member's runs
- **detection with the reliability-weighted surprise** (R4's design, weighted)
- **double-metamer calibration:** the level of p on the difference pixels against the pair-level optimum of 0.5, and
  whether both completions keep non-negligible mass
- **hypothesis coverage and coherence;** fault detection (learned and trivial AUROC, in-distribution share);
  cross-modal prediction (matched − partner log score); forecasts per horizon against persistence; active perception
  per protocol (eig − south, round robin, random and the PRIVILEGED oracle, all frames and last frame); results by
  family (unfamiliar objects); compute (CPU seconds and evaluations per cell)

## Power pilot

Run on the pilot smoke seeds (the `pilot_*` entries of `EVAL_SMOKE_SEEDS_9_INT`): 6 scenes and 8 metamer pairs per
kind, with nothing else heavy running on the Mac.
- **Candidates:** 12, 18, 24, 32 and 48 scenes, with a 120-minute cap for the test run.
- **Projection:** the pilot's context seconds + n × its seconds per scene + its metamer seconds × (64 / 8) must be
  within the cap.
- **Precision rule,** for R5 and R6 (R1–R4 are fixed by the 64 pairs per kind): pilot half-width × √(6 / n) ≤ max(0.25
  |estimate|, floor), with floors of 0.002.
- **Choice:** the smallest candidate within the cap at which both meet the rule; else the largest within the cap; if
  none is, the smallest, flagged in `pilot.json`.

**The pilot as run** (`results/stage_9_integrated/pilot_20261208/pilot.json`): 6 scenes and 8 metamer pairs per kind
on the pilot seeds, with the Mac otherwise idle. It took 1,012 s and ran the final code; nothing in the analysis code
changed after it.
- **Timing:** 151 s per scene, 102 s for the metamers and 4 s of context.
- **Projected test minutes:** 12 scenes 43.9, 18 59.0, 24 74.1, 32 94.2, and 48 134.5 (over the cap).
- **Precision rule:**
  - R6 meets it at every candidate: a projected half-width of 1.5 × 10⁻⁴ at 32 scenes, against its floor of 0.002.
  - R5 meets it at none: 0.013 at 32 scenes, against max(0.25 × 0.036, 0.002) = 0.009.
- **Choice: 32 scenes,** the largest candidate within the cap. The precision rule was not met, for R5.
- **What this means for R5:** its test interval should be about ±0.013 wide. An effect of the pilot's size would be
  detected; one of half that size might not be.
- **R5's region:** five of the six pilot scenes, and half of the pilot sequences, have box pixels the camera does not
  see at the last frame. So R5 is defined, but it rests on about half the sequences.
- **Pilot estimates** (pilot seeds, not evidence; recorded for comparison, never used to tune):
  - R1 −0.279, R2 −0.360 and R3 −0.013
  - R4 0.44 on 16 pairs (camera 0.50, sonar 0.38)
  - R5 −0.036
  - R6 3.4 × 10⁻⁴
  - No analysis was changed after these were seen. R4's statistic in particular stays as designed.
- **Development checks on the pilot** (sanity checks, not rules), all of which held:
  - R5's region has pixels in most scenes
  - R6's four injected cells differ
  - the policies separate under the sonar-led active protocol
  - the engine's error is not zero
- **The pilot's `--verify`** passed on the final code (`pilot_verify.log`). It checked the artifacts, the settings and
  code, the inputs (the protected files included), the rebuilt summary, the metamer pair set and the first pair of
  each kind re-run, and one replayed scene (engine and records bit for bit, networks within 10⁻⁶).

## Integrity

- **Seeds:** fresh, scanned in both directions; the strict identifier scan skips the protected snapshot and the
  chained `.earlier*` logs by design; no earlier stage's seed literal in any file of this campaign (earlier seeds are
  imported by name).
- **Leakage (unit tests, with positive controls):** the engine's signatures accept public bundles only; the commit
  phase is identical on both members of camera and sonar metamers; single-sensor runs are identical when the other
  sensor's data change; a leaky observation wrapper is caught; the PRIVILEGED oracle is shown to read the truth.
- **Runs:** one test run, then `--verify`, which checks:
  - the artifacts' hashes
  - the run's settings against freshly built ones, and the test run's against the frozen protocol. That re-checks
    every pinned hash: the code (the training script included), the calibration, the checkpoints, the protected
    manifest, the training protocol and the pilot record.
  - the inputs: the calibration must record the current engine code's hashes
  - the summary, rebuilt from the raw sums
  - a replay of one scene: the engine arrays and the scene's records bit for bit (process times excepted), the network
    arrays within a relative difference of 10⁻⁶
  - the metamer pair set, regenerated (SHA-256 digest), and the first pair of each kind, re-run through the engine bit
    for bit
- **Not replayed:** scenes beyond the first and metamer pairs beyond the first of each kind. Their inputs are generated
  from pinned seeds by pinned code.
- **Protected files:** every Stage 7–9.2 file (`research/stage_9/protected_sha256_before_stage_9_integrated.json`).

## Deviations from the roadmap design

Each was adopted before any test data existed. Most were adopted on development smoke data (smoke seeds only) or on
validation episodes. ROADMAP records them under the integrated section, dated, without rewriting the approved rows.

**The model**
- **Sonar likelihood: an intensity-bin table, not reader classes.** The roadmap fitted P(EvidenceReader class |
  region).
  - **Why:** the reader labels a pixel by the nearest detection along its line of sight, so one false detection makes
    the rest of the ray "behind". Per-pixel class likelihoods counted that one event dozens of times, and on smoke pairs
    wrong shapes beat the truth by up to 2,000 nats. The raw intensity also carries the shadow, which the detection
    threshold discards.
  - **Now:** P(bin of the public max channel | region, range band), one table per pose, fitted on training episodes
    only.
- **Arbitration: a power likelihood, not the robust mixture (1 − ε)·L + ε·L_null.** A frame's log-likelihood terms are
  multiplied by its reliability r = 1 − P(fault).
  - **Why:** frame log-likelihoods run to hundreds or thousands of nats, so on the log scale the mixture behaves as
    max(log L, log ε + log L_null), an all-or-nothing switch. The power weight degrades a frame smoothly.
- **Regeneration at every step,** not when the best hypothesis's surprise passes a validation threshold or the
  effective sample size collapses.
  - **Why:** no threshold to calibrate, and the support is a function of all evidence so far at every step. The cost
    is compute, which is reported.
- **Active perception: a pairwise Bhattacharyya lower bound on the mutual information,** not the exact mutual
  information between the hypothesis and the predicted reader classes.
  - **Why:** the reader classes were replaced by bins, and the exact mutual information over a ping's joint bins is
    intractable. The bound needs only per-pixel bin distributions.
- **Fixed, not calibrated:** the tie band (10⁻⁹ nats) and `keep_nats` (25). The roadmap listed the tie band and a
  regeneration threshold among the calibration artifacts; there is no regeneration threshold.
- **Pruning: a likelihood tie rule.** A first version kept tied hypotheses only within the cap, so a cap could drop one
  member of an exact tie. Ties with a kept hypothesis are now exempt from the cap, up to `tie_cap`.
- **Belief-state mode reads each observation once.** A first version counted the last frozen step again when the
  belief was read between steps (`frozen_through` now prevents it). This affected R6's injected cells and the
  `engine_belief_state` ablation; a unit test covers it.
- **Imagination reads only frames that arrived.** A first version read the presence flags of frames that had not yet
  arrived. This affected the camera-first-3 cells; a unit test covers it.

**The tests**
- **R4 is a within-pair share** (null 0.5), not the pooled detection AUROC.
  - **Why:** the two kinds' surprises are in different units (tempered sonar nats for camera pairs, tempered camera
    nats for sonar pairs), and a pooled AUROC compares surprises across pairs. The within-pair share compares the two
    members of one pair. The pooled AUROC and the share per kind are secondaries.
- **R1–R4 use a pair bootstrap.** The roadmap gave scene-bootstrap intervals for all six; metamer pairs are not tied to
  scenes.
- **R5's region is `camera_unseen_now`:** 9.2 reported its reveals on the box and on `camera_unseen_now`, and only the
  latter isolates what the camera cannot see at the last frame.
- **R6 compares the injected wrong belief with the injected right one,** not with batch inference from scratch (the
  review's finding 2).
  - **Why:** in belief-state mode a fresh proposal inherits the best held term, so the injected support loses most of
    its mass at the first step after the injection, wrong or right. Wrong − batch therefore mixes the cost of the wrong
    belief with the cost of the belief-state pipeline. Both injected cells run the same pipeline.
  - **Kept as secondaries:** batch and sequential from scratch. The worst-term cells and the lineage trace show how
    much of the held belief survives.
- **R4 reads the unweighted surprise** (the review's finding 5). In the review's checks the learned arbitration
  discounted fault-free revealing pings by 13–54%, and the temperatures were calibrated with arbitration off.
- **Verdicts need an effect floor, 99% defined bootstrap replicates and, for R1–R4, K1** (the review's findings 9 and
  12, and an effect floor for every primary). All three were adopted before the pilot.
- **Revision against batch: compute is reported, not equalized.** The roadmap asked for equal numbers of hypothesis
  evaluations. The injected and batch cells differ by construction (batch scores frames 6–11 in one step), so the
  evaluations per sequence of every R6 cell are reported, and sequential-from-scratch brackets the injected cell.
- **The injection protocol:** the wrong belief is the engine's own support on the same-scene partner's frames 0–5,
  committed with that evidence as an inherited term, after the true frames 0–5.
- **A second active protocol,** `active_first3_*`: the camera sees frames 0–2 only. On the smoke scene the camera alone
  left no error for any pose choice to remove, so the designed protocol could not separate the policies.
- **Calibration by sensor.** On the smoke calibration, the joint search left the sonar temperature unidentified,
  because the camera dominated. Each temperature is now chosen on its own sensor's runs, and the structural prior last,
  on joint runs. The edge rule was fixed on the smoke calibrations, before the full one.
- **The power pilot projects the test run's time** from the pilot's own phases, rather than reserving fixed minutes.
- **The trunk runs on the CPU in the evaluation,** one batch per sequence, so the engine's outputs replay bit for bit.
  The baselines' networks run on MPS and replay within a relative difference of 10⁻⁶.

**Training**
- **TF32 and cuDNN autotuning were on** for speed. 9.2 had them off.
- **The training verify's tolerance was copied from 9.2** without being re-derived for this campaign's head-score term,
  which is discontinuous in the arithmetic. The verify fails its last check (see "Training").
- **The engine's trunk** is the final seed with the lowest recorded validation objective. The roadmap did not say how
  the engine's trunk is chosen among the three final seeds.
- **The hires arm has fewer parameters than the original** (0.43 M against 0.61 M): a 16 × 16 state drops one
  downsampling level. The arm tests latent resolution, not capacity.
- **One final seed selected its first epoch:** the validation objective was then lowest at epoch 1, the selection
  rule as frozen.
- **The training arrays were read from the Stage 9.2 Modal volume,** checked against 9.1's stored digests in every call.

## Independent code review

A separately briefed agent reviewed the code at pinned hashes and ran its own checks on smoke and unit-test seeds only.
It reported 13 findings, and all were adopted before the pilot.

| # | finding | adopted as |
|---|---|---|
| 1 (blocking) | Belief-state and injected beliefs proposed from raw frozen frames. The injected cells read frames 0–5 through a trunk pass that never saw them, so their valid pixels became fabricated "free" evidence. | Proposals read only the observations that count (`proposal_keys`). Camera evidence is asserted to come through a pass that saw the frame. Three unit tests fail on the unfixed engine. |
| 2 (blocking for R6) | Wrong − batch cannot attribute a cost to the wrong belief. | R6 = wrong − right. The worst-term cells and the lineage trace are secondaries. |
| 3 (important) | `--verify` checked less than the settings pin. | Verify rebuilds the settings, re-checks the replayed scene's records and re-runs the first pair of each metamer kind. The training script joins the pinned code, and the calibration pins the engine code. |
| 4 (important; a limitation) | Both temperatures of the full calibration ended on the extended grid's ceiling, with the sonar score still improving. | Disclosed below. The edge rule is kept. |
| 5 | The arbitration discounts revealing pings, and R4's surprise was the weighted one. | R4 reads the unweighted surprise; the weighted one is a secondary. |
| 6 | The camera cross-consistency feature is 0 outside `full` mode. | Disclosed below. |
| 7 | Validation metamers were listed but never used. | Removed from the calibration counts. The seed stays declared, unused. |
| 8 | The tie rule's scope (within `keep_nats`) was not declared. | Declared below. |
| 9 | Verdicts required no minimum share of defined bootstrap replicates. | They require 99%. |
| 10 | Coverage was renormalized over the top 64 hypotheses. | Coverage is over the whole support. |
| 11 | Forecast and persistence were scored on different pixel sets. | They share one pixel set. |
| 12 | K1 did not gate R1–R4. | It does. |
| 13 | The `convex_fill` docstring was wrong. | Corrected. |

**Test gaps the review named:**
- **Now covered by tests:** proposals ignoring frozen frames, trunk passes, verify's failure modes, and R5/R6 wiring.
- **Still without a unit test:**
  - fault injection (`inject_faults`)
  - the active run's use of the chosen pose's table and engine
  - the arbitration's false-alarm rate on fault-free data

**The reviewer's check of the fixes** (the same reviewer, read-only, on unit-test seeds): findings 1–3 are adopted, and
no new blocking issue was found.
- **Finding 1 holds on the real pipeline.** After an injection, the raw observations of frames 0–4 were garbled. With
  learned arbitration, every map and lineage trace stayed bit-identical. With arbitration off, frames 0–5 could be
  garbled without effect.
  - Garbling frame 5 with learned arbitration changes the outputs. It acts through the fault detector's one-frame
    buffer, which is now declared below.
- **The fork-based injected cells** equal cells streamed from scratch, bit for bit.
- **Adopted from its notes:**
  - the `engine_current` row of the ablation table
  - the reading of R6's sign (Wording)
  - the note on R4's support (below)
  - a diff of the runner against the calibration's copy at the freeze
  - R6's deviation from the roadmap (Deviations)
- **Its suggested end-to-end `--verify`** of a smoke run made with the fixed code: smoke evaluation d
  (`smoke_eval_20261208_d`). It passed (`smoke_d_verify.log`): the artifacts, the settings and code, the inputs, the
  summary rebuilt, the metamer pair set and the first pair of each kind re-run, and the replayed scene (engine and
  records bit for bit, networks within 10⁻⁶). The runner's wording rule then gained the reading of R6's sign. That
  changes a settings string only, so the pilot's `--verify` re-runs every check on the final code.

## Pre-freeze changes and disclosures (smoke, pilot and validation seeds only)

**Development runs** (smoke seeds only; their verdicts on one scene are not evidence):
- **Smoke evaluations a, b and c** exposed two design gaps:
  - the camera-led active protocol left no error to remove, so the sonar-led protocol was added
  - the joint-only temperature search left the sonar temperature unidentified, so the searches became per sensor
- **Also fixed on smoke data:** the grid edge rule, the forecast reading only frames that arrived, the pilot's time
  projection, and `--verify` regenerating the metamer set and replaying the networks within a tolerance.
- **After the review's fixes, a new smoke calibration** (`smoke_calibration_20261208_c`) and smoke evaluation
  exercised the fixed engine. On every one of the 36 camera-only grid points that both smoke calibrations b and c
  evaluated, the two give bit-identical objectives, and their sonar tables are identical. Their choices differ only
  because b predates the three-round edge rule.

**Calibration:**
- **v1 and v2.** `20261208_calibration_v1` was fitted before the review's fixes and records no engine-code hashes.
  `20261208_calibration_v2` is the same fit run with the reviewed engine, and the evaluation uses it.
  - **It reproduces v1 bit for bit:** the sonar tables, every grid point's objective in all three searches, the
    choices (τ_c 2700, τ_s 540, floor 0.005, structural prior 0), the reliability coefficients and the validation
    check (sonar AUROC 0.88 learned against 0.69 trivial; camera 1.0 against 1.0).
  - **The only differences:** the dropped validation-metamer count (finding 7), the two added code pins, and the run
    time (782 s against 1,188 s).
  - **So the review's engine fixes leave full-mode inference unchanged,** as the code implies: in `full` mode the
    proposals read every arrived frame, as before.
- **Edges (the review's finding 4).** Both temperatures ended on the extended grid's ceiling after the three rounds the
  edge rule allows (τ_c 2700, τ_s 540), and the sonar score was still improving there. The structural prior sits at
  its hard zero bound. The calibrated engine discounts each sensor's log-likelihood by these large factors. That is a
  sign that the models' per-pixel independence overcounts evidence.
- **Arbitration off.** The temperatures were fitted with arbitration off. The evaluation's engine runs with learned
  arbitration.
- **Units of the fixed pruning constants.** `keep_nats` (25) and the tie band (10⁻⁹) were fixed in advance in the
  units of the tempered log weights, before the temperatures were known. At the calibrated temperatures, 25 tempered
  nats are about 67,500 untempered camera nats or 13,500 sonar nats.

**Model limitations** (the PRIVILEGED development diagnostics, `dev_diagnostics/`, validation episodes only):
- **The sonar likelihood is misspecified.** The truth is outscored by a wrong hypothesis in most episodes. Returns spread
  in front of the surface and into the acoustic shadow, and an independent-pixel table over hard region codes cannot
  represent that. A beam-pattern forward model would be needed.
  - One bounded fix was tried, with its criterion written before the run: a sixth "lit near the surface" code. It met
    neither criterion and was reverted (`dev_diagnostics/sonar_lit_near_criterion.md`).
- **The camera model assumes pixel independence.**

**Scope and inputs, declared:**
- **The tie rule** (the review's finding 8): a tie is rescued from the `max_hypotheses` cap only among hypotheses
  already within `keep_nats` of the best.
- **The camera cross-consistency feature** (the review's finding 6) is identically 0 in `current` and `belief_state`
  mode and in the injected cells. The reliability model saw that value only at first frames. In those cells the camera
  reliability rests, out of its fitted distribution, on the self-consistency features.
- **The sonar evidence gate.** Evidence construction calls a ping's surface pixels object evidence where the proposing
  trunk pass gives p ≥ 0.25. In the active protocols that pass reads the camera only, so the gate is a camera-only
  occupancy.
- **The validation metamer seed** (`CALIBRATION_METAMER_SEED_9_INT`) stays declared in the frozen training script and
  is unused.
- **The fault detector's one-frame buffer** (the re-review's residual 1a).
  - The arbitration's change features and trivial scores compare each arriving frame or ping with the sensor's previous
    one, read raw.
  - In belief-state mode, and after an injection, that previous observation no longer counts as evidence, but the
    detector still reads it. It keeps a one-frame sensor buffer.
  - The buffer feeds only the reliability weights, never a likelihood or a proposal.
  - After an injection it holds the previous frame of the sequence being observed, not of the injected belief's
    source.
- **R4's unweighted surprise** is computed on the support kept under the arbitration-weighted belief's pruning: one
  belief, scored two ways.
- **The runner's engine plumbing is outside `ENGINE_CODE`.** That plumbing is `observations`, `stream`, `trunk_passes`,
  `trunk_view`, `engine_calibration`, `make_sensors` and `COVERAGE`. The calibration keeps a copy of the runner
  (`runner_at_calibration.py`). At the freeze, the runner was diffed against that copy. The only difference is the
  wording rule's added sentence on reading R6, a settings string. The plumbing is identical.
