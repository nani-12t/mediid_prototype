from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..auth import current_user, patient_or_doctor_access, session
from ..models import Chunk, Document, Summary, User, now
from ..rag import answer
from fastapi import APIRouter
from ..schemas import EvidenceQuestion, Question
from .common import require_role


router = APIRouter()


@router.post("/api/patients/{patient_id}/ask")
def ask(patient_id: str, body: EvidenceQuestion, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    documents = db.scalars(select(Document).where(Document.patient_id == patient_id)).all()
    names = {document.id: document.filename for document in documents}
    chunks = db.scalars(select(Chunk).join(Document).where(Document.patient_id == patient_id)).all()
    return answer(body.question, chunks, names, patient_id=patient_id, generate=body.generate)


@router.post("/api/patients/{patient_id}/summaries")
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


@router.get("/api/patients/{patient_id}/summaries")
def list_summaries(patient_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    records = db.scalars(select(Summary).where(Summary.patient_id == patient_id).order_by(Summary.created_at.desc())).all()
    return [summary_data(item) for item in records if item.approved or item.doctor_id == actor.id]


@router.post("/api/summaries/{summary_id}/approve")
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
