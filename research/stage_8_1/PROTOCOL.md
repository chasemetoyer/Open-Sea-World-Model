# Stage 8.1 protocol: acoustic environment (2D forward-looking sonar)

**Status: FROZEN** on 2026-11-30 at 13:12:38 (`research/stage_8_1/protocol.json`), after the independent review
below. The JSON is the machine record. It pins the SHA-256 of the analysis code (`src/underwater_sonar.py`,
`src/underwater_multimodal.py`, `experiments/stage_8_1.py`), and the run refuses to start if the code no longer
reproduces it. The protected snapshot `research/stage_8/protected_sha256_before_stage_8_1.json` was taken at 13:12:40.
It covers 1,819 files: every earlier file, including all Stage 7 documents.

## Purpose and scope

Stage 8.1 builds and validates an acoustic observation channel: a simulated 2D forward-looking sonar (FLS) that
observes the same latent scenes as the corrected Stage 7.1-v2 camera. It is an environment stage. No model is
trained or evaluated, and nothing here tests a hypothesis about the world model. Stages 8.2–8.5 do that, and are
designed in `research/stage_8/ROADMAP.md`. Stage 7 is complete and frozen; nothing in Stage 7 is modified.

The simulator is **a physically motivated approximation, not a calibrated acoustic simulator**. Section 7 of
`LITERATURE.md` lists what calibration would require.

## The environment

The full specification is in the docstring of `src/underwater_sonar.py` and in `environment_description()`, which
is copied into `protocol.json`. The model components and their sources are in `LITERATURE.md`, section 8.

**World**
- 0.1 m per pixel; the camera looks down from 8 m.
- Objects are upright prisms standing on the floor, at least 2 m tall.
- The sonar sits at a nominal 0.5 m altitude with the top edge of its beam horizontal. Every object therefore
  blocks the beam completely, and its shadow runs to the end of the range window. This is the tall-opaque-objects
  model chosen by the user.
- The optical strip is a camera-side occluder and is never ensonified.

**What the sonar reads.** Only `latent.occupancy`, plus the scene identity `noise_seed[:2]` to seed its own
streams.

**Image formation**
- Exact first hits of fixed fine rays; the image depends on the scene only through these.
- Incidence from the visible surface.
- Echoes: Lambert plus a specular lobe for walls, and Lambert's law for the seafloor.
- Spreading and absorption.
- Coherent speckle, with phases fixed per episode.
- A Hann-shaded beam pattern and a Gaussian pulse.
- Receiver noise, clutter and extra attenuation, set per condition.
- Gain 30 log r + 2α₀r; dB against a fixed reference; float32 in [0, 1].

| Default | Value |
|---|---|
| Frequency, sound speed, absorption | 0.9 MHz and 1500 m/s (descriptive only, not used in computation); 0.3 dB/m |
| Fan, beams, beam width | 120°, 256 beams (1,024 fine rays), 1° at −3 dB, Hann (−32 dB) |
| Range window | 2–10 m: 160 bins of 5 cm; pulse FWHM 7.5 cm; fine step 1.25 cm |
| Levels | μ_obj −10 dB; μ_floor −20 dB; per-scene target strength ±3 dB; dynamic range 60 dB; headroom 6 dB |
| Acoustic conditions | clean: noise-free expectation |
| | standard: SNR 10 dB at the last bin, 1 false return per ping |
| | degraded: SNR 0 dB, 3 false returns, +0.5 dB/m |

How the condition settings are defined:
- **SNR** is the mean seafloor echo at the last range bin over the receiver noise, before gain and *before* the
  extra attenuation. So degraded's nominal 0 dB is about −10 dB effective at 10 m.
- **False returns per ping** is the expected number of *active* candidates before the shadow cut. About 9 in 10
  candidates lie in front of the first hit, so the visible rate is about 0.9 times the nominal.
- **Beam width** is the same at every bearing. Off-axis broadening of a steered array is not modelled.

## Data

**Seeds.** All are fresh and listed in `src/underwater_multimodal.py`:
- `VALIDATION_SEED_8_1` is used by the single run.
- `SMOKE_SEEDS_8_1` covers smoke, unit tests, timing and examples.

`tests/test_stage_8_1.py` checks two things: no Stage 8 seed occurs in any other file, and no Stage 8 file contains
any earlier seed.

**Scenes**
- 48 scenes. The count was fixed before the timing smoke; the rule was 24 if the smoke projected more than 2 h.
- Each scene holds the seven Stage 7.6 families × 2 shapes × 12 frames, built by Stage 7.4/7.6-v2
  `shifted_scene_both_renderers`. Only its v2 packets are used.
- Three sonar poses:
  - south: (3.2, 8.8) m, heading −90°
  - west: (−2.4, 3.2) m, heading 0°
  - northeast: (7.6, −1.2) m, heading 135°; oblique, with partial coverage
- Three optical × three acoustic conditions.

**What the run stores.** Packets are not stored. The run keeps:
- the SHA-256 digests of every sonar and optical sequence
- per-ping check results
- histograms
- the example arrays for the figures, under `evaluator_only/`

## Acceptance criteria (frozen; applied mechanically)

Each criterion is applied in `experiments/stage_8_1.py` (`frame_checks`, `evaluate`, `summarize`). The exact text is
`ACCEPTANCE` in the runner, which `protocol.json` also holds.

| | Criterion |
|---|---|
| **E** | Optical packets equal a fresh `render_sensor_v2`, and the latent arrays are unchanged (every sequence). First-hit profiles are bit-identical with the object hollowed to its hit pixels and with its shadow filled (every ping). Full sonar packets are bit-identical for the hollowed, shadow-filled and disallowed-field variants, and a repeat render is bit-identical (every sequence of scenes 0, 4, 8, …). |
| **G** | Slab-method first hits match an independently written grid traversal on every ray: the same hit status, and ranges within 1e-9 m. |
| **S** | Every clean cell whose whole support lies behind the hits is exactly 0. Every cell whose whole support is ensonified seafloor is > 0. Where all the object's pixel corners lie within the fan's bearings, at any range, the extreme hitting rays are within one ray spacing of the extreme corner bearings. |
| **R** | On beams whose main lobe sees one well-defined surface, the clean peak lies within ±1 range bin of the surface's mean range, for ≥ 99% of such beams. A well-defined surface means every ray within ±0.5° is imaged, the hit ranges span at most one bin, and the mean incidence is under 60°. |
| **A** | On in-fan pings, for every family, in ≥ 99% of pings. **A1, image centring:** the object image's centroid, read on its own range and bearing axes, lies within 0.01 m of the energy-weighted hit centroid. This tests the image axes against the ray geometry; an offset of one bin, beam, ray or fine step would exceed it. **A2, optical/acoustic alignment:** the brightest scan-converted object pixel lies within 1 px of an observed object pixel on the camera grid, tested end to end in the world frame. |
| **D** | Object surface versus seafloor AUROC runs clean ≥ standard > degraded for every family and pose. Pure seafloor versus pure shadow AUROC is larger near (< 6 m) than far, for standard and degraded, for every pose. |
| **C** | On pings with the whole footprint inside the fan and the window, an imaged hit and a shadow cell are present in ≥ 99% of pings. |

**If any criterion fails,** the simulator is rejected. It is fixed in a new version and rerun on a new seed, and the
failure stays on record.

**Descriptive only, not hypotheses:**
- the share of each object's outline the sonar observes
- the share of optically hidden (strip) object pixels it observes
- the share of object pixels observed by neither modality
- levels against range
- false-return rates

## Changes before the freeze

These changes were made on unit-test and smoke seeds only; the validation seed was never used.

1. **Criterion D, range part.**
   - *Plan:* object-versus-seafloor contrast, near > far.
   - *Why it failed:* this contrast rises with range. The seafloor return falls faster than the gain compensates
     (Lambert sin² of the grazing angle), so far-range objects stand out more.
   - *Found where:* the unit test showed near 0.994 against far 0.9999 in degraded.
   - *Measure now used:* the contrast that carries a shadow, seafloor against shadow. A first version used category
     cells. Near-range shadow cells right behind an object's face carry blurred object energy, so the final version
     uses pure cells: the whole point-spread support is lit seafloor, or wholly behind the hits.
2. **Criterion R.**
   - *Plan:* beams whose four fine rays all hit, with incidence under 60°, peak within ±1 bin of the mean hit range.
   - *Result on the smoke seed:* 97.2%. The failures had a within-beam hit spread of 4 bins (median), against 0.24
     for passing beams. They sit on staircase steps and in the concave pockets of crescents, chevrons and polygons,
     and a nearer neighbouring surface leaks in through the main lobe.
   - *Why the criterion changed:* such beams hold surfaces at several ranges and have no single true range. R now
     scores only beams whose main lobe sees one well-defined surface.
   - *Result after the change:* 19,012 of 19,012 beams on the smoke seed.
3. **Unit tests only:**
   - The speckle-mean test averages clean intensities over the same episodes, because the target strength varies
     per scene.
   - It uses pure seafloor cells far from both display clips.
   - The cross-range test uses the RMS angular width rather than a half-maximum beam count.
4. **Records:** the example archive was cut to the three example frames (from 90 MB to 8 MB), and the validation
   plot shows pure seafloor and pure shadow levels.

**Timing.** The smoke on the smoke seed took 67 s for 2 scenes. Scene 0 takes about 52 s and is a full-check
scene; ordinary scenes take about 15 s. That projects about 20 min for 48 scenes, so N = 48 stands.

## Review

An independent code review was done before the freeze by a separate agent. It was briefed with the code and the
requirements, not with these conclusions. It confirmed the following as correct:
- **Physics:** spreading and absorption, the Lambert laws, the Hann pattern and its −3 dB solver, the pulse, clean
  equal to the speckle expectation, the gain, the noise reference and the display mapping.
- **Leakage:** the output depends on occupancy only through first hits, and every random draw has a fixed shape.
- **Indexing:** ray-to-beam and fine-to-bin offsets, taps, zero padding and scan conversion.
- **Determinism and seeds:** no BLAS and no global state; no earlier seed in any Stage 8 file or output.

It also probed all criteria on 24 scenes of a throwaway seed: every criterion passed. The thinnest margin is D's
condition order, with a 0.0004 smallest gap; in 300 bootstrapped 48-scene runs, D failed 0 times.

**Findings and what was done**

1. **Blocking: `protocol_settings()` could never equal its own JSON.**
   - *Cause:* a tuple in the optical description became a list in JSON.
   - *Effect:* the frozen run would refuse to start, and `--verify` would always fail. Smoke runs skip this check,
     so neither smoke caught it.
   - *Fix:* the settings are now normalized through JSON, and a unit test checks the round trip. A fresh smoke run
     and a real `--verify` on it confirm the fix.
2. **Wrong claim: the SNR definition was unstated.** Degraded's 0 dB holds before the extra attenuation and is about
   −10 dB effective. Now stated in the code and here.
3. **Wrong claim: the false-return rate was unstated.** The setting is the expected number of active candidates
   before the shadow cut. Now stated.
4. **Mismatch: criterion S's edge check ran on fewer pings than its text said.** The code required the object
   inside the range window as well. It now applies wherever the object is angularly inside the fan, at any range,
   which matches the text.
5. **Overclaim: criterion A's centroid half did not test optical/acoustic alignment.** Both centroids pass through
   the same polar-to-world map, and the 0.05 m limit was about 15 times the worst error seen. Fixes:
   - The half is renamed A1 (image centring), and its limit tightened to 0.01 m. An offset of one ray or one fine
     step (1.2–2 cm) would exceed that; the worst error in the throwaway probe was 0.0035 m.
   - **The 0.01 m limit was set from the reviewer's probe distribution.** That probe used scene seed 4242 for 24
     scenes; it is not a registered seed and never the validation seed. Seed 4242 is burned for any future Stage 8
     test use.
   - Alignment is A2, the brightest scan-converted pixel against observed object pixels, plus the unit tests.
6. **Minor items, all addressed:**
   - frequency and sound speed are marked descriptive
   - off-axis beam broadening is listed as not modelled
   - the beam-support truncation is documented
   - the "no ray along the heading" claim is qualified (it needs an even ray count)
   - "pure seafloor" now excludes beams whose support leaves the fan
   - `--verify` now also regenerates the example arrays bit for bit
   - the roadmap's premature "executed and verified" is corrected
7. **Three tests that could not fail were replaced:**
   - The incidence-invariance test now compares the fit on hollowed hits with the original.
   - The beam-width test now measures the implemented taps.
   - The contiguity test now checks the renderer's own categories.

## Commands

```
.venv/bin/python experiments/stage_8_1.py --write-protocol
.venv/bin/python experiments/stage_8_1.py --snapshot-protected
.venv/bin/python experiments/stage_8_1.py --output results/stage_8_1/<run>
.venv/bin/python experiments/stage_8_1.py --verify results/stage_8_1/<run>
```
