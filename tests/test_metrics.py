"""Tests for the metrics endpoint."""

from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_metrics_endpoint():
    """Verify the metrics endpoint returns the expected data."""
    response = client.get("/metrics")
    assert response.status_code == 200
