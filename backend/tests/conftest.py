"""
conftest.py — pytest fixtures for the G1-T5 backend tests.

Purpose:
    Provides reusable fixtures for all backend unit tests:
    1. sample_transcript_* fixtures (one per format: txt, md, xml, json),
    2. FakeLLMClient — canned LLM responses (tool calls + narration) for testing
       agents without live Ollama,
    3. db_session fixture — SQLite database for unit tests (isolated, fast).
    All fixtures are module-scoped unless specified otherwise.

Public interface:
    1. sample_transcript_txt() -> ParsedTranscript
    2. sample_transcript_md() -> ParsedTranscript
    3. sample_transcript_xml() -> ParsedTranscript
    4. sample_transcript_json() -> ParsedTranscript
    5. FakeLLMClient — class mimicking llm_client.py interface
    6. fake_llm_client() -> FakeLLMClient
    7. db_session() -> SQLAlchemy Session (with transactions rolled back after test)

Used by:   test_parsers.py, test_cleaner_chunker.py, test_retriever.py,
           test_registry_builders.py, test_tool_schemas.py, all agent tests
Depends on: sqlalchemy, pytest, app.db.models, app.ingestion

Owner: HyperPacket
"""

import os
from typing import Any

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.db.models import Base


# ============================================================================
# Sample Transcripts (Pydantic models for testing ingestion pipeline)
# ============================================================================
# Note: These match the contracts from app.ingestion.parsers.base
# (Utterance, ParsedTranscript). Import from there when your teammates implement.


class Utterance:
    """A single speaker turn."""

    def __init__(
        self, order: int, speaker: str, text: str, time_hint: str | None = None
    ):
        self.order = order
        self.speaker = speaker
        self.text = text
        self.time_hint = time_hint


class ParsedTranscript:
    """Parsed transcript (output of any parser)."""

    def __init__(
        self,
        title: str,
        speakers: list[str],
        utterances: list[Utterance],
        source_format: str,
    ):
        self.title = title
        self.speakers = speakers
        self.utterances = utterances
        self.source_format = source_format


@pytest.fixture(scope="module")
def sample_transcript_txt() -> ParsedTranscript:
    """Sample transcript in .txt format (speaker-prefixed lines)."""
    return ParsedTranscript(
        title="Q3 Planning Kickoff",
        speakers=["Speaker 1", "Speaker 2", "Speaker 3"],
        utterances=[
            Utterance(0, "Speaker 1", "Good morning everyone, thanks for joining the Q3 kickoff meeting."),
            Utterance(1, "Speaker 2", "Hi everyone, excited to discuss the roadmap."),
            Utterance(
                2,
                "Speaker 1",
                "Let's start with the business goals. We need to focus on three key areas.",
            ),
            Utterance(3, "Speaker 2", "What are those three areas?"),
            Utterance(
                4,
                "Speaker 1",
                "First, we need to improve our API performance by 40%. Second, we want to launch the new dashboard UI.",
            ),
            Utterance(5, "Speaker 3", "And the third area?"),
            Utterance(
                6,
                "Speaker 1",
                "Third is infrastructure stability. We've had some reliability issues.",
            ),
        ],
        source_format="txt",
    )


@pytest.fixture(scope="module")
def sample_transcript_md() -> ParsedTranscript:
    """Sample transcript in .md format (markdown with speaker names in bold)."""
    return ParsedTranscript(
        title="Q3 Planning: Engineering Roadmap",
        speakers=["Alex", "Jordan", "Casey", "Morgan"],
        utterances=[
            Utterance(0, "Alex", "Good morning everyone. Let's discuss Q3 objectives."),
            Utterance(
                1,
                "Jordan",
                "Thanks for setting this up. What are the main priorities?",
            ),
            Utterance(
                2,
                "Alex",
                "Three things: API performance, dashboard redesign, and infrastructure hardening.",
            ),
            Utterance(3, "Casey", "API performance first. What's the target?"),
            Utterance(
                4,
                "Jordan",
                "We want to reduce latency by 40%. From 500ms to 300ms average.",
            ),
            Utterance(5, "Morgan", "Timeline?"),
            Utterance(6, "Jordan", "End of August. We'll allocate 50% of the backend team."),
        ],
        source_format="md",
    )


@pytest.fixture(scope="module")
def sample_transcript_xml() -> ParsedTranscript:
    """Sample transcript in .xml format (structured utterances)."""
    return ParsedTranscript(
        title="Product Strategy Sync",
        speakers=["Sarah", "Mike", "Lisa"],
        utterances=[
            Utterance(0, "Sarah", "Good afternoon everyone. Let's discuss our product strategy.", "14:00"),
            Utterance(1, "Mike", "Thanks for setting this up Sarah. What are the main topics?", "14:05"),
            Utterance(
                2,
                "Sarah",
                "Three things: market positioning, feature prioritization, and competitive analysis.",
                "14:10",
            ),
            Utterance(3, "Lisa", "Market positioning first. Where do we stand?", "14:15"),
            Utterance(
                4,
                "Sarah",
                "We're in a strong position. Market share is up 15% YoY. We're the third largest player.",
                "14:20",
            ),
            Utterance(5, "Mike", "What about customer satisfaction?", "14:25"),
            Utterance(6, "Sarah", "NPS is 72, which is excellent for our segment.", "14:30"),
        ],
        source_format="xml",
    )


@pytest.fixture(scope="module")
def sample_transcript_json() -> ParsedTranscript:
    """Sample transcript in .json format (structured data)."""
    return ParsedTranscript(
        title="Engineering Standup - July 9",
        speakers=["Alice", "Bob", "Charlie"],
        utterances=[
            Utterance(0, "Alice", "Good morning team. Let's do our daily standup.", "09:00"),
            Utterance(1, "Bob", "Hi Alice. I finished the user authentication module.", "09:02"),
            Utterance(2, "Alice", "Great. Any blockers?", "09:05"),
            Utterance(3, "Bob", "No blockers. Waiting for code review feedback.", "09:07"),
            Utterance(4, "Charlie", "I was working on the API pagination feature.", "09:10"),
            Utterance(5, "Alice", "How's that coming along?", "09:12"),
            Utterance(6, "Charlie", "About 80% done. Should have it ready by EOD.", "09:15"),
        ],
        source_format="json",
    )


# ============================================================================
# Fake LLM Client (for testing agents without live Ollama)
# ============================================================================


class ToolCall:
    """A tool invocation by the LLM (mirrors app.agents.llm_client.ToolCall)."""

    def __init__(self, name: str, arguments: dict[str, Any]):
        self.name = name
        self.arguments = arguments


class FakeLLMClient:
    """Mock LLM client returning canned responses.

    Methods:
        1. chat_with_tools(system, messages, tools) -> list[ToolCall]
           — returns pre-scripted tool calls (never actually calls Ollama).
        2. chat_json(system, messages, schema) -> dict
           — returns canned JSON (fallback for JSON-mode models).

    Used by: all agent tests, never touches live Ollama.
    """

    def __init__(self):
        """Initialize the fake client."""
        self._call_count = 0

    def chat_with_tools(
        self,
        system: str,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]],
    ) -> list[ToolCall]:
        """Return canned tool calls.

        Args:
            system: System prompt (ignored for canned responses).
            messages: Conversation history (ignored for canned responses).
            tools: Available tools (ignored for canned responses).

        Returns:
            A list of ToolCall objects (pre-scripted for predictable testing).
        """
        # Canned response: one metric and one chart
        return [
            ToolCall(
                "metric",
                {
                    "value": "42%",
                    "unit": "%",
                    "label": "Speaking time - Speaker 1",
                    "delta": 5,
                    "delta_direction": "up",
                },
            ),
            ToolCall(
                "chart",
                {
                    "chart_type": "bar",
                    "x_label": "Speakers",
                    "y_label": "Speaking Time (%)",
                    "series": [
                        {
                            "name": "Time",
                            "points": [
                                {"x": "Speaker 1", "y": 42},
                                {"x": "Speaker 2", "y": 35},
                                {"x": "Speaker 3", "y": 23},
                            ],
                        }
                    ],
                },
            ),
        ]

    def chat_json(
        self, system: str, messages: list[dict[str, str]], schema: type
    ) -> dict[str, Any]:
        """Return canned JSON (JSON-mode fallback).

        Args:
            system: System prompt (ignored for canned responses).
            messages: Conversation history (ignored for canned responses).
            schema: Pydantic schema (ignored for canned responses).

        Returns:
            Pre-scripted JSON object matching the expected schema shape.
        """
        # Canned JSON response
        return {
            "tool_name": "text",
            "arguments": {
                "markdown": "This is a canned response for JSON-mode testing.",
            },
        }


@pytest.fixture
def fake_llm_client() -> FakeLLMClient:
    """Provide a FakeLLMClient instance for tests.

    Returns:
        A new FakeLLMClient (function-scoped, fresh for each test).
    """
    return FakeLLMClient()


# ============================================================================
# Database Fixture (SQLite for fast, isolated tests)
# ============================================================================


@pytest.fixture(scope="function")
def db_session() -> Session:
    """Provide a database session for tests (SQLite in-memory, rolled back after).

    Why SQLite in-memory:
    - Fast (no I/O).
    - Isolated (fresh DB per test function).
    - Transactions rolled back automatically (no cleanup needed).
    - Perfect for unit tests; integration tests use compose DB.

    Yields:
        An open SQLAlchemy Session. After the test, the transaction is rolled
        back and the session is closed.
    """
    # Create an in-memory SQLite engine
    engine = create_engine("sqlite:///:memory:")

    # Create all tables
    Base.metadata.create_all(engine)

    # Create a session factory
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    # pgvector is not available in SQLite, so if any test tries to insert
    # a Vector column, it will fail — that's intentional (use compose DB
    # for RAG tests). For schema/ORM tests, this is fine.

    yield session

    # Rollback and close after test
    session.rollback()
    session.close()


# ============================================================================
# pgvector Database Fixture (real Postgres for RAG / service tests)
# ============================================================================


@pytest.fixture()
def pg_session() -> Session:
    """Yield a Session bound to a live pgvector DB, or skip if none is reachable.

    Everything runs inside a transaction rolled back on teardown, so no test data
    persists. Connects to TEST_DATABASE_URL, falling back to config.database_url.
    RAG and service tests that touch the VECTOR column need this (pgvector cannot
    run on the SQLite db_session fixture).

    Yields:
        An open SQLAlchemy Session against Postgres+pgvector.
    """
    url = os.environ.get("TEST_DATABASE_URL", get_settings().database_url)
    engine = create_engine(url)
    try:
        connection = engine.connect()
    except Exception as exc:  # noqa: BLE001 — any connect error means "no DB here"
        pytest.skip(f"No pgvector database reachable at {url}: {exc}")

    transaction = connection.begin()
    try:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    except Exception as exc:  # noqa: BLE001 — server without pgvector is unusable
        transaction.rollback()
        connection.close()
        pytest.skip(f"pgvector extension unavailable: {exc}")

    Base.metadata.create_all(bind=connection)
    session = sessionmaker(bind=connection)()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()  # undo everything, including CREATE TABLE
        connection.close()
