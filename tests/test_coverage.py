import sqlite3
import tempfile
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database import migrate_wallet_amounts
from app.routers.asset_monitoring import calculate_risk
from app.routers.digital_wallet import (
    to_minor_units,
    from_minor_units,
    insert_ledger_entry,
)
from app.schemas import TransactionCreate


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


# -------------------------
# Knowledge Retrieval
# -------------------------

def test_knowledge_search_returns_matching_documents(client):
    client.post(
        "/knowledge/documents",
        json={
            "title": "Digital Currency Infrastructure",
            "content": "Digital currency payment infrastructure",
            "category": "coverage-test",
        },
    )

    response = client.get(
        "/knowledge/search",
        params={"q": "digital currency", "category": "coverage-test"},
    )

    assert response.status_code == 200
    assert len(response.json()["results"]) >= 1
    assert response.json()["retrieval_method"] == "keyword_overlap"


def test_knowledge_search_without_matches(client):
    response = client.get(
        "/knowledge/search",
        params={"q": "nonexistentword", "category": "coverage-test"},
    )

    assert response.status_code == 200
    assert response.json()["results"] == []


def test_knowledge_search_limit(client):
    for index in range(3):
        client.post(
            "/knowledge/documents",
            json={
                "title": f"Payment Document {index}",
                "content": "Payment reconciliation infrastructure",
                "category": "limit-test",
            },
        )

    response = client.get(
        "/knowledge/search",
        params={
            "q": "payment infrastructure",
            "category": "limit-test",
            "limit": 1,
        },
    )

    assert response.status_code == 200
    assert len(response.json()["results"]) == 1


def test_knowledge_search_rejects_short_query(client):
    response = client.get("/knowledge/search", params={"q": "a"})
    assert response.status_code == 422


def test_get_knowledge_document_not_found(client):
    response = client.get("/knowledge/documents/99999999")
    assert response.status_code == 404


def test_get_knowledge_document_success(client):
    created = client.post(
        "/knowledge/documents",
        json={
            "title": "Test Retrieval",
            "content": "Test document content",
            "category": "retrieval-test",
        },
    )

    document_id = created.json()["document_id"]
    response = client.get(f"/knowledge/documents/{document_id}")

    assert response.status_code == 200
    assert response.json()["title"] == "Test Retrieval"


# -------------------------
# Payment Reconciliation
# -------------------------

def test_get_payment_event_success(client):
    client.post(
        "/payments/events",
        json={
            "event_id": "coverage-payment-001",
            "payment_reference": "coverage-ref-001",
            "amount": 125,
        },
    )

    response = client.get("/payments/events/coverage-payment-001")

    assert response.status_code == 200
    assert response.json()["status"] == "received"


def test_get_payment_event_not_found(client):
    response = client.get("/payments/events/not-existing-event")
    assert response.status_code == 404


def test_reconcile_payment_event_success(client):
    client.post(
        "/payments/events",
        json={
            "event_id": "coverage-payment-002",
            "payment_reference": "coverage-ref-002",
            "amount": 250,
        },
    )

    response = client.post(
        "/payments/events/coverage-payment-002/reconcile"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "review_required"

    event = client.get("/payments/events/coverage-payment-002")
    assert event.json()["status"] == "review_required"


def test_reconcile_payment_event_not_found(client):
    response = client.post(
        "/payments/events/not-existing-event/reconcile"
    )
    assert response.status_code == 404


def test_list_payment_events(client):
    response = client.get("/payments/events")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


# -------------------------
# Asset Monitoring
# -------------------------

def test_calculate_risk_low():
    tx = TransactionCreate(
        tx_hash="risk-low-001",
        asset="BTC",
        sender="wallet-a",
        receiver="wallet-b",
        amount=100,
    )

    assert calculate_risk(tx) == 0


def test_calculate_risk_medium():
    tx = TransactionCreate(
        tx_hash="risk-medium-001",
        asset="BTC",
        sender="wallet-a",
        receiver="wallet-b",
        amount=10000,
    )

    assert calculate_risk(tx) == 40


def test_calculate_risk_high():
    tx = TransactionCreate(
        tx_hash="risk-high-001",
        asset="UNKNOWN",
        sender="same-wallet",
        receiver="same-wallet",
        amount=10000,
    )

    assert calculate_risk(tx) == 100


def test_list_asset_transactions(client):
    response = client.get(
        "/assets/transactions",
        params={"min_risk": 40, "limit": 10},
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert all(item["risk_score"] >= 40 for item in response.json())


def test_get_asset_transaction_success(client):
    response = client.get("/assets/transactions/test-hash-001")

    assert response.status_code == 200
    assert response.json()["tx_hash"] == "test-hash-001"


def test_get_asset_transaction_not_found(client):
    response = client.get("/assets/transactions/not-existing-hash")
    assert response.status_code == 404


def test_asset_list_rejects_invalid_parameters(client):
    response = client.get(
        "/assets/transactions",
        params={"min_risk": 101},
    )

    assert response.status_code == 422


# -------------------------
# Digital Wallet
# -------------------------

def create_test_wallet(client, wallet_id):
    response = client.post(
        "/wallets",
        json={
            "wallet_id": wallet_id,
            "owner": "coverage-test",
        },
    )

    assert response.status_code == 200


def test_amount_conversion():
    assert to_minor_units(Decimal("12.50")) == 1250
    assert from_minor_units(1250) == "12.50"


def test_amount_conversion_rejects_more_than_two_decimals():
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        to_minor_units(Decimal("1.001"))

    assert exc.value.status_code == 422


def test_get_wallet_success(client):
    create_test_wallet(client, "coverage-wallet-001")

    response = client.get("/wallets/coverage-wallet-001")

    assert response.status_code == 200
    assert response.json()["balance"] == "0.00"


def test_get_wallet_not_found(client):
    response = client.get("/wallets/not-existing-wallet")
    assert response.status_code == 404


def test_transfer_rejects_same_wallet(client):
    response = client.post(
        "/wallets/transfers",
        json={
            "operation_id": "coverage-same-wallet",
            "sender_wallet": "same-wallet",
            "receiver_wallet": "same-wallet",
            "amount": 10,
        },
    )

    assert response.status_code == 400


def test_transfer_rejects_missing_wallet(client):
    create_test_wallet(client, "coverage-existing-wallet")

    response = client.post(
        "/wallets/transfers",
        json={
            "operation_id": "coverage-missing-wallet",
            "sender_wallet": "coverage-existing-wallet",
            "receiver_wallet": "coverage-missing-wallet",
            "amount": 10,
        },
    )

    assert response.status_code == 404


def test_transfer_rejects_inactive_wallet(client):
    from app.database import get_connection

    create_test_wallet(client, "coverage-inactive-sender")
    create_test_wallet(client, "coverage-inactive-receiver")

    with get_connection() as conn:
        conn.execute(
            "UPDATE wallets SET status = 'inactive' WHERE wallet_id = ?",
            ("coverage-inactive-sender",),
        )

    response = client.post(
        "/wallets/transfers",
        json={
            "operation_id": "coverage-inactive-transfer",
            "sender_wallet": "coverage-inactive-sender",
            "receiver_wallet": "coverage-inactive-receiver",
            "amount": 10,
        },
    )

    assert response.status_code == 400


def test_get_wallet_ledger_success(client):
    response = client.get(
        "/wallets/transfer-sender-001/ledger"
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) >= 1


def test_get_wallet_ledger_not_found(client):
    response = client.get(
        "/wallets/not-existing-wallet/ledger"
    )

    assert response.status_code == 404


def test_insert_ledger_entry_legacy_schema():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row

    conn.execute(
        """
        CREATE TABLE ledger_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            operation_id TEXT NOT NULL,
            wallet_id TEXT NOT NULL,
            entry_type TEXT NOT NULL,
            amount REAL NOT NULL,
            amount_minor_units INTEGER NOT NULL
        )
        """
    )

    insert_ledger_entry(
        conn,
        "legacy-operation",
        "legacy-wallet",
        "debit",
        2500,
    )

    row = conn.execute(
        "SELECT * FROM ledger_entries"
    ).fetchone()

    assert row["amount"] == 25
    assert row["amount_minor_units"] == 2500

    conn.close()


# -------------------------
# Database Migration
# -------------------------

def test_migrate_wallet_and_ledger_amounts():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row

    conn.executescript(
        """
        CREATE TABLE wallets (
            id INTEGER PRIMARY KEY,
            wallet_id TEXT,
            balance REAL NOT NULL
        );

        INSERT INTO wallets (wallet_id, balance)
        VALUES ('legacy-wallet', 125.50);

        CREATE TABLE ledger_entries (
            id INTEGER PRIMARY KEY,
            amount REAL NOT NULL
        );

        INSERT INTO ledger_entries (amount)
        VALUES (25.75);
        """
    )

    migrate_wallet_amounts(conn)

    wallet = conn.execute(
        "SELECT balance_minor_units FROM wallets"
    ).fetchone()

    ledger = conn.execute(
        "SELECT amount_minor_units FROM ledger_entries"
    ).fetchone()

    assert wallet["balance_minor_units"] == 12550
    assert ledger["amount_minor_units"] == 2575

    conn.close()


def test_migrate_does_not_add_existing_columns_again():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row

    conn.executescript(
        """
        CREATE TABLE wallets (
            id INTEGER PRIMARY KEY,
            balance REAL,
            balance_minor_units INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE ledger_entries (
            id INTEGER PRIMARY KEY,
            amount REAL,
            amount_minor_units INTEGER NOT NULL DEFAULT 0
        );
        """
    )

    migrate_wallet_amounts(conn)

    wallet_columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(wallets)")
    }

    ledger_columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(ledger_entries)")
    }

    assert "balance_minor_units" in wallet_columns
    assert "amount_minor_units" in ledger_columns

    conn.close()


# -------------------------
# Remaining Coverage Tests
# -------------------------

def test_home_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["name"] == "Digital Financial Infrastructure Lab"
    assert response.json()["version"] == "1.0.0"


def test_knowledge_search_without_category(client):
    client.post(
        "/knowledge/documents",
        json={
            "title": "Unfiltered Search Test",
            "content": "Unique infrastructure search keyword",
            "category": "unfiltered-test",
        },
    )

    response = client.get(
        "/knowledge/search",
        params={"q": "unique infrastructure"},
    )

    assert response.status_code == 200
    assert any(
        item["title"] == "Unfiltered Search Test"
        for item in response.json()["results"]
    )


def test_security_events_filter_by_severity(client, monkeypatch):
    monkeypatch.setenv("SECURITY_API_KEY", "test-secret-key")

    headers = {
        "X-API-Key": "test-secret-key",
        "X-API-Role": "security_admin",
    }

    client.post(
        "/security/events",
        headers=headers,
        json={
            "actor": "coverage-test",
            "action": "security-check",
            "severity": "high",
            "detail": "High severity test event",
        },
    )

    response = client.get(
        "/security/events",
        headers=headers,
        params={"severity": "high"},
    )

    assert response.status_code == 200
    assert all(
        event["severity"] == "high"
        for event in response.json()
    )


def test_asset_transaction_database_error_is_propagated(
    client, monkeypatch
):
    import app.routers.asset_monitoring as asset_module

    def failing_connection():
        raise RuntimeError("Simulated database failure")

    monkeypatch.setattr(
        asset_module,
        "get_connection",
        failing_connection,
    )

    with pytest.raises(RuntimeError, match="Simulated database failure"):
        client.post(
            "/assets/transactions",
            json={
                "tx_hash": "database-error-001",
                "asset": "BTC",
                "sender": "wallet-a",
                "receiver": "wallet-b",
                "amount": 100,
            },
        )


@pytest.mark.parametrize(
    "error",
    [
        RuntimeError("Simulated ledger failure"),
        sqlite3.IntegrityError("CHECK constraint failed: test_constraint"),
    ],
)
def test_wallet_transfer_rolls_back_on_unexpected_error(
    client, monkeypatch, error
):
    from app.database import get_connection
    import app.routers.digital_wallet as wallet_module

    sender_id = "rollback-sender-" + type(error).__name__
    receiver_id = "rollback-receiver-" + type(error).__name__

    for wallet_id in (sender_id, receiver_id):
        response = client.post(
            "/wallets",
            json={
                "wallet_id": wallet_id,
                "owner": "rollback-test",
            },
        )
        assert response.status_code == 200

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE wallets
            SET balance_minor_units = 10000
            WHERE wallet_id = ?
            """,
            (sender_id,),
        )

    def failing_ledger(*args, **kwargs):
        raise error

    monkeypatch.setattr(
        wallet_module,
        "insert_ledger_entry",
        failing_ledger,
    )

    payload = {
        "operation_id": "rollback-" + type(error).__name__,
        "sender_wallet": sender_id,
        "receiver_wallet": receiver_id,
        "amount": 30,
    }

    with pytest.raises(type(error)):
        client.post("/wallets/transfers", json=payload)

    with get_connection() as conn:
        sender = conn.execute(
            "SELECT balance_minor_units FROM wallets WHERE wallet_id = ?",
            (sender_id,),
        ).fetchone()

        receiver = conn.execute(
            "SELECT balance_minor_units FROM wallets WHERE wallet_id = ?",
            (receiver_id,),
        ).fetchone()

        operation = conn.execute(
            "SELECT operation_id FROM transfer_operations WHERE operation_id = ?",
            (payload["operation_id"],),
        ).fetchone()

        ledger = conn.execute(
            "SELECT * FROM ledger_entries WHERE operation_id = ?",
            (payload["operation_id"],),
        ).fetchall()

    assert sender["balance_minor_units"] == 10000
    assert receiver["balance_minor_units"] == 0
    assert operation is None
    assert ledger == []


def test_duplicate_transfer_is_rejected_before_balance_check(client):
    from app.database import get_connection

    sender = "idempotency-sender-001"
    receiver = "idempotency-receiver-001"

    create_test_wallet(client, sender)
    create_test_wallet(client, receiver)

    with get_connection() as conn:
        conn.execute(
            "UPDATE wallets SET balance_minor_units = 1000 WHERE wallet_id = ?",
            (sender,),
        )

    payload = {
        "operation_id": "idempotency-operation-001",
        "sender_wallet": sender,
        "receiver_wallet": receiver,
        "amount": 10,
    }

    first = client.post("/wallets/transfers", json=payload)
    assert first.status_code == 200

    with get_connection() as conn:
        conn.execute(
            "UPDATE wallets SET balance_minor_units = 0 WHERE wallet_id = ?",
            (sender,),
        )

    retry = client.post("/wallets/transfers", json=payload)

    assert retry.status_code == 409
    assert retry.json()["detail"] == "Operation already processed"


def test_migrate_transaction_and_payment_amounts():
    from app.database import migrate_financial_amounts

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row

    conn.executescript(
        """
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY,
            amount REAL NOT NULL
        );

        INSERT INTO transactions (amount)
        VALUES (12.34), (0.01), (999.99);

        CREATE TABLE payment_events (
            id INTEGER PRIMARY KEY,
            amount REAL NOT NULL
        );

        INSERT INTO payment_events (amount)
        VALUES (25.75), (100.10);
        """
    )

    migrate_financial_amounts(conn)

    transactions = conn.execute(
        "SELECT amount_minor_units FROM transactions ORDER BY id"
    ).fetchall()

    payments = conn.execute(
        "SELECT amount_minor_units FROM payment_events ORDER BY id"
    ).fetchall()

    assert [row["amount_minor_units"] for row in transactions] == [
        1234, 1, 99999
    ]

    assert [row["amount_minor_units"] for row in payments] == [
        2575, 10010
    ]

    conn.close()


def test_financial_migration_is_idempotent():
    from app.database import migrate_financial_amounts

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row

    conn.executescript(
        """
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY,
            amount REAL NOT NULL
        );

        INSERT INTO transactions (amount)
        VALUES (12.34);
        """
    )

    migrate_financial_amounts(conn)

    conn.execute(
        """
        UPDATE transactions
        SET amount_minor_units = 9999
        WHERE id = 1
        """
    )

    migrate_financial_amounts(conn)

    row = conn.execute(
        "SELECT amount_minor_units FROM transactions WHERE id = 1"
    ).fetchone()

    assert row["amount_minor_units"] == 9999

    conn.close()



@pytest.mark.parametrize("amount", ["NaN", "Infinity", "-Infinity", "0", "-1"])
def test_amount_conversion_rejects_non_finite_or_non_positive_values(amount):
    from fastapi import HTTPException
    from app.money import to_minor_units

    with pytest.raises(HTTPException) as exc:
        to_minor_units(Decimal(amount))

    assert exc.value.status_code == 422



def test_wallet_input_is_trimmed(client):
    response = client.post(
        "/wallets",
        json={"wallet_id": "  trimmed-wallet  ", "owner": "  demo owner  "},
    )
    assert response.status_code == 200
    assert response.json()["wallet_id"] == "trimmed-wallet"
    assert response.json()["owner"] == "demo owner"


def test_document_rejects_blank_content(client):
    response = client.post(
        "/knowledge/documents",
        json={"title": "Blank", "content": "   "},
    )
    assert response.status_code == 422
