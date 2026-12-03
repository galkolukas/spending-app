"""
Expense model - represents individual spending transactions.
"""
from datetime import date
from decimal import Decimal
from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    Date,
    Numeric,
    Index,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Expense(Base):
    """Expense model for tracking individual transactions."""
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    # Foreign key to category
    category_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    # Relationship to category (many expenses -> one category)
    category: Mapped["Category"] = relationship("Category", back_populates="expenses", lazy="joined")

    # Composite index for common queries (category + date)
    __table_args__ = (
        Index("ix_expenses_category_date", "category_id", "expense_date"),
    )

    # Properties for Pydantic serialization (ExpenseResponse expects flat fields)
    @property
    def category_name(self) -> str | None:
        return self.category.name if self.category else None

    @property
    def category_color(self) -> str | None:
        return self.category.color if self.category else None

    def __repr__(self) -> str:
        return f"<Expense(id={self.id}, amount={self.amount}, date={self.expense_date})>"