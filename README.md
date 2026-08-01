# TounBot B2B

TounBot is a Tunisia Telecom B2B assistant with a React client, Flask API,
MySQL knowledge base, lexical RAG retrieval, conversation history, feedback,
and an administration dashboard.

## Canonical architecture

- `frontend/`: React 18 client.
- `backend/`: Flask API, authentication, retrieval, prompts and analytics.
- `tt_scraper/`: data collection and parsing pipeline.
- `tt_data/tt_offers_parsed.json`: canonical scraped-data import.
- `tt_chatbot_b2b.sql`: MySQL schema.
- Root Python files are the legacy implementation and are retained only for
  compatibility and reference.

Request flow:

```text
React -> Flask session auth -> dialect/intent processing -> MySQL retrieval
      -> grounded LLM or safe fallback -> saved conversation -> feedback
```

The v1 architecture uses Redis sessions and Celery, hybrid MySQL/Qdrant
retrieval, local multilingual embeddings, Groq generation, and a dedicated
local faster-whisper worker. Voice responses use a dedicated local XTTS-v2
worker for French and Arabic, with browser speech only as a resilience fallback.
No external TTS provider or API key is required.
Legacy `/api/*` routes remain available while clients migrate to `/api/v1/*`.

## Local setup

Requirements: Python 3.12+, Node.js 18+, and MySQL 8.

On Windows:

```bat
setup.bat
start_backend.bat
start_frontend.bat
```

Or manually:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\venv\Scripts\python.exe init_db.py
cd frontend
npm.cmd install
npm.cmd start
```

The frontend runs at `http://localhost:3000`; the API health endpoint is
`http://localhost:5000/api/health`.

Demo accounts are for local development only:

- Admin: `admin` / `admin123`
- User: `demo` / `demo1234`

Change these credentials and `SECRET_KEY` before any deployment.

## Configuration

Copy `.env.example` to `.env`. MySQL retrieval works without an LLM key.
Set `LLM_PROVIDER=groq` with `GROQ_API_KEY`, or `LLM_PROVIDER=openai` with
`OPENAI_API_KEY`, to enable generated answers. The assistant refuses to invent
an answer when no knowledge-base context is available.

Do not commit `.env` or API keys.

## Verification

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
cd frontend
npm.cmd run build
```

For an integrated environment:

```powershell
docker compose up --build
```

For a VPS deployment, use `compose.prod.yaml` and follow
[`DEPLOYMENT.md`](DEPLOYMENT.md). Production secrets belong in the ignored
`.env.production` file created from `.env.production.example`.

Apply additive schema migrations with `alembic upgrade head`. The production
entrypoint does this automatically. Run ingestion and evaluation from the admin
workspace or their Celery maintenance tasks; do not delete the MySQL volume.

## Data refresh

Run the scraper deliberately, review its output, place the approved normalized
dataset at `tt_data/tt_offers_parsed.json`, then run:

```powershell
.\venv\Scripts\python.exe data_loader.py
```

Production refreshes should use a staging table and validation before replacing
the active knowledge base.
