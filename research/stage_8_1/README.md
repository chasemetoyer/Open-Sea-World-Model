# Stage 8.1 — Acoustic environment: a 2D forward-looking sonar on the Stage 7 world

**Status: implemented, executed once, verified.**
- **Implemented:** the environment, with 33 unit tests.
- **Executed:** the frozen validation run, `results/stage_8_1/20261130_acoustic_v1`.
- **Verified:** `verify.log`. The verify regenerated every check, every digest of 6,048 sonar and 2,016 optical
  sequences, and the example arrays bit for bit. The 1,819 protected files are unchanged. Every Stage 7 `--verify`
  still passes (`final_checks.log`).

This is an environment stage. It tests no scientific hypothesis, so nothing here is "scientifically supported" or
contradicted. The statistics under "Descriptive results" describe the environment and are not tests.

**Verdict: environment validated.** All seven frozen acceptance criteria pass on every ping of the validation run:
48 fresh-seed scenes × 7 families × 2 shapes × 12 frames × 3 sonar poses × 3 acoustic conditions. That is 24,192
pings per acoustic condition, and 72,576 sonar images in all.

## What was built

A simulated forward-looking sonar observes the **same latent episodes** as the corrected Stage 7.1-v2 camera, through
its own mechanism. Code: `src/underwater_sonar.py` for the simulator, and `src/underwater_multimodal.py` for scenes
and seeds. Its specification is in `PROTOCOL.md`, and its literature basis in `LITERATURE.md`.

- **It is a physically motivated approximation, not a calibrated acoustic simulator.** Nothing in it was measured on
  a real sonar: not the beam pattern, source level, receiver sensitivity, target strength, seafloor backscatter, nor
  gain law. Levels are relative. `LITERATURE.md` section 7 lists what calibration would require.
- **Geometry.** The user chose tall opaque objects.
  - The scene is a 6.4 m seafloor patch at 0.1 m per pixel, seen from 8 m above by the camera.
  - Objects are upright prisms at least 2 m tall.
  - The sonar sits at a nominal 0.5 m altitude, with the top edge of its beam horizontal. So every object blocks
    the beam completely, and its shadow runs to the end of the 2–10 m range window.
  - The camera's strip is a camera-side occluder, so it is never ensonified, and the sonar sees under it.
- **What the sonar reads.** Only `latent.occupancy`, plus the scene identity, which seeds its own random streams.
  It never reads depth, colour, the strip, states or labels.
- **Hidden geometry cannot leak, by construction.** The image depends on the scene only through the exact first-hit
  range of each of 1,024 fine rays. Incidence angles come from the visible hit points themselves.
- **Image formation:**
  - **Echoes.** Lambert backscatter plus a specular lobe for walls, and Lambert's law for the seafloor, with two-way
    spreading and absorption.
  - **Speckle.** Coherent complex-Gaussian speckle, static for the static seafloor.
  - **Resolution.** A Hann-shaded 1° beam pattern and a Gaussian pulse giving 7.5 cm range resolution, across
    256 beams × 160 range bins over a 120° fan.
  - **Per condition.** Receiver noise, false returns (sidelobes and random clutter), and extra attenuation.
  - **Output.** A 30 log r + 2αr gain, then a fixed 60 dB display range.
- **Outputs.** The public `SonarPacket` holds the images and their axes, with no shadow or validity mask. The
  evaluator-only `AcousticTruth` holds:
  - first hits
  - polar categories: seafloor, object surface, shadow, mixed
  - observed object pixels on the camera grid
  - lit and shadowed fractions per camera pixel
- **Conditions are controlled independently.** Optical: clean, low and high turbidity. Acoustic: clean (noise-free),
  standard, and degraded.

## How it was validated

The order of work:
1. Literature review.
2. Implementation, with 33 unit tests: one group per requirement, plus positive controls and seed scans.
3. Smoke runs on the smoke seed only.
4. An independent code review. It found one blocking bug, which was fixed; see `PROTOCOL.md`, "Review".
5. The protocol frozen at 13:12:38, with the analysis code pinned.
6. A protected snapshot of 1,819 files: every earlier file, all Stage 7 documents included.
7. One run on `VALIDATION_SEED_8_1`, 19 min on the laptop CPU.
8. `--verify`, which regenerates every check, digest and example bit for bit.

## Results: acceptance criteria (frozen, applied mechanically)

| | Criterion | Result |
|---|---|---|
| **E** | Exact invariances | Pass. Optical packets equal a fresh `render_sensor_v2`, and latents are unchanged (every sequence). First-hit profiles are identical when the object is hollowed or its shadow filled (every ping). Full packets are bit-identical for the hollowed, shadow-filled and disallowed-field variants, and a repeat render is bit-identical (504 sequences). |
| **G** | Geometry | Pass. The slab method and an independent grid traversal agree on every ray of every ping, with a largest range difference of 0.0 m. |
| **S** | Shadows | Pass on every ping. The exact-zero check applied wherever a ping had cells wholly behind the hits: 22,965 of 24,192 pings, and vacuous in the rest. In all of them those cells are exactly 0, and every cell wholly on lit seafloor is positive. Shadow edges are within one ray of the extreme corner bearings in all 24,192 pings. |
| **R** | Range | Pass. 477,751 of 477,751 beams on well-defined surfaces peak within ±1 range bin (5 cm) of the true range. |
| **A** | Image centring (A1) and alignment (A2) | Pass in every family. A1: the object image is centred on the true hits with median error 0.8 mm and 99th percentile ≤ 3.2 mm, against a 10 mm limit, in 100% of in-fan pings. A2: the brightest scan-converted object pixel lies within 1 px of an observed object pixel in 100% of pings. |
| **D** | Degradation | Pass. **By condition:** object-versus-seafloor AUROC runs clean ≥ standard > degraded in all 21 family × pose cells. The margins are small because separability stays high everywhere: the smallest standard − degraded gap is 0.00045 (geometry, south). **By range:** pure-seafloor versus pure-shadow AUROC falls from near to far in every pose: standard 0.991 to 0.965, degraded about 0.968 to 0.66. |
| **C** | Coverage | Pass. Every one of the 24,084 pings with the whole object in the fan and window has a return and a shadow. The south and west poses cover the whole camera tile, so their objects are always in view. From the oblique northeast pose, 98.7% of pings have the whole object in view; in the rest, part of it lies in the blind zone or beyond 10 m. |

## Descriptive results (not hypotheses)

**What each sensor observes of an object, per ping.** South pose, pooled over the 48 scenes; the full tables for all
poses are in `summary.json`.

| Family | Outline pixels observed by sonar | Object pixels hidden by the strip | Of those, observed by sonar | Object pixels seen by neither |
|---|---:|---:|---:|---:|
| familiar | 40% | 21% | 11% | 19% |
| polygons | 46% | 21% | 18% | 17% |
| scale 10 | 45% | 21% | 18% | 17% |
| scale 20 | 36% | 22% | 7% | 20% |
| geometry (crescent, chevron) | 35% | 22% | 20% | 17% |
| motion | 39% | 21% | 11% | 19% |
| combined | 35% | 21% | 19% | 17% |
| **pooled, south** | **39%** | **21%** | **11.5%** | **19%** |
| pooled, west | 41% | 21% | 12% | 19% |
| pooled, northeast | 46% | 21% | 14% | 18% |

What the table shows:
- **The sonar sees only the outline that faces it**, never an object's interior or its far side. It observes about
  two in five outline pixels per ping.
- **The obliquely placed northeast sonar sees the most:** two faces at once.
- **It supplies what the camera misses where the strip crosses an outline.** It observes 7–20% of the object pixels
  the strip hides, more for thin shapes (crescents, chevrons, small objects) because they have more outline per
  unit of area.
- **About a fifth of each object is unobserved by both sensors in any single frame.** This is the "neither" category
  that Stages 8.4 and 8.5 must handle with memory or priors.

**Distance-dependent degradation** (`validation.png`, left panel):
- After the gain, object returns stay flat with range.
- The seafloor fades with range, following Lambert's grazing law.
- The receiver-noise floor, read in pure shadow, rises with range:
  - clean: 0
  - standard: just visible at the far end
  - degraded: it meets the seafloor near 10 m, so far shadows disappear

**False returns.** Active candidates per ping were 0 in clean, 0.85 in standard and 2.63 in degraded. The nominal
values are 1 and 3, counted before the shadow cut; about 90% of candidates lie in front of the first hit.

## Example visualizations

All are in `results/stage_8_1/20261130_acoustic_v1/`.
- `overview.png`: one ping in full:
  - the latent scene, with the observed outline, the acoustic shadow, the fan and the camera tile
  - the optical v2 frame
  - the polar sonar images in the three acoustic conditions
  - the evaluator-only polar categories
  - the scan-converted sonar on the camera grid, with range arcs and bearing rays and the true outline
  - a cross-modal map of object pixels: seen optically only, acoustically only, by both, or by neither
- `families.png`: the seven families, as optical, polar sonar and scan-converted images.
- `conditions.png`: one latent scene in the three optical and three acoustic conditions. At high turbidity a
  crescent nearly disappears optically, while its outline stays clear acoustically.
- `poses.png`: the three poses. Each shadow is cast directly away from its sonar.
- `validation.png`: three panels:
  - display level against range, for object, seafloor and noise floor
  - 1 − AUROC by condition and family
  - the alignment errors
- `sequence.gif`: 12 frames, optical next to sonar.

## Limitations

- **Not a calibrated simulator.** Levels and parameters are illustrative, within published device ranges
  (`LITERATURE.md`). The review found no verified seafloor backscatter data at 0.7–1.2 MHz.
- **A 2D approximation.** Elevation is collapsed. The following are not modelled:
  - the vertical beam pattern, layover and near-range dimming
  - slant range
  - multipath, crosstalk, Doppler and refraction
  - off-axis beam broadening
  - motion during a ping
- **Tall opaque objects only,** with no finite height-dependent shadows; this was the user's choice. Under this
  premise an object's far side is never observable acoustically, from one pose.
- **The latent geometry is pixelated** (10 cm). Outlines are staircases, and the incidence fit smooths them over
  about ±10 cm.
- **Static sonar, one ping per frame,** with the poses fixed per episode.
- **Coarsened range bins.** At 5 cm they are much coarser than real devices (2.5–13 mm), to match the world's
  resolution.
- **The acceptance criteria validate the implementation against its own physical model.** They do not show that
  the model resembles any particular real sonar.
- **Criterion D's condition-ordering margins are small** (≥ 0.00045 AUROC), because object-versus-seafloor
  separability stays near 1 in every condition. The degradation shows much more clearly in the shadow contrast at
  range.

## Disclosures

1. **Before the freeze, on unit-test and smoke seeds only,** two criteria were redefined after diagnosis; the
   reasons are in `PROTOCOL.md`:
   - R scores beams with one well-defined surface, after the smoke showed multi-range beams.
   - D's range test uses pure seafloor against pure shadow, after the object/seafloor contrast was found to rise
     with range.
2. **The independent review's blocking bug** (settings not equal to their JSON form) and four wrong or overstated
   statements were fixed before the freeze.
3. **Probe seed.** The reviewer's probes used scene seed 4242 (24 scenes), never the validation seed. **Criterion
   A1's 0.01 m limit was chosen from that probe's error distribution**, whose worst case was 0.0035 m. Seed 4242 is
   recorded as burned for any future Stage 8 test use. It is not in `SMOKE_SEEDS_8_1`, because that file is pinned
   analysis code.
4. **Smoke runs.** Three were made on the smoke seed (`results/stage_8_1/smoke_20261130_a` to `_c`). The first
   failed R under the old definition and is kept.
5. **No Stage 7 file was modified.** The 1,819-file snapshot verifies this. No Stage 8 file contains a Stage 7 seed
   literal, and the seed scans check both directions.

## Completion

| Item | Status |
|---|---|
| Literature review before the model choice | done (`LITERATURE.md`) |
| Environment and unit tests | implemented; 33 tests pass, and 198/198 across the repository |
| Independent review | done; findings fixed (`PROTOCOL.md`) |
| Frozen protocol and protected snapshot | 13:12:38, 1,819 files |
| Single validation run | executed: all criteria pass |
| `--verify` | passed, 14:01–14:21: everything regenerated bit for bit (`verify.log`) |
| Every earlier `--verify` (Stages 7.1–7.7E) | passed, 13:32–14:01, with unchanged protected-file counts from 525 to 1,723; 198/198 tests (`final_checks.log`) |
| Seed scans after writing the logs | 9/9 pass: the seven Stage 7 scans, plus Stage 8's in both directions |
| Designs for 8.2–8.5 | `research/stage_8/ROADMAP.md` (proposed, not frozen) |
