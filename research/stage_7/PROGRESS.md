# Stage 7 research progress (7.2 – 7.6)

This file is the hand-off document. A new research agent should be able to
resume from here without the chat history. Update it at the end of every
work session and every stage. Newest entries go at the bottom of the log.

## Ground rules (from the research continuation protocol)

- Completed stages (≤ 7.1) are frozen historical records. Never edit, retrain,
  delete or overwrite them. Corrections get a new, separately versioned file.
- `research/stage_7/protected_sha256_before_stage_7_2.json` hashes every file
  under `checkpoints/ data/ experiments/ research/ results/ src/ tests/` plus
  `readme.md` and `.gitignore` as they were before Stage 7.2 began
  (792 files; SHA-256 of the manifest itself:
  `580c8451849d39ca32f55c4f33b49b8769a08ad8c2acbec7b4f58825baa38e85`).
  Every stage runner re-checks this manifest at the end of its run.
- Each stage has its own test seed, chosen before the stage starts. A test set
  is evaluated once. After its results are seen, any change is exploratory.
- Learned models never see: object identity, hidden occupancy, unoccluded clean
  frames, future frames when forecasting, true positions/velocities, family
  labels, or held-out templates. Ground truth is used only as a training target
  (familiar training data) and by evaluators.
- Report negative results. Separate "implemented / tested / executed /
  supported / unsupported / blocked".

## Audit at the start of Stage 7.2 (2026-11-28)

- Git: branch `main`. While the audit ran, the researcher committed the
  previously uncommitted Stage 6.4B–7.1 work (`bbb65a0`). File contents did not
  change. No commits are made by the research agent.
- Stage 7.1 re-verified: `PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests`
  ran 32 tests, all OK. `experiments/stage_7_1.py --verify results/stage_7_1/20261128_optical_v2`
  replayed 1,088 arrays exactly, reconstructed 192 metric rows, verified 265
  artifact checksums, and found 525 pre-existing files unchanged.
  Note: the continuation brief said "250 pre-existing files preserved". The
  saved 7.1 validation actually records 525 files. 525 is the correct number.
- Stage 7.1 facts that bind Stage 7.2+: 64×64 RGB, 12 frames, one 15×15 object,
  familiar square/triangle (Stage 6 templates scaled 3×), held-out
  crescent/chevron (seen in 7.1 QA images, so exploratory, not confirmatory),
  cardinal velocity of speed 2, a 12-pixel vertical missing-data strip moving
  one column per frame, optics `I = blur(J·T + B·(1−T)) + noise`, clipped.
  Sensor packets contain only `frames`, `masks`, `times`.
- Environment: Python 3.12.12, torch 2.15.0 (MPS available), numpy 2.5.5,
  matplotlib 3.11.2, Pillow 13.0.0. MacBook Pro M4 Pro, 24 GB.
- Stage 5/6 claims: verification of the reported findings against saved
  artifacts is recorded below in "Audit of earlier claims".

## Audit of earlier claims (read-only check of saved artifacts, 2026-11-28)

All seven reported Stage 5/6 findings are supported by saved artifacts; none
is contradicted. Qualifiers matter:

| Claim | Verdict | Evidence and qualifier |
|---|---|---|
| Persistent imagination degenerates, poor coverage | Supported | `results/generative/persistent_imagination.json`: ESS 128 → 2.67; coverage stuck at 0.539 vs fresh 0.969. But final Brier vs fresh is a null difference (−0.0019 [−0.0108, +0.0062]). |
| Regeneration helps familiar worlds | Supported, familiar only | `regenerative_imagination.json`: Brier gain vs fresh +0.0168 [0.0107, 0.0225]. In `ood/ood_regenerative.json` regeneration is worse than fresh on Scaled and Novel. |
| Learned prior suppresses unfamiliar truth | Supported | `ood/ood_prior_audit.json`: median log10 prior of the true world −77 (Scaled), −79 (Novel) vs −2.2 familiar. No intervals. Tempering did not help because proposals never generate those worlds (`flexible_imagination.json`, coverage 0). |
| Structural prior helps Scaled, loses on Novel | Supported | `ood/prior_calibration/prior_calibration.json`: Scaled true-world probability +0.062 [0.039, 0.086] (balanced Brier n.s.); Novel −0.230 [−0.281, −0.183]. |
| Adaptive arbitration shifts with evidence | Supported, weak | `ood/adaptive_priors/adaptive_prior_results.json`: responsibilities move toward the expected expert but never exceed 0.51; adaptive trails the best single expert in every family. |
| Regeneration improves future occupancy (6.5) | Supported | −0.010203 [−0.012194, −0.008239] vs fresh, same sign in all 3 seeds; still worse than exact Bayes. 69 % of the gap is from frames beyond the largest trained prefix. |
| Limited generalization to shifted structure/motion (6.7) | Supported | Zero familiar support for every shifted family (true by construction); full-support pixel models reach Brier 0.13–0.18 vs 0.04 for a family-aware oracle. |

Flaws to avoid repeating in Stage 7:
1. Stage 5 reused one test file (`data/ood_benchmark.pt`, 128 episodes/family, one model seed) for about eight successive analyses, with settings explored on it and no validation split. → Stage 7 uses a fresh test seed per stage.
2. Stage 5's "unfamiliar" catalog contained the exact test shapes. → Stage 7 labels any catalog containing held-out templates as privileged.
3. Plain Brier misled on Scaled (all-empty beat every model). → Stage 7 reports balanced Brier, recall and the all-empty baseline.
4. `structural_prior_audit.json` is byte-identical to `lifecycle/hypothesis_lifecycle.json`; the structural audit's own results were only printed. → every Stage 7 result is saved and reconstructed by `--verify`.
5. Two Stage 6 "null" contrasts are zero by construction (same checkpoint; restricted Bayes = family oracle on familiar data).
6. Stage 6 6.7 protocol lists `future_brier` but results report `occupancy_brier`.
7. No Stage 5 write-up exists in `research/`.
About 180 numbers in the Stage 6.4B–6.7 SUMMARY.md were spot-checked against JSON (agreement within 6e-7).

## Stage 7 master design (fixed before Stage 7.2 training)

Full details are in `research/stage_7_2/PROTOCOL.md`. Summary:

- New code never edits the 7.1 simulator. `src/underwater_benchmark.py` only
  chooses scene parameters and calls the 7.1 renderer. A regression test proves
  it reproduces 7.1 `generate_latent` + `render_sensor` bit-for-bit.
- Familiar training distribution: square/triangle, size 15, cardinal motion at
  speeds 1–3, uniform position, color, depth, occluder width 5–45 % of the
  image, random turbidity, scattering, attenuation and noise.
- Reserved for Stage 7.6 only (never trained or validated on): crescent/chevron
  geometry (exploratory), sizes 10 and 20, diagonal motion, and a frozen,
  never-visualized confirmatory shape family (seed 760900, hashes in protocol).
- Familiar vs unfamiliar test episodes share identical nuisance draws (paired
  scenes); only the shape differs.
- Seeds: train 720100, validation 720200 (shared by all of Stage 7); test
  7.2 → 720300, 7.3 → 730300, 7.4 → 740300, 7.5 → 750300, 7.6 → 760300,
  7.6 confirmatory → 760400.

## Status

| Stage | Status |
|---|---|
| 7.1 | Verified, frozen |
| 7.2 | **Complete** (run `results/stage_7_2/20261128_perception_v1`, verified; see `research/stage_7_2/README.md`) |
| 7.3 | **Complete** (run `results/stage_7_3/20261128_imagination_v1`, verified; see `research/stage_7_3/README.md`) |
| 7.4 | **Complete** (run `results/stage_7_4/20261128_prediction_v1`, verified; see `research/stage_7_4/README.md`) |
| 7.5 | **Complete** (run `results/stage_7_5/20261128_belief_v1`, verified; see `research/stage_7_5/README.md`) |
| 7.6 | **Complete** (run `results/stage_7_6/20261128_discovery_v1`, verified; see `research/stage_7_6/README.md`) |
| 7.1-v2 | **Complete** (physically ordered occluder + turbidity re-test; run `results/stage_7_1_v2/20261129_turbidity_v1`, verified; see `research/stage_7_1_v2/README.md`) |
| 7.4/7.6-v2 | **Complete** (forecasting and discovery turbidity re-test; run `results/stage_7_4_7_6_v2/20261129_retest_v1`, verified; see `research/stage_7_4_7_6_v2/README.md`) |
| 7.7A | **Complete** (object-centric memory; run `results/stage_7_7a/20261129_memory_v1`, verified; see `research/stage_7_7a/README.md`) |
| 7.7B | **Complete** (generic structural completion; run `results/stage_7_7b/20261129_completion_v1`, verified; see `research/stage_7_7b/README.md`) |
| 7.7C | **Complete** (compositional imagination; training `results/stage_7_7c/20261129_broad_v1` and run `results/stage_7_7c/20261130_compositional_v1`, verified; see `research/stage_7_7c/README.md`) |
| 7.7D | **Complete** (verification against revealed evidence; run `results/stage_7_7d/20261130_verification_v1`, verified; see `research/stage_7_7d/README.md`) |
| 7.7E | **Complete** (arbitration from a first-frame novelty signal; run `results/stage_7_7e/20261130_arbitration_v1`, verified; see `research/stage_7_7e/README.md`) |

Machine-readable statuses: `research/stage_7/hypothesis_status.json`
(→ `experiments/stage_7_manifest.py` → `completion_manifest.json`).

## Log

- 2026-11-28: audit complete, protected manifest written, Stage 7.2 protocol drafted.
- 2026-11-28: Stage 7.2 code + 13 tests written (45/45 repository tests pass).
  Two smoke runs (`results/stage_7_2/smoke_20261128_a`, `_b`; tiny data, not
  evidence). Smoke showed blur leakage across the strip edge, so a "deep
  unseen" region was added to the protocol before freezing. Protocol frozen.
  Full run: `.venv/bin/python experiments/stage_7_2.py --output results/stage_7_2/20261128_perception_v1`
  (stdout in `research/stage_7_2/run_stdout.log`). If interrupted, rerun the
  same command with `--resume` (finished checkpoints are reused).
- 2026-11-28, while 7.2 trained: drafted (not frozen, not run) the code for
  later stages so they can start as soon as the previous stage closes:
  `src/underwater_generative.py` + `experiments/stage_7_3.py` (8 tests),
  `src/underwater_forecast.py` + `experiments/stage_7_4.py` (4 tests),
  `src/underwater_belief.py` + `experiments/stage_7_5.py` (5 tests),
  `src/underwater_discovery.py` (4 tests; Stage 7.6 runner not yet written).
  A validation-only probe (not saved; no test data) showed the learned
  likelihood planned for 7.5 is extremely sharp: the exact trajectory
  posterior is unchanged for any temperature β ≥ 0.02 and only becomes
  uncertain below ~0.003. The 7.5 protocol therefore fixes a calibration rule
  (smallest β within 0.05 nats of the best validation log score).
- Process flaw found and fixed (2026-11-28, 21:15): smoke runs evaluated the
  first scenes of each stage's *real* test seed. Exposure:
  - 7.2: smoke runs (1-epoch throwaway nets) evaluated 7.2 test scenes 0–5.
    The reference's behaviour there motivated adding the deep-unseen region
    before freezing. No learned-model choice used it. Disclosed in the 7.2 README.
  - 7.3: an early smoke run evaluated 7.3 test scenes 0–2 with the *frozen*
    7.2 temporal model (factorized/single generators). 7.3 therefore moves to a
    fresh test seed 730310; 730300 is recorded as burned in its protocol.
  - From now on every smoke run uses a dedicated seed (7997xx) and never
    touches test data. Smoke runs of 7.4, 7.5 and 7.6 already did.
- All drafted runners (7.3–7.6) pass end-to-end smoke runs and `--verify`
  (smoke folders `results/stage_7_{3,4,5,6}/smoke_*`; not evidence).
- 21:22: Stage 7.3 protocol frozen (`research/stage_7_3/protocol.json`, sha256
  `4be46b9f3e86fe90bf24364687fd92d35cc4afe3b2ccd88b32b56781131354f1`) BEFORE
  any Stage 7.2 test result was seen, and 7.3 training started with
  `--train-only` (training/validation data only) while 7.2 finished. This is a
  deliberate deviation from "close 7.2 before starting 7.3": it makes 7.3's
  training independent of 7.2's test outcome. 7.3 test evaluation waits until
  7.2 is closed: then `--snapshot-protected`, then
  `experiments/stage_7_3.py --output results/stage_7_3/20261128_imagination_v1 --resume`.
- 21:24–21:26: protocols for 7.4 (`d54d8a13…`), 7.5 (`1ed4b438…`) and 7.6
  (`41719e77…`) frozen, also before any 7.3–7.6 test result existed. The
  protected-file snapshot is now a separate step (`--snapshot-protected`)
  taken right before each stage's single test evaluation, so it includes every
  earlier stage's final outputs. 7.4 training (`--train-only`) is chained to
  start when 7.2's training ends.
- Run order from here: 7.2 eval → close 7.2 → 7.3 snapshot + eval (after its
  training) → close 7.3 → 7.4 snapshot + eval and 7.5 snapshot + eval →
  close both → 7.6 snapshot + eval → consolidated report.
- 21:27 validation telemetry (not test data): the 7.3 CVAE's validation KL is
  collapsing toward 0 (0.035 → 0.009 → 0.005 nats per frame over epochs 1–4),
  i.e. posterior collapse — the decoder (skip connections + memory) predicts
  without the latent code. Decision: do NOT amend the frozen 7.3/7.4 designs
  (no free bits added after the fact); report the collapse as a finding about
  this standard design. A collapse-resistant generator (free bits, or a
  discrete mixture head) is a candidate follow-up, to be tested on a fresh
  test seed if pursued.
- Also fixed before any of these runs: each stage's protected snapshot now
  excludes later-stage drafts and in-progress folders, so later work cannot
  break an earlier stage's `--verify` (code-only change to skip lists in
  `experiments/stage_7_{3,4,5}.py`; no experimental setting changed).
- 21:50: Stage 7.2 executed (single test pass) and verified. CLOSED.
  Verdicts: H1 supported, H2 supported, H3 occlusion supported / turbidity
  contradicted, H4 supported, H5 small gap. Exploratory (post hoc):
  E1 blur-before-mask leakage explains the turbidity reversal; E2 the networks
  reshape even *visible* crescents/chevrons toward familiar shapes (visible IoU
  0.52–0.61 vs 1.00 for an intensity threshold); E3 memory slightly hurts with
  a 6-px strip. An exploratory output with an indexing bug is kept and marked
  INVALID (`..._exploratory/INVALID.txt`); the corrected one is `..._exploratory_v2`.
- Predictions recorded before later results exist: 7.4's turbidity contrast
  likely reverses too; 7.5's "ambiguous" case must come from the 26-px
  occluder scenes (post-hoc breakdown), not high turbidity; 7.6's frozen
  novelty scores will likely understate novelty because the frame-only
  perception already reshapes unfamiliar objects.
- 23:10–23:40: independent read-only code review of 7.4–7.6 (before any of
  their test runs). No finding changes a prespecified point estimate. Fixed
  before the runs (code only; frozen settings unchanged):
  1. 7.4: zero-support rate of the true-future log-likelihood was computed
     after averaging shapes/seeds (one −∞ hid a whole cell) → split per forecast first.
  2. 7.4: independent-Bernoulli log-likelihood used probabilities clamped at
     1e-6 → now exact from logits (protocol says exact). NOTE: 7.3's factorized
     log-probability (already running) still uses the clamp; disclosed there.
  3. 7.5: resample/regenerative skipped the ESS < N/2 check at frame 0 → now
     applied at every frame, as the protocol states.
  4. 7.5: one random stream was shared across priors/methods/agents → each run
     now has its own reproducible stream. The "matched budget" wording is
     corrected: the N-proposal / 2N-evaluation *allowance* is matched (Stage 6.5
     convention), actual use is not (fresh uses N evaluations).
  5. 7.6: the confirmatory C3 AUROC interval silently used 1,000 resamples →
     now the protocol's 2,000.
  Also noted: the 7.4 checkpoints were trained by slightly older runner
  versions (train-only/skip-list edits); the reviewer replayed validation
  selection with the current code (identical to 1e-9 for the forecasters,
  RNG-noise-level for the CVAE). Unit tests render a few *geometry-only*
  scenes from real test seeds (no model outputs); disclosed. Smoke runs
  re-done with current code + final checkpoints on MPS:
  `results/stage_7_4/smoke_20261128_c`, `stage_7_5/smoke_20261128_c`,
  `stage_7_6/smoke_20261128_d` (all verify).
- 23:46: Stage 7.3 executed once and verified (21 artifacts, replay exact,
  883 protected files unchanged). CLOSED. Verdicts: H1 unsupported (mixed),
  H2 unsupported for the collapsed CVAE / supported for the structured model,
  H3 unsupported, H4 supported (familiar), H5 descriptive. The structured
  catalog model is the only learned generator with useful, coherent
  uncertainty; no generator covers unfamiliar shapes.
- 00:12 (2026-11-29): Stage 7.5 executed once and verified (970 protected
  files unchanged). CLOSED. Persistent/resample inference fails by "cannot
  generate"; regeneration ≈ exact; fresh inference is fooled by conflicting
  evidence (min P(truth) 0.02). Exploratory width breakdown (announced in
  advance) confirms that ambiguity lives in the 26-px occluder scenes.
- 00:50: Stage 7.4 executed once and verified (966 protected files unchanged).
  CLOSED. H1, H5 supported; H2 mostly (energy score opposite); supplied
  physics beats learned dynamics on familiar shapes; H4 unsupported (as predicted).
- 01:40: Stage 7.6 executed once and verified (1,104 protected files unchanged).
  CLOSED. C1 supported, C2 null, C3 supported. Pre-announced exploratory
  intensity-misfit check did not bear out the recorded prediction.
- Stage 7 COMPLETE. Consolidated report: `research/stage_7/STAGE_7_REPORT.md`;
  manifest: `research/stage_7/completion_manifest.json`.
- Living Stage-7 files (this file, `hypothesis_status.json`,
  `completion_manifest.json`, `STAGE_7_REPORT.md`,
  `experiments/stage_7_manifest.py`) are excluded from every later snapshot so
  updating them never breaks an earlier `--verify` (code-only skip-list change
  in `experiments/stage_7_{3,4,5,6}.py`, made before any of those snapshots).
- 2026-11-29, Stage 7.1-v2 (side session; recommended next step of the Stage 7
  report). Full write-up: `research/stage_7_1_v2/README.md`; frozen plan:
  `research/stage_7_1_v2/PROTOCOL.md`.
  - **Baseline (03:52), before any edit:** 66/66 tests pass; all six earlier
    `--verify` runs pass (525, 792, 883, 966, 970 and 1,104 protected files).
  - **New, versioned files only;** Stage 7.1 and every 7.2–7.6 file are
    untouched:
    - `src/underwater_environment_v2.py`: the strip becomes an opaque occluder
      (7.1 background albedo, depth 1.0) composited into scene radiance and
      depth before attenuation, blur, noise and clipping, so hidden-object
      light can no longer leak
    - `src/underwater_benchmark_v2.py`
    - `src/underwater_reference_v2.py`: the privileged v2 reference
    - `experiments/stage_7_1_v2{_train,_pilot,,_exploratory}.py`
    - `tests/test_stage_7_1_v2.py`: 16 tests. Clean water and a zero-width
      strip are bit-identical to 7.1; a hidden object leaves every pixel
      bit-identical to an empty scene in clean, low and high water; frames
      depend only on the visible part of the object.
  - **Seeds.** Test seed 771300 is fresh. Bootstrap seed 771900; smoke, pilot
    and unit-test seeds 799771–799775. None occurs in any earlier file.
  - **Freezes and order of work:**
    - 04:04: retraining protocol frozen; the six 7.2 networks retrained on
      v2-rendered 7.2 training scenes, with identical recipe and seeds
    - 04:15: evaluation protocol frozen; N = 720 came from a power pilot on a
      smoke seed
    - 04:54: protected snapshot `protected_sha256_before_stage_7_1_v2.json`
      (1,173 files; living docs, including `CODE_WALKTHROUGH.md` and
      `final_verification.log`, excluded)
    - 04:55–05:13: single evaluation; then `--verify` passed
  - **Before the freeze:** an advisor review tightened the Q2 rule. **After the
    freeze:** an independent code review found no logic errors; its fixes were
    code-only and are listed in `PROTOCOL.md`.
  - **Verdicts (frozen rules, applied by code):**
    - **Q1 supported, small.** v2-retrained temporal network, high − clean,
      unseen balanced Brier +0.0013 [+0.0009, +0.0018]; deep +0.0021
      [+0.0014, +0.0029]. That is +6% in each; every seed agrees. At low
      turbidity the means are essentially unchanged (not a prespecified
      contrast). The cost is conditional on the chosen occluder, whose dark
      halo appears only in turbid water.
    - **Q2 supported: the 7.2 reversal was leakage.** On the same fresh scenes
      the 7.1 renderer replicates it (frozen temporal −0.0109 [−0.0148,
      −0.0075]). The matched reference interaction is +0.0108 [+0.0072,
      +0.0149]. On fully hidden frames the 7.1 leak lets the ideal observer
      find 65% of the hidden object at high turbidity; in v2, 0%.
    - **T2:** the ideal observer's own cost is negligible (+0.0001 plain
      Brier; 34 of 720 scenes).
    - **Frozen networks:** the frozen 7.2 networks overstate the cost about
      30× (+0.0415), because they learned to rely on leaked light.
  - **Consequence.** The turbidity statements of 7.2 (H3), 7.4 and 7.6
    describe the 7.1 renderer, not turbid-water perception. Those frozen files
    were not edited. `STAGE_7_REPORT.md`, `hypothesis_status.json` and
    `completion_manifest.json` were not updated by this session.
  - **Final checks:** 82/82 tests and every `--verify` (7.1–7.6 and 7.1-v2)
    pass after the study (`research/stage_7_1_v2/final_checks.log`).
- 2026-11-29, Stage 7.4/7.6-v2: a side session re-tested the turbidity statements of
  7.4 and 7.6 under the 7.1-v2 renderer.
  - Write-up: `research/stage_7_4_7_6_v2/README.md`.
  - Frozen plan: `research/stage_7_4_7_6_v2/PROTOCOL.md`.
  - **Baseline (08:55), before any evaluation:** 97/97 tests pass. All seven earlier
    `--verify` runs pass (`baseline_checks.log`).
  - **New, versioned files only.** No earlier file changed:
    - `src/underwater_retest_v2.py`: v2 trajectory reference; the 7.6 scenes rendered
      by both renderers; common-random-number samplers
    - `experiments/stage_7_4_7_6_v2{_train,_pilot,}.py`
    - `tests/test_stage_7_4_7_6_v2.py` (15 tests)
  - **Retraining.** The nine 7.4 models were retrained on v2 renders, with the
    identical recipe and seeds. The training protocol was frozen at 08:12, before
    training. The v2 versions of the 7.2 perception networks are reused from 7.1-v2.
  - **Seeds**, none of which occurs in any earlier file:
    - test: 774300 (forecasting), 776300 (discovery)
    - bootstrap: 774900 / 776900
    - sampling: 774700
    - smoke, pilot and unit tests: 799781–799788
  - **Freezes and order of work:**
    - the pilot recorded SDs only and set N = 150 / 264
    - 09:25: evaluation protocol frozen; it pins the SHA-256 of the analysis code
    - 09:26: snapshot `protected_sha256_before_stage_7_4_7_6_v2.json` (1,318 files)
    - 09:26–10:34: single evaluation
    - `--verify` passed: replay 0.0; all 414 test scenes regenerated
    - an independent code review before the pilot found no error that changes a
      result
  - **Verdicts (frozen rules, applied by code):**
    - **7.4 statement overturned** (R_F1 supported). High − clean, v2-trained
      models on v2 images:
      - temporal forecaster future Brier +0.00024 [+0.00002, +0.00041]
      - trajectory CVAE energy +0.0021 [+0.0015, +0.0028]
      - each is about +4%; the strictly proper log score is null
    - **The 7.4 result was leakage** (R_FA supported):
      - the 7.1 replication gives −0.00062 [−0.00120, −0.00014]
      - the reference interaction is +0.00105 [+0.00040, +0.00187]
    - **7.6 statement not upheld** (R_D1 null):
      - polygons unseen +0.0020 [−0.00001, +0.0043]; deep −0.0001 [−0.0042, +0.0044]
      - both intervals exclude the 7.6 benefit (−0.0172 and −0.0315)
    - **The 7.6 benefit was leakage** (R_DA supported):
      - the 7.1 replication gives −0.0120 [−0.0190, −0.0059]
      - the family-oracle interaction is +0.0171 [+0.0099, +0.0260]
      - the proper score and every secondary family point to a small cost (pooled
        unfamiliar +0.0023 [+0.0014, +0.0031])
    - **Leaky-trained models:** frozen models trained on 7.1 images overstate the
      cost 4–7× on v2 images.
  - **Consequence.**
    - Every turbidity statement of 7.2, 7.4 and 7.6 described the 7.1 renderer.
    - Without leakage, turbidity costs a little: forecasting about 4%; hidden-region
      reconstruction +0.0013 to +0.0047 balanced Brier.
    - `STAGE_7_REPORT.md`, `hypothesis_status.json` and `completion_manifest.json`
      were not updated.
  - **Also at the user's request:**
    - saved `research/stage_7_7/PROPOSAL.md`, a living roadmap for constructing
      unfamiliar objects, revised after review
    - Stage 7.7A (object-centric memory) is authorized next, as a separate study
  - **Final checks** (`research/stage_7_4_7_6_v2/final_checks.log`): 10:38–10:45. 97/97 tests pass. Every earlier `--verify` passes with the baseline counts (7.1: 525; 7.2: 792; 7.3: 883; 7.4: 966; 7.5: 970; 7.6: 1,104; 7.1-v2: 1,173 protected files). This study's `--verify` also passes (1,318 files).
- 2026-11-29, Stage 7.7A: object-centric memory for unfamiliar objects.
  - The user authorized it directly in the 7.4/7.6-v2 side session, after that re-test
    was verified.
  - Write-up: `research/stage_7_7a/README.md`.
  - Frozen plan: `research/stage_7_7a/PROTOCOL.md`.
  - Roadmap and authorization: `research/stage_7_7/PROPOSAL.md`, a living document.
  - **New files only.** No earlier file changed, and no model was trained:
    - `src/underwater_memory.py`
    - `experiments/stage_7_7a{,_pilot,_exploratory}.py`
    - `tests/test_stage_7_7a.py` (11 tests)
  - **Seeds**, none of which occurs in any earlier file:
    - test 777300
    - bootstrap 777900
    - smoke, pilot, unit tests and design checks: 799791–799794
  - **Order of work:**
    - design checks on a smoke seed: perception, motion estimation, categories
    - an independent code review found two defects that would have changed results,
      both fixed before the pilot: float32 rounding dropped locations seen once, and
      background noise biased the motion estimate
    - the pilot recorded SDs only and chose N = 288, the upper bound
    - 11:24: protocol frozen; it pins the analysis code recorded at the pilot
    - 11:24: snapshot `protected_sha256_before_stage_7_7a.json` (1,447 files, including
      every 7.1-v2 and 7.4/7.6-v2 file)
    - 11:24–11:42: single evaluation
    - `--verify` passed: replay 0.0; all 288 test scenes regenerated; calibration
      re-derived
  - **Verdicts (frozen rules, applied by code):**
    - **R1 supported.** On already-seen hidden parts of unfamiliar objects, memory beats
      the v2 temporal network: −0.200 [−0.214, −0.186] balanced Brier. In clean water,
      0.021 vs 0.278.
    - **R2 supported.** Estimated motion costs +0.031 [+0.026, +0.038] against true
      motion.
    - **R3 less than half.** The hybrid (memory where it has evidence) removes **36%
      [32%, 41%]** of the network's hidden-region excess over the family oracle.
  - **Decomposition of that excess:**
    - 45% lies in parts seen earlier. Memory removes 80% of it (95% in clear water, 100%
      with true motion and perfect perception).
    - 24% lies in parts first seen later.
    - 31% lies in parts never seen.
    - So 55% remains for constructive imagination (7.7B–D).
  - **Further findings:**
    - For familiar objects the learned prior beats memory, especially at high turbidity.
    - Post hoc: the hybrid removes 43% in clear water and 23% at high turbidity, where the
      shape-agnostic perception misses blurred pixels.
    - Post hoc: 42% [37%, 48%] for shape-unfamiliar families; negative for familiar shapes
      under diagonal motion.
    - R3's "most" threshold (0.5) sat above memory's attainable ceiling (seen-earlier share
      0.449). The informative measure of memory itself is the 80% removed within its
      category.
  - **Final checks** (`research/stage_7_7a/final_checks.log`): 11:45–11:54. 108/108 tests pass. Every `--verify` passes: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318) and 7.7A (1,447).
- 2026-11-29, Stage 7.7B: generic structural completion of unfamiliar objects.
  - The user authorized it after Stage 7.7A was verified ("You are authorized to proceed
    with 7.7B").
  - Write-up: `research/stage_7_7b/README.md`.
  - Frozen plan: `research/stage_7_7b/PROTOCOL.md`.
  - **New files only.** No earlier file changed, and no model was trained:
    - `src/underwater_completion.py`
    - `experiments/stage_7_7b{,_pilot,_exploratory_families}.py`
    - `tests/test_stage_7_7b.py` (24 tests)
  - **Design.** Every predictor starts from the 7.7A memory. On hidden pixels never
    observed so far, it answers with one of:
    - the network (the 7.7A hybrid)
    - proximity (`near`)
    - smoothness (`smooth`, exact harmonic interpolation)
    - closure (`convex`, the convex hull)

    The priors are calibrated by the same isotonic fit on familiar validation data. The
    primary metric is plain Brier on the whole hidden strip.
  - **Seeds**, none of which occurs in any earlier file:
    - test 778300
    - bootstrap 778900
    - smoke, pilot, unit tests and design checks: 799801–799804
  - **Order of work:**
    - an independent code review found one defect that would have changed results (the
      hull distance outside the hull), fixed before the pilot
    - a further review found that capped features gave `near` and `convex` a probability
      floor that `smooth` lacked; on validation data only, the calibration became isotonic
      on uncapped features, before the pilot
    - the pilot recorded SDs only and chose N = 192
    - 22:35: protocol frozen
    - snapshot `protected_sha256_before_stage_7_7b.json` (1,511 files, including every
      7.7A file)
    - 22:36–22:53: single evaluation
    - `--verify` passed: replay 0.0; all 192 test scenes regenerated; calibration
      re-derived, including the 7.7A reproduction
  - **Verdicts (frozen rules, applied by code):**
    - **R1 supported.** `smooth` beats the network where memory is silent: −0.0074
      [−0.0089, −0.0059] strip Brier. In categories 3 + 4, 0.315 → 0.166 (oracle 0.041).
    - **R2 supported.** `convex`: −0.0056 [−0.0070, −0.0042].
    - **R3/R3m supported.** Smoothness adds to proximity: −0.0026 [−0.0031, −0.0021]
      on the strip, −0.060 in categories 3 + 4.
    - **R4/R4m supported, small.** Closure adds to proximity: −0.0008 on the strip,
      −0.008 in categories 3 + 4.
    - **R5 unresolved.** Fraction of the network's strip excess removed:
      - memory + `smooth` 0.545 [0.487, 0.601]
      - memory + `convex` 0.478 [0.413, 0.539]
      - memory alone 0.292
  - **Further findings:**
    - Shape-unfamiliar families: memory + `smooth` removes 76% of the strip excess. Memory
      alone removes 35% (post hoc), and most of the prior's gain is already proximity. In
      the not-yet-seen box regions (mechanism) the figure is 72%.
    - The learned prior wins on familiar shapes and on familiar shapes under diagonal
      motion. Size changes are mixed: scale 10 favours every prior; on scale 20 `smooth`
      ties and `convex` loses.
    - Ceiling: with perfect evidence, `smooth` removes 47% of the category 3+4 excess.
      These priors cannot know how far an object extends beyond what was seen.
    - Turbidity costs through the estimated evidence. In categories 3 + 4, `smooth` with
      estimated evidence is about 0.001 worse than with perfect evidence in clean water and
      about 0.053 worse at high turbidity.
    - Replication of 7.7A on fresh scenes: memory alone removes 29% [24%, 36%] of the box
      hidden excess (7.7A: 36%). The difference is sampling.
  - **Final checks** (`research/stage_7_7b/final_checks.log`): 22:58–23:09. 132/132 tests pass. Every `--verify` passes: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447) and 7.7B (1,511).
- 2026-11-30, Stage 7.7C: compositional imagination (broad part-based shape knowledge).
  - The user authorized 7.7C, then 7.7D, then the arbitration study if still needed.
  - Write-up: `research/stage_7_7c/README.md`. Frozen plans: `research/stage_7_7c/PROTOCOL.md`
    and `training_protocol.json`.
  - **New files only:**
    - `src/underwater_grammar.py`
    - `src/underwater_compositional.py`
    - `experiments/stage_7_7c{,_train,_pilot,_exploratory_expressibility}.py`
    - `tests/test_stage_7_7c.py` (14 tests)
  - **Training.** Only the small Stage 7.2 perception network was retrained, with its own recipe,
    on 4,096 part-grammar shapes (three seeds).
  - **Design.** Experience = 4,096 grammar shapes (unions of 1–3 rotated rectangles, ellipses or
    triangles). It is used by two systems:
    - Bayesian inference over shape and position with that library (`library`)
    - a network trained on the same shapes (`hybrid_broad`)

    Both run on the 7.7A memory and a shared answer mask. A new test family holds held-out
    combinations of the parts. The primary metric is plain Brier on the hidden strip.
  - **Seeds**, none of which occurs in any earlier file:
    - test 779300, bootstrap 779900
    - held-out shapes 779400
    - library 779100, validation shapes 779200
    - networks 779611–779613
    - smoke, pilot, unit tests, design checks and training smoke: 799811–799817
  - **Order of work:**
    - the advisor reviewed the design: shared answer mask, pruning as a stated assumption,
      principled part sizes, a wider temperature grid, an expressibility covariate
    - 23:27: training protocol frozen; three networks trained; training `--verify` passed
    - an independent code review found no defect that would change results; the smoke and pilot
      held-out shapes were given their own random streams
    - the pilot chose N = 168
    - 00:29: protocol frozen
    - snapshot: 1,589 files
    - 00:32–00:59: single evaluation
    - `--verify` passed: replay 0.0; all scenes regenerated; calibration re-derived
  - **Verdicts:**
    - **R1 supported, small:** `library` beats the same-experience network, −0.00060 [−0.00086,
      −0.00033] strip Brier.
    - **R2 supported:** `library` beats smoothness, −0.00100.
    - **R3a null:** on held-out compositions the library ties the network, −0.00005 [−0.00049,
      +0.00037].
    - **R3b supported:** on held-out compositions the library beats smoothness.
    - **R4 most:** memory + library removes 70% [66%, 74%] of the familiar network's strip excess
      over the oracle.
  - **Further findings:**
    - Breadth of experience does most of the work. Memory + the broad network removes 67%, against
      37% with the familiar network; the library adds 3% [2%, 4%]. The grammar approximately covers
      most test families. On the ones it covers poorly (crescents and chevrons), the broad network
      still removes 82–84% of the familiar network's excess (descriptive).
    - On the not-yet-seen parts of shape-unfamiliar objects, the error falls from 0.437 to 0.104.
    - The library wins only where it holds near-exact copies: squares and triangles at new sizes.
      It loses on crescents and chevrons, which the grammar cannot express well (post hoc
      expressibility analysis).
    - The familiar network still wins on familiar shapes, and breadth costs accuracy there.
    - The library's advantage disappears at high turbidity.
  - **Final checks** (`research/stage_7_7c/final_checks.log`): 01:04–01:20. 146/146 tests pass. Every `--verify` passes: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C training, and 7.7C (1,589).
- 2026-11-30, Stage 7.7D: hypothesis verification against later-revealed evidence.
  - Write-up: `research/stage_7_7d/README.md`. Frozen plan: `research/stage_7_7d/PROTOCOL.md`.
  - **New files only:**
    - `src/underwater_verification.py`
    - `experiments/stage_7_7d{,_pilot}.py`
    - `tests/test_stage_7_7d.py` (7 tests)

    No model was trained; the four Stage 7.7C sources are reused exactly.
  - **Design.** For each source, the system stores its prediction for every unseen cell in object
    coordinates. When a cell is first observed, the source pays its squared error against the
    system's perception. Trust is exp(−η × cumulative loss), with η = 3 chosen on validation
    episodes 256–511. The primary pool is all eight families.
  - **Seeds:** test 775300, bootstrap 775900, held-out shapes 775400, smoke 799821–799826.
  - **Order of work:**
    - the advisor reviewed the design: η grid without 0, η on unused validation episodes, exact
      reuse, a signal-density check, a prespecified arbitration rule
    - an independent code review found no defect that would change results. Three fixes: R4's sign
      handling, the best-source metric, and `--verify` tolerances
    - the pilot chose N = 120
    - 01:53: protocol frozen
    - snapshot: 1,674 files
    - 01:54–02:19: single evaluation
    - `--verify` passed
  - **Verdicts:**
    - **R1 null:** `mixture` ties `library`, the best single source.
    - **R2 supported, small:** verification beats plain averaging, −0.00011 [−0.00019, −0.00004]
      strip Brier.
    - **R3 not supported:** the mixture does not beat every source.
    - **R4 needed:** verification closes only 4% [−1%, 8%] of the gap between averaging and the
      privileged per-family best source.
    - **R5 most:** the mixture removes 68% of the strip excess.
  - **Findings:**
    - Trust moves to the right source: the familiar network for familiar objects, the library for
      large squares.
    - In the not-yet-seen box region of verified frames, error falls (mechanism; not significant
      on the whole strip of those frames).
    - Verification arrives late: only 18–32% of frames are verified.
    - At high turbidity, perception-based verification stops helping.
  - **Final checks** (`research/stage_7_7d/final_checks.log`): 02:24–02:45. 153/153 tests pass. Every `--verify` passes: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C training, 7.7C (1,589) and 7.7D (1,674).
- 2026-11-30, Stage 7.7E: arbitration between imagination sources from a first-frame novelty signal.
  - Write-up: `research/stage_7_7e/README.md`. Frozen plan: `research/stage_7_7e/PROTOCOL.md`.
  - **New files only:**
    - `src/underwater_arbitration.py`
    - `experiments/stage_7_7e{,_pilot}.py`
    - `experiments/stage_7_7e_exploratory_split_bound.py` (post hoc, decided after the verdicts)
    - `tests/test_stage_7_7e.py` (12 tests)

    No model was trained; the Stage 7.7C sources and Stage 7.7D verification are reused exactly.
  - **Design.** Novelty is the log Bayes factor of the broad library over the familiar shapes,
    computed from the system's own memory evidence from the first evidence frame on. It sets the
    prior trust: sigmoid(a − b · novelty) on the familiar network, the rest split over the broad
    sources by ε. Stage 7.7D's verification can update it or be left off. The arbiter and a control
    without novelty (`fixed_prior`) each chose their parameters, and whether to verify, on
    validation episodes 256–511. The primary pool is all eight families.
  - **Seeds:** test 773300, bootstrap 773900, held-out shapes 773400, smoke 799831–799836.
  - **Order of work:**
    - the advisor reviewed the design: the `fixed_prior` control, the snapshot after Stage 7.7D's
      final checks, design checks as validation analogs, the turbidity and ε caveats stated in
      advance
    - design check 3b (validation) showed that verification hurt on top of the novelty prior;
      verification became a validation choice for both rules, and a first pilot was stopped before
      it wrote anything
    - two bugs fixed before the pilot (0/0 weights; a prior that saturated in linear space); both
      are now computed in log space
    - an independent code review and a focused re-review found no remaining defect that changes
      results
    - the pilot chose N = 288, the upper bound
    - 04:00: protocol frozen
    - snapshot: 1,723 files
    - 04:02–05:13: single evaluation
    - `--verify` passed
    - one post hoc analysis: what a perfect familiar/unfamiliar split could close
  - **Verdicts.** Validation chose verification off, so the arbiter is the novelty gate alone.
    - **R1 supported:** the best rule with novelty beats the best rule without it, −0.00064
      [−0.00081, −0.00047] strip Brier.
    - **R2 supported:** it beats Stage 7.7D's verification alone, −0.00060 [−0.00076, −0.00045].
    - **R3 supported:** it beats the best single source (`library`), −0.00073 [−0.00090, −0.00056].
    - **R4 less than half closed:** it closes 37% [28%, 46%] of the gap between averaging and the
      privileged per-family best source. Verification alone closes −0.4% [−4.8%, 3.5%].
    - **R5 most:** it removes 72% of the strip excess (`library` alone: 69%).
  - **Findings:**
    - Novelty separates unfamiliar from familiar shapes (AUROC 0.98–0.99) and acts from the first
      frame: the gain before any verification is twice the gain after it.
    - It works as a two-way split: trust the familiar network on familiar shapes, drop it on the
      others. It does not choose among the broad sources; on the shape-unfamiliar families the
      arbiter is worse than `library`.
    - Verification on top of the novelty prior hurts (+0.00019), except on the shape-unfamiliar
      families.
    - Post hoc: a perfect familiar/unfamiliar split with the same broad mix would close at least
      54% of the gap. The loss is clearest on geometry and combined, where trust left on the
      familiar network cancels the gain.
    - At high turbidity familiar shapes look novel (trust 0.69 instead of 0.92).
  - **Final checks** (`research/stage_7_7e/final_checks.log`): 05:29–05:58 (`final_checks.log`). 165/165 tests pass. Every `--verify` passes: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C training, 7.7C (1,589), 7.7D (1,674) and 7.7E (1,723).
- 2026-11-30, consolidated documents updated through Stage 7.7E, at the user's request.
  - `STAGE_7_REPORT.md` now covers all thirteen studies (7.1–7.6, 7.1-v2, 7.4/7.6-v2,
    7.7A–E). The 7.1–7.6 text is kept, with notes where the re-tests overturned their
    turbidity statements. Conclusions, next steps, compute, deviations, reproduce
    commands and limitations are revised.
  - `hypothesis_status.json` gains entries for the eight later studies (the 7.7C training
    run is its own entry), with each run's frozen verdict names. The 7.2, 7.4 and 7.6
    turbidity statements get pointers to the re-tests; their recorded verdicts are
    unchanged.
  - `experiments/stage_7_manifest.py` covers the same entries; `completion_manifest.json`
    is rebuilt. The 7.1–7.6 entries are unchanged apart from those three pointers.
  - The status table above gains the later studies. `CODE_WALKTHROUGH.md` still covers
    7.1–7.6 only.
  - All of these are living files, excluded from every protected snapshot. None gained a
    seed literal, and the seven seed scans pass.
  - **Re-check after the update** (`final_verification.log`): 06:43–07:11. 165/165 tests pass. Every `--verify` passes with unchanged counts: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C training, 7.7C (1,589), 7.7D (1,674) and 7.7E (1,723).
- 2026-11-30, `CODE_WALKTHROUGH.md` extended through Stage 7.7E, at the user's request.
  - New material:
    - section 3.1 (the v2 renderer)
    - section 4.5 (pieces the later stages share)
    - "What changed from 7.1-v2 on" in section 5
    - stage sections for 7.1-v2, 7.4/7.6-v2 and 7.7A–E in section 6, with the 7.7 chain

    The overview table, terms, run modes, shared helpers, exploratory scripts,
    glossary, rough edges and commands now cover the later studies.
  - Corrected, because no longer true:
    - the known-flaw note (now fixed by 7.1-v2)
    - "the longest function in Stage 7" (now the longest evaluation function)
    - the manifest's `main` link (L40 is now L72)
    - the test count, and the verify commands
  - The file is still living. No protected snapshot lists it, and every seed scan
    exempts it. Its new sections name seeds only by their constants.
  - Checks: all 504 links resolve, every named line anchor lands on its definition,
    and the seven seed scans pass.
  - **Re-check after the update** (`final_verification.log`, which keeps the earlier records below it): 10:11–10:39. 165/165 tests pass. Every `--verify` passes with unchanged counts: 7.1 (525 protected files), 7.2 (792), 7.3 (883), 7.4 (966), 7.5 (970), 7.6 (1,104), 7.1-v2 (1,173), 7.4/7.6-v2 (1,318), 7.7A (1,447), 7.7B (1,511), the 7.7C training, 7.7C (1,589), 7.7D (1,674) and 7.7E (1,723). The seven seed scans pass again after the log was rewritten.
