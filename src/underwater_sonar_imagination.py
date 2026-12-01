"""Stage 8.4: acoustic generative imagination (scenes with held-out compositions, grammar sonar episodes).

Holds no seed literal: the Stage 8.4 seeds are in experiments/stage_8_4_train.py.

Scenes. The Stage 8.1 scene (src/underwater_multimodal.py `multimodal_scene`: the seven Stage 7.6 families of one
nuisance draw, observed by the sonar) plus an eighth family, `compositions`: two held-out Stage 7.7C grammar shapes per
scene on the 20 px grammar canvas, cardinal motion, built as Stage 7.7C built it (the shapes carry the prefix `polygon_`
only to route the frozen template lookup). Adding the family changes none of the other families' latents (unit-tested
against `multimodal_scene`).

Grammar sonar episodes (the experience of the broad sonar network and of the calibration): the Stage 8.2 latent
construction (`build_episode(draw_scene(seed, index), ...)`), the episode's Stage 8.2 acoustic condition
(`training_condition(seed, index)`) and the south pose, with a Stage 7.7C grammar shape in place of the alternating
square and triangle. The sonar's random streams are keyed by the scene identity (seed, index) alone, so a grammar
episode and the Stage 8.2 familiar episode of the same (seed, index) share every nuisance draw. They differ in the shape
and, because the canvas is 20 px rather than 15 px, in the start position (`draw_scene` gives position fractions).
Latent labels carry no seed.

Sources on acoustic evidence (`imagination_features`, `source_stack`). The Stage 7.7C/7.7D composition, unchanged except
that the Stage 8.3 shape-agnostic reader's evidence mask takes the place of the camera's validity mask:
- the Stage 7.7A memory (src/underwater_memory.py `memory_predictions`) answers remembered non-evidence pixels
- on the shared answer mask (non-evidence pixels never evidenced so far, in frames whose memory window holds a
  noise-filtered object cell; src/underwater_compositional.py `compositional_features`) the priors answer
- everywhere else the network answers (the familiar network for `hybrid`, the broad network for every broad source)
`imagination_features` asserts that the answer mask is exactly the non-evidence, non-remembered pixels of answer frames.
"""
import numpy as np

from src.underwater_benchmark import build_episode, draw_scene
from src.underwater_completion import isotonic_probability
from src.underwater_compositional import compositional_features
from src.underwater_grammar import CANVAS
from src.underwater_memory import memory_predictions
from src.underwater_multimodal import check_tall_objects
from src.underwater_retest_v2 import DISCOVERY_FAMILIES, discovery_families, shifted_scene_both_renderers
from src.underwater_sonar import DEFAULT_POSE, SonarConfig, render_sonar
from src.underwater_sonar_perception import acoustic_regions, sonar_features, training_condition

FAMILIES = DISCOVERY_FAMILIES + ("compositions",)
COMPOSITION_PREFIX = "polygon_comp_"     # routes src/underwater_discovery.py family_template to the templates dict
GRAMMAR_LABEL = "sonar_grammar"
SOURCE_ORDER = ("hybrid", "hybrid_broad", "smooth", "library")   # as src/underwater_arbitration.py SOURCE_ORDER


# ----------------------------------------------------------------------------- test scenes

def composition_names(index):
    return (f"{COMPOSITION_PREFIX}{2 * index:04d}", f"{COMPOSITION_PREFIX}{2 * index + 1:04d}")


def scene_families(index, polygons, held_out):
    """({family: (shape names, size, motion)}, templates) of scene `index`; its compositions are held_out[2i, 2i + 1]."""
    families = discovery_families(index, polygons)
    names = composition_names(index)
    families["compositions"] = (names, CANVAS, "cardinal")
    templates = {**polygons, names[0]: np.asarray(held_out[2 * index], dtype=bool),
                 names[1]: np.asarray(held_out[2 * index + 1], dtype=bool)}
    return families, templates


def acoustic_scene(seed, index, polygons, held_out, config=SonarConfig()):
    """(families, templates, {family: [(shape name, latent), ...]}) of one scene, in FAMILIES order; no optical render."""
    families, templates = scene_families(index, polygons, held_out)
    _, rendered = shifted_scene_both_renderers(seed, index, families, templates, {})
    out = {}
    for family in FAMILIES:
        out[family] = []
        for name, latent, _ in rendered[family]:
            check_tall_objects(latent, config)
            out[family].append((name, latent))
    return families, templates, out


# ----------------------------------------------------------------------------- grammar sonar episodes

def grammar_episode(seed, index, shape):
    """Latent episode `index` of the draws of `seed` showing `shape` (a grammar shape, or any template)."""
    latent = build_episode(draw_scene(seed, index), np.asarray(shape, dtype=bool), f"grammar_{index}", GRAMMAR_LABEL,
                           index)
    check_tall_objects(latent)
    return latent


def render_grammar_episode(seed, index, shape, pose=DEFAULT_POSE, config=SonarConfig()):
    """(features [T,64,64,3] float32, occupancy [T,64,64] bool, regions [T,64,64] int8, condition, positions [T,2])."""
    latent = grammar_episode(seed, index, shape)
    condition = training_condition(seed, index)
    packets, truth = render_sonar(latent, pose, config, {"train": condition})
    positions = np.array([[state.row, state.col] for state in latent.states])
    return (sonar_features(packets["train"].images, pose, config), np.asarray(latent.occupancy, dtype=bool),
            acoustic_regions(truth), condition, positions)


def grammar_episode_task(task):
    """Picklable worker for a process pool: task = (seed, index, shape). Same result as render_grammar_episode."""
    return render_grammar_episode(*task)


# ----------------------------------------------------------------------------- sources on acoustic evidence

def imagination_features(p, evidence, offsets, anchored, alpha, libraries, fallback, min_count):
    """(memory, remembered, compositional features) of one sequence on acoustic evidence.

    p [T, H, W]: the reader's probabilities on evidence pixels (or the true evidence, for the PRIVILEGED control);
    evidence [T, H, W]; offsets [T, 2]; anchored [T]; libraries {name: (ShapeLibrary, taus)}. Raises unless the answer
    mask is exactly the non-evidence, non-remembered pixels of answer frames (the Stage 7.7C identity).
    """
    memory, remembered = memory_predictions(p, evidence, offsets, anchored, fallback, alpha, min_count)
    features = compositional_features(p, evidence, offsets, anchored, alpha, libraries)
    expected = ~np.asarray(evidence, dtype=bool) & ~remembered & features["answer"][:, None, None]
    if not np.array_equal(features["unknown"], expected):
        raise AssertionError("the priors must answer exactly the non-evidence pixels the memory cannot answer")
    return memory, remembered, features


def calibrated(features, name, priors, key=None):
    """Calibrated prior probability [T, H, W] of prior `name` ('smooth' or a library) from its isotonic map priors[key]."""
    raw = features["smooth"] if name == "smooth" else features[name][0]
    return isotonic_probability(raw, priors[key or name])


def source_stack(memory, remembered, unknown, familiar, broad, smooth, library):
    """The four sources [4, T, H, W] (float64), in SOURCE_ORDER, for one pair of networks."""
    hybrid = np.where(remembered, memory, familiar)
    base = np.where(remembered, memory, broad)
    return np.stack([hybrid, base, np.where(unknown, smooth, base), np.where(unknown, library, base)]).astype(np.float64)
