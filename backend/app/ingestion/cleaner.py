"""
cleaner.py — normalizes a ParsedTranscript before chunking.

Purpose:
    Second stage of ingestion: drops filler-only utterances, merges consecutive
    utterances from the same speaker, normalizes whitespace. Pure function —
    never mutates its input.

Public interface:
    1. clean(t) -> ParsedTranscript — cleaned copy of the transcript.
    2. FILLER_PATTERNS              — filler words dropped when they are the whole utterance.

Consumes:  ParsedTranscript (from parsers)
Produces:  ParsedTranscript (cleaned copy)
Used by:   services/ingestion_service.py
Depends on: parsers/base.py

Owner: ranoomalkaabneh-ui
"""

from backend.app.ingestion.parsers.base import ParsedTranscript

FILLER_PATTERNS: tuple[str, ...] = ("um", "uh", "yeah", "okay", "ok", "mm-hmm")


def clean(t: ParsedTranscript) -> ParsedTranscript:
    """Return a cleaned copy of the transcript.

    Args:
        t: Parsed transcript to clean.

    Returns:
        New ParsedTranscript with fillers dropped, same-speaker runs merged,
        and whitespace normalized.
    """
    raise NotImplementedError
