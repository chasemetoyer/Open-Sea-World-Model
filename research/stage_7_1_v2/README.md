# Stage 7.1-v2: a physically ordered occluder, and the turbidity re-test

**Status:** complete. The run was executed once, on 2026-11-29, and verified.
- Frozen plans: [`PROTOCOL.md`](PROTOCOL.md), `training_protocol.json` (sha256
  `69ecf528…03f3dc`) and `protocol.json` (sha256 `0fa052d3…874249`).
- Evidence: `results/stage_7_1_v2/20261129_turbidity_v1/`, with the generated
  `REPORT.md`.
- Stage 7.1 and every Stage 7.2–7.6 file are unchanged; earlier `--verify`
  runs pass (see the end of this file).

## Verdict

**Q1. Without leakage, does turbidity hurt hidden-region reconstruction?
Supported, but the effect is small.**
- The primary predictor is the temporal network retrained on v2 images. Going
  from clean to high turbidity raises its unseen-region balanced Brier by
  **+0.0013 [+0.0009, +0.0018]** (0.0216 → 0.0229, +6%). Its deep-unseen
  balanced Brier rises by **+0.0021 [+0.0014, +0.0029]** (0.0357 → 0.0378, +6%).
- Plain Brier, a proper score, agrees: +0.0002 [+0.0001, +0.0003].
- All three network seeds agree (+0.0010, +0.0013, +0.0016).
- Low turbidity left the means essentially unchanged (0.0216 vs 0.0215). This
  was not a prespecified contrast, so no interval was computed.
- The cost is conditional on the chosen occluder. Its dark halo exists only in
  turbid water, so it falls entirely inside high − clean. A background-matched
  occluder would add no halo. The ideal observer is immune because it knows
  the halo.

**Q2. Was the Stage 7.2 reversal ("turbid water helps") a leakage artifact?
Supported.**
- On the same fresh scenes rendered by the frozen 7.1 renderer, the reversal
  replicates: frozen 7.2 temporal network, high − clean −0.0109 [−0.0148,
  −0.0075]; 7.2 reported −0.0101.
- With the v2 renderer, the reversal disappears for an observer that knows
  either renderer exactly. The reference interaction is +0.0108 [+0.0072,
  +0.0149].
- On frames where the object is completely hidden, the 7.1 leak alone lets the
  ideal observer recover 65% of the hidden object's pixels at high turbidity.
  In v2 it recovers none, at any turbidity.

**Ideal observer (T2).** The mechanical label is "turbidity costs information",
but the cost is negligible: +0.0001 [+0.00001, +0.00026] plain Brier, carried by
34 of 720 scenes. In v2 an image depends only on the visible part of the object,
and an ideal observer still recovers that part almost perfectly at these
turbidities.

## What was built

| File | Role |
|---|---|
| `src/underwater_environment_v2.py` | Stage 7.1-v2 renderer. The strip becomes an opaque occluder composited into scene radiance and depth before attenuation, blur, noise and clipping. The docstring lists every difference from 7.1 |
| `src/underwater_benchmark_v2.py` | Stage 7.2 scene draws rendered with v2; renders one scene with both renderers; this study's fresh seeds |
| `src/underwater_reference_v2.py` | Privileged exact-enumeration reference for the v2 observation model: a subclass of the frozen 7.2 reference with new per-frame statistics |
| `experiments/stage_7_1_v2_train.py` | Part 1: the six 7.2 networks retrained on v2 renders (only the renderer differs) |
| `experiments/stage_7_1_v2_pilot.py` | Power pilot on smoke seed 799774, which set the scene count |
| `experiments/stage_7_1_v2.py` | Part 2: single test evaluation, statistics, mechanical verdicts, figures, report, `--verify` |
| `experiments/stage_7_1_v2_exploratory.py` | One post hoc analysis, labelled as such |
| `tests/test_stage_7_1_v2.py` | 16 tests: equivalence to 7.1, no leakage, reference maths, fresh seeds |

## The v2 simulator: every difference from Stage 7.1

- Stage 7.1: `I = clip(blur(J·T(D) + B·(1−T(D))) + noise)`, then strip pixels
  are zeroed.
- Stage 7.1-v2: first `J' = J` and `D' = D`, with every strip pixel replaced by
  the occluder. Then the identical 7.1 optics run on `J', D'`. Then strip pixels
  are zeroed.

There are exactly two differences:

1. **Order of image formation.** The occluder enters the scene before
   attenuation, scattering (blur), noise and clipping. In 7.1 the strip was only
   a validity mask applied after all the optics.
2. **One new scene element, the occluder.** It is a matte body with the 7.1
   background albedo (0.035, 0.045, 0.055) at depth 1.0, in front of every
   object (objects sit at depth 2–6, the background at 8). Its footprint is
   exactly the 7.1 strip.
   - Under water it is less veiled than the far background. So at turbidity > 0
     its blurred silhouette darkens visible pixels within the blur radius: a
     "halo", the same whatever the hidden object does.
   - It is never seen in clean water.

**Unchanged:** latent episodes and scene sampling, the sensor-packet interface,
validity masks, the conditions and coefficients, the depth-independent blur, the
noise stream, clipping, and the zero fill.

**Idealization.** v2 neglects scattering of hidden light that happens *behind*
the occluder, as if the occluder sat just in front of the object. Stage 7.1 is
the opposite idealization: all scattering happens in front of the mask, as for
missing data at the sensor. A real occluder lies somewhere between the two.

**Verified by unit tests, all passing:**
- The clean condition and a zero-width strip are bit-identical to 7.1.
- An object entirely behind the occluder leaves every pixel bit-identical to an
  empty scene in clean, low and high water and under random training optics.
  The same object leaks under 7.1.
- Frames depend only on the visible part of the object.
- Pixels beyond the blur radius of the strip equal 7.1.
- Noise-free v2 frames follow the linear identity the reference relies on.
- The reference's sufficient statistics equal brute-force blurs, including at
  the image corners and with a wrap-around strip, and match the 7.2 reference
  in clean water.

The two key properties (clean frames identical to 7.1; frames independent of
hidden object pixels) were also checked at run time on every test scene and
re-checked by `--verify`.

## Design (full details: [`PROTOCOL.md`](PROTOCOL.md))

**Test set.** Fresh seed 771300, used nowhere before (unit-tested). It has 720
paired scenes, with familiar shapes only (square and triangle) and strip widths
6, 16 and 26 px. Each scene is rendered from one latent episode by **both**
renderers, in the three exact 7.1 conditions.

**Predictors:**
- the frozen 7.2 frame-only and temporal networks (checkpoint hashes frozen)
- the same networks **retrained on v2 images**, with an identical recipe,
  seeds and training scenes; only the renderer differs
- the privileged reference matched to each renderer
- the all-empty and coordinate-prior baselines

**Why retrain.** The frozen networks learned from leaky images. Their mismatch
to v2 is zero in clean water (v2 equals 7.1 there) and grows with turbidity, so
their high − clean contrast is biased.

**Statistics.** Scene-paired bootstrap with 2,000 resamples. The verdicts come
from rules frozen before the run and are applied by code.

## Results

Unseen-region balanced Brier is the mean over familiar shapes and network
seeds. Lower is better. "high − clean" is the scene-paired 95% interval; ‡ marks
a prespecified contrast.

| predictor | images | clean | low | high | high − clean |
|---|---|---:|---:|---:|---|
| temporal network retrained on v2 | v2 | 0.0216 | 0.0215 | 0.0229 | **+0.0013 [+0.0009, +0.0018]** ‡ primary |
| privileged temporal reference | v2 | 0.0160 | 0.0160 | 0.0165 | +0.0005 [+0.0001, +0.0012] ‡ |
| frozen 7.2 temporal network | v2 | 0.0232 | 0.0233 | 0.0647 | +0.0415 [+0.0378, +0.0452] ‡ (confounded) |
| frozen 7.2 temporal network | 7.1 | 0.0232 | 0.0182 | 0.0123 | −0.0109 [−0.0148, −0.0075] ‡ |
| privileged temporal reference | 7.1 | 0.0160 | 0.0099 | 0.0058 | — |
| temporal network retrained on v2 | 7.1 | 0.0216 | 0.0211 | 0.0144 | — |

Deep-unseen region (more than 5 columns inside the strip; 303 scenes):

| predictor | images | clean | high | high − clean |
|---|---|---:|---:|---|
| v2-trained temporal network | v2 | 0.0357 | 0.0378 | **+0.0021 [+0.0014, +0.0029]** ‡ primary |
| privileged temporal reference | v2 | 0.0273 | 0.0282 | +0.0009 [+0.0002, +0.0021] ‡ |
| frozen 7.2 temporal network | v2 | 0.0370 | 0.0559 | +0.0189 [+0.0169, +0.0210] ‡ |
| frozen 7.2 temporal network | 7.1 | 0.0370 | 0.0206 | −0.0163 [−0.0228, −0.0106] ‡ |

Frames where the object is **completely hidden** (155 scenes). These are
memoryless (frame-only) predictors, so whatever they know about the object must
come from the current frame:

| predictor | images | clean | low | high | recall at high |
|---|---|---:|---:|---:|---:|
| privileged frame-only reference | 7.1 | 0.3350 | 0.1826 | 0.1172 | 0.65 |
| privileged frame-only reference | v2 | 0.3350 | 0.3350 | 0.3350 | 0.00 |
| frozen 7.2 frame-only network | 7.1 | 0.3339 | 0.2111 | 0.1254 | 0.63 |
| frozen 7.2 frame-only network | v2 | 0.3339 | 0.3407 | 0.3430 | 0.01 |
| v2-trained frame-only network | v2 | 0.3353 | 0.3367 | 0.3382 | 0.00 |

The reference's 7.1 → v2 interaction on these frames is +0.2178 [+0.2011,
+0.2350] ‡; in plain Brier it is +0.0791 [+0.0711, +0.0879].

### Other prespecified contrasts (v2 images, high − clean unless stated)

| contrast | result |
|---|---|
| v2 temporal, plain unseen Brier (proper score) | +0.0002 [+0.0001, +0.0003] |
| v2 temporal, high − low (noise held at 0.025) | +0.0013 [+0.0010, +0.0017]; deep +0.0019 [+0.0013, +0.0026] |
| v2 frame-only network | +0.0006 [+0.0004, +0.0008]; deep +0.0009 [+0.0006, +0.0013] |
| v2 temporal, **visible**-region balanced Brier (mechanism) | +0.0014 [+0.0009, +0.0020] (0.0000 → 0.0014; reference 0.0000 → 0.0000) |
| reference temporal, plain unseen Brier (T2) | +0.000098 [+0.000011, +0.000260] |
| reference frame-only, plain unseen Brier | +0.000016 [+0.000008, +0.000025] |
| frozen 7.2 frame-only network | +0.0202 [+0.0179, +0.0224]; deep +0.0071 [+0.0055, +0.0089] |
| reference temporal, interaction (v2 − 7.1), plain Brier | +0.0022 [+0.0014, +0.0031] |
| each temporal network in its own world: (v2-trained on v2) − (frozen on 7.1) | +0.0122 [+0.0087, +0.0161]; deep +0.0184 [+0.0126, +0.0251] |

All 35 contrasts, the per-condition tables and the per-seed values are in
`results/stage_7_1_v2/20261129_turbidity_v1/REPORT.md`. Figures in that folder:
- `turbidity_by_renderer.png`
- `high_minus_clean.png`
- `example_scene0.png` and `example_scene1.png`: 7.1 vs v2 evidence and the
  difference image, which shows the leak and the halo

### Per seed (high − clean, unseen balanced Brier)

| networks | 7.1 images | v2 images |
|---|---|---|
| frozen 7.2 temporal (3 seeds) | −0.0106, −0.0111, −0.0109 | +0.0325, +0.0416, +0.0504 |
| v2-trained temporal (3 seeds) | −0.0079, −0.0073, −0.0063 | +0.0013, +0.0016, +0.0010 |

### Exploratory (post hoc, not prespecified)

E1 (`results/stage_7_1_v2/20261129_turbidity_v1_exploratory/`) asked whether the
turbidity cost concentrates in scenes whose object has low contrast in turbid
water. Partly:
- Costly scenes do have lower contrast (median 0.29 vs 0.39 for the reference),
  but the association is weak (Spearman −0.06 to −0.20).
- The lowest-contrast tenth of scenes carries 8% of the temporal reference's
  total cost and 23–25% of the v2 temporal network's.

So contrast is not the main driver of the reference's rare costs.

## Interpretation

1. **The Stage 7.2 reversal was an artifact of blurring before masking.** On
   fresh scenes rendered by 7.1, every predictor improves as turbidity rises:
   - the frozen and retrained networks
   - the ideal observer
   - even networks that never saw a leaky image (v2-trained temporal network on
     7.1 images: 0.0216 → 0.0144)

   Leaked light is simply evidence; no learned trick is needed to use it. On
   completely hidden frames the leak alone lets the ideal observer find 65% of
   the hidden object at high turbidity. With the occluder ordered physically,
   that evidence is gone. The ideal observer's predictions on such frames are
   identical in clean, low and high water, as they must be when the frame
   carries no object information.

2. **Without leakage, turbidity hurts, but only slightly at the Stage 7.1
   turbidity levels.** For the retrained temporal network:
   - high turbidity costs +6% in the strip and +6% deep inside it
   - every seed agrees
   - holding noise fixed (high − low) gives the same +0.0013, so the cost comes
     from blur and attenuation, not from the extra noise in non-clean
     conditions
   - at low turbidity the means are essentially unchanged (0.0216 vs 0.0215;
     not a prespecified contrast)
   - the measured cost is conditional on the occluder chosen: its halo (see
     "The v2 simulator") appears only in turbid water

   This is the direction 7.2's H3 predicted, with a magnitude about an eighth of
   the artifact it replaces.

3. **Most of the learned network's cost is not lost information.** The ideal
   observer's cost is about 40% of the network's (+0.0005 vs +0.0013 unseen;
   +0.0009 vs +0.0021 deep). It is concentrated in 34 of 720 scenes and
   negligible in plain Brier.
   - Why the ideal observer barely loses anything: v2 images depend only on the
     visible part of the object, which an ideal observer still recovers at these
     turbidities, so its posterior over the hidden part hardly changes.
   - The network's cost instead tracks how well it reads blurred, noisy visible
     evidence. Its visible-region error rises from 0.0000 to 0.0014; the ideal
     observer's stays at 0.0000.
   - "Turbidity hurts" here is therefore mostly consistent with "turbidity
     (with the occluder halo) makes learned perception of the visible part less
     exact, and the imagined part inherits the error". The visible-region
     contrast was descriptive, so it cannot establish that causal chain.

4. **A model trained in a leaky simulator becomes fragile once the leak
   disappears.** The frozen 7.2 networks overstate the true cost about 30-fold
   (+0.0415 vs +0.0013). In turbid v2 water they miss hidden object pixels
   (recall 0.94 → 0.83) and mislabel visible ones (visible
   balanced Brier 0.0000 → 0.0091). This is exactly why the protocol made the
   retrained networks primary.
   - The two effects in this number cannot be separated: the missing leaked
     light the networks learned to rely on, and the new occluder halo.
   - The lesson for later stages: simulator artifacts are learned, not merely
     measured.

5. **Consequences for earlier conclusions, stated here because those files are
   frozen and not edited.**
   - The turbidity statements in 7.2 (H3 contradicted), 7.4 ("turbidity again
     did not degrade predictions") and 7.6 ("turbidity again slightly helps")
     describe the 7.1 renderer. They should not be read as properties of
     turbid-water perception.
   - In the corrected simulator, turbidity degrades hidden-region
     reconstruction slightly.
   - Forecasting (7.4) and discovery (7.6) were not re-run under v2.

## Deviations and disclosures

1. **The protocol was frozen in two parts.**
   - The retraining protocol was frozen at 04:04 and training started at 04:04.
   - The evaluation protocol was frozen at 04:15, while training ran.
   - In between I saw per-epoch validation telemetry, pooled over random
     optics; it was never broken down by turbidity. No test scene existed
     before 04:55.
2. **Changes after the power pilot, before the freeze** (the pilot used
   dedicated seed 799774, never test data):
   - The scene count was set to 720 by the pilot's rule. The rule hit its cap.
   - T2 was renamed from "positive control" to "ideal-observer check", and its
     outcome labels were reworded; the intervals each label maps to are
     unchanged. Reason: the pilot showed the v2 reference to be essentially
     turbidity-invariant.
   - The Q2 rule was tightened, which makes "supported" harder to reach:
     - it now rests on the reference interactions and also requires that the
       retrained network no longer prefers turbid water
     - the frozen networks' interactions, confounded by the halo, became
       secondary
   - The descriptive visible-region contrast T1_visible was added.
3. **Code-only changes after the freeze, before the run** (`protocol.json`
   unchanged; the list is also in `PROTOCOL.md`):
   - Two living Stage-7 docs were added to the snapshot skip list:
     `CODE_WALKTHROUGH.md` at the request of the session that started this
     study, and `final_verification.log` after a pre-run review.
   - `--verify` was hardened.
   - A `--finish` write-up mode was added.

   The independent, read-only pre-run code review found no error in the
   contrasts, verdicts, tables, indexing or reference maths.
4. **Smoke runs.**
   - `smoke_20261129_a`, `_b` and `_c` are debug runs against earlier code, so
     their `--verify` no longer passes.
   - `smoke_20261129_d` ran the final code and verifies.
   - All of them used only dedicated seeds 799771–799773.
5. **The pilot under-predicted T2.** On 45 pilot scenes the reference's cost
   was ~1e-8. On 720 test scenes a few ambiguous scenes make it small but
   non-zero. So the mechanical label "turbidity_costs_information" is correct
   but describes a negligible effect.
6. **One evaluation attempt, no restart** (`execution.log`).

## Limitations

- **One unitless 2-D optical toy.**
  - v2 and 7.1 are opposite idealizations of where scattering happens relative
    to the occluder.
  - The occluder's albedo and depth are choices; they shape the halo.
  - The validity mask is supplied.
- **Only the three Stage 7.1 conditions were tested** (turbidity ≤ 1.2, blur
  σ ≤ 1.44, noise 0.025). Stronger turbidity may cost more, because the visible
  pattern would then be harder to recover even for an ideal observer.
- **Clean water also has no sensor noise.** The high − low contrast, which holds
  noise fixed, gives the same answer.
- **Narrow data.** Two familiar shapes, three network seeds. The intervals are
  scene-bootstrap intervals conditional on these networks.
- **Uneven coverage.** Deep and fully-hidden scores exist only on wide-strip
  scenes.
- **No multiplicity correction across 35 contrasts.** The primary intervals
  are well away from 0.

## Reproduce

From the repository root, with the existing `.venv`:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -v       # 82 tests
.venv/bin/python experiments/stage_7_1_v2.py --verify results/stage_7_1_v2/20261129_turbidity_v1
```

Re-executing from scratch needs a new run folder (runners refuse to overwrite):

```sh
.venv/bin/python experiments/stage_7_1_v2_train.py --output results/stage_7_1_v2/<new run>
.venv/bin/python experiments/stage_7_1_v2.py --output results/stage_7_1_v2/<new run>
```

The protected-file snapshot `research/stage_7/protected_sha256_before_stage_7_1_v2.json`
already exists and is reused. MPS training is not bit-reproducible across
machines; evaluation from the saved checkpoints is.

## Completion status

| | |
|---|---|
| Implemented | yes: v2 renderer, v2 data, v2 privileged reference, retraining and evaluation runners |
| Tested | 16 new unit tests; all 82 repository tests pass (`tests_before_run.log`) |
| Executed | once, frozen protocols, 720 test scenes (`run_stdout.log`, 17.5 min) |
| Verified | `--verify` (`verify.log`): 25 artifacts; summary and verdicts rebuilt from raw metrics; all 720 test scenes regenerated, with the no-leak and clean-identity checks re-run on each; 2 scenes replayed for every network and reference (difference 0.0); training data regenerated, training code unchanged, validation selection replayed (0.0); 1,173 protected files unchanged |
| Earlier stages | 7.1–7.6 `--verify` all pass after this study (see `PROGRESS.md`) |
| Supported | Q1, small effect; Q2 |
| Unsupported / blocked | none |
