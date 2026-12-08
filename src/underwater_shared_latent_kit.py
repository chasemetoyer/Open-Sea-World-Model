"""Stage 9 kit, evaluation side (built in Stage 9.2): two-way metamer edits, the PRIVILEGED sonar noise floor, and the
statistics of L1-L5 and their secondaries.

Holds no seed literal: the Stage 9.2 seeds are in experiments/stage_9_2_train.py and experiments/stage_9_2.py. The
training-side module is src/underwater_shared_latent.py. Stage 9.1's kit (src/underwater_fusion_kit.py) is reused
unchanged.

**Two-way metamer edits.** EVALUATOR-SIDE constructions that use latent geometry only. 9.1's rules (`metamer_pair`)
edit one way: camera pairs erase and sonar pairs add, so the edited member B is always the smaller object in camera
pairs and the larger in sonar pairs. The reverse rules here (`reverse_metamer_pair`) edit the other way, so object size
no longer tells which member was edited. Each reverse rule mirrors the other sensor's 9.1 rule:

| kind | 9.1 direction (`metamer_pair`, unchanged) | reverse direction (`reverse_metamer_pair`) |
|---|---|---|
| camera | erase the template pixels hidden by the strip in every frame | add the canvas pixels within EDIT_REACH of the object that the strip hides in every frame and that are not shadowed in every ping |
| sonar | add the canvas pixels within EDIT_REACH that every ray crosses only after its first hit, in every ping, and that the camera sees in some frame | erase the object pixels that carry no first hit and that rays cross only after their first hit, in every ping (`always_behind`), and that the camera sees in some frame |

- Every edited pixel of a reverse rule is visible to the other sensor in some frame or ping.
- The sonar reverse rule is accepted only if B's exact first hits equal A's in every ping (`same_first_hits`, the slab
  method that render_sonar uses).
- The size rules are 9.1's: at least MIN_EDIT edited template pixels, and an edited shape of at least MIN_AREA pixels.
- Candidates are rejected, never repaired. K1 then checks every accepted pair's rendered packets bit for bit.
- Doubly ambiguous pairs keep 9.1's rule only.

**The PRIVILEGED noise floor** (camera → sonar). The true scene's sonar features, averaged over FLOOR_DRAWS renders with
fresh noise seeds in the same acoustic condition. It is a bound, never an input.
- A fresh draw is independent of the scene's own noise, so its expected squared error against the actual features is
  the noise variance times (1 + 1 / FLOOR_DRAWS). `FLOOR_CORRECTION` removes that factor.
- The display is log-compressed, so a clean render would be a biased floor.
- K7: no floor draw reuses the scene's noise seed (`floor_noise_seeds` raises).
"""
from dataclasses import replace

import numpy as np

from src.underwater_benchmark import build_episode
from src.underwater_fusion_kit import (
    EDIT_REACH, MIN_AREA, MIN_EDIT, always_hidden, always_shadowed, dilate, metamer_pair, same_first_hits,
    template_window,
)
from src.underwater_sonar import ACOUSTIC_CONDITIONS, render_sonar
from src.underwater_sonar_perception import MIXED, OBSERVED, SHADOW, sonar_features

REVERSIBLE_KINDS = ("camera", "sonar")       # the kinds edited in both directions; "double" keeps 9.1's rule
EDIT_SIGNS = {("camera", 0): "erase", ("camera", 1): "add", ("sonar", 0): "add", ("sonar", 1): "erase",
              ("double", 0): "add"}       # (kind, direction) -> what B is: A minus the edit, or A plus it
FLOOR_DRAWS = 8
FLOOR_CORRECTION = FLOOR_DRAWS / (FLOOR_DRAWS + 1)
FOOTPRINT_CODES = (OBSERVED, MIXED, SHADOW)


# ----------------------------------------------------------------------------- two-way metamers (evaluator-side)

def always_behind(latent, size, pose, config):
    """Template pixels [size, size] of the object that carry no first hit, and that rays cross only after their first
    hit, in every ping.

    The first-hit pixels come from the slab method (experiments/stage_8_1.py hollow, on src/underwater_sonar.py
    first_hits). "Crossed only after a first hit" comes from experiments/stage_8_1.py shadow_fill on those first-hit
    pixels alone, which is independent of the slab method. `reverse_metamer_pair` re-checks every erasure exactly with
    first_hits.
    """
    from experiments.stage_8_1 import hollow, shadow_fill
    out = np.ones((size, size), dtype=bool)
    for t, state in enumerate(latent.states):
        occupancy = np.asarray(latent.occupancy[t], dtype=bool)
        front = hollow(occupancy, pose, config)
        out &= template_window(occupancy & ~front & shadow_fill(front, pose, config), state, size)
    return out


def reverse_edit(kind, template, hidden, shadowed=None, behind=None):
    """(edited template, edit mask) of one reverse rule. The masks are template coordinates [size, size]: hidden in every
    frame, shadowed in every ping (camera rule), behind every first hit in every ping (sonar rule)."""
    template = np.asarray(template, dtype=bool)
    if kind == "camera":
        near = dilate(template, EDIT_REACH) & ~template
        edit = near & hidden & ~shadowed
        return template | edit, edit
    if kind == "sonar":
        edit = template & behind & ~hidden
        return template & ~edit, edit
    raise ValueError(f"no reverse rule for metamer kind {kind}")


def reverse_metamer_pair(kind, draw, template, index, pose, config, label="metamer"):
    """(latent A, latent B, edit mask [size, size]) of one reverse rule on one scene draw, or (None, reason).

    A is the template's episode and B the edited one, built from the same draw on the same canvas, so they share the
    trajectory, every nuisance draw and the noise streams. Latent labels carry no seed.
    """
    template = np.asarray(template, dtype=bool)
    size = template.shape[0]
    a = build_episode(draw, template, f"{label}_a_{index}", label, index)
    hidden = always_hidden(a, size)
    if kind == "camera":
        edited, edit = reverse_edit(kind, template, hidden, shadowed=always_shadowed(a, size, pose, config))
    else:
        edited, edit = reverse_edit(kind, template, hidden, behind=always_behind(a, size, pose, config))
    if edit.sum() < MIN_EDIT:
        return None, "edit too small"
    if edited.sum() < MIN_AREA:
        return None, "edited shape too small"
    b = build_episode(draw, edited, f"{label}_b_{index}", label, index)
    if [(s.row, s.col) for s in a.states] != [(s.row, s.col) for s in b.states]:
        raise AssertionError("a metamer pair must share its trajectory")
    if kind == "sonar" and not same_first_hits(a, b, pose, config):
        return None, "first hits differ"
    return (a, b, edit), None


def two_way_pair(kind, direction, draw, template, index, pose, config, label="metamer"):
    """Direction 0: 9.1's rule (src/underwater_fusion_kit.py metamer_pair, unchanged). Direction 1: the reverse rule."""
    if direction == 0:
        return metamer_pair(kind, draw, template, index, pose, config, label)
    if kind not in REVERSIBLE_KINDS or direction != 1:
        raise ValueError(f"no direction {direction} for metamer kind {kind}")
    return reverse_metamer_pair(kind, draw, template, index, pose, config, label)


# ----------------------------------------------------------------------------- the PRIVILEGED noise floor

def floor_noise_seeds(latent, floor_seed, first_index, draws=FLOOR_DRAWS):
    """The noise seeds (floor_seed, first_index + m, 2) of the floor's draws m < draws.

    K7: raises unless every draw's (seed, index), the part the sonar reads, differs from the scene's own.
    """
    seeds = [(int(floor_seed), int(first_index) + m, 2) for m in range(draws)]
    scene = tuple(int(x) for x in latent.noise_seed[:2])
    if any(seed[:2] == scene for seed in seeds):
        raise AssertionError("K7: a noise-floor draw reuses the scene's noise seed")
    return seeds


def noise_floor_features(latent, condition, floor_seed, first_index, pose, config, draws=FLOOR_DRAWS):
    """PRIVILEGED: [T, 64, 64, 3] float64, the mean sonar features of the true scene over `draws` fresh noise draws in
    one acoustic condition."""
    total = None
    for seed in floor_noise_seeds(latent, floor_seed, first_index, draws):
        packets, _ = render_sonar(replace(latent, noise_seed=seed), pose, config,
                                  {condition: ACOUSTIC_CONDITIONS[condition]}, with_truth=False)
        features = sonar_features(packets[condition].images, pose, config).astype(np.float64)
        total = features if total is None else total + features
    return total / draws


# ----------------------------------------------------------------------------- regions and errors

def acoustic_footprint(codes_a, codes_b):
    """EVALUATOR-ONLY [T, 64, 64] bool: observed, mixed or shadow in either partner (the L1 pixels)."""
    return np.isin(codes_a, FOOTPRINT_CODES) | np.isin(codes_b, FOOTPRINT_CODES)


def masked_sse(prediction, target, mask):
    """Squared error summed over the masked pixels and every channel, in float64. prediction and target
    [..., H, W, C]; mask [..., H, W] bool, broadcastable."""
    error = ((np.asarray(prediction, dtype=np.float64) - np.asarray(target, dtype=np.float64)) ** 2).sum(-1)
    return float(error[np.broadcast_to(mask, error.shape)].sum())


def masked_brier(probability, truth, mask):
    """The Brier score summed over the masked pixels, in float64."""
    error = (np.asarray(probability, dtype=np.float64) - np.asarray(truth, dtype=np.float64)) ** 2
    return float(error[np.broadcast_to(mask, error.shape)].sum())


# ----------------------------------------------------------------------------- L3: encoding agreement

def centring_mean(states):
    """[T, C, 8, 8] float64: the mean over episodes of states [N, T, C, 8, 8] (the validation mean of one sensor)."""
    return np.asarray(states, dtype=np.float64).mean(0)


def unit_frames(states, mean):
    """[N, T, D] float64: each frame's state minus the sensor's mean, scaled to unit length (a zero vector stays
    zero)."""
    centred = (np.asarray(states, dtype=np.float64) - mean[None]).reshape(len(states), len(mean), -1)
    norm = np.linalg.norm(centred, axis=-1, keepdims=True)
    return np.divide(centred, norm, out=np.zeros_like(centred), where=norm > 0)


def similarity(a, b):
    """[N_a, N_b]: the cosine similarity of unit_frames a [N_a, T, D] and b [N_b, T, D], averaged over frames."""
    return np.einsum("itd,jtd->ij", a, b) / a.shape[1]


def two_choice(own, other):
    """1 where own > other, 0.5 where equal, else 0 (a two-choice trial; for L3 own is the true pairing's
    similarity). NaN where either side is NaN, so an undefined trial is never counted as lost."""
    own, other = np.asarray(own, dtype=np.float64), np.asarray(other, dtype=np.float64)
    out = np.where(own > other, 1., np.where(own == other, .5, 0.))
    return np.where(np.isnan(own) | np.isnan(other), np.nan, out)


def agreement_trials(camera_units, sonar_units, other):
    """Two-choice scores [N, 2] (camera-anchored, sonar-anchored) for N sequences: the roadmap's per-anchor form, a
    secondary since 2026-12-07 (pair_trials is L3's primary form).

    Trial i asks whether the camera-only state of sequence i is closer to its own sonar-only state than to sequence
    other[i]'s, and the reverse. other is the partner for L3, or another scene or family for the references.
    """
    sim = similarity(camera_units, sonar_units)
    i, j = np.arange(len(sim)), np.asarray(other)
    return np.stack([two_choice(sim[i, i], sim[i, j]), two_choice(sim[i, i], sim[j, i])], 1)


def pair_choice(sim, other):
    """[N] the pair-level matching trial by its definition, on a similarity matrix sim [N, N] (rows: the first
    sensor's sequences, columns: the second's): is the true matching of sequence i and j = other[i] more similar in
    total than the swapped one, sim[i, i] + sim[j, j] > sim[i, j] + sim[j, i]? pair_trials computes the same trial."""
    sim = np.asarray(sim, dtype=np.float64)
    i, j = np.arange(len(sim)), np.asarray(other)
    return two_choice(sim[i, i] + sim[j, j], sim[i, j] + sim[j, i])


def pair_trials(first, second, other):
    """[N] L3's primary trial, computed from differences: 1, 0.5 or 0 as <a_i - a_j, b_i - b_j> is positive, zero or
    negative, for j = other[i], over every element of a = first and b = second ([N, ...] float arrays).

    In real arithmetic this inner product is a positive multiple of sim[i, i] + sim[j, j] - sim[i, j] - sim[j, i],
    both for the frame-mean cosine of unit frames (similarity; the factor is T) and for the negative mean squared
    difference of decoded outputs (the factor is half the element count), so its sign decides pair_choice's trial.
    What i and j share cancels, and a pair whose inputs to one sensor gave bit-identical arrays is an exact tie.
    """
    a = np.asarray(first, dtype=np.float64).reshape(len(first), -1)
    b = np.asarray(second, dtype=np.float64).reshape(len(second), -1)
    j = np.asarray(other)
    return two_choice(np.einsum("ik,ik->i", a - a[j], b - b[j]), 0.)


# ----------------------------------------------------------------------------- L4 and L5: metamer flags

def flag_scores(residual, brier):
    """[P] per pair: 1 when the member with the larger cross-modal residual also has the larger blind-sensor Brier, 0
    when it has the smaller, 0.5 when either quantity ties. residual and brier are [P, 2] (member A, member B)."""
    residual, brier = np.asarray(residual, dtype=np.float64), np.asarray(brier, dtype=np.float64)
    return (1 + np.sign(residual[:, 1] - residual[:, 0]) * np.sign(brier[:, 1] - brier[:, 0])) / 2


def flag_qualifiers(residual, brier, sizes, min_pairs=10):
    """The pre-registered L4 and L5 qualifiers. sizes [P, 2]: each member's object pixels summed over frames.

    - edited_share: the share of pairs whose disfavoured member (the larger Brier) is B, the edited one (ties 0.5)
    - larger and smaller: the flag share over pairs whose disfavoured member has more, or fewer, object pixels than the
      other (pairs with a Brier tie are in neither)
    - follows_belief: both subgroup shares exceed 0.5 with at least min_pairs pairs each
    """
    brier, sizes = np.asarray(brier, dtype=np.float64), np.asarray(sizes)
    scores = flag_scores(residual, brier)
    sign = np.sign(brier[:, 1] - brier[:, 0])
    out = {"edited_share": float(np.mean((1 + sign) / 2)) if len(sign) else None}
    disfavoured_larger = np.where(sign > 0, sizes[:, 1] > sizes[:, 0], sizes[:, 0] > sizes[:, 1])
    for name, chosen in (("larger", (sign != 0) & disfavoured_larger), ("smaller", (sign != 0) & ~disfavoured_larger)):
        out[f"{name}_pairs"] = int(chosen.sum())
        out[f"{name}_share"] = float(scores[chosen].mean()) if chosen.any() else None
    out["follows_belief"] = bool(all(out[f"{n}_share"] is not None and out[f"{n}_share"] > .5
                                     and out[f"{n}_pairs"] >= min_pairs for n in ("larger", "smaller")))
    return out


# ----------------------------------------------------------------------------- the discrepancy detector

def auroc(positive, negative):
    """The probability that a positive score exceeds a negative one, plus half the probability of a tie (Mann-Whitney
    U / (n_pos n_neg)). NaN when either set is empty."""
    positive = np.asarray(positive, dtype=np.float64).ravel()
    negative = np.sort(np.asarray(negative, dtype=np.float64).ravel())
    if not len(positive) or not len(negative):
        return float("nan")
    below = np.searchsorted(negative, positive, side="left")
    tied = np.searchsorted(negative, positive, side="right") - below
    return float((below + .5 * tied).sum() / (len(positive) * len(negative)))
