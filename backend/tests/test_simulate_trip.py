import math
from datetime import datetime, timezone

import pytest

from app.services.clustering import haversine_m
from tools.simulate_trip import GRAVITY_MS2, simulate

# ~1 km straight east-west line in Niš
ROUTE = [[43.3209, 21.8958], [43.3209, 21.9020], [43.3209, 21.9082]]
START = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)


def _dyn(sample):
    return math.sqrt(sample["x"] ** 2 + sample["y"] ** 2 + sample["z"] ** 2) - GRAVITY_MS2


def test_format_and_sample_counts():
    tel = simulate(ROUTE, 60, [10.0], started_at=START)
    assert tel["version"] == 1
    assert tel["source"] == "simulator"
    assert tel["started_at"] == "2026-12-05T10:00:00Z"
    assert len(tel["gps"]) == 61  # 1 Hz, both ends included
    assert len(tel["accel"]) == 3001  # 50 Hz
    ts = [g["t"] for g in tel["gps"]]
    assert ts == sorted(ts) and ts[0] == 0 and ts[-1] == 60
    assert set(tel["gps"][0]) == {"t", "lat", "lon", "speed_mps", "accuracy_m"}


def test_gps_follows_route_at_constant_speed():
    tel = simulate(ROUTE, 100, started_at=START, gps_noise_m=0)
    length = haversine_m(*ROUTE[0], *ROUTE[-1])
    first, middle, last = tel["gps"][0], tel["gps"][50], tel["gps"][-1]
    assert haversine_m(first["lat"], first["lon"], *ROUTE[0]) < 0.5
    assert haversine_m(last["lat"], last["lon"], *ROUTE[-1]) < 0.5
    assert haversine_m(middle["lat"], middle["lon"], *ROUTE[1]) < 1.0
    assert all(abs(g["speed_mps"] - length / 100) < 1.0 for g in tel["gps"])


def test_speed_drives_only_part_of_the_route():
    tel = simulate(ROUTE, 50, started_at=START, gps_noise_m=0, speed_mps=10.0)
    last = tel["gps"][-1]
    assert haversine_m(*ROUTE[0], last["lat"], last["lon"]) == pytest.approx(500, abs=1.0)
    assert all(abs(g["speed_mps"] - 10.0) < 1.0 for g in tel["gps"])


def test_hits_produce_shocks_only_at_given_seconds():
    hits = [12.4, 37.9]
    tel = simulate(ROUTE, 60, hits, started_at=START)
    for h in hits:
        peak = max(abs(_dyn(a)) for a in tel["accel"] if h <= a["t"] <= h + 0.3)
        assert peak > 3.0
    quiet = [a for a in tel["accel"] if not any(h - 0.05 <= a["t"] <= h + 0.6 for h in hits)]
    assert max(abs(_dyn(a)) for a in quiet) < 2.0


def test_same_seed_gives_same_telemetry():
    assert simulate(ROUTE, 30, [5.0], started_at=START, seed=7) == simulate(ROUTE, 30, [5.0], started_at=START, seed=7)
    assert simulate(ROUTE, 30, started_at=START, seed=1) != simulate(ROUTE, 30, started_at=START, seed=2)


@pytest.mark.parametrize("route, duration, hits", [
    ([[43.32, 21.89]], 60, []),  # too few points
    (ROUTE, 0, []),  # no duration
    (ROUTE, 60, [61.0]),  # hit after the end of the video
])
def test_invalid_input_raises(route, duration, hits):
    with pytest.raises(ValueError):
        simulate(route, duration, hits)


def test_route_too_short_for_speed_raises():
    with pytest.raises(ValueError, match="too short"):
        simulate(ROUTE, 60, speed_mps=30.0)  # 1.8 km on a 1 km route
