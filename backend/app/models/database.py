"""Database access for local SQLite and hosted Neon PostgreSQL."""

from enum import Enum
import os
from pathlib import Path
import sqlite3
from typing import Any, Iterable, Optional


DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DATABASE_URL_UNPOOLED = os.getenv("DATABASE_URL_UNPOOLED", "").strip()
DATABASE_PATH = Path(
    os.getenv(
        "MENTAL_HEALTH_DB_PATH",
        str(Path(__file__).parent.parent.parent / "mental_health.db"),
    )
).resolve()


def _normalise_parameters(parameters: Optional[Iterable[Any]]) -> Optional[tuple[Any, ...]]:
    if parameters is None:
        return None
    return tuple(value.value if isinstance(value, Enum) else value for value in parameters)


class PostgresCursor:
    """Small DB-API compatibility layer for the app's existing parameterized SQL."""

    dialect = "postgres"

    def __init__(self, cursor: Any):
        self._cursor = cursor

    def execute(self, query: str, parameters: Optional[Iterable[Any]] = None) -> "PostgresCursor":
        translated_query = query.replace("?", "%s")
        normalised = _normalise_parameters(parameters)
        if normalised is None:
            self._cursor.execute(translated_query)
        else:
            self._cursor.execute(translated_query, normalised)
        return self

    def fetchone(self) -> Any:
        return self._cursor.fetchone()

    def fetchall(self) -> list[Any]:
        return self._cursor.fetchall()


class PostgresConnection:
    dialect = "postgres"

    def __init__(self, connection: Any):
        self._connection = connection

    def cursor(self) -> PostgresCursor:
        return PostgresCursor(self._connection.cursor())

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()

    def close(self) -> None:
        self._connection.close()


def _connect(*, for_migrations: bool = False):
    if DATABASE_URL:
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as error:
            raise RuntimeError("PostgreSQL support requires psycopg; install requirements.txt") from error

        connection_url = DATABASE_URL_UNPOOLED if for_migrations and DATABASE_URL_UNPOOLED else DATABASE_URL
        return PostgresConnection(psycopg.connect(connection_url, row_factory=dict_row))

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row
    return connection


def insert_and_get_id(cursor: Any, query: str, parameters: Iterable[Any]) -> int:
    """Execute an INSERT and return its generated primary key on either database."""
    if getattr(cursor, "dialect", "sqlite") == "postgres":
        cursor.execute(f"{query.strip().rstrip(';')} RETURNING id", parameters)
        return int(cursor.fetchone()["id"])

    cursor.execute(query, parameters)
    return int(cursor.lastrowid)


def init_db() -> None:
    """Create the application schema if it does not already exist."""
    connection = _connect(for_migrations=True)
    cursor = connection.cursor()
    postgres = getattr(connection, "dialect", "sqlite") == "postgres"
    primary_key = "BIGSERIAL PRIMARY KEY" if postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
    true_value = "TRUE" if postgres else "1"
    false_value = "FALSE" if postgres else "0"

    statements = [
        f"""
        CREATE TABLE IF NOT EXISTS users (
            id {primary_key},
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('student', 'counselor', 'teacher', 'admin')),
            first_name TEXT,
            last_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT {true_value}
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS student_profiles (
            id {primary_key},
            user_id BIGINT NOT NULL UNIQUE,
            student_id TEXT UNIQUE,
            major TEXT,
            academic_year INTEGER,
            gpa REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS counselor_profiles (
            id {primary_key},
            user_id BIGINT NOT NULL UNIQUE,
            specialization TEXT,
            license_number TEXT,
            office_location TEXT,
            availability_hours TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS mental_health_assessments (
            id {primary_key},
            user_id BIGINT NOT NULL,
            assessment_type TEXT CHECK(assessment_type IN ('PHQ-9', 'GAD-7', 'DASS-21')),
            score INTEGER NOT NULL,
            risk_level TEXT CHECK(risk_level IN ('low', 'moderate', 'high', 'severe')),
            responses TEXT,
            assessment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS chatbot_conversations (
            id {primary_key},
            user_id BIGINT NOT NULL,
            message TEXT NOT NULL,
            response TEXT NOT NULL,
            sentiment TEXT CHECK(sentiment IN ('positive', 'neutral', 'negative')),
            emotion_detected TEXT,
            session_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS counseling_sessions (
            id {primary_key},
            student_id BIGINT NOT NULL,
            counselor_id BIGINT NOT NULL,
            session_date TIMESTAMP,
            duration_minutes INTEGER,
            session_notes TEXT,
            risk_assessment TEXT,
            recommended_follow_up TEXT,
            status TEXT CHECK(status IN ('scheduled', 'completed', 'cancelled')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(student_id) REFERENCES users(id),
            FOREIGN KEY(counselor_id) REFERENCES users(id)
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS mental_health_predictions (
            id {primary_key},
            user_id BIGINT NOT NULL,
            depression_risk_score REAL,
            anxiety_risk_score REAL,
            stress_risk_score REAL,
            overall_risk_level TEXT CHECK(overall_risk_level IN ('low', 'moderate', 'high', 'severe')),
            prediction_reason TEXT,
            recommended_action TEXT,
            prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            reviewed_by_counselor_id BIGINT,
            reviewed_at TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(reviewed_by_counselor_id) REFERENCES users(id)
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS user_activity_log (
            id {primary_key},
            user_id BIGINT NOT NULL,
            activity_type TEXT NOT NULL,
            activity_description TEXT,
            metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS admin_reports (
            id {primary_key},
            created_by_id BIGINT NOT NULL,
            report_type TEXT NOT NULL,
            report_data TEXT,
            generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(created_by_id) REFERENCES users(id)
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS notifications (
            id {primary_key},
            user_id BIGINT NOT NULL,
            notification_type TEXT NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read BOOLEAN DEFAULT {false_value},
            action_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """,
    ]

    try:
        for statement in statements:
            cursor.execute(statement)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    location = "PostgreSQL" if postgres else str(DATABASE_PATH)
    print(f"Database initialized at {location}")


def get_db_connection():
    """Return a dictionary-row database connection for the active backend."""
    return _connect()


if __name__ == "__main__":
    init_db()
