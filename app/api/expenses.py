"""
Expense API routes - REST endpoints for expense management.
"""
from datetime import date
from decimal import Decimal, InvalidOperation
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.expense import (
    create_expense,
    get_expense,
    get_expenses,
    update_expense,
    delete_expense,
    get_monthly_total,
    get_category_breakdown,
)
from app.crud.category import get_category
from app.database import get_db
from app.schemas.expense import (
    ExpenseCreate,
    ExpenseUpdate,
    ExpenseResponse,
    ExpenseListResponse,
    ExpenseSummary,
    CategorySummary,
)

router = APIRouter(prefix="/api/expenses", tags=["expenses"])


async def parse_form_data(request: Request) -> dict:
    """Parse form data from request body."""
    form = await request.form()
    return {key: value for key, value in form.items()}


@router.post("", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
async def create_expense_endpoint(
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Create a new expense (accepts form data)."""
    data = await parse_form_data(request)

    # Manual validation
    amount_str = data.get("amount", "").strip()
    try:
        amount_decimal = Decimal(amount_str)
        if amount_decimal <= 0:
            raise ValueError("Amount must be positive")
    except (ValueError, InvalidOperation):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Amount must be a valid positive number",
        )

    description = data.get("description", "").strip()
    if not description or len(description) > 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Description is required and must be 200 characters or less",
        )

    expense_date_str = data.get("expense_date", "").strip()
    try:
        parsed_date = date.fromisoformat(expense_date_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format (use YYYY-MM-DD)",
        )

    category_id_str = data.get("category_id", "").strip()
    try:
        parsed_category_id = int(category_id_str)
        if parsed_category_id <= 0:
            raise ValueError()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid category ID",
        )

    # Validate category exists
    category = await get_category(session, parsed_category_id)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category with id {parsed_category_id} not found",
        )

    expense_in = ExpenseCreate(
        amount=amount_decimal,
        description=description,
        expense_date=parsed_date,
        category_id=parsed_category_id,
    )
    expense = await create_expense(session, expense_in)
    return expense


@router.get("", response_model=ExpenseListResponse)
async def list_expenses(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    category_id: int | None = Query(None, description="Filter by category"),
    start_date: date | None = Query(None, description="Filter by start date"),
    end_date: date | None = Query(None, description="Filter by end date"),
    session: AsyncSession = Depends(get_db),
):
    """List expenses with pagination and filtering."""
    skip = (page - 1) * page_size
    expenses, total = await get_expenses(
        session,
        skip=skip,
        limit=page_size,
        category_id=category_id,
        start_date=start_date,
        end_date=end_date,
    )

    total_pages = (total + page_size - 1) // page_size

    return ExpenseListResponse(
        expenses=expenses,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/summary", response_model=ExpenseSummary)
async def get_expense_summary(
    year: int = Query(..., ge=2000, le=2100, description="Year"),
    month: int = Query(..., ge=1, le=12, description="Month"),
    session: AsyncSession = Depends(get_db),
):
    """Get expense summary for a specific month."""
    total_amount, expense_count = await get_monthly_total(session, year, month)
    breakdown = await get_category_breakdown(session, year, month)

    by_category = [
        CategorySummary(
            category_id=item["category_id"],
            category_name=item["category_name"],
            category_color=item["category_color"],
            total_amount=item["total_amount"],
            expense_count=item["expense_count"],
            percentage=float(item["total_amount"] / total_amount * 100) if total_amount > 0 else 0,
        )
        for item in breakdown
    ]

    return ExpenseSummary(
        total_amount=total_amount,
        expense_count=expense_count,
        by_category=by_category,
    )


@router.get("/{expense_id}", response_model=ExpenseResponse)
async def get_expense_endpoint(
    expense_id: int,
    session: AsyncSession = Depends(get_db),
):
    """Get a single expense by ID."""
    expense = await get_expense(session, expense_id)
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Expense with id {expense_id} not found",
        )
    return expense


@router.post("/{expense_id}", response_model=ExpenseResponse)
@router.patch("/{expense_id}", response_model=ExpenseResponse)
async def update_expense_endpoint(
    expense_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Update an expense (accepts form data)."""
    data = await parse_form_data(request)

    # Manual validation
    amount_decimal = None
    amount_str = data.get("amount", "").strip()
    if amount_str:
        try:
            amount_decimal = Decimal(amount_str)
            if amount_decimal <= 0:
                raise ValueError("Amount must be positive")
        except (ValueError, InvalidOperation):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Amount must be a valid positive number",
            )

    description = data.get("description", "").strip() or None
    if description is not None and (not description or len(description) > 200):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Description must be 200 characters or less",
        )

    parsed_date = None
    expense_date_str = data.get("expense_date", "").strip()
    if expense_date_str:
        try:
            parsed_date = date.fromisoformat(expense_date_str)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid date format (use YYYY-MM-DD)",
            )

    parsed_category_id = None
    category_id_str = data.get("category_id", "").strip()
    if category_id_str:
        try:
            parsed_category_id = int(category_id_str)
            if parsed_category_id <= 0:
                raise ValueError()
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid category ID",
            )

    # Validate category if provided
    if parsed_category_id is not None:
        category = await get_category(session, parsed_category_id)
        if not category:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category with id {parsed_category_id} not found",
            )

    expense_in = ExpenseUpdate(
        amount=amount_decimal,
        description=description,
        expense_date=parsed_date,
        category_id=parsed_category_id,
    )
    expense = await update_expense(session, expense_id, expense_in)
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Expense with id {expense_id} not found",
        )
    return expense


@router.delete("/{expense_id}")
async def delete_expense_endpoint(
    expense_id: int,
    session: AsyncSession = Depends(get_db),
):
    """Delete an expense."""
    success = await delete_expense(session, expense_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Expense with id {expense_id} not found",
        )

    # Return 200 with empty content - works better with htmx outerHTML swap
    return Response(content="", status_code=status.HTTP_200_OK, media_type="text/html")