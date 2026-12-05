import pytest

from app.services.scoring import priority, severity, severity_level


def test_worked_example_pothole_seen_in_two_trips():
    # pothole, bbox 3 % of the frame, 7.9 m/s^2 shock, 2 trips:
    # 100 * (0.35*1.0 + 0.30*0.6 + 0.25*0.7 + 0.10*0.333) = 73.8
    s = severity("pothole", 0.03, 7.9, 2)
    assert s == pytest.approx(73.8, abs=0.05)
    assert severity_level(s) == "high"
    assert priority(s, "primary") == pytest.approx(73.8, abs=0.05)
    assert priority(s, "residential") == pytest.approx(60.5, abs=0.05)


def test_worked_example_small_crack_without_shock():
    s = severity("longitudinal_crack", 0.02, None, 1)
    assert s == pytest.approx(26.0)
    assert severity_level(s) == "low"


def test_signals_are_clamped():
    assert severity("pothole", 0.5, 30.0, 10) == 100.0
    assert severity("pothole", 0.0, 1.0, 1) == 35.0  # weak shock below 3 m/s^2 counts as none


def test_more_trips_and_stronger_shock_increase_severity():
    base = severity("pothole", 0.01, 4.0, 1)
    assert severity("pothole", 0.01, 4.0, 3) > base
    assert severity("pothole", 0.01, 8.0, 1) > base


@pytest.mark.parametrize("score, level", [(0, "low"), (34.9, "low"), (35, "medium"), (65, "medium"), (65.1, "high"), (100, "high")])
def test_severity_level_thresholds(score, level):
    assert severity_level(score) == level


def test_priority_by_road_type():
    assert priority(50, "primary") == 50.0
    assert priority(50, "secondary") == pytest.approx(47.0)
    assert priority(50, "unknown") == priority(50, "other") == 40.0
    assert priority(50, "something-else") == 40.0
