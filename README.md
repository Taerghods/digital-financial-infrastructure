# Digital Financial Infrastructure Lab

**An independent backend engineering project exploring selected digital-finance workflows.**

A Python and FastAPI project demonstrating backend engineering patterns for digital asset monitoring, digital wallets and ledgers, payment-event processing, API security, and financial knowledge retrieval.

> **Project status:** Educational prototype. This is not a production financial platform, a live payment network, a blockchain analytics product, or a regulatory/compliance solution.

## Features

| Module | Implemented capabilities |
|---|---|
| Digital Asset Monitoring | Transaction intake, persistence, filtering, and rule-based risk scoring |
| Digital Wallet & Ledger | Wallet creation, simulated transfers, integer minor-unit accounting, and paired debit/credit ledger entries |
| Payment Reconciliation | Payment-event intake, persistence, and status workflow |
| Financial API Security | API-key-protected endpoints, security-event logging, and severity summaries |
| Financial Knowledge Retrieval | Document storage and keyword-overlap search |

## Technology Stack

- Python 3.12
- FastAPI, Uvicorn, and Pydantic v2
- SQLite with parameterized SQL
- Decimal validation and integer minor-unit storage
- Pytest, HTTPX, and pytest-cov
- Docker and Docker Compose

## Architecture

```text
HTTP Client
    |
    v
FastAPI Application
    |
    +-- /assets  -> Digital asset monitoring
    +-- /wallets -> Digital wallet and ledger
    +-- /payments -> Payment-event processing
    +-- /security -> Protected security endpoints
    +-- /knowledge -> Financial document retrieval
    |
    v
SQLite Database
```

Further details:

- [Architecture](docs/architecture.md)
- [Domain Coverage](docs/domain-coverage.md)
- [Project Limitations](docs/limitations.md)

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/Taerghods/digital-financial-infrastructure.git
cd digital-financial-infrastructure
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Linux / macOS:

```bash
export DB_PATH=financial_infrastructure.db
export SECURITY_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
```

Windows PowerShell:

```powershell
$env:DB_PATH = "financial_infrastructure.db"
$env:SECURITY_API_KEY = (python -c "import secrets; print(secrets.token_urlsafe(32))")
```

The API key is required by the `/security` endpoints. These endpoints fail closed with HTTP 503 when the key is not configured.

Never commit real API keys, `.env` files, or local database files.

### 5. Run the application

```bash
uvicorn app.main:app --reload
```

- API root: http://127.0.0.1:8000/
- Health check: http://127.0.0.1:8000/health
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Run with Docker Compose

```bash
export SECURITY_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
docker compose up --build -d
docker compose ps
docker compose logs -f api
```

The SQLite database is stored in a named Docker volume.

Stop the service:

```bash
docker compose down
```

Use `docker compose down -v` only if you intentionally want to delete the persisted database volume.

## API Overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Project metadata |
| GET | `/health` | Application and database health |
| POST, GET | `/assets/transactions` | Create and list asset transactions |
| GET | `/assets/transactions/{tx_hash}` | Retrieve a transaction |
| POST | `/wallets` | Create a digital wallet |
| GET | `/wallets/{wallet_id}` | Retrieve wallet balance |
| POST | `/wallets/transfers` | Transfer funds between wallets |
| GET | `/wallets/{wallet_id}/ledger` | Retrieve ledger entries |
| POST, GET | `/payments/events` | Create and list payment events |
| GET | `/payments/events/{event_id}` | Retrieve a payment event |
| POST | `/payments/events/{event_id}/reconcile` | Move an event to review |
| POST | `/knowledge/documents` | Store a knowledge document |
| GET | `/knowledge/search?q=...` | Search documents by keyword |
| GET | `/knowledge/documents/{document_id}` | Retrieve a document |

The `/security` endpoints require the `X-API-Key` request header.

## Example Request

Create a digital wallet:

```bash
curl -X POST http://127.0.0.1:8000/wallets \
  -H "Content-Type: application/json" \
  -d '{"wallet_id":"wallet-alice","owner":"alice"}'
```

## Tests and Quality Checks

```bash
pytest -v --cov=app --cov-report=term-missing
python -m compileall -q app tests
python -m pip check
```

GitHub Actions runs tests, coverage, compilation, and dependency checks on pushes and pull requests targeting `main`.

## Project Scope

This independent educational project focuses on API design, data persistence, validation, transaction handling, security controls, automated testing, and containerization.

It demonstrates selected backend workflows and does not claim production readiness or completed legal, economic, or regulatory research.
