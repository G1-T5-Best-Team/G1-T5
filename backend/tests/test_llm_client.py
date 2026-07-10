"""
test_llm_client.py — LLMClient maps Ollama responses without touching live Ollama.

Purpose:
    Replaces the ollama.Client used inside LLMClient with a fake whose .chat()
    returns canned response objects, then asserts the three modes
    (chat_with_tools / chat_json / chat_text) map results correctly and that bad
    JSON raises LLMResponseError. Never contacts a real Ollama server.

Owner: HyperPacket
"""

from types import SimpleNamespace

import pytest

from app.agents import llm_client
from app.agents.llm_client import LLMClient, LLMResponseError


def _message(content: str = "", tool_calls=None) -> SimpleNamespace:
    """Build a fake Ollama message object.

    Args:
        content: The message content.
        tool_calls: Optional list of fake tool-call objects.

    Returns:
        An object exposing .content and .tool_calls.
    """
    return SimpleNamespace(content=content, tool_calls=tool_calls)


def _tool_call(name: str, arguments: dict) -> SimpleNamespace:
    """Build a fake Ollama tool-call object (.function.name/.function.arguments)."""
    return SimpleNamespace(function=SimpleNamespace(name=name, arguments=arguments))


class _FakeOllamaClient:
    """Fake ollama.Client capturing the last chat() kwargs and returning a canned reply."""

    def __init__(self, reply_message: SimpleNamespace):
        self._reply = reply_message
        self.last_kwargs: dict = {}

    def chat(self, **kwargs):
        """Record kwargs and return a canned ChatResponse-like object."""
        self.last_kwargs = kwargs
        return SimpleNamespace(message=self._reply)


@pytest.fixture()
def patched_client(monkeypatch):
    """Return a factory that builds an LLMClient wired to a fake Ollama client."""

    def _make(reply_message: SimpleNamespace) -> tuple[LLMClient, _FakeOllamaClient]:
        fake = _FakeOllamaClient(reply_message)
        monkeypatch.setattr(llm_client.ollama, "Client", lambda host: fake)
        return LLMClient(model="test-model", host="http://fake"), fake

    return _make


def test_chat_with_tools_maps_tool_calls(patched_client):
    """Ollama tool calls become llm_client.ToolCall(name, arguments)."""
    reply = _message(tool_calls=[_tool_call("metric", {"value": "42%", "label": "Talk time"})])
    client, fake = patched_client(reply)

    calls = client.chat_with_tools("sys", [{"role": "user", "content": "hi"}], tools=[{"t": 1}])

    assert len(calls) == 1
    assert calls[0].name == "metric"
    assert calls[0].arguments == {"value": "42%", "label": "Talk time"}
    # System prompt is prepended to the message history.
    assert fake.last_kwargs["messages"][0] == {"role": "system", "content": "sys"}


def test_chat_with_tools_handles_no_calls(patched_client):
    """A reply with no tool calls yields an empty list, not an error."""
    client, _ = patched_client(_message(tool_calls=None))
    assert client.chat_with_tools("sys", [], tools=[]) == []


def test_chat_json_parses_object(patched_client):
    """chat_json parses the JSON body into a dict."""
    client, _ = patched_client(_message(content='{"answer": 7}'))
    assert client.chat_json("sys", [], schema={}) == {"answer": 7}


def test_chat_json_raises_on_bad_json(patched_client):
    """Invalid JSON raises LLMResponseError instead of leaking a JSONDecodeError."""
    client, _ = patched_client(_message(content="not json"))
    with pytest.raises(LLMResponseError):
        client.chat_json("sys", [], schema={})


def test_chat_text_returns_content(patched_client):
    """chat_text returns the message content (empty string when None)."""
    client, _ = patched_client(_message(content="hello world"))
    assert client.chat_text("sys", []) == "hello world"
    client_empty, _ = patched_client(_message(content=None))
    assert client_empty.chat_text("sys", []) == ""
