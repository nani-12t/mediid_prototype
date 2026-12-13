"""Issue a short-lived private-room credential, or show the non-video demo."""
import os
from datetime import timedelta
from urllib.parse import urlencode, urlsplit

import jwt
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ..auth import current_user, session
from ..models import Appointment, User, now
from .common import require_role
from .consultations import ACCESS_WINDOW

router = APIRouter()
EARLY_JOIN = timedelta(minutes=5)


def can_join(appointment, instant):
    return (appointment.consultation_type == "online" and appointment.status == "booked"
            and appointment.starts_at - EARLY_JOIN <= instant < appointment.starts_at + ACCESS_WINDOW)


@router.post("/api/appointments/{appointment_id}/join")
def join_consultation(appointment_id: str, response: Response, db: Session = Depends(session),
                      actor: User = Depends(current_user)):
    require_role(actor, "patient", "doctor")
    item = db.get(Appointment, appointment_id)
    assigned = item and (item.patient_id if actor.role == "patient" else item.doctor_id) == actor.id
    if not assigned:
        raise HTTPException(404, "Appointment not found")
    instant = now()
    if not can_join(item, instant) or not item.meeting_id:
        raise HTTPException(409, "This online appointment cannot be joined now")
    response.headers["Cache-Control"] = "no-store"
    gateway = os.getenv("MEETING_GATEWAY_URL", "").strip()
    key = os.getenv("MEETING_SIGNING_KEY", "")
    if not gateway and not key:
        return {"mode": "demo", "message": "Private consultation lobby demo. No live video provider is configured."}
    parsed = urlsplit(gateway)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or len(key) < 32):
        raise HTTPException(503, "Private meeting gateway configuration is incomplete")
    expires = min(instant + timedelta(minutes=2), item.starts_at + ACCESS_WINDOW)
    # Separate from the API token, with no patient identifier in the credential.
    credential = jwt.encode({"iss": "mediid-prototype", "aud": "mediid-meeting-gateway",
                             "room": item.meeting_id, "role": actor.role,
                             "iat": instant, "exp": expires, "record": False}, key, algorithm="HS256")
    return {"mode": "gateway", "url": gateway + "#" + urlencode({"token": credential}), "expires_at": expires}
