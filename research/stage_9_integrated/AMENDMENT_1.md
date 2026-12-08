# Amendment 1 to the integrated Stage 9.3–9.8 protocol

**Written on 2026-12-08, after the first confirmatory test run failed and before any confirmatory outcome existed.**
That run wrote no result, and nobody saw one. This amendment is read together with `PROTOCOL.md`, which is unchanged.
The new frozen settings are in `protocol_v2.json`. The first freeze, `protocol.json`, is kept and never overwritten.

## 1. What happened

- **The run:** the single test run under `protocol.json` (sha256 `21042712…`) started at 04:37 EST, into
  `results/stage_9_integrated/20261208_integrated_test_v1/`. The settings were 32 scenes and 64 metamer pairs of each
  kind.
- **The failure:** about 33 minutes in, after scenes 0–13 had finished, a worker raised
  `ValueError: zero-size array to reduction operation maximum which has no identity`, and the run stopped.
  - The error came from the cross-modal prediction step of one test sequence (`engine_outputs`).
  - The camera-only belief had ended with no hypothesis. `Belief.forecast` called `Belief.top_rows`, which took a
    maximum over the empty support.
- **What exists of the run:** `execution.log` (the start line and one timing line per finished scene) and
  `settings_used.json`. The per-scene results were held in memory and were lost. The full output, with the traceback,
  is in `test_v1_failed_stdout.log`. The folder is kept as the record of the failure.

## 2. The cause

**The gap was in the pinned engine code.** An empty support is a legitimate state, and the engine already handled it
everywhere else:
- `occupancy_map` and `occupancy_maps` return 0, the empty scene.
- `pose_information` returns no information for every pose, so the pose choice falls to the public tie order.
- `weights`, `observe`, `inject`, `lineage_trace` and the runner's `support_summary` guard it.

`top_rows` and `forecast` did not. No smoke, pilot or unit-test sequence had produced an empty camera-only support, so
nothing had exercised the gap.

## 3. The fix

**Engine** (`src/underwater_world_belief.py`):
- `top_rows` returns two empty arrays when the belief holds no hypothesis.
- `forecast` on an empty support predicts the empty scene, the convention `occupancy_map` already applied:
  - occupancy 0
  - per pose, the sonar bin distribution of an empty scene's region codes
  - no camera prediction (zeros), while the mask is still extrapolated from the public masks
- On a non-empty support, both functions are unchanged. A one-off check found the pre-fix and fixed `top_rows` and
  `forecast` bit-identical on 27 non-empty forecasts: three arrival patterns, three hypothesis counts, and forecasts
  ahead, frozen and over the whole sequence.

**Recording** (`experiments/stage_9_integrated.py`), so the report can say how often the convention applied:
- **Support sizes:**
  - every engine cell's final support (`final_support` in each sequence record)
  - the joint run's support at every step (`support_by_step`)
  - the two camera-only beliefs of the cross-modal step, the sequence's own and the partner's
  - each injection cell's source belief (`injected_support`)
  - each metamer run's committed support (`commit_support`)
- **A new descriptive secondary, `secondary.empty_support`,** gives the shares that are empty:
  - per cell, at the last frame (`by_cell`)
  - the two cross-modal beliefs
  - the joint belief at the forecast frame (`engine_at_forecast_frame`)
  - the injected source beliefs (`injected`)
  - the metamer commits, per kind (`metamer_commit`)
- **Two restricted estimates,** added after the new pilot showed how often supports are empty (section 5), on pilot
  data only:
  - **`secondary.metamers_with_non_empty_commits`:** R1–R4 recomputed over only the pairs whose every run committed at
    least one hypothesis, with the share of pairs kept. This is revision of a held belief, without the pairs where the
    second sensor builds a belief from none.
  - **`secondary.active.<protocol>.non_empty`:** the eig contrasts recomputed over only the sequences where every
    policy's belief ends holding a hypothesis, with their share. An empty support gives every policy the same maps.
- **The cross-modal secondary gains a restricted estimate,**
  `secondary.cross_modal_camera_to_sonar.both_beliefs_non_empty`. It gives the same matched, partner and
  matched − partner scores over only the sequences where both camera-only beliefs hold a hypothesis, with their share.
  The pooled estimate over every sequence stays as frozen. The reason is in section 4. The choice was made here,
  before any outcome existed, so neither estimate is chosen after the fact.
- The settings carry `"version": 2`, an `"amendment"` entry pointing here, and the convention under
  `protocols.empty_support`.

**Nothing else changed.** The primaries, contrasts, regions, bootstrap, floors, verdict and wording rules, the pilot
rule, the seeds and every checkpoint are as frozen in `protocol.json`.

## 4. What the fix touches in the results

- **No primary changes.** R1–R6 read occupancy maps, surprises, lineage traces and supports. Those code paths already
  handled an empty support, and their outputs are the same before and after the fix.
- **Where the shares change how a primary is read, they are reported with it:**
  - **R1–R3:** a metamer run whose commit is empty is building a belief, not revising one (`metamer_commit`).
    **R1–R4 are read with their restricted estimates.** A primary's verdict is the frozen one, from every pair. But
    where the restricted estimate over non-empty commits shows no improvement, the report says the effect comes from
    building beliefs, not from revising them.
  - **R5:** a camera-only belief that ends empty predicts the empty scene at the last frame (`by_cell`).
  - **R6:** an empty injected source is not a wrong belief (`injected`).
  - **R4:** the pairs it leaves out for want of a surprise already appear as its `pairs` count.
- **Two secondaries were the crash sites and are now defined:**
  - **The cross-modal prediction (camera → sonar).** A sequence whose camera-only belief ends empty is scored as
    predicting the empty scene's sonar. That score is real (the empty scene is the engine's prediction). But there,
    matched − partner compares "the camera found nothing" with "the camera found the other shape", not two found
    objects. Both estimates are therefore reported: the pooled one, with the shares of empty beliefs as its context,
    and the one restricted to sequences where both beliefs hold a hypothesis. Neither replaces the other.
  - **Imagination.** A joint belief that is empty at the forecast frame forecasts the empty scene and no camera frame.
    Its share is `empty_support.engine_at_forecast_frame`.

## 5. The checks, all run before the re-freeze

1. **An audit of the failure's class.** Every reduction over hypothesis-indexed arrays or per-pair lists was read in
   the four `src/underwater_world_*` modules and in the runner's metamer task, detection, lineage, injection-trace and
   summary functions. Each is guarded, or unreachable with no hypothesis: `_prune` and `_freeze` run only on a
   non-empty support, `inject` and the worst-inheritance rule check the count, `largest` and `detection` skip `None`,
   and `finite_mean` takes empty lists. The fix covers the only two unguarded functions, `top_rows` and `forecast`.
2. **Blocking unit tests** (`tests/test_stage_9_integrated.py`), 11 new:
   - **`EmptySupport` (4):** on an empty belief, `top_rows`, the weights and maps, the forecast in both variants (the
     empty scene, with the mask from the public masks), the pose choice and the lineage. Also an injection from an
     empty source belief, followed by every later step.
   - **`EmptySupportEndToEnd` (7):** the sequence's own camera-only trunk pass is emptied, so no frame anchors and
     nothing is proposed. The support is asserted empty. Then the following must complete:
     - `engine_outputs` and the PRIVILEGED oracle cells
     - `score_sequence`, with a finite cross-modal score equal to the empty scene's
     - the pose choice on empty supports, which falls to the public order
     - a camera pair whose commits are emptied
     - a sonar pair whose beliefs never hold a hypothesis: every surprise is `None`, and R4 is "undefined", not an
       error
     - an empty joint belief's coverage and forecast scores
     - the summary, built on the superseded pilot's saved records with these records injected, including both
       cross-modal estimates
   - **With the pre-fix `top_rows` and `forecast` patched in,** the end-to-end class fails in its set-up with the v1
     run's exact error, and the forecast and `top_rows` tests fail with it.
   - **With the fix,** the full campaign suite passes: 56 tests, 114 s.
3. **Recalibration:** `results/stage_9_integrated/20261208_calibration_v3`.
   - Needed because `check_inputs` refuses a calibration fitted with other engine code.
   - Calibration never calls the changed code: it streams without a forecast frame. So v3 must equal v2 apart from
     the recorded hashes.
   - **Two earlier v3 attempts were stopped just after their table fits.** Each time, the runner gained recording
     that the attempt's runner copy (`runner_at_calibration.py`) would have lacked:
     - The first attempt started at 05:34 and was stopped at about 05:40, for the restricted cross-modal estimate.
     - The second started at 05:44 and was stopped at 05:46, for the forecast-frame, commit and injected support
       records.
     - Restarting keeps `runner_at_calibration.py` equal to the runner that is frozen.
     - Both stopped attempts' logs are kept in `calibration_v3_stopped_attempts.log`. The completed attempt used the
       same folder name.
   - **Result** (the completed attempt, 05:51–06:01 EST): `calibration.json` equals v2's except in the three fields
     expected to differ:
     - the recorded hash of `src/underwater_world_belief.py` (the other three engine hashes are equal)
     - the runner hash
     - the run time

     The sonar tables are bit-identical to v2's (same file hash). So are every grid point's objective, the choices,
     the margin prior and the reliability coefficients. The kept `runner_at_calibration.py` is byte-identical to the
     runner as frozen.
4. **The new power pilot, `results/stage_9_integrated/pilot_20261208_b`** (06:02–06:18 EST, the pilot seeds).
   - **It reproduces the superseded pilot exactly:**
     - every raw array, bit for bit
     - every sequence record and metamer entry, apart from the new support records and the process times
     - every summary value, apart from the new entries and the process times
   - **It recommends 32 scenes again,** for the same reason: the largest candidate within the time cap, with the
     precision rule not met. It projects 92.0 minutes.
   - **Its empty shares,** on pilot data:

     | belief | empty share |
     |---|---|
     | camera-metamer commits | 25% (2 of 8 pairs, both members) |
     | double-metamer commits | 6.25% (one camera-first pair) |
     | sonar-metamer commits | 0 |
     | active runs, sonar-led protocol (`camera_first3`) | 19.8% of sequences, the same for every policy |
     | everything else, including both cross-modal beliefs, the joint belief at the forecast frame and the injected sources | 0 |

     - **Why the sonar-led runs are empty for every policy:** in the active runs, only the camera-only trunk pass
       proposes. Where its first three frames never anchor, no ping can add a hypothesis, whatever its pose.
     - **What the empty commits do to R1:** in the two camera pairs with empty commits, the sonar builds the belief.
       The disfavoured members' errors fall from 1,008 to 149 and from 540 to 93 (squared error summed over the
       difference pixels and frames). The other members' rise from 0 to 14 and 11. Those pairs carry part of the
       pilot's R1, which is why the restricted estimates were added.
5. **The restricted estimates, then a second new pilot: `results/stage_9_integrated/pilot_20261208_c`.**
   - **The change:** the restricted estimates live in the summary and the runner's settings text, and the pilot
     constant moved, so `pilot_20261208_b` is superseded. It is kept.
   - **The calibration is not refitted.** Its `runner_at_calibration.py` differs from the frozen runner in exactly
     three places, none of which calibration calls (30 lines added, 3 removed): the summary, one settings description
     and the pilot constant.
   - The campaign suite passes (56 tests) with assertions on both estimates.
   - **Result** (06:22–06:40 EST): pilot c reproduces pilot b exactly. That covers every raw array, record and metamer
     entry, and every summary value apart from the two new estimates and the process times.
   - **It recommends 32 scenes,** the largest candidate within the cap (precision rule not met), projecting 95.0
     minutes.
   - **Its restricted estimates,** on pilot data:

     | estimate | pairs or sequences kept | estimate (95% interval) |
     |---|---|---|
     | R1, non-empty commits | 6 of 8 camera pairs | −0.244 (−0.282, −0.175) |
     | R1, all pairs (the pilot's primary) | 8 | −0.279 (−0.344, −0.215) |
     | R3, non-empty commits | 7 of 8 double pairs | −0.010 (−0.014, −0.004) |
     | R4, non-empty commits | 14 pairs | 0.357 (0.143, 0.571) |
     | the active contrasts, sonar-led protocol (`camera_first3`) | 80.2% of sequences | per contrast in the summary |

     The restricted estimates keep every sonar pair and every sequence of the designed active protocol
     (`camera_all`). So R2 and the `camera_all` contrasts equal their unrestricted versions.
   - **Its `--verify`** passed at 06:44 EST (`pilot_c_verify.log`). It checked the artifacts, settings, code and
     inputs, recomputed the summary, and checked the metamer pair set, re-running the first pair of each kind. It also
     replayed one scene: the engine and records bit for bit, the networks within 10⁻⁶.
6. **The re-freeze:** `protocol_v2.json`, written by `--write-protocol` once this amendment was complete up to here.
   The sha256 of `protocol_v2.json` and of this file at that moment are in `research/stage_9/PROGRESS.md`. From then
   on, this file only gets dated notes appended at its end.

## 6. The same test seeds, and why

**The re-run uses the frozen test seeds unchanged.**
- The failed run wrote no outcome, and none was seen. Its scenes were held in memory and lost. Its log holds only
  timing lines, so nothing about the test results can have informed a choice.
- **The failure revealed one fact about the test data:** at least one test sequence leaves the camera-only belief
  empty. The fix does not depend on it. The convention is the one `occupancy_map` already applied, written before
  any re-run. The only addition is the recording that reports how often it applies.
- **New seeds would cost the pre-registered test set and gain nothing.** The seeds are still fresh: no development,
  smoke or pilot step has used them.

## 7. Superseded and kept

| artifact | status |
|---|---|
| `research/stage_9_integrated/protocol.json` | the first freeze; superseded by `protocol_v2.json`, kept |
| `research/stage_9_integrated/PROTOCOL.md` | unchanged; read with this amendment |
| `results/stage_9_integrated/20261208_calibration_v2` | fitted with the pre-fix engine code; `check_inputs` now refuses it; kept |
| `results/stage_9_integrated/pilot_20261208` | ran the pre-fix code and no longer verifies against the current code; kept. The unit tests read its saved records as an input-format fixture |
| `results/stage_9_integrated/pilot_20261208_b` | the fixed code before the restricted estimates; identical results; superseded by `pilot_20261208_c`, kept |
| `research/stage_9_integrated/calibration_v3_stopped_attempts.log` | the two stopped calibration starts (section 5) |
| `results/stage_9_integrated/20261208_integrated_test_v1` | the failed run: the failure record, kept |

## 8. What no longer runs

**`--smoke` is refused.**
- **Why:** `check_inputs` compares a calibration's recorded engine hashes in every mode. The smoke calibration
  (`smoke_calibration_20261208_c`) was fitted with the pre-fix engine code, and the runner's `SMOKE_CALIBRATION_RUN`
  still names it.
- **What still works:** the unit tests load that calibration directly (`sequence_init`), not through `check_inputs`.
  Its tables and coefficients are valid for them, because calibration never calls the changed code.
- **Re-enabling it** would need a new smoke calibration and a changed runner constant, which would supersede
  `protocol_v2.json`. It is left as is and listed as a known defect.


## Notes after the re-freeze

- **2026-12-08, 08:22 EST: the test run under `protocol_v2.json` finished and verified.** It is
  `results/stage_9_integrated/20261208_integrated_test_v2`; the results are in `README.md`.
  - **The case that stopped the first run occurred and was handled.** 0.6% of the camera-only beliefs, and so of the
    cross-modal predictions, ended empty and predicted the empty scene. No forecast frame and no injected cell ended
    empty.
  - **The other empty shares on the test:**
    - 3.1% of the camera-metamer commits (25% in the pilots)
    - 5.5% of the double-metamer commits
    - 9.0% of the `camera_first3` active sequences (about 20% in the pilots)
  - **The restricted estimates:** R1 −0.260 over 62 of 64 camera pairs, R2 unchanged over all 64 sonar pairs, R3
    +0.0055 over 57 of 64 double pairs, and R4 0.698 over 126 pairs. By section 4's reading rule, R1 and R2 are
    therefore not only beliefs built from none.
