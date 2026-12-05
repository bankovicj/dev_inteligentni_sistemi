"""Damage detectors: a deterministic mock (no model) and the fine-tuned YOLO model."""

import random
import time
import zlib
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Protocol

import cv2
import numpy as np

from app.config import IMG_SIZE, settings

CRACK_CLASSES = ["longitudinal_crack", "transverse_crack", "alligator_crack"]
# Model class names (RDD2022 codes) -> damage classes; other names are ignored
MODEL_CLASSES = {"D00": "longitudinal_crack", "D10": "transverse_crack", "D20": "alligator_crack", "D40": "pothole"}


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


def to_raw_detections(names: dict[int, str], boxes_xywhn, classes, confidences) -> list[RawDetection]:
    """Model output -> RawDetection list.

    names: model class index -> name; boxes_xywhn: rows of normalized (center x, center y, w, h).
    Boxes become (top-left x, top-left y, w, h), clipped to the image. Unknown classes are skipped.
    """
    out = []
    for (cx, cy, w, h), c, conf in zip(boxes_xywhn, classes, confidences):
        damage_class = MODEL_CLASSES.get(names[int(c)])
        if damage_class is None:
            continue
        x1, y1 = max(0.0, cx - w / 2), max(0.0, cy - h / 2)
        x2, y2 = min(1.0, cx + w / 2), min(1.0, cy + h / 2)
        box = (round(x1, 4), round(y1, 4), round(x2 - x1, 4), round(y2 - y1, 4))
        out.append(RawDetection(damage_class, round(float(conf), 3), box))
    return out


class YoloDetector:
    """The fine-tuned YOLO model (Ultralytics), run on the CPU or GPU that PyTorch finds."""

    name = "yolo"

    def __init__(self, model):
        self.model = model

    def detect(self, frame: np.ndarray, t: float = 0.0) -> list[RawDetection]:
        result = self.model.predict(frame, imgsz=IMG_SIZE, conf=settings.detection_conf, verbose=False)[0]
        b = result.boxes
        return to_raw_detections(result.names, b.xywhn.tolist(), b.cls.tolist(), b.conf.tolist())


@cache
def load_yolo(model_path: Path) -> YoloDetector:
    """Load the model once per server process."""
    if not model_path.is_file():
        raise RuntimeError(f"Model {model_path} ne postoji: kopirajte istrenirani best.pt ili postavite DETECTOR=mock")
    try:
        from ultralytics import YOLO
    except ImportError as e:
        raise RuntimeError("Za DETECTOR=yolo instalirajte requirements-yolo.txt (Ultralytics)") from e
    detector = YoloDetector(YOLO(str(model_path), task="detect"))
    detector.detect(np.zeros((IMG_SIZE, IMG_SIZE, 3), np.uint8))  # warm-up: the first call is ~50x slower
    return detector


def get_detector(trip_id: int, shock_times: list[float]) -> Detector:
    """Detector chosen by the DETECTOR setting."""
    if settings.detector == "yolo":
        return load_yolo(settings.model_path)
    return MockDetector(seed=trip_id, shock_times=shock_times)


def decode_image(data: bytes) -> np.ndarray | None:
    """jpg/png bytes -> BGR image, or None if they are not a readable image."""
    if not data:
        return None
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    return image if image is not None and image.size else None


def detect_image(data: bytes, image: np.ndarray) -> tuple[list[RawDetection], int]:
    """Detections on a single image and the inference time in ms.

    In mock mode the image gets one made-up pothole that depends only on its bytes
    (a "shock" 1 s after the frame makes the mock report a pothole).
    """
    detector = get_detector(zlib.crc32(data), shock_times=[1.0])
    started = time.perf_counter()
    found = [d for d in detector.detect(image, 0.0) if d.confidence >= settings.detection_conf]
    return found, round((time.perf_counter() - started) * 1000)
