"""
run_answer_eval.py — end-to-end chat eval: latency, citation hit-rate, accuracy CSV.

Purpose:
    Runs every eval question through the real chat pipeline; records latency,
    whether returned citations include the correct chunk, and dumps
    question/answer/citations to CSV for human accuracy rating.

Public interface:
    1. main() — prints summary (mean latency, citation hit-rate) + writes the CSV.

Consumes:  eval/eval_set.jsonl, running backend + Ollama
Produces:  stdout summary + ratings CSV
Used by:   humans (manual eval run)
Depends on: backend chat pipeline (via HTTP or direct service call)

Owner: RahafALmanaseer
"""


def main() -> None:
    """Run the answer eval over the eval set; print summary and write the CSV."""
    raise NotImplementedError


if __name__ == "__main__":
    main()
