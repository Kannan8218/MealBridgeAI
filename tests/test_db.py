import pytest
from app.db import secure_url, direct_host, build_engine
from sqlalchemy.pool import NullPool

APP = "postgresql://mealbridge_app:synthetic@ep-example-pooler.region.aws.neon.tech/mealbridge?sslmode=require"
MIG = "postgresql://mealbridge_migrator:synthetic@ep-example.region.aws.neon.tech/mealbridge"


def test_verified_runtime():
    url = secure_url(APP, migration=False)
    assert url.drivername == "postgresql+psycopg"
    assert url.query["sslmode"] == "verify-full"
    assert url.query["channel_binding"] == "require"
    assert url.query["sslrootcert"]


def test_direct_and_pooled_match():
    assert direct_host(secure_url(APP, migration=False).host) == secure_url(MIG, migration=True).host


@pytest.mark.parametrize("raw,migration", [(APP, True), (MIG, False),
    (APP.replace("-pooler", ""), False), (MIG.replace("example.", "example-pooler."), True),
    (APP.replace("/mealbridge", "/neondb"), False),
    (APP.replace("neon.tech", "example.org"), False)])
def test_wrong_connection_rejected(raw, migration):
    with pytest.raises(ValueError):
        secure_url(raw, migration=migration)


def test_no_extra_connection_pool():
    engine = build_engine(secure_url(APP, migration=False))
    try:
        assert isinstance(engine.pool, NullPool)
    finally:
        engine.dispose()
