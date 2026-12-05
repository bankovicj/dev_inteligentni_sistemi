"""Damage detectors: a deterministic mock (no model) and, later, the YOLO model."""

import random
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from app.config import settings

CRACK_CLASSES = ["longitudinal_crack", "transverse_crack", "alligator_crack"]


@dataclass
class RawDetection:
    damage_class: str
    confidence: float
    bbox: tuple[float, float, float, float]  # [x, y, w, h] normalized, (x, y) = top-left


class Detector(Protocol):
    name: str

    def detect(self, frame: np.ndarray, t: float) -> list[RawDetection]: ...


class MockDetector:
    """Fake detector that does not look at the image.

    For frames 0.5-1.5 s before a shock it reports a pothole (confidence 0.5-0.9), so the
    fusion step has something to confirm; on other frames it reports a random crack with
    probability ~3 %. Results depend only on (seed, t), so they are always the same.
    """

    name = "mock"

    def __init__(self, seed: int, shock_times: list[float], crack_rate: float = 0.03):
        self.seed = seed
        self.shock_times = sorted(shock_times)
        self.crack_rate = crack_rate

    def detect(self, frame: np.ndarray, t: float) -> list[RawDetection]:
        rng = random.Random(f"{self.seed}:{t:.3f}")
        if any(0.5 <= s - t <= 1.5 for s in self.shock_times):
            w, h = rng.uniform(0.08, 0.2), rng.uniform(0.05, 0.12)
            return [RawDetection("pothole", round(rng.uniform(0.5, 0.9), 3),
                                 (rng.uniform(0.3, 0.7 - w), rng.uniform(0.6, 0.95 - h), w, h))]
        if rng.random() < self.crack_rate:
            w, h = rng.uniform(0.05, 0.3), rng.uniform(0.03, 0.15)
            return [RawDetection(rng.choice(CRACK_CLASSES), round(rng.uniform(0.4, 0.7), 3),
                                 (rng.uniform(0.1, 0.9 - w), rng.uniform(0.55, 0.97 - h), w, h))]
        return []


def get_detector(trip_id: int, shock_times: list[float]) -> Detector:
    """Detector chosen by the DETECTOR setting."""
    if settings.detector == "mock":
        return MockDetector(seed=trip_id, shock_times=shock_times)
    raise RuntimeError("YOLO detektor još nije implementiran; postavite DETECTOR=mock")
