"""Integrated Stages 9.3-9.8, part 2 (Mac): calibration, the single confirmatory evaluation, statistics, report, verify.

Usage, from the repository root:
  .venv/bin/python experiments/stage_9_integrated.py --calibrate --output results/stage_9_integrated/<run> [--smoke]
  .venv/bin/python experiments/stage_9_integrated.py --smoke --output results/stage_9_integrated/<smoke run>
  .venv/bin/python experiments/stage_9_integrated.py --pilot --output results/stage_9_integrated/<pilot run>
  .venv/bin/python experiments/stage_9_integrated.py --write-protocol
  .venv/bin/python experiments/stage_9_integrated.py --output results/stage_9_integrated/<test run>
  .venv/bin/python experiments/stage_9_integrated.py --verify results/stage_9_integrated/<run>

The design is in research/stage_9/ROADMAP.md, "Integrated Stages 9.3-9.8"; the frozen protocol in
research/stage_9_integrated/protocol_v2.json. The first freeze, protocol.json, is superseded and kept: its single test
run stopped on an empty camera-only support before any outcome was written (research/stage_9_integrated/AMENDMENT_1.md).

**Inputs of every system: public only.** The engine (src/underwater_world_belief.py) reads the camera frames and validity
masks, the sonar features of each ping at its own pose, the trunk's outputs on those same inputs, and its calibration
(training and validation episodes only). `engine_outputs` receives the public bundle of a sequence and nothing else; the
latent, the true acoustic regions, the fault labels, the Stage 7.7A box categories and the Stage 8.5 bins are in the
evaluator bundle, which only the scoring reads.

**PRIVILEGED** (labelled; never an input): the active-perception oracle, which picks each pose by the true box Brier
after the ping. Its cells carry the label in their names.

**Baselines** (frozen, on the same scenes): FusionNet (9.1, three seeds), 9.1's pooled late fusion of the frozen 7.7E
and 8.4 arbiters, SharedLatentNet (9.2, three seeds) and the trunk alone (this campaign's final seeds; the 9.8 sweep
arms as secondaries).
"""
import argparse
import hashlib
import importlib.metadata
import itertools
import json
from multiprocessing import get_context
from pathlib import Path
import platform
import sys
import time

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import experiments.stage_9_integrated_train as training
from experiments.stage_7_2 import clean_json, log, pick_device, sha, write_json
from experiments.stage_7_7a import DILATION
from experiments.stage_8_4_train import experience, reader_and_alpha
from experiments.stage_8_5 import BINS, RANGE_EDGES_M, bin_index, temporal
from experiments.stage_9_1 import (
    ACOUSTIC, CONFIG, LAST_FRAME, NOMINAL, OPTICAL, POSE, binned, fusion_outputs, metamer_task, public_outputs,
    scene_data as scene_data_9_1, sensor_identical,
)
from experiments.stage_9_1 import evaluation_context as context_9_1
from experiments.stage_9_1 import protocol_settings as protocol_settings_9_1
from experiments.stage_9_1_train import joint_episode_task
from experiments.stage_9_2 import TRAINING_RUN as SHARED_RUN, interval, metamer_set, picks_of, ratio_contrast
from experiments.stage_9_2 import regions_with_classes, shared_paths
from experiments.stage_9_integrated_train import (
    CALIBRATION_FAULT_SEED_9_INT, FAULT_SEED_9_INT, SMOKE_SEEDS_9_INT, TRUNK_SEEDS_9_INT,
)
from src.underwater_benchmark import STEPS
from src.underwater_compositional import ShapeLibrary
from src.underwater_fusion import pack_inputs
from src.underwater_grammar import CANVAS
from src.underwater_memory import pixel_categories
from src.underwater_modality_comparison import range_bands
from src.underwater_multimodal import SONAR_POSES
from src.underwater_shared_latent import load_shared, predict_shared, presence
from src.underwater_sonar import ACOUSTIC_CONDITIONS, AcousticCondition, render_sonar
from src.underwater_sonar_imagination import FAMILIES, grammar_episode, render_grammar_episode
from src.underwater_sonar_perception import LIT, OBSERVED, TRAIN_SEED_8_2, VALIDATION_SEED_8_2, coverage_map
from src.underwater_sonar_perception import sonar_features
from src.underwater_sonar_reference import render_test_sequence
from src.underwater_world_arbitration import (
    CAMERA_FAULTS, DETECTION_THRESHOLD, SONAR_FAULTS, TEST_FAULTS, TRAINING_FAULTS, ReliabilityModel, auroc,
    draw_faults, in_training_range, inject_faults,
)
from src.underwater_world_belief import SOURCES, Belief, Observations, crop, margin_log_prior, place
from src.underwater_world_sensors import (
    CameraModel, SonarEngine, SonarTable, fit_sonar_table, intensity_bins,
)
from src.underwater_world_trunk import load_trunk, predict_trunk

# ----------------------------------------------------------------------------- seeds of the evaluation (fresh; scanned)

TEST_SEED_9_INT = 930300                 # test scenes (draws)
TEST_SHAPES_SEED_9_INT = 930400          # held-out compositions of the test scenes
METAMER_SEED_9_INT = 930500              # metamer draws (test)
METAMER_SHAPES_SEED_9_INT = 930510       # held-out metamer base shapes (test)
CALIBRATION_EPISODE_SEED_9_INT = 930720  # draws of the extra-pose renders of training episodes are the episodes' own
TEST_FAULT_SEED_9_INT = 930800           # injected faults of the test sequences
ACTIVE_SEED_9_INT = 930850               # the random pose policy
BOOTSTRAP_SEED_9_INT = 930900
EVAL_SMOKE_SEEDS_9_INT = {"smoke_test": 939921, "smoke_test_shapes": 939922, "smoke_metamers": 939923,
                          "smoke_metamer_shapes": 939924, "smoke_faults": 939925, "smoke_active": 939926,
                          "pilot_test": 939931, "pilot_test_shapes": 939932, "pilot_metamers": 939933,
                          "pilot_metamer_shapes": 939934, "pilot_faults": 939935, "pilot_active": 939936}

PROTOCOL_FILE = ROOT / "research" / "stage_9_integrated" / "protocol_v2.json"     # protocol.json: superseded, kept
RESULTS_DIR = ROOT / "results" / "stage_9_integrated"
ANALYSIS_CODE = ("src/underwater_world_belief.py", "src/underwater_world_sensors.py",
                 "src/underwater_world_arbitration.py", "src/underwater_world_trunk.py",
                 "experiments/stage_9_integrated.py", "experiments/stage_9_integrated_train.py")
# The engine code a calibration was fitted with: calibration.json records these hashes and check_inputs refuses a
# calibration fitted with other engine code.
ENGINE_CODE = ("src/underwater_world_belief.py", "src/underwater_world_sensors.py",
               "src/underwater_world_arbitration.py", "src/underwater_world_trunk.py")
T = STEPS
WORKERS = 8
RENDER_WORKERS = 4
POSE_ORDER = ("south", "west", "northeast")      # the fixed public tie order of the pose choice
COVERAGE = coverage_map(POSE, CONFIG)             # the trunk's (south) coverage input
FORECAST_NOW = 8                                  # imagination: observations up to frame 8, forecasts of 9-11
INJECT_AT = 6                                     # R6: frames 0-5 before the injection, 6-11 after
EIG_COUNT = 32                                    # hypotheses in the pose-information estimate
FAULTS_PER_SEQUENCE = {"camera": 2, "sonar": 3}

# ----------------------------------------------------------------------------- calibration (training/validation only)

FIXED_CALIBRATION = {"keep_nats": 25., "tie_band": 1e-9, "tie_cap": 256, "max_hypotheses": 128, "track_slack": 1,
                     "max_paths": 3, "memory_levels": [.35, .5, .65]}
GRID = {"tau_camera": [10., 30., 100.], "tau_sonar": [2., 6., 20.], "floor": [.005, .02],
        "prior": [[0., 0.], [.02, .05], [.05, .1]]}
# Edge rule (fixed on the smoke calibrations, before the full one): when a search's choice in one of its dimensions is
# the lowest or highest value of that dimension's grid, the dimension gets one further value on that side (temperatures
# x3 or /3, the floor x4 or /4, the prior pair x2; the zero prior is a hard lower bound) and every new point is
# evaluated; up to EDGE_ROUNDS rounds per search. A choice still on an edge after them is reported as a limitation.
GRID_STEP = {"tau_camera": 3., "tau_sonar": 3., "floor": 4., "prior": 2.}
EDGE_ROUNDS = 3
# No validation metamers: the calibration never used them (review finding 7); the training script's
# CALIBRATION_METAMER_SEED_9_INT stays declared there, unused (disclosed).
CALIBRATION_COUNTS = {"full": {"table_episodes": 256, "validation_sequences": 48, "fault_episodes": 96,
                               "fault_check_episodes": 48},
                      "smoke": {"table_episodes": 16, "validation_sequences": 4, "fault_episodes": 8,
                                "fault_check_episodes": 4}}
LOG_SCORE_CLIP = 1e-4


def grid_points(grid=None):
    """Every (tau_camera, tau_sonar, floor, beta, gamma) of a grid (default GRID), in a fixed order (the tie order of
    the grid search)."""
    grid = GRID if grid is None else grid
    return [{"tau_camera": c, "tau_sonar": s, "floor": f, "beta": b, "gamma": g}
            for c in grid["tau_camera"] for s in grid["tau_sonar"] for f in grid["floor"] for b, g in grid["prior"]]


# Per-sensor calibration (fixed on the smoke calibration, before the full one): each sensor's temperature is chosen on
# its own single-sensor protocol, where that sensor alone must explain the data (the joint protocol leaves the sonar
# temperature unidentified because the camera dominates it); the camera's noise floor with the camera; the structural
# prior last, on the joint protocol, with the chosen temperatures and floor. Searches run in this order, each with the
# edge rule; dimensions a search does not cover take the values in force (START, then the earlier searches' choices).
SEARCHES = (("camera_only", ("tau_camera", "floor", "prior")), ("sonar_only", ("tau_sonar", "prior")),
            ("joint", ("prior",)))
START = {"tau_camera": 30., "tau_sonar": 6., "floor": .02, "beta": .02, "gamma": .05}
SEARCH_KEEPS = {"camera_only": ("tau_camera", "floor"), "sonar_only": ("tau_sonar",), "joint": ("beta", "gamma")}


def sub_grid(dimensions, fixed, grid):
    """The points over `dimensions` of `grid` (fixed order: dimensions as listed, values as listed), every other value
    from `fixed`."""
    out = []
    for combo in itertools.product(*[grid[d] for d in dimensions]):
        point = dict(fixed)
        for d, v in zip(dimensions, combo):
            if d == "prior":
                point["beta"], point["gamma"] = v
            else:
                point[d] = v
        out.append(point)
    return out


def point_value(point, dimension):
    return [point["beta"], point["gamma"]] if dimension == "prior" else point[dimension]


def step_value(value, dimension, side):
    """The next grid value beyond `value` on `side`, or None at a hard bound."""
    factor = GRID_STEP[dimension] if side == "high" else 1. / GRID_STEP[dimension]
    if dimension == "prior":
        new = [round(v * factor, 12) for v in value]
        return None if new == list(value) else new
    return round(value * factor, 12)


def extended_grid(grid, chosen, dimensions=None):
    """One round of the edge rule over `dimensions` (default all): (extended grid, {dimension: side})."""
    out, extended = {k: list(v) for k, v in grid.items()}, {}
    for dimension in (grid if dimensions is None else dimensions):
        value = point_value(chosen, dimension)
        side = "low" if value == grid[dimension][0] else "high" if value == grid[dimension][-1] else None
        new = step_value(value, dimension, side) if side else None
        if new is None:
            continue
        out[dimension] = [new] + out[dimension] if side == "low" else out[dimension] + [new]
        extended[dimension] = side
    return out, extended


def on_edge(grid, chosen, dimensions=None):
    """The dimensions whose chosen value is on an extendable edge of the grid (a hard bound is not an edge)."""
    out = []
    for d in (grid if dimensions is None else dimensions):
        value = point_value(chosen, d)
        for side, end in (("low", grid[d][0]), ("high", grid[d][-1])):
            if value == end and step_value(value, d, side) is not None:
                out.append(f"{d} ({side})")
    return sorted(out)


def library_margins(library):
    """The four canvas margins of every training-library shape (top, bottom, left, right)."""
    out = []
    for mask in library:
        m, top, left = crop(mask)
        out += [top, mask.shape[0] - top - m.shape[0], left, mask.shape[1] - left - m.shape[1]]
    return out


def table_task(task):
    """Picklable: (seed, index, shape, pose name) -> (bins, regions) of one training episode at that pose."""
    seed, index, shape, name = task
    features, _, regions, _, _ = render_grammar_episode(seed, index, shape, pose=SONAR_POSES[name])
    return intensity_bins(features), regions


def make_sensors(calibration, tables, library, reliability=None):
    return {"camera": CameraModel(), "engines": {name: SonarEngine(SONAR_POSES[name], CONFIG) for name in POSE_ORDER},
            "tables": tables, "library": ShapeLibrary(library), "reliability": reliability}


def engine_calibration(values, margin_lp):
    return {**FIXED_CALIBRATION, **values, "margin_log_prior": np.asarray(margin_lp, dtype=np.float64)}


def load_calibration(run):
    """(calibration dict for Belief, sensors) from a calibration run folder."""
    folder = ROOT / run
    record = json.loads((folder / "calibration.json").read_text())
    arrays = np.load(folder / "sonar_tables.npz")
    tables = {name: SonarTable(arrays[name]) for name in POSE_ORDER}
    library, _ = experience()
    reliability = ReliabilityModel.from_json(record["reliability"]) if record.get("reliability") else None
    cal = engine_calibration(record["chosen"], record["margin_log_prior"])
    return cal, make_sensors(cal, tables, library, reliability), record


# ----------------------------------------------------------------------------- the trunk on public inputs

def trunk_passes(model, encodings):
    """{name: (occupancy [T, 64, 64], heads [T, K, 64, 64], camera presence [T], sonar presence [T])} of the trunk on
    CPU, one batch in the given order. encodings: {name: (frames, masks, features, camera presence [T], sonar presence
    [T])}. The presence flags travel with the pass, so the engine can check which frames the pass was given."""
    names = list(encodings)
    packed, validity = zip(*[pack_inputs(*encodings[n][:3], COVERAGE, *encodings[n][3:]) for n in names])
    out = predict_trunk(model, np.stack(packed), np.stack(validity), "cpu", batch=len(names))
    return {n: (out["occupancy"][i], out["heads"][i], np.array(encodings[n][3], dtype=bool),
                np.array(encodings[n][4], dtype=bool)) for i, n in enumerate(names)}


ON, OFF = np.ones(T, dtype=bool), np.zeros(T, dtype=bool)


def first(k):
    return np.arange(T) < k


def from_frame(k):
    return np.arange(T) >= k


def trunk_view(passes, name, t):
    occupancy, heads, camera_seen, sonar_seen = passes[name]
    return {"p": occupancy[:t + 1], "heads": heads[:t + 1], "frame": t, "camera_seen": camera_seen[:t + 1],
            "sonar_seen": sonar_seen[:t + 1]}


def stream(belief, obs, passes, name, camera, sonar, frames=range(T), forecast_at=None):
    """Observe frame by frame: at frame t the camera frame arrives if camera[t] and the ping if sonar[t]; the trunk's
    `name` pass proposes. Returns (records, forecast or None)."""
    records, forecast = [], None
    for t in frames:
        arrivals = ([("camera", t)] if camera[t] else []) + ([("sonar", t)] if sonar[t] else [])
        records.append(belief.observe(obs, arrivals, trunk_view(passes, name, t)))
        if forecast_at is not None and t == forecast_at:
            forecast = {"belief": belief.forecast(obs, range(t + 1, T), t),
                        "frozen": belief.forecast(obs, range(t + 1, T), t, frozen=True)}
    return records, forecast


def observations(frames, masks, features, sonar_present=ON, poses=None):
    return Observations(frames, masks, features, sonar_present, poses or ["south"] * T, DETECTION_THRESHOLD, CONFIG)


# ----------------------------------------------------------------------------- calibration tasks

CAL_WORKER = {}


def calibration_init(trunk_path, tables, margin_lp, reliability_json=None):
    torch.set_num_threads(1)
    library, _ = experience()
    CAL_WORKER.update(trunk=load_trunk(trunk_path, "cpu")[0], margin_lp=margin_lp,
                      sensors=make_sensors(None, {n: SonarTable(np.asarray(v)) for n, v in tables.items()}, library,
                                           ReliabilityModel.from_json(reliability_json) if reliability_json else None))


def box_of(positions, masks):
    """[T, 64, 64] bool: the Stage 7.7A dilated object box (evaluator-only)."""
    return pixel_categories(positions, CANVAS, masks, DILATION) != 0


def log_score(p, truth, region):
    p = np.clip(np.asarray(p, dtype=np.float64), LOG_SCORE_CLIP, 1 - LOG_SCORE_CLIP)
    ll = np.where(truth, np.log(p), np.log1p(-p))
    return float(ll[region].mean())


CALIBRATION_PROTOCOLS = {"joint": (ON, ON), "camera_only": (ON, OFF), "sonar_only": (OFF, ON)}


def grid_task(task):
    """One validation episode under each of the given grid points: the final log score on box pixels of a protocol
    (joint, camera only or sonar only; the trunk reads the same sensors)."""
    seed, index, shape, protocol, points = task
    camera, sonar = CALIBRATION_PROTOCOLS[protocol]
    frames, masks, features, occupancy, _, _, positions = joint_episode_task((seed, index, shape))
    obs = observations(frames, masks, features)
    passes = trunk_passes(CAL_WORKER["trunk"], {protocol: (frames, masks, features, camera, sonar)})
    region = box_of(positions, masks)
    scores = []
    for point in points:
        belief = Belief(CAL_WORKER["sensors"], engine_calibration(point, CAL_WORKER["margin_lp"]),
                        {"arbitration": "off"})
        stream(belief, obs, passes, protocol, camera, sonar)
        scores.append(log_score(belief.occupancy_maps(obs), occupancy, region))
    return scores


def faulted_episode(seed, index, shape, faults):
    """A training/validation joint episode with faults injected (public arrays) and the per-observation labels."""
    frames, masks, features, occupancy, _, condition, positions = joint_episode_task((seed, index, shape))
    latent = grammar_episode(seed, index, shape)
    cond = AcousticCondition(**condition)
    packets, _ = render_sonar(latent, POSE, CONFIG, {"train": cond}, with_truth=False)
    images = packets["train"].images
    f2, m2, i2 = inject_faults(frames, masks, images, faults, latent, POSE, CONFIG, cond)
    labels = {("camera", t): False for t in range(T)} | {("sonar", t): False for t in range(T)}
    for kind, t, _ in faults:
        labels[("camera" if kind in CAMERA_FAULTS else "sonar", t)] = True
    return f2, m2, sonar_features(i2, POSE, CONFIG), labels, occupancy, positions


def fault_task(task):
    """Engine run (arbitration off, features logged) on one faulted episode: [(sensor, features, label, trivial)]."""
    seed, index, shape, faults, point = task
    frames, masks, features, labels, _, _ = faulted_episode(seed, index, shape, faults)
    obs = observations(frames, masks, features)
    passes = trunk_passes(CAL_WORKER["trunk"], {"both": (frames, masks, features, ON, ON)})
    belief = Belief(CAL_WORKER["sensors"], engine_calibration(point, CAL_WORKER["margin_lp"]), {"arbitration": "off"})
    stream(belief, obs, passes, "both", ON, ON)
    return [(e["sensor"], e["features"], labels[(e["sensor"], e["t"])], e["trivial"]) for e in belief.arbitration_log]


def fault_plan(seed, count):
    """Per episode: training-range faults (camera and sonar kinds), drawn from `seed`."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(count):
        faults = draw_faults(rng, T, CAMERA_FAULTS, FAULTS_PER_SEQUENCE["camera"], TRAINING_FAULTS)
        taken = {t for _, t, _ in faults}
        sonar = [f for f in draw_faults(rng, T, SONAR_FAULTS, FAULTS_PER_SEQUENCE["sonar"] + 2, TRAINING_FAULTS)
                 if f[1] not in taken][:FAULTS_PER_SEQUENCE["sonar"]]
        out.append(sorted(faults + sonar, key=lambda f: f[1]))
    return out


def calibrate(output, smoke, trunk_path):
    """Fit and record every calibration artifact (training and validation episodes only). The final trunk proposes."""
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"{output} exists")
    output.mkdir(parents=True)
    log_path = output / "calibration.log"
    counts = CALIBRATION_COUNTS["smoke" if smoke else "full"]
    library, validation_shapes = experience()
    seeds = ((SMOKE_SEEDS_9_INT["smoke_train"], SMOKE_SEEDS_9_INT["smoke_validation"]) if smoke
             else (TRAIN_SEED_8_2, VALIDATION_SEED_8_2))
    fault_seeds = ((SMOKE_SEEDS_9_INT["smoke_faults"], SMOKE_SEEDS_9_INT["smoke_faults"] + 1) if smoke
                   else (FAULT_SEED_9_INT, CALIBRATION_FAULT_SEED_9_INT))
    start = time.time()
    log(f"calibration -> {output} (smoke={smoke}, trunk={trunk_path})", log_path)
    # 1. sonar tables per pose: training episodes 0..n-1 (their own draws and conditions) rendered at each pose
    tables, raw_counts = {}, {}
    with get_context("spawn").Pool(WORKERS) as pool:
        for name in POSE_ORDER:
            tasks = [(seeds[0], i, library[i], name) for i in range(counts["table_episodes"])]
            results = pool.map(table_task, tasks, chunksize=4)
            engine = SonarEngine(SONAR_POSES[name], CONFIG)
            table, raw = fit_sonar_table(np.stack([b for b, _ in results]), np.stack([r for _, r in results]),
                                         engine.band)
            tables[name], raw_counts[name] = table, raw
    log(f"sonar tables fitted ({time.time() - start:.0f} s)", log_path)
    margin_lp = margin_log_prior(library_margins(library))
    # 2. temperatures, noise floor and prior weights: full engine runs on validation episodes, grid search
    table_arrays = {n: tables[n].log_p for n in POSE_ORDER}
    def evaluate_points(pool, protocol, points):
        tasks = [(seeds[1], i, validation_shapes[i], protocol, points) for i in range(counts["validation_sequences"])]
        return np.array(pool.map(grid_task, tasks, chunksize=1))                         # [sequences, points]

    fixed, searches = dict(START), {}
    with get_context("spawn").Pool(WORKERS, initializer=calibration_init,
                                   initargs=(str(trunk_path), table_arrays, margin_lp)) as pool:
        key = lambda q: json.dumps(q, sort_keys=True)
        for protocol, dimensions in SEARCHES:
            grid = {d: list(v) for d, v in GRID.items()}
            points = sub_grid(dimensions, fixed, grid)
            scores = evaluate_points(pool, protocol, points)
            first_choice = points[int(np.argmax(scores.mean(0)))]                          # ties: first in grid order
            rounds = []
            for _ in range(EDGE_ROUNDS):
                choice = points[int(np.argmax(scores.mean(0)))]
                grid, extended = extended_grid(grid, choice, dimensions)
                if not extended:
                    break
                rounds.append(extended)
                final_points = sub_grid(dimensions, fixed, grid)
                seen = {key(q) for q in points}
                new = [q for q in final_points if key(q) not in seen]
                extra = evaluate_points(pool, protocol, new)
                lookup = {**{key(q): scores[:, j] for j, q in enumerate(points)},
                          **{key(q): extra[:, j] for j, q in enumerate(new)}}
                points = final_points
                scores = np.stack([lookup[key(q)] for q in points], 1)
            mean = scores.mean(0)
            choice = points[int(np.argmax(mean))]                                          # ties: first in grid order
            for name in SEARCH_KEEPS[protocol]:
                fixed[name] = choice[name]
            searches[protocol] = {"dimensions": list(dimensions), "first_choice": first_choice, "rounds": rounds,
                                  "final_grid": {d: grid[d] for d in dimensions}, "choice": choice,
                                  "kept": {name: choice[name] for name in SEARCH_KEEPS[protocol]},
                                  "on_final_grid_edge": on_edge(grid, choice, dimensions),
                                  "points": points, "mean_log_score": [float(v) for v in mean]}
            log(f"{protocol} search ({time.time() - start:.0f} s): first {first_choice}, edge rounds "
                f"{rounds or 'none'}, chosen {choice} (log score {mean.max():.5f}), on an edge: "
                f"{searches[protocol]['on_final_grid_edge'] or 'none'}", log_path)
    chosen = dict(fixed)
    # 3. the reliability model: training episodes with training-range faults; checked on validation episodes
    plans = fault_plan(fault_seeds[0], counts["fault_episodes"])
    checks = fault_plan(fault_seeds[1], counts["fault_check_episodes"])
    with get_context("spawn").Pool(WORKERS, initializer=calibration_init,
                                   initargs=(str(trunk_path), table_arrays, margin_lp)) as pool:
        fit_rows = pool.map(fault_task, [(seeds[0], i, library[i], plans[i], chosen) for i in range(len(plans))],
                            chunksize=1)
        check_rows = pool.map(fault_task, [(seeds[1], i, validation_shapes[i], checks[i], chosen)
                                           for i in range(len(checks))], chunksize=1)
    rows = [r for episode in fit_rows for r in episode]
    by_sensor = {s: (np.array([r[1] for r in rows if r[0] == s]), np.array([r[2] for r in rows if r[0] == s]))
                 for s in ("camera", "sonar")}
    reliability = ReliabilityModel.fit(*by_sensor["camera"], *by_sensor["sonar"])
    check = {}
    for sensor in ("camera", "sonar"):
        sel = [r for episode in check_rows for r in episode if r[0] == sensor]
        p = [reliability.fault_probability(sensor, r[1]) for r in sel]
        y = [r[2] for r in sel]
        check[sensor] = {"auroc_learned": auroc(p, y), "auroc_trivial": auroc([r[3] for r in sel], y),
                         "fault_share": float(np.mean(y)) if y else None}
    log(f"reliability model fitted ({time.time() - start:.0f} s): validation check {check}", log_path)
    np.savez_compressed(output / "sonar_tables.npz", **table_arrays)
    record = {"smoke": smoke, "trunk_checkpoint": str(Path(trunk_path).relative_to(ROOT)),
              "trunk_checkpoint_sha256": sha(Path(trunk_path)),
              "engine_code_sha256": {name: sha(ROOT / name) for name in ENGINE_CODE},
              "runner_sha256_at_calibration": sha(Path(__file__).resolve()),
              "seeds": {"episodes": "Stage 8.2's training and validation draws, imported by name" if not smoke
                        else "smoke", "faults": "FAULT_SEED_9_INT (fit) and CALIBRATION_FAULT_SEED_9_INT (check)"
                        if not smoke else "smoke"},
              "counts": counts, "fixed": FIXED_CALIBRATION, "grid": GRID,
              "edge_rule": {"steps": GRID_STEP, "rounds": EDGE_ROUNDS, "hard_bound": "the zero prior"},
              "searches_order": [list(x) for x in SEARCHES], "start": START, "searches": searches,
              "chosen": chosen, "margin_log_prior": [float(v) for v in margin_lp],
              "sonar_table_counts_total": {n: float(raw_counts[n].sum()) for n in POSE_ORDER},
              "reliability": reliability.to_json(), "reliability_validation_check": check,
              "faults_per_sequence": FAULTS_PER_SEQUENCE,
              "training_fault_ranges": {"gain_db": TRAINING_FAULTS.gain_db, "burst_rate": TRAINING_FAULTS.burst_rate},
              "objective": "per search, the mean over validation episodes of the mean per-pixel log score (p "
                           f"clipped to [{LOG_SCORE_CLIP}, 1 - {LOG_SCORE_CLIP}]) of that protocol's final occupancy "
                           "maps on the 7.7A dilated box pixels, all frames; arbitration off",
              "seconds": round(time.time() - start, 1)}
    write_json(output / "calibration.json", clean_json(record))
    (output / "runner_at_calibration.py").write_bytes(Path(__file__).resolve().read_bytes())
    write_json(output / "artifact_sha256.json", {n: sha(output / n) for n in ("calibration.json", "sonar_tables.npz",
                                                                              "runner_at_calibration.py")})
    log(f"calibration written ({time.time() - start:.0f} s)", log_path)
    return record


# ----------------------------------------------------------------------------- one test sequence: the engine (public only)

ENGINE_CELLS = ("engine", "engine_camera_only", "engine_sonar_only", "engine_sonar_first3", "engine_camera_first3",
                "engine_current", "engine_no_imagination", "engine_persistent", "engine_belief_state",
                "engine_arbitration_off", "engine_partner_sonar", "engine_partner_camera", "engine_optical_high",
                "engine_acoustic_degraded", "engine_faults", "engine_faults_off", "engine_faults_trivial",
                "engine_injected_wrong", "engine_injected_right", "engine_injected_wrong_worst",
                "engine_injected_right_worst", "engine_batch_post", "engine_sequential_post",
                "active_eig", "active_south", "active_round_robin", "active_random", "active_oracle_PRIVILEGED",
                "active_first3_eig", "active_first3_south", "active_first3_round_robin", "active_first3_random",
                "active_first3_oracle_PRIVILEGED")
ABLATIONS = {"engine_current": {"evidence": "current"},
             "engine_no_imagination": {"sources": tuple(s for s in SOURCES if s not in ("heads", "closure", "library"))},
             "engine_persistent": {"regenerate": False}, "engine_belief_state": {"evidence": "belief_state"},
             "engine_arbitration_off": {"arbitration": "off"}}
POLICIES = ("eig", "south", "round_robin", "random")
# Active protocols (cell prefix, camera frames, trunk pass): the designed one, where the camera sees every frame, and
# the sonar-led one (added on the smoke run, where the camera alone left no error for any pose choice to remove): the
# camera sees frames 0-2 only, then the pings carry the sequence. The trunk reads the camera only in both.
ACTIVE_PROTOCOLS = {"camera_all": ("active_", ON, "camera_only"),
                    "camera_first3": ("active_first3_", first(3), "camera_first3_only")}
SEQ_WORKER = {}


def sequence_init(calibration_run, trunk_path):
    torch.set_num_threads(1)
    cal, sensors, _ = load_calibration(calibration_run)
    SEQ_WORKER.update(cal=cal, sensors=sensors, trunk=load_trunk(ROOT / trunk_path, "cpu")[0])


def public_passes(public):
    """Every trunk pass a sequence needs, from its public bundle only (one CPU batch, fixed order)."""
    fr, ma, fe, pa = public["frames"], public["masks"], public["features"], public["partner"]
    low, std = (fr["low"], ma["low"]), fe["standard"]
    encodings = {
        "both": (*low, std, ON, ON), "camera_only": (*low, std, ON, OFF), "sonar_only": (*low, std, OFF, ON),
        "sonar_first3": (*low, std, ON, first(3)), "camera_first3": (*low, std, first(3), ON),
        "post": (*low, std, from_frame(INJECT_AT), from_frame(INJECT_AT)),
        "partner_both": (pa["frames"], pa["masks"], pa["features"], ON, ON),
        "partner_sonar": (*low, pa["features"], ON, ON), "partner_camera": (pa["frames"], pa["masks"], std, ON, ON),
        "camera_first3_only": (*low, std, first(3), OFF),
        "optical_high": (fr["high"], ma["high"], std, ON, ON), "acoustic_degraded": (*low, fe["degraded"], ON, ON),
        "faulted": (public["faulted"]["frames"], public["faulted"]["masks"], public["faulted"]["features"], ON, ON)}
    return trunk_passes(SEQ_WORKER["trunk"], encodings)


def support_summary(belief, obs, count=None):
    """Every hypothesis (or the top `count`): shape crops, positions [T, 2] and weights normalized over the whole
    support (for coverage scoring; review finding 10)."""
    if not len(belief.hyp_shape):
        return {"shapes": [], "positions": np.zeros((0, T, 2), dtype=np.int64), "weights": np.zeros(0)}
    rows, w = belief.top_rows(obs, count)
    return {"shapes": [belief.shapes[belief.hyp_shape[n]] for n in rows], "positions": belief.hyp_pos[rows].copy(),
            "weights": w, "total": int(len(belief.hyp_shape))}


def sonar_log_score(distribution, bins, covered):
    """Summed log predictive probability of the observed bins [T', 64, 64] on covered pixels."""
    picked = np.take_along_axis(distribution, np.asarray(bins, dtype=np.int64)[..., None], -1)[..., 0]
    return float(np.log(picked + 1e-12)[np.broadcast_to(covered, picked.shape)].sum())


def run_cell(obs, passes, name, camera, sonar, mode=None, forecast_at=None):
    belief = Belief(SEQ_WORKER["sensors"], SEQ_WORKER["cal"], mode)
    started = time.process_time()
    records, forecast = stream(belief, obs, passes, name, camera, sonar, forecast_at=forecast_at)
    return {"maps": belief.occupancy_maps(obs).astype(np.float32), "evaluations": int(belief.evaluations),
            "cpu_seconds": time.process_time() - started, "records": records, "forecast": forecast,
            "arbitration": belief.arbitration_log, "hypotheses": int(len(belief.hyp_shape))}, belief


def active_obs(public):
    obs = observations(public["frames"]["low"], public["masks"]["low"], np.zeros_like(public["features"]["standard"]))
    return obs


def ping_features(public, pose):
    return public["features"]["standard"] if pose == "south" else public["features"][pose]


def active_run(public, passes, policy, chooser=None, protocol="camera_all"):
    """One ping per frame from a pose chosen by `policy` before the ping arrives; the camera sees the protocol's frames
    and the trunk reads the camera only (so its proposals never depend on the policy; evidence construction reads the
    pings that arrived, at their poses). Returns the run record."""
    _, camera, pass_name = ACTIVE_PROTOCOLS[protocol]
    obs = active_obs(public)
    belief = Belief(SEQ_WORKER["sensors"], SEQ_WORKER["cal"])
    online, poses, information = np.zeros((T, 64, 64), dtype=np.float32), [], []
    started = time.process_time()
    for t in range(T):
        view = trunk_view(passes, pass_name, t)
        if camera[t]:
            belief.observe(obs, [("camera", t)], view)
        info = None
        if policy == "eig":
            pose, info = belief.choose_pose(obs, t, EIG_COUNT, POSE_ORDER)
        elif policy == "south":
            pose = "south"
        elif policy == "round_robin":
            pose = POSE_ORDER[t % len(POSE_ORDER)]
        elif policy == "random":
            pose = public["random_poses"][t]
        else:
            pose = chooser(belief, obs, t, view)
        obs.set_ping(t, pose, ping_features(public, pose)[t])
        belief.observe(obs, [("sonar", t)], view)
        online[t] = belief.occupancy_map(obs, t)
        poses.append(pose)
        information.append(info)
    return {"maps": belief.occupancy_maps(obs).astype(np.float32), "online": online, "poses": poses,
            "information": information, "evaluations": int(belief.evaluations),
            "cpu_seconds": time.process_time() - started, "hypotheses": int(len(belief.hyp_shape))}


INJECTION_CELLS = {"engine_injected_wrong": ("wrong", "best"), "engine_injected_right": ("right", "best"),
                   "engine_injected_wrong_worst": ("wrong", "worst"), "engine_injected_right_worst": ("right", "worst")}


def injection_runs(public, passes):
    """R6 and its controls. Wrong: the support the engine formed on the partner sequence's frames 0-5 (public inputs of
    another sequence of the same scene: same trajectory and draws, other shape) is injected after the true frames 0-5;
    right: the engine's own support after the true frames 0-5 (the agreeing counterfactual). Both then see the true
    frames 6-11 with raw past observations dropped (belief-state mode: proposals read each step's own frames only).
    R6 = wrong - right: both run the same pipeline, so the difference is the cost of the wrong belief (review finding
    2). Fresh proposals inherit the best held term (0, the declared rule; the cells without a suffix) or the worst (the
    _worst cells, a secondary). After each post step the lineage trace records the mass on the injected hypotheses and
    their local edits and whether the top hypothesis is one of them. References (secondaries): batch from scratch
    (frames 6-11 in one step) and sequential from scratch (frames 6-11 step by step). After the injection the trunk
    reads frames 6-11 only. The true frames 0-5 are streamed once; every injected cell starts from a fork of that
    belief (identical to streaming them per cell: the engine is deterministic) and its process time includes them."""
    low, std = (public["frames"]["low"], public["masks"]["low"]), public["features"]["standard"]
    obs = observations(*low, std)
    pa = public["partner"]
    obs_partner = observations(pa["frames"], pa["masks"], pa["features"])
    before = range(INJECT_AT)
    after = range(INJECT_AT, T)
    sensors, cal = SEQ_WORKER["sensors"], SEQ_WORKER["cal"]
    out = {}
    wrong = Belief(sensors, cal)
    stream(wrong, obs_partner, passes, "partner_both", ON, ON, frames=before)
    started = time.process_time()
    pre = Belief(sensors, cal)                  # the true frames 0-5: every cell's start and the right source
    stream(pre, obs, passes, "both", ON, ON, frames=before)
    pre_seconds = time.process_time() - started
    sources = {"wrong": (wrong, obs_partner), "right": (pre, obs)}
    for cell, (name, rule) in INJECTION_CELLS.items():
        started = time.process_time()
        belief = pre.fork()
        belief.mode = {**belief.mode, "fresh_inherit": rule}
        belief.inject(*sources[name])
        evaluations_before = belief.evaluations
        trace = []
        for t in after:
            belief.observe(obs, [("camera", t), ("sonar", t)], trunk_view(passes, "post", t))
            trace.append(belief.lineage_trace(obs))
        out[cell] = {"maps": belief.occupancy_maps(obs).astype(np.float32),
                     "evaluations": int(belief.evaluations - evaluations_before),
                     "cpu_seconds": pre_seconds + time.process_time() - started, "trace": trace,
                     "hypotheses": int(len(belief.hyp_shape)),
                     "injected_support": int(len(sources[name][0].hyp_shape))}
    batch = Belief(sensors, cal)
    started = time.process_time()
    batch.observe(obs, [(s, t) for t in after for s in ("camera", "sonar")], trunk_view(passes, "post", T - 1))
    out["engine_batch_post"] = {"maps": batch.occupancy_maps(obs).astype(np.float32),
                                "evaluations": int(batch.evaluations), "cpu_seconds": time.process_time() - started,
                                "hypotheses": int(len(batch.hyp_shape))}
    sequential = Belief(sensors, cal)
    started = time.process_time()
    stream(sequential, obs, passes, "post", from_frame(INJECT_AT), from_frame(INJECT_AT))
    out["engine_sequential_post"] = {"maps": sequential.occupancy_maps(obs).astype(np.float32),
                                     "evaluations": int(sequential.evaluations),
                                     "cpu_seconds": time.process_time() - started,
                                     "hypotheses": int(len(sequential.hyp_shape))}
    return out


def engine_outputs(public):
    """Every non-PRIVILEGED engine cell of one sequence, from its public bundle only."""
    passes = public_passes(public)
    fr, ma, fe, pa = public["frames"], public["masks"], public["features"], public["partner"]
    obs = observations(fr["low"], ma["low"], fe["standard"])
    out = {}
    out["engine"], belief = run_cell(obs, passes, "both", ON, ON, forecast_at=FORECAST_NOW)
    out["engine"]["support"] = support_summary(belief, obs)
    out["engine_camera_only"], belief = run_cell(obs, passes, "camera_only", ON, OFF)
    # cross-modal prediction: the camera-only belief's predictive of this sequence's sonar (every frame), against the
    # same-scene partner's camera-only belief predicting it (a mismatched camera)
    covered = COVERAGE > 0
    actual = intensity_bins(fe["standard"])
    matched = belief.forecast(obs, range(T), T - 1)["sonar"]["south"]
    partner_obs = observations(pa["frames"], pa["masks"], pa["features"])
    partner_passes = trunk_passes(SEQ_WORKER["trunk"], {"camera_only": (pa["frames"], pa["masks"], pa["features"],
                                                                        ON, OFF)})
    _, partner_belief = run_cell(partner_obs, partner_passes, "camera_only", ON, OFF)
    mismatched = partner_belief.forecast(partner_obs, range(T), T - 1)["sonar"]["south"]
    out["cross_modal"] = {"matched": sonar_log_score(matched, actual, covered),
                          "partner": sonar_log_score(mismatched, actual, covered),
                          "count": float(covered.sum() * T),
                          "matched_support": int(len(belief.hyp_shape)),
                          "partner_support": int(len(partner_belief.hyp_shape))}
    out["engine_sonar_only"], _ = run_cell(obs, passes, "sonar_only", OFF, ON)
    out["engine_sonar_first3"], _ = run_cell(obs, passes, "sonar_first3", ON, first(3))
    out["engine_camera_first3"], _ = run_cell(obs, passes, "camera_first3", first(3), ON)
    for cell, mode in ABLATIONS.items():
        out[cell], _ = run_cell(obs, passes, "both", ON, ON, mode)
    out["engine_partner_sonar"], _ = run_cell(observations(fr["low"], ma["low"], pa["features"]), passes,
                                              "partner_sonar", ON, ON)
    out["engine_partner_camera"], _ = run_cell(observations(pa["frames"], pa["masks"], fe["standard"]), passes,
                                               "partner_camera", ON, ON)
    out["engine_optical_high"], _ = run_cell(observations(fr["high"], ma["high"], fe["standard"]), passes,
                                             "optical_high", ON, ON)
    out["engine_acoustic_degraded"], _ = run_cell(observations(fr["low"], ma["low"], fe["degraded"]), passes,
                                                  "acoustic_degraded", ON, ON)
    fa = public["faulted"]
    faulted = observations(fa["frames"], fa["masks"], fa["features"])
    for cell, arbitration in (("engine_faults", "learned"), ("engine_faults_off", "off"),
                              ("engine_faults_trivial", "trivial")):
        out[cell], _ = run_cell(faulted, passes, "faulted", ON, ON, {"arbitration": arbitration})
    out.update(injection_runs(public, passes))
    for protocol, (prefix, _, _) in ACTIVE_PROTOCOLS.items():
        for policy in POLICIES:
            out[f"{prefix}{policy}"] = active_run(public, passes, policy, protocol=protocol)
    return out, passes


def privileged_outputs(public, evaluator, passes):
    """PRIVILEGED: the active-perception oracle, which picks each pose by the true box Brier at frame t after the ping
    (one-step lookahead on forks of the belief)."""
    truth, box = evaluator["truth"], evaluator["box"]

    def chooser(belief, obs, t, view):
        best, best_pose = None, None
        for pose in POSE_ORDER:
            trial = belief.fork()
            trial_obs = obs_copy(obs)
            trial_obs.set_ping(t, pose, ping_features(public, pose)[t])
            trial.observe(trial_obs, [("sonar", t)], view)
            err = float(((trial.occupancy_map(trial_obs, t) - truth[t]) ** 2)[box[t]].sum())
            if best is None or err < best - 1e-12:
                best, best_pose = err, pose
        return best_pose

    return {f"{prefix}oracle_PRIVILEGED": active_run(public, passes, "oracle", chooser, protocol)
            for protocol, (prefix, _, _) in ACTIVE_PROTOCOLS.items()}


def obs_copy(obs):
    other = Observations.__new__(Observations)
    for name, value in obs.__dict__.items():
        setattr(other, name, value.copy() if isinstance(value, np.ndarray) else
                (list(value) if isinstance(value, list) else value))
    return other


# ----------------------------------------------------------------------------- one test sequence: scoring (evaluator)

def sse_pair(maps, truth, bins):
    """(binned SSE over all frames [BINS], binned SSE at the last frame [BINS])."""
    maps = np.asarray(maps, dtype=np.float64)
    return (binned([maps], truth, bins),
            binned([maps[LAST_FRAME:]], truth[LAST_FRAME:], bins[LAST_FRAME:]))


def forecast_scores(forecast, public, evaluator):
    """Imagination: sums and counts of the future-frame errors (frames FORECAST_NOW + 1 .. T - 1)."""
    truth, box = evaluator["truth"], evaluator["box"]
    frames, masks = public["frames"]["low"], public["masks"]["low"]
    covered = COVERAGE > 0
    actual_bins = intensity_bins(public["features"]["standard"])
    future = list(range(FORECAST_NOW + 1, T))
    out = {}
    for name in ("belief", "frozen"):
        f = forecast[name]
        occ = np.asarray(f["occupancy"], dtype=np.float64)
        out[f"occupancy_{name}"] = [float(((occ[i] - truth[t]) ** 2)[box[t]].sum()) for i, t in enumerate(future)]
        sonar = f["sonar"]["south"]
        out[f"sonar_{name}"] = [float(np.log(np.take_along_axis(sonar[i], actual_bins[t][..., None].astype(np.int64),
                                                                -1)[..., 0] + 1e-12)[covered].sum())
                                for i, t in enumerate(future)]
    out["box_count"] = [float(box[t].sum()) for t in future]
    out["sonar_count"] = [float(covered.sum())] * len(future)
    f = forecast["belief"]
    # one pixel set for the forecast and its persistence control (review finding 11): valid in the forecast's
    # extrapolated mask, in the actual future frame and in the last observed frame
    common = [f["mask"][i] & masks[t] & masks[FORECAST_NOW] for i, t in enumerate(future)]
    out["camera_belief"] = [float(((f["camera"][i] - frames[t]) ** 2)[common[i]].sum()) for i, t in enumerate(future)]
    out["camera_count"] = [3. * float(common[i].sum()) for i in range(len(future))]
    out["camera_persistence"] = [float(((frames[FORECAST_NOW] - frames[t]) ** 2)[common[i]].sum())
                                 for i, t in enumerate(future)]
    out["camera_persistence_count"] = list(out["camera_count"])
    out["mask_agreement"] = [float((f["mask"][i] == masks[t]).mean()) for i, t in enumerate(future)]
    return out


def score_sequence(outputs, public, evaluator):
    """Everything the summary reads about one sequence (evaluator side)."""
    truth, bins, box = evaluator["truth"], evaluator["bins"], evaluator["box"]
    sse = np.zeros((len(ENGINE_CELLS), BINS))
    sse_last = np.zeros((len(ENGINE_CELLS), BINS))
    for c, cell in enumerate(ENGINE_CELLS):
        sse[c], sse_last[c] = sse_pair(outputs[cell]["maps"], truth, bins)
    curves = {f"{prefix}{policy}": [float(((outputs[f"{prefix}{policy}"]["online"][t] - truth[t]) ** 2)[box[t]].sum())
                                    for t in range(T)]
              for prefix, _, _ in ACTIVE_PROTOCOLS.values() for policy in POLICIES + ("oracle_PRIVILEGED",)}
    faults = []
    for cell in ("engine_faults", "engine_faults_off", "engine_faults_trivial"):
        for e in outputs[cell]["arbitration"]:
            faults.append((cell, e["sensor"], e["t"], e["p_fault"], e["trivial"],
                           evaluator["fault_labels"][(e["sensor"], e["t"])]))
    records = outputs["engine"]["records"]
    support = outputs["engine"]["support"]
    covered_mass, exact, best_iou = 0., False, 0.
    for shape, positions, w in zip(support["shapes"], support["positions"], support["weights"]):
        occ = np.zeros((T, 64, 64), dtype=bool)
        for t in range(T):
            place(shape, positions[t], occ[t])
        same = bool(np.array_equal(occ, truth))
        exact |= same
        covered_mass += float(w) if same else 0.
        inter, union = (occ[LAST_FRAME] & truth[LAST_FRAME]).sum(), (occ[LAST_FRAME] | truth[LAST_FRAME]).sum()
        best_iou = max(best_iou, float(inter / union) if union else 1.)
    return {"coverage": {"exact_in_support": exact, "mass_on_truth": covered_mass, "best_last_iou": best_iou,
                         "support_size": support.get("total", 0)},
            "cross_modal": outputs["cross_modal"],
            "sse": sse, "sse_last": sse_last, "counts": np.bincount(bins.ravel(), minlength=BINS).astype(np.float64),
            "counts_last": np.bincount(bins[LAST_FRAME].ravel(), minlength=BINS).astype(np.float64),
            "box_counts": [float(box[t].sum()) for t in range(T)], "active_curves": curves,
            "active_poses": {f"{prefix}{p}": outputs[f"{prefix}{p}"]["poses"] for prefix, _, _ in ACTIVE_PROTOCOLS.values()
                             for p in POLICIES + ("oracle_PRIVILEGED",)},
            "forecast": forecast_scores(outputs["engine"]["forecast"], public, evaluator),
            "faults": faults, "fault_parameters": evaluator["fault_parameters"],
            "evaluations": {cell: outputs[cell]["evaluations"] for cell in ENGINE_CELLS},
            "cpu_seconds": {cell: float(outputs[cell]["cpu_seconds"]) for cell in ENGINE_CELLS},
            "hypotheses": int(outputs["engine"]["hypotheses"]),
            "final_support": {cell: int(outputs[cell]["hypotheses"]) for cell in ENGINE_CELLS},
            "support_by_step": [int(r["hypotheses"]) for r in records],
            "injected_support": {cell: int(outputs[cell]["injected_support"]) for cell in INJECTION_CELLS},
            "surprise": [r.get("surprise") for r in records],
            "surprise_unweighted": [r.get("surprise_unweighted") for r in records],
            "tied_kept": [r.get("tied_kept") for r in records],
            "injection_trace": {cell: outputs[cell]["trace"] for cell in INJECTION_CELLS}}


def sequence_task(task):
    """Picklable worker: (public bundle, evaluator bundle) -> (scores, digest of the engine's maps)."""
    public, evaluator = task
    outputs, passes = engine_outputs(public)
    outputs.update(privileged_outputs(public, evaluator, passes))
    digest = hashlib.sha256()
    for cell in ENGINE_CELLS:
        digest.update(np.ascontiguousarray(outputs[cell]["maps"]).tobytes())
    return score_sequence(outputs, public, evaluator), digest.hexdigest()


# ----------------------------------------------------------------------------- one test scene (main process)

def extra_render_task(task):
    """Picklable: one test latent's extra public data: its sonar at west and northeast (nominal acoustic condition) and
    its nominal sequence with test faults injected. Returns (west, northeast, faulted frames, masks, features)."""
    latent, frames, masks, faults = task
    rendered = render_test_sequence((latent, {n: SONAR_POSES[n] for n in ("west", "northeast")},
                                     {n: [NOMINAL[1]] for n in ("west", "northeast")}, CONFIG))
    condition = ACOUSTIC_CONDITIONS[NOMINAL[1]]
    packets, _ = render_sonar(latent, POSE, CONFIG, {NOMINAL[1]: condition}, with_truth=False)
    f2, m2, images = inject_faults(frames, masks, packets[NOMINAL[1]].images, faults, latent, POSE, CONFIG, condition)
    return (rendered["features"][("west", NOMINAL[1])], rendered["features"][("northeast", NOMINAL[1])], f2, m2,
            sonar_features(images, POSE, CONFIG), rendered["sha256"])


def test_faults(settings, scene, n):
    """Test-range faults of sequence n of a scene (camera and sonar kinds on distinct frames)."""
    rng = np.random.default_rng(np.random.SeedSequence([settings["fault_seed"], scene, n]))
    faults = draw_faults(rng, T, CAMERA_FAULTS, FAULTS_PER_SEQUENCE["camera"], TEST_FAULTS)
    taken = {t for _, t, _ in faults}
    sonar = [f for f in draw_faults(rng, T, SONAR_FAULTS, FAULTS_PER_SEQUENCE["sonar"] + 2, TEST_FAULTS)
             if f[1] not in taken][:FAULTS_PER_SEQUENCE["sonar"]]
    return sorted(faults + sonar, key=lambda f: f[1])


def random_poses(settings, scene, n):
    rng = np.random.default_rng(np.random.SeedSequence([settings["active_seed"], scene, n]))
    return [POSE_ORDER[int(i)] for i in rng.integers(len(POSE_ORDER), size=T)]


def settings_for_9_1(settings):
    """9.1's frozen test settings with this campaign's scenes (seeds and count): its pooling weights and prior."""
    base = protocol_settings_9_1("test")
    return {**base, "test_seed": settings["test_seed"], "compositions_shapes_seed": settings["test_shapes_seed"],
            "test_scenes": settings["test_scenes"]}


def network_cells(context, data, camera, features):
    """Baseline occupancies {cell: [instances, S, T, 64, 64]} at the nominal pair: SharedLatentNet (9.2), the final
    trunk seeds and the 9.8 sweep arms, on the encodings both, camera_only, sonar_only, sonar_first3 and camera_first3
    (one batch per model and encoding, fixed order)."""
    out = {}
    for encoding in ("both", "camera_only", "sonar_only", "sonar_first3", "camera_first3"):
        cam, son = presence(encoding)
        packed, validity = zip(*[pack_inputs(fr, ma, fe, COVERAGE, cam, son) for (fr, ma), fe in zip(camera, features)])
        packed, validity = np.stack(packed), np.stack(validity)
        suffix = "" if encoding == "both" else f"_{encoding}"
        out[f"shared{suffix}"] = np.stack([predict_shared(m, packed, validity, context["device"], batch=len(packed),
                                                          states=False)["occupancy"] for m in context["shared"]])
        out[f"trunk{suffix}"] = np.stack([predict_trunk(m, packed, validity, context["device"], batch=len(packed))
                                          ["occupancy"] for m in context["trunks"]])
        for arm, model in context["arms"].items():
            out[f"arm_{arm}{suffix}"] = predict_trunk(model, packed, validity, context["device"],
                                                      batch=len(packed))["occupancy"][None]
    return out


BASELINE_9_1 = {"fusion": ("fusion", NOMINAL[0], NOMINAL[1]), "fusion_camera_only": ("fusion_camera_only", NOMINAL[0], "-"),
                "fusion_sonar_only": ("fusion_sonar_only", "-", NOMINAL[1]), "late_pooled": ("pooled", *NOMINAL),
                "optical_arbiter": ("optical_arbiter", NOMINAL[0], "-"),
                "acoustic_arbiter": ("acoustic_arbiter", "-", NOMINAL[1])}


def baseline_cell_names(context):
    names = list(BASELINE_9_1)
    for encoding in ("both", "camera_only", "sonar_only", "sonar_first3", "camera_first3"):
        suffix = "" if encoding == "both" else f"_{encoding}"
        names += [f"shared{suffix}", f"trunk{suffix}"] + [f"arm_{arm}{suffix}" for arm in context["arms"]]
    return names


def scene_bundles(settings, scene, context):
    """(public bundles, evaluator bundles, baseline scores, digest) of one test scene."""
    s91 = context["settings_9_1"]
    data = scene_data_9_1(s91, scene, context["ctx_9_1"])
    fusion_out = fusion_outputs(data, context["ctx_9_1"])
    keep, key, features, sequences = data["keep"], data["key"], data["features"], data["sequences"]
    n_seq = len(sequences)
    o_low, o_high = OPTICAL.index(NOMINAL[0]), OPTICAL.index("high")
    a_std, a_deg = ACOUSTIC.index(NOMINAL[1]), ACOUSTIC.index("degraded")
    camera = [(keep["frames"][key[n][o_low]], keep["masks"][key[n][o_low]]) for n in range(n_seq)]
    faults = [test_faults(settings, scene, n) for n in range(n_seq)]
    extras = context["render_pool"].map(extra_render_task, [(latent, camera[n][0], camera[n][1], faults[n])
                                                            for n, (*_, latent) in enumerate(sequences)])
    partner = data["partner"]
    publics, evaluators = [], []
    digest = hashlib.sha256(data["digest"].encode())
    for n, (family, slot, latent) in enumerate(sequences):
        west, northeast, f_frames, f_masks, f_features, extra_sha = extras[n]
        digest.update(extra_sha.encode())
        digest.update(np.ascontiguousarray(f_features).tobytes())
        m = partner[n]
        publics.append({
            "frames": {"low": camera[n][0], "high": keep["frames"][key[n][o_high]]},
            "masks": {"low": camera[n][1], "high": keep["masks"][key[n][o_high]]},
            "features": {"standard": features[n, a_std], "degraded": features[n, a_deg], "west": west,
                         "northeast": northeast},
            "partner": {"frames": camera[m][0], "masks": camera[m][1], "features": features[m, a_std]},
            "faulted": {"frames": f_frames, "masks": f_masks, "features": f_features},
            "random_poses": random_poses(settings, scene, n)})
        truth = np.asarray(latent.occupancy, dtype=bool)
        positions = np.array([[st.row, st.col] for st in latent.states])
        size = int(latent.scene.object_size)
        codes = data["rendered"][n]["regions"]["south"]
        true_evidence = (codes == OBSERVED) | (codes == LIT)
        cam_t = temporal(pixel_categories(positions, size, camera[n][1], DILATION))
        son_t = temporal(pixel_categories(positions, size, true_evidence, DILATION))
        labels = {(s, t): False for s in ("camera", "sonar") for t in range(T)}
        for kind, t, _ in faults[n]:
            labels[("camera" if kind in CAMERA_FAULTS else "sonar", t)] = True
        evaluators.append({"truth": truth, "bins": bin_index(cam_t, son_t, truth, context["bands"][None]),
                           "box": pixel_categories(positions, size, camera[n][1], DILATION) != 0,
                           "fault_labels": labels, "family": family, "slot": slot,
                           "fault_parameters": [(kind, t, p, bool(in_training_range(kind, p))) for kind, t, p in faults[n]]})
    # baselines (frozen 9.1 cells, SharedLatentNet, the trunk alone, the 9.8 arms)
    nets = network_cells(context, data, camera, [features[n, a_std] for n in range(n_seq)])
    names = baseline_cell_names(context)
    base_sse = np.zeros((n_seq, len(names), BINS))
    base_last = np.zeros((n_seq, len(names), BINS))
    for n in range(n_seq):
        outputs = public_outputs(n, data, fusion_out, context["ctx_9_1"], s91)
        truth, bins = evaluators[n]["truth"], evaluators[n]["bins"]
        for c, name in enumerate(names):
            x = outputs[BASELINE_9_1[name]] if name in BASELINE_9_1 else nets[name][:, n]
            base_sse[n, c] = binned(x, truth, bins)
            base_last[n, c] = binned(np.asarray(x)[:, LAST_FRAME:], truth[LAST_FRAME:], bins[LAST_FRAME:])
    return publics, evaluators, {"sse": base_sse, "sse_last": base_last}, digest.hexdigest()


# ----------------------------------------------------------------------------- metamers (R1-R4)

def member_public(member):
    return {"frames": member["camera"][NOMINAL[0]].frames, "masks": member["camera"][NOMINAL[0]].masks,
            "features": member["features"][NOMINAL[1]]}


def commit_revise(member, first_sensor):
    """Commit with one sensor (every frame, the causal trunk pass of that sensor alone), then the other sensor's frames
    arrive one per step (the trunk re-read at the last frame with that sensor revealed up to the step). Public only.
    Returns maps (commit, revised), the revise-phase surprises (reliability-weighted and unweighted), the lineage trace
    of the committed support after each reveal step and the evaluations."""
    obs = observations(member["frames"], member["masks"], member["features"])
    one = (ON, OFF) if first_sensor == "camera" else (OFF, ON)
    encodings = {"commit": (member["frames"], member["masks"], member["features"], *one)}
    for k in range(T):
        reveal = (ON, first(k + 1)) if first_sensor == "camera" else (first(k + 1), ON)
        encodings[f"reveal{k}"] = (member["frames"], member["masks"], member["features"], *reveal)
    passes = trunk_passes(SEQ_WORKER["trunk"], encodings)
    belief = Belief(SEQ_WORKER["sensors"], SEQ_WORKER["cal"])
    second = "sonar" if first_sensor == "camera" else "camera"
    for t in range(T):
        belief.observe(obs, [(first_sensor, t)], trunk_view(passes, "commit", t))
    commit = belief.occupancy_maps(obs).astype(np.float32)
    commit_support = int(len(belief.hyp_shape))
    evaluations = belief.evaluations
    belief.mark_lineage()                       # the committed support: is it revised, or replaced?
    surprises, unweighted, lineage = [], [], []
    for k in range(T):
        record = belief.observe(obs, [(second, k)], trunk_view(passes, f"reveal{k}", T - 1))
        surprises.append(record.get("surprise"))
        unweighted.append(record.get("surprise_unweighted"))
        lineage.append(belief.lineage_trace(obs))
    return {"commit": commit, "revised": belief.occupancy_maps(obs).astype(np.float32), "surprise": surprises,
            "surprise_unweighted": unweighted, "lineage": lineage, "support": support_summary(belief, obs),
            "evaluations_commit": int(evaluations), "evaluations": int(belief.evaluations),
            "commit_support": commit_support,
            "trunk_commit": passes["commit"][0], "trunk_both": passes[f"reveal{T - 1}"][0]}


def metamer_task_engine(task):
    """Picklable worker: one metamer pair. Public members in, evaluator truths only for scoring afterwards."""
    kind, public_a, public_b, truth_a, truth_b, box_a, box_b = task
    firsts = {"camera": ("camera",), "sonar": ("sonar",), "double": ("camera", "sonar")}[kind]
    runs = {(f, name): commit_revise(member, f) for f in firsts for name, member in (("A", public_a), ("B", public_b))}
    diff = truth_a ^ truth_b

    def largest(values):
        finite = [v for v in values if v is not None]
        return float(np.nanmax(finite)) if finite else None

    def mass_on(support, truth):
        mass = 0.
        for shape, positions, w in zip(support["shapes"], support["positions"], support["weights"]):
            occ = np.zeros((T, 64, 64), dtype=bool)
            for t in range(T):
                place(shape, positions[t], occ[t])
            mass += float(w) if np.array_equal(occ, truth) else 0.
        return mass

    out = []
    for f in firsts:
        entry = {"first": f, "difference_pixels": int(diff.sum())}
        for name, truth, box in (("A", truth_a, box_a), ("B", truth_b, box_b)):
            r = runs[(f, name)]
            change = np.abs(r["revised"].astype(np.float64) - r["commit"])
            entry[name] = {
                "sse_commit": float(((r["commit"] - truth) ** 2)[diff].sum()),
                "sse_revised": float(((r["revised"] - truth) ** 2)[diff].sum()),
                "trunk_commit": float(((r["trunk_commit"] - truth) ** 2)[diff].sum()),
                "trunk_both": float(((r["trunk_both"] - truth) ** 2)[diff].sum()),
                "p_commit": float(r["commit"][diff].mean()) if diff.any() else None,
                "p_revised": float(r["revised"][diff].mean()) if diff.any() else None,
                "change_on_difference": float(change[diff].sum()), "change_in_box": float(change[box | diff].sum()),
                "max_surprise": largest(r["surprise"]), "first_surprise": r["surprise"][0],
                "max_surprise_unweighted": largest(r["surprise_unweighted"]),
                "first_surprise_unweighted": r["surprise_unweighted"][0], "evaluations": r["evaluations"],
                "mass_on_A": mass_on(r["support"], truth_a), "mass_on_B": mass_on(r["support"], truth_b),
                "lineage": r["lineage"], "commit_support": r["commit_support"]}
        out.append(entry)
    return out


def metamer_pairs_of(settings, context):
    return metamer_set({"metamer_pairs": settings["metamer_pairs"], "metamer_seed": settings["metamer_seed"],
                        "metamer_shapes_seed": settings["metamer_shapes_seed"]},
                       {"pool": context["render_pool"], "experience": context["experience"]})


def metamer_digest(pairs):
    """SHA-256 over every pair's kind, direction, index and both members' occupancy and states."""
    digest = hashlib.sha256()
    for kind in sorted(pairs):
        for direction, j, a, b, _ in pairs[kind]:
            digest.update(f"{kind}|{int(direction)}|{int(j)}".encode())
            for latent in (a, b):
                digest.update(np.ascontiguousarray(np.asarray(latent.occupancy, dtype=bool)).tobytes())
                digest.update(np.array([[st.row, st.col] for st in latent.states], dtype=np.int64).tobytes())
    return digest.hexdigest()


def metamer_engine_task(kind, item, members):
    """The engine task of one pair: its public members, and the evaluator's truths and boxes for scoring afterwards."""
    _, _, a, b, _ = item
    ma, mb = members
    ta, tb = np.asarray(a.occupancy, dtype=bool), np.asarray(b.occupancy, dtype=bool)
    pa = np.array([[st.row, st.col] for st in a.states])
    pb = np.array([[st.row, st.col] for st in b.states])
    box_a = pixel_categories(pa, int(a.scene.object_size), ma["camera"][NOMINAL[0]].masks, DILATION) != 0
    box_b = pixel_categories(pb, int(b.scene.object_size), mb["camera"][NOMINAL[0]].masks, DILATION) != 0
    return kind, member_public(ma), member_public(mb), ta, tb, box_a, box_b


def metamer_evaluation(settings, context):
    """R1-R4 records, kit acceptance (K1: bit-identical target sensor in every condition) and the search statistics
    (with the digest of the pair set)."""
    pairs, stats = metamer_pairs_of(settings, context)
    stats = {"search": stats, "pairs_sha256": metamer_digest(pairs)}
    records, acceptance = {}, {}
    for kind, items in pairs.items():
        members = context["render_pool"].map(metamer_task, [(a, b) for _, _, a, b, _ in items])
        target = {"camera": [("camera", OPTICAL)], "sonar": [("sonar", ACOUSTIC)],
                  "double": [("camera", OPTICAL), ("sonar", ACOUSTIC)]}[kind]
        acceptance[kind] = {"pairs": len(items), "k1_all_identical": bool(all(
            sensor_identical(ma, mb, sensor, conds) for ma, mb in members for sensor, conds in target))}
        tasks = [metamer_engine_task(kind, item, pair) for item, pair in zip(items, members)]
        records[kind] = [{"direction": int(d), "index": int(j), "runs": r}
                         for (d, j, *_), r in zip(items, context["engine_pool"].map(metamer_task_engine, tasks,
                                                                                     chunksize=1))]
    return records, acceptance, stats


# ----------------------------------------------------------------------------- settings and the protocol

SWEEP_RUN = "results/stage_9_integrated/20261208_sweep_v1"
FINAL_RUN = "results/stage_9_integrated/20261208_final_v1"
# The calibration fitted with the current engine code (it records its hashes; check_inputs refuses others). Earlier:
# 20261208_calibration_v2 (the reviewed code before the empty-support fix of AMENDMENT_1.md; protocol.json used it),
# 20261208_calibration_v1 and smoke_calibration_20261208_b (before the review's fixes), smoke_calibration_20261208 (the
# first, joint grid). Calibration never calls the code the fix changed (it streams without forecast_at), so v3 must
# equal v2 apart from the recorded engine hashes. The unit tests load the smoke calibration directly (sequence_init).
CALIBRATION_RUN = "results/stage_9_integrated/20261208_calibration_v3"
SMOKE_CALIBRATION_RUN = "results/stage_9_integrated/smoke_calibration_20261208_c"
# The power pilot run with the current code. Superseded and kept: pilot_20261208 (protocol.json's) and
# pilot_20261208_b (identical, before the restricted metamer and active estimates; AMENDMENT_1.md).
PILOT_RUN = "results/stage_9_integrated/pilot_20261208_c"
SCENES = {"smoke": 1, "pilot": 6}
METAMER_PAIRS = {"smoke": 2, "pilot": 8, "test": 64}         # per kind; camera and sonar pairs alternate direction
REPLAY_SCENES = 1
PRIMARY = {
    "R1_camera_wrong": {"negative": "revision lowers the error on the difference pixels",
                        "positive": "revision raises the error on the difference pixels"},
    "R2_sonar_wrong": {"negative": "revision lowers the error on the difference pixels",
                       "positive": "revision raises the error on the difference pixels"},
    "R3_doubly_ambiguous": {"negative": "revision lowers the error on the difference pixels",
                            "positive": "revision raises the error on the difference pixels (harm)"},
    "R4_detection": {"negative": "the discrepancy is larger for the member the committed belief favours",
                     "positive": "the discrepancy flags the member the committed belief disfavours"},
    "R5_acoustic_retention": {"negative": "three early pings lower the last-frame error",
                              "positive": "three early pings raise the last-frame error"},
    "R6_recovery_cost": {"negative": "the injected wrong belief ends with a lower last-frame box error than the "
                                     "injected right one",
                         "positive": "the injected wrong belief costs: a higher last-frame box error than the "
                                     "injected right one"},
}
# Effect floors (fixed before the pilot): a directional label also needs |estimate - null| >= the primary's floor, in
# its own units (per-pixel Brier for R1-R3, R5 and R6; the within-pair share for R4).
EFFECT_FLOOR = {"R1_camera_wrong": .002, "R2_sonar_wrong": .002, "R3_doubly_ambiguous": .002, "R4_detection": .05,
                "R5_acoustic_retention": .002, "R6_recovery_cost": .002}
DEFINED_SHARE = .99                     # the least share of a primary's bootstrap replicates that must be defined
K1_KINDS = {"R1_camera_wrong": ["camera"], "R2_sonar_wrong": ["sonar"], "R3_doubly_ambiguous": ["double"],
            "R4_detection": ["camera", "sonar"]}
VERDICT_RULE = ("Two-sided. The 95% bootstrap percentile interval (2,000 replicates; scene bootstrap for R5 and R6, pair "
                "bootstrap for R1-R4) decides: wholly below the null (0; 0.5 for R4's within-pair share) gives the negative "
                "label and wholly above the positive label when the estimate is at least the primary's effect floor "
                "(EFFECT_FLOOR) from the null; an interval that excludes the null with a smaller estimate is 'a "
                "difference smaller than the effect floor'; otherwise 'no difference detected at this precision', "
                "with the interval reported. A primary whose estimate or interval is undefined, or with fewer than 99% "
                "of its bootstrap replicates defined, is 'undefined'. R1-R4 are 'not interpretable' unless K1 (the "
                "target sensor bit-identical on every pair) holds for their kinds (R4: camera and sonar).")
WORDING_RULE = ("Every claim names its contrast, region, condition pair (optical low, acoustic standard unless stated) "
                "and system (the integrated engine with the final trunk unless stated). R1-R3 are pair-level: both "
                "members, the error summed over the pixels where they differ. Oracle gaps are upper bounds, never "
                "identifiability. Revision versus re-reconstruction is reported from the mechanism, never assumed "
                "from an error contrast: the lineage trace after an injection (R6) or a metamer commit (R1-R3) gives "
                "the posterior mass on the held hypotheses and their local edits and whether the top hypothesis is "
                "one of them. R6 is never read as 'a wrong belief helps': a negative R6 whose trace shows the injected "
                "wrong support losing its mass at the first step after the injection while the injected right support "
                "keeps mass reads as 'the engine discards a contradicted belief at once, and keeping an agreeing belief "
                "cost more than rebuilding would have'.")
PILOT_RULE = {"candidates": [12, 18, 24, 32, 48], "contrasts": ["R5_acoustic_retention", "R6_recovery_cost"],
              "time_cap_minutes": 120, "floors": {"R5_acoustic_retention": .002, "R6_recovery_cost": .002},
              "rule": "the smallest candidate n within the time cap at which both listed primaries meet the precision "
                      "rule: pilot half-width x sqrt(pilot scenes / n) <= max(0.25 |estimate|, floor); else the "
                      "largest candidate within the cap; if none is, the smallest, flagged. Within the cap: the "
                      "pilot's context seconds + n x its seconds per scene (the scene phase only) + its metamer "
                      "seconds x (test pairs / pilot pairs) <= the cap. R1-R4 are fixed by the 64 pairs per kind."}


def final_checkpoints():
    """(engine trunk path, every final trunk path, selection record): the engine uses the final seed with the lowest
    validation objective at its selected epoch (ties: seed order)."""
    histories = json.loads((ROOT / FINAL_RUN / "training" / "training_history.json").read_text())
    paths = [f"{FINAL_RUN}/training/checkpoints/trunk_{arm}_seed{seed}.pt" for arm, seed in
             [(k.split("_s")[0], int(k.split("_s")[1])) for k in histories]]
    values = [histories[k]["selected_validation"]["objective_mean"] for k in histories]
    best = int(np.argmin(values))
    return paths[best], paths, {"values": dict(zip(histories, values)), "chosen": list(histories)[best]}


def sweep_checkpoints():
    selection = json.loads((ROOT / SWEEP_RUN / "training" / "arm_selection.json").read_text())
    seed = training.SELECTION_SEED_9_INT
    return {arm: f"{SWEEP_RUN}/training/checkpoints/trunk_{arm}_seed{seed}.pt" for arm in selection["arm_score"]}, \
        selection["chosen"]


def mode_settings(mode, pilot=None):
    if mode not in ("test", "pilot", "smoke"):
        raise ValueError("mode must be test, pilot or smoke")
    if (mode == "test") != (pilot is not None):
        raise ValueError("the test mode needs the pilot record; other modes take none")
    training.frozen_settings()          # the training code still hashes to the frozen training protocol's pins
    arms, chosen = sweep_checkpoints()
    if mode == "smoke":
        engine_trunk, trunks, selection = arms[chosen], [arms[chosen]], {"smoke": "the sweep's chosen arm"}
        calibration_run = SMOKE_CALIBRATION_RUN
    else:
        engine_trunk, trunks, selection = final_checkpoints()
        calibration_run = CALIBRATION_RUN
    key = {"test": None, "pilot": "pilot", "smoke": "smoke"}[mode]
    seeds = ((TEST_SEED_9_INT, TEST_SHAPES_SEED_9_INT, METAMER_SEED_9_INT, METAMER_SHAPES_SEED_9_INT,
              TEST_FAULT_SEED_9_INT, ACTIVE_SEED_9_INT) if key is None else
             tuple(EVAL_SMOKE_SEEDS_9_INT[f"{key}_{name}"] for name in ("test", "test_shapes", "metamers",
                                                                       "metamer_shapes", "faults", "active")))
    calibration = ROOT / calibration_run
    settings = {
        "stage": "9.3-9.8 integrated", "version": 2, "mode": mode, "smoke": mode == "smoke",
        "amendment": "research/stage_9_integrated/AMENDMENT_1.md: version 1 (protocol.json) stopped on an empty "
                     "camera-only support; an empty support now predicts the empty scene, every cell records its final "
                     "support size, and the share of sequences whose belief ends empty is a descriptive secondary",
        "test_seed": seeds[0], "test_shapes_seed": seeds[1], "metamer_seed": seeds[2], "metamer_shapes_seed": seeds[3],
        "fault_seed": seeds[4], "active_seed": seeds[5],
        "test_scenes": pilot["recommended_test_scenes"] if pilot else SCENES[mode],
        "metamer_pairs": METAMER_PAIRS[mode],
        "scenes": "Stage 9.1's test scenes (experiments/stage_9_1.py scene_data: 8 families x 2 shapes x 12 frames, "
                  "every optical and acoustic condition) with this campaign's seeds, plus the sonar at west and "
                  "northeast and the faulted nominal sequence",
        "nominal_pair": list(NOMINAL),
        "calibration_run": calibration_run,
        "calibration_sha256": {n: sha(calibration / n) for n in ("calibration.json", "sonar_tables.npz")},
        "engine_trunk": engine_trunk, "engine_trunk_sha256": sha(ROOT / engine_trunk), "engine_trunk_selection": selection,
        "trunks": trunks, "trunks_sha256": [sha(ROOT / p) for p in trunks],
        "arms": arms, "arms_sha256": {a: sha(ROOT / p) for a, p in arms.items()}, "chosen_arm": chosen,
        "shared_run": SHARED_RUN,
        "protocols": {
            "engine": "joint: at frame t the camera frame and the ping arrive together; the trunk's causal pass of "
                      "both sensors proposes",
            "single_sensor_and_reveals": "camera only, sonar only, sonar for frames 0-2 (sonar_first3), camera for "
                                         "frames 0-2 (camera_first3)",
            "ablations": {k: str(v) for k, v in ABLATIONS.items()},
            "robustness": "partner-mismatched sonar or camera (conflicting), optical high or acoustic degraded "
                          "(degraded), test-range faults with arbitration learned, off and trivial",
            "imagination": f"forecasts of frames {FORECAST_NOW + 1}-{T - 1} from the joint run after frame "
                           f"{FORECAST_NOW}; controls: positions frozen at frame {FORECAST_NOW} (persistence), the "
                           "camera's last frame",
            "cross_modal": "the camera-only belief's predictive of the sonar bins, matched against the partner's; "
                           "pooled over every sequence, and over the sequences where both camera-only beliefs hold a "
                           "hypothesis (AMENDMENT_1.md)",
            "empty_support": "a belief with no hypothesis predicts the empty scene: occupancy 0, per pose the sonar bin "
                             "distribution of an empty scene's region codes, no camera prediction (zeros; the mask is "
                             "still extrapolated); recorded: every cell's final support size, the joint run's support "
                             "at every step, each injected source belief's and each metamer commit's support size; the "
                             "summary reports the shares that are empty (per cell; the two cross-modal beliefs; the "
                             "joint belief at the forecast frame; the injected beliefs; the commits per metamer kind)",
            "injection": f"R6 = wrong - right: wrong (the partner's frames 0-{INJECT_AT - 1} belief) and right (own) "
                         f"injected after frame {INJECT_AT - 1}, then frames {INJECT_AT}-{T - 1} in belief-state mode "
                         "(proposals read each step's own frames); fresh proposals inherit the best held term (0) or, "
                         "in the _worst cells (a secondary), the worst; the lineage trace after each step; batch and "
                         f"sequential from scratch on frames {INJECT_AT}-{T - 1} (secondaries)",
            "active": f"one ping per frame from a pose chosen before it arrives: eig (pairwise Bhattacharyya bound, "
                      f"top {EIG_COUNT} hypotheses, ties to {list(POSE_ORDER)}), south, round robin, random "
                      "(active_seed), and the PRIVILEGED oracle (one-step lookahead on the true box Brier); two "
                      "protocols: the camera sees every frame (camera_all, as designed) or frames 0-2 only "
                      "(camera_first3, sonar-led); the trunk reads the camera only",
            "metamers": "commit with one sensor (all frames), then the other sensor's frames one per step; camera "
                        "pairs camera first, sonar pairs sonar first, double pairs both ways; the committed support "
                        "is marked and its lineage traced through the reveal; R4 reads the unweighted surprise; "
                        "R1-R4 are also reported over the pairs whose every commit holds a hypothesis, and the active "
                        "contrasts over the sequences where every policy's belief does (AMENDMENT_1.md)"},
        "faults": {"per_sequence": FAULTS_PER_SEQUENCE, "test_ranges": {"gain_db": TEST_FAULTS.gain_db,
                                                                       "burst_rate": TEST_FAULTS.burst_rate},
                   "training_ranges": {"gain_db": TRAINING_FAULTS.gain_db, "burst_rate": TRAINING_FAULTS.burst_rate}},
        "regions": "the Stage 8.5 bins and Stage 9.2 regions (experiments/stage_9_2.py regions_with_classes), "
                   "evaluator-only; box = the 7.7A dilated object box",
        "bootstrap": {"replicates": 2000, "seed": BOOTSTRAP_SEED_9_INT},
        "primary": PRIMARY, "effect_floors": EFFECT_FLOOR, "defined_share": DEFINED_SHARE, "k1_gate": K1_KINDS,
        "verdict_rule": VERDICT_RULE, "wording_rule": WORDING_RULE, "pilot_rule": PILOT_RULE,
        "power_pilot": pilot, "replay": {"scenes": REPLAY_SCENES},
        "protected_manifest_sha256": sha(training.MANIFEST),
        "training_protocol_sha256": sha(training.TRAINING_PROTOCOL_FILE),
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
    }
    return json.loads(json.dumps(settings))


def pilot_record():
    folder = ROOT / PILOT_RUN
    record = json.loads((folder / "pilot.json").read_text())
    return {"run": PILOT_RUN, "pilot_json_sha256": sha(folder / "pilot.json"),
            "recommended_test_scenes": record["recommended_test_scenes"]}, record


def protocol_settings(mode="test"):
    if mode == "test":
        pilot, record = pilot_record()
        settings = mode_settings("test", pilot)
        used = record["settings"]
        ignore = {"mode", "smoke", "test_seed", "test_shapes_seed", "metamer_seed", "metamer_shapes_seed",
                  "fault_seed", "active_seed", "test_scenes", "metamer_pairs", "power_pilot"}
        mismatched = sorted(k for k in settings if k not in ignore and settings[k] != used.get(k))
        if mismatched:
            raise AssertionError(f"the power pilot used other settings: {mismatched}")
        return settings
    return mode_settings(mode)


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} exists; a frozen protocol is never overwritten")
    settings = protocol_settings("test")
    PROTOCOL_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(PROTOCOL_FILE, settings)
    print(f"wrote {PROTOCOL_FILE} ({sha(PROTOCOL_FILE)})")


# ----------------------------------------------------------------------------- the evaluation

def evaluation_context(settings, device, render_pool, engine_pool):
    s91 = settings_for_9_1(settings)
    shared_list, _ = shared_paths(SHARED_RUN)
    return {"settings_9_1": s91, "ctx_9_1": context_9_1(s91, render_pool, device), "device": device,
            "shared": [load_shared(p, device)[0] for p in shared_list],
            "trunks": [load_trunk(ROOT / p, device)[0] for p in settings["trunks"]],
            "arms": {arm: load_trunk(ROOT / p, device)[0] for arm, p in settings["arms"].items()},
            "experience": experience(), "bands": range_bands(POSE, RANGE_EDGES_M), "render_pool": render_pool,
            "engine_pool": engine_pool}


def check_inputs(settings):
    if settings["calibration_sha256"] != {n: sha(ROOT / settings["calibration_run"] / n)
                                          for n in ("calibration.json", "sonar_tables.npz")}:
        raise AssertionError("the calibration artifacts changed")
    if sha(ROOT / settings["engine_trunk"]) != settings["engine_trunk_sha256"]:
        raise AssertionError("the engine trunk changed")
    record = json.loads((ROOT / settings["calibration_run"] / "calibration.json").read_text())
    if record["trunk_checkpoint"] != settings["engine_trunk"]:
        raise AssertionError("the calibration was fitted with another trunk than the engine's")
    if record.get("engine_code_sha256") != {name: sha(ROOT / name) for name in ENGINE_CODE}:
        raise AssertionError("the calibration was fitted with other engine code (or records none)")
    if not settings["smoke"]:
        training.check_protected()


def evaluate(settings, output, device, scenes=None, log_path=None):
    """Every scene (or the given ones) and, unless scenes is given, the metamers. Returns (raw, records, digests)."""
    scenes = list(range(settings["test_scenes"])) if scenes is None else list(scenes)
    ctx = get_context("spawn")
    raw = {"engine_sse": [], "engine_sse_last": [], "base_sse": [], "base_sse_last": [], "counts": [],
           "counts_last": []}
    records, digests, engine_digests = [], [], []
    began = time.time()
    with ctx.Pool(RENDER_WORKERS) as render_pool, \
            ctx.Pool(WORKERS, initializer=sequence_init,
                     initargs=(settings["calibration_run"], settings["engine_trunk"])) as engine_pool:
        context = evaluation_context(settings, device, render_pool, engine_pool)
        started = time.time()
        pending = None

        def collect(pending):
            scene, results, evaluators, base, digest = pending
            scores = results.get()
            raw["engine_sse"].append(np.stack([s["sse"] for s, _ in scores]))
            raw["engine_sse_last"].append(np.stack([s["sse_last"] for s, _ in scores]))
            raw["counts"].append(np.stack([s["counts"] for s, _ in scores]))
            raw["counts_last"].append(np.stack([s["counts_last"] for s, _ in scores]))
            raw["base_sse"].append(base["sse"])
            raw["base_sse_last"].append(base["sse_last"])
            records.append([{k: v for k, v in s.items() if k not in ("sse", "sse_last", "counts", "counts_last")}
                            | {"family": e["family"], "slot": e["slot"]} for (s, _), e in zip(scores, evaluators)])
            digests.append(digest)
            engine_digests.append([d for _, d in scores])
            if log_path:
                log(f"scene {scene} done ({time.time() - started:.0f} s)", log_path)

        for scene in scenes:
            publics, evaluators, base, digest = scene_bundles(settings, scene, context)
            if pending is not None:
                collect(pending)
            pending = (scene, engine_pool.map_async(sequence_task, list(zip(publics, evaluators)), chunksize=1),
                       evaluators, base, digest)
        collect(pending)
        scenes_done = time.time()
        metamers = None
        if scenes == list(range(settings["test_scenes"])):
            metamers = metamer_evaluation(settings, context)
            if log_path:
                log(f"metamers done ({time.time() - started:.0f} s)", log_path)
        baseline_names = baseline_cell_names(context)
    timing = {"context_seconds": started - began, "scene_seconds": scenes_done - started, "scenes": len(scenes),
              "metamer_seconds": time.time() - scenes_done if metamers is not None else None,
              "metamer_pairs": settings["metamer_pairs"] if metamers is not None else None}
    out = {k: np.stack(v) for k, v in raw.items()}
    return out, {"sequences": records, "metamers": metamers, "baseline_cells": baseline_names,
                 "engine_cells": list(ENGINE_CELLS), "scene_digests": digests, "engine_digests": engine_digests,
                 "timing": timing}


# ----------------------------------------------------------------------------- statistics

def cell_terms(raw, names, cell, bins, last=False):
    """(numerator [N], denominator [N]) per scene: summed squared error and pixel count of a cell in a region."""
    suffix = "_last" if last else ""
    if cell in ENGINE_CELLS:
        sse, c = raw[f"engine_sse{suffix}"], ENGINE_CELLS.index(cell)
    else:
        sse, c = raw[f"base_sse{suffix}"], names.index(cell)
    counts = raw[f"counts{suffix}"]
    return sse[:, :, c][..., bins].sum((1, 2)), counts[..., bins].sum((1, 2))


def entry_of(estimate, replicates, terms=None, null=0.):
    low, high, defined = interval(replicates, estimate)
    out = {"estimate": None if not np.isfinite(estimate) else float(estimate), "low": low, "high": high,
           "half_width": None if low is None else (high - low) / 2, "bootstrap_replicates_defined": defined,
           "null": null}
    if terms is not None:
        out["terms"] = terms
    return out


def contrast(raw, names, a, b, bins, picks, last=False):
    na, da = cell_terms(raw, names, a, bins, last)
    nb, db = cell_terms(raw, names, b, bins, last)
    estimate, replicates = ratio_contrast([(1., na, da), (-1., nb, db)], picks)
    terms = [None if not np.isfinite(v) else float(v) for v in
             (ratio_contrast([(1., na, da)], picks)[0], ratio_contrast([(1., nb, db)], picks)[0])]
    return entry_of(estimate, replicates, terms)


def level(raw, names, cell, bins, picks, last=False):
    n, d = cell_terms(raw, names, cell, bins, last)
    estimate, replicates = ratio_contrast([(1., n, d)], picks)
    return entry_of(estimate, replicates)


def verdict(entry, cid, acceptance=None):
    """A primary's label under VERDICT_RULE (acceptance: the metamer kit's per-kind record; R1-R4 need its K1)."""
    labels = PRIMARY[cid]
    if cid in K1_KINDS and not all(((acceptance or {}).get(kind) or {}).get("k1_all_identical") is True
                                   for kind in K1_KINDS[cid]):
        return "not interpretable: K1 (a bit-identical target sensor on every pair) failed or was not run"
    if entry["estimate"] is None or entry["low"] is None:
        return "undefined"
    if entry.get("bootstrap_replicates_defined", 0.) < DEFINED_SHARE:
        return f"undefined: fewer than {DEFINED_SHARE:.0%} of the bootstrap replicates are defined"
    null = entry["null"]
    if entry["high"] < null or entry["low"] > null:
        if abs(entry["estimate"] - null) < EFFECT_FLOOR[cid]:
            return f"a difference smaller than the effect floor ({EFFECT_FLOOR[cid]}) was detected"
        return labels["negative"] if entry["high"] < null else labels["positive"]
    return "no difference detected at this precision"


def pair_picks(settings, n):
    return np.random.default_rng([settings["bootstrap"]["seed"], 1]).integers(
        max(n, 1), size=(settings["bootstrap"]["replicates"], max(n, 1)))


def metamer_pair_contrast(records, kind, settings):
    """Pair-level revised - committed Brier on the difference pixels (both members; doubles: both directions)."""
    rows = []
    for r in records.get(kind, []):
        commit = sum(e[m]["sse_commit"] for e in r["runs"] for m in ("A", "B"))
        revised = sum(e[m]["sse_revised"] for e in r["runs"] for m in ("A", "B"))
        pixels = sum(2. * e["difference_pixels"] for e in r["runs"])
        rows.append((revised, commit, pixels))
    if not rows:
        return {"estimate": None, "low": None, "high": None, "pairs": 0, "null": 0.}
    rev, com, den = (np.array(v, dtype=np.float64) for v in zip(*rows))
    picks = pair_picks(settings, len(rows))
    estimate, replicates = ratio_contrast([(1., rev, den), (-1., com, den)], picks)
    out = entry_of(estimate, replicates, [float(rev.sum() / den.sum()), float(com.sum() / den.sum())])
    out["pairs"] = len(rows)
    return out


def detection(records, settings, key="max_surprise_unweighted"):
    """R4: within each camera or sonar pair, whether the largest revise-phase surprise is larger for the member the
    committed belief disfavours (the larger committed error on the difference pixels): 1, a tie 0.5, else 0. The share
    over pairs, null 0.5, pair bootstrap. Pairs with tied committed errors or no score are left out. `key`: the primary
    reads the unweighted surprise (every reliability 1), so the arbitration's discount of a revealing observation
    cannot hide the discrepancy (review finding 5); the reliability-weighted one is a secondary. Secondaries: the AUROC
    pooled over pairs and kinds (whose surprises are in different units: tempered sonar nats for camera pairs, tempered
    camera nats for sonar pairs) and the share per kind."""
    pairs = []
    for kind in ("camera", "sonar"):
        for r in records.get(kind, []):
            e = r["runs"][0]
            a, b = e["A"], e["B"]
            if a["sse_commit"] == b["sse_commit"] or a[key] is None or b[key] is None:
                continue
            dis, fav = (a, b) if a["sse_commit"] > b["sse_commit"] else (b, a)
            pairs.append((dis[key], fav[key], kind))
    if not pairs:
        return {"estimate": None, "low": None, "high": None, "pairs": 0, "null": .5}
    dis, fav = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])
    trial = (dis > fav) + .5 * (dis == fav)
    picks = pair_picks(settings, len(pairs))
    out = entry_of(float(trial.mean()), trial[picks].mean(1), null=.5)
    out["pairs"] = len(pairs)

    def area(index):
        s = np.concatenate([dis[index], fav[index]])
        y = np.concatenate([np.ones(len(index), dtype=bool), np.zeros(len(index), dtype=bool)])
        value = auroc(s, y)
        return np.nan if value is None else value
    out["pooled_auroc"] = entry_of(area(np.arange(len(pairs))), np.array([area(p) for p in picks]), null=.5)
    out["by_kind"] = {k: float(np.mean([(p[0] > p[1]) + .5 * (p[0] == p[1]) for p in pairs if p[2] == k]))
                      if any(p[2] == k for p in pairs) else None for k in ("camera", "sonar")}
    out["pairs_by_kind"] = {k: sum(p[2] == k for p in pairs) for k in ("camera", "sonar")}
    out["surprise"] = key
    return out


def scene_primaries(raw, names, regions, picks):
    """R5: the camera with pings at frames 0-2 against the camera alone, the last frame's error where the camera does
    not see now. R6: the injected wrong belief against the injected right one, the last frame's box error."""
    return {"R5_acoustic_retention": contrast(raw, names, "engine_sonar_first3", "engine_camera_only",
                                              regions["camera_unseen_now"], picks, last=True),
            "R6_recovery_cost": contrast(raw, names, "engine_injected_wrong", "engine_injected_right", regions["box"],
                                         picks, last=True)}


def injection_trace_means(records):
    """Per injection cell and post-injection frame: the mean mass on the injected hypotheses ("held") and on them and
    their local edits ("lineage"), and the share of sequences whose top hypothesis is one of each."""
    out = {}
    for cell in INJECTION_CELLS:
        traces = [s["injection_trace"][cell] for scene in records for s in scene]
        out[cell] = {f"frame_{INJECT_AT + i}": {
            "mass_held": finite_mean([tr[i]["mass_held"] for tr in traces]),
            "mass_lineage": finite_mean([tr[i]["mass_lineage"] for tr in traces]),
            "share_top_held": finite_mean([float(tr[i]["top_held"]) for tr in traces]),
            "share_top_lineage": finite_mean([float(tr[i]["top_lineage"]) for tr in traces])}
            for i in range(T - INJECT_AT)}
    return out


def metamer_lineage(metamers):
    """Per metamer kind, after the last reveal step: the mean mass on the committed hypotheses ("held") and on them and
    their local edits ("lineage"), and the share of runs whose top hypothesis is one of each; over every run and over
    the disfavoured member's runs (the larger committed error on the difference pixels; ties left out)."""
    out = {}
    for kind in ("camera", "sonar", "double"):
        every, disfavoured = [], []
        for r in metamers.get(kind, []):
            for e in r["runs"]:
                a, b = e["A"], e["B"]
                every += [a["lineage"][-1], b["lineage"][-1]]
                if a["sse_commit"] != b["sse_commit"]:
                    disfavoured.append((a if a["sse_commit"] > b["sse_commit"] else b)["lineage"][-1])
        out[kind] = {name: {"runs": len(rows), "mass_held": finite_mean([x["mass_held"] for x in rows]),
                            "mass_lineage": finite_mean([x["mass_lineage"] for x in rows]),
                            "share_top_held": finite_mean([float(x["top_held"]) for x in rows]),
                            "share_top_lineage": finite_mean([float(x["top_lineage"]) for x in rows])}
                     for name, rows in (("every_run", every), ("disfavoured_member", disfavoured))}
    return out


def scene_sums(records, getter):
    """[N] per-scene sums of a per-sequence quantity."""
    return np.array([sum(getter(s) for s in scene) for scene in records], dtype=np.float64)


def ratio_entry(num, den, picks):
    estimate, replicates = ratio_contrast([(1., num, den)], picks)
    return entry_of(estimate, replicates)


def difference_entry(num_a, num_b, den, picks):
    estimate, replicates = ratio_contrast([(1., num_a, den), (-1., num_b, den)], picks)
    return entry_of(estimate, replicates)


def summarize(raw, outputs, settings):
    names = outputs["baseline_cells"]
    records = outputs["sequences"]
    regions = regions_with_classes()
    box = regions["box"]
    picks = picks_of(settings, raw["counts"].shape[0])
    primaries = {}
    metamers = outputs["metamers"][0] if outputs["metamers"] else {}
    primaries["R1_camera_wrong"] = metamer_pair_contrast(metamers, "camera", settings)
    primaries["R2_sonar_wrong"] = metamer_pair_contrast(metamers, "sonar", settings)
    primaries["R3_doubly_ambiguous"] = metamer_pair_contrast(metamers, "double", settings)
    primaries["R4_detection"] = detection(metamers, settings)
    primaries.update(scene_primaries(raw, names, regions, picks))
    acceptance = outputs["metamers"][1] if outputs["metamers"] else None
    verdicts = {cid: verdict(entry, cid, acceptance) for cid, entry in primaries.items()}
    every_cell = list(ENGINE_CELLS) + names
    secondary = {
        "reconstruction_box": {cell: level(raw, names, cell, box, picks) for cell in every_cell},
        "reconstruction_last_box": {cell: level(raw, names, cell, box, picks, last=True) for cell in every_cell},
        "regions": {region: {cell: level(raw, names, cell, regions[region], picks)
                             for cell in ("engine", "fusion", "late_pooled", "shared", "trunk")}
                    for region in ("camera_not_yet", "camera_unseen_now", "prior_only")},
        "engine_against": {b: contrast(raw, names, "engine", b, box, picks)
                           for b in ("fusion", "late_pooled", "shared", "trunk", "optical_arbiter",
                                     "acoustic_arbiter", "engine_camera_only", "engine_sonar_only")},
        "ablations": {cell: contrast(raw, names, cell, "engine", box, picks) for cell in ABLATIONS},
        "robustness": {cell: contrast(raw, names, cell, "engine", box, picks)
                       for cell in ("engine_partner_sonar", "engine_partner_camera", "engine_optical_high",
                                    "engine_acoustic_degraded", "engine_faults", "engine_faults_off",
                                    "engine_faults_trivial")},
        "faults_arbitration": {"learned_minus_off": contrast(raw, names, "engine_faults", "engine_faults_off", box,
                                                             picks),
                               "learned_minus_trivial": contrast(raw, names, "engine_faults", "engine_faults_trivial",
                                                                 box, picks)},
        "retention": {}, "revision_tests": {}, "active": {}, "forecast": {}, "by_family": {},
    }
    for system, (k3, c0, s3, s0) in {
            "engine": ("engine_sonar_first3", "engine_camera_only", "engine_camera_first3", "engine_sonar_only"),
            "shared": ("shared_sonar_first3", "shared_camera_only", "shared_camera_first3", "shared_sonar_only"),
            "trunk": ("trunk_sonar_first3", "trunk_camera_only", "trunk_camera_first3", "trunk_sonar_only"),
            **{f"arm_{a}": (f"arm_{a}_sonar_first3", f"arm_{a}_camera_only", f"arm_{a}_camera_first3",
                            f"arm_{a}_sonar_only") for a in settings["arms"]}}.items():
        secondary["retention"][system] = {
            "acoustic": contrast(raw, names, k3, c0, regions["camera_unseen_now"], picks, last=True),
            "optical": contrast(raw, names, s3, s0, box, picks, last=True)}
    def last_box(a, b):
        return contrast(raw, names, a, b, box, picks, last=True)

    secondary["revision_tests"] = {
        "wrong_against_batch": last_box("engine_injected_wrong", "engine_batch_post"),
        "right_against_batch": last_box("engine_injected_right", "engine_batch_post"),
        "wrong_against_sequential": last_box("engine_injected_wrong", "engine_sequential_post"),
        "sequential_against_batch": last_box("engine_sequential_post", "engine_batch_post"),
        "worst_rule_wrong_minus_right": last_box("engine_injected_wrong_worst", "engine_injected_right_worst"),
        "worst_minus_best_rule_wrong": last_box("engine_injected_wrong_worst", "engine_injected_wrong"),
        "worst_minus_best_rule_right": last_box("engine_injected_right_worst", "engine_injected_right"),
        "evaluations_per_sequence": {cell: float(np.mean([s["evaluations"][cell] for scene in records
                                                           for s in scene]))
                                     for cell in (*INJECTION_CELLS, "engine_batch_post", "engine_sequential_post")},
        "lineage_trace": injection_trace_means(records)}
    locality = {}
    for kind in ("camera", "sonar", "double"):
        rows = [(e[m]["change_on_difference"], e[m]["change_in_box"]) for r in metamers.get(kind, [])
                for e in r["runs"] for m in ("A", "B")]
        locality[kind] = (float(sum(a for a, _ in rows) / sum(b for _, b in rows))
                          if rows and sum(b for _, b in rows) > 0 else None)
    secondary["revision_tests"]["locality_share_on_difference"] = locality
    secondary["revision_mechanism_metamers"] = metamer_lineage(metamers)
    secondary["detection_weighted"] = detection(metamers, settings, key="max_surprise")
    # R1-R4 over the pairs whose every run committed at least one hypothesis: revision of a held belief, without the
    # runs where the second sensor builds a belief from none (AMENDMENT_1.md)
    held = {kind: [r for r in metamers.get(kind, [])
                   if all(e[m]["commit_support"] > 0 for e in r["runs"] for m in ("A", "B"))]
            for kind in ("camera", "sonar", "double")}
    secondary["metamers_with_non_empty_commits"] = {
        "share_of_pairs": {kind: len(held[kind]) / len(metamers[kind]) if metamers.get(kind) else None
                           for kind in held},
        "R1_camera_wrong": metamer_pair_contrast(held, "camera", settings),
        "R2_sonar_wrong": metamer_pair_contrast(held, "sonar", settings),
        "R3_doubly_ambiguous": metamer_pair_contrast(held, "double", settings),
        "R4_detection": detection(held, settings)}
    doubles = [e for r in metamers.get("double", []) for e in r["runs"]]
    secondary["double_metamer_calibration"] = {
        "mean_p_on_difference_committed": finite_mean([e[m]["p_commit"] for e in doubles for m in ("A", "B")]),
        "mean_p_on_difference_revised": finite_mean([e[m]["p_revised"] for e in doubles for m in ("A", "B")]),
        "pair_level_optimum": .5,
        "share_runs_both_completions_in_support": finite_mean(
            [float(e[m]["mass_on_A"] >= .01 and e[m]["mass_on_B"] >= .01) for e in doubles for m in ("A", "B")]),
        "share_runs_any_completion_in_support": finite_mean(
            [float(e[m]["mass_on_A"] > 0 or e[m]["mass_on_B"] > 0) for e in doubles for m in ("A", "B")])}
    secondary["metamer_trunk_reference"] = {}
    for kind in ("camera", "sonar", "double"):
        rows = [(sum(e[m]["trunk_both"] for m in ("A", "B")), sum(e[m]["trunk_commit"] for m in ("A", "B")),
                 2. * e["difference_pixels"]) for r in metamers.get(kind, []) for e in r["runs"]]
        if rows:
            both, com, den = (np.array(v) for v in zip(*rows))
            secondary["metamer_trunk_reference"][kind] = {"trunk_both": float(both.sum() / den.sum()),
                                                          "trunk_single_sensor": float(com.sum() / den.sum())}
    # active perception
    for protocol, (prefix, _, _) in ACTIVE_PROTOCOLS.items():
        block = {}
        for policy in POLICIES + ("oracle_PRIVILEGED",):
            cell = f"{prefix}{policy}"
            block[policy] = {
                "box_all_frames": level(raw, names, cell, box, picks),
                "box_last": level(raw, names, cell, box, picks, True),
                "online_curve": [float(sum(s["active_curves"][cell][t] for scene in records for s in scene)
                                       / max(sum(s["box_counts"][t] for scene in records for s in scene), 1.))
                                 for t in range(T)],
                "pose_shares": {pose: finite_mean([float(np.mean([p == pose for p in s["active_poses"][cell]]))
                                                   for scene in records for s in scene]) for pose in POSE_ORDER}}
        for other in ("south", "round_robin", "random", "oracle_PRIVILEGED"):
            block[f"eig_minus_{other}"] = contrast(raw, names, f"{prefix}eig", f"{prefix}{other}", box, picks)
            block[f"eig_minus_{other}_last"] = contrast(raw, names, f"{prefix}eig", f"{prefix}{other}", box, picks,
                                                        last=True)
        # the same contrasts over the sequences where every policy's belief ends holding a hypothesis (an empty
        # support gives every policy the same maps; AMENDMENT_1.md)
        found = np.array([[all(s["final_support"][f"{prefix}{p}"] > 0 for p in POLICIES + ("oracle_PRIVILEGED",))
                           for s in scene] for scene in records], dtype=np.float64)
        kept = {**raw, **{k: raw[k] * found[..., None, None] for k in ("engine_sse", "engine_sse_last")},
                **{k: raw[k] * found[..., None] for k in ("counts", "counts_last")}}
        block["non_empty"] = {"share_of_sequences": float(found.mean()) if found.size else None}
        for other in ("south", "round_robin", "random", "oracle_PRIVILEGED"):
            block["non_empty"][f"eig_minus_{other}"] = contrast(kept, names, f"{prefix}eig", f"{prefix}{other}", box,
                                                                picks)
            block["non_empty"][f"eig_minus_{other}_last"] = contrast(kept, names, f"{prefix}eig", f"{prefix}{other}",
                                                                     box, picks, last=True)
        secondary["active"][protocol] = block
    # imagination
    for h in range(T - FORECAST_NOW - 1):
        den = scene_sums(records, lambda s: s["forecast"]["box_count"][h])
        b = scene_sums(records, lambda s: s["forecast"]["occupancy_belief"][h])
        z = scene_sums(records, lambda s: s["forecast"]["occupancy_frozen"][h])
        cd = scene_sums(records, lambda s: s["forecast"]["camera_count"][h])
        cb = scene_sums(records, lambda s: s["forecast"]["camera_belief"][h])
        pd = scene_sums(records, lambda s: s["forecast"]["camera_persistence_count"][h])
        pb = scene_sums(records, lambda s: s["forecast"]["camera_persistence"][h])
        sd = scene_sums(records, lambda s: s["forecast"]["sonar_count"][h])
        sb = scene_sums(records, lambda s: s["forecast"]["sonar_belief"][h])
        sz = scene_sums(records, lambda s: s["forecast"]["sonar_frozen"][h])
        secondary["forecast"][f"horizon_{h + 1}"] = {
            "occupancy_box_brier": ratio_entry(b, den, picks), "occupancy_frozen_box_brier": ratio_entry(z, den, picks),
            "occupancy_belief_minus_frozen": difference_entry(b, z, den, picks),
            "camera_mse": ratio_entry(cb, cd, picks), "camera_persistence_mse": ratio_entry(pb, pd, picks),
            "sonar_log_score_per_pixel": ratio_entry(sb, sd, picks),
            "sonar_frozen_log_score_per_pixel": ratio_entry(sz, sd, picks),
            "sonar_belief_minus_frozen": difference_entry(sb, sz, sd, picks),
            "mask_agreement": finite_mean([s["forecast"]["mask_agreement"][h] for scene in records for s in scene])}
    cm_den = scene_sums(records, lambda s: s["cross_modal"]["count"])
    secondary["cross_modal_camera_to_sonar"] = {
        "matched_log_score_per_pixel": ratio_entry(scene_sums(records, lambda s: s["cross_modal"]["matched"]), cm_den,
                                                   picks),
        "partner_log_score_per_pixel": ratio_entry(scene_sums(records, lambda s: s["cross_modal"]["partner"]), cm_den,
                                                   picks),
        "matched_minus_partner": difference_entry(scene_sums(records, lambda s: s["cross_modal"]["matched"]),
                                                  scene_sums(records, lambda s: s["cross_modal"]["partner"]), cm_den,
                                                  picks)}

    def found(s):               # both camera-only beliefs hold a hypothesis: an object predicts the sonar on both sides
        return s["cross_modal"]["matched_support"] > 0 and s["cross_modal"]["partner_support"] > 0

    def when_found(key):
        return scene_sums(records, lambda s: s["cross_modal"][key] if found(s) else 0.)

    secondary["cross_modal_camera_to_sonar"]["both_beliefs_non_empty"] = {
        "share_of_sequences": finite_mean([float(found(s)) for scene in records for s in scene]),
        "matched_log_score_per_pixel": ratio_entry(when_found("matched"), when_found("count"), picks),
        "partner_log_score_per_pixel": ratio_entry(when_found("partner"), when_found("count"), picks),
        "matched_minus_partner": difference_entry(when_found("matched"), when_found("partner"), when_found("count"),
                                                  picks)}
    secondary["hypothesis_coverage"] = {
        "share_truth_exactly_in_support": finite_mean([float(s["coverage"]["exact_in_support"])
                                                       for scene in records for s in scene]),
        "mean_mass_on_truth": finite_mean([s["coverage"]["mass_on_truth"] for scene in records for s in scene]),
        "mean_best_last_frame_iou": finite_mean([s["coverage"]["best_last_iou"] for scene in records
                                                 for s in scene]),
        "coherence": "by construction: every hypothesis is one rigid object on the simulator's motion rule"}
    sequences = [s for scene in records for s in scene]
    secondary["empty_support"] = {
        "note": "share of sequences whose belief ends with no hypothesis (it then predicts the empty scene; "
                "AMENDMENT_1.md)",
        "by_cell": {cell: finite_mean([float(s["final_support"][cell] == 0) for s in sequences])
                    for cell in ENGINE_CELLS},
        "cross_modal_matched": finite_mean([float(s["cross_modal"]["matched_support"] == 0) for s in sequences]),
        "cross_modal_partner": finite_mean([float(s["cross_modal"]["partner_support"] == 0) for s in sequences]),
        "engine_at_forecast_frame": finite_mean([float(s["support_by_step"][FORECAST_NOW] == 0) for s in sequences]),
        "injected": {cell: finite_mean([float(s["injected_support"][cell] == 0) for s in sequences])
                     for cell in INJECTION_CELLS},
        "metamer_commit": {kind: finite_mean([float(e[m]["commit_support"] == 0) for r in metamers.get(kind, [])
                                              for e in r["runs"] for m in ("A", "B")])
                           for kind in ("camera", "sonar", "double")}}
    # faults: detection AUROC (the runs with learned arbitration; trivial detector on the same observations)
    faults = [f for scene in records for s in scene for f in s["faults"] if f[0] == "engine_faults"]
    secondary["fault_detection"] = {}
    for sensor in ("camera", "sonar"):
        sel = [f for f in faults if f[1] == sensor]
        secondary["fault_detection"][sensor] = {
            "auroc_learned": auroc([f[3] for f in sel], [f[5] for f in sel]) if sel else None,
            "auroc_trivial": auroc([f[4] for f in sel], [f[5] for f in sel]) if sel else None,
            "fault_share_of_observations": finite_mean([float(f[5]) for f in sel])}
    parameters = [p for scene in records for s in scene for p in s["fault_parameters"]]
    secondary["fault_detection"]["share_of_faults_inside_training_ranges"] = finite_mean([float(p[3])
                                                                                          for p in parameters])
    for f, family in enumerate(FAMILIES):
        mask = np.array([[s["family"] == family for s in scene] for scene in records], dtype=np.float64)
        def fam(cell):
            n, d = cell_terms({**raw, **{k: raw[k] * mask[..., None, None] if k.endswith("sse") or "sse_" in k
                                         else raw[k] for k in ("engine_sse", "base_sse")},
                               "counts": raw["counts"] * mask[..., None]}, names, cell, box)
            return float(n.sum() / d.sum()) if d.sum() > 0 else None
        secondary["by_family"][family] = {cell: fam(cell) for cell in ("engine", "fusion", "late_pooled", "shared",
                                                                       "trunk")}
    secondary["compute"] = {
        "mean_evaluations_per_sequence": {cell: finite_mean([s["evaluations"][cell] for scene in records
                                                             for s in scene]) for cell in ENGINE_CELLS},
        "mean_cpu_seconds_per_sequence": {cell: finite_mean([s["cpu_seconds"][cell] for scene in records
                                                             for s in scene]) for cell in ENGINE_CELLS}}
    return {"primaries": primaries, "verdicts": verdicts, "secondary": secondary,
            "scenes": int(raw["counts"].shape[0]),
            "metamer_acceptance": outputs["metamers"][1] if outputs["metamers"] else None,
            "metamer_search": outputs["metamers"][2] if outputs["metamers"] else None}


def finite_mean(values):
    values = np.asarray([v for v in values if v is not None], dtype=np.float64)
    values = values[np.isfinite(values)]
    return float(values.mean()) if len(values) else None


# ----------------------------------------------------------------------------- runs, the pilot rule and verify

def environment():
    return {"python": platform.python_version(), "platform": platform.platform(),
            "versions": {n: importlib.metadata.version(n) for n in ("numpy", "torch")}}


def save_run(output, settings, raw, outputs, summary, seconds):
    np.savez_compressed(output / "raw.npz", **raw)
    write_json(output / "records.json", clean_json({k: v for k, v in outputs.items() if k != "metamers"}))
    write_json(output / "metamers.json", clean_json(outputs["metamers"]))
    write_json(output / "summary.json", clean_json(summary))
    write_json(output / "run_record.json", {"seconds": round(seconds, 1), "environment": environment()})
    names = ("settings_used.json", "raw.npz", "records.json", "metamers.json", "summary.json")
    write_json(output / "artifact_sha256.json", {n: sha(output / n) for n in names})


def projected_seconds(n, timing):
    """The test run's projected seconds at n scenes from a pilot's timing record."""
    scale = METAMER_PAIRS["test"] / timing["metamer_pairs"]
    return timing["context_seconds"] + n * timing["scene_seconds"] / timing["scenes"] + scale * timing["metamer_seconds"]


def pilot_rule(summary, timing):
    rule = PILOT_RULE
    pilot_scenes = timing["scenes"]
    within = [n for n in rule["candidates"] if projected_seconds(n, timing) <= rule["time_cap_minutes"] * 60]
    precise = []
    for n in within:
        ok = True
        for cid in rule["contrasts"]:
            e = summary["primaries"][cid]
            if e["estimate"] is None or e["half_width"] is None:
                ok = False
                continue
            ok &= e["half_width"] * np.sqrt(pilot_scenes / n) <= max(.25 * abs(e["estimate"]), rule["floors"][cid])
        if ok:
            precise.append(n)
    if precise:
        return precise[0], "precision rule met"
    if within:
        return within[-1], "largest candidate within the cap (precision rule not met)"
    return rule["candidates"][0], "FLAG: no candidate within the time cap"


def run(mode, output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"{output} exists; use a new run folder")
    if mode == "test":
        if not PROTOCOL_FILE.exists():
            raise FileNotFoundError("freeze the protocol (--write-protocol) before the test run")
        settings = json.loads(PROTOCOL_FILE.read_text())
        if settings != protocol_settings("test"):
            raise AssertionError("the frozen protocol differs from the current settings (code, calibration or "
                                 "checkpoints changed)")
    else:
        settings = protocol_settings(mode)
    check_inputs(settings)
    output.mkdir(parents=True)
    write_json(output / "settings_used.json", settings)
    log_path = output / "execution.log"
    device = pick_device()
    log(f"Stage 9 integrated evaluation -> {output} (mode={mode}, device={device})", log_path)
    started = time.time()
    raw, outputs = evaluate(settings, output, device, log_path=log_path)
    summary = summarize(raw, outputs, settings)
    seconds = time.time() - started
    save_run(output, settings, raw, outputs, summary, seconds)
    log(f"evaluation finished in {seconds:.0f} s; verdicts {summary['verdicts']}", log_path)
    if mode == "pilot":
        timing = outputs["timing"]
        n, reason = pilot_rule(summary, timing)
        projection = {str(c): round(projected_seconds(c, timing) / 60, 1) for c in PILOT_RULE["candidates"]}
        write_json(output / "pilot.json", clean_json({"settings": settings, "seconds": seconds, "timing": timing,
                                                      "projected_test_minutes": projection,
                                                      "primaries": summary["primaries"],
                                                      "recommended_test_scenes": n, "reason": reason}))
        log(f"pilot: recommended test scenes {n} ({reason}); projected minutes {projection}", log_path)
    return summary


def strip_seconds(value):
    """A JSON value without its "cpu_seconds" entries (process times never replay)."""
    if isinstance(value, dict):
        return {k: strip_seconds(v) for k, v in value.items() if k != "cpu_seconds"}
    if isinstance(value, list):
        return [strip_seconds(v) for v in value]
    return value


def as_saved(value):
    """A value as it reads back from the run's JSON files."""
    return json.loads(json.dumps(clean_json(value), allow_nan=False))


def settings_mismatch(used, fresh):
    """The sorted keys whose values differ between two settings records (a key missing on one side differs)."""
    return sorted(k for k in set(used) | set(fresh) if used.get(k) != fresh.get(k))


def verify(output):
    """Hashes; the run's settings equal freshly built ones (and, for the test, the frozen protocol): the code,
    calibration, checkpoints and rules are unchanged; the inputs check; the summary recomputes from the saved raw
    arrays and records; the replay scenes regenerate and re-score bit for bit, their records included (process times
    excepted); the metamer pair set regenerates and the first pair of each kind re-runs bit for bit."""
    output = Path(output).resolve()
    manifest = json.loads((output / "artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(output / name) != digest:
            raise AssertionError(f"artifact changed: {name}")
    settings = json.loads((output / "settings_used.json").read_text())
    changed = [n for n, d in settings["analysis_code_sha256"].items() if sha(ROOT / n) != d]
    if changed:
        raise AssertionError(f"analysis code changed: {changed}")
    mismatched = settings_mismatch(settings, protocol_settings(settings["mode"]))
    if mismatched:
        raise AssertionError(f"the run's settings differ from freshly built ones: {mismatched}")
    check_inputs(settings)
    if settings["mode"] == "test" and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("the run's settings differ from the frozen protocol")
    raw = dict(np.load(output / "raw.npz"))
    records = json.loads((output / "records.json").read_text())
    metamers = json.loads((output / "metamers.json").read_text())
    outputs = {**records, "metamers": metamers}
    summary = clean_json(summarize(raw, outputs, settings))
    if summary != json.loads((output / "summary.json").read_text()):
        raise AssertionError("the summary does not recompute from the saved raw arrays")
    device = pick_device()
    replay_raw, replay = evaluate(settings, output, device, scenes=range(settings["replay"]["scenes"]))
    for k in replay_raw:
        saved = raw[k][:len(replay_raw[k])]
        if replay_raw[k].shape != saved.shape:
            raise AssertionError(f"replay shape differs in {k}")
        if k.startswith("base_"):            # the networks run on MPS: a relative tolerance of 1e-6, as in 9.2
            if not np.allclose(replay_raw[k], saved, rtol=1e-6, atol=0.):
                raise AssertionError(f"replay differs in {k} beyond 1e-6 (relative)")
        elif not np.array_equal(replay_raw[k], saved):      # the engine runs on CPU: bit for bit
            raise AssertionError(f"replay differs in {k}")
    if replay["scene_digests"] != records["scene_digests"][:len(replay["scene_digests"])]:
        raise AssertionError("replay scene data differ")
    if replay["engine_digests"] != records["engine_digests"][:len(replay["engine_digests"])]:
        raise AssertionError("replay engine outputs differ")
    replayed = strip_seconds(as_saved(replay["sequences"]))
    if replayed != strip_seconds(records["sequences"][:len(replayed)]):
        raise AssertionError("the replayed scenes' records differ (process times excepted)")
    with get_context("spawn").Pool(RENDER_WORKERS) as pool:
        pairs, _ = metamer_pairs_of(settings, {"render_pool": pool, "experience": experience()})
        if metamer_digest(pairs) != metamers[2]["pairs_sha256"]:
            raise AssertionError("the metamer pair set does not regenerate")
        firsts = {kind: (items[0], pool.map(metamer_task, [items[0][2:4]])[0]) for kind, items in pairs.items()
                  if items}
    sequence_init(settings["calibration_run"], settings["engine_trunk"])
    for kind, (item, members) in sorted(firsts.items()):
        rerun = as_saved(metamer_task_engine(metamer_engine_task(kind, item, members)))
        if rerun != metamers[0][kind][0]["runs"]:
            raise AssertionError(f"the first {kind} metamer pair does not re-run bit for bit")
    print(f"verified {output}: artifacts, settings, code, inputs, summary recomputation, the metamer pair set and the "
          f"first pair of each kind re-run, and {len(replay['scene_digests'])} replayed scene(s) (engine and records "
          "bit for bit, networks within 1e-6)")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--calibrate", action="store_true")
    parser.add_argument("--trunk", help="--calibrate: the trunk checkpoint (default: the mode's engine trunk)")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--write-protocol", action="store_true")
    parser.add_argument("--output")
    parser.add_argument("--verify")
    args = parser.parse_args()
    if args.calibrate:
        if args.trunk:
            trunk = ROOT / args.trunk
        elif args.smoke:
            arms, chosen = sweep_checkpoints()
            trunk = ROOT / arms[chosen]
        else:
            trunk = ROOT / final_checkpoints()[0]
        calibrate(args.output, args.smoke, trunk)
    elif args.write_protocol:
        write_protocol()
    elif args.verify:
        verify(args.verify)
    elif args.output:
        run("smoke" if args.smoke else "pilot" if args.pilot else "test", args.output)
    else:
        parser.error("nothing to do")


if __name__ == "__main__":
    main()
