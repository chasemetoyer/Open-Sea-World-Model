import torch
import matplotlib.pyplot as plt

from pathlib import Path

from randomized_environment import (
    WORLD_SIZE,
    create_position_hypotheses
)

from recurrent_belief_model import RecurrentBeliefModel

from independent_belief_model import IndependentBeliefModel

from belief_revision import (
    generate_episodes,
    create_priors,
    true_shape_probability,
    calculate_recovery
)

from train_recurrent import exact_transition


def load_models():

    checkpoint_dir = (
        Path(__file__).resolve().parent.parent
        / "checkpoints"
    )

    configurations = [
        (
            "Dependent",
            RecurrentBeliefModel,
            "recurrent_belief_model.pt"
        ),
        (
            "Independent",
            IndependentBeliefModel,
            "independent_belief_model.pt"
        )
    ]

    models = {}

    hypothesis_names = None

    for name, model_class, filename in configurations:

        checkpoint = torch.load(
            checkpoint_dir / filename,
            map_location="cpu",
            weights_only=True
        )

        model = model_class(
            num_hypotheses=checkpoint["num_hypotheses"]
        )

        model.load_state_dict(
            checkpoint["model_state_dict"]
        )

        model.eval()

        models[name] = model

        if hypothesis_names is None:

            hypothesis_names = checkpoint[
                "hypothesis_names"
            ]

        else:

            assert hypothesis_names == checkpoint[
                "hypothesis_names"
            ]

    return models, hypothesis_names

def binary_entropy(probability):

    probability = probability.clamp(
        1e-7, 1 - 1e-7
    )

    return (
        -probability * torch.log2(probability)
        - (1 - probability)
        * torch.log2(1 - probability)
    )

def calculate_information_maps(
    beliefs,
    worlds,
    square_mask,
    error_rate=0.05
):

    worlds_flat = worlds.flatten(1)

    # P(sensor reads 1 | world, action)
    likelihoods = (
        error_rate
        + (1 - 2 * error_rate) * worlds_flat
    )

    # Predict the next sensor reading
    reading_probability = beliefs @ likelihoods

    reading_entropy = binary_entropy(
        reading_probability
    )

    # Joint information gain
    conditional_entropy = (
        beliefs @ binary_entropy(likelihoods)
    )

    joint_gain = (
        reading_entropy - conditional_entropy
    )

    # Separate probabilities by shape
    square_beliefs = beliefs[:, square_mask]

    triangle_beliefs = beliefs[:, ~square_mask]

    square_mass = square_beliefs.sum(
        dim=1, keepdim=True
    )

    triangle_mass = triangle_beliefs.sum(
        dim=1, keepdim=True
    )

    # P(reading = 1 | square, action)
    square_reading = (
        square_beliefs @ likelihoods[square_mask]
    ) / square_mass.clamp_min(1e-12)

    # P(reading = 1 | triangle, action)
    triangle_reading = (
        triangle_beliefs @ likelihoods[~square_mask]
    ) / triangle_mass.clamp_min(1e-12)

    # Expected entropy conditioned on shape
    shape_conditional_entropy = (
        square_mass * binary_entropy(square_reading)
        + triangle_mass * binary_entropy(triangle_reading)
    )

    semantic_gain = (
        reading_entropy - shape_conditional_entropy
    )

    return (
        joint_gain.clamp_min(0),
        semantic_gain.clamp_min(0)
    )

def select_actions(
    beliefs,
    worlds,
    square_mask,
    observed_mask,
    random_priority,
    policy
):

    if policy == "Random":

        scores = random_priority

    else:

        joint_gain, semantic_gain = (
            calculate_information_maps(
                beliefs,
                worlds,
                square_mask
            )
        )

        if policy == "Joint":

            scores = joint_gain

        elif policy == "Semantic":

            scores = semantic_gain

        else:

            raise ValueError("Unknown policy")

    # Prevent observing the same cell twice
    scores = scores.masked_fill(
        observed_mask,
        float("-inf")
    )

    # Identify equally informative actions
    best_scores = scores.max(
        dim=1, keepdim=True
    ).values

    ties = (
        torch.isclose(
            scores,
            best_scores,
            atol=1e-7,
            rtol=0
        )
        & ~observed_mask
    )

    # Reproducible random tie-breaking
    tie_scores = random_priority.masked_fill(
        ~ties,
        float("-inf")
    )

    return tie_scores.argmax(dim=1)

def test_information_maps(worlds, square_mask):

    prior = torch.full(
        (1, len(worlds)),
        1.0 / len(worlds)
    )

    joint, semantic = calculate_information_maps(
        prior,
        worlds,
        square_mask
    )

    assert joint.shape == (1, 81)

    assert semantic.shape == (1, 81)

    # Shape information cannot exceed joint information
    assert (semantic <= joint + 1e-6).all()

    # A completely certain agent gains no information
    certain = torch.zeros_like(prior)

    certain[0, 0] = 1.0

    joint, semantic = calculate_information_maps(
        certain,
        worlds,
        square_mask
    )

    assert joint.abs().max().item() < 1e-5

    assert semantic.abs().max().item() < 1e-5

    print("Information gain tests passed.")

@torch.no_grad()
def run_agent(
    model_name,
    model,
    policy,
    prior,
    labels,
    sensor_table,
    random_priority,
    worlds,
    square_mask,
    budget=24
):

    num_episodes = len(labels)

    num_cells = WORLD_SIZE ** 2

    log_beliefs = prior.log()

    observed_mask = torch.zeros(
        num_episodes,
        num_cells,
        dtype=torch.bool
    )

    indices = torch.arange(num_episodes)

    confidence_history = [
        true_shape_probability(
            prior, labels, square_mask
        )
    ]

    nll_history = [
        -log_beliefs[indices, labels]
    ]

    action_history = []

    for step in range(budget):

        beliefs = log_beliefs.exp()

        # Agent chooses where to look
        actions = select_actions(
            beliefs,
            worlds,
            square_mask,
            observed_mask,
            random_priority,
            policy
        )

        # Environment provides a sensor reading
        readings = sensor_table[
            indices, actions
        ]

        observed_mask[indices, actions] = True

        # Agent revises its internal beliefs
        if model_name == "Bayesian":

            log_beliefs = exact_transition(
                log_beliefs,
                actions,
                readings,
                worlds
            )

        else:

            log_beliefs = model(
                log_beliefs,
                actions,
                readings
            )

        confidence = true_shape_probability(
            log_beliefs.exp(),
            labels,
            square_mask
        )

        confidence_history.append(confidence)

        nll_history.append(
            -log_beliefs[indices, labels]
        )

        action_history.append(actions)

    return {
        "confidence": torch.stack(
            confidence_history, dim=1
        ),

        "nll": torch.stack(
            nll_history, dim=1
        ),

        "actions": torch.stack(
            action_history, dim=1
        )
    }

def run_experiments(models, worlds, square_mask):

    num_episodes = 1000

    num_cells = WORLD_SIZE ** 2

    # Generate all possible sensor readings in advance
    labels, locations, readings = generate_episodes(
        worlds,
        num_episodes=num_episodes,
        observation_budget=num_cells,
        seed=73021
    )

    sensor_table = torch.zeros(
        num_episodes, num_cells
    )

    sensor_table.scatter_(
        1, locations, readings
    )

    # Shared random priorities for fair tie-breaking
    generator = torch.Generator().manual_seed(73022)

    random_priority = torch.rand(
        num_episodes,
        num_cells,
        generator=generator
    )

    priors = create_priors(
        labels,
        square_mask
    )

    same_shape = (
        square_mask.unsqueeze(0)
        == square_mask[labels].unsqueeze(1)
    )

    priors["Incorrect 75%"] = torch.where(
        same_shape,
        0.25 / 25,
        0.75 / 25
    )

    conditions = [
        "Incorrect",
        "Incorrect 75%",
        "Neutral",
        "Correct"
    ]

    all_models = {
        **models,
        "Bayesian": None
    }

    results = {}

    for condition in conditions:

        print(f"\n{condition.upper()} PRIOR")
        print("=" * 50)

        results[condition] = {}

        prior = priors[condition]

        for model_name, model in all_models.items():

            for policy in [
                "Random", "Joint", "Semantic"
            ]:

                result = run_agent(
                    model_name,
                    model,
                    policy,
                    prior,
                    labels,
                    sensor_table,
                    random_priority,
                    worlds,
                    square_mask
                )

                name = f"{model_name} | {policy}"

                results[condition][name] = result

                print(f"\n{name}")

                # Evaluate two observation budgets
                for budget in [12, 24]:

                    history = result[
                        "confidence"
                    ][:, :budget + 1]

                    metrics = calculate_recovery(
                        history
                    )

                    nll = result[
                        "nll"
                    ][:, budget].mean().item()

                    print(f"Budget: {budget}")

                    print(
                        f"  Correct confidence: "
                        f"{metrics['mean_final_confidence']:.2%}"
                    )

                    print(
                        f"  Final shape accuracy: "
                        f"{metrics['final_correct']:.2%}"
                    )

                    print(
                        f"  Joint NLL: {nll:.4f}"
                    )

                    if condition.startswith("Incorrect"):

                        print(
                            f"  Recovery: "
                            f"{metrics['recovery_rate']:.2%}"
                        )

                        print(
                            f"  Restricted latency: "
                            f"{metrics['restricted_latency']:.4f}"
                        )

    return results

def visualize_results(results):

    colors = {
        "Random": "gray",
        "Joint": "tab:blue",
        "Semantic": "tab:orange"
    }

    # Compare recovery under incorrect priors
    fig, axes = plt.subplots(
        2, 3,
        figsize=(16, 9),
        constrained_layout=True
    )

    conditions = [
        "Incorrect",
        "Incorrect 75%"
    ]

    models = [
        "Dependent",
        "Independent",
        "Bayesian"
    ]

    for row, condition in enumerate(conditions):

        for column, model in enumerate(models):

            ax = axes[row, column]

            for policy in [
                "Random", "Joint", "Semantic"
            ]:

                name = f"{model} | {policy}"

                history = results[
                    condition
                ][name]["confidence"]

                recovered = (
                    history > 0.5 + 1e-6
                ).float()

                cumulative = torch.cummax(
                    recovered, dim=1
                ).values.mean(dim=0)

                ax.plot(
                    range(len(cumulative)),
                    cumulative.numpy(),
                    color=colors[policy],
                    marker="o",
                    markersize=3,
                    label=policy
                )

            ax.axvline(
                12,
                color="gray",
                linestyle="--",
                alpha=0.5
            )

            ax.set_title(
                f"{model}\n{condition} Prior"
            )

            ax.set_xlabel("Observation Step")
            ax.set_ylabel("Fraction Recovered")
            ax.set_ylim(0, 1.05)
            ax.legend()
            ax.grid(alpha=0.3)

    fig.suptitle(
        "Active Perception: Belief Recovery"
    )

    # Compare correct shape confidence
    fig, axes = plt.subplots(
        2, 2,
        figsize=(13, 9),
        constrained_layout=True
    )

    for ax, condition in zip(
        axes.flatten(),
        results.keys()
    ):

        for name, result in results[
            condition
        ].items():

            history = result["confidence"]

            ax.plot(
                history.mean(dim=0).numpy(),
                label=name
            )

        ax.axhline(
            0.5,
            color="gray",
            linestyle="--"
        )

        ax.axvline(
            12,
            color="gray",
            linestyle=":"
        )

        ax.set_title(condition)
        ax.set_xlabel("Observation Step")
        ax.set_ylabel("Correct Shape Probability")
        ax.set_ylim(0, 1.05)
        ax.legend(fontsize=7)
        ax.grid(alpha=0.3)

    fig.suptitle(
        "Active Perception: Belief Evolution"
    )

def visualize_actions(results, worlds):

    fig, axes = plt.subplots(
        3, 3,
        figsize=(12, 11),
        constrained_layout=True
    )

    models = [
        "Dependent",
        "Independent",
        "Bayesian"
    ]

    policies = [
        "Random",
        "Joint",
        "Semantic"
    ]

    condition = "Incorrect 75%"

    for row, model in enumerate(models):

        for column, policy in enumerate(policies):

            ax = axes[row, column]

            name = f"{model} | {policy}"

            actions = results[
                condition
            ][name]["actions"][:, :12]

            # Count how often each cell was selected
            frequency = torch.bincount(
                actions.flatten(),
                minlength=WORLD_SIZE ** 2
            ).float()

            frequency /= actions.shape[0]

            frequency = frequency.reshape(
                WORLD_SIZE, WORLD_SIZE
            )

            image = ax.imshow(
                frequency,
                cmap="Blues",
                vmin=0,
                vmax=1
            )

            ax.set_title(
                f"{model} | {policy}"
            )

            fig.colorbar(image, ax=ax)

    fig.suptitle(
        "Active Perception: Sensing Frequencies"
    )

def main():

    models, hypothesis_names = load_models()

    hypotheses = create_position_hypotheses()

    worlds = torch.tensor(
        [
            hypotheses[name]
            for name in hypothesis_names
        ],
        dtype=torch.float32
    )

    square_mask = torch.tensor([
        name[0] == "square"
        for name in hypothesis_names
    ])

    test_information_maps(
        worlds,
        square_mask
    )

    print("\nNEURAL ACTIVE PERCEPTION")
    print("-------------------------")

    print("Inference models: 3")
    print("Perception policies: 3")
    print("Prior conditions: 4")
    print("Episodes per condition: 1000")

    results = run_experiments(
        models,
        worlds,
        square_mask
    )

    visualize_results(results)

    visualize_actions(
        results,
        worlds
    )

    plt.show()


if __name__ == "__main__":
    main()