from fastapi import APIRouter

from app import __version__
from app.config import settings
from app.schemas import HealthOut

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
