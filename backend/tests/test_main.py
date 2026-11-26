import pytest
from httpx import ASGITransport, AsyncClient

from app.main import Base, app, engine


@pytest.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


def client() -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def test_health():
    async with client() as ac:
        response = await ac.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "degraded")
    assert "database" in data and "redis" in data


async def test_ask_empty():
    async with client() as ac:
        response = await ac.post("/api/ask", json={"query": "   "})
    assert response.status_code == 400


async def test_ask_valid():
    async with client() as ac:
        response = await ac.post("/api/ask", json={"query": "привет колонка"})
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "привет колонка"
    assert data.get("response")


async def test_history_after_ask():
    async with client() as ac:
        await ac.post("/api/ask", json={"query": "вопрос один"})
        await ac.post("/api/ask", json={"query": "вопрос два"})
        response = await ac.get("/api/history")
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 2
    assert items[0]["query"] == "вопрос два"  # самые свежие первыми
