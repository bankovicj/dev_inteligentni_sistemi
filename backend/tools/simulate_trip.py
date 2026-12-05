"""Generate a synthetic telemetry.json (GPS ~1 Hz + accelerometer ~50 Hz) along a route.

For a video recorded without sensors: the car is assumed to drive along the route at a
constant speed for the duration of the video, and to drive over a pothole at each second
given in --hits (read those seconds by watching the video). By default the whole route is
driven; with --speed only its first speed x duration meters are.

    python -m tools.simulate_trip --route ../sample_data/routes/bulevar-nemanjica.json \\
        --duration 120 --hits 12.4,37.9 --out ../sample_data/trips/dev1/telemetry.json

The route file is a JSON list of [lat, lon] points in driving order.
"""

import argparse
import bisect
import json
import math
import random
from datetime import datetime, timezone
from pathlib import Path

from app.services.clustering import haversine_m

GRAVITY_MS2 = 9.81
METERS_PER_DEG_LAT = 111_320.0

# Shape of a simulated pothole hit: damped oscillation added to the vertical axis.
HIT_FREQ_HZ = 12.0
HIT_DECAY_S = 0.08
HIT_LENGTH_S = 0.5


def cumulative_m(route: list[list[float]]) -> list[float]:
    """Distance (m) from the route start to each route point."""
    dist = [0.0]
    for (lat1, lon1), (lat2, lon2) in zip(route, route[1:]):
        dist.append(dist[-1] + haversine_m(lat1, lon1, lat2, lon2))
    return dist


def point_at(route: list[list[float]], cum: list[float], s: float) -> tuple[float, float]:
    """Point at distance s (m) from the route start, linearly interpolated."""
    s = min(max(s, 0.0), cum[-1])
    i = min(bisect.bisect_right(cum, s), len(route) - 1)
    seg = cum[i] - cum[i - 1]
    f = (s - cum[i - 1]) / seg if seg > 0 else 0.0
    (lat1, lon1), (lat2, lon2) = route[i - 1], route[i]
    return lat1 + f * (lat2 - lat1), lon1 + f * (lon2 - lon1)


def _hit_ms2(t: float, hits: list[float], strength: float) -> float:
    total = 0.0
    for h in hits:
        d = t - h
        if 0 <= d < HIT_LENGTH_S:
            total += strength * math.exp(-d / HIT_DECAY_S) * math.sin(2 * math.pi * HIT_FREQ_HZ * d)
    return total


def simulate(
    route: list[list[float]],
    duration_s: float,
    hits: list[float] | None = None,
    started_at: datetime | None = None,
    seed: int = 0,
    gps_hz: float = 1.0,
    accel_hz: float = 50.0,
    gps_noise_m: float = 2.0,
    accel_noise_ms2: float = 0.25,
    hit_strength_ms2: float = 8.0,
    speed_mps: float | None = None,
) -> dict:
    """Build a telemetry v1 dict for a drive along `route` lasting `duration_s` seconds.

    Without `speed_mps` the whole route is driven; with it, only the first speed x duration meters.
    """
    hits = sorted(hits or [])
    if len(route) < 2:
        raise ValueError("Route needs at least 2 points")
    if duration_s <= 0:
        raise ValueError("Duration must be positive")
    if any(h < 0 or h > duration_s for h in hits):
        raise ValueError("Every hit must be within the video duration")

    rng = random.Random(seed)
    started_at = started_at or datetime.now(timezone.utc).replace(microsecond=0)
    cum = cumulative_m(route)
    speed = speed_mps if speed_mps is not None else cum[-1] / duration_s
    if speed <= 0 or speed * duration_s > cum[-1] + 1e-6:
        raise ValueError(f"Route is {cum[-1]:.0f} m long, too short for {duration_s:.0f} s at {speed:.1f} m/s")

    gps = []
    for i in range(int(duration_s * gps_hz) + 1):
        t = i / gps_hz
        lat, lon = point_at(route, cum, speed * t)
        lat += rng.gauss(0, gps_noise_m) / METERS_PER_DEG_LAT
        lon += rng.gauss(0, gps_noise_m) / (METERS_PER_DEG_LAT * math.cos(math.radians(lat)))
        gps.append({
            "t": round(t, 3),
            "lat": round(lat, 7),
            "lon": round(lon, 7),
            "speed_mps": round(max(0.0, speed + rng.gauss(0, 0.2)), 2),
            "accuracy_m": round(rng.uniform(3.0, 6.0), 1),
        })

    accel = []
    for i in range(int(duration_s * accel_hz) + 1):
        t = i / accel_hz
        accel.append({
            "t": round(t, 3),
            "x": round(rng.gauss(0, accel_noise_ms2), 3),
            "y": round(rng.gauss(0, accel_noise_ms2), 3),
            "z": round(GRAVITY_MS2 + rng.gauss(0, accel_noise_ms2) + _hit_ms2(t, hits, hit_strength_ms2), 3),
        })

    return {
        "version": 1,
        "source": "simulator",
        "started_at": started_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "gps": gps,
        "accel": accel,
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Generate synthetic telemetry.json along a route.")
    p.add_argument("--route", required=True, type=Path, help="JSON list of [lat, lon] points")
    p.add_argument("--duration", required=True, type=float, help="video duration in seconds")
    p.add_argument("--hits", default="", help="comma-separated seconds of pothole hits, e.g. 12.4,37.9")
    p.add_argument("--out", type=Path, default=Path("telemetry.json"))
    p.add_argument("--started-at", help="ISO 8601 start time (default: now)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--gps-noise-m", type=float, default=2.0)
    p.add_argument("--hit-strength", type=float, default=8.0, help="peak of a hit, m/s^2")
    p.add_argument("--speed", type=float, help="constant speed in m/s (default: whole route in --duration)")
    args = p.parse_args()

    route = json.loads(args.route.read_text(encoding="utf-8"))
    hits = [float(h) for h in args.hits.split(",") if h.strip()]
    started_at = datetime.fromisoformat(args.started_at.replace("Z", "+00:00")) if args.started_at else None
    try:
        telemetry = simulate(
            route, args.duration, hits, started_at=started_at, seed=args.seed,
            gps_noise_m=args.gps_noise_m, hit_strength_ms2=args.hit_strength, speed_mps=args.speed,
        )
    except ValueError as e:
        p.error(str(e))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(telemetry, separators=(",", ":")), encoding="utf-8")
    speed = args.speed or cumulative_m(route)[-1] / args.duration
    print(
        f"{args.out}: {len(telemetry['gps'])} GPS, {len(telemetry['accel'])} accel, "
        f"{len(hits)} hits, {speed * args.duration:.0f} m at {speed:.1f} m/s"
    )


if __name__ == "__main__":
    main()
