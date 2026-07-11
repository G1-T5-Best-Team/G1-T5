"""
base.py — shared parsing contracts: dataclasses, errors, Parser protocol, dispatch.

Purpose:
    Defines the data shapes every transcript parser produces and the protocol
    all four format parsers (txt/md/xml/json) implement. `get_parser` picks the
    right parser for an uploaded filename. First stage of the ingestion
    pipeline: file -> ParsedTranscript -> (cleaner) -> (chunker).

Public interface:
    1. Utterance             — one spoken turn (order, speaker, text, time_hint).
    2. ParsedTranscript      — a whole parsed meeting (title, speakers, utterances, source_format).
    3. Chunk                 — a chunker output unit; what gets embedded and stored.
    4. ParseError            — raised on malformed input; API layer maps it to HTTP 400.
    5. Parser (Protocol)     — can_parse(filename) -> bool, parse(raw) -> ParsedTranscript.
    6. get_parser(filename)  — returns the parser instance for a filename extension.

Consumes:  raw transcript text (str) + filenames
Produces:  ParsedTranscript / Chunk dataclasses
Used by:   txt/md/xml/json parsers, cleaner.py, chunker.py, services/ingestion_service.py
Depends on: stdlib only

Owner: ranoomalkaabneh-ui (contract frozen — changes need a HyperPacket-approved PR)
"""

from dataclasses import dataclass
from typing import Protocol



@dataclass(frozen=True)
class Utterance:
    """One spoken turn in a meeting.

    Attributes:
        order: 0-based position of the turn in the transcript.
        speaker: Speaker name as given by the file ("Sara" or "Speaker 1"). Never invented.
        text: What was said.
        time_hint: Optional timestamp string from the source file, if present.
    """

    order: int
    speaker: str
    text: str
    time_hint: str | None = None


@dataclass(frozen=True)
class ParsedTranscript:
    """A fully parsed meeting transcript.

    Attributes:
        title: Meeting title (from the file, or derived from the filename).
        speakers: Distinct speaker names, in order of first appearance.
        utterances: All turns, ordered.
        source_format: One of "txt" | "md" | "xml" | "json".
    """

    title: str
    speakers: list[str]
    utterances: list[Utterance]
    source_format: str


@dataclass(frozen=True)
class Chunk:
    """A chunker output unit — what HyperPacket embeds and stores.

    Attributes:
        chunk_index: 0-based position of the chunk within the meeting.
        speaker: Dominant/first speaker of the chunk.
        content: Chunk text with speaker labels inline ("Sara: ...\\nOmar: ...").
        start_hint: time_hint of the chunk's first utterance, if any.
    """

    chunk_index: int
    speaker: str
    content: str
    start_hint: str | None = None


class ParseError(Exception):
    """Raised when an input file cannot be parsed. Message must be human-readable."""


class Parser(Protocol):
    """Protocol every format parser implements."""

    def can_parse(self, filename: str) -> bool:
        """Return True if this parser handles the given filename."""
        ...

    def parse(self, raw: str) -> ParsedTranscript:
        """Parse raw file content into a ParsedTranscript.

        Args:
            raw: Full text content of the uploaded file.

        Returns:
            The parsed transcript.

        Raises:
            ParseError: If the content is malformed for this format.
        """
        ...


def get_parser(filename: str) -> Parser:
    """Return the parser matching the filename's extension.

    Args:
        filename: Uploaded file name (e.g. "kickoff.md").

    Returns:
        A parser instance whose can_parse(filename) is True.

    Raises:
        ParseError: If no parser supports the extension.
    """
    from .json_parser import JsonParser
    from .md_parser import MdParser
    from .txt_parser import TxtParser
    from .xml_parser import XmlParser


    for parser_cls in (TxtParser, MdParser, XmlParser, JsonParser):
        parser = parser_cls()
        if parser.can_parse(filename):
            return parser

    raise ParseError(f"No parser supports the file extension of {filename!r}.")
