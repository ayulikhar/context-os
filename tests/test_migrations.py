"""Runs the Alembic migrations on a throwaway SQLite file and checks them against the models."""
import uuid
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
TABLES = {"conversations", "messages", "activity_events", "users", "workspaces", "workspace_members", "api_tokens", "audit_log"}


def _config(url: str) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return cfg


def _hex() -> str:
    return uuid.uuid4().hex  # how SQLite stores a UUID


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

        with engine.connect() as conn:
            ws = conn.execute(text("SELECT id FROM workspaces")).scalar()
        with pytest.raises(IntegrityError):  # the CHECK constraint survived the table rebuilds
            with engine.begin() as conn:
                conn.execute(
                    text("INSERT INTO conversations (id, workspace_id, title, source, tags) VALUES (:i, :w, 't', 'bard', '[]')"),
                    {"i": _hex(), "w": ws},
                )

        command.downgrade(cfg, "base")
        assert set(inspect(engine).get_table_names()) <= {"alembic_version"}
    finally:
        engine.dispose()


def test_existing_rows_are_backfilled_into_the_local_workspace(tmp_path):
    """Data created before multi-tenancy must survive 0002 and end up in one personal workspace."""
    url = f"sqlite:///{(tmp_path / 'backfill.db').as_posix()}"
    cfg = _config(url)
    command.upgrade(cfg, "0001")

    conv_id, msg1, msg2, act = _hex(), _hex(), _hex(), _hex()
    engine = create_engine(url)
    try:
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO conversations (id, title, source, tags) VALUES (:c, 'Old chat', 'claude', '[]')"), {"c": conv_id}
            )
            for mid, pos in ((msg1, 0), (msg2, 1)):
                conn.execute(
                    text("INSERT INTO messages (id, conversation_id, role, content, position) VALUES (:m, :c, 'user', 'hello', :p)"),
                    {"m": mid, "c": conv_id, "p": pos},
                )
            conn.execute(text("INSERT INTO activity_events (id, kind, description) VALUES (:a, 'search', 'Searched')"), {"a": act})

        command.upgrade(cfg, "head")

        with engine.connect() as conn:
            users = conn.execute(text("SELECT email FROM users")).scalars().all()
            workspaces = conn.execute(text("SELECT id, kind, owner_user_id FROM workspaces")).all()
            members = conn.execute(text("SELECT role FROM workspace_members")).scalars().all()
            conv_ws = conn.execute(text("SELECT workspace_id FROM conversations")).scalars().all()
            msg_ws = conn.execute(text("SELECT workspace_id FROM messages")).scalars().all()
            act_ws = conn.execute(text("SELECT workspace_id FROM activity_events")).scalars().all()
        assert users == ["local@contextos.invalid"] and members == ["owner"]
        assert len(workspaces) == 1 and workspaces[0][1] == "personal"
        ws = workspaces[0][0]
        assert conv_ws == [ws] and msg_ws == [ws, ws] and act_ws == [ws]
        assert len(msg_ws) == 2  # nothing lost
    finally:
        engine.dispose()


def test_downgrade_from_0002_keeps_the_data(tmp_path):
    url = f"sqlite:///{(tmp_path / 'down.db').as_posix()}"
    cfg = _config(url)
    command.upgrade(cfg, "head")
    engine = create_engine(url)
    try:
        with engine.begin() as conn:
            ws = conn.execute(text("SELECT id FROM workspaces")).scalar()
            cid = _hex()
            conn.execute(
                text("INSERT INTO conversations (id, workspace_id, title, source, tags) VALUES (:c, :w, 'Keep me', 'gemini', '[]')"),
                {"c": cid, "w": ws},
            )
            conn.execute(
                text("INSERT INTO messages (id, workspace_id, conversation_id, role, content, position) VALUES (:m, :w, :c, 'user', 'x', 0)"),
                {"m": _hex(), "w": ws, "c": cid},
            )
        command.downgrade(cfg, "0001")
        insp = inspect(engine)
        assert "workspaces" not in insp.get_table_names()
        assert "workspace_id" not in {c["name"] for c in insp.get_columns("conversations")}
        with engine.connect() as conn:
            assert conn.execute(text("SELECT title FROM conversations")).scalars().all() == ["Keep me"]
            assert conn.execute(text("SELECT count(*) FROM messages")).scalar() == 1
    finally:
        engine.dispose()
