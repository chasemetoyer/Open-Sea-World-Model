import torch
import torch.nn as nn
import torch.nn.functional as F
from randomized_environment import WORLD_SIZE


class MaskedLinear(nn.Linear):
    def __init__(self, in_features, out_features, mask):
        '''
        Initialize the Masked Linear layer.
        '''
        super().__init__(in_features, out_features)
        self.register_buffer("mask", mask.float())

    def forward(self, x):
        '''
        Forward pass.
        '''
        return F.linear(x, self.weight * self.mask, self.bias)


class AutoregressiveWorldModel(nn.Module):

    def __init__(self, hidden_dim=144, autoregressive=True):
        '''
        Initialize the Autoregressive World Model.
        '''
        super().__init__()
        self.num_cells = WORLD_SIZE ** 2
        self.autoregressive = autoregressive
        self.context_encoder = nn.Sequential(
            nn.Flatten(),
            nn.Linear(2 * self.num_cells, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU()
        )

        # Assign an ordering to the cells
        input_degrees = torch.arange(1, self.num_cells + 1)
        hidden_degrees = (torch.arange(hidden_dim) % self.num_cells)

        # Connections must preserve the ordering
        mask_1 = (hidden_degrees[:, None] >= input_degrees[None, :])
        mask_2 = (hidden_degrees[:, None] >= hidden_degrees[None, :])
        mask_out = (input_degrees[:, None] > hidden_degrees[None, :])

        self.layer_1 = MaskedLinear(self.num_cells, hidden_dim, mask_1)
        self.layer_2 = MaskedLinear(hidden_dim, hidden_dim, mask_2)
        self.output_layer = MaskedLinear(hidden_dim, self.num_cells, mask_out)

        # Sensory evidence is available everywhere
        self.context_1 = nn.Linear(64, hidden_dim, bias=False)
        self.context_2 = nn.Linear(64, hidden_dim, bias=False)
        self.context_out = nn.Linear(64, self.num_cells, bias=False)

    def decode(self, context, worlds):
        '''
        Decode the worlds.
        '''
        x = worlds.flatten(1)
        if not self.autoregressive:
            x = torch.zeros_like(x)

        h = F.relu(self.layer_1(x) + self.context_1(context))
        h = F.relu(self.layer_2(h) + self.context_2(context))
        logits = self.output_layer(h) + self.context_out(context)

        return logits

    def forward(self, observations, worlds):
        '''
        Forward pass.
        '''
        context = self.context_encoder(observations)

        return self.decode(context, worlds)

    @torch.no_grad()
    def imagine(self, observations, num_samples=8):
        '''
        Imagine the worlds.
        '''
        context = self.context_encoder(observations)
        batch_size = len(observations)
        context = context.repeat_interleave(num_samples, dim=0)
        generated = torch.zeros(
            batch_size * num_samples,
            self.num_cells,
            device=observations.device
        )

        if not self.autoregressive:
            logits = self.decode(context, generated)
            generated = torch.bernoulli(logits.sigmoid())

        else:
            for cell in range(self.num_cells):
                '''
                Generate the world cell by cell.
                '''
                logits = self.decode(context, generated)
                probability = logits[:, cell].sigmoid()
                generated[:, cell] = torch.bernoulli(probability)

        return generated.reshape(
            batch_size,
            num_samples,
            WORLD_SIZE,
            WORLD_SIZE
        )
