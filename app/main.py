"""
Main FastAPI application entry point.

This module creates the FastAPI app, includes routers,
and sets up lifespan events for database initialization.
"""
from contextlib import asynccontextmanager
from datetime import date
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api import categories, expenses
from app.config import get_settings
from app.database import init_db, close_db, get_db
from app.logging import RequestIdMiddleware, setup_logging
from app.middleware import setup_rate_limiting
from app.crud.category import get_categories_with_stats, get_category, get_categories
from app.crud.expense import get_expenses, get_expense, get_monthly_total, get_category_breakdown, get_daily_spending


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events - startup and shutdown."""
    # Startup - configure logging first
    setup_logging()

    settings = get_settings()
    if settings.debug:
        print(f"Starting {settings.app_name}...")
    await init_db()
    if settings.debug:
        print("Database initialized")

    yield

    # Shutdown
    if settings.debug:
        print("Shutting down...")
    await close_db()
    if settings.debug:
        print("Database connections closed")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        description="Personal spending tracker API",
        version="1.0.0",
        debug=settings.debug,
        lifespan=lifespan,
    )

    # Add CORS middleware (outermost - executes first)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Setup rate limiting
    setup_rate_limiting(app)

    # Add Request ID middleware (innermost of middleware - executes last before route, but first after route)
    # This captures the full request/response cycle including CORS and rate limiting
    app.add_middleware(RequestIdMiddleware)

    # Include API routers
    app.include_router(categories.router)
    app.include_router(expenses.router)

    # Mount static files
    app.mount("/static", StaticFiles(directory="app/static"), name="static")

    # Setup templates
    templates = Jinja2Templates(directory="app/templates")

    # Health check endpoint
    @app.get("/health")
    async def health_check():
        return {"status": "ok", "app": settings.app_name}

    # Root endpoint - redirect to dashboard
    @app.get("/", response_class=HTMLResponse)
    async def root(request: Request, session=Depends(get_db)):
        from datetime import date as dt
        from app.crud.expense import get_expenses, get_monthly_total, get_category_breakdown, get_daily_spending
        import calendar

        today = dt.today()
        current_month = today.month
        current_year = today.year

        # Get categories for quick add form
        categories_list = await get_categories(session)

        # Get recent expenses (last 10)
        recent_expenses, _ = await get_expenses(session, skip=0, limit=10)

        # Get monthly summary for current month
        total_amount, expense_count = await get_monthly_total(session, current_year, current_month)
        breakdown = await get_category_breakdown(session, current_year, current_month)
        daily_spending = await get_daily_spending(session, current_year, current_month)

        by_category = []
        for item in breakdown:
            percentage = float(item["total_amount"] / total_amount * 100) if total_amount > 0 else 0
            by_category.append({
                "category_id": item["category_id"],
                "category_name": item["category_name"],
                "category_color": item["category_color"],
                "total_amount": item["total_amount"],
                "expense_count": item["expense_count"],
                "percentage": percentage,
            })

        # Prepare chart data
        category_labels = [item["category_name"] for item in by_category]
        category_data = [float(item["total_amount"]) for item in by_category]
        category_colors = [item["category_color"] for item in by_category]

        # Daily spending data - fill in missing days with 0
        days_in_month = calendar.monthrange(current_year, current_month)[1]
        daily_labels = [str(d) for d in range(1, days_in_month + 1)]
        daily_data = [0.0] * days_in_month
        for item in daily_spending:
            day = item["date"].day - 1
            daily_data[day] = item["total_amount"]

        summary = {
            "total_amount": total_amount,
            "expense_count": expense_count,
            "by_category": by_category,
            "chart_category_labels": category_labels,
            "chart_category_data": category_data,
            "chart_category_colors": category_colors,
            "chart_daily_labels": daily_labels,
            "chart_daily_data": daily_data,
        }

        # Generate month options for selector
        months = []
        for m in range(1, 13):
            months.append({
                "value": m,
                "label": dt(current_year, m, 1).strftime("%B %Y"),
            })

        return templates.TemplateResponse("index.html", {
            "request": request,
            "months": months,
            "current_month": current_month,
            "current_year": current_year,
            "today": today.isoformat(),
            "categories": categories_list,
            "recent_expenses": recent_expenses,
            "summary": summary,
            "app_name": settings.app_name,
        })

    # Categories HTML routes
    @app.get("/categories", response_class=HTMLResponse)
    async def categories_list(request: Request, session=Depends(get_db)):
        categories_list = await get_categories_with_stats(session)
        return templates.TemplateResponse("categories/list.html", {
            "request": request,
            "categories": categories_list,
            "app_name": settings.app_name,
        })

    @app.get("/categories/new", response_class=HTMLResponse)
    async def categories_new(request: Request):
        return templates.TemplateResponse("categories/form.html", {
            "request": request,
            "category": None,
            "app_name": settings.app_name,
        })

    @app.get("/categories/{category_id}/edit", response_class=HTMLResponse)
    async def categories_edit(category_id: int, request: Request, session=Depends(get_db)):
        category = await get_category(session, category_id)
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")
        return templates.TemplateResponse("categories/form.html", {
            "request": request,
            "category": category,
            "app_name": settings.app_name,
        })

    # Expenses HTML routes
    @app.get("/expenses", response_class=HTMLResponse)
    async def expenses_list(
        request: Request,
        page: int = 1,
        page_size: int = 20,
        category_id: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        session=Depends(get_db),
    ):
        # Parse category_id - treat empty strings as None
        parsed_category = None
        if category_id:
            try:
                parsed_category = int(category_id)
            except ValueError:
                pass  # Invalid integer, treat as no filter

        # Parse dates - treat empty strings as None
        parsed_start = None
        parsed_end = None
        if start_date:
            try:
                parsed_start = date.fromisoformat(start_date)
            except ValueError:
                pass  # Invalid date format, treat as no filter
        if end_date:
            try:
                parsed_end = date.fromisoformat(end_date)
            except ValueError:
                pass  # Invalid date format, treat as no filter

        skip = (page - 1) * page_size
        expenses_list, total = await get_expenses(
            session,
            skip=skip,
            limit=page_size,
            category_id=parsed_category,
            start_date=parsed_start,
            end_date=parsed_end,
        )
        total_pages = (total + page_size - 1) // page_size
        categories_list = await get_categories(session)

        # Check if this is an htmx request (for filter updates)
        is_htmx = request.headers.get("HX-Request") == "true"
        if is_htmx:
            # Return just the table body partial for htmx swaps
            return templates.TemplateResponse("partials/expenses_table_body.html", {
                "request": request,
                "expenses": expenses_list,
            })

        return templates.TemplateResponse("expenses/list.html", {
            "request": request,
            "expenses": expenses_list,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "categories": categories_list,
            "selected_category": parsed_category,
            "start_date": parsed_start.isoformat() if parsed_start else None,
            "end_date": parsed_end.isoformat() if parsed_end else None,
            "app_name": settings.app_name,
        })

    @app.get("/expenses/new", response_class=HTMLResponse)
    async def expenses_new(request: Request, session=Depends(get_db)):
        categories_list = await get_categories(session)
        return templates.TemplateResponse("expenses/form.html", {
            "request": request,
            "expense": None,
            "categories": categories_list,
            "today": date.today().isoformat(),
            "app_name": settings.app_name,
        })

    @app.get("/expenses/{expense_id}/edit", response_class=HTMLResponse)
    async def expenses_edit(expense_id: int, request: Request, session=Depends(get_db)):
        from app.crud.expense import get_expense
        expense = await get_expense(session, expense_id)
        if not expense:
            raise HTTPException(status_code=404, detail="Expense not found")
        categories_list = await get_categories(session)
        return templates.TemplateResponse("expenses/form.html", {
            "request": request,
            "expense": expense,
            "categories": categories_list,
            "today": date.today().isoformat(),
            "app_name": settings.app_name,
        })

    # Dashboard data endpoint for HTMX
    @app.get("/dashboard/data", response_class=HTMLResponse)
    async def dashboard_data(
        request: Request,
        month: int = 1,
        year: int = 2025,
        session=Depends(get_db),
    ):
        total_amount, expense_count = await get_monthly_total(session, year, month)
        breakdown = await get_category_breakdown(session, year, month)
        daily_spending = await get_daily_spending(session, year, month)

        by_category = []
        for item in breakdown:
            percentage = float(item["total_amount"] / total_amount * 100) if total_amount > 0 else 0
            by_category.append({
                "category_id": item["category_id"],
                "category_name": item["category_name"],
                "category_color": item["category_color"],
                "total_amount": item["total_amount"],
                "expense_count": item["expense_count"],
                "percentage": percentage,
            })

        # Prepare chart data
        category_labels = [item["category_name"] for item in by_category]
        category_data = [float(item["total_amount"]) for item in by_category]
        category_colors = [item["category_color"] for item in by_category]

        # Daily spending data - fill in missing days with 0
        import calendar
        days_in_month = calendar.monthrange(year, month)[1]
        daily_labels = [str(d) for d in range(1, days_in_month + 1)]
        daily_data = [0.0] * days_in_month
        for item in daily_spending:
            day = item["date"].day - 1
            daily_data[day] = item["total_amount"]

        summary = {
            "total_amount": total_amount,
            "expense_count": expense_count,
            "by_category": by_category,
            "chart_category_labels": category_labels,
            "chart_category_data": category_data,
            "chart_category_colors": category_colors,
            "chart_daily_labels": daily_labels,
            "chart_daily_data": daily_data,
        }

        # Generate month options for selector
        months = []
        for m in range(1, 13):
            months.append({
                "value": m,
                "label": date(year, m, 1).strftime("%B %Y"),
            })

        today = date.today().isoformat()

        # Debug endpoint to check summary
        if request.query_params.get("debug") == "1":
            from fastapi.responses import JSONResponse
            return JSONResponse({"summary_keys": list(summary.keys()), "chart_labels": category_labels})

        return templates.TemplateResponse("partials/dashboard_content.html", {
            "request": request,
            "summary": summary,
            "months": months,
            "current_month": month,
            "current_year": year,
            "today": today,
            "app_name": settings.app_name,
        })

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
    )