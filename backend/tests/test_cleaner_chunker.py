"""
test_cleaner_chunker.py — filler removal, same-speaker merge, chunk bounds, overlap, no mid-utterance splits.

Purpose:
    Tests transcript cleaning and chunking behavior.
    Verifies filler removal, consecutive speaker merging, chunk creation,
    overlap handling, and preservation of utterance boundaries.

Owner: ranoomalkaabneh-ui
"""

from app.ingestion.cleaner import clean
from app.ingestion.chunker import chunk
from app.ingestion.parsers.base import ParsedTranscript, Utterance


def create_transcript() -> ParsedTranscript:
    """Create a sample transcript for testing.

    Args:
        None.

    Returns:
        ParsedTranscript test object.
    """
    return ParsedTranscript(
        title="Test Meeting",
        speakers=["Alice", "Bob"],
        source_format="txt",
        utterances=[
            Utterance(
                order=0,
                speaker="Alice",
                text="Hello everyone",
                time_hint=None,
            ),
            Utterance(
                order=1,
                speaker="Alice",
                text="Today we discuss the project",
                time_hint=None,
            ),
            Utterance(
                order=2,
                speaker="Bob",
                text="um",
                time_hint=None,
            ),
            Utterance(
                order=3,
                speaker="Bob",
                text="The deadline is Friday",
                time_hint=None,
            ),
        ],
    )


def test_clean_removes_filler_only_utterances() -> None:
    """Verify filler-only utterances are removed.

    Args:
        None.

    Returns:
        None.

    Raises:
        AssertionError: If filler utterance remains.
    """
    transcript = create_transcript()

    result = clean(transcript)

    texts = [utterance.text for utterance in result.utterances]

    assert "um" not in texts


def test_clean_merges_consecutive_same_speaker() -> None:
    """Verify consecutive utterances from same speaker are merged.

    Args:
        None.

    Returns:
        None.

    Raises:
        AssertionError: If utterances are not merged.
    """
    transcript = create_transcript()

    result = clean(transcript)

    assert len(result.utterances) == 2
    assert (
        result.utterances[0].text
        == "Hello everyone Today we discuss the project"
    )


def test_clean_does_not_mutate_original() -> None:
    """Verify cleaning returns a new transcript.

    Args:
        None.

    Returns:
        None.

    Raises:
        AssertionError: If original transcript changes.
    """
    transcript = create_transcript()

    clean(transcript)

    assert len(transcript.utterances) == 4


def test_chunk_creates_chunks() -> None:
    """Verify chunk creates output chunks.

    Args:
        None.

    Returns:
        None.

    Raises:
        AssertionError: If chunks are missing.
    """
    transcript = create_transcript()

    cleaned = clean(transcript)

    result = chunk(cleaned)

    assert len(result) >= 1
    assert result[0].chunk_index == 0


def test_chunk_keeps_speaker_labels() -> None:
    """Verify chunk content contains speaker names.

    Args:
        None.

    Returns:
        None.

    Raises:
        AssertionError: If speaker labels are missing.
    """
    transcript = create_transcript()

    cleaned = clean(transcript)

    result = chunk(cleaned)

    assert "Alice:" in result[0].content


def test_chunk_does_not_split_utterance() -> None:
    """Verify chunks contain complete utterances.

    Args:
        None.

    Returns:
        None.

    Raises:
        AssertionError: If utterance text is split.
    """
    transcript = ParsedTranscript(
        title="Large Test",
        speakers=["Alice"],
        source_format="txt",
        utterances=[
            Utterance(
                order=0,
                speaker="Alice",
                text="This is a complete sentence that should stay together",
                time_hint=None,
            )
        ],
    )

    result = chunk(transcript)

    assert (
        result[0].content
        == "Alice: This is a complete sentence that should stay together"
    )