"""Stage 8.3: a shape-agnostic acoustic evidence reader for object-centric memory (training and test time).

Holds no seed literal: the Stage 8.3 seeds are in experiments/stage_8_3_train.py.

The reader extends the frozen Stage 8.2 beam carving (src/underwater_sonar_perception.py `carving_classes`, with the
threshold fitted in Stage 8.2) by one class. Carving files every pixel beyond the near band behind an earlier detection
as "behind" (no evidence). A side face seen obliquely lies behind other detections along its line of sight, so carving
loses it; on a Stage 8.3 smoke seed only about 62% of the truly observed surface pixels fell in carving's evidence
classes. Here a detected pixel beyond the near band is its own class, "echo" (about 95% coverage on the same scenes).

Classes, per pixel and ping, from the maximum channel only (`sonar_features`; nothing else is read):
  lit        no earlier detection along the line of sight, not detected itself
  first      no earlier detection, detected itself
  near       within the near band behind the nearest earlier detection
  echo       beyond the near band, detected itself
  behind     beyond the near band, not detected (no evidence)
  uncovered  no coverage (no evidence)
Evidence = lit, first, near, echo. Each class carries a probability: its training class mean.
"""
from dataclasses import dataclass

import numpy as np

from src.underwater_sonar_perception import CARVING_CLASSES, carving_classes, class_constants

EVIDENCE_CLASSES = ("lit", "first", "near", "echo", "behind", "uncovered")
EVIDENCE = (0, 1, 2, 3)
_BEHIND, _UNCOVERED = CARVING_CLASSES.index("behind"), CARVING_CLASSES.index("uncovered")


def evidence_classes(max_channel, coverage, threshold, pose):
    """[T, 64, 64] int8 class per pixel into EVIDENCE_CLASSES (carving's classes, with "behind" split by detection)."""
    classes = carving_classes(max_channel, coverage, threshold, pose)
    detected = (np.asarray(max_channel) >= threshold) & (np.asarray(coverage) > 0)[None]
    out = classes.astype(np.int8).copy()                # lit 0, first 1, near 2 keep their codes
    behind = classes == _BEHIND
    out[behind & detected] = EVIDENCE_CLASSES.index("echo")
    out[behind & ~detected] = EVIDENCE_CLASSES.index("behind")
    out[classes == _UNCOVERED] = EVIDENCE_CLASSES.index("uncovered")
    return out


@dataclass(frozen=True)
class EvidenceReader:
    """Shape-agnostic acoustic perception: the evidence mask and a probability on evidence pixels."""
    threshold: float
    values: tuple    # probability per EVIDENCE_CLASSES entry (training class means)

    def read(self, features, coverage, pose):
        """(p [T, 64, 64] float64, 0 off evidence; evidence mask [T, 64, 64] bool) from features [T, 64, 64, 3]."""
        classes = evidence_classes(np.asarray(features)[..., 1], coverage, self.threshold, pose)
        evidence = np.isin(classes, EVIDENCE)
        return np.where(evidence, np.asarray(self.values, dtype=np.float64)[classes], 0.), evidence


def fit_evidence_reader(features, occupancy, coverage, pose, threshold):
    """Class means on the given (training) episodes [N, T, 64, 64, 3] / [N, T, 64, 64]. Returns (reader, class shares)."""
    classes = np.stack([evidence_classes(f[..., 1], coverage, threshold, pose) for f in features])
    q, n, _ = class_constants(classes, occupancy, len(EVIDENCE_CLASSES))
    return EvidenceReader(float(threshold), tuple(float(v) for v in q)), (n / n.sum()).tolist()
