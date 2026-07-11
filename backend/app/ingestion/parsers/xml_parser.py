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

from app.ingestion.parsers.base import ParseError, ParsedTranscript, Utterance
import xml.etree.ElementTree as ElementTree

SOURCE_FORMAT = "xml"
DEFAULT_TITLE = "Untitled Transcript"

class XmlParser:
    """Parser for .xml transcript files."""

    def can_parse(self, filename: str) -> bool:
        """Return True for filenames ending in .xml.

        Args:
            filename: Uploaded file name.

        Returns:
            Whether this parser handles the file.
        """
        return filename.lower().endswith(".xml")

    def parse(self, raw: str) -> ParsedTranscript:
        """Parse .xml content into a ParsedTranscript.

        Args:
            raw: Full text content of the file.

        Returns:
            The parsed transcript.

        Raises:
            ParseError: If the content is malformed.
        """
        if not raw or not raw.strip():
            raise ParseError("XML transcript is empty.")
        try:
            root = ElementTree.fromstring(raw)
        except ElementTree.ParseError as e:
            raise ParseError(f"XML transcript is malformed: {e.msg}") from e
        utterances_elements = root.findall(".//utterance")

        if not utterances_elements:
            raise ParseError("XML transcript has no utterances.")
        
        utterances: list[Utterance] = []
        speakers: list[str] = []

        for index, element in enumerate(utterances_elements):
            speaker = element.get("speaker")
            content = element.text or ""
            start_hint = element.get("start_hint")

            if not speaker or not content:
                raise ParseError(f"Utterance at index {index} is missing 'speaker' or 'content' field.")

            utterances.append(Utterance(order=index, speaker=speaker, text=content, time_hint=start_hint))
            if speaker not in speakers:
                speakers.append(speaker)

            if not speaker or not content:
                speakers.append(speaker)

        title = root.attrib.get("title", DEFAULT_TITLE)

        return ParsedTranscript(
            title=title,
            speakers=speakers,
            utterances=utterances,
            source_format=SOURCE_FORMAT,
        )
    