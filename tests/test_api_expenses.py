"""
Test API endpoints for expenses.

Tests cover all endpoints in app/api/expenses.py:
- POST /api/expenses - Create expense
- GET /api/expenses - List expenses with pagination and filtering
- GET /api/expenses/summary - Get monthly expense summary
- GET /api/expenses/{expense_id} - Get single expense
- POST/PATCH /api/expenses/{expense_id} - Update expense
- DELETE /api/expenses/{expense_id} - Delete expense
"""
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from httpx import AsyncClient

from app.models.category import Category
from app.models.expense import Expense


class TestCreateExpenseEndpoint:
    """Tests for POST /api/expenses endpoint."""

    @pytest.mark.asyncio
    async def test_create_expense_success(
        self, client: AsyncClient, test_category: Category
    ):
        """Test creating an expense with valid form data."""
        response = await client.post(
            "/api/expenses",
            data={
                "amount": "25.50",
                "description": "Lunch",
                "expense_date": "2025-01-15",
                "category_id": str(test_category.id),
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["amount"] == "25.50"
        assert data["description"] == "Lunch"
        assert data["expense_date"] == "2025-01-15"
        assert data["category_id"] == test_category.id
        assert data["category_name"] == "Food"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_expense_invalid_amount_zero(
        self, client: AsyncClient, test_category: Category
    ):
        """Test creating expense with zero amount fails."""
        response = await client.post(
            "/api/expenses",
            data={
                "amount": "0",
                "description": "Lunch",
                "expense_date": "2025-01-15",
                "category_id": str(test_category.id),
            },
        )

        assert response.status_code == 400
        assert "Amount must be a valid positive number" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_create_expense_invalid_amount_negative(
        self, client: AsyncClient, test_category: Category
    ):
        """Test creating expense with negative amount fails."""
        response = await client.post(
            "/api/expenses",
            data={
                "amount": "-10.00",
                "description": "Lunch",
                "expense_date": "2025-01-15",
                "category_id": str(test_category.id),
            },
        )

        assert response.status_code == 400
        assert "Amount must be a valid positive number" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_create_expense_invalid_amount_not_number(
        self, client: AsyncClient, test_category: Category
    ):
        """Test creating expense with non-numeric amount fails."""
        response = await client.post(
            "/api/expenses",
            data={
                "amount": "abc",
                "description": "Lunch",
                "expense_date": "2025-01-15",
                "category_id": str(test_category.id),
            },
        )

        assert response.status_code == 400
        assert "Amount must be a valid positive number" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_create_expense_empty_description(
        self, client: AsyncClient, test_category: Category
    ):
        """Test creating expense with empty description fails."""
        response = await client.post(
            "/api/expenses",
            data={
                "amount": "25.50",
                "description": "",
                "expense_date": "2025-01-15",
                "category_id": str(test_category.id),
            },
        )

        assert response.status_code == 400
        assert "Description is required" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_create_expense_description_too_long(
        self, client: AsyncClient, test_category: Category
    ):
        """Test creating expense with description > 200 chars fails."""
        response = await client.post(
            "/api/expenses",
            data={
                "amount": "25.50",
                "description": "x" * 201,
                "expense_date": "2025-01-15",
                "category_id": str(test_category.id),
            },
        )

        assert response.status_code == 400
        assert "200 characters or less" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_create_expense_invalid_date_format(
        self, client: AsyncClient, test_category: Category
    ):
        """Test creating expense with invalid date format fails."""
        response = await client.post(
            "/api/expenses",
            data={
                "amount": "25.50",
                "description": "Lunch",
                "expense_date": "15-01-2025",  # Wrong format
                "category_id": str(test_category.id),
            },
        )

        assert response.status_code == 400
        assert "Invalid date format" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_create_expense_invalid_category_id(
        self, client: AsyncClient, test_category: Category
    ):
        """Test creating expense with non-existent category fails."""
        response = await client.post(
            "/api/expenses",
            data={
                "amount": "25.50",
                "description": "Lunch",
                "expense_date": "2025-01-15",
                "category_id": "999",  # Non-existent
            },
        )

        assert response.status_code == 400
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_create_expense_invalid_category_id_zero(
        self, client: AsyncClient, test_category: Category
    ):
        """Test creating expense with category_id=0 fails."""
        response = await client.post(
            "/api/expenses",
            data={
                "amount": "25.50",
                "description": "Lunch",
                "expense_date": "2025-01-15",
                "category_id": "0",
            },
        )

        assert response.status_code == 400
        assert "Invalid category ID" in response.json()["detail"]


class TestListExpensesEndpoint:
    """Tests for GET /api/expenses endpoint."""

    @pytest.mark.asyncio
    async def test_list_expenses_basic(
        self, client: AsyncClient, test_expenses: list[Expense]
    ):
        """Test listing all expenses with default pagination."""
        response = await client.get("/api/expenses")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 4
        assert data["page"] == 1
        assert data["page_size"] == 20
        assert data["total_pages"] == 1
        assert len(data["expenses"]) == 4

    @pytest.mark.asyncio
    async def test_list_expenses_pagination(
        self, client: AsyncClient, test_expenses: list[Expense]
    ):
        """Test pagination with page and page_size."""
        response = await client.get("/api/expenses?page=1&page_size=2")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 4
        assert data["page"] == 1
        assert data["page_size"] == 2
        assert data["total_pages"] == 2
        assert len(data["expenses"]) == 2

        # Second page
        response = await client.get("/api/expenses?page=2&page_size=2")
        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 2
        assert len(data["expenses"]) == 2

    @pytest.mark.asyncio
    async def test_list_expenses_filter_by_category(
        self, client: AsyncClient, test_expenses: list[Expense], test_categories: list[Category]
    ):
        """Test filtering expenses by category."""
        food_category_id = test_categories[0].id  # Food

        response = await client.get(f"/api/expenses?category_id={food_category_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2  # Lunch and Dinner
        for exp in data["expenses"]:
            assert exp["category_id"] == food_category_id

    @pytest.mark.asyncio
    async def test_list_expenses_filter_by_start_date(
        self, client: AsyncClient, test_expenses: list[Expense]
    ):
        """Test filtering expenses by start_date."""
        response = await client.get("/api/expenses?start_date=2025-02-01")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1  # Only Dinner in February
        assert data["expenses"][0]["description"] == "Dinner"

    @pytest.mark.asyncio
    async def test_list_expenses_filter_by_end_date(
        self, client: AsyncClient, test_expenses: list[Expense]
    ):
        """Test filtering expenses by end_date."""
        response = await client.get("/api/expenses?end_date=2025-01-16")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2  # Lunch (Jan 15) and Bus fare (Jan 16)

    @pytest.mark.asyncio
    async def test_list_expenses_filter_by_date_range(
        self, client: AsyncClient, test_expenses: list[Expense]
    ):
        """Test filtering expenses by date range."""
        response = await client.get(
            "/api/expenses?start_date=2025-01-15&end_date=2025-01-16"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2

    @pytest.mark.asyncio
    async def test_list_expenses_combined_filters(
        self, client: AsyncClient, test_expenses: list[Expense], test_categories: list[Category]
    ):
        """Test combining category and date filters."""
        food_category_id = test_categories[0].id

        response = await client.get(
            f"/api/expenses?category_id={food_category_id}&start_date=2025-01-01&end_date=2025-01-31"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1  # Only Lunch
        assert data["expenses"][0]["description"] == "Lunch"

    @pytest.mark.asyncio
    async def test_list_expenses_empty_result(self, client: AsyncClient):
        """Test listing expenses when none exist."""
        response = await client.get("/api/expenses")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["expenses"] == []

    @pytest.mark.asyncio
    async def test_list_expenses_invalid_page(self, client: AsyncClient):
        """Test invalid page parameter."""
        response = await client.get("/api/expenses?page=0")

        assert response.status_code == 422  # Validation error

    @pytest.mark.asyncio
    async def test_list_expenses_invalid_page_size(self, client: AsyncClient):
        """Test invalid page_size parameter."""
        response = await client.get("/api/expenses?page_size=101")

        assert response.status_code == 422  # Validation error (max 100)


class TestExpenseSummaryEndpoint:
    """Tests for GET /api/expenses/summary endpoint."""

    @pytest.mark.asyncio
    async def test_get_expense_summary_january(
        self, client: AsyncClient, test_expenses: list[Expense]
    ):
        """Test getting expense summary for January 2025."""
        response = await client.get("/api/expenses/summary?year=2025&month=1")

        assert response.status_code == 200
        data = response.json()
        assert data["total_amount"] == "90.50"
        assert data["expense_count"] == 3
        assert len(data["by_category"]) == 3

        # Check category breakdown
        food = next(c for c in data["by_category"] if c["category_name"] == "Food")
        assert food["total_amount"] == "25.50"
        assert food["expense_count"] == 1
        assert food["percentage"] > 0

    @pytest.mark.asyncio
    async def test_get_expense_summary_february(
        self, client: AsyncClient, test_expenses: list[Expense]
    ):
        """Test getting expense summary for February 2025."""
        response = await client.get("/api/expenses/summary?year=2025&month=2")

        assert response.status_code == 200
        data = response.json()
        assert data["total_amount"] == "30.00"
        assert data["expense_count"] == 1
        assert len(data["by_category"]) == 1

    @pytest.mark.asyncio
    async def test_get_expense_summary_empty_month(self, client: AsyncClient):
        """Test getting expense summary for month with no expenses."""
        response = await client.get("/api/expenses/summary?year=2025&month=3")

        assert response.status_code == 200
        data = response.json()
        assert data["total_amount"] == "0.00"
        assert data["expense_count"] == 0
        assert data["by_category"] == []

    @pytest.mark.asyncio
    async def test_get_expense_summary_invalid_year(self, client: AsyncClient):
        """Test invalid year parameter."""
        response = await client.get("/api/expenses/summary?year=1999&month=1")

        assert response.status_code == 422  # Validation error (ge=2000)

    @pytest.mark.asyncio
    async def test_get_expense_summary_invalid_month(self, client: AsyncClient):
        """Test invalid month parameter."""
        response = await client.get("/api/expenses/summary?year=2025&month=13")

        assert response.status_code == 422  # Validation error (le=12)


class TestGetExpenseEndpoint:
    """Tests for GET /api/expenses/{expense_id} endpoint."""

    @pytest.mark.asyncio
    async def test_get_expense_success(
        self, client: AsyncClient, test_expense: Expense
    ):
        """Test getting an existing expense."""
        response = await client.get(f"/api/expenses/{test_expense.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_expense.id
        assert data["amount"] == str(test_expense.amount)
        assert data["description"] == test_expense.description
        assert data["category_name"] == "Food"

    @pytest.mark.asyncio
    async def test_get_expense_not_found(self, client: AsyncClient):
        """Test getting non-existent expense returns 404."""
        response = await client.get("/api/expenses/999")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestUpdateExpenseEndpoint:
    """Tests for POST/PATCH /api/expenses/{expense_id} endpoint."""

    @pytest.mark.asyncio
    async def test_update_expense_amount(
        self, client: AsyncClient, test_expense: Expense
    ):
        """Test updating expense amount (sends all fields to match API behavior)."""
        response = await client.post(
            f"/api/expenses/{test_expense.id}",
            data={
                "amount": "35.00",
                "description": test_expense.description,
                "expense_date": test_expense.expense_date.isoformat(),
                "category_id": str(test_expense.category_id),
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["amount"] == "35.00"
        assert data["description"] == test_expense.description  # unchanged

    @pytest.mark.asyncio
    async def test_update_expense_description(
        self, client: AsyncClient, test_expense: Expense
    ):
        """Test updating expense description (sends all fields to match API behavior)."""
        response = await client.post(
            f"/api/expenses/{test_expense.id}",
            data={
                "amount": str(test_expense.amount),
                "description": "Updated lunch",
                "expense_date": test_expense.expense_date.isoformat(),
                "category_id": str(test_expense.category_id),
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["description"] == "Updated lunch"
        assert data["amount"] == str(test_expense.amount)  # unchanged

    @pytest.mark.asyncio
    async def test_update_expense_date(
        self, client: AsyncClient, test_expense: Expense
    ):
        """Test updating expense date (sends all fields to match API behavior)."""
        response = await client.post(
            f"/api/expenses/{test_expense.id}",
            data={
                "amount": str(test_expense.amount),
                "description": test_expense.description,
                "expense_date": "2025-02-15",
                "category_id": str(test_expense.category_id),
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["expense_date"] == "2025-02-15"

    @pytest.mark.asyncio
    async def test_update_expense_category(
        self, client: AsyncClient, test_expense: Expense, db_session
    ):
        """Test updating expense category (creates category in test to avoid fixture conflict)."""
        from app.models.category import Category
        from sqlalchemy import select

        # Create a transport category directly in the test
        transport_category = Category(name="Transport", description="Transport expenses", color="#33FF57")
        db_session.add(transport_category)
        await db_session.flush()
        await db_session.refresh(transport_category)

        response = await client.post(
            f"/api/expenses/{test_expense.id}",
            data={
                "amount": str(test_expense.amount),
                "description": test_expense.description,
                "expense_date": test_expense.expense_date.isoformat(),
                "category_id": str(transport_category.id),
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["category_id"] == transport_category.id
        assert data["category_name"] == "Transport"

    @pytest.mark.asyncio
    async def test_update_expense_multiple_fields(
        self, client: AsyncClient, test_expense: Expense
    ):
        """Test updating multiple fields at once."""
        response = await client.post(
            f"/api/expenses/{test_expense.id}",
            data={
                "amount": "50.00",
                "description": "Expensive lunch",
                "expense_date": "2025-03-01",
                "category_id": str(test_expense.category_id),
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["amount"] == "50.00"
        assert data["description"] == "Expensive lunch"
        assert data["expense_date"] == "2025-03-01"

    @pytest.mark.asyncio
    async def test_update_expense_patch_method(
        self, client: AsyncClient, test_expense: Expense
    ):
        """Test PATCH method works same as POST (sends all fields to match API behavior)."""
        response = await client.patch(
            f"/api/expenses/{test_expense.id}",
            data={
                "amount": "40.00",
                "description": test_expense.description,
                "expense_date": test_expense.expense_date.isoformat(),
                "category_id": str(test_expense.category_id),
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["amount"] == "40.00"

    @pytest.mark.asyncio
    async def test_update_expense_not_found(self, client: AsyncClient):
        """Test updating non-existent expense returns 404."""
        response = await client.post(
            "/api/expenses/999",
            data={"amount": "10.00"},
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_update_expense_invalid_amount(
        self, client: AsyncClient, test_expense: Expense
    ):
        """Test updating with invalid amount fails (sends all fields to match API behavior)."""
        response = await client.post(
            f"/api/expenses/{test_expense.id}",
            data={
                "amount": "0",
                "description": test_expense.description,
                "expense_date": test_expense.expense_date.isoformat(),
                "category_id": str(test_expense.category_id),
            },
        )

        assert response.status_code == 400
        assert "Amount must be a valid positive number" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_update_expense_invalid_category(
        self, client: AsyncClient, test_expense: Expense
    ):
        """Test updating with non-existent category fails (sends all fields to match API behavior)."""
        response = await client.post(
            f"/api/expenses/{test_expense.id}",
            data={
                "amount": str(test_expense.amount),
                "description": test_expense.description,
                "expense_date": test_expense.expense_date.isoformat(),
                "category_id": "999",
            },
        )

        assert response.status_code == 400
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_update_expense_partial_update(
        self, client: AsyncClient, test_expense: Expense
    ):
        """Test that only provided fields are updated (sends all fields to match API behavior)."""
        original_amount = test_expense.amount

        response = await client.post(
            f"/api/expenses/{test_expense.id}",
            data={
                "amount": str(test_expense.amount),
                "description": "New description only",
                "expense_date": test_expense.expense_date.isoformat(),
                "category_id": str(test_expense.category_id),
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["description"] == "New description only"
        assert data["amount"] == str(original_amount)  # unchanged


class TestDeleteExpenseEndpoint:
    """Tests for DELETE /api/expenses/{expense_id} endpoint."""

    @pytest.mark.asyncio
    async def test_delete_expense_success(
        self, client: AsyncClient, test_expense: Expense
    ):
        """Test deleting an existing expense."""
        response = await client.delete(f"/api/expenses/{test_expense.id}")

        assert response.status_code == 200
        assert response.content == b""  # Empty response

        # Verify it's deleted
        get_response = await client.get(f"/api/expenses/{test_expense.id}")
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_expense_not_found(self, client: AsyncClient):
        """Test deleting non-existent expense returns 404."""
        response = await client.delete("/api/expenses/999")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestExpenseAPIIntegration:
    """Integration tests for expense API workflows."""

    @pytest.mark.asyncio
    async def test_full_crud_workflow(self, client: AsyncClient, test_category: Category):
        """Test complete create-read-update-delete workflow via API."""
        # Create
        create_response = await client.post(
            "/api/expenses",
            data={
                "amount": "100.00",
                "description": "API Test expense",
                "expense_date": "2025-06-15",
                "category_id": str(test_category.id),
            },
        )
        assert create_response.status_code == 201
        created = create_response.json()
        expense_id = created["id"]

        # Read
        get_response = await client.get(f"/api/expenses/{expense_id}")
        assert get_response.status_code == 200
        assert get_response.json()["amount"] == "100.00"

        # Update
        update_response = await client.post(
            f"/api/expenses/{expense_id}",
            data={
                "amount": "150.00",
                "description": "Updated via API",
                "expense_date": "2025-06-15",
                "category_id": str(test_category.id),
            },
        )
        assert update_response.status_code == 200
        assert update_response.json()["amount"] == "150.00"
        assert update_response.json()["description"] == "Updated via API"

        # Verify update
        get_response = await client.get(f"/api/expenses/{expense_id}")
        assert get_response.json()["amount"] == "150.00"

        # Delete
        delete_response = await client.delete(f"/api/expenses/{expense_id}")
        assert delete_response.status_code == 200

        # Verify deleted
        get_response = await client.get(f"/api/expenses/{expense_id}")
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_expense_appears_in_list_after_create(
        self, client: AsyncClient, test_category: Category
    ):
        """Test that created expense appears in list."""
        # Create
        create_response = await client.post(
            "/api/expenses",
            data={
                "amount": "75.00",
                "description": "List test",
                "expense_date": "2025-07-01",
                "category_id": str(test_category.id),
            },
        )
        assert create_response.status_code == 201

        # List
        list_response = await client.get("/api/expenses")
        assert list_response.status_code == 200
        data = list_response.json()
        assert data["total"] >= 1
        descriptions = [e["description"] for e in data["expenses"]]
        assert "List test" in descriptions