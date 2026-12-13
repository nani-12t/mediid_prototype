"""Manual inference and benchmark re-runs on an isolated synthetic corpus."""
import os
import re
from functools import lru_cache
from threading import Lock
from time import perf_counter

from fastapi import HTTPException

from .rag import answer_from_matches, retrieve
from .vector_store import dense_search
from evaluation.datasets.heldout import CASES, RECORDS
from evaluation.evaluate import ExampleChunk

INFERENCE_LOCK = Lock()
MODELS = {"flan": ("RESEARCH_FLAN_MODEL", "google/flan-t5-small"),
          "qwen": ("RESEARCH_QWEN_MODEL", "qwen2.5:0.5b")}
CORPUS = tuple(ExampleChunk(key, key, 1, 1, value) for key, value in RECORDS.items() if not key.startswith("foreign"))


@lru_cache(maxsize=1)
def research_index():
    import chromadb

    return chromadb.EphemeralClient().get_or_create_collection(
        "prototype_synthetic_research", metadata={"hnsw:space": "cosine"})


def research_dense(question, patient_id, chunks, limit):
    return dense_search(question, patient_id, chunks, limit=limit, index=research_index())


def model_name(model):
    key, default = MODELS[model]
    return os.getenv(key, default).strip() or default


def generate(model, question, passages):
    from evaluation.inference import comparison_prompt, flan_raw, qwen_raw

    prompt = comparison_prompt(question, passages)
    infer = flan_raw if model == "flan" else qwen_raw
    return infer(model_name(model), prompt)


def milliseconds(start):
    return round((perf_counter() - start) * 1000, 2)


def evaluate(body):
    from evaluation.scoring import normalized, score
    from evaluation.datasets.gold import Case

    source_ids = {chunk.document_id for chunk in CORPUS}
    expected = set(body.expected_sources)
    if not expected <= source_ids:
        raise HTTPException(422, "All expected source IDs must belong to the visible synthetic corpus")
    started = perf_counter()
    matches = [] if body.retrieval == "no_context" else retrieve(
        body.question, CORPUS, limit=body.top_k, patient_id="synthetic-research",
        mode=body.retrieval, dense_retriever=research_dense)
    retrieval_ms = milliseconds(started)
    ranking = [chunk for _, chunk in matches]
    expected_answer = (body.expected_answer or "").strip()
    if expected_answer and not normalized(expected_answer):
        raise HTTPException(422, "Expected answer must contain a value or an abstention label")
    case = Case("manual", body.question, expected_answer, (), tuple(expected))
    filters = {"model_input_limit": 512, "max_new_tokens": 48, "sampling": False,
               "prompt": "numbered-evidence-v1", "pipeline": body.pipeline}
    passages = [{"source": chunk.document_id, "page": chunk.page, "text": chunk.text, "score": round(value, 6)}
                for value, chunk in matches]
    responses = []
    for model in ("flan", "qwen") if body.model == "both" else (body.model,):
        generated = []
        generation_ms = 0.0

        def infer(question, evidence):
            nonlocal generation_ms
            before = perf_counter()
            try:
                result = generate(model, question, evidence)
                generated.append(result)
                return None if result[3] and body.pipeline == "validated" else result[0]
            finally:
                generation_ms += milliseconds(before)

        processing = perf_counter()
        try:
            if body.pipeline == "raw":
                raw = infer(body.question, [chunk.text for chunk in ranking])
                mode = "raw-model"
                shown = raw
            else:
                result = answer_from_matches(body.question, matches, {c.document_id: c.document_id for c in ranking},
                                             generate=True, generator=infer, generation_label="validated-model")
                mode = result.get("generation", "insufficient-evidence")
                shown = result["answer"] if result["citations"] else "Insufficient evidence in the synthetic research corpus."
                citation_sources = {c["chunk_id"]: i for i, c in enumerate(result["citations"], 1)}
                positions = {citation_sources[chunk.id]: i for i, chunk in enumerate(ranking, 1)
                             if chunk.id in citation_sources}
                raw = re.sub(r"\[(\d+)\]", lambda m: f"[{positions[int(m[1])]}]", shown) if positions else "INSUFFICIENT_EVIDENCE"
            scored = score(case, raw, ranking, ranking)
            references = [int(number) for number in re.findall(r"\[(\d+)\]", raw)]
            responses.append({
                "model": model_name(model), "backend": "Transformers" if model == "flan" else "Ollama",
                "answer": shown, "mode": mode, "invoked_model": bool(generated),
                "input_tokens": generated[0][1] if generated else None,
                "output_tokens": generated[0][2] if generated else None,
                "length_capped": generated[0][3] if generated else None,
                "citations": [{"source": ranking[i - 1].document_id, "page": ranking[i - 1].page}
                              for i in sorted(set(references)) if 1 <= i <= len(ranking)],
                "invalid_citation_positions": sorted({i for i in references if i < 1 or i > len(ranking)}),
                "validation": {"raw-model": "not applied", "validated-model": "literal evidence verified",
                               "extractive-fallback": "model output rejected; extract shown",
                               "insufficient-evidence": "abstained"}[mode],
                "abstained": scored["abstained"],
                "unsupported_literal_units": len(scored["units"]) - scored["supported_units"] if ranking else None,
                "scorable_units": len(scored["units"]) if ranking else None,
                "exact_answer_match": scored["exact"] if expected_answer else None,
                "generation_ms": round(generation_ms, 2), "total_ms": round(retrieval_ms + milliseconds(processing), 2),
            })
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            from logging import getLogger

            getLogger(__name__).warning("Research model %s unavailable (%s)", model, type(exc).__name__)
            responses.append({"model": model_name(model), "mode": "unavailable",
                              "error": "Local inference failed or the model/context is unavailable. No substitute was scored.",
                              "generation_ms": generation_ms, "total_ms": round(retrieval_ms + milliseconds(processing), 2)})
        except Exception as exc:
            from httpx import HTTPError

            if not isinstance(exc, HTTPError):
                raise
            responses.append({"model": model_name(model), "mode": "unavailable",
                              "error": "Local Ollama could not complete inference. Check the server and installed model.",
                              "generation_ms": generation_ms, "total_ms": round(retrieval_ms + milliseconds(processing), 2)})
    return {"question": body.question, "dataset": "held-out-synthetic-v1", "settings": filters,
            "passages": passages, "retrieval_ms": retrieval_ms, "responses": responses,
            "recall_at_k": len(expected & {p["source"] for p in passages}) / len(expected)
            if expected and body.retrieval != "no_context" else None,
            "expected_sources": body.expected_sources, "expected_answer": expected_answer}


def benchmark(body):
    from .research_schemas import EvaluationInput

    rows = [evaluate(EvaluationInput(**body.model_dump(), question=case.question,
                                   expected_answer=case.expected, expected_sources=list(case.sources))) for case in CASES]
    summary = []
    for index, label in enumerate(("flan", "qwen") if body.model == "both" else (body.model,)):
        responses = [row["responses"][index] for row in rows]
        measured = [(case, item) for case, item in zip(CASES, responses) if item["mode"] != "unavailable"]
        answerable = [item for case, item in measured if not case.abstain]
        unanswerable = [item for case, item in measured if case.abstain]
        summary.append({"model": model_name(label), "completed": len(measured), "expected": len(CASES),
                        "exact_count": sum(item["exact_answer_match"] for item in answerable),
                        "answerable_measured": len(answerable),
                        "correct_abstentions": sum(item["abstained"] for item in unanswerable),
                        "unanswerable_measured": len(unanswerable)})
    return {"dataset": "held-out-synthetic-v1", "cases": len(CASES), "summary": summary, "rows": rows}
