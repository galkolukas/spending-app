"""
CRUD package - exports all database operations.
"""
from app.crud.category import (
    create_category,
    get_category,
    get_category_with_expenses,
    get_categories,
    get_categories_with_stats,
    update_category,
    delete_category,
    get_category_count,
)
from app.crud.expense import (
    create_expense,
    get_expense,
    get_expenses,
    update_expense,
    delete_expense,
    get_monthly_total,
    get_category_breakdown,
    get_expense_count,
)

__all__ = [
    "create_category",
    "get_category",
    "get_category_with_expenses",
    "get_categories",
    "get_categories_with_stats",
    "update_category",
    "delete_category",
    "get_category_count",
    "create_expense",
    "get_expense",
    "get_expenses",
    "update_expense",
    "delete_expense",
    "get_monthly_total",
    "get_category_breakdown",
    "get_expense_count",
]