# Stage 8 roadmap: acoustic perception (designs for 8.2–8.5)

**Status:** Stage 8 is complete.
- Stage 8.1: the acoustic environment, `research/stage_8_1/`.
- Stage 8.2: sonar-only perception, `research/stage_8_2/`.
- Stage 8.3: acoustic memory and prediction, `research/stage_8_3/`.
- Stage 8.4: acoustic imagination, `research/stage_8_4/`.
- Stage 8.5: optical against acoustic, `research/stage_8_5/`.

Learned multimodal fusion is Stage 9, which is not started. Each study gets its own frozen protocol, fresh seeds and a power pilot on smoke seeds before its single test run.
The overall status is in `research/stage_8/PROGRESS.md`.

**The research question of Stage 8.** Do acoustic observations supply information that lets a world model
reconstruct, remember, predict and imagine structures that optical evidence alone cannot? And how much of what a
model then gets right is *new evidence* rather than *prior knowledge*? Sonar is not assumed to be better. Every
comparison is two-sided, and each design names regions and conditions where the camera should win.

**Out of scope until Stage 9:** learned multimodal fusion. Stage 8 builds the acoustic branch and compares the two
branches side by side, on the same latent scenes, in one world frame.

## What Stage 8.1 provides to every later study

- **One world frame.** Exact transforms pixel ↔ world ↔ (range, bearing), and scan conversion onto the optical
  camera grid (`src/underwater_sonar.py`).
- **A sonar packet** with no shadow or validity mask. A model must infer what is in shadow.
- **Evaluator-only `AcousticTruth`** per ping:
  - first hits
  - observed object pixels: an object pixel carries an imaged first hit
  - ensonified (lit) and shadowed fractions of every camera pixel
  - polar categories: seafloor, object surface, shadow, mixed
- **The facts that shape every later design** (descriptive, 8.1 validation seed, south pose; see the 8.1 README for
  all families and poses):
  - The sonar observes only the outline facing it: about 39% of outline pixels per ping, 35–46% by family, and up
    to 46% from the oblique northeast pose. It never sees an object's interior or its far side.
  - Optically, the strip hides about 21% of object pixels per frame. Of those, the sonar observes 11.5%: 7% for
    large squares, up to 20% for thin crescents and chevrons.
  - About 19% of object pixels are seen by neither modality in a single frame.
  - The seafloor/shadow contrast falls with range, sharply in degraded water (AUROC about 0.97 near, 0.66 far).
    Object returns stay well separated from the seafloor in every family, pose and condition (AUROC ≥ 0.995; the
    lowest is 0.9954).

## Shared evaluation framework (8.2–8.5)

**Evidence categories** (evaluator-only, per camera pixel and frame). Each modality has its own evidence:
- *Optical:* visible, or hidden by the strip.
- *Acoustic:*
  - object surface observed (it carries a first hit)
  - free floor observed (lit)
  - shadow (unobserved)
  - outside the fan or the window

For object pixels this gives four cells:

| | Seen acoustically | Not seen acoustically |
|---|---|---|
| **Seen optically** | both | optical only |
| **Not seen optically** | acoustic only | neither |

The temporal categories of Stage 7.7A apply per modality: seen before, first seen later, never seen.

**Separating new evidence from prior knowledge**, in two complementary ways:
1. **By category.** Accuracy on "acoustic only" pixels is information the sonar newly supplies, since the camera has
   no current evidence there. Accuracy on "neither" pixels can only come from priors or memory.
2. **By reference.** Each modality gets two privileged answer keys built on its own forward model:
   - an *evidence-led* reference: a broad shape prior, the 4,096-shape grammar library of 7.7C
   - a *prior-informed* reference: the familiar catalog, as in Stage 7

   What the evidence-led reference recovers is supplied by the evidence. The extra that the familiar prior adds is
   inference from prior knowledge. A learned model's gap to each reference shows which one it resembles.

**Common rules**
- Training on familiar shapes only; testing on the seven Stage 7.6 families, plus composed shapes in 8.4.
- Primary score: plain Brier per region. Scene-paired bootstrap intervals; ratios of sums for "how much" estimands.
- Contrasts and decision rules frozen before the single run. Undefined results reported as undefined.
- Privileged references labelled as such. Negative results kept.
- Claims labelled as implemented, executed, verified or scientifically supported.

**Integrity, as in Stage 7**
- frozen protocol, with the analysis code's SHA-256 pinned
- fresh seeds, plus a scan that no earlier seed literal appears
- smoke runs and pilots on dedicated smoke seeds only
- a protected snapshot of every earlier file
- an independent code review before the freeze
- `--verify` that regenerates all test data and replays scenes

## 8.2 Sonar-only perception and reconstruction: done

Executed and verified. The design, results and disclosures are in `research/stage_8_2/README.md`; the frozen protocol is
`research/stage_8_2/PROTOCOL.md`. The test set was 48 fresh scenes, south pose, standard condition, scored in the
acoustic shadow:
- **P1, supported:** frame-only network − carving, −0.229.
- **P2:** temporal network − perfect-geometry reference, +0.0010. The network closes 99.6% of the gap from carving to
  that limit.
- **P3, supported:** forcing statistic +0.350, with familiar likeness +0.44. The comparator was changed after the first
  pilot, and this is disclosed.

**Design lessons that carry into 8.3–8.5**
- **References.** An exact image likelihood is intractable for this sonar: speckle is correlated across cells and
  static across pings. Privileged references condition on perfect geometry (first-hit outcomes) instead, and are a
  bound.
- **Familiar completions** must be anchored on the observed surface. Stage 7.2's equal-weight completion degenerates on
  sonar evidence.
- **Inputs.** A return straddles the pixel boundary at the face, so evidence read from pixels needs context (or a near
  band, for carving).

**Facts that shape the later designs**
- **The sonar observes about 11% of a familiar object's pixels per ping.** The other 89% are in shadow, so a sonar-only
  footprint is almost entirely inferred.
- **The networks learned the familiar prior almost exactly and impose it on unfamiliar shapes.** They predict 2.35× the
  true shadow area, and pull sizes toward 15 px. On unfamiliar shapes they are worse than evidence-only carving.
- **With the right family prior, the acoustic evidence suffices.** The family oracle is exact.
- **Acoustic degradation barely changes shadow inference.** Networks trained at one pose fail at another, while the
  evidence there is just as good.

## 8.3 Acoustic object memory and temporal prediction: done

Executed and verified. The design, results and disclosures are in `research/stage_8_3/README.md`; the frozen protocol is
`research/stage_8_3/PROTOCOL.md`. The test set was 48 fresh scenes, south pose, standard condition:
- **M1, supported:** memory-plus-network hybrid − network, −0.110, on seen-before pixels of unfamiliar objects. Those
  pixels are mostly free floor at the shadow edges.
- **M2, supported, small:** −0.011 over all hidden pixels near the object. Even perfect evidence caps this at −0.027.
- **F1, supported:** temporal forecaster − persistence, −0.028.
- **F2:** the forecaster is +0.0019 above the privileged roll-forward.
- **Motion** is recovered from sonar alone on 84–99% of steps.
- **The diagonal-motion expectation (D1–D4) is not supported.**

**Facts that shape 8.4 and 8.5**
- **Memory has little to work with.** A translating object keeps showing a fixed sonar the same face. Twelve pings add
  about two percentage points of each object to one ping's view; 78–91% of object pixels are never observed. So 8.4's
  completions must come from priors, not accumulated evidence.
- **The limit on memory is perception, not motion.** Perception cost is 0.32 and motion cost 0.003 on seen-before
  pixels. A better evidence reader, or more viewpoints (a moving sonar), would be the levers.
- **The best acoustic systems for 8.5:** the 8.2 temporal network, the 8.3 hybrid, which gives a small gain on
  unfamiliar shapes but hurts on familiar ones, and the 8.3 forecaster.

## 8.4 Acoustic generative imagination and unfamiliar-object generalization: done

Executed and verified. The design, results and disclosures are in `research/stage_8_4/README.md`; the frozen protocol is
`research/stage_8_4/PROTOCOL.md`. The test set was 192 fresh scenes, eight families (the seven Stage 7.6 families plus
held-out compositions), south pose, standard condition, scored in the true acoustic shadow:
- **R1, supported:** memory + broad network − memory + familiar network on shape-unfamiliar objects, −0.118. The broad
  network removes 0.65 of the familiar hybrid's shadow excess over the family oracle.
- **R2–R4, contradicted:** the library loses to the broad network (+0.014) and to smoothness (+0.011) on shape-unfamiliar
  objects, and to the broad network on held-out compositions (+0.008). It wins only on familiar shapes at another size
  or with diagonal motion.
- **R5, supported:** the novelty-gated arbiter beats the best rule without novelty (plain averaging), −0.010 over all
  eight families. It closes 0.655 of the arbitration gap.
- **Verification adds almost nothing** on sonar (−0.0005).

**Facts that shape 8.5**
- **The best acoustic systems for the comparison:**
  - the 8.4 arbiter, the best non-privileged predictor over all families (shadow Brier 0.045)
  - memory + broad network, the best single source on shape-unfamiliar objects and compositions
  - the familiar network, nearly exact on familiar shapes
- **In the acoustic shadow, a privileged oracle closes the remaining error.** This line first read "the remaining error
  is mostly prior knowledge, not evidence", which overreaches (corrected after Stage 8.5; see PROGRESS, 2026-12-01).
  - The family oracle (exact prior, perfect acoustic geometry, known motion set) is exact on unfamiliar shapes. That
    shows the shadow can be filled under those strong assumptions. It does not show that the unseen geometry is
    identifiable from the real sonar observations.
  - The library with perfect evidence is no better than the broad network with estimated evidence.
- **So 8.5's "prior-informed" references matter as much as its evidence categories.** For pixels the sonar never sees,
  which system wins depends on whose prior fits the object.
- **Novelty fails on objects larger than familiar** (scale_20): the evidence model penalizes covering lit floor more
  than missing the front.

## 8.5 Optical versus acoustic perception under matched conditions: done

Executed and verified. The design, results and disclosures are in `research/stage_8_5/README.md`; the frozen protocol is
`research/stage_8_5/PROTOCOL.md`.
- **Setup:** 144 fresh scenes, the eight families, optical clean, low and high × acoustic clean, standard and degraded,
  south pose.
- **Systems:** the frozen Stage 7.7E arbiter against the frozen Stage 8.4 arbiter, with like-for-like layers.
- **Regions:** inside each object's box, by when each modality has seen a pixel.

At the nominal pair (optical low, acoustic standard), acoustic − optical:
- **P1, new information** (sonar now, camera not yet): −0.080, acoustic better; −0.405 on object pixels.
- **P2, sensing vs camera memory:** −0.0050 (upper bound −0.00004), acoustic better but marginal. The camera's memory
  nearly matches the sonar's sensing.
- **P3, camera advantage** (camera now, sonar not): +0.105, optical better.
- **P4, prior only** (neither yet): −0.101, acoustic better on object pixels (−0.196); the camera is better on free
  pixels (+0.020).
- **Whole box:** the camera's system is better, +0.039 (object +0.049, free +0.033). At high turbidity the difference is
  inconclusive (+0.007).
- **Conditions:**
  - high turbidity costs the camera most in its memory and prior regions (+0.068, +0.065)
  - acoustic degradation costs little
  - the condition interaction is zero by construction without fusion
- **Range:** the camera's advantage on pixels both modalities sense grows with distance from the sonar (+0.008).

**Facts that shape Stage 9 (fusion)**
- **The modalities are complementary by region.**
  - The sonar's gains are concentrated in the small regions the camera cannot see: 6.8% of box pixels are new
    information, 8.8% prior only.
  - The camera wins the largest region: 43.8% of box pixels, where it sees and the sonar does not.
  - A fusion system has a clear target: trust each modality where it has current evidence.
- **Memory competes with sensing.** The camera's memory of what it saw is nearly as good as the sonar's current
  sensing, except in high turbidity.
- **Where neither has seen, both arbiters sit about 0.10 above their own prior-informed oracle.**
  - That oracle knows the family templates and, for the sonar, the perfect geometry, so the gap closes under those
    assumptions.
  - Whether the unseen geometry is identifiable from the real observations is open: several structures may give the same
    sonar returns, and surrounding observations may constrain pixels never seen directly.
  - Stage 9 should test this directly, with sensor removal, mismatched sensors and controlled evidence reveal.

## Order, dependencies, compute

- **Order:** 8.2 → 8.3 → 8.4 → 8.5. Each later study reuses the frozen systems of the earlier ones.
- **Compute:** each study fits the M4 Pro laptop, needing no paid compute. Estimates are 1–3 h per study including
  training; 8.5 has no training.
- **Before each study:** a design review, a power pilot on smoke seeds, then the frozen protocol.
