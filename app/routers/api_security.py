import os
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException

from app.database import get_connection
from app.schemas import SecurityEventCreate

router = APIRouter(prefix="/security", tags=["Financial API Security"])


def require_security_admin(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    """Protect demo security endpoints with a server-configured API key.

    Client-supplied role headers are deliberately not trusted. Possession of the
    configured key grants access to this limited demonstration admin surface.
    """
    configured_api_key = os.getenv("SECURITY_API_KEY")
    if not configured_api_key:
        raise HTTPException(503, "Security API is not configured")

    if not x_api_key or not secrets.compare_digest(x_api_key, configured_api_key):
        raise HTTPException(401, "Invalid or missing API key")

    return True


@router.post("/events")
def create_security_event(
    event: SecurityEventCreate,
    _: bool = Depends(require_security_admin),
):
    with get_connection() as conn:
        cursor = conn.execute(
            """INSERT INTO security_events (actor, action, severity, detail)
               VALUES (?, ?, ?, ?)""",
            (event.actor, event.action, event.severity, event.detail),
        )
    return {"event_id": cursor.lastrowid, "status": "logged"}


@router.get("/events")
def list_security_events(
    severity: str | None = None,
    _: bool = Depends(require_security_admin),
):
    with get_connection() as conn:
        if severity:
            rows = conn.execute(
                "SELECT * FROM security_events WHERE severity = ? ORDER BY id DESC",
                (severity,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM security_events ORDER BY id DESC"
            ).fetchall()
    return [dict(row) for row in rows]


@router.get("/risk-summary")
def risk_summary(_: bool = Depends(require_security_admin)):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT severity, COUNT(*) AS total FROM security_events GROUP BY severity"
        ).fetchall()
    return {row["severity"]: row["total"] for row in rows}
