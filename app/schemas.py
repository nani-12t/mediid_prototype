"""API request contracts."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class Login(BaseModel):
    email: str
    password: str


class Register(Login):
    role: Literal["patient", "researcher"] = "patient"
    name: str = Field(min_length=2, max_length=120)


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=1000)


class EvidenceQuestion(Question):
    generate: bool = False


class VitalInput(BaseModel):
    systolic: Optional[int] = Field(default=None, ge=40, le=300)
    diastolic: Optional[int] = Field(default=None, ge=20, le=200)
    heart_rate: Optional[int] = Field(default=None, ge=20, le=250)
    spo2: Optional[int] = Field(default=None, ge=0, le=100)
    temperature_c: Optional[float] = Field(default=None, ge=25, le=45)


class Booking(BaseModel):
    consultation_type: Literal["in_person", "online"] = "in_person"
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
