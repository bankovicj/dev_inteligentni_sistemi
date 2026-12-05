from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlmodel import Session

from app import __version__
from app.config import MAX_IMAGE_MB, settings
from app.db import get_session
from app.schemas import DetectBox, DetectOut, HealthOut, StatsOut
from app.services.damages import stats as damage_stats
from app.services.detector import decode_image, detect_image

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}

router = APIRouter(prefix="/api", tags=["misc"])


@router.get("/health", response_model=HealthOut)
def health() -> HealthOut:
    """Server status and active operating modes."""
    return HealthOut(
        status="ok",
        version=__version__,
        detector=settings.detector,
        geocoder=settings.geocoder,
        auto_report=settings.auto_report_enabled,
    )


@router.get("/stats", response_model=StatsOut)
def stats(session: Session = Depends(get_session)) -> StatsOut:
    """Totals for the stat cards on the map."""
    return StatsOut.model_validate(damage_stats(session))


@router.post("/detect", response_model=DetectOut)
async def detect(image: UploadFile) -> DetectOut:
    """Run the detector on one image (model demo); nothing is saved."""
    if Path(image.filename or "").suffix.lower() not in IMAGE_EXTENSIONS:
        raise HTTPException(400, "Slika mora biti .jpg ili .png")
    data = await image.read(MAX_IMAGE_MB * 1024 * 1024 + 1)
    if len(data) > MAX_IMAGE_MB * 1024 * 1024:
        raise HTTPException(413, f"Slika je veća od {MAX_IMAGE_MB} MB")
    frame = decode_image(data)
    if frame is None:
        raise HTTPException(400, "Fajl nije ispravna slika")
    found, ms = detect_image(data, frame)
    return DetectOut(
        width=frame.shape[1],
        height=frame.shape[0],
        detections=[DetectBox(damage_class=d.damage_class, confidence=d.confidence, bbox=list(d.bbox)) for d in found],
        inference_ms=ms,
    )
