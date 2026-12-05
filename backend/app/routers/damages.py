from enum import Enum
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.db import get_session
from app.models import Damage, DamageClass, DamageStatus
from app.schemas import DamageDetail, DamageOut, DamageReport, DamageStatusUpdate, DetectionOut, ReportOut
from app.services import damages as svc

router = APIRouter(prefix="/api/damages", tags=["damages"])


def _parse_list(raw: str | None, enum: type[Enum], name: str) -> list | None:
    """Comma-separated enum values -> list; 400 with a Serbian message for unknown values."""
    if not raw:
        return None
    values = [v.strip() for v in raw.split(",") if v.strip()]
    allowed = {m.value for m in enum}
    unknown = [v for v in values if v not in allowed]
    if unknown:
        raise HTTPException(400, f"Nepoznata vrednost za '{name}': {', '.join(unknown)}. "
                                 f"Dozvoljeno: {', '.join(sorted(allowed))}")
    return [enum(v) for v in values]


def _get_or_404(session: Session, damage_id: int) -> Damage:
    damage = session.get(Damage, damage_id)
    if damage is None:
        raise HTTPException(404, f"Oštećenje {damage_id} ne postoji")
    return damage


@router.get("", response_model=list[DamageOut])
def list_damages(
    status: str | None = Query(None, description="lista odvojena zarezom; podrazumevano svi osim fixed i rejected"),
    damage_class: str | None = Query(None, description="lista odvojena zarezom"),
    min_severity: float | None = Query(None, ge=0, le=100),
    confirmed: bool | None = None,
    district: str | None = None,
    fixed_suggested: bool | None = Query(None, description="true: samo verovatno popravljena"),
    sort: Literal["priority", "severity", "last_seen"] = "priority",
    limit: int = Query(500, ge=1, le=5000),
    session: Session = Depends(get_session),
) -> list[DamageOut]:
    """Damages for the map and the priority list, highest first."""
    damages = svc.list_damages(
        session,
        statuses=_parse_list(status, DamageStatus, "status"),
        classes=_parse_list(damage_class, DamageClass, "damage_class"),
        min_severity=min_severity, confirmed=confirmed, district=district, fixed_suggested=fixed_suggested,
        sort=sort, limit=limit,
    )
    images = svc.image_paths(session, damages)
    return [DamageOut.of(d, images.get(d.id)) for d in damages]


@router.get("/{damage_id}", response_model=DamageDetail)
def get_damage(damage_id: int, session: Session = Depends(get_session)) -> DamageDetail:
    """Damage with all its detections and its report (if generated)."""
    damage = _get_or_404(session, damage_id)
    out = DamageOut.of(damage, svc.image_paths(session, [damage]).get(damage.id))
    report = (DamageReport(text=damage.report_text, created_at=damage.report_created_at or damage.updated_at)
              if damage.report_text else None)
    return DamageDetail(
        **out.model_dump(),
        detections=[DetectionOut.of(d) for d in svc.detections_of(session, damage.id)],
        report=report,
    )


@router.patch("/{damage_id}", response_model=DamageOut)
def update_status(damage_id: int, body: DamageStatusUpdate, session: Session = Depends(get_session)) -> DamageOut:
    """Change the status; fixed and rejected damages disappear from the default map."""
    damage = svc.set_status(session, _get_or_404(session, damage_id), body.status)
    return DamageOut.of(damage, svc.image_paths(session, [damage]).get(damage.id))


@router.post("/{damage_id}/report", response_model=ReportOut)
def create_report(damage_id: int, session: Session = Depends(get_session)) -> ReportOut:
    """Generate the report by the template (manually); a new damage becomes reported."""
    damage = _get_or_404(session, damage_id)
    if damage.status in (DamageStatus.fixed, DamageStatus.rejected):
        raise HTTPException(409, "Za popravljeno ili odbačeno oštećenje se ne pravi prijava")
    svc.make_report(session, damage, auto=False)
    session.commit()
    session.refresh(damage)
    return ReportOut(damage_id=damage.id, text=damage.report_text, created_at=damage.report_created_at, auto=False)
