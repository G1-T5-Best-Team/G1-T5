
"""
test_agent2_narrator.py — unit tests for grounded Agent 2 narration.

Purpose:
    1. Verify dashboard narration uses retrieved evidence and blocks.
    2. Verify chat answers use the supplied question and evidence.
    3. Verify citations are returned and duplicate sources are removed.
    4. Verify missing context returns a safe fallback without calling the LLM.
    5. Verify invalid modes and missing chat questions are rejected.

Consumes:
    app.agents.agent2_narrator, FakeLLMClient, RetrievedChunk, and Block models.

Produces:
    Pytest assertions for Agent 2 behavior.

Depends on:
    pytest, tests/conftest.py, app.agents.agent2_narrator

Owner: RahafALmanaseer
"""

from typing import Any

import pytest

import app.agents.agent2_narrator as narrator_module
from app.agents.agent2_narrator import (
    NO_CONTEXT_MESSAGE,
    NarrationResult,
    narrate,
)
from app.rag.retriever import RetrievedChunk
from app.tools.builders import build_block


def _attach_chat_text(
    fake_llm_client: Any,
    monkeypatch: pytest.MonkeyPatch,
    response: str,
) -> list[dict[str, Any]]:
    """Attach chat_text behavior to the bootstrap FakeLLMClient.

    Args:
        fake_llm_client: FakeLLMClient fixture from tests/conftest.py.
        monkeypatch: Pytest monkeypatch fixture.
        response: Text the fake client should return.

    Returns:
        Mutable call records captured from chat_text.
    """
    calls: list[dict[str, Any]] = []

    def fake_chat_text(
        system: str,
        messages: list[dict[str, str]],
    ) -> str:
        """Return a canned response and record prompt arguments.

        Args:
            system: System prompt passed to Agent 2.
            messages: User messages passed to Agent 2.

        Returns:
            The configured canned response.
        """
        calls.append(
            {
                "system": system,
                "messages": messages,
            }
        )
        return response

    monkeypatch.setattr(
        fake_llm_client,
        "chat_text",
        fake_chat_text,
        raising=False,
    )
    monkeypatch.setattr(
        narrator_module,
        "_LLM_CLIENT",
        fake_llm_client,
    )

    return calls


def test_dashboard_narration_returns_text_and_citations(
    fake_llm_client: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify dashboard mode returns generated text and source citations."""
    calls = _attach_chat_text(
        fake_llm_client=fake_llm_client,
        monkeypatch=monkeypatch,
        response="Sara had the highest speaking time at 42%.",
    )

    chunks = [
        RetrievedChunk(
            meeting_id=1,
            chunk_id=10,
            content="Sara spoke for 42 percent of the meeting.",
            score=0.95,
        )
    ]
    blocks = [
        build_block(
            tool_name="metric",
            raw_args={
                "value": 42,
                "unit": "%",
                "label": "Sara speaking time",
                "delta": None,
                "delta_direction": None,
            },
        )
    ]

    result = narrate(
        mode="dashboard",
        chunks=chunks,
        blocks=blocks,
    )

    assert isinstance(result, NarrationResult)
    assert result.text == "Sara had the highest speaking time at 42%."
    assert result.citations == [
        {
            "meeting_id": 1,
            "chunk_id": 10,
        }
    ]
    assert len(calls) == 1
    assert "dashboard" in calls[0]["system"].lower()
    assert "Sara spoke for 42 percent" in calls[0]["messages"][0]["content"]


def test_chat_narration_includes_question_and_evidence(
    fake_llm_client: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify chat mode sends the question and evidence to the LLM."""
    calls = _attach_chat_text(
        fake_llm_client=fake_llm_client,
        monkeypatch=monkeypatch,
        response="Sara is responsible for preparing the report.",
    )

    chunks = [
        RetrievedChunk(
            meeting_id=2,
            chunk_id=15,
            content="Sara: I will prepare the final report by Monday.",
            score=0.91,
        )
    ]

    result = narrate(
        mode="chat",
        chunks=chunks,
        blocks=[],
        question="Who will prepare the final report?",
    )

    assert result.text == "Sara is responsible for preparing the report."
    assert result.citations == [
        {
            "meeting_id": 2,
            "chunk_id": 15,
        }
    ]

    prompt_content = calls[0]["messages"][0]["content"]
    system_prompt = calls[0]["system"].lower()

    assert "Who will prepare the final report?" in prompt_content
    assert "Sara: I will prepare the final report" in prompt_content
    assert "question-answering" in system_prompt
    assert "supplied transcript evidence" in system_prompt


def test_narrate_removes_duplicate_citations(
    fake_llm_client: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify duplicate meeting and chunk references appear only once."""
    _attach_chat_text(
        fake_llm_client=fake_llm_client,
        monkeypatch=monkeypatch,
        response="The deadline is Monday.",
    )

    chunks = [
        RetrievedChunk(
            meeting_id=3,
            chunk_id=20,
            content="The report is due Monday.",
            score=0.95,
        ),
        RetrievedChunk(
            meeting_id=3,
            chunk_id=20,
            content="The report is due Monday.",
            score=0.90,
        ),
    ]

    result = narrate(
        mode="chat",
        chunks=chunks,
        blocks=[],
        question="When is the report due?",
    )

    assert result.citations == [
        {
            "meeting_id": 3,
            "chunk_id": 20,
        }
    ]


def test_narrate_without_chunks_returns_safe_fallback(
    fake_llm_client: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify missing evidence returns a fallback without calling the LLM."""
    calls = _attach_chat_text(
        fake_llm_client=fake_llm_client,
        monkeypatch=monkeypatch,
        response="This response must not be used.",
    )

    result = narrate(
        mode="chat",
        chunks=[],
        blocks=[],
        question="Who owns the task?",
    )

    assert result.text == NO_CONTEXT_MESSAGE
    assert result.citations == []
    assert calls == []


def test_narrate_replaces_empty_llm_response(
    fake_llm_client: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify an empty LLM response is replaced with the safe fallback."""
    _attach_chat_text(
        fake_llm_client=fake_llm_client,
        monkeypatch=monkeypatch,
        response="   ",
    )

    result = narrate(
        mode="chat",
        chunks=[
            RetrievedChunk(
                meeting_id=4,
                chunk_id=30,
                content="The retrieved evidence is incomplete.",
                score=0.60,
            )
        ],
        blocks=[],
        question="What was decided?",
    )

    assert result.text == NO_CONTEXT_MESSAGE


def test_chat_mode_requires_question() -> None:
    """Verify chat mode rejects a missing question."""
    with pytest.raises(ValueError) as exc_info:
        narrate(
            mode="chat",
            chunks=[],
            blocks=[],
            question=None,
        )

    assert "question" in str(exc_info.value).lower()


def test_chat_mode_rejects_blank_question() -> None:
    """Verify chat mode rejects a whitespace-only question."""
    with pytest.raises(ValueError) as exc_info:
        narrate(
            mode="chat",
            chunks=[],
            blocks=[],
            question="   ",
        )

    assert "question" in str(exc_info.value).lower()


def test_narrate_rejects_unknown_mode() -> None:
    """Verify an unsupported narrator mode is rejected."""
    with pytest.raises(ValueError) as exc_info:
        narrate(
            mode="email",  # type: ignore[arg-type]
            chunks=[],
            blocks=[],
        )

    assert "mode" in str(exc_info.value).lower()
