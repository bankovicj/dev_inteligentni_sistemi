from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlmodel import Session

from app.db import get_session
from app.models import Trip, TripStatus
from app.schemas import DetectionOut, TripDetail, TripOut
from app.services import trips as svc
from app.services.pipeline import process_trip

router = APIRouter(prefix="/api/trips", tags=["trips"])


def _get_or_404(session: Session, trip_id: int) -> Trip:
    trip = session.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(404, f"Vožnja {trip_id} ne postoji")
    return trip


@router.post("", status_code=202, response_model=TripOut)
async def upload_trip(
    background: BackgroundTasks,
    video: UploadFile = File(..., description=".mp4, .mov ili .webm, najviše 300 MB"),
    telemetry: UploadFile = File(..., description="telemetry.json (verzija 1)"),
    name: str | None = Form(None),
    video_offset_s: float = Form(0.0),
    session: Session = Depends(get_session),
) -> TripOut:
    """Upload a trip (video + telemetry); processing runs in the background."""
    try:
        trip = await svc.create_trip(session, video, await telemetry.read(), name, video_offset_s)
    except svc.UploadError as e:
        raise HTTPException(e.status, e.message) from e
    background.add_task(process_trip, trip.id)
    return TripOut.of(trip)


@router.get("", response_model=list[TripOut])
def list_trips(session: Session = Depends(get_session)) -> list[TripOut]:
    """All trips, newest first."""
    return [TripOut.of(t) for t in svc.list_trips(session)]


@router.get("/{trip_id}", response_model=TripDetail)
def get_trip(trip_id: int, session: Session = Depends(get_session)) -> TripDetail:
    """Trip with its GPS route; poll it every 2 s while status is processing."""
    trip = _get_or_404(session, trip_id)
    return TripDetail(**TripOut.of(trip).model_dump(), route=svc.route(trip))


@router.get("/{trip_id}/detections", response_model=list[DetectionOut])
def trip_detections(trip_id: int, session: Session = Depends(get_session)) -> list[DetectionOut]:
    """All detections of a processed trip, by time in the video."""
    trip = _get_or_404(session, trip_id)
    if trip.status != TripStatus.done:
        msg = "Vožnja je još u obradi" if trip.status == TripStatus.processing else "Obrada vožnje nije uspela"
        raise HTTPException(409, msg)
    return [DetectionOut.of(d) for d in svc.detections_of(session, trip_id)]
