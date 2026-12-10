"""The database tables (SQLAlchemy Core). The Alembic migrations in `migrations/versions/` create them.

Every secret (session id, PC token, recovery code, fresh token) is stored only as its SHA-256 hash.
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

metadata = sa.MetaData()
TS = sa.DateTime(timezone=True)

# --- login (MVP item 4) ---
auth_event = sa.Table(
    "auth_event",
    metadata,
    sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
    sa.Column("kind", sa.Text, nullable=False),
    sa.Column("result", sa.Text, nullable=False),
    sa.Column("at", TS, nullable=False),
    sa.Column("detail", sa.Text, nullable=False, server_default=""),
)
pc_token = sa.Table(
    "pc_token",
    metadata,
    sa.Column("token_hash", sa.Text, primary_key=True),
    sa.Column("expires", TS, nullable=False),
    sa.Column("used_at", TS),
)
auth_challenge = sa.Table(
    "auth_challenge",
    metadata,
    sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
    sa.Column("challenge", sa.Text, nullable=False, unique=True),
    sa.Column("purpose", sa.Text, nullable=False),
    sa.Column("expires", TS, nullable=False),
)
passkey = sa.Table(
    "passkey",
    metadata,
    sa.Column("credential_id", sa.Text, primary_key=True),
    sa.Column("public_key", sa.Text, nullable=False),
    sa.Column("sign_count", sa.BigInteger, nullable=False),
    sa.Column("transports", JSONB, nullable=False),
    sa.Column("label", sa.Text, nullable=False),
    sa.Column("created", TS, nullable=False),
    sa.Column("last_used", TS),
)
auth_session = sa.Table(
    "auth_session",
    metadata,
    sa.Column("session_hash", sa.Text, primary_key=True),
    sa.Column("created", TS, nullable=False),
    sa.Column("expires", TS, nullable=False),
)
recovery_code = sa.Table(
    "recovery_code",
    metadata,
    sa.Column("code_hash", sa.Text, primary_key=True),
    sa.Column("used_at", TS),
)
fresh_token = sa.Table(
    "fresh_token",
    metadata,
    sa.Column("fresh_hash", sa.Text, primary_key=True),
    sa.Column("session_hash", sa.Text, nullable=False, index=True),
    sa.Column("expires", TS, nullable=False),
)
auth_failure = sa.Table(
    "auth_failure",
    metadata,
    sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
    sa.Column("path", sa.Text, nullable=False, index=True),
    sa.Column("at", TS, nullable=False),
)
auth_lock = sa.Table(
    "auth_lock",
    metadata,
    sa.Column("path", sa.Text, primary_key=True),
    sa.Column("until", TS, nullable=False),
)

# --- run folders (MVP item 5) ---
run = sa.Table(
    "run",
    metadata,
    sa.Column("id", sa.Text, primary_key=True),
    sa.Column("task", sa.Text, nullable=False),
    sa.Column("orchestrator", sa.Text, nullable=False),
    sa.Column("status", sa.Text, nullable=False),
    sa.Column("started", TS, nullable=False),
    sa.Column("ended", TS),
    # Migration 0002: the MCP token check reads these; empty means no MCP access.
    sa.Column("role", sa.Text),
    sa.Column("deadline", TS),
)
run_step = sa.Table(
    "run_step",
    metadata,
    sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
    sa.Column("run", sa.Text, sa.ForeignKey("run.id", ondelete="CASCADE"), nullable=False, index=True),
    sa.Column("step", sa.Text, nullable=False),
    sa.Column("agent", sa.Text, nullable=False),
    sa.Column("tool", sa.Text, nullable=False),
    sa.Column("result", sa.Text, nullable=False),
    sa.Column("cost", sa.Float, nullable=False),
    sa.Column("at", TS, nullable=False),
)
checkpoint = sa.Table(
    "checkpoint",
    metadata,
    sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
    sa.Column("run", sa.Text, sa.ForeignKey("run.id", ondelete="CASCADE"), nullable=False, index=True),
    sa.Column("step", sa.Text, nullable=False),
    sa.Column("data", JSONB, nullable=False),
    sa.Column("at", TS, nullable=False),
)
