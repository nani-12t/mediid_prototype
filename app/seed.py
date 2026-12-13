from sqlalchemy import select

from .auth import hasher
from .db import Base, SessionLocal, engine
from .models import Appointment, User, now
from datetime import timedelta


DEMO_PASSWORD = "PrototypeDemo!2026"


def seed():
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        users = {}
        for email, name, role in (("patient@prototype.test", "Asha Rao", "patient"), ("doctor@prototype.test", "Dr. Maya Sen", "doctor")):
            user = db.scalar(select(User).where(User.email == email))
            if not user:
                user = User(email=email, name=name, role=role, password_hash=hasher.hash(DEMO_PASSWORD))
                db.add(user)
                db.flush()
            users[role] = user
        existing = db.scalar(select(Appointment.id).where(Appointment.patient_id == users["patient"].id, Appointment.doctor_id == users["doctor"].id).limit(1))
        if not existing:
            db.add(Appointment(patient_id=users["patient"].id, doctor_id=users["doctor"].id, starts_at=(now() + timedelta(days=2)).replace(minute=0, second=0, microsecond=0), reason="Synthetic demonstration consultation"))
    print("Synthetic accounts: patient@prototype.test / " + DEMO_PASSWORD)
    print("                    doctor@prototype.test / " + DEMO_PASSWORD)


if __name__ == "__main__":
    seed()
