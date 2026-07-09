"""
xml_parser.py — parses .xml transcript files into ParsedTranscript.

Purpose:
    Implements the Parser protocol from base.py for the .xml format.
    See personal task issue for exact format rules.

Public interface:
    1. XmlParser — can_parse(filename) -> bool, parse(raw) -> ParsedTranscript.

Consumes:  raw .xml file content (str)
Produces:  ParsedTranscript
Used by:   base.get_parser, services/ingestion_service.py
Depends on: base.py

Owner: ranoomalkaabneh-ui
"""

from backend.app.ingestion.parsers.base import ParsedTranscript


class XmlParser:
    """Parser for .xml transcript files."""

    def can_parse(self, filename: str) -> bool:
        """Return True for filenames ending in .xml.

        Args:
            filename: Uploaded file name.

        Returns:
            Whether this parser handles the file.
        """
        raise NotImplementedError

    def parse(self, raw: str) -> ParsedTranscript:
        """Parse .xml content into a ParsedTranscript.

        Args:
            raw: Full text content of the file.

        Returns:
            The parsed transcript.

        Raises:
            ParseError: If the content is malformed.
        """
        raise NotImplementedError
