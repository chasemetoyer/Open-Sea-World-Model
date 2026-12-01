# Stage 8.5 protocol: optical against acoustic perception under matched conditions

**Status: FROZEN.** Written before any test data of this study existed. Stage 8.5 trains nothing. One freeze:
`protocol.json`, at 05:55:16 on 2026-12-01, after the power pilot and before the single test run (sha256
`f44a018a…`). The runner refuses to run if its
settings differ from that file. `protocol.json` pins the SHA-256 of:
- the analysis code
- every frozen input both modalities read:
  - the Stage 7.7C and 7.7E calibrations and the optical checkpoints
  - the Stage 8.2 networks, the Stage 8.3 `memory_fit.json` and the Stage 8.2 dataset digests
  - the Stage 8.4 training artifacts
- the protected-file snapshot `research/stage_8/protected_sha256_before_stage_8_5.json`
- the power pilot's `pilot.json` and artifact manifest
  - the pilot must be a finished pilot run whose settings equal the test settings in every field except mode, seeds,
    scene count and the pilot record: the same code, regions, contrasts, bootstrap and rule
  - the test scene count is read from `pilot.json`, so no code changes between the pilot and the test run, and the
    pilot's own `--verify` stays valid (it is part of the final checks)

The analysis code is:
- `src/underwater_modality_comparison.py`: the exact replicas of the Stage 7.7E optical combination and the Stage 8.4
  acoustic composition, the evidence cells and range bands; it holds no seed literal
- `experiments/stage_8_5.py`: all Stage 8.5 seeds, the regions, contrasts, statistics, report and verify

**Authorization:** the user, 2026-12-01, during the Stage 8.4 test run: "Also once stage 8.4 is done automatically
start 8.5 no need to for my approval". The design is the Stage 8.5 proposal in `research/stage_8/ROADMAP.md`.
- **Not authorized:** learned multimodal fusion (Stage 9) and paid compute.
- **Constraints:** nothing earlier is modified, and nothing is committed.

## Question

On the same latent scenes, where does each modality's single-modality system do better, and how much of what each
gets right is evidence and how much prior knowledge? Sonar is not assumed to be better. No overall verdict is drawn.

## Systems (all frozen; none retrained), paired like for like

| layer | optical | acoustic |
|---|---|---|
| network | the Stage 7.1-v2 temporal networks | the Stage 8.2 temporal sonar networks |
| memory + broad network | Stage 7.7C | Stage 8.4 |
| arbiter | Stage 7.7E (novelty gate on four sources) | Stage 8.4 (novelty gate on four sources) |
| PRIVILEGED evidence-led reference | library_perfect (Stage 7.7C) | library_perfect (Stage 8.4) |
| PRIVILEGED prior-informed reference | family oracle (Stage 7.x, on the noisy frames) | family oracle (Stage 8.2, on first-hit outcomes) |

Each system has three instances (the Stage 7.7D pairs; the Stage 8.4 pairs), averaged per scene.

**The two arbiters were calibrated differently.**
- The optical arbiter was gated on a half-familiar validation mix and on the strip.
- The acoustic arbiter was gated on a quarter-familiar mix and on the shadow.

So arbiter against arbiter is partly a calibration comparison, and the like-for-like layers are prespecified
secondaries.

**How the frozen code is reused.**
- **Optical:** Stage 7.7C's `scene_evaluation` is called unchanged with its `keep` record. Stage 7.7E's combination step
  is reproduced exactly by `optical_combinations`.
- **Acoustic:** Stage 8.4's composition is reproduced exactly by `acoustic_condition_predictions`.
- **Checks** (unit tests on a unit-test seed):
  - both replicas equal their source studies' own region sums exactly (7.7E in all three optical conditions; 8.4 in its
    two)
  - the runner's sonar network outputs for standard and degraded are batched exactly as Stage 8.4 batched them; clean is
    predicted separately, because a different batch size on MPS changes the last bits
  - rendering the clean acoustic condition as well leaves the standard and degraded inputs byte-identical
  - the optical and acoustic scene code produce the same latents and held-out compositions

## Scenes and conditions

- **Scenes:** fresh scenes on `TEST_SEED_8_5` with held-out compositions from `TEST_SHAPES_SEED_8_5`.
  - The eight families of Stages 7.7C and 8.4 (the seven Stage 7.6 families plus two held-out grammar compositions per
    scene) × 2 shapes × 12 frames.
  - The roadmap listed seven families; the compositions are added because both frozen pipelines include them.
- **Conditions:** optical clean, low and high × acoustic clean, standard and degraded.
- **The nominal pair** for the primaries is **optical low, acoustic standard**: each simulator's middle condition, and
  standard was the acoustic primary of Stages 8.2–8.4.
  - **Pooling over the grid is rejected.** It would average each modality over a condition set that its own simulator
    happened to define. The decision does not depend on any effect.
  - All nine pairs are prespecified secondaries.
- **No separate interaction (the roadmap's C4).** Without fusion, the acoustic score depends only on the acoustic
  condition and the optical score only on the optical condition. So the interaction of the two conditions is
  identically zero by construction. C4 is reported as each modality's own-condition effect: optical high and clean
  against low, acoustic degraded and clean against standard.
- **Pose:** south only. The acoustic systems were trained and calibrated at the south pose, so other poses would test
  pose transfer, not modality.

## Regions (evaluator-only)

Inside the dilated object box (Stage 7.7A `pixel_categories`, dilation 2, true positions), every pixel and frame gets
two temporal categories:
- **the camera's**, on its validity mask (not under the strip): now, before (seen earlier), not yet (first seen later,
  or never)
- **the sonar's**, on the true acoustic evidence (an observed object pixel or a wholly lit pixel): the same three

These are crossed with the pixel class (object or free) and the range band from the sonar.

| region | camera | sonar | question |
|---|---|---|---|
| new_information (P1) | not yet | now | what the sonar newly supplies |
| sensing_vs_camera_memory (P2) | before | now | sonar sensing against camera memory |
| camera_advantage (P3) | now | before or not yet | where the camera sees and the sonar does not (camera expected to win) |
| prior_only (P4) | not yet | not yet | where only priors can answer (two-sided) |
| both_now | now | now | both sense it |
| camera_memory (secondary) | before | before or not yet | the camera remembers it; the sonar does not sense it now |

- **Primaries score box pixels of both classes together,** with plain Brier. Object-only and free-only are secondaries.
- **Range bands** are fixed by geometry: thirds of the south pose's distance span over the tile, [2.4, 4.7), [4.7, 7.0)
  and [7.0, 9.4) m.
- **The range-dependence contrast (C5)** uses the both_now object pixels: (acoustic − optical) far minus near.

## Metrics, estimator and pooling

- **Plain Brier as a ratio of sums.** Squared error and pixel counts are pooled over families, shapes, frames and
  scenes, with instances averaged. Paired contrasts on one region share their denominator. Scenes where a region is
  empty contribute nothing, and the number of scenes with pixels is reported.
- **Intervals:** a scene bootstrap, 2,000 replicates, `BOOTSTRAP_SEED_8_5`, 95% percentile.
- **Why not per-scene family means (as in Stage 8.4)?** The new-information and prior-only regions are empty in about
  half of the scenes, and heavy-tailed where present (probe), so a per-family, per-scene Brier would often sit on no
  pixels.

## Contrasts and verdicts

| rule | contrast (acoustic − optical arbiter, nominal pair) |
|---|---|
| P1 | new_information |
| P2 | sensing_vs_camera_memory |
| P3 | camera_advantage |
| P4 | prior_only |

**Verdict:** acoustic better if the 95% interval lies below 0, optical better if above 0, otherwise inconclusive.
It is **undefined** if any term's region has pixels in fewer than 10 scenes, or if fewer than 99% of the bootstrap
replicates are defined. A replicate that draws only empty scenes is undefined and dropped, so the interval is
conditional on a non-empty resample.

**Secondary contrasts** (117 beside the 4 primaries; intervals only):
- the four regions for the like-for-like layers (network, memory + broad network)
- every region at all nine condition pairs, including both_now, camera_memory and the whole box. These 59 grid contrasts
  are fixed sums of the own-condition effects, since the interaction is zero by construction.
- object-only and free-only versions
- each modality's own-condition effects per region
- **within-modality distance to the PRIVILEGED references** (C3): arbiter − library_perfect and arbiter − family
  oracle, per region and modality. These are read within one modality only: the two oracles see different evidence
  (the noisy frames against the first-hit outcomes), so they are not commensurable.
- the range bands and far minus near

**Wording rule (frozen).**
- No overall verdict on which modality is better is drawn.
- Every claim names its region, pixel class, condition pair and system pair.
- Distances to the references are read within one modality only.

No correction for multiplicity is applied; the report says so.

## Power pilot

24 scenes on `SMOKE_SEEDS_8_5["pilot"]` (shapes from `"pilot_shapes"`). The number of test scenes is the smallest of
48, 96, 144, 192 and 240 that meets two conditions:
- **Precision:** the pilot's bootstrap 95% half-width × √(24 / N) ≤ max(0.25 × |estimate|, 0.002), for all four
  primaries.
- **Time:** projected evaluation time within 120 min.

If no candidate meets the precision rule within the cap, the largest candidate within it is used. If even 48 scenes
exceed the cap, 48 are used and the pilot record flags it.

**Precommitted:** the cap may bind, and an inconclusive primary is a reportable outcome. The cap is not moved after the
pilot. The pilot reports, for each primary, the number of scenes with pixels. Its `--verify` runs before the protocol is
frozen, and again in the final checks.

**Result** (`results/stage_8_5/pilot_20261201`; 24 scenes on the pilot smoke seed; 45.6 s per scene):

| contrast | estimate | 95% half-width | scenes with pixels | smallest N meeting the precision rule |
|---|---|---|---|---|
| P1 | −0.067 | 0.019 | 13/24 | 48 |
| P2 | −0.009 | 0.013 | 18/24 | none up to 240 |
| P3 | +0.106 | 0.007 | 24/24 | 48 |
| P4 | −0.055 | 0.061 | 11/24 | none up to 240 |

P2 and P4 cannot meet the precision rule within the cap, so the rule gives the largest candidate within 120 min:
**144 test scenes** (projected 110 min). As precommitted, the cap binds and an inconclusive P2 or P4 is a reportable
outcome. These are pilot values on a smoke seed, not results. No measure was changed after the pilot.

## Feasibility probe (smoke seeds; before the design was settled)

`experiments/stage_8_5_feasibility.py`, `results/stage_8_5/feasibility_20261201/feasibility.json` (4 scenes, systems
and cells) and `results/stage_8_5/feasibility_geometry_20261201/geometry.json` (24 scenes, geometry only).
1. **The two scene builders produce the same latents.**
2. **Cost:** about 47 s per scene (optical 11.5 s, acoustic 35.9 s); the smoke runner takes 42 s.
3. **The whole-tile "acoustic only" cell is small and mostly camera memory.**
   - It holds 0.82% of object pixels, and the camera saw 79% of those earlier.
   - Its free pixels are 99% far floor outside the box, trivial for both modalities.

   This led to the box restriction and the temporal split.
4. **Inside the box, object pixels split by camera × sonar temporal category:**

   | camera | sonar | share of object pixels |
   |---|---|---|
   | now | not yet | 71.3% (interiors and far sides) |
   | now | now | 9.5% |
   | not yet | not yet | 9.1% (prior-only) |
   | before | not yet | 6.9% |
   | not yet | now | 1.2% (new information) |
   | before | now | 0.9% |

   The new-information and prior-only regions are empty in 46% and 50% of scenes; camera_advantage is never empty.
5. **Range bands:** the both_now object pixels fall 38% near, 52% mid, 10% far.
6. **The probe's optical arbiter collapses at high turbidity on hidden object pixels.** The two replicas were therefore
   tested for exact equality before anything was read from the probe. Stage 7.7E's own summary shows the same direction
   (its memory-region object Brier rises from 0.034, clean, to 0.334, high). This effect played no part in the design;
   the turbidity effect is a prespecified secondary.

**Decisions from the probe** were taken on shares and timing. The 4-scene probe also computed rough effects, and they
were seen; none changed a definition, and the high-turbidity collapse prompted only the replica tests.
- the box restriction
- the camera × sonar temporal regions
- the ratio-of-sums estimator
- the nominal pair
- dropping the grid pooling

## Integrity

- **Seeds.** Smoke runs, the probes and the pilot generate data only from `SMOKE_SEEDS_8_5`. No earlier seed appears
  as a number in any 8.5 file, and no 8.5 seed appears in any other file; both are scanned. Pinned checkpoint paths
  carry earlier seeds inside file names (`temporal_seed…`), as in Stages 8.3 and 8.4; the scans do not count digits
  inside identifiers. Optical instance names (`hybrid_s…`) are never written to 8.5 outputs. JSON holds shares and Brier
  values, not pixel counts or squared-error sums. The geometry probe's `geometry.json` holds per-scene count quantiles,
  all below 10,000, so no seed collision is possible.
  - A stricter scan with digit boundaries checks every 8.5 file for earlier seeds inside identifiers. It removes only
    the pinned checkpoint file names first, so an optical instance name would be caught.
- **Restarts.**
  - A run folder that holds an earlier attempt can only be restarted in the same mode.
  - The bare results folder is rejected.
  - The raw metrics are written last.
  - Attempts are counted in the hashed `environment.json`.
- **Protected snapshot.** `research/stage_8/protected_sha256_before_stage_8_5.json` hashes every earlier file before the
  pilot: all of Stage 7 and Stages 8.1–8.4, documents and results included. The exceptions are the living
  `research/stage_8/PROGRESS.md` and `ROADMAP.md`.
- **Pilot and test runs and their verifies** refuse any device but MPS.
- An independent code review comes before the freeze. There is one test run.
- **`--verify` checks that:**
  - the hashes are unchanged
  - the settings and frozen inputs reproduce
  - the scene counts agree
  - the summary reconstructs from the raw sums
  - every scene's optical and acoustic data digests regenerate
  - two scenes replay within a relative tolerance of 1e-6
  - the protected files are unchanged
- **Final checks:** `research/stage_8_5/run_all_verifies.sh` chains the frozen Stage 8.4 script (all unit tests and every
  Stage 7 and 8.1–8.4 verify), then the Stage 8.5 pilot and test verifies and every seed scan.

## Deviations from the roadmap design (ROADMAP.md, 8.5)

1. **Eight families**, adding the held-out compositions.
2. **Pose:** south only.
3. **Regions** are temporal, camera × sonar, inside the box. The whole-tile current-evidence cells are mostly camera
   memory or far floor.
4. **C4 is replaced** by own-condition effects, since the interaction is identically zero without fusion.
5. **A nominal condition pair, not grid pooling.**
6. **The primaries compare the two arbiters.** The like-for-like layers are secondaries.

## Pre-freeze changes (smoke and probe seeds only)

1. The decisions taken from the probe (above).
2. **Smoke.** `smoke_20261201_a` (2 scenes, 42 s per scene) and its verify passed before the review. It predates the
   review's changes and no longer verifies; it is superseded by `smoke_20261201_b`.
3. **Independent code review** (a separate agent, briefed with the code and the design, not the conclusions).
   - **Result:** no blocking bug.
   - **Confirmed:**
     - its own recomputation of P1–P4 from the smoke raw sums matches the summary to 1e-17
     - separability holds for the estimate and for every bootstrap replicate
     - no leakage
     - the bins and regions mean what their names say
     - the pins are complete
     - the optical replica is bit-exact through the runner's own path
     - determinism and replay
   - **All findings were adopted:**
     1. the runner batches the sonar networks as Stage 8.4 did, which restores bit-exactness (a mixed batch had shifted
        outputs by up to 3e-6); a test now checks the runner's own path
     2. verdicts need at least 10 scenes with pixels and 99% defined bootstrap replicates; the conditional bootstrap is
        disclosed
     3. the test settings must equal the pilot's in every non-mode field, and the test scene count is read from
        `pilot.json`
     4. restarts keep their mode, and the bare results folder is rejected
     5. the library is hash-checked against Stage 7.7C's record
     6. the optical novelty diagnostic averages evidence frames only, as Stage 7.7E did
     7. "scenes with pixels" is the minimum over a contrast's terms
     8. verify replays the diagnostics
     9. a stricter seed scan catches seeds inside identifiers
     10. the camera_memory region was added as a secondary
     11. the documentation was corrected
