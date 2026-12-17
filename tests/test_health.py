import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from service.api.dependencies import get_db
from service.main import app


@pytest.mark.asyncio
async def test_health_ok(client):
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


@pytest.mark.asyncio
async def test_health_reports_unavailable_database(client):
    engine = create_async_engine("postgresql+asyncpg://x:x@127.0.0.1:1/x")

    async def broken_db():
        async with AsyncSession(engine) as session:
            yield session

    app.dependency_overrides[get_db] = broken_db

    response = await client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is unavailable"}
