"""
_seed.py — shared DB bootstrap for the eval scripts.

Purpose:
    Both run_retrieval_eval.py and run_answer_eval.py need the 4 real sample
    transcripts (data/samples/) actually ingested before they can evaluate
    anything, and both need eval_set.jsonl's ground truth resolved to real
    database ids. This is the one place that setup logic lives so it isn't
    duplicated between the two scripts.

Public interface:
    1. SAMPLES_DIR                                     — path to data/samples/.
    2. EVAL_SET_PATH                                    — path to eval/eval_set.jsonl.
    3. load_eval_set(path=EVAL_SET_PATH) -> list[dict]  — parsed eval_set.jsonl rows.
    4. ensure_samples_ingested(session) -> dict[str,int] — filename -> meeting_id,
       ingesting only files not already present (idempotent by source_filename).
    5. resolve_chunk_id(session, meeting_id, chunk_index) -> int — chunk row id.

Consumes:  data/samples/*, eval/eval_set.jsonl
Produces:  meetings/chunks rows (via app.services.ingestion_service), lookup maps
Used by:   eval/run_retrieval_eval.py, eval/run_answer_eval.py
Depends on: app.services.ingestion_service, app.db.models (backend must be on sys.path)

Owner: HyperPacket

ponytail: eval_set.jsonl ground truth is (source_file, chunk_index) rather than
the plan.md-literal (meeting_id, chunk_id) ints, because those ids are Postgres
auto-increment PKs assigned at ingestion time -- not something a hand-written
fixture file can hardcode without reseeding the DB from empty on every run.
Resolving by filename+chunk_index here is the stable equivalent. Upgrade path
if a future eval set needs finer-grained truth than "one chunk per meeting" is
to add real multi-chunk transcripts, not to add more id bookkeeping.
"""

import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Chunk, Meeting
from app.ingestion.parsers.base import ParseError
from app.services import ingestion_service

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = REPO_ROOT / "data" / "samples"
EVAL_SET_PATH = REPO_ROOT / "eval" / "eval_set.jsonl"


def load_eval_set(path: Path = EVAL_SET_PATH) -> list[dict]:
    """Load eval_set.jsonl into a list of question/ground-truth dicts.

    Args:
        path: Path to the JSONL eval set.

    Returns:
        One dict per line: {"question", "source_file", "chunk_index", "notes"}.
    """
    pairs: list[dict] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if stripped:
                pairs.append(json.loads(stripped))
    return pairs


def ensure_samples_ingested(session: Session) -> dict[str, int]:
    """Ingest every file in data/samples/ that isn't already a Meeting row.

    Args:
        session: Open database session; this function commits.

    Returns:
        Mapping of source filename -> meeting_id, for every sample file.
    """
    existing = {row.source_filename: row.id for row in session.execute(select(Meeting)).scalars()}
    for sample_path in sorted(SAMPLES_DIR.iterdir()):
        if not sample_path.is_file() or sample_path.name in existing:
            continue
        raw = sample_path.read_text(encoding="utf-8")
        try:
            meeting_id = ingestion_service.ingest(raw, sample_path.name, session=session)
        except ParseError:
            continue  # e.g. .gitkeep — not a transcript, nothing to ingest
        existing[sample_path.name] = meeting_id
    session.commit()
    return existing


def resolve_chunk_id(session: Session, meeting_id: int, chunk_index: int) -> int:
    """Resolve a (meeting_id, chunk_index) pair to the real chunk row id.

    Args:
        session: Open database session.
        meeting_id: Owning meeting.
        chunk_index: Position assigned by the chunker.

    Returns:
        The chunk's primary key.

    Raises:
        LookupError: If no chunk matches (a bad eval_set.jsonl entry).
    """
    chunk = session.execute(
        select(Chunk).where(Chunk.meeting_id == meeting_id, Chunk.chunk_index == chunk_index)
    ).scalar_one_or_none()
    if chunk is None:
        raise LookupError(f"No chunk with meeting_id={meeting_id} chunk_index={chunk_index}")
    return chunk.id
