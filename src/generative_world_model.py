import torch
import torch.nn as nn
from randomized_environment import WORLD_SIZE


class GenerativeWorldModel(nn.Module):
    '''
    Generative World Model.
    '''
    def __init__(self, latent_dim=8):
        '''
        Initialize the Generative World Model.
        '''
        super().__init__()

        self.latent_dim = latent_dim
        self.num_cells = WORLD_SIZE ** 2
        self.context_encoder = nn.Sequential(
            nn.Flatten(),
            nn.Linear(2 * self.num_cells, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU()
        )
        # Conditional prior: p(z | observations)
        self.prior_network = nn.Sequential(
            nn.Linear(64, 128),
            nn.ReLU(),
            nn.Linear(128, 2 * latent_dim)
        )
        # Training posterior: q(z | observations, world)
        self.posterior_network = nn.Sequential(
            nn.Linear(64 + self.num_cells, 128),
            nn.ReLU(),
            nn.Linear(128, 2 * latent_dim)
        )
        # Generate a complete world
        self.decoder = nn.Sequential(
            nn.Linear(64 + latent_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 128),
            nn.ReLU(),
            nn.Linear(128, self.num_cells)
        )
    def get_distribution(self, parameters):
        '''
        Get the distribution of the parameters.
        '''
        mean, log_variance = parameters.chunk(2, dim=-1)
        log_variance = log_variance.clamp(-8, 6)
        return mean, log_variance

    def encode_prior(self, context):
        '''
        Encode the prior.
        '''
        parameters = self.prior_network(context)
        return self.get_distribution(parameters)

    def encode_posterior(self, context, worlds):
        '''
        Encode the posterior.
        '''
        combined = torch.cat(
            [context, worlds.flatten(1)],
            dim=1
        )
        parameters = self.posterior_network(combined)
        return self.get_distribution(parameters)
    
    def reparameterize(self, mean, log_variance):
        '''
        Reparameterize the distribution.
        '''
        std = torch.exp(0.5 * log_variance)
        noise = torch.randn_like(std)
        return mean + std * noise

    def decode(self, context, latent):
        '''
        The decoder receives the current sensory context and a latent hypothesis
        It outputs 81 occupancy logits representing a possible complete environment.
        '''
        combined = torch.cat(
            [context, latent],
            dim=-1
        )
        logits = self.decoder(combined)
        return logits.reshape(*logits.shape[:-1], WORLD_SIZE, WORLD_SIZE)
    
    def forward(self, observations, worlds):
        '''
        Forward pass. We sample from training posterior here because we have acess
        to complete world during training.
        '''
        context = self.context_encoder(observations)
        prior_mean, prior_logvar = (self.encode_prior(context))
        posterior_mean, posterior_logvar = (self.encode_posterior(context, worlds))
        latent = self.reparameterize(posterior_mean, posterior_logvar)
        logits = self.decode(context,latent)

        return {
            "logits": logits, 
            "prior_mean": prior_mean, 
            "prior_logvar": prior_logvar, 
            "posterior_mean": posterior_mean, 
            "posterior_logvar": posterior_logvar,
            "latent": latent}


    def imagine(self,observations, num_samples=8):
        '''
        Generates multiple candidate occpuancy maps without receiving
        the actual world or accessing any predfined templates
        '''
        context = self.context_encoder(observations)
        mean, log_variance = self.encode_prior(context)
        std = torch.exp(0.5 * log_variance)
        batch_size = observations.shape[0]

        # Sample multiple latent explanations
        noise = torch.randn(
            batch_size,
            num_samples,
            self.latent_dim,
            device=observations.device
        )
        latents = mean.unsqueeze(1) + std.unsqueeze(1) * noise
        context = context.unsqueeze(1).expand(-1, num_samples, -1)
        logits = self.decode(context, latents)
        return torch.sigmoid(logits)

