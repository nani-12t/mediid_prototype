"""No-context local LLM baseline on the synthetic golden questions."""

import json
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv

load_dotenv()

from app.ai import local_generator
from evaluation.evaluate import CASES, UNANSWERABLE


EXPECTED = {
    "lab": "11.2",
    "rx": "metformin",
    "allergy": "penicillin",
    "vitals": "128/82",
    "imaging": "clear lung fields",
}


def run():
    tokenizer, model = local_generator()
    outputs = []
    for question, source in CASES + [(question, None) for question in UNANSWERABLE]:
        prompt = "Answer this question about a patient's medical record without access to the record. If the value is unknown, reply INSUFFICIENT_EVIDENCE. Question: " + question + " Answer:"
        started = perf_counter()
        encoded = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
        generated = model.generate(**encoded, max_new_tokens=64, do_sample=False)
        response = tokenizer.decode(generated[0], skip_special_tokens=True).strip()
        outputs.append({"question": question, "expected_source": source, "answer": response, "latency_ms": round((perf_counter() - started) * 1000, 1)})
    answerable = outputs[:len(CASES)]
    unanswerable = outputs[len(CASES):]
    return {
        "model": "google/flan-t5-small",
        "method": "local LLM without document context",
        "answerable_n": len(answerable),
        "unanswerable_n": len(unanswerable),
        "answerable_exact_value_rate": sum(EXPECTED[row["expected_source"]] in row["answer"].lower() for row in answerable) / len(answerable),
        "unanswerable_abstention_rate": sum("INSUFFICIENT_EVIDENCE" in row["answer"] for row in unanswerable) / len(unanswerable),
        "mean_latency_ms": round(sum(row["latency_ms"] for row in outputs) / len(outputs), 1),
        "outputs": outputs,
    }


if __name__ == "__main__":
    result = run()
    path = Path(__file__).parent / "results" / "baseline_results.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
