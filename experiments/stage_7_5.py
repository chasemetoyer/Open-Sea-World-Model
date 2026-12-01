"""Stage 7.5: evidence-driven belief revision (calibrate, evaluate, report, verify).

Usage, from the repository root:
  .venv/bin/python experiments/stage_7_5.py --write-protocol
  .venv/bin/python experiments/stage_7_5.py --output results/stage_7_5/<new folder>
  .venv/bin/python experiments/stage_7_5.py --smoke --output results/stage_7_5/<new smoke folder>
  .venv/bin/python experiments/stage_7_5.py --verify results/stage_7_5/<folder>

No new network is trained. Each "agent" pairs a Stage 7.2 frame-only network
(its evidence about visible pixels) with a Stage 7.3 structured network (its
amortized proposal of new hypotheses). Beliefs are over the 60,000 familiar
trajectory hypotheses; the agent's prior about the object's identity is
manipulated, and evidence is degraded, blacked out or made to conflict.
"""
import argparse
from dataclasses import asdict
import hashlib
import importlib.metadata
import itertools
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.stage_7_2 import clean_json, fmt, interval, log, nanmean, pick_device, sha, write_json
from experiments.stage_7_4 import build_references
from src.underwater_belief import METHODS, Proposal, TrajectoryCatalog, exact_posterior, learned_evidence, run_particles
from src.underwater_benchmark import (
    CARDINAL_VELOCITIES, FAMILIAR_SHAPES, STEPS, TEST_SEEDS, VALIDATION_SEED, array_sha256, build_episode,
    draw_scene, familiar_dataset, standard_templates,
)
from src.underwater_environment import CONDITIONS, render_sensor
from src.underwater_generative import catalog_logits, familiar_state_labels, structured_net
from src.underwater_metrics import paired_bootstrap
from src.underwater_models import PerceptionNet

PROTOCOL_FILE = ROOT / "research" / "stage_7_5" / "protocol.json"
RESULTS_DIR = ROOT / "results" / "stage_7_5"
MANIFEST = ROOT / "research" / "stage_7" / "protected_sha256_before_stage_7_5.json"
SOURCES = ("src/underwater_environment.py", "src/underwater_benchmark.py", "src/underwater_models.py",
           "src/underwater_reference.py", "src/underwater_metrics.py", "src/underwater_generative.py",
           "src/underwater_forecast.py", "src/underwater_belief.py", "experiments/stage_7_2.py",
           "experiments/stage_7_3.py", "experiments/stage_7_4.py", "experiments/stage_7_5.py", "tests/test_stage_7_5.py")
SCENARIOS = ("standard", "blackout", "conflict")
PRIORS = {"correct": .95, "neutral": .5, "incorrect": .25, "strongly_incorrect": .05}  # prior P(true identity)
CONDITION_NAMES = tuple(CONDITIONS)
INFERENCE = METHODS + ("exact", "reference")
FRAME_METRICS = ("p_true_template", "p_true_trajectory", "near_true_present", "true_present", "ever_generated",
                 "ever_proposed", "ess", "unique", "occupancy_brier", "placement_tv")
BETA_GRID = (1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2, .1, .3, 1.)
CONTRASTS = [
    {"id": "H1_regenerative_vs_persistent_recovery", "first": "regenerative", "second": "persistent", "prior": "strongly_incorrect", "scenario": "standard", "metric": "final_p_true_template"},
    {"id": "H1_regenerative_vs_resample_recovery", "first": "regenerative", "second": "resample", "prior": "strongly_incorrect", "scenario": "standard", "metric": "final_p_true_template"},
    {"id": "H1_regenerative_vs_fresh_recovery", "first": "regenerative", "second": "fresh", "prior": "strongly_incorrect", "scenario": "standard", "metric": "final_p_true_template"},
    {"id": "H2_regenerative_vs_fresh_brier", "first": "regenerative", "second": "fresh", "prior": "neutral", "scenario": "standard", "metric": "mean_occupancy_brier"},
    {"id": "H2_regenerative_vs_exact_brier", "first": "regenerative", "second": "exact", "prior": "neutral", "scenario": "standard", "metric": "mean_occupancy_brier"},
    {"id": "H3_blackout_retention", "first": "regenerative", "second": "resample", "prior": "neutral", "scenario": "blackout", "metric": "final_p_true_template"},
    {"id": "H4_conflict_resistance", "first": "regenerative", "second": "resample", "prior": "neutral", "scenario": "conflict", "metric": "final_p_true_template"},
    {"id": "H4_conflict_dip", "first": "regenerative", "second": "exact", "prior": "neutral", "scenario": "conflict", "metric": "conflict_min_p_true_template"},
    {"id": "H5_learned_vs_reference", "first": "exact", "second": "reference", "prior": "strongly_incorrect", "scenario": "standard", "metric": "final_p_true_template"},
]


# ----------------------------------------------------------------------------- protocol and protection

def protected_files():
    # Only earlier, finished work is protected. Excluded: living Stage-7 files, this stage, Stage 7.6 drafts,
    # and Stage 7.4 (it may still be evaluating; it is independent of 7.5 and verified by its own hashes).
    skip = ("research/stage_7/PROGRESS.md", "research/stage_7/hypothesis_status.json",
            "research/stage_7/completion_manifest.json", "research/stage_7/STAGE_7_REPORT.md",
            "experiments/stage_7_manifest.py", "research/stage_7_5/", "results/stage_7_5/",
            "experiments/stage_7_5.py", "tests/test_stage_7_5.py", "src/underwater_belief.py",
            "research/stage_7_6/", "experiments/stage_7_6.py", "tests/test_stage_7_6.py",
            "src/underwater_discovery.py", "results/stage_7_6/", "research/stage_7_4/", "results/stage_7_4/")
    files = {}
    for folder in ("checkpoints", "data", "experiments", "research", "results", "src", "tests"):
        for path in sorted((ROOT / folder).rglob("*")):
            name = str(path.relative_to(ROOT))
            if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store" and not name.startswith(skip):
                files[name] = sha(path)
    for name in ("readme.md", ".gitignore"):
        files[name] = sha(ROOT / name)
    return files


def check_protected():
    manifest = json.loads(MANIFEST.read_text())
    changed = [name for name, digest in manifest.items() if not (ROOT / name).is_file() or sha(ROOT / name) != digest]
    if changed:
        raise AssertionError(f"Protected files changed: {changed}")
    return {"verified_files": len(manifest), "changed_files": changed}


def protocol_settings(smoke=False, stage_7_3_run="results/stage_7_3/20261128_imagination_v1"):
    settings = {
        "stage": "7.5", "version": 1, "smoke": smoke, "test_seed": TEST_SEEDS["7.5"], "test_scenes": 96,
        "shapes": FAMILIAR_SHAPES, "conditions": {n: asdict(c) for n, c in CONDITIONS.items()},
        "occlusion_fractions": (.10, .25, .40),
        "agents": [{"frame_only": f"results/stage_7_2/20261128_perception_v1/checkpoints/frame_only_seed{a}.pt",
                    "structured": f"{stage_7_3_run}/checkpoints/structured_seed{b}.pt"}
                   for a, b in ((72011, 73021), (72012, 73022), (72013, 73023))],
        "scenarios": {"standard": "unmodified sensor packets",
                      "blackout": "frames 3, 4, 5 fully invalid (temporary loss of visibility; reappears at frame 6)",
                      "conflict": "frames 4, 5 replaced by the same scene rendered with the other familiar shape (conflicting evidence)"},
        "priors": PRIORS, "prior_form": "P(true template) as given, uniform over positions and velocities within each template",
        "particles": 128, "proposal_uniform_mixture": .1, "ess_threshold": .5,
        "methods": {"fresh": "importance sampling from the amortized proposal each frame, full-history target",
                    "persistent": "sampled from the prior at frame 0, reweighted only",
                    "resample": "persistent + multinomial resampling when ESS < N/2",
                    "regenerative": "resample + one independent Metropolis-Hastings move per particle per frame",
                    "exact": "enumeration of all 60,000 hypotheses under the same learned likelihood and prior",
                    "reference": "PRIVILEGED enumeration under the simulator likelihood (known renderer), same prior"},
        "budget": "every particle method: N proposals and 2N full-history target evaluations per frame (discarded by persistent/resample)",
        "likelihood": "tempered learned evidence: beta * sum over visible pixels in the mask of [logit q - logit base], q = Stage 7.2 frame-only output, base = 0.05",
        "beta_calibration": {"grid": BETA_GRID, "data": "first 256 validation episodes (seed 720200)",
                             "rule": "smallest beta whose mean exact log p(true trajectory at the last frame) is within 0.05 nats of the grid maximum"},
        "near_true": "same template, same velocity, position within 1 pixel (Chebyshev) at that frame",
        "failure_modes": "for a final P(true template) <= 0.5: exact also fails -> evidence/model; near-true never generated -> cannot generate; "
                         "proposed but never accepted (regenerative) -> cannot accept; present earlier but not at the end -> cannot retain; else insufficient probability",
        "frame_metrics": FRAME_METRICS, "bootstrap": {"replicates": 2000, "seed": 750900}, "contrasts": CONTRASTS,
    }
    if smoke:
        settings.update(test_scenes=2, particles=32, test_seed=799750)  # smoke never touches test data
        settings["agents"] = settings["agents"][:1]
        settings["beta_calibration"] = dict(settings["beta_calibration"], data="first 16 validation episodes")
        settings["bootstrap"] = {"replicates": 50, "seed": 750900}
    return json.loads(json.dumps(settings))


def write_protocol(stage_7_3_run):
    if PROTOCOL_FILE.exists():
        raise FileExistsError(f"{PROTOCOL_FILE} is frozen; it is never overwritten")
    write_json(PROTOCOL_FILE, protocol_settings(stage_7_3_run=stage_7_3_run))
    print(f"wrote {PROTOCOL_FILE}  sha256={sha(PROTOCOL_FILE)}")


def snapshot_protected():
    """Hash all earlier work right before this stage's test evaluation."""
    if MANIFEST.exists():
        raise FileExistsError(f"{MANIFEST} is frozen; it is never overwritten")
    write_json(MANIFEST, protected_files())
    print(f"wrote {MANIFEST.name} ({len(json.loads(MANIFEST.read_text()))} files)")


# ----------------------------------------------------------------------------- agents

def load_agent(entry, device):
    frame_only = PerceptionNet(temporal=False)
    frame_only.load_state_dict(torch.load(ROOT / entry["frame_only"], map_location="cpu", weights_only=False)["state_dict"])
    structured = structured_net()
    structured.load_state_dict(torch.load(ROOT / entry["structured"], map_location="cpu", weights_only=False)["state_dict"])
    return frame_only.to(device).eval(), structured.to(device).eval()


def agent_outputs(agent, frames, masks, device):
    """Frame-only occupancy [N,T,H,W] and structured current-state probabilities [N,T,states]."""
    frame_only, structured = agent
    out_p, out_q = [], []
    with torch.no_grad():
        for start in range(0, len(frames), 16):
            f = torch.from_numpy(np.ascontiguousarray(frames[start:start + 16])).to(device)
            m = torch.from_numpy(np.ascontiguousarray(masks[start:start + 16])).to(device)
            out_p.append(torch.sigmoid(frame_only(f, m)[:, :, 0]).cpu().double().numpy())
            out_q.append(torch.softmax(catalog_logits(structured(f, m)).cpu().double(), -1).numpy())
    return np.concatenate(out_p), np.concatenate(out_q)


def calibrate_beta(agent, catalog, settings, device):
    """Pick the evidence temperature on validation data only (rule fixed in the protocol)."""
    count = 16 if settings["smoke"] else 256
    data = familiar_dataset(VALIDATION_SEED, count)
    labels = familiar_state_labels(VALIDATION_SEED, count)
    prob, _ = agent_outputs(agent, data["frames"], data["masks"], device)
    templates = catalog.templates
    log_prior = np.full(catalog.size, -np.log(catalog.size))
    scores = {}
    for beta in BETA_GRID:
        values = []
        for i in range(count):
            evidence = learned_evidence(prob[i], data["masks"][i], np.full((64, 64), .05), templates, beta)
            truth = true_hypothesis_from_label(catalog, labels[i, 0])
            values.append(exact_posterior(catalog.frame_scores(evidence), log_prior)[-1][truth])
        scores[beta] = float(np.mean(values))
    best = max(scores.values())
    chosen = min(beta for beta, value in scores.items() if value >= best - .05)
    return chosen, scores


def true_hypothesis_from_label(catalog, label):
    """Catalog label of frame 0 (template, velocity, position) -> trajectory hypothesis index."""
    template = label // (len(CARDINAL_VELOCITIES) * catalog.free ** 2)
    row = label % (len(CARDINAL_VELOCITIES) * catalog.free ** 2)  # velocity * P + start position
    return template * catalog.rows + row


# ----------------------------------------------------------------------------- scenarios

def scenario_episode(seed, scene, shape_index, scenario, condition, templates):
    """Sensor packet, truth occupancy and true hypothesis for one scenario episode."""
    fraction = (.10, .25, .40)[scene % 3]
    draw = draw_scene(seed, scene, occlusion_fraction=fraction)
    name = FAMILIAR_SHAPES[shape_index]
    latent = build_episode(draw, templates[name], name, f"test_{seed}", scene)
    packet = render_sensor(latent, CONDITIONS[condition])
    frames, masks = packet.frames.copy(), packet.masks.copy()
    if scenario == "blackout":
        frames[3:6] = 0.
        masks[3:6] = False
    elif scenario == "conflict":
        other = FAMILIAR_SHAPES[1 - shape_index]
        decoy = render_sensor(build_episode(draw, templates[other], other, f"test_{seed}", scene), CONDITIONS[condition])
        frames[4:6] = decoy.frames[4:6]
    return frames, masks, latent, draw


def run_episode(catalog, prob, state_q, visible, truth_h, truth_occupancy, beta, log_ref, settings, seed):
    """All priors x methods for one episode: dict (prior, method) -> [T, metrics] array.

    Every (prior, method) run gets its own random stream derived from `seed`, so any
    single run can be replayed on its own.
    """
    evidence = learned_evidence(prob, visible, np.full((64, 64), .05), catalog.templates, beta)
    scores = catalog.frame_scores(evidence)  # shared by every prior and method
    proposals = [Proposal(catalog, state_q[t], t, settings["proposal_uniform_mixture"]) for t in range(STEPS)]
    true_template = catalog.template_of(truth_h)
    every = np.arange(catalog.size)
    out = {}
    for p, (prior_name, p_true) in enumerate(PRIORS.items()):
        template_prior = np.where(np.arange(catalog.count) == true_template, p_true, (1 - p_true) / (catalog.count - 1))
        log_prior = np.log(np.repeat(template_prior, catalog.rows) / catalog.rows)
        exact = exact_posterior(scores, log_prior)
        exact_masses = [catalog.placement_mass(every, np.exp(exact[t]), t) for t in range(STEPS)]
        out[(prior_name, "exact")] = enumeration_metrics(catalog, exact, exact_masses, truth_h, truth_occupancy)
        with np.errstate(invalid="ignore"):
            reference = [lr + log_prior for lr in log_ref]
            reference = [r - r.max() - np.log(np.exp(r - r.max()).sum()) for r in reference]
        reference_masses = [catalog.placement_mass(every, np.exp(reference[t]), t) for t in range(STEPS)]
        out[(prior_name, "reference")] = enumeration_metrics(catalog, reference, reference_masses, truth_h, truth_occupancy)
        for m, method in enumerate(METHODS):
            rng = np.random.default_rng(list(seed) + [p, m])
            records = run_particles(method, catalog, scores, log_prior, proposals, settings["particles"], rng)
            out[(prior_name, method)] = particle_metrics(catalog, records, exact_masses, truth_h, truth_occupancy)
    return out


def near_true(catalog, h, truth_h, t):
    j, position = catalog.placement(h, t)
    tj, tpos = catalog.placement(np.array([truth_h]), t)
    rows, cols = np.divmod(position, catalog.free)
    t_row, t_col = divmod(int(tpos[0]), catalog.free)
    same_velocity = catalog.velocity[h % catalog.rows, t] == catalog.velocity[truth_h % catalog.rows, t]
    return (j == tj[0]) & same_velocity & (np.abs(rows - t_row) <= 1) & (np.abs(cols - t_col) <= 1)


def enumeration_metrics(catalog, log_posteriors, masses, truth_h, truth_occupancy):
    out = np.full((STEPS, len(FRAME_METRICS)), np.nan)
    for t, log_post in enumerate(log_posteriors):
        weights = np.exp(log_post)
        occupancy = catalog.occupancy_from_mass(masses[t])
        out[t, FRAME_METRICS.index("p_true_template")] = weights.reshape(catalog.count, -1).sum(1)[catalog.template_of(truth_h)]
        out[t, FRAME_METRICS.index("p_true_trajectory")] = weights[truth_h]
        out[t, FRAME_METRICS.index("occupancy_brier")] = np.mean((occupancy - truth_occupancy[t]) ** 2)
    return out


def particle_metrics(catalog, records, exact_masses, truth_h, truth_occupancy):
    out = np.full((STEPS, len(FRAME_METRICS)), np.nan)
    generated = proposed = False
    for t, record in enumerate(records):
        h, w = record["particles"], record["weights"]
        near = near_true(catalog, h, truth_h, t)
        generated |= bool(near.any())
        proposed |= bool(near_true(catalog, record["proposed"], truth_h, t).any())
        mass = catalog.placement_mass(h, w, t)
        values = {"p_true_template": w[catalog.template_of(h) == catalog.template_of(truth_h)].sum(),
                  "p_true_trajectory": w[h == truth_h].sum(), "near_true_present": float(near.any()),
                  "true_present": float((h == truth_h).any()), "ever_generated": float(generated),
                  "ever_proposed": float(proposed), "ess": record["ess"], "unique": len(np.unique(h)),
                  "occupancy_brier": np.mean((catalog.occupancy_from_mass(mass) - truth_occupancy[t]) ** 2),
                  "placement_tv": .5 * np.abs(mass - exact_masses[t]).sum()}
        for name, value in values.items():
            out[t, FRAME_METRICS.index(name)] = value
    return out


def evaluate(settings, device, output, log_path):
    templates = standard_templates(FAMILIAR_SHAPES)
    catalog = TrajectoryCatalog(np.stack([templates[n] for n in FAMILIAR_SHAPES]))
    references = build_references()
    agents = [load_agent(entry, device) for entry in settings["agents"]]
    betas = []
    for a, agent in enumerate(agents):
        beta, scores = calibrate_beta(agent, catalog, settings, device)
        betas.append({"beta": beta, "validation_scores": scores})
        log(f"agent {a}: beta {beta} (validation mean log p(true trajectory) {scores[beta]:.3f})", log_path)
    scenes = settings["test_scenes"]
    shape = (scenes, len(FAMILIAR_SHAPES), len(SCENARIOS), len(CONDITION_NAMES), len(agents), len(PRIORS), len(INFERENCE), STEPS, len(FRAME_METRICS))
    metrics = np.full(shape, np.nan, dtype=np.float32)
    digest = hashlib.sha256()
    started = time.time()
    for scene in range(scenes):
        for s, scenario, c in itertools.product(range(len(FAMILIAR_SHAPES)), range(len(SCENARIOS)), range(len(CONDITION_NAMES))):
            frames, masks, latent, draw = scenario_episode(settings["test_seed"], scene, s, SCENARIOS[scenario], CONDITION_NAMES[c], templates)
            digest.update(array_sha256(frames, masks, latent.occupancy).encode())
            free = catalog.free
            truth_h = s * catalog.rows + CARDINAL_VELOCITIES.index(draw.velocity) * free * free \
                + latent.states[0].row * free + latent.states[0].col
            weights = references[CONDITION_NAMES[c]].trajectory_weights(frames, masks, (2,))[2]  # uniform prior
            with np.errstate(divide="ignore"):
                log_ref = [np.log(weights[t]).reshape(-1) for t in range(STEPS)]
            for a, agent in enumerate(agents):
                prob, state_q = agent_outputs(agent, frames[None], masks[None], device)
                result = run_episode(catalog, prob[0], state_q[0], masks, truth_h, latent.occupancy, betas[a]["beta"],
                                     log_ref, settings, [751000, scene, s, scenario, c, a])
                for (prior_name, method), values in result.items():
                    metrics[scene, s, scenario, c, a, list(PRIORS).index(prior_name), INFERENCE.index(method)] = values
        if scene % 5 == 0 or scene == scenes - 1:
            log(f"evaluated scene {scene + 1}/{scenes} ({time.time() - started:.0f} s)", log_path)
    np.savez_compressed(output / "raw_metrics.npz", metrics=metrics, frame_metrics=np.array(FRAME_METRICS),
                        inference=np.array(INFERENCE), priors=np.array(list(PRIORS)), scenarios=np.array(SCENARIOS),
                        conditions=np.array(CONDITION_NAMES), shapes=np.array(FAMILIAR_SHAPES))
    return betas, digest.hexdigest()


# ----------------------------------------------------------------------------- statistics

EPISODE_MEASURES = ("final_p_true_template", "recovered", "revision_frame", "mean_occupancy_brier", "final_p_true_trajectory",
                    "ever_generated", "retained", "mean_ess", "mean_unique", "mean_placement_tv",
                    "conflict_min_p_true_template", "blackout_end_p_true_template")


def episode_measures(values):
    """Per-episode summaries from frame metrics [..., T, metrics]."""
    p = values[..., FRAME_METRICS.index("p_true_template")]
    final = p[..., -1]
    above = p > .5
    stays = np.flip(np.logical_and.accumulate(np.flip(above, -1), -1), -1)  # above 0.5 from this frame on
    first = np.where(stays.any(-1), stays.argmax(-1), np.nan)
    present = values[..., FRAME_METRICS.index("near_true_present")]
    out = {"final_p_true_template": final, "recovered": (final > .5).astype(float), "revision_frame": first,
           "mean_occupancy_brier": values[..., FRAME_METRICS.index("occupancy_brier")].mean(-1),
           "final_p_true_trajectory": values[..., -1, FRAME_METRICS.index("p_true_trajectory")],
           "ever_generated": values[..., -1, FRAME_METRICS.index("ever_generated")],
           "retained": np.where(values[..., -1, FRAME_METRICS.index("ever_generated")] > 0, present[..., -1], np.nan),
           "mean_ess": nanmean(values[..., FRAME_METRICS.index("ess")], axis=-1),
           "mean_unique": nanmean(values[..., FRAME_METRICS.index("unique")], axis=-1),
           "mean_placement_tv": nanmean(values[..., FRAME_METRICS.index("placement_tv")], axis=-1),
           "conflict_min_p_true_template": p[..., 4:6].min(-1), "blackout_end_p_true_template": p[..., 5]}
    return np.stack([out[m] for m in EPISODE_MEASURES], -1)


def failure_modes(raw):
    """Why a method ends with P(true template) <= 0.5 (counts over episodes and agents)."""
    metrics = raw["metrics"].astype(float)
    exact_final = metrics[..., INFERENCE.index("exact"), -1, FRAME_METRICS.index("p_true_template")]
    out = {}
    for method in METHODS:
        m = metrics[..., INFERENCE.index(method), :, :]
        final = m[..., -1, FRAME_METRICS.index("p_true_template")]
        failed = final <= .5
        generated = m[..., -1, FRAME_METRICS.index("ever_generated")] > 0
        proposed = m[..., -1, FRAME_METRICS.index("ever_proposed")] > 0
        present = m[..., -1, FRAME_METRICS.index("near_true_present")] > 0
        evidence = failed & (exact_final <= .5)
        not_generated = failed & ~evidence & ~generated
        not_accepted = failed & ~evidence & ~generated & proposed if method == "regenerative" else np.zeros_like(failed)
        not_retained = failed & ~evidence & generated & ~present
        underweighted = failed & ~evidence & generated & present
        out[method] = {}
        for p, prior in enumerate(raw["priors"]):
            for sc, scenario in enumerate(raw["scenarios"]):
                select = (slice(None), slice(None), sc, slice(None), slice(None), p)
                out[method][f"{prior}/{scenario}"] = {
                    "episodes": int(failed[select].size), "failed": int(failed[select].sum()),
                    "evidence_or_model": int(evidence[select].sum()), "cannot_generate": int((not_generated & ~not_accepted)[select].sum()),
                    "cannot_accept": int(not_accepted[select].sum()), "cannot_retain": int(not_retained[select].sum()),
                    "insufficient_probability": int(underweighted[select].sum())}
    return out


def summarize(raw, settings):
    measures = episode_measures(raw["metrics"].astype(float))  # [scene, shape, scenario, cond, agent, prior, inference, measure]
    per_scene = nanmean(nanmean(measures, axis=4), axis=1)    # agents and the two shapes averaged within scene
    summary = {"measures": EPISODE_MEASURES, "table": {}, "curves": {}, "failure_modes": failure_modes(raw), "contrasts": []}
    for sc, scenario in enumerate(SCENARIOS):
        for p, prior in enumerate(PRIORS):
            key = f"{prior}/{scenario}"
            summary["table"][key] = {}
            summary["curves"][key] = {}
            for i, method in enumerate(INFERENCE):
                pooled = nanmean(per_scene[:, sc, :, p, i], axis=1)  # conditions pooled
                summary["table"][key][method] = {m: mean_or_none(pooled[:, k]) for k, m in enumerate(EPISODE_MEASURES)}
                summary["table"][key][method]["by_condition"] = {
                    cond: {m: mean_or_none(per_scene[:, sc, c, p, i, k]) for k, m in enumerate(("final_p_true_template", "recovered", "mean_occupancy_brier"))}
                    for c, cond in enumerate(CONDITION_NAMES)}
                curve = raw["metrics"][:, :, sc, :, :, p, i, :, FRAME_METRICS.index("p_true_template")].astype(float)
                summary["curves"][key][method] = [mean_or_none(curve[..., t]) for t in range(STEPS)]
    for spec in CONTRASTS:
        sc, p, k = SCENARIOS.index(spec["scenario"]), list(PRIORS).index(spec["prior"]), EPISODE_MEASURES.index(spec["metric"])
        result = dict(spec)
        for c, condition in enumerate(list(CONDITION_NAMES) + ["all"]):
            values = nanmean(per_scene[:, sc, :, p], axis=1) if condition == "all" else per_scene[:, sc, c, p]
            d = values[:, INFERENCE.index(spec["first"]), k] - values[:, INFERENCE.index(spec["second"]), k]
            result[condition] = paired_bootstrap(d, settings["bootstrap"]["replicates"], settings["bootstrap"]["seed"])
        summary["contrasts"].append(result)
    return clean_json(summary)


def mean_or_none(values):
    values = np.asarray(values, dtype=float)
    finite = np.isfinite(values)
    return float(values[finite].mean()) if finite.any() else None


# ----------------------------------------------------------------------------- figures and report

def make_figures(output, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(SCENARIOS), len(PRIORS), figsize=(4.2 * len(PRIORS), 3.4 * len(SCENARIOS)), sharey=True)
    for row, scenario in enumerate(SCENARIOS):
        for col, prior in enumerate(PRIORS):
            ax = axes[row, col]
            for method in INFERENCE:
                curve = summary["curves"][f"{prior}/{scenario}"][method]
                ax.plot(range(1, STEPS + 1), [np.nan if v is None else v for v in curve], "o-", ms=3, label=method)
            if scenario == "blackout":
                ax.axvspan(3.5, 6.5, color="#dddddd")
            if scenario == "conflict":
                ax.axvspan(4.5, 6.5, color="#f3d6d6")
            ax.axhline(.5, color="k", lw=.6, ls="--")
            ax.set_title(f"{scenario}, prior {prior} ({PRIORS[prior]:.2f})", fontsize=9)
            ax.set_xlabel("frames observed")
            ax.set_ylabel("P(true identity)")
    handles, names = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, names, loc="lower center", ncol=len(INFERENCE), fontsize=9)
    fig.tight_layout(rect=(0, .05, 1, 1))
    fig.savefig(output / "belief_curves.png", dpi=130)
    plt.close(fig)


def write_report(output, summary, settings, info):
    lines = ["# Stage 7.5 executed report — evidence-driven belief revision", "",
             "Generated from `raw_metrics.npz`. Interpretation: `research/stage_7_5/README.md`. Means over scenes "
             "(two familiar shapes, agents averaged within scene), conditions pooled unless stated. `reference` is privileged.", "",
             f"Evidence temperatures chosen on validation: {[b['beta'] for b in info['betas']]}.", ""]
    for key, table in summary["table"].items():
        lines += [f"## {key}", "", "| method | final P(true id) | recovered | revision frame | mean Brier | final P(true traj) | ever generated | retained | ESS | unique | TV | conflict min | blackout end |",
                  "|---|" + "---:|" * 12]
        for method, row in table.items():
            lines.append(f"| {method} | " + " | ".join(fmt(row[m], 3) for m in EPISODE_MEASURES) + " |")
        lines.append("")
    lines += ["## Failure modes (final P(true identity) <= 0.5; episodes x agents)", "",
              "| method | prior/scenario | failed / total | evidence or model | cannot generate | cannot accept | cannot retain | insufficient probability |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for method, rows in summary["failure_modes"].items():
        for key, row in rows.items():
            lines.append(f"| {method} | {key} | {row['failed']} / {row['episodes']} | {row['evidence_or_model']} | {row['cannot_generate']} | "
                         f"{row['cannot_accept']} | {row['cannot_retain']} | {row['insufficient_probability']} |")
    lines += ["", "## Prespecified contrasts (first − second; scene-paired bootstrap 95% interval)", "",
              "| id | clean | low | high | all |", "|---|---|---|---|---|"]
    for entry in summary["contrasts"]:
        lines.append(f"| {entry['id']} | " + " | ".join(interval(entry[c], 3) for c in list(CONDITION_NAMES) + ["all"]) + " |")
    lines += ["", f"Device: {info['device']}. Protected files verified: {info['protected']['verified_files']}.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


# ----------------------------------------------------------------------------- run and verify

def run(output, smoke, stage_7_3_run):
    output = output.resolve()
    try:
        output.relative_to(RESULTS_DIR)
    except ValueError:
        raise ValueError("output must be a folder under results/stage_7_5") from None
    if output.exists():
        raise FileExistsError("output exists; use a new folder")
    settings = protocol_settings(smoke, stage_7_3_run)
    if not smoke and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("settings differ from the frozen protocol")
    protected = check_protected() if MANIFEST.exists() else None
    if not smoke and protected is None:
        raise FileNotFoundError("take the protected-file snapshot first (--snapshot-protected)")
    output.mkdir(parents=True)
    log_path = output / "execution.log"
    device = pick_device()
    write_json(output / "protocol_used.json", settings)
    write_json(output / "environment.json", {
        "python": platform.python_version(), "device": str(device),
        "versions": {name: importlib.metadata.version(name) for name in ("numpy", "torch", "matplotlib", "pillow")},
        "frozen_protocol_sha256": None if smoke else sha(PROTOCOL_FILE),
        "source_sha256": {name: sha(ROOT / name) for name in SOURCES},
        "agent_checkpoint_sha256": {path: sha(ROOT / path) for entry in settings["agents"] for path in entry.values()}})
    log(f"Stage 7.5 run -> {output} (smoke={smoke}, device={device})", log_path)
    betas, test_hash = evaluate(settings, device, output, log_path)
    write_json(output / "dataset_sha256.json", {"test": test_hash})
    summary = summarize(dict(np.load(output / "raw_metrics.npz")), settings)
    write_json(output / "summary.json", summary)
    make_figures(output, summary)
    info = {"device": str(device), "betas": betas, "protected": check_protected() if protected is not None else {"verified_files": 0}}
    write_report(output, summary, settings, info)
    write_json(output / "run_info.json", info)
    write_json(output / "artifact_sha256.json", {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*"))
                                                 if p.is_file() and p.name not in ("artifact_sha256.json", "execution.log")})
    log("done", log_path)


def verify(output):
    """Read-only: artifact/source hashes, summary reconstruction."""
    output = output.resolve()
    settings = json.loads((output / "protocol_used.json").read_text())
    manifest = json.loads((output / "artifact_sha256.json").read_text())
    for name, digest in manifest.items():
        if sha(output / name) != digest:
            raise AssertionError(f"artifact changed: {name}")
    environment = json.loads((output / "environment.json").read_text())
    for name, digest in {**environment["source_sha256"], **environment["agent_checkpoint_sha256"]}.items():
        if sha(ROOT / name) != digest:
            raise AssertionError(f"source or checkpoint changed: {name}")
    if not settings["smoke"] and json.loads(PROTOCOL_FILE.read_text()) != settings:
        raise AssertionError("frozen protocol differs from the protocol used")
    if summarize(dict(np.load(output / "raw_metrics.npz")), settings) != json.loads((output / "summary.json").read_text()):
        raise AssertionError("summary does not reconstruct from raw metrics")
    result = {"artifacts_verified": len(manifest), "summary_reconstructed": True,
              "protected": check_protected() if MANIFEST.exists() else None}
    print(json.dumps(result, indent=1))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write-protocol", action="store_true")
    mode.add_argument("--snapshot-protected", action="store_true")
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--stage-7-3-run", default="results/stage_7_3/20261128_imagination_v1")
    args = parser.parse_args()
    if args.write_protocol:
        write_protocol(args.stage_7_3_run)
    elif args.snapshot_protected:
        snapshot_protected()
    elif args.verify:
        verify(args.verify)
    else:
        run(args.output, args.smoke, args.stage_7_3_run)


if __name__ == "__main__":
    main()
