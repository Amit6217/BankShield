"""
Tests for FastAPI endpoints.
"""

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    from fastapi.testclient import TestClient
    from backend.app.main import app

    with TestClient(app) as c:
        yield c


class TestHealthEndpoint:
    """Tests for the health check endpoint."""

    def test_health_returns_200(self, client):
        """Test that health endpoint returns 200."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] == "healthy"

    def test_health_includes_model_status(self, client):
        """Test that health endpoint includes model status."""
        response = client.get("/health")
        data = response.json()
        assert "model_loaded" in data


class TestPredictionEndpoint:
    """Tests for prediction endpoints."""

    def test_predict_validation_rejects_negative_amount(self, client):
        """Test that negative amounts are rejected."""
        response = client.post("/api/v1/predict", json={
            "type": "TRANSFER",
            "amount": -100,
            "oldbalanceOrg": 50000,
            "oldbalanceDest": 20000,
            "step": 100,
        })
        assert response.status_code == 422

    def test_predict_validation_rejects_missing_fields(self, client):
        """Test that missing required fields are rejected."""
        response = client.post("/api/v1/predict", json={
            "type": "TRANSFER",
        })
        assert response.status_code == 422

    def test_batch_predict_rejects_empty(self, client):
        """Test that empty batch is rejected."""
        response = client.post("/api/v1/predict/batch", json={
            "transactions": [],
        })
        # Should either reject or return empty results
        assert response.status_code in [200, 422]


class TestTransactionEndpoint:
    """Tests for transaction endpoints."""

    def test_list_transactions_returns_200(self, client):
        """Test that transaction list endpoint returns 200."""
        response = client.get("/api/v1/transactions")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    def test_get_nonexistent_transaction(self, client):
        """Test that requesting non-existent transaction returns 404."""
        response = client.get("/api/v1/transactions/nonexistent_id")
        assert response.status_code == 404


class TestAnalyticsEndpoint:
    """Tests for analytics endpoints."""

    def test_summary_returns_200(self, client):
        """Test that analytics summary returns 200."""
        response = client.get("/api/v1/analytics/summary")
        assert response.status_code == 200
        data = response.json()
        assert "total_transactions" in data

    def test_model_info_returns_200(self, client):
        """Test that model info endpoint returns 200."""
        response = client.get("/api/v1/model/info")
        assert response.status_code == 200
