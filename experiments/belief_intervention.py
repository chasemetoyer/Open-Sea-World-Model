import math
from pathlib import Path

import torch
import matplotlib.pyplot as plt

from recurrent_belief_model import RecurrentBeliefModel

from randomized_environment import (
    WORLD_SIZE,
    create_position_hypotheses
)

from train_recurrent import exact_transition


def load_recurrent_model():

    project_root = Path(__file__).resolve().parent.parent

    checkpoint_path = (
        project_root
        / "checkpoints"
        / "recurrent_belief_model.pt"
    )

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True
    )

    model = RecurrentBeliefModel(
        num_hypotheses=checkpoint["num_hypotheses"]
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.eval()

    # Freeze every trainable parameter
    for parameter in model.parameters():

        parameter.requires_grad_(False)

    return model, checkpoint["hypothesis_names"]
def create_sensory_inputs():

    num_cells = WORLD_SIZE ** 2

    actions = torch.arange(
        num_cells
    ).repeat_interleave(2)

    readings = torch.tensor(
        [0.0, 1.0]
    ).repeat(num_cells)

    return actions, readings

def create_intervention_priors(
    square_mask,
    confidence,
    num_inputs
):

    num_squares = square_mask.sum().item()

    num_triangles = (
        (~square_mask).sum().item()
    )

    square_prior = torch.where(
        square_mask,
        confidence / num_squares,
        (1 - confidence) / num_triangles
    )

    triangle_prior = torch.where(
        square_mask,
        (1 - confidence) / num_squares,
        confidence / num_triangles
    )

    square_prior = square_prior.unsqueeze(0).repeat(
        num_inputs, 1
    )

    triangle_prior = triangle_prior.unsqueeze(0).repeat(
        num_inputs, 1
    )

    return square_prior, triangle_prior

def extract_evidence(
    transition,
    prior,
    actions,
    readings
):

    log_prior = prior.log()

    with torch.no_grad():

        updated_log_beliefs = transition(
            log_prior,
            actions,
            readings
        )

    # Remove the previous belief
    delta = updated_log_beliefs - log_prior

    # Remove the common normalization offset
    centered_delta = (
        delta
        - delta.mean(dim=1, keepdim=True)
    )

    return centered_delta

def calculate_asymmetry(
    square_delta,
    triangle_delta,
    worlds,
    hypothesis_names,
    actions,
    readings,
    same_position=True
):

    square_indices = [
        i for i, name in enumerate(hypothesis_names)
        if name[0] == "square"
    ]

    triangle_indices = [
        i for i, name in enumerate(hypothesis_names)
        if name[0] == "triangle"
    ]

    worlds_flat = worlds.flatten(1)

    # Predicted readings for every hypothesis
    square_readings = (
        worlds_flat[square_indices][:, actions].T
    )

    triangle_readings = (
        worlds_flat[triangle_indices][:, actions].T
    )

    # Compare all square-triangle pairs
    disagreement = (
        square_readings.unsqueeze(2)
        != triangle_readings.unsqueeze(1)
    )

    if same_position:

        position_mask = torch.tensor([
            [
                hypothesis_names[i][1:]
                == hypothesis_names[j][1:]
                for j in triangle_indices
            ]
            for i in square_indices
        ])

        disagreement = (
            disagreement
            & position_mask.unsqueeze(0)
        )

    # Does the actual reading support the square?
    supports_square = (
        square_readings.unsqueeze(2)
        == readings[:, None, None]
    )

    # Relative evidence under square-favoring prior
    square_contrast = (
        square_delta[:, square_indices].unsqueeze(2)
        - square_delta[:, triangle_indices].unsqueeze(1)
    )

    # Relative evidence under triangle-favoring prior
    triangle_contrast = (
        triangle_delta[:, square_indices].unsqueeze(2)
        - triangle_delta[:, triangle_indices].unsqueeze(1)
    )

    # Express evidence in favor of the supported world
    confirming = torch.where(
        supports_square,
        square_contrast,
        -triangle_contrast
    )

    contradicting = torch.where(
        supports_square,
        triangle_contrast,
        -square_contrast
    )

    # Keep only genuinely distinguishing observations
    confirming = confirming[disagreement]

    contradicting = contradicting[disagreement]

    gap = confirming - contradicting

    reading_grid = readings[:, None, None].expand_as(
        disagreement
    )

    return {
        "confirming": confirming,
        "contradicting": contradicting,
        "gap": gap,
        "readings": reading_grid[disagreement]
    }

def run_condition(
    model,
    worlds,
    hypothesis_names,
    square_mask,
    actions,
    readings,
    confidence
):

    square_prior, triangle_prior = (
        create_intervention_priors(
            square_mask,
            confidence,
            len(actions)
        )
    )

    def bayesian_transition(log_prior, actions, readings):

        return exact_transition(
            log_prior,
            actions,
            readings,
            worlds
        )

    results = {}

    for name, transition in [
        ("Recurrent", model),
        ("Bayesian", bayesian_transition)
    ]:

        square_delta = extract_evidence(
            transition,
            square_prior,
            actions,
            readings
        )

        triangle_delta = extract_evidence(
            transition,
            triangle_prior,
            actions,
            readings
        )

        # Prior-dependence across complete evidence vectors
        rms_difference = torch.sqrt(
            (
                (square_delta - triangle_delta) ** 2
            ).mean()
        ).item()

        results[name] = {
            "same_position": calculate_asymmetry(
                square_delta,
                triangle_delta,
                worlds,
                hypothesis_names,
                actions,
                readings,
                same_position=True
            ),

            "all_pairs": calculate_asymmetry(
                square_delta,
                triangle_delta,
                worlds,
                hypothesis_names,
                actions,
                readings,
                same_position=False
            ),

            "rms": rms_difference
        }

        if name == "Bayesian":

            # Negative control:
            # weak evidence without prior dependence
            weak_square = square_delta * 0.5

            weak_triangle = triangle_delta * 0.5

            results["Weak Bayesian"] = {

                "same_position": calculate_asymmetry(
                    weak_square,
                    weak_triangle,
                    worlds,
                    hypothesis_names,
                    actions,
                    readings,
                    same_position=True
                ),

                "all_pairs": calculate_asymmetry(
                    weak_square,
                    weak_triangle,
                    worlds,
                    hypothesis_names,
                    actions,
                    readings,
                    same_position=False
                ),

                "rms": rms_difference * 0.5
            }

    return results

def print_results(results, confidence):

    print(f"\nPRIOR CONFIDENCE: {confidence:.0%}")
    print("=" * 45)

    for name, system in results.items():

        print(f"\n{name}")

        print(
            f"Prior-dependence RMS: "
            f"{system['rms']:.6f}"
        )

        for pair_type in ["same_position", "all_pairs"]:

            metrics = system[pair_type]

            confirming = metrics["confirming"]

            contradicting = metrics["contradicting"]

            gap = metrics["gap"]

            print(f"\n{pair_type.upper()}")

            print("Comparisons:", len(gap))

            print(
                f"Mean confirming evidence: "
                f"{confirming.mean().item():.4f}"
            )

            print(
                f"Mean contradicting evidence: "
                f"{contradicting.mean().item():.4f}"
            )

            print(
                f"Confirmation asymmetry: "
                f"{gap.mean().item():+.4f}"
            )

            print(
                f"Mean absolute asymmetry: "
                f"{gap.abs().mean().item():.4f}"
            )

            positive = (
                (gap > 1e-5).float().mean().item()
            )

            print(
                f"Positive asymmetry fraction: "
                f"{positive:.2%}"
            )

            # Separate occupied and empty readings
            for reading in [0, 1]:

                selected = (
                    metrics["readings"] == reading
                )

                if selected.any():

                    mean_gap = gap[selected].mean().item()

                    print(
                        f"Reading {reading} asymmetry: "
                        f"{mean_gap:+.4f}"
                    )

def visualize_results(all_results):

    fig, axes = plt.subplots(
        2, 3,
        figsize=(16, 10),
        constrained_layout=True
    )

    for row, confidence in enumerate([0.75, 0.95]):

        results = all_results[confidence]

        neural = results["Recurrent"]["same_position"]

        confirming = neural["confirming"]

        contradicting = neural["contradicting"]

        gap = neural["gap"]

        # Panel 1: Individual evidence comparisons
        ax = axes[row, 0]

        ax.scatter(
            contradicting.numpy(),
            confirming.numpy(),
            alpha=0.3,
            s=15
        )

        lower = min(
            confirming.min().item(),
            contradicting.min().item(),
            0
        )

        upper = max(
            confirming.max().item(),
            contradicting.max().item(),
            math.log(19)
        )

        ax.plot(
            [lower, upper],
            [lower, upper],
            linestyle="--",
            color="gray",
            label="Equal evidence weight"
        )

        ax.set_xlim(lower - 0.1, upper + 0.1)
        ax.set_ylim(lower - 0.1, upper + 0.1)

        ax.set_aspect("equal", adjustable="box")

        ax.set_xlabel("Contradicting evidence")
        ax.set_ylabel("Confirming evidence")

        ax.set_title(
            f"Evidence Weighting | {confidence:.0%} Prior"
        )

        ax.legend()
        ax.grid(alpha=0.2)

        # Panel 2: Distribution of confirmation asymmetry
        ax = axes[row, 1]

        ax.hist(
            gap.numpy(),
            bins=35,
            alpha=0.8
        )

        ax.axvline(
            0,
            color="gray",
            linestyle="--",
            label="No asymmetry"
        )

        ax.axvline(
            gap.mean().item(),
            color="red",
            label="Mean asymmetry"
        )

        ax.set_xlabel("Confirming - Contradicting")
        ax.set_ylabel("Count")

        ax.set_title("Confirmation Asymmetry Distribution")

        ax.legend()

        # Panel 3: Compare against mathematical controls
        ax = axes[row, 2]

        names = [
            "Bayesian",
            "Weak Bayesian",
            "Recurrent"
        ]

        confirming_means = []
        contradicting_means = []

        for name in names:

            metrics = results[name]["same_position"]

            confirming_means.append(
                metrics["confirming"].mean().item()
            )

            contradicting_means.append(
                metrics["contradicting"].mean().item()
            )

        x = torch.arange(len(names)).numpy()

        ax.bar(
            x - 0.18,
            confirming_means,
            width=0.36,
            label="Confirming"
        )

        ax.bar(
            x + 0.18,
            contradicting_means,
            width=0.36,
            label="Contradicting"
        )

        ax.set_xticks(x)
        ax.set_xticklabels(names, rotation=15)

        ax.axhline(
            0,
            color="gray",
            linewidth=1
        )

        ax.set_ylabel("Evidence strength (nats)")
        ax.set_title("Experimental Controls")
        ax.legend()
        ax.grid(axis="y", alpha=0.2)

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Causal Belief Intervention"
    )

    plt.show()

def main():

    model, hypothesis_names = load_recurrent_model()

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

    actions, readings = create_sensory_inputs()

    assert len(actions) == 162

    print("CAUSAL BELIEF INTERVENTION")
    print("--------------------------")

    print("Hypotheses:", len(worlds))

    print("Unique sensory inputs:", len(actions))

    print("Expected Bayesian strength:", math.log(19))

    print(
        "Frozen parameters:",
        sum(p.numel() for p in model.parameters())
    )

    all_results = {}

    for confidence in [0.75, 0.95]:

        results = run_condition(
            model,
            worlds,
            hypothesis_names,
            square_mask,
            actions,
            readings,
            confidence
        )

        # Verify the mathematical controls
        for pair_type in ["same_position", "all_pairs"]:

            for name, strength in [
                ("Bayesian", math.log(19)),
                ("Weak Bayesian", 0.5 * math.log(19))
            ]:

                metrics = results[name][pair_type]

                expected = torch.full_like(
                    metrics["confirming"],
                    strength
                )

                torch.testing.assert_close(
                    metrics["confirming"],
                    expected,
                    atol=1e-5,
                    rtol=1e-5
                )

                torch.testing.assert_close(
                    metrics["contradicting"],
                    expected,
                    atol=1e-5,
                    rtol=1e-5
                )

                assert (
                    metrics["gap"].abs().max().item()
                    < 1e-5
                )

        print("\nMathematical control tests passed.")

        print_results(results, confidence)

        all_results[confidence] = results

    visualize_results(all_results)


if __name__ == "__main__":
    main()