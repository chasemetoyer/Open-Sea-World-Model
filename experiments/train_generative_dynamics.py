
import sys
import ast
import json
import inspect
import importlib
from pathlib import Path
import sys
from pathlib import Path
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))
import numpy as np
import torch
import matplotlib.pyplot as plt

from torch.utils.data import DataLoader, TensorDataset


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from src.generative_dynamics import GenerativeDynamics


# ============================================================
# CONFIGURATION
# ============================================================

GRID_SIZE = 9
SEQUENCE_LENGTH = 12

FUTURE_STEPS = 5
PREFIXES = (1, 3, 6, 7)

NUM_HYPOTHESES = 8
HIDDEN_SIZE = 128

TRAIN_EPISODES = 8192
VAL_EPISODES = 1024
TEST_EPISODES = 512

BATCH_SIZE = 128
EPOCHS = 20
PATIENCE = 4

LEARNING_RATE = 0.001
WEIGHT_DECAY = 0.0001

NUM_SAMPLES = 64
BOOTSTRAP_SAMPLES = 2000

SEED = 6400

DEVICE = torch.device(
    "mps"
    if torch.backends.mps.is_available()
    else "cuda"
    if torch.cuda.is_available()
    else "cpu"
)

CHECKPOINT_DIR = ROOT / "checkpoints"

RESULTS_DIR = (
    ROOT
    / "results"
    / "dynamic_world_model"
    / "generative_dynamics"
)

CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# EXISTING PROJECT INTEGRATION
# ============================================================

def find_class(class_name):

    for path in sorted((ROOT / "src").rglob("*.py")):

        tree = ast.parse(path.read_text())

        for node in tree.body:

            if (
                isinstance(node, ast.ClassDef)
                and node.name == class_name
            ):

                module_name = ".".join(
                    path.relative_to(ROOT)
                    .with_suffix("")
                    .parts
                )

                module = importlib.import_module(module_name)

                return getattr(module, class_name)

    raise ImportError(
        f"Could not locate {class_name} under src/"
    )


def get_field(episode, field):

    if isinstance(episode, dict):
        return episode[field]

    return getattr(episode, field)


def generate_episode(environment, seed):

    candidates = (
        "generate_episode",
        "sample_episode",
        "create_episode",
        "generate_sequence",
        "sample_sequence",
        "rollout",
        "generate",
        "sample",
    )

    for name in candidates:

        method = getattr(environment, name, None)

        if not callable(method):
            continue

        signature = inspect.signature(method)

        kwargs = {}

        if "seed" in signature.parameters:
            kwargs["seed"] = seed

        try:
            signature.bind(**kwargs)
        except TypeError:
            continue

        episode = method(**kwargs)

        try:
            get_field(episode, "worlds")
            get_field(episode, "observations")
            get_field(episode, "masks")
        except (AttributeError, KeyError, TypeError):
            continue

        return episode

    raise RuntimeError(
        "Could not identify the existing episode-generation "
        "method. Inspect DynamicEnvironment and update "
        "generate_episode()."
    )


def make_dataset(num_episodes, seed):

    DynamicEnvironment = find_class("DynamicEnvironment")

    environment = DynamicEnvironment(
        sequence_length=SEQUENCE_LENGTH,
        observations_per_step=6,
        sensor_error=0.05,
        seed=seed,
    )

    all_worlds = []
    all_observations = []
    all_masks = []

    for index in range(num_episodes):

        episode = generate_episode(
            environment,
            seed + index,
        )

        worlds = torch.as_tensor(
            get_field(episode, "worlds"),
            dtype=torch.float32,
        )

        observations = torch.as_tensor(
            get_field(episode, "observations"),
            dtype=torch.float32,
        )

        masks = torch.as_tensor(
            get_field(episode, "masks"),
            dtype=torch.bool,
        )

        all_worlds.append(worlds)
        all_observations.append(observations)
        all_masks.append(masks)

        if (
            (index + 1) % 1024 == 0
            or index + 1 == num_episodes
        ):
            print(
                f"Generated {index + 1}/{num_episodes}"
            )

    worlds = torch.stack(all_worlds)
    observations = torch.stack(all_observations)
    masks = torch.stack(all_masks)

    expected = (
        num_episodes,
        SEQUENCE_LENGTH,
        GRID_SIZE,
        GRID_SIZE,
    )

    assert worlds.shape == expected
    assert observations.shape == expected
    assert masks.shape == expected

    assert torch.all(
        (worlds == 0) | (worlds == 1)
    )

    assert torch.all(
        (observations[masks] == 0)
        | (observations[masks] == 1)
    )

    assert torch.all(
        masks.sum(dim=(-1, -2)) == 6
    )

    if num_episodes > 1:
        assert not torch.all(
            observations == observations[0]
        ), "Dataset contains identical observations."

    print("Dataset validation tests passed.")

    return TensorDataset(
        observations,
        masks,
        worlds,
    )


# ============================================================
# REPRODUCIBILITY
# ============================================================

def seed_everything(seed):

    np.random.seed(seed)
    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def create_model(joint=True):

    return GenerativeDynamics(
        grid_size=GRID_SIZE,
        hidden_size=HIDDEN_SIZE,
        num_hypotheses=NUM_HYPOTHESES,
        future_steps=FUTURE_STEPS,
        joint=joint,
    )


def future_targets(worlds, prefixes):

    rows = torch.arange(
        worlds.shape[0],
        device=worlds.device,
    )[:, None]

    times = prefixes[:, None] + torch.arange(
        FUTURE_STEPS,
        device=worlds.device,
    )[None, :]

    return worlds[rows, times]


# ============================================================
# SCIENTIFIC UNIT TESTS
# ============================================================

@torch.no_grad()
def run_tests():

    model = create_model().eval()

    observations = torch.randint(
        0,
        2,
        (4, SEQUENCE_LENGTH, GRID_SIZE, GRID_SIZE),
    ).float()

    masks = torch.rand_like(observations) > 0.7

    prefixes = torch.tensor([1, 3, 6, 7])

    outputs = model(
        observations,
        masks,
        prefixes,
    )

    assert outputs["world_logits"].shape == (
        4,
        NUM_HYPOTHESES,
        FUTURE_STEPS,
        GRID_SIZE * GRID_SIZE,
    )

    assert outputs["mixture_logits"].shape == (
        4,
        NUM_HYPOTHESES,
    )

    print("Generative model shape tests passed.")

    # Change all future observations and masks.
    changed_observations = observations.clone()
    changed_masks = masks.clone()

    for index, prefix in enumerate(prefixes):

        changed_observations[index, prefix:] = (
            1 - changed_observations[index, prefix:]
        )

        changed_masks[index, prefix:] = (
            ~changed_masks[index, prefix:]
        )

    changed = model(
        changed_observations,
        changed_masks,
        prefixes,
    )

    for key in outputs:

        torch.testing.assert_close(
            outputs[key],
            changed[key],
        )

    print("Future observation leakage tests passed.")

    # Unobserved values must have no effect.
    hidden_changed = observations.clone()
    hidden_changed[~masks] = 999.0

    masked_outputs = model(
        hidden_changed,
        masks,
        prefixes,
    )

    for key in outputs:

        torch.testing.assert_close(
            outputs[key],
            masked_outputs[key],
        )

    print("Observation masking tests passed.")

    # With one latent component, joint and independent
    # trajectory likelihoods must be identical.
    single = {
        "mixture_logits":
            outputs["mixture_logits"][:, :1],
        "world_logits":
            outputs["world_logits"][:, :1],
    }

    targets = torch.randint(
        0,
        2,
        (4, FUTURE_STEPS, GRID_SIZE, GRID_SIZE),
    ).float()

    joint_nll = model.negative_log_likelihood(
        single,
        targets,
        joint=True,
    )

    independent_nll = model.negative_log_likelihood(
        single,
        targets,
        joint=False,
    )

    torch.testing.assert_close(
        joint_nll,
        independent_nll,
    )

    print("Single-hypothesis boundary tests passed.")

    # Explicit analytical dependence test:
    # Half the trajectories are entirely occupied,
    # half are entirely empty.
    crafted = {
        "mixture_logits": torch.zeros(1, 2),
        "world_logits": torch.tensor(
            [-20.0, 20.0]
        ).view(1, 2, 1, 1).expand(
            1,
            2,
            FUTURE_STEPS,
            GRID_SIZE * GRID_SIZE,
        ),
    }

    occupied = torch.ones(
        1,
        FUTURE_STEPS,
        GRID_SIZE,
        GRID_SIZE,
    )

    shared_nll = model.negative_log_likelihood(
        crafted,
        occupied,
        joint=True,
    )

    broken_nll = model.negative_log_likelihood(
        crafted,
        occupied,
        joint=False,
    )

    torch.testing.assert_close(
        shared_nll,
        torch.tensor([np.log(2)], dtype=torch.float32),
        atol=1e-4,
        rtol=1e-4,
    )

    torch.testing.assert_close(
        broken_nll,
        torch.tensor(
            [FUTURE_STEPS * np.log(2)],
            dtype=torch.float32,
        ),
        atol=1e-4,
        rtol=1e-4,
    )

    print("Temporal dependency tests passed.")

    samples = model.sample_trajectories(
        outputs,
        num_samples=16,
    )

    assert samples.shape == (
        4,
        16,
        FUTURE_STEPS,
        GRID_SIZE,
        GRID_SIZE,
    )

    assert torch.all(
        (samples == 0) | (samples == 1)
    )

    print("Binary trajectory sampling tests passed.")
    print("All generative dynamics tests passed.")


# ============================================================
# VALIDATION
# ============================================================

@torch.no_grad()
def validation_loss(model, loader):

    model.eval()

    total = 0.0
    count = 0

    for observations, masks, worlds in loader:

        observations = observations.to(DEVICE)
        masks = masks.to(DEVICE)
        worlds = worlds.to(DEVICE)

        for prefix in PREFIXES:

            prefixes = torch.full(
                (worlds.shape[0],),
                prefix,
                dtype=torch.long,
                device=DEVICE,
            )

            targets = future_targets(
                worlds,
                prefixes,
            )

            outputs = model(
                observations,
                masks,
                prefixes,
            )

            losses = model.negative_log_likelihood(
                outputs,
                targets,
            )

            total += losses.sum().item()
            count += losses.numel()

    return total / count


# ============================================================
# TRAINING
# ============================================================

def train_model(
    name,
    joint,
    train_dataset,
    val_dataset,
):

    seed_everything(SEED)

    model = create_model(joint=joint).to(DEVICE)

    loader_generator = torch.Generator().manual_seed(
        SEED + 10
    )

    prefix_generator = torch.Generator().manual_seed(
        SEED + 20
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        generator=loader_generator,
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
    )

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=LEARNING_RATE,
        weight_decay=WEIGHT_DECAY,
    )

    best_loss = float("inf")
    best_epoch = None
    stale_epochs = 0

    history = {
        "train": [],
        "validation": [],
    }

    checkpoint_path = (
        CHECKPOINT_DIR / f"{name}.pt"
    )

    num_parameters = sum(
        parameter.numel()
        for parameter in model.parameters()
        if parameter.requires_grad
    )

    print("\n" + "=" * 70)
    print(f"TRAINING: {name}")
    print(f"Trainable parameters: {num_parameters}")
    print("=" * 70)

    for epoch in range(1, EPOCHS + 1):

        model.train()

        total = 0.0
        count = 0

        for observations, masks, worlds in train_loader:

            observations = observations.to(DEVICE)
            masks = masks.to(DEVICE)
            worlds = worlds.to(DEVICE)

            prefix_indices = torch.randint(
                0,
                len(PREFIXES),
                (worlds.shape[0],),
                generator=prefix_generator,
            )

            prefixes = torch.tensor(
                PREFIXES
            )[prefix_indices].to(DEVICE)

            targets = future_targets(
                worlds,
                prefixes,
            )

            outputs = model(
                observations,
                masks,
                prefixes,
            )

            losses = model.negative_log_likelihood(
                outputs,
                targets,
            )

            # Normalize by trajectory size for optimization.
            loss = losses.mean() / (
                FUTURE_STEPS * GRID_SIZE * GRID_SIZE
            )

            optimizer.zero_grad(set_to_none=True)

            loss.backward()

            torch.nn.utils.clip_grad_norm_(
                model.parameters(),
                max_norm=1.0,
            )

            optimizer.step()

            total += losses.detach().sum().item()
            count += losses.numel()

        train_nll = total / count

        val_nll = validation_loss(
            model,
            val_loader,
        )

        history["train"].append(train_nll)
        history["validation"].append(val_nll)

        print(
            f"Epoch {epoch:02d}/{EPOCHS} | "
            f"Train NLL: {train_nll:.6f} | "
            f"Val NLL: {val_nll:.6f}"
        )

        if val_nll < best_loss:

            best_loss = val_nll
            best_epoch = epoch
            stale_epochs = 0

            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "epoch": epoch,
                    "validation_loss": val_nll,
                    "joint": joint,
                    "grid_size": GRID_SIZE,
                    "hidden_size": HIDDEN_SIZE,
                    "num_hypotheses": NUM_HYPOTHESES,
                    "future_steps": FUTURE_STEPS,
                    "seed": SEED,
                },
                checkpoint_path,
            )

        else:

            stale_epochs += 1

        if stale_epochs >= PATIENCE:

            print("Early stopping triggered.")
            break

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model = model.cpu().eval()

    print(f"Best epoch: {best_epoch}")
    print(f"Best validation NLL: {best_loss:.6f}")
    print(f"Checkpoint saved: {checkpoint_path}")

    return model, history


# ============================================================
# TEMPORAL JOINT PREDICTION
# ============================================================

@torch.no_grad()
def temporal_pair_brier(outputs, targets, joint):

    probabilities = torch.sigmoid(
        outputs["world_logits"]
    ).double()

    weights = torch.softmax(
        outputs["mixture_logits"].double(),
        dim=-1,
    )

    batch_size = probabilities.shape[0]

    targets = targets.reshape(
        batch_size,
        FUTURE_STEPS,
        -1,
    ).double()

    marginal = (
        weights[:, :, None, None] * probabilities
    ).sum(dim=1)

    scores = []

    for a in range(FUTURE_STEPS):

        for b in range(a + 1, FUTURE_STEPS):

            pa = marginal[:, a, :, None]
            pb = marginal[:, b, None, :]

            if joint:

                weighted = (
                    probabilities[:, :, a, :]
                    * weights[:, :, None]
                )

                p11 = torch.bmm(
                    weighted.transpose(1, 2),
                    probabilities[:, :, b, :],
                )

            else:

                p11 = pa * pb

            probabilities_four = torch.stack(
                [
                    1.0 - pa - pb + p11,
                    pb - p11,
                    pa - p11,
                    p11,
                ],
                dim=-1,
            )

            outcomes = (
                2 * targets[:, a, :, None]
                + targets[:, b, None, :]
            ).long()

            correct_probability = (
                probabilities_four.gather(
                    -1,
                    outcomes.unsqueeze(-1),
                ).squeeze(-1)
            )

            brier = (
                probabilities_four.square().sum(dim=-1)
                - 2 * correct_probability
                + 1
            )

            scores.append(
                brier.mean(dim=(1, 2))
            )

    return torch.stack(scores, dim=1).mean(dim=1)


# ============================================================
# EMPIRICAL TRAJECTORY SUPPORT
# ============================================================

def encode_trajectories(trajectories):

    trajectories = np.asarray(
        trajectories,
        dtype=np.uint8,
    )

    flattened = trajectories.reshape(
        -1,
        FUTURE_STEPS * GRID_SIZE * GRID_SIZE,
    )

    return np.packbits(flattened, axis=-1)


def build_training_support(dataset):

    worlds = dataset.tensors[2].numpy()

    support = set()

    for start in range(
        SEQUENCE_LENGTH - FUTURE_STEPS + 1
    ):

        trajectories = worlds[
            :,
            start:start + FUTURE_STEPS,
        ]

        encoded = encode_trajectories(
            trajectories
        )

        support.update(
            row.tobytes() for row in encoded
        )

    return support


def sample_support_rate(samples, support):

    batch_size, num_samples = samples.shape[:2]

    encoded = encode_trajectories(
        samples.numpy()
    )

    valid = np.array(
        [
            row.tobytes() in support
            for row in encoded
        ],
        dtype=np.float64,
    )

    return valid.reshape(
        batch_size,
        num_samples,
    ).mean(axis=1)


def truth_support_rate(targets, support):

    encoded = encode_trajectories(
        targets.numpy()
    )

    return np.mean(
        [
            row.tobytes() in support
            for row in encoded
        ]
    )


# ============================================================
# GENERATIVE EVALUATION
# ============================================================

@torch.no_grad()
def evaluate(
    model,
    dataset,
    support,
    joint,
):

    model.eval()

    loader = DataLoader(
        dataset,
        batch_size=64,
        shuffle=False,
    )

    results = {}

    for prefix in PREFIXES:

        collected = {
            "joint_nll": [],
            "occupancy_brier": [],
            "temporal_pair_brier": [],
            "trajectory_coverage": [],
            "sample_support_rate": [],
            "best_sample_error": [],
            "horizon_1_brier": [],
            "horizon_3_brier": [],
            "horizon_5_brier": [],
        }

        generator = torch.Generator().manual_seed(
            SEED + 500 + prefix
        )

        for observations, masks, worlds in loader:

            prefixes = torch.full(
                (worlds.shape[0],),
                prefix,
                dtype=torch.long,
            )

            targets = future_targets(
                worlds,
                prefixes,
            )

            outputs = model(
                observations,
                masks,
                prefixes,
            )

            target_flat = targets.reshape(
                worlds.shape[0],
                FUTURE_STEPS,
                -1,
            )

            nll = model.negative_log_likelihood(
                outputs,
                targets,
                joint=joint,
            )

            mean = model.predictive_mean(outputs)

            per_frame_brier = (
                mean - target_flat
            ).square().mean(dim=-1)

            pair_brier = temporal_pair_brier(
                outputs,
                targets,
                joint,
            )

            samples = model.sample_trajectories(
                outputs,
                num_samples=NUM_SAMPLES,
                joint=joint,
                generator=generator,
            )

            sample_errors = (
                samples != targets[:, None]
            ).float().mean(dim=(2, 3, 4))

            coverage = (
                sample_errors == 0
            ).any(dim=1).float()

            best_error = sample_errors.min(
                dim=1
            ).values

            collected["joint_nll"].append(
                nll.numpy()
            )

            collected["occupancy_brier"].append(
                per_frame_brier.mean(dim=1).numpy()
            )

            collected["temporal_pair_brier"].append(
                pair_brier.numpy()
            )

            collected["trajectory_coverage"].append(
                coverage.numpy()
            )

            collected["sample_support_rate"].append(
                sample_support_rate(samples, support)
            )

            collected["best_sample_error"].append(
                best_error.numpy()
            )

            for horizon in (1, 3, 5):

                collected[
                    f"horizon_{horizon}_brier"
                ].append(
                    per_frame_brier[
                        :, horizon - 1
                    ].numpy()
                )

        results[prefix] = {
            key: np.concatenate(values)
            for key, values in collected.items()
        }

        print(f"Completed prefix {prefix}")

    return results


# ============================================================
# FROZEN STAGE 6.3 BASELINE
# ============================================================

@torch.no_grad()
def evaluate_frozen_baseline(dataset):

    checkpoint_path = (
        CHECKPOINT_DIR / "temporal_neural_dynamics.pt"
    )

    if not checkpoint_path.exists():
        raise FileNotFoundError(checkpoint_path)

    NeuralDynamics = find_class("NeuralDynamics")

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )

    model = NeuralDynamics(
        grid_size=checkpoint.get("grid_size", GRID_SIZE),
        num_states=checkpoint.get("num_states", 200),
        hidden_size=checkpoint.get("hidden_size", 128),
        temporal=True,
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.eval()

    loader = DataLoader(
        dataset,
        batch_size=64,
        shuffle=False,
    )

    results = {}

    for prefix in PREFIXES:

        scores = {
            1: [],
            3: [],
            5: [],
        }

        for observations, masks, worlds in loader:

            outputs = model(
                observations[:, :prefix].reshape(len(worlds), prefix, -1),
                masks[:, :prefix].reshape(len(worlds), prefix, -1),
                horizons=(1, 3, 5),
            )

            for horizon in (1, 3, 5):

                logits = outputs[horizon][
                    "world_logits"
                ][:, -1]

                prediction = torch.sigmoid(
                    logits
                ).reshape(
                    worlds.shape[0],
                    GRID_SIZE,
                    GRID_SIZE,
                )

                target = worlds[
                    :,
                    prefix + horizon - 1,
                ]

                brier = (
                    prediction - target
                ).square().mean(dim=(1, 2))

                scores[horizon].append(
                    brier.numpy()
                )

        results[prefix] = {
            f"horizon_{horizon}_brier":
                np.concatenate(values)
            for horizon, values in scores.items()
        }

    return results


# ============================================================
# STATISTICS
# ============================================================

def bootstrap_mean(values, seed=SEED):

    values = np.asarray(
        values,
        dtype=np.float64,
    )

    rng = np.random.default_rng(seed)

    indices = rng.integers(
        0,
        len(values),
        size=(BOOTSTRAP_SAMPLES, len(values)),
    )

    estimates = values[indices].mean(axis=1)

    return {
        "mean": float(values.mean()),
        "lower": float(np.quantile(estimates, 0.025)),
        "upper": float(np.quantile(estimates, 0.975)),
    }


def aggregate_episodes(results, metric):

    return np.stack(
        [
            results[prefix][metric]
            for prefix in PREFIXES
        ],
        axis=0,
    ).mean(axis=0)


def print_results(results):

    summary = {}

    for name, values in results.items():

        print("\n" + name.upper())
        print("-" * 60)

        summary[name] = {}

        for metric in values[PREFIXES[0]]:

            episodes = aggregate_episodes(
                values,
                metric,
            )

            statistics = bootstrap_mean(episodes)

            summary[name][metric] = statistics

            print(
                f"{metric:26s}: "
                f"{statistics['mean']:.6f} "
                f"[{statistics['lower']:.6f}, "
                f"{statistics['upper']:.6f}]"
            )

    return summary


def paired_comparisons(results):

    comparisons = {}

    pairs = [
        (
            "Joint",
            "Independent",
        ),
        (
            "Joint",
            "Dependency ablation",
        ),
    ]

    metrics = (
        "joint_nll",
        "occupancy_brier",
        "temporal_pair_brier",
        "trajectory_coverage",
        "sample_support_rate",
        "best_sample_error",
    )

    higher_is_better = {
        "trajectory_coverage",
        "sample_support_rate",
    }

    for experimental, control in pairs:

        name = f"{experimental} vs {control}"

        print("\n" + name)
        print("-" * 60)

        comparisons[name] = {}

        for metric in metrics:

            a = aggregate_episodes(
                results[experimental],
                metric,
            )

            b = aggregate_episodes(
                results[control],
                metric,
            )

            if metric in higher_is_better:
                difference = a - b
            else:
                difference = b - a

            statistics = bootstrap_mean(difference)

            comparisons[name][metric] = statistics

            print(
                f"{metric:26s}: "
                f"{statistics['mean']:+.6f} "
                f"[{statistics['lower']:+.6f}, "
                f"{statistics['upper']:+.6f}]"
            )

    return comparisons


# ============================================================
# VISUALIZATION
# ============================================================

def plot_training(histories):

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(14, 5),
    )

    for name, history in histories.items():

        epochs = np.arange(
            1,
            len(history["train"]) + 1,
        )

        axes[0].plot(
            epochs,
            history["train"],
            label=name,
        )

        axes[1].plot(
            epochs,
            history["validation"],
            label=name,
        )

    axes[0].set_title("Training trajectory NLL")
    axes[1].set_title("Validation trajectory NLL")

    for axis in axes:

        axis.set_xlabel("Epoch")
        axis.set_ylabel("NLL (nats per trajectory)")
        axis.grid(alpha=0.25)
        axis.legend()

    fig.suptitle(
        "Open-Sea-World-Model: Generative Dynamics Learning"
    )

    fig.tight_layout()

    fig.savefig(
        RESULTS_DIR / "generative_training.png",
        dpi=180,
        bbox_inches="tight",
    )

    plt.close(fig)


def plot_evaluation(results):

    metrics = [
        (
            "joint_nll",
            "Complete Trajectory NLL",
        ),
        (
            "occupancy_brier",
            "Future Occupancy Brier",
        ),
        (
            "temporal_pair_brier",
            "Temporal Joint Brier",
        ),
        (
            "trajectory_coverage",
            "True Trajectory Coverage",
        ),
        (
            "sample_support_rate",
            "Training-Support Sample Rate",
        ),
        (
            "best_sample_error",
            "Nearest Trajectory Error",
        ),
    ]

    fig, axes = plt.subplots(
        2,
        3,
        figsize=(17, 10),
    )

    for axis, (metric, title) in zip(
        axes.flat,
        metrics,
    ):

        for name, values in results.items():

            if metric not in values[PREFIXES[0]]:
                continue

            estimates = [
                bootstrap_mean(
                    values[prefix][metric]
                )
                for prefix in PREFIXES
            ]

            means = [
                item["mean"] for item in estimates
            ]

            lower = [
                item["lower"] for item in estimates
            ]

            upper = [
                item["upper"] for item in estimates
            ]

            line, = axis.plot(
                PREFIXES,
                means,
                marker="o",
                label=name,
            )

            axis.fill_between(
                PREFIXES,
                lower,
                upper,
                color=line.get_color(),
                alpha=0.12,
            )

        axis.set_title(title)
        axis.set_xlabel("Observed frames")
        axis.set_xticks(PREFIXES)
        axis.grid(alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()

    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=3,
        bbox_to_anchor=(0.5, 0.94),
    )

    fig.suptitle(
        "Open-Sea-World-Model: Generative Future Imagination",
        fontsize=18,
    )

    fig.tight_layout(
        rect=(0, 0, 1, 0.88)
    )

    fig.savefig(
        RESULTS_DIR / "generative_evaluation.png",
        dpi=180,
        bbox_inches="tight",
    )

    plt.close(fig)


def plot_forecasts(results):

    fig, axes = plt.subplots(
        1,
        3,
        figsize=(16, 5),
    )

    for axis, horizon in zip(
        axes,
        (1, 3, 5),
    ):

        metric = f"horizon_{horizon}_brier"

        for name, values in results.items():

            if metric not in values[PREFIXES[0]]:
                continue

            means = [
                values[prefix][metric].mean()
                for prefix in PREFIXES
            ]

            axis.plot(
                PREFIXES,
                means,
                marker="o",
                label=name,
            )

        axis.set_title(f"Forecast Horizon: {horizon}")
        axis.set_xlabel("Observed frames")
        axis.set_ylabel("Future occupancy Brier")
        axis.set_xticks(PREFIXES)
        axis.grid(alpha=0.25)
        axis.legend(fontsize=8)

    fig.suptitle(
        "Open-Sea-World-Model: Generative Forecasts"
    )

    fig.tight_layout()

    fig.savefig(
        RESULTS_DIR / "generative_forecasts.png",
        dpi=180,
        bbox_inches="tight",
    )

    plt.close(fig)


@torch.no_grad()
def plot_imagination(
    joint_model,
    independent_model,
    dataset,
):

    observations, masks, worlds = dataset[0]

    prefix = 3

    prefixes = torch.tensor([prefix])

    observations_batch = observations.unsqueeze(0)
    masks_batch = masks.unsqueeze(0)

    targets = worlds[
        prefix:prefix + FUTURE_STEPS
    ]

    joint_outputs = joint_model(
        observations_batch,
        masks_batch,
        prefixes,
    )

    independent_outputs = independent_model(
        observations_batch,
        masks_batch,
        prefixes,
    )

    joint_samples = joint_model.sample_trajectories(
        joint_outputs,
        num_samples=5,
        joint=True,
        generator=torch.Generator().manual_seed(SEED),
    )[0]

    independent_samples = (
        independent_model.sample_trajectories(
            independent_outputs,
            num_samples=5,
            joint=False,
            generator=torch.Generator().manual_seed(SEED),
        )[0]
    )

    joint_mean = joint_model.predictive_mean(
        joint_outputs
    )[0].reshape(
        FUTURE_STEPS,
        GRID_SIZE,
        GRID_SIZE,
    )

    independent_mean = (
        independent_model.predictive_mean(
            independent_outputs
        )[0].reshape(
            FUTURE_STEPS,
            GRID_SIZE,
            GRID_SIZE,
        )
    )

    rows = [
        ("Ground truth", targets),
        ("Joint mean", joint_mean),
        ("Independent mean", independent_mean),
    ]

    for index in range(5):

        rows.append(
            (
                f"Joint hypothesis {index + 1}",
                joint_samples[index],
            )
        )

    for index in range(5):

        rows.append(
            (
                f"Independent {index + 1}",
                independent_samples[index],
            )
        )

    fig, axes = plt.subplots(
        len(rows),
        FUTURE_STEPS,
        figsize=(12, 23),
    )

    for row_index, (label, trajectory) in enumerate(rows):

        for step in range(FUTURE_STEPS):

            axis = axes[row_index, step]

            axis.imshow(
                trajectory[step],
                cmap="Blues",
                vmin=0,
                vmax=1,
                interpolation="nearest",
            )

            axis.set_xticks([])
            axis.set_yticks([])

            if step == 0:

                axis.set_ylabel(
                    label,
                    rotation=0,
                    labelpad=65,
                    va="center",
                )

            if row_index == 0:

                axis.set_title(
                    f"Future +{step + 1}"
                )

    fig.suptitle(
        "Open-Sea-World-Model: Imagined Future Trajectories",
        fontsize=18,
    )

    fig.tight_layout()

    fig.savefig(
        RESULTS_DIR / "imagined_trajectories.png",
        dpi=180,
        bbox_inches="tight",
    )

    plt.close(fig)


# ============================================================
# MAIN EXPERIMENT
# ============================================================

def main():

    seed_everything(SEED)

    print("=" * 70)
    print("STAGE 6.4")
    print("GENERATIVE FUTURE IMAGINATION")
    print("=" * 70)

    print(f"Device: {DEVICE}")
    print(f"Latent hypotheses: {NUM_HYPOTHESES}")
    print(f"Future steps: {FUTURE_STEPS}")
    print(f"Observed prefixes: {PREFIXES}")
    print(f"Training episodes: {TRAIN_EPISODES}")
    print(f"Validation episodes: {VAL_EPISODES}")
    print(f"Test episodes: {TEST_EPISODES}")

    run_tests()

    print("\nGENERATING TRAINING DATA")

    train_dataset = make_dataset(
        TRAIN_EPISODES,
        seed=640000,
    )

    print("\nGENERATING VALIDATION DATA")

    val_dataset = make_dataset(
        VAL_EPISODES,
        seed=650000,
    )

    print("\nGENERATING TEST DATA")

    test_dataset = make_dataset(
        TEST_EPISODES,
        seed=660000,
    )

    support = build_training_support(
        train_dataset
    )

    print(
        f"\nUnique training-support trajectories: "
        f"{len(support)}"
    )

    for prefix in PREFIXES:

        targets = test_dataset.tensors[2][
            :,
            prefix:prefix + FUTURE_STEPS,
        ]

        print(
            f"Test truth in training support | "
            f"Prefix {prefix}: "
            f"{truth_support_rate(targets, support):.2%}"
        )

    independent_model, independent_history = train_model(
        "independent_generative_dynamics",
        False,
        train_dataset,
        val_dataset,
    )

    joint_model, joint_history = train_model(
        "joint_generative_dynamics",
        True,
        train_dataset,
        val_dataset,
    )

    print("\nEVALUATING INDEPENDENT IMAGINATION")

    independent_results = evaluate(
        independent_model,
        test_dataset,
        support,
        joint=False,
    )

    print("\nEVALUATING JOINT IMAGINATION")

    joint_results = evaluate(
        joint_model,
        test_dataset,
        support,
        joint=True,
    )

    print("\nEVALUATING DEPENDENCY ABLATION")

    ablated_results = evaluate(
        joint_model,
        test_dataset,
        support,
        joint=False,
    )

    # The ablation must preserve all frame marginals.
    for prefix in PREFIXES:

        np.testing.assert_allclose(
            joint_results[prefix]["occupancy_brier"],
            ablated_results[prefix]["occupancy_brier"],
            atol=1e-7,
        )

        for horizon in (1, 3, 5):

            metric = f"horizon_{horizon}_brier"

            np.testing.assert_allclose(
                joint_results[prefix][metric],
                ablated_results[prefix][metric],
                atol=1e-7,
            )

    print("Marginal preservation tests passed.")

    results = {
        "Independent": independent_results,
        "Joint": joint_results,
        "Dependency ablation": ablated_results,
    }

    baseline_status = "completed"

    print("\nEVALUATING FROZEN STAGE 6.3 MODEL")

    try:

        results["Stage 6.3 temporal"] = (
            evaluate_frozen_baseline(test_dataset)
        )

    except (
        FileNotFoundError,
        ImportError,
        AttributeError,
        KeyError,
        TypeError,
        RuntimeError,
        ValueError,
        IndexError,
    ) as error:

        baseline_status = (
            f"Unavailable: {type(error).__name__}: {error}"
        )

        print(baseline_status)
        print(
            "The primary generative comparisons remain valid. "
            "Stage 6.3 integration must be resolved separately."
        )

    print("\n" + "=" * 70)
    print("FINAL GENERATIVE RESULTS")
    print("=" * 70)

    summary = print_results(results)

    print("\n" + "=" * 70)
    print("PAIRED TEMPORAL DEPENDENCY COMPARISONS")
    print("Positive = joint imagination performs better.")
    print("=" * 70)

    comparisons = paired_comparisons(results)

    if "Stage 6.3 temporal" in results:

        print("\nFROZEN NEURAL BASELINE COMPARISONS")

        comparisons["Joint vs Stage 6.3"] = {}

        for horizon in (1, 3, 5):

            metric = f"horizon_{horizon}_brier"

            difference = (
                aggregate_episodes(
                    results["Stage 6.3 temporal"],
                    metric,
                )
                - aggregate_episodes(
                    results["Joint"],
                    metric,
                )
            )

            statistics = bootstrap_mean(difference)

            comparisons["Joint vs Stage 6.3"][
                metric
            ] = statistics

            print(
                f"H={horizon}: "
                f"{statistics['mean']:+.6f} "
                f"[{statistics['lower']:+.6f}, "
                f"{statistics['upper']:+.6f}]"
            )

    plot_training(
        {
            "Independent": independent_history,
            "Joint": joint_history,
        }
    )

    plot_evaluation(results)

    plot_forecasts(results)

    plot_imagination(
        joint_model,
        independent_model,
        test_dataset,
    )

    raw_arrays = {}

    for name, values in results.items():

        safe_name = (
            name.lower()
            .replace(" ", "_")
            .replace(".", "_")
        )

        for prefix, metrics in values.items():

            for metric, array in metrics.items():

                raw_arrays[
                    f"{safe_name}__prefix_{prefix}__{metric}"
                ] = array

    np.savez_compressed(
        RESULTS_DIR / "episode_metrics.npz",
        **raw_arrays,
    )

    report = {
        "stage": "6.4",
        "seed": SEED,
        "num_hypotheses": NUM_HYPOTHESES,
        "future_steps": FUTURE_STEPS,
        "prefixes": list(PREFIXES),
        "train_episodes": TRAIN_EPISODES,
        "validation_episodes": VAL_EPISODES,
        "test_episodes": TEST_EPISODES,
        "samples_per_episode": NUM_SAMPLES,
        "training_support_size": len(support),
        "stage_6_3_baseline": baseline_status,
        "summary": summary,
        "paired_comparisons": comparisons,
        "training_history": {
            "Independent": independent_history,
            "Joint": joint_history,
        },
    }

    with open(
        RESULTS_DIR / "generative_dynamics_results.json",
        "w",
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
        )

    print("\n" + "=" * 70)
    print("STAGE 6.4 EXPERIMENT COMPLETED")
    print(f"Stage 6.3 baseline: {baseline_status}")
    print("=" * 70)

    print(f"\nResults saved to: {RESULTS_DIR}")


if __name__ == "__main__":
    main()
