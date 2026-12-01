# Architecture

The application is a modular monolith: one FastAPI process exposes domain-focused routers, while each module uses a shared SQLite connection helper.

## Request flow

1. FastAPI receives and validates an HTTP request.
2. Pydantic request models enforce field types, lengths, and monetary precision.
3. A domain router applies its workflow and database operations.
4. SQLite persists records using parameterized SQL.
5. The router returns a JSON response.

## Modules

### Digital asset monitoring

`app/routers/asset_monitoring.py` accepts transaction metadata, stores the amount in integer minor units, and calculates an illustrative rule-based risk score. The score adds points for large amounts, same-sender/receiver addresses, and unlisted asset symbols. It is a demonstration heuristic, not a financial-crime or blockchain analytics model.

### Digital wallet and ledger

`app/routers/digital_wallet.py` creates demo wallets and processes wallet-to-wallet transfers. Transfers run in an explicit SQLite write transaction and record paired debit and credit ledger entries. Amounts are represented as integer minor units to avoid floating-point arithmetic in balance updates.

### Payment reconciliation

`app/routers/payment_reconciliation.py` stores incoming payment events and supports a simple review-state transition. Matching against an external payment rail or blockchain transaction is not implemented.

### Financial API security

`app/routers/api_security.py` protects security-event endpoints with a server-configured API key and constant-time secret comparison. A caller-supplied role header is intentionally not trusted. This is a narrow demonstration control, not a complete identity and access management system.

### Banking knowledge retrieval

`app/routers/knowledge_retrieval.py` stores text documents and ranks them using keyword overlap. It does not use embeddings, a language model, or generated answers.

## Persistence and money representation

- `DB_PATH` selects the SQLite database file.
- SQLite foreign-key enforcement is enabled on each connection.
- Fiat-style amounts used by the demo wallet/payment flows are validated as decimal values and stored as integer minor units.
- Database initialization creates tables and performs additive migrations for legacy amount columns.

## Source layout

```text
app/
  main.py
  database.py
  money.py
  schemas.py
  routers/
    asset_monitoring.py
    digital_wallet.py
    payment_reconciliation.py
    api_security.py
    knowledge_retrieval.py
tests/
docs/
```
