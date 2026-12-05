from datetime import datetime, timezone

import pytest

from app.services.sensors import (
    AccelSample,
    GpsPoint,
    TelemetryError,
    detect_shocks,
    distance_m,
    interpolate_gps,
    parse_telemetry,
    thin_route,
)
from tools.simulate_trip import simulate

ROUTE = [[43.3209, 21.8958], [43.3209, 21.9082]]  # ~1 km east-west


def _telemetry(**overrides) -> dict:
    data = {
        "version": 1,
        "source": "phone",
        "started_at": "2026-12-05T10:00:00Z",
        "gps": [
            {"t": 1.0, "lat": 43.3210, "lon": 21.8960, "speed_mps": 9.0},
            {"t": 0.0, "lat": 43.3209, "lon": 21.8958, "speed_mps": 8.0, "accuracy_m": 4.0},
        ],
        "accel": [{"t": 0.02, "x": 0, "y": 0, "z": 9.8}, {"t": 0.0, "x": 0, "y": 0, "z": 9.8}],
    }
    data.update(overrides)
    return data


def test_parse_sorts_by_time_and_converts_start_to_utc():
    tel = parse_telemetry(_telemetry(started_at="2026-12-05T11:00:00+01:00"))
    assert tel.started_at == datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)
    assert [p.t for p in tel.gps] == [0.0, 1.0]
    assert [a.t for a in tel.accel] == [0.0, 0.02]
    assert tel.gps[0].accuracy_m == 4.0 and tel.source == "phone"


def test_parse_applies_video_offset():
    tel = parse_telemetry(_telemetry(), video_offset_s=2.5)
    assert [p.t for p in tel.gps] == [2.5, 3.5]
    assert tel.accel[0].t == 2.5


def test_parse_computes_missing_speed_from_positions():
    gps = [{"t": 0, "lat": 43.3209, "lon": 21.8958}, {"t": 10, "lat": 43.3218, "lon": 21.8958}]  # ~100 m
    tel = parse_telemetry(_telemetry(gps=gps))
    assert tel.gps[0].speed_mps == pytest.approx(10.0, rel=0.01)
    assert tel.gps[1].speed_mps == pytest.approx(10.0, rel=0.01)


def test_parse_without_accel_is_valid():
    tel = parse_telemetry(_telemetry(accel=None))
    assert tel.accel == []


@pytest.mark.parametrize("overrides, message", [
    ({"version": 2}, "verzija 1"),
    ({"started_at": "juče"}, "started_at"),
    ({"gps": [{"t": 0, "lat": 43.3, "lon": 21.9}]}, "bar 2 GPS"),
    ({"gps": [{"t": 0, "lat": 43.3}, {"t": 1, "lat": 43.3, "lon": 21.9}]}, "'lon'"),
    ({"gps": [{"t": 0, "lat": 93.3, "lon": 21.9}, {"t": 1, "lat": 43.3, "lon": 21.9}]}, "koordinate"),
    ({"accel": [{"t": 0, "x": "a", "y": 0, "z": 9.8}]}, "mora biti broj"),
])
def test_parse_rejects_invalid_telemetry_with_serbian_message(overrides, message):
    with pytest.raises(TelemetryError, match=message):
        parse_telemetry(_telemetry(**overrides))


def test_interpolate_gps_is_linear_and_clamped():
    gps = [GpsPoint(0, 43.0, 21.0, 10.0), GpsPoint(2, 43.002, 21.002, 12.0)]
    assert interpolate_gps(gps, 1) == pytest.approx((43.001, 21.001, 11.0))
    assert interpolate_gps(gps, -5) == (43.0, 21.0, 10.0)
    assert interpolate_gps(gps, 99) == (43.002, 21.002, 12.0)


def test_detect_shocks_finds_simulated_hits():
    tel = parse_telemetry(simulate(ROUTE, 60, [12.4, 37.9], started_at=datetime(2026, 12, 5, tzinfo=timezone.utc)))
    shocks = detect_shocks(tel.accel)
    assert len(shocks) == 2
    assert shocks[0].t == pytest.approx(12.4, abs=0.1)
    assert shocks[1].t == pytest.approx(37.9, abs=0.1)
    assert all(s.magnitude_ms2 > 3.0 for s in shocks)


def test_detect_shocks_ignores_gravity_and_phone_orientation():
    # Phone lying on its side: gravity on x, no hits
    accel = [AccelSample(i / 50, 9.81, 0.1 * (i % 3), 0.0) for i in range(500)]
    assert detect_shocks(accel) == []


def test_detect_shocks_merges_close_peaks():
    accel = [AccelSample(i / 50, 0, 0, 9.81) for i in range(200)]
    accel[100].z += 5.0  # t = 2.00
    accel[110].z += 7.0  # t = 2.20, same shock
    accel[160].z += 6.0  # t = 3.20, separate shock
    shocks = detect_shocks(accel)
    assert [round(s.t, 2) for s in shocks] == [2.2, 3.2]
    assert shocks[0].magnitude_ms2 == pytest.approx(7.0, abs=0.1)


def test_distance_and_thin_route():
    gps = [GpsPoint(i, 43.3209 + i * 0.0001, 21.8958, 10.0) for i in range(1001)]  # ~11 m apart
    assert distance_m(gps) == pytest.approx(11_119, rel=0.01)
    route = thin_route(gps, 500)
    assert len(route) == 500
    assert route[0] == [gps[0].lat, gps[0].lon] and route[-1] == [gps[-1].lat, gps[-1].lon]
    assert len(thin_route(gps[:10], 500)) == 10
