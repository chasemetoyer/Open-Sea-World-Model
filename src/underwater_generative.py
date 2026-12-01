"""Stage 7.3 generative imagination: hypothesis generators and sample-based metrics.

Every generator answers the same question: "show me K complete objects that
could be behind this evidence". Each returns K boolean masks per frame.

- factorized: every pixel drawn independently from a Stage 7.2 marginal map.
- ImaginationCVAE: a conditional VAE. One latent code z gives one whole-object
  mask (the decoder's mask for that z, as in the Probabilistic U-Net).
- structured catalog: a learned categorical distribution over (familiar
  template, velocity, position). The template renderer is supplied, not learned.
- the privileged simulator reference, sampled from its exact posterior.

The earlier Stage 7.1/7.2 modules are imported and never edited.
"""
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

from src.underwater_benchmark import (
    CARDINAL_VELOCITIES, FAMILIAR_SHAPES, OBJECT_SIZE, RESOLUTION, STEPS, build_episode, draw_scene,
)
from src.underwater_environment import shape_mask
from src.underwater_models import PerceptionNet, conv_block
from src.underwater_reference import SimulatorReference, softmax

FREE = RESOLUTION - OBJECT_SIZE + 1  # 50 possible top-left positions per axis
CENTER = OBJECT_SIZE // 2           # logits for top-left (r, c) are read at pixel (r + 7, c + 7)
CATALOG_CHANNELS = len(FAMILIAR_SHAPES) * len(CARDINAL_VELOCITIES)  # 24 = 2 templates x 12 velocities


# ----------------------------------------------------------------------------- hypothesis indices

def hypothesis_index(template, velocity, row, col):
    """Flat index of (template, velocity, top-left position) in the 24 x 50 x 50 catalog."""
    return ((template * len(CARDINAL_VELOCITIES) + velocity) * FREE + row) * FREE + col


def split_hypothesis(index):
    """Inverse of hypothesis_index: arrays (template, velocity, row, col)."""
    index = np.asarray(index)
    col = index % FREE
    row = index // FREE % FREE
    channel = index // (FREE * FREE)
    return channel // len(CARDINAL_VELOCITIES), channel % len(CARDINAL_VELOCITIES), row, col


def familiar_state_labels(seed, count):
    """True catalog index of every frame of the familiar dataset (training targets only)."""
    labels = np.zeros((count, STEPS), dtype=np.int64)
    for index in range(count):
        name = FAMILIAR_SHAPES[index % 2]
        latent = build_episode(draw_scene(seed, index), shape_mask(name, OBJECT_SIZE), name, "labels", index)
        for t, state in enumerate(latent.states):
            velocity = CARDINAL_VELOCITIES.index((state.velocity_row, state.velocity_col))
            labels[index, t] = hypothesis_index(index % 2, velocity, state.row, state.col)
    return labels


def place_templates(templates, template_index, rows, cols, resolution=RESOLUTION):
    """Render masks [N,H,W] by placing templates[template_index[n]] at (rows[n], cols[n])."""
    size = templates.shape[-1]
    masks = np.zeros((len(template_index), resolution, resolution), dtype=bool)
    for n, (j, r, c) in enumerate(zip(template_index, rows, cols)):
        masks[n, r:r + size, c:c + size] = templates[j]
    return masks


# ----------------------------------------------------------------------------- learned generators

def catalog_logits(output):
    """Network output [B,T,24,64,64] -> catalog logits [B,T,24*50*50] (template, velocity, row, col)."""
    return output[:, :, :, CENTER:CENTER + FREE, CENTER:CENTER + FREE].flatten(2)


def structured_net():
    """The structured catalog model: a temporal PerceptionNet with 24 output maps."""
    return PerceptionNet(temporal=True, outputs=CATALOG_CHANNELS)


class ImaginationCVAE(PerceptionNet):
    """Conditional VAE: causal observation memory (as PerceptionNet) + latent code z.

    The prior p(z | frames 0..t) and the training-only posterior q(z | frames 0..t,
    true mask) are diagonal Gaussians. The decoder receives the memory map with z
    broadcast over it, plus skip features of the current frame. `outputs` is the
    number of masks generated per frame (1 = current frame).
    """

    def __init__(self, width=32, latent=16, outputs=1):
        super().__init__(temporal=True, width=width, outputs=outputs)
        self.latent = latent
        self.prior_head = nn.Sequential(conv_block(2 * width, 2 * width), nn.AdaptiveAvgPool2d(1),
                                        nn.Flatten(), nn.Linear(2 * width, 2 * latent))
        self.target_encoder = nn.Sequential(conv_block(outputs, width, stride=2), conv_block(width, 2 * width, stride=2),
                                            conv_block(2 * width, 2 * width, stride=2))
        self.posterior_head = nn.Sequential(conv_block(4 * width, 2 * width), nn.AdaptiveAvgPool2d(1),
                                            nn.Flatten(), nn.Linear(2 * width, 2 * latent))
        self.inject = nn.Conv2d(2 * width + latent, 2 * width, 1)

    def observe(self, frames, masks):
        """Causal memory states [B*T, 2w, 8, 8] and skip features of every frame."""
        batch, steps = frames.shape[:2]
        x = torch.cat([frames, masks.unsqueeze(-1).to(frames.dtype)], -1).flatten(0, 1).permute(0, 3, 1, 2)
        e1 = self.enc1(x)
        e2 = self.enc2(e1)
        e3 = self.enc3(e2)
        codes = self.enc4(e3).unflatten(0, (batch, steps))
        memory = torch.zeros_like(codes[:, 0])
        states = []
        for t in range(steps):
            memory = self.memory(codes[:, t], memory)
            states.append(memory)
        return torch.stack(states, 1).flatten(0, 1), (e1, e2, e3)

    def decode(self, h, skips, z):
        e1, e2, e3 = skips
        z_map = z[:, :, None, None].expand(-1, -1, h.shape[2], h.shape[3])
        d = self.inject(torch.cat([h, z_map], 1))
        d = self.dec3(torch.cat([F.interpolate(d, scale_factor=2), e3], 1))
        d = self.dec2(torch.cat([F.interpolate(d, scale_factor=2), e2], 1))
        d = self.dec1(torch.cat([F.interpolate(d, scale_factor=2), e1], 1))
        return self.head(d)  # [B*T, outputs, H, W]

    def prior(self, h):
        mean, log_sd = self.prior_head(h).chunk(2, 1)
        return mean, log_sd.clamp(-6, 3)

    def posterior(self, h, target):
        mean, log_sd = self.posterior_head(torch.cat([h, self.target_encoder(target)], 1)).chunk(2, 1)
        return mean, log_sd.clamp(-6, 3)

    def forward(self, frames, masks, target):
        """Training pass. target [B,T,outputs,H,W] float. Returns logits like target and KL [B*T]."""
        h, skips = self.observe(frames, masks)
        prior_mean, prior_log_sd = self.prior(h)
        post_mean, post_log_sd = self.posterior(h, target.flatten(0, 1))
        z = post_mean + post_log_sd.exp() * torch.randn_like(post_mean)
        logits = self.decode(h, skips, z).unflatten(0, frames.shape[:2])
        kl = (prior_log_sd - post_log_sd
              + (post_log_sd.exp() ** 2 + (post_mean - prior_mean) ** 2) / (2 * prior_log_sd.exp() ** 2) - .5).sum(1)
        return logits, kl

    @torch.no_grad()
    def sample(self, frames, masks, count, generator=None):
        """Decoder probabilities for `count` prior draws of z: [B,T,count,outputs,H,W]."""
        h, skips = self.observe(frames, masks)
        mean, log_sd = self.prior(h)
        draws = []
        for _ in range(count):
            noise = torch.randn(mean.shape, generator=generator, device="cpu").to(mean.device)
            draws.append(torch.sigmoid(self.decode(h, skips, mean + log_sd.exp() * noise)))
        return torch.stack(draws, 1).unflatten(0, frames.shape[:2])

    @torch.no_grad()
    def importance_log_likelihood(self, frames, masks, target, count, generator=None):
        """IWAE lower bound on log p(true mask | evidence) under the Bernoulli decoder, [B,T] nats.

        Evaluator-only: the true mask enters the posterior proposal for scoring.
        """
        h, skips = self.observe(frames, masks)
        prior_mean, prior_log_sd = self.prior(h)
        post_mean, post_log_sd = self.posterior(h, target.flatten(0, 1))
        flat_target = target.flatten(0, 1)
        terms = []
        for _ in range(count):
            noise = torch.randn(post_mean.shape, generator=generator, device="cpu").to(post_mean.device)
            z = post_mean + post_log_sd.exp() * noise
            log_lik = -F.binary_cross_entropy_with_logits(self.decode(h, skips, z), flat_target,
                                                          reduction="none").flatten(1).sum(1)
            log_prior = (-.5 * ((z - prior_mean) / prior_log_sd.exp()) ** 2 - prior_log_sd).sum(1)
            log_post = (-.5 * noise ** 2 - post_log_sd).sum(1)
            terms.append(log_lik + log_prior - log_post)
        terms = torch.stack(terms, 1)
        bound = torch.logsumexp(terms, 1) - np.log(count)
        return bound.unflatten(0, frames.shape[:2])


# ----------------------------------------------------------------------------- privileged reference sampling

class SamplingReference(SimulatorReference):
    """The Stage 7.2 privileged reference, extended to draw posterior samples."""

    def posterior_masses(self, frames, masks, catalog_sizes):
        """Temporal posterior mass over (template, top-left position at t) for each frame.

        `catalog_sizes` lists how many leading templates each catalog uses, e.g.
        (2, 4). Returns {size: array [T, size, positions]}; frame t uses frames 0..t.
        """
        steps, largest = len(frames), max(catalog_sizes)
        total_s1 = np.zeros((largest, self.paths.shape[0], 3))
        total_s2 = np.zeros((largest, self.paths.shape[0]))
        out = {size: np.zeros((steps, size, self.free ** 2)) for size in catalog_sizes}
        for t in range(steps):
            s1, s2 = self.frame_statistics(frames[t], masks[t])
            positions = self.paths[:, t]
            total_s1 += s1[:largest, positions]
            total_s2 += s2[:largest, positions]
            log_weights = self.log_evidence(total_s1, total_s2)
            for size in catalog_sizes:
                weights = softmax(log_weights[:size])
                for j in range(size):
                    out[size][t, j] = np.bincount(positions, weights[j], self.free ** 2)
        return out

    def samples_from_masses(self, masses, count, rng):
        """K masks per frame drawn from position masses [T, J, P] -> [T, K, H, W]."""
        steps, catalog_size, positions = masses.shape
        out = np.zeros((steps, count, RESOLUTION, RESOLUTION), dtype=bool)
        templates = self.templates[:catalog_size].astype(bool)
        for t in range(steps):
            flat = masses[t].ravel() / masses[t].sum()
            chosen = rng.choice(flat.size, size=count, p=flat)
            j, position = np.divmod(chosen, positions)
            out[t] = place_templates(templates, j, position // self.free, position % self.free)
        return out


# ----------------------------------------------------------------------------- sample-based metrics

def component_counts(masks):
    """Number of 4-connected foreground components of each mask, [N] (torch, any device).

    Labels spread the minimum pixel index through each component until nothing changes.
    """
    n, height, width = masks.shape
    big = height * width
    index = torch.arange(big, device=masks.device, dtype=torch.float32).view(1, height, width).expand(n, -1, -1)
    label = torch.where(masks, index, torch.full_like(index, big))
    while True:
        padded = F.pad(label, (1, 1, 1, 1), value=big)
        neighbours = torch.stack([padded[:, :-2, 1:-1], padded[:, 2:, 1:-1], padded[:, 1:-1, :-2],
                                  padded[:, 1:-1, 2:], label]).amin(0)
        updated = torch.where(masks, neighbours, label)
        if torch.equal(updated, label):
            break
        label = updated
    return (masks & (label == index)).sum((1, 2))


def structurally_valid(masks, max_extent=OBJECT_SIZE):
    """Simulator constraints: one non-empty 4-connected object whose box fits in 15 x 15. [N] bool."""
    rows = masks.any(2)
    cols = masks.any(1)
    positions = torch.arange(masks.shape[1], device=masks.device)

    def extent(present):
        first = torch.where(present, positions, masks.shape[1]).amin(1)
        last = torch.where(present, positions, -1).amax(1)
        return last - first + 1

    nonempty = rows.any(1)
    return nonempty & (component_counts(masks) == 1) & (extent(rows) <= max_extent) & (extent(cols) <= max_extent)


def sample_set_metrics(samples, truth, region):
    """Metrics of K sample masks against the truth inside a region, for a batch of frames.

    samples [N,K,H,W] bool, truth [N,H,W] bool, region [N,H,W] bool (torch tensors).
    Returns a dict of [N] float tensors; NaN where undefined.
    """
    n_frames, count = samples.shape[:2]
    s = (samples & region[:, None]).flatten(2).float()
    y = (truth & region).flatten(1).float()
    size = region.flatten(1).sum(1).float()
    defined = size > 0
    nan = torch.full_like(size, float("nan"))
    to_truth = s.sum(2) + y.sum(1, keepdim=True) - 2 * torch.einsum("nkp,np->nk", s, y)  # Hamming in region
    pairwise = s.sum(2)[:, :, None] + s.sum(2)[:, None, :] - 2 * torch.bmm(s, s.transpose(1, 2))
    off_diagonal = ~torch.eye(count, dtype=torch.bool, device=s.device)
    scale = size.clamp(min=1)
    energy = ((to_truth / scale[:, None]).sqrt().mean(1)
              - .5 * ((pairwise / scale[:, None, None]).clamp(min=0).sqrt() * off_diagonal).sum((1, 2)) / (count * (count - 1)))
    frequency = s.mean(1)
    squared = (frequency - y) ** 2
    region_px = region.flatten(1).float()
    n_object = y.sum(1)
    n_background = size - n_object
    has_object = n_object > 0
    union = s.sum(2) + y.sum(1, keepdim=True) - torch.einsum("nkp,np->nk", s, y)
    overlap = torch.einsum("nkp,np->nk", s, y)
    best_iou = torch.where(has_object, (overlap / union.clamp(min=1)).amax(1), nan)
    return {
        "marginal_brier": torch.where(defined, (squared * region_px).sum(1) / scale, nan),
        "marginal_balanced_brier": torch.where(has_object & (n_background > 0),
                                               .5 * ((squared * y).sum(1) / n_object.clamp(min=1)
                                                     + (squared * (region_px - y)).sum(1) / n_background.clamp(min=1)), nan),
        "energy_score": torch.where(defined, energy, nan),
        "nearest_error": torch.where(defined, to_truth.amin(1) / scale, nan),
        "best_iou": best_iou,
        "coverage_iou90": torch.where(has_object, (best_iou >= .9).float(), nan),
        "exact_coverage": torch.where(defined, (to_truth.amin(1) == 0).float(), nan),
        "diversity": torch.where(defined, (pairwise * off_diagonal).sum((1, 2)) / (count * (count - 1)) / scale, nan),
    }


def shuffle_across_samples(samples, generator):
    """Dependency ablation: permute each pixel's values across the K samples independently.

    Every pixel keeps exactly the same sample frequency (so marginals are unchanged),
    but which pixels are 'on together' in one sample is scrambled.
    """
    n, count, height, width = samples.shape
    keys = torch.rand((n, count, height, width), generator=generator, device="cpu").to(samples.device)
    order = keys.argsort(1)
    return torch.gather(samples, 1, order)
