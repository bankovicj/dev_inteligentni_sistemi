from datetime import datetime, timezone

import pytest

from app.models import Damage, DamageClass, DamageStatus, RoadType, SeverityLevel
from app.services.reports import LEVEL_SR, RECOMMENDATIONS, build_report, plural, should_auto_report


def damage(**kw) -> Damage:
    fields = dict(
        id=12, lat=43.318771, lon=21.901024, damage_class=DamageClass.pothole, status=DamageStatus.new,
        severity_score=72.4, severity_level=SeverityLevel.high, priority_score=68.1, detections_count=4,
        trips_count=2, confirmed=True, max_confidence=0.81, max_area_ratio=0.02, max_shock_ms2=7.86,
        street="Bulevar Nemanjića", district="Medijana", road_type=RoadType.secondary,
        # as read back from SQLite: UTC without a time zone
        first_seen_at=datetime(2026, 12, 1, 9, 12, 44), last_seen_at=datetime(2026, 12, 5, 23, 30),
    )
    fields.update(kw)
    return Damage(**fields)


# ---- automatic report rule ----

@pytest.mark.parametrize("kw, expected", [
    ({}, True),
    ({"severity_score": 65.0}, True),  # threshold is inclusive
    ({"severity_score": 64.9}, False),
    ({"confirmed": False, "trips_count": 2}, True),  # another trip confirms it instead of a shock
    ({"confirmed": False, "trips_count": 1}, False),  # a single unconfirmed sighting is never reported
    ({"confirmed": True, "trips_count": 1}, True),
    ({"status": DamageStatus.reported}, False),  # already reported (automatically or by hand)
    ({"status": DamageStatus.in_repair}, False),
    ({"status": DamageStatus.rejected}, False),
])
def test_auto_report_rule(kw, expected):
    assert should_auto_report(damage(**kw), enabled=True, min_severity=65, min_trips=2) is expected


def test_auto_report_can_be_switched_off_and_uses_settings_by_default(monkeypatch):
    from app.config import settings
    assert should_auto_report(damage(), enabled=False) is False
    monkeypatch.setattr(settings, "auto_report_min_severity", 80.0)
    assert should_auto_report(damage()) is False
    monkeypatch.setattr(settings, "auto_report_min_severity", 65.0)
    monkeypatch.setattr(settings, "auto_report_min_trips", 3)
    assert should_auto_report(damage(confirmed=False)) is False


# ---- report text ----

@pytest.mark.parametrize("n, word", [(1, "one"), (2, "few"), (4, "few"), (5, "many"), (11, "many"), (12, "many"),
                                     (14, "many"), (21, "one"), (22, "few"), (25, "many"), (111, "many")])
def test_serbian_plural(n, word):
    assert plural(n, "one", "few", "many") == word


def test_report_text_for_a_known_damage():
    created = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)
    text = build_report(damage(), "/media/frames/88.jpg", created, auto=True)
    assert text == """Predmet: Prijava oštećenja kolovoza – Bulevar Nemanjića, Medijana

Vrsta oštećenja: udarna rupa
Lokacija: Bulevar Nemanjića, Medijana; koordinate 43.31877, 21.90102
Mapa: https://www.openstreetmap.org/?mlat=43.31877&mlon=21.90102#map=19/43.31877/21.90102
Ozbiljnost: visoka (72/100), prioritet 68/100
Dokazi: 4 detekcije u 2 vožnje; potvrđeno udarom 7,9 m/s²
Prvi put uočeno: 01.12.2026., poslednji put: 06.12.2026.
Fotografija: /media/frames/88.jpg
Preporuka: hitna sanacija udarne rupe; do popravke privremeno obeležiti mesto

Prijavu je automatski generisao sistem RupAI 05.12.2026. 11:00."""
    # 23:30 UTC on 5 Dec is already 6 Dec in Niš; the report time is local too (UTC+1 in winter)


def test_report_text_without_street_shock_or_photo_and_in_summer_time():
    d = damage(street=None, district=None, confirmed=False, max_shock_ms2=None, detections_count=1, trips_count=1,
               damage_class=DamageClass.transverse_crack, severity_level=SeverityLevel.low, severity_score=20.0,
               priority_score=13.0)
    text = build_report(d, None, datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc), auto=False)
    assert text.startswith("Predmet: Prijava oštećenja kolovoza – nepoznata ulica, Niš\n")
    assert "Vrsta oštećenja: poprečna pukotina\n" in text
    assert "Dokazi: 1 detekcija u 1 vožnji; bez potvrde udarom\n" in text
    assert "Fotografija: nije dostupna\n" in text
    assert text.endswith("Prijavu je generisao sistem RupAI 01.07.2026. 12:00.")  # UTC+2 in summer


def test_every_class_and_level_has_a_recommendation():
    for damage_class in DamageClass:
        assert set(RECOMMENDATIONS[damage_class.value]) == set(LEVEL_SR) == {lvl.value for lvl in SeverityLevel}
