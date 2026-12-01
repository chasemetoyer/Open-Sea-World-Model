# Stage 8 progress log: acoustic perception

This is a living document, excluded from every Stage 8 protected snapshot. Stage 7 (through 7.7E) is complete and
frozen. The Stage 8.1 snapshot hashes every Stage 7 file, its documents included. Stage 7.7F will not be run.

## Status

| Study | Question | Status |
|---|---|---|
| 8.1 | Acoustic environment: a 2D forward-looking sonar on the same latent world | complete: implemented, executed once (all 7 acceptance criteria pass: environment validated), verified |
| 8.2 | Sonar-only perception and reconstruction | complete: implemented, executed once (P1 supported, P2 gap +0.0010, P3 supported), verified |
| 8.3 | Acoustic object memory and temporal prediction | complete: implemented, executed once (M1, M2, F1 supported; F2 gap +0.0019), verified |
| 8.4 | Acoustic generative imagination and unfamiliar-object generalization | complete: implemented, executed once (R1, R5 supported; R2–R4 contradicted), verified |
| 8.5 | Optical versus acoustic perception under matched conditions | complete: implemented, executed once, verified. At the nominal pair: acoustic better where the camera has not yet seen (P1, P4; 6.8% and 8.8% of box pixels); optical better where it sees and the sonar does not (P3; 43.8%) and over the whole box; P2 acoustic better but marginal |
| 9 | Learned multimodal fusion | not started (not before Stage 9) |

## Log

- 2026-11-30, Stage 8 planned (user instruction "Stage 8 — Acoustic Perception and Sonar Modeling"; plan approved).
  - **Design choice by the user:** tall opaque objects. Every object blocks the beam, and its shadow runs to the
    end of the range window.
  - **Literature review** of forward-looking sonar simulation, done before the model was chosen:
    `research/stage_8_1/LITERATURE.md` (36 sources, each tagged by how far it was checked).
  - **An independent design** was proposed by a separate agent. It agreed on the core choices and added:
    - exact first hits
    - incidence from the visible surface only
    - a test that the sonar reads no other latent field
    - positive-control tests
    - float64 throughout, with no BLAS in rendering
- 2026-11-30, Stage 8.1 implemented.
  - **New files:** `src/underwater_sonar.py`, `src/underwater_multimodal.py`, `experiments/stage_8_1.py`,
    `tests/test_stage_8_1.py`, `research/stage_8_1/PROTOCOL.md` (draft) and `research/stage_8/ROADMAP.md`. No
    earlier file was modified.
  - **Tests.** 32 new unit tests; 197/197 tests pass in the repository.
  - **Smoke runs on the smoke seed.**
    - *Run a:* criterion R failed (97.2% against the 99% threshold). Diagnosis: the failing beams hold surfaces at
      several ranges.
    - *Fixes before any freeze:* R was redefined to score only beams that see one well-defined surface, and the
      range part of D now uses pure seafloor against pure shadow. Both are recorded in PROTOCOL.md with their
      reasons.
    - *Run b:* all criteria pass. Timing projects about 20 min for 48 scenes.
- 2026-11-30, independent code review before the freeze (a separate agent, briefed with the code, not the
  conclusions).
  - **Confirmed correct:** physics, leakage, indexing, determinism and seeds. On 24 throwaway-seed scenes every
    criterion passed.
  - **One blocking bug.** `protocol_settings()` held a tuple that becomes a list in JSON, so the frozen run would
    have refused to start and `--verify` would always have failed; smoke runs skip that check. Fixed by normalizing
    through JSON, with a round-trip test added. A fresh smoke run (`smoke_20261130_c`) and a real `--verify` on it
    pass: 252 sonar and 84 optical sequences, plus the examples, regenerate bit for bit.
  - **Wrong or overstated statements, all corrected before the freeze:**
    - the SNR definition (stated before the extra attenuation)
    - the false-return rate (stated before the shadow cut)
    - the scope of S's edge check, widened to match its text
    - criterion A's centroid half: renamed A1 and tightened to 0.01 m; alignment is A2
  - **Three tests that could not fail** were replaced. Details are in PROTOCOL.md, section "Review".
  - **The reviewer's probes used scene seed 4242** (24 scenes), never the validation seed. A1's 0.01 m limit was
    set from that probe's error distribution. **Seed 4242 is burned for any future Stage 8 test use.**
  - **Checks:** 198/198 tests pass, and the seed rescan is clean.
- 2026-11-30, Stage 8.1 protocol frozen at 13:12:38; protected snapshot of 1,819 files at 13:12:40. All of Stage 7
  is included, its documents too.
- 2026-11-30, the single validation run on `VALIDATION_SEED_8_1`: `results/stage_8_1/20261130_acoustic_v1`, 13:12:46
  to 13:32:08, 1,159 s of evaluation.
  - **Verdict: environment validated.** All seven criteria pass on every ping: 48 scenes × 7 families × 2 shapes ×
    12 frames × 3 poses × 3 acoustic conditions.
    - **E:** 504 sequences fully checked.
    - **G:** zero difference between the two first-hit methods.
    - **S:** all 24,192 pings pass.
    - **R:** 477,751 of 477,751 beams within one bin.
    - **A1:** median 0.8 mm; 99th percentile ≤ 3.2 mm.
    - **A2:** 100%.
    - **D:** condition order holds in all 21 cells (smallest gap 0.00045). Shadow contrast falls from near to far in
      every pose.
    - **C:** 100%.
  - **Descriptive** (south pose):
    - the sonar observes 39% of each outline per ping
    - the strip hides 21% of object pixels, of which the sonar observes 11.5%
    - 19% of object pixels are seen by neither modality
  - Results and limitations are in `research/stage_8_1/README.md`.
- 2026-11-30, final checks (`research/stage_8_1/final_checks.log`, via `research/stage_8_1/run_all_verifies.sh`),
  13:32–14:21:
  - **Tests:** 198/198 pass.
  - **Every Stage 7 `--verify` passes with unchanged counts:** 7.1 (525 protected files), 7.2 (792), 7.3 (883),
    7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C
    training, 7.7C (1,589), 7.7D (1,674) and 7.7E (1,723).
  - **The Stage 8.1 `--verify` passes** (`research/stage_8_1/verify.log`). Every check, the digests of 6,048 sonar
    and 2,016 optical sequences, and the example arrays regenerate bit for bit. The summary rebuilds, and the 1,819
    protected files are unchanged.
  - **After writing the logs,** the nine seed scans pass: Stage 7's seven, plus Stage 8's in both directions.
  - **Nothing is committed.**
  - **The Stage 7.7E split-bound script** (`experiments/stage_7_7e_exploratory_split_bound.py`) is now frozen by
    the 8.1 snapshot, so the earlier question about it is closed. Editing it would break the 8.1 verify.
- 2026-11-30, Stage 8.2 started (user: "Yes, start 8.2").
  - **Design** (`research/stage_8_2/PROTOCOL.md`, draft). It follows ROADMAP.md, with three recorded deviations:
    - The privileged reference is perfect-geometry Bayes over first-hit outcomes, not exact Bayes on the image. An
      exact image likelihood is intractable: speckle is correlated across cells and static across pings.
    - The network input is the mean, maximum and minimum of a 4 × 4 sub-point scan conversion, so `PerceptionNet`
      stays unchanged.
    - Training conditions are randomized per episode, so the test conditions lie inside the training support.
  - **Implemented:** `src/underwater_sonar_perception.py`, `experiments/stage_8_2_train.py`,
    `experiments/stage_8_2.py` and `tests/test_stage_8_2.py`. No earlier file was modified.
  - **Tests:** 28 new unit tests; 226/226 tests pass in the repository.
  - **Smoke** (`results/stage_8_2/smoke_20261130_a`, smoke seeds, 1-epoch networks):
    - The pipeline runs end to end, at about 10.5 s per test scene.
    - About 90% of a familiar object's pixels lie in acoustic shadow in every ping.
    - Beam carving was refined before any freeze. A return straddles the pixel boundary at the object's face, so the
      first-detection class held only 0.8% object pixels; a near class was added.
- 2026-11-30, independent code review before any freeze (a separate agent, briefed with the code, not the
  conclusions).
  - **Result:** no blocking bug. It confirmed:
    - no leakage
    - the regions, aggregation, bootstrap, forcing statistic, closure ratio, and the verdict and pilot rules
    - the perfect-geometry reference
    - the training loop against Stage 7.2
    - a byte-for-byte smoke reproduction
  - **All 13 should-fix and minor findings were adopted** (listed in `research/stage_8_2/PROTOCOL.md`, item 3 of the
    pre-freeze changes). The main ones:
    - test-time code moved to `src/underwater_sonar_reference.py`, so the training verify cannot break
    - the earlier-seed scan set completed from every earlier protocol and every seed-like code literal
    - balanced Brier for the cross-population contrasts
    - carving's threshold selected on the networks' criterion (shadow-region Brier)
    - stronger training and test verifies
  - **Checks:** a fresh smoke (`smoke_20261130_b`) and both of its verifies pass, and 229/229 tests pass
    (`research/stage_8_2/tests_before_training.log`).
- 2026-11-30, 16:50:41, protected snapshot of 1,895 earlier files (`protected_sha256_before_stage_8_2.json`). It covers
  all of Stage 7 and Stage 8.1, documents and results included.
- 2026-11-30, 16:50:42, training protocol frozen (`research/stage_8_2/training_protocol.json`, sha256 `93a88cc7…`).
  Training started: `results/stage_8_2/20261130_sonar_perception_v1/training`.

- 2026-11-30, 16:50–17:42, training (`results/stage_8_2/20261130_sonar_perception_v1/training`, 3,081 s on MPS).
  - **Data:** 4,096 training and 512 validation episodes in 251 s.
  - **Beam carving fit:** threshold 0.55; class object rates lit 0.0002, first 0.012, near 0.80, behind 0.206.
  - **Selected validation shadow-region Brier:** frame-only networks 0.0065 (all three seeds); temporal networks
    0.0046–0.0049. These are validation episodes (familiar shapes), not test results.
- 2026-11-30, 17:44–18:08, training verify, power pilots and freeze.
  - **Training verify passes** (`research/stage_8_2/train_verify.log`): the data regenerate, the baselines refit
    exactly, the selection rechecks, the validation replay difference is 0.0, and the 1,895 protected files are
    unchanged.
  - **First power pilot** (`results/stage_8_2/pilot_20261130`; pilot smoke seed, 24 scenes; verified):
    - P1 −0.230, P2 +0.0013, P3 −0.184; the rule recommended 144 scenes.
    - **P3's comparator had degenerated.** Stage 7.2's equal-weight familiar completion placed the square at the far
      end of the shadow wedge (IoU with the network 0.01–0.03). With a thin outline surrounded by lit floor, any
      placement covering the outline loses to an all-shadow one.
    - **Fixed before the freeze**, on the principle that forcing means a familiar template behind the observed
      surface: `surface_completion` covers the most observed pixels first.
    - **Added at the same time:** the template-specific companion S15 (familiar likeness) and the area ratio, both
      descriptive.
    - The definition was committed not to be revisited, and the change is disclosed in PROTOCOL.md.
  - **Second pilot** (`pilot_20261130_b`; same scenes, final code; verified): P1 −0.230, P2 +0.0013, P3 +0.345; the
    rule gives 48 scenes.
  - **Checks:** 232/232 tests pass (`research/stage_8_2/tests_before_run.log`).
  - **Protocol frozen** at 18:08:11 (`research/stage_8_2/protocol.json`, sha256 `42cb3fed…`).
  - **The single test run started** on `TEST_SEED_8_2` (48 scenes).
- 2026-11-30, 18:08–18:18, the single test run on `TEST_SEED_8_2`: `results/stage_8_2/20261130_sonar_perception_v1`, 48
  scenes, 559 s. Results, south pose, standard condition, shadow region:
  - **P1, supported:** frame-only network − carving, −0.229 [−0.254, −0.205].
  - **P2:** temporal network − perfect-geometry reference, +0.0010 [+0.0004, +0.0020]. The network closes 99.6% of the
    gap from carving.
  - **P3, supported:** forcing statistic +0.350 [+0.341, +0.359], with familiar likeness +0.440 [+0.434, +0.447].
  - **Secondary:**
    - S1 memory: −0.0036
    - S6 temporal − carving on unfamiliar shapes: +0.078 (learning hurts there)
    - S9, S10 conditions: about 0
    - S11 pose transfer: +0.144 (fails)
  - **Descriptive:**
    - 89% of a familiar object's pixels lie in acoustic shadow
    - the shadow area ratio is 2.35 on unfamiliar shapes
  - **Verify passes** (`research/stage_8_2/verify.log`): 28 artifacts; the summary rebuilds; all 48 scenes'
    data regenerate; 3 scenes replay with 0.0 difference; the 1,895 protected files are unchanged.
  - The results and limitations are in `research/stage_8_2/README.md`.

- 2026-11-30, 18:21–19:20, final checks (`research/stage_8_2/final_checks.log`, via
  `research/stage_8_2/run_all_verifies.sh`):
  - **Tests:** 232/232 pass.
  - **Every Stage 7 `--verify` passes with unchanged counts:** 7.1 (525 protected files), 7.2 (792), 7.3 (883),
    7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C
    training, 7.7C (1,589), 7.7D (1,674) and 7.7E (1,723).
  - **The Stage 8.1 `--verify` passes:** 6,048 sonar and 2,016 optical sequences regenerate bit for bit, and the 1,819
    protected files are unchanged.
  - **Both Stage 8.2 verifies pass** (training and test): 0.0 replay differences, and the 1,895 protected files are
    unchanged.
  - **After the documents were written,** every seed scan passes: Stage 7's, Stage 8.1's in both directions, and
    Stage 8.2's three.
  - **Nothing is committed.**
- 2026-11-30, Stage 8.3 started (user: "Yes, start 8.3").
  - **Design** (`research/stage_8_3/PROTOCOL.md`, draft):
    - the Stage 7.7A memory, imported unchanged, fed by a shape-agnostic acoustic evidence reader
    - motion estimated from sonar alone
    - 7.7A pixel categories built on the true acoustic evidence
    - hybrids with the frozen Stage 8.2 networks
    - a temporal sonar forecaster (1–4 pings ahead) against persistence, extrapolation and privileged roll-forward
      references
  - **Feasibility probe on a smoke seed, before the design was settled:**
    - only 0.6–1.5% of object pixels are "seen before", so category 2 is mostly free floor at the shadow edges
    - motion from sonar alone is recovered on 89–99% of steps
    - 8.2's carving holds only 62% of the observed surface; the added echo class (detected beyond the near band)
      raises this to 95%
  - **Implemented:** `src/underwater_sonar_memory.py` (no seed literal), `experiments/stage_8_3_train.py` (all 8.3
    seeds), `experiments/stage_8_3.py` and `tests/test_stage_8_3.py` (21 tests). No earlier file was modified.
  - **Smoke** (`results/stage_8_3/smoke_20261130_b`, smoke seeds): training, evaluation and both verifies pass.
    - *Change before any freeze:* memory contrasts switched to hybrids. A pure memory's fallback (0.5) scored 0.25
      on category-2 pixels it had never covered.
- 2026-11-30, independent code review of Stage 8.3 (a separate agent, briefed with the code, not the conclusions).
  - **Result:** no blocking bug. It independently recomputed M1, M2, F1, D1 and D3 from the raw sums, and they match.
  - **All findings were adopted** (listed in `research/stage_8_3/PROTOCOL.md`, item 3 of the pre-freeze changes). The
    two that mattered:
    - pixel counts in JSON became shares, so no count can collide with an earlier seed literal
    - pilot and test runs require exactly the three frozen forecasters and a finished training run
  - **Also:** MPS is required for pilot and test runs; the scene count is tied to the pilot's hash; the protocol text
    was corrected.
  - **Checks:** a fresh smoke (`smoke_20261130_c`) and both of its verifies pass, and 253/253 tests pass.
- 2026-11-30, 20:29:17, Stage 8.3 protected snapshot of 2,051 earlier files (all of Stage 7, 8.1 and 8.2), and the
  training protocol frozen (`research/stage_8_3/training_protocol.json`, sha256 `746b00af…`). Training started:
  `results/stage_8_3/20261130_acoustic_memory_v1/training`.

- 2026-11-30, 20:29–20:58, Stage 8.3 training (`results/stage_8_3/20261130_acoustic_memory_v1/training`, 1,748 s on
  MPS).
  - **Data:** the regenerated episodes are identical to the Stage 8.2 training and validation episodes, checked by
    digest.
  - **Evidence reader** (class object rates): lit 0.0002, first 0.012, near 0.80, echo 0.576. Echo is above the
    detection level 0.5, so side faces take part in motion estimation.
  - **Memory smoothing:** alpha 0.03.
  - **Forecasters:** selected validation future Brier 0.0048–0.0051. These are validation episodes, not test results.
- 2026-11-30, 20:59–21:10, Stage 8.3 training verify, power pilot and freeze.
  - **Training verify passes** (`research/stage_8_3/train_verify.log`): the data are identical to the Stage 8.2
    episodes, the reader and alpha refit exactly, the selection rechecks, the replay difference is 0.0, and the 2,051
    protected files are unchanged.
  - **Power pilot** (`results/stage_8_3/pilot_20261130`; pilot smoke seed, 24 scenes; verified before the scene count
    was set): M1 −0.088, M2 −0.0092, F1 −0.025. The rule gives 48 scenes. No measure was changed after the pilot.
  - **Checks:** 253/253 tests pass (`research/stage_8_3/tests_before_run.log`).
  - **Protocol frozen** at 21:10:00 (`research/stage_8_3/protocol.json`, sha256 `6d78a18e…`). It pins `pilot.json`
    and its recommendation.
  - **The single test run started** on `TEST_SEED_8_3` (48 scenes).
- 2026-11-30, 21:10–21:15, the single Stage 8.3 test run on `TEST_SEED_8_3`:
  `results/stage_8_3/20261130_acoustic_memory_v1`, 48 scenes, 267 s.
  - **M1, supported:** hybrid − network on seen-before pixels of shape-unfamiliar objects, −0.110 [−0.131, −0.091].
  - **M2, supported:** −0.011 [−0.014, −0.009] over all hidden pixels near them.
  - **F1, supported:** forecaster − persistence, −0.028 [−0.031, −0.025].
  - **F2:** +0.0019 above the privileged roll-forward.
  - **Secondary:**
    - perception cost 0.32, motion cost 0.003
    - memory hurts on familiar shapes (+0.050)
    - the diagonal-motion expectation is not supported (D1–D4 intervals contain 0)
  - **Descriptive:**
    - 12 pings add about two percentage points of each object to one ping's view
    - motion is recovered on 84–99% of steps
  - **Verify passes** (`research/stage_8_3/verify.log`): 23 artifacts; the summary rebuilds; all 48 scenes' data
    regenerate; 3 scenes replay with 0.0 difference; the 2,051 protected files are unchanged.
  - The results and limitations are in `research/stage_8_3/README.md`.

- 2026-11-30, 21:16–22:20, final checks (`research/stage_8_3/final_checks.log`, via
  `research/stage_8_3/run_all_verifies.sh`):
  - **Tests:** 253/253 pass.
  - **Every Stage 7 `--verify` passes with unchanged counts:** 7.1 (525 protected files), 7.2 (792), 7.3 (883),
    7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C
    training, 7.7C (1,589), 7.7D (1,674) and 7.7E (1,723).
  - **The Stage 8.1 `--verify` passes:** 6,048 sonar and 2,016 optical sequences regenerate bit for bit, and the 1,819
    protected files are unchanged.
  - **Both Stage 8.2 verifies pass** (training and test): the replay differences are 0.0, the verdicts are the same (P1
    and P3 supported, P2 descriptive), and the 1,895 protected files are unchanged.
  - **Both Stage 8.3 verifies pass** (training and test):
    - the training data are again identical to the Stage 8.2 episodes
    - the reader and alpha refit exactly
    - the replay differences are 0.0
    - the verdicts are the same (M1, M2 and F1 supported; F2 descriptive)
    - the 2,051 protected files are unchanged
  - **Apart from the 21 new tests,** the exit codes and the key counts that the log extracts are identical to the
    Stage 8.2 final checks (compared with timings removed).
  - **After the documents were written,** every seed scan passes (16 tests): Stage 7's, Stage 8.1's in both
    directions, Stage 8.2's three and Stage 8.3's three.
  - **Nothing is committed.**
- 2026-11-30, Stage 8.4 started (user: "Yes, start 8.4").
  - **Design:** the Stage 7.7B-E imagination machinery on acoustic evidence. Its sources:
    - memory + the familiar Stage 8.2 network
    - memory + a broad sonar network trained on the 4,096-shape Stage 7.7C grammar library
    - smoothness
    - Bayesian library inference

    Combined by Stage 7.7D verification and Stage 7.7E novelty arbitration, against PRIVILEGED perfect-evidence and
    family-oracle references. Eight test families: the seven Stage 7.6 families plus held-out compositions. Scored in
    the true acoustic shadow.
  - **Feasibility probe on smoke seeds,** before the design was settled
    (`experiments/stage_8_4_feasibility.py`, `results/stage_8_4/feasibility_20261130/feasibility.json`):
    - the Stage 7.7C placement rule holds on sonar evidence except at 20 px: all scale_20 frames search every placement,
      because the beam spreads the front to 23 px
    - the priors answer 91-97% of the true shadow; the 7.7C identity holds in every sequence
    - the library beats smoothness pooled over the six shifted families, but loses on the shape-unfamiliar families
      and the compositions
    - every prior is far worse than the familiar network on familiar shapes
    - novelty separates familiar from unfamiliar shapes except scale_20 (about 0)
    - the library chose the lower edge of the 7.7C temperature grid, library_familiar the upper edge
  - **Decisions from the probe** (recorded in `research/stage_8_4/PROTOCOL.md`):
    - the placement rule is kept unchanged
    - the temperature grid is extended at both ends
    - near and convex are dropped
    - the primary pool is the shape-unfamiliar families plus the compositions, with a frozen wording rule
    - the scale_20 weakness is pre-registered with a prediction: the gate will lean toward the familiar network there
  - **Implemented:** `src/underwater_sonar_imagination.py` (no seed literal), `experiments/stage_8_4_train.py` (all 8.4
    seeds; broad networks; calibration), `experiments/stage_8_4.py`, `experiments/stage_8_4_feasibility.py` and
    `tests/test_stage_8_4.py` (22 tests). No earlier file was modified.
  - **Smoke runs** (smoke seeds): `smoke_train_20261130_a` (training and calibration, 42 s) and its verify pass, with a
    calibration refit difference of 0.0. `smoke_20261130_b` (2 scenes, 24 s per scene) and its verify pass, with a
    replay difference of 0.0. `smoke_20261130_a` predates a figure change.
- 2026-11-30, independent code review of Stage 8.4 (a separate agent, briefed with the code and the design, not the
  conclusions).
  - **Result:** no blocking bug. It recomputed I1–I5, the removed shares, the arbitration gap and the best-source choice
    from the smoke raw sums, and they match the summary exactly. It confirmed no leakage and faithfulness to the Stage
    7.7C–E rules.
  - **All findings were adopted** (listed in `research/stage_8_4/PROTOCOL.md`, item 3 of the pre-freeze changes). The
    ones that mattered:
    - the training protocol pins the Stage 8.4 training code, so the calibration cannot change after that freeze
    - the summary holds no raw squared-error sum (a sum could have matched an earlier seed literal by chance)
    - the raw metrics are written last, so an interrupted run can restart; restarts are counted in a hashed file
    - the test protocol pins the protected snapshot, the frozen 8.3/8.2/7.7C inputs and the pilot's manifest
  - **Checks after the fixes:** a fresh smoke training (`smoke_train_20261130_c`) and smoke run (`smoke_20261130_c`)
    and all four of their verifies pass, with differences of 0.0; 276/276 tests pass
    (`research/stage_8_4/tests_before_training.log`).
- 2026-11-30, 23:53:45, Stage 8.4 protected snapshot of 2,210 earlier files (all of Stage 7, 8.1, 8.2 and 8.3), and the
  training protocol frozen at 23:53:47 (`research/stage_8_4/training_protocol.json`, sha256 `d3279d13…`; it pins the
  Stage 8.4 training code). Training started: `results/stage_8_4/20261130_imagination_v1/training`.
- 2026-11-30 to 12-01, 23:54–00:36, Stage 8.4 training (`results/stage_8_4/20261130_imagination_v1/training`,
  2,549 s on MPS).
  - **Data:** 4,096 training and 512 validation grammar sonar episodes. The 512 Stage 8.2 familiar validation episodes
    were regenerated and match their stored digests.
  - **Broad networks:** selected at epochs 9, 9 and 8, with validation shadow Brier 0.0381–0.0384 on grammar validation
    shapes. These are validation values, not test results.
  - **Priors** (grammar validation episodes 0–255, answer-mask pixels):

    | prior | temperature | calibrated Brier |
    |---|---|---|
    | library | 1, interior to the extended grid | 0.0458 |
    | smooth | — | 0.0485 |
    | library_familiar | 512, the upper edge, as the protocol anticipated | 0.0646 |
    | library_perfect (PRIV.) | 2 | 0.0423 |
  - **η = 0.03, the lower edge of the Stage 7.7D grid.** Every η > 0 is worse than plain averaging on the selection
    episodes (0.04096 against 0.04085), so verification does not help on sonar validation.
  - **Gates:**
    - the arbiter is the novelty gate (a 0, b 1, ε 1/3, verification off), with validation shadow Brier 0.0337
    - the fixed prior selected the plain average (a = −log 3, ε 1/3, verification off), 0.0408
    - ε chose the upper edge of its grid, as in Stage 7.7E
- 2026-12-01, 00:37–00:57, Stage 8.4 training verify passes (`research/stage_8_4/train_verify.log`):
  - 8 artifacts verified
  - the data regenerate; the familiar validation set equals Stage 8.2's and the experience equals Stage 7.7C's
  - the training code is unchanged
  - the selection rechecks, with a replay difference of 0.0
  - the calibration refits, with a difference of 0.0
  - the 2,210 protected files are unchanged

  The power pilot started (`results/stage_8_4/pilot_20261130`, 24 scenes on the pilot smoke seed).
- 2026-12-01, 00:57–01:12, Stage 8.4 power pilot and freeze.
  - **Power pilot** (`results/stage_8_4/pilot_20261130`; pilot smoke seed, 24 scenes, 24.9 s per scene; verified before
    the scene count was set):

    | contrast | mean |
    |---|---|
    | I1 | −0.135 |
    | I2 | +0.013 |
    | I3 | +0.013 |
    | I4 | +0.015 |
    | I5 | −0.012 |

    I4 (compositions) needs 192 scenes for the precision rule; the others need 48. The rule gives 192 test scenes.
    No measure was changed after the pilot.
  - **Checks:** 276/276 tests pass (`research/stage_8_4/tests_before_run.log`).
  - **Protocol frozen** at 01:12:48 (`research/stage_8_4/protocol.json`, sha256 `194a4021…`). It pins the training
    artifacts, the protected snapshot and the pilot.
  - **The single test run started** on `TEST_SEED_8_4` (192 scenes, about 80 min).
- 2026-12-01, during the Stage 8.4 test run, the user authorized Stage 8.5 in advance: "Also once stage 8.4 is done
  automatically start 8.5 no need to for my approval".
- 2026-12-01, 01:12–02:34, the single Stage 8.4 test run on `TEST_SEED_8_4`:
  `results/stage_8_4/20261130_imagination_v1`, 192 scenes, 4,869 s. Tamper-evident anchor, recorded right after the
  run: the SHA-256 of its `artifact_sha256.json` is `05e65b7b6802e4b40f5d8f7dbf9fc4041a637435e1a0c918c8a37bcedd2c2f74`.
  - **R1, supported:** memory + broad network − memory + familiar network, shape-unfamiliar, −0.118 [−0.128, −0.109].
  - **R2, contradicted:** library − broad network, +0.014 [+0.012, +0.015].
  - **R3, contradicted:** library − smoothness, +0.011 [+0.010, +0.012].
  - **R4, contradicted:** library − broad network on held-out compositions, +0.008 [+0.006, +0.010].
  - **R5, supported:** arbiter − best rule without novelty (plain averaging), all eight families, −0.010 [−0.011, −0.009].
  - **Co-headlines:**
    - the broad network removes 0.647 of the familiar hybrid's shadow excess on shape-unfamiliar objects, the library
      0.574
    - the arbiter closes 0.655 of the arbitration gap
  - **Secondary:**
    - the library wins only on familiar shapes at another size or motion (−0.019 against the broad network)
    - the full library is no better than the familiar-only library on shape-unfamiliar objects
    - verification adds −0.0005
    - the pre-registered scale_20 weakness appeared: novelty +0.6, familiar trust 0.39
  - **Verify passes** (`research/stage_8_4/verify.log`): 23 artifacts; the summary rebuilds; all 192 scenes' data
    regenerate; 3 scenes replay with 0.0 difference; the 2,210 protected files are unchanged.
  - The results and limitations are in `research/stage_8_4/README.md`.
- 2026-12-01, 02:40–04:07, final checks (`research/stage_8_4/final_checks.log`, via
  `research/stage_8_4/run_all_verifies.sh`):
  - **Tests:** 276/276 pass.
  - **Every Stage 7 `--verify` passes with unchanged counts:** 7.1 (525 protected files), 7.2 (792), 7.3 (883),
    7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C
    training, 7.7C (1,589), 7.7D (1,674) and 7.7E (1,723).
  - **The Stage 8.1 `--verify` passes:** 6,048 sonar and 2,016 optical sequences regenerate bit for bit, and the 1,819
    protected files are unchanged.
  - **Both Stage 8.2 and both Stage 8.3 verifies pass:**
    - the replay differences are 0.0
    - the verdicts are the same
    - the 1,895 and 2,051 protected files are unchanged
  - **Both Stage 8.4 verifies pass:**
    - the training data regenerate, with the familiar validation set and the experience identical to Stages 8.2 and 7.7C
    - the selection replays and the calibration refits with differences of 0.0
    - all 192 test scenes regenerate and 3 replay with 0.0 difference
    - the verdicts are the same
    - the 2,210 protected files are unchanged
  - **Apart from the 23 new tests,** the exit codes and the key counts that the log extracts are identical to the
    Stage 8.3 final checks (compared with timings removed).
  - **After the documents were written,** every seed scan passes (20 tests): Stage 7's, Stage 8.1's in both directions,
    Stage 8.2's three, Stage 8.3's three and Stage 8.4's four.
  - **Nothing is committed.**
- 2026-12-01, Stage 8.5 started, as authorized in advance once Stage 8.4 was done.
  - **Design:** frozen optical systems (Stage 7.1-v2 network; Stage 7.7C memory + broad network; Stage 7.7E arbiter)
    against frozen acoustic systems (Stage 8.2 network; Stage 8.4 memory + broad network; Stage 8.4 arbiter).
    - The same latent scenes for both, the eight families.
    - Optical clean, low and high × acoustic clean, standard and degraded.
    - Evaluator-only regions inside the object box, by camera × sonar temporal category.
    - No fusion.
  - **Feasibility probe on smoke seeds** (`experiments/stage_8_5_feasibility.py`; `results/stage_8_5/feasibility_20261201`
    and `feasibility_geometry_20261201`):
    - the two scene builders give the same latents
    - a scene costs about 47 s
    - inside the box, the new-information region (camera not yet × sonar now) holds 1.2% of object pixels and the
      prior-only region 9.1%; each is empty in about half of the scenes
    - the whole-tile "acoustic only" cell is mostly camera memory (79%) or far floor
  - **Decisions from the probe** (shares and timing, not effects; recorded in `research/stage_8_5/PROTOCOL.md`):
    - temporal regions inside the box
    - a ratio-of-sums estimator with a scene bootstrap
    - the nominal pair optical low × acoustic standard, with all nine pairs secondary and no grid pooling
    - C4 replaced by own-condition effects, since the interaction is identically zero without fusion
    - south pose only
  - **Replicas checked for exact equality** (`tests/test_stage_8_5.py`):
    - the optical arbiter combination equals Stage 7.7E's own region sums exactly in all three optical conditions
    - the acoustic composition equals Stage 8.4's
    - rendering the clean acoustic condition changes no other input
  - **Implemented:** `src/underwater_modality_comparison.py` (no seed literal), `experiments/stage_8_5.py` (all 8.5 seeds),
    `experiments/stage_8_5_feasibility.py` and `tests/test_stage_8_5.py` (15 tests). No earlier file was modified.
  - **Smoke:** `smoke_20261201_a` (2 scenes, 42 s per scene) and its verify passed, with a replay difference of 0.0. It
    predates the review's changes and is superseded.
- 2026-12-01, independent code review of Stage 8.5 (a separate agent, briefed with the code and the design, not the
  conclusions).
  - **Result:** no blocking bug. It recomputed P1–P4 from the smoke raw sums (matching to 1e-17), and confirmed
    separability, no leakage, the regions, the pins and the optical replica bit-exact through the runner.
  - **All findings were adopted** (listed in `research/stage_8_5/PROTOCOL.md`). The ones that mattered:
    - the runner's acoustic path was not bit-exact with Stage 8.4: batching all three conditions together shifted the
      sonar outputs by up to 3e-6 on MPS. The runner now batches standard and degraded as Stage 8.4 did, and a test
      checks the runner's own path.
    - verdicts need at least 10 scenes with pixels
    - the test settings must equal the pilot's, with the scene count read from `pilot.json`
    - restarts keep their mode
  - **Checks after the fixes:** a fresh smoke (`smoke_20261201_b`) and its verify pass, with a replay difference of 0.0;
    all four smoke verdicts are correctly "undefined" at 2 scenes. 294/294 tests pass
    (`research/stage_8_5/tests_before_pilot.log`).
- 2026-12-01, 05:23:55, Stage 8.5 protected snapshot of 2,343 earlier files (all of Stage 7 and Stages 8.1–8.4). The
  power pilot started (`results/stage_8_5/pilot_20261201`, 24 scenes on the pilot smoke seed).
- 2026-12-01, 05:24–05:55, Stage 8.5 power pilot and freeze.
  - **Power pilot** (`results/stage_8_5/pilot_20261201`; pilot smoke seed, 24 scenes, 45.6 s per scene; verified):

    | contrast | estimate | scenes with pixels |
    |---|---|---|
    | P1 | −0.067 | 13/24 |
    | P2 | −0.009 | 18/24 |
    | P3 | +0.106 | 24/24 |
    | P4 | −0.055 | 11/24 |

    P2 and P4 cannot meet the precision rule within the 120-minute cap. The rule gives its largest candidate within the
    cap, 144 scenes; as precommitted, the cap binds. No measure was changed after the pilot.
  - **Checks:** 294/294 tests pass (`research/stage_8_5/tests_before_run.log`). Before that, the new strict seed scan
    flagged the protected snapshot: an earlier seed number appears by chance inside its SHA-256 hex digests. The test
    (not the analysis code) now skips the snapshot and strips hex digests first.
  - **Protocol frozen** at 05:55:16 (`research/stage_8_5/protocol.json`, sha256 `f44a018a…`). It pins 20 frozen inputs,
    the protected snapshot and the pilot.
  - **The single test run started** on `TEST_SEED_8_5` (144 scenes, about 110 min).
- 2026-12-01, 05:55–07:45, the single Stage 8.5 test run on `TEST_SEED_8_5`:
  `results/stage_8_5/20261201_modalities_v1`, 144 scenes, 6,595 s. Tamper-evident anchor, recorded right after the
  run: the SHA-256 of its `artifact_sha256.json` is `d68f910f51372745bea4fa85619e2237731769b2847e92a049c8033fb2be61e1`.
  - **Results at the nominal pair** (optical low, acoustic standard; acoustic − optical arbiter, box pixels; ratio-of-sums
    Brier, scene bootstrap):
    - **P1, new information** (sonar now, camera not yet): −0.080 [−0.087, −0.072], acoustic better; −0.405 on object
      pixels.
    - **P2, sensing vs camera memory:** −0.0050 [−0.0108, −0.00004], acoustic better, but marginal: the upper bound is
      just below 0.
    - **P3, camera advantage** (camera now, sonar not): +0.105 [+0.102, +0.108], optical better.
    - **P4, prior only** (neither yet): −0.101 [−0.134, −0.065], acoustic better. On object pixels −0.196; on free pixels
      the camera is better, +0.020.
  - **Secondary:**
    - high turbidity costs the camera most in its memory and prior regions (+0.068, +0.065)
    - acoustic degradation costs little
    - over the whole box the camera's system is better, +0.039 [+0.030, +0.047]; at high turbidity with standard sonar
      the difference is inconclusive, +0.007 [−0.004, +0.017]
    - range: the camera's edge on pixels both modalities sense grows with distance from the sonar (+0.008)
    - the like-for-like layers agree in sign except P2 (inconclusive for memory + broad network)
  - **Verify passes** (`research/stage_8_5/verify.log`): 12 artifacts; the summary rebuilds; all 144 scenes' data
    regenerate; 2 scenes replay with 0.0 difference; the 2,343 protected files are unchanged.
  - The results and limitations are in `research/stage_8_5/README.md`.
- 2026-12-01, 07:51–09:27, final checks (`research/stage_8_5/final_checks.log`, via
  `research/stage_8_5/run_all_verifies.sh`, which chains the frozen Stage 8.4 script):
  - **Tests:** 294/294 pass.
  - **Every Stage 7 `--verify` passes with unchanged counts:** 7.1 (525 protected files), 7.2 (792), 7.3 (883),
    7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C
    training, 7.7C (1,589), 7.7D (1,674) and 7.7E (1,723).
  - **The Stage 8.1 `--verify` passes:** 6,048 sonar and 2,016 optical sequences regenerate bit for bit, and the 1,819
    protected files are unchanged.
  - **Both Stage 8.2, both Stage 8.3 and both Stage 8.4 verifies pass:**
    - the replay and refit differences are 0.0
    - the verdicts are the same
    - the 1,895, 2,051 and 2,210 protected files are unchanged
  - **Both Stage 8.5 verifies pass:**
    - the pilot: 13 artifacts; the summary rebuilds; all 24 scenes' data regenerate; the replay difference is 0.0; its
      verdicts are the same
    - the test run: 12 artifacts; the summary rebuilds; all 144 scenes' data regenerate; the replay difference is 0.0;
      the verdicts are the same
    - the 2,343 protected files are unchanged
  - **Apart from the 18 new tests,** the exit codes and the key counts that the log extracts for Stages 7–8.4 are
    identical to the Stage 8.4 final checks (compared with timings removed).
  - **After the documents were written, the strict identifier scan failed on one file:**
    `research/stage_8_5/final_checks.log.earlier.earlier.earlier.earlier.stage7.full`.
    - **Cause:** the file holds the frozen Stage 7 verifies' verbatim output, which prints the Stage 7.4/7.6-v2 instance
      names with their seeds. The Stage 8.4 copy of the log has the same matches, and the word-boundary scans pass on
      both.
    - **Fix, in the test only:** the strict scan now skips the earlier stages' final-checks logs
      (`final_checks.log.earlier*`), and the word-boundary scans still cover them. The protocol pins only the analysis
      code, so no verify is affected, and no analysis code, input or result changed. Disclosed in
      `research/stage_8_5/README.md`.
    - **After the fix:**
      - every seed check passes: the 29 tests whose names mention seeds, across all 13 test files, including the
        Stage 8.5 scans in both directions and the strict identifier scan
      - the full suite passes again (294/294; `research/stage_8_5/tests_after_final_checks.log`)
  - **Nothing is committed.**
- 2026-12-01, interpretation corrected, after the user's critique of the Stage 8.5 report.
  - **The claim:** the remaining error is "mostly missing prior knowledge, not missing evidence". It appears in the
    Stage 8.2 and 8.4 READMEs, in the ROADMAP and in the first Stage 8.5 report.
  - **Why it overreaches:**
    - the family oracle is PRIVILEGED twice over: exact family templates and, on the acoustic side, perfect geometry
    - its success shows reconstruction is possible under those assumptions, not that an unfamiliar object's full
      geometry is identifiable from the actual observations; several structures may give indistinguishable sonar returns
    - the Stage 8.5 "prior only" region lacks direct observation of its pixels, but surrounding observations may still
      constrain them
  - **Corrected reading:** the gap to the oracle bounds what exact family knowledge plus perfect evidence would buy. It
    does not split the error into "prior" and "evidence".
  - **Where:** corrected in `research/stage_8_5/README.md` and `research/stage_8/ROADMAP.md`. The Stage 8.2 and 8.4
    READMEs are protected by the Stage 8.5 snapshot and stay as written; this entry qualifies them:
    - Stage 8.2: "The evidence is not the bottleneck"
    - Stage 8.4: the "In one sentence" paragraph, section 4 and the completion-table row on S17 and S18
  - No analysis code, result or verdict changed.
