import random 
import torch
from torch.utils.data import Dataset
from environment import get_noisy_observation
from randomized_environment import (WORLD_SIZE, sample_world)

class WorldModelDataset(Dataset):
    def __init__(
        self,
        num_samples=10000,
        max_observations=12,
        error_rate=0.05,
        seed=42
    ):

        if num_samples <= 0:
            raise ValueError("Dataset must contain samples")

        if not 0 <= max_observations < WORLD_SIZE ** 2:
            raise ValueError("Invalid observation budget")

        if not 0 <= error_rate <= 1:
            raise ValueError("Invalid error rate")
        
        self.num_samples = num_samples
        self.max_observations = max_observations
        self.error_rate = error_rate
        rng = random.Random(seed)
        self.sample_seeds = []

        for i in range(num_samples):
            self.sample_seeds.append(rng.getrandbits(64))
    def __len__(self):
        return self.num_samples
    
    def __getitem__(self, index):
        rng = random.Random(self.sample_seeds[index])
        
        # Generate an artificial World
        world, ground_truth = sample_world(rng)

        # Create observation channels
        observed_mask = torch.zeros(WORLD_SIZE, WORLD_SIZE)
        
        observed_values = torch.zeros(WORLD_SIZE, WORLD_SIZE)

        # Enumerate possible sensing loactions
        locations = []

        for row in range(WORLD_SIZE):
            for column in range(WORLD_SIZE):
                locations.append((row, column))
        
        # Randomize how much the agent has observed
        num_observations = rng.randint(0, self.max_observations)

        selected_locations = rng.sample(locations, num_observations + 1)

        # Generate partial sensory information
        for row, column in selected_locations[:-1]:

            observation = get_noisy_observation(
                world,
                row,
                column,
                self.error_rate,
                rng)

            observed_mask[row,column] = 1.0

            observed_values[row,column] = observation

        # reserve an unobserved location
        action_row, action_column =(
            selected_locations[-1]
        )
        
        #Encode the candidate sensing action
        action = torch.zeros(
            1, WORLD_SIZE, WORLD_SIZE
        )

        action[0, action_row, action_column] = 1.0

        # combine the obseration channels
        observations = torch.stack(
            [observed_mask, observed_values]
        )

        # Clean occupancy target for supervised learning
        target = torch.tensor(
            float(world[action_row][action_column]),
            dtype=torch.float32
        )
        
        # Complete world for evaluation and visualiztion
        ground_truth_world = torch.tensor(world, dtype=torch.float32)

        return {
            "observations": observations,
            "action": action,
            "target": target,
            "ground_truth_world": ground_truth_world
        }