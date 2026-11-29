import json
import torch
import matplotlib.pyplot as plt
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from generative_active_perception import PROJECT_ROOT, load_models, WORLD_SIZE
from train_autoregressive import calculate_world_log_probabilities
from generative_end_to_end import bootstrap_mean
from randomized_environment import create_position_hypotheses
from bayesian_predictor import bayesian_predict_world


BATCH_SIZE = 32
PRIORS = {
    "Incorrect 95%": 0.05,
    "Incorrect 75%": 0.25,
    "Neutral": 0.50,
    "Correct 95%": 0.95
}
MODELS = [
    "Factorized",
    "Autoregressive",
    "Bayesian"
]
POLICIES = [
    "Random",
    "Factorized",
    "Autoregressive",
    "Bayesian"
]

def load_trajectories():

    path = (
        PROJECT_ROOT
        / "results"
        / "generative"
        / "active_imagination.json"
    )

    with open(path) as file:
        experiment = json.load(file)

    episodes = experiment["evaluation_episodes"]

    labels = torch.tensor(
        episodes["labels"],
        dtype=torch.long
    )

    worlds = torch.tensor(
        episodes["worlds"],
        dtype=torch.float32
    )

    readings = torch.tensor(
        episodes["readings"],
        dtype=torch.float32
    )

    holdout = torch.tensor(
        episodes["holdout"],
        dtype=torch.bool
    )

    trajectories = {}

    for policy in POLICIES:

        result = experiment["results"][policy]

        actions = torch.tensor(
            result["actions"],
            dtype=torch.long
        )

        observations = torch.zeros(
            len(labels), 2, WORLD_SIZE, WORLD_SIZE
        )

        rows = torch.arange(len(labels))

        history = [observations.clone()]

        for step in range(actions.shape[1]):

            action = actions[:, step]

            r = action // WORLD_SIZE
            c = action % WORLD_SIZE

            assert not holdout[rows, action].any()

            assert (
                observations[rows, 0, r, c] == 0
            ).all()

            observations[rows, 0, r, c] = 1

            observations[rows, 1, r, c] = (
                readings[rows, action]
            )

            history.append(observations.clone())

        saved = torch.tensor(
            result["observations"],
            dtype=torch.float32
        )

        torch.testing.assert_close(
            observations, saved
        )

        trajectories[policy] = torch.stack(
            history, dim=1
        )

    print("Observation reconstruction tests passed.")
    print("Episodes:", len(labels))

    return labels, worlds, trajectories

@torch.no_grad()
def world_log_probabilities(
    name,
    observations,
    models,
    templates
):

    if name == "Bayesian":

        _, posterior = bayesian_predict_world(
            observations,
            templates
        )

        return posterior.double().clamp_min(
            1e-30
        ).log()

    return calculate_world_log_probabilities(
        models[name],
        observations,
        templates
    )


@torch.no_grad()
def extract_evidence(
    name,
    trajectory,
    models,
    templates
):

    records = []

    for start in range(
        0, len(trajectory), BATCH_SIZE
    ):

        batch = trajectory[
            start:start + BATCH_SIZE
        ]

        initial = world_log_probabilities(
            name,
            batch[:, 0],
            models,
            templates
        )

        history = []

        for step in range(batch.shape[1]):

            current = world_log_probabilities(
                name,
                batch[:, step],
                models,
                templates
            )

            evidence = current - initial

            history.append(evidence)

        records.append(
            torch.stack(history, dim=1)
        )

    evidence = torch.cat(records, dim=0)

    assert torch.isfinite(evidence).all()

    torch.testing.assert_close(
        evidence[:, 0],
        torch.zeros_like(evidence[:, 0])
    )

    return evidence

def create_prior(
    labels,
    triangle_mask,
    correct_confidence
):

    true_triangle = triangle_mask[labels]

    correct_worlds = (
        true_triangle.unsqueeze(1)
        == triangle_mask.unsqueeze(0)
    )

    num_correct = correct_worlds.sum(
        dim=1, keepdim=True
    )

    num_incorrect = (
        ~correct_worlds
    ).sum(dim=1, keepdim=True)

    prior = torch.where(
        correct_worlds,
        correct_confidence / num_correct.double(),
        (1 - correct_confidence)
        / num_incorrect.double()
    )

    torch.testing.assert_close(
        prior.sum(dim=1),
        torch.ones(len(labels), dtype=torch.float64)
    )

    return prior, correct_worlds

def revise_beliefs(evidence, prior):

    log_beliefs = (
        prior.log().unsqueeze(1)
        + evidence
    )

    beliefs = torch.softmax(
        log_beliefs,
        dim=-1
    )

    torch.testing.assert_close(
        beliefs.sum(dim=-1),
        torch.ones_like(beliefs[:, :, 0])
    )

    torch.testing.assert_close(
        beliefs[:, 0],
        prior
    )

    return beliefs


def measure_revision(
    beliefs,
    labels,
    correct_worlds
):

    confidence = (
        beliefs
        * correct_worlds.unsqueeze(1)
    ).sum(dim=-1)

    rows = torch.arange(len(labels))

    true_world_probability = beliefs[
        rows, :, labels
    ]

    joint_nll = -true_world_probability.clamp_min(
        1e-300
    ).log()

    recovered = confidence > (0.5 + 1e-8)

    ever_recovered = recovered.cumsum(
        dim=1
    ) > 0

    num_steps = confidence.shape[1] - 1

    step_indices = torch.arange(
        num_steps + 1
    ).expand_as(confidence)

    latency = torch.where(
        recovered,
        step_indices,
        num_steps + 1
    ).min(dim=1).values

    final = confidence[:, -1]

    accuracy = torch.where(
        torch.isclose(
            final,
            torch.full_like(final, 0.5),
            atol=1e-8,
            rtol=0
        ),
        0.5,
        (final > 0.5).double()
    )

    return {
        "confidence": confidence,
        "joint_nll": joint_nll,
        "ever_recovered": ever_recovered,
        "latency": latency.double(),
        "final_accuracy": accuracy
    }

def test_revision():

    prior = torch.tensor(
        [[0.95, 0.05]],
        dtype=torch.float64
    )

    evidence = torch.tensor(
        [[[0.0, 0.0],
          [0.0, 2.9444389791664403],
          [0.0, 5.8888779583328806]]],
        dtype=torch.float64
    )

    beliefs = revise_beliefs(
        evidence,
        prior
    )

    expected = torch.tensor(
        [0.05, 0.50, 0.95],
        dtype=torch.float64
    )

    torch.testing.assert_close(
        beliefs[0, :, 1],
        expected
    )

    print("Belief revision mathematics passed.")

def summarize(metrics):

    confidence = metrics["confidence"]

    return {
        "initial_confidence": (
            confidence[:, 0].mean().item()
        ),

        "final_confidence": bootstrap_mean(
            confidence[:, -1]
        ),

        "final_accuracy": bootstrap_mean(
            metrics["final_accuracy"]
        ),

        "recovery_rate": bootstrap_mean(
            metrics["ever_recovered"][:, -1].double()
        ),

        "restricted_latency": bootstrap_mean(
            metrics["latency"]
        ),

        "final_joint_nll": bootstrap_mean(
            metrics["joint_nll"][:, -1]
        )
    }

def visualize_results(results, output_dir):

    policy = "Autoregressive"

    fig, axes = plt.subplots(
        2, 2,
        figsize=(13, 9),
        constrained_layout=True
    )

    for ax, prior_name in zip(
        axes.flatten(),
        PRIORS
    ):

        for name in MODELS:

            confidence = results[
                policy
            ][prior_name][name]["confidence"]

            mean = confidence.mean(dim=0)

            ax.plot(
                range(len(mean)),
                mean.numpy(),
                marker="o",
                markersize=4,
                label=name
            )

        ax.axhline(
            0.5,
            color="gray",
            linestyle="--"
        )

        ax.set_title(prior_name)

        ax.set_xlabel("Observation step")

        ax.set_ylabel(
            "Mean correct shape probability"
        )

        ax.set_ylim(0, 1.05)

        ax.grid(alpha=0.3)

        ax.legend()

    fig.suptitle(
        "Generative Belief Revision | "
        "Shared Autoregressive Evidence"
    )

    fig.savefig(
        output_dir / "generative_revision.png",
        dpi=200
    )

    fig, axes = plt.subplots(
        2, len(POLICIES),
        figsize=(19, 9),
        constrained_layout=True
    )

    incorrect_priors = [
        "Incorrect 95%",
        "Incorrect 75%"
    ]

    for row, prior_name in enumerate(
        incorrect_priors
    ):

        for col, policy in enumerate(
            POLICIES
        ):

            ax = axes[row, col]

            for name in MODELS:

                recovery = results[
                    policy
                ][prior_name][name][
                    "ever_recovered"
                ]

                mean = recovery.double().mean(
                    dim=0
                )

                ax.plot(
                    range(len(mean)),
                    mean.numpy(),
                    marker="o",
                    markersize=3,
                    label=name
                )

            ax.set_title(
                f"{policy} | {prior_name}"
            )

            ax.set_xlabel("Observation step")

            ax.set_ylabel("Fraction recovered")

            ax.set_ylim(0, 1.05)

            ax.grid(alpha=0.3)

            ax.legend(fontsize=8)

        fig.suptitle(
            "Recovery From Incorrect Generative Beliefs"
        )

        fig.savefig(
            output_dir / "generative_recovery.png",
            dpi=200
        )

        plt.show()

def main():

    test_revision()

    models = load_models()

    hypotheses = create_position_hypotheses()

    templates = torch.tensor(
        list(hypotheses.values()),
        dtype=torch.float32
    )

    triangle_mask = torch.tensor([
        key[0] == "triangle"
        for key in hypotheses
    ], dtype=torch.bool)

    labels, worlds, trajectories = (
        load_trajectories()
    )

    torch.testing.assert_close(
        templates[labels],
        worlds
    )

    results = {}
    summary = {}
    comparisons = {}

    for policy in POLICIES:

        print(f"\nSENSING POLICY: {policy}")
        print("-" * 40)

        results[policy] = {}
        summary[policy] = {}
        comparisons[policy] = {}

        # Calculate evidence only once per model
        evidence = {}

        for name in MODELS:

            evidence[name] = extract_evidence(
                name,
                trajectories[policy],
                models,
                templates
            )

            print(
                f"Extracted evidence: {name}"
            )

        for prior_name, initial in PRIORS.items():

            prior, correct_worlds = create_prior(
                labels,
                triangle_mask,
                initial
            )

            results[policy][prior_name] = {}
            summary[policy][prior_name] = {}

            print(f"\nPRIOR: {prior_name}")

            for name in MODELS:

                beliefs = revise_beliefs(
                    evidence[name],
                    prior
                )

                metrics = measure_revision(
                    beliefs,
                    labels,
                    correct_worlds
                )

                torch.testing.assert_close(
                    metrics["confidence"][:, 0],
                    torch.full_like(
                        metrics["confidence"][:, 0],
                        initial
                    )
                )

                results[policy][prior_name][name] = (
                    metrics
                )

                stats = summarize(metrics)

                summary[policy][prior_name][name] = (
                    stats
                )

                print(f"\n{name}")

                for metric, value in stats.items():

                    if isinstance(value, dict):

                        print(
                            f"{metric}: "
                            f"{value['mean']:.6f} "
                            f"[{value['lower']:.6f}, "
                            f"{value['upper']:.6f}]"
                        )

                    else:

                        print(
                            f"{metric}: {value:.6f}"
                        )

            if initial < 0.5:

                group = results[policy][prior_name]

                comparisons[policy][prior_name] = {}

                bayesian = group["Bayesian"]

                for name in [
                    "Factorized",
                    "Autoregressive"
                ]:

                    neural = group[name]

                    excess_latency = (
                        neural["latency"]
                        - bayesian["latency"]
                    )

                    recovery_gap = (
                        bayesian["ever_recovered"][
                            :, -1
                        ].double()
                        - neural["ever_recovered"][
                            :, -1
                        ].double()
                    )

                    comparisons[policy][
                        prior_name
                    ][name] = {
                        "excess_latency": (
                            bootstrap_mean(
                                excess_latency
                            )
                        ),
                        "recovery_gap": (
                            bootstrap_mean(
                                recovery_gap
                            )
                        )
                    }

    output_dir = (
        PROJECT_ROOT
        / "results"
        / "generative"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    serializable = {
        policy: {
            prior: {
                name: {
                    key: value.tolist()
                    for key, value in metrics.items()
                }
                for name, metrics in group.items()
            }
            for prior, group in conditions.items()
        }
        for policy, conditions in results.items()
    }

    with open(
        output_dir / "generative_revision.json",
        "w"
    ) as file:

        json.dump({
            "config": {
                "source": "active_imagination.json",
                "models": MODELS,
                "policies": POLICIES,
                "priors": PRIORS,
                "episodes": len(labels),
                "observation_steps": (
                    trajectories[POLICIES[0]].shape[1] - 1
                )
            },
            "summary": summary,
            "paired_comparisons": comparisons,
            "results": serializable
        }, file, indent=4)

    print("\nResults saved to:", output_dir)

    visualize_results(results, output_dir)


if __name__ == "__main__":
    main()