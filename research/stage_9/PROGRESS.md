# Stage 9 progress log: multimodal fusion and cross-modal belief revision

This is a living document, excluded from every Stage 9 protected snapshot.
- Stage 8 (8.1–8.5) is complete and frozen. Its documents are protected from Stage 9.1 on.
- The design is in `research/stage_9/ROADMAP.md`.

## Status

| Study | Question | Status |
|---|---|---|
| 9.1 | Multimodal fusion baselines | complete: run verified, README written; final checks deferred |
| 9.2 | Shared latent world representation | complete: run verified, 9.2 final checks run, README written; the chained Stage 7–9.1 checks deferred |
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
- **2026-12-07: Stage 9.2 started at the user's request** ("we can skip it and start stage 9.2", relayed by the session
  that started this one). The deferred Stage 7–9.1 final checks stay deferred.
  - **The detailed design** is in `research/stage_9/ROADMAP.md`, marked proposed and awaiting approval. No code, training
    or runs yet.
  - **The model, SharedLatentNet:**
    - two sensor encoders, fused by the mean over the sensors present
    - one 8 × 8 recurrent shared state
    - an occupancy decoder with skips, as in FusionNet
    - a skip-free decoder for both sensors, reading only the shared state
  - **Training:** FusionNet's exact episodes. Sensor losses apply only on frames where that sensor is withheld.
  - **Primaries:**
    - L1 and L2: cross-modal prediction, matched against partner, in each direction
    - L3: encoding agreement against an untrained network
    - L4 and L5: on exact metamers, whether one sensor's prediction of the other flags the member that its own belief
      disfavours
  - **A design check** (the advisor) settled six points before writing:
    - the shared state is the only path between sensors
    - no loss on present sensors
    - a stronger null for agreement, with output-level references
    - a noise floor averaged over fresh noise draws
    - metamers scored by cross-modal discrepancy
    - occupancy non-inferiority as a validity check
  - **A second check** found that L4 and L5 confounded the edited member with object size, because 9.1's metamer edits go
    one way. The fixes:
    - two-way edits
    - controls on the same pairs
    - pre-registered wording rules
    - each seed's own untrained weights as its L3 null
    - the pilot sizes L1–L3 only
- **2026-12-07: Stage 9.2 approved** ("Approve, train on Modal").
  - **Amendment:** training may run on Modal GPUs, paid with the user's credits.
    - Data generation, the test run and every verify stay on the Mac.
    - The Stage 9 compute rule in the roadmap is updated.
  - **Before training:** a short Modal probe checks whether the training episodes regenerate there bit for bit.
    - If they do, they are generated remotely.
    - If not, the Mac's arrays, which hash to Stage 9.1's stored digests, are uploaded.
- **2026-12-07: Stage 9.2 implementation, smoke training and the Modal set-up.** Status: implemented and smoke-run;
  nothing frozen yet.
  - **Implemented:**
    - `src/underwater_shared_latent.py`: SharedLatentNet (603,879 parameters; FusionNet has 445,953), the presence
      patterns, the shared loss, the training loop, the validation scores and the checkpoint record
    - `src/underwater_shared_latent_kit.py`: the two-way metamer edits, the PRIVILEGED noise floor, the regions and the
      L3–L5 statistics
    - `experiments/stage_9_2_train.py` and `experiments/stage_9_2_modal.py`; the metamer set in `experiments/stage_9_2.py`
    - `tests/test_stage_9_2.py`: 28 tests pass
  - **K3 is not covered yet.** The tests check K4 (blind outputs bit-identical within each metamer pair) and a leak
    positive control. The K3 test, which pushes perturbed forbidden latent fields through the real packet → pack →
    predict path, comes with the runner. An earlier version could not fail (the perturbed latent never reached the
    model) and was removed.
  - **Metamer yields** on the feasibility seeds (80 candidates per kind and direction):

    | kind, direction | accepted | mean edit (pixels) |
    |---|---|---|
    | camera, erase (9.1's rule) | 29% | 99 |
    | camera, add (reverse) | 39% | 50 |
    | sonar, add (9.1's rule) | 98% | 53 |
    | sonar, erase (reverse) | 38% | 154 |
    | double, add | 36% | 38 |

    The sonar erasure removes everything behind the object's front shell, so its edits are the largest. The size
    subgroups of L4 and L5 are there for this.
  - **Local smoke training** (MPS, one epoch on smoke data): its verify passed (`results/stage_9_2/smoke_train_20261207_a`).
  - **The Modal probe:**
    - On Modal's Linux x86 CPUs (Python 3.12.10, numpy 2.5.5, torch 2.15.0+cu132), the 64 probe episodes, the coverage
      map and every seed's initial weights are bit-identical to the Mac's.
    - So the full training episodes are generated remotely, and kept only if they hash to Stage 9.1's digests (K6).
  - **Modal smoke runs:**
    - smoke b: generation and training, collected as `results/stage_9_2/smoke_train_modal_20261207_b`. Its verify stops at
      the training-code hash, as expected, because the code changed after it was staged.
    - Fixed on the way:
      - remote returns carried torch's version type, which the Modal CLI cannot unpickle; every return now passes
        through JSON
      - `modal volume get` of a folder needs a trailing slash and an existing target
      - a failed collect left a partial results folder, which was deleted
  - **Loss scales** pinned from the 4,096 training episodes regenerated on the Mac, with K6 holding: occupancy 0.1223,
    camera 0.00488, sonar 0.01107. The training script holds them at full precision.
  - **The advisor's pre-freeze check.** Four blocking points, all adopted:
    1. Nothing checked that Modal ran the staged code. Now:
       - the staged inputs pin the SHA-256 of every `src/*.py` file and of the Modal script
       - every remote call, and every local entrypoint before it launches one, refuses on any difference
       - `--collect` checks the hashes in every report
    2. `--collect` now reads the per-seed reports written on the volume, not the Mac client's report of a detached run.
    3. The GPU → Mac replay had never been measured. On the smoke c checkpoint it is 5.9 × 10⁻⁷, on MPS and on the CPU
       alike, far under the 10⁻⁴ tolerance. The tolerance stays.
    4. The protected snapshot is taken before the full training. It moves from step 4 to step 2 of the roadmap's order
       of work.
    - **Not claimed:** bit-reproducible training. The protocol's compute block says so, and each report counts its
      attempts. Measured on the smoke data: two identical training calls on the L4 gave bit-identical weights.
  - **Smoke c**, with the code then final: the probe matched all 53 code pins, the remote generation was identical, and
    both training calls passed. Its collect failed: the new `modal/` folder was never created. That is fixed, so a last
    smoke (d) runs on the final code.
- **2026-12-07: the training code's independent review, and smoke d.** Status: the training path is final and
  smoke-verified on Modal; nothing frozen yet.
  - **The review** (a separately briefed agent) found nothing that would make the trained networks or the epoch
    selection wrong while the numbers stay finite. Its findings, all adopted:
    1. **NaN handling.** A NaN validation objective in the first epoch would have locked the selection there (a
       comparison with NaN is false), and the verify's `max` skipped a NaN difference. Now a non-finite objective
       counts as +inf and never wins, training fails if no epoch is finite, and the verify requires every score to be
       finite.
    2. **The record.** The training environment file described the Mac, which only collected the record, as the
       training device. It now records each seed's Modal environment and labels the Mac as the collector. The retry
       wording said "if preempted"; Modal retries a call on any failure, up to twice.
    3. **Attempts and checks.** The train entrypoint refuses a run name that already exists on the volume. The attempts
       line is written after the data, coverage-map and initial-weight checks. Each training call checks the seed's
       initial weights against the Mac's before and after training. The report carries the checkpoint's SHA-256 and
       the selected weights' digest.
    4. **Cross-checks.** `--collect` checks everything before writing anything: the code pins, the probe, and each seed's
       report, attempts file and checkpoint against the staged inputs and against each other, including the selection
       replayed from the checkpoint's own history. The verify replays the selection and checks the history file and the
       Modal reports against the checkpoints.
    5. **The GPU check** is equality with the device name (it was a substring match), and the protocol's compute block
       must equal the Modal script's.
    6. **Smoke training** now runs two networks for two epochs, so the selection and the multi-seed paths are exercised.
  - **Tests:** 36 pass in one run. New among them:
    - the runner's wiring tests, run for the first time: three for K3 (network outputs ignore every forbidden field; a
      leaky packing is caught; the PRIVILEGED floor does read the latent) and two for the partner and cross-scene
      mappings
    - three tests of the selection rules
  - **Smoke d**, on the final code:
    - the probe matched the Mac (episodes, coverage map, initial weights) and the remote generation was identical
    - both networks trained on the L4 at the first attempt, were collected, and verified on the Mac: replay difference
      3.1 × 10⁻⁷ against the 10⁻⁴ tolerance
    - the train entrypoint refused the existing run name
    - four tampered copies of the record were each refused by `--collect` before anything was written: an extra
      attempts line, a report's selected epoch, a swapped checkpoint, and another GPU name
  - **Loss scales** recomputed from the regenerated training episodes: exactly equal to the pinned values.
  - **The runner's smoke evaluation** (2 scenes, on the local smoke network) ran end to end and the kit's acceptance
    held. Every primary is undefined at that size, as expected.
  - An independent review of the evaluation runner and kit is under way.
  - **The advisor's check before the freeze:**
    - **Hold the freeze until the evaluation review is in.** The frozen training protocol hashes
      `src/underwater_shared_latent.py`, which the runner also calls (`predict_shared`, `load_shared`, `presence`). A
      fix there after the freeze would break the training verify for good.
    - **Detached runs.** Modal's client warned that a detached run keeps alive only the last function the local
      entrypoint triggered if the Mac disconnects. The full training takes about 15–20 minutes, and the entrypoint
      spawned the three seeds itself, so a sleeping Mac could have killed two of them. The entrypoint now makes one
      call, `train_all_remote`, which spawns and awaits every seed's training call. It is not retried, so no seed is
      ever trained by two calls at once. A last smoke (e) checks this by killing the local client mid-run.
- **2026-12-07: the evaluation runner's independent review, adopted before any freeze.** Status: the runner and kit
  are final pending smoke e; nothing frozen yet.
  - **The review** (a separately briefed agent). Its findings, all adopted:
    1. **Blocking: the replay check had a NaN hole.** `--verify` took the largest relative difference with `max`, which
       a NaN skips, and it compared undefined entries only by position. A replay that turned a number into NaN, or one
       NaN-producing scene, could pass. Now every replayed array must keep its shape, its set of undefined entries and
       their values, and the final check fails unless the difference is a number within the tolerance.
    2. **L3's trial could not see shape.** The partners share their trajectory and every draw, so in the roadmap's
       per-anchor trial the state they share can decide the outcome: one partner wins and the other loses, and the
       share sits near 0.5 whatever the encoders learned. L3 now uses a pair-level trial: is the true matching of the
       two partners more similar in total than the swapped one? It is computed as the sign of the inner product of the
       two sensors' partner differences, so what the partners share cancels. The per-anchor trial stays as a
       secondary, and every agreement reference is reported in both forms. A dated amendment under the roadmap's L3
       row records this; the row itself is unchanged.
    3. **Partner pairs that are exact metamers for one sensor.** Such a pair carries no shape evidence for L1–L3. The
       run now records, per sequence, whether the partner's sonar or camera inputs are bit-identical at the nominal
       pair. It reports the shares, and L1–L3 on the informative pairs (both inputs differ) as secondaries.
    4. **The pilot's floors depended on the trained model** (2% of the no-input rung). They are now a share of a
       model-free constant predictor's error: each channel's mean of the actual observations in the region over the
       pilot scenes. It is labelled evaluator-only, because its pixels are the scored region. The share was 2% at
       first and became 0.1% before the pilot (see the training entry below).
    5. **L4 and L5 are undefined if the kit fails** K1 or K4 for that kind of pair. A shortfall of pairs counts as a K1
       failure.
    6. **K3 gaps.** New tests: the range bands are never read by a network (with a leaky positive control), and the
       metamer path reads only the public fields of a rendered member (with a leaky positive control).
    7. **The validity check** is now undefined, not failed, when an interval is undefined.
    8. **Labels and smaller fixes:**
       - PRIVILEGED outputs carry the label in their names (`floor_PRIVILEGED`, `gap_closed_share_PRIVILEGED`), and so
         does the figure
       - the detector's bootstrap uses every replicate, and its paired share skips undefined entries
       - the kit's acceptance record holds shares, not counts
       - the test run checks the pilot's artifacts against its manifest
       - the pilot record gives each candidate's projected minutes and whether it meets the precision rule, and flags a
         cap that no candidate fits
  - **Tests:** 46 pass in one run. New among them:
    - L3's pair trial: a positive control where a large state shared by both partners splits every per-anchor pair
      (one partner wins, one loses) while every pair-level trial is won; agreement with the definition on cosine and
      on negative-MSD similarities; an exact tie when one sensor's inputs are identical; NaN never counted as a loss
    - the summary helpers: undefined trials and masks, the constant predictor, the replay check, the pilot rule
    - the two K3 tests above
  - **Smoke evaluation (b),** 2 scenes on the local smoke network, then its `--verify`: kit accepted, replay difference
    0.0. Recomputed by hand from the raw metrics, L3 (pair-level), its per-anchor secondary, the informative-pair L3
    and both constant predictors equal the summary's values. A quarter of the partner sequences in these smoke scenes
    had bit-identical sonar inputs, and their pair trials tie at exactly 0.5 for both the trained and the untrained
    weights. Every primary is undefined at 2 scenes, as expected; nothing is interpreted.
- **2026-12-07: smoke e, the last smoke before the freeze.** Status: the training and evaluation code are final.
  - **Staged fresh** with the current code pins (the kit edit changed them). The probe matched the Mac (episodes,
    coverage map, initial weights), and the remote generation was identical.
  - **The kill test** for detached runs:
    - The local client was killed (SIGKILL) the moment the first seed's "attempt 1 on NVIDIA L4" line arrived. By then
      `train_all_remote` had been triggered.
    - Both seeds' "done" lines were stamped 5.5 and 6.5 s after the kill. Both checkpoints and reports were committed
      to the volume, each seed with one attempt.
    - `--collect` assembled the record with no local client report, which is the path a sleeping Mac would leave.
      `--verify` passed: validation replay 3.1 × 10⁻⁷ against the 10⁻⁴ tolerance.
  - **Smoke evaluation (c)** on smoke e's two networks, so the multi-network path ran: kit accepted, `--verify` replay
    difference 0.0, and the hand check from the raw metrics matched the summary. About 19 s per scene with two
    networks. Every primary is undefined at 2 scenes; nothing is interpreted.
  - The runner now points its smoke mode at smoke e. Smoke evaluations a and b no longer verify, by design: their
    settings pin the runner's earlier hash.
- **2026-12-07: the protected snapshot, the training freeze and the training.** Status: the three SharedLatentNet
  networks are trained on Modal and verified on the Mac.
  - **Snapshot:** `protected_sha256_before_stage_9_2.json`, 2,596 files of Stages 7 to 9.1. It leaves out this
    roadmap, this log and every 9.2 file.
  - **The training protocol** was frozen at 21:32 EST (sha256 `8bf95f23…`). The staged settings equal it, and the probe
    on the full inputs matched the Mac (episodes, coverage map, initial weights).
  - **The remote generation differed from the Mac's,** in the sonar arrays only. The camera frames and masks, the
    conditions and the positions were identical, as were the probe's episodes and every smoke set.
    - A likely cause is platform floating point in the sonar renderer (Linux x86_64 against the Mac's arm64): rare
      last-bit differences that change a stored value only occasionally. This was not investigated further, because
      the protocol does not depend on it.
    - As the frozen protocol prescribes, the Modal copy was discarded. The Mac's arrays were exported, hashed to Stage
      9.1's digests and uploaded (5.7 GB). Each training call re-hashed them against the same digests before training.
  - **Training:** three seeds in parallel on NVIDIA L4s, about 12.5 minutes, each at its first attempt, with TF32 off
    and cuDNN deterministic. The Mac client stayed connected throughout. Selected epochs: 14, 15 and 15 of 15, so the
    validation objective was still falling at the end of the fixed recipe. The recipe stays as frozen.
  - **The training verify on the Mac passed:**
    - the data regenerated and are Stage 9.1's (K6)
    - the loss scales reproduced exactly, the initial weights regenerated on the CPU, and the selection replayed
    - the Modal reports agree with the checkpoints
    - the selected weights re-score on MPS within 9.6 × 10⁻⁹ of every recorded validation score (tolerance 10⁻⁴)
    - all 2,596 protected files are unchanged
  - **The runner's last changes before the pilot,** which pins its hash:
    - `training_run` is now compared between the pilot and the test run, like every other non-mode field
    - the L1 and L2 pilot floors dropped from 2% to 0.1% of the constant predictor's error. A floor that is large
      against the effects would pick the smallest scene count exactly when the effects are smallest; with a small one,
      a pilot without a clear effect falls through to the largest count within the cap
    - the pilot folder is named for the day it ran
    - the report prints three significant figures (L1 and L2 effects are small in absolute terms) and adds the
      agreement references and the detector
    - a pilot-mode build and a test-mode build with a stub pilot record differ only in the mode fields
- **2026-12-07: the power pilot and the protocol freeze.** Status: `protocol.json` is frozen; the single test run is
  next.
  - **The pilot** (`results/stage_9_2/pilot_20261207`, 22:07–22:17 EST, pilot smoke seeds, MPS): 24 scenes and 8
    metamer pairs per kind, at 21.0 s per scene, so every candidate fits the cap. L1–L3 meet the precision rule at
    every candidate, and the rule gives the smallest: 48 test scenes. L4 and L5 are undefined at 8 pairs, by design.
  - **Its verify passed:** 14 artifacts, the summary rebuilds, all 24 scenes' data regenerate, the two-scene replay
    differs by 0.0, the metamers regenerate and the kit is accepted, and the 2,596 protected files are unchanged.
  - **The advisor's check before the freeze:**
    - the 9.2 unit tests, rerun with the pilot on disk: 46 pass
    - the metamer budget: up to 4,000 candidates per kind and direction; at the pilot's acceptance shares, 64 pairs
      per kind need at most about 230
    - two pilot observations are recorded in `PROTOCOL.md` before any test data existed. The validity check is expected
      to fail at every candidate size, so a failure reads "not shown non-inferior", never "inferior". The metamer
      controls flagged as often as the blind encoding. Neither changed a rule.
  - **Frozen:** `research/stage_9_2/protocol.json` at 22:24:49 EST (sha256 `3dc517b1…`). `PROTOCOL.md` was written
    right after it and before the test run (sha256 `a8ed51fa…`).
- **2026-12-07: the single test run.** `results/stage_9_2/20261207_shared_test_v1`, 22:25–22:45 EST on the Mac (MPS):
  48 scenes and 64 metamer pairs per kind, kit accepted. The SHA-256 of its `artifact_sha256.json`, recorded right after
  the run: `f15e3614…`. Its `--verify` is next.
- **2026-12-07: the test run's verify, the results, the final checks and the README.** Status: Stage 9.2 is complete.
  - **The verify passed:** 13 artifacts, the summary rebuilds, all 48 scenes' data regenerate bit for bit, the
    two-scene replay differs by 0.0, the metamers regenerate, the kit is accepted, the verdicts are the same, and the
    2,596 protected files are unchanged.
  - **The primaries** (SharedLatentNet at the nominal pair; all five decided):
    - L1, camera → sonar, matched − partner camera on the acoustic footprint: −0.00522 [−0.00604, −0.00451]
    - L2, sonar → camera, matched − partner sonar on camera-valid box pixels: −0.00785 [−0.00862, −0.00716]
    - L3, trained − untrained pair-level agreement of the shared state: +0.374 [0.342, 0.407]
    - L4, camera metamers: +0.297 [0.203, 0.391], but the pre-registered qualifiers leave it not separable from
      object size
    - L5, sonar metamers: +0.344 [0.250, 0.422]; by the qualifiers it flags the edited member, and not by object size
      alone
  - **The validity check holds:** occupancy is non-inferior to FusionNet's with both sensors, camera only and sonar
    only. The pilot's projection that it would fail, recorded in `PROTOCOL.md`, was wrong.
  - **Secondaries worth carrying forward:**
    - decoded occupancy from separately formed beliefs matches recordings as well as the shared state does
    - the shared state carries camera evidence forward over frames but not sonar evidence (first-k reveals)
    - the mismatch detector is weak (AUROC 0.70 and 0.62)
  - **The final checks** (`research/stage_9_2/final_checks.log`, with `--skip-earlier`) pass: the 46 unit tests and
    the training, pilot and test verifies, with the 2,596 protected files unchanged. The chained Stage 7–9.1 checks
    stay deferred.
  - **Written:** `research/stage_9_2/README.md`, with the claims table. ROADMAP and this log are updated. The seed
    checks were rerun after these documents were written.
