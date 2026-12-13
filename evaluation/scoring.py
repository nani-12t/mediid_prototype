"""Shared scoring for historical and live synthetic experiments."""
import re

ABSTAIN = "insufficient evidence"

def normalized(text):
    return " ".join(re.sub(r"[^\w.%/]+", " ", text.casefold()).split())


def contains(text, phrase):
    return bool(re.search(r"(?<![\w.])" + re.escape(normalized(phrase)) + r"(?![\w/]|\.\d)", normalized(text)))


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
