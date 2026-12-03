from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings


class Base(DeclarativeBase):
    """Base ORM declarative class."""


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        settings = get_settings()
        db_url = settings.async_database_url
        connect_args = {}
        if db_url.startswith("sqlite"):
            connect_args = {"check_same_thread": False}
        _engine = create_async_engine(
            db_url,
            echo=False,
            pool_pre_ping=True,
            connect_args=connect_args,
        )
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
    return _session_factory


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    factory = get_session_factory()
    async with factory() as session:
        yield session


async def reset_engine() -> None:
    """Dispose and reset global engine (useful in tests)."""
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _session_factory = None


async def ensure_schema_columns(engine: AsyncEngine) -> None:
    """Safely add newly introduced columns to existing SQLite/PostgreSQL tables."""
    from sqlalchemy import text

    migrations = [
        ("users", "instagram_username", "VARCHAR(128)"),
        ("users", "telegram_link", "VARCHAR(160)"),
        ("users", "clan_id", "INTEGER"),
        ("tasks", "target_chat_id", "VARCHAR(128)"),
        ("tasks", "hold_hours", "INTEGER DEFAULT 0"),
        ("user_tasks", "status", "VARCHAR(20) DEFAULT 'claimed'"),
        ("user_tasks", "started_at", "TIMESTAMP"),
        ("user_tasks", "unlock_at", "TIMESTAMP"),
    ]
    for table, col, col_type in migrations:
        try:
            async with engine.begin() as conn:
                await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))
        except Exception:
            pass

