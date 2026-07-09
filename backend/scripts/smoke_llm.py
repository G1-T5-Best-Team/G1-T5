"""
smoke_llm.py — manual smoke test: one real Ollama tool-call round trip.

Purpose:
    Proves the chosen OLLAMA_MODEL actually supports tool calling before any
    agent code is written (plan.md §7 risk 1). Tries native tool calling first;
    if the model returns no tool call, tries JSON mode (the llm_client
    fallback path) so we know which mode Agent 1 must use.
    Run manually with Ollama up:  backend/.venv/bin/python backend/scripts/smoke_llm.py
    Never runs in unit tests (unit tests use FakeLLMClient).

Public interface:
    1. main() — runs both probes, prints a verdict, exits nonzero if neither works.

Consumes:  OLLAMA_HOST / OLLAMA_MODEL env vars (defaults match app.config)
Produces:  stdout report + exit code (0 = at least one mode works)
Used by:   humans (manual check)
Depends on: ollama

Owner: HyperPacket
"""

import json
import os
import sys

import ollama

OLLAMA_HOST: str = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL: str = os.environ.get("OLLAMA_MODEL", "gemma4:31b-cloud")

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


def probe_native_tools(client: ollama.Client) -> bool:
    """Ask the model to call create_metric via native tool calling.

    Args:
        client: Connected Ollama client.

    Returns:
        True if the model returned a create_metric tool call with arguments.
    """
    response = client.chat(
        model=OLLAMA_MODEL,
        messages=[{"role": "user", "content": PROMPT}],
        tools=[METRIC_TOOL],
    )
    calls = response.message.tool_calls or []
    for call in calls:
        print(f"  native tool call: {call.function.name}({dict(call.function.arguments)})")
    return any(c.function.name == "create_metric" for c in calls)


def probe_json_mode(client: ollama.Client) -> bool:
    """Ask the model for a strict-JSON metric object (the fallback path).

    Args:
        client: Connected Ollama client.

    Returns:
        True if the reply parses as JSON containing 'value' and 'label'.
    """
    response = client.chat(
        model=OLLAMA_MODEL,
        messages=[
            {
                "role": "user",
                "content": PROMPT
                + " Reply with ONLY a JSON object: "
                + '{"value": number, "unit": string, "label": string}',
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


def main() -> None:
    """Run both probes against real Ollama and print the verdict."""
    print(f"model: {OLLAMA_MODEL} @ {OLLAMA_HOST}")
    client = ollama.Client(host=OLLAMA_HOST)

    native = probe_native_tools(client)
    print(f"native tool calling: {'WORKS' if native else 'no tool call returned'}")

    json_ok = probe_json_mode(client)
    print(f"json fallback mode:  {'WORKS' if json_ok else 'FAILED'}")

    if native:
        print("verdict: use chat_with_tools (native) in llm_client.py")
    elif json_ok:
        print("verdict: use chat_json fallback in llm_client.py (no native tools)")
    else:
        print("verdict: model unusable for Agent 1 — pick another model")
        sys.exit(1)


if __name__ == "__main__":
    main()
