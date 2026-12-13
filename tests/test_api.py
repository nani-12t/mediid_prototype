import io
from datetime import datetime, timedelta, timezone

import fitz
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.auth import hasher
from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import Appointment, User


def test_patient_doctor_document_workflow():
    if engine.url.database != "mediid_prototype_test":
        raise AssertionError("Tests require the dedicated mediid_prototype_test database")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        patient = User(email="test.patient@prototype.test", name="Test Patient", role="patient", password_hash=hasher.hash("SyntheticPassword!2026"))
        stranger = User(email="test.stranger@prototype.test", name="Other Patient", role="patient", password_hash=hasher.hash("SyntheticPassword!2026"))
        doctor = User(email="test.doctor@prototype.test", name="Test Doctor", role="doctor", password_hash=hasher.hash("SyntheticPassword!2026"))
        db.add_all([patient, stranger, doctor])
        db.flush()
        db.add(Appointment(patient_id=patient.id, doctor_id=doctor.id, starts_at=datetime.now(timezone.utc) + timedelta(days=1)))
        ids = (patient.id, stranger.id, doctor.id)
    client = TestClient(app)

    def auth(email):
        response = client.post("/api/auth/login", json={"email": email, "password": "SyntheticPassword!2026"})
        assert response.status_code == 200, response.text
        return {"Authorization": "Bearer " + response.json()["token"]}

    patient_headers = auth("test.patient@prototype.test")
    stranger_headers = auth("test.stranger@prototype.test")
    doctor_headers = auth("test.doctor@prototype.test")
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Synthetic laboratory report. Hemoglobin 11.2 g/dL measured on 12 March 2026.")
    response = client.post("/api/documents", headers=patient_headers, files={"file": ("synthetic-lab.pdf", pdf.tobytes(), "application/pdf")})
    assert response.status_code == 200, response.text
    document_id = response.json()["id"]
    assert response.json()["extraction_method"] == "pdf-text"
    assert client.get("/api/documents/" + document_id, headers=stranger_headers).status_code == 403
    query = {"question": "What was the hemoglobin result?"}
    evidence = client.post(f"/api/patients/{ids[0]}/ask", headers=doctor_headers, json=query)
    assert evidence.status_code == 200, evidence.text
    assert evidence.json()["citations"][0]["document_id"] == document_id
    summary = client.post(f"/api/patients/{ids[0]}/summaries", headers=doctor_headers, json=query)
    assert summary.status_code == 200, summary.text
    summary_id = summary.json()["id"]
    assert client.get(f"/api/patients/{ids[0]}/summaries", headers=patient_headers).json() == []
    assert client.post(f"/api/summaries/{summary_id}/approve", headers=patient_headers).status_code == 403
    assert client.post(f"/api/summaries/{summary_id}/approve", headers=doctor_headers).status_code == 200
    assert len(client.get(f"/api/patients/{ids[0]}/summaries", headers=patient_headers).json()) == 1
    vital = client.post(f"/api/patients/{ids[0]}/vitals", headers=patient_headers, json={"systolic": 128, "diastolic": 82})
    assert vital.status_code == 200, vital.text
    assert client.get(f"/api/patients/{ids[0]}/vitals", headers=doctor_headers).json()[0]["systolic"] == 128
    assert client.post(f"/api/patients/{ids[1]}/ask", headers=doctor_headers, json=query).status_code == 403
    agent = client.post("/api/appointments/agent", headers=patient_headers, json={"message": "tomorrow morning", "doctor_id": ids[2]})
    assert agent.status_code == 200, agent.text
    assert agent.json()["suggestions"]
    slot = agent.json()["suggestions"][0]
    booking = client.post("/api/appointments", headers=patient_headers, json={"doctor_id": ids[2], "starts_at": slot["starts_at"]})
    assert booking.status_code == 200, booking.text
    duplicate = client.post("/api/appointments", headers=patient_headers, json={"doctor_id": ids[2], "starts_at": slot["starts_at"]})
    assert duplicate.status_code == 409


def test_research_evaluation_is_reproducible():
    from evaluation.evaluate import run
    first = run()
    assert first == run()
    assert first["answerable_n"] == 5
