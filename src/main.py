"""
Smart Expense Tracker API
--------------------------
A small REST API for tracking personal expenses.

Endpoints:
    POST   /expenses            -> create a new expense
    GET    /expenses            -> list all expenses (optional ?category=)
    GET    /expenses/total      -> overall total, and total by category
    GET    /expenses/search     -> search expenses by title/category (bonus)
    GET    /expenses/{id}       -> get a single expense
    DELETE /expenses/{id}       -> delete an expense

Storage is in-memory (a plain Python dict wrapped in an ExpenseStore class).
The store lives on `app.state.store` so it can be reset/replaced cleanly
in tests without touching global module state.
"""

import itertools
from datetime import date as date_type
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, field_validator

app = FastAPI(
    title="Smart Expense Tracker API",
    description="A simple REST API for managing personal expenses.",
    version="1.0.0",
)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class ExpenseCreate(BaseModel):
    title: str
    amount: float
    category: str
    date: date_type

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("title must not be empty")
        return v.strip()

    @field_validator("category")
    @classmethod
    def category_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("category must not be empty")
        return v.strip()

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("amount must be greater than 0")
        return v


class Expense(ExpenseCreate):
    id: int


# ---------------------------------------------------------------------------
# In-memory store
# ---------------------------------------------------------------------------
class ExpenseStore:
    """Simple in-memory repository for expenses."""

    def __init__(self) -> None:
        self._expenses: Dict[int, Expense] = {}
        self._id_counter = itertools.count(1)

    def add(self, expense_in: ExpenseCreate) -> Expense:
        new_id = next(self._id_counter)
        expense = Expense(id=new_id, **expense_in.model_dump())
        self._expenses[new_id] = expense
        return expense

    def list(self, category: Optional[str] = None) -> List[Expense]:
        items = list(self._expenses.values())
        if category:
            items = [e for e in items if e.category.lower() == category.lower()]
        return sorted(items, key=lambda e: e.id)

    def get(self, expense_id: int) -> Optional[Expense]:
        return self._expenses.get(expense_id)

    def delete(self, expense_id: int) -> bool:
        if expense_id in self._expenses:
            del self._expenses[expense_id]
            return True
        return False

    def total(self, category: Optional[str] = None) -> float:
        items = self.list(category)
        return round(sum(e.amount for e in items), 2)

    def total_by_category(self) -> Dict[str, float]:
        totals: Dict[str, float] = {}
        for e in self._expenses.values():
            totals[e.category] = round(totals.get(e.category, 0.0) + e.amount, 2)
        return totals

    def search(self, q: str) -> List[Expense]:
        q_lower = q.lower()
        return [
            e
            for e in self.list()
            if q_lower in e.title.lower() or q_lower in e.category.lower()
        ]


# Store lives on app.state so tests can swap in a fresh one per test.
app.state.store = ExpenseStore()


def get_store() -> ExpenseStore:
    return app.state.store


# ---------------------------------------------------------------------------
# Routes
# NOTE: /expenses/total and /expenses/search must be declared BEFORE
# /expenses/{expense_id}, otherwise FastAPI/Starlette would try to match
# "total" or "search" against the int-typed {expense_id} path first.
# ---------------------------------------------------------------------------
@app.post("/expenses", response_model=Expense, status_code=201)
def create_expense(
    expense: ExpenseCreate, store: ExpenseStore = Depends(get_store)
) -> Expense:
    return store.add(expense)


@app.get("/expenses", response_model=List[Expense])
def list_expenses(
    category: Optional[str] = Query(None, description="Filter by category"),
    store: ExpenseStore = Depends(get_store),
) -> List[Expense]:
    return store.list(category)


@app.get("/expenses/total")
def get_total(
    category: Optional[str] = Query(None, description="Total for a single category"),
    store: ExpenseStore = Depends(get_store),
):
    if category:
        return {"category": category, "total": store.total(category)}
    return {
        "overall_total": store.total(),
        "by_category": store.total_by_category(),
    }


@app.get("/expenses/search", response_model=List[Expense])
def search_expenses(
    q: str = Query(..., min_length=1, description="Search term for title/category"),
    store: ExpenseStore = Depends(get_store),
) -> List[Expense]:
    return store.search(q)


@app.get("/expenses/{expense_id}", response_model=Expense)
def get_expense(
    expense_id: int, store: ExpenseStore = Depends(get_store)
) -> Expense:
    expense = store.get(expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return expense


@app.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int, store: ExpenseStore = Depends(get_store)) -> None:
    if not store.delete(expense_id):
        raise HTTPException(status_code=404, detail="Expense not found")
    return None
