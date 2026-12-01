"""Stage 7.7B: generic structural completion of object parts not observed so far (shape-agnostic priors).

Stage 7.7A showed that object-centric memory answers hidden pixels whose object-relative point was seen
earlier. Stage 7.7B asks whether generic structural priors complete the rest: hidden pixels whose
object-relative point has not been observed so far. Every prior works on the memory's view of the current
image (the 7.7A ObjectMemory, imported unchanged). A cell observed at least once is known, with soft value
m = (object evidence + alpha) / (count + 2 alpha), the 7.7A memory prediction. Every other cell is unknown.
Unknown cells are always hidden, because visible pixels enter the memory before it predicts. No prior knows a
template, a size or a motion family.

Priors (features on unknown cells; no feature is capped inside the image):
- near (proximity): Chebyshev distance to the nearest known object cell
- smooth (smoothness): harmonic interpolation of the known soft values into the unknown cells (5-point
  Laplacian, zero flux across the image border), solved exactly
- convex (closure): Euclidean signed distance to the convex hull of the known object cells (positive inside)
Known object cells for near and convex: known cells with m >= EVIDENCE, without 8-connected components of
fewer than MIN_COMPONENT cells (isolated sensor-noise detections).

Every feature is mapped to a probability by the same calibration: an isotonic (monotone, pool-adjacent-violators)
fit on quantile bins of familiar validation data, so the priors differ only in the information their feature
carries, not in the flexibility of their calibration.

A frame is an evidence frame when the memory window holds at least one known cell with m >= EVIDENCE; the priors
answer only there.

Evaluator-only: `region_sums` (squared-error statistics per region of the 7.7A pixel categories).
"""
import numpy as np

from src.underwater_memory import ObjectMemory

EVIDENCE = .5       # a known cell is object evidence when its soft memory value is >= EVIDENCE
MIN_COMPONENT = 4   # smaller 8-connected groups of object cells are treated as sensor noise (near, convex)
NEAR_CLIP = 64      # no effective cap: in-image Chebyshev distances are <= 63; 64 means "no object cell"
HULL_CLIP = 91.     # no effective cap: in-image Euclidean distances are < 91; -91 means "no object cell"
CALIBRATION_BINS = 512   # at most this many quantile bins for the isotonic calibration
PRIORS = ("near", "smooth", "convex")
REGION_NAMES = ("memory", "predictive", "never_seen", "far")


# ----------------------------------------------------------------------------- object cells and proximity

def _neighbourhood(mask_or_values, combine, fill):
    """Combine every cell with its 8 neighbours (3x3 window), padding outside the image with `fill`."""
    padded = np.pad(mask_or_values, 1, constant_values=fill)
    height, width = mask_or_values.shape
    out = mask_or_values.copy()
    for dr in range(3):
        for dc in range(3):
            out = combine(out, padded[dr:dr + height, dc:dc + width])
    return out


def component_sizes(cells):
    """Size of the 8-connected component of every cell (0 where `cells` is False)."""
    big = cells.size
    labels = np.where(cells, np.arange(big).reshape(cells.shape), big)
    while True:
        new = np.where(cells, _neighbourhood(labels, np.minimum, big), big)
        if np.array_equal(new, labels):
            break
        labels = new
    sizes = np.zeros(cells.shape, dtype=int)
    if cells.any():
        _, inverse, counts = np.unique(labels[cells], return_inverse=True, return_counts=True)
        sizes[cells] = counts[inverse.reshape(-1)]
    return sizes


def object_cells(values, known):
    """Known cells with soft value >= EVIDENCE, minus 8-connected components smaller than MIN_COMPONENT."""
    cells = known & (values >= EVIDENCE)
    return cells & (component_sizes(cells) >= MIN_COMPONENT)


def chebyshev_distance(cells, clip=NEAR_CLIP):
    """Chebyshev distance of every pixel to the nearest cell; distances >= clip (or no cell at all) give clip."""
    distance = np.full(cells.shape, float(clip))
    distance[cells] = 0.
    reached = cells.copy()
    for step in range(1, clip):
        if reached.all() or not reached.any():
            break
        grown = _neighbourhood(reached, np.logical_or, False)
        distance[grown & ~reached] = step
        reached = grown
    return distance


# ----------------------------------------------------------------------------- closure

def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def convex_hull(points):
    """Convex hull vertices [k, 2] of integer points [n, 2] (Andrew's monotone chain).

    Vertices are ordered so that the interior lies on the positive side of every edge in `_cross`; collinear
    points are dropped, so a degenerate set gives one or two vertices.
    """
    pts = sorted(set(map(tuple, np.asarray(points, dtype=int).tolist())))
    if len(pts) <= 2:
        return np.array(pts, dtype=float).reshape(-1, 2)
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.array(lower[:-1] + upper[:-1], dtype=float)


def _segment_distance(q, a, b):
    """Euclidean distance of points q [n, 2] to the segments a[k] -> b[k]: [n, k]."""
    e = b - a
    length2 = np.maximum((e * e).sum(1), 1e-12)
    t = np.clip(((q[:, None, :] - a[None]) * e[None]).sum(2) / length2[None], 0., 1.)
    nearest = a[None] + t[:, :, None] * e[None]
    return np.hypot(q[:, None, 0] - nearest[:, :, 0], q[:, None, 1] - nearest[:, :, 1])


def hull_signed_distance(vertices, points, clip=HULL_CLIP):
    """Euclidean signed distance of points [n, 2] to the hull (positive inside), clipped to [-clip, clip].

    Inside a hull with three or more vertices: the distance to the boundary, i.e. the minimum over edges of the
    distance to the edge's line. Outside (any number of vertices): minus the distance to the nearest edge
    segment, vertex or point. No vertices: -clip.
    """
    q = np.asarray(points, dtype=float).reshape(-1, 2)
    if len(vertices) == 0:
        return np.full(len(q), -float(clip))
    if len(vertices) <= 2:
        a = vertices
        b = vertices[::-1] if len(vertices) == 2 else vertices
        d = -_segment_distance(q, a[:1], b[:1])[:, 0]
    else:
        a = vertices
        b = np.roll(vertices, -1, axis=0)
        e = b - a
        cross = e[None, :, 0] * (q[:, None, 1] - a[None, :, 1]) - e[None, :, 1] * (q[:, None, 0] - a[None, :, 0])
        inside = (cross / np.hypot(e[:, 0], e[:, 1])[None]).min(1)
        d = np.where(inside >= 0, inside, -_segment_distance(q, a, b).min(1))
    return np.clip(d, -clip, clip)


# ----------------------------------------------------------------------------- smoothness

def _neighbour_count(shape):
    """Number of in-image 4-neighbours of every cell (zero flux across the image border)."""
    height, width = shape
    rows = (np.arange(height) > 0).astype(float) + (np.arange(height) < height - 1)
    cols = (np.arange(width) > 0).astype(float) + (np.arange(width) < width - 1)
    return rows[:, None] + cols[None, :]


def unknown_components_touch_known(known):
    """True when every 4-connected component of unknown cells touches a known cell, for every image [B, H, W]."""
    unknown = ~known
    reached = np.zeros_like(unknown)
    frontier = known
    while True:
        padded = np.pad(frontier, ((0, 0), (1, 1), (1, 1)))
        near = padded[:, :-2, 1:-1] | padded[:, 2:, 1:-1] | padded[:, 1:-1, :-2] | padded[:, 1:-1, 2:]
        new = unknown & near & ~reached
        if not new.any():
            break
        reached |= new
        frontier = new
    return bool((reached == unknown).all())


def harmonic_fill(values, known, chunk=64):
    """Exact harmonic interpolation of `values` from the known cells into the unknown cells, for images [B, H, W].

    Every unknown cell x satisfies deg(x) h(x) = sum of h over its in-image 4-neighbours (zero flux across the
    image border); known cells keep their values. Each image's system is cropped to the columns of its unknown
    cells plus one column on each side, with horizontal coupling only between image-adjacent columns (so a
    strip that wraps around the image edge is handled), and solved exactly by block-tridiagonal elimination over
    rows (one batched np.linalg.solve per row block). Raises if an unknown component touches no known cell.
    """
    values = np.asarray(values, dtype=np.float64)
    known = np.asarray(known, dtype=bool)
    if not unknown_components_touch_known(known):
        raise ValueError("an unknown component touches no known cell; the harmonic problem is not determined")
    out = np.where(known, values, 0.)
    todo = [b for b in range(len(values)) if not known[b].all()]
    for start in range(0, len(todo), chunk):
        part = todo[start:start + chunk]
        out[part] = _harmonic_block(values[part], known[part])
    return out


def _harmonic_block(values, known):
    batch, height, width = values.shape
    unknown = ~known
    crops = []
    for b in range(batch):
        cols = np.nonzero(unknown[b].any(0))[0]
        need = np.unique(np.concatenate([cols - 1, cols, cols + 1]))
        crops.append(need[(need >= 0) & (need < width)])
    size = max(len(c) for c in crops)
    col = np.full((batch, size), -1)
    for b, c in enumerate(crops):
        col[b, :len(c)] = c
    real = col >= 0
    safe = np.where(real, col, 0)
    gather = (np.arange(batch)[:, None, None], np.arange(height)[None, :, None], safe[:, None, :])
    sub_unknown = unknown[gather] & real[:, None, :]
    sub_values = np.where(real[:, None, :] & ~sub_unknown, values[gather], 0.)
    adjacent = real[:, :-1] & real[:, 1:] & (col[:, 1:] == col[:, :-1] + 1)        # crop columns k, k+1 touch
    degree = _neighbour_count((height, width))
    diagonal_index = np.arange(size)
    solved_c, solved_d = [], []
    previous_c = previous_d = None
    for i in range(height):
        u = sub_unknown[:, i]                                                     # [batch, size]
        matrix = np.zeros((batch, size, size))
        matrix[:, diagonal_index, diagonal_index] = np.where(u, degree[i][safe], 1.)
        matrix[:, diagonal_index[:-1], diagonal_index[1:]] = np.where(u[:, :-1] & adjacent, -1., 0.)
        matrix[:, diagonal_index[1:], diagonal_index[:-1]] = np.where(u[:, 1:] & adjacent, -1., 0.)
        rhs = np.where(u, 0., sub_values[:, i])
        up = np.where(u, -1., 0.) if i > 0 else np.zeros_like(rhs)                 # coupling to row i - 1
        down = np.where(u, -1., 0.) if i < height - 1 else np.zeros_like(rhs)     # coupling to row i + 1
        if i > 0:
            matrix = matrix - up[:, :, None] * previous_c
            rhs = rhs - up * previous_d
        right = np.zeros((batch, size, size + 1))
        right[:, diagonal_index, diagonal_index] = down
        right[:, :, size] = rhs
        solution = np.linalg.solve(matrix, right)
        previous_c, previous_d = solution[:, :, :size], solution[:, :, size]
        solved_c.append(previous_c)
        solved_d.append(previous_d)
    x = np.zeros((batch, height, size))
    x[:, height - 1] = solved_d[height - 1]
    for i in range(height - 2, -1, -1):
        x[:, i] = solved_d[i] - np.einsum("bjk,bk->bj", solved_c[i], x[:, i + 1])
    out = np.where(known, values, 0.)
    for b in range(batch):
        r, k = np.nonzero(sub_unknown[b])
        out[b, r, col[b, k]] = x[b, r, k]
    return out


# ----------------------------------------------------------------------------- features of one sequence

def completion_features(p, masks, offsets, anchored, alpha):
    """Causal prior features of one sequence (frame t uses frames 0..t only).

    p [T, H, W]: visible-object probabilities (or the true visible occupancy for the privileged control);
    masks [T, H, W]; offsets [T, 2]; anchored [T]. The memory is updated exactly as in 7.7A memory_predictions
    (anchored frames only). Returns a dict:
      unknown [T, H, W]: cells never observed so far (memory count 0) in evidence frames; the priors answer
        exactly these pixels (always hidden)
      evidence [T]: frames whose memory window holds a known cell with soft value >= EVIDENCE
      near, smooth, convex [T, H, W]: prior features on unknown pixels (0 elsewhere)
    """
    steps, height, width = p.shape
    memory = ObjectMemory(width)
    unknown = np.zeros(p.shape, dtype=bool)
    evidence = np.zeros(steps, dtype=bool)
    features = {name: np.zeros(p.shape) for name in PRIORS}
    windows = []
    for t in range(steps):
        if not anchored[t]:
            continue
        memory.update(p[t], masks[t], offsets[t])
        obj, count = memory.evidence(offsets[t])
        known = count >= 1
        values = np.where(known, (obj + alpha) / (count + 2 * alpha), 0.)
        if not (known & (values >= EVIDENCE)).any():
            continue
        evidence[t] = True
        unknown[t] = ~known
        if (unknown[t] & masks[t]).any():
            raise AssertionError("a visible pixel is unknown to the memory")
        cells = object_cells(values, known)
        features["near"][t] = np.where(unknown[t], chebyshev_distance(cells), 0.)
        vertices = convex_hull(np.argwhere(cells))
        rows, cols = np.nonzero(unknown[t])
        features["convex"][t][rows, cols] = hull_signed_distance(vertices, np.stack([rows, cols], 1))
        windows.append((t, values, known))
    if windows:
        fields = harmonic_fill(np.stack([w[1] for w in windows]), np.stack([w[2] for w in windows]))
        for (t, _, _), field in zip(windows, fields):
            features["smooth"][t] = np.where(unknown[t], field, 0.)
    return {"unknown": unknown, "evidence": evidence, **features}


def prior_input(name, feature):
    """The calibration input, oriented so that larger values mean 'more likely object' by design."""
    return -feature if name == "near" else feature


def _pool_adjacent_violators(rates, weights):
    """Weighted least-squares non-decreasing fit to a sequence of rates (pool-adjacent-violators)."""
    blocks = []
    for rate, weight in zip(rates, weights):
        blocks.append([float(rate), float(weight), 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            r2, w2, n2 = blocks.pop()
            r1, w1, n1 = blocks.pop()
            blocks.append([(r1 * w1 + r2 * w2) / (w1 + w2), w1 + w2, n1 + n2])
    return np.repeat([b[0] for b in blocks], [b[2] for b in blocks])


def _bin_index(x, edges):
    return np.clip(np.searchsorted(edges, x, side="right") - 1, 0, len(edges) - 1)


def fit_isotonic(x, y, max_bins=CALIBRATION_BINS):
    """Isotonic calibration: bins start at up to max_bins data quantiles of x (each bin holds at least one
    pixel), bin object rates are made non-decreasing by pool-adjacent-violators (weights = pixel counts).
    Returns {"edges": bin starts, "values": probabilities}; below the first start, the first bin applies."""
    x = np.asarray(x, dtype=np.float64)
    edges = np.unique(np.quantile(x, np.linspace(0, 1, max_bins + 1), method="lower"))
    index = _bin_index(x, edges)
    counts = np.bincount(index, minlength=len(edges))
    rates = np.bincount(index, weights=np.asarray(y, dtype=np.float64), minlength=len(edges)) / counts
    return {"edges": [float(e) for e in edges], "values": [float(v) for v in _pool_adjacent_violators(rates, counts)]}


def isotonic_probability(x, calibration):
    return np.asarray(calibration["values"])[_bin_index(np.asarray(x, dtype=np.float64), np.asarray(calibration["edges"]))]


def prior_probability(name, feature, calibration):
    return isotonic_probability(prior_input(name, np.asarray(feature, dtype=np.float64)), calibration)


# ----------------------------------------------------------------------------- evaluation (evaluator-only)

def region_masks(categories, masks):
    """Evaluator regions [4, T, H, W]: categories 2, 3, 4 and 'far' (hidden pixels outside the dilated box)."""
    return np.stack([categories == 2, categories == 3, categories == 4, (categories == 0) & ~masks])


def region_sums(prob, truth, regions):
    """Squared-error sufficient statistics [4 regions, 6 stats].

    Stats: object pixels, background pixels, squared error on object pixels, squared error on background pixels,
    object pixels with p >= .5, background pixels with p >= .5.
    """
    out = np.zeros((len(regions), 6))
    squared = (prob - truth) ** 2
    detected = prob >= .5
    for i, region in enumerate(regions):
        obj = region & truth
        bg = region & ~truth
        out[i] = [obj.sum(), bg.sum(), squared[obj].sum(), squared[bg].sum(), detected[obj].sum(), detected[bg].sum()]
    return out
