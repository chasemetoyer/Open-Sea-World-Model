import json

import torch
import matplotlib.pyplot as plt
import sys
from pathlib import Path
import regenerative_imagination as r
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))
sys.path.insert(0, str(_ROOT / "experiments"))

from ood_environment import FAMILIES, create_shape, place_shape


SEED = 16500
NUM_SAMPLES = 128
BATCH_SIZE = 16
SENSOR_ERROR = 0.05

STEPS = [0, 4, 8, 12]

WORLD_SIZE = r.WORLD_SIZE
NUM_CELLS = WORLD_SIZE ** 2

NEURAL_MODELS = [
    "Factorized",
    "CVAE",
    "Autoregressive"
]

METHODS = [
    "All empty",
    "Coordinate prior",
    "Factorized",
    "CVAE",
    "Autoregressive",
    "Closed Bayesian",
    "Expanded Bayesian"
]

def build_template_catalogs():

    hypotheses = r.create_position_hypotheses()

    familiar = torch.stack([
        torch.as_tensor(
            world,
            dtype=torch.float32
        )
        for world in hypotheses.values()
    ])

    expanded = list(familiar)

    unfamiliar_shapes = [
        "small_square",
        "small_triangle",
        "ring",
        "l_shape"
    ]

    for name in unfamiliar_shapes:

        shape = create_shape(name)

        for row in range(5):

            for column in range(5):

                world = place_shape(
                    shape,
                    row,
                    column
                )

                expanded.append(world)

    expanded = torch.stack(expanded)

    assert len(familiar) == 50
    assert len(expanded) == 150

    assert torch.unique(
        expanded.flatten(1),
        dim=0
    ).shape[0] == 150

    return familiar, expanded

def bayesian_occupancy(
    observations,
    templates
):

    mask = observations[:, 0].flatten(1).bool()
    values = observations[:, 1].flatten(1)

    worlds = templates.flatten(1)

    matches = (
        worlds.unsqueeze(0)
        == values.unsqueeze(1)
    )

    likelihood = torch.where(
        matches,
        1 - SENSOR_ERROR,
        SENSOR_ERROR
    ).double()

    log_likelihood = (
        likelihood.log()
        * mask.unsqueeze(1)
    ).sum(dim=-1)

    posterior = torch.softmax(
        log_likelihood,
        dim=1
    )

    occupancy = (
        posterior @ worlds.double()
    )

    return occupancy.reshape(
        -1,
        WORLD_SIZE,
        WORLD_SIZE
    )

@torch.no_grad()
def neural_occupancy(
    model,
    observations
):

    model.eval()

    predictions = []

    for start in range(
        0,
        len(observations),
        BATCH_SIZE
    ):

        batch = observations[
            start:start + BATCH_SIZE
        ]

        imagined = model.imagine(
            batch,
            num_samples=NUM_SAMPLES
        )

        assert imagined.shape == (
            len(batch),
            NUM_SAMPLES,
            WORLD_SIZE,
            WORLD_SIZE
        )

        assert torch.isfinite(imagined).all()

        assert (
            (imagined >= 0)
            & (imagined <= 1)
        ).all()

        occupancy = imagined.double().mean(
            dim=1
        )

        predictions.append(
            occupancy.cpu()
        )

    return torch.cat(
        predictions,
        dim=0
    )

def evaluate_prediction(
    prediction,
    truth,
    holdout
):

    prediction = prediction.flatten(1).double()
    truth = truth.flatten(1).double()

    error = (
        prediction - truth
    ).pow(2)

    brier = (
        (error * holdout).sum(dim=1)
        / holdout.sum(dim=1)
    )

    occupied = holdout & (truth == 1)
    empty = holdout & (truth == 0)

    occupied_brier = (
        error[occupied].mean().item()
    )

    empty_brier = (
        error[empty].mean().item()
    )

    return {
        "episode_brier": brier,
        "occupied_brier": occupied_brier,
        "empty_brier": empty_brier,
        "balanced_brier": (
            occupied_brier + empty_brier
        ) / 2
    }
@torch.no_grad()
def run_experiment(
    models,
    benchmark,
    familiar,
    expanded
):

    results = {}
    final_predictions = {}

    coordinate_prior = (
        familiar.double().mean(dim=0)
    )

    for family in FAMILIES:

        print(f"\nENVIRONMENT: {family}")
        print("-" * 40)

        truth = benchmark["environments"][family]

        trajectory = benchmark["trajectories"][family]

        holdout = benchmark["holdout"]

        results[family] = {}

        final_predictions[family] = {}

        for method in METHODS:

            print(f"\nEvaluating: {method}")

            records = []

            for step in STEPS:

                torch.manual_seed(SEED + step)

                observations = trajectory[:, step]

                if method == "All empty":

                    prediction = torch.zeros_like(
                        truth
                    ).double()

                elif method == "Coordinate prior":

                    prediction = coordinate_prior.expand(
                        len(truth), -1, -1
                    )

                elif method == "Closed Bayesian":

                    prediction = bayesian_occupancy(
                        observations,
                        familiar
                    )

                elif method == "Expanded Bayesian":

                    prediction = bayesian_occupancy(
                        observations,
                        expanded
                    )

                else:

                    prediction = neural_occupancy(
                        models[method],
                        observations
                    )

                metrics = evaluate_prediction(
                    prediction,
                    truth,
                    holdout
                )

                records.append(metrics)

                if step == STEPS[-1]:

                    final_predictions[family][method] = (
                        prediction
                    )

                print(
                    f"Step {step:02d} | "
                    f"Brier: "
                    f"{metrics['episode_brier'].mean():.6f}"
                    f" | Balanced: "
                    f"{metrics['balanced_brier']:.6f}"
                )

            results[family][method] = records

    return results, final_predictions

def test_inference(familiar, expanded):

    observations = torch.zeros(
        1,
        2,
        WORLD_SIZE,
        WORLD_SIZE
    )

    prediction = bayesian_occupancy(
        observations,
        familiar
    )

    expected = familiar.double().mean(dim=0)

    torch.testing.assert_close(
        prediction[0],
        expected
    )

    prediction = bayesian_occupancy(
        observations,
        expanded
    )

    torch.testing.assert_close(
        prediction[0],
        expanded.double().mean(dim=0)
    )

    # Two completely different possible worlds

    templates = torch.stack([
        torch.zeros(WORLD_SIZE, WORLD_SIZE),
        torch.ones(WORLD_SIZE, WORLD_SIZE)
    ])

    observations[0, 0, 0, 0] = 1
    observations[0, 1, 0, 0] = 1

    prediction = bayesian_occupancy(
        observations,
        templates
    )

    expected = torch.full(
        (1, WORLD_SIZE, WORLD_SIZE),
        0.95,
        dtype=torch.float64
    )

    torch.testing.assert_close(
        prediction,
        expected
    )

    print("Template catalog tests passed.")
    print("Bayesian inference tests passed.")

def summarize_results(results):

    summary = {}

    for family in FAMILIES:

        print(f"\nFINAL RESULTS: {family}")
        print("=" * 45)

        summary[family] = {}

        for method in METHODS:

            records = results[family][method]

            initial = records[0]

            final = records[-1]

            benefit = (
                initial["episode_brier"]
                - final["episode_brier"]
            )

            closed_improvement = (
                results[family]["Closed Bayesian"][-1][
                    "episode_brier"
                ]
                - final["episode_brier"]
            )

            stats = {
                "initial_brier": (
                    initial["episode_brier"].mean().item()
                ),
                "final_brier": r.bootstrap_mean(
                    final["episode_brier"]
                ),
                "occupied_brier": (
                    final["occupied_brier"]
                ),
                "empty_brier": (
                    final["empty_brier"]
                ),
                "balanced_brier": (
                    final["balanced_brier"]
                ),
                "evidence_benefit": (
                    r.bootstrap_mean(benefit)
                ),
                "improvement_vs_closed_bayesian": (
                    r.bootstrap_mean(closed_improvement)
                ),
                "brier_trajectory": [
                    record["episode_brier"].mean().item()
                    for record in records
                ],
                "episode_brier_trajectory": [
                    record["episode_brier"].tolist()
                    for record in records
                ]
            }

            summary[family][method] = stats

            print(f"\n{method}")

            print(
                "Final Brier:",
                stats["final_brier"]
            )

            print(
                "Occupied Brier:",
                stats["occupied_brier"]
            )

            print(
                "Empty Brier:",
                stats["empty_brier"]
            )

            print(
                "Balanced Brier:",
                stats["balanced_brier"]
            )

            print(
                "Evidence benefit:",
                stats["evidence_benefit"]
            )

            print(
                "Improvement vs closed Bayesian:",
                stats["improvement_vs_closed_bayesian"]
            )

    return summary

def visualize_performance(
    results,
    output_dir
):

    fig, axes = plt.subplots(
        1, 3,
        figsize=(19, 6),
        constrained_layout=True
    )

    for ax, family in zip(axes, FAMILIES):

        for method in METHODS:

            records = results[family][method]

            values = [
                record["episode_brier"].mean().item()
                for record in records
            ]

            ax.plot(
                STEPS,
                values,
                marker="o",
                label=method
            )

        ax.set_title(family)
        ax.set_xlabel("Observation step")
        ax.set_ylabel("Unseen occupancy Brier")
        ax.set_xticks(STEPS)
        ax.set_ylim(bottom=0)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)

    fig.suptitle(
        "Open-Sea-World-Model: OOD Generalization"
    )

    fig.savefig(
        output_dir / "ood_prediction_performance.png",
        dpi=200
    )

def visualize_predictions(
    benchmark,
    predictions,
    output_dir
):

    examples = [
        ("Familiar", 0),
        ("Scaled", 0),
        ("Novel", 0),
        ("Novel", 1)
    ]

    display_models = [
        "Factorized",
        "CVAE",
        "Autoregressive",
        "Closed Bayesian",
        "Expanded Bayesian"
    ]

    fig, axes = plt.subplots(
        len(examples),
        len(display_models) + 2,
        figsize=(19, 11),
        constrained_layout=True
    )

    cmap = plt.get_cmap("Blues").copy()
    cmap.set_bad("lightgray")

    for row, (family, example) in enumerate(examples):

        truth = benchmark["environments"][
            family
        ][example]

        observation = benchmark["trajectories"][
            family
        ][example, -1]

        mask = observation[0].bool()

        values = observation[1].double()

        visible = values.clone()
        visible[~mask] = float("nan")

        axes[row, 0].imshow(
            truth,
            cmap=cmap,
            vmin=0,
            vmax=1
        )

        axes[row, 0].set_title(
            f"{family}\nGround truth"
        )

        axes[row, 1].imshow(
            visible,
            cmap=cmap,
            vmin=0,
            vmax=1
        )

        axes[row, 1].set_title(
            "Observed evidence"
        )

        for column, method in enumerate(
            display_models,
            start=2
        ):

            prediction = predictions[
                family
            ][method][example].clone()

            prediction[mask] = float("nan")

            axes[row, column].imshow(
                prediction,
                cmap=cmap,
                vmin=0,
                vmax=1
            )

            axes[row, column].set_title(
                method,
                fontsize=10
            )

        for ax in axes[row]:

            ax.set_xticks([])
            ax.set_yticks([])

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Imagining Unfamiliar Reality"
    )

    fig.savefig(
        output_dir / "ood_imagination.png",
        dpi=200
    )

def visualize_evidence_benefit(
    summary,
    output_dir
):

    fig, axes = plt.subplots(
        1, 3,
        figsize=(16, 6),
        constrained_layout=True
    )

    for ax, family in zip(axes, FAMILIES):

        means = []
        lower = []
        upper = []

        for method in METHODS:

            stats = summary[
                family
            ][method]["evidence_benefit"]

            means.append(stats["mean"])

            lower.append(
                stats["mean"] - stats["lower"]
            )

            upper.append(
                stats["upper"] - stats["mean"]
            )

        ax.bar(
            METHODS,
            means,
            yerr=[lower, upper],
            capsize=4
        )

        ax.axhline(
            0,
            linestyle="--",
            color="gray"
        )

        ax.set_title(family)
        ax.set_ylabel("Evidence benefit")
        ax.tick_params(axis="x", rotation=45)
        ax.grid(axis="y", alpha=0.3)

    fig.suptitle(
        "Does Sensory Evidence Improve OOD Imagination?"
    )

    fig.savefig(
        output_dir / "ood_evidence_benefit.png",
        dpi=200
    )

def main():

    path = (
        r.PROJECT_ROOT
        / "data"
        / "ood_benchmark.pt"
    )

    benchmark = torch.load(
        path,
        map_location="cpu",
        weights_only=True
    )

    assert (
        benchmark["config"]["sensor_error"]
        == SENSOR_ERROR
    )

    familiar, expanded = (
        build_template_catalogs()
    )

    test_inference(
        familiar,
        expanded
    )

    models = r.load_models()

    print("\nOOD GENERATIVE INFERENCE")
    print("-------------------------")

    print("Environment families:", len(FAMILIES))

    print(
        "Episodes per family:",
        benchmark["config"]["episodes"]
    )

    print("Familiar templates:", len(familiar))
    print("Expanded templates:", len(expanded))
    print("Generative samples:", NUM_SAMPLES)
    print("Evaluation steps:", STEPS)

    results, predictions = run_experiment(
        models,
        benchmark,
        familiar,
        expanded
    )

    summary = summarize_results(results)

    output_dir = (
        r.PROJECT_ROOT
        / "results"
        / "generative"
        / "ood"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_dir / "ood_inference.json",
        "w"
    ) as file:

        json.dump({
            "config": {
                "seed": SEED,
                "samples": NUM_SAMPLES,
                "steps": STEPS,
                "families": FAMILIES,
                "sensor_error": SENSOR_ERROR,
                "episodes_per_family": (
                    benchmark["config"]["episodes"]
                )
            },
            "summary": summary
        }, file, indent=4)

    visualize_performance(
        results,
        output_dir
    )

    visualize_predictions(
        benchmark,
        predictions,
        output_dir
    )

    visualize_evidence_benefit(
        summary,
        output_dir
    )

    print("\nResults saved to:", output_dir)

    plt.show()


if __name__ == "__main__":
    main()