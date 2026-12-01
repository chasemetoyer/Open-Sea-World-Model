# Stage 7.2 protocol — underwater optical perception

Written before any Stage 7.2 model was trained or any Stage 7.2 test episode
was generated. The machine-readable version is `protocol.json` in this folder.
The runner refuses to run if its settings differ from that frozen file.

## Research question

Can a learned perception system reconstruct the latent geometry (pixel
occupancy) of an object from incomplete and degraded underwater optical
observations? Where does it succeed, and is any apparent success more than
predicting the dominant background class?

## Data (Stage 7.1 simulator, new seeds)

`src/underwater_benchmark.py` picks scene parameters and renders them with the
unchanged Stage 7.1 functions (`shape_mask`, `transition`, `render_sensor`).
A unit test shows that, given 7.1's parameters, it reproduces 7.1
`generate_latent` + `render_sensor` bit-for-bit.

Familiar distribution (train and validation):

| Factor | Distribution |
|---|---|
| shape | square / triangle, alternating by index (balanced) |
| size | 15 × 15 in a 64 × 64 image, 12 frames |
| position | uniform over all in-image positions |
| velocity | one of 12: 4 cardinal directions × speeds 1, 2, 3; reflect at walls |
| color | each RGB channel uniform in [0.30, 0.95] |
| depth | uniform in [2, 6) |
| occluder | 7.1 vertical missing-data strip, width fraction uniform in [0.05, 0.45] (3–29 px), random start, moves 1 column/frame |
| turbidity | uniform in [0, 1.5] |
| scattering scale | uniform in [0.8, 1.6] (blur σ = scale × turbidity) |
| attenuation | 7.1 RGB coefficients × uniform scale in [0.75, 1.25] |
| noise SD | uniform in [0, 0.05] |

Sizes: train 4,096 episodes (seed 720100), validation 512 episodes (seed
720200). Random streams: `SeedSequence([seed, index, k])` with k = 0 scene,
1 occluder, 2 sensor noise, 3 optics.

Test (seed 720300): 240 paired scenes. Each scene draws position, velocity,
color, depth, occluder start and noise once, and renders that same draw with
all four shapes (square, triangle, crescent, chevron) and all three exact 7.1
optical conditions (`clean`, `low`, `high`). Occluder width fraction is fixed
per scene: 0.10, 0.25, 0.40 (6, 16, 26 px) by scene index modulo 3. So
familiar and unfamiliar objects have identical nuisance distributions by
construction, and comparisons are paired by scene. 240 × 4 × 3 = 2,880
sequences, 34,560 frames.

Reserved for Stage 7.6 and never used in Stage 7.2 training or validation:
crescent/chevron (already visualized in 7.1 QA, so exploratory), sizes 10 and
20, diagonal velocities, and a frozen procedural polygon family generated from
seed 760900 (only its SHA-256 hashes are recorded here; it is not rendered or
visualized before Stage 7.6).

## Predictors

What each predictor may use: the sensor packet (RGB frames with invalid pixels
zeroed, validity masks). Nothing else, unless marked privileged.

1. **All-empty**: p = 0 everywhere (log loss uses p clipped to 1e-6).
2. **Coordinate prior**: per-pixel mean occupancy over all training frames.
3. **Optical intensity**: per frame, background = per-channel median of valid
   pixels; contrast = largest absolute channel deviation; p = sigmoid(w ·
   contrast + c) with (w, c) fitted by logistic regression on training visible
   pixels. Occluded pixels are filled with the coordinate prior.
4. **Learned frame-only**: `PerceptionNet` (encoder → ConvGRU at 8×8 →
   decoder with skip connections), input = RGB + validity mask. Its recurrent
   state is reset to zero at every frame, so it sees one frame.
5. **Learned temporal**: the identical network and parameter count, but the
   recurrent state is carried forward, so frame t sees frames 0..t (causal).
6. **Simulator-informed Bayesian reference (privileged)**: exact posterior by
   enumeration over shape template × initial position × velocity (12 cardinal
   velocities), uniform prior. It knows the renderer, blur σ, noise SD
   (floored at 0.01), background radiance, the shape catalog and the motion
   family. The object radiance is not known; it is integrated out in closed
   form with a Gaussian prior per channel (mean/SD from the generating
   distribution). Pixel clipping at 0 and 1 is ignored (approximation).
   Variants: frame-only and temporal; familiar catalog (square, triangle) and
   expanded catalog (+ crescent, chevron; privileged knowledge of held-out
   templates, a diagnostic only).

Learned training (both nets identical): per-pixel BCE on the occupancy of
every frame, no class reweighting (so probabilities stay calibratable),
AdamW, learning rate 2e-3 with cosine decay, weight decay 1e-4, batch 16
sequences, 15 epochs, gradient clip 1.0, three training seeds each (72011,
72012, 72013). Checkpoint = epoch with the lowest validation unseen-region
Brier (pixel-weighted over all validation unseen pixels). No test data is used
for any choice.

## Metrics

Per frame, "unseen" = pixels where the validity mask is false (the strip);
"visible" = the rest. Truth = latent occupancy (evaluator only).

"Deep unseen" (added after the smoke run, before freezing and before any
real training or test evaluation): unseen pixels more than 5 columns from
every valid column. Reason: the 7.1 blur is applied before the validity mask,
so a hidden object near the strip edge leaks light into visible pixels. The
smoke run showed the privileged reference reconstructing hidden pixels better
at high turbidity than in clean water for exactly this reason. 5 pixels is the
blur kernel radius of the `high` condition (⌈3 × 1.2 × 1.2⌉), so no light from
a deep pixel reaches any valid pixel in any test condition (unit-tested:
visible pixels are bit-identical with and without an object hidden there).
Deep pixels exist only for the 16- and 26-pixel strips. Deep-region scores
measure pure imagination; whole-strip scores mix imagination with weak
leaked evidence.

- Brier score (unseen, visible), log loss.
- Balanced Brier: ½ [mean over object pixels of (1−p)² + mean over background
  pixels of p²] within the region. Defined only when the region has both.
- Thresholded at p ≥ 0.5: IoU, Dice, foreground precision and recall, within
  the region. Defined only on frames where the region contains object pixels
  (precision also needs ≥1 predicted object pixel). Full-image IoU too.
- Calibration: reliability diagram and ECE (15 equal-width bins) on unseen
  pixels.
- Familiar-completion diagnostic: for each frame, the best square/triangle
  placement that agrees with the true visible occupancy. Report how well the
  predicted unseen occupancy matches this familiar completion versus the truth.
- Undefined values are stored as NaN (JSON null), never 0.

Aggregation: frames → sequence mean (defined frames only) → family mean over
its two shapes per scene → learned seeds averaged per scene. Scenes are the
bootstrap unit: 2,000 paired resamples, seed 720900, 95 % percentile
intervals. Per-seed means and SDs are also reported. Breakdowns: optical
condition, occluder width, frame index (number of observations), family.

## Hypotheses (falsifiable)

- **H1** Temporal beats frame-only on familiar unseen-region Brier and
  balanced Brier (pooled over conditions). Unsupported if the paired 95 %
  interval of temporal − frame-only includes 0 or is positive.
- **H2** Not background dominance: both learned models beat all-empty and the
  coordinate prior on unseen balanced Brier and have non-trivial unseen
  foreground recall. Unsupported if a learned model's balanced Brier interval
  versus the coordinate prior includes 0.
- **H3** Degradation hurts: for the temporal model, familiar unseen balanced
  Brier is worse at high turbidity than clean; also worse at wider occluders.
- **H4** Learned completion is familiar-shape dependent: temporal unseen
  balanced Brier is worse on held-out shapes than on familiar shapes in the
  same scenes (paired), and on held-out shapes its unseen prediction agrees
  more with the familiar completion than familiar truth would suggest.
- **H5** (descriptive) Gap between the temporal model and the privileged
  temporal reference on familiar data.

H1, H2 and H4 are also tested on the deep-unseen region (contrasts
`H1_deep_balanced`, `H2_temporal_vs_prior_deep`, `H4_family_temporal_deep`).
The full list of 18 contrasts is in `protocol.json`. Predictor contrasts are
reported per condition and pooled; the turbidity contrast is paired within
scene; the occluder-width contrast compares different scenes (two-sample
bootstrap).

Selection caveat: unseen balanced Brier, IoU and recall are only defined on
frames where object pixels are inside the strip. With a narrow strip only
some scenes have such frames, so width comparisons use different scene
subsets. Defined-scene counts are reported with every mean.

All prespecified contrasts are reported whether or not they support the
hypotheses. A null or negative result does not block completion.

## Visualizations (deterministic)

Test scenes 0 and 1, shapes square and crescent, condition `high`, frames 0,
3, 6, 9, 11. Rows: clean truth (evaluator only), degraded evidence, validity
mask, predicted occupancy, predictive uncertainty √(p(1−p)), error p − truth,
for the frame-only and temporal models (seed 72011). Fixed in advance, never
chosen by appearance.

## Known caveats (stated in advance)

- The scattering blur is applied before masking, so pixels next to the strip
  carry some light from hidden object pixels. At high turbidity, part of the
  "unseen" edge is weakly observed, not purely imagined.
- The validity mask is supplied by the simulator.
- Two familiar shapes is a narrow training distribution; "learned shape prior"
  here means little more than two templates.
- MPS training is not bit-reproducible; checkpoints are saved and evaluation
  from saved checkpoints is checked.
