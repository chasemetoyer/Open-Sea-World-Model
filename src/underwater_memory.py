"""Stage 7.7A: object-centric memory for one rigid, translating object (no shape prior).

Stage 7.7A asks how much hidden-region reconstruction of unfamiliar objects is solved
by remembering what was already seen. The memory assumes only that the object is rigid
and translates. It assumes nothing about shape, size, motion family or speed. Every
visible pixel is evidence about the object-relative location under it: either the
object is there or it is not. A visible background pixel says "no object at this
object-relative location".

Inputs per sequence:
- visible-object probabilities p[T, H, W] from a shape-agnostic perception (values
  on invalid pixels are ignored)
- validity masks V[T, H, W]
- integer offsets of the object frame relative to the image: the true top-left
  positions (oracle motion), or a causal estimate from `estimate_offsets`

The memory never sees occupancy, positions or templates unless the caller passes the
true positions as offsets (the privileged oracle-motion control).

Evaluator-only: `pixel_categories` labels pixels near the object as perception (1),
memory (2), predictive imagination (3) or structural completion (4).
"""
import numpy as np

CANVAS = 192    # object-frame canvas side
ORIGIN = 64     # canvas index of object-relative coordinate 0 (offsets must lie in [-64, 64])
MAX_SHIFT = 4   # largest per-frame displacement searched on each axis (Stage 7 objects move at most 3 px per frame)
TIE_BREAK = 1e-3  # small preference for keeping the previous displacement (constant velocity)
DETECT = .5     # a visible pixel counts as "object" for motion estimation and anchoring when p >= DETECT
MIN_ANCHOR_PIXELS = 1  # the object frame is anchored at the first frame with at least this many detected object pixels


class ObjectMemory:
    """Evidence in object coordinates, accumulated over visible pixels.

    obj[u]: sum of p (soft object evidence, used for predictions).
    count[u]: exact number of observations (an integer count, so float rounding of p cannot drop a location).
    detected[u]: number of observations with p >= DETECT (used only to score candidate offsets).
    """

    def __init__(self, resolution=64):
        self.resolution = resolution
        self.obj = np.zeros((CANVAS, CANVAS))
        self.count = np.zeros((CANVAS, CANVAS))
        self.detected = np.zeros((CANVAS, CANVAS))

    def _window(self, array, offset):
        r, c = int(offset[0]), int(offset[1])
        if not (-ORIGIN <= r <= ORIGIN and -ORIGIN <= c <= ORIGIN):
            raise ValueError(f"offset {offset} outside the memory canvas")
        return array[ORIGIN - r:ORIGIN - r + self.resolution, ORIGIN - c:ORIGIN - c + self.resolution]

    def update(self, p, valid, offset):
        """Add one frame's visible evidence at the given object offset."""
        p = np.asarray(p, dtype=np.float64)
        self._window(self.obj, offset)[...] += np.where(valid, p, 0.)
        self._window(self.count, offset)[...] += valid
        self._window(self.detected, offset)[...] += valid & (p >= DETECT)

    def evidence(self, offset):
        """Soft object evidence and exact observation count of the object-relative location under every pixel."""
        return self._window(self.obj, offset), self._window(self.count, offset)

    def predict(self, p, valid, offset, fallback, alpha, min_count=1.):
        """Visible pixels: current perception. Hidden pixels with >= min_count observations: smoothed memory.

        Returns (probabilities [H, W], remembered [H, W]: hidden pixels answered from memory).
        `fallback` (scalar or [H, W]) answers hidden pixels whose location was never observed.
        """
        obj, count = self.evidence(offset)
        remembered = (count >= min_count) & ~valid
        memory = (obj + alpha) / (count + 2 * alpha)
        hidden = np.where(remembered, memory, fallback)
        return np.where(valid, p, hidden), remembered


def _score_maps(memory):
    """Canvas maps used to score candidate offsets, from detected (thresholded) observations.

    q[u] = fraction of observations of u detected as object (exactly 0 for locations only ever seen as
    background); signed[u] = 2 q - 1 where u was observed, 0 where it never was.
    """
    known = memory.count > 0
    q = np.where(known, memory.detected / np.maximum(memory.count, 1), 0.)
    return np.where(known, 2 * q - 1, 0.), q


def _window(array, offset, resolution):
    r, c = int(offset[0]), int(offset[1])
    return array[ORIGIN - r:ORIGIN - r + resolution, ORIGIN - c:ORIGIN - c + resolution]


def offset_score(signed, q, p, valid, offset):
    """Agreement of one frame with the memory at a candidate offset, on thresholded perception.

    Each visible pixel detected as object (p >= DETECT) scores +1 where memory says object, -1 where
    memory says background, 0 where memory never observed it; each visible background pixel scores
    -q where memory says object. Background pixels over background memory score exactly 0, so the
    large static background (and its tiny probabilities) cannot bias the estimate.
    """
    resolution = p.shape[-1]
    detected = valid & (p >= DETECT)
    o = detected.astype(np.float64)
    b = (valid & ~detected).astype(np.float64)
    return float((o * _window(signed, offset, resolution)).sum() - (b * _window(q, offset, resolution)).sum())


def estimate_offsets(p, masks, max_shift=MAX_SHIFT, min_object=MIN_ANCHOR_PIXELS):
    """Causal integer object offsets [T, 2] and an `anchored` flag per frame.

    The object frame is anchored (offset 0) at the first frame with at least `min_object` visible
    pixels detected as object (p >= DETECT). Each later frame's displacement maximizes `offset_score`
    against the memory of all earlier frames over |d| <= max_shift on each axis; ties prefer the
    previous displacement. Frames before the anchor have no offset (anchored False).
    """
    steps, resolution = p.shape[0], p.shape[-1]
    offsets = np.zeros((steps, 2), dtype=int)
    anchored = np.zeros(steps, dtype=bool)
    memory = ObjectMemory(resolution)
    previous, velocity = None, np.zeros(2, dtype=int)
    for t in range(steps):
        if previous is None:
            if (masks[t] & (p[t] >= DETECT)).sum() < min_object:
                continue
            offset = np.zeros(2, dtype=int)
        else:
            signed, q = _score_maps(memory)
            best = None
            for dr in range(-max_shift, max_shift + 1):
                for dc in range(-max_shift, max_shift + 1):
                    step = np.array([dr, dc])
                    candidate = previous + step
                    if np.abs(candidate).max() > ORIGIN:
                        continue
                    score = offset_score(signed, q, p[t], masks[t], candidate) - TIE_BREAK * np.abs(step - velocity).sum()
                    if best is None or score > best[0]:
                        best = (score, candidate, step)
            _, offset, velocity = best
        offsets[t], anchored[t] = offset, True
        memory.update(p[t], masks[t], offset)
        previous = offset
    return offsets, anchored


def memory_predictions(p, masks, offsets, anchored, fallback, alpha, min_count=1.):
    """Causal memory predictions [T, H, W] (frame t uses frames 0..t) and the remembered maps [T, H, W].

    `fallback` is a scalar or an array [T, H, W] used for hidden pixels the memory cannot answer
    (never observed, or frames before the anchor).
    """
    memory = ObjectMemory(p.shape[-1])
    fallback = np.broadcast_to(np.asarray(fallback, dtype=float), p.shape)
    out = np.zeros(p.shape)
    remembered = np.zeros(p.shape, dtype=bool)
    for t in range(len(p)):
        if anchored[t]:
            memory.update(p[t], masks[t], offsets[t])
            out[t], remembered[t] = memory.predict(p[t], masks[t], offsets[t], fallback[t], alpha, min_count)
        else:
            out[t] = np.where(masks[t], p[t], fallback[t])
    return out, remembered


def pixel_categories(positions, size, masks, dilation=2):
    """EVALUATOR-ONLY pixel categories near the object (uses the true positions).

    positions [T, 2]: true top-left corners; size: template side; masks [T, H, W].
    Region at frame t: the object's box dilated by `dilation` pixels, clipped to the image.
    Category of a pixel x at frame t, with u = x - position_t its object-relative point:
      1 visible now (perception)
      2 hidden now; u was visible in an earlier frame (memory)
      3 hidden now and in every earlier frame; visible in a later frame (predictive imagination)
      4 never visible in the sequence (structural completion)
      0 outside the region
    A point is visible at frame s if it lies inside the image and the validity mask is true there.
    """
    steps, height, width = masks.shape
    box = size + 2 * dilation
    visible = np.zeros((steps, box, box), dtype=bool)
    inside = np.zeros((steps, box, box), dtype=bool)
    rows_of, cols_of = [], []
    for s in range(steps):
        rows = positions[s][0] - dilation + np.arange(box)
        cols = positions[s][1] - dilation + np.arange(box)
        ok = ((rows >= 0) & (rows < height))[:, None] & ((cols >= 0) & (cols < width))[None]
        inside[s] = ok
        visible[s] = ok & masks[s][np.ix_(np.clip(rows, 0, height - 1), np.clip(cols, 0, width - 1))]
        rows_of.append(rows)
        cols_of.append(cols)
    categories = np.zeros((steps, height, width), dtype=np.int8)
    for t in range(steps):
        before = visible[:t].any(0)
        after = visible[t + 1:].any(0)
        local = np.where(visible[t], 1, np.where(before, 2, np.where(after, 3, 4))).astype(np.int8)
        rr, cc = np.nonzero(inside[t])
        categories[t, rows_of[t][rr], cols_of[t][cc]] = local[rr, cc]
    return categories


def category_sums(prob, truth, categories, masks):
    """Squared-error sufficient statistics per category: [5, 5].

    Rows: categories 1-4, then 'strip' (every hidden pixel of the image, the Stage 7.6 unseen region).
    Columns: object pixels, background pixels, squared error on object pixels, squared error on
    background pixels, object pixels with p >= 0.5.
    """
    out = np.zeros((5, 5))
    squared = (prob - truth) ** 2
    regions = [categories == k for k in (1, 2, 3, 4)] + [~masks]
    for i, region in enumerate(regions):
        obj = region & truth
        bg = region & ~truth
        out[i] = [obj.sum(), bg.sum(), squared[obj].sum(), squared[bg].sum(), (prob[obj] >= .5).sum()]
    return out
