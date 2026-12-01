"""Vercel Python Serverless Function entrypoint for FastAPI."""

from src.api.main import app

__all__ = ["app"]
