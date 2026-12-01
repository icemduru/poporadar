"""FastAPI dependency providers."""

from __future__ import annotations

from collections.abc import Iterator

import psycopg

from src.db.connection import get_connection


def get_db() -> Iterator[psycopg.Connection]:
    """Yield a PostgreSQL connection per request."""
    with get_connection() as conn:
        yield conn
