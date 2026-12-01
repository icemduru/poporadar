"""PostgreSQL connection helper built on psycopg3."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import psycopg

from src.config import settings


@contextmanager
def get_connection(database_url: str | None = None) -> Iterator[psycopg.Connection]:
    """Open a PostgreSQL connection, committing on clean exit and rolling back on error."""
    dsn = database_url or settings.database_url
    with psycopg.connect(dsn) as conn:
        yield conn
