from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..auth import current_user, patient_or_doctor_access, session
from ..models import User, Vital
from fastapi import APIRouter
from ..schemas import VitalInput


router = APIRouter()


def vital_data(vital):
    return {key: getattr(vital, key) for key in ("id", "recorded_at", "systolic", "diastolic", "heart_rate", "spo2", "temperature_c")}


@router.post("/api/patients/{patient_id}/vitals")
def record_vital(patient_id: str, body: VitalInput, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    if all(value is None for value in body.model_dump().values()):
        raise HTTPException(422, "Provide at least one vital sign")
    vital = Vital(patient_id=patient_id, recorded_by=actor.id, **body.model_dump())
    db.add(vital)
    db.commit()
    return vital_data(vital)


@router.get("/api/patients/{patient_id}/vitals")
def list_vitals(patient_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    return [vital_data(item) for item in db.scalars(select(Vital).where(Vital.patient_id == patient_id).order_by(Vital.recorded_at.desc()).limit(100))]
