"""
llm_client.py — thin Ollama wrapper: native tool calling + JSON-mode fallback.

Purpose:
    The only file that talks to Ollama for chat. Two modes so the LLM model can
    be swapped freely: chat_with_tools for models with native tool calling,
    chat_json as fallback for models without (e.g. Gemma — plan.md §7 risk 1).
    FakeLLMClient in tests/conftest.py mirrors this interface; unit tests never
    hit real Ollama.

Public interface:
    1. ToolCall                                     — one tool invocation the LLM requested.
    2. LLMClient.chat_with_tools(system, messages, tools) -> list[ToolCall]
    3. LLMClient.chat_json(system, messages, schema) -> dict
    4. LLMClient.chat_text(system, messages) -> str  — plain completion (Agent 2).

Consumes:  system prompt, message history, Ollama tool definitions
Produces:  ToolCalls / parsed JSON dict / plain text
Used by:   agents/agent1_analyst.py, agents/agent2_narrator.py, scripts/smoke_llm.py
Depends on: config.py (OLLAMA_HOST, OLLAMA_MODEL), ollama

Owner: HyperPacket
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ToolCall:
    """One tool invocation requested by the LLM.

    Attributes:
        name: Tool name (must exist in tools/registry.py).
        arguments: Raw arguments as produced by the model (unvalidated).
    """

    name: str
    arguments: dict[str, Any]


class LLMClient:
    """Ollama chat wrapper; the single LLM entry point for both agents."""

    def chat_with_tools(
        self, system: str, messages: list[dict[str, str]], tools: list[dict[str, Any]]
    ) -> list[ToolCall]:
        """Run a chat turn where the model may call tools.

        Args:
            system: System prompt (skill file + instructions).
            messages: Chat history, OpenAI/Ollama message format.
            tools: Tool definitions from tools/registry.to_ollama_tools().

        Returns:
            The tool calls the model made (possibly empty).
        """
        raise NotImplementedError

    def chat_json(
        self, system: str, messages: list[dict[str, str]], schema: dict[str, Any]
    ) -> dict[str, Any]:
        """Fallback for models without tool calling: ask for strict JSON and parse it.

        Args:
            system: System prompt.
            messages: Chat history.
            schema: JSON schema the response must satisfy.

        Returns:
            The parsed JSON object.
        """
        raise NotImplementedError

    def chat_text(self, system: str, messages: list[dict[str, str]]) -> str:
        """Plain text completion (used by Agent 2 for narration/answers).

        Args:
            system: System prompt.
            messages: Chat history.

        Returns:
            The model's text reply.
        """
        raise NotImplementedError
