"""Unit tests for transient HTTP retry behavior."""

from __future__ import annotations

import httpx
import pytest

from src.ingestion.http import get_with_retry


def test_get_with_retry_recovers_from_503() -> None:
    attempts = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            return httpx.Response(503, text="Service Unavailable")
        return httpx.Response(200, json={"ok": True})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    resp = get_with_retry(client, "https://example.test/data", retries=3, backoff_seconds=0.0)
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}
    assert attempts == 3


def test_get_with_retry_does_not_retry_404() -> None:
    attempts = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(404, text="Not Found")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(httpx.HTTPStatusError):
        get_with_retry(client, "https://example.test/missing", retries=3, backoff_seconds=0.0)
    assert attempts == 1


def test_get_with_retry_raises_after_exhausting_502() -> None:
    attempts = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(502, text="Bad Gateway")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(httpx.HTTPStatusError):
        get_with_retry(client, "https://example.test/flaky", retries=3, backoff_seconds=0.0)
    assert attempts == 3
