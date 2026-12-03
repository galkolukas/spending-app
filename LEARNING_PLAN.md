# Personal Spending App - Learning Roadmap

## Project Overview
- **Stack**: FastAPI (Python) + PostgreSQL (Docker) + HTML/CSS (Jinja2 templates)
- **Core Features**: Add/view expenses, categories, monthly totals
- **Learning Goals**: REST APIs, SQL, Docker, web fundamentals

---

## Phase 1: Project Setup & Docker (Week 1)
- [ ] Initialize git repository
- [ ] Create Docker Compose for PostgreSQL
- [ ] Set up Python virtual environment
- [ ] Install dependencies (FastAPI, SQLAlchemy, asyncpg, Jinja2, python-dotenv)
- [ ] Create project structure
- [ ] **Learn**: Docker basics, virtual environments, dependency management

## Phase 2: Database Models & SQL (Week 1-2)
- [ ] Design database schema (expenses, categories tables)
- [ ] Create SQLAlchemy models
- [ ] Write database initialization/migration script
- [ ] Practice raw SQL queries vs ORM
- [ ] **Learn**: SQLAlchemy ORM, relationships, migrations, SQL fundamentals

## Phase 3: FastAPI Backend (Week 2)
- [ ] Set up FastAPI app with routers
- [ ] Create Pydantic schemas (request/response validation)
- [ ] Build CRUD endpoints for expenses & categories
- [ ] Add database dependency injection
- [ ] **Learn**: FastAPI routing, dependency injection, Pydantic, async/await

## Phase 4: Frontend Templates (Week 2-3)
- [ ] Set up Jinja2 templates
- [ ] Create base layout with navigation
- [ ] Build pages: dashboard, add expense, view expenses, categories
- [ ] Add HTMX for dynamic interactions (optional but recommended)
- [ ] **Learn**: Template inheritance, form handling, HTMX basics

## Phase 5: Features & Polish (Week 3)
- [ ] Monthly totals & category summaries
- [ ] Date filtering & pagination
- [ ] Input validation & error handling
- [ ] Basic styling (CSS)
- [ ] **Learn**: Aggregation queries, query parameters, error handling

## Phase 6: Extras (Optional)
- [ ] Dockerize the FastAPI app
- [ ] Add tests (pytest)
- [ ] Deploy to cloud (Railway, Fly.io, etc.)
- [ ] Charts with Chart.js

---

## Key Concepts You'll Learn

| Concept | Where Applied |
|---------|---------------|
| Docker & containers | Phase 1 |
| SQL (DDL, DML, joins, aggregations) | Phase 2, 5 |
| SQLAlchemy ORM | Phase 2, 3 |
| REST API design | Phase 3 |
| Pydantic validation | Phase 3 |
| Dependency injection | Phase 3 |
| Async Python | Phase 3 |
| Template engines | Phase 4 |
| HTML forms & CSRF | Phase 4 |
| HTMX (progressive enhancement) | Phase 4 |

---

## Project Structure (Target)
```
spending-app/
├── docker-compose.yml          # PostgreSQL service
├── .env                        # Environment variables
├── requirements.txt            # Python dependencies
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app entry point
│   ├── config.py               # Settings management
│   ├── database.py             # DB connection & session
│   ├── models/                 # SQLAlchemy models
│   │   ├── __init__.py
│   │   ├── expense.py
│   │   └── category.py
│   ├── schemas/                # Pydantic schemas
│   │   ├── __init__.py
│   │   ├── expense.py
│   │   └── category.py
│   ├── crud/                   # Database operations
│   │   ├── __init__.py
│   │   ├── expense.py
│   │   └── category.py
│   ├── api/                    # API routes
│   │   ├── __init__.py
│   │   ├── expenses.py
│   │   └── categories.py
│   ├── templates/              # Jinja2 templates
│   │   ├── base.html
│   │   ├── index.html          # Dashboard
│   │   ├── expenses/
│   │   │   ├── list.html
│   │   │   └── form.html
│   │   └── categories/
│   │       ├── list.html
│   │       └── form.html
│   └── static/                 # CSS, JS
│       └── style.css
├── scripts/
│   └── init_db.py              # Database initialization
└── tests/                      # (Optional) pytest tests
```