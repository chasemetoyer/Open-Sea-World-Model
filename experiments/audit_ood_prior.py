import json
import math

import torch
import matplotlib.pyplot as plt

import regenerative_imagination as r

from ood_environment import FAMILIES
from ood_inference import build_template_catalogs


SEED = 18500

STEPS = [0, 4, 8, 12]

BATCH_SIZE = 16

PARTICLE_BUDGETS = [128, 1024, 4096]

PRIOR_STRENGTHS = [0.0, 0.25, 0.5, 1.0]

SENSOR_ERROR = 0.05

WORLD_SIZE = r.WORLD_SIZE
NUM_CELLS = WORLD_SIZE ** 2

@torch.no_grad()
def score_worlds(model, observations, worlds):

    size = len(observations)

    candidates = worlds.flatten(1)

    particles = candidates.unsqueeze(0).expand(
        size, -1, -1
    ).contiguous()

    log_probs = r.log_world_probability(
        model,
        observations,
        particles
    ).double()

    assert log_probs.shape == (
        size, len(worlds)
    )

    assert torch.isfinite(log_probs).all()

    assert (log_probs <= 1e-6).all()

    return log_probs
def sensory_log_likelihood(
    observations,
    worlds
):

    mask = observations[:, 0].flatten(1).bool()
    values = observations[:, 1].flatten(1)

    candidates = worlds.flatten(1)

    matches = (
        candidates.unsqueeze(0)
        == values.unsqueeze(1)
    )

    log_likelihood = torch.where(
        matches,
        math.log(1 - SENSOR_ERROR),
        math.log(SENSOR_ERROR)
    ).double()

    return (
        log_likelihood * mask.unsqueeze(1)
    ).sum(dim=-1)

def discovery_probability(
    log_probability,
    num_samples
):

    probability = log_probability.exp()

    probability = probability.clamp(
        min=0.0,
        max=1.0
    )

    return -torch.expm1(
        num_samples
        * torch.log1p(-probability)
    )

def find_true_world_indices(
    truth,
    catalog
):

    truth = truth.flatten(1)
    candidates = catalog.flatten(1)

    matches = (
        truth.unsqueeze(1)
        == candidates.unsqueeze(0)
    ).all(dim=-1)

    assert (matches.sum(dim=1) == 1).all()

    return matches.long().argmax(dim=1)

@torch.no_grad()
def audit_batch(
    model,
    observations,
    truth,
    catalog,
    log_prior
):

    batch_size = len(observations)

    rows = torch.arange(batch_size)

    true_indices = find_true_world_indices(
        truth,
        catalog
    )

    # Probability of proposing each world

    log_proposal = score_worlds(
        model,
        observations,
        catalog
    )

    # Compatibility with sensory observations

    log_likelihood = sensory_log_likelihood(
        observations,
        catalog
    )

    prior = log_prior.expand(
        batch_size, -1
    )

    log_target = prior + log_likelihood

    # Strongest familiar explanation under
    # the original regeneration target

    best_familiar = log_target[
        :, :50
    ].argmax(dim=1)

    true_prior = prior[
        rows, true_indices
    ]

    true_proposal = log_proposal[
        rows, true_indices
    ]

    prior_margin = (
        true_prior
        - prior[rows, best_familiar]
    )

    evidence_margin = (
        log_likelihood[rows, true_indices]
        - log_likelihood[rows, best_familiar]
    )

    target_margin = (
        prior_margin + evidence_margin
    )

    results = {
        "true_log_prior": true_prior,
        "true_log_proposal": true_proposal,

        "prior_margin": prior_margin,
        "evidence_margin": evidence_margin,
        "target_margin": target_margin,

        "familiar_proposal_mass": (
            log_proposal[:, :50]
            .logsumexp(dim=1)
            .exp()
        ),

        "unfamiliar_proposal_mass": (
            log_proposal[:, 50:]
            .logsumexp(dim=1)
            .exp()
        )
    }

    # Expected discovery under fresh sampling

    for budget in PARTICLE_BUDGETS:

        results[f"discovery_{budget}"] = (
            discovery_probability(
                true_proposal,
                budget
            )
        )

    # Restricted-catalog prior intervention

    for beta in PRIOR_STRENGTHS:

        tempered_target = (
            beta * prior
            + log_likelihood
        )

        posterior = torch.softmax(
            tempered_target,
            dim=1
        )

        results[f"posterior_beta_{beta}"] = (
            posterior[rows, true_indices]
        )

    return results

@torch.no_grad()
def test_probability_audit(model, catalog):

    observations = torch.zeros(
        1, 2, WORLD_SIZE, WORLD_SIZE
    )

    # Verify complete-world probabilities

    log_probs = score_worlds(
        model,
        observations,
        catalog
    )

    assert log_probs.exp().sum() <= 1.00001

    # Verify probability against the existing
    # autoregressive sampling implementation

    particles, sampled_log_probs = (
        r.draw_proposals(
            model,
            observations,
            8
        )
    )

    scored_log_probs = r.log_world_probability(
        model,
        observations,
        particles
    )

    torch.testing.assert_close(
        scored_log_probs.double(),
        sampled_log_probs.double(),
        atol=1e-4,
        rtol=1e-4
    )

    # Verify zero-observation likelihood

    likelihood = sensory_log_likelihood(
        observations,
        catalog
    )

    assert (likelihood == 0).all()

    # Verify discovery probability

    log_p = torch.tensor(
        [math.log(0.5)],
        dtype=torch.float64
    )

    expected = torch.tensor(
        [0.75],
        dtype=torch.float64
    )

    torch.testing.assert_close(
        discovery_probability(log_p, 2),
        expected
    )

    print("World probability tests passed.")
    print("Sensory likelihood tests passed.")
    print("Discovery probability tests passed.")

@torch.no_grad()
def run_audit(model, benchmark, catalog):

    empty_observation = torch.zeros(
        1, 2, WORLD_SIZE, WORLD_SIZE
    )

    log_prior = score_worlds(
        model,
        empty_observation,
        catalog
    )

    results = {}

    for family in FAMILIES:

        print(f"\nENVIRONMENT: {family}")
        print("=" * 40)

        truth = benchmark[
            "environments"
        ][family]

        trajectory = benchmark[
            "trajectories"
        ][family]

        results[family] = {}

        for step in STEPS:

            collected = {}

            for start in range(
                0, len(truth), BATCH_SIZE
            ):

                end = start + BATCH_SIZE

                metrics = audit_batch(
                    model,
                    trajectory[start:end, step],
                    truth[start:end],
                    catalog,
                    log_prior
                )

                for name, values in metrics.items():

                    collected.setdefault(
                        name, []
                    ).append(values.cpu())

            results[family][step] = {
                name: torch.cat(values)
                for name, values in collected.items()
            }

            print(f"Completed observation step {step}")

    return results

def summarize_results(results):

    summary = {}

    for family in FAMILIES:

        print(f"\nRESULTS: {family}")
        print("=" * 45)

        summary[family] = {}

        for step in STEPS:

            values = results[family][step]

            print(f"\nObservation step: {step}")

            stats = {}

            for name, tensor in values.items():

                stats[name] = {
                    "mean": tensor.mean().item(),
                    "median": tensor.median().item()
                }

            stats["evidence_overruled"] = (
                (
                    (values["evidence_margin"] > 0)
                    & (values["target_margin"] < 0)
                ).double().mean().item()
            )

            stats["median_log10_prior"] = (
                values["true_log_prior"].median().item()
                / math.log(10)
            )

            stats["median_log10_proposal"] = (
                values["true_log_proposal"].median().item()
                / math.log(10)
            )

            summary[family][step] = stats

            for name in [
                "median_log10_prior",
                "median_log10_proposal",
                "evidence_overruled"
            ]:

                print(f"{name}: {stats[name]:.6f}")

            for name in [
                "prior_margin",
                "evidence_margin",
                "target_margin"
            ]:

                print(
                    f"{name}: "
                    f"{stats[name]['mean']:+.6f}"
                )

            for budget in PARTICLE_BUDGETS:

                name = f"discovery_{budget}"

                print(
                    f"Discovery ({budget}): "
                    f"{stats[name]['mean']:.8%}"
                )

            print("\nRestricted-catalog posterior:")

            for beta in PRIOR_STRENGTHS:

                name = f"posterior_beta_{beta}"

                print(
                    f"Beta {beta}: "
                    f"{stats[name]['mean']:.6%}"
                )

    return summary

def visualize_probabilities(
    summary,
    output_dir
):

    fig, axes = plt.subplots(
        1, 2,
        figsize=(14, 5),
        constrained_layout=True
    )

    for family in FAMILIES:

        probabilities = [
            summary[family][step][
                "median_log10_proposal"
            ]
            for step in STEPS
        ]

        axes[0].plot(
            STEPS,
            probabilities,
            marker="o",
            label=family
        )

        discovery = [
            summary[family][step][
                "discovery_128"
            ]["mean"]
            for step in STEPS
        ]

        axes[1].plot(
            STEPS,
            discovery,
            marker="o",
            label=family
        )

    axes[0].set_title(
        "Probability of Imagining the True World"
    )

    axes[0].set_ylabel(
        "Median log10 probability"
    )

    axes[1].set_title(
        "Expected Discovery with 128 Samples"
    )

    axes[1].set_ylabel(
        "Probability of discovery"
    )

    axes[1].set_ylim(0, 1.05)

    for ax in axes:

        ax.set_xlabel("Observation step")
        ax.set_xticks(STEPS)
        ax.legend()
        ax.grid(alpha=0.3)

    fig.suptitle(
        "Open-Sea-World-Model: "
        "Generative Proposal Audit"
    )

    fig.savefig(
        output_dir / "ood_proposal_audit.png",
        dpi=200
    )

def visualize_margins(
    summary,
    output_dir
):

    fig, axes = plt.subplots(
        1, 3,
        figsize=(16, 5),
        constrained_layout=True
    )

    for ax, family in zip(axes, FAMILIES):

        for metric in [
            "prior_margin",
            "evidence_margin",
            "target_margin"
        ]:

            values = [
                summary[family][step][
                    metric
                ]["mean"]
                for step in STEPS
            ]

            ax.plot(
                STEPS,
                values,
                marker="o",
                label=metric
            )

        ax.axhline(
            0,
            color="gray",
            linestyle="--"
        )

        ax.set_title(family)
        ax.set_xlabel("Observation step")
        ax.set_ylabel("Log-probability margin (nats)")
        ax.set_xticks(STEPS)
        ax.legend()
        ax.grid(alpha=0.3)

    fig.suptitle(
        "Does the Learned Prior Override Evidence?"
    )

    fig.savefig(
        output_dir / "ood_prior_margins.png",
        dpi=200
    )

def visualize_prior_intervention(
    summary,
    output_dir
):

    fig, axes = plt.subplots(
        1, 3,
        figsize=(16, 5),
        constrained_layout=True
    )

    for ax, family in zip(axes, FAMILIES):

        for beta in PRIOR_STRENGTHS:

            values = [
                summary[family][step][
                    f"posterior_beta_{beta}"
                ]["mean"]
                for step in STEPS
            ]

            ax.plot(
                STEPS,
                values,
                marker="o",
                label=f"Beta = {beta}"
            )

        ax.set_title(family)
        ax.set_xlabel("Observation step")

        ax.set_ylabel(
            "Restricted true-world probability"
        )

        ax.set_xticks(STEPS)
        ax.set_ylim(0, 1.05)
        ax.grid(alpha=0.3)
        ax.legend()

    fig.suptitle(
        "Learned Prior Strength Intervention"
    )

    fig.savefig(
        output_dir / "ood_prior_intervention.png",
        dpi=200
    )

def main():

    torch.manual_seed(SEED)

    benchmark = torch.load(
        r.PROJECT_ROOT / "data" / "ood_benchmark.pt",
        map_location="cpu",
        weights_only=True
    )

    assert (
        benchmark["config"]["sensor_error"]
        == SENSOR_ERROR
    )

    familiar, expanded = build_template_catalogs()

    assert len(familiar) == 50
    assert len(expanded) == 150

    models = r.load_models()

    model = models["Autoregressive"]
    model.eval()

    test_probability_audit(
        model,
        expanded
    )

    print("\nOOD LEARNED PRIOR AUDIT")
    print("-----------------------")

    print("Catalog size:", len(expanded))
    print("Evaluation steps:", STEPS)
    print("Sample budgets:", PARTICLE_BUDGETS)
    print("Prior strengths:", PRIOR_STRENGTHS)

    results = run_audit(
        model,
        benchmark,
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
        output_dir / "ood_prior_audit.json",
        "w"
    ) as file:

        json.dump({
            "config": {
                "seed": SEED,
                "steps": STEPS,
                "particle_budgets": PARTICLE_BUDGETS,
                "prior_strengths": PRIOR_STRENGTHS
            },

            "summary": summary,

            "results": {
                family: {
                    step: {
                        metric: values.tolist()
                        for metric, values
                        in records.items()
                    }
                    for step, records
                    in steps.items()
                }
                for family, steps
                in results.items()
            }

        }, file, indent=4)

    visualize_probabilities(
        summary,
        output_dir
    )

    visualize_margins(
        summary,
        output_dir
    )

    visualize_prior_intervention(
        summary,
        output_dir
    )

    print("\nResults saved to:", output_dir)

    plt.show()


if __name__ == "__main__":
    main()