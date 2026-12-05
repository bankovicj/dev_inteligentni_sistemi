import pytest

from app.services.clustering import haversine_m


def test_haversine_zero_for_same_point():
    assert haversine_m(43.3209, 21.8958, 43.3209, 21.8958) == 0


def test_haversine_one_degree_of_latitude():
    assert haversine_m(43.0, 21.9, 44.0, 21.9) == pytest.approx(111_195, rel=1e-3)


def test_haversine_short_distance_in_nis():
    # 0.0001 deg of latitude is ~11 m; symmetric
    d = haversine_m(43.3209, 21.8958, 43.3210, 21.8958)
    assert d == pytest.approx(11.1, abs=0.1)
    assert d == haversine_m(43.3210, 21.8958, 43.3209, 21.8958)
