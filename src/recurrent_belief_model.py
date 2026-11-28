import torch
import torch.nn as nn
import torch.nn.functional as F

from randomized_environment import WORLD_SIZE


class RecurrentBeliefModel(nn.Module):

    def __init__(self, num_hypotheses=50):

        super().__init__()

        self.num_hypotheses = num_hypotheses

        self.num_actions = WORLD_SIZE ** 2

        input_dim = (
            num_hypotheses
            + self.num_actions
            + 1
        )

        self.transition = nn.Sequential(

            nn.Linear(input_dim, 128),

            nn.ReLU(),

            nn.Linear(128, 128),

            nn.ReLU(),

            nn.Linear(128, num_hypotheses)
        )

        # Initially, predict no belief adjustment
        nn.init.zeros_(self.transition[-1].weight)
        nn.init.zeros_(self.transition[-1].bias)

    def forward(self, log_beliefs, actions, readings):

        # Center log probabilities
        belief_features = (
            log_beliefs
            - log_beliefs.mean(
                dim=1, keepdim=True
            )
        )

        # Encode sensing coordinates
        action_features = F.one_hot(
            actions,
            num_classes=self.num_actions
        ).float()

        observation_features = readings.reshape(
            -1, 1
        )

        # Combine internal belief and external evidence
        combined = torch.cat(
            [
                belief_features,
                action_features,
                observation_features
            ],
            dim=1
        )

        # Learn an evidence adjustment
        evidence_delta = self.transition(combined)

        # Residual belief update
        revised_logits = (
            log_beliefs + evidence_delta
        )

        # Return normalized log probabilities
        return F.log_softmax(
            revised_logits,
            dim=1
        )