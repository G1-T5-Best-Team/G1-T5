"""
run_retrieval_eval.py — measures retrieval precision@1/@k against eval_set.jsonl.

Purpose:
    For each (question, correct source_file+chunk_index) pair in eval_set.jsonl,
    ingests the 4 sample transcripts if needed (see _seed.py), resolves ground
    truth to real chunk ids, calls rag.retriever.retrieve, and checks whether the
    correct chunk is the top hit (precision@1) or in the top-k (precision@k),
    with a per-question-type breakdown (the "notes" tag: factual / ownership /
    summary / cross_meeting_distractor). Exits nonzero if precision@1 falls
    below PRECISION_AT_1_THRESHOLD.

Public interface:
    1. main() — prints the metrics table; nonzero exit under threshold.

Consumes:  eval/eval_set.jsonl, data/samples/*, a live Postgres+pgvector DB
Produces:  stdout metrics table + exit code
Used by:   humans (manual eval run), tuning loop
Depends on: backend app.rag.retriever, eval/_seed.py

Owner: HyperPacket
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

import _seed  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.db.models import Base  # noqa: E402
from app.rag import retriever  # noqa: E402

PRECISION_AT_1_THRESHOLD: float = 0.7
DEFAULT_TOP_K: int = 6


def _connect() -> sessionmaker:
    """Open a session factory against the configured database, creating schema.

    Returns:
        A sessionmaker bound to a live Postgres+pgvector connection.

    Raises:
        SystemExit: If the database or pgvector extension is unreachable
            (with a human-readable message, not a raw traceback).
    """
    settings = get_settings()
    engine = create_engine(settings.database_url)
    try:
        connection = engine.connect()
    except Exception as exc:  # noqa: BLE001 — any connect failure means "no DB"
        sys.exit(f"Cannot reach database at {settings.database_url}: {exc}")

    try:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        connection.commit()
    except Exception as exc:  # noqa: BLE001
        sys.exit(f"pgvector extension unavailable: {exc}")

    Base.metadata.create_all(bind=connection)
    connection.commit()
    return sessionmaker(bind=connection)


def _tag(notes: str) -> str:
    """Extract the question-type tag from a notes field.

    Args:
        notes: The "notes" field of an eval_set.jsonl row, e.g. "factual — ...".

    Returns:
        The leading tag word (e.g. "factual").
    """
    return notes.split("—", 1)[0].strip()


def _print_table(rows: list[tuple[str, int, int, int]]) -> None:
    """Print a per-tag precision breakdown table.

    Args:
        rows: (tag, hits_at_1, hits_at_k, total) tuples, one per tag plus an
            "OVERALL" row.
    """
    header = f"{'tag':<26}{'precision@1':>14}{'precision@k':>14}{'n':>6}"
    print(header)
    print("-" * len(header))
    for tag, hits1, hitsk, total in rows:
        p1 = hits1 / total if total else 0.0
        pk = hitsk / total if total else 0.0
        print(f"{tag:<26}{p1:>14.2f}{pk:>14.2f}{total:>6}")


def main() -> None:
    """Evaluate retrieval precision@1/@k over the eval set and print results."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K)
    args = parser.parse_args()

    session_factory = _connect()
    session = session_factory()
    try:
        meeting_ids = _seed.ensure_samples_ingested(session)
        pairs = _seed.load_eval_set()

        per_tag: dict[str, list[int]] = {}
        overall = [0, 0, 0]  # hits@1, hits@k, total
        for pair in pairs:
            meeting_id = meeting_ids[pair["source_file"]]
            expected_chunk_id = _seed.resolve_chunk_id(session, meeting_id, pair["chunk_index"])

            hits = retriever.retrieve(pair["question"], args.top_k, meeting_id=None, session=session)
            hit_ids = [hit.chunk_id for hit in hits]
            hit1 = int(bool(hit_ids) and hit_ids[0] == expected_chunk_id)
            hitk = int(expected_chunk_id in hit_ids)

            tag = _tag(pair["notes"])
            bucket = per_tag.setdefault(tag, [0, 0, 0])
            bucket[0] += hit1
            bucket[1] += hitk
            bucket[2] += 1
            overall[0] += hit1
            overall[1] += hitk
            overall[2] += 1

        rows = [(tag, *values) for tag, values in sorted(per_tag.items())]
        rows.append(("OVERALL", *overall))
        _print_table(rows)

        precision_at_1 = overall[0] / overall[2] if overall[2] else 0.0
        if precision_at_1 < PRECISION_AT_1_THRESHOLD:
            sys.exit(
                f"\nprecision@1 {precision_at_1:.2f} is below threshold "
                f"{PRECISION_AT_1_THRESHOLD:.2f}"
            )
    finally:
        session.close()

    sys.exit(0)

if __name__ == "__main__":
    main()
