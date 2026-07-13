"""
bm25_baseline.py — keyword-search baseline over the same chunks (rank_bm25).

Purpose:
    Runs the held-out evaluation questions through BM25 keyword retrieval over
    the chunks stored in Postgres. Compares each ranked result against the
    expected source file and chunk index from eval_set.jsonl, then reports
    precision@1 and precision@k for comparison with semantic RAG retrieval.

Public interface:
    1. EvalItem                    — one held-out evaluation question.
    2. CorpusChunk                 — one database chunk indexed by BM25.
    3. load_eval_set(path)         — reads and validates JSONL evaluation data.
    4. load_corpus()               — loads meeting chunks from the database.
    5. tokenize(text)              — normalizes text into BM25 tokens.
    6. evaluate(eval_items, corpus, k) — computes precision@1 and precision@k.
    7. main()                      — runs the baseline and prints its metrics.

Consumes:
    eval/eval_set.jsonl and meeting/chunk rows from Postgres.

Produces:
    A stdout metrics summary containing evaluated question count,
    precision@1, and precision@k.

Used by:
    Humans during the retrieval evaluation and tuning loop.

Depends on:
    rank_bm25, SQLAlchemy, app.db.database, app.db.models

Owner: RahafALmanaseer
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from rank_bm25 import BM25Okapi
from sqlalchemy import select

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
EVAL_SET_PATH = PROJECT_ROOT / "eval" / "eval_set.jsonl"

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.db.database import get_session  # noqa: E402
from app.db.models import Chunk, Meeting  # noqa: E402


DEFAULT_TOP_K = 5
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9]+")


@dataclass(frozen=True)
class EvalItem:
    """One held-out retrieval evaluation question.

    Attributes:
        question: Natural-language question sent to BM25.
        source_file: Expected meeting source filename.
        chunk_index: Expected chunk position within that meeting.
        notes: Optional human-readable ground-truth explanation.
    """

    question: str
    source_file: str
    chunk_index: int
    notes: str = ""


@dataclass(frozen=True)
class CorpusChunk:
    """One database chunk indexed by BM25.

    Attributes:
        source_file: Original filename of the owning meeting.
        chunk_index: Position of the chunk within the meeting.
        content: Text indexed and ranked by BM25.
    """

    source_file: str
    chunk_index: int
    content: str


@dataclass(frozen=True)
class EvaluationResult:
    """Aggregated BM25 retrieval metrics.

    Attributes:
        total: Number of evaluated questions.
        top1_hits: Questions whose correct chunk ranked first.
        top_k_hits: Questions whose correct chunk appeared in the first k.
        precision_at_1: Top-one hit proportion.
        precision_at_k: Top-k hit proportion.
    """

    total: int
    top1_hits: int
    top_k_hits: int
    precision_at_1: float
    precision_at_k: float


def load_eval_set(path: Path = EVAL_SET_PATH) -> list[EvalItem]:
    """Read and validate evaluation questions from a JSON Lines file.

    Args:
        path: Path to eval_set.jsonl.

    Returns:
        Evaluation items in file order.

    Raises:
        FileNotFoundError: If the evaluation file does not exist.
        ValueError: If the file is empty, malformed, or missing required fields.
    """
    if not path.exists():
        raise FileNotFoundError(f"Evaluation file not found: {path}")

    items: list[EvalItem] = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, raw_line in enumerate(file, start=1):
            line = raw_line.strip()

            if not line:
                continue

            try:
                data = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {exc.msg}"
                ) from exc

            required_fields = {
                "question",
                "source_file",
                "chunk_index",
            }
            missing_fields = required_fields.difference(data)

            if missing_fields:
                missing = ", ".join(sorted(missing_fields))
                raise ValueError(
                    f"Line {line_number} is missing required fields: {missing}"
                )

            question = str(data["question"]).strip()
            source_file = str(data["source_file"]).strip()

            if not question:
                raise ValueError(
                    f"Line {line_number} contains an empty question"
                )

            if not source_file:
                raise ValueError(
                    f"Line {line_number} contains an empty source_file"
                )

            try:
                chunk_index = int(data["chunk_index"])
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"Line {line_number} has an invalid chunk_index"
                ) from exc

            items.append(
                EvalItem(
                    question=question,
                    source_file=source_file,
                    chunk_index=chunk_index,
                    notes=str(data.get("notes", "")),
                )
            )

    if not items:
        raise ValueError(f"Evaluation file contains no questions: {path}")

    return items


def load_corpus() -> list[CorpusChunk]:
    """Load all stored chunks and their source filenames from Postgres.

    Returns:
        Corpus chunks ordered by meeting and chunk index.

    Raises:
        ValueError: If the database contains no chunks.
    """
    session_generator = get_session()
    session = next(session_generator)

    try:
        statement = (
            select(
                Meeting.source_filename,
                Chunk.chunk_index,
                Chunk.content,
            )
            .join(
                Chunk,
                Chunk.meeting_id == Meeting.id,
            )
            .order_by(
                Meeting.id,
                Chunk.chunk_index,
            )
        )

        rows = session.execute(statement).all()
    finally:
        session_generator.close()

    corpus = [
        CorpusChunk(
            source_file=source_filename,
            chunk_index=chunk_index,
            content=content,
        )
        for source_filename, chunk_index, content in rows
    ]

    if not corpus:
        raise ValueError(
            "The database contains no chunks. Upload and ingest sample "
            "meetings before running the BM25 baseline."
        )

    return corpus


def tokenize(text: str) -> list[str]:
    """Normalize text into lowercase alphanumeric BM25 tokens.

    Args:
        text: Question or transcript chunk content.

    Returns:
        Lowercase tokens in their original order.
    """
    return TOKEN_PATTERN.findall(text.lower())


def is_correct_chunk(
    chunk: CorpusChunk,
    eval_item: EvalItem,
) -> bool:
    """Check whether a ranked chunk matches the expected ground truth.

    Args:
        chunk: Ranked corpus chunk.
        eval_item: Evaluation question and expected source location.

    Returns:
        True when source filename and chunk index both match.
    """
    return (
        chunk.source_file == eval_item.source_file
        and chunk.chunk_index == eval_item.chunk_index
    )


def evaluate(
    eval_items: list[EvalItem],
    corpus: list[CorpusChunk],
    k: int = DEFAULT_TOP_K,
) -> EvaluationResult:
    """Evaluate BM25 precision@1 and precision@k.

    Args:
        eval_items: Held-out evaluation questions.
        corpus: Database chunks indexed by BM25.
        k: Number of top-ranked chunks checked for precision@k.

    Returns:
        Aggregated retrieval metrics.

    Raises:
        ValueError: If evaluation items, corpus, or k are invalid.
    """
    if not eval_items:
        raise ValueError("eval_items must not be empty")

    if not corpus:
        raise ValueError("corpus must not be empty")

    if k < 1:
        raise ValueError("k must be at least 1")

    tokenized_corpus = [tokenize(chunk.content) for chunk in corpus]
    bm25 = BM25Okapi(tokenized_corpus)

    top1_hits = 0
    top_k_hits = 0
    effective_k = min(k, len(corpus))

    for item in eval_items:
        query_tokens = tokenize(item.question)
        scores = bm25.get_scores(query_tokens)

        ranked_indices = sorted(
            range(len(corpus)),
            key=lambda index: float(scores[index]),
            reverse=True,
        )

        top_chunks = [
            corpus[index]
            for index in ranked_indices[:effective_k]
        ]

        if top_chunks and is_correct_chunk(top_chunks[0], item):
            top1_hits += 1

        if any(
            is_correct_chunk(chunk, item)
            for chunk in top_chunks
        ):
            top_k_hits += 1

    total = len(eval_items)

    return EvaluationResult(
        total=total,
        top1_hits=top1_hits,
        top_k_hits=top_k_hits,
        precision_at_1=top1_hits / total,
        precision_at_k=top_k_hits / total,
    )


def print_results(
    result: EvaluationResult,
    k: int,
) -> None:
    """Print the BM25 metrics in a README-friendly format.

    Args:
        result: Aggregated BM25 evaluation metrics.
        k: Top-k cutoff used during evaluation.
    """
    print("=" * 52)
    print("BM25 KEYWORD RETRIEVAL BASELINE")
    print("=" * 52)
    print(f"Questions evaluated : {result.total}")
    print(
        f"Precision@1        : {result.precision_at_1:.4f} "
        f"({result.top1_hits}/{result.total})"
    )
    print(
        f"Precision@{k}        : {result.precision_at_k:.4f} "
        f"({result.top_k_hits}/{result.total})"
    )
    print("=" * 52)


def main() -> None:
    """Run the BM25 baseline and print precision@1 and precision@k."""
    eval_items = load_eval_set()
    corpus = load_corpus()
    result = evaluate(
        eval_items=eval_items,
        corpus=corpus,
        k=DEFAULT_TOP_K,
    )
    print_results(
        result=result,
        k=DEFAULT_TOP_K,
    )


if __name__ == "__main__":
    main()