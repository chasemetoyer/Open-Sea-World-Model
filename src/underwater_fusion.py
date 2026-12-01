"""Stage 9 (built in Stage 9.1): FusionNet, its public inputs and the missing-sensor encoding.

Holds no seed literal: the Stage 9.1 seeds are in experiments/stage_9_1_train.py and experiments/stage_9_1.py. This is the
training-side module, pinned by the Stage 9.1 training protocol. The evaluation-side kit (metamers, late-fusion rules)
is src/underwater_fusion_kit.py.

**Public inputs only.** Per frame, FusionNet sees two things:
- the camera's packet: RGB frames, zero under the strip, and the validity mask (src/underwater_environment_v2.py
  render_sensor_v2)
- the sonar's packet images, through src/underwater_sonar_perception.py sonar_features (mean, max and min of the
  scan-converted display), with the config-only coverage_map

It never sees the latent episode, the AcousticTruth, the Stage 8.5 evaluator cells or noise_seed. `pack_inputs` takes
only those public arrays. tests/test_stage_9_1.py checks that outputs are bit-identical on exact metamer pairs, with a
leaky positive control that fails.

**Missing-sensor encoding,** identical in training and test.
- A missing camera frame has zero RGB and an all-false validity mask.
- A missing ping has zero features and zero coverage.
- Neither occurs naturally: the strip covers at most 29 of 64 columns, and the coverage map is positive on the tile. So
  an all-zero mask or coverage is the missing flag.

**Test encodings** (`presence`):
- both, camera_only and sonar_only
- sonar_last{k}: only the last k pings, with the camera intact
- camera_last{k}: only the last k camera frames, with the sonar intact

**Training draws one pattern per episode and epoch** (`training_presence`). The patterns cover every test encoding,
plus random per-frame dropout.
"""
import numpy as np
import torch

from src.underwater_benchmark import STEPS
from src.underwater_models import PerceptionNet, conv_block

DATA_CHANNELS = 7            # camera RGB (3), sonar mean / max / min (3), sonar coverage (1)
CHANNELS = DATA_CHANNELS + 1  # + the camera validity mask, appended inside PerceptionNet.forward
REVEAL_COUNTS = (1, 3, 6)    # the partial reveals: the last k pings or camera frames
TRAINING_PATTERNS = (("both", .40), ("camera_only", .15), ("sonar_only", .15), ("sonar_last", .10),
                     ("camera_last", .10), ("random_dropout", .10))
RANDOM_DROPOUT = .25         # per-frame probability that a sensor is missing, independently for each sensor


class FusionNet(PerceptionNet):
    """The Stage 7.2 PerceptionNet design (src/underwater_models.py, unchanged) with an 8-channel first layer.

    The rest of the design is unchanged: encoder 64 → 8 px, a ConvGRU memory at 8 × 8, and a decoder with skips.
    - Input: packed frames [B, T, 64, 64, 7] from `pack_inputs`, and the camera validity [B, T, 64, 64].
    - Output: logits [B, T, outputs, 64, 64].
    """

    def __init__(self, width=32, outputs=1):
        super().__init__(temporal=True, width=width, outputs=outputs)
        self.enc1 = conv_block(CHANNELS, width)


def presence(name, steps=STEPS):
    """(camera_present [T] bool, sonar_present [T] bool) of a test encoding."""
    on, off = np.ones(steps, dtype=bool), np.zeros(steps, dtype=bool)
    if name == "both":
        return on, on.copy()
    if name == "camera_only":
        return on, off
    if name == "sonar_only":
        return off, on
    for prefix in ("sonar_last", "camera_last"):
        if name.startswith(prefix):
            k = int(name[len(prefix):])
            if not 0 <= k <= steps:
                raise ValueError(f"bad reveal count in {name}")
            last = np.arange(steps) >= steps - k
            return (on, last) if prefix == "sonar_last" else (last, on)
    raise ValueError(f"unknown encoding {name}")


def training_presence(rng, steps=STEPS):
    """(camera_present [T], sonar_present [T], pattern name) for one training episode, drawn from TRAINING_PATTERNS."""
    names = [name for name, _ in TRAINING_PATTERNS]
    probabilities = np.array([p for _, p in TRAINING_PATTERNS])
    name = names[int(rng.choice(len(names), p=probabilities / probabilities.sum()))]
    if name in ("both", "camera_only", "sonar_only"):
        camera, sonar = presence(name, steps)
    elif name in ("sonar_last", "camera_last"):
        camera, sonar = presence(f"{name}{int(rng.choice(REVEAL_COUNTS))}", steps)
    else:
        camera, sonar = rng.random(steps) >= RANDOM_DROPOUT, rng.random(steps) >= RANDOM_DROPOUT
    return camera, sonar, name


def pack_inputs(frames, masks, features, coverage, camera_present, sonar_present):
    """FusionNet inputs from public arrays: (packed [..., T, 64, 64, 7] float32, validity [..., T, 64, 64] bool).

    Inputs:
    - frames [..., T, 64, 64, 3]: camera RGB, zero under the strip
    - masks [..., T, 64, 64]: the camera validity mask
    - features [..., T, 64, 64, 3]: sonar_features
    - coverage [64, 64]: coverage_map
    - camera_present, sonar_present [..., T] bool
    """
    camera = np.asarray(camera_present, dtype=bool)[..., None, None]
    sonar = np.asarray(sonar_present, dtype=bool)[..., None, None]
    rgb = np.where(camera[..., None], np.asarray(frames, dtype=np.float32), np.float32(0))
    validity = np.asarray(masks, dtype=bool) & camera
    data = np.where(sonar[..., None], np.asarray(features, dtype=np.float32), np.float32(0))
    cover = np.where(sonar, np.asarray(coverage, dtype=np.float32), np.float32(0))
    return np.concatenate([rgb, data, cover[..., None]], -1).astype(np.float32), validity


def pack_tensors(frames, masks, features, coverage, camera_present, sonar_present):
    """The torch version of `pack_inputs`, on the inputs' device. Values are identical to pack_inputs: the inputs are
    non-negative, so multiplying by 0 or 1 equals selecting.

    Inputs: frames [B, T, 64, 64, 3] float32, masks [B, T, 64, 64] bool, features [B, T, 64, 64, 3] float32, coverage
    [64, 64] float32, camera_present and sonar_present [B, T] bool.
    """
    camera = camera_present.to(frames.dtype)[..., None, None]
    sonar = sonar_present.to(frames.dtype)[..., None, None]
    packed = torch.cat([frames * camera[..., None], features * sonar[..., None],
                        (coverage[None, None] * sonar)[..., None]], -1)
    return packed, masks & camera_present[..., None, None]


def predict_fusion(model, packed, validity, device, batch=32):
    """Occupancy probabilities [N, T, 64, 64] float32 for packed inputs [N, T, 64, 64, 7] and validity [N, T, 64, 64].

    On MPS, the result depends on how the inputs are batched. Callers therefore pass a fixed, documented order.
    """
    model.eval()
    out = []
    with torch.no_grad():
        for start in range(0, len(packed), batch):
            f = torch.from_numpy(np.ascontiguousarray(packed[start:start + batch])).to(device)
            m = torch.from_numpy(np.ascontiguousarray(validity[start:start + batch])).to(device)
            out.append(torch.sigmoid(model(f, m)[:, :, 0]).cpu().numpy())
    return np.concatenate(out)


def load_fusion(path, device):
    """(FusionNet in eval mode on device, saved checkpoint dict)."""
    saved = torch.load(path, map_location="cpu", weights_only=False)
    model = FusionNet()
    model.load_state_dict(saved["state_dict"])
    return model.to(device).eval(), saved
