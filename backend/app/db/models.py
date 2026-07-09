"""
models.py — SQLAlchemy ORM models for the frozen DB schema (plan.md §2.2).

Purpose:
    Defines five tables: meetings (transcripts + metadata), chunks (utterance
    sequences + pgvector embeddings for RAG), dashboard_blocks (auto-generated
    visualizations), chat_sessions (conversation containers), and chat_messages
    (individual Q&A turns with optional blocks and citations). Schema is a
    frozen contract; only HyperPacket edits models/migrations.

Public interface:
    1. Base            — declarative base (all models inherit).
    2. Meeting         — id, title, uploaded_at, source_filename, file_format,
                         raw_transcript (TEXT), speaker_names (JSONB), meta (JSONB).
    3. Chunk           — id, meeting_id (FK), chunk_index, speaker, start_hint,
                         content (TEXT), embedding (VECTOR(768)).
    4. DashboardBlock  — id, meeting_id (FK), position, block (JSONB), created_at.
    5. ChatSession     — id, created_at.
    6. ChatMessage     — id, session_id (FK), role, content (TEXT),
                         blocks (JSONB, nullable), citations (JSONB, nullable), created_at.

Consumes:  —
Produces:  ORM-mapped tables via SQLAlchemy; psycopg[binary] + pgvector extension
Used by:   rag/vector_store.py, services/*, api routes, tests
Depends on: sqlalchemy, pgvector (CREATE EXTENSION pgvector)

Owner: HyperPacket (frozen — PR + approval to change)
"""

from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import declarative_base, relationship

# ============================================================================
# Declarative Base
# ============================================================================

Base = declarative_base()


# ============================================================================
# Models
# ============================================================================


class Meeting(Base):
    """A transcript upload (one file = one meeting).

    Attributes:
        id: Primary key.
        title: Meeting title (derived from filename or metadata).
        uploaded_at: Timestamp when the file was uploaded.
        source_filename: Original filename.
        file_format: One of "txt", "md", "xml", "json".
        raw_transcript: Full unparsed transcript content.
        speaker_names: JSONB array of speaker names (or "Speaker N" if unnamed).
        meta: JSONB for future metadata (team, date, location, etc.).
    """

    __tablename__ = "meetings"

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    source_filename = Column(String, nullable=False)
    file_format = Column(String, nullable=False)
    raw_transcript = Column(Text, nullable=False)
    speaker_names = Column(JSON, default=[], nullable=False)
    meta = Column(JSON, default={}, nullable=False)

    # Relationships
    chunks = relationship("Chunk", back_populates="meeting", cascade="all, delete-orphan")
    dashboard_blocks = relationship(
        "DashboardBlock", back_populates="meeting", cascade="all, delete-orphan"
    )


class Chunk(Base):
    """An utterance or sequence of utterances (embeddings target).

    Attributes:
        id: Primary key.
        meeting_id: Foreign key to Meeting.
        chunk_index: Position in the sequence (for sorting).
        speaker: Speaker name or "Speaker N".
        start_hint: Optional timestamp or line number for UI navigation.
        content: The text content (includes speaker labels for retrieval context).
        embedding: VECTOR(768) — nomic-embed-text via Ollama.
    """

    __tablename__ = "chunks"

    id = Column(Integer, primary_key=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    speaker = Column(String, nullable=True)
    start_hint = Column(String, nullable=True)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(768), nullable=True)

    # Relationships
    meeting = relationship("Meeting", back_populates="chunks")


class DashboardBlock(Base):
    """An auto-generated visualization block for a meeting's dashboard.

    Attributes:
        id: Primary key.
        meeting_id: Foreign key to Meeting.
        position: Display order on the dashboard.
        block: JSONB containing the Block envelope (type, title, payload, narration, citations).
        created_at: Timestamp.
    """

    __tablename__ = "dashboard_blocks"

    id = Column(Integer, primary_key=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id"), nullable=False)
    position = Column(Integer, nullable=False)
    block = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    meeting = relationship("Meeting", back_populates="dashboard_blocks")


class ChatSession(Base):
    """A conversation session (one or more Q&A turns).

    Attributes:
        id: Primary key.
        created_at: Timestamp.
    """

    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    """One message in a chat session (question or answer).

    Attributes:
        id: Primary key.
        session_id: Foreign key to ChatSession.
        role: "user" or "assistant".
        content: Text of the message.
        blocks: JSONB array of Block envelopes (nullable; only answers may have them).
        citations: JSONB array of {meeting_id, chunk_id} references (nullable; only answers).
        created_at: Timestamp.
    """

    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(String, nullable=False)  # "user" or "assistant"
    content = Column(Text, nullable=False)
    blocks = Column(JSON, nullable=True)
    citations = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    session = relationship("ChatSession", back_populates="messages")
