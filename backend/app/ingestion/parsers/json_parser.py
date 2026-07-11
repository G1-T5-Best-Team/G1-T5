"""
json_parser.py — parses .json transcript files into ParsedTranscript.

Purpose:
    Implements the Parser protocol from base.py for the .json format.
    See personal task issue for exact format rules.

Public interface:
    1. JsonParser — can_parse(filename) -> bool, parse(raw) -> ParsedTranscript.

Consumes:  raw .json file content (str)
Produces:  ParsedTranscript
Used by:   base.get_parser, services/ingestion_service.py
Depends on: base.py

Owner: ranoomalkaabneh-ui
"""


import json

from app.ingestion.parsers.base import ParseError, ParsedTranscript, Utterance

SOURCE_FORMAT = "json"
DEFAULT_TITLE = "Untitled Transcript"

class JsonParser:
    """Parser for .json transcript files."""

    def can_parse(self, filename: str) -> bool:
        """Return True for filenames ending in .json.

        Args:
            filename: Uploaded file name.

        Returns:
            Whether this parser handles the file.
        """
        return filename.lower().endswith(".json")

    def parse(self, raw: str) -> ParsedTranscript:
        """Parse .json content into a ParsedTranscript.

        Args:
            raw: Full text content of the file.

        Returns:
            The parsed transcript.

        Raises:
            ParseError: If the content is malformed.
        """
        if not raw or not raw.strip():
            raise ParseError("JSON transcript is empty.")       
       
        try:
            data = json.loads(raw)

        except json.JSONDecodeError as e:
            raise ParseError(f"JSON transcript is malformed: {e.msg}") from e
    


        if not isinstance(data, dict):
            raise ParseError("JSON root must be an object.")
        
        utterances_data = data.get("utterances")

        if not utterances_data :
            raise ParseError("JSON is missing 'utterances' field or it is empty.")
        
        utterances : list[Utterance] = []
        speakers : list[str] = []

        for index,item in enumerate(utterances_data):
            if not isinstance(item, dict):
                raise ParseError(f"Utterance at index {index} is not an object.")
            
            speaker = item.get("speaker") or item.get("name")
            content = item.get("text") or item.get("content")
            start_hint = item.get("time") or item.get("timestamp") 

            if not speaker or not content:
                raise ParseError(f"Utterance at index {index} is missing 'speaker' or 'content' field.")

            utterances.append(Utterance(order=index, speaker=speaker, text=content, time_hint=start_hint))
            if speaker not in speakers:
                speakers.append(speaker)
            

        return ParsedTranscript(
                title=data.get("title", DEFAULT_TITLE),
                speakers=speakers,
                utterances=utterances,
                source_format=SOURCE_FORMAT,
            )
        
        
       
