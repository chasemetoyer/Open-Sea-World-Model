"""Stage 9.2: shared latent world representation. The single test evaluation, statistics, report and verify.

Usage, from the repository root:
  .venv/bin/python experiments/stage_9_2.py --smoke --output results/stage_9_2/<smoke run>
  .venv/bin/python experiments/stage_9_2.py --pilot --output results/stage_9_2/<pilot run>
  .venv/bin/python experiments/stage_9_2.py --write-protocol
  .venv/bin/python experiments/stage_9_2.py --output results/stage_9_2/<test run>
  .venv/bin/python experiments/stage_9_2.py --finish results/stage_9_2/<run>
  .venv/bin/python experiments/stage_9_2.py --verify results/stage_9_2/<run>

**Inputs of every network: public only.** Each reads src/underwater_fusion.py pack_inputs of the camera frames and
validity masks and of the sonar features and coverage.
- SharedLatentNet: the three seeds of the frozen Stage 9.2 training run, and each seed's untrained initial weights (its
  own L3 null). The smoke mode reads a smoke training run.
- FusionNet: the three Stage 9.1 seeds. They give the occupancy validity check and an agreement reference.
- The bare broad single-sensor networks (Stage 7.7C v2_broad, Stage 8.4 broad): an agreement reference.

**PRIVILEGED** (labelled; never an input): the sonar noise floor, the mean features of the true scene over fresh noise
draws. K7: never the scene's own noise seed. Its outputs carry the label in their names (floor_PRIVILEGED).

**L3** is scored with pair-level matching trials (src/underwater_shared_latent_kit.py pair_trials), adopted before any
freeze on 2026-12-07 after the evaluation review: in the roadmap's per-anchor trials, the state that the two partner
sequences share (same trajectory and draws) masks the shape signal. The per-anchor form is kept as a secondary.

**Evaluator-only** (scoring only): the latent occupancy and positions, the true acoustic regions, the Stage 7.7A box
categories and the Stage 8.5 bins.
"""
import argparse
import hashlib
import importlib.metadata
import json
from multiprocessing import get_context
from pathlib import Path
import platform
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import experiments.stage_9_1_train as training_9_1
import experiments.stage_9_2_train as training
from experiments.stage_7_2 import clean_json, log, pick_device, predict, sha, write_json
from experiments.stage_7_7a import DILATION
from experiments.stage_7_7c import checkpoint_paths as optical_checkpoints
from experiments.stage_7_7c import compositions_shapes as optical_compositions
from experiments.stage_7_7c import load_networks as load_optical_networks
from experiments.stage_7_7c import scene_arrays as optical_scene_arrays
from experiments.stage_7_7c_train import NETWORK_SEEDS_7_7C
from experiments.stage_8_2_train import load_network
from experiments.stage_8_4 import TRAINING_RUN as STAGE_8_4_RUN, broad_paths
from experiments.stage_8_4 import training_artifacts as stage_8_4_artifacts
from experiments.stage_8_4_train import experience
from experiments.stage_8_5 import BINS, CLASSES, RANGE_EDGES_M, bin_index, network_outputs, region_bins, temporal
from experiments.stage_9_1 import (
    ACOUSTIC, CONFIG, K2_MIN_SHARE, LAST_FRAME, MAX_METAMER_CANDIDATES, METAMER_FRACTIONS, MIN_DEFINED_REPLICATES,
    MIN_SCENES_WITH_PIXELS, NOMINAL, OPTICAL, PILOT_SCENES, POSE, REGIONS as REGIONS_9_1, REPLAY_SCENES, SMOKE_SCENES,
    TRAINING_RUN as FUSION_RUN, WORKERS, binned, cross_inputs, fusion_paths, metamer_bases, metamer_task, packets_equal,
    partner_index, sensor_identical,
)
from src.underwater_benchmark import CARDINAL_VELOCITIES, TEST_OCCLUSION_FRACTIONS, draw_scene, frozen_polygon_family
from src.underwater_fusion import load_fusion, pack_inputs, predict_fusion
from src.underwater_fusion_kit import (
    ECE_BINS, METAMER_KINDS, calibration_sums, difference_pixels, expected_calibration_error,
)
from src.underwater_memory import pixel_categories
from src.underwater_modality_comparison import range_bands
from src.underwater_multimodal import check_tall_objects
from src.underwater_shared_latent import load_shared, predict_shared, presence
from src.underwater_shared_latent_kit import (
    EDIT_SIGNS, FLOOR_CORRECTION, FLOOR_DRAWS, REVERSIBLE_KINDS, acoustic_footprint, agreement_trials, auroc,
    flag_qualifiers, flag_scores, masked_brier, masked_sse, noise_floor_features, pair_trials, two_choice,
    two_way_pair, unit_frames,
)
from src.underwater_sonar import environment_description
from src.underwater_sonar_imagination import FAMILIES, acoustic_scene
from src.underwater_sonar_perception import LIT, OBSERVED, VALIDATION_SEED_8_2, coverage_map
from src.underwater_sonar_reference import render_test_sequence

# ----------------------------------------------------------------------------- seeds of Stage 9.2 (fresh; scanned)

TEST_SEED_9_2 = 920300
TEST_SHAPES_SEED_9_2 = 920400
METAMER_SEED_9_2 = 920700
METAMER_SHAPES_SEED_9_2 = 920710
FLOOR_SEED_9_2 = 920800
BOOTSTRAP_SEED_9_2 = 920900
SMOKE_SEEDS_9_2 = {"smoke_test": 929903, "smoke_test_shapes": 929904, "smoke_metamers": 929905,
                   "smoke_metamer_shapes": 929906, "pilot": 929907, "pilot_shapes": 929908, "pilot_metamers": 929909,
                   "pilot_metamer_shapes": 929910, "smoke_floor": 929913, "pilot_floor": 929914, "unit_tests": 929915,
                   "unit_test_shapes": 929916, "feasibility_metamers": 929917, "feasibility_metamer_shapes": 929918}

METAMER_PAIRS = {"test": 64, "pilot": 8, "smoke": 4}    # per kind; camera and sonar pairs alternate direction

# ----------------------------------------------------------------------------- runs, files and constants

TRAINING_RUN = "results/stage_9_2/20261207_shared_v1"              # the frozen SharedLatentNet training (three seeds)
SMOKE_TRAINING_RUN = "results/stage_9_2/smoke_train_modal_20261207_e"   # two seeds, two epochs on Modal, smoke data
PILOT_RUN = "results/stage_9_2/pilot_20261207"                     # the power pilot: its pilot.json sets the scene count
PROTOCOL_FILE = ROOT / "research" / "stage_9_2" / "protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_9_2"
ANALYSIS_CODE = ("src/underwater_shared_latent.py", "src/underwater_shared_latent_kit.py", "src/underwater_fusion.py",
                 "src/underwater_fusion_kit.py", "experiments/stage_9_2.py", "experiments/stage_9_2_train.py")
REVEALS = (1, 3, 6)                     # the first-k reveals (0 and 12 are the single-sensor and both encodings)
RUNGS = ("matched", "partner", "cross", "none")
DIRECTIONS = ("camera_to_sonar", "sonar_to_camera")
FLAG_KINDS = {"camera": "L4", "sonar": "L5"}
BLIND = {"camera": "camera_only", "sonar": "sonar_only", "double": "both"}
MIN_FLAG_PAIRS = 10                     # L4 and L5: fewer defined pairs give an undefined verdict


def _groups():
    o, a = NOMINAL
    shared = ([("shared", oc, ac) for oc in OPTICAL for ac in ACOUSTIC]
              + [("shared_camera_only", oc, "-") for oc in OPTICAL]
              + [("shared_sonar_only", "-", ac) for ac in ACOUSTIC]
              + [("shared_none", "-", "-"), ("shared_cross_camera_only", o, "-"), ("shared_cross_sonar_only", "-", a)]
              + [(f"shared_sonar_first{k}", o, a) for k in REVEALS] + [(f"shared_camera_first{k}", o, a) for k in REVEALS])
    initial = [("initial_camera_only", o, "-"), ("initial_sonar_only", "-", a)]
    fusion = ([("fusion", oc, ac) for oc in OPTICAL for ac in ACOUSTIC] + [("fusion_camera_only", oc, "-") for oc in OPTICAL]
              + [("fusion_sonar_only", "-", ac) for ac in ACOUSTIC])
    return shared, initial, fusion


SHARED_GROUPS, INITIAL_GROUPS, FUSION_GROUPS = _groups()
FROZEN_CELLS = [("optical_broad", NOMINAL[0], "-"), ("acoustic_broad", "-", NOMINAL[1])]
CELLS = [c for c in SHARED_GROUPS if "_cross_" not in c[0]] + FUSION_GROUPS + FROZEN_CELLS
CELL_INDEX = {cell: i for i, cell in enumerate(CELLS)}
REVEAL_CELLS = {
    "sonar": [("shared_camera_only", NOMINAL[0], "-")] + [(f"shared_sonar_first{k}", *NOMINAL) for k in REVEALS]
             + [("shared", *NOMINAL)],
    "camera": [("shared_sonar_only", "-", NOMINAL[1])] + [(f"shared_camera_first{k}", *NOMINAL) for k in REVEALS]
              + [("shared", *NOMINAL)]}
REVEAL_COUNTS = (0, *REVEALS, 12)
LAST_CELLS = list(dict.fromkeys(REVEAL_CELLS["sonar"] + REVEAL_CELLS["camera"]))
LAST_INDEX = {cell: i for i, cell in enumerate(LAST_CELLS)}
ECE_SYSTEMS = ("shared", "shared_camera_only", "shared_sonar_only", "fusion", "fusion_camera_only", "fusion_sonar_only")
ECE_REGIONS = ("box", "camera_not_yet", "prior_only")
SHARED_TRIALS = ("l3_trained", "l3_initial", "occupancy_shared", "cross_scene", "other_family", "within_camera",
                 "within_sonar")
METAMER_SYSTEMS = ("shared", "shared_camera_only", "shared_sonar_only", "fusion", "fusion_camera_only",
                   "fusion_sonar_only")
METAMER_CONTROLS = ("blind", "none", "other_pair")


def nominal_cell(system):
    """The cell of a system at the nominal pair (single-sensor systems carry '-' for the other sensor)."""
    o, a = NOMINAL
    for cell in ((system, o, a), (system, o, "-"), (system, "-", a), (system, "-", "-")):
        if cell in CELL_INDEX or cell in SHARED_GROUPS or cell in INITIAL_GROUPS:
            return cell
    raise KeyError(system)


def encoding_of(system):
    """The presence encoding of a group: shared_camera_only -> camera_only, fusion -> both, shared_cross_x -> x."""
    name = system.split("_", 1)[1] if "_" in system else ""
    return name.removeprefix("cross_") or "both"


# ----------------------------------------------------------------------------- regions, contrasts and rules

REGIONS = {**REGIONS_9_1,
           "camera_unseen_now": {"camera": ["before", "not_yet"],
                                 "meaning": "every box pixel the camera does not see at the frame (memory or prior)"}}


def regions_with_classes():
    out = {}
    for name, spec in REGIONS.items():
        out[name] = region_bins(spec.get("camera"), spec.get("sonar"))
        for cls in CLASSES:
            out[f"{name}_{cls}"] = region_bins(spec.get("camera"), spec.get("sonar"), classes=(cls,))
    return out


PRIMARY = {
    "L1_camera_to_sonar": {"negative": "matched camera predicts the sonar better",
                           "positive": "partner-mismatched camera predicts the sonar better"},
    "L2_sonar_to_camera": {"negative": "matched sonar predicts the camera better",
                           "positive": "partner-mismatched sonar predicts the camera better"},
    "L3_encoding_agreement": {"negative": "the untrained encodings agree more",
                              "positive": "the trained encodings agree more than the untrained ones"},
    "L4_camera_metamers": {"negative": "flags the member its own belief favours",
                           "positive": "flags the member its own belief disfavours"},
    "L5_sonar_metamers": {"negative": "flags the member its own belief favours",
                          "positive": "flags the member its own belief disfavours"},
}
VALIDITY_ENCODINGS = ("both", "camera_only", "sonar_only")
VALIDITY_MARGIN = .10
WORDING = {
    "every_claim": "Every claim names its contrast, region, condition pair and system.",
    "L1_L2_negative": "One sensor carries scene-specific shape information that predicts the other sensor's "
                      "observations. Absolute errors are not claims: the camera cannot know the acoustic condition or "
                      "the target strength, and the sonar cannot know colour.",
    "L3_positive": "The two encoders share a latent space beyond what an untrained network gets from the common pixel "
                   "grid. It does not show that the shared state tells which recordings belong together better than "
                   "two separately formed beliefs do (see the output-level references).",
    "L4_L5_positive": "The cross-modal prediction flags the surprising member. This is detection only; revision is 9.6.",
    "L4_L5_edited": "If the share of pairs whose disfavoured member is the edited one is at least 0.9, L4 and L5 are "
                    "worded as flagging the edited member (the one that departs from the model's typical completion), "
                    "not as tracking a belief that varies from scene to scene.",
    "L4_L5_size": "L4 and L5 are worded as following the model's belief rather than object size only if both size "
                  f"subgroups' flag shares exceed 0.5 with at least {MIN_FLAG_PAIRS} pairs each.",
    "validity": f"If SharedLatentNet's occupancy is not shown non-inferior to FusionNet's (upper 95% bound of the box "
                f"Brier difference below {VALIDITY_MARGIN:.0%} of FusionNet's, for both, camera only and sonar only at "
                "the nominal pair), no 'better world representation' wording is used. L1-L5 are unchanged.",
}
PILOT_RULE = {"candidates": [48, 96, 144, 192, 240], "contrasts": ["L1_camera_to_sonar", "L2_sonar_to_camera",
                                                                   "L3_encoding_agreement"],
              "time_cap_minutes": 120, "reserved_minutes": 20,
              "rule": "the smallest candidate n within the time cap (n x scene seconds <= cap - reserved minutes, the "
                      "reserve covering the context and the metamers) at which every listed primary meets the "
                      "precision rule: a defined pilot verdict (pixels in >= 10 scenes, >= 99% of replicates defined) "
                      "and pilot half-width x sqrt(pilot scenes / n) <= max(0.25 |estimate|, floor). Floors: L1 and "
                      "L2, 0.1% of the mean squared error of a model-free constant predictor (each channel's pooled "
                      "mean of the actual observations in the region over the pilot scenes; evaluator-only); L3, "
                      "0.02. The floors only stop an unbounded demand for an estimate near zero: a floor large against "
                      "the effects would pick the smallest scene count exactly when the effects are smallest. Else the "
                      "largest candidate within the cap. If no candidate is within the cap, the smallest is "
                      "recommended and pilot.json flags it. L4 and L5 are fixed by the 64 pairs per kind.",
              "floor_share_of_constant": .001, "l3_floor": .02}


# ----------------------------------------------------------------------------- settings

def training_run(mode):
    return SMOKE_TRAINING_RUN if mode == "smoke" else TRAINING_RUN


def shared_paths(run):
    folder = ROOT / run / "training"
    settings = json.loads((folder / "training_protocol_used.json").read_text())
    return list(training.checkpoint_paths(folder, settings).values()), settings


def frozen_inputs(mode):
    run = training_run(mode)
    files = [f"{run}/training/training_artifact_sha256.json", f"{run}/training/training_protocol_used.json",
             f"{FUSION_RUN}/training/training_artifact_sha256.json", training.STAGE_9_1_TRAINING + "/dataset_sha256.json",
             str(training_9_1.TRAINING_PROTOCOL_FILE.relative_to(ROOT))]
    files += [str(p.relative_to(ROOT)) for p in shared_paths(run)[0]]
    files += [str(p.relative_to(ROOT)) for p in fusion_paths()]
    files += [str(p.relative_to(ROOT)) for name, p in optical_checkpoints().items() if name.startswith("v2_broad")]
    if mode != "smoke":
        files.append(str(training.TRAINING_PROTOCOL_FILE.relative_to(ROOT)))
    return {**{name: sha(ROOT / name) for name in sorted(files)}, **stage_8_4_artifacts(STAGE_8_4_RUN)}


MODE_FIELDS = ("mode", "smoke", "test_seed", "compositions_shapes_seed", "metamer_seed", "metamer_shapes_seed",
               "floor_seed", "test_scenes", "metamer_pairs", "power_pilot")


def pilot_record():
    folder = ROOT / PILOT_RUN
    used = json.loads((folder / "protocol_used.json").read_text())
    if used["mode"] != "pilot" or not (folder / "artifact_sha256.json").is_file():
        raise AssertionError("the power pilot is not a finished pilot run")
    return json.loads((folder / "pilot.json").read_text()), used


def settings_mismatch(settings, pilot_settings):
    return sorted(k for k in set(settings) | set(pilot_settings)
                  if k not in MODE_FIELDS and settings.get(k) != pilot_settings.get(k))


def check_training_code():
    """The training code must still hash to the frozen training protocol's pins (it is imported by this runner)."""
    pins = json.loads(training.TRAINING_PROTOCOL_FILE.read_text())["code_sha256"]
    changed = [name for name, digest in pins.items() if sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"the training code differs from the frozen training protocol: {changed}")


def protocol_settings(mode="test"):
    """The settings of a mode. For the test mode the scene count comes from the finished power pilot, and every other
    field outside MODE_FIELDS must equal the pilot's."""
    if mode == "test":
        record, used = pilot_record()
        folder = ROOT / PILOT_RUN
        manifest = json.loads((folder / "artifact_sha256.json").read_text())
        changed = [name for name, digest in manifest.items() if sha(folder / name) != digest]
        if changed or "pilot.json" not in manifest:
            raise AssertionError(f"the power pilot's artifacts changed since it finished: {changed}")
        pilot = {"run": PILOT_RUN, "pilot_json_sha256": sha(folder / "pilot.json"),
                 "artifact_manifest_sha256": sha(folder / "artifact_sha256.json"),
                 "recommended_test_scenes": record["recommended_test_scenes"]}
        settings = mode_settings("test", pilot)
        mismatched = settings_mismatch(settings, used)
        if mismatched:
            raise AssertionError(f"the power pilot used other settings: {mismatched}")
        return settings
    return mode_settings(mode)


def mode_settings(mode, pilot=None):
    if mode not in ("test", "pilot", "smoke"):
        raise ValueError("mode must be test, pilot or smoke")
    if mode != "smoke" and not training.MANIFEST.exists():
        raise FileNotFoundError("the protected-file snapshot of this study is missing")
    if (mode == "test") != (pilot is not None):
        raise ValueError("the test mode needs the pilot record; other modes take none")
    if mode != "smoke":
        check_training_code()
    seeds = {"test": (TEST_SEED_9_2, TEST_SHAPES_SEED_9_2, METAMER_SEED_9_2, METAMER_SHAPES_SEED_9_2, FLOOR_SEED_9_2),
             "pilot": tuple(SMOKE_SEEDS_9_2[k] for k in ("pilot", "pilot_shapes", "pilot_metamers",
                                                          "pilot_metamer_shapes", "pilot_floor")),
             "smoke": tuple(SMOKE_SEEDS_9_2[k] for k in ("smoke_test", "smoke_test_shapes", "smoke_metamers",
                                                          "smoke_metamer_shapes", "smoke_floor"))}[mode]
    run = training_run(mode)
    settings = {
        "stage": "9.2", "version": 1, "mode": mode, "smoke": mode == "smoke",
        "question": "Does one shared latent state, fed by either sensor, carry scene-specific information that predicts "
                    "the other sensor's observations, and do the two sensors' encodings of the same object agree?",
        "acoustic_environment": environment_description(CONFIG),
        "test_seed": seeds[0], "compositions_shapes_seed": seeds[1], "metamer_seed": seeds[2],
        "metamer_shapes_seed": seeds[3], "floor_seed": seeds[4],
        "test_scenes": {"test": pilot["recommended_test_scenes"] if pilot else None, "pilot": PILOT_SCENES,
                        "smoke": SMOKE_SCENES}[mode],
        "metamer_pairs": METAMER_PAIRS[mode],
        "scenes": "as Stage 9.1: experiments/stage_7_7c.py scene_arrays (camera) and src/underwater_sonar_imagination.py "
                  "acoustic_scene (the same latents); eight families x 2 shapes x 12 frames, south pose",
        "conditions": {"optical": list(OPTICAL), "acoustic": list(ACOUSTIC), "nominal_pair": list(NOMINAL)},
        "training_run": run, "fusion_training_run": FUSION_RUN,
        "systems": {
            "shared": "SharedLatentNet, every seed of the training run, public inputs only; groups: "
                      + ", ".join("|".join(g) for g in SHARED_GROUPS),
            "initial": "each seed's untrained initial weights (from its checkpoint): camera only and sonar only at the "
                       "nominal pair (the L3 null)",
            "fusion": "FusionNet, the three Stage 9.1 seeds: " + ", ".join("|".join(g) for g in FUSION_GROUPS),
            "frozen": "Stage 7.7C v2_broad (camera, nominal optical) and Stage 8.4 broad (sonar, nominal acoustic), "
                      "instance i with instance i",
            "partner": "the same scene's other shape slot of the family (same trajectory and draws): a partner-"
                       "mismatched prediction is the partner sequence's own single-sensor prediction",
            "cross": "the same family and shape slot in the next scene ((i + 1) mod N), nominal conditions",
            "batching": "one batch per group of the scene's 16 sequences, in (family, slot) order; metamer members in "
                        "batches of two (A, B)"},
        "privileged": {"labels": "every output of the floor is named floor_PRIVILEGED (summary ladders, figure)",
                       "noise_floor": f"the mean sonar features of the true scene at the nominal acoustic condition over "
                                      f"{FLOOR_DRAWS} fresh noise draws (floor_seed, (scene x 16 + sequence) x "
                                      f"{FLOOR_DRAWS} + m, 2), times {FLOOR_CORRECTION:.6f} (= {FLOOR_DRAWS}/"
                                      f"{FLOOR_DRAWS + 1}); K7: never the scene's noise seed"},
        "regions": {**{name: dict(spec) for name, spec in REGIONS.items()},
                    "definition": "evaluator-only Stage 8.5 bins inside the dilated object box (dilation "
                                  f"{DILATION}): camera temporal category (Stage 7.7A categories on the first "
                                  "condition's validity mask, as Stage 7.7C), sonar temporal category on the true "
                                  "acoustic evidence, pixel class, range band",
                    "L1": "the acoustic footprint: observed, mixed or shadow (true acoustic regions) in the sequence "
                          "or its partner, every frame",
                    "L2": "camera-valid pixels (nominal optical condition) of the dilated object box (Stage 7.7A "
                          f"categories != 0 at dilation {DILATION}), every frame",
                    "detector": "public: the covered tile (coverage > 0) for camera -> sonar, the valid camera pixels "
                                "for sonar -> camera",
                    "last_frame": LAST_FRAME},
        "metrics": {
            "L1_L2": "squared error summed over the region and the three channels, averaged over the networks, ratio "
                     "of sums over sequences and scenes; rungs: " + ", ".join(RUNGS),
            "L3": "pair-level matching trials (src/underwater_shared_latent_kit.py pair_trials): for a sequence i and "
                  "its partner j, is the true matching of camera-only and sonar-only states more similar in total "
                  "than the swapped one, sim(c_i, s_i) + sim(c_j, s_j) > sim(c_i, s_j) + sim(c_j, s_i)? sim is the "
                  "cosine of states centred by each network's validation mean of that encoding, per frame, averaged "
                  "over frames, so the trial is the sign of the frame mean of <c_i - c_j, s_i - s_j> and what the "
                  "partners share cancels; a tie scores 0.5. The trial is symmetric, so each partner pair enters "
                  "once per member, twice with one value (intervals resample scenes). Share of trials won, trained "
                  "minus each seed's own untrained weights, averaged over the networks",
            "L3_anchor_secondary": "the roadmap's per-anchor trials (is c_i closer to s_i than to s_j, and is s_i "
                                   "closer to c_i than to c_j), reported as a secondary with the same contrast",
            "partner_identity": "the share of sequences whose partner's sonar (camera) inputs at the nominal pair are "
                                "bit-identical. Such a pair carries no shape evidence for L1-L3 (an identical input "
                                "gives identical predictions, an identical target no expected difference) and dilutes "
                                "them without bias. Secondary: L1, L2 and L3 on the informative pairs, whose camera and "
                                "sonar inputs both differ",
            "ladders": "L1 and L2 per rung, with the model-free constant predictor (evaluator-only: its pixels are the "
                       "scored region) and, for L1, the PRIVILEGED floor and the share of the none-to-floor gap the "
                       "matched rung closes (gap_closed_share_PRIVILEGED)",
            "L4_L5": "per metamer pair, the blind encoding's prediction of the other sensor: its squared-error residual "
                     "against each member's actual observation (camera pairs: sonar features on the covered tile; "
                     "sonar pairs: RGB on the member's valid camera pixels), and the blind occupancy Brier on the "
                     "difference pixels; both averaged over the networks before taking signs; flag score (1 + sign "
                     "dr x sign dBrier) / 2; L = mean score - 0.5",
            "references": "agreement trials as L3 (pair-level, and the per-anchor form) with: the decoded "
                          "occupancies (similarity -MSD) of SharedLatentNet, FusionNet and the frozen networks; the "
                          "cross-scene and other-family sequence in place of the partner; within-sensor agreement "
                          "across conditions (camera low/high, sonar standard/degraded) as the upper reference",
            "detector": "the residual of the matched against the partner-mismatched prediction, both directions: "
                        "AUROC (positive = mismatched; scene bootstrap over all replicates) and the paired share",
            "brier": "plain Brier, ratio of sums, networks averaged per pixel's squared error",
            "interval": "scene bootstrap, 2,000 replicates, 95% percentile (metamers: pair bootstrap)",
            "ece": f"{ECE_BINS} equal-width bins at the nominal pair for {', '.join(ECE_SYSTEMS)} in "
                   f"{', '.join(ECE_REGIONS)}"},
        "metamers": {"kinds": list(METAMER_KINDS), "pairs_per_kind": "metamer_pairs (top level; set by the mode)",
                     "rules": "src/underwater_shared_latent_kit.py two_way_pair: direction 0 is Stage 9.1's rule, "
                              "direction 1 the reverse (camera and sonar); doubles keep 9.1's rule",
                     "edit_signs": {f"{k}_{d}": v for (k, d), v in EDIT_SIGNS.items()},
                     "draws": "a reversible kind's direction d takes draw 2 j + d with base template j; the double kind "
                              "draw j; fractions as Stage 9.1; pair p has direction p mod 2",
                     "max_candidates": MAX_METAMER_CANDIDATES,
                     "controls": {"none": "the none encoding: no sensor (object size and prior only)",
                                  "other_pair": "the blind sensor of the next pair of the same kind (member A)"},
                     "acceptance": {"K1": "every pair bit-identical in its target sensor(s) in all three conditions",
                                    "K2": f"the other sensor differs at the nominal condition for >= {K2_MIN_SHARE:.0%} "
                                          "of camera and sonar pairs",
                                    "K4": "every SharedLatentNet output (occupancy, both sensor heads, states) "
                                          "bit-identical on both members under the blind encoding",
                                    "gate": "L4 (L5) is undefined when K1 or K4 fails for camera (sonar) pairs",
                                    "record": "kit_acceptance.json reports acceptance and rejection shares of the "
                                              "candidates examined"}},
        "primary": PRIMARY, "validity": {"encodings": list(VALIDITY_ENCODINGS), "margin": VALIDITY_MARGIN,
                                         "region": "box", "pair": list(NOMINAL)},
        "verdicts": "a primary is decided when its 95% interval excludes 0; else inconclusive; undefined when fewer "
                    f"than {MIN_SCENES_WITH_PIXELS} scenes have pixels, fewer than {MIN_DEFINED_REPLICATES:.0%} of the "
                    f"replicates are defined, or (L4, L5) fewer than {MIN_FLAG_PAIRS} pairs or the kit's K1 or K4 "
                    "failing for that kind; the validity check is undefined (not a failure) when its interval is",
        "wording": WORDING, "pilot_rule": PILOT_RULE,
        "bootstrap": {"replicates": 2000, "seed": BOOTSTRAP_SEED_9_2},
        "evaluation_device": "mps (networks; required for pilot and test runs and their verifies)",
        "replay": {"scenes": REPLAY_SCENES, "relative_tolerance": 1e-6},
        "frozen_inputs_sha256": frozen_inputs(mode),
        "protected_manifest_sha256": None if mode == "smoke" else sha(training.MANIFEST),
        "training_protocol_sha256": None if mode == "smoke" else sha(training.TRAINING_PROTOCOL_FILE),
        "power_pilot": pilot,
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
    }
    return json.loads(json.dumps(settings))


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    PROTOCOL_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(PROTOCOL_FILE, protocol_settings("test"))
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


# ----------------------------------------------------------------------------- context

def validation_episodes(settings):
    """The training run's validation episodes, regenerated: Stage 9.1's 512 (K6: they must hash to Stage 9.1's
    digests), or the smoke run's own."""
    folder = ROOT / settings["training_run"] / "training"
    used = json.loads((folder / "training_protocol_used.json").read_text())
    expected = json.loads((folder / "dataset_sha256.json").read_text())["validation"]
    if used["smoke"]:
        validation = training.datasets(True)[1]
    else:
        validation = training_9_1.joint_dataset(VALIDATION_SEED_8_2, experience()[1])
        if expected != training.stage_9_1_digests()["validation"]:
            raise AssertionError("K6: the training run's validation digests differ from Stage 9.1's")
    if training.digests_of(validation) != expected:
        raise AssertionError("the validation episodes do not regenerate exactly")
    return validation


def centring_means(models, validation, coverage, device, chunk=64):
    """{(network index, encoding): [T, C, 8, 8] float64}, each network's mean shared state over the validation
    episodes for camera only and sonar only (summed in float64 in fixed chunks, batches of 32)."""
    out = {}
    count = len(validation["frames"])
    for i, model in enumerate(models):
        for encoding in ("camera_only", "sonar_only"):
            camera, sonar = presence(encoding)
            total = None
            for start in range(0, count, chunk):
                stop = min(start + chunk, count)
                shape = (stop - start, len(camera))
                packed, validity = pack_inputs(validation["frames"][start:stop], validation["masks"][start:stop],
                                               validation["features"][start:stop], coverage,
                                               np.broadcast_to(camera, shape), np.broadcast_to(sonar, shape))
                states = predict_shared(model, packed, validity, device, batch=32)["states"].astype(np.float64)
                total = states.sum(0) if total is None else total + states.sum(0)
            out[(i, encoding)] = total / count
    return out


def evaluation_context(settings, pool, device):
    paths, _ = shared_paths(settings["training_run"])
    shared = [load_shared(p, device)[0] for p in paths]
    initial = [load_shared(p, device, initial=True)[0] for p in paths]
    coverage = coverage_map(POSE, CONFIG)
    validation = validation_episodes(settings)
    means = {"trained": centring_means(shared, validation, coverage, device),
             "initial": centring_means(initial, validation, coverage, device)}
    del validation
    optical = {name: model for name, model in load_optical_networks(device).items() if name.startswith("v2_broad")}
    acoustic_settings = json.loads((ROOT / STAGE_8_4_RUN / "training" / "training_protocol_used.json").read_text())
    shapes_settings = {"compositions_shapes_seed": settings["compositions_shapes_seed"],
                       "test_scenes": settings["test_scenes"]}
    return {"shared": shared, "initial": initial, "means": means, "fusion": [load_fusion(p, device)[0]
                                                                              for p in fusion_paths()],
            "optical_broad": [optical[f"v2_broad_s{seed}"] for seed in NETWORK_SEEDS_7_7C],
            "acoustic_broad": [load_network(p, device)[0] for p in broad_paths(STAGE_8_4_RUN, acoustic_settings)],
            "held_out": optical_compositions(shapes_settings), "experience": experience(), "pool": pool,
            "device": device, "polygons": frozen_polygon_family(), "coverage": coverage,
            "bands": range_bands(POSE, RANGE_EDGES_M)}


# ----------------------------------------------------------------------------- one scene: public inputs

def scene_inputs(settings, scene, context):
    """The camera arrays (Stage 7.7C scene_arrays, every optical condition), the latents, the rendered sonar (every
    acoustic condition) and the scene digest."""
    opt_settings = {k: settings[k] for k in ("test_seed", "compositions_shapes_seed", "test_scenes")}
    keys, _, _, frames, masks, truths, positions, sizes, _ = optical_scene_arrays(
        opt_settings, scene, context["polygons"], context["held_out"])
    families, _, latents = acoustic_scene(settings["test_seed"], scene, context["polygons"], context["held_out"], CONFIG)
    sequences = [(f, s, latent) for f in FAMILIES for s, (_, latent) in enumerate(latents[f])]
    rendered = context["pool"].map(render_test_sequence, [(latent, {"south": POSE}, {"south": list(ACOUSTIC)}, CONFIG)
                                                          for *_, latent in sequences])
    key = [[keys.index((FAMILIES.index(f), s, c)) for c in range(len(OPTICAL))] for f, s, _ in sequences]
    digest = hashlib.sha256()
    digest.update(np.ascontiguousarray(frames).tobytes())
    digest.update(np.ascontiguousarray(masks).tobytes())
    for n, ((f, s, latent), r) in enumerate(zip(sequences, rendered)):
        if not np.array_equal(np.asarray(truths[key[n][0]], dtype=bool), np.asarray(latent.occupancy, dtype=bool)):
            raise AssertionError("the optical and acoustic scene code disagree on a latent")
        digest.update(r["sha256"].encode())
        digest.update(np.ascontiguousarray(latent.occupancy).tobytes())
    features = np.stack([[r["features"][("south", c)] for c in ACOUSTIC] for r in rendered])
    return {"frames": frames, "masks": masks, "positions": positions, "sizes": sizes, "families": families,
            "sequences": sequences, "rendered": rendered, "features": features, "key": key,
            "digest": digest.hexdigest()}


def scene_data(settings, scene, context):
    """Everything one scene's networks and scoring read. Public: the camera and sonar arrays, the cross-scene inputs
    and the partner map. Evaluator-only: the latents in `sequences`, the true regions in `rendered`, the positions and
    sizes (scoring only)."""
    data = scene_inputs(settings, scene, context)
    data["partner"] = partner_index(data["sequences"])
    data["cross_camera"], data["cross_features"] = cross_inputs(settings, (scene + 1) % settings["test_scenes"], context)
    return data


def scene_digest(settings, scene, context):
    """The digest of one scene's test data, without the networks."""
    return scene_inputs(settings, scene, context)["digest"]


def pack_group(data, context, cell):
    """(packed [S, T, 64, 64, 7], validity [S, T, 64, 64]) of one group, from public inputs only."""
    system, optical, acoustic = cell
    o = OPTICAL.index(optical) if optical != "-" else OPTICAL.index(NOMINAL[0])
    a = ACOUSTIC.index(acoustic) if acoustic != "-" else ACOUSTIC.index(NOMINAL[1])
    if "_cross_" in system:
        cameras, features = data["cross_camera"], data["cross_features"]
    else:
        cameras = [(data["frames"][k[o]], data["masks"][k[o]]) for k in data["key"]]
        features = [data["features"][n, a] for n in range(len(data["key"]))]
    camera, sonar = presence(encoding_of(system))
    out = [pack_inputs(fr, ma, fe, context["coverage"], camera, sonar) for (fr, ma), fe in zip(cameras, features)]
    return np.stack([p for p, _ in out]), np.stack([v for _, v in out])


def shared_outputs(models, packed, validity, device):
    """[networks] dicts of predict_shared, one batch of every sequence per network."""
    return [predict_shared(m, packed, validity, device, batch=len(packed)) for m in models]


KEEP = {   # the extra outputs the scoring needs: (group, output) -> key
    (("shared_camera_only", NOMINAL[0], "-"), "sonar"): "c2s", (("shared_camera_only", NOMINAL[0], "-"), "states"): "cam",
    (("shared_camera_only", NOMINAL[0], "-"), "occupancy"): "occ_cam",
    (("shared_camera_only", OPTICAL[-1], "-"), "states"): "cam_high",
    (("shared_sonar_only", "-", NOMINAL[1]), "camera"): "s2c", (("shared_sonar_only", "-", NOMINAL[1]), "states"): "son",
    (("shared_sonar_only", "-", NOMINAL[1]), "occupancy"): "occ_son",
    (("shared_sonar_only", "-", ACOUSTIC[-1]), "states"): "son_degraded",
    (("shared_none", "-", "-"), "sonar"): "none_sonar", (("shared_none", "-", "-"), "camera"): "none_camera",
    (("shared_cross_camera_only", NOMINAL[0], "-"), "sonar"): "x_c2s",
    (("shared_cross_camera_only", NOMINAL[0], "-"), "states"): "x_cam",
    (("shared_cross_sonar_only", "-", NOMINAL[1]), "camera"): "x_s2c",
    (("shared_cross_sonar_only", "-", NOMINAL[1]), "states"): "x_son",
}


def network_predictions(data, context):
    """({cell: [networks, S, T, 64, 64] occupancy} for every scored cell, {key: [networks, S, ...]} extras): every
    network output of one scene, from public inputs only, in a fixed order."""
    device = context["device"]
    occupancy, extras = {}, {}
    for cell in SHARED_GROUPS:
        packed, validity = pack_group(data, context, cell)
        outs = shared_outputs(context["shared"], packed, validity, device)
        if cell in CELL_INDEX:
            occupancy[cell] = np.stack([o["occupancy"] for o in outs])
        for (group, output), name in KEEP.items():
            if group == cell:
                extras[name] = np.stack([o[output] for o in outs])
    for cell in INITIAL_GROUPS:
        packed, validity = pack_group(data, context, cell)
        outs = shared_outputs(context["initial"], packed, validity, device)
        extras[f"initial_{encoding_of(cell[0])}"] = np.stack([o["states"] for o in outs])
    for cell in FUSION_GROUPS:
        packed, validity = pack_group(data, context, cell)
        occupancy[cell] = np.stack([predict_fusion(m, packed, validity, device, batch=len(packed))
                                    for m in context["fusion"]])
    o_nom, a_nom = OPTICAL.index(NOMINAL[0]), ACOUSTIC.index(NOMINAL[1])
    frames = np.stack([data["frames"][k[o_nom]] for k in data["key"]])
    masks = np.stack([data["masks"][k[o_nom]] for k in data["key"]])
    occupancy[FROZEN_CELLS[0]] = np.stack([predict(m, frames, masks, device) for m in context["optical_broad"]])
    occupancy[FROZEN_CELLS[1]] = np.stack([network_outputs(m, data["features"], context["coverage"], device)[:, a_nom]
                                           for m in context["acoustic_broad"]])
    return occupancy, extras


def floor_task(task):
    """Picklable worker: the PRIVILEGED noise floor of one sequence."""
    latent, floor_seed, first_index = task
    return noise_floor_features(latent, NOMINAL[1], floor_seed, first_index, POSE, CONFIG)


# ----------------------------------------------------------------------------- one scene: scoring

def output_trials(camera, sonar, other):
    """Per-anchor trials [N, 2] on decoded occupancies [N, T, 64, 64] with similarity -MSD (camera-anchored,
    sonar-anchored), as agreement_trials. The pair-level form is pair_trials on the same arrays (its sign is that of
    the -MSD pair trial)."""
    a = np.asarray(camera, dtype=np.float64).reshape(len(camera), -1)
    b = np.asarray(sonar, dtype=np.float64).reshape(len(sonar), -1)
    msd = ((a ** 2).mean(1)[:, None] + (b ** 2).mean(1)[None] - 2 * (a @ b.T) / a.shape[1])
    sim = -msd
    i, j = np.arange(len(sim)), np.asarray(other)
    return np.stack([two_choice(sim[i, i], sim[i, j]), two_choice(sim[i, i], sim[j, i])], 1)


def cross_trials(own_camera, own_sonar, cross_camera, cross_sonar):
    """Per-anchor trials against the cross-scene sequence: unit frames of own and cross states [N, T, D]."""
    n = len(own_camera)
    other = np.r_[np.arange(n) + n, np.arange(n)]
    return agreement_trials(np.concatenate([own_camera, cross_camera]), np.concatenate([own_sonar, cross_sonar]),
                            other)[:n]


def cross_pair_trials(own_camera, own_sonar, cross_camera, cross_sonar):
    """Pair-level trials [N] matching each sequence with its cross-scene sequence (pair_trials)."""
    n = len(own_camera)
    other = np.r_[np.arange(n) + n, np.arange(n)]
    return pair_trials(np.concatenate([own_camera, cross_camera]), np.concatenate([own_sonar, cross_sonar]),
                       other)[:n]


def scene_evaluation(settings, scene, context, keep_examples=False):
    data = scene_data(settings, scene, context)
    occupancy, extras = network_predictions(data, context)
    sequences, partner, key = data["sequences"], data["partner"], data["key"]
    n_seq, networks = len(sequences), len(context["shared"])
    o_nom, a_nom = OPTICAL.index(NOMINAL[0]), ACOUSTIC.index(NOMINAL[1])
    covered = context["coverage"] > 0
    floors = context["pool"].map(floor_task, [(latent, settings["floor_seed"], (scene * n_seq + n) * FLOOR_DRAWS)
                                              for n, (*_, latent) in enumerate(sequences)])
    shape = (len(FAMILIES), 2)
    arrays = {"counts": np.zeros(shape + (BINS,)), "counts_last": np.zeros(shape + (BINS,)),
              "sse": np.zeros(shape + (len(CELLS), BINS)), "sse_last": np.zeros(shape + (len(LAST_CELLS), BINS)),
              "calibration": np.zeros(shape + (len(ECE_SYSTEMS), len(ECE_REGIONS), ECE_BINS, 3)),
              "l1": np.zeros(shape + (networks, len(RUNGS))), "l1_floor": np.zeros(shape), "l1_count": np.zeros(shape),
              "l2": np.zeros(shape + (networks, len(RUNGS))), "l2_count": np.zeros(shape),
              "detector": np.zeros(shape + (networks, len(DIRECTIONS), 2)),
              "trials_shared": np.zeros(shape + (networks, len(SHARED_TRIALS), 2)),
              "trials_fusion": np.zeros(shape + (len(context["fusion"]), 2)),
              "trials_frozen": np.zeros(shape + (len(context["optical_broad"]), 2)),
              "pairs_shared": np.zeros(shape + (networks, len(SHARED_TRIALS))),
              "pairs_fusion": np.zeros(shape + (len(context["fusion"]),)),
              "pairs_frozen": np.zeros(shape + (len(context["optical_broad"]),)),
              "partner_identical": np.zeros(shape + (2,)),
              "l1_moments": np.zeros(shape + (2, 3)), "l2_moments": np.zeros(shape + (2, 3))}
    region_lists = regions_with_classes()
    actual_sonar = data["features"][:, a_nom]
    camera_frames = np.stack([data["frames"][k[o_nom]] for k in key])
    camera_masks = np.stack([data["masks"][k[o_nom]] for k in key])
    # L3 and the references: unit frames of every network's states, each centred by its own validation mean
    units = {}
    for i in range(networks):
        for label, cam, son in (("trained", "cam", "son"), ("cross", "x_cam", "x_son"), ("within", "cam_high",
                                                                                        "son_degraded")):
            units[(label, i)] = (unit_frames(extras[cam][i], context["means"]["trained"][(i, "camera_only")]),
                                 unit_frames(extras[son][i], context["means"]["trained"][(i, "sonar_only")]))
        units[("initial", i)] = (unit_frames(extras["initial_camera_only"][i], context["means"]["initial"][(i, "camera_only")]),
                                 unit_frames(extras["initial_sonar_only"][i], context["means"]["initial"][(i, "sonar_only")]))
    other_family = [(n + 2) % n_seq for n in range(n_seq)]
    trials = np.zeros((networks, len(SHARED_TRIALS), n_seq, 2))           # per-anchor (secondary)
    pairs = np.zeros((networks, len(SHARED_TRIALS), n_seq))               # pair-level (L3's primary form)
    for i in range(networks):
        cam, son = units[("trained", i)]
        trials[i, 0] = agreement_trials(cam, son, partner)
        trials[i, 1] = agreement_trials(*units[("initial", i)], partner)
        trials[i, 2] = output_trials(extras["occ_cam"][i], extras["occ_son"][i], partner)
        trials[i, 3] = cross_trials(cam, son, *units[("cross", i)])
        trials[i, 4] = agreement_trials(cam, son, other_family)
        trials[i, 5] = agreement_trials(cam, units[("within", i)][0], partner)
        trials[i, 6] = agreement_trials(son, units[("within", i)][1], partner)
        pairs[i, 0] = pair_trials(cam, son, partner)
        pairs[i, 1] = pair_trials(*units[("initial", i)], partner)
        pairs[i, 2] = pair_trials(extras["occ_cam"][i], extras["occ_son"][i], partner)
        pairs[i, 3] = cross_pair_trials(cam, son, *units[("cross", i)])
        pairs[i, 4] = pair_trials(cam, son, other_family)
        pairs[i, 5] = pair_trials(cam, units[("within", i)][0], partner)
        pairs[i, 6] = pair_trials(son, units[("within", i)][1], partner)
    fusion_outputs = list(zip(occupancy[("fusion_camera_only", NOMINAL[0], "-")],
                              occupancy[("fusion_sonar_only", "-", NOMINAL[1])]))
    frozen_outputs = list(zip(occupancy[FROZEN_CELLS[0]], occupancy[FROZEN_CELLS[1]]))
    fusion_trials = np.stack([output_trials(c, s, partner) for c, s in fusion_outputs])
    frozen_trials = np.stack([output_trials(c, s, partner) for c, s in frozen_outputs])
    fusion_pairs = np.stack([pair_trials(c, s, partner) for c, s in fusion_outputs])
    frozen_pairs = np.stack([pair_trials(c, s, partner) for c, s in frozen_outputs])
    examples = {}
    for n, (family, s, latent) in enumerate(sequences):
        f = FAMILIES.index(family)
        truth = np.asarray(latent.occupancy, dtype=bool)
        positions = np.array([[st.row, st.col] for st in latent.states])
        size = int(data["sizes"][key[n][0]])
        codes = data["rendered"][n]["regions"]["south"]
        true_evidence = (codes == OBSERVED) | (codes == LIT)
        cam_t = temporal(pixel_categories(positions, size, data["masks"][key[n][0]], DILATION))
        son_t = temporal(pixel_categories(positions, size, true_evidence, DILATION))
        bins = bin_index(cam_t, son_t, truth, context["bands"][None])
        arrays["counts"][f, s] = np.bincount(bins.ravel(), minlength=BINS)
        arrays["counts_last"][f, s] = np.bincount(bins[LAST_FRAME].ravel(), minlength=BINS)
        for cell in CELLS:
            arrays["sse"][f, s, CELL_INDEX[cell]] = binned(occupancy[cell][:, n], truth, bins)
        for cell in LAST_CELLS:
            arrays["sse_last"][f, s, LAST_INDEX[cell]] = binned(occupancy[cell][:, n, LAST_FRAME:LAST_FRAME + 1],
                                                                truth[LAST_FRAME:LAST_FRAME + 1],
                                                                bins[LAST_FRAME:LAST_FRAME + 1])
        masks_by_region = {r: np.isin(bins, region_lists[r]) for r in ECE_REGIONS}
        for g, system in enumerate(ECE_SYSTEMS):
            for r, region in enumerate(ECE_REGIONS):
                arrays["calibration"][f, s, g, r] = sum(calibration_sums(x, truth, masks_by_region[region])
                                                        for x in occupancy[nominal_cell(system)][:, n])
        # L1: camera -> sonar on the acoustic footprint (evaluator-only), rungs per network, and the PRIVILEGED floor
        footprint = acoustic_footprint(codes, data["rendered"][partner[n]]["regions"]["south"])
        sources = {"matched": extras["c2s"][:, n], "partner": extras["c2s"][:, partner[n]], "cross": extras["x_c2s"][:, n],
                   "none": extras["none_sonar"][:, n]}
        for r, rung in enumerate(RUNGS):
            arrays["l1"][f, s, :, r] = [masked_sse(x, actual_sonar[n], footprint) for x in sources[rung]]
        arrays["l1_floor"][f, s] = masked_sse(floors[n], actual_sonar[n], footprint) * FLOOR_CORRECTION
        arrays["l1_count"][f, s] = 3. * footprint.sum()
        values = np.asarray(actual_sonar[n], dtype=np.float64)[footprint]          # [pixels, 3]: the model-free floor
        arrays["l1_moments"][f, s] = values.sum(0), (values ** 2).sum(0)
        # L2: sonar -> camera on the camera-valid pixels of the dilated box
        box = (pixel_categories(positions, size, camera_masks[n], DILATION) != 0) & camera_masks[n]
        sources = {"matched": extras["s2c"][:, n], "partner": extras["s2c"][:, partner[n]], "cross": extras["x_s2c"][:, n],
                   "none": extras["none_camera"][:, n]}
        for r, rung in enumerate(RUNGS):
            arrays["l2"][f, s, :, r] = [masked_sse(x, camera_frames[n], box) for x in sources[rung]]
        arrays["l2_count"][f, s] = 3. * box.sum()
        values = np.asarray(camera_frames[n], dtype=np.float64)[box]
        arrays["l2_moments"][f, s] = values.sum(0), (values ** 2).sum(0)
        # partner pairs whose inputs to one sensor are bit-identical at the nominal pair (no shape evidence there)
        m = partner[n]
        arrays["partner_identical"][f, s] = (
            float(np.array_equal(data["features"][n, a_nom], data["features"][m, a_nom])),
            float(np.array_equal(camera_frames[n], camera_frames[m]) and np.array_equal(camera_masks[n], camera_masks[m])))
        # the public discrepancy detector: matched against partner-mismatched residuals
        for i in range(networks):
            arrays["detector"][f, s, i, 0] = (masked_sse(extras["c2s"][i, n], actual_sonar[n], covered),
                                              masked_sse(extras["c2s"][i, partner[n]], actual_sonar[n], covered))
            arrays["detector"][f, s, i, 1] = (masked_sse(extras["s2c"][i, n], camera_frames[n], camera_masks[n]),
                                              masked_sse(extras["s2c"][i, partner[n]], camera_frames[n],
                                                         camera_masks[n]))
        arrays["trials_shared"][f, s] = trials[:, :, n]
        arrays["trials_fusion"][f, s] = fusion_trials[:, n]
        arrays["trials_frozen"][f, s] = frozen_trials[:, n]
        arrays["pairs_shared"][f, s] = pairs[:, :, n]
        arrays["pairs_fusion"][f, s] = fusion_pairs[:, n]
        arrays["pairs_frozen"][f, s] = frozen_pairs[:, n]
        if keep_examples and s == 0:
            t = LAST_FRAME
            examples.update({
                f"{family}_camera": camera_frames[n][t], f"{family}_sonar": actual_sonar[n][t][..., 1],
                f"{family}_truth": truth[t], f"{family}_c2s": extras["c2s"][0, n][t][..., 1],
                f"{family}_c2s_partner": extras["c2s"][0, partner[n]][t][..., 1],
                f"{family}_s2c": extras["s2c"][0, n][t], f"{family}_floor": floors[n][t][..., 1],
                f"{family}_shared": occupancy[("shared", *NOMINAL)][0, n][t],
                f"{family}_shared_camera_only": occupancy[("shared_camera_only", NOMINAL[0], "-")][0, n][t],
                f"{family}_shared_sonar_only": occupancy[("shared_sonar_only", "-", NOMINAL[1])][0, n][t]})
    return arrays, data["digest"], examples


# ----------------------------------------------------------------------------- metamers

def directions(kind):
    """The edit directions of a kind: 0 is 9.1's rule, 1 the reverse rule (camera and sonar only)."""
    return (0, 1) if kind in REVERSIBLE_KINDS else (0,)


def metamer_candidate(task):
    """Picklable worker: task = (kind, direction, seed, j, template). Returns (j, pair or None, reason).

    A reversible kind's direction d takes scene draw 2 j + d, so the two directions never share a draw; both take base
    template j. The double kind takes draw j.
    """
    kind, direction, seed, j, template = task
    index = 2 * j + direction if kind in REVERSIBLE_KINDS else j
    fraction = METAMER_FRACTIONS[kind]
    if fraction is None:
        fraction = TEST_OCCLUSION_FRACTIONS[index % len(TEST_OCCLUSION_FRACTIONS)]
    draw = draw_scene(seed, index, CARDINAL_VELOCITIES, fraction)
    pair, reason = two_way_pair(kind, direction, draw, template, index, POSE, CONFIG, label=f"metamer_{kind}")
    if pair is not None:
        check_tall_objects(pair[0], CONFIG)
        check_tall_objects(pair[1], CONFIG)
    return j, pair, reason


def metamer_set(settings, context):
    """{kind: [(direction, index j, latent A, latent B, edit)]} with settings['metamer_pairs'] pairs per kind, and the
    search statistics.

    Each direction fills an equal share of the quota, examining candidates in order of j; `tried` and the rejections
    stop at the candidate that fills the share. Pair p of a reversible kind has direction p mod 2.
    """
    wanted = settings["metamer_pairs"]
    bases = metamer_bases(settings, context, MAX_METAMER_CANDIDATES // 2 + 1)
    out, stats = {}, {}
    for kind in METAMER_KINDS:
        streams = {}
        for direction in directions(kind):
            share = wanted // len(directions(kind))
            accepted, reasons, tried = [], {}, 0
            for start in range(0, MAX_METAMER_CANDIDATES, 64):
                tasks = [(kind, direction, settings["metamer_seed"], j, bases[j])
                         for j in range(start, min(start + 64, MAX_METAMER_CANDIDATES))]
                for j, pair, reason in context["pool"].map(metamer_candidate, tasks):
                    if len(accepted) >= share:
                        break
                    tried += 1
                    if pair is None:
                        reasons[reason] = reasons.get(reason, 0) + 1
                    else:
                        accepted.append((direction, j, *pair))
                if len(accepted) >= share:
                    break
            streams[direction] = accepted
            stats[f"{kind}_{direction}"] = {
                "acceptance_share": len(accepted) / tried if tried else None,
                "rejection_shares": {reason: n / tried for reason, n in sorted(reasons.items())} if tried else {}}
        count = min(len(s) for s in streams.values()) * len(streams)
        out[kind] = [streams[directions(kind)[p % len(streams)]][p // len(streams)] for p in range(count)]
    return out, stats


def member_inputs(member, coverage, encoding):
    """(packed, validity) of one rendered metamer member at the nominal pair."""
    camera, sonar = presence(encoding)
    return pack_inputs(member["camera"][NOMINAL[0]].frames, member["camera"][NOMINAL[0]].masks,
                       member["features"][NOMINAL[1]], coverage, camera, sonar)


def pair_outputs(context, members, encoding):
    """SharedLatentNet outputs of both members (one batch of two, A then B), per network."""
    packed, validity = zip(*[member_inputs(m, context["coverage"], encoding) for m in members])
    return shared_outputs(context["shared"], np.stack(packed), np.stack(validity), context["device"])


def other_sensor_residual(kind, prediction, member, covered):
    """The cross-modal residual of one member: camera pairs, predicted sonar features against the member's actual
    ones on the covered tile; sonar pairs, predicted RGB against its actual frames on its valid camera pixels."""
    if kind == "camera":
        return masked_sse(prediction, member["features"][NOMINAL[1]], covered)
    packet = member["camera"][NOMINAL[0]]
    return masked_sse(prediction, packet.frames, packet.masks)


def metamer_evaluation(settings, context):
    """Kit acceptance (K1, K2, K4), the L4 and L5 raw scores with their controls, and the occupancy on the difference
    pixels (SharedLatentNet and FusionNet)."""
    pairs, stats = metamer_set(settings, context)
    wanted, networks = settings["metamer_pairs"], len(context["shared"])
    covered = context["coverage"] > 0
    shape = (len(METAMER_KINDS), wanted)
    raw = {"metamer_flags": np.full(shape + (len(METAMER_CONTROLS), networks, 2, 2), np.nan),   # [..., (residual, brier)]
           "metamer_sizes": np.full(shape + (2,), np.nan), "metamer_direction": np.full(shape, -1.),
           "metamer_sse": np.full(shape + (2, len(METAMER_SYSTEMS)), np.nan), "metamer_count": np.zeros(shape + (2,))}
    checks, examples = {}, {}
    digest = hashlib.sha256()
    for k, kind in enumerate(METAMER_KINDS):
        members = context["pool"].map(metamer_task, [(a, b) for _, _, a, b, _ in pairs[kind]])
        outputs, k1, k2, k4 = [], [], [], []
        for p, ((direction, _, a, b, edit), (render_a, render_b)) in enumerate(zip(pairs[kind], members)):
            camera_same = sensor_identical(render_a, render_b, "camera", OPTICAL)
            sonar_same = sensor_identical(render_a, render_b, "sonar", ACOUSTIC)
            k1.append({"camera": camera_same, "sonar": sonar_same, "double": camera_same and sonar_same}[kind])
            if kind == "camera":
                k2.append(not packets_equal(render_a["sonar"][NOMINAL[1]], render_b["sonar"][NOMINAL[1]]))
            elif kind == "sonar":
                k2.append(not packets_equal(render_a["camera"][NOMINAL[0]], render_b["camera"][NOMINAL[0]]))
            for member in (render_a, render_b):
                digest.update(member["camera"][NOMINAL[0]].frames.tobytes())
                digest.update(member["sonar"][NOMINAL[1]].images.tobytes())
            out = {e: pair_outputs(context, (render_a, render_b), e) for e in ("both", "camera_only", "sonar_only",
                                                                                "none")}
            blind = out[BLIND[kind]]
            k4.append(all(np.array_equal(o[key][0], o[key][1]) for o in blind for key in o))
            outputs.append(out)
            diff = difference_pixels(a, b)
            raw["metamer_direction"][k, p] = direction
            raw["metamer_sizes"][k, p] = [np.asarray(x.occupancy).sum() for x in (a, b)]
            fusion = {}
            for e in ("both", "camera_only", "sonar_only"):
                packed, validity = zip(*[member_inputs(x, context["coverage"], e) for x in (render_a, render_b)])
                fusion[e] = np.stack([predict_fusion(m, np.stack(packed), np.stack(validity), context["device"], batch=2)
                                      for m in context["fusion"]])
            for m, latent in enumerate((a, b)):
                truth = np.asarray(latent.occupancy, dtype=np.float64)
                raw["metamer_count"][k, p, m] = diff.sum()
                for g, system in enumerate(METAMER_SYSTEMS):
                    encoding = encoding_of(system)
                    values = ([o["occupancy"][m] for o in out[encoding]] if system.startswith("shared")
                              else fusion[encoding][:, m])
                    raw["metamer_sse"][k, p, m, g] = np.mean([masked_brier(x, truth, diff) for x in values])
            if p == 0:
                t = int(np.argmax(diff.sum((1, 2))))
                examples.update({f"{kind}_a_truth": a.occupancy[t], f"{kind}_b_truth": b.occupancy[t],
                                 f"{kind}_a_camera": render_a["camera"][NOMINAL[0]].frames[t],
                                 f"{kind}_b_camera": render_b["camera"][NOMINAL[0]].frames[t],
                                 f"{kind}_a_sonar": render_a["features"][NOMINAL[1]][t][..., 1],
                                 f"{kind}_b_sonar": render_b["features"][NOMINAL[1]][t][..., 1],
                                 f"{kind}_blind": blind[0]["occupancy"][0][t], f"{kind}_both_a": out["both"][0]["occupancy"][0][t],
                                 f"{kind}_both_b": out["both"][0]["occupancy"][1][t], f"{kind}_frame": np.array(t)})
        if kind in FLAG_KINDS:          # L4 (camera pairs) and L5 (sonar pairs), with the controls on the same pairs
            head = "sonar" if kind == "camera" else "camera"
            count = len(outputs)
            for p in range(count):
                renders = members[p]
                a, b = pairs[kind][p][2], pairs[kind][p][3]
                diff = difference_pixels(a, b)
                sources = {"blind": outputs[p][BLIND[kind]], "none": outputs[p]["none"],
                           "other_pair": [{key: v[[0, 0]] for key, v in o.items()}
                                          for o in outputs[(p + 1) % count][BLIND[kind]]]}
                for c, control in enumerate(METAMER_CONTROLS):
                    for i, o in enumerate(sources[control]):
                        for m, latent in enumerate((a, b)):
                            truth = np.asarray(latent.occupancy, dtype=np.float64)
                            raw["metamer_flags"][k, p, c, i, m] = (
                                other_sensor_residual(kind, o[head][m], renders[m], covered),
                                masked_brier(o["occupancy"][m], truth, diff))
        checks[kind] = {**{key: value for key, value in stats.items() if key.startswith(kind)},
                        "pairs": len(pairs[kind]), "K1_all_identical": bool(all(k1)) and len(k1) == wanted,
                        "K1_identical_share": float(np.mean(k1)) if k1 else None,
                        "K2_other_sensor_differs_share": float(np.mean(k2)) if k2 else None,
                        "K4_blind_outputs_identical": bool(all(k4)) and len(k4) == wanted,
                        "edit_pixels_mean": float(np.mean([e.sum() for *_, e in pairs[kind]])) if pairs[kind] else None}
    k2_ok = all(checks[kind]["K2_other_sensor_differs_share"] is not None
                and checks[kind]["K2_other_sensor_differs_share"] >= K2_MIN_SHARE for kind in ("camera", "sonar"))
    checks["accepted"] = bool(all(checks[kind]["K1_all_identical"] and checks[kind]["K4_blind_outputs_identical"]
                                  for kind in METAMER_KINDS) and k2_ok)
    return raw, checks, digest.hexdigest(), examples


# ----------------------------------------------------------------------------- the whole evaluation

def evaluate(settings, context, log_path=None, scenes=None, keep_examples=True):
    count = settings["test_scenes"] if scenes is None else scenes
    parts, digests, examples = [], [], {}
    started = time.time()
    for scene in range(count):
        arrays, digest, ex = scene_evaluation(settings, scene, context, keep_examples and scene == 0)
        parts.append(arrays)
        digests.append(digest)
        examples.update(ex)
        if scene % 4 == 0 or scene == count - 1:
            log(f"evaluated scene {scene + 1}/{count} ({time.time() - started:.0f} s)", log_path)
    scene_seconds = time.time() - started
    raw = {key: np.stack([p[key] for p in parts]) for key in parts[0]}
    metamer_raw, checks, metamer_digest, metamer_examples = metamer_evaluation(settings, context)
    log(f"metamers: accepted={checks['accepted']} "
        + "; ".join(f"{k} {checks[k]['pairs']}" for k in METAMER_KINDS), log_path)
    raw.update(metamer_raw)
    raw.update(families=np.array(FAMILIES), cells=np.array(["|".join(c) for c in CELLS]),
               last_cells=np.array(["|".join(c) for c in LAST_CELLS]))
    examples.update({f"metamer_{k}": v for k, v in metamer_examples.items()})
    return raw, digests, metamer_digest, checks, examples, scene_seconds, time.time() - started


# ----------------------------------------------------------------------------- statistics

def picks_of(settings, n):
    boot = settings["bootstrap"]
    return np.random.default_rng(boot["seed"]).integers(n, size=(boot["replicates"], n))


def interval(replicates, estimate):
    replicates = np.asarray(replicates, dtype=np.float64)
    finite = np.isfinite(replicates)
    if not finite.any() or not np.isfinite(estimate):
        return None, None, float(finite.mean())
    return (float(np.quantile(replicates[finite], .025)), float(np.quantile(replicates[finite], .975)),
            float(finite.mean()))


def ratio_contrast(terms, picks):
    """terms: [(coefficient, numerator [N], denominator [N])]. Estimate and replicates of sum_c c x (sum num / sum
    den)."""
    def value(num, den, index=None):
        if index is None:
            d = den.sum()
            return num.sum() / d if d > 0 else np.nan
        d = den[index].sum(1)
        return np.where(d > 0, num[index].sum(1) / np.where(d > 0, d, 1.), np.nan)
    estimate = sum(c * value(num, den) for c, num, den in terms)
    replicates = sum(c * value(num, den, picks) for c, num, den in terms)
    return float(estimate), replicates


def contrast_entry(cid, terms, picks, with_pixels):
    estimate, replicates = ratio_contrast(terms, picks)
    low, high, defined = interval(replicates, estimate)
    return {"id": cid, "estimate": None if not np.isfinite(estimate) else estimate, "low": low, "high": high,
            "half_width": None if low is None else (high - low) / 2,
            "term_values": [None if not np.isfinite(v) else float(v) for v in
                            (ratio_contrast([(1., n, d)], picks)[0] for _, n, d in terms)],
            "scenes_with_pixels": int(with_pixels), "scenes": int(picks.shape[1]),
            "bootstrap_replicates_defined": defined}


def rung_terms(raw, name, mask=None):
    """{rung: (numerator [N], denominator [N])}: networks-averaged squared error and element counts per scene; with
    mask [N, F, 2], only the sequences in it. L1 adds the PRIVILEGED noise floor (floor_PRIVILEGED)."""
    sse, count = raw[name], raw[f"{name}_count"]
    w = np.ones(count.shape) if mask is None else np.asarray(mask, dtype=np.float64)
    out = {rung: ((sse[..., r].mean(-1) * w).sum((1, 2)), (count * w).sum((1, 2))) for r, rung in enumerate(RUNGS)}
    if name == "l1":
        out["floor_PRIVILEGED"] = ((raw["l1_floor"] * w).sum((1, 2)), (count * w).sum((1, 2)))
    return out


def constant_mean_mse(raw, name):
    """EVALUATOR-ONLY (its pixels are the scored region): the squared error per element of a model-free constant
    predictor, each channel's pooled mean of the actual observations in the region over every scene (from the moments
    [N, F, 2, (sum, sum of squares), 3]); None without pixels."""
    moments = raw[f"{name}_moments"].sum((0, 1, 2))
    pixels = raw[f"{name}_count"].sum() / 3.
    if pixels <= 0:
        return None
    return float((moments[1] - moments[0] ** 2 / pixels).sum() / (3. * pixels))


def trial_terms(trials, mask=None):
    """(numerator [N], denominator [N]) of a trial share: trials [N, F, 2, networks, ...] averaged over the networks (a
    trial undefined for any network is undefined). Undefined trials, and with mask [N, F, 2] the sequences outside it,
    count in neither."""
    t = np.asarray(trials, dtype=np.float64).mean(3)
    keep = np.isfinite(t)
    if mask is not None:
        keep &= np.asarray(mask, dtype=bool).reshape(np.shape(mask) + (1,) * (t.ndim - 3))
    axes = tuple(range(1, t.ndim))
    return np.where(keep, t, 0.).sum(axes), keep.sum(axes).astype(np.float64)


def share_entry(num, den, picks):
    estimate, replicates = ratio_contrast([(1., num, den)], picks)
    low, high, _ = interval(replicates, estimate)
    return {"share": estimate, "low": low, "high": high}


def finite_mean(values):
    values = np.asarray(values, dtype=np.float64)
    values = values[np.isfinite(values)]
    return float(values.mean()) if len(values) else None


def cell_terms(raw, cell, region_bins_list, last=False):
    sse = (raw["sse_last"][:, :, :, LAST_INDEX[cell]] if last else raw["sse"][:, :, :, CELL_INDEX[cell]])
    counts = raw["counts_last"] if last else raw["counts"]
    return sse[..., region_bins_list].sum((1, 2, 3)), counts[..., region_bins_list].sum((1, 2, 3))


def flag_summary(raw, settings, k, kind):
    """L4 or L5 for one kind: the flag score - 0.5 with a pair bootstrap, the qualifiers, the controls and the size
    subgroups (residual and Brier averaged over the networks before taking signs)."""
    flags = raw["metamer_flags"][k]                          # [P, controls, networks, 2, 2]
    defined = np.isfinite(flags[:, 0, 0, 0, 0])
    flags, sizes = flags[defined], raw["metamer_sizes"][k][defined]
    pairs = int(defined.sum())
    entry = {"pairs": pairs}
    if pairs == 0:
        return entry
    picks = picks_of(settings, pairs)
    for c, control in enumerate(METAMER_CONTROLS):
        residual, brier = flags[:, c, :, :, 0].mean(1), flags[:, c, :, :, 1].mean(1)
        scores = flag_scores(residual, brier)
        estimate = float(scores.mean() - .5)
        low, high, share = interval(scores[picks].mean(1) - .5, estimate)
        entry[control] = {"estimate": estimate, "low": low, "high": high, "half_width": None if low is None
                          else (high - low) / 2, "bootstrap_replicates_defined": share,
                          **flag_qualifiers(residual, brier, sizes, MIN_FLAG_PAIRS)}
    directions_ = raw["metamer_direction"][k][defined]
    residual, brier = flags[:, 0, :, :, 0].mean(1), flags[:, 0, :, :, 1].mean(1)
    entry["by_direction"] = {EDIT_SIGNS[(kind, d)]: float(flag_scores(residual[directions_ == d],
                                                                      brier[directions_ == d]).mean() - .5)
                             if (directions_ == d).any() else None for d in directions(kind)}
    entry["edited_member_rule"] = ("flags the edited member" if entry["blind"]["edited_share"] is not None
                                   and entry["blind"]["edited_share"] >= .9 else "not decided by the edited member")
    return entry


def metamer_brier_summary(raw, settings):
    """Occupancy Brier on the difference pixels per member and system, with the both - blind contrast (pair
    bootstrap) for camera and sonar pairs, and the 0.25 bound that any blind system obeys."""
    out = {}
    for k, kind in enumerate(METAMER_KINDS):
        sse, count = raw["metamer_sse"][k], raw["metamer_count"][k]
        defined = np.isfinite(sse[:, 0, 0])
        sse, count = sse[defined], count[defined]
        pairs = int(defined.sum())
        entry = {"pairs": pairs}
        if pairs:
            picks = picks_of(settings, pairs)
            for label, members in (("pair", [0, 1]), ("original", [0]), ("edited", [1])):
                for g, system in enumerate(METAMER_SYSTEMS):
                    entry[f"{system}_{label}"] = float(sse[:, members, g].sum() / count[:, members].sum())
                if kind != "double":
                    for prefix in ("shared", "fusion"):
                        g_both = METAMER_SYSTEMS.index(prefix)
                        g_blind = METAMER_SYSTEMS.index(f"{prefix}_{BLIND[kind]}")
                        num = sse[:, members, g_both].sum(1) - sse[:, members, g_blind].sum(1)
                        den = count[:, members].sum(1)
                        estimate = float(num.sum() / den.sum())
                        low, high, _ = interval(num[picks].sum(1) / den[picks].sum(1), estimate)
                        entry[f"{prefix}_both_minus_blind_{label}"] = {"estimate": estimate, "low": low, "high": high}
            entry["blind_bound"] = .25
        out[kind] = entry
    return out


def summarize(raw, settings, checks):
    scenes = raw["counts"].shape[0]
    picks = picks_of(settings, scenes)
    regions = regions_with_classes()
    identical = raw["partner_identical"]                  # [N, F, 2, (sonar, camera)] at the nominal pair
    informative = (identical[..., 0] == 0) & (identical[..., 1] == 0)
    contrasts, secondary = {}, {}
    for cid, name in (("L1_camera_to_sonar", "l1"), ("L2_sonar_to_camera", "l2")):
        for mask, label in ((None, cid), (informative, f"{cid}_informative_pairs")):
            terms = rung_terms(raw, name, mask)
            entry = contrast_entry(label, [(1., *terms["matched"]), (-1., *terms["partner"])], picks,
                                   int((terms["matched"][1] > 0).sum()))
            (contrasts if mask is None else secondary)[label] = entry
    for mask, label, array in ((None, "L3_encoding_agreement", "pairs_shared"),
                               (informative, "L3_encoding_agreement_informative_pairs", "pairs_shared"),
                               (None, "L3_anchor_trials", "trials_shared")):
        trained, initial = (trial_terms(raw[array][:, :, :, :, r], mask) for r in (0, 1))
        entry = contrast_entry(label, [(1., *trained), (-1., *initial)], picks, int((trained[1] > 0).sum()))
        (contrasts if label == "L3_encoding_agreement" else secondary)[label] = entry
    partner_identity = {"sonar_identical_share": float(identical[..., 0].mean()),
                        "camera_identical_share": float(identical[..., 1].mean()),
                        "informative_share": float(informative.mean())}
    validity = {}
    box = regions["box"]
    for encoding in VALIDITY_ENCODINGS:
        suffix = "" if encoding == "both" else f"_{encoding}"
        shared = cell_terms(raw, nominal_cell(f"shared{suffix}"), box)
        fusion = cell_terms(raw, nominal_cell(f"fusion{suffix}"), box)
        entry = contrast_entry(f"validity_{encoding}", [(1., *shared), (-1., *fusion)], picks,
                               int((fusion[1] > 0).sum()))
        fusion_brier = entry["term_values"][1]
        entry["fusion_brier"] = fusion_brier
        entry["non_inferior"] = (None if entry["high"] is None or fusion_brier is None
                                 else bool(entry["high"] < VALIDITY_MARGIN * fusion_brier))
        validity[encoding] = entry
    holds = [v["non_inferior"] for v in validity.values()]
    flags = {FLAG_KINDS[kind]: flag_summary(raw, settings, k, kind) for k, kind in enumerate(METAMER_KINDS)
             if kind in FLAG_KINDS}
    kind_of = {cid: kind for kind, cid in FLAG_KINDS.items()}
    verdicts = {}
    for cid, rule in PRIMARY.items():
        if cid.startswith(("L4", "L5")):
            kit = checks[kind_of[cid[:2]]]
            if not (kit["K1_all_identical"] and kit["K4_blind_outputs_identical"]):
                verdicts[cid] = "undefined (kit not accepted)"
                continue
            entry = flags[cid[:2]]
            c = entry.get("blind")
            thin = entry["pairs"] < MIN_FLAG_PAIRS or c is None or c["low"] is None
        else:
            c = contrasts[cid]
            thin = (c["low"] is None or c["scenes_with_pixels"] < MIN_SCENES_WITH_PIXELS
                    or c["bootstrap_replicates_defined"] < MIN_DEFINED_REPLICATES)
        verdicts[cid] = ("undefined" if thin else rule["negative"] if c["high"] < 0 else rule["positive"]
                         if c["low"] > 0 else "inconclusive")
    # ladders, the model-free constant predictor, the PRIVILEGED floor and the share of the gap closed (L1)
    ladders = {}
    for cid, name in (("L1", "l1"), ("L2", "l2")):
        terms = rung_terms(raw, name)
        ladders[cid] = {rung: ratio_contrast([(1., *terms[rung])], picks)[0] for rung in terms}
        for rung in ("cross", "none"):
            ladders[cid][f"matched_minus_{rung}"] = contrast_entry(
                f"{cid}_matched_minus_{rung}", [(1., *terms["matched"]), (-1., *terms[rung])], picks,
                int((terms["matched"][1] > 0).sum()))
        ladders[cid]["constant_mean_evaluator_only"] = constant_mean_mse(raw, name)
        if name == "l1":
            none, matched, floor = (ladders[cid][r] for r in ("none", "matched", "floor_PRIVILEGED"))
            ladders[cid]["gap_closed_share_PRIVILEGED"] = (float((none - matched) / (none - floor))
                                                           if np.isfinite(none - floor) and none != floor else None)
    # agreement references: the pair-level and the per-anchor share of each
    references = {}
    for r, name in enumerate(SHARED_TRIALS):
        references[name] = {"pairs": share_entry(*trial_terms(raw["pairs_shared"][:, :, :, :, r]), picks),
                            "anchors": share_entry(*trial_terms(raw["trials_shared"][:, :, :, :, r]), picks)}
    for name in ("fusion", "frozen"):
        references[f"{name}_occupancy"] = {"pairs": share_entry(*trial_terms(raw[f"pairs_{name}"]), picks),
                                           "anchors": share_entry(*trial_terms(raw[f"trials_{name}"]), picks)}
    # the discrepancy detector (networks-averaged residuals; scene bootstrap over every replicate)
    detector = {}
    residuals = raw["detector"].mean(3)                       # [N, F, 2, directions, (matched, partner)]
    for d, name in enumerate(DIRECTIONS):
        matched, mismatched = residuals[..., d, 0].reshape(scenes, -1), residuals[..., d, 1].reshape(scenes, -1)
        estimate = auroc(mismatched, matched)
        replicates = np.array([auroc(mismatched[p], matched[p]) for p in picks])
        low, high, _ = interval(replicates, estimate)
        detector[name] = {"auroc": estimate, "auroc_low": low, "auroc_high": high,
                          "paired_share": finite_mean(two_choice(mismatched, matched))}
    # first-k reveals at the last frame
    reveals = {}
    for anchor, cells in REVEAL_CELLS.items():
        reveals[f"{anchor}_revealed"] = {
            region: {str(k): ratio_contrast([(1., *cell_terms(raw, cell, regions[region], last=True))], picks)[0]
                     for k, cell in zip(REVEAL_COUNTS, cells)} for region in ("box", "camera_unseen_now")}
    # occupancy tables and calibration
    tables = {}
    for region in ("box", "camera_not_yet", "new_information", "camera_advantage", "prior_only", "both_now"):
        tables[region] = {"|".join(cell): (lambda v: None if not np.isfinite(v) else float(v))(
            ratio_contrast([(1., *cell_terms(raw, cell, regions[region]))], picks)[0]) for cell in CELLS}
    calibration = {}
    sums = raw["calibration"].sum((1, 2))
    for g, system in enumerate(ECE_SYSTEMS):
        calibration[system] = {region: expected_calibration_error(sums[:, g, r].sum(0))
                               for r, region in enumerate(ECE_REGIONS)}
    by_family = {}
    for f, family in enumerate(FAMILIES):
        entry = {}
        for cid, name in (("L1", "l1"), ("L2", "l2")):
            sse, count = raw[name][:, f].mean(-2).sum((0, 1)), raw[f"{name}_count"][:, f].sum()
            entry[cid] = float((sse[0] - sse[1]) / count) if count > 0 else None
        (tn, td), (un, ud) = (trial_terms(raw["pairs_shared"][:, f:f + 1, :, :, r]) for r in (0, 1))
        entry["L3"] = float(tn.sum() / td.sum() - un.sum() / ud.sum()) if td.sum() > 0 and ud.sum() > 0 else None
        by_family[family] = entry
    shares = {region: float(raw["counts"][..., bins].sum() / raw["counts"][..., regions["box"]].sum())
              for region, bins in regions.items() if not region.endswith(CLASSES)}
    summary = {"contrasts": contrasts, "secondary": secondary, "partner_identity": partner_identity, "flags": flags,
               "verdicts": verdicts, "validity": validity,
               "validity_holds": False if False in holds else None if None in holds else True,
               "ladders": ladders, "references": references, "detector": detector, "reveals": reveals,
               "metamer_brier": metamer_brier_summary(raw, settings), "kit": checks, "brier": tables,
               "calibration": calibration, "by_family": by_family, "region_shares": shares, "scenes": int(scenes)}
    return clean_json(summary)


def meets_precision(detail, pilot_scenes, n, floor):
    return bool(detail["half_width"] is not None and detail["estimate"] is not None
                and detail["scenes_with_pixels"] >= MIN_SCENES_WITH_PIXELS
                and detail["bootstrap_replicates_defined"] >= MIN_DEFINED_REPLICATES
                and detail["half_width"] * np.sqrt(pilot_scenes / n) <= max(.25 * abs(detail["estimate"]),
                                                                          0. if floor is None else floor))


def precision_floors(summary):
    """L1 and L2: a share of the model-free constant predictor's squared error (evaluator-only; None without pixels).
    L3: a fixed floor."""
    share = PILOT_RULE["floor_share_of_constant"]
    floors = {}
    for cid, ladder in (("L1_camera_to_sonar", "L1"), ("L2_sonar_to_camera", "L2")):
        constant = summary["ladders"][ladder]["constant_mean_evaluator_only"]
        floors[cid] = None if constant is None else share * constant
    floors["L3_encoding_agreement"] = PILOT_RULE["l3_floor"]
    return floors


def choose_scene_count(details, floors, pilot_scenes, seconds_per_scene):
    """(recommended n, candidates within the cap, projected minutes and the precision met, per candidate)."""
    candidates = PILOT_RULE["candidates"]
    budget = PILOT_RULE["time_cap_minutes"] - PILOT_RULE["reserved_minutes"]
    projected = {str(n): n * seconds_per_scene / 60 for n in candidates}
    within_cap = [n for n in candidates if projected[str(n)] <= budget]
    met = {str(n): {c: meets_precision(details[c], pilot_scenes, n, floors[c]) for c in PILOT_RULE["contrasts"]}
           for n in candidates}
    for n in within_cap:
        if all(met[str(n)].values()):
            return n, within_cap, projected, met
    return (within_cap[-1] if within_cap else candidates[0]), within_cap, projected, met


def pilot_recommendation(summary, settings, seconds_per_scene):
    details = {cid: summary["contrasts"][cid] for cid in PILOT_RULE["contrasts"]}
    floors = precision_floors(summary)
    n, within_cap, projected, met = choose_scene_count(details, floors, settings["test_scenes"], seconds_per_scene)
    return {"recommended_test_scenes": n, "candidates_within_cap": within_cap,
            "no_candidate_within_cap": not within_cap, "precision_met_at_recommended": all(met[str(n)].values()),
            "projected_scene_minutes": projected, "precision_met": met, "seconds_per_scene": seconds_per_scene,
            "floors": floors, "details": details, "rule": PILOT_RULE["rule"]}


# ----------------------------------------------------------------------------- figures and report

def make_figures(output, examples, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    families = [f for f in FAMILIES if f"{f}_camera" in examples][:4]
    if families:
        columns = ("camera", "sonar", "c2s", "c2s_partner", "s2c", "truth", "shared", "shared_camera_only",
                   "shared_sonar_only")
        fig, axes = plt.subplots(len(families), len(columns), figsize=(2 * len(columns), 2.1 * len(families)),
                                 squeeze=False)
        for row, family in enumerate(families):
            for col, name in enumerate(columns):
                ax = axes[row, col]
                image = np.clip(np.asarray(examples[f"{family}_{name}"], dtype=np.float64), 0, 1)
                ax.imshow(image, cmap=None if image.ndim == 3 else "viridis", vmin=0, vmax=1)
                ax.set_xticks([])
                ax.set_yticks([])
                if row == 0:
                    ax.set_title(name.replace("_", " "), fontsize=8)
            axes[row, 0].set_ylabel(family, fontsize=8)
        fig.suptitle("Last frame, nominal pair: inputs, cross-modal predictions (first network) and occupancy",
                     fontsize=9)
        fig.tight_layout()
        fig.savefig(output / "figure_examples.png", dpi=110)
        plt.close(fig)
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
    for ax, cid in zip(axes[:2], ("L1", "L2")):
        ladder = summary["ladders"][cid]
        names = [r for r in ("constant_mean_evaluator_only", "none", "cross", "partner", "matched", "floor_PRIVILEGED")
                 if ladder.get(r) is not None]
        ax.bar(range(len(names)), [ladder[r] for r in names],
               color=["#8C8C8C" if r.startswith(("constant", "floor")) else "#4C72B0" for r in names])
        ax.set_xticks(range(len(names)))
        ax.set_xticklabels([{"constant_mean_evaluator_only": "constant\n(evaluator-only)",
                             "floor_PRIVILEGED": "floor\n(PRIVILEGED)"}.get(r, r) for r in names], fontsize=7)
        ax.set_title({"L1": "L1 camera -> sonar (footprint)", "L2": "L2 sonar -> camera (valid box)"}[cid], fontsize=9)
        ax.set_ylabel("squared error per element", fontsize=8)
    refs = {n: v["pairs"] for n, v in summary["references"].items()}
    names = [n for n in refs if refs[n]["share"] is not None]
    axes[2].barh(range(len(names)), [refs[n]["share"] for n in names], color="#55A868")
    axes[2].errorbar([refs[n]["share"] for n in names], range(len(names)),
                     xerr=[[refs[n]["share"] - (refs[n]["low"] if refs[n]["low"] is not None else refs[n]["share"])
                            for n in names],
                           [(refs[n]["high"] if refs[n]["high"] is not None else refs[n]["share"]) - refs[n]["share"]
                            for n in names]], fmt="none", color="black", lw=1)
    axes[2].axvline(.5, color="grey", lw=.8, ls="--")
    axes[2].set_yticks(range(len(names)))
    axes[2].set_yticklabels(names, fontsize=7)
    axes[2].set_title("agreement: share of pair-level matching trials won", fontsize=9)
    fig.tight_layout()
    fig.savefig(output / "figure_ladders_agreement.png", dpi=110)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 3.4))
    labels, values, lows, highs = [], [], [], []
    for cid, entry in summary["flags"].items():
        for control in METAMER_CONTROLS:
            c = entry.get(control)
            if c and c["estimate"] is not None:
                labels.append(f"{cid} {control}")
                values.append(c["estimate"] + .5)
                lows.append(c["estimate"] + .5 - ((c["low"] if c["low"] is not None else c["estimate"]) + .5))
                highs.append(((c["high"] if c["high"] is not None else c["estimate"]) + .5) - (c["estimate"] + .5))
    if labels:
        ax.barh(range(len(labels)), values, xerr=[lows, highs], color="#C44E52")
        ax.axvline(.5, color="grey", lw=.8, ls="--")
        ax.set_yticks(range(len(labels)))
        ax.set_yticklabels(labels, fontsize=8)
        ax.set_xlim(0, 1)
        ax.set_title("metamers: share of pairs where the larger residual marks the larger blind Brier", fontsize=9)
    fig.tight_layout()
    fig.savefig(output / "figure_metamers.png", dpi=110)
    plt.close(fig)


def fmt_number(value, digits=3):
    return "undefined" if value is None else f"{value:.{digits}g}"


def fmt_interval(c, digits=3):
    """Estimate [low, high] to `digits` significant figures (L1 and L2 effects are small in absolute terms)."""
    if c is None or c.get("estimate") is None:
        return "undefined"
    low = "-" if c.get("low") is None else f"{c['low']:.{digits}g}"
    high = "-" if c.get("high") is None else f"{c['high']:.{digits}g}"
    return f"{c['estimate']:+.{digits}g} [{low}, {high}]"


def fmt_share(c):
    if c is None or c.get("share") is None:
        return "undefined"
    return f"{c['share']:.3f} [{fmt_number(c.get('low'))}, {fmt_number(c.get('high'))}]"


def write_report(output, summary, settings, info):
    lines = [f"# Stage 9.2 {settings['mode']} run: {output.name}", "",
             f"Scenes: {summary['scenes']}; metamer pairs per kind: {settings['metamer_pairs']}; nominal pair: "
             f"{NOMINAL[0]} optical, {NOMINAL[1]} acoustic; device {info['device']}.", "",
             "## Primaries (95% intervals)", "", "| rule | estimate | verdict |", "|---|---|---|"]
    for cid in PRIMARY:
        entry = summary["contrasts"].get(cid) or summary["flags"][cid[:2]].get("blind")
        lines.append(f"| {cid} | {fmt_interval(entry)} | {summary['verdicts'][cid]} |")
    lines += ["", "## Secondary (95% intervals)", "", "| contrast | estimate |", "|---|---|"]
    for cid, entry in summary["secondary"].items():
        lines.append(f"| {cid} | {fmt_interval(entry)} |")
    identity = summary["partner_identity"]
    lines += ["", "Partner pairs at the nominal pair (shares of sequences): sonar inputs bit-identical "
              f"{identity['sonar_identical_share']:.3f}; camera inputs bit-identical "
              f"{identity['camera_identical_share']:.3f}; informative (both differ) {identity['informative_share']:.3f}.",
              "", "## Ladders (squared error per element)", "",
              "The constant predictor is model-free but evaluator-only (its pixels are the scored region); the floor is "
              "PRIVILEGED (it reads the true scene). Neither is an input.", ""]
    for cid, ladder in summary["ladders"].items():
        rungs = "; ".join(f"{k} {v:.4g}" for k, v in ladder.items() if isinstance(v, float))
        lines.append(f"- {cid}: {rungs}")
    lines += ["", "## Validity: occupancy against FusionNet (box Brier, SharedLatentNet - FusionNet)", "",
              "| encoding | difference | FusionNet Brier | non-inferior |", "|---|---|---|---|"]
    for encoding, v in summary["validity"].items():
        lines.append(f"| {encoding} | {fmt_interval(v)} | {fmt_number(v['fusion_brier'], 4)} | {v['non_inferior']} |")
    lines.append(f"\nValidity holds: {summary['validity_holds']} (undefined when an interval is).")
    lines += ["", "## Agreement references (share of trials won, 95% interval: pair-level; per-anchor)", "",
              "| reference | pair-level | per-anchor |", "|---|---|---|"]
    for name, ref in summary["references"].items():
        lines.append(f"| {name} | {fmt_share(ref['pairs'])} | {fmt_share(ref['anchors'])} |")
    lines += ["", "## Cross-modal mismatch detector (positive = partner-mismatched)", ""]
    for name, d in summary["detector"].items():
        lines.append(f"- {name}: AUROC {fmt_number(d['auroc'])} [{fmt_number(d['auroc_low'])}, "
                     f"{fmt_number(d['auroc_high'])}]; paired share {fmt_number(d['paired_share'])}")
    lines += ["", "## L4 and L5 qualifiers (blind encoding)", ""]
    for cid, entry in summary["flags"].items():
        blind = entry.get("blind") or {}
        lines.append(f"- {cid}: {entry['pairs']} pairs; edited share {blind.get('edited_share')}; larger-member share "
                     f"{blind.get('larger_share')} ({blind.get('larger_pairs')} pairs); smaller-member share "
                     f"{blind.get('smaller_share')} ({blind.get('smaller_pairs')} pairs); follows belief "
                     f"{blind.get('follows_belief')}; {entry.get('edited_member_rule')}. Controls: none "
                     f"{fmt_interval(entry.get('none'))}, other pair {fmt_interval(entry.get('other_pair'))}.")
    lines += ["", "## Kit acceptance", "", f"accepted: {info['kit_accepted']}", "",
              "## Wording rules", ""] + [f"- {v}" for v in WORDING.values()]
    lines += ["", "Protected files: " + json.dumps(info["protected"]), ""]
    (output / "report.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run, finish, verify

def run(output, mode):
    output = output.resolve()
    try:
        if output.relative_to(RESULTS_DIR) == Path("."):
            raise ValueError
    except ValueError:
        raise ValueError("output must be a folder under results/stage_9_2") from None
    if any((output / name).exists() for name in ("raw_metrics.npz", "summary.json")):
        raise FileExistsError("this run folder was already evaluated")
    settings = protocol_settings(mode)
    if mode == "test":
        if not PROTOCOL_FILE.exists() or json.loads(PROTOCOL_FILE.read_text()) != settings:
            raise AssertionError("settings differ from the frozen protocol (or it is missing)")
        for other in RESULTS_DIR.rglob("protocol_used.json"):
            if other.parent != output and json.loads(other.read_text())["mode"] == "test":
                raise FileExistsError(f"the test set was already run (or attempted) in {other.parent.name}")
    if training.MANIFEST.exists():
        training.check_protected()
    output.mkdir(parents=True, exist_ok=True)
    log_path = output / "execution.log"
    attempt = 1
    if (output / "protocol_used.json").exists():
        earlier = json.loads((output / "protocol_used.json").read_text())
        if earlier["mode"] != mode:
            raise FileExistsError(f"this folder holds a {earlier['mode']} attempt; use another folder")
        log("RESTART: an earlier attempt ended before writing raw metrics", log_path)
        if (output / "environment.json").exists():
            attempt = json.loads((output / "environment.json").read_text()).get("attempt", 1) + 1
    write_json(output / "protocol_used.json", settings)
    device = pick_device()
    if mode != "smoke" and device.type != "mps":
        raise RuntimeError(f"pilot and test runs evaluate on mps, not {device.type}")
    write_json(output / "environment.json", {
        "python": platform.python_version(), "machine": platform.machine(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": sha(PROTOCOL_FILE) if mode == "test" else None,
        "attempt": attempt, "attempt_note": "attempts after the first restarted a run that wrote no raw metrics"})
    log(f"Stage 9.2 evaluation -> {output} (mode={mode}, device={device}, attempt {attempt})", log_path)
    with get_context("spawn").Pool(WORKERS) as pool:
        started = time.time()
        context = evaluation_context(settings, pool, device)
        log(f"networks, centring means and inputs ready ({time.time() - started:.0f} s)", log_path)
        raw, digests, metamer_digest, checks, examples, scene_seconds, seconds = evaluate(settings, context, log_path)
    np.savez_compressed(output / "examples.npz", **examples)
    write_json(output / "dataset_sha256.json", {"per_scene": digests, "metamers": metamer_digest,
                                                "all": hashlib.sha256("".join(digests).encode()).hexdigest()})
    write_json(output / "kit_acceptance.json", checks)
    write_json(output / "timing.json", {"evaluation_seconds": seconds, "scene_seconds": scene_seconds,
                                        "seconds_per_scene": scene_seconds / len(digests)})
    np.savez_compressed(output / "raw_metrics.npz", **raw)        # last: its presence marks a completed evaluation
    log(f"evaluation finished in {seconds:.0f} s", log_path)
    finish(output)


def finish(output):
    output = output.resolve()
    for name in ("protocol_used.json", "environment.json", "raw_metrics.npz", "examples.npz", "dataset_sha256.json",
                 "kit_acceptance.json"):
        if not (output / name).exists():
            raise FileNotFoundError(f"{name} is missing: the evaluation did not complete")
    if (output / "artifact_sha256.json").exists():
        raise FileExistsError("this run is already finished")
    settings = json.loads((output / "protocol_used.json").read_text())
    raw = dict(np.load(output / "raw_metrics.npz", allow_pickle=False))
    checks = json.loads((output / "kit_acceptance.json").read_text())
    summary = summarize(raw, settings, checks)
    write_json(output / "summary.json", summary)
    if settings["mode"] == "pilot":
        timing = json.loads((output / "timing.json").read_text())
        write_json(output / "pilot.json", pilot_recommendation(summary, settings, timing["seconds_per_scene"]))
    make_figures(output, dict(np.load(output / "examples.npz")), summary)
    try:
        protected = (training.check_protected() if training.MANIFEST.exists()
                     else {"verified_files": 0, "changed_files": []})
    except AssertionError as error:
        protected = {"verified_files": 0, "error": str(error)}
    info = {"device": json.loads((output / "environment.json").read_text())["device"], "protected": protected,
            "verdicts": summary["verdicts"], "kit_accepted": checks["accepted"]}
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", info)
    write_json(output / "artifact_sha256.json", {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*"))
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log",
                                                                                   ".DS_Store")})
    log(f"done: {summary['verdicts']}; kit accepted {checks['accepted']}", output / "execution.log")


def replay_difference(new, old, name):
    """The largest relative difference of a replayed array from the saved one over its finite entries. Raises when the
    shape, the set of finite entries or any non-finite value differs, so an undefined entry never hides a change."""
    new, old = np.asarray(new, dtype=np.float64), np.asarray(old, dtype=np.float64)
    if new.shape != old.shape:
        raise AssertionError(f"replay changes the shape of {name}")
    finite = np.isfinite(old)
    if not np.array_equal(finite, np.isfinite(new)) or not np.array_equal(new[~finite], old[~finite], equal_nan=True):
        raise AssertionError(f"replay changes the undefined entries of {name}")
    if not finite.any():
        return 0.
    return float(np.max(np.abs(new[finite] - old[finite]) / np.maximum(1., np.abs(old[finite]))))


def verify(output, replay_scenes=None):
    output = output.resolve()
    settings = json.loads((output / "protocol_used.json").read_text())
    if settings["mode"] == "test" and not training.MANIFEST.exists():
        raise FileNotFoundError("the protected-file snapshot of this study is missing")
    manifest = json.loads((output / "artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(output / name) != digest:
            raise AssertionError(f"artifact changed: {name}")
    if "error" in json.loads((output / "run_info.json").read_text())["protected"]:
        raise AssertionError("protected files changed during the run (see run_info.json)")
    if settings != protocol_settings(settings["mode"]):
        raise AssertionError("settings no longer reproduce from the code (analysis code or frozen inputs changed)")
    if settings["mode"] == "test" and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("frozen protocol differs from the protocol used")
    raw = dict(np.load(output / "raw_metrics.npz", allow_pickle=False))
    checks = json.loads((output / "kit_acceptance.json").read_text())
    saved = json.loads((output / "dataset_sha256.json").read_text())
    counts = {len(saved["per_scene"]), *(len(raw[k]) for k in ("counts", "sse", "l1", "l2", "trials_shared",
                                                                "pairs_shared", "partner_identical"))}
    if counts != {settings["test_scenes"]}:
        raise AssertionError(f"scene counts disagree: {sorted(counts)} vs {settings['test_scenes']} in the protocol")
    summary = summarize(raw, settings, checks)
    if json.loads(json.dumps(summary)) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    if settings["mode"] == "pilot":
        timing = json.loads((output / "timing.json").read_text())
        fresh = json.loads(json.dumps(clean_json(pilot_recommendation(summary, settings, timing["seconds_per_scene"]))))
        if fresh != json.loads((output / "pilot.json").read_text()):
            raise AssertionError("pilot.json does not reconstruct from raw metrics")
    replay = min(settings["replay"]["scenes"] if replay_scenes is None else replay_scenes, settings["test_scenes"])
    device = pick_device()
    if not settings["smoke"] and device.type != "mps":
        raise RuntimeError(f"pilot and test runs are replayed on mps, not {device.type}")
    largest = 0.
    with get_context("spawn").Pool(WORKERS) as pool:
        context = evaluation_context(settings, pool, device)
        for scene in range(settings["test_scenes"]):
            if scene < replay:
                arrays, digest, _ = scene_evaluation(settings, scene, context)
                for key, new in arrays.items():
                    old = raw[key][scene]
                    if key.startswith(("counts", "l1_count", "l2_count", "partner_identical")):
                        if not np.array_equal(new, old):
                            raise AssertionError(f"replay changes the {key} of scene {scene}")
                    else:
                        largest = max(largest, replay_difference(new, old, f"{key} of scene {scene}"))
            else:
                digest = scene_digest(settings, scene, context)
            if digest != saved["per_scene"][scene]:
                raise AssertionError(f"test data of scene {scene} do not regenerate exactly")
        metamer_raw, fresh_checks, metamer_digest, _ = metamer_evaluation(settings, context)
    if metamer_digest != saved["metamers"] or json.loads(json.dumps(fresh_checks)) != checks:
        raise AssertionError("the metamer set or its acceptance checks do not regenerate exactly")
    for key, new in metamer_raw.items():
        largest = max(largest, replay_difference(new, raw[key], key))
    if not largest <= settings["replay"]["relative_tolerance"]:
        raise AssertionError(f"replay differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True,
              "test_data_regenerated_scenes": settings["test_scenes"], "replay_scenes": replay,
              "metamers_regenerated": True, "kit_accepted": checks["accepted"],
              "replay_max_relative_difference": largest,
              "verdicts": json.loads((output / "summary.json").read_text())["verdicts"],
              "protected": training.check_protected() if training.MANIFEST.exists() else None}
    print(json.dumps(result, indent=1))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write-protocol", action="store_true")
    mode.add_argument("--output", type=Path)
    mode.add_argument("--finish", type=Path)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    if args.write_protocol:
        write_protocol()
    elif args.finish:
        finish(args.finish)
    elif args.verify:
        verify(args.verify)
    else:
        if args.smoke and args.pilot:
            raise ValueError("choose --smoke or --pilot")
        run(args.output, "smoke" if args.smoke else "pilot" if args.pilot else "test")


if __name__ == "__main__":
    main()
