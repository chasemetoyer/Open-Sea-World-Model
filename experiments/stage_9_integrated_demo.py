"""Integrated Stages 9.3-9.8: an end-to-end demonstration of the final engine on smoke seeds (never the pilot's or the
test's seeds).

One camera metamer pair and one sonar metamer pair from the smoke metamer seeds. For each, the member the committed
belief disfavours is shown (picked with the evaluator's truth, for display only):
1. perception and hypotheses: the engine commits with one sensor over every frame
2. prediction: the committed belief predicts the other sensor (the sonar's expected intensity bin, or the camera's
   object pixels where the camera sees)
3. verification: the other sensor's frames arrive one per step, and the surprise (unweighted, and as weighted by the
   learned arbitration) measures the discrepancy
4. belief revision: the revised belief, the change, and the lineage of the committed support (kept, edited or
   replaced)
Then, on the camera-wrong member:
5. imagination: from frames 0-8 (both sensors), the hypotheses' forecast of frames 9-11 against persistence
6. active exploration: the camera for frames 0-2 only and one ping per frame from the pose a policy picks; expected
   information gain (eig) against south, round robin and random, at the same budget of one ping per frame
The truths, the Brier scores and the choice of member read the evaluator's latent scene (PRIVILEGED); the engine never
does. Single process, on the CPU.

Usage, from the repository root:
  .venv/bin/python experiments/stage_9_integrated_demo.py --output results/stage_9_integrated/<demo run>
"""
import argparse
import json
from multiprocessing import get_context
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import experiments.stage_9_integrated as runner  # noqa: E402
from experiments.stage_7_2 import clean_json, log, sha, write_json  # noqa: E402
from experiments.stage_8_4_train import experience  # noqa: E402
from experiments.stage_9_1 import metamer_task  # noqa: E402
from src.underwater_world_belief import Belief  # noqa: E402
from src.underwater_world_sensors import intensity_bins  # noqa: E402

T = runner.T
NOW = runner.FORECAST_NOW
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
POLICY_COLORS = {"eig": "#257de0", "south": "#f47230", "round_robin": "#00b894", "random": "#f2a600"}
POSE_COLORS = {"south": "#f47230", "west": "#ee7fac", "northeast": "#008a17"}   # south as the south policy


def engine():
    """The final engine (the engine trunk and the calibration the test uses), checked against the current code."""
    trunk_path = runner.final_checkpoints()[0]
    record = json.loads((ROOT / runner.CALIBRATION_RUN / "calibration.json").read_text())
    if record.get("engine_code_sha256") != {name: sha(ROOT / name) for name in runner.ENGINE_CODE}:
        raise AssertionError("the calibration was fitted with other engine code")
    if record["trunk_checkpoint"] != trunk_path or record["trunk_checkpoint_sha256"] != sha(ROOT / trunk_path):
        raise AssertionError("the calibration was fitted with another trunk")
    runner.sequence_init(runner.CALIBRATION_RUN, trunk_path)
    return trunk_path


def new_belief():
    return Belief(runner.SEQ_WORKER["sensors"], runner.SEQ_WORKER["cal"])


def commit_reveal(public, first):
    """Commit with `first` over every frame, then the other sensor's frames arrive one per step (the runner's metamer
    protocol). Public inputs only."""
    obs = runner.observations(public["frames"], public["masks"], public["features"])
    one = (runner.ON, runner.OFF) if first == "camera" else (runner.OFF, runner.ON)
    encodings = {"commit": (public["frames"], public["masks"], public["features"], *one)}
    for k in range(T):
        reveal = (runner.ON, runner.first(k + 1)) if first == "camera" else (runner.first(k + 1), runner.ON)
        encodings[f"reveal{k}"] = (public["frames"], public["masks"], public["features"], *reveal)
    passes = runner.trunk_passes(runner.SEQ_WORKER["trunk"], encodings)
    belief = new_belief()
    for t in range(T):
        belief.observe(obs, [(first, t)], runner.trunk_view(passes, "commit", t))
    committed = belief.fork()
    _, weights = committed.top_rows(obs, 3)
    belief.mark_lineage()
    second = "sonar" if first == "camera" else "camera"
    records, lineage = [], []
    for k in range(T):
        records.append(belief.observe(obs, [(second, k)], runner.trunk_view(passes, f"reveal{k}", T - 1)))
        lineage.append(belief.lineage_trace(obs))
    return {"obs": obs, "public": public, "committed": committed, "commit_maps": committed.occupancy_maps(obs),
            "revised_maps": belief.occupancy_maps(obs), "records": records, "lineage": lineage, "second": second,
            "top_weights": [float(w) for w in weights], "hypotheses_committed": int(len(committed.hyp_shape)),
            "reliability": {f"{s}_{t}": float(r) for (s, t), r in sorted(belief.reliability.items()) if s == second}}


def predicted_and_actual(run, k):
    """The committed belief's prediction of the other sensor at frame k, and what arrived (public)."""
    obs, committed = run["obs"], run["committed"]
    if run["second"] == "sonar":
        distribution = committed.forecast(obs, [k], T - 1)["sonar"]["south"][0]          # [64, 64, bins]
        expected = (distribution * np.arange(distribution.shape[-1])).sum(-1)
        actual = intensity_bins(run["public"]["features"])[k].astype(np.float64)
        return expected, actual, "predicted sonar (expected bin)", "actual sonar (bin)"
    valid = run["public"]["masks"][k]
    predicted = committed.occupancy_map(obs, k) * valid                                   # object where the camera sees
    frame = np.asarray(run["public"]["frames"][k], dtype=np.float64).copy()
    frame[~valid] = .5
    return predicted, frame, "predicted camera (object pixels)", "actual camera (strip grey)"


def imagination(public):
    """Both sensors through frame NOW, then the hypotheses' forecast of the frames after it (and persistence)."""
    obs = runner.observations(public["frames"], public["masks"], public["features"])
    passes = runner.trunk_passes(runner.SEQ_WORKER["trunk"],
                                 {"both": (public["frames"], public["masks"], public["features"], runner.ON,
                                           runner.ON)})
    belief = new_belief()
    runner.stream(belief, obs, passes, "both", runner.ON, runner.ON, frames=range(NOW + 1))
    future = range(NOW + 1, T)
    rows, weights = belief.top_rows(obs, 3)
    return {"forecast": belief.forecast(obs, future, NOW), "persistence": belief.forecast(obs, future, NOW, frozen=True),
            "top": [belief.occupancy(np.array([r]), T - 1)[0] for r in rows], "top_weights": [float(w) for w in weights],
            "hypotheses": int(len(belief.hyp_shape))}


def active(public):
    """The camera for frames 0-2 only, one ping per frame from each policy's pose (the runner's camera_first3
    protocol)."""
    passes = runner.trunk_passes(runner.SEQ_WORKER["trunk"],
                                 {"camera_first3_only": (public["frames"]["low"], public["masks"]["low"],
                                                         public["features"]["standard"], runner.first(3),
                                                         runner.OFF)})
    return {policy: runner.active_run(public, passes, policy, protocol="camera_first3") for policy in runner.POLICIES}


def brier(maps, truth, region):
    return float(((np.asarray(maps, dtype=np.float64) - truth) ** 2)[region].mean()) if region.any() else None


def style(ax, title):
    from matplotlib.ticker import MaxNLocator
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_title(title, fontsize=7, color=TEXT)
    ax.tick_params(labelsize=7, colors=MUTED, labelcolor=TEXT)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.grid(color=GRID, linewidth=.6)
    ax.set_axisbelow(True)


def image(ax, picture, title, cmap="Blues", low=0, high=1):
    if picture.ndim == 3:
        ax.imshow(np.clip(picture, 0, 1))
    else:
        ax.imshow(picture, cmap=cmap, vmin=low, vmax=high)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(title, fontsize=7, color=TEXT)


def figure(rows, imagined, actual_camera, acted, information, truth_last, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(15.5, 11.2))
    grid = fig.add_gridspec(4, 7)
    for i, row in enumerate(rows):
        k = row["shown_step"]
        image(fig.add_subplot(grid[i, 0]), row["truth"][T - 1].astype(float), f"truth, frame {T - 1} (PRIVILEGED)")
        image(fig.add_subplot(grid[i, 1]), row["commit_maps"][T - 1], f"committed belief, frame {T - 1}")
        if row["second"] == "sonar":                    # the predicted and the actual ping share one bin scale
            top = float(max(row["predicted"].max(), row["actual"].max(), 1.))
            image(fig.add_subplot(grid[i, 2]), row["predicted"], f"{row['predicted_label']}, frame {k}", "Greys", 0,
                  top)
            image(fig.add_subplot(grid[i, 3]), row["actual"], f"{row['actual_label']}, frame {k}", "Greys", 0, top)
        else:
            image(fig.add_subplot(grid[i, 2]), row["predicted"], f"{row['predicted_label']}, frame {k}")
            image(fig.add_subplot(grid[i, 3]), row["actual"], f"{row['actual_label']}, frame {k}")
        image(fig.add_subplot(grid[i, 4]), row["revised_maps"][T - 1], f"revised belief, frame {T - 1}")
        image(fig.add_subplot(grid[i, 5]), np.abs(row["revised_maps"][T - 1] - row["commit_maps"][T - 1]),
              "change |revised − committed|", "Oranges")
        ax = fig.add_subplot(grid[i, 6])
        for key, color, label in (("surprise_unweighted", "#257de0", "unweighted (R4)"),
                                  ("surprise", "#f47230", "arbitration-weighted")):
            ax.plot(range(T), [np.nan if r.get(key) is None else r[key] for r in row["records"]], color=color,
                    linewidth=2, label=label)
        ax.axvline(k, color=MUTED, linewidth=.8, linestyle=":")
        style(ax, "surprise per reveal step (nats)")
        ax.set_xlabel("reveal step", fontsize=7, color=TEXT)
        ax.legend(frameon=False, fontsize=6)
        fig.text(.005, .875 - .245 * i, row["label"], rotation=90, fontsize=8, color=TEXT, va="center")
    # imagination
    for j, (occ, w) in enumerate(zip(imagined["top"], imagined["top_weights"])):
        image(fig.add_subplot(grid[2, j]), occ.astype(float), f"hypothesis {j + 1} (weight {w:.2f}), frame {T - 1}")
    image(fig.add_subplot(grid[2, 3]), imagined["forecast"]["occupancy"][-1], f"forecast occupancy, frame {T - 1}")
    predicted = imagined["forecast"]["camera"][-1].copy()
    predicted[~imagined["forecast"]["mask"][-1]] = .5
    image(fig.add_subplot(grid[2, 4]), predicted, f"forecast camera, frame {T - 1} (strip grey)")
    image(fig.add_subplot(grid[2, 5]), actual_camera, f"actual camera, frame {T - 1}")
    image(fig.add_subplot(grid[2, 6]), truth_last.astype(float), f"truth, frame {T - 1} (PRIVILEGED)")
    fig.text(.005, .875 - .245 * 2, f"imagination: frames 0–{NOW} seen", rotation=90, fontsize=8, color=TEXT,
             va="center")
    # active exploration
    ax = fig.add_subplot(grid[3, 0:3])
    for policy, record in acted.items():
        ax.plot(range(T), [np.nan if b is None else b for b in record["brier"]], color=POLICY_COLORS[policy],
                linewidth=2, label=policy.replace("_", " "))
    style(ax, "online box Brier after each ping (PRIVILEGED scoring); camera frames 0–2 only")
    ax.set_xlabel("frame", fontsize=7, color=TEXT)
    ax.legend(frameon=False, fontsize=6)
    ax = fig.add_subplot(grid[3, 4:7])
    for pose in runner.POSE_ORDER:
        ax.plot(range(T), [np.nan if step is None else step[pose] for step in information], color=POSE_COLORS[pose],
                linewidth=2, label=pose)
    for t, pose in enumerate(acted["eig"]["poses"]):
        if information[t] is not None:
            ax.plot([t], [information[t][pose]], marker="o", markersize=8, color=POSE_COLORS[pose],
                    markeredgecolor="white", markeredgewidth=2)
    style(ax, "eig: expected information per pose before each ping (nats; dots: the pose taken)")
    ax.set_xlabel("frame", fontsize=7, color=TEXT)
    ax.legend(frameon=False, fontsize=6)
    fig.text(.005, .875 - .245 * 3, "active exploration", rotation=90, fontsize=8, color=TEXT, va="center")
    fig.tight_layout(rect=(.015, 0, 1, 1))
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists():
        raise FileExistsError(f"{output} exists")
    output.mkdir(parents=True)
    log_path = output / "demo.log"
    started = time.time()
    trunk_path = engine()
    log(f"demo -> {output}: engine trunk {trunk_path}, calibration {runner.CALIBRATION_RUN}; smoke seeds", log_path)
    seeds = runner.EVAL_SMOKE_SEEDS_9_INT
    settings = {"metamer_pairs": 2, "metamer_seed": seeds["smoke_metamers"],
                "metamer_shapes_seed": seeds["smoke_metamer_shapes"]}
    with get_context("spawn").Pool(runner.RENDER_WORKERS) as pool:
        pairs, _ = runner.metamer_pairs_of(settings, {"render_pool": pool, "experience": experience()})
        members = {kind: pool.map(metamer_task, [pairs[kind][0][2:4]])[0] for kind in ("camera", "sonar")}
        latents = {kind: pairs[kind][0][2:4] for kind in ("camera", "sonar")}
        extra = pool.map(runner.render_test_sequence,
                         [(latent, {n: runner.SONAR_POSES[n] for n in runner.POSE_ORDER},
                           {n: [runner.NOMINAL[1]] for n in runner.POSE_ORDER}, runner.CONFIG)
                          for latent in latents["camera"]])
    log(f"metamer pairs found and rendered ({time.time() - started:.0f} s)", log_path)
    record = {"engine_trunk": trunk_path, "calibration_run": runner.CALIBRATION_RUN, "seeds": "smoke",
              "privileged": "the truths, the Brier scores and the choice of the member shown (the one the committed "
                            "belief disfavours) read the evaluator's latent scene; the engine never does",
              "pairs": {}}
    rows, picked = [], {}
    for kind, label in (("camera", "camera wrong: camera commits, sonar reveals"),
                        ("sonar", "sonar wrong: sonar commits, camera reveals")):
        truths = [np.asarray(x.occupancy, dtype=bool) for x in latents[kind]]
        diff = truths[0] ^ truths[1]
        runs = [commit_reveal(runner.member_public(m), kind) for m in members[kind]]
        scores = [brier(r["commit_maps"], truth, diff) for r, truth in zip(runs, truths)]
        pick = int(np.argmax(scores))                  # PRIVILEGED, display only
        picked[kind] = pick
        run, truth = runs[pick], truths[pick]
        unweighted = [r.get("surprise_unweighted") for r in run["records"]]
        finite = np.array([np.nan if s is None else s for s in unweighted], dtype=float)
        shown = int(np.nanargmax(finite)) if np.isfinite(finite).any() else T - 1
        predicted, actual, p_label, a_label = predicted_and_actual(run, shown)
        rows.append({"label": label, "truth": truth, "commit_maps": run["commit_maps"],
                     "revised_maps": run["revised_maps"], "records": run["records"], "shown_step": shown,
                     "predicted": predicted, "actual": actual, "predicted_label": p_label, "actual_label": a_label,
                     "second": run["second"]})
        revised = brier(run["revised_maps"], truth, diff)
        record["pairs"][kind] = {
            "difference_share_of_pixels": float(diff.mean()), "shown_member": "AB"[pick],
            "brier_committed_on_difference": scores[pick], "other_member_brier_committed": scores[1 - pick],
            "brier_revised_on_difference": revised, "committed_top3_weights": run["top_weights"],
            "hypotheses_committed": run["hypotheses_committed"], "surprise_unweighted": unweighted,
            "surprise": [r.get("surprise") for r in run["records"]], "lineage": run["lineage"],
            "reliability_of_revealed": run["reliability"], "shown_step": shown}
        log(f"{label}: member {'AB'[pick]}, Brier on the difference pixels {scores[pick]:.3f} committed -> "
            f"{revised:.3f} revised (the other member's committed: {scores[1 - pick]:.3f}); largest unweighted "
            f"surprise at step {shown}; after the last step {run['lineage'][-1]} ({time.time() - started:.0f} s)",
            log_path)
    # imagination and active exploration on the camera-wrong member shown
    pick = picked["camera"]
    latent, member = latents["camera"][pick], members["camera"][pick]
    public = runner.member_public(member)
    truth = np.asarray(latent.occupancy, dtype=bool)
    positions = np.array([[st.row, st.col] for st in latent.states])
    box = runner.pixel_categories(positions, int(latent.scene.object_size), public["masks"], runner.DILATION) != 0
    imagined = imagination(public)
    future = list(range(NOW + 1, T))
    record["imagination"] = {
        "frames_seen": NOW + 1, "hypotheses": imagined["hypotheses"], "top3_weights": imagined["top_weights"],
        "forecast_box_brier": [brier(imagined["forecast"]["occupancy"][i], truth[t], box[t])
                               for i, t in enumerate(future)],
        "persistence_box_brier": [brier(imagined["persistence"]["occupancy"][i], truth[t], box[t])
                                  for i, t in enumerate(future)]}
    log(f"imagination: forecast box Brier {record['imagination']['forecast_box_brier']} against persistence "
        f"{record['imagination']['persistence_box_brier']} ({time.time() - started:.0f} s)", log_path)
    features = extra[pick]["features"]
    bundle = {"frames": {"low": public["frames"]}, "masks": {"low": public["masks"]},
              "features": {"standard": features[("south", runner.NOMINAL[1])],
                           "west": features[("west", runner.NOMINAL[1])],
                           "northeast": features[("northeast", runner.NOMINAL[1])]},
              "random_poses": runner.random_poses({"active_seed": seeds["smoke_active"]}, 0, 0)}
    acted = active(bundle)
    for result in acted.values():
        result["brier"] = [brier(result["online"][t], truth[t], box[t]) for t in range(T)]
    record["active"] = {policy: {"poses": r["poses"], "online_box_brier": r["brier"],
                                 "mean_online_box_brier": float(np.mean([b for b in r["brier"] if b is not None])),
                                 "evaluations": r["evaluations"]} for policy, r in acted.items()}
    record["active"]["eig"]["information"] = acted["eig"]["information"]
    log("active: mean online box Brier " + ", ".join(f"{p} {v['mean_online_box_brier']:.4f}"
                                                     for p, v in record["active"].items())
        + f"; eig poses {acted['eig']['poses']} ({time.time() - started:.0f} s)", log_path)
    camera_last = np.asarray(public["frames"][T - 1], dtype=np.float64).copy()
    camera_last[~public["masks"][T - 1]] = .5
    figure(rows, imagined, camera_last, acted, acted["eig"]["information"], truth[T - 1], output / "figure_demo.png")
    record["seconds"] = round(time.time() - started, 1)
    write_json(output / "demo.json", clean_json(record))
    log(f"demo written ({record['seconds']} s)", log_path)


if __name__ == "__main__":
    main()
