"""Tests for the /temperature endpoint."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)

mock_data = {
    "name": "Test Box",
    "currentLocation": {
        "coordinates": [31.2357, 30.0444]
    },
    "sensors": [
        {
            "title": "Temperatur",
            "unit": "°C",
            "lastMeasurement": {
                "value": "30.0",
                "createdAt": datetime.now(timezone.utc).isoformat()
            }
        }
    ]
}


@patch("src.services.sensebox.SENSEBOX_IDS", ["box-1", "box-2", "box-3"])
@patch("src.services.sensebox.fetch_sensebox", new_callable=AsyncMock)
def test_temperature(mock_fetch, _mock_ids):
    """Test the /temperature endpoint."""

    # Every call to fetch_sensebox returns the same mocked data
    mock_fetch.return_value = mock_data

    response = client.get("/temperature")

    assert response.status_code == 200
    assert response.json() == {
        "average_temperature": 30.0,
        "boxes_used": 3,
        "status": "good",
    }

    # Ensure one request was made for each configured SenseBox
    assert mock_fetch.await_count == 3
