"""Phone recordings: .webm upload, variable frame rate, export of a trip into a test folder."""

import json
from datetime import datetime, timezone

import cv2
import numpy as np
import pytest

from app.models import Trip, TripStatus
from app.services.pipeline import _video_duration_s, sample_frames
from tools.export_trip import export_trip
from tools.simulate_trip import simulate

ROUTE = [[43.32090, 21.89580], [43.32270, 21.89580]]
START = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)


class FakeCapture:
    """Stands in for cv2.VideoCapture: frames at the given timestamps (ms)."""

    def __init__(self, timestamps_ms, fps=1000.0, frame_count=-1):
        self.timestamps = list(timestamps_ms)
        self.i = -1
        self.props = {cv2.CAP_PROP_FPS: fps, cv2.CAP_PROP_FRAME_COUNT: frame_count}

    def grab(self):
        self.i += 1
        return self.i < len(self.timestamps)

    def retrieve(self):
        return True, np.full((4, 4, 3), self.i, np.uint8)

    def get(self, prop):
        if prop == cv2.CAP_PROP_POS_MSEC:
            return float(self.timestamps[self.i])
        return self.props[prop]


def test_variable_frame_rate_uses_frame_timestamps_not_index():
    # A browser recording: irregular gaps, a stall between 0.11 s and 0.40 s
    ts = [0, 30, 95, 110, 400, 420, 510, 980, 1000, 1490, 1520, 2050]
    got = [(round(t, 2), int(frame[0, 0, 0])) for t, frame in sample_frames(FakeCapture(ts), 2)]
    assert got == [(0.0, 0), (0.51, 6), (1.0, 8), (1.52, 10), (2.05, 11)]
    # sampling by index (every 15th frame at "30 fps") would have picked frames 0 and 15 only


def test_long_stall_does_not_produce_a_burst_of_frames():
    ts = [0, 33, 66, 5000, 5033, 5066]  # 5 s without frames
    assert [round(t, 2) for t, _ in sample_frames(FakeCapture(ts), 2)] == [0.0, 5.0]


@pytest.mark.parametrize("fps, count, expected", [(30.0, 300, 10.0), (1000.0, 12345, None), (0.0, -1, None)])
def test_video_duration_from_metadata_only_when_plausible(fps, count, expected):
    # MediaRecorder webm files often report fps 1000 (1 ms time base) and no frame count
    assert _video_duration_s(FakeCapture([], fps, count)) == expected


def _upload(client, video, name="Telefon", mime="video/webm"):
    tel = json.dumps(simulate(ROUTE, 20, [6.0, 14.0], started_at=START, seed=5) | {"source": "phone"})
    with open(video, "rb") as f:
        return client.post("/api/trips", data={"name": name}, files={
            "video": (video.name, f, mime), "telemetry": ("telemetry.json", tel, "application/json")})


# Firefox and older Chrome record VP8 in webm; current Chrome/Edge record VP9 in an mp4 container
@pytest.mark.parametrize("file_name, fourcc, mime", [("rec.webm", "VP80", "video/webm"),
                                                     ("rec.mp4", "vp09", "video/mp4")])
def test_browser_recording_is_processed(client, make_video, tmp_path, file_name, fourcc, mime):
    video = make_video(tmp_path / file_name, fourcc=fourcc)
    r = _upload(client, video, mime=mime)
    assert r.status_code == 202
    trip = client.get(f"/api/trips/{r.json()['id']}").json()
    assert trip["status"] == "done", trip["error"]
    assert trip["frames_processed"] == 40
    assert len(client.get("/api/damages?damage_class=pothole").json()) == 2


def test_export_trip_copies_video_and_telemetry(client, make_video, tmp_path, data_dir):
    video = make_video(tmp_path / "rec.webm", seconds=20, fourcc="VP80")
    trip_id = _upload(client, video).json()["id"]
    dest = tmp_path / "sample_data" / "trips" / "telefon-1"

    files = export_trip(trip_id, dest)
    assert [f.name for f in files] == ["video.webm", "telemetry.json"]
    assert (dest / "video.webm").read_bytes() == video.read_bytes()
    assert json.loads((dest / "telemetry.json").read_text())["source"] == "phone"

    with pytest.raises(ValueError, match="--force"):
        export_trip(trip_id, dest)
    assert export_trip(trip_id, dest, force=True) == files


def test_export_trip_errors(session, tmp_path):
    with pytest.raises(ValueError, match="ne postoji"):
        export_trip(999, tmp_path / "x")
    trip = Trip(name="demo", started_at=START, status=TripStatus.done)  # like a seeded demo trip: no files
    session.add(trip)
    session.commit()
    with pytest.raises(ValueError, match="nisu sačuvani"):
        export_trip(trip.id, tmp_path / "x")
