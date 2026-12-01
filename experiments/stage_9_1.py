"""Stage 9.1: multimodal fusion baselines. The single test evaluation, statistics, report and verify.

Usage, from the repository root:
  .venv/bin/python experiments/stage_9_1.py --write-protocol
  .venv/bin/python experiments/stage_9_1.py --output results/stage_9_1/<run>            (the single test run)
  .venv/bin/python experiments/stage_9_1.py --pilot --output results/stage_9_1/<pilot>   (power pilot, smoke seed)
  .venv/bin/python experiments/stage_9_1.py --smoke --output results/stage_9_1/<smoke run>
  .venv/bin/python experiments/stage_9_1.py --finish results/stage_9_1/<run>
  .venv/bin/python experiments/stage_9_1.py --verify results/stage_9_1/<run>
(The protected snapshot is experiments/stage_9_1_train.py --snapshot-protected.)

**Question.** Does combining the camera and the sonar beat either sensor alone, and does the gain come from
scene-specific evidence rather than pooled priors?

**Scenes.** The eight Stage 8.5 families (the seven Stage 7.6 families plus held-out compositions) × 2 shapes × 12
frames, rendered by both sensors exactly as in Stage 8.5.

**Systems.** All use public inputs only.
- **FusionNet** (primary): three networks from the frozen training run. It is run in 25 encodings:
  - matched at the 9 condition pairs
  - each sensor alone
  - mismatched sonar or camera: from the same scene's partner shape (same trajectory and draws), or from the next test
    scene (cross-scene)
  - partial reveals: the last 1, 3 or 6 pings, or camera frames
- **The frozen Stage 7.7E optical and Stage 8.4 acoustic arbiters and bare broad networks,** through Stage 8.5's exact
  replicas.
- **Late-fusion rules over the two arbiters:** product, prior-corrected product, pooled (weights fitted on the power
  pilot), and public gating.
- **PRIVILEGED bounds:** cell gating and oracle selection.

**Regions.** Evaluator-only, the Stage 8.5 bins: camera temporal × sonar temporal × class × range band, inside the
dilated box. Plus `camera_not_yet`: every box pixel the camera has not seen so far.

**Metamers.** A separate set on fresh seeds checks the kit's acceptance criteria K1–K3. It also scores FusionNet at the
pair level on the pixels where the two members differ.
"""
import argparse
import dataclasses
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
from experiments.stage_7_2 import clean_json, log, pick_device, sha, write_json
from experiments.stage_7_4_7_6_v2 import ReferenceCache
from experiments.stage_7_7a import DILATION, FALLBACK, MIN_COUNT, intensity_probability
from experiments.stage_7_7c import checkpoint_paths as optical_checkpoints
from experiments.stage_7_7c import compositions_shapes as optical_compositions
from experiments.stage_7_7c import libraries as optical_libraries, load_networks as load_optical_networks
from experiments.stage_7_7c import scene_arrays as optical_scene_arrays
from experiments.stage_7_7c import scene_evaluation as optical_scene_evaluation
from experiments.stage_7_7c_train import NETWORK_SEEDS_7_7C
from experiments.stage_7_7d import PAIRS
from experiments.stage_8_2_train import load_network
from experiments.stage_8_4 import TRAINING_RUN as STAGE_8_4_RUN, broad_paths
from experiments.stage_8_4 import training_artifacts as stage_8_4_artifacts
from experiments.stage_8_4_train import (
    STAGE_8_2_TRAINING, STAGE_8_3_TRAINING, experience, libraries as acoustic_libraries, reader_and_alpha,
    stage_8_2_networks,
)
from experiments.stage_8_5 import (
    BANDS, BINS, CLASSES, RANGE_EDGES_M, REGIONS as REGIONS_8_5, TEMPORAL, bin_index, network_outputs, region_bins,
    scene_digest, temporal,
)
from experiments.stage_9_1_train import (
    MANIFEST, OWN_FILES, TRAINING_PROTOCOL_FILE, check_protected, checkpoint_paths as fusion_checkpoints,
)
from src.underwater_benchmark import CARDINAL_VELOCITIES, TEST_OCCLUSION_FRACTIONS, array_sha256, draw_scene
from src.underwater_benchmark import frozen_polygon_family
from src.underwater_environment import CONDITIONS as OPTICAL_CONDITIONS, shape_mask
from src.underwater_environment_v2 import render_sensor_v2
from src.underwater_fusion import REVEAL_COUNTS, load_fusion, pack_inputs, predict_fusion, presence
from src.underwater_fusion_kit import (
    ECE_BINS, METAMER_KINDS, calibration_sums, difference_pixels, expected_calibration_error, fit_pooling, gated,
    metamer_pair, oracle_select, pooled, prior_corrected_product, product_rule,
)
from src.underwater_grammar import CANVAS, familiar_canvas_shapes, grammar_shapes
from src.underwater_memory import pixel_categories
from src.underwater_multimodal import SONAR_POSES, check_tall_objects
from src.underwater_sonar import ACOUSTIC_CONDITIONS, SonarConfig, environment_description, render_sonar
from src.underwater_sonar_imagination import FAMILIES, acoustic_scene
from src.underwater_sonar_perception import LIT, OBSERVED, coverage_map, sonar_features
from src.underwater_sonar_reference import render_test_sequence
from src.underwater_modality_comparison import acoustic_condition_predictions, optical_combinations, range_bands

# ----------------------------------------------------------------------------- seeds of Stage 9.1 (fresh; scanned)

TEST_SEED_9_1 = 910300
TEST_SHAPES_SEED_9_1 = 910400
METAMER_SEED_9_1 = 910700
METAMER_SHAPES_SEED_9_1 = 910710
BOOTSTRAP_SEED_9_1 = 910900
SMOKE_SEEDS_9_1 = {"feasibility": 919901, "feasibility_shapes": 919902, "smoke_test": 919903, "smoke_test_shapes": 919904,
                   "pilot": 919905, "pilot_shapes": 919906, "unit_tests": 919907, "unit_test_shapes": 919908,
                   "smoke_metamers": 919913, "smoke_metamer_shapes": 919914, "pilot_metamers": 919915,
                   "pilot_metamer_shapes": 919916, "feasibility_metamers": 919917, "feasibility_metamer_shapes": 919918}

PROTOCOL_FILE = ROOT / "research" / "stage_9_1" / "protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_9_1"
TRAINING_RUN = "results/stage_9_1/20261201_fusion_v1"
PILOT_RUN = "results/stage_9_1/pilot_20261201"           # the power pilot: its pilot.json sets the scene count and pooling
ANALYSIS_CODE = ("src/underwater_fusion.py", "src/underwater_fusion_kit.py", "experiments/stage_9_1.py",
                 "experiments/stage_9_1_train.py")
STAGE_7_7C_RUN = "results/stage_7_7c/20261130_compositional_v1"
STAGE_7_7E_RUN = "results/stage_7_7e/20261130_arbitration_v1"
MIN_SCENES_WITH_PIXELS = 10
MIN_DEFINED_REPLICATES = .99
PILOT_SCENES = 24
SMOKE_SCENES = 2
REPLAY_SCENES = 2
WORKERS = 8
CONFIG = SonarConfig()
POSE = SONAR_POSES["south"]
OPTICAL = tuple(OPTICAL_CONDITIONS)                     # clean, low, high
ACOUSTIC = ("clean", "standard", "degraded")
NOMINAL = ("low", "standard")
LAST_FRAME = 11
INSTANCES = 3                                           # three FusionNet seeds; three arbiter pairs
METAMER_PAIRS = {"test": 32, "pilot": 8, "smoke": 2}    # per kind
MAX_METAMER_CANDIDATES = 4000                           # scene draws tried per kind before giving up
METAMER_FRACTIONS = {"camera": TEST_OCCLUSION_FRACTIONS[-1], "double": TEST_OCCLUSION_FRACTIONS[-1], "sonar": None}
K2_MIN_SHARE = .9
UNFITTED_POOLING = (1., 1., 0.)                         # the pilot's and smoke runs' placeholder (the naive product)
POOLING_SUBSAMPLE = 8                                   # the pilot keeps every 8th box pixel to fit the pooling weights

# ----------------------------------------------------------------------------- evaluation cells

FUSION_ENCODINGS = (["both"] + ["camera_only", "sonar_only"]
                    + [f"sonar_last{k}" for k in REVEAL_COUNTS] + [f"camera_last{k}" for k in REVEAL_COUNTS])
MISMATCHES = ("partner_sonar", "partner_camera", "cross_sonar", "cross_camera")
LATE_RULES = ("product", "prior_corrected_product", "gated_public")
PRIVILEGED = ("gated_cells", "oracle_select")


def _cells():
    cells = []
    for o in OPTICAL:
        for a in ACOUSTIC:
            cells += [("fusion", o, a), ("pooled", o, a)]
    for o in OPTICAL:
        cells += [("fusion_camera_only", o, "-"), ("optical_arbiter", o, "-"), ("optical_broad", o, "-")]
    for a in ACOUSTIC:
        cells += [("fusion_sonar_only", "-", a), ("acoustic_arbiter", "-", a), ("acoustic_broad", "-", a)]
    o, a = NOMINAL
    cells += [(f"fusion_{m}", o, a) for m in MISMATCHES]
    cells += [(rule, o, a) for rule in LATE_RULES + PRIVILEGED]
    cells += [(f"fusion_{name}", o, a) for name in FUSION_ENCODINGS[3:]]
    return cells


CELLS = _cells()
CELL_INDEX = {cell: i for i, cell in enumerate(CELLS)}
LAST_CELLS = ([("fusion", *NOMINAL), ("fusion_camera_only", NOMINAL[0], "-"), ("fusion_sonar_only", "-", NOMINAL[1])]
              + [(f"fusion_{name}", *NOMINAL) for name in FUSION_ENCODINGS[3:]])
LAST_INDEX = {cell: i for i, cell in enumerate(LAST_CELLS)}
ECE_SYSTEMS = ("fusion", "fusion_camera_only", "fusion_sonar_only", "optical_arbiter", "acoustic_arbiter", "product",
               "prior_corrected_product", "pooled", "gated_public")
ECE_REGIONS = ("box", "camera_not_yet", "prior_only")
METAMER_SYSTEMS = ("fusion", "fusion_camera_only", "fusion_sonar_only")


def nominal_cell(system):
    """The cell of a system at the nominal pair (single-sensor systems carry '-' for the other sensor)."""
    o, a = NOMINAL
    for cell in ((system, o, a), (system, o, "-"), (system, "-", a)):
        if cell in CELL_INDEX:
            return cell
    raise KeyError(system)


# ----------------------------------------------------------------------------- regions and contrasts

REGIONS = {**REGIONS_8_5,
           "camera_not_yet": {"camera": ["not_yet"], "meaning": "every box pixel the camera has not seen so far (new "
                                                                  "information, sonar memory and prior only)"}}
PRIMARY = {
    "U1_fusion_vs_camera_only": ("both sensors better", "camera only better"),
    "U2_fusion_vs_sonar_only": ("both sensors better", "sonar only better"),
    "U3_sonar_shape_evidence": ("matched sonar better", "partner-mismatched sonar better"),
    "U4_camera_evidence": ("matched camera better", "partner-mismatched camera better"),
}


def regions_with_classes():
    out = {}
    for name, spec in REGIONS.items():
        out[name] = region_bins(spec.get("camera"), spec.get("sonar"))
        for cls in CLASSES:
            out[f"{name}_{cls}"] = region_bins(spec.get("camera"), spec.get("sonar"), classes=(cls,))
    return out


def _t(system, optical, acoustic, region, frame="all", family=None):
    return {"system": system, "optical": optical, "acoustic": acoustic, "region": region, "frame": frame,
            "family": family}


def _n(system, region, frame="all", family=None):
    return _t(*nominal_cell(system), region, frame, family)


def _c(cid, role, terms, coefficients=(1., -1.)):
    return {"id": cid, "role": role, "terms": list(terms), "coefficients": list(coefficients)}


def _contrasts():
    out = [
        _c("U1_fusion_vs_camera_only", "primary: FusionNet both sensors - camera only, whole box",
           (_n("fusion", "box"), _n("fusion_camera_only", "box"))),
        _c("U2_fusion_vs_sonar_only", "primary: FusionNet both sensors - sonar only, whole box",
           (_n("fusion", "box"), _n("fusion_sonar_only", "box"))),
        _c("U3_sonar_shape_evidence", "primary: FusionNet matched - partner-mismatched sonar, where the camera has not "
                                      "seen so far", (_n("fusion", "camera_not_yet"),
                                                      _n("fusion_partner_sonar", "camera_not_yet"))),
        _c("U4_camera_evidence", "primary: FusionNet matched - partner-mismatched camera, where the camera sees and the "
                                 "sonar does not", (_n("fusion", "camera_advantage"),
                                                    _n("fusion_partner_camera", "camera_advantage"))),
    ]
    sonar_ladder = ("fusion_camera_only", "fusion_cross_sonar", "fusion_partner_sonar", "fusion")
    camera_ladder = ("fusion_sonar_only", "fusion_cross_camera", "fusion_partner_camera", "fusion")
    for name, ladder, region in (("sonar", sonar_ladder, "camera_not_yet"), ("camera", camera_ladder, "camera_advantage")):
        for lower, upper in zip(ladder[:-1], ladder[1:]):
            out.append(_c(f"S_ladder_{name}_{upper}_minus_{lower}", f"secondary: {name} mismatch ladder step",
                          (_n(upper, region), _n(lower, region))))
        out.append(_c(f"S_ladder_{name}_fusion_minus_{ladder[0]}", f"secondary: {name} ladder, whole step",
                      (_n("fusion", region), _n(ladder[0], region))))
    for cid in ("U1_fusion_vs_camera_only", "U2_fusion_vs_sonar_only", "U3_sonar_shape_evidence", "U4_camera_evidence"):
        base = next(c for c in out if c["id"] == cid)
        for cls in CLASSES:
            out.append(_c(f"S_{cid}_{cls}", "secondary: pixel class",
                          [dict(t, region=f"{t['region']}_{cls}") for t in base["terms"]]))
        for family in FAMILIES:
            out.append(_c(f"S_{cid}_{family}", "secondary: family", [dict(t, family=family) for t in base["terms"]]))
    for region in ("box", "camera_advantage", "camera_not_yet"):
        out.append(_c(f"V1_camera_only_vs_optical_broad_{region}", "secondary validity: FusionNet camera only - the "
                      "frozen optical broad network (same experience)", (_n("fusion_camera_only", region),
                                                                          _n("optical_broad", region))))
        out.append(_c(f"V2_sonar_only_vs_acoustic_broad_{region}", "secondary validity: FusionNet sonar only - the "
                      "frozen acoustic broad network (same experience)", (_n("fusion_sonar_only", region),
                                                                           _n("acoustic_broad", region))))
    for region in ("box", "new_information", "sensing_vs_camera_memory", "camera_advantage", "prior_only",
                   "camera_not_yet"):
        for system in ("fusion", "pooled"):
            for arbiter in ("optical_arbiter", "acoustic_arbiter"):
                out.append(_c(f"V_{system}_vs_{arbiter}_{region}", "secondary external: against a frozen single-sensor "
                              "arbiter", (_n(system, region), _n(arbiter, region))))
    for region in ("box", "prior_only", "camera_not_yet"):
        for rule in ("product", "prior_corrected_product", "gated_public"):
            out.append(_c(f"L_{rule}_vs_pooled_{region}", "secondary: late-fusion rule against pooling",
                          (_n(rule, region), _n("pooled", region))))
        out.append(_c(f"L_fusion_vs_pooled_{region}", "secondary: early against late fusion",
                      (_n("fusion", region), _n("pooled", region))))
        out.append(_c(f"L_oracle_select_vs_pooled_{region}", "secondary, PRIVILEGED bound: oracle selection - pooling",
                      (_n("oracle_select", region), _n("pooled", region))))
        out.append(_c(f"L_gated_cells_vs_gated_public_{region}", "secondary, PRIVILEGED: the value of the true "
                      "visibility cells for gating", (_n("gated_cells", region), _n("gated_public", region))))
    for o in OPTICAL:
        for a in ACOUSTIC:
            if (o, a) == NOMINAL:
                continue
            out.append(_c(f"S_grid_camera_only_{o}_{a}", "secondary: condition grid, both - camera only (box)",
                          (_t("fusion", o, a, "box"), _t("fusion_camera_only", o, "-", "box"))))
            out.append(_c(f"S_grid_sonar_only_{o}_{a}", "secondary: condition grid, both - sonar only (box)",
                          (_t("fusion", o, a, "box"), _t("fusion_sonar_only", "-", a, "box"))))
    for k in REVEAL_COUNTS:
        out.append(_c(f"R_sonar_last{k}_vs_camera_only", "secondary: sonar reveal at the last frame, camera-not-yet "
                      "pixels", (_n(f"fusion_sonar_last{k}", "camera_not_yet", "last"),
                                 _n("fusion_camera_only", "camera_not_yet", "last"))))
        out.append(_c(f"R_camera_last{k}_vs_sonar_only", "secondary: camera reveal at the last frame, camera-advantage "
                      "pixels", (_n(f"fusion_camera_last{k}", "camera_advantage", "last"),
                                 _n("fusion_sonar_only", "camera_advantage", "last"))))
    out.append(_c("R_sonar_last12_vs_camera_only", "secondary: sonar reveal, all 12 pings",
                  (_n("fusion", "camera_not_yet", "last"), _n("fusion_camera_only", "camera_not_yet", "last"))))
    out.append(_c("R_camera_last12_vs_sonar_only", "secondary: camera reveal, all 12 frames",
                  (_n("fusion", "camera_advantage", "last"), _n("fusion_sonar_only", "camera_advantage", "last"))))
    return out


CONTRASTS = _contrasts()
VERDICT_RULES = {cid: {"contrast": cid, "negative": labels[0], "positive": labels[1],
                       "rule": "the first label if the 95% interval lies below 0, the second if above 0, otherwise "
                               "inconclusive; undefined with pixels in fewer than 10 scenes in any term's region, or "
                               "with fewer than 99% of the bootstrap replicates defined"}
                 for cid, labels in PRIMARY.items()}
WORDING_RULE = ("Every claim names its contrast, region, condition pair and system. U1 and U2 compare FusionNet with "
                "itself with one sensor removed (like for like); they show what each sensor adds inside one model, not "
                "that fusion beats the best single-sensor system, which the secondary V contrasts address. U3 and U4 "
                "isolate scene-specific shape evidence: the partner sequence has the same trajectory and draws. A gain "
                "that survives mismatch is pooled prior, not evidence.")
PILOT_RULE = {"candidates": [48, 96, 144, 192, 240], "contrasts": list(PRIMARY),
              "precision": "all four primary contrasts must meet it: a primary meets it only if it has a defined verdict "
                           "at the pilot (pixels in at least 10 scenes and at least 99% of the bootstrap replicates "
                           "defined) and its scene-bootstrap 95% half-width scaled by sqrt(24 / N) is at most "
                           "max(0.25 x |estimate|, 0.002)", "time_cap_minutes": 120,
              "choice": "the smallest candidate meeting the precision rule whose projected evaluation time is within the "
                        "cap; otherwise the largest candidate within the cap; if every candidate exceeds the cap, the "
                        "smallest (flagged). Precommitted: the cap may bind, and an inconclusive primary is a reportable "
                        "outcome",
              "pooling": "the pilot also fits the pooling weights (w_o, w_a, c) on its box pixels at the nominal pair "
                         "(every 8th pixel, all three arbiter pairs); the test run uses them unchanged"}


# ----------------------------------------------------------------------------- protocol

def fusion_paths():
    settings = json.loads((ROOT / TRAINING_RUN / "training" / "training_protocol_used.json").read_text())
    return [p for p in fusion_checkpoints(ROOT / TRAINING_RUN / "training", settings).values()]


def frozen_inputs():
    files = [f"{STAGE_7_7C_RUN}/calibration.json", f"{STAGE_7_7E_RUN}/calibration.json",
             f"{STAGE_8_3_TRAINING}/memory_fit.json", f"{STAGE_8_2_TRAINING}/dataset_sha256.json",
             f"{TRAINING_RUN}/training/constants.json", f"{TRAINING_RUN}/training/training_artifact_sha256.json",
             str(TRAINING_PROTOCOL_FILE.relative_to(ROOT))]
    files += [str(p.relative_to(ROOT)) for p in optical_checkpoints().values()]
    files += [path for path, _ in stage_8_2_networks().values()]
    files += [str(p.relative_to(ROOT)) for p in fusion_paths()]
    return {**{name: sha(ROOT / name) for name in sorted(files)}, **stage_8_4_artifacts(STAGE_8_4_RUN)}


MODE_FIELDS = ("mode", "smoke", "test_seed", "compositions_shapes_seed", "metamer_seed", "metamer_shapes_seed",
               "test_scenes", "metamer_pairs", "power_pilot", "pooling_weights")


def pilot_record():
    folder = ROOT / PILOT_RUN
    used = json.loads((folder / "protocol_used.json").read_text())
    if used["mode"] != "pilot" or not (folder / "artifact_sha256.json").is_file():
        raise AssertionError("the power pilot is not a finished pilot run")
    return json.loads((folder / "pilot.json").read_text()), used


def settings_mismatch(settings, pilot_settings):
    """The fields, outside MODE_FIELDS, on which two settings dicts differ (the test run's against its pilot's)."""
    return sorted(k for k in set(settings) | set(pilot_settings)
                  if k not in MODE_FIELDS and settings.get(k) != pilot_settings.get(k))


def check_training_code():
    """The training code must still hash to the frozen training protocol's pins (it is imported by this runner)."""
    pins = json.loads(TRAINING_PROTOCOL_FILE.read_text())["code_sha256"]
    changed = [name for name, digest in pins.items() if sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"the training code differs from the frozen training protocol: {changed}")


def protocol_settings(mode="test"):
    """The settings of a mode. For the test mode, the scene count, the pooling weights and the pilot record come from
    the finished power pilot, and every other field must equal the pilot's."""
    if mode == "test":
        record, used = pilot_record()
        folder = ROOT / PILOT_RUN
        pilot = {"run": PILOT_RUN, "pilot_json_sha256": sha(folder / "pilot.json"),
                 "artifact_manifest_sha256": sha(folder / "artifact_sha256.json"),
                 "recommended_test_scenes": record["recommended_test_scenes"],
                 "pooling_weights": record["pooling"]["weights"]}
        settings = mode_settings("test", pilot)
        mismatched = settings_mismatch(settings, used)
        if mismatched:
            raise AssertionError(f"the power pilot used other settings: {mismatched}")
        return settings
    return mode_settings(mode)


def mode_settings(mode, pilot=None):
    """The settings of one mode, without the pilot check. pilot: the test mode's pilot record (run, digests, scene count
    and pooling weights)."""
    if mode not in ("test", "pilot", "smoke"):
        raise ValueError("mode must be test, pilot or smoke")
    if mode != "smoke" and not MANIFEST.exists():
        raise FileNotFoundError("the protected-file snapshot of this study is missing")
    if (mode == "test") != (pilot is not None):
        raise ValueError("the test mode needs the pilot record; other modes take none")
    check_training_code()
    test_scenes = pilot["recommended_test_scenes"] if pilot else None
    weights = list(pilot["pooling_weights"]) if pilot else list(UNFITTED_POOLING)
    seeds = {"test": (TEST_SEED_9_1, TEST_SHAPES_SEED_9_1, METAMER_SEED_9_1, METAMER_SHAPES_SEED_9_1),
             "pilot": (SMOKE_SEEDS_9_1["pilot"], SMOKE_SEEDS_9_1["pilot_shapes"], SMOKE_SEEDS_9_1["pilot_metamers"],
                       SMOKE_SEEDS_9_1["pilot_metamer_shapes"]),
             "smoke": (SMOKE_SEEDS_9_1["smoke_test"], SMOKE_SEEDS_9_1["smoke_test_shapes"],
                       SMOKE_SEEDS_9_1["smoke_metamers"], SMOKE_SEEDS_9_1["smoke_metamer_shapes"])}[mode]
    constants = json.loads((ROOT / TRAINING_RUN / "training" / "constants.json").read_text())
    settings = {
        "stage": "9.1", "version": 1, "mode": mode, "smoke": mode == "smoke",
        "question": "Does combining the camera and the sonar beat either sensor alone, and does the gain come from "
                    "scene-specific evidence rather than pooled priors?",
        "acoustic_environment": environment_description(CONFIG),
        "test_seed": seeds[0], "compositions_shapes_seed": seeds[1], "metamer_seed": seeds[2],
        "metamer_shapes_seed": seeds[3],
        "test_scenes": {"test": test_scenes, "pilot": PILOT_SCENES, "smoke": SMOKE_SCENES}[mode],
        "metamer_pairs": METAMER_PAIRS[mode],
        "scenes": "as Stage 8.5: experiments/stage_7_7c.py scene_arrays (optical) and src/underwater_sonar_imagination.py "
                  "acoustic_scene (the same latents); eight families x 2 shapes x 12 frames",
        "conditions": {"optical": list(OPTICAL), "acoustic": list(ACOUSTIC), "nominal_pair": list(NOMINAL)},
        "pose": {"name": "south"},
        "training_run": TRAINING_RUN,
        "systems": {
            "fusion": "FusionNet (three seeds, frozen training run), public inputs only; encodings: "
                      + ", ".join(FUSION_ENCODINGS),
            "mismatches": {"partner_sonar": "the camera of the sequence, the sonar of the same scene's other shape (same "
                                            "trajectory and draws)",
                           "partner_camera": "the sonar of the sequence, the camera of the same scene's other shape",
                           "cross_sonar": "the camera of the sequence, the sonar of the same family and shape slot in "
                                          "the next test scene ((i + 1) mod N)",
                           "cross_camera": "the sonar of the sequence, the camera of the same slot in the next scene"},
            "frozen": "the Stage 7.7E optical and Stage 8.4 acoustic arbiters (Stage 8.5 replicas; the acoustic one with "
                      "placeholder privileged inputs, on which its arbiter does not depend: unit-tested) and the bare "
                      "broad networks (v2_broad, Stage 7.7C; broad_network, Stage 8.4)",
            "late_rules": {"product": "logits added", "prior_corrected_product": "logits added minus logit(prior_box)",
                           "pooled": "sigmoid(w_o logit p_o + w_a logit p_a + c); weights from the power pilot",
                           "gated_public": "the optical arbiter where the camera sees now (validity), else the acoustic "
                                           "arbiter where the frozen Stage 8.3 reader has evidence now, else pooled"},
            "privileged": {"gated_cells": "as gated_public with the true acoustic evidence (EVALUATOR-ONLY cells)",
                           "oracle_select": "per pixel the better arbiter (truth)"},
            "instances": "three per system (FusionNet seeds; arbiter pairs), averaged per pixel's squared error"},
        "prior_box": constants["prior_box"], "pooling_weights": weights,
        "privileged": list(PRIVILEGED),
        "frozen_inputs_sha256": frozen_inputs(),
        "protected_manifest_sha256": None if mode == "smoke" else sha(MANIFEST),
        "power_pilot": pilot,
        "training_protocol_sha256": sha(TRAINING_PROTOCOL_FILE),
        "regions": {**{name: dict(spec) for name, spec in REGIONS.items()},
                    "definition": "evaluator-only, the Stage 8.5 bins inside the dilated object box (dilation "
                                  f"{DILATION}): camera temporal category on its validity mask, sonar temporal category "
                                  "on the true acoustic evidence, pixel class, range band",
                    "last_frame": LAST_FRAME},
        "metamers": {"kinds": list(METAMER_KINDS), "pairs_per_kind": "metamer_pairs (top level; set by the mode)",
                     "rules": "src/underwater_fusion_kit.py metamer_pair (pre-registered edits on latent geometry)",
                     "draws": "draw_scene(metamer_seed, i, CARDINAL_VELOCITIES, fraction): fraction 0.40 for camera and "
                              "double, the test rotation (0.10, 0.25, 0.40 by i mod 3) for sonar",
                     "base_shapes": "even i: the familiar square and triangle on the 20 px canvas (alternating); odd i: "
                                    "held-out grammar shapes of metamer_shapes_seed (never a library or validation shape)",
                     "max_candidates": MAX_METAMER_CANDIDATES,
                     "acceptance": {"K1": "every pair bit-identical in its target sensor(s) in all three conditions",
                                    "K2": f"the other sensor differs at the nominal condition for >= {K2_MIN_SHARE:.0%} "
                                          "of camera and sonar pairs",
                                    "K3": "FusionNet outputs bit-identical on both members wherever its inputs cannot "
                                          "see the edit (camera only for camera pairs, sonar only for sonar pairs, both "
                                          "for double pairs)"}},
        "metrics": {"brier": "PRIMARY: plain Brier, ratio of sums over families, shapes, frames and scenes; instances "
                             "averaged", "interval": "scene bootstrap, 2,000 replicates, 95% percentile (metamers: pair "
                                                     "bootstrap)",
                    "ece": f"{ECE_BINS} equal-width bins, at the nominal pair, for {', '.join(ECE_SYSTEMS)} in "
                           f"{', '.join(ECE_REGIONS)}"},
        "bootstrap": {"replicates": 2000, "seed": BOOTSTRAP_SEED_9_1},
        "contrasts": CONTRASTS, "verdict_rules": VERDICT_RULES, "wording_rule": WORDING_RULE, "pilot_rule": PILOT_RULE,
        "evaluation_device": "mps (networks; required for pilot and test runs and their verifies)",
        "replay": {"scenes": REPLAY_SCENES, "relative_tolerance": 1e-6},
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

def evaluation_context(settings, pool, device):
    optical_calibration = json.loads((ROOT / STAGE_7_7C_RUN / "calibration.json").read_text())
    arbiter_calibration = json.loads((ROOT / STAGE_7_7E_RUN / "calibration.json").read_text())
    if arbiter_calibration["sources"] != optical_calibration:
        raise AssertionError("the Stage 7.7E sources calibration differs from Stage 7.7C's")
    training = json.loads((ROOT / STAGE_8_4_RUN / "training" / "training_protocol_used.json").read_text())
    reader, alpha = reader_and_alpha()
    acoustic_calibration = json.loads((ROOT / STAGE_8_4_RUN / "training" / "calibration.json").read_text())
    if alpha != acoustic_calibration["alpha"]:
        raise AssertionError("the memory alpha differs from Stage 8.4's calibration")
    olibs = optical_libraries()
    library, validation_set = experience()
    if not np.array_equal(olibs["library"].masks, library):
        raise AssertionError("the optical library differs from the Stage 7.7C record")
    shapes_settings = {"compositions_shapes_seed": settings["compositions_shapes_seed"],
                       "test_scenes": settings["test_scenes"]}
    return {"optical_models": load_optical_networks(device), "optical_libs": olibs, "references": ReferenceCache(),
            "optical_calibration": optical_calibration, "arbiter_calibration": arbiter_calibration,
            "familiar": [load_network(ROOT / path, device)[0] for path, _ in stage_8_2_networks().values()],
            "broad": [load_network(p, device)[0] for p in broad_paths(STAGE_8_4_RUN, training)],
            "fusion": [load_fusion(p, device)[0] for p in fusion_paths()],
            "reader": reader, "alpha": alpha, "acoustic_calibration": acoustic_calibration,
            "acoustic_libs": acoustic_libraries(library), "held_out": optical_compositions(shapes_settings),
            "experience": (library, validation_set), "pool": pool, "device": device,
            "polygons": frozen_polygon_family(), "coverage": coverage_map(POSE, CONFIG),
            "bands": range_bands(POSE, RANGE_EDGES_M)}


# ----------------------------------------------------------------------------- one scene

def placeholder_privileged(steps=12):
    """Placeholder privileged inputs for acoustic_condition_predictions: its arbiter and broad outputs do not read them
    (unit-tested)."""
    zeros, false = np.zeros((steps, 64, 64)), np.zeros((steps, 64, 64), dtype=bool)
    return (zeros, false, false, zeros, zeros), zeros


def binned(instances, truth, bins):
    """Instance-averaged squared error summed per bin [BINS] (Stage 8.5 binned_error, in float64)."""
    flat = bins.ravel()
    return np.mean([np.bincount(flat, weights=((np.asarray(x, dtype=np.float64) - truth) ** 2).ravel(), minlength=BINS)
                    for x in instances], axis=0)


def scene_inputs(settings, scene, context):
    """Optical keep record (Stage 7.7C), the arbiters' inputs and the rendered sonar of one scene."""
    opt_settings = {k: settings[k] for k in ("test_seed", "compositions_shapes_seed", "test_scenes")}
    keep = {}
    _, _, _, optical_digest = optical_scene_evaluation(
        opt_settings, scene, context["optical_models"], context["references"], context["polygons"], context["held_out"],
        context["optical_libs"], context["optical_calibration"], context["device"], keep)
    families, templates, latents = acoustic_scene(settings["test_seed"], scene, context["polygons"], context["held_out"],
                                                  CONFIG)
    sequences = [(f, s, latent) for f in FAMILIES for s, (_, latent) in enumerate(latents[f])]
    rendered = context["pool"].map(render_test_sequence, [(latent, {"south": POSE}, {"south": list(ACOUSTIC)}, CONFIG)
                                                          for *_, latent in sequences])
    digest = hashlib.sha256(optical_digest.encode())
    for (*_, latent), r in zip(sequences, rendered):
        digest.update(r["sha256"].encode())
        digest.update(np.ascontiguousarray(latent.occupancy).tobytes())
    features = np.stack([[r["features"][("south", c)] for c in ACOUSTIC] for r in rendered])
    return keep, families, sequences, rendered, features, digest.hexdigest()


def cross_inputs(settings, scene, context):
    """The given scene's camera (nominal optical condition) and sonar features (nominal acoustic condition) per sequence,
    in the order (family, shape slot): the cross-scene mismatch inputs of the scene before it."""
    opt_settings = {k: settings[k] for k in ("test_seed", "compositions_shapes_seed", "test_scenes")}
    keys, _, _, frames, masks, _, _, _, _ = optical_scene_arrays(opt_settings, scene, context["polygons"],
                                                                 context["held_out"])
    _, _, latents = acoustic_scene(settings["test_seed"], scene, context["polygons"], context["held_out"], CONFIG)
    sequences = [latent for f in FAMILIES for _, latent in latents[f]]
    rendered = context["pool"].map(render_test_sequence, [(latent, {"south": POSE}, {"south": [NOMINAL[1]]}, CONFIG)
                                                          for latent in sequences])
    o = OPTICAL.index(NOMINAL[0])
    camera = [(frames[keys.index((f, s, o))], masks[keys.index((f, s, o))]) for f in range(len(FAMILIES)) for s in (0, 1)]
    return camera, [r["features"][("south", NOMINAL[1])] for r in rendered]


def fusion_predictions(context, packed, validity):
    """[INSTANCES, N, T, 64, 64] float32 FusionNet probabilities, one batch per call (fixed order)."""
    return np.stack([predict_fusion(m, packed, validity, context["device"], batch=len(packed))
                     for m in context["fusion"]])


def partner_index(sequences):
    """Each sequence's partner: the same family's other shape slot (sequences are ordered family, slot). Raises unless
    every pair shares the family, the trajectory and the noise streams, and differs in shape."""
    partner = [i ^ 1 for i in range(len(sequences))]
    for i, j in enumerate(partner):
        (fa, sa, la), (fb, sb, lb) = sequences[i], sequences[j]
        if (fa != fb or sa == sb or la.noise_seed != lb.noise_seed
                or [(st.row, st.col) for st in la.states] != [(st.row, st.col) for st in lb.states]
                or np.array_equal(la.occupancy, lb.occupancy)):
            raise AssertionError("partner sequences must share family, trajectory and draws, and differ in shape")
    return partner


def scene_data(settings, scene, context):
    """Everything one scene's systems and scoring read.

    The public parts are the packets' frames and features, the frozen systems' outputs and the cross-scene inputs. The
    evaluator-only parts are the latents in `sequences` and the true acoustic regions in `rendered`; only the scoring
    and `privileged_outputs` read them.
    """
    keep, families, sequences, rendered, features, digest = scene_inputs(settings, scene, context)
    device, coverage = context["device"], context["coverage"]
    perception = intensity_probability(keep["frames"], keep["masks"],
                                       context["optical_calibration"]["memory"]["intensity_weights"])
    combos = optical_combinations(keep, perception, context["arbiter_calibration"], context["optical_libs"], PAIRS)[0]
    cross_camera, cross_features = cross_inputs(settings, (scene + 1) % settings["test_scenes"], context)
    keys = keep["keys"]
    key = [[keys.index((FAMILIES.index(f), s, c)) for c in range(len(OPTICAL))] for f, s, _ in sequences]
    return {"keep": keep, "families": families, "sequences": sequences, "rendered": rendered, "features": features,
            "digest": digest, "combos": combos, "key": key, "partner": partner_index(sequences),
            "familiar_out": [network_outputs(m, features, coverage, device) for m in context["familiar"]],
            "broad_out": [network_outputs(m, features, coverage, device) for m in context["broad"]],
            "cross_camera": cross_camera, "cross_features": cross_features}


def fusion_groups(data, context):
    """{cell: (packed [S, T, 64, 64, 7], validity [S, T, 64, 64])} of every FusionNet cell, from public inputs only, in a
    fixed order."""
    keep, features, key, partner = data["keep"], data["features"], data["key"], data["partner"]
    coverage, n_seq = context["coverage"], len(key)
    o_nom, a_nom = OPTICAL.index(NOMINAL[0]), ACOUSTIC.index(NOMINAL[1])
    camera = [[(keep["frames"][key[i][c]], keep["masks"][key[i][c]]) for c in range(len(OPTICAL))] for i in range(n_seq)]

    def pack(cams, feats, encoding):
        c, s = presence(encoding)
        out = [pack_inputs(fr, ma, fe, coverage, c, s) for (fr, ma), fe in zip(cams, feats)]
        return np.stack([p for p, _ in out]), np.stack([v for _, v in out])

    groups = {}
    for o in range(len(OPTICAL)):
        for a in range(len(ACOUSTIC)):
            groups[("fusion", OPTICAL[o], ACOUSTIC[a])] = pack([camera[i][o] for i in range(n_seq)],
                                                               [features[i, a] for i in range(n_seq)], "both")
    for o in range(len(OPTICAL)):
        groups[("fusion_camera_only", OPTICAL[o], "-")] = pack([camera[i][o] for i in range(n_seq)],
                                                               [features[i, a_nom] for i in range(n_seq)], "camera_only")
    for a in range(len(ACOUSTIC)):
        groups[("fusion_sonar_only", "-", ACOUSTIC[a])] = pack([camera[i][o_nom] for i in range(n_seq)],
                                                               [features[i, a] for i in range(n_seq)], "sonar_only")
    nominal_camera = [camera[i][o_nom] for i in range(n_seq)]
    nominal_features = [features[i, a_nom] for i in range(n_seq)]
    groups[("fusion_partner_sonar", *NOMINAL)] = pack(nominal_camera, [features[partner[i], a_nom] for i in range(n_seq)],
                                                      "both")
    groups[("fusion_partner_camera", *NOMINAL)] = pack([camera[partner[i]][o_nom] for i in range(n_seq)],
                                                       nominal_features, "both")
    groups[("fusion_cross_sonar", *NOMINAL)] = pack(nominal_camera, data["cross_features"], "both")
    groups[("fusion_cross_camera", *NOMINAL)] = pack(data["cross_camera"], nominal_features, "both")
    for name in FUSION_ENCODINGS[3:]:
        groups[(f"fusion_{name}", *NOMINAL)] = pack(nominal_camera, nominal_features, name)
    return groups


def fusion_outputs(data, context):
    """{cell: [INSTANCES, S, T, 64, 64]} FusionNet probabilities, one batch per cell, in fusion_groups' fixed order."""
    return {cell: fusion_predictions(context, *inputs) for cell, inputs in fusion_groups(data, context).items()}


def public_outputs(n, data, fusion_out, context, settings):
    """Every non-PRIVILEGED cell of sequence n: {cell: [INSTANCES, T, 64, 64]}.

    Reads public inputs only: the packets' frames and features, the frozen systems' outputs and the reader. Never the
    latent, and never the true acoustic regions.
    """
    keep, key, features = data["keep"], data["key"], data["features"]
    outputs = {cell: probabilities[:, n] for cell, probabilities in fusion_out.items()}
    for o, condition in enumerate(OPTICAL):
        outputs[("optical_arbiter", condition, "-")] = data["combos"]["arbiter"][key[n][o]]
        outputs[("optical_broad", condition, "-")] = np.stack(
            [keep["predictions"][f"v2_broad_s{seed}"][key[n][o]] for seed in NETWORK_SEEDS_7_7C])
    perfect, oracle = placeholder_privileged(features.shape[2])
    evidence = {}
    for a, condition in enumerate(ACOUSTIC):
        preds, diag = acoustic_condition_predictions(
            features[n, a], [x[n, a] for x in data["familiar_out"]], [x[n, a] for x in data["broad_out"]],
            context["reader"], context["alpha"], context["acoustic_libs"], context["acoustic_calibration"],
            context["coverage"], POSE, perfect, oracle, FALLBACK, MIN_COUNT)
        outputs[("acoustic_arbiter", "-", condition)] = np.stack([preds[f"arbiter_{j + 1}"] for j in range(INSTANCES)])
        outputs[("acoustic_broad", "-", condition)] = np.stack(
            [preds[f"broad_network_{j + 1}"] for j in range(INSTANCES)])
        evidence[condition] = diag["evidence"]
    weights = settings["pooling_weights"]
    for oc in OPTICAL:
        for ac in ACOUSTIC:
            outputs[("pooled", oc, ac)] = pooled(outputs[("optical_arbiter", oc, "-")],
                                                 outputs[("acoustic_arbiter", "-", ac)], weights)
    p_o, p_a = outputs[("optical_arbiter", NOMINAL[0], "-")], outputs[("acoustic_arbiter", "-", NOMINAL[1])]
    validity = keep["masks"][key[n][OPTICAL.index(NOMINAL[0])]]
    outputs[("product", *NOMINAL)] = product_rule(p_o, p_a)
    outputs[("prior_corrected_product", *NOMINAL)] = prior_corrected_product(p_o, p_a, settings["prior_box"])
    outputs[("gated_public", *NOMINAL)] = gated(p_o, p_a, validity[None], evidence[NOMINAL[1]][None],
                                                outputs[("pooled", *NOMINAL)])
    return outputs


def privileged_outputs(outputs, validity, truth, true_evidence):
    """The PRIVILEGED cells, the only ones that read the truth: gating on the true acoustic evidence, and oracle
    selection."""
    p_o, p_a = outputs[("optical_arbiter", NOMINAL[0], "-")], outputs[("acoustic_arbiter", "-", NOMINAL[1])]
    return {("gated_cells", *NOMINAL): gated(p_o, p_a, validity[None], true_evidence[None], outputs[("pooled", *NOMINAL)]),
            ("oracle_select", *NOMINAL): oracle_select(p_o, p_a, truth[None])}


def scene_evaluation(settings, scene, context, keep_examples=False, collect_pooling=False):
    data = scene_data(settings, scene, context)
    fusion_out = fusion_outputs(data, context)
    keep, key, sequences, families = data["keep"], data["key"], data["sequences"], data["families"]
    o_nom, a_nom = OPTICAL.index(NOMINAL[0]), ACOUSTIC.index(NOMINAL[1])
    counts = np.zeros((len(FAMILIES), 2, BINS))
    counts_last = np.zeros((len(FAMILIES), 2, BINS))
    sse = np.zeros((len(FAMILIES), 2, len(CELLS), BINS))
    sse_last = np.zeros((len(FAMILIES), 2, len(LAST_CELLS), BINS))
    calibration = np.zeros((len(FAMILIES), 2, len(ECE_SYSTEMS), len(ECE_REGIONS), ECE_BINS, 3))
    region_lists = regions_with_classes()
    pooling_data = []
    examples = {}
    for n, (family, s, latent) in enumerate(sequences):
        f = FAMILIES.index(family)
        truth = np.asarray(latent.occupancy, dtype=bool)
        if not np.array_equal(keep["truths"][key[n][0]], truth):
            raise AssertionError("the optical and acoustic scene code disagree on a latent")
        positions = np.array([[st.row, st.col] for st in latent.states])
        codes = data["rendered"][n]["regions"]["south"]
        true_evidence = (codes == OBSERVED) | (codes == LIT)
        cam_t = temporal(keep["categories"][(f, s)])
        son_t = temporal(pixel_categories(positions, families[family][1], true_evidence, DILATION))
        bins = bin_index(cam_t, son_t, truth, context["bands"][None])
        counts[f, s] = np.bincount(bins.ravel(), minlength=BINS)
        counts_last[f, s] = np.bincount(bins[LAST_FRAME].ravel(), minlength=BINS)
        outputs = public_outputs(n, data, fusion_out, context, settings)
        outputs.update(privileged_outputs(outputs, keep["masks"][key[n][o_nom]], truth, true_evidence))
        for cell in CELLS:
            sse[f, s, CELL_INDEX[cell]] = binned(outputs[cell], truth, bins)
        for cell in LAST_CELLS:
            sse_last[f, s, LAST_INDEX[cell]] = binned(outputs[cell][:, LAST_FRAME:LAST_FRAME + 1],
                                                      truth[LAST_FRAME:LAST_FRAME + 1], bins[LAST_FRAME:LAST_FRAME + 1])
        masks_by_region = {r: np.isin(bins, region_lists[r]) for r in ECE_REGIONS}
        for g, system in enumerate(ECE_SYSTEMS):
            values = outputs[nominal_cell(system)]
            for r, region in enumerate(ECE_REGIONS):
                calibration[f, s, g, r] = sum(calibration_sums(x, truth, masks_by_region[region]) for x in values)
        if collect_pooling:
            pooling_data.extend(pooling_rows(outputs, truth, masks_by_region["box"]))
        if keep_examples and s == 0:
            t = LAST_FRAME
            examples.update({f"{family}_camera": keep["frames"][key[n][o_nom]][t],
                             f"{family}_sonar": data["features"][n, a_nom][t][..., 1], f"{family}_truth": truth[t],
                             f"{family}_fusion": outputs[("fusion", *NOMINAL)][0][t],
                             f"{family}_camera_only": outputs[("fusion_camera_only", NOMINAL[0], "-")][0][t],
                             f"{family}_sonar_only": outputs[("fusion_sonar_only", "-", NOMINAL[1])][0][t],
                             f"{family}_partner_sonar": outputs[("fusion_partner_sonar", *NOMINAL)][0][t],
                             f"{family}_optical_arbiter": outputs[("optical_arbiter", NOMINAL[0], "-")][0][t],
                             f"{family}_acoustic_arbiter": outputs[("acoustic_arbiter", "-", NOMINAL[1])][0][t]})
    arrays = {"counts": counts, "counts_last": counts_last, "sse": sse, "sse_last": sse_last, "calibration": calibration}
    return arrays, data["digest"], examples, (np.concatenate(pooling_data) if collect_pooling else None)


# ----------------------------------------------------------------------------- metamers

def metamer_bases(settings, context, count):
    """Base templates on the 20 px canvas: even i the familiar square / triangle, odd i a held-out grammar shape."""
    library, validation_set = context["experience"]
    familiar = familiar_canvas_shapes([shape_mask("square", 15), shape_mask("triangle", 15)])
    exclude = {s.tobytes() for s in library} | {s.tobytes() for s in validation_set}
    held_out = grammar_shapes(settings["metamer_shapes_seed"], count, exclude=exclude)[0]
    return [familiar[(i // 2) % 2] if i % 2 == 0 else held_out[i // 2] for i in range(2 * count)]


def metamer_candidate(task):
    """Picklable worker: task = (kind, seed, index, template). Returns (index, pair or None, reason)."""
    kind, seed, index, template = task
    fraction = METAMER_FRACTIONS[kind]
    if fraction is None:
        fraction = TEST_OCCLUSION_FRACTIONS[index % len(TEST_OCCLUSION_FRACTIONS)]
    draw = draw_scene(seed, index, CARDINAL_VELOCITIES, fraction)
    pair, reason = metamer_pair(kind, draw, template, index, POSE, CONFIG, label=f"metamer_{kind}")
    if pair is not None:
        check_tall_objects(pair[0], CONFIG)
        check_tall_objects(pair[1], CONFIG)
    return index, pair, reason


def metamer_set(settings, context):
    """{kind: [(index, latent A, latent B, edit)]} with settings['metamer_pairs'] pairs per kind, and search statistics.
    Candidates are examined in index order; `tried` and the rejections stop at the candidate that fills the quota."""
    wanted = settings["metamer_pairs"]
    bases = metamer_bases(settings, context, MAX_METAMER_CANDIDATES // 2 + 1)
    out, stats = {}, {}
    for kind in METAMER_KINDS:
        accepted, reasons, tried = [], {}, 0
        for start in range(0, MAX_METAMER_CANDIDATES, 64):
            tasks = [(kind, settings["metamer_seed"], i, bases[i])
                     for i in range(start, min(start + 64, MAX_METAMER_CANDIDATES))]
            for index, pair, reason in context["pool"].map(metamer_candidate, tasks):
                if len(accepted) >= wanted:
                    break
                tried += 1
                if pair is None:
                    reasons[reason] = reasons.get(reason, 0) + 1
                else:
                    accepted.append((index, *pair))
            if len(accepted) >= wanted:
                break
        out[kind] = accepted
        stats[kind] = {"accepted": len(accepted), "tried": tried, "rejections": reasons}
    return out, stats


def render_member(latent):
    """Both sensors' public packets of one metamer member in every condition, and the sonar features."""
    camera = {c: render_sensor_v2(latent, config) for c, config in OPTICAL_CONDITIONS.items()}
    packets, _ = render_sonar(latent, POSE, CONFIG, {c: ACOUSTIC_CONDITIONS[c] for c in ACOUSTIC}, with_truth=False)
    return {"camera": camera, "sonar": {c: packets[c] for c in ACOUSTIC},
            "features": {c: sonar_features(packets[c].images, POSE, CONFIG) for c in ACOUSTIC}}


def metamer_task(task):
    latent_a, latent_b = task
    return render_member(latent_a), render_member(latent_b)


def packets_equal(p, q):
    """Every public field of two packets (SensorPacket or SonarPacket), bit for bit (arrays also by dtype)."""
    if type(p) is not type(q):
        return False
    for field in dataclasses.fields(p):
        a, b = getattr(p, field.name), getattr(q, field.name)
        if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
            if np.asarray(a).dtype != np.asarray(b).dtype or not np.array_equal(a, b):
                return False
        elif a != b:
            return False
    return True


def sensor_identical(a, b, sensor, conditions):
    """True when two rendered members' packets of one sensor agree in every public field in every condition."""
    return all(packets_equal(a[sensor][c], b[sensor][c]) for c in conditions)


def metamer_evaluation(settings, context):
    """Kit acceptance K1-K3 and FusionNet's pair-level squared error on the difference pixels at the nominal pair."""
    pairs, stats = metamer_set(settings, context)
    wanted = settings["metamer_pairs"]
    sse = np.full((len(METAMER_KINDS), wanted, 2, len(METAMER_SYSTEMS)), np.nan)
    count = np.zeros((len(METAMER_KINDS), wanted, 2))
    checks = {}
    digest = hashlib.sha256()
    examples = {}
    for k, kind in enumerate(METAMER_KINDS):
        members = context["pool"].map(metamer_task, [(a, b) for _, a, b, _ in pairs[kind]])
        k1, k2, k3 = [], [], []
        for p, ((index, a, b, edit), (render_a, render_b)) in enumerate(zip(pairs[kind], members)):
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
            diff = difference_pixels(a, b)
            blind = {"camera": "camera_only", "sonar": "sonar_only", "double": "both"}[kind]
            outputs = {}
            for encoding in ("both", "camera_only", "sonar_only"):
                c, s = presence(encoding)
                packed, validity = zip(*[pack_inputs(m["camera"][NOMINAL[0]].frames, m["camera"][NOMINAL[0]].masks,
                                                     m["features"][NOMINAL[1]], context["coverage"], c, s)
                                         for m in (render_a, render_b)])
                outputs[encoding] = fusion_predictions(context, np.stack(packed), np.stack(validity))
            k3.append(bool(np.array_equal(outputs[blind][:, 0], outputs[blind][:, 1])))
            for m, latent in enumerate((a, b)):
                truth = np.asarray(latent.occupancy, dtype=np.float64)
                count[k, p, m] = diff.sum()
                for g, system in enumerate(METAMER_SYSTEMS):
                    encoding = {"fusion": "both", "fusion_camera_only": "camera_only",
                                "fusion_sonar_only": "sonar_only"}[system]
                    sse[k, p, m, g] = np.mean([((np.asarray(x, dtype=np.float64) - truth) ** 2)[diff].sum()
                                               for x in outputs[encoding][:, m]])
            if p == 0:
                t = int(np.argmax(diff.sum((1, 2))))
                examples.update({f"{kind}_a_truth": a.occupancy[t], f"{kind}_b_truth": b.occupancy[t],
                                 f"{kind}_a_camera": render_a["camera"][NOMINAL[0]].frames[t],
                                 f"{kind}_b_camera": render_b["camera"][NOMINAL[0]].frames[t],
                                 f"{kind}_a_sonar": render_a["features"][NOMINAL[1]][t][..., 1],
                                 f"{kind}_b_sonar": render_b["features"][NOMINAL[1]][t][..., 1],
                                 f"{kind}_a_fusion": outputs["both"][0, 0][t], f"{kind}_b_fusion": outputs["both"][0, 1][t],
                                 f"{kind}_a_blind": outputs[blind][0, 0][t], f"{kind}_b_blind": outputs[blind][0, 1][t],
                                 f"{kind}_frame": np.array(t)})
        checks[kind] = {**stats[kind], "K1_all_identical": bool(all(k1)) and len(k1) == wanted,
                        "K1_identical_share": float(np.mean(k1)) if k1 else None,
                        "K2_other_sensor_differs_share": float(np.mean(k2)) if k2 else None,
                        "K3_blind_outputs_identical": bool(all(k3)) and len(k3) == wanted,
                        "edit_pixels_mean": float(np.mean([e.sum() for *_, e in pairs[kind]])) if pairs[kind] else None}
    k2_ok = all(checks[kind]["K2_other_sensor_differs_share"] is not None
                and checks[kind]["K2_other_sensor_differs_share"] >= K2_MIN_SHARE for kind in ("camera", "sonar"))
    checks["accepted"] = bool(all(checks[kind]["K1_all_identical"] and checks[kind]["K3_blind_outputs_identical"]
                                  for kind in METAMER_KINDS) and k2_ok)
    return {"metamer_sse": sse, "metamer_count": count}, checks, digest.hexdigest(), examples


# ----------------------------------------------------------------------------- the whole evaluation

def evaluate(settings, context, log_path=None, scenes=None, keep_examples=True):
    count = settings["test_scenes"] if scenes is None else scenes
    parts, digests, examples, pooling, pooling_rows = [], [], {}, [], []
    started = time.time()
    for scene in range(count):
        arrays, digest, ex, data = scene_evaluation(settings, scene, context, keep_examples and scene == 0,
                                                    collect_pooling=settings["mode"] == "pilot")
        parts.append(arrays)
        digests.append(digest)
        examples.update(ex)
        pooling_rows.append(0 if data is None else len(data))
        if data is not None:
            pooling.append(data)
        if scene % 4 == 0 or scene == count - 1:
            log(f"evaluated scene {scene + 1}/{count} ({time.time() - started:.0f} s)", log_path)
    scene_seconds = time.time() - started
    raw = {key: np.stack([p[key] for p in parts]) for key in parts[0]}
    raw["pooling_rows"] = np.array(pooling_rows, dtype=np.int64)
    metamer_raw, checks, metamer_digest, metamer_examples = metamer_evaluation(settings, context)
    log(f"metamers: accepted={checks['accepted']} "
        + "; ".join(f"{k} {checks[k]['accepted']}/{checks[k]['tried']}" for k in METAMER_KINDS), log_path)
    raw.update(metamer_raw)
    raw.update(families=np.array(FAMILIES), cells=np.array(["|".join(c) for c in CELLS]),
               last_cells=np.array(["|".join(c) for c in LAST_CELLS]))
    examples.update({f"metamer_{k}": v for k, v in metamer_examples.items()})
    return (raw, digests, metamer_digest, checks, examples, scene_seconds, time.time() - started,
            np.concatenate(pooling) if pooling else None)


# ----------------------------------------------------------------------------- statistics

def term_arrays(raw, term, regions):
    """Per scene (squared-error sum, pixel count) of one term: [N], [N]."""
    bins = regions[term["region"]]
    cell = (term["system"], term["optical"], term["acoustic"])
    if term["frame"] == "last":
        sse, counts = raw["sse_last"][:, :, :, LAST_INDEX[cell]], raw["counts_last"]
    else:
        sse, counts = raw["sse"][:, :, :, CELL_INDEX[cell]], raw["counts"]
    if term.get("family") is not None:
        f = FAMILIES.index(term["family"])
        sse, counts = sse[:, f:f + 1], counts[:, f:f + 1]
    return sse[..., bins].sum((1, 2, 3)), counts[..., bins].sum((1, 2, 3))


def combination(raw, spec, regions, picks=None):
    total = 0.
    for term, coefficient in zip(spec["terms"], spec["coefficients"]):
        sse, n = term_arrays(raw, term, regions)
        if picks is None:
            value = sse.sum() / n.sum() if n.sum() > 0 else np.nan
        else:
            num, den = sse[picks].sum(1), n[picks].sum(1)
            value = np.where(den > 0, num / np.where(den > 0, den, 1.), np.nan)
        total = total + coefficient * value
    return total


def contrast_result(raw, settings, spec, regions):
    boot = settings["bootstrap"]
    scenes = raw["counts"].shape[0]
    picks = np.random.default_rng(boot["seed"]).integers(scenes, size=(boot["replicates"], scenes))
    estimate = combination(raw, spec, regions)
    replicates = combination(raw, spec, regions, picks)
    finite = np.isfinite(replicates)
    low, high = ((float(np.quantile(replicates[finite], .025)), float(np.quantile(replicates[finite], .975)))
                 if finite.any() and np.isfinite(estimate) else (None, None))
    terms = [combination(raw, {"terms": [t], "coefficients": [1.]}, regions) for t in spec["terms"]]
    with_pixels = min(int((term_arrays(raw, t, regions)[1] > 0).sum()) for t in spec["terms"])
    return {**spec, "estimate": None if not np.isfinite(estimate) else float(estimate), "low": low, "high": high,
            "term_values": [None if not np.isfinite(v) else float(v) for v in terms],
            "scenes_with_pixels": with_pixels, "scenes": int(scenes), "bootstrap_replicates_defined": float(finite.mean())}


def verdicts(contrasts):
    by_id = {c["id"]: c for c in contrasts}
    out = {}
    for key, rule in VERDICT_RULES.items():
        c = by_id[key]
        if c["low"] is None or (c["scenes_with_pixels"] < MIN_SCENES_WITH_PIXELS
                                or c["bootstrap_replicates_defined"] < MIN_DEFINED_REPLICATES):
            out[key] = "undefined"
        else:
            out[key] = rule["negative"] if c["high"] < 0 else rule["positive"] if c["low"] > 0 else "inconclusive"
    return out


def calibration_summary(raw, settings):
    """ECE per system and region at the nominal pair, with a scene-bootstrap 95% interval."""
    sums = raw["calibration"].sum((1, 2))                 # [N, systems, regions, bins, 3]
    boot = settings["bootstrap"]
    picks = np.random.default_rng(boot["seed"]).integers(len(sums), size=(boot["replicates"], len(sums)))
    out = {}
    for g, system in enumerate(ECE_SYSTEMS):
        out[system] = {}
        for r, region in enumerate(ECE_REGIONS):
            estimate = expected_calibration_error(sums[:, g, r].sum(0))
            replicates = np.array([expected_calibration_error(sums[p, g, r].sum(0)) for p in picks])
            finite = np.isfinite(replicates)
            out[system][region] = {"ece": None if not np.isfinite(estimate) else estimate,
                                   "low": float(np.quantile(replicates[finite], .025)) if finite.any() else None,
                                   "high": float(np.quantile(replicates[finite], .975)) if finite.any() else None}
    return out


def metamer_summary(raw, settings, checks):
    """Pair-level Brier on the difference pixels (pair bootstrap): FusionNet with both sensors against the encoding that
    cannot see the edit, overall and by member (original A, edited B)."""
    boot = settings["bootstrap"]
    out = {"acceptance": checks}
    for k, kind in enumerate(METAMER_KINDS):
        sse, count = raw["metamer_sse"][k], raw["metamer_count"][k]        # [P, 2, systems], [P, 2]
        pairs = int(np.isfinite(sse[:, 0, 0]).sum())
        if pairs == 0:
            out[kind] = {"pairs": 0}
            continue
        sse, count = sse[:pairs], count[:pairs]
        blind = {"camera": "fusion_camera_only", "sonar": "fusion_sonar_only", "double": "fusion"}[kind]
        g_fusion, g_blind = METAMER_SYSTEMS.index("fusion"), METAMER_SYSTEMS.index(blind)
        picks = np.random.default_rng(boot["seed"]).integers(pairs, size=(boot["replicates"], pairs))
        entry = {"pairs": pairs, "difference_pixels_mean": float(count.mean())}
        for label, members in (("pair", [0, 1]), ("original", [0]), ("edited", [1])):
            for g, system in enumerate(METAMER_SYSTEMS):
                entry[f"{system}_{label}"] = float(sse[:, members, g].sum() / count[:, members].sum())
            if kind != "double":
                num = sse[:, members, g_fusion].sum(1) - sse[:, members, g_blind].sum(1)
                den = count[:, members].sum(1)
                estimate = float(num.sum() / den.sum())
                replicates = num[picks].sum(1) / den[picks].sum(1)
                entry[f"fusion_minus_blind_{label}"] = {"estimate": estimate,
                                                        "low": float(np.quantile(replicates, .025)),
                                                        "high": float(np.quantile(replicates, .975))}
        out[kind] = entry
    return out


def summarize(raw, settings, checks):
    regions = regions_with_classes()
    contrasts = [contrast_result(raw, settings, spec, regions) for spec in CONTRASTS]
    tables = {}
    for region in ("box", "camera_not_yet", "new_information", "sensing_vs_camera_memory", "camera_advantage",
                   "prior_only", "both_now", "camera_memory"):
        tables[region] = {"|".join(cell): (lambda v: None if not np.isfinite(v) else float(v))(
            combination(raw, {"terms": [_t(*cell, region)], "coefficients": [1.]}, regions)) for cell in CELLS}
    counts = raw["counts"]
    shares = {}
    for region, bins in regions.items():
        n = counts[..., bins].sum((1, 2, 3))
        shares[region] = {"share_of_all_box_pixels": float(n.sum() / counts[..., regions["box"]].sum()),
                          "scenes_with_pixels": int((n > 0).sum()), "empty_scene_share": float((n == 0).mean())}
    summary = {"contrasts": contrasts, "verdicts": verdicts(contrasts), "brier": tables, "region_shares": shares,
               "calibration": calibration_summary(raw, settings), "metamers": metamer_summary(raw, settings, checks),
               "scenes": int(counts.shape[0])}
    return clean_json(summary)


def meets_precision(detail, pilot_scenes, n):
    """Whether one primary's pilot record meets the precision rule at n test scenes. Only a primary with a defined
    verdict at the pilot qualifies: pixels in at least MIN_SCENES_WITH_PIXELS scenes, and at least
    MIN_DEFINED_REPLICATES of the replicates defined. Otherwise a degenerate half-width (one scene with pixels) would pass
    trivially."""
    return (detail["half_width"] is not None and detail["estimate"] is not None
            and detail["scenes_with_pixels"] >= MIN_SCENES_WITH_PIXELS
            and detail["bootstrap_replicates_defined"] >= MIN_DEFINED_REPLICATES
            and detail["half_width"] * np.sqrt(pilot_scenes / n) <= max(.25 * abs(detail["estimate"]), .002))


def choose_scene_count(details, pilot_scenes, seconds_per_scene):
    """(recommended test scenes, candidates within the time cap) under PILOT_RULE."""
    candidates = PILOT_RULE["candidates"]
    within_cap = [n for n in candidates if n * seconds_per_scene / 60 <= PILOT_RULE["time_cap_minutes"]]
    for n in within_cap:
        if all(meets_precision(v, pilot_scenes, n) for v in details.values()):
            return n, within_cap
    return (within_cap[-1] if within_cap else candidates[0]), within_cap


def pooling_rows(outputs, truth, box):
    """The pilot's fitting rows of one sequence: (p_optical, p_acoustic, truth), one array per arbiter pair. They cover
    every POOLING_SUBSAMPLE-th box pixel at the nominal pair."""
    p_o, p_a = outputs[("optical_arbiter", NOMINAL[0], "-")], outputs[("acoustic_arbiter", "-", NOMINAL[1])]
    pick = np.flatnonzero(np.asarray(box).ravel())[::POOLING_SUBSAMPLE]
    return [np.stack([p_o[j].ravel()[pick], p_a[j].ravel()[pick], truth.ravel()[pick]], 1).astype(np.float64)
            for j in range(INSTANCES)]


def pilot_recommendation(raw, settings, seconds_per_scene, pooling_data):
    regions = regions_with_classes()
    details = {}
    for cid in PILOT_RULE["contrasts"]:
        result = contrast_result(raw, settings, next(c for c in CONTRASTS if c["id"] == cid), regions)
        half = None if result["low"] is None else (result["high"] - result["low"]) / 2
        details[cid] = {"estimate": result["estimate"], "half_width": half,
                        "scenes_with_pixels": result["scenes_with_pixels"], "scenes": result["scenes"],
                        "bootstrap_replicates_defined": result["bootstrap_replicates_defined"]}
    pilot_scenes = raw["counts"].shape[0]
    candidates = PILOT_RULE["candidates"]
    recommendation, within_cap = choose_scene_count(details, pilot_scenes, seconds_per_scene)
    weights = fit_pooling(pooling_data[:, 0], pooling_data[:, 1], pooling_data[:, 2])
    return {"rule": PILOT_RULE, "contrasts": details, "seconds_per_scene": seconds_per_scene,
            "projected_minutes": {str(n): n * seconds_per_scene / 60 for n in candidates},
            "time_cap_exceeded_by_every_candidate": not within_cap, "recommended_test_scenes": recommendation,
            "pooling": {"weights": [float(w) for w in weights], "fit_pixels": int(len(pooling_data)),
                        "fit_data_sha256": hashlib.sha256(np.ascontiguousarray(pooling_data).tobytes()).hexdigest()}}


# ----------------------------------------------------------------------------- figures and report

def make_figures(output, examples, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    families = [f for f in FAMILIES if f"{f}_truth" in examples]
    if families:
        columns = ("camera (low)", "sonar max (standard)", "truth", "FusionNet both", "camera only", "sonar only",
                   "partner sonar", "optical arbiter", "acoustic arbiter")
        keys = ("camera", "sonar", "truth", "fusion", "camera_only", "sonar_only", "partner_sonar", "optical_arbiter",
                "acoustic_arbiter")
        fig, axes = plt.subplots(len(families), len(columns), figsize=(2.1 * len(columns), 2.2 * len(families)),
                                 squeeze=False)
        for r, family in enumerate(families):
            for col, name in enumerate(keys):
                ax = axes[r, col]
                image = examples[f"{family}_{name}"]
                if name == "camera":
                    ax.imshow(np.clip(image, 0, 1), interpolation="nearest")
                else:
                    ax.imshow(image, cmap="gray" if name == "sonar" else "viridis", vmin=0, vmax=1,
                              interpolation="nearest")
                ax.set_xticks([])
                ax.set_yticks([])
                if r == 0:
                    ax.set_title(columns[col], fontsize=8)
            axes[r, 0].set_ylabel(family, fontsize=8)
        fig.suptitle(f"Stage 9.1 examples, test scene 0, frame {LAST_FRAME}, shape 0 of each family (FusionNet seed 1)",
                     fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, .96))
        fig.savefig(output / "examples.png", dpi=110)
        plt.close(fig)
    kinds = [k for k in METAMER_KINDS if f"metamer_{k}_a_truth" in examples]
    if kinds:
        columns = ("A truth", "B truth", "A camera", "B camera", "A sonar", "B sonar", "A fused", "B fused", "A blind",
                   "B blind")
        names = ("a_truth", "b_truth", "a_camera", "b_camera", "a_sonar", "b_sonar", "a_fusion", "b_fusion", "a_blind",
                 "b_blind")
        fig, axes = plt.subplots(len(kinds), len(columns), figsize=(2 * len(columns), 2.2 * len(kinds)), squeeze=False)
        for r, kind in enumerate(kinds):
            for col, name in enumerate(names):
                ax = axes[r, col]
                image = examples[f"metamer_{kind}_{name}"]
                if "camera" in name:
                    ax.imshow(np.clip(image, 0, 1), interpolation="nearest")
                else:
                    ax.imshow(image, cmap="gray" if "sonar" in name else "viridis", vmin=0, vmax=1,
                              interpolation="nearest")
                ax.set_xticks([])
                ax.set_yticks([])
                if r == 0:
                    ax.set_title(columns[col], fontsize=8)
            axes[r, 0].set_ylabel(f"{kind} pair", fontsize=8)
        fig.suptitle("Stage 9.1 metamer pairs (first pair of each kind; blind = the encoding that cannot see the edit)",
                     fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, .94))
        fig.savefig(output / "metamers.png", dpi=110)
        plt.close(fig)
    brier = summary["brier"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, (region, ladder) in zip(axes, (("camera_not_yet", ("fusion_camera_only", "fusion_cross_sonar",
                                                               "fusion_partner_sonar", "fusion")),
                                           ("camera_advantage", ("fusion_sonar_only", "fusion_cross_camera",
                                                                 "fusion_partner_camera", "fusion")))):
        values = [brier[region]["|".join(nominal_cell(s))] for s in ladder]
        ax.bar(range(len(ladder)), [np.nan if v is None else v for v in values], color=["C7", "C1", "C2", "C0"])
        ax.set_xticks(range(len(ladder)))
        ax.set_xticklabels(["removed", "cross-scene", "partner", "matched"], fontsize=8)
        ax.set_ylabel("Brier")
        ax.set_title(f"{region}: {'sonar' if region == 'camera_not_yet' else 'camera'} mismatch ladder", fontsize=9)
    fig.tight_layout()
    fig.savefig(output / "ladder.png", dpi=110)
    plt.close(fig)
    by_id = {c["id"]: c for c in summary["contrasts"]}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, name in zip(axes, ("sonar", "camera")):
        ks = list(REVEAL_COUNTS) + [12]
        other = "camera_only" if name == "sonar" else "sonar_only"
        rows = [by_id[f"R_{name}_last{k}_vs_{other}"] for k in ks]
        est = [np.nan if r["estimate"] is None else r["estimate"] for r in rows]
        err = [[0 if r["low"] is None else r["estimate"] - r["low"] for r in rows],
               [0 if r["high"] is None else r["high"] - r["estimate"] for r in rows]]
        ax.errorbar(ks, est, yerr=err, marker="o", capsize=3)
        ax.axhline(0, color="k", lw=.8)
        ax.set_xlabel(f"{name} {'pings' if name == 'sonar' else 'frames'} revealed (the last k)")
        ax.set_ylabel(f"Brier difference vs {other.replace('_', ' ')}")
        ax.set_title(f"{name} reveal, frame {LAST_FRAME}", fontsize=9)
    fig.tight_layout()
    fig.savefig(output / "reveal.png", dpi=110)
    plt.close(fig)


def fmt_interval(c, digits=4):
    if c["low"] is None:
        return "n/a"
    return f"{c['estimate']:+.{digits}f} [{c['low']:+.{digits}f}, {c['high']:+.{digits}f}]"


def write_report(output, summary, settings, info):
    lines = [f"# Stage 9.1 report ({settings['mode']})", "",
             f"Scenes: {summary['scenes']}; device {info['device']}; protected files verified: "
             f"{info['protected'].get('verified_files')}; kit accepted: {summary['metamers']['acceptance']['accepted']}.",
             "", f"## Primary contrasts (FusionNet, nominal pair optical {NOMINAL[0]}, acoustic {NOMINAL[1]}; "
                 "ratio-of-sums Brier, scene bootstrap 95% intervals)", ""]
    for key in VERDICT_RULES:
        c = next(x for x in summary["contrasts"] if x["id"] == key)
        values = ["n/a" if v is None else f"{v:.4f}" for v in c["term_values"]]
        lines.append(f"- **{key}**: **{summary['verdicts'][key]}**, {fmt_interval(c)} (terms {values[0]} and "
                     f"{values[1]}; scenes with pixels {c['scenes_with_pixels']}/{c['scenes']})")
    lines += ["", f"Wording rule (frozen): {WORDING_RULE}", "",
              "No correction for multiplicity is applied. PRIVILEGED systems: " + ", ".join(PRIVILEGED) + ".", "",
              "## All contrasts", "", "| id | role | estimate [95%] | terms | scenes with pixels |", "|---|---|---|---|---|"]
    for c in summary["contrasts"]:
        terms = ", ".join("n/a" if v is None else f"{v:.4f}" for v in c["term_values"])
        lines.append(f"| {c['id']} | {c['role'].split(':')[0]} | {fmt_interval(c)} | {terms} | "
                     f"{c['scenes_with_pixels']}/{c['scenes']} |")
    lines += ["", "## Brier by region and cell (ratio of sums)", ""]
    for region, row in summary["brier"].items():
        lines += [f"### {region}", "", "| cell | Brier |", "|---|---|"]
        lines += [f"| {cell} | {'n/a' if v is None else format(v, '.4f')} |" for cell, v in row.items()]
        lines.append("")
    lines += ["## Calibration (ECE, nominal pair)", "", "| system | " + " | ".join(ECE_REGIONS) + " |",
              "|---|" + "---|" * len(ECE_REGIONS)]
    for system, row in summary["calibration"].items():
        cells = []
        for region in ECE_REGIONS:
            e = row[region]
            cells.append("n/a" if e["ece"] is None else f"{e['ece']:.4f} [{e['low']:.4f}, {e['high']:.4f}]")
        lines.append(f"| {system} | " + " | ".join(cells) + " |")
    lines += ["", "## Metamers (pair level, difference pixels, nominal pair)", "",
              "```", json.dumps(summary["metamers"], indent=1), "```", "",
              "## Region shares (of all pixels inside the dilated box)", "",
              "| region | share | scenes with pixels | empty-scene share |", "|---|---|---|---|"]
    for region, s in summary["region_shares"].items():
        lines.append(f"| {region} | {s['share_of_all_box_pixels']:.4f} | {s['scenes_with_pixels']} | "
                     f"{s['empty_scene_share']:.3f} |")
    lines += ["", "Figures: examples.png, metamers.png, ladder.png, reveal.png.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run, finish, verify

def run(output, mode):
    output = output.resolve()
    try:
        if output.relative_to(RESULTS_DIR) == Path("."):
            raise ValueError
    except ValueError:
        raise ValueError("output must be a folder under results/stage_9_1") from None
    if any((output / name).exists() for name in ("raw_metrics.npz", "summary.json")):
        raise FileExistsError("this run folder was already evaluated")
    settings = protocol_settings(mode)
    if mode == "test":
        if not PROTOCOL_FILE.exists() or json.loads(PROTOCOL_FILE.read_text()) != settings:
            raise AssertionError("settings differ from the frozen protocol (or it is missing)")
        for other in RESULTS_DIR.rglob("protocol_used.json"):
            if other.parent != output and json.loads(other.read_text())["mode"] == "test":
                raise FileExistsError(f"the test set was already run (or attempted) in {other.parent.name}")
    if MANIFEST.exists():
        check_protected()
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
    log(f"Stage 9.1 evaluation -> {output} (mode={mode}, device={device}, attempt {attempt})", log_path)
    with get_context("spawn").Pool(WORKERS) as pool:
        started = time.time()
        context = evaluation_context(settings, pool, device)
        log(f"systems, calibrations and FusionNet ready ({time.time() - started:.0f} s)", log_path)
        raw, digests, metamer_digest, checks, examples, scene_seconds, seconds, pooling = evaluate(settings, context,
                                                                                                    log_path)
    np.savez_compressed(output / "examples.npz", **examples)
    write_json(output / "dataset_sha256.json", {"per_scene": digests, "metamers": metamer_digest,
                                                "all": hashlib.sha256("".join(digests).encode()).hexdigest()})
    write_json(output / "kit_acceptance.json", checks)
    write_json(output / "timing.json", {"evaluation_seconds": seconds, "scene_seconds": scene_seconds,
                                        "seconds_per_scene": seconds / len(digests)})
    if pooling is not None:
        np.save(output / "pooling_fit_data.npy", pooling)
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
        write_json(output / "pilot.json", pilot_recommendation(raw, settings, timing["seconds_per_scene"],
                                                               np.load(output / "pooling_fit_data.npy")))
    make_figures(output, dict(np.load(output / "examples.npz")), summary)
    try:
        protected = check_protected() if MANIFEST.exists() else {"verified_files": 0, "changed_files": []}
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


def verify(output, replay_scenes=None):
    output = output.resolve()
    settings = json.loads((output / "protocol_used.json").read_text())
    if settings["mode"] == "test" and not MANIFEST.exists():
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
    counts = {len(saved["per_scene"]),
              *(len(raw[k]) for k in ("counts", "sse", "sse_last", "calibration", "pooling_rows"))}
    if counts != {settings["test_scenes"]}:
        raise AssertionError(f"scene counts disagree: {sorted(counts)} vs {settings['test_scenes']} in the protocol")
    if summarize(raw, settings, checks) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    pooling, offsets = None, None
    if settings["mode"] == "pilot":
        pooling = np.load(output / "pooling_fit_data.npy")
        offsets = np.concatenate([[0], np.cumsum(raw["pooling_rows"])])
        if offsets[-1] != len(pooling):
            raise AssertionError("the pooling rows per scene do not add up to the saved fitting data")
        timing = json.loads((output / "timing.json").read_text())
        fresh = json.loads(json.dumps(clean_json(pilot_recommendation(raw, settings, timing["seconds_per_scene"],
                                                                      pooling))))
        if fresh != json.loads((output / "pilot.json").read_text()):
            raise AssertionError("pilot.json does not reconstruct from raw metrics")
    elif raw["pooling_rows"].any():
        raise AssertionError("only the pilot collects pooling rows")
    replay = min(settings["replay"]["scenes"] if replay_scenes is None else replay_scenes, settings["test_scenes"])
    device = pick_device()
    if not settings["smoke"] and device.type != "mps":
        raise RuntimeError(f"pilot and test runs are replayed on mps, not {device.type}")
    largest = 0.
    with get_context("spawn").Pool(WORKERS) as pool:
        context = evaluation_context(settings, pool, device)
        for scene in range(settings["test_scenes"]):
            if scene < replay:
                arrays, digest, _, data = scene_evaluation(settings, scene, context,
                                                           collect_pooling=settings["mode"] == "pilot")
                for key in ("sse", "sse_last", "calibration"):
                    old, new = raw[key][scene], arrays[key]
                    largest = max(largest, float(np.max(np.abs(new - old) / np.maximum(1., np.abs(old)))))
                for key in ("counts", "counts_last"):
                    if not np.array_equal(arrays[key], raw[key][scene]):
                        raise AssertionError(f"replay changes the {key} of scene {scene}")
                if pooling is not None:   # the pilot's pooling rows of this scene regenerate
                    old = pooling[offsets[scene]:offsets[scene + 1]]
                    if data.shape != old.shape:
                        raise AssertionError(f"replay changes the pooling rows of scene {scene}")
                    if len(old):
                        largest = max(largest, float(np.max(np.abs(data - old) / np.maximum(1., np.abs(old)))))
            else:
                digest = scene_digest(settings, scene, context)
            if digest != saved["per_scene"][scene]:
                raise AssertionError(f"test data of scene {scene} do not regenerate exactly")
        metamer_raw, fresh_checks, metamer_digest, _ = metamer_evaluation(settings, context)
    if metamer_digest != saved["metamers"] or json.loads(json.dumps(fresh_checks)) != checks:
        raise AssertionError("the metamer set or its acceptance checks do not regenerate exactly")
    for key in ("metamer_sse", "metamer_count"):
        old, new = raw[key], metamer_raw[key]
        if not np.array_equal(np.isnan(old), np.isnan(new)):
            raise AssertionError(f"replay changes the defined entries of {key}")
        ok = ~np.isnan(old)
        largest = max(largest, float(np.max(np.abs(new[ok] - old[ok]) / np.maximum(1., np.abs(old[ok]))))
                      if ok.any() else 0.)
    if largest > settings["replay"]["relative_tolerance"]:
        raise AssertionError(f"replay differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True,
              "test_data_regenerated_scenes": settings["test_scenes"], "replay_scenes": replay,
              "pooling_rows_replayed": pooling is not None,
              "metamers_regenerated": True, "kit_accepted": checks["accepted"],
              "replay_max_relative_difference": largest,
              "verdicts": json.loads((output / "summary.json").read_text())["verdicts"],
              "protected": check_protected() if MANIFEST.exists() else None}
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
