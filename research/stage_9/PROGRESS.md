# Stage 9 progress log: multimodal fusion and cross-modal belief revision

This is a living document, excluded from every Stage 9 protected snapshot.
- Stage 8 (8.1–8.5) is complete and frozen. Its documents are protected from Stage 9.1 on.
- The design is in `research/stage_9/ROADMAP.md`.

## Status

| Study | Question | Status |
|---|---|---|
| 9.1 | Multimodal fusion baselines | complete: run verified, README written; final checks deferred |
| 9.2 | Shared latent world representation | designed |
| 9.3 | Adaptive sensory arbitration | designed |
| 9.4 | Joint generative imagination | designed |
| 9.5 | Multimodal future prediction | designed |
| 9.6 | Cross-modal belief revision | designed (the central experiment) |
| 9.7 | Active multimodal perception | designed |

## Log

- **2026-12-01: Stage 8 committed and pushed** at the user's request (`8eaf8cf` on main).
  - **Contents:** all of Stages 7.1-v2 through 7.7E and Stage 8, with the trained checkpoints under `results/`.
  - **Placement:** on main, by the user's choice. It holds 1,656 files, about 639 MB.
  - **GitHub's response:** it warned about one 86 MB Stage 8.1 smoke array (`smoke_20261130_a`) but accepted it.
- **2026-12-01: Stage 9 planned** from the user's outline (9.1–9.7, with 9.6 the experiment they care about most).
  - **The user's critique of the Stage 8.5 interpretation:** a privileged oracle's success does not establish
    identifiability. The corrected reading is logged in `research/stage_8/PROGRESS.md`.
  - **Requirements:**
    - sensor-removal, mismatched-sensor and controlled evidence-reveal experiments
    - no fusion model ever sees the privileged visibility categories
  - **The exploration** (three read-only reports) **and a design review established:**
    - exact single-sensor metamers can be built with the existing code
    - predicted observations must never reuse the scene's noise draws
    - metamer pairs are scored on both members
    - pooling must not double-count the shared prior
    - mismatch comes at two levels
    - the training encoding equals the test encoding
    - the kit is accepted pass or fail first
  - **The plan was approved** ("Yes, start 9.1"). Stage 9.1 started.
- **2026-12-01, 10:40–10:46: Stage 9.1 FusionNet implementation, smoke and freeze.**
  - **Implemented:**
    - `src/underwater_fusion.py`: the training side, which holds FusionNet, the public inputs, the missing-sensor
      encoding and prediction
    - `src/underwater_fusion_kit.py`: the evaluation side, with the metamers, late-fusion rules and calibration
    - `experiments/stage_9_1_train.py`
  - **FusionNet:**
    - the PerceptionNet design with an 8-channel first layer
    - inputs: camera RGB and validity, plus sonar mean, max, min and coverage
    - missing encoding: a missing camera frame has zero RGB and an all-false mask; a missing ping has zero features and
      zero coverage
    - the south pose's coverage is 1.0 on every tile pixel, so the coverage plane is an exact presence flag
  - **Checks before the freeze:**
    - the torch and numpy input packers agree bit for bit
    - the smoke training (`results/stage_9_1/smoke_train_20261201_a`, smoke draws) and its verify pass, with a
      validation replay difference of 0.0
  - **10:45:38: the Stage 9.1 protected snapshot** of 2,448 earlier files: all of Stages 7 and 8, now including Stage 8's
    PROGRESS, its ROADMAP and the 8.5 README.
  - **10:45:40: the training protocol was frozen** (`research/stage_9_1/training_protocol.json`, sha256 `80fcbdf2…`). It
    pins `src/underwater_fusion.py` and the training script.
  - **Training data:**
    - sonar: exactly Stage 8.4's broad experience (the 8.2 training and validation draws with library and validation
      shapes), which must hash to Stage 8.4's stored digests
    - camera: the same latents with the Stage 7.2 training optics
  - **Selection:** the mean of three validation box Briers (both sensors, camera only, sonar only).
  - **The training run started:** `results/stage_9_1/20261201_fusion_v1`, three seeds.
- **2026-12-01, 10:45–11:17: FusionNet training** (`results/stage_9_1/20261201_fusion_v1`, 1,884 s).
  - **Data:** 4,096 training and 512 validation episodes were generated in 256 s. The sonar half matched Stage 8.4's
    stored digests; `datasets` raises otherwise.
  - **Selection:** all three seeds selected epoch 15 of 15.
  - **Validation box Brier** of the three seeds:

    | encoding | range |
    |---|---|
    | both sensors | 0.0108–0.0110 |
    | camera only | 0.0295–0.0300 |
    | sonar only | 0.0412–0.0415 |

  - **Missing-sensor patterns** drawn in the last epoch (shares): both 0.39–0.40, camera only 0.15–0.16, sonar only
    0.14–0.16, reveals 0.09–0.11, random dropout 0.10.
  - **The shared box prior** (`constants.json`) is 0.190.
- **2026-12-01, 10:55: the metamer feasibility probe** (`results/stage_9_1/feasibility_20261201/metamers.json`,
  feasibility smoke seeds, 32 pairs per kind).
  - **Yield:**

    | kind | accepted / tried | median edit |
    |---|---|---|
    | camera | 32 / 128 | 51 template pixels |
    | sonar | 32 / 64 | 63 template pixels |
    | double | 32 / 128 | 25 template pixels |

  - **Checks:**
    - K1 held for every pair, bit-identical in the target sensor(s) in all three conditions
    - K2 held for every camera and sonar pair: the other sensor differs at the nominal condition
    - the exact first-hit check rejected no sonar candidate
  - **Tests:** 25/25 Stage 9.1 unit tests pass. They include the leakage control with a failing positive control, and
    the acoustic arbiter's independence from the privileged inputs.
- **2026-12-01, 11:17–11:31: training verify, timing, smoke.**
  - **The training verify passes** (`research/stage_9_1/training_verify.log`):
    - 8 artifacts
    - the data regenerate, and the sonar half is identical to Stage 8.4's experience
    - the training code is unchanged and the prior constant reproduces
    - the validation replay difference is 0.0
    - the 2,448 protected files are unchanged
  - **Timing:** one full scene on the feasibility seeds takes 46 s
    (`results/stage_9_1/feasibility_20261201/timing.json`).
  - **Smoke run** `results/stage_9_1/smoke_20261201_a` (2 scenes, 2 metamer pairs per kind):
    - 111 s
    - K1–K3 hold, and the kit is accepted
    - all four primaries are correctly undefined at 2 scenes
    - its verify passes: 14 artifacts, the summary rebuilds, the data and metamers regenerate, the replay difference is
      0.0, and the protected files are unchanged
  - **Seen on smoke seeds:** the smoke's rough estimates and figures were seen, as in Stage 8.5. They changed no
    definition.
  - **The independent code review started:** a separate agent, briefed with the design and the code, not with results.
- **2026-12-01, 11:31–12:10: independent code review, and its findings adopted.**
  - **Verified by the reviewer:**
    - it rebuilt both smoke scenes independently: ten FusionNet cells matched the runner to 4e-15
    - U1–U4, one ECE and one metamer contrast, recomputed from the raw arrays, matched exactly
    - no leakage into FusionNet or the public rules
    - the acoustic arbiter's placeholders are unread
    - the seed scans are sound
  - **One blocking finding,** fixed before the pilot. The per-kind metamer count sat in a settings block outside the
    mode fields, so the frozen test protocol would have refused the pilot.
  - **Eight more, all adopted** (listed in `research/stage_9_1/PROTOCOL.md`):
    - verify regenerates the pilot's pooling-fit rows
    - the training script is pinned
    - the per-sequence wiring is split into public functions and a `privileged_outputs` function, which is the only
      reader of the truth. It is unit-tested on a real scene: evaluator-only perturbations leave every public cell
      bit-identical, while the PRIVILEGED cells change.
    - the partner mapping is checked
    - the metamer counting stops at the quota
    - K1 compares every public packet field
    - float64 sums
    - the protocol's wording
  - **After the fixes:**
    - 30/30 Stage 9.1 tests pass
    - the metamer probe was rerun with corrected counting (`feasibility_20261201_b`): camera 32/88, sonar 32/32, double
      32/87, with K1 and K2 holding for every pair
- **2026-12-01, 12:10–12:16: pre-pilot design check, and the final code.**
  - **The design check** (the advisor) found no other change necessary. Two refinements were adopted:
    - **The precision-rule guard.** A primary meets the pilot's precision rule only if it has a defined verdict at the
      pilot: pixels in at least 10 scenes and 99% of replicates defined. A degenerate half-width (one scene with pixels)
      would otherwise pass. It is unit-tested with a positive control.
    - **The pilot-only pooling path is now exercised.** A unit test runs it twice on a real scene: the rows are
      bit-identical, and they slice back out exactly.
  - **Tests:** 32/32 Stage 9.1 tests pass.
  - **Smoke:** `smoke_20261201_c` (the final code) and its verify pass, with a replay difference of 0.0 and the kit
    accepted. The earlier smoke runs no longer verify against the current code: `smoke_20261201_a`, `review_smoke_r1`
    and `smoke_20261201_b`.
  - **The power pilot started:** `results/stage_9_1/pilot_20261201`, pilot smoke seeds, 24 scenes, 8 metamer pairs per
    kind.
- **2026-12-01, 12:18–12:43: the Stage 9.1 power pilot and freeze.**
  - **The pilot** (24 scenes, 54.6 s per scene). Its verify passes:
    - all 24 scenes' data regenerate
    - the replay difference is 0.0
    - the pooling rows are replayed
    - the kit is accepted
    - the 2,448 protected files are unchanged
  - **Scenes with pixels:** U1, U2 and U4 have pixels in 24 of 24 scenes; U3 in 11 of 24, just above the guard's 10.
  - **The scene count:** 48 and 96 scenes are within the 120-minute cap. U1 does not meet the precision rule at 96, so
    the rule gives the largest candidate within the cap: 96 test scenes. The cap binds, as precommitted.
  - **Pooling weights:** (0.661, 0.965, 0.257), fitted on 676,914 pixels.
  - **Not cited:** the pilot's own pooled, gated and external numbers used placeholder weights. No rule was changed after
    the pilot.
  - **The protocol was frozen** at 12:43:14 (`research/stage_9_1/protocol.json`, sha256 `6ea4de26…`).
    `research/stage_9_1/PROTOCOL.md` was marked FROZEN with the pilot's facts.
  - **The single test run started:** `results/stage_9_1/20261201_fusion_test_v1`, 96 scenes and 32 metamer pairs per
    kind, about 90 min.
- **2026-12-01, 12:43–14:08: the Stage 9.1 test run** (`results/stage_9_1/20261201_fusion_test_v1`, 5,073 s, exit 0).
  - **The kit was accepted in the run.** K1–K3 hold for every pair. Metamer yield: camera 32/144, sonar 32/33, double
    32/84.
  - **Primaries** (FusionNet, nominal pair, scene-bootstrap 95% intervals). All four are in the pre-registered
    direction:

    | rule | verdict | estimate | scenes with pixels |
    |---|---|---|---|
    | U1 | both sensors better | −0.0277 [−0.0361, −0.0203] | 96/96 |
    | U2 | both sensors better | −0.0712 [−0.0768, −0.0659] | 96/96 |
    | U3 | matched sonar better | −0.0640 [−0.0703, −0.0575] | 58/96 |
    | U4 | matched camera better | −0.2266 [−0.2302, −0.2235] | 96/96 |

  - **Tamper-evident anchor:** the sha256 of the run's `artifact_sha256.json` is
    `d8026b05f10f222fe669ea4a657e88c04ad7de945b15f45102549056726fff30`.
  - **The run's verify passes** (`research/stage_9_1/verify.log`, 14:08–14:13):
    - 14 artifacts, and the summary rebuilds from the raw sums
    - all 96 scenes' data regenerate bit for bit
    - the two-scene replay difference is 0.0
    - the metamers regenerate, and the kit is accepted
    - the same verdicts
    - the 2,448 protected files are unchanged

    `pooling_rows_replayed` is false, as expected: only the pilot has pooling rows, and its verify replays them.
  - **The final checks started** at 14:16 (`research/stage_9_1/final_checks.log`): every unit test, and every verify from
    Stage 7 through 9.1.
    - **Stopped** at 14:19, during the unit tests, at the user's request. They will be run later.
    - Two partial logs remain (`final_checks.log.earlier.earlier.earlier.earlier.earlier.stage7` and its `.full`); the
      next full run overwrites them.
- **2026-12-01, 14:20: the Stage 9.1 write-up** (`research/stage_9_1/README.md`).
  - **Primaries:** all four hold. Inside FusionNet, each sensor adds over the box (U1, U2). On the pixels each sensor
    alone informs, the gain is scene-specific shape evidence (U3, U4).
  - **The ladders:** a cross-scene sensor is worse than none (sonar +0.118, camera +0.296). So a sensor with no evidence
    about the scene gives no net gain. The design cannot rule out a pooled-prior benefit hidden under that harm.
    FusionNet trusts whatever sensor it is given, which motivates 9.3 and 9.6.
  - **Against the frozen arbiters and late fusion:** FusionNet beats each frozen single-sensor arbiter over the box.
    Late fusion of the two arbiters beats FusionNet (pooled 0.0124, public gating 0.0120, FusionNet 0.0181). About 80%
    of that gap is on camera-memory pixels, where FusionNet has nothing like the 7.7E arbiter's explicit memory.
  - **Exact metamers:**
    - the other sensor resolves single-sensor metamers, with no harm to either member
    - double metamers cannot be separated by any system that reads only public inputs, which is the exact form of the
      Stage 8.5 identifiability critique
  - **Not answered:** the last-k reveals always include the scored frame, so they cannot show evidence accumulating. The
    README proposes first-k reveals on fresh seeds for the next protocol.
