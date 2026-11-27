import os
import sqlite3

DB_PATH = os.getenv("DB_PATH", "financial_infrastructure.db")


class ClosingConnection(sqlite3.Connection):
    """SQLite connection that commits/rolls back and always closes on exit."""

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def get_connection():
    connection = sqlite3.connect(
        DB_PATH,
        timeout=30,
        factory=ClosingConnection,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _columns(conn, table_name):
    return {
        row["name"]
        for row in conn.execute(
            f"PRAGMA table_info({table_name})"
        ).fetchall()
    }


def migrate_wallet_amounts(conn):
    """
    Migrate wallet and ledger amounts to integer minor units.
    Legacy REAL columns are retained for compatibility.
    """

    wallet_columns = _columns(conn, "wallets")

    if "balance_minor_units" not in wallet_columns:
        conn.execute(
            """
            ALTER TABLE wallets
            ADD COLUMN balance_minor_units INTEGER NOT NULL DEFAULT 0
            """
        )

        if "balance" in wallet_columns:
            conn.execute(
                """
                UPDATE wallets
                SET balance_minor_units =
                    CAST(ROUND(balance * 100) AS INTEGER)
                """
            )

    ledger_columns = _columns(conn, "ledger_entries")

    if "amount_minor_units" not in ledger_columns:
        conn.execute(
            """
            ALTER TABLE ledger_entries
            ADD COLUMN amount_minor_units INTEGER NOT NULL DEFAULT 0
            """
        )

        if "amount" in ledger_columns:
            conn.execute(
                """
                UPDATE ledger_entries
                SET amount_minor_units =
                    CAST(ROUND(amount * 100) AS INTEGER)
                """
            )


def migrate_financial_amounts(conn):
    """
    Add integer minor-unit columns to transactions and payment_events.

    Existing REAL amounts are converted once. Legacy columns remain
    available for backward compatibility.
    """

    tables = ("transactions", "payment_events")

    for table_name in tables:
        table_exists = conn.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table' AND name = ?
            """,
            (table_name,),
        ).fetchone()

        if not table_exists:
            continue

        columns = _columns(conn, table_name)

        if "amount_minor_units" not in columns:
            conn.execute(
                f"""
                ALTER TABLE {table_name}
                ADD COLUMN amount_minor_units INTEGER NOT NULL DEFAULT 0
                """
            )

            if "amount" in columns:
                conn.execute(
                    f"""
                    UPDATE {table_name}
                    SET amount_minor_units =
                        CAST(ROUND(amount * 100) AS INTEGER)
                    """
                )


def init_db():
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tx_hash TEXT UNIQUE NOT NULL,
                asset TEXT NOT NULL,
                sender TEXT NOT NULL,
                receiver TEXT NOT NULL,
                amount REAL NOT NULL,
                amount_minor_units INTEGER NOT NULL DEFAULT 0,
                risk_score INTEGER DEFAULT 0,
                status TEXT DEFAULT 'observed',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS wallets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                wallet_id TEXT UNIQUE NOT NULL,
                owner TEXT NOT NULL,
                balance_minor_units INTEGER NOT NULL DEFAULT 0,
                status TEXT DEFAULT 'active'
            );

            CREATE TABLE IF NOT EXISTS ledger_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operation_id TEXT NOT NULL,
                wallet_id TEXT NOT NULL,
                entry_type TEXT NOT NULL
                    CHECK(entry_type IN ('debit', 'credit')),
                amount_minor_units INTEGER NOT NULL
                    CHECK(amount_minor_units > 0),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS payment_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT UNIQUE NOT NULL,
                payment_reference TEXT NOT NULL,
                amount REAL NOT NULL,
                amount_minor_units INTEGER NOT NULL DEFAULT 0,
                status TEXT DEFAULT 'received'
            );

            CREATE TABLE IF NOT EXISTS security_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                severity TEXT NOT NULL,
                detail TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT DEFAULT 'general'
            );

            CREATE TABLE IF NOT EXISTS transfer_operations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operation_id TEXT UNIQUE NOT NULL,
                sender_wallet TEXT NOT NULL,
                receiver_wallet TEXT NOT NULL,
                amount_minor_units INTEGER NOT NULL
                    CHECK(amount_minor_units > 0),
                status TEXT NOT NULL DEFAULT 'completed',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        migrate_wallet_amounts(conn)
        migrate_financial_amounts(conn)

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_ledger_wallet_id
            ON ledger_entries(wallet_id)
            """
        )

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_ledger_operation_id
            ON ledger_entries(operation_id)
            """
        )
