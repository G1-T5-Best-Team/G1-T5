# G1-T5 Meeting Intelligence Platform

> AI-powered meeting analysis: upload a transcript → get an auto-generated
> dashboard (metrics, charts, action items) + a cross-meeting RAG chat that
> cites its sources.

**Stack:** FastAPI · Postgres+pgvector · Ollama (`gemma4:31b-cloud` for agents,
`nomic-embed-text` for embeddings) · React (Vite + TypeScript) · Docker Compose

---

## Prerequisites

- **Docker + Docker Compose** (for Postgres+pgvector)
- **Python 3.11+** with `pip` and `venv`
- **Node.js 20+** with `npm`
- **Ollama** (local AI; not needed for unit tests)

## Setup (First Time)

### 1. Clone the repo

```bash
git clone https://github.com/G1-T5-Best-Team/G1-T5.git
cd G1-T5
```

### 2. Environment file

```bash
cp .env.example .env
# Edit .env if needed (defaults work for local dev)
```

### 3. Backend: Python environment

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Frontend: Node environment

```bash
cd ../frontend
npm install
```

### 5. Database: Postgres + pgvector

```bash
cd ..
docker compose up -d db
# Wait ~5 seconds for the container to be ready
```

### 6. Run migrations

```bash
cd backend
alembic upgrade head
# Creates all 5 tables: meetings, chunks, dashboard_blocks, chat_sessions, chat_messages
```

### 7. Verify bootstrap

```bash
cd ..
bash verify_bootstrap.sh
```

Expected output:

```
==================================================
✓ All checks passed! Bootstrap is ready.
==================================================
```

---

## Run (Development)

### Backend

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
# API at http://localhost:8000
# Docs at http://localhost:8000/docs (Swagger UI)
# Prometheus metrics at http://localhost:8000/metrics
```

### Frontend (dev server)

```bash
cd frontend
npm run dev
# App at http://localhost:5173
# Dev proxy: /api/* → http://localhost:8000 (via vite.config.ts)
```

### Tests

```bash
# Backend tests (no Ollama needed)
cd backend
source .venv/bin/activate
pytest tests/ -v

# Linting
ruff check .
```

---

## Docker Deployment

For a full containerized deployment (DB + backend + frontend):

```bash
docker compose --profile full up --build
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# The frontend nginx proxy routes /api/* → backend:8000
```

---

## Observability

- **Prometheus metrics:** `GET /metrics` — auto-instrumented HTTP request
  metrics via `prometheus-fastapi-instrumentator`.
- **JSON structured logs:** all backend log output is JSON-line formatted
  (via `python-json-logger`), suitable for log aggregation tools.

---

## Why pgvector (not a separate vector DB)?

We store structured meeting data (meetings, chunks, dashboard blocks, chat
sessions) **and** 768-dimension `nomic-embed-text` embeddings in the same
Postgres database using pgvector. This means:

- **One database** — no extra infrastructure (ChromaDB, Pinecone, Weaviate).
- **Transactional consistency** — chunk text and its embedding live in the
  same row; ingestion is atomic.
- **Simpler deployment** — `docker compose up -d db` gives you everything.
- **Proven at our scale** — pgvector handles millions of vectors; our eval
  corpus is ~50 chunks. No bottleneck.

Trade-off: a dedicated vector DB may offer faster ANN at >1M vectors. For an
MVP with meeting-scale data, pgvector is the right fit.

---

## Evaluation Results

Run against a live `docker compose up -d db` (pgvector on host port 5433) +
`ollama serve`, with `data/samples/*` ingested by the eval scripts themselves
(`eval/_seed.py`, idempotent — safe to re-run). `eval/eval_set.jsonl` has 50
verified Q&A pairs across 6 sample transcripts, tagged `factual` /
`ownership` / `summary` / `cross_meeting_distractor`.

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

**Key finding:** `precision@k` is perfect — the correct chunk is always in the
top-6 context handed to the agents. `precision@1 = 0.72` means the embedding
ranks the right chunk first about three-quarters of the time; the misses are
mostly `factual` questions whose answers overlap several chunks of the same
meeting (adjacent chunks share a 1-utterance overlap by design), and `summary`
questions that legitimately match more than one chunk. `cross_meeting_distractor`
and `ownership` questions rank best.

### Answer quality (`run_answer_eval.py`, `gemma4:31b-cloud`)

| model              | n  | mean latency | meeting citation hit-rate | chunk citation hit-rate |
| ------------------ | -- | ------------ | ------------------------- | ----------------------- |
| `gemma4:31b-cloud` | 50 | 7.52 s       | 1.00                      | 1.00                    |

Every one of the 50 answers cited the correct meeting **and** the correct
chunk — the retrieve → Agent 1 → Agent 2 plumbing preserves ground truth end
to end. Mean end-to-end latency (retrieval + both agents) is ~7.5 s per
question. Full per-question CSV: `eval/answer_eval_results.csv`.

### BM25 baseline (`bm25_baseline.py`)

| metric      | BM25 | pgvector (`nomic-embed-text`) |
| ----------- | ---- | ----------------------------- |
| precision@1 | 0.88 | 0.72                          |
| precision@k | 1.00 | 1.00                          |
| n           | 50   | 50                            |

**Finding:** on this eval set BM25 keyword search beats embeddings on
precision@1 (0.88 vs 0.72) — expected, because hand-written eval questions
reuse the transcript's exact wording ("connection pool", "FY27 hiring plan"),
which is BM25's best case. Both retrievers are perfect at precision@k, so the
agents always receive the right chunk either way. We keep embeddings as the
production retriever because they stay robust when real users paraphrase
("why did the site go down?" finds "database connection pool exhaustion"
without sharing a keyword), and the eval's cross-meeting questions show
embeddings ranking the correct meeting first at 1.00. A hybrid
(BM25 + embeddings) reranker is the natural post-MVP upgrade.

---

## Full Integration Demo Path

This is the **MVP definition of done** (plan.md §4). Follow these steps to verify end-to-end:

### 0. Prerequisites

- `docker compose up -d db` is running
- `ollama serve` is running (in another terminal)
- Backend and frontend dev servers are running

### 1. Upload a meeting

1. Open http://localhost:5173
2. Use the upload zone in the sidebar, select `data/samples/q3_kickoff.txt`
3. The meeting appears in the sidebar; select it
4. Wait for the analysis to finish — dashboard populates

Expected: Dashboard populates with ≥2 different visualization blocks

### 2. Chat across meetings

1. Open the **Chat** page from the sidebar
2. Ask a question: "What are the Q3 priorities?"
3. Wait for response (LLM is slow on first call)

Expected:

- Answer text appears
- At least one visualization block
- Citations showing which meetings were referenced

### 3. Success criteria

✅ Upload works → blocks appear
✅ Chat works → cited answer + optional visualization
✅ At least 2 different block types shown (e.g., metric + chart)
✅ No 500 errors in terminal

---

## File Structure

```
G1-T5/
├── backend/
│   ├── app/
│   │   ├── main.py             ← FastAPI app + observability (/metrics, JSON logs)
│   │   ├── config.py           ← settings (env vars)
│   │   ├── db/
│   │   │   ├── models.py       ← SQLAlchemy ORM (5 tables)
│   │   │   ├── database.py     ← engine/session factory
│   │   │   └── migrations/     ← Alembic (database version control)
│   │   ├── api/
│   │   │   ├── routes_meetings.py  ← /api/meetings/* endpoints
│   │   │   └── routes_chat.py      ← /api/chat endpoint
│   │   ├── tools/
│   │   │   ├── schemas.py      ← Pydantic Block + payload models
│   │   │   └── registry.py     ← tool name → schema mapping
│   │   ├── ingestion/          ← parsers, cleaner, chunker (Raneem)
│   │   ├── rag/                ← embedder, vector_store, retriever (Zaid)
│   │   ├── agents/             ← llm_client, Agent 1, Agent 2 (Zaid/Rahaf)
│   │   └── services/           ← ingestion_service, dashboard, chat (Zaid/Raneem)
│   ├── skills/
│   │   └── visualization_rules.md  ← Agent 1's rulebook (Rahaf)
│   ├── scripts/
│   │   └── smoke_llm.py       ← quick LLM connectivity test
│   ├── tests/
│   │   ├── conftest.py         ← pytest fixtures (sample transcripts, FakeLLMClient)
│   │   └── test_*.py           ← unit tests (77 tests)
│   ├── Dockerfile              ← backend container (uvicorn)
│   ├── requirements.txt
│   └── alembic.ini
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   ├── types.ts        ← TypeScript contract (mirrors backend)
│   │   │   ├── client.ts       ← fetch wrappers, relative /api URLs (Omar)
│   │   │   └── queries.ts      ← TanStack Query hooks (polling, mutations)
│   │   ├── components/
│   │   │   ├── blocks/         ← BlockRenderer + 6 block types + Citations (Omar)
│   │   │   ├── layout/         ← AppShell, Sidebar, BrandMark (Omar)
│   │   │   ├── upload/         ← UploadZone (Omar)
│   │   │   └── ui/             ← shared Radix-based primitives
│   │   ├── routes/             ← DashboardRoute, ChatRoute, NotFoundRoute (Omar)
│   │   ├── router.tsx          ← route tree: /, /meetings/:id, /chat
│   │   └── main.tsx            ← app entry
│   ├── nginx.conf              ← production proxy (/api → backend)
│   ├── Dockerfile              ← frontend container (nginx + SPA)
│   ├── package.json
│   └── vite.config.ts          ← dev proxy (/api → localhost:8000)
├── data/
│   └── samples/                ← 6 test transcripts (txt, md, xml, json)
├── eval/
│   ├── eval_set.jsonl          ← 50 verified Q&A pairs (Raneem)
│   ├── _seed.py                ← shared DB bootstrap for eval scripts
│   ├── run_retrieval_eval.py   ← embedding retrieval metrics (Raneem)
│   ├── bm25_baseline.py        ← BM25 comparison baseline
│   ├── run_answer_eval.py      ← cited-answer accuracy (Rahaf)
│   └── answer_eval_results.csv ← per-question answer eval output
├── docker-compose.yml          ← Postgres+pgvector + full-stack profiles
├── .env.example                ← environment variables template
└── README.md                   ← this file
```

---

## Troubleshooting

### "Connection refused" on database

```bash
docker ps  # Check if db container is running
docker logs g1-t5-db-1  # Check logs
# Database is on host port 5433 (not 5432)
psql postgresql://app:app@localhost:5433/meetings -c "\dt"
```

### "ModuleNotFoundError" in Python

```bash
cd backend
source .venv/bin/activate
pip install -r requirements.txt
```

### "npm ERR!" in Node

```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

### Alembic "No such table"

```bash
cd backend
alembic upgrade head
# Verify:
psql postgresql://app:app@localhost:5433/meetings -c "\dt"
```

### API returns 404

Make sure you're hitting `http://localhost:8000/api/meetings`, not just `http://localhost:8000`

### LLM is slow

First Ollama request takes 10–30 seconds (model loading). Subsequent calls are faster.
Cloud models (`gemma4:31b-cloud`) may have variable latency depending on server load.

---

## Team Branch Workflow

```bash
# Create your branch (only once)
git checkout main
git pull origin main
git checkout -b <your-branch>

# After each task, commit and push
git add -A
git commit -m "area: short imperative summary"
git push origin <your-branch>

# Open a PR for review
# After merge, sync main back to your branch
git fetch origin
git merge origin/main
```

Branches: `vista` (Omar), `intake` (Raneem), `prism` (Rahaf), `keystone` (Zaid)

---

## Team

| GitHub              | Area                                              | Branch     |
| ------------------- | ------------------------------------------------- | ---------- |
| @HyperPacket        | Lead · RAG/DB core · DevOps · final merge         | `keystone` |
| @OMARSALMAN1510     | Frontend (everything under `frontend/`)           | `vista`    |
| @ranoomalkaabneh-ui | Ingestion pipeline · retrieval eval               | `intake`   |
| @RahafALmanaseer    | Viz toolbox · skill file · narrator · answer eval | `prism`    |

Read `CONTRIBUTING.md` before writing any code. Task list: [GitHub Issues](../../issues) — filter by your username label.
