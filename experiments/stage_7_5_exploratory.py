"""EXPLORATORY follow-up to Stage 7.5: the final belief results split by occluder (strip) width.

Post hoc, not prespecified. Before 7.5 ran, the 7.2 README (lines 163-166) said that 7.5's
genuine ambiguity analysis should use the 26-px occluder scenes, reported as a post-hoc
breakdown. This script only reads the saved raw arrays of the confirmatory 7.5 run
(results/stage_7_5/20261128_belief_v1/raw_metrics.npz). It replays no scenes and runs no model.

Where this code came from: it was first run as a one-off shell command (an inline heredoc
piped to `tee`) on 2026-11-29, right after the 7.5 verification, and was never saved as a
file. The code below was copied verbatim from the session transcript; only this docstring
was added. The saved table results/stage_7_5/20261128_belief_v1_exploratory/EXPLORATORY.md
stays the record, and this script reproduces it byte for byte (same SHA-256).

Usage, from the repository root (the input path is relative). It prints the table and
writes no files:
  .venv/bin/python experiments/stage_7_5_exploratory.py

Check it against the saved table (no output from diff means identical):
  .venv/bin/python experiments/stage_7_5_exploratory.py | diff - results/stage_7_5/20261128_belief_v1_exploratory/EXPLORATORY.md

Never redirect the output onto that EXPLORATORY.md: it is hashed in the Stage 7.6 and
7.1-v2 protected manifests.
"""
# EXPLORATORY (post hoc, announced in the 7.2 README before 7.5 ran): breakdown by occluder width.
import numpy as np
raw = np.load("results/stage_7_5/20261128_belief_v1/raw_metrics.npz")
m = raw["metrics"].astype(float)  # [scene, shape, scenario, cond, agent, prior, inference, frame, metric]
fm, inf, pri, sce = list(raw["frame_metrics"]), list(raw["inference"]), list(raw["priors"]), list(raw["scenarios"])
width = np.array([(.10, .25, .40)[i % 3] for i in range(len(m))])
print("# Stage 7.5 exploratory breakdown by occluder width (post hoc; not prespecified)\n")
print("Final-frame means over scenes, shapes, conditions and agents. 26-px scenes are the genuinely ambiguous case.\n")
print("| prior/scenario | width | method | final P(true identity) | final P(true trajectory) | mean occupancy Brier |")
print("|---|---|---|---:|---:|---:|")
for prior in ("neutral", "strongly_incorrect"):
    for scenario in ("standard", "blackout"):
        for w in (.10, .25, .40):
            for method in ("fresh", "regenerative", "exact", "reference"):
                v = m[width == w][:, :, sce.index(scenario), :, :, pri.index(prior), inf.index(method)]
                pid = v[..., -1, fm.index("p_true_template")].mean()
                ptr = v[..., -1, fm.index("p_true_trajectory")].mean()
                brier = v[..., fm.index("occupancy_brier")].mean()
                print(f"| {prior}/{scenario} | {w:.2f} | {method} | {pid:.3f} | {ptr:.3f} | {brier:.4f} |")
