# Stage 9 research snapshot, for the transition to Stage 10

This file is the hand-over from Stage 9 to Stage 10. It says what exists, how to reproduce it, what is frozen, how to
call the integrated engine on new data, and what the evidence leaves open. The results and their claims are in
[`README.md`](README.md); the frozen design is in [`PROTOCOL.md`](PROTOCOL.md).

## What Stage 9 leaves behind

| study | where | status |
|---|---|---|
| 9.1 multimodal fusion baselines (FusionNet, late fusion of the frozen arbiters) | `research/stage_9_1/` | complete: run verified |
| 9.2 shared latent world representation (SharedLatentNet) | `research/stage_9_2/` | complete: run verified |
| 9.3–9.8 the integrated world model (arbitration, explicit hypotheses, imagination, cross-modal belief revision, active perception, bounded scaling) | `research/stage_9_integrated/` | complete: test run verified; training executed, not verified |

The living Stage 9 documents are `research/stage_9/ROADMAP.md` (the designs, with dated amendments) and
`research/stage_9/PROGRESS.md` (the log).

## Environment

- **Machine:** MacBook Pro, Apple M4 Pro, macOS 27.2.1 (arm64).
- **Python** 3.12.12 in `.venv`, with numpy 2.5.5, torch 2.15.0 (MPS) and matplotlib 3.11.2. There is no lock file;
  these versions are recorded here and in each run's `run_record.json`.
- **Training only:** Modal, one NVIDIA L4 per call (Python 3.12.10, torch 2.15.0+cu132, CUDA 13.2, TF32 and cuDNN
  autotuning on), recorded in each training run's `training_environment.json`. Retraining needs the Modal CLI, logged
  in by the user; nothing else does.
- **Determinism:** the engine's arrays replay bit for bit on the Mac (the trunk runs on the CPU in the evaluation). The
  baselines' networks run on MPS and replay within a relative difference of 10⁻⁶. GPU training is not bit-reproducible
  (see "Known defects").

## Frozen artifacts and their hashes

Every Stage 7–9.2 file is protected by `research/stage_9/protected_sha256_before_stage_9_integrated.json` (sha256
`f6016c6b…`), and every campaign verify checks that none changed.

| artifact | sha256 | frozen |
|---|---|---|
| `research/stage_9_integrated/training_protocol.json` | `b3ecf5b8…` | before any trunk training |
| `research/stage_9_integrated/protocol_v2.json` | `8e2cd134…` | 06:47:19 EST on 2026-12-08, after Amendment 1, the third power pilot and its verify, and before the test run |
| `research/stage_9_integrated/AMENDMENT_1.md` | `2bab0c64…` (its first 16,775 bytes) | the same moment; dated notes are only appended after those bytes |
| `research/stage_9_integrated/PROTOCOL.md` | `ad841206…` | at the first freeze, and unchanged since; read with the amendment |
| `results/stage_9_integrated/20261208_calibration_v3/calibration.json` | `9ea2adb2…` | pinned by `protocol_v2.json` |
| `results/stage_9_integrated/20261208_calibration_v3/sonar_tables.npz` | `c43f3698…` | pinned by `protocol_v2.json` (bit-identical to v2's) |
| `results/stage_9_integrated/pilot_20261208_c/pilot.json` | `51c45ebc…` | pinned by `protocol_v2.json` |
| the engine's trunk (the second final seed of `TRUNK_SEEDS_9_INT`, in `results/stage_9_integrated/20261208_final_v1/training/checkpoints/`) | `5a001057…` | pinned by `protocol_v2.json`, with the other two final seeds and the four 9.8 arms |
| `results/stage_9_integrated/20261208_integrated_test_v2/artifact_sha256.json` | `321f3983…` | written by the test run at 08:17:25 EST; it lists every artifact's hash, among them `summary.json` (`7478b638…`) and `settings_used.json` (`8e2cd134…`, equal to `protocol_v2.json`) |

**Superseded and kept** (Amendment 1, section 7):
- **`protocol.json`** (`21042712…`): the first freeze, at 04:37:14 EST. Its single run stopped on an empty camera-only
  support and wrote no result (`results/stage_9_integrated/20261208_integrated_test_v1/`, the failure record).
- **Calibration v2** (`calibration.json` `5c058ac3…`): fitted with the pre-fix engine, so `check_inputs` refuses it.
- **The pilots `pilot_20261208` and `pilot_20261208_b`:** they give the same results as pilot c, apart from the records
  added since.
- **The demo `demo_20261208`:** superseded by `demo_20261208_b`.

`protocol_v2.json` also pins the analysis code: `src/underwater_world_belief.py`, `src/underwater_world_sensors.py`,
`src/underwater_world_arbitration.py`, `src/underwater_world_trunk.py`, `experiments/stage_9_integrated.py` and
`experiments/stage_9_integrated_train.py`. Building the settings re-checks the training code (those two files and
`experiments/stage_9_integrated_modal.py`) against the training protocol's pins.

**Never edit** a pinned file: an edit breaks every campaign verify. A later stage that needs a change copies the code
into a new module. Likewise `experiments/stage_9_2_modal.py` and every earlier frozen script.

## Reproduce

From the repository root, on the Mac:

```sh
PYTHONPATH=src:. .venv/bin/python -m unittest tests.test_stage_9_integrated
.venv/bin/python experiments/stage_9_integrated.py --verify results/stage_9_integrated/pilot_20261208_c
.venv/bin/python experiments/stage_9_integrated.py --verify results/stage_9_integrated/20261208_integrated_test_v2
.venv/bin/python experiments/stage_9_integrated_train.py --verify results/stage_9_integrated/20261208_final_v1
.venv/bin/python experiments/stage_9_integrated_train.py --verify results/stage_9_integrated/20261208_sweep_v1
zsh research/stage_9_integrated/run_all_verifies.sh research/stage_9_integrated/final_checks.log results/stage_9_integrated/20261208_integrated_test_v2
```

- **The two training verifies exit 1, as recorded:** their last check, the re-score tolerance, fails (see "Known
  defects"). Every other check in them passes.
- **The last command** chains every unit test and every `--verify` from Stage 7 through 9.2 before the campaign's own
  (about 2.5 h on the Mac). `--skip-earlier` runs the campaign's checks only. On 2026-12-08 every verify gave its
  recorded result, and 427 of 428 unit tests passed (see "Known defects"). The script's own exit code is that of its
  last `grep`, not of the checks, so read its lines.
- **The figures, the post hoc descriptions and the demo** (fast; none touches a verified folder):

  ```sh
  .venv/bin/python experiments/stage_9_integrated_figures.py --run results/stage_9_integrated/20261208_integrated_test_v2 --output research/stage_9_integrated/figures
  .venv/bin/python experiments/stage_9_integrated_post_hoc.py results/stage_9_integrated/20261208_integrated_test_v2
  .venv/bin/python experiments/stage_9_integrated_demo.py --output results/stage_9_integrated/<new demo folder>
  ```

- **`--smoke` is refused** (Amendment 1, section 8). Its calibration predates the empty-support fix, and
  `check_inputs` compares engine hashes in every mode. The unit tests still load that calibration directly.

- **Rerunning the test** (`--output` into a new folder) regenerates every scene from the pinned seeds; it took about
  89 minutes on the Mac with 8 workers. Retraining needs Modal and the staged inputs
  (`experiments/stage_9_integrated_train.py --stage-inputs`), under a new budget.

## Calling the engine on new data

The engine's interface is public observations in, beliefs out. On the simulator it is driven by
`experiments/stage_9_integrated.py`; the pieces are:

1. **Load:** `sequence_init(calibration_run, trunk_path)` loads the calibration (temperatures, noise floor, margin prior,
   sonar tables, reliability model) and the trunk.
2. **Observations** (`src/underwater_world_belief.py` `Observations`): camera frames `[T, 64, 64, 3]`, validity masks
   `[T, 64, 64]` (a missing frame has an all-false mask), sonar features `[T, 64, 64, 3]` (the mean, max and min
   channels of `sonar_features`), which pings are present `[T]`, and each ping's pose. `set_ping` places a ping chosen
   online.
3. **Trunk passes:** `trunk_passes(model, encodings)` runs the trunk once per presence pattern; `trunk_view(passes,
   name, t)` gives the view a step may read (the trunk must have seen any camera frame whose evidence is read).
4. **Belief:** `Belief(sensors, calibration, mode)` with mode `full`, `current` or `belief_state`. Each step calls
   `belief.observe(obs, arrivals, trunk)` with the arriving `("camera" | "sonar", t)` keys; `stream(...)` does this frame
   by frame.
5. **Read out:**
   - `occupancy_map(obs, t)`: the posterior occupancy
   - `top_rows(obs, count)`: the leading hypotheses and their weights
   - `forecast(obs, frames, now, count, frozen)`: the predicted future occupancy, camera frames and sonar bins
   - `choose_pose(obs, t, count, order)`: the next ping's pose by expected information
   - `mark_lineage()` and `lineage_trace(obs)`: whether a held belief was revised or replaced
   - `inject(other, obs_other)`: replace the support by another belief's (the wrong-belief test)
   - the per-step records: the surprise, unweighted and reliability-weighted, and the reliabilities

**What is specific to the simulator,** and must be replaced or refitted for real sensors:
- **The camera model** assumes linear image formation on a 64 × 64 grid, a Gaussian blur, a strip occluder visible in
  the validity mask, and independent pixel noise.
- **The sonar engine** reproduces the simulator's 2D fan geometry and first hits exactly (`first_hits`, `SonarConfig`).
  Real sonar needs a beam-pattern forward model; the intensity table must be refitted on real returns.
- **The hypothesis space** is one rigid object translating at constant velocity, reflected at the canvas limits, with
  three fixed sonar poses. Rotation, deformation, several objects and a moving platform are outside it.
- **The calibration** (temperatures, noise floor, reliability model) is fitted on simulator episodes, and the trunk is
  trained on them. Both must be refitted.

## Capabilities and limitations, from the test

From the verified test run, in the simulator. The full numbers, with their contrasts, regions and intervals, are in
[`README.md`](README.md).

**What the engine can do:**
- **Revise a wrong belief formed from one sensor when the other arrives, in both directions.** On exact metamers the
  error on the difference pixels falls from 0.374 to 0.110 (camera wrong) and from 0.376 to 0.0046 (sonar wrong).
- **Flag the disfavoured member when the camera was wrong.** By kind, 0.83 of the camera pairs.
- **Keep the evidence of early pings to the last frame** (R5), which no learned network here does.
- **Recover from an injected wrong belief.** It ends 0.0013 worse than from a right one, by building new hypotheses.
- **Forecast occupancy, camera frames and sonar bins** better than frozen positions at every horizon.
- **Reconstruct more accurately over every frame than every Stage 7–9.2 baseline.** This is not like for like: the
  engine uses the simulator's motion rule and sensor models fitted on its training episodes.

**What it cannot do, or what was not shown:**
- **Keep indistinguishable alternatives open.** On double metamers it puts about 0.20 on the difference pixels, where
  0.5 is optimal, and never holds both completions with mass ≥ 0.01.
- **Flag the disfavoured member when the sonar was wrong.** By kind, 0.56 [0.44, 0.69].
- **Show that a doubly ambiguous reveal does no harm.** R3's interval allows harm up to 0.010.
- **Choose sonar poses better than round robin or random.**
- **Resist a conflicting camera.** One costs 0.139 in box Brier, and arbitration does not catch it.
- **Revise mainly by editing.** About a third of revisions end outside the held lineage, and recovery from a wrong
  belief is rebuilding.

## Known defects and open problems

- **One earlier unit test fails, permanently:** Stage 9.1's strict seed scan
  (`test_no_earlier_seed_inside_identifiers_of_stage_9_1_files`) exempts only 9.1's own protected snapshot. So it flags
  every later snapshot written into `research/stage_9/`: Stage 9.2's and this campaign's, which list six Stage 6
  checkpoint names that carry a seed. It has failed since Stage 9.2 (the README, disclosure 17). It cannot be fixed in
  place: the test is protected by the 9.2 and 9.3–9.8 snapshots, and both verifies fail on any changed protected file.
  **For Stage 10:** write the protected snapshot outside `research/stage_9/`, for example in `research/stage_10/`. The
  scan reads only 9.1's own folders, so that adds no hit.
- **The training verify fails its re-score tolerance** (10⁻⁴, copied from Stage 9.2). The head-score term has an argmin
  target that flips under any arithmetic difference; every continuous term replays within 7.6 × 10⁻⁶. A later stage
  should pin a tolerance per term, or score the heads with a continuous surrogate.
- **The sonar likelihood is misspecified.** An independent-pixel table over hard region codes cannot represent returns
  that spread in front of the surface and into the shadow; on validation episodes a wrong hypothesis outscores the
  truth in most episodes. One bounded fix failed its pre-written criterion and was reverted.
- **Both temperatures sit at the calibration grid's ceiling** (τ_c 2,700, τ_s 540): the per-pixel independence of both
  sensor models overcounts evidence. Correlated noise models are the obvious next step.
- **The camera cross-consistency feature** is 0 outside `full` mode, so arbitration in `current`, `belief_state` and
  injected cells rests on the self-consistency features, out of its fitted distribution.
- **Three gaps in the unit tests:** fault injection, the active run's use of the chosen pose's table, and the
  arbitration's false-alarm rate on fault-free data.
- **Empty supports are a convention, not a model.** A belief with no hypothesis predicts the empty scene (Amendment 1).
  Hypotheses are proposed only from a trunk pass whose evidence anchors a frame, and that leaves some beliefs empty:
  - **Camera-metamer commits:** where the camera never anchors, the commit is empty. The sonar's reveals then build the
    belief from none. This happened in a quarter of the pilots' camera pairs, and in 3.1% of the test's (5.5% of the
    double-metamer commits).
  - **The sonar-led active runs (`camera_first3`):** their trunk pass reads the camera only. Where its three frames
    never anchor, no ping adds a hypothesis, for every policy alike. This happened in about a fifth of the pilots'
    sequences, and in 9.0% of the test's.
  - **A later stage could** let the active runs propose from the sonar too.
- **`--smoke` is refused** until a new smoke calibration exists (a changed runner constant, so a new protocol).

**Open problems from the results:**
- **Representing ambiguity.** The proposals rarely contain both completions of a double metamer, and pruning keeps
  only what is proposed. A later stage could propose the completions a hidden region allows, or carry an explicit
  mixture over unseen pixels.
- **Detection when the sonar is wrong.** The discrepancy separates the members of a sonar pair barely better than
  chance, though revision succeeds there.
- **Separating memory from the sonar model.** The engine-over-trunk retention gap confounds the explicit memory with
  the known sonar model. A cell that runs the early-pings pattern with current-step evidence only would separate them.
- **Acoustic memory in learned networks** stays unsolved. Capacity, latent resolution and training length did not
  produce it.
- **Scaling claims need more seeds.** On the test, the three final seeds of the wide arm average 0.0229, and the sweep's
  one wide seed scores 0.0183. That gap is about as large as the one between the wide and original arms (0.0183 against
  0.0238).
- **Active perception.** Eig equals round robin here. Next steps are the exact mutual information instead of a bound,
  proposals from the sonar in the active runs, and a budget at which pose choice matters.
- **Conflicting inputs.** Arbitration was fitted on faults only. Conflicts between plausible inputs need features or
  training of their own.
