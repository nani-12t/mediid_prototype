import os
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .db import SessionLocal
from .models import Appointment, ConsultationAccess, User
from sqlalchemy import select


hasher = PasswordHasher()
bearer = HTTPBearer()


def secret():
    value = os.getenv("JWT_SECRET", "")
    if len(value) < 32 or value.startswith("replace-"):
        raise RuntimeError("JWT_SECRET must be a unique secret of at least 32 characters")
    return value


def token(user):
    return jwt.encode({"sub": user.id, "role": user.role, "exp": datetime.now(timezone.utc) + timedelta(hours=8)}, secret(), algorithm="HS256")


def verify_password(password, encoded):
    try:
        return hasher.verify(encoded, password)
    except VerifyMismatchError:
        return False


def session():
    with SessionLocal() as db:
        yield db


def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(session)):
    try:
        payload = jwt.decode(credentials.credentials, secret(), algorithms=["HS256"])
        user = db.get(User, payload["sub"])
        if user and user.role == payload["role"]:
            return user
    except (jwt.PyJWTError, KeyError):
        pass
    raise HTTPException(401, "Invalid or expired session")


def active_consultations(doctor_id):
    instant = datetime.now(timezone.utc)
    return select(Appointment.patient_id).join(ConsultationAccess).where(
        Appointment.doctor_id == doctor_id,
        Appointment.status == "booked",
        Appointment.starts_at <= instant,
        ConsultationAccess.activated_at <= instant,
        ConsultationAccess.expires_at > instant,
        ConsultationAccess.revoked_at.is_(None),
    )


def patient_or_doctor_access(db, actor, patient_id):
    if actor.role == "patient" and actor.id == patient_id:
        return
    if actor.role == "doctor" and db.scalar(active_consultations(actor.id).where(Appointment.patient_id == patient_id).limit(1)):
        return
    raise HTTPException(403, "Patient record access denied")
