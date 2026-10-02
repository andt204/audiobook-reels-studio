"""
Pytest configuration and fixtures.
Uses a temporary file-based SQLite database (tmp_path / "test.db") for isolated tests.
"""

import sys
from pathlib import Path
import pytest
import pytest_asyncio
import aiosqlite

# Thêm project root vào sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.db import get_connection, init_db, Repository

@pytest_asyncio.fixture
async def test_db_path(tmp_path):
    """Tạo đường dẫn database tạm thời cho phiên test."""
    db_file = tmp_path / "test.db"
    await init_db(db_file)
    return db_file

@pytest_asyncio.fixture
async def repo(test_db_path):
    """Khởi tạo một Repository kết nối tới database tạm."""
    conn = await get_connection(test_db_path)
    repository = Repository(conn)
    try:
        yield repository
    finally:
        await conn.close()


@pytest_asyncio.fixture
async def async_client(test_db_path):
    """FastAPI TestClient sử dụng database tạm thông qua dependency override."""
    from httpx import AsyncClient, ASGITransport
    from backend.app.main_app import app
    from backend.app.db import get_repo, Repository, get_connection

    async def override_get_repo():
        conn = await get_connection(test_db_path)
        try:
            yield Repository(conn)
        finally:
            await conn.close()

    app.dependency_overrides[get_repo] = override_get_repo
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
