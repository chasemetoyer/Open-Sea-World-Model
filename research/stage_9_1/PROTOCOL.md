# Stage 9.1 protocol: multimodal fusion baselines

**Status: FROZEN.** Written before any test data of this study existed. `protocol.json` was frozen at 12:43:14 on
2026-12-01 (sha256 `6ea4de26…`), after the power pilot and before the single test run. There are two freezes:
1. **`training_protocol.json`**, 10:45:40 on 2026-12-01 (sha256 `80fcbdf2…`), before any FusionNet training. It pins:
   - `src/underwater_fusion.py` and `experiments/stage_9_1_train.py`
   - the data, the recipe, the missing-sensor encoding and the selection rule
2. **`protocol.json`.** The runner refuses to run if its settings differ from this file. It pins the SHA-256 of:
   - **the analysis code:** `src/underwater_fusion.py`, `src/underwater_fusion_kit.py`, `experiments/stage_9_1.py` and
     `experiments/stage_9_1_train.py`. The runner also checks, at every settings build, that the training code still
     hashes to the training protocol's pins.
   - **every frozen input:**
     - the Stage 7.7C and 7.7E calibrations and the optical checkpoints
     - the Stage 8.2 networks, the Stage 8.3 `memory_fit.json`, the Stage 8.2 dataset digests and the Stage 8.4 training
       artifacts
     - the Stage 9.1 training protocol, its artifact manifest, `constants.json` and the three FusionNet checkpoints
   - **the protected-file snapshot** `research/stage_9/protected_sha256_before_stage_9_1.json`: 2,448 files, all of
     Stages 7 and 8
   - **the power pilot's `pilot.json` and artifact manifest.** The test scene count and the pooling weights are read from
     `pilot.json`, so no code changes between the pilot and the test run.

**Authorization.** The user approved the Stage 9 plan on 2026-12-01: "Yes, start 9.1".
- The design is Stage 9.1 in `research/stage_9/ROADMAP.md`.
- Not authorized: paid compute, and commits unless the user asks.

## Question

Does combining the camera and the sonar beat either sensor alone? And does the gain come from scene-specific evidence
rather than from pooled priors? Neither sensor is assumed to be better, and every contrast is two-sided.

## Systems (public inputs only)

**FusionNet** (primary): three networks, from seeds `FUSION_SEEDS_9_1` of the frozen training run.
- **Architecture:** the Stage 7.2 PerceptionNet design (imported unchanged) with an 8-channel first layer.
- **Inputs:**
  - camera RGB, zero under the strip, and the validity mask
  - sonar mean, max and min (`sonar_features`) and the coverage map
- **Missing encoding:** a missing camera frame has zero RGB and an all-false mask; a missing ping has zero features and
  zero coverage. The south pose's coverage is 1.0 on every tile pixel, so the coverage plane is an exact presence flag.
- **Training:**
  - **data:**
    - the sonar half is Stage 8.4's broad experience exactly (hash-checked)
    - the camera half is the same latents rendered with the Stage 7.2 training optics
  - **recipe:** the Stage 7.2 recipe, with one missing-sensor pattern drawn per episode and epoch
  - **selection:** the lowest mean of three validation box Briers (both sensors, camera only, sonar only)

**FusionNet encodings,** per sequence:

| encoding | camera | sonar |
|---|---|---|
| fusion | true | true, at each of the 9 condition pairs |
| fusion_camera_only | true, at each optical condition | missing |
| fusion_sonar_only | missing | true, at each acoustic condition |
| fusion_partner_sonar | true | the same scene's other shape: same trajectory, strip and draws |
| fusion_partner_camera | the partner's | true |
| fusion_cross_sonar | true | the same family and shape slot of the next test scene, (i + 1) mod N |
| fusion_cross_camera | the next scene's | true |
| fusion_sonar_last{k}, k = 1, 3, 6 | true | the last k pings only |
| fusion_camera_last{k}, k = 1, 3, 6 | the last k frames only | true |

The mismatch and reveal encodings are run at the nominal pair. FusionNet is batched one encoding group at a time, in a
fixed order, so replays reproduce on MPS.

**Frozen single-sensor references,** called through the exact Stage 8.5 replicas:
- the Stage 7.7E optical arbiter and the bare Stage 7.7C optical broad network (`v2_broad`)
- the Stage 8.4 acoustic arbiter and the bare Stage 8.4 broad network
- the acoustic replica receives placeholder privileged inputs. Its arbiter and broad outputs do not read them: a unit
  test checks this, with a positive control on `library_perfect`.

**Late fusion over the two arbiters,** per arbiter pair:
- **product:** logits added. This counts a shared prior twice.
- **prior_corrected_product:** logits added minus logit(`prior_box`), where `prior_box` is the mean box occupancy of the
  training experience (0.190). It is a crude one-number correction, labelled as such.
- **pooled:** sigmoid(w_o logit p_o + w_a logit p_a + c), with the weights fitted on the power pilot and used unchanged
  in the test run.
- **gated_public:**
  - where the camera sees now (its validity mask), the optical arbiter
  - else, where the frozen Stage 8.3 reader has evidence now, the acoustic arbiter
  - else, pooled
- **PRIVILEGED bounds, never inputs:**
  - `gated_cells`: gated_public with the true acoustic evidence
  - `oracle_select`: per pixel, the better arbiter

## Scenes, conditions, regions

- **Scenes:** as Stage 8.5, on the fresh `TEST_SEED_9_1` and `TEST_SHAPES_SEED_9_1`: eight families × 2 shapes × 12
  frames, south pose.
- **Conditions:** optical clean, low and high × acoustic clean, standard and degraded. The nominal pair is optical low,
  acoustic standard.
- **Regions:** evaluator-only, the Stage 8.5 bins (camera temporal × sonar temporal × class × range band, inside the
  dilated box), plus one more:
  - `camera_not_yet`: every box pixel the camera has not seen so far, covering new information, sonar memory and prior
    only
  - reveal contrasts score the last frame (frame 11) only

## Metrics and statistics

- **Brier:** plain Brier, ratio of sums over families, shapes, frames and scenes. Each pixel's squared error is averaged
  over the three instances.
- **Intervals:** a scene bootstrap with 2,000 replicates, 95% percentile, seed `BOOTSTRAP_SEED_9_1`.
- **Verdicts:** undefined with pixels in fewer than 10 scenes, or with fewer than 99% of replicates defined (as in 8.5).
- **ECE:** 10 equal-width bins, at the nominal pair, for FusionNet's three main encodings, both arbiters and the four
  late rules. Regions: box, `camera_not_yet` and prior only. Each ECE carries a scene-bootstrap interval.

## Contrasts and verdicts

**Primaries** (FusionNet at the nominal pair, two-sided):

| rule | contrast | pixels | negative means | positive means |
|---|---|---|---|---|
| U1 | both sensors − camera only | box | both sensors better | camera only better |
| U2 | both sensors − sonar only | box | both sensors better | sonar only better |
| U3 | matched − partner-mismatched sonar | `camera_not_yet` | matched sonar better | partner sonar better |
| U4 | matched − partner-mismatched camera | camera advantage | matched camera better | partner camera better |

**Wording rule** (frozen):
- U1 and U2 are like for like inside one model. They show what each sensor adds there, not that fusion beats the best
  single-sensor system; the V contrasts address that.
- U3 and U4 isolate scene-specific shape evidence.
- A gain that survives mismatch is pooled prior, not evidence.

**Secondaries** (120, for 124 contrasts in all):
- **the mismatch ladders:** removed → cross-scene → partner → matched, for the sonar on `camera_not_yet` and for the
  camera on camera advantage
- U1–U4 by pixel class and by family
- **validity:** V1, FusionNet camera only against the frozen optical broad network; V2, sonar only against the frozen
  acoustic broad network (both on the same experience)
- **external:** FusionNet and pooled against each frozen arbiter, on the box, the four Stage 8.5 primary regions and
  `camera_not_yet`
- **late rules:** each rule against pooled; early against late fusion; the PRIVILEGED bounds
- the condition grid
- the reveal curves at the last frame
- no multiplicity correction

## Kit acceptance, in the run

The run builds a fresh metamer set on `METAMER_SEED_9_1` and `METAMER_SHAPES_SEED_9_1`: 32 pairs per kind.
- **Rules:** `src/underwater_fusion_kit.py` `metamer_pair`.
- **Draws:** `draw_scene(metamer_seed, i, CARDINAL_VELOCITIES, fraction)`. The fraction is 0.40 for camera and double
  pairs, and the test rotation (0.10, 0.25, 0.40) for sonar pairs.
- **Bases:** for even i, the familiar square and triangle on the 20 px canvas; for odd i, held-out grammar shapes (never
  a library or validation shape).

| | criterion |
|---|---|
| K1 | every pair's packets of its target sensor(s) are bit-identical in every public field, in all three conditions. The camera's fields are frames, masks and times; the sonar's are images, ranges, bearings, times, pose and tile fraction. |
| K2 | the other sensor differs at the nominal condition for ≥ 90% of camera and sonar pairs |
| K3 | FusionNet's outputs are bit-identical on both members wherever its inputs cannot see the edit: camera only for camera pairs, sonar only for sonar pairs, both sensors for double pairs |
| K4 | unit tests: the encodings, the packers, partner sequences sharing the draw |

- If K1–K3 fail, the run records it and the metamer secondaries are not interpreted. U1–U4 do not use the metamers.
- **Metamer secondaries:** pair-level Brier on the difference pixels, with a pair bootstrap. They cover FusionNet with
  both sensors against the blind encoding, overall and by member (original, edited).

## Power pilot

Run on the pilot smoke seeds: 24 scenes and 8 metamer pairs per kind.
- **Candidates:** 48, 96, 144, 192 and 240 scenes, with a 120-minute cap.
- **Precision rule:** all of U1–U4 must meet it.
  - **Eligibility:** a primary qualifies only if it has a defined verdict at the pilot: pixels in at least 10 pilot
    scenes, and at least 99% of the replicates defined.
  - **Threshold:** its half-width × √(24 / N) must be at most max(0.25 |estimate|, 0.002).
  - **Why the guard:** a primary with pixels in only one scene has a degenerate bootstrap half-width and would otherwise
    pass trivially. This guard was added before the pilot, after a pre-pilot design check, and is unit-tested with a
    positive control.
- **Choice:** as in Stage 8.5.
- **Pooling:** the pilot also fits the pooling weights on every 8th box pixel at the nominal pair, across all three
  arbiter pairs. In the pilot itself, the pooled and gated cells use the placeholder weights (1, 1, 0).

**The pilot as run** (`results/stage_9_1/pilot_20261201`, 12:18–12:40, pilot smoke seeds). Its verify passes: every
scene's data regenerate, the replay difference is 0.0, the pooling rows are replayed, and the protected files are
unchanged.
- **Timing:** 54.6 s per scene.
  - Within the cap: 48 scenes (44 min) and 96 (87 min).
  - 144 scenes would take 131 min.
- **Each primary in the pilot:**

  | primary | scenes with pixels | half-width at 24 scenes | meets the rule at 96 scenes |
  |---|---|---|---|
  | U1 | 24/24 | 0.0131 | no |
  | U2 | 24/24 | 0.0096 | yes |
  | U3 | 11/24 | 0.0202 | yes |
  | U4 | 24/24 | 0.0074 | yes |

  U3 is just above the guard's 10 scenes; the 96 test scenes should give it pixels in roughly 44.
- **Choice:** no candidate within the cap meets the rule for all four, so the rule gives the largest within the cap: **96
  test scenes**. The cap binds, as precommitted.
- **Pooling weights:** (w_o, w_a, c) = (0.661, 0.965, 0.257), fitted on 676,914 pixels.
- **Kit:** accepted on the pilot's metamers (camera 8 of 33 tried, sonar 8 of 8, double 8 of 29), with K1–K3 holding
  for every pair.
- **What did not change:** no rule was changed after the pilot. The pilot's own pooled and gated cells used the
  placeholder weights, so its late-fusion and external numbers are not cited anywhere.

## Integrity

- **Seeds:**
  - fresh, scanned in both directions
  - the strict identifier scan skips the protected snapshot and the chained `.earlier*` logs by design
  - no earlier seed literal in any Stage 9.1 file
- **Runs:**
  - one test run; restarts keep their mode
  - `--verify` checks:
    - the artifacts
    - the settings, against the code
    - the summary, rebuilt from the raw sums
    - every scene's data, regenerated bit for bit
    - a replay of two scenes, within a relative difference of 1e-6 (for the pilot, including those scenes' pooling-fit
      rows)
    - the metamer set and its checks, regenerated
    - the protected files
  - **Not replayed:** FusionNet's outputs on scenes beyond the first two. Their inputs regenerate bit for bit, and the
    checkpoints are hash-pinned.
- **Device:** MPS is required for the pilot, the test run and their verifies.

## Deviations from the roadmap design

1. **U3's region is all camera-not-yet pixels.** It includes sonar memory, not only new information and prior only.
2. **Reveal curves score the last frame only.** The frozen arbiters' reveal curves are deferred, because they never saw
   missing pings.
3. **The metamer analysis is FusionNet-only in 9.1.** The frozen optical pipeline takes scene indices, not custom
   latents. The frozen systems' metamer behaviour belongs to 9.6.
4. **The pooling weights are fitted on the power pilot,** not on a separate validation set of scenes.

## Independent code review

The review was done by a separate agent, briefed with the design and the code, not with results.
- **What it did:**
  - reran a smoke run and its verify (`results/stage_9_1/review_smoke_r1`) and all unit tests
  - rebuilt both smoke scenes independently: its own packing, partner and cross-scene mappings and region masks, with
    the three checkpoints on MPS
- **What matched:**
  - ten FusionNet cells, to 4e-15, on the box, `camera_not_yet` and camera advantage
  - U1–U4, one ECE and one metamer contrast, recomputed from the raw arrays: all exact
  - no leakage into FusionNet or the public rules
  - the placeholders unread by the acoustic arbiter
  - the seed scans sound, and the selected epochs at their validation minima
- **Findings, all adopted before the power pilot:**
  1. **Blocking.**
     - **Problem:** the settings carried the per-kind metamer count inside the `metamers` block (8 in the pilot, 32 in
       the test). The pilot-versus-test check would therefore have rejected the pilot, and `--write-protocol` would have
       failed.
     - **Fix:**
       - the field is now only at the top level, among the mode fields
       - the comparison is a pure function (`settings_mismatch`)
       - the settings of a mode are built by `mode_settings`
       - a unit test checks that pilot and test settings differ only in mode fields, with a positive control
  2. **Pooling rows.** Verify now regenerates the pilot's pooling-fit rows for the replayed scenes. The rows per scene
     are stored in the raw metrics.
  3. **The training script** was pinned neither by the analysis code nor by the snapshot. It is now in `ANALYSIS_CODE`,
     and the runner checks the training protocol's code pins at every settings build.
  4. **The wiring was untested.** The per-sequence wiring is now split into public functions and `privileged_outputs`,
     the only reader of the truth. A unit test on a real unit-test scene shows two things:
     - perturbing every evaluator-only input (the true acoustic regions and outcomes, and the latent's private fields)
       leaves FusionNet and every public cell bit-identical
     - the PRIVILEGED cells change, which is the positive control

     Unit tests now also check the partner and cross-scene mappings.
  5. **The partner assertion could not fail.** `partner_index` now checks the family, the other slot, identical
     positions and noise streams, and a different shape. A positive control catches a wrong pairing.
  6. **Over-counted tries.** The metamer search counted candidates beyond the quota. Counting now stops at the candidate
     that fills it.
  7. **K1** now compares every public packet field (`packets_equal`), not only frames, masks and images.
  8. **Precision:** the metamer squared error is now summed in float64.
  9. **Protocol wording:** this document's contrast count and external-region wording were corrected.
- **The reviewer's note on U3 power.** All of a scene's sequences share one draw, so `camera_not_yet` is nearly
  all-or-nothing per scene. The pilot's U3 `scenes_with_pixels` is reported with its scene count.

## Pre-freeze changes and disclosures (smoke and probe seeds only)

1. **The training came before the code review.** The review found no training bug, and the training verify passes.
2. **The probes:**
   - `feasibility_20261201`: metamer yield, and the 46 s timing of one scene.
   - `feasibility_20261201_b`: the yield with the corrected counting (finding 6).
   - Neither changed a rule.
3. **Superseded smoke runs.** None of these verifies against the current code:
   - `smoke_20261201_a` (the author's) and `review_smoke_r1` (the reviewer's) predate the review's changes
   - `smoke_20261201_b` followed the review's changes but came before the pilot-rule guard and the pooling-path test

   `smoke_20261201_c` is the smoke run of the final code.
4. **A pre-pilot design check** (the advisor) found no other change necessary. It led to the precision-rule guard and
   to exercising the pilot-only pooling path in a unit test.
5. **What was seen on smoke seeds.** The smoke runs' rough estimates and figures were seen, at 2 scenes, where every
   verdict is undefined. They changed no definition, region, contrast or rule.
