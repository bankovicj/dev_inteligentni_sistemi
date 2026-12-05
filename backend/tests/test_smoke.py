from tools.smoke import evaluate

GT = [
    {"id": "r1", "damage_class": "pothole", "t_from": 11.0, "t_to": 12.6},
    {"id": "r2", "damage_class": "alligator_crack", "t_from": 30.2, "t_to": 33.0},
    {"id": "r3", "damage_class": "pothole", "t_from": 50.0, "t_to": 51.0},
]


def test_match_by_time_window_with_tolerance_and_group():
    damages = {
        1: {"group": "pothole", "times": [10.6]},  # 0.4 s before r1: within tolerance
        2: {"group": "crack", "times": [33.4]},  # 0.4 s after r2 (crack group matches alligator)
        3: {"group": "crack", "times": [50.5]},  # right time for r3, but wrong group
        4: {"group": "pothole", "times": [70.0]},  # nothing there
    }
    res = evaluate(GT, damages)
    assert (res["tp"], res["fp"], res["fn"]) == (2, 2, 1)
    assert res["precision"] == 0.5 and res["recall"] == 2 / 3
    assert res["missed"] == ["r3"] and res["false_damage_ids"] == [3, 4]


def test_two_damages_on_one_ground_truth_item_count_once():
    damages = {1: {"group": "pothole", "times": [11.5]}, 2: {"group": "pothole", "times": [12.0]}}
    res = evaluate(GT[:1], damages)
    assert (res["tp"], res["fp"], res["fn"]) == (1, 0, 0)


def test_only_subset_for_auto_reports_and_empty_cases():
    damages = {1: {"group": "pothole", "times": [11.5]}, 2: {"group": "pothole", "times": [90.0]}}
    res = evaluate(GT, damages, only={2})
    assert (res["tp"], res["fp"]) == (0, 1)
    empty = evaluate(GT, {}, only=set())
    assert empty["precision"] is None and empty["recall"] == 0
