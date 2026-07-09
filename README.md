# Setup, Build, Run, and Demo

## Prerequisites

- **Docker + Docker Compose** (for Postgres+pgvector)
- **Python 3.11+** with `pip` and `venv`
- **Node.js 20+** with `npm`
- **Ollama** (local AI, for final integration; not needed for unit tests)

## Setup (First Time)

### 1. Clone the repo

```bash
git clone https://github.com/G1-T5-Best-Team/G1-T5.git
cd G1-T5
```

### 2. Backend: Python environment

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Frontend: Node environment

```bash
cd ../frontend
npm install
```

### 4. Database: Postgres + pgvector

```bash
cd ..
docker compose up -d db
# Wait ~5 seconds for the container to be ready
```

### 5. Run migrations

```bash
cd backend
alembic upgrade head
# Creates all 5 tables: meetings, chunks, dashboard_blocks, chat_sessions, chat_messages
```

### 6. Verify bootstrap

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

### Backend (mock API)

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
# API at http://localhost:8000
# Docs at http://localhost:8000/docs (Swagger UI)
```

### Frontend (dev server)

```bash
cd frontend
npm run dev
# App at http://localhost:5173
```

### Tests

```bash
# Backend tests (no Ollama needed)
cd backend
pytest backend/tests -v

# Linting
ruff check backend/
```

---

## Full Integration Demo Path

This is the **MVP definition of done** (plan.md §4). Follow these steps to verify end-to-end:

### 0. Prerequisites

- `docker compose up db` is running
- `ollama serve` is running (in another terminal)
- Backend and frontend dev servers are running

### 1. Upload a meeting

1. Open http://localhost:5173
2. Go to **Dashboard** tab
3. Click upload area, select `backend/data/samples/q3_kickoff.txt`
4. Wait for status to change from "processing" → "ready"

Expected: Dashboard populates with ≥2 different visualization blocks

### 2. Chat across meetings

1. Go to **Chat** tab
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
│   │   ├── main.py             ← FastAPI app
│   │   ├── config.py           ← settings (env vars)
│   │   ├── db/
│   │   │   ├── models.py       ← SQLAlchemy ORM (5 tables)
│   │   │   ├── database.py     ← engine/session factory
│   │   │   └── migrations/     ← Alembic (database version control)
│   │   ├── api/
│   │   │   ├── routes_meetings.py  ← /api/meetings/* endpoints
│   │   │   └── routes_chat.py      ← /api/chat endpoint
│   │   ├── tools/
│   │   │   └── schemas.py      ← Pydantic Block + payload models
│   │   ├── ingestion/          ← parsers, cleaner, chunker (Raneem)
│   │   ├── rag/                ← embedder, vector_store, retriever (Zaid)
│   │   ├── agents/             ← llm_client, Agent 1, Agent 2 (Zaid/Rahaf)
│   │   └── services/           ← ingestion_service, dashboard, chat (Zaid/Raneem)
│   ├── skills/
│   │   └── visualization_rules.md  ← Agent 1's rulebook (Rahaf)
│   ├── tests/
│   │   ├── conftest.py         ← pytest fixtures (sample transcripts, FakeLLMClient)
│   │   └── test_*.py           ← unit tests
│   ├── requirements.txt
│   └── alembic.ini
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   ├── types.ts        ← TypeScript contract (mirrors backend)
│   │   │   └── client.ts       ← fetch wrappers (Omar)
│   │   ├── components/
│   │   │   ├── viz/            ← VizRenderer + 6 card types (Omar)
│   │   │   ├── chat/           ← ChatWindow, messages (Omar)
│   │   │   └── upload/         ← UploadDropzone, MeetingList (Omar)
│   │   ├── pages/              ← DashboardPage, ChatPage (Omar)
│   │   ├── mocks/              ← mock_dashboard.json, mock_chat_response.json
│   │   └── App.tsx             ← main app shell (Omar)
│   ├── package.json
│   └── vite.config.ts
├── data/
│   └── samples/                ← 4 test transcripts (txt, md, xml, json)
├── eval/
│   ├── eval_set.jsonl          ← held-out test questions (Raneem)
│   ├── run_retrieval_eval.py   ← BM25 + retrieval metrics (Raneem)
│   └── run_answer_eval.py      ← cited-answer accuracy (Rahaf)
├── docker-compose.yml          ← Postgres+pgvector for dev
├── .env.example                ← environment variables template
├── alembic.ini                 ← database migration config
└── README.md                   ← this file
```

---

## Troubleshooting

### "Connection refused" on database

```
docker ps  # Check if db container is running
docker logs g1-t5-db  # Check logs
```

### "ModuleNotFoundError" in Python

```
cd backend
source .venv/bin/activate
pip install -r requirements.txt
```

### "npm ERR!" in Node

```
cd frontend
rm -rf node_modules package-lock.json
npm install
```

### Alembic "No such table"

```
cd backend
alembic upgrade head
# Verify:
psql postgresql://app:app@localhost:5432/meetings -c "\dt"
```

### API returns 404

Make sure you're hitting `http://localhost:8000/api/meetings`, not just `http://localhost:8000`

### LLM is slow

First Ollama request takes 10–30 seconds (model loading). Subsequent calls are faster.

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

## Next: Reading the Task Documents

After bootstrap, each teammate reads their own task doc:

- Omar → `personal/plan/omar.md`
- Raneem → `personal/plan/raneem.md`
- Rahaf → `personal/plan/rahaf.md`
- Zaid → `personal/plan/zaid.md`

Then start **Step 1: Parallel Foundations** (plan.md §4).

---

Happy coding! 🚀 4. Frontend: `cd frontend && npm install && npm run dev`

## Team

| GitHub              | Area                                              | Branch     |
| ------------------- | ------------------------------------------------- | ---------- |
| @HyperPacket        | Lead · RAG/DB core · DevOps · final merge         | `keystone` |
| @OMARSALMAN1510     | Frontend (everything under `frontend/`)           | `vista`    |
| @ranoomalkaabneh-ui | Ingestion pipeline · retrieval eval               | `intake`   |
| @RahafALmanaseer    | Viz toolbox · skill file · narrator · answer eval | `prism`    |

Read `CONTRIBUTING.md` before writing any code. Task list: [GitHub Issues](../../issues) — filter by your username label.
