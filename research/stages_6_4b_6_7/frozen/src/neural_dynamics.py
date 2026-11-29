import torch
import torch.nn as nn
import sys
from pathlib import Path
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))

class NeuralDynamics(nn.Module):

    def __init__(
        self,
        grid_size=9,
        num_states=200,
        hidden_size=128,
        temporal=True
    ):
        super().__init__()

        self.grid_size = grid_size
        self.num_cells = grid_size * grid_size
        self.hidden_size = hidden_size
        self.temporal = temporal

        self.encoder = nn.Sequential(
            nn.Linear(self.num_cells * 2, 256),
            nn.LayerNorm(256),
            nn.GELU(),
            nn.Linear(256, hidden_size),
            nn.GELU()
        )

        self.belief_update = nn.GRUCell(
            hidden_size,
            hidden_size
        )

        self.transition = nn.Sequential(
            nn.Linear(hidden_size, 256),
            nn.GELU(),
            nn.Linear(256, hidden_size)
        )

        self.transition_norm = nn.LayerNorm(
            hidden_size
        )

        self.world_decoder = nn.Sequential(
            nn.Linear(hidden_size, 128),
            nn.GELU(),
            nn.Linear(128, self.num_cells)
        )

        self.state_decoder = nn.Sequential(
            nn.Linear(hidden_size, 128),
            nn.GELU(),
            nn.Linear(128, num_states)
        )

    def encode(self, observation, mask):

        observation = torch.where(
            mask.bool(),
            observation,
            torch.zeros_like(observation)
        )

        inputs = torch.cat(
            [observation, mask],
            dim=-1
        )

        return self.encoder(inputs)

    def advance(self, hidden):

        change = self.transition(hidden)

        return self.transition_norm(
            hidden + change
        )

    def decode(self, hidden):

        return {
            "world_logits": self.world_decoder(hidden),
            "state_logits": self.state_decoder(hidden)
        }

    def forward(
        self,
        observations,
        masks,
        horizons=(1, 3, 5)
    ):

        batch_size, sequence_length, _ = (
            observations.shape
        )

        encoded = self.encode(
            observations,
            masks
        )

        hidden = encoded.new_zeros(
            batch_size,
            self.hidden_size
        )

        history = []

        for t in range(sequence_length):

            if not self.temporal:
                hidden = torch.zeros_like(hidden)

            elif t > 0:
                hidden = self.advance(hidden)

            hidden = self.belief_update(
                encoded[:, t],
                hidden
            )

            history.append(hidden)

        history = torch.stack(
            history,
            dim=1
        )

        predictions = {
            0: self.decode(history)
        }

        future = history

        for step in range(
            1,
            max(horizons, default=0) + 1
        ):

            future = self.advance(future)

            if step in horizons:
                predictions[step] = self.decode(
                    future
                )

        return predictions