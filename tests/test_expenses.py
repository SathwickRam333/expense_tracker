import pytest
from fastapi.testclient import TestClient

from src.main import ExpenseStore, app


@pytest.fixture
def client():
    """Fresh app + fresh in-memory store for every test (test isolation)."""
    app.state.store = ExpenseStore()
    return TestClient(app)


def make_expense(client, title="Coffee", amount=4.5, category="Food", date="2026-01-01"):
    return client.post(
        "/expenses",
        json={"title": title, "amount": amount, "category": category, "date": date},
    )


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------
def test_create_expense_success(client):
    resp = make_expense(client)
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] == 1
    assert body["title"] == "Coffee"
    assert body["amount"] == 4.5
    assert body["category"] == "Food"
    assert body["date"] == "2026-01-01"


def test_create_expense_ids_increment(client):
    r1 = make_expense(client, title="Coffee")
    r2 = make_expense(client, title="Tea")
    assert r1.json()["id"] == 1
    assert r2.json()["id"] == 2


def test_create_expense_rejects_non_positive_amount(client):
    resp = make_expense(client, amount=0)
    assert resp.status_code == 422

    resp = make_expense(client, amount=-5)
    assert resp.status_code == 422


def test_create_expense_rejects_empty_title(client):
    resp = make_expense(client, title="   ")
    assert resp.status_code == 422


def test_create_expense_rejects_invalid_date(client):
    resp = client.post(
        "/expenses",
        json={"title": "Coffee", "amount": 4.5, "category": "Food", "date": "not-a-date"},
    )
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# List / filter
# ---------------------------------------------------------------------------
def test_list_expenses_empty(client):
    resp = client.get("/expenses")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_expenses_returns_all(client):
    make_expense(client, title="Coffee", category="Food")
    make_expense(client, title="Bus ticket", category="Transport")
    resp = client.get("/expenses")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_filter_expenses_by_category(client):
    make_expense(client, title="Coffee", category="Food")
    make_expense(client, title="Bus ticket", category="Transport")
    make_expense(client, title="Lunch", category="food")  # case-insensitive match

    resp = client.get("/expenses", params={"category": "Food"})
    assert resp.status_code == 200
    titles = {e["title"] for e in resp.json()}
    assert titles == {"Coffee", "Lunch"}


# ---------------------------------------------------------------------------
# Get single
# ---------------------------------------------------------------------------
def test_get_single_expense(client):
    created = make_expense(client).json()
    resp = client.get(f"/expenses/{created['id']}")
    assert resp.status_code == 200
    assert resp.json()["id"] == created["id"]


def test_get_nonexistent_expense_returns_404(client):
    resp = client.get("/expenses/999")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Totals
# ---------------------------------------------------------------------------
def test_total_overall_and_by_category(client):
    make_expense(client, title="Coffee", amount=4.5, category="Food")
    make_expense(client, title="Lunch", amount=10.5, category="Food")
    make_expense(client, title="Bus ticket", amount=2.0, category="Transport")

    resp = client.get("/expenses/total")
    assert resp.status_code == 200
    body = resp.json()
    assert body["overall_total"] == 17.0
    assert body["by_category"] == {"Food": 15.0, "Transport": 2.0}


def test_total_for_single_category(client):
    make_expense(client, title="Coffee", amount=4.5, category="Food")
    make_expense(client, title="Bus ticket", amount=2.0, category="Transport")

    resp = client.get("/expenses/total", params={"category": "Food"})
    assert resp.status_code == 200
    assert resp.json() == {"category": "Food", "total": 4.5}


def test_total_with_no_expenses(client):
    resp = client.get("/expenses/total")
    assert resp.status_code == 200
    assert resp.json() == {"overall_total": 0.0, "by_category": {}}


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------
def test_delete_expense(client):
    created = make_expense(client).json()
    resp = client.delete(f"/expenses/{created['id']}")
    assert resp.status_code == 204

    resp = client.get(f"/expenses/{created['id']}")
    assert resp.status_code == 404


def test_delete_nonexistent_expense_returns_404(client):
    resp = client.delete("/expenses/999")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Search (bonus)
# ---------------------------------------------------------------------------
def test_search_expenses_by_title(client):
    make_expense(client, title="Morning Coffee", category="Food")
    make_expense(client, title="Bus ticket", category="Transport")

    resp = client.get("/expenses/search", params={"q": "coffee"})
    assert resp.status_code == 200
    results = resp.json()
    assert len(results) == 1
    assert results[0]["title"] == "Morning Coffee"


def test_search_expenses_by_category(client):
    make_expense(client, title="Coffee", category="Food")
    make_expense(client, title="Bus ticket", category="Transport")

    resp = client.get("/expenses/search", params={"q": "transport"})
    assert resp.status_code == 200
    results = resp.json()
    assert len(results) == 1
    assert results[0]["category"] == "Transport"
