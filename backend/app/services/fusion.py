"""Sensor fusion: where is a damage seen in the frame, and did the car feel it (pure function)."""

from dataclasses import dataclass

from app.config import LOOKAHEAD_M, SHOCK_WINDOW_S
from app.services.sensors import GpsPoint, Shock, interpolate_gps


@dataclass
class Location:
    lat: float
    lon: float
    speed_mps: float  # at the moment of the detection
    confirmed: bool  # a shock was felt when the car reached the damage
    shock_ms2: float | None
    t_hit: float  # moment the car is expected to drive over the damage


def locate_detection(
    t: float,
    gps: list[GpsPoint],
    shocks: list[Shock],
    lookahead_m: float = LOOKAHEAD_M,
    window_s: float = SHOCK_WINDOW_S,
) -> Location:
    """Locate a detection made at video time t.

    The camera sees the damage ahead of the car, so the car reaches it at about
    t_hit = t + lookahead / speed. The shock in [t, t + window] closest to t_hit confirms
    the detection, and the GPS position at that shock is the damage location. Without a
    shock (the driver went around it, or a crack that does not shake) the location is the
    GPS position at t_hit and the detection stays unconfirmed.
    """
    _, _, speed = interpolate_gps(gps, t)
    t_hit = t + lookahead_m / max(speed, 1.0)
    candidates = [s for s in shocks if t <= s.t <= t + window_s]
    if candidates:
        shock = min(candidates, key=lambda s: abs(s.t - t_hit))
        lat, lon, _ = interpolate_gps(gps, shock.t)
        return Location(lat, lon, speed, True, shock.magnitude_ms2, t_hit)
    lat, lon, _ = interpolate_gps(gps, t_hit)
    return Location(lat, lon, speed, False, None, t_hit)
