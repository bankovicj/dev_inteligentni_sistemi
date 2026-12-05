from fastapi.testclient import TestClient

from app import __version__
from app.main import app

client = TestClient(app)


def test_health_reports_status_and_modes():
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["version"] == __version__
    assert body["detector"] in ("mock", "yolo")
    assert body["geocoder"] in ("none", "nominatim")
    assert isinstance(body["auto_report"], bool)


def test_unknown_endpoint_is_404():
    assert client.get("/api/does-not-exist").status_code == 404
