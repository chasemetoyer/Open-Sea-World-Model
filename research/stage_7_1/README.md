# Revised Stage 7.1 — controlled underwater optical environment

This begins the revised Stage 7: open-world imagination in simplified underwater
environments. Stage 7.1 supplies the reproducible environment and validation
infrastructure. It does not implement novelty detection, hypothesis expansion,
recognition, or learned imagination. No new models are trained or evaluated here.
No sonar is used. Stage 6 checkpoints, results, and source are preserved.

## Scope and controls

Each 12-frame episode contains one 15×15 shape moving in a 64×64 image. Motion
is supplied constant cardinal velocity (2 pixels/frame), reflected at boundaries.
Familiar square/triangle masks preserve Stage 6's 5×5 templates by 3× scaling.
The held-out test split uses crescent/chevron, absent from train and validation.
Ring/cross were already examined in Stage 6.7 and are not fresh holdouts.
Shapes are balanced by episode index; split seeds and random streams are fixed.
`train` is a data partition name, not evidence of model training.

The default run generates 16 episodes per split: train, validation, familiar_test,
heldout_test. Each episode is rendered in three conditions:

| Condition | Turbidity | Scattering scale | Noise SD | Occlusion |
|---|---:|---:|---:|---|
| clean | 0 | 0 | 0 | matched moving strip |
| low | 0.35 | 1.2 | 0.025 | same strip |
| high | 1.2 | 1.2 | 0.025 | same strip |

All three share the exact clean trajectory, RGB appearance, depth, occlusion,
and underlying Gaussian noise draws. Clean control removes water and noise,
but retains occlusion. Fully unoccluded clean RGB is evaluator-only ground truth.
The strip width is `round(0.18×64)=12` pixels, so 81.25% of image pixels are valid;
object visibility varies with the trajectory. Black fill is not negative evidence.
The supplied mask is a simplification: an agent need not infer the occluder mask.

The optical toy computes `T = exp(-turbidity × depth × attenuation_rgb)`,
then `I = blur(clean_rgb × T + water_rgb × (1-T)) + noise`, clipped to [0,1].
RGB attenuation is (0.30, 0.14, 0.08), water color is (0.025, 0.16, 0.23), and
blur sigma is scattering scale × turbidity. Background depth is 8; object depth
is fixed per episode and sampled uniformly from [2,6). All quantities are unitless.
Occlusion is applied as a validity mask after optical rendering. The global
Gaussian blur is only a scattering proxy and can spread light across invalid
regions; this is not a physical foreground occluder or volumetric renderer.
Noise SD is independently controlled and does not scale with turbidity.

There is no calibrated camera, wavelength integration, real water coefficient,
3D geometry, fluid dynamics, fauna, or real underwater data. Increasing turbidity
monotonically lowers transmission; a universal monotonic RGB-error claim is not
made because water color, blur, clipping, and random noise also affect image error.

## Interfaces and leakage boundary

`src/underwater_environment.py` is independent of all Stage 6 implementation.
`generate_latent(split, episode_index, scene)` returns evaluator state;
`render_sensor(latent, optical_config)` returns a `SensorPacket` containing only:

- `frames`: float32 RGB `[time,height,width,3]` in [0,1], invalid pixels zeroed;
- `masks`: boolean `[time,height,width]` validity, independent of water settings;
- `times`: integer frame times, unit step.

`packet.prefix(k)` copies only the first k observations for future causal agents.
Evaluator labels, object shape, positions, velocities, depth, occupancy and
unoccluded RGB live in a separate `LatentEpisode` and separate `evaluator_only/`
archives. Sensor archives have exactly `frames`, `masks`, `times`. Future agents
must read sensor files only; any supervised target access must be limited to
explicitly authorized familiar training data. Do not fit models, thresholds or
architecture choices using heldout_test labels or images. These two held-out
families remain excluded from fitting; since simulator QA visualizes them, a
future confirmatory audit must freeze additional unseen families before use.

Stage 6 `DynamicEpisode` had binary `[T,9,9]` worlds/observations, a -1 missing
sentinel, sparse masks and bit-flip noise. Its structured model flattens inputs
to `[batch,T,81]` and assumes the familiar supplied renderer and transition bank.
Continuous RGB pixels cannot be passed into that likelihood or checkpoint
without a separately designed, validated observation model. This stage supplies
no RGB-to-binary threshold adapter and makes no Stage 6 performance comparison.

## Reproduce and verify

Use the existing `.venv` from the repository root (Python 3.12; NumPy, Pillow,
Matplotlib). The actual versions and source SHA256 hashes are saved in each run.

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python experiments/stage_7_1.py \
  --output results/stage_7_1/reproduction
.venv/bin/python experiments/stage_7_1.py \
  --verify results/stage_7_1/reproduction
```

The output must be an unused child of `results/stage_7_1`. A collision fails
before writing; no checkpoint is loaded or changed. Each run hashes all
pre-existing repository experiment/data/source/test/research/result/checkpoint
files and verifies they are unchanged. `--preserve-manifest <path>` additionally
verifies an earlier snapshot, used for the implementation-time baseline.
Array replay is exact with the recorded environment; cross-version/platform
floating-point or image-encoding equivalence is not guaranteed.

The reviewed execution is `results/stage_7_1/20261128_optical_v2`. The initial
`20261128_optical_v1` is retained: array replay passed, but visual QA caught a
shared-axis limit clipping its summary chart. The v2 change sets a common axis
limit across both plots and changes no simulation settings or metrics.
`initial_plot_runner.py.txt` retains the initial runner matching v1's source
hash. Live-source verification intentionally requires the matching runner
version; the final v2 run verifies with the current source.

Outputs include `protocol.json`, separated compressed sensor/truth archives,
raw episode metrics, descriptive summary, `validation.json`, `REPORT.md`, file
hashes, an animated GIF, static overview, and a diagnostic plot. Demo selection
is fixed to the first two familiar and held-out test episodes, all frames.
Verification reconstructs every saved array, raw metric row and summary from
the fixed seeds; it also verifies artifact, source and preservation hashes.

Visible RGB MSE is corruption relative to clean appearance, not predictive
accuracy or a perceptual-quality metric. Object-only visible RGB MSE is also
reported so the background cannot hide foreground damage. Empty evidence has
an undefined score (`null` in JSON), not zero. No confidence intervals or
generalization conclusions are inferred from this simulator smoke dataset.

## Stage boundary

Acceptance criteria: reproducible sequences, balanced and separated shape
families, matched latent scenes and occlusion across optical conditions, exact
clean controls, valid sensor ranges, conserved object geometry under reflection,
separate truth and sensory interfaces, replayable artifacts and unchanged Stage 6.
The unit tests separately exercise attenuation, spatial blur and noise statistics,
as well as no/full occlusion, masked scoring and causal prefix behavior.

The next research stage can design unfamiliar-structure detection and broader
hypothesis support using this environment. That requires a new protocol and
newly frozen confirmatory shapes. Environment validation alone does not resolve
the representational limitation found in Stage 6.7.
