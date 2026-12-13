from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import current_user, session
from ..models import Appointment, ConsultationAccess, User, now
from .common import require_role

router = APIRouter()
ACCESS_WINDOW = timedelta(hours=1)


def consultation_status(appointment, grant, instant):
    if appointment.status != "booked":
        return "unavailable"
    if grant and grant.revoked_at:
        return "revoked"
    if instant < appointment.starts_at:
        return "not_started"
    if instant >= appointment.starts_at + ACCESS_WINDOW or (grant and instant >= grant.expires_at):
        return "expired"
    return "active" if grant else "available"


def owned_appointment(db, actor, appointment_id):
    require_role(actor, "patient")
    appointment = db.scalar(select(Appointment).where(
        Appointment.id == appointment_id, Appointment.patient_id == actor.id
    ).with_for_update())
    if not appointment:
        raise HTTPException(404, "Appointment not found")
    return appointment


@router.post("/api/appointments/{appointment_id}/access")
def activate(appointment_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    appointment = owned_appointment(db, actor, appointment_id)
    instant = now()
    grant = db.get(ConsultationAccess, appointment.id)
    status = consultation_status(appointment, grant, instant)
    if status not in {"available", "active"}:
        raise HTTPException(409, "Sharing is only available during an active, unrevoked consultation")
    if not grant:
        grant = ConsultationAccess(appointment_id=appointment.id, activated_at=instant,
                                   expires_at=appointment.starts_at + ACCESS_WINDOW)
        db.add(grant)
        db.commit()
    return {"status": "active", "expires_at": grant.expires_at}


@router.post("/api/appointments/{appointment_id}/access/revoke")
def revoke(appointment_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    appointment = owned_appointment(db, actor, appointment_id)
    grant = db.get(ConsultationAccess, appointment.id)
    if not grant:
        raise HTTPException(404, "Consultation access was not activated")
    if not grant.revoked_at:
        grant.revoked_at = now()
        db.commit()
    return {"status": "revoked", "revoked_at": grant.revoked_at}
