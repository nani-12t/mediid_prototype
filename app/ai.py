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
    return bool(os.getenv("LOCAL_LLM_MODEL"))


@lru_cache(maxsize=1)
def local_generator():
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    name = os.environ["LOCAL_LLM_MODEL"]
    return AutoTokenizer.from_pretrained(name), AutoModelForSeq2SeqLM.from_pretrained(name)


def generate_grounded_answer(question, evidence):
    """Return model text only when explicitly configured; never invent a provider."""
    if not llm_configured() and local_llm_configured():
        tokenizer, model = local_generator()
        prompt = f"Answer using only the evidence. If it does not answer the question, say INSUFFICIENT_EVIDENCE. Evidence: {' '.join(evidence)} Question: {question} Answer:"
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
        output = model.generate(**inputs, max_new_tokens=96, do_sample=False)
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
