# Literature Review — Predictive Visual Internal Reasoning

## Purpose

Situate PVIR relative to existing work on belief updating, predictive perception, object permanence, world models, and multi-hypothesis tracking. The general concept is not scientifically unprecedented. The potential contribution is **how a neural network generates, evaluates, discards, and reconstructs competing internal visual hypotheses**—and under what conditions that process helps or harms perception.

## Conceptual neighbors

| Existing research | Connection to PVIR |
| --- | --- |
| Bayesian filtering | Updating beliefs using incoming observations |
| Predictive coding | Comparing internal predictions against sensory input |
| Object permanence | Maintaining representations of objects that cannot currently be seen |
| World models | Predicting future states of an environment |
| Multi-hypothesis tracking | Maintaining competing explanations for an object's movement |
| Analysis by synthesis | Generating candidate explanations and comparing them against observations |

PVIR sits at the intersection: internal visual hypotheses (analysis-by-synthesis / imagination) + masked prediction error (predictive coding) + probabilistic reweighting (Bayesian filtering) + persistence across occlusion (object permanence), evaluated for both benefit and overconfident failure.

## Closely related papers and projects

### Multimodal fish tracking and corrective guidance

**Teach a Molmo2Fish (2026)** — [arXiv:2608.18602](https://arxiv.org/abs/2608.18602)

BeeryLab-adjacent work on multimodal fish tracking and correcting predictions through human language guidance. PVIR investigates *internally* generated predictive hypotheses as an additional mechanism, rather than relying primarily on external language correction. Relevant later for Stages 3–5 (real underwater / sonar), not for Sprint 01 synthetic shapes.

### Object permanence via self-supervision

**iSEE: Object Permanence Through Self-Supervision (2026)** — [arXiv:2610.01201](https://arxiv.org/abs/2610.01201)

Learns to maintain object representations during occlusion and re-identify objects when they reappear. Directly relevant to PVIR metrics on recovery after occlusion and temporal Stage 2. Difference: iSEE focuses on permanence and re-identification; PVIR focuses on **competing visual hypotheses** and belief revision when identity is ambiguous under incomplete evidence.

### Uncertainty-aware tracking through occlusion

**Seeing through Occlusion: Uncertainty-aware Joint Physical Tracking and Prediction** — [escholarship.org/uc/item/20w6k4fd](https://escholarship.org/uc/item/20w6k4fd)

Combines perception and physical reasoning to predict the state of obscured moving objects. Particularly close to the proposed concept. PVIR emphasizes internally generated *visual* candidates and explicit multi-hypothesis belief updates scored on visible pixels, plus the dual research question of when imagination causes confident error.

### Object permanence in the wild

**Tracking through Containers and Occluders in the Wild (TCOW)** — [tcow.cs.columbia.edu](https://tcow.cs.columbia.edu/)

Evaluates whether video models can track objects that become hidden and their understanding of object permanence. Useful benchmark mindset for Stage 2; Sprint 01 uses fully controllable synthetic occlusion so ground-truth visibility masks are exact.

## Classical and foundational threads (to cite in writeups)

- **Bayesian filtering / particle filters**: maintain and reweight a distribution over latent states given observations.
- **Predictive coding**: hierarchical models that transmit prediction errors rather than raw sensory signals.
- **Analysis by synthesis**: invert a generative model by proposing candidates and matching to data.
- **Multiple hypothesis tracking (MHT)**: classical radar/vision tracking with competing association hypotheses.
- **World models (e.g. Ha & Schmidhuber; Dreamer-family)**: learn dynamics in latent space for prediction and control—related to Stage 2 temporal prediction, but PVIR Stage 1 prioritizes perception under incomplete *current* evidence.

## Positioning: what might be original

Not original as a bare idea: “predict, compare, update” appears throughout the above literatures.

Possibly original as a research program:

1. **Neural multi-hypothesis visual imagination** for identification under controlled partial observability, with beliefs updated from masked reconstruction error.
2. Explicit study of **when imagination improves perception vs. when it produces confident wrong beliefs**.
3. Methodological continuity with Visual Internal Reasoning: **ablate internal imagery** while holding the rest of the architecture fixed.
4. A staged path from synthetic shapes → temporal world modeling → underwater video → sonar → multimodal (optical + sonar) hypothesis testing.

## Datasets for later stages (not Sprint 01)

| Stage | Resource | Role |
| --- | --- | --- |
| 3 | [Multiple Fish Tracking Dataset 2025](https://vranlee.github.io/SU-T/) (~48k frames, ~408k boxes) | Real underwater optical tracking |
| 4 | [Caltech Fish Counting Dataset](https://data.caltech.edu/records/1y23m-j8r69) | Sonar / fish counting benchmark (BeeryLab-relevant) |
| 5 | [SOVIS](https://github.com/weitung/sovis-dataset) (~69k synchronized pairs) | Multimodal sonar–vision hypotheses |

Sprint 01 uses only programmatic synthetic circles, squares, triangles, and ellipses—no external dataset download required.

## Open gaps this project targets

1. Few works jointly ask the **benefit and danger** of internal visual imagination for perception.
2. Hypothesis **generation, discard, and reconstruction** under a neural imagination loop is underexplored relative to reweighting alone.
3. Evidence-masked scoring that forbids treating invented occluded content as observation is easy to omit and consequential when included.
4. A clean ablation of internal visual reconstructions (VIR-style) is rarely the primary evaluation for multi-hypothesis perception systems.

## Working summary

PVIR inherits machinery from Bayesian filtering, predictive coding, object permanence, world models, multi-hypothesis tracking, and analysis-by-synthesis. The research bet is that a carefully designed cycle—observe → imagine competing explanations → predict → compare on visible evidence → revise or regenerate—can improve perception under incomplete information, and that characterizing failure modes is as important as reporting accuracy gains.
