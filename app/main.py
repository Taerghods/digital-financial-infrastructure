from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import (
    asset_monitoring,
    digital_wallet,
    payment_reconciliation,
    api_security,
    knowledge_retrieval,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Digital Financial Infrastructure Lab",
    description=(
        "Educational prototypes for digital asset monitoring, "
        "Digital wallets, payment reconciliation, API security "
        "and banking knowledge retrieval."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(asset_monitoring.router)
app.include_router(digital_wallet.router)
app.include_router(payment_reconciliation.router)
app.include_router(api_security.router)
app.include_router(knowledge_retrieval.router)


@app.get("/")
def home():
    return {
        "name": "Digital Financial Infrastructure Lab",
        "version": "1.0.0",
        "modules": [
            "digital-asset-monitoring",
            "digital-wallet-ledger",
            "payment-reconciliation",
            "financial-api-security",
            "banking-knowledge-retrieval",
        ],
        "documentation": "/docs",
    }


@app.get("/health")
def health():
    """Readiness check: the API process and its database must be available."""
    from app.database import get_connection

    try:
        with get_connection() as conn:
            conn.execute("SELECT 1").fetchone()
    except Exception:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=503,
            detail="Database is unavailable",
        )

    return {"status": "ok", "database": "ok"}