
import os
import sqlite3
import uuid

from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone

from medifact.db.schema import SCHEMA, SCHEMA_VERSION


APP_DIR = Path(__file__).resolve().parents[2]

DB_PATH = Path(
    os.getenv("MEDIFACT_DB_PATH", str(APP_DIR / "medifact.db"))
)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id():
    return str(uuid.uuid4())


@contextmanager
def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    with get_connection() as connection:

        # Create tables that do not already exist.
        connection.executescript(SCHEMA)

        # Additive migration for older prototype databases.
        prescription_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(prescriptions)"
            ).fetchall()
        }

        if "verification_status" not in prescription_columns:
            connection.execute(
                """
                ALTER TABLE prescriptions
                ADD COLUMN verification_status TEXT
                DEFAULT 'Unverified'
                """
            )

        connection.execute(
            """
            INSERT OR IGNORE INTO app_metadata (key, value)
            VALUES ('schema_version', ?)
            """,
            (str(SCHEMA_VERSION),)
        )


def fetch_one(query, params=()):
    with get_connection() as connection:
        row = connection.execute(query, params).fetchone()
        return dict(row) if row else None


def fetch_all(query, params=()):
    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def execute(query, params=()):
    with get_connection() as connection:
        cursor = connection.execute(query, params)
        return cursor.lastrowid


def get_dataframe(query, params=()):
    import pandas as pd

    with get_connection() as connection:
        return pd.read_sql_query(
            query,
            connection,
            params=params
        )


def log_action(
    action,
    entity_type=None,
    entity_id=None,
    details=None,
    user_name="System"
):
    import json

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO audit_log (
                id,
                user_name,
                action,
                entity_type,
                entity_id,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_id(),
                user_name,
                action,
                entity_type,
                entity_id,
                json.dumps(details or {}),
                now()
            )
        )
