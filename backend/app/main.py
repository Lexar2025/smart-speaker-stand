import logging
import os
from contextlib import asynccontextmanager

import httpx
import redis.asyncio as redis
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./test.db")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
LLM_URL = os.getenv("LLM_URL", "http://localhost:8001")
TTS_URL = os.getenv("TTS_URL", "http://localhost:8002")

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Dialogue(Base):
    __tablename__ = "dialogues"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_query: Mapped[str] = mapped_column()
    agent_response: Mapped[str] = mapped_column()


redis_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global redis_client
    # Создание таблиц БД
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Инициализация Redis (не падает, если Redis недоступен)
    try:
        redis_client = redis.from_url(REDIS_URL, decode_responses=True)
        await redis_client.ping()
    except redis.RedisError:
        redis_client = None
    yield
    if redis_client:
        await redis_client.close()
    await engine.dispose()


app = FastAPI(title="Smart Speaker Agent API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def get_db() -> AsyncSession:
    async with async_session() as session:
        yield session


class AskRequest(BaseModel):
    query: str


APP_VERSION = "1.0.1"


class AskResponse(BaseModel):
    query: str
    response: str
    audio_url: str | None = None


@app.get("/health")
async def health():
    db_ok = True
    try:
        async with engine.connect() as conn:
            await conn.exec_driver_sql("SELECT 1")
    except (SQLAlchemyError, OSError):
        db_ok = False

    redis_ok = False
    if redis_client:
        try:
            await redis_client.ping()
            redis_ok = True
        except redis.RedisError:
            redis_ok = False

    return {
        "status": "healthy" if db_ok else "degraded",
        "database": db_ok,
        "redis": redis_ok,
        "version": APP_VERSION,
    }


@app.post("/api/ask", response_model=AskResponse)
async def ask_agent(body: AskRequest, session: AsyncSession = Depends(get_db)):
    query = body.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    # 1. Запрос к LLM-сервису (или заглушке)
    answer = f"ИИ-агент (эхо): {query}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(f"{LLM_URL}/generate", json={"prompt": query})
            if resp.status_code == 200:
                data = resp.json()
                answer = data.get("text", answer)
    except httpx.RequestError as e:
        logger.warning("LLM недоступен: %s", e)

    # 2. Запрос к TTS (получение аудио)
    audio_url = None
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(f"{TTS_URL}/synthesize", json={"text": answer})
            if resp.status_code == 200:
                audio_url = "/api/tts/audio-mock"
    except httpx.RequestError as e:
        logger.warning("TTS недоступен: %s", e)

    # 3. Сохранение в БД
    dialogue = Dialogue(user_query=query, agent_response=answer)
    try:
        session.add(dialogue)
        await session.commit()
    except (SQLAlchemyError, OSError) as e:
        logger.error("БД недоступна: %s", e)
        raise HTTPException(status_code=503, detail="Database unavailable") from e

    return AskResponse(query=query, response=answer, audio_url=audio_url)


@app.get("/api/history")
async def history(session: AsyncSession = Depends(get_db)):
    result = await session.execute(select(Dialogue).order_by(Dialogue.id.desc()).limit(20))
    items = result.scalars().all()
    return [{"id": d.id, "query": d.user_query, "response": d.agent_response} for d in items]
