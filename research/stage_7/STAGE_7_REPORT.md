# Stage 7 consolidated report — generative underwater perception (7.1–7.7E)

Status: COMPLETE through Stage 7.7E (updated 2026-11-30). Thirteen studies, each executed
once and verified; every one from 7.2 on ran under its own frozen protocol with fresh test
seeds:
- the original sequence, 7.1–7.6 (2026-11-28 and 29)
- two re-tests on a corrected simulator: 7.1-v2 and 7.4/7.6-v2 (2026-11-29)
- the 7.7 series on constructing unfamiliar objects: 7.7A–E (2026-11-29 and 30)

The machine-readable companion is `completion_manifest.json` (built by
`experiments/stage_7_manifest.py` from `hypothesis_status.json`). The hand-off log is
`PROGRESS.md`; the 7.7 roadmap is `research/stage_7_7/PROPOSAL.md`.

## What Stage 7 asked

Can a learned system imagine plausible complete objects from incomplete,
degraded underwater optical evidence, predict how they move, revise those
imaginings when evidence contradicts them, and do so for objects it has never
learned — without forcing them into familiar categories?

The 7.7 series then asked how a system could construct an accurate representation
of an object it has never learned: from object-centric memory, generic structure,
broad compositional experience, verification against later evidence, and
arbitration between these sources.

Everything runs in the Stage 7.1 simulator: a 2-D, unitless optical toy
(64 × 64 RGB, 12 frames, one moving object, exponential attenuation, water
veil, Gaussian blur as a scattering proxy, sensor noise, a moving missing-data
strip with a supplied validity mask). It is not a calibrated ocean model; no
sonar, real data or multimodal fusion is involved. From Stage 7.1-v2 on, the
strip is a physically ordered opaque occluder (the v2 renderer), so hidden light
no longer leaks; Stages 7.4/7.6-v2 and 7.7A–E all use it.

## How the evidence was protected

- **No stage modified an earlier stage's files.** Each stage hashes every earlier
  file before its single run (`research/stage_7/protected_sha256_before_stage_7_*.json`,
  from 792 files before Stage 7.2 to 1,723 before Stage 7.7E), and its `--verify`
  re-checks them. Living Stage 7 documents (this report, `PROGRESS.md`, the status
  files, the manifest builder) are excluded from every snapshot.
- **Frozen protocols and fresh seeds.** Each stage from 7.2 on has its own frozen
  protocol (`research/stage_7_*/protocol.json`; runners refuse to run if their settings
  differ) and its own test seed. Every protocol from 7.3 on was frozen before any of
  its test results existed. From 7.1-v2 on:
  - unit tests scan the repository to show that the new seeds were never used before
  - a power pilot on a dedicated smoke seed sets the scene count before the freeze

  From 7.4/7.6-v2 on, protocols also pin the SHA-256 of the analysis code.
- **One run per stage.** Each confirmatory test evaluation ran exactly once.
  Clearly labelled exploratory analyses followed:
  - 7.2 and 7.5 from the saved raw metrics
  - 7.6 re-rendered its test scenes for a model-free intensity analysis
  - 7.1-v2, 7.7A, 7.7B, 7.7C and 7.7E each have post hoc scripts, named as such
- **No leaked information.** Learned models never receive object identity, hidden
  occupancy, clean frames, future frames when forecasting, true positions/velocities,
  family labels or held-out templates. Familiar and unfamiliar test objects share
  identical nuisance draws (paired scenes).
- **Every run has a `--verify` mode.** All check artifact and source hashes and the
  protected files, and rebuild every summary number from the raw metrics.
  - 7.1 also replays every array.
  - 7.2–7.4 also regenerate all data from seeds and replay test scenes from the saved
    checkpoints (exact on this machine).
  - 7.5 and 7.6 do not replay scenes.
  - From 7.1-v2 on, `--verify` regenerates every test scene with the no-leak checks
    re-run, and replays scenes exactly.
  - The 7.7 series also re-derives every calibration and validation selection.
- **Reviews.** An independent code review preceded every test run from 7.4 on (for
  7.1-v2 it came after the freeze, before the run). Stages 7.1-v2 and 7.7C–E also had a
  design review before their freeze.
- **Privileged references** (simulator-informed references, family oracles, the
  per-family best source) are always labelled as such.

## Stage results

### 7.1 — environment (verified, frozen)
32 tests pass; 1,088 arrays replay exactly; 525 earlier files unchanged.

### 7.2 — perception (complete)
Details: `research/stage_7_2/README.md`.
- Learned perception reconstructs hidden familiar geometry well (temporal:
  unseen balanced Brier 0.017, recall 0.95, precision 0.98, ECE 0.001) and
  far better than background-only baselines (0.44–0.50). Memory helps
  (temporal − frame-only −0.008 [−0.012, −0.004]; deep region −0.018).
- The learned models sit close to a privileged simulator-informed reference
  (gap +0.004 balanced Brier).
- Contradicted: high turbidity made hidden reconstruction *better*. Exploratory
  analysis traced this to the simulator blurring before masking (leaked light).
  **Superseded by 7.1-v2:** the reversal was leakage; without it turbidity costs
  a little.
- Unfamiliar shapes are forced into familiar ones: hidden-region IoU ≈ 0.13,
  plain Brier worse than predicting nothing, and (exploratory) even visible
  crescents are segmented with IoU 0.52–0.61 versus 1.00 for an intensity threshold.

### 7.3 — generative imagination (complete)
Details: `research/stage_7_3/README.md`.
- The pre-registered CVAE collapsed into a deterministic predictor (validation
  KL ~0.0007 nats/frame; sample diversity 0.0001): it matches a single
  reconstruction on every metric, so its dependency ablation is uninformative.
  Reported as a negative result about this design; not fixed post hoc.
- The structured catalog model (learned distribution over familiar template ×
  position × velocity, supplied renderer) is the only learned generator whose
  diversity is coherent and useful: energy score 0.014 (CVAE 0.032), coverage
  0.95, all samples valid, log p(exact true mask) −0.48 nats vs ~−29 for
  pixel-wise models; shuffling its samples costs 0.027 coverage.
- Independent pixel sampling "looks" diverse but 37% of its samples are not
  single coherent objects — diversity is not the same as useful uncertainty.
- No learned generator ever covers a crescent or chevron (best-of-32 IoU
  0.14–0.20); a privileged reference with the right templates covers 0.92.

### 7.4 — predictive imagination (complete)
Details: `research/stage_7_4/README.md`.
- A learned temporal forecaster predicts the object 1–4 frames ahead with
  future Brier 0.005 (persistence 0.035, frame-only 0.024) and predicts the
  future sensor image in the object region with RGB error 0.025 (last frame
  0.116).
- The trajectory CVAE (one latent → whole future) did not collapse: it covers
  the true future in 55% of forecasts vs 12% for independent sampling, and
  time-shuffling its samples costs 0.10 coverage. But its imagined objects are
  rarely physical (39% valid, 9% rigid motion): shapes blur over the horizon.
- Supplied simulator physics (catalog rollout) dominates for familiar objects
  (97% coverage) but has zero support for unfamiliar ones, where the learned
  forecaster generalizes better (0.083 vs 0.159 balanced Brier; exploratory).
- Turbidity again did not degrade predictions, as predicted from 7.2.
  **Overturned by 7.4/7.6-v2:** without leakage, turbidity degrades forecasts by
  about 4%.

### 7.5 — belief revision (complete)
Details: `research/stage_7_5/README.md`.
- Beliefs over 60,000 imagined trajectories, learned evidence (β = 0.03 chosen
  on validation), amortized proposals from the 7.3 structured model.
- From a strongly wrong prior (P(truth) = 0.05), regenerative and fresh
  inference recover in ~99% of episodes (exact Bayes 0.991); persistent and
  resample-only inference stay wrong (0.06–0.08). Their failures are almost
  entirely "cannot generate": the right hypothesis is never imagined.
- Regeneration fails only where exact inference fails too. Fresh inference has
  no memory: two decoy frames drive its belief in the truth to 0.02 (exact
  0.86, regenerative 0.93). Regeneration's smaller dip than exact Bayes is
  particle impoverishment (~4 unique hypotheses), not better reasoning.
- The evidence is strong relative to the priors; remaining errors are confined
  to the widest occluder, where the learned likelihood trails the privileged
  simulator likelihood (0.94 vs 1.00).

### 7.6 — unfamiliar object discovery (complete)
Details: `research/stage_7_6/README.md`.
- No learned system reconstructs objects outside its training distribution:
  hidden-region balanced Brier familiar 0.018 vs geometry 0.136, frozen
  confirmatory polygons 0.091 (C1 supported, +0.073 [+0.061, +0.089]), and
  20-px objects 0.339. Learned generators almost never cover an unfamiliar
  object: CVAE coverage 0 for crescent/chevron/polygons and ≤ 3% for the size
  shifts. The one partial success is a pure size change: 32% (10 px) and 19%
  (20 px) of CVAE samples match the whole true object.
  A privileged oracle that knows the true family reaches 0.002–0.046, so the
  evidence suffices — the hypothesis space and learned prior are what fail.
- Failure is local distortion rather than whole-object forcing: hidden parts
  are completed as familiar parts (agreement with the familiar completion
  0.64–0.81 vs truth 0.14–0.41), but only 2.7% of CVAE samples on polygons are
  whole familiar-looking objects (C2 null). The familiar size is imposed.
- Static perception generalizes to unfamiliar (diagonal) motion; forecasting
  does not (future balanced Brier 0.033 → 0.125).
- The models' own uncertainty barely flags novelty (AUROC 0.51–0.80), but an
  explicit evidence-versus-familiar-explanation misfit detects every shift
  (AUROC 0.93–1.00; polygons 0.996, C3 supported), including motion. Using
  it to abstain reliably *rejects* unfamiliar objects (in a 50/50 pool,
  keeping the least-novel half is essentially keeping the familiar half); it
  does not handle them better.
- Its turbidity statement ("turbidity again slightly helps") was **not upheld by
  7.4/7.6-v2**: the benefit was leakage.

### 7.1-v2 — a physically ordered occluder, and the turbidity re-test (complete)
Details: `research/stage_7_1_v2/README.md`.
- **The fix.** The strip became an opaque occluder composited into the scene before
  attenuation, blur, noise and clipping. A hidden object now leaves every pixel
  identical to an empty scene. Clean water and a zero-width strip are bit-identical
  to 7.1. The six 7.2 networks were retrained on v2 images, with the identical recipe
  and seeds.
- **Q1 supported, small.** Without leakage, turbidity hurts hidden-region
  reconstruction: high − clean +0.0013 [+0.0009, +0.0018] unseen balanced Brier
  (+6%), deep +0.0021 [+0.0014, +0.0029]; every seed agrees. The cost is conditional
  on the chosen occluder, whose dark halo exists only in turbid water.
- **Q2 supported: the 7.2 reversal was leakage.**
  - On the same fresh scenes the 7.1 renderer replicates it: −0.0109 [−0.0148,
    −0.0075].
  - The matched reference interaction is +0.0108 [+0.0072, +0.0149].
  - On fully hidden frames the 7.1 leak lets the ideal observer recover 65% of the
    hidden object at high turbidity; in v2 it recovers none.
- **Ideal observer.** Its own cost is negligible (+0.0001 plain Brier). Networks
  trained on leaky images overstate the v2 cost about 30×.

### 7.4/7.6-v2 — forecasting and discovery re-tested without leakage (complete)
Details: `research/stage_7_4_7_6_v2/README.md`.
- The nine 7.4 models were retrained on v2 images (identical recipe and seeds); the
  v2 perception networks came from 7.1-v2.
- **7.4's "turbidity does not degrade forecasts": overturned.**
  - High − clean: temporal forecaster future Brier +0.00024 [+0.00002, +0.00041];
    trajectory CVAE energy +0.0021 [+0.0015, +0.0028]. Each is about +4%; the log
    score is null.
  - The 7.4 result was leakage: the 7.1 replication gives −0.00062 [−0.00120,
    −0.00014]; the reference interaction is +0.00105 [+0.00040, +0.00187].
- **7.6's "turbidity slightly helps": not upheld.**
  - The frozen rule is null: polygons unseen +0.0020 [−0.00001, +0.0043], deep
    −0.0001 [−0.0042, +0.0044]. Both intervals exclude the 7.6 benefit.
  - The benefit was leakage: the 7.1 replication gives −0.0120 [−0.0190, −0.0059];
    the family-oracle interaction is +0.0171 [+0.0099, +0.0260].
  - The secondary evidence points to a small cost (pooled unfamiliar +0.0023
    [+0.0014, +0.0031]).
- Models trained on 7.1 images overstate the v2 cost 4–7×.

### The 7.7 series: constructing unfamiliar objects

The user authorized 7.7A and 7.7B one at a time, then 7.7C, 7.7D and the arbitration
study together, the last only if 7.7D found it needed (it did; roadmap:
`research/stage_7_7/PROPOSAL.md`). All use the v2 renderer and the six 7.6 shifted
families plus the familiar family; 7.7C–E add an eighth, held-out compositions of
learned parts. The primary metric from 7.7B on is plain Brier on the whole hidden
strip. Evaluation is privileged: the validity mask is supplied, and pixel categories
use the true positions. Still not authorized: full program induction, category
creation, training a large generative model.

### 7.7A — object-centric memory (complete)
Details: `research/stage_7_7a/README.md`.
- Memory in object coordinates, with estimated rigid motion and a shape-agnostic
  perception. No model was trained.
- **R1 supported.** On already-seen hidden parts of unfamiliar objects, memory beats
  the v2 temporal network: −0.200 [−0.214, −0.186] balanced Brier (clean water 0.021
  vs 0.278).
- **R2 supported.** Estimating the motion costs +0.031 [+0.026, +0.038] against true
  motion (+0.052 at high turbidity).
- **R3 less than half.** Memory where it has evidence, the network elsewhere, removes
  36% [32%, 41%] of the network's hidden-region excess over the family oracle. The
  excess splits as:
  - 45% in parts seen earlier; memory removes 80% of it (100% with true motion and
    perfect perception)
  - 24% in parts first seen later
  - 31% in parts never seen

  "Most" was out of reach by the geometry of occlusion (ceiling 0.449).
- On familiar shapes the learned prior beats memory, especially in turbid water.

### 7.7B — generic structural completion (complete)
Details: `research/stage_7_7b/README.md`.
- Where memory is silent: proximity, smoothness (harmonic interpolation) or closure
  (convex hull), calibrated on familiar validation data. No model was trained.
- **R1, R2 supported.** Against the network: smoothness −0.0074 [−0.0089, −0.0059]
  strip Brier, closure −0.0056 [−0.0070, −0.0042]. In the not-yet-seen parts
  (categories 3 + 4), smoothness takes plain Brier from 0.315 to 0.166 (oracle 0.041).
- **R3, R4 supported.** Smoothness adds to proximity (−0.0026 on the strip); closure
  adds a little (−0.0008).
- **R5 unresolved.** Memory + smoothness removes 0.545 [0.487, 0.601] of the network's
  strip excess (memory alone 0.292); 76% on the shape-unfamiliar families (post hoc).
- **Ceiling.** With perfect evidence, smoothness removes 47% of the not-yet-seen
  excess: generic priors cannot know how far an object extends. On familiar shapes
  the network wins.

### 7.7C — compositional imagination (complete)
Details: `research/stage_7_7c/README.md`.
- **Broad experience.** 4,096 part-grammar shapes (unions of 1–3 rotated rectangles,
  ellipses or triangles), used two ways:
  - Bayesian inference over shape and position with that library (`library`)
  - the small 7.2 network architecture trained on the same shapes (three seeds, its own
    frozen training protocol)
- **R1 supported, small.** The library beats the same-experience network: −0.00060
  [−0.00086, −0.00033] strip Brier. **R2 supported:** it beats smoothness, −0.00100
  [−0.00134, −0.00070].
- **R3a null.** On held-out compositions of the parts, the library ties the network
  (−0.00005 [−0.00049, +0.00037]). R3b: it beats smoothness there.
- **R4 most.** Memory + library removes 70% [66%, 74%] of the familiar network's
  strip excess; memory + the broad network 67%; memory + the familiar network 37%.
- **Breadth of experience is the big step.** The library wins only where it holds
  near-exact copies (simple shapes at new sizes) and loses on crescents and chevrons,
  which the grammar cannot express well (post hoc). A finite library is not a
  compositional model.

### 7.7D — verifying imagination against revealed evidence (complete)
Details: `research/stage_7_7d/README.md`.
- Each source's predictions for unseen cells are kept in object coordinates and
  scored against the system's own perception when the cells are first observed.
  Trust ∝ exp(−η × loss), with η = 3 chosen on validation.
- **It works but comes late.** Trust moves to the right source: the familiar network
  for familiar objects, the library for large squares. Error falls in the
  not-yet-seen parts of verified frames (mechanism). But only 11–32% of frames reach
  the verified phase.
- **R1 null:** it ties the library (−0.00010 [−0.00026, +0.00006]). **R2 supported,
  small:** it beats averaging (−0.00011 [−0.00019, −0.00004]). **R3 not supported.**
  **R5 most** (68%).
- **R4 needed.** Verification closes 4% [−1%, 8%] of the gap between averaging and
  the privileged per-family choice of source.

### 7.7E — arbitration from a first-frame novelty signal (complete)
Details: `research/stage_7_7e/README.md`.
- Novelty is the log Bayes factor of the broad library over the familiar shapes,
  from the system's own memory, available from the first evidence frame. It sets the
  trust in the familiar network. Validation chose verification off.
- **R1–R3 supported.** It beats the best rule without novelty (−0.00064 [−0.00081,
  −0.00047] strip Brier), verification alone (−0.00060) and the best single source
  (−0.00073), in clean and turbid water.
- **R4 less than half.** It closes 37% [28%, 46%] of the arbitration gap;
  verification alone closes −0.4% [−4.8%, +3.5%]. **R5 most** (72%; the library alone
  69%).
- **A two-way split.** It trusts the familiar network on familiar shapes and drops it
  elsewhere. It does not choose among the broad sources, and on the shape-unfamiliar
  families it is worse than the library. Verification on top of it hurts, except
  there.
- **What is left** (post hoc): a perfect familiar/unfamiliar split would close at
  least 54%. Part of the loss is trust left on the familiar network, mostly in frames
  before any evidence on geometry and combined. At high turbidity familiar shapes
  look novel (trust 0.69 instead of 0.92).

## Overall conclusions

1. **Imagination works where the hypothesis space is right.** For familiar
   objects, learned perception reconstructs hidden geometry close to a
   privileged Bayesian reference (7.2), structured generative hypotheses carry
   coherent uncertainty (7.3), learned temporal models forecast and predict
   sensory consequences (7.4), and regenerative inference revises wrong
   beliefs about as well as exact inference (7.5).
2. **The dominant failure is "cannot generate".** Wrong beliefs persist when
   the right hypothesis is never imagined (7.5), and unfamiliar objects are
   almost never imagined (7.3, 7.6): catalog models have zero support and
   pixel models complete hidden parts with familiar parts and familiar sizes.
3. **Two negative results about generative design.** A standard CVAE collapsed
   to a deterministic predictor for static shapes (7.3) and produced
   non-rigid, blurring futures (7.4); diversity and useful uncertainty are not
   the same thing, in either direction.
4. **The system can know that it does not know.** Evidence-versus-explanation
   misfit flags unfamiliar shape, size and motion nearly perfectly (7.6). A
   related signal (7.7E) now decides whom to trust from the first frame.
5. **A simulator artifact shaped the turbidity results, and is fixed.** Blurring
   before masking leaked hidden light, so turbidity appeared to help (7.2, 7.4,
   7.6). With a physically ordered occluder (7.1-v2) the reversals vanish:
   turbidity costs a little, about +6% in hidden-region reconstruction and +4% in
   forecasting, and the 7.6 benefit is gone. Models trained on leaky images
   overstate the corrected cost 4–30×.
6. **Unfamiliar objects can largely be constructed from evidence plus broad
   experience** (7.7A–C).
   - Memory solves most of what was seen (80% of that category).
   - Generic smoothness fills part of the rest.
   - Broad part-based experience is the largest step: 67–70% of the familiar
     network's strip excess removed, against 37% with familiar experience.
   - Explicit Bayesian inference over a finite library adds little, and does not
     handle new combinations of parts better than a network.
7. **Choosing whom to trust is now the main lever** (7.7D–E). No single source
   wins everywhere. Verification picks the right source but too late; a
   first-frame novelty signal works (37% of the arbitration gap) but makes only a
   familiar/unfamiliar split.
8. **Turbidity acts through perception throughout 7.7.** Blurred pixels are missed
   (memory), mis-perceived (verification) and read as novelty (arbitration).

## Recommended next steps (not started)

The original list, with its status:
- Stage 7.1-v2 simulator with the occluder applied before scattering, and
  re-tests of the turbidity effects: **done** (7.1-v2, 7.4/7.6-v2).
- Hypothesis-space expansion triggered by the misfit detector: **partly done** in
  the 7.7 series (memory, generic priors, a part-based library, verification,
  arbitration), without program induction.
- Broader training distributions: **partly done** (7.7C trained the 7.2 perception
  architecture on part-grammar shapes).
- A collapse-resistant generator (discrete mixture heads or free bits), with
  its own protocol and test seed: not started.

New candidates from 7.7E (each needs its own authorization):
- measure how much error sits in frames before any object evidence (no stored
  split yet); if it matters, give those frames a trust that does not depend on
  the validation mix
- keep the novelty gate between familiar and broad knowledge, and use
  verification only to choose among the broad sources
- make novelty account for perception quality, so that blur does not read as
  novelty

Still not authorized: full probabilistic program induction, category creation,
training a large generative model. The roadmap's later stages (acoustic
perception, optical–acoustic fusion, real underwater data) are not started.

## Compute and model capacity

All on one MacBook Pro M4 Pro (24 GB), Apple MPS; batch 16, AdamW, cosine
schedule; selection on familiar validation data only. Times are wall-clock;
some phases shared the GPU with another job.

| model (stage) | parameters | epochs | selected epochs (3 seeds) | training minutes per seed |
|---|---:|---:|---|---|
| frame-only perception (7.2) | 444,801 | 15 | 13, 13, 13 | 8.2–8.6 |
| temporal perception (7.2) | 444,801 | 15 | 11, 10, 12 | 8.3–14.2 |
| CVAE (7.3) | 621,185 | 15 | 12, 11, 9 | 15.5–16.9 |
| structured catalog (7.3) | 445,560 | 15 | 11, 10, 9 | 14.5–15.3 |
| frame-only forecaster (7.4) | 445,296 | 10 | 10, 10, 10 | 10.5–11.9 |
| temporal forecaster (7.4) | 445,296 | 10 | 10, 10, 10 | 10.3–10.6 |
| trajectory CVAE (7.4) | 622,469 | 10 | 10, 9, 10 | 8.6–10.2 |

Later training (all under frozen training protocols, verified):

| stage | what was trained | wall time |
|---|---|---|
| 7.1-v2 | the six 7.2 networks, on v2 images (identical recipe and seeds) | 49 min for all six |
| 7.4/7.6-v2 | the nine 7.4 models, on v2 images (identical recipe and seeds) | 60 min for all nine |
| 7.7C | three broad perception networks (7.2 architecture, own recipe) on 4,096 grammar shapes | 23 min for all three |

7.7A, 7.7B, 7.7D and 7.7E trained nothing.

| stage | test scenes | samples / particles | evaluation wall time |
|---|---:|---|---|
| 7.2 | 240 | — | 12.9 min (3.2 s/scene) |
| 7.3 | 180 | K = 32 masks per frame | 50.3 min |
| 7.4 | 150 | K = 32 trajectories per forecast | 59.4 min |
| 7.5 | 96 | N = 128 particles; allowance N proposals + 2N full-history evaluations per frame | 23.2 min |
| 7.6 | 96 + 96 | K = 16 | 49.0 min |
| 7.1-v2 | 720 | — | 17.5 min |
| 7.4/7.6-v2 | 150 forecasting + 264 discovery | K = 32 trajectories per forecast | 68 min |
| 7.7A | 288 × 7 families × 2 shapes × 3 conditions | — | 18 min |
| 7.7B | 192 × 7 × 2 × 3 | — | 17 min |
| 7.7C | 168 × 8 × 2 × 3 | library of 4,096 shapes | 27 min |
| 7.7D | 120 × 8 × 2 × 3 | — | 23 min |
| 7.7E | 288 × 8 × 2 × 3 | — | 70 min |

Capacity caveats: both CVAEs have about 40% more parameters than the
networks they are compared with (this does not favour their conclusions,
which were negative or mixed). All six 7.4 forecasters selected their final
epoch, so the 10-epoch budget (chosen from 7.2's validation curves) may have
under-trained them; their reported advantage is therefore a lower bound.

## Deviations, errors found, and how they were handled

All are also logged with timestamps in `PROGRESS.md`, and each stage README lists its
own in full.

1. **Smoke runs touched real test data (7.2, 7.3).** Early smoke runs evaluated
   the first scenes of the real test seeds. 7.2: throwaway 1-epoch networks
   on 6 scenes; it motivated the deep-unseen region, added before freezing.
   7.3: frozen 7.2 models seen on 3 scenes, so 7.3 moved to a fresh test seed
   (730310; 730300 burned). From then on smoke runs used dedicated seeds.
2. **Training before the previous stage closed (7.3, 7.4).** Deliberate:
   protocols were frozen first and training used only training/validation
   data, so training could not be influenced by earlier test results.
3. **Independent code review before the 7.4–7.6 test runs** found five bugs
   that changed no prespecified point estimate; all were fixed before those
   runs: 7.4 zero-support averaging order and a clamped log-likelihood; 7.5
   frame-0 resampling and shared random streams; 7.6 halved bootstrap
   replicates. 7.3's factorized log-probability (already run) keeps the clamp,
   disclosed in its README.
4. **An exploratory analysis bug (7.2 E2)**: mixed numpy indexing; the wrong
   output is kept and marked INVALID next to the corrected `_v2`.
5. **CVAE posterior collapse (7.3)** was seen in validation telemetry during
   training; the frozen design was not changed after the fact.
6. **Protected-snapshot scope**: snapshots were made to exclude living Stage-7
   files and later-stage drafts, so later edits cannot break an earlier
   stage's `--verify`.
7. **Reviews in the later stages.** Every defect found was fixed before the test run.
   - 7.1-v2: the review came after the freeze and found no logic error; its fixes
     were code-only and are listed in that protocol.
   - 7.4/7.6-v2: no error that changes a result. After the pilot the runner changed
     in one line only (the scene count).
   - 7.7A: two defects that would have changed results (float32 rounding dropped
     locations seen once; background noise biased the motion estimate).
   - 7.7B: one defect that would have changed results (the hull distance outside the
     hull). A probability floor that favoured two priors was removed by an isotonic
     calibration, on validation data only.
   - 7.7C: smoke and pilot held-out shapes were given their own random streams.
   - 7.7D: R4's sign handling, the privileged best-source metric, and `--verify`
     tolerances.
   - 7.7E: 0/0 arbiter weights, and a prior that saturated in linear space (it
     would have changed results). Both are now computed in log space.
8. **One structural change before a freeze (7.7E).** Validation showed that
   verification hurt on top of the novelty prior. Whether to verify therefore became
   a validation choice for both rules, and a pilot already running was stopped before
   it wrote anything.
9. **A threshold near a ceiling (7.7A).** R3's "most" threshold sat above memory's
   attainable share (0.449). This is disclosed in the stage README; the threshold was
   not changed.

## Reproduce

From the repository root with the existing `.venv` (Python 3.12, torch 2.15,
Apple MPS; CPU fallback works but is slow):

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -v   # 165 tests
.venv/bin/python experiments/stage_7_1.py --verify results/stage_7_1/20261128_optical_v2
.venv/bin/python experiments/stage_7_2.py --verify results/stage_7_2/20261128_perception_v1
.venv/bin/python experiments/stage_7_3.py --verify results/stage_7_3/20261128_imagination_v1
.venv/bin/python experiments/stage_7_4.py --verify results/stage_7_4/20261128_prediction_v1
.venv/bin/python experiments/stage_7_5.py --verify results/stage_7_5/20261128_belief_v1
.venv/bin/python experiments/stage_7_6.py --verify results/stage_7_6/20261128_discovery_v1
.venv/bin/python experiments/stage_7_1_v2.py --verify results/stage_7_1_v2/20261129_turbidity_v1
.venv/bin/python experiments/stage_7_4_7_6_v2.py --verify results/stage_7_4_7_6_v2/20261129_retest_v1
.venv/bin/python experiments/stage_7_7a.py --verify results/stage_7_7a/20261129_memory_v1
.venv/bin/python experiments/stage_7_7b.py --verify results/stage_7_7b/20261129_completion_v1
.venv/bin/python experiments/stage_7_7c_train.py --verify results/stage_7_7c/20261129_broad_v1
.venv/bin/python experiments/stage_7_7c.py --verify results/stage_7_7c/20261130_compositional_v1
.venv/bin/python experiments/stage_7_7d.py --verify results/stage_7_7d/20261130_verification_v1
.venv/bin/python experiments/stage_7_7e.py --verify results/stage_7_7e/20261130_arbitration_v1
.venv/bin/python experiments/stage_7_manifest.py
```

`zsh research/stage_7_7e/run_all_verifies.sh <log file>
results/stage_7_7e/20261130_arbitration_v1` runs the tests and every `--verify` above
and records exit codes and counts; `final_verification.log` is its latest record.

To re-execute a stage from scratch, use a new output folder (runners refuse
to overwrite) with the commands in each stage README. Training on MPS is not
bit-reproducible across machines; evaluation from saved checkpoints is.

## Limitations that apply to all of Stage 7

- One simplified 2-D optical toy. Not a calibrated ocean model; no sonar, no real
  data. Through 7.6 the scattering blur was applied before the occluder mask, which
  leaked hidden light; the 7.1–7.6 turbidity statements describe that renderer. From
  7.1-v2 on, the order is physical.
- Two familiar shapes, one motion family; "learned prior" means little more
  than two templates and cardinal motion. 7.7C broadened experience to a
  part grammar of 4,096 shapes.
- Structured models and references use the simulator's own renderer and
  transition; their success is not evidence of learned physics.
- The 7.7 evaluations are privileged: the validity mask is supplied, pixel
  categories use the true positions, and the per-family best source is chosen
  in-sample.
- Three training seeds per learned model; intervals are scene-bootstrap
  intervals conditional on those models, not training-population intervals;
  no multiplicity correction across the many prespecified contrasts (each study
  names its primaries).
