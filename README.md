# Expense Tracker

A personal expense tracking application built with FastAPI, SQLAlchemy, and Jinja2 templates.

## Features

- **Dashboard** - Monthly spending overview with charts (category breakdown & daily spending)
- **Expenses** - Add, edit, delete, and filter expenses with pagination
- **Categories** - Manage spending categories with color coding
- **HTMX-powered** - Dynamic interactions without full page reloads

## Tech Stack

- **Backend**: FastAPI (Python 3.11+)
- **Database**: SQLite (dev) / PostgreSQL (prod) with SQLAlchemy 2.0
- **Frontend**: Jinja2 templates + HTMX + Chart.js
- **Styling**: Custom CSS (no framework)

## Quick Start

### Prerequisites

- Python 3.11+
- uv or pip

### Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd spending-app

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env  # Edit if needed

# Run the app
python -m app.main
```

The app will be available at `http://localhost:8000`

### Using Docker (PostgreSQL)

```bash
# Start PostgreSQL
docker-compose up -d

# Update .env with PostgreSQL URL
# DATABASE_URL=postgresql+asyncpg://spending_user:spending_pass@localhost:5432/spending_db

# Run migrations (if using Alembic)
alembic upgrade head

# Run the app
python -m app.main
```

## Project Structure

```
spending-app/
├── app/
│   ├── api/           # API routes (expenses, categories)
│   ├── crud/          # Database operations
│   ├── models/        # SQLAlchemy models
│   ├── schemas/       # Pydantic schemas
│   ├── templates/     # Jinja2 templates
│   ├── static/        # CSS, JS
│   ├── main.py        # FastAPI app entry point
│   ├── config.py      # Configuration
│   └── database.py    # Database connection
├── scripts/           # Utility scripts
├── docker-compose.yml # PostgreSQL service
├── requirements.txt   # Python dependencies
└── .env              # Environment variables
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Database connection string | `sqlite+aiosqlite:///./spending.db` |
| `APP_NAME` | Application name | `Expense Tracker` |
| `DEBUG` | Enable debug mode | `true` |

## API Endpoints

### Expenses
- `GET /api/expenses` - List expenses (with filters)
- `POST /api/expenses` - Create expense
- `GET /api/expenses/{id}` - Get expense
- `PATCH /api/expenses/{id}` - Update expense
- `DELETE /api/expenses/{id}` - Delete expense

### Categories
- `GET /api/categories` - List categories
- `POST /api/categories` - Create category
- `GET /api/categories/{id}` - Get category
- `PATCH /api/categories/{id}` - Update category
- `DELETE /api/categories/{id}` - Delete category (only if no expenses)

## Development

### Run tests
```bash
pytest
```

### Code style
```bash
# Format with ruff
ruff format .

# Lint
ruff check .
```

## License

MIT License - feel free to use for learning or personal projects.