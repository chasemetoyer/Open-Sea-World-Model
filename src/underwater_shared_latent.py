"""Stage 9 (built in Stage 9.2): SharedLatentNet, its presence patterns, its loss and its training loop.

Holds no seed literal. The Stage 9.2 seeds are in experiments/stage_9_2_train.py and experiments/stage_9_2.py. This is the
training-side module, pinned by the Stage 9.2 training protocol. The evaluation-side helpers are in
src/underwater_shared_latent_kit.py.

**Public inputs only.** The model reads exactly FusionNet's packed inputs (src/underwater_fusion.py pack_inputs and
pack_tensors, unchanged), split by sensor:
- camera: RGB, zero under the strip, and the validity mask
- sonar: sonar_features (mean, max and min of the scan-converted display) and the config-only coverage map

It never sees the latent episode, the AcousticTruth, the Stage 8.5 evaluator cells or noise_seed.

**Presence is public.** It is read from the inputs themselves, with 9.1's missing-sensor encoding:
- A missing camera frame has an all-false validity mask. A natural frame always has valid pixels, because the strip
  covers at most 29 of 64 columns.
- A missing ping has zero coverage. The coverage map is positive on the tile.

**The model** (`SharedLatentNet`):
- two sensor encoders, each the PerceptionNet encoder design (64 → 8 px), with separate weights
- at every scale, the mean over the sensors present in that frame. With one sensor present, the fused features are that
  sensor's encoding, so camera-only and sonar-only encodings share one space.
- one ConvGRU memory at 8 × 8: the shared latent state
- an occupancy decoder with skips from the fused features (the PerceptionNet decoder design, as in FusionNet)
- a skip-free sensor decoder that reads only the shared state, with an RGB head and a sonar-feature head. The shared
  state is then the only path from one sensor to the other's prediction.

**Loss** (`shared_loss`). Each term is divided by its scale (`loss_scales`, the loss of the training-mean predictor),
then the three are summed with equal weights. The weights are fixed in advance.
- occupancy: binary cross-entropy on every pixel of every frame
- camera: squared error of the RGB prediction on valid pixels, only on frames where the camera is withheld
- sonar: squared error of the feature prediction on covered pixels, only on frames where the sonar is withheld

**Test encodings** (`presence`): both, camera_only, sonar_only, none, sonar_first{k} and camera_first{k}. In
sonar_first{k} the camera is present throughout and the sonar only for the first k frames; camera_first{k} is the
reverse. **Training** draws one pattern per episode and epoch (`training_presence`).
"""
import copy
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from src.underwater_benchmark import STEPS
from src.underwater_fusion import pack_tensors
from src.underwater_memory import pixel_categories
from src.underwater_models import ConvGRUCell, conv_block, parameter_count

WIDTH = 32
FIRST_COUNTS = (1, 3, 6)     # the training draws of k in sonar_first{k} and camera_first{k}
TRAINING_PATTERNS = (("both", .25), ("camera_only", .20), ("sonar_only", .20), ("none", .05),
                     ("sonar_first", .10), ("camera_first", .10), ("random_dropout", .10))
RANDOM_DROPOUT = .25         # per-frame probability that a sensor is missing, independently for each sensor
SELECTION_ENCODINGS = ("both", "camera_only", "sonar_only")
LOSS_TERMS = ("occupancy", "camera", "sonar")
SENSOR_CHANNELS = 3          # RGB; sonar mean, max and min


# ----------------------------------------------------------------------------- presence

def presence(name, steps=STEPS):
    """(camera_present [T] bool, sonar_present [T] bool) of a test encoding."""
    on, off = np.ones(steps, dtype=bool), np.zeros(steps, dtype=bool)
    fixed = {"both": (on, on), "camera_only": (on, off), "sonar_only": (off, on), "none": (off, off)}
    if name in fixed:
        camera, sonar = fixed[name]
        return camera.copy(), sonar.copy()
    for prefix in ("sonar_first", "camera_first"):
        if name.startswith(prefix):
            k = int(name[len(prefix):])
            if not 0 <= k <= steps:
                raise ValueError(f"bad reveal count in {name}")
            first = np.arange(steps) < k
            return (on.copy(), first) if prefix == "sonar_first" else (first, on.copy())
    raise ValueError(f"unknown encoding {name}")


def training_presence(rng, steps=STEPS):
    """(camera_present [T], sonar_present [T], pattern name) for one training episode, drawn from TRAINING_PATTERNS."""
    names = [name for name, _ in TRAINING_PATTERNS]
    probabilities = np.array([p for _, p in TRAINING_PATTERNS])
    name = names[int(rng.choice(len(names), p=probabilities / probabilities.sum()))]
    if name in ("both", "camera_only", "sonar_only", "none"):
        camera, sonar = presence(name, steps)
    elif name in ("sonar_first", "camera_first"):
        camera, sonar = presence(f"{name}{int(rng.choice(FIRST_COUNTS))}", steps)
    else:
        camera, sonar = rng.random(steps) >= RANDOM_DROPOUT, rng.random(steps) >= RANDOM_DROPOUT
    return camera, sonar, name


def present_flags(packed, validity):
    """(camera_present [B, T] bool, sonar_present [B, T] bool) read from FusionNet's packed inputs: an all-false
    validity mask is a missing camera frame, zero coverage (channel 6) a missing ping."""
    return validity.flatten(2).any(2), (packed[..., 6] > 0).flatten(2).any(2)


# ----------------------------------------------------------------------------- the model

class SensorEncoder(nn.Module):
    """The PerceptionNet encoder design (64 → 8 px) for one sensor's 4 input channels."""

    def __init__(self, width=WIDTH):
        super().__init__()
        self.enc1 = conv_block(4, width)                         # 64 x 64
        self.enc2 = conv_block(width, 2 * width, stride=2)       # 32 x 32
        self.enc3 = conv_block(2 * width, 2 * width, stride=2)   # 16 x 16
        self.enc4 = conv_block(2 * width, 2 * width, stride=2)   # 8 x 8

    def forward(self, x):
        e1 = self.enc1(x)
        e2 = self.enc2(e1)
        e3 = self.enc3(e2)
        return e1, e2, e3, self.enc4(e3)


class SharedLatentNet(nn.Module):
    """Two sensor encoders, fused by the mean over present sensors, one ConvGRU shared state at 8 x 8, an occupancy
    decoder with fused skips and a skip-free sensor decoder that reads only the shared state.

    Input: packed [B, T, 64, 64, 7] from src/underwater_fusion.py pack_inputs (RGB 0-2, sonar features 3-5, coverage 6)
    and the camera validity [B, T, 64, 64] bool.
    Output: (occupancy logits [B, T, 1, 64, 64], camera RGB [B, T, 3, 64, 64] in (0, 1), sonar features
    [B, T, 3, 64, 64] in (0, 1), shared states [B, T, 2 * width, 8, 8]).
    """

    def __init__(self, width=WIDTH):
        super().__init__()
        self.width = width
        self.camera_encoder = SensorEncoder(width)
        self.sonar_encoder = SensorEncoder(width)
        self.memory = ConvGRUCell(2 * width)
        self.dec3 = conv_block(4 * width, 2 * width)
        self.dec2 = conv_block(4 * width, width)
        self.dec1 = conv_block(2 * width, width)
        self.occupancy_head = nn.Conv2d(width, 1, 1)
        self.sensor3 = conv_block(2 * width, 2 * width)   # 16 x 16
        self.sensor2 = conv_block(2 * width, width)       # 32 x 32
        self.sensor1 = conv_block(width, width)           # 64 x 64
        self.sensor_head = nn.Conv2d(width, 2 * SENSOR_CHANNELS, 1)

    def forward(self, packed, validity):
        batch, steps = packed.shape[:2]
        camera_present, sonar_present = present_flags(packed, validity)
        x = packed.flatten(0, 1).permute(0, 3, 1, 2)                                # [BT, 7, H, W]
        mask = validity.flatten(0, 1).unsqueeze(1).to(packed.dtype)
        camera_codes = self.camera_encoder(torch.cat([x[:, 0:3], mask], 1))
        sonar_codes = self.sonar_encoder(x[:, 3:7])
        pc = camera_present.flatten().to(packed.dtype)[:, None, None, None]
        ps = sonar_present.flatten().to(packed.dtype)[:, None, None, None]
        norm = torch.clamp(pc + ps, min=1.)
        e1, e2, e3, e4 = [(pc * c + ps * s) / norm for c, s in zip(camera_codes, sonar_codes)]
        codes = e4.unflatten(0, (batch, steps))
        memory = torch.zeros_like(codes[:, 0])
        states = []
        for t in range(steps):   # the only step that runs in time order
            memory = self.memory(codes[:, t], memory)
            states.append(memory)
        states = torch.stack(states, 1)
        h = states.flatten(0, 1)
        d = self.dec3(torch.cat([F.interpolate(h, scale_factor=2), e3], 1))
        d = self.dec2(torch.cat([F.interpolate(d, scale_factor=2), e2], 1))
        d = self.dec1(torch.cat([F.interpolate(d, scale_factor=2), e1], 1))
        occupancy = self.occupancy_head(d).unflatten(0, (batch, steps))
        g = self.sensor3(F.interpolate(h, scale_factor=2))
        g = self.sensor2(F.interpolate(g, scale_factor=2))
        g = self.sensor1(F.interpolate(g, scale_factor=2))
        sensors = torch.sigmoid(self.sensor_head(g)).unflatten(0, (batch, steps))
        return occupancy, sensors[:, :, :SENSOR_CHANNELS], sensors[:, :, SENSOR_CHANNELS:], states


# ----------------------------------------------------------------------------- loss

def loss_scales(occupancy, frames, masks, features, coverage, chunk=256):
    """The loss of the training-mean predictor for each term, in float64: {occupancy, camera, sonar}.

    - occupancy: the binary cross-entropy of the mean occupancy over every pixel of every frame
    - camera: the mean over RGB channels of each channel's variance over valid pixels
    - sonar: the same for the three sonar features over covered pixels (coverage > 0)
    Accumulated in fixed chunks of episodes, so the result depends only on the arrays.
    """
    covered = np.asarray(coverage) > 0
    occupied, pixels = 0, 0
    sums = {"camera": np.zeros(3), "sonar": np.zeros(3)}
    squares = {"camera": np.zeros(3), "sonar": np.zeros(3)}
    counts = {"camera": 0, "sonar": 0}
    for start in range(0, len(occupancy), chunk):
        stop = start + chunk
        occ = np.asarray(occupancy[start:stop], dtype=bool)
        occupied += int(occ.sum())
        pixels += occ.size
        valid = np.asarray(masks[start:stop], dtype=bool)
        rgb = np.asarray(frames[start:stop], dtype=np.float64)[valid]
        sums["camera"] += rgb.sum(0)
        squares["camera"] += (rgb ** 2).sum(0)
        counts["camera"] += len(rgb)
        sonar = np.asarray(features[start:stop], dtype=np.float64)[:, :, covered]
        sonar = sonar.reshape(-1, 3)
        sums["sonar"] += sonar.sum(0)
        squares["sonar"] += (sonar ** 2).sum(0)
        counts["sonar"] += len(sonar)
    p = occupied / pixels
    out = {"occupancy": float(-(p * np.log(p) + (1 - p) * np.log(1 - p)))}
    for name in ("camera", "sonar"):
        mean = sums[name] / counts[name]
        out[name] = float(np.mean(squares[name] / counts[name] - mean ** 2))
    return out


def term_sums(outputs, target, frames, masks, features, covered, camera_present, sonar_present):
    """Summed loss terms and their element counts, as tensors: {term: (sum, count)}.

    target [B, T, H, W] float occupancy; frames and features [B, T, H, W, 3]; masks [B, T, H, W] bool; covered [H, W]
    bool; camera_present and sonar_present [B, T] bool. The sensor terms count only frames where that sensor is
    withheld from the input, on its observed pixels.
    """
    occupancy, camera, sonar, _ = outputs
    bce = F.binary_cross_entropy_with_logits(occupancy[:, :, 0], target, reduction="sum")
    withheld_camera = masks & ~camera_present[..., None, None]
    withheld_sonar = covered[None, None] & ~sonar_present[..., None, None]
    camera_error = ((camera - frames.permute(0, 1, 4, 2, 3)) ** 2).sum(2)
    sonar_error = ((sonar - features.permute(0, 1, 4, 2, 3)) ** 2).sum(2)
    return {"occupancy": (bce, target.new_tensor(float(target.numel()))),
            "camera": ((camera_error * withheld_camera).sum(), 3. * withheld_camera.sum().to(target.dtype)),
            "sonar": ((sonar_error * withheld_sonar).sum(), 3. * withheld_sonar.sum().to(target.dtype))}


def shared_loss(sums, scales):
    """The training objective from term_sums: sum over terms of (mean term / its scale); a term with no elements adds
    0."""
    total = 0.
    for name in LOSS_TERMS:
        value, count = sums[name]
        total = total + value / torch.clamp(count, min=1.) / scales[name]
    return total


# ----------------------------------------------------------------------------- training

def batch_tensors(data, index, camera, sonar, coverage, device):
    """Packed inputs and targets of episodes `index` (sorted), with presence [B, T] bool arrays: (packed, validity,
    target, frames, masks, features, camera_present, sonar_present) on device."""
    frames = torch.from_numpy(np.ascontiguousarray(data["frames"][index])).to(device)
    masks = torch.from_numpy(np.ascontiguousarray(data["masks"][index])).to(device)
    features = torch.from_numpy(np.ascontiguousarray(data["features"][index])).to(device)
    target = torch.from_numpy(np.ascontiguousarray(data["occupancy"][index])).to(device).float()
    camera_t, sonar_t = torch.from_numpy(camera).to(device), torch.from_numpy(sonar).to(device)
    packed, validity = pack_tensors(frames, masks, features, coverage, camera_t, sonar_t)
    return packed, validity, target, frames, masks, features, camera_t, sonar_t


def box_masks(positions, masks, size, dilation):
    """[N, T, 64, 64] bool: the Stage 7.7A dilated object box of the true positions (pixel_categories != 0)."""
    return np.stack([pixel_categories(p, size, m, dilation) != 0 for p, m in zip(positions, masks)])


def validation_scores(model, data, boxes, coverage, scales, device, batch=32):
    """Per selection encoding: the normalized objective and its three terms (pixel-weighted over the whole set), and
    the box Brier of the occupancy. Also the mean objective over the encodings (the selection score)."""
    model.eval()
    covered = coverage > 0
    scores = {}
    with torch.no_grad():
        for name in SELECTION_ENCODINGS:
            camera_one, sonar_one = presence(name)
            totals = {term: [0., 0.] for term in LOSS_TERMS}
            brier, box_count = 0., 0.
            for start in range(0, len(data["frames"]), batch):
                index = np.arange(start, min(start + batch, len(data["frames"])))
                camera = np.broadcast_to(camera_one, (len(index), STEPS)).copy()
                sonar = np.broadcast_to(sonar_one, (len(index), STEPS)).copy()
                packed, validity, target, frames, masks, features, c, s = batch_tensors(
                    data, index, camera, sonar, coverage, device)
                outputs = model(packed, validity)
                for term, (value, count) in term_sums(outputs, target, frames, masks, features, covered, c, s).items():
                    totals[term][0] += float(value)
                    totals[term][1] += float(count)
                prob = torch.sigmoid(outputs[0][:, :, 0])
                box = torch.from_numpy(boxes[index]).to(device)
                brier += float(((prob - target) ** 2)[box].sum())
                box_count += float(box.sum())
            terms = {term: (v / c if c else 0.) for term, (v, c) in totals.items()}
            scores[name] = {"objective": float(sum(terms[t] / scales[t] for t in LOSS_TERMS)),
                            **{f"{t}_loss": terms[t] for t in LOSS_TERMS}, "box_brier": brier / box_count}
    scores["objective_mean"] = float(np.mean([scores[name]["objective"] for name in SELECTION_ENCODINGS]))
    return scores


def train_shared(seed, train, validation, validation_boxes, settings, coverage, device, log=print):
    """The Stage 7.2 train_network recipe with SharedLatentNet, the presence patterns and the shared loss.

    Returns (model with the selected weights, history, best, initial state). The initial weights depend only on the seed
    (they are drawn on the CPU before the model moves to the device). Selection: the epoch with the lowest validation
    objective_mean; a non-finite objective never wins, ties go to the earliest epoch, and training fails if no epoch is
    finite.
    """
    config = settings["training"]
    scales = settings["loss"]["scales"]
    torch.manual_seed(seed)
    model = SharedLatentNet(width=settings["network"]["width"])
    initial = copy.deepcopy({k: v.cpu() for k, v in model.state_dict().items()})
    model = model.to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config["learning_rate"], weight_decay=config["weight_decay"])
    count = len(train["frames"])
    steps_per_epoch = count // config["batch_size"]
    total_steps = steps_per_epoch * config["epochs"]
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: .5 * (1 + np.cos(np.pi * step / total_steps)))
    order_rng = np.random.default_rng(seed)
    coverage_t = torch.from_numpy(np.asarray(coverage, dtype=np.float32)).to(device)
    covered = coverage_t > 0
    history, best = [], None
    for epoch in range(config["epochs"]):
        model.train()
        started, losses, term_means = time.time(), [], {term: [] for term in LOSS_TERMS}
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
            sums = term_sums(model(packed, validity), target, frames, masks, features, covered, c, s)
            loss = shared_loss(sums, scales)
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), config["gradient_clip"])
            optimizer.step()
            schedule.step()
            losses.append(loss.item())
            for term in LOSS_TERMS:
                value, n = sums[term]
                if float(n) > 0:
                    term_means[term].append(float(value.detach()) / float(n))
        scores = validation_scores(model, validation, validation_boxes, coverage_t, scales, device)
        total = sum(patterns.values())
        history.append({"epoch": epoch + 1, "train_objective": float(np.mean(losses)),
                        **{f"train_{t}_loss": float(np.mean(v)) if v else None for t, v in term_means.items()},
                        "validation": scores, "pattern_shares": {k: v / total for k, v in sorted(patterns.items())},
                        "seconds": time.time() - started})
        log(f"shared seed {seed} epoch {epoch + 1}: train {np.mean(losses):.5f} validation objective "
            f"{scores['objective_mean']:.5f} (both {scores['both']['objective']:.5f} camera only "
            f"{scores['camera_only']['objective']:.5f} sonar only {scores['sonar_only']['objective']:.5f}); box Brier "
            f"both {scores['both']['box_brier']:.5f}")
        value = selection_value(scores)
        if best is None or value < best["value"]:
            best = {"epoch": epoch + 1, "scores": scores, "value": value,
                    "state": copy.deepcopy({k: v.cpu() for k, v in model.state_dict().items()})}
    if not np.isfinite(best["value"]):
        raise FloatingPointError(f"shared seed {seed}: no epoch has a finite validation objective")
    model.load_state_dict(best["state"])
    return model, history, best, initial


def selection_value(scores):
    """The selection score of one epoch's validation scores: objective_mean, with a non-finite value counted as +inf
    so that it never wins."""
    value = float(scores["objective_mean"])
    return value if np.isfinite(value) else float("inf")


def selected_epoch(history):
    """The epoch train_shared selects from a history: the first epoch with the lowest selection_value (a strict <, so
    ties go to the earliest epoch)."""
    values = [selection_value(entry["validation"]) for entry in history]
    return history[int(np.argmin(values))]["epoch"]


def state_digest(state_dict):
    """SHA-256 over a state dict's keys and raw tensor bytes, in key order (CPU copies)."""
    import hashlib
    digest = hashlib.sha256()
    for key, value in state_dict.items():
        digest.update(key.encode())
        digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()


def initial_state(seed, width=WIDTH):
    """The untrained weights of one seed exactly as train_shared draws them: torch.manual_seed(seed), then the model is
    built on the CPU. The global torch RNG is left as train_shared leaves it."""
    torch.manual_seed(seed)
    return {k: v.cpu() for k, v in SharedLatentNet(width=width).state_dict().items()}


def checkpoint_record(seed, best, history, initial, model, experience):
    """The saved checkpoint of one trained seed (also holds its untrained initial weights, the L3 null)."""
    return {"state_dict": best["state"], "initial_state_dict": initial, "kind": "shared_latent", "seed": seed,
            "experience": experience, "selected_epoch": best["epoch"], "selected_validation": best["scores"],
            "history": history, "parameters": parameter_count(model)}


# ----------------------------------------------------------------------------- inference

def load_shared(path, device, initial=False):
    """(SharedLatentNet in eval mode on device, saved checkpoint dict). initial=True loads the untrained weights."""
    saved = torch.load(path, map_location="cpu", weights_only=False)
    model = SharedLatentNet()
    model.load_state_dict(saved["initial_state_dict" if initial else "state_dict"])
    return model.to(device).eval(), saved


def predict_shared(model, packed, validity, device, batch=32, states=True):
    """{occupancy [N, T, 64, 64], camera [N, T, 64, 64, 3], sonar [N, T, 64, 64, 3], states [N, T, C, 8, 8]} float32
    for packed inputs [N, T, 64, 64, 7] and validity [N, T, 64, 64].

    On MPS, the result depends on how the inputs are batched. Callers therefore pass a fixed, documented order.
    """
    model.eval()
    out = {"occupancy": [], "camera": [], "sonar": [], "states": []}
    with torch.no_grad():
        for start in range(0, len(packed), batch):
            f = torch.from_numpy(np.ascontiguousarray(packed[start:start + batch])).to(device)
            m = torch.from_numpy(np.ascontiguousarray(validity[start:start + batch])).to(device)
            occupancy, camera, sonar, state = model(f, m)
            out["occupancy"].append(torch.sigmoid(occupancy[:, :, 0]).cpu().numpy())
            out["camera"].append(camera.permute(0, 1, 3, 4, 2).cpu().numpy())
            out["sonar"].append(sonar.permute(0, 1, 3, 4, 2).cpu().numpy())
            if states:
                out["states"].append(state.cpu().numpy())
    return {k: np.concatenate(v) for k, v in out.items() if v}
