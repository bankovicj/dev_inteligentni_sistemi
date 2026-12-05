import pytest

from app.services.clustering import haversine_m
from app.services.fusion import locate_detection
from app.services.sensors import GpsPoint, Shock

# Straight road north, 10 m/s, one GPS point per second (~0.0000899 deg latitude per 10 m)
GPS = [GpsPoint(t, 43.3209 + t * 10 / 111_195, 21.8958, 10.0) for t in range(31)]


def test_shock_in_window_confirms_and_locates_at_the_shock():
    loc = locate_detection(10.0, GPS, [Shock(10.9, 7.5)])
    assert loc.confirmed and loc.shock_ms2 == 7.5
    assert loc.t_hit == pytest.approx(10.8)  # 8 m ahead at 10 m/s
    assert haversine_m(loc.lat, loc.lon, GPS[0].lat, GPS[0].lon) == pytest.approx(109, abs=0.5)


def test_without_shock_location_is_where_the_car_should_reach_the_damage():
    loc = locate_detection(10.0, GPS, [])
    assert not loc.confirmed and loc.shock_ms2 is None
    assert haversine_m(loc.lat, loc.lon, GPS[0].lat, GPS[0].lon) == pytest.approx(108, abs=0.5)


def test_shocks_outside_the_window_do_not_confirm():
    # before the detection, and later than the 3 s window
    loc = locate_detection(10.0, GPS, [Shock(9.5, 9.0), Shock(13.5, 9.0)])
    assert not loc.confirmed


def test_closest_shock_to_expected_hit_wins():
    loc = locate_detection(10.0, GPS, [Shock(10.2, 4.0), Shock(10.9, 6.0), Shock(12.5, 9.0)])
    assert loc.shock_ms2 == 6.0


def test_without_accelerometer_nothing_is_confirmed():
    assert all(not locate_detection(t, GPS, []).confirmed for t in range(0, 30, 3))


def test_slow_car_uses_minimum_speed_of_one_mps():
    slow = [GpsPoint(t, 43.3209, 21.8958, 0.2) for t in range(31)]
    assert locate_detection(5.0, slow, []).t_hit == pytest.approx(13.0)
