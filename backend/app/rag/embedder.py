"""
embedder.py — turns text into embedding vectors.

Purpose:
    Single entry point for embeddings. Everything downstream (vector_store,
    retriever, ingestion) only sees embed(texts) -> vectors, so the embedding
    model can be swapped without touching other files.

    MODEL DECISION + VECTOR DIMENSION (frozen to match the migration):
        model     = nomic-embed-text (served by Ollama, config.embedding_model)
        dimension = 768  → chunks.embedding is VECTOR(768) in models.py /
                    migration 001. EMBEDDING_DIM below MUST equal that column.

Public interface:
    1. EMBEDDING_DIM                 — vector length every embedding must have (768).
    2. EmbeddingError                — raised when Ollama fails or returns a bad shape.
    3. embed(texts) -> list[list[float]] — one vector per input text, input order.

Consumes:  list[str]
Produces:  list of float vectors (each length EMBEDDING_DIM)
Used by:   rag/vector_store.py callers, rag/retriever.py, services/ingestion_service.py
Depends on: config.py (embedding_model, ollama_host), ollama

Owner: HyperPacket
"""

from functools import lru_cache

import ollama

from app.config import get_settings

# Frozen: must equal the VECTOR(dim) of chunks.embedding (models.py / migration 001).
EMBEDDING_DIM: int = 768


class EmbeddingError(Exception):
    """Raised when the embedding backend errors or returns an unexpected shape."""


@lru_cache(maxsize=1)
def _get_client() -> ollama.Client:
    """Return a cached Ollama client pointed at the configured host.

    Returns:
        An ollama.Client bound to config.ollama_host.
    """
    return ollama.Client(host=get_settings().ollama_host)


def embed(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts.

    Args:
        texts: Texts to embed (chunk contents or a user query). May be empty.

    Returns:
        One embedding vector per input text, in the same order. Each vector has
        length EMBEDDING_DIM.

    Raises:
        EmbeddingError: If Ollama fails, or any returned vector has the wrong
            dimension (which would corrupt the pgvector column).
    """
    if not texts:
        return []

    model = get_settings().embedding_model
    try:
        response = _get_client().embed(model=model, input=texts)
    except ollama.ResponseError as exc:  # model missing / server error
        raise EmbeddingError(f"Ollama embed failed for model '{model}': {exc}") from exc

    vectors = [list(vector) for vector in response.embeddings]
    if len(vectors) != len(texts):
        raise EmbeddingError(
            f"Expected {len(texts)} vectors, got {len(vectors)} from '{model}'."
        )
    for index, vector in enumerate(vectors):
        if len(vector) != EMBEDDING_DIM:
            raise EmbeddingError(
                f"Vector {index} has dimension {len(vector)}, expected {EMBEDDING_DIM}. "
                f"Model '{model}' does not match chunks.embedding VECTOR({EMBEDDING_DIM})."
            )
    return vectors
