
import torch
import torch.nn as nn
import torch.nn.functional as F
import sys
from pathlib import Path
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))

class GenerativeDynamics(nn.Module):

    def __init__(
        self,
        grid_size=9,
        hidden_size=128,
        num_hypotheses=8,
        future_steps=5,
        joint=True,
    ):
        super().__init__()

        self.grid_size = grid_size
        self.num_cells = grid_size * grid_size
        self.hidden_size = hidden_size
        self.num_hypotheses = num_hypotheses
        self.future_steps = future_steps
        self.joint = joint

        self.encoder = nn.Sequential(
            nn.Linear(self.num_cells * 2, hidden_size),
            nn.LayerNorm(hidden_size),
            nn.GELU(),
            nn.Linear(hidden_size, hidden_size),
            nn.GELU(),
        )

        self.memory = nn.GRU(
            hidden_size,
            hidden_size,
            batch_first=True,
        )

        self.context = nn.Sequential(
            nn.Linear(hidden_size, hidden_size),
            nn.LayerNorm(hidden_size),
            nn.GELU(),
        )

        self.mixture_head = nn.Linear(
            hidden_size,
            num_hypotheses,
        )

        self.hypothesis_embeddings = nn.Embedding(
            num_hypotheses,
            hidden_size,
        )

        self.time_embeddings = nn.Embedding(
            future_steps,
            hidden_size,
        )

        self.decoder = nn.Sequential(
            nn.Linear(hidden_size * 3, hidden_size * 2),
            nn.LayerNorm(hidden_size * 2),
            nn.GELU(),
            nn.Linear(hidden_size * 2, hidden_size),
            nn.GELU(),
            nn.Linear(hidden_size, self.num_cells),
        )

    def encode(self, observations, masks, prefix_lengths):

        batch_size, steps = observations.shape[:2]

        masks = masks.bool()

        observations = torch.where(
            masks,
            observations,
            torch.zeros_like(observations),
        ).float()

        inputs = torch.cat(
            [
                observations.reshape(batch_size, steps, -1),
                masks.float().reshape(batch_size, steps, -1),
            ],
            dim=-1,
        )

        encoded = self.encoder(inputs)

        history, _ = self.memory(encoded)

        rows = torch.arange(
            batch_size,
            device=observations.device,
        )

        last_indices = prefix_lengths.long() - 1

        hidden = history[rows, last_indices]

        return self.context(hidden)

    def forward(self, observations, masks, prefix_lengths):

        hidden = self.encode(
            observations,
            masks,
            prefix_lengths,
        )

        batch_size = hidden.shape[0]
        k = self.num_hypotheses
        h = self.future_steps

        mixture_logits = self.mixture_head(hidden)

        context = hidden[:, None, None, :].expand(
            batch_size, k, h, self.hidden_size
        )

        hypotheses = self.hypothesis_embeddings.weight[
            None, :, None, :
        ].expand(
            batch_size, k, h, self.hidden_size
        )

        times = self.time_embeddings.weight[
            None, None, :, :
        ].expand(
            batch_size, k, h, self.hidden_size
        )

        decoder_input = torch.cat(
            [context, hypotheses, times],
            dim=-1,
        )

        world_logits = self.decoder(decoder_input)

        return {
            "mixture_logits": mixture_logits,
            "world_logits": world_logits,
        }

    def negative_log_likelihood(
        self,
        outputs,
        future_worlds,
        joint=None,
    ):

        if joint is None:
            joint = self.joint

        logits = outputs["world_logits"]

        batch_size = logits.shape[0]

        targets = future_worlds.reshape(
            batch_size,
            1,
            self.future_steps,
            self.num_cells,
        ).float().expand_as(logits)

        log_weights = F.log_softmax(
            outputs["mixture_logits"],
            dim=-1,
        )

        frame_log_probability = (
            -F.binary_cross_entropy_with_logits(
                logits,
                targets,
                reduction="none",
            ).sum(dim=-1)
        )

        if joint:

            trajectory_log_probability = (
                frame_log_probability.sum(dim=-1)
            )

            log_probability = torch.logsumexp(
                log_weights + trajectory_log_probability,
                dim=1,
            )

        else:

            log_probability = torch.logsumexp(
                log_weights.unsqueeze(-1)
                + frame_log_probability,
                dim=1,
            ).sum(dim=-1)

        return -log_probability

    def predictive_mean(self, outputs):

        weights = torch.softmax(
            outputs["mixture_logits"],
            dim=-1,
        )

        probabilities = torch.sigmoid(
            outputs["world_logits"]
        )

        return (
            weights[:, :, None, None] * probabilities
        ).sum(dim=1)

    @torch.no_grad()
    def sample_trajectories(
        self,
        outputs,
        num_samples=64,
        joint=None,
        generator=None,
    ):

        if joint is None:
            joint = self.joint

        weights = torch.softmax(
            outputs["mixture_logits"],
            dim=-1,
        ).detach().cpu()

        probabilities = torch.sigmoid(
            outputs["world_logits"]
        ).detach().cpu()

        batch_size = probabilities.shape[0]
        h = self.future_steps

        if joint:

            indices = torch.multinomial(
                weights,
                num_samples,
                replacement=True,
                generator=generator,
            )

            indices = indices.unsqueeze(-1).expand(
                batch_size, num_samples, h
            )

        else:

            indices = torch.multinomial(
                weights,
                num_samples * h,
                replacement=True,
                generator=generator,
            ).reshape(batch_size, num_samples, h)

        rows = torch.arange(batch_size)[:, None, None]

        times = torch.arange(h)[None, None, :]

        selected = probabilities[
            rows,
            indices,
            times,
        ]

        draws = torch.rand(
            selected.shape,
            generator=generator,
        )

        samples = (draws < selected).float()

        return samples.reshape(
            batch_size,
            num_samples,
            h,
            self.grid_size,
            self.grid_size,
        )
