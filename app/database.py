"""
Database connection and session management.

This module sets up the async SQLAlchemy engine and provides
a dependency for getting database sessions in FastAPI routes.
"""
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


# Global engine instance (created on startup)
_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    """Get or create the async database engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_async_engine(
            settings.database_url,
            echo=settings.debug,  # Log SQL queries in debug mode
            pool_pre_ping=True,   # Verify connections before use
        )
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Get or create the async session factory."""
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,  # Keep objects accessible after commit
        )
    return _session_factory


@asynccontextmanager
async def get_db_session() -> AsyncSession:
    """
    Async context manager for database sessions.

    Usage:
        async with get_db_session() as session:
            # Use session here
            pass
    """
    async with get_session_factory()() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_db() -> AsyncSession:
    """
    FastAPI dependency for database sessions.

    This is used with Depends(get_db) in route functions.
    FastAPI handles the context manager automatically.
    """
    async with get_db_session() as session:
        yield session


async def init_db() -> None:
    """Initialize database - create all tables."""
    engine = get_engine()
    async with engine.begin() as conn:
        # Import all models here to ensure they're registered
        from app.models import expense, category  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """Close database connections on shutdown."""
    global _engine
    if _engine:
        await _engine.dispose()
        _engine = None