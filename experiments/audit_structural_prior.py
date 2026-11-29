import json
import math
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))
sys.path.insert(0, str(_ROOT / "experiments"))

import torch
import matplotlib.pyplot as plt

import regenerative_imagination as r

from ood_environment import FAMILIES
from ood_regenerative import evaluate_population
from ood_inference import build_template_catalogs
from audit_ood_prior import test_probability_audit
from structural_prior import (
    structural_log_prior,
    mixture_log_prior
)

MIXTURE_WEIGHTS = [
    0.0,
    0.1,
    0.5,
    1.0
]


SEED = 19500

WORLD_SIZE = r.WORLD_SIZE
NUM_CELLS = WORLD_SIZE ** 2
NUM_PARTICLES = r.NUM_PARTICLES

SENSOR_ERROR = 0.05

METHODS = {
    "Original": (1.0, False),
    "Tempered": (0.02, False),
    "Mutation": (1.0, True),
    "Flexible": (0.02, True)
}

def build_mutation_masks():

    masks = []

    for height in range(1, 6):
        for width in range(1, 6):

            for row in range(
                WORLD_SIZE - height + 1
            ):

                for col in range(
                    WORLD_SIZE - width + 1
                ):

                    mask = torch.zeros(
                        WORLD_SIZE,
                        WORLD_SIZE,
                        dtype=torch.bool
                    )

                    mask[
                        row:row + height,
                        col:col + width
                    ] = True

                    masks.append(mask.flatten())

    return torch.stack(masks)


MUTATION_MASKS = build_mutation_masks()

def mutate_worlds(particles, masks):

    mutated = torch.logical_xor(
        particles.bool(),
        masks.bool()
    )

    return mutated.to(particles.dtype)


def world_log_likelihood(
    observations,
    particles
):

    mask = observations[:, 0].flatten(1).bool()
    values = observations[:, 1].flatten(1)

    matches = (
        particles
        == values.unsqueeze(1)
    )

    log_likelihood = torch.where(
        matches,
        math.log(1 - SENSOR_ERROR),
        math.log(SENSOR_ERROR)
    ).double()

    return (
        log_likelihood
        * mask.unsqueeze(1)
    ).sum(dim=-1)


@torch.no_grad()
def world_log_prior(
    model,
    observations,
    particles
):

    empty = torch.zeros_like(observations)

    return r.log_world_probability(
        model,
        empty,
        particles
    ).double()


@torch.no_grad()
def log_target(
    model,
    observations,
    particles,
    beta
):

    prior = world_log_prior(
        model,
        observations,
        particles
    )

    likelihood = world_log_likelihood(
        observations,
        particles
    )

    return beta * prior + likelihood

@torch.no_grad()
def flexible_move(
    model,
    observations,
    particles,
    neural_proposals,
    mutation_masks,
    use_mutation,
    uniforms,
    beta,
    allow_mutation
):

    if not allow_mutation:
        use_mutation = torch.zeros_like(
            use_mutation
        )

    mutated = mutate_worlds(
        particles,
        mutation_masks
    )

    candidates = torch.where(
        use_mutation.unsqueeze(-1),
        mutated,
        neural_proposals
    )

    current_prior = world_log_prior(
        model, observations, particles
    )

    candidate_prior = world_log_prior(
        model, observations, candidates
    )

    current_likelihood = world_log_likelihood(
        observations, particles
    )

    candidate_likelihood = world_log_likelihood(
        observations, candidates
    )

    current_target = (
        beta * current_prior
        + current_likelihood
    )

    candidate_target = (
        beta * candidate_prior
        + candidate_likelihood
    )

    current_log_q = r.log_world_probability(
        model,
        observations,
        particles
    ).double()

    candidate_log_q = r.log_world_probability(
        model,
        observations,
        candidates
    ).double()

    proposal_correction = torch.where(
        use_mutation,
        torch.zeros_like(current_log_q),
        current_log_q - candidate_log_q
    )

    log_ratio = (
        candidate_target
        - current_target
        + proposal_correction
    )

    log_acceptance = log_ratio.clamp(max=0.0)

    accepted = (
        uniforms.log() < log_acceptance
    )

    updated = torch.where(
        accepted.unsqueeze(-1),
        candidates,
        particles
    )

    diagnostics = {
        "prior_delta": candidate_prior - current_prior,

        "weighted_prior_delta": beta * (
            candidate_prior - current_prior
        ),

        "evidence_delta": (
            candidate_likelihood - current_likelihood
        ),

        "proposal_correction": proposal_correction,

        "log_acceptance": log_acceptance,

        "log_ratio": log_ratio
    }

    current_spatial = structural_log_prior(
        particles
    )

    candidate_spatial = structural_log_prior(
        candidates
    )

    diagnostics["structural_delta"] = (
        candidate_spatial - current_spatial
    )

    for weight in MIXTURE_WEIGHTS:

        current_mixed = mixture_log_prior(
            current_prior,
            current_spatial,
            weight
        )

        candidate_mixed = mixture_log_prior(
            candidate_prior,
            candidate_spatial,
            weight
        )

        mixed_prior_delta = (
            candidate_mixed - current_mixed
        )

        counterfactual_ratio = (
            mixed_prior_delta
            + diagnostics["evidence_delta"]
            + proposal_correction
        )

        counterfactual_log_alpha = torch.minimum(
            counterfactual_ratio,
            torch.zeros_like(counterfactual_ratio)
        )

        diagnostics[
            f"mixture_prior_delta_{weight}"
        ] = mixed_prior_delta

        diagnostics[
            f"mixture_log_alpha_{weight}"
        ] = counterfactual_log_alpha

    return updated, accepted, candidates, diagnostics

def initialize_weights(log_prior, beta):

    log_weights = (
        (beta - 1.0) * log_prior
    )

    return torch.log_softmax(
        log_weights,
        dim=1
    )

@torch.no_grad()
def run_family(
    model,
    trajectory,
    worlds,
    holdout,
    family
):

    torch.manual_seed(SEED)

    results = {}

    for start in range(
        0, len(worlds), r.BATCH_SIZE
    ):

        end = min(
            start + r.BATCH_SIZE,
            len(worlds)
        )

        history = trajectory[start:end]
        truth = worlds[start:end]
        reserved = holdout[start:end].flatten(1).bool()

        size = len(truth)

        initial, initial_log_q = r.draw_proposals(
            model,
            history[:, 0],
            NUM_PARTICLES
        )

        initial = initial.reshape(
            size, NUM_PARTICLES, NUM_CELLS
        )

        assert not history[:, 0, 0].bool().any()

        initial_prior = world_log_prior(
            model,
            history[:, 0],
            initial
        )

        populations = {
            name: initial.clone()
            for name in METHODS
        }

        weights = {
            name: initialize_weights(
                initial_prior, beta
            )
            for name, (beta, _) in METHODS.items()
        }

        uniform_weights = initialize_weights(
            initial_prior, 1.0
        )

        truth_flat = truth.flatten(1)

        initial_coverage = (
            initial == truth_flat.unsqueeze(1)
        ).all(dim=-1).any(dim=1)

        ever_proposed = {
            name: initial_coverage.clone()
            for name in METHODS
        }

        ever_proposed["Fresh"] = (
            initial_coverage.clone()
        )

        lifecycle = {}

        for name in METHODS:

            lifecycle[name] = {
                "ever_accepted_exact": torch.zeros(
                    size, dtype=torch.bool
                ),

                "ever_rejected_exact": torch.zeros(
                    size, dtype=torch.bool
                ),

                "ever_retained": initial_coverage.clone(),

                "lost_to_resampling": torch.zeros(
                    size, dtype=torch.bool
                ),

                "lost_to_move": torch.zeros(
                    size, dtype=torch.bool
                )
            }

        batch_results = {}

        for step in range(history.shape[1]):

            observations = history[:, step]

            neural_proposals = initial

            acceptances = {
                name: torch.zeros(size)
                for name in METHODS
            }

            if step > 0:

                neural_proposals, _ = (
                    r.draw_proposals(
                        model,
                        observations,
                        NUM_PARTICLES
                    )
                )

                neural_proposals = (
                    neural_proposals.reshape_as(initial)
                )

                # Shared spatial mutation masks

                mask_indices = torch.randint(
                    len(MUTATION_MASKS),
                    (size, NUM_PARTICLES)
                )

                mutation_masks = MUTATION_MASKS[
                    mask_indices
                ]

                # Select mutation for half the proposals

                use_mutation = (
                    torch.rand(size, NUM_PARTICLES)
                    < 0.5
                )

                uniforms = torch.rand(
                    size, NUM_PARTICLES
                ).double()

                for name, configuration in METHODS.items():

                    beta, allow_mutation = configuration

                    before_resampling = (
                        populations[name]
                        == truth_flat.unsqueeze(1)
                    ).all(dim=-1).any(dim=1)

                    # Sequential evidence update

                    weights[name] = r.update_weights(
                        weights[name],
                        populations[name],
                        history[:, step - 1],
                        observations
                    )

                    # Resample when required

                    (
                        populations[name],
                        weights[name],
                        _
                    ) = r.resample_particles(
                        populations[name],
                        weights[name]
                    )

                    after_resampling = (
                        populations[name]
                        == truth_flat.unsqueeze(1)
                    ).all(dim=-1).any(dim=1)

                    lifecycle[name]["lost_to_resampling"] |= (
                        before_resampling
                        & ~after_resampling
                    )

                    # Regenerate hypotheses

                    (
                        populations[name],
                        accepted,
                        candidates,
                        diagnostics
                    ) = flexible_move(
                        model,
                        observations,
                        populations[name],
                        neural_proposals,
                        mutation_masks,
                        use_mutation,
                        uniforms,
                        beta,
                        allow_mutation
                    )

                    exact_candidates = (
                        candidates
                        == truth_flat.unsqueeze(1)
                    ).all(dim=-1)

                    accepted_exact = (
                        exact_candidates & accepted
                    )

                    rejected_exact = (
                        exact_candidates & ~accepted
                    )

                    lifecycle[name]["ever_accepted_exact"] |= (
                        accepted_exact.any(dim=1)
                    )

                    lifecycle[name]["ever_rejected_exact"] |= (
                        rejected_exact.any(dim=1)
                    )

                    after_move = (
                        populations[name]
                        == truth_flat.unsqueeze(1)
                    ).all(dim=-1).any(dim=1)

                    lifecycle[name]["ever_retained"] |= after_move

                    lifecycle[name]["lost_to_move"] |= (
                        after_resampling & ~after_move
                    )

                    if family.lower() in ["scaled", "novel"]:

                        exact_events = torch.nonzero(
                            exact_candidates,
                            as_tuple=False
                        )

                        for episode, particle in exact_events.tolist():

                            print("\nEXACT UNFAMILIAR HYPOTHESIS")
                            print("-" * 35)

                            print("Family:", family)
                            print("Method:", name)

                            print(
                                "Episode:",
                                start + episode + 1
                            )

                            print(
                                "Observation step:",
                                step
                            )

                            print(
                                "Accepted:",
                                accepted[episode, particle].item()
                            )

                            print(
                                "Mutation proposal:",
                                allow_mutation
                                and use_mutation[
                                    episode, particle
                                ].item()
                            )

                            for metric, values in diagnostics.items():

                                print(
                                    f"{metric}: "
                                    f"{values[episode, particle].item():+.6f}"
                                )

                            print(
                                "Acceptance probability:",
                                diagnostics["log_acceptance"][
                                    episode, particle
                                ].exp().item()
                            )

                            print("\nCOUNTERFACTUAL ACCEPTANCE")
                            print("-------------------------")

                            for weight in MIXTURE_WEIGHTS:

                                log_alpha = diagnostics[
                                    f"mixture_log_alpha_{weight}"
                                ][episode, particle]

                                probability = log_alpha.exp().item()

                                print(
                                    f"Lambda {weight:.2f}: "
                                    f"{probability:.8e}"
                                )

                    acceptances[name] = (
                        accepted.double().mean(dim=1)
                    )

                    proposed_truth = (
                        candidates
                        == truth_flat.unsqueeze(1)
                    ).all(dim=-1).any(dim=1)

                    ever_proposed[name] |= (
                        proposed_truth
                    )

            # Fresh imagination reference

            populations["Fresh"] = neural_proposals
            weights["Fresh"] = uniform_weights

            ever_proposed["Fresh"] |= (
                neural_proposals
                == truth_flat.unsqueeze(1)
            ).all(dim=-1).any(dim=1)

            # Evaluate all five methods

            for name in ["Fresh", *METHODS]:

                torch.testing.assert_close(
                    weights[name].exp().sum(dim=1),
                    torch.ones(
                        size,
                        dtype=torch.float64
                    )
                )

                metrics = evaluate_population(
                    populations[name],
                    weights[name],
                    truth,
                    reserved
                )

                metrics["ever_proposed"] = (
                    ever_proposed[name].double()
                )

                if name != "Fresh":

                    metrics["acceptance"] = (
                        acceptances[name]
                    )

                    for event, values in lifecycle[name].items():

                        metrics[event] = values.double()

                for metric, values in metrics.items():

                    key = f"{name}/{metric}"

                    batch_results.setdefault(
                        key, []
                    ).append(values.cpu())

        for key, values in batch_results.items():

            results.setdefault(
                key, []
            ).append(
                torch.stack(values, dim=1)
            )

        print(
            f"Completed {end}/{len(worlds)} episodes"
        )

    return {
        key: torch.cat(values, dim=0)
        for key, values in results.items()
    }

def test_flexible_imagination():

    torch.manual_seed(SEED)

    worlds = torch.randint(
        0, 2, (32, NUM_CELLS)
    )

    masks = MUTATION_MASKS[
        torch.randint(
            len(MUTATION_MASKS), (32,)
        )
    ]

    mutated = mutate_worlds(
        worlds, masks
    )

    restored = mutate_worlds(
        mutated, masks
    )

    assert torch.equal(
        worlds, restored
    )

    assert ((mutated == 0) | (mutated == 1)).all()

    assert not torch.equal(
        worlds, mutated
    )

    log_prior = torch.tensor(
        [[-2.0, -5.0, -10.0]],
        dtype=torch.float64
    )

    uniform = initialize_weights(
        log_prior, 1.0
    ).exp()

    torch.testing.assert_close(
        uniform,
        torch.full(
            (1, 3),
            1.0 / 3,
            dtype=torch.float64
        )
    )

    tempered = initialize_weights(
        log_prior, 0.02
    ).exp()

    torch.testing.assert_close(
        tempered.sum(dim=1),
        torch.ones(
            1, dtype=torch.float64
        )
    )

    assert tempered[0, 2] > tempered[0, 0]

    print("Mutation reversibility tests passed.")
    print("Binary mutation tests passed.")
    print("Importance weight tests passed.")
    print("Mutation masks:", len(MUTATION_MASKS))

from ood_regenerative import balanced_brier


def summarize_results(all_results):

    summary = {}

    for family, results in all_results.items():

        print(f"\nFINAL RESULTS: {family}")
        print("=" * 45)

        summary[family] = {}

        for method in ["Fresh", *METHODS]:

            print(f"\n{method}")

            stats = {}

            for metric in [
                "brier",
                "true_world_mass",
                "coverage",
                "ever_proposed",
                "nearest_world_error",
                "ess"
            ]:

                values = results[
                    f"{method}/{metric}"
                ]

                stats[metric] = r.bootstrap_mean(
                    values[:, -1]
                )

                print(
                    f"{metric}: {stats[metric]}"
                )

            stats["balanced_brier"] = (
                balanced_brier(
                    results, method
                )[-1].item()
            )

            print(
                "Balanced Brier:",
                stats["balanced_brier"]
            )

            if method != "Fresh":

                stats["acceptance"] = (
                    results[
                        f"{method}/acceptance"
                    ][:, 1:].mean().item()
                )

            summary[family][method] = stats

        # Paired factorial comparisons

        print("\nPAIRED COMPARISONS")

        comparisons = {}

        for treatment, control in [
            ("Tempered", "Original"),
            ("Mutation", "Original"),
            ("Flexible", "Tempered"),
            ("Flexible", "Mutation"),
            ("Flexible", "Original"),
            ("Flexible", "Fresh")
        ]:

            difference = (
                results[f"{control}/brier"][:, -1]
                - results[f"{treatment}/brier"][:, -1]
            )

            name = f"{treatment} vs {control}"

            comparisons[name] = (
                r.bootstrap_mean(difference)
            )

            print(
                f"{name}: {comparisons[name]}"
            )

        summary[family]["comparisons"] = comparisons

    return summary

def visualize_results(
    all_results,
    output_dir
):

    metrics = [
        ("brier", "Occupancy Brier"),
        ("coverage", "Retained true-world coverage"),
        ("ever_proposed", "Cumulative discovery"),
        ("nearest_world_error", "Nearest world error"),
        ("ess", "Effective sample size")
    ]

    fig, axes = plt.subplots(
        len(metrics),
        len(FAMILIES),
        figsize=(19, 19),
        constrained_layout=True
    )

    for column, family in enumerate(FAMILIES):

        results = all_results[family]

        for row, (metric, title) in enumerate(metrics):

            ax = axes[row, column]

            for method in ["Fresh", *METHODS]:

                values = results[
                    f"{method}/{metric}"
                ].mean(dim=0)

                ax.plot(
                    values.numpy(),
                    marker="o",
                    markersize=3,
                    label=method
                )

            ax.set_title(
                f"{family} | {title}"
            )

            ax.set_xlabel("Observation step")
            ax.grid(alpha=0.3)

            ax.legend(fontsize=8)

            if metric in [
                "coverage",
                "ever_proposed"
            ]:

                ax.set_ylim(0, 1.05)

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Flexible Imagination"
    )

    fig.savefig(
        output_dir / "flexible_imagination.png",
        dpi=200
    )

def visualize_discovery(
    all_results,
    output_dir
):

    methods = ["Fresh", *METHODS]

    fig, axes = plt.subplots(
        1, 3,
        figsize=(16, 5),
        constrained_layout=True
    )

    for ax, family in zip(axes, FAMILIES):

        results = all_results[family]

        discovered = [
            results[
                f"{name}/ever_proposed"
            ][:, -1].mean().item()
            for name in methods
        ]

        retained = [
            results[
                f"{name}/coverage"
            ][:, -1].mean().item()
            for name in methods
        ]

        positions = torch.arange(
            len(methods)
        ).numpy()

        ax.bar(
            positions - 0.18,
            discovered,
            width=0.36,
            label="Ever proposed"
        )

        ax.bar(
            positions + 0.18,
            retained,
            width=0.36,
            label="Retained"
        )

        ax.set_xticks(
            positions,
            methods,
            rotation=30
        )

        ax.set_ylim(0, 1.05)
        ax.set_title(family)
        ax.set_ylabel("Fraction of episodes")
        ax.legend()

    fig.suptitle(
        "Hypothesis Discovery vs Retention"
    )

    fig.savefig(
        output_dir / "flexible_discovery.png",
        dpi=200
    )

def summarize_lifecycle(all_results):

    events = [
        "ever_proposed",
        "ever_accepted_exact",
        "ever_rejected_exact",
        "ever_retained",
        "lost_to_resampling",
        "lost_to_move",
        "coverage"
    ]

    print("\nHYPOTHESIS LIFECYCLE AUDIT")
    print("=" * 40)

    for family, results in all_results.items():

        print(f"\nENVIRONMENT: {family}")

        for name in METHODS:

            print(f"\n{name}")

            for event in events:

                values = results[
                    f"{name}/{event}"
                ][:, -1]

                count = int(values.sum().item())
                total = len(values)

                print(
                    f"{event}: "
                    f"{count}/{total} "
                    f"({100 * count / total:.2f}%)"
                )

def visualize_lifecycle(
    all_results,
    output_dir
):

    events = [
        "ever_proposed",
        "ever_accepted_exact",
        "ever_retained",
        "coverage"
    ]

    labels = [
        "Proposed",
        "Accepted",
        "Ever retained",
        "Final retained"
    ]

    fig, axes = plt.subplots(
        1, 3,
        figsize=(16, 5),
        constrained_layout=True
    )

    for ax, family in zip(axes, FAMILIES):

        results = all_results[family]

        for name in METHODS:

            values = [
                results[f"{name}/{event}"][
                    :, -1
                ].mean().item()
                for event in events
            ]

            ax.plot(
                labels,
                values,
                marker="o",
                linewidth=2,
                label=name
            )

        ax.set_title(family)
        ax.set_ylabel("Fraction of episodes")
        ax.set_ylim(0, 1.05)
        ax.tick_params(axis="x", rotation=20)
        ax.grid(alpha=0.3)
        ax.legend()

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Hypothesis Lifecycle"
    )

    fig.savefig(
        output_dir / "hypothesis_lifecycle.png",
        dpi=200
    )

def main():

    torch.manual_seed(SEED)

    test_flexible_imagination()

    benchmark = torch.load(
        r.PROJECT_ROOT / "data" / "ood_benchmark.pt",
        map_location="cpu",
        weights_only=True
    )

    assert (
        benchmark["config"]["sensor_error"]
        == SENSOR_ERROR
    )

    models = r.load_models()

    model = models["Autoregressive"]
    model.eval()

    _, expanded = build_template_catalogs()

    test_probability_audit(
        model, expanded
    )

    print("\nFLEXIBLE IMAGINATION")
    print("---------------------")

    print("Particles:", NUM_PARTICLES)
    print("Mutation probability: 0.5")
    print("Methods:", METHODS)

    all_results = {}

    for family in FAMILIES:

        print(f"\nENVIRONMENT: {family}")
        print("=" * 45)

        all_results[family] = run_family(
            model,
            benchmark["trajectories"][family],
            benchmark["environments"][family],
            benchmark["holdout"],
            family=family
        )

    summary = summarize_results(
        all_results
    )

    summarize_lifecycle(all_results)

    output_dir = (
        r.PROJECT_ROOT
        / "results"
        / "generative"
        / "ood"
        / "structural_prior"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_dir / "structural_prior_audit.json",
        "w"
    ) as file:

        json.dump({

            "config": {
                "seed": SEED,
                "particles": NUM_PARTICLES,
                "methods": METHODS,
                "mutation_probability": 0.5
            },

            "summary": summary,

            "results": {
                family: {
                    metric: values.tolist()
                    for metric, values
                    in results.items()
                }
                for family, results
                in all_results.items()
            }

        }, file, indent=4)

    visualize_results(
        all_results, output_dir
    )

    visualize_discovery(
        all_results, output_dir
    )

    visualize_lifecycle(
        all_results,
        output_dir
    )

    print("\nResults saved to:", output_dir)

    plt.show()


if __name__ == "__main__":
    main()