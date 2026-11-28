import torch
import matplotlib.pyplot as plt

from dataset import WorldModelDataset


def main():

    dataset = WorldModelDataset(
        num_samples=10000,
        max_observations=12,
        error_rate=0.05,
        seed=42
    )

    print("Dataset size:", len(dataset))

    sample = dataset[0]

    observations = sample["observations"]
    action = sample["action"]
    target = sample["target"]
    world = sample["ground_truth_world"]

    print("Observation shape:", observations.shape)
    print("Action shape:", action.shape)
    print("Target shape:", target.shape)
    print("World shape:", world.shape)

    print("Target:", target.item())

    print(
        "Observed cells:",
        int(observations[0].sum().item())
    )

    # Verify tensor dimensions
    assert observations.shape == (2, 9, 9)
    assert action.shape == (1, 9, 9)
    assert world.shape == (9, 9)
    assert target.ndim == 0

    # Verify exactly one candidate location
    assert action.sum().item() == 1

    # Verify candidate action is unobserved
    overlap = action[0] * observations[0]

    assert overlap.sum().item() == 0

    # Verify target matches ground truth
    actual_target = (action[0] * world).sum()

    assert target.item() == actual_target.item()

    # Verify reproducibility
    repeated_sample = dataset[0]

    for key in sample:

        assert torch.equal(
            sample[key],
            repeated_sample[key]
        )

    print("\nAll dataset tests passed.")

    # Visualize the training example
    fig, axes = plt.subplots(
        2, 2,
        figsize=(9, 9)
    )

    axes[0, 0].imshow(
        world,
        cmap="Blues",
        vmin=0,
        vmax=1
    )

    axes[0, 0].set_title(
        "Ground Truth"
    )

    axes[0, 1].imshow(
        observations[0],
        cmap="Blues",
        vmin=0,
        vmax=1
    )

    axes[0, 1].set_title(
        "Observed Mask"
    )

    axes[1, 0].imshow(
        observations[1],
        cmap="Blues",
        vmin=0,
        vmax=1
    )

    axes[1, 0].set_title(
        "Observed Values"
    )

    axes[1, 1].imshow(
        action[0],
        cmap="Oranges",
        vmin=0,
        vmax=1
    )

    axes[1, 1].set_title(
        f"Candidate Action | Target: {target.item():.0f}"
    )

    fig.suptitle(
        "Open-Sea-World-Model: Training Sample"
    )

    plt.tight_layout()

    plt.show()


if __name__ == "__main__":
    main()