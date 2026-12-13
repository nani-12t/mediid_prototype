"""Synthetic research participation; these endpoints never touch clinical records."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..auth import current_user, session
from ..models import User, now
from ..research_fixtures import CATEGORIES, FIXTURES
from ..research_models import (
    ApprovedDataset, DatasetAccessGrant, DatasetAccessLog, ResearchConsent,
    ResearcherProfile, ResearchRequirement, ResearchSubmission, SimulatedCompensation,
)
from ..research_schemas import Participation, ProfileInput, RequirementInput, RequirementView, Review, Transition
from .common import require_role

router = APIRouter(prefix="/api/marketplace", tags=["synthetic research"])
Req = ResearchRequirement
Sub = ResearchSubmission


def require_record(db, model, key, *, lock=False):
    item = db.get(model, key, with_for_update=lock)
    if item is None:
        raise HTTPException(404, "Research record not found")
    return item


def own_requirement(db, actor, key):
    require_role(actor, "researcher")
    item = db.scalar(select(Req).where(Req.id == key, Req.owner_id == actor.id).with_for_update())
    if item is None:
        raise HTTPException(404, "Research requirement not found")
    return item


def audit(db, submission, actor, action):
    db.add(DatasetAccessLog(submission_id=submission.id, actor_id=actor.id, action=action))


def payment_view(payment):
    if payment is None:
        return None
    return {"amount": str(payment.amount), "currency": payment.currency, "state": payment.state,
            "simulation": True}


def submission_view(db, sub):
    requirement = db.get(Req, sub.requirement_id)
    return {"id": sub.id, "requirement_id": sub.requirement_id, "requirement_title": requirement.title,
            "category": FIXTURES[sub.fixture_key]["category"], "state": sub.state,
            "compensation": payment_view(db.get(SimulatedCompensation, sub.id))}


@router.get("/catalog")
def catalog(actor: User = Depends(current_user)):
    require_role(actor, "patient", "researcher", "reviewer")
    return {"categories": CATEGORIES, "fixtures": [
        {"key": key, "category": fixture["category"], "title": fixture["title"]}
        for key, fixture in FIXTURES.items()
    ]}


@router.get("/profile")
def profile(db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "researcher")
    record = require_record(db, ResearcherProfile, actor.id)
    return {"name": actor.name, "email": actor.email, "organization": record.organization, "bio": record.bio}


@router.post("/profile")
def update_profile(body: ProfileInput, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "researcher")
    record = require_record(db, ResearcherProfile, actor.id, lock=True)
    record.organization, record.bio = body.organization, body.bio
    db.commit()
    return profile(db, actor)


@router.get("/requirements", response_model=list[RequirementView])
def requirements(db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient", "researcher", "reviewer")
    if actor.role == "patient":
        query = select(Req).where(Req.state == "active", Req.deadline > now())
    elif actor.role == "researcher":
        query = select(Req).where(Req.owner_id == actor.id)
    else:
        query = select(Req).where(Req.state.in_(["pending_review", "active"]))
    return list(db.scalars(query.order_by(Req.deadline, Req.id)))


@router.post("/requirements", response_model=RequirementView, status_code=201)
def create_requirement(body: RequirementInput, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "researcher")
    if body.deadline <= now():
        raise HTTPException(422, "Submission deadline must be in the future")
    item = Req(owner_id=actor.id, **body.model_dump())
    db.add(item)
    db.commit()
    return item


@router.post("/requirements/{key}", response_model=RequirementView)
def edit_requirement(key: str, body: RequirementInput, db: Session = Depends(session),
                     actor: User = Depends(current_user)):
    item = own_requirement(db, actor, key)
    if item.state != "draft" or body.deadline <= now():
        raise HTTPException(409, "Only drafts with a future deadline can be edited")
    for name, value in body.model_dump().items():
        setattr(item, name, value)
    db.commit()
    return item


@router.post("/requirements/{key}/state", response_model=RequirementView)
def change_state(key: str, body: Transition, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "researcher", "reviewer")
    if actor.role == "researcher":
        item = own_requirement(db, actor, key)
        allowed = {("draft", "pending_review"), ("pending_review", "draft"),
                   ("active", "closed"), ("closed", "completed")}
    else:
        item = require_record(db, Req, key, lock=True)
        allowed = {("pending_review", "draft"), ("pending_review", "active")}
    if (item.state, body.state) not in allowed or (body.state in {"pending_review", "active"} and item.deadline <= now()):
        raise HTTPException(409, "This requirement cannot move to the requested state")
    item.state = body.state
    db.commit()
    return item


@router.get("/submissions")
def submissions(db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient", "researcher", "reviewer")
    query = select(Sub).join(Req)
    if actor.role == "patient":
        query = query.where(Sub.patient_id == actor.id)
    elif actor.role == "researcher":
        query = query.where(Req.owner_id == actor.id)
    return [submission_view(db, item) for item in db.scalars(query.order_by(Sub.created_at.desc()))]


@router.post("/requirements/{key}/submit", status_code=201)
def submit(key: str, body: Participation, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient")
    requirement = require_record(db, Req, key, lock=True)
    fixture = FIXTURES.get(body.fixture_key)
    if requirement.state != "active" or requirement.deadline <= now():
        raise HTTPException(409, "This opportunity is not accepting submissions")
    if not fixture or fixture["category"] not in requirement.categories:
        raise HTTPException(422, "Select an eligible synthetic fixture")
    if db.scalar(select(Sub.id).where(Sub.requirement_id == key, Sub.patient_id == actor.id,
                                      Sub.fixture_key == body.fixture_key)):
        raise HTTPException(409, "This fixture was already submitted for this requirement")
    sub = Sub(requirement_id=key, patient_id=actor.id, fixture_key=body.fixture_key)
    db.add(sub)
    db.flush()
    db.add(ResearchConsent(submission_id=sub.id, scope={
        "requirement": key, "researcher": requirement.owner_id, "purpose": requirement.purpose,
        "category": fixture["category"], "retention_days": requirement.retention_days,
    }))
    db.add(SimulatedCompensation(submission_id=sub.id, amount=requirement.amount, currency=requirement.currency))
    audit(db, sub, actor, "consent_granted")
    audit(db, sub, actor, "compensation_proposed")
    db.commit()
    return submission_view(db, sub)


@router.get("/submissions/{key}/review-material")
def review_material(key: str, response: Response, db: Session = Depends(session),
                    actor: User = Depends(current_user)):
    require_role(actor, "reviewer")
    sub = require_record(db, Sub, key)
    consent = require_record(db, ResearchConsent, key)
    if sub.state != "pending" or consent.withdrawn_at:
        raise HTTPException(409, "This submission is no longer available for review")
    response.headers["Cache-Control"] = "no-store"
    return {**FIXTURES[sub.fixture_key], "purpose": consent.scope["purpose"],
            "retention_days": consent.scope["retention_days"], "synthetic": True}


@router.post("/submissions/{key}/review")
def review(key: str, body: Review, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "reviewer")
    # Lock the requirement first so concurrent approvals cannot exceed its target.
    initial = require_record(db, Sub, key)
    requirement = require_record(db, Req, initial.requirement_id, lock=True)
    sub = db.scalar(select(Sub).where(Sub.id == key).with_for_update().execution_options(populate_existing=True))
    consent = require_record(db, ResearchConsent, key)
    if sub.state != "pending" or consent.withdrawn_at:
        raise HTTPException(409, "Submission is not pending review")
    payment = require_record(db, SimulatedCompensation, key)
    if body.decision == "reject":
        sub.state, payment.state = "rejected", "void"
        audit(db, sub, actor, "submission_rejected")
        audit(db, sub, actor, "compensation_void")
    else:
        if requirement.state not in {"active", "closed"}:
            raise HTTPException(409, "Requirement is not accepting approvals")
        accepted = db.scalar(select(func.count()).select_from(ApprovedDataset).join(Sub).where(Sub.requirement_id == requirement.id))
        if accepted >= requirement.sample_quantity:
            raise HTTPException(409, "The target quantity has already been approved")
        sub.state, payment.state = "approved", "approved"
        dataset = ApprovedDataset(submission_id=sub.id, content=dict(FIXTURES[sub.fixture_key]))
        db.add(dataset)
        db.flush()
        db.add(DatasetAccessGrant(dataset_id=dataset.id, researcher_id=requirement.owner_id,
                                  reviewer_id=actor.id, expires_at=now() + timedelta(days=consent.scope["retention_days"])))
        audit(db, sub, actor, "dataset_granted")
        audit(db, sub, actor, "compensation_approved")
    db.commit()
    return submission_view(db, sub)


def revoke_access(db, sub, actor):
    grant = db.scalar(select(DatasetAccessGrant).join(ApprovedDataset).where(ApprovedDataset.submission_id == sub.id))
    if grant and not grant.revoked_at:
        grant.revoked_at = now()
        audit(db, sub, actor, "dataset_revoked")


@router.post("/submissions/{key}/withdraw")
def withdraw(key: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "patient")
    sub = db.scalar(select(Sub).where(Sub.id == key, Sub.patient_id == actor.id).with_for_update())
    if sub is None:
        raise HTTPException(404, "Research submission not found")
    consent = require_record(db, ResearchConsent, key)
    if not consent.withdrawn_at:
        consent.withdrawn_at = now()
        sub.state = "withdrawn"
        audit(db, sub, actor, "consent_withdrawn")
        revoke_access(db, sub, actor)
        payment = require_record(db, SimulatedCompensation, key)
        if payment.state in {"approved", "proposed"}:
            payment.state = "void"
            audit(db, sub, actor, "compensation_void")
        db.commit()
    return submission_view(db, sub)


@router.post("/submissions/{key}/revoke")
def revoke(key: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "reviewer")
    sub = require_record(db, Sub, key, lock=True)
    revoke_access(db, sub, actor)
    db.commit()
    return {"status": "revoked"}


@router.post("/submissions/{key}/record-compensation")
def record_compensation(key: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "reviewer")
    sub = require_record(db, Sub, key, lock=True)
    payment = require_record(db, SimulatedCompensation, key)
    if sub.state != "approved" or payment.state != "approved":
        raise HTTPException(409, "Only approved simulated compensation can be recorded")
    payment.state = "recorded"
    audit(db, sub, actor, "compensation_recorded")
    db.commit()
    return payment_view(payment)


@router.get("/datasets")
def datasets(db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "researcher")
    rows = db.execute(select(ApprovedDataset, DatasetAccessGrant, ResearchConsent)
                      .join(DatasetAccessGrant).join(ResearchConsent, ResearchConsent.submission_id == ApprovedDataset.submission_id)
                      .where(DatasetAccessGrant.researcher_id == actor.id))
    return [{"id": item.id, "category": item.content["category"], "title": item.content["title"],
             "purpose": consent.scope["purpose"], "expires_at": grant.expires_at,
             "available": not (consent.withdrawn_at or grant.revoked_at or grant.expires_at <= now())}
            for item, grant, consent in rows]


@router.get("/datasets/{key}")
def access_dataset(key: str, response: Response, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "researcher")
    item = db.scalar(select(ApprovedDataset).join(DatasetAccessGrant).where(
        ApprovedDataset.id == key, DatasetAccessGrant.researcher_id == actor.id))
    if item is None:
        raise HTTPException(404, "Approved dataset not found")
    sub = require_record(db, Sub, item.submission_id, lock=True)
    grant = require_record(db, DatasetAccessGrant, item.id)
    consent = require_record(db, ResearchConsent, sub.id)
    if consent.withdrawn_at or grant.revoked_at or grant.expires_at <= now():
        raise HTTPException(403, "Dataset access is no longer available")
    audit(db, sub, actor, "dataset_accessed")
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {**item.content, "purpose": consent.scope["purpose"], "synthetic": True}
