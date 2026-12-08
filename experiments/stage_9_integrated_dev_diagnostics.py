"""Integrated Stages 9.3-9.8: PRIVILEGED development diagnostics on validation episodes. Never part of the pipeline.

Each diagnostic reads the TRUE scene of validation episodes (Stage 8.2's validation draws, imported by name), so it is
PRIVILEGED and is used for development decisions before the freeze only. No test scene, test metamer or test fault is
generated here, and nothing in experiments/stage_9_integrated.py imports this file. Outputs go to
research/stage_9_integrated/dev_diagnostics/<name>_<tag>.json with the code hashes and the calibration they ran with.

  truth-rank    the engine's final support plus the true hypothesis: where the truth ranks by the untempered camera and
                sonar log-likelihoods, the gaps, whether the support held it, the best hypothesis's error
  sonar-decomp  where the best other hypothesis gains sonar log-likelihood over the truth: the per-pixel difference by
                (truth region -> best region) transition and range band; its false-positive and false-negative pixels
                and centroid offset against the truth
  sonar-fit     how well the sonar tables describe real pings at the TRUE region codes: per ping SonarTable.fit_z and,
                per region (lit split by distance to the nearest observed pixel), the mean per-pixel excess
                log-likelihood (observed - expected); no hypothesis is involved

Usage: PYTHONPATH=src:. .venv/bin/python experiments/stage_9_integrated_dev_diagnostics.py <name> --tag <tag>
           [--first 0] [--count 16] [--calibration results/stage_9_integrated/<calibration run>]
"""
import argparse
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import experiments.stage_9_integrated as runner
from experiments.stage_7_2 import clean_json, sha, write_json
from src.underwater_sonar_perception import REGION_NAMES
from src.underwater_world_belief import Belief, crop, dilate
from src.underwater_world_sensors import intensity_bins

OUTPUT_DIR = ROOT / "research" / "stage_9_integrated" / "dev_diagnostics"
CODE = runner.ENGINE_CODE if hasattr(runner, "ENGINE_CODE") else runner.ANALYSIS_CODE[:4]
NEAR = 2                      # lit pixels within this Chebyshev distance of an observed pixel are "lit_near"


SHAPES = {}


def episode(i):
    if "validation" not in SHAPES:
        SHAPES["validation"] = runner.experience()[1]
    validation_shapes = SHAPES["validation"]
    frames, masks, features, occupancy, regions, _, positions = runner.joint_episode_task(
        (runner.VALIDATION_SEED_8_2, i, validation_shapes[i]))
    crops = [crop(occupancy[t]) for t in range(runner.T)]
    shape0 = crops[0][0]
    if not all(np.array_equal(c[0], shape0) for c in crops):
        raise AssertionError(f"validation episode {i}: the object's crop changes between frames")
    true_pos = np.array([[c[1], c[2]] for c in crops], dtype=np.int64)
    return {"frames": frames, "masks": masks, "features": features, "occupancy": occupancy, "regions": regions,
            "positions": positions, "shape": shape0, "true_pos": true_pos}


def run_engine(sensors, cal, trunk, ep, protocol):
    camera, sonar = runner.CALIBRATION_PROTOCOLS[protocol]
    obs = runner.observations(ep["frames"], ep["masks"], ep["features"])
    passes = runner.trunk_passes(trunk, {protocol: (ep["frames"], ep["masks"], ep["features"], camera, sonar)})
    belief = Belief(sensors, cal, {"arbitration": "off"})
    runner.stream(belief, obs, passes, protocol, camera, sonar)
    return belief, obs


def with_truth(belief, obs, ep):
    """Adds the true hypothesis (if absent) and scores every row; returns (truth row, held before)."""
    key_shape = (ep["shape"].shape, np.packbits(ep["shape"]).tobytes())
    held = key_shape in belief.shape_index and \
        (belief.shape_index[key_shape], ep["true_pos"].tobytes()) in belief.hyp_index
    belief.add([ep["shape"]], [ep["true_pos"]], [0.])
    row = belief.hyp_index[(belief.shape_index[key_shape], ep["true_pos"].tobytes())]
    belief._score(np.arange(len(belief.hyp_shape)), obs)
    return row, held


def untempered(belief, obs, cal, which):
    keep = belief.cal
    belief.cal = {**cal, "tau_camera": 1. if which == "camera" else np.inf,
                  "tau_sonar": 1. if which == "sonar" else np.inf}
    try:
        lw = belief.log_weights(obs)
    finally:
        belief.cal = keep
    return lw - belief.hyp_prior - belief.hyp_inherit


def occupancy_of(belief, row):
    return np.stack([belief.occupancy([row], t)[0] for t in range(runner.T)])


def truth_rank(args, cal, sensors, trunk):
    rows = []
    for i in range(args.first, args.first + args.count):
        ep = episode(i)
        region = runner.box_of(ep["positions"], ep["masks"])
        for protocol, (camera, sonar) in runner.CALIBRATION_PROTOCOLS.items():
            belief, obs = run_engine(sensors, cal, trunk, ep, protocol)
            maps = belief.occupancy_maps(obs)
            entry = {"episode": i, "protocol": protocol, "support": int(len(belief.hyp_shape)),
                     "log_score": runner.log_score(maps, ep["occupancy"], region),
                     "box_brier": float(((maps - ep["occupancy"]) ** 2)[region].mean())}
            truth, entry["truth_in_support"] = with_truth(belief, obs, ep)
            others = np.array([k for k in range(len(belief.hyp_shape)) if k != truth], dtype=np.int64)
            for which, on in (("camera", camera.any()), ("sonar", sonar.any())):
                if not on or not len(others):
                    continue
                ll = untempered(belief, obs, cal, which)
                best = int(others[np.argmax(ll[others])])
                entry[which] = {"truth_rank": int((ll[others] > ll[truth]).sum()),
                                "best_minus_truth_nats": float(ll[best] - ll[truth]),
                                "best_box_error": float((occupancy_of(belief, best) != ep["occupancy"])[region].mean())}
            rows.append(entry)
    summary = {}
    for protocol in runner.CALIBRATION_PROTOCOLS:
        sel = [e for e in rows if e["protocol"] == protocol]
        s = {"episodes": len(sel), "truth_in_support_share": float(np.mean([e["truth_in_support"] for e in sel])),
             "mean_log_score": float(np.mean([e["log_score"] for e in sel])),
             "mean_box_brier": float(np.mean([e["box_brier"] for e in sel]))}
        for which in ("camera", "sonar"):
            got = [e[which] for e in sel if which in e]
            if got:
                gaps = [g["best_minus_truth_nats"] for g in got]
                s[which] = {"truth_ranked_first_share": float(np.mean([g["truth_rank"] == 0 for g in got])),
                            "median_truth_rank": float(np.median([g["truth_rank"] for g in got])),
                            "median_best_minus_truth_nats": float(np.median(gaps)),
                            "share_best_beats_truth_by_over_10_nats": float(np.mean([g > 10 for g in gaps])),
                            "mean_best_box_error": float(np.mean([g["best_box_error"] for g in got]))}
        summary[protocol] = s
    return {"summary": summary, "episodes": rows}


def sonar_decomp(args, cal, sensors, trunk):
    names = list(REGION_NAMES)
    out = {}
    for protocol in ("sonar_only", "joint"):
        acc = {"transitions": {}, "by_band": {}, "gap": [], "fp": [], "fn": [], "offset": [], "only_truth": 0}
        for i in range(args.first, args.first + args.count):
            ep = episode(i)
            belief, obs = run_engine(sensors, cal, trunk, ep, protocol)
            truth, _ = with_truth(belief, obs, ep)
            ll = untempered(belief, obs, cal, "sonar")
            others = np.array([k for k in range(len(belief.hyp_shape)) if k != truth], dtype=np.int64)
            if not len(others):                 # the support held the truth alone: nothing to decompose
                acc["only_truth"] += 1
                continue
            best = int(others[np.argmax(ll[others])])
            acc["gap"].append(float(ll[best] - ll[truth]))
            fp = fn = 0
            offsets = []
            for t in belief.sonar_pings:
                engine = belief.sensors["engines"][obs.poses[t]]
                occ = np.stack([belief.occupancy([truth], t)[0], belief.occupancy([best], t)[0]])
                codes = engine.regions(occ).reshape(2, -1)
                m = belief.matrices[t]
                diff = m[np.arange(m.shape[0]), codes[1]] - m[np.arange(m.shape[0]), codes[0]]
                band = engine.band.ravel()
                for a in range(len(names)):
                    for b in range(len(names)):
                        sel = (codes[0] == a) & (codes[1] == b) & (a != b)
                        if not sel.any():
                            continue
                        k = f"{names[a]}->{names[b]}"
                        acc["transitions"].setdefault(k, [0., 0])
                        acc["transitions"][k][0] += float(diff[sel].sum())
                        acc["transitions"][k][1] += int(sel.sum())
                        for bb in np.unique(band[sel]):
                            kb = f"{k} band{int(bb)}"
                            acc["by_band"].setdefault(kb, [0., 0])
                            acc["by_band"][kb][0] += float(diff[sel & (band == bb)].sum())
                            acc["by_band"][kb][1] += int((sel & (band == bb)).sum())
                fp += int((occ[1] & ~occ[0]).sum())
                fn += int((occ[0] & ~occ[1]).sum())
                offsets.append(np.argwhere(occ[1]).mean(0) - np.argwhere(occ[0]).mean(0))
            acc["fp"].append(fp / len(belief.sonar_pings))
            acc["fn"].append(fn / len(belief.sonar_pings))
            acc["offset"].append(np.mean(offsets, 0).tolist())
        offsets = np.array(acc["offset"])
        out[protocol] = {
            "episodes_decomposed": len(acc["gap"]), "episodes_support_only_truth": acc["only_truth"],
            "median_best_minus_truth_nats": float(np.median(acc["gap"])),
            "mean_false_positive_pixels_per_frame": float(np.mean(acc["fp"])),
            "mean_false_negative_pixels_per_frame": float(np.mean(acc["fn"])),
            "centroid_offset_rows_cols": {"mean": offsets.mean(0).tolist(), "per_episode": offsets.tolist(),
                                          "share_rows_positive": float(np.mean(offsets[:, 0] > 0)),
                                          "share_cols_positive": float(np.mean(offsets[:, 1] > 0))},
            "transitions": {k: {"nats": v[0], "pixel_pings": v[1], "nats_per_pixel": v[0] / v[1]}
                            for k, v in sorted(acc["transitions"].items(), key=lambda kv: -kv[1][0])},
            "by_band_top": {k: {"nats": v[0], "pixel_pings": v[1]}
                            for k, v in sorted(acc["by_band"].items(), key=lambda kv: -kv[1][0])[:16]}}
    return out


def sonar_fit(args, cal, sensors, trunk):
    del cal, trunk
    engine, table = sensors["engines"]["south"], sensors["tables"]["south"]
    band = engine.band
    groups = list(REGION_NAMES[1:]) + ["lit_near", "lit_far"]
    totals = {g: [0., 0., 0., 0] for g in groups}          # observed ll, expected ll, variance, pixel-pings
    z = []
    for i in range(args.first, args.first + args.count):
        ep = episode(i)
        codes = engine.regions(ep["occupancy"])
        if not np.array_equal(codes, ep["regions"]):
            raise AssertionError(f"validation episode {i}: the engine's region codes differ from the rendered truth's")
        bins = intensity_bins(ep["features"])
        for t in range(runner.T):
            z.append(table.fit_z(band, codes[t], bins[t]))
            log_p = table.log_p[band.ravel(), codes[t].ravel()]                  # [pixels, bins]
            p = np.exp(log_p)
            ll = log_p[np.arange(log_p.shape[0]), bins[t].ravel()]
            mean = (p * log_p).sum(1)
            var = (p * log_p ** 2).sum(1) - mean ** 2
            near = dilate(codes[t] == REGION_NAMES.index("observed"), NEAR).ravel()
            flat = codes[t].ravel()
            for g in groups:
                if g == "lit_near":
                    sel = (flat == REGION_NAMES.index("lit")) & near
                elif g == "lit_far":
                    sel = (flat == REGION_NAMES.index("lit")) & ~near
                else:
                    sel = flat == REGION_NAMES.index(g)
                totals[g][0] += float(ll[sel].sum())
                totals[g][1] += float(mean[sel].sum())
                totals[g][2] += float(var[sel].sum())
                totals[g][3] += int(sel.sum())
    z = np.array(z)
    return {"pings": int(len(z)), "fit_z": {"mean": float(z.mean()), "median": float(np.median(z)),
                                            "share_below_minus_3": float(np.mean(z < -3)),
                                            "share_above_3": float(np.mean(z > 3))},
            "by_region": {g: {"pixel_pings": v[3],
                              "mean_excess_nats_per_pixel": (v[0] - v[1]) / v[3] if v[3] else None,
                              "z_independent": (v[0] - v[1]) / np.sqrt(v[2]) if v[2] > 0 else None}
                          for g, v in totals.items()},
            "lit_near_distance": NEAR}


DIAGNOSTICS = {"truth-rank": truth_rank, "sonar-decomp": sonar_decomp, "sonar-fit": sonar_fit}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", choices=sorted(DIAGNOSTICS))
    parser.add_argument("--tag", required=True)
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--count", type=int, default=16)
    parser.add_argument("--calibration", default=runner.CALIBRATION_RUN)
    args = parser.parse_args()
    path = OUTPUT_DIR / f"{args.name}_{args.tag}.json"
    if path.exists():
        raise FileExistsError(f"{path} exists")
    cal, sensors, record = runner.load_calibration(args.calibration)
    trunk = runner.load_trunk(ROOT / record["trunk_checkpoint"], "cpu")[0]
    began = time.time()
    result = DIAGNOSTICS[args.name](args, cal, sensors, trunk)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    write_json(path, clean_json({
        "diagnostic": args.name, "label": "PRIVILEGED development diagnostic (validation episodes; reads the truth)",
        "episodes": {"draws": "Stage 8.2's validation draws (VALIDATION_SEED_8_2, by name)", "first": args.first,
                     "count": args.count},
        "calibration_run": args.calibration, "calibration_chosen": record["chosen"],
        "code_sha256": {name: sha(ROOT / name) for name in CODE + ("experiments/stage_9_integrated.py",)},
        "script_sha256": sha(Path(__file__)), "seconds": time.time() - began, "result": result}))
    print(json.dumps(clean_json(result.get("summary", result)), indent=1)[:6000])


if __name__ == "__main__":
    main()
