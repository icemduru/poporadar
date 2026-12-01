"""Ordered SQL schema & view migration runner."""

from __future__ import annotations

from pathlib import Path

import psycopg

SQL_DIR = Path(__file__).resolve().parent.parent / "transforms" / "sql"


def apply_migrations(conn: psycopg.Connection) -> list[str]:
    """Execute all .sql files in src/transforms/sql/ in sorted order."""
    applied: list[str] = []
    sql_files = sorted(SQL_DIR.glob("*.sql"))
    with conn.cursor() as cur:
        for path in sql_files:
            cur.execute(path.read_text(encoding="utf-8"))
            applied.append(path.name)
    conn.commit()
    return applied
