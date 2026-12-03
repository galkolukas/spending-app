"""
Expense Pydantic schemas - request/response validation and serialization.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class ExpenseBase(BaseModel):
    """Base schema with common expense fields."""
    amount: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2, description="Expense amount")
    description: str = Field(..., min_length=1, max_length=200, description="Expense description")
    expense_date: date = Field(..., description="Date of expense")
    category_id: int = Field(..., gt=0, description="Category ID")


class ExpenseCreate(ExpenseBase):
    """Schema for creating a new expense."""
    pass


class ExpenseUpdate(BaseModel):
    """Schema for updating an expense (all fields optional)."""
    amount: Optional[Decimal] = Field(None, gt=0, max_digits=10, decimal_places=2)
    description: Optional[str] = Field(None, min_length=1, max_length=200)
    expense_date: Optional[date] = None
    category_id: Optional[int] = Field(None, gt=0)


class ExpenseResponse(ExpenseBase):
    """Schema for expense responses (includes ID and category name)."""
    id: int
    category_name: str
    category_color: str

    model_config = ConfigDict(from_attributes=True)


class ExpenseListResponse(BaseModel):
    """Schema for paginated expense list responses."""
    expenses: list[ExpenseResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ExpenseSummary(BaseModel):
    """Schema for expense summaries (monthly totals, category breakdowns)."""
    total_amount: Decimal
    expense_count: int
    by_category: list["CategorySummary"]


class CategorySummary(BaseModel):
    """Category summary for dashboard."""
    category_id: int
    category_name: str
    category_color: str
    total_amount: Decimal
    expense_count: int
    percentage: float


