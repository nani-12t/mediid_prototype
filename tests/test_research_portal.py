from datetime import timedelta
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.auth import token
from app.db import SessionLocal
from app.main import app
from app.models import Appointment, User, now
from app.research_models import DatasetAccessGrant, DatasetAccessLog, ResearchSubmission


@pytest.fixture
def workspace():
    with TestClient(app) as client:
        with SessionLocal.begin() as db:
            users = {}
            for name, role in {"patient": "patient", "stranger": "patient", "doctor": "doctor",
                               "other_doctor": "doctor", "reviewer": "reviewer"}.items():
                user = User(email=f"{uuid4().hex}@prototype.test", name=name, role=role, password_hash="unused")
                db.add(user)
                users[name] = user
            db.flush()
        yield client, users


def headers(user):
    jwt_token = user if isinstance(user, str) else token(user)
    return {"Authorization": f"Bearer {jwt_token}"}


def register_researcher(client):
    credentials = {"email": f"{uuid4().hex}@prototype.test", "password": "SyntheticOnly!2026"}
    result = client.post("/api/auth/register", json={"name": "Demo Researcher", "role": "researcher", **credentials})
    assert result.status_code == 200, result.text
    logged_in = client.post("/api/auth/login", json=credentials)
    assert logged_in.status_code == 200
    assert logged_in.json()["user"]["role"] == "researcher"
    return headers(logged_in.json()["token"])


def test_online_appointment_access_is_private_and_time_limited(workspace, monkeypatch):
    client, users = workspace
    patient, doctor = headers(users["patient"]), headers(users["doctor"])
    choices = client.get(f"/api/doctors/{users['doctor'].id}/slots", headers=patient).json()
    payload = {"doctor_id": users["doctor"].id, "starts_at": choices[-1]["starts_at"], "consultation_type": "online"}
    created = client.post("/api/appointments", json=payload, headers=patient)
    assert created.status_code == 200, created.text
    key = created.json()["id"]
    assert created.json()["consultation_type"] == "online"
    assert "meeting_id" not in created.json()
    assert client.post("/api/appointments", json=payload, headers=patient).status_code == 409
    assert client.get("/api/appointments", headers=doctor).json()[0]["consultation_type"] == "online"
    path = f"/api/appointments/{key}/join"
    assert client.post(path).status_code in {401, 403}
    assert client.post(path, headers=patient).status_code == 409
    for user in ("stranger", "other_doctor"):
        assert client.post(path, headers=headers(users[user])).status_code == 404
    assert client.post(f"/api/appointments/{key}/cancel", headers=patient).status_code == 200
    with SessionLocal.begin() as db:
        item = db.get(Appointment, key)
        room = item.meeting_id
        item.starts_at = now()
    assert client.post(path, headers=doctor).status_code == 409
    with SessionLocal.begin() as db:
        db.get(Appointment, key).status = "booked"
    monkeypatch.delenv("MEETING_GATEWAY_URL", raising=False)
    monkeypatch.delenv("MEETING_SIGNING_KEY", raising=False)
    for actor in (patient, doctor):
        result = client.post(path, headers=actor)
        assert result.json()["mode"] == "demo"
        assert "no-store" == result.headers["Cache-Control"]
    assert client.get("/api/patients", headers=doctor).json() == []
    test_signing_key = "online-consultation-fixture-" + uuid4().hex
    monkeypatch.setenv("MEETING_GATEWAY_URL", "https://consultation.example.test/join")
    monkeypatch.setenv("MEETING_SIGNING_KEY", test_signing_key)
    link = client.post(path, headers=doctor).json()["url"]
    credential = jwt.decode(link.split("#token=")[1], test_signing_key, algorithms=["HS256"],
                            audience="mediid-meeting-gateway", issuer="mediid-prototype")
    assert credential["room"] == room and credential["role"] == "doctor"
    assert "sub" not in credential and not credential["record"]
    with SessionLocal.begin() as db:
        db.get(Appointment, key).starts_at = now() - timedelta(hours=2)
    assert client.post(path, headers=doctor).status_code == 409


def requirement():
    return {"title": "Synthetic sodium study", "organization": "Synthetic laboratory",
            "objective": "Evaluate sodium text extraction", "description": "Work only on artificial records",
            "categories": ["Laboratory reports"], "sample_quantity": 2,
            "eligibility": "Synthetic laboratory fixture", "purpose": "Measure text extraction",
            "retention_days": 2, "deadline": (now() + timedelta(days=3)).isoformat(),
            "amount": "12.50", "currency": "INR", "budget": "25.00"}


def test_research_requirement_consent_review_and_dataset_isolation(workspace):
    client, users = workspace
    researcher, other = register_researcher(client), register_researcher(client)
    patient, stranger, reviewer = (headers(users[key]) for key in ("patient", "stranger", "reviewer"))
    url = "/api/marketplace"
    assert client.get(url + "/profile", headers=researcher).status_code == 200
    assert client.get("/api/appointments", headers=researcher).status_code == 403
    for resource in ("documents", "vitals", "summaries", "encounters", "prescriptions"):
        assert client.get(f"/api/patients/{users['patient'].id}/{resource}", headers=researcher).status_code == 403
    assert client.get("/api/documents/nonexistent", headers=researcher).status_code == 403
    assert client.post(url + "/requirements", headers=researcher, json={**requirement(), "budget": "1.00"}).status_code == 422
    created = client.post(url + "/requirements", headers=researcher, json=requirement())
    assert created.status_code == 201, created.text
    key = created.json()["id"]
    path = f"{url}/requirements/{key}"
    assert client.post(path, headers=other, json=requirement()).status_code == 404
    assert client.post(path + "/state", headers=researcher, json={"state": "active"}).status_code == 409
    assert client.post(path + "/state", headers=researcher, json={"state": "pending_review"}).status_code == 200
    assert client.post(path + "/state", headers=reviewer, json={"state": "active"}).status_code == 200
    assert any(row["id"] == key for row in client.get(url + "/requirements", headers=patient).json())
    assert client.post(path + "/submit", headers=patient, json={"fixture_key": "demo-lab", "consent": False}).status_code == 422
    assert client.post(path + "/submit", headers=patient, json={"fixture_key": "clinical-record", "consent": True}).status_code == 422
    ids = []
    for owner in (patient, stranger):
        response = client.post(path + "/submit", headers=owner, json={"fixture_key": "demo-lab", "consent": True})
        assert response.status_code == 201, response.text
        ids.append(response.json()["id"])
        assert response.json()["compensation"]["state"] == "proposed"
    sub = f"{url}/submissions/{ids[0]}"
    assert client.post(sub + "/withdraw", headers=stranger).status_code == 404
    assert client.post(sub + "/review", headers=researcher, json={"decision": "approve"}).status_code == 403
    assert client.get(sub + "/review-material", headers=researcher).status_code == 403
    material = client.get(sub + "/review-material", headers=reviewer).json()
    assert material["synthetic"] and "patient_id" not in material
    assert client.get(url + "/submissions", headers=other).json() == []
    assert client.get(url + "/datasets", headers=researcher).json() == []
    for identifier in ids:
        response = client.post(url + "/submissions/" + identifier + "/review", headers=reviewer, json={"decision": "approve"})
        assert response.status_code == 200, response.text
        assert "patient_id" not in response.json()
    data = client.get(url + "/datasets", headers=researcher)
    assert data.status_code == 200, data.text
    assert len(data.json()) == 2
    recorded = client.post(sub + "/record-compensation", headers=reviewer)
    assert recorded.json() == {"amount": "12.50", "currency": "INR", "state": "recorded", "simulation": True}
    with SessionLocal.begin() as db:
        from app.research_models import ApprovedDataset
        keyed = dict(db.execute(select(ApprovedDataset.submission_id, ApprovedDataset.id)
                                .where(ApprovedDataset.submission_id.in_(ids))).all())
    dataset = f"{url}/datasets/{keyed[ids[0]]}"
    assert client.get(dataset, headers=other).status_code == 404
    assert client.get(dataset, headers=researcher).json()["synthetic"]
    assert client.post(sub + "/withdraw", headers=patient).status_code == 200
    assert client.get(dataset, headers=researcher).status_code == 403
    with SessionLocal.begin() as db:
        db.get(DatasetAccessGrant, keyed[ids[1]]).expires_at = now() - timedelta(seconds=1)
    expired = f"{url}/datasets/{keyed[ids[1]]}"
    assert client.get(expired, headers=researcher).status_code == 403
    assert client.post(url + "/submissions/" + ids[1] + "/revoke", headers=reviewer).status_code == 200
    with SessionLocal() as db:
        events = set(db.scalars(select(DatasetAccessLog.action).where(DatasetAccessLog.submission_id == ids[0])))
        assert {"consent_granted", "dataset_granted", "dataset_accessed", "consent_withdrawn",
                "dataset_revoked", "compensation_recorded"}.issubset(events)
        assert db.get(ResearchSubmission, ids[0]).state == "withdrawn"


def test_manual_model_comparison_and_benchmark_save(workspace, monkeypatch):
    from app import research_evaluation

    client, users = workspace
    researcher, other = register_researcher(client), register_researcher(client)
    calls = []

    def fake_generate(model, question, passages):
        calls.append((model, tuple(passages)))
        return ("36 ng/mL [1]" if "ferritin" in question else "INSUFFICIENT_EVIDENCE", 90, 6, False)

    monkeypatch.setattr(research_evaluation, "generate", fake_generate)
    payload = {"question": "What was ferritin?", "model": "both", "retrieval": "bm25", "top_k": 1,
               "expected_answer": "36 ng/mL", "expected_sources": ["h-ferritin"], "save": True}
    response = client.post("/api/research/manual", headers=researcher, json=payload)
    assert response.status_code == 200, response.text
    result = response.json()
    assert calls == [("flan", ("Ferritin result 36 ng/mL.",)), ("qwen", ("Ferritin result 36 ng/mL.",))]
    assert result["recall_at_k"] == 1
    assert all(row["exact_answer_match"] for row in result["responses"])
    path = "/api/research/experiments/" + result["experiment_id"]
    assert client.get(path, headers=researcher).status_code == 200
    assert client.get(path, headers=other).status_code == 404
    assert client.post("/api/research/manual", headers=headers(users["patient"]), json=payload).status_code == 403
    assert client.post("/api/research/manual", headers=researcher,
                       json={**payload, "expected_sources": ["foreign-blood"]}).status_code == 422
    saved = client.post("/api/research/benchmarks/run", headers=researcher,
                        json={"model": "flan", "retrieval": "bm25", "pipeline": "validated"})
    assert saved.status_code == 202, saved.text
    result = client.get("/api/research/experiments/" + saved.json()["id"], headers=researcher).json()
    assert result["status"] == "completed"
    assert result["result"]["cases"] == 8
    assert len(client.get("/api/research/benchmarks", headers=researcher).json()) == 6
