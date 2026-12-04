"""
Test CRUD operations for expenses.

Tests cover all functions in app/crud/expense.py:
- create_expense
- get_expense
- get_expenses (with filtering and pagination)
- update_expense
- delete_expense
- get_monthly_total
- get_category_breakdown
- get_expense_count
- get_daily_spending
"""
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.expense import (
    create_expense,
    get_expense,
    get_expenses,
    update_expense,
    delete_expense,
    get_monthly_total,
    get_category_breakdown,
    get_expense_count,
    get_daily_spending,
)
from app.schemas.expense import ExpenseCreate, ExpenseUpdate
from app.models.category import Category
from app.models.expense import Expense


class TestCreateExpense:
    """Tests for create_expense function."""

    @pytest.mark.asyncio
    async def test_create_expense_basic(self, db_session: AsyncSession, test_category: Category):
        """Test creating a basic expense."""
        expense_in = ExpenseCreate(
            amount=Decimal("25.50"),
            description="Lunch",
            expense_date=date(2025, 1, 15),
            category_id=test_category.id,
        )
        expense = await create_expense(db_session, expense_in)

        assert expense.id is not None
        assert expense.amount == Decimal("25.50")
        assert expense.description == "Lunch"
        assert expense.expense_date == date(2025, 1, 15)
        assert expense.category_id == test_category.id
        assert expense.category is not None
        assert expense.category.name == "Food"

    @pytest.mark.asyncio
    async def test_create_expense_multiple(self, db_session: AsyncSession, test_category: Category):
        """Test creating multiple expenses."""
        expenses_data = [
            ExpenseCreate(
                amount=Decimal("10.00"),
                description="Coffee",
                expense_date=date(2025, 1, 1),
                category_id=test_category.id,
            ),
            ExpenseCreate(
                amount=Decimal("20.00"),
                description="Lunch",
                expense_date=date(2025, 1, 2),
                category_id=test_category.id,
            ),
        ]

        created = []
        for exp_in in expenses_data:
            exp = await create_expense(db_session, exp_in)
            created.append(exp)

        assert len(created) == 2
        assert created[0].id != created[1].id


class TestGetExpense:
    """Tests for get_expense function."""

    @pytest.mark.asyncio
    async def test_get_expense_exists(self, db_session: AsyncSession, test_expense: Expense):
        """Test getting an existing expense."""
        expense = await get_expense(db_session, test_expense.id)

        assert expense is not None
        assert expense.id == test_expense.id
        assert expense.amount == test_expense.amount
        assert expense.category is not None
        assert expense.category.name == "Food"

    @pytest.mark.asyncio
    async def test_get_expense_not_exists(self, db_session: AsyncSession):
        """Test getting a non-existent expense returns None."""
        expense = await get_expense(db_session, 999)
        assert expense is None


class TestGetExpenses:
    """Tests for get_expenses function with filtering and pagination."""

    @pytest.mark.asyncio
    async def test_get_expenses_all(self, db_session: AsyncSession, test_expenses: list[Expense]):
        """Test getting all expenses without filters."""
        expenses, total = await get_expenses(db_session)

        assert total == 4
        assert len(expenses) == 4
        # Should be ordered by date desc, then id desc
        assert expenses[0].expense_date >= expenses[1].expense_date

    @pytest.mark.asyncio
    async def test_get_expenses_pagination(self, db_session: AsyncSession, test_expenses: list[Expense]):
        """Test pagination with skip and limit."""
        expenses, total = await get_expenses(db_session, skip=0, limit=2)

        assert total == 4
        assert len(expenses) == 2

        expenses_page2, _ = await get_expenses(db_session, skip=2, limit=2)
        assert len(expenses_page2) == 2
        assert expenses_page2[0].id != expenses[0].id

    @pytest.mark.asyncio
    async def test_get_expenses_filter_by_category(
        self, db_session: AsyncSession, test_expenses: list[Expense], test_categories: list[Category]
    ):
        """Test filtering by category_id."""
        food_category_id = test_categories[0].id  # Food category

        expenses, total = await get_expenses(db_session, category_id=food_category_id)

        assert total == 2  # Lunch and Dinner are in Food category
        assert len(expenses) == 2
        for exp in expenses:
            assert exp.category_id == food_category_id

    @pytest.mark.asyncio
    async def test_get_expenses_filter_by_start_date(
        self, db_session: AsyncSession, test_expenses: list[Expense]
    ):
        """Test filtering by start_date."""
        expenses, total = await get_expenses(db_session, start_date=date(2025, 2, 1))

        assert total == 1  # Only Dinner in February
        assert len(expenses) == 1
        assert expenses[0].description == "Dinner"

    @pytest.mark.asyncio
    async def test_get_expenses_filter_by_end_date(
        self, db_session: AsyncSession, test_expenses: list[Expense]
    ):
        """Test filtering by end_date."""
        expenses, total = await get_expenses(db_session, end_date=date(2025, 1, 16))

        assert total == 2  # Lunch (Jan 15) and Bus fare (Jan 16)
        assert len(expenses) == 2

    @pytest.mark.asyncio
    async def test_get_expenses_filter_by_date_range(
        self, db_session: AsyncSession, test_expenses: list[Expense]
    ):
        """Test filtering by both start_date and end_date."""
        expenses, total = await get_expenses(
            db_session,
            start_date=date(2025, 1, 15),
            end_date=date(2025, 1, 16),
        )

        assert total == 2  # Lunch and Bus fare
        assert len(expenses) == 2

    @pytest.mark.asyncio
    async def test_get_expenses_combined_filters(
        self, db_session: AsyncSession, test_expenses: list[Expense], test_categories: list[Category]
    ):
        """Test combining category and date filters."""
        food_category_id = test_categories[0].id

        expenses, total = await get_expenses(
            db_session,
            category_id=food_category_id,
            start_date=date(2025, 1, 1),
            end_date=date(2025, 1, 31),
        )

        assert total == 1  # Only Lunch in Food category in January
        assert len(expenses) == 1
        assert expenses[0].description == "Lunch"

    @pytest.mark.asyncio
    async def test_get_expenses_empty_result(self, db_session: AsyncSession):
        """Test getting expenses when none exist."""
        expenses, total = await get_expenses(db_session)
        assert total == 0
        assert len(expenses) == 0

    @pytest.mark.asyncio
    async def test_get_expenses_filter_no_match(
        self, db_session: AsyncSession, test_expenses: list[Expense], test_categories: list[Category]
    ):
        """Test filtering by category with no matching expenses."""
        # Use a category that has no expenses
        empty_category = Category(name="Empty", color="#FFFFFF")
        db_session.add(empty_category)
        await db_session.flush()

        expenses, total = await get_expenses(db_session, category_id=empty_category.id)

        assert total == 0
        assert len(expenses) == 0


class TestUpdateExpense:
    """Tests for update_expense function."""

    @pytest.mark.asyncio
    async def test_update_expense_amount(self, db_session: AsyncSession, test_expense: Expense):
        """Test updating expense amount."""
        update = ExpenseUpdate(amount=Decimal("35.00"))
        updated = await update_expense(db_session, test_expense.id, update)

        assert updated is not None
        assert updated.amount == Decimal("35.00")
        assert updated.description == test_expense.description  # unchanged

    @pytest.mark.asyncio
    async def test_update_expense_description(self, db_session: AsyncSession, test_expense: Expense):
        """Test updating expense description."""
        update = ExpenseUpdate(description="Updated lunch")
        updated = await update_expense(db_session, test_expense.id, update)

        assert updated is not None
        assert updated.description == "Updated lunch"
        assert updated.amount == test_expense.amount  # unchanged

    @pytest.mark.asyncio
    async def test_update_expense_date(self, db_session: AsyncSession, test_expense: Expense):
        """Test updating expense date."""
        new_date = date(2025, 2, 15)
        update = ExpenseUpdate(expense_date=new_date)
        updated = await update_expense(db_session, test_expense.id, update)

        assert updated is not None
        assert updated.expense_date == new_date

    @pytest.mark.asyncio
    async def test_update_expense_category(self, db_session: AsyncSession, test_expense: Expense):
        """Test updating expense category."""
        # Create a transport category directly (avoid fixture conflict)
        transport_category = Category(name="Transport", description="Transport expenses", color="#33FF57")
        db_session.add(transport_category)
        await db_session.flush()
        await db_session.refresh(transport_category)

        update = ExpenseUpdate(category_id=transport_category.id)
        updated = await update_expense(db_session, test_expense.id, update)

        assert updated is not None
        assert updated.category_id == transport_category.id
        assert updated.category.name == "Transport"

    @pytest.mark.asyncio
    async def test_update_expense_multiple_fields(self, db_session: AsyncSession, test_expense: Expense):
        """Test updating multiple fields at once."""
        update = ExpenseUpdate(
            amount=Decimal("50.00"),
            description="Expensive lunch",
            expense_date=date(2025, 3, 1),
        )
        updated = await update_expense(db_session, test_expense.id, update)

        assert updated is not None
        assert updated.amount == Decimal("50.00")
        assert updated.description == "Expensive lunch"
        assert updated.expense_date == date(2025, 3, 1)

    @pytest.mark.asyncio
    async def test_update_expense_not_found(self, db_session: AsyncSession):
        """Test updating non-existent expense returns None."""
        update = ExpenseUpdate(amount=Decimal("10.00"))
        updated = await update_expense(db_session, 999, update)
        assert updated is None

    @pytest.mark.asyncio
    async def test_update_expense_partial_update(self, db_session: AsyncSession, test_expense: Expense):
        """Test that only provided fields are updated (exclude_unset)."""
        original_amount = test_expense.amount
        original_description = test_expense.description

        # Only update description
        update = ExpenseUpdate(description="New description")
        updated = await update_expense(db_session, test_expense.id, update)

        assert updated is not None
        assert updated.description == "New description"
        assert updated.amount == original_amount  # unchanged


class TestDeleteExpense:
    """Tests for delete_expense function."""

    @pytest.mark.asyncio
    async def test_delete_expense_exists(self, db_session: AsyncSession, test_expense: Expense):
        """Test deleting an existing expense."""
        expense_id = test_expense.id
        result = await delete_expense(db_session, expense_id)

        assert result is True

        # Verify it's deleted
        deleted = await get_expense(db_session, expense_id)
        assert deleted is None

    @pytest.mark.asyncio
    async def test_delete_expense_not_exists(self, db_session: AsyncSession):
        """Test deleting non-existent expense returns False."""
        result = await delete_expense(db_session, 999)
        assert result is False


class TestGetMonthlyTotal:
    """Tests for get_monthly_total function."""

    @pytest.mark.asyncio
    async def test_get_monthly_total_with_data(
        self, db_session: AsyncSession, test_expenses: list[Expense]
    ):
        """Test getting monthly total for a month with expenses."""
        # January 2025 has 3 expenses: 25.50 + 15.00 + 50.00 = 90.50
        total, count = await get_monthly_total(db_session, 2025, 1)

        assert total == Decimal("90.50")
        assert count == 3

    @pytest.mark.asyncio
    async def test_get_monthly_total_february(
        self, db_session: AsyncSession, test_expenses: list[Expense]
    ):
        """Test getting monthly total for February."""
        # February 2025 has 1 expense: 30.00
        total, count = await get_monthly_total(db_session, 2025, 2)

        assert total == Decimal("30.00")
        assert count == 1

    @pytest.mark.asyncio
    async def test_get_monthly_total_empty_month(self, db_session: AsyncSession):
        """Test getting monthly total for a month with no expenses."""
        total, count = await get_monthly_total(db_session, 2025, 3)

        assert total == Decimal("0")
        assert count == 0

    @pytest.mark.asyncio
    async def test_get_monthly_total_december_boundary(self, db_session: AsyncSession, test_category: Category):
        """Test December month boundary (next year January)."""
        # Add expense on Dec 31
        exp = Expense(
            amount=Decimal("100.00"),
            description="New Year Eve",
            expense_date=date(2025, 12, 31),
            category_id=test_category.id,
        )
        db_session.add(exp)
        await db_session.flush()

        total, count = await get_monthly_total(db_session, 2025, 12)
        assert total == Decimal("100.00")
        assert count == 1


class TestGetCategoryBreakdown:
    """Tests for get_category_breakdown function."""

    @pytest.mark.asyncio
    async def test_get_category_breakdown_january(
        self, db_session: AsyncSession, test_expenses: list[Expense], test_categories: list[Category]
    ):
        """Test category breakdown for January."""
        breakdown = await get_category_breakdown(db_session, 2025, 1)

        # Should have 3 categories with expenses in January
        assert len(breakdown) == 3

        # Check Food category (Lunch 25.50)
        food = next(b for b in breakdown if b["category_name"] == "Food")
        assert food["total_amount"] == Decimal("25.50")
        assert food["expense_count"] == 1
        assert food["category_color"] == "#FF5733"

        # Check Transport category (Bus fare 15.00)
        transport = next(b for b in breakdown if b["category_name"] == "Transport")
        assert transport["total_amount"] == Decimal("15.00")
        assert transport["expense_count"] == 1

        # Check Entertainment category (Movie 50.00)
        entertainment = next(b for b in breakdown if b["category_name"] == "Entertainment")
        assert entertainment["total_amount"] == Decimal("50.00")
        assert entertainment["expense_count"] == 1

    @pytest.mark.asyncio
    async def test_get_category_breakdown_ordered_by_amount(
        self, db_session: AsyncSession, test_expenses: list[Expense]
    ):
        """Test breakdown is ordered by total amount descending."""
        breakdown = await get_category_breakdown(db_session, 2025, 1)

        amounts = [b["total_amount"] for b in breakdown]
        assert amounts == sorted(amounts, reverse=True)

    @pytest.mark.asyncio
    async def test_get_category_breakdown_empty_month(self, db_session: AsyncSession):
        """Test breakdown for month with no expenses."""
        breakdown = await get_category_breakdown(db_session, 2025, 3)
        assert breakdown == []


class TestGetExpenseCount:
    """Tests for get_expense_count function."""

    @pytest.mark.asyncio
    async def test_get_expense_count_with_data(
        self, db_session: AsyncSession, test_expenses: list[Expense]
    ):
        """Test getting total expense count."""
        count = await get_expense_count(db_session)
        assert count == 4

    @pytest.mark.asyncio
    async def test_get_expense_count_empty(self, db_session: AsyncSession):
        """Test getting expense count when none exist."""
        count = await get_expense_count(db_session)
        assert count == 0


class TestGetDailySpending:
    """Tests for get_daily_spending function."""

    @pytest.mark.asyncio
    async def test_get_daily_spending_january(
        self, db_session: AsyncSession, test_expenses: list[Expense]
    ):
        """Test daily spending for January."""
        daily = await get_daily_spending(db_session, 2025, 1)

        # Should have 3 days with expenses
        assert len(daily) == 3

        # Check specific days
        day_15 = next(d for d in daily if d["date"] == date(2025, 1, 15))
        assert day_15["total_amount"] == 25.50

        day_16 = next(d for d in daily if d["date"] == date(2025, 1, 16))
        assert day_16["total_amount"] == 15.00

        day_17 = next(d for d in daily if d["date"] == date(2025, 1, 17))
        assert day_17["total_amount"] == 50.00

    @pytest.mark.asyncio
    async def test_get_daily_spending_ordered_by_date(
        self, db_session: AsyncSession, test_expenses: list[Expense]
    ):
        """Test daily spending is ordered by date."""
        daily = await get_daily_spending(db_session, 2025, 1)

        dates = [d["date"] for d in daily]
        assert dates == sorted(dates)

    @pytest.mark.asyncio
    async def test_get_daily_spending_empty_month(self, db_session: AsyncSession):
        """Test daily spending for month with no expenses."""
        daily = await get_daily_spending(db_session, 2025, 3)
        assert daily == []


class TestExpenseCRUDIntegration:
    """Integration tests combining multiple CRUD operations."""

    @pytest.mark.asyncio
    async def test_full_crud_cycle(self, db_session: AsyncSession, test_category: Category):
        """Test complete create-read-update-delete cycle."""
        # Create
        expense_in = ExpenseCreate(
            amount=Decimal("100.00"),
            description="Test expense",
            expense_date=date(2025, 6, 15),
            category_id=test_category.id,
        )
        created = await create_expense(db_session, expense_in)
        assert created.id is not None

        # Read
        retrieved = await get_expense(db_session, created.id)
        assert retrieved is not None
        assert retrieved.amount == Decimal("100.00")

        # Update
        updated = await update_expense(
            db_session,
            created.id,
            ExpenseUpdate(amount=Decimal("150.00"), description="Updated"),
        )
        assert updated is not None
        assert updated.amount == Decimal("150.00")
        assert updated.description == "Updated"

        # Verify update persisted
        retrieved = await get_expense(db_session, created.id)
        assert retrieved.amount == Decimal("150.00")

        # Delete
        deleted = await delete_expense(db_session, created.id)
        assert deleted is True

        # Verify deleted
        retrieved = await get_expense(db_session, created.id)
        assert retrieved is None

    @pytest.mark.asyncio
    async def test_foreign_key_constraint_on_delete_category(
        self, db_session: AsyncSession, test_category: Category
    ):
        """Test that deleting a category with expenses raises IntegrityError."""
        from sqlalchemy.exc import IntegrityError

        # Create expense in category
        expense_in = ExpenseCreate(
            amount=Decimal("50.00"),
            description="Test",
            expense_date=date(2025, 1, 1),
            category_id=test_category.id,
        )
        await create_expense(db_session, expense_in)

        # Try to delete category - should raise IntegrityError
        from app.crud.category import delete_category

        with pytest.raises(IntegrityError):
            await delete_category(db_session, test_category.id)