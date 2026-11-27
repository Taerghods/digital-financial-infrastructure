import sqlite3

from fastapi import APIRouter, HTTPException

from app.database import get_connection
from app.money import to_minor_units, from_minor_units
from app.schemas import PaymentEventCreate

router = APIRouter(
    prefix="/payments",
    tags=["Payment Reconciliation"],
)


@router.post("/events")
def receive_event(event: PaymentEventCreate):
    amount_minor_units = to_minor_units(event.amount)

    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO payment_events (
                    event_id,
                    payment_reference,
                    amount,
                    amount_minor_units,
                    status
                )
                VALUES (?, ?, ?, ?, 'received')
                """,
                (
                    event.event_id,
                    event.payment_reference,
                    str(event.amount),
                    amount_minor_units,
                ),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Event already received")

    return {
        "event_id": event.event_id,
        "payment_reference": event.payment_reference,
        "amount": from_minor_units(amount_minor_units),
        "status": "received",
    }


def serialize_payment_event(row):
    result = dict(row)
    amount = result.pop("amount_minor_units")
    result.pop("amount", None)
    result["amount"] = from_minor_units(amount)
    return result


@router.get("/events/{event_id}")
def get_event(event_id: str):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM payment_events WHERE event_id = ?",
            (event_id,),
        ).fetchone()

    if not row:
        raise HTTPException(404, "Event not found")

    return serialize_payment_event(row)


@router.post("/events/{event_id}/reconcile")
def reconcile_event(event_id: str):
    with get_connection() as conn:
        event = conn.execute(
            "SELECT * FROM payment_events WHERE event_id = ?",
            (event_id,),
        ).fetchone()

        if not event:
            raise HTTPException(404, "Event not found")

        conn.execute(
            """
            UPDATE payment_events
            SET status = 'review_required'
            WHERE event_id = ?
            """,
            (event_id,),
        )

    return {
        "event_id": event_id,
        "status": "review_required",
        "message": "External reference validation is not implemented yet.",
    }


@router.get("/events")
def list_events():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM payment_events ORDER BY id DESC"
        ).fetchall()

    return [serialize_payment_event(row) for row in rows]
