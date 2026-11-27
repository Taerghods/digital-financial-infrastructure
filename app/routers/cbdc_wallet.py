import sqlite3
from decimal import Decimal

from fastapi import APIRouter, HTTPException

from app.database import get_connection
from app.money import to_minor_units, from_minor_units
from app.schemas import WalletCreate, TransferRequest


router = APIRouter(
    prefix="/cbdc",
    tags=["CBDC Wallet and Ledger"],
)



def insert_ledger_entry(conn, operation_id, wallet_id, entry_type, amount):
    columns = {
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(ledger_entries)"
        ).fetchall()
    }

    if "amount" in columns:
        conn.execute(
            """
            INSERT INTO ledger_entries (
                operation_id,
                wallet_id,
                entry_type,
                amount,
                amount_minor_units
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                operation_id,
                wallet_id,
                entry_type,
                amount / 100,
                amount,
            ),
        )
    else:
        conn.execute(
            """
            INSERT INTO ledger_entries (
                operation_id,
                wallet_id,
                entry_type,
                amount_minor_units
            )
            VALUES (?, ?, ?, ?)
            """,
            (operation_id, wallet_id, entry_type, amount),
        )


@router.post("/wallets")
def create_wallet(data: WalletCreate):
    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO wallets (
                    wallet_id,
                    owner,
                    balance_minor_units
                )
                VALUES (?, ?, 0)
                """,
                (data.wallet_id, data.owner),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Wallet already exists")

    return {
        "wallet_id": data.wallet_id,
        "owner": data.owner,
        "balance": "0.00",
        "status": "active",
    }


@router.get("/wallets/{wallet_id}")
def get_wallet(wallet_id: str):
    with get_connection() as conn:
        wallet = conn.execute(
            "SELECT * FROM wallets WHERE wallet_id = ?",
            (wallet_id,),
        ).fetchone()

    if not wallet:
        raise HTTPException(404, "Wallet not found")

    result = dict(wallet)
    balance = result.pop("balance_minor_units")
    result.pop("balance", None)
    result["balance"] = from_minor_units(balance)

    return result


@router.post("/transfers")
def transfer(data: TransferRequest):
    if data.sender_wallet == data.receiver_wallet:
        raise HTTPException(
            400,
            "Sender and receiver must differ",
        )

    amount_minor_units = to_minor_units(data.amount)
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        existing_operation = conn.execute(
            """
            SELECT operation_id
            FROM transfer_operations
            WHERE operation_id = ?
            """,
            (data.operation_id,),
        ).fetchone()

        if existing_operation:
            raise HTTPException(409, "Operation already processed")

        sender = conn.execute(
            "SELECT * FROM wallets WHERE wallet_id = ?",
            (data.sender_wallet,),
        ).fetchone()

        receiver = conn.execute(
            "SELECT * FROM wallets WHERE wallet_id = ?",
            (data.receiver_wallet,),
        ).fetchone()

        if not sender or not receiver:
            raise HTTPException(404, "Wallet not found")

        if sender["status"] != "active" or receiver["status"] != "active":
            raise HTTPException(400, "Wallet is not active")

        if sender["balance_minor_units"] < amount_minor_units:
            raise HTTPException(400, "Insufficient balance")

        conn.execute(
            """
            INSERT INTO transfer_operations (
                operation_id,
                sender_wallet,
                receiver_wallet,
                amount_minor_units,
                status
            )
            VALUES (?, ?, ?, ?, 'completed')
            """,
            (
                data.operation_id,
                data.sender_wallet,
                data.receiver_wallet,
                amount_minor_units,
            ),
        )

        sender_update = conn.execute(
            """
            UPDATE wallets
            SET balance_minor_units = balance_minor_units - ?
            WHERE wallet_id = ?
              AND balance_minor_units >= ?
              AND status = 'active'
            """,
            (
                amount_minor_units,
                data.sender_wallet,
                amount_minor_units,
            ),
        )

        if sender_update.rowcount != 1:
            raise HTTPException(400, "Insufficient balance")

        receiver_update = conn.execute(
            """
            UPDATE wallets
            SET balance_minor_units = balance_minor_units + ?
            WHERE wallet_id = ?
              AND status = 'active'
            """,
            (amount_minor_units, data.receiver_wallet),
        )

        if receiver_update.rowcount != 1:
            raise HTTPException(400, "Receiver wallet is not active")

        insert_ledger_entry(
            conn,
            data.operation_id,
            data.sender_wallet,
            "debit",
            amount_minor_units,
        )

        insert_ledger_entry(
            conn,
            data.operation_id,
            data.receiver_wallet,
            "credit",
            amount_minor_units,
        )

        conn.commit()

        return {
            "operation_id": data.operation_id,
            "amount": from_minor_units(amount_minor_units),
            "status": "completed",
        }

    except sqlite3.IntegrityError as exc:
        conn.rollback()

        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(409, "Operation already processed")

        raise

    except HTTPException:
        conn.rollback()
        raise

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


@router.get("/wallets/{wallet_id}/ledger")
def get_ledger(wallet_id: str):
    with get_connection() as conn:
        wallet = conn.execute(
            "SELECT wallet_id FROM wallets WHERE wallet_id = ?",
            (wallet_id,),
        ).fetchone()

        if not wallet:
            raise HTTPException(404, "Wallet not found")

        rows = conn.execute(
            """
            SELECT *
            FROM ledger_entries
            WHERE wallet_id = ?
            ORDER BY id DESC
            """,
            (wallet_id,),
        ).fetchall()

    result = []

    for row in rows:
        entry = dict(row)
        amount = entry.pop("amount_minor_units")
        entry.pop("amount", None)
        entry["amount"] = from_minor_units(amount)
        result.append(entry)

    return result
