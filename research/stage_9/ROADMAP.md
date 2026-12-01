# Stage 9 roadmap: multimodal fusion and cross-modal belief revision

**Status:** Stage 9.1 is complete: the run is verified and its results are in `research/stage_9_1/README.md`. The
final checks across Stages 7–9.1 are deferred. Stages 9.2–9.7 are designs only.
- The overall status is in `research/stage_9/PROGRESS.md`.
- Stage 8 is complete and frozen: `research/stage_8/`, `research/stage_8_1/` … `research/stage_8_5/`.

This roadmap follows the user's Stage 9 outline. The plan was approved on 2026-12-01.

| study | objective | central question |
|---|---|---|
| 9.1 | Multimodal fusion baselines | Does combining sensors outperform either alone? |
| 9.2 | Shared latent world representation | Can both sensors describe the same underlying object? |
| 9.3 | Adaptive sensory arbitration | Can the model determine which evidence to trust? |
| 9.4 | Joint generative imagination | Can it maintain coherent hypotheses consistent with both sensors? |
| 9.5 | Multimodal future prediction | Can one world state predict future camera frames and sonar returns? |
| 9.6 | Cross-modal belief revision | Can one sense correct an incorrect imagination formed by another? |
| 9.7 | Active multimodal perception | Can it decide what additional evidence to acquire? |

## Goal of Stage 9

Establish whether a world model that combines the camera and the sonar infers the latent scene better than either
sensor alone. The gain must come from scene-specific evidence that each sensor supplies and the other lacks, not merely
from pooling two systems' learned priors.

Then demonstrate the original Open-Sea loop across sensors. `research/hypothesis.md` defines that loop as: hypothesis,
prediction, comparison on what is observed, revision. Across sensors it runs as follows:
- a belief formed from one sensor predicts what the other sensor should return
- the mismatch is detected
- the belief is revised, in both directions

Every outcome is two-sided, and benefit and harm are reported separately (`research/experimental_protocol.md`).
Cross-modality is presented as an extension of the original concept, not as part of it.

**Why Stage 8.5 does not settle this.**
- Stage 8.5 showed complementarity by region. The sonar wins where the camera has not yet looked; the camera wins where
  it sees and the sonar does not, and over each whole box.
- Stage 8.5 also showed that both arbiters sit about 0.10 above a PRIVILEGED family oracle where neither sensor has
  seen. That oracle knows the family templates and, for the sonar, the perfect geometry. So its success shows only that
  the gap closes under those assumptions.
- Whether an unfamiliar object's geometry is identifiable from the real observations is open. Several structures may
  give the same sonar returns, and pixels never seen directly may still be constrained by surrounding observations.
  Stage 9 tests this directly. (See the correction logged in `research/stage_8/PROGRESS.md`.)

## Rules for every Stage 9 study

**Inputs**
- **Public only:**
  - camera: `SensorPacket` frames, validity masks and times
  - sonar: `SonarPacket` images, ranges, bearings, times, pose and `tile_fraction`
  - anything computed from these by public code: `sonar_features`, `coverage_map`, `EvidenceReader` and the frozen
    Stage 7–8 systems
- **Never used as inputs:**
  - `LatentEpisode` fields
  - `AcousticTruth`
  - the Stage 8.5 evidence cells, temporal maps and range bands
  - `noise_seed`
- **A leakage test with a positive control.** Perturbing every forbidden field leaves every output bit-identical,
  including forward-model calls inside inference loops. A deliberately leaky variant must fail the test.

**Predicted observations never reuse the scene's noise**
- **Sonar:** a prediction comes from the hypothesis's geometry (`first_hits`) or a clean (expected) render. It never
  comes from a latent carrying the scene's `noise_seed`.
- **Camera:** a prediction estimates object colour and depth from visible pixels, or integrates them out as
  `SimulatorReferenceV2` does with radiance. It never reads them from the latent.

**New evidence against pooled priors**
- **The mismatch ladder:**

  | control | what the second sensor carries | the step from the row above isolates |
  |---|---|---|
  | removed | nothing (the missing encoding) | — |
  | cross-scene mismatch | another scene of the same family and condition | sonar presence and pooled priors |
  | partner mismatch | the same scene's other shape: same trajectory and draws | position evidence |
  | matched | the true sensor | shape evidence |

- **Controlled reveal:** only the last 0, 1, 3, 6 or 12 sonar pings, or camera frames.
  - **Proposed after 9.1, not yet adopted:** last-k reveals scored at the last frame always include the scored
    observation, so they cannot show evidence accumulating. Later protocols should also reveal the first k and score at
    the last frame.
- **Exact metamer pairs** are built by a pre-registered edit that uses latent geometry only. They are scored pair-level,
  on both members. The original and the edited member are reported separately (benefit and harm). Doubly ambiguous
  pairs are the "should not revise" control.
- **Shared-prior double counting:** every pooling rule has a variant that divides out one copy of the shared prior.
  Calibration (ECE) is reported in the prior-only region.

**Integrity** (as in Stage 8)
- **Seeds:**
  - fresh, scanned in both directions
  - a strict identifier scan that skips the chained `.earlier*` logs by design
  - smoke and pilot seeds only before the freeze
  - no earlier stage's seed literal in any Stage 9 file
- **Protected files:** a snapshot of every Stage 7–8 file before 9.1, now including Stage 8's PROGRESS, its ROADMAP and
  the 8.5 README.
- **Runs:**
  - a power pilot, then the frozen protocol
  - one test run, then `--verify`
  - every earlier `--verify` must still pass
- **Review:** an independent code review by a separately briefed agent.
- **Reporting:**
  - PRIVILEGED references labelled
  - negative results kept
  - JSON holds shares, not counts
  - status given as implemented, executed, verified and scientifically supported
- **Compute:**
  - the MacBook Pro M4 Pro only, with no paid compute
  - training on MPS, batched exactly as recorded
  - numpy renders on 8 workers
  - each test run capped at about 2 h
- **Commits:** only when the user asks.

## 9.1 Multimodal fusion baselines: complete (results in `research/stage_9_1/README.md`)

Does combining the sensors beat either alone, and does the gain come from evidence? The frozen protocol will be
`research/stage_9_1/PROTOCOL.md`.

**Part A: the shared kit** (`src/underwater_fusion.py`), accepted pass or fail before any contrast:
- **Components:**
  - joint scenes, with public-input bundles and the missing-sensor encoding
  - mismatch builders: partner and cross-scene
  - reveal masks
  - the metamer constructor
- **The metamer edits:**
  - **camera:** erase the template pixels hidden by the strip in every frame
  - **sonar:** add canvas pixels behind every ray's first hit in every ping, verified with `first_hits`
  - **doubly ambiguous:** add pixels hidden from both sensors
- **Acceptance:**

  | | criterion |
  |---|---|
  | K1 | every metamer pair is bit-identical in its target sensor, in all three of that sensor's conditions |
  | K2 | the other sensor's packets differ for a pre-set share of pairs |
  | K3 | the leakage tests pass, and their positive control fails |
  | K4 | the mismatch and reveal encodings are exact |

**Part B: systems**
- **FusionNet** (primary):
  - the `PerceptionNet` design with 8 input channels: camera RGB and validity mask, plus sonar mean, max, min and
    coverage
  - trained on the Stage 7.7C broad grammar experience, with sensor, ping and frame dropout in exactly the test encoding
  - three seeds
- **Late fusion over the frozen 7.7E and 8.4 arbiters:**
  - naive product
  - product with one prior copy divided out
  - calibrated pooling
  - gating on public evidence
- **References:**
  - the frozen arbiters and bare broad networks
  - PRIVILEGED: an oracle selector, and gating on the 8.5 evaluator cells (bounds, never inputs)

**Part C: primaries** (two-sided; FusionNet at the nominal pair, optical low and acoustic standard)

| rule | contrast | pixels |
|---|---|---|
| U1 | both sensors − camera only | whole box |
| U2 | both sensors − sonar only | whole box |
| U3 | matched − partner-mismatched sonar | pixels the camera has not yet seen |
| U4 | matched − partner-mismatched camera | camera-advantage region |

The secondaries cover:
- the ladder
- validity checks against the frozen single-sensor networks
- external comparisons with the frozen arbiters
- the late-fusion rules
- ECE
- reveal curves
- metamer pairs
- conditions and families

## 9.2–9.7 designs

Each later study gets its own protocol after the one before it.

**9.2 Shared latent world representation**
- **Design:** sensor-specific encoders feed one object latent. Decoders output occupancy and each sensor's features.
- **Tests:**
  - cross-modal prediction: camera only to sonar features, and the reverse
  - whether the camera-only and sonar-only encodings of one object agree, against mismatched pairs
  - on metamers, a single-sensor latent should not separate the pair, but the joint latent should
- **Controls:** the kit's.

**9.3 Adaptive sensory arbitration**
- **Design:** trust learned from public signals only, such as cross-sensor consistency and each sensor's
  self-consistency.
- **Tests,** under condition shifts and injected faults:
  - frozen camera frames
  - ping dropouts
  - bursts of false returns
  - drift in the sonar gain
- **Measures:** fault-detection AUROC and calibration, against the 7.7E and 8.4 arbiters and the 9.1 rules.

**9.4 Joint generative imagination**
- **Hypotheses:** trajectories (library shape × start × velocity), scored by both sensors.
  - **Camera:** library evidence on camera-valid pixels.
  - **Sonar:** geometry-implied reader classes, through a reader-class confusion table fitted on training episodes
    only. The reader's "first" class behaves like background, so its classes are not equated with geometry.
- **Measures:**
  - posterior coverage of the truth, and entropy
  - on metamers, single-sensor posteriors stay split, and the joint posterior resolves the pair where the other sensor
    sees
- **This builds the scoring engine for 9.6.**

**9.5 Multimodal future prediction**
- **Design:** one state forecasts future camera frames (extending the RGB outputs of the 7.4-v2 forecaster), future
  sonar features and occupancy.
- **Comparisons:**
  - the per-sensor forecasters (7.4-v2, 8.3), persistence and the PRIVILEGED roll-forwards
  - cross-modal forecasting: camera history to the next sonar, and the reverse

**9.6 Cross-modal belief revision (the central experiment)**
- **Traps by construction,** every pair scored on both members:
  - **camera wrong:** camera metamers. The camera sees A and B identically, but they differ under the strip, where the
    sonar sees the difference.
  - **sonar wrong (the reverse):** sonar metamers. They differ only in the always-shadowed back, which the camera sees.
- **Controls:**
  - doubly ambiguous pairs, which should not revise
  - B outside the hypothesis library: detection without discovery, as in Stage 7.6
  - the mismatched-sensor ladder: no improvement, and the conflict flagged
- **The loop:**
  1. Take sensor 1's top K trajectory hypotheses, with K pre-registered.
  2. Predict sensor 2's geometry-implied evidence, plus the clean expected return, which also feeds the figures.
  3. Compare with the actual sensor 2 under the calibrated likelihood. The discrepancy score is the detection signal.
  4. Revise.
     - persistent: over the K hypotheses only
     - regenerative: also draws proposals from sensor 2's own library posterior, so the disfavoured member can enter
- **Primaries** (pair-level, on the pixels where the two members differ):

  | rule | measure |
  |---|---|
  | R1 | revised − sensor-1-only Brier on camera-wrong pairs (H4: revision beats commitment) |
  | R2 | the same on sonar-wrong pairs |
  | R3 | the same on doubly ambiguous pairs (harm if positive) |
  | R4 | the detection AUROC of the discrepancy score |

- **Secondary:**
  - confident error before revision (H3)
  - the benefit and harm split
  - dose–response over revealed pings and frames
  - persistent against regenerative
  - conditions
  - the known sensor model against a learned forward model (from 9.2 or 9.5)
- **Figures,** in both directions: the hypothesis, the predicted against the actual return, and the revised belief.

**9.7 Active multimodal perception**
- **Actions:** choose the next sonar pose or heading (the 8.1 `SONAR_POSES`), or wait for the strip to move.
- **Selection:** expected information gain under the 9.4 joint posterior.
- **Comparisons:** random and fixed policies, and a PRIVILEGED oracle, on belief improvement per action within a budget.
- **Earlier code:** the 9×9 information-gain code of Stages 4–6 does not transfer, but its designs and metrics do.

**Order:** 9.1 through 9.7 as listed. 9.6 needs 9.4's joint scoring. The learned forward models of 9.2 and 9.5 add a
secondary variant to 9.6.
