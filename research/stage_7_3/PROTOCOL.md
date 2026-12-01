# Stage 7.3 protocol — generative underwater imagination

Drafted while Stage 7.2 was training; frozen (`protocol.json` plus the
protected-file manifest `research/stage_7/protected_sha256_before_stage_7_3.json`)
only after Stage 7.2 is closed and before any Stage 7.3 training or test data.
The runner refuses to run if its settings differ from the frozen file.

## Research question

Can a learned generative system produce multiple plausible complete object
geometries from the same incomplete underwater observation, such that the set
of hypotheses carries useful probabilistic uncertainty rather than one averaged
reconstruction or visually diverse noise?

## Data

Same familiar training (seed 720100, 4,096 episodes) and validation (720200,
512) sets as Stage 7.2, plus the true catalog state (template, velocity,
position) of every frame, used only as a training target for the structured
model. Fresh test seed 730310 (the originally planned 730300 is burned: an early
smoke run evaluated its first 3 scenes, which showed the frozen 7.2 temporal
model's factorized/single-reconstruction results there; all later smoke runs
use dedicated seeds 7997xx). 180 paired scenes (60 per occluder width 0.10,
0.25, 0.40), each rendered with square, triangle, crescent, chevron and the
three exact 7.1 conditions. 180 × 12 = 2,160 sequences, 25,920 frames.

## Generators (each draws K = 32 masks per frame from frames 0..t)

| Generator | What it is | Learned? |
|---|---|---|
| single_reconstruction | Stage 7.2 temporal model, p ≥ 0.5, repeated K times | frozen 7.2 checkpoints |
| factorized | each pixel independently ~ Bernoulli(p) from the same 7.2 model | frozen 7.2 checkpoints |
| cvae | conditional VAE (Gaussian latent z, 16-d); sample = decoder p ≥ 0.5 for one prior draw | new, 3 seeds |
| cvae_shuffled | dependency ablation: CVAE samples with every pixel permuted across the K samples | — |
| structured | learned categorical over 2 familiar templates × 12 velocities × 50 × 50 positions; supplied template renderer | new, 3 seeds |
| structured_shuffled | the same ablation on structured samples | — |
| reference_familiar | PRIVILEGED exact posterior (known renderer/optics/catalog), sampled | no |
| reference_expanded | PRIVILEGED, catalog also contains crescent/chevron | no |

The shuffle ablation keeps every pixel's sample frequency exactly (so all
marginal scores are unchanged) but destroys which pixels occur together.

CVAE training: per-pixel negative ELBO, β rising 0 → 1 over 2 epochs, then 1.
No free bits. Selection: lowest validation per-pixel negative ELBO (β = 1).
Structured training: cross-entropy of the true catalog state; selection: lowest
validation cross-entropy. Both: AdamW, lr 2e-3 cosine, weight decay 1e-4,
batch 16, 15 epochs, gradient clip 1.0. Seeds 73011–73013 (CVAE), 73021–73023
(structured).

## Metrics (per frame; unseen = strip, deep = >5 columns inside the strip)

- Marginal: Brier and balanced Brier of the K-sample frequency; analytic
  marginal Brier where a model has one; ECE of sample frequencies.
- Joint: energy score (β = 1, Euclidean distance on region pixels, normalized
  by √(region size), unbiased K(K−1) pairwise term) — a proper multivariate score.
- Nearest-hypothesis error: smallest Hamming error of any sample in the region.
- Coverage: best-of-K IoU ≥ 0.9 (tolerance) and exact match in the region.
- Diversity: mean pairwise Hamming distance, in the unseen and visible regions
  separately (useful diversity belongs in the unseen region).
- Valid sample rate: one non-empty 4-connected component whose bounding box
  fits in 15 × 15 (simulator constraints, not familiar-shape constraints).
- Probability of the exact true mask: factorized exact; structured and
  references exact (zero outside their support → zero-support rate);
  CVAE: IWAE lower bound (32 importance samples) under its Bernoulli decoder,
  which is a different object from its thresholded sampler (labelled).

Analysis frames: frames with object pixels in the strip (deep metrics: in the
deep region) — elsewhere the hidden region is empty and every sensible
generator scores ~0. All-frame versions of energy score, marginal Brier and
validity are also reported. Aggregation and bootstrap as in Stage 7.2 (scenes
are the unit; seeds averaged per scene; 2,000 resamples, seed 730900).

## Hypotheses

- **H1 (joint beats independent)**: on familiar shapes the CVAE has higher
  coverage, better energy score, higher validity and lower nearest error than
  factorized sampling of a comparable marginal.
- **H2 (the joint structure is what helps)**: shuffling CVAE samples leaves
  marginal Brier exactly unchanged (built-in check) but lowers coverage and
  validity and worsens the energy score. Same for the structured model.
- **H3 (diversity is useful, not decoration)**: the CVAE's energy score beats
  the zero-diversity single reconstruction (also in the deep region), and its
  diversity is larger in the unseen region than in the visible region.
- **H4 (structure vs flexibility)**: on familiar shapes the structured
  catalog model has validity 1 by construction and is compared with the CVAE
  on coverage and energy score; on held-out shapes its support is zero
  (descriptive; the main unfamiliar analysis is Stage 7.6).
- **H5**: gaps between learned generators and the privileged reference.

Unsupported if the paired 95 % interval includes 0 or has the wrong sign. All
18 prespecified contrasts are reported.

## Visualization

Scenes 0 and 1, square and crescent, `high` turbidity, the frame with the most
hidden object pixels (rule fixed in advance): evidence, validity, truth, and 8
samples plus the sample mean for each generator (first seed).

## Caveats stated in advance

- "Sample = decoder mode for one z" makes CVAE samples look clean; validity is
  measured, not assumed. The IWAE bound is for the Bernoulli decoder.
- The structured model's renderer and catalog are supplied; only its
  distribution is learned. It cannot represent unfamiliar shapes.
- Energy score is known to be weakly sensitive to dependence; coverage,
  nearest error and validity carry most of the joint-structure evidence.
- Two familiar shapes are a narrow distribution.
