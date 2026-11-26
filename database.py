import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parent / "forensics_cases.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS cases (
                case_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                analyst TEXT NOT NULL,
                description TEXT,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS evidence (
                evidence_id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                sha256 TEXT NOT NULL,
                added_at TEXT NOT NULL,
                FOREIGN KEY (case_id) REFERENCES cases(case_id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS custody_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                evidence_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                handled_by TEXT NOT NULL,
                event_time TEXT NOT NULL,
                notes TEXT,
                FOREIGN KEY (evidence_id) REFERENCES evidence(evidence_id)
                    ON DELETE CASCADE
            )
        """)


def save_case(case_id, title, analyst, description, created_at):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO cases (
                case_id, title, analyst, description, created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (case_id, title, analyst, description, created_at),
        )


def load_cases():
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT case_id, title, analyst, description, created_at
            FROM cases
            ORDER BY created_at DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]


def save_evidence(case_id, filename, file_size, sha256, added_at):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO evidence (
                case_id, filename, file_size, sha256, added_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (case_id, filename, file_size, sha256, added_at),
        )

        return cursor.lastrowid


def load_evidence():
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT evidence_id, case_id, filename, file_size, sha256, added_at
            FROM evidence
            ORDER BY added_at DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]


def save_custody_event(evidence_id, action, handled_by, event_time, notes):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO custody_events (
                evidence_id, action, handled_by, event_time, notes
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (evidence_id, action, handled_by, event_time, notes),
        )


def load_custody_events():
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                custody_events.event_id,
                custody_events.evidence_id,
                evidence.case_id,
                evidence.filename,
                custody_events.action,
                custody_events.handled_by,
                custody_events.event_time,
                custody_events.notes
            FROM custody_events
            JOIN evidence
                ON evidence.evidence_id = custody_events.evidence_id
            ORDER BY custody_events.event_time DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]