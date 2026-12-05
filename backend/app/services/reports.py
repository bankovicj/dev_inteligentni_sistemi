"""Reports to the road authority: the automatic-report rule and the report text (a template, no LLM).

Both are pure functions of a damage, so the same damage always gives the same text.
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.config import REPORT_TIMEZONE, settings
from app.models import Damage, DamageStatus

CLASS_SR = {
    "pothole": "udarna rupa",
    "alligator_crack": "mrežasta pukotina",
    "transverse_crack": "poprečna pukotina",
    "longitudinal_crack": "uzdužna pukotina",
}
LEVEL_SR = {"low": "niska", "medium": "srednja", "high": "visoka"}

# What to do, by damage class and severity level
RECOMMENDATIONS = {
    "pothole": {
        "high": "hitna sanacija udarne rupe; do popravke privremeno obeležiti mesto",
        "medium": "sanirati udarnu rupu u narednom ciklusu krpljenja",
        "low": "pratiti stanje i sanirati pri redovnom krpljenju",
    },
    "alligator_crack": {
        "high": "obnova habajućeg sloja na oštećenoj površini; mrežaste pukotine brzo prelaze u udarne rupe",
        "medium": "uvrstiti u plan presvlačenja kolovoza",
        "low": "pratiti stanje; uvrstiti u plan redovnog održavanja",
    },
    "transverse_crack": {
        "high": "zalivanje pukotine pre zime, da voda i mraz ne prošire oštećenje",
        "medium": "zalivanje pukotine u okviru redovnog održavanja",
        "low": "uvrstiti u plan redovnog održavanja",
    },
    "longitudinal_crack": {
        "high": "zalivanje pukotine pre zime, da voda i mraz ne prošire oštećenje",
        "medium": "zalivanje pukotine u okviru redovnog održavanja",
        "low": "uvrstiti u plan redovnog održavanja",
    },
}


def should_auto_report(damage: Damage, enabled: bool | None = None, min_severity: float | None = None,
                       min_trips: int | None = None) -> bool:
    """Automatic report: a new, severe damage that a shock or another trip confirms.

    The confirmation keeps a false detection from a single frame from being reported.
    Parameters default to the AUTO_REPORT_* settings.
    """
    enabled = settings.auto_report_enabled if enabled is None else enabled
    min_severity = settings.auto_report_min_severity if min_severity is None else min_severity
    min_trips = settings.auto_report_min_trips if min_trips is None else min_trips
    return (
        enabled
        and damage.status == DamageStatus.new
        and damage.severity_score >= min_severity
        and (damage.confirmed or damage.trips_count >= min_trips)
    )


def plural(n: int, one: str, few: str, many: str) -> str:
    """Serbian plural form for a count: 1, 21 -> one; 2-4, 22-24 -> few; else many (11-14 too)."""
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def _decimal(x: float, digits: int = 1) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def _local(dt: datetime) -> datetime:
    """Stored times are UTC (SQLite returns them without a time zone) -> local time for the text."""
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(ZoneInfo(REPORT_TIMEZONE))


def build_report(damage: Damage, image_url: str | None, created_at: datetime, auto: bool) -> str:
    """Report text by the fixed template, with dates in local time."""
    street = damage.street or "nepoznata ulica"
    district = damage.district or "Niš"
    lat, lon = f"{damage.lat:.5f}", f"{damage.lon:.5f}"
    n_det, n_trips = damage.detections_count, damage.trips_count
    evidence = (f"{n_det} {plural(n_det, 'detekcija', 'detekcije', 'detekcija')} "
                f"u {n_trips} {plural(n_trips, 'vožnji', 'vožnje', 'vožnji')}; ")
    if damage.confirmed and damage.max_shock_ms2 is not None:
        evidence += f"potvrđeno udarom {_decimal(damage.max_shock_ms2)} m/s²"
    else:
        evidence += "bez potvrde udarom"
    level = damage.severity_level.value
    lines = [
        f"Predmet: Prijava oštećenja kolovoza – {street}, {district}",
        "",
        f"Vrsta oštećenja: {CLASS_SR[damage.damage_class.value]}",
        f"Lokacija: {street}, {district}; koordinate {lat}, {lon}",
        f"Mapa: https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=19/{lat}/{lon}",
        f"Ozbiljnost: {LEVEL_SR[level]} ({damage.severity_score:.0f}/100), prioritet {damage.priority_score:.0f}/100",
        f"Dokazi: {evidence}",
        f"Prvi put uočeno: {_local(damage.first_seen_at):%d.%m.%Y.}, "
        f"poslednji put: {_local(damage.last_seen_at):%d.%m.%Y.}",
        f"Fotografija: {image_url or 'nije dostupna'}",
        f"Preporuka: {RECOMMENDATIONS[damage.damage_class.value][level]}",
        "",
        f"Prijavu je {'automatski generisao' if auto else 'generisao'} sistem RupAI "
        f"{_local(created_at):%d.%m.%Y. %H:%M}.",
    ]
    return "\n".join(lines)
