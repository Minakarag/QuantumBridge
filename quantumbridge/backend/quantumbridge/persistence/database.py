"""Engine/session management for the local SQLite database."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from .orm import Base

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "quantumbridge.db"


def database_url() -> str:
    """Resolve the database URL from ``QUANTUMBRIDGE_DATABASE_URL`` or the default path."""
    url = os.environ.get("QUANTUMBRIDGE_DATABASE_URL")
    if url:
        return url
    DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{DEFAULT_DB_PATH}"


def _enable_sqlite_foreign_keys(dbapi_connection, _record) -> None:  # pragma: no cover - driver hook
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def make_engine(url: str | None = None) -> Engine:
    url = url or database_url()
    kwargs: dict = {}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if url in ("sqlite://", "sqlite:///:memory:"):
            from sqlalchemy.pool import StaticPool

            kwargs["poolclass"] = StaticPool
    engine = create_engine(url, **kwargs)
    if url.startswith("sqlite"):
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    return engine


def init_db(engine: Engine) -> None:
    """Create tables if they do not exist.

    The prototype uses ``create_all``; schema migrations (Alembic) are a roadmap item.
    """
    Base.metadata.create_all(engine)


class Database:
    def __init__(self, url: str | None = None):
        self.engine = make_engine(url)
        init_db(self.engine)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)

    def session(self) -> Iterator[Session]:
        with self.session_factory() as session:
            yield session
