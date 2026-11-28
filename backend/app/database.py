import sqlite3
from contextlib import contextmanager

from app import config


@contextmanager
def db_connection():
    """Open a database connection, commit on success, roll back on error, always close."""
    config.DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(config.DATABASE_PATH)
    connection.row_factory = sqlite3.Row  # rows behave like dictionaries
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db():
    """Create the tables if they don't exist yet. Safe to run on every startup."""
    with db_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                document_id TEXT PRIMARY KEY,
                filename    TEXT NOT NULL,
                page_count  INTEGER NOT NULL,
                chunk_count INTEGER NOT NULL,
                uploaded_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS chunks (
                chunk_id     TEXT PRIMARY KEY,
                document_id  TEXT NOT NULL,
                filename     TEXT NOT NULL,
                page_number  INTEGER NOT NULL,
                chunk_index  INTEGER NOT NULL,
                text         TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents (document_id)
                    ON DELETE CASCADE
            )
            """
        )
        # One vector per chunk. We store the model name too, because vectors from
        # different models cannot be compared with each other.
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS chunk_embeddings (
                chunk_id    TEXT PRIMARY KEY,
                model_name  TEXT NOT NULL,
                embedding   BLOB NOT NULL,
                FOREIGN KEY (chunk_id) REFERENCES chunks (chunk_id)
                    ON DELETE CASCADE
            )
            """
        )
