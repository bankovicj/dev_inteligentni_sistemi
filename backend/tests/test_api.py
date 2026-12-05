from datetime import datetime, timedelta, timezone

import pytest

from app import __version__
from app.db import create_db
from app.models import Damage, DamageClass, DamageStatus, Detection, RoadType, Trip, TripStatus
from app.services.damages import refresh_damage
from tools.seed import reset_data, seed

T0 = datetime(2026, 12, 5, 10, 0, 0, tzinfo=timezone.utc)


def _trip(session, name="Vožnja") -> Trip:
    trip = Trip(name=name, status=TripStatus.done, progress=1.0, started_at=T0, duration_s=60.0)
    session.add(trip)
    session.flush()
    return trip


def _damage(session, trip, damage_class="pothole", status="new", street="Bulevar Nemanjića", district="Medijana",
            road_type="secondary", detections=((0.8, 0.03, 7.9),)) -> Damage:
    """Damage with detections given as (confidence, area_ratio, shock or None), aggregates refreshed."""
    d = Damage(lat=43.3209, lon=21.8958, damage_class=DamageClass(damage_class), status=DamageStatus(status),
               street=street, district=district, road_type=RoadType(road_type))
    session.add(d)
    session.flush()
    for i, (conf, area, shock) in enumerate(detections):
        det = Detection(trip_id=trip.id, damage_id=d.id, t=10.0 + i, seen_at=T0 + timedelta(seconds=10 + i),
                        lat=43.3209, lon=21.8958, damage_class=DamageClass(damage_class), confidence=conf,
                        bbox_x=0.4, bbox_y=0.6, bbox_w=area ** 0.5, bbox_h=area ** 0.5, area_ratio=area,
                        speed_mps=9.0, confirmed=shock is not None, shock_ms2=shock)
        session.add(det)
        session.flush()
        det.image_path = f"frames/{det.id}.jpg"
    refresh_damage(session, d)
    session.commit()
    return d


# ---- health ----

def test_health_reports_status_and_modes(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "version": __version__, "detector": "mock", "geocoder": "none",
                        "auto_report": True}


def test_unknown_endpoint_is_404(client):
    assert client.get("/api/does-not-exist").status_code == 404


# ---- damages ----

def test_damage_list_matches_contract(client, session):
    d = _damage(session, _trip(session))
    r = client.get("/api/damages")
    assert r.status_code == 200
    [item] = r.json()
    assert set(item) == {
        "id", "lat", "lon", "damage_class", "status", "severity_score", "severity_level", "priority_score",
        "detections_count", "trips_count", "confirmed", "max_confidence", "max_shock_ms2", "street", "district",
        "road_type", "report_auto", "missed_trips", "fixed_suggested", "first_seen_at", "last_seen_at", "image_url",
    }
    assert item["id"] == d.id
    assert item["severity_score"] == pytest.approx(70.5)  # 100*(0.35 + 0.3*0.6 + 0.25*0.7), one trip
    assert item["severity_level"] == "high"
    assert item["priority_score"] == pytest.approx(70.5 * 0.94, abs=0.05)
    assert item["first_seen_at"] == "2026-12-05T10:00:10Z"
    assert item["image_url"] == f"/media/frames/{d.best_detection_id}.jpg"


def test_damage_list_hides_fixed_and_rejected_by_default(client, session):
    trip = _trip(session)
    for status in ("new", "reported", "in_repair", "fixed", "rejected"):
        _damage(session, trip, status=status)
    assert {d["status"] for d in client.get("/api/damages").json()} == {"new", "reported", "in_repair"}
    assert {d["status"] for d in client.get("/api/damages?status=fixed,rejected").json()} == {"fixed", "rejected"}


def test_damage_list_filters(client, session):
    trip = _trip(session)
    _damage(session, trip, "pothole", district="Medijana", detections=((0.8, 0.05, 9.0),))
    _damage(session, trip, "longitudinal_crack", district="Palilula", detections=((0.5, 0.01, None),))
    _damage(session, trip, "alligator_crack", district="Medijana", detections=((0.6, 0.02, None),))

    def classes(query):
        return sorted(d["damage_class"] for d in client.get(f"/api/damages?{query}").json())

    assert classes("damage_class=pothole,alligator_crack") == ["alligator_crack", "pothole"]
    assert classes("min_severity=50") == ["pothole"]
    assert classes("confirmed=true") == ["pothole"]
    assert classes("confirmed=false") == ["alligator_crack", "longitudinal_crack"]
    assert classes("district=Palilula") == ["longitudinal_crack"]
    assert len(client.get("/api/damages?limit=2").json()) == 2


def test_damage_list_sorting(client, session):
    trip = _trip(session)
    low = _damage(session, trip, "longitudinal_crack", detections=((0.5, 0.01, None),))
    high = _damage(session, trip, "pothole", detections=((0.9, 0.05, 9.0),))
    assert [d["id"] for d in client.get("/api/damages").json()] == [high.id, low.id]
    assert [d["id"] for d in client.get("/api/damages?sort=severity").json()] == [high.id, low.id]
    assert client.get("/api/damages?sort=random").status_code == 422


def test_damage_list_rejects_unknown_filter_values_in_serbian(client):
    r = client.get("/api/damages?status=new,broken")
    assert r.status_code == 400
    assert "Nepoznata vrednost" in r.json()["detail"] and "broken" in r.json()["detail"]
    assert client.get("/api/damages?damage_class=crater").status_code == 400


def test_damage_detail_has_detections_and_null_report(client, session):
    d = _damage(session, _trip(session), detections=((0.6, 0.02, None), (0.9, 0.03, 6.0)))
    r = client.get(f"/api/damages/{d.id}")
    assert r.status_code == 200
    body = r.json()
    assert body["report"] is None
    assert body["detections_count"] == 2 and body["confirmed"] is True and body["max_shock_ms2"] == 6.0
    dets = body["detections"]
    assert [x["t"] for x in dets] == [10.0, 11.0]  # sorted by seen_at
    assert dets[0]["bbox"] == [0.4, 0.6, pytest.approx(0.02 ** 0.5), pytest.approx(0.02 ** 0.5)]
    assert dets[0]["image_url"].startswith("/media/frames/")
    assert body["image_url"] == dets[1]["image_url"]  # best = confidence x area


def test_damage_detail_report_when_present(client, session):
    d = _damage(session, _trip(session))
    d.report_text, d.report_created_at = "Predmet: ...", T0
    session.add(d)
    session.commit()
    assert client.get(f"/api/damages/{d.id}").json()["report"] == {"text": "Predmet: ...",
                                                                   "created_at": "2026-12-05T10:00:00Z"}


def test_damage_detail_404(client):
    r = client.get("/api/damages/999")
    assert r.status_code == 404
    assert "ne postoji" in r.json()["detail"]


def test_patch_status(client, session):
    d = _damage(session, _trip(session))
    r = client.patch(f"/api/damages/{d.id}", json={"status": "fixed"})
    assert r.status_code == 200 and r.json()["status"] == "fixed"
    assert client.get("/api/damages").json() == []
    assert client.patch(f"/api/damages/{d.id}", json={"status": "gone"}).status_code == 422
    assert client.patch("/api/damages/999", json={"status": "fixed"}).status_code == 404


# ---- stats ----

def test_stats(client, session):
    trip = _trip(session)
    _damage(session, trip, "pothole", street="Bulevar Nemanjića")
    _damage(session, trip, "pothole", street="Bulevar Nemanjića", detections=((0.5, 0.01, None),))
    _damage(session, trip, "alligator_crack", street="Vizantijski bulevar", detections=((0.6, 0.02, None),))
    _damage(session, trip, "pothole", street="Prvomajska", status="fixed")
    body = client.get("/api/stats").json()
    assert body["trips_total"] == 1 and body["damages_total"] == 4
    assert body["by_class"] == {"pothole": 3, "longitudinal_crack": 0, "transverse_crack": 0, "alligator_crack": 1}
    assert set(body["by_severity"]) == {"low", "medium", "high"} and sum(body["by_severity"].values()) == 4
    assert body["by_status"] == {"new": 3, "reported": 0, "in_repair": 0, "fixed": 1, "rejected": 0}
    # active damages only: the fixed one on Prvomajska is not counted
    assert [(s["street"], s["count"]) for s in body["top_streets"]] == [("Bulevar Nemanjića", 2),
                                                                       ("Vizantijski bulevar", 1)]


# ---- media and seed ----

def test_seed_fills_map_and_images_are_served(client, data_dir):
    s = seed(count=40, seed_value=1)
    assert s["damages"] == 40 and s["trips"] == 3
    damages = client.get("/api/damages?status=new,reported,in_repair,fixed,rejected").json()
    assert len(damages) == 40
    assert {d["severity_level"] for d in damages} == {"low", "medium", "high"}
    assert len({d["status"] for d in damages}) >= 4
    assert all(43.28 < d["lat"] < 43.36 and 21.85 < d["lon"] < 21.97 for d in damages)
    r = client.get(damages[0]["image_url"])
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"


def test_media_does_not_expose_database(client):
    assert client.get("/media/rupai.db").status_code == 404
    assert client.get("/media/frames/../rupai.db").status_code == 404


def test_cors_allows_frontend_origin(client):
    r = client.options("/api/damages", headers={"Origin": "http://localhost:5173",
                                                "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_reset_while_server_is_running(client, data_dir):
    # The running server's connection must see the fresh data, not a deleted database file
    all_statuses = "/api/damages?status=new,reported,in_repair,fixed,rejected"
    seed(count=5, seed_value=1)
    assert len(client.get(all_statuses).json()) == 5
    reset_data()
    assert not (data_dir / "frames").exists()
    create_db()
    seed(count=7, seed_value=2)
    assert len(client.get(all_statuses).json()) == 7
    assert len(client.get("/api/trips").json()) == 3


# ---- manual report ----

def test_manual_report_marks_new_damage_reported_and_can_be_regenerated(client):
    seed(count=40, seed_value=1)
    damage = client.get("/api/damages?status=new&limit=1").json()[0]
    r = client.post(f"/api/damages/{damage['id']}/report")
    assert r.status_code == 200
    body = r.json()
    assert body["damage_id"] == damage["id"] and body["auto"] is False and body["created_at"].endswith("Z")
    assert body["text"].startswith(f"Predmet: Prijava oštećenja kolovoza – {damage['street']}, {damage['district']}")
    assert body["text"].endswith(".") and "Prijavu je generisao sistem RupAI" in body["text"]
    detail = client.get(f"/api/damages/{damage['id']}").json()
    assert detail["status"] == "reported" and detail["report_auto"] is False
    assert detail["report"]["text"] == body["text"]
    # in repair: report regenerated, status kept
    client.patch(f"/api/damages/{damage['id']}", json={"status": "in_repair"})
    assert client.post(f"/api/damages/{damage['id']}/report").status_code == 200
    assert client.get(f"/api/damages/{damage['id']}").json()["status"] == "in_repair"


def test_no_report_for_fixed_or_rejected_and_404(client):
    seed(count=10, seed_value=1)
    damage = client.get("/api/damages?limit=1").json()[0]
    for status in ("fixed", "rejected"):
        client.patch(f"/api/damages/{damage['id']}", json={"status": status})
        r = client.post(f"/api/damages/{damage['id']}/report")
        assert r.status_code == 409 and "odbačeno" in r.json()["detail"]
    assert client.post("/api/damages/9999/report").status_code == 404


def test_seed_reported_damages_have_report_texts(client):
    seed(count=40, seed_value=1)
    reported = client.get("/api/damages?status=reported").json()
    assert reported
    for d in reported:
        assert client.get(f"/api/damages/{d['id']}").json()["report"]["text"].startswith("Predmet:")
    auto = sum(t["auto_reported_count"] for t in client.get("/api/trips").json())
    assert auto == sum(d["report_auto"] for d in reported)


def test_seed_trips_have_routes_and_detections_lie_on_them(client):
    from app.services.clustering import haversine_m
    seed(count=40, seed_value=1)
    for trip in client.get("/api/trips").json():
        detail = client.get(f"/api/trips/{trip['id']}").json()
        route = detail["route"]
        assert len(route) > 100
        assert abs(sum(haversine_m(*a, *b) for a, b in zip(route, route[1:])) - trip["distance_m"]) < 0.05 * trip["distance_m"]  # thinned route cuts corners
        dets = client.get(f"/api/trips/{trip['id']}/detections").json()
        assert len(dets) == trip["detections_count"]
        for d in dets:
            assert 0 <= d["t"] <= trip["duration_s"]
            # where the car was at time t (the route is thinned evenly in time); it reaches the damage ~1 s later
            i = round(d["t"] / trip["duration_s"] * (len(route) - 1))
            nearest = min(haversine_m(d["lat"], d["lon"], *p) for p in route[max(0, i - 2):i + 3])
            assert nearest < 70, (trip["name"], d)
