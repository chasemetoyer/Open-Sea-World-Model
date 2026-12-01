# Stage 8.5: optical against acoustic perception under matched conditions

**Status:** implemented, executed once, verified. Which claims are scientifically supported, and how strongly, is in
the completion table at the end.
- **Frozen plan:** [`PROTOCOL.md`](PROTOCOL.md) and `protocol.json` (sha256 `f44a018a…`, frozen 05:55:16 before the test
  run). It pins the analysis code, 20 frozen inputs of both modalities, the protected snapshot and the pilot.
- **Evidence:** `results/stage_8_5/20261201_modalities_v1/`; the generated report is `REPORT.md`. The SHA-256 of the
  run's `artifact_sha256.json`, recorded in `research/stage_8/PROGRESS.md` right after the run, is `d68f910f…`.
- **Nothing earlier was modified:** the 2,343 protected files are unchanged. The final checks (`final_checks.log`,
  07:51–09:27) pass:
  - 294/294 tests, rerun after the scan fix (disclosure 6; `tests_after_final_checks.log`)
  - all 14 Stage 7 verifies, with unchanged counts
  - the Stage 8.1 verify (6,048 sonar and 2,016 optical sequences bit for bit)
  - both Stage 8.2, both Stage 8.3 and both Stage 8.4 verifies (replay and refit differences 0.0; the same verdicts)
  - both Stage 8.5 verifies: the pilot (24 scenes) and the test run (144 scenes). Every scene's data regenerate, the
    replay differences are 0.0 and the verdicts are the same.
  - every seed check (29 tests), rerun after these documents were written

  Apart from the 18 new tests, the exit codes and the key counts that `final_checks.log` extracts for Stages 7–8.4 are
  identical to the Stage 8.4 final checks (compared with timings removed).

## Question

On the same latent scenes, where does each modality's single-modality system do better? And how much of what each
gets right is evidence, and how much prior knowledge? There is no fusion (that is Stage 9), and sonar is not assumed to
be better.

## Design in one paragraph

- **Systems.** All frozen, compared like for like:
  - the camera's Stage 7.7E arbiter against the sonar's Stage 8.4 arbiter
  - with memory + broad network, and the bare networks, as secondary layers
- **Scenes:** 144 fresh scenes × 8 families × 2 shapes × 12 frames. The camera and the sonar observe the same latents;
  this is unit-tested.
- **Conditions:** optical clean, low and high × acoustic clean, standard and degraded. The primaries use the nominal pair:
  optical low, acoustic standard.
- **Regions** are evaluator-only, inside each object's dilated box, defined by when each modality has seen a pixel:

  | region | camera | sonar | share of box pixels |
  |---|---|---|---|
  | new information | not yet | now | 6.8% |
  | sensing vs camera memory | before | now | 4.5% |
  | camera advantage | now | not now | 43.8% |
  | prior only | not yet | not yet | 8.8% |
  | both now | now | now | 29.3% |
  | camera memory (secondary) | before | not now | 6.6% |

  - *Now* is current evidence; *before* is evidence at an earlier frame; *not yet* means never so far.
  - The new-information and prior-only regions are empty in 31% and 35% of scenes; scenes with pixels are pooled.
- **Score:** plain Brier as a ratio of sums, with a scene bootstrap; object and free pixels together for the primaries.

## Verdict

Acoustic − optical arbiter Brier, nominal pair. Negative means the sonar's system is better.

| rule | region | acoustic | optical | difference | verdict |
|---|---|---|---|---|---|
| P1 | new information | 0.0057 | 0.0860 | **−0.080 [−0.087, −0.072]** | acoustic better |
| P2 | sensing vs camera memory | 0.0070 | 0.0120 | **−0.0050 [−0.0108, −0.00004]** | acoustic better (marginal) |
| P3 | camera advantage | 0.1050 | 0.0002 | **+0.105 [+0.102, +0.108]** | optical better |
| P4 | prior only | 0.1095 | 0.2103 | **−0.101 [−0.134, −0.065]** | acoustic better |

**In short.** Each modality wins where it has current evidence. The camera's memory of what it saw almost matches the
sonar's sensing. And where neither has seen, the sonar's broad prior completes objects better than the camera's, while
the camera keeps the floor clearer. The regions where the sonar's system is better are small (6.8%, 4.5% and 8.8% of
box pixels), and the camera-advantage region is the largest (43.8%). So over each object's whole box, at the nominal
pair, the camera's system is better: +0.039 [+0.030, +0.047].

## What the results show

**1. By pixel class.**

| region | object pixels, acoustic − optical | free pixels, acoustic − optical |
|---|---|---|
| new information | −0.405 [−0.474, −0.334] (0.016 against 0.421) | −0.044 [−0.052, −0.035] |
| sensing vs camera memory | −0.037 [−0.073, −0.008] | −0.001 [−0.006, +0.003] |
| camera advantage | +0.113 [+0.107, +0.120] | +0.095 [+0.092, +0.098] |
| prior only | −0.196 [−0.265, −0.123] | +0.020 [+0.004, +0.035] |
| both now | +0.018 [+0.016, +0.020] | +0.005 [+0.004, +0.005] |
| camera memory | +0.088 [+0.057, +0.114] | +0.090 [+0.080, +0.100] |
| whole box | +0.049 [+0.026, +0.068] | +0.033 [+0.030, +0.036] |

- **New information is information the camera cannot have.** On object pixels the sonar senses and the camera has
  never seen, the camera's best system scores 0.42 and the sonar's 0.016.
- **Memory almost closes the gap.** Where the camera saw the pixel earlier, its memory is nearly as good as the sonar's
  sensing. P2 is marginal: its upper bound is −0.00004, and the memory + broad-network layer is inconclusive, −0.0044
  [−0.0096, +0.0004].
- **Prior-only splits by class.** The sonar's completion is far better on object pixels (−0.196), where its shadow bounds
  the object. The camera's is slightly better on free pixels (+0.020).
- **Over the whole box, at the nominal pair, the camera's arbiter scores lower on both classes.** It sees most of each
  object; the sonar's gains are concentrated in the small regions the camera cannot see.

**2. Conditions.**

| own-condition effect | new information | sensing vs camera memory | camera advantage | prior only |
|---|---|---|---|---|
| optical high − low | +0.010 | **+0.068** | +0.017 | **+0.065** |
| optical clean − low | −0.0005 | −0.0000 | −0.0001 | −0.0012 |
| acoustic degraded − standard | +0.0005 | +0.0013 | +0.012 | +0.010 |
| acoustic clean − standard | −0.0014 | −0.0020 | −0.0018 | −0.0022 |

- **High turbidity costs the camera most where it relies on memory or priors.** On the sensing-vs-camera-memory region
  at high turbidity, its arbiter scores 0.080, against the sonar's 0.007 at standard.
- **Acoustic degradation costs the sonar little.**
- **High turbidity removes the camera's lead over the whole box.** The lead goes from +0.039 [+0.030, +0.047] at the
  nominal pair to +0.007 [−0.004, +0.017], inconclusive, at high turbidity with standard sonar.
- **No interaction between the two conditions.** Each modality's score depends only on its own condition (no fusion), so
  the condition grid (`condition_grid.png`) is the sum of these effects.

**3. Range.** On object pixels both modalities sense, the camera's advantage grows with distance from the sonar.

| band | acoustic − optical |
|---|---|
| near | +0.016 |
| mid | +0.018 |
| far | +0.024 |
| far − near | **+0.008 [+0.002, +0.014]** |

**4. Evidence against prior, within each modality** (references are PRIVILEGED).

| arbiter − reference, nominal pair | optical | acoustic |
|---|---|---|
| prior only − evidence-led (library_perfect) | −0.025 [−0.033, −0.017] | −0.004 [−0.009, +0.0004] |
| prior only − prior-informed (family oracle) | +0.108 [+0.095, +0.123] | +0.100 [+0.095, +0.104] |
| new information − family oracle | +0.060 [+0.049, +0.071] | +0.006 [+0.005, +0.007] |

- **Both arbiters match or beat their evidence-led reference** where neither modality has seen.
- **Both sit far above their prior-informed reference, but that does not make the gap a missing prior alone.**
  - The oracle is PRIVILEGED twice over: it knows each object's family templates and, for the sonar, every ray's first
    hit. Its success shows these pixels can be filled under those assumptions.
  - It does not show that the unseen geometry is identifiable from the actual observations: several structures may give
    the same sonar returns.
  - "Prior only" means the pixel was never directly observed, not that nothing informs it: the surrounding observations
    may still constrain it. (Corrected after the first report; see `research/stage_8/PROGRESS.md`.)
- **The two oracles are not commensurable.** The optical oracle scores the noisy frames, the acoustic one the first-hit
  outcomes, so these numbers are read within one modality only.

**5. Like-for-like layers.**

| layer | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| memory + broad network | −0.094 | −0.0044, interval contains 0 | +0.147 | −0.117 |
| bare networks | −0.138 | −0.158 | +0.198 | −0.059 |

- **Every primary but P2 has the same sign in both layers.** So no primary's direction comes from the arbiters'
  different calibrations.
- **The bare networks show the value of the camera's memory.** Without memory, the camera's network loses badly on its
  remembered region (P2 −0.158).

## Figures

All are in `results/stage_8_5/20261201_modalities_v1/`.
- `examples.png`: test scene 0, frame 11, all eight families. Columns: camera (low), sonar (standard), truth, the two
  temporal maps (0 now, 1 before, 2 not yet, 3 outside the box), and both arbiters.
  - At this frame the camera has seen every box pixel, now or before, in all eight families.
  - So the figure shows the camera-advantage, both-now and sensing-vs-camera-memory regions, but no new-information or
    prior-only pixels (P1, P4).
- `condition_grid.png`: acoustic − optical arbiter Brier on each primary region over the 3 × 3 condition grid.
- `region_brier.png`: Brier per region for all three layers of both modalities at each condition level.

## What was built

| file | role |
|---|---|
| `src/underwater_modality_comparison.py` | exact replicas of the Stage 7.7E optical combination and the Stage 8.4 acoustic composition; evidence cells; range bands. No seed literal |
| `experiments/stage_8_5.py` | all Stage 8.5 seeds; regions; 121 contrasts; ratio-of-sums statistics; pilot rule; report; verify |
| `experiments/stage_8_5_feasibility.py` | the smoke-seed probes (systems, and geometry only) that shaped the design |
| `tests/test_stage_8_5.py` | 18 tests, including exact-replica tests against Stages 7.7E and 8.4, shared latents and both seed-scan directions |
| `research/stage_8_5/run_all_verifies.sh` | every unit test and every verify from Stage 7 through 8.5 |

Reproduce, from the repository root:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests
.venv/bin/python experiments/stage_8_5.py --verify results/stage_8_5/20261201_modalities_v1
```

## Limitations

- **Two simulators, not real sensors.** The 2D sonar is a physical approximation, not calibrated. The camera is the
  Stage 7.1-v2 renderer with a moving strip occluder. The objects are tall, opaque and pixelated.
- **The conditions are not commensurable across simulators.** The nominal pair is a stated choice, and all nine pairs are
  reported.
- **The two arbiters were calibrated differently** (validation mix and region). The like-for-like layers agree in sign
  except on P2.
- **South pose only,** with translation only.
- **Small regions.** New information and prior only are empty in a third of scenes. P2's interval ends just below 0 (−0.00004). The 144
  test scenes were set by the time cap, as precommitted.
- **No multiplicity correction** across the 121 contrasts. Regions use evaluator-only truth.

## Disclosures

Before the freeze (smoke and probe seeds only):

1. **The probes shaped the design,** on shares and timing:
   - the box restriction and the temporal regions
   - the ratio-of-sums estimator
   - the nominal pair, with no grid pooling
   - south pose only

   The 4-scene probe also computed rough effects, which were seen. None changed a definition; the high-turbidity collapse
   only prompted the exact-replica tests.
2. **Independent code review.** It found no blocking bug and recomputed the primaries from the raw sums. All its findings
   were adopted, listed in PROTOCOL.md. The main ones:
   - the runner's sonar batching now reproduces Stage 8.4 bit for bit
   - verdicts need 10 scenes with pixels
   - the test settings must equal the pilot's
   - restarts keep their mode
3. **The new strict seed scan first flagged the protected snapshot.** An earlier seed number appears by chance inside its
   SHA-256 digests. The test, not the analysis code, was fixed to skip the snapshot and strip digests.
4. **No measure was changed after the power pilot.** P2 and P4 could not meet the precision rule within the time cap, so
   the rule gave 144 scenes.
5. **Smoke run `smoke_20261201_a` predates the review** and no longer verifies.

After the test run (no analysis code, input or result changed):

6. **The strict seed scan failed once more, on a final-checks log.**
   - **What it flagged:** after the final checks, `final_checks.log.earlier.earlier.earlier.earlier.stage7.full`. That
     file is the verbatim output of the frozen Stage 7 verifies, which print the Stage 7.4/7.6-v2 instance names with
     their seeds. The Stage 8.4 copy of the same log has the same matches.
   - **The fix, in the test only:** it now skips the earlier stages' final-checks logs (`final_checks.log.earlier*`),
     and the word-boundary scans still cover them. The protocol does not pin the test file, so no verify is affected.
   - **Afterwards,** every seed check and the full suite pass again.

## Completion status

| claim | implemented | executed | verified | scientifically supported |
|---|---|---|---|---|
| Where the sonar senses and the camera has not yet seen, the acoustic system is better (P1) | yes | yes | yes | yes, for these simulators at the nominal pair; −0.080 (object pixels −0.405) |
| Sonar sensing beats camera memory (P2) | yes | yes | yes | marginal, not robust: the frozen rule gives acoustic better (−0.0050, upper bound −0.00004). But the precision rule could not be met within the time cap, the memory + broad layer is inconclusive, and there is no multiplicity correction |
| Where the camera sees and the sonar does not, the optical system is better (P3) | yes | yes | yes | yes; +0.105 |
| Where neither has seen, the acoustic completion is better (P4) | yes | yes | yes | yes on object pixels (−0.196); the camera is better on free pixels (+0.020) |
| Over each object's whole box, the optical system is better | yes | yes | yes | supported at the nominal pair as a secondary contrast (+0.039; object +0.049, free +0.033); inconclusive at high turbidity with clean or standard sonar |
| High turbidity costs the camera most in its memory and prior regions | yes | yes | yes | supported as secondary contrasts |
| The camera's advantage grows with range from the sonar (C5) | yes | yes | yes | supported as a secondary contrast (+0.008) |
| Which modality is better overall | — | — | — | not asked: no overall verdict, by the frozen wording rule |
