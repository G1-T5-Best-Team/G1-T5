"""
test_parsers.py — one happy-path test per format + malformed-input ParseError tests.

Purpose:
    Test module scaffolded at bootstrap; tests land with the implementation.
    Uses fixtures from conftest.py (FakeLLMClient — never live Ollama).

Owner: ranoomalkaabneh-ui
"""



from pathlib import Path

import pytest

from app.ingestion.parsers.base import ParseError
from app.ingestion.parsers.json_parser import JsonParser
from app.ingestion.parsers.md_parser import MdParser
from app.ingestion.parsers.txt_parser import TxtParser
from app.ingestion.parsers.xml_parser import XmlParser


SAMPLES_DIR = Path("../data/samples")


def test_txt_parser_happy_path() -> None:
    """Verify TXT files are parsed correctly.

    Args:
        None.

    Returns:
        None.

    Raises:
        AssertionError: If parsing output is incorrect.
    """
    raw = (SAMPLES_DIR / "q3_kickoff.txt").read_text()

    result = TxtParser().parse(raw)

    assert result.source_format == "txt"
    assert len(result.utterances) > 0


def test_md_parser_happy_path() -> None:
    """Verify Markdown files are parsed correctly.

    Args:
        None.

    Returns:
        None.

    Raises:
        AssertionError: If parsing output is incorrect.
    """
    raw = (SAMPLES_DIR / "q3_roadmap.md").read_text()

    result = MdParser().parse(raw)

    assert result.source_format == "md"
    assert len(result.utterances) > 0


def test_json_parser_happy_path() -> None:
    """Verify JSON files are parsed correctly.

    Args:
        None.

    Returns:
        None.

    Raises:
        AssertionError: If parsing output is incorrect.
    """
    raw = (SAMPLES_DIR / "daily_standup.json").read_text()

    result = JsonParser().parse(raw)

    assert result.source_format == "json"
    assert len(result.utterances) > 0


def test_xml_parser_happy_path() -> None:
    """Verify XML files are parsed correctly.

    Args:
        None.

    Returns:
        None.

    Raises:
        AssertionError: If parsing output is incorrect.
    """
    raw = (SAMPLES_DIR / "product_strategy.xml").read_text()

    result = XmlParser().parse(raw)

    assert result.source_format == "xml"
    assert len(result.utterances) > 0


def test_invalid_inputs_raise_parse_error() -> None:
    """Verify malformed files raise ParseError.

    Args:
        None.

    Returns:
        None.

    Raises:
        AssertionError: If invalid input is accepted.
    """
    with pytest.raises(ParseError):
        TxtParser().parse("")

    with pytest.raises(ParseError):
        JsonParser().parse("{invalid json}")

    with pytest.raises(ParseError):
        XmlParser().parse("<meeting>")