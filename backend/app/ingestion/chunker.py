"""
chunker.py — utterance-aware chunking of a cleaned transcript.

Purpose:
    Third stage of ingestion: groups consecutive utterances into ~MAX_CHUNK_TOKENS
    chunks with a 1-utterance overlap, never splitting mid-utterance. Speaker
    labels stay inline in chunk content so retrieval can answer "who said X".

Public interface:
    1. chunk(t) -> list[Chunk]   — chunks ready for embedding.
    2. MAX_CHUNK_TOKENS          — target chunk size.
    3. OVERLAP_UTTERANCES        — utterances repeated between adjacent chunks.

Consumes:  ParsedTranscript (cleaned)
Produces:  list[Chunk]
Used by:   services/ingestion_service.py
Depends on: parsers/base.py

Owner: ranoomalkaabneh-ui
"""

from app.ingestion.parsers.base import Chunk, ParsedTranscript, Utterance


MAX_CHUNK_TOKENS: int = 400
OVERLAP_UTTERANCES: int = 1


def _format_utterance(utterance: Utterance) -> str:
    """Format utterance with speaker label.

    Args:
        utterance: Transcript utterance.

    Returns:
        Speaker-labelled text.
    """
    return f"{utterance.speaker}: {utterance.text}"


def _create_chunk(
    utterances: list[Utterance],
    chunk_index: int,
) -> Chunk:
    """Create a Chunk from utterances.

    Args:
        utterances: Utterances included in chunk.
        chunk_index: Chunk position.

    Returns:
        Chunk object.
    """
    return Chunk(
        chunk_index=chunk_index,
        speaker=utterances[0].speaker,
        content="\n".join(
            _format_utterance(item)
            for item in utterances
        ),
        start_hint=utterances[0].time_hint,
    )


def chunk(t: ParsedTranscript) -> list[Chunk]:
    """Split a cleaned transcript into embed-ready chunks.

    Args:
        t: Cleaned transcript.

    Returns:
        Ordered list of Chunks.
    """
    chunks: list[Chunk] = []

    current_utterances: list[Utterance] = []
    current_tokens = 0
    chunk_index = 0

    for utterance in t.utterances:
        formatted = _format_utterance(utterance)
        tokens = len(formatted.split())

        if (
            current_utterances
            and current_tokens + tokens > MAX_CHUNK_TOKENS
        ):
            chunks.append(
                _create_chunk(
                    current_utterances,
                    chunk_index,
                )
            )

            chunk_index += 1

            current_utterances = current_utterances[
                -OVERLAP_UTTERANCES:
            ]

            current_tokens = sum(
                len(_format_utterance(item).split())
                for item in current_utterances
            )

        current_utterances.append(utterance)
        current_tokens += tokens

    if current_utterances:
        chunks.append(
            _create_chunk(
                current_utterances,
                chunk_index,
            )
        )

    return chunks