"""Stage 8.5: optical against acoustic perception on the same latent scenes (shared code; no fusion).

Holds no seed literal: the Stage 8.5 seeds are in experiments/stage_8_5.py.

Optical side. Stage 7.7C's scene evaluation (experiments/stage_7_7c.py `scene_evaluation`, called unchanged with its
`keep` record) gives every Stage 7.7C predictor per pixel. `optical_combinations` reproduces Stage 7.7E's combination
step (experiments/stage_7_7e.py `scene_evaluation`) exactly: perception, motion and novelty recomputed from the frames,
the novelty prior, Stage 7.7D verification, and the six combined predictors.

Acoustic side. `acoustic_condition_predictions` reproduces Stage 8.4's composition (experiments/stage_8_4.py
`scene_evaluation`) exactly for one sequence and acoustic condition, from the same building blocks.

Both replicas are tested against their source studies' own region sums (tests/test_stage_8_5.py).

Evaluator-only (PRIVILEGED inputs, never given to a predictor):
- `evidence_cells`: every pixel and frame by optical evidence (inside the camera's validity mask, i.e. not under the
  strip) and acoustic evidence (the true acoustic evidence: an observed object pixel or a wholly lit pixel)
- `range_bands`: each pixel's distance from the sonar, in three bands fixed by the geometry
"""
import numpy as np

from src.underwater_arbitration import arbiter_weights, log_prior_trust, novelty_features
from src.underwater_memory import estimate_offsets
from src.underwater_sonar_imagination import calibrated, imagination_features, source_stack
from src.underwater_sonar_perception import LIT, OBSERVED
from src.underwater_verification import combine, trust_weights, verification_losses

CELLS = ("both", "optical_only", "acoustic_only", "neither")
COMBINED = ("uniform", "mixture", "fixed_prior", "novelty_gate", "novelty_verified", "arbiter")


# ----------------------------------------------------------------------------- optical: Stage 7.7E combination

def optical_combinations(keep, perception, calibration, libs, pairs):
    """Stage 7.7E's combined predictors for every key of a Stage 7.7C `keep` record.

    keep: experiments/stage_7_7c.py scene_evaluation's record (keys, masks, predictions, ...); perception: Stage 7.7A
    intensity_probability of keep's frames and masks; calibration: Stage 7.7E's (sources, eta, novelty_tau, gate);
    libs: Stage 7.7C libraries; pairs: Stage 7.7D PAIRS (familiar seed, broad seed). Returns ({name: [keys, pairs, T, H,
    W] float64}, novelty [keys, T], prior trust in the familiar network [keys, T], novelty evidence frames [keys, T]).
    """
    masks, predictions = keep["masks"], keep["predictions"]
    alpha, tau, gate = calibration["sources"]["memory"]["alpha"], calibration["novelty_tau"], calibration["gate"]
    fixed, eta = gate["fixed_prior"], calibration["eta"]
    out = {name: np.zeros((len(keep["keys"]), len(pairs)) + masks.shape[1:]) for name in COMBINED}
    novelties, gates = np.zeros(masks.shape[:2]), np.zeros(masks.shape[:2])
    evidences = np.zeros(masks.shape[:2], dtype=bool)
    for k in range(len(keep["keys"])):
        offsets, anchored = estimate_offsets(perception[k], masks[k])
        novelty, evidence = novelty_features(perception[k], masks[k], offsets, anchored, alpha, libs["library"],
                                             libs["library_familiar"], tau)
        log_prior = log_prior_trust(novelty, gate["a"], gate["b"], gate["epsilon"])
        prior = np.exp(log_prior)
        log_fixed = log_prior_trust(np.zeros_like(novelty), fixed["a"], 0., fixed["epsilon"])
        for i, (familiar, broad) in enumerate(pairs):
            pair = np.stack([predictions[f"hybrid_s{familiar}"][k], predictions[f"hybrid_broad_s{broad}"][k],
                             predictions[f"smooth_s{broad}"][k], predictions[f"library_s{broad}"][k]]).astype(np.float64)
            losses, _ = verification_losses(perception[k], masks[k], offsets, anchored, pair)
            verified_weights = arbiter_weights(log_prior, losses, eta)
            weights = verified_weights if gate["verification"] else prior
            fixed_eta = eta if fixed["verification"] else 0.
            out["uniform"][k, i] = pair.mean(0)
            out["mixture"][k, i] = combine(pair, trust_weights(losses, eta))
            out["fixed_prior"][k, i] = combine(pair, arbiter_weights(log_fixed, losses, fixed_eta))
            out["novelty_gate"][k, i] = combine(pair, prior)
            out["novelty_verified"][k, i] = combine(pair, verified_weights)
            out["arbiter"][k, i] = combine(pair, weights)
        novelties[k], gates[k], evidences[k] = novelty, prior[:, 0], evidence
    return out, novelties, gates, evidences


# ----------------------------------------------------------------------------- acoustic: Stage 8.4 composition

def acoustic_perfect(q, true_evidence, positions, alpha, libs, priors, fallback, min_count):
    """PRIVILEGED perfect-evidence memory and priors of one sequence (Stage 8.4): (memory, remembered, unknown, smooth,
    library)."""
    always = np.ones(len(q), dtype=bool)
    memory, remembered, features = imagination_features(q, true_evidence, positions, always, alpha,
                                                        {"library": (libs["library"], (priors["library_perfect"]["tau"],))},
                                                        fallback, min_count)
    return (memory, remembered, features["unknown"], calibrated(features, "smooth", priors, "smooth_perfect"),
            calibrated(features, "library", priors, "library_perfect"))


def acoustic_condition_predictions(features, familiar_nets, broad_nets, reader, alpha, libs, calibration, coverage, pose,
                                   perfect, oracle, fallback, min_count):
    """Stage 8.4's predictors for one sequence in one acoustic condition, composed exactly as experiments/stage_8_4.py
    scene_evaluation composes them: ({instance name: [T, H, W] float64}, diagnostics dict).

    features [T, 64, 64, 3]; familiar_nets, broad_nets: per pair [T, 64, 64] network outputs; perfect: the output of
    acoustic_perfect (PRIVILEGED); oracle: the family oracle's occupancy (PRIVILEGED)."""
    priors, gate, eta = calibration["priors"], calibration["gate"], calibration["eta"]["eta"]
    fixed = gate["fixed_prior"]
    p, evidence = reader.read(features, coverage, pose)
    offsets, anchored = estimate_offsets(p, evidence)
    grid = {"library": (libs["library"], (priors["library"]["tau"],)),
            "library_familiar": (libs["library_familiar"], (priors["library_familiar"]["tau"],))}
    memory, remembered, feats = imagination_features(p, evidence, offsets, anchored, alpha, grid, fallback, min_count)
    unknown = feats["unknown"]
    smooth, library = calibrated(feats, "smooth", priors), calibrated(feats, "library", priors)
    library_familiar = calibrated(feats, "library_familiar", priors)
    novelty, novelty_frames = novelty_features(p, evidence, offsets, anchored, alpha, libs["library"],
                                               libs["library_familiar"], calibration["novelty_tau"])
    log_prior = log_prior_trust(novelty, gate["a"], gate["b"], gate["epsilon"])
    prior = np.exp(log_prior)
    log_fixed = log_prior_trust(np.zeros_like(novelty), fixed["a"], 0., fixed["epsilon"])
    memory_p, remembered_p, unknown_p, smooth_p, library_p = perfect
    preds = {"family_oracle": oracle}
    for i, (familiar_i, broad_i) in enumerate(zip(familiar_nets, broad_nets)):
        familiar_i, broad_i = np.asarray(familiar_i, dtype=np.float64), np.asarray(broad_i, dtype=np.float64)
        sources = source_stack(memory, remembered, unknown, familiar_i, broad_i, smooth, library)
        losses, _ = verification_losses(p, evidence, offsets, anchored, sources)
        verified_weights = arbiter_weights(log_prior, losses, eta)
        weights = verified_weights if gate["verification"] else prior
        base_p = np.where(remembered_p, memory_p, broad_i)
        j = i + 1
        preds.update({
            f"network_{j}": familiar_i, f"broad_network_{j}": broad_i, f"hybrid_{j}": sources[0],
            f"hybrid_broad_{j}": sources[1], f"smooth_{j}": sources[2], f"library_{j}": sources[3],
            f"library_familiar_{j}": np.where(unknown, library_familiar, sources[1]),
            f"hybrid_broad_perfect_{j}": base_p, f"smooth_perfect_{j}": np.where(unknown_p, smooth_p, base_p),
            f"library_perfect_{j}": np.where(unknown_p, library_p, base_p),
            f"uniform_{j}": sources.mean(0), f"mixture_{j}": combine(sources, trust_weights(losses, eta)),
            f"fixed_prior_{j}": combine(sources, arbiter_weights(log_fixed, losses, eta if fixed["verification"] else 0.)),
            f"novelty_gate_{j}": combine(sources, prior), f"novelty_verified_{j}": combine(sources, verified_weights),
            f"arbiter_{j}": combine(sources, weights)})
    diagnostics = {"novelty": novelty, "novelty_frames": novelty_frames, "familiar_gate": prior[:, 0],
                   "evidence": evidence, "remembered": remembered, "unknown": unknown, "answer": feats["answer"],
                   "relaxed": feats["relaxed_library"], "offsets": offsets, "anchored": anchored}
    return preds, diagnostics


# ----------------------------------------------------------------------------- evaluator-only cells and bands

def evidence_cells(camera_mask, codes):
    """EVALUATOR-ONLY [T, 64, 64] int8 index into CELLS: optical evidence = inside the camera's validity mask; acoustic
    evidence = an observed object pixel or a wholly lit pixel (Stage 8.2 acoustic regions)."""
    optical = np.asarray(camera_mask, dtype=bool)
    acoustic = (np.asarray(codes) == OBSERVED) | (np.asarray(codes) == LIT)
    out = np.full(optical.shape, CELLS.index("neither"), dtype=np.int8)
    out[optical & acoustic] = CELLS.index("both")
    out[optical & ~acoustic] = CELLS.index("optical_only")
    out[~optical & acoustic] = CELLS.index("acoustic_only")
    return out


def pixel_distances(pose, resolution=64, pixel_size=.1):
    """Distance [64, 64] in m from the sonar to each pixel centre (pixel (row, col) centre at ((col + .5), (row + .5))
    x pixel_size, the Stage 8.1 world frame)."""
    rows, cols = np.mgrid[:resolution, :resolution]
    return np.hypot((cols + .5) * pixel_size - pose.x, (rows + .5) * pixel_size - pose.y)


def range_bands(pose, edges, resolution=64, pixel_size=.1):
    """[64, 64] int band index of each pixel's distance from the sonar, bands [edges[i], edges[i + 1])."""
    distance = pixel_distances(pose, resolution, pixel_size)
    return np.clip(np.searchsorted(np.asarray(edges, dtype=np.float64), distance, side="right") - 1, 0, len(edges) - 2)
