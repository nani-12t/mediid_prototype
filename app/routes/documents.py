import hashlib
import os
import uuid
from pathlib import Path
from fastapi import Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..auth import current_user, patient_or_doctor_access, session
from ..documents import chunk_pages, extract
from ..models import Chunk, Document, User
from fastapi import APIRouter
from .common import require_role


router = APIRouter()


def document_data(document):
    return {"id": document.id, "filename": document.filename, "media_type": document.media_type, "extraction_method": document.extraction_method, "created_at": document.created_at, "page_count": max((chunk.page for chunk in document.chunks), default=0)}


@router.post("/api/documents")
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


@router.get("/api/patients/{patient_id}/documents")
def list_documents(patient_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    patient_or_doctor_access(db, actor, patient_id)
    return [document_data(document) for document in db.scalars(select(Document).where(Document.patient_id == patient_id).order_by(Document.created_at.desc()))]


@router.get("/api/documents/{document_id}")
def document_detail(document_id: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient", "doctor")
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    patient_or_doctor_access(db, actor, document.patient_id)
    return {**document_data(document), "pages": document.extracted_text.split("\n\n")}
