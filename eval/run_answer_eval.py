"""
run_answer_eval.py — end-to-end chat eval: latency, citation hit-rate, accuracy CSV.

Purpose:
    Runs every eval_set.jsonl question through the real chat pipeline
    (app.services.chat_service.answer, in-process against a live Postgres+
    pgvector DB and a live Ollama server); records latency, whether the
    returned citations include the correct meeting/chunk, and dumps
    question/answer/citations to a CSV for human accuracy rating.

Public interface:
    1. main() — prints summary (mean latency, citation hit-rates) + writes the CSV.

Consumes:  eval/eval_set.jsonl, data/samples/*, a live Postgres+pgvector DB, Ollama
Produces:  stdout summary + RESULTS_CSV_PATH
Used by:   humans (manual eval run)
Depends on: backend app.services.chat_service, eval/_seed.py

Owner: HyperPacket
"""

import argparse
import csv
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

import _seed  # noqa: E402
from app.agents.llm_client import LLMClient, LLMResponseError  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.db.models import Base  # noqa: E402
from app.services import chat_service  # noqa: E402

RESULTS_CSV_PATH: Path = Path(__file__).resolve().parent / "answer_eval_results.csv"
CSV_FIELDS: list[str] = [
    "question",
    "notes",
    "expected_meeting_id",
    "expected_chunk_id",
    "latency_seconds",
    "meeting_hit",
    "chunk_hit",
    "num_blocks",
    "answer",
    "citations",
]


def _connect() -> sessionmaker:
    """Open a session factory against the configured database, creating schema.

    Returns:
        A sessionmaker bound to a live Postgres+pgvector connection.

    Raises:
        SystemExit: If the database or pgvector extension is unreachable.
    """
    settings = get_settings()
    engine = create_engine(settings.database_url)
    try:
        connection = engine.connect()
    except Exception as exc:  # noqa: BLE001
        sys.exit(f"Cannot reach database at {settings.database_url}: {exc}")

    try:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        connection.commit()
    except Exception as exc:  # noqa: BLE001
        sys.exit(f"pgvector extension unavailable: {exc}")

    Base.metadata.create_all(bind=connection)
    connection.commit()
    return sessionmaker(bind=connection)


def main() -> None:
    """Run the answer eval over the eval set; print summary and write the CSV."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model", default=None, help="Ollama chat model override (defaults to config.ollama_model)."
    )
    args = parser.parse_args()

    session_factory = _connect()
    session = session_factory()
    client = LLMClient(model=args.model) if args.model else None
    try:
        meeting_ids = _seed.ensure_samples_ingested(session)
        pairs = _seed.load_eval_set()

        latencies: list[float] = []
        meeting_hits = 0
        chunk_hits = 0
        rows: list[dict] = []

        for pair in pairs:
            expected_meeting_id = meeting_ids[pair["source_file"]]
            expected_chunk_id = _seed.resolve_chunk_id(session, expected_meeting_id, pair["chunk_index"])

            start = time.perf_counter()
            try:
                result = chat_service.answer(None, pair["question"], session=session, client=client)
                session.commit()
            except LLMResponseError as exc:
                sys.exit(f"Ollama call failed (is `ollama serve` running with the model pulled?): {exc}")
            latency = time.perf_counter() - start
            latencies.append(latency)

            citations = result["citations"]
            meeting_hit = any(c["meeting_id"] == expected_meeting_id for c in citations)
            chunk_hit = any(c["chunk_id"] == expected_chunk_id for c in citations)
            meeting_hits += int(meeting_hit)
            chunk_hits += int(chunk_hit)

            rows.append(
                {
                    "question": pair["question"],
                    "notes": pair["notes"],
                    "expected_meeting_id": expected_meeting_id,
                    "expected_chunk_id": expected_chunk_id,
                    "latency_seconds": round(latency, 2),
                    "meeting_hit": meeting_hit,
                    "chunk_hit": chunk_hit,
                    "num_blocks": len(result["blocks"]),
                    "answer": result["answer"],
                    "citations": citations,
                }
            )

        with RESULTS_CSV_PATH.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
            writer.writeheader()
            writer.writerows(rows)

        n = len(pairs)
        mean_latency = sum(latencies) / n if n else 0.0
        print(f"n={n}")
        print(f"mean latency:        {mean_latency:.2f}s")
        print(f"meeting citation hit-rate: {meeting_hits / n:.2f}" if n else "meeting citation hit-rate: n/a")
        print(f"chunk citation hit-rate:   {chunk_hits / n:.2f}" if n else "chunk citation hit-rate: n/a")
        print(f"results written to {RESULTS_CSV_PATH}")
    finally:
        session.close()


if __name__ == "__main__":
    main()
