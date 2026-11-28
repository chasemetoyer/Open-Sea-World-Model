import torch
import torch.nn.functional as F

from recurrent_belief_model import RecurrentBeliefModel


class IndependentBeliefModel(RecurrentBeliefModel):

    def forward(self, log_beliefs, actions, readings):

        # Remove belief information from the evidence network
        belief_features = torch.zeros_like(log_beliefs)

        # Encode the sensing location
        action_features = F.one_hot(
            actions,
            num_classes=self.num_actions
        ).float()

        observation_features = readings.reshape(-1, 1)

        combined = torch.cat(
            [
                belief_features,
                action_features,
                observation_features
            ],
            dim=1
        )

        # Evidence depends only on action and observation
        evidence_delta = self.transition(combined)

        # Preserve the recurrent belief update
        revised_logits = log_beliefs + evidence_delta

        return F.log_softmax(
            revised_logits,
            dim=1
        )