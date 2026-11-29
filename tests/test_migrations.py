"""Runs the Alembic migration on a throwaway SQLite file and checks it against the models."""
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from app.db import models  # noqa: F401
from app.db.base import Base

ROOT = Path(__file__).resolve().parents[1]
TABLES = {"conversations", "messages", "activity_events"}


def _config(url: str) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return cfg


def test_upgrade_matches_models_enforces_checks_and_downgrades(tmp_path):
    url = f"sqlite:///{(tmp_path / 'migration.db').as_posix()}"
    cfg = _config(url)
    command.upgrade(cfg, "head")

    engine = create_engine(url)
    try:
        assert TABLES <= set(inspect(engine).get_table_names())

        with engine.connect() as conn:
            # compare_type is off: SQLite reflects UUID/JSON/datetime columns with different type names.
            diff = compare_metadata(MigrationContext.configure(conn, opts={"compare_type": False}), Base.metadata)
        assert diff == [], f"migration and models disagree: {diff}"

        with pytest.raises(IntegrityError):  # the CHECK constraint from the migration is live
            with engine.begin() as conn:
                conn.execute(text("INSERT INTO conversations (id, title, source, tags) VALUES ('a' || hex(randomblob(15)), 't', 'bard', '[]')"))

        command.downgrade(cfg, "base")
        assert set(inspect(engine).get_table_names()) <= {"alembic_version"}
    finally:
        engine.dispose()
