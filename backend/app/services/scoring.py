"""Severity and repair priority of a damage: transparent weighted rules (pure functions)."""

from app.config import (
    CLASS_WEIGHTS,
    CONFIRM_FULL_TRIPS,
    ROAD_WEIGHTS,
    SEVERITY_HIGH_MIN,
    SEVERITY_LOW_MAX,
    SEVERITY_WEIGHTS,
    SHOCK_FULL_MS2,
    SHOCK_MIN_MS2,
    SIZE_FULL_AREA_RATIO,
)


def _clamp01(x: float) -> float:
    return min(max(x, 0.0), 1.0)


def severity(damage_class: str, max_area_ratio: float, max_shock_ms2: float | None, trips_count: int) -> float:
    """Severity 0-100 from damage type, size in the frame, shock strength and number of trips that saw it."""
    signals = {
        "class": CLASS_WEIGHTS[damage_class],
        "size": _clamp01(max_area_ratio / SIZE_FULL_AREA_RATIO),
        "shock": _clamp01(((max_shock_ms2 or 0.0) - SHOCK_MIN_MS2) / (SHOCK_FULL_MS2 - SHOCK_MIN_MS2)),
        "confirm": _clamp01((trips_count - 1) / (CONFIRM_FULL_TRIPS - 1)),
    }
    return round(100 * sum(SEVERITY_WEIGHTS[k] * v for k, v in signals.items()), 1)


def severity_level(score: float) -> str:
    """'low' below 35, 'high' above 65, 'medium' in between."""
    if score < SEVERITY_LOW_MAX:
        return "low"
    if score > SEVERITY_HIGH_MIN:
        return "high"
    return "medium"


def priority(severity_score: float, road_type: str) -> float:
    """Repair priority 0-100: severity scaled by road importance (stand-in for traffic volume)."""
    road_w = ROAD_WEIGHTS.get(road_type, ROAD_WEIGHTS["unknown"])
    return round(severity_score * (0.6 + 0.4 * road_w), 1)
