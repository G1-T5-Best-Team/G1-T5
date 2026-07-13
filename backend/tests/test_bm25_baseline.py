"""
test_bm25_baseline.py — unit tests for the BM25 evaluation baseline.

Purpose:
    1. Verify JSONL evaluation data is loaded correctly.
    2. Verify invalid and empty evaluation files are rejected.
    3. Verify text tokenization behavior.
    4. Verify correct chunk matching.
    5. Verify precision@1 and precision@k calculations.

Consumes:
    eval.bm25_baseline helpers and temporary JSONL files.

Produces:
    Pytest assertions for BM25 baseline behavior.

Depends on:
    pytest, eval.bm25_baseline

Owner: RahafALmanaseer
"""

import json
import sys
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from eval.bm25_baseline import (  # noqa: E402
    CorpusChunk,
    EvalItem,
    evaluate,
    is_correct_chunk,
    load_eval_set,
    tokenize,
)


def test_load_eval_set_reads_valid_jsonl(tmp_path: Path) -> None:
    """Verify that valid JSONL evaluation items are loaded."""
    eval_path = tmp_path / "eval_set.jsonl"
    rows = [
        {
            "question": "Who owns the report?",
            "source_file": "meeting.txt",
            "chunk_index": 0,
            "notes": "ownership question",
        },
        {
            "question": "When is the deadline?",
            "source_file": "meeting.txt",
            "chunk_index": 1,
            "notes": "deadline question",
        },
    ]

    eval_path.write_text(
        "\n".join(json.dumps(row) for row in rows),
        encoding="utf-8",
    )

    items = load_eval_set(eval_path)

    assert len(items) == 2
    assert items[0].question == "Who owns the report?"
    assert items[0].source_file == "meeting.txt"
    assert items[0].chunk_index == 0
    assert items[1].chunk_index == 1


def test_load_eval_set_rejects_invalid_json(tmp_path: Path) -> None:
    """Verify that malformed JSONL content is rejected."""
    eval_path = tmp_path / "eval_set.jsonl"
    eval_path.write_text(
        '{"question": "Who owns the report?"',
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as exc_info:
        load_eval_set(eval_path)

    assert "Invalid JSON" in str(exc_info.value)


def test_load_eval_set_rejects_missing_required_field(
    tmp_path: Path,
) -> None:
    """Verify that missing required fields are rejected."""
    eval_path = tmp_path / "eval_set.jsonl"
    eval_path.write_text(
        json.dumps(
            {
                "question": "Who owns the report?",
                "source_file": "meeting.txt",
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as exc_info:
        load_eval_set(eval_path)

    assert "chunk_index" in str(exc_info.value)


def test_load_eval_set_rejects_empty_file(tmp_path: Path) -> None:
    """Verify that an empty evaluation file is rejected."""
    eval_path = tmp_path / "eval_set.jsonl"
    eval_path.write_text("", encoding="utf-8")

    with pytest.raises(ValueError) as exc_info:
        load_eval_set(eval_path)

    assert "no questions" in str(exc_info.value).lower()


def test_tokenize_normalizes_text() -> None:
    """Verify tokenization lowercases and removes punctuation."""
    tokens = tokenize(
        "API Response-Time improved from 500ms to 300ms!"
    )

    assert tokens == [
        "api",
        "response",
        "time",
        "improved",
        "from",
        "500ms",
        "to",
        "300ms",
    ]


def test_is_correct_chunk_matches_source_and_index() -> None:
    """Verify that source filename and chunk index must both match."""
    chunk = CorpusChunk(
        source_file="q3_kickoff.txt",
        chunk_index=0,
        content="The target is 300ms.",
    )
    item = EvalItem(
        question="What is the target response time?",
        source_file="q3_kickoff.txt",
        chunk_index=0,
    )

    assert is_correct_chunk(chunk, item) is True


def test_is_correct_chunk_rejects_wrong_source() -> None:
    """Verify that a different source filename is rejected."""
    chunk = CorpusChunk(
        source_file="q3_roadmap.md",
        chunk_index=0,
        content="The target is 300ms.",
    )
    item = EvalItem(
        question="What is the target response time?",
        source_file="q3_kickoff.txt",
        chunk_index=0,
    )

    assert is_correct_chunk(chunk, item) is False


def test_evaluate_computes_precision_at_one_and_k() -> None:
    """Verify BM25 precision@1 and precision@k calculations."""
    corpus = [
        CorpusChunk(
            source_file="meeting_a.txt",
            chunk_index=0,
            content="Alice owns the database migration task.",
        ),
        CorpusChunk(
            source_file="meeting_b.txt",
            chunk_index=0,
            content="Bob owns the authentication task.",
        ),
        CorpusChunk(
            source_file="meeting_c.txt",
            chunk_index=0,
            content="Charlie owns the pagination task.",
        ),
    ]

    eval_items = [
        EvalItem(
            question="Who owns the database migration task?",
            source_file="meeting_a.txt",
            chunk_index=0,
        ),
        EvalItem(
            question="Who owns the authentication task?",
            source_file="meeting_b.txt",
            chunk_index=0,
        ),
    ]

    result = evaluate(
        eval_items=eval_items,
        corpus=corpus,
        k=2,
    )

    assert result.total == 2
    assert result.top1_hits == 2
    assert result.top_k_hits == 2
    assert result.precision_at_1 == 1.0
    assert result.precision_at_k == 1.0


def test_evaluate_rejects_empty_eval_items() -> None:
    """Verify that evaluation requires at least one question."""
    with pytest.raises(ValueError) as exc_info:
        evaluate(
            eval_items=[],
            corpus=[
                CorpusChunk(
                    source_file="meeting.txt",
                    chunk_index=0,
                    content="Some content.",
                )
            ],
            k=5,
        )

    assert "eval_items" in str(exc_info.value)


def test_evaluate_rejects_empty_corpus() -> None:
    """Verify that evaluation requires at least one corpus chunk."""
    with pytest.raises(ValueError) as exc_info:
        evaluate(
            eval_items=[
                EvalItem(
                    question="What happened?",
                    source_file="meeting.txt",
                    chunk_index=0,
                )
            ],
            corpus=[],
            k=5,
        )

    assert "corpus" in str(exc_info.value)


def test_evaluate_rejects_invalid_k() -> None:
    """Verify that k must be at least one."""
    with pytest.raises(ValueError) as exc_info:
        evaluate(
            eval_items=[
                EvalItem(
                    question="What happened?",
                    source_file="meeting.txt",
                    chunk_index=0,
                )
            ],
            corpus=[
                CorpusChunk(
                    source_file="meeting.txt",
                    chunk_index=0,
                    content="Some content.",
                )
            ],
            k=0,
        )

    assert "k must be at least 1" in str(exc_info.value)