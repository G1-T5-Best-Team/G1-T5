"""
bm25_baseline.py — keyword-search baseline over the same chunks (rank_bm25).

Purpose:
    Answers "does semantic RAG beat plain keyword search?": runs eval_set.jsonl
    questions through BM25 over the DB chunks and reports precision@1/@k for
    comparison against run_retrieval_eval.py.

Public interface:
    1. main() — prints precision@1/@k table for the BM25 ranking.

Consumes:  eval/eval_set.jsonl, chunks from the DB
Produces:  stdout metrics table
Used by:   humans (manual eval run)
Depends on: rank_bm25, db

Owner: RahafALmanaseer
"""


def main() -> None:
    """Run the BM25 baseline over the eval set and print precision@1/@k."""
    raise NotImplementedError


if __name__ == "__main__":
    main()
