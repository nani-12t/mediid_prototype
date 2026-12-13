"""Lazily loaded local embeddings and optional OpenAI-compatible inference."""

import os
from functools import lru_cache


EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
EMBEDDING_DIMENSIONS = 384


@lru_cache(maxsize=1)
def embedding_model():
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(EMBEDDING_MODEL)
    dimension = model.get_embedding_dimension() if hasattr(model, "get_embedding_dimension") else model.get_sentence_embedding_dimension()
    if dimension != EMBEDDING_DIMENSIONS:
        raise RuntimeError("Embedding model must produce 384-dimensional vectors")
    return model


def embed(texts, *, query=False):
    if not texts:
        return []
    values = ["Represent this sentence for searching relevant passages: " + text if query else text for text in texts]
    return embedding_model().encode(values, normalize_embeddings=True, show_progress_bar=False).tolist()


def llm_configured():
    return bool(os.getenv("LLM_API_KEY") and os.getenv("LLM_MODEL"))


def local_llm_configured():
    return bool(os.getenv("LOCAL_LLM_MODEL", "").strip())


@lru_cache(maxsize=1)
def local_generator(name=None):
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    name = name or os.environ["LOCAL_LLM_MODEL"]
    return AutoTokenizer.from_pretrained(name), AutoModelForSeq2SeqLM.from_pretrained(name)


def ollama_generate(model, prompt, *, num_ctx=512, max_new_tokens=96, output_format=None):
    """Call the explicitly configured local server, not the hosted provider."""
    from urllib.parse import urlsplit

    import httpx

    base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    url = urlsplit(base)
    loopback = url.hostname in {"127.0.0.1", "localhost", "::1"}
    extra_components = (url.username, url.password, url.path, url.query, url.fragment)
    if url.scheme != "http" or not loopback or any(part for part in extra_components):
        raise ValueError("OLLAMA_BASE_URL must be a loopback HTTP origin")
    response = httpx.post(
        base + "/api/chat",
        json={"model": model, "messages": [{"role": "user", "content": prompt}],
              "stream": False, "keep_alive": "2m",
              **({"format": output_format} if output_format else {}),
              "options": {"temperature": 0, "seed": 42, "repeat_penalty": 1.0,
                          "num_ctx": num_ctx, "num_predict": max_new_tokens}},
        timeout=float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "90")),
        trust_env=False,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("done") is not True:
        raise ValueError("Ollama did not complete the request")
    return payload


def generate_grounded_answer(question, evidence):
    """Return model text only when explicitly configured; never invent a provider."""
    if not llm_configured() and local_llm_configured():
        prompt = f"Answer using only the evidence. If it does not answer the question, say INSUFFICIENT_EVIDENCE. Evidence: {' '.join(evidence)} Question: {question} Answer:"
        backend = os.getenv("LOCAL_LLM_BACKEND", "transformers")
        input_limit = int(os.getenv("LOCAL_LLM_CONTEXT_TOKENS", "512"))
        output_limit = int(os.getenv("LOCAL_LLM_MAX_NEW_TOKENS", "96"))
        if backend == "ollama":
            from httpx import HTTPError

            prompt += " Copy only the shortest exact answer span, including any units. Do not add citations, explanations or recommendations."
            try:
                payload = ollama_generate(os.environ["LOCAL_LLM_MODEL"], prompt, num_ctx=input_limit,
                                          max_new_tokens=output_limit)
                if payload.get("done_reason") == "length":
                    return None
                return payload["message"]["content"].strip()
            except (HTTPError, ValueError, KeyError, TypeError, AttributeError):
                # The calling production RAG path retains its labeled extractive fallback.
                return None
        if backend != "transformers":
            raise ValueError("LOCAL_LLM_BACKEND must be transformers or ollama")
        try:
            tokenizer, model = local_generator()
        except OSError:
            return None
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=input_limit)
        output = model.generate(**inputs, max_new_tokens=output_limit, do_sample=False)
        return tokenizer.decode(output[0], skip_special_tokens=True).strip()
    if not llm_configured():
        return None
    from openai import OpenAI

    client = OpenAI(api_key=os.environ["LLM_API_KEY"], base_url=os.getenv("LLM_BASE_URL") or None, timeout=30.0)
    excerpts = "\n".join(f"[{index}] {item}" for index, item in enumerate(evidence, start=1))
    response = client.chat.completions.create(
        model=os.environ["LLM_MODEL"],
        temperature=0,
        messages=[
            {"role": "system", "content": "You summarize synthetic medical records for clinician review. Use only the provided evidence. Cite each factual claim with [number]. If the evidence does not answer the question, reply exactly INSUFFICIENT_EVIDENCE. Do not make diagnoses or recommendations."},
            {"role": "user", "content": f"Question: {question}\nEvidence:\n{excerpts}"},
        ],
    )
    return (response.choices[0].message.content or "").strip()
