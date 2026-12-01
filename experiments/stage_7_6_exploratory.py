"""EXPLORATORY follow-up to Stage 7.6 (announced in the 7.2 README before 7.6 ran).

Usage, from the repository root (only after the confirmatory 7.6 run exists):
  .venv/bin/python experiments/stage_7_6_exploratory.py

Question: does the frozen novelty score understate novelty because the 7.2
network's visible perception already reshapes unfamiliar objects? Here the
visible perception is replaced by the shape-agnostic optical-intensity
threshold from Stage 7.2 (no learned shape knowledge), and the same misfit
against the best single square/triangle placement is computed per frame.
Output: results/stage_7_6/20261128_discovery_v1_exploratory/.
"""
import json
from pathlib import Path
import sys

import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import frame_contrast, write_json
from src.underwater_benchmark import FAMILIAR_SHAPES, frozen_polygon_family
from src.underwater_discovery import EXPLORATORY_FAMILIES, auroc, confirmatory_families, evidence_misfit, shifted_scene
from src.underwater_environment import CONDITIONS, shape_mask
from src.underwater_generative import place_templates

RUN = ROOT / "results" / "stage_7_6" / "20261128_discovery_v1"
OUTPUT = ROOT / "results" / "stage_7_6" / "20261128_discovery_v1_exploratory"
WEIGHTS = np.load(ROOT / "results" / "stage_7_2" / "20261128_perception_v1" / "baselines.npz")["intensity_weights"]
TEMPLATES = np.stack([shape_mask(name, 15) for name in FAMILIAR_SHAPES])


def intensity_misfit(frames, masks):
    """Mean per-frame misfit of the intensity-threshold perception against its best familiar placement."""
    contrast = frame_contrast(frames, masks)
    seen = (1 / (1 + np.exp(-(WEIGHTS[0] * contrast + WEIGHTS[1]))) >= .5) & masks
    field = np.where(masks, np.where(seen, 1., -1.), 0.)
    scores = F.conv2d(torch.from_numpy(field[:, None]), torch.from_numpy(TEMPLATES[:, None].astype(float)))
    best = scores.flatten(1).argmax(1).numpy()
    j, position = np.divmod(best, 50 * 50)
    placed = place_templates(TEMPLATES, j, position // 50, position % 50)
    return float(np.nanmean(evidence_misfit(seen.astype(float), masks, placed)))


def main():
    if not (RUN / "summary.json").exists():
        raise FileNotFoundError("run the confirmatory Stage 7.6 evaluation first")
    if OUTPUT.exists():
        raise FileExistsError(f"{OUTPUT} exists; exploratory outputs are never overwritten")
    settings = json.loads((RUN / "protocol_used.json").read_text())
    polygons = frozen_polygon_family()
    results, raw = {}, {}
    for split in ("exploratory", "confirmatory"):
        seed, scenes = settings[f"{split}_seed"], settings[f"{split}_scenes"]
        names = list(EXPLORATORY_FAMILIES) if split == "exploratory" else ["familiar", "polygons"]
        values = np.full((scenes, len(names), 2, len(CONDITIONS)), np.nan)
        for scene in range(scenes):
            families = EXPLORATORY_FAMILIES if split == "exploratory" else confirmatory_families(scene, polygons)
            _, rendered = shifted_scene(seed, scene, families, polygons)
            for f, family in enumerate(names):
                for s, (_, _, packets) in enumerate(rendered[family]):
                    for c, condition in enumerate(CONDITIONS):
                        values[scene, f, s, c] = intensity_misfit(packets[condition].frames, packets[condition].masks)
        raw[split] = values
        familiar = values[:, names.index("familiar")].ravel()
        results[split] = {}
        for f, family in enumerate(names):
            if family == "familiar":
                continue
            rng = np.random.default_rng(760901)
            estimates = [auroc(values[pick, 0].ravel(), values[pick, f].ravel())
                         for pick in (rng.integers(scenes, size=scenes) for _ in range(2000))]
            results[split][family] = {"auroc": auroc(familiar, values[:, f].ravel()),
                                      "interval": [float(np.nanquantile(estimates, .025)), float(np.nanquantile(estimates, .975))],
                                      "familiar_mean_misfit": float(np.nanmean(familiar)),
                                      "family_mean_misfit": float(np.nanmean(values[:, f]))}
    OUTPUT.mkdir()
    np.savez_compressed(OUTPUT / "intensity_misfit.npz", **raw)
    write_json(OUTPUT / "exploratory.json", {"label": "EXPLORATORY, announced before 7.6 ran; not prespecified in the 7.6 protocol",
                                             "results": results})
    lines = ["# Stage 7.6 exploratory: intensity-based novelty score", "",
             "Same misfit as the frozen `static_misfit`, but the visible perception is the shape-agnostic",
             "optical-intensity threshold of Stage 7.2 instead of the learned frame-only network.", "",
             "| split | family | AUROC vs familiar [scene-bootstrap 95%] | mean misfit familiar / family |", "|---|---|---|---|"]
    for split, entries in results.items():
        for family, r in entries.items():
            lines.append(f"| {split} | {family} | {r['auroc']:.3f} [{r['interval'][0]:.3f}, {r['interval'][1]:.3f}] | "
                         f"{r['familiar_mean_misfit']:.3f} / {r['family_mean_misfit']:.3f} |")
    (OUTPUT / "EXPLORATORY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
