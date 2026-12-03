"""
Category API routes - REST endpoints for category management.
"""
import re
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.category import (
    create_category,
    get_category,
    get_categories_with_stats,
    update_category,
    delete_category,
)
from app.database import get_db
from app.schemas.category import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    CategoryWithExpenses,
)

router = APIRouter(prefix="/api/categories", tags=["categories"])

HEX_COLOR_PATTERN = re.compile(r"^#[0-9A-Fa-f]{6}$")


async def parse_form_data(request: Request) -> dict:
    """Parse form data from request body."""
    form = await request.form()
    return {key: value for key, value in form.items()}


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category_endpoint(
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Create a new category (accepts form data)."""
    data = await parse_form_data(request)

    name = data.get("name", "").strip()
    description = data.get("description", "").strip() or None
    color = data.get("color", "").strip()

    # Manual validation
    if not name or len(name) > 50:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Name is required and must be 50 characters or less",
        )
    if description and len(description) > 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Description must be 200 characters or less",
        )
    if not HEX_COLOR_PATTERN.match(color):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Color must be a valid hex color (e.g., #3B82F6)",
        )

    # Check for duplicate name
    from sqlalchemy import select
    from app.models.category import Category
    result = await session.execute(
        select(Category).where(Category.name == name)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category '{name}' already exists",
        )

    category_in = CategoryCreate(name=name, description=description, color=color)
    category = await create_category(session, category_in)
    category.expense_count = 0
    category.total_amount = 0
    return category


@router.get("", response_model=list[CategoryResponse])
async def list_categories(
    session: AsyncSession = Depends(get_db),
):
    """List all categories with expense statistics."""
    categories = await get_categories_with_stats(session)
    return categories


@router.get("/{category_id}", response_model=CategoryWithExpenses)
async def get_category_endpoint(
    category_id: int,
    session: AsyncSession = Depends(get_db),
):
    """Get a category with its expenses."""
    from app.crud.category import get_category_with_expenses
    category = await get_category_with_expenses(session, category_id)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id {category_id} not found",
        )
    return category


@router.post("/{category_id}", response_model=CategoryResponse)
@router.patch("/{category_id}", response_model=CategoryResponse)
async def update_category_endpoint(
    category_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Update a category (accepts form data)."""
    data = await parse_form_data(request)

    name = data.get("name", "").strip() or None
    description = data.get("description", "").strip() or None
    color = data.get("color", "").strip() or None

    # Manual validation
    if name is not None and (not name or len(name) > 50):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Name must be 50 characters or less",
        )
    if description is not None and len(description) > 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Description must be 200 characters or less",
        )
    if color is not None and not HEX_COLOR_PATTERN.match(color):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Color must be a valid hex color (e.g., #3B82F6)",
        )

    category_in = CategoryUpdate(name=name, description=description, color=color)
    category = await update_category(session, category_id, category_in)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id {category_id} not found",
        )
    return category


@router.delete("/{category_id}")
async def delete_category_endpoint(
    category_id: int,
    session: AsyncSession = Depends(get_db),
):
    """Delete a category (only if no expenses exist)."""
    try:
        success = await delete_category(session, category_id)
    except Exception as e:
        # Handle foreign key constraint violation (category has expenses)
        if "expenses" in str(e).lower() or "foreign key" in str(e).lower() or "restrict" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete category with existing expenses",
            )
        raise

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id {category_id} not found",
        )

    # Return 200 with empty content - works better with htmx outerHTML swap
    return Response(content="", status_code=status.HTTP_200_OK, media_type="text/html")