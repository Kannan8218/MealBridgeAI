"""Migrations use verified direct Neon credentials, never a URL in alembic.ini."""
from alembic import context
from app.db import META_SCHEMA, migration_engine


def run_migrations_online():
    engine = migration_engine()
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=None,
                              version_table_schema=META_SCHEMA,
                              transactional_ddl=True)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    raise RuntimeError("Offline migrations are not enabled for Step 05")
run_migrations_online()
