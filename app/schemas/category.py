"""
Category Pydantic schemas - request/response validation and serialization.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

from app.schemas.expense import ExpenseResponse


class CategoryBase(BaseModel):
    """Base schema with common category fields."""
    name: str = Field(..., min_length=1, max_length=50, description="Category name")
    description: Optional[str] = Field(None, max_length=200, description="Category description")
    color: str = Field("#3B82F6", pattern=r"^#[0-9A-Fa-f]{6}$", description="Hex color code")


class CategoryCreate(CategoryBase):
    """Schema for creating a new category."""
    pass


class CategoryUpdate(BaseModel):
    """Schema for updating a category (all fields optional)."""
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=200)
    color: Optional[str] = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")


class CategoryResponse(CategoryBase):
    """Schema for category responses (includes ID)."""
    id: int
    expense_count: int = 0
    total_amount: Decimal = Decimal("0.00")

    model_config = ConfigDict(from_attributes=True)


class CategoryWithExpenses(CategoryResponse):
    """Category with nested expenses (for detail views)."""
    expenses: list["ExpenseResponse"] = []

    model_config = ConfigDict(from_attributes=True)


