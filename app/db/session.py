"""Database wiring is built from the *application's* settings, not from module globals.

`create_app()` builds one engine and session factory per app and stores them on `app.state`;
`get_db` reads them from the current request. Two apps (or a test app) therefore never share a database
by accident, and `app.state.settings` is the single source of truth.
"""
from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings


def build_engine(settings: Settings) -> Engine:
    # create_engine() does not connect; the first query does.
    return create_engine(settings.database_url, echo=settings.sql_echo, pool_pre_ping=True)


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    # expire_on_commit=False lets us return freshly created objects after commit without a reload.
    return sessionmaker(bind=engine, expire_on_commit=False)


def get_db(request: Request) -> Iterator[Session]:
    """FastAPI dependency. Handlers commit explicitly; anything uncommitted is rolled back on close."""
    with request.app.state.session_factory() as session:
        yield session
