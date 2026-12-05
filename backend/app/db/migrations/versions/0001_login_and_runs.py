"""Login and run folder tables (week 2, MVP items 4 and 5).

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def _id() -> sa.Column:
    return sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True)


def upgrade() -> None:
    op.create_table(
        "auth_event",
        _id(),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("result", sa.Text, nullable=False),
        sa.Column("at", TS, nullable=False),
        sa.Column("detail", sa.Text, nullable=False, server_default=""),
    )
    op.create_table(
        "pc_token",
        sa.Column("token_hash", sa.Text, primary_key=True),
        sa.Column("expires", TS, nullable=False),
        sa.Column("used_at", TS),
    )
    op.create_table(
        "auth_challenge",
        _id(),
        sa.Column("challenge", sa.Text, nullable=False, unique=True),
        sa.Column("purpose", sa.Text, nullable=False),
        sa.Column("expires", TS, nullable=False),
    )
    op.create_table(
        "passkey",
        sa.Column("credential_id", sa.Text, primary_key=True),
        sa.Column("public_key", sa.Text, nullable=False),
        sa.Column("sign_count", sa.BigInteger, nullable=False),
        sa.Column("transports", JSONB, nullable=False),
        sa.Column("label", sa.Text, nullable=False),
        sa.Column("created", TS, nullable=False),
        sa.Column("last_used", TS),
    )
    op.create_table(
        "auth_session",
        sa.Column("session_hash", sa.Text, primary_key=True),
        sa.Column("created", TS, nullable=False),
        sa.Column("expires", TS, nullable=False),
    )
    op.create_table(
        "recovery_code",
        sa.Column("code_hash", sa.Text, primary_key=True),
        sa.Column("used_at", TS),
    )
    op.create_table(
        "fresh_token",
        sa.Column("fresh_hash", sa.Text, primary_key=True),
        sa.Column("session_hash", sa.Text, nullable=False),
        sa.Column("expires", TS, nullable=False),
    )
    op.create_index("ix_fresh_token_session_hash", "fresh_token", ["session_hash"])
    op.create_table(
        "auth_failure",
        _id(),
        sa.Column("path", sa.Text, nullable=False),
        sa.Column("at", TS, nullable=False),
    )
    op.create_index("ix_auth_failure_path", "auth_failure", ["path"])
    op.create_table(
        "auth_lock",
        sa.Column("path", sa.Text, primary_key=True),
        sa.Column("until", TS, nullable=False),
    )
    op.create_table(
        "run",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("task", sa.Text, nullable=False),
        sa.Column("orchestrator", sa.Text, nullable=False),
        sa.Column("status", sa.Text, nullable=False),
        sa.Column("started", TS, nullable=False),
        sa.Column("ended", TS),
    )
    op.create_table(
        "run_step",
        _id(),
        sa.Column("run", sa.Text, sa.ForeignKey("run.id", ondelete="CASCADE"), nullable=False),
        sa.Column("step", sa.Text, nullable=False),
        sa.Column("agent", sa.Text, nullable=False),
        sa.Column("tool", sa.Text, nullable=False),
        sa.Column("result", sa.Text, nullable=False),
        sa.Column("cost", sa.Float, nullable=False),
        sa.Column("at", TS, nullable=False),
    )
    op.create_index("ix_run_step_run", "run_step", ["run"])
    op.create_table(
        "checkpoint",
        _id(),
        sa.Column("run", sa.Text, sa.ForeignKey("run.id", ondelete="CASCADE"), nullable=False),
        sa.Column("step", sa.Text, nullable=False),
        sa.Column("data", JSONB, nullable=False),
        sa.Column("at", TS, nullable=False),
    )
    op.create_index("ix_checkpoint_run", "checkpoint", ["run"])


def downgrade() -> None:
    for name in (
        "checkpoint",
        "run_step",
        "run",
        "auth_lock",
        "auth_failure",
        "fresh_token",
        "recovery_code",
        "auth_session",
        "passkey",
        "auth_challenge",
        "pc_token",
        "auth_event",
    ):
        op.drop_table(name)
