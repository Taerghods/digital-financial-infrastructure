import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from app.main import app



@pytest.fixture(scope="module")
def client():
    # Entering TestClient as a context manager runs the app lifespan.
    # This ensures init_db() creates the required tables.
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["database"] == "ok"


def test_asset_transaction(client):
    response = client.post(
        "/assets/transactions",
        json={
            "tx_hash": "test-hash-001",
            "asset": "BTC",
            "sender": "wallet-a",
            "receiver": "wallet-b",
            "amount": 12000,
        },
    )

    assert response.status_code == 200
    assert response.json()["risk_score"] == 40


def test_create_cbdc_wallet(client):
    response = client.post(
        "/cbdc/wallets",
        json={
            "wallet_id": "test-wallet-001",
            "owner": "test-user",
        },
    )

    assert response.status_code == 200
    assert response.json()["balance"] == "0.00"


def test_payment_event(client):
    response = client.post(
        "/payments/events",
        json={
            "event_id": "event-test-001",
            "payment_reference": "payment-test-001",
            "amount": 500,
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "received"


def test_security_requires_api_key(client, monkeypatch):
    monkeypatch.setenv("SECURITY_API_KEY", "test-secret-key")

    response = client.post(
        "/security/events",
        json={
            "actor": "test-user",
            "action": "login",
            "severity": "low",
            "detail": "Test login",
        },
    )

    assert response.status_code == 401


def test_knowledge_document(client):
    response = client.post(
        "/knowledge/documents",
        json={
            "title": "Digital Currency",
            "content": "Central bank digital currency and payment infrastructure",
            "category": "CBDC",
        },
    )

    assert response.status_code == 200


def test_duplicate_transaction_returns_409(client):
    payload = {
        "tx_hash": "duplicate-tx-001",
        "asset": "BTC",
        "sender": "wallet-a",
        "receiver": "wallet-b",
        "amount": 100,
    }

    first = client.post("/assets/transactions", json=payload)
    second = client.post("/assets/transactions", json=payload)

    assert first.status_code == 200
    assert second.status_code == 409


def test_duplicate_wallet_returns_409(client):
    payload = {
        "wallet_id": "duplicate-wallet-001",
        "owner": "test-user",
    }

    first = client.post("/cbdc/wallets", json=payload)
    second = client.post("/cbdc/wallets", json=payload)

    assert first.status_code == 200
    assert second.status_code == 409


def test_duplicate_payment_event_returns_409(client):
    payload = {
        "event_id": "duplicate-event-001",
        "payment_reference": "duplicate-payment-001",
        "amount": 250,
    }

    first = client.post("/payments/events", json=payload)
    second = client.post("/payments/events", json=payload)

    assert first.status_code == 200
    assert second.status_code == 409


def test_negative_transaction_amount_returns_422(client):
    response = client.post(
        "/assets/transactions",
        json={
            "tx_hash": "invalid-tx-001",
            "asset": "BTC",
            "sender": "wallet-a",
            "receiver": "wallet-b",
            "amount": -100,
        },
    )

    assert response.status_code == 422


def test_successful_wallet_transfer(client):
    from app.database import get_connection

    sender_wallet = "transfer-sender-001"
    receiver_wallet = "transfer-receiver-001"

    for wallet_id in (sender_wallet, receiver_wallet):
        response = client.post(
            "/cbdc/wallets",
            json={
                "wallet_id": wallet_id,
                "owner": "test-user",
            },
        )
        assert response.status_code == 200

    # Seed the sender's balance directly in the test database.
    with get_connection() as conn:
        conn.execute(
            "UPDATE wallets SET balance_minor_units = 10000 WHERE wallet_id = ?",
            (sender_wallet,),
        )

    payload = {
        "operation_id": "transfer-operation-001",
        "sender_wallet": sender_wallet,
        "receiver_wallet": receiver_wallet,
        "amount": 30,
    }

    response = client.post("/cbdc/transfers", json=payload)

    assert response.status_code == 200
    assert response.json()["status"] == "completed"

    with get_connection() as conn:
        sender = conn.execute(
            "SELECT balance_minor_units FROM wallets WHERE wallet_id = ?",
            (sender_wallet,),
        ).fetchone()

        receiver = conn.execute(
            "SELECT balance_minor_units FROM wallets WHERE wallet_id = ?",
            (receiver_wallet,),
        ).fetchone()

        ledger = conn.execute(
            "SELECT * FROM ledger_entries WHERE operation_id = ?",
            ("transfer-operation-001",),
        ).fetchall()

    assert sender["balance_minor_units"] == 7000
    assert receiver["balance_minor_units"] == 3000
    assert len(ledger) == 2


def test_duplicate_transfer_returns_409(client):
    payload = {
        "operation_id": "transfer-operation-001",
        "sender_wallet": "transfer-sender-001",
        "receiver_wallet": "transfer-receiver-001",
        "amount": 30,
    }

    response = client.post("/cbdc/transfers", json=payload)

    assert response.status_code == 409


def test_insufficient_wallet_balance_returns_400(client):
    response = client.post(
        "/cbdc/transfers",
        json={
            "operation_id": "transfer-operation-002",
            "sender_wallet": "transfer-sender-001",
            "receiver_wallet": "transfer-receiver-001",
            "amount": 1000,
        },
    )

    assert response.status_code == 400


def test_security_api_returns_503_when_key_is_not_configured(
    client, monkeypatch
):
    monkeypatch.delenv("SECURITY_API_KEY", raising=False)

    response = client.get("/security/events")

    assert response.status_code == 503


def test_security_rejects_invalid_api_key(client, monkeypatch):
    monkeypatch.setenv("SECURITY_API_KEY", "test-secret-key")

    response = client.get(
        "/security/events",
        headers={
            "X-API-Key": "wrong-key",
            "X-API-Role": "security_admin",
        },
    )

    assert response.status_code == 401


def test_security_rejects_invalid_role(client, monkeypatch):
    monkeypatch.setenv("SECURITY_API_KEY", "test-secret-key")

    response = client.get(
        "/security/events",
        headers={
            "X-API-Key": "test-secret-key",
            "X-API-Role": "regular_user",
        },
    )

    assert response.status_code == 403


def test_security_accepts_valid_api_key_and_role(client, monkeypatch):
    monkeypatch.setenv("SECURITY_API_KEY", "test-secret-key")

    response = client.post(
        "/security/events",
        headers={
            "X-API-Key": "test-secret-key",
            "X-API-Role": "security_admin",
        },
        json={
            "actor": "test-admin",
            "action": "security_check",
            "severity": "high",
            "detail": "Authenticated security event",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "logged"


def test_security_events_requires_authentication(client, monkeypatch):
    monkeypatch.setenv("SECURITY_API_KEY", "test-secret-key")

    response = client.get("/security/events")

    assert response.status_code == 401


def test_security_risk_summary_requires_authentication(client, monkeypatch):
    monkeypatch.setenv("SECURITY_API_KEY", "test-secret-key")

    response = client.get("/security/risk-summary")

    assert response.status_code == 401


def test_security_events_accepts_valid_authentication(client, monkeypatch):
    monkeypatch.setenv("SECURITY_API_KEY", "test-secret-key")

    headers = {
        "X-API-Key": "test-secret-key",
        "X-API-Role": "security_admin",
    }

    events_response = client.get("/security/events", headers=headers)
    summary_response = client.get("/security/risk-summary", headers=headers)

    assert events_response.status_code == 200
    assert isinstance(events_response.json(), list)

    assert summary_response.status_code == 200
    assert isinstance(summary_response.json(), dict)


def test_transaction_amount_is_stored_as_minor_units(client):
    from app.database import get_connection

    response = client.post(
        "/assets/transactions",
        json={
            "tx_hash": "precision-tx-001",
            "asset": "BTC",
            "sender": "wallet-a",
            "receiver": "wallet-b",
            "amount": "12.34",
        },
    )

    assert response.status_code == 200
    assert response.json()["amount"] == "12.34"

    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT amount_minor_units
            FROM transactions
            WHERE tx_hash = ?
            """,
            ("precision-tx-001",),
        ).fetchone()

    assert row["amount_minor_units"] == 1234


def test_payment_amount_is_stored_as_minor_units(client):
    from app.database import get_connection

    response = client.post(
        "/payments/events",
        json={
            "event_id": "precision-payment-001",
            "payment_reference": "precision-ref-001",
            "amount": "99.95",
        },
    )

    assert response.status_code == 200
    assert response.json()["amount"] == "99.95"

    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT amount_minor_units
            FROM payment_events
            WHERE event_id = ?
            """,
            ("precision-payment-001",),
        ).fetchone()

    assert row["amount_minor_units"] == 9995


@pytest.mark.parametrize(
    "endpoint,payload",
    [
        (
            "/assets/transactions",
            {
                "tx_hash": "invalid-precision-tx",
                "asset": "BTC",
                "sender": "a",
                "receiver": "b",
                "amount": "1.234",
            },
        ),
        (
            "/payments/events",
            {
                "event_id": "invalid-precision-payment",
                "payment_reference": "invalid-ref",
                "amount": "1.234",
            },
        ),
    ],
)
def test_financial_amount_rejects_more_than_two_decimals(
    client,
    endpoint,
    payload,
):
    response = client.post(endpoint, json=payload)
    assert response.status_code == 422


def test_transaction_amount_is_returned_from_minor_units(client):
    client.post(
        "/assets/transactions",
        json={
            "tx_hash": "read-precision-tx",
            "asset": "BTC",
            "sender": "a",
            "receiver": "b",
            "amount": "45.67",
        },
    )

    response = client.get("/assets/transactions/read-precision-tx")

    assert response.status_code == 200
    assert response.json()["amount"] == "45.67"
    assert "amount_minor_units" not in response.json()


def test_payment_amount_is_returned_from_minor_units(client):
    client.post(
        "/payments/events",
        json={
            "event_id": "read-precision-payment",
            "payment_reference": "read-precision-ref",
            "amount": "45.67",
        },
    )

    response = client.get("/payments/events/read-precision-payment")

    assert response.status_code == 200
    assert response.json()["amount"] == "45.67"
    assert "amount_minor_units" not in response.json()
