import os

# These must be set BEFORE the app is imported, so the tests can never
# touch your real database or your real secret key.
os.environ["SECRET_KEY"] = "test-secret-key-only-for-running-tests-0123456789abcdef"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite://"

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (this registers the tables)
from app.database import Base, get_db
from app.main import app


@pytest_asyncio.fixture
async def engine():
    """A brand-new empty in-memory database for each test."""
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine.sync_engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def session_factory(engine):
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest_asyncio.fixture
async def test_app(session_factory):
    """The real app, but using the temporary database."""

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    yield app
    app.dependency_overrides.clear()


def make_client(test_app):
    return AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test")


@pytest_asyncio.fixture
async def client(test_app):
    """A fake browser (we use it as Alice)."""
    async with make_client(test_app) as c:
        yield c


@pytest_asyncio.fixture
async def other_client(test_app):
    """A second fake browser with its own cookies (we use it as Bob, or as a visitor)."""
    async with make_client(test_app) as c:
        yield c