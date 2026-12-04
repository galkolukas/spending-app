"""
Pytest configuration and fixtures for spending-app tests.

Provides async fixtures for:
- In-memory SQLite database (sqlite+aiosqlite) - shared across tests
- Test database session with transaction rollback for isolation
- Async HTTP test client using the test database
"""
import asyncio
from collections.abc import AsyncGenerator
from datetime import date
from decimal import Decimal
from typing import AsyncGenerator as AsyncGen

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db, _engine as global_engine
from app.main import create_app
from app.models.category import Category
from app.models.expense import Expense


# Use in-memory SQLite for testing with StaticPool to share connection
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


def _enable_foreign_keys(dbapi_connection, connection_record):
    """Enable foreign key constraints for SQLite."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest_asyncio.fixture(scope="session")
def event_loop() -> asyncio.AbstractEventLoop:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """
    Create a test database engine with in-memory SQLite (session-scoped).

    Using StaticPool ensures the same connection is reused, so the
    in-memory database persists across all tests in the session.
    """
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,
    )

    # Enable foreign key constraints for SQLite
    event.listen(engine.sync_engine, "connect", _enable_foreign_keys)

    # Create all tables once
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Patch the global engine in app.database to use our test engine
    import app.database
    app.database._engine = engine
    app.database._session_factory = None  # Reset session factory

    yield engine

    # Clean up
    event.remove(engine.sync_engine, "connect", _enable_foreign_keys)
    await engine.dispose()
    app.database._engine = None
    app.database._session_factory = None


@pytest_asyncio.fixture(scope="function")
async def test_session_factory(test_engine):
    """Create a test session factory."""
    return async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


@pytest_asyncio.fixture(scope="function")
async def db_session(test_session_factory) -> AsyncGen[AsyncSession, None]:
    """
    Provide a clean database session for each test.

    Each test gets a new session. All data is deleted after the test
    to ensure complete isolation between tests (avoids SAVEPOINT issues with selectinload).
    """
    async with test_session_factory() as session:
        yield session
        # Rollback any pending transaction
        try:
            await session.rollback()
        except Exception:
            pass
        # Clean up all data for next test using a fresh session
        # to avoid issues with sessions left in rolled-back state
        async with test_session_factory() as cleanup_session:
            await cleanup_session.execute(text("DELETE FROM expenses"))
            await cleanup_session.execute(text("DELETE FROM categories"))
            await cleanup_session.commit()


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGen[AsyncClient, None]:
    """Create an async test client with overridden database dependency."""
    app = create_app()

    # Override the get_db dependency to use our test session
    async def override_get_db() -> AsyncGen[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    # Use ASGITransport for proper lifespan handling
    from httpx import ASGITransport
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    # Clean up
    app.dependency_overrides.clear()


# Test data fixtures
@pytest_asyncio.fixture(scope="function")
async def test_category(db_session: AsyncSession) -> Category:
    """Create a test category."""
    category = Category(name="Food", description="Food expenses", color="#FF5733")
    db_session.add(category)
    await db_session.flush()
    await db_session.refresh(category)
    return category


@pytest_asyncio.fixture(scope="function")
async def test_categories(db_session: AsyncSession) -> list[Category]:
    """Create multiple test categories."""
    categories = [
        Category(name="Food", description="Food expenses", color="#FF5733"),
        Category(name="Transport", description="Transport expenses", color="#33FF57"),
        Category(name="Entertainment", description="Entertainment expenses", color="#3357FF"),
    ]
    for cat in categories:
        db_session.add(cat)
    await db_session.flush()
    for cat in categories:
        await db_session.refresh(cat)
    return categories


@pytest_asyncio.fixture(scope="function")
async def test_expense(db_session: AsyncSession, test_category: Category) -> Expense:
    """Create a test expense."""
    expense = Expense(
        amount=Decimal("25.50"),
        description="Lunch",
        expense_date=date(2025, 1, 15),
        category_id=test_category.id,
    )
    db_session.add(expense)
    await db_session.flush()
    await db_session.refresh(expense, attribute_names=["category"])
    return expense


@pytest_asyncio.fixture(scope="function")
async def test_expenses(db_session: AsyncSession, test_categories: list[Category]) -> list[Expense]:
    """Create multiple test expenses."""
    expenses = [
        Expense(
            amount=Decimal("25.50"),
            description="Lunch",
            expense_date=date(2025, 1, 15),
            category_id=test_categories[0].id,
        ),
        Expense(
            amount=Decimal("15.00"),
            description="Bus fare",
            expense_date=date(2025, 1, 16),
            category_id=test_categories[1].id,
        ),
        Expense(
            amount=Decimal("50.00"),
            description="Movie tickets",
            expense_date=date(2025, 1, 17),
            category_id=test_categories[2].id,
        ),
        Expense(
            amount=Decimal("30.00"),
            description="Dinner",
            expense_date=date(2025, 2, 10),
            category_id=test_categories[0].id,
        ),
    ]
    for exp in expenses:
        db_session.add(exp)
    await db_session.flush()
    for exp in expenses:
        await db_session.refresh(exp, attribute_names=["category"])
    return expenses