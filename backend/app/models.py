"""Database tables. Times are timezone-aware UTC datetimes."""

from datetime import datetime, timezone
from enum import Enum

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DamageClass(str, Enum):
    longitudinal_crack = "longitudinal_crack"  # RDD2022 D00
    transverse_crack = "transverse_crack"  # D10
    alligator_crack = "alligator_crack"  # D20
    pothole = "pothole"  # D40


class SeverityLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class DamageStatus(str, Enum):
    new = "new"
    reported = "reported"
    in_repair = "in_repair"
    fixed = "fixed"
    rejected = "rejected"  # false detection


class TripStatus(str, Enum):
    processing = "processing"
    done = "done"
    failed = "failed"


class RoadType(str, Enum):
    primary = "primary"
    secondary = "secondary"
    tertiary = "tertiary"
    residential = "residential"
    other = "other"
    unknown = "unknown"


class Trip(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = ""
    status: TripStatus = TripStatus.processing
    progress: float = 0.0  # share of processed video, 0-1
    created_at: datetime = Field(default_factory=utcnow)
    started_at: datetime  # from telemetry
    video_path: str = ""  # relative to the data directory
    telemetry_path: str = ""
    video_offset_s: float = 0.0
    duration_s: float | None = None
    distance_m: float | None = None
    frames_processed: int = 0
    detections_count: int = 0
    confirmed_count: int = 0  # detections confirmed by a shock
    shocks_count: int = 0
    new_damages_count: int = 0
    auto_reported_count: int = 0
    error: str | None = None


class Damage(SQLModel, table=True):
    """A unique physical damage: a cluster of detections from one or more trips."""

    id: int | None = Field(default=None, primary_key=True)
    lat: float
    lon: float
    damage_class: DamageClass
    status: DamageStatus = Field(default=DamageStatus.new, index=True)
    severity_score: float = 0.0
    severity_level: SeverityLevel = SeverityLevel.low
    priority_score: float = 0.0
    detections_count: int = 0
    trips_count: int = 0
    confirmed: bool = False
    max_confidence: float = 0.0
    max_area_ratio: float = 0.0
    max_shock_ms2: float | None = None
    street: str | None = None
    district: str | None = None
    road_type: RoadType = RoadType.unknown
    first_seen_at: datetime = Field(default_factory=utcnow)
    last_seen_at: datetime = Field(default_factory=utcnow)
    # Detection shown as the damage photo. Plain id, not a foreign key: detection and damage
    # point at each other, and SQLite cannot add such a constraint after both tables exist.
    best_detection_id: int | None = None
    report_text: str | None = None
    report_created_at: datetime | None = None
    report_auto: bool = False
    updated_at: datetime = Field(default_factory=utcnow)
    confidence_sum: float = 0.0  # internal: weight of the centroid (sum of detection confidences)
    # Consecutive trips (after the last detection) that looked at this place and did not see it
    missed_trips: int = 0


class Detection(SQLModel, table=True):
    """One damage found on one video frame."""

    id: int | None = Field(default=None, primary_key=True)
    trip_id: int = Field(foreign_key="trip.id", index=True)
    damage_id: int | None = Field(default=None, foreign_key="damage.id", index=True)
    t: float  # second in the video
    seen_at: datetime  # trip start + t
    lat: float
    lon: float
    damage_class: DamageClass
    confidence: float
    bbox_x: float  # bbox normalized to 0-1, (x, y) = top-left corner
    bbox_y: float
    bbox_w: float
    bbox_h: float
    area_ratio: float  # bbox_w * bbox_h
    speed_mps: float
    confirmed: bool = False
    shock_ms2: float | None = None
    image_path: str = ""  # frame with the drawn bbox, relative to the data directory
