"""Patient-filtered local Chroma index; PostgreSQL remains the source of truth."""

import hashlib
import os
from functools import lru_cache

from .ai import embed
from .db import engine


@lru_cache(maxsize=1)
def collection():
    import chromadb

    directory = os.getenv("CHROMA_DIR", "./data/chroma")
    database = engine.url.database or "prototype"
    name = "chunks_" + hashlib.sha256(database.encode()).hexdigest()[:12]
    return chromadb.PersistentClient(path=directory).get_or_create_collection(
        name=name, metadata={"hnsw:space": "cosine"}
    )


def index_chunks(patient_id, chunks, *, index=None):
    if not chunks:
        return
    (index if index is not None else collection()).upsert(
        ids=[chunk.id for chunk in chunks],
        documents=[chunk.text for chunk in chunks],
        embeddings=embed([chunk.text for chunk in chunks]),
        metadatas=[{"patient_id": patient_id, "document_id": chunk.document_id, "page": chunk.page} for chunk in chunks],
    )


def dense_search(question, patient_id, chunks, limit=8, *, index=None):
    if not chunks:
        return []
    store = index if index is not None else collection()
    index_chunks(patient_id, chunks, index=store)
    response = store.query(
        query_embeddings=embed([question], query=True),
        n_results=min(limit, len(chunks)),
        where={"patient_id": patient_id},
        include=["distances"],
    )
    by_id = {chunk.id: chunk for chunk in chunks}
    return [
        (1.0 - distance, by_id[identifier])
        for identifier, distance in zip(response["ids"][0], response["distances"][0])
        if identifier in by_id
    ]
