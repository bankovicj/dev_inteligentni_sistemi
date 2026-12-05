import httpx2 as httpx
import pytest

from app.services import geocoding
from app.services.geocoding import NominatimGeocoder, Place, parse_nominatim, road_type

# Real Nominatim reply (format=jsonv2, zoom=17, accept-language=sr-Latn) for a street in Niš
KONRADA_ZILNIKA = {
    "category": "highway", "type": "residential", "name": "Konrada Žilnika",
    "address": {"road": "Konrada Žilnika", "quarter": "Krive livade", "neighbourhood": "Niš (Medijana)",
                "suburb": "Gradska opština Medijana", "city": "Niš", "municipality": "Grad Niš",
                "country": "Srbija", "country_code": "rs"},
}


def test_parse_street_district_and_road_type():
    assert parse_nominatim(KONRADA_ZILNIKA) == Place("Konrada Žilnika", "Medijana", "residential")


def test_parse_point_that_is_not_on_a_road():
    data = {"category": "building", "type": "yes", "name": "Zgrada",
            "address": {"road": "Vojvode Mišića", "city_district": "Palilula"}}
    assert parse_nominatim(data) == Place("Vojvode Mišića", "Palilula", "unknown")
    assert parse_nominatim({"category": "place", "address": {}}) == Place(None, None, "unknown")


@pytest.mark.parametrize("osm, expected", [
    ("motorway", "primary"), ("trunk", "primary"), ("primary_link", "primary"), ("secondary", "secondary"),
    ("tertiary_link", "tertiary"), ("living_street", "residential"), ("unclassified", "residential"),
    ("service", "other"), ("footway", "other"), (None, "unknown"),
])
def test_road_type(osm, expected):
    assert road_type(osm) == expected


class FakeClock:
    def __init__(self):
        self.now = 100.0
        self.slept = []

    def __call__(self):
        return self.now

    def sleep(self, s):
        self.slept.append(round(s, 3))
        self.now += s


def make_geocoder(handler):
    requests = []

    def record(request):
        requests.append(request)
        return handler(request)

    clock = FakeClock()
    client = httpx.Client(transport=httpx.MockTransport(record))
    return NominatimGeocoder("test-agent", client=client, clock=clock, sleep=clock.sleep), requests, clock


def test_cache_by_rounded_coordinates_and_one_request_per_second():
    geo, requests, clock = make_geocoder(lambda r: httpx.Response(200, json=KONRADA_ZILNIKA))
    a = geo.reverse(43.319912, 21.913996)
    b = geo.reverse(43.319938, 21.914004)  # ~3 m away: same cache key (43.3199, 21.914)
    assert a == b == Place("Konrada Žilnika", "Medijana", "residential")
    assert len(requests) == 1
    assert requests[0].url.params["lat"] == "43.3199" and requests[0].url.params["accept-language"] == "sr-Latn"
    clock.now += 0.3
    geo.reverse(43.3300, 21.9000)
    assert len(requests) == 2 and clock.slept == [0.7]  # waited for the rest of the second


def test_failures_return_none_and_are_retried_later():
    replies = iter([httpx.Response(503), httpx.Response(200, json=KONRADA_ZILNIKA)])
    geo, requests, _ = make_geocoder(lambda r: next(replies))
    assert geo.reverse(43.32, 21.91) is None
    assert geo.reverse(43.32, 21.91) == Place("Konrada Žilnika", "Medijana", "residential")
    assert len(requests) == 2


def test_unable_to_geocode_is_cached():
    geo, requests, _ = make_geocoder(lambda r: httpx.Response(200, json={"error": "Unable to geocode"}))
    assert geo.reverse(0.0, 0.0) is None and geo.reverse(0.0, 0.0) is None
    assert len(requests) == 1


def test_none_mode_makes_no_requests(monkeypatch):
    monkeypatch.setattr(geocoding.settings, "geocoder", "none")
    monkeypatch.setattr(geocoding, "NominatimGeocoder", None)  # would fail if used
    assert geocoding.reverse(43.32, 21.91) is None
