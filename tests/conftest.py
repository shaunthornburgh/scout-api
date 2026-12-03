import os

from sqlalchemy.engine import make_url

TEST_DB_NAME = "scout_test"
TEST_API_KEY = "test-api-key"


def assert_test_database(url: str) -> None:
    """Refuse to run against any database whose name doesn't end in _test."""
    name = make_url(url).database or ""
    if not name.endswith("_test"):
        raise RuntimeError(f"Refusing to run tests against database {name!r}: name must end in '_test'")


# The app builds its engine and settings at import time, so these must be set before any app import.
_base_url = os.environ.get("DATABASE_URL", "postgresql+asyncpg://scout:scout@localhost:5432/scout")
os.environ["DATABASE_URL"] = make_url(_base_url).set(database=TEST_DB_NAME).render_as_string(hide_password=False)
os.environ["API_KEY"] = TEST_API_KEY
assert_test_database(os.environ["DATABASE_URL"])

from pathlib import Path  # noqa: E402

import httpx  # noqa: E402
import psycopg  # noqa: E402
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from pytest_asyncio import is_async_test  # noqa: E402

from app.main import app  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def _sync_dsn(database: str) -> str:
    return make_url(os.environ["DATABASE_URL"]).set(drivername="postgresql", database=database).render_as_string(
        hide_password=False
    )


def pytest_collection_modifyitems(items):
    # asyncpg connections are bound to one event loop, so every async test shares the session loop.
    session_loop = pytest.mark.asyncio(loop_scope="session")
    for item in items:
        if is_async_test(item):
            item.add_marker(session_loop, append=False)


@pytest.fixture(scope="session", autouse=True)
def test_database():
    with psycopg.connect(_sync_dsn("postgres"), autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DB_NAME,)).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{TEST_DB_NAME}"')
    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")


@pytest.fixture(autouse=True)
def clean_tables(test_database):
    with psycopg.connect(_sync_dsn(TEST_DB_NAME), autocommit=True) as conn:
        conn.execute("TRUNCATE candidates, seen_listings, sources, outcodes RESTART IDENTITY CASCADE")


@pytest.fixture
async def client():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture
def auth():
    return {"X-API-Key": TEST_API_KEY}
