"""Neon PostgreSQL connections: pooled application, direct migrations."""
from functools import lru_cache

import certifi
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.config import get_settings

APP_ROLE = "mealbridge_app"
MIGRATION_ROLE = "mealbridge_migrator"
DATABASE = "mealbridge"
APP_SCHEMA = "mealbridge"
META_SCHEMA = "mealbridge_meta"


def secure_url(raw: str, *, migration: bool) -> URL:
    url = make_url(raw)
    if url.drivername not in {"postgres", "postgresql", "postgresql+psycopg"}:
        raise ValueError("Use a PostgreSQL/Psycopg URL")
    role = MIGRATION_ROLE if migration else APP_ROLE
    if url.username != role or url.database != DATABASE or not url.host or not url.password:
        raise ValueError("Unexpected database, role, or missing connection details")
    if not url.host.endswith(".neon.tech"):
        raise ValueError("Expected a Neon hostname")
    pooled = url.host.split(".")[0].endswith("-pooler")
    if migration == pooled:
        raise ValueError("Use a direct migration URL and a pooled runtime URL")
    return url.set(drivername="postgresql+psycopg", query={
        "sslmode": "verify-full",
        "sslrootcert": certifi.where(),
        "channel_binding": "require",
        "connect_timeout": "15",
    })


def direct_host(host: str) -> str:
    first, rest = host.split(".", 1)
    return first.removesuffix("-pooler") + "." + rest


def configured_urls() -> tuple[URL, URL]:
    settings = get_settings()
    app_url = secure_url(settings.database_url.get_secret_value(), migration=False)
    if settings.direct_database_url is None:
        raise ValueError("DIRECT_DATABASE_URL is required for migration verification")
    migration_url = secure_url(settings.direct_database_url.get_secret_value(), migration=True)
    if direct_host(app_url.host) != migration_url.host:
        raise ValueError("Runtime and migration endpoints must target the same branch")
    return app_url, migration_url


def build_engine(url: URL):
    # Neon already pools runtime connections; avoid an additional local pool.
    return create_engine(url, poolclass=NullPool, hide_parameters=True)


@lru_cache(maxsize=1)
def runtime_engine():
    settings = get_settings()
    return build_engine(secure_url(settings.database_url.get_secret_value(), migration=False))


def migration_engine():
    # Never fall back to runtime credentials.
    _, url = configured_urls()
    return build_engine(url)


@lru_cache(maxsize=1)
def session_factory():
    return sessionmaker(bind=runtime_engine(), autoflush=False, expire_on_commit=False)


def get_db():
    """FastAPI dependency; service layer explicitly commits write transactions."""
    with session_factory()() as session:
        try:
            yield session
        except BaseException:
            session.rollback()
            raise
        # Session.close() rolls back an uncommitted transaction on either path.
