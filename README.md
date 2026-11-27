# Digital Financial Infrastructure Lab

A collection of Python backend prototypes exploring
digital financial infrastructure and emerging technologies
in banking.

The repository focuses on five areas:

1. Digital Asset Transaction Monitoring
2. CBDC Wallet and Ledger Prototype
3. Blockchain Payment Event Reconciliation
4. Financial API Security and Risk Signals
5. Banking Knowledge Retrieval API

## Motivation

This project explores selected technical concepts related to
digital assets, central bank digital currencies, payment
infrastructure, financial API security, and banking
knowledge management.

It is developed as an independent technical learning project.

## Technology Stack

- Python 3.12
- FastAPI
- SQLite
- Pydantic
- Pytest
- Docker

## Getting Started

Clone the repository:

    git clone YOUR_REPOSITORY_URL
    cd digital-financial-infrastructure

Create a virtual environment:

    python -m venv .venv

Activate it on Linux or macOS:

    source .venv/bin/activate

Activate it on Windows:

    .venv\Scripts\activate

Install dependencies:

    pip install -r requirements-dev.txt

Run the application:

    uvicorn app.main:app --reload

Open API documentation:

    http://127.0.0.1:8000/docs


## Running with Docker

Build the image:

    docker build -t digital-financial-infrastructure .

Run the application with persistent SQLite storage:

    docker volume create financial-infrastructure-data

    docker run -d \
        --name financial-infrastructure \
        -p 8000:8000 \
        -v financial-infrastructure-data:/app/data \
        digital-financial-infrastructure

Check container status:

    docker ps

View application logs:

    docker logs financial-infrastructure

Stop the container:

    docker stop financial-infrastructure

## Configuration

The application reads `DB_PATH` and `SECURITY_API_KEY` from environment
variables. `.env.example` is a template only; the application does not
automatically load `.env`. Export variables in your shell or configure them
in your deployment environment. Never commit real secrets.

Example:

    export SECURITY_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
    export DB_PATH="financial_infrastructure.db"

The security module is a demonstration of a shared API key check. Its
`X-API-Role` header is not a substitute for identity-backed authorization.
The other business endpoints are not authenticated in this prototype.

## Running Tests

    pytest -v

Run coverage:

    pytest --cov=app --cov-report=term-missing --cov-report=html

Run static syntax and dependency checks:

    python -m compileall -q app tests
    pip check

## Project Status

Educational prototype.

Some integrations and security controls are intentionally
left as future development tasks. See docs/limitations.md.

## Disclaimer

This repository is not a production banking system,
a real CBDC implementation, a blockchain surveillance
platform, or a compliance certification tool.
