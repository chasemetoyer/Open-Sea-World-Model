"""Stage 8.5: optical against acoustic perception under matched conditions (single test evaluation, statistics,
report, verify). No system is trained or retrained here; there is no fusion (Stage 9).

Usage, from the repository root:
  .venv/bin/python experiments/stage_8_5.py --snapshot-protected
  .venv/bin/python experiments/stage_8_5.py --write-protocol
  .venv/bin/python experiments/stage_8_5.py --output results/stage_8_5/<run>            (the single test run)
  .venv/bin/python experiments/stage_8_5.py --pilot --output results/stage_8_5/<pilot>   (power pilot, smoke seed)
  .venv/bin/python experiments/stage_8_5.py --smoke --output results/stage_8_5/<smoke run>
  .venv/bin/python experiments/stage_8_5.py --finish results/stage_8_5/<run>
  .venv/bin/python experiments/stage_8_5.py --verify results/stage_8_5/<run>

Question: on the same latent scenes, where does each modality's single-modality system do better, and how much of what
each gets right is evidence and how much prior knowledge?

Scenes: the eight families of Stages 7.7C and 8.4 (the seven Stage 7.6 families and held-out compositions) x 2 shapes x
12 frames, one latent episode per shape, observed by the corrected camera (Stage 7.1-v2 renderer) in the optical
conditions clean, low and high, and by the sonar (Stage 8.1, south pose) in the acoustic conditions clean, standard and
degraded. Systems, all frozen and paired like for like:
- network: the Stage 7.1-v2 temporal network against the Stage 8.2 temporal sonar network
- hybrid_broad: memory + broad network (Stage 7.7C against Stage 8.4)
- arbiter: the Stage 7.7E arbiter against the Stage 8.4 arbiter
- PRIVILEGED references per modality: library_perfect (evidence-led) and the family oracle (prior-informed)

Evaluator-only regions, inside the dilated object box: every pixel by the camera's temporal category (Stage 7.7A
pixel_categories on the camera's validity mask: now, before, not yet) and the sonar's (the same on the true acoustic
evidence), with pixel class and range band.
"""
import argparse
from dataclasses import asdict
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
from experiments.stage_7_7a import DILATION, FALLBACK, MIN_COUNT, NETWORK_SEEDS, intensity_probability
from experiments.stage_7_7c import checkpoint_paths as optical_checkpoints
from experiments.stage_7_7c import compositions_shapes as optical_compositions
from experiments.stage_7_7c import libraries as optical_libraries, load_networks as load_optical_networks
from experiments.stage_7_7c import scene_arrays as optical_scene_arrays
from experiments.stage_7_7c import scene_evaluation as optical_scene_evaluation
from experiments.stage_7_7c_train import NETWORK_SEEDS_7_7C
from experiments.stage_7_7d import PAIRS
from experiments.stage_8_2 import ORACLE, REFERENCE_MODEL, VELOCITY_SETS, predict_sonar
from experiments.stage_8_2_train import load_network
from experiments.stage_8_3 import build_catalogs
from experiments.stage_8_4 import TRAINING_RUN as STAGE_8_4_RUN, broad_paths, oracle_posterior
from experiments.stage_8_4 import training_artifacts as stage_8_4_artifacts
from experiments.stage_8_4_train import (
    STAGE_8_2_TRAINING, STAGE_8_3_TRAINING, experience, libraries as acoustic_libraries, reader_and_alpha,
    stage_8_2_networks,
)
from src.underwater_benchmark import STEPS, array_sha256, frozen_polygon_family
from src.underwater_environment import CONDITIONS as OPTICAL_CONDITIONS
from src.underwater_memory import pixel_categories
from src.underwater_multimodal import SONAR_POSES
from src.underwater_sonar import ACOUSTIC_CONDITIONS, SonarConfig, environment_description
from src.underwater_sonar_imagination import FAMILIES, acoustic_scene
from src.underwater_sonar_perception import LIT, OBSERVED, coverage_map
from src.underwater_sonar_reference import PlacementCatalog, outcome_log_table, render_test_sequence
from src.underwater_modality_comparison import (
    acoustic_condition_predictions, acoustic_perfect, optical_combinations, range_bands,
)

# ----------------------------------------------------------------------------- seeds of Stage 8.5 (fresh; scanned)

TEST_SEED_8_5 = 850300
TEST_SHAPES_SEED_8_5 = 850400
BOOTSTRAP_SEED_8_5 = 850900
SMOKE_SEEDS_8_5 = {"feasibility": 859901, "feasibility_shapes": 859902, "smoke_test": 859903, "smoke_test_shapes": 859904,
                   "pilot": 859905, "pilot_shapes": 859906, "unit_tests": 859907, "unit_test_shapes": 859908}
RANGE_EDGES_M = (2.4, 4.7, 7.0, 9.4)   # thirds of the south pose's distance span over the tile (2.45-9.30 m)

MANIFEST = ROOT / "research" / "stage_8" / "protected_sha256_before_stage_8_5.json"
OWN_FILES = ("research/stage_8/PROGRESS.md", "research/stage_8/ROADMAP.md",
             "research/stage_8/protected_sha256_before_stage_8_5.json", "research/stage_8_5/", "results/stage_8_5/",
             "experiments/stage_8_5", "tests/test_stage_8_5.py", "src/underwater_modality_comparison.py")

PROTOCOL_FILE = ROOT / "research" / "stage_8_5" / "protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_8_5"
PILOT_RUN = "results/stage_8_5/pilot_20261201"         # the power pilot whose pilot.json sets TEST_SCENES
MIN_SCENES_WITH_PIXELS = 10  # a verdict needs at least this many scenes with pixels in every term's region
MIN_DEFINED_REPLICATES = .99  # ... and this share of bootstrap replicates with a defined value
PILOT_SCENES = 24
SMOKE_SCENES = 2
REPLAY_SCENES = 2
WORKERS = 8
CONFIG = SonarConfig()
POSE = SONAR_POSES["south"]
OPTICAL = tuple(OPTICAL_CONDITIONS)                    # clean, low, high
ACOUSTIC = ("clean", "standard", "degraded")
NOMINAL = ("low", "standard")                          # each simulator's middle condition
MODALITIES = ("optical", "acoustic")
SYSTEMS = ("network", "hybrid_broad", "arbiter", "library_perfect", "family_oracle")
PRIVILEGED = ("library_perfect", "family_oracle")
PAIR_COUNT = 3
ANALYSIS_CODE = ("src/underwater_modality_comparison.py", "experiments/stage_8_5.py")
STAGE_7_7C_RUN = "results/stage_7_7c/20261130_compositional_v1"
STAGE_7_7E_RUN = "results/stage_7_7e/20261130_arbitration_v1"
TEMPORAL = ("now", "before", "not_yet", "outside_box")
CLASSES = ("object", "free")
BANDS = ("near", "mid", "far")
BINS = len(TEMPORAL) * len(TEMPORAL) * len(CLASSES) * len(BANDS)


def bin_index(camera, sonar, truth, band):
    """Combined evaluator-only bin per pixel: camera temporal x sonar temporal x class x range band."""
    return (((camera * len(TEMPORAL) + sonar) * len(CLASSES) + (~truth).astype(np.int64)) * len(BANDS) + band)


def temporal(categories):
    """Stage 7.7A categories -> 0 now, 1 before, 2 not yet (3 or 4), 3 outside the dilated box."""
    return np.select([categories == 1, categories == 2, (categories == 3) | (categories == 4)], [0, 1, 2], 3)


def region_bins(camera=None, sonar=None, classes=CLASSES, bands=BANDS):
    """The bins of a region: lists of temporal names (None = every in-box category), classes and bands."""
    camera = camera or TEMPORAL[:3]
    sonar = sonar or TEMPORAL[:3]
    out = []
    for i, c in enumerate(TEMPORAL):
        for j, s in enumerate(TEMPORAL):
            for k, cls in enumerate(CLASSES):
                for b, band in enumerate(BANDS):
                    if c in camera and s in sonar and cls in classes and band in bands:
                        out.append(((i * len(TEMPORAL) + j) * len(CLASSES) + k) * len(BANDS) + b)
    return out


REGIONS = {
    "new_information": {"camera": ["not_yet"], "sonar": ["now"],
                        "meaning": "the sonar senses it now; the camera has not seen it so far"},
    "sensing_vs_camera_memory": {"camera": ["before"], "sonar": ["now"],
                                 "meaning": "the sonar senses it now; the camera saw it earlier and remembers it"},
    "camera_advantage": {"camera": ["now"], "sonar": ["before", "not_yet"],
                         "meaning": "the camera sees it now; the sonar does not"},
    "prior_only": {"camera": ["not_yet"], "sonar": ["not_yet"],
                   "meaning": "neither modality has seen it so far: only priors answer"},
    "both_now": {"camera": ["now"], "sonar": ["now"], "meaning": "both sense it now"},
    "camera_memory": {"camera": ["before"], "sonar": ["before", "not_yet"],
                      "meaning": "the camera remembers it; the sonar does not sense it now (secondary)"},
    "box": {"meaning": "every pixel inside the dilated object box"},
}
PRIMARY_REGIONS = ("new_information", "sensing_vs_camera_memory", "camera_advantage", "prior_only")


def regions_with_classes():
    out = {}
    for name, spec in REGIONS.items():
        out[name] = region_bins(spec.get("camera"), spec.get("sonar"))
        for cls in CLASSES:
            out[f"{name}_{cls}"] = region_bins(spec.get("camera"), spec.get("sonar"), classes=(cls,))
    for band in BANDS:
        out[f"both_now_object_{band}"] = region_bins(["now"], ["now"], classes=("object",), bands=(band,))
    return out


def _t(system, modality, condition, region):
    return {"system": system, "modality": modality, "condition": condition, "region": region}


def _c(cid, role, terms, coefficients=(1., -1.)):
    return {"id": cid, "role": role, "terms": list(terms), "coefficients": list(coefficients)}


def cross(system, region, optical, acoustic, cid, role):
    """acoustic - optical, same system kind and region, at one condition pair."""
    return _c(cid, role, (_t(system, "acoustic", acoustic, region), _t(system, "optical", optical, region)))


CONTRASTS = [
    cross("arbiter", "new_information", *NOMINAL, "P1_new_information",
          "primary: acoustic - optical arbiter where the sonar senses and the camera has not seen so far"),
    cross("arbiter", "sensing_vs_camera_memory", *NOMINAL, "P2_sensing_vs_camera_memory",
          "primary: acoustic - optical arbiter where the sonar senses and the camera remembers"),
    cross("arbiter", "camera_advantage", *NOMINAL, "P3_camera_advantage",
          "primary: acoustic - optical arbiter where the camera sees and the sonar does not (camera expected to win)"),
    cross("arbiter", "prior_only", *NOMINAL, "P4_prior_only",
          "primary: acoustic - optical arbiter where neither has seen so far (two-sided)"),
]
for _system in ("hybrid_broad", "network"):
    for _region in PRIMARY_REGIONS:
        CONTRASTS.append(cross(_system, _region, *NOMINAL, f"S_{_system}_{_region}", "secondary: like-for-like layer"))
for _region in PRIMARY_REGIONS + ("both_now", "camera_memory", "box"):
    for _o in OPTICAL:
        for _a in ACOUSTIC:
            if (_o, _a) != NOMINAL or _region in ("both_now", "camera_memory", "box"):
                CONTRASTS.append(cross("arbiter", _region, _o, _a, f"S_grid_{_region}_{_o}_{_a}",
                                       "secondary: condition grid"))
    for _cls in CLASSES:
        CONTRASTS.append(cross("arbiter", f"{_region}_{_cls}", *NOMINAL, f"S_{_region}_{_cls}", "secondary: pixel class"))
for _region in PRIMARY_REGIONS:
    for _o in ("clean", "high"):
        CONTRASTS.append(_c(f"S_turbidity_{_region}_{_o}", "secondary: optical condition effect (arbiter)",
                            (_t("arbiter", "optical", _o, _region), _t("arbiter", "optical", "low", _region))))
    for _a in ("clean", "degraded"):
        CONTRASTS.append(_c(f"S_degradation_{_region}_{_a}", "secondary: acoustic condition effect (arbiter)",
                            (_t("arbiter", "acoustic", _a, _region), _t("arbiter", "acoustic", "standard", _region))))
    for _modality in MODALITIES:
        _condition = NOMINAL[MODALITIES.index(_modality)]
        for _reference in PRIVILEGED:
            CONTRASTS.append(_c(f"S_reference_{_modality}_{_region}_{_reference}",
                                "secondary, PRIVILEGED reference, within one modality only",
                                (_t("arbiter", _modality, _condition, _region),
                                 _t(_reference, _modality, _condition, _region))))
for _band in BANDS:
    CONTRASTS.append(cross("arbiter", f"both_now_object_{_band}", *NOMINAL, f"S_range_{_band}", "secondary: range band"))
CONTRASTS.append(_c("S_range_far_minus_near", "secondary: range dependence (C5), far - near of acoustic - optical",
                    (_t("arbiter", "acoustic", NOMINAL[1], "both_now_object_far"),
                     _t("arbiter", "optical", NOMINAL[0], "both_now_object_far"),
                     _t("arbiter", "acoustic", NOMINAL[1], "both_now_object_near"),
                     _t("arbiter", "optical", NOMINAL[0], "both_now_object_near")), (1., -1., -1., 1.)))

VERDICT_RULES = {cid: {"contrast": cid, "rule": "acoustic better if the 95% interval lies below 0, optical better if above "
                                               "0, otherwise inconclusive; undefined with pixels in fewer than 10 scenes "
                                               "in any term's region, or with fewer than 99% of the bootstrap replicates "
                                               "defined (a replicate that draws only empty scenes is undefined and "
                                               "dropped: the interval is conditional on a non-empty resample)"}
                 for cid in ("P1_new_information", "P2_sensing_vs_camera_memory", "P3_camera_advantage", "P4_prior_only")}
WORDING_RULE = ("No overall verdict on which modality is better is drawn. Every claim names its region, pixel class, "
                "condition pair and system pair. The interaction of the two conditions is identically zero by "
                "construction (each modality's score depends only on its own condition, with no fusion), so the "
                "roadmap's C4 is reported as each modality's own-condition effect. Distances to the privileged "
                "references are read within one modality only: the optical oracle scores the noisy frames, the acoustic "
                "oracle the first-hit outcomes, so the two are not commensurable.")
PILOT_RULE = {"candidates": [48, 96, 144, 192, 240], "contrasts": list(VERDICT_RULES),
              "precision": "the pilot's scene-bootstrap 95% half-width scaled by sqrt(24 / N) <= max(0.25 x |estimate|, "
                           "0.002), for all four primary contrasts", "time_cap_minutes": 120,
              "choice": "the smallest candidate meeting the precision rule whose projected evaluation time is within the "
                        "cap; otherwise the largest candidate within the cap; if every candidate exceeds the cap, the "
                        "smallest (flagged). Precommitted: the cap may bind, and an inconclusive primary is a reportable "
                        "outcome"}


# ----------------------------------------------------------------------------- protocol and protected files

def protected_files():
    """Every earlier file (all of Stage 7 and Stages 8.1-8.4, documents and results included)."""
    files = {}
    for folder in ("checkpoints", "data", "experiments", "research", "results", "src", "tests"):
        for path in sorted((ROOT / folder).rglob("*")):
            name = str(path.relative_to(ROOT))
            if (path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store"
                    and not name.startswith(OWN_FILES)):
                files[name] = sha(path)
    for name in ("readme.md", ".gitignore"):
        files[name] = sha(ROOT / name)
    return files


def snapshot_protected():
    if MANIFEST.exists():
        raise FileExistsError(f"{MANIFEST} is frozen; it is never overwritten")
    write_json(MANIFEST, protected_files())
    print(f"wrote {MANIFEST.name} ({len(json.loads(MANIFEST.read_text()))} files)")


def check_protected():
    manifest = json.loads(MANIFEST.read_text())
    changed = [name for name, digest in manifest.items() if not (ROOT / name).is_file() or sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"Protected files changed: {changed}")
    return {"verified_files": len(manifest), "changed_files": changed}


def frozen_inputs():
    """SHA-256 of every frozen artifact the run reads (optical and acoustic systems, calibrations, references)."""
    files = [f"{STAGE_7_7C_RUN}/calibration.json", f"{STAGE_7_7E_RUN}/calibration.json",
             f"{STAGE_8_3_TRAINING}/memory_fit.json", f"{STAGE_8_2_TRAINING}/dataset_sha256.json"]
    files += [str(p.relative_to(ROOT)) for p in optical_checkpoints().values()]
    files += [path for path, _ in stage_8_2_networks().values()]
    return {**{name: sha(ROOT / name) for name in sorted(files)}, **stage_8_4_artifacts(STAGE_8_4_RUN)}


MODE_FIELDS = ("mode", "smoke", "test_seed", "compositions_shapes_seed", "test_scenes", "power_pilot")


def pilot_record():
    """The finished power pilot (its pilot.json and protocol used); the test scene count is read from it, so no code
    changes between the pilot and the test run."""
    folder = ROOT / PILOT_RUN
    used = json.loads((folder / "protocol_used.json").read_text())
    if used["mode"] != "pilot" or not (folder / "artifact_sha256.json").is_file():
        raise AssertionError("the power pilot is not a finished pilot run")
    return json.loads((folder / "pilot.json").read_text()), used


def protocol_settings(mode="test"):
    if mode not in ("test", "pilot", "smoke"):
        raise ValueError("mode must be test, pilot or smoke")
    if mode != "smoke" and not MANIFEST.exists():
        raise FileNotFoundError("the protected-file snapshot of this study is missing")
    pilot, test_scenes = None, None
    if mode == "test":
        record, used = pilot_record()
        test_scenes = record["recommended_test_scenes"]
        folder = ROOT / PILOT_RUN
        pilot = {"run": PILOT_RUN, "pilot_json_sha256": sha(folder / "pilot.json"),
                 "artifact_manifest_sha256": sha(folder / "artifact_sha256.json"),
                 "recommended_test_scenes": test_scenes}
    seeds = {"test": (TEST_SEED_8_5, TEST_SHAPES_SEED_8_5),
             "pilot": (SMOKE_SEEDS_8_5["pilot"], SMOKE_SEEDS_8_5["pilot_shapes"]),
             "smoke": (SMOKE_SEEDS_8_5["smoke_test"], SMOKE_SEEDS_8_5["smoke_test_shapes"])}[mode]
    settings = {
        "stage": "8.5", "version": 1, "mode": mode, "smoke": mode == "smoke",
        "question": "On the same latent scenes, where does each modality's single-modality system do better, and how much "
                    "of what each gets right is evidence and how much prior knowledge? No fusion.",
        "acoustic_environment": environment_description(CONFIG),
        "test_seed": seeds[0], "compositions_shapes_seed": seeds[1],
        "test_scenes": {"test": test_scenes, "pilot": PILOT_SCENES, "smoke": SMOKE_SCENES}[mode],
        "scenes": "experiments/stage_7_7c.py scene_arrays (optical, unchanged) and src/underwater_sonar_imagination.py "
                  "acoustic_scene: the same latent episodes (unit-tested); eight families (the seven Stage 7.6 families "
                  "and two held-out grammar compositions per scene) x 2 shapes x 12 frames",
        "conditions": {"optical": list(OPTICAL), "acoustic": list(ACOUSTIC), "nominal_pair": list(NOMINAL),
                       "nominal_reason": "each simulator's middle condition; standard was the acoustic primary of "
                                         "Stages 8.2-8.4. Pooling over the grid is rejected: it would average each "
                                         "modality over a condition set that its own simulator happened to define",
                       "acoustic_conditions": {name: asdict(ACOUSTIC_CONDITIONS[name]) for name in ACOUSTIC}},
        "pose": {"name": "south", **asdict(POSE),
                 "other_poses": "not run: the acoustic systems were trained and calibrated at the south pose only, so "
                                "other poses would test pose transfer, not modality"},
        "systems": {
            "network": "optical: the Stage 7.1-v2 temporal networks (v2_temporal); acoustic: the Stage 8.2 temporal "
                       "sonar networks",
            "hybrid_broad": "memory + broad network: Stage 7.7C (optical) and Stage 8.4 (acoustic)",
            "arbiter": "the Stage 7.7E arbiter (optical; reproduced exactly by src/underwater_modality_comparison.py "
                       "optical_combinations) and the Stage 8.4 arbiter (acoustic; acoustic_condition_predictions)",
            "library_perfect": "PRIVILEGED evidence-led reference: the library on the true evidence with true motion",
            "family_oracle": "PRIVILEGED prior-informed reference: the family's exact templates (the optical oracle "
                             "scores the noisy frames; the acoustic oracle the first-hit outcomes)",
            "pairs": "three instances per system (Stage 7.7D pairs; Stage 8.4 pairs), averaged per scene",
            "calibration_note": "the two arbiters were gated on different validation mixes and regions (Stage 7.7E: half "
                                "familiar, the strip; Stage 8.4: a quarter familiar, the shadow), so arbiter against "
                                "arbiter is partly a calibration comparison; the like-for-like layers are secondaries"},
        "privileged": list(PRIVILEGED),
        "frozen_inputs_sha256": frozen_inputs(),
        "protected_manifest_sha256": None if mode == "smoke" else sha(MANIFEST),
        "power_pilot": pilot,
        "regions": {**{name: {k: v for k, v in spec.items()} for name, spec in REGIONS.items()},
                    "definition": "evaluator-only, inside the dilated object box (Stage 7.7A pixel_categories, dilation "
                                  f"{DILATION}, true positions): the camera's temporal category on its validity mask "
                                  "(now 1, before 2, not yet 3-4) and the sonar's on the true acoustic evidence (an "
                                  "observed object pixel or a wholly lit pixel); primaries score object and free pixels "
                                  "together; pixel class and range band are secondaries",
                    "range_edges_m": list(RANGE_EDGES_M), "range_bands": list(BANDS)},
        "metrics": {"brier": "PRIMARY: plain Brier",
                    "estimator": "ratio of sums: squared error and pixel counts pooled over families, shapes, frames and "
                                 "scenes, instances averaged; scenes where a region is empty contribute nothing",
                    "interval": "scene bootstrap, 2,000 replicates, 95% percentile",
                    "contrast": "a linear combination of ratio-of-sums Briers; paired contrasts on one region share "
                                "their denominator"},
        "bootstrap": {"replicates": 2000, "seed": BOOTSTRAP_SEED_8_5},
        "contrasts": CONTRASTS, "verdict_rules": VERDICT_RULES, "wording_rule": WORDING_RULE, "pilot_rule": PILOT_RULE,
        "evaluation_device": "mps (networks; required for pilot and test runs and their verifies); numpy CPU otherwise",
        "replay": {"scenes": REPLAY_SCENES, "relative_tolerance": 1e-6},
        "analysis_code_sha256": {name: sha(ROOT / name) for name in ANALYSIS_CODE},
    }
    settings = json.loads(json.dumps(settings))
    if mode == "test":
        mismatched = sorted(k for k in set(settings) | set(used) if k not in MODE_FIELDS and settings.get(k) != used.get(k))
        if mismatched:
            raise AssertionError(f"the power pilot used other settings: {mismatched}")
    return settings


def write_protocol():
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    PROTOCOL_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(PROTOCOL_FILE, protocol_settings("test"))
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


# ----------------------------------------------------------------------------- evaluation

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
    if not np.array_equal(olibs["library"].masks, experience()[0]):
        raise AssertionError("the optical library differs from the Stage 7.7C record")
    shapes_settings = {"compositions_shapes_seed": settings["compositions_shapes_seed"],
                       "test_scenes": settings["test_scenes"]}
    return {"optical_models": load_optical_networks(device), "optical_libs": olibs, "references": ReferenceCache(),
            "optical_calibration": optical_calibration, "arbiter_calibration": arbiter_calibration,
            "familiar": [load_network(ROOT / path, device)[0] for path, _ in stage_8_2_networks().values()],
            "broad": [load_network(p, device)[0] for p in broad_paths(STAGE_8_4_RUN, training)],
            "reader": reader, "alpha": alpha, "acoustic_calibration": acoustic_calibration,
            "acoustic_libs": acoustic_libraries(olibs["library"].masks), "held_out": optical_compositions(shapes_settings),
            "catalogs": build_catalogs(pool), "table": outcome_log_table(CONFIG, **REFERENCE_MODEL), "pool": pool,
            "device": device, "polygons": frozen_polygon_family(), "coverage": coverage_map(POSE, CONFIG),
            "bands": range_bands(POSE, RANGE_EDGES_M)}


def optical_instances(keep, combos, label, k):
    """The PAIR_COUNT instances of an optical system for key k: float64 [instances, T, H, W]."""
    p = keep["predictions"]
    if label == "network":
        return np.stack([p[f"v2_temporal_s{s}"][k] for s in NETWORK_SEEDS]).astype(np.float64)
    if label == "hybrid_broad":
        return np.stack([p[f"hybrid_broad_s{s}"][k] for s in NETWORK_SEEDS_7_7C]).astype(np.float64)
    if label == "library_perfect":
        return np.stack([p[f"library_perfect_s{s}"][k] for s in NETWORK_SEEDS_7_7C]).astype(np.float64)
    if label == "arbiter":
        return combos["arbiter"][k]
    return p["family_oracle"][k][None].astype(np.float64)


def acoustic_instances(preds, label):
    if label == "family_oracle":
        return np.asarray(preds["family_oracle"], dtype=np.float64)[None]
    return np.stack([preds[f"{label}_{i + 1}"] for i in range(PAIR_COUNT)])


def network_outputs(model, features, coverage, device):
    """Sonar network outputs [sequences, 3 conditions, T, 64, 64]. Standard and degraded are batched together exactly as
    Stage 8.4 batched them (so they reproduce Stage 8.4 bit for bit on MPS); clean is predicted separately."""
    out = np.zeros(features.shape[:2] + features.shape[2:5], dtype=np.float32)
    pair = features[:, 1:]
    out[:, 1:] = predict_sonar(model, pair.reshape(-1, *pair.shape[2:]), coverage, device).reshape(
        pair.shape[:2] + pair.shape[2:5])
    out[:, 0] = predict_sonar(model, features[:, 0], coverage, device)
    return out


def binned_error(instances, truth, bins):
    """Instance-averaged squared error summed per bin: [BINS]."""
    flat = bins.ravel()
    return np.mean([np.bincount(flat, weights=((x - truth) ** 2).ravel(), minlength=BINS) for x in instances], axis=0)


def scene_evaluation(settings, scene, context, keep_examples=False):
    pool, device, coverage = context["pool"], context["device"], context["coverage"]
    opt_settings = {"test_seed": settings["test_seed"], "compositions_shapes_seed": settings["compositions_shapes_seed"],
                    "test_scenes": settings["test_scenes"]}
    keep = {}
    _, _, _, optical_digest = optical_scene_evaluation(
        opt_settings, scene, context["optical_models"], context["references"], context["polygons"], context["held_out"],
        context["optical_libs"], context["optical_calibration"], device, keep)
    perception = intensity_probability(keep["frames"], keep["masks"],
                                       context["optical_calibration"]["memory"]["intensity_weights"])
    combos, optical_novelty, optical_gate, optical_evidence = optical_combinations(
        keep, perception, context["arbiter_calibration"], context["optical_libs"], PAIRS)
    families, templates, latents = acoustic_scene(settings["test_seed"], scene, context["polygons"], context["held_out"],
                                                  CONFIG)
    sequences = [(f, s, latent) for f in FAMILIES for s, (_, latent) in enumerate(latents[f])]
    rendered = pool.map(render_test_sequence, [(latent, {"south": POSE}, {"south": list(ACOUSTIC)}, CONFIG)
                                               for *_, latent in sequences])
    digest = hashlib.sha256(optical_digest.encode())
    for (*_, latent), r in zip(sequences, rendered):
        digest.update(r["sha256"].encode())
        digest.update(np.ascontiguousarray(latent.occupancy).tobytes())
    features = np.stack([[r["features"][("south", c)] for c in ACOUSTIC] for r in rendered])
    familiar_out = [network_outputs(m, features, coverage, device) for m in context["familiar"]]
    broad_out = [network_outputs(m, features, coverage, device) for m in context["broad"]]
    composition_catalog = PlacementCatalog({n: templates[n] for n in families["compositions"][0]}, POSE, CONFIG,
                                           VELOCITY_SETS, mapper=pool.map)
    counts = np.zeros((len(FAMILIES), 2, BINS))
    sse = {m: np.zeros((len(FAMILIES), 2, 3, len(SYSTEMS), BINS)) for m in MODALITIES}
    diagnostics = {"optical_gate": np.zeros((len(FAMILIES), 2, 3)), "acoustic_gate": np.zeros((len(FAMILIES), 2, 3)),
                   "optical_novelty": np.zeros((len(FAMILIES), 2, 3)), "acoustic_novelty": np.zeros((len(FAMILIES), 2, 3))}
    examples = {}
    keys = keep["keys"]
    for n, (family, s, latent) in enumerate(sequences):
        f = FAMILIES.index(family)
        truth = np.asarray(latent.occupancy, dtype=bool)
        positions = np.array([[st.row, st.col] for st in latent.states])
        optical_keys = [keys.index((f, s, c)) for c in range(len(OPTICAL))]
        if not np.array_equal(keep["truths"][optical_keys[0]], truth):
            raise AssertionError("the optical and acoustic scene code disagree on a latent")
        codes, outcomes = rendered[n]["regions"]["south"], rendered[n]["outcomes"]["south"]
        true_evidence = (codes == OBSERVED) | (codes == LIT)
        camera = temporal(keep["categories"][(f, s)])
        sonar = temporal(pixel_categories(positions, families[family][1], true_evidence, DILATION))
        bins = bin_index(camera, sonar, truth, context["bands"][None])
        counts[f, s] = np.bincount(bins.ravel(), minlength=BINS)
        for o, k in enumerate(optical_keys):
            for g, label in enumerate(SYSTEMS):
                sse["optical"][f, s, o, g] = binned_error(optical_instances(keep, combos, label, k), truth, bins)
            diagnostics["optical_gate"][f, s, o] = optical_gate[k].mean()
            diagnostics["optical_novelty"][f, s, o] = (optical_novelty[k][optical_evidence[k]].mean()
                                                       if optical_evidence[k].any() else np.nan)
        if family == "compositions":
            oracle = oracle_posterior(composition_catalog, outcomes, context["table"], families[family][2])
        else:
            catalog_name, motion = ORACLE[family]
            catalog = context["catalogs"][catalog_name]
            oracle = oracle_posterior(catalog, outcomes, context["table"], motion,
                                      [catalog.names.index(name) for name, _ in latents[family]])
        perfect = acoustic_perfect(np.where(true_evidence, truth, False).astype(np.float64), true_evidence, positions,
                                   context["alpha"], context["acoustic_libs"], context["acoustic_calibration"]["priors"],
                                   FALLBACK, MIN_COUNT)
        for a, condition in enumerate(ACOUSTIC):
            preds, diag = acoustic_condition_predictions(
                features[n, a], [x[n, a] for x in familiar_out], [x[n, a] for x in broad_out], context["reader"],
                context["alpha"], context["acoustic_libs"], context["acoustic_calibration"], coverage, POSE, perfect,
                oracle, FALLBACK, MIN_COUNT)
            for g, label in enumerate(SYSTEMS):
                sse["acoustic"][f, s, a, g] = binned_error(acoustic_instances(preds, label), truth, bins)
            diagnostics["acoustic_gate"][f, s, a] = diag["familiar_gate"].mean()
            diagnostics["acoustic_novelty"][f, s, a] = (diag["novelty"][diag["novelty_frames"]].mean()
                                                        if diag["novelty_frames"].any() else np.nan)
            if keep_examples and s == 0 and condition == NOMINAL[1]:
                t = 11
                o = optical_keys[OPTICAL.index(NOMINAL[0])]
                examples.update({f"{family}_camera": keep["frames"][o][t], f"{family}_sonar": features[n, a][t][..., 1],
                                 f"{family}_truth": truth[t], f"{family}_camera_temporal": camera[t],
                                 f"{family}_sonar_temporal": sonar[t],
                                 f"{family}_optical_arbiter": combos["arbiter"][o, 0][t],
                                 f"{family}_acoustic_arbiter": preds["arbiter_1"][t]})
    return ({"counts": counts, "optical_sse": sse["optical"], "acoustic_sse": sse["acoustic"], **diagnostics},
            digest.hexdigest(), examples)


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
    raw = {key: np.stack([p[key] for p in parts]) for key in parts[0]}
    raw.update(families=np.array(FAMILIES), systems=np.array(SYSTEMS), optical_conditions=np.array(OPTICAL),
               acoustic_conditions=np.array(ACOUSTIC))
    return raw, digests, examples, time.time() - started


# ----------------------------------------------------------------------------- statistics

def term_arrays(raw, term, regions):
    """Per scene (squared-error sum, pixel count) of one term: [N], [N]."""
    bins = regions[term["region"]]
    modality = term["modality"]
    conditions = OPTICAL if modality == "optical" else ACOUSTIC
    c, g = conditions.index(term["condition"]), SYSTEMS.index(term["system"])
    sse = raw[f"{modality}_sse"][:, :, :, c, g][..., bins].sum((1, 2, 3))
    n = raw["counts"][..., bins].sum((1, 2, 3))
    return sse, n


def combination(raw, spec, regions, picks=None):
    """Linear combination of ratio-of-sums Briers; with picks [R, N], one value per bootstrap replicate."""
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
            "scenes_with_pixels": with_pixels, "scenes": int(scenes),
            "bootstrap_replicates_defined": float(finite.mean())}


def verdicts(contrasts):
    """Two-sided verdicts; undefined unless the interval exists, every term's region has pixels in at least
    MIN_SCENES_WITH_PIXELS scenes, and at least MIN_DEFINED_REPLICATES of the bootstrap replicates are defined."""
    by_id = {c["id"]: c for c in contrasts}
    out = {}
    for key in VERDICT_RULES:
        c = by_id[key]
        if c["low"] is None or (c["scenes_with_pixels"] < MIN_SCENES_WITH_PIXELS
                                or c["bootstrap_replicates_defined"] < MIN_DEFINED_REPLICATES):
            out[key] = "undefined"
        else:
            out[key] = "acoustic better" if c["high"] < 0 else "optical better" if c["low"] > 0 else "inconclusive"
    return out


def summarize(raw, settings):
    regions = regions_with_classes()
    contrasts = [contrast_result(raw, settings, spec, regions) for spec in CONTRASTS]
    tables = {}
    for region in regions:
        tables[region] = {}
        for modality in MODALITIES:
            conditions = OPTICAL if modality == "optical" else ACOUSTIC
            tables[region][modality] = {system: {condition: (lambda v: None if not np.isfinite(v) else float(v))(
                combination(raw, {"terms": [_t(system, modality, condition, region)], "coefficients": [1.]}, regions))
                for condition in conditions} for system in SYSTEMS}
    counts = raw["counts"]
    shares = {}
    for region, bins in regions.items():
        n = counts[..., bins].sum((1, 2, 3))
        shares[region] = {"share_of_all_box_pixels": float(n.sum() / counts[..., regions["box"]].sum()),
                          "scenes_with_pixels": int((n > 0).sum()), "empty_scene_share": float((n == 0).mean())}
    diagnostics = {}
    for name in ("optical_gate", "acoustic_gate", "optical_novelty", "acoustic_novelty"):
        conditions = OPTICAL if name.startswith("optical") else ACOUSTIC
        diagnostics[name] = {family: {condition: (lambda v: None if not np.isfinite(v) else float(v))(
            np.nanmean(raw[name][:, f, :, c])) for c, condition in enumerate(conditions)}
            for f, family in enumerate(FAMILIES)}
    summary = {"contrasts": contrasts, "verdicts": verdicts(contrasts), "brier": tables, "region_shares": shares,
               "diagnostics": diagnostics, "scenes": int(counts.shape[0])}
    return clean_json(summary)


def pilot_recommendation(raw, settings, seconds_per_scene):
    regions = regions_with_classes()
    details = {}
    for cid in PILOT_RULE["contrasts"]:
        result = contrast_result(raw, settings, next(c for c in CONTRASTS if c["id"] == cid), regions)
        half = None if result["low"] is None else (result["high"] - result["low"]) / 2
        details[cid] = {"estimate": result["estimate"], "half_width": half,
                        "scenes_with_pixels": result["scenes_with_pixels"], "scenes": result["scenes"]}
    pilot_scenes = raw["counts"].shape[0]
    candidates = PILOT_RULE["candidates"]
    within_cap = [n for n in candidates if n * seconds_per_scene / 60 <= PILOT_RULE["time_cap_minutes"]]
    recommendation = None
    for n in within_cap:
        if all(v["half_width"] is not None and v["estimate"] is not None
               and v["half_width"] * np.sqrt(pilot_scenes / n) <= max(.25 * abs(v["estimate"]), .002)
               for v in details.values()):
            recommendation = n
            break
    if recommendation is None:
        recommendation = within_cap[-1] if within_cap else candidates[0]
    return {"rule": PILOT_RULE, "contrasts": details, "seconds_per_scene": seconds_per_scene,
            "projected_minutes": {str(n): n * seconds_per_scene / 60 for n in candidates},
            "time_cap_exceeded_by_every_candidate": not within_cap, "recommended_test_scenes": recommendation}


# ----------------------------------------------------------------------------- figures and report

def make_figures(output, examples, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    families = [f for f in FAMILIES if f"{f}_truth" in examples]
    if families:
        columns = ("camera (low)", "sonar max channel (standard)", "truth", "camera temporal", "sonar temporal",
                   "optical arbiter", "acoustic arbiter")
        fig, axes = plt.subplots(len(families), len(columns), figsize=(2.2 * len(columns), 2.3 * len(families)),
                                 squeeze=False)
        for r, family in enumerate(families):
            images = [np.clip(examples[f"{family}_camera"], 0, 1), examples[f"{family}_sonar"], examples[f"{family}_truth"],
                      examples[f"{family}_camera_temporal"], examples[f"{family}_sonar_temporal"],
                      examples[f"{family}_optical_arbiter"], examples[f"{family}_acoustic_arbiter"]]
            for col, image in enumerate(images):
                ax = axes[r, col]
                if col == 0:
                    ax.imshow(image, interpolation="nearest")
                elif col in (3, 4):
                    ax.imshow(image, cmap="tab10", vmin=0, vmax=9, interpolation="nearest")
                else:
                    ax.imshow(image, cmap="gray" if col == 1 else "viridis", vmin=0, vmax=1, interpolation="nearest")
                ax.set_xticks([])
                ax.set_yticks([])
                if r == 0:
                    ax.set_title(columns[col], fontsize=8)
            axes[r, 0].set_ylabel(family, fontsize=8)
        fig.suptitle("Stage 8.5 examples, test scene 0, frame 11 (temporal maps: 0 now, 1 before, 2 not yet, 3 outside "
                     "the box)", fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, .96))
        fig.savefig(output / "examples.png", dpi=110)
        plt.close(fig)
    by_id = {c["id"]: c for c in summary["contrasts"]}
    fig, axes = plt.subplots(1, len(PRIMARY_REGIONS), figsize=(4.2 * len(PRIMARY_REGIONS), 3.8))
    for ax, region in zip(axes, PRIMARY_REGIONS):
        grid = np.full((len(OPTICAL), len(ACOUSTIC)), np.nan)
        for i, o in enumerate(OPTICAL):
            for j, a in enumerate(ACOUSTIC):
                cid = ({"new_information": "P1_new_information", "sensing_vs_camera_memory": "P2_sensing_vs_camera_memory",
                        "camera_advantage": "P3_camera_advantage", "prior_only": "P4_prior_only"}[region]
                       if (o, a) == NOMINAL else f"S_grid_{region}_{o}_{a}")
                value = by_id[cid]["estimate"]
                grid[i, j] = np.nan if value is None else value
        bound = np.nanmax(np.abs(grid)) if np.isfinite(grid).any() else 1.
        image = ax.imshow(grid, cmap="coolwarm", vmin=-bound, vmax=bound)
        for i in range(len(OPTICAL)):
            for j in range(len(ACOUSTIC)):
                ax.text(j, i, "n/a" if np.isnan(grid[i, j]) else f"{grid[i, j]:+.3f}", ha="center", va="center", fontsize=8)
        ax.set_xticks(range(len(ACOUSTIC)))
        ax.set_xticklabels(ACOUSTIC, fontsize=8)
        ax.set_yticks(range(len(OPTICAL)))
        ax.set_yticklabels(OPTICAL, fontsize=8)
        ax.set_xlabel("acoustic condition")
        ax.set_ylabel("optical condition")
        ax.set_title(f"{region}\nacoustic - optical arbiter Brier", fontsize=9)
        fig.colorbar(image, ax=ax, shrink=.8)
    fig.tight_layout()
    fig.savefig(output / "condition_grid.png", dpi=110)
    plt.close(fig)
    brier = summary["brier"]
    fig, axes = plt.subplots(1, len(PRIMARY_REGIONS) + 1, figsize=(4 * (len(PRIMARY_REGIONS) + 1), 3.8))
    for ax, region in zip(axes, PRIMARY_REGIONS + ("both_now",)):
        for m, modality in enumerate(MODALITIES):
            conditions = OPTICAL if modality == "optical" else ACOUSTIC
            for g, system in enumerate(("network", "hybrid_broad", "arbiter")):
                values = [brier[region][modality][system][c] for c in conditions]
                x = np.arange(3) + (m * 3 + g - 2.5) * .12
                ax.bar(x, [np.nan if v is None else v for v in values], width=.12, label=f"{modality} {system}",
                       color=f"C{m * 3 + g}")
        ax.set_xticks(range(3))
        ax.set_xticklabels(["clean", "low / standard", "high / degraded"], fontsize=7)
        ax.set_title(region, fontsize=9)
        ax.set_ylabel("Brier")
    axes[0].legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(output / "region_brier.png", dpi=110)
    plt.close(fig)


def fmt_interval(c, digits=4):
    if c["low"] is None:
        return "n/a"
    return f"{c['estimate']:+.{digits}f} [{c['low']:+.{digits}f}, {c['high']:+.{digits}f}]"


def write_report(output, summary, settings, info):
    lines = [f"# Stage 8.5 report ({settings['mode']})", "",
             f"Scenes: {summary['scenes']}; device {info['device']}; protected files verified: "
             f"{info['protected'].get('verified_files')}.", "", "## Primary contrasts (acoustic - optical arbiter, nominal "
             f"pair optical {NOMINAL[0]}, acoustic {NOMINAL[1]}; ratio-of-sums Brier, scene bootstrap 95% intervals)", ""]
    for key in VERDICT_RULES:
        c = next(x for x in summary["contrasts"] if x["id"] == key)
        values = ["n/a" if v is None else f"{v:.4f}" for v in c["term_values"]]
        lines.append(f"- **{key}**: **{summary['verdicts'][key]}**, {fmt_interval(c)} (acoustic {values[0]}, optical "
                     f"{values[1]}; scenes with pixels {c['scenes_with_pixels']}/{c['scenes']})")
    lines += ["", f"Wording rule (frozen): {WORDING_RULE}", "",
              "No correction for multiplicity is applied. (PRIV.) marks privileged references.", "",
              "## All contrasts", "", "| id | role | estimate [95%] | terms | scenes with pixels |", "|---|---|---|---|---|"]
    for c in summary["contrasts"]:
        terms = ", ".join("n/a" if v is None else f"{v:.4f}" for v in c["term_values"])
        role = c["role"].split(":")[0]
        lines.append(f"| {c['id']} | {role} | {fmt_interval(c)} | {terms} | {c['scenes_with_pixels']}/{c['scenes']} |")
    lines += ["", "## Brier by region, modality, system and condition (ratio of sums)", ""]
    for region in list(REGIONS) + [f"both_now_object_{b}" for b in BANDS]:
        lines += [f"### {region}", "", "| modality | system | " + " | ".join(["condition 1", "condition 2", "condition 3"])
                  + " |", "|---|---|---|---|---|"]
        for modality in MODALITIES:
            conditions = OPTICAL if modality == "optical" else ACOUSTIC
            for system in SYSTEMS:
                row = summary["brier"][region][modality][system]
                label = f"{system} (PRIV.)" if system in PRIVILEGED else system
                lines.append(f"| {modality} | {label} | " + " | ".join(
                    f"{c}: {'n/a' if row[c] is None else format(row[c], '.4f')}" for c in conditions) + " |")
        lines.append("")
    lines += ["## Region shares (of all pixels inside the dilated box)", "",
              "| region | share | scenes with pixels | empty-scene share |", "|---|---|---|---|"]
    for region, s in summary["region_shares"].items():
        lines.append(f"| {region} | {s['share_of_all_box_pixels']:.4f} | {s['scenes_with_pixels']} | "
                     f"{s['empty_scene_share']:.3f} |")
    lines += ["", "Figures: examples.png, condition_grid.png, region_brier.png.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run, finish, verify

def run(output, mode):
    output = output.resolve()
    try:
        if output.relative_to(RESULTS_DIR) == Path("."):
            raise ValueError
    except ValueError:
        raise ValueError("output must be a folder under results/stage_8_5") from None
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
    log(f"Stage 8.5 evaluation -> {output} (mode={mode}, device={device}, attempt {attempt})", log_path)
    with get_context("spawn").Pool(WORKERS) as pool:
        started = time.time()
        context = evaluation_context(settings, pool, device)
        log(f"optical and acoustic systems, calibrations and references ready ({time.time() - started:.0f} s)", log_path)
        raw, digests, examples, seconds = evaluate(settings, context, log_path)
    np.savez_compressed(output / "examples.npz", **examples)
    write_json(output / "dataset_sha256.json", {"per_scene": digests,
                                                "all": hashlib.sha256("".join(digests).encode()).hexdigest()})
    write_json(output / "timing.json", {"evaluation_seconds": seconds, "seconds_per_scene": seconds / len(digests)})
    np.savez_compressed(output / "raw_metrics.npz", **raw)        # last: its presence marks a completed evaluation
    log(f"evaluation finished in {seconds:.0f} s", log_path)
    finish(output)


def finish(output):
    output = output.resolve()
    for name in ("protocol_used.json", "environment.json", "raw_metrics.npz", "examples.npz", "dataset_sha256.json"):
        if not (output / name).exists():
            raise FileNotFoundError(f"{name} is missing: the evaluation did not complete")
    if (output / "artifact_sha256.json").exists():
        raise FileExistsError("this run is already finished")
    settings = json.loads((output / "protocol_used.json").read_text())
    raw = dict(np.load(output / "raw_metrics.npz", allow_pickle=False))
    summary = summarize(raw, settings)
    write_json(output / "summary.json", summary)
    if settings["mode"] == "pilot":
        timing = json.loads((output / "timing.json").read_text())
        write_json(output / "pilot.json", pilot_recommendation(raw, settings, timing["seconds_per_scene"]))
    make_figures(output, dict(np.load(output / "examples.npz")), summary)
    try:
        protected = check_protected() if MANIFEST.exists() else {"verified_files": 0, "changed_files": []}
    except AssertionError as error:
        protected = {"verified_files": 0, "error": str(error)}
    info = {"device": json.loads((output / "environment.json").read_text())["device"], "protected": protected,
            "verdicts": summary["verdicts"]}
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", info)
    write_json(output / "artifact_sha256.json", {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*"))
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log",
                                                                                   ".DS_Store")})
    log(f"done: {summary['verdicts']}", output / "execution.log")


def scene_digest(settings, scene, context):
    opt_settings = {"test_seed": settings["test_seed"], "compositions_shapes_seed": settings["compositions_shapes_seed"],
                    "test_scenes": settings["test_scenes"]}
    _, _, _, frames, masks, truths, _, _, _ = optical_scene_arrays(opt_settings, scene, context["polygons"],
                                                                   context["held_out"])
    digest = hashlib.sha256(array_sha256(frames, masks, truths).encode())
    _, _, latents = acoustic_scene(settings["test_seed"], scene, context["polygons"], context["held_out"], CONFIG)
    sequences = [latent for f in FAMILIES for _, latent in latents[f]]
    rendered = context["pool"].map(render_test_sequence, [(latent, {"south": POSE}, {"south": list(ACOUSTIC)}, CONFIG)
                                                          for latent in sequences])
    for latent, r in zip(sequences, rendered):
        digest.update(r["sha256"].encode())
        digest.update(np.ascontiguousarray(latent.occupancy).tobytes())
    return digest.hexdigest()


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
    saved = json.loads((output / "dataset_sha256.json").read_text())["per_scene"]
    counts = {len(saved), *(len(raw[k]) for k in ("counts", "optical_sse", "acoustic_sse"))}
    if counts != {settings["test_scenes"]}:
        raise AssertionError(f"scene counts disagree: {sorted(counts)} vs {settings['test_scenes']} in the protocol")
    if summarize(raw, settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    if settings["mode"] == "pilot":
        timing = json.loads((output / "timing.json").read_text())
        if (json.loads(json.dumps(clean_json(pilot_recommendation(raw, settings, timing["seconds_per_scene"]))))
                != json.loads((output / "pilot.json").read_text())):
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
                for key in ("optical_sse", "acoustic_sse"):
                    old, new = raw[key][scene], arrays[key]
                    largest = max(largest, float(np.max(np.abs(new - old) / np.maximum(1., np.abs(old)))))
                if not np.array_equal(arrays["counts"], raw["counts"][scene]):
                    raise AssertionError(f"replay changes the pixel counts of scene {scene}")
                for key in ("optical_gate", "acoustic_gate", "optical_novelty", "acoustic_novelty"):
                    if not np.allclose(arrays[key], raw[key][scene], rtol=1e-9, atol=1e-12, equal_nan=True):
                        raise AssertionError(f"replay changes {key} in scene {scene}")
            else:
                digest = scene_digest(settings, scene, context)
            if digest != saved[scene]:
                raise AssertionError(f"test data of scene {scene} do not regenerate exactly")
    if largest > settings["replay"]["relative_tolerance"]:
        raise AssertionError(f"replay differs: {largest}")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True,
              "test_data_regenerated_scenes": settings["test_scenes"], "replay_scenes": replay,
              "replay_max_relative_difference": largest,
              "verdicts": json.loads((output / "summary.json").read_text())["verdicts"],
              "protected": check_protected() if MANIFEST.exists() else None}
    print(json.dumps(result, indent=1))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write-protocol", action="store_true")
    mode.add_argument("--snapshot-protected", action="store_true")
    mode.add_argument("--output", type=Path)
    mode.add_argument("--finish", type=Path)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    if args.write_protocol:
        write_protocol()
    elif args.snapshot_protected:
        snapshot_protected()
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
