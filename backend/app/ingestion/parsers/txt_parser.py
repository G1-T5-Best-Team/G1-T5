"""
txt_parser.py — parses .txt transcript files into ParsedTranscript.

Purpose:
    Implements the Parser protocol from base.py for the .txt format.
    It reads speaker-prefixed lines like "Sara: hello", attaches lines without
    a speaker prefix to the previous utterance, and uses "Speaker 1" when the
    transcript has no explicit speaker names.

Public interface:
    1. TxtParser — can_parse(filename) -> bool, parse(raw) -> ParsedTranscript.

Consumes:  raw .txt file content (str)
Produces:  ParsedTranscript
Used by:   base.get_parser, services/ingestion_service.py
Depends on: base.py

Owner: ranoomalkaabneh-ui
"""

from app.ingestion.parsers.base import ParsedTranscript, ParseError, Utterance


DEFAULT_TITLE = "Untitled Transcript"
DEFAULT_SPEAKER = "Speaker 1"
SOURCE_FORMAT = "txt"


class TxtParser:
    """Parser for .txt transcript files."""

    def can_parse(self, filename: str) -> bool:
        """Return True for filenames ending in .txt.

        Args:
            filename: Uploaded file name.

        Returns:
            Whether this parser handles the file.

        Raises:
            None.
        """
        return filename.lower().endswith(".txt")

    def parse(self, raw: str) -> ParsedTranscript:
        """Parse .txt content into a ParsedTranscript.

        Args:
            raw: Full text content of the file.

        Returns:
            The parsed transcript.

        Raises:
            ParseError: If the content is empty or malformed.
        """
        if not raw or not raw.strip():
            raise ParseError("TXT transcript is empty.")

        utterances: list[Utterance] = []
        speakers: list[str] = []

        for line in raw.splitlines():
            clean_line = " ".join(line.split())

            if not clean_line:
                continue

            if ":" in clean_line:
                speaker, text = clean_line.split(":", 1)
                speaker = speaker.strip()
                text = text.strip()

                utterance = Utterance(
                    order=len(utterances),
                    speaker=speaker,
                    text=text,
                    time_hint=None,
                )
                utterances.append(utterance)

                if speaker not in speakers:
                    speakers.append(speaker)

            elif utterances:
                previous = utterances[-1]
                updated = Utterance(
                    order=previous.order,
                    speaker=previous.speaker,
                    text=f"{previous.text} {clean_line}",
                    time_hint=previous.time_hint,
                )
                utterances[-1] = updated

            else:
                utterance = Utterance(
                    order=0,
                    speaker=DEFAULT_SPEAKER,
                    text=clean_line,
                    time_hint=None,
                )
                utterances.append(utterance)
                speakers.append(DEFAULT_SPEAKER)

        if not utterances:
            raise ParseError("TXT transcript has no utterances.")

        return ParsedTranscript(
            title=DEFAULT_TITLE,
            speakers=speakers,
            utterances=utterances,
            source_format=SOURCE_FORMAT,
        )