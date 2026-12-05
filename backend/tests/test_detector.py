"""YOLO adapter (without Ultralytics: a fake model), single-image detection API, missing model."""

import json
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from app.config import settings
from app.services.detector import RawDetection, YoloDetector, get_detector, load_yolo, to_raw_detections

NAMES = {0: "D00", 1: "D10", 2: "D20", 3: "D40", 4: "car"}


def test_model_output_is_mapped_to_damage_classes_and_top_left_boxes():
    boxes = [[0.5, 0.5, 0.2, 0.1], [0.05, 0.98, 0.2, 0.1], [0.5, 0.5, 0.1, 0.1]]
    got = to_raw_detections(NAMES, boxes, [3, 0, 4], [0.81234, 0.4, 0.9])
    assert got == [
        RawDetection("pothole", 0.812, (0.4, 0.45, 0.2, 0.1)),
        RawDetection("longitudinal_crack", 0.4, (0.0, 0.93, 0.15, 0.07)),  # clipped to the image; "car" skipped
    ]


class FakeTensor(list):
    def tolist(self):
        return list(self)


class FakeModel:
    def __init__(self):
        self.calls = []

    def predict(self, frame, imgsz, conf, verbose):
        self.calls.append((frame.shape, imgsz, conf))
        boxes = SimpleNamespace(xywhn=FakeTensor([[0.5, 0.7, 0.2, 0.1]]), cls=FakeTensor([3.0]), conf=FakeTensor([0.66]))
        return [SimpleNamespace(names=NAMES, boxes=boxes)]


def test_yolo_detector_runs_the_model_with_configured_size_and_confidence():
    model = FakeModel()
    got = YoloDetector(model).detect(np.zeros((720, 1280, 3), np.uint8), 3.5)
    assert got == [RawDetection("pothole", 0.66, (0.4, 0.65, 0.2, 0.1))]
    assert model.calls == [((720, 1280, 3), 640, settings.detection_conf)]


def png(w=640, h=360, value=90) -> bytes:
    return cv2.imencode(".png", np.full((h, w, 3), value, np.uint8))[1].tobytes()


def test_detect_image_in_mock_mode_is_deterministic(client):
    r = client.post("/api/detect", files={"image": ("put.png", png(), "image/png")})
    assert r.status_code == 200
    body = r.json()
    assert (body["width"], body["height"]) == (640, 360)
    [det] = body["detections"]
    assert det["damage_class"] == "pothole" and 0.5 <= det["confidence"] <= 0.9
    x, y, w, h = det["bbox"]
    assert 0 <= x and 0 <= y and x + w <= 1 and y + h <= 1
    assert isinstance(body["inference_ms"], int)
    again = client.post("/api/detect", files={"image": ("isto.jpg", png(), "image/jpeg")}).json()
    assert again["detections"] == body["detections"]
    other = client.post("/api/detect", files={"image": ("drugo.png", png(value=91), "image/png")}).json()
    assert other["detections"] != body["detections"]


@pytest.mark.parametrize("name, data, detail", [
    ("put.gif", b"GIF89a", "Slika mora biti .jpg ili .png"),
    ("put.jpg", b"not an image", "Fajl nije ispravna slika"),
    ("put.png", b"", "Fajl nije ispravna slika"),
])
def test_detect_rejects_non_images(client, name, data, detail):
    r = client.post("/api/detect", files={"image": (name, data, "application/octet-stream")})
    assert (r.status_code, r.json()["detail"]) == (400, detail)


def test_missing_model_is_reported_in_serbian(monkeypatch, tmp_path, client, make_video):
    monkeypatch.setattr(settings, "detector", "yolo")
    monkeypatch.setattr(settings, "model_path", tmp_path / "best.pt")
    with pytest.raises(RuntimeError, match="best.pt ne postoji"):
        get_detector(1, [])
    with pytest.raises(RuntimeError, match="ne postoji"):
        load_yolo(tmp_path / "best.pt")
    # a trip processed without a model fails with that message instead of crashing the server
    from tools.simulate_trip import simulate
    from datetime import datetime, timezone
    tel = simulate([[43.3209, 21.8958], [43.3227, 21.8958]], 20, [6.0], started_at=datetime(2026, 12, 5, tzinfo=timezone.utc), seed=1)
    video = make_video(tmp_path / "v.mp4")
    with open(video, "rb") as f:
        trip = client.post("/api/trips", files={"video": ("v.mp4", f), "telemetry": ("t.json", json.dumps(tel))}).json()
    trip = client.get(f"/api/trips/{trip['id']}").json()
    assert trip["status"] == "failed" and "best.pt ne postoji" in trip["error"]
