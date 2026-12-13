from secrets import token_hex
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..auth import current_user, session
from ..appointment_agent import find_appointments
from ..models import Appointment, ConsultationAccess, User, now
from fastapi import APIRouter
from ..schemas import Booking, AgentRequest
from .common import user_data, require_role


from .consultations import consultation_status
from .meeting import can_join


router = APIRouter()


LOCAL_TZ = ZoneInfo("Asia/Kolkata")


def appointment_data(appointment, db):
    doctor = db.get(User, appointment.doctor_id)
    patient = db.get(User, appointment.patient_id)
    status = consultation_status(appointment, db.get(ConsultationAccess, appointment.id), now())
    return {"consultation_type": appointment.consultation_type, "join_available": can_join(appointment, now()), "consultation_access": status, "id": appointment.id, "doctor_id": doctor.id, "doctor_name": doctor.name, "patient_id": patient.id, "patient_name": patient.name, "starts_at": appointment.starts_at, "status": appointment.status, "reason": appointment.reason}


def slots(db, doctor_id, days=7):
    beginning = datetime.now(LOCAL_TZ).replace(hour=9, minute=0, second=0, microsecond=0)
    taken = set(db.scalars(select(Appointment.starts_at).where(Appointment.doctor_id == doctor_id, Appointment.status == "booked", Appointment.starts_at >= now())).all())
    result = []
    for day in range(days):
        for half_hour in range(16):
            start = beginning + timedelta(days=day, minutes=30 * half_hour)
            utc = start.astimezone(timezone.utc)
            if utc > now() and utc not in taken and start.weekday() < 6:
                result.append({"starts_at": utc.isoformat(), "label": start.strftime("%a %d %b, %I:%M %p") + " IST"})
    return result


@router.get("/api/doctors/{doctor_id}/slots")
def available_slots(doctor_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient", "doctor")
    doctor = db.get(User, doctor_id)
    if not doctor or doctor.role != "doctor":
        raise HTTPException(404, "Doctor not found")
    return slots(db, doctor_id)


@router.post("/api/appointments")
def book(body: Booking, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient")
    doctor = db.get(User, body.doctor_id)
    if not doctor or doctor.role != "doctor":
        raise HTTPException(404, "Doctor not found")
    if body.starts_at.utcoffset() is None:
        raise HTTPException(422, "Appointment time must include a timezone")
    db.execute(select(User.id).where(User.id == actor.id).with_for_update())
    if db.scalar(select(Appointment.id).where(
        Appointment.patient_id == actor.id, Appointment.starts_at == body.starts_at,
        Appointment.status == "booked",
    ).limit(1)):
        raise HTTPException(409, "You already have an appointment at that time")
    choices = {slot["starts_at"] for slot in slots(db, body.doctor_id)}
    if body.starts_at.astimezone(timezone.utc).isoformat() not in choices:
        raise HTTPException(409, "Slot is unavailable")
    appointment = Appointment(patient_id=actor.id, doctor_id=body.doctor_id, starts_at=body.starts_at,
                              reason=body.reason, consultation_type=body.consultation_type,
                              meeting_id=token_hex(24) if body.consultation_type == "online" else None)
    db.add(appointment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Slot was just booked")
    return appointment_data(appointment, db)


@router.get("/api/appointments")
def appointments(db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient", "doctor")
    criterion = Appointment.patient_id == actor.id if actor.role == "patient" else Appointment.doctor_id == actor.id
    return [appointment_data(item, db) for item in db.scalars(select(Appointment).where(criterion).order_by(Appointment.starts_at.desc()).limit(100))]


@router.post("/api/appointments/{appointment_id}/cancel")
def cancel_appointment(appointment_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient", "doctor")
    appointment = db.scalar(select(Appointment).where(Appointment.id == appointment_id).with_for_update())
    if not appointment or actor.id not in {appointment.patient_id, appointment.doctor_id}:
        raise HTTPException(404, "Appointment not found")
    if appointment.status != "booked" or appointment.starts_at <= now():
        raise HTTPException(409, "Only future booked appointments can be cancelled")
    appointment.status = "cancelled"
    db.commit()
    return appointment_data(appointment, db)


@router.post("/api/appointments/agent")
def appointment_agent(body: AgentRequest, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient")
    doctors = db.scalars(select(User).where(User.role == "doctor")).all()
    own = db.scalars(select(Appointment).where(Appointment.patient_id == actor.id)
                     .order_by(Appointment.starts_at.desc()).limit(100))
    return find_appointments(body.message, body.doctor_id, [user_data(doctor) for doctor in doctors],
                             {doctor.id: slots(db, doctor.id) for doctor in doctors},
                             [appointment_data(item, db) for item in own])
