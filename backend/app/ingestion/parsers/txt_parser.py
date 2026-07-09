"""
txt_parser.py — parses .txt transcript files into ParsedTranscript.

Purpose:
    Implements the Parser protocol from base.py for the .txt format.
    See personal task issue for exact format rules.

Public interface:
    1. TxtParser — can_parse(filename) -> bool, parse(raw) -> ParsedTranscript.

Consumes:  raw .txt file content (str)
Produces:  ParsedTranscript
Used by:   base.get_parser, services/ingestion_service.py
Depends on: base.py

Owner: ranoomalkaabneh-ui
"""

from backend.app.ingestion.parsers.base import ParsedTranscript


class TxtParser:
    """Parser for .txt transcript files."""

    def can_parse(self, filename: str) -> bool:
        """Return True for filenames ending in .txt.

        Args:
            filename: Uploaded file name.

        Returns:
            Whether this parser handles the file.
        """
        raise NotImplementedError

    def parse(self, raw: str) -> ParsedTranscript:
        """Parse .txt content into a ParsedTranscript.

        Args:
            raw: Full text content of the file.

        Returns:
            The parsed transcript.

        Raises:
            ParseError: If the content is malformed.
        """
        raise NotImplementedError
