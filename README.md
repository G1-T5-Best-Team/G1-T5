# G1-T5 — AI Meeting Intelligence for Executives

Upload meeting transcripts (`.txt` `.md` `.xml` `.json`); a local two-agent AI
pipeline (Ollama) auto-builds an executive **dashboard** of visual insight
blocks per meeting, and a **chat** tab answers questions across all past
meetings with citations (full-history RAG over Postgres + pgvector).

## Stack

1. Backend — Python, FastAPI, SQLAlchemy/Alembic, Postgres + pgvector.
2. Frontend — React (Vite + TypeScript), Recharts, react-flow.
3. LLM — Ollama, local; model set via `OLLAMA_MODEL` env var.

## Setup

<!-- TODO(bootstrap): filled once docker-compose + .env.example land -->

1. `cp .env.example .env`
2. `docker compose up db`
3. Backend: `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload`
4. Frontend: `cd frontend && npm install && npm run dev`

## Team

| GitHub | Area | Branch |
|---|---|---|
| @HyperPacket | Lead · RAG/DB core · DevOps · final merge | `keystone` |
| @OMARSALMAN1510 | Frontend (everything under `frontend/`) | `vista` |
| @ranoomalkaabneh-ui | Ingestion pipeline · retrieval eval | `intake` |
| @RahafALmanaseer | Viz toolbox · skill file · narrator · answer eval | `prism` |

Read `CONTRIBUTING.md` before writing any code. Task list: [GitHub Issues](../../issues) — filter by your username label.
