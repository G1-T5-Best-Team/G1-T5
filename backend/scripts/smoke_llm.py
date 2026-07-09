"""
smoke_llm.py — manual smoke test: one real Ollama tool-call round trip.

Purpose:
    Proves the chosen OLLAMA_MODEL actually supports tool calling before any
    agent code is written (plan.md §7 risk 1). Run manually with Ollama up:
    `python backend/scripts/smoke_llm.py`. Never runs in unit tests.
    Implemented in the "Docker + environment" bootstrap step; later extended
    into a full Agent 1 end-to-end check.

Public interface:
    1. main() — sends one tool-equipped prompt, prints the returned tool call.

Consumes:  OLLAMA_HOST / OLLAMA_MODEL env vars
Produces:  stdout report; nonzero exit if no tool call comes back
Used by:   humans (manual check)
Depends on: ollama

Owner: HyperPacket
"""


def main() -> None:
    """Run one scripted tool-call round trip against real Ollama and report."""
    raise NotImplementedError


if __name__ == "__main__":
    main()
