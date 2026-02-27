import sqlite3
from contextlib import contextmanager
from pathlib import Path

from src.config import DB_PATH, DEFAULT_USER_EMAIL, DEFAULT_USER_NAME


def _dict_factory(cursor, row):
    """Return rows as dictionaries for predictable downstream handling."""
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


@contextmanager
def get_connection(db_path: Path = DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = _dict_factory
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Initialize all tables and indexes required by the finance system."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                txn_type TEXT NOT NULL CHECK (txn_type IN ('income', 'expense')),
                category TEXT NOT NULL,
                amount REAL NOT NULL CHECK (amount >= 0),
                notes TEXT,
                txn_date TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS category_budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                monthly_limit REAL NOT NULL CHECK (monthly_limit >= 0),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, category),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                setting_key TEXT NOT NULL,
                setting_value TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, setting_key),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
            """
        )

        conn.execute("CREATE INDEX IF NOT EXISTS idx_transactions_user_date ON transactions(user_id, txn_date);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_transactions_user_type_date ON transactions(user_id, txn_type, txn_date);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_transactions_user_category_date ON transactions(user_id, category, txn_date);")

        conn.execute(
            """
            INSERT OR IGNORE INTO users (email, full_name)
            VALUES (?, ?);
            """,
            (DEFAULT_USER_EMAIL, DEFAULT_USER_NAME),
        )


def run_query(query: str, params: tuple = ()) -> list[dict]:
    with get_connection() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def run_command(query: str, params: tuple = ()) -> int:
    with get_connection() as conn:
        cur = conn.execute(query, params)
        return cur.lastrowid
