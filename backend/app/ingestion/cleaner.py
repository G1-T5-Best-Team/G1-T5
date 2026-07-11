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

from app.ingestion.parsers.base import ParsedTranscript, Utterance

FILLER_PATTERNS: tuple[str, ...] = ("um", "uh", "yeah", "okay", "ok", "mm-hmm")


def clean(t: ParsedTranscript) -> ParsedTranscript:
    """Return a cleaned copy of the transcript.

    Args:
        t: Parsed transcript to clean.

    Returns:
        New ParsedTranscript with fillers dropped, same-speaker runs merged,
        and whitespace normalized.
    """
    cleaned_utterances: list[Utterance] = []


    for utterance in t.utterances:
        # Drop filler-only utterances
        text = " " .join(utterance.text.split())
        
        if not text or text.lower() in FILLER_PATTERNS:
            continue

        # Merge consecutive utterances from the same speaker
        if (
            cleaned_utterances
            and cleaned_utterances[-1].speaker == utterance.speaker
        ):
            previous = cleaned_utterances[-1]
               
            cleaned_utterances[-1] = Utterance( 
                order=previous.order,
                speaker=previous.speaker,
                text=f"{previous.text} {text}",
                time_hint=previous.time_hint,
   
            )
            
        else:
            cleaned_utterances.append(
                Utterance(
                    order=utterance.order,
                    speaker=utterance.speaker,
                    text=text,
                    time_hint=utterance.time_hint,
                )
            )
            

    return ParsedTranscript(
        title=t.title,
        speakers=t.speakers,
        utterances=cleaned_utterances,
        source_format=t.source_format,
    )
