<div align="center">

<h1><img src="readme-assets/open-sea-mark.svg" alt="" width="56" align="absmiddle" /> Open-Sea</h1>

A world model for underwater robots: it predicts what its camera and sonar should register next, and revises its belief when the evidence disagrees.

<p><em>Imagination proposes explanations; it must not fabricate evidence to confirm them.</em><br />
<sub>Ten stages, from synthetic shapes to a piloted ROV's real camera and imaging sonar, with the negative results kept.</sub></p>

<p>
<a href="../LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue?style=flat-square" alt="License: MIT" /></a>
<a href="https://github.com/chasemetoyer/Open-Sea-World-Model/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/chasemetoyer/Open-Sea-World-Model/ci.yml?branch=main&style=flat-square&label=CI" alt="CI status" /></a>
<img src="https://img.shields.io/badge/python-3.12-lightgrey?style=flat-square" alt="Python 3.12" />
<img src="https://img.shields.io/badge/status-research%20code-orange?style=flat-square" alt="Status: research code" />
</p>

<p><img src="readme-assets/stage-9-belief-revision.png" alt="Two rows of four panels from the Stage 9 simulator: a committed belief, what it predicts the other sensor will register, what that sensor registers, and the revised belief" width="760" /></p>
<p><sub>Stage 9, in the simulator. Top: a belief formed from the camera predicts the sonar's returns, the actual returns disagree, and the belief is revised. Bottom: the same with the sensors' roles swapped.</sub></p>

<hr />

<p>Open-Sea keeps an explicit belief about the scene in front of a vehicle: several competing hypotheses, each with a weight. It predicts what each sensor should register next, compares the prediction with what arrives, and revises the belief. Stages 1–9 built and tested that loop in simulators. Stage 10 is its first contact with real recordings: a piloted ROV's video camera and forward-looking imaging sonar, from the public SOVIS dataset.</p>

<p><a href="#get-started"><b>Get started</b></a> · <a href="#how-it-works">How it works</a> · <a href="#where-it-stands">Where it stands</a> · <a href="#documentation">Documentation</a> · <a href="../CONTRIBUTING.md">Contributing</a></p>

<p><sub>Python 3.12 · tested on macOS with Apple silicon · Stage 10 runs in the cloud, on your own Modal account</sub></p>

</div>

## Get started

The repository keeps every stage's code, protocols and results, so a clone downloads about 650 MB and
checks out about 1.1 GB. It needs Python 3.12 and has been tested only on macOS with Apple silicon,
where PyTorch 2.15.0 needs macOS 14 or later. [`requirements.txt`](../requirements.txt) pins the
package versions that the runs recorded.

```sh
git clone https://github.com/chasemetoyer/Open-Sea-World-Model.git
cd Open-Sea-World-Model
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/run_tests.py
```

`scripts/run_tests.py` does what CI does. It checks every Stage 1–9 file against the hash recorded
before Stage 10 began, runs the unit-test suite (479 tests, about 12 minutes on an M4 Pro), and then
runs the [known failures](#known-issues) on their own, so that a new failure stands out. CI also sets
`OPEN_SEA_CPU_ONLY=1`, which keeps PyTorch off the Apple GPU to lower the suite's peak memory; on an M4 Pro
the suite then takes about 27 minutes.

<details>
<summary>Run Stage 10 yourself (cloud, paid)</summary>

Stage 10 runs only on Modal, under your own account, and its jobs cost money. Its recordings (about
32 GB) stream from Hugging Face straight into a Modal Volume, and nothing large is written to your
machine. The launchers in `experiments/stage_10_modal.py` record every job in a cost ledger and refuse
a launch that would push the projected total past the cap set in `experiments/stage_10.py`. The stage
as reported cost about $8.15 of CPU time, with no GPU.

The demonstration is a password-protected web app. To deploy your own, create a Modal Secret named
`open-sea-stage-10-demo` with the keys `DEMO_USER` and `DEMO_PASSWORD`. The report,
[`research/stage_10/README.md`](../research/stage_10/README.md), describes every step, and
[`MANIFEST.md`](../research/stage_10/MANIFEST.md) lists each dive and its role.

</details>

## How it works

**Two sensors that see complementary halves of the scene.** The camera measures direction and height
in the image, but not distance, and underwater its range is often a few metres. The sonar measures
direction and distance, but not height within its beam, and its images are noisy. A model that carries
information between them could keep a coherent picture through a dropout, murky water or a noisy ping.

**A belief made of hypotheses.** The engine keeps several competing scene hypotheses (in Stage 10, a
seabed-like surface, compact objects, and regions marked unknown) and weighs them on one shared record
of evidence. It revises by reweighting, editing, replacing or rebuilding hypotheses, and records which
operation won. Every geometric quantity is labelled measured or inferred.

**On real data, predictions are measurement events, not images.** In Stage 10, each sonar ping and
camera frame becomes events on a coarse grid, through fixed functions with no fitted model: strong
sonar returns by direction and distance, and textured image regions by direction and image band. The
engine imagines what each sensor should register next, and it is scored only against what the sensors
then record. Its own predictions are never used as ground truth.

**Evidence that is hard to bend.** From Stage 7.2 on, each study hashes every earlier file before its
single run, works to its own frozen protocol and fresh test seed, and evaluates its test data exactly
once, and a separate verification re-checks the result. In Stage 10, each mismatched control stream is
matched on sonar settings, motion, depth, tilt and background, and every result is reported per dive
next to the pooled estimate. Null and negative results stay in the reports.

## Where it stands

Each stage's status comes from checks that were actually run. Its report gives the details and the
caveats.

| Stage | What it asks | Status |
| --- | --- | --- |
| 1–4 | Synthetic shapes under occlusion and noise: Bayesian belief revision, information-driven active perception, neural observation prediction, recurrent beliefs and causal interventions on them | Exploratory: single-seed neural runs, preliminary findings within the simulator |
| 5–6 | Learned generative imagination (a CVAE, regeneration, learned and structural priors) and dynamic world models | Seven findings audited against saved artifacts in Stage 7: all supported, with qualifiers. A learned prior suppresses unfamiliar truth |
| 7 | Generative perception in a simulated underwater optical world: reconstruction, imagination, forecasting, belief revision, unfamiliar objects | Complete and verified (7.1–7.7E). Imagination works where the hypothesis space is right; the dominant failure is "cannot generate" |
| 8 | A simulated forward-looking sonar on the same world: perception, memory, imagination, and optical against acoustic | Complete and verified (8.1–8.5), with mixed verdicts: in 8.4, R1 and R5 are supported and R2–R4 contradicted |
| 9 | Fusion and cross-modal belief revision, in simulation | Complete. Either sensor corrects a wrong belief committed from the other (9.6); indistinguishable alternatives aren't kept open (negative); active perception not supported; the 9.8 training is executed, not verified |
| 10.1–10.3 | The first real data: SOVIS camera and imaging sonar, cloud-only, one confirmatory run on six sealed test dives | Memory and revision supported against the engine's own ablations; no camera→sonar transfer detected; simple baselines win in places; 118 of 133 jobs re-ran identically |

**Stage 10, on real recordings.** One run on six sealed test dives from three sites (234 five-second
clips). Gains are in bits per grid cell, and effects count from 0.002 upward.

- **Memory helps on every test dive long enough to score** (five of six). After a 2-s blackout of
  either sensor, the engine predicts the first returning ping (+0.40) and frame (+0.068) better than the
  same engine without memory.
- **Revising beats rebuilding.** Revising one belief continuously forecasts both sensors 0–2 s ahead
  better than rebuilding it from the latest ping and frame (sonar +0.25, camera +0.043, on the three
  dives with measured clock offsets). There are two exceptions: one dive for the sonar, and calm
  stretches for the camera.
- **No transfer from camera to sonar was detected.** The true camera stream predicted the withheld
  sonar no better than a carefully matched stream from elsewhere (+0.00003, interval −0.0018 to
  +0.0017). Effects up to about the 0.002 threshold can't be excluded.
- **Simple baselines win in places.** On the dive that supplies most of the measured-offset clips,
  repeating the last sonar ping forecasts 1–2 s ahead better than the engine (by 0.70). A grid model
  with no scene structure forecasts the camera slightly better (by 0.020).
- **Where the transfer stops.** In a follow-up diagnostic on the two development dives (post hoc), the
  largest shortfall is within each sensor. A flexible predictor given only a sensor's own history
  predicts withheld sonar pings better than the engine by 0.073 bits per cell, and withheld camera
  frames by 0.038 ([`BOTTLENECK.md`](../research/stage_10/BOTTLENECK.md)).

These results come from six dives at three sites, and the measured-offset results rest mostly on one
dive. They describe these recordings, not the ocean at large. The plain-language summary is
[`OUTREACH.md`](../research/stage_10/OUTREACH.md).

<details>
<summary>Stage 10's confirmatory primaries, pooled and per dive</summary>

<p><img src="../research/stage_10/figures/primaries.png" alt="Stage 10's five confirmatory primaries with 95% bootstrap intervals, pooled and for each test dive" width="640" /></p>
<p><sub>All nine Stage 10 figures are in <a href="../research/stage_10/figures/"><code>research/stage_10/figures/</code></a>, drawn from numerical summaries only.</sub></p>

</details>

### Known issues

- **Four unit tests don't pass on a fresh clone.** `scripts/run_tests.py` runs them apart from the rest
  and reports each one.
  - Two are permanent, disclosed seed-scan failures. Stage 9.1's strict scan flags later protected
    snapshots ([disclosure 17](../research/stage_9_integrated/README.md)). Stage 10's scan flags two
    numbers in `results/stage_10/confirm_v1_summary.json` that equal earlier seeds, although neither is
    a seed (Disclosures, in the [Stage 10 report](../research/stage_10/README.md)). The frozen tests are
    left unchanged.
  - Two need 13 model files in `checkpoints/`, which `.gitignore` keeps out of the repository. They are
    Stage 10's protected-files test, whose snapshot hashes those files, and one Stage 6 test that loads
    one of them. Stage 4–6 scripts that load these models need them retrained first.
- **Not every run verified.** Stage 9's training is executed, not verified. Stage 10's re-run matched
  118 of 133 jobs bit for bit; the other 15 ran on a different CPU instruction set.
- **Only macOS on Apple silicon is tested.** Floating-point results may differ elsewhere.
- **The root `readme.md` is the project's original Stage 1 description.** It is kept byte for byte,
  because the integrity snapshot hashes it. This page replaces it on GitHub.

## Repository layout

```text
src/           the simulators, models and engines; realsea_*.py is Stage 10's
experiments/   one script per study; *_modal.py launch the cloud jobs
tests/         the unit tests, one file per stage
research/      per stage: the plan, the frozen protocol, the decisions and the report
results/       every run's outputs and logs, committed as produced
data/          the out-of-distribution test set that Stage 5 used
scripts/       the test runner that CI uses
```

## Documentation

| Read | For |
| --- | --- |
| [`research/progress_through_stage_4.md`](../research/progress_through_stage_4.md) | Stages 1–4, and the plan for Stage 5 |
| [`research/stage_7/PROGRESS.md`](../research/stage_7/PROGRESS.md) | The audit of the Stage 5–6 findings, and the Stage 7 log |
| [`research/stages_6_4b_6_7/README.md`](../research/stages_6_4b_6_7/README.md) | Stages 6.4B–6.7 |
| [`research/stage_7/STAGE_7_REPORT.md`](../research/stage_7/STAGE_7_REPORT.md) | Stage 7, consolidated |
| [`research/stage_8/PROGRESS.md`](../research/stage_8/PROGRESS.md) | Stage 8, with each study's report in `research/stage_8_*/` |
| [`research/stage_9/PROGRESS.md`](../research/stage_9/PROGRESS.md) | Stage 9, with the integrated campaign in [`research/stage_9_integrated/README.md`](../research/stage_9_integrated/README.md) |
| [`research/stage_10/README.md`](../research/stage_10/README.md) | Stage 10, the full report, with its frozen [`PROTOCOL.md`](../research/stage_10/PROTOCOL.md) and proposed next steps in [`ROADMAP.md`](../research/stage_10/ROADMAP.md) |
| [`research/hypothesis.md`](../research/hypothesis.md) | The original research questions (Stage 1) |

## Contributing

Issues and pull requests are welcome. [CONTRIBUTING.md](../CONTRIBUTING.md) covers the setup, the tests
and the project's rules, chief among them: never report a result that wasn't actually measured, and
never edit a frozen file. To report a security problem privately, see [SECURITY.md](../SECURITY.md).

## Acknowledgements

- [SOVIS](https://huggingface.co/datasets/weitung1121/SOVIS), the sonar-visual dataset by Weitung
  Chen, Phil Tinn, Per Gunnar Auran, Martin Ludvigsen and Peter Halland Haro (CC BY-SA 4.0), whose
  recordings Stage 10 uses.
- [NumPy](https://numpy.org), [PyTorch](https://pytorch.org), [Matplotlib](https://matplotlib.org)
  and [Pillow](https://python-pillow.org); in the cloud, [PyArrow](https://arrow.apache.org),
  [huggingface_hub](https://github.com/huggingface/huggingface_hub),
  [LightGBM](https://github.com/microsoft/LightGBM) and [Playwright](https://playwright.dev).

## Citation

If you use Open-Sea in your research, please cite it with the metadata in
[CITATION.cff](../CITATION.cff) (GitHub's "Cite this repository" button). If you use Stage 10, please
cite SOVIS as well.

## License

[MIT](../LICENSE). Material from SOVIS keeps its CC BY-SA 4.0 license, as
[THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) describes.
