"""Live, redacted connection and privilege checks; no persisted test data."""
from uuid import uuid4

from sqlalchemy import text
from app.db import APP_ROLE, MIGRATION_ROLE, build_engine, configured_urls


def validate(*, migrated=False):
    runtime, direct = configured_urls()
    for url, role in [(runtime, APP_ROLE), (direct, MIGRATION_ROLE)]:
        engine = build_engine(url)
        try:
            with engine.begin() as conn:
                assert conn.scalar(text("SELECT 1")) == 1
                assert conn.scalar(text("SELECT current_user")) == role
                flags = conn.execute(text(
                    "SELECT rolsuper, rolcreaterole, rolcreatedb, rolreplication, rolbypassrls "
                    "FROM pg_roles WHERE rolname=current_user")).one()
                assert not any(flags)
                assert not conn.scalar(text("SELECT pg_has_role(current_user, 'neon_superuser', 'MEMBER')"))
                assert not conn.scalar(text("SELECT has_database_privilege(current_user, current_database(), 'CREATE')"))
                assert conn.scalar(text("SELECT has_schema_privilege(current_user, 'mealbridge', 'USAGE')"))
                assert bool(conn.scalar(text(
                    "SELECT has_schema_privilege(current_user, 'mealbridge', 'CREATE')"))) == (role == MIGRATION_ROLE)
                assert bool(conn.scalar(text(
                    "SELECT has_schema_privilege(current_user, 'mealbridge_meta', 'USAGE')"))) == (role == MIGRATION_ROLE)
                if migrated and role == APP_ROLE:
                    token = str(uuid4())
                    conn.execute(text("INSERT INTO mealbridge.schema_probe (id) VALUES (:id)"), {"id": token})
                    assert conn.scalar(text("SELECT id FROM mealbridge.schema_probe WHERE id=:id"), {"id": token}) == token
                    conn.execute(text("UPDATE mealbridge.schema_probe SET id=:id WHERE id=:id"), {"id": token})
                    conn.execute(text("DELETE FROM mealbridge.schema_probe WHERE id=:id"), {"id": token})
                    assert conn.scalar(text("SELECT has_table_privilege(current_user, c.oid, 'SELECT') "
                        "FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                        "WHERE n.nspname='mealbridge_meta' AND c.relname='alembic_version'")) is False
            print(role + ": SELECT 1, TLS verification and privileges PASS")
        finally:
            engine.dispose()


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--migrated", action="store_true")
    args = parser.parse_args()
    try:
        validate(migrated=args.migrated)
        print("STEP05 DATABASE CHECK PASS")
        return 0
    except Exception as exc:
        print("STEP05 DATABASE CHECK FAIL (" + type(exc).__name__ + "); no credentials printed.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
