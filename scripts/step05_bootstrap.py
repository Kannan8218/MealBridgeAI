"""Run once per fresh isolated branch/database as its owner; prompts hide secrets."""
from getpass import getpass

import certifi
import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

from app.db import APP_ROLE, MIGRATION_ROLE, DATABASE


def main():
    try:
        expected = input("Paste DIRECT hostname from selected Neon branch Connect dialog: ").strip()
        raw = getpass("Paste direct database OWNER PostgreSQL URL (hidden): ").strip()
        params = conninfo_to_dict(raw)
        if (params.get("dbname") != DATABASE or params.get("host") != expected
                or not expected.endswith(".neon.tech")
                or expected.split(".")[0].endswith("-pooler")
                or params.get("user") in {APP_ROLE, MIGRATION_ROLE}):
            raise ValueError("Unexpected database or owner endpoint")
        app_pw = getpass("New app password (at least 24 characters): ")
        migration_pw = getpass("New migration password (different, at least 24 characters): ")
        if min(len(app_pw), len(migration_pw)) < 24 or app_pw == migration_pw:
            raise ValueError("Passwords must be long and different")
        if input("Confirm this is a fresh dedicated mealbridge database. Type CREATE: ") != "CREATE":
            print("Cancelled.")
            return 1
        # No URL or passwords are logged or written by this script.
        params.update(sslmode="verify-full", sslrootcert=certifi.where(),
                      channel_binding="require", connect_timeout="15")
        with psycopg.connect(**params) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n "
                            "ON n.oid=c.relnamespace WHERE n.nspname IN "
                            "('public','mealbridge','mealbridge_meta') "
                            "AND c.relkind IN ('r','p','v','m','f','S'))")
                if cur.fetchone()[0]:
                    raise ValueError("Database contains existing objects; stopping")
                for role, password in [(APP_ROLE, app_pw), (MIGRATION_ROLE, migration_pw)]:
                    cur.execute(sql.SQL("CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB "
                                        "NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD {}")
                                .format(sql.Identifier(role), sql.Literal(password)))
                cur.execute("REVOKE ALL ON DATABASE mealbridge FROM PUBLIC")
                cur.execute("GRANT CONNECT ON DATABASE mealbridge TO mealbridge_app, mealbridge_migrator")
                cur.execute("REVOKE ALL ON SCHEMA public FROM PUBLIC")
                cur.execute("CREATE SCHEMA mealbridge")
                cur.execute("CREATE SCHEMA mealbridge_meta")
                cur.execute("GRANT USAGE ON SCHEMA mealbridge TO mealbridge_app")
                cur.execute("GRANT USAGE, CREATE ON SCHEMA mealbridge, mealbridge_meta TO mealbridge_migrator")
        print("STEP05 ROLE BOOTSTRAP PASS")
        return 0
    except Exception as exc:
        print("STEP05 ROLE BOOTSTRAP FAIL (" + type(exc).__name__ + "); no credentials printed.")
        print("Check that the dedicated database and roles do not already exist, and the owner URL is direct.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
