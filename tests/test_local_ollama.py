
import httpx

from app.rag import answer
from evaluation.evaluate import CHUNKS


def test_ollama_config_preserves_app_citations_and_extracts_on_outage(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setenv("LOCAL_LLM_BACKEND", "ollama")
    monkeypatch.setenv("LOCAL_LLM_MODEL", "test-model")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    names = {chunk.document_id: chunk.document_id + ".pdf" for chunk in CHUNKS}

    def fake_post(url, *, json, **kwargs):
        assert url == "http://127.0.0.1:11434/api/chat"
        assert json["model"] == "test-model"
        assert json["options"]["temperature"] == 0
        assert kwargs["trust_env"] is False
        return httpx.Response(200, json={"done": True, "message": {"content": "11.2 g/dL"}},
                              request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", fake_post)
    result = answer("What was the hemoglobin result?", CHUNKS, names, mode="bm25", generate=True)
    assert result["generation"] == "local-llm"
    assert result["answer"] == "11.2 g/dL [1]"
    assert result["citations"][0]["document_id"] == "lab"

    def unavailable(*args, **kwargs):
        raise httpx.ConnectError("synthetic outage")

    monkeypatch.setattr(httpx, "post", unavailable)
    result = answer("What was the hemoglobin result?", CHUNKS, names, mode="bm25", generate=True)
    assert result["generation"] == "extractive-fallback"

    def unexpected(*args, **kwargs):
        raise AssertionError("The evidence gate must prevent this inference call")

    monkeypatch.setattr(httpx, "post", unexpected)
    result = answer("What is the blood type?", CHUNKS, names, mode="bm25", generate=True)
    assert result["citations"] == []
