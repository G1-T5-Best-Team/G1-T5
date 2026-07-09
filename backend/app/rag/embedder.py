"""
embedder.py — turns text into embedding vectors.

Purpose:
    Single entry point for embeddings. Everything downstream (vector_store,
    retriever, ingestion) only sees embed(texts) -> vectors, so the embedding
    model can be swapped without touching other files.
    MODEL DECISION + VECTOR DIMENSION: to be recorded here by HyperPacket
    (chunks.embedding VECTOR(dim) migration must match).

Public interface:
    1. embed(texts) -> list[list[float]] — one vector per input text.

Consumes:  list[str]
Produces:  list of float vectors (fixed dimension)
Used by:   rag/vector_store.py callers, rag/retriever.py, services/ingestion_service.py
Depends on: config.py (EMBEDDING_MODEL), ollama or sentence-transformers

Owner: HyperPacket
"""


def embed(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts.

    Args:
        texts: Texts to embed (chunk contents or a user query).

    Returns:
        One embedding vector per input text, in the same order.
    """
    raise NotImplementedError
