"""Spatial clustering of located detections into unique damages (pure functions)."""

import math
from collections import Counter
from dataclasses import dataclass
from typing import Any

from app.config import CLUSTER_RADIUS_M

EARTH_RADIUS_M = 6_371_000.0


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS84 points, in meters."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = phi2 - phi1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def damage_group(damage_class: str) -> str:
    """Potholes and cracks are clustered separately: 'pothole' or 'crack'."""
    return "pothole" if damage_class == "pothole" else "crack"


@dataclass
class Cluster:
    """A damage as seen by the clustering: centroid weighted by detection confidence."""

    group: str
    lat: float
    lon: float
    weight: float  # sum of confidences of its detections
    ref: Any = None  # the damage this cluster stands for (e.g. its database id)


def assign(
    lat: float,
    lon: float,
    damage_class: str,
    confidence: float,
    clusters: list[Cluster],
    radius_m: float = CLUSTER_RADIUS_M,
) -> tuple[Cluster, bool]:
    """Attach a located detection to the nearest cluster of the same group within `radius_m`.

    The centroid moves to the confidence-weighted mean. Without such a cluster a new one is
    appended to `clusters`. Returns (cluster, is_new).
    """
    group = damage_group(damage_class)
    nearest, nearest_d = None, math.inf
    for c in clusters:
        if c.group != group:
            continue
        d = haversine_m(lat, lon, c.lat, c.lon)
        if d <= radius_m and d < nearest_d:
            nearest, nearest_d = c, d
    if nearest is None:
        cluster = Cluster(group, lat, lon, confidence)
        clusters.append(cluster)
        return cluster, True
    w = nearest.weight + confidence
    nearest.lat = (nearest.lat * nearest.weight + lat * confidence) / w
    nearest.lon = (nearest.lon * nearest.weight + lon * confidence) / w
    nearest.weight = w
    return nearest, False


def looked_at(points: list[tuple[float, float]], damages: list[tuple[Any, float, float]],
              radius_m: float) -> set:
    """Ids of damages within radius_m of any of the points (places the camera looked at).

    damages: (id, lat, lon). A bounding box around the points skips far-away damages quickly.
    """
    if not points or not damages:
        return set()
    pad_lat = radius_m / 111_320.0
    pad_lon = pad_lat / max(math.cos(math.radians(points[0][0])), 0.1)
    lat_lo, lat_hi = min(p[0] for p in points) - pad_lat, max(p[0] for p in points) + pad_lat
    lon_lo, lon_hi = min(p[1] for p in points) - pad_lon, max(p[1] for p in points) + pad_lon
    found = set()
    for ref, lat, lon in damages:
        if lat_lo <= lat <= lat_hi and lon_lo <= lon <= lon_hi and any(
                haversine_m(lat, lon, p_lat, p_lon) <= radius_m for p_lat, p_lon in points):
            found.add(ref)
    return found


def dominant_class(detections: list[tuple[str, float]]) -> str:
    """Most frequent class among (damage_class, confidence) pairs; ties go to the higher confidence."""
    counts = Counter(cls for cls, _ in detections)
    best_conf = {cls: max(c for k, c in detections if k == cls) for cls in counts}
    return max(counts, key=lambda cls: (counts[cls], best_conf[cls]))
