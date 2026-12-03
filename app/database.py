"""SQLite helpers for the wallet API."""

import os
import sqlite3
from pathlib import Path


DEFAULT_DATABASE_PATH = Path(__file__).resolve().parent.parent / "wallet.db"


def get_database_path() -> str:
    """Return the configured database path (also overridable in tests)."""
    return os.environ.get("WALLET_DATABASE_PATH", str(DEFAULT_DATABASE_PATH))


def connect(database_path: str | None = None) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path or get_database_path(), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(database_path: str | None = None) -> None:
    with connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                balance_paise INTEGER NOT NULL DEFAULT 0 CHECK (balance_paise >= 0)
            )
            """
        )

