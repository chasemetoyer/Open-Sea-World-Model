import torch
import torch.nn as nn

from randomized_environment import WORLD_SIZE


class HypothesisModel(nn.Module):

    def __init__(
        self,
        num_hypotheses=50,
        latent_dim=64
    ):

        super().__init__()

        self.num_hypotheses = num_hypotheses
        self.latent_dim = latent_dim

        observation_dim = 2 * WORLD_SIZE ** 2

        # Encode partial sensory evidence
        self.encoder = nn.Sequential(
            nn.Flatten(),
            nn.Linear(observation_dim, 128),
            nn.ReLU(),
            nn.Linear(128, latent_dim),
            nn.ReLU()
        )

        # Predict competing world hypotheses
        self.hypothesis_head = nn.Sequential(
            nn.Linear(latent_dim, 64),
            nn.ReLU(),
            nn.Linear(64, num_hypotheses)
        )

    def encode(self, observations):
        return self.encoder(observations)

    def forward(self, observations):

        latent_state = self.encode(
            observations
        )

        logits = self.hypothesis_head(
            latent_state
        )

        return logits

    def predict_beliefs(self, observations):
        logits = self.forward(observations)
        return torch.softmax(
            logits, dim=-1
        )

    def predict_occupancy(
        self, observations, worlds
    ):

        beliefs = self.predict_beliefs(
            observations
        )

        worlds_flat = worlds.reshape(
            self.num_hypotheses, -1
        )

        occupancy = beliefs @ worlds_flat

        return occupancy.reshape(
            -1,
            WORLD_SIZE,
            WORLD_SIZE
        )