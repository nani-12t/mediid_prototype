import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import session
from .db import Base, engine
from .migrations import upgrade
from .models import User
from .routes import authentication, patients, doctors, documents, appointments, clinical, vitals, evidence, research, consultations, meeting, marketplace


@asynccontextmanager
async def lifespan(application):
    Base.metadata.create_all(engine)
    upgrade()
    yield


app = FastAPI(title="MEDIID Prototype API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("CORS_ORIGIN", "http://localhost:5173")], allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])

for module in (authentication, patients, doctors, documents, appointments, clinical, vitals, evidence, research, consultations, meeting, marketplace):
    app.include_router(module.router)


@app.get("/api/health")
def health(db: Session = Depends(session)):
    db.execute(select(User.id).limit(1))
    return {"status": "ok", "database": "postgresql"}
