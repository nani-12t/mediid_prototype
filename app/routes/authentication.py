import base64
import io
import re
from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..auth import current_user, hasher, session, token, verify_password
from ..models import User
from ..research_models import ResearcherProfile
from fastapi import APIRouter
from ..schemas import Login, Register
from .common import user_data, require_role


router = APIRouter()


@router.post("/api/auth/register")
def register(body: Register, db: Session = Depends(session)):
    email = body.email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(body.password) < 12:
        raise HTTPException(422, "Valid email and password of at least 12 characters required")
    user = User(email=email, name=body.name.strip(), role=body.role, password_hash=hasher.hash(body.password))
    db.add(user)
    try:
        if user.role == "researcher":
            db.flush()
            db.add(ResearcherProfile(user_id=user.id))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered")
    return {"token": token(user), "user": user_data(user)}


@router.post("/api/auth/login")
def login(body: Login, db: Session = Depends(session)):
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")
    return {"token": token(user), "user": user_data(user)}


@router.get("/api/me")
def me(actor: User = Depends(current_user)):
    return user_data(actor)


@router.get("/api/me/digital-id")
def digital_id(actor: User = Depends(current_user)):
    require_role(actor, "patient")
    import qrcode

    value = "MEDIID-PROTOTYPE:" + actor.id
    image = qrcode.make(value)
    output = io.BytesIO()
    image.save(output, format="PNG")
    return {"medical_id": actor.id, "qr_png_data_url": "data:image/png;base64," + base64.b64encode(output.getvalue()).decode("ascii")}
