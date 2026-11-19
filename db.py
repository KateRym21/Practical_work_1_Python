"""Проста база SQLite: список «хочу» та переглянуте/прочитане з оцінками."""
import sqlite3
from contextlib import contextmanager

DB_PATH = "bot.db"


@contextmanager
def _db():
    conn = sqlite3.connect(DB_PATH)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init() -> None:
    with _db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                user_id INTEGER NOT NULL,
                kind    TEXT    NOT NULL,   -- 'movie' або 'book'
                ext_id  TEXT    NOT NULL,   -- id в TMDB / Google Books
                title   TEXT    NOT NULL,
                status  TEXT    NOT NULL DEFAULT 'want',  -- 'want' або 'done'
                rating  INTEGER,
                PRIMARY KEY (user_id, kind, ext_id)
            )
            """
        )


def add_want(user_id: int, kind: str, ext_id: str, title: str) -> None:
    with _db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO items (user_id, kind, ext_id, title) VALUES (?, ?, ?, ?)",
            (user_id, kind, ext_id, title),
        )


def mark_done(user_id: int, kind: str, ext_id: str, title: str, rating: int) -> None:
    with _db() as conn:
        conn.execute(
            """
            INSERT INTO items (user_id, kind, ext_id, title, status, rating)
            VALUES (?, ?, ?, ?, 'done', ?)
            ON CONFLICT(user_id, kind, ext_id)
            DO UPDATE SET status = 'done', rating = excluded.rating
            """,
            (user_id, kind, ext_id, title, rating),
        )


def known_ids(user_id: int, kind: str) -> set[str]:
    """Усе, що користувач уже додав або оцінив, щоб не радити це знову."""
    with _db() as conn:
        rows = conn.execute(
            "SELECT ext_id FROM items WHERE user_id = ? AND kind = ?",
            (user_id, kind),
        ).fetchall()
    return {r[0] for r in rows}


def get_list(user_id: int, status: str) -> list[tuple]:
    with _db() as conn:
        return conn.execute(
            "SELECT kind, title, rating FROM items WHERE user_id = ? AND status = ? ORDER BY rowid DESC",
            (user_id, status),
        ).fetchall()