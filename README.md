# IncidentPilot

**AI-assisted incident detection and investigation for application logs.**

Created by Divit Rastogi.

IncidentPilot accepts application or Apache logs, parses supported records, groups repeated errors into incidents, stores evidence in PostgreSQL with pgvector, retrieves troubleshooting runbooks, and uses Gemini to prepare an evidence-grounded investigation. A small React dashboard provides upload, incident review and investigation views.

> Prototype status: this is a placement/demo project, not a production incident response platform. It does not monitor infrastructure continuously, perform remediation, authenticate users, or guarantee root-cause accuracy.

## Features

- Upload `.log` or `.txt` files (maximum 1 MB) in application or Apache format.
- Parse supported JSON/plain-text application records and Apache access records.
- Group matching ERROR/CRITICAL records by service, severity and normalized message, with a minimum of three records inside a five-minute window.
- Persist log rows, incidents and evidence links in PostgreSQL.
- Retrieve embedded runbook sections using Gemini embeddings and pgvector cosine similarity.
- Generate structured investigation reports using Gemini, with backend-attached log/runbook evidence references.
- Allow one strictly validated, read-only Gemini function: `get_incident_metrics`.
- Use a React/Vite dashboard for upload, incident selection, log evidence and AI reports.

## Screenshots

Add actual screenshots from your local final build to `docs/screenshots/` (instructions in [`docs/screenshots/README.md`](docs/screenshots/README.md)). The repository intentionally does not use mock screenshots or screenshots from an earlier UI revision.

## Architecture

```mermaid
flowchart LR
    UI[React dashboard] --> API[FastAPI]
    API --> PARSE[Parse and group logs]
    PARSE --> DB[(PostgreSQL + pgvector)]
    API --> EMB[Gemini embeddings]
    EMB --> DB
    API --> RET[Runbook retrieval]
    RET --> DB
    API --> LLM[Gemini relevance and investigation]
    LLM --> TOOL[Approved function call]
    TOOL --> DB
    API --> UI
```

### Main components

| Component | Responsibility |
|---|---|
| React + Vite (`frontend/`) | Upload UI, incident list/detail, investigation report rendering. |
| FastAPI (`app/main.py`, `app/routes/`) | HTTP API, request validation, CORS and dependency injection. |
| Log service (`app/services/log_service.py`) | Supported format parsing, normalization and deterministic grouping. |
| SQLAlchemy models (`app/database/`) | Logs, incidents, incident-log links and runbook chunks. |
| Embedding/runbook services | Gemini embeddings, Markdown section chunking and ingestion. |
| Investigation service | Gemini relevance assessment, manual function-calling cycle and structured report. |
| Incident tool service | Pydantic validation and fixed read-only database metrics queries. |
| PostgreSQL + pgvector | Persistent evidence and vector similarity search. |

## Quick start with Docker Compose

### Requirements

- Docker Desktop with Docker Compose enabled.
- A Gemini API key for embeddings and AI investigations.

### 1. Configure environment

From the repository root, create `.env` only if one does not already exist:

```bash
# Run this only when .env is not already present
cp .env.example .env
```

If you already have a working `.env`, **keep it**; do not overwrite your API key. Ensure `GEMINI_API_KEY` is present. Compose supplies defaults for `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` when they are not set. Do not commit `.env`.

### 2. Start the application

```bash
docker compose up --build
```

This starts:

- PostgreSQL with pgvector on host port `5433` (the container listens on `5432`).
- FastAPI on `http://localhost:8000`.
- React/Vite on `http://localhost:5173`.

The API container waits for PostgreSQL to become healthy, enables/uses the vector extension, and creates the application tables.

### 3. Ingest runbooks

In a second terminal, from the repository root:

```bash
docker compose run --rm api python seed_runbooks.py
```

This embeds the three Markdown runbooks. It requires a working Gemini key and network access. Run it again after changing runbook content.

### 4. Open the application

- Dashboard: `http://localhost:5173`
- API docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

Stop containers with `Ctrl+C` in the `docker compose up` terminal. Run `docker compose down` to stop and remove containers while retaining the named database volume. Use `docker compose down -v` only when you deliberately want to delete the Docker database data.

## Local development without Docker

### Backend

Use Python 3.13 (or a compatible current Python 3 version), PostgreSQL with pgvector installed, and Node.js 22 or later.

```bash
# From the repository root
python -m venv .venv
# Git Bash / Windows
source .venv/Scripts/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

Set `DATABASE_URL` in `.env` to your local PostgreSQL connection string and set `GEMINI_API_KEY`. For local PostgreSQL on port 5432, a typical URL is:

```text
postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/incidentpilot
```

Create the database, enable pgvector (`CREATE EXTENSION vector;`), then run:

```bash
python create_tables.py
python seed_runbooks.py
uvicorn app.main:app --reload
```

### Frontend

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. `frontend/.env.example` documents the optional `VITE_API_BASE_URL` setting. Restart Vite after changing frontend environment variables.

## API routes

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/health` | API health response. |
| `POST` | `/logs/upload?log_type=application` | Upload and parse application logs; `log_type=apache` selects Apache parsing. |
| `GET` | `/incidents?limit=100` | List recent incidents with example logs. |
| `GET` | `/incidents/{incident_id}` | Fetch one incident and linked logs. |
| `POST` | `/incidents/{incident_id}/investigate` | Retrieve runbooks and produce an AI investigation report. |
| `POST` | `/runbooks/search` | Search runbook chunks using a text query and `top_k` from 3 to 5. |

Interactive schemas and response examples are available at `/docs`.

## Tests

Automated tests do not call Gemini or require a live PostgreSQL database. API validation tests override the DB dependency and return validation/not-found responses before any database query.

```bash
pip install -r requirements-dev.txt
pytest
```

The existing database-dependent function-tool smoke test can be run separately when `.env` points to a working IncidentPilot database with sample incident data:

```bash
python test_incident_tools.py
```

### Retrieval and report evaluation

Follow [`evaluation/README.md`](evaluation/README.md):

1. Run the ten-query retrieval benchmark with `python scripts/evaluate_retrieval.py` while the API and seeded runbooks are available.
2. Upload `evaluation/ai_report_scenarios.log` once. It contains ten distinct synthetic incident groups; investigate at least eight distinct incidents.
3. Record the actual report review in `evaluation/ai_report_review_template.csv`.

No retrieval hit rate or AI report accuracy is claimed in this README. Record only measured results from your own run.

## Environment variables

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy PostgreSQL connection URL. Compose overrides its host to the `db` service. |
| `GEMINI_API_KEY` | Secret API key used for embeddings and generation. Keep it only in `.env` or a secret manager. |
| `GEMINI_EMBEDDING_MODEL` | Embedding model name; default in code is `gemini-embedding-2`. |
| `GEMINI_GENERATION_MODEL` | Generation model name; defaults to `gemini-3.5-flash-lite`. |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Docker Compose database initialization values. |
| `LOG_LEVEL` | Optional log verbosity setting for deployment configuration. |

Never place API keys in frontend variables: Vite variables are exposed to the browser.

## Logging and safe errors

FastAPI/Uvicorn writes request and server logs to the console. The investigation route uses server-side exception logging (`logger.exception`) for diagnostic stack traces. Client responses use generic error details rather than returning provider stack traces or secrets. On Gemini `503 UNAVAILABLE`, the investigation may fail and the user must retry; this prototype does not guarantee provider availability.

## Known limitations and failure cases

See [`evaluation/KNOWN_FAILURE_CASES.md`](evaluation/KNOWN_FAILURE_CASES.md). Key limits include:

- Only supported input formats are parsed; malformed/unsupported lines are returned as invalid.
- Incident grouping is deterministic and intentionally narrow: exact service/severity/normalized-message key, ERROR/CRITICAL, at least three records, five-minute window from the first event.
- Naive timestamps are treated as UTC during persistence; explicit timezone offsets are preferred.
- Retrieval uses three small runbooks and a prototype `0.70` cosine threshold plus an LLM relevance check. Neither guarantees relevance.
- Gemini API availability can interrupt relevance or report generation.
- The only agent tool is one backend-validated, read-only metrics function.
- Re-uploading the same file creates duplicate stored rows/incidents; upload idempotency is not implemented.
- Authentication, authorization, multi-tenancy, audit retention, production monitoring, rate limiting, background processing and automated remediation are out of scope.

## Suggested interview explanation

IncidentPilot uses deterministic code for parsing and incident grouping, vector retrieval for runbook context, and an LLM only for relevance assessment and an evidence-grounded investigation draft. The backend owns evidence identifiers and executes a single allowlisted read-only metrics function after strict argument validation. This separation keeps core incident detection predictable and limits what the model can do.
