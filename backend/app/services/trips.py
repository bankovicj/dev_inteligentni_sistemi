"""Trip upload, listing and route (database and files)."""

import json
import shutil
from pathlib import Path

from fastapi import UploadFile
from sqlmodel import Session, select

from app.config import MAX_UPLOAD_MB, ROUTE_MAX_POINTS, settings
from app.models import Detection, Trip
from app.services.sensors import TelemetryError, parse_telemetry, thin_route

VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm"}
MAX_TELEMETRY_MB = 50
CHUNK = 1024 * 1024


class UploadError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def video_extension(filename: str | None) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in VIDEO_EXTENSIONS:
        raise UploadError(400, "Video mora biti .mp4, .mov ili .webm")
    return ext


def read_telemetry(raw: bytes, video_offset_s: float):
    if len(raw) > MAX_TELEMETRY_MB * CHUNK:
        raise UploadError(413, f"Telemetrija je veća od {MAX_TELEMETRY_MB} MB")
    try:
        data = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise UploadError(400, "Telemetrija nije ispravan JSON") from e
    try:
        return parse_telemetry(data, video_offset_s)
    except TelemetryError as e:
        raise UploadError(400, str(e)) from e


async def create_trip(session: Session, video: UploadFile, telemetry_raw: bytes, name: str | None,
                      video_offset_s: float) -> Trip:
    """Validate and store an upload as uploads/{trip_id}/video.<ext> + telemetry.json; status processing."""
    ext = video_extension(video.filename)
    telemetry = read_telemetry(telemetry_raw, video_offset_s)

    trip = Trip(name=(name or "").strip(), started_at=telemetry.started_at, video_offset_s=video_offset_s)
    session.add(trip)
    session.commit()
    session.refresh(trip)

    rel = Path("uploads") / str(trip.id)
    folder = settings.data_dir / rel
    folder.mkdir(parents=True, exist_ok=True)
    try:
        size = 0
        with open(folder / f"video{ext}", "wb") as f:
            while chunk := await video.read(CHUNK):
                size += len(chunk)
                if size > MAX_UPLOAD_MB * CHUNK:
                    raise UploadError(413, f"Video je veći od {MAX_UPLOAD_MB} MB")
                f.write(chunk)
        if size == 0:
            raise UploadError(400, "Video fajl je prazan")
        (folder / "telemetry.json").write_bytes(telemetry_raw)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        session.delete(trip)
        session.commit()
        raise

    trip.name = trip.name or f"Vožnja #{trip.id}"
    trip.video_path = (rel / f"video{ext}").as_posix()
    trip.telemetry_path = (rel / "telemetry.json").as_posix()
    session.add(trip)
    session.commit()
    session.refresh(trip)
    return trip


def list_trips(session: Session) -> list[Trip]:
    return list(session.exec(select(Trip).order_by(Trip.created_at.desc(), Trip.id.desc())).all())


def route(trip: Trip) -> list[list[float]]:
    """GPS points of the trip (at most ROUTE_MAX_POINTS); empty if the telemetry file is gone."""
    path = settings.data_dir / trip.telemetry_path if trip.telemetry_path else None
    if path is None or not path.is_file():
        return []
    try:
        telemetry = parse_telemetry(json.loads(path.read_text(encoding="utf-8")))
    except (ValueError, OSError):
        return []
    return thin_route(telemetry.gps, ROUTE_MAX_POINTS)


def detections_of(session: Session, trip_id: int) -> list[Detection]:
    return list(session.exec(select(Detection).where(Detection.trip_id == trip_id)
                             .order_by(Detection.t, Detection.id)).all())
