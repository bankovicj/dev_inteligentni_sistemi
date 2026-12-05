import pytest

from app.services.clustering import Cluster, assign, damage_group, dominant_class, haversine_m

POTHOLE = (43.32090, 21.89580)
M_PER_DEG_LAT = 111_195


def _north(point, meters):
    return point[0] + meters / M_PER_DEG_LAT, point[1]


def test_haversine_zero_for_same_point():
    assert haversine_m(43.3209, 21.8958, 43.3209, 21.8958) == 0


def test_haversine_one_degree_of_latitude():
    assert haversine_m(43.0, 21.9, 44.0, 21.9) == pytest.approx(111_195, rel=1e-3)


def test_haversine_short_distance_in_nis():
    # 0.0001 deg of latitude is ~11 m; symmetric
    d = haversine_m(43.3209, 21.8958, 43.3210, 21.8958)
    assert d == pytest.approx(11.1, abs=0.1)
    assert d == haversine_m(43.3210, 21.8958, 43.3209, 21.8958)


def test_damage_group():
    assert damage_group("pothole") == "pothole"
    assert {damage_group(c) for c in ("longitudinal_crack", "transverse_crack", "alligator_crack")} == {"crack"}


def test_same_pothole_from_two_trips_is_one_damage():
    clusters: list[Cluster] = []
    first, is_new = assign(*POTHOLE, "pothole", 0.8, clusters)
    second, is_new2 = assign(*_north(POTHOLE, 4), "pothole", 0.6, clusters)  # GPS error of 4 m
    assert is_new and not is_new2
    assert second is first and len(clusters) == 1
    # weighted centroid: 4 m * 0.6 / 1.4 ~ 1.7 m north of the first fix
    assert haversine_m(*POTHOLE, first.lat, first.lon) == pytest.approx(4 * 0.6 / 1.4, abs=0.05)
    assert first.weight == pytest.approx(1.4)


def test_pothole_and_crack_3_m_apart_are_two_damages():
    clusters: list[Cluster] = []
    assign(*POTHOLE, "pothole", 0.8, clusters)
    _, is_new = assign(*_north(POTHOLE, 3), "alligator_crack", 0.7, clusters)
    assert is_new and len(clusters) == 2


def test_different_crack_classes_share_a_group():
    clusters: list[Cluster] = []
    assign(*POTHOLE, "longitudinal_crack", 0.5, clusters)
    _, is_new = assign(*_north(POTHOLE, 2), "transverse_crack", 0.5, clusters)
    assert not is_new


def test_far_detection_opens_new_damage_and_nearest_cluster_wins():
    clusters: list[Cluster] = []
    a, _ = assign(*POTHOLE, "pothole", 0.8, clusters)
    b, is_new = assign(*_north(POTHOLE, 15), "pothole", 0.8, clusters)  # beyond 10 m
    assert is_new and len(clusters) == 2
    c, _ = assign(*_north(POTHOLE, 11), "pothole", 0.5, clusters)  # 11 m from a, 4 m from b
    assert c is b


def test_dominant_class_by_count_then_confidence():
    assert dominant_class([("transverse_crack", 0.5), ("alligator_crack", 0.9), ("transverse_crack", 0.4)]) == "transverse_crack"
    assert dominant_class([("transverse_crack", 0.5), ("alligator_crack", 0.9)]) == "alligator_crack"


def test_looked_at_finds_damages_near_any_camera_point():
    from app.services.clustering import looked_at
    points = [(43.32090 + i * 0.00005, 21.89580) for i in range(10)]  # 50 m of road, a point every 5.6 m
    damages = [
        ("on the road", 43.321125, 21.89580),       # between two points
        ("8 m to the side", 43.32110, 21.89590),
        ("15 m to the side", 43.32110, 21.89599),
        ("past the end", 43.32160, 21.89580),       # 25 m after the last point
        ("far away", 43.40000, 21.90000),
    ]
    assert looked_at(points, damages, 10.0) == {"on the road", "8 m to the side"}
    assert looked_at([], damages, 10.0) == set() and looked_at(points, [], 10.0) == set()
