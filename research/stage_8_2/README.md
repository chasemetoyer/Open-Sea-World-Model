# Stage 8.2: sonar-only perception and reconstruction

**Status:** implemented, executed once, verified. Which claims are scientifically supported, and how strongly, is in
the completion table at the end.
- **Frozen plans:**
  - [`PROTOCOL.md`](PROTOCOL.md)
  - `training_protocol.json` (sha256 `93a88cc7…`, frozen 16:50:42 before training)
  - `protocol.json` (sha256 `42cb3fed…`, frozen 18:08:11 before the test run)
- **Evidence:** `results/stage_8_2/20261130_sonar_perception_v1/`. Training is under `training/`; the generated report
  is `REPORT.md`.
- **Nothing earlier was modified:** the 1,895 protected files are unchanged. The final checks (`final_checks.log`,
  18:21–19:20) pass:
  - 232/232 tests
  - all 14 Stage 7 verifies, with unchanged counts
  - the Stage 8.1 verify (6,048 sonar and 2,016 optical sequences bit for bit)
  - both Stage 8.2 verifies (replay difference 0.0)
  - every seed scan, rerun after these documents were written

## Question

From sonar pings alone, how well is an object's footprint reconstructed on the camera grid? Where does the acoustic
evidence suffice, and where does a learned model fall back on familiar-shape priors?

## Verdict

The test set is 48 fresh scenes × 7 families × 2 shapes × 12 pings. Unless stated otherwise, results are for the south
pose in the standard acoustic condition, scored by plain Brier in the acoustic shadow. Intervals are scene-paired 95%.

**P1, supported.** A single-ping network infers the hidden part of familiar objects far beyond evidence-only carving.
- Shadow Brier: 0.0072 for the network, 0.2363 for carving.
- Difference: **−0.229 [−0.254, −0.205]**.

**P2 (descriptive).** The temporal network sits just above the privileged perfect-geometry evidence limit.
- Shadow Brier: 0.0036 for the network, 0.0026 for the reference.
- Difference: **+0.0010 [+0.0004, +0.0020]**.
- It closes **99.6% [99.1%, 99.8%]** of the gap from carving to that limit.

**P3, supported, in its pre-committed narrow reading.** On shape-unfamiliar objects (the polygon, geometry and combined
families), the network's shadow prediction agrees more with a familiar template anchored on the observed surface than
with the truth.
- IoU 0.764 with the template, against 0.413 with the truth.
- Difference: **+0.350 [+0.341, +0.359]**.
- **Why P3 alone is not enough.** P3, and the familiar-likeness companion S15 (+0.440 [+0.434, +0.447]: predicted
  masks 0.786, true shapes 0.346), would both also reward a generic compact filler about 15 px across.
- **The size pull is the descriptive evidence that the completion is template-specific.** It is not tested.
  - The network fills 1.62× the true shadow area for 10 px objects, but only 0.67× for 20 px objects.
  - It even leaves part of the observed front of 20 px objects unmarked: observed-region Brier 0.138, against 0.0003
    on familiar shapes.
  - A filler that followed the observed width would not do that; a 15 px template does.
- **Disclosure:** P3's comparator was changed after the first power pilot, where the original was found to be
  degenerate (see Disclosures). This test run is its first independent evaluation.

**In one sentence.** From sonar alone, the footprint of a familiar object is reconstructed almost perfectly (temporal
shadow IoU 0.978), but almost none of that accuracy is observed. About 89% of the object lies in acoustic shadow, and
the network fills it from its familiar-shape prior. It fills the shadow of objects it has never seen in the same way,
at the familiar size.

## What the sonar observes (descriptive, all test frames)

The sonar sees only the face of each object that faces it. The interior and the far side are never ensonified.

| family | object pixels observed (south) | in shadow (south) | observed (west) |
|---|---|---|---|
| familiar (15 px square or triangle) | 10.9% | 89.1% | 10.9% |
| scale 10 / scale 20 | 17.1% / 7.4% | 82.9% / 92.6% | 16.8% / 7.6% |
| polygons | 17.9% | 82.1% | 17.1% |
| geometry (crescent, chevron) | 19.9% | 80.1% | 26.1% |

No object pixel was ever lit or partly lit: every object pixel is either observed or in shadow.

The camera's strip is the band of the scene the camera cannot see. The temporal network recovers 99.7% of the familiar
object pixels hidden there (strip recall). Only 11.5% of them carry a sonar first hit; the other 88.5% are recovered by
inference.

## Evidence versus prior

On familiar shapes, the shadow-region Brier scores separate the two:

| predictor | what it knows | shadow Brier |
|---|---|---|
| `carving_perfect` (PRIV.) | the true evidence regions, flat prior (training base rate) | 0.231 |
| carving | evidence read from the image, flat prior | 0.236 |
| frame-only network | one ping, learned familiar prior | 0.0072 |
| `reference_frame` (PRIV.) | exact first hits of one ping, familiar catalog | 0.0065 |
| temporal network | pings 0..t, learned familiar prior | 0.0036 |
| `reference_temporal` (PRIV.) | exact first hits of pings 0..t, familiar catalog | 0.0026 |

- **Evidence alone leaves the shadow at base-rate accuracy.** The familiar prior removes 98.9% of that error, and the
  networks have learned that prior almost exactly.
- **On unfamiliar shapes, the prior is the wrong one.** The temporal network is *worse* than evidence-only carving there
  (S6: +0.078 [+0.062, +0.095]; 0.2155 against 0.1372).
- **It over-fills.** In the shadow it predicts 2.35× the true object area. It pulls sizes toward the familiar 15 px:
  1.62× for 10 px objects, 0.67× for 20 px objects.
- **The evidence is not the bottleneck.** The privileged family oracle, which knows the family's two shapes, is
  essentially exact on every family (shadow Brier 0.0000–0.0059). So the evidence pins the object down once its shape
  is known, and what is missing is the right prior.

## Secondary results (intervals only, no verdicts)

| | contrast | result |
|---|---|---|
| S1 | memory: temporal − frame-only, familiar | −0.0036 [−0.0060, −0.0013] |
| S3 | frame-only network − frame reference, familiar | +0.0007 [+0.0004, +0.0011] |
| S4 | shape-unfamiliar − familiar, temporal (balanced Brier) | +0.144 [+0.120, +0.169] |
| S5 | size-or-motion − familiar, temporal (balanced Brier) | +0.094 [+0.084, +0.105] |
| S7 | forcing statistic, frame-only network | +0.335 [+0.325, +0.343] |
| S8 | temporal − family oracle, shape-unfamiliar | +0.216 [+0.186, +0.246] |
| S9 | degraded − standard, temporal, familiar | −0.0002 [−0.0008, +0.0002] |
| S10 | clean − standard, temporal, familiar | −0.0006 [−0.0014, −0.0001] |
| S11 | west − south, temporal, familiar (balanced Brier)¹ | +0.144 [+0.112, +0.178] |
| S12 | west − south, reference, familiar (balanced Brier) | −0.0035 [−0.0062, −0.0015] |
| S13 | temporal − carving, observed region, familiar | −0.224 [−0.250, −0.197] |
| S14 | temporal − carving, whole tile, familiar | −0.035 [−0.036, −0.034] |

¹ S4 and S11 agree to four decimals only by coincidence: first means 0.149255 and 0.149262. The per-scene values
differ, and so do the intervals.

The secondary contrasts are S1–S15. PROTOCOL.md's summary line lists S1–S14, but S15 was added before the freeze: it
is in `protocol.json` and in PROTOCOL.md's forcing section.

- **Memory helps, by resolving the square/triangle ambiguity.**
  - From the south, a square and a triangle can show the same front face. Their side faces differ in height, so they
    become distinguishable only when the object moves off-centre.
  - Over the 12 pings, the one-ping predictors get worse. The frame-only network goes from 0.0048 at the first ping to
    0.0098 at the last; the frame-only reference, from 0.0044 to 0.0088. Their curves move together, so this comes from
    the evidence (where the objects have moved to), not from the network.
  - The predictors with memory improve instead: the temporal network from 0.0056 to 0.0031, the temporal reference
    from 0.0044 to 0.0021.
  - All three temporal seeds (0.0033–0.0038) beat all three frame-only seeds (0.0072–0.0073).
- **Acoustic degradation barely matters for shadow inference** (S9, S10). Every condition still shows the front surface
  and the shadow's extent, and those are what the inference uses.
- **The learned sonar perception does not transfer across viewpoints** (S11). Networks trained at the south pose reach
  a shadow Brier of 0.119 at the west pose, against 0.0036 at south.
  - The evidence is better at west: there the reference is exact (S12). From the west, the triangle's stepped roof
    faces the sonar, so a square and a triangle never show the same front.
  - So the failure is the network's, not the evidence's.
- **The networks read the evidence that carving cannot** (S13). Observed-region Brier is 0.0003 for the networks and
  0.224 for carving.
  - A return straddles the pixel boundary at the face, so the free pixel in front and the object pixel behind look
    alike.
  - The networks use the context (lit floor in front, shadow behind); carving's near band cannot.
- **Motion family.** The familiar reference assumes cardinal motion, so its temporal version fails on diagonal motion
  (0.1125). The network does not (0.0026).

## Figures

All are in `results/stage_8_2/20261130_sonar_perception_v1/`.
- `examples.png`: test scenes 0 and 1, frame 6, south pose, standard condition. Columns:
  - the input (maximum channel)
  - the acoustic regions
  - the truth
  - carving
  - both networks
  - the privileged predictors
- `families.png`: shadow Brier by family and predictor.
- `frames.png`: shadow Brier per ping, for familiar and shape-unfamiliar objects.
- `conditions_poses.png`: shadow Brier by pose and condition, familiar.

## What was built

| file | role |
|---|---|
| `src/underwater_sonar_perception.py` | seeds; randomized training conditions; scan-converted inputs (mean, max, min over 4 × 4 sub-points); evidence regions; beam carving and its fit |
| `src/underwater_sonar_reference.py` | test-time only: the PRIVILEGED perfect-geometry references (`PlacementCatalog`, `perfect_geometry_posteriors`), the surface-anchored familiar completion, the test-sequence renderer |
| `experiments/stage_8_2_train.py` | training protocol; data; the Stage 7.2 recipe and the unchanged `PerceptionNet`; baseline fits; protected snapshot; training verify |
| `experiments/stage_8_2.py` | test protocol; per-scene evaluation; statistics, contrasts, verdicts; pilot rule; report and figures; verify |
| `tests/test_stage_8_2.py` | 34 tests covering conditions, inputs, regions, carving, references (against brute force), completion, metrics, causality, the recipe, seeds |
| `research/stage_8_2/run_all_verifies.sh` | every unit test and every earlier verify, then both Stage 8.2 verifies |

Reproduce, from the repository root:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests
.venv/bin/python experiments/stage_8_2_train.py --verify results/stage_8_2/20261130_sonar_perception_v1
.venv/bin/python experiments/stage_8_2.py --verify results/stage_8_2/20261130_sonar_perception_v1
```

Training on Apple MPS is not guaranteed to be bit-reproducible across machines, so the checkpoints are saved. The
verifies check that:
- the training data and every test scene's data regenerate exactly
- the baselines refit exactly
- the checkpoint selection replays
- three test scenes replay within a relative tolerance of 1e-6 (this run: 0.0)

## Limitations

- **The simulated sonar is a 2D physical approximation, not a calibrated simulator** (Stage 8.1). It assumes:
  - tall opaque objects with full shadows
  - pixelated geometry
  - no elevation, multipath or layover

  The results are about this simulated sensor.
- **Narrow training.** The networks were trained on two familiar shapes at one pose. Their forcing of unfamiliar
  objects into familiar templates reflects that narrow experience: the Stage 7.2 finding, repeated acoustically. Broad
  shape experience (the Stage 7.7C grammar) is Stage 8.4's question.
- **The reference is a bound, not the image posterior.** It conditions on exact first hits; an exact image likelihood
  is intractable here. P2's gap therefore includes the cost of noise. The soft observation model equals the
  exact-profile posterior to within 1.6e-4 (largest posterior mass off exact hypotheses).
- **The familiar reference is misspecified on unfamiliar families** and is descriptive there.
- **The completion is biased toward squares in ties.** When a square and a triangle explain the front equally well, it
  always picks the square.
- **48 test scenes,** as the frozen pilot rule gave. The primary intervals are narrow; some secondary ones are wide.
- **No correction for multiplicity** across the 18 contrasts.
- **Carving is a simple inverse sensor model.** A more elaborate one could read the observed region better, but in the
  shadow any evidence-only predictor is bounded by `carving_perfect` (0.231).

## Disclosures (all before the freezes; smoke and pilot seeds only)

1. **Carving gained a near class.** On the smoke run, a return straddling the pixel boundary at the object's face made
   the first-detection class hold only 0.8% object pixels.
2. **Contrast S8 changed** from oracle − familiar reference to temporal − oracle. The reference is misspecified off the
   familiar family.
3. **Independent code review.** It found no blocking bug, and all 13 of its findings were adopted (listed in
   PROTOCOL.md).
4. **P3's comparator was changed after the first power pilot.**
   - *What went wrong:* the Stage 7.2 completion (equal weights) degenerated on sonar evidence. With a thin outline
     surrounded by lit floor, its maximum was an arbitrary all-shadow placement at the far end of the shadow wedge.
   - *Effect on the first pilot:* IoU with the network 0.01–0.03; P3 −0.184; the rule recommended 144 scenes.
   - *The fix:* `surface_completion` covers the most observed object pixels first, on the principle that forcing means
     a familiar template behind the observed surface.
   - *Added at the same time:* the template-specific companion S15 and the area ratio.
   - *Second pilot:* P3 +0.345; the rule gave 48 scenes.
   - *Process:* the definition was written into PROTOCOL.md before the second pilot and committed not to be revisited.
5. **Neither pilot verifies under the frozen code, as expected.** Each was verified before the change that invalidates
   it:
   - the first before the P3 fix
   - the second before `TEST_SCENES` was set, since that changes the runner's pinned hash

   Their folders and verify logs are kept.
6. **The probe seed that Stage 8.1 burned was not used.** All Stage 8.2 seeds are fresh, and the scans check them in
   both directions.

## Completion status

| claim | implemented | executed | verified | scientifically supported |
|---|---|---|---|---|
| Sonar-only networks reconstruct familiar footprints almost perfectly; almost all of it is inferred, not observed | yes | yes | yes | yes, for this simulated sensor and familiar shapes |
| A learned single-ping network beats evidence-only carving in the shadow (P1) | yes | yes | yes | yes |
| The temporal network is within 0.0010 of the perfect-geometry evidence limit (P2) | yes | yes | yes | yes (descriptive; the reference is a bound) |
| On unfamiliar shapes the shadow prediction agrees more with a surface-anchored familiar template than with the truth (P3) | yes | yes | yes | supported, in P3's narrow reading. Template specificity rests on the size pull and S15, both descriptive. P3's comparator was changed after the first pilot. |
| Learning hurts on unfamiliar shapes relative to carving (S6) | yes | yes | yes | supported as a secondary contrast |
| Memory resolves the square/triangle ambiguity (S1) | yes | yes | yes | supported as a secondary contrast |
| Acoustic degradation barely affects shadow inference (S9, S10) | yes | yes | yes | descriptive (within these conditions) |
| Learned sonar perception does not transfer to an untrained pose (S11) | yes | yes | yes | supported as a secondary contrast |
