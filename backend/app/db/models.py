"""
models.py — SQLAlchemy ORM models for the frozen DB schema (plan.md §2.2).

Purpose:
    Defines: meetings, chunks (with pgvector embedding), dashboard_blocks,
    chat_sessions, chat_messages. Schema is a frozen contract; only
    HyperPacket edits models/migrations.

Public interface:
    1. Base            — declarative base.
    2. Meeting         — id, title, uploaded_at, source_filename, file_format,
                         raw_transcript, speaker_names, meta.
    3. Chunk           — id, meeting_id, chunk_index, speaker, start_hint,
                         content, embedding VECTOR(dim).
    4. DashboardBlock  — id, meeting_id, position, block JSONB, created_at.
    5. ChatSession     — id, created_at.
    6. ChatMessage     — id, session_id, role, content, blocks, citations, created_at.

Consumes:  —
Produces:  ORM-mapped tables
Used by:   rag/vector_store.py, services/*, api routes, Alembic migrations
Depends on: sqlalchemy, pgvector

Owner: HyperPacket (frozen — PR + approval to change)
"""
