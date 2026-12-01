# Stage 7 code walkthrough

A plain-language guide to the Stage 7 code: Stages 7.2–7.6, the two
corrected-simulator re-tests (7.1-v2 and 7.4/7.6-v2) and the 7.7 series
(7.7A–E). It says which file to open, which function to read, and what each
piece does. Every link jumps to the exact line. Results are not repeated here;
they are in [STAGE_7_REPORT.md](STAGE_7_REPORT.md) and in each stage's README.

This is a living document, not part of any frozen record, so it can be edited.
No protected-file snapshot lists it: the 7.2–7.6 snapshots never included it,
and every snapshot from 7.1-v2 on skips it, as it skips `PROGRESS.md`. Every
seed scan exempts it too. Even so, the sections on 7.1-v2 and later name seeds
by their constants and never by their numbers.

**Contents:** 1 Big picture · 2 Words and array shapes · 3 The simulator ·
4 Shared building blocks · 5 How a runner works · 6 Stage by stage ·
7 Exploratory scripts · 8 Glossary · 9 Rough edges · 10 Commands

## 1. The big picture

One 15×15-pixel object moves in a straight line across a 64×64 underwater image
for 12 frames, bouncing off the walls. During training it is always a square or
a triangle. The water dims and blurs the picture, and a vertical strip hides
part of every frame (the strip moves one column per frame). The models are told
which pixels are hidden. Each stage asks one question about this toy world.

From 7.1-v2 on, the strip is drawn as an opaque body in front of the object,
so no light from a hidden object reaches the camera (section 3.1). From 7.7C
on, a second set of networks is trained on composed "grammar" shapes instead
of squares and triangles.

```
Stage 7.1 simulator (frozen)        src/underwater_environment.py
  makes the true world and the camera images
  + the corrected renderer (7.1-v2) src/underwater_environment_v2.py
        |
Benchmark scenes                    src/underwater_benchmark.py (+ _benchmark_v2.py, _retest_v2.py)
  training data (squares/triangles only) and paired test scenes
        |
   +----+------------------------------+
   |                                   |
Learned models ("the AI")          Privileged references ("answer keys")
src/underwater_models.py           src/underwater_reference.py (extended in 7.3, 7.4;
trained on training seeds only       v2 versions in _reference_v2.py, _retest_v2.py)
   |                                exact Bayes that knows how the simulator draws
   +----+------------------------------+
        |
Hand-built inference (7.7 only)     src/underwater_memory.py, _completion.py, _grammar.py,
  memory, shape priors, a shape       _compositional.py, _verification.py, _arbitration.py
  library, verification, arbitration
        |
Scores                              src/underwater_metrics.py (+ per-stage scores)
        |
One runner per stage                experiments/stage_7_X.py (+ _train.py, _pilot.py from 7.1-v2 on)
  train -> evaluate once -> summarize -> figures -> REPORT.md -> --verify
        |
results/stage_7_X/<run>/   raw arrays, summary.json, REPORT.md, figures, checkpoints
research/stage_7_X/        frozen PROTOCOL.md / protocol.json, README with the interpretation
```

Two kinds of predictor appear everywhere (and in 7.7, a third):

- **Learned models ("the AI").** Neural networks trained only on squares and
  triangles from the training seeds. These are what the research is about.
- **Privileged references ("answer keys").** Exact Bayesian calculations that
  know how the simulator draws images: the blur, the noise level, and the list
  of possible shapes and motions. No real system would know this. They show the
  best answer the evidence allows, so you can tell "the model failed" apart from
  "the evidence was not there". Anything named `reference_*`, `oracle` or
  `SimulatorReference` is privileged.
- **Hand-built inference (7.7).** An object memory, shape priors, Bayesian
  inference over a library of shapes, and rules for whom to trust. None is a
  neural network and none is privileged. They see only the camera images,
  through a perception that knows no shape, and their few parameters are
  chosen on training or validation data. Their privileged controls are named
  `*_perfect` (true visible occupancy and true motion), `mem_oracle_motion`,
  `family_oracle` and `best_source_by_family`.

| Stage | Question | New library file | Runner | Tests |
|---|---|---|---|---|
| 7.1 (frozen) | the simulator itself | `underwater_environment.py` | `stage_7_1.py` | `test_underwater_environment.py` |
| 7.2 | can a network fill in the hidden part of a familiar object? | `underwater_benchmark.py`, `underwater_models.py`, `underwater_reference.py`, `underwater_metrics.py` | [`stage_7_2.py`](../../experiments/stage_7_2.py) | [`test_stage_7_2.py`](../../tests/test_stage_7_2.py) |
| 7.3 | can it imagine several complete objects that fit the evidence? | [`underwater_generative.py`](../../src/underwater_generative.py) | [`stage_7_3.py`](../../experiments/stage_7_3.py) | [`test_stage_7_3.py`](../../tests/test_stage_7_3.py) |
| 7.4 | can it imagine what happens next? | [`underwater_forecast.py`](../../src/underwater_forecast.py) | [`stage_7_4.py`](../../experiments/stage_7_4.py) | [`test_stage_7_4.py`](../../tests/test_stage_7_4.py) |
| 7.5 | can it change its mind when the evidence disagrees? | [`underwater_belief.py`](../../src/underwater_belief.py) | [`stage_7_5.py`](../../experiments/stage_7_5.py) | [`test_stage_7_5.py`](../../tests/test_stage_7_5.py) |
| 7.6 | what happens with objects it has never seen? | [`underwater_discovery.py`](../../src/underwater_discovery.py) | [`stage_7_6.py`](../../experiments/stage_7_6.py) | [`test_stage_7_6.py`](../../tests/test_stage_7_6.py) |
| 7.1-v2 | does murky water hurt once no hidden light leaks? | [`underwater_environment_v2.py`](../../src/underwater_environment_v2.py), [`underwater_benchmark_v2.py`](../../src/underwater_benchmark_v2.py), [`underwater_reference_v2.py`](../../src/underwater_reference_v2.py) | [`stage_7_1_v2_train.py`](../../experiments/stage_7_1_v2_train.py), [`stage_7_1_v2.py`](../../experiments/stage_7_1_v2.py) | [`test_stage_7_1_v2.py`](../../tests/test_stage_7_1_v2.py) |
| 7.4/7.6-v2 | do the 7.4 and 7.6 turbidity findings survive the fix? | [`underwater_retest_v2.py`](../../src/underwater_retest_v2.py) | [`stage_7_4_7_6_v2_train.py`](../../experiments/stage_7_4_7_6_v2_train.py), [`stage_7_4_7_6_v2.py`](../../experiments/stage_7_4_7_6_v2.py) | [`test_stage_7_4_7_6_v2.py`](../../tests/test_stage_7_4_7_6_v2.py) |
| 7.7A | how much does remembering what was seen solve? | [`underwater_memory.py`](../../src/underwater_memory.py) | [`stage_7_7a.py`](../../experiments/stage_7_7a.py) | [`test_stage_7_7a.py`](../../tests/test_stage_7_7a.py) |
| 7.7B | do generic shape rules fill in what was never seen? | [`underwater_completion.py`](../../src/underwater_completion.py) | [`stage_7_7b.py`](../../experiments/stage_7_7b.py) | [`test_stage_7_7b.py`](../../tests/test_stage_7_7b.py) |
| 7.7C | does Bayesian inference over composed shapes fill it in? | [`underwater_grammar.py`](../../src/underwater_grammar.py), [`underwater_compositional.py`](../../src/underwater_compositional.py) | [`stage_7_7c_train.py`](../../experiments/stage_7_7c_train.py), [`stage_7_7c.py`](../../experiments/stage_7_7c.py) | [`test_stage_7_7c.py`](../../tests/test_stage_7_7c.py) |
| 7.7D | can later evidence show which imagination to trust? | [`underwater_verification.py`](../../src/underwater_verification.py) | [`stage_7_7d.py`](../../experiments/stage_7_7d.py) | [`test_stage_7_7d.py`](../../tests/test_stage_7_7d.py) |
| 7.7E | can a novelty signal from the first frames choose sooner? | [`underwater_arbitration.py`](../../src/underwater_arbitration.py) | [`stage_7_7e.py`](../../experiments/stage_7_7e.py) | [`test_stage_7_7e.py`](../../tests/test_stage_7_7e.py) |

Every study from 7.1-v2 on also has a power-pilot script, `stage_7_X_pilot.py`
(section 5).

**Suggested reading order:** the simulator (section 3) → `underwater_benchmark.py`
→ `underwater_models.py` → `underwater_metrics.py` → the 7.2 runner skeleton
(section 5) → `tests/test_stage_7_2.py` → then one stage at a time. The
reference maths (`underwater_reference.py`) can wait until a second pass.
For the later work, read section 3.1 and "What changed from 7.1-v2 on" in
section 5 first. Then read the 7.7 library files in order, because each one
builds on the last: `underwater_memory.py` → `underwater_completion.py` →
`underwater_grammar.py` and `underwater_compositional.py` →
`underwater_verification.py` → `underwater_arbitration.py`.

## 2. Words and array shapes

Shapes in comments are written like `[N,T,H,W,3]`:

| Letter | Meaning | Usual size |
|---|---|---|
| N or B | sequences in a batch | varies |
| T | frames per sequence | 12 |
| H, W | image height and width | 64 |
| 3 | RGB colour channels | 3 |
| K | imagined samples per frame | 32 in 7.3, 7.4 and 7.4/7.6-v2, 16 in 7.6 |
| J | shape templates in a catalog | 2 familiar, 4 with crescent/chevron |
| P or `positions` | top-left positions the object can take | 50 × 50 = 2,500 for size 15 |
| F, S, R, C | families, shapes per family, renderers, water conditions (arrays from 7.1-v2 on) | 7 or 8, 2, 2, 3 |

Careful: in `src/underwater_forecast.py`, `H` means horizon (frames ahead) and
`P` means pixels per side.

Three more names change meaning between files:

- `K` counts imagination *sources*, not samples, in `underwater_verification.py`
  and `underwater_arbitration.py` (`[T, K]` weights; there are 4 sources).
- `CANVAS` is 192 in `underwater_memory.py`: the side of the memory canvas in
  object coordinates. It is 20 in `underwater_grammar.py` and
  `underwater_compositional.py`: the side of a shape's own canvas.
  `underwater_verification.py` imports the first one as `MEMORY_CANVAS`.
- `[N, P]` in `underwater_arbitration._scores` is library shapes × canvas
  positions searched. The 7.7C library has N = 4,096 shapes.

| Word in the code | Meaning |
|---|---|
| `occupancy` | true/false per pixel: "is the object here?" This is what the models predict |
| `masks`, `visible`, `valid` | true/false per pixel: "could the camera see this pixel in this frame?" |
| `unseen` | hidden by the strip (the opposite of `visible`) |
| `deep` | hidden pixels more than 5 columns inside the strip. No light leaks between there and the visible pixels, so a prediction there can only come from memory or imagination |
| `template` | the 15×15 true/false picture of a shape |
| placement | a template put at one top-left position |
| hypothesis, trajectory | one complete guess (template, start position, velocity). The simulator's motion rule turns it into a position for every frame |
| catalog | all hypotheses a method can consider. The familiar catalog is 2 templates × 12 velocities × 2,500 positions = 60,000 |
| nuisance draw | everything about a scene except the shape: position, motion, colour, depth, strip, noise |
| `condition` | water quality: `clean`, `low` or `high` turbidity |
| family | a group of test shapes. 7.2–7.4: `familiar` (square, triangle) and `held_out` (crescent, chevron). 7.6 adds size, motion and polygon families. 7.4/7.6-v2 and 7.7A–B use the seven 7.6 families ([`DISCOVERY_FAMILIES` L40](../../src/underwater_retest_v2.py#L40)). 7.7C–E add `compositions`: two held-out grammar shapes per scene |
| logits | raw network outputs. `torch.sigmoid(logits)` turns them into probabilities |
| seed | the number that fixes all randomness, so a run can be repeated exactly |
| renderer | `"7.1"`: the frozen camera, which blanks the strip after the optics, so hidden light leaks. `"v2"`: the strip is an opaque occluder composited into the scene before the optics |
| perception (7.7) | the shape-agnostic visible-object probability: a logistic model of how unusual each visible pixel's colour is |
| object coordinates, anchor | positions relative to the object, counted from the first frame in which the perception sees it (the anchor) |
| known / unknown cell | an object-relative point seen at least once so far / never seen so far. Unknown cells are always hidden |
| pixel categories 1–4 | evaluator-only labels near the object: 1 visible now; 2 hidden now, seen before (memory); 3 hidden until now, seen later (predictive imagination); 4 never seen (structural completion) |
| strip (as a region) | every hidden pixel of the image, the 7.6 "unseen" region. The primary region from 7.7C on |
| `hybrid`, `hybrid_broad` | memory where it remembers, a network elsewhere: the familiar network (`hybrid`) or the broad one trained on grammar shapes (`hybrid_broad`) |
| source | one of the four 7.7C predictors that 7.7D–E can trust: `hybrid`, `hybrid_broad`, `smooth`, `library` |
| answer mask | the pixels a 7.7B–E prior answers: unknown cells, in frames whose memory holds object evidence. Everywhere else the prior's prediction equals the hybrid's |
| verified / unverified phase | frames after / before the system has checked at least one object point of its imagination against its own later view of it (7.7D–E) |

## 3. The simulator (Stage 7.1, frozen)

File: `src/underwater_environment.py`. Stage 7 never edits it. Everything else
calls into it.

| Function | What it does |
|---|---|
| [`transition` L129](../../src/underwater_environment.py#L129) | moves the object one step; reverses the velocity at a wall |
| [`generate_latent` L141](../../src/underwater_environment.py#L141) | Stage 7.1's own episode maker: the hidden truth for 12 frames (a `LatentEpisode`) |
| [`render_sensor` L215](../../src/underwater_environment.py#L215) | turns the truth into camera frames (a `SensorPacket`: frames, masks, times) |
| [`CONDITIONS` L63](../../src/underwater_environment.py#L63) | the three test water qualities |
| [`LatentEpisode` L81](../../src/underwater_environment.py#L81) | the truth. For evaluators only: models only ever receive a `SensorPacket` |

The camera model is a few lines ([L221–230](../../src/underwater_environment.py#L221-L230)):
`I = blur(J·T + B·(1−T)) + noise`, then clip to [0, 1], then set hidden pixels
to 0. `J` is the true colour, `T` the fraction of light that survives the
water, `B` the water colour.

**Known flaw (found in 7.2, fixed in 7.1-v2):** the blur happens before the
hidden pixels are blanked, so light from a hidden object spreads into nearby
visible pixels. That is why murky water sometimes helped. This file stays
frozen. The fix is a second renderer in a new file.

### 3.1 The corrected renderer (Stage 7.1-v2)

File: [`src/underwater_environment_v2.py`](../../src/underwater_environment_v2.py).
It imports the 7.1 simulator and changes one thing. The strip becomes an
opaque body in front of the object, put into the scene before the water
optics. Its docstring ([L1–54](../../src/underwater_environment_v2.py#L1-L54))
lists every difference from 7.1 and what the tests prove.

| Function | What it does |
|---|---|
| [`OccluderConfig` L68](../../src/underwater_environment_v2.py#L68) | the occluder: the 7.1 background colour, at depth 1. Objects sit at depth 2–6, so it is in front of all of them. A depth that would not be in front is refused |
| [`composite_scene` L84](../../src/underwater_environment_v2.py#L84) | replaces the true colour and depth of every strip pixel with the occluder's, so nothing behind the strip reaches the optics |
| [`render_sensor_v2` L98](../../src/underwater_environment_v2.py#L98) | then the 7.1 code path: attenuation, blur, the same noise stream, clipping, the strip set to 0, the same `SensorPacket` |
| [`occluder_radiance` L117](../../src/underwater_environment_v2.py#L117) | the occluder's apparent colour in one water condition (the v2 reference needs it) |
| [`visible_part_only` L123](../../src/underwater_environment_v2.py#L123) | evaluator utility: the same episode with every hidden object pixel removed. A v2 frame must not change when this is applied |
| [`environment_description` L137](../../src/underwater_environment_v2.py#L137) | the description of the renderer stored in each later protocol |

Tests prove two consequences. In clean water the images equal the 7.1 images
exactly, and every frame depends only on the visible part of the object. In
murky water the blur spreads the occluder's dark edge a few pixels into the
visible image. That halo is the same whatever is hidden, so it carries no
information about the hidden part.

Every later study evaluates on v2 images. The 7.1-v2 and 7.4/7.6-v2 runners
render each scene with both renderers, paired pixel for pixel.
[`RENDERERS` L23](../../src/underwater_benchmark_v2.py#L23) maps the names
`"7.1"` and `"v2"` to the two functions.

## 4. Shared building blocks

### 4.1 Scenes: `src/underwater_benchmark.py`

Stage 7.1 picks the shape from the episode number, so it cannot show the same
scene with a different shape. This file separates the two.

| Function | What it does |
|---|---|
| [`draw_scene` L55](../../src/underwater_benchmark.py#L55) | draws the nuisance values (a `SceneDraw`) from random streams that never look at the shape |
| [`build_episode` L70](../../src/underwater_benchmark.py#L70) | simulates a drawn scene with any template, using the 7.1 functions. A test proves it matches 7.1 bit for bit |
| [`familiar_dataset` L113](../../src/underwater_benchmark.py#L113) | training/validation arrays: squares and triangles alternate, water quality is random ([`training_optics` L101](../../src/underwater_benchmark.py#L101)) |
| [`paired_test_scene` L127](../../src/underwater_benchmark.py#L127) | one test scene rendered with every shape and every condition. Strip width cycles 10 % / 25 % / 40 % (6 / 16 / 26 px) by scene number |
| [`frozen_polygon_family` L188](../../src/underwater_benchmark.py#L188) | the 8 random polygons kept unseen until 7.6 |

**Seeds.** [`TRAIN_SEED` L27](../../src/underwater_benchmark.py#L27) and
[`TEST_SEEDS` L28](../../src/underwater_benchmark.py#L28) give each stage its
own fresh test scenes. Diagonal motion
([`DIAGONAL_VELOCITIES` L36](../../src/underwater_benchmark.py#L36)), sizes 10
and 20 ([`RESERVED_SIZES` L38](../../src/underwater_benchmark.py#L38)) and the
polygons are never used before 7.6.

**How the pairing works.** Each scene gets independent random streams, made
with `np.random.SeedSequence([seed, scene, k])`. Stream 0 sets position,
motion, colour and depth; 1 the strip; 2 the sensor noise; 3 the training
water quality; 4 the diagonal motion in 7.6. None of them looks at the shape,
so a square and a crescent in "scene 17" differ only in their shape.

### 4.2 The network: `src/underwater_models.py`

[`PerceptionNet` L33](../../src/underwater_models.py#L33) is the one design
used for every learned model. Its
[`forward` L53](../../src/underwater_models.py#L53) does three things:

1. Each frame and its mask (4 input channels) is shrunk from 64×64 to 8×8 by
   four [`conv_block` L14](../../src/underwater_models.py#L14)s.
2. A memory ([`ConvGRUCell` L19](../../src/underwater_models.py#L19)) is updated
   frame by frame at 8×8 ([L63–67](../../src/underwater_models.py#L63-L67)).
   This loop is the only part that runs in time order, so frame t never sees a
   later frame.
3. A decoder grows the memory back to 64×64, using "skip" features from the
   encoder for detail ([L68–72](../../src/underwater_models.py#L68-L72)), and
   outputs `outputs` maps per frame.

`temporal=False` sets the memory to zero before every frame
([L64–65](../../src/underwater_models.py#L64-L65)): same weights, no memory.
This is the frame-only model. Later stages reuse the class with more outputs:
24 maps for the 7.3 catalog model, 16 for the 7.4 forecaster.

### 4.3 The answer key: `src/underwater_reference.py`

[`SimulatorReference` L80](../../src/underwater_reference.py#L80) computes
the exact posterior over every hypothesis.

| Piece | What it does |
|---|---|
| [`trajectory_table` L30](../../src/underwater_reference.py#L30) | where each (velocity, start) is in every frame, using the simulator's own `transition` |
| [`blurred_placements` L50](../../src/underwater_reference.py#L50) | a pre-blurred picture of a template at every position |
| [`radiance_prior` L63](../../src/underwater_reference.py#L63) | the colours the object could appear as, from the simulator's own colour and depth ranges (privileged) |
| [`frame_statistics` L96](../../src/underwater_reference.py#L96) + [`log_evidence` L107](../../src/underwater_reference.py#L107) | how well each placement explains one frame. The unknown object colour is averaged out exactly with a formula |
| [`run` L120](../../src/underwater_reference.py#L120) | adds the evidence over frames along each trajectory, then turns the posterior into an occupancy map |
| [`occupancy` L113](../../src/underwater_reference.py#L113) | "stamps" each template at each position, weighted by its probability (a transposed convolution) |

`run` returns a frame-only answer (current frame only) and a temporal one
(frames 0..t). It does this for a `familiar` catalog (square, triangle) and an
`expanded` one that also knows crescent and chevron. It ignores clipping and
assumes noise of at least 0.01, so it is near-exact, not exact. Later stages
extend it: `SamplingReference` (7.3) draws samples from it and
`TrajectoryReference` (7.4) rolls it forward.

### 4.4 Scores: `src/underwater_metrics.py`

| Function | What it does |
|---|---|
| [`region_scores` L48](../../src/underwater_metrics.py#L48) | per frame, inside a region: Brier, balanced Brier, log loss, IoU, Dice, precision, recall |
| [`deep_unseen_region` L21](../../src/underwater_metrics.py#L21) | the deep part of the strip |
| [`divide` L39](../../src/underwater_metrics.py#L39) | division that gives NaN ("undefined") instead of 0 when there is nothing to score |
| [`calibration_counts` L74](../../src/underwater_metrics.py#L74), [`expected_calibration_error` L83](../../src/underwater_metrics.py#L83) | calibration: when the model says 70 %, is the object there 70 % of the time? |
| [`familiar_completion` L89](../../src/underwater_metrics.py#L89) | evaluator-only: the square/triangle placement that best matches the visible truth. Used to test whether a model fills hidden parts "as if it were familiar" |
| [`paired_bootstrap` L116](../../src/underwater_metrics.py#L116) | mean and 95 % interval of per-scene differences (2,000 resamples of scenes) |
| [`two_sample_bootstrap` L128](../../src/underwater_metrics.py#L128) | the same for two different groups of scenes (used for strip width) |

Undefined values stay NaN in arrays and become `null` in JSON
([`clean_json` L102](../../experiments/stage_7_2.py#L102)). They are never
replaced by 0.

### 4.5 Pieces the later stages share

Later stages import these unchanged instead of copying them:

| Piece | Defined in | Used by |
|---|---|---|
| v2 training and validation data: [`familiar_dataset_v2` L26](../../src/underwater_benchmark_v2.py#L26) | `underwater_benchmark_v2.py` | 7.1-v2 and 7.4/7.6-v2 training; the 7.7A–E calibrations |
| one true episode rendered by both renderers: [`paired_scene_both_renderers` L39](../../src/underwater_benchmark_v2.py#L39), [`shifted_scene_both_renderers` L70](../../src/underwater_retest_v2.py#L70) | `underwater_benchmark_v2.py`, `underwater_retest_v2.py` | 7.1-v2; 7.4/7.6-v2 and every 7.7 stage |
| the seven 7.6 families of a scene: [`discovery_families` L59](../../src/underwater_retest_v2.py#L59) | `underwater_retest_v2.py` | 7.4/7.6-v2, 7.7A–E |
| v2 answer keys: [`SimulatorReferenceV2` L52](../../src/underwater_reference_v2.py#L52), [`TrajectoryReferenceV2` L44](../../src/underwater_retest_v2.py#L44) | `underwater_reference_v2.py`, `underwater_retest_v2.py` | 7.1-v2; 7.4/7.6-v2 and the 7.7 family oracle |
| [`ReferenceCache` L496](../../experiments/stage_7_4_7_6_v2.py#L496) and the no-leak check [`scene_runtime_checks` L510](../../experiments/stage_7_4_7_6_v2.py#L510) | `experiments/stage_7_4_7_6_v2.py` | 7.7A–E. Every 7.7 test scene passes the no-leak check before it is scored |
| the object memory: [`ObjectMemory` L33](../../src/underwater_memory.py#L33), [`estimate_offsets` L108](../../src/underwater_memory.py#L108), [`memory_predictions` L145](../../src/underwater_memory.py#L145) | `underwater_memory.py` (7.7A) | 7.7B–E |
| evaluator regions: [`pixel_categories` L164](../../src/underwater_memory.py#L164); [`region_masks` L337](../../src/underwater_completion.py#L337) and [`region_sums` L342](../../src/underwater_completion.py#L342) | `underwater_memory.py`; `underwater_completion.py` (7.7B) | 7.7A–E; 7.7B–E |
| object cells, harmonic fill, isotonic calibration: [`object_cells` L70](../../src/underwater_completion.py#L70), [`harmonic_fill` L176](../../src/underwater_completion.py#L176), [`fit_isotonic` L315](../../src/underwater_completion.py#L315) | `underwater_completion.py` (7.7B) | 7.7C–E |
| the shape library and its inference: [`ShapeLibrary` L27](../../src/underwater_compositional.py#L27), [`library_predictive` L87](../../src/underwater_compositional.py#L87) | `underwater_compositional.py` (7.7C) | 7.7D–E |
| verification: [`verification_losses` L23](../../src/underwater_verification.py#L23), [`combine` L67](../../src/underwater_verification.py#L67) | `underwater_verification.py` (7.7D) | 7.7E |

## 5. How a runner works

Read `experiments/stage_7_2.py` once. The other runners have the same shape.

**The skeleton.** [`main` L865](../../experiments/stage_7_2.py#L865) reads the
command line and calls [`write_protocol` L199](../../experiments/stage_7_2.py#L199),
[`run` L746](../../experiments/stage_7_2.py#L746) or
[`verify` L805](../../experiments/stage_7_2.py#L805). A full `run`:

| Lines | Step |
|---|---|
| [L747–759](../../experiments/stage_7_2.py#L747-L759) | the output must be a new folder under `results/stage_7_2`. The settings from [`protocol_settings` L144](../../experiments/stage_7_2.py#L144) must equal the frozen `research/stage_7_2/protocol.json` |
| [L760–770](../../experiments/stage_7_2.py#L760-L770) | [`check_protected` L123](../../experiments/stage_7_2.py#L123); write `protocol_used.json` and `environment.json` (library versions, SHA-256 of every source file) |
| [L771–778](../../experiments/stage_7_2.py#L771-L778) | make the training/validation data; fit the simple baselines |
| [L779–788](../../experiments/stage_7_2.py#L779-L788) | train (or load, with `--resume`) 2 network kinds × 3 seeds: [`load_or_train` L318](../../experiments/stage_7_2.py#L318), [`train_network` L281](../../experiments/stage_7_2.py#L281) |
| [L790–792](../../experiments/stage_7_2.py#L790-L792) | evaluate the test scenes once: [`evaluate_test` L379](../../experiments/stage_7_2.py#L379) |
| [L793–799](../../experiments/stage_7_2.py#L793-L799) | [`summarize` L467](../../experiments/stage_7_2.py#L467) → `summary.json`; [`make_figures` L568](../../experiments/stage_7_2.py#L568); [`write_report` L694](../../experiments/stage_7_2.py#L694) → `REPORT.md` |
| [L800–801](../../experiments/stage_7_2.py#L800-L801) | `artifact_sha256.json`: a fingerprint of every output file |

**Training** ([`train_network` L281](../../experiments/stage_7_2.py#L281)): AdamW,
a learning rate with cosine decay, gradient clipping, and binary cross-entropy
per pixel as the loss. After every epoch it scores the validation set and keeps
the epoch with the lowest validation unseen-pixel Brier
([L311–313](../../experiments/stage_7_2.py#L311-L313)). The test set is never
used to choose anything.

**Evaluation** ([`evaluate_test` L379](../../experiments/stage_7_2.py#L379)).
Read it by line range:

| Lines | What happens |
|---|---|
| [L380–396](../../experiments/stage_7_2.py#L380-L396) | set up the references and empty result arrays |
| [L397–408](../../experiments/stage_7_2.py#L397-L408) | for each scene: render 4 shapes × 3 conditions = 12 sequences, run every predictor ([`scene_predictions` L361](../../experiments/stage_7_2.py#L361)) |
| [L409–418](../../experiments/stage_7_2.py#L409-L418) | score every predictor on every sequence ([`sequence_metrics` L342](../../experiments/stage_7_2.py#L342)) |
| [L419–429](../../experiments/stage_7_2.py#L419-L429) | keep a few sequences for the example figures |
| [L432–438](../../experiments/stage_7_2.py#L432-L438) | save `raw_metrics.npz`; return a fingerprint of the test data |

`raw_metrics.npz` holds every per-frame score, as
`[scene, shape, condition, predictor, frame, metric]`.

**From raw numbers to README tables.**
[`analysis_tables` L443](../../experiments/stage_7_2.py#L443) averages frames
into one value per sequence, then shapes into families, then the three seeds,
which leaves one value per scene.
[`summarize` L467](../../experiments/stage_7_2.py#L467) averages scenes for the
tables. [`contrast_result` L535](../../experiments/stage_7_2.py#L535) computes
each comparison listed in advance in
[`CONTRASTS` L65](../../experiments/stage_7_2.py#L65) as a paired bootstrap
over scenes. Scenes are the unit of uncertainty because the shapes and
conditions inside one scene share the same nuisance draw.

**Safety rails (bookkeeping, not science).** These only check that nothing
was changed or peeked at:

- the frozen-protocol check in `run` ([L758–759](../../experiments/stage_7_2.py#L758-L759));
- [`check_protected` L123](../../experiments/stage_7_2.py#L123): earlier files
  still match the hashes in `research/stage_7/protected_sha256_before_stage_7_X.json`;
- [`verify` L805](../../experiments/stage_7_2.py#L805), which is read-only. It
  re-checks the output and source hashes, rebuilds the summary from the raw
  arrays, regenerates the training data, and replays the first test scenes
  from the saved checkpoints.

**Run modes**

| Flag | Does | Reads test scenes? |
|---|---|---|
| `--write-protocol` | writes the protocol once; refuses to overwrite | no |
| `--snapshot-protected` (7.3+) | writes the protected-file list once | no |
| `--output DIR --train-only` (7.3, 7.4) | trains and saves checkpoints only | no |
| `stage_7_X_train.py --output DIR [--resume]` (7.1-v2, 7.4/7.6-v2, 7.7C) | part 1: trains under its own frozen training protocol | no |
| `stage_7_X_pilot.py` (7.1-v2 on) | the power pilot: sets the number of test scenes (see below) | no (a dedicated smoke seed) |
| `--output DIR [--resume]` | full run; `--resume` loads finished checkpoints (7.2–7.4 only) | yes, once |
| `--smoke --output DIR` | a tiny end-to-end check | 7.3 on: no (dedicated smoke seeds). **7.2: yes**, the first 6 test scenes (disclosed in the 7.2 README) |
| `--finish DIR` (7.1-v2 on) | only if the write-up crashed after the metrics were saved: rebuilds summary, figures and report from the saved metrics | no |
| `--verify DIR` | read-only checks | 7.2–7.4 replay one or two scenes; 7.5–7.6 do not. From 7.1-v2 on: re-render every test scene, then replay two |

**Shared helpers.** Later runners import from earlier ones instead of copying
code:

| Runner | Imports from |
|---|---|
| 7.3 | 7.2: [`log` L89](../../experiments/stage_7_2.py#L89), [`sha` L97](../../experiments/stage_7_2.py#L97), [`clean_json` L102](../../experiments/stage_7_2.py#L102), [`write_json` L119](../../experiments/stage_7_2.py#L119), [`nanmean` L132](../../experiments/stage_7_2.py#L132), [`pick_device` L138](../../experiments/stage_7_2.py#L138), [`batch_tensors` L246](../../experiments/stage_7_2.py#L246), [`fmt` L684](../../experiments/stage_7_2.py#L684), [`interval` L688](../../experiments/stage_7_2.py#L688), and the names `CONDITION_NAMES`, `FAMILIES`, `TEST_SHAPES` |
| 7.4 | 7.2 (the same helpers), and 7.3: [`train_loop` L195](../../experiments/stage_7_3.py#L195), [`load_stage_7_2_temporal` L301](../../experiments/stage_7_3.py#L301), [`generator_of` L310](../../experiments/stage_7_3.py#L310), [`render_catalog` L335](../../experiments/stage_7_3.py#L335), [`catalog_marginal` L344](../../experiments/stage_7_3.py#L344) |
| 7.5 | 7.2 helpers, and 7.4: [`build_references` L493](../../experiments/stage_7_4.py#L493) |
| 7.6 | 7.2 helpers, and 7.3: [`catalog_marginal` L344](../../experiments/stage_7_3.py#L344) |
| 7.1-v2 | 7.2 helpers (plus [`predict` L253](../../experiments/stage_7_2.py#L253)), and its own part 1: [`training_settings` L57](../../experiments/stage_7_1_v2_train.py#L57), [`datasets` L95](../../experiments/stage_7_1_v2_train.py#L95), [`verify_training` L160](../../experiments/stage_7_1_v2_train.py#L160) |
| 7.4/7.6-v2 | 7.2 helpers; 7.4: `bernoulli_log_lik`, `build_model`, `marginal_scores`; its own part 1: [`training_settings` L70](../../experiments/stage_7_4_7_6_v2_train.py#L70), [`verify_training` L205](../../experiments/stage_7_4_7_6_v2_train.py#L205) |
| 7.7A | 7.2 helpers (plus [`frame_contrast` L208](../../experiments/stage_7_2.py#L208), [`fit_intensity_baseline` L230](../../experiments/stage_7_2.py#L230)), and 7.4/7.6-v2: [`ReferenceCache` L496](../../experiments/stage_7_4_7_6_v2.py#L496), [`scene_runtime_checks` L510](../../experiments/stage_7_4_7_6_v2.py#L510) |
| 7.7B | 7.2 helpers, `ReferenceCache`, and 7.7A: [`calibrate` L336](../../experiments/stage_7_7a.py#L336), [`intensity_probability` L328](../../experiments/stage_7_7a.py#L328), [`ratio_estimate` L538](../../experiments/stage_7_7a.py#L538), [`scene_arrays` L368](../../experiments/stage_7_7a.py#L368) and the memory settings |
| 7.7C | as 7.7B (except 7.7A's `scene_arrays`), plus `scene_runtime_checks`; 7.7B: [`three_way` L642](../../experiments/stage_7_7b.py#L642), [`how_much` L652](../../experiments/stage_7_7b.py#L652), [`region_table` L577](../../experiments/stage_7_7b.py#L577), [`sequence_metrics` L582](../../experiments/stage_7_7b.py#L582); its own part 1: [`broad_library` L54](../../experiments/stage_7_7c_train.py#L54), [`validation_shapes` L59](../../experiments/stage_7_7c_train.py#L59) |
| 7.7D | 7.2 helpers, `ReferenceCache`, 7.7A's `intensity_probability` and `ratio_estimate`, 7.7B's verdict rules, and 7.7C: [`scene_evaluation` L474](../../experiments/stage_7_7c.py#L474) (called unchanged), [`calibrate` L391](../../experiments/stage_7_7c.py#L391), [`libraries` L381](../../experiments/stage_7_7c.py#L381), [`compositions_shapes` L449](../../experiments/stage_7_7c.py#L449), `load_networks`, `regenerate_test_digest` |
| 7.7E | as 7.7D, plus 7.7D: [`sequence_sources` L316](../../experiments/stage_7_7d.py#L316), [`eta_data` L335](../../experiments/stage_7_7d.py#L335), `PAIRS`, `SOURCE_LABELS` |

**Output folder** (`results/stage_7_X/<run>/`): `protocol_used.json`,
`environment.json`, `execution.log`, `raw_metrics.npz` (7.6:
`raw_exploratory.npz` and `raw_confirmatory.npz`), `summary.json`, `REPORT.md`,
figures (`*.png`), `run_info.json`, `dataset_sha256.json`,
`artifact_sha256.json`. Stages that train also have `checkpoints/*.pt`,
`training_history.json` and `examples.npz`. Later additions: 7.7A–E save
`calibration.json`, every value chosen on training or validation data. The
two-part studies keep their training in a `training/` folder, with
`training_protocol_used.json` and `training_artifact_sha256.json`. That folder
sits inside the run (7.1-v2, 7.4/7.6-v2) or forms its own run (7.7C).

### What changed from 7.1-v2 on

The later runners keep the 7.2 skeleton (`protocol_settings`, `run`,
`summarize`, `make_figures`, `write_report`, `verify`, `main`) and add
safeguards. [`stage_7_7a.py`](../../experiments/stage_7_7a.py) is a good one
to read; the others differ mainly in their science.

- **Training is its own part.** Where networks are trained (7.1-v2,
  7.4/7.6-v2, 7.7C), a separate `_train.py` first freezes
  `training_protocol.json`. It copies the recipe from the frozen 7.2 or 7.4
  protocol and pins that file's SHA-256. Its `verify_training` regenerates the
  training data exactly and replays the validation-based checkpoint choice.
  The evaluation runner refuses checkpoints made under a different training
  protocol ([`check_training` L706](../../experiments/stage_7_1_v2.py#L706)).
- **A power pilot sets the number of test scenes.** Each `_pilot.py` runs the
  full evaluation code on a dedicated smoke seed and measures how much results
  vary from scene to scene. It then applies a `RULE` written in the file before
  it ran ([7.1-v2: L39](../../experiments/stage_7_1_v2_pilot.py#L39)). It writes
  `research/stage_7_X/power_pilot.json` with spreads and timing. From
  7.4/7.6-v2 on it records no means; the 7.1-v2 pilot also recorded the
  pilot-seed means. The runner's scene count comes from it
  ([7.1-v2: `TEST_SCENES` L59](../../experiments/stage_7_1_v2.py#L59)).
- **The analysis code is frozen with the protocol** (7.4/7.6-v2 on). The
  settings include the SHA-256 of every file in `ANALYSIS_CODE`
  ([7.7A: L91](../../experiments/stage_7_7a.py#L91)). If that code is edited
  after the freeze, `run` refuses and `--verify` fails. In 7.7E it covers every
  module the run imports ([L94](../../experiments/stage_7_7e.py#L94)).
- **One evaluation, guarded.** [`run` L713](../../experiments/stage_7_7a.py#L713)
  refuses three things: an output folder outside `results/stage_7_X`, a
  folder that already has metrics, and a second non-smoke evaluation in
  another folder. A restart is allowed only if no metrics file was written,
  and it is logged. Metrics are written only after the whole evaluation.
- **Write-up apart from evaluation.** [`finish` L757](../../experiments/stage_7_7a.py#L757)
  writes the summary, figures, report and artifact manifest from the saved
  metrics. `--finish` runs only this step.
- **Calibration is re-derived** (7.7A on). `--verify` recomputes
  `calibration.json` from the training and validation data and must get the
  same values. Later stages also check that they reproduce the calibration
  they reuse, for example 7.7B against the 7.7A run.
- **`--verify` regenerates every test scene** (7.1-v2 on). Beyond the earlier
  checks, it re-renders all test scenes and re-runs the no-leak checks on them.
  It compares the data digest, then replays two scenes from the saved
  checkpoints ([`verify` L782](../../experiments/stage_7_7a.py#L782)).
  A replayed value may differ from the saved one by at most 1e-4 in 7.1-v2,
  7.4/7.6-v2 and 7.7A, and by at most 1e-6 in 7.7B–E. From 7.7A on, and in the
  7.4/7.6-v2 forecasting part, the difference is first divided by
  max(1, |saved value|). 7.1-v2 and the 7.4/7.6-v2 discovery part compare
  plain differences. 7.7E also re-runs its gate selection: the choices must
  match exactly, and the Brier values within a relative 1e-6
  ([`selections_match` L786](../../experiments/stage_7_7e.py#L786)).
- **Sufficient statistics instead of per-frame scores** (7.7A on).
  `raw_metrics.npz` holds `sums`: per evaluator region, the object and
  background pixel counts and summed squared errors. Every table, contrast
  and ratio is rebuilt from these sums, so pooled values are exact.
- **Ratios of sums** (7.7A on). A "how much" estimand is a sum over scenes
  divided by another sum over scenes, not a mean of per-scene ratios. The
  bootstrap resamples scenes and recomputes both sums together
  ([`ratio_estimate` L538](../../experiments/stage_7_7a.py#L538)). If the
  denominator's interval includes 0, the ratio is reported as not estimable.
- **Seed scans.** Each study's seeds are named constants, for example
  [`TEST_SEED_7_7A` L72](../../experiments/stage_7_7a.py#L72) or
  [`TEST_SEED_V2` L20](../../src/underwater_benchmark_v2.py#L20). The study's
  `test_new_seeds_were_never_used_before` fails if any of them appears in a
  file outside its `OWN_FILES` list.

## 6. Stage by stage: what is new

### 7.2 Perception: can a network fill in the hidden part of a familiar object?

**Predictors** ([`predictor_names` L337](../../experiments/stage_7_2.py#L337)):

- Three baselines. "All empty". A coordinate prior: how often each pixel was
  occupied in training. An optical-intensity threshold: "is this pixel's colour
  unusual?" ([`frame_contrast` L208](../../experiments/stage_7_2.py#L208) and
  [`fit_logistic` L218](../../experiments/stage_7_2.py#L218)).
- The frame-only and temporal networks, 3 seeds each.
- The four references.

**Key scoring code.** [`sequence_metrics` L342](../../experiments/stage_7_2.py#L342)
scores the unseen, deep and visible regions. It also adds the "forcing"
diagnostics ([L352–354](../../experiments/stage_7_2.py#L352-L354)), which
compare the prediction with `familiar_completion` on frames where the object
is partly visible and partly hidden.

**Tests** read as guarantees:

- `build_episode` reproduces 7.1 bit for bit.
- Nuisance draws are shared by all shapes.
- The seeds are new and distinct.
- Training data contain only familiar shapes.
- The reserved shifts stay out of training.
- Rendering is linear in the object's colour (the reference relies on this).
- The closed-form colour integral matches numerical integration.
- Reference trajectories follow the simulator.
- The reference recovers the truth in a clean scene.
- Metrics are undefined (NaN), not zero.
- The deep region receives no leaked light.
- The familiar completion of a visible square is the square.
- The networks are causal, and both variants have the same number of parameters.

**Exploratory follow-up.** [`stage_7_2_exploratory.py`](../../experiments/stage_7_2_exploratory.py)
runs E1 (leakage check), E2 (visible-pixel forcing) and E3 (narrow strip) on
the saved raw metrics only. Its output is `results/stage_7_2/20261128_perception_v1_exploratory_v2/`.
Version 1 had an indexing bug and is marked `INVALID.txt`.

### 7.3 Generative imagination: can it imagine several complete objects?

Library: `src/underwater_generative.py`. Every generator returns K = 32
true/false masks per frame.

| Generator | Code | How one sample is made |
|---|---|---|
| single reconstruction | [L373](../../experiments/stage_7_3.py#L373) | the 7.2 temporal network's prediction, thresholded at 0.5, copied K times |
| factorized | [L374–375](../../experiments/stage_7_3.py#L374-L375) | each pixel drawn independently from the 7.2 temporal probabilities |
| CVAE | [`ImaginationCVAE` L81](../../src/underwater_generative.py#L81) | one random code z gives one whole mask |
| structured catalog | [`structured_net` L76](../../src/underwater_generative.py#L76), [`catalog_logits` L71](../../src/underwater_generative.py#L71) | pick one (template, velocity, position) from a learned distribution; draw that template there ([`render_catalog` L335](../../experiments/stage_7_3.py#L335)) |
| shuffled versions | [`shuffle_across_samples` L297](../../src/underwater_generative.py#L297) | each pixel keeps its frequency, but which pixels are "on together" is scrambled. Tests whether joint structure matters |
| references | [`SamplingReference` L181](../../src/underwater_generative.py#L181) | samples from the exact posterior (privileged) |

**The CVAE.** It reuses the PerceptionNet encoder and memory
([`ImaginationCVAE.observe` L101](../../src/underwater_generative.py#L101)).

- [`ImaginationCVAE.prior` L125](../../src/underwater_generative.py#L125) gives a
  distribution for z from the evidence so far.
- [`ImaginationCVAE.posterior` L129](../../src/underwater_generative.py#L129)
  also sees the true mask, and is used in training only.
- The training loss ([`cvae_terms` L228](../../experiments/stage_7_3.py#L228)) is
  reconstruction error + β × KL. β ramps from 0 to 1 over the first two epochs
  ([`train_cvae` L234](../../experiments/stage_7_3.py#L234)).

In this run the KL went to almost zero (posterior collapse). The code z did
nothing, and all samples were nearly identical.

**The structured catalog model** is a PerceptionNet with 24 output maps
(2 templates × 12 velocities). `catalog_logits` reads each map at the object's
centre, 7 pixels in from the top-left corner. That gives a score for every one
of the 24 × 50 × 50 = 60,000 hypotheses. Training is plain cross-entropy against
the true hypothesis ([`train_structured` L258](../../experiments/stage_7_3.py#L258);
labels from [`familiar_state_labels` L48](../../src/underwater_generative.py#L48)).
Both models use the shared [`train_loop` L195](../../experiments/stage_7_3.py#L195).

**Sample scores:** [`sample_set_metrics` L256](../../src/underwater_generative.py#L256)
(energy score, nearest error, best IoU, coverage, diversity, marginal Brier) and
[`structurally_valid` L241](../../src/underwater_generative.py#L241) (one
connected object that fits in 15×15).

**[`scene_evaluation` L350](../../experiments/stage_7_3.py#L350)**, read by line range:

| Lines | What happens |
|---|---|
| [L352–368](../../experiments/stage_7_3.py#L352-L368) | build the scene (4 shapes × 3 conditions) and the random generators |
| [L370–379](../../experiments/stage_7_3.py#L370-L379) | 7.2 temporal network → single-reconstruction and factorized samples |
| [L380–387](../../experiments/stage_7_3.py#L380-L387) | CVAE samples, a shuffled copy, the IWAE log-likelihood |
| [L388–398](../../experiments/stage_7_3.py#L388-L398) | structured samples, a shuffled copy, the exact log p of the truth (−∞ means it cannot represent the truth at all) |
| [L399–413](../../experiments/stage_7_3.py#L399-L413) | privileged reference samples |
| [L414–436](../../experiments/stage_7_3.py#L414-L436) | score every generator |
| [L437–441](../../experiments/stage_7_3.py#L437-L441) | gallery for the figures; return |

[`analysis_values` L491](../../experiments/stage_7_3.py#L491) averages unseen
scores only over frames where some object pixels are hidden. Deep scores use
frames with object pixels in the deep region. It splits log p into a "zero
support" rate and a mean over finite values.

**Disclosed in the code.** The test seed is 730310, because an early smoke run
used 730300; the protocol lists it under `burned_test_seeds`. The factorized
log-probability clamps probabilities ([L378–379](../../experiments/stage_7_3.py#L378-L379)).

**Tests:**

- The catalog index round-trips.
- Logits are read at the object centre.
- Catalog rendering and marginals are correct.
- Structural validity is correct.
- Sample-set metrics match values checked by hand.
- Shuffling keeps every pixel's frequency.
- The CVAE is causal and its KL is never negative.
- Reference samples concentrate on the truth when it is unambiguous.

### 7.4 Predictive imagination: can it imagine what happens next?

Library: `src/underwater_forecast.py`. After 2, 4, 6 or 8 observed frames
([`PREFIXES` L18](../../src/underwater_forecast.py#L18)), every method predicts
the next 4 frames ([`HORIZONS` L17](../../src/underwater_forecast.py#L17)).

| Piece | What it does |
|---|---|
| [`future_targets` L21](../../src/underwater_forecast.py#L21) | shifts per-frame arrays into "the next 4 frames", plus a flag for frames that exist (frames past the end are never scored) |
| [`next_state_table` L37](../../src/underwater_forecast.py#L37), [`roll_states` L52](../../src/underwater_forecast.py#L52) | move catalog states forward with the simulator's own motion rule ("supplied physics") |
| [`TrajectoryReference` L63](../../src/underwater_forecast.py#L63) | a privileged reference that keeps whole-trajectory weights, so it can predict the future |
| [`trajectory_set_metrics` L104](../../src/underwater_forecast.py#L104) | scores K imagined 4-frame futures together: energy, coverage (IoU ≥ 0.9 at all 4 frames), consistency |
| [`best_shift_iou` L87](../../src/underwater_forecast.py#L87) | the consistency check: does the object just slide rigidly from one frame to the next? |

**New learned models** (in `stage_7_4.py`):

- Forecasters: a PerceptionNet with 16 outputs, 4 future occupancy maps plus
  4 × 3 future RGB maps ([`build_model` L248](../../experiments/stage_7_4.py#L248)).
  Their loss is future-occupancy cross-entropy plus RGB error
  ([`forecaster_terms` L191](../../experiments/stage_7_4.py#L191)).
- A trajectory CVAE: an `ImaginationCVAE` with 5 outputs (now plus 4 future
  masks) ([`trajectory_cvae_terms` L204](../../experiments/stage_7_4.py#L204)).

**Reused read-only:**

- The 7.2 temporal network, as persistence: "it stays where it is".
- The 7.3 CVAE, as static imagination: its samples, not moved.
- The 7.3 structured model, as the structured rollout: its samples, moved with
  supplied physics.

**[`scene_evaluation` L324](../../experiments/stage_7_4.py#L324)** is the
longest evaluation function in Stage 7 (120 lines). Only one function is
longer: the 7.4/7.6-v2 `protocol_settings`, which is a list of settings. Read
it by line range:

| Lines | What happens |
|---|---|
| [L325–341](../../experiments/stage_7_4.py#L325-L341) | build the scene. `times` is the last observed frame for each prefix; `future_index` lists the 4 target frames |
| [L343–345](../../experiments/stage_7_4.py#L343-L345) | persistence |
| [L346–348](../../experiments/stage_7_4.py#L346-L348) | static imagination |
| [L349–357](../../experiments/stage_7_4.py#L349-L357) | frame-only and temporal forecasters: marginals, independent samples, log-likelihood, RGB |
| [L358–367](../../experiments/stage_7_4.py#L358-L367) | trajectory CVAE samples, the time-shuffled ablation, IWAE |
| [L368–380](../../experiments/stage_7_4.py#L368-L380) | structured rollout |
| [L381–400](../../experiments/stage_7_4.py#L381-L400) | privileged references |
| [L401–409](../../experiments/stage_7_4.py#L401-L409) | sensory baselines (last frame; background colour) and the object region |
| [L410–437](../../experiments/stage_7_4.py#L410-L437) | score marginals, joint trajectories and sensory forecasts |
| [L438–443](../../experiments/stage_7_4.py#L438-L443) | gallery; return |

**Log-likelihood helpers:**

- [`bernoulli_log_lik` L319](../../experiments/stage_7_4.py#L319): exact, from logits.
- [`future_importance_log_lik` L446](../../experiments/stage_7_4.py#L446): IWAE bound for the CVAE.
- [`structured_future_log_lik` L466](../../experiments/stage_7_4.py#L466).
- [`reference_future_log_lik` L481](../../experiments/stage_7_4.py#L481).

**Tests:**

- Future targets shift correctly and mark the end.
- The supplied rollout matches the simulator.
- Rigid consistency and shift IoU are correct.
- The forecaster cannot see future frames.

### 7.5 Belief revision: can it change its mind?

Library: `src/underwater_belief.py`. No new network is trained. Each "agent"
pairs a 7.2 frame-only network, which supplies the evidence, with a 7.3
structured network, which supplies ideas for new hypotheses
([`load_agent` L153](../../experiments/stage_7_5.py#L153),
[`agent_outputs` L161](../../experiments/stage_7_5.py#L161)).

| Piece | What it does |
|---|---|
| [`TrajectoryCatalog` L43](../../src/underwater_belief.py#L43) | all 60,000 familiar trajectory hypotheses, with fast look-ups (placement in each frame, current state) |
| [`learned_evidence` L97](../../src/underwater_belief.py#L97) | turns the frame-only network's probabilities into a score for every placement: β × the sum, over visible pixels inside the shape, of [logit q − logit 0.05]. Hidden pixels add nothing |
| [`exact_posterior` L113](../../src/underwater_belief.py#L113) | exact Bayes over all 60,000 hypotheses (the "exact" method) |
| [`Proposal` L124](../../src/underwater_belief.py#L124) | where new ideas come from: 90 % the structured network's guess of the current state, 10 % uniform |
| [`run_particles` L161](../../src/underwater_belief.py#L161) | the four particle methods, 128 particles each |
| [`effective_sample_size` L155](../../src/underwater_belief.py#L155) | ESS (see the glossary) |

The four methods, in plain words (docstring
[L164–175](../../src/underwater_belief.py#L164-L175)):

- **fresh:** new particles from the proposal every frame, weighted by all the
  evidence so far. Good ideas, no memory.
- **persistent:** particles drawn once from the prior, then only reweighted.
  Memory, no new ideas.
- **resample:** persistent, plus copying good particles and dropping bad ones
  when ESS falls below 64. Still no new ideas.
- **regenerative:** resample, plus each frame every particle may swap to a newly
  proposed hypothesis through a Metropolis–Hastings test. Memory and new ideas.

**Runner pieces** (`stage_7_5.py`):

| Function | What it does |
|---|---|
| [`calibrate_beta` L174](../../experiments/stage_7_5.py#L174) | picks β on validation data only, by the fixed rule (it chose 0.03) |
| [`scenario_episode` L204](../../experiments/stage_7_5.py#L204) | standard; blackout (frames 3–5 invisible); conflict (frames 4–5 show the other shape) |
| [`run_episode` L222](../../experiments/stage_7_5.py#L222) | every prior ([`PRIORS` L51](../../experiments/stage_7_5.py#L51)) × every method for one episode. Each run gets its own random stream |
| [`particle_metrics` L272](../../experiments/stage_7_5.py#L272), [`enumeration_metrics` L261](../../experiments/stage_7_5.py#L261) | per frame: P(true identity), P(true trajectory), ESS, unique particles, Brier |
| [`episode_measures` L338](../../experiments/stage_7_5.py#L338) | per episode: final belief, recovered or not, revision frame, the dip during conflict |
| [`failure_modes` L358](../../experiments/stage_7_5.py#L358) | why a failed run failed: evidence/model, cannot generate, cannot accept, cannot retain, insufficient probability |
| [`evaluate` L292](../../experiments/stage_7_5.py#L292) | the main loop: set up and calibrate β ([L293–301](../../experiments/stage_7_5.py#L293-L301)), then loop over scenes × shapes × scenarios × conditions × agents ([L307–322](../../experiments/stage_7_5.py#L307-L322)) |

**Exploratory.** The breakdown by strip width
([EXPLORATORY.md](../../results/stage_7_5/20261128_belief_v1_exploratory/EXPLORATORY.md))
was first made with a one-off command. That code is now saved as
[`stage_7_5_exploratory.py`](../../experiments/stage_7_5_exploratory.py) (see sections 7 and 9).

**Tests:**

- The catalog states match the simulator and the 7.3 index.
- The learned evidence equals a direct sum.
- The exact posterior is normalized and finds a clear truth.
- Proposal probabilities sum to one and match sampling.
- Particles converge to the exact posterior.

### 7.6 Unfamiliar objects: what happens with objects it has never seen?

Library: `src/underwater_discovery.py`. Nothing is trained or selected here.
The frozen 7.2–7.4 checkpoints are only evaluated
([`load_models` L151](../../experiments/stage_7_6.py#L151)).

| Piece | What it does |
|---|---|
| [`EXPLORATORY_FAMILIES` L20](../../src/underwater_discovery.py#L20) | familiar, scale 10, scale 20, geometry (crescent/chevron), motion (diagonal), combined |
| [`shifted_scene` L36](../../src/underwater_discovery.py#L36) | one nuisance draw rendered for every family (the diagonal velocity has its own stream), so families differ only in the shift |
| [`confirmatory_families` L56](../../src/underwater_discovery.py#L56) | the frozen-polygon test: the familiar pair plus 2 polygons per scene |
| [`familiar_likeness` L63](../../src/underwater_discovery.py#L63) | does a sample look like a placed square/triangle? (best IoU) |
| [`evidence_misfit` L77](../../src/underwater_discovery.py#L77) | the novelty score: how badly the best familiar explanation fits what the model sees |
| [`auroc` L92](../../src/underwater_discovery.py#L92) | how well a score separates familiar from unfamiliar (ties count half) |

**[`sequence_values` L186](../../experiments/stage_7_6.py#L186)** computes the
23 [`SEQUENCE_METRICS` L55](../../experiments/stage_7_6.py#L55) for one
sequence:

| Lines | What happens |
|---|---|
| [L188–197](../../experiments/stage_7_6.py#L188-L197) | set up the familiar completion and the diagnostic frames |
| [L199–212](../../experiments/stage_7_6.py#L199-L212) | temporal network: reconstruction, forcing, entropy |
| [L213–217](../../experiments/stage_7_6.py#L213-L217) | frame-only network (also kept for the novelty score) |
| [L218–232](../../experiments/stage_7_6.py#L218-L232) | CVAE samples: coverage, and the familiar-like rate against the truth-match rate |
| [L233–237](../../experiments/stage_7_6.py#L233-L237) | structured catalog |
| [L238–245](../../experiments/stage_7_6.py#L238-L245) | privileged references: the familiar one and the family oracle (which knows the true family) |
| [L246–248](../../experiments/stage_7_6.py#L246-L248) | forecasts ([`forecast_values` L251](../../experiments/stage_7_6.py#L251)) and novelty ([`novelty_values` L280](../../experiments/stage_7_6.py#L280)); average the seeds |

**The two misfit scores** ([`novelty_values` L280](../../experiments/stage_7_6.py#L280)):

- Static misfit compares against the best single square/triangle placement in
  each frame.
- Trajectory misfit compares against the best whole familiar trajectory from
  the 7.5 catalog.

**Statistics.** [`summarize_split` L326](../../experiments/stage_7_6.py#L326)
computes means, paired differences against familiar, AUROC with
[`scene_bootstrap_auroc` L359](../../experiments/stage_7_6.py#L359), and
[`risk_coverage` L373](../../experiments/stage_7_6.py#L373).
[`confirmatory_tests` L395](../../experiments/stage_7_6.py#L395) picks out C1,
C2 and C3.
[`ReferenceCache` L165](../../experiments/stage_7_6.py#L165) builds each
privileged reference once per (shapes, size, motion, condition).

**Tests:**

- Shifted families share one nuisance draw.
- Confirmatory scenes use the frozen polygons.
- Familiar-likeness and misfit behave as defined.
- AUROC is computed correctly.

### 7.1-v2 The turbidity re-test: does murky water hurt once nothing leaks?

Library: the v2 renderer (section 3.1),
[`underwater_benchmark_v2.py`](../../src/underwater_benchmark_v2.py) and
[`underwater_reference_v2.py`](../../src/underwater_reference_v2.py). The
study has two parts:

1. [`stage_7_1_v2_train.py`](../../experiments/stage_7_1_v2_train.py) retrains
   the six 7.2 networks (frame-only and temporal, 3 seeds each) on v2 images of
   the same 7.2 training scenes, with the 7.2 recipe and seeds
   ([`train` L110](../../experiments/stage_7_1_v2_train.py#L110)).
2. [`stage_7_1_v2.py`](../../experiments/stage_7_1_v2.py) renders every test
   scene with both renderers in the three water conditions. It scores the
   frozen 7.2 networks, the retrained ones, two baselines, and the reference
   matched to each renderer.

| Piece | What it does |
|---|---|
| [`familiar_dataset_v2` L26](../../src/underwater_benchmark_v2.py#L26) | the 7.2 training/validation scenes, shapes and water draws, rendered with v2 |
| [`paired_scene_both_renderers` L39](../../src/underwater_benchmark_v2.py#L39) | one 7.2-style paired test scene, rendered by both renderers from one true episode |
| [`SimulatorReferenceV2` L52](../../src/underwater_reference_v2.py#L52) | the privileged answer key for v2 images. It subclasses the 7.2 reference and replaces only the per-frame statistics ([`frame_statistics` L81](../../src/underwater_reference_v2.py#L81)). The strip now sits inside the blur, so these depend on each frame's mask. The maths is in the module docstring |
| [`blur_matrix` L37](../../src/underwater_reference_v2.py#L37) | the 7.1 blur written as a matrix, so the reference can blur exactly |
| [`scene_runtime_checks` L355](../../experiments/stage_7_1_v2.py#L355) | on the real test data: v2 clean frames must equal 7.1 clean frames, and removing the hidden object pixels must leave the v2 frames unchanged. Any leak stops the run |
| [`evaluate_scene` L395](../../experiments/stage_7_1_v2.py#L395) | metrics `[shape, renderer, condition, predictor, frame, metric]` for one scene, in the unseen, deep and visible regions |
| [`scene_tables` L461](../../experiments/stage_7_1_v2.py#L461) | frames → sequence → shapes → seeds averaged: one value per scene |
| [`CONTRASTS` L88](../../experiments/stage_7_1_v2.py#L88), [`DECISION_RULES` L127](../../experiments/stage_7_1_v2.py#L127), [`verdicts` L504](../../experiments/stage_7_1_v2.py#L504) | the prespecified comparisons, and the frozen rules that turn their intervals into verdicts |
| [`SMOKE_SEEDS_V2` L22](../../src/underwater_benchmark_v2.py#L22) | the smoke, pilot and unit-test seeds. The test and bootstrap seeds are the two lines above |

**Tests:**

- The occluder is a valid foreground body, and compositing changes only strip pixels.
- Clean water, and a zero-width strip in any water, give exactly the 7.1 images.
- An object entirely behind the occluder gives exactly an empty scene.
- Frames depend only on the visible part of the object.
- Pixels farther from the strip than the blur radius match 7.1.
- A noise-free v2 frame is linear in the object's colour (the reference relies on this).
- The v2 reference: its blur matrix matches the 7.1 blur and its statistics match brute force. It equals the 7.2 reference in clean water, finds a visible object at high turbidity, and refuses masks that are not column strips.
- Paired scenes use one true episode for both renderers, and the v2 training data use the 7.2 scenes.
- The seeds are new.

**Exploratory.** [`stage_7_1_v2_exploratory.py`](../../experiments/stage_7_1_v2_exploratory.py)
was written after the results. It asks whether the cost of high turbidity is
concentrated in scenes where the object has little contrast. It reads only the
saved raw metrics and the scenes' nuisance values.

### 7.4/7.6-v2 Forecasting and discovery, re-tested without leakage

Library: [`underwater_retest_v2.py`](../../src/underwater_retest_v2.py). The
study has two parts again.
[`stage_7_4_7_6_v2_train.py`](../../experiments/stage_7_4_7_6_v2_train.py)
retrains the 7.4 forecasters and trajectory CVAE on v2 images with the 7.4
recipe ([`MODEL_KINDS` L51](../../experiments/stage_7_4_7_6_v2_train.py#L51)).
[`selection_score` L134](../../experiments/stage_7_4_7_6_v2_train.py#L134)
recomputes 7.4's checkpoint-choice score exactly.
[`stage_7_4_7_6_v2.py`](../../experiments/stage_7_4_7_6_v2.py) then runs two
experiments in one run. Every scene is rendered by both renderers:

- **Forecasting** repeats the 7.4 design on familiar shapes: the frozen 7.4
  models, the v2-retrained ones, and the reference matched to each renderer.
- **Discovery** repeats 7.6 on its families: the frozen 7.2 networks and
  their 7.1-v2 retrained versions, the frozen and v2 7.4 temporal forecasters,
  and the family oracle matched to each renderer.

| Piece | What it does |
|---|---|
| [`TrajectoryReferenceV2` L44](../../src/underwater_retest_v2.py#L44) | the 7.4 trajectory reference with the v2 per-frame statistics. The class body is empty: Python's method order takes `__init__` and `frame_statistics` from `SimulatorReferenceV2` and the rest from 7.4's `TrajectoryReference` |
| [`reference_for` L53](../../src/underwater_retest_v2.py#L53) | picks the reference that matches a renderer |
| [`shifted_scene_both_renderers` L70](../../src/underwater_retest_v2.py#L70), [`discovery_families` L59](../../src/underwater_retest_v2.py#L59) | the 7.6 scene (one nuisance draw; the diagonal velocity from its own stream), rendered by both renderers; the seven families in a fixed order |
| [`sample_cvae_with_noise` L94](../../src/underwater_retest_v2.py#L94), [`choice_from_uniforms` L114](../../src/underwater_retest_v2.py#L114) | common random numbers: the CVAE and the reference draw their samples from noise shared by the renderer and water versions of one shape. This narrows paired intervals without changing expected scores |
| [`ReferenceCache` L496](../../experiments/stage_7_4_7_6_v2.py#L496) | builds each privileged reference once per (shapes, size, motion, water, renderer) |
| [`scene_runtime_checks` L510](../../experiments/stage_7_4_7_6_v2.py#L510) | the 7.1-v2 no-leak checks, for whole families of sequences |
| [`five_way` L850](../../experiments/stage_7_4_7_6_v2.py#L850) | the verdict rule across several contrasts: supported (all in the predicted direction), partially supported, mixed, contradicted, or null |
| [`TEST_SEEDS_RETEST` L32](../../src/underwater_retest_v2.py#L32) to [`SMOKE_SEEDS_RETEST` L35](../../src/underwater_retest_v2.py#L35) | test, bootstrap, sampling and smoke seeds of both parts |

**[`forecasting_scene` L549](../../experiments/stage_7_4_7_6_v2.py#L549)**, read by line range:

| Lines | What happens |
|---|---|
| [L551–560](../../experiments/stage_7_4_7_6_v2.py#L551-L560) | render the scene; the forecast times and the 4 target frames; the scene's random streams |
| [L561–566](../../experiments/stage_7_4_7_6_v2.py#L561-L566) | forecasters: future marginals and exact log-likelihood |
| [L567–576](../../experiments/stage_7_4_7_6_v2.py#L567-L576) | trajectory CVAEs: K = 32 samples per forecast, from shared noise |
| [L577–593](../../experiments/stage_7_4_7_6_v2.py#L577-L593) | privileged reference: future marginals, and samples drawn with shared uniforms |
| [L594–614](../../experiments/stage_7_4_7_6_v2.py#L594-L614) | score marginals, sets of trajectories and log-likelihoods; return |

**[`discovery_scene` L644](../../experiments/stage_7_4_7_6_v2.py#L644)**, read by line range:

| Lines | What happens |
|---|---|
| [L649–657](../../experiments/stage_7_4_7_6_v2.py#L649-L657) | render the scene; network reconstructions and forecasts |
| [L658–670](../../experiments/stage_7_4_7_6_v2.py#L658-L670) | the family oracle for each sequence: reconstruction and forecasts |
| [L671–685](../../experiments/stage_7_4_7_6_v2.py#L671-L685) | score reconstruction (unseen, deep, visible) and forecasts |
| [L686–689](../../experiments/stage_7_4_7_6_v2.py#L686-L689) | keep the example arrays; return |

**Tests:**

- The v2 trajectory reference combines the v2 statistics with the 7.4 trajectory posterior. It equals the 7.4 reference in clean water for every family, and its statistics match brute force for other sizes and for polygons.
- The both-renderer scene reproduces the 7.6 scene, and the families are the 7.6 ones.
- The runtime check catches leaked light.
- The noise sampler reproduces the CVAE's own sampling, the inverse-CDF draw matches numpy's, and shared uniforms couple identical posteriors.
- The five-way rule, the verdicts, the contrast signs and the table averaging follow the frozen rules.
- The training smoke seeds are the registered ones, and the seeds are new.

### The 7.7 chain: building unfamiliar objects step by step

The 7.7 studies stack. Each imports the earlier pieces unchanged and adds one:

```
object memory, with motion estimated causally (7.7A)    answers what was seen before
        |
generic priors on never-seen cells (7.7B)               near, smooth, convex
        |
Bayesian inference over composed shapes (7.7C)          a 4,096-shape grammar library
        |
verification against later evidence (7.7D)              whom to trust, learned late
        |
novelty from the first frames sets the prior trust (7.7E)
```

Common to all five:

- The perception knows no shape. It is the 7.2 intensity baseline refit on v2
  training data ([`intensity_probability` L328](../../experiments/stage_7_7a.py#L328)).
- The test scenes hold the seven 7.6 families (7.7C–E add `compositions`),
  as v2 images in the three water conditions. Each scene first passes the
  no-leak checks.
- The familiar network is the 7.1-v2 retrained 7.2 temporal network
  (`v2_temporal`, 3 seeds). 7.7C adds `v2_broad`, trained on grammar shapes.
- `raw_metrics.npz` stores squared-error sums per evaluator region
  (section 5). From 7.7C on, the primary score is the plain Brier on the
  whole hidden strip.

### 7.7A Object memory: how much does remembering solve?

Library: [`underwater_memory.py`](../../src/underwater_memory.py). The memory
assumes only that the object is rigid and slides. It knows no shape, size or
speed.

| Piece | What it does |
|---|---|
| [`ObjectMemory` L33](../../src/underwater_memory.py#L33) | evidence in object coordinates on a 192 × 192 canvas. For every object-relative point it keeps the summed perception values, an exact count of observations, and a count of confident detections |
| [`ObjectMemory.update` L53](../../src/underwater_memory.py#L53) | adds one frame's visible pixels at the object's current offset |
| [`ObjectMemory.predict` L64](../../src/underwater_memory.py#L64) | visible pixels: the current perception. Hidden pixels seen before: the smoothed memory, (evidence + α) ÷ (count + 2α). Hidden pixels never seen: a fallback value |
| [`estimate_offsets` L108](../../src/underwater_memory.py#L108) | the motion, estimated causally. It anchors at the first frame where the perception detects the object. Each later frame then takes the shift (up to 4 pixels per axis) that best agrees with the memory so far. A tiny penalty for changing the step breaks ties in favour of constant velocity |
| [`offset_score` L93](../../src/underwater_memory.py#L93) | that agreement. A detected object pixel scores 2q − 1, where q is how often the memory saw object at that point (+1 over object, −1 over background, 0 where never seen). A background pixel scores −q. Background over background scores 0, so the large static background cannot bias the estimate |
| [`memory_predictions` L145](../../src/underwater_memory.py#L145) | the causal predictions for a whole sequence: frame t uses frames 0..t |
| [`pixel_categories` L164](../../src/underwater_memory.py#L164) | evaluator-only (uses the true positions): labels each pixel near the object with category 1–4 (section 2) |
| [`category_sums` L200](../../src/underwater_memory.py#L200) | per category, and for the whole strip: object and background pixel counts, their squared errors, and object pixels predicted ≥ 0.5 |

**Runner pieces** (`stage_7_7a.py`):

| Function | What it does |
|---|---|
| [`calibrate` L336](../../experiments/stage_7_7a.py#L336) | refits the intensity perception on v2 training scenes. It then picks α from [`ALPHA_GRID` L79](../../experiments/stage_7_7a.py#L79) by the Brier on remembered validation pixels. No test data |
| [`scene_arrays` L368](../../experiments/stage_7_7a.py#L368) | renders one test scene's seven families (v2 packets) and runs the no-leak checks |
| [`scene_evaluation` L384](../../experiments/stage_7_7a.py#L384) | every predictor on every sequence (line map below) |
| [`RATIOS` L141](../../experiments/stage_7_7a.py#L141), [`ratio_terms` L524](../../experiments/stage_7_7a.py#L524) | the ratio estimands. The headline is the share of the network's hidden-region excess over the oracle that the hybrid removes |
| [`verdicts` L558](../../experiments/stage_7_7a.py#L558) | R1–R3, from the frozen rules in [`DECISION_RULES` L160](../../experiments/stage_7_7a.py#L160) |

**[`scene_evaluation` L384](../../experiments/stage_7_7a.py#L384)**, read by line range:

| Lines | What happens |
|---|---|
| [L386–394](../../experiments/stage_7_7a.py#L386-L394) | render the scene; the networks' predictions; the intensity perception |
| [L396–405](../../experiments/stage_7_7a.py#L396-L405) | per sequence: estimate the motion; record how often it is anchored and exactly right |
| [L406–412](../../experiments/stage_7_7a.py#L406-L412) | three memories: estimated motion (`mem_est`), true motion (`mem_oracle_motion`), and true visible occupancy with true motion (`mem_perfect`) |
| [L413–414](../../experiments/stage_7_7a.py#L413-L414) | `hybrid`: the memory where it remembers, the network elsewhere |
| [L415–420](../../experiments/stage_7_7a.py#L415-L420) | the privileged family oracle |
| [L421–432](../../experiments/stage_7_7a.py#L421-L432) | pixel categories (once per shape, since they do not depend on the water), category sums; return |

**Tests:**

- The categories match a brute-force check per object point, and the category sums add up.
- A perfect memory recovers every point seen before and nothing else, and the memory is causal.
- Motion is recovered from clean perception. The score has no background–background term, even with a noisy background.
- A location seen once is kept with float32 perception, and invalid pixels are ignored.
- Ratios of sums, estimability and the verdict rules.
- The seeds are new.

**Exploratory.** [`stage_7_7a_exploratory.py`](../../experiments/stage_7_7a_exploratory.py)
(the ratios by water condition) and
[`stage_7_7a_exploratory_families.py`](../../experiments/stage_7_7a_exploratory_families.py)
(by family and family group) recompute the frozen ratios from the saved raw
metrics.

### 7.7B Generic completion: do simple shape rules fill in what was never seen?

Library: [`underwater_completion.py`](../../src/underwater_completion.py). Three
priors answer the hidden pixels whose object-relative point has never been
seen. They work on the 7.7A memory's view of the current frame and know no
template, size or motion. A known cell has a soft memory value m, and every
other cell is unknown.

| Piece | What it does |
|---|---|
| [`object_cells` L70](../../src/underwater_completion.py#L70) | known cells with m ≥ 0.5, minus groups of fewer than 4 connected cells (sensor noise) |
| near: [`chebyshev_distance` L76](../../src/underwater_completion.py#L76) | the distance from each unknown cell to the nearest object cell |
| smooth: [`harmonic_fill` L176](../../src/underwater_completion.py#L176) | fills the unknown cells from the known values by exact harmonic interpolation: each unknown cell is the average of its 4 neighbours, with nothing flowing across the image border. It refuses an unknown region that touches no known cell ([`unknown_components_touch_known` L160](../../src/underwater_completion.py#L160)) |
| convex: [`convex_hull` L96](../../src/underwater_completion.py#L96), [`hull_signed_distance` L126](../../src/underwater_completion.py#L126) | signed distance to the convex hull of the object cells, positive inside |
| [`completion_features` L251](../../src/underwater_completion.py#L251) | all three features for a sequence, computed causally on evidence frames |
| [`fit_isotonic` L315](../../src/underwater_completion.py#L315), [`prior_probability` L331](../../src/underwater_completion.py#L331) | one calibration for every prior. It is a monotone fit (pool-adjacent-violators) on quantile bins of familiar validation data. The priors then differ only in the information they carry, not in how flexible their calibration is |
| [`region_masks` L337](../../src/underwater_completion.py#L337), [`region_sums` L342](../../src/underwater_completion.py#L342) | the evaluator regions (memory, predictive, never seen, and "far": hidden pixels outside the object's box) and their squared-error statistics |

**Runner pieces** (`stage_7_7b.py`):

| Function | What it does |
|---|---|
| [`calibrate` L408](../../experiments/stage_7_7b.py#L408) | reproduces 7.7A's perception and α exactly, checking them against the 7.7A run. It then fits one isotonic map per prior, and per perfect control, on familiar validation episodes |
| [`familiar_positions` L396](../../experiments/stage_7_7b.py#L396) | the true positions of those validation episodes, for the perfect controls |
| [`scene_evaluation` L451](../../experiments/stage_7_7b.py#L451) | line map below |
| [`REGIONS` L97](../../experiments/stage_7_7b.py#L97), [`region_table` L577](../../experiments/stage_7_7b.py#L577) | analysis regions as unions of the four stored ones (the statistics add up) |
| [`three_way` L642](../../experiments/stage_7_7b.py#L642), [`how_much` L652](../../experiments/stage_7_7b.py#L652) | the verdict rules that 7.7C–E reuse: supported / contradicted / null / undefined; and most / less than half / unresolved / not estimable |

**[`scene_evaluation` L451](../../experiments/stage_7_7b.py#L451)**, read by line range:

| Lines | What happens |
|---|---|
| [L453–463](../../experiments/stage_7_7b.py#L453-L463) | render the scene (7.7A's `scene_arrays`); the network; the perception |
| [L464–484](../../experiments/stage_7_7b.py#L464-L484) | per sequence, for the estimated and the perfect variant: the memory and the prior features. It checks that the priors answer exactly the hidden pixels the memory cannot, then builds each prior's prediction (the hybrid's everywhere else) |
| [L485–493](../../experiments/stage_7_7b.py#L485-L493) | motion diagnostics; the privileged family oracle |
| [L494–509](../../experiments/stage_7_7b.py#L494-L509) | regions and region sums; the share of the completion region the priors answered; return |

**Tests:**

- Harmonic fill matches a dense solve (wrapping strips included), gives a linear ramp across a band, obeys the maximum principle, and refuses an undetermined problem.
- The convex hull and signed distance are right, with Euclidean corners, and the hull fills a square seen on both sides of a strip.
- Components, object cells and Chebyshev distance are right, and every prior input points towards "object".
- Isotonic fits pool violators, stay monotone, and never do worse than the base rate.
- The priors answer exactly the hidden pixels the memory cannot. Unknown object pixels are categories 3 and 4 under true motion, the features are causal, and a square seen on both sides is closed exactly.
- Region sums, the empty far region, metrics from statistics, the verdict and ratio rules, and the 7.7A memory settings.
- The seeds are new.

**Exploratory.** [`stage_7_7b_exploratory_families.py`](../../experiments/stage_7_7b_exploratory_families.py)
(which families drive the ratios) and
[`stage_7_7b_exploratory_groups.py`](../../experiments/stage_7_7b_exploratory_groups.py)
(what memory alone and each prior remove per family group, and where the
differences come from) use the saved raw metrics only.

### 7.7C Composed shapes: does Bayesian inference over a shape library fill them in?

Library: [`underwater_grammar.py`](../../src/underwater_grammar.py) makes the
shapes and [`underwater_compositional.py`](../../src/underwater_compositional.py)
infers them.

| Piece | What it does |
|---|---|
| [`grammar_shape` L49](../../src/underwater_grammar.py#L49) | one shape: the union of 1–3 parts, each a rectangle, ellipse or triangle of random size and rotation. Each later part is centred on the edge of the shape so far, so the shape stays connected. A shape that does not fit the 20 × 20 canvas, or is too small, is redrawn |
| [`grammar_shapes` L78](../../src/underwater_grammar.py#L78) | many shapes, shape i from its own random stream. It can exclude given shapes, so held-out shapes never equal a library shape |
| [`familiar_canvas_shapes` L94](../../src/underwater_grammar.py#L94), [`grammar_dataset_v2` L106](../../src/underwater_grammar.py#L106) | the square and triangle on the same canvas; v2 episodes showing given shapes, with the familiar training draws |
| [`ShapeLibrary` L27](../../src/underwater_compositional.py#L27) | a set of shapes, with each shape's bounding box and a uniform prior over the positions that keep it inside the image |
| [`evidence_weights` L101](../../src/underwater_compositional.py#L101) | each known cell votes logit(m), with m clipped to [0.05, 0.95]; unknown cells vote 0 |
| [`placement_grid` L47](../../src/underwater_compositional.py#L47) | search only placements whose canvas covers every object cell. If none can, search everywhere (the frame is "relaxed") |
| [`library_predictive` L87](../../src/underwater_compositional.py#L87) | the posterior over (shape, position) at temperature τ, and its predictive occupancy: for each cell, the probability of the hypotheses that cover it |
| [`compositional_features` L108](../../src/underwater_compositional.py#L108) | per sequence, causally: the answer mask, the 7.7B smooth fill, and each library's prediction on unknown cells |
| [`best_iou` L158](../../src/underwater_compositional.py#L158) | how well the library can express a template: the best IoU with any library shape at any shift |

**Part 1.** [`stage_7_7c_train.py`](../../experiments/stage_7_7c_train.py)
trains the "broad" networks with the 7.2 temporal design and recipe. They see
v2 episodes with the 7.2 training draws, where episode i shows library shape i
([`broad_library` L54](../../experiments/stage_7_7c_train.py#L54),
[`datasets` L120](../../experiments/stage_7_7c_train.py#L120)). The broad and
familiar networks therefore differ only in the shapes they saw. Validation
uses held-out grammar shapes
([`validation_shapes` L59](../../experiments/stage_7_7c_train.py#L59)).

**Runner pieces** (`stage_7_7c.py`):

| Function | What it does |
|---|---|
| [`libraries` L381](../../experiments/stage_7_7c.py#L381) | the 4,096-shape grammar library ([`LIBRARY_SIZE` L47](../../experiments/stage_7_7c_train.py#L47)) and the familiar library (square, triangle) |
| [`calibrate` L391](../../experiments/stage_7_7c.py#L391) | reproduces 7.7A's perception and α. Then, on grammar validation episodes, it picks τ for each library from [`TAU_GRID` L22](../../src/underwater_compositional.py#L22) by Brier, and fits the isotonic maps |
| [`compositions_shapes` L449](../../experiments/stage_7_7c.py#L449) | the held-out test family: two shapes per scene with 2–3 parts, never equal to a library or validation shape |
| [`scene_arrays` L455](../../experiments/stage_7_7c.py#L455) | the seven 7.6 families plus `compositions` ([`FAMILIES` L83](../../experiments/stage_7_7c.py#L83)) |
| [`scene_evaluation` L474](../../experiments/stage_7_7c.py#L474) | line map below. 7.7D and 7.7E call it unchanged |
| [`expressibility` L614](../../experiments/stage_7_7c.py#L614) | descriptive: the best IoU of each test template with the library |

**[`scene_evaluation` L474](../../experiments/stage_7_7c.py#L474)**, read by line range:

| Lines | What happens |
|---|---|
| [L476–491](../../experiments/stage_7_7c.py#L476-L491) | render the scene; the familiar and broad networks; the perception; a per-scene reference cache (the held-out shapes are new in every scene) |
| [L492–520](../../experiments/stage_7_7c.py#L492-L520) | per sequence, for the estimated and perfect variants: memory, library inference at the calibrated τ, and the answer-mask check. Then the calibrated `smooth`, `library` and `library_familiar`, and the hybrids |
| [L521–530](../../experiments/stage_7_7c.py#L521-L530) | diagnostics; the privileged family oracle |
| [L531–546](../../experiments/stage_7_7c.py#L531-L546) | regions and region sums; return |

**Tests:**

- Grammar shapes are deterministic and connected, and they fit the canvas. Exclusion, minimum parts and part masks work.
- The predictive equals a brute-force posterior, and relaxation works when no canvas covers the cells. The true shape is recovered from clean evidence, inference is bitwise deterministic, and best IoU is right.
- The answer mask is the hidden, never-observed cells of answer frames.
- Ratio terms, the specifications, the verdicts, and each network kind's seeds.
- The seeds are new.

**Exploratory.** [`stage_7_7c_exploratory_expressibility.py`](../../experiments/stage_7_7c_exploratory_expressibility.py)
asks whether library inference wins where the library can express the shape.

### 7.7D Verification: can later evidence show which imagination to trust?

Library: [`underwater_verification.py`](../../src/underwater_verification.py).
Each source predicts every pixel. In object coordinates, the system keeps each
source's latest prediction for every point it has not seen yet. When a point
is first seen, each source pays the squared error between its stored
prediction and the system's own perception of the point. No evaluator
knowledge is used.

| Piece | What it does |
|---|---|
| [`verification_losses` L23](../../src/underwater_verification.py#L23) | per frame: each source's cumulative loss over the points first seen in frames 0..t, and how many points (and object points) have been checked |
| [`trust_weights` L53](../../src/underwater_verification.py#L53) | weights ∝ exp(−η × cumulative loss) |
| [`leader_weights` L60](../../src/underwater_verification.py#L60) | follow the leader: equal weight on the sources with the smallest loss |
| [`combine` L67](../../src/underwater_verification.py#L67) | the per-frame weighted mix of the sources |

**Runner pieces** (`stage_7_7d.py`):

| Function | What it does |
|---|---|
| [`sequence_sources` L316](../../experiments/stage_7_7d.py#L316) | rebuilds 7.7C's four sources for one sequence ([`SOURCE_LABELS` L71](../../experiments/stage_7_7d.py#L71)). There is one set per network pair ([`PAIRS` L72](../../experiments/stage_7_7d.py#L72): familiar seed i with broad seed i) |
| [`select_eta` L344](../../experiments/stage_7_7d.py#L344) | picks η from [`ETA_GRID` L15](../../src/underwater_verification.py#L15) by the mixture's Brier on every hidden pixel of validation episodes. No 7.7A–C calibration used these episodes ([`ETA_EPISODES` L68](../../experiments/stage_7_7d.py#L68)) |
| [`calibrate` L374](../../experiments/stage_7_7d.py#L374) | reproduces 7.7C's calibration exactly (checked against the 7.7C run), then selects η |
| [`scene_evaluation` L383](../../experiments/stage_7_7d.py#L383) | line map below |
| [`best_sources` L460](../../experiments/stage_7_7d.py#L460) | privileged and in-sample: for each family, the source with the lowest total strip squared error on the test scenes. This is the `best_source_by_family` control |

**[`scene_evaluation` L383](../../experiments/stage_7_7d.py#L383)**, read by line range:

| Lines | What happens |
|---|---|
| [L385–389](../../experiments/stage_7_7d.py#L385-L389) | run 7.7C's `scene_evaluation` unchanged and keep its predictions; the perception; η |
| [L393–406](../../experiments/stage_7_7d.py#L393-L406) | per sequence and network pair: the four sources and their verification losses. Then the `mixture`, `uniform` and follow-the-leader (`ftl`) combinations, and the mixture's own verification loss |
| [L407–412](../../experiments/stage_7_7d.py#L407-L412) | the phase: a frame counts as verified once at least one object point has been checked. Each region is split into an unverified and a verified part ([`STORED_REGIONS` L90](../../experiments/stage_7_7d.py#L90)), then summed |
| [L413–415](../../experiments/stage_7_7d.py#L413-L415) | diagnostics (checked points, verified frames, final weights); return |

**Tests:**

- The right source accumulates less loss, the counts are causal, and the weights are right.
- The validation sources equal the 7.7C test sources.
- The best source is chosen by summed strip squared error. Ratio terms, verdicts and specifications.
- The seeds are new.

### 7.7E Arbitration: can a novelty signal from the first frames choose sooner?

Library: [`underwater_arbitration.py`](../../src/underwater_arbitration.py).
Novelty is a Bayesian model comparison on the memory window. It is available
as soon as there is object evidence: the log evidence of the broad library
minus that of the familiar shapes. It uses 7.7C's likelihood, prior form and
placements. Positive novelty means the familiar shapes explain what was seen
worse, even after the bigger library pays its Occam penalty.

| Piece | What it does |
|---|---|
| [`_scores` L24](../../src/underwater_arbitration.py#L24) | the score of every (shape, canvas position) on the grid, and which placements stay inside the image: `[N, P]` |
| [`log_evidence` L38](../../src/underwater_arbitration.py#L38) | log Σ exp(score ÷ τ + log prior), with the prior normalized over the library's shapes |
| [`novelty_features` L54](../../src/underwater_arbitration.py#L54) | per frame, causally: broad minus familiar log evidence (0 in frames without object cells) |
| [`log_prior_trust` L75](../../src/underwater_arbitration.py#L75), [`prior_trust` L88](../../src/underwater_arbitration.py#L88) | the novelty gate. g = sigmoid(a − b × novelty) goes to `hybrid`, the familiar network. Of the rest, 1 − g, a share ε goes to `hybrid_broad`, ε to `smooth` and 1 − 2ε to `library`. It works in log space, so neither share rounds to 0 |
| [`arbiter_weights` L93](../../src/underwater_arbitration.py#L93) | posterior trust ∝ prior × exp(−η × cumulative verification loss), also in log space |

**Runner pieces** (`stage_7_7e.py`):

| Function | What it does |
|---|---|
| [`ETA` L71](../../experiments/stage_7_7e.py#L71) | η is 7.7D's frozen choice, checked against the 7.7D run |
| [`select_gate` L377](../../experiments/stage_7_7e.py#L377) | a grid search on validation episodes only. It chooses the arbiter's (a, b, ε, verification on or off) and the fixed prior's (a, ε, verification), each by Brier on every hidden pixel ([`A_GRID` L72](../../experiments/stage_7_7e.py#L72), [`B_GRID` L73](../../experiments/stage_7_7e.py#L73), [`EPSILON_GRID` L74](../../experiments/stage_7_7e.py#L74)) |
| [`calibrate` L427](../../experiments/stage_7_7e.py#L427) | reproduces 7.7C's calibration, checks η, then selects the gate |
| [`scene_evaluation` L440](../../experiments/stage_7_7e.py#L440) | line map below |
| [`gap_verdict` L568](../../experiments/stage_7_7e.py#L568), [`excess_verdict` L579](../../experiments/stage_7_7e.py#L579) | the R4 and R5 rules. R4 can also come out "averaging beats selection": that is the verdict when the privileged per-family choice does worse than the plain average |
| [`novelty_auroc` L593](../../experiments/stage_7_7e.py#L593) | descriptive: how well per-sequence novelty separates each family from the familiar one |
| [`selections_match` L786](../../experiments/stage_7_7e.py#L786) | `--verify`'s check of the re-run gate selection: the same choices exactly, and Brier values within 1e-6 |

**[`scene_evaluation` L440](../../experiments/stage_7_7e.py#L440)**, read by line range:

| Lines | What happens |
|---|---|
| [L442–447](../../experiments/stage_7_7e.py#L442-L447) | run 7.7C's `scene_evaluation` unchanged; the perception, α, τ and the selected gate |
| [L451–457](../../experiments/stage_7_7e.py#L451-L457) | per sequence: motion, novelty and the gate's prior. Also the fixed prior: the same form without novelty (b = 0), with its own fitted a and ε |
| [L459–472](../../experiments/stage_7_7e.py#L459-L472) | per network pair: the four sources and their verification losses, then six combinations ([`COMBINED` L96](../../experiments/stage_7_7e.py#L96)). They are `uniform`, `mixture` (7.7D), `fixed_prior`, `novelty_gate` (prior only), `novelty_verified` (prior × verification) and `arbiter` (whichever of the last two validation chose) |
| [L473–481](../../experiments/stage_7_7e.py#L473-L481) | the verified/unverified split, region sums and diagnostics; return |

**Tests:**

- Log evidence is the 7.7C model, and without evidence it is the prior mass of the covering placements. Novelty separates familiar from unfamiliar shapes and is causal.
- Prior trust and arbiter weights are right. The fixed-prior family contains both 7.7D predictors, and selection handles the verification choice.
- The shared predictors equal 7.7D's.
- Ratio terms and verdicts, novelty AUROC, and the specifications.
- The seeds are new.

**Exploratory.** [`stage_7_7e_exploratory_split_bound.py`](../../experiments/stage_7_7e_exploratory_split_bound.py)
recomputes the decision ratio from the raw sums with numpy only. It then
bounds how much of the gap a perfect familiar/unfamiliar split could close.

## 7. Exploratory scripts and the completion manifest

| Script | What it does |
|---|---|
| [`stage_7_2_exploratory.py`](../../experiments/stage_7_2_exploratory.py) | E1–E3, from the saved 7.2 raw metrics |
| [`stage_7_5_exploratory.py`](../../experiments/stage_7_5_exploratory.py) | the 7.5 final-frame results split by strip width, from the saved 7.5 raw metrics. It only prints the table; it writes no files |
| [`stage_7_6_exploratory.py`](../../experiments/stage_7_6_exploratory.py) | the novelty score with the intensity threshold instead of the learned perception ([`intensity_misfit` L35](../../experiments/stage_7_6_exploratory.py#L35)) |
| [`stage_7_1_v2_exploratory.py`](../../experiments/stage_7_1_v2_exploratory.py) | E1: is the cost of high turbidity concentrated in low-contrast scenes? (rank correlations, from the saved 7.1-v2 raw metrics and the scenes' nuisance values) |
| [`stage_7_7a_exploratory.py`](../../experiments/stage_7_7a_exploratory.py), [`stage_7_7a_exploratory_families.py`](../../experiments/stage_7_7a_exploratory_families.py) | the 7.7A ratio estimands by water condition, and by family and family group |
| [`stage_7_7b_exploratory_families.py`](../../experiments/stage_7_7b_exploratory_families.py), [`stage_7_7b_exploratory_groups.py`](../../experiments/stage_7_7b_exploratory_groups.py) | which families drive the 7.7B ratios; per family group, what memory alone and each prior remove, and how much of each difference lies in the far region |
| [`stage_7_7c_exploratory_expressibility.py`](../../experiments/stage_7_7c_exploratory_expressibility.py) | does library inference win where the library can express the shape? (per family, and per scene for the held-out compositions) |
| [`stage_7_7e_exploratory_split_bound.py`](../../experiments/stage_7_7e_exploratory_split_bound.py) | recomputes the 7.7E decision ratio with numpy only and checks it against `summary.json`; then bounds what a perfect familiar/unfamiliar split could close ([`strip_squared_errors` L44](../../experiments/stage_7_7e_exploratory_split_bound.py#L44)) |
| [`research/stage_7_7e/design_checks.py`](../stage_7_7e/design_checks.py) | not exploratory: the 7.7E design checks, run before the freeze on validation episodes and a dedicated design-check seed. They record the signal's timing, separation and gate grid, never test outcomes |
| `stage_7_X_pilot.py` (7.1-v2 on) | the power pilots (section 5). Not evidence |
| [`stage_7_manifest.py`](../../experiments/stage_7_manifest.py) | builds `completion_manifest.json` from the protocols, run folders, verify logs and the hand-written `hypothesis_status.json` ([`main` L72](../../experiments/stage_7_manifest.py#L72)). It covers all 14 entries in [`STAGES` L22](../../experiments/stage_7_manifest.py#L22), the 7.7C training run among them, and stops if `hypothesis_status.json` lacks one. It runs no experiment |

The 7.1-v2 and later exploratory scripts state their question in the
docstring and are marked post hoc. Exploratory outputs go to new folders and
refuse to overwrite, with two exceptions. The 7.5 script only prints. The 7.7E
split-bound script rewrites its own output folder (`exist_ok=True`); its
output is deterministic, but a re-run replaces the files.

## 8. Glossary

| Term | Plain meaning |
|---|---|
| Brier score | mean of (predicted probability − truth)². 0 is perfect |
| balanced Brier | the average of the Brier on object pixels and the Brier on background pixels. Stops "predict empty everywhere" from looking good when the object is small |
| IoU | overlap ÷ union of the predicted (p ≥ 0.5) and true object pixels. 1 is perfect |
| Dice, precision, recall | other overlap scores. Precision: how much of the prediction is right. Recall: how much of the object is found |
| ECE | calibration error: the gap between stated confidence and how often it is right |
| paired bootstrap, 95 % interval | resample the scenes 2,000 times and recompute the mean difference. "Paired" means both methods are scored on the same scenes |
| energy score | for a set of samples: the average distance from each sample to the truth, minus half the average distance between samples. Lower is better. It rewards being close without punishing honest spread |
| coverage (IoU ≥ 0.9) | at least one of the K samples matches the truth. 7.3 checks this inside the hidden strip; 7.4 checks all 4 future frames |
| nearest error, diversity | wrong pixels in the best sample; the average difference between samples |
| valid rate | the fraction of samples that are one connected object fitting in 15×15 |
| log p(true), zero support | how much probability a model gives the exact truth. −∞ (zero support) means it cannot represent the truth at all |
| IWAE | a lower bound on the CVAE's log p(true); the real value is at least this |
| KL, posterior collapse | the KL term in the CVAE loss. Collapse means the model learned to ignore its random code z, so every sample is the same |
| privileged | knows things a real system would not (renderer, blur, noise, shape list). An answer key, not a competitor |
| particles, importance weights | a population of hypotheses, each weighted by how well it explains the evidence |
| ESS | effective sample size = 1 / Σ w². From 1 (one particle has all the weight) to N (all equal) |
| Metropolis–Hastings move | "try a new idea; keep it with a probability set by how well it explains the evidence compared with the old one" |
| β (beta) | the temperature that softens the learned evidence (7.5) |
| AUROC | the chance that a random unfamiliar case scores higher than a random familiar one. 0.5 is a coin flip, 1 is perfect |
| risk–coverage | refuse the most novel X % of cases; how good are the rest? |
| smoke run | a tiny run that only checks the code works end to end |
| protected manifest | a SHA-256 list of earlier files; `check_protected` fails if any of them changed |
| leakage | light from a hidden object reaching visible pixels through the blur. It happens with the 7.1 renderer only |
| occluder | the v2 strip: a matte body in front of the object, with the background's colour |
| power pilot | a small run on a dedicated smoke seed that measures how much results vary between scenes, so a fixed rule can choose how many test scenes give intervals of the wanted width |
| common random numbers | giving paired versions of one scene the same random draws, so their difference is less noisy |
| sufficient statistics | the few sums (pixel counts, summed squared errors) from which every score can be rebuilt exactly |
| ratio of sums | a "how much" quantity computed as one total divided by another over all scenes, not as an average of per-scene ratios |
| excess, gain, closure | excess: the network's squared error minus the oracle's. Gain: the network's minus a predictor's. Closure (7.7D–E): how much of the gap between plain averaging and the privileged per-family best source a rule closes |
| harmonic interpolation | filling unknown cells so that each equals the average of its neighbours: the smoothest fill consistent with the known values |
| convex hull | the smallest convex shape containing a set of points |
| Chebyshev distance | distance counted in king's moves on a chessboard: the larger of the row and column offsets |
| isotonic calibration, pool-adjacent-violators | mapping a score to a probability with a fit that can only rise as the score rises; neighbouring bins that break the order are merged |
| grammar shape, library | a shape built from 1–3 simple parts; the library is the fixed set of 4,096 such shapes that 7.7C infers over and trains the broad network on |
| analysis by synthesis | explaining an image by searching for the hypothesis whose drawing best matches it |
| temperature τ | divides the scores before the softmax; a larger τ gives a flatter, less confident posterior |
| log evidence, Occam penalty | how well a whole model explains the data, averaged over all its hypotheses. A bigger model spreads its prior thinner, so it pays a penalty for its extra freedom |
| novelty (7.7E) | broad-library log evidence minus familiar-shape log evidence. Positive means "this does not look like a square or a triangle" |
| prequential verification | scoring each source on predictions it made before the evidence arrived |
| exponential weights, η | trust ∝ exp(−η × cumulative loss); a larger η moves trust to the best-verified source faster |
| follow the leader | all trust on the source with the smallest loss so far |
| gate, arbiter | the gate sets the prior trust from novelty. The arbiter multiplies that prior by the verification weights |
| in-sample choice | a choice made by looking at the test results themselves. Here only the privileged `best_source_by_family` does this, as an upper reference |

## 9. Rough edges

**Long lines and long functions.** The 7.2–7.6 library files are mostly
short: lines over 100 characters number 0 in `underwater_models.py`, 2–4 in
metrics, reference, benchmark and discovery, 9–11 in belief and forecast, and
19 in generative. The later library files are also short (53–355 lines) but
wider: 5–24 lines over 100 characters each, and 53 in
`underwater_completion.py`. The runners are the hard part:

| Runner | Lines | Lines over 100 characters | Longest function |
|---|---:|---:|---|
| `stage_7_2.py` | 883 | 117 | `make_figures`, 74 lines |
| `stage_7_3.py` | 841 | 160 | `scene_evaluation`, 92 |
| `stage_7_4.py` | 856 | 179 | `scene_evaluation`, 120 (the longest evaluation function) |
| `stage_7_5.py` | 558 | 109 | `evaluate`, 37 |
| `stage_7_6.py` | 545 | 113 | `sequence_values`, 63 |
| `stage_7_1_v2.py` | 871 | 191 | `protocol_settings`, 73 |
| `stage_7_4_7_6_v2.py` | 1,274 | 323 | `protocol_settings`, 139 |
| `stage_7_7a.py` | 852 | 208 | `protocol_settings`, 89 |
| `stage_7_7b.py` | 964 | 247 | `protocol_settings`, 114 |
| `stage_7_7c.py` | 983 | 241 | `protocol_settings`, 105 |
| `stage_7_7d.py` | 767 | 193 | `protocol_settings`, 71 |
| `stage_7_7e.py` | 881 | 238 | `protocol_settings`, 98 |

In the later runners the longest function is always `protocol_settings`. It
is a list of frozen settings, not logic. Their per-scene evaluation functions
are at most 73 lines (7.7C's `scene_evaluation`). The line-range maps above
are the way through the long functions.

**Why the code was not reformatted.** Each run's `environment.json` stores the
SHA-256 of every source file, and later stages' protected manifests store them
too. Editing a file in place, even only its formatting or comments, makes
`--verify` fail. From 7.4/7.6-v2 on, each frozen protocol also stores the
SHA-256 of its analysis code, so even a comment edit fails the protocol check.
A readability pass would need new, separately named files that leave these as
the record.

**The 7.5 strip-width script was saved after the fact.** `results/stage_7_5/20261128_belief_v1_exploratory/EXPLORATORY.md`
came from a one-off command, run right after the 7.5 verification, that read
`raw_metrics.npz`. On 2026-11-29 that code was copied verbatim from the session
transcript into `experiments/stage_7_5_exploratory.py`; only a docstring was
added. Its printed output has the same SHA-256 as the saved table, which stays
the record. Run it from the repository root (its input path is relative), and
never redirect its output onto the saved table: that file is protected.

**7.2 smoke mode reads real test scenes** (the first 6). Do not run it casually.

**Docstrings that no longer match the code.** These files are frozen, so the
docstrings stay as they are:

- 7.7A [`scene_evaluation` L384](../../experiments/stage_7_7a.py#L384) says the
  motion diagnostics are `[F, S, C, 2]`. They have 3 columns: the anchored
  fraction, exact offsets, and exact steps.
- 7.7B [`calibrate` L408](../../experiments/stage_7_7b.py#L408) says it fits
  "the prior logistics". It fits isotonic maps (`fit_isotonic`).

**A name prefix routes a lookup.** 7.7C names its held-out shapes
`polygon_comp_…` ([L458](../../experiments/stage_7_7c.py#L458)). The frozen 7.6
[`family_template` L30](../../src/underwater_discovery.py#L30) looks up every
name that starts with `polygon_` in the polygon dictionary, and the prefix lets
it find them there. The held-out shapes are not polygons.

**Later runners depend on an earlier runner's internals.** 7.7D and 7.7E call
7.7C's `scene_evaluation` unchanged. They read the arrays it leaves in its
`keep` dictionary: `keys`, `frames`, `masks`, `truths`, `predictions` and
`categories`. A change to 7.7C would change them, so the frozen hashes make
any such change fail `--verify`.

**`REGIONS` changes type.** In 7.1-v2 and 7.7A it is a tuple of region names.
From 7.7B on it is a dictionary that maps each analysis region to the stored
regions it adds up.

**Do not edit `readme.md` or the root `.gitignore`.** Both are hashed in every
protected manifest, so editing them breaks every stage's `--verify`. To stop git
from tracking the `results/*/checkpoints/*.pt` files, add a new
`results/.gitignore` or use `.git/info/exclude` instead.

## 10. Commands

Run every test (165 after Stage 7.7E; 66 at the end of Stage 7.6):

```bash
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -v
```

Re-check an executed run (read-only; replace the stage and folder):

```bash
.venv/bin/python experiments/stage_7_2.py --verify results/stage_7_2/20261128_perception_v1
```

Every executed run, then the manifest. Each `--verify` is read-only; the
last command rewrites `completion_manifest.json`, a living file:

```bash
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

The 7.1-v2 and 7.4/7.6-v2 verifies also re-check their training part. The
7.7C training is its own run, so it has its own `--verify`.

The tests and all fourteen verifies in one go, recording exit codes and key
counts. It took about 28 minutes on the original machine. The full output goes
to `<log file>.full`, and `research/stage_7/final_verification.log` is its
latest record:

```bash
zsh research/stage_7_7e/run_all_verifies.sh <log file> results/stage_7_7e/20261130_arbitration_v1
```

Re-check the 7.5 strip-width table (diff prints nothing when they are identical):

```bash
.venv/bin/python experiments/stage_7_5_exploratory.py | diff - results/stage_7_5/20261128_belief_v1_exploratory/EXPLORATORY.md
```
