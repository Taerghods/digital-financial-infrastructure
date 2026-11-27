# Architecture

Digital Financial Infrastructure Lab is a collection of
educational backend prototypes.

## Modules

### 1. Digital Asset Monitoring
Receives and stores digital asset transactions.
Applies simple rule-based risk scoring.

### 2. CBDC Wallet and Ledger
Simulates wallet creation and wallet-to-wallet transfers.
Records debit and credit entries for each transfer.

### 3. Payment Reconciliation
Receives payment events and tracks their processing status.
External blockchain integration is planned.

### 4. Financial API Security
Records security events and provides basic severity summaries.
The current role check is demonstrative only.

### 5. Banking Knowledge Retrieval
Stores banking-related documents and retrieves them
using keyword overlap.

## Technology

- Python
- FastAPI
- SQLite
- Pydantic
- Pytest
- Docker

## Design Principles

- Modular API design
- Input validation
- Persistent storage
- Basic transaction handling
- SQLite connection lifecycle management\n- Database-backed readiness check\n- Explicit prototype limitations