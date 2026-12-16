"""Resilient HTTP GET helper with exponential backoff for flaky upstream APIs."""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


def get_with_retry(
    client: httpx.Client,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    retries: int = 3,
    backoff_seconds: float = 2.0,
) -> httpx.Response:
    """Perform an HTTP GET with exponential backoff on transient network or 5xx/429 errors."""
    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            return resp
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status not in RETRYABLE_STATUS_CODES or attempt == retries:
                raise
            last_exc = exc
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            if attempt == retries:
                raise
            last_exc = exc

        sleep_for = backoff_seconds * (2 ** (attempt - 1))
        logger.warning(
            "Transient HTTP error on %s (attempt %d/%d): %s — retrying in %.1fs",
            url,
            attempt,
            retries,
            last_exc,
            sleep_for,
        )
        if sleep_for > 0:
            time.sleep(sleep_for)

    assert last_exc is not None
    raise last_exc
