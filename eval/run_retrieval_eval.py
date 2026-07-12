"""
run_retrieval_eval.py — measures retrieval precision@1/@k against eval_set.jsonl.

Purpose:
    For each (question, correct meeting_id+chunk_id) pair, calls
    rag.retriever.retrieve and checks whether the correct chunk is the top hit
    (precision@1) or in the top k (precision@k), with a per-question-type
    breakdown. Exits nonzero below the agreed precision@1 threshold.

Public interface:
    1. main() — prints the metrics table; nonzero exit under threshold.

Consumes:  eval/eval_set.jsonl
Produces:  stdout metrics table + exit code
Used by:   humans (manual eval run), tuning loop
Depends on: backend rag/retriever.py

Owner: ranoomalkaabneh-ui
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

from app.rag.retriever import retrieve 

TOP_K = 5
PRECISION_AT_1_THRESHOLD = 0.8
EVAL_SET_PATH = Path(__file__).parent.parent / "eval_set.jsonl"


def load_eval_set(eval_set_path: Path) -> list[dict]:
    """Load the eval set from a JSONL file."""
    with eval_set_path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

def main() -> None:
    """Evaluate retrieval precision@1/@k over the eval set and print results."""
    examples = load_eval_set(EVAL_SET_PATH)

    total = len(examples)
    hit_at_1 = 0
    hit_at_k = 0

    breakdown: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "p1": 0, "pk": 0}
    )

    for example in examples:
        results = retrieve(
            query=example["question"],
            top_k=TOP_K,
        )

        category = example.get("notes", "other")
        breakdown[category]["total"] += 1

        if results:
            first = results[0]

            if (
                first.meeting_id == example["meeting_id"]
                and first.chunk_id == example["chunk_id"]
            ):
                hit_at_1 += 1
                breakdown[category]["p1"] += 1

        if any(
            r.meeting_id == example["meeting_id"]
            and r.chunk_id == example["chunk_id"]
            for r in results
        ):
            hit_at_k += 1
            breakdown[category]["pk"] += 1

    precision_at_1 = hit_at_1 / total if total else 0
    precision_at_k = hit_at_k / total if total else 0

    print("\n========== Retrieval Evaluation ==========")
    print(f"Precision@1 : {precision_at_1:.2%}")
    print(f"Precision@{TOP_K}: {precision_at_k:.2%}")

    print("\nBreakdown")
    print("-" * 55)
    print(f"{'Type':20}{'Total':>8}{'P@1':>12}{f'P@{TOP_K}':>12}")

    for category, stats in breakdown.items():
        total_type = stats["total"]

        p1 = stats["p1"] / total_type if total_type else 0
        pk = stats["pk"] / total_type if total_type else 0

        print(
            f"{category:20}"
            f"{total_type:>8}"
            f"{p1:>12.2%}"
            f"{pk:>12.2%}"
        )

    if precision_at_1 < PRECISION_AT_1_THRESHOLD:
        sys.exit(1)

    sys.exit(0)

if __name__ == "__main__":
    main()
