"""Small, reproducible synthetic evidence-retrieval evaluation."""
import json
from dataclasses import dataclass
from time import perf_counter

from app.rag import answer, retrieve


@dataclass
class ExampleChunk:
    id: str
    document_id: str
    ordinal: int
    page: int
    text: str


CHUNKS = [
    ExampleChunk("c1", "lab", 0, 1, "Laboratory report dated 12 March 2026. Hemoglobin measured 11.2 g/dL. White blood cell count was 7200 per microliter."),
    ExampleChunk("c2", "rx", 0, 1, "Prescription dated 14 March 2026. Metformin 500 mg twice daily with meals was recorded."),
    ExampleChunk("c3", "allergy", 0, 1, "Allergy record states a penicillin rash occurred in 2024. No anaphylaxis is documented."),
    ExampleChunk("c4", "vitals", 0, 1, "Visit observations dated 16 March 2026 recorded blood pressure 128/82 mmHg and pulse 76 bpm."),
    ExampleChunk("c5", "imaging", 0, 1, "Chest radiograph dated 15 March 2026 reports clear lung fields and no focal consolidation."),
]
CASES = [
    ("What was the hemoglobin result?", "lab"),
    ("Which medication was prescribed?", "rx"),
    ("Was a penicillin allergy recorded?", "allergy"),
    ("What was the blood pressure?", "vitals"),
    ("What did the chest radiograph report?", "imaging"),
]
UNANSWERABLE = ["What is the patient's blood type?", "When was the appendectomy?", "What is the serum potassium?"]


def run(mode="bm25", *, measure_latency=False):
    names = {chunk.document_id: chunk.document_id + ".pdf" for chunk in CHUNKS}
    top_one = 0
    top_three = 0
    cited = 0
    correct_citation_sets = 0
    latencies = []
    for query, expected in CASES:
        started = perf_counter()
        ranked = [chunk.document_id for _, chunk in retrieve(query, CHUNKS, 3, patient_id="synthetic-evaluation", mode=mode)]
        top_one += bool(ranked and ranked[0] == expected)
        top_three += expected in ranked
        response = answer(query, CHUNKS, names, patient_id="synthetic-evaluation", mode=mode)
        cited += any(citation["document_id"] == expected for citation in response["citations"])
        correct_citation_sets += bool(response["citations"]) and all(citation["document_id"] == expected for citation in response["citations"])
        latencies.append((perf_counter() - started) * 1000)
    abstained = sum(not answer(query, CHUNKS, names, patient_id="synthetic-evaluation", mode=mode)["citations"] for query in UNANSWERABLE)
    result = {"dataset": "synthetic medical snippets", "retrieval_mode": mode, "answerable_n": len(CASES), "unanswerable_n": len(UNANSWERABLE), "retrieval_recall_at_1": top_one / len(CASES), "retrieval_recall_at_3": top_three / len(CASES), "answer_citation_recall": cited / len(CASES), "citation_set_correctness": correct_citation_sets / len(CASES), "unanswerable_abstention_rate": abstained / len(UNANSWERABLE)}
    if measure_latency:
        result["mean_answer_latency_ms"] = round(sum(latencies) / len(latencies), 1)
    return result


def run_all():
    return {mode: run(mode, measure_latency=True) for mode in ("bm25", "dense", "hybrid")}


if __name__ == "__main__":
    print(json.dumps(run_all(), indent=2))
