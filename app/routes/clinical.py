from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..auth import current_user, patient_or_doctor_access, session
from ..models import Appointment, Encounter, Prescription, User
from fastapi import APIRouter
from ..schemas import EncounterInput, PrescriptionInput
from .common import require_role


router = APIRouter()


def encounter_data(item):
    return {key: getattr(item, key) for key in ("id", "patient_id", "doctor_id", "appointment_id", "occurred_at", "subjective", "objective", "assessment", "plan")}


@router.post("/api/patients/{patient_id}/encounters")
def create_encounter(patient_id: str, body: EncounterInput, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "doctor")
    patient_or_doctor_access(db, actor, patient_id)
    if not any((body.subjective.strip(), body.objective.strip(), body.assessment.strip(), body.plan.strip())):
        raise HTTPException(422, "Provide clinical encounter content")
    if body.appointment_id:
        appointment = db.get(Appointment, body.appointment_id)
        if not appointment or (appointment.patient_id, appointment.doctor_id) != (patient_id, actor.id) or appointment.status == "cancelled":
            raise HTTPException(422, "Appointment does not match this doctor and patient")
    item = Encounter(patient_id=patient_id, doctor_id=actor.id, **body.model_dump())
    db.add(item)
    db.commit()
    return encounter_data(item)


@router.get("/api/patients/{patient_id}/encounters")
def list_encounters(patient_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    return [encounter_data(item) for item in db.scalars(select(Encounter).where(Encounter.patient_id == patient_id).order_by(Encounter.occurred_at.desc()).limit(100))]


def prescription_data(item):
    return {key: getattr(item, key) for key in ("id", "patient_id", "doctor_id", "encounter_id", "medication", "dosage", "instructions", "issued_at")}


@router.post("/api/patients/{patient_id}/prescriptions")
def create_prescription(patient_id: str, body: PrescriptionInput, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "doctor")
    patient_or_doctor_access(db, actor, patient_id)
    if body.encounter_id:
        encounter = db.get(Encounter, body.encounter_id)
        if not encounter or (encounter.patient_id, encounter.doctor_id) != (patient_id, actor.id):
            raise HTTPException(422, "Encounter does not match this doctor and patient")
    item = Prescription(patient_id=patient_id, doctor_id=actor.id, **body.model_dump())
    db.add(item)
    db.commit()
    return prescription_data(item)


@router.get("/api/patients/{patient_id}/prescriptions")
def list_prescriptions(patient_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    return [prescription_data(item) for item in db.scalars(select(Prescription).where(Prescription.patient_id == patient_id).order_by(Prescription.issued_at.desc()).limit(100))]
