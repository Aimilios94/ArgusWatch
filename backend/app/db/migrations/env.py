"""Alembic environment. Migrations run only on the connection `backend.app.db.migrate.upgrade()` passes in."""

from alembic import context

from backend.app.db.tables import metadata

connection = context.config.attributes.get("connection")
if connection is None:
    raise RuntimeError("run the migrations with backend.app.db.migrate (python -m backend.app.db.migrate)")
context.configure(connection=connection, target_metadata=metadata)
with context.begin_transaction():
    context.run_migrations()
