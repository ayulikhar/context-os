"""identity and tenancy: users, workspaces, members, api tokens, audit log; scope existing data to a workspace

Revision ID: 0002
Revises: 0001

Existing rows are moved into a new personal workspace owned by a built-in local user, then workspace_id becomes
NOT NULL. `messages` switch from a single-column foreign key to the composite (workspace_id, conversation_id), so a
message can never sit in a different workspace than its conversation.
"""
import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

JSON_LIST = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")
JSON_DOC = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")

# Same as app.db.base.NAMING_CONVENTION, copied so this migration never changes when the app code does.
NAMING = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

LOCAL_EMAIL = "local@contextos.invalid"


def _now_default():
    return sa.func.now()


def upgrade() -> None:
    # ---- new tables -------------------------------------------------------------------------------------------
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("display_name", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_now_default(), nullable=False),
        sa.Column("disabled_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_table(
        "workspaces",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_now_default(), nullable=False),
        sa.CheckConstraint("kind IN ('personal', 'team')", name=op.f("ck_workspaces_kind_valid")),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], name=op.f("fk_workspaces_owner_user_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspaces")),
    )
    op.create_table(
        "workspace_members",
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_now_default(), nullable=False),
        sa.CheckConstraint("role IN ('owner', 'member', 'viewer')", name=op.f("ck_workspace_members_role_valid")),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], name=op.f("fk_workspace_members_workspace_id_workspaces"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_workspace_members_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("workspace_id", "user_id", name=op.f("pk_workspace_members")),
    )
    op.create_index("ix_workspace_members_user_id", "workspace_members", ["user_id"])
    op.create_table(
        "api_tokens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("token_prefix", sa.String(length=16), nullable=False),
        sa.Column("scopes", JSON_LIST, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_now_default(), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], name=op.f("fk_api_tokens_workspace_id_workspaces"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_api_tokens_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_api_tokens")),
        sa.UniqueConstraint("token_hash", name="uq_api_tokens_token_hash"),
    )
    op.create_index("ix_api_tokens_workspace_id", "api_tokens", ["workspace_id"])
    op.create_table(
        "audit_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=True),
        sa.Column("actor_type", sa.String(length=16), nullable=False),
        sa.Column("actor_id", sa.String(length=64), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=True),
        sa.Column("resource_id", sa.String(length=64), nullable=True),
        sa.Column("meta", JSON_DOC, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_now_default(), nullable=False),
        sa.CheckConstraint("actor_type IN ('user', 'token', 'system')", name=op.f("ck_audit_log_actor_type_valid")),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], name=op.f("fk_audit_log_workspace_id_workspaces"), ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_log")),
    )
    op.create_index("ix_audit_log_workspace_created", "audit_log", ["workspace_id", "created_at"])

    # ---- the built-in local user and personal workspace --------------------------------------------------------
    users = sa.table(
        "users",
        sa.column("id", sa.Uuid()), sa.column("email", sa.String()), sa.column("display_name", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    workspaces = sa.table(
        "workspaces",
        sa.column("id", sa.Uuid()), sa.column("name", sa.String()), sa.column("kind", sa.String()),
        sa.column("owner_user_id", sa.Uuid()), sa.column("created_at", sa.DateTime(timezone=True)),
    )
    members = sa.table(
        "workspace_members",
        sa.column("workspace_id", sa.Uuid()), sa.column("user_id", sa.Uuid()), sa.column("role", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    user_id, workspace_id, now = uuid.uuid4(), uuid.uuid4(), datetime.now(timezone.utc)
    op.bulk_insert(users, [{"id": user_id, "email": LOCAL_EMAIL, "display_name": "Local user", "created_at": now}])
    op.bulk_insert(
        workspaces,
        [{"id": workspace_id, "name": "Personal", "kind": "personal", "owner_user_id": user_id, "created_at": now}],
    )
    op.bulk_insert(members, [{"workspace_id": workspace_id, "user_id": user_id, "role": "owner", "created_at": now}])

    # ---- add workspace_id, backfill, then tighten --------------------------------------------------------------
    for table in ("conversations", "messages", "activity_events"):
        op.add_column(table, sa.Column("workspace_id", sa.Uuid(), nullable=True))
        op.execute(
            sa.text(f"UPDATE {table} SET workspace_id = :ws").bindparams(sa.bindparam("ws", workspace_id, type_=sa.Uuid()))
        )

    with op.batch_alter_table("conversations", naming_convention=NAMING) as batch:
        batch.alter_column("workspace_id", existing_type=sa.Uuid(), nullable=False)
        batch.create_foreign_key(
            op.f("fk_conversations_workspace_id_workspaces"), "workspaces", ["workspace_id"], ["id"], ondelete="CASCADE"
        )
        batch.create_unique_constraint("uq_conversations_workspace_id_id", ["workspace_id", "id"])
    op.drop_index("ix_conversations_created_at", table_name="conversations")
    op.drop_index("ix_conversations_source_created_at", table_name="conversations")
    op.create_index("ix_conversations_ws_created_at", "conversations", ["workspace_id", "created_at"])
    op.create_index("ix_conversations_ws_source_created_at", "conversations", ["workspace_id", "source", "created_at"])

    with op.batch_alter_table("messages", naming_convention=NAMING) as batch:
        batch.alter_column("workspace_id", existing_type=sa.Uuid(), nullable=False)
        batch.drop_constraint("fk_messages_conversation_id_conversations", type_="foreignkey")
        batch.create_foreign_key(
            op.f("fk_messages_workspace_id_conversations"), "conversations",
            ["workspace_id", "conversation_id"], ["workspace_id", "id"], ondelete="CASCADE",
        )

    with op.batch_alter_table("activity_events", naming_convention=NAMING) as batch:
        batch.alter_column("workspace_id", existing_type=sa.Uuid(), nullable=False)
        batch.create_foreign_key(
            op.f("fk_activity_events_workspace_id_workspaces"), "workspaces", ["workspace_id"], ["id"], ondelete="CASCADE"
        )
    op.drop_index("ix_activity_events_created_at", table_name="activity_events")
    op.create_index("ix_activity_events_ws_created_at", "activity_events", ["workspace_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_activity_events_ws_created_at", table_name="activity_events")
    op.create_index("ix_activity_events_created_at", "activity_events", ["created_at"])
    with op.batch_alter_table("activity_events", naming_convention=NAMING) as batch:
        batch.drop_constraint("fk_activity_events_workspace_id_workspaces", type_="foreignkey")
        batch.drop_column("workspace_id")

    with op.batch_alter_table("messages", naming_convention=NAMING) as batch:
        batch.drop_constraint("fk_messages_workspace_id_conversations", type_="foreignkey")
        batch.create_foreign_key(
            op.f("fk_messages_conversation_id_conversations"), "conversations", ["conversation_id"], ["id"], ondelete="CASCADE"
        )
        batch.drop_column("workspace_id")

    op.drop_index("ix_conversations_ws_source_created_at", table_name="conversations")
    op.drop_index("ix_conversations_ws_created_at", table_name="conversations")
    with op.batch_alter_table("conversations", naming_convention=NAMING) as batch:
        batch.drop_constraint("uq_conversations_workspace_id_id", type_="unique")
        batch.drop_constraint("fk_conversations_workspace_id_workspaces", type_="foreignkey")
        batch.drop_column("workspace_id")
    op.create_index("ix_conversations_created_at", "conversations", ["created_at"])
    op.create_index("ix_conversations_source_created_at", "conversations", ["source", "created_at"])

    op.drop_index("ix_audit_log_workspace_created", table_name="audit_log")
    op.drop_table("audit_log")
    op.drop_index("ix_api_tokens_workspace_id", table_name="api_tokens")
    op.drop_table("api_tokens")
    op.drop_index("ix_workspace_members_user_id", table_name="workspace_members")
    op.drop_table("workspace_members")
    op.drop_table("workspaces")
    op.drop_table("users")
