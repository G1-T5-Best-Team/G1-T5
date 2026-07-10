"""
test_agent1.py — Agent 1 turns tool calls into validated blocks; degrades on failure.

Purpose:
    Drives analyze() with fake/stub LLM clients (never live Ollama) to check:
    (1) valid tool calls become validated Block envelopes with citations,
    (2) an invalid tool call is retried once and, if still invalid, degrades to a
        text block (the frozen failure rule),
    (3) a valid correction on the retry is used.

    SKIPS until Rahaf's tools/builders.py, tools/registry.py and
    agents/skill_loader.py are implemented (they are NotImplementedError stubs at
    the time of writing); the guard auto-activates the tests once they land.

Owner: HyperPacket
"""

import pytest

from app.agents import agent1_analyst, skill_loader
from app.agents.llm_client import ToolCall
from app.rag.retriever import RetrievedChunk
from app.tools import builders, registry


def _teammates_ready() -> bool:
    """Return True once builders/registry/skill_loader are implemented (not stubs).

    Returns:
        False if any dependency still raises NotImplementedError.
    """
    try:
        skill_loader.load()
        registry.to_ollama_tools()
        builders.build_block("text", {"markdown": "probe"})
    except NotImplementedError:
        return False
    except Exception:  # noqa: BLE001 — implemented but unhappy with probe args = "ready"
        return True
    return True


pytestmark = pytest.mark.skipif(
    not _teammates_ready(),
    reason="pending Rahaf's tools/builders, tools/registry, agents/skill_loader",
)

_CHUNKS = [RetrievedChunk(meeting_id=1, chunk_id=2, content="Speaker 1: talk.", score=0.9)]


class _StubClient:
    """LLM client returning pre-scripted tool-call batches, one per chat turn."""

    def __init__(self, batches: list[list[ToolCall]]):
        self._batches = batches
        self.turns = 0

    def chat_with_tools(self, system, messages, tools) -> list[ToolCall]:
        """Return the next scripted batch (repeats the last one if exhausted)."""
        batch = self._batches[min(self.turns, len(self._batches) - 1)]
        self.turns += 1
        return batch


def test_valid_tool_calls_become_blocks(fake_llm_client):
    """The canned FakeLLMClient (metric + chart) yields two validated blocks with citations."""
    blocks = agent1_analyst.analyze("dashboard", _CHUNKS, client=fake_llm_client)

    assert [b.type for b in blocks] == ["metric", "chart"]
    assert blocks[0].citations[0].meeting_id == 1
    assert blocks[0].citations[0].chunk_id == 2


def test_invalid_call_degrades_to_text_block():
    """An invalid tool call that stays invalid on retry degrades to a text block."""
    invalid = [ToolCall("metric", {})]  # missing required value/label
    client = _StubClient([invalid, invalid])

    blocks = agent1_analyst.analyze("dashboard", _CHUNKS, client=client)

    assert len(blocks) == 1
    assert blocks[0].type == "text"
    assert client.turns == 2  # original call + one retry


def test_valid_correction_on_retry_is_used():
    """A corrected tool call on the retry turn produces the intended block type."""
    invalid = [ToolCall("metric", {})]
    corrected = [ToolCall("metric", {"value": "42%", "label": "Talk time"})]
    client = _StubClient([invalid, corrected])

    blocks = agent1_analyst.analyze("dashboard", _CHUNKS, client=client)

    assert len(blocks) == 1
    assert blocks[0].type == "metric"
