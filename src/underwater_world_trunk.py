"""Integrated Stages 9.3-9.8: the learned trunk (WorldTrunk) and its training loop.

Holds no seed literal. The campaign's seeds are in experiments/stage_9_integrated_train.py and
experiments/stage_9_integrated.py. The design is in research/stage_9/ROADMAP.md, "Integrated Stages 9.3-9.8".

**WorldTrunk** is SharedLatentNet (src/underwater_shared_latent.py, Stage 9.2) generalized, plus hypothesis heads:
- two sensor encoders (the PerceptionNet design) from 64 px down to the state resolution: three stride-2 blocks for an
  8 x 8 state, two for 16 x 16
- at every scale, the mean over the sensors present in that frame (9.2's fusion, unchanged)
- one ConvGRU shared state at the state resolution, 2 x width channels
- an occupancy decoder with fused skips and a skip-free sensor decoder (RGB and sonar features) that reads only the
  shared state, as in 9.2
- **added: K multiple-choice hypothesis heads** (one conv block on the occupancy decoder's last features, then K
  occupancy logit maps) and **head scores** (the shared state's spatial mean, then a linear layer to K logits). Each
  head is an alternative completion of the object at that frame. They are trained by relaxed winner-take-all, the
  collapse-resistant generator Stage 7 recommended after the CVAE collapsed (Stage 7.3).

The trunk reads public inputs only: FusionNet's packed inputs (src/underwater_fusion.py pack_tensors), with presence
read from the inputs (9.2's missing-sensor encoding). In the belief engine it only proposes hypotheses; its outputs are
never weights.

**Loss** (`trunk_loss`): 9.2's shared loss (occupancy BCE, withheld-camera RGB error, withheld-sonar feature error, each
divided by its scale) plus two terms fixed in advance:
- heads: per frame, the binary cross-entropy of every head; the head with the lowest gets weight 1 - HEAD_EPSILON and
  the others HEAD_EPSILON / (K - 1); divided by the occupancy scale
- head scores: cross-entropy of the scores against the winning head, divided by log K
"""
import copy
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from src.underwater_benchmark import STEPS
from src.underwater_models import ConvGRUCell, conv_block, parameter_count
from src.underwater_shared_latent import (
    LOSS_TERMS, SELECTION_ENCODINGS, SENSOR_CHANNELS, batch_tensors, present_flags, presence, shared_loss, term_sums,
    training_presence,
)

HEADS = 4
HEAD_EPSILON = .05
RETENTION_ENCODING = "sonar_first3"      # the acoustic-retention selection measure (9.2's first-k reveal, k = 3)
LAST_FRAME = STEPS - 1


# ----------------------------------------------------------------------------- the model

class TrunkEncoder(nn.Module):
    """The PerceptionNet encoder design for one sensor's 4 input channels, down to the state resolution."""

    def __init__(self, width, levels):
        super().__init__()
        self.levels = levels
        self.enc1 = conv_block(4, width)                             # 64 x 64
        self.enc2 = conv_block(width, 2 * width, stride=2)           # 32 x 32
        self.enc3 = conv_block(2 * width, 2 * width, stride=2)       # 16 x 16
        if levels == 3:
            self.enc4 = conv_block(2 * width, 2 * width, stride=2)   # 8 x 8

    def forward(self, x):
        e1 = self.enc1(x)
        e2 = self.enc2(e1)
        e3 = self.enc3(e2)
        return (e1, e2, e3, self.enc4(e3)) if self.levels == 3 else (e1, e2, e3)


class WorldTrunk(nn.Module):
    """SharedLatentNet generalized (width, state resolution) with K hypothesis heads and head scores.

    Input: packed [B, T, 64, 64, 7] (RGB 0-2, sonar features 3-5, coverage 6) and camera validity [B, T, 64, 64] bool.
    Output: (occupancy logits [B, T, 1, 64, 64], camera RGB [B, T, 3, 64, 64], sonar features [B, T, 3, 64, 64],
    shared states [B, T, 2 width, S, S], head logits [B, T, K, 64, 64], head-score logits [B, T, K]).
    """

    def __init__(self, width=32, state=8, heads=HEADS):
        super().__init__()
        if state not in (8, 16):
            raise ValueError("the shared state is 8 x 8 or 16 x 16")
        self.width, self.state, self.heads = width, state, heads
        self.levels = 3 if state == 8 else 2
        self.camera_encoder = TrunkEncoder(width, self.levels)
        self.sonar_encoder = TrunkEncoder(width, self.levels)
        self.memory = ConvGRUCell(2 * width)
        if self.levels == 3:
            self.dec3 = conv_block(4 * width, 2 * width)
            self.sensor3 = conv_block(2 * width, 2 * width)          # 16 x 16
        self.dec2 = conv_block(4 * width, width)
        self.dec1 = conv_block(2 * width, width)
        self.occupancy_head = nn.Conv2d(width, 1, 1)
        self.sensor2 = conv_block(2 * width, width)                  # 32 x 32
        self.sensor1 = conv_block(width, width)                      # 64 x 64
        self.sensor_head = nn.Conv2d(width, 2 * SENSOR_CHANNELS, 1)
        self.head_block = conv_block(width, width)
        self.head_maps = nn.Conv2d(width, heads, 1)
        self.head_scores = nn.Linear(2 * width, heads)

    def forward(self, packed, validity):
        batch, steps = packed.shape[:2]
        camera_present, sonar_present = present_flags(packed, validity)
        x = packed.flatten(0, 1).permute(0, 3, 1, 2)
        mask = validity.flatten(0, 1).unsqueeze(1).to(packed.dtype)
        camera_codes = self.camera_encoder(torch.cat([x[:, 0:3], mask], 1))
        sonar_codes = self.sonar_encoder(x[:, 3:7])
        pc = camera_present.flatten().to(packed.dtype)[:, None, None, None]
        ps = sonar_present.flatten().to(packed.dtype)[:, None, None, None]
        norm = torch.clamp(pc + ps, min=1.)
        fused = [(pc * c + ps * s) / norm for c, s in zip(camera_codes, sonar_codes)]
        codes = fused[-1].unflatten(0, (batch, steps))
        memory = torch.zeros_like(codes[:, 0])
        states = []
        for t in range(steps):                     # the only step that runs in time order
            memory = self.memory(codes[:, t], memory)
            states.append(memory)
        states = torch.stack(states, 1)
        h = states.flatten(0, 1)
        if self.levels == 3:
            e1, e2, e3, _ = fused
            d = self.dec3(torch.cat([F.interpolate(h, scale_factor=2), e3], 1))
            g = self.sensor3(F.interpolate(h, scale_factor=2))
        else:
            e1, e2, _ = fused
            d, g = h, h
        d = self.dec2(torch.cat([F.interpolate(d, scale_factor=2), e2], 1))
        d = self.dec1(torch.cat([F.interpolate(d, scale_factor=2), e1], 1))
        occupancy = self.occupancy_head(d).unflatten(0, (batch, steps))
        g = self.sensor2(F.interpolate(g, scale_factor=2))
        g = self.sensor1(F.interpolate(g, scale_factor=2))
        sensors = torch.sigmoid(self.sensor_head(g)).unflatten(0, (batch, steps))
        head_logits = self.head_maps(self.head_block(d)).unflatten(0, (batch, steps))
        score_logits = self.head_scores(h.mean((2, 3))).unflatten(0, (batch, steps))
        return (occupancy, sensors[:, :, :SENSOR_CHANNELS], sensors[:, :, SENSOR_CHANNELS:], states, head_logits,
                score_logits)


# ----------------------------------------------------------------------------- loss

def head_terms(head_logits, score_logits, target):
    """(relaxed winner-take-all head BCE sum, head-score cross-entropy sum, frame count, winners [B, T]).

    Per frame, each head's BCE is its mean over pixels. The winner (lowest BCE; ties to the lowest index) gets weight
    1 - HEAD_EPSILON, the others HEAD_EPSILON / (K - 1).
    """
    k = head_logits.shape[2]
    bce = F.binary_cross_entropy_with_logits(head_logits, target[:, :, None].expand_as(head_logits),
                                             reduction="none").mean((3, 4))            # [B, T, K]
    winners = bce.detach().argmin(2)
    weights = torch.full_like(bce, HEAD_EPSILON / max(k - 1, 1))
    weights.scatter_(2, winners[..., None], 1. - HEAD_EPSILON)
    wta = (weights * bce).sum(2).sum()
    scores = F.cross_entropy(score_logits.flatten(0, 1), winners.flatten(), reduction="sum")
    return wta, scores, float(bce.shape[0] * bce.shape[1]), winners


def trunk_loss(outputs, target, frames, masks, features, covered, camera_present, sonar_present, scales):
    """(training objective, its parts as floats). 9.2's shared loss on the first four outputs plus the head terms."""
    sums = term_sums(outputs[:4], target, frames, masks, features, covered, camera_present, sonar_present)
    base = shared_loss(sums, scales)
    wta, score_ce, frames_count, _ = head_terms(outputs[4], outputs[5], target)
    k = outputs[4].shape[2]
    heads = wta / frames_count / scales["occupancy"]
    head_scores = score_ce / frames_count / float(np.log(k))
    parts = {term: float(sums[term][0].detach()) / max(float(sums[term][1]), 1.) for term in LOSS_TERMS}
    parts.update(heads=float(wta.detach()) / frames_count, head_scores=float(score_ce.detach()) / frames_count)
    return base + heads + head_scores, parts


# ----------------------------------------------------------------------------- validation and selection

def validation_scores(model, data, boxes, coverage, scales, device, batch=32):
    """Per selection encoding: the objective (9.2's three terms plus the two head terms, each normalized as in training),
    the box Brier of the occupancy, and the head coverage (per frame, the lowest box Brier over the heads). Plus the
    acoustic retention (last-frame box Brier under RETENTION_ENCODING). Pixel-weighted over the whole set."""
    model.eval()
    covered = coverage > 0
    scores = {}
    with torch.no_grad():
        for name in SELECTION_ENCODINGS + (RETENTION_ENCODING,):
            camera_one, sonar_one = presence(name)
            totals = {term: [0., 0.] for term in LOSS_TERMS + ("heads", "head_scores")}
            brier = box_count = coverage_sum = last_brier = last_count = 0.
            for start in range(0, len(data["frames"]), batch):
                index = np.arange(start, min(start + batch, len(data["frames"])))
                camera = np.broadcast_to(camera_one, (len(index), STEPS)).copy()
                sonar = np.broadcast_to(sonar_one, (len(index), STEPS)).copy()
                packed, validity, target, frames, masks, features, c, s = batch_tensors(
                    data, index, camera, sonar, coverage, device)
                outputs = model(packed, validity)
                for term, (value, count) in term_sums(outputs[:4], target, frames, masks, features, covered, c,
                                                      s).items():
                    totals[term][0] += float(value)
                    totals[term][1] += float(count)
                wta, score_ce, n_frames, _ = head_terms(outputs[4], outputs[5], target)
                totals["heads"][0] += float(wta)
                totals["heads"][1] += n_frames
                totals["head_scores"][0] += float(score_ce)
                totals["head_scores"][1] += n_frames
                box = torch.from_numpy(boxes[index]).to(device)
                prob = torch.sigmoid(outputs[0][:, :, 0])
                brier += float(((prob - target) ** 2)[box].sum())
                box_count += float(box.sum())
                heads = torch.sigmoid(outputs[4])                                       # [B, T, K, H, W]
                per_head = (((heads - target[:, :, None]) ** 2) * box[:, :, None]).sum((3, 4))   # [B, T, K]
                coverage_sum += float(per_head.min(2).values.sum())
                last_brier += float(((prob[:, LAST_FRAME] - target[:, LAST_FRAME]) ** 2)[box[:, LAST_FRAME]].sum())
                last_count += float(box[:, LAST_FRAME].sum())
            terms = {term: (v / c if c else 0.) for term, (v, c) in totals.items()}
            objective = sum(terms[t] / scales[t] for t in LOSS_TERMS) + terms["heads"] / scales["occupancy"] \
                + terms["head_scores"] / float(np.log(model.heads))
            scores[name] = {"objective": float(objective), **{f"{t}_loss": terms[t] for t in terms},
                            "box_brier": brier / box_count, "head_coverage": coverage_sum / box_count,
                            "last_box_brier": last_brier / last_count}
    scores["objective_mean"] = float(np.mean([scores[name]["objective"] for name in SELECTION_ENCODINGS]))
    scores["arm_measures"] = arm_measures(scores)
    return scores


def arm_measures(scores):
    """The three 9.8 arm-selection measures of one validation pass (lower is better):
    box_brier (both sensors), retention (last-frame box Brier under RETENTION_ENCODING), head_coverage (mean over the
    selection encodings of the per-frame lowest head box Brier)."""
    return {"box_brier": scores["both"]["box_brier"],
            "retention": scores[RETENTION_ENCODING]["last_box_brier"],
            "head_coverage": float(np.mean([scores[name]["head_coverage"] for name in SELECTION_ENCODINGS]))}


def arm_score(measures, reference):
    """The 9.8 selection score of an arm: the mean over the three measures of (arm / reference arm). Lower is better."""
    return float(np.mean([measures[k] / reference[k] for k in ("box_brier", "retention", "head_coverage")]))


def selection_value(scores):
    value = float(scores["objective_mean"])
    return value if np.isfinite(value) else float("inf")


# ----------------------------------------------------------------------------- training

def initial_trunk(seed, network):
    """The untrained weights of one seed: torch.manual_seed(seed), then the model is built on the CPU."""
    torch.manual_seed(seed)
    return WorldTrunk(width=network["width"], state=network["state"], heads=network["heads"])


def train_trunk(seed, train, validation, validation_boxes, settings, arm, coverage, device, log=print):
    """The Stage 7.2 / 9.2 recipe (AdamW, cosine decay to 0, gradient clipping, 9.2's presence patterns) with WorldTrunk
    and trunk_loss. arm = {"width", "state", "heads", "epochs"}. Returns (model with the selected weights, history, best,
    initial state). Selection: the epoch with the lowest validation objective_mean (non-finite never wins, ties to the
    earliest epoch)."""
    config = settings["training"]
    scales = settings["loss"]["scales"]
    model = initial_trunk(seed, arm)
    initial = copy.deepcopy({k: v.cpu() for k, v in model.state_dict().items()})
    model = model.to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config["learning_rate"], weight_decay=config["weight_decay"])
    count = len(train["frames"])
    steps_per_epoch = count // config["batch_size"]
    total_steps = steps_per_epoch * arm["epochs"]
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: .5 * (1 + np.cos(np.pi * step / total_steps)))
    order_rng = np.random.default_rng(seed)
    coverage_t = torch.from_numpy(np.asarray(coverage, dtype=np.float32)).to(device)
    covered = coverage_t > 0
    history, best = [], None
    for epoch in range(arm["epochs"]):
        model.train()
        started, losses, part_means = time.time(), [], {}
        order = order_rng.permutation(count)
        pattern_rng = np.random.default_rng(np.random.SeedSequence([settings["presence"]["seed"], seed, epoch]))
        patterns = {}
        for step in range(steps_per_epoch):
            index = np.sort(order[step * config["batch_size"]:(step + 1) * config["batch_size"]])
            drawn = [training_presence(pattern_rng) for _ in index]
            camera = np.stack([d[0] for d in drawn])
            sonar = np.stack([d[1] for d in drawn])
            for d in drawn:
                patterns[d[2]] = patterns.get(d[2], 0) + 1
            packed, validity, target, frames, masks, features, c, s = batch_tensors(
                train, index, camera, sonar, coverage_t, device)
            loss, parts = trunk_loss(model(packed, validity), target, frames, masks, features, covered, c, s, scales)
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), config["gradient_clip"])
            optimizer.step()
            schedule.step()
            losses.append(loss.item())
            for key, value in parts.items():
                part_means.setdefault(key, []).append(value)
        scores = validation_scores(model, validation, validation_boxes, coverage_t, scales, device)
        total = sum(patterns.values())
        history.append({"epoch": epoch + 1, "train_objective": float(np.mean(losses)),
                        **{f"train_{k}": float(np.mean(v)) for k, v in part_means.items()},
                        "validation": scores, "pattern_shares": {k: v / total for k, v in sorted(patterns.items())},
                        "seconds": time.time() - started})
        m = scores["arm_measures"]
        log(f"trunk seed {seed} epoch {epoch + 1}: train {np.mean(losses):.5f} validation objective "
            f"{scores['objective_mean']:.5f}; box Brier both {m['box_brier']:.5f}, retention {m['retention']:.5f}, "
            f"head coverage {m['head_coverage']:.5f} ({time.time() - started:.0f} s)")
        value = selection_value(scores)
        if best is None or value < best["value"]:
            best = {"epoch": epoch + 1, "scores": scores, "value": value,
                    "state": copy.deepcopy({k: v.cpu() for k, v in model.state_dict().items()})}
    if not np.isfinite(best["value"]):
        raise FloatingPointError(f"trunk seed {seed}: no epoch has a finite validation objective")
    model.load_state_dict(best["state"])
    return model, history, best, initial


def checkpoint_record(seed, arm_name, arm, best, history, initial, model, experience):
    return {"state_dict": best["state"], "initial_state_dict": initial, "kind": "world_trunk", "seed": seed,
            "arm": arm_name, "network": {k: arm[k] for k in ("width", "state", "heads")}, "epochs": arm["epochs"],
            "experience": experience, "selected_epoch": best["epoch"], "selected_validation": best["scores"],
            "history": history, "parameters": parameter_count(model)}


# ----------------------------------------------------------------------------- inference

def load_trunk(path, device):
    """(WorldTrunk in eval mode on device, saved checkpoint dict)."""
    saved = torch.load(path, map_location="cpu", weights_only=False)
    model = WorldTrunk(**saved["network"])
    model.load_state_dict(saved["state_dict"])
    return model.to(device).eval(), saved


def predict_trunk(model, packed, validity, device, batch=16):
    """{occupancy [N, T, 64, 64], heads [N, T, K, 64, 64], head_probs [N, T, K], camera, sonar} float32.

    On MPS the result depends on how the inputs are batched, so callers pass a fixed, documented order and batch.
    """
    model.eval()
    out = {"occupancy": [], "heads": [], "head_probs": [], "camera": [], "sonar": []}
    with torch.no_grad():
        for start in range(0, len(packed), batch):
            f = torch.from_numpy(np.ascontiguousarray(packed[start:start + batch])).to(device)
            m = torch.from_numpy(np.ascontiguousarray(validity[start:start + batch])).to(device)
            occupancy, camera, sonar, _, heads, scores = model(f, m)
            out["occupancy"].append(torch.sigmoid(occupancy[:, :, 0]).cpu().numpy())
            out["heads"].append(torch.sigmoid(heads).cpu().numpy())
            out["head_probs"].append(torch.softmax(scores, -1).cpu().numpy())
            out["camera"].append(camera.permute(0, 1, 3, 4, 2).cpu().numpy())
            out["sonar"].append(sonar.permute(0, 1, 3, 4, 2).cpu().numpy())
    return {k: np.concatenate(v) for k, v in out.items()}
