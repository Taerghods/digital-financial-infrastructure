# Limitations and Future Work

This repository is an educational prototype.
It is not intended for production banking operations.

## Digital Asset Monitoring
- Risk scoring is rule-based and illustrative.
- No blockchain analytics provider is connected.
- No sanctions or watchlist provider is connected.

## CBDC Wallet
- No real digital rial integration exists.
- No cryptographic wallet signing is implemented.
- No production identity verification exists.
- Monetary policy and issuance controls are not modeled.

## Payment Reconciliation
- No live blockchain node is connected.
- External payment reference validation is pending.
- Retry and dead-letter queue mechanisms are pending.

## API Security
- Header-based role demonstration is not secure authentication.
- Production-grade token validation is pending.\n- The current role header is client-supplied and must not be trusted for real authorization.\n- Business endpoints are not protected by authentication or authorization.
- Rate limiting and security monitoring are pending.

## Knowledge Retrieval
- Search uses keyword overlap.
- Semantic embeddings and pgvector are not implemented.
- Generated answers are not provided.
- Source attribution is limited to document metadata.

## Future Improvements
- PostgreSQL migration
- Redis integration
- JWT-based authentication
- Role-based access control
- Expand automated coverage for concurrency, migrations, and integration scenarios
- Blockchain testnet integration
- Semantic retrieval with pgvector
- Observability and audit improvements