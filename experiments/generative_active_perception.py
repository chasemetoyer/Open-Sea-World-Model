import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import torch
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from generative_world_model import GenerativeWorldModel
from autoregressive_world_model import (
    AutoregressiveWorldModel
)
from randomized_environment import (
    WORLD_SIZE,
    create_position_hypotheses
)
from bayesian_predictor import bayesian_predict_world

PROJECT_ROOT = Path(__file__).resolve().parent.parent
# Number of episodes
NUM_EPISODES = 128
# Number of observations per episode
OBSERVATION_BUDGET = 12
# Number of samples for the generative world model
NUM_SAMPLES = 64
# Batch size
BATCH_SIZE = 16
# Number of holdout cells
HOLDOUT_CELLS = 16
# Sensor error rate
SENSOR_ERROR = 0.05
# Number of cells in the world
NUM_CELLS = WORLD_SIZE ** 2
# Seeds for the dataset and generation
DATASET_SEED = 10500
GENERATION_SEED = 10501

# Policies for the active perception
POLICIES = [
    "Random",
    "Coordinate prior",
    "Factorized",
    "CVAE",
    "Autoregressive",
    "Bayesian"
]

def load_models():
    checkpoint_dir = PROJECT_ROOT / "checkpoints"
    '''
    Load the CVAE generative world model.
    '''
    checkpoint = torch.load(
        checkpoint_dir / "generative_world_model.pt",
        map_location="cpu",
        weights_only=True
    )
    cvae = GenerativeWorldModel(latent_dim=checkpoint["latent_dim"])
    cvae.load_state_dict(checkpoint["model_state_dict"])
    models = {"CVAE": cvae}

    for name in ["Factorized", "Autoregressive"]:
        '''
        Load the autoregressive world model.
        '''
        checkpoint = torch.load(
            checkpoint_dir
            / f"{name.lower()}_world_model.pt",
            map_location="cpu",
            weights_only=True
        )
        model = AutoregressiveWorldModel(hidden_dim=checkpoint["hidden_dim"], autoregressive=checkpoint["autoregressive"])
        model.load_state_dict(checkpoint["model_state_dict"])
        models[name] = model

    for name, model in models.items():
        model.eval()
        for parameter in model.parameters():
            parameter.requires_grad_(False)
        print(f"Loaded frozen model: {name}")
    return models

def binary_entropy(probability):
    '''
    Calculate the binary entropy of a probability.
    '''
    probability = probability.clamp(1e-7, 1 - 1e-7)
    return -(
        probability * torch.log2(probability)
        + (1 - probability)
        * torch.log2(1 - probability)
    )


def information_gain(occupancy):
    '''
    Calculate the information gain of a cell.
    '''
    reading_probability = SENSOR_ERROR + (1 - 2 * SENSOR_ERROR) * occupancy
    sensor_entropy = binary_entropy(torch.tensor(SENSOR_ERROR))
    gain = binary_entropy(reading_probability) - sensor_entropy
    return gain.clamp_min(0)


def test_information_gain():
    '''
    Test the information gain function.
    '''
    probabilities = torch.tensor([0.0, 0.5, 1.0])
    gains = information_gain(probabilities)
    assert gains[0].item() < 1e-5
    assert gains[2].item() < 1e-5
    assert abs(gains[1].item() - 0.713603) < 1e-5
    assert gains.argmax().item() == 1
    print("Information gain tests passed.")

def create_evaluation_episodes(templates):

    generator = torch.Generator().manual_seed(DATASET_SEED)

    labels = torch.randint(
        0,
        len(templates),
        (NUM_EPISODES,),
        generator=generator
    )

    worlds = templates[labels]

    # Shared sensor corruption at every coordinate
    sensor_errors = (
        torch.rand(
            NUM_EPISODES,
            NUM_CELLS,
            generator=generator
        ) < SENSOR_ERROR
    )

    readings = torch.logical_xor(
        worlds.flatten(1).bool(),
        sensor_errors
    ).float()

    # Shared randomized coordinate ordering
    order = torch.rand(
        NUM_EPISODES,
        NUM_CELLS,
        generator=generator
    ).argsort(dim=1)

    holdout = torch.zeros(NUM_EPISODES, NUM_CELLS, dtype=torch.bool)
    holdout.scatter_(1, order[:, :HOLDOUT_CELLS], True)
    assert (holdout.sum(dim=1) == HOLDOUT_CELLS).all()

    return {
        "labels": labels,
        "worlds": worlds,
        "readings": readings,
        "order": order,
        "holdout": holdout
    }

@torch.no_grad()
def predict_occupancy(policy, observations, models, templates):
    '''
    Predict the occupancy of the world.
    '''
    batch_size = len(observations)

    if policy == "Random":
        return torch.zeros(
            batch_size, NUM_CELLS
        )

    if policy == "Coordinate prior":
        prior = templates.mean(dim=0)
        return prior.flatten().unsqueeze(0).expand(
            batch_size, -1
        )

    if policy == "Bayesian":
        occupancy, _ = bayesian_predict_world(
            observations,
            templates
        )
        return occupancy.flatten(1)

    # Generate alternative visual explanations
    model = models[policy]
    samples = model.imagine(
        observations,
        num_samples=NUM_SAMPLES
    )

    # The CVAE returns conditional probability maps.
    # Convert them into actual binary worlds.
    if policy == "CVAE":
        samples = torch.bernoulli(samples)

    assert samples.shape == (
        batch_size,
        NUM_SAMPLES,
        WORLD_SIZE,
        WORLD_SIZE
    )

    # Aggregate the internally generated worlds
    occupancy = samples.float().mean(dim=1)
    return occupancy.flatten(1)

def select_actions(policy, observations, occupancy, holdout, order):
    '''
    Select the actions for the active perception.
    '''
    observed = observations[:, 0].flatten(1).bool()
    unavailable = observed | holdout

    if policy == "Random":
        scores = torch.zeros_like(occupancy)

    else:
        scores = information_gain(occupancy)

    scores = scores.masked_fill(
        unavailable,
        float("-inf")
    )
    assert torch.isfinite(scores).any(dim=1).all()

    # Randomized tie-breaking shared across policies
    ordered_scores = scores.gather(1, order)
    selected = ordered_scores.argmax(dim=1)
    actions = order.gather(
        1, selected.unsqueeze(1)
    ).squeeze(1)
    rows = torch.arange(len(actions))
    assert not unavailable[rows, actions].any()
    return actions

@torch.no_grad()
def evaluate_evidence(
    observations,
    worlds,
    labels,
    holdout,
    templates,
    triangle_mask
):

    occupancy, posterior = bayesian_predict_world(
        observations,
        templates
    )

    rows = torch.arange(len(labels))

    true_probability = posterior[
        rows, labels
    ]

    joint_nll = -true_probability.double().clamp_min(
        1e-30
    ).log()

    # Probability that the object is a triangle
    triangle_probability = posterior[
        :, triangle_mask
    ].sum(dim=1)

    true_triangle = triangle_mask[labels]

    correct_confidence = torch.where(
        true_triangle,
        triangle_probability,
        1 - triangle_probability
    )

    # Handle equally probable shapes fairly
    shape_accuracy = torch.where(
        torch.isclose(
            correct_confidence,
            torch.full_like(correct_confidence, 0.5)
        ),
        0.5,
        (correct_confidence > 0.5).float()
    )

    squared_error = (
        occupancy.flatten(1)
        - worlds.flatten(1)
    ).pow(2)

    holdout_brier = (
        (squared_error * holdout).sum(dim=1)
        / holdout.sum(dim=1)
    )

    return {
        "joint_nll": joint_nll,
        "correct_confidence": correct_confidence,
        "shape_accuracy": shape_accuracy,
        "holdout_brier": holdout_brier
    }

@torch.no_grad()
def run_policy(
    policy,
    episodes,
    models,
    templates,
    triangle_mask
):

    torch.manual_seed(GENERATION_SEED)

    results = {
        "joint_nll": [],
        "correct_confidence": [],
        "shape_accuracy": [],
        "holdout_brier": []
    }

    all_actions = []
    all_observations = []

    for start in range(
        0, NUM_EPISODES, BATCH_SIZE
    ):

        end = min(
            start + BATCH_SIZE,
            NUM_EPISODES
        )

        batch = {
            key: value[start:end]
            for key, value in episodes.items()
        }

        size = end - start

        observations = torch.zeros(
            size, 2, WORLD_SIZE, WORLD_SIZE
        )

        history = {
            key: []
            for key in results
        }

        actions_history = []

        for step in range(OBSERVATION_BUDGET + 1):

            metrics = evaluate_evidence(
                observations,
                batch["worlds"],
                batch["labels"],
                batch["holdout"],
                templates,
                triangle_mask
            )

            for name, values in metrics.items():

                history[name].append(values)

            if step == OBSERVATION_BUDGET:

                break

            # 1. Imagine possible worlds
            occupancy = predict_occupancy(
                policy,
                observations,
                models,
                templates
            )

            # 2. Choose where to investigate
            actions = select_actions(
                policy,
                observations,
                occupancy,
                batch["holdout"],
                batch["order"]
            )

            actions_history.append(actions.clone())

            rows = torch.arange(size)

            # 3. Acquire the actual sensor reading
            readings = batch["readings"][
                rows, actions
            ]

            # 4. Store the new sensory evidence
            flat_mask = observations[:, 0].flatten(1)

            flat_values = observations[:, 1].flatten(1)

            flat_mask[rows, actions] = 1.0

            flat_values[rows, actions] = readings

            observations[:, 0] = flat_mask.reshape(
                size, WORLD_SIZE, WORLD_SIZE
            )

            observations[:, 1] = flat_values.reshape(
                size, WORLD_SIZE, WORLD_SIZE
            )

            # Next iteration regenerates hypotheses
            # using all acquired evidence.

        for name in results:

            results[name].append(
                torch.stack(
                    history[name],
                    dim=1
                )
            )

        all_actions.append(
            torch.stack(
                actions_history,
                dim=1
            )
        )

        all_observations.append(
            observations.clone()
        )

        print(
            f"{policy}: "
            f"completed {end}/{NUM_EPISODES} episodes"
        )

    results = {
        name: torch.cat(values, dim=0)
        for name, values in results.items()
    }

    results["actions"] = torch.cat(
        all_actions, dim=0
    )

    results["observations"] = torch.cat(
        all_observations, dim=0
    )

    return results


def visualize_results(results, episodes, output_dir):

    steps = range(OBSERVATION_BUDGET + 1)

    fig, axes = plt.subplots(
        2, 2,
        figsize=(14, 10),
        constrained_layout=True
    )

    metrics = [
        ("joint_nll", "Complete World NLL"),
        ("correct_confidence", "Correct Shape Confidence"),
        ("shape_accuracy", "Shape Accuracy"),
        ("holdout_brier", "Unseen Cell Brier Score")
    ]

    for ax, (metric, title) in zip(
        axes.flatten(), metrics
    ):

        for policy, result in results.items():

            mean = result[metric].mean(dim=0)

            ax.plot(
                steps,
                mean.numpy(),
                marker="o",
                markersize=3,
                label=policy
            )

        ax.set_title(title)
        ax.set_xlabel("Observation step")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Generative Active Perception"
    )

    fig.savefig(
        output_dir / "active_imagination_metrics.png",
        dpi=200
    )

    # Visualize sensing decisions in one shared world
    fig, axes = plt.subplots(
        2, 4,
        figsize=(15, 8),
        constrained_layout=True
    )

    axes = axes.flatten()

    cmap = plt.get_cmap("Blues").copy()
    cmap.set_bad("lightgray")

    example = 0

    axes[0].imshow(
        episodes["worlds"][example].numpy(),
        cmap=cmap,
        vmin=0,
        vmax=1
    )

    axes[0].set_title("Ground Truth")

    for index, (policy, result) in enumerate(
        results.items(), start=1
    ):

        observation = result["observations"][example]

        evidence = torch.full(
            (WORLD_SIZE, WORLD_SIZE),
            float("nan")
        )

        mask = observation[0].bool()

        evidence[mask] = observation[1][mask]

        ax = axes[index]

        ax.imshow(
            evidence.numpy(),
            cmap=cmap,
            vmin=0,
            vmax=1
        )

        for step, action in enumerate(
            result["actions"][example]
        ):

            row = action.item() // WORLD_SIZE
            col = action.item() % WORLD_SIZE

            ax.text(
                col,
                row,
                str(step + 1),
                ha="center",
                va="center",
                color="red",
                fontsize=9
            )

        reserved = episodes["holdout"][
            example
        ].reshape(WORLD_SIZE, WORLD_SIZE)

        for row, col in reserved.nonzero():

            ax.add_patch(
                Rectangle(
                    (col.item() - 0.5, row.item() - 0.5),
                    1,
                    1,
                    fill=False,
                    edgecolor="purple",
                    linewidth=1.2
                )
            )

        ax.set_title(policy)

    for ax in axes:

        ax.set_xticks([])
        ax.set_yticks([])

    axes[7].axis("off")

    fig.suptitle(
        "Exploration Trajectories: "
        "Numbers = Observation Order"
    )

    fig.savefig(
        output_dir / "active_imagination_trajectories.png",
        dpi=200
    )

    plt.show()


def main():

    test_information_gain()

    hypotheses = create_position_hypotheses()

    templates = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    triangle_mask = torch.tensor([
        key[0] == "triangle"
        for key in hypotheses.keys()
    ], dtype=torch.bool)

    assert triangle_mask.sum().item() == 25

    models = load_models()

    episodes = create_evaluation_episodes(
        templates
    )

    results = {}

    print("\nGENERATIVE ACTIVE PERCEPTION")
    print("-----------------------------")

    print("Episodes:", NUM_EPISODES)
    print("Observation budget:", OBSERVATION_BUDGET)
    print("Generated samples:", NUM_SAMPLES)
    print("Reserved cells:", HOLDOUT_CELLS)

    for policy in POLICIES:

        print(f"\nRUNNING: {policy}")

        results[policy] = run_policy(
            policy,
            episodes,
            models,
            templates,
            triangle_mask
        )

    summary = {}

    print("\nFINAL PERCEPTION RESULTS")
    print("------------------------")

    random_nll = results["Random"][
        "joint_nll"
    ][:, -1]

    for policy, result in results.items():

        summary[policy] = {}

        print(f"\n{policy.upper()}")

        for metric in [
            "joint_nll",
            "correct_confidence",
            "shape_accuracy",
            "holdout_brier"
        ]:

            initial = result[metric][
                :, 0
            ].mean().item()

            final = result[metric][
                :, -1
            ].mean().item()

            summary[policy][metric] = {
                "initial": initial,
                "final": final
            }

            print(
                f"{metric}: "
                f"{initial:.6f} -> {final:.6f}"
            )

        paired_benefit = (
            random_nll
            - result["joint_nll"][:, -1]
        ).mean().item()

        summary[policy]["nll_benefit_vs_random"] = (
            paired_benefit
        )

        print(
            "NLL benefit vs random:",
            round(paired_benefit, 6)
        )

    output_dir = (
        PROJECT_ROOT
        / "results"
        / "generative"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    serializable_results = {
        policy: {
            key: value.tolist()
            for key, value in result.items()
        }
        for policy, result in results.items()
    }

    with open(
        output_dir / "active_imagination.json",
        "w"
    ) as file:

        json.dump({
            "config": {
                "episodes": NUM_EPISODES,
                "observation_budget": OBSERVATION_BUDGET,
                "generated_samples": NUM_SAMPLES,
                "sensor_error": SENSOR_ERROR,
                "holdout_cells": HOLDOUT_CELLS,
                "dataset_seed": DATASET_SEED,
                "generation_seed": GENERATION_SEED
            },

            "summary": summary,

            "results": serializable_results,

            "evaluation_episodes": {
                key: value.tolist()
                for key, value in episodes.items()
            }

        }, file, indent=4)

    print("\nResults saved to:", output_dir)

    visualize_results(
        results,
        episodes,
        output_dir
    )


if __name__ == "__main__":
    main()