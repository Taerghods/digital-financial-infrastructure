# Limitations and Future Work

This repository is an independent educational prototype. It must not be used to hold customer funds, process real payments, make compliance decisions, or represent itself as a production banking/digital currency system.

## Current limitations

### Digital asset monitoring
- Risk scoring is a small, transparent rule set.
- No live blockchain node, indexer, analytics provider, sanctions list, or wallet attribution service is connected.
- The risk score is not a probability and has not been calibrated on real data.

### Digital wallet
- No real digital currency or other digital currency is issued or connected.
- Wallet ownership is a demo identifier, not verified identity.
- No cryptographic key management, transaction signing, privacy design, or monetary-policy/issuance controls are modeled.
- The demo uses two-decimal minor units for fiat-style amounts.

### Payment reconciliation
- No bank, payment gateway, or blockchain reference is queried.
- The reconcile action moves an event to `review_required`; it does not prove that an external payment settled.
- Retry, external-provider idempotency, and dead-letter queues are future work.

### API security
- Security endpoints use one shared API key configured in the environment.
- There is no user identity, OAuth2/OIDC, JWT lifecycle, per-user role model, key rotation service, rate limiting, or full audit pipeline.
- Other business endpoints are not authenticated in this prototype.
- HTTPS must be terminated by a properly configured reverse proxy in any deployment beyond local development.

### Banking knowledge retrieval
- Retrieval uses keyword overlap only.
- Semantic embeddings, vector databases, LLM-based answers, evaluation datasets, and source-grounded answer generation are not implemented.

## Research topics not implemented as software features

The repository does not yet contain completed legal, economic, tax, or jurisdiction-by-jurisdiction research. These are future study areas:
1. Legal and economic classification of crypto-assets.
2. Financial and security risk frameworks for digital assets.
3. digital currency issuance feasibility, including legal, operational, and economic aspects.
4. Blockchain architecture choices in payment systems.
5. Crypto-asset regulatory frameworks.
6. AI use cases and governance in banking.
7. Cybersecurity standards and threat modeling for financial infrastructure.
8. Fintech impact on bank business models.
9. Comparative crypto-asset regulation across selected jurisdictions.
10. Tax treatment and reporting of digital assets.

## Suggested engineering roadmap

- Add PostgreSQL support and schema migration tooling.
- Add isolated per-test databases and concurrency tests.
- Add structured logging, metrics, tracing, and security monitoring.
- Add OAuth2/OIDC authentication and server-side authorization policies.
- Add rate limiting, request correlation IDs, and key rotation.
- Add a payment-provider adapter interface and reconciliation test fixtures.
- Add a blockchain testnet adapter behind a clearly isolated integration boundary.
- Add semantic retrieval with an evaluation set and source attribution.
- Add threat modeling, dependency scanning, and a documented security review.

Any future extension should preserve the educational scope unless it has been independently reviewed for production safety.
