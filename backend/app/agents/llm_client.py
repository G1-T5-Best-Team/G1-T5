"""
llm_client.py — thin Ollama wrapper: native tool calling + JSON-mode fallback.

Purpose:
    The only file that talks to Ollama for chat. Three modes so the LLM model can
    be swapped freely: chat_with_tools for models with native tool calling,
    chat_json as a fallback for models without it (e.g. Gemma), and chat_text for
    Agent 2's plain narration. FakeLLMClient in tests/conftest.py mirrors this
    interface; unit tests never hit real Ollama.

Public interface:
    1. ToolCall                                     — one tool invocation the LLM requested.
    2. LLMResponseError                             — raised on Ollama/parse failure.
    3. LLMClient.chat_with_tools(system, messages, tools) -> list[ToolCall]
    4. LLMClient.chat_json(system, messages, schema) -> dict
    5. LLMClient.chat_text(system, messages) -> str  — plain completion (Agent 2).

Consumes:  system prompt, message history, Ollama tool definitions
Produces:  ToolCalls / parsed JSON dict / plain text
Used by:   agents/agent1_analyst.py, agents/agent2_narrator.py, scripts/smoke_llm.py
Depends on: config.py (ollama_host, ollama_model), ollama

Owner: HyperPacket
"""

import json
import time
from dataclasses import dataclass
from typing import Any

import ollama

from app.config import get_settings


@dataclass(frozen=True)
class ToolCall:
    """One tool invocation requested by the LLM.

    Attributes:
        name: Tool name (must exist in tools/registry.py).
        arguments: Raw arguments as produced by the model (unvalidated).
    """

    name: str
    arguments: dict[str, Any]


class LLMResponseError(Exception):
    """Raised when Ollama errors or returns content that cannot be parsed."""


def _build_messages(system: str, messages: list[dict[str, str]]) -> list[dict[str, str]]:
    """Prepend the system prompt to the chat history.

    Args:
        system: System prompt.
        messages: Conversation history in Ollama message format.

    Returns:
        Messages with a leading {"role": "system", ...} entry.
    """
    return [{"role": "system", "content": system}, *messages]


class LLMClient:
    """Ollama chat wrapper; the single LLM entry point for both agents."""

    def __init__(self, model: str | None = None, host: str | None = None) -> None:
        """Create a client bound to a model and host.

        Args:
            model: Ollama chat model; defaults to config.ollama_model.
            host: Ollama base URL; defaults to config.ollama_host.
        """
        settings = get_settings()
        self._model = model or settings.ollama_model
        self._client = ollama.Client(host=host or settings.ollama_host)

    def _chat(self, **kwargs: Any) -> Any:
        """Call Ollama chat, retrying once on a transient server-side (5xx) error.

        Args:
            kwargs: Passed through to ollama.Client.chat (messages, tools, format).

        Returns:
            The Ollama chat response.

        Raises:
            ollama.ResponseError: On client errors, or if the retry also fails.
        """
        # Low temperature: tool-calling must be consistent, not creative —
        # at default temperature the model sometimes answers in prose instead
        # of calling tools.
        kwargs.setdefault("options", {"temperature": 0.2})
        try:
            return self._client.chat(model=self._model, **kwargs)
        except ollama.ResponseError as exc:
            # ponytail: one retry on 5xx only — the cloud endpoint 500s
            # intermittently; anything smarter (backoff, jitter) can wait.
            if getattr(exc, "status_code", 0) < 500:
                raise
            time.sleep(2)
            return self._client.chat(model=self._model, **kwargs)

    def chat_with_tools(
        self, system: str, messages: list[dict[str, str]], tools: list[dict[str, Any]]
    ) -> list[ToolCall]:
        """Run a chat turn where the model may call tools.

        Args:
            system: System prompt (skill file + instructions).
            messages: Chat history, Ollama message format.
            tools: Tool definitions from tools/registry.to_ollama_tools().

        Returns:
            The tool calls the model made (possibly empty).

        Raises:
            LLMResponseError: If Ollama returns an error.
        """
        try:
            response = self._chat(messages=_build_messages(system, messages), tools=tools)
        except ollama.ResponseError as exc:
            raise LLMResponseError(f"Ollama chat (tools) failed: {exc}") from exc

        calls = response.message.tool_calls or []
        return [ToolCall(name=call.function.name, arguments=dict(call.function.arguments)) for call in calls]

    def chat_json(
        self, system: str, messages: list[dict[str, str]], schema: dict[str, Any]
    ) -> dict[str, Any]:
        """Fallback for models without tool calling: ask for strict JSON and parse it.

        Args:
            system: System prompt.
            messages: Chat history.
            schema: JSON schema the response must satisfy (passed to Ollama's
                structured-output `format`; falls back to plain JSON mode if empty).

        Returns:
            The parsed JSON object.

        Raises:
            LLMResponseError: If Ollama errors or the reply is not valid JSON.
        """
        try:
            response = self._chat(
                messages=_build_messages(system, messages), format=schema or "json"
            )
        except ollama.ResponseError as exc:
            raise LLMResponseError(f"Ollama chat (json) failed: {exc}") from exc

        try:
            return json.loads(response.message.content or "")
        except json.JSONDecodeError as exc:
            raise LLMResponseError(f"Model did not return valid JSON: {exc}") from exc

    def chat_text(self, system: str, messages: list[dict[str, str]]) -> str:
        """Plain text completion (used by Agent 2 for narration/answers).

        Args:
            system: System prompt.
            messages: Chat history.

        Returns:
            The model's text reply (empty string if the model returned no content).

        Raises:
            LLMResponseError: If Ollama returns an error.
        """
        try:
            response = self._chat(messages=_build_messages(system, messages))
        except ollama.ResponseError as exc:
            raise LLMResponseError(f"Ollama chat (text) failed: {exc}") from exc
        return response.message.content or ""
