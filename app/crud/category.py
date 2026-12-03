"""
Category CRUD operations - database queries for categories.
"""
from decimal import Decimal
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.category import Category
from app.models.expense import Expense
from app.schemas.category import CategoryCreate, CategoryUpdate


async def create_category(session: AsyncSession, category_in: CategoryCreate) -> Category:
    """Create a new category."""
    category = Category(**category_in.model_dump())
    session.add(category)
    await session.flush()
    await session.refresh(category)
    return category


async def get_category(session: AsyncSession, category_id: int) -> Category | None:
    """Get a category by ID."""
    result = await session.execute(
        select(Category).where(Category.id == category_id)
    )
    return result.scalar_one_or_none()


async def get_category_with_expenses(session: AsyncSession, category_id: int) -> Category | None:
    """Get a category with its expenses loaded."""
    result = await session.execute(
        select(Category)
        .options(selectinload(Category.expenses))
        .where(Category.id == category_id)
    )
    return result.scalar_one_or_none()


async def get_categories(session: AsyncSession, skip: int = 0, limit: int = 100) -> list[Category]:
    """Get all categories with pagination."""
    result = await session.execute(
        select(Category).order_by(Category.name).offset(skip).limit(limit)
    )
    return list(result.scalars().all())


async def get_categories_with_stats(session: AsyncSession) -> list[Category]:
    """
    Get all categories with expense count and total amount.
    Uses a subquery for efficient aggregation.
    """
    # Subquery for expense aggregates per category
    expense_stats = (
        select(
            Expense.category_id,
            func.count(Expense.id).label("expense_count"),
            func.coalesce(func.sum(Expense.amount), Decimal("0")).label("total_amount"),
        )
        .group_by(Expense.category_id)
        .subquery()
    )

    result = await session.execute(
        select(Category, expense_stats.c.expense_count, expense_stats.c.total_amount)
        .outerjoin(expense_stats, Category.id == expense_stats.c.category_id)
        .order_by(Category.name)
    )

    categories = []
    for category, expense_count, total_amount in result.all():
        category.expense_count = expense_count or 0
        category.total_amount = total_amount or Decimal("0")
        categories.append(category)

    return categories


async def update_category(
    session: AsyncSession, category_id: int, category_in: CategoryUpdate
) -> Category | None:
    """Update a category."""
    category = await get_category(session, category_id)
    if not category:
        return None

    update_data = category_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(category, field, value)

    await session.flush()
    await session.refresh(category)
    return category


async def delete_category(session: AsyncSession, category_id: int) -> bool:
    """Delete a category (fails if expenses exist due to RESTRICT)."""
    category = await get_category(session, category_id)
    if not category:
        return False

    # Check if category has expenses
    if category.expenses:
        from sqlalchemy.exc import IntegrityError
        raise IntegrityError("Cannot delete category with existing expenses", "", "")

    await session.delete(category)
    await session.flush()
    return True


async def get_category_count(session: AsyncSession) -> int:
    """Get total count of categories."""
    result = await session.execute(select(func.count(Category.id)))
    return result.scalar_one()