"""
Expense CRUD operations - database queries for expenses.
"""
from datetime import date
from decimal import Decimal
from typing import Optional
from sqlalchemy import select, func, delete, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.expense import Expense
from app.models.category import Category
from app.schemas.expense import ExpenseCreate, ExpenseUpdate


async def create_expense(session: AsyncSession, expense_in: ExpenseCreate) -> Expense:
    """Create a new expense."""
    expense = Expense(**expense_in.model_dump())
    session.add(expense)
    await session.flush()
    await session.refresh(expense, attribute_names=["category"])
    return expense


async def get_expense(session: AsyncSession, expense_id: int) -> Expense | None:
    """Get an expense by ID with category loaded."""
    result = await session.execute(
        select(Expense)
        .options(joinedload(Expense.category))
        .where(Expense.id == expense_id)
    )
    return result.scalar_one_or_none()


async def get_expenses(
    session: AsyncSession,
    skip: int = 0,
    limit: int = 20,
    category_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> tuple[list[Expense], int]:
    """
    Get expenses with filtering and pagination.
    Returns tuple of (expenses_list, total_count).
    """
    # Build base query with category joined
    query = select(Expense).options(joinedload(Expense.category))
    count_query = select(func.count(Expense.id))

    # Apply filters
    conditions = []
    if category_id:
        conditions.append(Expense.category_id == category_id)
    if start_date:
        conditions.append(Expense.expense_date >= start_date)
    if end_date:
        conditions.append(Expense.expense_date <= end_date)

    if conditions:
        query = query.where(and_(*conditions))
        count_query = count_query.where(and_(*conditions))

    # Get total count
    total_result = await session.execute(count_query)
    total = total_result.scalar_one()

    # Get paginated results (newest first)
    query = query.order_by(Expense.expense_date.desc(), Expense.id.desc()).offset(skip).limit(limit)
    result = await session.execute(query)
    expenses = list(result.unique().scalars().all())

    return expenses, total


async def update_expense(
    session: AsyncSession, expense_id: int, expense_in: ExpenseUpdate
) -> Expense | None:
    """Update an expense."""
    expense = await get_expense(session, expense_id)
    if not expense:
        return None

    update_data = expense_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(expense, field, value)

    await session.flush()
    await session.refresh(expense, attribute_names=["category"])
    return expense


async def delete_expense(session: AsyncSession, expense_id: int) -> bool:
    """Delete an expense."""
    expense = await get_expense(session, expense_id)
    if not expense:
        return False

    await session.delete(expense)
    await session.flush()
    return True


async def get_monthly_total(
    session: AsyncSession, year: int, month: int
) -> tuple[Decimal, int]:
    """Get total expenses and count for a specific month."""
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    result = await session.execute(
        select(
            func.coalesce(func.sum(Expense.amount), Decimal("0")),
            func.count(Expense.id),
        ).where(
            and_(
                Expense.expense_date >= start_date,
                Expense.expense_date < end_date,
            )
        )
    )
    total_amount, count = result.one()
    return total_amount, count


async def get_category_breakdown(
    session: AsyncSession, year: int, month: int
) -> list[dict]:
    """Get expense breakdown by category for a specific month."""
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    result = await session.execute(
        select(
            Category.id,
            Category.name,
            Category.color,
            func.coalesce(func.sum(Expense.amount), Decimal("0")).label("total_amount"),
            func.count(Expense.id).label("expense_count"),
        )
        .join(Expense, Category.id == Expense.category_id)
        .where(
            and_(
                Expense.expense_date >= start_date,
                Expense.expense_date < end_date,
            )
        )
        .group_by(Category.id, Category.name, Category.color)
        .order_by(func.sum(Expense.amount).desc())
    )

    return [
        {
            "category_id": row.id,
            "category_name": row.name,
            "category_color": row.color,
            "total_amount": row.total_amount,
            "expense_count": row.expense_count,
        }
        for row in result.all()
    ]


async def get_expense_count(session: AsyncSession) -> int:
    """Get total count of expenses."""
    result = await session.execute(select(func.count(Expense.id)))
    return result.scalar_one()


async def get_daily_spending(
    session: AsyncSession, year: int, month: int
) -> list[dict]:
    """Get daily spending totals for a specific month."""
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    result = await session.execute(
        select(
            Expense.expense_date,
            func.coalesce(func.sum(Expense.amount), Decimal("0")).label("total_amount"),
        )
        .where(
            and_(
                Expense.expense_date >= start_date,
                Expense.expense_date < end_date,
            )
        )
        .group_by(Expense.expense_date)
        .order_by(Expense.expense_date)
    )

    return [
        {
            "date": row.expense_date,
            "total_amount": float(row.total_amount),
        }
        for row in result.all()
    ]