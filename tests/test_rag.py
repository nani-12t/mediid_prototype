import pytest

from evaluation.evaluate import CHUNKS, ExampleChunk, run
from app.rag import answer
from app.vector_store import dense_search, index_chunks


@pytest.mark.models
def test_hybrid_retrieval_citations_and_abstention():
    metrics = run("hybrid")
    assert metrics["retrieval_recall_at_1"] == 1.0
    assert metrics["answer_citation_recall"] == 1.0
    assert metrics["unanswerable_abstention_rate"] == 1.0
    names = {chunk.document_id: chunk.document_id + ".pdf" for chunk in CHUNKS}
    result = answer("What is the patient's blood type?", CHUNKS, names, patient_id="synthetic-evaluation")
    assert not result["citations"]


@pytest.mark.models
def test_dense_index_filters_other_patients():
    foreign = ExampleChunk("foreign-chunk", "foreign-doc", 0, 1, "Synthetic penicillin rash, foreign patient only.")
    own = ExampleChunk("own-chunk", "own-doc", 0, 1, "Synthetic hemoglobin 11.2 g/dL, own patient only.")
    index_chunks("foreign-patient", [foreign])
    results = dense_search("penicillin rash", "own-patient", [own])
    assert [chunk.id for _, chunk in results] == [own.id]


@pytest.mark.models
def test_local_model_generates_cited_synthetic_answer():
    names = {chunk.document_id: chunk.document_id + ".pdf" for chunk in CHUNKS}
    result = answer("What was the hemoglobin result?", CHUNKS, names, patient_id="synthetic-evaluation", generate=True)
    assert result["generation"] == "local-llm"
    assert "11.2 g/dL [1]" in result["answer"]
    assert result["citations"][0]["document_id"] == "lab"
