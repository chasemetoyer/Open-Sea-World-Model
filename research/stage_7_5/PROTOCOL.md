# Stage 7.5 protocol — evidence-driven belief revision

Frozen as `protocol.json` before any Stage 7.3, 7.4 or 7.5 test result
existed. No network is trained. The single evaluation runs after Stage 7.3 is
closed (it needs the final 7.3 structured checkpoints).

## Research question

Can an underwater perception system revise its imagined reality when new
evidence contradicts it — and when it fails, is that because it cannot
generate the correct hypothesis, cannot accept it, cannot retain it, or gives
it too little probability?

## Hypotheses space, agents and evidence

- Beliefs are distributions over the 60,000 familiar trajectory hypotheses
  (square/triangle × 2,500 start positions × 12 cardinal velocities), each a
  complete imagined moving object (supplied 7.1 transition).
- Three agents, each pairing a Stage 7.2 frame-only network (seeds 72011–3:
  evidence) with a Stage 7.3 structured network (seeds 73021–3: amortized
  proposal of new hypotheses from frames 0..t).
- Learned likelihood: β × Σ over visible pixels inside the hypothesis mask of
  [logit q − logit 0.05], q = frame-only output. Hidden pixels contribute
  nothing, so imagination can never be confirmed by invented evidence.
- β is chosen per agent on 256 validation episodes by a fixed rule: the
  smallest β on the grid {1e-4 … 1} whose mean exact log p(true trajectory)
  is within 0.05 nats of the grid maximum (a validation-only probe showed the
  posterior saturates near β ≈ 0.01).

## Scenarios (test seed 750300, 96 scenes × 2 familiar shapes × 3 conditions)

| Scenario | Manipulation |
|---|---|
| standard | unmodified sensor packets |
| blackout | frames 3–5 fully invalid: temporary loss of visibility, reappearance at frame 6 |
| conflict | frames 4–5 replaced by the same scene rendered with the *other* familiar shape (conflicting evidence that would confirm a wrong belief) |

Ambiguity comes from the high-turbidity condition and the wide occluders.
Prior about identity: P(true shape) = 0.95 (correct), 0.5 (neutral),
0.25 (incorrect), 0.05 (strongly incorrect); uniform within shape.

## Inference methods (matched logical budget)

N = 128 particles. Every particle method draws N proposals and makes 2N
full-history target evaluations per frame (persistent/resample discard their
proposals, as in Stage 6.5). Proposal = 0.9 × amortized + 0.1 × uniform.

fresh (importance sampling from the proposal each frame), persistent
(imagined from the prior at frame 0, reweighted only), resample (+ resampling
at ESS < N/2), regenerative (+ one independent Metropolis–Hastings move per
particle per frame), exact (enumeration under the same likelihood and prior),
reference (PRIVILEGED enumeration under the simulator likelihood, same prior).

## Measures

Per frame: P(true identity), P(true trajectory), whether a near-true
hypothesis (same shape and velocity, position within 1 px) is present, ever
generated, ever proposed; ESS; unique hypotheses; occupancy Brier;
placement-level total variation from the exact posterior. Per episode:
recovery (final P(true identity) > 0.5), revision frame (first frame from
which it stays > 0.5), retention, the minimum during conflict frames, and the
value at the end of the blackout. Failure modes for final P(true identity)
≤ 0.5: evidence/model (exact also fails) → cannot generate → cannot accept
(regenerative only) → cannot retain → insufficient probability.

## Hypotheses (9 prespecified contrasts)

- **H1** regeneration recovers from strongly incorrect beliefs better than
  persistent, resample-only and fresh inference.
- **H2** at a neutral prior, regenerative inference has lower occupancy Brier
  than fresh, and its gap to exact inference is reported.
- **H3** through a blackout, regeneration keeps the truth better than resampling alone.
- **H4** under conflicting evidence, regeneration ends closer to the truth than
  resampling alone; its dip during conflict is compared with exact Bayes.
- **H5** learned-likelihood exact inference vs the privileged reference.

Smoke runs use seed 799750 only. Caveat stated in advance: the hypothesis
space contains only familiar shapes and cardinal motion; unfamiliar objects
are Stage 7.6.
