from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from openai import APIConnectionError

from app.appointment_agent import LOCAL_TZ, find_appointments


def test_hosted_intent_cannot_inject_slots_and_outage_falls_back(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "synthetic-mock-only")
    monkeypatch.setenv("LLM_MODEL", "mock-model")
    tomorrow = datetime.now(LOCAL_TZ).replace(hour=10, minute=0, second=0, microsecond=0) + timedelta(days=1)
    slot = {"starts_at": tomorrow.astimezone(timezone.utc).isoformat()}
    doctors = [{"id": "doctor-a", "name": "Synthetic Doctor"}]
    payload = '{"day": null, "period": "morning", "doctor_id": "other", "book": true}'
    response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=payload))])
    with patch("openai.OpenAI") as factory:
        create = factory.return_value.chat.completions.create
        create.return_value = response
        found = find_appointments("tomorrow morning", "doctor-a", doctors, {"doctor-a": [slot]})
        assert found["interpretation"] == "llm"
        assert found["doctor_id"] == "doctor-a"
        assert found["suggestions"] == [slot]
        create.side_effect = APIConnectionError(request=httpx.Request("POST", "https://example.invalid"))
        found = find_appointments("tomorrow morning", "doctor-a", doctors, {"doctor-a": [slot]})
        assert found["interpretation"] == "rules"
        assert found["suggestions"] == [slot]
