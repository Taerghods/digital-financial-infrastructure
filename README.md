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

    pip install -r requirements.txt

Run the application:

    uvicorn app.main:app --reload

Open API documentation:

    http://127.0.0.1:8000/docs

## Running Tests

    pytest -v

## Project Status

Educational prototype.

Some integrations and security controls are intentionally
left as future development tasks. See docs/limitations.md.

## Disclaimer

This repository is not a production banking system,
a real CBDC implementation, a blockchain surveillance
platform, or a compliance certification tool.
