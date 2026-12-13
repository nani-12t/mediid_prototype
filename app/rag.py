import math
import re
from collections import Counter


STOP = {"a", "an", "and", "are", "as", "at", "be", "by", "did", "do", "for", "from", "has", "have", "in", "is", "it", "of", "on", "or", "the", "to", "was", "were", "what", "when", "which", "with"}
ABSTAIN = "I could not find supported evidence in this patient's uploaded documents."


def terms(value):
    return [term for term in re.findall(r"[a-z0-9]+", value.lower()) if len(term) > 1 and term not in STOP]


def retrieve(question, chunks, limit=4):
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


def answer(question, chunks, document_names):
    matches = retrieve(question, chunks)
    if not matches:
        return {"answer": ABSTAIN, "citations": [], "retrieved": 0}
    selected = []
    citations = []
    query = set(terms(question))
    for _, chunk in matches:
        sentences = re.split(r"(?<=[.!?])\s+|\n", chunk.text)
        best = max(sentences, key=lambda sentence: len(query.intersection(terms(sentence))), default="")
        best = best.strip()
        if not best or not query.intersection(terms(best)):
            continue
        citation = {"document_id": chunk.document_id, "filename": document_names[chunk.document_id], "page": chunk.page, "chunk_id": chunk.id}
        if citation not in citations:
            citations.append(citation)
            selected.append(best[:450] + " [" + str(len(citations)) + "]")
        if len(selected) == 3:
            break
    if not selected:
        return {"answer": ABSTAIN, "citations": [], "retrieved": len(matches)}
    return {"answer": " ".join(selected), "citations": citations, "retrieved": len(matches)}
