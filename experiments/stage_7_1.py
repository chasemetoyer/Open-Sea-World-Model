"""Generate/verify Stage 7.1 evidence. No model imports or training path.

Usage: .venv/bin/python experiments/stage_7_1.py --output <NEW directory>
       .venv/bin/python experiments/stage_7_1.py --verify <existing directory>
"""
import argparse
from dataclasses import asdict
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.underwater_environment import (
    CONDITIONS, FAMILIAR_SHAPES, HELD_OUT_SHAPES, SPLIT_SEEDS, SceneConfig,
    generate_latent, masked_mse, render_sensor, transmission,
)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    # JSON null represents an undefined empty-mask score, never a false zero.
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+"\n")


def repository_snapshot():
    files = {}
    for folder in ("checkpoints", "results", "src", "experiments", "tests", "research", "data"):
        for path in sorted((ROOT/folder).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                files[str(path.relative_to(ROOT))] = sha(path)
    return files


def check_preserved(manifest):
    bad = [name for name, digest in manifest.items()
           if not (ROOT/name).is_file() or sha(ROOT/name) != digest]
    if bad:
        raise AssertionError(f"Pre-existing files changed: {bad}")
    return {"verified_files": len(manifest), "changed_files": bad}


def truth_arrays(ep):
    return {"clean_rgb": ep.clean_rgb, "occupancy": ep.occupancy,
            "depth": ep.depth, "masks": ep.masks,
            "shape": np.array([s.shape for s in ep.states]),
            "position": np.array([(s.row, s.col) for s in ep.states], dtype=np.int32),
            "velocity": np.array([(s.velocity_row, s.velocity_col) for s in ep.states], dtype=np.int32),
            "object_depth": np.array([s.depth for s in ep.states])}


def packet_arrays(packet):
    return {"frames": packet.frames, "masks": packet.masks, "times": packet.times}


def optional_score(x):
    return float(x) if np.isfinite(x) else None


def episode_metrics(ep, packet, config):
    visible_object = ep.occupancy & packet.masks
    return {
        "visible_rgb_mse": optional_score(masked_mse(packet.frames, ep.clean_rgb, packet.masks)),
        "visible_object_rgb_mse": optional_score(masked_mse(packet.frames, ep.clean_rgb, visible_object)),
        "object_visible_fraction": float(visible_object.sum()/ep.occupancy.sum()),
        "valid_pixel_fraction": float(packet.masks.mean()),
        "mean_object_transmission": float(transmission(ep.depth, config)[ep.occupancy].mean()),
    }


def summarize(rows):
    result = {}
    for split in SPLIT_SEEDS:
        result[split] = {}
        for condition in CONDITIONS:
            selected = [r["metrics"] for r in rows if r["split"] == split and r["condition"] == condition]
            result[split][condition] = {"episodes": len(selected)}
            for metric in selected[0]:
                values = [r[metric] for r in selected if r[metric] is not None]
                result[split][condition][metric] = {
                    "mean": float(np.mean(values)) if values else None,
                    "defined_episodes": len(values),
                }
    return result


def demo_canvas(examples, t):
    scale = 3
    tile = examples[0][0].scene.resolution*scale
    left, top, gap = 134, 78, 12
    width, height = left+5*(tile+gap), top+len(examples)*(tile+30)+34
    canvas = Image.new("RGB", (width, height), "#081624")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=15)
    small = ImageFont.load_default(size=13)
    draw.text((14, 12), f"Stage 7.1 | Simplified underwater optics | frame {t:02d}", fill="white", font=font)
    headings = ("Clean truth*", "Clean + occlusion", "Low turbidity", "High turbidity", "Validity mask")
    for col, heading in enumerate(headings):
        draw.text((left+col*(tile+gap), top-28), heading, fill="#c6d8e5", font=small)
    for row, (ep, packets) in enumerate(examples):
        y = top+row*(tile+30)
        draw.text((12, y+40), ep.states[0].shape, fill="white", font=font)
        draw.text((12, y+63), "HELD OUT" if ep.split == "heldout_test" else "familiar", fill="#71d5d7", font=small)
        images = [ep.clean_rgb[t]] + [packets[c].frames[t] for c in CONDITIONS] + [np.repeat(ep.masks[t, ..., None], 3, axis=-1)]
        for col, frame in enumerate(images):
            img = Image.fromarray(np.round(frame*255).astype(np.uint8))
            canvas.paste(img.resize((tile, tile), Image.Resampling.NEAREST), (left+col*(tile+gap), y))
    draw.text((14, height-28), "*Evaluator only. Black sensor pixels are invalid. Toy 2D simulation; no model predictions or physical calibration.",
              fill="#c6d8e5", font=small)
    return canvas


def make_demo(output, scene):
    # Fixed first two test episodes, never ranked by appearance or metrics.
    examples = []
    for split in ("familiar_test", "heldout_test"):
        for index in (0, 1):
            ep = generate_latent(split, index, scene)
            examples.append((ep, {c: render_sensor(ep, config) for c, config in CONDITIONS.items()}))
    frames = [demo_canvas(examples, t) for t in range(scene.steps)]
    frames[0].save(output/"demo.png")
    frames[0].save(output/"demo.gif", save_all=True, append_images=frames[1:], duration=180, loop=0)


def make_plot(output, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    ymax = max(summary[s][c]["visible_rgb_mse"]["mean"]
               for s in ("familiar_test", "heldout_test") for c in CONDITIONS) * 1.25
    for ax, split in zip(axes, ("familiar_test", "heldout_test")):
        means = [summary[split][c]["visible_rgb_mse"]["mean"] for c in CONDITIONS]
        ax.bar(list(CONDITIONS), means, color=["#8cabb5", "#429ab3", "#165a73"])
        ax.set_title(split.replace("_", " "))
        ax.set_ylabel("Visible RGB MSE versus matched clean truth")
        ax.set_ylim(0, ymax)
        for i, mean in enumerate(means):
            ax.text(i, mean+.00015, f"{mean:.5f}", ha="center", fontsize=10)
    fig.suptitle("Simulator degradation checks — descriptive, no learned model")
    fig.tight_layout()
    fig.savefig(output/"optical_validation.png", dpi=160)
    plt.close(fig)


def run(output, episodes, scene, preservation_manifest=None):
    if episodes < 2 or episodes % 2:
        raise ValueError("episodes per split must be a positive even integer >=2 for balance")
    # Resolve symlinks/.. before applying the output boundary.
    output = output.resolve()
    try:
        output.relative_to(ROOT/"results"/"stage_7_1")
    except ValueError:
        raise ValueError("Output must be a new directory under results/stage_7_1") from None
    if output == ROOT/"results"/"stage_7_1" or output.exists():
        raise FileExistsError("Choose an unused child directory of results/stage_7_1; overwrite is forbidden")
    snapshot = repository_snapshot()
    if preservation_manifest is not None:
        earlier = json.loads(preservation_manifest.read_text())
        check_preserved(earlier)
        snapshot.update(earlier)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output/"preexisting_sha256.json", snapshot)
    protocol = {
        "stage": "7.1", "schema_version": 1, "scene": asdict(scene),
        "conditions": {c: asdict(config) for c, config in CONDITIONS.items()},
        "episodes_per_split": episodes, "split_seeds": SPLIT_SEEDS,
        "rng": "numpy.default_rng(SeedSequence([split_seed, episode_index, component])); components 0 scene, 1 occluder, 2 noise",
        "shape_assignment": "index modulo 2, balanced; train/validation/familiar_test familiar only",
        "familiar_shapes": FAMILIAR_SHAPES, "heldout_test_only_shapes": HELD_OUT_SHAPES,
        "demo_selection": "first two familiar_test and heldout_test episodes, all frames, no quality selection",
        "interpretation": "Toy 2D optical simulation, not calibrated physics; no learned inference or training",
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "pillow", "matplotlib")},
        "python": platform.python_version(),
        "source_sha256": {p: sha(ROOT/p) for p in (
            "src/underwater_environment.py", "experiments/stage_7_1.py", "tests/test_underwater_environment.py")},
    }
    write_json(output/"protocol.json", protocol)
    rows, trajectories, seeds = [], set(), set()
    for split in SPLIT_SEEDS:
        for index in range(episodes):
            ep = generate_latent(split, index, scene)
            key = ep.occupancy.tobytes()
            if key in trajectories or ep.noise_seed in seeds:
                raise AssertionError("Duplicate clean trajectory or RNG seed across generated episodes")
            trajectories.add(key); seeds.add(ep.noise_seed)
            expected = HELD_OUT_SHAPES if split == "heldout_test" else FAMILIAR_SHAPES
            if ep.states[0].shape not in expected:
                raise AssertionError("Held-out shape contamination")
            truth_dir = output/"evaluator_only"/split
            truth_dir.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(truth_dir/f"{index:04d}.npz", **truth_arrays(ep))
            for condition, config in CONDITIONS.items():
                packet = render_sensor(ep, config)
                if not np.isfinite(packet.frames).all() or packet.frames.min() < 0 or packet.frames.max() > 1:
                    raise AssertionError("Invalid sensor range")
                if not np.array_equal(packet.masks, ep.masks) or np.any(packet.frames[~packet.masks]):
                    raise AssertionError("Mask contract failed")
                metrics = episode_metrics(ep, packet, config)
                if condition == "clean" and metrics["visible_rgb_mse"] not in (0., None):
                    raise AssertionError("Matched clean control differs from clean truth")
                sensor_dir = output/"sensor"/split/condition
                sensor_dir.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(sensor_dir/f"{index:04d}.npz", **packet_arrays(packet))
                rows.append({"split": split, "episode_index": index, "condition": condition, "metrics": metrics})
    write_json(output/"episode_metrics.json", rows)
    summary = summarize(rows)
    write_json(output/"summary.json", summary)
    make_demo(output, scene)
    make_plot(output, summary)
    preservation = check_preserved(snapshot)
    validation = {"episodes": len(trajectories), "frames_per_condition": len(trajectories)*scene.steps,
                  "sensor_sequences": len(rows), "unique_trajectory_count": len(trajectories),
                  "clean_controls_exact": True, "heldout_shape_contamination": False,
                  "preservation": preservation, "models_trained": 0, "sonar_used": False}
    write_json(output/"validation.json", validation)
    report = ["# Stage 7.1 executed simulator validation", "",
              f"Generated {len(trajectories)} unique latent episodes, {len(rows)} sensor sequences, "
              f"and {len(rows)*scene.steps} RGB frames. Each sequence has {scene.steps} frames at "
              f"{scene.resolution}×{scene.resolution}. All three optical conditions share each episode's "
              "trajectory, appearance, occlusion, and base noise draws.", "",
              "| Test split | Clean visible RGB MSE | Low | High |", "|---|---:|---:|---:|"]
    for split in ("familiar_test", "heldout_test"):
        means = [summary[split][c]["visible_rgb_mse"]["mean"] for c in CONDITIONS]
        report.append(f"| {split} | " + " | ".join("undefined" if m is None else f"{m:.8f}" for m in means)+" |")
    report += ["", "Scores average episodes and use visible RGB pixels only. Object-only scores, "
               "object visibility, transmission and defined episode counts are in `summary.json`; "
               "raw per-episode scores are in `episode_metrics.json`. These are descriptive "
               "simulator diagnostics, not recognition or imagination performance.", "",
               f"Verified {preservation['verified_files']} pre-existing files unchanged by SHA256. "
               "No checkpoints loaded or trained. Familiar shapes: square, triangle. New held-out "
               "shapes: crescent, chevron. Ring/cross from Stage 6.7 are not treated as fresh holdouts.", "",
               "Sensor archives contain only `frames`, `masks`, and `times`. Ground truth, shape labels, "
               "positions, velocities, depths, and unoccluded RGB are in `evaluator_only/`. Held-out "
               "test data must not be used for model fitting, threshold selection or architecture selection. "
               "Inspection here is simulator QA; future confirmatory shape families must be newly frozen.", "",
               "This is a single-object, 2D, unitless toy: supplied cardinal motion, exponential RGB "
               "attenuation and additive water-color veiling, global Gaussian blur as a scattering proxy, "
               "Gaussian sensor noise and an explicit moving missing-data strip. The mask is supplied "
               "by the simulator, not inferred from imagery. No calibrated radiometry, 3D transport, "
               "fluid dynamics, biological realism, sonar, model adaptation, or open-world discovery "
               "has been demonstrated.", "",
               "See `research/stage_7_1/README.md` for interface boundaries and reproduction commands.", ""]
    (output/"REPORT.md").write_text("\n".join(report))
    write_json(output/"artifact_sha256.json", {str(p.relative_to(output)): sha(p)
               for p in sorted(output.rglob("*")) if p.is_file()})
    print(json.dumps({"output": str(output), **validation}, indent=2))


def verify(output):
    """Read-only replay: compare every serialized array and every reported metric."""
    output = output.resolve()
    manifest = json.loads((output/"artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(output/name) != digest:
            raise AssertionError(f"Artifact checksum mismatch: {name}")
    protocol = json.loads((output/"protocol.json").read_text())
    for name, digest in protocol["source_sha256"].items():
        if sha(ROOT/name) != digest:
            raise AssertionError(f"Source changed since generation: {name}")
    scene = SceneConfig(**protocol["scene"])
    if protocol["conditions"] != json.loads(json.dumps({c: asdict(cfg) for c, cfg in CONDITIONS.items()})):
        raise AssertionError("Optical protocol differs from implementation")
    if protocol["split_seeds"] != SPLIT_SEEDS:
        raise AssertionError("Split seed protocol differs from implementation")
    rows, array_count = [], 0
    for split in SPLIT_SEEDS:
        for index in range(protocol["episodes_per_split"]):
            ep = generate_latent(split, index, scene)
            expected_truth = truth_arrays(ep)
            with np.load(output/"evaluator_only"/split/f"{index:04d}.npz", allow_pickle=False) as saved:
                if set(saved.files) != set(expected_truth):
                    raise AssertionError("Unexpected evaluator archive fields")
                for name, value in expected_truth.items():
                    np.testing.assert_array_equal(saved[name], value)
                    array_count += 1
            for condition, cfg in CONDITIONS.items():
                packet = render_sensor(ep, cfg)
                with np.load(output/"sensor"/split/condition/f"{index:04d}.npz", allow_pickle=False) as saved:
                    if set(saved.files) != {"frames", "masks", "times"}:
                        raise AssertionError("Sensor archive contains unexpected fields")
                    for name, value in packet_arrays(packet).items():
                        np.testing.assert_array_equal(saved[name], value)
                        array_count += 1
                rows.append({"split": split, "episode_index": index, "condition": condition,
                             "metrics": episode_metrics(ep, packet, cfg)})
    if rows != json.loads((output/"episode_metrics.json").read_text()):
        raise AssertionError("Episode metrics do not reconstruct")
    if summarize(rows) != json.loads((output/"summary.json").read_text()):
        raise AssertionError("Summary does not reconstruct")
    preservation = check_preserved(json.loads((output/"preexisting_sha256.json").read_text()))
    result = {"replayed_arrays_exact": array_count, "reconstructed_metric_rows": len(rows),
              "artifact_checksums_verified": len(manifest), "preservation": preservation}
    print(json.dumps(result, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--episodes-per-split", type=int, default=16)
    parser.add_argument("--preserve-manifest", type=Path)
    args = parser.parse_args()
    if args.verify:
        verify(args.verify)
    else:
        run(args.output, args.episodes_per_split, SceneConfig(), args.preserve_manifest)


if __name__ == "__main__":
    main()
