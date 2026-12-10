"""Run access for the MCP token check (PR (d), MVP item 7): `role` and `deadline` on `run`.

Both nullable: a run without them gives no MCP access (the same rule as `MemoryRunStore`), until the task
launcher sets them.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("run", sa.Column("role", sa.Text, nullable=True))
    op.add_column("run", sa.Column("deadline", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("run", "deadline")
    op.drop_column("run", "role")
