import hashlib
import base64
import io
import json
import os
import re
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import current_user, hasher, patient_or_doctor_access, session, token, verify_password
from .appointment_agent import find_appointments
from .db import Base, engine
from .documents import chunk_pages, extract
from .migrations import upgrade
from .models import Appointment, Chunk, Document, Encounter, Prescription, Summary, User, Vital, now
from .rag import answer


@asynccontextmanager
async def lifespan(application):
    Base.metadata.create_all(engine)
    upgrade()
    yield


app = FastAPI(title="MEDIID Prototype API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("CORS_ORIGIN", "http://localhost:5173")], allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
LOCAL_TZ = ZoneInfo("Asia/Kolkata")


class Login(BaseModel):
    email: str
    password: str


class Register(Login):
    name: str = Field(min_length=2, max_length=120)


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=1000)


class VitalInput(BaseModel):
    systolic: Optional[int] = Field(default=None, ge=40, le=300)
    diastolic: Optional[int] = Field(default=None, ge=20, le=200)
    heart_rate: Optional[int] = Field(default=None, ge=20, le=250)
    spo2: Optional[int] = Field(default=None, ge=0, le=100)
    temperature_c: Optional[float] = Field(default=None, ge=25, le=45)


class Booking(BaseModel):
    doctor_id: str
    starts_at: datetime
    reason: str = Field(default="", max_length=500)


class AgentRequest(BaseModel):
    message: str = Field(min_length=2, max_length=500)
    doctor_id: Optional[str] = None


class EncounterInput(BaseModel):
    appointment_id: Optional[str] = None
    subjective: str = Field(default="", max_length=4000)
    objective: str = Field(default="", max_length=4000)
    assessment: str = Field(default="", max_length=4000)
    plan: str = Field(default="", max_length=4000)


class PrescriptionInput(BaseModel):
    encounter_id: Optional[str] = None
    medication: str = Field(min_length=2, max_length=200)
    dosage: str = Field(min_length=2, max_length=200)
    instructions: str = Field(default="", max_length=1000)


def user_data(user):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def document_data(document):
    return {"id": document.id, "filename": document.filename, "media_type": document.media_type, "extraction_method": document.extraction_method, "created_at": document.created_at, "page_count": max((chunk.page for chunk in document.chunks), default=0)}


def appointment_data(appointment, db):
    doctor = db.get(User, appointment.doctor_id)
    patient = db.get(User, appointment.patient_id)
    return {"id": appointment.id, "doctor_id": doctor.id, "doctor_name": doctor.name, "patient_id": patient.id, "patient_name": patient.name, "starts_at": appointment.starts_at, "status": appointment.status, "reason": appointment.reason}


def require_role(actor, role):
    if actor.role != role:
        raise HTTPException(403, role + " role required")


@app.get("/api/health")
def health(db: Session = Depends(session)):
    db.execute(select(User.id).limit(1))
    return {"status": "ok", "database": "postgresql"}


@app.post("/api/auth/register")
def register(body: Register, db: Session = Depends(session)):
    email = body.email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(body.password) < 12:
        raise HTTPException(422, "Valid email and password of at least 12 characters required")
    user = User(email=email, name=body.name.strip(), role="patient", password_hash=hasher.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered")
    return {"token": token(user), "user": user_data(user)}


@app.post("/api/auth/login")
def login(body: Login, db: Session = Depends(session)):
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")
    return {"token": token(user), "user": user_data(user)}


@app.get("/api/me")
def me(actor: User = Depends(current_user)):
    return user_data(actor)


@app.get("/api/me/digital-id")
def digital_id(actor: User = Depends(current_user)):
    require_role(actor, "patient")
    import qrcode

    value = "MEDIID-PROTOTYPE:" + actor.id
    image = qrcode.make(value)
    output = io.BytesIO()
    image.save(output, format="PNG")
    return {"medical_id": actor.id, "qr_png_data_url": "data:image/png;base64," + base64.b64encode(output.getvalue()).decode("ascii")}


@app.get("/api/research/evaluation")
def research_evaluation(actor: User = Depends(current_user)):
    require_role(actor, "doctor")
    directory = Path(__file__).resolve().parent.parent / "evaluation" / "results"
    results = json.loads((directory / "results.json").read_text(encoding="utf-8"))
    baseline = json.loads((directory / "baseline_results.json").read_text(encoding="utf-8"))
    return {"results": results, "scope": "Five synthetic answerable and three unanswerable snippets; not clinical validation", "llm_baseline": f"FLAN-T5-small, no-context exact value {baseline['answerable_exact_value_rate']:.0%}, abstention {baseline['unanswerable_abstention_rate']:.0%}", "faithfulness": "not formally measured", "unsupported_claim_rate": "not formally measured"}


@app.get("/api/doctors")
def doctors(db: Session = Depends(session), actor: User = Depends(current_user)):
    return [user_data(user) for user in db.scalars(select(User).where(User.role == "doctor").order_by(User.name))]


@app.get("/api/patients")
def patients(db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "doctor")
    appointments = db.scalars(select(Appointment).where(Appointment.doctor_id == actor.id, Appointment.status != "cancelled", Appointment.starts_at >= now() - timedelta(days=30))).all()
    ids = {appointment.patient_id for appointment in appointments}
    return [user_data(user) for user in db.scalars(select(User).where(User.id.in_(ids)).order_by(User.name))]


@app.post("/api/documents")
async def upload_document(file: UploadFile = File(...), db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient")
    media_type = file.content_type
    if media_type not in ("application/pdf", "image/png", "image/jpeg"):
        raise HTTPException(415, "Only PDF, PNG and JPEG are supported")
    data = await file.read(10 * 1024 * 1024 + 1)
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(413, "Document exceeds 10 MB")
    if not data or not ((media_type == "application/pdf" and data.startswith(b"%PDF-")) or (media_type == "image/png" and data.startswith(b"\x89PNG\r\n\x1a\n")) or (media_type == "image/jpeg" and data.startswith(b"\xff\xd8"))):
        raise HTTPException(422, "File content does not match its media type")
    try:
        pages, method = extract(data, media_type)
        chunks = chunk_pages(pages)
    except Exception as exc:
        raise HTTPException(422, "Document extraction failed: " + str(exc))
    if not chunks:
        raise HTTPException(422, "No readable text found")
    storage_key = str(uuid.uuid4())
    directory = Path(os.getenv("UPLOAD_DIR", "./data/uploads"))
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / storage_key
    path.write_bytes(data)
    filename = Path(file.filename or "document").name[:255]
    document = Document(patient_id=actor.id, filename=filename, media_type=media_type, sha256=hashlib.sha256(data).hexdigest(), storage_key=storage_key, extracted_text="\n\n".join(pages), extraction_method=method)
    db.add(document)
    db.flush()
    for ordinal, chunk in enumerate(chunks):
        db.add(Chunk(document_id=document.id, ordinal=ordinal, **chunk))
    try:
        db.commit()
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise
    db.refresh(document)
    return document_data(document)


@app.get("/api/patients/{patient_id}/documents")
def list_documents(patient_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    return [document_data(document) for document in db.scalars(select(Document).where(Document.patient_id == patient_id).order_by(Document.created_at.desc()))]


@app.get("/api/documents/{document_id}")
def document_detail(document_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    patient_or_doctor_access(db, actor, document.patient_id)
    return {**document_data(document), "pages": document.extracted_text.split("\n\n")}


@app.post("/api/patients/{patient_id}/ask")
def ask(patient_id: str, body: Question, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    documents = db.scalars(select(Document).where(Document.patient_id == patient_id)).all()
    names = {document.id: document.filename for document in documents}
    chunks = db.scalars(select(Chunk).join(Document).where(Document.patient_id == patient_id)).all()
    return answer(body.question, chunks, names, patient_id=patient_id)


@app.post("/api/patients/{patient_id}/summaries")
def draft_summary(patient_id: str, body: Question, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "doctor")
    patient_or_doctor_access(db, actor, patient_id)
    documents = db.scalars(select(Document).where(Document.patient_id == patient_id)).all()
    names = {document.id: document.filename for document in documents}
    chunks = db.scalars(select(Chunk).join(Document).where(Document.patient_id == patient_id)).all()
    result = answer(body.question, chunks, names, patient_id=patient_id, generate=True)
    if not result["citations"]:
        raise HTTPException(422, "No cited evidence available for a draft")
    summary = Summary(patient_id=patient_id, doctor_id=actor.id, question=body.question, answer=result["answer"], citations=result["citations"])
    db.add(summary)
    db.commit()
    return summary_data(summary)


def summary_data(summary):
    return {"id": summary.id, "question": summary.question, "answer": summary.answer, "citations": summary.citations, "approved": summary.approved, "approved_at": summary.approved_at, "created_at": summary.created_at}


@app.get("/api/patients/{patient_id}/summaries")
def list_summaries(patient_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    records = db.scalars(select(Summary).where(Summary.patient_id == patient_id).order_by(Summary.created_at.desc())).all()
    return [summary_data(item) for item in records if item.approved or item.doctor_id == actor.id]


@app.post("/api/summaries/{summary_id}/approve")
def approve_summary(summary_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "doctor")
    summary = db.get(Summary, summary_id)
    if not summary or summary.doctor_id != actor.id:
        raise HTTPException(404, "Summary not found")
    patient_or_doctor_access(db, actor, summary.patient_id)
    if not summary.approved:
        summary.approved = True
        summary.approved_at = now()
        db.commit()
    return summary_data(summary)


def encounter_data(item):
    return {key: getattr(item, key) for key in ("id", "patient_id", "doctor_id", "appointment_id", "occurred_at", "subjective", "objective", "assessment", "plan")}


@app.post("/api/patients/{patient_id}/encounters")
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


@app.get("/api/patients/{patient_id}/encounters")
def list_encounters(patient_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    return [encounter_data(item) for item in db.scalars(select(Encounter).where(Encounter.patient_id == patient_id).order_by(Encounter.occurred_at.desc()).limit(100))]


def prescription_data(item):
    return {key: getattr(item, key) for key in ("id", "patient_id", "doctor_id", "encounter_id", "medication", "dosage", "instructions", "issued_at")}


@app.post("/api/patients/{patient_id}/prescriptions")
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


@app.get("/api/patients/{patient_id}/prescriptions")
def list_prescriptions(patient_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    return [prescription_data(item) for item in db.scalars(select(Prescription).where(Prescription.patient_id == patient_id).order_by(Prescription.issued_at.desc()).limit(100))]


def vital_data(vital):
    return {key: getattr(vital, key) for key in ("id", "recorded_at", "systolic", "diastolic", "heart_rate", "spo2", "temperature_c")}


@app.post("/api/patients/{patient_id}/vitals")
def record_vital(patient_id: str, body: VitalInput, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    if all(value is None for value in body.model_dump().values()):
        raise HTTPException(422, "Provide at least one vital sign")
    vital = Vital(patient_id=patient_id, recorded_by=actor.id, **body.model_dump())
    db.add(vital)
    db.commit()
    return vital_data(vital)


@app.get("/api/patients/{patient_id}/vitals")
def list_vitals(patient_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    return [vital_data(item) for item in db.scalars(select(Vital).where(Vital.patient_id == patient_id).order_by(Vital.recorded_at.desc()).limit(100))]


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


@app.get("/api/doctors/{doctor_id}/slots")
def available_slots(doctor_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    doctor = db.get(User, doctor_id)
    if not doctor or doctor.role != "doctor":
        raise HTTPException(404, "Doctor not found")
    return slots(db, doctor_id)


@app.post("/api/appointments")
def book(body: Booking, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient")
    doctor = db.get(User, body.doctor_id)
    if not doctor or doctor.role != "doctor":
        raise HTTPException(404, "Doctor not found")
    if body.starts_at.utcoffset() is None:
        raise HTTPException(422, "Appointment time must include a timezone")
    choices = {slot["starts_at"] for slot in slots(db, body.doctor_id)}
    if body.starts_at.astimezone(timezone.utc).isoformat() not in choices:
        raise HTTPException(409, "Slot is unavailable")
    appointment = Appointment(patient_id=actor.id, doctor_id=body.doctor_id, starts_at=body.starts_at, reason=body.reason)
    db.add(appointment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Slot was just booked")
    return appointment_data(appointment, db)


@app.get("/api/appointments")
def appointments(db: Session = Depends(session), actor: User = Depends(current_user)):
    criterion = Appointment.patient_id == actor.id if actor.role == "patient" else Appointment.doctor_id == actor.id
    return [appointment_data(item, db) for item in db.scalars(select(Appointment).where(criterion).order_by(Appointment.starts_at.desc()).limit(100))]


@app.post("/api/appointments/{appointment_id}/cancel")
def cancel_appointment(appointment_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    appointment = db.get(Appointment, appointment_id)
    if not appointment or actor.id not in {appointment.patient_id, appointment.doctor_id}:
        raise HTTPException(404, "Appointment not found")
    if appointment.status != "booked" or appointment.starts_at <= now():
        raise HTTPException(409, "Only future booked appointments can be cancelled")
    appointment.status = "cancelled"
    db.commit()
    return appointment_data(appointment, db)


@app.post("/api/appointments/agent")
def appointment_agent(body: AgentRequest, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient")
    doctors = db.scalars(select(User).where(User.role == "doctor")).all()
    return find_appointments(body.message, body.doctor_id, [user_data(doctor) for doctor in doctors], {doctor.id: slots(db, doctor.id) for doctor in doctors})
