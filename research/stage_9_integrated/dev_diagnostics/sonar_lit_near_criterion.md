# Pre-stated acceptance criterion: the `lit_near` sonar likelihood code (written before the variant was run)

**Date:** 2026-12-08, before any variant result existed. Validation episodes only; no test data exist.

**What was found** (PRIVILEGED development diagnostics on validation episodes 0–15, full calibration
`20261208_calibration_v1`; files in this folder, tag `calibration_v1`):
- **Camera:** the true hypothesis ranks first by the untempered camera log-likelihood in 16 of 16 episodes, in the
  joint and the camera-only protocol. The truth is missing from the engine's final support in 37.5% (joint) and 56%
  (camera only) of episodes.
- **Sonar:** some other hypothesis in the support beats the truth by the untempered sonar log-likelihood in 75% (joint)
  and 94% (sonar only) of episodes, by a median of 34 and 47 nats. The truth is never in the sonar-only support.
- **Why:** the sonar tables are misspecified at the true geometry. On real pings with the truth's own region codes, lit
  pixels within 2 pixels (Chebyshev) of an observed pixel are 2.91 nats per pixel less likely than the table expects.
  Lit pixels farther away are 0.034 nats less likely; observed +0.039, mixed −0.11 and shadow +0.034. The beam spreads
  returns into the lit pixels next to the surface, and the single "lit" distribution is fitted mostly on far pixels.
  The winning wrong hypotheses gain by moving region boundaries onto those pixels.
- **Not a registration bug:** the best wrong hypothesis's centroid offset from the truth has no consistent direction
  (rows positive in 7 of 16 sonar-only episodes, columns in 4 of 16; small in the joint protocol).

**The one bounded change:** a sixth likelihood code, `lit_near`. It covers lit pixels within Chebyshev distance 2 of a
pixel the same hypothesis codes observed. It is a function of the hypothesis's own region codes, which are a function
of its first hits only, so exact sonar metamers keep bit-identical likelihoods. The tables become P(bin | code, range
band) over six codes, refitted on the same training episodes only. Every use of the table maps codes the same way:
the likelihood, the arbitration's fit z, the forecast and the pose-information distances.

**Acceptance criterion,** measured on validation episodes 48–63 (outside the calibration's 0–47), sonar-only protocol:
- **Configurations compared:** the current tables against the `lit_near` tables, both with the temperatures, floor and
  prior of `20261208_calibration_v1`. The criterion uses untempered likelihoods, so it does not depend on the
  temperatures; the support does.
- **Adopt if both hold:**
  1. the median (best other − truth) untempered sonar log-likelihood gap at least halves
  2. the share of episodes where the truth ranks first rises by at least 0.25 (absolute)
- **Otherwise:** revert, and disclose the misspecification as a limitation.
- **Either way:** the full calibration is re-run once with the adopted model. The pins patch already forces this.

## Outcome (2026-12-08, written after the variant run): not adopted, reverted

**Measured as stated,** validation episodes 48–63, sonar-only protocol, the temperatures, floor and prior of
`20261208_calibration_v1` for both tables (`truth-rank_calibration_v1_val48.json`, `truth-rank_lit_near_val48.json`):

| measure | current tables | `lit_near` tables | required | met |
|---|---|---|---|---|
| median (best other − truth) untempered sonar gap | 44.8 nats | 35.8 nats (× 0.80) | at most × 0.5 | no |
| share of episodes with the truth ranked first | 0.125 | 0.1875 (+0.0625) | at least +0.25 | no |

**Decision:** reverted. The model keeps the five region codes. The variant's tables, the copied calibration record and
the three scripts that built and ran it are kept in `lit_near_variant_calibration/`. The variant ran from a scratch
copy of the repository, never from the repository's own source files.

**A caveat on the second measure,** found while reading the episodes:
- "Ranked first" counts hypotheses whose likelihood is strictly higher than the truth's.
- Some hypotheses in the support have the same codes as the truth in every ping. They tie the truth up to
  floating-point summation, with gaps of about 10⁻¹¹ nats, so the strict count scores some exact ties as losses.
- Counting gaps of at most 10⁻⁶ nats as ties gives 0.25 for both tables. The decision is the same either way.

**Secondary effects** (not part of the criterion):
- **Joint protocol:** the truth-first share fell from 0.27 to 0.07, and the median gap rose from 18.4 to 35.0 nats.
- **Box scores:** barely moved.
  - sonar only: box Brier 0.0460 → 0.0466, log score −0.151 → −0.151
  - joint: box Brier 0.0058 → 0.0057

**What the diagnostics show** (`sonar-fit_*_val48.json`, `sonar-decomp_*_val48.json`):
- **The targeted error was fixed.** At the true geometry, lit pixels near the surface went from 2.84 nats per pixel
  less likely than expected to 0.02.
- **The far lit pixels got worse,** from 0.06 to 0.11 nats per pixel less likely than expected, and the per-ping fit z
  fell (median −6.3 → −7.4).
- **The wrong hypotheses' gains moved.** The largest source with the current tables, lit → observed (4.1 nats per
  pixel), left the top five. Wrong hypotheses now gain mostly where the truth codes acoustic shadow: shadow → mixed,
  shadow → observed and shadow → lit.
- **Reading:** returns spread in front of the surface and into the shadow behind it. An independent-pixel table over
  hard region codes cannot represent that spread, whatever one extra code does. A forward model of the beam pattern
  would be needed, which is outside this one bounded change.

**Disclosed as a limitation:**
- In most validation episodes, the engine's sonar likelihood prefers a wrong hypothesis to the truth.
- The calibrated sonar temperature, 540, sits on the grid's upper edge after three extension rounds, so the sonar's
  weight in the engine is correspondingly small.
