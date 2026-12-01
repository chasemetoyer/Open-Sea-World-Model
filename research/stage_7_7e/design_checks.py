"""Stage 7.7E design checks, run before the freeze. Validation episodes 256-511 and the dedicated design-check seed
only; never test data. Records signal properties (timing, separation, the gate grid), not test outcomes.

Usage, from the repository root:
  .venv/bin/python research/stage_7_7e/design_checks.py > research/stage_7_7e/design_checks.log

1. Timing (validation): share of category 3+4 object pixel-frames that occur in frames where novelty is available,
   after the first verified object cell (Stage 7.7D's phase signal), and in between.
2. Separation (validation): AUROC of novelty, familiar (Stage 7.2 shapes) against grammar shapes.
3. The gate grid at full size (validation): validation Brier over (a, b, epsilon) and of the fixed prior over
   (a, epsilon), as the calibration computes them, next to Stage 7.7D's mixture and uniform average on the same episodes.
   3b: at the selected parameters, the same validation Brier without verification (the novelty gate, and the fixed
   prior alone): the validation counterpart of A5.
4. Transfer (design-check seed, 6 scenes x 8 families x 2 shapes x 3 conditions): novelty AUROC per family and the mean
   prior trust in the familiar network per family and condition, with the full-size gate. No Brier is reported.
5. Attainable closure (design-check seed, the same 6 scenes): the share of the gap between averaging and the per-family
   best source that a PERFECT familiar/unfamiliar split would close for each epsilon (familiar and motion families to the
   familiar network, the others to the broad side), without and with verification. This bounds what novelty can do;
   the selected arbiter itself is not scored here.
"""
import itertools
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments import stage_7_7e as runner
from experiments.stage_7_2 import pick_device, predict
from experiments.stage_7_7a import NETWORK_SEEDS, intensity_probability
from experiments.stage_7_7b import familiar_positions
from experiments.stage_7_4_7_6_v2 import ReferenceCache
from experiments.stage_7_7c import FAMILIES, compositions_shapes, libraries, load_networks
from experiments.stage_7_7c import scene_evaluation as scene_evaluation_7_7c
from experiments.stage_7_7c_train import NETWORK_SEEDS_7_7C, validation_shapes
from experiments.stage_7_7d import eta_data, sequence_sources
from src.underwater_arbitration import arbiter_weights, log_prior_trust, novelty_features
from src.underwater_benchmark import VALIDATION_SEED, frozen_polygon_family
from src.underwater_benchmark_v2 import familiar_dataset_v2
from src.underwater_discovery import auroc
from src.underwater_grammar import grammar_dataset_v2
from src.underwater_memory import estimate_offsets, pixel_categories
from src.underwater_verification import ETA_GRID, combine, verification_losses

FIRST, COUNT = runner.ETA_EPISODES["first_index"], runner.ETA_EPISODES["episodes"]
DESIGN_SCENES = 6


def timing_and_separation(sources, libs):
    weights, alpha = sources["memory"]["intensity_weights"], sources["memory"]["alpha"]
    tau = sources["priors"]["library"]["tau"]
    familiar = familiar_dataset_v2(VALIDATION_SEED, FIRST + COUNT)
    grammar = grammar_dataset_v2(VALIDATION_SEED, validation_shapes()[0][:FIRST + COUNT])
    sets = (("familiar", familiar, familiar_positions(VALIDATION_SEED, FIRST + COUNT, familiar["occupancy"]), 15),
            ("grammar", grammar, grammar["positions"], 20))
    out, per_sequence = {}, {}
    for name, data, positions, size in sets:
        p = intensity_probability(data["frames"][FIRST:], data["masks"][FIRST:], weights)
        mass = {"total": 0., "novelty_available": 0., "verified": 0., "novelty_before_verification": 0.}
        first_frames, means, firsts = [], [], []
        for i in range(COUNT):
            j = FIRST + i
            masks = data["masks"][j]
            offsets, anchored = estimate_offsets(p[i], masks)
            novelty, evidence = novelty_features(p[i], masks, offsets, anchored, alpha, libs["library"],
                                                 libs["library_familiar"], tau)
            _, counts = verification_losses(p[i], masks, offsets, anchored, np.zeros((1,) + masks.shape))
            verified = counts[:, 1] >= 1
            categories = pixel_categories(positions[j], size, masks, 2)
            frame_mass = (((categories == 3) | (categories == 4)) & data["occupancy"][j]).reshape(len(masks), -1).sum(1)
            mass["total"] += frame_mass.sum()
            mass["novelty_available"] += frame_mass[evidence].sum()
            mass["verified"] += frame_mass[verified].sum()
            mass["novelty_before_verification"] += frame_mass[evidence & ~verified].sum()
            if evidence.any():
                first = int(np.argmax(evidence))
                first_frames.append(first)
                means.append(novelty[evidence].mean())
                firsts.append(novelty[first])
        out[name] = {"share_of_category_3_4_object_pixel_frames": {k: round(v / mass["total"], 3) for k, v in mass.items()
                                                                   if k != "total"},
                     "sequences_with_novelty": f"{len(first_frames)} / {COUNT}",
                     "first_novelty_frame_quartiles": np.percentile(first_frames, [25, 50, 75]).tolist(),
                     "mean_novelty_quartiles": np.round(np.percentile(means, [25, 50, 75]), 2).tolist()}
        per_sequence[name] = (np.array(means), np.array(firsts))
    out["auroc_familiar_vs_grammar"] = {
        "sequence_mean_novelty": round(auroc(per_sequence["familiar"][0], per_sequence["grammar"][0]), 3),
        "novelty_at_first_evidence_frame": round(auroc(per_sequence["familiar"][1], per_sequence["grammar"][1]), 3)}
    return out


def gate_grid(sources, libs, models, device):
    gate = runner.select_gate({"arbiter": {"episodes": runner.ETA_EPISODES}}, sources, libs, models, device)
    grid = list(itertools.product(runner.A_GRID, runner.B_GRID, runner.EPSILON_GRID, runner.VERIFICATION_OPTIONS))
    brier = np.array(gate["brier_grid"])

    def profile(column, values, verified):
        return {f"{v:.3f}": float(brier[[k for k, g in enumerate(grid) if g[column] == v and g[3] == verified]].min())
                for v in values}

    profiles = {("on" if verified else "off"): {"a": profile(0, runner.A_GRID, verified), "b": profile(1, runner.B_GRID, verified),
                                               "epsilon": profile(2, runner.EPSILON_GRID, verified)}
                for verified in runner.VERIFICATION_OPTIONS}
    fixed = gate["fixed_prior"]
    verification = json.loads((runner.VERIFICATION_RUN / "calibration.json").read_text())["eta"]
    keys = ("verification", "brier", "best_brier_by_verification", "selected_at_grid_edge")
    return gate, {"selected": {k: gate[k] for k in ("a", "b", "epsilon") + keys},
                  "fixed_prior_selected": {k: fixed[k] for k in ("a", "epsilon") + keys},
                  "stage_7_7d_same_episodes": {"mixture_eta_3": verification["brier_by_eta"][ETA_GRID.index(runner.ETA)],
                                               "uniform": verification["uniform_brier"]},
                  "best_brier_by_parameter_and_verification": profiles}


def design_settings():
    settings = runner.protocol_settings(smoke=True)
    settings.update(test_seed=runner.SMOKE_SEEDS_7_7E["design_checks"], test_scenes=DESIGN_SCENES,
                    compositions_shapes_seed=runner.SMOKE_SEEDS_7_7E["test_shapes"])
    return settings


def validation_counterparts(sources, libs, models, device, gate):
    """At the selected priors: the arbiter's prior without and with verification, and the fixed prior without and with."""
    weights, alpha, tau = sources["memory"]["intensity_weights"], sources["memory"]["alpha"], sources["priors"]["library"]["tau"]
    fixed = gate["fixed_prior"]
    sums, pixels = dict.fromkeys(("novelty_gate", "novelty_verified", "fixed_prior_off", "fixed_prior_on"), 0.), 0
    for name, data in eta_data({"eta": {"episodes": runner.ETA_EPISODES}}).items():
        familiar_nets = [predict(models[f"v2_temporal_s{seed}"], data["frames"], data["masks"], device) for seed in NETWORK_SEEDS]
        broad_nets = [predict(models[f"v2_broad_s{seed}"], data["frames"], data["masks"], device) for seed in NETWORK_SEEDS_7_7C]
        p = intensity_probability(data["frames"], data["masks"], weights)
        for i in range(len(p)):
            masks, truth = data["masks"][i], data["occupancy"][i]
            hidden = ~masks
            offsets, anchored = estimate_offsets(p[i], masks)
            novelty, _ = novelty_features(p[i], masks, offsets, anchored, alpha, libs["library"], libs["library_familiar"], tau)
            log_prior = log_prior_trust(novelty, gate["a"], gate["b"], gate["epsilon"])
            log_fixed = log_prior_trust(np.zeros_like(novelty), fixed["a"], 0., fixed["epsilon"])
            for pair in sequence_sources(p[i], masks, offsets, anchored, [n[i] for n in familiar_nets],
                                         [n[i] for n in broad_nets], sources, libs):
                losses, _ = verification_losses(p[i], masks, offsets, anchored, pair)
                predictions = {"novelty_gate": combine(pair, arbiter_weights(log_prior, losses, 0.)),
                               "novelty_verified": combine(pair, arbiter_weights(log_prior, losses, runner.ETA)),
                               "fixed_prior_off": combine(pair, arbiter_weights(log_fixed, losses, 0.)),
                               "fixed_prior_on": combine(pair, arbiter_weights(log_fixed, losses, runner.ETA))}
                for key, prediction in predictions.items():
                    sums[key] += ((prediction - truth) ** 2)[hidden].sum()
                pixels += hidden.sum()
    brier = {key: value / pixels for key, value in sums.items()}
    arbiter = brier["novelty_verified" if gate["verification"] else "novelty_gate"]
    fixed_selected = brier["fixed_prior_on" if fixed["verification"] else "fixed_prior_off"]
    return {"validation_brier_at_selected_priors": brier,
            "A5_counterpart_novelty_verified_minus_novelty_gate": brier["novelty_verified"] - brier["novelty_gate"],
            "A1_counterpart_arbiter_minus_fixed_prior": arbiter - fixed_selected,
            "cross_check_against_selection": {"arbiter": arbiter - gate["brier"], "fixed_prior": fixed_selected - fixed["brier"]}}


def transfer(sources, gate, models, device):
    settings = design_settings()
    calibration = {"sources": sources, "eta": runner.ETA, "novelty_tau": sources["priors"]["library"]["tau"], "gate": gate}
    raw, _ = runner.evaluate_test(settings, models, calibration, device, None, scenes=DESIGN_SCENES)
    diagnostics = raw["diagnostics"]
    gate_column = runner.DIAGNOSTICS.index("mean_gate_familiar")
    evidence_column = runner.DIAGNOSTICS.index("evidence_frame_fraction")
    return {"novelty_auroc_against_familiar": {k: (None if v is None else round(v, 3))
                                               for k, v in runner.novelty_auroc(raw).items()},
            "mean_prior_trust_in_familiar_network": {
                family: {condition: round(float(diagnostics[:, f, :, c, gate_column].mean()), 3)
                         for c, condition in enumerate(runner.CONDITION_NAMES)} for f, family in enumerate(FAMILIES)},
            "evidence_frame_fraction": {family: round(float(diagnostics[:, f, :, :, evidence_column].mean()), 3)
                                        for f, family in enumerate(FAMILIES)}}


def attainable_closure(sources, libs, models, device):
    settings, perfect = design_settings(), ("familiar", "motion")
    held_out, polygons, references = compositions_shapes(settings), frozen_polygon_family(), ReferenceCache()
    weights = sources["memory"]["intensity_weights"]
    labels = runner.SOURCE_LABELS + ("uniform",) + tuple(f"{kind}_epsilon_{e:.3f}" for e in runner.EPSILON_GRID
                                                         for kind in ("split", "split_verified"))
    sse = np.zeros((len(FAMILIES), len(labels)))
    for scene in range(DESIGN_SCENES):
        keep = {}
        scene_evaluation_7_7c(settings, scene, models, references, polygons, held_out, libs, sources, device, keep)
        perception = intensity_probability(keep["frames"], keep["masks"], weights)
        for k, (f, s, c) in enumerate(keep["keys"]):
            hidden, truth = ~keep["masks"][k], keep["truths"][k]
            offsets, anchored = estimate_offsets(perception[k], keep["masks"][k])
            g = np.full(len(hidden), 1. if FAMILIES[f] in perfect else 0.)
            for familiar, broad in runner.PAIRS:
                pair = np.stack([keep["predictions"][f"hybrid_s{familiar}"][k], keep["predictions"][f"hybrid_broad_s{broad}"][k],
                                 keep["predictions"][f"smooth_s{broad}"][k],
                                 keep["predictions"][f"library_s{broad}"][k]]).astype(np.float64)
                losses, _ = verification_losses(perception[k], keep["masks"][k], offsets, anchored, pair)
                predictions = list(pair) + [pair.mean(0)]
                for epsilon in runner.EPSILON_GRID:
                    prior = np.stack([g, (1 - g) * epsilon, (1 - g) * epsilon, (1 - g) * (1 - 2 * epsilon)], -1)
                    with np.errstate(divide="ignore"):
                        log_prior = np.log(prior)                         # exact zeros of the perfect split -> -inf
                    predictions += [combine(pair, prior), combine(pair, arbiter_weights(log_prior, losses, runner.ETA))]
                for j, prediction in enumerate(predictions):
                    sse[f, j] += ((prediction - truth) ** 2)[hidden].sum()
    best = sse[:, :len(runner.SOURCE_LABELS)].min(1).sum()
    uniform = sse[:, labels.index("uniform")].sum()
    return {"best_source_by_family_on_these_scenes": {family: runner.SOURCE_LABELS[int(np.argmin(sse[f, :4]))]
                                                      for f, family in enumerate(FAMILIES)},
            "closure_of_a_perfect_split": {label: round(float((uniform - sse[:, j].sum()) / (uniform - best)), 3)
                                           for j, label in enumerate(labels) if label.startswith("split")},
            "gap_uniform_minus_best_relative_to_uniform": round(float((uniform - best) / uniform), 4)}


def main():
    sources = json.loads((runner.SOURCE_RUN / "calibration.json").read_text())       # the frozen Stage 7.7C calibration
    device = pick_device()
    libs, models = libraries(), load_networks(device)
    print(json.dumps({"1_2_timing_and_separation": timing_and_separation(sources, libs)}, indent=1), flush=True)
    gate, summary = gate_grid(sources, libs, models, device)
    print(json.dumps({"3_gate_grid": summary}, indent=1), flush=True)
    print(json.dumps({"3b_without_verification": validation_counterparts(sources, libs, models, device, gate)}, indent=1),
          flush=True)
    print(json.dumps({"4_transfer_design_check_seed": transfer(sources, gate, models, device)}, indent=1), flush=True)
    print(json.dumps({"5_attainable_closure_design_check_seed": attainable_closure(sources, libs, models, device)}, indent=1),
          flush=True)


if __name__ == "__main__":
    main()
