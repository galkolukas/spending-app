"""
Test Pydantic schema validation for Expense and Category models.

Tests cover:
- Valid data creation
- Validation errors for invalid data
- Edge cases (boundary values, empty strings, etc.)
"""
from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.expense import ExpenseCreate, ExpenseUpdate, ExpenseResponse
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse


class TestExpenseSchemas:
    """Tests for Expense Pydantic schemas."""

    def test_expense_create_valid(self):
        """Test creating a valid ExpenseCreate."""
        expense = ExpenseCreate(
            amount=Decimal("25.50"),
            description="Lunch",
            expense_date=date(2025, 1, 15),
            category_id=1,
        )
        assert expense.amount == Decimal("25.50")
        assert expense.description == "Lunch"
        assert expense.expense_date == date(2025, 1, 15)
        assert expense.category_id == 1

    def test_expense_create_invalid_amount_zero(self):
        """Test that amount must be greater than zero."""
        with pytest.raises(ValidationError) as exc_info:
            ExpenseCreate(
                amount=Decimal("0"),
                description="Lunch",
                expense_date=date(2025, 1, 15),
                category_id=1,
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("amount",) for e in errors)

    def test_expense_create_invalid_amount_negative(self):
        """Test that amount cannot be negative."""
        with pytest.raises(ValidationError) as exc_info:
            ExpenseCreate(
                amount=Decimal("-10.00"),
                description="Lunch",
                expense_date=date(2025, 1, 15),
                category_id=1,
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("amount",) for e in errors)

    def test_expense_create_invalid_amount_too_many_decimals(self):
        """Test that amount cannot have more than 2 decimal places."""
        with pytest.raises(ValidationError) as exc_info:
            ExpenseCreate(
                amount=Decimal("25.555"),
                description="Lunch",
                expense_date=date(2025, 1, 15),
                category_id=1,
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("amount",) for e in errors)

    def test_expense_create_invalid_description_empty(self):
        """Test that description cannot be empty."""
        with pytest.raises(ValidationError) as exc_info:
            ExpenseCreate(
                amount=Decimal("25.50"),
                description="",
                expense_date=date(2025, 1, 15),
                category_id=1,
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("description",) for e in errors)

    def test_expense_create_invalid_description_too_long(self):
        """Test that description cannot exceed 200 characters."""
        with pytest.raises(ValidationError) as exc_info:
            ExpenseCreate(
                amount=Decimal("25.50"),
                description="x" * 201,
                expense_date=date(2025, 1, 15),
                category_id=1,
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("description",) for e in errors)

    def test_expense_create_invalid_category_id_zero(self):
        """Test that category_id must be greater than zero."""
        with pytest.raises(ValidationError) as exc_info:
            ExpenseCreate(
                amount=Decimal("25.50"),
                description="Lunch",
                expense_date=date(2025, 1, 15),
                category_id=0,
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("category_id",) for e in errors)

    def test_expense_create_invalid_category_id_negative(self):
        """Test that category_id cannot be negative."""
        with pytest.raises(ValidationError) as exc_info:
            ExpenseCreate(
                amount=Decimal("25.50"),
                description="Lunch",
                expense_date=date(2025, 1, 15),
                category_id=-1,
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("category_id",) for e in errors)

    def test_expense_update_valid_partial(self):
        """Test partial update with only some fields."""
        update = ExpenseUpdate(amount=Decimal("30.00"))
        assert update.amount == Decimal("30.00")
        assert update.description is None
        assert update.expense_date is None
        assert update.category_id is None

    def test_expense_update_valid_full(self):
        """Test full update with all fields."""
        update = ExpenseUpdate(
            amount=Decimal("30.00"),
            description="Updated lunch",
            expense_date=date(2025, 2, 1),
            category_id=2,
        )
        assert update.amount == Decimal("30.00")
        assert update.description == "Updated lunch"
        assert update.expense_date == date(2025, 2, 1)
        assert update.category_id == 2

    def test_expense_update_invalid_amount_zero(self):
        """Test that update amount must be greater than zero."""
        with pytest.raises(ValidationError) as exc_info:
            ExpenseUpdate(amount=Decimal("0"))
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("amount",) for e in errors)

    def test_expense_update_invalid_description_too_long(self):
        """Test that update description cannot exceed 200 characters."""
        with pytest.raises(ValidationError) as exc_info:
            ExpenseUpdate(description="x" * 201)
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("description",) for e in errors)

    def test_expense_update_invalid_category_id_zero(self):
        """Test that update category_id must be greater than zero."""
        with pytest.raises(ValidationError) as exc_info:
            ExpenseUpdate(category_id=0)
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("category_id",) for e in errors)

    def test_expense_response_from_attributes(self):
        """Test ExpenseResponse can be created from ORM model."""
        # This tests the from_attributes config
        expense_data = {
            "id": 1,
            "amount": Decimal("25.50"),
            "description": "Lunch",
            "expense_date": date(2025, 1, 15),
            "category_id": 1,
            "category_name": "Food",
            "category_color": "#FF5733",
        }
        response = ExpenseResponse(**expense_data)
        assert response.id == 1
        assert response.category_name == "Food"
        assert response.category_color == "#FF5733"


class TestCategorySchemas:
    """Tests for Category Pydantic schemas."""

    def test_category_create_valid(self):
        """Test creating a valid CategoryCreate."""
        category = CategoryCreate(
            name="Food",
            description="Food expenses",
            color="#FF5733",
        )
        assert category.name == "Food"
        assert category.description == "Food expenses"
        assert category.color == "#FF5733"

    def test_category_create_valid_minimal(self):
        """Test creating a category with only required fields."""
        category = CategoryCreate(name="Food")
        assert category.name == "Food"
        assert category.description is None
        assert category.color == "#3B82F6"  # default

    def test_category_create_invalid_name_empty(self):
        """Test that name cannot be empty."""
        with pytest.raises(ValidationError) as exc_info:
            CategoryCreate(name="")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("name",) for e in errors)

    def test_category_create_invalid_name_too_long(self):
        """Test that name cannot exceed 50 characters."""
        with pytest.raises(ValidationError) as exc_info:
            CategoryCreate(name="x" * 51)
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("name",) for e in errors)

    def test_category_create_invalid_description_too_long(self):
        """Test that description cannot exceed 200 characters."""
        with pytest.raises(ValidationError) as exc_info:
            CategoryCreate(name="Food", description="x" * 201)
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("description",) for e in errors)

    def test_category_create_invalid_color_format(self):
        """Test that color must be valid hex format."""
        with pytest.raises(ValidationError) as exc_info:
            CategoryCreate(name="Food", color="FF5733")  # missing #
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("color",) for e in errors)

    def test_category_create_invalid_color_short(self):
        """Test that color must be 7 characters (# + 6 hex)."""
        with pytest.raises(ValidationError) as exc_info:
            CategoryCreate(name="Food", color="#FF573")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("color",) for e in errors)

    def test_category_create_invalid_color_long(self):
        """Test that color cannot exceed 7 characters."""
        with pytest.raises(ValidationError) as exc_info:
            CategoryCreate(name="Food", color="#FF57333")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("color",) for e in errors)

    def test_category_create_invalid_color_invalid_chars(self):
        """Test that color must contain only valid hex characters."""
        with pytest.raises(ValidationError) as exc_info:
            CategoryCreate(name="Food", color="#GGGGGG")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("color",) for e in errors)

    def test_category_update_valid_partial(self):
        """Test partial update with only some fields."""
        update = CategoryUpdate(name="Updated Food")
        assert update.name == "Updated Food"
        assert update.description is None
        assert update.color is None

    def test_category_update_valid_full(self):
        """Test full update with all fields."""
        update = CategoryUpdate(
            name="Updated Food",
            description="Updated description",
            color="#33FF57",
        )
        assert update.name == "Updated Food"
        assert update.description == "Updated description"
        assert update.color == "#33FF57"

    def test_category_update_invalid_name_empty(self):
        """Test that update name cannot be empty."""
        with pytest.raises(ValidationError) as exc_info:
            CategoryUpdate(name="")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("name",) for e in errors)

    def test_category_update_invalid_name_too_long(self):
        """Test that update name cannot exceed 50 characters."""
        with pytest.raises(ValidationError) as exc_info:
            CategoryUpdate(name="x" * 51)
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("name",) for e in errors)

    def test_category_update_invalid_description_too_long(self):
        """Test that update description cannot exceed 200 characters."""
        with pytest.raises(ValidationError) as exc_info:
            CategoryUpdate(description="x" * 201)
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("description",) for e in errors)

    def test_category_update_invalid_color_format(self):
        """Test that update color must be valid hex format."""
        with pytest.raises(ValidationError) as exc_info:
            CategoryUpdate(color="FF5733")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("color",) for e in errors)

    def test_category_response_from_attributes(self):
        """Test CategoryResponse can be created from ORM model."""
        category_data = {
            "id": 1,
            "name": "Food",
            "description": "Food expenses",
            "color": "#FF5733",
            "expense_count": 5,
            "total_amount": Decimal("125.50"),
        }
        response = CategoryResponse(**category_data)
        assert response.id == 1
        assert response.expense_count == 5
        assert response.total_amount == Decimal("125.50")


class TestSchemaEdgeCases:
    """Edge case tests for schemas."""

    def test_expense_create_max_valid_amount(self):
        """Test maximum valid amount (10 digits, 2 decimals)."""
        expense = ExpenseCreate(
            amount=Decimal("99999999.99"),
            description="Large expense",
            expense_date=date(2025, 1, 15),
            category_id=1,
        )
        assert expense.amount == Decimal("99999999.99")

    def test_expense_create_max_description_length(self):
        """Test maximum valid description length (200 chars)."""
        expense = ExpenseCreate(
            amount=Decimal("25.50"),
            description="x" * 200,
            expense_date=date(2025, 1, 15),
            category_id=1,
        )
        assert len(expense.description) == 200

    def test_category_create_max_name_length(self):
        """Test maximum valid name length (50 chars)."""
        category = CategoryCreate(name="x" * 50)
        assert len(category.name) == 50

    def test_category_create_max_description_length(self):
        """Test maximum valid description length (200 chars)."""
        category = CategoryCreate(name="Food", description="x" * 200)
        assert len(category.description) == 200

    def test_category_create_case_insensitive_hex(self):
        """Test that hex color accepts both upper and lower case."""
        category1 = CategoryCreate(name="Food", color="#FF5733")
        category2 = CategoryCreate(name="Food", color="#ff5733")
        category3 = CategoryCreate(name="Food", color="#Ff5733")
        assert category1.color == "#FF5733"
        assert category2.color == "#ff5733"
        assert category3.color == "#Ff5733"