"""Integrated Stages 9.3-9.8: explicit world hypotheses and the belief engine.

Holds no seed literal and makes no random draws: every output is a deterministic function of the public inputs (and of
the frozen calibration). The design is in research/stage_9/ROADMAP.md, "Integrated Stages 9.3-9.8".

**A hypothesis (9.4)** is one rigid moving object: a shape mask (any shape, tight bounding box) and its bounding-box
position in every frame. Positions come from the simulator's own motion rule written per axis: constant velocity,
reflected when the object's canvas would leave the image. The canvas extends the shape's box by four margins, which are
hypothesis variables. Distinct (start, velocity, margins) with the same positions are merged and their prior masses
summed. A hypothesis therefore covers geometry, position and motion together, over the whole episode (past and future).

**Weights.** log w = log prior(shape) + log prior(trajectory) + camera log-likelihood / tau_c + sonar log-likelihood /
tau_s (src/underwater_world_sensors.py). Proposals define the support only: no network output is ever a weight, so
neither the evidence nor the shared prior is counted twice. Frames carry a reliability r in [0, 1] (9.3 arbitration):
a frame's sums enter with weight r (weighted least squares for the camera, a power likelihood for the sonar).

**Proposals** (sources, all deterministic):
- trunk memory: the trunk's occupancy aligned on the estimated motion (7.7A `estimate_offsets`), thresholded
- trunk heads: the learned multiple-choice completions at the current frame (when the trunk has heads)
- evidence construction: the observed object pixels only; closure: their hole-filled and hull closures (7.7B lesson)
- library alignment: the best-matching Stage 7.7C broad-library shapes (7.7C lesson; one source among several)
- local edits of the leading hypotheses, on their own trajectories: add or erase connected blobs of never-observed
  pixels next to the shape, add pixels the evidence calls object, erase pixels it calls free

**Revision (9.6).** Each step adds the arriving observations, scores every hypothesis on them, regenerates proposals
from all evidence so far (unless regeneration is off), merges, reweights and prunes. Pruning never drops a hypothesis
within the tie band of the best, so indistinguishable alternatives survive. Modes (inference-time ablations):
- evidence "full" (every observation so far), "current" (the latest step's observations only) or "belief_state" (raw
  observations are discarded after each step: every hypothesis's evidence so far is frozen into an inherited term,
  normalized so the best held one is 0; a local edit inherits its parent's term and any other new hypothesis the best
  term, 0, i.e. it is presumed as good as the best held explanation of the past; the 7.5 decoy lesson; mode
  fresh_inherit "worst" gives it the worst held term instead). A frozen step's observations never count again
  (frozen_through), so reading the belief after a step counts each observation once. Proposals obey the same rule:
  under "current" and "belief_state" they read the current step's observations only (the trunk's recurrent state, its
  occupancy and heads, is itself a belief state and is read at every frame)
- regenerate True/False (persistent support after the commit)
- carry True/False (False: the support is rebuilt from the current proposals at every step, the 7.5 "fresh" method)
- arbitration "learned" (reliability = 1 - the fitted fault probability), "trivial" (1 - the trivial detector) or "off"

**Pruning.** Hypotheses within keep_nats of the best are kept: the best max_hypotheses by weight, plus (exempt from that
cap, at most tie_cap) every other one whose evidence part ties within tie_band with a kept one's, so completions the
evidence cannot tell apart survive whatever their prior.

**Imagination (9.5)** (`forecast`): per hypothesis, future positions from its own trajectory, the camera frame from its
own profiled radiances and blur behind the strip extrapolated from the public masks, and per pose the bin distribution
of its sonar region codes; the predictive is the weighted mixture. No future observation is read.

**Active perception (9.7)** (`pose_information`, `choose_pose`): per candidate pose, the pairwise Bhattacharyya lower
bound on the mutual information between the hypothesis and the next ping, from the hypotheses and the calibrated tables
only.

**Wrong-belief injection** (`inject`, R6): the support is replaced by another belief's hypotheses, committed with their
evidence as an inherited term; the belief then continues in belief-state mode.

**Lineage** (`mark_lineage`, `lineage_trace`): a marked support and the local edits of its members are tracked, so a
later step reports the mass on the marked hypotheses and their edits and whether the top hypothesis is one of them
(revision of the held belief) or a fresh proposal (re-reconstruction).
"""
import copy

import numpy as np
import torch
import torch.nn.functional as F

from src.underwater_benchmark import STEPS
from src.underwater_memory import estimate_offsets
from src.underwater_multimodal import SONAR_POSES
from src.underwater_sonar import RESOLUTION, SonarConfig
from src.underwater_sonar_memory import EVIDENCE_CLASSES, evidence_classes
from src.underwater_sonar_perception import coverage_map
from src.underwater_world_arbitration import (
    camera_features, sonar_features_of_ping, trivial_camera_score, trivial_sonar_score,
)
from src.underwater_world_sensors import (
    PIXELS, add_statics, camera_fit, camera_frame_log_ratio, camera_loglik, intensity_bins, sonar_loglik,
)

SOURCES = ("memory", "heads", "evidence", "closure", "library", "edits")
SPEEDS = np.arange(-3, 4)
MARGINS = np.arange(0, 11)
BOX = 64                        # side of a hypothesis's own evidence frame
BOX_ORIGIN = 22                 # where the shape's bounding-box top-left sits in that frame
MIN_AREA = 4
POSE_TIE = 1e-6                 # nats: information values this close to the best are ties (broken by the fixed order)
MAX_EXTENT = 40
SURFACE = (EVIDENCE_CLASSES.index("near"), EVIDENCE_CLASSES.index("echo"))   # observed surfaces read as these
FREE = (EVIDENCE_CLASSES.index("lit"),)
SONAR_EVIDENCE = tuple(EVIDENCE_CLASSES.index(c) for c in ("lit", "first", "near", "echo"))


# ----------------------------------------------------------------------------- binary morphology (no scipy)

def _neighbours(a, connectivity):
    p = np.pad(a, 1)
    out = [p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]
    if connectivity == 8:
        out += [p[:-2, :-2], p[:-2, 2:], p[2:, :-2], p[2:, 2:]]
    return out


def components(mask, connectivity=8):
    """(labels [H, W] int64, 0 off the mask, 1..k in row-major order of first pixel; k)."""
    mask = np.asarray(mask, dtype=bool)
    if not mask.any():
        return np.zeros(mask.shape, dtype=np.int64), 0
    labels = np.where(mask, np.arange(1, mask.size + 1).reshape(mask.shape), 0)
    while True:
        new = np.where(mask, np.maximum.reduce(_neighbours(labels, connectivity)), 0)
        if np.array_equal(new, labels):
            break
        labels = new
    values = labels[mask]
    first = {}
    for v in values:                       # row-major order of first appearance
        if v not in first:
            first[v] = len(first) + 1
    lookup = np.zeros(labels.max() + 1, dtype=np.int64)
    for v, k in first.items():
        lookup[v] = k
    return lookup[labels], len(first)


def largest_component(mask, connectivity=8):
    labels, k = components(mask, connectivity)
    if k == 0:
        return np.zeros_like(mask, dtype=bool)
    sizes = np.bincount(labels.ravel(), minlength=k + 1)[1:]
    return labels == int(np.argmax(sizes)) + 1          # ties: the first in row-major order


def dilate(mask, radius=1):
    mask = np.asarray(mask, dtype=bool)
    out = mask.copy()
    h, w = mask.shape
    for dr in range(-radius, radius + 1):
        for dc in range(-radius, radius + 1):
            shifted = np.zeros_like(mask)
            shifted[max(dr, 0):h + min(dr, 0), max(dc, 0):w + min(dc, 0)] = \
                mask[max(-dr, 0):h + min(-dr, 0), max(-dc, 0):w + min(-dc, 0)]
            out |= shifted
    return out


def fill_holes(mask):
    labels, k = components(~np.asarray(mask, dtype=bool), 4)
    border = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))) - {0}
    holes = (labels > 0) & ~np.isin(labels, list(border))
    return np.asarray(mask, dtype=bool) | holes


def perimeter(mask):
    m = np.pad(np.asarray(mask, dtype=bool), 1)
    return int((m[1:] != m[:-1]).sum() + (m[:, 1:] != m[:, :-1]).sum())


def convex_fill(mask):
    """A row-and-column closure: three rounds of filling each row's and each column's span between its first and last
    pixel. Contains the mask and lies within its convex hull; not the full hull."""
    mask = np.asarray(mask, dtype=bool)
    out = mask.copy()
    for _ in range(3):
        rows = out.any(1)
        for r in np.nonzero(rows)[0]:
            c = np.nonzero(out[r])[0]
            out[r, c[0]:c[-1] + 1] = True
        for c in np.nonzero(out.any(0))[0]:
            r = np.nonzero(out[:, c])[0]
            out[r[0]:r[-1] + 1, c] = True
    return out


def shift(image, dr, dc):
    """Image moved by (dr, dc) pixels with zero fill (no wrap-around)."""
    out = np.zeros_like(image)
    h, w = image.shape[:2]
    dr, dc = int(dr), int(dc)
    if abs(dr) >= h or abs(dc) >= w:
        return out
    out[max(dr, 0):h + min(dr, 0), max(dc, 0):w + min(dc, 0)] = image[max(-dr, 0):h + min(-dr, 0), max(-dc, 0):w + min(-dc, 0)]
    return out


def crop(mask):
    """(tight crop [h, w], top, left) of a non-empty mask."""
    rows, cols = np.nonzero(mask.any(1))[0], np.nonzero(mask.any(0))[0]
    return mask[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1].copy(), int(rows[0]), int(cols[0])


# ----------------------------------------------------------------------------- trajectories (per axis, exact rule)

def margin_log_prior(margins_observed):
    """log P(margin) over MARGINS from observed training margins (Laplace-smoothed counts)."""
    counts = np.bincount(np.clip(np.asarray(margins_observed, dtype=np.int64), 0, MARGINS[-1]),
                         minlength=len(MARGINS)).astype(np.float64) + 1.
    return np.log(counts / counts.sum())


def simulate_axis(p0, v, lo, hi, steps):
    """Positions [K, steps] of the motion rule: next = p + v, v reflected when p + v leaves [lo, hi]."""
    pos = np.zeros((len(p0), steps), dtype=np.int64)
    pos[:, 0] = p0
    v = v.copy()
    for t in range(1, steps):
        nxt = pos[:, t - 1] + v
        v = np.where((nxt < lo) | (nxt > hi), -v, v)
        pos[:, t] = pos[:, t - 1] + v
    return pos


_AXIS_TABLES = {}


def axis_table(extent, margin_lp, steps=STEPS):
    """Every distinct per-axis position sequence of an object of this extent, with its prior mass.

    Every (low margin, high margin, start, velocity) is enumerated: uniform start given the margins, uniform velocity in
    SPEEDS, margins from margin_lp. Identical sequences are merged with their masses summed. Cached per (extent,
    margin prior, steps). Returns (positions [U, steps] int64, log prior [U]).
    """
    margin_lp = np.asarray(margin_lp, dtype=np.float64)
    key = (int(extent), int(steps), margin_lp.tobytes())
    if key not in _AXIS_TABLES:
        starts, lows, highs, v, lp = [], [], [], [], []
        for lo in MARGINS:
            for hi in MARGINS:
                top = RESOLUTION - extent - hi
                if top < lo:
                    continue
                s = np.arange(lo, top + 1)
                base = margin_lp[lo] + margin_lp[hi] - np.log(len(s)) - np.log(len(SPEEDS))
                for speed in SPEEDS:
                    starts.append(s)
                    lows.append(np.full(len(s), lo))
                    highs.append(np.full(len(s), top))
                    v.append(np.full(len(s), speed))
                    lp.append(np.full(len(s), base))
        if not starts:
            _AXIS_TABLES[key] = (np.zeros((0, steps), dtype=np.int64), np.zeros(0))
        else:
            pos = simulate_axis(np.concatenate(starts), np.concatenate(v), np.concatenate(lows), np.concatenate(highs),
                                steps)
            unique, inverse = np.unique(pos, axis=0, return_inverse=True)
            total = np.full(len(unique), -np.inf)
            np.logaddexp.at(total, inverse.ravel(), np.concatenate(lp))
            _AXIS_TABLES[key] = (unique, total)
    return _AXIS_TABLES[key]


def axis_paths(extent, track, known, margin_lp, steps=STEPS, slack=1, max_paths=4):
    """Distinct per-axis position sequences consistent with a track.

    track [steps] int: the box position at the frames where `known` is True. Kept: mismatch (sum |position - track| on
    known frames) within `slack` of the best, at most max_paths by (mismatch, then prior mass). Returns (positions
    [J, steps], log prior [J], mismatch [J]).
    """
    pos, total = axis_table(extent, margin_lp, steps)
    if not len(pos):
        return pos, total, np.zeros(0, dtype=np.int64)
    known = np.asarray(known, dtype=bool)
    mismatch = np.abs(pos[:, known] - np.asarray(track)[known][None]).sum(1) if known.any() \
        else np.zeros(len(pos), dtype=np.int64)
    keep = np.nonzero(mismatch <= mismatch.min() + slack)[0]
    order = keep[np.lexsort((-total[keep], mismatch[keep]))][:max_paths]
    return pos[order], total[order], mismatch[order]


def unique_rows(matrix):
    """(first index of each distinct row [G], inverse [N]) of a boolean matrix [N, D], via packed bytes."""
    matrix = np.ascontiguousarray(np.asarray(matrix, dtype=bool))
    packed = np.ascontiguousarray(np.packbits(matrix.reshape(len(matrix), -1), axis=1))
    keys = packed.view(np.dtype((np.void, packed.shape[1]))).ravel()
    _, first, inverse = np.unique(keys, return_index=True, return_inverse=True)
    return first, inverse.ravel()


def trajectories(height, width, track, known, margin_lp, steps=STEPS, slack=1, max_paths=4):
    """2-D trajectories [J, steps, 2] (row, col of the box top-left) and their log priors, from per-axis paths."""
    rows, lr, _ = axis_paths(height, track[:, 0], known, margin_lp, steps, slack, max_paths)
    cols, lc, _ = axis_paths(width, track[:, 1], known, margin_lp, steps, slack, max_paths)
    if not len(rows) or not len(cols):
        return np.zeros((0, steps, 2), dtype=np.int64), np.zeros(0)
    r, c = np.meshgrid(np.arange(len(rows)), np.arange(len(cols)), indexing="ij")
    r, c = r.ravel(), c.ravel()
    return np.stack([rows[r], cols[c]], -1), lr[r] + lc[c]


# ----------------------------------------------------------------------------- occupancy of hypotheses

def place(mask, position, out=None):
    """Paint a crop at a box position into a [64, 64] image (clipped)."""
    out = np.zeros((RESOLUTION, RESOLUTION), dtype=bool) if out is None else out
    h, w = mask.shape
    r, c = int(position[0]), int(position[1])
    r0, c0, r1, c1 = max(r, 0), max(c, 0), min(r + h, RESOLUTION), min(c + w, RESOLUTION)
    if r0 < r1 and c0 < c1:
        out[r0:r1, c0:c1] |= mask[r0 - r:r1 - r, c0 - c:c1 - c]
    return out


def box_window(image, position):
    """[BOX, BOX] window of an image map in a box frame whose shape top-left is at `position` (zero outside)."""
    out = np.zeros((BOX, BOX) + image.shape[2:], dtype=image.dtype)
    r, c = int(position[0]) - BOX_ORIGIN, int(position[1]) - BOX_ORIGIN
    r0, c0, r1, c1 = max(r, 0), max(c, 0), min(r + BOX, RESOLUTION), min(c + BOX, RESOLUTION)
    if r0 < r1 and c0 < c1:
        out[r0 - r:r1 - r, c0 - c:c1 - c] = image[r0:r1, c0:c1]
    return out


def strip_step(masks, present):
    """Columns the camera's invalid strip moves per frame, from the last two present validity masks (public): the
    shift d in -4..4 whose np.roll best maps the earlier mask onto the later one (smallest |d| on ties); 0 with fewer
    than two present frames."""
    if len(present) < 2:
        return 0
    a, b = present[-2], present[-1]
    best, best_d = None, 0
    for d in sorted(range(-4, 5), key=abs):
        miss = int((np.roll(masks[a], d * (b - a), axis=1) != masks[b]).sum())
        if best is None or miss < best:
            best, best_d = miss, d
    return best_d


# ----------------------------------------------------------------------------- the observations of one sequence

class Observations:
    """Public inputs of one sequence. Nothing here is a latent field.

    frames [T, 64, 64, 3], masks [T, 64, 64] (a missing frame has an all-false mask); sonar features [T, 64, 64, 3] (the
    public sonar_features of each ping at its own pose; zero for a missing ping); sonar_present [T] bool; poses [T]
    pose names (src/underwater_multimodal.py SONAR_POSES). Derived, public: coverage [T, 64, 64] (each ping's pose's
    config-only coverage map), classes [T, 64, 64] (the frozen Stage 8.3 reader's classes; proposals only) and bins
    [T, 64, 64] (max-channel intensity bins; the sonar likelihood).
    """

    def __init__(self, frames, masks, features, sonar_present, poses, threshold, config=SonarConfig()):
        self.frames, self.masks = np.asarray(frames), np.asarray(masks, dtype=bool)
        self.features = np.array(features)
        self.sonar_present = np.asarray(sonar_present, dtype=bool)
        self.poses = list(poses)
        self.threshold, self.config = threshold, config
        self.camera_present = self.masks.reshape(len(self.masks), -1).any(1)
        self.maps = {name: coverage_map(SONAR_POSES[name], config) for name in SONAR_POSES}
        self.coverage = np.stack([self.maps[name] for name in self.poses])
        self.classes = np.zeros(self.masks.shape, dtype=np.int8)
        for name in sorted(set(self.poses)):
            at = np.array([pose == name for pose in self.poses])
            self.classes[at] = evidence_classes(self.features[at][..., 1], self.maps[name], threshold,
                                                SONAR_POSES[name])
        self.bins = intensity_bins(self.features)

    def set_ping(self, t, pose, features):
        """Put ping t, taken from `pose`, in place before it arrives (active perception chooses poses online)."""
        self.features[t] = features
        self.poses[t] = pose
        self.coverage[t] = self.maps[pose]
        self.classes[t] = evidence_classes(np.asarray(features)[None, ..., 1], self.maps[pose], self.threshold,
                                           SONAR_POSES[pose])[0]
        self.bins[t] = intensity_bins(np.asarray(features)[None])[0]


def predictive_log_score(lw_prev, increment):
    """log sum_k w_k exp(increment_k) with w the normalized exp(lw_prev): the held belief's predictive log score of the
    arriving evidence (tempered nats)."""
    w = np.exp(lw_prev - lw_prev.max())
    w /= w.sum()
    return np.log(np.sum(w * np.exp(increment - increment.max()))) + increment.max()


# ----------------------------------------------------------------------------- the belief engine

class Belief:
    """Weighted explicit world hypotheses of one sequence, updated step by step (see the module docstring)."""

    def __init__(self, sensors, calibration, mode=None):
        self.sensors = sensors                      # {"camera": CameraModel, "engines": {pose: SonarEngine},
        self.cal = calibration                      #  "tables": {pose: SonarTable}, "library": ShapeLibrary or None}
        self.mode = {"evidence": "full", "regenerate": True, "carry": True, "arbitration": "learned",
                     "sources": SOURCES, "fresh_inherit": "best", **(mode or {})}
        if self.mode["arbitration"] not in ("learned", "off", "trivial"):
            raise ValueError(f"unknown arbitration mode {self.mode['arbitration']}")
        if self.mode["fresh_inherit"] not in ("best", "worst"):
            raise ValueError(f"unknown fresh_inherit rule {self.mode['fresh_inherit']}")
        self.steps = STEPS
        self.shapes, self.shape_index = [], {}
        self.hyp_shape = np.zeros(0, dtype=np.int64)
        self.hyp_pos = np.zeros((0, STEPS, 2), dtype=np.int64)
        self.hyp_prior = np.zeros(0)
        self.hyp_birth = np.zeros(0, dtype=np.int64)
        self.hyp_inherit = np.zeros(0)
        self.hyp_lineage = np.zeros(0, dtype=bool)              # a marked support's members and their local edits
        self.marked_at = None                                   # the step at which the lineage was marked
        self.hyp_index = {}
        self.cam_stats = np.zeros((0, STEPS, len(sensors["camera"].sigmas), 6))
        self.cam_done = np.zeros((0, STEPS), dtype=bool)
        self.son_ll = np.zeros((0, STEPS))
        self.son_done = np.zeros((0, STEPS), dtype=bool)
        self.camera_frames, self.sonar_pings = [], []          # arrival order
        self.arrived_at = {}                                    # ("camera" | "sonar", t) -> step
        self.statics = {}
        self.matrices = {}
        self.step_index = -1
        self.evaluations = 0                                    # hypothesis-frame likelihood evaluations
        self.reliability = {}                                   # (sensor, t) -> weight in [0, 1] (default 1)
        self.arbitration_log = []                               # per arriving observation: features and scores
        self.tied_kept = 0                                      # hypotheses kept by the likelihood tie rule (last step)
        self.frozen_through = -1                                # belief_state: the last step folded into hyp_inherit
        self.history = []

    # ---------------------------------------------------------------- hypotheses

    def _shape_id(self, mask):
        crop_mask, _, _ = crop(mask)
        key = (crop_mask.shape, np.packbits(crop_mask).tobytes())
        if key not in self.shape_index:
            self.shape_index[key] = len(self.shapes)
            self.shapes.append(crop_mask)
        return self.shape_index[key]

    def shape_log_prior(self, mask):
        return -self.cal["beta"] * float(mask.sum()) - self.cal["gamma"] * float(perimeter(mask))

    def add(self, shape_masks, positions, traj_prior, parent=None, lineage=False):
        """Add hypotheses (crop masks [h, w], positions [T, 2], trajectory log prior). `parent`: the inherited term of a
        local edit (else the fresh-proposal rule: 0, or the worst held term under fresh_inherit "worst"); `lineage`: the
        parent's lineage flag. Returns new row indices."""
        rows = []
        for mask, pos, lp in zip(shape_masks, positions, traj_prior):
            if mask.sum() < MIN_AREA or max(mask.shape) > MAX_EXTENT:
                continue
            sid = self._shape_id(mask)
            key = (sid, np.asarray(pos, dtype=np.int64).tobytes())
            if key in self.hyp_index:
                continue
            self.hyp_index[key] = len(self.hyp_shape) + len(rows)
            rows.append((sid, pos, self.shape_log_prior(self.shapes[sid]) + lp))
        if not rows:
            return np.zeros(0, dtype=np.int64)
        n0, k = len(self.hyp_shape), len(rows)
        self.hyp_shape = np.concatenate([self.hyp_shape, [r[0] for r in rows]])
        self.hyp_pos = np.concatenate([self.hyp_pos, np.stack([r[1] for r in rows]).astype(np.int64)])
        self.hyp_prior = np.concatenate([self.hyp_prior, [r[2] for r in rows]])
        self.hyp_birth = np.concatenate([self.hyp_birth, np.full(k, self.step_index)])
        if parent is not None:
            inherit = parent
        elif self.mode["fresh_inherit"] == "worst" and n0:
            inherit = float(self.hyp_inherit.min())
        else:
            inherit = 0.
        self.hyp_inherit = np.concatenate([self.hyp_inherit, np.broadcast_to(inherit, (k,)).astype(np.float64)])
        self.hyp_lineage = np.concatenate([self.hyp_lineage, np.full(k, bool(lineage))])
        self.cam_stats = np.concatenate([self.cam_stats, np.zeros((k,) + self.cam_stats.shape[1:])])
        self.cam_done = np.concatenate([self.cam_done, np.zeros((k, STEPS), dtype=bool)])
        self.son_ll = np.concatenate([self.son_ll, np.zeros((k, STEPS))])
        self.son_done = np.concatenate([self.son_done, np.zeros((k, STEPS), dtype=bool)])
        return np.arange(n0, n0 + k)

    def keep(self, rows):
        rows = np.asarray(rows, dtype=np.int64)
        for name in ("hyp_shape", "hyp_pos", "hyp_prior", "hyp_birth", "hyp_inherit", "hyp_lineage", "cam_stats",
                     "cam_done", "son_ll", "son_done"):
            setattr(self, name, getattr(self, name)[rows])
        self.hyp_index = {(int(self.hyp_shape[i]), self.hyp_pos[i].tobytes()): i for i in range(len(rows))}

    def occupancy(self, rows, t):
        out = np.zeros((len(rows), RESOLUTION, RESOLUTION), dtype=bool)
        for k, n in enumerate(rows):
            place(self.shapes[self.hyp_shape[n]], self.hyp_pos[n, t], out[k])
        return out

    # ---------------------------------------------------------------- scoring

    def _score(self, rows, obs):
        """Fill the camera sums and sonar log-likelihoods of `rows` on every observation that counts for them."""
        rows = np.asarray(rows, dtype=np.int64)
        if not len(rows):
            return
        camera = self.sensors["camera"]
        for t in self.camera_frames:
            need = rows[~self.cam_done[rows, t] & self._counts(rows, "camera", t)]
            if len(need):
                occ = self.occupancy(need, t) & obs.masks[t][None]        # only valid pixels reach the camera
                first, inverse = unique_rows(occ)
                stats = camera.frame_stats(occ[first], obs.masks[t], obs.frames[t])
                self.cam_stats[need, t] = stats[inverse]
                self.cam_done[need, t] = True
                self.evaluations += len(need)
        for t in self.sonar_pings:
            need = rows[~self.son_done[rows, t] & self._counts(rows, "sonar", t)]
            if len(need):
                occ = self.occupancy(need, t)
                first, inverse = unique_rows(occ)
                engine = self.sensors["engines"][obs.poses[t]]
                codes = engine.regions(occ[first])
                self.son_ll[need, t] = sonar_loglik(codes, self.matrices[t])[inverse]
                self.son_done[need, t] = True
                self.evaluations += len(need)

    def _counts(self, rows, sensor, t, exclude=None):
        """Whether observation (sensor, t) counts for each row under the evidence mode (never if it is in `exclude`, a
        set of (sensor, t) keys)."""
        step = self.arrived_at[(sensor, t)]
        if exclude and (sensor, t) in exclude:
            return np.zeros(len(rows), dtype=bool)
        if self.mode["evidence"] == "current":
            return np.full(len(rows), step == self.step_index)
        if self.mode["evidence"] == "belief_state":                  # the past (frozen steps) is in hyp_inherit
            return np.full(len(rows), step == self.step_index and step > self.frozen_through)
        return np.ones(len(rows), dtype=bool)

    def step_keys(self, step):
        return {key for key, at in self.arrived_at.items() if at == step}

    def log_weights(self, obs, rows=None, exclude=None, reliability=None):
        """Unnormalized log weights of `rows` (default all) from the observations that count for them (`exclude`: a set
        of (sensor, t) keys left out). Each observation's terms are weighted by its reliability (`reliability`: a dict
        used instead of the belief's own, e.g. {} for every weight 1; the belief's own is never changed)."""
        reliability = self.reliability if reliability is None else reliability
        rows = np.arange(len(self.hyp_shape)) if rows is None else np.asarray(rows, dtype=np.int64)
        lw = self.hyp_prior[rows] + self.hyp_inherit[rows]
        if not len(rows):
            return lw
        if self.camera_frames:
            masks = np.stack([self._counts(rows, "camera", t, exclude) for t in self.camera_frames], 1)
            first, inverse = unique_rows(masks)
            cam_ll = np.zeros(len(rows))
            for g, pattern in enumerate(masks[first]):
                sel = np.nonzero(inverse == g)[0]
                total, statics = 0., None
                for t, on in zip(self.camera_frames, pattern):
                    r = reliability.get(("camera", t), 1.)
                    if not on or r <= 0:
                        continue
                    if not self.cam_done[rows[sel], t].all():
                        raise AssertionError("a counting camera frame is not scored")
                    total = total + r * self.cam_stats[rows[sel], t]
                    statics = add_statics(statics, {k: r * v for k, v in self.statics[t].items()})
                if statics is not None:
                    cam_ll[sel] = camera_loglik(total, statics, self.cal["floor"])[0]
            lw = lw + cam_ll / self.cal["tau_camera"]
        for t in self.sonar_pings:
            r = reliability.get(("sonar", t), 1.)
            on = self._counts(rows, "sonar", t, exclude)
            if (on & ~self.son_done[rows, t]).any():
                raise AssertionError("a counting ping is not scored")
            lw = lw + np.where(on, r * self.son_ll[rows, t], 0.) / self.cal["tau_sonar"]
        return lw

    def weights(self, obs):
        lw = self.log_weights(obs)
        if not len(lw):
            return lw
        w = np.exp(lw - lw.max())
        return w / w.sum()

    # ---------------------------------------------------------------- one step

    def observe(self, obs, arrivals, trunk=None):
        """Process one step. arrivals = [("camera" | "sonar", t), ...]; trunk = {"p": [T', 64, 64], "heads":
        [T', K, 64, 64] or None, "frame": the last frame the trunk has read, "camera_seen" and "sonar_seen": [T'] which
        frames the trunk pass was given} or None (no proposals this step).

        Order: register the arrivals; score the held hypotheses on them; arbitrate (each arrival's reliability, from
        public features and its fit under the best held hypothesis); propose and score new hypotheses; reweight; prune.
        Returns the step record: hypotheses kept, likelihood evaluations, and the discrepancy of the arriving evidence
        (surprise = the best single explanation's increment - the held belief's predictive log score, tempered nats;
        surprise_unweighted: the same with every reliability 1).
        """
        self.step_index += 1
        step = self.step_index
        arrived = []
        for sensor, t in arrivals:
            self.arrived_at[(sensor, t)] = step
            if sensor == "camera" and obs.camera_present[t]:
                arrived.append(((sensor, t), self.camera_frames[-1] if self.camera_frames else None))
                self.camera_frames.append(t)
                self.statics[t] = self.sensors["camera"].frame_statics(obs.frames[t], obs.masks[t])
            if sensor == "sonar" and obs.sonar_present[t]:
                arrived.append(((sensor, t), self.sonar_pings[-1] if self.sonar_pings else None))
                self.sonar_pings.append(t)
                engine = self.sensors["engines"][obs.poses[t]]
                table = self.sensors["tables"][obs.poses[t]]
                self.matrices[t] = table.ping_matrix(engine.band, obs.bins[t][None])[0]
        if not self.mode["carry"]:
            self.keep(np.zeros(0, dtype=np.int64))
        old = np.arange(len(self.hyp_shape))
        self._score(old, obs)
        new_keys = {key for key, _ in arrived}
        self._arbitrate(obs, old, arrived, new_keys)
        if trunk is not None and (self.mode["regenerate"] or not len(self.hyp_shape)):
            self._score(self.propose(obs, trunk), obs)
        record = {"step": step, "evaluations": int(self.evaluations), "old": int(len(old)),
                  "candidates": int(len(self.hyp_shape))}
        if len(self.hyp_shape):
            lw = self.log_weights(obs)
            lw_prev = self.log_weights(obs, exclude=new_keys)
            increment = lw - lw_prev
            if len(old):
                predictive = predictive_log_score(lw_prev[old], increment[old])
                record["predictive"] = float(predictive)
                record["surprise"] = float(increment.max() - predictive)
                record["surprise_old_support"] = float(increment[old].max() - predictive)
                if any(r != 1. for r in self.reliability.values()):
                    lw_u = self.log_weights(obs, reliability={})
                    prev_u = self.log_weights(obs, exclude=new_keys, reliability={})
                    increment_u = lw_u - prev_u
                    record["surprise_unweighted"] = float(increment_u.max()
                                                          - predictive_log_score(prev_u[old], increment_u[old]))
                else:
                    record["surprise_unweighted"] = record["surprise"]
            self._prune(lw)
            record["tied_kept"] = self.tied_kept
            if self.mode["evidence"] == "belief_state":
                self._freeze(obs)
        record["hypotheses"] = int(len(self.hyp_shape))
        self.history.append(record)
        return record

    def _freeze(self, obs):
        """Belief-state mode: fold every held hypothesis's evidence so far into its inherited term (best = 0)."""
        frozen = self.log_weights(obs) - self.hyp_prior
        self.hyp_inherit = frozen - frozen.max()
        self.frozen_through = self.step_index

    def inject(self, other, obs_other):
        """Replace the support by another belief's hypotheses, committed with their evidence under that belief as the
        inherited term (best = 0). Raw past observations are not used again: the belief continues in belief-state mode.
        The wrong-belief test (R6) and its agreeing counterfactual."""
        lw = other.log_weights(obs_other)
        self.shapes, self.shape_index = list(other.shapes), dict(other.shape_index)
        k = len(other.hyp_shape)
        self.hyp_shape, self.hyp_pos, self.hyp_prior = other.hyp_shape.copy(), other.hyp_pos.copy(), other.hyp_prior.copy()
        self.hyp_birth = np.full(k, self.step_index, dtype=np.int64)
        frozen = lw - other.hyp_prior
        self.hyp_inherit = frozen - frozen.max() if k else frozen
        self.cam_stats = np.zeros((k,) + self.cam_stats.shape[1:])
        self.cam_done = np.zeros((k, STEPS), dtype=bool)
        self.son_ll = np.zeros((k, STEPS))
        self.son_done = np.zeros((k, STEPS), dtype=bool)
        self.hyp_lineage = np.ones(k, dtype=bool)
        self.hyp_index = {(int(self.hyp_shape[i]), self.hyp_pos[i].tobytes()): i for i in range(k)}
        self.mode = {**self.mode, "evidence": "belief_state"}
        self.frozen_through = self.step_index                   # this belief's own raw observations never count again
        self.mark_lineage()

    def mark_lineage(self):
        """Mark the held support: a later `lineage_trace` follows these hypotheses and their local edits."""
        self.hyp_lineage = np.ones(len(self.hyp_shape), dtype=bool)
        self.marked_at = self.step_index

    def lineage_trace(self, obs):
        """After a mark: the posterior mass on the marked hypotheses ("held") and on them plus their local edits
        ("lineage"), and whether the top hypothesis (ties: the lowest row) is one of each."""
        if self.marked_at is None:
            raise ValueError("no lineage was marked")
        if not len(self.hyp_shape):
            return {"mass_held": 0., "mass_lineage": 0., "top_held": False, "top_lineage": False, "hypotheses": 0}
        w = self.weights(obs)
        held = self.hyp_birth <= self.marked_at
        top = int(np.argmax(w))
        return {"mass_held": float(w[held].sum()), "mass_lineage": float(w[self.hyp_lineage].sum()),
                "top_held": bool(held[top]), "top_lineage": bool(self.hyp_lineage[top]),
                "hypotheses": int(len(w))}

    def _arbitrate(self, obs, old, arrived, new_keys):
        """Reliability of each arriving observation (mode "learned": 1 - the reliability model's fault probability;
        "trivial": 1 - the trivial detector; "off": 1). Features are logged in every mode."""
        if not arrived:
            return
        best = None
        if len(old):
            lw = self.log_weights(obs, old, exclude=new_keys)
            best = int(old[int(np.argmax(lw))])
        model = self.sensors.get("reliability")
        for (sensor, t), previous in arrived:
            if sensor == "camera":
                fit = 0.
                if best is not None:
                    rest = [u for u in self.camera_frames if ("camera", u) not in new_keys
                            and self._counts(np.array([best]), "camera", u)[0]]
                    if rest:
                        statics = None
                        for u in rest:
                            statics = add_statics(statics, self.statics[u])
                        fit = camera_frame_log_ratio(self.cam_stats[best, rest].sum(0), statics,
                                                     self.cam_stats[best, t], self.statics[t], self.cal["floor"])
                features = camera_features(obs.frames, obs.masks, t, previous, fit)
                trivial = trivial_camera_score(obs.frames, obs.masks, t, previous)
            else:
                fit = 0.
                if best is not None:
                    engine = self.sensors["engines"][obs.poses[t]]
                    codes = engine.regions(self.occupancy([best], t))[0]
                    fit = self.sensors["tables"][obs.poses[t]].fit_z(engine.band, codes, obs.bins[t])
                features = sonar_features_of_ping(obs.features, obs.coverage[t], t, previous, fit)
                trivial = trivial_sonar_score(obs.features, obs.coverage[t], t)
            p_fault = model.fault_probability(sensor, features) if model is not None else None
            if self.mode["arbitration"] == "learned" and p_fault is not None:
                self.reliability[(sensor, t)] = 1. - p_fault
            elif self.mode["arbitration"] == "trivial":
                self.reliability[(sensor, t)] = 1. - trivial
            self.arbitration_log.append({"sensor": sensor, "t": int(t), "features": [float(v) for v in features],
                                         "p_fault": p_fault, "trivial": trivial})

    def likelihood_part(self, lw):
        """The evidence part of log weights (log weight - structural prior - inherited evidence)."""
        return lw - self.hyp_prior - self.hyp_inherit

    def _prune(self, lw):
        """Keep hypotheses within keep_nats of the best: the best max_hypotheses by weight, plus (exempt from that cap, at
        most tie_cap) every other one whose evidence part ties within tie_band with a kept hypothesis's. So completions
        the evidence cannot tell apart survive whatever their prior, and their mass is left to the prior (the design's
        likelihood tie rule; ROADMAP "Integrated Stages 9.3-9.8", item 5). Order: weight, then row (stable)."""
        best = lw.max()
        order = np.argsort(-lw, kind="stable")
        ranked = order[lw[order] >= best - self.cal["keep_nats"]]
        top, rest = ranked[:self.cal["max_hypotheses"]], ranked[self.cal["max_hypotheses"]:]
        ties = np.zeros(0, dtype=np.int64)
        if len(rest):
            ll = self.likelihood_part(lw)
            kept = np.sort(ll[top])
            at = np.searchsorted(kept, ll[rest])
            gap = np.minimum(np.abs(ll[rest] - kept[np.clip(at - 1, 0, len(kept) - 1)]),
                             np.abs(ll[rest] - kept[np.clip(at, 0, len(kept) - 1)]))
            ties = rest[gap <= self.cal["tie_band"]][:self.cal["tie_cap"]]
        self.tied_kept = int(len(ties))
        self.keep(np.sort(np.concatenate([top, ties])))

    # ---------------------------------------------------------------- outputs

    def occupancy_map(self, obs, t):
        """Posterior occupancy probability [64, 64] at frame t (0 where the belief holds no hypothesis)."""
        if not len(self.hyp_shape):
            return np.zeros((RESOLUTION, RESOLUTION))
        w = self.weights(obs)
        occ = self.occupancy(np.arange(len(w)), t).astype(np.float64)
        return np.tensordot(w, occ, 1)

    def occupancy_maps(self, obs):
        if not len(self.hyp_shape):
            return np.zeros((STEPS, RESOLUTION, RESOLUTION))
        w = self.weights(obs)
        rows = np.arange(len(w))
        return np.stack([np.tensordot(w, self.occupancy(rows, t).astype(np.float64), 1) for t in range(STEPS)])

    def top_rows(self, obs, count=None):
        """The `count` (default all) highest-weight rows and their renormalized weights (order: weight, then row); both
        empty when the belief holds no hypothesis."""
        lw = self.log_weights(obs)
        order = np.argsort(-lw, kind="stable")
        order = order if count is None else order[:count]
        if not len(order):
            return order, np.zeros(0)
        w = np.exp(lw[order] - lw[order].max())
        return order, w / w.sum()

    def fork(self):
        """An independent copy of the belief that shares the (read-only) sensors and calibration."""
        other = Belief.__new__(Belief)
        for name, value in self.__dict__.items():
            if name in ("sensors", "cal"):
                setattr(other, name, value)
            elif isinstance(value, np.ndarray):
                setattr(other, name, value.copy())
            elif isinstance(value, (dict, list)):
                setattr(other, name, copy.deepcopy(value))
            else:
                setattr(other, name, value)
        return other

    # ---------------------------------------------------------------- imagination (9.5)

    def camera_radiances(self, obs, rows):
        """Per hypothesis, the profiled radiances [N, 3 regressors, 3 channels] and blur index [N] on every counting
        camera frame (reliability-weighted, as in log_weights). None if no camera frame counts."""
        total, statics = 0., None
        for t in self.camera_frames:
            r = self.reliability.get(("camera", t), 1.)
            if r <= 0 or not self._counts(rows, "camera", t).all():
                continue
            total = total + r * self.cam_stats[rows, t]
            statics = add_statics(statics, {k: r * v for k, v in self.statics[t].items()})
        if statics is None or statics["n"] <= 0:
            return None, None
        ll, beta, _ = camera_fit(total, statics, self.cal["floor"])
        best = ll.argmax(1)
        return beta[np.arange(len(rows)), best], best

    def forecast(self, obs, frames, now, count=None, frozen=False):
        """The belief's predictive at frames after `now` (9.5), read from the hypotheses only: positions from each
        hypothesis's own trajectory (the motion rule, bounces included; `frozen`: held at `now`, the persistence
        control), the camera frame from its own profiled radiances and blur behind the strip extrapolated from the
        public masks up to `now`, and per pose the sonar bin distribution of its region codes. No observation after
        `now` is read. Returns {"occupancy" [F, 64, 64], "camera" [F, 64, 64, 3], "mask" [F, 64, 64], "sonar" {pose:
        [F, 64, 64, bins]}}, mixtures over the top `count` hypotheses (default all) at their current weights.

        An empty support (no hypothesis) predicts the empty scene, as occupancy_map does: occupancy 0, per pose the
        sonar bin distribution of an empty scene's region codes, and no camera prediction (zeros); the mask is still
        extrapolated from the public masks."""
        rows, w = self.top_rows(obs, count)
        empty = not len(rows)
        frames = list(frames)
        out = {"occupancy": np.zeros((len(frames), RESOLUTION, RESOLUTION)),
               "camera": np.zeros((len(frames), RESOLUTION, RESOLUTION, 3)),
               "mask": np.zeros((len(frames), RESOLUTION, RESOLUTION), dtype=bool), "sonar": {}}
        present = sorted(t for t in self.camera_frames if t <= now)     # frames that arrived, never the flags
        step = strip_step(obs.masks, present)
        beta, sigma = self.camera_radiances(obs, rows) if present and not empty else (None, None)
        camera = self.sensors["camera"]
        for i, t in enumerate(frames):
            if empty:
                occ, weight = np.zeros((1, RESOLUTION, RESOLUTION), dtype=bool), np.ones(1)
            else:
                occ, weight = self.occupancy(rows, now if frozen else t), w
            out["occupancy"][i] = np.tensordot(weight, occ.astype(np.float64), 1)
            if present:
                mask = np.roll(obs.masks[present[-1]], step * (t - present[-1]), axis=1)
                out["mask"][i] = mask
                if beta is not None:
                    o = torch.from_numpy((occ & mask[None]).astype(np.float64))
                    s = torch.from_numpy((~mask).astype(np.float64))
                    for g in np.unique(sigma):
                        sel = np.nonzero(sigma == g)[0]
                        op, opt = camera.ops[g], camera.ops_t[g]
                        xo = torch.matmul(torch.matmul(op, o[sel]), opt).numpy()            # [n, 64, 64]
                        xs = torch.matmul(torch.matmul(op, s), opt).numpy()
                        b = beta[sel]                                                       # [n, 3, 3]
                        pred = (xo[..., None] * b[:, None, None, 0] + (1 - xo - xs)[..., None] * b[:, None, None, 1]
                                + xs[None, ..., None] * b[:, None, None, 2])
                        out["camera"][i] += np.tensordot(w[sel], pred, 1)
            for pose, engine in self.sensors["engines"].items():
                table = self.sensors["tables"][pose]
                codes = engine.regions(occ).reshape(len(occ), -1).astype(np.int64)
                p = np.exp(table.log_p[engine.band.ravel()[None], codes])                  # [N, pixels, bins]
                out["sonar"].setdefault(pose, np.zeros((len(frames), RESOLUTION, RESOLUTION, p.shape[-1])))
                out["sonar"][pose][i] = np.tensordot(weight, p, 1).reshape(RESOLUTION, RESOLUTION, -1)
        return out

    # ---------------------------------------------------------------- active perception (9.7)

    def pose_information(self, obs, t, count):
        """Per pose, the expected information of a ping at frame t about the hypothesis: the pairwise Bhattacharyya
        lower bound on the mutual information (Kolchinsky and Tracey 2017) over the top `count` hypotheses,
        I = -sum_i w_i log sum_j w_j exp(-D_ij / tau_sonar), with D_ij the Bhattacharyya distance between the two
        hypotheses' predicted bin distributions (pixels independent given the regions, so D_ij is a pixel sum).
        Reads the hypotheses and the calibrated tables only. Returns {pose: nats}."""
        if not len(self.hyp_shape):
            return {pose: 0. for pose in self.sensors["engines"]}
        rows, w = self.top_rows(obs, count)
        occ = self.occupancy(rows, t)
        out = {}
        for pose, engine in self.sensors["engines"].items():
            distance = self.sensors["tables"][pose].bhattacharyya()                         # [bands, R, R]
            codes = engine.regions(occ).reshape(len(rows), -1).astype(np.int64)            # [K, pixels]
            band = engine.band.ravel()
            d = np.zeros((len(rows), len(rows)))
            for i in range(len(rows)):
                d[i] = distance[band[None], codes[i][None], codes].sum(1)
            out[pose] = float(-np.sum(w * np.log(np.exp(-d / self.cal["tau_sonar"]) @ w)))
        return out

    def choose_pose(self, obs, t, count, order):
        """The pose of the largest pose_information; values within POSE_TIE nats of the largest are ties, broken by
        `order` (a fixed public order). Returns (pose, information per pose)."""
        info = self.pose_information(obs, t, count)
        best = max(info.values())
        return next(pose for pose in order if info[pose] >= best - POSE_TIE), info

    # ---------------------------------------------------------------- proposals

    def evidence_track(self, trunk):
        """Estimated displacement of the object [T', 2] and anchored flags from the trunk's occupancy (7.7A rule)."""
        p = np.asarray(trunk["p"], dtype=np.float64)
        return estimate_offsets(p, np.ones(p.shape, dtype=bool))

    def proposal_keys(self):
        """The observations proposals may read: under "full" every one that arrived; under "current" and
        "belief_state" (also after an injection) only those of the current step, so raw observations that no longer
        count are never read (review finding 1)."""
        if self.mode["evidence"] == "full":
            return set(self.arrived_at)
        return {key for key, at in self.arrived_at.items() if at == self.step_index and at > self.frozen_through}

    def frame_evidence(self, obs, trunk, t, usable=None):
        """Per-pixel public evidence at frame t: (observed [64, 64], object [64, 64], free [64, 64]) booleans.

        Camera: valid pixels, called object where the trunk says p >= 0.5; the trunk pass must have seen that camera
        frame (asserted). Sonar: reader evidence classes; surfaces (near, echo) are object evidence where the trunk's
        p >= 0.25, lit is free evidence (the sonar gate reads the pass as it is: in the active protocols, a camera-only
        pass). Only observations in `usable` (default `proposal_keys()`) are read.
        """
        usable = self.proposal_keys() if usable is None else usable
        observed = np.zeros((RESOLUTION, RESOLUTION), dtype=bool)
        obj = np.zeros_like(observed)
        free = np.zeros_like(observed)
        p = trunk["p"][t] if t < len(trunk["p"]) else None
        if ("camera", t) in usable and t in self.camera_frames and p is not None:
            if not trunk["camera_seen"][t]:
                raise AssertionError(f"camera evidence at frame {t} read through a trunk pass that did not see it")
            v = obs.masks[t]
            observed |= v
            obj |= v & (p >= .5)
            free |= v & (p < .5)
        if ("sonar", t) in usable and t in self.sonar_pings:
            c = obs.classes[t]
            observed |= np.isin(c, SONAR_EVIDENCE)
            obj |= np.isin(c, SURFACE) & (p >= .25 if p is not None else True)
            free |= np.isin(c, FREE)
        return observed, obj, free

    def aligned_evidence(self, obs, trunk, positions, frames):
        """Evidence accumulated in a box frame that follows `positions` [T, 2]: counts [4, BOX, BOX] of
        (observed, object, free, trunk p)."""
        acc = np.zeros((4, BOX, BOX))
        for t in frames:
            observed, obj, free = self.frame_evidence(obs, trunk, t)
            maps = np.stack([observed, obj, free, trunk["p"][t] if t < len(trunk["p"]) else np.zeros_like(observed)],
                            -1).astype(np.float64)
            acc += np.moveaxis(box_window(maps, positions[t]), -1, 0)
        return acc

    def propose(self, obs, trunk):
        """New hypotheses from all evidence so far (see the module docstring). Returns the new rows."""
        t_now = int(trunk["frame"])
        p = np.asarray(trunk["p"][:t_now + 1], dtype=np.float64)
        offsets, anchored = estimate_offsets(p, np.ones(p.shape, dtype=bool))
        usable = self.proposal_keys()
        frames = sorted({t for sensor, t in usable if t <= t_now and
                         t in (self.camera_frames if sensor == "camera" else self.sonar_pings)})
        sources = self.mode["sources"]
        margin_lp = self.cal["margin_log_prior"]
        new_rows = []
        if "edits" in sources and len(self.hyp_shape):
            new_rows.extend(self._edits(obs, trunk, frames))     # leaders from the scored support, before additions

        def add_from_image(mask_image, t_ref):
            """A candidate shape given as an image mask at frame t_ref: enumerate its trajectories on the track."""
            mask_image = largest_component(mask_image)
            if mask_image.sum() < MIN_AREA:
                return
            m, top, left = crop(mask_image)
            if max(m.shape) > MAX_EXTENT:
                return
            known = anchored.copy()
            track = np.zeros((STEPS, 2), dtype=np.int64)
            ref = offsets[t_ref] if anchored[t_ref] else np.zeros(2, dtype=np.int64)
            track[:len(offsets)] = np.array([top, left])[None] + offsets - ref[None]
            known_full = np.zeros(STEPS, dtype=bool)
            known_full[:len(anchored)] = known
            pos, lp = trajectories(m.shape[0], m.shape[1], track, known_full, margin_lp,
                                   slack=self.cal["track_slack"], max_paths=self.cal["max_paths"])
            new_rows.extend(self.add([m] * len(pos), pos, lp))

        if anchored.any():
            # trunk memory: occupancy aligned on the estimated motion, at the current frame's position
            ref = offsets[t_now] if anchored[t_now] else offsets[np.nonzero(anchored)[0][-1]]
            canvas = np.zeros((RESOLUTION, RESOLUTION))
            count = 0
            for t in np.nonzero(anchored)[0]:
                move = ref - offsets[t]
                canvas += shift(p[t], move[0], move[1])
                count += 1
            canvas /= max(count, 1)
            t_ref = t_now if anchored[t_now] else int(np.nonzero(anchored)[0][-1])
            if "memory" in sources:
                for level in self.cal["memory_levels"]:
                    add_from_image(canvas >= level, t_ref)
            if "heads" in sources and trunk.get("heads") is not None:
                for k in range(trunk["heads"].shape[1]):
                    add_from_image(trunk["heads"][t_now, k] >= .5, t_now)
            if "evidence" in sources or "library" in sources:
                observed, obj, free = self._evidence_canvas(obs, trunk, offsets, anchored, ref, frames)
                base = largest_component(obj)
                if "evidence" in sources and base.sum() >= MIN_AREA:
                    add_from_image(base, t_ref)
                    if "closure" in sources:
                        add_from_image(fill_holes(base), t_ref)
                        hull = convex_fill(base)
                        add_from_image(base | (hull & ~free), t_ref)
                if "library" in sources and self.sensors.get("library") is not None and obj.any():
                    for shape_image in self._library_matches(obj, free):
                        add_from_image(shape_image, t_ref)
        return np.asarray(new_rows, dtype=np.int64)

    def _evidence_canvas(self, obs, trunk, offsets, anchored, ref, frames):
        observed = np.zeros((RESOLUTION, RESOLUTION))
        obj = np.zeros((RESOLUTION, RESOLUTION))
        free = np.zeros((RESOLUTION, RESOLUTION))
        for t in frames:
            if t >= len(anchored) or not anchored[t]:
                continue
            move = ref - offsets[t]
            o, b, f = self.frame_evidence(obs, trunk, t)
            observed += shift(o.astype(np.float64), move[0], move[1])
            obj += shift(b.astype(np.float64), move[0], move[1])
            free += shift(f.astype(np.float64), move[0], move[1])
        return observed > 0, (obj > 0) & (obj >= free), (free > obj)

    def _library_matches(self, obj, free, top=3):
        """Image masks of the best library placements against the signed evidence (+1 object, -1 free)."""
        library = self.sensors["library"]
        signed = torch.from_numpy(obj.astype(np.float32) - free.astype(np.float32))[None, None]
        kernels = torch.from_numpy(library.masks.astype(np.float32))[:, None]
        size = library.masks.shape[-1]
        scores = F.conv2d(F.pad(signed, (size - 1, size - 1, size - 1, size - 1)), kernels)[0]   # [L, H', W']
        flat = scores.reshape(len(kernels), -1)
        best, where = flat.max(1)
        order = torch.argsort(-best, stable=True)[:top]
        out = []
        width = scores.shape[-1]
        for k in order.tolist():
            r, c = divmod(int(where[k]), width)
            image = np.zeros((RESOLUTION + 2 * size, RESOLUTION + 2 * size), dtype=bool)
            image[r:r + size, c:c + size] = library.masks[k]
            out.append(image[size - 1:size - 1 + RESOLUTION, size - 1:size - 1 + RESOLUTION])
        return out

    def _edits(self, obs, trunk, frames, leaders=3, max_blobs=3):
        """Local edits of the leading hypotheses on their own trajectories."""
        lw = self.log_weights(obs)
        order = np.argsort(-lw, kind="stable")[:leaders]
        new_rows = []
        for n in order:
            mask = self.shapes[self.hyp_shape[n]]
            pos = self.hyp_pos[n]
            acc = self.aligned_evidence(obs, trunk, pos, frames)
            observed, obj, free = acc[0] > 0, (acc[1] > 0) & (acc[1] >= acc[2]), acc[2] > acc[1]
            shape = np.zeros((BOX, BOX), dtype=bool)
            h, w = mask.shape
            shape[BOX_ORIGIN:BOX_ORIGIN + h, BOX_ORIGIN:BOX_ORIGIN + w] = mask
            candidates = []
            unseen = ~observed
            labels, k = components(shape & unseen, 8)
            sizes = np.bincount(labels.ravel(), minlength=k + 1)[1:]
            for idx in np.argsort(-sizes, kind="stable")[:max_blobs]:
                candidates.append(shape & ~(labels == idx + 1))
            ring = dilate(shape, 2) & ~shape & unseen
            labels, k = components(ring, 8)
            sizes = np.bincount(labels.ravel(), minlength=k + 1)[1:]
            for idx in np.argsort(-sizes, kind="stable")[:max_blobs]:
                candidates.append(shape | (labels == idx + 1))
            candidates.append((shape | (obj & dilate(shape, 2))) & ~free)
            candidates.append(shape & ~free)
            for cand in candidates:
                cand = largest_component(cand)
                if cand.sum() < MIN_AREA or np.array_equal(cand, shape):
                    continue
                m, top, left = crop(cand)
                shift = np.array([top - BOX_ORIGIN, left - BOX_ORIGIN])
                inherit = None
                if self.mode["evidence"] == "belief_state":
                    inherit = self.hyp_inherit[n]                # the parent's frozen past (its current terms are rescored)
                new_rows.extend(self.add([m], [pos + shift[None]], [self._traj_prior(n)], parent=inherit,
                                         lineage=bool(self.hyp_lineage[n])))
        return new_rows

    def _traj_prior(self, n):
        mask = self.shapes[self.hyp_shape[n]]
        return self.hyp_prior[n] - self.shape_log_prior(mask)
