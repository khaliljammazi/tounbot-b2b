# TounBot B2B

TounBot is a multilingual Tunisia Telecom B2B assistant. It combines a React
client with a Flask API, a MySQL knowledge base, hybrid RAG retrieval,
conversation history, feedback tools, voice features, and an administration
dashboard.

![TounBot chat interface](rapport_pfa_tounbot_fr/assets/screenshots/chat-citations.png)

## Features

- French, Arabic, and Tunisian-dialect conversations
- Grounded answers based on the Tunisia Telecom knowledge base
- Hybrid lexical and vector retrieval with MySQL and Qdrant
- Session authentication, conversation history, and user feedback
- Administration, RAG-quality, ingestion, and evaluation dashboards
- Local speech-to-text and text-to-speech workers
- Docker configuration for a reproducible local environment

## Architecture

```text
React client
    |
    v
Flask API --> Redis sessions / Celery jobs
    |
    +------> MySQL knowledge base
    +------> Qdrant vector index
    +------> Groq or OpenAI (optional answer generation)
```

The active application is located in `frontend/` and `backend/`. Root-level
Python application modules are retained as legacy references.

## Quick start with Docker

### Requirements

- Git
- Docker Desktop with Docker Compose

### 1. Clone the repository

```bash
git clone https://github.com/khaliljammazi/tounbot-b2b.git
cd tounbot-b2b
```

### 2. Create the environment file

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

On Linux or macOS:

```bash
cp .env.example .env
```

Open `.env` and set a long random `SECRET_KEY` and a secure
`ADMIN_PASSWORD`. Add a `GROQ_API_KEY` or `OPENAI_API_KEY` only if generated
LLM answers are required. Retrieval and safe fallback answers work without an
LLM key.

### 3. Build and start the application

```bash
docker compose up --build
```

The first build downloads the application dependencies and the local embedding
model, so it can take several minutes.

### 4. Open TounBot

- Application: <http://localhost:5000>
- Health endpoint: <http://localhost:5000/api/health>
- Qdrant dashboard: <http://localhost:6333/dashboard>

Stop the environment with:

```bash
docker compose down
```

To preserve the knowledge base and vector index, do not add the `--volumes`
option unless you intentionally want to delete the local data.

## Manual Windows setup

Requirements: Python 3.12+, Node.js 18+, MySQL 8, and Redis.

1. Start MySQL and Redis.
2. Copy `.env.example` to `.env` and enter the local database credentials.
3. Install and initialize the project:

```bat
setup.bat
```

4. Start the backend:

```bat
start_backend.bat
```

5. In a second terminal, start the frontend:

```bat
start_frontend.bat
```

The development frontend is available at <http://localhost:3000>, and it
proxies `/api` requests to the backend at <http://localhost:5000>.

Manual installation commands are also available in
[`INSTALLATION.md`](INSTALLATION.md).

## Configuration

The most important variables are:

| Variable | Purpose | Required |
| --- | --- | --- |
| `SECRET_KEY` | Signs application sessions | Yes |
| `ADMIN_USERNAME` | Initial administrator username | Recommended |
| `ADMIN_PASSWORD` | Initial administrator password | Recommended |
| `DB_HOST`, `DB_PORT` | MySQL connection | Manual setup only |
| `DB_USER`, `DB_PASSWORD`, `DB_NAME` | MySQL credentials and database | Manual setup only |
| `LLM_PROVIDER` | `groq` or `openai` | No |
| `GROQ_API_KEY` | Groq generation access | Only for Groq |
| `OPENAI_API_KEY` | OpenAI generation access | Only for OpenAI |
| `CORS_ORIGINS` | Allowed frontend origins | For a separate frontend |

See [`.env.example`](.env.example) for the complete local example. Never commit
the real `.env` file or any API key.

## Use the API from another frontend

Run TounBot as a separate backend service and configure the other frontend to
send requests to it. For a Vite application:

```env
VITE_API_URL=http://localhost:5000
```

Add the frontend origin to the TounBot `.env` file:

```env
CORS_ORIGINS=http://localhost:5173
CORS_ALLOW_CREDENTIALS=true
```

Authentication uses cookies, so browser requests must include credentials. All
state-changing `/api/` requests must also obtain a token from `/api/v1/csrf`
and send it in the `X-CSRF-Token` header. See
[`frontend/src/services/api.js`](frontend/src/services/api.js) for the working
Axios implementation.

## Demo accounts

The SQL fixtures contain local demonstration accounts:

- Administrator: `admin` / `admin123`
- User: `demo` / `demo1234`

These credentials are for local demonstration only. Set a secure admin password
and replace or remove all fixture credentials before deployment.

## Tests and verification

Backend tests:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Frontend production build:

```powershell
Set-Location frontend
npm.cmd run build
```

## Refresh the knowledge base

Review the scraper output, place the approved normalized dataset at
`tt_data/tt_offers_parsed.json`, and run:

```powershell
.\venv\Scripts\python.exe data_loader.py
```

Production refreshes should use staging and validation before replacing active
knowledge-base records.

## Deployment

For VPS deployment, use `compose.prod.yaml` and follow
[`DEPLOYMENT.md`](DEPLOYMENT.md). Create the ignored `.env.production` file
from `.env.production.example`, replace every placeholder, restrict CORS to the
real frontend domain, and enable secure cookies behind HTTPS.

Apply database migrations with:

```bash
alembic upgrade head
```

The production container entrypoint applies migrations automatically.

## Project structure

```text
backend/          Flask API, authentication, RAG, tasks, and analytics
frontend/         React 18 and Vite client
migrations/       Alembic database migrations
tt_data/          Approved knowledge-base dataset
tt_scraper/       Collection and normalization pipeline
tests/            Backend and security tests
compose.yaml      Local integrated environment
compose.prod.yaml Production deployment configuration
```

## Security

- Never commit `.env`, API keys, database dumps, or production credentials.
- Replace all demonstration credentials before deployment.
- Generate a unique, long `SECRET_KEY` for every environment.
- Use HTTPS and secure session cookies in production.
- Review scraped data before importing it into the active knowledge base.

## Additional documentation

- [Installation guide](INSTALLATION.md)
- [Deployment guide](DEPLOYMENT.md)
- [French PFA report](rapport_pfa_tounbot_fr/main.pdf)
