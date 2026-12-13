from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import patient_or_doctor_access
from app.db import Base, engine
from app.models import Appointment, ConsultationAccess, User, now


@pytest.mark.parametrize("case,allowed", [
    ("active", True), ("future", False), ("expired", False), ("cancelled", False),
    ("revoked", False), ("wrong_doctor", False), ("wrong_patient", False), ("unshared", False),
])
def test_consultation_access_policy(case, allowed):
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        def user(role):
            item = User(email=f"{uuid4()}@prototype.test", name="Synthetic", role=role, password_hash="test")
            db.add(item)
            return item
        patient, other_patient, doctor, other_doctor = user("patient"), user("patient"), user("doctor"), user("doctor")
        db.flush()
        instant = now()
        visit = Appointment(patient_id=patient.id, doctor_id=doctor.id,
                            starts_at=instant + timedelta(minutes=10 if case == "future" else -15),
                            status="cancelled" if case == "cancelled" else "booked")
        db.add(visit)
        db.flush()
        if case != "unshared":
            db.add(ConsultationAccess(appointment_id=visit.id, activated_at=instant - timedelta(minutes=10),
                                      expires_at=instant + timedelta(minutes=-1 if case == "expired" else 20),
                                      revoked_at=instant if case == "revoked" else None))
            db.flush()
        actor = other_doctor if case == "wrong_doctor" else doctor
        subject = other_patient if case == "wrong_patient" else patient
        if allowed:
            patient_or_doctor_access(db, actor, subject.id)
        else:
            with pytest.raises(HTTPException) as error:
                patient_or_doctor_access(db, actor, subject.id)
            assert error.value.status_code == 403
        patient_or_doctor_access(db, patient, patient.id)
