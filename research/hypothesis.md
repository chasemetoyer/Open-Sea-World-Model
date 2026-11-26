# Research Hypothesis — Predictive Visual Internal Reasoning (PVIR)

## Core research question

> Under what conditions does internally generated visual imagination improve perception, and under what conditions does it cause a model to become confidently wrong?

This project extends Visual Internal Reasoning (VIR) from *reasoning with internal visual representations* to *perceiving under incomplete sensory evidence* by maintaining, scoring, and revising competing internal visual hypotheses.

## Distinction from prior VIR work

| Line of work | Question |
| --- | --- |
| Visual Internal Reasoning | Do internally generated visual representations help a model **reason**? |
| Predictive Visual Internal Reasoning (this work) | Can those representations help a model **discover what it is observing** when reality provides incomplete information? |

These are related but distinct. VIR asks whether imagination aids inference over complete or structured inputs. PVIR asks whether imagination aids **identification and tracking** when observations are occluded, noisy, or temporally incomplete—and when imagination can also produce overconfident errors.

## Primary hypothesis (H1)

**Multi-hypothesis visual imagination improves recognition under partial observability relative to direct perception and single-hypothesis imagination, when hypotheses are scored only on visible evidence and beliefs are revised with new observations.**

Formally: for observation sequences with controlled occlusion and noise, System E (multi-hypothesis imagination) should outperform Systems A–D on classification accuracy and recovery-after-occlusion, while remaining better calibrated than a single-hypothesis imaginer that can latch onto an incorrect explanation.

## Supporting hypotheses

### H2 — Evidence-masked scoring is necessary

Scoring predicted observations only on visible pixels (\(M_t \odot (o_t - \hat{o}_t)\)) improves belief quality relative to unmasked reconstruction error. Without the mask, models are incentivized to invent content in occluded regions and treat that invention as confirmatory evidence.

### H3 — Imagination can harm perception

Under high noise, adversarial occlusion patterns, or poor hypothesis proposals, internal imagination can increase **confident error** (high posterior on the wrong class). The interesting scientific outcome is not only when imagination helps, but when it systematically misleads.

### H4 — Revision beats commitment

Systems that can discard low-likelihood hypotheses and propose new candidates after sustained high residual error will recover from incorrect initial beliefs faster than systems that only reweight a fixed set.

### H5 — Ablating internal imagery removes the gain

Disrupting or removing internally generated visual reconstructions while preserving the rest of the architecture should eliminate most of the gains of System E. This is the methodological continuity with the original VIR ablation strategy.

## What we are *not* claiming

- We are not claiming that imagination fabricates missing evidence that should be treated as observation.
- We are not starting with fish, sonar, or large multimodal foundation models; Stage 1 uses synthetic shapes with known ground truth.
- We are not promising a publishable result from the first exploratory sprint; the architecture, novelty, and effectiveness remain to be validated.

## Mathematical sketch

Given incomplete observation \(o_t\), the model maintains competing hypotheses

\[
H_t = \{h_1, h_2, \ldots, h_K\}.
\]

Each hypothesis yields a predicted visual representation

\[
\hat{o}_{t+1}^{(i)} = g_\theta(h_i).
\]

Discrepancy against the next real observation, masked to visible regions:

\[
E_i = \left\| M_{t+1} \odot \bigl(o_{t+1} - \hat{o}_{t+1}^{(i)}\bigr) \right\|^2.
\]

Belief update (simplified Bayesian-style under isotropic observation noise):

\[
p_{t+1}(h_i) = \frac{p_t(h_i)\, e^{-\beta E_i}}{\sum_j p_t(h_j)\, e^{-\beta E_j}}.
\]

If all hypotheses explain the evidence poorly, the system may generate new candidates or report that it does not know.

## Success criteria (exploratory)

1. **Benefit condition**: At moderate occlusion (e.g. 25–50% object-pixel coverage) and moderate noise, System E beats direct CNN perception on accuracy and negative log-likelihood.
2. **Harm condition**: Identify regimes where imagination increases confident wrong predictions relative to an uncertainty-aware baseline.
3. **Ablation**: Removing internal visual reconstructions collapses performance toward the non-imaginative baselines.
4. **Revision**: After an intentionally wrong prior, multi-hypothesis belief update recovers identity when visible evidence returns.

## Long-term staging (out of scope for Sprint 01)

| Stage | Focus |
| --- | --- |
| 1 | Static synthetic perception (this sprint) |
| 2 | Temporal world modeling (motion, hidden trajectories) |
| 3 | Real underwater video (e.g. Multiple Fish Tracking Dataset) |
| 4 | Sonar perception (e.g. Caltech Fish Counting) |
| 5 | Multimodal underwater world model (e.g. SOVIS) |

The first question remains: when does imagination improve perception of reality, and when does it make a model confidently wrong?
