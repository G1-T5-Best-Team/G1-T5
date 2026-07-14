
"""
agent2_narrator.py — Agent 2: writes the human-readable, cited text.

Purpose:
    Dashboard mode writes concise insight text for Agent 1's visualization
    blocks. Chat mode writes a direct answer grounded only in retrieved meeting
    chunks. The narrator never guesses when the retrieved evidence is missing
    and returns the meeting and chunk IDs used as citations.

Public interface:
    1. NarrationResult                              — text plus source citations.
    2. narrate(mode, chunks, blocks, question=None) — narration or chat answer.

Consumes:
    RetrievedChunk objects, Agent 1 Block objects, and an optional chat question.

Produces:
    NarrationResult containing grounded text and citation dictionaries.

Used by:
    services/dashboard_service.py, services/chat_service.py

Depends on:
    agents/llm_client.py, rag/retriever.py

Owner: RahafALmanaseer
"""

from dataclasses import dataclass
from typing import Any, Literal

from app.agents.llm_client import LLMClient
from app.rag.retriever import RetrievedChunk


DASHBOARD_SYSTEM_PROMPT = """
You are Agent 2, the meeting insight narrator.

Write a concise executive insight based only on the supplied transcript
evidence and visualization blocks.

Rules:
1. Use only information explicitly supported by the transcript evidence.
2. Do not invent people, values, dates, decisions, comparisons, or causes.
3. Explain the most important meaning of the visualization blocks.
4. Keep the response concise and suitable for an executive dashboard.
5. If the evidence is insufficient, clearly say that the available meeting
   context is insufficient.
6. Write plain prose only — no markdown formatting, no headings, no bullet
   lists, no asterisks.
7. Maximum 2-3 short sentences.
""".strip()


CHAT_SYSTEM_PROMPT = """
You are Agent 2, a grounded meeting question-answering assistant.

Answer the user's question using only the supplied transcript evidence.

Rules:
1. Every factual claim must be supported by the supplied evidence.
2. Do not use outside knowledge or guess missing information.
3. Give a direct and concise answer.
4. If the evidence does not contain the answer, clearly say that the retrieved
   meeting context does not contain enough information.
5. Do not invent participants, actions, dates, owners, decisions, or numbers.
""".strip()


NO_CONTEXT_MESSAGE = (
    "The retrieved meeting context does not contain enough information "
    "to produce a grounded answer."
)


@dataclass(frozen=True)
class NarrationResult:
    """Agent 2 output.

    Attributes:
        text: The narration for a dashboard or the answer for a chat question.
        citations: Meeting and chunk identifiers supporting the response.
    """

    text: str
    citations: list[dict[str, int]]


_LLM_CLIENT = LLMClient()


def narrate(
    mode: Literal["dashboard", "chat"],
    chunks: list[RetrievedChunk],
    blocks: list[Any],
    question: str | None = None,
) -> NarrationResult:
    """Write grounded dashboard narration or a cited chat answer.

    Args:
        mode: Either "dashboard" or "chat".
        chunks: Retrieved transcript context and the only allowed evidence.
        blocks: Agent 1's structured visualization blocks.
        question: User question; required in chat mode.

    Returns:
        A NarrationResult containing generated text and source citations.

    Raises:
        ValueError: If mode is unsupported or chat mode has no question.
    """
    _validate_request(mode=mode, question=question)

    if not chunks:
        return NarrationResult(
            text=NO_CONTEXT_MESSAGE,
            citations=[],
        )

    citations = _build_citations(chunks)

    if mode == "dashboard":
        messages = _build_dashboard_messages(
            chunks=chunks,
            blocks=blocks,
        )
        system_prompt = DASHBOARD_SYSTEM_PROMPT
    else:
        messages = _build_chat_messages(
            chunks=chunks,
            blocks=blocks,
            question=question or "",
        )
        system_prompt = CHAT_SYSTEM_PROMPT

    text = _LLM_CLIENT.chat_text(
        system=system_prompt,
        messages=messages,
    ).strip()

    if not text:
        text = NO_CONTEXT_MESSAGE

    return NarrationResult(
        text=text,
        citations=citations,
    )


def _validate_request(
    mode: str,
    question: str | None,
) -> None:
    """Validate narrator input arguments.

    Args:
        mode: Requested narrator mode.
        question: Optional chat question.

    Raises:
        ValueError: If mode is invalid or chat mode has no usable question.
    """
    if mode not in {"dashboard", "chat"}:
        raise ValueError(
            "mode must be either 'dashboard' or 'chat'"
        )

    if mode == "chat" and not question:
        raise ValueError(
            "question is required in chat mode"
        )

    if mode == "chat" and question is not None and not question.strip():
        raise ValueError(
            "question must not be empty in chat mode"
        )


def _build_dashboard_messages(
    chunks: list[RetrievedChunk],
    blocks: list[Any],
) -> list[dict[str, str]]:
    """Build the LLM messages used for dashboard narration.

    Args:
        chunks: Retrieved meeting evidence.
        blocks: Agent 1 visualization blocks.

    Returns:
        One user message containing evidence and serialized blocks.
    """
    evidence = _format_chunks(chunks)
    serialized_blocks = _format_blocks(blocks)

    content = (
        "Write a concise executive dashboard insight.\n\n"
        f"Transcript evidence:\n{evidence}\n\n"
        f"Visualization blocks:\n{serialized_blocks}"
    )

    return [
        {
            "role": "user",
            "content": content,
        }
    ]


def _build_chat_messages(
    chunks: list[RetrievedChunk],
    blocks: list[Any],
    question: str,
) -> list[dict[str, str]]:
    """Build the LLM messages used for a grounded chat answer.

    Args:
        chunks: Retrieved meeting evidence.
        blocks: Optional Agent 1 visualization blocks.
        question: User's chat question.

    Returns:
        One user message containing the question, evidence, and blocks.
    """
    evidence = _format_chunks(chunks)
    serialized_blocks = _format_blocks(blocks)

    content = (
        f"Question:\n{question}\n\n"
        f"Transcript evidence:\n{evidence}\n\n"
        f"Available visualization blocks:\n{serialized_blocks}"
    )

    return [
        {
            "role": "user",
            "content": content,
        }
    ]


def _format_chunks(chunks: list[RetrievedChunk]) -> str:
    """Format retrieved chunks for inclusion in an LLM prompt.

    Args:
        chunks: Retrieved meeting evidence.

    Returns:
        Evidence text with meeting and chunk identifiers.
    """
    formatted_chunks = [
        (
            f"[meeting_id={chunk.meeting_id}, chunk_id={chunk.chunk_id}]\n"
            f"{chunk.content}"
        )
        for chunk in chunks
    ]

    return "\n\n".join(formatted_chunks)


def _format_blocks(blocks: list[Any]) -> str:
    """Serialize Agent 1 blocks for inclusion in an LLM prompt.

    Args:
        blocks: Agent 1 visualization block objects.

    Returns:
        A readable representation of all supplied blocks.
    """
    if not blocks:
        return "No visualization blocks were provided."

    serialized_blocks: list[str] = []

    for block in blocks:
        if hasattr(block, "model_dump_json"):
            serialized_blocks.append(
                block.model_dump_json()
            )
        elif hasattr(block, "model_dump"):
            serialized_blocks.append(
                str(block.model_dump())
            )
        else:
            serialized_blocks.append(str(block))

    return "\n".join(serialized_blocks)


def _build_citations(
    chunks: list[RetrievedChunk],
) -> list[dict[str, int]]:
    """Build unique citations from retrieved chunks.

    Args:
        chunks: Retrieved meeting evidence.

    Returns:
        Unique meeting and chunk reference dictionaries in retrieval order.
    """
    citations: list[dict[str, int]] = []
    seen: set[tuple[int, int]] = set()

    for chunk in chunks:
        citation_key = (
            chunk.meeting_id,
            chunk.chunk_id,
        )

        if citation_key in seen:
            continue

        seen.add(citation_key)
        citations.append(
            {
                "meeting_id": chunk.meeting_id,
                "chunk_id": chunk.chunk_id,
            }
        )

    return citations
