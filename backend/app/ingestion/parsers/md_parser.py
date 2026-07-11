"""
md_parser.py — parses .md transcript files into ParsedTranscript.

Purpose:
    Implements the Parser protocol from base.py for the .md format.
    See personal task issue for exact format rules.

Public interface:
    1. MdParser — can_parse(filename) -> bool, parse(raw) -> ParsedTranscript.

Consumes:  raw .md file content (str)
Produces:  ParsedTranscript
Used by:   base.get_parser, services/ingestion_service.py
Depends on: base.py

Owner: ranoomalkaabneh-ui
"""

from app.ingestion.parsers.base import ParsedTranscript, ParseError
from app.ingestion.parsers.txt_parser import TxtParser


SOURCE_FORMAT = "md"
DEFAULT_TITLE = "Untitled Transcript"


class MdParser:
    """Parser for .md transcript files."""

    def can_parse(self, filename: str) -> bool:
        """Return True for filenames ending in .md.

        Args:
            filename: Uploaded file name.

        Returns:
            Whether this parser handles the file.
        """
        return filename.lower().endswith(".md")

    def parse(self, raw: str) -> ParsedTranscript:
        """Parse .md content into a ParsedTranscript.

        Args:
            raw: Full text content of the file.

        Returns:
            The parsed transcript.

        Raises:
            ParseError: If the content is malformed.
        """
        if not raw or not raw.strip():
            raise ParseError("MD transcript is empty.")
       
       
        title = self._extract_title(raw)
        cleaned_txt = self._remove_markdown(raw)

        transcript = TxtParser().parse(cleaned_txt)

        return ParsedTranscript(
            title=title,
            speakers=transcript.speakers,
            utterances=transcript.utterances,
            source_format=SOURCE_FORMAT,
        )
    
    def _remove_markdown(self, raw: str) -> str:
        """Remove markdown syntax from the raw content.

        Args:
            raw: Full text content of the file.
        Returns:
            Cleaned text without markdown syntax.
        """
        import re

        # Remove markdown headers, bold, italics, links, and images
        cleaned = re.sub(r'!\[.*?\]\(.*?\)', '', raw)  # Remove images
        cleaned = re.sub(r'\[.*?\]\(.*?\)', '', cleaned)  # Remove links
        cleaned = re.sub(r'[#*~`>]', '', cleaned)  # Remove headers, bold, italics, strikethrough, blockquotes
        cleaned = re.sub(r'\n{2,}', '\n', cleaned)  # Replace multiple newlines with a single newline

        return cleaned.strip()
    
    def _extract_title(self, raw: str) -> str:
        """Extract the title from the raw content.

        Args:
            raw: Full text content of the file.
        Returns:
            The extracted title or DEFAULT_TITLE if not found.
        """
        import re

        # Look for the first markdown header as the title
        match = re.search(r'^\s*#\s*(.+)', raw, re.MULTILINE)
        if match:
            return match.group(1).strip()
        return DEFAULT_TITLE
    
       
       
       
       
       