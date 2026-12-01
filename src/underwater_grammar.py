"""Stage 7.7C part grammar: shapes as unions of generic parts (fixed before any Stage 7.7C data existed).

A shape is the union of 1-3 parts. Each part is a rectangle, an ellipse or an isosceles triangle, with a major
extent drawn uniformly from MAJOR (so a part may span the canvas), a minor extent uniform between MINOR_MIN and the
major extent, and a rotation from ANGLES. The first part is centred; each later part is centred on a random boundary
pixel of the union so far, so the shape is connected. Shapes whose tight bounding box exceeds the CANVAS x CANVAS
canvas, or whose area is below MIN_AREA, are rejected and redrawn; the rest are centred on the canvas. This is a
generic primitive set (boxes, ellipses, wedges) combined by union, as in part-assembly models; it is not built from
any test generator. The module also builds v2 episodes showing grammar shapes (the experience of Stage 7.7C).
"""
import numpy as np

from src.underwater_benchmark import STEPS, build_episode, draw_scene, training_optics
from src.underwater_environment_v2 import render_sensor_v2

CANVAS = 20            # shape canvas side (object size in the simulator)
RESOLUTION = 64
PART_KINDS = ("rectangle", "ellipse", "triangle")
ANGLES = tuple(range(0, 360, 15))
MAJOR = (4., 20.)      # a part's major extent may span the canvas
MINOR_MIN = 3.
MAX_PARTS = 3
MIN_AREA = 25
WORK = 64              # working grid on which parts are composed before cropping


# ----------------------------------------------------------------------------- grammar

def part_mask(kind, major, minor, angle, centre, size=WORK):
    """Pixels (centres) inside one part: kind, extents, rotation in degrees, centre (row, col)."""
    yy, xx = np.mgrid[:size, :size] + .5
    dy, dx = yy - centre[0], xx - centre[1]
    theta = np.deg2rad(angle)
    u = dx * np.cos(theta) + dy * np.sin(theta)        # along the major axis
    v = -dx * np.sin(theta) + dy * np.cos(theta)
    if kind == "rectangle":
        return (np.abs(u) <= major / 2) & (np.abs(v) <= minor / 2)
    if kind == "ellipse":
        return (u / (major / 2)) ** 2 + (v / (minor / 2)) ** 2 <= 1
    return (u >= -major / 2) & (u <= major / 2) & (np.abs(v) <= (minor / 2) * (major / 2 - u) / major)


def _boundary(mask):
    padded = np.pad(mask, 1)
    interior = padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:]
    return mask & ~interior


def grammar_shape(rng, min_parts=1):
    """One grammar shape: (mask [CANVAS, CANVAS], number of parts). Deterministic given the generator state."""
    while True:
        parts = int(rng.integers(min_parts, MAX_PARTS + 1))
        mask = np.zeros((WORK, WORK), dtype=bool)
        for k in range(parts):
            kind = PART_KINDS[int(rng.integers(len(PART_KINDS)))]
            major = float(rng.uniform(*MAJOR))
            minor = float(rng.uniform(MINOR_MIN, major))
            angle = ANGLES[int(rng.integers(len(ANGLES)))]
            if k == 0:
                centre = (WORK / 2, WORK / 2)
            else:
                edge = np.argwhere(_boundary(mask))
                r, c = edge[int(rng.integers(len(edge)))]
                centre = (r + .5, c + .5)
            mask |= part_mask(kind, major, minor, angle, centre)
        rows, cols = np.nonzero(mask)
        if not len(rows):
            continue
        height, width = rows.max() - rows.min() + 1, cols.max() - cols.min() + 1
        if height > CANVAS or width > CANVAS or mask.sum() < MIN_AREA:
            continue
        canvas = np.zeros((CANVAS, CANVAS), dtype=bool)
        top, left = (CANVAS - height) // 2, (CANVAS - width) // 2
        canvas[top:top + height, left:left + width] = mask[rows.min():rows.max() + 1, cols.min():cols.max() + 1]
        return canvas, parts


def grammar_shapes(seed, count, min_parts=1, exclude=()):
    """Shapes [count, CANVAS, CANVAS] and part counts; shape i uses its own stream (seed, i). Shapes whose bytes are
    in `exclude` (for example a library) are redrawn from the same stream."""
    exclude = set(exclude)
    shapes, parts = [], []
    for index in range(count):
        rng = np.random.default_rng(np.random.SeedSequence([seed, index]))
        while True:
            mask, n = grammar_shape(rng, min_parts)
            if mask.tobytes() not in exclude:
                break
        shapes.append(mask)
        parts.append(n)
    return np.stack(shapes), np.array(parts)


def familiar_canvas_shapes(templates):
    """Familiar templates (15 x 15) centred on the CANVAS x CANVAS canvas, so every library shares the canvas."""
    out = []
    for template in templates:
        canvas = np.zeros((CANVAS, CANVAS), dtype=bool)
        size = template.shape[0]
        top = (CANVAS - size) // 2
        canvas[top:top + size, top:top + size] = template
        out.append(canvas)
    return np.stack(out)


def grammar_dataset_v2(seed, shapes):
    """Episodes with the familiar-dataset draws (draw_scene(seed, i), training optics) and template shapes[i]:
    frames, masks, occupancy and true top-left positions [count, STEPS, 2]."""
    count = len(shapes)
    frames = np.zeros((count, STEPS, RESOLUTION, RESOLUTION, 3), dtype=np.float32)
    masks = np.zeros((count, STEPS, RESOLUTION, RESOLUTION), dtype=bool)
    occupancy = np.zeros_like(masks)
    positions = np.zeros((count, STEPS, 2), dtype=int)
    for index in range(count):
        latent = build_episode(draw_scene(seed, index), shapes[index], f"grammar_{index}", f"grammar_{seed}", index)
        packet = render_sensor_v2(latent, training_optics(seed, index))
        frames[index], masks[index], occupancy[index] = packet.frames, packet.masks, latent.occupancy
        positions[index] = [[state.row, state.col] for state in latent.states]
    return {"frames": frames, "masks": masks, "occupancy": occupancy, "positions": positions}
