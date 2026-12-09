# Stage 10 roadmap: from the first real-data prototype towards a field world model

**Status:** Stages 10.1–10.3 complete (2026-12-08). The confirmatory run's verification reproduced 118 of 133 jobs
exactly; the other 15 differed across CPU instruction sets (see the README's "Integrity"). Stage 10.4 onward is **not
authorized**.
Everything below is a proposal for the user's decision. Nothing here has been started.

The report is [`README.md`](README.md); the frozen protocol is [`PROTOCOL.md`](PROTOCOL.md); the decisions behind every
number are in [`DECISIONS.md`](DECISIONS.md).

## Where Stages 10.1–10.3 leave the project

- **Cross-modal prediction (P2): no camera→sonar transfer was detected** on the measured-sync dives (+0.00003 bits per
  cell, 95% interval [−0.0018, +0.0017]). Effects up to about the 0.002 floor are not excluded.
- **Retention (P3): memory helps on every test dive that yields clips** (five of the six). After a 2-s dropout it
  improves the first returning ping (+0.40) and frame (+0.068), against the same engine without memory.
- **Revision (P4): continuous revision beats rebuilding the belief** from the latest ping and frame on the
  measured-sync dives (sonar +0.25, camera +0.043). The exceptions are one dive for the sonar and the low-motion
  stratum for the camera.
- **Against simple baselines, the engine loses in places.** Persistence forecasts the sonar better, with an interval
  excluding 0, on two of the five scored test dives (by 0.70 bits per cell on `11-16-02`), although the engine beat it
  on both development dives. The structure-free grid forecasts the camera better (−0.020).
- **Sonar→camera (P1) could not be tested as a primary:** the camera's texture events failed the fish validity gate.

What exists now, whatever the confirmatory answers:
- **Ingestion.** SOVIS v1.0.0 is read into ping-keyed evidence on a cloud volume. Each ping enters the evidence once,
  duplicate images are merged, and a partition guard refuses sealed reads outside confirmatory mode.
- **Measurement.** Fixed event functions for both sensors, with fitted three-class emission models (A2 for the sonar,
  C2 for the camera) and a fitted, weak link between the sonar's altitude and the camera's image band.
- **The engine.** A generative belief with explicit structural hypotheses, an unknown state, lineage, regeneration and
  persistent evidence memory. It predicts measurement events, not images. One run of it on real data with its
  forecast and delivery probes takes 2.4–2.8 s of one CPU core per recorded second.
- **The evaluation.** A frozen protocol, covariate-matched partners, synchronization and motion strata, per-dive
  reporting, a run-level sensitivity bootstrap, and a verification that re-runs every job on fresh containers and
  compares its tables exactly (it found 15 of 133 jobs differing across CPU instruction sets).

## What limits it (measured during 10.1–10.3)

1. **Vertical geometry is uncalibrated.** The camera's vertical calibration and the sonar's tilt were never measured.
   The fitted link between the sonar's altitude and the camera band is weak (r = 0.25) and comes from one site (D12).
   So the camera has little vertical information to pass to the sonar.
2. **The camera measurement is a fixed texture statistic.** It tracks seabed texture, but at the grid's cell size it
   does not register the annotated fish (D12). The sonar→camera direction is therefore unvalidated for compact
   structure.
3. **Synchronization is uncertain.** There is no hardware synchronization. The assumed-sync offsets can be off by
   about 0.4 s, and they cover most of the official test pairs.
4. **Ego-motion is only half handled.** Rotation comes from a compass overlay in 1° steps at about 3 Hz; translation is
   measured (median 0.22 m per second on the moving development dive) but not corrected. In the confirmatory run, the
   sonar gains of memory and of continuous revision were larger in the low-motion stratum (P4-sonar +0.43 against
   +0.18), and every gain held under high motion.
5. **The structure prior acts weakly, and not always for the better.** On fitting data, structure changed the
   predictions by about the effect floor, and only where evidence was missing; the best setting sat at the edge of the
   swept range (D12, D14). On the test dives, against the structure-free grid, it helped the sonar forecast (+0.031)
   and hurt the camera's (−0.020).
6. **The data are thin where it matters.** The measured-sync test stratum rests mostly on one dive at one site, and the
   fish annotations are sparse and come from one site.
7. **It is not shown to run in real time.** One run of the integrated engine with its forecast and delivery probes
   takes 2.4–2.8 s of one CPU core per recorded second; the engine was not timed without probes.
8. **No cross-modal transfer was detected (P2).** With a vertical link this weak (1) and camera evidence this coarse
   (2), the camera may carry little that the sonar's own past does not. The run cannot say which limit binds.
9. **The memory may relax too fast for some scenes.** On two test dives, persistence forecasts the sonar 1–2 s ahead
   better than the engine; on both development dives the engine had beaten persistence (+0.09). The fixed 0.5-s
   half-life is the untested suspect (D15 §5).
10. **Its results are not exactly reproducible across hardware.** The verification re-ran every confirmatory job: 15 of
    133 gave different tables, all on hosts without AVX-512 where the stored runs had it (D15 §7).

## Proposed next stages (each needs authorization)

Ordered by how much each would change the answers above, after the confirmatory run (see "Why this order"). Each
keeps the integrity rules: a frozen protocol before any test data are read, fresh seeds, sealed test dives, cloud-only
data and compute, and an explicit cost cap.

| proposal | question | what it needs | evidence that would justify the next step |
|---|---|---|---|
| **10.4 Adaptive memory** | Does an evidence half-life that adapts to how fast each sensor's evidence changes close the gap to persistence without losing the dropout gains? | a decay rule fitted or adapted online, developed on dives where persistence wins (the development dives do not show the gap; the spent test dives do, but can no longer test it) | beats persistence on the dives where it now loses, with P3 intact, then a fresh sealed test |
| **10.5 Vertical calibration** | Can the camera band of a sonar return be predicted well enough to carry information between the sensors? | an in-water calibration recording (a target at known range and depth), or self-calibration from seabed onsets at several sites | a link fitted on development data that predicts held-out bands with a residual well under one band |
| **10.6 Learned camera evidence** | Can frozen visual features register compact structure where the texture statistic does not? | frozen self-supervised image features (deferred in this stage), validated against the fish boxes before any test | the D12 fish gate passed on development data |
| **10.7 Synchronization** | Can the clock offsets be estimated from the data themselves, so that the assumed-sync dives become usable? | cross-sensor event alignment on development dives, kept apart from any test outcome | offsets recovered on the measured-sync development dives within their released values' precision |
| **10.8 More sites** | Do the results hold at other sites, with enough measured-sync clips to test transfer near the floor? | further paired camera–sonar recordings with measured synchronization | a pre-registered test on new sites, powered from the confirmatory run's observed variance |
| **10.9 A richer structure family** | Does structure help beyond the floor once the family is wide enough, without hurting the camera forecast? | more structure types (several surfaces, moving compact objects) and a sweep beyond the current range, on fitting data only | a gain over the structure-free grid well above the floor for both sensors on fitting data |
| **10.10 Ego-translation** | Does correcting translation help at horizons beyond 2 s? | sonar-to-sonar registration of translation, or recordings with a DVL | residual misregistration under one range bin on high-motion development segments at the longer horizons |
| **10.11 Real time** | Can the engine keep pace with the sensors? | profiling and vectorization of the revision step | under 1 s of compute per recorded second |

### Why this order

Whatever comes first, its protocol should pin numpy's and OpenBLAS's instruction-set dispatch in every container, or
pre-register a tolerance for the verification, so that a re-run on other hardware can reproduce the tables (limit 10).

The table was first drafted before the confirmatory run, with vertical calibration first and ego-translation third.
The run moved three items:
- **Adaptive memory comes first.** Losing to persistence by about 0.7 bits per cell on `11-16-02`, in the sonar
  forecast and in sonar retention after a dropout, is the largest measured shortfall, and the fix is small and needs no
  new calibration. It is also the least certain: the explanation is
  untested, and the gap did not appear on the development dives.
- **More measured-sync data moves up.** P2's interval came out 11 times wider than projected, and the measured-sync
  stratum rests mostly on one dive. Asking the cross-modal question again needs either self-estimated offsets that
  make the assumed-sync dives usable (10.7) or new recordings (10.8), and one of 10.5 and 10.6 first, since those are
  the likeliest reasons P2 found nothing.
- **Ego-translation moves down.** The gains of memory and revision held in the high-motion stratum, though smaller
  (P3-sonar +0.33 against +0.52 in low motion; P4-sonar +0.18 against +0.43). That stratum is defined by turning and
  depth change, not by translation, so it does not price translation directly; but up to the 2-s horizons scored here,
  the measured translation stays mostly within one range bin (D4).

### After the bottleneck diagnostic (D16, post hoc, development dives)

[`BOTTLENECK.md`](BOTTLENECK.md) bears on four rows without changing their order. Its numbers come from the two
development dives only.
- **10.4 gains a development-data target.**
  - The engine's single-sensor prediction trails a flexible predictor on the same sensor's history: by 0.073 bits per
    cell for the sonar and 0.038 for the camera.
  - That holds on both development dives, where persistence did not show the gap.
  - So a memory or emission fix can be developed against that predictor without touching test data.
- **10.6 should include more than frozen image features.**
  - The continuous contrast that the binary events threshold carries about three times their cross-modal
    information.
  - Most of it sits at the right bearing and is not resolved by elevation.
  - The engine loses even what its own events carry, because camera evidence reaches the sonar only through the
    structural hypotheses, while each cell's remembered sonar evidence decides its prediction.
  - So a candidate is a cross-modal term in the sonar's per-cell observation model, fed by bearing-registered camera
    features, fitted on training dives and tested on a held-out site.
- **10.5 keeps its place.** The link stays weak on development data (r = 0.20–0.39), and the engine's sonar→camera
  transfer is slightly harmful.
- **10.7 matters for any use of the assumed-sync dives.** The cross-modal information found is time-local: it halves
  when the camera frames come from 0.25 s earlier.

## What would not be worth doing yet

- **Generating images.** The predictions are measurement events. Generating camera images or sonar fans adds
  capacity before the geometry that links the sensors is known.
- **Training a large network end to end.** The data hold no geometric ground truth and few annotations, so a large
  model would mostly learn the dataset's priors. Stage 9's lesson (a privileged oracle bounds what is possible but does
  not show it is identifiable) applies here too.
