"""Upgrade, verify, downgrade, verify, re-upgrade on a confirmed disposable branch."""
import os

from alembic import command
from alembic.config import Config
from sqlalchemy import text
from app.db import configured_urls, build_engine
from scripts.step05_check_database import validate


def main():
    try:
        _, url = configured_urls()
        expected = os.environ.get("STEP05_ROLLBACK_HOST", "").strip()
        if not expected or url.host != expected:
            raise ValueError("Set STEP05_ROLLBACK_HOST to the independently copied disposable DIRECT hostname")
        if input("Confirm this is the disposable branch, not dev/demo. Type ROLLBACK: ") != "ROLLBACK":
            return 1
        engine = build_engine(url)
        try:
            def state():
                with engine.connect() as conn:
                    probe = conn.scalar(text("SELECT to_regclass('mealbridge.schema_probe') IS NOT NULL"))
                    exists = conn.scalar(text("SELECT to_regclass('mealbridge_meta.alembic_version') IS NOT NULL"))
                    revisions = conn.execute(text("SELECT version_num FROM mealbridge_meta.alembic_version")).scalars().all() if exists else []
                    return probe, revisions
            assert state() == (False, []), "Disposable branch must start at base"
            config = Config("alembic.ini")
            command.upgrade(config, "head")
            assert state() == (True, ["0001_step05"])
            validate(migrated=True)
            command.downgrade(config, "base")
            assert state() == (False, [])
            command.upgrade(config, "head")
            assert state() == (True, ["0001_step05"])
            validate(migrated=True)
            print("STEP05 UPGRADE / ROLLBACK / RE-UPGRADE PASS")
        finally:
            engine.dispose()
        return 0
    except Exception as exc:
        print("STEP05 ROLLBACK TEST FAIL (" + type(exc).__name__ + "); no credentials printed.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
