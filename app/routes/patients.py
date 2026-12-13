from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..auth import active_consultations, current_user, session
from ..models import User
from fastapi import APIRouter
from .common import user_data, require_role


router = APIRouter()


@router.get("/api/patients")
def patients(db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "doctor")
    ids = active_consultations(actor.id)
    return [user_data(user) for user in db.scalars(select(User).where(User.id.in_(ids)).order_by(User.name))]
