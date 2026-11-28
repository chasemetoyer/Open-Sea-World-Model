# Predictive Visual Internal Reasoning (PVIR)

*Learning to perceive through internal imagination and evidence-based hypothesis revision.*

## Overview

This repository investigates whether **internally generated visual hypotheses** improve perception when sensory evidence is incomplete—and when they instead produce confident errors.

It extends Visual Internal Reasoning from “does imagination help **reasoning**?” to “can imagination help a model **discover what it is observing** under occlusion, noise, and missing frames?”

**Core question:** Under what conditions does internally generated visual imagination improve perception, and under what conditions does it cause a model to become confidently wrong?

## The perception cycle

1. Observe reality  
2. Generate internal hypotheses  
3. Predict what each hypothesis implies  
4. Compare predictions with sensory evidence (visible regions only)  
5. Update beliefs or generate new hypotheses  
6. Repeat when new observations arrive  

Imagination proposes explanations; it must not fabricate evidence to confirm them. Scoring uses a visibility mask so occluded pixels do not reward invented content.

## Repository layout

```
Open-Sea-World-Model/
├── README.md
├── research/
│   ├── hypothesis.md
│   ├── literature_review.md
│   └── experimental_protocol.md
├── src/
│   ├── environment.py      # synthetic shapes, occlusion, noise
│   ├── observations.py     # frames, visibility masks, sequences
│   ├── hypotheses.py       # candidate generation & predicted views
│   ├── belief_update.py    # masked error + Bayesian-style updates
│   └── models/             # neural baselines (Systems A–E) — to be filled
├── experiments/
├── tests/
└── results/
```

## Systems (Experiment 01)

| System | Mechanism |
| --- | --- |
| A | Direct CNN perception |
| B | Temporal perception |
| C | Explicit Bayesian hypothesis matching |
| D | Single internal imagination |
| E | Multi-hypothesis imagination (central) |

Stage 1 uses synthetic circles, triangles, squares, and ellipses (~20k images/sequences) with controlled occlusion and noise. Later stages target temporal world models, underwater video, sonar, and multimodal optical–sonar perception.

## Quick start (local)

Requires Python 3.10+, NumPy, and (for later neural baselines) PyTorch. On Apple Silicon (e.g. M4 Pro), CPU/MPS is enough for the synthetic Sprint 01 stack.

```bash
# From repo root — generate a short occluded sequence and run Bayesian updates
uv run --with numpy python -c "
from src.environment import ShapeEnvironment
from src.observations import ObservationStream
from src.hypotheses import HypothesisSet
from src.belief_update import BeliefUpdater

env = ShapeEnvironment(seed=0)
stream = ObservationStream(env)
obs = stream.sample_sequence(n_frames=4, occlusion=0.5, noise=0.2)
updater = BeliefUpdater(beta=1.0)
prior = None
for frame in obs.frames:
    # Templates re-aligned to each frame (pose estimated from the image and its
    # visibility mask, not the ground-truth state); hypothesis order is fixed,
    # so the posterior carries over as the next prior.
    hyps = HypothesisSet.from_observation(frame, env)
    beliefs = updater.step(frame, hyps, prior=prior)
    prior = beliefs.probabilities
print(beliefs.as_dict())
"
```

## Research docs

- [`research/hypothesis.md`](research/hypothesis.md) — formal hypotheses H1–H5 and success criteria  
- [`research/literature_review.md`](research/literature_review.md) — related work and positioning  
- [`research/experimental_protocol.md`](research/experimental_protocol.md) — Experiment 01 protocol and metrics  

## Status

Exploratory Sprint 01: synthetic environment and non-neural Bayesian baseline implemented in `src/`. Neural Systems A/D/E and full experiment runners land next without changing the research questions above.
