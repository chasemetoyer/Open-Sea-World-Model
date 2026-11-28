import torch
import torch.nn as nn

from randomized_environment import WORLD_SIZE

class WorldModel(nn.Module):
    '''
    A neural world model that encodes observations into a latent state and predicts the probability of the target cell being occupied.
    '''
    def __init__(self, latent_dim=64):

        super().__init__()
        self.laten_dim = latent_dim
        observation_dim = 2 * WORLD_SIZE ** 2 # calculate the input dimensions
        action_dim = WORLD_SIZE ** 2 # calculate the action dimensions

        # Neural Perception Encoder
        self.encoder = nn.Sequential(
            nn.Flatten(),
            nn.Linear(observation_dim, 128),
            nn.ReLU(),
            nn.Linear(128, latent_dim),
            nn.ReLU(),
        )
        # Action-conditoned Predictor
        self.predictor = nn.Sequential(
            nn.Linear(latent_dim + action_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
        )

    def encode(self, observations):
        '''
        Encode observations into a latent state.
        '''
        latent_state = self.encoder(observations)
        return latent_state

    def forward(self, observations, action):
        '''
        Forward pass of the world model.
        '''
        # Construct an internal represenations
        latent_state = self.encode(observations)
        # Flatten the canidate action
        action_flat = torch.flatten(action, start_dim=1)
        # combine internal represenations and action
        combined = torch.cat([latent_state, action_flat], dim=1) 
        # Predict occupancy logit
        logits = self.predictor(combined)
        return logits.squeeze(-1)

    def predict_probability(self, observations, action):
        '''
        Predicts the probability of the target cell being occupied.
        '''
        logits = self.forward(observations,action)
        probabilities = torch.sigmoid(logits)
        return probabilities
        