# Enterprise AI Copilot

Enterprise AI Copilot is a Streamlit service desk with a FastAPI API,
PostgreSQL-backed tickets and knowledge, role-based access, and the local Ollama
assistant **Thara**.

## Project layout

- `frontend/` — authenticated Streamlit UI and API client.
- `backend/` — FastAPI authentication, ticket, knowledge, analytics, and chat APIs.
- `ai_engine/` — Thara prompt, text chunking, and local speech recognition.
- `database/` — PostgreSQL connection pool, migrations, and repositories.
- `tests/` — unit, integration, and evaluation tests.

## Configure

Use Python 3.11 or newer and install the dependencies:

```powershell
py -3.11 -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` before starting the services. If the project is in a synced folder
such as OneDrive, keep secrets in a local, non-synced file and point `ENV_FILE`
to it in each terminal before launching commands. Generate distinct URL-safe
values for `POSTGRES_PASSWORD` and `JWT_SECRET_KEY` locally:

```powershell
py -3.11 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Set `DATABASE_URL` to use the same password as `POSTGRES_PASSWORD`, set a unique
`INITIAL_ADMIN_PASSWORD` of at least 12 characters, and never commit `.env`.

## Set up Thara

Install Ollama, then run:

```powershell
.\ai_engine\setup_thara.ps1
```

This creates a customized Qwen 2.5 1.5B model named `thara`. It is a prompted,
instruction-tuned model, not a foundation model trained from scratch.

## Run locally

Start PostgreSQL with Docker:

```powershell
docker compose up -d database
```

For an existing PostgreSQL server, set `DATABASE_URL` to its address and
credentials. Keep PostgreSQL bound to trusted interfaces, enable SCRAM
authentication, and do not expose its port publicly.

Create the initial administrator from the configured environment file:

```powershell
$env:ENV_FILE = Join-Path $env:LOCALAPPDATA 'EnterpriseAIServiceDesk\project.env'
py -3.11 -m backend.core.bootstrap_admin
```

In the API terminal:

```powershell
$env:ENV_FILE = Join-Path $env:LOCALAPPDATA 'EnterpriseAIServiceDesk\project.env'
py -3.11 -m uvicorn backend.main:app --reload
```

In a separate frontend terminal:

```powershell
$env:ENV_FILE = Join-Path $env:LOCALAPPDATA 'EnterpriseAIServiceDesk\project.env'
py -3.11 -m streamlit run frontend\app.py
```

The API is at `http://127.0.0.1:8000` and the UI at `http://127.0.0.1:8501`.
The API applies versioned database migrations during startup. The first admin
signs in, creates user accounts, and ingests knowledge documents from the
Admin Panel. Users can create and track tickets; admins can manage their
statuses. Chat retrieves relevant knowledge-base chunks and returns citations.
Knowledge search uses PostgreSQL full-text search.

The app and database ports bind to localhost in Docker Compose. For an
internet-facing deployment, put the services behind HTTPS termination and
configure the host firewall and trusted proxy accordingly. Use managed secret
storage, database backups, and monitored restore procedures; do not expose
PostgreSQL directly.

## Run with Docker Compose

After configuring `.env` and creating the initial admin account:

```powershell
docker compose up --build
```

The frontend talks to the API over the Compose network. Ollama remains on the
host; keep it running and create the `thara` model before using chat.

## Verify

```powershell
py -3.11 -m pytest -q
```

The automated tests use mocks for PostgreSQL and Ollama. Run a deployment
smoke test against a real PostgreSQL instance before release. Operational
requirements such as HTTPS/reverse proxy, backups, audit retention, monitoring,
and authentication rate limiting must also be configured for the target
environment.
