import torch
from torch.utils.data import DataLoader, Dataset
from dataset import WorldModelDataset
from model import WorldModel


def main():

    torch.manual_seed(42)

    dataset = WorldModelDataset(
        num_samples=1000,
        max_observations=12,
        error_rate=0.05,
        seed=42
    )
    
    loader = DataLoader(
        dataset,
        batch_size=32,
        shuffle=False
    )

    model = WorldModel(latent_dim=64)

    print("MODEL ARCHITECTURE:")
    print("---------------------")
    print(model)

    # Count the trainable parameters
    total_parameters = sum(
        parameter.numel()
        for parameter in model.parameters()
        if parameter.requires_grad
    )

    print("\nTrainable parameters:", total_parameters)

    # Retrieve one batch
    batch = next(iter(loader))
    observations = batch["observations"]
    actions = batch["action"]
    targets = batch["target"]

    print("\nINPUT DIMENSIONS")
    print("------------------")

    print("Observations shape:", observations.shape)
    print("Actions shape:", actions.shape)
    print("Targets shape:", targets.shape)

    # Evaluation mode
    model.eval()

    with torch.no_grad():

        latent_states = model.encode(observations)

        logits = model(observations,actions)

        probabilities = model.predict_probability(
            observations, actions
        )

    print("\nOUTPUT DIMENSIONS")
    print("------------------")
    print("Latent states:", latent_states.shape)
    print("Logits", logits.shape)
    print("Probabilities:", probabilities.shape)

    # Verify dimensions
    assert latent_states.shape == (32, 64)
    assert logits.shape == (32,)
    assert probabilities.shape == (32,)
    assert total_parameters == 38529
    
    # Verify numerical stabilitiy
    assert torch.isfinite(logits).all()

    # Verify probabilities are valid
    assert (probabilities >= 0).all()
    assert (probabilities <= 1).all()

    print("\n FIRST FIVE PREDICTIONS")
    print("---------------------")

    for i in range(5):

        print(
            f"Sample {i + 1}: "
            f"Prediction = {probabilities[i].item():.4f}, "
            f"Target = {targets[i].item():.4f}"
        )
    
    print("\nAll model tests passed.")

    visualize_model(
        model,
        dataset[0]
    )

def visualize_model(model, sample):

    import matplotlib.pyplot as plt

    observations = sample["observations"]
    world = sample["ground_truth_world"]
    world_size = world.shape[0]
    num_actions = world_size ** 2

    # Construct every possible sensing action
    actions = torch.eye(num_actions)

    actions = actions.reshape(
        num_actions,
        1,
        world_size,
        world_size
    )

    # Give each action the same observed evidence
    repeated_observations = (
        observations.unsqueeze(0).repeat(
            num_actions, 1, 1, 1
        )
    )

    model.eval()

    with torch.no_grad():

        predictions = model.predict_probability(
            repeated_observations,
            actions
        )

        latent_state = model.encode(
            observations.unsqueeze(0)
        )

    # Reconstruct the predicted visual world
    prediction_map = predictions.reshape(
        world_size, world_size
    )

    # Visualize the latent representation
    latent_map = latent_state.reshape(8, 8)

    fig, axes = plt.subplots(
        2, 3,
        figsize=(14, 9),
        constrained_layout=True
    )

    axes[0, 0].imshow(
        world,
        cmap="Blues",
        vmin=0,
        vmax=1
    )
    axes[0, 0].set_title("Ground Truth")
    axes[0, 1].imshow(
        observations[0],
        cmap="Blues",
        vmin=0,
        vmax=1
    )
    axes[0, 1].set_title("Observed Mask")
    axes[0, 2].imshow(
        observations[1],
        cmap="Blues",
        vmin=0,
        vmax=1
    )
    axes[0, 2].set_title("Observed Values")
    latent_image = axes[1, 0].imshow(
        latent_map,
        cmap="viridis"
    )
    axes[1, 0].set_title(
        "Latent Representation (64)"
    )
    fig.colorbar(
        latent_image,
        ax=axes[1, 0]
    )
    prediction_image = axes[1, 1].imshow(
        prediction_map,
        cmap="Blues",
        vmin=0,
        vmax=1
    )
    axes[1, 1].set_title(
        "Untrained Model Predictions"
    )
    fig.colorbar(
        prediction_image,
        ax=axes[1, 1]
    )
    prediction_error = torch.abs(
        prediction_map - world
    )
    error_image = axes[1, 2].imshow(
        prediction_error,
        cmap="Reds",
        vmin=0,
        vmax=1
    )
    axes[1, 2].set_title(
        "Absolute Prediction Error"
    )
    fig.colorbar(
        error_image,
        ax=axes[1, 2]
    )
    fig.suptitle(
        "Open-Sea-World-Model: Before Training"
    )
    plt.show()

if __name__ == "__main__":
    main()