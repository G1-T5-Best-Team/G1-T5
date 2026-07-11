"""
smoke_llm.py — manual end-to-end check: Ollama tool-calling + real Agent 1 runs.

Purpose:
    A human-run smoke test (never part of the unit suite, which uses
    FakeLLMClient). It (1) proves the configured OLLAMA_MODEL supports native
    tool calling, falling back to JSON mode; then (2) runs Agent 1 for real
    against a sample transcript in both dashboard and chat modes, printing the
    block types it produced. Step 2 needs the teammate modules
    (tools/registry, tools/builders, skill_loader) implemented; until then it
    reports that they are not ready instead of crashing.

    Run with Ollama up, from the repo root or backend/:
        backend/.venv/bin/python backend/scripts/smoke_llm.py

Public interface:
    1. main() — runs the probes and the two Agent 1 calls; exit 1 if no LLM mode works.

Consumes:  config (ollama_host/ollama_model), data/samples/*.txt
Produces:  stdout report + exit code
Used by:   humans (manual check)
Depends on: ollama, app.agents.*, app.rag.retriever

Owner: HyperPacket
"""

import sys
from pathlib import Path

import ollama

# Make `app` importable no matter the current working directory.
_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.agents import agent1_analyst  # noqa: E402
from app.agents.llm_client import LLMClient  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.rag.retriever import RetrievedChunk  # noqa: E402

_SAMPLE_TRANSCRIPT: Path = _BACKEND_DIR.parent / "data" / "samples" / "q3_kickoff.txt"
_CHAT_QUESTION: str = "What are the three key focus areas for Q3?"

PROMPT: str = (
    "The kickoff meeting lasted 45 minutes, 10 minutes shorter than last week. "
    "Record this as a metric."
)

METRIC_TOOL: dict = {
    "type": "function",
    "function": {
        "name": "create_metric",
        "description": "Record one headline number from the meeting.",
        "parameters": {
            "type": "object",
            "properties": {
                "value": {"type": "number", "description": "The headline number."},
                "unit": {"type": "string", "description": "Unit, e.g. 'minutes'."},
                "label": {"type": "string", "description": "What the number measures."},
            },
            "required": ["value", "label"],
        },
    },
}


def probe_native_tools(client: ollama.Client, model: str) -> bool:
    """Ask the model to call create_metric via native tool calling.

    Args:
        client: Connected Ollama client.
        model: Chat model name.

    Returns:
        True if the model returned a create_metric tool call.
    """
    response = client.chat(
        model=model, messages=[{"role": "user", "content": PROMPT}], tools=[METRIC_TOOL]
    )
    calls = response.message.tool_calls or []
    for call in calls:
        print(f"  native tool call: {call.function.name}({dict(call.function.arguments)})")
    return any(c.function.name == "create_metric" for c in calls)


def probe_json_mode(client: ollama.Client, model: str) -> bool:
    """Ask the model for a strict-JSON metric object (the fallback path).

    Args:
        client: Connected Ollama client.
        model: Chat model name.

    Returns:
        True if the reply parses as JSON containing 'value' and 'label'.
    """
    import json

    response = client.chat(
        model=model,
        messages=[
            {
                "role": "user",
                "content": PROMPT
                + ' Reply with ONLY a JSON object: {"value": number, "unit": string, "label": string}',
            }
        ],
        format="json",
    )
    try:
        obj = json.loads(response.message.content or "")
    except json.JSONDecodeError:
        return False
    print(f"  json mode reply: {obj}")
    return "value" in obj and "label" in obj


def _sample_chunks() -> list[RetrievedChunk]:
    """Build RetrievedChunks from the sample transcript (one per non-empty line).

    Returns:
        A short list of RetrievedChunk for Agent 1 to reason over.
    """
    lines = [ln.strip() for ln in _SAMPLE_TRANSCRIPT.read_text().splitlines() if ln.strip()]
    return [
        RetrievedChunk(meeting_id=1, chunk_id=index, content=line, score=1.0)
        for index, line in enumerate(lines)
    ]


def _run_agent1(mode: str, question: str | None) -> None:
    """Run Agent 1 in one mode and print the block types it produced.

    Args:
        mode: "dashboard" or "chat".
        question: User question (chat mode only).
    """
    chunks = _sample_chunks()
    blocks = agent1_analyst.analyze(mode, chunks, question=question, client=LLMClient())
    summary = ", ".join(f"{b.type}:{b.title}" for b in blocks) or "(no blocks)"
    print(f"  agent1 [{mode}] produced {len(blocks)} block(s): {summary}")


def main() -> None:
    """Run both probes and the two Agent 1 calls against real Ollama."""
    settings = get_settings()
    model, host = settings.ollama_model, settings.ollama_host
    print(f"model: {model} @ {host}")
    client = ollama.Client(host=host)

    native = probe_native_tools(client, model)
    print(f"native tool calling: {'WORKS' if native else 'no tool call returned'}")
    json_ok = probe_json_mode(client, model)
    print(f"json fallback mode:  {'WORKS' if json_ok else 'FAILED'}")

    if not native and not json_ok:
        print("verdict: model unusable for Agent 1 — pick another model")
        sys.exit(1)
    print("verdict: use chat_with_tools (native)" if native else "verdict: use chat_json fallback")

    print("\n-- Agent 1 end-to-end --")
    try:
        _run_agent1("dashboard", None)
        _run_agent1("chat", _CHAT_QUESTION)
    except NotImplementedError:
        print("  SKIPPED: teammate modules (registry/builders/skill_loader) not implemented yet.")


if __name__ == "__main__":
    main()
