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

NUM_EPISODES = 128
OBSERVATION_BUDGET = 12
NUM_SAMPLES = 64
BATCH_SIZE = 16
HOLDOUT_CELLS = 16
SENSOR_ERROR = 0.05

NUM_CELLS = WORLD_SIZE ** 2

DATASET_SEED = 10500
GENERATION_SEED = 10501

POLICIES = [
    "Random",
    "Coordinate prior",
    "Factorized",
    "CVAE",
    "Autoregressive",
    "Bayesian"
]