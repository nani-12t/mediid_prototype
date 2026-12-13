"""Evaluate raw models and validated application answers on new synthetic cases."""
import re
from time import perf_counter
from unittest.mock import patch

import chromadb
import torch

from app.rag import answer, retrieve
from app.vector_store import index_chunks
from evaluation.benchmark import aggregate, save, score
from evaluation.datasets.heldout import CASES, RECORDS
from evaluation.evaluate import ExampleChunk
from evaluation.generation_study import FLAN, QWEN, comparison_prompt, flan_raw, qwen_raw


def run():
    torch.set_num_threads(2)
    corpus = [ExampleChunk(key, key, 1, 1, text) for key, text in RECORDS.items() if not key.startswith("foreign")]
    foreign = [ExampleChunk("foreign-blood", "foreign-blood", 1, 1, RECORDS["foreign-blood"])]
    names = {chunk.id: chunk.id + ".pdf" for chunk in corpus}
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection("heldout-validation")
    rows = {mode: [] for mode in ("raw_flan", "raw_qwen", "validated_qwen")}
    with patch("app.vector_store.collection", return_value=collection), patch.dict(
        "os.environ", {"LLM_API_KEY": "", "LOCAL_LLM_BACKEND": "ollama", "LOCAL_LLM_MODEL": QWEN}
    ):
        index_chunks("heldout", corpus)
        index_chunks("foreign", foreign)
        raw_prompt = comparison_prompt("What color is documented?", ["Color blue."])
        flan_raw(FLAN, raw_prompt)
        qwen_raw(QWEN, raw_prompt)
        for case in CASES:
            started = perf_counter()
            ranking = [chunk for _, chunk in retrieve(case.question, corpus, patient_id="heldout", mode="hybrid")]
            retrieval_ms = (perf_counter() - started) * 1000
            prompt = comparison_prompt(case.question, [chunk.text for chunk in ranking])
            for key, model, infer in (("raw_flan", FLAN, flan_raw), ("raw_qwen", QWEN, qwen_raw)):
                started = perf_counter()
                raw = infer(model, prompt)[0]
                elapsed = (perf_counter() - started) * 1000 + retrieval_ms
                rows[key].append({"question": case.question, "latency_ms": round(elapsed, 2),
                                  **score(case, raw, ranking, corpus)})
            started = perf_counter()
            result = answer(case.question, corpus, names, patient_id="heldout", mode="hybrid", generate=True)
            elapsed = (perf_counter() - started) * 1000
            positions = {i + 1: ranking.index(next(c for c in ranking if c.id == citation["chunk_id"])) + 1
                         for i, citation in enumerate(result["citations"])}
            response = re.sub(r"\[(\d+)\]", lambda m: f"[{positions.get(int(m[1]), 0)}]", result["answer"])
            if not result["citations"]:
                response = "INSUFFICIENT_EVIDENCE"
            rows["validated_qwen"].append({"question": case.question, "latency_ms": round(elapsed, 2),
                                           "mode": result.get("generation", "insufficient-evidence"),
                                           "application_answer": result["answer"],
                                           **score(case, response, ranking, corpus)})
    exposed = sum(any(source.startswith("foreign") for source in row["ranked_sources"])
                  for row in rows["validated_qwen"])
    return {"answerable": 4, "unanswerable": 4, "patient_isolation": {"queries": len(CASES), "exposures": exposed},
            "modes": {mode: {**aggregate(values, "hybrid"), "cases": values} for mode, values in rows.items()}}


if __name__ == "__main__":
    print(save(run(), "heldout_validation_results.json"))
