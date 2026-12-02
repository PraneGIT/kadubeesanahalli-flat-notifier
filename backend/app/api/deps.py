"""Shared FastAPI dependencies for database connections."""

from __future__ import annotations

import sqlite3
from typing import Generator

from fastapi import Request

from app.db import get_connection


def get_db(request: Request) -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection configured for the app's db_path and close it afterward."""
    db_path = getattr(request.app.state, "db_path", None)
    conn = get_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()
