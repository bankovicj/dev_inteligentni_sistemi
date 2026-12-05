from fastapi import APIRouter, Depends
from sqlmodel import Session

from app import __version__
from app.config import settings
from app.db import get_session
from app.schemas import HealthOut, StatsOut
from app.services.damages import stats as damage_stats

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
