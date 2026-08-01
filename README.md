# Smart Expense Tracker API

A REST API for tracking personal expenses, built with **FastAPI**. Supports
adding expenses, listing/filtering them, computing totals (overall and by
category), and deleting expenses. Data is stored **in memory** (no database
required) — restarting the server clears the data.

## Bonus feature implemented

**Search expenses** — `GET /expenses/search?q=<term>` matches against both
title and category (case-insensitive).

## Tech stack

- Python 3.11+
- FastAPI (web framework, request validation via Pydantic)
- Uvicorn (ASGI server)
- Pytest + FastAPI's `TestClient` (tests)

## Project structure

```
expense-tracker/
  README.md
  AI_NOTES.md
  requirements.txt
  src/
    main.py        # FastAPI app, models, in-memory store, routes
  tests/
    test_expenses.py
```

## 1. Install dependencies

From the repository root:

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Run the server

```bash
uvicorn src.main:app --reload
```

The API is served at `http://127.0.0.1:8000`.
Interactive Swagger docs are auto-generated at `http://127.0.0.1:8000/docs`.

> If you see `Fatal error in launcher` (can happen on Windows with
> multiple Python installs on PATH), make sure the virtual environment
> was activated **before** running `pip install`, then fall back to
> `python -m uvicorn src.main:app --reload`, which always uses whichever
> Python is currently active regardless of the console-script launcher.

## 3. Run the tests

```bash
pytest tests/ -v
```

> Fallback if needed: `python -m pytest tests/ -v`

## API reference

| Method | Endpoint                    | Description                                   |
|--------|------------------------------|------------------------------------------------|
| POST   | `/expenses`                  | Create an expense                              |
| GET    | `/expenses`                  | List all expenses (optional `?category=`)      |
| GET    | `/expenses/{id}`              | Get a single expense                           |
| DELETE | `/expenses/{id}`              | Delete an expense                              |
| GET    | `/expenses/total`             | Overall total + totals broken down by category |
| GET    | `/expenses/total?category=X`  | Total for a single category                    |
| GET    | `/expenses/search?q=term`     | Search title/category (bonus)                  |

### Example: create an expense

```bash
curl -X POST http://127.0.0.1:8000/expenses \
  -H "Content-Type: application/json" \
  -d '{"title": "Coffee", "amount": 4.5, "category": "Food", "date": "2026-01-15"}'
```

Response:

```json
{"id": 1, "title": "Coffee", "amount": 4.5, "category": "Food", "date": "2026-01-15"}
```

### Example: totals

```bash
curl http://127.0.0.1:8000/expenses/total
```

```json
{"overall_total": 4.5, "by_category": {"Food": 4.5}}
```

## Design notes

- **Validation**: `title`/`category` can't be blank, `amount` must be > 0,
  and `date` must be a valid ISO date (`YYYY-MM-DD`) — FastAPI/Pydantic
  return `422` automatically on bad input.
- **Storage**: an `ExpenseStore` class wraps a plain dict, attached to
  `app.state.store`. This (rather than a bare module-level list) makes the
  store easy to reset between tests without touching global state, and
  would make it easy to swap in a JSON-file-backed or real DB-backed store
  later without changing the route handlers.
- **Route ordering**: `/expenses/total` and `/expenses/search` are declared
  before `/expenses/{expense_id}` so they aren't accidentally swallowed by
  the int-typed path parameter route.
