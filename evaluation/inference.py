"""Shared deterministic inference protocol for synthetic model comparisons."""
from app.ai import local_generator, ollama_generate

FLAN = "google/flan-t5-small"
QWEN = "qwen2.5:0.5b"
CONTEXT_TOKENS = 512
NEW_TOKENS = 48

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
