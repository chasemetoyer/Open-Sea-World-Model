"""Stage 10: write the frozen protocol, once, after the development pilot and the independent code review and before
the sealed sets are downloaded.

It assembles research/stage_10/protocol.json from fixed decisions (DECISIONS.md D12-D13, PROTOCOL.md) and from small
development summaries already on the Mac (the sweep, the pilot, the fish-development check, the model digests), and
writes research/stage_10/protocol_sha256.txt. Nothing here reads sensor data.

  PYTHONPATH=src:. .venv/bin/python experiments/stage_10_freeze.py            (prints the protocol; writes nothing)
  PYTHONPATH=src:. .venv/bin/python experiments/stage_10_freeze.py --freeze   (writes it; refuses if it exists)
"""
import argparse
import datetime
import hashlib
import json

from src import realsea_data as D
import experiments.stage_10 as s10
import experiments.stage_10_confirm as confirm
import experiments.stage_10_eval as ev
import experiments.stage_10_run as run

PILOT = "pilot_v2"          # the pilot after the review's fixes (pilot v1, before them, is kept and disclosed: D14)
FISH_REFIT = "refit_heldout"   # D14: the fish check rerun with the lens refit on the D1 held-out part's paired boxes
SWEEP = "sweep_d12_v2"         # D14: the D12 sweep rerun on the code after the review's fixes (sweep_d12.json is kept)
OFFSET_SHIFTS_S = (-1.0, -0.5, -0.25, 0.25, 0.5, 1.0)
CHUNK_S = 100.0
EFFECT_FLOOR = 0.002
PRIMARIES = (      # D13 section 5; a and b are read from run.CONTRASTS, so the code and the protocol cannot differ
    {"name": "P2", "contrast": "P2_camera_to_sonar_matched_vs_mismatched", "dives": "measured",
     "secondary_strata": ["assumed", "all"],
     "question": "Does the true camera stream predict the withheld sonar better than a mismatched camera stream?",
     "labels": {"positive": "the true camera stream improves the prediction of the withheld sonar",
                "negative": "the true camera stream worsens the prediction of the withheld sonar"}},
    {"name": "P3-sonar", "contrast": "P3_sonar_retention_full_vs_no_memory_2s", "dives": "all",
     "secondary_strata": ["measured", "assumed"],
     "question": "After 2 s without the sonar (the camera still arriving), does the engine with memory predict the next "
                 "ping better than the same engine without memory?",
     "labels": {"positive": "memory improves the first ping after a 2-s sonar dropout",
                "negative": "memory worsens the first ping after a 2-s sonar dropout"}},
    {"name": "P3-camera", "contrast": "P3_camera_retention_full_vs_no_memory_2s", "dives": "all",
     "secondary_strata": ["measured", "assumed"],
     "question": "After 2 s without the camera (the sonar still arriving), does the engine with memory predict the next "
                 "frame better than the same engine without memory?",
     "labels": {"positive": "memory improves the first frame after a 2-s camera dropout",
                "negative": "memory worsens the first frame after a 2-s camera dropout"}},
    {"name": "P4-sonar", "contrast": "P4_revision_vs_fresh_sonar", "dives": "measured",
     "secondary_strata": ["assumed", "all"],
     "question": "Does the continuously revised belief forecast the sonar over the next 2 s better than a belief built "
                 "fresh from the latest ping and frame?",
     "labels": {"positive": "revision forecasts the sonar better than fresh inference",
                "negative": "fresh inference forecasts the sonar better than revision"}},
    {"name": "P4-camera", "contrast": "P4_revision_vs_fresh_camera", "dives": "measured",
     "secondary_strata": ["assumed", "all"],
     "question": "Does the continuously revised belief forecast the camera over the next 2 s better than a belief "
                 "built fresh from the latest ping and frame?",
     "labels": {"positive": "revision forecasts the camera better than fresh inference",
                "negative": "fresh inference forecasts the camera better than revision"}},
)
MODEL_FILES = ("emissions_v2.json", "link_v1.json")
DEMO_RULE = ["among the measured-sync test clips in the low-motion stratum, from the confirmatory per-clip tables:",
             "camera_to_sonar: the largest camera->sonar gain (P2's matched minus mismatched, for the clip)",
             "sonar_to_camera_exploratory: the largest sonar->camera gain (P1, not validated)",
             "failure_camera_to_sonar: the most negative camera->sonar gain"]
DISCLOSURES = [
    "D1: the fish-development dive is split into a fitting part, a 30-s guard and a held-out development part.",
    "D6: 5-s clips inside runs replace 10-s clips cut from released segments.",
    "D10-D11: A1 failed its calibration check; A2/C2 are three-class latent emission models.",
    "The camera uses the fixed texture measurement with the C2 emission model; DINOv2 is not used.",
    "No separate arbitration module; no conflict-detection AUROC is claimed.",
    "P1 (sonar->camera) is unavailable as a primary: the camera events failed the fish validity check (D12).",
    "D4: ego-translation is measured, not corrected; every representation is sensor-relative.",
    "D13 addendum: the offset shift moves the camera stream only; the compass stays on its sonar-registered timeline.",
    "The engine uses the released lens model, fitted partly on the fish-test dive (none of the six general test dives).",
    "Stage 9: the known training-verification discrepancy and the permanent historical Stage 9.1 seed-scan failure.",
    "D14: an independent pre-freeze code review (23 findings) was addressed before the freeze; the development pilot "
    "was re-run after the fixes (pilot v2), and pilot v1 is kept.",
    "D14 (review finding 1): every probe copy holds the vehicle pitch at its probe-time value; before the fix, delivered "
    "camera frames carried the masked sonar's later pitch readings, or the partner's.",
    "D14: adjacent clips share the engine's state, and a clip's last probe scores across the 1-s guard; each primary is "
    "also reported with a run-level block bootstrap.",
    "D14: D4 called low motion the primary stratum; the primaries pool both motion strata (D13), and the low and high "
    "strata are reported as secondary strata.",
    "The 99%-defined rule cannot fire for these contrasts; per-dive intervals are given only for dives with at least 5 "
    "clips.",
    "Withheld events are predicted with their recorded sensor settings (sonar mode, gain and range; camera tilt), "
    "identically in every arm.",
    "The demonstration's sign-in lockout is global: 20 failed sign-ins within 60 s refuse everyone for up to a minute.",
    "Development only: the D1 dive's pings are assigned to its parts by the dive's median sync lag, and the development "
    "launches before the review gathered results without returned exceptions (none failed).",
    "D14: the D1 fitting part holds no camera-sonar matched fish box, so the lens refit uses the held-out part's "
    "simultaneous boxes (as pilot v1 did) and the held-out checks under the refit lens are in-sample; the refit never "
    "sees the fish-test dive.",
    "D14: a development numerics check ran on 8 Modal containers; all presented the same CPU flags (AVX2, FMA, no "
    "AVX-512, no CPU model) and gave identical numpy results, so it observed one hardware presentation and does not "
    "show stability across CPU types. Confirmatory job reports record each container's CPU flags and numpy features, "
    "and a verification difference is reported with its size.",
    "D14: the vehicle pitch with which withheld events were predicted was each event's own reading before the review's "
    "fix, in every probe arm; the D12 structure-prior sweep ran on that code and was rerun on the fixed code "
    "(sweep_d12_v2), whose pre-registered choice the protocol uses.",
    "The one-step ('next') measure predicts each incoming ping or frame with that event's own recorded settings, its "
    "pitch reading included, identically in every condition; no stream is masked there, and it is not a primary.",
    "The engine's unresolved flag (top-two weight ratio below 2) is shown at each step of the demonstration; the "
    "evaluation does not aggregate it.",
    "D14: after pilot v2, the Modal image pins BLAS and OpenMP to one thread, so the confirmatory run and its "
    "verification share one summation order; the pilot ran without the pin.",
]


def _sha_text(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _prefix_record(path):
    """The decision log as it stands at the freeze. Later decisions are appended after these bytes, so the SHA-256 of the
    file's first `bytes` bytes must stay equal to `sha256`."""
    data = path.read_bytes()
    return {"path": f"research/stage_10/{path.name}", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "rule": "later decisions are appended after these bytes; the first `bytes` bytes are never edited"}


def chosen_prior(sweep):
    """D12 step 4: the sweep setting (not the grid) with the largest summed objective."""
    scored = [(entry["objective_bits"], int(k)) for k, entry in sweep["by_setting"].items() if int(k) >= 0]
    best = max(scored)[1]
    setting = sweep["settings"][best]
    return best, {"q_out_scale": setting["q_out_scale"], "q_out_scale_camera": setting["q_out_scale"],
                  "q_in": setting["q_in"], "q_in_camera": setting["q_in"]}


def build():
    dev = s10.RESEARCH / "dev"
    sweep = json.loads((dev / f"{SWEEP}.json").read_text())
    pilot_path, fish_path = dev / f"{PILOT}.json", dev / f"fish_d1_{PILOT}.json"
    refit_path = dev / f"fish_d1_{FISH_REFIT}.json"
    pilot = json.loads(pilot_path.read_text())
    fish = json.loads(refit_path.read_text())
    if not fish.get("lens_refit"):
        raise SystemExit(f"{refit_path.name} has no lens refit")
    digests = json.loads((dev / "model_digests.json").read_text())
    best, prior = chosen_prior(sweep)
    ran = {k: v for k, v in pilot["structure_prior"].items() if k != "sweep_setting"}
    if ran != prior or pilot["structure_prior"]["sweep_setting"] != best:
        raise SystemExit(f"the pilot ran with {pilot['structure_prior']}, not the sweep's choice {best} {prior}")
    if pilot.get("failed_jobs"):
        raise SystemExit(f"the pilot has failed jobs: {pilot['failed_jobs']}")
    compute = pilot["compute"]
    shifted = [v["per_recorded_second"] for k, v in compute.items() if k.startswith("all@")]
    primaries = []
    for p in PRIMARIES:
        a, b = run.CONTRASTS[p["contrast"]]
        primaries.append({**p, "a": list(a), "b": list(b), "floor": EFFECT_FLOOR})
    meta = json.loads((s10.RESEARCH / "sovis_metadata.json").read_text())
    return {
        "stage": "10.1-10.3", "frozen_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "dataset": {"repo": meta["repo"], "revision": meta["revision"], "commit": meta["commit"],
                    "license": "CC BY-SA 4.0"},
        "partitions": {"training": list(D.TRAINING), "validation": list(D.VALIDATION),
                       "fish_development": list(D.FISH_DEVELOPMENT), "sealed_measured": list(D.SEALED_MEASURED),
                       "sealed_assumed": list(D.SEALED_ASSUMED), "sealed_fish": list(D.SEALED_FISH)},
        "measurement": {"sonar_event": D.SONAR_EVENT, "camera_event": D.CAMERA_EVENT,
                        "sector_edges_deg": D.SECTOR_EDGES.tolist(), "range_edges_m": D.RANGE_EDGES.tolist(),
                        "bands": D.N_BANDS, "lens_in_engine": D.LENS},
        "units": {"clip_s": ev.CLIP_S, "guard_s": ev.GUARD_S, "burn_in_s": ev.BURN_IN_S,
                  "run_camera_gap_s": ev.RUN_CAMERA_GAP_S, "run_ping_gap_s": ev.RUN_PING_GAP_S,
                  "probe_every_s": ev.PROBE_EVERY_S, "probe_horizon_s": ev.PROBE_HORIZON_S,
                  "horizon_bins_s": list(ev.HORIZON_BINS), "first_after_s": list(ev.MASK_LENGTHS),
                  "first_after_slack_s": ev.FIRST_AFTER_SLACK_S, "compass_lag_s": ev.COMPASS_LAG_S},
        "structure_prior": prior, "structure_prior_sweep_setting": best,
        "plan": {k: list(v) for k, v in run.PLAN.items()}, "shift_plan": {k: list(v) for k, v in run.SHIFT_PLAN.items()},
        "partners": {"pool": list(confirm.GENERAL_TEST), "seed": "PARTNER_SEED_10",
                     "same_dive_exclusion_s": ev.PARTNER_EXCLUSION_S},
        "primaries": primaries, "effect_floor_bits_per_cell": EFFECT_FLOOR,
        "unavailable_primaries": {"P1": "sonar->camera: the camera events failed the fish validity check (D12)"},
        "verdict_rule": "Stage 9's: a directional label needs a 95% interval excluding 0 and |estimate| >= the floor; "
                        "fewer than 99% of replicates defined is undefined",
        "bootstrap": {"replicates": confirm.REPLICATES, "seed": "BOOTSTRAP_SEED_10", "stratified_by": "dive",
                      "unit": "5-s clip", "defined_share": confirm.DEFINED_SHARE,
                      "order": list(confirm.BOOTSTRAP_ORDER), "per_dive": "each contrast's per-dive intervals "
                      "are drawn right after its pooled interval, from the same stream, for dives with at least "
                      f"{run.MIN_DIVE_CLIPS} clips", "run_blocks": "the run-level sensitivity analysis resamples "
                      "each dive's runs (all clips of a run together) instead of its clips"},
        "offset_shifts_s": list(OFFSET_SHIFTS_S), "chunk_s": CHUNK_S,
        "compute_s_per_recorded_s": {"all": compute["all"]["per_recorded_second"],
                                     "shift": max(shifted) if shifted else None},
        "lens_refit_D1": fish["lens_refit"], "lens_refit_D1_rows": fish["lens_refit_rows"],
        "fish": {"gap_strata": [[lo, None if hi == float("inf") else hi, label] for lo, hi, label in
                                confirm.GAP_STRATA], "lenses": ["released", "refit_D1"],
                 "join": "(session, sonar_ping_id), never by timestamp"},
        "demo": {"rule": DEMO_RULE, "seed": "DEMO_SEED_10", "context_s": 2.0},
        "model_files_sha256": {name: digests[name]["sha256"] for name in MODEL_FILES},
        "analysis_code_sha256": {name: _sha_text(s10.ROOT / name) for name in confirm.ANALYSIS_CODE},
        "inputs_sha256": {f"research/stage_10/dev/{PILOT}.json": _sha_text(pilot_path),
                          f"research/stage_10/dev/fish_d1_{PILOT}.json": _sha_text(fish_path),
                          f"research/stage_10/dev/fish_d1_{FISH_REFIT}.json": _sha_text(refit_path),
                          "research/stage_10/dev/pilot_v1.json": _sha_text(dev / "pilot_v1.json"),
                          "research/stage_10/dev/fish_d1.json": _sha_text(dev / "fish_d1.json"),
                          "research/stage_10/dev/sweep_d12.json": _sha_text(dev / "sweep_d12.json"),
                          f"research/stage_10/dev/{SWEEP}.json": _sha_text(dev / f"{SWEEP}.json"),
                          "research/stage_10/protected_sha256_before_stage_10.json":
                              _sha_text(s10.RESEARCH / "protected_sha256_before_stage_10.json"),
                          "research/stage_10/PROTOCOL.md": _sha_text(s10.RESEARCH / "PROTOCOL.md")},
        "decisions_at_freeze": _prefix_record(s10.RESEARCH / "DECISIONS.md"),
        "disclosures": DISCLOSURES,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    proto = build()
    text = json.dumps(proto, indent=1)
    if not args.freeze:
        print(text)
        return
    path, digest_path = s10.RESEARCH / "protocol.json", s10.RESEARCH / "protocol_sha256.txt"
    if path.exists() or digest_path.exists():
        raise SystemExit("the protocol was frozen already; it is never overwritten")
    path.write_text(text + "\n")
    digest = _sha_text(path)
    digest_path.write_text(f"{digest}  protocol.json\n")
    print("frozen:", digest)


if __name__ == "__main__":
    main()
