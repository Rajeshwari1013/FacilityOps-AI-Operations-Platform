"""API smoke and validation tests using an isolated temporary SQLite database."""
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app import db, main  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "facilityops_test.db")
    with TestClient(main.app) as test_client:
        yield test_client


def test_core_api_get_endpoints_return_success(client):
    paths = [
        "/", "/api/energy/overview", "/api/energy/readings",
        "/api/energy/anomalies", "/api/energy/hvac", "/api/energy/lighting",
        "/api/energy/recommendations", "/api/energy/forecast",
        "/api/maintenance/overview", "/api/maintenance/assets",
        "/api/maintenance/alerts", "/api/maintenance/schedule",
        "/api/maintenance/work-orders", "/api/occupancy/overview",
        "/api/occupancy/rooms", "/api/occupancy/analytics",
        "/api/occupancy/history", "/api/occupancy/heatmap",
        "/api/occupancy/forecast", "/api/occupancy/alerts",
        "/api/occupancy/allocations", "/api/occupancy/access/events",
        "/api/occupancy/visitor-movements", "/api/security/overview",
        "/api/security/access/events", "/api/security/cctv/events",
        "/api/security/movements", "/api/security/alerts",
        "/api/cost/overview", "/api/cost/expenses", "/api/cost/budgets",
        "/api/cost/vendors", "/api/cost/recommendations", "/api/cost/roi",
        "/api/intelligence/overview", "/api/intelligence/anomalies",
        "/api/intelligence/forecasts", "/api/intelligence/recommendations",
        "/api/automation/notifications", "/api/automation/escalations",
    ]
    for path in paths:
        response = client.get(path)
        assert response.status_code == 200, f"{path}: {response.text}"


def test_cost_expense_can_be_recorded_and_invalid_amount_is_rejected(client):
    payload = {
        "category": "Utilities",
        "description": "Test electricity invoice",
        "amount": 1250,
        "vendor_id": None,
        "expense_date": "2026-12-10",
        "cost_center": "Facilities",
    }
    created = client.post("/api/cost/expenses", json=payload)
    assert created.status_code == 200
    assert created.json()["message"] == "Expense recorded"

    invalid = {**payload, "amount": -10}
    rejected = client.post("/api/cost/expenses", json=invalid)
    assert rejected.status_code == 422


def test_cost_dashboard_metrics_are_consistent(client):
    overview = client.get("/api/cost/overview").json()
    assert overview["actual_spend"] >= 0
    assert overview["budget"] >= 0
    assert overview["remaining_budget"] == pytest.approx(
        overview["budget"] - overview["actual_spend"]
    )
    assert 0 <= overview["budget_utilization_pct"]
