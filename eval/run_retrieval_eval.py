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


def main() -> None:
    """Evaluate retrieval precision@1/@k over the eval set and print results."""
    raise NotImplementedError


if __name__ == "__main__":
    main()
