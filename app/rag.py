import math
import os
import re
from collections import Counter

from .ai import generate_grounded_answer, local_llm_configured, llm_configured


STOP = {"a", "an", "and", "are", "as", "at", "be", "by", "did", "do", "for", "from", "has", "have", "in", "is", "it", "of", "on", "or", "the", "to", "was", "were", "what", "when", "which", "with", "result", "report", "recorded"}
EQUIVALENTS = {"medication": "prescription", "medications": "prescription", "prescribed": "prescription", "prescriptions": "prescription"}
ABSTAIN = "I could not find supported evidence in this patient's uploaded documents."


def terms(value):
    return [EQUIVALENTS.get(term, term) for term in re.findall(r"[a-z0-9]+", value.lower()) if len(term) > 1 and term not in STOP]


def retrieve(question, chunks, limit=4, patient_id=None, mode=None):
    mode = mode or os.getenv("RAG_MODE", "hybrid" if patient_id else "bm25")
    if mode not in {"bm25", "dense", "hybrid"}:
        raise ValueError("RAG_MODE must be bm25, dense or hybrid")
    if mode != "bm25":
        if not patient_id:
            raise ValueError("Dense retrieval requires a patient_id")
        from .vector_store import dense_search

        dense = dense_search(question, patient_id, chunks, limit=max(limit, 8))
        if mode == "dense":
            return [(score, chunk) for score, chunk in dense if score >= 0.55][:limit]
        lexical = _bm25(question, chunks, max(limit, 8))
        scores = {}
        by_id = {}
        for ranking in (lexical, [(score, chunk) for score, chunk in dense if score >= 0.55]):
            for rank, (_, chunk) in enumerate(ranking, start=1):
                scores[chunk.id] = scores.get(chunk.id, 0) + 1 / (60 + rank)
                by_id[chunk.id] = chunk
        return sorted(((score, by_id[identifier]) for identifier, score in scores.items()), key=lambda item: (-item[0], item[1].id))[:limit]
    return _bm25(question, chunks, limit)


def _bm25(question, chunks, limit):
    query = Counter(terms(question))
    if not query or not chunks:
        return []
    documents = [Counter(terms(chunk.text)) for chunk in chunks]
    frequency = Counter(term for document in documents for term in document)
    average_length = sum(sum(document.values()) for document in documents) / len(documents)
    ranked = []
    for chunk, document in zip(chunks, documents):
        length = sum(document.values())
        score = 0.0
        for term in query:
            count = document.get(term, 0)
            if not count:
                continue
            idf = math.log(1 + (len(documents) - frequency[term] + 0.5) / (frequency[term] + 0.5))
            score += idf * count * 2.2 / (count + 1.2 * (0.25 + 0.75 * length / max(average_length, 1)))
        if score > 0:
            ranked.append((score, chunk))
    ranked.sort(key=lambda item: (-item[0], item[1].document_id, item[1].ordinal))
    return ranked[:limit]


def answer(question, chunks, document_names, patient_id=None, mode=None, generate=False):
    matches = retrieve(question, chunks, patient_id=patient_id, mode=mode)
    if not matches:
        return {"answer": ABSTAIN, "citations": [], "retrieved": 0}
    selected = []
    citations = []
    query = set(terms(question))
    for _, chunk in matches:
        if not query.issubset(set(terms(chunk.text))):
            continue
        sentences = re.split(r"(?<=[.!?])\s+|\n", chunk.text)
        best = max(sentences, key=lambda sentence: len(query.intersection(terms(sentence))), default="")
        best = best.strip()
        if not best:
            continue
        if "medication" in question.lower() or "prescribed" in question.lower():
            best = chunk.text.strip()
        citation = {"document_id": chunk.document_id, "filename": document_names[chunk.document_id], "page": chunk.page, "chunk_id": chunk.id}
        if citation not in citations:
            citations.append(citation)
            selected.append(best[:450] + " [" + str(len(citations)) + "]")
        if len(selected) == 3:
            break
    if not selected:
        return {"answer": ABSTAIN, "citations": [], "retrieved": len(matches)}
    response = " ".join(selected)
    generated = generate_grounded_answer(question, [item.rsplit(" [", 1)[0] for item in selected]) if generate else None
    generation = "extractive"
    if generated and generated != "INSUFFICIENT_EVIDENCE":
        if llm_configured():
            cited_numbers = {int(number) for number in re.findall(r"\[(\d+)\]", generated)}
            if cited_numbers and cited_numbers <= set(range(1, len(citations) + 1)):
                response, generation = generated, "provider-llm"
        elif local_llm_configured():
            source = next((index for index, item in enumerate(selected, start=1) if len(generated) >= 5 and generated.lower() in item.lower()), None)
            if source is not None:
                response, generation = generated + f" [{source}]", "local-llm"
    return {"answer": response, "citations": citations, "retrieved": len(matches), "generation": generation}
