from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..auth import current_user, session
from ..models import User
from fastapi import APIRouter
from .common import user_data


router = APIRouter()


@router.get("/api/doctors")
def doctors(db: Session = Depends(session), actor: User = Depends(current_user)):
    return [user_data(user) for user in db.scalars(select(User).where(User.role == "doctor").order_by(User.name))]
