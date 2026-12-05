import json
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.models import Trip, TripStatus
from app.services.clustering import haversine_m
from app.services.detector import MockDetector
from app.services.pipeline import fail_interrupted_trips, sample_frames
from tools.simulate_trip import simulate

# 200 m straight road; 20 s at 10 m/s; potholes hit at 6 s and 14 s
ROUTE = [[43.32090, 21.89580], [43.32270, 21.89580]]
HITS = [6.0, 14.0]
START = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def video(tmp_path_factory, make_video) -> Path:
    return make_video(tmp_path_factory.mktemp("video") / "video.mp4")


def telemetry_bytes(**kw) -> bytes:
    args = {"route": ROUTE, "duration_s": 20, "hits": HITS, "started_at": START, "seed": 3}
    args.update(kw)
    return json.dumps(simulate(**args)).encode()


def upload(client, video: Path, telemetry: bytes, name: str | None = "Test", filename: str | None = None, **form):
    data = {"name": name, **form} if name is not None else form
    with open(video, "rb") as f:
        return client.post("/api/trips", data=data, files={
            "video": (filename or video.name, f, "video/mp4"),
            "telemetry": ("telemetry.json", telemetry, "application/json"),
        })


# ---- frames and detector ----

def test_sample_frames_reads_time_from_video(video):
    cap = cv2.VideoCapture(str(video))
    ts = [round(t, 2) for t, _ in sample_frames(cap, 2)]
    assert ts == [i / 2 for i in range(40)]


def test_mock_detector_reports_potholes_before_shocks_and_is_deterministic():
    det = MockDetector(seed=1, shock_times=[10.0])
    frame = np.zeros((10, 10, 3), np.uint8)
    assert [d.damage_class for d in det.detect(frame, 9.0)] == ["pothole"]
    assert [d.damage_class for d in det.detect(frame, 8.5)] == ["pothole"]
    assert det.detect(frame, 9.8) == []  # too close to the shock
    pothole = det.detect(frame, 9.0)[0]
    assert 0.5 <= pothole.confidence <= 0.9
    assert det.detect(frame, 9.0) == MockDetector(seed=1, shock_times=[10.0]).detect(frame, 9.0)
    cracks = sum(bool(det.detect(frame, t / 2)) for t in range(2000))
    assert 20 <= cracks <= 100  # ~3 % of 2000 frames, plus the pothole frames


# ---- upload + processing (BackgroundTasks run right after the response in TestClient) ----

def test_upload_processes_trip_and_locates_potholes_at_shocks(client, video, data_dir):
    r = upload(client, video, telemetry_bytes())
    assert r.status_code == 202
    trip = r.json()
    assert trip["status"] == "processing" and trip["name"] == "Test"

    detail = client.get(f"/api/trips/{trip['id']}").json()
    assert detail["status"] == "done", detail["error"]
    assert detail["progress"] == 1.0
    assert detail["shocks_count"] == 2
    assert detail["frames_processed"] == 40
    assert detail["duration_s"] == pytest.approx(20, abs=0.2)
    assert detail["distance_m"] == pytest.approx(200, abs=15)
    assert len(detail["route"]) == 21 and detail["route"][0] == pytest.approx(ROUTE[0], abs=1e-4)

    dets = client.get(f"/api/trips/{trip['id']}/detections").json()
    potholes = [d for d in dets if d["damage_class"] == "pothole"]
    assert len(potholes) == 4  # 2 frames (0.5 s apart) before each of the 2 shocks
    assert all(d["confirmed"] and d["shock_ms2"] > 3 for d in potholes)
    assert detail["confirmed_count"] >= 4 and detail["detections_count"] == len(dets)
    assert (data_dir / potholes[0]["image_url"].removeprefix("/media/")).is_file()

    damages = client.get("/api/damages?damage_class=pothole").json()
    assert len(damages) == 2
    for d, hit in zip(sorted(damages, key=lambda d: d["lat"]), HITS):
        expected_lat = ROUTE[0][0] + (ROUTE[1][0] - ROUTE[0][0]) * hit / 20
        assert haversine_m(d["lat"], d["lon"], expected_lat, ROUTE[0][1]) < 6  # GPS noise ~2 m
        assert d["confirmed"] and d["trips_count"] == 1 and d["detections_count"] == 2
        assert d["image_url"].startswith("/media/frames/")
    assert detail["new_damages_count"] == len(client.get("/api/damages").json())


def test_same_road_twice_confirms_damages_instead_of_duplicating(client, video):
    first = upload(client, video, telemetry_bytes(seed=3)).json()
    before = {d["id"]: d["severity_score"] for d in client.get("/api/damages?damage_class=pothole").json()}
    second = upload(client, video, telemetry_bytes(seed=4)).json()  # other GPS noise
    potholes = client.get("/api/damages?damage_class=pothole").json()
    assert {d["id"] for d in potholes} == set(before)  # no duplicates
    assert all(d["trips_count"] == 2 and d["detections_count"] == 4 for d in potholes)
    # confirmation signal goes from 0 to 1/3: +3.3 points at least
    assert all(d["severity_score"] >= before[d["id"]] + 3.3 for d in potholes)
    trips = {t["id"]: t for t in client.get("/api/trips").json()}
    assert trips[second["id"]]["new_damages_count"] < trips[first["id"]]["new_damages_count"]
    detail = client.get(f"/api/damages/{potholes[0]['id']}").json()
    assert {d["trip_id"] for d in detail["detections"]} == {first["id"], second["id"]}


def test_stopped_car_frames_are_skipped(client, video):
    tel = telemetry_bytes(speed_mps=0.5, hits=[])  # 10 m in 20 s
    trip = upload(client, video, tel).json()
    detail = client.get(f"/api/trips/{trip['id']}").json()
    assert detail["status"] == "done" and detail["frames_processed"] == 0 and detail["detections_count"] == 0


def test_without_accelerometer_nothing_is_confirmed(client, video):
    data = json.loads(telemetry_bytes())
    data.pop("accel")
    trip = upload(client, video, json.dumps(data).encode()).json()
    detail = client.get(f"/api/trips/{trip['id']}").json()
    assert detail["status"] == "done" and detail["shocks_count"] == 0 and detail["confirmed_count"] == 0


def test_default_name_and_video_offset(client, video):
    trip = upload(client, video, telemetry_bytes(), name=None, video_offset_s="1.5").json()
    assert trip["name"] == f"Vožnja #{trip['id']}"
    route = client.get(f"/api/trips/{trip['id']}").json()["route"]
    assert len(route) == 21


def test_trips_are_listed_newest_first(client, video):
    a = upload(client, video, telemetry_bytes(), name="A").json()
    b = upload(client, video, telemetry_bytes(), name="B").json()
    assert [t["id"] for t in client.get("/api/trips").json()][:2] == [b["id"], a["id"]]


# ---- upload errors ----

def test_upload_rejects_unsupported_video_type(client, video):
    r = upload(client, video, telemetry_bytes(), filename="video.avi")
    assert r.status_code == 400 and ".webm" in r.json()["detail"]


@pytest.mark.parametrize("telemetry, message", [
    (b"{not json", "nije ispravan JSON"),
    (json.dumps({"version": 1, "started_at": "2026-12-05T10:00:00Z", "gps": []}).encode(), "bar 2 GPS"),
])
def test_upload_rejects_invalid_telemetry(client, video, data_dir, telemetry, message):
    r = upload(client, video, telemetry)
    assert r.status_code == 400 and message in r.json()["detail"]
    assert client.get("/api/trips").json() == []
    assert list((data_dir / "uploads").iterdir()) == []


def test_upload_rejects_too_large_video(client, video, data_dir, monkeypatch):
    monkeypatch.setattr("app.services.trips.MAX_UPLOAD_MB", 0)
    r = upload(client, video, telemetry_bytes())
    assert r.status_code == 413 and "300" not in r.json()["detail"] and "MB" in r.json()["detail"]
    assert client.get("/api/trips").json() == []
    assert list((data_dir / "uploads").iterdir()) == []


def test_broken_video_marks_trip_failed(client, tmp_path):
    broken = tmp_path / "broken.mp4"
    broken.write_bytes(b"\x00" * 2048)
    trip = upload(client, broken, telemetry_bytes()).json()
    detail = client.get(f"/api/trips/{trip['id']}").json()
    assert detail["status"] == "failed"
    assert detail["error"].startswith("Obrada nije uspela")
    assert client.get(f"/api/trips/{trip['id']}/detections").status_code == 409
    assert client.get("/api/damages").json() == []


def test_detections_of_unfinished_trip_is_409_and_unknown_trip_404(client, session):
    trip = Trip(name="x", started_at=START, status=TripStatus.processing)
    session.add(trip)
    session.commit()
    r = client.get(f"/api/trips/{trip.id}/detections")
    assert r.status_code == 409 and "u obradi" in r.json()["detail"]
    assert client.get("/api/trips/999").status_code == 404
    assert client.get("/api/trips/999/detections").status_code == 404


def test_trips_interrupted_by_restart_are_marked_failed(session):
    trip = Trip(name="x", started_at=START, status=TripStatus.processing)
    session.add(trip)
    session.commit()
    fail_interrupted_trips()
    session.refresh(trip)
    assert trip.status == TripStatus.failed and "ponovo" in trip.error


# ---- geocoding and automatic reports ----

def test_new_damages_are_geocoded_and_priority_uses_road_type(client, video, monkeypatch):
    from app.services import pipeline
    from app.services.geocoding import Place
    calls = []

    def fake_reverse(lat, lon):
        calls.append((lat, lon))
        return Place("Bulevar Nemanjića", "Medijana", "primary")

    monkeypatch.setattr(pipeline, "reverse", fake_reverse)
    trip = upload(client, video, telemetry_bytes()).json()
    damages = client.get("/api/damages").json()
    assert len(calls) == client.get(f"/api/trips/{trip['id']}").json()["new_damages_count"] == len(damages)
    for d in damages:
        assert (d["street"], d["district"], d["road_type"]) == ("Bulevar Nemanjića", "Medijana", "primary")
        assert d["priority_score"] == pytest.approx(d["severity_score"], abs=0.1)  # primary road: weight 1.0
    second = upload(client, video, telemetry_bytes(seed=4)).json()
    new_in_second = client.get(f"/api/trips/{second['id']}").json()["new_damages_count"]
    assert len(calls) == len(damages) + new_in_second  # damages seen again are not looked up again


def test_without_geocoder_street_is_unknown_and_priority_lower(client, video):
    upload(client, video, telemetry_bytes())
    for d in client.get("/api/damages").json():
        assert d["street"] is None and d["road_type"] == "unknown"
        assert d["priority_score"] == pytest.approx(d["severity_score"] * 0.8, abs=0.1)


def test_auto_report_marks_confirmed_severe_damages(client, video, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "auto_report_min_severity", 40.0)  # mock potholes score ~45-60
    first = upload(client, video, telemetry_bytes()).json()
    damages = client.get("/api/damages").json()
    auto = [d for d in damages if d["report_auto"]]
    assert auto and all(d["status"] == "reported" and d["confirmed"] and d["severity_score"] >= 40 for d in auto)
    assert all(d["status"] == "new" for d in damages if not d["report_auto"])
    assert client.get(f"/api/trips/{first['id']}").json()["auto_reported_count"] == len(auto)
    report = client.get(f"/api/damages/{auto[0]['id']}").json()["report"]
    assert report["text"].startswith("Predmet: Prijava oštećenja kolovoza – nepoznata ulica, Niš")
    assert "Prijavu je automatski generisao sistem RupAI" in report["text"]
    # the same damages seen again are already reported: not reported twice
    second = upload(client, video, telemetry_bytes(seed=4)).json()
    assert client.get(f"/api/trips/{second['id']}").json()["auto_reported_count"] == 0


def test_auto_report_off(client, video, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "auto_report_enabled", False)
    monkeypatch.setattr(settings, "auto_report_min_severity", 0.0)
    trip = upload(client, video, telemetry_bytes()).json()
    assert client.get(f"/api/trips/{trip['id']}").json()["auto_reported_count"] == 0
    assert not any(d["report_auto"] for d in client.get("/api/damages").json())


# ---- "probably fixed" ----

def test_trips_that_do_not_see_a_known_damage_suggest_it_is_fixed(client, video):
    upload(client, video, telemetry_bytes())  # potholes at 6 s and 14 s
    potholes = {d["id"]: d for d in client.get("/api/damages?damage_class=pothole").json()}
    assert len(potholes) == 2 and all(d["missed_trips"] == 0 and not d["fixed_suggested"] for d in potholes.values())

    # the same road without the 14 s pothole (no shock -> the mock reports nothing there)
    for expected_misses in (1, 2):
        upload(client, video, telemetry_bytes(hits=[6.0], seed=4 + expected_misses))
        now = {d["id"]: d for d in client.get("/api/damages?damage_class=pothole").json()}
        kept, gone = sorted(now, key=lambda i: now[i]["lat"])
        assert now[kept]["missed_trips"] == 0 and not now[kept]["fixed_suggested"]
        assert now[gone]["missed_trips"] == expected_misses
        assert now[gone]["fixed_suggested"] is (expected_misses >= 2)
    # (the mock's random cracks from the first trip are not seen again either, so only potholes here)
    assert [d["id"] for d in client.get("/api/damages?fixed_suggested=true&damage_class=pothole").json()] == [gone]

    # seen again: the count starts over
    upload(client, video, telemetry_bytes(seed=9))
    assert client.get(f"/api/damages/{gone}").json()["missed_trips"] == 0
    assert client.get("/api/damages?fixed_suggested=true&damage_class=pothole").json() == []


def test_damages_off_the_route_are_not_missed(client, video):
    upload(client, video, telemetry_bytes())
    other_road = [[43.33090, 21.90580], [43.33270, 21.90580]]  # 1.4 km away
    upload(client, video, telemetry_bytes(route=other_road, hits=[]))
    assert all(d["missed_trips"] == 0 for d in client.get("/api/damages").json())


def test_old_database_without_new_columns_gives_a_clear_message(tmp_path, monkeypatch):
    import sqlite3

    from sqlmodel import create_engine

    from app import db
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE damage (id INTEGER PRIMARY KEY, lat FLOAT, lon FLOAT)")
    con.commit()
    con.close()
    monkeypatch.setattr(db, "engine", create_engine(f"sqlite:///{path}"))
    with pytest.raises(RuntimeError, match="seed --reset"):
        db.create_db()
