"""Reverse geocoding: coordinates -> street, district and road type (OpenStreetMap Nominatim).

Nominatim's usage policy allows at most 1 request per second and requires an application
identifier (User-Agent). Results are cached by coordinates rounded to 4 decimals (~10 m).
A failed request returns None: a trip is never failed because the geocoder is unreachable.
"""

import logging
import threading
import time
from dataclasses import dataclass

import httpx2 as httpx

from app.config import GEOCODE_CACHE_DECIMALS, NOMINATIM_MIN_INTERVAL_S, NOMINATIM_URL, settings

log = logging.getLogger(__name__)

# OSM highway=* -> road type used for priority
ROAD_TYPES = {
    "motorway": "primary", "trunk": "primary", "primary": "primary",
    "secondary": "secondary",
    "tertiary": "tertiary",
    "residential": "residential", "living_street": "residential", "unclassified": "residential",
}
DISTRICT_PREFIXES = ("Gradska opština ", "Opština ")


@dataclass(frozen=True)
class Place:
    street: str | None
    district: str | None
    road_type: str  # RoadType value


def road_type(osm_highway: str | None) -> str:
    """OSM highway value -> RoadType value; *_link roads count as the road they connect."""
    if not osm_highway:
        return "unknown"
    return ROAD_TYPES.get(osm_highway.removesuffix("_link"), "other")


def parse_nominatim(data: dict) -> Place:
    """Nominatim reverse response (format=jsonv2, addressdetails=1) -> Place."""
    address = data.get("address") or {}
    is_road = data.get("category") == "highway"
    street = address.get("road") or (data.get("name") if is_road else None) or None
    district = address.get("city_district") or address.get("suburb")
    if district:
        for prefix in DISTRICT_PREFIXES:
            district = district.removeprefix(prefix)
    return Place(street, district or None, road_type(data.get("type")) if is_road else "unknown")


class NominatimGeocoder:
    """Nominatim client with a cache and a 1 request/second limit (shared by all threads)."""

    def __init__(self, user_agent: str, url: str = NOMINATIM_URL, min_interval_s: float = NOMINATIM_MIN_INTERVAL_S,
                 client: httpx.Client | None = None, clock=time.monotonic, sleep=time.sleep):
        self.url = url
        self.min_interval_s = min_interval_s
        self.client = client or httpx.Client(timeout=10, headers={"User-Agent": user_agent})
        self.clock, self.sleep = clock, sleep
        self.cache: dict[tuple[float, float], Place | None] = {}
        self.lock = threading.Lock()
        self.last_request = float("-inf")

    def reverse(self, lat: float, lon: float) -> Place | None:
        key = (round(lat, GEOCODE_CACHE_DECIMALS), round(lon, GEOCODE_CACHE_DECIMALS))
        with self.lock:
            if key in self.cache:
                return self.cache[key]
            wait = self.last_request + self.min_interval_s - self.clock()
            if wait > 0:
                self.sleep(wait)
            self.last_request = self.clock()
            try:
                r = self.client.get(self.url, params={
                    "lat": key[0], "lon": key[1], "format": "jsonv2", "zoom": 17,
                    "addressdetails": 1, "accept-language": "sr-Latn",
                })
                r.raise_for_status()
                data = r.json()
            except (httpx.HTTPError, ValueError) as e:
                log.warning("Reverse geocoding %s failed: %s", key, e)
                return None  # not cached: may work next time
            place = None if "error" in data else parse_nominatim(data)
            self.cache[key] = place
            return place


_geocoder: NominatimGeocoder | None = None


def reverse(lat: float, lon: float) -> Place | None:
    """Street, district and road type at a point; None with GEOCODER=none or on failure."""
    global _geocoder
    if settings.geocoder == "none":
        return None
    if _geocoder is None:
        _geocoder = NominatimGeocoder(settings.nominatim_user_agent)
    return _geocoder.reverse(lat, lon)
