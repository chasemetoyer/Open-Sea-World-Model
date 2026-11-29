import sys
import json
import random
from pathlib import Path
import sys
from pathlib import Path
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))
import numpy as np
import torch
import torch.nn.functional as F
import matplotlib.pyplot as plt

from torch.utils.data import (
    DataLoader,
    TensorDataset
)


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from src.dynamic_environment import DynamicEnvironment
from src.neural_dynamics import NeuralDynamics


# ==========================================================
# CONFIGURATION
# ==========================================================

SEED = 42

GRID_SIZE = 9
NUM_CELLS = GRID_SIZE * GRID_SIZE

SEQUENCE_LENGTH = 12
OBSERVATIONS_PER_STEP = 6
SENSOR_ERROR = 0.05

HORIZONS = (1, 3, 5)

TRAIN_EPISODES = 8192
VAL_EPISODES = 1024
TEST_EPISODES = 512

BATCH_SIZE = 128
EPOCHS = 25
LEARNING_RATE = 0.001

HIDDEN_SIZE = 128
STATE_LOSS_WEIGHT = 0.20
FORECAST_LOSS_WEIGHT = 1.0

BOOTSTRAP_SAMPLES = 2000

CHECKPOINT_DIR = ROOT / "checkpoints"

RESULTS_DIR = (
    ROOT
    / "results"
    / "dynamic_world_model"
    / "neural_dynamics"
)

CHECKPOINT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)


if torch.cuda.is_available():

    DEVICE = torch.device("cuda")

elif torch.backends.mps.is_available():

    DEVICE = torch.device("mps")

else:

    DEVICE = torch.device("cpu")


def set_seed(seed):

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


set_seed(SEED)


# ==========================================================
# ENVIRONMENT
# ==========================================================

def create_environment(seed):

    return DynamicEnvironment(
        sequence_length=SEQUENCE_LENGTH,
        observations_per_step=OBSERVATIONS_PER_STEP,
        sensor_error=SENSOR_ERROR,
        seed=seed
    )


reference_environment = create_environment(SEED)

STATE_CATALOG = tuple(
    reference_environment.enumerate_states()
)

NUM_STATES = len(STATE_CATALOG)

STATE_TO_INDEX = {
    state: index
    for index, state in enumerate(STATE_CATALOG)
}

CATALOG_WORLDS = np.stack([
    reference_environment.render(state).reshape(-1)
    for state in STATE_CATALOG
]).astype(np.float64)

TRANSITION_INDICES = np.array([
    STATE_TO_INDEX[
        reference_environment.transition(state)
    ]
    for state in STATE_CATALOG
])


# ==========================================================
# DATASET
# ==========================================================

def generate_dataset(num_episodes, seed):

    environment = create_environment(seed)

    observations = []
    masks = []
    worlds = []
    state_indices = []

    for episode_index in range(num_episodes):

        episode = environment.generate_episode()

        observation = np.asarray(
            episode.observations,
            dtype=np.float32
        ).reshape(
            SEQUENCE_LENGTH,
            NUM_CELLS
        )

        mask = np.asarray(
            episode.masks,
            dtype=np.float32
        ).reshape(
            SEQUENCE_LENGTH,
            NUM_CELLS
        )

        world = np.asarray(
            episode.worlds,
            dtype=np.float32
        ).reshape(
            SEQUENCE_LENGTH,
            NUM_CELLS
        )

        indices = np.array([
            STATE_TO_INDEX[state]
            for state in episode.states
        ], dtype=np.int64)

        observation = np.where(
            mask > 0,
            observation,
            0.0
        )

        observations.append(observation)
        masks.append(mask)
        worlds.append(world)
        state_indices.append(indices)

        if (episode_index + 1) % 1024 == 0:

            print(
                f"Generated "
                f"{episode_index + 1}/{num_episodes}"
            )

    dataset = TensorDataset(
        torch.from_numpy(np.stack(observations)),
        torch.from_numpy(np.stack(masks)),
        torch.from_numpy(np.stack(worlds)),
        torch.from_numpy(np.stack(state_indices))
    )

    return dataset


# ==========================================================
# DATA VALIDATION
# ==========================================================

def validate_dataset(dataset):

    observations, masks, worlds, states = (
        dataset.tensors
    )

    assert observations.shape == worlds.shape
    assert observations.shape == masks.shape

    assert observations.shape[1:] == (
        SEQUENCE_LENGTH,
        NUM_CELLS
    )

    assert states.shape == (
        len(dataset),
        SEQUENCE_LENGTH
    )

    assert torch.all(
        masks.sum(dim=-1)
        == OBSERVATIONS_PER_STEP
    )

    assert torch.all(
        (masks == 0) | (masks == 1)
    )

    assert torch.all(
        (worlds == 0) | (worlds == 1)
    )

    observed_values = observations[masks.bool()]

    assert torch.all(
        (observed_values == 0)
        | (observed_values == 1)
    )

    assert states.min() >= 0
    assert states.max() < NUM_STATES

    expected_worlds = CATALOG_WORLDS[
        states.numpy()
    ]

    assert np.array_equal(
        expected_worlds,
        worlds.numpy()
    )

    expected_next = TRANSITION_INDICES[
        states[:, :-1].numpy()
    ]

    assert np.array_equal(
        expected_next,
        states[:, 1:].numpy()
    )

    print("Dataset validation tests passed.")


# ==========================================================
# MODEL VALIDATION
# ==========================================================

@torch.no_grad()
def validate_model(model):

    model.eval()

    observations = torch.rand(
        4,
        SEQUENCE_LENGTH,
        NUM_CELLS,
        device=DEVICE
    )

    observations = (
        observations > 0.5
    ).float()

    masks = (
        torch.rand_like(observations) > 0.8
    ).float()

    predictions = model(
        observations,
        masks,
        HORIZONS
    )

    for horizon in (0,) + HORIZONS:

        assert predictions[horizon][
            "world_logits"
        ].shape == (
            4,
            SEQUENCE_LENGTH,
            NUM_CELLS
        )

        assert predictions[horizon][
            "state_logits"
        ].shape == (
            4,
            SEQUENCE_LENGTH,
            NUM_STATES
        )

    print("Model shape tests passed.")

    # Unknown cells must have no influence.

    changed = torch.where(
        masks.bool(),
        observations,
        torch.randn_like(observations)
    )

    changed_predictions = model(
        changed,
        masks,
        HORIZONS
    )

    for horizon in (0,) + HORIZONS:

        for key in (
            "world_logits",
            "state_logits"
        ):

            assert torch.allclose(
                predictions[horizon][key],
                changed_predictions[horizon][key],
                atol=1e-5,
                rtol=1e-5
            )

    print("Observation masking tests passed.")

    # Changing future observations must not change
    # predictions issued from an earlier time.

    cutoff = 5

    changed_observations = observations.clone()
    changed_masks = masks.clone()

    changed_observations[:, cutoff + 1:] = (
        1 - changed_observations[:, cutoff + 1:]
    )

    changed_masks[:, cutoff + 1:] = (
        1 - changed_masks[:, cutoff + 1:]
    )

    altered = model(
        changed_observations,
        changed_masks,
        HORIZONS
    )

    for horizon in (0,) + HORIZONS:

        for key in (
            "world_logits",
            "state_logits"
        ):

            assert torch.allclose(
                predictions[horizon][key][
                    :, :cutoff + 1
                ],
                altered[horizon][key][
                    :, :cutoff + 1
                ],
                atol=1e-5,
                rtol=1e-5
            )

    print("Future observation leakage tests passed.")

    # Predictions from a prefix must match predictions
    # produced at the same time in a complete sequence.

    prefix = model(
        observations[:, :cutoff + 1],
        masks[:, :cutoff + 1],
        HORIZONS
    )

    for horizon in (0,) + HORIZONS:

        for key in (
            "world_logits",
            "state_logits"
        ):

            assert torch.allclose(
                predictions[horizon][key][:, cutoff],
                prefix[horizon][key][:, -1],
                atol=1e-4,
                rtol=1e-4
            )

    print("Causal prefix consistency tests passed.")

    if not model.temporal:

        single_frame = model(
            observations[:, cutoff:cutoff + 1],
            masks[:, cutoff:cutoff + 1],
            HORIZONS
        )

        for horizon in (0,) + HORIZONS:

            for key in (
                "world_logits",
                "state_logits"
            ):

                assert torch.allclose(
                    predictions[horizon][key][:, cutoff],
                    single_frame[horizon][key][:, 0],
                    atol=1e-4,
                    rtol=1e-4
                )

        print("Frame independence tests passed.")

    print("All neural dynamics tests passed.")


# ==========================================================
# TRAINING OBJECTIVE
# ==========================================================

def prediction_loss(
    prediction,
    target_world,
    target_state
):

    world_loss = (
        F.binary_cross_entropy_with_logits(
            prediction["world_logits"],
            target_world
        )
    )

    state_logits = prediction[
        "state_logits"
    ].reshape(-1, NUM_STATES)

    state_loss = F.cross_entropy(
        state_logits,
        target_state.reshape(-1)
    )

    return (
        world_loss
        + STATE_LOSS_WEIGHT * state_loss
    )


def compute_loss(predictions, worlds, states):

    current_loss = prediction_loss(
        predictions[0],
        worlds,
        states
    )

    forecast_losses = []

    for horizon in HORIZONS:

        prediction = {
            key: value[:, :-horizon]
            for key, value
            in predictions[horizon].items()
        }

        target_world = worlds[:, horizon:]
        target_state = states[:, horizon:]

        loss = prediction_loss(
            prediction,
            target_world,
            target_state
        )

        forecast_losses.append(loss)

    future_loss = torch.stack(
        forecast_losses
    ).mean()

    total_loss = (
        current_loss
        + FORECAST_LOSS_WEIGHT * future_loss
    )

    return total_loss


# ==========================================================
# TRAINING LOOP
# ==========================================================

def run_epoch(
    model,
    loader,
    optimizer=None
):

    training = optimizer is not None

    model.train(training)

    total_loss = 0.0
    total_examples = 0

    with torch.set_grad_enabled(training):

        for batch in loader:

            observations, masks, worlds, states = [
                tensor.to(DEVICE)
                for tensor in batch
            ]

            if training:

                optimizer.zero_grad(
                    set_to_none=True
                )

            predictions = model(
                observations,
                masks,
                HORIZONS
            )

            loss = compute_loss(
                predictions,
                worlds,
                states
            )

            if training:

                loss.backward()

                torch.nn.utils.clip_grad_norm_(
                    model.parameters(),
                    max_norm=1.0
                )

                optimizer.step()

            batch_size = observations.shape[0]

            total_loss += (
                loss.item() * batch_size
            )

            total_examples += batch_size

    return total_loss / total_examples


def train_model(
    name,
    temporal,
    train_dataset,
    val_dataset
):

    set_seed(SEED)

    generator = torch.Generator()
    generator.manual_seed(SEED)

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        generator=generator
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False
    )

    model = NeuralDynamics(
        grid_size=GRID_SIZE,
        num_states=NUM_STATES,
        hidden_size=HIDDEN_SIZE,
        temporal=temporal
    ).to(DEVICE)

    validate_model(model)

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=LEARNING_RATE,
        weight_decay=1e-4
    )

    scheduler = (
        torch.optim.lr_scheduler.CosineAnnealingLR(
            optimizer,
            T_max=EPOCHS
        )
    )

    history = {
        "train": [],
        "validation": []
    }

    best_val = float("inf")
    best_epoch = 0
    best_weights = None

    parameters = sum(
        parameter.numel()
        for parameter in model.parameters()
        if parameter.requires_grad
    )

    print("\n" + "=" * 65)
    print(f"TRAINING: {name}")
    print("=" * 65)
    print(f"Trainable parameters: {parameters}")

    for epoch in range(1, EPOCHS + 1):

        train_loss = run_epoch(
            model,
            train_loader,
            optimizer
        )

        val_loss = run_epoch(
            model,
            val_loader
        )

        scheduler.step()

        history["train"].append(train_loss)
        history["validation"].append(val_loss)

        print(
            f"Epoch {epoch:02d}/{EPOCHS} | "
            f"Train: {train_loss:.6f} | "
            f"Val: {val_loss:.6f}"
        )

        if val_loss < best_val:

            best_val = val_loss
            best_epoch = epoch

            best_weights = {
                key: value.detach().cpu().clone()
                for key, value
                in model.state_dict().items()
            }

    model.load_state_dict(best_weights)

    checkpoint_path = (
        CHECKPOINT_DIR
        / f"{name}_dynamics.pt"
    )

    torch.save({
        "model_state_dict": best_weights,
        "epoch": best_epoch,
        "validation_loss": best_val,
        "temporal": temporal,
        "hidden_size": HIDDEN_SIZE,
        "grid_size": GRID_SIZE,
        "num_states": NUM_STATES,
        "seed": SEED
    }, checkpoint_path)

    print(f"\nBest epoch: {best_epoch}")
    print(f"Best validation loss: {best_val:.6f}")
    print(f"Checkpoint saved: {checkpoint_path}")

    validate_model(model)

    model.eval()

    return model, history


# ==========================================================
# EXACT BAYESIAN REFERENCE
# ==========================================================

def propagate_probability(probability):

    shape = probability.shape

    flattened = probability.reshape(
        -1,
        NUM_STATES
    )

    predicted = np.zeros_like(flattened)

    np.add.at(
        predicted.T,
        TRANSITION_INDICES,
        flattened.T
    )

    return predicted.reshape(shape)


def exact_bayesian_predictions(dataset):

    observations, masks, _, _ = [
        tensor.numpy()
        for tensor in dataset.tensors
    ]

    num_episodes = len(dataset)

    probability = np.full(
        (num_episodes, NUM_STATES),
        1.0 / NUM_STATES,
        dtype=np.float64
    )

    history = []

    for t in range(SEQUENCE_LENGTH):

        if t > 0:

            probability = propagate_probability(
                probability
            )

        mask = masks[:, t].astype(np.float64)

        observation = (
            observations[:, t] * mask
        ).astype(np.float64)

        mismatches = (
            observation.sum(axis=-1, keepdims=True)
            + mask @ CATALOG_WORLDS.T
            - 2 * observation @ CATALOG_WORLDS.T
        )

        num_observed = mask.sum(
            axis=-1,
            keepdims=True
        )

        matches = num_observed - mismatches

        log_likelihood = (
            matches * np.log(1 - SENSOR_ERROR)
            + mismatches * np.log(SENSOR_ERROR)
        )

        likelihood = np.exp(
            log_likelihood
        )

        probability = probability * likelihood

        probability /= probability.sum(
            axis=-1,
            keepdims=True
        )

        history.append(probability.copy())

    current = np.stack(
        history,
        axis=1
    )

    predictions = {
        0: {
            "state": current,
            "world": current @ CATALOG_WORLDS
        }
    }

    future = current

    for step in range(1, max(HORIZONS) + 1):

        future = propagate_probability(future)

        if step in HORIZONS:

            predictions[step] = {
                "state": future.copy(),
                "world": future @ CATALOG_WORLDS
            }

    for prediction in predictions.values():

        assert np.allclose(
            prediction["state"].sum(axis=-1),
            1.0
        )

    print("Bayesian normalization tests passed.")

    return predictions


# ==========================================================
# NEURAL INFERENCE
# ==========================================================

@torch.no_grad()
def neural_predictions(model, dataset):

    model.eval()

    loader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=False
    )

    outputs = {
        horizon: {
            "world": [],
            "state": []
        }
        for horizon in (0,) + HORIZONS
    }

    for batch in loader:

        # Ground truth is deliberately not passed
        # into the neural network.

        observations = batch[0].to(DEVICE)
        masks = batch[1].to(DEVICE)

        predictions = model(
            observations,
            masks,
            HORIZONS
        )

        for horizon in outputs:

            world = torch.sigmoid(
                predictions[horizon]["world_logits"]
            )

            state = torch.softmax(
                predictions[horizon]["state_logits"],
                dim=-1
            )

            outputs[horizon]["world"].append(
                world.cpu().numpy()
            )

            outputs[horizon]["state"].append(
                state.cpu().numpy()
            )

    return {
        horizon: {
            key: np.concatenate(values, axis=0)
            for key, values in prediction.items()
        }
        for horizon, prediction in outputs.items()
    }


# ==========================================================
# MARGINAL STATE ACCURACY
# ==========================================================

def create_group_matrix(values):

    mapping = {}
    indices = []

    for value in values:

        if value not in mapping:

            mapping[value] = len(mapping)

        indices.append(mapping[value])

    indices = np.array(indices)

    matrix = np.eye(
        len(mapping)
    )[indices]

    return matrix, indices


GROUPS = {

    "shape": create_group_matrix([
        state.shape
        for state in STATE_CATALOG
    ]),

    "position": create_group_matrix([
        (state.row, state.col)
        for state in STATE_CATALOG
    ]),

    "velocity": create_group_matrix([
        (
            state.velocity_row,
            state.velocity_col
        )
        for state in STATE_CATALOG
    ])
}


# ==========================================================
# FILTERING METRICS
# ==========================================================

def filtering_metrics(predictions, dataset):

    _, masks, worlds, states = [
        tensor.numpy()
        for tensor in dataset.tensors
    ]

    state_probability = predictions[0]["state"]
    world_probability = predictions[0]["world"]

    true_probability = np.take_along_axis(
        state_probability,
        states[..., None],
        axis=-1
    ).squeeze(-1)

    unseen = 1.0 - masks

    occupancy_brier = (
        (
            (world_probability - worlds) ** 2
            * unseen
        ).sum(axis=-1)
        / unseen.sum(axis=-1)
    )

    metrics = {

        "state_probability": true_probability,

        "state_nll": -np.log(
            np.clip(
                true_probability,
                1e-30,
                1.0
            )
        ),

        "state_accuracy": (
            state_probability.argmax(axis=-1)
            == states
        ).astype(float),

        "occupancy_brier": occupancy_brier
    }

    for name, (matrix, indices) in GROUPS.items():

        marginal_probability = (
            state_probability @ matrix
        )

        predicted_group = (
            marginal_probability.argmax(axis=-1)
        )

        true_group = indices[states]

        metrics[f"{name}_accuracy"] = (
            predicted_group == true_group
        ).astype(float)

    return metrics


# ==========================================================
# FORECAST METRICS
# ==========================================================

def forecast_metrics(predictions, dataset):

    worlds = dataset.tensors[2].numpy()

    metrics = {}

    for horizon in HORIZONS:

        predicted = predictions[horizon][
            "world"
        ][:, :-horizon]

        target = worlds[:, horizon:]

        metrics[horizon] = (
            (predicted - target) ** 2
        ).mean(axis=-1)

    return metrics


def persistence_metrics(
    temporal_predictions,
    dataset
):

    worlds = dataset.tensors[2].numpy()

    current_world = temporal_predictions[0][
        "world"
    ]

    metrics = {}

    for horizon in HORIZONS:

        predicted = current_world[:, :-horizon]
        target = worlds[:, horizon:]

        metrics[horizon] = (
            (predicted - target) ** 2
        ).mean(axis=-1)

    return metrics


# ==========================================================
# BOOTSTRAP CONFIDENCE INTERVALS
# ==========================================================

def bootstrap_interval(values):

    values = np.asarray(
        values,
        dtype=np.float64
    )

    rng = np.random.default_rng(SEED)

    indices = rng.integers(
        0,
        len(values),
        size=(
            BOOTSTRAP_SAMPLES,
            len(values)
        )
    )

    means = values[indices].mean(axis=1)

    return {
        "mean": float(values.mean()),
        "lower": float(np.quantile(means, 0.025)),
        "upper": float(np.quantile(means, 0.975))
    }


def format_interval(interval):

    return (
        f"{interval['mean']:.6f} "
        f"[{interval['lower']:.6f}, "
        f"{interval['upper']:.6f}]"
    )


# ==========================================================
# REPORTING
# ==========================================================

def report_results(
    filtering,
    forecasts
):

    report = {
        "filtering": {},
        "forecasts": {},
        "paired_benefits": {}
    }

    print("\n" + "=" * 65)
    print("FINAL FILTERING RESULTS")
    print("=" * 65)

    for name, metrics in filtering.items():

        print(f"\n{name.upper()}")
        print("-" * 60)

        report["filtering"][name] = {}

        for metric, values in metrics.items():

            initial = values[:, 0].mean()

            interval = bootstrap_interval(
                values[:, -1]
            )

            print(
                f"{metric:24s}: "
                f"{initial:.6f} -> "
                f"{format_interval(interval)}"
            )

            report["filtering"][name][metric] = (
                interval
            )

    print("\n" + "=" * 65)
    print("FUTURE OCCUPANCY PREDICTION")
    print("=" * 65)
    print("Lower Brier score is better.")

    for horizon in HORIZONS:

        print(f"\nHORIZON: {horizon}")
        print("-" * 60)

        report["forecasts"][str(horizon)] = {}

        for name, metrics in forecasts.items():

            episode_scores = metrics[
                horizon
            ].mean(axis=1)

            interval = bootstrap_interval(
                episode_scores
            )

            print(
                f"{name:24s}: "
                f"{format_interval(interval)}"
            )

            report["forecasts"][
                str(horizon)
            ][name] = interval

    print("\n" + "=" * 65)
    print("PAIRED NEURAL TEMPORAL BENEFITS")
    print("=" * 65)
    print("Positive = Temporal neural better.")

    temporal = filtering["Temporal neural"]
    frame = filtering["Frame neural"]

    for metric in temporal:

        if metric in (
            "state_nll",
            "occupancy_brier"
        ):

            difference = (
                frame[metric][:, -1]
                - temporal[metric][:, -1]
            )

        else:

            difference = (
                temporal[metric][:, -1]
                - frame[metric][:, -1]
            )

        interval = bootstrap_interval(
            difference
        )

        report["paired_benefits"][metric] = (
            interval
        )

        print(
            f"{metric:24s}: "
            f"{format_interval(interval)}"
        )

    print("\nPAIRED FORECAST BENEFITS")
    print("-" * 60)

    for horizon in HORIZONS:

        for baseline in (
            "Frame neural",
            "Persistence"
        ):

            difference = (
                forecasts[baseline][horizon]
                - forecasts["Temporal neural"][horizon]
            ).mean(axis=1)

            interval = bootstrap_interval(
                difference
            )

            key = f"H{horizon}_vs_{baseline}"

            report["paired_benefits"][key] = (
                interval
            )

            print(
                f"H={horizon} | "
                f"vs {baseline:17s}: "
                f"{format_interval(interval)}"
            )

    return report


# ==========================================================
# VISUALIZATION
# ==========================================================

COLORS = {

    "Frame neural": "tab:orange",
    "Temporal neural": "tab:blue",
    "Bayesian": "tab:green",
    "Persistence": "tab:red"
}


def plot_training(histories):

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(14, 5)
    )

    for name, history in histories.items():

        epochs = np.arange(
            1,
            len(history["train"]) + 1
        )

        axes[0].plot(
            epochs,
            history["train"],
            label=name,
            color=COLORS[name]
        )

        axes[1].plot(
            epochs,
            history["validation"],
            label=name,
            color=COLORS[name]
        )

    axes[0].set_title("Training objective")
    axes[1].set_title("Validation objective")

    for ax in axes:

        ax.set_xlabel("Epoch")
        ax.set_ylabel("Composite loss")
        ax.legend()
        ax.grid(alpha=0.25)

    fig.suptitle(
        "Open-Sea-World-Model: Neural Dynamics Learning"
    )

    fig.tight_layout()

    fig.savefig(
        RESULTS_DIR / "training.png",
        dpi=180,
        bbox_inches="tight"
    )


def plot_filtering(filtering):

    metric_names = [

        "state_probability",
        "state_nll",
        "state_accuracy",
        "shape_accuracy",
        "position_accuracy",
        "velocity_accuracy",
        "occupancy_brier"
    ]

    titles = [

        "True state probability",
        "State NLL",
        "Exact state accuracy",
        "Shape accuracy",
        "Position accuracy",
        "Velocity accuracy",
        "Unseen occupancy Brier"
    ]

    fig, axes = plt.subplots(
        2,
        4,
        figsize=(20, 10)
    )

    steps = np.arange(SEQUENCE_LENGTH)

    for ax, metric, title in zip(
        axes.flat,
        metric_names,
        titles
    ):

        for name, metrics in filtering.items():

            ax.plot(
                steps,
                metrics[metric].mean(axis=0),
                marker="o",
                markersize=3,
                label=name,
                color=COLORS[name]
            )

        ax.set_title(title)
        ax.set_xlabel("Observation step")
        ax.grid(alpha=0.25)

    axes.flat[-1].axis("off")

    handles, labels = (
        axes.flat[0].get_legend_handles_labels()
    )

    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.94),
        ncol=3
    )

    fig.suptitle(
        "Open-Sea-World-Model: Neural Temporal Inference",
        fontsize=20
    )

    fig.tight_layout(
        rect=[0, 0, 1, 0.89]
    )

    fig.savefig(
        RESULTS_DIR / "filtering.png",
        dpi=180,
        bbox_inches="tight"
    )


def plot_forecasts(forecasts):

    fig, axes = plt.subplots(
        1,
        len(HORIZONS),
        figsize=(18, 5)
    )

    for ax, horizon in zip(
        axes,
        HORIZONS
    ):

        for name, metrics in forecasts.items():

            values = metrics[horizon].mean(
                axis=0
            )

            ax.plot(
                np.arange(len(values)),
                values,
                marker="o",
                label=name,
                color=COLORS[name]
            )

        ax.set_title(
            f"Forecast horizon: {horizon}"
        )

        ax.set_xlabel("Last observed frame")

        ax.set_ylabel(
            "Future occupancy Brier"
        )

        ax.grid(alpha=0.25)

    handles, labels = (
        axes[0].get_legend_handles_labels()
    )

    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.91),
        ncol=4
    )

    fig.suptitle(
        "Open-Sea-World-Model: Learned Future Prediction",
        fontsize=20
    )

    fig.tight_layout(
        rect=[0, 0, 1, 0.82]
    )

    fig.savefig(
        RESULTS_DIR / "forecasts.png",
        dpi=180,
        bbox_inches="tight"
    )


def plot_example(
    predictions,
    dataset,
    episode_index=0,
    observation_step=5
):

    observations, masks, worlds, _ = [
        tensor.numpy()
        for tensor in dataset.tensors
    ]

    t = observation_step

    display = np.where(
        masks[episode_index, t] > 0,
        observations[episode_index, t],
        0.5
    ).reshape(GRID_SIZE, GRID_SIZE)

    fig, axes = plt.subplots(
        5,
        4,
        figsize=(13, 14)
    )

    columns = (0,) + HORIZONS

    for col, horizon in enumerate(columns):

        target_time = t + horizon

        truth = worlds[
            episode_index,
            target_time
        ].reshape(
            GRID_SIZE,
            GRID_SIZE
        )

        axes[0, col].imshow(
            truth,
            cmap="Blues",
            vmin=0,
            vmax=1
        )

        axes[0, col].set_title(
            f"Truth | t={target_time}"
        )

        if horizon == 0:

            axes[1, col].imshow(
                display,
                cmap="Blues",
                vmin=0,
                vmax=1
            )

            axes[1, col].set_title(
                "Observed evidence"
            )

        else:

            axes[1, col].text(
                0.5,
                0.5,
                "No future\nobservations",
                ha="center",
                va="center",
                transform=axes[1, col].transAxes
            )

        for row, name in enumerate(
            (
                "Frame neural",
                "Temporal neural",
                "Bayesian"
            ),
            start=2
        ):

            probability = predictions[name][
                horizon
            ]["world"][
                episode_index,
                t
            ].reshape(
                GRID_SIZE,
                GRID_SIZE
            )

            brier = np.mean(
                (probability - truth) ** 2
            )

            axes[row, col].imshow(
                probability,
                cmap="Blues",
                vmin=0,
                vmax=1
            )

            axes[row, col].set_title(
                f"{name} | +{horizon}\n"
                f"Brier: {brier:.4f}"
            )

    for ax in axes.flat:

        ax.set_xticks([])
        ax.set_yticks([])

    fig.suptitle(
        "Open-Sea-World-Model: Neural World Forecasts",
        fontsize=20
    )

    fig.tight_layout(
        rect=[0, 0, 1, 0.96]
    )

    fig.savefig(
        RESULTS_DIR / "world_forecasts.png",
        dpi=180,
        bbox_inches="tight"
    )


# ==========================================================
# MAIN EXPERIMENT
# ==========================================================

def main():

    print("=" * 65)
    print("STAGE 6.3")
    print("NEURAL DYNAMICS LEARNING")
    print("=" * 65)

    print(f"Device: {DEVICE}")
    print(f"Possible states: {NUM_STATES}")
    print(f"Training episodes: {TRAIN_EPISODES}")
    print(f"Validation episodes: {VAL_EPISODES}")
    print(f"Test episodes: {TEST_EPISODES}")
    print(f"Sequence length: {SEQUENCE_LENGTH}")
    print(f"Forecast horizons: {HORIZONS}")
    print(f"Sensor error: {SENSOR_ERROR:.2%}")

    print("\nGENERATING TRAINING DATA")

    train_dataset = generate_dataset(
        TRAIN_EPISODES,
        seed=1000
    )

    validate_dataset(train_dataset)

    print("\nGENERATING VALIDATION DATA")

    val_dataset = generate_dataset(
        VAL_EPISODES,
        seed=2000
    )

    validate_dataset(val_dataset)

    print("\nGENERATING TEST DATA")

    test_dataset = generate_dataset(
        TEST_EPISODES,
        seed=3000
    )

    validate_dataset(test_dataset)

    frame_model, frame_history = train_model(
        name="frame_neural",
        temporal=False,
        train_dataset=train_dataset,
        val_dataset=val_dataset
    )

    temporal_model, temporal_history = train_model(
        name="temporal_neural",
        temporal=True,
        train_dataset=train_dataset,
        val_dataset=val_dataset
    )

    print("\nEVALUATING FROZEN MODELS")

    predictions = {

        "Frame neural": neural_predictions(
            frame_model,
            test_dataset
        ),

        "Temporal neural": neural_predictions(
            temporal_model,
            test_dataset
        ),

        "Bayesian": exact_bayesian_predictions(
            test_dataset
        )
    }

    filtering = {
        name: filtering_metrics(
            prediction,
            test_dataset
        )
        for name, prediction
        in predictions.items()
    }

    forecasts = {
        name: forecast_metrics(
            prediction,
            test_dataset
        )
        for name, prediction
        in predictions.items()
    }

    forecasts["Persistence"] = (
        persistence_metrics(
            predictions["Temporal neural"],
            test_dataset
        )
    )

    report = report_results(
        filtering,
        forecasts
    )

    histories = {

        "Frame neural": frame_history,
        "Temporal neural": temporal_history
    }

    plot_training(histories)
    plot_filtering(filtering)
    plot_forecasts(forecasts)

    plot_example(
        predictions,
        test_dataset
    )

    report["training"] = histories

    report["configuration"] = {

        "seed": SEED,
        "train_seed": 1000,
        "validation_seed": 2000,
        "test_seed": 3000,
        "train_episodes": TRAIN_EPISODES,
        "val_episodes": VAL_EPISODES,
        "test_episodes": TEST_EPISODES,
        "epochs": EPOCHS,
        "hidden_size": HIDDEN_SIZE,
        "sensor_error": SENSOR_ERROR,
        "horizons": HORIZONS,
        "state_loss_weight": STATE_LOSS_WEIGHT,
        "forecast_loss_weight": FORECAST_LOSS_WEIGHT
    }

    with open(
        RESULTS_DIR / "results.json",
        "w"
    ) as file:

        json.dump(
            report,
            file,
            indent=4
        )

    raw_metrics = {}

    for name, metrics in filtering.items():

        for metric, values in metrics.items():

            key = (
                f"filtering_{name}_{metric}"
                .replace(" ", "_")
            )

            raw_metrics[key] = values

    for name, metrics in forecasts.items():

        for horizon, values in metrics.items():

            key = (
                f"forecast_{name}_{horizon}"
                .replace(" ", "_")
            )

            raw_metrics[key] = values

    np.savez_compressed(
        RESULTS_DIR / "episode_metrics.npz",
        **raw_metrics
    )

    print("\n" + "=" * 65)
    print("STAGE 6.3 COMPLETED")
    print("=" * 65)

    print(
        f"\nResults saved to: {RESULTS_DIR}"
    )

    plt.show()


if __name__ == "__main__":

    main()