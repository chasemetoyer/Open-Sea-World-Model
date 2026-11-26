# Experimental Protocol — Experiment 01

## Title

**Can imagination improve perception?** Controlled comparison of direct, temporal, Bayesian, single-hypothesis, and multi-hypothesis systems on synthetic shapes under occlusion and noise.

## Scope

Sprint 01 / Stage 1 only: static (and short-sequence) synthetic perception. No fish, sonar, or foundation models. All data generated programmatically with known ground truth.

## Research question operationalized

Does multi-hypothesis internal visual imagination (System E) improve recognition and calibration under incomplete observations relative to Systems A–D, and under what occlusion/noise regimes does imagination increase confident error?

## Synthetic environment

### Object classes

| ID | Shape |
| --- | --- |
| 0 | Circle |
| 1 | Triangle |
| 2 | Square |
| 3 | Ellipse |

### Generation targets

- Approximately **20,000** synthetic images or short sequences.
- Randomized size, rotation, position, background, and (for sequences) motion.
- Controlled factors: occlusion, blur, missing frames, visual noise, unseen configurations (held-out for OOD).

### Phases

- **Phase A**: Objects with known identities; clean and lightly corrupted observations for training baselines.
- **Phase B**: Increasing occlusion measured from **object pixels** (not image area). Illustrative coverage levels: 0%, 25%, 50%, 75% of object pixels occluded.

Ground-truth visibility mask \(M_t\) is derived from which object pixels remain visible after the occluder is applied.

### Controllable simulator knobs (for interactive / sweep evaluation)

| Knob | Example default | Role |
| --- | --- | --- |
| Occluder coverage | 50% of object pixels | Partial observability |
| Visual noise intensity | 20% | Sensory corruption |
| Observation frames | 4 | Temporal evidence length |

## Systems under comparison

| System | Mechanism |
| --- | --- |
| A — Direct perception | Standard CNN identifying the object from the current frame |
| B — Temporal perception | Network using previous and current observations |
| C — Bayesian baseline | Explicit probabilistic updating across candidate hypotheses (non-neural matching in early sprint) |
| D — Single imagination | One candidate representation; compare with observations |
| E — Multi-hypothesis imagination | Multiple candidates; score; revise beliefs (central mechanism) |

### Fairness constraints

- All temporal systems receive the **same real observations**.
- Comparable training and computational budgets wherever possible.
- Improvements must not be attributable solely to extra information or extra compute.

### Critical ablation

Disrupt or remove internally generated visual representations while preserving the rest of System E. Expected: most gains disappear. This mirrors Visual Internal Reasoning methodology.

## Mathematical evaluation (belief systems C–E)

Hypotheses \(H_t = \{h_1,\ldots,h_K\}\); predictions \(\hat{o}_{t+1}^{(i)} = g_\theta(h_i)\).

Masked error:

\[
E_i = \left\| M_{t+1} \odot (o_{t+1} - \hat{o}_{t+1}^{(i)}) \right\|^2
\]

Belief update:

\[
p_{t+1}(h_i) = \frac{p_t(h_i) e^{-\beta E_i}}{\sum_j p_t(h_j) e^{-\beta E_j}}
\]

If all \(E_i\) remain high, allow new candidate generation or an explicit “unknown” report.

## Metrics

| Metric | Research question |
| --- | --- |
| Classification accuracy | Does imagination improve recognition? |
| Negative log-likelihood | Does the model assign appropriate probabilities? |
| Calibration error (e.: ECE) | Can the model recognize its own uncertainty? |
| Recovery after occlusion | Can it identify the object once evidence reappears? |
| Hypothesis revision | Can it recover from an incorrect initial belief? |
| Out-of-distribution accuracy | Does it generalize to unfamiliar conditions? |
| Computational cost | Is imagination worth the additional computation? |

### Primary contrasts

1. E vs A (does imagination beat direct perception?)
2. E vs D (do multiple hypotheses beat a single imagination?)
3. E vs C (does learned/neural imagination beat explicit Bayesian matching?)
4. E vs E-ablated (are internal reconstructions doing the work?)
5. Harm analysis: regimes where max-\(p\) accuracy falls while confidence rises for imaginative systems

## Dataset splits

| Split | Approx. share | Notes |
| --- | --- | --- |
| Train | 70% | Phase A + mild Phase B |
| Val | 15% | Tune \(\beta\), \(K\), early stopping |
| Test | 10% | Matched occlusion/noise grid |
| OOD | 5% | Held-out sizes, blur kernels, occluder shapes, or novel motion |

Seeds fixed and recorded for every generated split.

## Sprint 01 day plan (exploratory)

| Day | Deliverable |
| --- | --- |
| 1 | Formalize hypothesis; literature review (this folder) |
| 2 | Synthetic shape generator with controlled occlusion and noise (`environment.py`, `observations.py`) |
| 3 | Non-neural Bayesian hypothesis-matching baseline (`hypotheses.py`, `belief_update.py`) |
| 4 | Direct-perception CNN baseline (System A; models when added) |
| 5 | Basic internal visual hypothesis generator (System D) |
| 6 | Compare single- vs multi-hypothesis inference (D vs E) |
| 7 | Preliminary results, failure cases, document in `results/` |

Treat as an exploratory sprint, not a publishable commitment.

## Analysis checklist

- [ ] Accuracy and NLL vs occlusion × noise grid for A–E
- [ ] Calibration curves / ECE by system
- [ ] Recovery curves after occlusion ends
- [ ] Forced wrong-prior revision experiment
- [ ] Ablation of internal reconstructions
- [ ] Wall-clock / FLOPs per decision
- [ ] Qualitative failure cases (confident wrong imagination)

## Reporting conventions

- Probabilities in conceptual figures are hypothetical until measured.
- Occlusion reported as **fraction of object pixels occluded**, not image-area coverage.
- State compute budget and \(K\) (number of hypotheses) for every imaginative system result.
- Separate “benefit regimes” from “harm regimes” in the writeup; do not average them away.
