
"""Compare raw generation on the exact saved rankings from commit a4b8cfd."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

from app.ai import local_generator, ollama_generate
from evaluation.benchmark import MODES, PATIENT, aggregate, load_chunks, save, score
from evaluation.datasets.gold import CASES

DATA = Path(__file__).parent / "results"
FLAN = "google/flan-t5-small"
QWEN = "qwen2.5:0.5b"
CONTEXT_TOKENS = 512
NEW_TOKENS = 48
# Development-only checks, not drawn from the evaluation corpus or scored.
DEV = (
    ("What concentration was recorded?", ["Synthetic record: chloride 101 mmol/L."]),
    ("Give day one and day two pulse values in order.", ["Day one pulse 65 bpm.", "Day two pulse 71 bpm."]),
    ("What is the blood pressure?", ["Synthetic record: chloride 101 mmol/L."]),
)


def baseline_prompt(question, evidence):
    context = " ".join(evidence) or "(none)"
    return (
        "Answer using only the evidence. Return just the value or short phrase. "
        "For comparisons, give both values in question order, separated by a semicolon. "
        "If unavailable, say INSUFFICIENT_EVIDENCE. "
        f"Question: {question} Evidence: {context} Answer:"
    )


def comparison_prompt(question, evidence):
    passages = "\n".join(f"[{i}] {text}" for i, text in enumerate(evidence, 1)) or "(no documents)"
    return (
        "Answer the question using only the records below. Do not infer or advise. "
        "If the records do not contain the answer, output only INSUFFICIENT_EVIDENCE. "
        "Otherwise copy the exact value with its unit, or the shortest relevant phrase. "
        "For a comparison, provide both values in question order, separated by a semicolon. "
        "After each value or phrase, cite its record as [number]. Do not write an explanation.\n"
        f"Records:\n{passages}\nQuestion: {question}\nAnswer:"
    )


def frozen_cases():
    content = (DATA / "expanded_results.json").read_bytes()
    legacy = json.loads(content)["configurations"]
    atlas = load_chunks()[PATIENT]
    chunks = {chunk.document_id: chunk for chunk in atlas}
    if len(chunks) != len(atlas):
        raise RuntimeError("Replay requires the original one-chunk-per-source corpus")
    grouped = {}
    for mode in MODES:
        grouped[mode] = []
        for case, saved in zip(CASES, legacy[mode]["cases"], strict=True):
            if (case.question, case.expected, list(case.sources)) != (
                saved["question"], saved["expected_answer"], saved["expected_sources"]
            ):
                raise RuntimeError("Gold cases drifted from the preserved benchmark")
            ranking = [chunks[source] for source in saved["ranked_sources"]]
            grouped[mode].append((case, saved, ranking))
    return grouped, atlas, hashlib.sha256(content).hexdigest()


def flan_raw(name, prompt, max_new_tokens=NEW_TOKENS):
    import torch

    tokenizer, model = local_generator(name)
    encoded = tokenizer(prompt, return_tensors="pt")
    count = encoded["input_ids"].shape[-1]
    if count > CONTEXT_TOKENS:
        raise ValueError(f"FLAN context limit exceeded: {count}")
    with torch.inference_mode():
        generated = model.generate(**encoded, max_new_tokens=max_new_tokens, do_sample=False)
    tokens = generated[0][1:]
    return tokenizer.decode(tokens, skip_special_tokens=True).strip(), count, len(tokens), len(tokens) >= max_new_tokens


def qwen_raw(name, prompt):
    payload = ollama_generate(name, prompt, num_ctx=CONTEXT_TOKENS, max_new_tokens=NEW_TOKENS)
    return (payload["message"]["content"].strip(), payload.get("prompt_eval_count"),
            payload.get("eval_count"), payload.get("done_reason") == "length")


def failure_split(rows, mode):
    answerable = [row for row in rows if row["expected_sources"]]
    complete = [row for row in answerable if row["recall_at_5"] == 1] if mode != "no_context" else []
    missing = [row for row in answerable if row["recall_at_5"] != 1] if mode != "no_context" else []
    return {
        "complete_evidence": len(complete),
        "wrong_with_complete_evidence": sum(not row["factual"] for row in complete),
        "incomplete_retrieval": len(missing),
        "wrong_with_incomplete_retrieval": sum(not row["factual"] for row in missing),
    }


def diagnose():
    grouped, _, fingerprint = frozen_cases()
    tokenizer, _ = local_generator(FLAN)
    stats = {}
    for mode, values in grouped.items():
        counts = [len(tokenizer(baseline_prompt(case.question, [c.text for c in ranking]))["input_ids"])
                  for case, _, ranking in values]
        stats[mode] = {
            "min_input_tokens": min(counts), "max_input_tokens": max(counts),
            "input_over_512": sum(count > 512 for count in counts),
            "comparison_correct": sum(saved["factual"] for case, saved, _ in values if case.category == "comparison"),
            "explicit_citations": sum(saved["citation_origin"] == "model" for _, saved, _ in values),
            **failure_split([saved for _, saved, _ in values], mode),
        }
    # Retrospective attribution probe, never used to optimize the comparison prompt.
    probes = []
    for index in (6, 8, 10, 14, 15):
        case, saved, ranking = grouped["hybrid"][index]
        gold_only = [chunk for chunk in ranking if chunk.document_id in case.sources]
        response, *_ = flan_raw(FLAN, baseline_prompt(case.question, [c.text for c in gold_only]), 96)
        probes.append({"question": case.question, "expected": case.expected,
                       "original_output": saved["response"], "gold_only_output": response})
    return {"baseline_sha256": fingerprint, "by_mode": stats, "gold_only_probes": probes}


def compare(backend, name):
    if backend == "transformers":
        import torch

        torch.set_num_threads(2)
    grouped, corpus, fingerprint = frozen_cases()
    infer = flan_raw if backend == "transformers" else qwen_raw
    development = [
        {"question": question, "answer": infer(name, comparison_prompt(question, evidence))[0]}
        for question, evidence in DEV
    ]
    modes = {}
    for mode, values in grouped.items():
        rows = []
        for case, _, ranking in values:
            prompt = comparison_prompt(case.question, [chunk.text for chunk in ranking])
            started = perf_counter()
            response, input_tokens, output_tokens, length_capped = infer(name, prompt)
            elapsed = (perf_counter() - started) * 1000
            rows.append({"question": case.question, "category": case.category,
                         "latency_ms": round(elapsed, 2), "reported_input_tokens": input_tokens,
                         "output_tokens": output_tokens, "length_capped": length_capped,
                         **score(case, response, ranking, corpus)})
        modes[mode] = {**aggregate(rows, mode), "failure_split": failure_split(rows, mode), "cases": rows}
        print(f"{backend} {mode}: {len(rows)} actual generations", flush=True)
    return {
        "baseline_sha256": fingerprint, "model": name, "backend": backend,
        "context_tokens": CONTEXT_TOKENS, "max_new_tokens": NEW_TOKENS, "greedy": True,
        "prompt_protocol": "numbered-evidence-v1", "latency_scope": "warm generation only, frozen retrieval replay",
        "development_smoke": development, "configurations": modes,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", choices=("diagnose", "transformers", "ollama"))
    parser.add_argument("--model")
    args = parser.parse_args()
    if args.backend == "diagnose":
        import torch

        torch.set_num_threads(2)
        print(save(diagnose(), "generation_diagnostics.json"))
    else:
        default = FLAN if args.backend == "transformers" else QWEN
        print(save(compare(args.backend, args.model or default), f"generation_{args.backend}_results.json"))
