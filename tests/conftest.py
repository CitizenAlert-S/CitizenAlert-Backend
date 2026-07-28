import asyncio
import os
from typing import AsyncGenerator
from unittest.mock import patch
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.main import app
from app.db.session import get_db
from app.models.base import Base

# Patch settings before any imports
from app.core.config import settings
TEST_DB_FILE = "test.db"
TEST_DATABASE_URL = f"sqlite+aiosqlite:///{TEST_DB_FILE}"
settings.DATABASE_URL = TEST_DATABASE_URL

@pytest.fixture(scope="session")
def event_loop():
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
    yield loop
    loop.close()

@pytest_asyncio.fixture(scope="session")
async def test_engine():
    # Cleanup any existing test db file
    if os.path.exists(TEST_DB_FILE):
        try:
            os.remove(TEST_DB_FILE)
        except Exception:
            pass

    engine = create_async_engine(
        TEST_DATABASE_URL, 
        connect_args={"check_same_thread": False, "timeout": 30}
    )
    
    # Configure WAL (Write-Ahead Logging) mode on SQLite connection
    from sqlalchemy import event
    @event.listens_for(engine.sync_engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    yield engine
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()
    
    # Cleanup after session
    if os.path.exists(TEST_DB_FILE):
        try:
            os.remove(TEST_DB_FILE)
        except Exception:
            pass

@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    async_session = async_sessionmaker(bind=test_engine, expire_on_commit=False, class_=AsyncSession)
    
    async with async_session() as session:
        yield session
        await session.rollback()

@pytest_asyncio.fixture
async def client(db_session) -> AsyncGenerator[AsyncClient, None]:
    # Override get_db dependency in FastAPI app
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    
    from httpx import ASGITransport
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
        
    app.dependency_overrides.clear()

# Autouse mock for background tasks to prevent them from opening their own
# engine/session (which would clash with the test database). We patch the
# references imported into the service module so scheduled jobs become no-ops.
@pytest.fixture(autouse=True)
def mock_background_tasks():
    def _noop(*args, **kwargs):
        return None

    with patch("app.services.report.process_report_ai_task", side_effect=_noop) as mock_ai, \
         patch("app.services.report.send_notification_task", side_effect=_noop) as mock_notif:
        yield mock_ai, mock_notif
