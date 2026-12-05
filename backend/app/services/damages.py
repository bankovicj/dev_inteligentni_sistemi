"""Damage queries, aggregates and statistics (database access)."""

from collections import defaultdict

from sqlmodel import Session, func, select

from app.config import FIXED_SUGGEST_MISSES

from app.models import (
    Damage,
    DamageClass,
    DamageStatus,
    Detection,
    RoadType,
    SeverityLevel,
    Trip,
    utcnow,
)
from app.schemas import media_url
from app.services.clustering import dominant_class
from app.services.geocoding import Place
from app.services.reports import build_report
from app.services.scoring import priority, severity, severity_level

# Shown on the map by default; fixed and rejected damages are hidden
ACTIVE_STATUSES = [DamageStatus.new, DamageStatus.reported, DamageStatus.in_repair]

SORT_COLUMNS = {
    "priority": Damage.priority_score,
    "severity": Damage.severity_score,
    "last_seen": Damage.last_seen_at,
}

TOP_STREETS = 5


def list_damages(
    session: Session,
    statuses: list[DamageStatus] | None = None,
    classes: list[DamageClass] | None = None,
    min_severity: float | None = None,
    confirmed: bool | None = None,
    district: str | None = None,
    fixed_suggested: bool | None = None,
    sort: str = "priority",
    limit: int = 500,
) -> list[Damage]:
    q = select(Damage).where(Damage.status.in_(statuses or ACTIVE_STATUSES))
    if classes:
        q = q.where(Damage.damage_class.in_(classes))
    if min_severity is not None:
        q = q.where(Damage.severity_score >= min_severity)
    if confirmed is not None:
        q = q.where(Damage.confirmed == confirmed)
    if district:
        q = q.where(Damage.district == district)
    if fixed_suggested is not None:
        # the suggestion exists only for active damages
        q = q.where((Damage.missed_trips >= FIXED_SUGGEST_MISSES) & Damage.status.in_(ACTIVE_STATUSES)
                    if fixed_suggested else Damage.missed_trips < FIXED_SUGGEST_MISSES)
    q = q.order_by(SORT_COLUMNS[sort].desc(), Damage.id).limit(limit)
    return list(session.exec(q).all())


def image_paths(session: Session, damages: list[Damage]) -> dict[int, str]:
    """Photo (best detection frame) of each damage that has one, in a single query."""
    ids = [d.best_detection_id for d in damages if d.best_detection_id is not None]
    if not ids:
        return {}
    rows = session.exec(select(Detection.id, Detection.image_path).where(Detection.id.in_(ids))).all()
    by_detection = {det_id: path for det_id, path in rows if path}
    return {d.id: by_detection[d.best_detection_id] for d in damages if d.best_detection_id in by_detection}


def detections_of(session: Session, damage_id: int) -> list[Detection]:
    q = select(Detection).where(Detection.damage_id == damage_id).order_by(Detection.seen_at, Detection.id)
    return list(session.exec(q).all())


def refresh_damage(session: Session, damage: Damage) -> None:
    """Recompute aggregates, class, photo, severity and priority of a damage from its detections."""
    dets = detections_of(session, damage.id)
    if not dets:
        return
    shocks = [d.shock_ms2 for d in dets if d.shock_ms2 is not None]
    damage.detections_count = len(dets)
    damage.trips_count = len({d.trip_id for d in dets})
    damage.confirmed = any(d.confirmed for d in dets)
    damage.max_confidence = max(d.confidence for d in dets)
    damage.max_area_ratio = max(d.area_ratio for d in dets)
    damage.max_shock_ms2 = max(shocks) if shocks else None
    damage.damage_class = DamageClass(dominant_class([(d.damage_class.value, d.confidence) for d in dets]))
    damage.first_seen_at = min(d.seen_at for d in dets)
    damage.last_seen_at = max(d.seen_at for d in dets)
    damage.best_detection_id = max(dets, key=lambda d: (d.confidence * d.area_ratio, d.id)).id
    damage.severity_score = severity(damage.damage_class.value, damage.max_area_ratio, damage.max_shock_ms2,
                                     damage.trips_count)
    damage.severity_level = SeverityLevel(severity_level(damage.severity_score))
    damage.priority_score = priority(damage.severity_score, damage.road_type.value)
    damage.updated_at = utcnow()
    session.add(damage)


def apply_place(damage: Damage, place: Place) -> None:
    """Street, district and road type from reverse geocoding (priority depends on the road type)."""
    damage.street, damage.district, damage.road_type = place.street, place.district, RoadType(place.road_type)


def make_report(session: Session, damage: Damage, auto: bool) -> Damage:
    """Generate (or regenerate) the report text; a new damage becomes reported."""
    now = utcnow()
    image = image_paths(session, [damage]).get(damage.id)
    damage.report_text = build_report(damage, media_url(image), now, auto)
    damage.report_created_at = now
    damage.report_auto = auto
    if damage.status == DamageStatus.new:
        damage.status = DamageStatus.reported
    damage.updated_at = now
    session.add(damage)
    return damage


def set_status(session: Session, damage: Damage, status: DamageStatus) -> Damage:
    damage.status = status
    damage.updated_at = utcnow()
    session.add(damage)
    session.commit()
    session.refresh(damage)
    return damage


def stats(session: Session) -> dict:
    """Totals per class, severity and status (all damages) and streets with most active damages."""

    def count_by(column, enum):
        counts = dict(session.exec(select(column, func.count()).group_by(column)).all())
        return {member: counts.get(member, 0) for member in enum}

    streets: dict[tuple[str, str | None], list[float]] = defaultdict(list)
    rows = session.exec(
        select(Damage.street, Damage.district, Damage.severity_score)
        .where(Damage.status.in_(ACTIVE_STATUSES), Damage.street.is_not(None))
    ).all()
    for street, district, score in rows:
        streets[(street, district)].append(score)
    top = sorted(streets.items(), key=lambda kv: (-len(kv[1]), -sum(kv[1]) / len(kv[1]), kv[0][0]))[:TOP_STREETS]

    return {
        "trips_total": session.exec(select(func.count()).select_from(Trip)).one(),
        "damages_total": session.exec(select(func.count()).select_from(Damage)).one(),
        "by_class": count_by(Damage.damage_class, DamageClass),
        "by_severity": count_by(Damage.severity_level, SeverityLevel),
        "by_status": count_by(Damage.status, DamageStatus),
        "top_streets": [
            {"street": street, "district": district, "count": len(scores),
             "avg_severity": round(sum(scores) / len(scores), 1)}
            for (street, district), scores in top
        ],
    }
