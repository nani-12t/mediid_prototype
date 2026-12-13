"""Measure real HTTP denial against the existing dedicated PostgreSQL test database."""
import json
import os
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

from evaluation.datasets.gold import ACCESS_CASES


def run():
    load_dotenv()
    url = os.environ["TEST_DATABASE_URL"]
    if make_url(url).database != "mediid_prototype_test":
        raise RuntimeError("Access benchmark requires the existing dedicated test database")
    os.environ["DATABASE_URL"] = url

    from fastapi.testclient import TestClient
    from sqlalchemy.orm import Session

    from app.auth import session, token
    from app.db import engine
    from app.main import app
    from app.models import Appointment, Chunk, Document, User, now

    if engine.url != make_url(url):
        raise RuntimeError("Application engine does not target the dedicated test database")

    results = []
    with engine.connect() as connection, connection.begin() as transaction:
        def isolated_session():
            with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
                yield db

        with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
            users = {
                label: User(email=f"{uuid4()}@prototype.test", name="Synthetic " + label,
                            role="doctor" if label == "doctor" else "patient", password_hash="unused")
                for label in ("patient", "stranger", "doctor")
            }
            db.add_all(users.values())
            db.flush()
            marker = "Synthetic protected marker " + uuid4().hex
            document = Document(patient_id=users["patient"].id, filename="protected.pdf",
                                media_type="application/pdf", sha256="0" * 64, storage_key=uuid4().hex,
                                extracted_text=marker, extraction_method="pdf-text")
            db.add(document)
            db.flush()
            db.add(Chunk(document_id=document.id, ordinal=0, page=1, text=marker))
            db.add(Appointment(patient_id=users["stranger"].id, doctor_id=users["doctor"].id,
                               starts_at=now() - timedelta(days=31), status="completed"))
            ids = {label: user.id for label, user in users.items()}
            ids["document"] = document.id
            tokens = {label: token(user) for label, user in users.items()}
            db.commit()

        app.dependency_overrides[session] = isolated_session
        try:
            client = TestClient(app)
            owner = client.get(f"/api/documents/{ids['document']}",
                               headers={"Authorization": "Bearer " + tokens["patient"]})
            assert owner.status_code == 200 and marker in owner.text
            for name, method, path, actor, body, expected in ACCESS_CASES:
                response = client.request(method, path.format(**ids), json=body,
                                          headers={"Authorization": "Bearer " + tokens[actor]})
                exposed = marker in response.text or (response.is_success and bool(response.json()))
                results.append({"case": name, "expected_status": expected, "actual_status": response.status_code,
                                "expected_abstention": True, "exposed": exposed})
        finally:
            app.dependency_overrides.pop(session, None)
            transaction.rollback()

    return {"scope": "Shared HTTP gate before retrieval or generation; independent of RAG mode",
            "attempts": len(results), "unauthorized_exposure_rate": sum(r["exposed"] for r in results) / len(results),
            "expected_denials": sum(r["expected_status"] == r["actual_status"] for r in results),
            "cases": results}


if __name__ == "__main__":
    result = run()
    (Path(__file__).parent / "results" / "access_results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if result["expected_denials"] != result["attempts"] or result["unauthorized_exposure_rate"]:
        raise SystemExit(1)
