# Synapse

**AI meeting intelligence for executives.** Upload a transcript → get an auto-generated dashboard (metrics, charts, timelines, action items) plus a cross-meeting RAG chat that cites its sources.

> Capstone project **G1-T5** · FastAPI · Postgres + pgvector · Ollama (`gemma4:31b-cloud` agents, `nomic-embed-text` embeddings) · React (Vite + TypeScript) · Docker Compose

![Synapse architecture — two-agent RAG](docs/architecture.png)

---

## Quick Start (Docker, ~2 minutes)

The only prerequisites are **Docker** (with Compose v2) and **Ollama** on the host.

```bash
# 1. One-time Ollama setup (agents use an Ollama Cloud model; embeddings are local)
ollama signin
ollama pull nomic-embed-text

# 2. Clone and run everything — DB, backend (with automatic migrations), frontend
git clone https://github.com/G1-T5-Best-Team/G1-T5.git
cd G1-T5
docker compose up -d
```

| Service | URL |
| --- | --- |
| **App** | <http://localhost:5173> |
| **API docs (Swagger)** | <http://localhost:8000/docs> |
| **Prometheus metrics** | <http://localhost:8000/metrics> |
| Postgres (pgvector) | `postgresql://app:app@localhost:5433/meetings` |

No `.env` needed — every variable has a working default (`.env.example` shows what you can override). The backend container runs `alembic upgrade head` on start, so a fresh database gets its tables automatically and an existing one is left untouched. Startup is ordered by healthchecks: db → backend → frontend.

```bash
docker compose up -d --build   # after pulling code changes (cache skips unchanged layers)
docker compose up -d db        # DB only — the native-dev workflow below
docker compose down            # stop (add -v to also wipe the database)
```

**Try it:** open <http://localhost:5173>, upload `data/samples/q3_kickoff.txt`, watch the dashboard build itself, then ask the Chat page "What are the Q3 priorities?" — the answer arrives with citations.

---

## Development Setup (native backend/frontend)

For day-to-day development run only the DB in Docker and the servers natively with hot reload.

```bash
cp .env.example .env           # defaults work for local dev
docker compose up -d db        # Postgres + pgvector on host port 5433

# Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head           # creates meetings, chunks, dashboard_blocks, chat_sessions, chat_messages
uvicorn app.main:app --reload  # API on :8000

# Frontend (second terminal)
cd frontend
npm install
npm run dev                    # app on :5173, /api/* proxied to :8000
```

Sanity-check the bootstrap anytime with `bash verify_bootstrap.sh`.

### Tests & linting

```bash
cd backend
source .venv/bin/activate
pytest tests/ -v               # 77 unit tests, no Ollama needed
ruff check .
```

---

## How It Works

Two agents share one retrieval pipeline (see the diagram above):

1. **Ingestion** — parsers (`txt/md/json/xml`) → cleaner → ~400-word chunks with 1-utterance overlap → `nomic-embed-text` 768-dim vectors → pgvector.
2. **Agent 1 — Analyst** picks visualization tools (metric, chart, table, timeline, hierarchy, text); every tool call is Pydantic-validated, retried once on failure, then degraded to a text block — invalid model output never crashes an upload.
3. **Agent 2 — Narrator** writes a short, grounded insight per block and cites the exact meeting + chunk it came from; it never invents facts.
4. The React frontend polls the dashboard while analysis runs in a background task, and the chat page reuses the same retrieve → analyze → narrate pipeline across *all* meetings.

### Why pgvector (not a separate vector DB)?

Structured meeting data **and** embeddings live in the same Postgres:

- **One database** — no extra infrastructure (ChromaDB, Pinecone, Weaviate).
- **Transactional consistency** — a chunk and its embedding are one row; ingestion is atomic.
- **Simpler deployment** — the compose file above is the whole stack.
- **Proven at our scale** — pgvector handles millions of vectors; our corpus is meeting-sized.

Trade-off: a dedicated vector DB offers faster ANN beyond ~1M vectors. Not our regime.

### Observability

- `GET /metrics` — Prometheus HTTP metrics via `prometheus-fastapi-instrumentator`.
- All backend logs are JSON-line formatted (`python-json-logger`) for aggregation tools.

---

## Evaluation Results

Run against a live `docker compose up -d db` + `ollama serve`, with `data/samples/*` ingested by the eval scripts themselves (`eval/_seed.py`, idempotent). `eval/eval_set.jsonl` holds 50 verified Q&A pairs across 6 sample transcripts, tagged `factual` / `ownership` / `summary` / `cross_meeting_distractor`.

```bash
docker compose up -d db
ollama pull nomic-embed-text
cd backend && source .venv/bin/activate && alembic upgrade head && cd ..
DATABASE_URL="postgresql+psycopg://app:app@localhost:5433/meetings" python eval/run_retrieval_eval.py
DATABASE_URL="postgresql+psycopg://app:app@localhost:5433/meetings" python eval/run_answer_eval.py
```

### Retrieval (`run_retrieval_eval.py`, `nomic-embed-text`, `TOP_K=6`)

| tag                      | precision@1 | precision@k | n  |
| ------------------------ | ----------- | ----------- | -- |
| cross_meeting_distractor | 1.00        | 1.00        | 2  |
| factual                  | 0.67        | 1.00        | 33 |
| ownership                | 0.90        | 1.00        | 10 |
| summary                  | 0.60        | 1.00        | 5  |
| **OVERALL**              | **0.72**    | **1.00**    | 50 |

**Key finding:** `precision@k` is perfect — the correct chunk is always in the top-6 context handed to the agents. `precision@1 = 0.72` means the embedding ranks the right chunk first about three-quarters of the time; the misses are mostly `factual` questions whose answers overlap several chunks of the same meeting (adjacent chunks share a 1-utterance overlap by design) and `summary` questions that legitimately match more than one chunk.

### Answer quality (`run_answer_eval.py`, `gemma4:31b-cloud`)

| model              | n  | mean latency | meeting citation hit-rate | chunk citation hit-rate |
| ------------------ | -- | ------------ | ------------------------- | ----------------------- |
| `gemma4:31b-cloud` | 50 | 7.52 s       | 1.00                      | 1.00                    |

Every one of the 50 answers cited the correct meeting **and** the correct chunk — the retrieve → Agent 1 → Agent 2 plumbing preserves ground truth end to end. Full per-question CSV: `eval/answer_eval_results.csv`.

### BM25 baseline (`bm25_baseline.py`)

| metric      | BM25 | pgvector (`nomic-embed-text`) |
| ----------- | ---- | ----------------------------- |
| precision@1 | 0.88 | 0.72                          |
| precision@k | 1.00 | 1.00                          |
| n           | 50   | 50                            |

**Finding:** BM25 beats embeddings on precision@1 here — expected, because hand-written eval questions reuse the transcript's exact wording, BM25's best case. Both are perfect at precision@k, so the agents always receive the right chunk either way. We keep embeddings in production because they stay robust when real users paraphrase ("why did the site go down?" finds "database connection pool exhaustion" without sharing a keyword). A hybrid BM25 + embeddings reranker is the natural post-MVP upgrade.

---

## File Structure

```text
G1-T5/
├── backend/
│   ├── app/
│   │   ├── main.py             ← FastAPI app + observability (/metrics, JSON logs)
│   │   ├── config.py           ← settings (env vars)
│   │   ├── db/                 ← SQLAlchemy models, engine, Alembic migrations
│   │   ├── api/                ← /api/meetings/* and /api/chat endpoints
│   │   ├── tools/              ← Pydantic Block schemas + tool registry
│   │   ├── ingestion/          ← parsers, cleaner, chunker
│   │   ├── rag/                ← embedder, vector_store, retriever
│   │   ├── agents/             ← llm_client, Agent 1 (analyst), Agent 2 (narrator)
│   │   └── services/           ← ingestion, dashboard, chat orchestration
│   ├── skills/visualization_rules.md  ← Agent 1's rulebook
│   ├── tests/                  ← 77 unit tests (FakeLLMClient, no Ollama needed)
│   ├── Dockerfile              ← backend container (migrations + uvicorn)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/                ← typed client, TanStack Query hooks (polling)
│   │   ├── components/blocks/  ← BlockRenderer + 6 visualization block types
│   │   ├── components/         ← layout, upload zone, shared UI primitives
│   │   └── routes/             ← Dashboard, Chat, NotFound
│   ├── nginx.conf              ← production proxy (/api → backend)
│   ├── Dockerfile              ← build + nginx serve
│   └── vite.config.ts          ← dev proxy (/api → localhost:8000)
├── data/samples/               ← 6 test transcripts (txt, md, xml, json)
├── eval/                       ← eval set, retrieval/answer evals, BM25 baseline
├── docs/architecture.png       ← system diagram (embedded above)
├── docker-compose.yml          ← the whole stack: db + backend + frontend
├── .env.example                ← optional overrides (defaults are baked in)
└── README.md
```

---

## Troubleshooting

**"Connection refused" on database** — `docker ps` to confirm the `db` container; note the DB is on host port **5433**, not 5432: `psql postgresql://app:app@localhost:5433/meetings -c "\dt"`.

**Backend container can't reach Ollama** — Ollama must be running on the **host** (`ollama serve`, usually auto-started). The container reaches it via `host.docker.internal`. On Linux, ensure your Ollama binds beyond localhost if needed: `OLLAMA_HOST=0.0.0.0 ollama serve`.

**Alembic "No such table"** — with Docker this can't happen (migrations run on container start); natively, run `cd backend && alembic upgrade head`.

**API returns 404** — endpoints live under `/api/...` (e.g. `http://localhost:8000/api/meetings`); the interactive list is at `http://localhost:8000/docs`.

**LLM is slow** — the first Ollama request loads the model (10–30 s); `gemma4:31b-cloud` latency also varies with cloud load.

**"ModuleNotFoundError" / "npm ERR!"** (native dev) — re-run `pip install -r requirements.txt` inside `backend/.venv`, or `rm -rf node_modules && npm install` in `frontend/`.

---

## Team

| GitHub              | Area                                              | Branch     |
| ------------------- | ------------------------------------------------- | ---------- |
| @HyperPacket        | Lead · RAG/DB core · DevOps · final merge         | `keystone` |
| @OMARSALMAN1510     | Frontend (everything under `frontend/`)           | `vista`    |
| @ranoomalkaabneh-ui | Ingestion pipeline · retrieval eval               | `intake`   |
| @RahafALmanaseer    | Viz toolbox · skill file · narrator · answer eval | `prism`    |

Branch workflow: branch off `main` (`vista` / `intake` / `prism` / `keystone`), commit per task, PR for review, sync `main` back after merge. Read `CONTRIBUTING.md` before writing code; tasks live in [GitHub Issues](../../issues).
