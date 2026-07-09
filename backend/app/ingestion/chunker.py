"""
chunker.py — utterance-aware chunking of a cleaned transcript.

Purpose:
    Third stage of ingestion: groups consecutive utterances into ~MAX_CHUNK_TOKENS
    chunks with a 1-utterance overlap, never splitting mid-utterance. Speaker
    labels stay inline in chunk content so retrieval can answer "who said X".

Public interface:
    1. chunk(t) -> list[Chunk]   — chunks ready for embedding.
    2. MAX_CHUNK_TOKENS          — target chunk size (tune with eval results).
    3. OVERLAP_UTTERANCES        — utterances repeated between adjacent chunks.

Consumes:  ParsedTranscript (cleaned)
Produces:  list[Chunk]
Used by:   services/ingestion_service.py
Depends on: parsers/base.py

Owner: ranoomalkaabneh-ui
"""

from backend.app.ingestion.parsers.base import Chunk, ParsedTranscript

MAX_CHUNK_TOKENS: int = 400
OVERLAP_UTTERANCES: int = 1


def chunk(t: ParsedTranscript) -> list[Chunk]:
    """Split a cleaned transcript into embed-ready chunks.

    Args:
        t: Cleaned transcript.

    Returns:
        Ordered list of Chunks (chunk_index ascending).
    """
    raise NotImplementedError
