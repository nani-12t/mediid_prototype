"""Run raw generation on a shared, patient-scoped synthetic retrieval benchmark."""
import argparse
import json
import math
import os
import re
import statistics
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from dotenv import load_dotenv

load_dotenv()
os.environ.setdefault("LOCAL_LLM_MODEL", "google/flan-t5-small")

import chromadb
import fitz
import torch

from app.ai import embed, generate_grounded_answer, llm_configured, local_generator
from app.documents import chunk_pages, extract
from app.rag import retrieve
from evaluation.datasets.corpus import DOCUMENTS
from evaluation.evaluate import ExampleChunk
from evaluation.datasets.gold import CASES

MODES = ("no_context", "bm25", "dense", "hybrid")
PATIENT = "atlas"
ABSTAIN = "insufficient evidence"


def normalized(text):
    return " ".join(re.sub(r"[^\w.%/]+", " ", text.casefold()).split())


def contains(text, phrase):
    return bool(re.search(r"(?<![\w.])" + re.escape(normalized(phrase)) + r"(?![\w/]|\.\d)", normalized(text)))


def load_chunks():
    result = {}
    for source, (patient, content) in DOCUMENTS.items():
        with fitz.open() as pdf:
            pdf.new_page().insert_textbox(fitz.Rect(50, 50, 545, 700), content, fontsize=11)
            pages, _ = extract(pdf.tobytes(), "application/pdf")
        for ordinal, page in enumerate(chunk_pages(pages)):
            result.setdefault(patient, []).append(
                ExampleChunk(f"{source}-{ordinal}", source, ordinal, page["page"], page["text"])
            )
    return result


def local_inference(question, evidence):
    tokenizer, model = local_generator()
    context = " ".join(evidence) or "(none)"
    prompt = (
        "Answer using only the evidence. Return just the value or short phrase. "
        "For comparisons, give both values in question order, separated by a semicolon. "
        "If unavailable, say INSUFFICIENT_EVIDENCE. "
        f"Question: {question} Evidence: {context} Answer:"
    )
    inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=96, do_sample=False)
    return tokenizer.decode(output[0], skip_special_tokens=True).strip()


def score(case, response, ranking, corpus):
    explicit = [int(item) for item in re.findall(r"\[(\d+)\]", response)]
    plain = re.sub(r"\[\d+\]", "", response).strip()
    abstained = normalized(plain).replace("_", " ") == ABSTAIN
    units = [] if abstained else [
        piece.strip() for piece in re.split(r";|\n|,(?!\d)", plain) if piece.strip()
    ]
    traced = [
        {chunk.document_id for chunk in ranking if contains(chunk.text, unit)}
        for unit in units
    ]
    supported = [any(contains(chunk.text, unit) for chunk in corpus) for unit in units]
    if explicit:
        valid = all(1 <= index <= len(ranking) for index in explicit)
        citations = {ranking[index - 1].document_id for index in explicit if 1 <= index <= len(ranking)}
        grounding = valid and all(sources & citations for sources in traced)
    else:
        citations = set().union(*traced)
        grounding = all(traced)
    facts = [any(contains(plain, term) for term in alternatives) for alternatives in case.facts]
    comparison_in_order = True
    if case.category == "comparison" and all(facts):
        offsets = [
            min(normalized(plain).index(normalized(term)) for term in alternatives if contains(plain, term))
            for alternatives in case.facts
        ]
        comparison_in_order = offsets == sorted(offsets)
    exact = normalized(plain) == normalized(case.expected)
    if case.category == "comparison":
        exact = normalized(plain.replace(";", ",")).replace(" , ", " ") == normalized(case.expected)
    expected = set(case.sources)
    ranked_ids = [chunk.document_id for chunk in ranking]
    return {
        "response": response,
        "expected_answer": case.expected,
        "expected_sources": list(case.sources),
        "expected_abstention": case.abstain,
        "ranked_sources": ranked_ids,
        "cited_sources": sorted(citations),
        "citation_origin": "model" if explicit else "literal trace",
        "exact": exact,
        "factual": bool(facts) and all(facts) and comparison_in_order,
        "citation_correct": (bool(units) and grounding and citations == expected) if expected else None,
        "units": units,
        "supported_units": sum(supported),
        "abstained": abstained,
        **{f"recall_at_{k}": len(expected.intersection(ranked_ids[:k])) / len(expected) if expected else None for k in (1, 3, 5)},
    }


def aggregate(rows, mode):
    answerable = [row for row in rows if row["expected_sources"]]
    unsupported = sum(len(r["units"]) - r["supported_units"] for r in rows)
    unit_count = sum(len(r["units"]) for r in rows)
    latencies = sorted(row["latency_ms"] for row in rows)
    return {
        "retrieval": {f"recall_at_{k}": statistics.mean(row[f"recall_at_{k}"] for row in answerable) for k in (1, 3, 5)} if mode != "no_context" else None,
        "generation": {
            "exact_value_accuracy": statistics.mean(r["exact"] for r in answerable),
            "factual_answer_accuracy": statistics.mean(r["factual"] for r in answerable),
            "citation_correctness": statistics.mean(r["citation_correct"] for r in answerable) if mode != "no_context" else None,
            "literal_faithfulness": (unit_count - unsupported) / unit_count if unit_count else None,
            "unsupported_unit_rate": unsupported / unit_count if unit_count else None,
            "answer_units": unit_count,
            "abstention_accuracy": statistics.mean(r["expected_abstention"] == r["abstained"] for r in rows),
            "unanswerable_abstention": statistics.mean(r["abstained"] for r in rows if r["expected_abstention"]),
        },
        "mean_latency_ms": round(statistics.mean(latencies), 2),
        "p95_latency_ms": round(latencies[math.ceil(len(latencies) * .95) - 1], 2),
    }


def run(*, hosted=False):
    torch.set_num_threads(min(torch.get_num_threads(), 4))
    corpus = load_chunks()
    client = chromadb.EphemeralClient()
    # Unique names allow repeated runs within a notebook process.
    from uuid import uuid4
    index = client.create_collection("benchmark_" + uuid4().hex, metadata={"hnsw:space": "cosine"})
    infer = generate_grounded_answer if hosted else local_inference
    if hosted and not llm_configured():
        raise RuntimeError("Hosted comparison requires LLM_API_KEY and LLM_MODEL")
    embed(["Synthetic embedding warm-up"])
    infer("What value was recorded?", ["A synthetic measurement was 42."])
    results = {}
    from app.vector_store import index_chunks
    with patch("app.vector_store.collection", return_value=index):
        for patient, chunks in corpus.items():
            index_chunks(patient, chunks)
        for mode in MODES:
            rows = []
            for case in CASES:
                started = perf_counter()
                matches = [] if mode == "no_context" else retrieve(
                    case.question, corpus[PATIENT], limit=5, patient_id=PATIENT, mode=mode
                )
                ranking = [chunk for _, chunk in matches]
                response = infer(case.question, [chunk.text for chunk in ranking])
                elapsed = (perf_counter() - started) * 1000
                if response is None:
                    raise RuntimeError("No inference response; extractive fallback is prohibited")
                rows.append({"question": case.question, "category": case.category,
                             "latency_ms": round(elapsed, 2), **score(case, response, ranking, corpus[PATIENT])})
            results[mode] = {**aggregate(rows, mode), "cases": rows}
            print(f"Finished {mode}: {len(rows)} model calls", flush=True)
    return {
        "model": os.environ["LLM_MODEL"] if hosted else os.environ["LOCAL_LLM_MODEL"],
        "settings": {"temperature": 0, "max_input_tokens": 512, "max_new_tokens": 96, "sampling": False} if not hosted else {"temperature": 0, "client": "OpenAI-compatible"},
        "answerable": 20, "unanswerable": 5, "configurations": results,
    }


def save(result, name):
    path = Path(__file__).parent / "results" / name
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hosted", action="store_true")
    args = parser.parse_args()
    print(save(run(hosted=args.hosted), "hosted_results.json" if args.hosted else "expanded_results.json"))
