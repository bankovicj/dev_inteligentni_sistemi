"""Pydantic models for API requests and responses."""

from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, PlainSerializer

from app.config import FIXED_SUGGEST_MISSES
from app.models import (
    Damage,
    DamageClass,
    DamageStatus,
    Detection,
    RoadType,
    SeverityLevel,
    Trip,
    TripStatus,
)


def _iso_utc(dt: datetime) -> str:
    dt = dt.astimezone(timezone.utc) if dt.tzinfo else dt
    return dt.replace(tzinfo=None).isoformat(timespec="seconds") + "Z"


# Sent as "2026-12-05T10:00:00Z"
UtcDatetime = Annotated[datetime, PlainSerializer(_iso_utc, return_type=str)]


def fixed_suggested(damage: Damage) -> bool:
    """Active damage that recent trips looked at and did not see: probably fixed."""
    return damage.missed_trips >= FIXED_SUGGEST_MISSES and damage.status in (
        DamageStatus.new, DamageStatus.reported, DamageStatus.in_repair)


def media_url(path: str | None) -> str | None:
    """Relative URL of a file in the data directory, e.g. frames/88.jpg -> /media/frames/88.jpg."""
    return f"/media/{path}" if path else None


class HealthOut(BaseModel):
    status: str
    version: str
    detector: str
    geocoder: str
    auto_report: bool


class DetectBox(BaseModel):
    damage_class: DamageClass
    confidence: float
    bbox: list[float]


class DetectOut(BaseModel):
    width: int
    height: int
    detections: list[DetectBox]
    inference_ms: int


class TripOut(BaseModel):
    id: int
    name: str
    status: TripStatus
    progress: float
    created_at: UtcDatetime
    started_at: UtcDatetime
    duration_s: float | None
    distance_m: float | None
    frames_processed: int
    detections_count: int
    confirmed_count: int
    shocks_count: int
    new_damages_count: int
    auto_reported_count: int
    error: str | None

    @classmethod
    def of(cls, trip: Trip) -> "TripOut":
        return cls.model_validate(trip, from_attributes=True)


class TripDetail(TripOut):
    route: list[list[float]]  # [[lat, lon], ...], at most 500 points


class DetectionOut(BaseModel):
    id: int
    trip_id: int
    damage_id: int
    t: float
    seen_at: UtcDatetime
    lat: float
    lon: float
    damage_class: DamageClass
    confidence: float
    bbox: list[float]  # [x, y, w, h] normalized
    area_ratio: float
    speed_mps: float
    confirmed: bool
    shock_ms2: float | None
    image_url: str

    @classmethod
    def of(cls, d: Detection) -> "DetectionOut":
        return cls(
            id=d.id, trip_id=d.trip_id, damage_id=d.damage_id, t=d.t, seen_at=d.seen_at, lat=d.lat, lon=d.lon,
            damage_class=d.damage_class, confidence=d.confidence, bbox=[d.bbox_x, d.bbox_y, d.bbox_w, d.bbox_h],
            area_ratio=d.area_ratio, speed_mps=d.speed_mps, confirmed=d.confirmed, shock_ms2=d.shock_ms2,
            image_url=media_url(d.image_path) or "",
        )


class DamageOut(BaseModel):
    id: int
    lat: float
    lon: float
    damage_class: DamageClass
    status: DamageStatus
    severity_score: float
    severity_level: SeverityLevel
    priority_score: float
    detections_count: int
    trips_count: int
    confirmed: bool
    max_confidence: float
    max_shock_ms2: float | None
    street: str | None
    district: str | None
    road_type: RoadType
    report_auto: bool
    missed_trips: int
    fixed_suggested: bool
    first_seen_at: UtcDatetime
    last_seen_at: UtcDatetime
    image_url: str | None

    @classmethod
    def of(cls, damage: Damage, image_path: str | None) -> "DamageOut":
        data = damage.model_dump()
        data["image_url"] = media_url(image_path)
        data["fixed_suggested"] = fixed_suggested(damage)
        return cls.model_validate(data)


class DamageReport(BaseModel):
    text: str
    created_at: UtcDatetime


class ReportOut(BaseModel):
    damage_id: int
    text: str
    created_at: UtcDatetime
    auto: bool


class DamageDetail(DamageOut):
    detections: list[DetectionOut]  # sorted by seen_at
    report: DamageReport | None


class DamageStatusUpdate(BaseModel):
    status: DamageStatus


class TopStreet(BaseModel):
    street: str
    district: str | None
    count: int
    avg_severity: float


class StatsOut(BaseModel):
    trips_total: int
    damages_total: int
    by_class: dict[DamageClass, int]
    by_severity: dict[SeverityLevel, int]
    by_status: dict[DamageStatus, int]
    top_streets: list[TopStreet]
