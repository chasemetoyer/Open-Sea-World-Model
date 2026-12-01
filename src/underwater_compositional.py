"""Stage 7.7C: Bayesian inference over shape and position with a library of composed shapes.

Analysis-by-synthesis on the Stage 7.7A memory window. With soft memory values m on known cells, the evidence weight
of a known cell is W(u) = logit(clip(m(u), EPS, 1 - EPS)); unknown cells weigh 0. Up to a constant, the
log-likelihood of library shape s placed with its canvas at p is sum_u S_s(u - p) W(u). The prior is uniform over
library shapes and, for each shape, uniform over the positions that keep it inside the image. The posterior over
(shape, position) at temperature tau is softmax(score / tau + log prior); the predictive occupancy of a cell is the
posterior mass of the hypotheses that cover it.

Placements are restricted to canvases that cover the bounding box of the noise-filtered object cells (Stage 7.7B
`object_cells`): a modelling assumption that the object covers every filtered object cell. When no canvas covers it,
every canvas position is searched (the frame is counted as "relaxed"). The shape grammar is in
src/underwater_grammar.py.
"""
import numpy as np

from src.underwater_completion import harmonic_fill, object_cells
from src.underwater_grammar import CANVAS, RESOLUTION
from src.underwater_memory import ObjectMemory

EPS = .05              # likelihood noise floor: memory values are clipped to [EPS, 1 - EPS]
TAU_GRID = (1., 2., 4., 8., 16., 32., 64., 128.)


# ----------------------------------------------------------------------------- Bayesian shape inference

class ShapeLibrary:
    """A set of CANVAS x CANVAS shapes with the quantities inference needs."""

    def __init__(self, masks):
        masks = np.asarray(masks, dtype=bool)
        if masks.shape[1:] != (CANVAS, CANVAS) or not masks.reshape(len(masks), -1).any(1).all():
            raise ValueError("library shapes must be non-empty CANVAS x CANVAS masks")
        self.masks = masks
        self.flat = masks.reshape(len(masks), -1).astype(np.float64)
        rows, cols = masks.any(2), masks.any(1)
        self.r0, self.c0 = rows.argmax(1), cols.argmax(1)
        self.r1 = CANVAS - 1 - rows[:, ::-1].argmax(1)
        self.c1 = CANVAS - 1 - cols[:, ::-1].argmax(1)
        height, width = self.r1 - self.r0 + 1, self.c1 - self.c0 + 1
        self.log_prior = -np.log((RESOLUTION - height + 1.) * (RESOLUTION - width + 1.))   # uniform in-image position

    def __len__(self):
        return len(self.masks)


def placement_grid(cells):
    """Canvas top-left rows and columns to search: canvases covering the bounding box of `cells`, or every canvas
    position when none covers it. Returns (row_start, rows, col_start, cols, relaxed)."""
    rr, cc = np.nonzero(cells)
    r0, r1, c0, c1 = rr.min(), rr.max(), cc.min(), cc.max()
    if r1 - r0 + 1 <= CANVAS and c1 - c0 + 1 <= CANVAS:
        return r1 - CANVAS + 1, r0 - r1 + CANVAS, c1 - CANVAS + 1, c0 - c1 + CANVAS, False
    return -(CANVAS - 1), RESOLUTION + CANVAS - 1, -(CANVAS - 1), RESOLUTION + CANVAS - 1, True


def _posterior_predictive(library, weights, grid, taus):
    row_start, rows, col_start, cols, _ = grid
    pad = CANVAS - 1
    padded = np.pad(weights, pad)
    windows = np.lib.stride_tricks.sliding_window_view(padded, (CANVAS, CANVAS))
    windows = windows[row_start + pad:row_start + pad + rows, col_start + pad:col_start + pad + cols]
    patches = windows.reshape(rows * cols, CANVAS * CANVAS)                         # [P, 400]
    scores = library.flat @ patches.T                                               # [N, P]
    pr = (row_start + np.arange(rows))[:, None]
    pc = (col_start + np.arange(cols))[None, :]
    valid = ((pr[None] + library.r0[:, None, None] >= 0) & (pr[None] + library.r1[:, None, None] <= RESOLUTION - 1)
             & (pc[None] + library.c0[:, None, None] >= 0) & (pc[None] + library.c1[:, None, None] <= RESOLUTION - 1))
    valid = valid.reshape(len(library), rows * cols)
    if not valid.any():
        return None
    out = np.zeros((len(taus), RESOLUTION, RESOLUTION))
    for k, tau in enumerate(taus):
        logits = np.where(valid, scores / tau + library.log_prior[:, None], -np.inf)
        post = np.exp(logits - logits.max())
        post /= post.sum()
        contribution = (library.flat.T @ post).reshape(CANVAS, CANVAS, rows, cols)  # [400, P] -> per canvas cell
        canvas = np.zeros((RESOLUTION + 2 * pad, RESOLUTION + 2 * pad))
        for dr in range(CANVAS):
            for dc in range(CANVAS):
                canvas[row_start + pad + dr:row_start + pad + dr + rows,
                       col_start + pad + dc:col_start + pad + dc + cols] += contribution[dr, dc]
        out[k] = canvas[pad:pad + RESOLUTION, pad:pad + RESOLUTION]
    return out


def library_predictive(library, weights, cells, taus):
    """Predictive occupancy [len(taus), H, W] from evidence weights [H, W] and noise-filtered object cells.

    Returns (predictive or None, relaxed). Falls back to every canvas position when no covering canvas yields a
    valid in-image hypothesis.
    """
    grid = placement_grid(cells)
    out = _posterior_predictive(library, weights, grid, taus)
    if out is None and not grid[4]:
        grid = placement_grid(np.ones_like(cells))
        out = _posterior_predictive(library, weights, grid, taus)
    return out, bool(grid[4])


def evidence_weights(values, known):
    clipped = np.clip(values, EPS, 1 - EPS)
    return np.where(known, np.log(clipped / (1 - clipped)), 0.)


# ----------------------------------------------------------------------------- features of one sequence

def compositional_features(p, masks, offsets, anchored, alpha, libraries):
    """Causal features of one sequence (frame t uses frames 0..t only).

    p [T, H, W]: visible-object probabilities (or true visible occupancy); masks; offsets [T, 2]; anchored [T].
    libraries: {name: (ShapeLibrary, taus)}. The memory is updated exactly as in Stage 7.7A memory_predictions.
    Returns a dict:
      answer [T]: frames whose memory window holds a noise-filtered object cell (every completion predictor
        answers exactly there)
      unknown [T, H, W]: never-observed cells of answer frames (the shared answer mask; always hidden)
      smooth [T, H, W]: harmonic interpolation of the known soft values (Stage 7.7B), on unknown cells
      <name> [len(taus), T, H, W]: library predictive occupancy on unknown cells
      relaxed_<name> [T]: answer frames searched over every canvas position
    """
    steps, height, width = p.shape
    memory = ObjectMemory(width)
    answer = np.zeros(steps, dtype=bool)
    unknown = np.zeros(p.shape, dtype=bool)
    out = {name: np.zeros((len(taus),) + p.shape) for name, (_, taus) in libraries.items()}
    relaxed = {name: np.zeros(steps, dtype=bool) for name in libraries}
    smooth = np.zeros(p.shape)
    windows = []
    for t in range(steps):
        if not anchored[t]:
            continue
        memory.update(p[t], masks[t], offsets[t])
        obj, count = memory.evidence(offsets[t])
        known = count >= 1
        values = np.where(known, (obj + alpha) / (count + 2 * alpha), 0.)
        cells = object_cells(values, known)
        if not cells.any():
            continue
        answer[t] = True
        unknown[t] = ~known
        if (unknown[t] & masks[t]).any():
            raise AssertionError("a visible pixel is unknown to the memory")
        weights = evidence_weights(values, known)
        for name, (library, taus) in libraries.items():
            predictive, relaxed[name][t] = library_predictive(library, weights, cells, taus)
            if predictive is None:
                raise AssertionError("no in-image hypothesis exists")
            out[name][:, t] = np.where(unknown[t], predictive, 0.)
        windows.append((t, values, known))
    if windows:
        fields = harmonic_fill(np.stack([w[1] for w in windows]), np.stack([w[2] for w in windows]))
        for (t, _, _), field in zip(windows, fields):
            smooth[t] = np.where(unknown[t], field, 0.)
    return {"answer": answer, "unknown": unknown, "smooth": smooth, **out,
            **{f"relaxed_{name}": flags for name, flags in relaxed.items()}}


def best_iou(library, template):
    """Largest IoU of a CANVAS x CANVAS template with any library shape over every relative translation."""
    template = np.asarray(template, dtype=bool)
    padded = np.pad(template.astype(np.float64), CANVAS - 1)
    windows = np.lib.stride_tricks.sliding_window_view(padded, (CANVAS, CANVAS)).reshape(-1, CANVAS * CANVAS)
    overlap = library.flat @ windows.T                                              # [N, offsets]
    union = library.flat.sum(1)[:, None] + template.sum() - overlap
    return float((overlap / union).max())
