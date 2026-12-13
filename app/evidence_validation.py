"""Conservative, literal evidence checks; these are not clinical entailment."""
import json
import re
from unicodedata import normalize

MEASURE = re.compile(
    r"(?<![\w.])-?\d+(?:\.\d+)?(?:/\d+)?\s*(?:mg/dl|g/dl|ng/ml|mmol/l|[\u00b5\u03bc]mol/l|mcg|ug|mg|mmhg|bpm|iu|ml|kg|\u00b0c|%)"
    r"(?![\w/])", re.IGNORECASE,
)
QUANTITY = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?:/\d+)?(?![\w.])")
ADVICE = re.compile(
    r"\b(?:diagnose me|what (?:condition|disease) do i have|what should i (?:take|do)|"
    r"should i (?:take|stop|start|increase|decrease)|what dose should i|prescribe me|recommend (?:a |me )?(?:treatment|medication))\b",
    re.IGNORECASE,
)


def canonical(value):
    return " ".join(normalize("NFKC", value).casefold().split()).strip()


def measurements(text):
    return {re.sub(r"\s+", "", match.group()) for match in MEASURE.finditer(canonical(text))}


def conflicting_measurements(passages):
    sets = [values for text in passages if (values := measurements(text))]
    return len(sets) > 1 and not set.intersection(*sets)


def validated_span(output, passages):
    """Resolve a model's optional cited quote to exactly one authorized passage."""
    output = output.strip()
    citation = None
    if output.startswith("{"):
        try:
            record = json.loads(output)
            output, citation = record["answer"], record["citation"]
            if not isinstance(output, str) or type(citation) is not int:
                return None
        except (TypeError, KeyError, ValueError):
            return None
    else:
        match = re.fullmatch(r"(.+?)\s*\[(\d+)\]", output, re.DOTALL)
        if match:
            output, citation = match[1], int(match[2])
    candidate = canonical(output).strip(" .")
    if len(candidate) < 2 or (citation is not None and not 1 <= citation <= len(passages)):
        return None
    choices = []
    for index, text in enumerate(passages, 1):
        if citation is not None and index != citation:
            continue
        normalized = canonical(text)
        pattern = r"(?<![\w.])" + re.escape(candidate) + r"(?![\w/]|\.\d)"
        if not re.search(pattern, normalized):
            continue
        required_units = measurements(text)
        if QUANTITY.search(candidate) and required_units and not measurements(candidate):
            continue
        choices.append(index)
    if len(choices) != 1:
        return None
    return output.strip(), choices[0]
