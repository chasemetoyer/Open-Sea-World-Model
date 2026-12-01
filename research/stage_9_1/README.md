# Stage 9.1: multimodal fusion baselines

**Status:** implemented, executed once, and the run verified. The final checks across Stages 7–8.5 are deferred at the
user's request. Which claims are scientifically supported, and how strongly, is in the completion table at the end.
- **Frozen plan:** [`PROTOCOL.md`](PROTOCOL.md), with two frozen files:
  - `training_protocol.json` (sha256 `80fcbdf2…`), frozen 10:45:40 before training
  - `protocol.json` (sha256 `6ea4de26…`), frozen 12:43:14 before the test run

  They pin FusionNet's code and training script, the analysis code, the protected snapshot and the pilot's pooling
  weights.
- **Evidence:** `results/stage_9_1/20261201_fusion_test_v1/`; the generated report is `REPORT.md`. The SHA-256 of the
  run's `artifact_sha256.json`, recorded in `research/stage_9/PROGRESS.md` right after the run, is `d8026b05…`.
- **Verified:**
  - **The test run's `--verify`** (`verify.log`):
    - 14 artifacts, and the summary rebuilds from the raw sums
    - all 96 scenes' data regenerate bit for bit, and a two-scene replay differs by 0.0
    - the metamers regenerate, the kit is accepted and the verdicts are the same
    - the 2,448 protected Stage 7–8 files are unchanged
  - **Before the run:** the training verify (`training_verify.log`) and the pilot verify (`pilot_verify.log`) pass, as
    do the 32 Stage 9.1 unit tests.
  - **After these documents were written:** the five Stage 9.1 seed checks were rerun, and they pass.
- **Not run:** the final checks, `run_all_verifies.sh`, which run every unit test and every verify from Stage 7 through
  9.1.
  - They were started at 14:16 and stopped at 14:19, during the unit tests, at the user's request. They will be run
    later.
  - The protected-file check above already shows that no earlier file changed.

## Question

Does a world model that combines the camera and the sonar infer the latent scene better than either sensor alone? Does
the gain come from scene-specific evidence that each sensor supplies and the other lacks, or only from pooling two
systems' learned priors? Sonar is not assumed to be better.

## Design in one paragraph

**Systems**
- **FusionNet (the primary system).**
  - **Architecture:** the Stage 7.2 PerceptionNet design with an 8-channel first layer.
  - **Inputs, public only:**
    - the camera's RGB frames and validity mask
    - the mean, max and min of the sonar's scan-converted image, and its coverage map
  - **A missing frame or ping** has zero data and zero mask or coverage, the same encoding in training and test.
  - **Training:**
    - on Stage 8.4's broad experience, whose sonar half hashes identical to Stage 8.4's, with the Stage 7.2 training
      optics
    - with sensor, frame and ping dropout
    - three seeds, each selected on validation
- **Late fusion** of the frozen Stage 7.7E optical arbiter and Stage 8.4 acoustic arbiter, four rules:
  - **product:** their odds multiplied
  - **prior-corrected product:** the product with one copy of the shared box prior (0.190) divided out
  - **pooled:** logistic pooling, sigmoid(w_o logit p_o + w_a logit p_a + c), with (0.661, 0.965, 0.257) fitted on
    the power pilot
  - **gated on public evidence:** the camera's answer where its validity mask says it sees now, else the sonar's where
    `EvidenceReader` has evidence now, else pooled
- **PRIVILEGED bounds,** never inputs:
  - gating on the Stage 8.5 evidence cells
  - a per-pixel oracle that picks whichever arbiter is closer to the truth

**Controls**
- **Removal:** FusionNet with both sensors, camera only and sonar only, like for like.
- **The mismatch ladder:** removed, then cross-scene, then partner, then matched.
  - cross-scene: another scene of the same family and condition
  - partner: the same scene's other shape, with the same trajectory and noise draws
- **Reveals:** only the last 1, 3 or 6 pings, or camera frames.
- **Exact metamers.**
  - **What they are:** pairs of latent scenes whose public inputs are bit-identical for one sensor (camera or sonar
    pairs) or for both (double pairs).
  - **How they are built:** a geometric edit of pixels that the sensor never sees.

**Scenes, conditions, regions and score**
- **Scenes:** 96 fresh scenes × 8 families × 2 shapes × 12 frames, south pose. The power pilot set the count, under the
  120-minute cap.
- **Conditions:** optical clean, low and high × acoustic clean, standard and degraded. The primaries use the nominal
  pair: optical low, acoustic standard.
- **Regions** are evaluator-only, inside each object's dilated box: the Stage 8.5 regions, plus camera not yet (every
  box pixel the camera has not seen so far).

  | region | camera | sonar | share of box pixels | scenes with pixels |
  |---|---|---|---|---|
  | new information | not yet | now | 6.4% | 58 |
  | sensing vs camera memory | before | now | 4.2% | 71 |
  | camera advantage | now | not now | 43.4% | 96 |
  | prior only | not yet | not yet | 9.9% | 56 |
  | both now | now | now | 30.1% | 96 |
  | camera memory | before | not now | 5.9% | 70 |
  | camera not yet | not yet | any | 16.5% | 58 |

- **Score:**
  - plain Brier as a ratio of sums
  - each pixel's squared error is averaged over three instances: FusionNet's three seeds, or three arbiter pairs
  - a scene bootstrap with 2,000 replicates
  - no multiplicity correction across the 124 contrasts

## Verdict

FusionNet at the nominal pair (optical low, acoustic standard). Negative means the first system is better.

| rule | contrast | region | first | second | difference | verdict |
|---|---|---|---|---|---|---|
| U1 | both sensors − camera only | box | 0.0181 | 0.0458 | **−0.0277 [−0.0361, −0.0203]** | both sensors better |
| U2 | both sensors − sonar only | box | 0.0181 | 0.0893 | **−0.0712 [−0.0768, −0.0659]** | both sensors better |
| U3 | matched − partner sonar | camera not yet | 0.0769 | 0.1409 | **−0.0640 [−0.0703, −0.0575]** | matched sonar better |
| U4 | matched − partner camera | camera advantage | 0.0003 | 0.2269 | **−0.2266 [−0.2302, −0.2235]** | matched camera better |

U3's region has pixels in 58 of the 96 scenes; the other three regions have pixels in all 96.

**In short** (at the nominal pair unless named):
- **Inside FusionNet, each sensor adds.**
  - Over the box, removing the sonar raises FusionNet's Brier from 0.0181 to 0.0458. Removing the camera raises it to
    0.0893.
  - Both hold in every one of the nine condition pairs.
  - Each single-sensor mode is within 0.0011 of the frozen network trained on that sensor alone.
- **On the pixels each sensor alone informs, the gain needs evidence about this scene.**
  - A sensor from another scene gives no net gain: on both ladders, it makes FusionNet worse than no sensor at all.
  - What helps is the right position and, separately, the right shape.
  - The design cannot rule out a pooled-prior benefit hidden under the harm a misleading sensor does.
- **FusionNet trusts whatever it is given.**
  - A wrong-scene sonar or camera, or a camera showing the other shape, leaves it worse than having that sensor removed.
  - It has no way to notice the conflict; that is for 9.3 and 9.6.
- **FusionNet beats each frozen single-sensor arbiter over the box, but it is not the best way to combine them.**
  - Late fusion of the two frozen arbiters is better over the box: pooled scores 0.0124 and public gating 0.0120,
    against FusionNet's 0.0181.
  - Most of the difference is on pixels the camera saw earlier, where FusionNet has nothing like the 7.7E arbiter's
    explicit memory.
- **The exact metamers answer part of the identifiability critique.**
  - Where one sensor is blind to a difference by construction, the other resolves it, with no harm to either member.
  - Where both are blind, no system built on these inputs can tell the two scenes apart.

## What the results show

**1. What each sensor adds inside FusionNet (U1, U2).** Box Brier at the nominal pair.

| | camera | sonar |
|---|---|---|
| FusionNet with this sensor only | 0.0458 | 0.0893 |
| the frozen broad network for this sensor (same experience) | 0.0447 | 0.0887 |
| FusionNet − broad network (V1, V2) | +0.0011 [+0.0003, +0.0020] | +0.0006 [−0.0007, +0.0020] |
| FusionNet with both sensors | 0.0181 | 0.0181 |

- **The comparison is like for like.**
  - V1: FusionNet's camera-only mode is slightly weaker than the frozen optical broad network. So against that network,
    the sonar's gain (U1, −0.0277) would be about 0.001 smaller.
  - V2 is inconclusive.
- **In every condition pair,** both sensors beat camera only (−0.027 to −0.034) and sonar only (−0.061 to −0.071), and
  every interval lies below 0.
  - High turbidity raises camera only to 0.0596 and FusionNet to 0.0259–0.0265.
- **By class:**
  - The sonar's gain over the camera alone is on object pixels, −0.073 [−0.098, −0.052]. On free pixels it is
    inconclusive, −0.0017 [−0.0037, +0.0005].
  - The camera's gain over the sonar alone holds on both classes: object −0.146, free −0.029.
- **By family:** all 32 family contrasts (U1–U4 in each of the 8 families) are negative, with intervals below 0. U3
  ranges from −0.011 (scale_20) to −0.132 (geometry).

**2. Evidence and prior: the mismatch ladders.** At each rung, one sensor's input is replaced and the other sensor
stays matched. The Stage 9 roadmap fixed, before the run, what each step isolates.

FusionNet's Brier at each rung, nominal pair:

| rung | sonar, on camera-not-yet pixels | camera, on camera-advantage pixels |
|---|---|---|
| removed | 0.2072 | 0.1475 |
| cross-scene | 0.3248 | 0.4429 |
| partner | 0.1409 | 0.2269 |
| matched | 0.0769 | 0.0003 |

The steps:

| step | isolates | sonar | camera |
|---|---|---|---|
| cross-scene − removed | the sensor's presence and pooled prior | **+0.118 [+0.101, +0.134]** (harm) | **+0.296 [+0.279, +0.312]** (harm) |
| partner − cross-scene | position evidence | −0.184 [−0.201, −0.165] | −0.216 [−0.232, −0.200] |
| matched − partner (U3, U4) | shape evidence | −0.064 [−0.070, −0.058] | −0.227 [−0.230, −0.224] |
| matched − removed | the whole gain | −0.130 [−0.145, −0.113] | −0.147 [−0.155, −0.140] |

- **A sensor with no evidence about this scene gives no net gain.**
  - A cross-scene sensor has the right family, condition and statistics, but carries no evidence about this scene.
  - With it, FusionNet does far worse than with the sensor removed (+0.118, +0.296).
  - The two evidence steps, position and shape, sum to −0.248 for the sonar and −0.443 for the camera. Each sum exceeds
    the whole gain (−0.130, −0.147).
  - **What this does not show:** that the gain has no pooled-prior part.
    - This step measures a sensor's presence and pooled prior together with the harm a misleading sensor does, and the
      design cannot separate the two. A prior benefit hidden by that harm is not ruled out.
    - The frozen wording rule runs one way only: a gain that survived mismatch would be pooled prior. A gain that does
      not survive is not thereby evidence.
- **The sonar supplies position and shape.**
  - Where the camera has not yet looked, a sonar with the right trajectory but the other shape (partner) already beats
    no sonar: partner − removed is −0.066, derived; no interval was pre-registered.
  - The true shape adds U3's −0.064.
- **The camera's gain is shape, and FusionNet fully trusts a wrong camera.**
  - On pixels the camera sees and the sonar does not, a camera showing the other shape is worse than no camera: partner
    − removed is +0.079, derived.
  - So U4 (−0.227) exceeds the camera's whole gain over removal (−0.147). It measures the true camera against a
    misleading one.
- **FusionNet has no conflict detection.**
  - It was trained only on matched sensors, with dropout.
  - Noticing that one sensor contradicts the other is the subject of 9.3 (arbitration) and 9.6 (belief revision).
- **U3's power.** All of a scene's sequences share one draw, so camera-not-yet pixels are nearly all-or-nothing per scene:
  58 of the 96 scenes have any.

**3. Against the frozen arbiters, and early against late fusion.** Brier at the nominal pair.

| system | box | camera not yet | prior only | camera memory |
|---|---|---|---|---|
| FusionNet, both sensors | 0.0181 | 0.0769 | 0.1237 | 0.0879 |
| late: pooled | 0.0124 | 0.0683 | 0.1074 | 0.0094 |
| late: gated on public evidence | 0.0120 | 0.0679 | 0.1074 | 0.0099 |
| frozen optical arbiter (7.7E) | 0.0278 | 0.1599 | 0.2044 | 0.0129 |
| frozen acoustic arbiter (8.4) | 0.0668 | 0.0710 | 0.1122 | 0.1021 |
| PRIVILEGED oracle selector | 0.0060 | 0.0355 | 0.0562 | 0.0016 |

- **FusionNet beats each frozen arbiter over the box:**
  - against the optical arbiter, −0.0097 [−0.0159, −0.0041]
  - against the acoustic arbiter, −0.0487 [−0.0532, −0.0442]
- **Late fusion beats FusionNet over the box:** FusionNet − pooled is +0.0057 [+0.0044, +0.0072].
  - Public gating is slightly better than pooling: −0.0004 [−0.0005, −0.0003].
  - That makes public gating the best non-privileged system over the box at the nominal pair.
- **Where the gap comes from.** This is a descriptive split of that contrast by region share, with no interval:
  - 80% from camera-memory pixels (+0.0046), where FusionNet scores 0.088 and pooled 0.009
  - 28% from prior-only pixels (+0.0016)
  - FusionNet wins a little back on camera-advantage pixels (−6%) and new-information pixels (−4%)
- **The camera-memory gap is a gap in memory.**
  - On camera-memory pixels, FusionNet's camera-only mode scores 0.143, and the frozen optical broad network 0.134.
  - The optical arbiter, which keeps an explicit memory of what the camera saw (with estimated offsets), scores 0.013.
  - FusionNet's ConvGRU does not carry the camera's earlier view nearly as well.
- **Where the camera has not yet looked, FusionNet is slightly worse than the acoustic arbiter alone:**
  - camera-not-yet pixels: +0.0059 [+0.0004, +0.0112]
  - prior-only pixels: +0.0115 [+0.0028, +0.0201]

  Pooled ties with the acoustic arbiter there: −0.0027 [−0.0065, +0.0007] and −0.0048 [−0.0109, +0.0008].
- **Pooling costs a little where only the camera sees.** On camera-advantage pixels, pooled − optical arbiter is
  +0.0009 [+0.0007, +0.0011] (0.0011 against 0.0002). Public gating avoids it, at 0.0002.
- **At high turbidity, a descriptive reversal.**
  - At optical high, FusionNet's box Brier (0.0259–0.0265 across the three acoustic conditions) is below pooled's
    (0.0306–0.0352). The cause is that the optical arbiter degrades, to 0.0610.
  - Only the nominal pair has a pre-registered early-against-late contrast, so this comparison has no interval.
- **The privileged visibility categories do not help.** Gating on the Stage 8.5 evidence cells is no better than public
  gating: +0.0002 [+0.0001, +0.0003] over the box. No public system reads them.
- **The oracle selector is a bound, not a test of identifiability.**
  - It picks, per pixel and using the truth, whichever arbiter is closer.
  - Its 0.0060 shows how much choosing between these two arbiters could gain at most.
  - It does not show that the pixels can be identified from the observations.

**4. The shared prior and calibration.** Both arbiters learned from grammar-library experience, so they share the
library's prior. Multiplying their odds counts it twice.

| late rule − pooled, nominal pair | box | camera not yet | prior only |
|---|---|---|---|
| product | +0.0012 [+0.0005, +0.0020] | +0.0085 [+0.0060, +0.0110] | +0.0130 [+0.0092, +0.0167] |
| prior-corrected product | +0.0005 [+0.0001, +0.0009] | +0.0038 [+0.0017, +0.0061] | +0.0045 [+0.0011, +0.0083] |
| gated on public evidence | −0.0004 [−0.0005, −0.0003] | −0.0005 [−0.0010, −0.0001] | −0.0000 [−0.0002, +0.0000] |

| ECE, nominal pair | box | camera not yet | prior only |
|---|---|---|---|
| FusionNet | 0.0073 | 0.0371 | 0.0602 |
| FusionNet, camera only | 0.0281 | 0.1502 | 0.2529 |
| FusionNet, sonar only | 0.0550 | 0.0584 | 0.0949 |
| optical arbiter | 0.0153 | 0.0909 | 0.1603 |
| acoustic arbiter | 0.0126 | 0.0124 | 0.0229 |
| product | 0.0089 | 0.0521 | 0.0832 |
| prior-corrected product | 0.0068 | 0.0403 | 0.0634 |
| pooled | 0.0048 | 0.0297 | 0.0495 |
| gated on public evidence | 0.0045 | 0.0292 | 0.0494 |

- **The results are consistent with double counting.**
  - The product's excess over pooling grows from the box (+0.0012) to the prior-only region (+0.0130), where only the
    prior informs a pixel.
  - Dividing out one copy of the prior shrinks that excess to +0.0045. It also lowers the product's prior-only ECE from
    0.083 to 0.063.
  - **The evidence is indirect:** each rule is compared only with pooling, and those two ECE intervals overlap
    (`REPORT.md`).
- **Where nothing has been seen, the frozen acoustic arbiter is the best calibrated:** its ECE on prior-only pixels is
  0.023, and every fused system is worse there.
- **FusionNet's camera-only mode is confident without evidence:** ECE 0.150 on camera-not-yet pixels and 0.253 on
  prior-only pixels.

**5. Reveals.** FusionNet at the nominal pair, scored at the last frame (frame 11).

| revealed (the last k) | sonar: k pings − camera only, on camera-not-yet pixels | camera: k frames − sonar only, on camera-advantage pixels |
|---|---|---|
| 1 | −0.123 [−0.145, −0.096] | −0.1454 [−0.1527, −0.1384] |
| 3 | −0.128 [−0.151, −0.099] | −0.1454 |
| 6 | −0.129 [−0.152, −0.100] | −0.1454 |
| 12 (all) | −0.130 [−0.152, −0.102] | −0.1454 |

- **By construction, these curves cannot show evidence accumulating.** Every last-k reveal includes frame 11, which is
  the frame that is scored.
  - **Camera:** camera-advantage pixels at frame 11 are ones the camera sees in frame 11. Every k therefore scores
    0.0002, and the curve is flat by design.
  - **Sonar:** the current ping covers the new-information pixels at every k. The small slope (−0.123 to −0.130, with
    overlapping intervals and pixels in 30 scenes) can come only from two sources: pixels that earlier pings saw, and
    what earlier pings imply about pixels never seen.
- **So 9.1 does not answer the controlled-reveal question.**
  - It shows only that, at the last frame, the current observation supplies nearly all of each sensor's gain.
  - A design that does answer it reveals the first k pings or frames and scores at the last frame, so that the evidence
    must survive in memory.
  - That design needs a new protocol on fresh seeds. The 9.1 test seeds are not reanalyzed.

**6. Exact metamers.** FusionNet at the nominal pair. Each score is on the pixels where the two members differ,
averaged over both members (the pair level).

**Kit acceptance in the run.** All three criteria held for every pair:
- K1: every public packet field of the target sensor is bit-identical across the pair, in all three of that sensor's
  conditions
- K2: the other sensor's packets differ, in every camera and sonar pair
- K3: FusionNet's outputs are bit-identical on both members whenever its input is blind to the edit

| kind | pairs accepted / tried | mean edit | blind encoding | blind | FusionNet, both | both − blind |
|---|---|---|---|---|---|---|
| camera | 32 / 144 | 81 template pixels | camera only | 0.362 | 0.067 | **−0.295 [−0.312, −0.275]** |
| sonar | 32 / 33 | 52 template pixels | sonar only | 0.369 | 0.034 | **−0.336 [−0.358, −0.312]** |
| double | 32 / 84 | 32 template pixels | both | 0.365 | 0.365 | — |

| by member | camera pairs: original, edited | sonar pairs: original, edited |
|---|---|---|
| blind encoding | 0.476, 0.248 | 0.124, 0.615 |
| FusionNet, both sensors | 0.093, 0.041 | 0.029, 0.038 |

- **Where one sensor is blind to a difference, the other resolves it.**
  - Exact camera metamers differ only in pixels the strip hides in every frame; the sonar sees them.
  - Exact sonar metamers differ only in pixels behind every first hit in every ping; the camera sees them.
  - With both sensors, FusionNet's pair Brier falls from 0.36–0.37 to 0.067 (camera pairs) and 0.034 (sonar pairs).
- **No harm to either member.** FusionNet improves on the member the blind encoding favoured, and on the one it got
  wrong.
- **The blind sensor neither helps nor misleads.**
  - On camera pairs, FusionNet with the sonar alone already scores 0.067, the same as with both sensors.
  - On sonar pairs, the camera alone scores 0.032 and both sensors 0.034.
- **Where both sensors are blind, no system built on these inputs can tell the scenes apart.**
  - The double pairs differ only in pixels that are hidden from the camera in every frame and lie behind every first hit
    in every ping.
  - FusionNet's outputs are bit-identical on both members (K3), as the outputs of any system that reads only public
    inputs must be.
  - Its pair Brier there (0.365; camera only 0.411, sonar only 0.351) reflects its prior alone. No harm or benefit is
    claimed.
- **What this says about the critique of the Stage 8.5 reading.** The critique holds, in an exact form.
  - The double pairs are distinct structures that give bit-identical camera frames and sonar returns. No evidence, from
    either sensor or from both together, can recover which one is present.
  - A single-sensor metamer is unrecoverable from its own sensor, but recoverable from the other.
  - 9.1 does not measure what share of the prior-only region is of either kind.
- **Scope:** a secondary analysis, FusionNet only (deviation 3), at the nominal pair. The strip fraction is 0.40 for
  camera and double pairs.

## Figures

All are in `results/stage_9_1/20261201_fusion_test_v1/`.
- **`examples.png`:** test scene 0, frame 11, shape 0 of each family, with the first of the three FusionNet seeds and
  arbiter pairs.
  - **Columns:** camera (low), sonar max (standard), truth, FusionNet with both sensors, camera only, sonar only, partner
    sonar, and both frozen arbiters.
  - **What it can show:** scene 0 has no camera-not-yet pixels in any family at any frame, because the camera has seen
    every box pixel.
    - So camera only and FusionNet look alike, and the partner sonar does no harm; the figure does not illustrate U3.
    - It does show what each sensor gives alone. The camera gives the object. The sonar gives its near face and a
      shadow-bounded guess at the rest.
- **`metamers.png`:** the first pair of each kind.
  - **Columns:** both truths, both members' camera and sonar, FusionNet with both sensors, and the blind encoding.
  - **What it shows:** in every row, the blind encoding's outputs on A and B are identical. In the camera and sonar rows,
    the fused outputs follow each member's truth; in the double row, they are identical too.
- **`ladder.png`:** the two mismatch ladders. The matched-camera bar (0.0003) is too small to see.
- **`reveal.png`:** the last-frame reveal contrasts, with their intervals. They cannot show accumulation (section 5).

## What was built

| file | role |
|---|---|
| `src/underwater_fusion.py` | FusionNet, its public inputs, the missing-sensor encoding and prediction. Pinned by the training protocol; no seed literal |
| `src/underwater_fusion_kit.py` | the exact metamers (camera, sonar and double), the late-fusion rules and calibration. No seed literal |
| `experiments/stage_9_1_train.py` | the training seeds, the protected snapshot, the joint training data (its sonar half checked against Stage 8.4's digests), training and its verify |
| `experiments/stage_9_1.py` | the test, metamer and bootstrap seeds; the removal, mismatch and reveal encodings; the regions; 124 contrasts; the pilot rule; the report; verify |
| `experiments/stage_9_1_feasibility.py` | the smoke-seed probes of metamer yield and timing |
| `tests/test_stage_9_1.py` | 32 tests: input packing, exact metamers with a leaky positive control, the acoustic arbiter's independence from privileged inputs, wiring on a real scene, settings, and seeds in both directions |
| `research/stage_9_1/run_all_verifies.sh` | every unit test and every verify from Stage 7 through 9.1 (not yet run to completion; see Status) |

Reproduce, from the repository root:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -p "test_stage_9_1.py"
.venv/bin/python experiments/stage_9_1_train.py --verify results/stage_9_1/20261201_fusion_v1
.venv/bin/python experiments/stage_9_1.py --verify results/stage_9_1/20261201_fusion_test_v1
zsh research/stage_9_1/run_all_verifies.sh research/stage_9_1/final_checks.log results/stage_9_1/20261201_fusion_test_v1
```

## Limitations

- **Two simulators, not real sensors.** As in Stage 8.5, they have four limits:
  - the sonar is a 2D approximation
  - the camera is the Stage 7.1-v2 renderer with a moving strip occluder
  - the objects are tall, opaque and pixelated
  - south pose only, with translation only
- **One FusionNet design, at one training budget.**
  - All three seeds selected their last epoch (15 of 15), so FusionNet may be undertrained.
  - Its ConvGRU has no explicit memory and no shape library, while the late rules combine arbiters that have both.
  - So the early-against-late result compares these systems, not early and late fusion in general.
- **FusionNet was trained only on matched sensors.** Its failure under mismatch is untrained behaviour, not a detector
  that failed.
- **The pooling weights were fitted on the power pilot's scenes** (smoke seeds), not on a separate validation set
  (deviation 4).
- **Thin regions and scene count.**
  - Camera-not-yet pixels occur in 58 of the 96 scenes, and in 30 at the last frame.
  - U1 did not meet the pilot's precision rule within the 120-minute cap. The cap set 96 scenes, and U1's interval still
    excludes 0.
- **The reveal design cannot show accumulation** (section 5).
- **The metamers are FusionNet-only, at one condition pair** (deviation 3). Their yields reflect the constructor's size
  thresholds, not how often such ambiguities occur in natural scenes.
- **Statistics:**
  - no multiplicity correction across the 124 contrasts
  - the regions use evaluator-only truth
  - the derived numbers (partner − removed, and the regional split of early against late) have no pre-registered
    interval

## Disclosures

Before the freeze (smoke, pilot and probe seeds only; details in `PROTOCOL.md`):

1. **The training came before the independent code review.** The review found no training bug, and the training verify
   passes.
2. **The probes changed no rule.** These were the metamer-yield and timing probes `feasibility_20261201`, then
   `feasibility_20261201_b` with corrected counting.
3. **All of the review's nine findings were adopted before the pilot.** They include:
   - one blocking fix: the pilot's and the test's settings differed in one field
   - verify now replays the pilot's pooling rows
4. **The superseded smoke runs no longer verify against the final code:** `smoke_20261201_a`, `review_smoke_r1` and
   `smoke_20261201_b`. `smoke_20261201_c` does.
5. **Seen before the freeze.** Neither of these changed a definition, region, contrast or rule:
   - the smoke runs' rough estimates and figures, at 2 scenes, where every verdict is undefined
   - the power pilot's verdicts, at 24 scenes, all four in the pre-registered direction

   The pilot's own late-rule and external numbers used placeholder pooling weights, so they are not cited.

After the test run (no analysis code, input or result changed):

6. **The final checks were stopped at the user's request.** They stopped at 14:19, three minutes in, during the unit
   tests, and are deferred.
   - Two partial logs of that run remain: `research/stage_9_1/final_checks.log.earlier.earlier.earlier.earlier.earlier.stage7`
     and its `.full`.
   - The next full run overwrites them.
7. **Derived numbers.** This README adds arithmetic on the frozen point estimates in `summary.json`: the partner −
   removed steps, and the regional split of early against late. They have no pre-registered interval, and they change
   no verdict.
8. **The reveal design's limitation was noticed after the run,** in the review of this README. The frozen contrasts are
   reported as they are; the fix is left to the next protocol.

## Completion status

FusionNet unless another system is named; the nominal pair unless another condition is named.

| claim | implemented | executed | verified | scientifically supported |
|---|---|---|---|---|
| The kit's metamers are exact: K1–K3 hold for every camera, sonar and double pair | yes | yes | yes | yes, by construction and by check |
| U1: over the box, both sensors beat camera only | yes | yes | yes | yes, for these simulators: −0.028, and in all nine condition pairs; against the frozen optical broad network the gain would be about 0.001 smaller (V1) |
| U2: over the box, both sensors beat sonar only | yes | yes | yes | yes: −0.071, and in all nine condition pairs (V2 inconclusive) |
| U3: on camera-not-yet pixels, the matched sonar beats the partner sonar, so the sonar supplies scene-specific shape evidence | yes | yes | yes | yes: −0.064, from the 58 of 96 scenes with such pixels |
| U4: on camera-advantage pixels, the matched camera beats the partner camera | yes | yes | yes | yes: −0.227. It exceeds the camera's whole gain over removal (−0.147), because FusionNet trusts a misleading camera |
| On camera-not-yet pixels (sonar) and camera-advantage pixels (camera), a sensor with no evidence about this scene gives no net gain | yes | yes | yes | yes, as secondary contrasts: a cross-scene sensor leaves FusionNet worse than with the sensor removed (sonar +0.118, camera +0.296) |
| On those pixels, the gain has no pooled-prior part | yes | yes | yes | not established: the cross-scene step mixes presence and pooled prior with the harm of a misleading sensor, and cannot separate them |
| FusionNet notices or discounts a mismatched sensor | not designed for it | yes | yes | no: it trusts the mismatched sensor fully. This is for 9.3 and 9.6 |
| Over the box, FusionNet beats each frozen single-sensor arbiter | yes | yes | yes | yes, as secondary contrasts: −0.0097 against the 7.7E optical arbiter, −0.0487 against the 8.4 acoustic arbiter |
| Over the box, FusionNet (learned early fusion) beats pooled late fusion of the frozen arbiters | yes | yes | yes | no: the reverse holds, +0.0057, about 80% of it on camera-memory pixels. Over the box at the nominal pair, the best non-privileged system is public gating (0.0120) |
| On prior-only pixels, the product rule double-counts the shared prior, and dividing one copy out helps | yes | yes | yes | consistent with it, as secondary contrasts against pooled (+0.0130 against +0.0045) |
| Over the box, gating on the privileged Stage 8.5 cells beats public gating | yes (PRIVILEGED) | yes | yes | no: +0.0002 |
| On exact single-sensor metamers' difference pixels, the other sensor resolves the pair, with no harm to either member | yes | yes | yes | yes, as a secondary analysis: −0.295 (camera pairs), −0.336 (sonar pairs) |
| On doubly ambiguous metamers, no system that reads only public inputs can separate the members | yes | yes | yes | yes, by construction: FusionNet's outputs are bit-identical on both members (K3) |
| Controlled reveal: revealed evidence accumulates and persists | partly (last-k reveals only) | yes | yes | not answered: every last-k reveal includes the scored frame. It needs first-k reveals on fresh seeds |
| Nothing earlier was modified | yes | yes | yes: the 2,448 protected files are unchanged (the run's verify) | the full re-verification of Stages 7–8.5 is deferred at the user's request |
