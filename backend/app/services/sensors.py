"""Telemetry parsing, GPS interpolation and accelerometer shock detection (pure functions)."""

import bisect
import math
from dataclasses import dataclass
from datetime import datetime, timezone

import numpy as np

from app.config import SHOCK_MEDIAN_WINDOW_S, SHOCK_MERGE_S, SHOCK_THRESHOLD_MS2
from app.services.clustering import haversine_m


class TelemetryError(ValueError):
    """Invalid telemetry; the message is shown to the user (Serbian)."""


@dataclass
class GpsPoint:
    t: float
    lat: float
    lon: float
    speed_mps: float
    accuracy_m: float | None = None


@dataclass
class AccelSample:
    t: float
    x: float
    y: float
    z: float


@dataclass
class Telemetry:
    started_at: datetime  # UTC
    source: str | None
    gps: list[GpsPoint]
    accel: list[AccelSample]


@dataclass
class Shock:
    t: float
    magnitude_ms2: float  # peak |a_dyn|


def _number(item: dict, key: str, where: str, required: bool = True) -> float | None:
    value = item.get(key)
    if value is None:
        if required:
            raise TelemetryError(f"Telemetrija: u {where} nedostaje polje '{key}'")
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise TelemetryError(f"Telemetrija: polje '{key}' u {where} mora biti broj")
    return float(value)


def _parse_time(value) -> datetime:
    if not isinstance(value, str):
        raise TelemetryError("Telemetrija: 'started_at' mora biti vreme u ISO 8601 formatu")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as e:
        raise TelemetryError("Telemetrija: 'started_at' mora biti vreme u ISO 8601 formatu") from e
    # without an offset the time is taken as UTC
    return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _fill_speeds(points: list[dict]) -> None:
    """Speed from neighbouring positions where the phone did not report it."""
    for i, p in enumerate(points):
        if p["speed_mps"] is not None:
            continue
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        dt = b["t"] - a["t"]
        p["speed_mps"] = haversine_m(a["lat"], a["lon"], b["lat"], b["lon"]) / dt if dt > 0 else 0.0


def parse_telemetry(data: dict, video_offset_s: float = 0.0) -> Telemetry:
    """Validate telemetry v1 and return it sorted by time, shifted to video time (t + video_offset_s)."""
    if not isinstance(data, dict):
        raise TelemetryError("Telemetrija mora biti JSON objekat")
    if data.get("version") != 1:
        raise TelemetryError("Telemetrija: podržana je samo verzija 1 ('version': 1)")
    started_at = _parse_time(data.get("started_at"))

    gps_raw = data.get("gps")
    if not isinstance(gps_raw, list) or len(gps_raw) < 2:
        raise TelemetryError("Telemetrija: potrebne su bar 2 GPS tačke ('gps')")
    points = []
    for i, g in enumerate(gps_raw):
        where = f"gps[{i}]"
        if not isinstance(g, dict):
            raise TelemetryError(f"Telemetrija: {where} mora biti objekat")
        lat, lon = _number(g, "lat", where), _number(g, "lon", where)
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise TelemetryError(f"Telemetrija: koordinate u {where} nisu ispravne")
        points.append({
            "t": _number(g, "t", where) + video_offset_s, "lat": lat, "lon": lon,
            "speed_mps": _number(g, "speed_mps", where, required=False),
            "accuracy_m": _number(g, "accuracy_m", where, required=False),
        })
    points.sort(key=lambda p: p["t"])
    _fill_speeds(points)

    accel_raw = data.get("accel") or []
    if not isinstance(accel_raw, list):
        raise TelemetryError("Telemetrija: 'accel' mora biti lista")
    accel = []
    for i, a in enumerate(accel_raw):
        where = f"accel[{i}]"
        if not isinstance(a, dict):
            raise TelemetryError(f"Telemetrija: {where} mora biti objekat")
        accel.append(AccelSample(_number(a, "t", where) + video_offset_s,
                                 _number(a, "x", where), _number(a, "y", where), _number(a, "z", where)))
    accel.sort(key=lambda a: a.t)

    source = data.get("source") if isinstance(data.get("source"), str) else None
    return Telemetry(started_at, source, [GpsPoint(**p) for p in points], accel)


def interpolate_gps(gps: list[GpsPoint], t: float) -> tuple[float, float, float]:
    """(lat, lon, speed) at time t, linear between GPS points; clamped to the first/last point."""
    if t <= gps[0].t:
        return gps[0].lat, gps[0].lon, gps[0].speed_mps
    if t >= gps[-1].t:
        return gps[-1].lat, gps[-1].lon, gps[-1].speed_mps
    i = bisect.bisect_right([p.t for p in gps], t)
    a, b = gps[i - 1], gps[i]
    f = (t - a.t) / (b.t - a.t) if b.t > a.t else 0.0
    return (a.lat + f * (b.lat - a.lat), a.lon + f * (b.lon - a.lon),
            a.speed_mps + f * (b.speed_mps - a.speed_mps))


def detect_shocks(
    accel: list[AccelSample],
    threshold_ms2: float = SHOCK_THRESHOLD_MS2,
    merge_s: float = SHOCK_MERGE_S,
    median_window_s: float = SHOCK_MEDIAN_WINDOW_S,
) -> list[Shock]:
    """Shocks in the accelerometer signal.

    a = sqrt(x^2 + y^2 + z^2) does not depend on how the phone is mounted; subtracting its
    running median removes gravity and slow changes (braking, turns). Samples with
    |a_dyn| > threshold are peaks; peaks closer than `merge_s` form one shock.
    """
    if len(accel) < 3:
        return []
    t = np.array([a.t for a in accel])
    mag = np.sqrt(np.array([a.x * a.x + a.y * a.y + a.z * a.z for a in accel]))
    dt = float(np.median(np.diff(t))) or 0.02
    half = max(1, int(round(median_window_s / dt / 2)))
    padded = np.pad(mag, half, mode="edge")
    median = np.median(np.lib.stride_tricks.sliding_window_view(padded, 2 * half + 1), axis=1)
    dyn = np.abs(mag - median)

    shocks: list[Shock] = []
    last_peak_t = -math.inf
    for i in np.flatnonzero(dyn > threshold_ms2):
        if shocks and t[i] - last_peak_t <= merge_s:
            if dyn[i] > shocks[-1].magnitude_ms2:
                shocks[-1] = Shock(float(t[i]), float(dyn[i]))
        else:
            shocks.append(Shock(float(t[i]), float(dyn[i])))
        last_peak_t = t[i]
    return shocks


def distance_m(gps: list[GpsPoint]) -> float:
    """Driven distance: sum of distances between consecutive GPS points."""
    return sum(haversine_m(a.lat, a.lon, b.lat, b.lon) for a, b in zip(gps, gps[1:]))


def thin_route(gps: list[GpsPoint], max_points: int) -> list[list[float]]:
    """At most `max_points` [lat, lon] points, evenly spaced, always keeping the last one."""
    if len(gps) <= max_points:
        idx = range(len(gps))
    else:
        step = (len(gps) - 1) / (max_points - 1)
        idx = sorted({round(i * step) for i in range(max_points)})
    return [[gps[i].lat, gps[i].lon] for i in idx]
