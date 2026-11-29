import json
from pathlib import Path
import torch
import torch.nn.functional as F
import matplotlib.pyplot as plt
import sys
sys.path.append(str(Path(__file__).parent.parent))
from generative_active_perception import PROJECT_ROOT, load_models, WORLD_SIZE
from randomized_environment import create_position_hypotheses
from bayesian_predictor import bayesian_predict_world

# Hyperparameters
NUM_SAMPLES = 128
BATCH_SIZE = 16
EVALUATION_SEED = 11500
BOOTSTRAP_SEED = 11501
# Number of cells in the world
NUM_CELLS = WORLD_SIZE ** 2
# List of inference models to evaluate
INFERENCE_MODELS = [
    "Factorized",
    "CVAE",
    "Autoregressive",
    "Bayesian"
]

def load_experiment():

    path = (
        PROJECT_ROOT
        / "results"
        / "generative"
        / "active_imagination.json"
    )

    with open(path) as file:

        experiment = json.load(file)

    episodes = experiment["evaluation_episodes"]

    worlds = torch.tensor(
        episodes["worlds"],
        dtype=torch.float32
    )

    holdout = torch.tensor(
        episodes["holdout"],
        dtype=torch.bool
    )

    readings = torch.tensor(
        episodes["readings"],
        dtype=torch.float32
    )

    observations = {}

    for policy, result in experiment["results"].items():

        evidence = torch.tensor(
            result["observations"],
            dtype=torch.float32
        )

        mask = evidence[:, 0].flatten(1).bool()

        values = evidence[:, 1].flatten(1)

        # Ensure no reserved cell was observed
        assert not (mask & holdout).any()

        # Verify the observation budget
        assert (
            mask.sum(dim=1)
            == experiment["config"]["observation_budget"]
        ).all()

        # Verify recorded sensory readings
        torch.testing.assert_close(
            values[mask],
            readings[mask]
        )

        observations[policy] = evidence

    observations = {
        "No evidence": torch.zeros_like(
            next(iter(observations.values()))
        ),
        **observations
    }

    print("Saved experiment loaded.")
    print("Evaluation episodes:", len(worlds))
    print("Evidence conditions:", len(observations))

    return worlds, holdout, observations

@torch.no_grad()
def predict_distribution(
    name,
    observations,
    indices,
    models,
    templates
):

    batch_size = len(observations)

    if name == "Factorized":

        empty_worlds = torch.zeros(
            batch_size,
            WORLD_SIZE,
            WORLD_SIZE
        )

        probabilities = models[name](
            observations,
            empty_worlds
        ).sigmoid()

        marginal = probabilities.gather(
            1, indices
        ).double()

        # Independent cell probabilities
        joint_11 = (
            marginal.unsqueeze(2)
            * marginal.unsqueeze(1)
        )

    elif name == "Bayesian":

        _, posterior = bayesian_predict_world(
            observations,
            templates
        )

        possible_worlds = (
            templates.flatten(1)
            .unsqueeze(0)
            .expand(batch_size, -1, -1)
        )

        selected = possible_worlds.gather(
            2,
            indices.unsqueeze(1).expand(
                -1, len(templates), -1
            )
        ).double()

        weights = posterior.double().unsqueeze(2)

        marginal = (
            selected * weights
        ).sum(dim=1)

        joint_11 = torch.bmm(
            selected.transpose(1, 2),
            selected * weights
        )

    else:

        samples = models[name].imagine(
            observations,
            num_samples=NUM_SAMPLES
        )

        selected = samples.flatten(2).gather(
            2,
            indices.unsqueeze(1).expand(
                -1, NUM_SAMPLES, -1
            )
        ).double()

        marginal = selected.mean(dim=1)

        joint_11 = torch.bmm(
            selected.transpose(1, 2),
            selected
        ) / NUM_SAMPLES

    return marginal, joint_11

def pairwise_brier(marginal, joint_11, truth):

    num_cells = marginal.shape[1]

    pairs = torch.triu_indices(
        num_cells,
        num_cells,
        offset=1
    )

    i, j = pairs

    p_i = marginal[:, i]
    p_j = marginal[:, j]

    p_11 = joint_11[:, i, j]

    p_10 = p_i - p_11
    p_01 = p_j - p_11
    p_00 = 1 - p_i - p_j + p_11

    probabilities = torch.stack([
        p_00,
        p_01,
        p_10,
        p_11
    ], dim=-1)

    assert (
        probabilities >= -1e-6
    ).all()

    probabilities = probabilities.clamp(0, 1)

    torch.testing.assert_close(
        probabilities.sum(dim=-1),
        torch.ones_like(p_11),
        atol=1e-6,
        rtol=1e-6
    )

    labels = (
        2 * truth[:, i].long()
        + truth[:, j].long()
    )

    targets = F.one_hot(
        labels,
        num_classes=4
    ).double()

    score = (
        (probabilities - targets)
        .pow(2)
        .sum(dim=-1)
        .mean(dim=1)
    )

    return score

def calculate_metrics(
    marginal,
    joint_11,
    truth
):

    occupancy_brier = (
        (marginal - truth)
        .pow(2)
        .mean(dim=1)
    )

    joint_brier = pairwise_brier(
        marginal,
        joint_11,
        truth
    )

    independent_joint = (
        marginal.unsqueeze(2)
        * marginal.unsqueeze(1)
    )

    independent_brier = pairwise_brier(
        marginal,
        independent_joint,
        truth
    )

    dependency_benefit = (
        independent_brier - joint_brier
    )

    return {
        "occupancy_brier": occupancy_brier,
        "joint_brier": joint_brier,
        "independent_brier": independent_brier,
        "dependency_benefit": dependency_benefit
    }

def test_metrics():

    # Two uncertain cells
    marginal = torch.tensor(
        [[0.5, 0.5]],
        dtype=torch.float64
    )

    # Perfectly correlated cells
    joint = torch.tensor(
        [[[0.5, 0.5],
          [0.5, 0.5]]],
        dtype=torch.float64
    )

    truth = torch.tensor(
        [[1.0, 1.0]],
        dtype=torch.float64
    )

    metrics = calculate_metrics(
        marginal,
        joint,
        truth
    )

    assert abs(
        metrics["joint_brier"].item() - 0.5
    ) < 1e-8

    assert abs(
        metrics["independent_brier"].item() - 0.75
    ) < 1e-8

    assert abs(
        metrics["dependency_benefit"].item() - 0.25
    ) < 1e-8

    print("Joint prediction tests passed.")

@torch.no_grad()
def evaluate_model(
    name,
    observations,
    worlds,
    holdout,
    models,
    templates
):

    torch.manual_seed(EVALUATION_SEED)

    results = {}

    for start in range(
        0, len(worlds), BATCH_SIZE
    ):

        end = min(
            start + BATCH_SIZE,
            len(worlds)
        )

        evidence = observations[start:end]

        actual_worlds = worlds[start:end]

        reserved = holdout[start:end]

        # Coordinates of protected evaluation cells
        num_reserved = reserved.sum(dim=1)

        assert (
            num_reserved == num_reserved[0]
        ).all()

        indices = reserved.nonzero()[:, 1].reshape(
            len(evidence),
            int(num_reserved[0].item())
        )

        truth = actual_worlds.flatten(1).gather(
            1, indices
        ).double()

        marginal, joint_11 = predict_distribution(
            name,
            evidence,
            indices,
            models,
            templates
        )

        metrics = calculate_metrics(
            marginal,
            joint_11,
            truth
        )

        for key, values in metrics.items():

            results.setdefault(
                key, []
            ).append(values)

    return {
        key: torch.cat(values)
        for key, values in results.items()
    }

def bootstrap_mean(values):

    values = values.double()

    generator = torch.Generator().manual_seed(
        BOOTSTRAP_SEED
    )

    indices = torch.randint(
        0,
        len(values),
        (2000, len(values)),
        generator=generator
    )

    means = values[indices].mean(dim=1)

    interval = torch.quantile(
        means,
        torch.tensor(
            [0.025, 0.975],
            dtype=torch.float64
        )
    )

    return {
        "mean": values.mean().item(),
        "lower": interval[0].item(),
        "upper": interval[1].item()
    }

def visualize_results(summary, output_dir):

    policies = list(summary.keys())

    metrics = [
        ("occupancy_brier", "Marginal Prediction"),
        ("joint_brier", "Joint Prediction")
    ]

    fig, axes = plt.subplots(
        1, 2,
        figsize=(14, 7),
        constrained_layout=True
    )

    for ax, (metric, title) in zip(
        axes, metrics
    ):

        matrix = torch.tensor([
            [
                summary[policy][model][metric]["mean"]
                for model in INFERENCE_MODELS
            ]
            for policy in policies
        ])

        image = ax.imshow(
            matrix.numpy(),
            cmap="Blues",
            aspect="auto"
        )

        ax.set_xticks(
            range(len(INFERENCE_MODELS)),
            labels=INFERENCE_MODELS,
            rotation=30
        )

        ax.set_yticks(
            range(len(policies)),
            labels=policies
        )

        midpoint = (
            matrix.min() + matrix.max()
        ).item() / 2

        for row in range(len(policies)):

            for col in range(len(INFERENCE_MODELS)):

                value = matrix[row, col].item()

                ax.text(
                    col,
                    row,
                    f"{value:.4f}",
                    ha="center",
                    va="center",
                    color=(
                        "white"
                        if value > midpoint
                        else "black"
                    )
                )

        ax.set_title(title)

        ax.set_xlabel("Inference model")

        ax.set_ylabel("Sensing policy")

        fig.colorbar(image, ax=ax)

    fig.suptitle(
        "Open-Sea-World-Model: "
        "End-to-End Generative Inference"
    )

    fig.savefig(
        output_dir / "end_to_end_comparison.png",
        dpi=200
    )

    fig, ax = plt.subplots(
        figsize=(12, 6),
        constrained_layout=True
    )

    positions = range(len(policies))
    width = 0.18

    for index, model in enumerate(INFERENCE_MODELS):

        values = [
            summary[policy][model][
                "dependency_benefit"
            ]
            for policy in policies
        ]

        means = [
            value["mean"] for value in values
        ]

        lower_errors = [
            max(0, value["mean"] - value["lower"])
            for value in values
        ]

        upper_errors = [
            max(0, value["upper"] - value["mean"])
            for value in values
        ]

        offsets = [
            position + (index - 1.5) * width
            for position in positions
        ]

        ax.bar(
            offsets,
            means,
            width=width,
            yerr=[lower_errors, upper_errors],
            capsize=3,
            label=model
        )

    ax.axhline(
        0,
        color="black",
        linestyle="--"
    )

    ax.set_xticks(
        list(positions),
        labels=policies,
        rotation=25
    )

    ax.set_title(
        "Do Learned World Dependencies "
        "Improve Predictions?"
    )

    ax.set_ylabel("Dependency benefit")

    ax.legend()

    ax.grid(
        axis="y",
        alpha=0.3
    )

    fig.savefig(
        output_dir / "dependency_benefit.png",
        dpi=200
    )

    plt.show()

def main():

    test_metrics()

    models = load_models()

    hypotheses = create_position_hypotheses()

    templates = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    worlds, holdout, observations = (
        load_experiment()
    )

    summary = {}

    all_results = {}

    raw_results = {}

    for policy, evidence in observations.items():

        print(f"\nSENSING POLICY: {policy}")
        print("-" * 40)

        summary[policy] = {}

        all_results[policy] = {}

        raw_results[policy] = {}

        for model in INFERENCE_MODELS:

            results = evaluate_model(
                model,
                evidence,
                worlds,
                holdout,
                models,
                templates
            )

            if model == "Factorized":

                assert torch.allclose(
                    results["dependency_benefit"],
                    torch.zeros_like(
                        results["dependency_benefit"]
                    ),
                    atol=1e-10
                )

            raw_results[policy][model] = results

            summary[policy][model] = {
                key: bootstrap_mean(values)
                for key, values in results.items()
            }

            all_results[policy][model] = {
                key: values.tolist()
                for key, values in results.items()
            }

            print(f"\n{model}")

            for key, metric in (
                summary[policy][model].items()
            ):

                print(
                    f"{key}: "
                    f"{metric['mean']:.6f} "
                    f"[{metric['lower']:.6f}, "
                    f"{metric['upper']:.6f}]"
                )

    # Paired comparison using identical evidence
    comparisons = {}

    print("\nPAIRED AR VS CVAE COMPARISONS")
    print("-" * 40)

    for policy in observations:

        comparisons[policy] = {}

        for metric in [
            "occupancy_brier",
            "joint_brier"
        ]:

            improvement = (
                raw_results[policy]["CVAE"][metric]
                - raw_results[policy][
                    "Autoregressive"
                ][metric]
            )

            result = bootstrap_mean(
                improvement
            )

            comparisons[policy][metric] = result

            print(
                f"{policy} | {metric}: "
                f"{result['mean']:+.6f} "
                f"[{result['lower']:+.6f}, "
                f"{result['upper']:+.6f}]"
            )

    print("\nNATIVE END-TO-END RESULTS")
    print("-" * 40)

    for model in INFERENCE_MODELS:

        print(f"\n{model}")

        for metric, result in (
            summary[model][model].items()
        ):

            print(
                f"{metric}: "
                f"{result['mean']:.6f}"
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

    with open(
        output_dir / "end_to_end_inference.json",
        "w"
    ) as file:

        json.dump({
            "config": {
                "num_samples": NUM_SAMPLES,
                "evaluation_seed": EVALUATION_SEED,
                "bootstrap_seed": BOOTSTRAP_SEED,
                "episodes": len(worlds),
                "source": "active_imagination.json"
            },
            "summary": summary,
            "paired_comparisons": comparisons,
            "records": all_results
        }, file, indent=4)

    print("\nResults saved to:", output_dir)

    visualize_results(
        summary,
        output_dir
    )


if __name__ == "__main__":
    main()