import sqlite3

from fastapi import APIRouter, HTTPException, Query

from app.database import get_connection
from app.money import to_minor_units, from_minor_units
from app.schemas import TransactionCreate

router = APIRouter(
    prefix="/assets",
    tags=["Digital Asset Monitoring"],
)


def calculate_risk(tx: TransactionCreate) -> int:
    score = 0

    if tx.amount >= 10000:
        score += 40

    if tx.sender == tx.receiver:
        score += 30

    if tx.asset.upper() in {"UNKNOWN", "UNLISTED"}:
        score += 30

    return min(score, 100)


@router.post("/transactions")
def create_transaction(tx: TransactionCreate):
    risk_score = calculate_risk(tx)
    amount_minor_units = to_minor_units(tx.amount)

    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO transactions (
                    tx_hash,
                    asset,
                    sender,
                    receiver,
                    amount,
                    amount_minor_units,
                    risk_score
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tx.tx_hash,
                    tx.asset.upper(),
                    tx.sender,
                    tx.receiver,
                    str(tx.amount),
                    amount_minor_units,
                    risk_score,
                ),
            )
    except sqlite3.IntegrityError as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(409, "Transaction already exists")
        raise

    return {
        "tx_hash": tx.tx_hash,
        "amount": from_minor_units(amount_minor_units),
        "risk_score": risk_score,
        "risk_level": (
            "high" if risk_score >= 70
            else "medium" if risk_score >= 40
            else "low"
        ),
        "status": "recorded",
    }


def serialize_transaction(row):
    result = dict(row)
    amount = result.pop("amount_minor_units")
    result.pop("amount", None)
    result["amount"] = from_minor_units(amount)
    return result


@router.get("/transactions")
def list_transactions(
    min_risk: int = Query(default=0, ge=0, le=100),
    limit: int = Query(default=50, ge=1, le=200),
):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM transactions
            WHERE risk_score >= ?
            ORDER BY risk_score DESC, id DESC
            LIMIT ?
            """,
            (min_risk, limit),
        ).fetchall()

    return [serialize_transaction(row) for row in rows]


@router.get("/transactions/{tx_hash}")
def get_transaction(tx_hash: str):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM transactions WHERE tx_hash = ?",
            (tx_hash,),
        ).fetchone()

    if not row:
        raise HTTPException(404, "Transaction not found")

    return serialize_transaction(row)
