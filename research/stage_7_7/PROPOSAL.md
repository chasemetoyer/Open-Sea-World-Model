# Stage 7.7 proposal: constructing accurate representations of unfamiliar objects

Written 2026-11-29 during the Stage 7.4/7.6-v2 re-test. It is a plan, not a result:
- nothing here has been implemented or tested
- no test data of any stage was used to write it

Its status after review is in the last section.

## The capability gap

| capability | status after Stage 7 |
|---|---|
| imagining something previously learned | demonstrated in simulation (familiar objects) |
| recognizing that something is unfamiliar | demonstrated in simulation (misfit AUROC 0.93–1.00, Stage 7.6) |
| constructing an accurate representation of something unfamiliar | not achieved |

## What Stage 7 already tells us

- **A privileged observer reconstructs unfamiliar objects well.** The Stage 7.6 family
  oracle reaches unseen balanced Brier 0.002–0.046 on every shifted family. The learned
  models fail because their hypothesis space holds only squares and triangles ("cannot
  generate").
  - Qualification (from review): the oracle is told the family's exact templates, size
    and motion. Its success shows the evidence can discriminate among a few correct
    hypotheses. It does not show that a model without that knowledge can recover the
    structure; that remains to be demonstrated.
- **Detecting novelty already works.** The evidence-versus-familiar-explanation misfit
  flags unfamiliar shape, size and motion with AUROC 0.93–1.00. It can act as the
  trigger for constructing something new.
- **Much of the "hidden" object is seen at some other time** (measurement below). The
  learned networks complete those pixels with square/triangle parts even though the
  sensor already showed them. So part of what Stage 7 read as a failure of imagination
  may be a failure of object-centric memory and temporal integration.

### Observability measurement (exploratory, geometry only)

Method:
- 600 scenes from a dedicated unit-test seed (no test seed of any stage)
- the three test strip widths (scene index mod 3)
- six size-15 templates: square, triangle and four of the frozen polygons
- cardinal motion
- no rendering: object masks, states and validity masks only

Measure: for each hidden object pixel in each frame, whether the same point of the
(rigid) object is visible in an earlier frame, only in a later frame, or never in the
12 frames. Fractions are of hidden object pixel-frames.

| strip width | previously observed | observed only later | never observed |
|---|---:|---:|---:|
| 0.10 (6 px) | 74% | 21% | 5% |
| 0.25 (16 px) | 46% | 30% | 24% |
| 0.40 (26 px) | 27% | 23% | 50% |

Geometric visibility does not guarantee usable information in turbid water: blur and
noise degrade what a visible pixel says. Stage 7.7A re-measures this formally on its
own seeds.

## Proposed direction: build from evidence first, imagine only what was never seen

An object is represented as a small program, shape plus rigid motion. Hypotheses are
kept or rejected by comparing what they predict the sensor should see with what it
sees (analysis-by-synthesis), as Bayesian Program Learning does for handwritten
characters [Lake et al. 2015]. In order of priority:

1. **Object-centric memory (first).**
   - Estimate the object's motion from its visible part, align frames to the object,
     and accumulate evidence for each object point.
   - Precedents:
     - common-fate object learning [Tangemann et al. 2021]
     - Spelke-object inference [Chen et al. 2022]
     - Bayes3D learns models of novel objects from a handful of views [Gothoskar et al.
       2023, preprint]
     - FINV keeps a particle set of shape hypotheses, updated per observation [Sun et
       al. 2024]
     - temporal evidence and generative priors combined for video amodal segmentation
       (CVPR 2025, cited in review)
2. **Generic structural completion.** Shape-agnostic priors (smoothness, compactness,
   connectedness) for parts never observed.
3. **Compositional imagination.** A prior over shapes built from learned parts and
   relations, learned from a broad background set (BPL's "learning to learn").
   Precedents:
   - shape programs and part assembly [ShapeAssembly 2020; CSGNet 2018; CompoNet 2019;
     Superquadrics 2019]
   - library growth when the old library fails [DreamCoder, Ellis et al. 2023]
   - compositional part models are robust to occlusion [Kortylewski et al. 2020]
   - humans appear to represent shapes by medial-axis skeletons [Firestone & Scholl
     2014]
4. **Structural mutation.** Sampling moves that edit the program: add, remove, split
   or merge parts, or move boundaries, with bottom-up proposals [Tu & Zhu 2002
   data-driven MCMC; 3DP3's involutive structure moves, Gothoskar et al. 2021]. Stage
   7.5's regeneration supplies the "regenerate" step; it lacked new hypotheses to
   propose.
5. **Active perception.** Choose observations by expected information about the
   never-observed parts (next-best-view literature, e.g. Daudelin & Campbell 2017).
6. **Category creation.** A Chinese-restaurant-process "known category or new one"
   prior [Sanborn et al. 2010; Navarro & Kemp 2017; FLOWR, Willes et al. 2022].
7. **Acoustic sensing.** A simulator version with a sonar channel that keeps range
   information in turbid water [AONeuS, Qadri et al. 2024; Collado-Gonzalez et al.
   2025; Kim et al. 2026].

## Evaluation principles (adopted from review)

**Four pixel categories.** Every hidden pixel is scored in one of four categories,
defined by the evaluator from the true motion. Each tests a different capability:

| region | capability tested |
|---|---|
| currently visible | perception |
| currently hidden, previously visible | memory |
| never previously visible, revealed later | predictive imagination: the prediction is made before the revealing evidence arrives and checked against it |
| never visible in the sequence | uncertain structural completion (calibration, coverage of the truth among hypotheses) |

**Oracle-motion control.** Every memory model is also run with the true motion, to
separate failures of alignment from failures of structural imagination.

**Separate generators.** Test families come from generators frozen before design and
kept out of the hypothesis space. The frozen polygons are random star-shaped polygons;
a star-convex prior would contain them by construction.

**Corrected renderer.** Only the corrected (v2) renderer is used. Under the 7.1 renderer
hidden parts leak through the blur.

**Freezing.** Every earlier result stays frozen. Every stage has a frozen protocol,
fresh seeds and a single evaluation.

**Training set size.** Broadening the familiar training set is needed for learning
primitives (BPL used 30 alphabets). The size, for example "50 shapes", is arbitrary and
must be justified in that stage's protocol.

## Roadmap after review (proposed, not formally defined)

| stage | content |
|---|---|
| 7.1–7.6 | complete; corrected-simulator re-tests: 7.2 (Stage 7.1-v2), 7.4/7.6 (Stage 7.4/7.6-v2) |
| **7.7A** | object-centric memory: how much of unfamiliar-object reconstruction is solved by memory alone? Estimated vs oracle motion; four pixel categories |
| 7.7B | generic structural completion (smoothness, shape-agnostic priors) |
| 7.7C | compositional imagination: held-out combinations of learned primitives |
| 7.7D | hypothesis verification: predictions tested against later-revealed evidence |
| 8 | acoustic perception (simulated sonar); review cautioned against postponing it indefinitely |
| 9 | multimodal world modeling (optical + acoustic fusion) |
| 10 | real underwater validation |

## Decision (2026-11-29)

**Authorized now:** Stage 7.7A only, to start after the Stage 7.4/7.6-v2 re-test has
been verified. Its purpose is to measure how much unfamiliar-object reconstruction
memory alone can solve. Whatever memory cannot solve becomes the target for
constructive imagination (7.7B–D).

**Not authorized yet:**
- full probabilistic program induction
- category creation
- training another large generative model

## References

- Lake, Salakhutdinov & Tenenbaum (2015). Human-level concept learning through probabilistic program induction. *Science*. https://doi.org/10.1126/science.aab3050
- Lake, Salakhutdinov & Tenenbaum (2019). The Omniglot challenge: a 3-year progress report. https://doi.org/10.1016/j.cobeha.2019.04.007
- Tangemann et al. (2021). Unsupervised object learning via common fate. https://arxiv.org/abs/2110.06562
- Chen et al. (2022). Unsupervised segmentation in real-world images via Spelke object inference. https://arxiv.org/abs/2205.08515
- Gothoskar et al. (2023, preprint). Bayes3D. https://doi.org/10.48550/arxiv.2312.08715
- Sun et al. (2024). Partial-view object view synthesis via filtering inversion (FINV). https://doi.org/10.1109/3dv62453.2024.00105
- Gothoskar et al. (2021). 3DP3: 3D scene perception via probabilistic programming. https://doi.org/10.48550/arxiv.2111.00312
- Kulkarni et al. (2015). Picture: a probabilistic programming language for scene perception. https://doi.org/10.1109/cvpr.2015.7299068
- Jones et al. (2020). ShapeAssembly. https://doi.org/10.1145/3414685.3417812
- Sharma et al. (2018). CSGNet. https://doi.org/10.1109/cvpr.2018.00578
- Schor et al. (2019). CompoNet: learning to generate the unseen. https://doi.org/10.1109/iccv.2019.00885
- Paschalidou et al. (2019). Superquadrics revisited. https://doi.org/10.1109/cvpr.2019.01059
- Ellis et al. (2023). DreamCoder. https://doi.org/10.1098/rsta.2022.0050
- Kortylewski et al. (2020). Compositional convolutional neural networks. https://doi.org/10.1109/cvpr42600.2020.00896
- Firestone & Scholl (2014). Shape skeletons in human vision (via PubMed). https://doi.org/10.1177/0956797613507584
- Tu & Zhu (2002). Image segmentation by data-driven MCMC. https://doi.org/10.1109/34.1000239
- Sanborn, Griffiths & Navarro (2010). Rational approximations to rational models. https://doi.org/10.1037/a0020511
- Navarro & Kemp (2017). None of the above: a Bayesian account of the detection of novel categories. https://doi.org/10.1037/rev0000077
- Willes et al. (2022). Bayesian embeddings for few-shot open world recognition. https://doi.org/10.1109/tpami.2022.3201541
- Daudelin & Campbell (2017). An adaptable, probabilistic, next-best view algorithm. https://doi.org/10.1109/lra.2017.2660769
- Qadri et al. (2024). AONeuS: acoustic-optical sensor fusion. https://doi.org/10.1145/3641519.3657446
- Collado-Gonzalez et al. (2025). Opti-acoustic scene reconstruction in highly turbid water. https://doi.org/10.1109/iros60139.2025.11247733
- Kim et al. (2026). Two-stage probabilistic 3D reconstruction via sonar and optical fusion in turbid environments. https://doi.org/10.1007/s12555-026-00045-2

## Status update (2026-11-29, after Stage 7.7A)

**Stage 7.7A is complete and verified** (`research/stage_7_7a/README.md`). Memory alone
solves **36% [32%, 41%]** of the network's hidden-region excess error on unfamiliar
objects, measured against the privileged family oracle. In clear water it solves 43%,
which is close to its ceiling. For shape-unfamiliar objects it solves 42%. For familiar
shapes under unfamiliar motion it makes things worse; all of these splits are post hoc.

The excess splits as follows:

| category | share of the excess | memory's result |
|---|---|---|
| seen earlier | 45% | memory removes 80% (95% in clear water, 100% with true motion) |
| first seen later | 24% | |
| never seen | 31% | |

**Implications for the roadmap:**
- **7.7B–D have a measured target.** It is the 55% in the "first seen later" and "never
  seen" categories, where the network's balanced Brier is about 0.31–0.32 against the
  oracle's 0.04–0.07.
- **Memory and learned priors must be arbitrated.** On familiar objects the learned prior
  beats memory, especially in turbid water. The novelty detector from Stage 7.6 is a
  candidate for choosing between them.
- **Under turbidity, perception limits memory.** A shape-agnostic perception misses
  blurred pixels. This supports the review's point that geometric visibility is not
  usable information, and it argues for not postponing acoustic sensing indefinitely.

Each next step still needs its own authorization, frozen protocol and fresh seeds.


## Status update (2026-11-29, after Stage 7.7B)

**Stage 7.7B is complete and verified** (`research/stage_7_7b/README.md`). It applied
generic, shape-agnostic priors to the 7.7A memory, on the hidden parts not yet seen:

| prior | what it assumes |
|---|---|
| proximity | object parts lie near the parts already seen |
| smoothness | harmonic interpolation across the gap |
| closure | the object fills the convex hull of what was seen |

**Results:**
- **Shape-unfamiliar objects** (frozen polygons, crescents, chevrons): memory +
  smoothness removes 76% of the network's whole hidden-strip excess; memory alone removes
  35%. In the not-yet-seen parts (box regions) the figure is 72%. Most of the gain is
  already proximity to the seen parts. Smoothness adds significantly beyond proximity, and
  closure adds a little.
- **All six unfamiliar families:** memory + smoothness removes 55% [49%, 60%] of the
  network's hidden-strip excess over the family oracle. Memory alone removes 29%. Whether
  this is "most" is unresolved.
- **Familiar shapes**, including familiar shapes under new motion: the learned network beats
  every generic prior by a wide margin. Size changes are mixed.
- **With perfect evidence**, smoothness removes about half (47%) of the excess in the parts
  not yet seen. The rest requires knowing how far an object extends beyond what was seen,
  which these generic priors cannot supply.

**Implications for the roadmap:**
- **Arbitration is the clearest next step.** Use learned shape knowledge where the familiar
  explanation fits and generic structure where it fails, with the Stage 7.6 misfit detector
  as the switch. It is not authorized; it would be its own frozen study.
- **7.7C and 7.7D** (compositional shape priors; testing hypotheses against later evidence)
  target the remaining half of the not-yet-seen excess.
- **Turbidity.** At high turbidity, imperfect perception and alignment cost the smoothness
  prior about 0.05 Brier in the not-yet-seen parts, against about 0.001 in clean water.
  This is another argument for not postponing acoustic sensing.

Each next step still needs its own authorization, frozen protocol and fresh seeds.

## Decision (2026-11-29, after Stage 7.7B)

**Authorized by the user:** "Proceed with 7.7C, then 7.7D, and then do the arbitration study if you still see it as a
needed fit." Each stage keeps its own frozen protocol, fresh seeds and single evaluation. Still not authorized: full
probabilistic program induction, category creation, training a large generative model. Stage 7.7C retrains only the
small Stage 7.2 perception network, with the same recipe, on a broader set of shapes, as Stage 7.1-v2 retrained it on
corrected images.

## Status update (2026-11-30, after Stage 7.7C)

**Stage 7.7C is complete and verified** (`research/stage_7_7c/README.md`). Experience was 4,096
shapes built from parts (unions of rotated boxes, ellipses and wedges). Two systems used it:
- explicit Bayesian inference over shape and position with that library
- the same small network as before, trained on those shapes

**Results:**
- **Breadth of experience is the big step.** Memory plus a network trained on the broad shapes
  removes 67% of the familiar network's hidden-region excess on unfamiliar objects; memory plus
  the familiar network removes 37%. On the not-yet-seen parts of shape-unfamiliar objects the
  error falls fourfold. The grammar approximately covers most test families, but the gain holds
  on shapes it covers poorly too: 82–84% for crescents and chevrons (descriptive).
- **Explicit inference over the same library adds a little: 70% instead of 67%.** It wins only
  where the library holds near-exact copies (simple shapes at new sizes). It loses where the
  grammar cannot express the shape (crescents, chevrons).
- **On new combinations of the parts, the library ties the network.** A finite library is not a
  compositional model.

**Implications:**
- No single source of shape knowledge is best everywhere. The familiar network still wins on
  familiar shapes. Choosing the source per object is therefore the next question; 7.7D tests
  choosing it by verifying each source's predictions against parts revealed later.
- Real compositional generalization would need parts assembled on the fly to fit the evidence
  (program induction), which is not authorized.

## Status update (2026-11-30, after Stage 7.7D)

**Stage 7.7D is complete and verified** (`research/stage_7_7d/README.md`). The system checked each
imagination source's predictions against parts revealed later, using its own perception, and
trusted sources by their record on the object in view.

**What worked.** Trust moves to the right kind of knowledge: the familiar network for familiar
objects, the library for large simple shapes. Error falls in the not-yet-seen parts once reveals
have happened.

**What did not.** Verification comes too late for most of the error, because most hidden-part
pixel-frames occur before anything is revealed. Overall it beats plain averaging only slightly,
ties the best single source, and recovers 4% of what perfect per-family arbitration would gain.
By the frozen rule, the arbitration study is needed: choosing whom to trust must use a signal
available from the first frame.

## Status update (2026-11-30, after Stage 7.7E)

**Stage 7.7E is complete and verified** (`research/stage_7_7e/README.md`). From the first frame in
which an object has been seen, the system asked whether the familiar shapes explain the evidence in
its memory as well as the broad library does (a log Bayes factor), and set its trust in the
familiar network from that.

**What worked.** This first-frame novelty signal does what verification could not.
- The rule with novelty beats the best rule without it, Stage 7.7D's verification and the best
  single source, in clean water and at high turbidity.
- It closes 37% [28%, 46%] of the gap between averaging the sources and a privileged per-family
  choice of source. Verification alone and a tuned fixed prior close none of it.
- The gain comes before anything is revealed, and in the not-yet-seen parts of objects.

**What did not.** Less than half of the gap is closed.
- Novelty makes only a two-way split (familiar or not). It cannot choose among the broad sources,
  and on the shape-unfamiliar families the arbiter is worse than the library alone.
- The gate keeps some trust in the familiar network on unfamiliar shapes. On geometry and
  combined, most of it sits in frames before any evidence, where the gate's trust (1/2) matches
  the half-familiar validation mix, and that leftover trust alone cancels the gain there. A perfect
  familiar/unfamiliar split would close at least 54% (post hoc bound).
- Blur makes familiar shapes look novel at high turbidity.
- Verification on top of novelty hurts, except where the choice among the broad sources matters.

**Possible next steps** (not started; each needs the user's decision):
- Measure how much of the error sits in frames before any evidence (this run does not store that
  split). If it matters, give those frames a trust that does not depend on the validation mix.
- Keep the novelty gate between familiar and broad, and use verification only to choose among the
  broad sources.
- Make novelty account for perception quality, so that blur does not read as novelty.
